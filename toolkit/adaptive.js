/**
 * Blind binary trials with a bounded second pass and a decider for split votes.
 * Callers supply a new example for each (key, visit) pair. No text is stored.
 */
class AdaptiveSession {
  #initial;
  #first;
  #priority;
  #decider;
  #history = [];
  #index = 0;

  constructor({keys, initial, random = Math.random}) {
    if (!Array.isArray(keys) || !keys.length || new Set(keys).size !== keys.length ||
        Array.from(keys).some(k => typeof k !== "string" || !k.trim())) {
      throw new TypeError("Expected a nonempty list of unique feature names");
    }
    if (!initial || typeof initial !== "object" || Array.isArray(initial) ||
        Reflect.ownKeys(initial).length !== keys.length) {
      throw new TypeError("Expected one initial value per feature");
    }
    this.#initial = Object.fromEntries(keys.map(key => {
      const value = Object.getOwnPropertyDescriptor(initial, key)?.value;
      if (typeof value !== "boolean") throw new TypeError("Expected a boolean for " + key);
      return [key, value];
    }));

    // Draw once, including priorities for checks that may never be needed.
    if (typeof random !== "function") throw new TypeError("Expected a random function");
    function draw() {
      const x = random();
      if (!Number.isFinite(x) || x < 0 || x >= 1) throw new RangeError("Random draws must be in [0, 1)");
      return x;
    }
    function shuffle(list) {
      for (let i = list.length - 1; i > 0; i--) {
        const j = Math.floor(draw() * (i + 1));
        [list[j], list[i]] = [list[i], list[j]];
      }
      return list;
    }
    const extra = draw() < .5;
    const sides = shuffle(keys.map((_, i) => i % 2 ? !extra : extra));
    this.#first = keys.map((key, i) => ({key, onA: sides[i], visit: 0}));
    this.#priority = shuffle(keys.map((_, i) => i));
    this.#decider = draw() < .5;
  }

  // Derive the schedule from the answered prefix only. Back hides future
  // answers but preserves the exact schedule when the same vote is repeated.
  #next() {
    const n = this.#first.length;
    const ties = [];
    for (let i = 0; i < Math.min(n, this.#index); i++) {
      if (this.#history[i].answer === "same") ties.push(i);
    }
    if (this.#index < n) {
      return {...this.#first[this.#index], total: n + Math.min(n, ties.length + 2)};
    }
    const checks = this.#priority.filter(i => this.#history[i].answer !== "same").slice(0, 2);
    const repeats = [...ties, ...checks].map(i => {
      const {key, onA} = this.#first[i];
      return {key, onA: !onA, visit: 1};
    });
    let onA = this.#decider;
    for (const [j, i] of checks.entries()) {
      const second = n + ties.length + j;
      if (second >= this.#index) break;
      const a = this.#history[i], b = this.#history[second];
      if (b.answer !== "same" && a.value !== b.value) {
        repeats.push({key: a.key, onA, visit: 2});
        onA = !onA;
      }
    }
    const next = repeats[this.#index - n];
    return next ? {...next, total: n + repeats.length} : null;
  }

  round() {
    const trial = this.#next();
    if (!trial) return null;
    const {key, visit, onA, total} = trial;
    const prefix = this.choices();
    return {
      index: this.#index, total, key, visit,
      a: {...prefix, [key]: onA}, b: {...prefix, [key]: !onA},
      answer: this.#history[this.#index]?.answer ?? null,
    };
  }

  answer(answer) {
    const trial = this.#next();
    if (!trial) throw new RangeError("Calibration is complete");
    if (!["a", "b", "same"].includes(answer)) throw new TypeError("Expected a, b or same");
    if (this.#history[this.#index]?.answer !== answer) {
      const value = answer === "same" ? null : answer === "a" ? trial.onA : !trial.onA;
      this.#history.length = this.#index;
      this.#history.push({key: trial.key, answer, value});
    }
    this.#index++;
  }

  back() {
    if (this.#index === 0) return false;
    this.#index--;
    return true;
  }

  choices() {
    const choices = {...this.#initial};
    for (const {key, value} of this.results()) choices[key] = value;
    return choices;
  }

  results() {
    const groups = new Map();
    for (const vote of this.#history.slice(0, this.#index)) {
      if (!groups.has(vote.key)) groups.set(vote.key, []);
      groups.get(vote.key).push(vote);
    }
    return Array.from(groups, ([key, trials]) => {
      // A tie abstains. Two opposing votes cancel until an explicit decider.
      const votes = trials.filter(v => v.value !== null);
      const split = votes.length >= 2 && votes[0].value !== votes[1].value;
      const status = split ? "mixed" : ["kept", "chosen", "confirmed"][votes.length];
      const last = split && votes.length === 2 ? null : votes.at(-1);
      return {key, trials: trials.length, status,
        answer: last?.answer ?? "same", value: last?.value ?? this.#initial[key]};
    });
  }
}

if (typeof module !== "undefined" && module.exports) module.exports = {AdaptiveSession};
