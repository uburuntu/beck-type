const $ = id => document.getElementById(id);
const assets = specimenAssets(data.site);
const selected = () => Number(document.querySelector('input[name="style"]:checked').value);
const face = index => 'Variant' + index;
const passage = $('sample'), examples = document.querySelectorAll('[data-case]');
document.querySelectorAll('input[name="style"]')[data.selected].checked = true;
passage.value = data.feature.sample;
$('label').textContent = data.feature.label;
$('terms').textContent = data.license;
$('source').textContent = data.source.name + ' · ' + data.feature.label + ' (' + data.feature.tag + ')';
document.querySelector('a[href="#license"]').onclick = () => { $('license').open = true; };

function resize() {
  passage.style.height = 'auto';
  passage.style.height = passage.scrollHeight + 'px';
}
function show(which) {
  for (const button of examples) {
    button.setAttribute('aria-pressed', String(button.dataset.case === which));
    if (which === 'custom' && button.dataset.case === which) button.hidden = false;
  }
  resize();
}
let draft = '';
for (const button of examples) button.onclick = () => {
  const key = button.dataset.case;
  passage.value = key === 'custom' ? draft : data.feature[key];
  show(key);
};
passage.oninput = () => {
  draft = passage.value;
  show('custom');
};
$('size').oninput = () => {
  $('value').textContent = $('size').value + ' px';
  passage.style.fontSize = $('size').value + 'px';
  resize();
};
if (innerWidth < 600) $('size').value = 22;
$('size').oninput();
window.addEventListener('resize', resize);
function choose() {
  const index = selected();
  passage.style.fontFamily = face(index) + ', monospace';
  document.querySelector('h1').style.fontFamily = passage.style.fontFamily;
  $('status').textContent = data.bank[index].name + ' · Regular';
  resize();
}
$('options').onchange = choose;
$('settings').onclick = () => {
  const item = data.bank[selected()];
  download(new Blob([item.profile], {type: 'application/json'}), item.settings);
};
$('font').onclick = async () => {
  const item = data.bank[selected()];
  download(new Blob([await assets.bytes(item.font)], {type: 'font/ttf'}), item.filename);
};
async function start() {
  await Promise.all(data.bank.map((item, i) => assets.load(item.font, face(i))));
  for (const id of ['a', 'b']) $(id).textContent = data.feature.proof;
  for (const id of ['font', 'settings', 'options']) $(id).disabled = false;
  choose();
}
start().catch(() => { $('status').textContent = 'Fonts unavailable. Reload or open the offline proof.'; });
