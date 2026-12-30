const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const {encode, decode} = require('../toolkit/workbench/links.js');

const example = path => JSON.parse(readFileSync(join(__dirname, '../examples/field-notes', path), 'utf8'));
const pike = example('survey-pike/SurveyPike.beck');
const ledger = example('saltmarsh-ledger/SaltmarshLedger.beck');
// Survey Pike uses the original slashed zero. Saltmarsh Ledger moves four points of it.
const zero = {ends:[19, 32, 45], points:pike.edits['0'].points};
const triangle = {ends:[2], points:[[0,0,true], [300,700,false], [600,0,true]]};
const source = {sha256:pike.source, cell:600, glyphs:{'0':[null, zero], 'ß':[triangle], '!':[triangle]}};
const blank = {version:1, source:source.sha256, name:'Field 2', edits:{}};

// Make checksummed test inputs independently of the project validator.
function link(data) {
  const body = Buffer.from(JSON.stringify(data), 'latin1').toString('base64url');
  let crc = 0xffffffff;
  for (const byte of Buffer.from(body)) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = crc & 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
  }
  return body + ((crc ^ 0xffffffff) >>> 0).toString(16).padStart(8, '0');
}

test('the classic browser scripts and Node exchange links without a module loader', () => {
  const context = vm.createContext({atob, btoa});
  for (const script of ['../toolkit/outlines.js', '../toolkit/workbench/links.js']) {
    vm.runInContext(readFileSync(require.resolve(script), 'utf8'), context);
  }
  const browser = vm.runInContext('DesignLinks', context);
  assert.equal(browser.encode(source, ledger), encode(source, ledger));
  assert.equal(JSON.stringify(browser.decode(source, encode(source, ledger))), JSON.stringify(ledger));
});

test('encode only the moved points of the chosen drawing and replay the original project', () => {
  const token = encode(source, ledger);
  assert.match(token, /^[A-Za-z0-9_-]+$/);
  assert.equal(token, link([1, ledger.source, ledger.name, [
    ['0', 1, 29,147,237, 30,436,553, 42,453,461, 43,164,145],
  ]]));
  assert.deepEqual(decode(source, token), ledger);
  assert.deepEqual(decode(source, encode(source, blank)), blank);
});

test('keep punctuation, ß, edit order, unmoved alternates and independent copies of points', () => {
  const edit = {variant:0, points:[[0,-250], [300,900], [600,0]]};
  const project = {...blank, edits:{'ß':edit, '!':edit, '0':pike.edits['0']}};
  const token = encode(source, project);
  const result = decode(source, token);
  assert.equal(JSON.stringify(result), JSON.stringify(project));
  assert.equal(encode(source, result), token);
  result.edits['0'].points[0][0]++;
  assert.deepEqual(decode(source, token), project);
  assert.equal(zero.points[0][0], 300);
});

test('reject extra fields, foreign pins and unsupported projects', () => {
  for (const patch of [{version:2}, {source:'other'}, {name:'Plex'}, {draft:'sample'}, {history:[]},
      {edits:{'0':{...pike.edits['0'], text:'sample'}}}]) {
    assert.throws(() => encode(source, {...blank, ...patch}), TypeError);
  }
  assert.throws(() => decode({...source, sha256:'other'}, encode(source, ledger)), /source font/);
  assert.throws(() => decode(source, link([2, source.sha256, blank.name, []])), /version/);
});

test('reject truncated, damaged and noncanonical tokens, including changes to a valid name', () => {
  const token = encode(source, blank);
  const changed = encode(source, {...blank, name:'Field 3'});
  for (const bad of [null, [], '', token.slice(0, -1), token + '=', token + '\n',
      changed.slice(0, -8) + token.slice(-8), 'A'.repeat(1801)]) {
    assert.throws(() => decode(source, bad), /design link/);
  }
  for (const rows of [null, [null], [['__proto__', 0]], [['!', 1]], [['!', 0, 3, 0, 0]],
      [['!', 0, 0, 1]], [['!', 0, 0, 601, 0]], [['!', 0, 1, 300, 0]],
      [['!', 0], ['!', 0]], [['!', 0, 0, 0, 0]], [['!', 0, 0, 10, 0, 0, 11, 0]],
      [['!', 0, 2, 590, 0, 0, 10, 0]]]) {
    assert.throws(() => decode(source, link([1, source.sha256, blank.name, rows])), TypeError);
  }
});

test('oversize designs require a ZIP instead of silently dropping edits', () => {
  const glyphs = {}, edits = {};
  for (const char of 'abcd') {
    glyphs[char] = [zero];
    edits[char] = {variant:0, points:zero.points.map(([x, y]) => [x + 1, y])};
  }
  assert.throws(() => encode({...source, glyphs}, {...blank, edits}), {name:'RangeError', message:/ZIP/});
});
