/** A blind comparison of binary features, in caller-specified order. */
class CalibrationSession {
  #keys;
  #initial;
  #sideA;
  #history = [];
  #index = 0;

  constructor({keys, initial, random = Math.random}) {
    if (!Array.isArray(keys) || !keys.length || new Set(keys).size !== keys.length ||
        Array.from(keys).some(key => typeof key !== "string" || !key.trim())) {
      throw new TypeError("Expected a nonempty list of unique feature names");
    }
    if (!initial || typeof initial !== "object" || Array.isArray(initial) ||
        Reflect.ownKeys(initial).length !== keys.length) {
      throw new TypeError("Expected one initial value per feature");
    }
    this.#keys = [...keys];
    this.#initial = Object.fromEntries(this.#keys.map(key => {
      const value = Object.getOwnPropertyDescriptor(initial, key)?.value;
      if (typeof value !== "boolean") throw new TypeError("Expected a boolean for " + key);
      return [key, value];
    }));

    // Shuffle the sides once. For an odd number of rounds either side can
    // receive the extra enabled form. Navigation never rerolls a comparison.
    if (typeof random !== "function") throw new TypeError("Expected a random function");
    const draw = () => {
      const value = random();
      if (!Number.isFinite(value) || value < 0 || value >= 1) {
        throw new RangeError("Random draws must be in [0, 1)");
      }
      return value;
    };
    const total = this.#keys.length;
    const enabled = Math.floor(total / 2) + (total % 2 && draw() < 0.5 ? 1 : 0);
    const sides = this.#keys.map((_, index) => index < enabled);
    for (let i = total - 1; i > 0; i--) {
      const j = Math.floor(draw() * (i + 1));
      [sides[i], sides[j]] = [sides[j], sides[i]];
    }
    this.#sideA = sides;
  }

  round() {
    const index = this.#index;
    if (index === this.#keys.length) return null;
    const key = this.#keys[index];
    const prefix = this.choices();
    return {
      index, total: this.#keys.length, key,
      a: {...prefix, [key]: this.#sideA[index]},
      b: {...prefix, [key]: !this.#sideA[index]},
      answer: this.#history[index]?.answer ?? null,
    };
  }

  answer(answer) {
    const index = this.#index;
    if (index === this.#keys.length) throw new RangeError("Calibration is complete");
    if (!["a", "b", "same"].includes(answer)) throw new TypeError("Expected a, b or same");
    if (this.#history[index]?.answer !== answer) {
      // Changing even a tie to an explicit preference invalidates later trials.
      const key = this.#keys[index];
      let value = this.#initial[key];
      if (answer === "a") value = this.#sideA[index];
      if (answer === "b") value = !this.#sideA[index];
      this.#history.length = index;
      this.#history.push({key, answer, value});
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
    for (let i = 0; i < this.#index; i++) {
      const {key, value} = this.#history[i];
      choices[key] = value;
    }
    return choices;
  }

  results() {
    return this.#history.slice(0, this.#index).map(result => ({...result}));
  }
}

if (typeof module !== "undefined" && module.exports) module.exports = {CalibrationSession};
