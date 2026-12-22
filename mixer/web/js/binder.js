// Verbindet Bedienelemente mit Pfaden im Zustand: Bedienung → conn.set, Änderungen → Anzeige.
export class Binder {
  constructor(conn) {
    this.conn = conn;
    this.map = new Map();             // Pfad → [{apply}]
    this.watchers = [];               // [{test, fn}] für Ableitungen (z. B. Solo aller Kanäle)
    conn.addEventListener('snapshot', () => this.refreshAll());
    conn.addEventListener('change', (e) => this.changed(e.detail.path, e.detail.value, e.detail.local));
  }

  // ctl hat set(v) und onChange; get/put rechnen zwischen Zustand und Anzeige um.
  control(path, ctl, { get = (v) => v, put = (v) => v } = {}) {
    ctl.onChange = (v) => this.conn.set(path, put(v));
    this.on(path, (v) => ctl.set(get(v)));
    return ctl;
  }

  on(path, apply) {
    if (!this.map.has(path)) this.map.set(path, []);
    this.map.get(path).push(apply);
    const v = this.conn.get(path);
    if (v !== undefined) apply(v);
  }

  watch(test, fn) { this.watchers.push({ test, fn }); }

  changed(path, value, local) {
    for (const apply of this.map.get(path) || []) apply(value, local);
    for (const w of this.watchers) if (w.test(path)) w.fn(path, value);
  }

  refreshAll() {
    for (const [path, list] of this.map) {
      const v = this.conn.get(path);
      if (v !== undefined) for (const apply of list) apply(v);
    }
    for (const w of this.watchers) w.fn(null, null);
  }
}
