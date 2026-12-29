"""Compare the browser WASM shaper with the Python lock against the site's TTFs."""
from hashlib import sha256
from importlib import import_module
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SITE = ROOT / "dist/site"
ORIGIN = "https://beck.test/"
sys.path.insert(0, str(ROOT))


def page_data(route):
    # A site build retains cached files. Only exercise the current references.
    page = (SITE / route / "index.html").read_text(encoding="utf8")
    data, _ = json.JSONDecoder().raw_decode(page.partition("const data=")[2])
    return data


# Each group of characters must respond only to its own switch. Keep expected
# responses independent of the Wayline parser so a missing lookup fails here too.
FLOWCHARTS = (
    ("[A]",), ("[0]",), ("[abcdefghij12]",), ("[A  B]",), ("[A]", "[B]"),
    ("[Plan]", "-->", "[Build]", "-->", "[Ship]"),
    ("[Build]", "<...>", "[Test 2]"), ("[5]", "==>", "[Run"),
    ("[A]", "->", "[B]"), ("[A!]", "-->", "[B]"),
    ("[",), ("[Plan",), ("Plan]",), ("[]",), ("[ A]",), ("[A ]",),
    ("[abcdefghij123]",), ("[[A]]",), ("[[A]",), ("[A]]",), ("[A_B]",),
)
LABELS = {"[A]", "[B]", "[0]", "[5]", "[A  B]", "[Plan]", "[Build]", "[Ship]", "[Test 2]", "[abcdefghij12]"}
LINKS = {"-->", "<...>", "==>"}


def flow_tests(font, path, cell):
    from toolkit.fonts import shape

    for parts in FLOWCHARTS:
        text = "".join(parts)
        plain = shape(font, text)
        for arrows, nodes in product((False, True), repeat=2):
            settings = {"ss06": arrows, "ss10": nodes}
            actual = shape(font, text, settings)
            expected = [(arrows and part in LINKS) or (nodes and part in LABELS)
                        for part in parts for _ in part]
            if len(plain) != len(text) or len(actual) != len(text):
                raise ValueError(f"Wrong cell count in {path}: {text!r} {settings}")
            for i, (before, after) in enumerate(zip(plain, actual)):
                if (not before[0] or not after[0] or (after[0] != before[0]) != expected[i]
                        or before[1:] != after[1:] or after[1:] != (i, cell, 0, 0, 0)):
                    raise ValueError(f"Flowchart mismatch in {path}: {text!r} {settings} "
                                     f"cell {i}, expected change={expected[i]}, {before} -> {after}")
            yield text, settings, actual


def reference():
    """Run inside the locked Python environment, separately from Playwright."""
    import uharfbuzz as hb
    from families import pairwise, signal, wayline
    from families.pairwise import mono
    from toolkit.fonts import shape

    files = {}

    def add(route, source, stem, samples, tags=(), trace=None, *, defaults=False):
        path = Path(route) / source
        if path.parent != Path(route) / "fonts" or path.is_absolute():
            raise ValueError(f"Invalid font URL {source}")
        raw = (SITE / path).read_bytes()
        if path.name != f"{stem}-{sha256(raw).hexdigest()[:12]}.ttf":
            raise ValueError(f"Unexpected file or digest for {stem}: {path}")
        font = hb.Font(hb.Face(raw))
        tests = []
        options = [dict(zip(tags, flags, strict=True)) for flags in product((False, True), repeat=len(tags))]
        if defaults and tags:
            options.append({})
        for settings in options:
            for text in samples:
                expected = shape(font, text, settings)
                if any(glyph[0] == 0 for glyph in expected):
                    raise ValueError(f"Missing glyph in {path}: {text!r}")
                tests.append((text, settings, expected))
        if route in ("wayline", "wayline-narrow"):
            tests.extend(flow_tests(font, path, 600 if route == "wayline" else 500))
        if not tests or path.as_posix() in files:
            raise ValueError(f"Missing tests or duplicate font {path}")
        files[path.as_posix()] = {"tests": tests, "trace": trace}

    page = page_data("pairwise")
    profiles = page["bank"]
    for base in pairwise.BASES:
        for bits in product("01", repeat=len(pairwise.FORMS)):
            code = "".join(bits)
            add("pairwise", profiles[base][code], f"{base}-{code}", pairwise.CASES)

    # Defaults matter here. The browser preview and an installed font must
    # agree without explicitly requesting contextual alternates.
    mixtures = page["mixer"]["bank"]
    for style in ("Regular", "Bold"):
        for i in range(16):
            code = f"{i:04b}"
            add("pairwise", mixtures[style][code], f"plexmono-{style}-{code}", mono.LINES,
                ("calt",), defaults=True)

    for route, stem in (("wayline", "BeckWayline"), ("signal", "BeckSignal"),
                        ("wayline-narrow", "BeckWaylineNarrow")):
        if route == "wayline-narrow" and not (SITE / route / "index.html").exists():
            continue
        styles = page_data(route)["bank"]
        for style in ("Regular", "Bold"):
            name = f"{stem}-{style}"
            if route == "signal":
                add(route, styles[style], name, signal.cases(),
                    ("ss07", "ss08", "ss09"), ("[1254376589]", "ss08"))
            else:
                project = import_module("families." + route).project
                neighbors = "ÑÁ" if route == "wayline-narrow" else "ЯБ"
                samples = wayline.fixtures(project.catalog, neighbors)
                add(route, styles[style], name, samples, ("ss06",), ("A --> B", "ss06"))
    return {"python": hb.version_string(), "files": files}


def main():
    from playwright.sync_api import Error, sync_playwright

    # Pass a local JSON response to WASM rather than serializing thousands
    # of individual objects over the browser automation protocol.
    payload = subprocess.check_output(
        ["uv", "run", "--locked", "--offline", "python", __file__, "--reference"], cwd=ROOT)
    data = json.loads(payload)
    modules = HERE / "node_modules/harfbuzzjs/dist"
    scripts = {"index.mjs": "text/javascript", "harfbuzz.js": "text/javascript",
               "harfbuzz.wasm": "application/wasm"}
    blocked = []

    def serve(route):
        url = route.request.url
        if url == ORIGIN:
            return route.fulfill(content_type="text/html", body="<!doctype html><title>Probe</title>")
        if url.startswith(ORIGIN):
            key = url[len(ORIGIN):]
            if key == "reference.json":
                return route.fulfill(content_type="application/json", body=payload)
            if key in scripts:
                return route.fulfill(path=modules / key, content_type=scripts[key])
            if key in data["files"]:
                return route.fulfill(path=SITE / key, content_type="font/ttf")
        blocked.append(url)
        route.abort()

    with sync_playwright() as p:
        executable = os.environ.get("CHROMIUM_PATH")
        try:
            browser = p.chromium.launch(executable_path=executable)
        except Error as exc:
            # Playwright can have only the headless shell installed in CI.
            # Try it before falling back to an existing system Chromium.
            fallback = Path("/usr/bin/chromium")
            if executable or "Executable doesn't exist" not in str(exc) or not fallback.is_file():
                raise
            browser = p.chromium.launch(executable_path=str(fallback))
        page = browser.new_page(service_workers="block")
        page.route("**/*", serve)
        page.goto(ORIGIN)
        result = page.evaluate((HERE / "shaping.js").read_text(encoding="utf8"))
        browser.close()
    if blocked or result["runs"] != sum(len(item["tests"]) for item in data["files"].values()):
        raise RuntimeError(f"Unexpected request or incomplete shaping run: {blocked}")
    print(json.dumps({"python": data["python"], "fonts": len(data["files"]), **result}))


if __name__ == "__main__":
    if sys.argv[1:] == ["--reference"]:
        print(json.dumps(reference()))
    else:
        main()
