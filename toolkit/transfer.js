// Only trusted, pinned descriptors from the current build can be targets.
// Keep parity with SourceAdapter.migrate, including defaults on either side.
function transferPlan(source, target, choices) {
  const from = source.bindings, to = target.bindings;
  const keys = Object.keys(from);
  if (Object.keys(choices).length !== keys.length || keys.some(k => typeof choices[k] !== 'boolean')) {
    throw new TypeError('Expected one choice for each source setting');
  }
  const preserved = keys.filter(k => Object.hasOwn(to,k)).sort();
  const missing = keys.filter(k => !Object.hasOwn(to,k)).sort();
  const unsupported = missing.filter(k => choices[k] !== from[k].default);
  const dropped = missing.filter(k => choices[k] === from[k].default);
  const defaults = Object.fromEntries(Object.keys(to).filter(k => !Object.hasOwn(from,k)).map(k => [k,to[k].default]));
  const compatible = preserved.length > 0 && !unsupported.length;
  return {preserved, unsupported, dropped, defaults, compatible,
    choices:compatible ? Object.fromEntries(Object.keys(to).map(k=>[k,choices[k] ?? to[k].default])) : null};
}

function createTransfer({panel, adapters, label, features, resolve, apply, save, sample}) {
  const find = id => panel.querySelector('#transfer-' + id);
  const picker = find('target'), preview = find('preview'), submit = find('apply');
  const drawings = find('drawings');
  let source, choices, revision = 0;

  function node(tag, text) {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  }
  function describe(target, report) {
    preview.replaceChildren();
    preview.dataset.compatible = String(report.compatible);
    const before = adapters[source], after = adapters[target];
    const title = k => features(source)[k].title;
    if (!report.compatible) {
      const list = document.createElement('ul');
      preview.append(node('p',report.preserved.length
        ? 'This font can’t keep the following choices. Change them or try another font.'
        : 'These fonts have no shared choices.'), list);
      for (const k of report.unsupported) {
        const entry = node('li',title(k));
        entry.dataset.unsupported = k;
        entry.append(node('span',features(source)[k].options[Number(choices[k])]));
        list.append(entry);
      }
      return;
    }
    const rows = document.createElement('ul');
    const setting = (b, k) => b.tag + (choices[k] === b.active ? ' on' : ' off');
    for (const key of report.preserved) {
      const b = before.bindings[key], a = after.bindings[key];
      if (b.kind !== 'tag' || a.kind !== 'tag' || setting(b,key) === setting(a,key)) continue;
      const row = node('li',title(key));
      row.append(node('code',setting(b,key) + ' → ' + setting(a,key)));
      rows.append(row);
    }
    const n = report.preserved.length;
    preview.append(node('p',n + (n === 1 ? ' shared choice.' : ' shared choices.') +
      (rows.childElementCount ? ' Here’s how the font switches change.' : ' Your choices carry over.')));
    if (rows.childElementCount) preview.append(rows);
    if (report.dropped.length) preview.append(node('p','Only available in the original and already at their defaults · ' +
      report.dropped.map(title).join(', ')));
    const added = Object.keys(report.defaults);
    if (added.length) preview.append(node('p','New settings start at their defaults · ' +
      added.map(k=>features(target)[k].title).join(', ')));
    if (Object.keys(before.contextual ?? {}).length !== Object.keys(after.contextual ?? {}).length) {
      preview.append(node('p',Object.keys(after.contextual ?? {}).length
        ? 'The new font adds a contextual drawing.' : 'The new font omits a contextual drawing.'));
    }
  }

  async function refresh() {
    const request = ++revision;
    drawings.hidden = true;
    submit.disabled = true;
    if (!panel.open || !source || panel.hidden) return;
    const target = picker.value;
    const report = transferPlan(adapters[source], adapters[target], choices);
    describe(target,report);
    if (!report.compatible) return;
    try {
      const names = [source,target];
      const faces = await Promise.all([resolve(source,choices),resolve(target,report.choices)]);
      if (revision !== request) return;
      [...drawings.children].forEach((column,i)=>{
        column.querySelector('span').textContent = label(names[i]);
        const line = column.querySelector('p');
        line.textContent = sample;
        line.style.fontFamily = faces[i];
      });
      drawings.hidden = false;
      submit.disabled = false;
      submit.onclick = () => {
        if (revision !== request) return;
        panel.open = false;
        apply(target,report.choices);
        panel.querySelector('summary').focus();
      };
    } catch {
      if (revision === request) preview.append(node('p','Preview unavailable. Reopen to retry.'));
    }
  }

  picker.onchange = panel.ontoggle = refresh;
  find('save').onclick = () => save(adapters[source]);
  return function set(base, values) {
    if (source !== base) {
      find('from').textContent = label(base);
      picker.replaceChildren(...Object.keys(adapters).filter(k=>k!==base).map(k=>new Option(label(k),k)));
      if (source) picker.value = source;
      source = base;
    }
    choices = {...values};
    refresh();
  };
}

if (typeof module !== 'undefined' && module.exports) module.exports = {transferPlan};
