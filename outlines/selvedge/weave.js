// A thread is raised for each crossing in the drawdown. The same repeat
// drives the diagram and both surfaces of the fabric. No external images.
const fabrics = [
  {
    number: "024",
    density: [16, 14],
    weight: 210,
    size: [18, 16],
    warp: ["#b03a24", "#9e3023", "#bd492d", "#b43b2b"],
    weft: ["#f2d6a6", "#f0d9b7", "#f1d1a6"],
    repeat: 24,
    over: (i, j) => ((i % 24 < 12 ? i : 23 - (i % 24)) + j) % 4 < 2,
    en: [
      "Fir branch",
      "Linen",
      "Herringbone",
      "A broken twill in madder and flax. Every twelve ends the diagonal turns back on itself. The narrow blue lines mark the edges of the repeat.",
    ],
    ru: [
      "Ёлочка",
      "Лён",
      "Ломаная саржа",
      "Ломаная саржа из льна. Красную нить окрасили мареной. Через каждые двенадцать нитей основы рубчик меняет направление. Узкие синие полосы отмечают края раппорта.",
    ],
  },
  {
    number: "037",
    density: [20, 20],
    weight: 175,
    size: [16, 16],
    warp: ["#233e5f", "#355272", "#57778a"],
    weft: ["#243a53", "#3c546a", "#516c81"],
    repeat: 8,
    over: (i, j) => (i + j) % 2 === 0,
    en: [
      "Estuary",
      "Cotton",
      "Plain weave",
      "A fine check made from two shades of indigo. Unbleached threads cross in pairs. Follow the rust line through the darkest square to see the plain weave.",
    ],
    ru: [
      "Устье",
      "Хлопок",
      "Полотняное",
      "Мелкая клетка двух оттенков индиго. Небелёные нити идут парами. На тёмном участке по тонкой рыжей полосе хорошо видно полотняное переплетение.",
    ],
  },
  {
    number: "062",
    density: [12, 12],
    weight: 320,
    size: [22, 22],
    warp: ["#274939", "#375846", "#2f5046"],
    weft: ["#e6c681", "#e2bc6f", "#edce8d"],
    repeat: 16,
    over: (i, j) => (Math.abs(8 - (i % 16)) + Math.abs(8 - (j % 16))) % 8 < 4,
    en: [
      "Fieldwork",
      "Wool",
      "Diamond twill",
      "Four threads rise and four fall. Reversing the twill in both directions closes each diamond. Turn the cloth over to find the same pattern in gold.",
    ],
    ru: [
      "Поле",
      "Шерсть",
      "Ромбовая саржа",
      "Четыре нити сверху и четыре снизу. Смена направления саржи по основе и утку замыкает ромбы. На изнанке тот же узор сияет золотом.",
    ],
  },
];

function yarn(n, k, warp) {
  const f = fabrics[n],
    series = warp ? f.warp : f.weft;
  const pick = (k * 653 + (k % 7) * 187 + Math.floor(k / 13) * 41) % series.length;
  if (n === 0 && warp) {
    if ([3, 6, 43, 46].includes(k % 48)) return "#2d3c46";
    if ([4, 5, 44, 45].includes(k % 48)) return "#f9e4be";
  }
  if (n === 1) {
    const x = k % 40;
    if ([6, 7, 10, 11, 27, 28].includes(x)) return "#ede5cf";
    if (x === 8 || x === 9) return "#ac532b";
    if (x > 15 && x < 25) return "#a2b4b3";
    if (x > 32 || x < 3) return "#152d4d";
  }
  return series[pick];
}

function cloth(n, back) {
  const f = fabrics[n],
    width = 1360,
    height = 1200;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d"),
    image = ctx.createImageData(width, height),
    pixels = image.data;
  const sx = [9, 7.6, 11][n],
    sy = (sx * f.density[0]) / f.density[1];
  const cols = Math.floor((width - 130) / sx),
    rows = Math.floor((height - 134) / sy);
  const padX = (width - sx * cols) / 2,
    padY = (height - sy * rows) / 2;
  let seed = 7031;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function thread(k, warp) {
    const rgb = yarn(n, k, warp);
    return {
      r: parseInt(rgb.slice(1, 3), 16),
      g: parseInt(rgb.slice(3, 5), 16),
      b: parseInt(rgb.slice(5), 16),
      w: 0.425 + random() * 0.13,
      shine: 0.9 + random() * 0.19,
      phase: random() * 6,
      start: random() ** 2 * 3.5 + 0.3,
      end: random() ** 2 * 3.1 + 0.5,
    };
  }
  const warp = Array.from({ length: cols }, (_, i) => thread(i, true));
  const weft = Array.from({ length: rows }, (_, i) => thread(i, false));
  for (let y = 0; y < height; y++) {
    const shift = 1.3 * Math.sin(y / 87) + 0.56 * Math.sin(y / 21);
    for (let x = 0; x < width; x++) {
      const index = (y * width + x) * 4;
      // Shallow tension ripples across the cut, and loose ends outside it.
      const edgeX = Math.max(0, Math.abs(x - width / 2) - (width / 2 - padX));
      const edgeY = Math.max(0, Math.abs(y - height / 2) - (height / 2 - padY));
      const u =
        (x - padX + shift + 1.5 * Math.sin(x / 57 + y / 154) + edgeY * 0.32 * Math.sin(x / 9 + y / 28)) / sx;
      const v =
        (y -
          padY +
          2.1 * Math.cos(x / 87 + y / 119) +
          0.7 * Math.sin(x / 19) +
          edgeX * 0.31 * Math.cos(y / 15 + x / 23)) /
        sy;
      const i = Math.floor(u),
        j = Math.floor(v);
      const a = warp[i],
        b = weft[j];
      if (!a && !b) continue;
      const fuzz = (random() - 0.5) * 0.105;
      const dx = u - i - 0.5 + 0.025 * Math.sin(v * 2.2 + i) + fuzz,
        dy = v - j - 0.5 + 0.029 * Math.cos(u * 2.5 + j) - fuzz;
      const hasWarp = a && v >= -a.start && v < rows + a.end && Math.abs(dx) < a.w;
      const hasWeft = b && u >= -b.start && u < cols + b.end && Math.abs(dy) < b.w;
      const above = hasWarp && (!hasWeft || f.over(i, j) !== back);
      if (!hasWarp && !hasWeft) {
        if (!a || !b) continue;
        pixels[index] = 55;
        pixels[index + 1] = 35;
        pixels[index + 2] = 21;
        pixels[index + 3] = 245;
        continue;
      }
      const t = above ? a : b,
        d = (above ? dx : dy) / t.w,
        long = above ? v : u;
      const twist = Math.sin(d * 13 + long * 4.3 + t.phase);
      const nap = (random() - 0.5) * 0.19 + 0.06 * twist;
      const roll = 1 - 0.27 * d * d - 0.14 * d;
      const crown = 1 + 0.067 * Math.cos((above ? dy : dx) * 6);
      const folds = 0.04 * Math.sin(x / 139 + y / 192) + 0.014 * Math.cos(x / 19 + y / 29);
      const light = roll * crown * t.shine + folds + nap;
      const glint = 11 * (1 - d * d) + 6 * twist;
      pixels[index] = t.r * light + glint;
      pixels[index + 1] = t.g * light + glint;
      pixels[index + 2] = t.b * light + glint;
      pixels[index + 3] = 255;
    }
  }
  ctx.putImageData(image, 0, 0);
  return canvas;
}
