"use strict";
// Each style has a local undo stack per character. A brush stroke may
// replace a link with rows, but cannot introduce a new link or a cycle.
const $ = (id) => document.getElementById(id);
const name = (c) => "U+" + c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
const identify = (c) => c + " (" + name(c) + ")";
const hasInk = (tile) => tile.some((line) => line.includes("#"));
const equal = (a, b) =>
  a === b || (!!a && !!b && a.length === b.length && a.every((line, i) => line === b[i]));

class Cut {
  constructor(data) {
    this.key = data.key;
    this.label = data.label;
    this.tiles = data.tiles;
    this.incoming = new Map(data.proposed.map((e) => [e.target, e]));
    this.drafts = new Map();
    this.overrides = new Map();
    this.explicit = data.explicit ?? {};
    this.start = data.spacing ?? {};
    this.spacing = { ...this.start };
    this.match = data.match;
    this.rule = project.patch?.derivation?.[this.key];
    this.tracked = new Set(this.rule?.track);
    this.preview = new Map();
  }
  base(c) {
    return this.incoming.get(c)?.after ?? this.tiles[c]?.before;
  }
  link(c) {
    return typeof this.base(c) === "string" && !this.overrides.has(c);
  }
  // The SDK rechecks these previews at the proposal boundary. Never crop
  // a stroke to fit the rule without marking the proposal incomplete.
  derived(c) {
    const { from, offsets, pad, embolden } = this.rule;
    const source = cuts.get(from).drawing(c);
    const width = source[0].length + embolden + (pad ?? Math.max(...offsets));
    let clipped = false;
    const rows = source.map((line, y) => {
      const row = Array(width).fill(".");
      for (let x = 0; x < line.length; x++) {
        if (line[x] !== "#") continue;
        const left = x + offsets[y];
        const end = left + embolden + 1;
        if (end > width) clipped = true;
        row.fill("#", left, end);
      }
      return row.join("");
    });
    return { rows, clipped };
  }
  proposed(c) {
    if (!this.tracked.has(c)) return this.base(c);
    if (!this.preview.has(c)) this.preview.set(c, this.derived(c));
    return this.preview.get(c).rows;
  }
  drawing(c) {
    while (this.link(c)) c = this.base(c);
    return this.overrides.get(c) ?? this.proposed(c);
  }
  metric(c, before = false) {
    if (this.match) return [cuts.get(this.match).metric(c, before)[0], 0];
    const tile = before ? this.tiles[c]?.resolved : this.drawing(c);
    const width = tile?.[0].length ?? this.drafts.get(c)?.blank[0].length ?? 7;
    return (before ? this.explicit : this.spacing)[c] ?? [width + 1, 0];
  }
  open(c, width) {
    const draft = this.drafts.get(c);
    if (!draft || (!this.drawing(c) && !draft.undo.length)) {
      this.drafts.set(c, { blank: Array(16).fill(".".repeat(width)), undo: [] });
    }
    return (this.drawing(c) ?? this.drafts.get(c).blank).slice();
  }
  remember(c) {
    this.drafts
      .get(c)
      .undo.push({ after: this.overrides.get(c)?.slice(), metric: this.spacing[c] });
  }
  restore(c, original = false) {
    invalidateStyles();
    const stack = this.drafts.get(c).undo;
    const state = original ? { metric: this.start[c] } : stack.pop();
    if (original) stack.length = 0;
    if (state.after) this.overrides.set(c, state.after);
    else this.overrides.delete(c);
    if (state.metric) this.spacing[c] = state.metric;
    else delete this.spacing[c];
  }
  update(c, rows) {
    const donor = typeof this.base(c) === "string" ? this.drawing(this.base(c)) : this.proposed(c);
    if (equal(rows, donor) || (!donor && !hasInk(rows))) this.overrides.delete(c);
    else this.overrides.set(c, rows);
  }
  edits() {
    const edits = [];
    const targets = new Set([
      ...this.overrides.keys(),
      ...this.incoming.keys(),
      ...Object.keys(this.tiles),
    ]);
    for (const target of targets) {
      if (
        !this.tracked.has(target) &&
        !this.overrides.has(target) &&
        !this.incoming.has(target) &&
        !this.link(target)
      )
        continue;
      const after = this.overrides.get(target) ?? this.proposed(target);
      const before = this.tiles[target]?.before ?? null;
      const resolved = this.tiles[target]?.resolved ?? null;
      if (typeof after === "string") {
        const result = this.drawing(target);
        if (before !== after || !equal(resolved, result))
          edits.push({ target, before, resolved, after, result });
      } else if (!Array.isArray(before) || !equal(before, after)) {
        edits.push({ target, before, resolved, after });
      }
    }
    return edits;
  }
  adjustments() {
    const chars = new Set([...Object.keys(this.explicit), ...Object.keys(this.spacing)]);
    return Object.fromEntries(
      [...chars]
        .filter((c) => !equal(this.explicit[c], this.spacing[c]))
        .map((c) => [c, this.spacing[c] ?? null]),
    );
  }
  // Compare horizontal ink by row, including leading and trailing overhangs.
  // The SDK still validates the complete candidate in preview and apply.
  collision(chars) {
    const bounds = Array.from({ length: 16 }, () => ({ right: -Infinity, left: Infinity }));
    for (const c of chars) {
      const tile = this.drawing(c);
      if (!tile) continue;
      const [width, shift] = this.metric(c);
      tile.forEach((line, y) => {
        const x = line.indexOf("#");
        if (x < 0) return;
        const edge = bounds[y],
          right = line.lastIndexOf("#") + shift - width,
          left = x + shift;
        if (edge.right < right) {
          edge.right = right;
          edge.a = c;
        }
        if (edge.left > left) {
          edge.left = left;
          edge.b = c;
        }
      });
    }
    const row = bounds.findIndex((e) => e.right >= e.left);
    if (row < 0) return;
    const { a, b } = bounds[row];
    return (
      this.label +
      " · " +
      identify(a) +
      " crosses " +
      identify(b) +
      " on row " +
      (row + 1) +
      ". Check the spacing."
    );
  }
}
