const test = require('node:test');
const assert = require('node:assert/strict');
const {compileOutlines, validateOutlineProject} = require('../toolkit/outlines.js');

const source = {sha256: 'pin', cell: 600, glyphs: {
  A: [{ends: [2, 5], points: [[0,0,true], [300,700,true], [600,0,true],
                             [200,150,true], [300,410,true], [400,150,true]]}],
}};
const points = source.glyphs.A[0].points.map(([x,y]) => [x,y]);
const edit = {variant: 0, points};
const project = {version: 1, source: source.sha256, name: 'Beck Grove', edits: {A: edit}};

test('support a renamed original and inclusive point and name limits', () => {
  validateOutlineProject(source, {...project, edits: {}, name: 'A'});
  const moved = [[0,-250], [300,900], ...points.slice(2)];
  validateOutlineProject(source, {...project, name: 'A'.repeat(32), edits: {A: {...edit, points: moved}}});
});

test('reject foreign projects, font data and unexpected keys before reading a template', () => {
  for (const invalid of [null, [], {}, {...project, version: 2}, {...project, source: 'other'},
      {...project, edits: []}, {...project, edits: null}, {...project, font: 'data:'},
      {...project, text: 'draft'}, {...project, edits: JSON.parse('{"__proto__":{}}')},
      {...project, edits: {constructor: edit}}, {...project, edits: {B: edit}}]) {
    assert.throws(() => compileOutlines(source, invalid), TypeError);
  }
});

test('reject reserved names, unsafe filenames and aliases for the upstream name', () => {
  for (const name of ['', '1Font', 'A  B', ' Leading', 'Trailing ', 'A\n', 'A/B', 'A_B', 'À',
                      'A'.repeat(33), 'PLeX', 'IBM Plex Mono', 'IBMPlexMono', 'P lex', null, 1]) {
    assert.throws(() => validateOutlineProject(source, {...project, name}), TypeError);
  }
});

test('require complete coordinate pairs for one known variant and preserve every contour', () => {
  const invalid = [null, {}, {variant: 0}, {...edit, offset: 2}, {...edit, ends: [5]},
    ...[true, '0', 1, 0.1, -1].map(variant => ({...edit, variant})),
    ...[null, [], points.slice(1), [...points, [1,2]], [...points.slice(0,3), [1,1], [2,2], [3,3]],
        Array(6).fill([1,1])].map(points => ({...edit, points})),
    ...[[0], [1,2,3], null, '12', [0.1,2], [true,2], [NaN,2], ['1',2], [0,Infinity],
        [-1,1], [601,1], [1,901], [1,-251]].map(p => ({...edit, points: [p, ...points.slice(1)]}))];
  for (const A of invalid) {
    assert.throws(() => validateOutlineProject(source, {...project, edits: {A}}), TypeError);
  }
});
