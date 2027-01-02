"""Fit four pairs in the real offline editor and compare every mapped pair."""

import argparse
from base64 import b64encode
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import uharfbuzz as hb
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LABELS = HERE / "labels.json"
EDITED = {"AY": -130, "TA": -125, "ТА": -125, "УД": -110}


def open_page(browser, path, errors):
    page = browser.new_page(viewport={"width": 1320, "height": 920}, offline=True)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda req: errors.append(req.url) if req.url.startswith("http") else None,
    )
    page.set_content(path.read_text(encoding="utf-8"))
    page.evaluate("document.fonts.ready")
    assert page.evaluate('document.fonts.check("16px Proof")')
    return page


def set_pair(page, key, value):
    page.click(f'#pairs [data-key="{key}"]')
    page.fill("#exact", str(value))
    page.press("#exact", "Enter")
    assert page.input_value("#exact") == str(value)


def choose(page, index):
    page.click(f"#list tr:nth-child({index}) button:first-child")


def review(page, dest, proofs):
    def shot(name):
        if proofs:
            page.screenshot(path=proofs / f"{name}.png", full_page=name != "guard")

    assert not page.is_visible("#tuning")
    set_pair(page, "TA", -125)
    page.click("#pin")
    assert page.is_disabled("#saveTuning")
    page.click('#pairs [data-key="RT"]')
    page.click("#pin")
    choose(page, 2)
    page.click('#pairs [data-key="ТА"]')
    assert page.input_value("#exact") == "0"
    set_pair(page, "ТА", -125)
    page.click("#pin")
    page.click('#pairs [data-key="РТ"]')
    page.click("#pin")
    for index, pair in [(3, "AY"), (5, "УД")]:
        choose(page, index)
        set_pair(page, pair, EDITED[pair])
        page.click("#pin")
    choose(page, 4)
    page.click('#pairs [data-key="ТА"]')
    assert page.is_disabled("#exact") and page.input_value("#exact") == "-125"
    page.fill("#sample", "КАРТА abc")
    assert page.is_visible("#err") and page.is_disabled("#review")
    assert page.is_disabled("#saveTuning")
    page.fill("#sample", "КАРТА 04")
    choose(page, 7)
    assert page.is_visible("#sample[readonly]")
    set_pair(page, "TI", -65)
    assert page.text_content("#guardSummary") == "1 of 2 scores fixed"
    assert page.is_disabled("#saveTuning")
    page.click("#review")
    assert page.is_disabled("#download")
    shot("guard")
    page.click("#cancel")
    page.click("#undo")
    assert page.text_content("#guardSummary") == "2 of 2 scores fixed"
    # A pin in a guarded label has no vote even if its spacing stays put.
    page.click('#pairs [data-key="TI"]')
    page.click("#pin")
    page.click("#pinSummary")
    assert page.text_content("#excluded").startswith("1 omitted")
    assert page.locator("#examples button").count() == 6
    assert page.locator("#examples strong").all_text_contents() == ["Latin", "Cyrillic"]
    page.click('#examples button[title^="Unpin TA "]')
    assert page.locator("#examples button").count() == 5
    page.click("#undo")
    page.set_viewport_size({"width": 360, "height": 820})
    assert page.evaluate("document.documentElement.scrollWidth") == 360
    shot("choices")
    with page.expect_download() as info:
        page.click("#saveTuning")
    info.value.save_as(dest.with_name("fit.json"))
    assert json.loads(dest.with_name("fit.json").read_bytes()) == {
        "version": 2,
        "reviewed_pairs": ["AY", "RT", "TA", "РТ", "ТА", "УД"],
        "expected": [-130, 0, -125, 0, -125, -110],
        "skip_unseen_lower_to_upper": True,
    }
    page.set_viewport_size({"width": 1320, "height": 920})
    page.click("#pinSummary")
    choose(page, 1)
    page.click('#pairs [data-key="TA"]')
    assert page.is_disabled("#exact")
    page.click("#pin")
    page.fill("#sample", "START!")
    assert page.input_value("#exact") == "-125"
    page.fill("#sample", "START")
    page.click("#before")
    assert page.text_content("#heroNote") == "Original spacing"
    page.click("#before")
    shot("desktop")
    page.click("#review")
    with page.expect_download() as info:
        page.click("#download")
    info.value.save_as(dest)
    patch = json.loads(dest.read_bytes())
    assert patch["source_sha256"][:8] in info.value.suggested_filename
    assert patch.keys() == {"source_sha256", "edits"}
    assert patch["edits"] == {
        pair: {"before": None, "after": delta} for pair, delta in EDITED.items()
    }
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth") == 390
    choose(page, 2)
    page.click('#pairs [data-key="ТА"]')
    page.click("#pin")
    page.click("#subtract")
    page.click("#undo")
    assert page.input_value("#exact") == "-125"
    page.click("#theme")
    shot("phone")


def guard_control(page):
    # A width-only check would let this pass.
    set_pair(page, "TI", -65)
    set_pair(page, "UP", 65)
    measurement = page.evaluate("measure(labels[0].text)")
    assert measurement["delta"] == 0 and measurement["shifts"] == [-65] * 4
    page.click("#review")
    assert page.is_disabled("#download")
    page.click("#cancel")
    choose(page, 2)
    page.fill("#sample", "TА АT")
    assert page.is_disabled("#exact")
    page.fill("#sample", "TATA TA")
    assert page.locator("#pairs button").count() == 2
    # This is the return visit. Each TA was already tightened by 125.
    set_pair(page, "TA", -160)
    assert page.evaluate("measure(labels[1].text).delta") == -105
    page.fill("#sample", "Е\u0308ЖИК")
    assert page.evaluate("labels[1].text") == "ЁЖИК"
    page.fill("#sample", "<TITLE>")
    assert page.locator("#large title").count() == 0 and page.text_content("#large") == "<TITLE>"
    page.set_viewport_size({"width": 320, "height": 780})
    page.fill("#sample", "PLAY AGAIN? PLAY AGAIN?")
    assert page.evaluate("document.documentElement.scrollWidth") == 320
    row = page.locator("#sizes tr").last
    row.get_by_role("button", name="Show end at 36 px").click()
    strips = row.locator(".strip")
    assert strips.count() == 2 and strips.evaluate_all(
        "els=>els.every(e=>e.scrollLeft>0 && Math.abs(e.scrollLeft+e.clientWidth-e.scrollWidth)<=1)"
    )
    row.get_by_role("button", name="Show start at 36 px").click()
    assert strips.evaluate_all("els=>els.every(e=>e.scrollLeft===0)")

    page.fill("#sample", "LAST WAVE APPROACHES THE CASTLE")
    set_pair(page, "LE", 10)
    shown = page.evaluate("""() => [...document.querySelectorAll('#hero,#sizes .strip')].map(el => {
       const c=el.querySelector('[data-reveal]');
       const box=el.getBoundingClientRect();
       return c && c.textContent==='L' && c.nextElementSibling.textContent==='E' &&
           c.getBoundingClientRect().left >= box.left-1 &&
           c.nextElementSibling.getBoundingClientRect().right <= box.right+1;
    })""")
    assert len(shown) == 7 and all(shown), shown


def native(page, data):
    # Measure the proposal the user actually saved, against native
    # kerning in the accepted TTF. Preserve fractional CSS origins.
    encoded = b64encode(data).decode()
    page.add_style_tag(
        content=f"@font-face{{font-family:Final;src:url(data:font/ttf;base64,{encoded}) format('truetype')}}"
    )
    gaps = page.evaluate("""async () => {
        if (!(await document.fonts.load('24px Final')).length) throw Error('Font missing');
        const samples=[...labels.map(x=>x.text),'TATA','ТАТА','0123456789','СТАРТ!','УДАР 04','МАРАТ_04','KNOTBIT'];
        const gaps=[];
        for (const text of samples) for (const size of [16,24,36]) {
            const row=document.createElement('div');
            row.style.cssText='white-space:pre;width:max-content';
            const actual=tag('span',text);
            actual.style.cssText='font:'+size+'px Final;font-kerning:normal;display:inline-block';
            const live=proof(text,size);
            row.append(live,actual);
            document.body.append(row);
            const left=live.getBoundingClientRect(), right=actual.getBoundingClientRect();
            let gap=Math.abs(left.width-right.width);
            for (let i=0;i<text.length;i++) {
                const r=new Range();
                r.setStart(actual.firstChild,i);
                r.setEnd(actual.firstChild,i+1);
                const x=r.getBoundingClientRect().x-right.x;
                gap=Math.max(gap,Math.abs(live.children[i].getBoundingClientRect().x-left.x-x));
            }
            gaps.push(gap);
            row.remove();
        }
        return gaps;
    }""")
    assert len(gaps) == 42 and max(gaps) <= 1 / 64, gaps
    print(f"Live positions matched 42 native Chromium labels within {max(gaps)} CSS px.")


def compare(binary, old, after, widths):
    matrix = ["".join(pair) for pair in product(widths, repeat=2)]
    proc = subprocess.run(
        [binary, "compare-text", old, after, "--samples", "-"],
        input=json.dumps(matrix).encode(),
        stdout=subprocess.PIPE,
    )
    assert proc.returncode == 1
    result = json.loads(proc.stdout)
    assert result["checked"] == len(matrix) == 13689
    assert {matrix[c["index"]] for c in result["changes"]} == EDITED.keys()
    font = hb.Font(hb.Face(after.read_bytes()))
    for pair, (a, b) in zip(matrix, result["advances"], strict=True):
        buf = hb.Buffer()
        buf.add_str(pair)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        assert a == sum(widths[c] for c in pair)
        assert b == a + EDITED.get(pair, 0)
        assert [p.x_advance for p in buf.glyph_positions] == [
            widths[pair[0]] + EDITED.get(pair, 0),
            widths[pair[1]],
        ]
    print("Four fitted pairs, 13,685 unchanged pairs and 117 untouched direct glyphs.")


def replay(binary, root, browser, proofs):
    def run(*args, stdin=None):
        return json.loads(subprocess.check_output([binary, *args], input=stdin))

    project = root / "sample"
    shutil.copytree(HERE.parent / "knotbit" / "fonts", project)
    source = project / "outline.json"
    recipe = json.loads(source.read_bytes())
    assert len(recipe.pop("kern")) == 275
    source.write_text(json.dumps(recipe, ensure_ascii=False), encoding="utf-8")
    previous = source.read_bytes()
    font = project / run("build", project)["file"]
    old = root / "baseline.ttf"
    shutil.copyfile(font, old)
    html = root / "studio.html"
    run("spacing", project, "--samples", LABELS, html)
    errors = []
    page = open_page(browser, html, errors)
    patch = root / "pairs.patch"
    review(page, patch, proofs)
    fit = [
        "optical",
        project,
        "--samples",
        LABELS,
        "--target",
        "70",
        "--threshold",
        "1",
        "--tuning",
        root / "fit.json",
    ]
    stale = subprocess.run([binary, *fit], capture_output=True)
    assert stale.returncode == 1 and b"--review" in stale.stdout + stale.stderr, stale
    fit_report = run(*fit, "--review", patch)
    assert fit_report["tuning"]["reviewed"] == 6
    values = root / "edits.json"
    values.write_text(json.dumps(EDITED))
    assert run("kern", project, values) == json.loads(patch.read_bytes())
    # Reopen a saved proposal with one of its four edits outside the new samples.
    other = root / "other.html"
    run(
        "spacing",
        project,
        patch,
        "--samples",
        "-",
        other,
        stdin=b'["START","PLAY AGAIN?"]',
    )
    resumed = open_page(browser, other, errors)
    assert resumed.input_value("#exact") == "-125"
    resumed.click("#review")
    assert resumed.locator("#changes tr").count() == 4
    with resumed.expect_download() as info:
        resumed.click("#download")
    copy = root / "reopened.patch"
    info.value.save_as(copy)
    assert copy.read_bytes() == patch.read_bytes()
    resumed.close()
    trial = root / "pending"
    candidate = run("preview", project, patch, "--fonts", trial)
    assert font.read_bytes() == old.read_bytes() and source.read_bytes() == previous
    accepted = run("apply", project, patch)
    assert candidate["sha256"] == accepted["sha256"] == run("build", project)["sha256"]
    assert font.read_bytes() == (trial / font.name).read_bytes()
    assert json.loads(source.read_bytes())["kern"] == EDITED
    assert run(*fit)["tuning"] == fit_report["tuning"]
    direct = run("compare", old, font)
    assert direct["unchanged"] == 117 and not any(direct["changes"].values())
    native(page, font.read_bytes())
    widths = page.evaluate("model.advance")
    page.close()
    compare(binary, old, font, widths)
    check = root / "control.html"
    inputs = [{"text": "TIME 08:30 UP", "guard": True}, "</SCRIPT>"]
    run("spacing", project, "--samples", "-", check, stdin=json.dumps(inputs).encode())
    page = open_page(browser, check, errors)
    guard_control(page)
    page.close()
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--proofs", type=Path)
    args = parser.parse_args()
    if args.proofs:
        args.proofs.mkdir()
    with TemporaryDirectory() as tmp, sync_playwright() as toolkit:
        browser = toolkit.chromium.launch(executable_path=shutil.which("chromium"))
        replay(args.binary, Path(tmp), browser, args.proofs)
        browser.close()
