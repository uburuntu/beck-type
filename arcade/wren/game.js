"use strict";
const $ = (selector) => document.querySelector(selector);
// The first code solves each clue. Both O alphabets count as letters.
const stops = [
  [
    ["Exactly 3 zeros", "Ровно 3 нуля"],
    ["O0О-700", "ОO0-70O", "0О0-700"],
  ],
  [
    ["Zeros at both ends", "Нули по краям"],
    ["0ОO-О70", "О0O-О70", "0ОO-07О"],
  ],
  [
    ["3 zeros in a row", "3 нуля подряд"],
    ["ОO0-000", "00О-0O0", "0O0-О00"],
  ],
  [
    ["Same halves", "Части равны"],
    ["O00-O00", "00О-O00", "0О0-00O"],
  ],
  [
    ["Mirror code", "Зеркальный код"],
    ["O00-00О", "00О-0O0", "0О0-О00"],
  ],
];
const stations = [
  ["Forest", "Lake", "Pines", "Bridge", "Cliffs", "Port"],
  ["Лес", "Озеро", "Сосны", "Мост", "Скалы", "Порт"],
];
let lang = 0,
  stop,
  score,
  order,
  misses,
  punched;
const t = (en, ru) => (lang ? ru : en);
function deal() {
  order = [...stops[stop][1]];
  for (let i = order.length - 1; i; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  misses = new Set();
  punched = false;
  render();
}
function check(index) {
  if (punched || misses.has(index)) return;
  punched = order[index] === stops[stop][1][0];
  if (punched && !misses.size) score++;
  if (!punched) misses.add(index);
  render();
  (punched ? $("#advance") : $(".pick:enabled")).focus({ preventScroll: true });
}
function render() {
  document.documentElement.lang = t("en", "ru");
  const destination = stop + Number(punched);
  const end = destination === stops.length;
  const route = $("#route");
  route.replaceChildren(
    ...stations[lang].map((name, i) => {
      const item = document.createElement("li");
      const dot = document.createElement("i");
      if (i <= destination) item.className = "arrived";
      if (i === destination) item.setAttribute("aria-current", "step");
      if (i < destination) dot.textContent = "✓";
      item.append(dot, name);
      return item;
    }),
  );
  $("#leg").textContent = end
    ? t("Final stop", "Конечная")
    : t("Stop ", "Станция ") + (stop + 1) + " / " + stops.length;
  $("#clue").textContent = end ? t("Welcome to Port!", "Вы в порту!") : stops[stop][0][lang];
  $("#zero").textContent = t("Zero", "Ноль");
  $("#o").textContent = t("O", "О");
  $("#letter").textContent = t("Letter", "Буква");
  $("#punch").textContent = end
    ? t("First try", "С первой попытки") + "  " + score + " / " + stops.length
    : punched
      ? t("Ticket punched", "Билет пробит")
      : t("Punch the matching ticket", "Пробейте подходящий билет");
  $("#tickets").replaceChildren(
    ...order.map((code, i) => {
      const button = document.createElement("button");
      const hit = punched && code === stops[stop][1][0];
      const missed = misses.has(i);
      const title = t("Ticket", "Билет");
      const stamp = hit ? t("Valid", "Годен") : missed ? t("Void", "Отказ") : "";
      button.className = "pick" + (hit ? " hit" : missed ? " miss" : "");
      button.disabled = punched || missed;
      const spoken = [...code]
        .map((c) => {
          if (c === "O" || c === "О") return t("letter O", "буква О");
          if (c === "-") return t("dash", "тире");
          return c === "0" ? t("zero", "ноль") : c;
        })
        .join(", ");
      button.setAttribute("aria-label", [title + " " + (i + 1), spoken, stamp].join(". "));
      button.innerHTML = `<span class="paper face">
      <span class="label">${title} <b>${i + 1}</b></span>
      <span class="code">${code}</span><span class="stub"></span>
      ${stamp ? '<span class="mark">' + stamp + "</span>" : ""}
    </span>`;
      button.onclick = () => check(i);
      return button;
    }),
  );
  const advance = $("#advance");
  advance.hidden = !punched;
  advance.textContent = end ? t("Play again", "Снова") : t("Next stop", "Дальше") + " →";
  const hints = [
    t("Only zeros have stars inside.", "Звезда есть только у нуля."),
    t("Check the first and last symbols.", "Смотрите на первый и последний знаки."),
    t("The dash breaks a sequence.", "Тире прерывает ряд."),
    t("Read both parts from left to right.", "Читайте обе части слева направо."),
    t("Read inward from both ends.", "Читайте от краёв к центру."),
  ];
  $('[role="status"]').textContent = end
    ? score === stops.length
      ? t("Perfect run!", "Без ошибок!")
      : t("You made it!", "Вы доехали!")
    : punched
      ? t("Next up, ", "Впереди — ") + stations[lang][stop + 1]
      : misses.size
        ? t("Try again. ", "Ещё раз! ") + hints[stop]
        : hints[stop];
  if (end) advance.setAttribute("aria-describedby", "punch");
  else advance.removeAttribute("aria-describedby");
  $("#language").lang = t("ru", "en");
  $("#language span").textContent = t("РУС", "EN");
  $("#language").ariaLabel = t("Перейти на русский", "Switch to English");
  $("#help").ariaLabel = $("#instructions").textContent = t("How to play", "Как играть");
  $(".close").ariaLabel = t("Close", "Закрыть");
  $("#rules").textContent = t(
    "Get the night train to Port. At each stop, punch the ticket that fits the clue. A zero has a star inside. English O and Russian О are both letters.",
    "Доведите ночной поезд до порта. На каждой станции пробейте билет по подсказке. Внутри нуля есть звезда. Английская O и русская О — буквы.",
  );
  $("#keys").textContent = t(
    "Tap a ticket or press 1, 2 or 3. Each first try that’s correct earns one point. Can you get all five?",
    "Нажмите на билет или клавишу 1, 2 или 3. За каждый верный ответ с первой попытки — одно очко. Сможете набрать пять?",
  );
  $("#credits").textContent = t("Font & license", "Шрифт и лицензия");
  $("#source").textContent = t(
    "Wren Express uses the Port Picnic repair of Pixelify Sans by Stefie Justprince. The zero was redrawn twice with Glyphry. The font remains under the SIL OFL 1.1.",
    "Шрифт Wren Express создан на основе Port Picnic, версии Pixelify Sans (Stefie Justprince). Ноль дважды перерисован с помощью Glyphry. Лицензия шрифта — SIL OFL 1.1.",
  );
}
$("#language").onclick = () => {
  lang = 1 - lang;
  render();
};
$("#help").onclick = () => $("dialog").showModal();
$("#advance").onclick = () => {
  if (++stop === stops.length) stop = score = 0;
  deal();
  $(".pick").focus({ preventScroll: true });
};
document.addEventListener("keydown", (event) => {
  if (event.repeat && event.key === "Enter") event.preventDefault();
  if ($("dialog").open || event.altKey || event.ctrlKey || event.metaKey || event.repeat) return;
  if (/^[123]$/.test(event.key)) check(Number(event.key) - 1);
});
stop = score = 0;
deal();
