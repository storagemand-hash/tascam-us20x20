// Master-Sektion nach mockups/Master2.dc.html: Reverb, AUX MASTER, roter Stereo-Fader, Speichern.
import { el, range, fmt, faderPos, DB_VALUES, Knob, Fader, Toggle, Meter, faderScale, rawToDb } from './controls.js';

const LAV = '#c6b6ee', AUXC = ['#c6b6ee', '#8fd0ee', '#8fd0ee', '#8fd0ee'];
const TYPES = ['HALL', 'ROOM', 'LIVE', 'STUDIO', 'PLATE'];
const MASTER_MARKS = [[6, 0], [0, 0.16], [-5, 0.28], [-10, 0.4], [-20, 0.58], [-30, 0.71], [-40, 0.81], [-60, 0.92], [null, 1]];

export function createMaster(binder, conn, { onSave }) {
  const root = el('div', 'master');

  // --- Reverb --------------------------------------------------------------------------------
  const rev = el('section', 'ms-rev');
  const head = el('div', 'ms-head');
  head.append(el('span', 'ms-title dark', { text: 'REVERB' }),
    binder.control('reverb.on', new Toggle({ text: 'ON', style: 'grey', onStyle: 'lit', label: 'Reverb an/aus', cls: 'ms-on' })).root);
  const types = el('div', 'ms-types');
  const typeBtns = TYPES.map((t) => {
    const b = el('button', 'btn3d ms-type', { type: 'button', text: t, 'data-style': 'grey' });
    b.style.touchAction = 'manipulation';
    b.addEventListener('click', () => conn.set('reverb.type', t));
    types.append(b);
    return b;
  });
  binder.on('reverb.type', (v) => typeBtns.forEach((b) => {
    b.dataset.style = b.textContent === v ? 'rev' : 'grey';
    b.setAttribute('aria-pressed', b.textContent === v);
  }));
  const knobs = el('div', 'ms-grid4');
  const k = (path, opts) => binder.control(path, new Knob({ size: 36, pointer: '#1a1d22', valueClass: 'dark ms-val', ...opts })).wrap;
  knobs.append(
    k('reverb.predelay', { caption: 'PRE ms', values: range(0, 250), def: 90, cap: LAV }),
    k('reverb.time', { caption: 'TIME s', values: range(1, 100).map((x) => x / 10), def: 2.7, cap: LAV, format: fmt.dec }),
    k('reverb.diffusion', { caption: 'DIFF', values: range(0, 100), def: 20, cap: LAV }),
    k('reverb.return', { caption: 'RETURN', values: DB_VALUES, def: null, cap: '#e9ebee', pos: faderPos, format: fmt.db }));
  rev.append(head, types, knobs);

  // --- AUX MASTER ----------------------------------------------------------------------------
  const auxm = el('section', 'ms-aux');
  auxm.append(el('span', 'ms-title', { text: 'AUX MASTER' }));
  const ag = el('div', 'ms-grid4');
  for (let a = 1; a <= 4; a++) {
    ag.append(binder.control(`aux.${a}.master`, new Knob({
      caption: a === 1 ? '1 · REV' : String(a), values: DB_VALUES, def: 0, cap: AUXC[a - 1], pointer: '#1a1d22', size: 38,
      pos: faderPos, format: fmt.db, valueClass: 'ms-val', label: `AUX MASTER ${a}` })).wrap);
  }
  auxm.append(ag);

  // --- Stereo-Master ---------------------------------------------------------------------------
  const st = el('section', 'ms-stereo');
  const sh = el('div', 'ms-head');
  sh.append(el('span', 'ms-title', { text: 'STEREO MASTER' }),
    binder.control('master.mute', new Toggle({ text: 'MUTE', style: 'grey', onStyle: 'mute', cls: 'ms-mute', label: 'Master stumm' })).root);
  const fr = el('div', 'ms-faderrow');
  const scale = faderScale(MASTER_MARKS);
  scale.classList.add('ms-scale');
  const fader = binder.control('master.fader', new Fader({ red: true, width: 64, def: null, label: 'Stereo-Master' }));
  fader.root.classList.add('fader-master');
  const meters = [new Meter({ width: 20, cls: 'meter-master' }), new Meter({ width: 20, cls: 'meter-master' })];
  fr.append(scale, fader.root);
  ['L', 'R'].forEach((s, i) => {
    const col = el('div', 'ms-metercol');
    col.append(meters[i].root, el('span', '', { text: s }));
    fr.append(col);
  });
  st.append(sh, fr);

  // --- Speichern -----------------------------------------------------------------------------
  const save = el('section', 'ms-save');
  const line = el('div', 'ms-saveline');
  const dot = el('span', 'ms-dot');
  const txt = el('span', 'ms-savetxt', { text: '–' });
  line.append(dot, txt);
  const btn = el('button', 'ms-savebtn', { type: 'button', text: 'Im Gerät speichern …' });
  btn.addEventListener('click', onSave);
  save.append(line, btn);

  root.append(rev, auxm, st, save);
  return {
    root,
    setMeter(raws) { raws.forEach((r, i) => meters[i].setDb(rawToDb(r))); },
    setUnsaved(unsaved, connected) {
      dot.classList.toggle('pending', !!unsaved);
      txt.textContent = !connected ? 'Gerät nicht verbunden'
        : unsaved ? 'Änderungen noch nicht im Gerät gespeichert' : 'Stand ist im Gerät gespeichert';
      btn.disabled = !connected;
    },
  };
}
