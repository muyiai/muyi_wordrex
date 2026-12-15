"""Rooms and objects. The same cat, desk and box teach spatial relations."""

from .animals import bird, portrait
from .counting import talk
from .ink import (
    BERRY,
    BLUE,
    BUTTER,
    COCOA,
    CORAL,
    GOLD,
    INK,
    LILAC,
    LIME,
    MINT,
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
    at,
    box,
    card,
    cloud,
    dot,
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
from .people import bust
from .school import book


def table(desk=False):
    legs = "".join(box(x, 0, 15, 70, 4, WOOD) for x in [-87, 72])
    top = box(-105, -14, 210, 23, 5, SAND) + line("M-96 -7H95", BUTTER, 3)
    drawers = (
        box(1, 4, 89, 62, 3, WOOD)
        + box(5, 5, 80, 25, 3, SAND)
        + box(5, 33, 80, 27, 3, SAND)
        + box(35, 11, 22, 6, 3, PAPER, INK, 2)
        + box(35, 41, 22, 6, 3, PAPER, INK, 2)
    )
    return legs + (drawers if desk else "") + top


def box_open(inside=""):
    return (
        path("M-66 -26L0 -54L66 -26V39L0 68L-66 39Z", WOOD)
        + inside
        + path("M-66 -26L0 0L66 -26V39L0 68L-66 39Z", SAND)
        + fill("M2 0L64 -23V38L2 64Z", "#dc8b51")
        + line("M0 0V67", INK, 3)
        + path("M-66 -26L0 0L-29 20L-95 -6Z", BUTTER)
        + path("M66 -26L0 0L29 20L95 -6Z", BUTTER)
        + line("M-54 20L-28 31M-54 29L-36 37", COCOA, 3)
    )


def lamp():
    return (
        ring(0, 32, 6, TEAL)
        + line("M0 30L-23 -14L8 -47", INK, 6)
        + ring(-23, -14, 6, GOLD)
        + box(-35, 27, 66, 14, 6, TEAL)
        + at(ring(0, 12, 12, BUTTER) + path("M-23 8L-10 -15H10L23 8Z", GOLD), 12, -39, 1, -35)
    )


def chair():
    return (
        box(-47, -67, 16, 134, 5, WOOD)
        + box(29, 2, 15, 65, 5, WOOD)
        + box(12, 12, 12, 44, 4, COCOA)
        + box(-22, -36, 12, 92, 4, COCOA)
        + box(-53, -64, 48, 48, 10, SAND)
        + line("M-42 -52H-19M-42 -43H-19", WOOD, 3)
        + box(-51, -1, 102, 24, 9, GOLD)
        + line("M-38 6H39", BUTTER, 3)
    )


def sofa():
    return (
        box(-91, 31, 19, 34, 4, WOOD)
        + box(72, 31, 19, 34, 4, WOOD)
        + box(-99, -59, 198, 115, 20, TEAL)
        + box(-88, -56, 88, 77, 12, MINT)
        + box(0, -56, 88, 77, 12, MINT)
        + dot(-43, -20, 4, TEAL)
        + dot(43, -20, 4, TEAL)
        + box(-93, 11, 186, 26, 10, MINT)
        + at(box(-22, -23, 44, 46, 8, GOLD) + star(0, 0, 11, PAPER, INK, 2), -52, -3, 1, 13)
        + box(-110, -9, 33, 64, 13, TEAL)
        + box(77, -9, 33, 64, 13, TEAL)
        + glint(94, 1, 0.86)
    )


def quilt():
    patches = "".join(
        box(-80 + x * 40, -60 + y * 40, 40, 40, 2, [BLUE, SKY, PAPER, TEAL][(x + 2 * y) % 4], INK, 2)
        + star(-60 + x * 40, -40 + y * 40, 10, GOLD, INK, 1.5)
        for y in range(3)
        for x in range(4)
        if (x + y) % 2 == 0
    )
    return (
        box(-81, -61, 162, 122, 5, PAPER)
        + patches
        + line("M-80 -20H80M-80 20H80M-40 -60V60M0 -60V60M40 -60V60", INK, 2)
        + box(-86, -62, 172, 22, 6, SKY)
        + line("M-76 -53H76", SNOW, 3)
    )


def bed():
    return (
        box(-108, -56, 18, 119, 6, WOOD)
        + box(89, 7, 18, 56, 5, WOOD)
        + box(-98, -4, 190, 43, 5, PAPER)
        + box(-97, 27, 200, 18, 4, SAND)
        + at(box(-35, -15, 70, 30, 11, SNOW), -57, -15, 1, 9)
        + path("M-28 -11H83Q102 -10 102 3V25H-28Z", SKY)
        + box(-38, -15, 24, 43, 6, BLUE)
        + star(18, 6, 12, GOLD, INK, 2)
        + star(67, 6, 12, GOLD, INK, 2)
    )


def shelf():
    out = box(-78, -74, 156, 147, 5, WOOD) + box(-70, -67, 140, 129, 2, SAND)
    for j in range(2):
        for i in range(6):
            h = [31, 41, 35, 36, 44, 49][(i + 3 * j) % 6]
            c = [CORAL, SNOW, GOLD, TEAL, SKY, BLUE][(i + 2 * j) % 6]
            shape = box(-9, -h, 18, h, 2, c, INK, 2.6) + line(f"M-5 {-h + 8}H5M-5 -7H5", INK, 2.3)
            out += at(shape, -56 + i * 19, -7 + j * 63, 1, 18 if i == 5 else 0)
    return out + box(-74, -5, 148, 11, 2, PAPER) + glint(-46, -69, 1.7)


def screen(content, computer=False):
    base = box(-18, 39, 36, 21, 2, SILVER) + box(-49, 57, 98, 10, 4, SLATE)
    if not computer:
        base = line("M-51 35L-73 56M51 35L73 56M0 -40L-25 -78M0 -40L29 -79", INK, 5)
    return (
        base
        + box(-94, -56, 188, 104, 13, NAVY)
        + box(-85, -47, 170, 86, 6, SKY)
        + at(content, 0, -4)
        + dot(0, 43, 2.3, MINT)
        + glint(-61, -40, 1.2)
    )


def tv():
    landscape = (
        dot(48, -15, 14, GOLD)
        + cloud(-44, -7, 0.71)
        + path("M-84 29L-44 -6L-23 9L0 -21L35 16L53 6L84 28V37H-84Z", TEAL, INK, 2.4)
        + fill("M-82 34Q-10 7 81 32V40H-82Z", LIME)
    )
    return screen(landscape)


def computer():
    content = (
        box(-58, -27, 90, 55, 4, SNOW)
        + box(-58, -28, 90, 12, 2, BLUE, INK, 2)
        + line("M-48 -6H11M-48 4H-5M-48 14H-20", SILVER, 4)
        + path("M15 -6L50 8L36 12L45 26L36 32L27 18L18 28Z", INK)
    )
    return screen(content, True)


def cassette():
    return (
        box(-85, -52, 170, 104, 10, NAVY)
        + box(-76, -43, 152, 65, 7, PAPER)
        + box(-76, -43, 152, 19, 6, CORAL, INK, 2.5)
        + box(-63, -18, 126, 34, 17, SILVER, INK, 2.5)
        + ring(-45, -1, 14, SNOW)
        + ring(45, -1, 14, SNOW)
        + dot(-45, -1, 6)
        + dot(45, -1, 6)
        + box(-21, -7, 42, 12, 4, INK)
        + line("M-16 -1H-9", SNOW, 2)
        + path("M-62 51L-53 31H53L62 51Z", SLATE, INK, 2.5)
        + dot(35, 43, 3)
        + dot(-35, 43, 3)
    )


def radio():
    return (
        line("M-62 -33L50 -81", INK, 5)
        + ring(50, -81, 5, SILVER)
        + box(-69, -55, 28, 18, 6, NAVY)
        + box(-96, -47, 192, 111, 18, WOOD)
        + box(-96, -47, 192, 103, 17, ORANGE)
        + ring(-40, 5, 41, INK)
        + ring(-40, 5, 33, SLATE)
        + ring(-40, 5, 19, NAVY)
        + ring(-40, 5, 11, PAPER)
        + box(12, -30, 68, 27, 6, PAPER)
        + line("M20 -16H71", INK, 2.5)
        + line("M36 -24V-10", CORAL, 3)
        + ring(27, 23, 12, NAVY)
        + ring(66, 23, 12, SNOW)
        + glint(-71, -38, 0.8)
    )


def note():
    return (
        line("M-25 20V-23L31 -36V6", INK, 6)
        + path("M-25 -26L31 -39V-24L-25 -10Z", INK)
        + at(oval(0, 0, 14, 10, INK, None), -35, 20, 1, -22)
        + at(oval(0, 0, 14, 10, INK, None), 20, 8, 1, -22)
    )


def phone():
    return (
        box(-43, -74, 86, 148, 12, NAVY)
        + box(-36, -64, 72, 121, 8, SKY)
        + line("M-9 65H9", SNOW, 3)
        + box(-12, -68, 24, 8, 4, INK)
        + ring(0, -8, 28, TEAL)
        + path("M-13 -24L-6 -15L-12 -9Q-7 2 3 3L10 -2L18 5C12 22 -20 3 -20 -14Z", SNOW, INK, 2.3)
    )


def telephone():
    return (
        path("M-57 -29H57L87 41Q91 59 74 59H-74Q-91 57 -87 41Z", BERRY)
        + ring(0, 14, 37, PAPER)
        + ring(0, 14, 17, ROSE)
        + "".join(at(dot(0, -26, 4), 0, 14, 1, a) for a in range(0, 360, 36))
        + path("M-87 -28C-98 -82 98 -82 87 -28L83 -7H46L42 -30Q0 -43 -42 -30L-46 -7H-83Z", CORAL)
        + line("M-62 -44Q-43 -55 -17 -54", SNOW, 4)
    )


def parcel():
    return (
        box(-65, -51, 130, 114, 4, SAND)
        + path("M-65 -51L-46 -65H81L65 -51Z", BUTTER)
        + path("M65 -51L81 -65V44L65 63Z", WOOD)
        + path("M-13 -51L4 -65H26L10 -51V-19L0 -26L-13 -19Z", PAPER, INK, 2.6)
        + box(-53, 17, 54, 33, 2, SNOW, INK, 2.2)
        + line("M-43 25H-16M-43 34H-25M-43 43H-10", SLATE, 2)
    )


def key():
    return (
        path("M-37 -11H82L91 0L77 12H67V26H52V12H40V29H24V12H-37Z", GOLD)
        + ring(-51, 0, 42, GOLD)
        + ring(-57, 0, 17, PAPER)
        + line("M-7 -3H72", BUTTER, 5)
        + line("M-77 -22Q-64 -38 -43 -33", SNOW, 4)
    )


def plates():
    cat = portrait("cat")
    room = (
        box(-126, -79, 252, 143, 5, PAPER)
        + box(-33, -63, 66, 52, 4, SKY)
        + line("M0 -63V-11M-33 -37H33", SNOW, 4)
    )
    disc = ring(0, 0, 70, SILVER) + path("M0 0L-65 -18L-45 -51Z M0 0L45 51L65 18Z", LILAC, None)
    disc += fill("M0 0L-41 -55L-28 -60Z M0 0L41 55L28 60Z", SNOW) + ring(0, 0, 22, SKY) + ring(0, 0, 11, SNOW)
    player = (
        box(-53, -72, 106, 144, 14, BLUE)
        + box(-43, -61, 86, 42, 7, PAPER)
        + ring(0, 22, 33, SNOW)
        + path("M-8 8L15 22L-8 36Z", NAVY)
        + at(note(), 0, -38, 0.45)
    )
    pictures = [
        ("table", at(table(), 0, -16), "butter"),
        ("chair", chair(), "peach"),
        ("bed", bed(), "butter"),
        ("bookcase", shelf(), "mint"),
        ("sofa", sofa(), "peach"),
        ("box", box_open(), "pool"),
        ("quilt", at(quilt(), 0, 2, 1, -8), "peach"),
        ("desk", table(True) + at(lamp(), -57, -47, 0.83) + at(book(), 37, -38, 0.34, 90), "mint"),
        ("on", table() + at(cat, 0, -42, 0.45), "mint"),
        ("under", at(table(), 0, -16) + at(cat, 0, 33, 0.55), "mint"),
        ("inside_box", at(box_open(at(cat, 0, -51, 0.76)), 0, 21, 0.9), "mint"),
        ("where", table() + at(talk(label("?", 0, 0, 1.9)), 10, -51, 0.83), "butter"),
        ("room", room + at(sofa(), -40, 29, 0.65) + at(shelf(), 76, 2, 0.85), "mint"),
        ("tidy", at(shelf(), 0, 0) + spark(100, -5, 18, GOLD) + spark(-98, -37, 19, GOLD), "lilac"),
        ("radio", radio(), "pool"),
        ("tape", at(cassette(), 0, 0, 1, -12), "mint"),
        ("cd", disc, "peach"),
        ("computer", computer(), "butter"),
        ("tv", tv(), "mint"),
        ("player", at(player, 0, 0, 1, -10) + at(note(), 80, -24, 0.75, 12), "peach"),
        (
            "tape_player",
            box(-99, -59, 198, 117, 12, TEAL)
            + box(-86, -47, 171, 15, 3, SKY)
            + at(cassette(), 0, 8, 0.6)
            + ring(-75, 4, 11, SILVER)
            + ring(75, 4, 11, SILVER)
            + line("M-34 48H34", INK, 5)
            + at(note(), 108, -60, 0.7, 12),
            "butter",
        ),
        ("phone", at(phone(), 0, 0, 1, 13) + rays(-57, -42, -140), "peach"),
        ("telephone", telephone(), "mint"),
        (
            "call",
            at(bust("girl"), -22, -2, 1.11) + at(phone(), 35, 2, 0.57, -17) + rays(65, -37, -25),
            "butter",
        ),
        (
            "watching",
            at(bust("boy"), -67, 5, 1.02)
            + at(bird(), 65, 0, 0.78)
            + line("M-39 -5l9 -4M-15 -14l8 -4M6 -22l9 -4", TEAL, 3),
            "mint",
        ),
        (
            "watch_tv",
            at(tv(), 36, 0, 0.91)
            + ring(-80, 21, 40, COCOA)
            + ring(-110, 40, 8, SAND)
            + box(-122, 55, 84, 23, 10, BLUE),
            "butter",
        ),
        ("key", at(key(), 0, -1, 1.16, -26), "lilac"),
        ("music", at(note(), 8, 9, 1.92, -7) + spark(-75, -39, 17, GOLD) + spark(86, 0, 15, CORAL), "pool"),
    ]
    return {k: card(shape, t, 82) for k, shape, t in pictures}
