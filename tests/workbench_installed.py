"""Optional Linux handoffs. Run after ./beck workbench and ./beck agent with Node, Chromium and fontconfig."""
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


def field_card(root, env, family, card, labels):
    """Save editable text, reopen in a fresh process and compare outlined paths."""
    if not shutil.which("inkscape"):
        print(f"Skipped {card.name}. Install Inkscape to run the optional document check.")
        return
    env = dict(env, INKSCAPE_PROFILE_DIR=str(root / "profile"))

    def export(source, destination, *flags):
        subprocess.run(["inkscape", source, *flags, f"--export-filename={destination}"],
                       cwd=root, env=env, check=True)

    saved = root / "saved.svg"
    export(card, saved, "--export-plain-svg")
    document = saved.read_text()
    assert f'font-family="{family}"' in document
    assert all(label in document for label in labels), card.name
    original = root / "original.svg"
    original.write_text(document.replace(family, "IBM Plex Mono"))

    def paths(source):
        outlined = root / "outlines.svg"
        export(source, outlined, "--export-plain-svg", "--export-text-to-path")
        tree = ElementTree.parse(outlined)
        return [tree.find(f".//{{*}}path[@id='{key}']").attrib["d"] for key in ("changed", "control")]

    design, control = paths(saved)
    upstream, other = paths(original)
    assert design != upstream and control == other, card.name
    export(saved, OUT / card.with_suffix(".png").name)
    print(f"{card.name} reopened in Inkscape with a changed station ID and identical control.")


def install_and_render(pw, root, ttf, web, family, changed, control, sizes):
    fonts = root / "fonts"
    fonts.mkdir()
    path = fonts / (family.replace(" ", "") + "-Regular.ttf")
    path.write_bytes(ttf)
    shutil.copy(ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf", fonts)
    config = root / "fonts.conf"
    config.write_text(f"<fontconfig><dir>{escape(str(fonts))}</dir>"
                      f"<cachedir>{escape(str(root / 'cache'))}</cachedir></fontconfig>")
    env = dict(os.environ, FONTCONFIG_FILE=str(config))
    match = subprocess.check_output(["fc-match", "-f", "%{family}|%{style}|%{file}",
                                     f"{family}:style=Regular"], env=env, text=True)
    assert match == f"{family}|Regular|{path}", match
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), env=env)
    page = browser.new_page(offline=True)
    page.evaluate("""async ({files, family, changed, control, sizes}) => {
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
        for (const px of sizes) {
            for (const text of [changed, control]) {
                const pixels = draw(family, text, px);
                if (pixels !== draw('Desktop', text, px) || pixels !== draw('Web', text, px))
                    throw Error('Font selection differs from the downloads at '+px+'px');
                if ((pixels === draw('IBM Plex Mono', text, px)) !== (text === control))
                    throw Error('Wrong change or control at '+px+'px');
            }
        }
    }""", {"files": {"Desktop": b64encode(ttf).decode(), "Web": b64encode(web).decode()},
           "family": family, "changed": changed, "control": control, "sizes": sizes})
    browser.close()
    print(f"{family} matched the downloads in isolated fontconfig at {', '.join(map(str, sizes))} px.")
    return env


def tide_log(pw, root):
    family = "Pier Night"
    changed, control = "O0-17   1.08 m", "EAST 24"
    out = root / "kit"
    subprocess.run(["node", ROOT / "dist/beck.cjs", "build", "--brief", "tide", "--from", "original",
                    "--name", family, "--variant", "0=1", "--out", out], check=True, stdout=subprocess.PIPE)
    with ZipFile(out / "PierNight.zip") as kit:
        ttf = kit.read("PierNight-Regular.ttf")
        web = kit.read("PierNight-Regular.woff2")
        card = Path(kit.extract("East-Pier.svg", root))
    env = install_and_render(pw, root, ttf, web, family, changed, control, [16])
    field_card(root, env, family, card, [changed, control])


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        ttf, web = replay(browser)
        browser.close()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            env = install_and_render(pw, root, ttf, web, "Survey Pike", "Log O0Il15   5.01 m",
                                     "TRAY B 248", [14, 18, 24])
            field_card(root, env, "Survey Pike", EXAMPLE / "field-card.svg", ["O0-l15", "0.15"])
        with TemporaryDirectory() as temp:
            tide_log(pw, Path(temp))
