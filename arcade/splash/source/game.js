// SPLASH! / ПЛЮХ!  A quiet, self-contained bubble puzzle.
const $ = (id) => document.getElementById(id);
const all = (selector) => document.querySelectorAll(selector);
const copy = {
  en: {
    title: "SPLASH! · Duck rescue",
    mission: "Duck rescue",
    play: "Play",
    home: "Home",
    back: "Back",
    map: "Levels",
    help: "How to play",
    pause: "Pause",
    retry: "Retry",
    resume: "Resume",
    paused: "Paused",
    level: "Level",
    shots: "Shots",
    goal: "Target",
    next: "Next",
    fire: "Aim and shoot",
    howDucks:
      "Free all the ducks. Drag to aim, then release to shoot. One shot can pop several bubbles.",
    howBanks: "Follow the dots. Your shot bounces off the side walls and the starfish.",
    howShell: "Shoot into a purple shell to come out of its twin in the same direction.",
    howPar: "Use fewer shots to earn more stars. Meet the target for all three.",
    keys: "← → Aim  ·  Shift for precision  ·  Space to fire  ·  Esc to pause",
    aimHelp:
      "Aim with Left and Right. Hold Shift for precision. Press Space to shoot or Escape to pause.",
    notice: "Private draft · Font rights",
    locked: "Locked",
    win: "Ducks rescued!",
    perfect: "Perfect!",
    complete: "All ducks home!",
    miss: "Out of shots!",
    left: "ducks left",
    best: "Best",
    stars: "Stars",
    first: "Aim at the ducks. Release to shoot!",
    bank: "Bounce off the wall to pop all three!",
    par: "Try to free them all in two shots.",
    star: "Bounce off the starfish!",
    portal: "Aim through the purple shells!",
    basic: "Free every duck!",
    drag: "Move below the star to cancel.",
    cancel: "Release to cancel",
    hits: "Ducks in your path",
    banked: "Rescued",
    out: "rescued",
    degrees: "degrees",
  },
  ru: {
    title: "ПЛЮХ! · Спаси утят",
    mission: "Спаси утят",
    play: "Играть",
    home: "В меню",
    back: "Назад",
    map: "Уровни",
    help: "Как играть",
    pause: "Пауза",
    retry: "Заново",
    resume: "Дальше",
    paused: "Пауза",
    level: "Уровень",
    shots: "Ходы",
    goal: "Цель",
    next: "Дальше",
    fire: "Прицел и выстрел",
    howDucks:
      "Спаси всех утят. Веди пальцем и отпусти для выстрела. Лопни несколько пузырей за раз.",
    howBanks: "Следи за точками. Луч отскакивает от боковых стенок и морских звёзд.",
    howShell: "Попади в фиолетовую ракушку. Луч вылетит из второй в том же направлении.",
    howPar: "Чем меньше ходов, тем больше звёзд. Уложись в указанное число ходов и получи все три.",
    keys: "← → Прицел  ·  Shift точнее  ·  Пробел выстрел  ·  Esc пауза",
    aimHelp:
      "Целься стрелками влево и вправо. Удерживай Shift для точности. Пробел для выстрела. Esc для паузы.",
    notice: "Черновик · Права на шрифт",
    locked: "Закрыто",
    win: "Утята спасены!",
    perfect: "Отлично!",
    complete: "Все утята дома!",
    miss: "Ходы кончились!",
    left: "утят осталось",
    best: "Рекорд",
    stars: "Звёзды",
    first: "Прицелься и отпусти для выстрела!",
    bank: "Отскочи от стенки и спаси всех троих!",
    par: "Попробуй спасти всех за два хода.",
    star: "Оттолкнись от морской звезды!",
    portal: "Целься в фиолетовую ракушку!",
    basic: "Спаси всех утят!",
    drag: "Веди ниже звезды для отмены.",
    cancel: "Отпусти для отмены",
    hits: "Утят на пути",
    banked: "Спасено",
    out: "спасено",
    degrees: "градусов",
  },
};
const motion = matchMedia("(prefers-reduced-motion: reduce)");
const saveKey = "splish-splash.ducks.v1";
let progress = {};
try {
  progress = JSON.parse(localStorage.getItem(saveKey)) || {};
} catch {}
let lang = progress.lang === "ru" ? "ru" : "en";
const scores = levels.map((_, i) => Pool.clamp(progress.scores?.[i] | 0, 0, 3));
const t = (key) => copy[lang][key];
function save() {
  // A file viewer may deny storage. The session still works in memory.
  try {
    localStorage.setItem(saveKey, JSON.stringify({ lang, scores }));
  } catch {}
}
const nextLevel = () => scores.findIndex((n) => !n);
const starsWon = () => scores.reduce((sum, s) => sum + s, 0);
const count = (mask) => mask.toString(2).replace(/0/g, "").length;
const use = (name, attrs = "") => '<use href="#' + name + '" ' + attrs + "/>";
const icon = (name, box = "-50 -50 100 100", cls = "") =>
  '<svg viewBox="' + box + '" aria-hidden="true" class="' + cls + '">' + use(name) + "</svg>";
const position = ([x, y]) => "translate(" + x + " " + y + ")";
const fixed = (n) => n.toFixed(2);
const actions = {};
const input = $("aim");
let scene = "home",
  overlay = null,
  helpFrom = "home",
  stageIndex = 0,
  current = null;
let angle = 0,
  left = 0,
  freed = 0,
  shot = null,
  score = 0,
  predicted = null;
let pointer = null,
  releasing = false,
  held = null,
  endTime = null,
  lastTime = 0,
  frameNumber = 0;
let clock = 0,
  effects = [],
  targets = [],
  bumpers = [],
  shells = [];
const say = (message) => {
  $("announce").textContent = message;
};
function display(screen, focus) {
  if (pointer !== null) abandon();
  held = null;
  document.body.dataset.scene = scene = screen;
  all("main>section").forEach((el) => {
    el.hidden = el.id !== screen;
  });
  $("language").hidden = screen === "playfield";
  const elem = focus && $(focus);
  if (elem) elem.focus({ preventScroll: true });
  $(screen).scrollTop = 0;
}

function translate() {
  document.documentElement.lang = lang;
  document.title = t("title");
  all("[data-t]").forEach((el) => {
    el.textContent = t(el.dataset.t);
  });
  all("[data-label]").forEach((el) => {
    el.title = t(el.dataset.label);
    el.setAttribute("aria-label", el.title);
  });
  all("[data-language]").forEach((btn) =>
    btn.setAttribute("aria-pressed", btn.dataset.language === lang),
  );
  if (current) updateHud();
  if (scene === "map") fillMap();
  if (scene === "help") helpText();
  if (scene === "result") resultText();
}

function fillMap() {
  const next = nextLevel();
  $("levelGrid").innerHTML = levels
    .map((l, i) => {
      const locked = i > 0 && !scores[i - 1];
      const rating = scores[i]
        ? "<small>" +
          [0, 1, 2]
            .map((j) => icon("starMedal", undefined, j < scores[i] ? "" : "empty"))
            .join("") +
          "</small>"
        : "";
      const label = [
        t("level") + " " + (i + 1),
        locked ? t("locked") : t("stars") + " " + scores[i],
      ].join(", ");
      const cls = locked ? "" : next === i ? "gold" : "pearl";
      return (
        '<button id="board' +
        i +
        '" data-index="' +
        i +
        '" aria-label="' +
        label +
        '" class="bubbleBtn ' +
        cls +
        '" ' +
        (locked ? "disabled" : "") +
        ">" +
        (locked ? icon("i-lock", "0 0 32 32") : String(i + 1)) +
        rating +
        "</button>"
      );
    })
    .join("");
  $("collection").querySelector("span").textContent = starsWon() + " / " + levels.length * 3;
}

function helpText() {
  $("help").querySelector(".major span").textContent = t(helpFrom === "home" ? "play" : "resume");
}
function resultText() {
  const paused = overlay === "paused",
    win = overlay === "won",
    complete = win && stageIndex === levels.length - 1;
  const key = paused
    ? "paused"
    : complete
      ? "complete"
      : win
        ? score === 3
          ? "perfect"
          : "win"
        : "miss";
  $("resultTitle").textContent = t(key);
  const level = t("level") + " " + (stageIndex + 1);
  const rescued = count(freed) + " / " + current.ducks.length + " " + t("out");
  const stats = t("shots") + " " + (current.par + 2 - left) + " / " + (current.par + 2);
  $("rating").hidden = !win;
  $("rating").innerHTML = win
    ? [0, 1, 2]
        .map((j) => icon("starMedal", undefined, "medal" + (j < score ? "" : " empty")))
        .join("")
    : "";
  $("summary").textContent = complete
    ? t("stars") + " " + starsWon() + " / " + levels.length * 3
    : level + "  ·  " + (win ? stats : rescued);
  const main = paused ? "resume" : complete ? "map" : win ? "next" : "retry";
  const aux = win ? "retry" : "home";
  $("continue").querySelector("span").textContent = t(main);
  $("continue")
    .querySelector("use")
    .setAttribute("href", "#i-" + (complete ? "grid" : paused ? "play" : win ? "next" : "retry"));
  $("aux").setAttribute("aria-label", t(aux));
  $("aux").title = t(aux);
  $("aux")
    .querySelector("use")
    .setAttribute("href", "#i-" + aux);
  $("how").hidden = !paused;
  const map = $("result").querySelector(".launchbar button");
  map.dataset.action = complete ? "home" : "map";
  map.querySelector("use").setAttribute("href", complete ? "#i-home" : "#i-grid");
  map.setAttribute("aria-label", t(complete ? "home" : "map"));
  map.title = t(complete ? "home" : "map");
}

function showResult(state) {
  overlay = state;
  if (state === "won") {
    score = Math.min(3, 1 + left);
    scores[stageIndex] = Math.max(score, scores[stageIndex]);
    save();
  }
  resultText();
  display("result", "continue");
  say($("resultTitle").textContent + (state === "won" ? ", " + t("stars") + " " + score : ""));
}

function updateHud() {
  $("stageNum").textContent = t("level") + " " + (stageIndex + 1);
  $("duckCount").textContent = count(freed) + " / " + current.ducks.length;
  $("shots").innerHTML = icon("shooter", "-25 -25 50 50") + t("shots") + " " + left;
  $("goal").innerHTML = '<span class="word">✦✦✦</span> ' + t("goal") + " " + current.par;
  $("goal").setAttribute("aria-label", t("stars") + " 3 · " + t("shots") + " ≤ " + current.par);
  $("tip").textContent = t(current.hint || "basic");
}

function duckArt(i, x) {
  const outfit = ["", "bow", "sailor", "goggles"][(i + stageIndex) % 4];
  return (
    '<g transform="scale(' +
    (x < 320 ? -1 : 1) +
    ' 1)">' +
    use("duckArt") +
    (outfit ? use(outfit) : "") +
    "</g>"
  );
}
function objects() {
  $("targets").innerHTML = current.ducks
    .map(
      ([x, y], i) =>
        '<g transform="translate(' +
        x +
        " " +
        y +
        ')">' +
        use("halo") +
        use("soapGlass") +
        '<g class="duckFloat" style="animation-delay:-' +
        i * 0.76 +
        's">' +
        duckArt(i, x) +
        "</g></g>",
    )
    .join("");
  targets = Array.from($("targets").children);
  $("fish").innerHTML = current.stars
    .map(
      (pt, i) =>
        '<g transform="' +
        position(pt) +
        " rotate(" +
        (i % 2 ? -8 : 10) +
        ')">' +
        use("starfish") +
        "</g>",
    )
    .join("");
  bumpers = Array.from($("fish").children, (x) => x.firstElementChild);
  $("shells").innerHTML = (current.shells || [])
    .map((pt) => '<g transform="' + position(pt) + '">' + use("warp") + "</g>")
    .join("");
  shells = Array.from($("shells").children, (x) => x.firstElementChild);
}

function start(index) {
  stageIndex = index;
  current = levels[index];
  freed = 0;
  left = current.par + 2;
  angle = current.angle;
  shot = overlay = endTime = null;
  effects = [];
  clock = 0;
  input.className = "";
  $("trails").replaceChildren();
  $("effects").replaceChildren();
  $("tipper").setAttribute("transform", "rotate(0)");
  updateHud();
  objects();
  display("playfield", "aim");
  aim();
  say(t("level") + " " + (index + 1) + ". " + t(current.hint || "basic"));
}
function resume() {
  display("playfield", "aim");
  overlay = null;
  if (!shot && endTime === null) aim();
  requestFrame();
}

actions.home = () => {
  display("home", "play");
};
actions.play = () => start(Math.max(0, nextLevel()));
actions.map = () => {
  fillMap();
  display("map", "board" + Math.max(0, nextLevel()));
};
actions.help = () => {
  helpFrom = scene;
  helpText();
  display("help");
  $("help").querySelector(".major").focus({ preventScroll: true });
};
actions.back = () => (helpFrom === "result" ? display("result", "continue") : actions.home());
actions.go = () => (helpFrom === "result" ? resume() : actions.play());
actions.pause = () => {
  if (scene === "playfield" && endTime === null) showResult("paused");
};
actions.retry = () => start(stageIndex);
actions.aux = () => (overlay === "won" ? actions.retry() : actions.home());
actions.continue = () => {
  if (overlay === "paused") return resume();
  if (overlay === "lost") return actions.retry();
  if (stageIndex === levels.length - 1) return actions.map();
  start(stageIndex + 1);
};

function activate(b) {
  if (!b || b.disabled || b.closest("[hidden]")) return;
  if (b.dataset.language) {
    lang = b.dataset.language;
    translate();
    save();
  } else if (b.dataset.index !== undefined) {
    start(Number(b.dataset.index));
  } else actions[b.dataset.action]?.();
}

// After a fast drag, some touch browsers suppress the next synthesized click.
// A tap ending inside its original button activates it on release. Keep
// native clicks for mouse, keyboard and assistive technology.
let buttonTouch = null,
  lastTap = null;
document.addEventListener("pointerdown", (e) => {
  if (!e.isPrimary || e.pointerType !== "touch") return;
  const button = e.target.closest("button");
  buttonTouch = button ? { button, id: e.pointerId, x: e.clientX, y: e.clientY } : null;
});
document.addEventListener("pointercancel", () => {
  buttonTouch = null;
});
document.addEventListener("pointerup", (e) => {
  if (!buttonTouch || buttonTouch.id !== e.pointerId) return;
  const { button, x, y } = buttonTouch;
  buttonTouch = null;
  if (Math.hypot(x - e.clientX, y - e.clientY) > 16) return;
  if (!button.contains(document.elementFromPoint(e.clientX, e.clientY))) return;
  lastTap = { button, time: performance.now() };
  activate(button);
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (lastTap && b === lastTap.button && e.detail && performance.now() - lastTap.time < 600) return;
  activate(b);
});

function aim(label = false) {
  predicted = Pool.trace(current, angle, freed);
  targets.forEach((node, i) => {
    node.firstElementChild.style.display = predicted.mask & (1 << i) ? "" : "none";
  });
  // Don't show rebounds that would happen after the final rescue.
  const rescue = count(predicted.mask | freed) === current.ducks.length;
  const end = rescue ? predicted.events.filter((e) => e.kind === "pop").at(-1).at : predicted.total;
  const d = predicted.segments
    .filter((s) => s.from < end)
    .map((s) => {
      const distance = Math.min(s.distance, end - s.from);
      return (
        "M" +
        fixed(s.x) +
        " " +
        fixed(s.y) +
        "l" +
        fixed(s.dx * distance) +
        " " +
        fixed(s.dy * distance)
      );
    })
    .join("");
  const dots = (color, width) =>
    '<path class="vector" d="' +
    d +
    '" fill="none" stroke="' +
    color +
    '" stroke-width="' +
    width +
    '" stroke-dasharray=".1 22.9"/>';
  const rebounds = predicted.events
    .filter((e) => e.kind === "bounce" && e.i === "side" && e.at <= end)
    .map(
      (e) =>
        '<circle cx="' +
        e.x +
        '" cy="' +
        fixed(e.y) +
        '" r="8" fill="#fff67d" stroke="#354778" stroke-width="3"/>',
    );
  $("guide").innerHTML =
    dots("#2253a593", 12) + dots(predicted.mask ? "#fffdaa" : "#fff", 7.5) + rebounds.join("");
  $("tipper").setAttribute("transform", "rotate(" + fixed(angle * 0.088) + ")");
  $("missile").setAttribute(
    "transform",
    position(Pool.origin) + " scale(" + (pointer === null ? 1.12 : 1.34) + ")",
  );
  $("missile").style.display = "";
  if (label)
    say(
      Math.round(angle * 10) / 10 +
        " " +
        t("degrees") +
        ". " +
        t("hits") +
        " " +
        count(predicted.mask),
    );
}

function animate(el, cls) {
  el.classList.remove(cls);
  el.getBoundingClientRect();
  el.classList.add(cls);
}
function shoot() {
  if (shot || scene !== "playfield" || endTime !== null || left <= 0) return;
  left--;
  held = null;
  shot = { trace: predicted, at: 0, index: 0 };
  updateHud();
  $("guide").replaceChildren();
  input.classList.add("busy");
  animate($("spring"), "recoil");
  requestFrame();
}

function bounce({ x, y, i, kind }) {
  if (kind === "jump") {
    shells.forEach((s) => animate(s, "jelly"));
    current.shells.forEach(([x, y]) => effects.push({ x, y, time: clock, type: "warp" }));
  } else {
    if (i !== "side") animate(bumpers[i], "jelly");
    effects.push({ x, y, time: clock, type: "ring" });
  }
}
function pop({ i, x, y }) {
  freed |= 1 << i;
  targets[i].style.display = "none";
  effects.push({ x, y, i, time: clock, type: "pop" });
  $("duckCount").textContent = count(freed) + " / " + current.ducks.length;
}
function advanceShot(dt) {
  const { trace } = shot;
  shot.at = motion.matches ? trace.total : shot.at + dt * 1010;
  while (shot.index < trace.events.length && trace.events[shot.index].at <= shot.at) {
    const event = trace.events[shot.index++];
    if (event.kind === "pop") pop(event);
    else bounce(event);
  }
  $("missile").setAttribute(
    "transform",
    position(Pool.at(trace, shot.at)) + " rotate(" + fixed(shot.at * 0.31) + ")",
  );
  if (!motion.matches) {
    let bits = "";
    for (let n = 1; n < 7; n++) {
      if (shot.at < 16 * n) break;
      const [x, y] = Pool.at(trace, shot.at - 16 * n);
      bits +=
        '<circle cx="' +
        fixed(x) +
        '" cy="' +
        fixed(y) +
        '" r="' +
        (11 - n * 1.43) +
        '" fill="#fffbaf" opacity="' +
        fixed(0.98 - n * 0.12) +
        '"/>';
    }
    $("trails").innerHTML = bits;
  }
  const won = count(freed) === current.ducks.length;
  if (won || shot.at >= trace.total) {
    shot = null;
    $("trails").replaceChildren();
    $("missile").style.display = "none";
    if (won || !left) {
      endTime = clock + (motion.matches ? 0.25 : 0.82);
    } else {
      input.classList.remove("busy");
      aim();
      say(
        t("banked") +
          " " +
          count(freed) +
          " / " +
          current.ducks.length +
          ". " +
          t("shots") +
          " " +
          left,
      );
    }
  }
}

function drawEffects() {
  let svg = "";
  const scale = motion.matches ? 3 : 1;
  effects = effects.filter((e) => {
    const elapsed = (clock - e.time) * scale;
    if (e.type !== "pop") {
      const u = elapsed / 0.32;
      if (u >= 1) return false;
      const r = e.type === "warp" ? 36 + u * 40 : 6 + u * 51;
      svg +=
        '<circle cx="' +
        fixed(e.x) +
        '" cy="' +
        fixed(e.y) +
        '" r="' +
        fixed(r) +
        '" fill="none" stroke="#fffed8" stroke-width="5" opacity="' +
        fixed(1 - u) +
        '"/>';
    } else {
      if (elapsed >= 0.7) return false;
      const a = elapsed / 0.53;
      if (a < 1) {
        svg += '<g transform="translate(' + e.x + " " + e.y + ')" opacity="' + fixed(1 - a) + '">';
        svg +=
          '<circle r="' +
          fixed(40 + 37 * a) +
          '" stroke="#eaffff" stroke-width="' +
          fixed(8 - 7 * a) +
          '" fill="none"/>';
        if (!motion.matches)
          for (let i = 0; i < 12; i++) {
            const rot = (Math.PI / 6) * i + 0.7 * e.i,
              d = 37 + (53 + (i % 4) * 13) * (1 - (1 - a) ** 2);
            const x = Math.cos(rot) * d,
              y = Math.sin(rot) * d + 30 * a * a;
            const sprite = i % 3 === 0 ? "starMedal" : "orb";
            svg += use(
              sprite,
              'transform="translate(' +
                fixed(x) +
                " " +
                fixed(y) +
                ") rotate(" +
                fixed(90 * a + i * 110) +
                ") scale(" +
                fixed((i % 3 === 0 ? 0.37 : 0.14) * (1 - a * 0.45)) +
                ')"',
            );
          }
        svg += "</g>";
      }
      const u = elapsed / 0.7;
      const x = e.x + Math.sin(u * 4 + e.i) * 24 * u;
      const y = e.y - 175 * u * u - 61 * u;
      const s = motion.matches ? 1 : 1 + 0.36 * Math.sin(Math.PI * u);
      svg +=
        '<g transform="translate(' +
        fixed(motion.matches ? e.x : x) +
        " " +
        fixed(motion.matches ? e.y : y) +
        ") scale(" +
        fixed(s) +
        ") rotate(" +
        (motion.matches ? 0 : fixed(Math.sin(u * 12) * 12)) +
        ')" opacity="' +
        fixed(Math.min(1, 2.25 - 2.25 * u)) +
        '">' +
        duckArt(e.i, x) +
        "</g>";
    }
    return true;
  });
  $("effects").innerHTML = svg;
}

// Pause via screen transitions. No timers keep running on a hidden board.
function requestFrame() {
  if (!frameNumber) {
    lastTime = performance.now();
    frameNumber = requestAnimationFrame(tick);
  }
}
function tick(now) {
  frameNumber = 0;
  if (scene !== "playfield") return;
  const dt = Math.max(0, Math.min((now - lastTime) / 1000, 0.085));
  lastTime = now;
  clock += dt;
  if (held && !shot && now > held.from + 0.19 * 1000) {
    angle = Pool.clamp(angle + held.dir * dt * (held.fine ? 9 : 61), -Pool.limit, Pool.limit);
    aim();
  }
  if (shot) advanceShot(dt);
  if (effects.length) drawEffects();
  if (endTime !== null && clock >= endTime) {
    showResult(count(freed) === current.ducks.length ? "won" : "lost");
    return;
  }
  if (held || shot || effects.length || endTime !== null) frameNumber = requestAnimationFrame(tick);
}

// Pointer capture allows the player to drag outside the original bubble.
// Dropping below the tusk always cancels a drag without spending a shot.
function point(e) {
  const rect = $("board").getBoundingClientRect();
  const scale = 668 / rect.width;
  return [(e.clientX - rect.left) * scale - 14, (e.clientY - rect.top) * scale - 5];
}
function track(e) {
  const [x, y] = point(e);
  releasing = y > Pool.origin[1] + 10;
  if (pointer !== null) {
    $("tip").textContent = t(releasing ? "cancel" : "drag");
    $("guide").style.opacity = releasing ? 0.2 : 1;
  }
  if (releasing || Math.hypot(x - 320, 600 - y) < 14) return;
  angle = Pool.aim(x, y);
  aim();
}
function abandon() {
  const id = pointer;
  pointer = null;
  input.classList.remove("drawing");
  if (id !== null && input.hasPointerCapture(id)) input.releasePointerCapture(id);
  $("guide").style.opacity = "";
  $("tip").textContent = t(current.hint || "basic");
  if (!shot && endTime === null) aim();
}
input.addEventListener("pointerdown", (e) => {
  if (pointer !== null || shot || endTime !== null || e.button !== 0 || !e.isPrimary) return;
  e.preventDefault();
  held = null;
  pointer = e.pointerId;
  input.setPointerCapture(pointer);
  input.classList.add("drawing");
  track(e);
});
input.addEventListener("pointermove", (e) => {
  if (shot || endTime !== null) return;
  if (pointer === e.pointerId || (pointer === null && e.pointerType === "mouse" && e.buttons === 0))
    track(e);
});
input.addEventListener("pointerup", (e) => {
  if (pointer !== e.pointerId) return;
  track(e);
  abandon();
  if (!releasing) shoot();
});
for (const key of ["pointercancel", "lostpointercapture"])
  input.addEventListener(key, (e) => {
    if (pointer === e.pointerId) abandon();
  });
input.addEventListener("contextmenu", (e) => e.preventDefault());
input.addEventListener("click", (e) => {
  if (e.detail === 0) shoot();
});

document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey) return;
  if (e.key === "Escape" && !e.repeat) {
    if (scene === "playfield") pointer !== null ? abandon() : actions.pause();
    else if (scene === "help") actions.back();
    else if (scene === "map") actions.home();
    else if (scene === "result") overlay === "paused" ? resume() : actions.home();
    return;
  }
  if (scene !== "playfield") {
    if (
      scene === "home" &&
      (e.key === "Enter" || e.code === "Space") &&
      e.target === document.body &&
      !e.repeat
    ) {
      e.preventDefault();
      actions.play();
    }
    return;
  }
  if (e.key.toLowerCase() === "r" && !e.repeat) {
    actions.retry();
    return;
  }
  if (e.key.toLowerCase() === "p" && !e.repeat) {
    actions.pause();
    return;
  }
  if (pointer !== null || endTime !== null || shot) return;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    if (e.repeat) return;
    input.focus({ preventScroll: true });
    held = { from: performance.now(), dir: e.key === "ArrowLeft" ? -1 : 1, fine: e.shiftKey };
    angle = Pool.clamp(angle + held.dir * (held.fine ? 0.25 : 1), -Pool.limit, Pool.limit);
    aim(true);
    requestFrame();
  } else if ((e.code === "Space" || e.key === "Enter") && e.target.tagName !== "BUTTON") {
    e.preventDefault();
    if (!e.repeat) shoot();
  }
});
document.addEventListener("keyup", (e) => {
  if (held && e.key.startsWith("Arrow")) {
    held = null;
    if (!shot) aim(true);
  }
});
window.addEventListener("blur", () => {
  held = null;
  if (pointer !== null) abandon();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && scene === "playfield" && endTime === null) actions.pause();
});
translate();
