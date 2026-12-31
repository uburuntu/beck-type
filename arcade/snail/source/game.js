'use strict';

// Uppercase = snail, lowercase = mailbox. Each endpoint faces its one open edge.
const levels = [
  'E─┐┐ ┌┐─┘ │└┘┐ └└│w',
  '┌│┐s ┐┐─│ ┌┘┘┘ N│┐─',
  'S└─┐ │┘└│ ──│─ └─┌n',
  'e──┐ ┘│─┐ ┘└┌─ │┌─W',
  '│┘└S ┌└││ ┘┘││ e┐└┘',
  '└┌┐s ┘┘└└ ┌││┘ E─│┘',
];
const strings = {
  en: {
    title: ['SNAIL', 'MAIL'], level: 'LEVEL', levels: 'LEVELS', moves: 'MOVES', language: 'На русском',
    undo: 'UNDO', reset: 'RESET', hint: 'HINT', next: 'NEXT', replay: 'REPLAY', close: 'Close',
    note: 'TURN THE TILES TO\nDELIVER THE MAIL!', done: 'DELIVERED!', all: 'ALL MAIL DELIVERED!',
    board: 'Post route', start: 'Snail', goal: 'Mailbox', tile: 'Turn tile clockwise',
    help: 'Connect the snail to the mailbox. Arrow keys move the focus. Space or Enter turns a tile clockwise.',
    sides: ['top','right','bottom','left'], joined: 'connected', hintText: 'Turn the marked tile', completed: 'delivered',
  },
  ru: {
    title: ['ПОЧТА', 'УЛИТКИ'], level: 'УРОВЕНЬ', levels: 'УРОВНИ', moves: 'ХОДЫ', language: 'In English',
    undo: 'НАЗАД', reset: 'СБРОС', hint: 'СОВЕТ', next: 'ДАЛЬШЕ', replay: 'СНОВА', close: 'Закрыть',
    note: 'ПОВЕРНИ ПЛИТКИ И\nДОСТАВЬ ПИСЬМО!', done: 'ДОСТАВЛЕНО!', all: 'ПОЧТА ДОСТАВЛЕНА!',
    board: 'Почтовый маршрут', start: 'Улитка', goal: 'Почтовый ящик', tile: 'Повернуть по часовой стрелке',
    help: 'Соедини улитку с почтовым ящиком. Выбери плитку стрелками. Пробел или ввод повернут её по часовой стрелке.',
    sides: ['сверху','справа','снизу','слева'], joined: 'на пути', hintText: 'Поверни отмеченную плитку', completed: 'доставлено',
  },
};
const $ = id => document.getElementById(id);
const pad = n => String(n).padStart(2, '0');
const label = (el, text) => el.setAttribute('aria-label', text);
const caption = (id, text) => $(id).querySelector('span').textContent = text;
const finished = new Set();
let language = 'en', level, start, goal, cells, turns, marked, won;

// Directions run clockwise from north. Keep the actual turn count so CSS never rewinds.
function cell(ch) {
  const cap = 'NESW'.indexOf(ch.toUpperCase());
  const kind = cap >= 0 ? 'end' : '│─'.includes(ch) ? 'line' : 'bend';
  const angle = cap >= 0 ? cap : (kind === 'line' ? '│─' : '└┌┐┘').indexOf(ch);
  return {kind, angle};
}
function ports({kind, angle}, extra = 0) {
  const d = (angle + extra) % 4;
  return kind === 'end' ? [d] : [d, (d + (kind === 'line' ? 2 : 1)) % 4];
}
function neighbor(i, direction) {
  const j = i + [-4, 1, 4, -1][direction];
  return (j < 0 || j > 15 || Math.abs(j%4 - i%4) > 1) ? -1 : j;
}
function path() {
  const active = [start];
  let i = start, d = ports(cells[start])[0];
  while (i !== goal) {
    i = neighbor(i, d);
    if (i < 0 || active.includes(i)) break;
    const edges = ports(cells[i]);
    const incoming = (d + 2) % 4;
    if (!edges.includes(incoming)) break;
    active.push(i);
    d = edges.find(edge => edge !== incoming);
  }
  return active;
}

// Search only simple paths. A straight tile has two orientations and a bend has four.
function hint() {
  let best = Infinity, first;
  const seen = new Set([start]);
  function visit(i, d, cost, candidate) {
    const j = neighbor(i, d);
    if (j < 0 || seen.has(j) || cost >= best) return;
    const incoming = (d + 2) % 4;
    if (j === goal) {
      if (ports(cells[j])[0] === incoming) {
        best = cost;
        first = candidate;
      }
      return;
    }
    seen.add(j);
    const orientations = cells[j].kind === 'line' ? 2 : 4;
    for (let k = 0; k < orientations; k++) {
      const edges = ports(cells[j], k);
      if (!edges.includes(incoming)) continue;
      visit(j, edges.find(edge => edge !== incoming), cost + k, candidate ?? (k ? j : undefined));
    }
    seen.delete(j);
  }
  visit(start, ports(cells[start])[0], 0);
  return first;
}

function makeTile({kind}, i) {
  const button = document.createElement('button');
  button.className = 'tile' + ((i + Math.floor(i/4)) % 2 ? ' alt' : '');
  const endpoint = kind === 'end';
  const road = {end:'M50 -5V50', line:'M50 -5V105', bend:'M50 -5V14Q50 50 86 50H105'}[kind];
  const plant = i % 3 === 0 ? '#petals' : '#tuft-small';
  const pin = i === start ? '<use href="#courier" x="1" y="16" width="91" height="66"/>' :
              i === goal ? '<use href="#mailbox" transform="translate(17 10) scale(.77)"/>' : '';
  button.innerHTML = `
    <svg viewBox="0 0 100 100" aria-hidden="true">
      <use href="${plant}" x="${i%2 ? 17 : 83}" y="17"/>
      <circle cx="${i%2 ? 83 : 17}" cy="78" r="4" fill="#e8ff91"/>
      <circle cx="${i%2 ? 76 : 24}" cy="85" r="2.5" fill="#e8ff91"/>
    </svg>
    <svg viewBox="0 0 100 100" class="road" aria-hidden="true">
      <path class="bank" d="${road}"/>
      <path class="dirt" d="${road}"/>
      <path class="steps" d="${road}"/>
    </svg>
    ${pin ? '<svg viewBox="0 0 100 100" aria-hidden="true">' + pin + '</svg>' : ''}`;
  button.tabIndex = -1;
  button.onfocus = () => {
    // Keep the board a single Tab stop, even when the player moves by touch or uses a hint.
    const old = $('board').querySelector('[tabindex="0"]');
    if (old) old.tabIndex = -1;
    button.tabIndex = 0;
  };
  button.onclick = () => {
    if (won || endpoint) return;
    cells[i].angle++;
    turns.push(i);
    marked = null;
    render();
    if (won) {
      deliver(path());
      $('action').focus({preventScroll:true});
    }
  };
  return button;
}
// Pass the letter smoothly around each corner of the completed route.
function deliver(route) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const point = i => [50 + (i%4)*100, 50 + Math.floor(i/4)*100];
  let d = 'M' + point(route[0]);
  for (let i = 1; i < route.length - 1; i++) {
    const [x, y] = point(route[i]), [a,b] = point(route[i+1]);
    d += ' Q' + [x, y, (x+a)/2, (y+b)/2];
  }
  d += ' L' + point(route.at(-1));
  $('journey').innerHTML = `
    <g visibility="hidden">
      <set attributeName="visibility" to="visible" begin="flight.begin" dur="1.25s"/>
      <animateMotion id="flight" begin="indefinite" dur="1.25s" path="${d}"/>
      <use href="#letter" x="-37" y="-32" transform="rotate(-14)"/>
    </g>`;
  $('flight').beginElement();
}
function render() {
  const t = strings[language], route = path();
  won = route.includes(goal);
  if (won) finished.add(level);
  else $('journey').replaceChildren();
  const all = finished.size === levels.length;
  document.documentElement.lang = language;
  document.title = t.title.join(' ');
  document.body.classList.toggle('done', won);
  label(document.querySelector('h1'), document.title);
  $('line1').textContent = t.title[0];
  $('line2').textContent = t.title[1];
  const message = won ? (all ? t.all : t.done) : t.note;
  if ($('note').textContent !== message) $('note').textContent = message;
  caption('selector', t.level + ' ' + pad(level+1));
  caption('moves', t.moves);
  document.querySelector('output').textContent = pad(turns.length);
  caption('language', language.toUpperCase());
  label($('language'), t.language);
  $('language').title = t.language;
  for (const id of ['undo','reset']) {
    caption(id, t[id]);
    $(id).disabled = !turns.length;
  }
  caption('action', !won ? t.hint : all ? t.replay : t.next);
  $('action').querySelector('use').setAttribute('href', won ? '#nextIcon' : '#hintIcon');
  $('instructions').textContent = t.help;
  label($('board'), t.board);
  [...$('board').children].forEach((button, i) => {
    const active = route.includes(i);
    button.classList.toggle('joined', active);
    button.classList.toggle('mark', i === marked);
    button.querySelector('.road').style.transform = 'rotate(' + cells[i].angle*90 + 'deg)';
    button.disabled = won || i === start || i === goal;
    const title = i === start ? t.start : i === goal ? t.goal : i === marked ? t.hintText : t.tile;
    const edges = ports(cells[i]).map(d => t.sides[d]);
    label(button, [title, (Math.floor(i/4)+1)+' × '+(i%4+1), ...edges, active && t.joined].filter(Boolean).join(', '));
  });
}
function load(n) {
  level = n;
  const map = levels[n].replaceAll(' ', '');
  cells = [...map].map(cell);
  start = map.search(/[NESW]/);
  goal = map.search(/[nesw]/);
  turns = [];
  marked = null;
  $('board').replaceChildren(...cells.map(makeTile));
  render();
  $('board').querySelector('button:enabled').tabIndex = 0;
}

$('language').onclick = () => {
  language = language === 'en' ? 'ru' : 'en';
  render();
};
$('reset').onclick = () => {
  load(level);
  $('board').querySelector('[tabindex="0"]').focus({preventScroll:true});
};
$('undo').onclick = () => {
  if (!turns.length) return;
  const previous = turns.pop();
  cells[previous].angle--;
  marked = null;
  render();
  if (!turns.length) $('board').children[previous].focus({preventScroll:true});
};
$('action').onclick = () => {
  if (won) {
    if (finished.size === levels.length) {
      finished.clear();
      level = -1;
    }
    let n = (level + 1) % levels.length;
    while (finished.has(n)) n = (n+1) % levels.length;
    load(n);
    $('board').querySelector('button:enabled').focus({preventScroll:true});
  } else {
    marked = hint();
    render();
    $('board').children[marked].focus({preventScroll:true});
  }
};
$('board').onkeydown = event => {
  const d = ['ArrowUp', 'ArrowRight', 'ArrowDown', 'ArrowLeft'].indexOf(event.key);
  if (d < 0) return;
  event.preventDefault();
  let i = [...$('board').children].indexOf(event.target);
  do { i = neighbor(i, d); } while (i >= 0 && $('board').children[i].disabled);
  if (i >= 0) $('board').children[i].focus();
};

const dialog = document.querySelector('dialog');
$('selector').onclick = () => {
  const t = strings[language];
  $('routes').textContent = t.levels;
  label($('close'), t.close);
  $('levels').replaceChildren(...levels.map((_,i) => {
    const button = document.createElement('button');
    button.textContent = pad(i+1) + (finished.has(i) ? ' ★' : '');
    label(button, t.level + ' ' + (i+1) + (finished.has(i) ? ', ' + t.completed : ''));
    if (i === level) button.setAttribute('aria-current', 'true');
    button.onclick = () => {
      dialog.close();
      if (level !== i) load(i);
    };
    return button;
  }));
  dialog.showModal();
  $('levels').children[level].focus();
};
$('close').onclick = () => dialog.close();
load(0);
