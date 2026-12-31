"""Snowfields and leaded windows above a rosewood counter. Local vector art."""

from random import Random

r = Random(91)


def rr(lo, hi):
    return r.randrange(lo, hi)


def trees(y, height, color, seed):
    series = []
    for i in range(0, 1610, seed):
        h = rr(height // 2, height)
        x = i + rr(-15, 15)
        series.append(
            f'<use href="#pine" transform="translate({x} {y}) scale({h * 0.01:.2f})" fill="{color}"/>'
        )
    return "".join(series)


def scenery():
    r.seed(91)
    art = """<svg class="night" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <defs>
      <linearGradient id="night" x2="0" y2="1">
        <stop stop-color="#142748"/><stop offset=".41" stop-color="#3d869b"/><stop offset=".68" stop-color="#fac19f"/>
      </linearGradient>
      <linearGradient id="snow" x2="0" y2="1"><stop stop-color="#bef5ec"/><stop offset="1" stop-color="#669eb0"/></linearGradient>
      <radialGradient id="star"><stop stop-color="#fffab7" stop-opacity=".88"/><stop offset="1" stop-color="#ffbf80" stop-opacity="0"/></radialGradient>
      <linearGradient id="bulb" x2=".3" y2="1"><stop stop-color="#fffbcf"/><stop offset=".6" stop-color="#ffd386"/><stop offset="1" stop-color="#fb8b55"/></linearGradient>
      <linearGradient id="house" x2="0" y2="1"><stop stop-color="#b35541"/><stop offset="1" stop-color="#472732"/></linearGradient>
      <path id="pine" d="M0 -100 Q-3 -82 -13 -70 L-9 -71 Q-12 -60 -20 -47 L-13 -49 Q-17 -37 -25 -28 L-17 -30 Q-23 -17 -31 -11 L-5 -13 L-5 0 H5 V-13 L31 -11 Q23 -17 17 -30 L25 -28 Q17 -37 13 -49 L20 -47 Q12 -60 9 -71 L13 -70 Q3 -82 0 -100Z"/>
      <g id="cabin">
        <path fill="url(#house)" d="M-48 7 V-54 L0 -109 L48 -54 V7Z"/>
        <path fill="#5d3340" d="M23 -65 V-117 H35 V-55Z"/>
        <path stroke="#212e49" stroke-width="14" stroke-linejoin="round" fill="none" d="M-56 -49 L0 -110 L56 -49"/>
        <path stroke="#d7fcfa" stroke-linecap="round" stroke-width="13" stroke-linejoin="round" fill="none" d="M-56 -56 L0 -117 L56 -56 M19 -119H39"/>
        <path fill="url(#bulb)" d="M-34 -42H-15V-12H-34Z M14 -42H33V-12H14Z"/>
        <circle fill="url(#bulb)" cy="-70" r="9"/>
        <path stroke="#743e40" stroke-width="2" d="M-25 -43V-11 M24 -43V-11 M-35 -28H-14 M13 -28H34"/>
        <circle fill="url(#star)" cx="-25" cy="-26" r="32" opacity=".47"/><circle fill="url(#star)" cx="25" cy="-26" r="32" opacity=".47"/>
        <path d="M33 -132C-4 -164 90 -191 43 -225" fill="none" stroke="#f6e7df" opacity=".17" stroke-linecap="round" stroke-width="14"/>
      </g>
      <path id="flake" d="M0 -11V11 M-9 -5L9 5 M-9 5L9 -5" stroke="#dafffc" stroke-width="2.6" stroke-linecap="round"/>
    </defs>
    <rect width="1600" height="900" fill="url(#night)"/>
    <path fill="#347489" d="M0 295Q140 355 288 265T665 270T1070 296T1524 230L1600 279V570H0Z"/>
    <path fill="#285379" d="M0 295Q120 230 280 350T680 320T1140 345T1600 341V600H0Z"/>
    <path fill="none" stroke="#9cdee3" stroke-width="4" d="M0 308Q120 241 280 362 M1390 334Q1500 273 1600 352"/>"""
    art += '<path d="M0 418H1600V535H0Z" fill="#263f60"/>'
    art += trees(444, 134, "#263f60", 19)
    art += '<path fill="url(#snow)" d="M0 402Q180 476 370 425T930 445T1600 394V646H0Z"/>'
    for x, y, s in [(222, 460, 0.72), (320, 451, 0.49), (1400, 456, 0.59), (1320, 458, 0.75)]:
        art += f'<use href="#cabin" transform="translate({x} {y}) scale({s})"/>'
    art += '<path fill="url(#snow)" d="M0 510Q198 435 350 470H1220Q1410 438 1600 478V680H0Z"/>'
    art += '<path d="M0 570H1600V624H0Z" fill="#223354"/>'
    art += trees(595, 126, "#223354", 25)
    for x, h in [(12, 3.5), (93, 2.4), (130, 1.9), (1448, 2.1), (1510, 3), (1590, 2.3)]:
        art += f'<use href="#pine" transform="translate({x} 590) scale({h})" fill="#172c48"/>'
    for i in range(492):
        art += f'<circle cx="{rr(0, 1600)}" cy="{rr(0, 620)}" r="{rr(4, 28) / 10}" fill="#fffdec" opacity="{rr(32, 96) / 100}"/>'
    for x, y, z in [
        (92, 158, 1),
        (274, 293, 0.9),
        (170, 251, 0.66),
        (1394, 232, 1.11),
        (1481, 282, 0.84),
        (1276, 170, 0.88),
        (237, 522, 1.04),
        (1450, 365, 0.6),
        (1584, 93, 0.92),
        (435, 146, 0.93),
        (886, 64, 0.67),
    ]:
        art += f'<use href="#flake" transform="translate({x} {y}) scale({z}) rotate(14)"/>'
    art += '<path d="M-40 22Q400 211 796 -20Q1260 209 1640 8" fill="none" stroke="#13223b" stroke-width="7"/>'
    for start, c1, c2, end, top, base, far in [
        (-40, 400, 400, 796, 22, 211, -20),
        (796, 1260, 1260, 1640, -20, 209, 8),
    ]:
        for i in range(12):
            t = (i + 0.25) / 12
            x = round(start * (1 - t) ** 2 + 2 * c1 * (1 - t) * t + end * t * t)
            y = round(top * (1 - t) ** 2 + 2 * base * (1 - t) * t + far * t * t)
            art += f"""<g transform="translate({x} {y})">
            <circle cy="23" r="47" fill="url(#star)" opacity=".64"/>
            <rect x="-5" y="0" width="10" height="17" fill="#182743" rx="3"/>
            <ellipse cy="23" rx="7" ry="11" fill="url(#bulb)"/>
            <ellipse cx="-2" cy="21" rx="2.4" ry="5.5" fill="#fffbea"/></g>"""
    art += "</svg>"
    return art
