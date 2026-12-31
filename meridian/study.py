"""Run from this directory with Playwright and Chromium. Only synthetic inputs."""

import csv
import hashlib
import json
import os
import shutil
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
NAMES = {
    "Il1 O0": "en",
    "Алёна": "ru",
    "Але\u0308на": "ru",
    "Марія": "uk",
    "Љиљана": "sr",
    "Łukasz": "pl",
    "Đorđe": "sr-Latn",
    "Әлия": "kk",
    "Айгүл": "ky",
    "Ηλίας": "el",
    "Žofie": "cs",
    "Bảo": "vi",
    "ℤoe": "en",
    "آلیس": "fa",
    "王伟": "zh-CN",
}
LONG = "Aleksandra-" * 10 + "Il1"
MEASURE = """async () => {
  await document.fonts.ready;
  const f = getComputedStyle(field), p = getComputedStyle(proxy);
  const c = getComputedStyle(command), pre = command.parentElement;
  return {
    text: [field.value, proxy.textContent, command.textContent],
    match: ["fontFamily","fontSize","fontWeight","lineHeight","direction",
            "letterSpacing","fontFeatureSettings"].every(k => f[k] === p[k]),
    type: [f.fontSize,f.fontWeight,f.lineHeight,f.direction,
           c.fontSize,c.fontWeight,c.lineHeight,c.direction],
    focus: document.activeElement === field && f.outlineStyle === 'solid',
    box: [field.offsetWidth,field.offsetHeight,pre.offsetWidth,pre.offsetHeight],
    lines: Math.round((pre.clientHeight - 28)/parseFloat(c.lineHeight)),
    scroll: [field.scrollLeft,field.scrollWidth - field.clientWidth],
    fits: field.scrollHeight <= field.clientHeight && pre.scrollWidth <= pre.clientWidth
       && pre.scrollHeight <= pre.clientHeight && document.body.scrollWidth <= innerWidth,
  };
}"""


class Local(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def trial(browser, endpoint, face, width, out, baseline):
    page = browser.new_page(viewport={"width": width, "height": 800})
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    responses = []
    page.on(
        "response", lambda r: responses.append(r) if r.url.endswith((".woff2", ".css")) else None
    )
    url = endpoint + "?face=" + face
    page.goto(url)
    field = page.locator("#builder-displayName")
    rows = []
    files = {}

    def nodes():
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        return [
            session.send("DOM.querySelector", {"nodeId": root, "selector": sel})
            for sel in ("#builder-displayName", "#proxy", "#builder-cmd")
        ]

    ids = nodes()

    def sample(name, locale="en", stage="normal"):
        rtl = "rtl" if locale == "fa" else "ltr"
        page.evaluate(
            """([lang,dir]) => {
            document.documentElement.lang = lang;
            document.documentElement.dir = dir;
        }""",
            [locale, rtl],
        )
        field.fill(name)
        if name == LONG:
            field.press("End")
        metrics = page.evaluate(MEASURE)
        fonts = [session.send("CSS.getPlatformFontsForNode", n)["fonts"] for n in ids]
        context = face, width, name, locale, stage
        quoted = name if name.isascii() and " " not in name else f"'{name}'"
        assert metrics.pop("text") == [name, name, f"meridian deploy --display-name {quoted}"], (
            context
        )
        assert metrics["focus"] and metrics["match"] and metrics["fits"], (context, metrics)
        assert metrics["type"] == [
            "14.08px",
            "400",
            "normal",
            rtl,
            "14.4px",
            "400",
            "24.48px",
            "ltr",
        ]
        if name == LONG:
            assert metrics["lines"] > 1 and min(metrics["scroll"]) > 0, metrics
        else:
            assert metrics["scroll"] == [0, 0], (context, metrics)
            assert metrics["lines"] == (2 if width == 360 else 1), (context, metrics)
        if stage == "normal":
            key = width, name, locale
            assert baseline.setdefault(key, metrics["box"]) == metrics["box"], context
        # Chromium can expose the input directly. Keep the independent visible proxy.
        assert fonts[1] and fonts[2] and (not fonts[0] or fonts[0] == fonts[1]), (context, fonts)
        for records in fonts:
            for font in records:
                assert font["glyphCount"] > 0
                if font["isCustomFont"]:
                    assert font["familyName"] == "JetBrains Mono"
                    assert font["postScriptName"] == "JetBrainsMono-Regular"
        web_only = [all(f["isCustomFont"] for f in records) for records in fonts[1:]]
        fallback = (
            name in {"آلیس", "王伟"}
            or (name == "ℤoe" and face != "full")
            or (
                face in {"current", "raw"}
                and name in {"Łukasz", "Đorđe", "Әлия", "Айгүл", "Ηλίας", "Žofie", "Bảo"}
            )
            or (stage == "narrow" and name == "Алёна")
        )
        assert web_only == [not fallback, not fallback and face != "raw"], (context, fonts)
        if stage == "narrow" and name == "Алёна":
            assert not any(f["isCustomFont"] for f in fonts[1]), context
        if face != "raw":
            assert any(f["isCustomFont"] for f in fonts[2]), context
        fetched = []
        while responses:
            response = responses.pop(0)
            path = urlsplit(response.url).path.lstrip("/")
            assert response.url == endpoint + path and response.ok
            data = response.body()
            assert digest(data) == digest((ROOT / path).read_bytes())
            files[path] = {"bytes": len(data), "sha256": digest(data)}
            fetched.append(path)
        rows.append(
            dict(name=name, locale=locale, stage=stage, fonts=fonts, fetched=fetched, **metrics)
        )
        return fetched

    def screenshot(label):
        page.locator("main").screenshot(path=out / f"{face}-{width}-{label}.png", caret="hide")

    current = face in {"current", "raw"}
    initial = sample("Il1 O0")
    assert sorted(initial) == (
        ["current.css", "latin.woff2"] if current else [face + "/font.css", face + "/font.woff2"]
    ), initial
    screenshot("zero")
    assert sample("Алёна") == (["cyrillic.woff2"] if current else [])
    if face != "raw":
        for name, lang in NAMES.items():
            for locale in dict.fromkeys(("en", lang)):
                if locale == "en" and name in {"Il1 O0", "Алёна"}:
                    continue
                assert not sample(name, locale)
                if locale == "en" and name in {"Łukasz", "Але\u0308на", "Ηλίας", "王伟", "آلیس"}:
                    screenshot(lang)
        sample(LONG)
        screenshot("scroll")
        if not current:
            page.evaluate("document.body.classList.remove('alternate')")
            sample("Il1 O0", stage="default-zero")
            screenshot("default")
            assert (out / f"{face}-{width}-zero.png").read_bytes() != (
                out / f"{face}-{width}-default.png"
            ).read_bytes()
            page.evaluate("""() => {
                const sheet = link.sheet;
                const rule = [...sheet.cssRules].find(r => r instanceof CSSFontFaceRule);
                rule.style.setProperty("unicode-range", "U+0000-007F");
            }""")
            sample("Il1 O0", stage="narrow")
            sample("Алёна", stage="narrow")
        page.reload()
        ids = nodes()
        sample("Алёна", stage="reload")
    page.close()
    return {"face": face, "width": width, "files": files, "rows": rows}


def export_tables(report, out):
    """Compact, diffable record. Font IDs reference the separate face table."""
    faces = {}

    def usage(fonts):
        entries = []
        for f in fonts:
            key = f["familyName"], f["postScriptName"], f["isCustomFont"]
            code = faces.setdefault(key, f"F{len(faces) + 1}")
            entries.append(f"{code}×{f['glyphCount']}")
        return " ".join(entries)

    with (out / "rows.tsv").open("w", encoding="utf-8", newline="") as handle:
        write = csv.writer(handle, delimiter="\t", lineterminator="\n").writerow
        write(
            [
                "mode",
                "width",
                "stage",
                "lang",
                "text",
                "input",
                "proxy",
                "preview",
                "lines",
                "scrollLeft",
                "fetched",
            ]
        )
        for t in report["trials"]:
            for r in t["rows"]:
                write(
                    [
                        t["face"],
                        t["width"],
                        r["stage"],
                        r["locale"],
                        r["name"],
                        *(usage(f) for f in r["fonts"]),
                        r["lines"],
                        r["scroll"][0],
                        " ".join(r["fetched"]) or "-",
                    ]
                )
    with (out / "faces.tsv").open("w", encoding="utf-8", newline="") as handle:
        write = csv.writer(handle, delimiter="\t", lineterminator="\n").writerow
        write(["ID", "family", "PostScript", "custom"])
        for key, code in faces.items():
            write([code, *key])


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    for line in Path("sources.sha256").read_text().splitlines():
        expected, path = line.split()
        assert digest(Path(path).read_bytes()) == expected
    with ThreadingHTTPServer(("127.0.0.1", 0), Local) as server, sync_playwright() as playwright:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        endpoint = f"http://127.0.0.1:{server.server_port}/"
        baseline = {}
        report = {"chromium": browser.version, "trials": []}
        for face in ("raw", "current", "expanded", "full"):
            for width in (360, 1280):
                print(face, width, flush=True)
                report["trials"].append(trial(browser, endpoint, face, width, out, baseline))
                (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        export_tables(report, out)
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
