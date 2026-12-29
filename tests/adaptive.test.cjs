const test = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const vm = require("node:vm");
const {AdaptiveSession} = require("../toolkit/adaptive.js");

function make(n = 10, random = () => .25) {
  const keys = Array.from({length:n}, (_, i) => "form" + i);
  return new AdaptiveSession({keys, initial:Object.fromEntries(keys.map((k, i) => [k, !!(i % 2)])), random});
}

function vote(s, value) {
  const {a, key} = s.round();
  const side = value === null ? "same" : a[key] === value ? "a" : "b";
  s.answer(side);
  return side;
}

test("the adaptive engine works as a standalone classic script", () => {
  const context = vm.createContext({});
  vm.runInContext(readFileSync(require.resolve("../toolkit/adaptive.js"), "utf8"), context);
  assert.equal(vm.runInContext("typeof AdaptiveSession", context), "function");
});

test("first pass balances sides, then checks two explicit choices in reverse", () => {
  for (const random of [() => .01, () => .99]) {
    for (let n = 1; n <= 12; n++) {
      const s = make(n, random);
      const original = s.choices();
      const expected = {...original};
      const sides = new Map();
      let index = 0;
      while (s.round()) {
        const r = s.round();
        const {a, b, key, visit} = r;
        assert.equal(r.total, n + Math.min(2, n));
        assert.equal(r.index, index);
        assert.equal(r.answer, null);
        assert.equal(visit, Number(index >= n));
        assert.deepEqual(a, {...expected, [key]: !b[key]});
        assert.deepEqual(b, {...expected, [key]: !a[key]});
        if (visit === 0) {
          assert.equal(key, "form" + index);
          sides.set(key, a[key]);
        } else {
          assert.equal(a[key], !sides.get(key));
        }
        expected[key] = !original[key];
        vote(s, expected[key]);
        assert.deepEqual(s.choices(), expected);
        index++;
      }
      assert.ok(Math.abs([...sides.values()].filter(Boolean).length * 2 - n) <= 1);
      assert.equal(index, n + Math.min(2, n));
      const rows = s.results();
      assert.deepEqual(rows.map(r => r.key), Object.keys(original));
      assert.equal(rows.filter(r => r.status === "confirmed").length, Math.min(2, n));
      for (const row of rows) assert.equal(row.trials, row.status === "chosen" ? 1 : 2);
    }
  }
});

test("ties take priority and only opposing explicit votes get deciders", () => {
  const s = make();
  const initial = s.choices();
  for (let i = 0; i < 8; i++) vote(s, null);
  vote(s, true);
  vote(s, false);
  for (let i = 0; i < 8; i++) {
    const r = s.round();
    assert.equal(r.key, "form" + i);
    assert.equal(r.visit, 1);
    assert.equal(r.total, 20);
    vote(s, i === 0 ? true : null);
  }
  const checks = [];
  for (let i = 0; i < 2; i++) {
    const r = s.round();
    assert.equal(r.visit, 1);
    assert.equal(r.total, 20 + i);
    checks.push(r.key);
    vote(s, !s.choices()[r.key]);
    assert.equal(s.choices()[r.key], initial[r.key]);
  }
  const first = s.round();
  assert.equal(first.total, 22);
  assert.equal(first.visit, 2);
  assert.equal(first.key, checks[0]);
  const side = vote(s, !initial[first.key]);
  const second = s.round();
  assert.equal(second.visit, 2);
  assert.equal(second.key, checks[1]);
  assert.equal(second.a[second.key], !first.a[first.key]);
  vote(s, null);
  assert.equal(s.round(), null);
  const byKey = Object.fromEntries(s.results().map(row => [row.key, row]));
  assert.equal(byKey.form0.status, "chosen");
  assert.equal(byKey.form0.value, true);
  assert.equal(byKey.form1.status, "kept");
  assert.deepEqual(byKey[first.key], {key:first.key, status:"mixed", trials:3, answer:side, value:!initial[first.key]});
  assert.deepEqual(byKey[second.key], {key:second.key, status:"mixed", trials:3, answer:"same", value:initial[second.key]});
});

test("abstention after a preference preserves the first explicit vote", () => {
  const s = make(1);
  const side = vote(s, true);
  vote(s, null);
  assert.equal(s.round(), null);
  assert.deepEqual(s.results(), [{key:"form0", answer:side, value:true, status:"chosen", trials:2}]);
});

test("replaying a branch preserves the plan and changing an earlier answer discards its suffix", () => {
  let draws = 0;
  const s = make(5, () => ++draws % 11 / 11);
  const initial = s.choices(), calls = draws, trail = [];
  while (s.round()) {
    const r = s.round();
    const answer = r.index === 0 || r.visit === 2 ? "same" : "a";
    trail.push({...r, answer});
    s.answer(answer);
  }
  const results = s.results();
  for (let i = trail.length - 1; i >= 0; i--) {
    assert.ok(s.back());
    assert.deepEqual(s.round(), trail[i]);
  }
  assert.equal(s.back(), false);
  assert.deepEqual(s.results(), []);
  for (const round of trail) {
    assert.deepEqual(s.round(), round);
    s.answer(round.answer);
  }
  assert.deepEqual(s.results(), results);
  assert.equal(draws, calls);
  while (s.back()) {}
  vote(s, initial.form0);
  assert.deepEqual(s.choices(), initial);
  while (s.round()) {
    const r = s.round();
    assert.equal(r.answer, null);
    assert.equal(r.total, 7);
    vote(s, initial[r.key]);
  }
  assert.equal(draws, calls);
});

test("all two-feature paths agree with independent vote counts and stop within bounds", () => {
  const s = make(2), initial = s.choices();
  const tally = {form0: [], form1: []};
  function explore(depth) {
    const r = s.round();
    assert.ok(depth <= 6);
    if (!r) {
      assert.ok(depth >= 4);
      for (const row of s.results()) {
        const votes = tally[row.key];
        const net = votes.reduce((n,v) => n + (v === null ? 0 : v ? 1 : -1), 0);
        assert.equal(row.value, net ? net > 0 : initial[row.key]);
        assert.equal(row.answer === "same", net === 0);
        assert.equal(row.trials, votes.length);
      }
      return;
    }
    assert.equal(r.visit, tally[r.key].length);
    assert.ok(r.visit <= 2 && r.total > depth && r.total <= 6);
    for (const value of [false, true, null]) {
      tally[r.key].push(value);
      vote(s, value);
      explore(depth + 1);
      tally[r.key].pop();
      assert.ok(s.back());
    }
  }
  explore(0);
});

test("bad input, inherited keys and snapshot edits cannot affect the next vote", () => {
  for (const keys of [[], ["x","x"], [" "], Array(1), [1]]) {
    assert.throws(() => new AdaptiveSession({keys, initial:{x:false}}), TypeError);
  }
  for (const initial of [null, {}, {x:1}, {x:false, y:null}, Object.create({x:true})]) {
    assert.throws(() => new AdaptiveSession({keys:["x"], initial}), TypeError);
  }
  for (const draw of [NaN, 1, -1, Infinity, "0"]) assert.throws(() => make(1, () => draw), RangeError);
  const keys = ["__proto__", "constructor"];
  const initial = Object.fromEntries(keys.map(key => [key, false]));
  const s = new AdaptiveSession({keys, initial});
  initial.constructor = true;
  keys.reverse();
  s.round().a.constructor = true;
  s.choices().__proto__ = true;
  assert.equal(s.round().a.constructor, false);
  assert.equal(s.round().key, "__proto__");
  assert.throws(() => s.answer("skip"), TypeError);
  while (s.round()) s.answer("same");
  s.results()[0].value = true;
  assert.equal(s.choices().__proto__, false);
  assert.ok(s.results().every(r => r.status === "kept" && r.trials === 2));
  assert.throws(() => s.answer("a"), RangeError);
});
