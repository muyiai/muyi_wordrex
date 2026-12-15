"""Time of day, clocks, calendars and ordinal positions."""

from math import cos, pi, sin

from .counting import talk
from .food import apple, cake, melon
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    CORAL,
    GOLD,
    INK,
    LIME,
    MINT,
    NAVY,
    ORANGE,
    PAPER,
    PINE,
    PLUM,
    ROSE,
    SILVER,
    SLATE,
    SNOW,
    TEAL,
    WOOD,
    arrow,
    at,
    box,
    card,
    cloud,
    dot,
    heart,
    leaf,
    line,
    oval,
    paper,
    path,
    rays,
    ring,
    shine,
    spark,
    star,
)
from .lettering import label
from .people import head, person
from .school import pencil

MONTHS = (
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)
WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
ORDINALS = {
    "ordinal_1": 1,
    "second": 2,
    "third": 3,
    "fifth": 5,
    "eighth": 8,
    "ninth": 9,
    "twelfth": 12,
    "twentieth": 20,
}


def clock(hour=10, minute=10, case=TEAL):
    a, b = pi * (hour + minute / 60) / 6, pi * minute / 30
    face = (
        ring(0, 0, 62, case)
        + ring(0, 0, 52, SNOW, INK, 3)
        + "".join(
            at(line("M0 -46V-40", INK if i % 3 == 0 else SLATE, 4 if i % 3 == 0 else 2.7), 0, 0, 1, i * 30)
            for i in range(12)
        )
    )
    return (
        face
        + line(f"M{sin(a) * 26:.2f} {-cos(a) * 26:.2f}L0 0L{sin(b) * 36:.2f} {-cos(b) * 36:.2f}", INK, 6)
        + line("M0 0L-7 30", CORAL, 2.6)
        + ring(0, 0, 5, CORAL, INK, 2)
    )


def wristwatch():
    return (
        box(-23, -84, 46, 168, 9, NAVY)
        + box(-16, -83, 32, 166, 6, BLUE, None)
        + line("M-17 -68H17M-17 68H17", NAVY, 3)
        + box(-25, -65, 50, 14, 4, SILVER)
        + box(-25, 51, 50, 14, 4, SILVER)
        + box(43, -10, 14, 20, 4, GOLD)
        + at(clock(case=GOLD), 0, 0, 0.82)
    )


def sun():
    return (
        "".join(at(line("M0 -57V-45", ORANGE, 6), 0, 0, 1, a) for a in range(0, 360, 30))
        + ring(0, 0, 35, GOLD)
        + shine(-12, -20)
    )


def moon():
    return (
        path("M10 -52A53 53 0 1 0 50 25Q-24 37 10 -52Z", BUTTER)
        + star(32, -29, 12, GOLD, INK, 2.7)
        + spark(48, -5, 10)
        + line("M-40 -3Q-42 11 -33 21", PAPER, 5)
    )


def flower(color=CORAL):
    return "".join(at(oval(0, -22, 13, 22, color, INK, 2.5), 0, 0, 1, a) for a in range(0, 360, 60)) + ring(
        0, 0, 15, GOLD, INK, 2.7
    )


def snowflake():
    return "".join(at(line("M0 0V-39M-11 -29L0 -19L11 -29", BLUE, 4.6), 0, 0, 1, i * 60) for i in range(6))


def calendar(content, color=CORAL):
    return (
        box(-65, -61, 130, 132, 12, SILVER)
        + box(-65, -65, 130, 126, 12, SNOW)
        + path("M-65 -29V-54Q-65 -65 -53 -65H53Q65 -65 65 -53V-29Z", color)
        + box(-41, -77, 12, 28, 6, SILVER, INK, 2.6)
        + box(29, -77, 12, 28, 6, SILVER, INK, 2.6)
        + content
    )


def month_card(i):
    props = [
        (snowflake(), 1),
        (heart(0, 0, 43), 1),
        (leaf(0, 22, 45, 1.8, LIME) + leaf(0, 22, -35, 1.45), 1),
        (flower(ROSE), 1.1),
        (flower(BUTTER), 1),
        (sun(), 0.88),
        (melon(), 0.75),
        (apple(), 0.7),
        (pencil(), 0.53),
        (leaf(20, 21, -42, 1.9, ORANGE), 1),
        (leaf(-14, 24, 38, 2, GOLD), 0.9),
        (snowflake(), 0.95),
    ]
    item, size = props[i - 1]
    stamp = at(item, 65, 24, size, -10 if i != 9 else -43)
    color = (BLUE, BLUE, PINE, PINE, TEAL, CORAL, CORAL, ORANGE, WOOD, WOOD, PLUM, PLUM)[i - 1]
    date = label(i, 0, 10, 2.55 if i < 10 else 2.1, color, 4.5) + line("M-24 46H24", SILVER, 3)
    return card(
        at(calendar(date, color), -30, 0, 0.98, -5) + stamp,
        ("pool", "peach", "mint", "butter")[(i - 1) % 4],
        89,
    )


def grid(selected=None, count=28):
    cells = ""
    for i in range(count):
        x = (i % 7 - 3) * 15
        y = -11 + (i // 7) * 17
        c = selected == i
        cells += ring(x, y, 6.1 if c else 4.6, CORAL if c else SILVER, BERRY if c else None, 2)
    return cells


def week_day(i):
    cells = box(-102, -29, 204, 73, 14, SNOW) + box(-100, -28, 200, 19, 8, TEAL, INK, 2.6)
    for n, ch in enumerate("MTWTFSS"):
        x = (n - 3) * 28
        if n == i:
            cells += box(x - 12, -2, 24, 38, 6, GOLD, INK, 2.5)
        cells += label(ch, x, 16, 0.95, INK if n == i else SLATE, 3)
    if i is not None:
        cells += arrow((i - 3) * 28, -57, 90, 0.85)
    else:
        cells += line("M-94 54V62H94V54", BERRY, 4) + label(7, 0, -61, 1.6, TEAL, 4)
    return card(cells, "pool", 99, 75)


def ordinal(i):
    suffix = {1: "ST", 2: "ND", 3: "RD"}.get(i, "TH")
    return card(
        at(calendar(grid(i - 1, 21)), -53, 0, 0.97, -5)
        + ring(62, -2, 58, GOLD)
        + label(str(i) + suffix, 62, -2, 1.26 if i >= 10 else 1.69, INK, 3.6),
        "mint",
        99,
    )


def light(phase, greeting=False):
    night = phase == "evening"
    sky = {"morning": "butter", "afternoon": "pool", "evening": "night"}[phase]
    x = -65 if greeting else 0
    y = 12 if phase == "morning" else -27
    scene = paper(sky, False) + at(moon() if night else sun(), x, y, 0.94)
    if night:
        scene += spark(-115, -64, 9) + spark(88, -26, 8) + star(105, -63, 8, BUTTER) + dot(-119, 5, 2, SNOW)
    else:
        scene += cloud(-111, 0, 0.83) + cloud(107, -34, 0.79)
    scene += (
        path("M-170 22Q-86 -17 1 25Q86 -14 170 16V107H-170Z", NAVY if night else MINT, INK, 2.5)
        + path("M-170 69Q-59 -3 42 59Q132 26 170 56V110H-170Z", TEAL if night else LIME, INK, 2.5)
        + line("M-112 74l-5 -7m5 7l4 -10M-42 61l-3 -7m3 7l6 -6M125 72l-6 -9m6 9l5 -7", PINE, 3)
    )
    return scene + (
        at(person("girl", "laugh", "wave"), 65, 6) + rays(4, -43, -119, 0.7, SNOW if night else INK)
        if greeting
        else ""
    )


def plates():
    group = {m: month_card(i) for i, m in enumerate(MONTHS, 1)}
    group.update({d: week_day(i) for i, d in enumerate(WEEK)})
    group.update({k: ordinal(i) for k, i in ORDINALS.items()})
    for key in ("morning", "afternoon", "evening"):
        group[key] = light(key)
        group["good_" + key] = light(key, True)
    group.update(
        {
            "day": light("afternoon") + at(clock(12, 0), 77, 41, 0.68),
            "a.m": card(at(sun(), -77, 0, 0.91) + at(clock(9, 0), 42, 0, 1.1), "butter", 106),
            "p.m": card(at(sun(), -77, -12, 0.95) + at(clock(3, 0), 42, 0, 1.1), "peach", 106),
            "clock": card(at(clock(), 0, 0, 1.15), "peach"),
            "wristwatch": card(at(wristwatch(), 0, 0, 1, -20), "pool", 53, 84),
            "time": card(at(clock(2, 30, BLUE), 0, 0, 1.16), "butter"),
            "now": card(at(clock(12, 0), -15, 0) + arrow(84, -3, 180, 0.94), "peach", 65),
            "when": card(
                at(clock(8, 20), -29, 3) + at(talk(label("?", 0, -1, 1.8)), 62, -31, 0.96, 8), "mint"
            ),
            "hour": card(
                at(clock(2, 0), -72, 0, 0.82) + arrow() + at(clock(3, 0), 72, 0, 0.82), "butter", 108, 65
            ),
            "from": card(
                at(clock(8, 0), -70, 0, 0.86) + arrow(-4, 0, 0, 0.71) + line("M22 0H109", SLATE, 4),
                "mint",
                84,
            ),
            "from_..._to": card(
                at(clock(9, 0), -78, 0, 0.84) + arrow() + at(clock(5, 0), 78, 0, 0.84), "pool", 112, 68
            ),
            "after": card(
                at(clock(9, 0), -77, 0, 0.76) + arrow() + at(clock(11, 0, GOLD), 76, 0, 0.93), "mint", 105
            ),
            "week": week_day(None),
            "month": card(calendar(grid()), "mint"),
            "schedule": card(at(calendar(grid(16)), 0, 0, 1, -8) + at(clock(), 69, 31, 0.74), "peach", 88),
            "birthday": card(
                at(calendar(heart(0, 15, 25)), -52, 0, 0.97, -8) + at(cake(), 56, 18, 0.75, 4), "lilac", 100
            ),
            "happy_birthday": card(
                at(cake(), 0, 8, 0.91)
                + at(head("girl", "laugh", True), -92, -23, 0.77, 12)
                + at(head("boy", "laugh", True), 95, -23, 0.77, -10)
                + star(73, -71, 11),
                "butter",
                103,
            ),
            "how_old": card(
                at(cake(), -36, 13, 0.91) + at(talk(label("?", 0, -1, 1.9)), 62, -28, 1.06, 8), "mint", 97
            ),
            "annual": card(
                at(calendar(label("12", 0, 13, 2)), 0, 0, 0.94)
                + line("M-80 28Q-101 -32 -69 -60M76 -30Q111 18 79 55", TEAL, 5)
                + arrow(-74, -55, -51, 0.58, TEAL)
                + arrow(80, 52, 126, 0.58, TEAL),
                "mint",
            ),
            "alarm": card(
                at(
                    clock(7, 0, CORAL)
                    + at(box(-23, -12, 46, 24, 10, GOLD), -46, -47, 1, -36)
                    + at(box(-23, -12, 46, 24, 10, GOLD), 46, -47, 1, 36)
                    + line("M-32 55L-42 71M32 55L42 71", INK, 7),
                    0,
                    0,
                    0.98,
                    -10,
                )
                + rays(80, -47)
                + rays(-79, -19, 202),
                "butter",
                72,
                79,
            ),
            "late": card(
                at(clock(8, 15, CORAL), -64, -10, 0.84)
                + at(person("boy", "anxious", "run"), 62, 4, 0.97, 10)
                + rays(-17, -63, -51, 0.85),
                "butter",
                104,
            ),
        }
    )
    return group
