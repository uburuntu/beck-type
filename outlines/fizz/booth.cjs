// The only type here comes from glyphry paths on our final TTF.
// Leave coordinates in font units under a scale so the SVG can be reworked by hand.
const fs = require("node:fs");
const c = {
  ink: "#31223f",
  shadow: "#763044",
  sky: "#8cddd6",
  mint: "#b8eee2",
  sun: "#ffad36",
  leaf: "#49b66c",
  pine: "#208773",
  green: "#a6d94d",
  lemon: "#ffe448",
  red: "#ff5d53",
  cherry: "#cf3555",
  blush: "#ff8783",
  cream: "#fff8dd",
  white: "#fffdf1",
  sea: "#3cc8bb",
  sand: "#ffe2a5",
  pink: "#ffd0b9",
};
const {
  ink,
  shadow,
  sky,
  mint,
  sun,
  leaf,
  pine,
  green,
  lemon,
  red,
  cherry,
  blush,
  cream,
  white,
  sea,
  sand,
  pink,
} = c;
const sum = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("\n");
const style = (fill, w = 0, stroke = ink) =>
  'fill="' + fill + '" stroke="' + (w ? stroke : "none") + '" stroke-width="' + w + '"';
const p = (fill, d, w = 0, s) => '<path d="' + d + '" ' + style(fill, w, s) + "/>";
const line = (s, w, d) => p("none", d, w, s);
const el = (f, x, y, a, b, w = 0, s) =>
  '<ellipse cx="' + x + '" cy="' + y + '" rx="' + a + '" ry="' + b + '" ' + style(f, w, s) + "/>";
const dot = (f, x, y, r, w = 0, s) => el(f, x, y, r, r, w, s);
const box = (f, x, y, width, height, r, w = 0, s) =>
  '<rect x="' +
  x +
  '" y="' +
  y +
  '" width="' +
  width +
  '" height="' +
  height +
  '" rx="' +
  r +
  '" ' +
  style(f, w, s) +
  "/>";
const at = (x, y, content, a = 0, sz = 1) =>
  '<g transform="translate(' +
  x +
  " " +
  y +
  ") rotate(" +
  a +
  ") scale(" +
  sz +
  ')">' +
  content +
  "</g>";
const twinkle = (x, y, sz, color = cream, a = 0) =>
  at(x, y, p(color, "M0 -39 Q3 -7 31 0 Q4 6 0 39 Q-5 6 -31 0 Q-4 -6 0 -39Z", 4), a, sz);
const bubble = (x, y, r) =>
  at(
    x,
    y,
    dot(mint, 0, 0, r, 3) +
      line(
        white,
        4,
        "M-" + 0.66 * r + " 0 Q-" + 0.61 * r + " -" + 0.5 * r + " -" + 0.2 * r + " -" + 0.66 * r,
      ),
  );
const { execFileSync } = require("node:child_process");
const [font, binary = "glyphry"] = process.argv.slice(2);
if (!font) throw Error("Expected a Paper Fizz TTF");
function type(title, x, baseline, width, curve, track, rotate, layers) {
  const m = JSON.parse(
    execFileSync(binary, ["paths", font, title], { maxBuffer: 16 * 1024 * 1024 }),
  );
  const clusters = [];
  for (const g of m.glyphs) {
    if (clusters.at(-1)?.byte !== g.byte)
      clusters.push({ byte: g.byte, start: g.x - g.x_offset, advance: 0, glyphs: [] });
    const c = clusters.at(-1);
    c.glyphs.push(g);
    c.advance += g.advance;
  }
  // This particular illustration spaces discrete clusters on a curve.
  if (m.covered_blanks.length) throw Error("Keep multi-cell operators together");
  const total = clusters.reduce((a, g) => a + g.advance + track, 0) - track;
  if (!(total > 0)) throw Error("Need a positive advance for a width-constrained title");
  const sc = width / total;
  const label = title.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll('"', "&quot;");
  return (
    '<g aria-label="' +
    label +
    '">' +
    layers
      .map(([dy, fill, sw = 0, stroke = ink]) =>
        clusters
          .map((cluster, i) => {
            const center = cluster.start + cluster.advance / 2;
            const xx = (center + track * i) / total - 0.5;
            const angle = (Math.atan2(8 * curve * xx, width) * 180) / Math.PI + (rotate[i] || 0);
            const transform =
              "translate(" +
              (x + xx * width) +
              " " +
              (baseline + 4 * curve * xx * xx + dy) +
              ") rotate(" +
              angle +
              ") scale(" +
              sc +
              " " +
              -sc +
              ")";
            return cluster.glyphs
              .map((g) => {
                const d = m.paths[g.id];
                if (d === null) return "";
                const placement =
                  transform + " translate(" + (g.x - center) + " " + g.y_offset + ")";
                return (
                  '<path transform="' +
                  placement +
                  '" d="' +
                  d +
                  '" ' +
                  style(Array.isArray(fill) ? fill[i] : fill, sw / sc, stroke) +
                  "/>"
                );
              })
              .join("");
          })
          .join(""),
      )
      .join("\n") +
    "</g>"
  );
}
const blade = (f = leaf) =>
  p(f, "M0 0 Q-2 -60 74 -72 Q78 -8 0 0Z", 6) + line(ink, 4, "M0 0 Q14 -27 47 -49");
const lemonIcon = () =>
  p(
    lemon,
    "M-58 -5 Q-48 -43 -17 -44 Q12 -47 34 -29 Q61 -24 51 -4 Q45 31 12 43 Q-17 54 -42 31 Q-73 29 -58 -5Z",
    6,
  ) +
  at(30, -29, blade(leaf), 20, 0.58) +
  line(white, 7, "M-39 -11 Q-30 -26 -17 -27") +
  dot(sun, 30, 13, 5) +
  dot(sun, 15, 26, 4);
const strawberry = () =>
  p(red, "M-52 -25 Q-43 -59 0 -46 Q36 -64 51 -31 Q66 9 16 55 Q2 68 -14 60 Q-59 30 -52 -25Z", 6) +
  p(
    leaf,
    "M-3 -29 Q-36 -13 -45 -23 Q-46 -29 -30 -41 Q-47 -51 -41 -59 Q-32 -64 -7 -52 Q0 -75 9 -72 Q17 -69 15 -53 Q34 -62 37 -52 Q40 -46 29 -40 Q52 -31 49 -24 Q43 -15 15 -26 Q16 -7 9 -8 Q2 -8 -3 -29 Z",
    5,
  ) +
  [
    [-30, -5],
    [-9, 5],
    [13, 13],
    [32, -2],
    [0, 36],
    [-21, 23],
  ]
    .map(([x, y]) => el(cream, x, y, 3.6, 6))
    .join("");
function tag(price, fruit, x, y, angle, fill) {
  return at(
    x,
    y,
    box(shadow, -110, -111, 220, 250, 34, 8) +
      box(cream, -110, -122, 220, 250, 34, 8) +
      box(fill, -98, -110, 196, 150, 23) +
      dot(sand, -65, -101, 8, 4) +
      dot(sand, 65, -101, 8, 4) +
      line(ink, 6, "M-65 -101 L-51 -154 M65 -101 L51 -154") +
      at(-5, -29, fruit, -8, 0.91) +
      twinkle(-72, -46, 0.36, white) +
      twinkle(67, -10, 0.42, white) +
      type(price, 0, 102, 179, 0, 0, [], [[0, ink]]),
    angle,
    0.95,
  );
}
function wheel(x) {
  return at(
    x,
    1225,
    dot(ink, 0, 0, 86) +
      dot(shadow, 0, 0, 75) +
      dot(cream, 0, 0, 61, 7) +
      sum(8, (i) => at(0, 0, line(ink, 5, "M0 0V-58"), 45 * i)) +
      dot(sun, 0, 0, 24, 7) +
      dot(cream, -5, -6, 7),
  );
}
function background() {
  const skyart =
    box(sky, 0, 0, 1200, 1400, 0) +
    p(mint, "M0 405 Q71 397 81 473 Q166 411 223 514 Q284 503 334 568 L334 1033 H0Z") +
    p(cream, "M0 561 Q116 549 120 649 Q153 632 220 658 V1050 H0Z") +
    p(mint, "M1200 310 Q1140 310 1113 375 Q1042 349 992 423 L948 1038 H1200Z") +
    p(cream, "M1200 510 Q1114 537 1117 589 Q1029 548 996 641 V1051 H1200Z") +
    p(
      green,
      "M-20 900 Q70 754 147 859 Q247 761 336 883 L938 860 Q1025 772 1096 826 Q1156 752 1220 805 V1120 H-20 Z",
      7,
    ) +
    p(
      leaf,
      "M-10 940 Q73 865 143 967 Q195 920 266 977 H1014 Q1079 910 1141 959 Q1181 916 1220 926 V1115 H-10 Z",
      6,
    );
  return (
    skyart +
    box(sand, -10, 1088, 1220, 340, 0, 7) +
    p("#ffcd80", "M0 1227 Q177 1193 395 1227 T809 1220 T1200 1243 V1400 H0Z") +
    el("#e39159", 601, 1302, 501, 38) +
    [
      [80, 1247, 24, 4],
      [1098, 1163, 38, 6],
      [86, 1343, 61, 5],
      [221, 1364, 27, 4],
      [1091, 1334, 36, 4],
      [1031, 1360, 16, 4],
      [78, 1173, 36, 6],
    ]
      .map(([x, y, a, b]) => el(cream, x, y, a, b))
      .join("") +
    [
      [55, 297, 22],
      [174, 71, 13],
      [1128, 311, 14],
      [977, 60, 17],
      [365, 44, 8],
      [54, 763, 20],
      [1138, 750, 19],
      [1090, 785, 8],
      [1145, 663, 9],
      [61, 480, 10],
    ]
      .map((q) => bubble(...q))
      .join("") +
    [
      [95, 78, 0.76, lemon, -10],
      [1103, 76, 0.83, white, 8],
      [75, 389, 0.54, white, 11],
      [1141, 399, 0.72, lemon, -12],
      [54, 617, 0.61, sun, 10],
      [1146, 596, 0.62, red, -9],
      [738, 36, 0.47, white, 12],
      [65, 874, 0.49, lemon, 7],
      [1129, 999, 0.62, cream, 11],
    ]
      .map((q) => twinkle(...q))
      .join("")
  );
}
function canopy() {
  let roof = "";
  for (let i = 0; i < 11; i++) {
    const start = 191 + (818 / 11) * i,
      end = 191 + (818 / 11) * (i + 1),
      a = 105 + 90 * i,
      b = a + 90;
    const alt = i % 2;
    roof += p(alt ? cream : red, "M" + start + " 307 H" + end + " L" + b + " 422 H" + a + "Z", 5);
    roof += p(alt ? sand : cherry, "M" + a + " 422 H" + b + " V468 a45 45 0 0 1 -90 0Z", 6);
    roof += p(alt ? cream : red, "M" + (a + 3) + " 426 H" + (b - 3) + " V454 a42 42 0 0 1 -84 0Z");
    if (!alt) roof += line(blush, 7, "M" + (a + 17) + " 446 v15 q0 10 9 15");
  }
  return roof + line(ink, 9, "M105 422 H1095") + box(sun, 175, 290, 850, 26, 13, 7);
}
function cup() {
  return at(
    0,
    0,
    p(cream, "M-61 -25 L-45 95 Q-43 113 -23 113 H30 Q44 113 46 96 L61 -25Z", 7) +
      p(red, "M-51 -8 H51 L43 51 H-44Z") +
      dot(cream, 0, 19, 22) +
      dot(sun, 0, 19, 15) +
      line(ink, 22, "M-9 -37 L6 -120 H40") +
      line(white, 11, "M-9 -37 L6 -120 H40") +
      line(red, 10, "M-2 -79 L-1 -83 M3 -106 L4 -110 M25 -120 H31") +
      box(sky, -68, -50, 136, 29, 13, 7) +
      line(white, 6, "M-50 -38 H-28"),
  );
}
function mascot() {
  const face =
    p(
      lemon,
      "M-178 -32 Q-178 -121 -87 -152 Q-62 -165 -43 -185 Q-12 -224 26 -182 Q36 -168 64 -161 Q169 -127 173 -34 Q185 67 122 114 Q57 163 -12 149 Q-145 139 -172 49 Q-186 13 -178 -32 Z",
      9,
    ) +
    p(
      sun,
      "M-173 -39 Q-136 94 -6 109 Q118 121 168 8 Q150 146 5 147 Q-150 136 -173 28 Q-180 0 -173 -39Z",
    ) +
    line(white, 13, "M-125 -83 Q-112 -106 -80 -116") +
    dot(white, -142, -56, 7) +
    at(-29, -186, blade(green), 27, 1.09) +
    at(-28, -187, blade(leaf), -107, 0.95) +
    line(ink, 9, "M-29 -189 Q-27 -218 -35 -232") +
    el(ink, -67, -18, 16, 28) +
    dot(white, -70, -26, 5) +
    el(ink, 74, -18, 16, 28) +
    dot(white, 71, -26, 5) +
    el(blush, -111, 19, 29, 16) +
    el(blush, 116, 19, 29, 16) +
    p(ink, "M-31 12 Q0 21 36 10 Q35 58 3 58 Q-26 57 -31 12 Z", 6) +
    p(red, "M-18 41 Q2 27 24 41 Q4 67 -18 41 Z") +
    dot(sun, 124, -72, 6) +
    dot(sun, 112, -91, 4) +
    dot(sun, 139, -93, 4);
  const apron =
    p(sea, "M-93 111 L-68 83 H70 L107 128 L148 222 H-145 Z", 8) +
    line(ink, 7, "M-61 101 L-43 163 H53 L69 99") +
    dot(cream, -75, 153, 11, 5) +
    dot(cream, 88, 153, 11, 5);
  const glove = at(
    -123,
    166,
    p(
      cream,
      "M-47 10 Q-56 -35 -5 -39 Q42 -39 51 -3 Q60 27 36 31 Q30 46 9 41 Q-8 52 -27 37 Q-49 37 -47 10Z",
      7,
    ) + line(ink, 5, "M-23 36 L-26 18 M9 40 L7 22"),
    -8,
  );
  const arm =
    line(ink, 31, "M101 134 Q160 159 183 73") + line(ink, 29, "M-76 127 Q-138 106 -134 173");
  const drink =
    at(175, 26, cup(), 7, 0.88) +
    at(
      181,
      90,
      p(
        cream,
        "M-25 -12 Q-51 -4 -36 20 Q-29 40 5 32 Q48 18 43 -9 Q45 -35 22 -33 Q19 -50 2 -40 Q-18 -34 -25 -12Z",
        7,
      ) + line(ink, 5, "M-25 -12 L-5 -16 M22 -33 L10 -26"),
      17,
    );
  return [at(590, 740, arm + apron + at(0, -1, face, -5, 0.932) + drink), at(590, 746, glove)];
}
function cart() {
  return (
    box(shadow, 173, 936, 854, 280, 39, 8) +
    box(red, 173, 928, 854, 269, 38, 8) +
    box(cherry, 179, 933, 842, 48, 4) +
    box(cream, 200, 983, 800, 186, 42, 7) +
    box(sand, 213, 996, 774, 160, 34, 3, red) +
    type(
      "ЛИМОНАД",
      600,
      1126,
      688,
      0,
      27,
      [-3, 1, -1, 1, 0, 2, -1],
      [
        [5, ink, 8, ink],
        [0, red, 8, ink],
        [0, red],
      ],
    ) +
    dot(cream, 235, 1078, 8, 4) +
    dot(cream, 965, 1078, 8, 4) +
    box(sun, 128, 895, 944, 59, 22, 8) +
    box(lemon, 128, 895, 944, 35, 17, 7) +
    line(white, 6, "M176 909 H334")
  );
}
const poles = [211, 989]
  .map((x) => box(sun, x - 23, 380, 46, 540, 22, 7) + line(lemon, 12, "M" + (x - 10) + " 860V456"))
  .join("");
const wires = [245, 955]
  .map((x, i) =>
    at(x, 667, line(ink, 6, "M-51 -154 L-30 -245 M51 -154 L30 -245"), i ? 5 : -5, 0.95),
  )
  .join("");
const menu =
  tag("$2.50", lemonIcon(), 245, 667, -5, "#fff0a2") +
  tag("$3.00", strawberry(), 955, 667, 5, pink);
const [hero, mitten] = mascot();
const lettering = type(
  "LEMONADE",
  600,
  211,
  938,
  59,
  57,
  [-4, 1, -1, -3, 3, 0, 2, 4],
  [
    [17, ink, 51],
    [12, cream, 43, cream],
    [0, cream, 38, cream],
    [11, ink, 13],
    [8, red, 5, red],
    [0, lemon, 11],
    [0, lemon],
  ],
);
const title =
  box(sun, 380, 217, 32, 88, 13, 7) +
  box(sun, 788, 217, 32, 88, 13, 7) +
  at(139, 218, blade(leaf), -112, 0.92) +
  at(1061, 220, blade(green), 35, 0.92) +
  lettering;
const svg =
  '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1400" viewBox="0 0 1200 1400" stroke-linejoin="round" stroke-linecap="round"><title>Paper Fizz · Lemonade / Лимонад</title><desc>A grinning lemon at a striped lemonade stand with a strawberry drink and a citrus drink on the menu.</desc>\n' +
  [
    background(),
    wheel(288),
    wheel(912),
    poles,
    wires,
    menu,
    hero,
    cart(),
    mitten,
    canopy(),
    title,
  ].join("\n") +
  "</svg>\n";
fs.writeFileSync("stand.svg", svg, { flag: "wx" });
