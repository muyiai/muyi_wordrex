"""Greetings, invitations, pronouns and conversations."""

from .counting import talk, tick
from .home import phone
from .ink import (
    BERRY,
    BLUE,
    CORAL,
    INK,
    PAPER,
    PLUM,
    SLATE,
    SNOW,
    TEAL,
    arrow,
    at,
    box,
    card,
    flip,
    heart,
    line,
    oval,
    rays,
    ring,
    star,
)
from .lettering import label
from .people import bust, head, person
from .school import backpack, book, pencil
from .sports import soccer
from .study import bulb
from .timepieces import flower, sun


def speech(text, color=INK):
    return talk(label(text, 0, -2, min(1.82, 73 / (18 * len(text))), color, 3.6))


def says(inside, who="girl", mood="smile", pose="explain", tone="pool"):
    return card(at(person(who, mood, pose), -61, 2, 0.98) + at(talk(inside), 50, -25, 1.31, -3), tone, 88, 80)


def two(left, right, mood="smile", other="smile", color="butter"):
    return card(
        at(bust("girl", mood), -65, 26, 0.84)
        + at(bust("friend", other), 65, 26, 0.84)
        + at(talk(left), -59, -45, 1.03)
        + at(flip(talk(flip(right))), 59, -45, 1.03),
        color,
        102,
        83,
    )


def thought(inside, who="boy", mood="smile", tone="mint"):
    return card(
        at(bust(who, mood), -59, 5, 1.13)
        + ring(-9, -39, 4, SNOW, INK, 2)
        + ring(1, -50, 6, SNOW, INK, 2)
        + oval(65, -24, 60, 54, SNOW)
        + at(inside, 65, -24),
        tone,
        91,
    )


def team(a="girl", b="boy", c="friend"):
    return at(bust(c), -68, 8, 0.89) + at(bust(a), 68, 8, 0.89) + at(bust(b), 0, 18, 0.99)


def hand_over(prop, who="boy", other="girl", happy=False):
    return (
        at(person(who, pose="give"), -83, 7, 0.77)
        + at(person(other, "laugh" if happy else "smile", "give"), 83, 7, 0.77)
        + at(prop, 0, 4, 0.53)
        + arrow(0, -50, 0, 0.8)
    )


def hello(who, color):
    return card(
        at(person(who, "laugh", "wave"), 35, 1)
        + at(speech("HI", TEAL), -82, -38, 0.92)
        + rays(-26, -46, -125, 0.78),
        color,
        56,
        82,
    )


def plates():
    q = label("?", 0, -2, 1.8, PLUM, 3.8)
    yes = tick(0, -1, 0.53)
    love = heart(0, -2, 20)
    ball = at(soccer(), 0, -2, 0.35)
    small_book = at(book(), 0, -2, 0.32)
    ex = label("!", 0, -3, 1.9, CORAL, 4)
    trio = team()
    names = (
        box(-108, -50, 216, 100, 12, SNOW) + box(-108, -50, 216, 28, 9, BLUE) + label("MIA CHEN", 0, 11, 1.29)
    )
    joy = at(person("girl", "laugh", "cheer"), 0, 1)
    group = {
        "hi": hello("boy", "butter"),
        "hello": card(
            at(person("girl", "laugh", "wave"), -47, 0)
            + at(speech("HELLO", TEAL), 60, -25, 1.37)
            + rays(-105, -54, -126, 0.76),
            "mint",
            99,
        ),
        "bye": card(
            at(person("boy", "smile", "wave"), -45, 0)
            + at(speech("BYE"), 53, -28, 1.28)
            + arrow(95, 46, 0, 0.83),
            "peach",
            74,
        ),
        "hey": card(
            at(person("friend", "wow", "wave"), 44, 0)
            + at(speech("!", CORAL), -86, -34, 0.9)
            + rays(-24, -51, -122, 0.67),
            "mint",
        ),
        "good": card(at(person("friend", "laugh", "cheer"), -34, 0) + tick(73, -13, 0.9), "mint", 84),
        "how_are_you": two(q, yes),
        "fine": card(
            at(person("sister", "smile", "cheer", closed=True), 0, 3)
            + tick(-82, -25, 0.61)
            + heart(81, -23, 20),
            "mint",
        ),
        "please": says(label("?", 0, 0, 1.6, PLUM) + heart(26, 0, 10), "student", "smile", "clasp", "peach"),
        "thank": card(
            at(person("friend", "smile", "clasp", closed=True), -47, 0, 1, 12)
            + at(talk(love), 62, -19, 1.19),
            "mint",
            82,
        ),
        "thank_you_for": card(hand_over(book(), happy=True) + heart(51, -60, 12), "mint", 104),
        "you're_welcome": two(love, yes, "smile", "laugh", "mint"),
        "welcome": card(
            at(person("girl", "laugh", "wave"), -54, 4)
            + at(person("boy", "smile", (-44, 20, 56, -33)), 53, 6)
            + heart(2, -56, 14),
            "mint",
            89,
        ),
        "meet": card(
            at(person("boy", pose="give"), -50, 0)
            + at(person("friend", pose="give"), 50, 0)
            + rays(0, -16, -90, 0.85),
            "butter",
            100,
        ),
        "name": card(at(names, 0, 0, 1, 5), "mint", 99, 69),
        "first_name": card(
            names + box(-90, -10, 66, 41, 5, None, CORAL, 4) + arrow(-56, 67, -90, 0.73), "mint", 0
        ),
        "last_name": card(
            names + box(-8, -10, 99, 41, 5, None, CORAL, 4) + arrow(42, 67, -90, 0.73), "mint", 0
        ),
        "you": card(
            at(bust("girl"), -78, 6, 0.78) + arrow(-15, -6) + at(bust("friend"), 62, -2, 1.2), "butter", 106
        ),
        "me": card(
            at(person("boy", pose="clasp"), 0, 0) + arrow(-80, 1, 0, 1.09) + arrow(80, 1, 180, 1.09), "pool"
        ),
        "we": card(trio + line("M-105 -47V-58H105V-47", TEAL, 4) + arrow(0, -73, 90, 0.66), "mint", 105, 87),
        "they": card(
            at(bust("boy"), -106, 17, 0.77)
            + at(team("sister", "girl", "friend"), 64, -2, 0.73)
            + arrow(-41, -39, -14, 0.73),
            "pool",
            103,
        ),
        "our": card(
            at(trio, -18, -12, 0.89) + at(backpack(), -5, 42, 0.6) + heart(89, -30, 19), "mint", 101, 88
        ),
        "their": card(
            at(trio, 55, 1, 0.67) + at(backpack(), -84, 5, 0.79) + arrow(-32, 0, 0, 0.77), "mint", 107
        ),
        "who": card(
            at(head("friend"), -72, 4, 0.94) + at(head("girl"), 74, 4, 0.94) + ring(0, 3, 37, PAPER) + q,
            "lilac",
            103,
            58,
        ),
        "what": says(q, "girl", "wow", "think"),
        "why": says(label("???", 0, -1, 1.36, PLUM), "boy", "wow", "think", "lilac"),
        "how": thought(at(pencil(), 0, 16, 0.44, -15) + label("?", 0, -16, 1.54, PLUM), "student", "wow"),
        "say": says(label("...", 0, -11, 1.3, BLUE), "aunt", "wow", "explain", "mint"),
        "ask": two(q, small_book, "wow", "smile"),
        "ask_for": two(small_book + label("?", 27, -5, 0.98, PLUM), yes, "smile", "smile", "pool"),
        "how_about": two(ball + label("?", 27, 0, 1, PLUM), yes, "smile", "laugh"),
        "question": card(at(talk(q), 0, -8, 1.93, -8), "mint", 80, 84),
        "oh": says(ex, "boy", "wow", "cheer", "peach"),
        "really": two(ex, label("?!", 0, 0, 1.52, PLUM), "smile", "wow", "lilac"),
        "pause": says(label("...", 0, -10, 1.3, SLATE), "boy", "flat", "think", "peach"),
        "excuse_me": two(ex, q, "smile", "wow", "mint"),
        "excuse": two(at(head("friend", "sad"), 0, -1, 0.47), love, "sad", "smile", "pool"),
        "help": card(hand_over(backpack(), who="teacher", other="student", happy=True), "butter", 116),
        "nice": card(
            at(bust("student", "smile", True), -33, 3, 1.16)
            + at(flower(), 68, -8, 1.12)
            + heart(12, -61, 13),
            "mint",
            81,
        ),
        "have_a_good_day": card(
            at(person("boy", "laugh", "wave"), -42, 3) + at(sun(), 63, -24, 0.93) + heart(80, 43, 16),
            "pool",
            91,
        ),
        "have_a_good_time": card(
            at(joy, -53, 1, 0.93) + at(person("friend", "laugh", "cheer"), 55, 2, 0.92) + star(0, -56, 16),
            "butter",
            109,
        ),
        "think": thought(label("...", 0, -13, 1.51, TEAL), "boy", "flat"),
        "see": thought(at(bulb(), 0, 0, 0.62), "girl", "laugh", "butter"),
        "curious": thought(q, "girl", "wow", "butter"),
        "figure": thought(label("2+2", 0, -3, 1.21, BLUE), "teacher", "flat"),
        "assume": thought(at(head("boy"), -13, 0, 0.73) + label("?", 26, -2, 1.2), "aunt", "flat"),
        "chat": two(
            label("...", 0, -10, 1.31, PLUM), label("...", 0, -10, 1.31, BLUE), "laugh", "smile", "mint"
        ),
        "exchange": two(small_book, at(bulb(), 0, 0, 0.37), "smile", "smile", "pool"),
        "debate": two(yes, tick(0, 0, 0.53, False), "flat", "flat", "pool"),
        "argue": two(ex, ex, "angry", "angry", "peach"),
        "topic": two(ball, ball, "smile", "smile", "mint"),
        "about": two(small_book, small_book, "smile", "smile", "lilac"),
        "apologise": card(
            at(person("friend", "sad", "clasp"), -44, 9, 0.93, 18)
            + at(bust("boy", "smile"), 73, 17, 0.92)
            + heart(18, -55, 16),
            "mint",
            99,
        ),
        "settle": two(love, love, "smile", "smile", "lilac"),
        "contact": card(
            at(phone(), 0, 0, 0.77)
            + at(head("boy"), -88, -5, 0.94)
            + at(head("girl"), 88, -5, 0.94)
            + rays(52, -37, -44, 0.73),
            "mint",
            105,
        ),
        "confusing": thought(label("?!", 0, 0, 1.94, PLUM), "girl", "anxious", "peach"),
        "panic": card(
            at(head("boy", "anxious"), 0, 6, 1.7) + rays(84, -18, -20, 1.3) + rays(-83, -21, 199, 1.3),
            "peach",
            64,
        ),
        "frightened": card(
            at(person("girl", "anxious", "clasp"), 6, 4)
            + at(speech("!", BERRY), -79, -38, 0.82)
            + rays(59, -23, -15),
            "lilac",
            50,
        ),
        "sigh": card(
            at(head("boy", "sad", True), -45, 1, 1.31)
            + line("M17 24q57 22 58 -10t-21 -6M22 39l60 12", TEAL, 4),
            "lilac",
            74,
        ),
    }
    return group
