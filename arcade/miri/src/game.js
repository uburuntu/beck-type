// One course, three moonlit valleys. The input affects take-off and airtime.
const copy = {
  en: {
    title: "Miri!",
    sub: "Moonlight Run",
    best: "Best",
    start: "Let’s ride!",
    collect: "Catch flakes",
    avoid: "Jump the logs",
    tap: "Tap or press Space • Hold to jump higher",
    jump: "Jump!",
    hold: "Hold to jump higher",
    pause: "Pause",
    paused: "A little rest",
    home: "Home",
    retry: "Restart",
    resume: "Keep riding",
    won: "Made it home!",
    lost: "Tumble!",
    again: "Ride again",
    about: "About",
    close: "Got it",
    help: "Tap or press Space to jump. Hold for a higher arc. Catch three flakes in a row to grow your bonus.",
    privacy: "Your best score stays on this device.",
    newBest: "New best!",
    ouch: "Oops!",
    combo: "Flurry!",
    perfect: "All flakes!",
    flakes: "Flakes",
    done: "Trail",
  },
  ru: {
    title: "Мири!",
    sub: "Лунная горка",
    best: "Рекорд",
    start: "Поехали!",
    collect: "Лови снежинки",
    avoid: "Прыгай через пни",
    tap: "Касание или пробел • Держи для прыжка выше",
    jump: "Прыжок!",
    hold: "Держи для высокого прыжка",
    pause: "Пауза",
    paused: "Передышка",
    home: "Меню",
    retry: "Сначала",
    resume: "Едем дальше",
    won: "Уже дома!",
    lost: "В сугробе!",
    again: "Ещё раз",
    about: "Об игре",
    close: "Хорошо",
    help: "Коснись экрана или нажми пробел. Держи дольше для высокого прыжка. Три снежинки подряд умножат очки.",
    privacy: "Твой рекорд хранится на этом устройстве.",
    newBest: "Новый рекорд!",
    ouch: "Ой!",
    combo: "Метель!",
    perfect: "Все снежинки!",
    flakes: "Снежинки",
    done: "Путь",
  },
};

let language = document.documentElement.lang,
  mode = "home",
  run,
  best = 0,
  clock = 0;
const tr = (key) => copy[language][key];
const digits = (n) => String(Math.min(999999, Math.floor(n))).padStart(6, "0");
const courseLength = 14300,
  physicsStep = 1 / 120;
const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
const terrain = (x) => 22 * Math.sin(x / 258) + 13 * Math.sin(x / 143 + 2) + 5 * Math.sin(x / 93);
const slope = (x) => (terrain(x + 1) - terrain(x - 1)) * 0.5;
const held = new Set();
const playerSize = 121;
const bonus = () => Math.min(5, 1 + Math.floor(run.streak / 3));
const score = () => Math.floor(run.x * 0.1) + run.points;
try {
  best = Number(localStorage.getItem("miriMoonBest")) || 0;
} catch {}

function course() {
  const flakes = [],
    logs = [];
  function cluster(x, high, spread = 79) {
    for (let i = -1; i <= 1; i++)
      flakes.push({ x: x + i * spread, height: high ? (i === 0 ? 201 : 162) : 58, hit: false });
    if (high) logs.push({ x, hit: false, height: 42 });
  }
  cluster(428, false);
  let distance = 1130;
  for (let i = 0; i < 22; i++) {
    cluster(distance, ![3, 8, 13, 18].includes(i), i < 8 ? 75 : 87);
    distance += [685, 594, 520, 550, 635, 537, 655][i % 7];
  }
  return { flakes, logs };
}

function start() {
  run = {
    ...course(),
    x: 0,
    speed: 287,
    y: terrain(0),
    vy: 0,
    time: 0,
    air: false,
    angle: slope(0),
    jump: 0,
    buffer: 0,
    bounce: 0,
    hearts: 3,
    collected: 0,
    points: 0,
    streak: 0,
    particles: [],
    labels: [],
    flash: 0,
    newBest: false,
  };
  setMode("run");
  updateHud();
}
function finish(won) {
  run.newBest = score() > best;
  if (run.newBest) {
    best = score();
    try {
      localStorage.setItem("miriMoonBest", String(best));
    } catch {}
  }
  setMode(won ? "won" : "lost");
}

function setMode(value) {
  mode = value;
  repaint = true;
  $("game").dataset.mode = mode;
  held.clear();
  if (run) run.buffer = 0;
  document.activeElement?.blur();
  localize();
}
function localize() {
  repaint = true;
  document.documentElement.lang = language;
  document.title = tr("title") + " " + tr("sub");
  document.querySelectorAll("[data-i]").forEach((el) => (el.textContent = tr(el.dataset.i)));
  document
    .querySelectorAll("[data-label]")
    .forEach((el) => el.setAttribute("aria-label", tr(el.dataset.label)));
  $("lang").setAttribute("aria-label", language === "en" ? "Русский" : "English");
  $("record").textContent = digits(best);
  $("coach").firstElementChild.textContent = tr(portrait ? "hold" : "tap");
  $("heading").textContent = tr(mode === "info" ? "about" : mode) || "";
  $("again").textContent = tr(mode === "paused" ? "resume" : mode === "info" ? "close" : "again");
  $("help").textContent = tr("help");
  if (mode === "lost" || mode === "won") {
    $("final").textContent = digits(score());
    $("earned").textContent = tr("flakes") + " " + run.collected + "/" + run.flakes.length;
    $("comment").textContent =
      run.collected === run.flakes.length
        ? tr("perfect")
        : run.newBest
          ? tr("newBest")
          : tr("done") + " " + Math.floor((run.x / courseLength) * 100) + "%";
  }
  $("status").textContent =
    mode === "home"
      ? document.title
      : mode === "run"
        ? tr("tap")
        : $("heading").textContent +
          " " +
          (mode === "lost" || mode === "won" ? digits(score()) : "");
}

function updateHud() {
  $("jump").classList.toggle("held", held.size > 0);
  $("score").textContent = digits(score());
  $("count").textContent = run.collected + "/" + run.flakes.length;
  $("multiplier").textContent = "x" + bonus();
  $("fill").style.transform = "scaleX(" + run.x / courseLength + ")";
  Array.from($("hearts").children).forEach((el, i) =>
    el.classList.toggle("empty", i >= run.hearts),
  );
  $("coach").classList.toggle("quiet", run.x > 1110);
}

function burst(x, y, n, color) {
  for (let i = 0; i < n; i++) {
    const a = noise(run.time + i) * TAU,
      speed = 60 + noise(33 + i) * 170;
    run.particles.push({
      x,
      y,
      vx: Math.cos(a) * speed + 35,
      vy: Math.sin(a) * speed - 122,
      life: 0.48,
      color,
    });
  }
}
function label(text, x, y) {
  run.labels = [{ text, x, y: Math.min(y - 40, run.y - 155), life: 0.75 }];
}
function jump() {
  run.buffer = 0;
  run.air = true;
  run.jump = 0;
  run.vy = -449 + slope(run.x) * run.speed;
  run.bounce = -0.8;
  burst(run.x - 32, run.y - 6, 8, "#fff9e6");
}
function advance(dt) {
  const p = run;
  p.time += dt;
  p.speed = clamp(p.speed + (9 + 94 * slope(p.x)) * dt, 287, 412);
  if (!p.air && p.buffer > 0) jump();
  p.buffer = Math.max(0, p.buffer - dt);
  p.x = Math.min(courseLength, p.x + p.speed * dt);
  p.bounce *= Math.exp(-dt * 9);
  p.flash = Math.max(0, p.flash - dt);
  const floor = terrain(p.x);
  if (p.air) {
    p.jump += dt;
    // Releasing the key restores full gravity. Landing can buffer one jump.
    const g = held.size && p.jump < 0.24 && p.vy < 0 ? 342 : 1280;
    p.y += p.vy * dt + (g * dt * dt) / 2;
    p.vy += g * dt;
    if (p.y >= floor && p.vy > 0) {
      p.air = false;
      p.bounce = clamp(p.vy / 430, 0, 1.3);
      burst(p.x, p.y, 12, "#ffffff");
    }
  }
  if (!p.air) p.y = floor;
  const pitch = p.air ? clamp(p.vy * 0.00086, -0.32, 0.26) : Math.atan(slope(p.x));
  p.angle += (pitch - p.angle) * (1 - Math.exp(-15 * dt));
  for (const f of p.flakes) {
    const dx = f.x - p.x;
    if (f.hit || Math.abs(dx) > 125) continue;
    const y = terrain(f.x) - f.height;
    if (Math.hypot(dx, (y - p.y + 62) * 0.8) < 57) {
      f.hit = true;
      const n = bonus(),
        points = 50 * n;
      p.points += points;
      p.collected++;
      p.streak++;
      burst(f.x, y, 12, "#ffdb56");
      if (p.streak % 3 === 0) label(tr("combo") + " x" + bonus(), f.x, y - 36);
      else label("+" + points, f.x, y - 24);
    } else if (dx < -64) {
      f.hit = true;
      p.streak = 0;
    }
  }
  for (const hazard of p.logs) {
    const dx = hazard.x - p.x;
    if (hazard.hit || dx > 40 || dx < -34) continue;
    const top = terrain(hazard.x) - hazard.height;
    if (p.y + dx * p.angle > top + 5) {
      hazard.hit = true;
      p.streak = 0;
      p.hearts--;
      p.flash = 0.7;
      label(tr("ouch"), p.x, p.y - 168);
      burst(hazard.x, top, 22, "#ff9965");
      p.air = true;
      p.jump = 0.3;
      p.vy = -287;
      p.speed = Math.max(287, p.speed * 0.9);
      if (!p.hearts) {
        finish(false);
        return;
      }
    }
  }
  for (const b of p.particles) {
    b.x += b.vx * dt;
    b.y += b.vy * dt;
    b.vy += 640 * dt;
    b.life -= dt;
  }
  p.particles = p.particles.filter((b) => b.life > 0);
  for (const l of p.labels) {
    l.y -= 94 * dt;
    l.life -= dt;
  }
  p.labels = p.labels.filter((l) => l.life > 0);
  if (p.x >= courseLength) {
    p.points += p.hearts * 500;
    finish(true);
  }
}

function activate() {
  if (mode === "home" || mode === "lost" || mode === "won") start();
  else if (mode === "paused") setMode("run");
  else if (mode === "info") setMode("home");
}
function pause() {
  if (mode === "run") setMode("paused");
  else if (mode === "paused") setMode("run");
  else if (mode === "info") setMode("home");
}
$("start").onclick = $("again").onclick = activate;
$("jump").onclick = (event) => {
  if (!event.detail && mode === "run") run.buffer = 0.123;
};
$("retry").onclick = start;
$("info").onclick = () => setMode("info");
$("home").onclick = () => setMode("home");
$("pause").onclick = pause;
$("lang").onclick = () => {
  language = language === "en" ? "ru" : "en";
  localize();
};
function press(id) {
  if (!held.size) run.buffer = 0.123;
  held.add(id);
}
window.addEventListener("keydown", (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.repeat) return;
  const key = e.code;
  if (key === "Escape" || key === "KeyP") {
    pause();
    return;
  }
  if (key === "KeyR" && ["paused", "won", "lost"].includes(mode)) {
    start();
    return;
  }
  if (e.target.closest?.("button") && e.target !== $("jump") && ["Space", "Enter"].includes(key))
    return;
  if (!["Enter", "Space", "ArrowUp", "KeyW"].includes(key)) return;
  e.preventDefault();
  if (mode === "run") press(key);
  else activate();
});
window.addEventListener("keyup", (e) => held.delete(e.code));
$("game").addEventListener("pointerdown", (e) => {
  if (mode !== "run" || e.button !== 0) return;
  const button = e.target.closest("button");
  if (button && button !== $("jump")) return;
  e.preventDefault();
  $("game").setPointerCapture(e.pointerId);
  press(e.pointerId);
});
for (const event of ["pointerup", "pointercancel", "lostpointercapture"])
  window.addEventListener(event, (e) => held.delete(e.pointerId));
window.addEventListener("blur", () => {
  if (mode === "run") pause();
});
document.fonts.ready.then(() => {
  repaint = true;
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && mode === "run") pause();
});
window.addEventListener("resize", () => {
  resize();
  localize();
});

let previous = 0,
  carry = 0,
  repaint = true;
function frame(now) {
  const dt = previous ? clamp((now - previous) * 0.001, 0, 0.085) : 0;
  previous = now;
  const home = mode === "home" || mode === "info";
  if (mode === "run") {
    carry += dt;
    while (carry >= physicsStep && mode === "run") {
      advance(physicsStep);
      carry -= physicsStep;
    }
    updateHud();
  } else carry = 0;
  if (!repaint && mode !== "run" && (mode !== "home" || motion.matches)) {
    requestAnimationFrame(frame);
    return;
  }
  repaint = false;
  if (home) {
    if (!motion.matches) clock += dt;
    homeScene(clock);
  } else raceScene(run);
  ctx.fillStyle = texture;
  ctx.fillRect(0, 0, W, H);
  requestAnimationFrame(frame);
}
resize();
localize();
requestAnimationFrame(frame);
