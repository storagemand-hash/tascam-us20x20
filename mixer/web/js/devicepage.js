// Seite „Gerät“ nach entwurf/Device2.dc.html: Status, Clock, Digital, Startverhalten, Szenen, Speichern,
// dazu PIN ändern und verbundene Geräte.
import { el } from './controls.js';
import { switchCtl } from './outputs.js';
import { confirmDialog, formDialog } from './dialog.js';

const CLOCKS = ['INTERNAL', 'WORD', 'COAXIAL', 'OPTICAL'];
const RATES = [44100, 48000, 88200, 96000, 176400, 192000];
const khz = (r) => (r / 1000).toLocaleString('de-DE');
const SCENE_RE = /^[\w äöüÄÖÜß.,()+-]{1,40}$/;

function panel(title, cls = '') {
  const s = el('section', 'dv-panel ' + cls);
  s.append(el('h2', '', { text: title }));
  return s;
}
function sub(text) { return el('span', 'dv-sub', { text }); }

// Reihe von Auswahltasten; sel() markiert die gewählte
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
  for (const [k, label] of [['name', 'Gerät'], ['fw', 'Firmware'], ['built', 'Erstellt'], ['rate', 'Rate'], ['clock', 'Clock'], ['usb', 'USB']]) {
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
  st.append(lcd, sub('BETRIEBSART'), modes,
    el('p', 'dv-note', { text: 'Umschalten nur mit der MODE-Taste am Gerät. Der Dienst merkt den Wechsel und sendet das passende Routing.' }));
  cols[0].append(st);

  // --- PIN und verbundene Geräte --------------------------------------------------------------
  const sec = panel('ZUGANG');
  const clientList = el('ul', 'dv-clients');
  const pinBtn = el('button', 'dv-btn', { type: 'button', text: 'PIN ändern …' });
  const outBtn = el('button', 'dv-btn', { type: 'button', text: 'Dieses Gerät abmelden' });
  const btnRow = el('div', 'dv-btnrow2');
  btnRow.append(pinBtn, outBtn);
  const addr = el('div', 'dv-addr');
  sec.append(sub('TABLET VERBINDEN'), addr, sub('VERBUNDEN'), clientList, btnRow,
    el('p', 'dv-note', { text: 'Eine neue PIN meldet alle anderen Geräte ab. Der Dienst gehört nur ins eigene Netz, nicht ins Internet.' }));
  cols[0].append(sec);
  pinBtn.addEventListener('click', async () => {
    const r = await formDialog({
      title: 'PIN ändern', yes: 'Ändern',
      fields: [{ name: 'old', label: 'Bisherige PIN', type: 'password', numeric: true },
        { name: 'new', label: 'Neue PIN (4–12 Ziffern)', type: 'password', numeric: true },
        { name: 'again', label: 'Neue PIN wiederholen', type: 'password', numeric: true }],
      check: (v) => (!/^\d{4,12}$/.test(v.new) ? 'Die neue PIN braucht 4 bis 12 Ziffern.'
        : v.new !== v.again ? 'Die beiden neuen PINs sind verschieden.' : null),
    });
    if (r) conn.send({ t: 'pin.change', old: r.old, new: r.new });
  });
  outBtn.addEventListener('click', async () => {
    if (await confirmDialog({ title: 'Abmelden?', text: 'Danach fragt dieses Gerät wieder nach der PIN.', yes: 'Abmelden' })) conn.logout();
  });
  // Adresse fürs Tablet, mit QR-Code zum Abfotografieren
  let addrIdx = 0;
  function renderAddr() {
    const list = conn.config.addresses || [];
    if (!list.length) { addr.replaceChildren(el('span', 'dv-note', { text: 'Keine Netzwerkadresse gefunden' })); return; }
    addrIdx = Math.min(addrIdx, list.length - 1);
    const img = el('img', 'dv-qr', { src: `/qr/${addrIdx}.svg`, alt: `QR-Code für ${list[addrIdx]}`, width: 112, height: 112 });
    img.addEventListener('error', () => img.remove());
    const right = el('div', 'dv-addrlist');
    list.forEach((u, i) => {
      const b = el('button', 'dv-url' + (i === addrIdx ? ' sel' : ''), { type: 'button', text: u.replace(/^http:\/\//, '').replace(/\/$/, '') });
      b.addEventListener('click', () => { addrIdx = i; renderAddr(); });
      right.append(b);
    });
    right.append(el('span', 'dv-note', { text: 'Im Browser des Tablets öffnen oder den Code mit der Kamera scannen.' }));
    addr.replaceChildren(img, right);
  }
  conn.addEventListener('config', renderAddr);
  conn.addEventListener('pinchanged', () => note('PIN geändert. Andere Geräte müssen sich neu anmelden.'));
  conn.addEventListener('error', (e) => { if (e.detail.code === 'pin') note(e.detail.msg, true); });
  function renderClients(list) {
    clientList.replaceChildren(...list.map((c) => {
      const li = el('li', c.id === conn.you ? 'me' : '');
      const t = new Date(c.since * 1000).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' });
      li.append(el('span', 'dv-cagent', { text: c.agent + (c.id === conn.you ? ' (dieses)' : '') }),
        el('span', 'dv-cmeta', { text: `${c.ip} · seit ${t}${c.rtt != null ? ` · ${Math.round(c.rtt)} ms` : ''}` }));
      return li;
    }));
  }
  conn.addEventListener('clients', (e) => renderClients(e.detail));

  // --- Clock -----------------------------------------------------------------------------------
  const ck = panel('CLOCK');
  const clock = choices(CLOCKS.map((c) => [c, c]), pickClock, 4);
  const extWarn = el('p', 'dv-warn', { text: 'Ohne Signal an diesem Eingang rastet das Gerät nicht ein. Vor dem Umschalten wird nachgefragt.' });
  const optBox = el('div', 'dv-group');
  const opt = choices([[false, 'Auto · 44,1–96 kHz'], [true, '176,4 / 192 kHz']], (v) => {
    if (conn.get('device.clock') === 'OPTICAL') conn.setConfirmed('device.optical_high', v);
    else conn.set('device.optical_high', v);
  }, 2);
  optBox.append(sub('BEREICH BEI OPTICAL'), opt.root);
  const rateBox = el('div', 'dv-group');
  const rate = choices(RATES.map((r) => [r, khz(r)]), (v) => conn.set('device.rate', v), 6);
  rate.root.classList.add('mono');
  const rateNote = el('p', 'dv-note');
  rateBox.append(sub('INTERNE SAMPLERATE'), rate.root, rateNote);
  ck.append(sub('QUELLE'), clock.root, extWarn, optBox, rateBox);
  cols[1].append(ck);

  async function pickClock(v) {
    if (v === conn.get('device.clock')) return;
    if (v === 'INTERNAL') { conn.set('device.clock', v); return; }
    const ok = await confirmDialog({
      title: `Clock auf ${v} stellen?`, yes: 'Umschalten', danger: true,
      text: [`Das Gerät nimmt dann seinen Takt vom Eingang ${v}. Liegt dort kein passendes Signal an, rastet es nicht ein und ` +
        'Ton und Pegel können ausfallen.', 'Zurück geht es jederzeit mit INTERNAL.'],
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
    rateNote.textContent = mixer ? 'Gilt im MIXER-Betrieb, wenn das Gerät seinen eigenen Takt nutzt.'
      : 'Nur im MIXER-Betrieb. In AUDIO I/F legt das Audioprogramm am Rechner die Rate fest.';
  }
  binder.watch((p) => p === null || /^device\.(clock|optical_high|rate)$/.test(p), renderClock);

  // --- Digital ---------------------------------------------------------------------------------
  const dg = panel('DIGITAL');
  const coax = choices([['S/PDIF', 'S/PDIF'], ['AES/EBU', 'AES/EBU']], (v) => conn.set('device.coax', v), 2);
  binder.on('device.coax', (v) => coax.sel(v));
  const byRow = el('div', 'dv-switchrow');
  const byTxt = el('div', 'dv-switchtxt');
  byTxt.append(sub('MIXER TRUE BYPASS'), el('span', 'dv-note', { text: 'Mixer-Bearbeitung umgehen, Signale bleiben bitgenau' }));
  byRow.append(byTxt, switchCtl(binder, 'device.bypass', 'Mixer True Bypass'));
  dg.append(sub('FORMAT AM COAX-AUSGANG'), coax.root, byRow);
  cols[1].append(dg);

  // --- Startverhalten --------------------------------------------------------------------------
  const sv = panel('BEIM START DES DIENSTES');
  sv.append(el('p', 'dv-note', { text: 'Das Gerät kann seine Mixer-Werte nicht melden. Der Dienst kennt nur den Stand, den er selbst gespeichert hat.' }));
  const starts = [['schreiben', 'Stand des Dienstes ins Gerät schreiben', 'Wie das Tascam-Panel: Mixer, Routing und Einstellungen werden komplett gesendet.'],
    ['unveraendert', 'Gerät unverändert lassen', 'Das Gerät behält seinen Stand. Regler zeigen bis zur ersten Änderung den Stand des Dienstes, nicht das Gerät.']]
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
  const wa = el('button', 'dv-btn', { type: 'button', text: 'Jetzt komplett ins Gerät schreiben' });
  wa.addEventListener('click', async () => {
    if (await confirmDialog({ title: 'Alles ins Gerät schreiben?', yes: 'Schreiben',
      text: 'Sendet den kompletten Stand des Dienstes an das Gerät. Nicht dauerhaft gespeichert wird dabei nichts.' })) conn.send({ t: 'write_all' });
  });
  sv.append(wa);
  cols[2].append(sv);

  // --- Szenen ----------------------------------------------------------------------------------
  const sz = panel('SZENEN AUF DIESEM RECHNER');
  const list = el('div', 'dv-scenes', { role: 'listbox', 'aria-label': 'Szenen' });
  const sbtns = el('div', 'dv-btnrow3');
  const bLoad = el('button', 'dv-btn', { type: 'button', text: 'Laden' });
  const bSave = el('button', 'dv-btn', { type: 'button', text: 'Speichern unter …' });
  const bDel = el('button', 'dv-btn', { type: 'button', text: 'Löschen' });
  sbtns.append(bLoad, bSave, bDel);
  sz.append(list, sbtns);
  cols[2].append(sz);
  let selected = null;
  function renderScenes(scenes) {
    if (!scenes.some((s) => s.name === selected)) selected = null;
    if (!scenes.length) list.replaceChildren(el('div', 'dv-empty', { text: 'Noch keine Szenen gespeichert' }));
    else {
      list.replaceChildren(...scenes.map((s) => {
        const r = el('button', 'dv-scene' + (s.name === selected ? ' sel' : ''), { type: 'button', role: 'option', 'aria-selected': String(s.name === selected) });
        r.append(el('span', 'dv-sname', { text: s.name }),
          el('span', 'dv-sdate', { text: new Date(s.geaendert * 1000).toLocaleString('de-DE', { dateStyle: 'short', timeStyle: 'short' }) }));
        r.addEventListener('click', () => { selected = s.name; renderScenes(conn.scenes); });
        return r;
      }));
    }
    bLoad.disabled = bDel.disabled = !selected;
  }
  conn.addEventListener('scenes', (e) => renderScenes(e.detail));
  bLoad.addEventListener('click', async () => {
    if (selected && await confirmDialog({ title: `Szene „${selected}“ laden?`, yes: 'Laden',
      text: 'Alle Regler, das Routing und die Einstellungen werden ersetzt und ans Gerät gesendet. Im Gerät gespeichert wird dabei nichts.' })) {
      conn.send({ t: 'scene.load', name: selected });
    }
  });
  bDel.addEventListener('click', async () => {
    if (selected && await confirmDialog({ title: `Szene „${selected}“ löschen?`, yes: 'Löschen', danger: true,
      text: 'Die Datei wird auf diesem Rechner gelöscht.' })) conn.send({ t: 'scene.delete', name: selected });
  });
  bSave.addEventListener('click', async () => {
    const r = await formDialog({ title: 'Szene speichern', yes: 'Speichern', fields: [{ name: 'name', label: 'Name', value: selected || '' }],
      check: (v) => (!SCENE_RE.test(v.name) ? 'Bis 40 Zeichen: Buchstaben, Ziffern, Leerzeichen und . , ( ) + - _' : null) });
    if (!r) return;
    if (conn.scenes.some((s) => s.name === r.name) && !await confirmDialog({ title: `„${r.name}“ überschreiben?`, yes: 'Überschreiben', danger: true,
      text: 'Eine Szene mit diesem Namen gibt es schon.' })) return;
    selected = r.name;
    conn.send({ t: 'scene.save', name: r.name });
  });

  // --- Speichern im Gerät ----------------------------------------------------------------------
  const sp = panel('IM GERÄT SPEICHERN', 'dark');
  sp.append(el('p', 'dv-note', { text: 'Sichert den aktuellen Zustand dauerhaft im Gerät, auch ohne Rechner. Der bisher gespeicherte Stand wird überschrieben.' }));
  const spLine = el('div', 'ms-saveline');
  const spDot = el('span', 'ms-dot');
  const spTxt = el('span', 'ms-savetxt');
  spLine.append(spDot, spTxt);
  const spBtn = el('button', 'ms-savebtn', { type: 'button', text: 'Im Gerät speichern …' });
  spBtn.addEventListener('click', onSave);
  sp.append(spLine, spBtn);
  cols[2].append(sp);

  // kurze Meldungen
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
  conn.addEventListener('error', (e) => { if (['clock', 'config', 'scene'].includes(e.detail.code)) note(e.detail.msg, true); });

  function renderDevice(d) {
    lcdVals.name.textContent = d.name || 'US-20x20';
    lcdVals.fw.textContent = d.fw ? `${(d.fw / 100).toFixed(2)}${d.build ? ` · Build ${String(d.build).padStart(4, '0')}` : ''}` : '–';
    lcdVals.built.textContent = d.built || '–';
    lcdVals.rate.textContent = d.rate ? `${khz(d.rate)} kHz` : '–';
    lcdVals.clock.textContent = d.clock ? `${d.clock} · ${d.locked ? 'eingerastet' : 'kein Signal'}` : '–';
    lcdVals.usb.textContent = d.connected ? (d.fake ? 'Schein-Gerät' : 'verbunden · 0644:8053') : 'getrennt';
    for (const [m, led] of Object.entries(modeLeds)) led.classList.toggle('on', d.connected && d.mode === m);
    spDot.classList.toggle('pending', !!d.unsaved);
    spTxt.textContent = !d.connected ? 'Gerät nicht verbunden' : d.unsaved ? 'Änderungen noch nicht im Gerät gespeichert' : 'Stand ist im Gerät gespeichert';
    spBtn.disabled = !d.connected;
    renderClock();
  }
  conn.addEventListener('device', (e) => renderDevice(e.detail));
  return { root };
}
