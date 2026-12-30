# Designing the Beck Type specimen

A reader should see what changed, compare it to the original and take home the exact file. When deciding whether something belongs on the page, ask which of those actions it helps.

## The collection

The [cover](families/cover/index.html) is a set of three interactive prints. Repeat one shape in SVG and vary its position or phase. The two pupils follow the pointer, the arrow travels through a stack of impressions and the signal changes with the pointer’s height. Keep each image readable at rest. Respect reduced motion and never turn the page automatically. Test a swipe, both arrow keys, the previous and next buttons and the link on each print. The title, color, art and link must agree.

Use cobalt for Pairwise, orange for Wayline and its narrow cut, and yellow-green for Signal. Print the collection mark in the foreground color. Reserve saturated fields for introductions and individual demonstrations. Put matched comparisons on warm paper. The [shared styles](families/cover/stock.css) travel inside the offline proofs too.

In the tester, use the active family files staged during this build. Each row needs to identify its typeface after a visitor replaces the name with private text. Keep shaping runs intact and preview text out of URLs, requests and storage. Check the cover and the old fitting bookmarks with [the browser test](tests/cover_browser.py).

The [field notes](https://type.rmbk.me/#journal) each make one claim the reader can test on the page. Show the real text, let one switch change the drawing and link to the relevant tool or proof. A new note should include a browser check that changing the drawing leaves the characters intact.

## Field specimens

Give Survey Pike and Saltmarsh Ledger a direct route from the cover and a row in the same five-font tester. On the individual specimens, the stacked impressions trace the actual published glyphs. Survey Pike uses a field ruler and six selectable drawings. Saltmarsh Ledger isolates the heavier slash on a ledger grid. Keep comparison lines the same size and width. Check the controls, narrow screens and real downloads in [the field browser test](tests/field_browser.py).

## The tide log

The [challenge](https://type.rmbk.me/challenge/) prints the original O and zero above the waterline. Only the reflections are displaced. The log below is live text at 16 px. In the workbench, compare both lines at the same size, then check the unchanged control again in the recipient’s proof. Keep the countdown optional to finish and the feedback form separate from downloading. [Test](tests/challenge_browser.py) the copy fallback, narrow screens, a missing link fragment and a complete ZIP with a fresh browser session. Never post test feedback.

## The font workbench

Give the drawing the largest uninterrupted area. Use the original outline as a registration aid, distinguish square anchors from round controls, and reserve the dark proof strip for actual typeset text. Keep the proof text and size fixed when comparing. Small screens need room to reach Save and Export while the full glyph list is closed. [Check](tests/workbench_browser.py) the longest family name at each layout boundary, a point drag and a keyboard edit. Compare the saved font with the drawing at reading size.

## Signal and the comparison reports

Draw the large graph with the actual ten-digit string and the font’s sparkline set. Keep the digit controls aligned with the plotted samples. Dragging, the keyboard and plain-text editing must agree. Leave malformed input literal and identify the last valid chart. Keep the source, rendered text and copyable activation settings consistent. Test the full range of heights, every fill pattern, neighboring characters and the eight combinations of feature states.

Give comparison reports the same specimen treatment. Keep font size and origin fixed in both views. Distinguish shape changes from movement. Show the sample at reading sizes and the actual outlines of a changed line. Match the visual claims to the JSON and call out missing glyphs or unsupported tags. Never publish a reader’s comparison without authorization.

## The Wayline proof

Type `[Plan]-->[Build]-->[Ship]` in Flowchart. Remove a closing bracket, restore it and copy the text. Check the gap between label and frame at the cap line and descenders. The two rails should meet without steps in both widths and weights. Check [small sizes and fractional zoom](tests/node_raster.py) with `geometricPrecision`. Some editors apply their own hinting and can shift rails by a pixel.

The large arrow is real text drawn with the selected weight. Keep the guides behind the stroke so they cannot create false seams. Place the ASCII source above each cell and let the reader change direction, stroke and length. Compare the same text at the same size in both panes. The source stays editable and the output stays selectable. Keep the pass-through text intact, including tabs and spaces. At narrow widths stack the panes and keep the label with each example.

Check a literal non-match, every supported arrow and a run split between different font faces. Verify the clipboard and both fonts against the archive. Check horizontal scrolling, fractional zoom and low-resolution seams. The download includes activation instructions because the feature is opt-in.

## The Pairwise blind fitting

Each chart moves from a single character to a short line of text. Keep type size, line breaks, ink and alignment matched. The triangles point to the same line on both charts. Let the reader flip between A and B in place without voting. Reveal feature names only when the reader reaches the result or leaves for manual settings.

For fixed fittings assign each pair to sides once per session. In adaptive fittings reverse the sides on a second visit, use a fresh passage every time and let readers back up without reshuffling. Check the [rendered rows](qa/instances/studies.py) on all four metric templates. Keep the download close to the sample even for a long receipt. Balance sides across rounds and preserve them when going back. A previous choice belongs on both charts in later rounds. Keep both votes unavailable until both fonts load. After the final choice show a different passage in the selected font at an adjustable size. This is a preference exercise. No score, diagnosis or claim about reading speed belongs here.

### Compare sources before applying choices

Open **Transfer choices to another font** with a tailed l selected in Inter. Check the l in both loaded fonts and confirm that the switch reverses in Source Sans 3. Try transferring roomier spacing to the four-form profile. Keep the editor untouched, name the unsupported setting and hide the stale drawing. At 320 px verify that all labels, settings and controls fit.

## The Pairwise mixer

The large diagram is live text in the selected file. Show the source below it with contextual alternates off. Use the same size, position and ink when toggling the original. For a private edit, keep the entire text in one shaping run and never inject markup. Check a long line, malformed tokens, all choices off, switching modes and importing profiles from either editor.

For the second blind comparison, hide both names and randomize their positions. Give both sides identical passages and line breaks. Only identify the sides after the reader votes. Keep the chosen profile intact during comparison, including the download and any private text.

## Review the defaults

| Repeated pattern in generated UIs | Decision for Beck Pairwise |
|---|---|
| An oversized marketing pitch before the tool | Open the Pairwise route on a pair of live charts. Keep instructions short and let the reader try the font immediately. |
| Generic settings switches | Offer the actual two forms, drawn by the selected base family. Label both choices for screen readers. In manual settings keep the choices in the same positions across base changes. |
| Card grids, badges and arbitrary sequence numbers | Use a continuous type proof with one adjacent set of controls. Keep the cap line, x-height and baseline tied to actual font metrics. |
| Decorative gradients, interchangeable icons and repeated accent colors | Use the family’s print color for the introduction. Keep the ink and background identical for both options in each comparison. |
| Changing colors, layout and animation during a comparison | Keep the same ink, font size, controls and test words. Change the font. Compare screenshots of an affected word and a control word. |
| Faint small text and an invisible off state | Use high-contrast text and a filled selection against outlined alternatives. Verify focus, native keyboard operation, touch targets and control boundaries. |
| Demo-only controls or disposable sample text | Open a real file, reload a profile, restore the reader’s input and compare the downloaded bytes with the active profile. |
| Default “AI” adjectives or unsupported performance claims | Describe a specific letter change. Make it possible to judge that change firsthand. |

These are choices for a reading tool. A gallery of independent families may need a different structure. Inter is useful here because its alternate forms make real comparisons possible.

## Check every release

- Run the Pairwise browser checks against the self-contained proof and the served site. Confirm one main landmark, readable widths across the tablet breakpoint, and no clipping at 320px. Review the cap, x-height and baseline guides visually.
- At normal reading size, compare “modern” and “modem”. The first must show a change before n. The second must stay still. Check that selecting a profile changes the default glyphs in the downloaded font.
- Navigate with Tab, arrow keys and Space. Try an invalid profile, a pasted passage, and both base designs. Confirm that sample text stays local. Fonts requested by the hosted version identify the selected profile to the web host.
- Review real browsers before claiming platform support. Chromium checks cover only part of the rendering matrix.

## References

[OpenAI’s frontend design guidance](https://developers.openai.com/blog/designing-delightful-frontends-with-gpt-5-4/) discusses repeated card layouts and artificial decoration. [Impeccable](https://github.com/pbakaus/impeccable) illustrates recurring visual defaults. [WCAG 2.2 non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) defines contrast requirements for essential controls and states. [WAI radio groups](https://www.w3.org/WAI/ARIA/apg/patterns/radio/) and [toggle buttons](https://www.w3.org/WAI/ARIA/apg/patterns/button/) inform the input behavior.

## Wayline widths

Wayline Standard and Narrow share the template, examples interface and 63 exact tokens. Each route previews and downloads its own named family. Preserve the visible width switch on small screens. Review the 600-unit and 500-unit cells at the same text size. The arrowhead, shaft and optical center have separate fits. Check that the five-cell diagram lines up with the text grid in each weight. The Narrow specimen must explain the effect of discretionary ligatures and give copyable settings that disable them. Check the archive, previewed bytes and source credit for each width.
