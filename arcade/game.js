"use strict";
const $ = (s) => document.querySelector(s);
const canvas = $("canvas"),
  ctx = canvas.getContext("2d");
function rect(x, y, w, h, color) {
  ctx.fillStyle = color;
  ctx.fillRect(Math.round(x), Math.round(y), w, h);
}
function oval(x, y, w, h, color) {
  for (let i = -h; i <= h; i++) {
    const half = Math.round(w * Math.sqrt(1 - (i / (h + 0.25)) ** 2));
    rect(x - half, y + i, 2 * half + 1, 1, color);
  }
}
const palette = {
  x: "#482637",
  r: "#ed5335",
  o: "#ff943d",
  e: "#fff5cd",
  b: "#a23e32",
  g: "#287549",
  l: "#a9da42",
};
function stamp(x, y, rows, flip = false) {
  rows.forEach((line, j) =>
    [...line].forEach((p, i) => {
      if (p !== ".")
        rect(x + (flip ? line.length - 1 - i : i), y + j, 1, 1, palette[p]);
    }),
  );
}
const fox = [
  "........xx.......xx.",
  ".......xrrx.....xrx.",
  ".......xrox.xxx.oxx.",
  ".......xroooooooorx.",
  "........xooooooooox.",
  ".xx....xroooooxooxo.",
  "xeeex..xroooooxooxo.",
  "xeoeox.xroooeeeeeexx",
  ".xooorx.xreeeeeeexx.",
  ".xroorrxxrroeeeex...",
  "..xbrrrxrooooeex....",
  "...xbbbxrroooexx....",
  "....xxxxbrrxrrex....",
  ".......xxxx.xxxx....",
];
const apple = [
  "....xggg.",
  "...gxgl..",
  "..rrxrr..",
  ".rerrrrr.",
  ".rerrrrr.",
  ".rrrrrrb.",
  ".brrrrrb.",
  "..bbrbb..",
];
function orchard() {
  let seed = 151;
  function rnd(n) {
    seed = (seed * 16807) % 2147483647;
    return seed % n;
  }
  for (let y = 0; y < 105; y++) {
    const p = y / 104;
    rect(0, y, 320, 1, `rgb(${91 + p * 153},${195 + p * 54},${230 - p * 45})`);
  }
  oval(235, 33, 18, 18, "#ffe696");
  oval(235, 33, 16, 16, "#fff5b5");
  for (const [x, y, w] of [
    [62, 27, 9],
    [11, 48, 19],
    [253, 40, 10],
    [201, 60, 8],
    [302, 23, 8],
    [100, 57, 6],
  ]) {
    for (const [dy, color] of [
      [3, "#b5e3e0"],
      [0, "#fffada"],
    ]) {
      for (const [dx, r] of [
        [-1, 0.6],
        [0, 1],
        [0.8, 0.64],
        [1.5, 0.32],
      ]) {
        oval(
          x + w * dx,
          y + dy,
          Math.floor(w * r),
          Math.ceil(w * r * 0.8),
          color,
        );
      }
      rect(x - w * 2, y + dy, w * 4, 3, color);
    }
  }
  for (const [y, fill, light] of [
    [85, "#7bbabe", "#b8daca"],
    [98, "#489d8d", "#86c78c"],
    [110, "#439775", "#bddb62"],
  ]) {
    for (let i = -25; i < 365; i += 32) {
      const h = 8 + rnd(19);
      oval(i, y, 32, h, light);
      oval(i + 4, y + 4, 31, h, fill);
    }
  }
  rect(0, 96, 320, 30, "#80c966");
  for (let i = 0; i < 200; i++)
    rect(rnd(320), rnd(25) + 97, rnd(9) + 1, 1, i % 3 ? "#a9da59" : "#68af57");
  for (const [x, y] of [
    [-2, 55],
    [49, 71],
    [22, 50],
    [278, 65],
    [313, 50],
  ]) {
    rect(x - 6, y, 12, 114 - y, "#533042");
    rect(x - 4, y, 6, 114 - y, "#a84b36");
    rect(x - 4, y, 2, 114 - y, "#da7737");
    for (const d of [-1, 1])
      for (let i = 0; i < 15; i++)
        rect(x - 2 + i * d, y + 35 - i, 5, 5, "#713739");
    for (const [dx, dy, r] of [
      [0, 15, 25],
      [-18, 18, 15],
      [19, 16, 16],
      [0, 0, 21],
      [-10, -6, 13],
      [9, -5, 14],
    ]) {
      for (const [a, c] of [
        [4, "#165953"],
        [0, "#22885a"],
        [-4, "#5abd4d"],
        [-6, "#acd942"],
      ]) {
        oval(x + dx, y + dy + a, r + a, Math.floor((r + a) * 0.77), c);
      }
    }
    for (let i = 0; i < 60; i++) {
      const dx = rnd(46) - 23;
      rect(
        x + dx,
        y - 9 + rnd(28) + Math.floor(Math.abs(dx) / 3),
        1 + rnd(3),
        2,
        i % 2 ? "#71c849" : "#dbe848",
      );
    }
    for (const [dx, dy] of [
      [0, -8],
      [-13, 4],
      [11, 6],
      [21, 16],
      [-23, 17],
      [-5, 17],
    ])
      stamp(x + dx - 4, y + dy, apple);
  }
  for (let i = 0; i < 320; i += 6) {
    if (i < 86 || i > 225) {
      const y = 114 - rnd(12);
      oval(i, y, 9, 9, "#136055");
      oval(i - 1, y, 8, 7, "#239553");
      oval(i - 2, y - 3, 6, 3, "#89ca37");
    }
  }
  rect(0, 123, 320, 21, "#733b3d");
  for (let x = 0; x < 320; x += 4) {
    const h = rnd(6);
    rect(x, 122, 4, h + 7, "#c76a39");
    rect(x, 120, 4, h + 6, "#583a36");
    rect(x, 118, 4, h + 4, "#439745");
    rect(x, 117, 4, 4, "#9ada3d");
    rect(x, 116, 4, 2, "#e2ed64");
    rect(x, 135 + rnd(7), 3, 2, "#a25135");
    if (rnd(3) === 0) {
      rect(x, 112, 1, 4, "#3d7a42");
      rect(x - 1, 110, 3, 3, rnd(2) ? "#fffacc" : "#ff9760");
      rect(x, 111, 1, 1, "#ffcc38");
    }
  }
}
orchard();
const scenery = ctx.getImageData(0, 0, 320, 144);
let x = 157,
  flip = false,
  fruit = 182,
  y = 80,
  run = false,
  target,
  tick = 0;
function draw() {
  ctx.putImageData(scenery, 0, 0);
  oval(x, 117, 11, 1, "#658331");
  stamp(x - 10, 103 - (run && target && tick % 14 < 7 ? 2 : 0), fox, flip);
  stamp(fruit - 4, y, apple);
}
draw();

function update() {
  const player = $("#name").value;
  $("#player").textContent = player;
  $("#digits").value = $("#digits")
    .value.replace(/[^0-9]/g, "")
    .slice(0, 6);
  const family = $("#face").value;
  const size = $("[aria-pressed=true]").dataset.size;
  $("#score").replaceChildren(
    ...[...$("#digits").value.padStart(6, "0")].map((n, i) => {
      const slot = document.createElement("span");
      slot.textContent = n;
      // Pin the visible score edges without changing Port's narrow 1.
      if ((family === "port" || family === "base") && n === "1") {
        const inset = size === "16" ? [-2, 1] : [-3, 3];
        if (i === 0 || i === 5) {
          slot.style.position = "relative";
          slot.style.left = inset[i === 0 ? 0 : 1] + "px";
        }
      }
      return slot;
    }),
  );
  document.body.style.setProperty("--family", family);
  document.body.style.setProperty("--scale", size + "px");
  $("#caption").textContent =
    $("#face").selectedOptions[0].text + " · " + size + " px";
  const notes = [];
  if (family === "base")
    notes.push(
      "Pixelify Sans lacks О and П. The browser will substitute another face.",
    );
  if (/[^а-яёa-z0-9 !:\-]/iu.test(player.normalize("NFC")))
    notes.push("Outside the tested alphabet. Check for fallback.");
  if ($("#player").scrollWidth > $("#player").clientWidth)
    notes.push("Name shortened on screen. The input keeps the full spelling.");
  $("#notice").textContent = notes.join(" ");
}
for (const id of ["#name", "#digits", "#face"]) $(id).oninput = update;
for (const b of document.querySelectorAll(".scale button"))
  b.onclick = () => {
    $("[aria-pressed=true]").setAttribute("aria-pressed", "false");
    b.setAttribute("aria-pressed", "true");
    update();
  };
for (const b of document.querySelectorAll(".presets button"))
  b.onclick = () => {
    $("#digits").value = b.textContent;
    update();
  };
update();
document.fonts.onloadingdone = update;
document.fonts.onloadingerror = () =>
  ($("#notice").textContent = "Font unavailable. Check the TTF files.");
window.onresize = update;
function toggle() {
  run = !run;
  $("#start").textContent = run ? "Pause" : "Play";
  $(".title").hidden = run;
  if (run) requestAnimationFrame(frame);
}
$("#start").onclick = toggle;
for (const [id, direction] of [
  ["#left", -1],
  ["#right", 1],
]) {
  const b = $(id);
  b.onpointerdown = (e) => {
    b.setPointerCapture(e.pointerId);
    target = direction;
  };
  b.onlostpointercapture = () => (target = 0);
}
window.onkeydown = (e) => {
  if (e.target.matches("input,select")) return;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    target = e.key === "ArrowLeft" ? -1 : 1;
    e.preventDefault();
  }
};
window.onkeyup = window.onblur = () => (target = 0);
let last = 0;
function frame(now) {
  if (!run) return;
  if (now - last >= 16) {
    tick++;
    last = now;
    const bound = Math.max(
      12,
      Math.ceil(
        (320 - ($("#screen").clientWidth * 320) / canvas.clientWidth) / 2,
      ) + 11,
    );
    if (target) {
      flip = target < 0;
      x = Math.min(320 - bound, Math.max(bound, x + target * 2));
    }
    y += 0.65;
    if (y >= 98 && Math.abs(x - fruit) < 12) {
      $("#digits").value = String(
        (Number($("#digits").value) + 10) % 1000000,
      ).padStart(6, "0");
      update();
      y = 115;
    }
    if (y >= 112) {
      fruit = bound + Math.floor(Math.random() * (320 - 2 * bound));
      y = 17;
    }
    draw();
  }
  requestAnimationFrame(frame);
}
