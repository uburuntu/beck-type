// Render real TTF outlines and positions via Glyphry. The SVGs are portable,
// even where a browser cannot install the font. Node only, no npm packages.
// node specimen.cjs path/to/Knotbit.ttf NEW_OUTPUT_DIRECTORY
const fs = require("node:fs"),
  path = require("node:path"),
  { execFileSync } = require("node:child_process");
const [font, out, binary = "glyphry"] = process.argv.slice(2);
if (!font || !out || fs.existsSync(out)) throw Error("Choose a TTF and a fresh directory.");
fs.mkdirSync(out);
const navy = "#1B203E",
  paper = "#FFF1D5",
  lime = "#DEFA73",
  coral = "#FF835F",
  lilac = "#B2AEFF",
  blue = "#8485EE",
  ice = "#FFFBED";
const tag = (t, attrs, inner = "") => "<" + t + " " + attrs + ">" + inner + "</" + t + ">";
const group = (transform, inner) => tag("g", 'transform="' + transform + '"', inner);
const P = (d, fill = navy, stroke = "none", w = 0) =>
  '<path d="' +
  d +
  '" fill="' +
  fill +
  '" stroke="' +
  stroke +
  '" stroke-width="' +
  w +
  '" stroke-linecap="round" stroke-linejoin="round"/>';
const L = (d, c = navy, w = 8) => P(d, "none", c, w);
const rect = (x, y, w, h, c, r = 0) =>
  '<rect x="' +
  x +
  '" y="' +
  y +
  '" width="' +
  w +
  '" height="' +
  h +
  '" rx="' +
  r +
  '" fill="' +
  c +
  '"/>';
const ell = (x, y, rx, ry, c = navy) =>
  '<ellipse cx="' + x + '" cy="' + y + '" rx="' + rx + '" ry="' + ry + '" fill="' + c + '"/>';
const dot = (x, y, r, c) => ell(x, y, r, r, c);
const burst = (x, y, size, c = paper, angle = 0) =>
  group(
    "translate(" + x + " " + y + ") rotate(" + angle + ") scale(" + size / 100 + ")",
    P(
      "M0 -100 Q7 -100 14 -68 Q24 -19 76 -12 Q100 -8 100 0 Q100 8 76 12 Q24 19 14 68 Q7 100 0 100 Q-7 100 -14 68 Q-24 19 -76 12 Q-100 8 -100 0 Q-100 -8 -76 -12 Q-24 -19 -14 -68 Q-7 -100 0 -100 Z",
      c,
    ),
  );
const esc = (s) => s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const samples = new Map(),
  summary = [];
function extract(s) {
  if (!samples.has(s)) {
    const { glyphs, paths, upem, sha256 } = JSON.parse(
      execFileSync(binary, ["paths", font, s], { encoding: "utf8" }),
    );
    if (upem !== 1000) throw Error("Expected the Knotbit 1000-unit em");
    const drawing = glyphs
      .map((g) => `<path transform="translate(${g.x} ${g.y_offset})" d="${paths[g.id] ?? ""}"/>`)
      .join("");
    const width = glyphs.reduce((n, g) => n + g.advance, 0);
    samples.set(s, { paths: drawing, width });
    summary.push({ text: s, advance: width, sha256 });
  }
  return samples.get(s);
}
function type(s, x, y, em, c = navy, anchor = "start", max = Infinity, extra = "") {
  const { paths, width } = extract(s);
  const a = Math.min(em / 1000, max / width);
  x -= width * a * { middle: 0.5, end: 1, start: 0 }[anchor];
  return tag(
    "g",
    'fill="' +
      c +
      '" ' +
      extra +
      ' transform="translate(' +
      x +
      " " +
      y +
      ") scale(" +
      a +
      " " +
      -a +
      ')"',
    "<title>" + esc(s) + "</title>" + paths,
  );
}
const fit = (s, x, y, w, c, anchor = "start") => type(s, x, y, 1e5, c, anchor, w);
function page(name, w, h, title, content) {
  const svg =
    '<svg xmlns="http://www.w3.org/2000/svg" width="' +
    w +
    '" height="' +
    h +
    '" viewBox="0 0 ' +
    w +
    " " +
    h +
    '"><title>' +
    esc(title) +
    "</title>" +
    content +
    "</svg>";
  fs.writeFileSync(path.join(out, name + ".svg"), svg);
}
const logo = (x, y, scale = 1) =>
  group(
    "translate(" + x + " " + y + ") scale(" + scale + ")",
    P("M0 23 Q0 0 23 0 H42 V17 Q42 41 18 41 H0Z", lime) +
      P("M49 23 Q49 0 72 0 H91 V17 Q91 41 67 41 H49Z", coral),
  );
const tile = (d, c, edge) => group("translate(0 22)", P(d, edge, navy, 14)) + P(d, c, navy, 14);
function poster() {
  let s = rect(0, 0, 1440, 1810, navy);
  s += logo(65, 62, 0.87) + type("PUZZLE TYPE", 161, 96, 40, lime);
  s += type("ABC   +   АБВ", 1375, 96, 40, paper, "end");
  s += fit("KNOTBIT", 720, 376, 1336, paper, "middle");
  // Lavender play field, with the same diagonal rhythm as the O.
  const field =
    "M60 645 Q60 430 275 430 H1296 Q1380 430 1380 514 V1050 Q1380 1265 1165 1265 H144 Q60 1265 60 1181Z";
  s +=
    '<defs><clipPath id="field">' +
    P(field) +
    '</clipPath><pattern id="grain" patternUnits="userSpaceOnUse" width="55" height="55">' +
    dot(9, 9, 3.4, "#9899F5") +
    "</pattern></defs>";
  s += P(field, lilac) + P(field, "url(#grain)");
  s += tag("g", 'clip-path="url(#field)"', P("M60 1150 Q670 1000 1380 1138 V1265 H60Z", "#9696F6"));
  s += ell(450, 1152, 245, 24, blue) + ell(983, 1150, 235, 24, blue);
  // Orbit behind the pieces.
  s +=
    '<path d="M-75 855 C-27 293 1560 255 1237 868 C937 1332 25 1171 174 800" fill="none" stroke="' +
    paper +
    '" stroke-width="7" stroke-dasharray="14 22" stroke-linecap="round" clip-path="url(#field)" opacity=".72"/>';
  s +=
    burst(206, 552, 42, ice, 12) +
    burst(1243, 572, 62, lime, 7) +
    burst(1165, 522, 20, paper, -14) +
    burst(131, 974, 33, paper) +
    burst(1281, 958, 36, paper, 14);
  s += dot(117, 755, 12, coral) + dot(1120, 1206, 14, lime) + dot(256, 1220, 10, paper);
  // Feet and energetic stepping poses.
  s += L(
    "M347 986 Q349 1082 294 1116 M510 988 Q526 1065 615 1090 M921 997 Q877 1060 864 1115 M1058 1003 Q1160 1030 1204 1086",
    navy,
    47,
  );
  s += P(
    "M327 1103 Q332 1132 303 1139 L223 1149 Q180 1151 192 1119 Q207 1078 274 1072 Q319 1070 327 1103Z",
  );
  s += P(
    "M592 1073 Q622 1031 666 1035 Q712 1040 688 1078 L633 1138 Q608 1160 576 1127 Q557 1103 592 1073Z",
  );
  s += P(
    "M890 1116 Q897 1144 847 1146 H766 Q729 1145 751 1108 Q775 1070 848 1082 Q884 1088 890 1116Z",
  );
  s += P(
    "M1172 1097 Q1164 1069 1195 1036 Q1231 996 1270 1009 Q1300 1018 1285 1047 L1222 1110 Q1188 1133 1172 1097Z",
  );
  const d =
    "M-219 -38 Q-219 -218 -39 -218 H132 Q212 -218 212 -138 V-89 Q212 -71 230 -77 C365 -136 365 136 230 77 Q212 71 212 89 V108 Q212 216 104 216 H-131 Q-219 216 -219 128Z";
  let a = tile(d, lime, "#A3BC4D") + L("M-177 -65 Q-169 -173 -51 -176", "#F8FFBB", 17);
  a += ell(-42, -30, 31, 69) + ell(62, -30, 31, 69);
  a += dot(-33, -61, 9, ice) + dot(71, -61, 9, ice);
  a += L("M-43 76 Q8 136 66 73", navy, 17);
  a += ell(-119, 46, 33, 16, coral) + ell(137, 46, 33, 16, coral);
  s += group("translate(403 798) rotate(-11)", a);
  const e =
    "M-212 -127 Q-212 -216 -123 -216 H127 Q217 -216 217 -126 V42 Q217 216 43 216 H-141 Q-212 216 -212 145 V96 Q-212 69 -179 83 C-28 144 -28 -144 -179 -83 Q-212 -69 -212 -96Z";
  let b = tile(e, coral, "#C54D43") + L("M-144 -165 H-51", "#FFB494", 16);
  b += ell(-4, -61, 30, 60) + dot(3, -85, 9, ice);
  b += L("M85 -71 Q133 -51 148 -15 L82 -11", navy, 17);
  b += P("M-17 37 Q-22 20 -1 21 H113 Q132 21 126 44 Q107 121 52 121 Q0 121 -17 37Z");
  b += P("M15 85 Q49 48 94 79 Q80 106 53 106 Q29 106 15 85Z", "#FFB894");
  b += ell(151, 41, 26, 14, "#F8574A");
  s += group("translate(1001 819) rotate(9)", b);
  s += L(
    "M152 696 L117 661 M182 655 L168 622 M1257 735 L1304 711 M1271 784 L1324 778 M1266 835 L1300 853",
    navy,
    12,
  );
  s += group(
    "translate(714 572) rotate(10)",
    type(
      "★",
      0,
      51,
      171,
      lime,
      "middle",
      250,
      'stroke="' + navy + '" stroke-width="87" paint-order="stroke"',
    ),
  );
  s += burst(768, 686, 26, paper, -6) + burst(719, 925, 35, ice, 4);
  s += fit("ЕЩЁ ХОД!", 720, 1534, 1287, lime, "middle");
  s += L("M68 1608 H1372", "#565873", 3);
  s += type("ONE MORE MOVE!", 65, 1726, 78, paper);
  s += type("★★☆", 1377, 1730, 104, coral, "end");
  page("knotbit", 1440, 1810, "Knotbit • ЕЩЁ ХОД! • One more move!", s);
}

function sheet() {
  const latin = ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ"];
  const russian = ["АБВГДЕЁЖЗИЙ", "КЛМНОПРСТУФ", "ХЦЧШЩЪЫЬЭЮЯ"];
  const digits = "0123456789";
  const marks = [".,:;…!?'\"`«»()[]{}<>/\\|_~^", "#№$%&*@+-−×÷=–—←↑→↓★☆"];
  const chars = " " + [...latin, ...russian, digits, ...marks].join("");
  if (new Set(chars).size !== 117 || chars.length !== 117)
    throw Error("Check repertoire " + chars.length + " " + chars);
  let s = rect(0, 0, 1440, 1810, paper);
  s += rect(0, 0, 1440, 150, navy) + logo(65, 53, 1.06);
  s += type("KNOTBIT", 184, 99, 74, paper) + type("117 CHARACTERS", 1375, 93, 48, lime, "end");
  const band = (a, b, y, c = navy) => type(a, 66, y, 37, c) + type(b, 1374, y, 37, c, "end");
  const block = (arr, y, dy, c = navy) => {
    const scale = 1308e3 / Math.max(...arr.map((k) => extract(k).width));
    return arr.map((k, i) => type(k, 62, y + i * dy, scale, c)).join("");
  };
  s += band("LATIN", "26", 221);
  s += block(latin, 365, 132);
  s += L("M68 552 H1372", navy, 3);
  s += band("CYRILLIC", "33", 618);
  s += block(russian, 756, 145);
  s += rect(0, 1112, 1440, 316, lime);
  s += band("TABULAR DIGITS", "614 UNITS", 1181);
  s += fit(digits, 720, 1368, 1318, navy, "middle");
  s += rect(0, 1428, 1440, 382, navy);
  s += band("PUNCTUATION AND SYMBOLS", "47 + SPACE", 1507, coral);
  s += block(marks, 1623, 118, paper);
  page("repertoire", 1440, 1810, "Knotbit • All 117 characters", s);
}
function gameplay() {
  let s = rect(0, 0, 1440, 1180, navy);
  s +=
    logo(64, 59, 0.92) +
    type("KNOTBIT", 172, 96, 49, paper) +
    type("SCORE TEST", 1374, 96, 40, lime, "end");
  s += fit("УРОВЕНЬ 04", 720, 316, 1327, lime, "middle");
  s += type("TIME  08:30", 65, 451, 91, paper) + type("СЧЁТ  +1240", 1375, 451, 91, paper, "end");
  s += rect(0, 535, 1440, 333, lilac);
  s += fit("PLAY AGAIN?", 62, 756, 1060, navy);
  s += type("→", 1375, 761, 278, navy, "end");
  s += type("TA  AV  WAY  ИГРА  СТАРТ  КАРТА", 63, 969, 62, paper);
  s += type("МАРАТ_04   СЧЁТ 12,450   ИЗ 45 ХОДОВ ОСТАЛОСЬ 5", 65, 1047, 40, coral);
  s += type(
    "LEVEL 04   0123456789   МАЙ 44   ЁЖИК   ДРУЗЬЯ   0OО0   1I   3З   4Ч   8В",
    65,
    1111,
    25,
    paper,
  );
  page("mixed", 1440, 1180, "Knotbit • Timers, scores, names and mixed lettering", s);
}
poster();
sheet();
gameplay();
fs.writeFileSync(path.join(out, "samples.json"), JSON.stringify(summary, null, 2) + "\n");
