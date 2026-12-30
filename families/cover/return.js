// Local, opt-in follow-up for the Tide log challenge. Neither output takes a project.
const FieldReturn = (() => {
  const choices = Object.freeze({
    reuse: Object.freeze({
      yes: 'Yes, we used it for another task',
      no: 'No, neither of us used it again',
      unknown: 'I’m not sure',
      blocked: 'We couldn’t try it',
    }),
    reason: Object.freeze({
      fit: 'It suited the work',
      clarity: 'Easier to tell apart',
      original: 'Preferred our usual font',
      opportunity: 'No other task came up',
      setup: 'Setup or usage problems',
      other: 'Another reason',
    }),
    handoff: Object.freeze({
      none: 'No handoff',
      shared: 'Shared, result unknown',
      opened: 'Font worked on reopen',
      revised: 'Saved a second version',
      blocked: 'Couldn’t use the font',
    }),
  });

  function report({reuse, reason, handoff}) {
    const lines = ['Beck Type 15-minute challenge · Tide log v1', ''];
    function add(field, label, key) {
      if (typeof key !== 'string' || !Object.hasOwn(choices[field], key)) {
        throw new TypeError('Invalid ' + field + ' choice');
      }
      lines.push('- ' + label + ' — ' + choices[field][key]);
    }
    add('reuse', 'Day 7 reuse', reuse);
    if (reason != null && reason !== '') add('reason', 'Reason', reason);
    if (handoff != null && handoff !== '') add('handoff', 'Handoff', handoff);
    const body = lines.join('\n');
    const issue = new URL('https://github.com/uburuntu/beck-type/issues/new');
    issue.searchParams.set('title', 'Tide log v1 · Day 7 feedback');
    issue.searchParams.set('body', body);
    return {body, url: issue.href};
  }

  function followUp(url) {
    // Preserve a site prefix but never copy credentials, queries, fragments or local paths.
    const fallback = 'https://type.rmbk.me/challenge/#follow-up';
    let target;
    try { target = new URL(url); } catch { return fallback; }
    if (!['https:', 'http:'].includes(target.protocol) ||
        !/^[a-z0-9._:\[\]-]+$/i.test(target.host) ||
        !/^(?:\/[\w.~-]+)*\/challenge\/$/.test(target.pathname)) return fallback;
    return target.origin + target.pathname + '#follow-up';
  }

  function calendar(start, url) {
    const link = followUp(url);
    const question = 'Did either of you use the font again for another task?';
    const date = new Date(Date.prototype.getTime.call(start));
    function compact(d) {
      const year = d.getUTCFullYear();
      if (year < 1 || year > 9999) throw new RangeError('Expected a four-digit year');
      return d.toISOString().replace(/[-:]/g, '').slice(0, 15);
    }
    // Do calendar arithmetic on the local date alone, even across DST changes.
    function day(offset) {
      const d = new Date(0);
      d.setUTCFullYear(date.getFullYear(), date.getMonth(), date.getDate() + offset);
      return compact(d).slice(0, 8);
    }
    // A UID belongs only to this calendar event and never enters the link or report.
    const random = globalThis.crypto || require('node:crypto').webcrypto;
    const uid = random.getRandomValues(new Uint32Array(4)).join('-');
    const lines = [
      'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Beck Type//Tide log v1//EN',
      'BEGIN:VEVENT', 'UID:' + uid + '@type.rmbk.me', 'DTSTAMP:' + compact(date) + 'Z',
      'DTSTART;VALUE=DATE:' + day(7), 'DTEND;VALUE=DATE:' + day(8),
      'TRANSP:TRANSPARENT', 'SUMMARY:Beck Type follow-up',
      'DESCRIPTION:' + question + '\\n' + link, 'URL:' + link,
      'BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:PT9H', 'DESCRIPTION:' + question,
      'END:VALARM', 'END:VEVENT', 'END:VCALENDAR',
    ];
    // All content is ASCII. A continuation space counts toward the 75-octet limit.
    return lines.map(line => line.match(/.{1,74}/g).join('\r\n ')).join('\r\n') + '\r\n';
  }

  return {choices, calendar, report};
})();

if (typeof module !== 'undefined' && module.exports) module.exports = FieldReturn;
