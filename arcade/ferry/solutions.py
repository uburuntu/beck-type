"""Enumerate non-repeating routes in ticket order, independently of the JS hint search."""

import json
from pathlib import Path


def paths(level):
    goals = level["stamps"] + "T"
    links = level["links"].split()
    ids = set(level["stops"]) | {"S", "T"}
    if len(goals) != 4 or len(set(goals)) != 4 or set(goals[:-1]) - set(level["stops"]):
        raise ValueError("Use exactly three distinct stops for ticket stamps")
    if any(len(set(e)) != 2 or len(e) != 2 or set(e) - ids for e in links):
        raise ValueError("A connection needs two different existing stops")
    if len({frozenset(e) for e in links}) != len(links):
        raise ValueError("Duplicate connection")

    def walk(path):
        stamped = "".join(x for x in path if x in goals)
        if not goals.startswith(stamped):
            return
        if path[-1] == "T":
            yield path
            return
        for edge in links:
            end = edge.replace(path[-1], "")
            if len(end) == 1 and end not in path:
                yield from walk(path + end)

    return sorted(walk("S"), key=len)


if __name__ == "__main__":
    for number, level in enumerate(json.loads(Path("src/routes.json").read_text()), 1):
        winners = paths(level)
        if not winners:
            raise ValueError(f"Trip {number} has no winning path")
        print(f"Trip {number} has {len(winners)} winning routes", *winners)
