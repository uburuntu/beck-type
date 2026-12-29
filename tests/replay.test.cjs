const test = require('node:test');
const assert = require('node:assert/strict');
const {replayRound} = require('../toolkit/replay.js');

const faces = {selected:'pw-mine', original:'pw-source'};

test('a fresh draw swaps only the two face and setting pairs', () => {
  const left = replayRound(faces, 0, () => 0.49);
  const right = replayRound(faces, 0, () => 0.5);
  assert.equal(left.text, right.text);
  assert.equal(left.selected, 'a');
  assert.equal(right.selected, 'b');
  assert.deepEqual(left.a, right.b);
  assert.deepEqual(left.b, right.a);
  assert.deepEqual(left.a, {face:'pw-mine', settings:'"calt" 1'});
  assert.deepEqual(left.b, {face:'pw-source', settings:'"calt" 0'});
});

test('each reading passage exercises all the letter choices and the rn context', () => {
  const samples = new Set();
  for (let i = 0; i < 3; i++) {
    const {text} = replayRound(faces, i);
    for (const key of ['I', 'l', '0', 'a', 'rn']) assert.ok(text.includes(key), key);
    samples.add(text);
  }
  assert.equal(samples.size, 3);
});

test('each fixed-pitch passage contains four complete tokens', () => {
  const mono = {...faces, mode:'mono'};
  for (let i = 0; i < 3; i++) {
    const {text} = replayRound(mono, i);
    assert.ok(text.split('\n').every(line => line.length <= 20));
    assert.match(text, / (?:-->|<-->|---->) /);
    assert.match(text, /\[[#-]{10}\]/);
    assert.match(text, /\[[0-9]{10}\]/);
    assert.match(text, /\([+!-]\)/);
  }
});

test('caller-provided passages and settings survive retries without changing input', () => {
  const pair = Object.freeze({...faces, original:'pw-mine', selectedSettings:'"ss06" 1',
    originalSettings:'"ss06" 0', passages:Object.freeze(['A --> B', 'B <--> A'])});
  const round = replayRound(pair, 5, () => 0);
  assert.equal(round.text, 'B <--> A');
  assert.equal(round.a.settings, pair.selectedSettings);
  assert.equal(round.b.settings, pair.originalSettings);
  assert.throws(() => replayRound({...pair, passages:[]}, 0), TypeError);
});
