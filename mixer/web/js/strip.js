// Kanalzug nach entwurf/Strip2.dc.html: COMP, EQ, AUX, Pan, Fader mit S/M/Ø, Nummer und Name.
import {
  el, range, fmt, faderPos, DB_VALUES, SCALE, Knob, Fader, Pan, Toggle, Cycle, Flap, Meter, GrBar, faderScale, rawToDb,
} from './controls.js';

export const FREQ = [32, 40, 50, 60, 70, 80, 90, 100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 600, 700,
  800, 850, 900, 950, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000, 2200, 2400, 2600, 2800, 3000,
  3200, 3400, 3600, 3800, 4000, 4500, 5000, 5500, 6000, 6500, 7000, 7500, 8000, 9000, 10000, 11000, 12000, 13000,
  14000, 15000, 16000, 17000, 18000];
export const QS = [0.25, 0.5, 1, 2, 4, 8, 16];
export const RATIOS = [1, 1.1, 1.3, 1.5, 1.7, 2, 2.5, 3, 3.5, 4, 5, 6, 8, 16, 'inf'];
const SOURCES = ['MIC/INST', 'MIC/INST', 'MIC/LINE', 'MIC/LINE', 'MIC/LINE', 'MIC/LINE', 'MIC/LINE', 'MIC/LINE', 'LINE',
  'LINE', 'COAX L', 'COAX R', 'OPT 1', 'OPT 2', 'OPT 3', 'OPT 4', 'OPT 5', 'OPT 6', 'OPT 7', 'OPT 8'];
const RED = '#d8443a', EQC = '#5b616b', QC = '#7a818b';
const AUXC = ['#c6b6ee', '#8fd0ee', '#8fd0ee', '#8fd0ee'];
const BANDS = [[4, 'HI'], [3, 'HM'], [2, 'LM'], [1, 'LO']];
const EQ_START = { 1: { freq: 80 }, 2: { freq: 300, q: 1 }, 3: { freq: 1200, q: 1 }, 4: { freq: 5000 } };
const ratioText = (v) => (v === 'inf' ? '∞:1' : fmt.dec(v) + ':1');

// Nur ein Klappfeld auf einmal offen; ein Tipp auf eine Kanalnummer schließt alle.
export const Flyouts = {
  open: null,                          // {ch, which}
  listeners: new Set(),
  toggle(ch, which) {
    this.open = this.open && this.open.ch === ch && this.open.which === which ? null : { ch, which };
    this.listeners.forEach((f) => f(this.open));
  },
  closeAll() { this.open = null; this.listeners.forEach((f) => f(null)); },
};

// Gruppen: verschmolzene Namensfelder, Abgleich-Modus (nur in diesem Browser)
export function setupGroups(strips, binder, conn) {
  const abgleich = new Set();                          // erste Kanäle der Gruppen im Abgleich
  function groupOf(n) {
    let a = n, b = n;
    while (a > 1 && conn.get(`link.${a - 1}`)) a--;
    while (b < 20 && conn.get(`link.${b}`)) b++;
    return Array.from({ length: b - a + 1 }, (_, i) => a + i);
  }
  function render() {
    if (!conn.state) return;
    const leads = new Set();
    for (const s of Object.values(strips)) {
      const g = groupOf(s.n);
      if (g.length > 1) leads.add(g[0]);
      s.setGroup(g, g.length > 1 && abgleich.has(g[0]), () => {
        abgleich.has(g[0]) ? abgleich.delete(g[0]) : abgleich.add(g[0]);
        render();
      });
    }
    for (const l of [...abgleich]) if (!leads.has(l)) abgleich.delete(l);
  }
  binder.watch((p) => p === null || p.startsWith('link.'), render);
}

export function createStrip(n, binder, conn) {
  const p = (s) => `ch.${n}.${s}`;
  const root = el('div', 'strip', { 'data-ch': n });

  // --- COMP ----------------------------------------------------------------------------------
  const comp = el('section', 'st-comp');
  const compHead = el('div', 'st-head');
  const compOn = binder.control(p('comp.on'), new Toggle({ text: 'ON', style: 'dark', onStyle: 'lit', label: `Kompressor Kanal ${n}` }));
  compHead.append(el('span', 'st-title', { text: 'COMP' }), compOn.root);
  const compKnobs = el('div', 'st-grid2');
  compKnobs.append(
    binder.control(p('comp.ratio'), new Knob({ caption: 'RATIO', values: RATIOS, def: 1, cap: RED, size: 32, format: ratioText })).wrap,
    binder.control(p('comp.gain'), new Knob({ caption: 'GAIN', values: range(0, 20), def: 0, cap: RED, size: 32, format: fmt.sign })).wrap);
  const gr = new GrBar();
  const compFlap = new Flap({ label: `Weitere Kompressor-Regler Kanal ${n}`, onToggle: () => Flyouts.toggle(n, 'comp') });
  const compFly = el('div', 'st-fly st-fly-comp');
  const compMore = el('div', 'st-grid3');
  compMore.append(
    binder.control(p('comp.threshold'), new Knob({ caption: 'THR', values: range(-32, 0), def: 0, cap: RED, size: 32, format: fmt.db })).wrap,
    binder.control(p('comp.attack'), new Knob({ caption: 'ATT ms', values: range(2, 200), def: 2, cap: QC, size: 32 })).wrap,
    binder.control(p('comp.release'), new Knob({ caption: 'REL ms', values: range(10, 1000, 10), def: 10, cap: QC, size: 32 })).wrap);
  compFly.append(el('span', 'st-title', { text: `COMP · KANAL ${n}` }), compMore);
  comp.append(compHead, compKnobs, gr.root, compFlap.root, compFly);

  // --- EQ ------------------------------------------------------------------------------------
  const eq = el('section', 'st-eq');
  const eqHead = el('div', 'st-head');
  const eqOn = binder.control(p('eq.on'), new Toggle({ text: 'ON', style: 'grey', onStyle: 'lit', label: `EQ Kanal ${n}` }));
  eqHead.append(el('span', 'st-title dark', { text: 'EQ' }), eqOn.root);
  eq.append(eqHead);
  const eqFly = el('div', 'st-fly st-fly-eq');
  eqFly.append(el('span', 'st-title dark', { text: `EQ · KANAL ${n}` }));
  const flyHead = el('div', 'st-eqgrid st-eqhead');
  flyHead.append(el('span'), el('span', '', { text: 'Hz' }), el('span', '', { text: 'Q' }));
  eqFly.append(flyHead);
  let lastLoGain = 0;
  for (const [b, name] of BANDS) {
    const row = el('div', 'st-band');
    const gainKnob = new Knob({ values: range(-12, 12), def: 0, cap: EQC, size: 30, valueClass: 'dark', format: fmt.sign, showValue: false,
      label: `EQ ${name} Gain Kanal ${n}` });
    const gainVal = el('span', 'st-bandval');
    gainKnob.onChange = (v) => conn.set(p(`eq.${b}.gain`), v);
    binder.on(p(`eq.${b}.gain`), (v) => {
      if (v == null) { gainKnob.setDisabled(true); gainVal.textContent = 'LCF'; return; }
      if (b === 1) lastLoGain = v;
      gainKnob.setDisabled(false);
      gainKnob.set(v);
      gainVal.textContent = fmt.sign(v);
    });
    const origChange = gainKnob.onChange;
    gainKnob.onChange = (v) => { gainVal.textContent = fmt.sign(v); origChange(v); };
    row.append(el('span', 'st-bandname', { text: name }), gainKnob.wrap, gainVal);
    eq.append(row);

    const frow = el('div', 'st-eqgrid');
    const fvals = b === 1 ? FREQ.slice(0, 32) : b === 4 ? FREQ.slice(32) : FREQ;
    frow.append(el('span', 'st-bandname', { text: name }),
      binder.control(p(`eq.${b}.freq`), new Knob({ values: fvals, def: EQ_START[b].freq, cap: EQC, size: 30, valueClass: 'dark', format: fmt.hz, label: `EQ ${name} Frequenz` })).wrap);
    if (b === 2 || b === 3) {
      frow.append(binder.control(p(`eq.${b}.q`), new Knob({ values: QS, def: 1, cap: QC, size: 26, valueClass: 'dark', format: fmt.dec, label: `EQ ${name} Q` })).wrap);
    } else if (b === 1) {
      const lcf = new Toggle({ text: 'LOW CUT', style: 'grey', onStyle: 'lcf', cls: 'st-lcf' });
      lcf.onChange = (on) => conn.set(p('eq.1.gain'), on ? null : lastLoGain);
      binder.on(p('eq.1.gain'), (v) => lcf.set(v == null));
      frow.append(lcf.root);
    } else {
      frow.append(el('span'));
    }
    eqFly.append(frow);
  }
  const eqFlap = new Flap({ light: true, label: `Weitere EQ-Regler Kanal ${n}`, onToggle: () => Flyouts.toggle(n, 'eq') });
  eq.append(eqFlap.root, eqFly);

  // --- AUX -----------------------------------------------------------------------------------
  const aux = el('section', 'st-aux');
  aux.append(el('span', 'st-title', { text: 'AUX' }));
  for (let a = 1; a <= 4; a++) {
    const row = el('div', 'st-auxrow');
    const knob = binder.control(p(`aux.${a}.level`), new Knob({
      values: DB_VALUES, def: null, cap: AUXC[a - 1], pointer: '#1a1d22', size: 30, pos: faderPos, format: fmt.db,
      showValue: false, label: `AUX ${a} Pegel Kanal ${n}` }));
    const val = el('span', 'st-auxval');
    binder.on(p(`aux.${a}.level`), (v) => { val.textContent = fmt.db(v); });
    const prev = knob.onChange;
    knob.onChange = (v) => { val.textContent = fmt.db(v); prev(v); };
    const tap = binder.control(p(`aux.${a}.tap`), new Cycle({
      states: [{ value: 'aus', text: 'AUS', style: 'dark' }, { value: 'pre', text: 'PRE', style: 'pre' },
        { value: 'post', text: 'POST', style: 'post' }], label: `AUX ${a} Abgriff Kanal ${n}`, cls: 'st-tap' }));
    const right = el('div', 'st-auxright');
    right.append(val, tap.root);
    row.append(el('span', 'st-auxnum', { text: String(a) }), knob.wrap, right);
    aux.append(row);
  }

  // --- Pan -----------------------------------------------------------------------------------
  const panBox = el('div', 'st-pan');
  panBox.append(binder.control(p('pan'), new Pan({ label: `Pan Kanal ${n}` })).root);

  // --- Fader ---------------------------------------------------------------------------------
  const fbox = el('div', 'st-faderbox');
  const frow = el('div', 'st-faderrow');
  const btns = el('div', 'st-sm');
  const solo = binder.control(p('solo'), new Toggle({ text: 'S', style: 'grey', onStyle: 'solo', cls: 'sq', label: `Solo Kanal ${n}` }));
  const mute = binder.control(p('mute'), new Toggle({ text: 'M', style: 'grey', onStyle: 'mute', cls: 'sq', label: `Mute Kanal ${n}` }));
  const phase = binder.control(p('phase'), new Toggle({ text: 'Ø', style: 'grey', onStyle: 'phase', cls: 'sq', label: `Phase invertieren Kanal ${n}` }));
  btns.append(solo.root, mute.root, phase.root);
  // Fader: in einer Gruppe fahren alle mit. Einzeln: lange drücken (0,5 s), Alt-Taste oder Abgleich-Modus.
  const fader = new Fader({ label: `Fader Kanal ${n}` });
  let single = false;
  const strip = { abgleich: false, grouped: false };
  fader.onChange = (v) => conn.set(p('fader'), v, single || strip.abgleich ? { einzeln: true } : undefined);
  binder.on(p('fader'), (v) => fader.set(v));
  let longTimer = null, downAt = null;
  const markSingle = (on) => { single = on; fader.root.classList.toggle('single', on || strip.abgleich); };
  fader.root.addEventListener('pointerdown', (e) => {
    downAt = { x: e.clientX, y: e.clientY };
    markSingle(e.altKey);
    clearTimeout(longTimer);
    if (strip.grouped) longTimer = setTimeout(() => { markSingle(true); navigator.vibrate?.(15); }, 500);
  });
  fader.root.addEventListener('pointermove', (e) => {
    if (longTimer && downAt && Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) / SCALE.value > 8) {
      clearTimeout(longTimer); longTimer = null;
    }
  });
  const release = () => { clearTimeout(longTimer); longTimer = null; downAt = null; markSingle(false); };
  fader.root.addEventListener('pointerup', release);
  fader.root.addEventListener('pointercancel', release);
  fader.root.addEventListener('contextmenu', (e) => e.preventDefault());   // langes Drücken am Tablet
  const meter = new Meter({ width: 6 });
  frow.append(btns, faderScale(), fader.root, meter.root);

  const tag = el('div', 'st-tag');
  const num = el('button', 'st-num', { type: 'button', text: String(n), 'aria-label': `Kanal ${n}: alle Klappfelder schließen` });
  num.addEventListener('click', () => Flyouts.closeAll());
  const name = el('input', 'st-name', { 'aria-label': `Name von Kanal ${n}`, placeholder: SOURCES[n - 1], maxlength: 24, spellcheck: 'false' });
  name.addEventListener('change', () => conn.set(p('name'), name.value.trim()));
  name.addEventListener('keydown', (e) => { if (e.key === 'Enter') name.blur(); });
  binder.on(p('name'), (v) => { if (document.activeElement !== name) name.value = v || ''; });
  // Verbinden mit dem rechten Nachbarn (nicht über den Seitenrand) und Abgleich-Taste der Gruppe
  const linkBtn = n % 10 ? el('button', 'st-linkbtn', { type: 'button' }) : null;
  if (linkBtn) {
    linkBtn.addEventListener('click', () => conn.set(`link.${n}`, !conn.get(`link.${n}`)));
    binder.on(`link.${n}`, (v) => {
      linkBtn.textContent = v ? '−' : '+';
      linkBtn.classList.toggle('linked', !!v);
      tag.classList.toggle('linked-right', !!v);
      linkBtn.setAttribute('aria-label', v ? `Kanal ${n} und ${n + 1} trennen` : `Kanal ${n} und ${n + 1} verbinden`);
      linkBtn.title = linkBtn.getAttribute('aria-label');
    });
  }
  const trimBtn = el('button', 'st-trimbtn', { type: 'button', text: '⇅', 'aria-pressed': 'false' });
  trimBtn.hidden = true;
  tag.append(num, name, trimBtn);
  if (linkBtn) tag.append(linkBtn);
  fbox.append(frow, tag);

  root.append(comp, eq, aux, panBox, fbox);

  // Klappfelder
  Flyouts.listeners.add((open) => {
    const c = open && open.ch === n && open.which === 'comp', e = open && open.ch === n && open.which === 'eq';
    compFly.hidden = !c;
    eqFly.hidden = !e;
    compFlap.set(c);
    eqFlap.set(e);
    root.classList.toggle('raised', c || e);
  });
  compFly.hidden = true;
  eqFly.hidden = true;

  return {
    root,
    n,
    // Gruppendarstellung, von setupGroups gesetzt
    setGroup(g, abgleich, onTrim) {
      const lead = g[0] === n && g.length > 1;
      strip.grouped = g.length > 1;
      strip.abgleich = abgleich;
      fader.root.classList.toggle('single', abgleich);
      num.classList.toggle('abgleich', abgleich);
      tag.classList.toggle('abgleich', abgleich);
      tag.classList.toggle('linked-left', g[0] !== n);
      trimBtn.hidden = !lead;                         // Abgleich-Knopf sitzt rechts neben der ersten Nummer
      if (lead) {
        trimBtn.classList.toggle('on', abgleich);
        trimBtn.setAttribute('aria-pressed', String(abgleich));
        const t = abgleich ? `Abgleich beenden: Fader ${g[0]}–${g[g.length - 1]} wieder gemeinsam`
          : `Abgleich: Fader ${g[0]}–${g[g.length - 1]} einzeln einstellen`;
        trimBtn.setAttribute('aria-label', t);
        trimBtn.title = t;
        trimBtn.onclick = onTrim;
      }
    },
    setMeter(raw) { meter.setDb(rawToDb(raw)); },
    setGr(raw) { gr.setDb(raw == null ? 0 : -rawToDb(raw)); },
    setImplicitMute(on) { mute.root.classList.toggle('implicit', on && !mute.value); },
  };
}
