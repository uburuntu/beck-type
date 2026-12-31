// Painter's layers, from distant peaks to the sled tracks. All positions are CSS px.
const $ = (id) => document.getElementById(id);
const ctx = $("world").getContext("2d", { alpha: false });
const TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const mod = (v, m) => ((v % m) + m) % m;
const noise = (n) => mod(Math.sin(n * 98.7 + 24) * 11649, 1);
let W, H, S, dpr, portrait, base, anchor, texture;

function resize() {
  W = $("game").clientWidth;
  H = $("game").clientHeight;
  dpr = Math.min(devicePixelRatio || 1, 2);
  portrait = W < (H * 10) / 11;
  S = portrait ? Math.min(W / 600, H / 840) : Math.min(W / 950, H / 570);
  base = H * (portrait ? 0.69 : 0.768);
  anchor = W * (portrait ? 0.231 : 0.242);
  $("world").width = Math.round(W * dpr);
  $("world").height = Math.round(H * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  // Small repeatable screen-print grain.
  const paper = document.createElement("canvas");
  paper.width = 160;
  paper.height = 160;
  const c = paper.getContext("2d"),
    pixels = c.createImageData(160, 160);
  for (let i = 0; i < pixels.data.length; i += 4) {
    pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = noise(i) > 0.5 ? 255 : 0;
    pixels.data[i + 3] = noise(i + 1) * 15;
  }
  c.putImageData(pixels, 0, 0);
  texture = ctx.createPattern(paper, "repeat");
}

function dot(x, y, r, color, ry = r) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.ellipse(x, y, r, ry, 0, 0, TAU);
  ctx.fill();
}
function line(x, y, X, Y, width, color) {
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(X, Y);
  ctx.lineWidth = width;
  ctx.strokeStyle = color;
  ctx.stroke();
}
function gradient(top, bottom, ...colors) {
  const g = ctx.createLinearGradient(0, top, 0, bottom);
  colors.forEach((color, i) => g.addColorStop(i / (colors.length - 1), color));
  return g;
}
const shapeCache = new Map();
function path(d, fill, stroke, width = 1) {
  if (!shapeCache.has(d)) shapeCache.set(d, new Path2D(d));
  const p = shapeCache.get(d);
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill(p);
  }
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = width;
    ctx.stroke(p);
  }
}
function glint(x, y, r, color) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(r / 12, r / 12);
  path("M0 -14Q2 -2 12 0Q2 2 0 14Q-2 2 -12 0Q-2 -2 0 -14", color);
  ctx.restore();
}

// A snow-covered group of spruces behind the cabin.
function pine(x, y, size, near = false) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size / 150, size / 150);
  const fir = near ? "#173f51" : "#275c72";
  line(0, -65, 0, 0, 9, fir);
  path(
    "M-6 -143Q0 -159 7 -142L25 -103Q31 -92 18 -92L38 -62Q44 -50 26 -55L50 -20Q56 -5 38 -8Q0 -12 -39 -8Q-54 -5 -48 -22L-26 -54Q-43 -49 -37 -62L-17 -93Q-31 -90 -26 -103Z",
    fir,
  );
  path(
    "M-5 -145Q1 -160 8 -140L26 -104Q28 -94 17 -99L7 -106Q0 -101 -7 -105L-20 -99Q-30 -98 -25 -107Z M-17 -92L-33 -69Q-31 -62 -21 -68L-13 -72L-7 -70L8 -80Q-10 -76 -17 -92Z M25 -53L44 -27Q19 -27 11 -52Z",
    near ? "#b3dcd7" : "#9bcad2",
  );
  ctx.restore();
}

function cabin(x, y, s, t) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(s, s);
  for (let i = 0; i < 4; i++) {
    const k = mod(0.4 * t + i * 0.25, 1);
    dot(
      -23 + 17 * k + 6 * Math.sin(k * 5),
      -65 - 42 * k,
      6 + 4 * k,
      "rgba(237,255,245," + (0.45 - 0.45 * k) + ")",
    );
  }
  path("M-49 0V-32L0 -64L47 -30V0Z M-29 -34V-60H-17V-34Z", "#834442");
  path("M-8 0V-46L13 -47L47 -30V0Z", "#b76042");
  path("M-60 -32L0 -72L59 -32V-20L0 -54L-60 -20Z", "#cd523d");
  path("M-60 -32L0 -71L59 -32 M-31 -59H-15", null, "#fff4da", 10);
  for (let i = -1; i <= 1; i++) {
    const p = i * 28;
    dot(p, -13, 16, "#ffce6733");
    ctx.fillStyle = "#ffdf79";
    ctx.fillRect(p - 7, -22, 15, 17);
    line(p, -22, p, -5, 2, "#db7941");
  }
  ctx.restore();
}

// Drift gradually from the night sky into first light at the two trail markers.
const palettes = [
  [0x112947, 0x205877, 0x69adb1],
  [0x302f5b, 0x316584, 0xe9a889],
  [0x282b55, 0x73486d, 0xffb77a],
];
function sky(distance) {
  const section = Math.min(2.99, (distance * 3) / courseLength);
  const i = Math.min(2, Math.floor(section));
  const a = palettes[Math.max(0, i - 1)],
    b = palettes[i];
  const mix = clamp((section - i) * 6, 0, 1);
  return a.map((first, index) => {
    const channels = [16, 8, 0].map((shift) => {
      const v = (first >> shift) & 255;
      return Math.round(v + (((b[index] >> shift) & 255) - v) * mix);
    });
    return "rgb(" + channels.join(",") + ")";
  });
}
function mountains(t, x) {
  ctx.fillStyle = gradient(0, H * 0.82, ...sky(x));
  ctx.fillRect(0, 0, W, H);
  const unit = Math.min(W, H),
    home = mode === "home" || mode === "info";
  // Pale ribbons of northern light.
  ctx.save();
  ctx.globalAlpha = 0.65;
  for (let j = 0; j < 3; j++) {
    ctx.fillStyle = gradient(0.06 * H, 0.43 * H, "#49eccd00", "#5cf5d21b", "#4bc6c209");
    ctx.beginPath();
    ctx.moveTo(-2, 0.36 * H);
    ctx.bezierCurveTo(0.35 * W, 0.21 * H, 0.55 * W, (0.34 - 0.09 * j) * H, W, 0.07 * H);
    ctx.lineTo(W, 0.22 * H);
    ctx.bezierCurveTo(0.57 * W, (0.56 - 0.1 * j) * H, 0.34 * W, 0.29 * H, -2, 0.46 * H);
    ctx.fill();
  }
  ctx.restore();
  const mx = W * (home ? (portrait ? 0.83 : 0.886) : 0.78),
    my = H * (home ? (portrait ? 0.374 : 0.222) : 0.226),
    r = unit * (home ? 0.111 : 0.097);
  dot(mx, my, r * 1.55, "#ffde970e");
  dot(mx, my, r * 1.25, "#ffe3a91c");
  dot(mx, my, r, "#ffdf93");
  dot(mx - r * 0.35, my - r * 0.44, r * 0.16, "#ffedba", r * 0.084);
  dot(mx + r * 0.33, my + r * 0.41, r * 0.19, "#ffedba", r * 0.1);
  const div = H * (portrait ? 0.41 : 0.312);
  for (let i = 0; i < 44; i++) {
    const sx = W * noise(i + 13),
      sy = div * noise(i + 204) * 1.28;
    const radius = (0.89 + 0.24 * Math.sin(t * 1.7 + i * 24)) * unit;
    if ((sx - mx) ** 2 + (sy - my) ** 2 < r * r) continue;
    if (i % 6 === 0) glint(sx, sy, radius * 0.012, "#ffdf8a");
    else dot(sx, sy, radius * (0.0015 + 0.0015 * noise(i)), "#fff8dfca");
  }
  // Overlapping cut-paper mountain range.
  const land = home ? H * (portrait ? 0.61 : 0.66) : base - H * 0.06;
  const spacing = unit * 0.49;
  const offset = x * 0.038 * S;
  for (let n = Math.floor(offset / spacing) - 1; n <= Math.ceil((offset + W) / spacing) + 1; n++) {
    const xx = n * spacing - offset + unit * 0.035;
    let size = unit * (0.2 + 0.24 * noise(n + 38));
    if (home && !portrait && xx < W * 0.46) size *= 0.46;
    if (home && portrait) size *= 0.8;
    if (!home && portrait) size *= 1.44;
    ctx.save();
    ctx.translate(xx, land - size);
    ctx.scale(size / 220, size / 220);
    path("M-237 237L-24 20Q0 -13 21 18L231 237Z", "#4886a0");
    path("M1 8L-1 50L-24 70L-44 113L-66 113L-118 176L-92 159L-125 222L228 236L18 16Z", "#366b87");
    path(
      "M-97 94L-20 15Q-1 -10 21 18L90 92L52 70L47 84L18 50L4 43L-24 77L-32 65L-73 108L-62 75Z",
      "#a0ced6",
    );
    ctx.restore();
  }
  ctx.beginPath();
  ctx.moveTo(0, H);
  for (let j = 0; j <= W + 20; j += 20) {
    ctx.lineTo(j, land - unit * (0.095 + 0.042 * Math.sin(((j + offset * 3) / unit) * 5)));
  }
  ctx.lineTo(W, H);
  ctx.fillStyle = "#69a5b5";
  ctx.fill();
  if (!home) lift(t, x);
  const delta = x * S * 0.24,
    step = unit * 0.083;
  for (let i = Math.floor(delta / step) - 1; i <= (W + delta) / step + 1; i++) {
    const xx = i * step - delta,
      yy = land + unit * 0.044;
    pine(xx, yy, unit * (0.08 + noise(i + 211) * 0.12) * (home ? 0.71 : 1));
  }
  const loop = W + unit * 0.31;
  const hut = mod(W * (home ? 0.276 : 0.66) - delta + unit * 0.155, loop) - unit * 0.155;
  cabin(hut, land + unit * 0.016, unit * 0.00148, t);
  for (let i = 0; i < 6; i++) {
    const xx =
      mod(hut + unit * [-0.29, -0.23, -0.17, 0.14, 0.23, 0.32][i] + unit * 0.15, loop) -
      unit * 0.15;
    pine(xx, land + unit * 0.038, unit * (0.128 + noise(i + 57) * 0.14) * (home ? 0.69 : 1), true);
  }
  ctx.fillStyle = "#a6d2d7";
  ctx.beginPath();
  ctx.moveTo(0, H);
  for (let j = 0; j <= W + 24; j += 24)
    ctx.lineTo(j, land + unit * (0.021 * Math.sin(((j + delta) / unit) * 5)));
  ctx.lineTo(W, H);
  ctx.fill();
}

function snow(t, x) {
  const unit = Math.min(H, W);
  for (let i = 0; i < 94; i++) {
    const a = noise(i + 319);
    const xx = W * mod(noise(i + 250) - 0.013 * t * (1 + a) - x * 0.0001 * a, 1);
    const yy = H * mod(noise(i + 10) + 0.074 * t * (0.47 + a), 1);
    if (yy > 0.75 * H) continue;
    dot(xx, yy, ((1 + a * 2.5) * unit) / 690, "#f9fff0a1");
  }
}

function actor(x, y, size, tilt, t, dir, spring = 0) {
  const k = size / 545;
  $("rider").style.transform =
    "translate(" +
    x +
    "px," +
    y +
    "px) rotate(" +
    tilt +
    "rad) scale(" +
    dir * k +
    "," +
    k +
    ") rotate(8deg) translate(-306px,-544px)";
  const wave = Math.sin(7 * t);
  $("tail").setAttribute("transform", "rotate(" + (5 * wave + spring * 6) + " 841 331)");
  $("body").setAttribute("transform", "translate(0 " + (spring * 12 + 2 * wave) + ")");
  $("head").setAttribute(
    "transform",
    "rotate(" + (1.6 * Math.sin(4 * t) + spring * 3) + " 721 354)",
  );
  $("pompom").setAttribute(
    "transform",
    "rotate(" + (11 * Math.sin(6 * t + 1) - spring * 12) + " 849 91)",
  );
  const blink = clamp(Math.abs(mod(t + 1, 3.7) - 0.7) * 14, 0.09, 1);
  $("eye").setAttribute("transform", "translate(0 257) scale(1 " + blink + ") translate(0 -257)");
}

function homeScene(t) {
  const unit = Math.min(W, H);
  mountains(t, 0);
  const x = W * (portrait ? 0.5 : 0.735),
    y = H * (portrait ? 0.688 : 0.83);
  const size = portrait ? Math.min(W * 0.743, H * 0.348) : Math.min(W * 0.424, H * 0.694);
  // Banking across a fresh drift.
  const snowline = portrait ? H * 0.646 : H * 0.708;
  ctx.fillStyle = gradient(snowline, H, "#fff9e5", "#d6eae6");
  ctx.beginPath();
  ctx.moveTo(-1, snowline + unit * 0.01);
  ctx.bezierCurveTo(
    0.35 * W,
    snowline - unit * 0.075,
    0.69 * W,
    snowline + unit * 0.144,
    W,
    snowline - unit * 0.04,
  );
  ctx.lineTo(W, H);
  ctx.lineTo(-1, H);
  ctx.fill();
  for (let i = 0; i < 21; i++) {
    const dx = mod(noise(i + 4) + 0.26 * t, 1.03) * 0.63 * size;
    const dy = dx * -0.235 + size * (0.09 + noise(i + 42) * 0.16);
    const r = size * (noise(i + 72) * 0.065 + 0.022);
    line(x + dx, y + dy, x + dx + r, y + dy - 0.235 * r, size * 0.009, "#83bbc980");
  }
  snow(t, 0);
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(-0.178);
  dot(0, 0, 0.53 * size, "#49849648", 0.039 * size);
  for (let i = 0; i < 25; i++) {
    const u = mod(0.86 * t + noise(i), 1);
    dot(
      size * (0.28 + u * 0.46),
      -size * (0.012 + u * (1 - u) * noise(i + 7) * 0.56),
      size * (0.023 - 0.021 * u),
      "#fffef3",
    );
  }
  ctx.restore();
  actor(x, y + Math.sin(7 * t) * size * 0.005, size, -0.178, t, 1);
}

function token(x, y, time) {
  ctx.save();
  ctx.translate(x, y);
  const pulse = Math.sin(time * 4);
  dot(0, 0, 26 + pulse * 2, "#ffdf691f");
  dot(0, 0, 21 + pulse, "#ffea853c");
  ctx.rotate(0.17 * pulse);
  path(
    "M-15-4H-8L-12-11Q-13-15-6-17L0-9L6-17Q14-16 12-10L8-4H15Q21 0 15 5H8L12 12Q14 17 6 18L0 10L-6 18Q-14 17-12 12L-8 5H-15Q-21 0-15-4Z",
    "#ffda62",
    "#af5d2e",
    2.4,
  );
  path("M-14-2H-6L-9-11 M3-9L7-14 M7 4L15 1", null, "#fff397", 2.3);
  dot(0, 0, 4, "#fff9bd");
  ctx.restore();
}

function stump(x, y) {
  ctx.save();
  ctx.translate(x, y);
  dot(0, 2, 37, "#8cb8c9", 5);
  path("M-20-33L-25-5Q-31 2-17 2H15Q30 4 24-6L19-33Z", "#9e493e", "#532f40", 4);
  path("M-15-23L-17-9M-5-14L-6-3 M12-25L16-11", null, "#e48444", 4);
  path(
    "M-25-29Q-28-37-17-39Q-15-46-4-44Q5-48 11-42Q23-42 25-35Q30-28 22-25Q16-22 10-25Q3-16-5-24Q-19-20-25-29Z",
    "#fffae4",
    "#355170",
    3,
  );
  path("M-20-28Q-14-26-4-29Q3-21 10-29L20-28", null, "#bcd9d7", 3);
  ctx.restore();
}

function gate(x, y, finish) {
  ctx.save();
  ctx.translate(x, y);
  line(0, 0, 0, -172, 12, "#955341");
  line(0, -9, 0, -166, 6, "#d88947");
  dot(0, -176, 10, "#ffdb79");
  path(
    "M0-161Q38-179 88-152L63-134L79-110Q28-131 0-109Z",
    finish ? "#cf413b" : "#1a8293",
    "#fff5df",
    4,
  );
  glint(30, -139, 13, "#fff5de");
  if (finish) {
    cabin(130, 2, 1.53, run.time);
    pine(238, 0, 214, true);
    for (let j = 0; j < 10; j++) {
      const h = -165 + 35 * Math.sin(j * 0.32),
        i = 19 + j * 19;
      pathFlag(i, h, ["#e34d3f", "#ffcb65", "#2698a2"][j % 3]);
    }
  }
  ctx.restore();
}
function pathFlag(x, y, color) {
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x + 17, y + 3);
  ctx.lineTo(x + 8, y + 22);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
}

function raceScene(p) {
  mountains(p.time, p.x);
  snow(p.time, p.x);
  const left = p.x - anchor / S,
    right = left + W / S,
    floor = terrain(p.x);
  ctx.save();
  ctx.translate(anchor, base);
  ctx.scale(S, S);
  ctx.translate(-p.x, 0);
  ctx.beginPath();
  ctx.moveTo(left - 20, H / S);
  for (let xx = left - 20; xx <= right + 20; xx += 10) ctx.lineTo(xx, terrain(xx));
  ctx.lineTo(right + 16, H / S);
  ctx.fillStyle = gradient(0, (H - base) / S, "#fff8e1", "#d7eae0", "#9dced8");
  ctx.fill();
  ctx.strokeStyle = "#fffde8";
  ctx.lineWidth = 6;
  ctx.stroke();
  // Powder tracks and light reflected from the lower bank.
  for (let i = Math.floor(left / 56) - 1; i < (right + 96) / 56; i++) {
    const x = i * 56 + noise(i) * 23,
      y = terrain(x);
    line(
      x,
      y + 32 + noise(i) * 36,
      x + 23 + 34 * noise(i + 21),
      y + 31 + noise(i) * 36,
      5,
      "#7db8c34d",
    );
    dot(x, y + 48 + noise(i) * 48, 3, "#fffce2");
    line(
      x,
      y + 104 + noise(i) * 91,
      x + 53 + 15 * noise(i),
      y + 107 + noise(i) * 91,
      5,
      "#87b5c060",
    );
    if (portrait) {
      const dy = 210 + 120 * noise(i);
      dot(x, y + dy, 38, "#fffeec3f", 8);
    }
  }
  for (let xx = left + 3; xx < p.x - 29; xx += 12)
    line(xx, terrain(xx) + 5, xx + 12, terrain(xx + 12) + 5, 6, "#8ebacd8c");
  for (let i = 1; i <= 3; i++) {
    const x = (i * courseLength) / 3;
    if (x > left - 300 && x < right + 40) gate(x, terrain(x), i === 3);
  }
  for (const f of p.flakes) {
    if (!f.hit && f.x > left - 30 && f.x < right + 30)
      token(f.x, terrain(f.x) - f.height + 3 * Math.sin(p.time * 5 + f.x), p.time + f.x * 0.04);
  }
  for (const h of p.logs) {
    if (!h.hit && h.x > left - 60 && h.x < right + 60) stump(h.x, terrain(h.x));
  }
  ctx.save();
  ctx.translate(p.x, floor);
  ctx.rotate(Math.atan(slope(p.x)));
  dot(0, 2, 61, "rgba(48,111,144," + clamp(0.36 - (floor - p.y) * 0.0014, 0.1, 0.36) + ")", 6);
  if (!p.air) {
    for (let i = 0; i < 15; i++) {
      const u = mod(noise(i) + p.time * 1.65, 1);
      dot(-39 - u * 96, -u * (1 - u) * 105 * noise(42 + i), 7 * (1 - u), "#fffef1");
    }
  }
  ctx.restore();
  for (const b of p.particles) {
    if (b.color === "#ffdb56") glint(b.x, b.y, b.life * 12, b.color);
    else dot(b.x, b.y, Math.max(1, b.life * 9), b.color);
  }
  for (const l of p.labels) {
    ctx.globalAlpha = clamp(l.life * 3, 0, 1);
    ctx.font = "26px Pocket,sans-serif";
    ctx.lineWidth = 6;
    ctx.textAlign = "center";
    ctx.strokeStyle = "#1a3850";
    ctx.strokeText(l.text, l.x, l.y);
    ctx.fillStyle = "#fff2bd";
    ctx.fillText(l.text, l.x, l.y);
  }
  ctx.restore();
  if (p.flash > 0) {
    ctx.fillStyle = "rgba(251,106,73," + 0.14 * p.flash + ")";
    ctx.fillRect(0, 0, W, H);
  }
  actor(anchor, base + p.y * S, playerSize * S, p.angle, p.time, -1, p.bounce);
}

// Distant cable cars move on a sagging line high above the trail.
function lift(t, x) {
  const k = Math.min(W, H) / 610;
  const wire = (u) => H * ((portrait ? 0.326 : 0.368) - 0.143 * u + 0.056 * Math.sin(Math.PI * u));
  ctx.beginPath();
  ctx.moveTo(0, wire(0));
  for (let i = 1; i <= 32; i++) ctx.lineTo((i * W) / 32, wire(i / 32));
  ctx.strokeStyle = "#173e5cd6";
  ctx.lineWidth = 2 * k;
  ctx.stroke();
  for (let i = 0; i < (portrait ? 1 : 2); i++) {
    const u = mod(0.44 + 0.58 * i + x * 0.00011, 1.16) - 0.08;
    ctx.save();
    ctx.translate(W * u, wire(u));
    ctx.scale(k, k);
    ctx.rotate(0.071 * Math.sin(t * 1.67));
    line(-7, 0, 7, -1, 6, "#203f54");
    line(0, 1, 0, 21, 4, "#22445c");
    path(
      "M-20 18Q-30 20-30 42Q-31 65-13 66H13Q31 65 30 42Q30 20 20 18Z",
      i === 0 ? "#c85c45" : "#13828d",
      "#33475b",
      3,
    );
    path("M-19 26H-3V45H-24Q-23 29-19 26ZM19 26H3V45H24Q23 29 19 26Z", "#ffc875");
    line(-16, 32, -10, 30, 3, "#ffefbc");
    line(-21, 16, 21, 16, 5, "#d4e6de");
    line(-17, 53, 17, 53, 3, "#ffd599");
    ctx.restore();
  }
}
