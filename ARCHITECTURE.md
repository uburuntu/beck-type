# Glyphry architecture

Glyphry helps an external agent turn a creative choice into a working font. The creator owns the editable result. The game, website or document can use the delivered font without Glyphry or a model at runtime.

## Where decisions live

| Boundary | Responsibility |
|---|---|
| External agent and creator | Interpret an [intent](INTENTS.md), choose a licensed starting point or original art, review in context and decide what to keep. |
| [Glyphry SDK](crates/glyphry/) · Rust | Own reusable operations, typed inputs, diagnostics and the rules protecting user edits. Delegate specialist work to established implementations where appropriate. |
| [Glyphry CLI](crates/glyphry-cli/) · Rust | Translate process inputs into SDK calls and return machine-readable results. Keep rendering, file and process concerns out of the design decisions. |
| [Python and Node.js](bindings/) | Provide convenient calls to the same behavior. The initial adapters invoke a trusted binary. A native binding can follow a demonstrated need for lower latency or in-process data. |
| Workbench and agent skills | Present and teach operations available on a particular surface. Preserve access to conventional sources and tools. |
| Beck Type | Ship example families and use them to exercise the tools. A new project should work without the collection checkout. |

The [arcade projects](arcade/) use Rust for grid geometry, repair recipes, edit checks and reopened font inspection. Embedded adapters invoke isolated Python and FontTools for serialization and instancing. The project supplies data only. For [one-line proofs](LABELS.md), unicode-bidi resolves levels and visual order. The SDK groups extended graphemes from unicode-segmentation using unicode-script and bracket context. Rustybuzz shapes each run with original byte offsets. JSON and SVG consume the same positions. The [Beck tools](toolkit/README.md) remain independent.

The [illustration studies](outlines/) keep SVG pages editable in an external editor. The SDK uses [roxmltree](https://crates.io/crates/roxmltree/0.21.3) for XML, [svgtypes](https://crates.io/crates/svgtypes/0.16.2) for path commands and [kurbo](https://crates.io/crates/kurbo/0.13.2) for Bézier geometry. These Cargo dependencies offer MIT or Apache 2.0 terms. Rust checks contour relationships before and after rounding, sends numeric contours to FontTools, then reopens and compares the result. A proposal names all characters that use the drawing and covers the complete set of mapped inputs.

For [overlapping ink](outlines/splash/), `kurbo` expands strokes in local coordinates before applying each transform. [i_curve](https://crates.io/crates/i_curve/0.2.2) combines the filled Béziers in paint order. White is ordinary ink unless the caller names it as a cutout. The SDK may join generated edges whose entire control hull rounds to a single point. It checks nesting on both sides of this step and validates the result as an ordinary outline. [Dependency notices](crates/glyphry/THIRD_PARTY.md) cover the six iShape-Rust crates in Cargo.lock.

The [sheet importer](outlines/bobbin/) resolves local SVG parts in drawing order. The master and generated pages travel together in an outline patch. On each revision Rust prepares both sheets, compares each affected page to the current drawing and checks all patch entries before installation. A page that changed only on disk stays independent. The master participates in conflict checks. Ordinary builds use the editable pages. The [offline proof](crates/glyphry/src/outline/sheet/proof.rs) compiles the current and proposed fonts directly from those sources.

A [board](crates/glyphry/src/outline/prepare/board.rs) resolves the same local coordinates, shared parts, transforms and strokes without joining contours. Bounds before subtraction help choose a new page. During a single proposal or proof, identical resolved scenes can reuse their prepared curves. The cache includes the page, panel width, ink, transforms, paths and paint properties. Source validation and the comparison with each accepted page still run.

A [sketch](crates/glyphry/src/outline/sketch.rs) collects local failures after group ownership is established. Its complete path reuses the sheet proposal, verifies the compiled font and checks actual shaping runs. The fallback builds only the successful panels in memory. It returns an explicitly incomplete PNG and no patch or font. [tiny-skia and png](crates/glyphry/THIRD_PARTY.md#png-proofs) draw reopened outlines at Rustybuzz origins without an installed font or browser. Hiding parts only changes the comparison ink.

[Optical advice](crates/glyphry/src/outline/spacing/optical.rs) measures horizontal slices of the final quadratic outlines with Kurbo. A weighted gap supplies a preference. The curve distance engine separately checks each endpoint, and a conservative advance bound limits reductions around narrow neighbours. The first proof uses both compiled layouts. The same conditional pair patch flows through review and approval. No optical setting becomes a hidden build dependency.

The [pair editor](outlines/spacing/) embeds the checked TTF using [base64](https://crates.io/crates/base64/0.22.1). Browser controls simulate direct horizontal positioning. They submit absolute before and after values. Rust checks the snapshot and pair changes, preserves the other manifest entries, recompiles and verifies the actual glyph origins in each changed pair.

[Typed forms](crates/glyphry/src/outline/composition.rs) are specific to a compiled font. The SDK checks candidate spellings against glyph identity, positions and advances. The label editor retains the original input and uses the mapped drawing for pair keys. The [pair scan](crates/glyphry/src/outline/spacing/clearance/pairs.rs) tests the union of both kerning tables. Static outline exports place unadjusted neighbors at nominal advances, so separated ink bounds can rule out close contact cheaply. Only the supported one-script horizontal model uses that shortcut.

The [family compiler](crates/glyphry/src/outline/weights.rs) groups identical rows and columns of the two kerning tables together, including implicit zero adjustments. The [FontTools writer](crates/glyphry/src/outline/weights/build.py) compacts the resulting OpenType classes. Each source keeps explicit pairs. Family handoffs record the build choices needed to reproduce the original binaries. The [axis scan](crates/glyphry/src/outline/spacing/clearance/axis.rs) reopens the variable font and uses shaped origins and interpolated outlines at every sampled location.

## What the first projects should teach us

The [game trial](references/PIXEL_GAME.md) starts with two independent sources. A blank grid needs a way to construct editable forms. A licensed font already has hundreds of drawings that must survive a small repair. Both creators need to set text at the target size, inspect the exported file and revise a decision safely.

[Adapt, compose and draw](INTENTS.md#adapt-compose-and-draw) can overlap. A drawing may reference a reusable part and still have a local override. Keep authorship, source rights and dependencies discoverable across edits. Let the two projects reveal which operations deserve to be shared. A common source format, three separate engines or a plugin runtime can wait for evidence.

Diagnose where a character went missing. A source gap in Pixelify Sans may need new artwork. A lost mapping in the [Meridian trial](references/MERIDIAN.md) may need only an export or CSS change. Check mapping, shaping and actual font selection separately. The external agent should be able to see the result in context and try another design.

Keep enough information to reopen a decision. For example, a zero edit needs its source, the chosen alternate or drawing, protected forms and the build inputs. Check the actual outputs. A later hand edit to the exclamation mark should survive. An overlap on the zero deserves a visible conflict. The representation can evolve with the work.

## Design relationships under consideration

These are directions for [the next creator milestones](PLAN.md#current-sequence). The [current interfaces](#current-creator-interfaces) remain the reference for implemented behavior.

**Separate exploration from acceptance.** During exploration, turn a generated sheet into a visual proof with minimal ceremony. Reuse [board inspection](crates/glyphry/src/outline/prepare/board.rs), [compiled sheet review](crates/glyphry/src/outline/sheet/proof.rs) and the existing patch machinery. A scratch rebuild can replace its own disposable outputs. Never infer that an accepted project is disposable from a private rights label. A browser may render an incomplete trial on explicit request. Keep the omission list and disabled layout features visible beside it. Keep incomplete results out of installable kits, accepted edits and handoffs. A complete private draft may need a local web proof too. Preserve the draft notice and the separate [owner review](WEB.md#owner-approved-original-outlines) for distribution.

**Keep the source of an accented letter editable.** In the [large outline trial](qa/LARGE-OUTLINES.md), the artist chooses which base, mark and placement a letter follows. Show which letters follow an edit and which retain a local exception. Preserve those relationships in the editable handoff. The choice of a composite or a flattened outline in the exported font is separate. Two characters with the same silhouette can still have different spacing or layout behavior.

**Make a failure actionable.** Collect independent drawing or pair errors in one pass where safe. Identify the stage, group or pair, relevant layer, measured bounds, side and excess in font units, or the shaping runs involved. Distinguish a fatal sheet error from a bad panel and a visual suggestion. Explore carrying settings such as cap height and cutout color on the sheet. Show the effective settings and their source so a repeat build can recover them. If two sources disagree, surface the conflict before replacing an accepted setting.

**Let the author decide what follows what.** The [Puffin artist](arcade/puffin/src/fit.json) sets related pairs together. The [SDK](crates/glyphry/src/outline/spacing/groups.rs) expands these groups before capturing the revision. Changing an existing adjustment requires a concrete pair decision. [Edge inheritance](crates/glyphry/src/outline/spacing/optical/inherit.rs) reuses accepted adjustments on the selected side of each letter. The [Ukrainian extension](arcade/karpaty/sides.json) defines three right and two left relationships for Ґ and Є. An artist can exclude a pair, keep a local adjustment or detach a drawing. The rules are a separate editable recipe. Only explicit pairs enter the approved project. Equal outlines alone imply no obligation to keep them linked.

**Separate detection from review policy.** A [visual check](crates/glyphry/src/outline/lint.rs) supplies a stable rule name, the affected group, measured evidence and a pointer to the details. The SDK applies one policy to sketch findings. Strict mode changes whether to issue a patch. It leaves the candidate font and technical validation unchanged. For [visible defects](qa/LARGE-OUTLINES.md#inspect-the-exported-contours), check the final outline and trace the fault to the stage that introduced it. Keep repairs separate from detection. Keep project exceptions specific to the observed drawing and explain their purpose. A preference cannot suppress technical errors or turn an incomplete scan into a clean result.

**Preview consequences before writing.** Given a candidate edit, show the affected glyphs, words, styles and exceptions. Explain how a change reached a protected glyph. Use the same inputs and conflict checks for review and application. A fresh agent should be able to discover supported edits, inspect the proposed difference, apply the accepted version and rebuild from the project alone. Keep bespoke drawing code possible.

**Give ink room to move.** Today the [SVG page sets the advance](crates/glyphry/src/outline/svg.rs#L100-L124) and [contains the ink](crates/glyphry/src/outline/geometry.rs#L240-L249). [Mark attachments](crates/glyphry/src/outline/attachment.rs) keep a positive drawing canvas and use a zero advance in the TTF. A typed list of seats becomes controlled FontTools `mark` and `mkmk` rules. Rust verifies every declared chain on the compiled font, including glyph identities, origins, containment and detached ink. Explore independent canvas bounds and origins for an overhanging italic f. Old art must reopen with its existing placement. Let layout features address named glyphs without forcing every alternate into a Unicode slot.

**Keep optical advice reversible.** Model sidebearings, group relationships and pair exceptions separately. The SDK can measure and propose changes. The agent or artist sets the style, selects references and accepts exceptions. Keep clearance checks independent of optical preferences. Check actual shaped runs when marks, substitutions or interpolation invalidate a static pair shortcut.

**Reuse the type toolchain.** Keep the Rust SDK responsible for semantics and edit safety. Try UFO and Designspace interchange on a real family. Identify the authoritative source for each edit, report unsupported data and test a round trip before promising lossless interchange. Use [existing tools and license records](references/SOURCES.md) to evaluate FontTools and fontmake for features and interpolation, HarfBuzz for independent shaping, and Fontspector and Diffenator3 for release checks. Compare fontc on the same sources if compilation becomes a bottleneck.

## Process contract today

`glyphry describe` emits one JSON object on stdout. `protocol` versions the wire contract, `cli` and `sdk` identify the builds, and `commands` lists callable operations. Clients tolerate extra fields and reject unknown protocol versions. `--help` and `--version` are human-readable. Invalid invocations exit 2 with a JSON diagnostic on stderr and empty stdout. Keep private inputs out of diagnostics.

The [compatibility CLI](toolkit/beck_cli/) remains installable as `beck`. Its wheel, collection runner, saved projects, release format, browser assets and font menu names have existing users or checks. Migrate behavior where valuable, using the old output as a comparison. Preserve the old route until the replacement has evidence for that use case. A new SDK operation may reuse licensed code or call a known tool through an explicit adapter.

## Distribution boundary under consideration

The [distribution plan](DISTRIBUTION.md) uses the same Rust operations for installed tools, skills and optional MCP servers. A client needs to discover compatible operations, obtain a proof, review an explicit revision and recover an editable project. Preserve a machine-readable result and a plain proof when a host lacks interactive UI. Record which engine and project format produced the result. An older client must be able to decline an unsupported edit without changing the source.

Keep local compilation usable offline after setup. Installing a skill grants no permission to upload a project. A remote preview needs a visible boundary between the chosen sample, private source and anything sent to the host. A review image and a [packed project](outlines/#hand-off-an-outline) have different contents. Make that difference clear before sharing either.

## User extensions later

A creator might want a custom stroke rule, spacing strategy or project-specific check. First see whether an editable recipe or ordinary SDK call suffices. When independent modules earn a stable interface, prefer a versioned request and a proposed edit or diagnostic. The SDK validates the result against the same protected areas and constraints as a built-in operation.

Loading a project should never execute embedded code by surprise. Make execution opt-in, declare capabilities, record module identity, version, inputs and accepted output, and keep failures recoverable. Test replay without the module and rejection of an out-of-scope edit. Choose a runtime and isolation strategy once real extension workloads establish the requirements. No plugin ABI is promised today.

## Current creator interfaces

The project directory contains the inputs needed to rebuild a design.
The [game walkthrough](arcade/) covers grids and repairs. A [family](arcade/FAMILIES.md)
uses a single source containing all cuts. A private grid or family draft starts with RIGHTS.txt. The repair and web paths require
pinned inputs. A notice digest establishes identity, not licensing
permission. The [web procedure](WEB.md) covers the CSS alias and
the generated delivery directory.

| Task | SDK call | CLI |
| --- | --- | --- |
| Start or open a drawing page | `init`, `studio::page`, `studio::review`, `studio::with_rules` | `init`, `studio`, `studio --cuts` |
| Preview a direct tile | `grid::terminal` | `show` |
| Propose, review and apply one or more drawings | `propose`, `revision::propose`, `revision::preview`, `apply` | `propose`, `preview`, `apply` |
| Plan and compose accented letters | `marks::plan`, `marks::compose` | `accents`, `compose` |
| Alternate repeated letters in static outlines | `outline::repeat::{propose, original}` | `repeat`, `redraw --repeat` |
| Attach marks in original lettering | `outline::attachment::propose` | `attach` |
| Plan [combining mark placements](arcade/stress/) | `repair::anchors::plan` | `anchors` |
| Transfer two accepted masters as one editable kit | `outline::handoff::pack_family` captures both projects and binds all five export digests. Unpack rebuilds the complete set in one staging directory | `pack --weights`, `pack --sizes`, `unpack` |
| Interpolate two compatible outline masters | `outline::weights::export` checks seven locations and creates a one-way UFO and Designspace fork | `weights` |
| Design and revise related styles | `family::init`, `family::propose`, `family::derive`, `family::preview`, `family::Preview::proof`, `apply` | `init --styles`, `propose`, `derive`, `preview`, `apply` |
| [Add new outline groups and fixed-width figures](arcade/cafe/) | `outline::propose_set`, `Request::Add`, `Request::Tabular` | `propose --add`, `--tabular` |
| [Name and revise a game inventory](arcade/seed/night/) | `outline::icons::propose`, `resolve`, `review` | `propose --icons`, `redraw @name`, `icons --proof` |
| Compare numeric edits to an accepted sheet | `outline::sketch::sweep::sweep` | `sweep` |
| Check counters and isolated ink at small sizes | `outline::sketch::detail` | `detail` |
| [Sketch a generated sheet](outlines/#sketch-a-sheet) | `outline::sketch::{sketch, review}` | `sketch`, `sketch --review` |
| [Edit several letters on a shared sheet](outlines/sunwheel/) | `outline::prepare::sheet`, `outline::sheet::{propose, original, review}` | `propose --sheet`, `redraw --sheet`, `sheet --proof` |
| [Prepare strokes and layered SVG objects](outlines/splash/) | `outline::prepare::unite`, `outline::prepare::stage_united` | `prepare --unite`, `--cutout COLOR` |
| [Draw and revise SVG pages](outlines/) | `outline::init`, `outline::propose_many` | `init --outline`, `propose` |
| Separate one member of a shared outline and refit adjacent letters | `outline::redraw`, `outline::propose_set`, `outline::Request` | `redraw`, `propose --detach`, `propose --kern` |
| Fit the first sheet before locking advances | `outline::sketch::bearings::fit` | `bearings` |
| Check identical readings and prepare a private trial | `compare::audition::audition` | `audition` |
| Compare optical spacing | `outline::spacing::optical::advise` | `optical` |
| Review spacing | `outline::spacing::page`, `outline::spacing::review`, `outline::spacing::propose` | `spacing`, `kern` |
| Measure contacts in the current or proposed lettering | `outline::spacing::clearance`, `outline::spacing::clearance::proof` | `clearance`, `clearance --proof` |
| [Try a pending font](arcade/snail/#try-a-change-before-accepting-it) | `revision::preview_fonts` | `preview --fonts` |
| Compile a project | `build` | `build` |
| Check shapes and fallback risk | `inspect`, `label::inspect`, `proof::svg`, `proof::render` | `inspect`, `proof` |
| Set a label in an illustration | `label::paths` | `paths` |
| Compare actual glyph placement | `compare::placement` | `compare-text` |
| Compare default mapped drawings and widths | `compare::fonts` | `compare` |
| Measure, deliver and revise a web kit | `web::plan`, `web::export`, `web::update` | `web-plan`, `web`, `web-update` |
| Review owner-supplied terms and prepare an original outline kit | `web::original::{review, export, verify}` | `web-review`, `web-original`, `web-check` |
| Check the isolated Python environment | `doctor` | `doctor` |

Use `cargo doc --locked -p glyphry --no-deps` for the API and a tested
Rust example. For a local binary use `glyphry guide`. The [process
clients](bindings/) run commands without shell interpolation.

The grid source is authoritative. A conditional proposal records the
target and resolved rows. Apply compares both with the current source,
checks every other tile after resolving links, compiles in memory and
reopens the result. It replaces only the target JSON value or inserts a
new key. Writers lock project.json while active. Outline writers also
lock the unchanged notice because new characters can replace project.json.
The locks are advisory,
and source and export have separate file replacements. After a crash
rebuild from art.json. External edits to a binary alone do not survive a
build. Use separate destinations for releases and compare their files.
