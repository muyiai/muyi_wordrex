"""Short visual stories for idiomatic senses, surprises and feelings."""

from .animals import butterfly, portrait
from .counting import talk, tick
from .everyday import balloons, mountain
from .food import apple, cake
from .home import note, parcel
from .ink import (
    BERRY,
    BLUE,
    CORAL,
    GOLD,
    INK,
    LIME,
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
    cloud,
    dot,
    eyes,
    fill,
    flip,
    glint,
    heart,
    leaf,
    line,
    oval,
    path,
    rays,
    ring,
    smile,
    spark,
    star,
)
from .landscapes import storm, umbrella
from .lettering import label
from .making import lightning
from .people import bust, head, person
from .sports import cup, finish, medal
from .timepieces import clock, flower, sun
from .travel import door
from .voices import hand_over, speech, team, thought, two


def mouse(x=0, y=0, s=1):
    return at(
        line("M-24 22Q-86 6 -50 -13", SLATE, 5)
        + oval(0, 16, 24, 28, SLATE)
        + ring(-19, -23, 16, SILVER)
        + ring(19, -23, 16, SILVER)
        + dot(-19, -23, 9, ROSE)
        + dot(19, -23, 9, ROSE)
        + oval(0, -6, 27, 24, SILVER)
        + eyes(0, -8, 11, 3)
        + dot(0, 0, 4)
        + smile(0, 7, 0.5)
        + line("M-20 13L-42 -6M20 12L37 -8M-13 40L-20 46M17 41L32 39", INK, 4),
        x,
        y,
        s,
    )


def bath():
    return (
        box(-69, 36, 19, 23, 6, SLATE)
        + box(50, 36, 19, 23, 6, SLATE)
        + path("M-107 -12H107Q102 48 61 48H-64Q-98 48 -107 -12Z", PAPER)
        + box(-113, -20, 226, 16, 6, SILVER)
        + oval(0, -18, 109, 16, SKY)
        + cloud(-35, -12, 0.74)
        + cloud(59, -13, 0.8)
        + ring(-69, -43, 8, None, TEAL, 3)
        + ring(-50, -61, 11, None, TEAL, 3)
        + ring(66, -47, 6, None, TEAL, 2.5)
        + line("M-79 12L-73 21Q-68 29 -60 29", SILVER, 4)
    )


def hourglass():
    return (
        box(-50, -72, 100, 14, 4, WOOD)
        + box(-50, 58, 100, 14, 4, WOOD)
        + path("M-38 -58H38Q38 -18 10 0Q37 14 38 58H-38Q-38 16 -9 0Q-39 -19 -38 -58Z", SNOW)
        + fill("M-28 -38H28Q16 -13 0 -5Q-20 -19 -28 -38Z", GOLD)
        + fill("M-34 55Q0 28 34 55Z", SAND)
        + line("M0 -7V16M0 25V29", GOLD, 4)
        + glint(-18, 23, 0.73, -60, SKY)
    )


def shock(who="girl"):
    return (
        at(head(who, "wow"), 0, 10, 1.54)
        + rays(-73, -16, -161, 1.3)
        + rays(69, -18, -17, 1.1)
        + label("!", 77, -59, 1.67, CORAL, 4, 12)
    )


def dots():
    return dot(-17, -2, 4) + dot(0, -2, 4) + dot(17, -2, 4)


def wind():
    return line(
        "M-50 -25H27Q47 -25 43 -41Q39 -52 28 -44M-62 -8H69M-45 10H21Q40 10 33 27Q26 39 15 30", TEAL, 4.1
    )


def sprinkles():
    return "".join(
        at(line("M0 0l5 9", c, 4), x, y, 1, a)
        for x, y, a, c in [
            (-116, -41, 17, PLUM),
            (-69, -52, 23, CORAL),
            (-41, -78, 46, ORANGE),
            (80, -63, 12, TEAL),
            (116, -54, -20, BERRY),
            (92, 1, 39, BLUE),
            (48, -78, -59, PLUM),
            (-91, -8, -3, MINT),
        ]
    )


def plates():
    one_two = (
        at(apple(), -87, 0, 0.76)
        + line("M-34 0H-10V-48H32M-10 0V48H32", INK, 4)
        + arrow(21, -48, 0, 0.61)
        + arrow(21, 48, 0, 0.61)
        + heart(87, -44, 30)
        + lightning(87, 44, 0.58)
    )
    party = (
        at(door(), -98, 0, 0.91)
        + at(portrait("cat"), -122, -18, 0.35)
        + arrow(-114, -72, 180, 0.76)
        + mouse(2, 23, 1.05)
        + mouse(94, 13, 0.97)
        + at(note(), 16, -56, 0.56, 14)
        + at(note(), 98, -53, 0.6, -9)
        + star(46, -23, 10)
    )
    stop = at(person("girl", "flat", "point"), 65, 2, 0.97) + at(person("boy", "smile", "run"), -81, 10, 0.79)
    stop += (
        ring(-7, -37, 30, CORAL)
        + box(-22, -42, 30, 10, 3, SNOW, None)
        + line("M-140 1H-118M-136 17H-108", TEAL, 4)
    )
    keep = (
        at(
            box(-53, -32, 106, 64, 6, PAPER)
            + star(-26, 1, 20)
            + path("M1 -2L16 -17L38 -8L29 18L4 13Z", SILVER),
            -76,
            -6,
            0.93,
        )
        + arrow(1, -4, 0, 0.74)
        + box(46, -33, 63, 80, 7, SLATE)
        + box(36, -45, 84, 14, 5, NAVY)
        + star(61, 6, 14)
        + path("M77 -8L94 -3L89 15L73 17Z", SILVER)
        + tick(109, 50, 0.58, False)
    )
    victory = at(person("friend", "laugh", "cheer"), 33, 6, 0.87) + at(finish(), 107, 12, 0.69)
    breathing = at(bust("girl", "smile", True), -56, -4, 1.17) + at(wind(), 61, 4, 0.81, 0)
    breathing += arrow(51, -41, 180, 0.75, BLUE) + arrow(51, 42, 0, 0.75, MINT)
    return {
        "kill_two_birds_with_one_stone": card(one_two, "mint", 0),
        "when_the_cat's_away": card(party, "butter", 112, 79),
        "hold_your_horses": card(stop, "mint", 118),
        "throw_the_baby_out_with_the_bathwater": card(keep, "peach", 107, 62),
        "bathwater": card(bath() + arrow(26, -55, 106, 0.93), "pool", 103, 64),
        "butterflies_in_one's_stomach": card(
            at(person("boy", "anxious", "clasp"), 0, 4, 1.04)
            + at(butterfly(), -7, 11, 0.36, -16)
            + at(butterfly(), -80, -3, 0.52, -21)
            + at(butterfly(), 76, -38, 0.52, 18)
            + line("M-61 22l-9 9M55 -7l8 9", PLUM, 3.5),
            "lilac",
            64,
            88,
        ),
        "have_a_frog_in_one's_throat": card(
            at(bust("boy", "sad"), -42, 0, 1.23)
            + lightning(-33, 45, 0.29)
            + at(talk(dots()), 67, -36, 0.96)
            + at(portrait("frog"), 66, 33, 0.33)
            + rays(-94, 38, 190, 0.75, CORAL),
            "pool",
            94,
        ),
        "brave_the_elements": storm(False)
        + at(person("brother", "flat", "run"), -8, 26, 0.74)
        + at(umbrella(), -61, -25, 0.83, 4)
        + at(wind().replace(TEAL, PAPER), 90, 18, 0.66),
        "despite": storm(False)
        + at(person("boy", "laugh", "run"), -18, 14, 0.83)
        + at(finish(), 99, 21, 0.66)
        + at(umbrella(), -62, -36, 0.83, 3),
        "one_by_one": card(
            at(door(), 76, 0, 0.92)
            + "".join(
                at(person(w), -108 + i * 61, 25, 0.59) for i, w in enumerate(("friend", "boy", "sister"))
            )
            + arrow(-41, -54, 0, 1.03),
            "pool",
            117,
        ),
        "turn_up": card(
            at(door(), -24, -5, 1)
            + at(person("boy", "laugh", "wave"), 0, 15, 0.78)
            + at(bust("friend", "wow"), 92, 27, 0.85)
            + rays(49, -31, -48, 1.04)
            + label("!", -94, -47, 1.36, CORAL, 4, -14),
            "butter",
            117,
        ),
        "look_forward_to": thought(at(cake(), 0, 0, 0.62) + star(34, -24, 11), "girl", "laugh", "peach"),
        "eagerness": card(
            at(person("brother", "laugh", "stretch"), -49, 6, 0.91)
            + at(cup(), 81, 0, 0.71)
            + rays(38, -44, 211, 0.75)
            + rays(112, -47, -33, 0.87),
            "mint",
            105,
        ),
        "breathe": card(breathing, "mint", 95, 78),
        "calm": card(
            at(bust("student", "smile", True), 0, -8, 1.22)
            + leaf(-64, 13, -62, 1.21, LIME)
            + leaf(68, -15, 39, 1.24, MINT)
            + at(wind(), 79, 38, 0.63),
            "mint",
            86,
        ),
        "pressure": card(
            at(bust("boy", "anxious"), 0, 19, 1.03)
            + arrow(-67, -43, 48, 1.07)
            + arrow(0, -61, 90, 1.02)
            + arrow(67, -43, 132, 1.07),
            "peach",
            80,
            86,
        ),
        "confident": card(
            at(person("sister", "smile", "cheer"), 0, 3, 1.05)
            + rays(-67, -38, -128)
            + rays(67, -38, -51)
            + star(-87, 13, 17)
            + star(90, 15, 18),
            "pool",
            71,
            87,
        ),
        "challenge": card(
            at(mountain(), 38, 16, 0.94)
            + at(finish(), 29, -50, 0.42)
            + at(person("friend", "flat", "run"), -77, 24, 0.63)
            + arrow(-43, -29, -47, 0.9),
            "mint",
            109,
        ),
        "struggle": card(
            path("M-140 73L138 -33V76H-140Z", TEAL)
            + at(person("teenager", "anxious", "run"), -37, -7, 0.64, 11)
            + at(finish(), 103, -48, 0.48)
            + arrow(16, -57, -23, 0.81, GOLD),
            "pool",
            0,
        ),
        "eventually": card(at(hourglass(), -89, -3, 0.72) + arrow(-33, -2, 0, 0.72) + victory, "pool", 105),
        "shock": card(shock(), "peach", 68, 75),
        "freeze": card(
            at(person("boy", "wow", "stretch"), 0, 5, 0.91)
            + line("M-78 -26v47M-87 -19V13M78 -26v47M87 -19V13", BLUE, 4.4)
            + label("!", 64, -60, 1.34, PLUM, 4),
            "pool",
            58,
            79,
        ),
        "anxious": card(
            at(head("girl", "anxious"), -12, 9, 1.48)
            + at(clock(), 76, -41, 0.53, -14)
            + label("?", -92, -25, 1.83, PLUM, 4, -8),
            "lilac",
            78,
        ),
        "impressive": card(
            at(bust("boy", "wow"), -72, 12, 1.01)
            + at(cup(), 57, 6, 0.98)
            + star(84, -63, 15)
            + spark(111, -45, 17, ORANGE),
            "butter",
            109,
        ),
        "amazing": card(
            at(shock("friend"), -42, 24, 0.76)
            + star(65, -20, 47)
            + rays(97, -53, -40, 0.98, ORANGE)
            + spark(103, 18, 14, BLUE),
            "butter",
            0,
        ),
        "admire": card(
            at(person("girl", "laugh", "clasp"), -68, 0, 0.89)
            + at(person("man", "smile", "give"), 57, 0, 0.9)
            + at(medal(), 56, 15, 0.4)
            + star(-13, -55, 16)
            + star(11, -75, 9),
            "mint",
            99,
        ),
        "stare": card(
            at(head("boy", "wow"), -79, 0, 1.12)
            + line("M-23 -8H2M14 -8H29M-23 9H2M14 9H29", TEAL, 3)
            + at(butterfly(), 87, -3, 0.67, 12),
            "pool",
            0,
        ),
        "reaction": card(
            at(balloons(), -88, 0, 0.53) + arrow(-10, 0, 0, 0.69) + at(shock("brother"), 65, 5, 0.69),
            "mint",
            0,
        ),
        "encounter": card(
            at(person("sister", "wow", "run"), -74, 15, 0.76)
            + at(flip(person("boy", "wow", "run")), 70, 15, 0.76)
            + label("!", 0, -54, 1.46, CORAL, 4)
            + arrow(-23, 22, 0, 0.72)
            + arrow(21, 22, 180, 0.72),
            "pool",
            105,
        ),
        "comfort": card(
            at(bust("friend", "sad"), -46, 10, 1.03)
            + at(bust("sister"), 41, 5, 1.08)
            + heart(0, -55, 26)
            + line("M22 61Q-7 53 -25 45", INK, 16)
            + line("M22 61Q-7 53 -25 45", TEAL, 10),
            "rose",
            96,
        ),
        "patience": card(
            at(person("girl", "smile", "clasp", closed=True), -65, 0, 0.89) + at(hourglass(), 61, 2, 0.93),
            "pool",
            109,
        ),
        "passion": card(
            at(person("teenager", "laugh", "cheer"), -36, 6, 0.96)
            + heart(64, -12, 44)
            + rays(93, -48, -35, 1.15, ORANGE),
            "peach",
            98,
        ),
        "generosity": card(hand_over(parcel(), "friend", "boy", True) + heart(-53, -58, 14), "pool", 117),
        "humour": two(
            spark(-12, -7, 9, GOLD) + label("HA", 6, 1, 0.96, PLUM),
            label("HA HA", 0, 0, 0.78),
            "laugh",
            "laugh",
            "rose",
        ),
        "ashamed": card(
            at(head("sister", "sad"), 0, 9, 1.43, 9)
            + oval(-31, 25, 12, 7, ROSE, None)
            + oval(30, 35, 12, 7, ROSE, None)
            + at(speech("SORRY"), 86, -50, 0.69),
            "rose",
            73,
        ),
        "bitterly": card(
            at(head("boy", "sad"), 0, 5, 1.53)
            + line("M-21 24V43M21 24V43", BLUE, 5)
            + line("M-89 -33L-68 -17L-85 -11L-64 4M89 -33L68 -17L85 -11L64 4", PLUM, 5),
            "lilac",
            70,
        ),
        "pleasant": card(
            at(sun(), 80, -41, 0.69)
            + at(bust("sister", "smile", True), -16, 8, 1.03)
            + at(flower(), -95, 17, 0.68)
            + at(butterfly(), 54, 29, 0.43, 16),
            "mint",
            101,
        ),
        "atmosphere": card(
            at(team(), -1, 11, 0.9) + sprinkles() + at(balloons(), 110, -12, 0.49) + at(note(), 0, -55, 0.64),
            "butter",
            109,
        ),
    }
