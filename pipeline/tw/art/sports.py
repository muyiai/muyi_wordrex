"""Balls, games and sporting activities."""

from .counting import tick
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    CORAL,
    GOLD,
    INK,
    LILAC,
    LIME,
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
    flip,
    line,
    oval,
    path,
    rays,
    ring,
    shine,
    spark,
    star,
)
from .lettering import label
from .people import bust, person


def basketball():
    return (
        ring(0, 0, 64, ORANGE)
        + fill("M-42 43Q29 53 50 -35A61 61 0 0 1 -42 43Z", "#f06b39")
        + line("M0 -63V63M-63 0H63M-43 -46Q7 0 -43 46M43 -46Q-7 0 43 46", INK, 4)
        + shine(-29, -36, -48)
    )


def pentagon():
    return path("M0 -22L21 -6L13 17L-13 17L-21 -6Z", INK, INK, 2.3)


def soccer():
    ball = ring(0, 0, 64, SNOW) + fill("M-43 44Q39 53 52 -35A61 61 0 0 1 -43 44Z", SILVER) + pentagon()
    spokes = line("M0 -21V-51", INK, 2.8) + fill("M-19 -60Q0 -65 19 -60L14 -52L0 -46L-14 -52Z", INK)
    return ball + "".join(at(spokes, 0, 0, 1, 72 * i) for i in range(5))


def baseball():
    seam = line("M-39 -49Q17 0 -39 49", BERRY, 3)
    for i in range(-4, 5):
        seam += at(line("M-6 4L0 -2L6 4", CORAL, 3), -11 - 1.12 * i * i, i * 10, 1, -12 * i)
    return ring(0, 0, 63, SNOW) + seam + flip(seam)


def tennis():
    return ring(0, 0, 61, LIME) + line("M-43 -41Q13 0 -43 41M43 -41Q-13 0 43 41", SNOW, 7) + shine(-12, -39)


def volleyball():
    return ring(0, 0, 64, PAPER) + "".join(
        at(
            path("M0 0Q-17 -22 -8 -62Q25 -66 49 -40Q9 -25 0 0Z", c) + line("M-9 -7Q-34 -20 -32 -54", INK, 3),
            0,
            0,
            1,
            i * 120,
        )
        for i, c in enumerate([BLUE, GOLD, BLUE])
    )


def racket():
    crossing = ""
    for i in range(-3, 4):
        x = i * 8
        h = round(38 * (1 - (x / 33) ** 2) ** 0.5)
        crossing += line(f"M{x} {-h - 31}v{h * 2}", SLATE, 1.6)
        y = i * 9
        w = round(32 * (1 - (y / 40) ** 2) ** 0.5)
        crossing += line(f"M{-w} {y - 31}h{w * 2}", SLATE, 1.6)
    return (
        line("M0 6V77", INK, 9)
        + box(-8, 37, 16, 49, 4, CORAL)
        + oval(0, -31, 39, 47, TEAL)
        + oval(0, -31, 33, 40, SNOW, INK, 2.6)
        + crossing
    )


def pingpong():
    return (
        box(-11, 2, 22, 78, 6, SAND)
        + oval(0, -24, 50, 54, CORAL)
        + line("M-34 7Q0 23 34 7", PAPER, 5)
        + line("M-33 -32Q-30 -50 -15 -55", ROSE, 5)
    )


def shuttle():
    return (
        path("M-17 21L-31 -39Q0 -56 31 -39L17 21Z", SNOW)
        + line("M-15 -43L-8 15M0 -46V13M15 -43L8 15M-26 -23H26", SLATE, 3)
        + ring(0, 23, 18, PAPER)
        + box(-21, 8, 42, 10, 3, BLUE)
    )


def bat():
    return (
        path("M-91 -7Q-11 -6 38 -16Q85 -23 94 -12Q101 0 94 12Q85 23 38 16Q-11 6 -91 7Z", SAND)
        + box(-97, -13, 11, 26, 4, WOOD)
        + line("M-84 0H-42", NAVY, 11)
        + line("M-65 -4L-61 4M-57 -4L-53 4", PAPER, 2.2)
        + line("M38 -8Q69 -14 78 -10", BUTTER, 4)
    )


def medal(place=1):
    return (
        path("M-18 -6L-52 -74H-22L3 -24L26 -74H54L18 -6Z", BLUE)
        + line("M-37 -67L-12 -19M38 -67L12 -18", SKY, 5)
        + ring(0, 21, 51, ORANGE)
        + ring(0, 16, 48, GOLD)
        + ring(0, 16, 37, BUTTER, ORANGE, 3)
        + (label(place, 0, 15, 2.1, WOOD, 4.5) if place else star(0, 16, 30, GOLD, WOOD))
        + shine(-29, -13, -37)
    )


def cup():
    return (
        path("M-43 -47H-83Q-80 7 -35 3 M43 -47H83Q80 7 35 3", BUTTER)
        + line("M0 16V53", INK, 21)
        + line("M0 14V56", ORANGE, 14)
        + path("M-56 -62H56Q54 23 0 26Q-54 23 -56 -62Z", GOLD)
        + box(-61, -68, 122, 15, 5, BUTTER)
        + line("M-40 -42Q-39 -16 -24 -4", PAPER, 5)
        + star(4, -17, 19, ORANGE, INK, 2.5)
        + box(-43, 54, 86, 18, 4, WOOD)
        + box(-32, 45, 64, 14, 4, GOLD)
    )


def skateboard():
    return (
        ring(-47, 15, 13, GOLD)
        + ring(47, 15, 13, GOLD)
        + dot(-47, 15, 4)
        + dot(47, 15, 4)
        + path(
            "M-92 -11Q-90 -25 -77 -15Q-74 -8 -59 -8H60Q77 -8 81 -17Q91 -25 95 -13"
            "Q89 7 58 7H-60Q-88 7 -92 -11Z",
            CORAL,
        )
    )


def finish():
    return (
        line("M-37 71V-76", INK, 6)
        + dot(-37, -76, 5)
        + box(-35, -71, 100, 71, 1, SNOW, INK, 3)
        + "".join(
            box(-34 + x * 20, -70 + y * 17, 20, 18, 0, INK, None)
            for y in range(4)
            for x in range(5)
            if (x + y) % 2 == 0
        )
    )


def track():
    return (
        box(-121, -66, 242, 132, 66, CORAL)
        + box(-108, -53, 216, 106, 53, None, SNOW, 3)
        + box(-95, -40, 190, 80, 40, None, SNOW, 3)
        + box(-82, -27, 164, 54, 27, LIME)
        + line("M25 -65V-29M25 28V65", SNOW, 6)
    )


def plates():
    fan = at(person("boy", "laugh", "cheer"), -54, 0, 0.85)
    runner = at(person("girl", "smile", "run"), 0, 0, 1, 9)
    group = {
        "basketball": card(at(basketball(), 0, 0, 1.05, 23), "pool"),
        "soccer_ball": card(at(soccer(), 0, 0, 1.06, -15), "mint"),
        "ball": card(
            ring(0, 0, 67, CORAL)
            + path("M-65 -14Q0 26 65 -14L64 10Q0 53 -64 10Z", BUTTER, INK, 2.6)
            + shine(-29, -41, -31),
            "mint",
        ),
        "baseball": card(at(baseball(), 0, 0, 1.04, 27), "mint"),
        "volleyball": card(at(volleyball(), 0, 0, 1.06, -20), "pool"),
        "tennis": card(at(racket(), -32, 1, 1.06, 31) + at(tennis(), 59, 25, 0.74, 26), "peach", 98),
        "badminton": card(at(racket(), -30, -1, 1.07, 26) + at(shuttle(), 62, 21, 1, -19), "butter", 91),
        "bat": card(at(bat(), 0, 0, 1.12, -31), "pool", 80),
        "ping-pong": card(
            at(pingpong(), -21, 0, 1.06, 32) + ring(70, 23, 24, PAPER) + shine(58, 14), "mint", 89
        ),
        "soccer": card(
            at(person("boy", "smile", "run"), -26, 0, 0.95, 8)
            + at(soccer(), 54, 38, 0.52)
            + rays(87, 17, -12, 0.68),
            "mint",
            96,
        ),
        "game": card(
            path(
                "M-92 46C-98 -28 -79 -70 -31 -41H31C79 -70 98 -28 92 46Q78 76 46 34H-46Q-78 76 -92 46Z", LILAC
            )
            + line("M-63 -3H-25M-44 -21V17", INK, 11)
            + ring(49, -13, 11, CORAL)
            + ring(65, 10, 11, GOLD)
            + line("M-8 12H8", PLUM, 5),
            "mint",
            86,
        ),
        "sport": card(
            at(racket(), -51, -3, 0.94, -29)
            + at(basketball(), 38, 4, 0.94, -17)
            + at(soccer(), -31, 31, 0.72, 18),
            "mint",
            94,
        ),
        "play": card(
            at(person("friend", "laugh", "run"), -49, 1, 0.94, 9)
            + at(basketball(), 50, 19, 0.77, 17)
            + line("M30 -47L28 -64M48 -51V-73", TEAL, 4),
            "pool",
            98,
        ),
        "p.e": card(
            at(person("girl", "smile", "stretch"), -53, 3, 0.83)
            + at(person("boy", "smile", "stretch"), 58, 3, 0.82),
            "mint",
            96,
        ),
        "medal": card(medal(0), "pool"),
        "award": card(cup() + spark(-77, -70, 15) + spark(83, 18, 18), "pool"),
        "athlete": card(at(bust("teenager"), 0, -13, 1.34) + at(medal(1), 0, 57, 0.4), "mint"),
        "jogging": card(runner + line("M-79 2H-103M-78 14H-118M-75 29H-95", TEAL, 3), "mint", 73),
        "skateboarding": card(
            at(person("friend", "smile", "stretch"), 0, -19, 0.78, 7)
            + at(skateboard(), 2, 47, 0.98, -14)
            + line("M-129 44H-96M-120 57H-105", SLATE, 3),
            "pool",
            87,
            87,
        ),
        "track": card(track(), "mint", 0),
        "finish": card(finish() + spark(71, 39, 14, GOLD) + tick(-69, -7, 0.63), "mint", 62),
        "great": card(fan + at(cup(), 54, 14, 0.77), "lilac", 100),
        "nba": card(
            at(basketball(), -48, 0, 1.05, 25)
            + box(8, -34, 121, 71, 9, BLUE)
            + label("NBA", 69, 0, 1.96, SNOW, 3.4),
            "pool",
            97,
        ),
        "go_all_out": card(
            at(person("friend", "smile", "run"), -24, 1, 1.02, 16)
            + at(finish(), 88, -17, 0.74)
            + line("M-85 2H-113M-78 16H-121M-77 29H-109", PLUM, 4),
            "butter",
            99,
        ),
        "in_the_lead": card(
            at(person("boy", "smile", "run"), -71, 14, 0.65, 12)
            + at(person("girl", "smile", "run"), 54, 1, 1, 12)
            + arrow(116, -40, 169, 0.79),
            "mint",
            112,
        ),
    }
    return group
