# Working on Glyphry

Someone should be able to describe a font to their own agent, use the result in a real project, then change one detail without losing their work. That second edit matters as much as the first export.

## Judgment and ownership

Start from the latest `main`. [PLAN.md](PLAN.md) sets the direction for open-ended goals. Pursue the most valuable uncertainty in the [current sequence](PLAN.md#current-sequence). Choose the design, scope and tools. Change the plan when the evidence warrants it. Keep the next meaningful question visible for whoever continues.

[INTENTS.md](INTENTS.md) explores creator requests. [ARCHITECTURE.md](ARCHITECTURE.md) explains the few shared boundaries. The Rust SDK owns new font behavior. The CLI and other languages expose it. Model calls and creative judgment belong with the external agent. Keep the accepted work editable and reproducible without that agent.

Prefer a proven implementation when it serves the task. The [field guide](references/README.md) and [selective clone command](references/SOURCES.md#clone-only-what-you-need) are starting points. Take whole components when their terms allow it, retain [provenance and notices](references/REUSE.md) and own the result. Keep optional research checkouts out of the build.

## What counts as progress

Work toward a complete creator outcome. Follow a design through the exported font, unfamiliar text and a later edit by someone else. If several projects need the same workaround, consider making it a reusable operation. A new demonstration earns its place when it answers a new question.

Match the evidence to the claim. A regression test can prove that a width survived an edit. A browser can show which font drew a name. A person can decide whether it looks right. For risky changes, demonstrate what should change, what must survive and how a failure is detected. Use synthetic text in shared evidence.

Keep working instructions and tests close to the behavior they cover. Update the [roadmap](PLAN.md#how-this-plan-stays-useful) in the same change when the outcome, evidence or priority moves. Keep routine implementation history in Git. Publishing, spending money, changing the software license and modifying other projects need explicit authorization.

By default, push coherent, tested commits directly to `main` and check CI. If `main` advances, integrate the new work and rerun affected checks. Never force-push `main`. Use a pull request when requested or required by branch protection.

## Local checks

- `python3 tools/check.py` runs the [Glyphry checks](.github/workflows/glyphry.yml). For a tighter loop, `cargo test --locked --workspace` and `python3 tests/test_plan.py` work independently.
- [Beck Type](toolkit/README.md#maintaining-beck-type) is the showcase collection. Its existing tools, [skill](SKILL.md) and reproducibility checks have their own contracts. Preserve them while developing Glyphry.
