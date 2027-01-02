"""Reopen a private pair on a phone. Compare every static font and the variable."""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import sync_playwright


def run(*args):
    proc = subprocess.run(["glyphry", *args], capture_output=True, check=False)
    assert not proc.returncode, (args, proc.stderr)
    return json.loads(proc.stdout)


def probe(page, family, styles):
    page.wait_for_selector("#proof")
    # CDP reports an empty list until the newly revealed line is laid out.
    page.evaluate("""async () => {
      await document.fonts.ready;
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      return document.querySelector('#live').getBoundingClientRect().width;
    }""")
    client = page.context.new_cdp_session(page)
    client.send("DOM.enable")
    client.send("CSS.enable")
    doc = client.send("DOM.getDocument")["root"]["nodeId"]
    nodes = client.send("DOM.querySelectorAll", {"nodeId": doc, "selector": ".text"})[
        "nodeIds"
    ]
    assert len(nodes) == 5
    for node, name in zip(nodes, ["Variable", *styles], strict=True):
        fonts = client.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["isCustomFont"], fonts
        assert fonts[0]["postScriptName"] == f"{family}-{name}", fonts
    client.detach()


def visit(browser, kit, report, output):
    tnum = report["tnum"]
    pair = report["static"]
    family = report["family"]
    styles = [name for _, name in pair]
    for width in [375, 1240]:
        page = browser.new_page(offline=True, viewport={"width": width, "height": 868})
        errors = []
        requests = []
        page.on("pageerror", lambda e, log=errors: log.append(str(e)))
        page.on("request", lambda r, log=requests: log.append(r.url))
        page.goto(kit.as_uri())
        page.wait_for_selector("#proof", timeout=5000)
        assert page.locator("#tnum").is_visible() == tnum
        page.fill("#sample", "MISSING @")
        assert page.locator("#proof").is_hidden()
        assert "U+0040" in page.inner_text("#status")
        if family == "Selvedge":
            page.fill("#sample", "Ёлочка")
            probe(page, family, styles)
            reference = page.locator("#proof").screenshot()
            typed = "Е\u0308лочка"
            page.fill("#sample", typed)
            assert page.input_value("#sample") == typed
            assert "Spelling checked" in page.inner_text("#status")
            probe(page, family, styles)
            assert page.locator("#proof").screenshot() == reference
            page.fill("#sample", "Е\u0308лочка\u0308")
            assert page.locator("#proof").is_hidden()
            assert "U+0308" in page.inner_text("#status")
        page.fill("#sample", "WEAVE 0157")
        page.select_option("#size", "42")
        probe(page, family, styles)
        if tnum:
            page.check("#tnum")
            assert (
                page.locator("#live")
                .evaluate("n=>getComputedStyle(n).fontFeatureSettings")
                .startswith('"tnum"')
            )
        page.check("#use")
        probe(page, family, ["Variable"] * 4)
        pixels = set()
        for value, _ in [pair[0], pair[-1]]:
            page.locator("#value").evaluate(
                "(s,v)=>{s.value=v;s.dispatchEvent(new Event('input'))}", value
            )
            assert page.inner_text("#location").startswith(str(value))
            pixels.add(page.locator("#live").screenshot())
        assert len(pixels) == 2
        page.locator("summary").first.click()
        page.locator("#chars button").filter(has_text="U+004D").click()
        assert page.input_value("#sample") == "WEAVE 0157M"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors, errors
        assert set(requests) == {kit.as_uri()}, [u[:70] for u in requests]
        if width == 375:
            with page.expect_download() as saved:
                page.locator("#save").click()
            saved.value.save_as(output)
            assert b"WEAVE 0157" not in output.read_bytes()
        page.close()


def trial(browser, folder):
    ref = json.loads((folder / "Cuts/report.json").read_bytes())
    axis = ref["axis"]
    a, b = [ref["static"][i][1] for i in (0, -1)]
    opts = ["--tnum"] if ref["tnum"] else []
    flag = "--weights" if axis == "wght" else "--sizes"
    bundle = folder / "Family.html"
    source = folder / "Phone.json"
    package = run("pack", folder / a, flag, folder / b, *opts, bundle)
    assert package["sha256"] == ref["sha256"]
    visit(browser, bundle, ref, source)
    for file, copy in [(bundle, folder / "Restored"), (source, folder / "Phone")]:
        restored = run("unpack", file, copy)
        assert package["sha256"] == restored["sha256"]
        assert restored["axis"] == axis and restored["tnum"] == ref["tnum"]
        for name, digest in ref["sha256"].items():
            assert sha256((copy / "Cuts" / name).read_bytes()).hexdigest() == digest
        for j, key in enumerate([a, b]):
            assert (folder / key / "outline.json").read_bytes() == (
                copy / key / "outline.json"
            ).read_bytes()
            assert (
                restored["masters"][j]["independent"]
                == package["masters"][j]["independent"]
            )
            for item in (folder / key / "art").glob("*.svg"):
                assert (
                    item.read_bytes() == (copy / key / "art" / item.name).read_bytes()
                )
    print(ref["family"], axis, "reopened all drawings and five fonts twice", flush=True)


if __name__ == "__main__":
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        for path in sys.argv[1:]:
            trial(chromium, Path(path).resolve())
        chromium.close()
