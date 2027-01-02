"use strict";
const $ = (id) => document.getElementById(id);
const [report, sheet] = JSON.parse($("data").textContent);
const { lines, paths, family } = sheet;
const em = report.upem;
$("family").textContent = family;
$("lang").textContent = report.language || "Auto";
document.title = family + " · Spelling proof";
const html = (name, text, cls = "") => {
  const n = document.createElement(name);
  n.className = cls;
  n.textContent = text;
  return n;
};
const button = (text, active, click) => {
  const btn = html("button", text);
  btn.setAttribute("aria-pressed", active);
  btn.onclick = click;
  return btn;
};
const number = (n) => String(n + 1).padStart(3, "0");
const signed = (n) => (n > 0 ? "+" : "") + Number(n.toFixed(2));
const codes = (text) =>
  Array.from(text, (c) => "U+" + c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0")).join(
    "  ",
  );
const cluster = (text, [a, b]) =>
  new TextDecoder().decode(new TextEncoder().encode(text).slice(a, b));
const labelOf = (variant) => variant.forms.join(" · ").toUpperCase();
const filters = [
  ["all", "All labels", lines.map((_, i) => i + 1)],
  ["review", "Mark position", report.review_marks],
  ["gaps", "Missing ink", report.incomplete],
  ["line", "Beyond line", report.outside_line],
  ["layout", "Layout differs", report.different_layout],
  ["unknown", "Unchecked marks", report.unchecked_marks],
  [
    "script",
    "Script conflict",
    report.labels.flatMap((v, i) => (v.some((s) => s.script_conflicts.length) ? [i + 1] : [])),
  ],
  [
    "bidi",
    "Direction controls",
    report.labels.flatMap((v, i) => (v.some((s) => s.bidi_controls.length) ? [i + 1] : [])),
  ],
].map(([id, name, nums]) => ({ id, name, set: new Set(nums) }));
const issues = lines.map((_, i) => filters.slice(1).filter((f) => f.set.has(i + 1)));
const pill = (issue) =>
  issue ? html("span", issue.name, "pill warn") : html("span", "Covered", "pill");
for (const f of filters) {
  const opt = new Option(f.name + " (" + f.set.size + ")", f.id);
  opt.disabled = !f.set.size;
  $("filter").add(opt);
}
let selected = issues.findIndex((list) => list.length);
if (selected < 0) selected = 0;
let shown = [],
  buttons = new Map(),
  variant = 0;
function list() {
  const criterion = filters.find((f) => f.id === $("filter").value);
  const q = $("query").value.trim().toLowerCase();
  const match = (i) =>
    !q ||
    (q.startsWith("#")
      ? Number(q.slice(1)) === i + 1
      : lines[i].some((l) => l.text.toLowerCase().includes(q)));
  shown = Array.from(criterion.set, (n) => n - 1).filter(match);
  $("counts").textContent = shown.length + " / " + lines.length;
  buttons.clear();
  for (const i of shown) {
    const btn = html("button", "");
    const name = lines[i][0].text;
    btn.append(html("span", number(i), "number"), html("bdi", name));
    if (issues[i].length) btn.append(pill(issues[i][0]));
    btn.onclick = () => select(i);
    btn.title = name;
    buttons.set(i, btn);
  }
  $("list").replaceChildren(...buttons.values());
  if (!shown.length) {
    $("empty").hidden = false;
    $("proof").hidden = $("study").hidden = true;
    return;
  }
  $("empty").hidden = true;
  $("proof").hidden = $("study").hidden = false;
  select(buttons.has(selected) ? selected : shown[0]);
}
function select(i) {
  if (!buttons.has(i)) return;
  buttons.get(selected)?.removeAttribute("aria-current");
  selected = i;
  const btn = buttons.get(i);
  btn.setAttribute("aria-current", true);
  const box = $("list").getBoundingClientRect(),
    area = btn.getBoundingClientRect();
  if (area.top < box.top || area.bottom > box.bottom) $("list").scrollTop += area.top - box.top - 6;
  const pos = shown.indexOf(i);
  $("prev").disabled = pos === 0;
  $("next").disabled = pos === shown.length - 1;
  $("counter").textContent = "#" + number(i);
  $("word").textContent = lines[i][0].text;
  $("status").replaceChildren(...(issues[i].length ? issues[i].map(pill) : [pill()]));
  const variants = report.labels[i];
  const which = variants.findIndex((s) => details(s).some((d) => d.warn));
  showVariant(Math.max(which, 0));
  browser(variants);
}
function showVariant(i) {
  variant = i;
  const variants = report.labels[selected],
    v = variants[i];
  $("forms").replaceChildren(
    ...variants.map((s, j) => button(labelOf(s), i === j, () => showVariant(j))),
  );
  $("width").textContent =
    v.glyphs + " glyph" + (v.glyphs === 1 ? "" : "s") + " · " + v.advance + " units";
  const all = details(v);
  const first = Math.max(
    0,
    all.findIndex((d) => d.warn),
  );
  function detail(i) {
    const line = lines[selected][variant],
      d = all[i];
    $("focus").replaceChildren(
      ...all.map((item, j) => {
        const text = item.bytes ? cluster(line.text, item.bytes) : "";
        const btn = button(item.title + (text ? " · " + text : ""), i === j, () => detail(j));
        if (item.warn && i !== j) btn.classList.add("warn");
        if (item.bytes) btn.title = codes(text);
        return btn;
      }),
    );
    $("focus").hidden = all.length < 2;
    draw(line, d);
    $("note").textContent = d.note;
    $("note").classList.toggle("warn", !!d.warn);
    $("codes").textContent = d.bytes
      ? codes(cluster(line.text, d.bytes)) + " · bytes " + d.bytes.join("–")
      : codes(line.text);
    if (d.bytes) {
      const raw = cluster(line.text, d.bytes);
      if (raw !== raw.normalize("NFD"))
        $("codes").textContent += " · NFD " + codes(raw.normalize("NFD"));
    }
    $("metrics").replaceChildren();
    if (d.m)
      for (const [name, key] of [
        ["Vertical gap", "vertical_gap"],
        ["Horizontal overlap", "horizontal_overlap"],
        ["Centre offset", "center_offset"],
      ]) {
        const div = html("div", "");
        const warn = key !== "center_offset" && d.m[key] <= 0;
        div.append(html("small", name), html("b", signed(d.m[key]), warn ? "warn" : ""));
        $("metrics").append(div);
      }
  }
  detail(first);
}
function details(s) {
  const out = [];
  for (const [key, title, note] of [
    [
      "missing",
      "Missing",
      "The font cannot shape this cluster. Inspect the missing drawings and any intermediate composed form.",
    ],
    [
      "unrendered",
      "Blank",
      "A visible glyph has no drawable outline. Check the original artwork and export.",
    ],
  ])
    for (const bytes of s[key]) out.push({ bytes, title, note, warn: true });
  for (const v of s.outside_line)
    out.push({
      bytes: v.bytes,
      title: "Line",
      warn: true,
      note:
        "Glyph box extends " +
        v.above +
        " units above ascent and " +
        v.below +
        " below descent. Inspect the ink at actual line spacing.",
    });
  if (s.same_layout === false)
    out.push({
      title: "Layout",
      warn: true,
      note: "The glyphs, direction or positions differ from the input. Compare the spellings below.",
    });
  for (const n of s.script_conflicts)
    out.push({
      title: "Script",
      warn: true,
      note: "Incompatible script requirements at byte " + n + ". Verify the base and mark.",
    });
  for (const n of s.bidi_controls)
    out.push({
      title: "Direction",
      warn: true,
      note: "A directional control occurs at byte " + n + ". Verify the reading order.",
    });
  for (const a of s.accents) {
    const bytes = a.bytes;
    if (a.kind === "positioned") {
      for (const m of a.measurements) {
        const check = s.mark_review.some((r) => r.mark === m.mark);
        const warn = m.vertical_gap <= 0 || m.horizontal_overlap <= 0 || check;
        const side = m.above ? "above" : "below";
        const host = m.reference === a.glyphs[0] ? "base" : "previous mark";
        const note =
          m.horizontal_overlap <= 0
            ? "The mark sits beside the " +
              host +
              ". Check its anchor and whether a side-by-side arrangement is deliberate."
            : m.vertical_gap <= 0
              ? "Vertical bounds meet or cross. Check the mark " +
                side +
                " the " +
                host +
                " for a collision or displaced anchor."
              : check
                ? "The stored glyph boxes triggered a warning. Compare the actual curve bounds and review the mark."
                : "The mark sits " +
                  side +
                  " the " +
                  host +
                  ". Check the measured gap at reading size.";
        out.push({ title: "Mark " + (m.mark - a.glyphs[0]), bytes, m, warn, note });
      }
    } else if (a.kind === "single_glyph")
      out.push({
        bytes,
        title: "One glyph",
        note: "This cluster shapes as a single glyph. Inspect its accent as part of the drawing.",
      });
    else if (!s.missing.some(([b]) => b === bytes[0]))
      out.push({
        bytes,
        title: "Unchecked",
        warn: true,
        note: "Cannot identify a directly positioned mark in this cluster. Check the shaped glyphs visually.",
      });
  }
  const first = {
    title: "Whole line",
    note: "Compare the input and its canonical spellings in this browser.",
  };
  if (s.missing_direct.length)
    first.note =
      "No direct mapping for " +
      s.missing_direct.join(", ") +
      ". " +
      (s.missing.length ? "Inspect the missing clusters." : "Shaping can still draw the input.");
  return [first, ...out];
}
function draw(line, detail) {
  const art = $("art");
  art.replaceChildren();
  const svg = (node, name, attrs) => {
    const el = document.createElementNS(art.namespaceURI, name);
    for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, val);
    node.append(el);
    return el;
  };
  const guides = svg(art, "g", {}),
    ink = svg(art, "g", { transform: "scale(1 -1)" });
  const observed = [];
  const { ascent, descent } = report.line_metrics;
  line.glyphs.forEach(([id, x, y, advance, a, b], i) => {
    const here = detail.bytes && a === detail.bytes[0];
    const m = detail.m;
    const mark = m && m.mark === i;
    const tone = mark
      ? detail.warn
        ? "var(--warn)"
        : "var(--violet)"
      : m && m.reference === i
        ? "var(--teal)"
        : here && !m
          ? detail.warn
            ? "var(--warn)"
            : "var(--teal)"
          : "var(--ink)";
    const group = svg(ink, "g", {
      transform: "translate(" + x + " " + y + ")",
      opacity: !detail.bytes || here ? 1 : 0.18,
      fill: tone,
    });
    if (!id)
      svg(group, "rect", {
        x: 0,
        y: 0,
        width: Math.max(advance, em * 0.28),
        height: em * 0.7,
        stroke: "var(--warn)",
        "stroke-width": em / 90,
        "stroke-dasharray": em / 24,
        fill: "none",
      });
    else if (paths[id]) svg(group, "path", { d: paths[id] });
    const rect = group.getBBox();
    observed.push({ x: rect.x + x, y: rect.y + y, w: rect.width, h: rect.height, here });
  });
  const relevant = observed.filter((g) => g.h && (g.here || !detail.bytes));
  const boxes = relevant.length ? relevant : [{ x: 0, y: 0, w: em, h: em }];
  const left = Math.min(...boxes.map((g) => g.x)),
    right = Math.max(...boxes.map((g) => g.x + g.w));
  const top = Math.max(ascent, ...boxes.map((g) => g.y + g.h)),
    bottom = Math.min(descent, ...boxes.map((g) => g.y));
  const w = Math.max(right - left + em * 0.32, em * 1.25),
    h = top - bottom + em * 0.19;
  const cx = (left + right) / 2;
  art.setAttribute("viewBox", [cx - w / 2, -top - em * 0.095, w, h].join(" "));
  for (const y of [0, ascent, descent]) {
    svg(guides, "line", {
      x1: cx - w * 5,
      x2: cx + w * 5,
      y1: -y,
      y2: -y,
      stroke: y ? "#b7c3bb" : "#7f958c",
      "stroke-dasharray": y ? "5 5" : "none",
      "vector-effect": "non-scaling-stroke",
    });
  }
  if (detail.m) {
    for (const index of [detail.m.reference, detail.m.mark]) {
      const r = observed[index];
      svg(art, "rect", {
        x: r.x,
        y: -r.y - r.h,
        width: r.w,
        height: r.h,
        stroke:
          index === detail.m.mark ? (detail.warn ? "var(--warn)" : "var(--violet)") : "var(--teal)",
        fill: "none",
        "stroke-dasharray": "3 3",
        "vector-effect": "non-scaling-stroke",
      });
    }
  }
}
const settings = (map, key) =>
  Object.entries(map)
    .map(([tag, v]) => JSON.stringify(tag) + " " + (key ? v[key] : v))
    .join(", ") || "normal";
let faceStatus = "Loading the embedded font…";
document.fonts
  .load("22px Sample")
  .then((faces) => {
    faceStatus = faces.length
      ? "Check actual font selection in the target app. Browsers can substitute missing characters."
      : "Embedded font unavailable.";
  })
  .catch(() => {
    faceStatus = "The browser rejected the embedded font. Read the outlines above.";
  })
  .finally(() => browser(report.labels[selected]));
function browser(variants) {
  const pairs = lines[selected].map((line, i) => {
    const row = html("div", "");
    const item = html("span", line.text, "sample");
    item.lang = report.language || "";
    item.dir = variants[i].direction;
    item.style.fontVariationSettings = settings(report.axes, "value");
    item.style.fontFeatureSettings = settings(report.features);
    row.append(html("span", labelOf(variants[i]), "caps"), item);
    return row;
  });
  $("read").replaceChildren(...pairs);
  $("local").textContent = faceStatus;
}
$("query").oninput = list;
$("filter").onchange = list;
$("size").oninput = () => {
  const n = $("size").value;
  document.documentElement.style.setProperty("--size", n + "px");
  $("px").value = n + " px";
};
$("prev").onclick = () => select(shown[shown.indexOf(selected) - 1]);
$("next").onclick = () => select(shown[shown.indexOf(selected) + 1]);
document.addEventListener("keydown", (e) => {
  if (["INPUT", "SELECT"].includes(e.target.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === "ArrowLeft") $("prev").click();
  if (e.key === "ArrowRight") $("next").click();
});
list();
