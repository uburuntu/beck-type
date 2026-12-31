"""Verify the window captures from check.gd with Pillow."""
from pathlib import Path
from PIL import Image

for face, edges in enumerate([(380, 447), (381, 447)]):
    images = {}
    for case in ("000000", "111111", "888888", "105080", "name5", "name6", "gap"):
        for scale in (1, 2):
            path = Path("captures") / f"{scale}-{face}-{case}.png"
            frame = Image.open(path).convert("RGB")
            assert frame.size == (480 * scale, 288 * scale), path
            if scale == 1:
                images[case] = frame
            else:
                assert frame == images[case].resize(frame.size, Image.Resampling.NEAREST), path
            if case.isdecimal():
                field = frame.crop(tuple(scale * v for v in (375, 14, 460, 42)))
                xs = {x for x in range(field.width) for y in range(field.height)
                      if field.getpixel((x, y)) == (255, 205, 98)}
                assert min(xs) == (edges[0] - 375) * scale, path
                assert max(xs) == (edges[1] - 374) * scale - 1, path
                assert len({(x // scale - 3) // 12 for x in xs}) == 6, path
    name = (90, 185, 452, 207)
    assert images["name5"].crop(name) == images["name6"].crop(name)
    assert images["name5"].crop(name) != images["gap"].crop(name)
    assert len({images[s].tobytes() for s in images if s.isdecimal()}) == 4
    print(f"Face {face}: score ink x={edges}, equivalent names and exact doubling")
