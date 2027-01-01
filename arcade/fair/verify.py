"""Check the packed guest book, raw font and static specimen offline in Chromium."""

import base64
import json
import os
import sys
from html import escape
from pathlib import Path
from shutil import which
from unicodedata import normalize

from playwright.sync_api import sync_playwright

from letters import guests

WIDTHS = (320, 390, 768, 830, 1190)
FORMS = ("NFC", "NFD")


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_page(context, markup, width, height):
    page = context.new_page()
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(markup)
    page.evaluate("document.fonts.ready")
    return page


def font_reader(page):
    # document.fonts.check() alone would miss fallback within a word.
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]

    def read(selector):
        node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert fonts and all(
            f["isCustomFont"] and f["familyName"] == "Thistlewax" for f in fonts
        ), (selector, fonts)
        return fonts

    return read


# Compare the raw strings at three sizes. An all-blank match is a failure.
PIXELS = """([left, right, lang, firstFace = "Thistlewax"]) => {
    const canvas = document.createElement('canvas');
    canvas.width = 1800;
    canvas.height = 150;
    canvas.lang = lang;
    const ctx = canvas.getContext('2d', {willReadFrequently:true});
    function sample(text, size, face) {
        ctx.font = size + 'px ' + face + ', serif';
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.fillText(text, 8, 100);
        return {
            data: ctx.getImageData(0, 0, canvas.width, canvas.height).data,
            width: ctx.measureText(text).width
        };
    }
    return [24, 63, 90].map(size => {
        const a = sample(left, size, firstFace), b = sample(right, size, "Thistlewax");
        let changed = 0, ink = 0;
        for (let i = 3; i < a.data.length; i += 4) {
            if (a.data[i] !== b.data[i]) changed++;
            if (a.data[i]) ink++;
        }
        return {size, changed, ink, widths:[a.width, b.width]};
    });
}"""


def check_font(context, root):
    font = root / "type" / "Thistlewax.ttf"
    face = base64.b64encode(font.read_bytes()).decode("ascii")
    body = [
        f"""<!doctype html><meta charset="utf-8"><style>
        @font-face{{font-family:Thistlewax;src:url(data:font/ttf;base64,{face})}}
        body{{background:#121d37;color:#fff4c9;columns:2;column-gap:30px;margin:20px 35px}}
        p{{margin:0;white-space:nowrap;font:46px/68px Thistlewax,serif}}
        .NFD{{color:#7cd8c2}}
    </style>"""
    ]
    samples = []
    for i, (name, town, lang) in enumerate(guests):
        label = name + "  " + town
        record = {"label": label, "language": lang}
        for form in FORMS:
            text = normalize(form, label)
            body.append(f'<p lang="{lang}" id="{form}{i}" class="{form}">{escape(text)}</p>')
            record[form] = text
        samples.append(record)
    page = load_page(context, "".join(body), 1440, 1300)
    read = font_reader(page)
    for i, record in enumerate(samples):
        record["fonts"] = {form: read(f"#{form}{i}") for form in FORMS}
        record["pixels"] = page.evaluate(PIXELS, [record["NFC"], record["NFD"], record["language"]])
        for p in record["pixels"]:
            a, b = p["widths"]
            assert 0 < a == b < 1792 and p["changed"] == 0 and p["ink"], record
    page.screenshot(path=root / "review" / "unicode.png", full_page=True)
    save(
        root / "review" / "unicode.json",
        {
            "browser": context.browser.version,
            "font": font.name,
            "samples": samples,
            "custom_only": len(samples),
            "pixel_matches": len(samples),
        },
    )
    page.close()


def check_entries(page):
    read = font_reader(page)
    samples = []
    for i, (name, town, lang) in enumerate(guests):
        serial = f"{701 + i:04d}"
        pair = {}
        for form in FORMS:
            toggle = page.locator("#" + form.lower())
            toggle.click()
            assert toggle.get_attribute("aria-pressed") == "true"
            assert page.text_content("#ticketId") == serial
            assert not page.text_content("#warning")
            for field, output, expected, limit in [
                ("#who", "#ticketName", name, 545),
                ("#from", "#ticketPlace", town, 480),
            ]:
                raw = normalize(form, expected)
                assert page.input_value(field) == page.text_content(output) == raw
                assert page.get_attribute(output, "lang") == lang
                width = page.locator(output).evaluate("el => el.getComputedTextLength()")
                assert 0 < width <= limit + 0.1, (raw, width)
                pair[form + output] = {"text": raw, "width": width, "fonts": read(output)}
        for output in ("#ticketName", "#ticketPlace"):
            assert pair["NFC" + output]["width"] == pair["NFD" + output]["width"]
        samples.append(pair)
        page.click("#next")
    assert page.text_content("#ticketId") == "0701"
    return samples


def check_warnings(page):
    page.set_viewport_size({"width": 390, "height": 810})
    page.click("#next")
    # Typing preserves the original input. The coverage warning names its NFC character.
    for field, output, other, value, code in [
        ("#who", "#ticketName", "#ticketPlace", "Māra", "U+0101"),
        ("#from", "#ticketPlace", "#ticketName", "Łódź", "U+017A"),
    ]:
        original = page.input_value(field)
        kept = page.text_content(other)
        for form in FORMS:
            raw = normalize(form, value)
            page.fill(field, raw)
            assert (
                page.input_value(field) == raw
                and page.get_attribute(field, "aria-invalid") == "true"
            )
            assert page.text_content(output) == "" and page.text_content(other) == kept
            assert page.text_content("#ticketId") == "----" and code in page.text_content(
                "#warning"
            )
        page.fill(field, original)
        assert not page.text_content("#warning") and page.text_content("#ticketId") == "0702"
    for field, output, length, width in [
        ("#who", "#ticketName", 17, 545),
        ("#from", "#ticketPlace", 23, 480),
    ]:
        original = page.input_value(field)
        raw = normalize("NFD", "Á" * length)
        page.fill(field, raw)
        assert page.text_content(output) == raw
        assert 0 < page.locator(output).evaluate("el => el.getComputedTextLength()") <= width
        for invalid in [raw + "W", " "]:
            page.fill(field, invalid)
            assert page.get_attribute(field, "aria-invalid") == "true" and not page.text_content(
                output
            )
        page.fill(field, original)
    original = page.input_value("#who")
    # Thistlewax shapes the Kelvin sign through K. Verify the actual
    # ticket and raw canvas input independently of the proof's forms map.
    page.fill("#who", "K")
    assert page.input_value("#who") == page.text_content("#ticketName") == "K"
    assert page.get_attribute("#who", "aria-invalid") == "false"
    assert not page.text_content("#warning") and page.text_content("#ticketId") == "0702"
    kelvin = {
        "fonts": font_reader(page)("#ticketName"),
        "pixels": page.evaluate(PIXELS, ["K", "K", page.get_attribute("#ticketName", "lang")]),
    }
    for sample in kelvin["pixels"]:
        a, b = sample["widths"]
        assert a == b > 0 and sample["ink"] and sample["changed"] == 0, sample

    # A missing acute and an invisible joiner are different reasons to
    # refuse a spelling. Neither is a supported alias in this font.
    for raw, code in [("e\u0341", "U+0341"), ("e\u200d", "U+200D")]:
        page.fill("#who", raw)
        assert page.input_value("#who") == raw and page.get_attribute("#who", "aria-invalid") == "true"
        assert code in page.text_content("#warning") and not page.text_content("#ticketName"), code
        assert page.text_content("#ticketId") == "----"
    page.fill("#who", original)
    page.click("#back")
    assert page.text_content("#ticketId") == "0701"
    page.click("summary")
    page.click("#nfd")
    assert "U+0323 U+0302" in page.text_content("#points")
    page.evaluate("document.fonts.ready")
    return kelvin


def check_printings(page, log):
    read = font_reader(page)
    read(".example div.before")
    read(".example:last-child div")
    page.locator(".compare").screenshot(path=log / "printings.png")
    results = {}
    for text, lang, changed in [
        ("Zoë", "fr", True),
        ("Nguyệt", "vi", True),
        ("i", "en", False),
        ("ϊ ϋ ΐ ΰ", "el", False),
    ]:
        results[text] = page.evaluate(PIXELS, [text, text, lang, "Round"])
        for sample in results[text]:
            a, b = sample["widths"]
            assert a == b and sample["ink"] and bool(sample["changed"]) == changed, (text, sample)
    return results


def check_layout(page):
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 970})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width


def verify(browser, root):
    context = browser.new_context(offline=True)
    errors = []
    context.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
    context.on("request", lambda r: errors.append(r.url) if not r.url.startswith("data:") else None)
    check_font(context, root)
    page = load_page(context, (root / "index.html").read_text(encoding="utf-8"), 1190, 990)
    page.screenshot(path=root / "interactive.png", full_page=True)
    samples = check_entries(page)
    kelvin = check_warnings(page)
    page.screenshot(path=root / "review" / "mobile.png", full_page=True)
    check_layout(page)
    page.screenshot(path=root / "review" / "open.png", full_page=True)
    printings = check_printings(page, root / "review")
    page.close()
    page = load_page(context, (root / "proof.html").read_text(encoding="utf-8"), 1320, 810)
    assert not page.locator("script").count()
    page.screenshot(path=root / "proof.png", full_page=True)
    check_layout(page)
    context.close()
    assert not errors, errors
    save(
        root / "review" / "live.json",
        {
            "chromium": browser.version,
            "samples": samples,
            "checked_viewports": WIDTHS,
            "printings": printings,
            "kelvin": kelvin,
            "warnings": ["Māra", "Łódź", "overlong and blank fields", "U+0341", "U+200D"],
            "network_requests": 0,
            "page_errors": errors,
        },
    )
    print(
        f"{len(guests)} guest and town pairs matched in both forms. Controls and layout passed offline."
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 verify.py REPLAY_DIRECTORY")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM") or which("chromium"),
            args=["--disable-gpu", "--disable-background-networking"],
        )
        verify(browser, Path(sys.argv[1]))
        browser.close()
