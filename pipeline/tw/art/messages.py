"""Communications, the press, data displays, and real-life contexts."""

from .animals import butterfly
from .counting import talk, tick
from .everyday import mail, mic, photo
from .food import apple
from .home import phone, radio, screen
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
    arrow,
    at,
    box,
    card,
    dot,
    glint,
    heart,
    leaf,
    line,
    path,
    rays,
    ring,
    star,
)
from .lettering import label
from .people import bust, head
from .school import open_book, pencil
from .stories import dots
from .study import blackboard, lens, paper_sheet
from .timepieces import calendar, clock
from .voices import two


def journal():
    return (
        box(-82, -69, 164, 138, 5, PAPER)
        + box(-72, -58, 144, 32, 3, NAVY, None)
        + label("NEWS", 0, -42, 1.16, PAPER, 3.5)
        + box(-67, -14, 66, 66, 4, MINT)
        + at(head("girl"), -34, 18, 0.6)
        + line("M10 -9H67M10 4H55M10 17H67M10 30H47M10 43H63", SLATE, 4)
    )


def cursor(x=0, y=0, s=1):
    return at(
        path("M-32 -39L39 -11L9 0L26 29L7 41L-10 10L-27 33Z", PAPER) + line("M-20 -18L-19 -6", SILVER, 3),
        x,
        y,
        s,
    )


def wifi():
    return "".join(
        path(f"M{-d} {54 - d}Q0 {54 - d * 2} {d} {54 - d}", None, c, 13)
        for d, c in [(89, TEAL), (61, BLUE), (33, PLUM)]
    ) + ring(0, 48, 12, INK)


def webpage(content):
    return (
        box(-103, -67, 206, 136, 12, SNOW)
        + box(-103, -67, 206, 29, 10, NAVY)
        + dot(-84, -52, 5, CORAL)
        + dot(-68, -52, 5, GOLD)
        + dot(-52, -52, 5, MINT)
        + box(-36, -58, 122, 12, 4, PAPER, None)
        + at(content, 0, 13)
    )


def bar(values, colors, rising=True, marks=True):
    bars = line("M-112 -72V66H119", INK, 4)
    for i, (h, c) in enumerate(zip(values, colors)):
        bars += box(-91 + i * 55, 63 - h, 37, h, 4, c)
    cue = (
        line("M-96 0L-40 -20L11 -34L82 -68", PINE, 6) + arrow(76, -65, -26, 1.02, LIME)
        if rising
        else line("M-87 -72L-27 -63L3 -27L66 5", BERRY, 6) + arrow(71, 7, 28, 1.17, CORAL)
    )
    return bars + (cue if marks else "")


def chart(x, y, text, color=SKY):
    return box(x - 33, y - 19, 66, 38, 9, color) + label(text, x, y, 0.94, INK, 3.4)


def flow():
    return (
        chart(-92, -42, "1", GOLD)
        + arrow(-43, -42, 0, 0.53)
        + chart(9, -42, "2")
        + arrow(9, 0, 90, 0.67)
        + chart(9, 43, "3", MINT)
        + arrow(59, 43, 0, 0.55)
        + chart(106, 43, "4", ROSE)
    )


def bell():
    return (
        ring(0, -56, 10, GOLD)
        + ring(0, 46, 13, ORANGE)
        + path(
            "M-54 40Q-60 32 -49 24Q-40 16 -40 -9Q-41 -48 0 -51Q41 -48 40 -9Q40 16 49 24Q60 32 54 40Z", GOLD
        )
        + line("M-48 22H48", ORANGE, 4)
        + line("M-26 -8Q-25 -26 -12 -30", SNOW, 5)
        + rays(-54, -33, -154, 1, ORANGE)
        + rays(54, -33, -24, 1, ORANGE)
    )


def viewfinder():
    return (
        line("M-90 -30V-60H-60M60 -60H90V-30M-90 30V60H-60M60 60H90V30", TEAL, 7)
        + ring(0, 0, 38, None, TEAL, 2.5)
        + dot(0, 0, 4, TEAL)
    )


def eye():
    return (
        path("M-69 0Q0 -75 69 0Q0 75 -69 0Z", SNOW)
        + ring(0, 0, 30, BLUE)
        + ring(0, 0, 15, INK)
        + dot(-6, -9, 6, SNOW)
    )


def plates():
    statement = box(-100, -74, 202, 149, 5, SNOW) + line(
        "M-81 -49H75M-81 -34H52M-81 28H68M-81 45H44", SILVER, 4
    )
    excerpt = box(-86, -19, 172, 33, 4, BUTTER, None) + line("M-80 -3H77", INK, 3.9)
    piece = at(journal(), -28, -3, 0.98) + lens(30, 13, 0.96, -15)
    one_message = (
        at(head("friend"), -65, -21, 0.36)
        + box(-40, -36, 110, 27, 8, SKY, None)
        + line("M-26 -23H51", NAVY, 3)
    )
    other = at(head("girl"), 67, 19, 0.37) + box(-74, 5, 112, 27, 9, MINT, None) + line("M-57 18H19", NAVY, 3)
    good = (
        at(phone(), 2, 3, 1.02) + at(talk(heart(0, 0, 18)), 83, -31, 0.85) + at(talk(dots()), -80, 12, 0.87)
    )
    play = ring(0, 0, 33, CORAL) + path("M-9 -15L17 0L-9 15Z", SNOW)
    clicked = (
        box(-87, -30, 174, 60, 9, TEAL)
        + label("OK", -19, 0, 1.47, SNOW, 4)
        + cursor(58, 39)
        + rays(16, -33, -112, 0.93)
    )
    links = (
        line("M0 -44L-68 30H68L0 -44")
        + ring(0, -41, 29, GOLD)
        + ring(-70, 32, 29, SKY)
        + ring(70, 32, 29, MINT)
    )
    bullets = "".join(ring(-60, y, 7, TEAL) + line(f"M-41 {y}H64", SLATE, 4) for y in [-39, -16, 7, 30, 53])
    graph = [MINT, BLUE, GOLD, CORAL]
    happy = at(bust("student", "laugh"), -63, 14, 0.98) + at(talk(star(0, -4, 21)), 48, -26, 1.41, -4)
    chat = at(bust("boy", "wow"), -51, 23, 0.82) + at(bust("girl", "smile"), 59, 22, 0.87)
    chat += at(talk(label("?", 0, -2, 1.41)), -56, -48, 0.84) + at(
        talk(label("!", 0, -2, 1.41), BUTTER), 55, -46, 0.84
    )
    return {
        "subscribe": card(
            at(journal(), -40, 3, 0.91) + at(bell(), 63, -7, 0.8) + cursor(87, 45, 0.67), "mint", 101
        ),
        "media": card(
            at(journal(), -70, -8, 0.83, -4) + at(radio(), 58, 24, 0.78) + at(mic(), -3, 18, 0.79),
            "mint",
            126,
        ),
        "feature": card(piece, "pool", 108),
        "social_media": card(good, "butter", 60, 82),
        "forum": card(webpage(one_message + other), "lilac", 96),
        "site": card(webpage(label("WWW", 0, 0, 1.64, TEAL, 4)) + cursor(84, 44, 0.89), "mint", 94),
        "click": card(clicked, "pool", 0),
        "wi-fi": card(wifi(), "pool", 0),
        "digital": card(
            box(-108, -54, 216, 111, 17, INK) + label("10:35", 0, 0, 1.84, MINT, 3.6) + glint(-74, -42, 1.36),
            "peach",
            104,
            66,
        ),
        "enable": card(
            box(-97, -44, 194, 88, 44, TEAL)
            + label("ON", -39, 0, 1.49, PAPER)
            + ring(52, 0, 34, SNOW)
            + cursor(88, 51, 0.72),
            "mint",
            0,
        ),
        "comment": card(happy, "butter", 85),
        "update": card(
            at(journal(), -41, -6, 0.93) + at(talk(label("NEW", 0, -2, 1.08), GOLD), 75, 0, 1.08, 6),
            "pool",
            109,
        ),
        "remind": card(
            at(calendar(label("15", 0, 13, 1.83)), -39, 4, 0.91) + at(bell(), 62, 4, 0.85, 9), "lilac", 88
        ),
        "view": card(
            at(screen(play, True), -28, -4, 1.01)
            + box(42, 4, 93, 50, 11, PAPER)
            + at(eye(), 72, 28, 0.34)
            + label("1", 116, 28, 1),
            "butter",
            94,
        ),
        "sight": card(
            at(eye(), -58, 3, 0.97)
            + at(butterfly(), 84, -2, 0.62, -6)
            + line("M18 -4H44M18 10H32", TEAL, 3.8),
            "mint",
            0,
        ),
        "visible": card(at(eye(), -58, 0, 0.9) + tick(75, -2, 1.05), "pool", 0),
        "focus": card(at(butterfly(), 0, 0, 0.61) + viewfinder(), "mint", 0),
        "concentrate": card(
            at(bust("student", glasses=True), 0, -12, 1.15)
            + at(open_book(), 0, 44, 0.59)
            + arrow(-96, 0, 0, 1, GOLD)
            + arrow(96, 0, 180, 1, GOLD),
            "pool",
            80,
            83,
        ),
        "file": card(
            path("M-95 56V-68H-24L1 -48H96V56Z", ORANGE)
            + at(paper_sheet(), -7, -7, 0.94, -8)
            + path("M-103 -21H101L87 68H-91Z", GOLD)
            + box(-68, 3, 77, 23, 5, SNOW)
            + line("M-54 14H-9", SLATE, 3.7),
            "mint",
            102,
        ),
        "diagram": card(
            links + label("A", 0, -40, 1.3) + label("B", -70, 32, 1.3) + label("C", 70, 32, 1.3), "pool", 0
        ),
        "flow_chart": card(flow(), "mint", 0),
        "crash": card(bar([111, 89, 44, 14], graph, False), "peach", 0),
        "advance": card(bar([23, 42, 68, 91], graph), "mint", 0),
        "significantly": card(
            bar([18, 19, 22, 125], graph, marks=False) + arrow(22, -24, -55, 1.35), "pool", 0
        ),
        "per_cent": card(
            at(ring(0, 0, 55, SNOW) + path("M0 0V-55A55 55 0 0 1 55 0Z", TEAL), -65, 0)
            + label("25%", 65, 2, 1.76),
            "butter",
            0,
        ),
        "per": card(
            "".join(
                at(head(w), x, -40, 0.57) + at(apple(), x, 37, 0.49) + arrow(x, -2, 90, 0.49)
                for w, x in zip(["boy", "girl", "friend"], [-81, 0, 81])
            ),
            "pool",
            119,
            75,
        ),
        "excerpt": card(statement + excerpt + arrow(123, -3, 180, 0.78), "pool", 0),
        "source": card(
            at(open_book(), -67, 11, 0.72)
            + arrow(18, 0, 0, 0.67)
            + at(paper_sheet(), 81, -6, 0.83)
            + line("M-103 -8L-75 -6M53 -9H98", CORAL, 6),
            "mint",
            112,
        ),
        "summary": card(
            at(bullets, -69, -5, 0.81)
            + arrow(5, 0, 0, 0.81)
            + at(box(-36, -48, 72, 96, 6, SNOW) + line("M-19 -24H20M-20 -5H14M-20 14H21", TEAL, 5), 82, 0),
            "mint",
            0,
        ),
        "context": card(
            statement
            + box(-53, -19, 106, 33, 5, GOLD, None)
            + label("WORD", 0, -3, 1)
            + arrow(118, -43, 183, 0.72)
            + arrow(118, 37, 177, 0.72),
            "mint",
            0,
        ),
        "capitalized": card(
            box(-114, -37, 228, 74, 12, PAPER)
            + label("AB", 39, 0, 1.81, TEAL, 4)
            + path(
                "M-78 -7C-100 -28 -108 18 -81 11L-78 6V14M-61 -23V13Q-32 21 -40 -3Q-44 -17 -61 -5",
                None,
                INK,
                5,
            )
            + arrow(-16, 0, 0, 0.59),
            "pool",
            98,
            51,
        ),
        "stress": card(
            label("BA", -77, 6, 1.26, SLATE)
            + label("NA", -9, 6, 2.05, BERRY, 4)
            + label("NA", 65, 6, 1.26, SLATE)
            + line("M-8 -46L-14 -30", BERRY, 6)
            + rays(-13, 38, 90, 0.76, BERRY),
            "butter",
            0,
        ),
        "idiom": card(
            box(-131, -79, 262, 41, 6, SNOW)
            + label("A PIECE OF CAKE", 0, -59, 0.91)
            + path("M-95 26L-33 -5L-12 28V54H-95Z", SAND)
            + path("M-95 26L-33 -5L-12 28Z", ROSE)
            + line("M-90 40H-16", PAPER, 6)
            + ring(-46, 2, 8, CORAL)
            + arrow(16, 26, 0, 0.68)
            + label("EASY", 84, 25, 1.12, TEAL, 4),
            "pool",
            0,
        ),
        "issue": card(chat, "lilac", 90),
        "theme": card(
            blackboard(label("NATURE", 0, -20, 1.1, PAPER) + leaf(0, 30, 26, 0.93, LIME)), "butter", 106, 67
        ),
        "saying": card(
            box(-127, -59, 254, 117, 11, PAPER)
            + label("TIME IS", 0, -26, 1.14, INK)
            + label("MONEY", 0, 15, 1.25, TEAL, 4)
            + at(clock(), -95, 60, 0.38),
            "mint",
            0,
        ),
        "opposing": two(label("YES", 0, 0, 1.14, TEAL), label("NO", 0, 0, 1.32, BERRY), "smile", "flat"),
        "informal": two(
            label("HI!", 0, 0, 1.22, TEAL), label("HEY!", 0, 0, 0.99, BERRY), "laugh", "smile", "pool"
        ),
        "correspond": card(
            at(bust("sister"), -84, 11, 0.88)
            + at(bust("friend"), 84, 11, 0.88)
            + at(mail(), 0, 5, 0.49)
            + arrow(0, -51, 0, 0.84)
            + arrow(0, 57, 180, 0.84),
            "butter",
            121,
        ),
        "description": card(
            at(photo(), -63, 2, 0.75, -5)
            + arrow(4, -3, 0, 0.58)
            + at(paper_sheet(), 73, 1, 0.84)
            + at(pencil(), 100, 31, 0.51, -46),
            "pool",
            105,
        ),
    }
