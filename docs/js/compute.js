// Use the same window allowances as the Python CLI. No remote data is loaded.
(() => {
  const plan = allocation.full;
  const windows = plan.windows;
  const largest = Math.max(...windows.map(w => w.hours));
  const byId = id => document.getElementById(id);
  const labels = [
    'Establish a short-context reference for latency and source accuracy.',
    'Repeat the pilot prompts at four times the window capacity and compare retrieval errors.',
    'Check whether moving the target to the middle changes citation accuracy.',
    'Compare cache precision and CPU offload under higher memory pressure.',
    'Test the longest window for truncation and memory failures before committing to the full sweep.'
  ];
  function select(index) {
    const row = windows[index];
    const percent = (row.hours * 100 / plan.total_gpu_hours).toFixed(1);
    Array.from(byId('windows').children).forEach((b, i) => b.setAttribute('aria-pressed', i === index));
    byId('focus-label').textContent = (row.tokens / 1024)+'K TOKENS   /   '+percent+'% OF TOTAL';
    byId('window-time').textContent = row.hours;
    byId('formula').textContent = row.requests.toLocaleString('en-US')+' trials × '+row.seconds_per_trial+' s ÷ 3,600';
    byId('insight').textContent = labels[index];
  }
  windows.forEach((w,index) => {
    const b = document.createElement('button');
    const name = document.createElement('span');
    const bar = document.createElement('span');
    const value = document.createElement('span');
    name.textContent = w.tokens/1024+'K';
    bar.className = 'track';
    bar.style.setProperty('--fill', 100*w.hours/largest+'%');
    value.textContent = w.hours+' h';
    b.append(name,bar,value);
    b.addEventListener('click',() => select(index));
    byId('windows').append(b);
  });
  select(windows.length-1);
})();
