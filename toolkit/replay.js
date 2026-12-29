// Compare two already-loaded faces. The caller owns the profile and the fonts.
// Explicit breaks keep each line the same in both samples, even for monospace tokens.
function replayRound(pair, index, random = Math.random) {
  const {selected, original, selectedSettings = '"calt" 1', originalSettings = '"calt" 0'} = pair;
  const passages = pair.passages ?? (pair.mode === 'mono' ? [
    'Dock --> Pier  (+)\nLoad  [#######---]\nTide  [1234321789]',
    'Pine <--> Elm  (!)\nTrip  [####------]\nHill  [1587420156]',
    'West ----> Bay (-)\nFuel  [##--------]\nWind  [2537589642]',
  ] : [
    'I lit the last lantern\nalong the canal at 7:00.\nA moth flew inside.',
    'I saw a heron land\non a fallen branch\nat 6:10 this morning.',
    'I found an old map\ndated 1904 in a box\nof travel journals.',
  ]);
  const text = passages[index % passages.length];
  if (!selected || !original || typeof text !== 'string' || !text.trim()) {
    throw new TypeError('Expected two loaded faces and a nonempty passage');
  }
  const profile = {face:selected, settings:selectedSettings};
  const source = {face:original, settings:originalSettings};
  return random() < 0.5
    ? {text, a:profile, b:source, selected:'a'}
    : {text, a:source, b:profile, selected:'b'};
}

function createReplay(container) {
  container.classList.add('replay');
  container.innerHTML = `
    <div class="replay-bar">
      <button type="button" class="replay-toggle" aria-expanded="false">Blind comparison</button>
      <span class="replay-note">Compare your font with the original on fresh text.</span>
    </div>
    <div class="replay-panel" hidden>
      <div class="replay-samples">
        <div role="group" aria-label="Sample A"><span aria-hidden="true">A</span><p></p></div>
        <div role="group" aria-label="Sample B"><span aria-hidden="true">B</span><p></p></div>
      </div>
      <div class="replay-votes" role="group" aria-label="Which is clearer?">
        <button type="button" data-vote="a">A is clearer</button>
        <button type="button" data-vote="b">B is clearer</button>
        <button type="button" data-vote="tie">No preference</button>
      </div>
      <div class="replay-result" hidden>
        <p class="replay-outcome" tabindex="-1"></p>
        <button type="button" class="replay-retry">Try another passage</button>
      </div>
    </div>`;
  const find = name => container.querySelector('.replay-' + name);
  const toggle = find('toggle'), panel = find('panel'), note = find('note');
  const samples = find('samples').querySelectorAll('p');
  const votes = find('votes'), result = find('result'), outcome = find('outcome');
  if (container.id) {
    panel.id = container.id + '-panel';
    toggle.setAttribute('aria-controls', panel.id);
  }
  const intro = note.textContent;
  let pair, round, index = 0;

  function close() {
    panel.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    toggle.textContent = 'Blind comparison';
    note.textContent = intro;
    round = null;
  }
  function begin() {
    round = replayRound(pair, index++);
    samples.forEach((node, i) => {
      const side = i === 0 ? round.a : round.b;
      node.style.fontFamily = side.face;
      node.style.fontFeatureSettings = side.settings;
      node.textContent = round.text;
    });
    note.textContent = 'Which is clearer?';
    toggle.setAttribute('aria-expanded', 'true');
    toggle.textContent = 'Close comparison';
    outcome.textContent = '';
    result.hidden = true;
    votes.hidden = panel.hidden = false;
  }
  toggle.onclick = () => panel.hidden ? begin() : close();
  for (const button of votes.querySelectorAll('button')) {
    button.onclick = () => {
      if (!round || votes.hidden) return;
      const vote = button.dataset.vote;
      const answer = vote === 'tie' ? 'No preference.' : 'You chose ' + vote.toUpperCase() + '.';
      const labels = round.selected === 'a' ? 'A was your font. B was the original.' : 'A was the original. B was your font.';
      note.textContent = 'Your settings are unchanged.';
      outcome.textContent = answer + ' ' + labels;
      votes.hidden = true;
      result.hidden = false;
      outcome.focus();
    };
  }
  find('retry').onclick = () => {
    begin();
    toggle.focus();
  };
  container.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !panel.hidden) {
      close();
      toggle.focus();
    }
  });
  function clear() {
    close();
    pair = null;
    toggle.disabled = true;
  }
  clear();
  return {
    clear,
    set(options) {
      clear();
      pair = options;
      toggle.disabled = Boolean(options.same);
      if (options.same) note.textContent = 'Choose a change to compare against the original.';
    },
  };
}

if (typeof module !== 'undefined' && module.exports) module.exports = {replayRound};
