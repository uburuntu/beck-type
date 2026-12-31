# Draw the first letters

This outline project starts with a space. Choose the width of each letter on its first page. Use 1,000 units per em, capital tops at y=0 and a baseline at y=700. Keep the page from y=−50 to 750.

Try this page for a chunky L. Save it beside the project as `ell.svg`.

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="530" height="800" viewBox="0 -50 530 800">
  <path d="M40 0H210V540H490V700H40Z"/>
</svg>
```

From inside the project run

```sh
glyphry propose . --add L ../ell.svg > first.patch
glyphry preview . first.patch "LL" letters.svg
glyphry preview . first.patch --fonts ../trial
```

Open the proof and try the candidate font. To keep it run `glyphry apply . first.patch`. This installs the drawing, updates both manifests and builds the TTF. A build needs at least one accepted drawing.

- Repeat `--add GROUP FILE` in the same proposal to add multiple pages. A group like `OО` shares one page across scripts. To fit neighbors, use `glyphry spacing . first.patch review.html`.
- For a score, use `--tabular 0123456789` when adding all ten digits. Give them equal page widths. The spacing editor lets you inspect locked pairs.
- Use a single solid path with closed contours. To try an editor export on this canvas before adding it, see `glyphry prepare --help`.
- For a second pass, copy the accepted page with `glyphry redraw . L work.svg`, edit it and use `glyphry propose . L work.svg > second.patch`. Keep its page width. Leave the accepted page in place until you apply.
- Keep the notice with the font. Confirm distribution rights before sharing any draft.
