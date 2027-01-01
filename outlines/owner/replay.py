"""Synthetic owner decision fixture. Local tests only, no actual grant."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[2]
OWNER = {
    "attribution": "Synthetic QA fixture · Δ / 01",
    "intended_use": "Automated browser tests on the local machine only.",
    "terms": "This test permits temporary local encoding of the fixture as TTF and WOFF2.\nNo publication or other distribution.",
}


def run(*args, fails=None):
    result = subprocess.run(
        ["glyphry", *args], capture_output=True, text=True, check=False
    )
    if fails:
        assert result.returncode == 1 and fails in result.stderr, (
            args,
            result.stdout,
            result.stderr,
        )
        return None
    assert result.returncode == 0, (args, result.stderr)
    return json.loads(result.stdout)


def save(path, value):
    path.write_text(json.dumps(value))
    return path


def source(root, name, t):
    project = root / name
    run("init", project, "Local Fixture", "--outline", "--empty")
    args = []

    def add(c, w, ink):
        svg = root / f"{name}-{ord(c)}.svg"
        svg.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="800" viewBox="0 -50 {w} 800"><path fill-rule="evenodd" d="{ink}"/></svg>'
        )
        args.extend(["--add", c, svg])

    add("I", 124 + t, f"M62 0h{t}v700H62Z")
    add("L", 438, f"M52 0h{t}V{700 - t}H390V700H52Z")
    add("T", 510, f"M30 0H480V{t}H{255 + t // 2}V700H{255 - t // 2}V{t}H30Z")
    # A counting fixture. Each character is an open or closed frame and a
    # different number of units of fill, for exercising proportional figures.
    for i in range(10):
        w = 416 + 16 * i
        add(
            str(i),
            w,
            f"M42 0H{w - 42}V700H42Z M{42 + t} {t}H{w - 42 - t}V{700 - t - 14 * i}H{42 + t}Z",
        )
    kern = save(root / (name + "-pairs.json"), {"LT": -t})
    patch = save(
        root / (name + "-patch.json"), run("propose", project, *args, "--kern", kern)
    )
    run("apply", project, patch)
    return project


def hashes(folder):
    return {
        str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in folder.rglob("*")
        if f.is_file()
    }


def check_fonts(kit, bold):
    assert run("web-check", kit)["variable"] == bold
    with TTFont(kit / "base.ttf") as a, TTFont(kit / "web/font.woff2") as b:
        assert a.getBestCmap() == b.getBestCmap()
        for font in [a, b]:
            assert font["name"].getDebugName(0) == OWNER["attribution"]
            assert (
                font["name"].getDebugName(13)
                == OWNER["terms"] + "\n\nIntended use\n" + OWNER["intended_use"]
            )
            assert ("fvar" in font) == bold
    assert (kit / "web/TERMS.txt").read_text() == OWNER["attribution"] + "\n\n" + OWNER[
        "terms"
    ] + "\n\nIntended use\n" + OWNER["intended_use"] + "\n"
    for w in [400, 475, 550, 625, 700] if bold else [400]:
        flags = ["--axis", f"wght={w}", "--feature", "tnum=1"] if bold else []
        rows = [
            run("inspect", f, "LILT 0123456789", *flags)["glyphs"]
            for f in [kit / "base.ttf", kit / "web/font.woff2"]
        ]
        assert rows[0] == rows[1]
        if bold:
            assert len({g["advance"] for g in rows[0][-10:]}) == 1
    css = (kit / "web/font.css").read_text()
    assert ("font-weight: 400 700;" if bold else "font-weight: 400;") in css
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto((kit / "web/index.html").as_uri())
        page.locator("p").fill("LILT 01234")
        page.evaluate("document.fonts.ready")
        client = page.context.new_cdp_session(page)
        client.send("DOM.enable")
        client.send("CSS.enable")
        node = client.send("DOM.getDocument")["root"]["nodeId"]
        line = client.send("DOM.querySelector", {"nodeId": node, "selector": "p"})[
            "nodeId"
        ]
        shots = set()
        for weight in [400, 550, 700] if bold else [400]:
            page.locator("p").evaluate("(e,w)=>e.style.fontWeight=w", weight)
            shots.add(page.locator("p").screenshot())
            fonts = client.send("CSS.getPlatformFontsForNode", {"nodeId": line})[
                "fonts"
            ]
            assert (
                len(fonts) == 1
                and fonts[0]["isCustomFont"]
                and fonts[0]["familyName"] == "Local Fixture"
            ), fonts
        assert len(shots) == (3 if bold else 1)
        browser.close()


def test(root):
    root.mkdir()
    a = source(root, "regular", 60)
    b = source(root, "bold", 120)
    before = [hashes(d) for d in (a, b)]
    terms = save(root / "terms.json", OWNER)
    for key in OWNER:
        run("web-review", a, save(root / "bad.json", OWNER | {key: "  "}), fails=key)
    run("web-review", REPO / "arcade/port", terms, fails="OFL route")
    shutil.copytree(a, root / "mixed")
    shutil.copyfile(REPO / "arcade/port/OFL.txt", root / "mixed/OFL.txt")
    run("web-review", root / "mixed", terms, fails="OFL route")
    kit = root / "kit"
    approval = root / "decision.json"
    review = run("web-review", a, terms)
    assert review["approved"] is False
    run("web-original", a, save(approval, review), kit, fails="private draft")
    changed = review["review"] | {"owner": OWNER | {"intended_use": "different"}}
    run(
        "web-original",
        a,
        save(approval, review | {"review": changed, "approved": True}),
        kit,
        fails="review changed",
    )
    assert not kit.exists()
    # This synthetic decision applies only to the above generated fixture.
    save(approval, review | {"approved": True})
    report = run("web-original", a, approval, kit)
    assert report["review_sha256"] == review["review_sha256"]
    assert report["published"] is False
    check_fonts(kit, False)
    good = hashes(kit)
    run("web-original", a, approval, kit, fails="new destination")
    variable = root / "weights"
    run("web-original", a, approval, variable, "--bold", b, fails="stale")
    second = run("web-review", a, terms, "--bold", b, "--tnum")
    save(approval, second | {"approved": True})
    run("web-original", a, approval, variable, "--bold", b)
    check_fonts(variable, True)
    run("web-check", variable, "--approval", approval)
    run("web-check", kit, "--approval", approval, fails="supplied approval")
    assert [hashes(d) for d in (a, b)] == before
    assert good == hashes(kit)
    for name in [
        "web/TERMS.txt",
        "web/font.css",
        "web/font.woff2",
        "web/index.html",
        "base.ttf",
    ]:
        copy = root / ("bad-" + Path(name).name)
        shutil.copytree(kit, copy)
        (copy / name).write_bytes(b"different")
        run("web-check", copy, fails=name)
    bad = root / "extra"
    shutil.copytree(kit, bad)
    (bad / "web/secret.txt").write_text("unlisted")
    run("web-check", bad, fails="expected just")
    # Change the source even though the visible ink and compiled face are unchanged.
    file = next((b / "art").glob("*.svg"))
    file.write_text(file.read_text() + "\n")
    run("web-original", a, approval, root / "stale", "--bold", b, fails="stale")
    assert not (root / "stale").exists()
    assert good == hashes(kit)
    print("Owner fixture passed for static and variable exports")


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve())
