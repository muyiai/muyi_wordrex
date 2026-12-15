"""School clubs, concerts, athletics, academic levels and occupations."""

from .clothes import tee, tote
from .counting import tick
from .everyday import balloons, mic
from .food import cake
from .home import note
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    COCOA,
    CORAL,
    GOLD,
    INK,
    NAVY,
    ORANGE,
    PAPER,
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
    fade,
    fill,
    flip,
    glint,
    heart,
    line,
    oval,
    paper,
    path,
    ring,
    shine,
    spark,
    star,
)
from .lettering import label
from .people import bust, head, person
from .school import open_book, school
from .sports import basketball, finish, medal
from .stories import sprinkles
from .study import blackboard, building, diploma, graduate, paper_sheet, stack
from .timepieces import calendar
from .travel import house, map_sheet
from .voices import speech, team


def piano():
    return (
        box(-88, -63, 176, 98, 10, NAVY)
        + box(-98, -73, 196, 15, 5, INK)
        + box(-92, 2, 184, 73, 6, NAVY)
        + box(-72, 50, 144, 26, 1, SLATE)
        + box(-102, -3, 204, 48, 4, PAPER)
        + "".join(line(f"M{x} -2V44", INK, 2.1) for x in range(-85, 90, 17))
        + "".join(box(x - 5, -2, 10, 26, 1, INK, None) for x in (-85, -68, -34, -17, 0, 34, 51, 85))
        + box(-49, -51, 98, 43, 3, SNOW)
        + line("M0 -49V-10", SLATE, 2)
        + at(note(), -22, -29, 0.32)
        + at(note(), 23, -29, 0.32)
    )


def guitar():
    return at(
        path("M-17 -7C-58 -19 -44 12 -48 18C-78 35 -91 87 -34 84Q19 87 4 45Q23 25 4 12Z", SAND)
        + path("M-27 19L25 -76L36 -71L-12 27Z", WOOD)
        + box(18, -84, 25, 29, 5, ORANGE)
        + ring(-24, 29, 17, COCOA)
        + ring(-24, 29, 11, INK)
        + line("M-42 60L32 -74M-35 64L36 -70", BUTTER, 1.8)
        + line("M-51 56L-31 69", INK, 6)
        + shine(-64, 44, -48),
        10,
        0,
        0.97,
    )


def curtain():
    side = (
        path("M-161 -101H-38Q-57 -9 -115 19Q-74 39 -71 84H-163Z", CORAL)
        + path("M-162 -100H-74Q-88 -39 -126 4Q-110 49 -102 83H-163Z", BERRY)
        + line("M-94 -65Q-94 -30 -128 0M-143 32L-133 66", ROSE, 5)
        + box(-163, 8, 54, 15, 3, GOLD)
        + line("M-118 20L-104 42", GOLD, 6)
    )
    return (
        paper("night", False)
        + fill("M-23 -100L-96 65H96L23 -100Z", SLATE)
        + box(-160, 60, 320, 40, 0, WOOD, None)
        + oval(0, 64, 99, 13, BUTTER, None)
        + side
        + flip(side)
        + path("M-163 -104H163V-75Q95 -49 52 -78Q0 -40 -52 -78Q-111 -51 -163 -75Z", BERRY)
        + line("M-163 -72Q-111 -47 -52 -74Q0 -36 52 -74Q109 -48 163 -72", GOLD, 3.5)
    )


def mask(happy=True):
    return (
        path("M-43 -49Q-4 -36 43 -49Q52 33 0 51Q-49 34 -43 -49Z", GOLD if happy else SKY)
        + path("M-31 -19Q-18 -26 -7 -10Q-22 -2 -31 -19ZM31 -19Q18 -26 7 -10Q22 -2 31 -19Z", INK)
        + (path("M-21 10Q0 21 21 10Q0 54 -21 10Z", SNOW) if happy else line("M-20 28Q0 2 20 28", NAVY, 7))
        + glint(-26, -34, 0.87, 8)
    )


def weights():
    return (
        box(-113, -7, 226, 14, 4, SILVER)
        + "".join(
            box(x - 14, -h, 28, h * 2, 7, c)
            for x, h, c in [(-91, 29, BLUE), (-62, 49, TEAL), (91, 29, BLUE), (62, 49, TEAL)]
        )
        + glint(-62, -25, 0.8, -90)
        + glint(62, -25, 0.8, -90)
    )


def justice():
    tray = path("M-35 14L0 -38L35 14Z", None, INK, 2.8) + path("M-36 14H36Q33 42 0 42Q-32 42 -36 14Z", GOLD)
    return (
        line("M0 -61V65M-75 -37H75M-37 67H37", INK, 9)
        + at(tray, -69, 0)
        + at(tray, 69, 0)
        + ring(0, -42, 11, GOLD)
        + ring(0, -63, 6, ORANGE)
    )


def profession():
    return (
        path("M-54 72Q-53 29 -15 24L12 24Q59 29 54 72Z", NAVY)
        + path("M-25 29L-1 68L22 28Z", SNOW)
        + path("M-4 46H4L6 59L0 69L-6 59Z", BERRY)
        + at(head("woman", "smile", glasses=True), -2, -11, 1.01)
    )


def bicycle():
    return (
        ring(-53, 26, 31, None, INK, 6)
        + ring(55, 26, 31, None, INK, 6)
        + line("M-53 26L-23 -17L-3 26H-53M-23 -17L32 -20L-3 26M55 26L23 -43H50M-40 -29H-18", TEAL, 6)
        + dot(-3, 26, 8)
        + line("M-32 -29L-21 -14", INK, 4)
    )


def scholar(senior):
    steps = box(-104, 39, 70, 35, 5, SAND) + box(-34, 5, 70, 69, 5, GOLD) + box(36, -29, 70, 103, 5, TEAL)
    for i, who in enumerate(("boy", "student", "teacher")):
        if senior:
            face = bust(who)
        else:
            face = bust(("friend", "sister", "teenager")[i])
        selected = i == (2 if senior else 0)
        steps += at(face if selected else fade(face, 0.42), -70 + 70 * i, 4 - i * 34, 0.5)
    return card(
        steps + arrow(127 if senior else -127, -58 if senior else 5, 180 if senior else 0, 0.81),
        "pool",
        117,
        79,
    )


def meeting():
    return (
        at(team("teacher", "father", "woman"), 0, -25, 0.93)
        + box(-121, 25, 242, 50, 7, SAND)
        + at(paper_sheet(), -63, 49, 0.3, 90)
        + at(paper_sheet(), 61, 49, 0.3, 90)
        + at(mic(), 0, 34, 0.27)
    )


def plates():
    players = (
        at(bust("brother", "laugh"), -77, 0, 0.87)
        + at(bust("friend", "wow"), -5, -16, 0.99)
        + at(bust("girl", "laugh"), 68, 2, 0.86)
        + at(guitar(), -80, 31, 0.54, 16)
        + at(mic(), -6, 42, 0.51)
        + at(piano(), 80, 42, 0.44)
        + at(note(), -46, -75, 0.46, 8)
        + at(note(), 99, -57, 0.52, -7)
    )
    poster = (
        box(-70, -78, 140, 156, 7, NAVY)
        + label("LIVE", 0, -48, 1.34, BUTTER)
        + at(guitar(), 0, 7, 0.48, 14)
        + label("7 PM", 3, 58, 0.87, SNOW)
    )
    college = (
        at(school(), 0, -8, 0.74) + at(bust("friend"), -89, 29, 0.77) + at(bust("student"), 86, 31, 0.74)
    )
    notice = box(-116, -79, 232, 44, 10, PAPER) + label("WELCOME", 0, -58, 1.08, TEAL, 4)
    flags = at(finish(), 64, 8, 0.81) + at(person("teenager", "laugh", "run"), -21, 1, 0.94)
    band = card(players + sprinkles(), "butter", 120, 81)
    triptych = (
        at(blackboard(label("ABC", 0, -3, 1.07, SNOW)), -75, -26, 0.55)
        + at(building("GYM"), 62, -4, 0.57)
        + at(stack(), -23, 45, 0.62)
    )
    desk = (
        at(blackboard(label("A+B", 0, 0, 1.63, BUTTER)), 44, -15, 0.81)
        + at(person("teacher", pose="give"), -71, -4, 0.94)
        + line("M-25 -3L10 -25", COCOA, 5)
    )
    athlete = at(person("brother", "smile", "run"), 76, 23, 0.69)
    tri = (
        at(bicycle(), -13, -38, 0.71)
        + athlete
        + at(head("girl"), -88, 19, 0.52)
        + line(
            "M-141 38Q-127 23 -113 38T-85 38T-57 38T-29 38M-141 54Q-127 39 -113 54T-85 54T-57 54T-29 54",
            BLUE,
            5,
        )
        + arrow(71, -50, 43, 0.73)
        + arrow(-98, -34, -40, 0.73)
        + arrow(6, 55, 180, 0.65)
    )
    judge = at(person("man", "flat", (-35, 6, 48, -44)), -58, 6, 0.87) + box(-25, -76, 30, 44, 3, CORAL)
    headband = at(bust("sister"), -47, 11, 1.07) + path("M-88 -3Q-36 -10 -7 -1L-6 -16Q-41 -22 -88 -16Z", GOLD)
    return {
        "senior": scholar(True),
        "junior": scholar(False),
        "piano": card(piano() + at(note(), 125, -47, 0.43, 9), "pool", 110, 80),
        "band": band,
        "stage": curtain() + at(mic(), 0, 12, 0.72),
        "curtain": curtain() + arrow(49, -3, -6, 0.97, GOLD) + arrow(-49, -3, 186, 0.97, GOLD),
        "drama": curtain() + at(mask(False), 44, -5, 0.95, 17) + at(mask(), -31, 12, 1.04, -13),
        "character": card(
            at(open_book(), -2, 13, 1) + at(mask(), 0, -29, 0.97, -12) + spark(73, -56, 20, ORANGE),
            "mint",
            106,
            84,
        ),
        "scene": curtain() + at(house(), 26, 10, 0.71) + at(person("girl", "wow", "wave"), -54, 20, 0.62),
        "poster": card(
            at(poster, 0, 1, 1, -6) + ring(11, -75, 7, CORAL) + at(note(), 96, -1, 0.56, 9), "mint", 0
        ),
        "gym": card(at(building("GYM"), -18, -12, 0.81) + at(weights(), 35, 40, 0.72), "mint", 107, 81),
        "facility": card(triptych, "pool", 0),
        "orientation": card(
            at(map_sheet(), 60, 15, 0.77)
            + at(person("student", "smile", "explain"), -70, 4, 0.87)
            + at(speech("HI"), 4, -54, 0.67),
            "mint",
            113,
        ),
        "orientation_day": card(at(college, 0, 29, 0.83) + notice, "pool", 99, 88),
        "committee": card(meeting(), "mint", 124, 81),
        "lawyer": card(at(profession(), -53, 0, 1.1) + at(justice(), 63, 4, 0.72), "pool", 110, 82),
        "court": card(at(building("LAW", NAVY), 0, 1, 1) + at(justice(), 0, 40, 0.56), "lilac", 110, 83),
        "career": card(
            at(graduate(), -79, 1, 0.81) + arrow(-7, 0, 0, 0.82) + at(profession(), 62, -6, 1.12),
            "mint",
            103,
            83,
        ),
        "professional": card(
            headband + at(basketball(), 50, 29, 0.76) + at(medal(), 48, -47, 0.49), "butter", 101
        ),
        "charity": card(
            at(building("A"), -17, 3, 1.04) + heart(-17, -20, 25) + at(tote(), 74, 42, 0.54), "pool", 105, 82
        ),
        "volunteer": card(
            at(person("woman", "smile", "wave"), 0, 3, 1.03)
            + heart(0, 13, 15)
            + star(-92, -41, 19)
            + star(79, -25, 15),
            "mint",
            75,
            85,
        ),
        "authority": card(
            at(meeting(), 0, 14, 0.88) + at(head("father"), 0, -38, 1.02) + arrow(-1, -80, 90, 0.53),
            "lilac",
            108,
            84,
        ),
        "talent": card(
            at(piano(), -2, 34, 0.64)
            + at(head("girl", "laugh"), 0, -28, 0.88)
            + at(note(), 85, -33, 0.69)
            + star(-81, -28, 17),
            "pool",
            94,
            84,
        ),
        "event": card(at(calendar(star(0, 9, 26)), -59, 2, 0.89) + at(balloons(), 73, -4, 0.83), "pool", 96),
        "observe": card(
            at(bust("friend", "laugh"), -66, 0, 0.81)
            + at(bust("sister", "laugh"), 60, 0, 0.88)
            + at(cake(), -2, 37, 0.62)
            + sprinkles(),
            "rose",
            113,
        ),
        "triathlon": card(tri, "pool", 0),
        "series": card(
            "".join(at(tee(c, str(i + 1)), -90 + i * 90, -7, 0.5) for i, c in enumerate([TEAL, CORAL, BLUE]))
            + line("M-91 49H93", SLATE, 3)
            + arrow(90, 49, 0, 0.68),
            "butter",
            0,
        ),
        "disqualify": card(
            judge + at(person("boy", "sad"), 65, 8, 0.86) + tick(91, 47, 0.6, False), "peach", 103
        ),
        "performance": card(
            flags + star(-94, -32, 17) + star(-106, 11, 17) + star(-88, 50, 17), "mint", 111, 79
        ),
        "professor": card(desk + at(graduate(), 67, 33, 0.56), "butter", 95, 78),
        "expert": card(
            at(bust("teacher", glasses=True), -40, 8, 1.02)
            + at(diploma(), 65, 12, 0.75)
            + star(-105, -48, 20),
            "mint",
            112,
        ),
        "tradition": card(
            at(bust("grandmother"), -55, 13)
            + at(bust("girl"), 55, 28, 0.76)
            + at(lantern(), 0, -35, 0.57)
            + at(lantern(), -111, -44, 0.42)
            + at(lantern(), 111, -44, 0.42),
            "butter",
            105,
        ),
        "generation": card(
            at(bust("grandfather", beard=True), -84, -1, 0.87)
            + at(bust("father"), 0, 7, 0.85)
            + at(bust("boy"), 80, 26, 0.65)
            + line("M-84 -56V-71H78V-19M0 -70V-38", TEAL, 3.7),
            "pool",
            123,
        ),
    }


def lantern():
    return (
        line("M0 -84V-44M0 42V77", WOOD, 5)
        + box(-19, -57, 38, 114, 6, GOLD)
        + oval(0, 0, 57, 47, BERRY)
        + oval(0, 0, 34, 47, CORAL)
        + line("M0 -46V46", GOLD, 3)
        + box(-24, -59, 48, 12, 4, GOLD)
        + box(-24, 47, 48, 12, 4, GOLD)
        + line("M-9 64L-14 79M9 64L14 79", ORANGE, 4)
    )
