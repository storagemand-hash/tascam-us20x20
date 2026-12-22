// Skeleton: scaling, page switching, login, status chips; mixer pages with channel strips and master.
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

// --- Scaling: the 1280 × 900 stage fills the window, proportions stay the same -------------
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

// --- Pages -----------------------------------------------------------------------------------
const PAGES = ['analog', 'digital', 'outputs', 'device'];
function showPage() {
  const page = PAGES.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'analog';
  for (const sec of document.querySelectorAll('.page')) sec.hidden = sec.dataset.page !== page;
  for (const a of document.querySelectorAll('.tabs a')) a.classList.toggle('active', a.dataset.page === page);
  Flyouts.closeAll();
}
window.addEventListener('hashchange', showPage);

// --- Mixer pages: channel strips 1–10 and 11–20, each with master -------------------------------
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
  // Solo in AUDIO I/F mode: the service mutes the other channels; this makes it visible here.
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

// Save to device only after confirmation
async function confirmSave(conn) {
  const ok = await confirmDialog({
    title: 'Save to device?', yes: 'Save', danger: true,
    text: 'The current mixer state is stored permanently in the device and then also applies without a computer. ' +
      'The state previously saved in the device is overwritten.',
  });
  if (ok) conn.send({ t: 'save', confirm: true });
}

// --- Outputs and Device pages ------------------------------------------------------------------
function buildOtherPages(conn, binder) {
  const outputs = createOutputs(binder, conn, { onSave: () => confirmSave(conn) });
  $('#page-outputs').replaceChildren(outputs.root);
  masters.push({ setMeter() {}, setUnsaved: outputs.setUnsaved });
  const dev = createDevicePage(binder, conn, { onSave: () => confirmSave(conn) });
  $('#page-device').replaceChildren(dev.root);
}

// --- Status chips ----------------------------------------------------------------------------
function chip(id, text, level) {
  const el = $(id);
  const txt = el.querySelector('.txt');
  (txt || el).textContent = text;
  el.classList.remove('ok', 'warn', 'bad');
  if (level) el.classList.add(level);
}

function renderDevice(d) {
  if (!d.connected) {
    chip('#chip-mode', d.fake ? 'Fake device' : 'Device disconnected');
    chip('#chip-rate', '–');
    chip('#chip-clock', '–', 'bad');
    chip('#chip-fw', '–');
  } else {
    chip('#chip-mode', d.fake ? `${d.mode} (fake)` : (d.mode ?? '–'));
    chip('#chip-rate', d.rate ? `${(d.rate / 1000).toLocaleString('en-US')} kHz` : '–');
    chip('#chip-clock', d.clock ?? '–', d.locked ? 'ok' : 'bad');
    chip('#chip-fw', d.fw ? `FW ${(d.fw / 100).toFixed(2)}` : '–');
  }
  $('#chip-unsaved').hidden = !d.unsaved;
  masters.forEach((m) => m.setUnsaved(d.unsaved, d.connected));
}

// --- Login -----------------------------------------------------------------------------------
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
    if (!/^\d{4,12}$/.test(pin.value)) { loginMsg('4 to 12 digits', true); return; }
    loginMsg('checking …');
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
window.us20x20 = conn;              // for experiments in the browser console

function setOffline(off) { document.body.classList.toggle('offline', off); }

conn.addEventListener('status', (e) => chip('#chip-conn', e.detail.text, e.detail.level));
conn.addEventListener('offline', () => setOffline(true));
conn.addEventListener('snapshot', () => setOffline(false));
conn.addEventListener('device', (e) => renderDevice(e.detail));
conn.addEventListener('error', (e) => console.warn('Service:', e.detail.msg));

const binder = new Binder(conn);
buildMixer(conn, binder);
buildOtherPages(conn, binder);
fit();
showPage();
setupLogin(conn);
conn.start();
