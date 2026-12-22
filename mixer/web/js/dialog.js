// Einfache Dialoge auf der Bühne: Rückfrage und Texteingabe. Beide liefern ein Promise.
import { el } from './controls.js';

function show(card, focus) {
  const ov = el('div', 'overlay dialog-overlay');
  ov.append(card);
  document.querySelector('#stage').append(ov);
  (focus || card.querySelector('button')).focus();
  return ov;
}

export function confirmDialog({ title, text, yes = 'OK', no = 'Abbrechen', danger = false }) {
  return new Promise((resolve) => {
    const card = el('div', 'dialog-card', { role: 'alertdialog', 'aria-modal': 'true', 'aria-label': title });
    const btns = el('div', 'dialog-btns');
    const bNo = el('button', '', { type: 'button', text: no });
    const bYes = el('button', danger ? 'danger' : '', { type: 'button', text: yes });
    btns.append(bNo, bYes);
    card.append(el('h2', '', { text: title }), ...[].concat(text).map((t) => el('p', '', { text: t })), btns);
    const ov = show(card, bNo);
    const done = (v) => { ov.remove(); resolve(v); };
    bNo.addEventListener('click', () => done(false));
    bYes.addEventListener('click', () => done(true));
    ov.addEventListener('click', (e) => { if (e.target === ov) done(false); });
    card.addEventListener('keydown', (e) => { if (e.key === 'Escape') done(false); });
  });
}

// fields: [{name, label, type, value, pattern, hint}] → Objekt mit den Eingaben oder null
export function formDialog({ title, text, fields, yes = 'OK', check }) {
  return new Promise((resolve) => {
    const form = el('form', 'dialog-card', { role: 'dialog', 'aria-modal': 'true', 'aria-label': title, autocomplete: 'off' });
    form.append(el('h2', '', { text: title }));
    if (text) form.append(el('p', '', { text }));
    const inputs = {};
    for (const f of fields) {
      const lab = el('label', 'dialog-field');
      const inp = el('input', '', { type: f.type || 'text', value: f.value || '', spellcheck: 'false',
        ...(f.numeric ? { inputmode: 'numeric' } : {}) });
      lab.append(el('span', '', { text: f.label }), inp);
      inputs[f.name] = inp;
      form.append(lab);
    }
    const msg = el('p', 'dialog-msg', { 'aria-live': 'polite' });
    const btns = el('div', 'dialog-btns');
    const bNo = el('button', '', { type: 'button', text: 'Abbrechen' });
    const bYes = el('button', '', { type: 'submit', text: yes });
    btns.append(bNo, bYes);
    form.append(msg, btns);
    const ov = show(form, Object.values(inputs)[0]);
    const done = (v) => { ov.remove(); resolve(v); };
    bNo.addEventListener('click', () => done(null));
    form.addEventListener('keydown', (e) => { if (e.key === 'Escape') done(null); });
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const vals = Object.fromEntries(Object.entries(inputs).map(([k, i]) => [k, i.value.trim()]));
      const err = check ? check(vals) : null;
      if (err) { msg.textContent = err; return; }
      done(vals);
    });
  });
}
