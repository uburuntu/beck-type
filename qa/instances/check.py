"""Exhaust all 1,024 Inter settings without ever publishing a font bank."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright
import uharfbuzz as hb
from wasmtime import wat2wasm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from families.pairwise import extended
from toolkit.fonts import shape
from toolkit.instances import check_tables, instance
from toolkit.proofs import verify_pairs


def reference():
    data, program, source = extended.prepare_template()
    cat = extended.catalog()
    keys = list(cat["features"])
    if len(keys) != 10 or list(program["writes"]) != keys:
        raise ValueError("Expected ten independent Inter edits in catalog order")
    files, hashes = {}, {}
    sample = cat["fitting"]["sample"]
    for i in range(2 ** len(keys)):
        bits = f"{i:0{len(keys)}b}"
        choices = dict(zip(keys, (b == "1" for b in bits)))
        raw = instance(data, program, choices)
        check_tables(raw)
        tags = {tag: choices[k] == enabled for k, (tag, enabled, _) in cat["forms"].items()}
        if shape(source, sample, tags) != shape(hb.Font(hb.Face(raw)), sample):
            raise ValueError(f"Shaped export mismatch for {bits}")
        files[bits] = raw
        hashes[bits] = sha256(raw).hexdigest()
    pairs = verify_pairs(cat, "inter", files)
    return data, program, hashes, pairs


def published(site, data, program):
    """Validate the shipped files before running the trusted compiler in Chromium."""
    folder = site / "pairwise"
    html = (folder / "index.html").read_text(encoding="utf8")
    compiler = (ROOT / "toolkit/instances.js").read_text(encoding="utf8")
    if html.count(compiler) != 1:
        raise ValueError("Published compiler differs from toolkit/instances.js")
    payload, _ = json.JSONDecoder().raw_decode(html.partition("const data=")[2])
    local = payload["extended"]
    source = local["source"]
    if (not payload["site"] or source != f"fonts/inter-extended-{program['sha256'][:12]}.ttf"
            or (folder / source).read_bytes() != data):
        raise ValueError("Published template differs from compiler")
    # JSON object order assigns each bit to a switch. Plain dict equality would
    # accept reordered edits, and would also treat true and 1 as equivalent.
    for key, expected in (("program", program), ("catalog", extended.catalog())):
        if json.dumps(local[key]) != json.dumps(expected):
            raise ValueError(f"Published {key} differs from compiler")
    return compiler, [entry["glyph"] for entry in local["catalog"]["features"].values()]


def run(site):
    data, program, hashes, pairs = reference()
    compiler, glyphs = published(site, data, program)
    wasm = wat2wasm((HERE / "instance.wat").read_text())
    unexpected = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page()
        url = "https://compiler.test/"
        page.route("**/*", lambda route: route.fulfill(body="", content_type="text/html")
                   if route.request.url == url else (unexpected.append(route.request.url), route.abort()))
        page.goto(url)
        page.add_script_tag(content=compiler)
        result = page.evaluate((HERE / "check.js").read_text(), {
            "template": base64.b64encode(data).decode(), "program": program,
            "module": base64.b64encode(wasm).decode(), "hashes": hashes, "glyphs": glyphs,
        })
        result["chromium"] = browser.version
        browser.close()
    if unexpected:
        raise ValueError("Unexpected network requests")
    return {**result, "pairs": pairs, "profiles": len(hashes), "bytes": len(data), "wasm_bytes": len(wasm),
            "compiler_js_bytes": len(compiler.encode()),
            "edits_json_bytes": len(json.dumps(program, separators=(",", ":")).encode())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path, default=ROOT / "dist/site",
                     help="Generated collection root containing pairwise/index.html")
    print(json.dumps(run(cli.parse_args().site), indent=2))
