"""Pair choices in thousandths of the em, grouped by script."""

import json
import sys
from pathlib import Path

pairs = {}


def fit(left, right, n):
    for l in left:
        for r in right:
            assert l + r not in pairs
            pairs[l + r] = -n


fit("T", "aeoqcsgd", 96)
fit("T", "nrumvwxyzp", 56)
fit("T", "A", 120)
fit("T", "J", 133)
fit("T", "COGQ", 26)
fit("A", "TY", 100)
fit("A", "V", 119)
fit("A", "W", 53)
fit("A", "COGQ", 19)
fit("A", "v", 75)
fit("A", "wy", 42)
fit("V", "aeoqcsgd", 54)
fit("V", "nrum", 25)
fit("V", "A", 119)
fit("W", "aeoqcsgd", 38)
fit("W", "A", 53)
fit("Y", "aeoqcsgd", 78)
fit("Y", "numr", 41)
fit("Y", "A", 100)
fit("Y", "COGQ", 35)
fit("F", "aeoqcsgd", 47)
fit("F", "A", 84)
fit("P", "A", 84)
fit("P", "aeoqcsgd", 19)
fit("L", "TY", 141)
fit("L", "V", 113)
fit("L", "W", 47)
fit("L", "COGQ", 23)
fit("KX", "aeoqcgd", 25)
fit("KX", "COGQ", 23)
fit("OGQ", "TY", 25)
fit("D", "J", 24)
fit("V", "J", 81)
fit("f", "aeoqcsgd", 15)
fit("r", "aeoqcsgd", 24)
fit("ТГ", "аезосфэ", 92)
fit("ТГ", "д", 136)
fit("ТГ", "л", 147)
fit("ТГ", "вуинкмпртхцчшщъыьюя", 50)
fit("ТГ", "АЛ", 122)
fit("ТГ", "ОСФЭ", 26)
fit("АЛ", "Т", 127)
fit("АЛ", "ОСФЭ", 19)
fit("АЛ", "т", 73)
fit("АЛ", "уч", 36)
fit("У", "аезосфэ", 66)
fit("У", "дл", 128)
fit("У", "ЛА", 123)
fit("У", "кнр", 20)
fit("У", "мя", 56)
fit("У", "ОСФЭ", 27)
fit("Р", "АЛ", 78)
fit("Р", "аосе", 18)
fit("КЖХ", "аосе", 20)
fit("КЖХ", "ОСФЭ", 19)
fit("ОСЮФЭ", "Т", 23)
fit("тг", "аоес", 25)
fit("тг", "д", 88)
fit("тг", "л", 91)
fit("ао", "т", 15)
fit("ь", "т", 61)
fit("йл", "ч", 18)
Path(sys.argv[1]).write_text(json.dumps(pairs, ensure_ascii=False, indent=2) + "\n")
