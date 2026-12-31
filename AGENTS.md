# Working on Beck Type

Help people turn a brief into a font they can use, trust and refine in their own project.

## Start with the creator

Read [PLAN.md](PLAN.md) for current priorities. When developing the creator workflow, follow the [standalone brief](INTENTS.md). Start with the words the creator will see and the size and app where they will see them. Make a useful choice, show it in context, and keep the next edit possible. Treat proposals as design input. Only advertise working operations in [SKILL.md](SKILL.md).

Keep model calls in the creator’s external agent. It can adapt licensed artwork, draw from scratch or use an optional image reference. Give it a deterministic CLI with inspectable inputs, editable artwork, stable diagnostics and checks on actual artifacts. Keep fonts usable without Beck at runtime. Require a positive example, a nearby unchanged control and a deliberate failure. A passing alphabet or lint check cannot establish design quality.

## Look for an existing solution first

Read [references/README.md](references/README.md) for task notes. Use the [selective clone command](references/SOURCES.md#clone-only-what-you-need) to fetch pinned books or implementations into a sibling directory. For example, use `TakWolf/pixel-font-builder fonttools/fonttools` as its arguments to compare grid export options. Do not commit reference trees or depend on them at build time.

When a useful upstream implementation can legally be incorporated and shipped, take the code you need, including a whole module, and develop it independently. Preserve attribution and an import record. Beck owns subsequent changes. Upstream synchronization is optional. Read [reuse and provenance](references/REUSE.md) before importing anything. Keep the licenses for software, font sources and written material separate.

## Check who can type what

Let the project and creator determine coverage. Consider dynamic text such as names even on a single-language surface. Preserve usable source coverage where practical, report other supported scripts and test [unexpected fallback](references/MERIDIAN.md) in the target application. A deliberate companion is a design choice. A silent substitution is a defect for a required script.

## When the task is maintainer migration

For a downstream repository, start with the [maintainer CLI](toolkit/beck_cli/) and [migration controls](qa/projects/). Name the downstream step someone could retire. Run the wheel smoke test and use the build extra for source operations. Compare an unmodified external source or a small faithful fixture at the same revision. Record what Beck still delegates. Keep collection commands, the standalone CLI and the browser workbench distinct. Preserve the maintainer’s fallback. Creator tasks can use these capabilities without replacing anyone’s pipeline.

## Make a font for someone

Start with [SKILL.md](SKILL.md) for a font or workbench task. It is also the source for the public `/skill.md` and the repository skill. Use `./beck agent` to compile a local runner. Use fresh output directories, check the actual font files and compare a replayed kit. Keep private drafts out of examples and deliverables.

When the runner, templates, source or sample drawings change, review the `./beck agent` digest and update the `BECK_SHA256` line in SKILL.md. A full site build checks the pin. Retain old hashed runners when deploying so cached copies of the skill still work.

## Keep the project legible

- Choose the next unblocked acceptance check that serves the request. Publishing or spending money requires specific authorization.
- Keep one owner for each fact. [README.md](README.md) is the quickest working path, [the toolkit guide](toolkit/README.md) owns integration contracts, family guides own behavior and limits, [DESIGN.md](DESIGN.md) owns visual review and [SCOPE.md](SCOPE.md) preserves the original rationale.
- When work changes a command, contract, route or release state, update its owner and the affected links, examples and tests in the same change. Run the documented path from a clean checkout when setup changes. Promote recurring discoveries into a test or a short instruction here. Retire obsolete instructions when their reason disappears.
- Update [the plan](PLAN.md) when a milestone changes. Link the evidence, distinguish partial delivery from completion, and leave a concrete next check. Correct stale guidance at its source. Keep history in Git instead of appending a running diary.

## Run the smallest relevant loop

1. Set up with `uv sync --locked`. Run `uv run --locked python becktype.py list` to discover family IDs, commands and examples. Use `schema`, `inspect` and `plan` with the relevant `--family` before changing a profile.
2. For a feature or adapter change, add a positive case and a nearby unchanged control. Run `build` and `check` for that family, then `uv run --locked python -m unittest discover -s tests -v`. Verify both the installable font and the decoded web font where available.
3. For a specimen, generate `proof` and `site`. Run the relevant browser checks in [README.md](README.md) and inspect desktop and mobile proofs. Test keyboard interaction, narrow widths, errors, a real download and its default behavior. For shared work run the whole collection, including the Node tests.
4. On failure, report the command, stable error code when available, expected and actual behavior and a minimal synthetic example. Keep private reader text out of profiles, fixtures, logs and shareable reports.

## Review a release

For release changes, run `uv run --locked python qa/reproduce.py` and the [offline proof checks](qa/README.md#rebuild-the-release-collection). Include new compiler inputs explicitly. Require equality of the full archive before calling a release reproducible. For a docs-only trial give a fresh participant the ZIP, checksum and trusted digest, with no commands or prior session. Record failures and distinguish an agent trial from a designer study. Publishing an archive or assigning a software license requires a separate decision.

## Engineering boundaries

Keep family logic in `families/`, reusable code in `toolkit/`, licensed upstream files beside their licenses in `vendor/`, and generated artifacts in `dist/`. Review executable family packages before running them. Pin source digests. Version choices by their meaning and resolve tags per source. For source changes, compare both a successful and a blocked migration with `./beck migrate`. Run `uv run --locked python qa/probes/transfers.py` after generating the site when changing transfer semantics. Keep unsupported operations explicit. Preserve default text, upstream features and cell positions where promised. Distinguish measured results, visual judgment and proposed budgets.

Inspect Pairwise’s cap line, x-height and baseline, confirm one change per blind pair and verify the chosen glyphs in the export. Check Wayline joins and Signal charts at reading sizes and fractional zoom. Preserve the Pages checkout’s `CNAME`, `.nojekyll` and cached assets on releases. Keep unrelated changes out of commits.
