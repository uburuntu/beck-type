"""Exhaustive route index. Built once, to let hints respect any current path."""


def solve(lines):
    size = len(lines)
    cells = "".join(lines)
    if not 4 <= size <= 6 or not all(len(row) == size for row in lines):
        raise ValueError("Expected a square meadow between four and six cells wide.")
    if set(cells) - set("SH.#123456789") or cells.count("S") != 1 or cells.count("H") != 1:
        raise ValueError("Use . for flowers, # for clover, S for one bee and H for one hive.")
    digits = "".join(sorted(c for c in cells if c.isdigit()))
    if digits != "123456789"[: len(digits)]:
        raise ValueError("Numbered flowers must run from 1 without repetition or gaps.")

    start, home = cells.index("S"), cells.index("H")
    alive = {i for i, c in enumerate(cells) if c != "#"}
    links = {
        i: {j for j in alive if abs(i % size - j % size) + abs(i // size - j // size) == 1}
        for i in alive
    }

    def walk(path, free, number):
        tail = path[-1]
        if not free:
            if home in links[tail]:
                yield path + [home]
            return
        # In the remaining path, each flower needs both an entrance and an exit.
        remaining = free | {tail, home}
        if not (free & links[home]) or any(len(links[p] & remaining) < 2 for p in free):
            return
        for step in sorted(links[tail] & free):
            target = cells[step]
            if target.isdigit() and int(target) != number:
                continue
            yield from walk(path + [step], free - {step}, number + target.isdigit())

    routes = list(walk([start], alive - {start, home}, 1))
    if not routes:
        raise ValueError("No possible flight for " + " ".join(lines))
    return routes
