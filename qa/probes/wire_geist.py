"""Standalone generator from Wire Geist. The function below is unchanged.

Source: https://github.com/ericclemmons/wire-geist/blob/fc4b5001eb183da17d696d9e82fa7839a86e8d9d/tests/ascii_test.py#L350-L408
License: https://github.com/ericclemmons/wire-geist/blob/fc4b5001eb183da17d696d9e82fa7839a86e8d9d/LICENSE
Only the Python generator is included. No Wire Geist fonts are bundled.

MIT License

Copyright (c) 2026 Eric Clemmons

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

The fonts in fonts/, public/fonts/ and src/base/ are not covered by this
license. They are under the SIL Open Font License 1.1, see OFL.txt.
"""


def random_line(rng):
    """Lines that are drawings, or nearly, put together from parts of them. Many get a few wrong letters on top."""
    def word():
        return rng.choice(["a", "v", "V", "x", "client", "D1", "a b", "non-empty", "--flag", "C++", "x - y", "(A)", "save", "0", "->", "a:b", "e.g.", "", "a | b", "v 2", "^"])

    def cell():
        return " " * rng.choice([0, 1, 1, 1, 2, 2, 3, 6]) + word() + " " * rng.choice([0, 1, 1, 1, 2, 2, 3, 6])

    def join():
        many = rng.choice([1, 1, 2, 3, 4, 8])
        body = rng.choice(["-", "-", "-", "-", "=", " ", " ", " "]) * many
        if rng.random() < 0.2:
            body += rng.choice(["(A)", "+", "v", "*", " text ", "|", ".", "o"]) + "-" * rng.randint(1, 4)
        return rng.choice(["", "", "<", ">", " ", "<"]) + body + rng.choice(["", ">", ">", "<", " ", "v"])

    def corner():
        return rng.choice("++++++|.'`,/\\*")

    def edge():
        return "".join(corner() + rng.choice("---=") * rng.choice([1, 1, 2, 3, 7]) + rng.choice(["", "", "v", "^", " len ", "+"]) for _ in range(rng.randint(1, 4))) + rng.choice(["", "-", "+", "+", "+", "|", "'"])

    def ruler():
        return "+" + "-+" * rng.randint(1, 9)

    def rail():
        return "".join(rng.choice(["| ", "| ", "|/", "|\\", " /", " \\", "/ ", "\\ ", "|_", "  ", "/", "\\", "_"]) for _ in range(rng.randint(0, 7)))

    def graph():
        dot = rng.choice(["* ", "* ", "*   ", "*-.  ", "*---.   ", "* | ", "* \\ ", ""])
        what = rng.choice(["1234abc", "deadbeef fix", "commit 0123456789abcdef", "Author: Ada", " Date: now", "  Merge: 1 2", "    text - x", "7654321 a | b", "", ""])
        return rail() + dot + what

    def branch():
        return "|   " * rng.randint(0, 3) + rng.choice(["|", "`", "+", "\\", "'"]) + "-" * rng.randint(0, 4) + rng.choice(["", " ", ">", "> "]) + rng.choice(["a.ts", "b", "c | d", "-- e", ""])

    def lonely():
        return "".join(rng.choice(["|", "|", "|", "v", "V", "^", ":", "/", "\\", "+"]) + " " * rng.choice([1, 1, 2, 3, 5]) for _ in range(rng.randint(1, 5)))

    def box():
        return "|" + "|".join(cell() for _ in range(rng.choice([1, 1, 1, 2, 3]))) + "|"

    def mixed():
        return "".join(rng.choice([box, box, join, join, edge, cell, corner, lonely])() for _ in range(rng.randint(1, 6)))

    def boxes_():
        return join().join([box(), box()]) if rng.random() < 0.7 else box() + join() + edge()

    line = rng.choice([edge, edge, ruler, graph, graph, graph, branch, branch, lonely, box, boxes_, boxes_, boxes_, mixed, mixed, mixed])()
    line = rng.choice(["", "", "", " ", "   ", "      ", "// ", " * ", "# ", "    // ", "-- "]) + line + rng.choice(["", "", "", " ", "   ", " text", "  <- text", " " + line])
    if rng.random() < 0.3:
        for _ in range(rng.randint(1, 3)):
            at = rng.randrange(len(line) + 1)
            line = line[:at] + rng.choice(" |+-=<>v^.,'`/\\*_:ab─│") + line[at + rng.randint(0, 1):]
    if rng.random() < 0.1:
        line = line.replace("-", "─").replace("|", "│")
    if rng.random() < 0.1:
        line = line.replace(" ", "\u00a0")
    return line[:150]
