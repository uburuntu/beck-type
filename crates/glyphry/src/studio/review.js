// Keep the single-drawing, grouped grid and pinned family formats distinct.
// The browser can suggest changes. Glyphry validates each against its source.
function collect() {
  const styles = {},
    spacing = {},
    changes = [];
  let gridEdits = [];
  for (const cut of cuts.values()) {
    const edits = cut.edits();
    if (edits.length) styles[cut.key] = edits;
    if (!multiple) gridEdits = edits;
    const adjustments = cut.adjustments();
    if (Object.keys(adjustments).length) spacing[cut.key] = adjustments;
    const affected = new Map(edits.map((e) => [e.target, e]));
    for (const c of Object.keys(adjustments)) if (!affected.has(c)) affected.set(c, null);
    if (cut.match) {
      for (const c of Object.keys(cut.tiles)) {
        if (!affected.has(c) && !equal(cut.metric(c, true), cut.metric(c))) affected.set(c, null);
      }
    }
    for (const [target, edit] of affected) changes.push({ cut, target, edit });
  }
  let patch = composition ? { edits: gridEdits, composition } : gridEdits;
  if (multiple) {
    patch = { ...project.patch, styles };
    if (patch.derivation) {
      const rules = {};
      for (const cut of cuts.values()) {
        if (!cut.rule) continue;
        const track = [...cut.tracked].filter((c) => !cut.overrides.has(c)).join("");
        if (track) rules[cut.key] = { ...cut.rule, track };
      }
      if (Object.keys(rules).length) patch.derivation = rules;
      else delete patch.derivation;
    }
    if (Object.keys(spacing).length) patch.spacing = spacing;
  }
  return { patch, changes };
}

function saveJSON(patch, file) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(patch, null, 2)], { type: "application/json" }),
  );
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
function download(patch, file) {
  saveJSON(patch, file);
  if (multiple) savedFamily = JSON.stringify(patch);
  else
    for (const item of Array.isArray(patch) ? patch : (patch.edits ?? [patch]))
      saved.set(item.target, JSON.stringify(item));
  const code = document.createElement("code");
  code.textContent = "glyphry apply . " + file;
  $("status").replaceChildren(
    "Move " + file + " to the project and run ",
    code,
    ". Regenerate Studio before revising these tiles again.",
  );
}
window.addEventListener("beforeunload", (e) => {
  const { changes, patch } = collect();
  if (!changes.length || draftMatches(patch)) return;
  if (
    multiple
      ? JSON.stringify(patch) !== savedFamily
      : changes.some(({ edit }) => saved.get(edit.target) !== JSON.stringify(edit))
  ) {
    e.preventDefault();
    e.returnValue = true;
  }
});
$("save").onclick = () =>
  download(
    active.edits().find((e) => e.target === selected),
    name(selected) + ".patch",
  );

function problem(changes) {
  // A new glyph can be painted one cut at a time, but all must ship together.
  for (const cut of cuts.values()) {
    for (const c of cut.tracked) {
      if (!cut.overrides.has(c) && cut.derived(c).clipped)
        return (
          cut.label +
          " · " +
          identify(c) +
          " clips ink. Undo the change to " +
          cut.rule.from +
          " or adjust pad and derive again."
        );
    }
  }
  const affected = new Set(changes.map((change) => change.target));
  for (const c of affected) {
    for (const cut of cuts.values()) {
      const tile = cut.drawing(c);
      if (!tile) return "Draw " + identify(c) + " in " + cut.label + " too.";
      if (c.trim() && !hasInk(tile))
        return "Add ink or reset " + identify(c) + (multiple ? " in " + cut.label : "") + ".";
    }
  }
  if (multiple) {
    const chars = new Set([...Object.keys(cuts.get("Regular").tiles), ...affected]);
    for (const cut of cuts.values()) {
      const collision = cut.collision(chars);
      if (collision) return collision;
      const widths = new Set([...project.tabular].map((c) => cut.metric(c)[0]));
      if (widths.size > 1)
        return "Keep the advance equal for " + project.tabular + " in " + cut.label + ".";
    }
  }
  const stale = Object.entries(composition?.bases ?? {})
    .filter(([c, b]) => !equal(active.drawing(c), b))
    .map(([c]) => identify(c));
  if (stale.length) return "Reset " + stale.join(", ") + " or compose again. These bases changed.";
  return "";
}

function thumbnail(cut, c, before) {
  const tile = before ? cut.tiles[c]?.resolved : cut.drawing(c);
  const box = document.createElement("div");
  if (!tile) {
    box.textContent = before ? "New" : "Missing";
    return box;
  }
  const surface = document.createElement("canvas");
  surface.setAttribute("aria-label", c + (before ? " before" : " after"));
  const [advance, shift] = cut.metric(c, before);
  const start = Math.min(0, shift);
  const end = Math.max(advance, shift + tile[0].length);
  surface.width = (end - start + 4) * 4;
  surface.height = 80;
  const pen = surface.getContext("2d");
  pen.translate((2 - start) * 4, 8);
  paint(pen, tile, shift * 4, 4, ink);
  if (!multiple) return surface;
  guides(pen, advance, 0, 4);
  const info = document.createElement("div");
  info.className = "metric";
  info.textContent = advance + " / " + signed(shift);
  box.append(surface, info);
  return box;
}
function reviewRow({ cut, target: c, edit }) {
  const row = document.createElement("div"),
    info = document.createElement("div");
  const open = document.createElement("button"),
    detail = document.createElement("small");
  open.textContent =
    (multiple ? cut.label + " · " : "") + (isPrivate(c) ? "Symbol" : c) + "  " + name(c);
  const after = edit?.after,
    result = edit?.result,
    resolved = cut.tiles[c]?.resolved;
  detail.textContent = !edit
    ? cut.match
      ? "Width from " + cut.match
      : cut.spacing[c]
        ? "Spacing"
        : "Default spacing"
    : result
      ? "Follows " + identify(after)
      : !resolved
        ? "New drawing"
        : typeof cut.tiles[c].before === "string"
          ? "Detach from " + identify(cut.tiles[c].before)
          : "Redraw";
  if (cut.tracked.has(c))
    detail.textContent = cut.overrides.has(c)
      ? "Local drawing · stops following " + cut.rule.from
      : "Derived from " + cut.rule.from;
  open.append(detail);
  open.onclick = () => {
    $("changes").close();
    activate(cut, c);
  };
  info.append(open);
  if (result && resolved) {
    const pin = document.createElement("button");
    pin.className = "pin";
    pin.textContent = "Detach and keep original";
    pin.onclick = () => {
      cut.open(c, resolved[0].length);
      cut.remember(c);
      cut.overrides.set(c, resolved.slice());
      invalidateStyles();
      select(selected);
      review();
    };
    info.append(pin);
  }
  row.append(info, thumbnail(cut, c, true), thumbnail(cut, c, false));
  return row;
}
function review() {
  const { patch, changes } = collect();
  const panel = $("review");
  const header = document.createElement("div");
  for (const label of ["Tile", "Before", "After"]) {
    const tag = document.createElement("span");
    tag.textContent = label;
    tag.className = "label";
    header.append(tag);
  }
  panel.replaceChildren(header, ...changes.map(reviewRow));
  const detached = [...cuts.values()].some((cut) =>
    [...cut.tracked].some((c) => cut.overrides.has(c)),
  );
  const shared =
    detached ||
    changes.some(
      ({ cut, target, edit }) => edit?.result || cut.tracked.has(target) || (!edit && cut.match),
    );
  $("ruleNotice").hidden = !detached;
  $("saveRules").hidden = !detached || !patch.derivation;
  if (detached) {
    $("ruleNotice").textContent = patch.derivation
      ? "A hand edit leaves the rule. Keep the updated cuts.json for your next revision."
      : "The last tracked drawing is now independent. Retire the old rules and use propose next time.";
    $("saveRules").onclick = () => saveJSON(patch.derivation, "cuts.json");
  }
  $("confirm").hidden = !shared;
  if (multiple)
    $("confirmText").textContent = detached
      ? "I’ve checked the new independent drawings and all shared changes."
      : "I’ve checked the linked drawings and shared advances.";
  $("accept").checked = false;
  const issue = problem(changes);
  $("problem").textContent = issue;
  function check() {
    $("group").disabled = $("saveRules").disabled = !!issue || (shared && !$("accept").checked);
  }
  $("accept").onchange = check;
  check();
  $("reviewTitle").textContent = "Review edits (" + changes.length + ")";
  $("group").onclick = () => {
    download(patch, groupFile);
    $("changes").close();
  };
}
$("reviewButton").onclick = () => {
  review();
  $("changes").showModal();
  $("review").scrollTop = 0;
};
$("close").onclick = () => $("changes").close();
start();
