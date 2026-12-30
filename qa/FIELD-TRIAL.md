# Does the font leave the workbench?

Use this for the [adoption milestones](../PLAN.md#current-sequence). The [source challenge](ADOPTION.md#brief) and [compiler handoff](HANDOFF.md) measure different tasks. Keep their results separate.

## Public Tide log

[Start the 15-minute challenge](https://type.rmbk.me/challenge/) from the collection. The crew needs a zero that stands apart from O in `O0-17   1.08 m` at 16 px, while `EAST 24` stays unchanged. The editor starts on the original zero with both rows visible. The local timer starts when the first font is ready. Copying the link or exporting a compliant kit stops the clock. At zero the editor stays usable. That clock reports preparation time. Only the designer knows whether they actually sent the files. For an observed trial, time from opening the brief through actual handoff and record assistance.

Use **Share font** to send a link, or attach the complete ZIP. Check both paths with the [two-session browser test](../tests/challenge_browser.py). A first synthetic handoff exposed that the original attachment opened on “Hangar 01” and lost the two-line example. The challenge proof now opens on the fixed log at 16 px. The ZIP includes an editable document and a return link in its README. [Repeat the Linux check](ADOPTION.md#try-the-handoff) to verify the installed TTF.

The optional calendar file schedules one reminder seven local calendar days after download. Open and accept it in a calendar app. A pair can also bookmark the [return form](https://type.rmbk.me/challenge/#follow-up). There is no mailing list, account link, project identifier or automatic report. Count a second voluntary task by either person once. Missing information is unknown. A blocked install needs a separate count. If possible, agree which person will reply.

The form previews only the brief version, answer and optional reason and handoff choices. **Copy reply** leaves delivery to the participant. **Review on GitHub** sends those choices to GitHub as a draft. Submitting an issue requires an account and publishes its username and body. Never request private examples in an issue. For a private study use a consented reply channel and keep individual notes out of the repo.

[Review submitted reports](https://github.com/uburuntu/beck-type/issues?q=is%3Aissue%20in%3Atitle%20%22Tide%20log%20v1%22) including closed issues. Separate voluntary reuse, no second task, blocked use and unknowns. Report these as self-selected replies. There is no denominator or reliable way to match public replies to unique pairs. Keep them separate from an observed cohort and exclude agent tests. Investigate the first repeated blocker before expanding the editor.

## Before the session

Invite a first-time designer who already makes labels, reports or records and a recipient who works with those documents. Obtain consent for brief, anonymous notes. Participation, installation and a later reply are optional. Use a computer where the recipient may install a font. A blocked install is useful evidence. Never ask someone to change a security setting.

For an open-ended session use the cards below. For the guided Tide log use the public brief as written and record which version you used. Keep results separate. Use the exact page being evaluated. Record its revision, whether it arrived as a local file or a link, and any setup required. Start with one pair. Fix clear blockers and repeat with new people. For a five-person check, hold the build and starting materials constant. Give each person only their task, the agreed time and the materials below. Keep the example, expected answer and scoring out of sight.

## Designer card

Give the designer the page and this brief. Start the 15 minutes before opening it.

> Make a font for a field record that someone else will read. Pick a confusing combination in a station code or a decimal reading. Use fictional data. Give the font a name and change at least one drawing to suit the job. Show how your decision affects the example and check something that should stay the same. Leave a package a colleague can use, compare and revise without your help.

They may use the product’s own help. Stop at handoff or 15 minutes. If help is requested, note where and mark the attempt assisted before helping. Keep unfinished sessions in the count. Record time to first visible change and handoff separately. Check that the project, fonts, proof and license open and the intended change survives export.

## Recipient card

Give the recipient the designer’s files and the same workbench, with no demonstration. Time this stage separately. The recipient may use their usual application and a blank document. Offer the [sample card](../examples/field-notes/survey-pike/field-card.svg) only if they need a document. It names Survey Pike, so a different design must be selected in the app.

> Try the font in a document you can save. Use a changed example and an unchanged one. Close and reopen the document. Tell us how you know which font it uses. Now adjust a drawing for a second version and leave both versions available.

Verify the selected family and a visible distinction from the source after reopening. A menu name alone can hide fallback. Check for silent replacement, clipping, broken accents or missing files. Confirm the revision can be opened separately. Stop on data loss, wrong output or unexpected disclosure. Use a synthetic reproduction for any regression test.

## One week later

With permission, ask once after seven days. Do not ask someone to perform a second task for the trial.

> Did you choose to use this font again for another piece of work? What made you keep it, change it or switch back?

Count an actual second task outside the exercise. Record a declined follow-up or missing reply as unknown. Report the denominator of all starts and the number of unknowns. Keep a declined choice distinct from a failed install.

## Minimal record

Keep only consented notes locally. No names, contact details, private text, recordings, device identifiers, tracking scripts or uploaded projects. Only publish aggregated findings or examples cleared for sharing. This is a blank form, with no human results recorded.

```text
Build / delivery path / OS / browser / target app and version
First change (min) / handoff (min) / unassisted, assisted or incomplete
Changed example matched / control unchanged / files usable
Installed / reopened correctly / revision preserved both versions
First blocker and its effect / smallest proposed fix
Day 7 second task (yes, no, unknown) / reason category
```

## Checks for the existing families

Choose one task that someone already does. Test at the reader’s usual size. Alternate which version comes first across participants. Use comparable fresh examples to avoid memorization. Count errors and record preference separately. A few sessions can expose a problem. They cannot establish a general reading or accessibility benefit.

- **Pairwise** — Compare the reader’s current font with their fitted download in the same app. Ask them to transcribe similar identifiers or catch a changed word. Count wrong characters, ties and reversions. Let them keep either font. Follow up on actual use.
- **Wayline** — Give one reader a short runbook with a branch and ask which step follows a failure. Compare the rendered and plain text. Copy the diagram through the destination editor and back, including a wrapped line. Check that every label and arrow survives.
- **Signal** — Give one reader a labeled progress count or ten-sample trend. Ask for the count or direction, then repeat with features off. Verify the number and units remain understandable, pasted bytes are intact and ordinary IDs outside the styled span stay plain.
- **Toolkit** — Give a maintainer the [quick start](../README.md#make-a-font) and a real design request. Record where they need author help. Have a second person modify the source and reproduce the delivery. Track permission to distribute the code and the fonts separately.
