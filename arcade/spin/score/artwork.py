# Small pixel artwork for the Spin Star proof. All positions on a 320 x 150 stage.
import random


def rect(x, y, w, h, c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'


def pixel_art():
    rng = random.Random(7)
    rand = rng.randint
    scene = [
        """<svg aria-hidden="true" viewBox="0 0 320 150" preserveAspectRatio="none" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
    <defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#1c164b"/><stop offset=".5" stop-color="#372783"/><stop offset=".8" stop-color="#8348c0"/><stop offset="1" stop-color="#fd7b92"/></linearGradient></defs>""",
        rect(0, 0, 320, 150, "url(#sky)"),
    ]

    def paint(x, y, w, h, c):
        scene.append(rect(x, y, w, h, c))

    for _ in range(142):
        x, y = rand(0, 320), rand(0, 110)
        if 18 < x < 218 and 12 < y < 91:
            continue
        paint(x, y, 1, 1, rng.choice(["#bf9ffc", "#7274cc", "#aca6ef", "#f9deff"]))
    # Stepped striped disc
    for dy in range(-41, 42):
        if dy in [8, 13, 14, 19, 20, 21, 27, 28, 29, 30, 36, 37, 38, 39, 40]:
            continue
        half = int((41**2 - dy**2) ** 0.5)
        paint(260 - half, 68 + dy, half * 2, 1, "#ff7598" if dy < 6 else "#f658aa")
    # Three layers of low-lit factories, antennas and trains
    for max_height, roof, window in [
        (46, "#583699", "#a265c8"),
        (34, "#39276e", "#9260bc"),
        (22, "#1c1849", "#734695"),
    ]:
        x = -7
        while x < 320:
            width, height = rand(7, 20), rand(8, max_height)
            y = 150 - height
            paint(x, y, width, height, roof)
            if rand(0, 1):
                paint(x + 3, y - 3, width - 6, 3, roof)
            if rand(0, 4) == 0:
                paint(x + 4, y - 10, 1, 10, roof)
                paint(x + 4, y - 11, 1, 1, "#ffbda1")
            for wx in range(x + 2, x + width - 2, 4):
                for wy in range(y + 2, 151, 4):
                    if rand(0, 3) == 0:
                        paint(
                            wx, wy, 2, 2, rng.choice([window, window, window, "#ffa49b", "#fa81ba"])
                        )
            x += width + rand(0, 2)
    for x, y in [
        (9, 11),
        (128, 6),
        (210, 59),
        (207, 90),
        (224, 25),
        (302, 21),
        (300, 63),
        (218, 78),
        (98, 103),
        (15, 104),
        (285, 106),
        (171, 99),
        (281, 11),
    ]:
        color = "#fffbab" if y % 2 else "#80fbf7"
        paint(x - 2, y, 5, 1, color)
        paint(x, y - 2, 1, 5, color)
        if y % 2:
            paint(x - 1, y - 1, 3, 3, color)
        paint(x, y, 1, 1, "#fff")
    scene.append("</svg>")
    return "".join(scene)


def mascot():
    # A flying orange cat. Palette is shared with the score and the skyline.
    art = [
        '<svg aria-hidden="true" viewBox="0 0 54 56" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">'
    ]

    def r(x, y, w, h, c):
        art.append(rect(x, y, w, h, c))

    def path(d, c):
        art.append(f'<path d="{d}" fill="{c}"/>')

    k = "#171333"
    d = "#db5959"
    a = "#ff9b4b"
    y = "#ffdd71"
    w = "#fff5c6"
    p = "#ff7880"
    t = "#33edca"
    m = "#169bae"
    # Crown
    path("M21 10V2H25V4H27V2H29V0H33V2H35V4H37V2H41V10H39V13H23V10Z", k)
    path("M23 9V4H24V6H27V7H28V5H30V2H32V5H34V7H35V6H38V4H39V9H37V11H25V9Z", y)
    r(25, 10, 12, 1, a)
    r(30, 7, 2, 2, p)
    # Tail with white tip
    path("M14 41H6V39H3V36H1V26H3V24H10V26H12V32H18V38H14Z", k)
    path("M14 39H7V37H5V35H3V27H4V26H9V27H10V34H16V38H14Z", a)
    r(4, 26, 5, 4, w)
    r(3, 27, 7, 2, w)
    r(5, 32, 5, 2, d)
    # Body and feet
    path(
        "M16 31H42V35H44V42H41V46H38V49H35V53H26V51H24V49H21V52H12V50H10V47H12V44H14V41H12V36H16Z",
        k,
    )
    path(
        "M18 33H40V37H42V40H39V44H36V47H33V51H28V49H26V47H19V50H14V49H12V48H14V45H16V39H14V38H18Z",
        a,
    )
    r(28, 39, 9, 5, w)
    r(31, 44, 4, 3, w)
    r(30, 47, 3, 2, w)
    r(28, 49, 5, 2, w)
    r(13, 47, 6, 3, w)
    r(19, 42, 4, 2, d)
    # Outstretched paw
    path("M40 33H44V31H50V33H52V39H50V41H42V43H38V37H40Z", k)
    r(41, 36, 7, 3, a)
    r(45, 33, 4, 6, w)
    r(48, 34, 2, 4, w)
    # Streaming scarf
    path("M18 32H44V37H41V39H18V37H13V39H8V37H4V35H0V31H10V29H14V30H18Z", k)
    path("M18 34H42V36H39V37H19V35H12V37H9V35H6V34H2V33H12V31H14V32H18Z", t)
    r(26, 36, 11, 1, m)
    # Ears and cheeks
    path(
        "M13 16V8H18V10H21V12H24V14H37V12H40V10H43V8H48V19H50V29H48V32H45V34H40V36H21V34H16V32H13V30H11V20H13Z",
        k,
    )
    path(
        "M15 18V10H17V12H20V14H23V16H38V14H41V12H44V10H46V20H48V28H46V30H43V32H39V34H22V32H17V30H15V28H13V21H15Z",
        a,
    )
    path("M17 19V13H18V14H20V16H22V17H19V19Z", p)
    path("M44 19V13H43V14H41V16H39V17H42V19Z", p)
    r(27, 16, 2, 3, d)
    r(31, 16, 2, 5, d)
    r(35, 16, 2, 3, d)
    r(13, 22, 5, 2, d)
    r(14, 26, 3, 2, d)
    r(46, 21, 2, 2, d)
    path("M18 30V28H23V27H29V25H38V27H45V30H43V32H39V34H22V32H20V30Z", w)
    # Black eyes with shine
    for x in [23, 39]:
        r(x, 21, 4, 6, k)
        r(x, 20, 3, 1, k)
        r(x + 2, 21, 1, 2, w)
    r(19, 27, 4, 2, p)
    r(43, 27, 4, 2, p)
    r(31, 25, 4, 1, k)
    r(32, 26, 2, 2, k)
    r(30, 28, 2, 1, k)
    r(34, 28, 2, 1, k)
    r(29, 27, 1, 1, k)
    r(36, 27, 1, 1, k)
    # Tiny raised paw
    path("M18 39H21V37H27V39H29V44H27V46H20V44H18Z", k)
    r(20, 40, 7, 4, w)
    r(22, 39, 4, 1, w)
    r(23, 41, 1, 2, a)
    art.append("</svg>")
    return "".join(art)
