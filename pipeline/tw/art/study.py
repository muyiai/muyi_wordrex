"""School subjects, books, classroom props and a few illustrated study skills."""

from .animals import portrait
from .counting import talk, tick
from .home import shelf, table
from .ink import (
    BERRY,
    BLUE,
    CORAL,
    GOLD,
    INK,
    LILAC,
    LIME,
    MINT,
    NAVY,
    ORANGE,
    PAPER,
    PINE,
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
    dot,
    fade,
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
from .people import bust, head, person
from .school import backpack, book, open_book, pencil, school
from .timepieces import clock


def paper_sheet(title="", color=TEAL, check=False):
    corner = path("M-50 -64H23L50 -37V67H-50Z", SNOW)
    top = (
        label(title, 0, -27, min(1, 73 / (len(title) * 18)), color, 3.7)
        if title
        else box(-36, -35, 58, 12, 2, color, None)
    )
    return (
        corner
        + path("M24 -64V-37H50Z", SKY, INK, 2.6)
        + top
        + line("M-36 -5H34M-36 9H28M-36 23H31M-36 37H8M-36 51H-5", SILVER, 4)
        + (tick(29, 42, 0.45) if check else "")
    )


def globe():
    return (
        line("M0 32V63M-31 67H31", INK, 9)
        + path("M-55 -55A75 75 0 1 0 69 -29", None, NAVY, 5)
        + ring(0, -11, 59, SKY)
        + path(
            "M-53 -32L-35 -53L-18 -60L-4 -46L-17 -27L-30 -25L-23 -15L-4 -12L7 -2L-11 12"
            "L-21 33L-30 6L-40 -6L-37 -17Z",
            LIME,
            PINE,
            2.5,
        )
        + path("M11 -56L31 -58L50 -39L48 -24L34 -16L27 -26L10 -23L17 -37L3 -42Z", MINT, PINE, 2.5)
        + path("M35 -2L46 5L35 23L26 19L20 4Z", LIME, PINE, 2.5)
        + line("M-45 0Q-44 10 -36 17", SNOW, 3.4)
        + glint(2, -60, 0.9)
    )


def flask(color=MINT):
    return (
        path("M-18 -62V-11L-56 46Q-65 63 -46 63H47Q65 63 56 46L18 -11V-62Z", SNOW)
        + path("M-28 11Q-18 5 0 11Q15 19 29 13L51 49Q56 57 45 57H-45Q-55 56 -50 48Z", color, None)
        + box(-25, -65, 50, 12, 5, SILVER)
        + line("M-10 -42H1M-10 -28H-4M-10 -14H1", SLATE, 3)
        + ring(-16, 37, 6, None, SNOW, 3)
        + dot(8, 25, 4, SNOW)
        + dot(19, 43, 6, SNOW)
        + ring(16, -79, 7, color, INK, 2.4)
        + ring(38, -57, 5, color, INK, 2.3)
    )


def blackboard(content):
    return (
        box(-112, -58, 224, 117, 6, SAND)
        + box(-105, -51, 210, 102, 3, "#236d68", INK, 2.4)
        + content
        + box(42, 43, 26, 8, 2, SNOW, INK, 1.7)
        + box(73, 38, 27, 13, 2, CORAL, INK, 1.7)
    )


def scroll():
    return (
        path("M-72 -49Q-53 -63 -40 -51L52 -58V45Q12 39 -52 56L-72 54Z", PAPER)
        + box(-79, -68, 21, 135, 8, SAND)
        + box(44, -71, 21, 125, 8, SAND)
        + line("M-40 -31L27 -39M-40 -16L20 -23M-40 -2L28 -9M-40 12L16 7", WOOD, 3.4)
        + box(5, 13, 20, 17, 2, CORAL, INK, 2.3)
    )


def lens(x=0, y=0, s=1, a=-8):
    return at(
        line("M24 21L70 70", INK, 14)
        + line("M40 39L70 70", GOLD, 7)
        + fade(dot(0, 0, 41, SNOW), 0.26)
        + ring(0, 0, 43, None, INK, 9)
        + ring(0, 0, 43, None, TEAL, 4.5)
        + line("M-28 -14Q-23 -26 -12 -29", SNOW, 5),
        x,
        y,
        s,
        a,
    )


def bulb():
    return (
        box(-17, 24, 34, 42, 11, SLATE)
        + box(-23, 19, 46, 34, 9, SILVER)
        + path("M-20 28C-20 11 -50 8 -50 -23A50 50 0 1 1 50 -23C50 8 20 11 20 28Z", GOLD)
        + line("M-10 27L-18 -13L0 -1L18 -13L10 27", WOOD, 3.6)
        + line("M-18 39H19M-13 48H12", SLATE, 3)
        + line("M-32 -30Q-32 -48 -12 -53", SNOW, 6)
        + rays(-60, -27, 185, 1, ORANGE)
        + rays(60, -27, -5, 1, ORANGE)
    )


def art_palette():
    return (
        path(
            "M21 -60C-54 -86 -106 -7 -62 42Q-32 74 -7 60Q14 46 -2 27C-17 -1 69 49 75 -3Q75 -43 21 -60Z", SAND
        )
        + ring(-29, 13, 13, PAPER)
        + "".join(
            ring(x, y, 10, c, INK, 2.4)
            for x, y, c in [
                (-50, -15, CORAL),
                (-21, -39, GOLD),
                (12, -41, LIME),
                (42, -24, TEAL),
                (51, 1, PLUM),
            ]
        )
        + at(
            line("M-57 0H60", INK, 12)
            + line("M-57 0H60", GOLD, 6)
            + path("M-50 -8Q-70 -21 -86 0Q-63 15 -50 8Z", CORAL)
            + box(-51, -8, 22, 16, 2, SILVER),
            33,
            18,
            1,
            -50,
        )
    )


def diploma():
    return (
        path("M-74 -27H72V28H-74Q-91 -1 -74 -27Z", PAPER)
        + oval(72, 0, 11, 27, SNOW)
        + box(-11, -28, 22, 56, 4, BERRY)
        + path("M-9 6L-25 47L-11 42L0 52L5 19L14 49L22 39L36 44L16 2Z", CORAL)
        + ring(1, 1, 19, GOLD)
        + star(1, 1, 10, PAPER, INK, 1.8)
    )


def graduate():
    return (
        at(bust("student"), 0, 18, 0.94)
        + box(-36, -34, 72, 23, 5, NAVY)
        + path("M-64 -40L0 -62L64 -40L0 -19Z", INK)
        + line("M0 -40L49 -29V-5", GOLD, 3.4)
        + ring(49, -4, 5, GOLD, INK, 2.5)
    )


def stack():
    return "".join(
        at(
            box(-73, -14, 146, 28, 6, c)
            + box(-68, -8, 127, 16, 4, PAPER, INK, 2.2)
            + line("M-54 0H37", SAND, 2),
            x,
            y,
            1,
            a,
        )
        for x, y, c, a in [(2, 44, TEAL, 0), (-7, 16, GOLD, -2), (7, -12, CORAL, 2), (-2, -40, BLUE, -3)]
    )


def badge(mark):
    return (
        box(-50, -59, 100, 118, 10, PAPER)
        + box(-50, -59, 100, 24, 6, TEAL)
        + mark
        + line("M-29 41H28", SLATE, 4)
    )


def abc():
    return "".join(
        at(
            box(-27, -32, 54, 64, 8, c) + label(ch, 0, 0, 1.95, SNOW, 3.8),
            60 * (i - 1),
            9 * (i % 2),
            1,
            (i - 1) * 8,
        )
        for i, (ch, c) in enumerate(zip("ABC", [BLUE, CORAL, TEAL]))
    )


def building(tag, color=TEAL):
    return (
        at(school(), 0, 3, 0.96)
        + box(-40, -42, 80, 40, 6, color)
        + label(tag, 0, -22, min(1.18, 70 / (18 * len(tag))), SNOW, 3.5)
    )


def test_form():
    return (
        box(-56, -69, 112, 138, 7, PAPER)
        + box(-50, -60, 100, 122, 5, SNOW)
        + label("A+", 1, -37, 1.22, CORAL, 3.7)
        + line("M-36 -7H9M-36 12H0M-36 31H7M-36 49H-13", SILVER, 4)
        + line("M14 -8L20 -3L33 -16M14 13L20 18L33 5M14 32L20 37L33 24", PINE, 3.6)
    )


def character():
    return line("M0 -32V32M-30 -19H30V13H-30Z", SNOW, 5) + line("M-13 -12H-6", MINT, 2)


def plates():
    chalk = blackboard(label("1+2=3", 19, -6, 1.5, SNOW, 2.9))
    classbg = at(blackboard(label("ABC", 15, 0, 1.5, SNOW)), 0, -29, 0.86)
    classroom = classbg + at(table(True), -52, 23, 0.52) + at(table(True), 57, 23, 0.52)
    cap = graduate()
    group = {
        "student": card(at(person("student"), 0, 0, 1) + at(backpack(), -49, 22, 0.59), "butter", 75),
        "teacher": card(
            at(chalk, 24, -15, 0.89)
            + at(person("teacher", pose="give"), -70, 6, 0.94)
            + line("M-22 3L13 -19", SAND, 5),
            "butter",
            92,
        ),
        "subject": card(at(stack(), -30, 16, 0.93) + at(globe(), 66, -21, 0.78), "peach", 94),
        "math": card(chalk, "mint", 100, 68),
        "science": card(at(flask(), 0, 8) + spark(-48, -40, 15) + spark(63, -22, 15), "lilac"),
        "chemical": card(at(flask(), -50, 12, 0.82) + at(flask(LILAC), 53, 7, 0.94), "mint", 98),
        "history": card(at(scroll(), 0, 0, 1, -9), "mint", 86),
        "chinese": card(
            blackboard(at(character(), 0, -9, 0.88) + at(open_book(), 0, 52, 0.54)), "butter", 98
        ),
        "geography": card(at(globe(), 0, 0, 1.08, -7), "butter"),
        "english": card(abc(), "mint", 95, 51),
        "in_english": card(
            at(person("girl", pose="explain"), -63, 3, 0.92)
            + at(talk(label("HELLO", 0, 0, 0.83, BLUE, 3.2)), 51, -29, 1.35),
            "pool",
            94,
        ),
        "spell": card(
            at(portrait("cat"), 0, -38, 0.62)
            + "".join(
                at(box(-24, -25, 48, 51, 6, c) + label(ch, 0, 0, 1.56, SNOW, 3.6), (i - 1) * 57, 39)
                for i, (ch, c) in enumerate(zip("CAT", (TEAL, BLUE, CORAL)))
            ),
            "butter",
            92,
            84,
        ),
        "using": card(
            at(pencil(), -49, -37, 0.74, -24) + at(paper_sheet("ABC"), 55, 9, 0.84, 7), "mint", 100
        ),
        "hb": card(
            at(pencil() + label("HB", 10, -1, 0.41), 0, 0, 1.17, -23) + lens(10, -6, 0.69), "peach", 83
        ),
        "test": card(at(test_form(), -12, 0, 1, -13) + at(pencil(), 66, 6, 0.87, -65), "lilac", 95),
        "classroom": card(classroom, "butter", 101, 69),
        "class": card(
            classbg
            + at(bust("teacher"), -80, -1, 0.64)
            + at(bust("friend"), -32, 31, 0.78)
            + at(bust("girl"), 35, 31, 0.78)
            + at(bust("boy"), 93, 31, 0.78),
            "pool",
            105,
            87,
        ),
        "lesson": card(
            at(blackboard(label("ABC", 0, 0, 1.7, SNOW)), -20, -16, 0.91) + at(clock(10, 30), 84, 23, 0.78),
            "mint",
            98,
        ),
        "classmate": card(
            at(classroom, 0, -21, 0.86) + at(bust("boy"), -37, 18, 0.92) + at(bust("student"), 39, 18, 0.92),
            "butter",
            94,
        ),
        "graduate": card(at(cap, -14, 5, 1.04) + at(diploma(), 61, 35, 0.56, -18), "mint", 78, 85),
        "journal": card(
            at(book(BERRY, CORAL, "..."), -19, 0, 1, -10) + at(pencil(), 52, 0, 0.95, -61), "pool", 83
        ),
        "library": card(
            at(shelf(), -53, 0, 0.89) + at(shelf(), 54, 0, 0.89) + at(open_book(), 0, 35, 0.71),
            "pool",
            113,
            87,
        ),
        "art": card(art_palette(), "mint"),
        "campus": card(
            at(school(), 0, 6, 0.94) + at(person("boy"), -83, 34, 0.56) + at(person("girl"), 82, 34, 0.56),
            "mint",
            100,
        ),
        "senior_high": card(building("10-12", NAVY), "peach", 100, 83),
        "middle_school": card(building("7-9"), "pool", 100, 83),
        "resource": card(
            at(stack(), -45, 17, 0.92) + at(globe(), 67, -17, 0.77) + at(pencil(), 46, 34, 0.75, -24),
            "butter",
            103,
        ),
        "apply": card(
            at(paper_sheet("...", TEAL, True), -24, 0, 1, -10) + at(pencil(), 56, 9, 0.91, -59), "mint", 87
        ),
        "author": card(
            at(person("aunt", pose="read"), -53, 3, 0.94)
            + at(paper_sheet(), 47, 24, 0.8, 6)
            + at(pencil(), 22, -23, 0.71, -55),
            "mint",
            107,
        ),
        "refer": card(at(open_book(), -15, 10, 1.03) + lens(36, -24, 0.97), "peach", 90),
        "memorise": card(
            at(bust("boy", closed=True), -56, 9, 1.05) + at(talk(label("ABC", 0, 0, 1.19)), 48, -29, 1.36),
            "mint",
            99,
        ),
        "title": card(at(paper_sheet("ABC"), 0, 0, 1.12, -5) + arrow(-89, -25, 0, 0.99), "butter"),
        "hint": card(at(talk(at(bulb(), 0, -3, 0.39)), 0, -9, 1.92), "mint", 86, 84),
        "know": card(at(head("boy", "smile", True), -51, 12, 1.33) + at(bulb(), 59, -15, 0.85), "pool", 92),
        "creative": card(at(art_palette(), -42, 12, 0.89) + at(bulb(), 68, -12, 0.92), "pool", 89),
        "investigate": card(at(paper_sheet(), -22, 1, 1.04, -6) + lens(13, -8, 1.1), "mint"),
        "intelligent": card(at(head("teacher"), -44, 14, 1.3) + at(bulb(), 65, -16, 0.85), "peach", 89),
    }
    return group
