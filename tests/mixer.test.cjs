const test = require('node:test');
const assert = require('node:assert/strict');
const {createMixer} = require('../toolkit/mixer.js');

function demo() {
  const catalog = {series:'X', base:'specimen', styles:['Regular'], features:{first:{}, second:{}}};
  const bank = {Regular:{'01':'second.ttf', '11':'both.ttf'}};
  return createMixer({catalog, bank, assets:{load:(source, alias) => [source, alias]},
                      family:'Sample', alias:'trial'});
}
const saved = {version:2, base:'specimen', style:'Regular', features:['second', 'first']};

test('canonical order and lookup are independent of input order', () => {
  const mix = demo().resolve(saved);
  assert.deepEqual(mix.profile.features, ['first', 'second']);
  assert.deepEqual(saved.features, ['second', 'first']);
  assert.equal(mix.name, 'Sample X11');
  assert.deepEqual(mix.load(), ['both.ttf', 'trialRegular11']);
  assert.deepEqual(demo().resolve({...saved,features:['second']}).load(), ['second.ttf','trialRegular01']);
});

test('reject foreign, incomplete or text-bearing profiles and missing files', () => {
  const mixer = demo();
  for (const patch of [{version:1},{base:'other'},{style:'Bold'},{text:'private'},
                       {features:['first','first']},{features:['other']},{features:'first'}]) {
    assert.throws(() => mixer.resolve({...saved,...patch}), TypeError);
  }
  assert.throws(() => mixer.resolve({...saved, features:['first']}), /Missing profile 10/);
});
