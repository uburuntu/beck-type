# A font for a real project

## Brief for the agent developing Beck Type

You are working in `uburuntu/beck-type`. Help a creator ask their own agent for a font, use it in a real project and refine one detail without starting over. They should be able to stop as soon as the result works or take control of individual drawings. Most will never learn a font editor.

Start with this request.

> Make a cheerful pixel font for my game.

Then handle a second request against the delivered project.

> Make the zero easier to tell from O. Keep the score width, my edited exclamation mark and all other drawings exactly as they were.

Read [AGENTS.md](AGENTS.md), [PLAN.md](PLAN.md), the installable [CLI](toolkit/beck_cli/) and the [reference guide](references/README.md). Check the current branch and respect concurrent work. Treat this document as a proposal. Use [SKILL.md](SKILL.md) for operations that actually ship.

**Your first task is a design review.** Walk the two requests through the current code. Identify what works, what can be wrapped and the first missing operation. Compare the smallest viable implementations using the same input. Propose the specific module boundaries, data that must survive a revision, user-visible behavior, compatibility risks, tests and a reversible first change. Explain which parts of this proposal to simplify or reject. If already tasked with implementation, continue with the smallest verified step in the plan. Keep unrelated work intact.

The owner values a polished result, very little ceremony and room for obsessive manual refinement. Prefer mature libraries and licensed assets. Build the part that connects a design choice to a result a creator can see, use and revise. Avoid making a new editor, compiler, model service or migration project a prerequisite.

## What an intent means

An intent states what the creator wants the result to do. It outlives a particular model, compiler and source typeface. A short direction like “cheerful” invites a design choice. A constraint like “six digits must fit in 48 pixels” invites a test. Never turn the first into a fake quality score or the second into a suggestion.

Below is an illustrative second request for a synthetic 16 px HUD. Field names are open for review. The CLI does not yet parse this example. Adopt only the fields the trial needs.

```json
{
  "version": 1,
  "goal": "Distinguish zero from capital O",
  "direction": ["playful", "pixel"],
  "target": {"surface": "score", "pixels_per_em": 16, "max_width_px": 48},
  "examples": ["O0", "000000", "105080"],
  "controls": ["O!", "111111", "PLAY"],
  "edit_scope": {"allow": ["U+0030"], "protect": ["U+0021"]},
  "keep": ["digit_advances", "line_metrics"]
}
```

A successful implementation can record these facts in existing project data and a small sidecar. Do not make users write this by hand. Do not commit real game dialogue to a reusable public example.

| Information | Who decides | What survives |
|---|---|---|
| Intent | The creator through an agent | Goal, required text or local reference, use sizes, constraints, permitted edits and examples |
| Design choice | Agent, overridable by the creator | Selected basis, style decisions, alternative chosen, reasons, affected forms and unresolved questions |
| Editable source | Agent or human | Actual cells or native outlines, metrics, components, manual edits and protected areas |
| Recipe | Beck | Exact inputs, digests, tool versions, operation order, output options, rights and any seed actually used |
| Evidence | Beck and the reviewer | Results on final files, target observations, controls, exclusions and visual decisions |

Rebuild from the chosen drawings and recipe without consulting a model. Replaying a text prompt cannot guarantee the same font. A seed alone cannot recover missing artwork. Keep the original conversation private. Keep a portable project editable without access to the original conversation.

## Suggested architecture

**The external agent** interprets the brief, reads authorized project context, proposes or draws a coherent design and looks at the result. Infer sensible defaults. Ask only when an answer materially changes correctness, rights or the creative direction. Return one usable result with a short explanation and an easy next edit.

**The installable Beck CLI** exposes discoverable, composable operations and stable JSON diagnostics. Extend [the existing entry point](toolkit/beck_cli/cli.py) first. Preserve its commands, exit codes and wheel independence. Keep the collection runner and offline workbench compatible. A game or website should need only the resulting font and any relevant notices at runtime.

**The creation path** resolves the brief to editable inputs and a checked build. Start with one thin adapter. Compare the simplest licensed basis with drawing a small original grid. Compare [pixel-font-builder](https://github.com/TakWolf/pixel-font-builder) with a small FontTools baseline on the same grid. Check counter holes, diagonal contacts, exact advances, name records, dependency cost and deterministic output. An adapter may generate a temporary TTF to pass into the existing binary pipeline or produce an editable UFO for the source pipeline. Keep the actual grid or native source in the editable kit. A compiled file alone loses the design choices.

| Existing boundary | First question to answer |
|---|---|
| [Project inputs](toolkit/beck_cli/project.py) | Can the resolved job emit an ordinary build description and keep design data separate? Preserve existing project validation and source pins. |
| [Builder](toolkit/beck_cli/builder.py) | Can a creator workflow stage inputs in a fresh directory and use the current packaging logic, with the editable kit assembled around its checked artifacts? |
| [Validation](toolkit/beck_cli/validation.py) | Which font checks already exist? Add only missing requirements such as a score width at a requested size. Report requested checks that could not run. |
| [Comparison](toolkit/beck_cli/compare.py) | Can an explicit scope permit the new zero while rejecting edits to shared controls, spacing, alternate drawings or layout behavior? Explain any unmeasured cases. |
| [Workbench](toolkit/workbench/) and [Pairwise](families/pairwise/) | Reuse proof, semantic options and replay ideas where they fit. Avoid assuming every drawing is an edit to a fixed template or shipping the collection in the wheel. |

## Make the first two passes instructive

1. **Choose the artwork.** If a suitable font can be licensed, document its origin and what changed. For an original-art request, make original editable drawings. A rename alone cannot establish original authorship. Use one grid, baseline, spacing policy and recurring shape idea. Inspect letters, digits and punctuation together.
2. **Prove fit.** Render the actual file at the declared sizes. Test long labels, changing digits and ambiguous forms. Establish which font drew them. Check names, version, author and license fields against known facts. Distinguish a technical pass, a target-app observation and a human preference.
3. **Deliver with little ceremony.** Put the usable font, a relevant preview and the shortest integration instructions first. Include editable inputs, a repeatable recipe, provenance, notices, coverage and diagnostic results with the kit. Include web formats when requested. Keep private test material out of shared bundles.
4. **Make a real revision.** Save a hand edit to `!` and reopen the project with a fresh agent. Compare the current source against the last generated state. Preserve the artist’s edit, modify only the permitted zero and check the new output against the pre-revision baseline. If both edits touch the same shape, return an explicit conflict and a preview. A per-glyph digest and a refusal to overwrite can suffice initially.
5. **Try to break it.** Missing required glyph, unintended width change, missing notice, a protected glyph edited through a component, or an unavailable checker. Demonstrate that each relevant failure is surfaced accurately. Keep the last good result recoverable.

## Where to stop

Prefer one real project with a second revision to many sample exports. Add a new abstraction only when a second use case reveals what is genuinely shared. If a request can be fulfilled by invoking an existing tool, measure the benefit of wrapping it. Keep an escape route to conventional sources. Evaluate design quality with people who care about the result.
