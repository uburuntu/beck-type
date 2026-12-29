// Bind controls shared by specimens whose styles ship together.
function staticSpecimen({data, assets, prefix, onReady, copyText}) {
  const get = id => document.getElementById(id);
  const stem = data.catalog.family.replaceAll(' ', '');
  const buttons = new WeakMap();
  async function copy(button, text) {
    const target = button.dataset.copy;
    const previous = buttons.get(button);
    if (previous && previous.target === target) return;
    const stamp = {target};
    buttons.set(button, stamp);
    const original = button.textContent;
    let ok = false;
    try {
      await navigator.clipboard.writeText(text);
      ok = true;
    } catch {
      const box = document.createElement('textarea');
      box.value = text;
      box.style.position = 'fixed';
      document.body.append(box);
      box.select();
      try { ok = document.execCommand('copy'); }
      finally { box.remove(); button.focus({preventScroll:true}); }
    }
    function current() { return buttons.get(button) === stamp && target === button.dataset.copy; }
    if (current()) button.textContent = ok ? 'Copied' : 'Select and copy';
    setTimeout(() => {
      if (current()) button.textContent = original;
      if (buttons.get(button) === stamp) buttons.delete(button);
    }, 1300);
  }
  get('copy').onclick = () => copy(get('copy'), copyText());
  for (const button of document.querySelectorAll('[data-copy]')) {
    button.onclick = () => copy(button, get(button.dataset.copy).textContent);
  }
  function problem(message, retry) {
    get('message').hidden = false;
    get('notice').textContent = message;
    get('retry').onclick = () => { get('message').hidden = true; retry(); };
  }
  function offer(button, file, name, type) {
    button.disabled = false;
    button.onclick = async () => {
      button.disabled = true;
      try { download(new Blob([await assets.bytes(file)], {type}), name); }
      catch { problem('Download failed.', () => button.click()); }
      finally { button.disabled = false; }
    };
  }
  async function load() {
    try {
      const styles = Object.entries(data.bank);
      await Promise.all(styles.map(([style, file]) => assets.load(file, prefix + style)));
      for (const [style, path] of styles) {
        const id = style.toLowerCase();
        document.documentElement.style.setProperty('--' + id, prefix + style);
        offer(get(id), path, stem + '-' + style + '.ttf', 'font/ttf');
      }
      offer(get('download'), data.package, stem + '.zip', 'application/zip');
      onReady();
      document.body.classList.add('loaded');
    } catch {
      problem('Could not load ' + data.catalog.family + '.', load);
    }
  }
  const proofs = get('proofs');
  if (proofs && data.site) {
    for (const [tag, spec] of Object.entries(data.catalog.comparisons)) {
      const link = document.createElement('a');
      link.textContent = spec.label;
      link.href = 'proofs/' + tag + '.html';
      proofs.append(link);
    }
    proofs.hidden = false;
  }
  if (!data.site) {
    for (const link of document.querySelectorAll('[data-route]')) {
      link.href = 'https://type.rmbk.me/' + link.dataset.route;
    }
  }
  load();
}
