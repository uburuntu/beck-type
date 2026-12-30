const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {webcrypto} = require('node:crypto');
const vm = require('node:vm');
const {calendar, report, choices} = require('../families/cover/return.js');

const followUp = 'https://type.rmbk.me/challenge/#follow-up';

test('the challenge can use the classic script offline without a project or DOM', () => {
  const context = vm.createContext({URL, crypto: webcrypto});
  vm.runInContext(readFileSync(require.resolve('../families/cover/return.js'), 'utf8'), context);
  const api = vm.runInContext('FieldReturn', context);
  assert.ok(api.calendar(new Date(), 'file:///private/challenge/#follow-up').includes('URL:' + followUp));
  assert.equal(api.report({reuse:'no'}).body, report({reuse:'no'}).body);
});

test('day seven and its exclusive end use local dates across DST, leap day and new year', t => {
  const tz = process.env.TZ;
  t.after(() => {
    if (tz === undefined) delete process.env.TZ;
    else process.env.TZ = tz;
  });
  process.env.TZ = 'America/New_York';
  for (const [date, stamp, start, end] of [
    [new Date(2026, 2, 1, 23, 45), '20260302T044500Z', '20260308', '20260309'],
    [new Date(2026, 9, 26, 0, 15), '20261026T041500Z', '20261102', '20261103'],
    [new Date(2024, 1, 22, 12), '20240222T170000Z', '20240229', '20240301'],
    [new Date(2025, 11, 24, 12), '20251224T170000Z', '20251231', '20260101'],
  ]) {
    const original = date.getTime();
    const lines = calendar(date, followUp).split('\r\n');
    assert.ok(lines.includes('DTSTAMP:' + stamp));
    assert.ok(lines.includes('DTSTART;VALUE=DATE:' + start));
    assert.ok(lines.includes('DTEND;VALUE=DATE:' + end));
    assert.equal(date.getTime(), original);
  }
  assert.throws(() => calendar(new Date(NaN), followUp), RangeError);
  assert.throws(() => calendar(new Date(9999, 11, 25), followUp), RangeError);
  assert.throws(() => calendar({toISOString:() => '\r\nURL:private'}, followUp), TypeError);
});

test('one folded iCalendar event asks about voluntary reuse with one same-day alarm', () => {
  const url = 'http://localhost:8000/' + 'project-site/'.repeat(10) + 'challenge/#follow-up';
  const ics = calendar(new Date(), url);
  assert.ok(ics.endsWith('END:VCALENDAR\r\n'));
  for (const line of ics.split('\r\n')) {
    assert.doesNotMatch(line, /[\r\n]/);
    assert.ok(Buffer.byteLength(line) <= 75);
  }
  const unfolded = ics.replaceAll('\r\n ', '');
  assert.deepEqual(unfolded.match(/^(?:BEGIN|END):.+/gm), [
    'BEGIN:VCALENDAR', 'BEGIN:VEVENT', 'BEGIN:VALARM', 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR',
  ]);
  assert.match(unfolded, /^VERSION:2\.0$/m);
  assert.match(unfolded, /^PRODID:.+$/m);
  assert.match(unfolded, /^UID:.+$/m);
  assert.match(unfolded, /^ACTION:DISPLAY\r\nTRIGGER:PT9H\r\nDESCRIPTION:Did either of you .*another task\?$/m);
  assert.doesNotMatch(unfolded, /RRULE|REPEAT|ATTENDEE|ORGANIZER|MAILTO/i);
  assert.ok(unfolded.includes('\r\nURL:' + url + '\r\n'));
  assert.ok(unfolded.includes('\\n' + url + '\r\n'));
});

test('the calendar link preserves only the public challenge route', () => {
  const prefix = 'https://pages.example.org/beck-type/challenge/';
  const ics = calendar(new Date(), 'https://user:private@pages.example.org/beck-type/challenge/?private#private');
  assert.ok(ics.includes('URL:' + prefix + '#follow-up'));
  assert.doesNotMatch(ics, /user|private/);
  for (const target of [
    'file:///private/challenge/#follow-up', 'javascript:private', 'private',
    'https://private.example/path/%0d%0aATTENDEE:private/challenge/',
    'https://private.example/challenge/\r\nATTENDEE:private',
  ]) {
    const result = calendar(new Date(), target);
    assert.ok(result.includes('URL:' + followUp));
    assert.doesNotMatch(result, /private|ATTENDEE/i);
  }
});

test('the public issue draft matches the plain text report and contains only selected categories', () => {
  assert.deepEqual(Object.keys(choices.reuse).sort(), ['blocked', 'no', 'unknown', 'yes']);
  for (const reuse of Object.keys(choices.reuse)) {
    const {body, url} = report({reuse, reason:'fit', handoff:'opened', project:'private', text:'private'});
    assert.match(body, /Beck Type 15-minute challenge .* Tide log v1/);
    assert.ok(body.includes(choices.reuse[reuse]));
    assert.ok(body.includes(choices.reason.fit));
    assert.ok(body.includes(choices.handoff.opened));
    const issue = new URL(url);
    assert.equal(issue.origin + issue.pathname, 'https://github.com/uburuntu/beck-type/issues/new');
    assert.deepEqual([...issue.searchParams.keys()], ['title', 'body']);
    assert.match(issue.searchParams.get('title'), /Tide log v1/);
    assert.equal(issue.searchParams.get('body'), body);
    assert.doesNotMatch(url, /private/);
  }
  const minimal = report({reuse:'unknown'});
  assert.deepEqual(report({reuse:'unknown', reason:'', handoff:null}), minimal);
  assert.doesNotMatch(minimal.body, /Reason|Handoff/);
});

test('no missing answer, inherited keys, coercion or free text can enter a report', () => {
  assert.throws(() => report({}), TypeError);
  for (const field of Object.keys(choices)) {
    for (const value of ['constructor', 'toString', '__proto__', 'private', 0, [Object.keys(choices[field])[0]]]) {
      assert.throws(() => report({reuse:'no', [field]:value}), TypeError);
    }
  }
});
