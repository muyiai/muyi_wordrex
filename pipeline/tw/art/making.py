"""Everyday objects, making things, science and technology."""

from .clothes import coin, price_tag
from .counting import tick
from .food import apple, bread, milk
from .garden import herb, planter
from .home import box_open, key, sofa
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    COCOA,
    CORAL,
    GOLD,
    INK,
    LILAC,
    MINT,
    NAVY,
    ORANGE,
    PAPER,
    PLUM,
    ROSE,
    SAND,
    SILVER,
    SKY,
    SLATE,
    SNOW,
    TEAL,
    WOOD,
    arrow,
    at,
    box,
    card,
    dot,
    fill,
    glint,
    line,
    oval,
    path,
    rays,
    ring,
    shine,
    spark,
    star,
)
from .landscapes import sky
from .people import head, person
from .relations import contrast
from .school import pencil, ruler
from .study import bulb, paper_sheet, stack
from .travel import house, pin


def gear(x=0, y=0, s=1, color=BLUE):
    d = "".join(at(box(-10, -57, 20, 21, 3, color), 0, 0, 1, a) for a in range(0, 360, 45))
    return at(
        d + ring(0, 0, 45, color) + ring(0, 0, 22, SNOW) + ring(0, 0, 13, SLATE) + glint(-26, -20, 0.86, -55),
        x,
        y,
        s,
    )


def bricks():
    return "".join(
        box(x - 20, y - 11, 40, 22, 2, c)
        for x, y, c in [
            (-66, 43, ORANGE),
            (-22, 43, CORAL),
            (22, 43, ORANGE),
            (66, 43, CORAL),
            (-44, 17, SAND),
            (0, 17, ORANGE),
            (44, 17, SAND),
            (-22, -9, CORAL),
            (22, -9, ORANGE),
        ]
    )


def crane():
    return (
        box(-68, -61, 17, 128, 2, GOLD)
        + box(-101, -60, 173, 13, 2, GOLD)
        + path("M-90 -59L-57 -89L48 -60Z", None)
        + box(-51, -46, 31, 29, 3, SKY)
        + line("M-101 67H99M40 -47V-16M-60 -37V43", INK, 3)
        + path("M40 -20L17 -4H62Z", None)
        + box(7, -5, 67, 22, 3, CORAL)
    )


def block(color=TEAL, top=MINT):
    return (
        path("M0 -53L51 -30L0 -7L-51 -30Z", top)
        + path("M-51 -30L0 -7L51 -30V28L0 53L-51 28Z", color)
        + line("M0 -7V53")
        + fill("M2 -6L49 -27V27L2 49Z", NAVY)
        + glint(-35, -11, 1.09, 26)
    )


def barrier():
    return (
        box(-84, 0, 19, 64, 4, SLATE)
        + box(65, 0, 19, 64, 4, SLATE)
        + box(-104, -33, 208, 46, 5, PAPER)
        + "".join(at(fill("M0 -31H20L0 11H-20Z", CORAL), x, 0) for x in (-75, -24, 27, 78))
        + ring(-77, -50, 14, GOLD)
        + ring(77, -50, 14, GOLD)
        + rays(77, -65, -82, 0.76, ORANGE)
        + rays(-77, -65, -98, 0.76, ORANGE)
    )


def lightning(x=0, y=0, s=1):
    return at(path("M7 -63L-41 11H-4L-19 63L44 -14H7L28 -63Z", GOLD) + glint(-14, -13, 1.45, -55), x, y, s)


def stone():
    return (
        path("M-50 31L-62 -16L-19 -68L24 -64L53 -23L38 49L-7 68Z", LILAC)
        + path("M-62 -16L-12 -29L24 -64L53 -23L12 -7L-7 68L-22 -9Z", PLUM)
        + line("M-50 31L-22 -9M12 -7L-12 -29")
        + shine(-28, -48, -42)
        + spark(49, -51, 19, GOLD)
    )


def wood():
    return (
        path("M-56 11L46 -43Q81 -50 83 -3L-13 56Z", WOOD)
        + line("M-40 18L36 -20M-20 34L67 -7", SAND, 4)
        + oval(-38, 32, 32, 28, SAND)
        + oval(-38, 32, 18, 15, None, COCOA, 2.7)
        + oval(-38, 32, 6, 4, WOOD, None)
    )


def coat_boot():
    return (
        path("M-43 -65H29V6L78 22Q96 31 92 57H-45Z", SAND)
        + path("M-47 45L90 45Q97 47 94 62H0L-8 55L-12 63H-49Z", COCOA)
        + box(-51, -71, 86, 23, 6, WOOD)
        + line("M4 -48V7L-9 32M20 13L40 8M36 22L50 15M48 31L63 20", INK, 4)
        + line("M-32 -33V4", PAPER, 5)
        + glint(70, 32, 1, 21)
    )


def button():
    return (
        box(-82, -4, 164, 60, 15, NAVY)
        + oval(0, -4, 82, 30, SLATE)
        + box(-60, -43, 120, 52, 13, BERRY)
        + oval(0, -40, 60, 25, CORAL)
        + line("M-46 -44Q-42 -52 -19 -54", SNOW, 4)
        + glint(-43, 37, 1.4, 6)
    )


def wrap():
    return (
        box(-61, -22, 122, 91, 5, TEAL)
        + box(-68, -36, 136, 29, 6, MINT)
        + path("M-5 -34Q-57 -32 -52 -64Q-36 -94 0 -41Q44 -91 56 -63Q64 -31 8 -34Z", CORAL)
        + box(-12, -36, 24, 105, 2, GOLD)
        + ring(0, -40, 12, GOLD)
        + line("M-8 -35L-28 -11L-25 -30M12 -33L31 -14L30 -28", BERRY, 4)
    )


def basket():
    return (
        at(bread(), -12, -7, 0.83, -42)
        + at(milk(), 42, -23, 0.69, 13)
        + at(apple(), -54, -7, 0.62)
        + path("M-94 -7H94L77 62H-77Z", CORAL)
        + box(-100, -11, 200, 15, 6, ROSE)
        + line("M-48 19V46M-16 19V46M16 19V46M48 19V46", PAPER, 8)
    )


def shop():
    return (
        box(-79, -36, 158, 105, 5, PAPER)
        + box(-68, -6, 57, 75, 5, MINT)
        + box(3, -4, 62, 51, 4, SKY)
        + path("M-95 -28H95L72 -65H-72Z", PAPER)
        + "".join(
            at(box(-15, -33, 31, 18, 7, c), x, 0) for x, c in zip(range(-80, 81, 32), [CORAL, PAPER] * 3)
        )
        + line("M-36 69V-4M-8 68H89M17 26L30 11M37 26L49 13", INK, 3)
    )


def emperor():
    return (
        path("M-64 64V41L-32 21H32L64 41V64Z", GOLD)
        + at(head("father", beard=True), 0, -9, 0.92)
        + box(-35, -59, 70, 27, 3, INK)
        + box(-66, -68, 132, 12, 3, INK)
        + "".join(line(f"M{x} -56V-33", GOLD, 2.4) + dot(x, -29, 3.8, CORAL) for x in (-55, -42, 42, 55))
        + line("M-37 34L0 56L37 34", CORAL, 6)
    )


def plates():
    engine = (
        box(-42, -75, 87, 19, 4, GOLD)
        + box(-19, -55, 39, 20, 2, SLATE)
        + path("M-88 -37H57L96 -4V44H40V61H-88Z", SILVER)
        + box(-107, -29, 20, 74, 4, NAVY)
        + box(80, -24, 29, 75, 4, TEAL)
        + gear(-44, 8, 0.72, BLUE)
        + gear(23, 15, 0.52, CORAL)
        + glint(39, -22, 1.13)
    )
    structures = (
        at(block(), -43, 24, 0.81)
        + at(block(GOLD, BUTTER), 43, 24, 0.81)
        + at(block(CORAL, ROSE), 0, -36, 0.81)
    )
    city_roof = box(-78, -39, 156, 126, 2, SILVER) + box(-87, -44, 174, 17, 4, WOOD)
    city_roof += "".join(
        box(x, y, 26, 32, 3, SKY) + glint(x + 11, y + 12, 0.7, -50) for x in (-59, -14, 31) for y in (-15, 32)
    )
    city_roof += at(planter(), 40, -68, 0.39) + at(herb(), 38, -73, 0.29)
    goldbar = path("M-53 15L-44 -13H38L55 15Z", GOLD) + glint(-21, -5, 1.25)
    fire = path(
        "M-7 74Q-74 59 -46 -24Q-33 -4 -28 -2Q-6 -37 -24 -74Q32 -40 22 -10Q40 -14 40 -32Q80 35 23 71Z", CORAL
    ) + fill("M-13 70Q-47 51 -27 23L-17 36Q0 7 0 -9Q51 50 17 71Z", GOLD)
    region = path("M-90 20L-68 -45L-13 -35L31 -66L104 -26L68 38L9 25L-36 62Z", MINT)
    region += path("M-13 -35L31 -66L104 -26L39 -2L6 -11Z", CORAL) + line(
        "M39 -2L9 25L-30 -4L-90 20M-30 -4L-13 -35"
    )
    return {
        "engine": card(engine, "pool", 112, 69),
        "button": card(
            at(button(), 0, 10, 1.1) + rays(-78, -43, -135, 0.88) + rays(78, -43, -45, 0.88), "butter", 95
        ),
        "boot": card(at(coat_boot(), -9, 4, 1.06, -5), "pool", 79),
        "mineral": card(
            at(stone(), -23, -4, 1.02, -7) + at(stone(), 45, 33, 0.51, 24) + spark(-85, -58, 15), "mint", 79
        ),
        "material": card(at(wood(), -50, -6, 1.12) + at(bricks(), 53, 21, 0.89), "pool", 120),
        "structure": card(structures, "butter", 88),
        "element": card(at(structures, 0, 19, 0.9) + arrow(-74, -59, 12, 1.21), "mint", 87, 88),
        "replace": contrast(
            at(bulb().replace(GOLD, SILVER), 0, 0, 0.88) + tick(41, 23, 0.48, False), bulb(), arrow(), "lilac"
        ),
        "system": card(
            gear(-56, -6, 0.99, BLUE) + gear(33, -41, 0.68, GOLD) + gear(37, 36, 0.82, CORAL), "mint", 0
        ),
        "barrier": card(barrier(), "pool", 104, 68),
        "prevent": card(
            at(person("boy", pose="run"), -82, 0, 0.86)
            + at(barrier(), 51, -6, 0.81)
            + arrow(-20, 60, 180, 0.9),
            "butter",
            129,
        ),
        "energy": card(
            at(person("friend", "laugh", "run"), -32, 5, 0.96)
            + lightning(58, -2, 1.11)
            + line("M-129 -5H-109M-128 14H-97M-107 31H-91", TEAL, 4),
            "mint",
            96,
        ),
        "design": card(
            box(-111, -68, 222, 134, 8, NAVY)
            + at(house(), -29, -4, 0.66)
            + at(ruler(), -4, 53, 0.85, 0)
            + at(pencil(), 81, -3, 0.78, -60),
            "pool",
            0,
        ),
        "region": card(region + at(pin(), 56, -48, 0.37), "pool", 86),
        "rooftop": sky() + at(city_roof, 0, 14) + arrow(-36, -58, 90, 0.83),
        "inside": card(
            at(house(), 0, -10, 1.06)
            + box(-56, -4, 112, 67, 6, PAPER)
            + at(sofa(), 0, 36, 0.55)
            + at(head("boy"), 7, 18, 0.41),
            "mint",
            102,
        ),
        "consumer": card(
            at(person("mother", pose="give"), -48, -4, 0.95)
            + at(basket(), 35, 29, 0.7)
            + at(coin(), 98, -41, 0.37),
            "pool",
            111,
        ),
        "goods": card(basket(), "mint", 105, 66),
        "rent": card(
            at(house(), 4, -35, 0.66)
            + at(key(), 67, 34, 0.49, -15)
            + at(price_tag("$"), -72, 45, 0.50, -9)
            + arrow(-8, 41, 0, 0.68),
            "pool",
            0,
        ),
        "limited": card(
            box(-92, -32, 184, 68, 9, INK)
            + box(-81, -22, 162, 48, 4, PAPER)
            + box(-79, -19, 36, 42, 4, CORAL)
            + box(93, -13, 14, 29, 3, SLATE)
            + rays(-105, -21, -157, 1.03, CORAL),
            "peach",
            0,
        ),
        "wrap": contrast(box_open(), wrap(), arrow(), "pool"),
        "publish": contrast(paper_sheet(), at(stack(), 0, 2, 1.1), arrow(), "peach"),
        "establish": card(
            at(crane(), -49, 4, 0.91) + at(bricks(), 48, 22, 0.92) + at(pin(), 70, -38, 0.58), "pool", 115
        ),
        "dynasty": card(
            at(emperor(), 0, -10, 0.94)
            + at(emperor(), -86, 6, 0.62)
            + at(emperor(), 86, 6, 0.62)
            + line("M-101 68H103", COCOA, 4)
            + arrow(96, 68, 0, 0.7, GOLD),
            "peach",
            0,
        ),
        "destroy": contrast(
            at(house(), 0, -7, 0.84),
            at(bricks(), 0, 10, 0.81, 9)
            + at(block(), 30, -35, 0.36, -35)
            + line("M-52 -15L-26 -44M28 18L6 2", COCOA, 7),
            arrow(),
            "peach",
        ),
        "harm": contrast(
            apple(),
            at(apple().replace(CORAL, WOOD), 0, 4, 0.93, 23)
            + dot(14, 19, 16, COCOA)
            + tick(48, -23, 0.55, False),
            arrow(),
            "butter",
        ),
        "burn_up": card(
            wood() + at(fire, 0, -8, 1.03) + spark(-51, -47, 10, ORANGE) + spark(55, -35, 9, ORANGE),
            "pool",
            87,
        ),
        "burn_down": card(
            at(house(), 0, 2, 0.99) + at(fire, -33, 9, 0.91) + at(fire, 46, 28, 0.71), "peach", 96
        ),
        "fortune": card(
            at(goldbar, -42, 49, 0.95)
            + at(goldbar, 51, 49, 0.95)
            + at(goldbar, 4, 20, 1.02)
            + at(coin(), -24, -24, 0.71)
            + at(coin(), 54, -32, 0.53)
            + spark(-90, -37, 21, ORANGE),
            "mint",
            105,
        ),
        "make_one's_fortune": contrast(
            at(coin(), 0, 0, 0.49),
            at(goldbar, -9, -4) + at(goldbar, 4, 27) + spark(18, -42, 20, ORANGE),
            arrow(0, 0, -18, 1.12),
            "mint",
        ),
        "proposition": card(at(shop(), -23, -4, 1.07) + at(coin(), 70, 39, 0.65), "mint", 97),
        "priority": card(
            box(-92, -72, 184, 144, 9, PAPER)
            + box(-81, -60, 162, 39, 6, BUTTER, None)
            + star(-57, -39, 14)
            + line("M-25 -40H54", BERRY, 7)
            + line("M-25 2H54M-25 41H32", SLATE, 6)
            + ring(-58, 2, 10, None)
            + ring(-58, 41, 10, None)
            + arrow(110, -41, 180, 0.75),
            "lilac",
            0,
        ),
    }
