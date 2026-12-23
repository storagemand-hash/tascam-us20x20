// "Device" page after mockups/Device2.dc.html: status, clock, digital, startup behavior, scenes, save,
// plus change PIN and connected devices.
import { el } from './controls.js';
import { switchCtl } from './outputs.js';
import { confirmDialog, formDialog } from './dialog.js';

const CLOCKS = ['INTERNAL', 'WORD', 'COAXIAL', 'OPTICAL'];
const RATES = [44100, 48000, 88200, 96000, 176400, 192000];
const khz = (r) => (r / 1000).toLocaleString('en-US');
const SCENE_RE = /^[\w äöüÄÖÜß.,()+-]{1,40}$/;

function panel(title, cls = '') {
  const s = el('section', 'dv-panel ' + cls);
  s.append(el('h2', '', { text: title }));
  return s;
}
function sub(text) { return el('span', 'dv-sub', { text }); }

// Row of choice buttons; sel() marks the selected one
function choices(items, onPick, cols) {
  const grid = el('div', 'dv-choices');
  grid.style.gridTemplateColumns = `repeat(${cols || items.length}, minmax(0, 1fr))`;
  const btns = items.map(([value, text]) => {
    const b = el('button', 'dv-choice', { type: 'button', text, 'aria-pressed': 'false' });
    b.addEventListener('click', () => onPick(value));
    grid.append(b);
    return [value, b];
  });
  return {
    root: grid,
    sel(v) { for (const [val, b] of btns) { b.classList.toggle('on', val === v); b.setAttribute('aria-pressed', String(val === v)); } },
    disable(off) { for (const [, b] of btns) b.disabled = off; },
  };
}

export function createDevicePage(binder, conn, { onSave }) {
  const root = el('div', 'dv-page');
  const cols = [el('div', 'dv-col'), el('div', 'dv-col'), el('div', 'dv-col')];
  root.append(...cols);

  // --- Status ----------------------------------------------------------------------------------
  const st = panel('STATUS');
  const lcd = el('div', 'dv-lcd');
  const lcdVals = {};
  for (const [k, label] of [['name', 'Device'], ['fw', 'Firmware'], ['built', 'Built'], ['rate', 'Rate'], ['clock', 'Clock'], ['usb', 'USB']]) {
    lcdVals[k] = el('span', '', { text: '–' });
    lcd.append(el('span', 'dv-lcdkey', { text: label }), lcdVals[k]);
  }
  const modes = el('div', 'dv-modes');
  const modeLeds = {};
  for (const m of ['AUDIO I/F', 'MIC PRE', 'MIXER']) {
    const box = el('div', 'dv-mode');
    modeLeds[m] = el('span', 'dv-led', { 'aria-hidden': 'true' });
    box.append(modeLeds[m], el('span', '', { text: m }));
    modes.append(box);
  }
  st.append(lcd, sub('MODE'), modes,
    el('p', 'dv-note', { text: 'Switch only with the MODE button on the device. The service notices the change and sends the matching routing.' }));
  cols[0].append(st);

  // --- PIN and connected devices ---------------------------------------------------------------
  const sec = panel('ACCESS');
  const clientList = el('ul', 'dv-clients');
  const pinBtn = el('button', 'dv-btn', { type: 'button', text: 'Change PIN …' });
  const outBtn = el('button', 'dv-btn', { type: 'button', text: 'Sign out this device' });
  const btnRow = el('div', 'dv-btnrow2');
  btnRow.append(pinBtn, outBtn);
  const addr = el('div', 'dv-addr');
  sec.append(sub('CONNECT TABLET'), addr, sub('CONNECTED'), clientList, btnRow,
    el('p', 'dv-note', { text: 'A new PIN signs out all other devices. The service belongs on your own network only, not on the internet.' }));
  cols[0].append(sec);
  pinBtn.addEventListener('click', async () => {
    const r = await formDialog({
      title: 'Change PIN', yes: 'Change',
      fields: [{ name: 'old', label: 'Current PIN', type: 'password', numeric: true },
        { name: 'new', label: 'New PIN (4–12 digits)', type: 'password', numeric: true },
        { name: 'again', label: 'Repeat new PIN', type: 'password', numeric: true }],
      check: (v) => (!/^\d{4,12}$/.test(v.new) ? 'The new PIN needs 4 to 12 digits.'
        : v.new !== v.again ? 'The two new PINs do not match.' : null),
    });
    if (r) conn.send({ t: 'pin.change', old: r.old, new: r.new });
  });
  outBtn.addEventListener('click', async () => {
    if (await confirmDialog({ title: 'Sign out?', text: 'Afterwards this device asks for the PIN again.', yes: 'Sign out' })) conn.logout();
  });
  // Address for the tablet, with a QR code to photograph
  let addrIdx = 0;
  function renderAddr() {
    const list = conn.config.addresses || [];
    if (!list.length) { addr.replaceChildren(el('span', 'dv-note', { text: 'No network address found' })); return; }
    addrIdx = Math.min(addrIdx, list.length - 1);
    const img = el('img', 'dv-qr', { src: `/qr/${addrIdx}.svg`, alt: `QR code for ${list[addrIdx]}`, width: 112, height: 112 });
    img.addEventListener('error', () => img.remove());
    const right = el('div', 'dv-addrlist');
    list.forEach((u, i) => {
      const b = el('button', 'dv-url' + (i === addrIdx ? ' sel' : ''), { type: 'button', text: u.replace(/^http:\/\//, '').replace(/\/$/, '') });
      b.addEventListener('click', () => { addrIdx = i; renderAddr(); });
      right.append(b);
    });
    right.append(el('span', 'dv-note', { text: 'Open in the tablet browser or scan the code with the camera.' }));
    addr.replaceChildren(img, right);
  }
  conn.addEventListener('config', renderAddr);
  conn.addEventListener('pinchanged', () => note('PIN changed. Other devices must log in again.'));
  conn.addEventListener('error', (e) => { if (e.detail.code === 'pin') note(e.detail.msg, true); });
  function renderClients(list) {
    clientList.replaceChildren(...list.map((c) => {
      const li = el('li', c.id === conn.you ? 'me' : '');
      const t = new Date(c.since * 1000).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
      li.append(el('span', 'dv-cagent', { text: c.agent + (c.id === conn.you ? ' (this one)' : '') }),
        el('span', 'dv-cmeta', { text: `${c.ip} · since ${t}${c.rtt != null ? ` · ${Math.round(c.rtt)} ms` : ''}` }));
      return li;
    }));
  }
  conn.addEventListener('clients', (e) => renderClients(e.detail));

  // --- Clock -----------------------------------------------------------------------------------
  const ck = panel('CLOCK');
  const clock = choices(CLOCKS.map((c) => [c, c]), pickClock, 4);
  const extWarn = el('p', 'dv-warn', { text: 'Without a signal at this input the device does not lock. You are asked before switching.' });
  const optBox = el('div', 'dv-group');
  const opt = choices([[false, 'Auto · 44.1–96 kHz'], [true, '176.4 / 192 kHz']], (v) => {
    if (conn.get('device.clock') === 'OPTICAL') conn.setConfirmed('device.optical_high', v);
    else conn.set('device.optical_high', v);
  }, 2);
  optBox.append(sub('RANGE FOR OPTICAL'), opt.root);
  const rateBox = el('div', 'dv-group');
  const rate = choices(RATES.map((r) => [r, khz(r)]), (v) => conn.set('device.rate', v), 6);
  rate.root.classList.add('mono');
  const rateNote = el('p', 'dv-note');
  rateBox.append(sub('INTERNAL SAMPLE RATE'), rate.root, rateNote);
  ck.append(sub('SOURCE'), clock.root, extWarn, optBox, rateBox);
  cols[1].append(ck);

  async function pickClock(v) {
    if (v === conn.get('device.clock')) return;
    if (v === 'INTERNAL') { conn.set('device.clock', v); return; }
    const ok = await confirmDialog({
      title: `Set clock to ${v}?`, yes: 'Switch', danger: true,
      text: [`The device then takes its clock from the ${v} input. If there is no matching signal there, it does not lock and ` +
        'audio and meters may drop out.', 'You can switch back at any time with INTERNAL.'],
    });
    if (ok) conn.setConfirmed('device.clock', v);
  }
  function renderClock() {
    const c = conn.get('device.clock');
    clock.sel(c);
    extWarn.hidden = c === 'INTERNAL';
    opt.sel(!!conn.get('device.optical_high'));
    optBox.classList.toggle('dim', c !== 'OPTICAL');
    const mixer = conn.device.mode === 'MIXER';
    rate.sel(mixer ? conn.get('device.rate') : null);
    rateBox.classList.toggle('dim', !mixer);
    rateNote.textContent = mixer ? 'Applies in MIXER mode when the device uses its own clock.'
      : 'Only in MIXER mode. In AUDIO I/F the audio application on the computer sets the rate.';
  }
  binder.watch((p) => p === null || /^device\.(clock|optical_high|rate)$/.test(p), renderClock);

  // --- Digital ---------------------------------------------------------------------------------
  const dg = panel('DIGITAL');
  const coax = choices([['S/PDIF', 'S/PDIF'], ['AES/EBU', 'AES/EBU']], (v) => conn.set('device.coax', v), 2);
  binder.on('device.coax', (v) => coax.sel(v));
  const byRow = el('div', 'dv-switchrow');
  const byTxt = el('div', 'dv-switchtxt');
  byTxt.append(sub('MIXER TRUE BYPASS'), el('span', 'dv-note', { text: 'Bypass mixer processing, signals stay bit-exact' }));
  byRow.append(byTxt, switchCtl(binder, 'device.bypass', 'Mixer True Bypass'));
  dg.append(sub('COAX OUTPUT FORMAT'), coax.root, byRow);
  cols[1].append(dg);

  // --- Startup behavior ------------------------------------------------------------------------
  const sv = panel('WHEN THE SERVICE STARTS');
  sv.append(el('p', 'dv-note', { text: 'The device cannot report its mixer values. The service only knows the state it has stored itself.' }));
  const starts = [['write', 'Write service state to device', 'Like the TASCAM panel: mixer, routing and settings are sent in full.'],
    ['keep', 'Leave device unchanged', 'The device keeps its state. Until the first change, the controls show the service state, not the device.']]
    .map(([v, title, text]) => {
      const b = el('button', 'dv-radio', { type: 'button', role: 'radio', 'aria-checked': 'false' });
      const t = el('span', 'dv-radiotxt');
      t.append(el('span', 'dv-radiotitle', { text: title }), el('span', 'dv-note', { text }));
      b.append(el('span', 'dv-radiodot', { 'aria-hidden': 'true' }), t);
      b.addEventListener('click', () => conn.send({ t: 'config', start: v }));
      sv.append(b);
      return [v, b];
    });
  conn.addEventListener('config', (e) => {
    for (const [v, b] of starts) { b.setAttribute('aria-checked', String(e.detail.start === v)); b.classList.toggle('on', e.detail.start === v); }
  });
  const wa = el('button', 'dv-btn', { type: 'button', text: 'Write everything to device now' });
  wa.addEventListener('click', async () => {
    if (await confirmDialog({ title: 'Write everything to device?', yes: 'Write',
      text: 'Sends the complete service state to the device. Nothing is saved permanently.' })) conn.send({ t: 'write_all' });
  });
  sv.append(wa);
  cols[2].append(sv);

  // --- Scenes ----------------------------------------------------------------------------------
  const sz = panel('SCENES ON THIS COMPUTER');
  const list = el('div', 'dv-scenes', { role: 'listbox', 'aria-label': 'Scenes' });
  const sbtns = el('div', 'dv-btnrow3');
  const bLoad = el('button', 'dv-btn', { type: 'button', text: 'Load' });
  const bSave = el('button', 'dv-btn', { type: 'button', text: 'Save as …' });
  const bDel = el('button', 'dv-btn', { type: 'button', text: 'Delete' });
  sbtns.append(bLoad, bSave, bDel);
  sz.append(list, sbtns);
  cols[2].append(sz);
  let selected = null;
  function renderScenes(scenes) {
    if (!scenes.some((s) => s.name === selected)) selected = null;
    if (!scenes.length) list.replaceChildren(el('div', 'dv-empty', { text: 'No scenes saved yet' }));
    else {
      list.replaceChildren(...scenes.map((s) => {
        const r = el('button', 'dv-scene' + (s.name === selected ? ' sel' : ''), { type: 'button', role: 'option', 'aria-selected': String(s.name === selected) });
        r.append(el('span', 'dv-sname', { text: s.name }),
          el('span', 'dv-sdate', { text: new Date(s.modified * 1000).toLocaleString('en-GB', { dateStyle: 'short', timeStyle: 'short' }) }));
        r.addEventListener('click', () => { selected = s.name; renderScenes(conn.scenes); });
        return r;
      }));
    }
    bLoad.disabled = bDel.disabled = !selected;
  }
  conn.addEventListener('scenes', (e) => renderScenes(e.detail));
  bLoad.addEventListener('click', async () => {
    if (selected && await confirmDialog({ title: `Load scene "${selected}"?`, yes: 'Load',
      text: 'All controls, the routing and the settings are replaced and sent to the device. Nothing is saved in the device.' })) {
      conn.send({ t: 'scene.load', name: selected });
    }
  });
  bDel.addEventListener('click', async () => {
    if (selected && await confirmDialog({ title: `Delete scene "${selected}"?`, yes: 'Delete', danger: true,
      text: 'The file is deleted on this computer.' })) conn.send({ t: 'scene.delete', name: selected });
  });
  bSave.addEventListener('click', async () => {
    const r = await formDialog({ title: 'Save scene', yes: 'Save', fields: [{ name: 'name', label: 'Name', value: selected || '' }],
      check: (v) => (!SCENE_RE.test(v.name) ? 'Up to 40 characters: letters, digits, spaces and . , ( ) + - _' : null) });
    if (!r) return;
    if (conn.scenes.some((s) => s.name === r.name) && !await confirmDialog({ title: `Overwrite "${r.name}"?`, yes: 'Overwrite', danger: true,
      text: 'A scene with this name already exists.' })) return;
    selected = r.name;
    conn.send({ t: 'scene.save', name: r.name });
  });

  // --- Save to device --------------------------------------------------------------------------
  const sp = panel('SAVE TO DEVICE', 'dark');
  sp.append(el('p', 'dv-note', { text: 'Stores the current state permanently in the device, also for use without a computer. The previously saved state is overwritten.' }));
  const spLine = el('div', 'ms-saveline');
  const spDot = el('span', 'ms-dot');
  const spTxt = el('span', 'ms-savetxt');
  spLine.append(spDot, spTxt);
  const spBtn = el('button', 'ms-savebtn', { type: 'button', text: 'Save to device …' });
  spBtn.addEventListener('click', onSave);
  sp.append(spLine, spBtn);
  cols[2].append(sp);

  // short messages
  const toast = el('div', 'dv-toast', { role: 'status' });
  toast.hidden = true;
  root.append(toast);
  let toastTimer;
  function note(text, err = false) {
    toast.textContent = text;
    toast.classList.toggle('err', err);
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, 4000);
  }
  conn.addEventListener('error', (e) => { if (['clock', 'config', 'scene', 'device'].includes(e.detail.code)) note(e.detail.msg, true); });

  function renderDevice(d) {
    lcdVals.name.textContent = d.name || 'US-20x20';
    lcdVals.fw.textContent = d.fw ? `${(d.fw / 100).toFixed(2)}${d.build ? ` · Build ${String(d.build).padStart(4, '0')}` : ''}` : '–';
    lcdVals.built.textContent = d.built || '–';
    lcdVals.rate.textContent = d.rate ? `${khz(d.rate)} kHz` : '–';
    lcdVals.clock.textContent = d.clock ? `${d.clock} · ${d.locked ? 'locked' : 'no signal'}` : '–';
    lcdVals.usb.textContent = d.connected ? (d.fake ? 'Fake device' : 'connected · 0644:8053') : 'disconnected';
    for (const [m, led] of Object.entries(modeLeds)) led.classList.toggle('on', d.connected && d.mode === m);
    spDot.classList.toggle('pending', !!d.unsaved);
    spTxt.textContent = !d.connected ? 'Device not connected' : d.unsaved ? 'Changes not yet saved to device' : 'State is saved in the device';
    spBtn.disabled = !d.connected;
    renderClock();
  }
  conn.addEventListener('device', (e) => renderDevice(e.detail));
  return { root };
}
