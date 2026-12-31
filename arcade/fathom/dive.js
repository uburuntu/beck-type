"use strict";
const roster = [
  ["Пузырёкса", "ru", "O01-700"],
  ["Sprigfin", "en", "00101001"],
  ["Mėnulis", "lt", "107-701"],
  ["Їжкавка", "uk", "О01-700"],
  ["Αίθορα", "el", "OO7-501"],
  ["Œpalu", "fr", "O05-078"],
  ["Örblu", "de", "O01-017"],
  ["Оско́лка", "ru", "O04-012"],
  ["Šepril", "cs", "O06-070"],
  ["Листоходка", "ru", "О01-079"],
  ["Gliffin", "en", "O28-017"],
  ["Щебрюль", "ru", "O09-702"],
];
const translations = {
  en: {
    help: "How to play",
    close: "Close",
    license: "Font and credits",
    instructions:
      "Find the pilot whose hull code matches the call above, then signal the fish. Use the arrow keys or tap the arrows to change pilots. Look for the light inside zero and watch for the Latin O or Cyrillic О label. Rescue five fish. Tap a name to edit it.",
    title: "Rescue signal",
    language: "RU",
    switchTo: "Русский",
    name: "Pilot name",
    back: "Previous pilot",
    next: "Next pilot",
    pilot: "Pilot",
    of: "of",
    hull: "Hull code",
    find: "Find hull",
    signal: "Signal",
    proceed: "Next",
    again: "Again",
    miss: "No reply. Try again.",
    saved: "Fish rescued!",
    all: "All five rescued!",
    misses: "Misses",
    latin: "Latin O",
    cyrl: "Cyrillic О",
    symbols: { O: "Latin letter O", О: "Cyrillic letter O", "-": "dash" },
    digits: "zero one two three four five six seven eight nine".split(" "),
  },
  ru: {
    help: "Как играть",
    close: "Закрыть",
    license: "Шрифт и авторы",
    instructions:
      "Найди лодку с кодом из задания и подай сигнал рыбке. Меняй пилотов стрелками на экране или клавиатуре. Внутри нуля светится огонёк. Буквы О различай по подписи «лат.» или «кир.». Спаси пять рыбок. Чтобы изменить имя пилота, нажми на него.",
    title: "Сигнал бедствия",
    language: "EN",
    switchTo: "English",
    name: "Имя пилота",
    back: "Предыдущий пилот",
    next: "Следующий пилот",
    pilot: "Пилот",
    of: "из",
    hull: "Код лодки",
    find: "Найди лодку",
    signal: "Сигнал",
    proceed: "Далее",
    again: "Ещё",
    miss: "Нет ответа. Ещё раз!",
    saved: "Рыбка спасена!",
    all: "Все пять спасены!",
    misses: "Ошибки",
    latin: "лат. O",
    cyrl: "кир. О",
    symbols: { O: "латинская буква о", О: "кириллическая буква о", "-": "дефис" },
    digits: "ноль один два три четыре пять шесть семь восемь девять".split(" "),
  },
};
const el = (id) => document.getElementById(id);
const main = document.querySelector("main");
const person = el("person");
const school = el("school");
const storageKey = "fathom-flora-v1";
let locale = "en";
let i = 0,
  round = 0,
  misses = 0,
  state = "find";
let targets = [2, 4, 3, 1, 9];

// File previews and private browsers may have no persistent storage.
try {
  const saved = JSON.parse(localStorage.getItem(storageKey));
  if (saved?.locale === "ru") locale = "ru";
  roster.forEach((pilot, index) => {
    const name = saved?.names?.[index];
    if (typeof name === "string" && name.length <= person.maxLength) pilot[0] = name;
  });
} catch {}
function save() {
  try {
    localStorage.setItem(storageKey, JSON.stringify({ locale, names: roster.map((p) => p[0]) }));
  } catch {}
}
function fit() {
  person.style.fontSize = "";
  if (person.clientWidth && person.scrollWidth > person.clientWidth) {
    const size =
      (parseFloat(getComputedStyle(person).fontSize) * person.clientWidth) / person.scrollWidth;
    person.style.fontSize = Math.max(14, size - 1) + "px";
  }
}
function speak(code) {
  const t = translations[locale];
  return [...code].map((c) => t.symbols[c] || t.digits[c]).join(" ");
}
// The Latin O and Cyrillic О hulls deliberately share a silhouette.
function scriptHint(code) {
  const t = translations[locale];
  return code.includes("O") ? " · " + t.latin : code.includes("О") ? " · " + t.cyrl : "";
}
function mission() {
  const t = translations[locale];
  const goal = roster[targets[round]][2];
  const rescued = round + Number(state === "saved");
  const done = rescued === targets.length;
  main.dataset.state = done ? "all" : state;
  el("progress").textContent = rescued + " / " + targets.length;
  el("feedback").textContent = done
    ? t.all
    : state === "find"
      ? t.find + scriptHint(goal)
      : t[state];
  el("target").textContent = done ? t.misses + " " + misses : goal;
  el("objective").textContent = done ? el("target").textContent : speak(goal);
  el("signal").textContent = done ? t.again : state === "saved" ? t.proceed : t.signal;
}
function choose(step) {
  i = (i + step + roster.length) % roster.length;
  const [name, lang, code] = roster[i];
  const t = translations[locale];
  person.value = name;
  person.lang = lang;
  el("code").textContent = code;
  el("hull").textContent = t.hull + scriptHint(code);
  el("spoken").textContent = [t.pilot, i + 1, t.of, roster.length, speak(code)].join(" ");
  el("count").textContent = String(i + 1).padStart(2, "0") + " / " + roster.length;
  Array.from(el("markers").children).forEach((b, j) => (b.className = j === i ? "on" : ""));
  el("sub").style.backgroundPosition = ((i % 4) * 100) / 3 + "% " + Math.floor(i / 4) * 50 + "%";
  fit();
  if (step && state === "miss") {
    state = "find";
    mission();
  }
}
function translate() {
  const t = translations[locale];
  document.documentElement.lang = locale;
  document.title = "Fathom Flora · " + t.title;
  el("info").ariaLabel = el("heading").textContent = t.help;
  el("instructions").textContent = t.instructions;
  el("license").textContent = t.license;
  el("close").ariaLabel = t.close;
  el("nameLabel").textContent = t.name;
  el("language").textContent = t.language;
  el("language").lang = locale === "en" ? "ru" : "en";
  el("language").ariaLabel = t.switchTo;
  el("back").ariaLabel = t.back;
  el("next").ariaLabel = t.next;
  choose(0);
  mission();
}
function signal() {
  if (state === "saved") {
    if (++round === targets.length) {
      round = misses = 0;
      const remaining = roster.map((_, n) => n).filter((n) => n !== i);
      targets = targets.map(
        () => remaining.splice(Math.floor(Math.random() * remaining.length), 1)[0],
      );
    }
    state = "find";
  } else if (i === targets[round]) {
    state = "saved";
  } else {
    misses++;
    state = "miss";
  }
  mission();
}
targets.slice(1).forEach(() => school.appendChild(school.firstChild.cloneNode()));
roster.forEach(() => el("markers").appendChild(document.createElement("b")));
person.oninput = () => {
  roster[i][0] = person.value;
  fit();
  save();
};
person.onkeydown = (event) => {
  if (event.key === "Enter" && !event.isComposing) person.blur();
};
el("language").onclick = () => {
  locale = el("language").lang;
  translate();
  save();
};
el("info").onclick = () => el("guide").showModal();
el("signal").onclick = signal;
el("back").onclick = () => choose(-1);
el("next").onclick = () => choose(1);
document.addEventListener("keydown", (event) => {
  if (event.repeat && event.key === "Enter") event.preventDefault();
  if (el("guide").open || event.target === person || event.altKey || event.ctrlKey || event.metaKey)
    return;
  if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    event.preventDefault();
    choose(event.key === "ArrowLeft" ? -1 : 1);
    el("signal").focus({ preventScroll: true });
  } else if (event.key === "Enter" && !event.repeat && event.target === document.body) signal();
});
addEventListener("resize", fit);
translate();
document.fonts.ready.then(fit);
