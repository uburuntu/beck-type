const copy = {
  en: {
    name: 'Bobbin', play: 'Play', home: 'Title screen', map: 'Choose a level', undo: 'Undo',
    restart: 'Restart level', hint: 'Hint', back: 'Back', next: 'Next', again:'Play again',
    first: 'Tap the O or drag the thread to it.',
    intro: 'Visit every spool once. Finish at the heart!',
    help: 'Follow the letters. Wind every spool once.',
    far: 'Follow the dots to a nearby spool.',
    order: 'Look at the word. The next letter is ',
    early: 'Save the heart for last. Thread every spool first!',
    tangled: 'Tangled! Tap a threaded spool to wind back.',
    unwind: 'Tap the glowing spool to wind back.',
    suggest: 'Try the glowing spool.',
    won: 'Nicely wound!', victory: 'All twelve woven!',
    goal:'Word', current:'Current spool', used:'Threaded', spool:'Spool', last:'Finish', level:'Level',
    rules:'Follow the dots through every spool once. Spell the word in order, ending at the heart. Tap an earlier spool to undo.',
    keys:'Use arrows to move, Backspace to undo, H for a hint and R to restart.'
  },
  ru: {
    name: 'Бобина', play: 'Играть', home: 'В начало', map: 'Выбор уровня', undo: 'Отменить ход',
    restart: 'Начать заново', hint: 'Подсказка', back: 'Назад', next: 'Дальше', again:'Ещё раз',
    first: 'Нажми на О или протяни к ней нить.',
    intro: 'Обмотай все катушки по разу. Сердечко в конце!',
    help:'Собери слово и обмотай каждую катушку один раз.',
    far:'Иди по точкам к соседней катушке.',
    order:'Посмотри на слово. Сейчас нужна буква ',
    early:'Сначала обмотай все катушки. Сердечко в конце!',
    tangled:'Узелок! Нажми на красную катушку, чтобы вернуться.',
    unwind:'Вернись на светящуюся катушку.',
    suggest:'Попробуй светящуюся катушку.',
    won:'Отлично!', victory:'Все уровни пройдены!',
    goal:'Слово', current:'Сейчас здесь', used:'Готово', spool:'Катушка', last:'Финиш', level:'Уровень',
    rules:'Иди по точкам через все катушки по разу. Собери буквы по порядку и закончи у сердца. Нажми на красную катушку, чтобы вернуться.',
    keys:'Стрелки для хода, Backspace для отмены, H для подсказки и R для перезапуска.'
  }
};

const saveKey = 'bobbin.river.1';
let lang = 'en', level = 0, done = [];
try {
  const data = JSON.parse(localStorage.getItem(saveKey));
  if (data && Number.isInteger(data.level) && levels[data.level] && Array.isArray(data.done)) {
    level = data.level;
    done = data.done;
    if (data.lang === 'ru') lang = 'ru';
  }
} catch {} // File viewers may disable storage. Everything works in memory.
function save() {
  try { localStorage.setItem(saveKey, JSON.stringify({level, lang, done})); } catch {}
}

let game, path, view, suggested, drag;
const message = key => copy[lang][key];
const won = () => path.length === game.spools.length;
const dialog = document.querySelector('dialog');
const final = () => level === levels.length-1;

function label(el, text) {
  el.setAttribute('aria-label', text);
  el.title = text;
}

function title() {
  const leavingBoard = Boolean(game);
  game = drag = null;
  stage.className = '';
  delete stage.dataset.chapter;
  $('cover').hidden = false;
  $('river').hidden = true;
  $('pins').replaceChildren();
  $('lace').replaceChildren();
  $('line').replaceChildren();
  document.documentElement.lang = lang;
  $('name').textContent = document.title = message('name');
  const language = $('language');
  language.querySelector('span').textContent = lang === 'en' ? 'РУ' : 'EN';
  label(language,lang === 'en' ? 'Русский' : 'English');
  label($('play'),message('play'));
  coverLayout(lang);
  if (leavingBoard) $('play').focus({preventScroll:true});
}

function say(action='') {
  const base = level===0 ? (path.length===1 ? 'first':'intro') : 'help';
  let key = action || base;
  if (won()) key = done.length===levels.length && final() ? 'victory' : 'won';
  else if (!action && !game.options(path).length) key = 'tangled';
  const text = message(key) + (key==='order' ? game.word[game.count(path)]+'.' : '');
  if ($('say').textContent !== text) $('say').textContent = text;
}

function glyph(letter, size, fill, stroke, weight, y) {
  return `<text class="glyph" font-size="${size}" fill="${fill}" stroke="${stroke}"
       stroke-width="${weight}" y="${y}">${letter}</text>`;
}

function progress(count) {
  if (game.countShown===count) return;
  const gained = count>game.countShown;
  game.countShown = count;
  const word = [...game.word].map((ch,i) => {
    const complete = i<count, fill = complete ? 'url(#honey)' : '#fff3c2';
    return `<g transform="translate(${i*90+45} 0)"><g class="${gained && i===count-1?'just':''}">`
      + glyph(ch,105,'#6e2835','#fff9d1',16,97)
      + glyph(ch,105,'#6e2835','#402337',11,95)
      + glyph(ch,105,fill,'#402337',10,89)
      + (i===count ? '<path d="M23 111Q2 118 -23 111" fill="none" stroke="#a22b43" stroke-width="9"/>' : '')
      + '</g></g>';
  }).join('');
  $('progress').innerHTML = svg(`0 0 ${90*game.word.length} 120`,word);
  $('progress').setAttribute('aria-label',`${message('goal')} ${game.word} · ${count} / ${game.word.length}`);
}

function draw(action='', animate=false) {
  const end = path.at(-1);
  const count = game.count(path);
  progress(count);
  arrows(game.options(path),end,view.size);
  stage.classList.toggle('happy',won());
  const d = 'M'+path.map(p => p.cx+' '+p.cy).join(' L');
  $('line').innerHTML = path.length>1 ? cord(d,view.size*.149) : '';
  for (const p of game.spools) {
    const used = path.includes(p), active = p===end;
    const suggest = p===suggested || (level===0 && path.length===1 && p.n===2);
    const peg = p.el;
    const kind = [active,used,suggest,won()].join(',');
    if (p.kind===kind) { peg.classList.remove('warn'); continue; }
    p.kind=kind;
    peg.className = (active ? 'current ' : '') + (suggest ? 'suggest ' : '') +
       (active && animate ? 'pop' : '');
    const letter = p.letter ? glyph(p.letter,62,used?'#fff9d4':'#4b2534',
      used?'#9a2441':'none',3.5,12) : use(used?'tick':'bore');
    const light = suggest || active ?
      `<g class="aura"><circle r="81" fill="url(#firefly)"/><ellipse cy="-11" rx="52" ry="46"
        fill="none" stroke="#fff6ad" stroke-width="9"/></g>` : '';
    const heart = p===game.finish ? use('heart','translate(36 -41) scale(.95)'):'';
    const glints = suggest || (won() && p.letter) ?
      `<g fill="#fffde3">${use('spark','translate(-45 -41) scale(.65)')}${use('spark','translate(-53 -6) scale(.3)')}</g>` : '';
    peg.innerHTML = svg('-63 -63 126 126',use('wake') + light +
      use('peg','',`color="${used?'#fa4756':'#21b6aa'}"`)+
      (used?use('stitched'):'')+letter+heart+glints);
    peg.setAttribute('aria-label', [message('spool'),`${p.y+1},${p.x+1}`,p.letter,
        p===game.finish ? message('last') : '',active ? message('current') : used ? message('used') : ''].filter(Boolean).join(' '));
  }
  $('undo').disabled = path.length===1;
  $('hint').disabled = won();
  $('next').hidden = !won();
  say(action);
}

function step(p) {
  if (won() || !p || p===path.at(-1)) return;
  const back = path.indexOf(p);
  if (back>=0) path.length = back+1;
  else {
    const why = game.blocked(path,p);
    if (why) {
      say(why);
      p.el.classList.remove('warn');
      void p.el.offsetWidth;
      p.el.classList.add('warn');
      return;
    }
    path.push(p);
  }
  suggested = null;
  if (won()) {
    if (!done.includes(level)) done.push(level);
    save();
  }
  draw('',true);
}

function play(n) {
  level = n;
  save();
  game = puzzle(level,lang);
  stage.dataset.chapter = game.word.length;
  path = [game.start];
  drag = suggested = null;
  $('cover').hidden = true;
  $('coverView').replaceChildren();
  $('river').hidden = false;
  $('river').setAttribute('aria-label', message('keys'));
  $('pins').replaceChildren();
  for (const p of game.spools) {
    p.el = document.createElement('button');
    p.el.addEventListener('click', e => { if (e.detail===0) step(p); });
    p.el.addEventListener('pointerdown', e => {
      if (!e.isPrimary || e.button!==0 || won()) return;
      p.el.setPointerCapture(e.pointerId);
      drag = {id:e.pointerId, x:e.clientX, y:e.clientY, last:p};
      step(p);
    });
    $('pins').append(p.el);
  }
  for (const id of ['home','map','undo','restart','hint']) label($(id),message(id));
  $('map').querySelector('span').textContent = `${level+1}/${levels.length}`;
  $('next').querySelector('span').textContent = message(final()?'again':'next');
  resize();
  // Hidden buttons can retain focus until the next paint. A quick Enter
  // must go to the new board, even when the old Play button is still focused.
  game.start.el.focus({preventScroll:true});
}

// Sample the straight segments between events too, so quick swipes on a
// low refresh display still pick up each spool along the thread.
$('pins').onpointermove = e => {
  if (!drag || drag.id!==e.pointerId || won()) return;
  const dx=e.clientX-drag.x, dy=e.clientY-drag.y;
  const ticks = Math.ceil(Math.hypot(dx,dy)/(view.size*.18));
  const rect = stage.getBoundingClientRect();
  for (let i=1; i<=ticks; i++) {
    const x=drag.x-rect.left+dx*i/ticks, y=drag.y-rect.top+dy*i/ticks;
    const p = game.spools.find(q => Math.hypot(x-q.cx,y-q.cy)<view.size*.41);
    if (p && p!==drag.last && path.at(-1).adjacent.includes(p)) {
      drag.last=p;
      if (!path.includes(p) || p===path.at(-2)) step(p);
    }
  }
  drag.x = e.clientX;
  drag.y = e.clientY;
};
$('pins').onlostpointercapture = () => { drag = null; };

function choose() {
  $('journey').textContent = message('map');
  $('back').textContent = message('back');
  $('rules').textContent = message('rules');
  $('keys').textContent = message('keys');
  $('choices').replaceChildren();
  levels.forEach((_,i) => {
    const btn = document.createElement('button');
    btn.textContent = i+1;
    if (i===level) btn.setAttribute('aria-current','step');
    if (done.includes(i)) {
      btn.className = 'done';
      btn.innerHTML += svg('-25 -25 50 50',use('heart'));
    }
    label(btn,`${message('level')} ${i+1}`);
    btn.onclick = () => { dialog.close(); play(i); };
    $('choices').append(btn);
  });
  dialog.showModal();
  document.querySelector('[aria-current]').focus({preventScroll:true});
}
function resize() {
  if (!game) return coverLayout(lang);
  view = layout(game);
  draw();
}

const icons = {home:'cottage',undo:'undoArrow',restart:'resetArrow',hint:'idea'};
for (const [key,icon] of Object.entries(icons))
  $(key).innerHTML = svg('-50 -50 100 100',use('float') + use(icon,'translate(0 -3)'));
$('language').onclick = () => { lang = lang==='en'?'ru':'en'; save(); title(); };
$('home').onclick = title;
$('play').onclick = () => play(level);
$('restart').onclick = () => play(level);
$('map').onclick = choose;
$('back').onclick = () => dialog.close();
$('next').onclick = () => play(final() ? 0 : level+1);
$('undo').onclick = () => {
  if (path.length<2) return;
  path.pop(); suggested=null;
  draw('',true);
};
$('hint').onclick = () => {
  if (won()) return;
  suggested = game.hint(path);
  draw(path.includes(suggested) ? 'unwind':'suggest');
};

document.addEventListener('keydown', e => {
  if (dialog.open || e.ctrlKey || e.metaKey || e.altKey) return;
  const key = e.key;
  const enter = key==='Enter' || key===' ';
  if (enter && game && won() && e.target.closest('#pins')) {
    e.preventDefault(); $('next').click(); return;
  }
  if (enter && e.target.closest('button')) return;
  if (!game) {
    if (enter) { e.preventDefault(); play(level); }
    return;
  }
  const dirs = {ArrowUp:[0,-1], ArrowRight:[1,0], ArrowDown:[0,1], ArrowLeft:[-1,0]};
  if (dirs[key]) {
    const [dx,dy] = dirs[key], p=path.at(-1);
    step(game.spools.find(q => q.x===p.x+dx && q.y===p.y+dy));
    path.at(-1).el.focus({preventScroll:true});
  } else if (key==='Escape') title();
  else if (key==='Backspace' || e.code==='KeyZ') $('undo').click();
  else if (e.code==='KeyR') $('restart').click();
  else if (e.code==='KeyH') $('hint').click();
  else if (enter && won()) $('next').click();
  else return;
  e.preventDefault();
});
new ResizeObserver(resize).observe(stage);
title();
