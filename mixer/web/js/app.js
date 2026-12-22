// Grundgerüst: Skalierung, Seitenwechsel, Anmeldung, Statuschips; Mixer-Seiten mit Kanalzügen und Master.
import { Connection } from './conn.js';
import { SCALE } from './controls.js';
import { Binder } from './binder.js';
import { createStrip, Flyouts, setupGroups } from './strip.js';
import { createMaster } from './master.js';
import { createOutputs } from './outputs.js';
import { createDevicePage } from './devicepage.js';
import { confirmDialog } from './dialog.js';

const STAGE_W = 1280, STAGE_H = 900;
const $ = (sel) => document.querySelector(sel);

// --- Skalierung: die Bühne 1280 × 900 füllt das Fenster, Proportionen bleiben gleich --------
export let scale = 1;
function fit() {
  const w = window.innerWidth, h = window.innerHeight;
  scale = Math.min(w / STAGE_W, h / STAGE_H);
  SCALE.value = scale;
  const stage = $('#stage');
  stage.style.transform = `translate(${(w - STAGE_W * scale) / 2}px, ${(h - STAGE_H * scale) / 2}px) scale(${scale})`;
}
window.addEventListener('resize', fit);
window.visualViewport?.addEventListener('resize', fit);

// --- Seiten ----------------------------------------------------------------------------------
const PAGES = ['analog', 'digital', 'ausgaenge', 'geraet'];
function showPage() {
  const page = PAGES.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'analog';
  for (const sec of document.querySelectorAll('.page')) sec.hidden = sec.dataset.page !== page;
  for (const a of document.querySelectorAll('.tabs a')) a.classList.toggle('active', a.dataset.page === page);
  Flyouts.closeAll();
}
window.addEventListener('hashchange', showPage);

// --- Mixer-Seiten: Kanalzüge 1–10 und 11–20, je mit Master --------------------------------------
const strips = {};
const masters = [];
function buildMixer(conn, binder) {
  for (const box of document.querySelectorAll('.strips')) {
    const first = Number(box.dataset.first);
    for (let n = first; n < first + 10; n++) {
      strips[n] = createStrip(n, binder, conn);
      box.append(strips[n].root);
    }
  }
  setupGroups(strips, binder, conn);
  for (const slot of document.querySelectorAll('.master-slot')) {
    const m = createMaster(binder, conn, { onSave: () => confirmSave(conn) });
    slot.append(m.root);
    masters.push(m);
  }
  // Solo im AUDIO-I/F-Betrieb: der Dienst schaltet die anderen Kanäle stumm; hier wird das sichtbar.
  binder.watch((p) => p === null || /^ch\.\d+\.(solo|mute)$/.test(p), () => {
    const mixerMode = conn.device.mode === 'MIXER';
    const anySolo = Object.values(conn.state?.ch || {}).some((c) => c.solo);
    for (const [n, s] of Object.entries(strips)) {
      s.setImplicitMute(!mixerMode && anySolo && !conn.get(`ch.${n}.solo`));
    }
  });
  conn.addEventListener('meter', (e) => {
    const m = e.detail;
    m.ch.forEach((raw, i) => strips[i + 1].setMeter(raw));
    masters.forEach((ms) => ms.setMeter(m.m));
    for (let n = 1; n <= 20; n++) strips[n].setGr(m.gr?.[n]);
  });
  conn.addEventListener('offline', () => {
    for (let n = 1; n <= 20; n++) { strips[n].setMeter(0); strips[n].setGr(null); }
    masters.forEach((ms) => ms.setMeter([0, 0]));
  });
}

// Speichern im Gerät nur nach Rückfrage
async function confirmSave(conn) {
  const ok = await confirmDialog({
    title: 'Im Gerät speichern?', yes: 'Speichern', danger: true,
    text: 'Der aktuelle Mixer-Stand wird dauerhaft im Gerät gesichert und gilt dann auch ohne Rechner. ' +
      'Der bisher im Gerät gespeicherte Stand wird überschrieben.',
  });
  if (ok) conn.send({ t: 'save', confirm: true });
}

// --- Seiten Ausgänge und Gerät -----------------------------------------------------------------
function buildOtherPages(conn, binder) {
  const outputs = createOutputs(binder, conn, { onSave: () => confirmSave(conn) });
  $('#page-ausgaenge').replaceChildren(outputs.root);
  masters.push({ setMeter() {}, setUnsaved: outputs.setUnsaved });
  const dev = createDevicePage(binder, conn, { onSave: () => confirmSave(conn) });
  $('#page-geraet').replaceChildren(dev.root);
}

// --- Statuschips -----------------------------------------------------------------------------
function chip(id, text, level) {
  const el = $(id);
  const txt = el.querySelector('.txt');
  (txt || el).textContent = text;
  el.classList.remove('ok', 'warn', 'bad');
  if (level) el.classList.add(level);
}

function renderDevice(d) {
  if (!d.connected) {
    chip('#chip-mode', d.fake ? 'Schein-Gerät' : 'Gerät getrennt');
    chip('#chip-rate', '–');
    chip('#chip-clock', '–', 'bad');
    chip('#chip-fw', '–');
  } else {
    chip('#chip-mode', d.fake ? `${d.mode} (Schein)` : (d.mode ?? '–'));
    chip('#chip-rate', d.rate ? `${(d.rate / 1000).toLocaleString('de-DE')} kHz` : '–');
    chip('#chip-clock', d.clock ?? '–', d.locked ? 'ok' : 'bad');
    chip('#chip-fw', d.fw ? `FW ${(d.fw / 100).toFixed(2)}` : '–');
  }
  $('#chip-unsaved').hidden = !d.unsaved;
  masters.forEach((m) => m.setUnsaved(d.unsaved, d.connected));
}

// --- Anmeldung -------------------------------------------------------------------------------
function setupLogin(conn) {
  const pin = $('#pin');
  $('#keypad').addEventListener('click', (e) => {
    const k = e.target.closest('button')?.dataset.k;
    if (!k) return;
    if (k === 'del') pin.value = pin.value.slice(0, -1);
    else if (pin.value.length < 12) pin.value += k;
  });
  $('#login-form').addEventListener('submit', (e) => {
    e.preventDefault();
    if (!/^\d{4,12}$/.test(pin.value)) { loginMsg('4 bis 12 Ziffern', true); return; }
    loginMsg('prüfe …');
    conn.login(pin.value);
    pin.value = '';
  });
  conn.addEventListener('needpin', (e) => {
    $('#login').hidden = false;
    loginMsg(e.detail.msg, e.detail.error);
    pin.focus({ preventScroll: true });
  });
  conn.addEventListener('snapshot', () => { $('#login').hidden = true; });
}

function loginMsg(text, err = false) {
  const p = $('#login-msg');
  p.textContent = text;
  p.classList.toggle('err', !!err);
}

// --- Start -----------------------------------------------------------------------------------
const wsUrl = `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`;
export const conn = new Connection(wsUrl);
window.us20x20 = conn;              // zum Ausprobieren in der Browser-Konsole

function setOffline(off) { document.body.classList.toggle('offline', off); }

conn.addEventListener('status', (e) => chip('#chip-conn', e.detail.text, e.detail.level));
conn.addEventListener('offline', () => setOffline(true));
conn.addEventListener('snapshot', () => setOffline(false));
conn.addEventListener('device', (e) => renderDevice(e.detail));
conn.addEventListener('error', (e) => console.warn('Dienst:', e.detail.msg));

const binder = new Binder(conn);
buildMixer(conn, binder);
buildOtherPages(conn, binder);
fit();
showPage();
setupLogin(conn);
conn.start();
