# A live proof while you draw

From a trusted Beck Type checkout, install the locked dependencies and choose one family.

```sh
uv sync --locked
./beck dev --family wayline
```

Open the address on the first output line. The default is `http://127.0.0.1:8000/`. Use `--port 0` to pick an available port. Omitting `--family` selects Pairwise. Stop with Ctrl+C. The server binds to loopback and serves only the offline proof and build status. It runs the family's Python code with your local permissions.

Try editing the specimen's title in [lab.html](../families/wayline/lab.html), then adjust a shaft width in [arrows.py](../families/wayline/arrows.py). Changing the title reuses the checked fonts. A drawing change reruns the selected family's matrix and proof checks in a fresh Python process. On failure the browser displays the error over the last successful proof, if one exists. Repair the input to retry. When the proof changes the page reloads, discarding any text entered in the specimen.

## Build events

The CLI emits one JSON object per line. The first has `url` and `family`. Each update has `mode`, `family`, `ms`, `revision` and `message`. Check for `error: true` on failure. The revision is the SHA-256 of the last successful standalone HTML, without the reload script. A failed cold start has an empty revision. The same status is available at `/__beck/status` while the process runs.

| Mode | Work |
|---|---|
| `build` | Run one family's offline proof. Record the files the compiler reads and save the checked proof and render inputs. |
| `render` | Only a template or fragment changed. Run the same template checks with the saved payload. |
| `cache` | The cached proof digest and input digests match. Serve the existing bytes. |

The [server](dev.py) checks input contents every 400 ms while idle. The browser polls for changes every 500 ms. The cache lives in `dist/dev/<family>/`. It stays separate from the release and the published site. Moving that family's cache aside forces a cold proof.

Use `page.render` once at the end of a family matrix. Only files first opened during that call qualify for the fast rendering path. The worker tracks reads under `families/`, `toolkit/`, `examples/` and `vendor/`, plus the entry point and project dependency files. A shared component read by two families invalidates both caches when each is used. Unrelated drawings can change without interrupting the active proof. After an error the watcher temporarily scans the project inputs more broadly to recognize repairs such as adding a missing module.

A family that depends on environment variables, a new file discovered only by a directory listing or data outside these trees needs a fresh cache after those inputs change. Restart after changing the server itself. Sync and restart after dependency updates. Use `./beck proof` and `./beck site` for clean release checks.

## Measurements

Three runs on Linux x86-64 with Python 3.12.14 used the Wayline 0.101 sources at `a357019` and the development server. These medians are observations on a shared machine. Repeat them on the same checkout and machine before comparing changes.

| Action | CLI update time | Wall time to ready event |
|---|---:|---:|
| Start with an empty family cache | 3,319 ms | 3,543 ms |
| Restart with unchanged inputs | 1.6 ms | 265 ms |
| Change the opening main element in the template | 37 ms | 441 ms |
| Change the Regular arrow half-stroke from 36 to 38 units | 3,797 ms | 4,200 ms |

Wall time starts at launching `./beck dev --family wayline --port 0` or saving an edit immediately after the previous event. It includes startup or the file polling interval. It excludes the browser's poll and paint. The CLI's `ms` field times one refresh after startup, including the dependency check. For the experiment, start from a clean copy, verify cold and warm proof bytes against `./beck proof --family wayline`, make the two edits in sequence and restore the inputs before the next run.

Run the [isolated tests](../tests/test_dev.py) with `uv run --locked python -m unittest tests.test_dev -v`. Check the browser manually after changes to the reload script. Temporarily remove the DATA slot from a template, verify the error and previous proof, then restore it and confirm the page recovers.
