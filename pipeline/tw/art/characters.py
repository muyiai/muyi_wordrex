"""Relationships, consideration for others, and expressions with more than one sense."""

from .animals import butterfly
from .counting import talk, tick
from .everyday import photo
from .food import apple, banana, pear
from .home import bed, key, phone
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
    glint,
    heart,
    line,
    oval,
    path,
    rays,
    ring,
    star,
)
from .landscapes import storm, umbrella
from .lettering import label
from .messages import bell, eye
from .people import bust, head, person
from .relations import contrast, example
from .school import book, open_book, pencil, school
from .sports import soccer
from .stories import dots, sprinkles
from .study import blackboard, building, bulb, test_form
from .timepieces import calendar, clock, sun
from .travel import door
from .voices import hand_over, says, speech, team, thought, two


def statue():
    face = head("father", beard=True)
    for a, b in (("#ffc193", SNOW), ("#693d33", SILVER), ("#ffa8af", PAPER), (CORAL, SILVER), (WOOD, SLATE)):
        face = face.replace(a, b)
    return (
        box(-58, 49, 116, 25, 4, SLATE)
        + box(-43, 25, 86, 31, 3, SILVER)
        + path("M-58 30Q-57 6 -29 -4L23 -4Q57 5 58 30Z", SNOW)
        + line("M-37 5L-8 29M-18 1L17 29", SILVER, 4)
        + at(face, 0, -38, 0.95)
    )


def sculpture_tools():
    mallet = box(-6, -42, 12, 104, 4, WOOD) + box(-36, -55, 72, 39, 7, SAND) + glint(-19, -44, 1, 2)
    implement = path("M-8 -39H8V41L-8 50Z", SILVER) + box(-11, -58, 22, 36, 5, WOOD)
    return at(mallet, 88, -14, 0.88, 39) + at(implement, 38, 14, 0.75, 61) + rays(-4, 33, 82, 0.63, ORANGE)


def match():
    return (
        at(box(-84, -7, 170, 14, 5, SAND) + oval(-80, 0, 13, 10, BERRY), 15, 28, 1, 17)
        + path("M-70 -4Q-109 -38 -67 -77Q-74 -49 -52 -54Q-34 -43 -50 -5Z", ORANGE)
        + path("M-69 -4L-61 -35Q-49 -17 -53 -3Z", GOLD, WOOD, 2)
        + rays(-88, -10, 183, 0.88, ORANGE)
        + rays(-37, -51, -45, 0.75, ORANGE)
    )


def crime():
    # Anonymous cartoon silhouette viewed through bars, with no physical attributes.
    return (
        box(-95, -75, 190, 148, 8, SLATE)
        + ring(0, -20, 36, NAVY)
        + path("M-58 63Q-48 3 0 8Q50 7 58 63Z", NAVY)
        + line("M-14 -23L-7 -19M14 -23L7 -19", PAPER, 3)
        + "".join(box(x, -71, 10, 140, 3, SILVER, INK, 2.7) for x in (-74, -34, 24, 64))
        + box(-106, -79, 212, 17, 4, INK)
        + box(-106, 56, 212, 17, 4, INK)
    )


def plates():
    stone = statue()  # same figure as the finished sculpture
    stranger = at(photo(at(head("brother"), 0, -8, 0.61)), 0, -2, 0.61, 7)
    surprise = (
        at(bust("student", "wow"), -59, 12, 1.04)
        + at(eye(), 57, -13, 0.62)
        + rays(110, -42, -30, 0.82, CORAL)
    )
    collision = at(person("girl", pose="give"), -38, 4, 0.8) + at(person("boy", "wow", "stand"), 38, 4, 0.8)
    elbow = path("M-18 15L4 26L-10 -1", CORAL) + arrow(-2, 47, -32, 0.66) + rays(0, 5, -94, 0.6, ORANGE)
    locked = box(-43, -3, 86, 63, 7, GOLD) + ring(0, 21, 9, INK) + line("M0 24V41", INK, 8)
    open_lock = path("M-29 -3V-24Q-32 -68 4 -68Q40 -68 38 -42", None, INK, 10) + locked
    friend = at(head("friend"), -53, 2, 1.13) + at(head("boy"), 50, 3, 1.12) + heart(-2, -59, 21)
    hero = at(person("girl", "smile", "cheer"), 56, 11, 0.84) + at(bulb(), -68, -2, 0.73)
    planned = at(calendar(tick(0, 14, 0.56)), 0, 4, 0.57)
    teaching = blackboard(
        label("FRUIT", 0, -24, 1.05, BUTTER)
        + at(apple(), -46, 13, 0.37)
        + at(pear(), 0, 13, 0.37)
        + at(banana(), 46, 13, 0.37)
    )
    thinker = at(bust("teenager", "flat"), -42, -6, 1.23) + at(talk(dots()), 56, -37, 1.09)
    hidden = heart(-41, 55, 15) + box(-61, 36, 40, 37, 10, None, PLUM, 2.2)
    broken = path("M-55 -37L-23 -29L-35 15L-62 33L-44 -9ZM-13 -30L29 -37L11 -2L44 42L-2 34Z", SKY)
    spill = at(broken, 73, 46, 0.56) + at(soccer(), 64, 1, 0.43) + line("M9 -5H24M18 9H34", TEAL, 4)
    wound = path(
        "M-109 -32L26 -32Q53 -65 67 -52L55 -33Q111 -35 115 -17Q121 5 104 16Q95 33 28 26L-109 35Z", "#ffca99"
    )
    wound += line("M-56 -9Q-45 1 -34 -12T-8 -12", BERRY, 3.4) + arrow(-28, -53, 90, 0.89)
    cigar = box(-109, -19, 218, 38, 19, WOOD) + line(
        "M-76 -15L-101 9M-39 -15L-65 15M-4 -15L-30 15M32 -15L6 15M93 -13L68 15", COCOA, 2.8
    )
    cigar += box(30, -22, 25, 44, 4, SAND) + oval(-95, 0, 12, 18, COCOA) + oval(-95, 0, 5, 9, WOOD, None)
    mirror = (
        ring(0, 0, 70, BLUE) + ring(0, 0, 62, SKY) + at(head("girl"), 0, 7, 0.93) + glint(-23, -44, 1.68, -34)
    )
    driven = at(person("friend", "flat", "run"), 30, -1, 0.93) + at(book(), 59, 33, 0.43, 16)
    driven += line("M-123 -30H-49M-87 0H-31M-115 26H-58", TEAL, 4) + at(clock(), -90, -47, 0.46)
    return {
        "sculpture": card(stone, "mint", 74),
        "sculpt": card(at(stone, -56, 4, 0.92) + sculpture_tools(), "pool", 101),
        "strike": card(match(), "pool", 90, 70),
        "cigar": card(at(cigar, 0, 0, 1, -18), "pool", 94, 59),
        "scar": card(wound, "mint", 0),
        "nudge": card(collision + elbow, "pool", 90, 71),
        "unfamiliar": thought(stranger + label("?", 40, -29, 1.12, PLUM, 4), "girl", "wow", "lilac"),
        "familiar": thought(stranger + heart(36, -31, 13), "girl", "smile", "butter"),
        "recognise": card(
            at(bust("girl", "laugh"), -70, 5, 1.03)
            + at(stranger, 64, -1, 1.48)
            + tick(93, 46, 0.58)
            + rays(-9, -32, -46, 0.96),
            "mint",
            109,
        ),
        "aware": card(surprise + label("!", 50, 44, 1.52, BERRY, 4), "butter", 0),
        "be_aware_of": card(
            at(head("boy", "wow"), -75, 0, 1.04)
            + at(bell(), 59, -8, 0.91)
            + label("!", -5, -51, 1.41, CORAL, 4),
            "mint",
            0,
        ),
        "inner": card(thinker + hidden, "lilac", 0),
        "impression": thought(at(school(), -6, 6, 0.4) + star(28, -28, 15), "student", "smile", "mint"),
        "intend": thought(planned, "brother", "smile", "butter"),
        "inspiring": card(hero + star(7, -60, 16) + sprinkles(), "mint", 109),
        "judge": thought(at(test_form(), 0, 0, 0.62), "teacher", "flat", "pool"),
        "reflect": card(mirror, "lilac", 86, 80),
        "respect": card(
            at(bust("grandmother"), 58, 4, 1.13)
            + at(bust("boy", "smile", True), -62, 15, 0.82, 24)
            + heart(-2, -58, 20),
            "mint",
            108,
        ),
        "ignore": card(
            at(bust("girl", "wow"), -70, 25, 0.82)
            + at(speech("HI!"), -61, -48, 0.88)
            + at(bust("boy", "flat", True), 64, 10, 1)
            + at(phone(), 68, 49, 0.41)
            + line("M-2 -56V62", SLATE, 3),
            "butter",
            0,
        ),
        "responsible": card(
            at(person("boy", "sad", "wave"), -65, 13, 0.84) + spill + at(speech("ME"), 30, -56, 0.74),
            "peach",
            110,
        ),
        "behavior": card(
            at(door(), 29, -5, 0.89)
            + at(person("sister", "smile", "give"), -73, 9, 0.81)
            + at(person("friend", "laugh", "wave"), 81, 16, 0.76)
            + heart(-21, -44, 16),
            "mint",
            110,
        ),
        "solution": contrast(at(key(), 0, 0, 0.76), open_lock, arrow(), "pool"),
        "quality": card(at(team(), 0, 8, 0.9) + heart(1, 64, 14) + star(0, -63, 22), "butter", 112),
        "criminal": card(crime(), "lilac", 112, 80),
        "organization": card(at(building("TEAM"), 0, -14, 0.79) + at(team(), 0, 31, 0.62), "mint", 112),
        "illustrate": card(teaching + at(pencil(), 80, 58, 0.52, -32), "pool", 0),
        "distance": card(
            at(person("brother", "flat"), -98, 1, 0.88)
            + at(person("friend", "flat"), 98, 1, 0.88)
            + arrow(-28, 2, 180, 1)
            + arrow(28, 2, 0, 1),
            "lilac",
            0,
        ),
        "chum": card(friend, "butter", 97, 60),
        "chap": card(
            at(person("teenager", "smile", "wave"), 0, 4, 1.01) + rays(-65, -34, -123, 1.01), "mint", 67, 85
        ),
        "slim": card(at(person("woman", "smile", "stand"), -1, 0, 0.76, 0, 1.08), "pool", 52, 88),
        "partner": card(
            at(person("girl", pose="give"), -66, 3, 0.9)
            + at(person("friend", pose="give"), 66, 3, 0.9)
            + at(open_book(), 0, 19, 0.44)
            + at(bulb(), 0, -48, 0.42),
            "pool",
            115,
            77,
        ),
        "staunch": storm(False)
        + at(person("boy", "sad"), 33, 32, 0.68)
        + at(person("friend", "smile", "give"), -34, 24, 0.76)
        + at(umbrella(), 0, -27, 1.02),
        "hustle": card(driven, "mint", 103, 81),
        "personality": card(
            at(bust("girl", "laugh"), -72, 9, 0.82)
            + at(bust("boy", "flat"), 0, 0, 0.86)
            + at(bust("friend", "smile", True), 72, 9, 0.82)
            + heart(-77, -53, 16)
            + star(0, -60, 17)
            + at(butterfly(), 76, -54, 0.31),
            "pool",
            113,
            69,
        ),
        "thanks_to": card(hand_over(key(), "sister", "boy", True) + heart(85, -63, 13), "butter", 112),
        "benefit": card(
            at(apple(), -71, 10, 0.83)
            + arrow(7, 0, 0, 0.74)
            + heart(79, 0, 40)
            + label("+", 79, 0, 1.36, SNOW, 5),
            "mint",
            0,
        ),
        "neat": says(label("COOL!", 0, 0, 0.79, TEAL, 4), "girl", "laugh", "cheer", "mint"),
        "wicked": contrast(
            at(head("boy", "angry"), 0, 0, 1.13) + tick(39, 41, 0.53, False),
            at(head("boy", "laugh"), 0, 0, 1.13) + star(43, -46, 20),
            line("M0 -55V55", SLATE, 3),
            "butter",
        ),
        "likely": card(
            at(
                cloud(0, -10, 2.3, SLATE)
                + line("M-49 0l-14 23M-14 0l-14 23M19 0l-14 23M54 0l-14 23", BLUE, 4),
                0,
                -10,
            )
            + label("90%", 0, 54, 1.71, TEAL, 4),
            "pool",
            0,
        ),
        "rather": example("RATHER HOT", 0, 6, sun()),
        "indeed": two(label("GOOD?", 0, -2, 0.81), label("YES!", 0, -2, 0.94, TEAL), "wow", "laugh"),
        "obviously": card(
            at(eye(), -70, 0, 0.82) + at(sun(), 67, 4, 0.94) + rays(11, -32, -123, 0.7), "mint", 0
        ),
        "typically": example("USUALLY", 0, 7, calendar(label("9 AM", 0, 13, 1.29))),
        "somehow": contrast(locked, open_lock, label("?", -2, -5, 1.65, PLUM, 4), "pool"),
        "after_all": card(
            at(calendar(label("SUN", 0, 12, 1.29)), 57, -10, 0.96)
            + at(bed(), -51, 29, 0.66)
            + at(head("boy", "smile", True), -78, 4, 0.42)
            + label("Z", -92, -48, 0.91, PLUM)
            + label("AFTER ALL", -76, -79, 0.74, PLUM),
            "lilac",
            114,
        ),
        "ought_to": example("I SHOULD GO", 2, 6, person("boy", pose="run")),
    }
