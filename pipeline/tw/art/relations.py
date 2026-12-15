"""Relative distance, possession, grouping, comparison and small grammar examples."""

from .animals import portrait
from .counting import tick
from .food import apple, milk, orange
from .food import cup as mug
from .home import key, note
from .ink import (
    BLUE,
    CORAL,
    GOLD,
    INK,
    LIME,
    ORANGE,
    PLUM,
    SKY,
    SLATE,
    SNOW,
    TEAL,
    arrow,
    at,
    box,
    card,
    cloud,
    dot,
    fade,
    flip,
    heart,
    line,
    rays,
    ring,
    spark,
)
from .lettering import label
from .people import bust, head, person
from .school import backpack, book, pencil
from .sports import soccer
from .timepieces import calendar, clock, flower, grid, sun
from .voices import hand_over, team, thought, two


def point(near=True, plural=False):
    apples = "".join(at(apple(), x, 0, 0.35 if plural else 0.58) for x in ([-21, 21] if plural else [0]))
    fig = flip(at(person("boy", pose="point"), 0, 0, 0.86))
    left = at(apples, 4, 18)
    right = at(apples, 98, -10, 0.64)
    return card(
        at(fig, -89, 8)
        + left
        + right
        + line("M-11 60L123 2", SLATE, 2)
        + (arrow(4, -50, 90, 0.86) if near else arrow(98, -62, 90, 0.81)),
        "mint",
        69,
        85,
    )


def fraction(selected):
    parts = ""
    for i in range(5):
        x = (i - 2) * 51
        parts += at(apple(), x, 8, 0.39) if i in selected else fade(at(apple(), x, 8, 0.39), 0.24)
        if i in selected:
            parts += tick(x, -40, 0.3)
    return card(parts, "mint", 104, 52)


def repeat(item, times):
    out = ""
    for i in range(times):
        x = (i % 5 - 2) * 48
        y = (i // 5 - (times // 5 - 1) / 2) * 46
        out += at(item, x, y, 0.299, (-1 if i % 2 else 1) * 7)
    return out


def contrast(first, second, mark, shade="mint"):
    return card(at(first, -78, 2, 0.78) + at(second, 78, 2, 0.78) + at(mark, 0, 0), shade, 103, 68)


def sign(txt, color=TEAL):
    return box(-40, -33, 80, 66, 10, color) + label(txt, 0, 0, min(1.48, 60 / (18 * len(txt))), SNOW, 3.9)


def example(phrase, idx, length, prop):
    x = (idx + length / 2 - len(phrase) / 2) * 18
    line1 = (
        box(-116, -75, 232, 55, 10, SNOW)
        + box(x - length * 9 - 3, -64, length * 18 + 6, 34, 5, GOLD, None)
        + label(phrase, 0, -47, 1)
    )
    return card(line1 + at(prop, 0, 34, 0.61), "pool", 69, 82)


def plates():
    same = at(apple(), 0, 0, 0.94)
    fruit = at(orange(), 0, 0, 0.93)
    plus = label("+", 0, 2, 1.75, TEAL, 4)
    q = label("?", 0, 0, 1.78)
    pals = at(bust("girl"), -40, 5, 1.05, 9) + at(bust("friend"), 40, 5, 1.05, -9)
    fig = person("boy", "smile", "run")
    group = {
        "this": point(),
        "that": point(False),
        "these": point(True, True),
        "those": point(False, True),
        "here": card(
            at(person("girl", "smile", "wave"), -42, 2)
            + arrow(-104, 72, 0, 0.73)
            + ring(42, 50, 8, CORAL)
            + line("M-27 71Q24 72 42 50", INK, 2),
            "butter",
        ),
        "there": card(
            at(person("girl", pose="explain"), -79, 5, 0.87)
            + at(book(), 90, -23, 0.46)
            + arrow(85, -77, 90, 0.67)
            + line("M-36 37L39 -6", SLATE, 3),
            "mint",
            90,
        ),
        "a": example("A CAT", 0, 1, portrait("cat")),
        "the": example("THE SUN", 0, 3, sun()),
        "it": example("IT IS RED", 0, 2, apple()),
        "am": example("I AM HAPPY", 2, 2, head("boy", "laugh", True)),
        "are": example("WE ARE HERE", 3, 3, team()),
        "does": example("DOES HE RUN?", 0, 4, fig),
        "is": example("IT IS RED", 3, 2, apple()),
        "to": example("TO GO", 0, 2, fig),
        "of": example("CUP OF MILK", 4, 2, at(mug(), -64, 0, 0.74) + at(milk(), 62, 0, 0.79)),
        "do": example("DO YOU PLAY?", 0, 2, soccer()),
        "must": example("MUST STOP", 0, 4, tick(0, 0, 1.17, False)),
        "for": card(hand_over(book()) + heart(79, -62, 14), "pool", 95),
        "and": contrast(same, fruit, plus),
        "too": two(at(apple(), 0, 0, 0.36), at(apple(), 0, 0, 0.36), "smile", "smile", "peach"),
        "with": card(pals + heart(0, -60), "pool", 92),
        "same": contrast(same, same, label("=", 0, 1, 1.6, TEAL, 4)),
        "some": fraction([0, 1, 2]),
        "only": fraction([2]),
        "all": fraction(range(5)),
        "much": card(repeat(apple(), 15), "butter", 105),
        "set": card(
            at(key(), -5, -39, 0.68, -29)
            + at(key(), 5, -6, 0.68, -29)
            + at(key(), 15, 26, 0.68, -29)
            + ring(-50, 15, 41, None, SLATE, 5),
            "mint",
            84,
        ),
        "experience": card(
            at(person("boy", "laugh", "cheer"), -50, 0, 0.95)
            + at(sun(), 66, -31, 0.81)
            + at(flower(), 77, 42, 0.6),
            "pool",
            87,
        ),
        "thing": card(
            at(book(), -79, -7, 0.64, -16) + at(key(), 18, 23, 0.62, 30) + at(apple(), 81, -8, 0.73),
            "mint",
            97,
        ),
        "always": card(
            at(calendar(grid()), 0, 0)
            + line("M-49 -11H49M-49 6H49M-49 23H49M-49 40H49", TEAL, 8)
            + tick(66, 38, 0.73),
            "peach",
            82,
        ),
        "everywhere": card(
            repeat(flower(), 15) + at(flower(), -32, -27, 0.57) + at(flower(), 59, 30, 0.57), "mint", 98
        ),
        "have": card(at(person("boy", pose="read"), 0, 2) + at(book(), 0, 15, 0.44), "peach"),
        "let": two(q, tick(0, 0, 0.56), "smile", "smile", "lilac"),
        "let's": card(
            at(fig, -47, 3, 0.93, 12)
            + at(person("friend", "laugh", "run"), 48, 3, 0.93, 12)
            + arrow(105, -21, 0, 0.77),
            "mint",
            112,
        ),
        "get": card(
            at(person("friend", pose="give"), 67, 3, 0.91)
            + at(book(), -81, -9, 0.59, -7)
            + arrow(-21, -6, 0, 0.85),
            "mint",
            87,
        ),
        "come": card(at(fig, 49, -5, -0.88, -8, 0.88) + arrow(-49, 0, 180, 1.55), "pool", 79),
        "come_on": card(
            at(fig, -32, 3, 0.95, 9) + at(clock(), 67, 12, 0.68) + rays(-79, -13, 188, 0.91), "butter", 87
        ),
        "go": card(at(fig, -42, 3, 1, 9) + arrow(61, 0, 0, 1.72), "pool", 73),
        "forward": card(
            arrow(43, 0, 0, 1.66) + arrow(-17, 0, 0, 1.25, ORANGE) + arrow(-63, 0, 0, 0.89, GOLD),
            "pool",
            79,
            55,
        ),
        "but": example(
            "HOT BUT WET",
            4,
            3,
            at(sun(), -46, 2, 0.77)
            + at(cloud(0, 0, 1, SKY) + line("M-20 9l-8 17M4 9L-4 26M24 9L16 26", BLUE, 5), 63, 3, 1.34),
        ),
        "then": contrast(at(clock(8, 0), 0, 0, 0.91), at(clock(9, 0, GOLD), 0, 0, 0.91), arrow(), "butter"),
        "because": example(
            "BECAUSE",
            0,
            7,
            at(cloud(0, 0, 1.28, SKY) + line("M-20 9l-8 17M4 9L-4 26M24 9L16 26", BLUE, 5), -66, 4)
            + arrow(0, 0, 0, 0.87)
            + at(head("boy", "sad"), 72, -5, 1.1),
        ),
        "so": example("SO", 0, 2, at(sun(), -71, 3, 0.8) + arrow() + at(head("boy", "laugh"), 71, 0, 1.04)),
        "can": example("I CAN RUN", 2, 3, fig),
        "need": card(
            at(backpack(), -70, 0, 0.77) + at(pencil(), 67, 15, 0.72, -50) + arrow(0, -3, 180, 0.77),
            "butter",
            93,
        ),
        "be": contrast(at(head("boy"), 0, 0, 1), at(head("father"), 0, 0, 1.35), arrow(), "peach"),
        "very": card(at(heart(0, 0, 74), 0, 0) + rays(-91, -26, -153) + rays(92, -25, -21), "pool", 60, 82),
        "sound": card(
            at(head("girl"), -59, 3, 1.27)
            + at(note(), 88, -4, 0.93)
            + line("M36 -19Q13 0 36 19M48 -25Q19 0 48 25", BLUE, 3),
            "pool",
            96,
        ),
        "love": card(heart(0, 0, 70, CORAL, -8) + spark(-86, -23, 13) + spark(80, 25, 16), "peach"),
        "like": thought(heart(0, 0, 35), "friend", "laugh"),
        "dear": card(
            at(bust("mother", closed=True), -35, 1, 1.12, 10)
            + at(bust("girl", closed=True), 44, 17, 0.91, -15)
            + heart(20, -57, 21),
            "butter",
            80,
        ),
        "color": card(
            "".join(
                at(box(-20, -111, 40, 122, 8, c) + dot(0, -2, 6, SNOW, INK, 2), 0, 43, 1, a)
                for c, a in zip([CORAL, ORANGE, GOLD, LIME, BLUE, PLUM], [-61, -37, -13, 11, 35, 59])
            ),
            "pool",
            72,
            84,
        ),
    }
    return group
