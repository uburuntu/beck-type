'use strict';
const $ = id => document.getElementById(id);
const element = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
};
const decode = value => Uint8Array.from(atob(value), c => c.charCodeAt(0));
const {fonts, words, report} = JSON.parse(new TextDecoder().decode(decode('PAYLOAD64')));
const letters = 'ABCDEF';
const one = fonts.length === 1;
let size = report.sizes[0], key = false, index = 0, sheet = false;
// Sample layouts directly. Taking the first font of each group after
// shuffling fonts would favor groups with more matching treatments.
function shuffle(items, random) {
  const shuffled = items.slice();
  for (let i = shuffled.length - 1; i > 0; --i) {
    const pick = Math.floor(random() * (i + 1));
    [shuffled[i], shuffled[pick]] = [shuffled[pick], shuffled[i]];
  }
  return shuffled;
}
function presentation(sets, random = Math.random) {
  const grouped = shuffle(sets, random);
  const single = sets.every(set => set.length === 1)
    ? grouped : shuffle(sets.flat().map(n => [n]), random);
  return {grouped, single};
}
const orders = report.groups.map(sets => presentation(sets));
const all = words.map((_, i) => i);
const notes = words.map(() => ({choice:null, notes:'', revealed:false}));
function subset() {
  return $('changed').checked ? report.different.map(n => n - 1) : all;
}
function count() {
  const done = notes.filter(n => n.choice !== null || n.notes.trim()).length;
  $('count').textContent = done + ' / ' + words.length + ' reviewed';
}
function groups(i) {
  return $('group').checked ? orders[i].grouped : orders[i].single;
}
function vote(i, value) {
  const n = notes[i];
  n.choice = value;
  n.size = size;
  n.rows = groups(i);
  n.afterReveal = n.revealed;
  count();
  if (sheet) {
    const parent = $('entry' + i);
    parent.replaceChildren(...rows(i));
  } else draw();
}
function rows(i) {
  if (key) notes[i].revealed = true;
  return groups(i).map((set, j) => {
    const source = set[0] - 1;
    const button = element('button','choice');
    button.setAttribute('aria-pressed', JSON.stringify(notes[i].choice) === JSON.stringify(set));
    button.onclick = () => vote(i, set);
    const line = element('span','specimen',words[i]);
    line.lang = report.language || 'und';
    line.dir = 'auto';
    line.style.fontFamily = 'Reading' + source;
    const metrics = report.fonts[source];
    const actual = size * metrics.scale;
    line.style.fontSize = actual + 'px';
    const copy = element('span','copy');
    if (key) copy.append(element('span','identity',set.map(n => 'Font ' + n + ' · ' + report.fonts[n-1].sha256.slice(0,10)).join('  /  ')));
    if (report.measure) {
      const frame = element('span','frame');
      frame.style.width = report.measure + 'px';
      frame.append(line);
      copy.append(frame);
    } else copy.append(line);
    if (key && (report.measure || report.match_height)) {
      const clip = metrics.overflow.find(v => v.sample === i + 1 && v.size === size);
      const fit = !report.measure ? '' : clip ? ' · exceeds by ' + clip.over_by.toFixed(2) + ' px' : ' · fits';
      const limit = metrics.fit ? ' · set fits at '+metrics.fit.css_px+' px with '+metrics.fit.left_padding.toFixed(2)+' px left padding' : '';
      copy.append(element('span','identity',actual.toFixed(2)+' px'+fit+limit));
    }
    button.append(element('span','letter',letters[j]),copy);
    return button;
  });
}
function draw() {
  const shown = subset();
  if (!shown.includes(index)) index = shown[0];
  const position = shown.indexOf(index);
  $('single').hidden = sheet;
  $('sheet').hidden = !sheet;
  $('mode').textContent = sheet ? 'One sample' : 'All samples';
  $('question').textContent = sheet ? 'Reading sheet' : one ? 'What do you read?' : 'Which line reads best?';
  $('progress').textContent = sheet ? shown.length + ' samples' : 'Sample ' + (index + 1) + ' of ' + words.length;
  $('hint').textContent = sheet ? 'Each sample keeps its own row order. Select a line to record a choice. Use One sample for notes and ties.' :
    one ? 'Transcribe the word, then reveal the original spelling. Select the line to mark it as reviewed.' :
    'Choose a line or mark a tie. Each sample shuffles the order. Use the notes to record words you find hard to read.';
  $('sizes').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', Number(b.value) === size));
  $('reveal').setAttribute('aria-pressed',key);
  $('reveal').textContent = key ? 'Hide key' : 'Reveal key';
  $('sheet').replaceChildren();
  $('deck').replaceChildren();
  if (sheet) {
    const list = document.createDocumentFragment();
    for (const i of shown) {
      const section = element('section');
      const entry = element('div');
      entry.id = 'entry' + i;
      entry.append(...rows(i));
      const heading = element('div','num','Sample ' + (i + 1));
      section.append(heading,entry);
      list.append(section);
    }
    $('sheet').append(list);
  } else {
    $('deck').append(...rows(index));
    $('answer').hidden = !key;
    $('answer').textContent = key ? words[index] : '';
    $('notes').value = notes[index].notes;
    $('tie').hidden = groups(index).length < 2;
    if (!one && $('tie').hidden) {
      $('question').textContent = 'Matching outlines';
      $('hint').textContent = 'All versions share this layout. Turn off grouping to compare their rendering.';
    }
    $('tie').setAttribute('aria-pressed',notes[index].choice === 'tie');
    $('clear').disabled = notes[index].choice === null;
    $('number').value = position + 1;
    $('number').max = shown.length;
    $('total').textContent = '/ ' + shown.length;
    $('prev').disabled = position === 0;
    $('next').disabled = position === shown.length - 1;
  }
  count();
}
function jump(i) {
  const pick = subset()[i];
  if (pick !== undefined) {
    index = pick;
    key = false;
  }
  draw();
}
$('next').onclick = () => jump(subset().indexOf(index) + 1);
$('prev').onclick = () => jump(subset().indexOf(index) - 1);
$('number').onchange = () => jump(Number($('number').value) - 1);
$('tie').onclick = () => vote(index,'tie');
$('clear').onclick = () => vote(index,null);
$('reveal').onclick = () => { key = !key; draw(); };
$('mode').onclick = () => { sheet = !sheet; key = false; draw(); };
$('collapse').hidden = one || !report.groups.some(g => g.length < fonts.length);
$('group').onchange = draw;
$('filter').hidden = !report.different.length;
$('changed').onchange = () => { key = false; draw(); };
$('notes').oninput = () => {
  const record = notes[index];
  record.notes = $('notes').value;
  record.noteSize = size;
  record.noteRows = groups(index);
  record.notesAfterReveal = record.revealed;
  count();
};
$('save').onclick = () => {
  const data = {
    samples_sha256:report.samples_sha256, language:report.language,
    match_height:report.match_height, measure:report.measure,
    scales:report.fonts.map(f=>f.scale), sizes:report.sizes,
    fonts:report.fonts.map(f => f.sha256),
    responses:notes.map((record,i) => ({
      sample:i+1, order:orders[i].single.flat(), groupOrder:orders[i].grouped, ...record
    }))
  };
  const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
  const a = element('a');
  a.href = url;
  a.download = 'reading-review.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
};
if(report.match_height || report.measure) {
  $('frame').textContent = [
    report.match_height && 'Sizes matched by the ink height of '+report.match_height,
    report.measure && report.measure+' px measure'
  ].filter(Boolean).join(' · ');
  $('frame').hidden = false;
}
for (const px of report.sizes) {
  const button = element('button', '', px + ' px');
  button.value = px;
  button.onclick = () => { size = px; draw(); };
  $('sizes').append(button);
}
Promise.all(fonts.map(async (encoded,i) => {
  const face = new FontFace('Reading' + i, decode(encoded));
  document.fonts.add(await face.load());
})).then(() => {
  draw();
  $('loading').hidden = true;
  $('ready').hidden = false;
  $('mode').disabled = $('save').disabled = false;
}).catch(() => {
  $('loading').textContent = 'The browser could not load all local fonts. The trial is unavailable.';
});
