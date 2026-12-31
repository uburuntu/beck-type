"use strict";

const plates = [
  {
    latin: "Opisthoteuthis californiana", tint: "#ffac78", depth: 500,
    en: {
      name: "Flapjack octopus", short: "Octopus",
      story: "Watch those little fins. This octopus flaps them to hover above the seafloor, then spreads its webbed arms like a parachute."
    },
    ru: {
      name: "Морской блинчик", short: "Осьминог",
      story: "Видите два маленьких плавника? Осьминог машет ими, чтобы зависнуть над дном, а потом раскрывает перепонку между щупальцами, как парашют."
    }
  },
  {
    latin: "Aurelia labiata", tint: "#8cf8eb", depth: 10,
    en: {
      name: "Moon jelly", short: "Moon jelly",
      story: "Follow a ripple along the rim. Each pulse of this jelly’s bell draws tiny plankton toward a fringe of stinging tentacles."
    },
    ru: {
      name: "Лунная медуза", short: "Медуза",
      story: "Посмотрите, как пульсирует купол. С каждым сокращением поток воды несёт планктон к тонкой бахроме стрекательных щупалец."
    }
  },
  {
    latin: "Arothron meleagris", tint: "#ffe36b", depth: 15,
    en: {
      name: "Golden puffer", short: "Puffer",
      story: "When startled, this fish gulps water and swells like a balloon. Its four teeth form a beak strong enough to bite through coral."
    },
    ru: {
      name: "Золотой аротрон", short: "Аротрон",
      story: "При виде хищника аротрон заглатывает воду и раздувается, словно шар. Четыре зуба образуют крепкий клюв, которым он разгрызает кораллы."
    }
  }
];
const words = {
  en: {
    kicker: "Pacific field guide", unit: "m", prev: "Previous", next: "Next", greet: "Wave hello",
    pause: "Pause motion", play: "Resume motion", faceLabel: "Typeface", weightLabel: "Weight",
    sizeLabel: "Size", opticLabel: "Optical size", cv11: "Single-storey", zero: "Slashed zero", tnum: "Tabular"
  },
  ru: {
    kicker: "Тихий океан", unit: "м", prev: "Назад", next: "Вперёд", greet: "Помахать",
    pause: "Остановить движение", play: "Продолжить движение", faceLabel: "Шрифт", weightLabel: "Насыщенность",
    sizeLabel: "Кегль", opticLabel: "Оптика", cv11: "Одноэтажная", zero: "С чертой", tnum: "Табличные"
  }
};

const byId = id => document.getElementById(id);
const root = document.documentElement;
const heading = document.querySelector("h1");
const pressed = (node, on) => node.setAttribute("aria-pressed", String(on));
function label(node, text) {
  node.title = text;
  node.setAttribute("aria-label", text);
}

// Size choices follow the responsive heading. The optical axis is independent of CSS size.
const weights = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"];
weights.forEach((name, i) => {
  const value = (i + 1) * 100;
  byId("weight").add(new Option(name + " " + value, value));
});
byId("weight").value = 900;
byId("weight").onchange = event => root.style.setProperty("--title", event.target.value);
function sizeLabels() {
  const largest = parseFloat(getComputedStyle(heading).fontSize) / byId("size").value;
  for (const option of byId("size").options) {
    option.textContent = Math.round(largest * option.value) + " px";
  }
}
byId("size").onchange = event => {
  root.style.setProperty("--tier", event.target.value);
  sizeLabels();
};
function optical(value) {
  root.style.setProperty("--optic", value);
  pressed(byId("text"), value === 14);
  pressed(byId("display"), value === 32);
}
byId("text").onclick = () => optical(14);
byId("display").onclick = () => optical(32);
optical(32);

const features = { cv11: "--alt", zero: "--zero", tnum: "--tab" };
for (const [id, setting] of Object.entries(features)) {
  const button = byId(id);
  button.onclick = () => {
    const enabled = button.getAttribute("aria-pressed") === "false";
    pressed(button, enabled);
    root.style.setProperty(setting, Number(enabled));
  };
}

let current = 0;
let lang = "en";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let paused = reduced.matches;
let elapsed = 0, previous = 0, greeting = -2, frame;

function draw() {
  const response = Math.max(0, 1 - (elapsed - greeting) / 1.4);
  portrait(byId("animal"), current, elapsed, response);
  byId("animal").style.transform = "translateY(" + Math.round(-6 * Math.sin(elapsed * 2.1)) + "px)";
  water(elapsed);
}
function tick(now) {
  if (now - previous > 65) {
    elapsed += Math.min(100, now - previous) / 1000;
    previous = now;
    draw();
  }
  frame = requestAnimationFrame(tick);
}
function motion() {
  cancelAnimationFrame(frame);
  const button = byId("pause");
  label(button, paused ? words[lang].play : words[lang].pause);
  button.querySelector("path").setAttribute("d", paused ? "M4 2v14l12-7z" : "M4 2h3v14H4zm7 0h3v14h-3z");
  if (!paused) frame = requestAnimationFrame(tick);
}
byId("pause").onclick = () => { paused = !paused; motion(); };
reduced.onchange = event => { paused = event.matches; motion(); };
byId("greet").onclick = () => {
  // In reduced motion mode, a second tap clears the held greeting.
  greeting = paused && elapsed - greeting < 1.4 ? -2 : elapsed;
  draw();
};

const choices = byId("choices");
const twoDigits = n => String(n).padStart(2, "0");
byId("count").lastElementChild.textContent = twoDigits(plates.length);
byId("mobile-clock").textContent = byId("clock").textContent;
function visit(index) {
  current = (index + plates.length) % plates.length;
  const plate = plates[current], data = plate[lang];
  root.style.setProperty("--tint", plate.tint);
  const [top, bottom] = data.name.split(" ");
  heading.firstElementChild.textContent = top;
  heading.lastElementChild.textContent = bottom;
  byId("latin").textContent = plate.latin;
  byId("story").textContent = data.story;
  label(byId("greet"), words[lang].greet + " / " + data.name);
  document.querySelectorAll(".ruler span").forEach((node, i) => {
    node.textContent = i * plate.depth + " " + words[lang].unit;
  });
  byId("count").firstElementChild.textContent = twoDigits(current + 1);
  document.querySelector(".progress i").style.width = (current + 1) * 100 / plates.length + "%";
  Array.from(choices.children).forEach((button, i) => pressed(button, i === current));
  greeting = -2;
  sizeLabels();
  draw();
}

function localize(language) {
  lang = root.lang = language;
  const terms = words[lang];
  for (const id of ["en", "ru"]) pressed(byId(id), lang === id);
  for (const id of ["prev", "next"]) label(byId(id), terms[id]);
  for (const id of ["kicker", "faceLabel", "weightLabel", "sizeLabel", "opticLabel"]) {
    byId(id).textContent = terms[id];
  }
  for (const id of Object.keys(features)) {
    byId(id).lastElementChild.textContent = terms[id];
    label(byId(id), terms[id] + " (" + id + ")");
  }
  document.querySelector("nav").setAttribute("aria-label", terms.kicker);
  document.title = "Nori Aquarium / " + terms.kicker;
  Array.from(choices.children).forEach((button, i) => {
    button.lastElementChild.textContent = plates[i][lang].short;
    label(button, plates[i][lang].name);
  });
  motion();
  visit(current);
}

plates.forEach((plate, i) => {
  const button = document.createElement("button");
  const thumbnail = document.createElement("canvas");
  thumbnail.width = 144;
  thumbnail.height = 112;
  thumbnail.setAttribute("aria-hidden", "true");
  portrait(thumbnail, i, 0);
  button.append(thumbnail, document.createElement("span"));
  button.onclick = () => visit(i);
  choices.appendChild(button);
});
byId("en").onclick = () => localize("en");
byId("ru").onclick = () => localize("ru");
byId("prev").onclick = () => visit(current - 1);
byId("next").onclick = () => visit(current + 1);
document.addEventListener("keydown", event => {
  if (event.target.tagName === "SELECT" || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
  event.preventDefault();
  visit(current + (event.key === "ArrowLeft" ? -1 : 1));
  if (choices.contains(event.target)) choices.children[current].focus();
});

function resize() {
  sea.width = Math.round(sea.clientWidth / 3);
  sea.height = Math.round(sea.clientHeight / 3);
  draw();
  sizeLabels();
}
localize(lang);
new ResizeObserver(resize).observe(byId("museum"));
document.fonts.ready.then(resize);
