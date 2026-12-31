// One ordinal per letter, plain spools (o), open water (.). Start at 1.
// Repeated letters are interchangeable. The ♥ marks the final spool.
const levels = [
  ['BOB', 'БОБ', 'o21 3..'],
  ['BOB', 'БОБ', '2o1 oo3'],
  ['BOB', 'БОБ', 'oo1 o2o o3.'],
  ['PLAY', 'ИГРА', 'o4o1 o.oo 3o2o'],
  ['PLAY', 'ИГРА', '4oo1 .o2o .3oo'],
  ['PLAY', 'ИГРА', 'ooo1 oo2o oo43'],
  ['PLAY', 'ИГРА', '.oo1 2ooo o.oo 34oo'],
  ['BOBBIN', 'БОБИНА', 'oo561 ooo.o o.o32 o4ooo'],
  ['BOBBIN', 'БОБИНА', 'ooo1 3o2o 4oo5 ooo6'],
  ['BOBBIN', 'БОБИНА', '.ooo1 o2oo6 ooo.5 oo34o'],
  ['BOBBIN', 'БОБИНА', 'oooo1 4oo32 oo.oo oo5o6 ooooo'],
  ['BOBBIN', 'БОБИНА', '5o2o1 6o3oo oo.oo oooo4 ooooo']
];

function puzzle(level, lang) {
  const [en, ru, shape] = levels[level];
  const word = lang === 'ru' ? ru : en;
  const rows = shape.split(' ');
  const spools = [];
  rows.forEach((row, y) => [...row].forEach((c, x) => {
    if (c !== '.') spools.push({x, y, n: +c || 0, letter: word[c-1] || ''});
  }));
  const start = spools.find(s => s.n === 1);
  const finish = spools.find(s => s.n === word.length);
  for (const p of spools) p.adjacent = spools.filter(q =>
    Math.abs(p.x-q.x) + Math.abs(p.y-q.y) === 1);
  const count = path => path.reduce((sum, s) => sum + Number(!!s.letter), 0);

  function blocked(path, p) {
    if (!path.at(-1).adjacent.includes(p)) return 'far';
    if (p === finish && path.length !== spools.length-1) return 'early';
    if (p.letter && p.letter !== word[count(path)]) return 'order';
    return '';
  }

  function options(path) {
    return path.at(-1).adjacent.filter(p => !path.includes(p) && !blocked(path, p));
  }

  // Make a suggestion without taking a turn. If tangled, find the
  // shortest rewind with a playable continuation.
  function hint(path) {
    function canFinish(prefix) {
      return prefix.length === spools.length ||
        options(prefix).some(q => canFinish([...prefix, q]));
    }
    for (let i = path.length; i; --i) {
      const prefix = path.slice(0, i);
      const next = options(prefix).find(q => canFinish([...prefix, q]));
      if (next) return i === path.length ? next : prefix.at(-1);
    }
    throw Error('No route for this level');
  }
  return {word, spools, start, finish, count, blocked, options, hint,
          cols: rows[0].length, rows: rows.length};
}
