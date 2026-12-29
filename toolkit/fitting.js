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
  function wrapSentence() {
    if (!active || !current || exam.hidden || exam.dataset.ready !== 'true') return;
    const column = charts.find(c => c.offsetWidth);
    if (!column) return;
    const text = fitting.rounds[current.index].lines.at(-1);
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
    progress.textContent = 'Pair ' + (current.index + 1) + ' of ' + current.total;
    find('exam-ticks').replaceChildren(...keys.map((_, i) => {
      const tick = document.createElement('i');
      tick.className = i < current.index ? 'done' : i === current.index ? 'current' : '';
      return tick;
    }));
    find('exam-tip').textContent = current.answer
      ? 'Previous answer — ' + (current.answer === 'same' ? 'No preference' : current.answer.toUpperCase())
      : 'No preference keeps your starting shape.';
    const trial = fitting.rounds[current.index];
    Promise.all(alternatives.map(side => resolve(base, current[side]))).then(variants => {
      if (request !== generation) return;
      pairFiles = {a: variants[0], b: variants[1]};
      charts.forEach((chart, i) => {
        chart.style.fontFamily = variants[i].face;
        chart.replaceChildren(...trial.lines.map(line => {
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
    find('result-family').textContent = result.name + ' · ' + catalog.bases[base].label;
    find('result-letters').textContent = rows.map(r => features[r.key].glyph).join(' ');
    find('result-sample').textContent = fitting.sample;
    find('result-answers').replaceChildren(...rows.map(({key, answer, value}) => {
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
      item.append(glyph, title, detail);
      return item;
    }));
    const ties = find('result-ties');
    ties.hidden = !rows.some(r => r.answer === 'same');
    ties.textContent = '“Kept” means you had no preference, so your starting shape stayed in place.';
    find('result-font').onclick = result.font;
    find('result-profile').onclick = result.profile;
    show('result');
    find('result-heading').focus({preventScroll: true});
    window.scrollTo(0, 0);
  }

  function vote(answer) {
    if (!active || !current || exam.dataset.ready !== 'true') return;
    const side = answer === 'same'
      ? (current.a[current.key] === initial[current.key] ? 'a' : 'b')
      : answer;
    // The download uses the exact file selected in the last comparison.
    const selected = pairFiles[side];
    session.answer(answer);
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
    exam.dataset.rounds = String(keys.length);
    find('result').dataset.rounds = String(keys.length);
    session = new CalibrationSession({keys, initial});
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
  basePicker.onchange = () => start(basePicker.value, initial);
  const slider = find('result-size');
  if (innerWidth < 640) slider.value = 21;
  slider.oninput = () => {
    find('result-sample').style.fontSize = slider.value + 'px';
    find('result-px').textContent = slider.value + ' px';
  };
  slider.oninput();
  return {start, toEditor};
}
