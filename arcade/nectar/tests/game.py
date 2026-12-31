"""Game data checks. Run with python3 -B tests/game.py from any directory."""

import argparse
import itertools
import sys
from math import isqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import BOOK, game_data
from src.puzzles import solve


def check(book=BOOK):
    data = game_data(book)
    counts = []
    for level in data["levels"]:
        grid = level["grid"]
        size = isqrt(len(grid))
        routes = level["routes"]
        assert len(routes) == len({tuple(r) for r in routes})
        counts.append(len(routes))
        for route in routes:
            assert len(set(route)) == len(route) == len(grid) - grid.count("#")
            assert set(route) == {i for i, char in enumerate(grid) if char != "#"}
            assert grid[route[0]] == "S" and grid[route[-1]] == "H"
            for a, b in itertools.pairwise(route):
                x, y = divmod(a, size)
                u, v = divmod(b, size)
                assert abs(x - u) + abs(y - v) == 1
            numbers = [int(grid[i]) for i in route if grid[i].isdigit()]
            assert numbers == list(range(1, len(numbers) + 1))
    for bad in [
        "S... .... .... ...H",
        "S... .2.. .... ..H.",
        "SH#S .... ##.. ..H.",
        "S.. .. ..... H...",
        "S... .X.. .... ..H.",
    ]:
        try:
            solve(bad.split())
        except ValueError:
            continue
        raise AssertionError("Accepted impossible or malformed board " + bad)
    return {"levels": len(counts), "checked": sum(counts), "routes": counts, "negative_boards": 5}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, default=BOOK)
    parser.add_argument("--original", action="store_true", help="Check shipped route counts too")
    opts = parser.parse_args()
    result = check(opts.book)
    if opts.original:
        assert result["routes"] == [4, 4, 4, 2, 12, 1, 2, 1, 1, 2, 1, 1, 1, 1, 1]
    print(result)
