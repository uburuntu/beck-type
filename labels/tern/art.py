"""Hand-drawn Tern Line vector plates."""


def bird(x, y, s=1, color="#112e47"):
    return f'<path fill="{color}" transform="translate({x} {y}) scale({s})" d="M0 2Q7 -3 15 1Q20 -6 29 -6Q19 -2 16 6Q8 1 0 2Z"/>'


def sparkle(x, y, r, c):
    return f'<path transform="translate({x} {y}) scale({r})" fill="{c}" d="M0 -1Q.07 -.07 1 0Q.07 .07 0 1Q-.07 .07 -1 0Q-.07 -.07 0 -1Z"/>'


def riffles(seed, color, y=160, n=24, width=240):
    import random

    rand = random.Random(seed)
    return (
        '<g fill="'
        + color
        + '">'
        + "".join(
            f'<rect x="{rand.randint(-8, width - 1)}" y="{rand.randrange(y, 203, 4)}" width="{rand.randint(5, 28)}" height="{rand.choice([1, 2, 2, 3])}"/>'
            for _ in range(n)
        )
        + "</g>"
    )


def boat(x, y, s, body, trim):
    return f'''<g transform="translate({x} {y}) scale({s})">
    <path d="M5 11V-5H63L79 11Z" fill="{trim}"/>
    <path d="M20 -6V-17H51L57 -6Z" fill="{trim}"/>
    <path d="M22 -17V-25H31V-17ZM41 -15H48L52 -9H41ZM31 -15H38V-9H31ZM22 -15H28V-9H22Z" fill="{body}"/>
    <path d="M0 11H85L74 23H9Z" fill="{body}"/>
    <path d="M6 19H78L74 23H9Z" fill="#eb5b3c"/>
    <path d="M37 -17V-34H39V-17" fill="{body}"/><path d="M37 -34L19 -31L37 -27Z" fill="#eb5b3c"/>
    <path d="M1 -6H67" stroke="{body}" stroke-width="2"/>
    <path d="M9 1H66" stroke="{body}" stroke-width="5" stroke-dasharray="7 4"/>
    <path d="M-11 17H4M-19 21H10" stroke="{trim}" stroke-width="2"/>
    </g>'''


def art(i):
    dark = "#112d46"
    cream = "#fff3d4"
    if i == 0:
        body = f'''<rect width="240" height="202" fill="#f5845b"/>
        <circle cx="156" cy="96" r="49" fill="#ffe58a"/>
        <path fill="#fcb47a" d="M0 58H79L60 62H0ZM170 74H240V68H190ZM138 99H231V103H112Z"/>
        {bird(25, 75, 0.7)}{bird(55, 61, 0.42)}{bird(160, 31, 0.7)}{bird(190, 46, 0.43)}
        <path fill="#b65a4e" d="M91 128L150 107L173 112L212 85L250 97V160H0Z"/>
        <path fill="#344f69" d="M110 137Q171 119 185 124L240 110V152H38Z"/>
        <path fill="#408c9d" d="M0 130H240V202H0Z"/>
        <path fill="#f7c272" d="M117 130H188L155 134H184V137H132V141H167L141 144H111L128 141H111L130 136H108Z"/>
        {riffles(27, "#77bbba", 138, 34)}
        <path fill="#233b4a" d="M20 150L56 108L99 109L113 127L130 132L140 160H0Z"/>
        <path d="M66 109L72 57H90L97 109Z" fill="{cream}"/>
        <path d="M70 76H92L94 91H68ZM72 57H90L91 65H71Z" fill="#cf3928"/>
        <path fill="{dark}" d="M67 56V52H95V56ZM71 52V38H91V52ZM68 38L81 26L94 38Z"/>
        <path fill="#ffd960" d="M74 41H80V50H74ZM82 41H88V50H82Z"/>
        <path d="M81 26V18M81 70V73M81 98V108" stroke="{dark}" stroke-width="3"/>
        <path d="M95 39L187 21L93 48Z" fill="#ffeeae" opacity=".65"/>
        <path fill="{cream}" d="M46 110V96H65V110Z"/>
        <path fill="{dark}" d="M43 97L49 89H66V97ZM51 110V101H57V110ZM0 115L44 127L87 113L109 134L72 145L127 146L116 174H0Z"/>
        {boat(163, 135, 0.65, dark, cream)}
        <path fill="#163448" d="M0 167L39 153L57 165L129 175L156 188L215 195L250 156V205H0Z"/>
        <path fill="#377577" d="M-1 196L30 173L72 195L93 182L132 204H0Z"/>'''
    elif i == 1:
        body = f'''<rect width="240" height="202" fill="#77d0cc"/>
        <circle cx="69" cy="56" r="31" fill="#ffe581"/>
        <path d="M144 55Q152 40 164 48Q175 16 201 42Q216 40 223 54Z M-2 38Q5 27 16 33Q31 13 44 39Z" fill="{cream}"/>
        {bird(100, 29, 0.56)}{bird(123, 39, 0.41)}
        <path fill="#478e8e" d="M24 123L58 103L71 106L94 90L129 108L177 73L220 99L247 89V130Z"/>
        <path fill="#245763" d="M80 130L148 112L168 98L172 99L205 72L240 76V132Z"/>
        <path fill="#ffe493" d="M0 125H168L202 118L240 121V141H0Z"/>
        <path fill="#149caa" d="M0 131H240V205H0Z"/>
        {riffles(16, "#82dfc7", 135, 46)}
        <path fill="#123248" d="M18 151L21 178H82L104 151Z"/>
        <path fill="#f25737" d="M18 151L27 166H93L104 151Z"/>
        <path fill="{cream}" d="M63 50L26 144H63ZM68 70V144H110Q97 107 68 70Z"/>
        <path fill="#ef5f3c" d="M68 70V144H81Q88 126 68 70Z"/>
        <path stroke="{dark}" stroke-width="2" d="M65 44V151"/>
        <path fill="#ea593b" d="M65 44L40 47L65 52Z"/>
        <path d="M9 171H49M63 176H124M6 180H87M86 161H112" stroke="#5abeb3" stroke-width="4"/>
        <path d="M120 205Q163 189 174 153L210 146L250 94V205Z" fill="{dark}"/>
        <g fill="none" stroke="#f56a4e" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">
        <path d="M185 196Q160 163 170 133Q170 117 154 110M168 151Q194 143 188 121M174 174Q148 174 140 151M152 168L151 143M168 135L150 127L147 115M176 129L175 109M161 114L163 103"/>
        <path d="M201 180Q225 160 221 138M214 164L205 143M222 150L231 145" stroke="#ffb34a"/>
        </g>
        <path d="M137 202Q177 188 182 173L201 181L224 160L244 166V205Z" fill="#204c59"/>'''
    else:
        sky = "#233f68"
        body = f'''<rect width="240" height="202" fill="{sky}"/>
        <circle cx="153" cy="57" r="34" fill="#ffe290"/><circle cx="165" cy="45" r="33" fill="{sky}"/>
        {"".join(sparkle(x, y, r, cream) for x, y, r in [(25, 39, 4), (46, 22, 4), (69, 74, 3), (85, 48, 6), (110, 15, 3), (157, 104, 2), (191, 29, 4), (199, 76, 5), (223, 23, 3), (227, 66, 2)])}
        <path fill="#51678c" d="M0 111L32 108L70 89L102 114L128 99L171 118L209 90L240 98V150H0Z"/>
        <path fill="#172e50" d="M0 119Q78 97 117 130L182 116L219 105L240 113V150H0Z"/>
        <path fill="#376991" d="M0 130H240V205H0Z"/>
        {riffles(6, "#5a90ae", 134, 34)}
        <path fill="#f1be62" d="M132 130H167L160 134H141V137H156V139H134V142H153V146H118L133 141H114L141 134H129Z"/>
        <path stroke="#ffcc7d" stroke-width="2" stroke-dasharray="3 6 1 11" d="M100 126H240"/>
        {boat(98, 143, 1.12, dark, cream)}
        <path d="M0 68L25 77L42 114L69 127L101 167L62 177L156 204H0Z" fill="#10263f"/>
        <path d="M0 155L52 168L74 184L116 205H0Z" fill="#1f425c"/>
        <path d="M0 75Q22 59 41 77L49 86Q66 89 82 93L60 95Q55 103 35 108L16 111L-7 106Z" fill="{cream}"/>
        <path d="M0 90Q17 81 39 101L0 111Z" fill="#60809f"/>
        <path d="M46 85L71 89L78 94L55 93Z" fill="#ffbc54"/><circle cx="37" cy="82" r="2.8" fill="{dark}"/>
        {bird(55, 50, 0.7, cream)}{bird(91, 75, 0.4, cream)}
        '''
    return f'<svg aria-hidden="true" viewBox="0 0 240 202" preserveAspectRatio="xMidYMid slice">{body}</svg>'


def sea():
    cream = "#fff4d3"
    return f"""<svg aria-hidden="true" viewBox="0 0 360 106" preserveAspectRatio="xMidYMid slice">
    <circle cx="237" cy="42" r="32" fill="#f8b943"/>
    {bird(55, 25, 0.8, cream)}{bird(35, 42, 0.5, cream)}{bird(90, 18, 0.55, cream)}
    <path d="M0 60L37 49L68 60L94 43L130 69L177 44L198 51L235 38L267 57L311 27L360 41V91H0Z" fill="#365775"/>
    <path d="M0 49L53 62L92 71L129 64L214 69L267 61L306 46L320 53L360 33V86H0Z" fill="#0d293e"/>
    <path d="M0 72H360V106H0Z" fill="#347f87"/>
    <path stroke="#85c7bb" stroke-width="2" stroke-dasharray="13 8 19 15 7 9" d="M5 76H360M18 86H320M0 97H360"/>
    <path stroke="#f3bd60" stroke-width="3" d="M209 75H262M219 79H273M209 84H251M212 91H254M227 101H242"/>
    {boat(75, 56, 1.4, "#132e45", cream)}
    </svg>"""


LOGO = """<svg aria-hidden="true" viewBox="0 0 56 45"><circle cx="22" cy="22" r="21" fill="#ef704d"/><path d="M0 13Q12 10 23 16Q38 3 56 6Q39 10 28 25L22 30L21 25Q14 17 0 13Z" fill="#122e46"/><path d="M6 29L35 29M10 34H31M13 39H19" stroke="#fff4dc" stroke-width="2"/></svg>"""
