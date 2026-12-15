"""Fruit, tableware and meals."""

from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    COCOA,
    CORAL,
    GOLD,
    INK,
    LIME,
    MINT,
    ORANGE,
    PAPER,
    PINE,
    ROSE,
    SAND,
    SILVER,
    SKY,
    SNOW,
    TEAL,
    WOOD,
    at,
    box,
    card,
    dot,
    fill,
    glint,
    leaf,
    line,
    oval,
    path,
    ring,
    shine,
    spark,
    star,
)


def apple():
    return (
        path("M0 -37C-35 -61 -76 -31 -55 22Q-36 72 0 55C39 74 74 13 54 -25Q33 -54 0 -37Z", CORAL)
        + fill("M-35 48Q10 69 35 16Q53 -14 35 -41C73 -25 54 68 2 53Q-12 59 -35 48Z", BERRY)
        + line("M-14 -36Q0 -29 13 -36M0 -33Q6 -51 -6 -68", COCOA, 5)
        + leaf(1, -48, 60, 1.16, LIME)
        + line("M-42 -7Q-42 -19 -31 -24", PAPER, 6)
        + dot(-42, 4, 3, SNOW)
    )


def orange():
    return (
        ring(0, 8, 59, ORANGE)
        + fill("M-48 38Q6 78 42 16Q50 -4 39 -33C77 6 39 91 -22 60Z", "#ee682b")
        + line("M-15 -44Q0 -37 14 -45M0 -42L-4 -62", COCOA, 4)
        + leaf(-3, -53, 68, 1.34, LIME)
        + line("M-44 -5Q-42 -18 -30 -26", BUTTER, 6)
        + dot(-45, 8, 3, PAPER)
        + "".join(
            dot(x, y, 2.1, "#d3682c") for x, y in [(24, 17), (12, 28), (28, 30), (16, 41), (37, 20), (0, 38)]
        )
    )


def melon():
    return (
        path("M-69 0Q-62 63 0 64Q62 63 69 0Z", PINE)
        + path("M-58 0Q-51 51 0 52Q51 51 58 0Z", CORAL, PAPER, 5)
        + "".join(
            oval(x, y, 2.4, 4, INK, None)
            for x, y in [(-32, 13), (-9, 13), (19, 12), (39, 9), (-20, 28), (6, 33), (28, 23)]
        )
    )


def strawberry():
    return (
        path("M0 -36C-35 -62 -72 -19 -45 23Q-23 66 0 66Q27 66 48 18C72 -22 35 -60 0 -36Z", CORAL)
        + fill("M-21 53Q36 50 40 -34Q69 -11 39 27Q11 80 -21 53Z", BERRY)
        + path(
            "M0 -37Q-5 -72 -12 -69Q-18 -70 -14 -46L-43 -56L-25 -38L-53 -27L-17 -25L-20 -8L4 -24L28 -11L20 -32L49 -30L24 -44L37 -59Z",
            LIME,
        )
        + "".join(
            oval(x, y, 2.5, 4.5, BUTTER, None)
            for x, y in [
                (-36, -9),
                (-30, 9),
                (-12, 6),
                (5, -6),
                (20, 6),
                (36, -2),
                (-21, 25),
                (-3, 21),
                (14, 24),
                (30, 17),
                (-6, 42),
                (9, 43),
            ]
        )
    )


def banana():
    return (
        path("M-87 4L-78 -4Q-35 32 14 0Q50 -21 50 -53L43 -68L62 -73L68 -58C97 49 -54 110 -87 4Z", GOLD)
        + fill("M-80 10Q5 78 68 -42Q65 18 0 47Q-54 67 -80 10Z", ORANGE)
        + path("M43 -68L62 -73L66 -62L48 -58Z", PINE, INK, 2.6)
        + path("M-77 -5L-88 1L-82 11L-69 -1Z", COCOA, INK, 2.5)
        + line("M-48 18Q5 34 45 -17", PAPER, 5)
        + dot(51, -27, 2.7, PAPER)
    )


def pear():
    return (
        path("M0 -54C-29 -54 -21 -30 -44 0C-75 42 -41 70 1 67C48 71 75 34 44 -1C23 -24 29 -54 0 -54Z", LIME)
        + fill("M-36 56Q28 65 36 -6C65 23 57 59 12 64Q-21 67 -36 56Z", "#8ec557")
        + line("M0 -47Q0 -63 14 -76", COCOA, 5)
        + leaf(2, -57, -70, 0.94, MINT)
        + line("M-32 4L-17 -19", SNOW, 6)
        + dot(-37, 14, 3, SNOW)
        + dot(20, 23, 2, PINE)
        + dot(30, 31, 2, PINE)
        + dot(16, 35, 2, PINE)
    )


def tomato():
    return (
        oval(0, 7, 68, 54, CORAL)
        + fill("M-52 37Q15 74 51 -26C92 28 7 87 -52 37Z", BERRY)
        + path(
            "M-3 -46L-11 -69L1 -70L7 -47L38 -56L19 -39L54 -30L14 -30L6 -13L-8 -31L-46 -29L-23 -42L-32 -55Z",
            PINE,
        )
        + shine(-41, -12, -38)
        + line("M-27 22Q-22 43 -9 50", BERRY, 3)
    )


def carrot():
    return (
        leaf(0, -32, -40, 1.4, LIME)
        + leaf(0, -32, 36, 1.5, MINT)
        + leaf(0, -31, 0, 1.35, PINE)
        + path("M-30 -29C-22 -46 23 -46 32 -27Q37 0 5 83Q0 90 -5 83Q-40 0 -30 -29Z", ORANGE)
        + fill("M18 -38Q43 -32 19 36L1 83Q21 -1 18 -38Z", "#e56337")
        + line("M-30 -6H-14M27 7H9M-18 37H-7M10 58H2", WOOD, 2.8)
        + line("M-19 -17Q-19 -27 -7 -29", PAPER, 4.5)
    )


def bread():
    return (
        path("M-53 61V-11C-88 -36 -39 -79 -8 -58C31 -80 91 -41 60 -9V54Q60 64 49 64H-46Z", WOOD)
        + path(
            "M-59 55V-8C-97 -33 -46 -82 -11 -54C36 -77 81 -25 45 -7V55Q45 65 35 65H-50Q-59 65 -59 55Z", SAND
        )
        + path(
            "M-47 46V-14C-77 -28 -39 -63 -12 -40C31 -61 58 -23 33 -14V46Q33 53 24 53H-39Q-47 53 -47 46Z",
            PAPER,
            WOOD,
            2,
        )
        + line("M-39 -22Q-33 -30 -26 -26", SNOW, 6)
        + "".join(
            dot(x, y, r, SAND)
            for x, y, r in [(-31, 32, 3), (15, -16, 3), (-20, 23, 1.8), (21, -7, 1.6), (12, 29, 2.4)]
        )
    )


def plate():
    return (
        oval(0, 7, 98, 58, SILVER)
        + oval(0, 0, 98, 58, SNOW)
        + oval(0, 0, 86, 47, None, BLUE, 3)
        + oval(0, 0, 65, 35, "#edf7ff", SILVER, 2.7)
        + line("M-43 9Q-32 23 -4 24", SNOW, 5)
    )


def egg():
    return (
        path(
            "M-43 -38C-12 -71 5 -34 34 -47C69 -58 91 -8 68 4C50 16 77 42 23 48"
            "C-35 56 -9 27 -53 29C-98 31 -84 -36 -43 -38Z",
            PAPER,
        )
        + fill("M-49 -29Q-22 -55 10 -35C71 -60 84 -21 47 6Q58 44 11 38Q-12 19 -57 19Q-90 -2 -49 -29Z", SNOW)
        + ring(0, -9, 30, ORANGE)
        + dot(-4, -13, 24, GOLD)
        + shine(-13, -24)
    )


def cake():
    return (
        oval(0, 56, 95, 21, SNOW)
        + oval(0, 54, 77, 14, SKY, BLUE, 2)
        + path("M-73 -7H73V49Q1 79 -73 49Z", SAND)
        + path("M-73 21Q0 46 73 21V34Q0 60 -73 34Z", ROSE, INK, 2.4)
        + path(
            "M-73 -9Q0 -41 73 -9V17C59 37 61 3 45 13S31 40 15 21Q5 10 -5 24Q-19 31 -25 17"
            "Q-37 2 -49 21C-60 37 -74 24 -73 -9Z",
            PAPER,
        )
        + oval(0, -9, 73, 18, ROSE)
        + at(strawberry(), 40, -24, 0.38, 18)
        + at(strawberry(), -42, -25, 0.37, -17)
        + box(-7, -59, 14, 52, 3, SKY)
        + line("M-5 -41L5 -50M-5 -24L5 -33", BLUE, 4)
        + path("M0 -62Q-19 -65 0 -91Q20 -66 0 -62Z", ORANGE, INK, 2.5)
        + dot(0, -70, 4, BUTTER)
        + spark(-45, -68, 13)
        + spark(43, -65, 10)
    )


def glass(liquid=SKY, straw=False):
    return (
        path("M-48 -53H48L37 67H-37Z", SNOW)
        + path("M-40 -24Q-19 -33 -1 -24Q19 -17 40 -25L31 60H-31Z", liquid, None)
        + line("M-40 -24Q-19 -33 -1 -24Q19 -17 40 -25", INK, 2.3)
        + box(-52, -60, 104, 11, 5, SILVER, INK, 2.7)
        + ring(7, 7, 6, None, SNOW, 2)
        + dot(20, -4, 3, SNOW)
        + ring(-3, 36, 4, None, SNOW, 2)
        + line("M-28 -10L-24 28M-22 38L-21 45", SNOW, 5)
    ) + (
        line("M9 -24L29 -76L63 -84", INK, 12)
        + line("M9 -24L29 -76L63 -84", CORAL, 6)
        + at(orange(), -49, -44, 0.46, -20)
        if straw
        else ""
    )


def cup():
    return (
        path("M50 -36Q111 -50 94 1Q88 31 46 34V18Q87 11 77 -12Q74 -21 51 -18Z", GOLD)
        + path("M-63 -47H62V8Q62 63 0 63Q-63 63 -63 8Z", GOLD)
        + fill("M-49 43Q39 70 41 -13V-44H60V8Q57 78 -34 54Z", ORANGE)
        + oval(0, -47, 62, 12, PAPER)
        + line("M-48 -25V-3", SNOW, 5)
        + star(4, 4, 25, PAPER, INK, 2.5)
    )


def milk():
    return (
        path("M-45 -43L-26 -68H34L56 -42V60L34 73H-45Z", SKY)
        + box(-26, -78, 61, 14, 2, SNOW)
        + path("M-45 -43L-26 -66H33L18 -43Z", BLUE)
        + box(-45, -43, 64, 116, 1, SNOW)
        + fill("M-43 36Q-22 13 -9 36T17 32V71H-43Z", SKY)
        + line("M19 -42L34 -65L54 -44", INK, 2.5)
        + path("M-14 -33Q-48 11 -14 17Q17 10 -14 -33Z", BLUE, INK, 2.5)
        + glint(-22, 5, 0.55, -60)
        + glint(37, -13, 0.86, -65)
    )


def bowl(color=BLUE):
    return (
        box(-35, 48, 70, 21, 6, color)
        + path("M-79 -6H79Q67 57 0 61Q-67 57 -79 -6Z", SNOW)
        + path("M-74 14Q0 41 74 14Q52 69 0 60Q-53 66 -74 14Z", color)
        + line("M-66 24Q0 52 66 24", PAPER, 3)
        + box(-84, -12, 168, 16, 8, SKY)
    )


def rice():
    return (
        path(
            "M-76 -4Q-82 -28 -58 -32Q-60 -54 -37 -52Q-20 -72 1 -61Q21 -74 39 -51Q60 -51 62 -32Q81 -28 74 -4Z",
            SNOW,
        )
        + "".join(
            at(oval(0, 0, 5, 2, SILVER, None), x, y, 1, a)
            for x, y, a in [
                (-34, -39, 23),
                (-23, -31, 50),
                (0, -48, -34),
                (36, -23, 45),
                (48, -32, -49),
                (12, -25, -21),
                (-59, -20, -23),
            ]
        )
        + bowl()
    )


def burger():
    return (
        box(-72, 27, 144, 37, 17, SAND)
        + box(-76, 10, 152, 30, 12, COCOA)
        + path("M-74 12H74L32 37L-50 17Z", GOLD)
        + box(-69, -6, 138, 21, 8, CORAL)
        + path("M-75 -13Q-93 12 -69 5Q-54 1 -48 11Q-40 18 -24 4Q-15 -6 1 6Q9 17 30 4T51 6T82 4L74 -15Z", LIME)
        + path("M-73 -11Q-72 -62 0 -62Q72 -62 73 -11Q0 -6 -73 -11Z", SAND)
        + line("M-52 -32Q-37 -50 -20 -49", BUTTER, 5)
        + "".join(
            at(oval(0, 0, 4, 2, PAPER, None), x, y, 1, a)
            for x, y, a in [(-30, -27, -25), (6, -44, 50), (46, -31, -15), (18, -23, 27), (-10, -34, 4)]
        )
    )


def ice_cream():
    return (
        path("M-42 0L0 86L42 0Z", SAND)
        + line("M-27 26L22 45M-14 54L10 65M-9 66L16 13M-23 39L-10 12", WOOD, 2.9)
        + path(
            "M-49 0Q-55 -58 0 -61Q55 -59 49 0Q59 19 34 14Q24 9 18 23Q5 39 -5 17"
            "Q-8 9 -19 14Q-40 30 -39 14Q-61 15 -49 0Z",
            ROSE,
        )
        + line("M-34 -18Q-30 -35 -14 -39", PAPER, 6)
        + ring(5, -61, 12, CORAL)
        + line("M6 -69Q3 -86 22 -87", PINE, 3)
        + dot(0, -64, 3, SNOW)
        + line("M-17 -13L-7 -16M23 -3L28 -10M9 -38L18 -32", BERRY, 4)
    )


def chicken():
    return (
        path("M20 24L55 60Q51 76 67 76Q78 77 76 66Q104 55 76 43Q68 44 65 48L33 15Z", PAPER)
        + path("M-64 2C-86 -39 -27 -81 8 -52Q44 -19 40 19Q39 44 -8 37Q-45 33 -64 2Z", WOOD)
        + fill("M-59 2Q-75 -33 -36 -50Q10 -60 25 -13Q0 42 -59 2Z", SAND)
        + line("M-45 -22Q-36 -34 -24 -33", BUTTER, 6)
        + dot(10, 9, 3, WOOD)
        + dot(16, 0, 2, WOOD)
    )


def salad():
    return (
        "".join(
            leaf(0, 5, a, 2.25, c) for a, c in [(-65, PINE), (60, LIME), (-30, MINT), (18, PINE), (36, MINT)]
        )
        + at(tomato(), -36, -22, 0.45)
        + at(egg(), 30, -20, 0.46, -15)
        + bowl(TEAL)
    )


def meal(left, right, drink):
    return (
        at(plate(), -20, 19, 0.97)
        + at(drink, 82, -26, 0.76)
        + at(left, -56, -1, 0.69, -12)
        + at(right, 24, 5, 0.65, 12)
    )


def plates():
    group = {
        k: card(shape, tone)
        for k, shape, tone in [
            ("orange_fruit", orange(), "mint"),
            ("apple", apple(), "pool"),
            ("tomato", tomato(), "butter"),
            ("banana", banana(), "pool"),
            ("pear", pear(), "lilac"),
            ("strawberry", strawberry(), "mint"),
            ("carrot", at(carrot(), 0, -2, 1.05, 40), "mint"),
            ("bread", at(bread(), 8, 0, 1, -9), "mint"),
            ("egg", at(plate(), 0, 7, 1.2) + at(egg(), 0, 3, 0.97, -12), "peach"),
            ("plate", at(plate(), 0, -2, 1.18), "mint"),
            ("cup", at(cup(), -12, 0, 1.03), "mint"),
            ("juice", glass(ORANGE, True), "mint"),
            ("water", glass() + spark(57, -58, 16), "butter"),
            ("milk", at(milk(), -3, 1, 1, -7), "peach"),
            ("cake", cake(), "mint"),
            ("rice", rice(), "peach"),
            ("hamburger", burger(), "pool"),
            ("ice-cream", at(ice_cream(), 0, 0, 1, 12), "pool"),
            ("chicken", at(chicken(), -9, -4), "mint"),
            ("salad", salad(), "peach"),
            (
                "fruit",
                at(banana(), 42, -15, 0.96, -28) + at(orange(), -47, -1, 0.87) + at(apple(), 18, 22, 0.86),
                "pool",
            ),
            ("vegetable", at(carrot(), 45, -8, 1, 30) + at(tomato(), -36, 12), "mint"),
            ("food", meal(burger(), apple(), milk()), "pool"),
            ("breakfast", meal(bread(), egg(), milk()), "butter"),
            ("lunch", meal(rice(), chicken(), glass()), "mint"),
            (
                "dinner",
                meal(salad(), rice(), glass(ORANGE, True)) + star(-99, -57, 10, BUTTER) + spark(-66, -41, 8),
                "night",
            ),
            ("slice", at(melon(), 0, -17, 1.28, -15), "mint"),
        ]
    }
    return group
