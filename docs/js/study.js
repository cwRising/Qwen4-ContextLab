// Site interactions read the same versioned study data as the CLI.
(() => {
  const $ = id => document.getElementById(id);
  const menu = $('menu-toggle');
  const closeMenu = () => menu.setAttribute('aria-expanded', 'false');
  menu.onclick = () => menu.setAttribute('aria-expanded', menu.getAttribute('aria-expanded') !== 'true');
  $('section-links').onclick = closeMenu;
  document.addEventListener('click', e => { if (!e.target.closest('nav')) closeMenu(); });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
      closeMenu();
      menu.focus();
    }
  });

  let position = '50';
  let language = 'en';
  const pages = $('pages');
  function drawRecords() {
    const sample = allocation.examples[position][language];
    const exact = sample.records.findIndex(row => row.startsWith('[' + sample.citation + ']'));
    const role = i => i === exact ? 'Source' : i === sample.decoy ? 'Near match' : 'Other record';
    function select(i) {
      for (const [j, node] of Array.from(pages.children).entries()) {
        node.setAttribute('aria-pressed', i === j);
      }
      $('record-tag').textContent = 'RECORD '+String(i+1).padStart(2,'0')+'   /   '+role(i).toUpperCase();
      $('record-text').lang = language;
      $('record-text').textContent = sample.records[i];
    }
    $('sample-target').textContent = 'FIND THE RETEST COUNT   /   '+sample.target;
    $('seed').textContent = 'SEED '+String(sample.seed).padStart(2,'0');
    $('expected').textContent = sample.answer+' · '+sample.citation;
    pages.replaceChildren();
    sample.records.forEach((row,i) => {
      const page = document.createElement('button');
      page.setAttribute('aria-label','Record '+(i+1)+', '+role(i));
      page.className = i === exact ? 'source' : i === sample.decoy ? 'decoy' : '';
      page.textContent = String(i+1).padStart(2,'0');
      page.onclick = () => select(i);
      pages.append(page);
    });
    select(exact === -1 ? sample.decoy : exact);
  }
  document.querySelectorAll('.switcher button').forEach(b => {
    b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true');
    b.onclick = () => {
      for (const other of b.parentElement.children) other.setAttribute('aria-pressed', b === other);
      if (b.dataset.pos) position = b.dataset.pos;
      if (b.dataset.lang) language = b.dataset.lang;
      drawRecords();
    };
  });
  drawRecords();

  const weight = $('weight');
  const size = $('window-size');
  for (const q of allocation.weights) weight.add(new Option(q,q));
  for (const w of allocation.full.windows) size.add(new Option(w.tokens/1024+'K',w.tokens));
  const notes = {
    auto: 'Check how many layers the server placed on the GPU. Free memory can change that decision.',
    host8: 'Check host memory and latency. Moving expert weights to the CPU can add work on the host.',
    kv8: 'Check the cache types and attention backend in the startup log. These settings change together.'
  };
  let version = 0;
  function preview() {
    version++;
    const mode = document.querySelector('input[name="mode"]:checked').value;
    const w = allocation.full.windows.find(w => w.tokens === Number(size.value));
    const perWindow = allocation.weights.length * Object.keys(allocation.profiles).length;
    $('command').textContent = 'python3 -m contextlab launch '+[weight.value,size.value,mode].join('-');
    $('flags').textContent = allocation.profiles[mode].join(' ');
    $('per-cell').textContent = w.requests/perWindow;
    $('cell-time').textContent = w.hours/perWindow+' h';
    $('memory-note').textContent = notes[mode];
    $('copy').textContent = 'Copy';
  }
  document.querySelector('.settings').addEventListener('change',preview);
  $('copy').onclick = async () => {
    const rev = version;
    try {
      await navigator.clipboard.writeText($('command').textContent);
      if (rev === version) $('copy').textContent = 'Copied ✓';
    } catch {
      if (rev !== version) return;
      const range = document.createRange();
      range.selectNodeContents($('command'));
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      $('copy').textContent = 'Select and copy';
    }
  };
  preview();
})();
