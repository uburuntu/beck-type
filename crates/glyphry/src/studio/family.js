// A family uses the same editor and brush. Sibling cards, live samples and
// spacing guides always show the current draft, including inherited widths.
const signed = (x) => (x > 0 ? "+" + x : String(x));
function guides(pen, advance, shift, unit) {
  pen.save();
  pen.setLineDash([Math.max(2, unit / 3), Math.max(1, unit / 6)]);
  pen.strokeStyle = "#1480ba";
  pen.lineWidth = unit > 4 ? 2 : 1;
  for (const x of [-shift, advance - shift]) {
    const px = x * unit + (x === 0 ? 1 : x * unit === pen.canvas.width ? -1 : 0);
    pen.beginPath();
    pen.moveTo(px, 0);
    pen.lineTo(px, 16 * unit);
    pen.stroke();
  }
  pen.restore();
}

function prepareFamily() {
  document.body.classList.add("families");
  document.title = family + " · Glyphry family studio";
  $("mode").textContent = "Family studio  /  Offline";
  $("metrics").hidden = $("cuts").hidden = $("compare").hidden = false;
  $("scale").textContent = "All styles 2×";
  $("medium").parentNode.hidden = true;
  $("cycle").hidden = $("selectedLabel").hidden = false;
  $("new").placeholder = "Letter";
  $("legend").hidden = false;
  $("widthLabel").firstChild.textContent = "New width ";
  $("width").title = "Choose the width before opening an empty tile";
  const browse = document.createElement("a");
  browse.href = "#picker";
  browse.textContent = "Browse";
  $("finder").append($("widthLabel"), browse);
  $("top").append($("finder"));
  $("actions").append($("reviewButton"));
  const move = (step) => {
    const chars = [...buttons.keys()];
    activate(active, chars[(chars.indexOf(selected) + step + chars.length) % chars.length]);
  };
  $("prev").onclick = () => move(-1);
  $("next").onclick = () => move(1);
  $("grid").closest("section").querySelector(".help").textContent =
    "Drag to draw or erase. Move with arrows and press Space to toggle ink. Red marks the baseline. Blue marks the advance.";

  $("incoming").textContent =
    "Review all styles together. Reset returns the current drawing and spacing to the proposal.";
  if (project.patch.derivation) {
    $("incoming").hidden = false;
    $("incoming").textContent =
      "Linked styles update as you draw. Editing a derived tile makes it independent. Review edits to save the updated rules.";
  }
  $("cuts").style.setProperty("--cuts", cuts.size);
  for (const cut of cuts.values()) {
    const button = document.createElement("button");
    const surface = document.createElement("canvas"),
      title = document.createElement("span");
    title.textContent = cut.label;
    button.dataset.style = cut.key;
    button.append(surface, title);
    button.onclick = () => activate(cut, selected);
    $("cuts").append(button);
    const label = document.createElement("b"),
      box = document.createElement("div"),
      line = document.createElement("canvas");
    label.textContent = cut.label;
    box.className = "lettering";
    line.dataset.style = cut.key;
    line.setAttribute("aria-label", cut.label + " sample at 32 pixels");
    box.append(label, line);
    $("compare").append(box);
    cards.set(cut, { button, surface, title, line });
  }
}
function renderFamily(changes) {
  const sources = [];
  for (const [cut, { button, surface, title }] of cards) {
    const tile = cut.drawing(selected),
      current = cut === active;
    const dirty = changes.some((e) => e.cut === cut && e.target === selected);
    button.setAttribute("aria-pressed", String(current));
    button.toggleAttribute("data-dirty", dirty);
    button.setAttribute(
      "aria-label",
      cut.label +
        " · " +
        identify(selected) +
        (tile ? "" : " · missing") +
        (dirty ? " · changed" : ""),
    );
    title.textContent = cut.label;
    surface.height = 64;
    surface.width = Math.max(16, tile?.[0].length ?? 0) * 4;
    const pen = surface.getContext("2d");
    const color = current ? "#fff9e9" : ink;
    if (tile) {
      paint(pen, tile, (surface.width - 4 * tile[0].length) / 2, 4, color);
      if (!current && hasInk(tile)) sources.push(cut);
    } else {
      pen.font = "bold 24px system-ui";
      pen.textAlign = "center";
      pen.fillStyle = color;
      pen.fillText("+", surface.width / 2, 40);
    }
  }
  const picker = $("copyFrom");
  // Keep the slot above the canvas stable from pointerdown to pointerup.
  // Moving it mid-stroke changes cell coordinates under a stationary brush.
  $("copy").hidden = !!active.base(selected) || !sources.length;
  const filled = !!active.drawing(selected);
  $("copyDrawing").disabled = picker.disabled = $("copySpacing").disabled = filled;
  $("copy").title = filled ? "Reset this new tile to copy from another style." : "";
  if (!$("copy").hidden) {
    const last = picker.value;
    picker.replaceChildren(
      ...sources.map((cut) => new Option(cut.label, cut.key, false, cut.key === last)),
    );
  }
  copyOptions();
  const [advance, shift] = active.metric(selected);
  guides(ctx, advance, shift, cell);
  // A slanted drawing can have its advance boundary outside the tile.
  for (const [id, column] of [
    ["leftRail", -shift],
    ["rightRail", advance - shift],
  ]) {
    const rail = $(id);
    const x = grid.offsetLeft + column * cell;
    const outside = column < 0 || column > rows[0].length;
    rail.style.display = outside && x > 0 && x < grid.parentNode.clientWidth - 1 ? "block" : "none";
    rail.style.left = x + "px";
  }
  $("selectedLabel").textContent = active.label + " · 16 px";
  $("prev").disabled = $("next").disabled = buttons.size < 2;
  const automatic = !active.spacing[selected];
  const locked = !!active.match;
  $("advance").disabled = $("shift").disabled = locked;
  $("natural").disabled = locked || automatic;
  $("metricError").textContent = "";
  $("advance").value = advance;
  $("shift").value = shift;
  const left = Math.min(...rows.map((r) => r.indexOf("#")).filter((x) => x >= 0)) + shift;
  const end = Math.max(...rows.map((r) => r.lastIndexOf("#"))) + shift + 1;
  $("bearing").textContent = hasInk(rows)
    ? "Side bearings  ·  Left " + signed(left) + "  ·  Right " + signed(advance - end)
    : "";
  $("metricNote").textContent = locked
    ? "Advance follows " + cuts.get(active.match).label + "."
    : automatic
      ? "Auto · drawing width plus one cell."
      : "Manual spacing in cells.";
}

function copyOptions() {
  const source = cuts.get($("copyFrom").value);
  if ($("copySpacing").disabled) $("copySpacing").checked = false;
  $("copyFit").hidden = $("copy").hidden || !!active.match || !source;
  if ($("copyFit").hidden) return;
  const [width, shift] = source.metric(selected);
  $("copyNote").textContent = "Also copy spacing · advance " + width + " · shift " + signed(shift);
}
$("copyFrom").onchange = () => {
  $("copySpacing").checked = false;
  copyOptions();
};
$("copyDrawing").onclick = () => {
  const source = cuts.get($("copyFrom").value);
  const tile = source?.drawing(selected);
  if (!tile || active.drawing(selected)) return;
  remember();
  rows = tile.slice();
  if (!active.match && $("copySpacing").checked)
    active.spacing[selected] = source.metric(selected).slice();
  active.update(selected, rows);
  invalidateStyles();
  select(selected);
  grid.focus({ preventScroll: true });
};
function setSpacing() {
  if (active.match) return;
  const a = $("advance"),
    s = $("shift");
  if (!a.validity.valid || !s.validity.valid) {
    $("metricError").textContent = "Use a whole advance of 1 to 65 and a shift of −64 to 64.";
    $("reviewButton").disabled = true;
    return;
  }
  const pair = [a.valueAsNumber, s.valueAsNumber];
  if (!equal(pair, active.metric(selected))) {
    remember();
    active.spacing[selected] = pair;
  }
  render();
}
for (const id of ["advance", "shift"]) {
  $(id).oninput = setSpacing;
  $(id).onblur = () => {
    if (!$(id).validity.valid) render();
  };
}
$("natural").onclick = () => {
  remember();
  delete active.spacing[selected];
  render();
};
