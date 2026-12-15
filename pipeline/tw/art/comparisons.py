"""Concrete examples for comparisons, selection, numbers and differences."""

from .animals import butterfly
from .clothes import hat, shoe, sock, tee
from .counting import tick
from .everyday import flag, mic
from .food import apple, banana, pear, strawberry
from .home import box_open
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    CORAL,
    GOLD,
    INK,
    LILAC,
    MINT,
    ORANGE,
    PAPER,
    PINE,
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
    heart,
    line,
    path,
    rays,
    ring,
    spark,
    star,
)
from .lettering import label
from .making import block, lightning
from .people import bust, person
from .school import book, crayon, pencil
from .sports import basketball, soccer
from .study import bulb, globe, lens, paper_sheet, test_form
from .timepieces import calendar, flower, grid


def row(items, s=0.48, y=0):
    return "".join(at(k, (i - (len(items) - 1) / 2) * 79, y, s) for i, k in enumerate(items))


def floret_row(mark):
    return row([flower(ROSE), flower(mark), flower(ROSE)], 0.78, 10)


def answer_sheet(ok=True):
    return (
        box(-102, -58, 204, 116, 10, PAPER)
        + label("2 + 2 =", -19, -17, 1.14)
        + label("4" if ok else "5", 68, -17, 1.19, TEAL if ok else BERRY)
        + tick(0, 38, 0.71, ok)
    )


def rating(n=4):
    return "".join(star(i * 48 - 96, 0, 23, GOLD if i < n else SILVER, angle=0) for i in range(5))


def whole():
    return (
        ring(0, 0, 67, SAND)
        + ring(0, 0, 59, BUTTER)
        + "".join(
            at(
                dot(0, -40, 10, CORAL) + dot(-14, -26, 4, PINE) + line("M0 0L-26 -52", WOOD, 2.3),
                0,
                0,
                1,
                i * 60,
            )
            for i in range(6)
        )
    )


def section():
    return (
        box(-120, -54, 240, 108, 5, SNOW)
        + box(-41, -53, 79, 106, 0, GOLD)
        + line(
            "M-98 -27H-63M-98 -12H-63M-98 3H-71M-98 18H-87M61 -27H100M61 -12H98M61 3H100M61 18H81", SILVER, 4
        )
        + line("M-22 -27H20M-22 -12H20M-22 3H17M-22 18H-4", WOOD, 4)
    )


def sprout_bar():
    return box(-48, 3, 96, 59, 4, SAND) + at(block(), 0, -25, 0.66)


def plates():
    fruits = [apple(), banana(), pear()]
    select = row(fruits, 0.59, 9) + arrow(0, -63, 90, 0.95) + tick(39, 57, 0.45)
    varied = (
        at(flower(GOLD), -76, -21, 0.66) + at(butterfly(), -5, 15, 0.72, -7) + at(flower(PLUM), 75, -6, 0.88)
    )
    options = row([basketball(), soccer()], 0.7, 4) + label("?", 0, -65, 1.7, PLUM, 4)
    sharp = (
        at(bust("sister", glasses=True), -57, 4, 1.09) + at(bulb(), 59, -4, 0.89) + spark(122, -49, 10, GOLD)
    )
    gap = (
        box(-115, 14, 71, 52, 2, SAND)
        + box(42, -55, 71, 121, 2, TEAL)
        + line("M-44 14H47M-44 -55H47", SLATE, 2.5)
        + line("M-1 -39V3", BERRY, 4)
        + arrow(-1, -39, -90, 0.63)
        + arrow(-1, 0, 90, 0.63)
    )
    seven = "".join(at(apple(), i * 59 - 87, -24, 0.39) for i in range(4)) + line("M-110 25H111", SLATE, 2.7)
    detail = at(butterfly(), -41, 3, 1.1, -9) + lens(23, -20, 1.04, -9)
    sound = path("M-116 -18H-89L-54 -51V51L-90 18H-116Z", PLUM)
    sound += "".join(
        path(f"M{-52 + r} {-r}Q{-52 + 2.1 * r} 0 {-52 + r} {r}", None, TEAL, 6) for r in [21, 39, 59]
    )
    cloth = at(tee(CORAL), -28, 7, 0.74) + at(hat(), -19, -46, 0.55, 16) + at(shoe(), 43, 37, 0.56, 12)
    distinction = (
        row([bust("boy"), bust("girl", "laugh"), bust("friend")], 0.82, 7)
        + star(0, -56, 19)
        + rays(37, -37, -39, 1, ORANGE)
    )
    abundant = "".join(
        star(
            i * 29 - 116 + (j % 2) * 8,
            j * 27 - 65,
            9 if (i + j) % 3 else 12,
            GOLD if (i + j) % 4 else BUTTER,
            None,
            0,
            3 + i * 5,
        )
        for i in range(9)
        for j in range(6)
    )
    contrast_apple = at(apple(), -83, 37, 0.32) + at(apple(), 31, -1, 1.25) + arrow(-50, -2, -56, 0.94)
    return {
        "various": card(row([flower(), star(0, 0, 49), butterfly()], 0.68), "mint", 117, 60),
        "variety": card(varied, "butter", 0),
        "type": card(
            row([apple(), apple(), pear()], 0.51, 8)
            + line("M-128 57H-37M-3 57H26M58 57H105", INK, 4)
            + label("A", -40, -58, 1.18, TEAL, 4)
            + label("B", 78, -58, 1.18, BERRY, 4),
            "mint",
            0,
        ),
        "unusual": card(
            floret_row(PLUM) + rays(39, -21, -50, 0.91) + rays(-36, -20, -132, 0.89), "mint", 111, 58
        ),
        "unique": card(
            row([apple(), star(0, 0, 55), apple()], 0.61, 4)
            + rays(32, -34, -37, 1)
            + rays(-32, -34, -139, 1),
            "pool",
            114,
            63,
        ),
        "odd": card(
            at(sock(), -46, 9, 0.86, -16)
            + at(sock(TEAL), 43, 3, 0.92, 19)
            + label("?", -1, -65, 1.45, PLUM, 4),
            "butter",
            94,
        ),
        "individual": card(distinction, "peach", 123, 71),
        "ordinary": card(row([at(pencil(), angle=-68)] * 3, 0.68, 1), "pool", 99, 77),
        "plain": card(at(tee(SNOW), 0, 0, 1.03).replace(star(0, -1, 24, GOLD), ""), "mint", 72),
        "style": card(cloth + spark(82, -16, 16, BERRY) + spark(-110, 13, 15, PLUM), "peach", 102),
        "suit": card(
            at(person("boy"), -45, 0, 0.95) + at(hat(), -43, -64, 0.51) + tick(60, -3, 0.95), "mint", 97
        ),
        "select": card(select, "mint", 118, 72),
        "option": card(options, "pool", 113, 70),
        "prefer": card(
            row([apple(), strawberry()], 0.81, 16) + heart(46, -56, 22) + rays(70, -55, -38, 0.8), "pool", 103
        ),
        "settle_for": card(
            at(bust("boy", "sad"), -73, 4, 1.01)
            + at(apple(), 45, -42, 0.58)
            + tick(78, -41, 0.48, False)
            + at(pear(), 45, 42, 0.61)
            + tick(78, 47, 0.42),
            "butter",
            0,
        ),
        "particular": card(
            at(paper_sheet(), -21, 0, 1.03)
            + line("M-54 10H5", CORAL, 4.4)
            + lens(-12, 12, 0.71, -19)
            + arrow(77, 11, 180, 1),
            "pool",
            73,
        ),
        "detail": card(detail, "mint", 0),
        "in_particular": card(
            floret_row(GOLD) + ring(0, 10, 44, None, BERRY, 4) + star(42, -41, 14), "pool", 119, 68
        ),
        "specific": card(at(calendar(grid(11)), 0, 5, 1.02) + arrow(93, 12, 180, 1.04), "mint", 84, 87),
        "rate": card(at(test_form(), 0, -28, 0.74) + at(rating(), 0, 49, 0.94), "mint", 0),
        "gap": card(gap, "pool", 112, 72),
        "range": card(
            "".join(
                at(book(c, d, str(i + 1)), i * 61 - 92, 0, 0.48)
                for i, (c, d) in enumerate([(TEAL, MINT), (BLUE, SKY), (BERRY, CORAL), (PLUM, LILAC)])
            )
            + line("M-128 42V55H127V42", INK, 4),
            "butter",
            0,
        ),
        "entire": card(whole() + tick(81, 30, 0.68), "pool", 91),
        "contain": card(box_open(at(apple(), -14, -30, 0.65) + at(pear(), 20, -20, 0.62)), "mint", 98),
        "extra": card(seven + at(apple(), 67, 60, 0.44) + label("+", 1, 57, 1.54, TEAL, 5), "pool", 0),
        "addition": card(
            at(book(), -68, 7, 0.84) + label("+", 0, 1, 1.6, PLUM, 5) + at(pencil(), 67, 3, 0.73, -58),
            "butter",
            111,
            78,
        ),
        "section": card(section() + arrow(0, -69, 90, 0.79), "mint", 0),
        "error": card(answer_sheet(False), "peach", 0),
        "prove": card(answer_sheet(), "mint", 0),
        "actually": card(
            at(answer_sheet(False), -74, -2, 0.56) + arrow(0, 0, 0, 0.61) + at(answer_sheet(), 76, -2, 0.56),
            "pool",
            0,
        ),
        "sharp": card(sharp, "butter", 112),
        "creativity": card(
            at(bulb(), 0, 3, 1.04) + at(crayon(CORAL), -85, 4, 0.79, -26) + at(crayon(TEAL), 85, 4, 0.78, 38),
            "lilac",
            110,
            82,
        ),
        "nation": card(at(globe(), -41, 7, 0.91) + at(flag(), 50, -19, 0.65, -6), "pool", 88),
        "strength": card(
            sound + box(75, -54, 31, 108, 5, PAPER) + box(81, -33, 19, 82, 4, CORAL, None), "mint", 0
        ),
        "impact": card(
            "".join(
                at(box(-13, -48, 26, 96, 4, c) + dot(-1, -29, 4, SNOW), x, y, 1, a)
                for x, y, a, c in [
                    (-87, 4, 42, CORAL),
                    (-28, -1, 26, GOLD),
                    (27, -6, 10, TEAL),
                    (80, -7, 0, BLUE),
                ]
            )
            + arrow(-79, -62, 8, 1.1),
            "pool",
            126,
            49,
        ),
        "powerful": card(at(mic(), -69, 1) + at(sound, 67, 6, 0.61) + lightning(100, -18, 0.65), "butter", 0),
        "positive": card(
            at(bust("friend", "laugh"), -41, 4, 1.04)
            + at(rating(5), 59, -44, 0.56)
            + arrow(55, 32, -50, 1.61, MINT),
            "mint",
            108,
        ),
        "negative": card(
            at(bust("boy", "sad"), -54, 5, 1.04)
            + at(rating(1), 62, -44, 0.55)
            + arrow(55, 32, 49, 1.61, CORAL),
            "peach",
            108,
        ),
        "enormously": card(contrast_apple, "pool", 105, 79),
        "million": card(abundant, "night", 0),
        "onto": card(
            at(block(), 40, 33, 1.04)
            + at(soccer(), -84, -7, 0.48)
            + line("M-64 -43Q-22 -84 27 -63", TEAL, 4.1)
            + arrow(35, -48, 60, 0.91),
            "pool",
            94,
            88,
        ),
        "base": card(sprout_bar() + arrow(81, 36, 180, 0.92), "mint", 81, 69),
    }
