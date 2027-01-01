# Three faces from one skeleton

A first-time Glyphry user, an external coding agent, made three display faces for a web game. Each had 81 characters covering Latin and Cyrillic capitals, digits and punctuation. The artist’s Python generator varied strokes, corners and facial features on a shared skeleton. Glyphry took over at the SVG sheet.

This is the agent’s field report from 1 January 2027, summarized for [milestone 1](../PLAN.md#current-sequence). It used `5121ef34` on Apple Silicon and inspected rendering in Chromium. The figures below are reported observations from one job. There was no independent timing run, desktop installation test or follow-up on continued use.

## What worked

One shared mouth edit changed 70 characters. The agent reported unchanged metrics, the same 10,150-unit advance on the comparison string and a byte-identical TTF after packing and unpacking. Strokes, local references and white cutouts made layering practical. One reported sheet took about a second for 65 drawings and a 4,580-pair scan took about 0.1 s. Those measurements precede the baseline correction.

The owner liked two designs. Repeated accessories made the third harder to read. The lower bars of Щ and Ц sat high beside Ш. That looked intentional on a design standing on legs. The artist corrected it on the other two. All checks had passed. **Show the neighboring letters and the word at use size. Let the artist decide which differences belong.**

## What cost time

One face needed seven failed rounds as drawings were diagnosed one at a time. In addition to the artwork generator the agent wrote four helpers for rebuilding, spacing, screenshots and the specimen. Installation took 5 min 19 s on a busy machine. Measure setup separately from iteration.

The agent saw large holes in ТА and LT despite a clean clearance report. A local helper aimed for a 44-unit minimum gap and produced about 2,000 pairs per font. Keep that heuristic as a comparison for [optical spacing](TYPE-DESIGN.md#optical-spacing). Evaluate the result in words and count the exceptions left for a second editor.

## A web delivery gap

The artist could reopen a private TTF but could not deliver a web kit for original work with their own terms. [Draft creation](../crates/glyphry/src/lib.rs#L355-L357) records unverified rights. The [web recipe](../crates/glyphry/src/web.rs#L190-L204) requires an OFL 1.1 notice.

Test a new, owner-authorized fixture separately from the [existing OFL route](../WEB.md). A draft should stay private until its owner supplies attribution, terms and an explicit approval for the intended use. Reopen an approved kit and compare the TTF, WOFF2, CSS and notices. Reject missing terms, stale approval after a source change and attempts to override a licensed input’s notices. Keep the last good kit intact.

The [local fixture](../outlines/owner/replay.py) now exercises [owner review](../WEB.md#owner-approved-original-outlines) on static and variable designs. It simulates an owner for a generated test fixture. The original artist’s work remains private.

## Regression cases for the next pass

The following synthetic tests isolate reported problems. They are proposed checks for the toolkit. The original sheets and project content stay private.

### Horizontal bounds

Save as `edges.svg` in a fresh directory.

```svg
<svg xmlns="http://www.w3.org/2000/svg">
  <g data-chars="P" data-width="240">
    <rect x="60" y="40" width="320" height="620"/>
  </g>
  <g data-chars="Q" data-width="240" transform="translate(500 0)">
    <rect x="-20" y="40" width="160" height="620"/>
  </g>
</svg>
```

```sh
glyphry init sample "Edge Study" --outline --empty
glyphry board sample edges.svg
glyphry propose sample --sheet edges.svg
```

Expect P to cross the right edge by 140 units and Q the left by 20. Both the JSON report and the visual board should identify the correct sides. The panel translation has no effect on glyph bounds. The inspected [board](../crates/glyphry/src/outline/prepare/board.rs#L48-L65) only flags vertical overflow. [Final validation](../crates/glyphry/src/outline/geometry.rs#L240-L249) checks all four sides. Test a trimmed overhang too. Raw ink can legitimately extend beyond the page before a cutout removes it.

### Shared edges and cutouts

The artist reported a collapse on a third, disjoint white cutter after two strokes sharing an edge. Compare the joined strokes alone, then with a disjoint cutter using `--cutout white`, then with an intersecting cutter. A disjoint cut should preserve the silhouette. Keep a genuinely collapsed contour as a negative control. [Conversion](../crates/glyphry/src/outline/prepare/unite.rs#L190-L215) considers both accumulated ink and the new layer. Report the failing step and relevant objects. The underlying cause remains unconfirmed.

### Pairs and partial proofs

Include Latin A (U+0041) followed by Cyrillic І (U+0406), a Cyrillic Т (U+0422) followed by Latin A, and a valid same-script control. Explain the [actual shaping runs](../crates/glyphry/src/outline/spacing.rs#L170-L203) and identify both invalid pairs in one report. Preserve the valid control. With one invalid drawing among 65, show the 64 usable drawings, mark the omission and prevent the incomplete candidate from being accepted.
