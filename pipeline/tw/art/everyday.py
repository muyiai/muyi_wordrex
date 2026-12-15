"""Everyday experiences and the last objects in the starter course."""

from .animals import portrait
from .counting import tick
from .food import apple, cake, carrot
from .home import key, note, screen, sofa
from .ink import (
    BLUE,
    BUTTER,
    CORAL,
    GOLD,
    INK,
    MINT,
    NAVY,
    PAPER,
    SILVER,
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
    glint,
    heart,
    line,
    oval,
    path,
    rays,
    ring,
    spark,
    star,
)
from .lettering import label
from .people import bust, family, head, person
from .school import book, open_book, pencil, ruler
from .study import lens, stack, test_form
from .timepieces import calendar, clock, grid
from .voices import thought


def camera():
    return (
        box(-69, -57, 32, 22, 4, SILVER)
        + path("M-49 -26L-28 -64H29L46 -28Z", NAVY)
        + box(-92, -42, 184, 108, 18, NAVY)
        + box(-91, -43, 182, 85, 13, MINT)
        + box(-91, -1, 182, 48, 3, TEAL)
        + ring(0, 11, 46, SNOW)
        + ring(0, 11, 37, INK)
        + ring(0, 11, 28, BLUE)
        + ring(0, 11, 18, NAVY)
        + dot(-10, 0, 7.5, SNOW)
        + dot(8, 18, 3.5, SKY)
        + box(-73, -32, 27, 16, 5, PAPER)
        + dot(65, -24, 6, CORAL, INK, 2.5)
        + glint(35, -33, 0.75)
    )


def photo(inside=None):
    landscape = (
        dot(39, -30, 13, BUTTER)
        + cloud(-21, -30, 0.68)
        + path("M-60 6L-31 -21L-3 9L17 -6L60 22V33H-60Z", TEAL, INK, 2)
    )
    return (
        box(-74, -68, 148, 140, 5, SNOW)
        + box(-61, -56, 122, 91, 2, SKY)
        + (landscape if inside is None else inside)
        + glint(38, -48, 0.74)
        + line("M-27 54H28", SILVER, 4)
    )


def mail():
    return (
        box(-91, -55, 182, 110, 7, BUTTER)
        + path("M-88 50L0 -9L88 50Z", GOLD, INK, 2.7)
        + path("M-87 -52L0 16L87 -52Z", PAPER, INK, 3)
        + heart(0, 9, 17)
    )


def mic():
    return (
        line("M0 28V62M-37 65H37", INK, 9)
        + line("M-46 -11V-2C-46 50 46 50 46 -2V-11", INK, 7)
        + box(-32, -74, 64, 94, 31, GOLD)
        + line("M-30 -45H-9M-30 -28H-9M30 -45H9M30 -28H9", INK, 4)
        + glint(-8, -62, 0.88, -23)
    )


def identity():
    return (
        box(-96, -60, 192, 120, 13, SNOW)
        + box(-96, -60, 192, 26, 8, BLUE)
        + box(-20, -52, 40, 9, 4, SNOW, INK, 2)
        + box(-83, -22, 69, 70, 7, SKY)
        + at(bust("student"), -48, 9, 0.55)
        + label("ID", 32, -9, 1.12, NAVY)
        + line("M0 16H72M0 29H45M0 42H58", SLATE, 4)
    )


def balloons():
    return "".join(
        at(
            line("M0 18Q16 49 -9 79", SLATE, 2.6)
            + oval(0, -19, 30, 41, c)
            + path("M0 23L-6 29H6Z", c, INK, 2.2)
            + line("M-18 -29L-12 -39", PAPER, 4),
            x,
            y,
            1,
            a,
        )
        for x, y, c, a in [(-46, -2, BLUE, -28), (46, -2, CORAL, 28), (0, -23, GOLD, 0)]
    )


def scale(weight="1 KG"):
    return (
        path("M-59 -14H59L77 62H-77Z", TEAL)
        + box(-62, 7, 124, 39, 8, PAPER)
        + label(weight, 0, 26, 1.29, INK, 3.5)
        + box(-18, -28, 36, 14, 3, SILVER)
        + box(-87, -39, 174, 15, 7, SLATE)
        + glint(-61, -32, 0.87)
    )


def flag():
    # Five stars grouped in the upper left. The smaller ones face the large star.
    return (
        box(-92, -61, 184, 122, 3, "#e23027")
        + star(-61, -30, 18.3, "#ffea20", None, 0, 0)
        + "".join(
            star(x, y, 6.1, "#ffea20", None, 0, a)
            for x, y, a in [(-31, -49, -122), (-19, -36, -98), (-19, -18, -74), (-31, -6, -51)]
        )
    )


def grades():
    return at(test_form(), 0, 0, 0.98) + tick(50, 37, 0.83)


def mountain():
    return (
        path("M-104 57L-28 -70L53 57Z", TEAL)
        + path("M-62 -14L-28 -70L7 -14L-18 -25L-28 -12L-43 -28Z", SNOW)
        + path("M-5 58L53 -26L104 58Z", MINT)
        + path("M30 7L53 -26L77 13L54 3L47 13Z", SNOW)
    )


def fat_cat():
    return (
        oval(0, 27, 75, 48, GOLD)
        + line("M44 21Q107 69 97 17", INK, 15)
        + line("M44 21Q107 69 97 17", GOLD, 9)
        + oval(0, 42, 47, 27, PAPER, None)
        + at(portrait("cat"), 0, -29, 0.74)
        + oval(-35, 69, 17, 10, PAPER)
        + oval(35, 69, 17, 10, PAPER)
    )


def plates():
    library_card = (
        box(-87, -53, 174, 106, 9, BLUE) + box(-86, -33, 172, 26, 2, NAVY) + box(-65, 9, 36, 25, 4, GOLD)
    )
    microphone = at(mic(), -70, 2, 0.94)
    waves = line("M-27 -34Q-12 -21 -27 -9M-15 -46Q11 -21 -15 3", INK, 4)
    fest = (
        at(balloons(), -69, -8, 0.81) + at(note().replace(INK, BUTTER), 34, -16, 1.3, -8) + star(104, 25, 20)
    )
    cozy = (
        at(sofa(), 0, 21, 1.04)
        + at(head("boy", "smile", True), -25, 2, 0.83, 9)
        + at(note(), 77, -42, 0.69, 12)
    )
    group = {
        "bbc": card(microphone + waves + label("BBC", 66, 4, 1.94, NAVY, 3.5), "pool", 102),
        "cctv": card(screen(label("CCTV", 0, -2, 1.84, NAVY, 3.4)), "mint", 89),
        "kg": card(
            scale()
            + ring(0, -73, 12, SLATE)
            + ring(0, -73, 5, PAPER)
            + path("M-20 -66H20L30 -40H-30Z", SLATE)
            + glint(-10, -58, 0.72),
            "pool",
            88,
        ),
        "cousin": card(
            at(head("mother"), -85, -48, 0.6)
            + at(head("uncle"), 85, -48, 0.6)
            + line("M-85 -20V-8M-52 -47H52M85 -20V-8", TEAL, 3)
            + at(head("girl"), -84, 34, 0.89)
            + at(head("friend"), 84, 34, 0.89)
            + line("M-36 32H36", CORAL, 4)
            + arrow(82, -10, 90, 0.55),
            "butter",
            96,
            83,
        ),
        "photo": card(at(photo(at(family(), 0, -10, 0.53)), 0, 1, 1, -11), "peach"),
        "picture": card(at(photo(), 0, 1, 1, 6), "mint"),
        "card": card(at(library_card + line("M-9 22H63", PAPER, 4), 0, 0, 1.06, -12), "mint"),
        "id_card": card(at(identity(), 0, 0, 1, -9), "pool", 83),
        "find": card(
            at(key(), -2, 0, 1, -19) + lens(-45, 12, 0.87, -13) + rays(81, -57, -34, 0.8), "mint", 87
        ),
        "email": card(at(screen(at(mail(), 0, 0, 0.62), True), 0, 0, 1.12), "lilac", 92, 83),
        "interesting": card(
            at(head("boy", "wow"), 0, -26, 1.12)
            + at(open_book(), 0, 34, 0.76)
            + star(-77, -40, 14, GOLD)
            + star(75, -54, 18, GOLD),
            "mint",
            88,
            86,
        ),
        "boring": card(
            at(head("boy", "flat", True), 0, -26, 1.12)
            + at(open_book(), 0, 34, 0.76)
            + label("Z", 69, -40, 1, SLATE)
            + label("Z", 94, -68, 1.37, SLATE),
            "pool",
            85,
            85,
        ),
        "fun": card(
            at(person("girl", "laugh", "cheer"), -42, 1) + at(balloons(), 63, 0, 0.92), "mint", 105, 84
        ),
        "relaxing": card(cozy, "butter", 96, 88),
        "easy": card(at(bust("friend", "smile", True), -59, 8, 0.98) + at(tick(), 57, 0, 1.07), "mint", 81),
        "difficult": card(
            at(bust("friend", "anxious"), -63, 8, 0.96) + at(mountain(), 51, 11, 0.79), "peach", 101
        ),
        "star": card(star(0, 3, 81, GOLD, INK, 4, -6) + spark(88, -48, 19) + spark(-93, 24, 14), "night"),
        "eat": card(
            at(head("boy", "wow"), -24, -8, 1.34) + at(apple(), 36, 37, 0.69, -16) + rays(68, -1, -23, 0.8),
            "butter",
            72,
            86,
        ),
        "well": card(grades(), "mint"),
        "habit": card(at(calendar(grid()), -23, -1, 0.91) + at(apple(), 56, 23, 0.83), "butter", 97),
        "healthy": card(
            at(carrot(), -48, 3, 0.88, -24) + at(apple(), 38, 17, 0.98) + tick(94, -40, 0.55), "mint", 96
        ),
        "want": thought(at(cake(), 0, 0, 0.57), "friend", "wow", "butter"),
        "fat": card(fat_cat(), "mint", 88, 84),
        "look": card(at(head("boy"), -23, 3, 1.19) + lens(5, 9, 0.88, -19), "butter"),
        "old": card(at(bust("grandfather", "smile", True), 0, -7, 1.22), "pool"),
        "party": card(
            at(balloons(), 0, -21, 0.79)
            + at(cake(), 0, 32, 0.66)
            + at(head("friend", "laugh"), -80, 24, 0.85, 15)
            + at(head("girl", "laugh"), 80, 24, 0.85, -13),
            "mint",
            101,
            87,
        ),
        "festival": card(fest + spark(92, -64, 16, GOLD) + spark(12, 62, 12), "night", 0),
        "term": card(at(calendar(grid()), -39, -1, 1, -5) + at(book(), 55, 7, 0.84, 15), "pool", 98),
        "busy": card(
            at(head("boy", "anxious"), -70, -15, 0.85)
            + at(clock(), 35, -27, 0.82)
            + at(stack(), 0, 36, 0.74),
            "peach",
            77,
            85,
        ),
        "favorite": card(
            at(apple(), -83, 21, 0.66)
            + at(apple(), 0, 10, 0.86)
            + at(apple(), 81, 21, 0.66)
            + heart(0, -62, 18),
            "mint",
            100,
        ),
        "free": card(
            at(head("girl", "smile", True), -52, 16, 1.08)
            + at(clock(), 62, -4, 0.79)
            + at(note(), -78, -54, 0.54),
            "pool",
            98,
        ),
        "cool": card(
            at(
                head("boy", "smile")
                + box(-31, -5, 28, 20, 7, INK)
                + box(3, -5, 28, 20, 7, INK)
                + line("M-4 1H4", INK, 4)
                + glint(-17, 2, 0.67, -28)
                + glint(17, 2, 0.67, -28),
                0,
                2,
                1.68,
                -7,
            )
            + rays(78, -34),
            "butter",
        ),
        "useful": card(
            at(ruler(), 0, 8, 0.96, -19) + at(pencil(), 0, -29, 0.9, -19) + tick(73, 36, 0.72), "pool", 99
        ),
        "photography": card(at(camera(), 0, -1, 1.09, -8) + spark(91, -65, 17), "butter", 84),
        "photographer": card(
            at(head("girl"), 0, -38, 0.99) + at(camera(), 0, 23, 0.79) + spark(80, -36, 18, GOLD),
            "mint",
            77,
            84,
        ),
        "image": card(at(photo(), 0, 0, 1, -8) + at(camera(), 68, 29, 0.57), "pool", 85, 86),
        "studio": card(microphone + waves + at(note(), 64, -3, 1.21, -13), "lilac", 98),
        "china": card(flag(), "pool", 91),
    }
    return group
