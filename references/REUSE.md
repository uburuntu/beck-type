# Reusing code, drawings and writing

Start with the smallest upstream component that solves the problem. Prefer its supported API when it is easy to install, pin and test. A whole module can be a good fit when it removes a large runtime, solves an offline requirement or exposes an operation that the public interface hides. Explain that tradeoff with one measured example. Keep the implementation close to upstream so the next update is reviewable.

## Before accepting a dependency or copying files

1. Identify the exact revision, authors, paths and intended use. Reading a book, linking a library, bundling a binary, modifying a font and shipping an editable kit are different actions.
2. Read the actual grant, headers, notices, bundled assets and exceptions for each file. Check the license of transitive code included in a standalone runner. Review the terms for the intended distribution, including desktop, web and source redistribution. A public URL alone does not establish reuse rights. See [GitHub’s licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).
3. Choose a supported dependency, external CLI, or a pinned copy with an identified maintainer. If a right remains unclear, leave that material out and use another compatible source. Escalate only if the user specifically needs the disputed material.
4. For copied material keep upstream notices and the applicable license next to the files in `vendor/`. Identify modifications, keep local patches small and add a focused equivalence test and update instructions. Credit upstream and link to the provenance record from the [root README](../README.md#sources-and-licensing).
5. Inspect the actual wheel, browser bundle, font files and ZIP as applicable. Verify attribution, license texts and metadata survived packaging. Check that private source files, local paths, sample credentials, project text and unrelated reference checkouts are absent.

## Apply the terms to the correct thing

| Material | Review before shipping |
|---|---|
| [MIT](https://opensource.org/license/mit) code | Keep the original copyright and permission notice with copies or substantial portions. A link in the README alone is insufficient. |
| [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) code | Follow section 4. Provide the license, mark changed files, retain applicable notices and reproduce relevant NOTICE attribution when supplied. |
| [GPL v3](https://github.com/fontra/fontra/blob/53614b4cd8238f5ed82466daede09a5e2e21e09e/LICENSE.txt) components | Review distribution, combination and corresponding-source obligations for the actual integration. Studying an external editor does not select its license for Beck. |
| [OFL 1.1](https://openfontlicense.org/open-font-license-official-text/) fonts | Preserve applicable copyright and license notices. Keep redistributed derivatives under OFL, check Reserved Font Names and permissions, and avoid selling the font by itself. Check the [OFL FAQ](https://openfontlicense.org/ofl-faq/) for embedding, modification and naming. An OFL font in a game does not put the game under OFL. |
| Books and tutorials | Link to chapters and keep original task notes here. For republished adaptations, inspect [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) or [4.0](https://creativecommons.org/licenses/by-sa/4.0/) as applicable, including attribution, changes and share-alike. Check illustrations separately. |

A tool’s software license and a font’s license answer separate questions. Track input drawings, sample fonts, lookup tables, bundled software and generated assets independently. Never inherit a sample author or license from a builder tutorial. For original work use verified author and rights information. Mark unknowns explicitly and withhold redistribution claims until resolved. The repository owner decides Beck’s software license separately.

## Minimal record for an actual import

| Field | What to retain |
|---|---|
| Origin | Canonical URL, commit or version, original paths, digest, authors |
| Use | Dependency, copied component, font basis, documentation or test fixture |
| Terms | Grant, exceptions, required attribution, reserved names and permitted outputs |
| Changes | Local paths, modifications, naming decisions, tests and known differences |
| Shipping | Where each required notice appears in each artifact |
| Updates | How to refresh, compare to upstream, retest and revert |

Keep records alongside the inputs they govern. A [reading pin](SOURCES.md) alone does not document an import.
