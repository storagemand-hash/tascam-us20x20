// Controls after design variant B: knob, fader, meter, button, pan, flyout tab.
//
// All controls work on a list of allowed values (values) and report changes via onChange.
// Mouse and touch input via Pointer Events:
//   drag (knob vertically or horizontally, fader vertically, pan horizontally), Shift = fine
//   mouse wheel: one step per notch
//   double-click or double-tap: default value
//   keyboard: arrows one step, Page Up/Down five steps, Home/End limits
// Several fingers on several controls at once work because each control captures its pointer.

export const SCALE = { value: 1 };       // stage scale, set by app.js

const DOUBLE_TAP_MS = 320;
const DRAG_FULL_PX = 220;                // stage pixels for the full travel of a knob

// --- Helpers --------------------------------------------------------------------------------
export function el(tag, cls, attrs = {}) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'text') e.textContent = v;
    else if (k === 'style') Object.assign(e.style, v);
    else e.setAttribute(k, v);
  }
  return e;
}

export function range(min, max, step = 1) {
  const out = [];
  for (let v = min; v <= max + 1e-9; v += step) out.push(Math.round(v * 1000) / 1000);
  return out;
}

const sameValue = (a, b) => a === b || (typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) < 1e-9);

function mix(hex, t, to) {
  const h = (s, i) => parseInt(s.slice(i, i + 2), 16);
  const a = [1, 3, 5].map((i) => h(hex, i)), b = [1, 3, 5].map((i) => h(to, i));
  return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, '0')).join('');
}
export const capGradient = (c) =>
  `radial-gradient(circle at 35% 30%, ${mix(c, 0.55, '#ffffff')} 0%, ${c} 45%, ${mix(c, 0.45, '#000000')} 100%)`;

// Formatting as in the design
export const fmt = {
  sign: (v) => (v > 0 ? '+' + v : v < 0 ? '−' + -v : '0'),
  db: (v) => (v == null ? '−∞' : fmt.sign(v)),
  hz: (f) => (f >= 1000 ? String(f / 1000) + 'k' : String(f)),
  dec: (v) => String(v),
};

// Fader curve from the design: dB → fraction from the top (0 = +6 dB, 1 = −∞)
const MARKS = [[6, 0], [0, 0.16], [-5, 0.28], [-10, 0.4], [-20, 0.58], [-30, 0.71], [-40, 0.81], [-60, 0.92], [-96, 0.985]];
export function faderPos(v) {
  if (v == null) return 1;
  for (let i = 0; i < MARKS.length - 1; i++) {
    const [a, pa] = MARKS[i], [b, pb] = MARKS[i + 1];
    if (v <= a && v >= b) return pa + ((pb - pa) * (a - v)) / (a - b);
  }
  return v > 6 ? 0 : 1;
}
export const FADER_MARKS = [[6, 0], [0, 0.16], [-5, 0.28], [-10, 0.4], [-20, 0.58], [-30, 0.71], [-40, 0.81], [-60, 0.92], [null, 1]];
export const DB_VALUES = [null, ...range(-96, 6)];      // Fader, AUX, RETURN, AUX MASTER

// --- Base class for controls with a value list ---------------------------------------------------
class ValueControl {
  constructor(root, { values, value, def, onChange, label, format = String, pos }) {
    this.root = root;
    this.values = values;
    this.def = def === undefined ? values[0] : def;
    this.onChange = onChange || (() => {});
    this.format = format;
    this.pos = pos;                      // optional: value → fraction 0 … 1 (otherwise linear by index)
    this.index = 0;
    this.disabled = false;
    root.tabIndex = 0;
    root.setAttribute('role', 'slider');
    if (label) root.setAttribute('aria-label', label);
    root.setAttribute('aria-valuemin', 0);
    root.setAttribute('aria-valuemax', values.length - 1);
    root.style.touchAction = 'none';
    this.lastTap = 0;
    root.addEventListener('pointerdown', (e) => this.down(e));
    root.addEventListener('wheel', (e) => this.wheel(e), { passive: false });
    root.addEventListener('keydown', (e) => this.key(e));
    this.set(value === undefined ? this.def : value);
  }

  get value() { return this.values[this.index]; }

  frac(i = this.index) {
    return this.pos ? this.pos(this.values[i]) : i / Math.max(1, this.values.length - 1);
  }

  indexOf(v) {
    let i = this.values.findIndex((x) => sameValue(x, v));
    if (i < 0 && typeof v === 'number') {             // nearest value
      let best = Infinity;
      this.values.forEach((x, j) => {
        if (typeof x === 'number' && Math.abs(x - v) < best) { best = Math.abs(x - v); i = j; }
      });
    }
    return Math.max(0, i);
  }

  // Set from outside (service): no onChange
  set(v) {
    if (this.dragging) { this.pendingExternal = v; return; }
    this.index = this.indexOf(v);
    this.render();
    this.aria();
  }

  // Change by user input
  change(i) {
    i = Math.max(0, Math.min(this.values.length - 1, i));
    if (i === this.index) return;
    this.index = i;
    this.render();
    this.aria();
    this.onChange(this.value);
  }

  aria() {
    this.root.setAttribute('aria-valuenow', this.index);
    this.root.setAttribute('aria-valuetext', this.format(this.value));
  }

  setDisabled(d) { this.disabled = d; this.root.classList.toggle('disabled', d); }

  down(e) {
    if (this.disabled || e.button > 0) return;
    e.preventDefault();
    this.root.focus({ preventScroll: true });
    const now = performance.now();
    if (now - this.lastTap < DOUBLE_TAP_MS) {
      this.lastTap = 0;
      this.change(this.indexOf(this.def));
      return;
    }
    this.lastTap = now;
    this.root.setPointerCapture(e.pointerId);
    this.dragging = { id: e.pointerId, x: e.clientX, y: e.clientY, startFrac: this.frac(), moved: false };
    this.root.classList.add('active');
    const move = (ev) => {
      if (ev.pointerId !== this.dragging?.id) return;
      const dx = (ev.clientX - this.dragging.x) / SCALE.value;
      const dy = (ev.clientY - this.dragging.y) / SCALE.value;
      if (Math.abs(dx) + Math.abs(dy) > 3) { this.dragging.moved = true; this.lastTap = 0; }
      const f = this.dragFrac(this.dragging.startFrac, dx, dy, ev.shiftKey);
      this.change(this.indexForFrac(f));
    };
    const up = (ev) => {
      if (ev.pointerId !== this.dragging?.id) return;
      this.root.removeEventListener('pointermove', move);
      this.root.removeEventListener('pointerup', up);
      this.root.removeEventListener('pointercancel', up);
      this.dragging = null;
      this.root.classList.remove('active');
      if (this.pendingExternal !== undefined) {         // value from the service that arrived while dragging
        const v = this.pendingExternal;
        this.pendingExternal = undefined;
        if (!sameValue(v, this.value)) this.set(v);
      }
    };
    this.root.addEventListener('pointermove', move);
    this.root.addEventListener('pointerup', up);
    this.root.addEventListener('pointercancel', up);
  }

  indexForFrac(f) {
    f = Math.max(0, Math.min(1, f));
    if (!this.pos) return Math.round(f * (this.values.length - 1));
    let best = 0, bd = Infinity;
    this.values.forEach((v, i) => {
      const d = Math.abs(this.pos(v) - f);
      if (d < bd) { bd = d; best = i; }
    });
    return best;
  }

  wheel(e) {
    if (this.disabled) return;
    e.preventDefault();
    // Mouse wheel: one step per notch. Touchpad (small pixel steps): accumulate up to 40 px.
    let step = 0;
    if (e.deltaMode !== 0 || Math.abs(e.deltaY) >= 40) {
      step = Math.sign(e.deltaY);
    } else {
      this.wheelAcc = (this.wheelAcc || 0) + e.deltaY;
      if (Math.abs(this.wheelAcc) >= 40) { step = Math.sign(this.wheelAcc); this.wheelAcc = 0; }
    }
    if (step) this.change(this.index - step * this.wheelDir());
  }

  wheelDir() { return 1; }

  key(e) {
    if (this.disabled) return;
    const k = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1, PageUp: 5, PageDown: -5 }[e.key];
    if (k) { e.preventDefault(); this.change(this.index + k * this.wheelDir()); }
    else if (e.key === 'Home') { e.preventDefault(); this.change(0); }
    else if (e.key === 'End') { e.preventDefault(); this.change(this.values.length - 1); }
    else if (e.key === 'Enter' || e.key === 'Delete') { e.preventDefault(); this.change(this.indexOf(this.def)); }
  }
}

// --- Knob ------------------------------------------------------------------------------------
// Built as in the design: ribbed rim, domed cap, pointer line. Optional caption and value.
export class Knob extends ValueControl {
  constructor(opts) {
    const { size = 30, cap = '#5b616b', pointer = '#ffffff', label = '', showValue = true, valueClass = '' } = opts;
    const wrap = el('div', 'knob-wrap');
    if (opts.caption) wrap.append(el('span', 'knob-caption', { text: opts.caption }));
    const root = el('div', 'knob', { style: { width: size + 'px', height: size + 'px' } });
    const body = el('div', 'knob-body');
    const capEl = el('div', 'knob-cap', { style: { background: capGradient(cap) } });
    const ptr = el('div', 'knob-ptr', { style: { background: pointer } });
    body.append(capEl, ptr);
    root.append(body);
    wrap.append(root);
    let valEl = null;
    if (showValue) { valEl = el('span', 'knob-value ' + valueClass); wrap.append(valEl); }
    super(root, { ...opts, label: label || opts.caption });
    this.wrap = wrap;
    this.body = body;
    this.valEl = valEl;
    this.render();
  }

  dragFrac(start, dx, dy, fine) {
    return start + ((dx - dy) / DRAG_FULL_PX) * (fine ? 0.2 : 1);
  }

  render() {
    if (!this.body) return;
    const f = this.pos ? 1 - this.pos(this.value) : this.frac();
    this.body.style.transform = `rotate(${Math.round(-135 + 270 * Math.max(0, Math.min(1, f)))}deg)`;
    if (this.valEl) this.valEl.textContent = this.format(this.value);
  }

  indexForFrac(f) { return super.indexForFrac(this.pos ? 1 - f : f); }
  frac(i = this.index) { return this.pos ? 1 - this.pos(this.values[i]) : super.frac(i); }
}

// --- Fader -----------------------------------------------------------------------------------
// Vertical channel fader with scale; cap white or red (master). Values in dB, None = −∞.
export class Fader extends ValueControl {
  constructor(opts) {
    const { red = false, height, width = 26, label = 'Fader' } = opts;
    const root = el('div', 'fader' + (red ? ' fader-red' : ''), { style: { width: width + 'px' } });
    if (height) root.style.height = height + 'px';
    const track = el('div', 'fader-track');
    const cap = el('div', 'fader-cap');
    root.append(track, cap);
    super(root, { values: DB_VALUES, def: 0, pos: faderPos, format: fmt.db, ...opts, label });
    this.cap = cap;
    this.render();
  }

  dragFrac(start, dx, dy, fine) {
    const h = this.root.clientHeight * 0.94;
    return start + (dy / h) * (fine ? 0.2 : 1);
  }

  wheelDir() { return 1; }

  // Fader: higher index = louder, position from the top
  indexForFrac(f) {
    f = Math.max(0, Math.min(1, f));
    let best = 0, bd = Infinity;
    this.values.forEach((v, i) => {
      const d = Math.abs(faderPos(v) - f);
      if (d < bd) { bd = d; best = i; }
    });
    return best;
  }

  frac(i = this.index) { return faderPos(this.values[i]); }

  render() {
    if (!this.cap) return;
    this.cap.style.top = `${3 + 94 * faderPos(this.value)}%`;
  }
}

export function faderScale(marks = FADER_MARKS) {
  const box = el('div', 'fader-scale');
  for (const [v, t] of marks) box.append(el('span', '', { text: fmt.db(v), style: { top: `${3 + 94 * t}%` } }));
  return box;
}

// --- Pan -------------------------------------------------------------------------------------
export class Pan extends ValueControl {
  constructor(opts) {
    const root = el('div', 'pan');
    const head = el('div', 'pan-head');
    head.append(el('span', '', { text: 'L' }), el('span', '', { text: 'PAN' }), el('span', '', { text: 'R' }));
    const lane = el('div', 'pan-lane');
    const dot = el('div', 'pan-dot');
    lane.append(el('div', 'pan-track'), el('div', 'pan-center'), dot);
    root.append(head, lane);
    super(root, {
      values: range(-20, 20), def: 0, label: 'Pan',
      format: (v) => (v === 0 ? 'C' : v < 0 ? 'L' + -v : 'R' + v), ...opts,
    });
    this.dot = dot;
    this.lane = lane;
    this.render();
  }

  dragFrac(start, dx, dy, fine) {
    return start + (dx / (this.lane.clientWidth || 80)) * (fine ? 0.2 : 1);
  }

  render() { if (this.dot) this.dot.style.left = `${this.frac() * 100}%`; }
}

// --- Button ----------------------------------------------------------------------------------
// Styles as in the design: grey, dark, lit (green), solo (yellow), mute (red), phase (blue),
// link (orange), lcf (light blue), pre, post.
export class Toggle {
  constructor({ text, label, style = 'grey', onStyle = 'lit', offStyle, value = false, onChange, cls = '' }) {
    this.root = el('button', `btn3d ${cls}`, { type: 'button', text });
    if (label) this.root.setAttribute('aria-label', label);
    this.onStyle = onStyle;
    this.offStyle = offStyle || style;
    this.onChange = onChange || (() => {});
    this.root.style.touchAction = 'manipulation';
    this.root.addEventListener('click', () => { if (!this.disabled) this.toggle(); });
    this.set(value);
  }

  toggle() { this.set(!this.value); this.onChange(this.value); }

  set(v) {
    this.value = !!v;
    this.root.dataset.style = this.value ? this.onStyle : this.offStyle;
    this.root.classList.toggle('on', this.value);
    this.root.setAttribute('aria-pressed', this.value);
  }

  setDisabled(d) { this.disabled = d; this.root.classList.toggle('disabled', d); }
}

// Button that cycles through several states, e.g. AUX tap OFF → PRE → POST.
export class Cycle {
  constructor({ states, value, onChange, label, cls = '' }) {
    this.states = states;                // [{value, text, style}]
    this.root = el('button', `btn3d ${cls}`, { type: 'button' });
    if (label) this.root.setAttribute('aria-label', label);
    this.onChange = onChange || (() => {});
    this.root.style.touchAction = 'manipulation';
    this.root.addEventListener('click', () => {
      if (this.disabled) return;
      const i = this.states.findIndex((s) => s.value === this.value);
      this.set(this.states[(i + 1) % this.states.length].value);
      this.onChange(this.value);
    });
    this.set(value ?? states[0].value);
  }

  set(v) {
    const s = this.states.find((x) => x.value === v) || this.states[0];
    this.value = s.value;
    this.root.textContent = s.text;
    this.root.dataset.style = s.style;
  }

  setDisabled(d) { this.disabled = d; this.root.classList.toggle('disabled', d); }
}

// --- Flyout tab (narrow button with a triangle at the panel edge) --------------------------------
export class Flap {
  constructor({ light = false, label, onToggle }) {
    this.root = el('button', 'flap' + (light ? ' flap-light' : ''), { type: 'button' });
    if (label) this.root.setAttribute('aria-label', label);
    this.root.innerHTML = '<svg width="6" height="9" viewBox="0 0 6 9" aria-hidden="true"><path d="M0 0 L6 4.5 L0 9 Z"/></svg>';
    this.root.style.touchAction = 'manipulation';
    this.root.addEventListener('click', () => onToggle && onToggle());
    this.set(false);
  }

  set(open) {
    this.open = open;
    this.root.classList.toggle('open', open);
    this.root.setAttribute('aria-expanded', open);
  }
}

// --- Meter -----------------------------------------------------------------------------------
// Segmented level meter with peak hold. Drawn via MeterBank in one
// requestAnimationFrame pass for all meters.
const METER_FLOOR = -60;
export function meterFrac(db) { return db <= METER_FLOOR ? 0 : Math.min(1, 1 - db / METER_FLOOR); }
export function rawToDb(raw) { return raw > 0 ? 20 * Math.log10(raw / 32767) : -Infinity; }

export class Meter {
  constructor({ width = 6, cls = '' } = {}) {
    this.root = el('div', 'meter ' + cls, { 'aria-hidden': 'true', style: { width: width + 'px' } });
    this.cover = el('div', 'meter-cover');
    this.peakEl = el('div', 'meter-peak');
    this.root.append(this.cover, el('div', 'meter-grid'), this.peakEl);
    this.target = -Infinity;
    this.shown = -Infinity;
    this.peak = -Infinity;
    this.peakTime = 0;
    MeterBank.add(this);
  }

  setDb(db) { this.target = db; }

  tick(now, dt) {
    // fast attack, slow release (about 24 dB/s), hold the peak for 1.5 s
    if (this.target >= this.shown) this.shown = this.target;
    else this.shown = Math.max(this.target, this.shown - 24 * dt);
    if (this.shown >= this.peak || now - this.peakTime > 1500) {
      this.peak = this.shown;
      this.peakTime = now;
    }
    const f = meterFrac(this.shown), p = meterFrac(this.peak);
    if (f !== this.lastF) { this.cover.style.height = `${(1 - f) * 100}%`; this.lastF = f; }
    if (p !== this.lastP) {
      this.peakEl.style.bottom = `${p * 100}%`;
      this.peakEl.style.opacity = p > 0 ? 1 : 0;
      this.lastP = p;
    }
  }
}

export const MeterBank = {
  meters: new Set(),
  running: false,
  last: 0,
  add(m) {
    this.meters.add(m);
    if (!this.running) { this.running = true; requestAnimationFrame((t) => this.frame(t)); }
  },
  frame(now) {
    const dt = this.last ? Math.min(0.1, (now - this.last) / 1000) : 0;
    this.last = now;
    for (const m of this.meters) {
      if (m.root.isConnected && m.root.offsetParent !== null) m.tick(now, dt);
    }
    requestAnimationFrame((t) => this.frame(t));
  },
};

// --- Compressor gain reduction bar (orange, from the right) ------------------------------------
export class GrBar {
  constructor() {
    this.root = el('div', 'gr-bar', { 'aria-hidden': 'true' });
    this.fill = el('div', 'gr-fill');
    this.root.append(this.fill);
  }

  setDb(reduction) { this.fill.style.width = `${Math.max(0, Math.min(1, reduction / 20)) * 100}%`; }
}
