// Painted at build-independent native resolution, with no asset downloads.
function paintForest() {
  // Pine Post. Original 416 × 163 background, painted into native pixels.
  let g = document.getElementById("background").getContext("2d", { alpha: false });
  let seed = 2344;
  function rnd(n) {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return Math.floor((seed / 4294967296) * n);
  }
  function pick(list) {
    return list[rnd(list.length)];
  }
  function box(c, x, y, w = 1, h = 1) {
    g.fillStyle = c;
    g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
  }
  function line(c, x, y, x1, y1, w = 1) {
    let n = Math.max(Math.abs(x1 - x), Math.abs(y1 - y));
    for (let i = 0; i <= n; i++) box(c, x + ((x1 - x) * i) / n, y + ((y1 - y) * i) / n, w, w);
  }
  function oval(c, x, y, w, h) {
    for (let j = -h; j <= h; j++) {
      let z = Math.floor(w * Math.sqrt(1 - (j / (h + 0.34)) ** 2));
      box(c, x - z, y + j, 2 * z + 1);
    }
  }
  function poly(c, ...a) {
    let ys = a.filter((v, i) => i % 2);
    for (let y = Math.min(...ys); y < Math.max(...ys); y++) {
      let hits = [];
      for (let i = 0; i < a.length; i += 2) {
        let j = (i + 2) % a.length;
        if (a[i + 1] > y != a[j + 1] > y)
          hits.push(Math.round(a[i] + ((a[j] - a[i]) * (y - a[i + 1])) / (a[j + 1] - a[i + 1])));
      }
      hits.sort((a, b) => a - b);
      for (let k = 0; k < hits.length; k += 2) box(c, hits[k], y, hits[k + 1] - hits[k]);
    }
  }
  function panel(c, x, y, w, h, r = 3) {
    box(c, x + r, y, w - 2 * r, h);
    box(c, x, y + r, w, h - 2 * r);
    if (r > 1) box(c, x + 1, y + 1, w - 2, h - 2);
  }
  const ink = "#302037",
    bark = "#613142",
    wine = "#45263b",
    wood = "#894337",
    mid = "#a85236",
    amber = "#c97437",
    apricot = "#ed9550",
    gold = "#f7bf54",
    sun = "#ffe28b",
    cloud = "#fff6cc",
    grass = ["#163943", "#1e504c", "#287058", "#459351", "#76af49", "#bacc52", "#ebde74"],
    blue = ["#182d41", "#1e4851", "#23645c", "#39886b", "#6eae69", "#afd681", "#e7eb97"],
    ruby = ["#62243c", "#a23139", "#d64634", "#f7753b", "#f9a049"],
    teal = ["#163344", "#14545a", "#1a7470", "#2e9b80", "#76be86"];
  function leaf(c, x, y, s = 1) {
    box(c, x, y, 2 * s, s);
    box(c, x + s, y - s, 2 * s, s);
  }
  function twinkle(x, y, c = cloud) {
    box(c, x - 1, y, 3);
    box(c, x, y - 2, 1, 5);
  }
  function bush(x, y, w, h, shade, pal = grass) {
    oval(pal[shade], x, y, w, h);
    for (let j = 0; j < 9; j++) {
      let xx = x + rnd(w * 2) - w,
        yy = y - h + rnd(h + 1);
      oval(pal[shade], xx, yy, 3 + rnd(6), 2 + rnd(4));
    }
    for (let j = 0; j < w; j++) {
      let xx = x + rnd(2 * w) - w,
        yy = y - h + rnd(h + 2) - 2;
      leaf(pal[shade + 1 + rnd(2)], xx, yy, rnd(5) === 0 ? 2 : 1);
    }
  }
  function reed(x, y, shade = 1, pal = grass) {
    let h = 3 + rnd(8),
      d = rnd(5) - 2;
    line(pal[shade], x, y, x + d, y - h, 1);
    for (let j = 1; j < h; j += 2)
      leaf(pal[shade + 1 + rnd(2)], x + Math.round((d * j) / h) + (j % 4 === 1 ? -2 : 0), y - j);
  }
  function flecks(n, x, y, w, h, colors) {
    for (let k = 0; k < n; k++) box(pick(colors), x + rnd(w), y + rnd(h), 1 + rnd(4), 1);
  }
  // Soft distant wood and the low summer sun.
  box("#ffe793", 0, 0, 416, 248);
  for (let k = 0; k < 38; k++)
    oval(pick(["#fff2a2", "#fff5bd", "#ffda77"]), rnd(416), rnd(63), 8 + rnd(28), 2 + rnd(4));
  for (let k = 0; k < 90; k++)
    oval(
      pick(["#f9cd60", "#cbd464", "#dde578", "#ecc664"]),
      rnd(416),
      50 + rnd(33),
      9 + rnd(20),
      9 + rnd(12),
    );
  for (let k = 0; k < 12; k++) {
    let x = k * 38 + rnd(13),
      c = pick(["#c8bf61", "#b5c561", "#cecd66"]);
    box(c, x, 0, 4 + rnd(6), 109);
    line(c, x, 56, x - 23, 12, 3);
  }
  for (let i = 0; i < 27; i++) bush(16 * i, 100, 8 + rnd(9), 7 + rnd(13), 4, blue);
  for (let [x, w] of [
    [2, 12],
    [29, 10],
    [211, 13],
    [239, 18],
    [273, 8],
    [327, 8],
    [359, 18],
    [391, 14],
  ]) {
    let c = x === 273 || x === 327 ? "#74a66a" : "#437e66";
    poly(c, x - 5, 117, x, 68, x - 4, 0, x + w, 0, x + w - 1, 71, x + w + 8, 115);
    line(c, x, 52, x - 23, 21, Math.ceil(w / 2));
    line(c, x + w - 3, 30, x + 31, -2, 4);
    box("#9bb461", x + w - 3, 0, 2, 62);
    for (let i = 0; i < 8; i++) box("#679664", x + rnd(w - 3), rnd(79), 1 + rnd(2), 4 + rnd(25));
  }
  for (let k = 0; k < 25; k++) bush(18 * k, 110, 9 + rnd(9), 9 + rnd(10), 3);
  for (let k = 0; k < 38; k++) bush(12 * k, 14 + rnd(16), 10 + rnd(20), 10 + rnd(14), 3);
  for (let k = 0; k < 26; k++) bush(16 * k, rnd(11), 13 + rnd(12), 13 + rnd(9), 2);
  for (let k = 0; k < 35; k++)
    leaf(pick([sun, "#f6ee8e", "#e4d649"]), 188 + rnd(208), 16 + rnd(59));
  g.globalAlpha = 0.17;
  for (let [x, w] of [
    [277, 12],
    [301, 5],
    [343, 25],
    [383, 6],
  ]) {
    poly("#fff5a8", x, -1, x + w, -1, x + w - 98, 146, x - 110, 146);
  }
  g.globalAlpha = 1;
  // Path winds out through a small fence.
  box(grass[4], 0, 114, 416, 100);
  oval(grass[5], 308, 120, 110, 9);
  flecks(240, 0, 114, 416, 61, [grass[3], grass[2], grass[5], grass[6]]);
  poly(
    "#e3ad58",
    101,
    139,
    227,
    132,
    317,
    128,
    337,
    117,
    342,
    118,
    337,
    131,
    283,
    144,
    312,
    178,
    68,
    175,
  );
  poly("#f7c673", 119, 144, 257, 136, 322, 126, 337, 118, 320, 130, 260, 143, 297, 173, 91, 173);
  flecks(88, 112, 144, 165, 25, ["#c88349", "#fadd8d", "#dfa159"]);
  for (let x of [317, 345, 373]) {
    line(wood, x, 107, x + 27, 104, 4);
    line(apricot, x, 107, x + 27, 104);
  }
  for (let x of [317, 345, 373, 401]) {
    box(wine, x - 1, 99, 7, 19);
    box(mid, x, 98, 5, 18);
    box(apricot, x, 98, 5, 2);
    box(amber, x, 98, 2, 16);
    box(wine, x + 2, 106, 2);
  }
  // Framing trunks, stripes of bark.
  function tree(x, y, w, texture) {
    poly(
      ink,
      x - w + 12,
      -2,
      x + w - 13,
      -2,
      x + w - 11,
      y - 54,
      x + w - 5,
      y - 25,
      x + w + 12,
      y - 7,
      x + w + 17,
      y,
      x - w - 12,
      y,
      x - w - 2,
      y - 24,
      x - w + 8,
      y - 68,
    );
    poly(
      wine,
      x - w + 15,
      -2,
      x + w - 16,
      -2,
      x + w - 14,
      y - 53,
      x + w - 8,
      y - 23,
      x + w + 9,
      y - 6,
      x - w - 9,
      y - 4,
      x - w + 2,
      y - 23,
      x - w + 11,
      y - 68,
    );
    for (let i = x - w + 16; i < x + w - 16; i += 6) {
      let skew = Math.round(((i - x) / w) * 9),
        c = pick(texture);
      poly(
        c,
        i,
        -1,
        i + 4 + rnd(4),
        -1,
        i + 4 + rnd(5),
        y - 50,
        i + skew + 5,
        y - 18,
        i + 2 * skew + 5,
        y - 6,
        i + skew,
        y - 12,
        i + skew,
        y - 23,
        i,
        y - 61,
      );
      for (let j = 0; j < 5; j++)
        box(pick([wine, bark, wood]), i + rnd(6), rnd(y - 56), 1 + rnd(2), 4 + rnd(16));
    }
  }
  tree(421, 135, 48, [bark, bark, wine, wood]);
  for (let x of [365, 385, 399, 418]) bush(x, 132, 13, 12 + rnd(8), 1);
  for (let k = 0; k < 9; k++) bush(358 + rnd(62), rnd(43), 13, 10, rnd(3));
  for (let x of [239, 252, 374, 388, 396]) {
    let y = 15 + rnd(10),
      h = 17 + rnd(34);
    line(grass[1], x, y, x, y + h);
    for (let k = 0; k < h; k += 4) leaf(grass[1 + rnd(3)], x - 2 + rnd(3), y + k);
  }
  tree(125, 140, 95, [wood, bark, mid, bark, wood]);
  for (let k = 0; k < 17; k++) bush(26 + rnd(191), 14 + rnd(17), 10 + rnd(9), 7 + rnd(9), rnd(3));
  for (let k = 0; k < 14; k++) bush(-10 + rnd(49), 128 + rnd(9), 12, 12 + rnd(16), 1);
  for (let k = 0; k < 9; k++) bush(198 + rnd(38), 136 - rnd(4), 9, 6 + rnd(10), 2);
  // Timber steps.
  oval("#995436", 114, 144, 69, 6);
  for (let j = 0; j < 2; j++) {
    let x = 71 - 6 * j,
      y = 133 + j * 6,
      w = 78 + 12 * j;
    panel(wine, x, y, w, 9, 2);
    box(wood, x + 2, y + 1, w - 4, 5);
    box(amber, x + 2, y + 1, w - 4, 2);
    flecks(9, x + 3, y + 1, w - 8, 2, [apricot, mid]);
  }
  // Round teal door with brass trim, letter slot and handle.
  function arch(c, x, y, w, h) {
    oval(c, x, y, w, w);
    box(c, x - w, y, 2 * w + 1, h);
  }
  arch(ink, 110, 97, 35, 39);
  arch(wood, 110, 97, 32, 37);
  arch(amber, 110, 97, 31, 36);
  arch(wine, 110, 97, 28, 36);
  arch(teal[0], 110, 97, 26, 35);
  arch(teal[2], 110, 97, 24, 34);
  for (let x = 92; x <= 130; x += 7) {
    let y = 98 - Math.floor(Math.sqrt(24 * 24 - (x - 110) ** 2));
    box(teal[0], x, y, 1, 131 - y);
    box(teal[3], x + 1, y, 1, 131 - y);
  }
  for (let x = 0; x < 38; x++) {
    let xx = 89 + rnd(43),
      yy = 91 + rnd(38);
    box(pick([teal[1], teal[3]]), xx, yy, 1, 1 + rnd(3));
  }
  for (let y of [91, 118]) {
    panel(wine, 85, y, 13, 5, 2);
    box(amber, 86, y + 1, 10, 2);
    box(sun, 87, y + 1, 2, 2);
    box(gold, 95, y + 1, 1);
  }
  panel(wine, 97, 99, 27, 8, 2);
  box(amber, 98, 100, 25, 5);
  box(sun, 99, 100, 23);
  box(wine, 100, 102, 21, 2);
  oval(wine, 126, 114, 5, 6);
  oval(gold, 126, 113, 4, 4);
  oval(amber, 126, 114, 3, 3);
  box(cloud, 124, 111, 3, 2);
  function pane(x, y, r) {
    oval(ink, x, y + 1, r + 4, r + 4);
    oval(amber, x, y, r + 2, r + 2);
    oval(wine, x, y, r + 1, r + 1);
    oval(apricot, x, y, r - 1, r - 1);
    oval(sun, x, y + 1, r - 2, r - 2);
    oval(cloud, x - 1, y + 2, r - 4, r - 4);
    box(wine, x - 1, y - r, 2, 2 * r + 1);
    box(wine, x - r, y - 1, 2 * r + 1, 2);
  }
  pane(174, 92, 14);
  panel(wine, 153, 107, 42, 5, 2);
  box(amber, 154, 107, 39, 2);
  for (let x = 155; x < 195; x += 7) reed(x, 107, 2);
  for (let x of [158, 181, 187, 193]) oval(pick([gold, ruby[3], cloud]), x, 100 + rnd(4), 2, 1);
  pane(110, 85, 7);
  // Signboard under a mossy, flame-red canopy.
  for (let x of [65, 184]) {
    box(ink, x, 3, 6, 31);
    box(amber, x + 2, 3, 2, 28);
  }
  poly(ink, 25, 40, 38, 20, 51, 15, 198, 15, 211, 20, 225, 40);
  poly(ruby[1], 29, 38, 42, 19, 53, 17, 196, 17, 210, 21, 221, 38);
  for (let k = 0; k < 17; k++) {
    let x = 44 + k * 10,
      d = Math.round((k - 8) * 1.6);
    line(ruby[2], x, 20, x + d, 34, 7);
    line(ruby[3], x, 21, x + d, 35, 2);
    oval(wine, x + d + 3, 38, 6, 4);
    oval(ruby[2], x + d + 3, 36, 5, 3);
    box(ruby[3], x + d, 35, 5, 2);
  }
  for (let k = 0; k < 23; k++) bush(46 + rnd(155), 16 + rnd(5), 5 + rnd(7), 3 + rnd(4), 1 + rnd(2));
  panel(ink, 41, 25, 171, 42, 5);
  panel(wood, 43, 27, 167, 37, 4);
  panel(apricot, 44, 27, 165, 35, 3);
  panel(wine, 46, 29, 161, 31, 3);
  panel("#844032", 47, 30, 159, 29, 3);
  flecks(39, 50, 32, 150, 25, [wood, "#743734", mid]);
  for (let x of [49, 202])
    for (let y of [32, 55]) {
      box(wine, x, y + 1, 2, 2);
      box(gold, x, y, 2, 2);
      box(cloud, x, y);
    }
  for (let x of [36, 211]) {
    box(wine, x - 2, 39, 4, 19);
    panel(ink, x - 7, 54, 14, 19, 3);
    panel(amber, x - 5, 56, 10, 14, 2);
    box(sun, x - 4, 58, 8, 9);
    box(cloud, x - 3, 59, 4, 7);
    box(wood, x - 5, 62, 10);
    box(wine, x - 1, 56, 2, 13);
    box(gold, x - 1, 71, 2, 2);
  }
  // Red pillar box. The little flag points to the forest path.
  function envelope(x, y, w, h) {
    panel(wine, x, y, w, h, 2);
    box(apricot, x + 1, y + 1, w - 2, h - 2);
    box(cloud, x + 1, y + 1, w - 2, h - 3);
    line(mid, x + 1, y + 2, x + Math.floor(w / 2), y + Math.floor(h / 2) + 1);
    line(mid, x + w - 2, y + 2, x + Math.floor(w / 2), y + Math.floor(h / 2) + 1);
  }
  oval(grass[2], 290, 142, 29, 5);
  box(ink, 281, 109, 14, 34);
  box(wood, 283, 109, 10, 32);
  box(amber, 283, 112, 3, 29);
  panel(ink, 265, 95, 49, 22, 3);
  panel(wine, 263, 82, 48, 31, 6);
  for (let [c, d] of [
    [ink, 0],
    [ruby[1], 2],
    [ruby[2], 4],
  ]) {
    oval(c, 279, 92, 16 - d, 15 - d);
    oval(c, 296, 92, 16 - d, 15 - d);
    box(c, 279, 77 + d, 17, 17);
    box(c, 263 + d, 91, 50 - 2 * d, 23 - d);
  }
  box(ruby[1], 265, 102, 46, 10);
  box(ruby[0], 266, 109, 44, 3);
  box(ruby[3], 281, 80, 16, 3);
  box(apricot, 283, 80, 7);
  oval(ink, 279, 92, 14, 14);
  box(ink, 265, 92, 29, 20);
  oval(apricot, 279, 92, 12, 12);
  box(apricot, 267, 92, 25, 18);
  oval(ruby[2], 279, 92, 11, 11);
  box(ruby[2], 268, 92, 23, 17);
  box(ruby[1], 268, 105, 23, 4);
  panel(ink, 269, 91, 21, 6, 2);
  box(wine, 270, 93, 19, 3);
  envelope(270, 94, 19, 12);
  box(wine, 299, 69, 5, 30);
  box(gold, 300, 70, 2, 26);
  oval(wine, 301, 98, 4, 4);
  oval(gold, 301, 97, 3, 3);
  box(cloud, 299, 95, 2, 2);
  panel(ink, 299, 64, 18, 13, 2);
  box(ruby[3], 300, 66, 15, 9);
  box(ruby[2], 301, 68, 14, 6);
  box(apricot, 301, 66, 14);
  for (let x of [269, 272, 275, 295, 298, 300, 302, 305, 312]) reed(x, 144 + rnd(3));
  function mushroom(x, y, s) {
    oval(ink, x, y - s, 2 * s, 3 * s);
    oval("#f7be76", x, y - s, s, 3 * s);
    box(cloud, x - 1, y, 2, 2 * s);
    oval(wine, x, y - 3 * s, 4 * s, 3 * s);
    oval(ruby[2], x, y - 3 * s, 4 * s - 1, 3 * s - 1);
    box(wine, x - 4 * s, y - s, 8 * s + 1, s);
    box(ruby[1], x - 4 * s + 1, y - 2 * s, 8 * s - 1, s);
    box(cloud, x - s, y - 5 * s, s * 2, s);
    box(cloud, x - 3 * s + 1, y - 3 * s, s, s);
    box(sun, x + 2 * s, y - 4 * s, s, s);
  }
  for (let k = 0; k < 11; k++) bush(8 * k, 157 + rnd(9), 11, 8 + rnd(9), k % 3);
  for (let k = 0; k < 12; k++) bush(325 + 8 * k, 154 + rnd(9), 10, 10 + rnd(8), k % 3);
  for (let i = 0; i < 43; i++) {
    let x = i % 2 === 0 ? rnd(85) : 341 + rnd(75),
      y = 141 + rnd(25);
    reed(x, y, 2);
    oval(pick([cloud, apricot, gold, "#ffa98b"]), x, y - 8, 1, 1);
  }
  for (let [x, y, s] of [
    [43, 146, 3],
    [59, 150, 2],
    [23, 158, 1],
    [315, 145, 2],
    [344, 149, 3],
    [364, 151, 1],
  ])
    mushroom(x, y, s);
  for (let k = 0; k < 31; k++) {
    let x = rnd(416),
      y = 152 + rnd(26);
    if (x < 85 || x > 304) {
      reed(x, y, rnd(3));
      leaf(grass[5], x, y - 4);
    }
  }
  for (let [x, y] of [
    [23, 80],
    [15, 70],
    [223, 66],
    [263, 55],
    [338, 71],
    [373, 102],
    [311, 122],
    [82, 139],
    [234, 132],
    [330, 97],
    [220, 14],
  ])
    twinkle(x, y);
  // Fox courier in a spruce cap, facing right.
  const fur = "#e86d32",
    light = "#ff9942",
    shadow = "#b74232",
    bone = "#ffd99e";
  oval("#b77942", 195, 154, 35, 5);
  oval("#8d4a36", 190, 154, 23, 3);
  poly(ink, 184, 152, 163, 152, 151, 145, 144, 135, 141, 120, 150, 125, 165, 126, 178, 135);
  poly(fur, 182, 150, 164, 150, 153, 144, 146, 135, 144, 124, 150, 127, 164, 128, 176, 136);
  poly(shadow, 181, 150, 163, 150, 154, 144, 161, 144, 171, 143, 177, 140);
  poly(light, 145, 126, 165, 128, 174, 136, 163, 133, 156, 131);
  poly(
    cloud,
    144,
    124,
    150,
    127,
    162,
    128,
    159,
    131,
    162,
    134,
    156,
    134,
    159,
    138,
    155,
    138,
    154,
    144,
    147,
    136,
  );
  for (let x of [182, 201]) {
    panel(ink, x, 141, 14, 14, 3);
    box(shadow, x + 2, 142, 9, 7);
    box(wood, x + 2, 150, 9, 2);
    box(amber, x + 4, 150, 6);
  }
  panel(ink, 175, 120, 41, 26, 7);
  panel(teal[2], 177, 122, 37, 22, 5);
  box(teal[1], 178, 139, 35, 5);
  box(gold, 197, 137, 3, 3);
  line(ink, 184, 126, 207, 142, 4);
  line(mid, 185, 126, 206, 141, 3);
  panel(ink, 168, 132, 20, 17, 4);
  panel(wood, 170, 134, 16, 13, 2);
  box(amber, 170, 134, 16, 6);
  box(gold, 177, 139, 3, 4);
  for (let x of [171, 204]) {
    poly(ink, x - 2, 109, x - 3, 86, x, 81, x + 6, 84, x + 19, 103);
    poly(fur, x, 106, x - 1, 87, x + 1, 84, x + 6, 87, x + 17, 105);
    poly(wine, x + 3, 105, x + 2, 90, x + 11, 103);
  }
  poly(
    ink,
    171,
    97,
    195,
    93,
    219,
    99,
    221,
    108,
    227,
    111,
    224,
    115,
    228,
    117,
    218,
    125,
    204,
    130,
    184,
    130,
    171,
    125,
    164,
    117,
    167,
    115,
    164,
    110,
    170,
    108,
  );
  poly(
    fur,
    173,
    97,
    195,
    95,
    217,
    100,
    219,
    109,
    224,
    111,
    221,
    115,
    225,
    117,
    217,
    123,
    204,
    128,
    184,
    128,
    173,
    124,
    167,
    117,
    170,
    115,
    167,
    111,
    172,
    109,
  );
  poly(
    light,
    176,
    101,
    217,
    101,
    219,
    109,
    224,
    111,
    221,
    115,
    225,
    117,
    206,
    124,
    190,
    122,
    179,
    116,
  );
  poly(
    cloud,
    168,
    117,
    180,
    115,
    194,
    119,
    202,
    115,
    209,
    115,
    215,
    117,
    224,
    117,
    217,
    123,
    204,
    128,
    185,
    128,
    173,
    123,
  );
  for (let x of [190, 211]) {
    panel(ink, x, 107, 4, 8, 1);
    box(cloud, x + 2, 108);
    box("#ef7461", x - 3, 116, 6, 2);
  }
  panel(wine, 201, 115, 7, 4, 1);
  box(ink, 203, 118, 3, 2);
  box(ink, 204, 119, 1, 3);
  box(ink, 201, 122, 3);
  box(ink, 205, 122, 3);
  box(ink, 200, 121);
  box(ink, 208, 121);
  oval(ink, 191, 93, 21, 9);
  oval(teal[2], 191, 92, 19, 7);
  box(teal[3], 181, 86, 18, 2);
  box(teal[4], 180, 88, 9);
  panel(ink, 174, 95, 46, 8, 3);
  panel(teal[0], 176, 96, 42, 5, 2);
  box(teal[2], 178, 96, 37, 2);
  oval(wine, 196, 94, 6, 6);
  oval(gold, 196, 94, 5, 5);
  leaf(teal[1], 194, 95);
  leaf(teal[1], 196, 93);
  panel(ink, 210, 132, 16, 11, 3);
  box(fur, 212, 134, 11, 7);

  // Reusable miniature illustrations. One canvas pixel is a letter-grid cell.
  function miniature(id, draw) {
    const original = g;
    g = document.getElementById(id).getContext("2d");
    draw();
    g = original;
  }
  miniature("mail", () => envelope(0, 0, 21, 13));
  miniature("flight", () => envelope(0, 0, 22, 14));
  miniature("paw", () => {
    panel(wine, 0, 0, 10, 9, 3);
    panel(ink, 2, 1, 7, 6, 2);
    box(mid, 2, 1, 5, 2);
  });
  function yellowStar(x, y) {
    poly(
      wine,
      x + 8,
      y,
      x + 11,
      y + 5,
      x + 17,
      y + 6,
      x + 13,
      y + 10,
      x + 14,
      y + 16,
      x + 8,
      y + 13,
      x + 2,
      y + 16,
      x + 3,
      y + 10,
      x - 1,
      y + 6,
      x + 5,
      y + 5,
    );
    poly(
      amber,
      x + 8,
      y + 2,
      x + 10,
      y + 6,
      x + 15,
      y + 7,
      x + 11,
      y + 10,
      x + 12,
      y + 14,
      x + 8,
      y + 12,
      x + 4,
      y + 14,
      x + 5,
      y + 10,
      x + 1,
      y + 7,
      x + 6,
      y + 6,
    );
    poly(
      gold,
      x + 8,
      y + 2,
      x + 10,
      y + 6,
      x + 15,
      y + 7,
      x + 8,
      y + 11,
      x + 4,
      y + 13,
      x + 5,
      y + 10,
      x + 1,
      y + 7,
      x + 6,
      y + 6,
    );
    box(cloud, x + 7, y + 6, 3, 2);
    box(sun, x + 5, y + 8, 2);
  }
  miniature("star", () => yellowStar(1, 0));
  miniature("stamp", () => {
    g.translate(-23, -176);
    // A scalloped stamp. An owl with a heart-shaped face.
    box(wood, 26, 179, 43, 50);
    box(cloud, 25, 178, 43, 50);
    for (let x = 26; x < 68; x += 5) {
      box(cloud, x, 176, 3, 2);
      box(cloud, x, 228, 3, 2);
    }
    for (let y = 178; y < 228; y += 5) {
      box(cloud, 23, y, 2, 3);
      box(cloud, 68, y, 2, 3);
    }
    box(wine, 28, 181, 37, 44);
    box(teal[1], 29, 182, 35, 42);
    box(teal[2], 30, 183, 33, 40);
    oval("#ed9752", 50, 196, 10, 10);
    box(sun, 48, 188, 6, 1);
    twinkle(36, 191);
    twinkle(58, 201);
    line(wine, 31, 219, 59, 216, 3);
    line(amber, 31, 218, 59, 215);
    oval(wine, 46, 209, 10, 9);
    oval(amber, 46, 209, 8, 8);
    oval(bone, 46, 209, 5, 7);
    for (let x of [40, 50]) box(gold, x, 216, 3, 3);
    poly(wine, 35, 203, 34, 193, 41, 197, 51, 197, 57, 193, 57, 204);
    oval(wine, 46, 203, 11, 7);
    oval(mid, 46, 203, 9, 6);
    for (let x of [42, 50]) {
      oval(cloud, x, 202, 4, 4);
      oval(ink, x, 202, 2, 2);
      box(cloud, x, 201);
    }
    box(gold, 45, 204, 3, 2);
    box(gold, 46, 206);
    leaf(grass[5], 33, 216);
    leaf(grass[5], 57, 213);
  });
}
