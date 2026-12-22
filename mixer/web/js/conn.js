// Connection to the service: login, reconnect, throttled sending, state in the browser.
const TOKEN_KEY = 'us20x20.token';
const SEND_INTERVAL = 33;            // at most about 30 messages per second and path
const ECHO_IGNORE_MS = 600;

export class Connection extends EventTarget {
  constructor(url) {
    super();
    this.url = url;
    this.ws = null;
    this.state = null;               // snapshot from the service, kept up to date with changes
    this.device = {};
    this.scenes = [];
    this.clients = [];
    this.config = {};
    this.you = null;
    this.online = false;             // logged in and connected
    this.retry = 500;
    this.pin = null;                 // held in memory only until login
    this.lastSent = new Map();
    this.delayed = new Map();
    this.lastLocal = new Map();
    this.extra = new Map();
    this.rtt = null;                 // measured round-trip time to the service, ms
    setInterval(() => this.ping(), 3000);
  }

  ping() {
    if (!this.online) return;
    this.send({ t: 'ping', id: performance.now(), rtt: this.rtt });
  }

  get token() { return localStorage.getItem(TOKEN_KEY); }
  set token(t) { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY); }

  start() {
    if (!this.token) { this.emit('needpin', { msg: 'Enter PIN' }); return; }
    this.open();
  }

  login(pin) { this.pin = pin; this.open(); }

  open() {
    clearTimeout(this.reconnectTimer);
    if (this.ws && this.ws.readyState <= 1) this.ws.close();
    this.emit('status', { text: 'connecting …', level: 'warn' });
    const ws = new WebSocket(this.url);
    this.ws = ws;
    ws.onopen = () => {
      const hello = this.pin ? { t: 'hello', pin: this.pin } : { t: 'hello', token: this.token };
      ws.send(JSON.stringify(hello));
    };
    ws.onmessage = (ev) => this.receive(JSON.parse(ev.data));
    ws.onclose = () => {
      if (this.ws !== ws) return;
      const was = this.online;
      this.online = false;
      this.emit('offline', {});
      if (this.needPin) return;
      this.emit('status', { text: 'disconnected – reconnecting', level: 'bad' });
      this.reconnectTimer = setTimeout(() => this.open(), this.retry);
      this.retry = was ? 500 : Math.min(this.retry * 2, 5000);
    };
  }

  receive(m) {
    switch (m.t) {
      case 'welcome':
        if (m.token) this.token = m.token;
        this.pin = null;
        this.needPin = false;
        this.online = true;
        this.retry = 500;
        this.state = m.snapshot;
        this.device = m.device;
        this.scenes = m.scenes || [];
        this.config = m.config || {};
        this.you = m.you;
        this.emit('status', { text: 'connected', level: 'ok' });
        this.emit('snapshot', { state: this.state });
        this.emit('device', this.device);
        this.emit('scenes', this.scenes);
        this.emit('config', this.config);
        setTimeout(() => this.ping(), 200);
        break;
      case 'snapshot':
        this.state = m.snapshot;
        this.emit('snapshot', { state: this.state });
        break;
      case 'changed':
        for (const [p, v] of m.c) {
          // Own changes come back as an echo, throttled and delayed. While this browser
          // is changing the path itself, the local value wins.
          if (!m.force && performance.now() - (this.lastLocal.get(p) || -1e9) < ECHO_IGNORE_MS) continue;
          setPath(this.state, p, v);
          this.emit('change', { path: p, value: v });
        }
        break;
      case 'device':
        this.device = m;
        this.emit('device', m);
        break;
      case 'meter':
        this.emit('meter', m);
        break;
      case 'scenes':
        this.scenes = m.list;
        this.emit('scenes', m.list);
        break;
      case 'pong':
        if (typeof m.id === 'number') {
          this.rtt = Math.round((performance.now() - m.id) * 10) / 10;
          this.emit('status', { text: `connected · ${Math.round(this.rtt)} ms`, level: 'ok' });
        }
        break;
      case 'clients':
        this.clients = m.list;
        this.emit('clients', m.list);
        break;
      case 'config':
        this.config = { start: m.start, addresses: m.addresses || [] };
        this.emit('config', this.config);
        break;
      case 'pin.changed':
        this.token = m.token;
        this.emit('pinchanged', {});
        break;
      case 'error':
        if (m.code === 'auth' || m.code === 'locked') {
          this.token = null;
          this.pin = null;
          this.needPin = true;
          this.emit('needpin', { msg: m.msg, error: true });
        } else {
          if (m.p && m.v !== undefined && this.state) {          // revert the rejected value
            setPath(this.state, m.p, m.v);
            this.emit('change', { path: m.p, value: m.v });
          }
          this.emit('error', m);
        }
        break;
    }
  }

  send(obj) {
    if (this.online && this.ws.readyState === 1) this.ws.send(JSON.stringify(obj));
  }

  // Set a value: immediately in the browser, throttled to the service. The last value always arrives.
  // extra: additional fields for the message, e.g. { single: true } for a fader without its group
  set(path, value, extra) {
    if (!this.online) return;
    if (extra) this.extra.set(path, extra); else this.extra.delete(path);
    this.lastLocal.set(path, performance.now());
    setPath(this.state, path, value);
    this.emit('change', { path, value, local: true });
    const now = performance.now();
    const last = this.lastSent.get(path) || 0;
    if (now - last >= SEND_INTERVAL && !this.delayed.has(path)) {
      this.lastSent.set(path, now);
      this.send({ t: 'set', p: path, v: value, ...extra });
      return;
    }
    clearTimeout(this.delayed.get(path)?.timer);
    const timer = setTimeout(() => {
      this.delayed.delete(path);
      this.lastSent.set(path, performance.now());
      this.send({ t: 'set', p: path, v: getPath(this.state, path), ...this.extra.get(path) });
    }, Math.max(0, SEND_INTERVAL - (now - last)));
    this.delayed.set(path, { timer });
  }

  // Set a value with explicit confirmation (external clock); not throttled.
  setConfirmed(path, value) {
    if (!this.online) return;
    this.lastLocal.set(path, performance.now());
    setPath(this.state, path, value);
    this.emit('change', { path, value, local: true });
    this.send({ t: 'set', p: path, v: value, confirm: true });
  }

  get(path) { return this.state ? getPath(this.state, path) : undefined; }

  logout() {
    this.token = null;
    this.needPin = true;
    if (this.ws) this.ws.close();
    this.emit('needpin', { msg: 'Signed out. Enter PIN' });
  }

  emit(type, detail) { this.dispatchEvent(new CustomEvent(type, { detail })); }
}

export function getPath(obj, path) {
  return path.split('.').reduce((o, k) => (o == null ? undefined : o[k]), obj);
}

export function setPath(obj, path, value) {
  const keys = path.split('.');
  let o = obj;
  for (const k of keys.slice(0, -1)) {
    if (o[k] == null || typeof o[k] !== 'object') o[k] = {};
    o = o[k];
  }
  o[keys[keys.length - 1]] = value;
}
