(() => {
  'use strict';
  const get = id => document.getElementById(id);
  const choices = FieldReturn.choices;
  const url = new URL('./#follow-up', location.href).href;
  get('calendar').onclick = () => {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([FieldReturn.calendar(new Date(), url)], {type:'text/calendar'}));
    link.download = 'Beck-Type-follow-up.ics';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    get('calendar-note').textContent = 'Open the file and add the event to your calendar.';
  };
  for (const [key, title] of Object.entries(choices.reuse)) {
    const radio = document.createElement('input');
    radio.name = 'reuse';
    radio.type = 'radio';
    radio.value = key;
    const label = document.createElement('label');
    label.append(radio, title);
    get('reuse').append(label);
  }
  for (const [id, values] of [['reason', choices.reason], ['handoff-result', choices.handoff]]) {
    for (const [key, title] of Object.entries(values)) get(id).add(new Option(title, key));
  }
  function prepare() {
    const reuse = document.querySelector('input[name=reuse]:checked')?.value;
    get('review').hidden = !reuse;
    if (!reuse) return;
    const report = FieldReturn.report({reuse, reason:get('reason').value, handoff:get('handoff-result').value});
    get('response').value = report.body;
    const text = get('response');
    text.style.height = "auto";
    text.style.height = text.scrollHeight + 2 + "px";
    get('github').href = report.url;
    get('copied').textContent = '';
  }
  get('feedback').onchange = prepare;
  window.addEventListener('pageshow', prepare);
  get('copy-reply').onclick = async () => {
    const reply = get('response');
    try {
      await navigator.clipboard.writeText(reply.value);
      get('copied').textContent = 'Copied. Share with your colleague when you’re ready.';
    } catch {
      reply.focus();
      reply.select();
      get('copied').textContent = 'Copy the selected reply using your device’s Copy command.';
    }
  };
})();
