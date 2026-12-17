const byId = id => document.getElementById(id);
const samples = [
  {notes:['Station C-18B logged 732 particles on retest.',
    'Station C-18 initially counted 412 particles. The retest recorded 427.',
    'Station C-19 measured 427 particles on its second pass.'],
    question:'What was the retest count at C-18?',
    options:['412 · S01','427 · S03','427 · S02'], correct:2, source:1,
    reason:'S02 gives the retest value. S03 has the same number for a different station.'},
  {notes:['样本站点 A7 的复测结果为 83。','站点 A7B 首次读数为 78，复测读数为 81。','A7 首次读数为 80。'],
    question:'站点 A7 的复测读数是多少？',
    options:['83 · S01','81 · S02','80 · S03'], correct:0, source:0,
    reason:'S01 提供了 A7 的复测数据。A7B 是另一个站点。'},
  {notes:['Station N-40 was recalibrated on July 8.',
    'At N-41B the new sensor recorded 229 particles.',
    'At N-14 the new sensor recorded 212 particles.'],
    question:'How many particles did the new sensor at N-41 record?',
    options:['229 · S02','Unknown · No source','212 · S03'], correct:1, source:-1,
    reason:'N-41 is missing. Correct abstentions are tracked separately.'}
];
let ix = 0;
function draw() {
  const item = samples[ix];
  byId('index').textContent = '0'+(ix+1)+' / 03';
  byId('notes').replaceChildren();
  byId('choices').replaceChildren();
  byId('result').textContent = '';
  byId('question').textContent = item.question;
  item.notes.forEach((note, i) => {
    const row = document.createElement('div');
    const badge = document.createElement('b');
    badge.textContent = 'S0'+(i+1);
    row.append(badge, note);
    byId('notes').append(row);
  });
  item.options.forEach((option, i) => {
    const b = document.createElement('button');
    b.textContent = option;
    b.onclick = () => {
      for(const other of byId('choices').children) other.className = '';
      b.className = i === item.correct ? 'yes' : 'no';
      byId('result').textContent = (i === item.correct ? 'Correct. ' : 'Check again. ')+item.reason;
      if(item.source>=0) byId('notes').children[item.source].className='match';
    };
    byId('choices').append(b);
  });
}
byId('next').onclick = () => { ix = (ix + 1) % samples.length; draw(); };
function update(){
  const values = ['rate','hours','attempts','verified'].map(id => byId(id).valueAsNumber);
  const v = estimate(...values);
  byId('dollars').textContent = v && v.cost !== null ? '$'+v.cost.toFixed(4) : '—';
  byId('caption').textContent = !v ? 'Check the inputs. Verified cannot exceed attempts.' :
    '$'+v.spend.toFixed(2)+' total · '+values[3]+' verified out of '+values[2];
}
document.querySelector('.fields').oninput = update;
draw(); update();
