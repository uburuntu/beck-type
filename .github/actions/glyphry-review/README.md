# Review an exported font

Private prototype for a read-only workflow. The [typography job](../../workflows/glyphry.yml) builds the local CLI and runs this after an [editable revision](../../../outlines/editions/#check-a-revision). It requires a trusted Glyphry with `check` on PATH, Python 3.11+ and a checkout containing this action. Use trusted expectations and a known baseline for a shipping decision. Reviewing changes to the plan itself is a maintainer responsibility.

```yaml
- uses: ./.github/actions/glyphry-review
  with:
    before: original.ttf
    after: revised.ttf
    plan: revision.json
    samples: samples.json
```

Use `permissions: contents: read` on the calling workflow. Pass paths to files already on the runner. No GitHub token is used by this step. The job summary shows changed Unicode values, metrics and zero-based sample indices. Only the first 16 entries per category appear. The script pipes samples to the CLI on stdin and never copies raw output into logs, comments or artifacts. Use synthetic labels for shared tests. Paths supplied as action inputs can appear in the runner log. Keep sensitive paths and data local.

For the full comparison, use `glyphry check original.ttf revised.ttf revision.json --samples samples.json` locally. Start with `{"version":1}` for an unchanged font. Use `glyphry check --help` and review the numbers before approving any changes. Success means the exact expected edits and unchanged text placement at default settings. It does not establish visual quality or check unencoded alternates, feature settings or variation coordinates.

For a redraw with no change to the true edges of the ink, add `"preserve_ink_bounds":true` to the plan. This tests the actual curve extrema of each redraw at default settings, including changes inside the original control box. The local report gives both rectangles in font units, ordered left, bottom, right, top. A blank has a null rectangle. The summary lists only the affected code points.

Add `--proof review.html` to the **local** command to inspect the highlighted additions and cuts, switch between drawings and compare the sample at reading size. A failed comparison still writes a proof. This private file includes sample text and outlines. Keep it off shared runners.
