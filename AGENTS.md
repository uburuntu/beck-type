# Working on Beck Type

The active pilot is the Python CLI in `becktype.py`. Its data is in `catalog.json` and its specimen template is `lab.html`. The reusable fitting engine, browser component and shaping checks are in `toolkit/`. See `toolkit/README.md` for the contract. Generated files live under `dist/`. Keep upstream binaries and licenses together in `vendor/`. The proposed framework is described separately in `SCOPE.md`. For UI work, use the specimen-specific checks in `DESIGN.md`.

## Run the smallest relevant loop

- Set up with `uv sync --locked`. Use `uv run --locked python becktype.py schema` to discover inputs. Use `inspect` for supported feature mappings and `plan --profile examples/reader.json` for a read-only example.
- For a profile or adapter change, build the affected profile, run `uv run --locked python becktype.py check` and `uv run --locked python -m unittest discover -s tests -v`. Add a positive example and an unchanged control for any new behavior.
- For specimen changes, run `uv run --locked python becktype.py proof` and `uv run --locked python becktype.py site`, then run `node --test tests/calibration.test.cjs` and both browser checks described in README. Confirm each chart pair differs by one setting and the receipt matches the download. Inspect the cap line, x-height and baseline on desktop and mobile. Include an exported font and verify its default letterforms.
- For a failure, report the command, stable error code when available, actual and expected behavior, and a minimal reproducer using synthetic text. Real reader passages belong only in the reader's browser.

## Boundaries

Version reader choices by their meaning. Resolve OpenType tags per pinned source. The trial compiler handles simple character substitutions. The contextual r has a separate implementation in `pairwise_rn.py` and tests in `tests/test_rn.py`. Add shaping cases for new rules. Distinguish measured results, visual review and proposed budgets. Keep unrelated changes out of commits.
