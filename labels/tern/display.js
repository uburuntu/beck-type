const $ = id => document.getElementById(id);
const trip = $('trip'), direction = $('direction'), dialog = $('proof');
let renderCount = 0;

function show(i) {
  trip.value = String(i);
  dialog.showModal();
  update();
}

function update() {
  direction.value = 'auto';
  draw();
}

async function draw() {
  const count = ++renderCount;
  const item = data[trip.value + '-' + direction.value];
  const glyph = $('glyph'), ref = $('ref'), label = $('label'), row = $('brow');
  const scale = glyph.parentNode.getBoundingClientRect().width / item.width;
  glyph.setAttribute('viewBox', '0 0 ' + item.width + ' ' + item.height);
  glyph.setAttribute('aria-label', item.text);
  glyph.setAttribute('width', '100%');
  ref.setAttribute('href', '#' + item.uid);
  ref.setAttribute('transform',
    'translate(' + item.x + ' ' + item.y + ') scale(' + item.scale + ' ' + -item.scale + ')');
  for (const sample of document.querySelectorAll('.sample')) {
    sample.style.height = item.height * scale + 'px';
  }

  label.lang = item.lang;
  label.dir = item.direction;
  label.textContent = item.text;
  let faces = [];
  try { faces = await document.fonts.load('64px Test', item.text); } catch {}
  if (count !== renderCount) return;

  // The empty inline-block shares the text's baseline. Measure it before scaling.
  row.style.transform = 'none';
  const base = $('baseline').getBoundingClientRect().top - row.getBoundingClientRect().top;
  row.style.left = item.x * scale + 'px';
  row.style.top = (item.y - base) * scale + 'px';
  row.style.transform = 'scale(' + scale + ')';
  const browserDir = getComputedStyle(label).direction;
  $('gdir').textContent = item.proof_direction.toUpperCase();
  $('bdir').textContent = browserDir.toUpperCase();

  let warn = browserDir !== item.proof_direction;
  let message = 'Both rows use the same base direction. Check the names and numbers against the outlines above.';
  if (warn && item.direction === 'auto' && item.first_strong === browserDir) {
    message = 'The groups have changed places. Glyphry looks past the isolate when choosing a base direction. This browser found a strong character inside it. Choose an explicit direction for both.';
  } else if (warn) {
    message = 'The base directions differ. Try an explicit direction and check the order of the groups.';
  }
  if (!faces.length) {
    message = 'DejaVu Sans is unavailable on this device. The browser may use fallback fonts. The upper row preserves the original proof.';
    warn = true;
  }
  $('hint').classList.toggle('warning', warn);
  $('hint').textContent = message;
}

window.addEventListener('resize', () => { if (dialog.open) draw(); });
dialog.addEventListener('click', e => {
  if (e.target !== dialog) return;
  const r = dialog.getBoundingClientRect();
  if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
});
