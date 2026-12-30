"""Stage a release in memory. All family checks precede any file replacement."""
import base64
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo
from io import BytesIO

from .fonts import Fault, ROOT, sha256


def archive(files, *, stored=False):
    """Sorted filenames, stable timestamps and permissions across builds."""
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_STORED if stored else ZIP_DEFLATED)
    return buffer.getvalue()


class Outputs:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.files = {}

    def add(self, name, data):
        key = Path(name)
        if key.is_absolute() or ".." in key.parts or not key.name:
            raise Fault("OUTPUT_PATH", path=str(key))
        if key in self.files:
            raise Fault("OUTPUT_COLLISION", path=str(key))
        self.files[key] = data
        return {"path": str(self.folder / key), "bytes": len(data), "sha256": sha256(data)}

    def publish(self):
        for key, data in self.files.items():
            path = self.folder / key
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file() and path.read_bytes() == data:
                continue
            with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp.write(data)
            os.replace(tmp.name, path)


class Specimen:
    """The same template receives hashed URLs online or embedded assets offline."""
    def __init__(self, outputs, family, site):
        self.outputs = outputs
        self.site = site
        self.path = Path("site") / family.route / "index.html" if site else Path(family.id + ".html")

    def asset(self, name, data):
        if not self.site:
            return base64.b64encode(data).decode()
        path = Path(name)
        key = path.with_name(f"{path.stem}-{sha256(data)[:12]}{path.suffix}")
        self.outputs.add(self.path.parent / key, data)
        return key.as_posix()

    def render(self, template, payload, *, parts=()):
        text = template.read_text(encoding="utf8")
        for item in ["assets.js", *parts]:
            source = item if isinstance(item, Path) else ROOT / "toolkit" / item
            part = source.name if isinstance(item, Path) else item
            token = f"<!--{part}-->" if part.endswith(".html") else f"/*{part}*/"
            if text.count(token) != 1:
                raise Fault("TEMPLATE_SLOT", slot=token)
            text = text.replace(token, source.read_text(encoding="utf8"))
        if text.count("/*DATA*/null") != 1:
            raise Fault("TEMPLATE_SLOT", slot="DATA")
        data = json.dumps({**payload, "site": self.site}, ensure_ascii=True,
                          separators=(",", ":")).replace("<", r"\u003c")
        return self.outputs.add(self.path, text.replace("/*DATA*/null", data).encode())
