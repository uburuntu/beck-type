// Hosted editor only. A project and the fixed examples are the only inputs to
// sharing. Never read the proof textarea, clipboard, storage or browser history.
function createHandoff({$, source, modal, pick, deliver, download, read, log, control}) {
  const url = new URL(location.href);
  const challenge = url.searchParams.get('challenge') === 'tide';
  const incoming = url.searchParams.get('view') === 'shared' || url.hash.startsWith('#design=');
  const sample = log + '\n' + control;
  const initialName = 'Tide Draft';
  const note = $('handoff-note');
  const nameKey = name => name.toLowerCase().replaceAll(' ', '');
  const reserved = [initialName, 'Beck Grove', ...Object.values(presets).map(p => p.project.name)].map(nameKey);
  let received, receivedName, showReceipt = false, clock, start;

  function init(blank) {
    let candidate;
    if (incoming) {
      const token = url.hash.startsWith('#design=') ? url.hash.slice(8) : '';
      // A later reload should never silently reapply an old link to a new draft.
      url.hash = '';
      url.searchParams.delete('view');
      url.searchParams.delete('font');
      window.history.replaceState(null, '', url);
      candidate = DesignLinks.decode(source, token);
      received = JSON.stringify(candidate);
      receivedName = nameKey(candidate.name);
      showReceipt = true;
    } else if (challenge) {
      candidate = {...blank, name:initialName};
    }
    if (!challenge) {
      const invite = document.createElement('a');
      invite.textContent = '15-minute challenge →';
      invite.href = '../challenge/';
      invite.target = '_blank';
      invite.rel = 'noopener noreferrer';
      document.querySelector('footer span').append(' ',invite);
    }
    if (challenge) {
      $('field-bar').hidden = false;
      $('sheet-note').hidden = false;
      $('try-fonts').hidden = true;
      $('countdown').hidden = incoming;
      $('size').value = 16;
      $('modes').querySelector('[data-mode=both]').click();
    }
    $('share-export').hidden = false;
    return candidate;
  }

  function tick() {
    const seconds = Math.max(0, 900 - Math.floor((Date.now() - start) / 1000));
    const pad = value => String(value).padStart(2, '0');
    $('countdown').textContent = pad(Math.floor(seconds / 60)) + ':' + pad(seconds % 60);
    if (!seconds) {
      clearInterval(clock);
      $('countdown').textContent = 'Time’s up';
      $('countdown').title = 'You can keep working and share whenever you’re ready.';
    }
  }

  function stop() {
    if (!clock) return;
    clearInterval(clock);
    clock = null;
    if (Date.now() - start < 900000) {
      const elapsed = Math.max(0, Math.floor((Date.now() - start) / 1000));
      $('countdown').textContent = 'Done in '+Math.floor(elapsed/60)+':'+String(elapsed%60).padStart(2,'0');
      $('countdown').setAttribute('aria-label', 'Elapsed time');
    } else tick();
  }

  function changed(project, char) {
    const edit = project.edits[char];
    if (!edit) return false;
    const original = source.glyphs[char][0].points;
    return edit.variant !== 0 || edit.points.some(([x,y], i) => x !== original[i][0] || y !== original[i][1]);
  }

  function inspect(char, target) {
    pick(char);
    const button = document.querySelector(target);
    button.focus({preventScroll:true});
    button.scrollIntoView({block:'nearest'});
  }

  function issue(project) {
    if (!challenge) return;
    if (!changed(project, '0')) {
      return ['Choose a zero or drag a point to change it.', 'Edit zero', () => inspect('0', '#variants button')];
    }
    const edited = [...control].find(c => changed(project, c));
    if (edited) {
      return ['Keep '+control+' unchanged. Reset '+edited+' to its original drawing.', 'Inspect '+edited, () => inspect(edited, '#reset')];
    }
    if (reserved.includes(nameKey(project.name)) ||
        (received && received !== JSON.stringify(project) && nameKey(project.name) === receivedName)) {
      return ['Give your font a distinct name before sharing.', 'Name your font', () => $('project-name').click()];
    }
  }

  function ready() {
    const project = read();
    if (challenge) {
      if (!incoming && !start) {
        start = Date.now();
        tick();
        clock = setInterval(tick, 1000);
      }
      const problem = issue(project);
      $('next-step').textContent = problem ? problem[0] : 'Compare the log at 16 px';
      $('next-step').onclick = problem ? problem[2] : share;
      $('share').disabled = false;
      $('next-step').disabled = false;
    }
    if (received && challenge) {
      $('share').firstChild.textContent = JSON.stringify(project) === received ? 'View kit ' : 'Share font ';
    }
    if (showReceipt) {
      showReceipt = false;
      share();
    }
  }

  function share() {
    const project = read();
    const recipient = JSON.stringify(project) === received;
    const problem = issue(project);
    const comparison = challenge ? sample : Object.keys(project.edits).join(' ') || 'Hangar 01';
    $('before').textContent = $('after').textContent = comparison;
    $('after-name').textContent = project.name;
    $('return').hidden = !challenge;
    $('handoff-ready').hidden = Boolean(problem);
    $('fix').hidden = !problem;
    $('incoming').hidden = !recipient;
    $('outgoing').hidden = recipient;
    $('revise').hidden = !recipient;
    $('copy-sample').hidden = !recipient;
    $('link').value = note.textContent = '';
    const line = $('feedback-line');
    if (problem) {
      line.textContent = problem[0];
      $('fix').textContent = problem[1];
      $('fix').onclick = () => { $('popup').close(); problem[2](); };
    } else {
      line.textContent = challenge ? 'Check the zero at 16 px. '+control+' keeps its original drawings.' :
        'Compare the drawings at 16 px.';
      if (!recipient) {
        try {
          const link = new URL('./', location.href);
          if (challenge) link.searchParams.set('challenge', 'tide');
          link.searchParams.set('view', 'shared');
          link.hash = 'design=' + DesignLinks.encode(source, project);
          $('link').value = link.href;
        } catch (error) {
          $('outgoing').hidden = true;
          line.textContent = error.message;
        }
      }
    }
    modal('handoff', problem ? 'Before you share' : recipient ? 'Try '+project.name : 'Share '+project.name);
    $('popup').scrollTop = 0;
    $('close').focus({preventScroll:true});
  }
  $('share').onclick = $('share-export').onclick = share;
  $('shared-kit').onclick = () => deliver('zip');
  $('revise').onclick = () => {
    $('popup').close();
    $('project-name').click();
  };
  $('link').onclick = () => $('link').select();
  $('copy-link').onclick = async () => {
    try {
      await navigator.clipboard.writeText($('link').value);
      note.textContent = 'Link copied. Send it to a colleague to try the font.';
      stop();
    } catch {
      $('link').focus();
      $('link').select();
      note.textContent = 'Use your device’s Copy command to copy the selected link.';
    }
  };
  $('copy-sample').onclick = async () => {
    try {
      await navigator.clipboard.writeText($('after').textContent);
      note.textContent = 'Sample copied. Paste it into your document.';
    } catch {
      const range = document.createRange();
      range.selectNodeContents($('after'));
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      note.textContent = 'Use your device’s Copy command to copy the selected sample.';
    }
  };
  $('remind').onclick = () => {
    const link = new URL('../challenge/#follow-up', location.href);
    download(FieldReturn.calendar(new Date(), link.href), 'Beck-Type-follow-up.ics', 'text/calendar');
    note.textContent = 'Open the file and add the event to your calendar.';
  };

  return {
    init, ready, challenge, sample:challenge ? sample : null,
    loading() { $('share').disabled = true; $('next-step').disabled = true; },
    exported() {
      if (challenge && !issue(read())) stop();
    },
  };
}
