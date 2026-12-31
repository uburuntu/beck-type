// Pine Post. Read a road and a house number, then choose the route covering both.
const byId = (id) => document.getElementById(id);
const buttons = [...document.querySelectorAll(".route")];
const roads = [
  ["Moss Lane", "Улица Мха"],
  ["Oak Hill", "У дуба"],
  ["Fir Grove", "Еловый Бор"],
  ["Birch Way", "Берёзки"],
  ["Leaf Road", "Листопад"],
  ["Nest Road", "У Гнезда"],
  ["Brook Way", "У Ручья"],
  ["Pine Lane", "У Сосны"],
  ["Clover Way", "Клевер"],
];
const patrons = [
  ["Pip Willow", "Пик Ивушкин"],
  ["Juniper", "Ягодка"],
  ["Rye", "Рыжик"],
  ["Fern", "Ёлочка"],
  ["Dot Hazel", "Нюша"],
  ["Nell", "Нелли"],
  ["Linden", "Липка"],
  ["Pea", "Горошек"],
  ["Berry", "Земляника"],
  ["Lily", "Лилия"],
  ["Poppy", "Маковка"],
  ["Patch", "Заплатка"],
];
const strings = {
  title: ["PINE POST", "ПОЧТА"],
  language: ["РУС", "EN"],
  languageLabel: ["Русский", "English"],
  parcel: ["PARCEL", "ПОСЫЛКА"],
  letter: ["LETTER", "ПИСЬМО"],
  match: ["Match road and house number", "Найди улицу и номер дома"],
  number: ["Check the house number", "Проверь номер дома"],
  road: ["Check the road name", "Проверь название улицы"],
  sent: ["Delivered!", "Доставлено!"],
  star: ["Delivered!  +1 star", "Доставлено!  +1 звезда"],
  complete: ["All delivered!", "Всё дошло!"],
  summary: ["12 deliveries", "12 доставок"],
  perfect: ["Perfect round!", "Все с первой попытки!"],
  finish: ["A first try earns a star", "С первой попытки +1 звезда"],
  again: ["Play again", "Ещё раз"],
  points: ["Stars", "Звёзды"],
  count: ["Mail", "Почта"],
  options: ["Delivery routes", "Маршруты"],
  done: ["DONE", "ГОТОВО"],
};
let locale = 0;
const t = (id) => strings[id][locale];
const two = (n) => String(n).padStart(2, "0");
const random = (n) => Math.floor(Math.random() * n);
function shuffle(items) {
  for (let i = items.length - 1; i > 0; --i) {
    const j = random(i + 1);
    [items[i], items[j]] = [items[j], items[i]];
  }
  return items;
}
function deck(first) {
  const houses = [2, 16, 10, 11, 22, 9, 30, 21, 31, 39, 40, 18];
  const order = patrons.map((_, i) => i);
  if (!first) shuffle(order);
  return order.map((id, i) => {
    const street = first && !i ? 0 : random(roads.length);
    const house = first ? houses[i] : 1 + random(40);
    const band = Math.floor((house - 1) / 10);
    const wrongStreet = (street + 1 + random(roads.length - 1)) % roads.length;
    const wrongBand = band === 0 ? 1 : band === 3 ? 2 : band + (random(2) ? 1 : -1);
    const choices =
      first && i === 0
        ? [
            { street, band: wrongBand },
            { street, band },
            { street: 7, band },
          ]
        : shuffle([
            { street, band },
            { street, band: wrongBand },
            { street: wrongStreet, band },
          ]);
    return { id, street, house, band, choices };
  });
}
let cards = deck(true);
let current = 0,
  score = 0,
  feedback = "match",
  locked = false;
const mistakes = new Set();
function render() {
  const end = current === cards.length;
  const letter = byId("flight");
  letter.hidden = end || (locked && !letter.getAnimations?.().length);
  document.documentElement.lang = locale ? "ru" : "en";
  document.title = byId("shop").textContent = t("title");
  byId("lang").textContent = t("language");
  byId("lang").setAttribute("aria-label", t("languageLabel"));
  byId("lang").lang = locale ? "en" : "ru";
  byId("counter").textContent = two(Math.min(current + 1, cards.length)) + "/" + cards.length;
  byId("score").textContent = two(score);
  byId("counter").parentElement.setAttribute(
    "aria-label",
    t("count") + " " + byId("counter").textContent,
  );
  byId("score").parentElement.setAttribute("aria-label", t("points") + " " + score);
  byId("routes").hidden = end;
  byId("routes").setAttribute("aria-label", t("options"));
  byId("again").hidden = !end;
  byId("again").textContent = t("again");
  const message = byId("prompt");
  message.className = "";
  if (end) {
    byId("name").textContent = t("complete");
    byId("address").textContent = t("summary") + " / " + t("points") + " " + score;
    byId("piece").textContent = t("done");
    byId("serial").textContent = score + "/" + cards.length;
    message.textContent = t(score === cards.length ? "perfect" : "finish");
    message.className = "good";
    return;
  }
  const card = cards[current];
  byId("name").textContent = patrons[card.id][locale];
  byId("address").textContent = roads[card.street][locale] + " " + card.house;
  byId("piece").textContent = t(card.id % 2 ? "letter" : "parcel");
  byId("serial").textContent = "#" + two(current + 1);
  message.textContent = t(feedback);
  message.className = locked ? "good" : mistakes.size ? "bad" : "";
  card.choices.forEach(({ street, band }, index) => {
    const button = buttons[index];
    const road = roads[street][locale];
    const range = band * 10 + 1 + " - " + (band * 10 + 10);
    button.querySelector(".road").textContent = road;
    button.querySelector(".range").textContent = range;
    button.setAttribute("aria-label", index + 1 + "  " + road + "  " + range);
    button.setAttribute("aria-disabled", String(locked || mistakes.has(index)));
    button.classList.toggle("miss", mistakes.has(index));
    button.classList.toggle("hit", locked && street === card.street && band === card.band);
  });
}
function fly() {
  const letter = byId("flight");
  letter.hidden = false;
  const keyframes = [
    [0, 0, 1],
    [15, -29, 1],
    [39, -47, 1],
    [55, -33, 1],
    [55, -33, 0],
  ];
  const moving = letter.animate(
    keyframes.map(([x, y, opacity]) => ({
      transform: "translate(calc(" + x + " * var(--art)), calc(" + y + " * var(--art)))",
      opacity,
    })),
    { duration: 540, easing: "steps(18)" },
  );
  moving.onfinish = () => {
    letter.hidden = locked || current === cards.length;
  };
  if (!mistakes.size) {
    byId("star").animate(
      [
        { transform: "scale(1)" },
        { transform: "scale(1.5) rotate(15deg)" },
        { transform: "scale(1)" },
      ],
      { duration: 350, easing: "steps(9)" },
    );
  }
}
function choose(index) {
  if (locked || current === cards.length || mistakes.has(index)) return;
  const card = cards[current];
  const choice = card.choices[index];
  if (choice.street !== card.street || choice.band !== card.band) {
    mistakes.add(index);
    feedback = choice.street !== card.street ? "road" : "number";
    render();
    return;
  }
  locked = true;
  if (!mistakes.size) score++;
  feedback = mistakes.size ? "sent" : "star";
  render();
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduced && byId("flight").animate) fly();
  setTimeout(
    () => {
      current++;
      locked = false;
      mistakes.clear();
      feedback = "match";
      const focusMoved = buttons.includes(document.activeElement);
      render();
      if (focusMoved && current === cards.length) byId("again").focus({ preventScroll: true });
    },
    reduced ? 360 : 720,
  );
}
function replay() {
  if (current !== cards.length) return;
  const focusMoved = document.activeElement === byId("again");
  cards = deck(false);
  current = score = 0;
  feedback = "match";
  render();
  if (focusMoved) buttons[0].focus({ preventScroll: true });
}
byId("lang").addEventListener("click", () => {
  locale = 1 - locale;
  render();
});
byId("again").addEventListener("click", replay);
buttons.forEach((button, index) => button.addEventListener("click", () => choose(index)));
document.addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  if (event.repeat) {
    // Holding Enter must not answer the next card automatically.
    if (event.key === "Enter" || event.key === " ") event.preventDefault();
    return;
  }
  if (event.code === "KeyL") byId("lang").click();
  if (event.code === "KeyR") replay();
  if (/^[123]$/.test(event.key)) choose(Number(event.key) - 1);
  if (!event.key.startsWith("Arrow") || current === cards.length) return;
  const reverse = event.key === "ArrowLeft" || event.key === "ArrowUp";
  const at = buttons.indexOf(document.activeElement);
  const next = at < 0 ? (reverse ? 2 : 0) : (at + (reverse ? 2 : 1)) % buttons.length;
  event.preventDefault();
  buttons[next].focus();
});
function resize() {
  const portrait = matchMedia(
    "(max-width: 831px) and (min-height: 420px) and (orientation: portrait)",
  ).matches;
  // Reserve at least 44 CSS pixels per route, even with a short viewport.
  const fitted = Math.min(innerWidth / 416, innerHeight / 315, (innerHeight - 44) / 271);
  const wideUnit = fitted < 1.25 ? fitted : Math.floor(fitted * 4) / 4;
  // Tall phones have larger targets and a deeper letter panel.
  const width = Math.min(
    innerWidth,
    innerHeight * (innerHeight >= 700 ? 0.6 : 0.65),
    (innerHeight - 3 * 44) / 1.1,
  );
  const art = portrait ? width / 416 : wideUnit;
  const unit = portrait ? width / 226 : wideUnit;
  document.documentElement.style.setProperty("--u", unit + "px");
  document.documentElement.style.setProperty("--art", art + "px");
}
paintForest();
addEventListener("resize", resize);
resize();
render();
