# A font for a real project

## Creator scenarios for Glyphry

Help someone ask their own agent for a font, receive a polished result that works in their project and refine it at any depth. Most creators should never have to learn a font editor. Keep a path open for precise human work on an individual drawing.

These examples explore possible workflows. [PLAN.md](PLAN.md) owns priorities and [ARCHITECTURE.md](ARCHITECTURE.md) owns implementation boundaries. The [reference guide](references/README.md) connects each question to existing tools. [SKILL.md](SKILL.md) covers the working Beck Type collection.

Consider two requests from the same creator.

> Give my game a cheerful pixel face. Players can type their names in English and Russian. Keep the score steady.

> Now make the zero easier to tell from O. Preserve all widths, my hand-edited exclamation mark and the other drawings.

The [game brief](references/PIXEL_GAME.md) gives the agent a blank grid and a licensed starting point to try independently. A [second project](references/MERIDIAN.md) already has the missing letters in its source. What should the tools remember between revisions? What evidence distinguishes a problem with a drawing from a problem with delivery?

Use the best existing implementation available under compatible terms. Take and develop a whole component when that speeds up creation. Record its origin and honor its license. No upstream update program is needed. Focus new work on translating a design choice into a reliable result the creator can inspect and change.

## An original face in two editions

> Give my coffee roastery a warm, slightly eccentric typeface for English and Russian labels. It should feel hand drawn, and I want people to recognize it on a crowded shelf. The name of each roast changes monthly.

> The new names feel cramped. Open up the lowercase letters and soften the ends of the strokes. Keep the little notch I cut into ж and leave the prices aligned.

These are design targets for the [current roadmap](PLAN.md#current-sequence). A useful first draft could be a handful of letters in two contrasting directions, set on the same plain label. Pick one idea that still reads at package size. Try it on a new roast and a small line of copy before drawing a whole alphabet. A licensed companion can carry ingredients or long text.

On the second pass, the agent needs to discover which shapes share a terminal, which edges share spacing and where the artist opted out. Let it compare the smallest useful alternatives on the new names. Changing a counter, a sidebearing or a pair can produce very different results. Show the affected words and a protected price and letter alongside them. Keep the accepted change editable for next month.

For a contrasting brief, try a restrained architecture journal. A tight headline, a column of captions and a page number should feel related. Let the intended reading size and the brief determine which differences matter. The [trial guide](qa/TYPE-DESIGN.md) describes how to compare the results.

## What an intent means

An intent states a desired outcome and constraints. The external agent can propose a concrete interpretation. “Cheerful” needs a visual decision. “Keep digit widths unchanged” needs a test. The user should not need to understand the underlying switches.

This illustrative example applies the zero revision from the game brief to the Meridian web project. The field names are open for review. The CLI does not yet parse this data.

```json
{
  "version": 1,
  "goal": "Distinguish zero from capital O",
  "target": {"surface": "web display name and preview", "text": "open-ended"},
  "examples": ["O0", "Алёна 01", "Łukasz 00"],
  "controls": ["O!", "Љиљана", "Әлия", "Але\u0308на"],
  "edit_scope": {"allow": ["U+0030"], "protect": ["U+0021"]},
  "keep": ["advances", "line_metrics", "approved_script_coverage"]
}
```

This example contains synthetic names. The examples are regression probes, never an exhaustive alphabet. The resolved project should preserve the previous coverage policy by reference. Keep private text and original briefs local.

| Information | Who decides | What survives |
|---|---|---|
| Intent | The creator through an agent | Goal, required text or local reference, use sizes, constraints, permitted edits and examples |
| Design choice | Agent, overridable by the creator | Selected basis, style decisions, alternative chosen, reasons, affected forms and unresolved questions |
| Editable source | Agent or human | Actual cells or native outlines, metrics, components, manual edits and protected areas |
| Recipe | Glyphry | Exact inputs, digests, tool versions, operation order, output options, rights and any seed actually used |
| Evidence | Glyphry and the reviewer | Results on final files, target observations, controls, exclusions and visual decisions |

Rebuild from the chosen drawings and recipe without consulting a model. Replaying a text prompt cannot guarantee the same font. A seed alone cannot recover missing artwork. Keep the original conversation private. Keep a portable project editable without access to the original conversation.

## Suggested architecture

**The external agent** interprets the brief, reads authorized project context, proposes or draws a coherent design and looks at the result. Infer sensible defaults. Ask only when an answer materially changes correctness, rights or the creative direction. Return one usable result with a short explanation and an easy next edit.

**The Glyphry CLI** exposes operations implemented in the Rust SDK. The [Python maintainer CLI](toolkit/beck_cli/cli.py) provides working examples and comparison cases. A game or website should need only the resulting font and any relevant notices at runtime.

Give the agent one short route from accepted choices to a complete kit. It should also be able to use the underlying operations individually. A useful first prototype exposes available source capabilities, previews an edit on representative strings, applies it in an isolated project and returns a tested artifact with a review image and structured findings. Let the agent request a contact sheet of letters, words and the target layout at multiple sizes, examine it and iterate before presenting one result. Keep operation names open until tested against a fresh agent.

A clean coverage report alone will not make a distinctive face. Ask the agent to select one characteristic detail that suits the project, explain what it changes, and show it at use size. For the game, compare stepped corners or counter shapes in Latin and Cyrillic words. For Meridian, compare the shape of the lowercase l with I and 1 before considering a small terminal edit. Preserve the other drawings and character widths. The later request about zero has a separate scope.

## Adapt, compose and draw

These are creative choices that can coexist in an editable project. They describe what a creator can do. The tool interface is still open.

**Adapt.** Inspect the actual upstream source before drawing anything. Look for existing alternates, axes and related glyphs. A missing form in a web subset may be recoverable by changing export coverage and CSS. Keep working layout behavior unless the brief calls for a change. Record both the source and the designer’s contribution. Use a plain source project or small companion file before inventing a new interchange format.

**Compose.** Build letters from related shapes, such as a stem, a bowl and a stepped corner. A parameter can change a whole set of digits or a single family of curves. Let a designer break the rule locally. If a shared edit reaches a protected form through a component, make that impact visible before applying it. Combining original and licensed material keeps the relevant usage terms in force.

**Draw.** Let an agent draw with data it can inspect and edit. For pixel work, store a grid, baseline, advance and occupied cells per glyph. Start with a few distinctive shapes, render words, inspect counters, spacing and diagonal joins, then expand the set. Compare [pixel-font-builder](https://github.com/TakWolf/pixel-font-builder) with FontTools on the same grid. For curves, support explicit paths, components and anchors in a conventional editable source such as UFO. Keep the original artwork even when a temporary TTF enters the current binary pipeline.

An external agent may optionally use generated imagery to explore style or propose glyph sketches. If the creator chooses that route, use approved material, record its origin and check usage rights. Isolate each shape, clean up a [trace](https://github.com/visioncortex/vtracer) or redraw it, align metrics and inspect the word at final size. Retain the accepted editable paths. A generated alphabet image is only a sketch. Rebuild without model credentials, another generation or access to a private conversation.

## Plan for the text the creator cannot predict

- Treat fixed copy and open-ended input separately. A player's name can be Cyrillic in an English game. Use the project's actual needs, including explicit exclusions. Avoid an initial language questionnaire or a universal alphabet baked into Glyphry.
- Audit as many common scripts as practical using [repertoire and language tools](references/README.md#when-names-appear-in-a-different-typeface). Separate mapped characters, shaping behavior, actual font selection and visual review. Report limitations instead of promising a language based on a count.
- For each missing sequence, distinguish absent upstream artwork, a dropped mapping, an excluded CSS range, an ineffective layout rule and an unexpected fallback. Return a repair the agent can act on. Consider a coordinated companion when the primary family cannot supply a script. Match weight, baseline, scale and rhythm with realistic text. Leave line breaks and bidirectional behavior to the target's layout system and test them there.
- Preserve useful source coverage by default. Compare size and first-use behavior before splitting delivery. Keep marks and shaping dependencies together. Expose the chosen tradeoff and let the creator override it.

## Existing behavior to study when designing a Rust operation

| Existing boundary | First question to answer |
|---|---|
| [Project inputs](toolkit/beck_cli/project.py) | Can the resolved job emit an ordinary build description and keep design data separate? Preserve existing project validation and source pins. |
| [Builder](toolkit/beck_cli/builder.py) | Can a creator workflow stage inputs in a fresh directory and use the current packaging logic, with the editable kit assembled around its checked artifacts? |
| [Validation](toolkit/beck_cli/validation.py) | Which font checks already exist? Identify gaps such as an unexpected fallback in the target renderer. Report requested checks that could not run. |
| [Comparison](toolkit/beck_cli/compare.py) | Can an explicit scope permit the new zero while rejecting edits to shared controls, spacing, alternate drawings or layout behavior? Explain any unmeasured cases. |
| [Workbench](toolkit/workbench/) and [Pairwise](families/pairwise/) | Reuse proof, semantic options and replay ideas where they fit. Avoid assuming every drawing is an edit to a fixed template or requiring the whole collection at runtime. |

## Make the first two passes instructive

1. **Choose the artwork.** If a suitable font can be licensed, document its origin and what changed. For an original-art request, make original editable drawings. A rename alone cannot establish original authorship. Establish a consistent baseline, spacing policy and recurring shape idea. Inspect letters, digits and punctuation together.
2. **Prove fit.** Render the actual file at the declared sizes. Test long labels, changing digits and ambiguous forms. Establish which font drew them. Check names, version, author and license fields against known facts. Distinguish a technical pass, a target-app observation and a human preference.
3. **Deliver with little ceremony.** Put the usable font, a relevant preview and the shortest integration instructions first. Include editable inputs, a repeatable recipe, provenance, notices, coverage and diagnostic results with the kit. Use WOFF2 and matching CSS for web work or an appropriate desktop or game format for other targets. Include a lint summary with skipped checks and tool errors. Keep private test material out of shared bundles.
4. **Make a real revision.** Save a hand edit to `!` and reopen the project with a fresh agent. Compare the current source against the last generated state. Preserve the artist’s edit, modify only the permitted zero and check the new output against the pre-revision baseline. If both edits touch the same shape, return an explicit conflict and a preview. A per-glyph digest and a refusal to overwrite can suffice initially.
5. **Try to break it.** Missing required glyph, unintended width change, missing notice, a protected glyph edited through a component, or an unavailable checker. Demonstrate that each relevant failure is surfaced accurately. Keep the last good result recoverable.

## Where to stop

Prefer one real project with a second revision to many sample exports. Add a new abstraction only when a second use case reveals what is genuinely shared. If a request can be fulfilled by invoking an existing tool, measure the benefit of wrapping it. Keep an escape route to conventional sources. Evaluate design quality with people who care about the result.
