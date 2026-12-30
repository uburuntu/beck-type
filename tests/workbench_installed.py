"""Optional Linux handoff. Run after ./beck workbench with Chromium and fontconfig."""
from base64 import b64encode
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from xml.sax.saxutils import escape
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from browser_check import download


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/field-notes/survey-pike"
OUT = ROOT / "dist/workbench-example"


def replay(browser):
    page = browser.new_page(offline=True)
    page.set_content((ROOT / "dist/workbench.html").read_text())
    page.wait_for_selector("#export:enabled")
    page.set_input_files("#file", EXAMPLE / "SurveyPike.beck")
    page.locator("#project-name").get_by_text("Survey Pike").wait_for()
    page.click("#export")
    kit = download(page, "#kit")
    with ZipFile(BytesIO(kit)) as z:
        assert z.read("SurveyPike.beck") == (EXAMPLE / "SurveyPike.beck").read_bytes()
        assert z.read("OFL.txt") == (EXAMPLE / "OFL.txt").read_bytes()
        ttf = z.read("SurveyPike-Regular.ttf")
        web = z.read("SurveyPike-Regular.woff2")
        proof = z.read("proof.html")
    page.close()
    recipient = browser.new_page(offline=True)
    recipient.set_content(proof.decode())
    assert download(recipient, "#save") == ttf
    recipient.close()
    OUT.mkdir(exist_ok=True)
    (OUT / "SurveyPike.zip").write_bytes(kit)
    (OUT / "proof.html").write_bytes(proof)
    return ttf, web


def field_card(root, env):
    """Save editable text, reopen in a fresh process and compare outlined paths."""
    env = dict(env, INKSCAPE_PROFILE_DIR=str(root / "profile"))

    def export(source, destination, *flags):
        subprocess.run(["inkscape", source, *flags, f"--export-filename={destination}"],
                       cwd=root, env=env, check=True)

    saved = root / "saved.svg"
    export(EXAMPLE / "field-card.svg", saved, "--export-plain-svg")
    document = saved.read_text()
    assert 'font-family="Survey Pike"' in document
    assert "O0-l15" in document and "0.15" in document
    original = root / "original.svg"
    original.write_text(document.replace("Survey Pike", "IBM Plex Mono"))

    def paths(source):
        outlined = root / "outlines.svg"
        export(source, outlined, "--export-plain-svg", "--export-text-to-path")
        tree = ElementTree.parse(outlined)
        return [tree.find(f".//{{*}}path[@id='{key}']").attrib["d"] for key in ("changed", "control")]

    design, control = paths(saved)
    upstream, other = paths(original)
    assert design != upstream and control == other
    export(saved, OUT / "field-card.png")
    print("The station ID changed and the tray number stayed identical after reopening in Inkscape.")


def install_and_render(pw, root, ttf, web):
    fonts = root / "fonts"
    fonts.mkdir()
    path = fonts / "SurveyPike-Regular.ttf"
    path.write_bytes(ttf)
    shutil.copy(ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf", fonts)
    config = root / "fonts.conf"
    config.write_text(f"<fontconfig><dir>{escape(str(fonts))}</dir>"
                      f"<cachedir>{escape(str(root / 'cache'))}</cachedir></fontconfig>")
    env = dict(os.environ, FONTCONFIG_FILE=str(config))
    match = subprocess.check_output(["fc-match", "-f", "%{family}|%{style}|%{file}",
                                     "Survey Pike:style=Regular"], env=env, text=True)
    assert match == f"Survey Pike|Regular|{path}", match
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), env=env)
    page = browser.new_page(offline=True)
    page.evaluate("""async files => {
        for (const [name, bytes] of Object.entries(files)) {
            const font = new FontFace(name, Uint8Array.from(atob(bytes), c => c.charCodeAt(0)));
            document.fonts.add(await font.load());
        }
        const canvas = document.createElement('canvas');
        canvas.width = 800; canvas.height = 60;
        const ctx = canvas.getContext('2d');
        function draw(family, text, size) {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.font = size+'px "'+family+'"';
            ctx.fillText(text, 2, 40);
            return canvas.toDataURL();
        }
        for (const px of [14, 18, 24]) {
            for (const text of ['Log O0Il15   5.01 m', 'TRAY B 248']) {
                const pixels = draw('Survey Pike', text, px);
                if (pixels !== draw('Desktop', text, px) || pixels !== draw('Web', text, px))
                    throw Error('Font selection differs from the downloads at '+px+'px');
                if ((pixels === draw('IBM Plex Mono', text, px)) !== text.startsWith('TRAY'))
                    throw Error('Wrong change or control at '+px+'px');
            }
        }
    }""", {"Desktop": b64encode(ttf).decode(), "Web": b64encode(web).decode()})
    browser.close()
    if shutil.which("inkscape"):
        field_card(root, env)
    else:
        print("Skipped the optional document check. Install Inkscape to run it.")


if __name__ == "__main__":
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        ttf, web = replay(browser)
        browser.close()
        install_and_render(pw, Path(temp), ttf, web)
    print("Survey Pike matched the downloads in isolated fontconfig at 14, 18 and 24 px.")
