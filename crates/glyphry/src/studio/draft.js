// A draft holds private editor state, even when a patch would be incomplete.
// The editor never imports links, original drawings or proposal preconditions.
let savedDraft;
function draftMatches(patch) {
  return savedDraft === JSON.stringify(patch);
}

function captureDraft() {
  const width = Number($("width").value);
  const styles = [...cuts.values()].map((cut) => ({
    key: cut.key ?? null,
    tiles: [...cut.drafts].map(([c, state]) => ({
      c,
      width: state.blank[0].length,
      undo: state.undo,
      after: cut.overrides.get(c),
      metric: cut.spacing[c],
    })),
  }));
  return {
    glyphry_draft: 1,
    snapshot: project.snapshot,
    styles,
    selected,
    active: active.key ?? null,
    sample: $("sample").value,
    customSample,
    width,
    zoom: Number($("zoom").value),
  };
}

const cellWidth = (value) => Number.isInteger(value) && value >= 1 && value <= 64;
function verifyDraft(valid) {
  if (!valid) throw new Error("Invalid draft");
}
function readCut(cut, saved) {
  verifyDraft(saved.key === (cut.key ?? null) && Array.isArray(saved.tiles));
  const drafts = new Map(),
    overrides = new Map(),
    spacing = { ...cut.start };
  for (const { c, width, after, metric, undo } of saved.tiles) {
    verifyDraft(
      typeof c === "string" &&
        validCharacter(c) &&
        !drafts.has(c) &&
        cellWidth(width) &&
        Array.isArray(undo),
    );
    const prior = cut.tiles[c]?.resolved;
    function entry(item) {
      verifyDraft(item && typeof item === "object" && !Array.isArray(item));
      const { after, metric } = item;
      if (after !== undefined) {
        verifyDraft(
          Array.isArray(after) &&
            after.length === 16 &&
            typeof after[0] === "string" &&
            cellWidth(after[0].length) &&
            (!prior || prior[0].length === after[0].length) &&
            after.every(
              (row) =>
                typeof row === "string" && row.length === after[0].length && /^[.#]+$/.test(row),
            ),
        );
      }
      if (metric !== undefined) {
        verifyDraft(
          multiple &&
            !cut.match &&
            Array.isArray(metric) &&
            metric.length === 2 &&
            metric.every(Number.isInteger) &&
            metric[0] >= 1 &&
            metric[0] <= 65 &&
            Math.abs(metric[1]) <= 64,
        );
      }
      return { after, metric };
    }
    entry({ after, metric });
    if (after) overrides.set(c, after);
    if (metric) spacing[c] = metric;
    else delete spacing[c];
    drafts.set(c, { blank: Array(16).fill(".".repeat(width)), undo: undo.map(entry) });
  }
  return { drafts, overrides, spacing };
}

function readDraft(data) {
  verifyDraft(data?.glyphry_draft === 1 && typeof data.snapshot === "string");
  if (data.snapshot !== project.snapshot) return null;
  verifyDraft(
    Array.isArray(data.styles) &&
      data.styles.length === cuts.size &&
      typeof data.sample === "string" &&
      data.sample.length <= $("sample").maxLength &&
      typeof data.customSample === "boolean" &&
      cellWidth(data.width) &&
      Number.isInteger(data.zoom) &&
      [...$("zoom").options].some((option) => Number(option.value) === data.zoom) &&
      typeof data.selected === "string" &&
      validCharacter(data.selected),
  );
  const states = new Map([...cuts.values()].map((cut, i) => [cut, readCut(cut, data.styles[i])]));
  const selectedCut = cuts.get(data.active ?? undefined);
  verifyDraft(states.get(selectedCut)?.drafts.has(data.selected));
  return { data, states, selectedCut };
}
function applyDraft({ data, states, selectedCut }) {
  active = selectedCut;
  for (const [cut, state] of states) {
    cut.drafts = state.drafts;
    cut.overrides = state.overrides;
    cut.spacing = state.spacing;
  }
  invalidateStyles();
  const visible = new Set(chars);
  for (const cut of cuts.values()) for (const c of cut.drafts.keys()) visible.add(c);
  $("tiles").replaceChildren();
  buttons.clear();
  for (const c of visible) tileButton(c);
  $("width").value = data.width;
  $("zoom").value = data.zoom;
  $("sample").value = data.sample;
  customSample = true;
  select(data.selected, active.drafts.get(data.selected).blank[0].length);
  customSample = data.customSample;
  savedDraft = JSON.stringify(collect().patch);
}
function draftMessage(text, error = false) {
  const note = $("draftMessage");
  note.hidden = false;
  note.toggleAttribute("data-error", error);
  note.textContent = text;
}
$("saveDraft").onclick = () => {
  const state = captureDraft();
  if (!cellWidth(state.width)) return draftMessage("Choose a new tile width from 1 to 64.", true);
  saveJSON(state, family.replaceAll(" ", "-") + ".draft.json");
  savedDraft = JSON.stringify(collect().patch);
  draftMessage(
    "Draft downloaded. Keep the file private. It includes sample text and undo history. Use Resume on this page to continue.",
  );
};
$("resume").onclick = () => $("resumeFile").click();
$("resumeFile").onchange = async () => {
  const file = $("resumeFile").files[0];
  if (!file) return;
  $("resumeFile").value = "";
  let candidate;
  try {
    candidate = readDraft(JSON.parse(await file.text()));
  } catch {
    return draftMessage(
      "Choose a valid Studio .draft.json file. A patch opens with glyphry studio.",
      true,
    );
  }
  if (!candidate)
    return draftMessage(
      "This draft needs the same project and starting proposal. Reopen the original Studio page.",
      true,
    );
  const { patch, changes } = collect();
  const modified = multiple
    ? JSON.stringify(patch) !== savedFamily
    : changes.some(({ edit }) => saved.get(edit.target) !== JSON.stringify(edit));
  if (
    (modified || customSample) &&
    !confirm("Replace this page’s current edits and sample with the saved draft?")
  ) {
    return draftMessage("Kept this page’s edits and sample.");
  }
  applyDraft(candidate);
  draftMessage("Draft restored. Review edits before downloading a patch.");
};
