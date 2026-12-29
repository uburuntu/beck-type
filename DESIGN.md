# Designing the Beck Type specimen

A reader should see what changed, compare it to the original and take home the exact file. When deciding whether something belongs on the page, ask which of those actions it helps.

## Review the defaults

| Repeated pattern in generated UIs | Decision for Beck Pairwise |
|---|---|
| An oversized marketing pitch before the tool | Lead with the family name, one sentence and the working specimen. Use the font itself for the headline and proofs. |
| Generic settings switches | Offer the actual two forms, drawn by the selected base family. Label both choices for screen readers. Keep the choices in the same positions across base changes. |
| Card grids, badges and arbitrary sequence numbers | Use a continuous type proof with one adjacent set of controls. Keep the cap line, x-height and baseline tied to actual font metrics. |
| Decorative gradients, interchangeable icons and repeated accent colors | Reserve vermilion for the mark, adjustable characters and focus. Keep all specimens on the same near-white ground. |
| Changing colors, layout and animation during a comparison | Keep the same ink, font size, controls and test words. Change the font. Compare screenshots of an affected word and a control word. |
| Faint small text and an invisible off state | Use high-contrast text and a filled selection against outlined alternatives. Verify focus, native keyboard operation, touch targets and control boundaries. |
| Demo-only controls or disposable sample text | Open a real file, reload a profile, restore the reader’s input and compare the downloaded bytes with the active profile. |
| Default “AI” adjectives or unsupported performance claims | Describe a specific letter change. Make it possible to judge that change firsthand. |

These are choices for a reading tool. A gallery of independent families may need a different structure. Inter is useful here because its alternate forms make real comparisons possible.

## Check every release

- Run the browser check against the self-contained proof and the served site. Confirm one main landmark, readable widths across the tablet breakpoint, and no clipping at 320px. Review the cap, x-height and baseline guides visually.
- At normal reading size, compare “modern” and “modem”. The first must show a change before n. The second must stay still. Check that selecting a profile changes the default glyphs in the downloaded font.
- Navigate with Tab, arrow keys and Space. Try an invalid profile, a pasted passage, and both base designs. Confirm that sample text stays local. Fonts requested by the hosted version identify the selected profile to the web host.
- Review real browsers before claiming platform support. Chromium checks cover only part of the rendering matrix.

## References

[OpenAI’s frontend design guidance](https://developers.openai.com/blog/designing-delightful-frontends-with-gpt-5-4/) discusses repeated card layouts and artificial decoration. [Impeccable](https://github.com/pbakaus/impeccable) illustrates recurring visual defaults. [WCAG 2.2 non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) defines contrast requirements for essential controls and states. [WAI radio groups](https://www.w3.org/WAI/ARIA/apg/patterns/radio/) and [toggle buttons](https://www.w3.org/WAI/ARIA/apg/patterns/button/) inform the input behavior.
