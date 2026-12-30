const $ = id => document.getElementById(id);
const assets = specimenAssets(data.site);
const selected = () => Number(document.querySelector('input[name="style"]:checked').value);
const face = index => 'Variant' + index;
document.querySelectorAll('input[name="style"]')[data.selected].checked = true;
$('sample').value = data.feature.sample;
$('label').textContent = data.feature.label;
$('terms').textContent = data.license;
$('source').textContent = data.source.name + ' · ' + data.feature.label + ' (' + data.feature.tag + ')';
document.querySelector('a[href="#license"]').onclick = () => { $('license').open = true; };
$('size').oninput = () => {
  $('value').textContent = $('size').value + ' px';
  $('sample').style.fontSize = $('size').value + 'px';
};
if (innerWidth < 600) $('size').value = 22;
$('size').oninput();
function choose() {
  const index = selected();
  $('sample').style.fontFamily = face(index) + ', monospace';
  $('status').textContent = data.bank[index].name + ' · Regular';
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
