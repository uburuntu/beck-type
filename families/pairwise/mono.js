function createDiagramEditor({mixer, family, assets, replay, uiFace, openFile}) {
  const {catalog, bank, defaults} = mixer;
  const {ids, resolve} = createMixer({catalog, bank, assets, family, alias:'pwmono'});
  const get = key => document.getElementById('mono-' + key);
  const editor = get('editor'), style = get('style'), proof = get('proof'), sample = get('sample');
  const original = get('original'), save = get('save'), error = get('error');
  const checks = [];
  let generation = 0, comparing = false;
  get('base').textContent = catalog.label;
  for (const key of catalog.styles) style.add(new Option(key, key));
  for (const id of ids) {
    const entry = catalog.features[id];
    const row = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.value = id;
    input.setAttribute('aria-label', entry.label);
    input.onchange = () => refresh();
    const title = document.createElement('span');
    const detail = document.createElement('small');
    detail.textContent = entry.origin + ' · ' + catalog.tags[id];
    title.append(entry.label, detail);
    const example = document.createElement('code');
    example.setAttribute('aria-hidden', 'true');
    example.textContent = entry.sample;
    row.append(input, title, example);
    checks.push(input);
    get('features').append(row);
  }
  function apply(input) {
    const {profile} = resolve(input);
    style.value = profile.style;
    for (const field of checks) field.checked = profile.features.includes(field.value);
  }
  function selection() {
    return resolve({version:2, base:catalog.base, style:style.value,
                    features:checks.filter(field => field.checked).map(field => field.value)});
  }
  function reset() {
    // Only the example uses accent ink. User text always shapes in one uninterrupted run.
    const rows = [['OSL ', '-->', ' CPH  ', '(+)'], ['[1342769586]', ' 9°C'], ['[#######---]', ' 70%']];
    proof.replaceChildren();
    for (const [i, row] of rows.entries()) {
      if (i) proof.append('\n');
      for (const part of row) {
        if (part.includes(' ')) proof.append(part);
        else {
          const mark = document.createElement('span');
          mark.textContent = part;
          proof.append(mark);
        }
      }
    }
    sample.value = proof.textContent;
    proof.style.removeProperty('--fit');
    proof.scrollTop = proof.scrollLeft = 0;
  }
  sample.oninput = () => {
    proof.textContent = sample.value;
    let longest = 18;
    for (const line of sample.value.split('\n')) {
      let width = 0;
      for (const c of line) width += c === '\t' ? 4 - width % 4 : 1;
      longest = Math.max(longest, width);
    }
    proof.style.setProperty('--fit', (159.3 / longest) + 'cqw');
  };
  sample.onscroll = () => {
    for (const [axis, size] of [['Top', 'Height'], ['Left', 'Width']]) {
      const max = node => node['scroll' + size] - node['client' + size];
      if (max(sample) > 0) proof['scroll' + axis] = max(proof) * sample['scroll' + axis] / max(sample);
    }
  };
  function hide() {
    generation++;
    editor.hidden = true;
    replay.clear();
  }
  async function refresh(showOriginal = false) {
    const request = ++generation;
    comparing = showOriginal;
    const item = selection();
    const clean = resolve({...item.profile, features:[]});
    replay.clear();
    error.textContent = '';
    save.disabled = true;
    editor.setAttribute('aria-busy', 'true');
    try {
      const [selected, normal, ui] = await Promise.all([item.load(), clean.load(), uiFace()]);
      if (request !== generation) return;
      document.documentElement.style.setProperty('--ui', ui);
      editor.style.setProperty('--diagram', comparing ? normal : selected);
      original.setAttribute('aria-pressed', String(comparing));
      original.textContent = comparing ? 'Show my mix' : 'Show original';
      get('family').textContent = item.name + ' ' + item.profile.style;
      get('setup').textContent = item.profile.features.length
        ? 'Keep contextual alternates on in your editor to see your selected drawings.'
        : 'All drawings are off. This font keeps the original letterforms.';
      replay.set({mode:'mono', selected, original:normal, same:selected === normal});
      save.onclick = item.font;
      save.firstChild.textContent = comparing ? 'Download my mix ' : 'Download font ';
      save.disabled = false;
    } catch {
      if (request !== generation) return;
      editor.style.removeProperty('--diagram');
      get('family').textContent = '';
      get('setup').textContent = '';
      const retry = document.createElement('button');
      retry.textContent = 'Retry';
      retry.onclick = () => refresh();
      error.replaceChildren('Could not load this mix. ', retry);
    } finally {
      if (request === generation) editor.setAttribute('aria-busy', 'false');
    }
  }
  style.onchange = () => refresh();
  original.onclick = () => refresh(!comparing);
  get('reset').onclick = reset;
  get('profile').onclick = () => selection().save();
  get('restore').onclick = openFile;
  reset();
  apply(defaults);
  return {apply, hide, show() {editor.hidden = false; refresh();}};
}
