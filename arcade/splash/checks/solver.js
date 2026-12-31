/* Run from the game source root with "node checks/solver.js".
   Examine the entire launch fan at 0.05 degree steps. First find the fewest
   shots possible, then the widest contiguous aiming windows for that score.
   Adjacent cones can also hit additional targets, which are never obstacles. */
const fs = require("node:fs");
const path = require("node:path");
const { levels, Pool } = new Function(
  fs.readFileSync(path.resolve(__dirname, "../source/physics.js"), "utf8") +
    "\n" +
    fs.readFileSync(path.resolve(__dirname, "../source/levels.js"), "utf8") +
    "\nreturn {levels,Pool}",
)();
function solve(level) {
  const { ducks, stars } = level;
  const targets = ducks.map((_, i) => 1 << i);
  const done = (1 << ducks.length) - 1;
  const obstacles = [...ducks, ...stars, ...(level.shells || [])];
  let separation = Infinity;
  for (let i = 0; i < obstacles.length; i++)
    for (let j = i + 1; j < obstacles.length; j++)
      separation = Math.min(
        separation,
        Math.hypot(obstacles[i][0] - obstacles[j][0], obstacles[i][1] - obstacles[j][1]),
      );
  const step = 20;
  const rays = [];
  const cones = new Map();
  for (let t = -68 * step; t <= 68 * step; t++) {
    const ray = Pool.trace(level, t / step);
    rays.push(ray.mask);
    for (let s = ray.mask; s > 0; s = (s - 1) & ray.mask) {
      const bins = cones.get(s) || [];
      const last = bins[bins.length - 1];
      if (last && last[1] === t - 1) last[1] = t;
      else bins.push([t, t]);
      cones.set(s, bins);
    }
  }
  const widest = [...cones].map(([target, bins]) => {
    const [l, r] = bins.sort((a, b) => b[1] - b[0] - (a[1] - a[0]))[0];
    return { target, angle: Math.round((l + r) / step) / 2, spread: (r - l) / step };
  });
  let best = new Map([[0, { shots: [], min: Infinity }]]);
  for (let i = 0; i < ducks.length && !best.has(done); i++) {
    const choices = new Map(best);
    for (const [got, s] of best)
      for (const ray of widest) {
        const next = got | ray.target;
        if (got === next) continue;
        const min = Math.min(s.min, ray.spread);
        if (!choices.has(next) || choices.get(next).min < min)
          choices.set(next, { shots: [...s.shots, ray], min });
      }
    best = choices;
  }
  return {
    separation: Math.floor(separation),
    best: best.get(done),
    aims: targets.map((t) => widest.find((a) => a.target === t)?.spread || 0),
  };
}
function report(i, level) {
  const { best, separation, aims } = solve(level);
  const badges = best?.shots.map(
    (s) =>
      s.angle +
      "°(" +
      s.spread +
      "°) " +
      level.ducks.map((_, j) => (s.target & (1 << j) ? j : "")).join(""),
  );
  console.log(
    i + 1,
    "space",
    separation,
    "narrowest",
    Math.min(...aims),
    "par",
    best?.shots.length,
    badges?.join(", "),
  );
  return best;
}
if (require.main === module) {
  const runs = levels.map((l, i) => report(i, l));
  if (process.argv.includes("--check")) {
    levels.forEach(({ par }, i) => {
      if (
        !runs[i] ||
        runs[i].shots.length !== par ||
        runs[i].min < 2 ||
        solve(levels[i]).separation < 108
      )
        throw Error("Retune " + (i + 1));
    });
  }
}
module.exports = { levels, Pool, solve, report };
