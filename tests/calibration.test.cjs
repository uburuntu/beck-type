const test = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const vm = require("node:vm");
const {CalibrationSession} = require("../toolkit/calibration.js");

function make(n = 4, random = () => 0.31) {
  const keys = Array.from({length: n}, (_, i) => "form" + i);
  const initial = Object.fromEntries(keys.map((k, i) => [k, i % 2 === 0]));
  return new CalibrationSession({keys, initial, random});
}

test("classic scripts can refer to the class without a module loader", () => {
  const context = vm.createContext({});
  vm.runInContext(readFileSync(require.resolve("../toolkit/calibration.js"), "utf8"), context);
  assert.equal(vm.runInContext("typeof CalibrationSession", context), "function");
});

test("each pair differs at just its own key and carries forward earlier choices", () => {
  const s = make();
  const expected = s.choices();
  const answers = ["a", "b", "same", "same"];
  const results = [];
  for (const [i, answer] of answers.entries()) {
    const {index, total, key, a, b, answer: previous} = s.round();
    assert.equal(index, i);
    assert.equal(total, answers.length);
    assert.equal(key, "form" + i);
    assert.equal(previous, null);
    assert.equal(typeof a[key], "boolean");
    assert.deepEqual(a, {...expected, [key]: a[key]});
    assert.deepEqual(b, {...expected, [key]: !a[key]});
    if (answer !== "same") expected[key] = answer === "a" ? a[key] : b[key];
    s.answer(answer);
    results.push({key, answer, value: expected[key]});
    assert.deepEqual(s.choices(), expected);
    assert.deepEqual(s.results(), results);
  }
  assert.equal(s.round(), null);
});

test("even and odd runs balance sides, including the single-key case", () => {
  const order = (n, draw) => {
    const s = make(n, () => draw);
    const sides = [];
    for (let i = 0; i < n; i++) {
      const {a, key} = s.round();
      sides.push(a[key]);
      s.answer("same");
    }
    assert.ok(Math.abs(2 * sides.filter(Boolean).length - n) <= 1);
    return sides;
  };
  for (let n = 1; n <= 12; n++) assert.notDeepEqual(order(n, 0), order(n, 0.99999));
});

test("rewinding preserves placement and answers, replay progresses only one step", () => {
  let draws = 0;
  const s = make(3, () => (++draws % 7) / 7);
  const calls = draws;
  const rounds = [];
  for (const answer of ["b", "a", "same"]) {
    rounds.push({...s.round(), answer});
    s.answer(answer);
  }
  for (let i = 2; i >= 0; i--) {
    assert.equal(s.back(), true);
    assert.deepEqual(s.round(), rounds[i]);
    assert.equal(s.results().length, i);
  }
  for (const round of rounds) {
    assert.deepEqual(s.round(), round);
    s.answer(round.answer);
  }
  assert.equal(draws, calls);
  assert.equal(s.round(), null);
});

test("changing an answer clears every later answer even if the value is identical", () => {
  const s = make(3);
  const initial = s.choices();
  const first = s.round();
  for (const answer of ["same", "b", "a"]) s.answer(answer);
  while (s.back()) {}
  assert.deepEqual(s.choices(), initial);
  s.answer(first.a[first.key] === initial[first.key] ? "a" : "b");
  assert.deepEqual(s.choices(), initial);
  assert.equal(s.round().answer, null);
  s.answer("same");
  assert.equal(s.round().answer, null);
});

test("caller-owned inputs and snapshots cannot mutate session state", () => {
  const keys = ["__proto__", "constructor"];
  const initial = Object.fromEntries(keys.map(key => [key, false]));
  const s = new CalibrationSession({keys, initial});
  initial.constructor = true;
  keys.reverse();
  const snapshot = s.round();
  snapshot.a.constructor = true;
  snapshot.b.__proto__ = snapshot.a.__proto__;
  assert.equal(s.round().a.constructor, false);
  assert.notEqual(s.round().a.__proto__, s.round().b.__proto__);
  s.answer("same");
  s.results()[0].value = true;
  s.choices().__proto__ = true;
  assert.deepEqual(s.results(), [{key: "__proto__", answer: "same", value: false}]);
  assert.equal(s.choices().__proto__, false);
});

test("invalid constructor inputs and random draws are rejected", () => {
  const valid = {keys: ["k"], initial: {k: true}};
  for (const keys of [null, [], "k", ["k", "k"], [""], [4], Array(1)]) {
    assert.throws(() => new CalibrationSession({...valid, keys}), TypeError);
  }
  for (const initial of [null, {}, {k: 1}, {k: true, x: false}, {x: true}, Object.create({k: true})]) {
    assert.throws(() => new CalibrationSession({...valid, initial}), TypeError);
  }
  assert.throws(() => make(2, 10), TypeError);
  for (const n of [-1, 1, Infinity, NaN, "0"]) assert.throws(() => make(2, () => n), RangeError);
});

test("invalid actions leave state intact at both boundaries", () => {
  const s = make(1);
  assert.equal(s.back(), false);
  const first = s.round();
  for (const value of [null, true, undefined, "A", "skip"]) {
    assert.throws(() => s.answer(value), TypeError);
    assert.deepEqual(s.round(), first);
  }
  s.answer("a");
  assert.throws(() => s.answer("b"), RangeError);
  assert.deepEqual(s.choices(), first.a);
  assert.equal(s.round(), null);
});
