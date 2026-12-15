"""Things in a school bag. Drawings are centered for reuse in other scenes."""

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
    ROSE,
    SAND,
    SILVER,
    SKY,
    SLATE,
    SNOW,
    TEAL,
    at,
    box,
    card,
    dot,
    fade,
    fill,
    glint,
    line,
    oval,
    path,
    rays,
    ring,
    spark,
    star,
)
from .lettering import label


def ruler():
    ticks = "".join(
        line(f"M{i * 3.6 - 90:.1f} -22v{17 if i % 5 == 0 else 8}", INK, 2 if i % 5 == 0 else 1.45)
        for i in range(51)
    )
    numbers = "".join(label(i, i * 18 - 90, 4, 0.43, INK, 3.7) for i in range(11))
    return (
        box(-100, -22, 200, 52, 6, ORANGE)
        + box(-100, -25, 200, 48, 6, GOLD)
        + box(-97, -22, 194, 10, 3, BUTTER, None)
        + ticks
        + numbers
        + line("M-92 16H92", "#df862d", 2.3)
        + glint(-72, 19, 0.85)
        + line("M100 -18V19M-100 -18V19", INK, 3)
    )


def pencil(color=GOLD, side=ORANGE):
    return (
        box(56, -14, 39, 28, 10, ROSE)
        + path("M-96 0L-57 -14H61V14H-57Z", SAND)
        + fill("M-90 0L-57 -12V4L-60 8Z", PAPER)
        + path("M-59 -14H62V14H-59Q-65 9 -57 5Q-65 0 -57 -5Q-65 -9 -59 -14Z", color)
        + fill("M-57 6H54V12H-58Q-62 9 -57 6Z", side)
        + line("M-54 -7H53", PAPER, 3.5)
        + line("M-57 5H52", INK, 1.9)
        + path("M-96 0L-79 -6Q-73 0 -79 6Z", INK)
        + box(51, -15, 20, 30, 2, SILVER)
        + glint(61, -6, 0.65)
        + line("M57 6V10M65 6V10", SLATE, 2)
        + glint(82, -7, 0.67)
    )


def pen():
    return (
        path("M-104 0L-72 -14V14Z", GOLD)
        + dot(-88, 0, 3)
        + line("M-103 0H-88", INK, 2)
        + box(-74, -11, 36, 22, 4, NAVY)
        + box(-49, -15, 137, 30, 9, BLUE)
        + box(-60, -16, 15, 32, 3, GOLD)
        + box(25, -19, 74, 38, 9, TEAL)
        + box(23, -19, 10, 38, 3, GOLD)
        + line("M-39 -8H18M40 -12H89", SKY, 3.5)
        + path("M90 -7V4H46Q36 4 42 -5L80 -7Z", GOLD, INK, 2.6)
        + glint(-23, -8, 0.9)
    )


def eraser():
    return (
        box(-73, -40, 146, 84, 19, BERRY)
        + box(-73, -43, 146, 69, 17, ROSE)
        + box(-33, -43, 85, 87, 3, NAVY)
        + box(-33, -43, 85, 69, 3, BLUE)
        + fill("M-31 -41H-15L12 24H-5Z", SKY)
        + fill("M-9 -41H-1L26 24H18Z", SKY)
        + box(-32, 26, 83, 8, 0, "#274573", None)
        + star(18, -9, 19, BUTTER)
        + glint(-54, -31, 0.85)
        + glint(36, -35, 0.8)
    )


def crayon(color=CORAL, side=BERRY, wrapper=ROSE):
    return (
        path("M-66 -15L-90 -6Q-96 0 -90 6L-66 15H78Q82 15 82 9V-9Q82 -15 78 -15Z", color)
        + line("M-65 -15V15", INK, 2.3)
        + line("M-78 -3L-70 -7", PAPER, 3)
        + fill("M-63 7H80V12H-63Z", side)
        + box(-51, -16, 115, 32, 3, wrapper)
        + line("M-41 -15V15M54 -15V15", INK, 3)
        + oval(6, 0, 26, 9, color, INK, 2)
        + glint(7, -3, 0.76)
    )


def backpack(color=CORAL, side=BERRY, trim=GOLD):
    return (
        box(-21, -76, 42, 38, 14, side)
        + box(-12, -68, 24, 22, 7, PAPER)
        + box(-76, -5, 152, 69, 16, side)
        + box(-76, 14, 152, 12, 3, trim)
        + box(-63, -60, 126, 135, 35, side)
        + box(-63, -60, 118, 129, 33, color)
        + path("M-49 -4V-16Q-50 -45 -17 -45H12Q41 -45 41 -16V-6", None, INK, 3.2)
        + box(-50, -16, 10, 20, 4, trim, INK, 2.5)
        + box(-23, -35, 39, 26, 6, PAPER, INK, 2.6)
        + star(-4, -22, 8.5, trim, INK, 1.8)
        + line("M-58 50Q-54 68 -33 68H29Q45 68 52 53", side, 4)
        + box(-48, 5, 88, 55, 13, side)
        + box(-48, 2, 88, 52, 13, trim)
        + line("M-47 18H39", INK, 3)
        + box(15, 18, 10, 18, 4, SNOW, INK, 2.5)
        + glint(-21, -52, 1.2)
        + glint(-30, 10, 0.9)
    )


def book(color=TEAL, accent=MINT, mark="star"):
    face = (
        star(3, -9, 25, GOLD) if mark == "star" else label(mark, 4, -9, min(1.7, 69 / (18 * len(mark))), SNOW)
    )
    return (
        box(-58, -65, 116, 140, 10, color)
        + box(-58, 44, 111, 27, 9, PAPER)
        + line("M-44 63H50", SAND, 2)
        + box(-58, -71, 116, 125, 9, accent)
        + box(-58, -71, 22, 125, 7, color)
        + line("M-36 -70V53", INK, 3)
        + glint(-10, -61, 1.6)
        + path("M17 56V83L26 77L35 83V56Z", CORAL, INK, 2.8)
        + line("M-18 32H35", color, 4)
        + face
    )


def open_book():
    return (
        box(-92, -46, 184, 114, 8, TEAL)
        + path("M0 -36Q-26 -63 -84 -54V55Q-34 44 0 65Q34 44 84 55V-54Q26 -63 0 -36Z", PAPER)
        + fill("M-80 -50Q-24 -57 -5 -32V53Q-39 34 -80 48Z", SNOW)
        + line("M0 -36V64", INK, 3)
        + "".join(line(f"M-69 {y}q25 -4 53 8M16 {y + 8}q28 -12 53 -8", SILVER, 4) for y in (-29, -11, 7, 25))
        + path("M42 -52V-12L51 -20L61 -15V-55Z", CORAL, INK, 2.6)
    )


def pencil_case():
    return (
        box(-95, -62, 190, 84, 23, TEAL)
        + box(-85, -53, 170, 63, 18, MINT, INK, 2.6)
        + star(-62, -30, 12, BUTTER, INK, 2)
        + at(pencil(), -1, -2, 0.88, -9)
        + at(pencil(CORAL, BERRY), -3, 14, 0.9, -4)
        + box(-100, 12, 200, 58, 18, NAVY)
        + box(-100, 8, 200, 53, 18, BLUE)
        + line("M-99 34H98", INK, 3.3)
        + line("M-90 26H90", SKY, 2.2)
        + box(50, 31, 29, 13, 5, GOLD)
        + dot(57, 37.5, 2.6)
        + glint(-70, 18, 1.3)
    )


def palette(color):
    # A brush making a swatch. Keep only the paint itself saturated.
    return (
        path(
            "M-106 31L-85 -23Q-72 -25 -74 -39L77 -31L68 -23L99 -21L81 -7L94 -3L68 38L47 35"
            "L58 43L-103 47L-89 34Z",
            color,
            INK,
            2.5,
        )
        + fade(line("M-90 19L-68 -30M-66 26L-51 -9M62 -14L52 8", SNOW, 4), 0.24)
        + line("M-106 55L-45 52M-60 -46L-22 -44", color if color != SNOW else SILVER, 4)
        + dot(-99, -36, 7, color, INK, 2.4)
        + dot(93, 42, 5, color, INK, 2.4)
        + at(
            path("M-27 0C-6 -1 -14 -21 12 -13Q25 0 12 11Q-14 13 -27 0Z", color)
            + line("M-8 -2L3 -8", SNOW, 2.4)
            + path("M21 -7L115 -5Q128 0 115 5L21 7Z", SAND)
            + path("M10 -14L40 -11V11L10 14Z", SILVER)
            + line("M16 -8H35", SNOW, 3),
            18,
            -12,
            1,
            -35,
        )
    )


def school():
    windows = "".join(
        box(x, y, 15, 21, 2, SKY, INK, 2.5) + line(f"M{x} {y + 9}h15", INK, 2)
        for x in (-93, -69, 53, 78)
        for y in (-17, 24)
    )
    return (
        box(-108, -30, 216, 99, 4, BUTTER)
        + box(-114, -39, 228, 13, 4, CORAL)
        + windows
        + line("M0 -66V-89", INK, 3)
        + path("M0 -89L30 -81L0 -73Z", CORAL, INK, 2.7)
        + path("M-45 72V-36L0 -68L45 -36V72Z", PAPER)
        + path("M-55 -37L0 -78L55 -37L49 -28L0 -63L-49 -28Z", CORAL)
        + ring(0, -22, 19, SNOW)
        + line("M0 -34V-22L10 -18", INK, 3)
        + box(-22, 11, 44, 58, 3, TEAL)
        + line("M0 12V69", INK, 3)
        + dot(-7, 46, 2.7, GOLD)
        + dot(7, 46, 2.7, GOLD)
        + box(-34, 63, 68, 10, 3, SILVER, INK, 2)
        + box(-43, 71, 86, 8, 3, SNOW, INK, 2)
        + line("M-123 70H-45M45 70H123", INK, 3)
    )


def plates():
    ruled = (
        box(-82, -54, 164, 108, 6, SNOW, SLATE, 2)
        + "".join(line(f"M-77 {y}H78", SKY, 1.2) for y in range(-36, 52, 14))
        + line("M-54 -51V51", ROSE, 2)
    )
    sets = {
        "ruler": card(
            at(ruled, 0, 0, 1, -9)
            + at(ruler(), -3, 0, 1.12, -23)
            + spark(87, 30, 17, GOLD)
            + rays(-100, -23, -135, 0.85),
            "mint",
            82,
            78,
        ),
        "pencil": card(
            line("M-105 71q25 -17 33 0t25 -2t28 0", SLATE, 2.7)
            + at(pencil(), 0, 3, 1.25, -33)
            + rays(-89, 26, -128, 0.8),
            "pool",
            74,
            83,
        ),
        "eraser": card(
            line("M-85 4q-36 32 -13 16t-10 25t19 -3t-19 24t42 -7", SLATE, 2.9)
            + at(eraser(), 6, -2, 1.1, -22)
            + line("M73 38l8 3M87 53l6 -1M54 54l5 1", BERRY, 4.3)
            + spark(110, -30, 14),
            "butter",
        ),
        "crayon": card(
            at(crayon(BLUE, NAVY, SKY), -9, -39, 0.99, -13)
            + at(crayon(TEAL, TEAL, MINT), -1, 1, 0.99, -13)
            + at(crayon(), 7, 41, 0.99, -13),
            "butter",
            88,
            81,
        ),
        "pen": card(
            line("M-112 67Q-45 48 -64 36C-89 33 -56 93 11 64", BLUE, 3.2)
            + at(pen(), 2, 1, 1.11, -31)
            + spark(89, 32, 14, GOLD),
            "lilac",
        ),
        "book": card(at(book(), 0, -3, 1, -12), "butter"),
        "dictionary": card(at(book(BERRY, CORAL, "A-Z"), 0, -3, 1, -10), "pool"),
        "notebook": card(
            at(
                book(PLUM, LILAC, "...")
                + "".join(box(-66, y, 20, 7, 3, SILVER, INK, 2.4) for y in range(-55, 47, 19)),
                0,
                0,
                1,
                8,
            ),
            "mint",
        ),
        "pencil_box": card(at(pencil_case(), 0, -2, 1, -8), "peach", 92, 80),
        "bag": card(at(backpack(), 0, -2, 1, -6), "pool"),
        "schoolbag": card(backpack(BLUE, NAVY, MINT), "butter"),
        "school": card(school(), "pool", 111, 79),
    }
    colors = {
        "red": "#ec3542",
        "green": "#239958",
        "yellow": "#ffdb2a",
        "blue": "#2879ec",
        "black": "#212430",
        "brown": "#915331",
        "white": SNOW,
        "orange_color": "#ff8d19",
        "purple": "#9346cc",
    }
    for name, color in colors.items():
        sets[name] = card(palette(color), "pool" if name != "blue" else "butter", 0)
    return sets
