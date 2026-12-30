# The font workbench

Open `workbench.html` in a current browser. The page includes its font, editor and web font encoder. Once you have the file, you can work offline. To build a copy from a checkout, install [uv](https://docs.astral.sh/uv/) and run `uv sync --locked` followed by `./beck workbench`. The result is `dist/workbench.html`. Use `--out DIR` to change the folder. A full `./beck site` includes the editor at `workbench/`.

## Edit from the command line

Use the same drawings, compiler and ZIP writer without a browser. The [agent skill](../../SKILL.md) includes a standalone download with its digest. In this checkout run the following with uv and Node.js 18+.

```sh
./beck agent
node dist/beck.cjs list
node dist/beck.cjs inspect g --from survey-pike
node dist/beck.cjs build --from survey-pike --name "Pike South" --variant a=1 --point g:0=495,17 --out dist/south
node dist/beck.cjs build --from dist/south/PikeSouth.beck --out dist/replay
cmp dist/south/PikeSouth.zip dist/replay/PikeSouth.zip
```

Use `original`, `survey-pike`, `saltmarsh-ledger` or a saved project as the starting point. Variants and points use zero-based indices. Setting a variant restores the drawing’s original points. Inspect that variant before changing its coordinates. Read JSON from standard output. Errors include a stable code, return exit status 1 and leave existing files intact. Choose a fresh directory per build. The [tests](../../tests/test_workbench_agent.py) verify the project, downloaded formats, replay and errors.

## Try a design

1. Choose **Try fonts** to start with Survey Pike or Saltmarsh Ledger. Click the font name and choose a unique family name. **Beck Grove** starts with a single-storey g. **New project** at the foot of the page starts with all original drawings.
2. In **Live proof**, type a line such as `Log 01 · gate A · 0.7 m`. Switch to **Both**. Set a size you use every day, then try a larger one to see the curves. Text you type stays in the tab when you switch glyphs. **Use sample** replaces it.
3. Open **Alternates** and choose a zero. Compare the drawings in the **Drawing** panel. A triangle marks alternate drawings and a dot marks an edit. On small screens open **All glyphs** to reach the full list.
4. Pick a second letter. Drag a square to move an anchor or a circle to change the curve. Try moving just the end of a stroke. Use **Original** in the canvas toolbar to see the old outline underneath. Switching drawings replaces point edits for that character. Undo restores them.
5. Use **Save** for an editable `.beck` project. **Export font → Font kit** adds the desktop TTF, web WOFF2, an offline `proof.html`, instructions and the matching OFL license. Share the ZIP with the license intact. To hand off editing, give the recipient the same workbench page as well.

## Share a font

On the [hosted workbench](https://type.rmbk.me/workbench/), choose **Export font → Share font**. The [15-minute challenge](https://type.rmbk.me/challenge/) also has a **Share font** button above the drawing. The recipient gets a comparison, a ZIP download and the option to revise the design. Every revision needs a different name to coexist in the same app.

The link is a snapshot. Anyone with it can read the name, copy the drawings and download the font. The encoded project follows `#design=` and stays out of the HTTP request. It can remain in messages, browser history or clipboard history. Use an appropriate private channel for sensitive work. The editor clears the fragment on entry. Keep the original link or save the kit before closing. A checksum catches damaged links. It cannot establish who made a design. The [codec](links.js) checks the source digest, geometry and canonical encoding. For a project over the 1,800-character token limit, or if a messaging client cuts off the link, share the whole ZIP. Text entered in the proof never travels in either format.

The Tide log kit adds an editable `East-Pier.svg`, the two-line comparison at 16 px and instructions for a colleague. To reproduce that ZIP, use the same runner version and pass `--brief tide` during both builds. The project file stores only the design. The [ordinary kit](../../tests/test_design_kit.py) remains the default.

```sh
./beck agent
node dist/beck.cjs build --brief tide --from original --variant 0=1 --name "Pier Night" --out dist/night
node dist/beck.cjs build --brief tide --from dist/night/PierNight.beck --out dist/replay-night
cmp dist/night/PierNight.zip dist/replay-night/PierNight.zip
```

## Use the result

Extract the ZIP. Open the TTF in your operating system’s font viewer and choose Install. Restart the target application if the family is missing. Select the new family, enter a changed word and an unchanged control, save the document and reopen it. Compare with `proof.html` at the same size. To keep two revisions installed, give the second a distinct name before exporting. Some apps cache the first font by name.

For a website, keep the WOFF2 and OFL together. An export named Garden Mono can be used like this.

```css
@font-face {
  font-family: "Garden Mono";
  src: url("./GardenMono-Regular.woff2") format("woff2");
  font-display: swap;
}
.field-notes { font-family: "Garden Mono", monospace; }
```

## Keyboard and recovery

- Use arrow keys in the glyph list. With the canvas focused, brackets select a point, arrows move it one unit and Shift moves it ten. Type exact coordinates in the Point fields. V selects edit, H pans, P toggles points, O overlays the original and F fits the canvas.
- Use Ctrl or Command with Z to undo, add Shift to redo. Reset glyph restores one character. Save before switching projects or closing the page. Local history holds up to 80 changes and ends when the project changes.
- To resume, use **Open** and select the `.beck` file. It contains the family name, source digest, drawing choices and point coordinates. Proof text and history stay out of the project and ZIP. The proof uses generated examples. The editor has no accounts, network requests or autosave.
- If web encoding is blocked, download **Desktop** and the OFL license, then save the project. Try exporting again in a browser with WebAssembly enabled.

## What can change

This version edits IBM Plex Mono Regular. You can reshape the 94 printable non-space ASCII characters and ß. The characters a, g, 0 and ß have alternate drawings. The remaining source coverage stays available. Every cell advances 600 units in a 1000-unit em. Coordinates are whole units from 0 to 600 horizontally and −250 to 900 vertically. Sliders transform the existing control points. You cannot add contours, draw a missing character or import a different font.

Moving points redirects that character to a separate, unhinted outline. Accented composites keep their source components. Substitutions and positioning rules targeting the original glyph may no longer apply to the edited character. Check combining marks, small sizes and crowded strokes yourself. The editor rejects collapsed contours but cannot judge legibility, intersections or clipping.

The [compiler](../outlines.py) prepares a trusted template and fixed write locations. The [browser](../outlines.js) validates a version 1 project against the pinned source, updates coordinates, metrics, names and checksums, then previews the same TTF it offers for download. The [encoder](../webfont.py) runs locally for web and kit exports. Keep the workbench file with the project for future editing. A `.beck` project needs compatible drawings and a matching source digest. For a registered family, CLI profiles and a bundled compiler snapshot, follow the [release guide](../README.md#release-inputs-and-integrity).

[Browser checks](../../tests/workbench_browser.py) exercise editing, export and reopening the project in offline Chromium. [Outline tests](../../tests/test_outlines.py) inspect the compiler output independently.
