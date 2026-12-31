"""Replace one exact local part. All work is done on copies."""

from pathlib import Path
import re
import json

drawing = (
    "M88 33"
    "C96 20 103 0 117 0C132 0 146 10 144 23C143 31 136 44 129 56"
    "L151 54C168 53 176 62 176 77C176 94 168 101 152 100L129 98"
    "C136 110 144 123 144 132C144 145 131 154 117 154C104 154 96 135 88 121"
    "C79 134 73 154 59 154C44 154 31 145 32 132C33 122 40 111 47 98"
    "L24 100C8 101 0 94 0 77C0 61 8 53 24 54L47 56"
    "C40 44 32 31 32 22C32 9 45 0 59 0C72 0 80 20 88 33Z"
)
old = Path("before.svg").read_text()


def change(key):
    new, count = re.subn(
        r'(<g id="' + key + r'"><path d=")[^"]+(".*?</g>)', r"\g<1>" + drawing + r"\g<2>", old
    )
    assert count == 1
    return new


Path("snow.svg").write_text(change("button"))
Path("check/j-conflict.svg").write_text(change("j-button"))
assert old.count('href="#button"') == 15
pages = json.load(open("report.json"))["groups"]
independent = {p["group"] for p in pages if p["independent"]}
targets = [p["group"] for p in pages if "button" in p["parts"]]
assert independent == {"j"} and not independent.intersection(targets)
assert sorted(targets) == sorted("!.:;?iЁё•…")
Path("expected.json").write_text(json.dumps(dict(redrawn=targets), ensure_ascii=False) + "\n")
