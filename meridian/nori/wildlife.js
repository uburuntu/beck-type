"use strict";

// The sprite grid is 144 x 112. Shapes use integer runs, including moving parts.
function portrait(canvas, kind, time, reply = 0) {
  const ctx = canvas.getContext("2d"),
    round = Math.round,
    { sin, cos } = Math;
  const box = (x, y, w, h, color) => {
    ctx.fillStyle = color;
    ctx.fillRect(round(x), round(y), round(w), round(h));
  };
  const oval = (x, y, w, h, color) => {
    x = round(x);
    y = round(y);
    w = round(w);
    h = round(h);
    for (let j = -h; j <= h; j++) {
      const half = round(w * Math.sqrt(1 - (j * j) / (h + 0.25) ** 2));
      box(x - half, y + j, 2 * half + 1, 1, color);
    }
  };
  const dot = (x, y, r, c) => oval(x, y, r, r, c);
  // Tapered ribbon along a cubic curve.
  function ribbon(a, b, c, d, r, s, col) {
    for (let q = 0; q <= 58; q++) {
      const u = q / 58,
        v = 1 - u;
      const p = (k) => a[k] * v ** 3 + 3 * b[k] * v * v * u + 3 * c[k] * v * u * u + d[k] * u ** 3;
      dot(p(0), p(1), r * (1 - u) + s * u, col);
    }
  }
  function star(x, y, c) {
    box(x - 2, y, 5, 1, c);
    box(x, y - 2, 1, 5, c);
    box(x - 1, y - 1, 3, 3, c);
  }
  const navy = "#161833",
    ink = "#272048",
    white = "#fffee6",
    mint = "#8ffbff";
  function eye(x, y, size = 1) {
    const pupil = () => {
      dot(x, y, 11 * size, ink);
      dot(x, y + 1, 10 * size, "#ffc292");
      dot(x, y, 10 * size, white);
      dot(x - 2, y, 8 * size, navy);
      oval(x - 3, y + 4, 4 * size, 2 * size, "#4f417a");
      dot(x - 1, y + 3, 4 * size, navy);
      dot(x - 4, y - 4, 2 * size, "white");
      box(x, y + 3, 2, 2, mint);
    };
    const blink = time % 5.1;
    if (blink > 4.91 || (reply > 0.64 && x > 60)) {
      box(x - 7, y + 1, 2, 2, ink);
      box(x + 5, y + 1, 2, 2, ink);
      box(x - 5, y - 1, 10, 2, ink);
      box(x - 3, y - 2, 6, 1, ink);
    } else pupil();
  }
  const pulse = sin(time * 2.1 + 3 * reply);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (kind === 0) {
    const dark = "#8e275f",
      shade = "#ce325c",
      red = "#f45148",
      cora = "#ff7547",
      peach = "#ff9f55",
      butter = "#ffcd73";
    // Fins swing from two fixed attachment points.
    for (const side of [-1, 1]) {
      const px = 72 + side * 43,
        py = 29 + 4 * pulse;
      ribbon([72 + side * 24, 38], [px, py + 20], [px + side * 13, py - 12], [px - side * 4, py - 8], 13, 5, dark);
      ribbon([72 + side * 24, 37], [px, py + 20], [px + side * 13, py - 12], [px - side * 4, py - 8], 12, 5, red);
      ribbon([72 + side * 25, 35], [px, py + 15], [px + side * 13, py - 13], [px - side * 4, py - 8], 11, 5, peach);
      ribbon([72 + side * 24, 41], [px, py + 13], [px + side * 7, py - 3], [px - side * 4, py - 4], 10, 4, cora);
      oval(px, py - 8, 4, 2, butter);
    }
    // Rear arms and the soft web between them.
    const sweep = sin(time * 2.1 - 0.7);
    for (let j = 0; j < 4; j++) {
      let x = 36 + j * 22,
        s = j > 1 ? 1 : -1;
      const f = [x + s * (6 + 3 * sweep), 89 + 3 * sin(time * 2.1 + j)];
      ribbon([65, 62], [x, 68], [x - s * 6, 96], f, 16, 5, dark);
      ribbon([65, 61], [x, 68], [x - s * 6, 94], f, 14, 4, shade);
      oval(f[0], f[1] + 1, 4, 2, red);
    }
    oval(72, 60, 41, 26, shade);
    oval(72, 45, 36, 38, shade);
    oval(72, 43, 36, 37, cora);
    oval(70, 42, 33, 36, peach);
    oval(67, 39, 30, 33, butter);
    oval(69, 43, 32, 34, peach);
    oval(70, 49, 34, 32, cora);
    oval(73, 57, 34, 22, red);
    oval(69, 50, 34, 24, cora);
    oval(68, 40, 30, 25, peach);
    oval(74, 43, 26, 26, cora);
    oval(64, 45, 22, 19, peach);
    // Front four arms, each with a separate point of curl.
    const arms = [];
    for (const side of [-1, 1]) {
      const phase = sin(time * 2.1 - 0.8 + side * 0.5);
      const p = [72 + side * (58 + 2 * sweep), 71 + 5 * phase - (side > 0 ? 18 * reply : 0)];
      arms.push([[72 + side * 24, 63], [72 + side * 29, 77], [72 + side * 54, 91], p, 14, 5]);
    }
    for (const s of [-1, 1]) {
      const x = 72 + s * (12 + s * 4),
        wave = sin(time * 2.1 - 1.1 + s * 0.4);
      arms.push([[x, 70], [x + s * 5, 81], [x + s * 6 + wave * 6, 104], [x + s * 15 + wave * 4, 91 + wave * 3], 13, 5]);
    }
    for (const [a, b, c, d, r, s] of arms) {
      for (const [ofs, col, shrink] of [
        [3, dark, 0],
        [2, red, 0],
        [0, cora, 0],
        [-3, peach, 3]
      ]) {
        const k = (p) => [p[0], p[1] + ofs];
        ribbon(k(a), k(b), k(c), k(d), r - shrink, s - shrink, col);
      }
      oval(d[0], d[1] - 3, 3, 1, butter);
      oval(d[0], d[1] + 4, 3, 1, "#ffb4a7");
      oval(d[0] + (d[0] > 72 ? -7 : 7), d[1] + 10, 2, 1, "#ffada3");
    }
    oval(72, 54, 30, 21, cora);
    oval(68, 48, 30, 24, peach);
    oval(70, 45, 18, 16, peach);
    for (const [x, y, r] of [
      [54, 19, 3],
      [60, 16, 2],
      [47, 24, 1],
      [83, 20, 2],
      [88, 23, 1],
      [75, 33, 1],
      [64, 29, 2],
      [60, 35, 1],
      [70, 24, 1],
      [46, 33, 1],
      [98, 35, 2],
      [94, 31, 1],
      [38, 68, 2],
      [31, 74, 1],
      [83, 75, 1],
      [101, 70, 2]
    ])
      dot(x, y, r, butter);
    oval(55, 18, 3, 1, white);
    box(59, 15, 4, 2, white);
    box(49, 22, 3, 2, white);
    oval(43, 62, 6, 3, red);
    oval(91, 62, 6, 3, red);
    for (let j = 0; j < 3; j++) {
      box(39 + j * 3, 61, 1, 2, "#ffbe95");
      box(87 + j * 3, 61, 1, 2, "#ffbe95");
    }
    eye(48, 50);
    eye(85, 50);
    box(61, 60, 2, 3, ink);
    box(71, 60, 2, 3, ink);
    box(63, 62, 8, 3, ink);
    box(65, 64, 4, 2, ink);
  }
  if (kind === 1) {
    const ice = "#b6ccff",
      aqua = "#91ffeb",
      sea = "#37a9dd",
      shadow = "#5155bb";
    const y = 51 + 3 * pulse - 5 * reply;
    for (let i = 0; i < 11; i++) {
      const x = 29 + i * 9,
        tip = x + 8 * sin(time * 1.3 + i * 0.9);
      const col = [sea, aqua, shadow, ice, "#9391ee"][i % 5];
      const length = 78 + 24 * Math.sin((Math.PI * i) / 10) + 4 * sin(time + i * 5);
      ribbon([x, y - 3], [x - 10, y + 6], [tip + 17, length - 10], [tip, length], 2, 0, col);
    }
    for (let i = 0; i < 4; i++) {
      const x = 47 + i * 17;
      for (let j = 1; j < 45; j++) {
        const k = x + 3 * cos(j * 0.4 - time * 2) + j * 0.17 * sin(time * 1.4 + i);
        oval(k, j + 48, 3 + sin(j * 0.45 - time), 2, ["#665ddb", "#868bff", "#b7a1fa", "#8d71ee"][i]);
        box(k - 3, j + 48, 2, 1, ice);
      }
    }
    oval(72, y - 6, 47 + 3 * pulse, 16, "#5143bb");
    oval(72, y - 9, 47 + 3 * pulse, 15, "#8773f8");
    for (let j = 0; j <= 36; j++) {
      const w = (48 + pulse * 4) * Math.sqrt(1 - (j * j) / 1320),
        x = 72 - w;
      box(x, y - j - 6, w * 2 + 1, 1, j > 31 ? aqua : sea);
      box(x + 3, y - j - 6, w * 2 - 5, 1, j > 30 ? ice : "#61e9ec");
      if (j < 29) box(x + 7, y - j - 6, w * 2 - 13, 1, "#5ac1fc");
    }
    for (let j = 0; j <= 8; j++) {
      const x = 72 + (j - 4) * (10 + pulse);
      oval(x, y - 5, 7, 7, ice);
      oval(x, y - 7, 6, 7, sea);
      oval(x, y - 8, 6, 6, "#5ac1fc");
      dot(x, y - 4, 2, aqua);
    }
    for (let j = 0; j < 4; j++) {
      const x = 72 + 8 * cos((j * Math.PI) / 2),
        cy = y - 31 + 5 * sin((j * Math.PI) / 2);
      oval(x, cy, 4, 3, "#dbebfc");
      oval(x, cy, 2, 1, "#75d3fc");
    }
    for (const [x, z] of [
      [39, 21],
      [46, 19],
      [93, 26],
      [84, 11],
      [108, 17]
    ])
      dot(x, y - z, 1, aqua);
    eye(52, y - 17, 0.69);
    eye(87, y - 17, 0.69);
    oval(45, y - 9, 4, 2, "#fcbeef");
    oval(94, y - 9, 4, 2, "#fcbeef");
    box(65, y - 12, 2, 3, ink);
    box(73, y - 12, 2, 3, ink);
    box(67, y - 10, 6, 2, ink);
  }
  if (kind === 2) {
    const sun = "#ffca35",
      honey = "#e58329",
      sand = "#ffe974",
      melon = "#fbaf22",
      nut = "#ae4a30";
    const w = 4 * sin(time * 3),
      j = 6 * sin(time * 2);
    for (let i = -24; i <= 24; i++) {
      const x = Math.sqrt(576 - i * i) * 0.44;
      if (Math.abs(i) > 3)
        ribbon([98, 55], [120, 55 + i * 0.4], [124, 55 + i * 0.8], [121 + x, 55 + i + w], 3, 2, honey);
    }
    for (let i = -5; i <= 5; i++)
      ribbon(
        [98, 55],
        [120, 55 + i * 2],
        [124, 55 + i * 3],
        [129 - Math.abs(i), 55 + i * 4 + w],
        3,
        1,
        i % 2 ? sand : melon
      );
    oval(77, 27, 18, 15, honey);
    oval(75, 28, 17, 14, melon);
    oval(70, 85, 17, 11, melon);
    oval(64, 56, 48, 40, nut);
    oval(64, 55, 48, 39, honey);
    oval(60, 54, 45, 39, sun);
    oval(60, 43, 40, 27, sand);
    oval(61, 70, 39, 23, "#fff3b2");
    oval(61, 66, 40, 20, white);
    oval(61, 54, 44, 21, sun);
    for (const [x, y, r] of [
      [33, 29, 2],
      [41, 24, 2],
      [52, 24, 3],
      [64, 21, 2],
      [73, 23, 2],
      [83, 27, 3],
      [66, 32, 2],
      [59, 28, 1],
      [79, 38, 2],
      [93, 36, 2],
      [98, 46, 2],
      [50, 40, 2],
      [26, 37, 1],
      [73, 47, 1],
      [42, 33, 1],
      [85, 52, 2],
      [101, 53, 1],
      [31, 68, 1],
      [19, 58, 1],
      [74, 60, 1]
    ])
      dot(x, y, r, honey);
    eye(31, 50, 0.85);
    eye(63, 50);
    oval(31, 62, 5, 2, "#fb8263");
    oval(68, 64, 6, 3, "#fb8263");
    oval(42, 65, 6, 5, honey);
    oval(41, 64, 5, 5, "#ff846d");
    oval(41, 64, 3, 3, nut);
    if (reply > 0) {
      for (const [x, y, r] of [
        [23, 61, 2],
        [14, 52, 3],
        [9, 39, 4]
      ]) {
        const h = y - 22 * (1 - reply);
        dot(x, h, r, mint);
        dot(x, h, r - 1, "#1b548d");
        box(x - 1, h - 1, 2, 1, white);
      }
    }
    for (let i = -3; i <= 3; i++)
      ribbon(
        [81, 63],
        [84, 61],
        [97, 61 + j * 0.5],
        [103 - Math.abs(i), 66 + i * 4 + j],
        4,
        3,
        [melon, honey, sand, melon, sand, melon, honey][i + 3]
      );
  }
  if (reply > 0.2) {
    star(14, 29 + 5 * reply, white);
    star(129, 17 + 5 * reply, "#ceff71");
    star(123, 10 + 5 * reply, white);
  }
}

// A fixed seed keeps the plankton in place when a plate changes.
const sea = document.getElementById("ocean"),
  ctx = sea.getContext("2d");
let seed = 197;
const random = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
const motes = Array.from({ length: 160 }, () => [random(), random(), random()]);
function water(t) {
  const w = sea.width,
    h = sea.height,
    sm = w < 240;
  ctx.clearRect(0, 0, w, h);
  const block = (x, y, a, b, c) => {
    ctx.fillStyle = c;
    ctx.fillRect(Math.round(x), Math.round(y), a, b);
  };
  motes.forEach(([u, v, q], i) => {
    let x = u * w + Math.sin(t * 0.42 + i),
      y = (v * h + h - ((t * (q + 0.4) * 2) % h)) % h;
    if (sm ? y > h * 0.405 || y < 23 : x < w * 0.42 || y < 26 || y > h - 36) return;
    if (i % 17 === 2) {
      block(x - 2, y, 5, 1, "#91eaffaa");
      block(x, y - 2, 1, 5, "#91eaffdd");
      block(x, y, 1, 1, "white");
    } else if (i % 12 === 0) {
      for (const [a, b, c, d] of [
        [0, 0, 2, 1],
        [-1, 1, 1, 2],
        [2, 1, 1, 2],
        [0, 3, 2, 1]
      ])
        block(x + a, y + b, c, d, "#a3f6ff77");
    } else block(x, y, 1, 1, q > 0.5 ? "#d6ffff7a" : "#7cf0ff50");
  });
  const fish = (x, y, side, c) => {
    block(x - 3, y, 7, 2, c);
    block(x - 1, y - 1, 4, 4, c);
    block(x - 4 * side, y - 1, 1, 4, c);
    block(x - 5 * side, y - 2, 1, 6, c);
  };
  if (!sm && w > 300) {
    for (const [a, b, z] of [
      [0.48, 0.28, 1],
      [0.45, 0.32, 1],
      [0.49, 0.355, 1],
      [0.864, 0.74, -1],
      [0.885, 0.795, -1],
      [0.837, 0.786, -1]
    ]) {
      fish(a * w + 4 * Math.sin(t * 0.65 + a * 40), b * h + 2 * Math.sin(t + 100 * b), z, "#4389bb70");
    }
  }
}
