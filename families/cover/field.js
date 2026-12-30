const $ = id => document.getElementById(id);
const draft = $('draft'), size = $('size'), compare = $('compare');
function measure() {
  draft.style.height = 'auto';
  draft.style.height = draft.scrollHeight + 'px';
}
function render() {
  $('reference').textContent = draft.value;
  $('try').style.setProperty('--size',size.value+'px');
  document.querySelector('output').value = size.value+' px';
  measure();
}
function reset() {
  size.value = Math.min(64,Math.floor((draft.clientWidth-10) / (.61*draft.defaultValue.length)));
  draft.value = draft.defaultValue;
  render();
}
compare.onclick = () => {
  $('base').hidden = !$('base').hidden;
  compare.setAttribute('aria-pressed',String(!$('base').hidden));
  compare.textContent = $('base').hidden ? 'Compare original' : 'Hide original';
};
for (const button of document.querySelectorAll('[data-text]')) {
  button.onclick = () => {
    draft.value = button.textContent;
    render();
  };
}
for (const button of document.querySelectorAll('[data-cut]')) {
  button.onclick = () => {
    for (const b of document.querySelectorAll('[data-cut]')) b.setAttribute('aria-pressed',String(b===button));
    for (const layer of document.querySelectorAll('.print use')) layer.setAttribute('href','#cut-'+button.dataset.cut);
  };
}
size.oninput = draft.oninput = render;
$('reset').onclick = reset;
reset();
Promise.all([...document.fonts].map(face => face.load())).then(measure, () => {
  $('font-error').hidden = false;
});
window.addEventListener('resize',measure);
