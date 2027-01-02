"""A second round on new labels with genuine polytonic Greek mark stacks."""

import json
import sys
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from names import CARDS, cards
from readers import read, shape

HERE = Path(__file__).resolve().parent
# Synthetic pairings of glossary entries, name fragments and kitchen labels.
# No linguistic relationship between the two entries of a label is implied.
PAIRS = {
    "sa": (
        "maṇi guṇa gaṇa vṛkṣa tṛṇa vṛṣa kṣetra pṛthu dṛṣṭi kṛti",
        "mitra jana jala phala dina nara vana gaja pada mukha kara rasa sukha sati deva dharma mantra karma yoga satya puṇya hṛd vasu guru loka",
    ),
    "ru": (
        "О́льга А́нна Ири́на Пётр Семён Серге́й Артём Ди́на Ма́рия Алёна",
        "Калу́га Тамбо́в Ку́рск Орёл Тюме́нь А́страхань На́льчик Ива́ново Пе́рмь Сара́тов Ке́мерово Смо́ленск Вла́димир Кострома́ Ту́ла Ры́бинск Ки́ров Сама́ра Тобо́льск Яку́тск Каза́нь О́мск За́греб Во́логда Вы́борг",
    ),
    "el": (
        "ἆρα ἦν ἧπαρ ὧρα ἶρις ἶσος ὧν ὦτα ἧς ἦλθον",
        "ἀνήρ ἀρχή ἀγορά ἀλήθεια ἀρετή ἡμέρα ὁδός ὀξύς ὁράω ἐγώ ἀγρός ἱππεύς ἱερός ὀδούς ἀδελφός ἀριθμός ἀήρ ἑπτά ὁμός ὑπό ἑστία ἀγαθός ἑκατόν ὑπέρ ὀρθός",
    ),
    "vi": (
        "Hà Lê Lý Mai Đào Lâm Dương Cao Lưu Bạch",
        "Bảo Châu Đạt Dũng Giang Hải Hiền Hoà Huy Khanh Lộc Long Mai My Ngọc Phúc Quỳnh Quang Tân Thanh Thiện Thư Tú Vân Vũ",
    ),
}


def cases():
    previous = {s for lang in CARDS for s in cards(lang)}
    result = {}
    for lang, (left, right) in PAIRS.items():
        strings = [f"{a} / {b}" for a in left.split() for b in right.split()]
        assert len(set(strings)) == 250 and not previous.intersection(strings)
        result[lang] = strings
    return result


def run_trial(base, root, run):
    root.mkdir()
    final = root / "final"
    run("unpack", base / "accented.html", final)
    before = root / "old.svg"
    run("redraw", final, "--sheet", before)
    after = root / "polytonic.svg"
    panels = (HERE / "breathings.svg.inc").read_text()
    after.write_text(before.read_text().replace("</svg>", panels + "</svg>"))
    draw = root / "addition.json"
    draw.write_text(
        json.dumps(run("propose", final, "--sheet", after, "--from", before))
    )
    patch = root / "attach.json"
    patch.write_text(
        json.dumps(run("attach", final, HERE / "breathings.json", "--review", draw))
    )
    sketch = run(
        "sketch",
        final,
        "--review",
        patch,
        "--samples",
        HERE / "breathing-samples.json",
        "--sizes",
        "20,42,80",
        "--proof",
        root / "Reading.png",
    )
    assert sketch["samples"]["complete"]
    assert run("apply", final, patch)["sha256"] == sketch["sha256"]
    path = final / "Crema.ttf"
    font = hb.Font(hb.Face(path.read_bytes()))
    for c in "ἶἷἆἇὦὧ":
        actual = shape(font, c, "el")
        assert len(actual) == 3 and actual == shape(font, normalize("NFD", c), "el")
        for tag in ("mark", "mkmk"):
            assert actual != shape(font, c, "el", {tag: False})
    comparison = run("compare", base / "accented/Crema.ttf", path)
    assert comparison["unchanged"] == 284 and set(
        comparison["changes"]["added"]
    ) == set("\u0313\u0314\u0342")
    kit = root / "Polytonic.html"
    run("pack", final, kit)
    run("unpack", kit, root / "restored")
    assert path.read_bytes() == (root / "restored/Crema.ttf").read_bytes()
    read(root, run, collections=cases())
    evidence = run(
        "distinguish",
        path,
        "--samples",
        HERE / "nearby.json",
        "--sizes",
        "17,20,32,42",
        "--proof",
        root / "Signs.html",
    )
    assert evidence["checked"] == 14
    for pair in evidence["pairs"]:
        for reading in pair["readings"]:
            assert all(
                phase["identical"] == (pair["pair"] == 14)
                for phase in reading["phases"]
            )
    (root / "signs.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    from replay import run

    run_trial(Path(sys.argv[1]), Path(sys.argv[2]), run)
