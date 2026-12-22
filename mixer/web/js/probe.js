// Test page for the controls, without a connection to the service.
import {
  Knob, Fader, Pan, Toggle, Cycle, Flap, Meter, GrBar, faderScale, range, fmt, faderPos, DB_VALUES, SCALE,
} from './controls.js';

const FREQ = [32, 40, 50, 60, 70, 80, 90, 100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 600, 700, 800, 850,
  900, 950, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000, 2200, 2400, 2600, 2800, 3000, 3200, 3400,
  3600, 3800, 4000, 4500, 5000, 5500, 6000, 6500, 7000, 7500, 8000, 9000, 10000, 11000, 12000, 13000, 14000, 15000,
  16000, 17000, 18000];
const RATIOS = [1, 1.1, 1.3, 1.5, 1.7, 2, 2.5, 3, 3.5, 4, 5, 6, 8, 16, 'inf'];
const log = document.getElementById('log');
const say = (name) => (v) => {
  const li = document.createElement('li');
  li.textContent = `${new Date().toLocaleTimeString('en-GB')}  ${name} = ${JSON.stringify(v)}`;
  log.prepend(li);
  while (log.children.length > 14) log.lastChild.remove();
};

function fit() {
  const s = Math.min(innerWidth / 1280, innerHeight / 900);
  SCALE.value = s;
  document.getElementById('stage').style.transform =
    `translate(${(innerWidth - 1280 * s) / 2}px, ${(innerHeight - 900 * s) / 2}px) scale(${s})`;
}
addEventListener('resize', fit);
fit();

const RED = '#d8443a', EQC = '#5b616b', QC = '#7a818b';
const add = (id, ...els) => document.getElementById(id).append(...els);

add('row-comp',
  new Knob({ caption: 'RATIO', values: RATIOS, def: 1, cap: RED, size: 32, format: (v) => (v === 'inf' ? '∞:1' : fmt.dec(v) + ':1'), onChange: say('ratio') }).wrap,
  new Knob({ caption: 'GAIN', values: range(0, 20), def: 0, cap: RED, size: 32, format: fmt.sign, onChange: say('gain') }).wrap,
  new Knob({ caption: 'THR', values: range(-32, 0), def: 0, cap: RED, size: 32, format: fmt.db, onChange: say('threshold') }).wrap,
  new Knob({ caption: 'ATT ms', values: range(2, 200), def: 2, cap: QC, size: 32, onChange: say('attack') }).wrap,
  new Knob({ caption: 'REL ms', values: range(10, 1000, 10), def: 10, cap: QC, size: 32, onChange: say('release') }).wrap);
const gr = new GrBar();
gr.root.style.width = '200px';
add('row-comp', gr.root);

add('row-eq',
  new Knob({ caption: 'GAIN', values: range(-12, 12), def: 0, cap: EQC, valueClass: 'dark', format: fmt.sign, onChange: say('eq gain') }).wrap,
  new Knob({ caption: 'Hz', values: FREQ, def: 1200, cap: EQC, valueClass: 'dark', format: fmt.hz, onChange: say('eq freq') }).wrap,
  new Knob({ caption: 'Q', values: [0.25, 0.5, 1, 2, 4, 8, 16], def: 1, cap: QC, size: 26, valueClass: 'dark', format: fmt.dec, onChange: say('eq q') }).wrap,
  new Toggle({ text: 'LOW CUT', style: 'grey', onStyle: 'lcf', onChange: say('lcf'), cls: 'probe-lcf' }).root);
const flap = new Flap({ light: true, label: 'More EQ controls', onToggle: () => { flap.set(!flap.open); say('flyout tab')(flap.open); } });
add('row-eq', flap.root);

const auxKnob = (n, cap) => new Knob({ caption: `AUX ${n}`, values: DB_VALUES, def: null, cap, pointer: '#1a1d22', pos: faderPos, format: fmt.db, onChange: say(`aux ${n}`) }).wrap;
const tap = new Cycle({ states: [{ value: 'off', text: 'OFF', style: 'dark' }, { value: 'pre', text: 'PRE', style: 'pre' },
  { value: 'post', text: 'POST', style: 'post' }], onChange: say('aux tap') });
tap.root.style.height = '16px';
tap.root.style.width = '40px';
add('row-aux', auxKnob(1, '#c6b6ee'), auxKnob(2, '#8fd0ee'), tap.root);

const sq = (text, onStyle, offStyle, name) => new Toggle({ text, onStyle, offStyle, cls: 'sq', onChange: say(name) }).root;
add('row-btn', sq('S', 'solo', 'grey', 'solo'), sq('M', 'mute', 'grey', 'mute'), sq('Ø', 'phase', 'grey', 'phase'),
  new Toggle({ text: 'ON', style: 'dark', onStyle: 'lit', onChange: say('comp on') }).root,
  new Toggle({ text: 'LINK 1+2', style: 'dark', onStyle: 'link', onChange: say('link') }).root);

add('row-pan', new Pan({ onChange: say('pan') }).root);

const meters = [];
for (let i = 0; i < 3; i++) {
  const red = i === 2;
  const f = new Fader({ red, width: red ? 34 : 26, label: red ? 'Master' : `Fader ${i + 1}`, def: red ? null : 0, value: red ? null : 0, onChange: say(red ? 'master' : `fader ${i + 1}`) });
  const m = new Meter({ width: red ? 10 : 6 });
  meters.push(m);
  add('row-fader', ...(i === 0 ? [faderScale()] : []), f.root, m.root);
}

// Test signal for the meters
let t = 0;
setInterval(() => {
  t += 0.05;
  meters.forEach((m, i) => m.setDb(-18 + 14 * Math.sin(t * (0.8 + i * 0.37)) + (Math.random() * 4 - 2)));
  gr.setDb(Math.max(0, 8 * Math.sin(t * 0.6)));
}, 50);
