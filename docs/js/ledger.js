// The file never leaves the browser. Do not display prompts or raw model text.
function summarizeLedger(text) {
  const rows = text.split(/\r?\n/).filter(line => line.trim());
  if (!rows.length) throw Error('The ledger is empty.');
  const seen = new Set();
  const groups = new Map();
  let run = null;
  for (const [index, line] of rows.entries()) {
    let record;
    try { record = JSON.parse(line); }
    catch { throw Error('Invalid JSON on record ' + (index + 1)); }
    const { id, cell, status, verified, answerable, abstained, elapsed_s, tag, plan } = record || {};
    if (typeof id !== 'string' || !id || typeof cell !== 'string' || !cell || cell.length > 90 ||
        !['ok','error','malformed'].includes(status) ||
        ![verified, answerable, abstained].every(v => typeof v === 'boolean') ||
        (verified && !answerable) || (abstained && answerable) ||
        ((verified || abstained) && status !== 'ok') ||
        !Number.isFinite(elapsed_s) || elapsed_s < 0) {
      throw Error('Unexpected fields on record ' + (index + 1));
    }
    const key = JSON.stringify([tag,plan]);
    if (run !== null && run !== key) throw Error('Use one environment tag and plan per file.');
    run = key;
    if (seen.has(id)) throw Error('Duplicate trial on record ' + (index + 1));
    seen.add(id);
    const g = groups.get(cell) || {cell, attempts:0, errors:0, verified:0, answerable:0, abstained:0, times:[]};
    g.attempts++;
    g.errors += status === 'ok' ? 0 : 1;
    g.verified += Number(verified);
    g.answerable += Number(answerable);
    g.abstained += Number(abstained);
    g.times.push(elapsed_s);
    groups.set(cell, g);
  }
  return [...groups.values()].map(g => {
    g.times.sort((a,b) => a-b);
    return [g.cell, g.attempts, g.errors, g.verified,
      g.answerable ? (100*g.verified/g.answerable).toFixed(1)+'%' : '—',
      g.abstained, g.times[Math.ceil(.95*g.attempts)-1].toFixed(2)];
  });
}
if (typeof module !== 'undefined') module.exports = summarizeLedger;
if (typeof document !== 'undefined') {
  const input = document.querySelector('#ledger');
  const message = document.querySelector('#summary');
  const table = document.querySelector('#compare');
  function display(text, title) {
    const data = summarizeLedger(text);
    const body = table.querySelector('tbody');
    body.replaceChildren();
    for (const fields of data) {
      const tr = body.insertRow();
      for (const value of fields) tr.insertCell().textContent = value;
    }
    table.hidden = false;
    message.textContent = title+' · '+data.length+' configuration(s). Rate uses answerable trials only.';
  }
  let revision = 0;
  document.querySelector('#show-fixture').addEventListener('click', () => {
    revision++;
    input.value = '';
    display(allocation.mock, 'Synthetic example');
  });
  input.addEventListener('change',async () => {
    const ticket = ++revision;
    table.hidden = true;
    message.textContent = '';
    const file = input.files[0];
    if (!file) return;
    try {
      if (file.size > 32 * 1024 * 1024) throw Error('Choose a ledger smaller than 32 MiB.');
      const text = await file.text();
      if (ticket === revision) display(text, 'Local preview');
    } catch(e) { if (ticket === revision) message.textContent = e.message; }
  });
}
