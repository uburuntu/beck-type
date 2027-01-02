"use strict";
// Direct horizontal labels only. The SDK checks positions again on preview and apply.
const $ = (id) => document.getElementById(id);
const model = JSON.parse($("data").textContent);
document.title = model.name + " · Pair spacing";
const brand = model.name.toUpperCase();
const useFace = [...brand].every((c) => Object.hasOwn(model.advance, c));
$("brand").textContent = useFace ? brand : model.name;
$("brand").title = model.name;
$("brand").classList.toggle("proof", useFace);
const labels = model.labels;
const edits = new Map(),
  pins = new Set(),
  history = [];
for (const [pair, change] of Object.entries(model.pending)) edits.set(pair, change.after ?? 0);
let active = 0,
  selected = "",
  original = false,
  lastAction;
const icon = {
  join: '<path d="M9 8H6a4 4 0 0 0 0 8h3m6 0h3a4 4 0 0 0 0-8h-3M8 12h8"/>',
  pin: '<path d="M8 4h8M9 4v6l-4 5h14l-4-5V4M12 15v6"/>',
  check: '<path d="M5 13l4 4L19 7"/>',
  next: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
};
const svg = (name) =>
  '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24">' + icon[name] + "</svg>";
for (const s of document.querySelectorAll("button svg")) s.setAttribute("viewBox", "0 0 24 24");
function tag(name, text = "", cls = "") {
  const el = document.createElement(name);
  el.className = cls;
  el.textContent = text;
  return el;
}
const code = (c) => "U+" + c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
const titleOf = (text) =>
  Array.from(text, (c) => (model.icons[c] ? "@" + model.icons[c] : c)).join("");
const hasIcon = (text) => Array.from(text).some((c) => model.icons[c]);
const pages = model.drawings.filter((item) => !item.icon && !item.sheet);
const master = model.drawings.some((item) => item.sheet);
const countChanges = () => edits.size + pages.length + Number(master);
if (pages.length || master) {
  const names = pages.map((d) => titleOf(d.detach || d.group || d.add));
  if (master) names.unshift("Master sheet");
  $("pendingArt").hidden = false;
  $("artSummary").textContent = "Proposed artwork · " + names.join(" · ");
  $("artReview").hidden = false;
  $("artReview").textContent = pages
    .map((d) =>
      d.detach
        ? d.detach + " (" + code(d.detach) + ") gets its own page, separate from " + d.from + "."
        : d.add
          ? "Add " +
            [...d.add].map((c) => titleOf(c) + " (" + code(c) + ")").join(", ") +
            (d.tabular ? " · fixed width for " + titleOf(d.tabular) : "") +
            "."
          : "Replace the drawing for " + titleOf(d.group) + ".",
    )
    .join(" ");
  if (master)
    $("artReview").textContent = "Save the editable master. " + $("artReview").textContent;
  $("privacy").textContent =
    "The patch includes the proposed SVG artwork, pair edits and source fingerprint. It omits labels and pins.";
  $("before").title = "Toggle original artwork and spacing (B)";
  if (model.added) {
    $("before").querySelector("span").textContent = "Base";
    $("before").title = "Toggle base spacing with new drawings (B)";
    $("artHelp").textContent =
      "Base keeps the old artwork and spacing, plus new characters at their natural widths.";
    $("compare").querySelector("thead th:nth-child(2)").textContent = "Base";
    $("compare").style.setProperty("--before-label", '"Base"');
    $("guardHelp").textContent =
      "Open a label to edit it. Score checks use the digit positions in Base.";
  }
  $("before").setAttribute("aria-label", $("before").title);
}
const source = (key) => model.kern[key] ?? 0;
const value = (key) => edits.get(key) ?? source(key);
const fmt = (n, suffix = "") => (n < 0 ? "−" : n > 0 ? "+" : "") + Math.abs(n) + suffix;
const px = (n, size = 24) =>
  (n < 0 ? "−" : n > 0 ? "+" : "") + ((Math.abs(n) * size) / model.upem).toFixed(2) + " px";
const scope = (key) =>
  [...key].map((c) => model.scripts[c]).find((s) => s !== "Symbols") || "Symbols";
const fixed = (key) => Array.from(key).some((c) => model.tabular.includes(c));
function pairs(text) {
  const chars = Array.from(text),
    choices = new Set();
  for (let i = 1; i < chars.length; i++) {
    const a = chars[i - 1],
      b = chars[i],
      key = a + b;
    if (/\s/u.test(key)) continue;
    choices.add(key);
  }
  return [...choices];
}
// Origin checks are cumulative. Equal overall width cannot prove an unchanged
// timer. Each digit must still start at the original position.
function measure(text) {
  let delta = 0,
    width = 0,
    previous = "";
  const shifts = [];
  for (const c of text) {
    const key = previous + c;
    delta += value(key) - source(key);
    if (model.scores.includes(c)) shifts.push(delta);
    width += source(key) + model.advance[c];
    previous = c;
  }
  return { width, delta, shifts, moved: shifts.some(Boolean) };
}
function proof(text, size, isOriginal = false, highlight = "") {
  const span = tag("span", "", "proof");
  span.style.fontSize = size + "px";
  if (isOriginal && model.originalInk) span.style.fontFamily = "Baseline";
  // Every origin is relative to the line to avoid accumulating per-glyph
  // subpixel rounding. The width is independently scaled from the same pen.
  span.style.display = "inline-grid";
  span.setAttribute("aria-label", text);
  const chars = Array.from(text);
  let x = 0;
  for (const [i, c] of chars.entries()) {
    const key = (chars[i - 1] || "") + c;
    const el = tag("i", c);
    if (selected && c + chars[i + 1] === selected) el.dataset.reveal = "";
    if (highlight && (key === highlight || c + chars[i + 1] === highlight))
      el.className = "selected";
    if (i) x += isOriginal ? source(key) : value(key);
    el.style.cssText =
      "grid-area:1 / 1;justify-self:start;position:relative;left:" + x / model.upem + "em";
    x += model.advance[c];
    span.append(el);
  }
  span.style.width = x / model.upem + "em";
  return span;
}
// One result per (pair, spacing). Only the active label needs estimates.
// The CLI also checks distant overhangs, tabular neighbors and actual shaping.
const readings = new Map();
function estimate(key, before = false) {
  const [left, right] = Array.from(key);
  const dx = model.advance[left] + (before ? source(key) : value(key));
  const contours = before && model.originalInk ? model.originalInk : model.ink;
  const cacheKey = key + ":" + dx + ":" + before;
  if (!readings.has(cacheKey)) {
    if (readings.size >= 1024) readings.clear();
    readings.set(cacheKey, gap(contours[left], contours[right], dx));
  }
  return { left, right, dx, contours, result: readings.get(cacheKey) };
}

function assess(key, before = false) {
  const { joins, min_gap } = labels[active];
  const join = joins.includes(key);
  const measurement = estimate(key, before);
  const result = measurement.result;
  const report = (state, title, detail) => ({ ...measurement, state, title, detail });
  if (!result) return report("unknown", "No estimate", "Check with glyphry clearance.");
  if (result.relation !== "separate") {
    const contact = result.relation === "touch" ? "Edges touch" : "Ink overlaps";
    if (join) return report("joined", "Intentional join", contact);
    return report(
      "review",
      contact,
      min_gap ? "Aim for " + min_gap + " units." : "Review this pair.",
    );
  }
  const rounded = (n) => (n < 0.005 ? "<0.01" : Number(n.toFixed(2)));
  const units = rounded(result.gap) + " units";
  const size = rounded((result.gap * 24) / model.upem) + " px at 24 px";
  if (join) return report("review", "Join opened", units + " apart");
  if (result.gap + 1e-8 < min_gap)
    return report("review", "Gap below " + min_gap + " units", units + " · " + size);
  return report("clear", "Ink gap ≈ " + units, size + (min_gap ? " · Target ≥ " + min_gap : ""));
}

// A close-up in font coordinates. Reuse the actual outlines for the lens.
// A point in shared ink is shown as a ring, a gap as a segment with endpoints.
function drawLens({ left, right, dx, contours, result, state }) {
  const lens = $("lens");
  lens.replaceChildren();
  lens.toggleAttribute("hidden", !result);
  if (!result) return;
  const element = (type, attrs) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", type);
    for (const [attr, value] of Object.entries(attrs)) node.setAttribute(attr, value);
    lens.append(node);
  };
  const { a, b } = result;
  const x = (a[0] + b[0]) / 2,
    y = (a[1] + b[1]) / 2;
  const size = Math.max(175, result.gap * 1.55);
  lens.setAttribute("viewBox", [x - size / 2, -y - size / 2, size, size].join(" "));
  lens.setAttribute("preserveAspectRatio", "xMidYMid slice");
  function glyph(c, offset, color) {
    const d = contours[c]
      .map(
        (ring) =>
          ring
            .map((cmd, i) => (i === 0 ? "M" : cmd.length === 2 ? "L" : "Q") + cmd.join(" "))
            .join("") + "Z",
      )
      .join("");
    element("path", {
      d,
      transform: "translate(" + offset + " 0) scale(1 -1)",
      fill: color,
      opacity: 0.84,
    });
  }
  glyph(left, 0, "#252444");
  glyph(right, dx, "#7253e0");
  const ink = state === "review" ? "#ec4e27" : "#007d67";
  if (result.gap) {
    element("line", {
      x1: a[0],
      x2: b[0],
      y1: -a[1],
      y2: -b[1],
      stroke: ink,
      "stroke-width": size * 0.022,
    });
  }
  for (const point of result.gap ? [a, b] : [a]) {
    element("circle", {
      cx: point[0],
      cy: -point[1],
      r: size * (result.gap ? 0.038 : 0.075),
      stroke: "white",
      "stroke-width": size * 0.022,
      fill: ink,
    });
  }
}

function renderFit(key) {
  $("reading").hidden = !key;
  if (!key) {
    $("lens").setAttribute("hidden", "");
    return;
  }
  const fit = assess(key, original);
  $("reading").dataset.check = fit.state;
  $("fit").textContent = fit.title;
  $("distance").textContent = fit.detail;
  drawLens(fit);
}

function ensureSelected() {
  const choices = pairs(labels[active].text);
  if (!choices.includes(selected))
    selected =
      choices.find((key) => edits.has(key)) ||
      choices.find((key) => assess(key).state === "review") ||
      choices.find((key) =>
        pages.some((d) => Array.from(d.group || d.detach || d.add).some((c) => key.includes(c))),
      ) ||
      choices.find((key) => source(key)) ||
      choices.find((k) => !fixed(k)) ||
      choices[0] ||
      "";
}
function chooseLabel(index) {
  active = (index + labels.length) % labels.length;
  original = false;
  const label = labels[active];
  $("sample").value = label.typed ?? label.text;
  $("sample").readOnly = label.guard;
  $("sample").title = label.guard ? "Protected score label" : "Edit this label";
  $("sample").setAttribute("aria-invalid", "false");
  $("err").hidden = true;
  ensureSelected();
  render();
}
$("prev").onclick = () => chooseLabel(active - 1);
$("next").onclick = () => chooseLabel(active + 1);
$("sample").oninput = () => {
  const typed = $("sample").value;
  // Preserve direct mappings. A stack of marks may need an intermediate
  // drawing even when the final composed letter exists.
  const text = typed.replace(/[^\p{M}]\p{M}+/gu, (cluster) => model.forms[cluster] ?? cluster);
  const missing = Array.from(text).find((c) => !Object.hasOwn(model.advance, c));
  const scripts = new Set(Array.from(text, (c) => model.scripts[c]).filter((s) => s !== "Symbols"));
  const warning = missing
    ? "No supported drawing for " + code(missing) + "."
    : !text.trim()
      ? "Enter a label."
      : scripts.size > 1
        ? "Review each script in a separate label."
        : Array.from(text).length > 32
          ? "Use at most 32 characters."
          : "";
  $("sample").setAttribute("aria-invalid", String(Boolean(warning)));
  $("err").hidden = !warning;
  $("err").textContent = warning;
  if (!warning && !labels[active].guard) {
    labels[active].typed = typed;
    labels[active].text = text;
    ensureSelected();
  }
  original = false;
  render();
};
$("sample").onkeydown = (e) => {
  if (e.key === "Escape") chooseLabel(active);
  if (e.key === "Enter" && $("err").hidden) $("sample").blur();
};
function selectPair(key) {
  selected = key;
  original = false;
  render();
}
function focusPortion(strip) {
  const first = strip.querySelector("[data-reveal]");
  const extent = strip.scrollWidth - strip.clientWidth;
  if (!first || extent <= 1) return 0;
  const left = first.getBoundingClientRect().left;
  const right = first.nextElementSibling.getBoundingClientRect().right;
  const middle = (left + right - strip.clientWidth) / 2;
  return Math.max(
    0,
    Math.min(1, (middle - strip.getBoundingClientRect().left + strip.scrollLeft) / extent),
  );
}
function renderHero() {
  $("sample").classList.toggle("icons", hasIcon(labels[active].text));
  const focused = document.activeElement?.dataset.key;
  const text = labels[active].text,
    choices = pairs(text),
    m = measure(text);
  $("index").textContent =
    String(active + 1).padStart(2, "0") + " / " + String(labels.length).padStart(2, "0");
  $("pairs").replaceChildren();
  for (const key of choices) {
    const btn = tag("button", key);
    if (hasIcon(key)) btn.className = "icons";
    btn.setAttribute("aria-current", key === selected);
    btn.dataset.changed = edits.has(key);
    btn.dataset.key = key;
    btn.title =
      scope(key) +
      " " +
      titleOf(key) +
      " · " +
      fmt(original ? source(key) : value(key)) +
      " units" +
      (pins.has(key) ? " · pinned" : "");
    const fit = assess(key, original);
    btn.dataset.check = fit.state;
    if (fixed(key)) {
      btn.title += " · fixed width";
      btn.insertAdjacentHTML("beforeend", svg("lock"));
    }
    btn.title += " · " + fit.title + " · " + fit.detail;
    btn.setAttribute("aria-label", btn.title);
    if (fit.state === "joined") btn.insertAdjacentHTML("beforeend", svg("join"));
    if (pins.has(key)) btn.insertAdjacentHTML("beforeend", svg("pin"));
    btn.onclick = () => selectPair(key);
    $("pairs").append(btn);
    if (key === focused) btn.focus({ preventScroll: true });
  }
  const w = $("hero").clientWidth - 64;
  const size = Math.max(
    32,
    Math.min(
      184,
      Math.floor($("hero").clientHeight / 0.94),
      Math.floor((w * model.upem) / (m.width + Math.max(m.delta, 0))),
    ),
  );
  $("stage").style.setProperty("--cap", size * 0.35 + "px");
  const shown = proof(text, size, original, selected);
  shown.style.lineHeight = "1.12";
  $("large").replaceChildren(shown);
  const strip = $("hero");
  strip.scrollLeft = focusPortion(strip) * (strip.scrollWidth - strip.clientWidth);
  $("before").setAttribute("aria-pressed", original);
  const open = choices.filter((key) => !fixed(key));
  $("heroNote").textContent = original
    ? model.added
      ? "Base with new drawings"
      : model.originalInk
        ? "Original artwork and spacing"
        : "Original spacing"
    : open.length
      ? open.filter((k) => pins.has(k)).length + " / " + open.length + " pinned"
      : choices.length
        ? "Fixed width"
        : "No pairs";
}
function renderTools() {
  const key = selected,
    isPinned = pins.has(key),
    invalid = !$("err").hidden,
    locked = fixed(key),
    readOnly = !key || invalid || locked || isPinned || original,
    n = original ? source(key) : value(key),
    delta = n - source(key);
  const smallest = key ? Math.max(-1000, 1 - model.advance[Array.from(key)[0]]) : -1000;
  $("scope").textContent = locked ? "Fixed width" : key ? scope(key) : "Read only";
  $("pair").replaceChildren(key ? proof(key, window.innerWidth <= 740 ? 32 : 64, original) : "—");
  renderFit(key);
  $("codepoints").textContent = Array.from(key, code).join("  ·  ");
  $("status").textContent = original
    ? model.added
      ? "Base"
      : "Original"
    : isPinned
      ? "Pinned"
      : delta < 0
        ? "Tighter"
        : delta > 0
          ? "Wider"
          : "Unchanged";
  for (const id of ["exact", "slide", "subtract", "add", "reset"]) $(id).disabled = readOnly;
  $("pin").disabled = !key || invalid || locked || original;
  $("subtract").disabled = readOnly || n <= smallest;
  $("add").disabled = readOnly || n >= 1000;
  $("reset").disabled = readOnly || delta === 0;
  $("exact").min = smallest;
  $("exact").max = 1000;
  $("slide").min = Math.min(n, Math.max(-250, smallest));
  $("slide").max = Math.max(250, n);
  $("slide").value = n;
  $("exact").value = n;
  $("pixel").textContent = px(delta) + " at 24 px";
  const others = labels.filter((l, i) => i !== active && key && l.text.includes(key));
  const affected = labels.filter((l) => key && l.text.includes(key) && measure(l.text).moved);
  const guards = affected.filter((l) => l.guard);
  const context = others.length
    ? "Also in " + others.length + " other label" + (others.length === 1 ? "" : "s")
    : "Only in this label";
  $("touch").textContent = key ? context : "No editable pair";
  $("impact").classList.toggle("warn", !!guards.length);
  $("impact").textContent = locked
    ? "Fixed-width characters keep their advance in every pair. You can inspect the gap here."
    : !key
      ? "Choose a label with adjacent letters."
      : guards.length
        ? "Protected score moved. Reset the offending pair before export."
        : affected.length
          ? "Digits move in " + affected.map((l) => l.text).join(", ") + "."
          : others.length
            ? others.map((l) => l.text).join(" · ")
            : "This choice applies to every " + scope(key) + " occurrence of " + key + ".";
  const advance = pairs(labels[active].text).some((p) => !fixed(p) && p !== key && !pins.has(p));
  $("pin").innerHTML = locked
    ? svg("lock") + "Fixed spacing"
    : svg("pin") + (isPinned ? "Unpin to edit" : advance ? "Pin &amp; next" : "Pin pair");
}
function renderSizes() {
  const text = labels[active].text,
    { delta } = measure(text);
  $("sizes").replaceChildren();
  for (const size of [16, 24, 36]) {
    const tr = tag("tr");
    tr.append(tag("td", size + " px", "mono"));
    for (const old of [true, false]) {
      const td = tag("td");
      const strip = tag("div", "", "strip");
      strip.append(proof(text, size, old));
      td.append(strip);
      tr.append(td);
    }
    tr.append(tag("td", delta ? px(delta, size) : "—", "mono"));
    $("sizes").append(tr);
  }
  const viewport = $("compare").querySelector(".viewport");
  $("compare").classList.remove("stack");
  if (viewport.scrollWidth > viewport.clientWidth) {
    $("compare").classList.add("stack");
    for (const row of $("sizes").children) linkEnds(row);
  }
}

// Keep the true game size on narrow screens. Reveal both ends together,
// without making the user discover an invisible horizontal scrollbar.
function linkEnds(row) {
  const strips = [...row.querySelectorAll(".strip")];
  const extent = (el) => el.scrollWidth - el.clientWidth;
  if (!strips.some((el) => extent(el) > 1)) return;
  const size = row.cells[0].textContent;
  const toggle = tag("button", "", "bare ends");
  row.cells[0].append(toggle);
  let target = 0;
  function pan(portion, from) {
    target = Math.min(1, Math.max(0, portion));
    for (const el of strips) if (el !== from) el.scrollLeft = target * extent(el);
    toggle.textContent = target < 0.98 ? "Show end →" : "← Show start";
    toggle.setAttribute("aria-label", (target < 0.98 ? "Show end" : "Show start") + " at " + size);
  }
  toggle.onclick = () => pan(target < 0.98 ? 1 : 0);
  for (const el of strips) {
    el.onscroll = () => {
      // Ignore the rounded scroll events from the other row.
      if (extent(el) > 1 && Math.abs(el.scrollLeft - target * extent(el)) > 1)
        pan(el.scrollLeft / extent(el), el);
    };
  }
  pan(Math.max(...strips.map(focusPortion)));
}
function renderList() {
  let guarded = 0,
    fail = 0;
  const conflicts = [];
  $("list").replaceChildren();
  labels.forEach(({ text, guard }, index) => {
    const tr = tag("tr", "", "" + (index === active ? "active" : ""));
    const cell = tag("td"),
      btn = tag("button");
    btn.append(proof(text, 24));
    btn.title = text;
    btn.setAttribute("aria-label", text);
    btn.onclick = () => {
      chooseLabel(index);
      window.scrollTo({ top: 0, behavior: "instant" });
    };
    cell.append(btn);
    const m = measure(text),
      digit = tag("td");
    if (guard) guarded++;
    if (m.moved) {
      if (guard) {
        fail++;
        const causes = pairs(text).filter((k) => edits.has(k));
        conflicts.push(text + " (" + causes.join(", ") + ")");
      }
      digit.textContent = m.shifts.every((x) => x === m.shifts[0])
        ? px(m.shifts[0]) + " shift"
        : "Mixed shifts";
      digit.className = "warn";
    } else if (guard) {
      digit.innerHTML = '<span class="tag">' + svg("lock") + "Fixed</span>";
    } else digit.textContent = m.shifts.length ? "Fixed" : "—";
    digit.classList.toggle("blank", !m.shifts.length);
    const open = tag("td"),
      arrow = tag("button");
    arrow.innerHTML = svg("next");
    arrow.setAttribute("aria-label", "Open label " + (index + 1));
    arrow.onclick = btn.onclick;
    open.append(arrow);
    tr.append(
      tag("td", String(index + 1).padStart(2, "0"), "mono"),
      cell,
      tag("td", m.delta ? px(m.delta) : "—", "mono"),
      digit,
      open,
    );
    $("list").append(tr);
  });
  // On phones let a long heading use the full row and leave a cue for the rest.
  for (const td of $("list").querySelectorAll("td:nth-child(2)")) {
    if (td.scrollWidth <= td.clientWidth + 2) continue;
    td.classList.add("continued");
    td.onscroll = () =>
      td.classList.toggle("more", td.scrollLeft + td.clientWidth < td.scrollWidth - 2);
    td.onscroll();
  }
  $("guardSummary").classList.toggle("warn", !!fail);
  $("guardSummary").hidden = !guarded;
  $("guardSummary").innerHTML =
    svg(fail ? "lock" : "check") + (guarded - fail) + " of " + guarded + " scores fixed";
  $("reviewNote").textContent = fail
    ? "Restore spacing to keep these digits fixed. " + conflicts.join(" · ")
    : guarded
      ? model.added
        ? "Protected scores match the base positions."
        : "All protected digits keep their original positions."
      : "Review the changed pairs before saving.";
  const missing = [...targets, ...edits.keys()].filter(
    (key) => !labels.some((l) => l.text.includes(key)),
  );
  if (missing.length)
    $("reviewNote").textContent += " Outside these labels: " + missing.join(", ") + ".";
  $("reviewNote").classList.toggle("warn", !!fail || !!missing.length);
  $("download").disabled = Boolean(fail) || !countChanges();
  renderPins(fail);
}
// A separate, opt-in file for optical --tuning. A natural zero means
// "leave this pair alone" even though it has no entry in the patch.
function examples() {
  const excluded = new Set(labels.flatMap((l) => (l.guard ? pairs(l.text) : l.joins)));
  return [...pins]
    .filter((key) => {
      const [a, b] = key;
      return (
        /^\p{Alphabetic}{2}$/u.test(key) &&
        model.scripts[a] === model.scripts[b] &&
        !excluded.has(key) &&
        !fixed(key)
      );
    })
    .sort();
}
function renderPins(fail) {
  $("tuning").hidden = !pins.size;
  if (!pins.size) return;
  const keys = examples(),
    count = keys.length;
  $("pinSummary").textContent =
    "Review pins · " + count + (count === 1 ? " spacing example" : " spacing examples");
  const groups = new Map();
  for (const key of keys) {
    const script = scope(key);
    if (!groups.has(script)) {
      const row = tag("div");
      row.append(tag("strong", script));
      groups.set(script, row);
    }
    const btn = tag("button", key + "  " + fmt(value(key)) + "  ×", "mono");
    btn.title = "Unpin " + key + " · " + scope(key) + " · " + Array.from(key, code).join(" ");
    btn.setAttribute("aria-label", btn.title + " · " + fmt(value(key)));
    btn.onclick = () => {
      remember(key, "pin");
      pins.delete(key);
      render();
      (pins.size ? $("pinSummary") : $("pin")).focus();
    };
    groups.get(script).append(btn);
  }
  $("examples").replaceChildren(...groups.values());
  $("excluded").hidden = count === pins.size;
  $("excluded").textContent =
    pins.size -
    count +
    " omitted. Choose letters from one script outside guarded labels and intentional joins.";
  const issue = fail
    ? "Restore protected positions first."
    : !$("err").hidden
      ? "Fix the label above first."
      : count < 3
        ? "Pin at least three eligible pairs to save."
        : count > 2048
          ? "Keep up to 2,048 examples."
          : "";
  $("saveTuning").disabled = !!issue;
  $("fitHelp").textContent =
    issue ||
    "Fitting needs three measurable examples with the same initial case and direction of change. Check tuning.groups in the report.";
}
function render() {
  renderHero();
  renderTools();
  renderSizes();
  renderList();
  $("changesCount").textContent = countChanges();
  $("undo").disabled = history.length === 0;
  $("review").disabled = !countChanges() || !$("err").hidden;
}
function remember(key, kind) {
  if (kind === "slider" && lastAction === "slider" && history.at(-1)?.key === key) return;
  history.push({ key, was: edits.get(key), locked: pins.has(key), label: active });
  if (history.length > 150) history.shift();
  lastAction = kind;
}
function adjust(amount, kind) {
  if (original || !selected || fixed(selected) || pins.has(selected) || !$("err").hidden) return;
  const n = Math.max(+$("exact").min, Math.min(1000, Math.round(amount)));
  if (!Number.isFinite(n) || n === value(selected)) {
    renderTools();
    return;
  }
  remember(selected, kind);
  if (n === source(selected)) edits.delete(selected);
  else edits.set(selected, n);
  original = false;
  render();
}
$("subtract").onclick = () => adjust(value(selected) - 10);
$("add").onclick = () => adjust(value(selected) + 10);
$("reset").onclick = () => adjust(source(selected));
$("slide").oninput = () => adjust(+$("slide").value, "slider");
$("slide").onchange = () => {
  lastAction = null;
};
$("exact").onchange = () => adjust($("exact").valueAsNumber);
$("exact").onkeydown = (e) => {
  if (e.key === "Enter") $("exact").blur();
};
$("pin").onclick = () => {
  remember(selected, "pin");
  if (pins.has(selected)) pins.delete(selected);
  else {
    pins.add(selected);
    const options = pairs(labels[active].text).filter((k) => !fixed(k)),
      start = options.indexOf(selected) + 1;
    selected =
      [...options.slice(start), ...options.slice(0, start)].find((k) => !pins.has(k)) || selected;
  }
  original = false;
  render();
};
$("undo").onclick = () => {
  const h = history.pop();
  if (!h) return;
  lastAction = null;
  if (h.was === undefined) edits.delete(h.key);
  else edits.set(h.key, h.was);
  if (h.locked) pins.add(h.key);
  else pins.delete(h.key);
  selected = h.key;
  chooseLabel(h.label);
};
$("before").onclick = () => {
  original = !original;
  renderHero();
  renderTools();
};
$("theme").onclick = () => {
  const dark = $("compare").classList.toggle("dark");
  $("theme").setAttribute("aria-pressed", dark);
  $("theme").querySelector("span").textContent = dark ? "Light proof" : "Dark proof";
};
function review() {
  $("pairChanges").hidden = !edits.size;
  $("changes").replaceChildren();
  for (const [key, n] of edits) {
    const tr = tag("tr");
    const cell = tag("td"),
      reset = tag("button", pins.has(key) ? "Unpin & reset" : "Reset", "bare");
    reset.onclick = () => {
      remember(key, "reset");
      edits.delete(key);
      pins.delete(key);
      render();
      if (countChanges()) review();
      else $("dialog").close();
    };
    cell.append(reset);
    tr.append(
      tag("td", titleOf(key), "mono"),
      tag("td", scope(key)),
      tag("td", source(key) ? fmt(source(key)) : "—", "mono"),
      tag("td", n ? fmt(n) : "—", "mono"),
      cell,
    );
    $("changes").append(tr);
  }
  if (!$("dialog").open) $("dialog").showModal();
}
$("review").onclick = review;
$("cancel").onclick = () => $("dialog").close();
function patch() {
  const output = [...model.drawings];
  if (edits.size)
    output.push({
      source_sha256: model.source_sha256,
      edits: Object.fromEntries(
        [...edits]
          .sort(([a], [b]) => (a < b ? -1 : 1))
          .map(([key, n]) => [key, { before: source(key) || null, after: n || null }]),
      ),
    });
  return output.length === 1 ? output[0] : output;
}
function saveJson(kind, data) {
  const a = tag("a");
  a.download =
    model.name.replaceAll(" ", "") + "." + model.source_sha256.slice(0, 8) + "." + kind + ".json";
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2) + "\n"], { type: "application/json" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
$("saveTuning").onclick = () => {
  const keys = examples();
  saveJson("tuning", {
    version: 2,
    reviewed_pairs: keys,
    expected: keys.map(value),
    skip_unseen_lower_to_upper: $("skipTransitions").checked,
  });
};
$("download").onclick = () => {
  if (!countChanges() || labels.some((l) => l.guard && measure(l.text).moved)) return;
  saveJson("spacing", patch());
  $("dialog").close();
};
window.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || $("dialog").open) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
    e.preventDefault();
    $("undo").click();
  } else if (!e.ctrlKey && !e.metaKey && !e.altKey) {
    if (e.key.toLowerCase() === "b") $("before").click();
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      adjust(value(selected) + (e.key === "ArrowRight" ? 1 : -1) * (e.shiftKey ? 1 : 10));
    }
  }
});
window.addEventListener("resize", () => {
  renderHero();
  renderTools();
  renderSizes();
  renderList();
});
// Begin on the actual change while preserving the supplied list order.
const targets = pages.flatMap((d) => Array.from(d.group || d.detach || d.add));
const first = labels.findIndex(
  ({ text }) =>
    targets.some((c) => text.includes(c)) || [...edits.keys()].some((pair) => text.includes(pair)),
);
chooseLabel(Math.max(0, first));
Promise.all(
  (model.originalInk ? ["Proof", "Baseline"] : ["Proof"]).map((f) =>
    document.fonts.load("24px " + f),
  ),
)
  .then((fonts) => {
    if (fonts.some((f) => !f.length)) throw Error("Missing font");
    render();
  })
  .catch(() => {
    document.querySelector("main").textContent =
      "The embedded font did not load. Open a new copy of this file.";
    $("review").disabled = true;
  });
