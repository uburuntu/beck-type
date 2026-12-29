# Working on Beck Type

The Python CLI in `becktype.py` dispatches the trusted collection in `families/__init__.py`. Run `uv run --locked python becktype.py list` to discover family IDs, commands and examples. Each package owns its catalog and `lab.html`. Shared compiler, output and browser utilities are in `toolkit/`. See `toolkit/README.md` for the contract. Generated files live under `dist/`. Keep upstream binaries and licenses together in `vendor/`. Product plans are in `SCOPE.md`. For UI work, use the specimen-specific checks in `DESIGN.md`.

## Run the smallest relevant loop

- Set up with `uv sync --locked`. Use `uv run --locked python becktype.py schema` to discover inputs. Use `inspect` for supported feature mappings and `plan --profile examples/reader.json` for a read-only example.
- For a profile or adapter change, build the affected profile, run `uv run --locked python becktype.py check` and `uv run --locked python -m unittest discover -s tests -v`. Add a positive example and an unchanged control for any new behavior.
- For specimen changes, run `uv run --locked python becktype.py proof` and `uv run --locked python becktype.py site`, then run `node --test tests/calibration.test.cjs` and the relevant browser checks described in README. For shared changes run all checks on both families. For Wayline build with `--family wayline` before testing downloads and seams. For Pairwise use the following checks. Confirm each chart pair differs by one setting and the receipt matches the download. Inspect the cap line, x-height and baseline on desktop and mobile. Include an exported font and verify its default letterforms.
- For a failure, report the command, stable error code when available, actual and expected behavior, and a minimal reproducer using synthetic text. Real reader passages belong only in the reader's browser.

## Boundaries

Version reader choices by their meaning. Resolve OpenType tags per pinned source. The trial compiler handles simple character substitutions. The contextual r has a separate implementation in `families/pairwise/rn.py` and tests in `tests/test_rn.py`. Wayline uses opt-in contextual substitution in `families/wayline/arrows.py`. Preserve cell positions, original text and all upstream features. Add shaping cases for new rules. Distinguish measured results, visual review and proposed budgets. Keep unrelated changes out of commits.
