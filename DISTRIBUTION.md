# Getting Glyphry into a real project

A proposed route for [D1–D5](PLAN.md#distribution). The [development install](README.md#develop-glyphry) and [Beck Type collection](README.md#beck-type) remain available today. The private wheel is a local experiment. The public packages, integrations and launch ideas below are candidates.

**One example should travel all the way.** Type a name in a bilingual display face. Try a different zero at 16 px. Download the font and editable project. Ask a different agent to soften a shared corner while preserving that zero and the widths of the figures. Show the changed words and the untouched controls. Use synthetic text and artwork cleared for every delivery format.

## One install test

The [first external trial](qa/OUTLINE-TRIAL.md) reported a 5 min 19 s source install on a busy Mac. Establish a clean baseline. The key measure is time to the first useful proof, including setup. Time the next edit separately.

The [SDK](crates/glyphry/src/lib.rs) can inspect a TTF natively. Native compilation defaults to `python3 -I`. The wheel passes its own interpreter to both the compiler and `doctor`. A prebuilt Rust executable alone leaves a new creator with setup work. Start by testing the following release candidates locally.

| Route | What to ship and verify |
|---|---|
| GitHub Releases | One manifest per tag with platform, checksums, build provenance, runtime requirements, CLI protocol and compatible project and skill versions. Label native-only downloads clearly. Provide a complete install route beside them. |
| Python and PyPI | Try [binary wheels](https://www.maturin.rs/bindings.html) with the Rust executable, the [Python adapter](bindings/) and explicit compiler dependencies. Test [uv tool](https://docs.astral.sh/uv/concepts/tools/) installation and one-shot use. Make the compiler and doctor select the same managed interpreter even when another Python is first on PATH. Keep the [Beck wheel](toolkit/pyproject.toml) separate. |
| Homebrew and npm | Once the runtime is repeatable, try a tap for Mac users and a Node package for web projects. Reuse the tested release artifacts. Check a clean Node project, platform selection, unsupported targets and an absent compiler. Document any prerequisite before advertising a one-command install. |
| Rust | Offer the SDK through crates.io and the CLI through Cargo for source builds. Resolve [workspace publication](Cargo.toml), add a registry version alongside the [CLI’s local SDK path](crates/glyphry-cli/Cargo.toml) and verify the published SDK version before shipping the dependent CLI. |

On fresh macOS arm64 and Linux x86-64 environments without Rust or a checkout, test the advertised prebuilt path from outside the repo. Run `doctor`, inspect capabilities, render, compile a TTF and exercise WOFF2 with an approved input. Disconnect after setup, reopen, revise and rebuild. Test one previous kit and a mismatched tool version. Compare the output, notices and protected edits. Keep the previous compatible release reachable. Add Windows and other targets as they pass the same test.

Keep one release job responsible for the platform artifacts. Test each wrapper from its final package, record its digest in the release manifest and compare the same synthetic project across channels. Make a failed or partial publication recoverable without silently replacing an existing version.

Before publication, confirm the [software license decision](README.md#sources-and-licensing), [third-party notices](references/REUSE.md), sample rights and ownership of names and namespaces. Rehearse release jobs without credentials. Use [PyPI](https://docs.pypi.org/trusted-publishers/) and [npm](https://docs.npmjs.com/trusted-publishers/) trusted publishing where supported. The owner decides when to publish.

### Private wheel trial

On Linux x86-64 with the repository toolchain, Python 3.12 and uv 0.13.9, run the following in a clean checkout. The [build hook](bindings/python/hatch_build.py) uses the locked native host target and checks the version in the executable. Build locally for the intended host. A linux_x86_64 tag makes no portability promise across libc versions. The Apple Silicon build path still needs testing.

```sh
uv build --wheel bindings/python -o target/wheels
python3 bindings/python/test_wheel.py target/wheels/glyphry_local-*.whl
```

For a personal trial, take only that wheel to an empty directory on a compatible system with uv and Python installed. Pick one of the following routes. Both need access to the pinned compiler packages during setup. The second route keeps the installation in the specified directories and leaves existing tools alone.

```sh
uv tool run --python 3.12 --no-build --from ./glyphry_local-*.whl glyphry doctor

export UV_TOOL_DIR="$PWD/tools" UV_TOOL_BIN_DIR="$PWD/bin"
uv tool install --python 3.12 --no-build ./glyphry_local-*.whl
export PATH="$UV_TOOL_BIN_DIR:$PATH"
glyphry doctor
glyphry describe
glyphry sketch --help
```

After installation, use `glyphry` directly. The Python entry point selects the shipped executable and supplies its own interpreter to the SDK via `GLYPHRY_PYTHON`. A native caller can set this to an absolute path. An invalid override fails closed.

The [probe](bindings/python/test_wheel.py) runs from a new directory with an empty uv cache. After setup only the installed tool and a failing python3 are on PATH. It checks both the adapter and CLI, preserves a reviewed index mark and a custom zero while redrawing Latin and Cyrillic O, then reproduces all files of the licensed Meridian web kit. An offline one-shot invocation uses the cache. One Linux run took 0.94 s for a local wheel plus dependency installation, 0.66 s more through the first two-script proof and 0.83 s for the scripted reopen and edit. Python and uv were present. These timings exclude drawing, reading the proof, fetching the wheel and building it. They measure automation in a development container. Repeat with a new creator on a clean machine before making any onboarding claim.

## One workflow across agents

A [portable Agent Skill](crates/glyphry-cli/skills/glyphry/SKILL.md) ships inside the CLI. In a private trial project, run the following with your installed tool.

```sh
mkdir -p .agents/skills
glyphry skill .agents/skills
glyphry describe
glyphry doctor
```

Review `.agents/skills/glyphry/SKILL.md` before enabling it. For clients with a different search path, supply their existing skills directory instead. The command refuses to overwrite an existing glyphry directory. It does not configure any client. Compare the file’s version with `skill.version` before use. The tool lists supported handoffs in `handoffs` and refuses unknown versions without extracting them.

The [installed trial](bindings/python/test_wheel.py) reads the SVG, sample words, revision instructions and commands from the exported file. Editing the bar changes H and Н with all positions and the distinct zero intact. This checks the instructions mechanically. Two fresh agents then [created and revised Cotyl](outlines/cotyl/) with installed Linux tools and no access to each other’s chat. The second received only the original handoff and the task, with the skill already available. After 3 min 58 s the new kit reopened with the custom seed unchanged. Both ran in the same client with an explicit skill path. Test [discovery](https://agentskills.io/specification) and a second client separately.

The [root skill](SKILL.md) serves Beck Type. A shallow skill can [hide nested skills](https://github.com/vercel-labs/skills/blob/main/docs/creating-skills.md). Test the exact listing and installation path from an empty project. Offer a versioned archive or a generated skills-only repository if clients cannot discover Glyphry or clone the SHA-256 repo. Test a pinned skill against the current release and one older supported release. Keep version-specific command details in the installed guide. Preserve the current Beck URLs, pins and old downloads. Generate wrappers from the same reviewed source.

| Surface | First useful interaction |
|---|---|
| Local coding agents | Test Codex and Claude Code first, then Cursor, Gemini CLI and VS Code. Verify discovery, an unrelated negative prompt, a real build and a second edit by another agent. Check [skills.sh](https://www.skills.sh/docs/faq) discovery separately. |
| ChatGPT and Codex | Package the skill for the [shared plugin directory](https://developers.openai.com/plugins/deploy/submission). For a hosted experience, test a bounded sample and downloadable project without requiring access to the user’s machine. |
| Claude | Wrap local work in a [Claude Code plugin](https://code.claude.com/docs/en/plugins). For interactive chat, test the same sample review in a compatible Claude host. |
| Repository review | The [read-only action](.github/actions/glyphry-review/) passed the three approved revisions in the [typography job](.github/workflows/glyphry.yml). Give the maintainer the approved scope, a failed comparison and a private `glyphry check --proof` overlay to inspect. Keep proof images local. Consider publication only after a maintainer keeps using the check. |

For interactive hosts, share a small [MCP Apps](https://modelcontextprotocol.io/docs/extensions/apps) view. Let the user type, compare A/B, zoom and choose a revision. Offer a static proof and structured result everywhere. Keep tool operations narrow and reuse the [SDK boundary](ARCHITECTURE.md#distribution-boundary-under-consideration). Test host-specific file delivery and permissions. A remotely hosted compiler needs a separate privacy, isolation, retention and cost decision. Start with approved samples. Never send local projects automatically.

## The first visit

The [local Cotyl prototype](outlines/cotyl/#try-both-cuts-before-installing) bundles two exact handoffs. A visitor can type a new name, see the letters affected by a revision, save the selected source and copy a change request. Four offline Chromium widths exercised the controls. Both downloads from the phone layout reopened with the custom zero, and no typed labels were included. The test uses Chromium emulation and an installed CLI to validate the handoff. A real visitor, public rights clearance and a public installer are still missing.

Try one fast [Astro page](https://docs.astro.build/en/concepts/islands/) with an interactive specimen, a plain-language brief to copy, an editable sample and a direct path to installation. Keep the existing [collection and workbench](README.md#beck-type) reachable. Test on a phone, with no login, and with a visitor’s own text kept in the browser. Give each approved example a stable URL with its input, expected output, license and a copyable revision request. Only link to a working, tested installer. Make source sharing explicit. A packed handoff can include artwork a designer intended to keep private.

Start with distinct tasks such as checking Cyrillic fallback, distinguishing O and zero, spacing display letters, turning SVG into type and previewing a web subset. Each indexed page should solve its task, show evidence and lead to a usable file or diagnosis. Expand from observed search demand and successful trials. Avoid [near-duplicate pages](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content).

Use the same approved projects for short before-and-after videos, a longer walkthrough and a [Show HN](https://news.ycombinator.com/showhn.html) submission once visitors can actually try the result. Link each example to its specific working page. Let people share a public example or export a clean local kit. Keep generated fonts free of promotional links and tracking.

## What to measure

For a first pilot, aim for four of five newcomers reaching a usable proof without coaching and three of five independently reopening and revising it. Propose a 60-second first web proof and a five-minute first local proof. Record misses and the actual times. Ask at day seven what stayed in the project. Treat this as a small product test, separate from the Tide study.

Start with aggregate release downloads, registry counts and public-page traffic where enabled. These include automation and repeat visits. Use consented trials for the rest. Report all starts and missing follow-ups. Respect the [Tide log study’s privacy rules](qa/FIELD-TRIAL.md).

Keep CLI, SDK, generated files and offline proofs free of automatic reporting. If a specific question remains, try a locally generated report the user can inspect and choose to share. Allow only release version, platform family, operation, coarse duration and a fixed outcome code. Exclude identifiers, text, paths, images, font data, hashes, commands and raw errors. Verify that ordinary work makes no network requests after setup. Keep content out of URLs, request logs and analytics. Document [third-party installer telemetry](https://www.skills.sh/docs/cli) separately.
