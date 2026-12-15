"""Clothing, shopping and comparisons."""

from .counting import talk
from .food import apple
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    CORAL,
    GOLD,
    INK,
    LILAC,
    MINT,
    NAVY,
    ORANGE,
    PAPER,
    PLUM,
    SAND,
    SILVER,
    SKY,
    SNOW,
    TEAL,
    WOOD,
    arrow,
    at,
    box,
    card,
    dot,
    glint,
    heart,
    line,
    path,
    rays,
    ring,
    shine,
    spark,
    star,
)
from .lettering import label
from .people import bust, person
from .school import book, pencil


def tee(color=TEAL, mark="", long=False):
    outline = (
        "M-25 -60L-61 -43L-83 43L-56 56L-40 -4V64H40V-4L56 56L83 43L61 -43L25 -60Z"
        if long
        else "M-24 -59L-53 -49L-83 -5L-55 12L-41 -7V62H41V-7L55 12L83 -5L53 -49L24 -59Z"
    )
    print_mark = label(mark, 0, 0, 1.87, SNOW, 4) if mark else star(0, -1, 24, GOLD)
    return (
        path(outline, color)
        + line("M-39 51H39", INK, 2.3)
        + path("M-25 -60Q0 -13 25 -60Z", SNOW)
        + line("M-31 -55Q0 -6 31 -55", INK, 2.5)
        + print_mark
        + line("M-64 -19L-53 -36", PAPER, 4)
    )


def pullover(jacket=False):
    base = tee(ORANGE if jacket else CORAL, " ", True)
    if jacket:
        return (
            base
            + line("M0 -38V62", INK, 4)
            + path("M-24 -60L-23 -27L0 -41L23 -27L25 -60Q0 -29 -24 -60Z", BUTTER)
            + line("M-33 21L-15 10M33 21L15 10", INK, 3.2)
            + box(-4, -29, 8, 11, 3, PAPER, INK, 2)
        )
    return (
        base
        + line(
            "M-36 -6l12 10l12 -10L0 4L12 -6L24 4L36 -6M-36 11L-24 21L-12 11L0 21L12 11L24 21L36 11", PAPER, 5
        )
        + box(-27, -69, 54, 19, 5, BERRY)
        + line("M-41 36H41", BERRY, 5)
    )


def pants(short=False):
    hem = 27 if short else 78
    return (
        path(f"M-43 -63H43L55 {hem}H11L0 -8L-11 {hem}H-55Z", BLUE)
        + box(-44, -68, 88, 17, 3, NAVY)
        + ring(0, -59, 4, GOLD, INK, 1.3)
        + line("M-45 -28Q-27 -30 -24 -50M45 -28Q27 -30 24 -50M0 -50V-22", INK, 2.3)
        + line(f"M-50 {hem - 9}H-14M14 {hem - 9}H50", SKY, 5)
    )


def skirt():
    return (
        path("M-40 -52H40L74 46Q0 75 -74 46Z", LILAC)
        + path("M-71 37Q0 62 71 37L75 47Q0 76 -75 47Z", PLUM, INK, 2.5)
        + line("M-20 -40L-37 47M20 -40L37 47M0 -40V50", PLUM, 4)
        + box(-42, -63, 84, 21, 4, PLUM)
        + ring(0, -53, 5, GOLD, INK, 2)
    )


def sock(color=CORAL):
    return (
        path("M-8 -65H47V22Q48 45 26 51L-28 68C-64 78 -74 30 -41 19L-8 7Z", color)
        + box(-13, -70, 64, 22, 6, SNOW)
        + path("M-8 -37H47V-24H-8Z", GOLD, INK, 2.3)
        + path("M-42 19Q-14 28 -26 67C-61 81 -77 34 -42 19Z", PAPER)
        + path("M47 16Q13 16 15 54Q51 49 47 16Z", PAPER, INK, 3)
    )


def shoe(color=CORAL):
    return (
        path("M-81 29Q-85 -3 -46 -5L-10 -40Q-2 -52 11 -33Q26 -9 54 -39Q70 -41 72 24Z", color)
        + path("M-80 10Q-91 17 -80 35H71Q86 32 75 14Z", SNOW)
        + line("M-75 26H64", SILVER, 3)
        + line("M-9 -29L6 -16M-20 -19L-6 -7M-31 -8L-21 0", SNOW, 5)
        + star(40, -3, 11, BUTTER, INK, 2)
    )


def hat():
    return (
        path("M-70 14Q-69 -59 -4 -59Q62 -59 62 17Z", BLUE)
        + path("M-48 14Q-56 -49 -5 -59Q31 -45 28 14Z", SKY)
        + box(-13, -65, 20, 10, 4, NAVY)
        + path("M-70 14H62Q104 23 89 44Q73 58 0 31H-61Z", NAVY)
        + star(-15, -21, 19, BUTTER)
        + glint(58, 30, 1.4, 11)
    )


def tote(color=GOLD):
    return (
        box(-32, -75, 64, 79, 29, None, INK, 11)
        + box(-32, -75, 64, 79, 29, None, SAND, 5)
        + path("M-55 -30H55L65 65H-65Z", color)
        + path("M-54 -30H-39L-44 64H-65Z", ORANGE, INK, 2.7)
        + ring(-28, -17, 4, INK)
        + ring(30, -17, 4, INK)
        + heart(6, 19, 21)
    )


def coin():
    return (
        ring(0, 4, 59, ORANGE)
        + ring(0, -3, 58, GOLD)
        + ring(0, -3, 46, BUTTER, ORANGE, 3)
        + label("$", 0, -3, 3.1, WOOD, 3.2)
        + shine(-32, -42)
    )


def price_tag(value="$"):
    return (
        path("M-90 -41H46L86 0L46 41H-90Z", GOLD)
        + ring(48, 0, 10, SNOW)
        + line("M49 0Q116 -6 93 -42Q78 -61 65 -27", WOOD, 4)
        + label(value, -21, 0, min(2.4, 94 / (18 * len(value))), INK, 3.6)
    )


def shop():
    roof = "".join(
        path(
            f"M{-88 + i * 22} -61h22l{(i - 3) * 3} 38q-12 24 -25 0Z", CORAL if i % 2 == 0 else SNOW, INK, 2.6
        )
        for i in range(8)
    )
    return (
        box(-92, -51, 184, 120, 6, BUTTER)
        + box(-68, -7, 73, 53, 3, SKY)
        + line("M-57 28L-40 9M-47 34L-30 15", SNOW, 4)
        + box(22, -5, 48, 74, 3, MINT)
        + dot(31, 39, 3)
        + box(-88, -74, 176, 16, 5, TEAL)
        + roof
        + line("M-108 70H108", INK, 4)
    )


def exchange(sale=False):
    direction = 1 if sale else -1
    return (
        at(bust("woman"), -90, 8, 0.78)
        + at(bust("boy"), 90, 8, 0.78)
        + at(tote(), 0, -41, 0.48)
        + arrow(17 * direction, 5, 0 if sale else 180, 0.73)
        + at(coin(), 0, 54, 0.42)
        + arrow(-34 * direction, 42, 180 if sale else 0, 0.55, TEAL)
    )


def plates():
    duo = at(shoe(), -30, -26, 0.93, -10) + at(shoe(), 29, 31, 0.92, -10)
    group = {
        "jacket": card(pullover(True), "mint"),
        "t-shirt": card(tee(), "butter"),
        "sweater": card(pullover(), "pool"),
        "sock": card(at(sock(), 0, 0, 1.05, 12), "mint"),
        "trousers": card(at(pants(), 0, -3), "peach"),
        "shorts": card(at(pants(True), 0, 18, 1.14), "butter"),
        "skirt": card(skirt(), "pool"),
        "shoe": card(at(shoe(), 0, 0, 1.26, 12), "mint", 86, 64),
        "pair": card(duo, "lilac", 94),
        "a_pair_of": card(at(sock(TEAL), -43, 0, 0.9, 6) + at(sock(TEAL), 37, 0, 0.9, 6), "butter", 91),
        "hat": card(at(hat(), 0, 0, 1.1, -10), "peach", 82, 67),
        "tote": card(at(tote(), 0, 0, 1.04, -8), "mint"),
        "price": card(at(price_tag("$12"), 0, 0, 1, -12), "pool"),
        "sale": card(at(price_tag("-30%"), 0, 0, 1.12, -10) + rays(-96, -39, -142, 0.83), "peach", 92),
        "how_much": card(at(price_tag("$?"), 0, 0, 1.05, 13), "mint"),
        "dollar": card(at(coin(), 0, 0, 1.12), "pool"),
        "store": card(shop(), "pool", 100),
        "clothes": card(
            at(tee(), -44, -18, 0.84, -12) + at(pants(True), 53, 25, 0.82, 12) + at(shoe(), 8, 46, 0.72),
            "peach",
            95,
        ),
        "buy": card(exchange(), "mint", 100, 86),
        "sell": card(exchange(True), "butter", 100, 86),
        "can_i_help_you": card(
            at(bust("woman"), -46, 7, 1.15)
            + at(talk(label("?", 0, 0, 1.91)), 39, -39, 0.89)
            + at(tote(), 71, 34, 0.61),
            "mint",
            92,
        ),
        "big": card(
            at(apple(), -51, -4, 1.14) + at(apple(), 68, 39, 0.44) + arrow(-106, -60, 47, 0.78), "mint", 92
        ),
        "small": card(
            at(apple(), -51, -4, 1.14) + at(apple(), 68, 39, 0.44) + arrow(73, -28, 91, 0.78), "mint", 92
        ),
        "short": card(
            at(pencil(), 0, -28, 1) + at(pencil(), -45, 28, 0.55) + arrow(52, 27, 180, 0.83), "pool", 92, 62
        ),
        "long": card(
            at(pencil(), 0, -28, 1) + at(pencil(), -45, 28, 0.55) + arrow(-1, -74, 90, 0.71), "pool", 92, 62
        ),
        "ring": card(
            ring(0, 16, 51, GOLD)
            + ring(0, 16, 37, PAPER)
            + path("M-38 -56L-21 -77H21L38 -56L0 -19Z", SKY)
            + line("M-36 -56H36M-20 -75L-13 -56L0 -23L13 -56L20 -75", INK, 2.2)
            + spark(58, -38, 15)
            + spark(-53, -67, 10),
            "lilac",
        ),
        "mr": card(at(bust("man"), 0, -8, 1.26) + at(label("MR.", 0, 0, 1.02, SNOW), 0, 54), "mint"),
        "ms": card(at(bust("aunt"), 0, -8, 1.26) + at(label("MS.", 0, 0, 1.02, SNOW), 0, 54), "butter"),
        "mrs": card(at(bust("mother"), 0, -8, 1.26) + at(label("MRS.", 0, 0, 1.02, SNOW), 0, 54), "mint"),
        "here_you_are": card(
            at(person("boy", pose="give"), -61, 1, 0.9) + at(book(), 10, -9, 0.49) + arrow(79, -5, 0, 0.9),
            "butter",
            90,
        ),
        "take": card(
            at(tote(), -72, 0, 0.84) + arrow(-1, 0, 0, 0.82) + at(person("girl", pose="hold"), 75, 0, 0.9),
            "pool",
            99,
        ),
    }
    for i, size in enumerate("sml"):
        row = "".join(
            at(tee(CORAL if j == i else SILVER, k), x, 10, 0.37 + 0.135 * j)
            for j, (k, x) in enumerate(zip("SML", [-87, -11, 82]))
        )
        group[size] = card(row + arrow([-87, -11, 82][i], -56, 90, 0.75), "mint", 104, 65)
    return group
