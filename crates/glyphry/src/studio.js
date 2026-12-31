const project = JSON.parse($("project").textContent);
const { family, composition } = project;
const multiple = !!project.cuts;
const cuts = new Map((project.cuts ?? [project]).map((data) => [data.key, new Cut(data)]));
const first = cuts.values().next().value;
const chars = Object.keys(first.tiles).filter((c) => c.trim());
const reviewing = project.reviewing ?? !!first.incoming.size;
const groupFile = reviewing ? "reviewed.patch" : multiple ? "family.patch" : "group.patch";
const grid = $("grid"),
  ctx = grid.getContext("2d");
const buttons = new Map(),
  cards = new Map(),
  saved = new Map();
const ink = "#17383a",
  red = "#f37148";
let active = first,
  selected,
  rows,
  cell,
  brush,
  savedFamily,
  cursor = [0, 0],
  keyboard = false,
  customSample = false;
// A private-use symbol has no reliable shape in a system font. Draw its
// current grid at thumbnail size, keeping the code point as its name.
function isPrivate(c) {
  return /\p{Private_Use}/u.test(c);
}
function encodeSample(text) {
  const readable = text.replace(/\p{Private_Use}/gu, (c) => "[" + name(c) + "]");
  return readable.length <= $("sample").maxLength ? readable : text;
}
function sampleText() {
  return $("sample").value.replace(/\[U\+([0-9A-F]{4,6})\]/gi, (token, hex) => {
    const code = Number.parseInt(hex, 16);
    const c = code <= 0x10ffff ? String.fromCodePoint(code) : "";
    return isPrivate(c) && buttons.has(c) ? c : token;
  });
}
function drawIcon(b, c) {
  const art = active.drawing(c) ?? first.drawing(c);
  const canvas = b.querySelector("canvas") ?? document.createElement("canvas");
  if (!art) {
    canvas.remove();
    return;
  }
  const scale = art[0].length <= 16 ? 2 : 1;
  canvas.width = art[0].length * scale;
  canvas.height = 16 * scale;
  paint(canvas.getContext("2d"), art, 0, scale, c === selected ? "#fffaf1" : ink);
  if (!canvas.parentElement) {
    canvas.setAttribute("aria-hidden", "true");
    b.append(canvas);
  }
}
function tileButton(c) {
  const b = document.createElement("button");
  b.textContent = c;
  b.title = name(c);
  b.onclick = () => activate(active, c);
  buttons.set(c, b);
  $("tiles").append(b);
}
function activate(cut, c, newWidth = false) {
  if (!validCharacter(c)) {
    $("new").setCustomValidity("Enter one non-space character or a code like U+E071.");
    $("new").reportValidity();
    return;
  }
  active = cut;
  const previous = newWidth ? undefined : active.drafts.get(c)?.blank[0].length;
  select(c, previous);
  grid.focus({ preventScroll: true });
  if (grid.getBoundingClientRect().top < 0 || grid.getBoundingClientRect().bottom > innerHeight) {
    $(multiple ? "cuts" : reviewing ? "pending" : "tile").scrollIntoView({ block: "start" });
  }
}
function validCharacter(c) {
  return c && [...c].length === 1 && c.trim() && !/[\uD800-\uDFFF]/u.test(c);
}
function select(c, previousWidth) {
  brush = null;
  buttons.get(selected)?.setAttribute("aria-pressed", "false");
  selected = c;
  $("copySpacing").checked = false;
  for (const b of $("pending").children)
    b.setAttribute("aria-pressed", String(b.textContent === c));
  $("new").value = "";
  $("new").setCustomValidity("");
  if (!buttons.has(c)) tileButton(c);
  buttons.get(c).setAttribute("aria-pressed", "true");
  const width = Math.min(64, Math.max(1, Math.round(Number($("width").value) || 8)));
  rows = active.open(c, previousWidth ?? width);
  cursor = [0, 0];
  keyboard = false;
  $("tile").textContent =
    (isPrivate(c) ? "Symbol" : c) +
    "  ·  " +
    rows[0].length +
    " × 16" +
    (multiple ? "  ·  " + active.label : "");
  $("code").textContent = name(c);
  $("insert").hidden = !isPrivate(c);
  if (isPrivate(c)) $("insert").textContent = "Insert " + name(c);
  if (!customSample && !sampleText().includes(c)) {
    $("sample").value = encodeSample([chars[0] || c, c, chars.at(-1) || c, " ", c, c, c].join(""));
  }
  resize();
}
function remember() {
  active.remember(selected);
}
function invalidateStyles() {
  for (const cut of cuts.values()) cut.preview.clear();
}
function update() {
  active.update(selected, rows);
  invalidateStyles();
  render();
}
function resize() {
  cell = Math.max(
    10,
    Math.min(
      multiple ? Math.min(21, Math.max(15, Math.floor((innerHeight - 480) / 16))) : 26,
      Math.floor((grid.parentElement.clientWidth - 16) / rows[0].length),
    ),
  );
  grid.width = cell * rows[0].length;
  grid.height = cell * 16;
  render();
}
function paint(context, tile, x0, scale, color) {
  tile.forEach((line, y) =>
    [...line].forEach((v, x) => {
      if (v === "#") {
        context.fillStyle = color;
        context.fillRect(x0 + x * scale, y * scale, scale, scale);
      }
    }),
  );
}
function drawText(surface, cut, word, scale, dark) {
  // Use ink and pen positions, so overhangs on both ends remain visible.
  const pen = surface.getContext("2d"),
    glyphs = [];
  let x = 0,
    left = 0,
    right = 0;
  for (const c of word) {
    const tile = cut.drawing(c);
    const [advance, shift] = tile ? cut.metric(c) : [8, 0];
    if (tile) {
      for (const line of tile) {
        const start = line.indexOf("#");
        if (start < 0) continue;
        left = Math.min(left, x + shift + start);
        right = Math.max(right, x + shift + line.lastIndexOf("#") + 1);
      }
    }
    glyphs.push([tile, x + shift]);
    x += advance;
  }
  const width = Math.max(x, right) - left;
  // Keep very long lines within canvas backing-store limits.
  const stretch = scale * width > 16384;
  surface.style.width = stretch ? scale * width + "px" : "";
  surface.style.height = stretch ? scale * 16 + "px" : "";
  if (stretch) scale = 1;
  surface.width = scale * width;
  surface.height = scale * 16;
  for (const [tile, origin] of glyphs) {
    if (tile) paint(pen, tile, scale * (origin - left), scale, dark ? "#fff9e9" : ink);
    else {
      pen.fillStyle = red;
      pen.fillRect(scale * (origin - left), scale * 3, 7 * scale, 9 * scale);
    }
  }
}
function preview() {
  const word = [...sampleText().normalize("NFC")];
  drawText($("small"), active, word, 1, false);
  if (multiple && $("peek").offsetWidth) drawText($("mini"), active, word, 1, false);
  drawText($("large"), active, word, Number($("zoom").value), false);
  if (!multiple) drawText($("medium"), active, word, 2, true);
  for (const [cut, { line }] of cards) {
    line.parentNode.toggleAttribute("data-active", cut === active);
    drawText(line, cut, word, 2, true);
  }
}
function start() {
  $("incoming").hidden = !reviewing;
  $("save").hidden = multiple || reviewing;
  $("group").textContent = "Download " + groupFile;
  $("family").textContent = family;
  for (const c of chars) tileButton(c);
  $("sample").value = first.tiles["0"] ? (first.tiles["О"] ? "O0О  105080" : "01:23  105080") : "";
  if (multiple) prepareFamily();
  if (composition) {
    $("incoming").textContent =
      "Accent proposal. Drawing over a composed letter keeps it independent on the next pass. Reset returns to the proposal.";
  }
  const { patch, changes } = collect();
  if (reviewing) {
    const pending = new Set();
    $("pending").hidden = false;
    for (const { cut, target: c, edit } of changes) {
      if (edit) saved.set(c, JSON.stringify(edit));
      if (!validCharacter(c) || pending.has(c)) continue;
      pending.add(c);
      const b = document.createElement("button");
      b.textContent = c;
      b.setAttribute("aria-label", "Review " + identify(c));
      b.onclick = () => activate(cut, c);
      $("pending").append(b);
    }
    $("sample").value = encodeSample([...pending].slice(0, 16).join(" "));
  }
  savedFamily = JSON.stringify(patch);
  const initial = changes.find((e) => validCharacter(e.target));
  active = initial?.cut ?? first;
  select(initial?.target ?? (first.tiles["0"] ? "0" : chars[0] || "A"));
  $("zoom").onchange = preview;
  window.onresize = resize;
}

function render() {
  ctx.fillStyle = "#fffdf5";
  ctx.fillRect(0, 0, grid.width, grid.height);
  paint(ctx, rows, 0, cell, ink);
  ctx.fillStyle = "#b8b6a677";
  for (let y = 0; y < 16; y++) ctx.fillRect(0, y * cell, grid.width, 1);
  for (let x = 0; x < rows[0].length; x++) ctx.fillRect(x * cell, 0, 1, grid.height);
  ctx.fillStyle = red;
  ctx.fillRect(0, 12 * cell - 1, grid.width, 2);
  if (keyboard) {
    ctx.strokeStyle = red;
    ctx.lineWidth = 2;
    ctx.strokeRect(cursor[0] * cell + 2, cursor[1] * cell + 2, cell - 4, cell - 4);
  }
  const tile = active.tiles[selected],
    changed = active.overrides.has(selected);
  const { changes } = collect();
  const updated = new Set(changes.map((e) => e.target));
  for (const b of $("pending").children) {
    if (isPrivate(b.textContent)) drawIcon(b, b.textContent);
  }
  for (const [c, b] of buttons) {
    if (isPrivate(c)) drawIcon(b, c);
    if (b.hasAttribute("data-change") === updated.has(c) && b.hasAttribute("aria-label")) continue;
    b.toggleAttribute("data-change", updated.has(c));
    b.setAttribute(
      "aria-label",
      (isPrivate(c) ? "Symbol" : c) + " " + name(c) + (updated.has(c) ? " changed" : ""),
    );
  }
  $("count").textContent = buttons.size + " tiles";
  $("reviewButton").textContent = "Review edits (" + changes.length + ")";
  $("reviewButton").disabled = !changes.length;
  $("save").disabled = reviewing || !!tile?.linked || !changed || !hasInk(rows);
  $("undo").disabled = !active.drafts.get(selected).undo.length;
  $("reset").disabled = $("undo").disabled && !changed;
  $("status").textContent =
    changed && !hasInk(rows)
      ? "This drawing is empty. Add ink or reset it."
      : tile?.linked
        ? "Shared with " +
          [...tile.linked].map(identify).join(", ") +
          ". Use Review edits to check linked tiles."
        : typeof active.base(selected) === "string"
          ? changed
            ? "This edit gives the tile its own drawing."
            : "Linked to " + identify(active.base(selected)) + ". Drawing here breaks that link."
          : reviewing && updated.has(selected)
            ? "Pending proposal. Review the whole set before downloading."
            : !tile && !changed
              ? multiple
                ? "New tile. Add a drawing in each style."
                : "New tile. Paint at least one pixel."
              : changed
                ? multiple
                  ? "Review this drawing with the other styles."
                  : "Ready to save alone or review with the set."
                : "Choose a cell to start drawing.";
  if (active.tracked.has(selected) && hasInk(rows)) {
    $("status").textContent = changed
      ? "Local drawing. Reset to follow " + active.rule.from + " again."
      : "Derived from " + active.rule.from + ". Drawing here makes it independent.";
  }
  if (multiple) renderFamily(changes);
  preview();
}
function put(x, y, value) {
  const row = rows[y];
  rows[y] = row.slice(0, x) + value + row.slice(x + 1);
}
function point(e) {
  const r = grid.getBoundingClientRect();
  return [
    Math.max(0, Math.min(rows[0].length - 1, Math.floor((e.clientX - r.left) / cell))),
    Math.max(0, Math.min(15, Math.floor((e.clientY - r.top) / cell))),
  ];
}
grid.onpointerdown = (e) => {
  if (brush || e.button !== 0) return;
  grid.setPointerCapture(e.pointerId);
  keyboard = false;
  const [x, y] = point(e);
  cursor = [x, y];
  remember();
  brush = { x, y, value: rows[y][x] === "#" ? "." : "#", id: e.pointerId };
  put(x, y, brush.value);
  update();
};
grid.onpointermove = (e) => {
  if (!brush || brush.id !== e.pointerId) return;
  const [x, y] = point(e),
    dx = x - brush.x,
    dy = y - brush.y,
    n = Math.max(Math.abs(dx), Math.abs(dy));
  for (let i = 1; i <= n; i++)
    put(Math.round(brush.x + (dx * i) / n), Math.round(brush.y + (dy * i) / n), brush.value);
  brush.x = x;
  brush.y = y;
  cursor = [x, y];
  update();
};
grid.onlostpointercapture = () => {
  brush = null;
};
grid.onkeydown = (e) => {
  const step = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[
    e.key
  ];
  if (!step && e.key !== " ") return;
  e.preventDefault();
  keyboard = true;
  if (step) {
    cursor = cursor.map((v, i) => Math.max(0, Math.min([rows[0].length, 16][i] - 1, v + step[i])));
    render();
    return;
  }
  remember();
  const [x, y] = cursor;
  put(x, y, rows[y][x] === "#" ? "." : "#");
  update();
};
$("undo").onclick = () => {
  active.restore(selected);
  const beforeWidth = active.drafts.get(selected).blank[0].length;
  const restored = active.drawing(selected);
  if ((restored?.[0].length ?? beforeWidth) !== rows[0].length) select(selected, beforeWidth);
  else {
    rows = active.open(selected, beforeWidth);
    render();
  }
};
$("reset").onclick = () => {
  active.restore(selected, true);
  select(selected, active.drafts.get(selected).blank[0].length);
};
$("insert").onclick = () => {
  const input = $("sample");
  const token = "[" + name(selected) + "]";
  if (
    input.value.length - (input.selectionEnd - input.selectionStart) + token.length >
    input.maxLength
  ) {
    input.setCustomValidity("Shorten the sample before inserting a symbol.");
    input.reportValidity();
    return;
  }
  input.setRangeText(token, input.selectionStart, input.selectionEnd, "end");
  input.focus();
  input.oninput();
};
$("sample").onblur = () => {
  $("sample").value = encodeSample($("sample").value);
  preview();
};
$("sample").oninput = () => {
  $("sample").setCustomValidity("");
  customSample = true;
  preview();
};
$("new").oninput = () => $("new").setCustomValidity("");
$("new").title = "Enter one character or a code like U+E071.";
$("add").onclick = () => {
  const input = $("new").value;
  const code = /^U\+([0-9a-f]{4,6})$/i.exec(input);
  const point = code ? Number.parseInt(code[1], 16) : NaN;
  activate(active, point <= 0x10ffff ? String.fromCodePoint(point) : input, true);
};
$("new").onkeydown = (e) => {
  if (e.key === "Enter") $("add").click();
};
