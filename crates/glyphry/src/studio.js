"use strict";
const $ = (id) => document.getElementById(id);
const { family, tiles, proposed, composition } = JSON.parse($("project").textContent);
const incoming = new Map(proposed.map((e) => [e.target, e]));
const groupFile = incoming.size ? "reviewed.patch" : "group.patch";
$("incoming").hidden = !incoming.size;
$("save").hidden = !!incoming.size;
$("group").textContent = "Download " + groupFile;
$("family").textContent = family;
const chars = Object.keys(tiles).filter((c) => c.trim());
$("count").textContent = chars.length + " drawings";
const grid = $("grid"),
  ctx = grid.getContext("2d"),
  buttons = new Map(),
  drafts = new Map();
const ink = "#17383a",
  red = "#f37148";
let selected,
  rows,
  cell,
  historyStack,
  brush,
  cursor = [0, 0],
  keyboard = false;
const name = (c) => "U+" + c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
// A draft can exist without any override. Links then follow their source,
// even if the creator visited the linked tile before changing its donor.
const overrides = new Map(),
  saved = new Map();
const identify = (c) => c + " (" + name(c) + ")";
const hasInk = (tile) => tile.some((line) => line.includes("#"));
const equal = (a, b) => !!a && !!b && a.every((line, i) => line === b[i]);
// The server has already resolved the complete candidate and rejected
// cycles. A brush stroke can replace a link with rows, never add a cycle.
const base = (c) => incoming.get(c)?.after ?? tiles[c]?.before;
const isLink = (c) => typeof base(c) === "string";
function drawing(c) {
  while (!overrides.has(c) && isLink(c)) c = base(c);
  return overrides.get(c) ?? base(c);
}
function edits() {
  const list = [];
  for (const target of new Set([...overrides.keys(), ...incoming.keys(), ...chars])) {
    if (!overrides.has(target) && !incoming.has(target) && !isLink(target)) continue;
    const after = overrides.get(target) ?? base(target);
    const before = tiles[target]?.before ?? null;
    const resolved = tiles[target]?.resolved ?? null;
    if (typeof after === "string") {
      const result = drawing(target);
      if (before !== after || !equal(resolved, result))
        list.push({ target, before, resolved, after, result });
    } else if (!Array.isArray(before) || !equal(before, after)) {
      list.push({ target, before, resolved, after });
    }
  }
  return list;
}
function tileButton(c) {
  const b = document.createElement("button");
  b.textContent = c;
  b.title = name(c);
  b.onclick = () => openTile(c);
  buttons.set(c, b);
  $("tiles").append(b);
}
let customSample = false;
function openTile(c) {
  if (!select(c)) {
    $("new").setCustomValidity("Choose one non-space character.");
    $("new").reportValidity();
    return;
  }
  grid.focus({ preventScroll: true });
  if (grid.getBoundingClientRect().top < 0 || grid.getBoundingClientRect().bottom > innerHeight) {
    $(incoming.size ? "pending" : "tile").scrollIntoView({ block: "start" });
  }
}
function select(c) {
  if (!c || [...c].length !== 1 || !c.trim() || /[\uD800-\uDFFF]/u.test(c)) {
    $("status").textContent = "Choose one non-space character.";
    return;
  }
  buttons.get(selected)?.setAttribute("aria-pressed", "false");
  selected = c;
  for (const b of $("pending").children)
    b.setAttribute("aria-pressed", String(b.textContent === c));
  $("new").value = "";
  $("new").setCustomValidity("");
  if (!buttons.has(c)) tileButton(c);
  buttons.get(c).setAttribute("aria-pressed", "true");
  const width = Math.min(64, Math.max(1, Math.round(Number($("width").value) || 8)));
  if (!drafts.has(c) || (!drawing(c) && !drafts.get(c).undo.length))
    drafts.set(c, { blank: Array(16).fill(".".repeat(width)), undo: [] });
  const draft = drafts.get(c);
  rows = (drawing(c) ?? draft.blank).slice();
  historyStack = draft.undo;
  cursor = [0, 0];
  keyboard = false;
  $("tile").textContent = c + "  ·  " + rows[0].length + " × 16";
  $("code").textContent = name(c);
  if (!customSample && !$("sample").value.includes(c))
    $("sample").value = [chars[0] || c, c, chars.at(-1) || c, " ", c, c, c].join("");
  resize();
  return true;
}
function remember() {
  historyStack.push(overrides.get(selected)?.slice() ?? null);
}
function update() {
  const donor = isLink(selected) ? drawing(base(selected)) : base(selected);
  if (equal(rows, donor) || (!donor && !hasInk(rows))) overrides.delete(selected);
  else overrides.set(selected, rows);
  render();
}
function resize() {
  cell = Math.max(
    10,
    Math.min(26, Math.floor((grid.parentElement.clientWidth - 16) / rows[0].length)),
  );
  grid.width = cell * rows[0].length;
  grid.height = cell * 16;
  render();
}
function paint(context, tile, x0, scale, color) {
  tile.forEach((line, y) =>
    [...line].forEach((value, x) => {
      if (value === "#") {
        context.fillStyle = color;
        context.fillRect(x0 + x * scale, y * scale, scale, scale);
      }
    }),
  );
}
function preview() {
  const word = [...$("sample").value.normalize("NFC")].map(drawing);
  for (const [id, scale] of [
    ["small", 1],
    ["medium", 2],
    ["large", 4],
  ]) {
    const surface = $(id),
      pen = surface.getContext("2d");
    surface.width = scale * word.reduce((sum, t) => sum + (t?.[0].length ?? 7) + 1, 0);
    surface.height = scale * 16;
    let x = 0;
    for (const tile of word) {
      if (tile) paint(pen, tile, x, scale, id === "medium" ? "#fff9e9" : ink);
      else {
        pen.fillStyle = red;
        pen.fillRect(x, scale * 3, 7 * scale, 9 * scale);
      }
      x += scale * ((tile?.[0].length ?? 7) + 1);
    }
  }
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
  const tile = tiles[selected];
  const changes = edits(),
    changed = overrides.has(selected);
  const updated = new Set(changes.map((e) => e.target));
  for (const [c, b] of buttons) {
    if (b.hasAttribute("data-change") === updated.has(c) && b.hasAttribute("aria-label")) continue;
    b.toggleAttribute("data-change", updated.has(c));
    b.setAttribute("aria-label", c + " " + name(c) + (updated.has(c) ? " changed" : ""));
  }
  $("count").textContent = buttons.size + " tiles";
  $("reviewButton").textContent = "Review edits (" + changes.length + ")";
  $("reviewButton").disabled = !changes.length;
  $("save").disabled = !!incoming.size || !!tile?.linked || !changed || !hasInk(rows);
  $("undo").disabled = !historyStack.length;
  $("reset").disabled = !historyStack.length && !changed;
  $("status").textContent =
    changed && !hasInk(rows)
      ? "This drawing is empty. Add ink or reset it."
      : tile?.linked
        ? "Shared with " +
          [...tile.linked].map(identify).join(", ") +
          ". Use Review edits to check linked tiles."
        : isLink(selected)
          ? changed
            ? "This edit gives the tile its own drawing."
            : "Linked to " + identify(base(selected)) + ". Drawing here breaks that link."
          : incoming.size && updated.has(selected)
            ? "Pending proposal. Review the whole set before downloading."
            : !tile && !changed
              ? "New tile. Paint at least one pixel."
              : changed
                ? "Ready to save alone or review with the set."
                : "Choose a cell to start drawing.";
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
  const old = historyStack.pop();
  if (old) overrides.set(selected, old);
  else overrides.delete(selected);
  rows = (drawing(selected) ?? drafts.get(selected).blank).slice();
  render();
};
$("reset").onclick = () => {
  overrides.delete(selected);
  drafts.delete(selected);
  select(selected);
};
$("sample").oninput = () => {
  customSample = true;
  preview();
};
function download(patch, file) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(patch, null, 2)], { type: "application/json" }),
  );
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  const list = Array.isArray(patch) ? patch : (patch.edits ?? [patch]);
  for (const item of list) saved.set(item.target, JSON.stringify(item));
  const code = document.createElement("code");
  code.textContent = "glyphry apply . " + file;
  $("status").replaceChildren(
    "Move " + file + " to the project and run ",
    code,
    ". Regenerate Studio before revising these tiles again.",
  );
}
$("save").onclick = () =>
  download(
    edits().find((e) => e.target === selected),
    name(selected) + ".patch",
  );
window.addEventListener("beforeunload", (e) => {
  if (edits().some((item) => saved.get(item.target) !== JSON.stringify(item))) {
    e.preventDefault();
    e.returnValue = true;
  }
});
function thumbnail(lines, label) {
  if (!lines) {
    const blank = document.createElement("span");
    blank.textContent = "New";
    return blank;
  }
  const surface = document.createElement("canvas"),
    pen = surface.getContext("2d");
  surface.setAttribute("aria-label", label);
  surface.width = (lines[0].length + 4) * 4;
  surface.height = 80;
  pen.translate(8, 8);
  paint(pen, lines, 0, 4, ink);
  return surface;
}
function review() {
  const changes = edits(),
    panel = $("review");
  const header = document.createElement("div");
  for (const label of ["Tile", "Before", "After"]) {
    const tag = document.createElement("span");
    tag.textContent = label;
    tag.className = "label";
    header.append(tag);
  }
  panel.replaceChildren(header);
  for (const { target: c, resolved, after, result } of changes) {
    const row = document.createElement("div"),
      info = document.createElement("div");
    const open = document.createElement("button"),
      detail = document.createElement("small");
    open.textContent = c + "  " + name(c);
    detail.textContent = result
      ? "Follows " + identify(after)
      : !resolved
        ? "New drawing"
        : typeof tiles[c].before === "string"
          ? "Detach from " + identify(tiles[c].before)
          : "Redraw";
    open.append(detail);
    open.onclick = () => {
      $("changes").close();
      select(c);
      grid.focus();
    };
    info.append(open);
    if (result && resolved) {
      const pin = document.createElement("button");
      pin.className = "pin";
      pin.textContent = "Detach and keep original";
      pin.onclick = () => {
        overrides.set(c, resolved.slice());
        select(selected);
        review();
      };
      info.append(pin);
    }
    row.append(info, thumbnail(resolved, c + " before"), thumbnail(result ?? after, c + " after"));
    panel.append(row);
  }
  const blank = changes
    .filter((e) => e.target.trim() && !hasInk(e.result ?? e.after))
    .map((e) => name(e.target));
  const shared = changes.some((e) => e.result);
  const stale = Object.entries(composition?.bases ?? {})
    .filter(([c, b]) => !equal(drawing(c), b))
    .map(([c]) => identify(c));
  $("confirm").hidden = !shared;
  $("accept").checked = false;
  $("problem").textContent = blank.length ? "Add ink or reset " + blank.join(", ") + "." : "";
  if (stale.length)
    $("problem").textContent =
      "Reset " + stale.join(", ") + " or compose again. These bases changed.";
  function check() {
    $("group").disabled = !!stale.length || !!blank.length || (shared && !$("accept").checked);
  }
  $("accept").onchange = check;
  check();
  $("reviewTitle").textContent = "Review edits (" + changes.length + ")";
  $("group").onclick = () => {
    download(composition ? { edits: changes, composition } : changes, groupFile);
    $("changes").close();
  };
}
$("reviewButton").onclick = () => {
  review();
  $("changes").showModal();
  $("review").scrollTop = 0;
};
$("close").onclick = () => $("changes").close();
$("new").oninput = () => $("new").setCustomValidity("");
$("add").onclick = () => openTile($("new").value);
$("new").onkeydown = (e) => {
  if (e.key === "Enter") $("add").click();
};
for (const c of chars) tileButton(c);
$("sample").value = tiles["0"] ? (tiles["О"] ? "O0О  105080" : "01:23  105080") : "";
if (composition) {
  $("incoming").textContent =
    "Accent proposal. Drawing over a composed letter keeps it independent on the next pass. Reset returns to the proposal.";
}
if (incoming.size) {
  $("pending").hidden = false;
  for (const c of incoming.keys()) {
    if (!c.trim()) continue;
    const b = document.createElement("button");
    b.textContent = c;
    b.setAttribute("aria-label", "Review " + identify(c));
    b.onclick = () => openTile(c);
    $("pending").append(b);
  }
  $("sample").value = [...incoming.keys()].slice(0, 16).join(" ");
  for (const edit of edits()) saved.set(edit.target, JSON.stringify(edit));
}
select(proposed.find((e) => e.target.trim())?.target ?? (tiles["0"] ? "0" : chars[0] || "A"));
window.onresize = resize;
