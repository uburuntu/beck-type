"use strict";
const $ = (id) => document.getElementById(id);
const [family, report, paths] = JSON.parse($("data").textContent);
const {
  locations,
  axis,
  concerns,
  controls,
  interior_only,
  within_one_unit,
  checked,
  min_gap,
  units_per_em: em,
} = report;
const pairs = [...concerns, ...controls];
const start = locations[0],
  end = locations.at(-1);
const fmt = (n) => Number(n.toFixed(2)).toString();
const range = axis + " " + fmt(start) + "–" + fmt(end);
const summary = (r) => (r.relation === "separate" ? fmt(r.gap) : r.relation);
const worst = (p) => p.readings.find((r) => r.coordinate === p.tightest);
const draws = (tag, props, parent) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(props)) node.setAttribute(k, v);
  parent.append(node);
  return node;
};
$("family").textContent = family;
document.title = family + " / Axis clearance";
$("scale").textContent = range + " · " + em + " units per em";
$("summary").textContent =
  checked.toLocaleString() +
  (checked === 1 ? " pair checked at " : " pairs checked at ") +
  locations.length +
  " locations · " +
  concerns.length +
  " for review · " +
  interior_only +
  " only between the endpoints" +
  (within_one_unit ? " · " + within_one_unit.toLocaleString() + " short by at most one unit" : "");
const filters = [
  [controls.length ? "All measured" : "All for review", () => true],
  ...(controls.length
    ? [
        ["For review", (p) => p.readings.some((r) => r.concern)],
        ["Clear throughout", (p) => p.readings.every((r) => !r.concern)],
      ]
    : []),
  ["Contact risk or >1 unit short", (p) => ["contact_risk", "tight"].includes(p.priority)],
  ["Only between endpoints", (p) => p.interior_only],
  ["Possible contact", (p) => p.priority === "contact_risk"],
  ["Short by at most 1 unit", (p) => p.priority === "within_one_unit"],
];
for (const [i, [name, matches]] of filters.entries()) {
  const count = pairs.filter(matches).length;
  const option = new Option(name + " (" + count + ")", i);
  option.disabled = !count;
  $("filter").add(option);
}
let selection = [],
  buttons = [],
  selected = 0;
function button(title, click) {
  const b = document.createElement("button");
  b.textContent = title;
  b.onclick = click;
  return b;
}
function list() {
  const query = $("query").value;
  const active = filters[Number($("filter").value)] || filters[0];
  selection = pairs.filter((p) => active[1](p) && p.pair.includes(query));
  buttons = selection.map((p, i) => {
    const b = button("", () => select(i));
    const title = document.createElement("b");
    title.textContent = p.pair;
    const note = document.createElement("span");
    note.textContent = summary(worst(p));
    if (p.interior_only) note.textContent += " · mid";
    if (p.priority === "clear") note.textContent += " · clear";
    b.append(title, note);
    return b;
  });
  $("pairs").replaceChildren(...buttons);
  $("inspect").hidden = !selection.length;
  $("empty").hidden = !!selection.length;
  if (selection.length) select(0);
  else if (!pairs.length)
    $("empty").textContent = "No sampled concerns at a minimum of " + min_gap + " units.";
}
function select(i) {
  buttons[selected]?.setAttribute("aria-pressed", "false");
  selected = i;
  const item = selection[i];
  const b = buttons[i];
  b.setAttribute("aria-pressed", "true");
  const box = $("pairs").getBoundingClientRect(),
    area = b.getBoundingClientRect();
  if (area.top < box.top || area.bottom > box.bottom) $("pairs").scrollTop += area.top - box.top;
  $("pair").textContent = item.pair;
  $("position").textContent = i + 1 + " of " + selection.length;
  $("prev").disabled = i === 0;
  $("next").disabled = i + 1 === selection.length;
  plot(item);
  show(locations.indexOf(item.tightest));
}
function plot(pair) {
  const chart = $("plot");
  chart.replaceChildren();
  const vals = pair.readings.map((r) => r.gap);
  const low = Math.max(0, Math.min(...vals, min_gap) - 1),
    high = Math.max(...vals, min_gap) + 1;
  const x = (n) => 10 + (780 * (n - start)) / (end - start);
  const y = (v) => 100 - (90 * (v - low)) / (high - low);
  draws(
    "line",
    {
      x1: 10,
      x2: 790,
      y1: y(min_gap),
      y2: y(min_gap),
      stroke: "#ad3918",
      "stroke-dasharray": "5 5",
    },
    chart,
  );
  draws(
    "polyline",
    {
      points: pair.readings.map((r) => [x(r.coordinate), y(r.gap)].join(",")).join(" "),
      fill: "none",
      stroke: "#0e6b61",
      "stroke-width": 2,
    },
    chart,
  );
  if (locations.length < 20)
    for (const r of pair.readings) {
      draws(
        "circle",
        { cx: x(r.coordinate), cy: y(r.gap), r: 4, fill: r.concern ? "#ad3918" : "#0e6b61" },
        chart,
      );
    }
  const marker = draws(
    "circle",
    { r: 6, fill: "#172c3e", stroke: "#fff", "stroke-width": 2 },
    chart,
  );
  chart.onclick = (e) => {
    const point = new DOMPoint(e.clientX, e.clientY).matrixTransform(
      chart.getScreenCTM().inverse(),
    );
    const nearest = locations.reduce(
      (best, at, i) =>
        Math.abs(x(at) - point.x) < Math.abs(x(locations[best]) - point.x) ? i : best,
      0,
    );
    show(nearest);
  };
  chart.setMarker = (r) => {
    marker.setAttribute("cx", x(r.coordinate));
    marker.setAttribute("cy", y(r.gap));
  };
}
function show(index) {
  const item = selection[selected],
    r = item.readings[index];
  const [a, b] = r.glyphs;
  const [x1, y1] = r.left,
    [x2, y2] = r.right;
  const cx = (x1 + x2) / 2,
    cy = (y1 + y2) / 2;
  const radius = Math.max(r.gap * 1.8, em * 0.078);
  for (const id of ["full", "detail"]) {
    const surface = $(id);
    surface.replaceChildren();
    const body = draws("g", { transform: "scale(1 -1)" }, surface);
    draws("path", { fill: "#1e303b", d: paths[index][a] }, body);
    draws(
      "path",
      {
        fill: "#126054",
        d: paths[index][b],
        transform: "translate(" + r.origin_delta + " " + r.vertical_delta + ")",
      },
      body,
    );
    const box = body.getBBox();
    if (id === "full") {
      const pad = em * 0.08;
      surface.setAttribute(
        "viewBox",
        [box.x - pad, -box.y - box.height - pad, box.width + 2 * pad, box.height + 2 * pad].join(
          " ",
        ),
      );
      draws(
        "rect",
        {
          x: cx - radius,
          y: cy - radius,
          width: 2 * radius,
          height: 2 * radius,
          stroke: "#ce501f",
          "stroke-width": em / 165,
          fill: "none",
        },
        body,
      );
    } else {
      surface.setAttribute(
        "viewBox",
        [cx - radius, -cy - radius, 2 * radius, 2 * radius].join(" "),
      );
      const color = "#e65a28";
      draws("line", { x1, x2, y1, y2, stroke: color, "stroke-width": radius * 0.024 }, body);
      for (const [x, y] of [r.left, r.right])
        draws(
          "circle",
          {
            cx: x,
            cy: y,
            r: radius * 0.045,
            fill: color,
            stroke: "white",
            "stroke-width": radius * 0.01,
          },
          body,
        );
    }
  }
  $("reading").textContent =
    summary(r) + (r.relation === "separate" ? " units" : "") + " · target " + min_gap;
  $("reading").className = r.concern ? "hot" : "cool";
  $("where").textContent = axis + " " + fmt(r.coordinate);
  $("location").max = locations.length - 1;
  $("location").value = index;
  $("location").setAttribute("aria-valuetext", axis + " " + fmt(r.coordinate));
  $("plot").setMarker(r);
  const ticks = locations
    .map((n, i) => i)
    .filter(
      (i) =>
        locations.length <= 10 ||
        i === 0 ||
        i === locations.length - 1 ||
        i === index ||
        locations[i] === item.tightest ||
        i % Math.round((locations.length - 1) / 4) === 0,
    );
  $("locations").replaceChildren(
    ...ticks.map((i) => {
      const line = item.readings[i];
      const b = button(fmt(line.coordinate), () => show(i));
      b.setAttribute("aria-pressed", i === index);
      const note = document.createElement("span");
      note.className = line.concern ? "hot" : "cool";
      note.textContent = summary(line);
      b.append(note);
      return b;
    }),
  );
  const tight = worst(item);
  $("advice").textContent =
    "Tightest sample at " +
    axis +
    " " +
    fmt(item.tightest) +
    " · " +
    summary(tight) +
    (item.drop_from_ends > 0.005
      ? " · " + fmt(item.drop_from_ends) + " units below the tighter endpoint."
      : ".") +
    (item.priority === "within_one_unit"
      ? " Within one unit of the target. Check rounding before editing."
      : item.interior_only
        ? " Both endpoints pass. Inspect the shapes between them."
        : item.readings.some((r) => r.concern)
          ? " Check the endpoints and the surrounding text."
          : " Clear at every sampled location.");
}
$("prev").onclick = () => select(selected - 1);
$("next").onclick = () => select(selected + 1);
$("location").oninput = (e) => show(Number(e.target.value));
$("filter").onchange = list;
$("query").oninput = list;
list();
