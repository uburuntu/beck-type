"""Read the browser kit with Python's independent ZIP reader and writer."""
from base64 import b64encode
from io import BytesIO
import json
import subprocess
import unittest
from zipfile import ZipFile

from toolkit.fonts import ROOT, as_bytes, read_font, rename_static, sha256
from toolkit.outputs import archive


def make_kit(web=True, characters="0ag"):
    root = ROOT / "vendor/plexmono"
    original = (root / "IBMPlexMono-Regular.ttf").read_bytes()
    license_text = (root / "OFL.txt").read_bytes().decode()
    name = "Spring Mono"
    project = {"version": 1, "source": sha256(original), "name": name, "edits": {}}
    # Test the archive independently of the designer and its compiler.
    with read_font(original) as font:
        rename_static(font, family=name, style="Regular", version="0.100",
                      description="Test of alternate drawings.", license_text=license_text)
        for char in characters:
            glyph = font.getBestCmap()[ord(char)]
            if char in "0agß":
                glyph += ".alt01"
                for table in font["cmap"].tables:
                    if table.isUnicode():
                        table.cmap[ord(char)] = glyph
            elif font["glyf"][glyph].isComposite():
                for component in font["glyf"][glyph].components:
                    component.y += 12
            else:
                font["glyf"][glyph].coordinates.translate((0, 12))
            points, _, _ = font["glyf"][glyph].getCoordinates(font["glyf"])
            project["edits"][char] = {"variant": int(char in "0agß"), "points": list(points)}
        ttf = as_bytes(font)
        font.flavor = "woff2"
        woff2 = as_bytes(font) if web else None
    files = {"SpringMono-Regular.ttf": ttf, "OFL.txt": license_text.encode(),
             "SpringMono.beck": (json.dumps(project, ensure_ascii=False, indent=2) + "\n").encode()}
    if web:
        files["SpringMono-Regular.woff2"] = woff2
    data = dict(name=name, project=project, license=license_text, text="Synthetic private draft",
                original=b64encode(original).decode(), ttf=b64encode(ttf).decode(),
                woff2=b64encode(woff2).decode() if web else None)
    script = """
        const {designKit} = require('./toolkit/design-kit.js');
        const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
        for (const field of ['ttf', 'original', 'woff2']) {
          if (input[field]) input[field] = Buffer.from(input[field], 'base64');
        }
        const kit = designKit(input);
        if (!(kit instanceof Uint8Array)) throw Error('Expected ZIP bytes');
        require('node:assert/strict').deepEqual(kit, designKit(input));
        process.stdout.write(kit);
    """
    result = subprocess.run(["node", "-e", script], cwd=ROOT, input=json.dumps(data).encode(),
                            stdout=subprocess.PIPE, check=True)
    return result.stdout, files, original


class DesignKitTests(unittest.TestCase):
    def test_canonical_kit(self):
        for web in (True, False):
            with self.subTest(web=web):
                data, expected, original = make_kit(web, '0agß&<>"')
                with ZipFile(BytesIO(data)) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.namelist(), sorted([*expected, "README.txt", "proof.html"]))
                    for path, raw in expected.items():
                        self.assertEqual(z.read(path), raw)
                    readme, proof = z.read("README.txt"), z.read("proof.html")
                    self.assertEqual(b".woff2" in readme, web)
                    self.assertEqual(b'url("./SpringMono-Regular.woff2") format("woff2")' in readme, web)
                    self.assertEqual(b'font-family: "Spring Mono", monospace' in readme, web)
                    self.assertIn(b64encode(original), proof)
                    self.assertIn(b64encode(expected["SpringMono-Regular.ttf"]), proof)
                    self.assertNotIn(b"Synthetic private draft", data)
                    self.assertTrue(data == archive({**expected, "README.txt": readme, "proof.html": proof},
                                                    stored=True), "Noncanonical ZIP bytes")

    def test_safe_to_embed(self):
        script = (ROOT / "toolkit/design-kit.js").read_text()
        self.assertNotIn("</script", script.lower())
