# Type design trials

Could someone recognize the design in a word the artist never drew? Would they choose it for the job? Can another agent improve it without undoing the artist’s work?

These are proposed comparisons for the [creator milestones](../PLAN.md#current-sequence). Keep the owner’s web-game feedback and the [Tide log pilot](FIELD-TRIAL.md) separate. Use synthetic or approved copy in shared proofs.

## Compare like with like

Pick a real use size and a consequential revision. Good contrasts include [bilingual packaging and an architecture journal](../INTENTS.md#an-original-face-in-two-editions), a children’s book spread, a [Meridian interface](../references/MERIDIAN.md) and a study guide on a small screen. Use a local reproduction when evaluating another project.

- **Test the design.** Choose a strong existing face for the same role. Hold back fresh text until the candidate is frozen. Show both in one color on plain paper or screen at matched apparent size, then in the target layout. Keep line length and copy comparable. Randomize the order and hide names. Record preferences, ties and specific trouble spots. Retire exposed samples into regression tests and choose fresh copy for the next blind round.
- **Test the toolkit.** Give fresh agents the same brief, model, time and attempt budget. Compare conventional tools with Glyphry. Record time to first useful proof, rejected directions, intervention, infrastructure scripts and time to revise. Separate code that creates the artwork from workarounds needed to deliver it.
- **Test continuity.** Give another agent the accepted project and the revision request without the original conversation. Compare the intended differences, protected controls and reopened export. Include a conflicting hand edit. Check that rejecting the proposal leaves the accepted work recoverable.

Keep build results, observed rendering, reviewer judgment and continued use separate. Record tool versions, font revisions, sizes, languages, misses and skipped checks. An unavailable reviewer leaves a question open. Keep developing with the evidence available.

## Optical spacing

For C46, use two original mixed-case designs with different proportions and stroke contrast. Include English and Russian capitals, lowercase, figures and practical punctuation. Reserve at least 100 unfamiliar words per language per face. Each project still chooses its own repertoire.

Start with straight and round letters such as `H O n o` and `Н О п о`. Compare their interior white space with the gaps around them. Set sidebearings before adjusting pairs. Inspect joins, changes of curvature, stroke thickness, overshoots and dark patches in lines of text. Check a dense Ж beside an open Г. Use the [spacing references](../references/README.md#when-the-brief-is-about-style) and [intentional joins](../outlines/toovo/) to challenge automatic advice.

Compare identical outlines with initial spacing, proposed spacing and a manually tuned control. A useful pilot signal is two of three independent designers preferring the proposal over the initial spacing on each face. Report how it fares against the manual control too. If it loses, isolate a repeatable cause before adding more rules. Reopen the preferred version, revise a shared detail and verify the protected exception and digit widths.

## Unfamiliar names

For C45, carry one accepted design into new language contexts. Include Latin, Cyrillic and Greek samples, plus Vietnamese diacritics. Across at least 1,000 held-out names and strings, compare two target rendering environments. Check the actual selected fonts, glyph placement and line clipping. Require no unexplained fallback or missing required text. Include negative controls outside the declared coverage.

- In [Port Picnic](../arcade/port/), compare `Зоя`, `Эоя` and `3оя`. Use [revised Pip Orchard](../arcade/pip/revised.ttf) as a control. At revision `5121ef34`, Port rendered all three identically at 16, 32 and 64 px with Russian shaping in HarfBuzz and rasterization in FreeType. Pip distinguished them. Check the licensed base before attributing a difference to an edit. Legitimate shared shapes also exist, such as Latin A and Cyrillic А. Flag ambiguity for the intended use and leave the choice to the designer.
- Retest [VIỆT and MỘC](../arcade/fair/) in composed and decomposed forms. Also require a sequence that forces real mark attachment, using a test font without the precomposed shortcut. Inspect `mark` and `mkmk` positioning with features on and off. Preserve the raw spelling.
- Extend spacing from each relevant side independently. Use [Karpaty](../arcade/karpaty/verify_font.py) to check that 158 existing mappings and 304 pairs survive. Have native readers review actual words and nearby lines for each language claimed. Record any outstanding language reviews.

## One family

For C47, design two compatible outline masters. Export Regular, Medium, Semibold and Bold plus a continuous weight axis. Check correspondence of contours and components, spacing, anchors and the behavior of selected OpenType features such as `tnum` for tabular figures and `locl` for localized forms where relevant. Compare static and variable output at matching locations. Inspect 25%, 50% and 75% between the masters for uneven weight, closed counters and broken joins.

Reopen conventional editable sources in another tool, change a detail and rebuild. Review the result in a browser, a desktop app and a printed or PDF publication. A professional recommendation needs independent type design review. Record adoption only when someone chooses to keep the family through a later revision.
