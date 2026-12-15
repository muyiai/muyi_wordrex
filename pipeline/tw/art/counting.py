"""Numbers use countable beads. Colored speech, direction and feedback symbols."""

from .ink import (
    BERRY,
    BLUE,
    CORAL,
    GOLD,
    INK,
    NAVY,
    PLUM,
    SILVER,
    SKY,
    SLATE,
    SNOW,
    TEAL,
    arrow,
    at,
    box,
    card,
    dot,
    heart,
    line,
    paper,
    path,
    rays,
    ring,
    spark,
    star,
)
from .lettering import label
from .people import bust, person
from .school import backpack

NUMBERS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fifteen": 15,
    "eighteen": 18,
    "twenty": 20,
    "thirty": 30,
}


def tick(x=0, y=0, s=1, ok=True):
    d = "M-27 1L-7 20L28 -20" if ok else "M-20 -20L20 20M20 -20L-20 20"
    return at(ring(0, 0, 46, TEAL if ok else CORAL) + line(d, INK, 16) + line(d, SNOW, 10), x, y, s)


def talk(inside, color=SNOW):
    return (
        path(
            "M-45 -17Q-45 -34 -27 -34H25Q45 -34 45 -15V10Q45 30 22 30H-12L-29 45V30Q-45 30 -45 15Z",
            color,
            INK,
            3.5,
        )
        + inside
    )


def numeral(n):
    colors = ((BLUE, NAVY, "butter"), (BERRY, CORAL, "mint"), (PLUM, PLUM, "pool"), (TEAL, TEAL, "peach"))
    fg, edge, tone = colors[n % 4]
    shield = box(-125, -69, 111, 139, 19, edge) + box(-125, -74, 111, 137, 19, SNOW)
    big = label(n, -69, -4, 4.4 if n < 10 else 2.90, fg, 4.3)
    if not n:
        return paper(tone, False) + shield + big + ring(60, -4, 48, None, SLATE, 2.5)
    columns = 5 if n >= 10 else 3 if n >= 3 else n
    rows = (n + columns - 1) // columns
    step = min(48, 130 / max(rows, columns))
    r = step * 0.37
    strings = ""
    for i in range(n):
        x = 62 + ((i % columns) - (columns - 1) / 2) * step
        y = ((i // columns) - (rows - 1) / 2) * step
        color = (CORAL, GOLD, TEAL)[(i // 5) % 3]
        strings += ring(x, y, r, color, INK, 2.6 if n < 10 else 1.9) + dot(
            x - r * 0.27, y - r * 0.33, r * 0.24, SNOW
        )
    return paper(tone, False) + shield + big + strings


def ownership(who="boy", belong=True):
    character = at(bust(who), 58, 0, 1.05)
    thing = at(backpack(), -65, 13, 0.82)
    return card(
        thing + character + arrow(0, -10, 0, 0.83) + heart(53, -65, 11)
        if belong
        else character + arrow(9, -5, 0, 0.92) + at(bust("friend"), -63, 7, 0.88),
        "mint",
        100,
    )


def plates():
    group = {name: numeral(n) for name, n in NUMBERS.items()}
    group.update(
        {
            "no": card(at(bust("boy", "flat"), -42, 0, 1.22) + tick(56, -17, 1.18, False), "peach", 91),
            "not": card(tick(0, 0, 1.45, False), "lilac"),
            "yes": card(at(bust("girl", "smile", True), -42, 0, 1.22) + tick(56, -17, 1.18), "mint", 91),
            "ok": card(tick(0, 0, 1.4) + rays(66, -47) + spark(-76, 12, 15, GOLD), "butter"),
            "your": ownership("boy"),
            "my": card(
                at(person("girl", pose="hold"), -35) + at(backpack(), -35, 25, 0.44) + arrow(58, 18, 180),
                "lilac",
            ),
            "his": ownership("brother"),
            "her": ownership("girl"),
            "number": card(
                at(box(-32, -48, 64, 96, 10, BLUE) + label(1, 0, 0, 2.5, SNOW, 4), -61, -1, 1, -15)
                + at(box(-32, -48, 64, 96, 10, TEAL) + label(3, 0, 0, 2.5, SNOW, 4), 61, -1, 1, 15)
                + box(-34, -54, 68, 103, 10, GOLD)
                + label(2, 0, -3, 2.8, INK, 4),
                "peach",
                108,
            ),
            "telephone/phone_number": card(
                box(-122, -33, 244, 72, 15, NAVY)
                + box(-122, -39, 244, 68, 15, SNOW)
                + label("555-0147", 0, -5, 1.55, BLUE, 3.5),
                "mint",
                90,
                47,
            ),
            "first": card(
                star(-74, 0, 47, GOLD)
                + star(8, 0, 34, SILVER)
                + star(81, 0, 34, SILVER)
                + arrow(-74, -68, 90, 0.76)
                + label(1, -74, 0, 1, INK),
                "mint",
                90,
                56,
            ),
            "last": card(
                star(-81, 0, 34, SILVER)
                + star(-8, 0, 34, SILVER)
                + star(74, 0, 47, GOLD)
                + arrow(74, -68, 90, 0.76),
                "mint",
                90,
                56,
            ),
            "middle": card(
                ring(-83, 0, 32, SKY) + ring(83, 0, 32, SKY) + ring(0, 0, 37, GOLD) + arrow(0, -66, 90, 0.83),
                "mint",
                97,
                48,
            ),
            "next": card(
                ring(-76, 6, 31, SKY)
                + arrow(1, 6)
                + ring(78, 6, 38, GOLD)
                + label(1, -76, 6, 1.4)
                + label(2, 78, 6, 1.7),
                "mint",
                91,
                62,
            ),
        }
    )
    return group
