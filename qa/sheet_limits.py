"""Stress the sheet reader with a deliberately repetitive contact sheet."""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic


def run(root, *args, fails=False):
    t = monotonic()
    result = subprocess.run(
        ["glyphry", *args], cwd=root, capture_output=True, check=False
    )
    print(*args[:3], round(monotonic() - t, 3), result.returncode, flush=True)
    assert bool(result.returncode) == fails, (result.stdout[:260], result.stderr[:400])
    return json.loads(result.stderr if fails else result.stdout)


def main(root):
    run(root, "init", "type", "Limits", "--outline", "--empty")
    panels = [
        f'<g data-char="{chr(0x4E00 + i)}" data-width="600"><rect x="{31 + i % 32}" y="12" width="456" height="{300 + i % 310}"/></g>'
        for i in range(513)
    ]
    # Use consecutive CJK code points for a synthetic capacity test.
    # These rectangles are not illustrations of those characters.
    panels[0] = panels[0].replace("一", "一" + "".join(map(chr, range(0x5400, 0x5440))))

    def svg(n):
        return (
            '<svg xmlns="http://www.w3.org/2000/svg">' + "".join(panels[:n]) + "</svg>"
        )

    sheet = svg(512).encode()
    data = sheet.ljust(256 * 1024, b" ")
    (root / "in.svg").write_bytes(data)
    (root / "tall.svg").write_text(svg(513))
    (root / "big.svg").write_bytes(data + b" ")
    for path, counts in [
        ("tall.svg", ["513", "512"]),
        ("big.svg", ["262145", "262144"]),
    ]:
        diagnostic = run(
            root, "sketch", "type", path, "--proof", "should-not.png", fails=True
        )
        assert all(n in diagnostic["error"] for n in counts), diagnostic
        assert not (root / "should-not.png").exists()
    for repeat in range(2):
        dest = f"test{repeat}"
        proof = run(
            root,
            "sketch",
            "type",
            "in.svg",
            "--proof",
            dest + ".png",
            "--patch",
            dest + ".json",
        )
        print(proof["status"], proof["candidate_sha256"])
        assert proof["complete"]
    assert (root / "test0.json").read_bytes() == (root / "test1.json").read_bytes()
    run(root, "sheet", "type", "test0.json", "--proof", "All.html")
    run(root, "apply", "type", "test0.json")
    run(root, "pack", "type", "Kit.html")
    run(root, "unpack", "Kit.html", "restored")
    for name in ["Limits.ttf", "outline.json", "art/sheet.svg"]:
        assert (root / "restored" / name).read_bytes() == (
            root / "type" / name
        ).read_bytes()
    manifest = json.loads((root / "restored/outline.json").read_bytes())
    assert len(manifest["drawings"]) == 512
    assert sum(map(len, manifest["drawings"])) == 576
    print(
        "512 groups, 576 mappings, 262144 bytes. Font, manifest and master identical."
    )


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        main(Path(tmp))
