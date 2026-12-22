// Seite „Ausgänge“ nach entwurf/Outputs2.dc.html: je Ausgang eine Quelle, Standard-Belegungen, PC → Stereo-Bus.
import { el } from './controls.js';

const COL = { master: '#d8443a', aux1: '#c6b6ee', aux: '#8fd0ee', pc: '#9ee6b8' };
const SOCK = {
  line: 'radial-gradient(circle,#0b0d10 0 22%,#9aa3ae 23% 30%,#2a2f36 31% 58%,#c9ced6 59% 66%,#5b616b 67%)',
  coax: 'radial-gradient(circle,#0b0d10 0 14%,#d9b44a 15% 26%,#2a2f36 27% 58%,#c9ced6 59% 66%,#5b616b 67%)',
  opt: 'radial-gradient(circle,#05070a 0 32%,#3a3f47 33% 52%,#1a1d22 53%)',
};
const KEY = { 'AUDIO I/F': 'audio', MIXER: 'mixer' };

export const DEFAULTS = {
  audio: Object.fromEntries(Array.from({ length: 20 }, (_, i) => [String(i + 1), `pc:${i + 1}`])),
  mixer: Object.fromEntries(Array.from({ length: 20 }, (_, i) => {
    const o = i + 1;
    if (o === 1 || o === 11) return [String(o), 'master:L'];
    if (o === 2 || o === 12) return [String(o), 'master:R'];
    return [String(o), `aux:${((i - (o > 12 ? 4 : 2)) % 4) + 1}`];
  })),
};

export function srcName(s) {
  const [t, n] = String(s).split(':');
  if (t === 'master') return `Stereo-Master ${n}`;
  if (t === 'aux') return `AUX ${n}${n === '1' ? ' · Reverb' : ''}`;
  return `Computer ${n}`;
}
function srcColor(s) {
  const [t, n] = String(s).split(':');
  return t === 'master' ? COL.master : t === 'aux' ? (n === '1' ? COL.aux1 : COL.aux) : COL.pc;
}

export function createOutputs(binder, conn, { onSave }) {
  const root = el('div', 'out-page');
  const main = el('div', 'out-main');
  const side = el('aside', 'out-side');
  root.append(main, side);

  // Welche Tabelle gerade gilt, hängt von der Betriebsart ab.
  const routeKey = () => KEY[conn.device.mode] || 'audio';
  let openOut = null;
  const rows = {};

  function closePicker() {
    if (openOut == null) return;
    rows[openOut].picker.hidden = true;
    rows[openOut].btn.classList.remove('open');
    openOut = null;
  }
  function openPicker(o) {
    const was = openOut;
    closePicker();
    if (was === o) return;
    openOut = o;
    renderPicker(o);
    rows[o].picker.hidden = false;
    rows[o].btn.classList.add('open');
  }
  function choose(o, src) {
    conn.set(`route.${routeKey()}.${o}`, src);
    closePicker();
  }
  function renderPicker(o) {
    const cur = conn.get(`route.${routeKey()}.${o}`);
    const pk = rows[o].picker;
    pk.replaceChildren(el('span', 'out-pktitle', { text: `QUELLE FÜR ${rows[o].label}` }));
    const group = (title, cols, items) => {
      const g = el('div', 'out-pkgroup');
      const grid = el('div', 'out-pkgrid');
      grid.style.gridTemplateColumns = `repeat(${cols}, minmax(0, 1fr))`;
      for (const [src, txt] of items) {
        const b = el('button', 'out-pkbtn', { type: 'button', text: txt, 'aria-pressed': String(src === cur) });
        if (src === cur) b.style.setProperty('--sel', srcColor(src));
        b.addEventListener('click', () => choose(o, src));
        grid.append(b);
      }
      g.append(el('span', 'out-pkhead', { text: title }), grid);
      pk.append(g);
    };
    group('STEREO-MASTER', 2, [['master:L', 'L'], ['master:R', 'R']]);
    group('AUX', 4, [1, 2, 3, 4].map((n) => [`aux:${n}`, n === 1 ? '1 · REV' : String(n)]));
    group('COMPUTER', 10, Array.from({ length: 20 }, (_, k) => [`pc:${k + 1}`, String(k + 1)]));
  }

  function row(o, label, sub, kind) {
    const r = el('div', 'out-row');
    const sock = el('div', 'out-sock', { 'aria-hidden': 'true' });
    sock.style.background = SOCK[kind];
    if (kind === 'opt') sock.style.borderRadius = '5px';
    const txt = el('div', 'out-label');
    txt.append(el('span', 'out-lname', { text: label }), el('span', 'out-lsub', { text: sub }));
    const arrow = el('span', 'out-arrow', { 'aria-hidden': 'true', text: '←' });
    const btn = el('button', 'out-src', { type: 'button', 'aria-label': `Quelle für ${label} wählen`, 'aria-haspopup': 'true' });
    const dot = el('span', 'out-dot', { 'aria-hidden': 'true' });
    const name = el('span', 'out-srcname');
    btn.append(dot, name, el('span', 'out-caret', { 'aria-hidden': 'true', text: '▾' }));
    btn.addEventListener('click', (e) => { e.stopPropagation(); openPicker(o); });
    const picker = el('div', 'out-picker' + ((o - 1) % 10 >= 5 ? ' up' : ''));
    picker.hidden = true;
    picker.addEventListener('click', (e) => e.stopPropagation());
    r.append(sock, txt, arrow, btn, picker);
    rows[o] = { label, btn, dot, name, picker };
    return r;
  }

  function panel(title, note, children) {
    const s = el('section', 'out-panel');
    const h = el('div', 'out-phead');
    h.append(el('h2', '', { text: title }), el('span', '', { text: note }));
    s.append(h, ...children);
    return s;
  }
  const SUB = { 1: 'PHONES 1 · MONITOR', 2: 'PHONES 2 · MONITOR' };
  const col1 = el('div', 'out-col');
  col1.append(panel('LINE OUT', 'Ausgänge 1–10',
    Array.from({ length: 10 }, (_, i) => row(i + 1, `LINE OUT ${i + 1}`, SUB[i + 1] || 'symmetrisch', 'line'))));
  const col2 = el('div', 'out-col');
  col2.append(panel('COAX', 'Ausgänge 11–12', [row(11, 'COAX L', 'S/PDIF', 'coax'), row(12, 'COAX R', 'S/PDIF', 'coax')]),
    panel('OPTICAL', 'Ausgänge 13–20', Array.from({ length: 8 }, (_, k) => row(13 + k, `OPTICAL ${k + 1}`, 'ADAT', 'opt'))));
  main.append(col1, col2);
  document.addEventListener('click', closePicker);

  function renderRows() {
    const key = routeKey();
    for (let o = 1; o <= 20; o++) {
      const s = conn.get(`route.${key}.${o}`);
      if (s === undefined) continue;
      rows[o].name.textContent = srcName(s);
      rows[o].dot.style.background = srcColor(s);
    }
    if (openOut != null) renderPicker(openOut);
    modeNote.textContent = conn.device.mode === 'MIC PRE'
      ? 'MIC PRE: Das Gerät leitet hier fest weiter. Angezeigt und bearbeitet wird die Belegung für AUDIO I/F.'
      : `Belegung für den Betrieb ${conn.device.mode || 'AUDIO I/F'}. Jede Betriebsart hat ihre eigene.`;
  }
  binder.watch((p) => p === null || p.startsWith('route.'), renderRows);
  conn.addEventListener('device', renderRows);

  // --- rechte Spalte ---------------------------------------------------------------------------
  const pre = el('section', 'out-sec');
  pre.append(el('h2', '', { text: 'STANDARD-BELEGUNG' }));
  const preset = (title, text, key) => {
    const b = el('button', 'out-preset', { type: 'button' });
    b.append(el('span', 'out-ptitle', { text: title }), el('span', 'out-ptext', { text }));
    b.addEventListener('click', () => {
      const k = routeKey();
      for (const [o, s] of Object.entries(DEFAULTS[key])) if (conn.get(`route.${k}.${o}`) !== s) conn.set(`route.${k}.${o}`, s);
    });
    return b;
  };
  const modeNote = el('p', 'out-note');
  pre.append(preset('AUDIO I/F', 'Ausgang n ← Computer n', 'audio'),
    preset('MIXER', 'LINE OUT 1/2 und COAX ← Master, Rest ← AUX 1–4', 'mixer'), modeNote);

  const bus = el('section', 'out-sec');
  const bh = el('div', 'out-switchrow');
  const bt = el('h2');
  bt.append('COMPUTER OUT', el('br'), 'TO STEREO BUS');
  bh.append(bt, switchCtl(binder, 'device.pc_stereo', 'Computer Out to Stereo BUS'));
  bus.append(bh, el('p', 'out-note', { text: 'Computer-Kanäle zusätzlich auf den Stereo-Master: ungerade links, gerade rechts.' }));

  const leg = el('section', 'out-sec');
  leg.append(el('h2', '', { text: 'QUELLEN' }));
  for (const [c, t] of [[COL.master, 'Stereo-Master L/R'], [COL.aux1, 'AUX 1 · Reverb'], [COL.aux, 'AUX 2–4'], [COL.pc, 'Computer 1–20 (USB)']]) {
    const l = el('div', 'out-legend');
    const d = el('span', 'out-dot', { 'aria-hidden': 'true' });
    d.style.background = c;
    l.append(d, el('span', '', { text: t }));
    leg.append(l);
  }
  leg.append(el('p', 'out-note', { text: 'Jeder Ausgang hat genau eine Quelle. PHONES 1 und 2 hören LINE OUT 1/2.' }));

  const save = saveBox(onSave);
  side.append(pre, bus, leg, el('div', 'out-spacer'), save.root);
  return { root, setUnsaved: save.set };
}

// Kippschalter wie im Entwurf, an einen Wahr/Falsch-Pfad gebunden.
export function switchCtl(binder, path, label) {
  const b = el('button', 'switch', { type: 'button', role: 'switch', 'aria-label': label, 'aria-checked': 'false' });
  b.append(el('span', 'switch-knob'));
  let on = false;
  b.addEventListener('click', () => binder.conn.set(path, !on));
  binder.on(path, (v) => { on = !!v; b.setAttribute('aria-checked', String(on)); b.classList.toggle('on', on); });
  return b;
}

// Speicher-Hinweis mit Knopf, wie unten im Master.
export function saveBox(onSave) {
  const root = el('section', 'ms-save');
  const line = el('div', 'ms-saveline');
  const dot = el('span', 'ms-dot');
  const txt = el('span', 'ms-savetxt', { text: '–' });
  line.append(dot, txt);
  const btn = el('button', 'ms-savebtn', { type: 'button', text: 'Im Gerät speichern …' });
  btn.addEventListener('click', onSave);
  root.append(line, btn);
  return {
    root,
    set(unsaved, connected) {
      dot.classList.toggle('pending', !!unsaved);
      txt.textContent = !connected ? 'Gerät nicht verbunden'
        : unsaved ? 'Änderungen noch nicht im Gerät gespeichert' : 'Stand ist im Gerät gespeichert';
      btn.disabled = !connected;
    },
  };
}
