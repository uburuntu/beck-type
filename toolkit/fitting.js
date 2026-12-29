/**
 * Browser adapter for a single calibration surface.
 * resolve(base, choices) returns a fully loaded {face, name, font, profile}.
 * font() and profile() save the same combination that was measured.
 */
function createFitting({container, catalog, resolve, show, edit, study = () => catalog}) {
  const find = id => container.querySelector('#' + id);
  let features, fitting, keys;
  const exam = find('exam');
  const basePicker = find('fitting-base');
  const intro = exam.querySelector('.exam-intro p');
  const introText = intro.textContent;
  const progress = find('exam-progress');
  const status = find('exam-status');
  const alternatives = ['a', 'b'];
  const answers = [...alternatives, 'same'];
  const modes = ['both', ...alternatives];
  const charts = alternatives.map(side => find('chart-' + side));
  const context = document.createElement('canvas').getContext('2d');
  let session, base, initial, current, pairFiles, generation = 0;
  let active = false;
  for (const [key, entry] of Object.entries(catalog.bases)) {
    basePicker.add(new Option(entry.label, key));
  }
  for (const side of alternatives) {
    find('chart-' + side).dataset.label = side.toUpperCase();
  }

  // Match line breaks using the wider of the two settings at this size.
  // The same breaks are used even when only one chart is displayed.
  function trialLines() {
    const row = fitting.rounds.find(row => row.key === current.key);
    return fitting.adaptive ? row.visits[current.visit] : row.lines;
  }
  function wrapSentence() {
    if (!active || !current || exam.hidden || exam.dataset.ready !== 'true') return;
    const column = charts.find(c => c.offsetWidth);
    if (!column) return;
    const text = trialLines().at(-1);
    // Set a single size from the wider drawing, including word spacing.
    // Keep both options the same size even in single-side view.
    if (fitting.adaptive) {
      for (let i = 0; i < 3; i++) {
        const rows = charts.map(c => c.children[i]);
        for (const row of rows) row.style.fontSize = '';
        const style = getComputedStyle(column.children[i]);
        const size = parseFloat(style.fontSize);
        const width = Math.max(...charts.map(c => {
          context.font = style.fontSize + ' ' + c.style.fontFamily;
          const line = c.children[i].textContent;
          return context.measureText(line).width + (parseFloat(style.wordSpacing) || 0) * (line.split(' ').length - 1);
        }));
        const fit = column.clientWidth * (i === 2 ? .76 : .9) / width;
        if (fit < 1) for (const row of rows) row.style.fontSize = size * fit + 'px';
      }
    }
    const available = column.clientWidth * .92 - 6;
    const size = getComputedStyle(column.lastElementChild).fontSize;
    function fits(line) {
      return charts.every(c => {
        context.font = size + ' ' + c.style.fontFamily;
        return context.measureText(line).width <= available;
      });
    }
    const lines = [];
    for (const word of text.split(/\s+/)) {
      const combined = lines.length ? lines.at(-1) + ' ' + word : word;
      if (lines.length && fits(combined)) lines[lines.length - 1] = combined;
      else lines.push(word);
    }
    for (const chart of charts) chart.lastElementChild.textContent = lines.join('\n');
  }
  new ResizeObserver(wrapSentence).observe(exam.querySelector('.charts'));

  function view(mode) {
    exam.dataset.mode = mode;
    for (const item of modes) {
      find('view-' + item).setAttribute('aria-pressed', String(item === mode));
    }
    wrapSentence();
  }

  function ready(value) {
    exam.dataset.ready = String(value);
    for (const answer of answers) find('vote-' + answer).disabled = !value;
    exam.querySelector('.charts').setAttribute('aria-busy', String(!value));
  }

  function redraw() {
    const request = ++generation;
    current = session.round();
    ready(false);
    show('exam');
    basePicker.value = base;
    basePicker.disabled = !current || current.index > 0;
    find('exam-back').disabled = current?.index === 0;
    status.textContent = 'Loading the two charts…';
    view('both');
    if (!current) return;
    exam.dataset.step = String(current.index + 1);
    const phase = current.visit ? 'recheck' : 'first pass';
    progress.textContent = 'Pair ' + (current.index + 1) +
      (fitting.adaptive ? ' · ' + phase : ' of ' + current.total);
    find('exam-ticks').replaceChildren(...Array.from({length:current.total}, (_, i) => {
      const tick = document.createElement('i');
      tick.className = i < current.index ? 'done' : i === current.index ? 'current' : '';
      return tick;
    }));
    find('exam-tip').textContent = current.answer
      ? 'Previous answer — ' + (current.answer === 'same' ? 'No preference' : current.answer.toUpperCase())
      : !fitting.adaptive ? 'No preference keeps your starting shape.'
      : current.visit ? 'A fresh example. Choose again.' : 'Unsure? We’ll revisit it.';
    Promise.all(alternatives.map(side => resolve(base, current[side]))).then(variants => {
      if (request !== generation) return;
      pairFiles = {a: variants[0], b: variants[1]};
      charts.forEach((chart, i) => {
        chart.style.fontFamily = variants[i].face;
        chart.replaceChildren(...trialLines().map(line => {
          const node = document.createElement('p');
          node.className = 'exam-line';
          node.textContent = line;
          return node;
        }));
      });
      status.replaceChildren();
      ready(true);
      wrapSentence();
    }).catch(() => {
      if (request !== generation) return;
      ready(false);
      exam.querySelector('.charts').setAttribute('aria-busy', 'false');
      const retry = document.createElement('button');
      retry.textContent = 'Retry this pair';
      retry.onclick = redraw;
      status.replaceChildren('Both fonts must load for a fair comparison.', retry);
    });
  }

  function present(result) {
    const rows = session.results();
    const receipt = find('result');
    receipt.style.setProperty('--fitted', result.face);
    const actions = receipt.querySelector('.actions');
    if (fitting.adaptive) receipt.querySelector('.reading-proof').append(actions);
    else find('result-ties').after(actions);
    find('result-family').textContent = result.name + ' · ' + catalog.bases[base].label;
    find('result-letters').textContent = fitting.letters ?? rows.map(r => features[r.key].glyph).join(' ');
    find('result-sample').textContent = fitting.sample;
    find('result-answers').replaceChildren(...rows.map(({key, answer, value, status}) => {
      const item = document.createElement('li');
      const feature = features[key];
      const glyph = document.createElement('span');
      glyph.className = 'answer-glyph';
      glyph.textContent = feature.glyph;
      const title = document.createElement('span');
      title.textContent = feature.title;
      const detail = document.createElement('span');
      detail.className = 'answer-detail';
      detail.textContent = feature.options[Number(value)] + (answer === 'same' ? ' (kept)' : '');
      if (fitting.adaptive) {
        const note = document.createElement('small');
        note.className = 'evidence';
        note.dataset.status = status;
        note.textContent = {mixed:'Split vote', kept:'No preference', chosen:'One vote', confirmed:'Agreed twice'}[status];
        title.append(note);
      }
      item.append(glyph, title, detail);
      return item;
    }));
    const ties = find('result-ties');
    ties.hidden = !rows.some(r => r.answer === 'same');
    ties.textContent = fitting.adaptive
      ? 'Without a deciding vote, we kept the setting you started with.'
      : '“Kept” means you had no preference, so your starting shape stayed in place.';
    find('result-font').onclick = result.font;
    find('result-profile').onclick = result.profile;
    show('result');
    find('result-heading').focus({preventScroll: true});
    window.scrollTo(0, 0);
  }

  function vote(answer) {
    if (!active || !current || exam.dataset.ready !== 'true') return;
    session.answer(answer);
    // On a recheck, an abstention can preserve a previous explicit vote.
    // Take the file matching the resolved setting from the pair on screen.
    const side = current.a[current.key] === session.choices()[current.key] ? 'a' : 'b';
    const selected = pairFiles[side];
    pairFiles = null;
    current = session.round();
    if (current) {
      redraw();
      find('exam-heading').focus({preventScroll: true});
      if (exam.getBoundingClientRect().top < -10) exam.scrollIntoView({block:'start'});
    } else {
      present(selected);
    }
  }

  function start(selectedBase, defaults) {
    active = true;
    base = selectedBase;
    const selected = study(base);
    ({features, fitting} = selected);
    keys = fitting.rounds.map(trial => trial.key);
    initial = Object.fromEntries(keys.map(k => [k, defaults[k] ?? selected.defaults?.[k]]));
    for (const panel of [exam, find('result')]) {
      panel.dataset.rounds = String(keys.length);
      panel.dataset.base = base;
      panel.dataset.adaptive = String(!!fitting.adaptive);
    }
    intro.textContent = fitting.adaptive
      ? 'Pick the clearer chart. We’ll check uncertain choices on fresh text.'
      : introText;
    find('result').querySelector('h2').textContent = fitting.adaptive ? 'Your choices' : 'Your letterforms';
    const Session = fitting.adaptive ? AdaptiveSession : CalibrationSession;
    session = new Session({keys, initial});
    redraw();
    window.scrollTo(0, 0);
  }
  function stepBack() {
    if (session.back()) {
      redraw();
      find('exam-heading').focus({preventScroll:true});
      window.scrollTo(0, 0);
    }
  }
  function toEditor() {
    generation++;
    active = false;
    edit(base, session.choices());
  }
  for (const mode of modes) find('view-' + mode).onclick = () => view(mode);
  for (const answer of answers) find('vote-' + answer).onclick = () => vote(answer);
  find('exam-back').onclick = stepBack;
  find('result-review').onclick = stepBack;
  find('exam-restart').onclick = find('result-again').onclick = () => start(base, initial);
  find('result-edit').onclick = toEditor;
  basePicker.onchange = () => {
    const separate = fitting.adaptive || study(basePicker.value).fitting.adaptive;
    start(basePicker.value, separate ? {} : initial);
  };
  const slider = find('result-size');
  if (innerWidth < 640) slider.value = 21;
  slider.oninput = () => {
    find('result-sample').style.fontSize = slider.value + 'px';
    find('result-px').textContent = slider.value + ' px';
  };
  slider.oninput();
  return {start, toEditor};
}
