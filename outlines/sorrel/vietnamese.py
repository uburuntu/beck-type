"""Held-out name and dish labels, set in mixed case and as display capitals."""

import argparse
import sys
from pathlib import Path

NAMES = [
    "Bích Hằng",
    "Cẩm Tú",
    "Diễm Quỳnh",
    "Đức Thịnh",
    "Hải Yến",
    "Hồng Vân",
    "Huỳnh Như",
    "Hữu Phước",
    "Khánh Linh",
    "Mai Chi",
    "Minh Tuấn",
    "Mỹ Duyên",
    "Ngọc Ánh",
    "Nhật Hạ",
    "Phương Thảo",
    "Quốc Bảo",
    "Thanh Trúc",
    "Thùy Dương",
    "Vũ Huy",
    "Xuân Lộc",
]
DISHES = [
    "Bánh bột lọc",
    "Bún chả",
    "Bánh xèo",
    "Cơm tấm",
    "Gỏi cuốn",
    "Chè đậu đen",
    "Chả giò",
    "Bún riêu",
    "Bánh ướt",
    "Đậu hũ",
    "Hủ tiếu",
    "Mì Quảng",
    "Cá kho tộ",
    "Gà nướng",
    "Cà phê sữa",
    "Cháo lòng",
    "Bún bò Huế",
    "Thịt kho trứng",
    "Dưa chua",
    "Trứng hấp",
    "Canh chua",
    "Chè bưởi",
    "Bánh cuốn",
    "Phở gà",
    "Xôi gấc",
]


def labels():
    cards = [f"{name} / {dish}" for name in NAMES for dish in DISHES]
    cards += [s.upper() for s in cards]
    assert len(set(cards)) == 1000
    return cards


def trial(font, root, *, control="AΩЖ@"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editions/languages"))
    from study import read, run

    root.mkdir(parents=True)
    read(root, run, collections={"vi": labels()}, path=font, px=17, control=control)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--control", default="AΩЖ@", help="text requiring fallback")
    args = parser.parse_args()
    trial(args.font, args.destination, control=args.control)
