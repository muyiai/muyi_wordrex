"""Transit, travel, streets and wayfinding."""

from .home import key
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
    PAPER,
    PLUM,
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
    cloud,
    dot,
    fill,
    glint,
    line,
    oval,
    paper,
    path,
    ring,
    spark,
    star,
)
from .lettering import label
from .people import head, person
from .school import ruler
from .timepieces import clock, sun
from .voices import thought


def aircraft():
    return (
        path("M-64 -5L-99 -46L-77 -48L-34 -20L61 -19Q90 -19 108 0Q110 16 75 18H-59L-100 2L-99 -8Z", SNOW)
        + path("M-64 -5L-99 -46L-77 -48L-34 -20L-45 -7Z", BLUE)
        + path("M-14 -21L-44 -58L-24 -60L40 -20Z", SILVER)
        + path("M-16 7L-56 55L-27 55L43 7Z", BLUE)
        + line("M-34 43L-18 24", SKY, 3.5)
        + path("M61 -18Q83 -18 99 -6H70Z", NAVY, INK, 2.3)
        + "".join(dot(x, -5, 4, TEAL) for x in range(-31, 56, 16))
    )


def map_sheet():
    return (
        path("M-103 -47L-36 -68L29 -46L99 -64V47L29 70L-36 49L-103 69Z", BUTTER)
        + fill("M-98 45Q-63 13 -37 23L-36 45L-98 64ZM32 -40L94 -58L95 -17L66 1L33 -12Z", MINT)
        + line("M-99 -16Q-35 -34 -12 15Q9 53 97 19", SKY, 12)
        + line("M-36 -66V47M29 -44V67", WOOD, 2.5)
        + line("M-83 19L-63 -4L-13 -12L41 -26L78 11", SNOW, 7)
        + line("M-89 -28L-66 -5L-26 43M-11 -10L12 37L67 51", PAPER, 6)
    )


def pin():
    return (
        path("M0 38C-6 30 -32 4 -32 -15A32 32 0 1 1 32 -15Q32 5 0 38Z", CORAL)
        + ring(0, -15, 12, PAPER, INK, 2.4)
        + glint(-14, -34, 0.77, -32)
    )


def suitcase():
    return (
        box(-22, -76, 44, 49, 8, None, INK, 7)
        + ring(-31, 68, 9, INK)
        + ring(31, 68, 9, INK)
        + box(-58, -45, 116, 107, 13, TEAL)
        + box(-60, -48, 109, 104, 12, MINT)
        + line("M-40 -47V55M30 -47V55", TEAL, 6)
        + star(-12, -13, 17, BUTTER)
        + at(box(-23, -11, 46, 22, 4, SNOW) + line("M-12 -4H17M-12 3H2", SLATE, 2.8), 15, 25, 1, -19)
    )


def steamship():
    return (
        box(-14, -60, 22, 34, 3, CORAL)
        + box(-19, -65, 32, 10, 3, BERRY)
        + box(-50, -35, 102, 53, 8, SNOW)
        + box(-62, -13, 126, 35, 6, PAPER)
        + line("M-33 -23H31", BLUE, 6)
        + path("M-84 5H87L60 55H-58Z", BLUE)
        + path("M-82 10H85L80 22H-76Z", SKY)
        + ring(0, 35, 9, PAPER)
        + line("M-95 49q16 18 32 0t32 0t32 0t32 0t32 0t32 0", TEAL, 5)
    )


def car():
    return (
        path("M-87 27V-3Q-86 -20 -62 -21L-37 -55H24L57 -20Q88 -18 89 8V32H-83Z", CORAL)
        + path("M-49 -20L-31 -46H20L44 -20Z", SKY)
        + line("M-4 -44V-20M-13 -5H-2", INK, 3)
        + box(70, -5, 17, 12, 4, BUTTER, INK, 2.5)
        + ring(-55, 31, 23, INK)
        + ring(51, 31, 23, INK)
        + dot(-55, 31, 11, SILVER)
        + dot(51, 31, 11, SILVER)
    )


def subway():
    return (
        path("M-75 78L-40 32H40L75 78Z", SLATE)
        + line("M-41 34L-70 78M41 34L70 78", SILVER, 6)
        + line("M-57 64H57", INK, 4)
        + box(-69, -76, 138, 129, 23, SNOW)
        + box(-59, -54, 118, 54, 12, NAVY)
        + line("M0 -54V-2", INK, 3)
        + line("M-43 -21L-24 -42M16 -21L35 -42", SKY, 4)
        + box(-67, 7, 134, 19, 3, TEAL)
        + ring(-46, 18, 10, GOLD)
        + ring(46, 18, 10, GOLD)
        + line("M-23 -65H23", INK, 6)
        + line("M-20 40H20", SLATE, 5)
    )


def fuel():
    return (
        line("M25 -21C100 -21 37 60 84 46Q99 44 95 8L95 -31L78 -51", INK, 10)
        + path("M65 -65L89 -48L78 -23L64 -29L68 -43L56 -51Z", CORAL, INK, 3)
        + box(-73, -69, 104, 139, 10, CORAL)
        + box(-62, -57, 82, 48, 6, SNOW)
        + path("M-21 2Q-60 44 -22 53Q15 47 -21 2Z", GOLD)
        + line("M-50 -24Q-18 -64 8 -24M-24 -24L-4 -37", INK, 3.3)
        + box(-85, 59, 129, 15, 6, NAVY)
        + glint(-29, 38, 0.61, 68)
    )


def tower(color=BUTTER, highlight=False):
    cells = "".join(
        box(x, y, 19, 20, 2, GOLD if highlight and y == -6 and x == 7 else SKY, INK, 2)
        for y in (-47, -6, 30)
        for x in (-27, 7)
    )
    return (
        box(-43, -65, 86, 131, 2, color)
        + box(-51, -72, 102, 11, 2, NAVY)
        + cells
        + line("M-42 -18H43M-42 20H43", WOOD, 2.1)
        + line("M-48 66H48", INK, 3)
    )


def city():
    return (
        at(tower(SAND), -83, 16, 0.79)
        + at(tower(MINT), 81, 5, 0.97)
        + at(tower(SILVER), 0, -11, 1.18)
        + at(car(), -22, 51, 0.56)
        + line("M-124 80H127", INK, 3)
    )


def door():
    return (
        box(-53, -71, 106, 144, 4, NAVY)
        + box(-40, -60, 80, 132, 3, MINT)
        + path("M-39 -60L17 -41V82L-39 72Z", SAND)
        + ring(4, 19, 5, GOLD)
        + line("M-66 73H-32M21 73H57", INK, 3)
    )


def road(fast=False):
    base = (
        paper("pool", False)
        + cloud(-87, -40, 0.87)
        + at(sun(), 80, -47, 0.66)
        + fill("M-164 -8Q-90 -65 0 -16Q72 -38 164 1V104H-164Z", LIME)
        + path("M-19 -16H19L133 111H-131Z", SLATE)
        + line("M-17 -10L-103 99M17 -10L103 99", SNOW, 3)
    )
    if fast:
        return base + path("M-2 -15H2L11 106H-11Z", GOLD) + at(car(), 34, 47, 0.33) + at(car(), -22, 7, 0.2)
    return base + line("M0 0V13M0 29V45M0 64V86", PAPER, 5)


def sick(vehicle, tone):
    return card(
        at(vehicle, -59, -3, 0.79)
        + at(head("boy", "anxious"), 73, 13, 1.16, 11)
        + line("M43 -47q9 -16 19 -1t19 -1t19 0", TEAL, 4),
        tone,
        102,
    )


def house():
    return (
        box(-64, -16, 128, 85, 6, PAPER)
        + box(-39, -53, 17, 36, 2, SAND)
        + path("M-85 -13L0 -75L85 -13L76 -2L0 -55L-76 -2Z", CORAL)
        + path("M-64 -11L0 -57L64 -11Z", PAPER, PAPER, 1)
        + box(-45, 3, 36, 32, 3, SKY)
        + line("M-27 5V33M-45 19H-9", INK, 2.7)
        + box(8, 0, 37, 69, 3, TEAL)
        + dot(17, 31, 3, GOLD)
        + line("M-78 69H79", INK, 4)
    )


def plates():
    plane = at(aircraft(), 1, -5, 1.07, -14)
    model = at(aircraft(), 0, -18, 0.83, -11) + line("M0 -6V53", INK, 7) + box(-54, 48, 108, 14, 6, SAND)
    apartment = at(tower(SNOW, True), -29, 0, 1.11) + arrow(68, 6, 180, 1.3)
    group = {
        "map": card(map_sheet() + at(pin(), 17, -27, 1.15), "mint", 93, 78),
        "location": card(at(map_sheet(), 0, 17, 0.93) + at(pin(), 0, -18, 1.45), "pool", 90, 84),
        "position": card(
            box(-108, -58, 216, 116, 8, SNOW)
            + line("M-39 -56V55M40 -56V55M-106 0H106", SILVER, 3)
            + at(pin(), 40, -31, 0.87),
            "mint",
            87,
        ),
        "trip": card(at(map_sheet(), -32, -2, 0.92) + at(suitcase(), 62, 5, 0.96, 11), "pool", 100, 87),
        "plane": card(cloud(-79, 49, 0.97) + cloud(95, 30, 0.83) + plane, "pool", 0),
        "model_plane": card(model, "butter", 73, 68),
        "model": card(
            at(house(), 0, -22, 0.76) + box(-85, 29, 170, 14, 3, WOOD) + at(ruler(), 0, 65, 0.64), "pool", 0
        ),
        "p": card(
            box(-58, -81, 116, 106, 12, BLUE) + label("P", 0, -27, 3.75, SNOW, 4) + at(car(), 0, 43, 0.69),
            "butter",
            82,
            85,
        ),
        "seasick": sick(steamship(), "pool"),
        "carsick": sick(car(), "butter"),
        "airsick": sick(aircraft(), "mint"),
        "homesick": thought(at(house(), 0, -2, 0.62), "student", "sad", "peach"),
        "subway": card(subway(), "pool", 0),
        "highway": road(),
        "motorway": road(True),
        "gas": card(fuel(), "pool", 83),
        "apartment": card(apartment, "mint"),
        "downtown": card(city(), "pool", 0),
        "elevator": card(
            box(-73, -75, 146, 146, 7, SLATE)
            + box(-60, -57, 120, 127, 4, SILVER)
            + line("M0 -57V69", INK, 4)
            + arrow(-31, 5, -90)
            + arrow(31, 5, 90, 0.99, TEAL)
            + line("M-14 -66H14", BUTTER, 4),
            "mint",
            97,
            79,
        ),
        "entrance": card(at(door(), 24, -5) + arrow(-64, 8, 0, 1.48), "pool", 93, 83),
        "exit": card(at(door(), -34, -5) + arrow(60, 8, 0, 1.48, TEAL), "peach", 93, 83),
        "downstairs": card(
            path("M-98 -58H-56V-27H-16V6H26V36H68V66H110V78H-98Z", SILVER) + arrow(47, -33, 39, 1.64),
            "pool",
            0,
        ),
        "accommodation": card(house() + at(key(), 61, 35, 0.73, -31), "pool", 102),
        "at": card(at(pin(), -65, -17, 1.16) + at(clock(8, 0), 56, 0, 0.89), "mint", 86),
        "lost": card(
            at(person("boy", "anxious", "think"), -59, 1, 0.93)
            + at(map_sheet(), 63, 12, 0.68, 8)
            + label("?", 46, -56, 1.93, BERRY),
            "butter",
            99,
        ),
        "ufo": card(
            oval(0, 8, 100, 34, PLUM)
            + path("M-57 1C-57 -87 57 -87 57 1Z", SKY)
            + line("M-35 -26Q-28 -41 -13 -43", SNOW, 5)
            + box(-99, 0, 198, 26, 13, SILVER)
            + "".join(ring(x, 13, 6, GOLD) for x in [-68, -34, 0, 34, 68])
            + spark(-82, -46, 15),
            "night",
            0,
        ),
    }
    return group
