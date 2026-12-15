"""Small, font-free drawing vocabulary for Wordrex's illustrated cards.

Every object has a local origin (0, 0). The visible board extends from
(-160, -100) to (160, 100). Coordinates are in half-pixels at export size.
Colors, geometry and stroke weights are shared, scenes are composed by hand.
"""

from math import cos, radians, sin

INK = "#26334b"
SNOW = "#fffefa"
PAPER = "#fff6de"
GOLD = "#ffc848"
BUTTER = "#ffe98b"
ORANGE = "#ff903d"
CORAL = "#fc675a"
BERRY = "#ce4258"
ROSE = "#ffa8af"
LILAC = "#b8a5f8"
PLUM = "#796ace"
BLUE = "#4b89ed"
SKY = "#8cdafa"
NAVY = "#374d82"
TEAL = "#209995"
MINT = "#65d6b9"
LIME = "#bfdf69"
PINE = "#318665"
SAND = "#ebad6a"
WOOD = "#ae664d"
COCOA = "#693f39"
SILVER = "#bed2dd"
SLATE = "#6d84a1"

# Pastel paper, horizon, ambient shadow and small accents.
PAPERS = {
    "pool": ("#e1f8ff", "#c7eafa", "#92c8db", "#56adcc"),
    "mint": ("#e2f9e9", "#bfeedd", "#88cebb", "#49ab9a"),
    "butter": ("#fff5cd", "#ffe8ac", "#efbe80", "#f1a149"),
    "peach": ("#ffeddf", "#ffddca", "#efa995", "#ed8873"),
    "lilac": ("#f2ebff", "#e2dbfc", "#bcabe3", "#a491d8"),
    "rose": ("#ffe9ee", "#ffd9df", "#eca6b7", "#e587a4"),
    "night": ("#313a70", "#435693", "#243152", "#91b2ee"),
}


def _style(fill, stroke, w):
    return f'fill="{fill or "none"}" stroke="{stroke or "none"}" stroke-width="{w}"'


def path(d, fill=None, stroke=INK, w=3.4):
    return f'<path d="{d}" {_style(fill, stroke, w)}/>'


def fill(d, color):
    return path(d, color, None)


def line(d, color=INK, w=3.4):
    return path(d, None, color, w)


def oval(x, y, rx, ry, color, stroke=INK, w=3.4):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" {_style(color, stroke, w)}/>'


def dot(x, y, r, color=INK, stroke=None, w=3.4):
    return oval(x, y, r, r, color, stroke, w)


def ring(x, y, r, color, stroke=INK, w=3.4):
    return dot(x, y, r, color, stroke, w)


def box(x, y, width, height, r, color, stroke=INK, w=3.4):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{r}" {_style(color, stroke, w)}/>'


def at(shape, x=0, y=0, scale=1, angle=0, sy=None):
    return (
        f'<g transform="translate({x} {y}) rotate({angle}) scale({scale} '
        f'{scale if sy is None else sy})">{shape}</g>'
    )


def fade(shape, alpha=0.5):
    return f'<g opacity="{alpha}">{shape}</g>'


def flip(shape):
    return at(shape, scale=-1, sy=1)


def star(x=0, y=0, r=14, color=GOLD, stroke=INK, w=2.8, angle=-12):
    def point(i):
        rad = radians(36 * i + angle - 90)
        size = r * (0.53 if i % 2 else 1)
        return f"{x + cos(rad) * size:.2f} {y + sin(rad) * size:.2f}"

    return path("M" + " L".join(map(point, range(10))) + " Z", color, stroke, w)


def spark(x=0, y=0, r=10, color=SNOW):
    return at(fill("M0 -12 Q1 -1 10 0 Q1 1 0 12 Q-1 1 -10 0 Q-1 -1 0 -12Z", color), x, y, r / 12)


def heart(x=0, y=0, r=14, color=CORAL, angle=0):
    return at(
        path("M0 15 C-8 8 -20 1 -14 -10 Q-8 -18 0 -9 Q8 -18 14 -10 C20 1 8 8 0 15Z", color, INK, 2.7)
        + line("M-10 -6 Q-9 -10 -6 -9", SNOW, 2.5),
        x,
        y,
        r / 15,
        angle,
    )


def glint(x, y, s=1, angle=0, color=SNOW):
    return at(line("M-8 0H1 M7 0h1", color, 3.6), x, y, s, angle)


def rays(x, y, angle=-40, s=1, color=INK):
    return at(line("M7 -7l8 -7 M10 0h12 M7 7l8 7", color, 3.5), x, y, s, angle)


def shine(x, y, angle=-30):
    return at(oval(0, 0, 7, 3.5, SNOW, None) + dot(11, 0, 1.8, SNOW), x, y, 1, angle)


def eyes(x=0, y=0, gap=19, r=4.6, closed=False):
    def eye(cx):
        if closed:
            return at(line("M-5 1 Q0 -6 5 1", INK, 3), cx, y, r / 4.6)
        return oval(cx, y, r, r * 1.2, INK, None) + dot(cx - r * 0.28, y - r * 0.4, r * 0.33, SNOW)

    return eye(x - gap) + eye(x + gap)


def smile(x=0, y=0, s=1, mood="smile"):
    d = {
        "smile": "M-8 -2 Q0 8 8 -2",
        "sad": "M-7 3 Q0 -6 7 3",
        "flat": "M-6 0H6",
        "wow": "M-4 1a4 5 0 1 1 8 0a4 5 0 1 1 -8 0",
        "laugh": "M-9 -3H9 Q8 9 0 9T-9 -3Z",
    }.get(mood, "M-8 -2 Q0 8 8 -2")
    return at(path(d, CORAL if mood in ("wow", "laugh") else None, INK, 3), x, y, s)


def cheeks(x=0, y=8, gap=28, r=7):
    return fade(oval(x - gap, y, r, r * 0.55, CORAL, None) + oval(x + gap, y, r, r * 0.55, CORAL, None), 0.44)


def leaf(x=0, y=0, angle=0, s=1, color=MINT):
    return at(
        path("M0 0Q-22 -15 0 -36Q21 -15 0 0Z", color, INK, 2.8) + line("M0 2V-20", INK, 2.2), x, y, s, angle
    )


def cloud(x, y, scale=1, color=SNOW):
    return at(
        fill("M-32 0C-45 -1 -41 -18 -26 -16C-24 -35 3 -35 7 -18Q25 -22 25 -10C42 -11 43 0 30 0Z", color),
        x,
        y,
        scale,
    )


def arrow(x=0, y=0, angle=0, size=1, color=CORAL):
    return at(
        path("M-22 -6H3V-16L24 0L3 16V6H-22Q-25 0 -22 -6Z", color, INK, 3) + line("M-16 -2H-6", SNOW, 2.4),
        x,
        y,
        size,
        angle,
    )


def paper(tone="pool", decor=True):
    top, low, _, accent = PAPERS[tone]
    base = (
        f'<defs><linearGradient id="paper" x2="0" y2="1">'
        f'<stop stop-color="{top}"/><stop offset="1" stop-color="{low}"/>'
        "</linearGradient></defs>"
    ) + box(-160, -100, 320, 200, 0, "url(#paper)", None)
    if not decor:
        return base
    halo = fade(
        path(
            "M-90 18Q-111 -27 -66 -59Q-31 -87 14 -81C61 -84 112 -47 95 12"
            "C89 54 52 75 9 79C-46 84 -80 60 -90 18Z",
            SNOW,
            None,
        ),
        0.33 if tone != "night" else 0.09,
    )
    marks = spark(-112, -33, 14) + spark(-96, -46, 6, accent) + spark(112, 24, 12) + spark(126, 12, 6, accent)
    marks += fade(
        ring(81, -64, 4, None, accent, 2.3)
        + ring(-113, 41, 3, None, accent, 2.5)
        + dot(-68, 74, 2.4, accent)
        + dot(117, -38, 2, accent),
        0.75,
    )
    for x, y in ((-151, 58), (108, -91)):
        marks += fade(
            "".join(
                dot(x + (i % 5) * 9, y + (i // 5) * 9, 1.35, accent)
                for i in range(20)
                if (i % 5) + (i // 5) < 6
            ),
            0.34,
        )
    return base + halo + marks


def card(shape, tone="pool", shadow=65, y=76):
    shade = fade(oval(0, y, shadow, 7, PAPERS[tone][2], None), 0.55) if shadow else ""
    return paper(tone) + shade + shape


def svg(scene, width=640):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-160 -100 320 200" '
        f'width="{width}" height="{width * 5 // 8}" stroke-linecap="round" stroke-linejoin="round">'
        '<defs><clipPath id="canvas"><rect x="-160" y="-100" width="320" height="200" rx="15"/>'
        "</clipPath></defs>"
        f'<g clip-path="url(#canvas)">{scene}</g></svg>'
    )
