"""In the garden, in the field and at the kitchen table."""

from .animals import butterfly
from .everyday import scale
from .food import apple, carrot, cup, egg, glass, meal, rice, tomato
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
    PINE,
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
    fill,
    flip,
    glint,
    heart,
    leaf,
    line,
    oval,
    path,
    ring,
    shine,
    spark,
)
from .landscapes import hills, sky
from .people import bust, person
from .timepieces import flower, snowflake, sun
from .voices import thought
from .wildlife import sprout


def pineapple():
    d = "".join(
        leaf(0, -28, a, 1.7, c) for a, c in ((-51, TEAL), (51, TEAL), (-27, LIME), (27, LIME), (0, PINE))
    )
    return (
        d
        + box(-46, -41, 92, 118, 42, GOLD)
        + line(
            "M-39 -18L33 58M-46 8L18 74M-16 -37L44 26M17 -37L44 -7M-44 42L-14 74"
            "M-43 -3L-12 -36M-44 28L16 -38M-34 59L39 -19M-13 74L45 10M16 74L42 40",
            WOOD,
            2.5,
        )
        + shine(-24, -20, -46)
    )


def eggplant():
    return (
        path("M-21 -45C-29 -18 -66 -1 -58 39C-46 89 49 83 37 -3L27 -50Z", PLUM)
        + path(
            "M-31 -28Q-29 -59 0 -59Q-6 -70 9 -83L21 -78Q10 -66 14 -59"
            "Q34 -55 40 -31L23 -35L17 -19L-3 -34L-14 -20L-17 -34Z",
            MINT,
        )
        + fill("M-4 -9Q-53 24 -40 42Q-27 53 -4 -9Z", LILAC)
        + line("M-44 18Q-41 8 -31 2", SNOW, 5)
        + dot(-46, 28, 3, SNOW)
    )


def ham():
    return (
        path("M49 -24L91 -43Q84 -72 109 -65Q120 -61 117 -45Q140 -35 123 -18Q116 -11 100 -21L62 5Z", PAPER)
        + path("M-68 -45Q33 -73 67 -29Q93 12 7 47L-43 62Z", BERRY)
        + line("M-11 -47L20 25M19 -49L41 15M45 -43L58 -3", ROSE, 3.1)
        + oval(-39, 9, 60, 55, PAPER)
        + oval(-39, 9, 50, 44, CORAL)
        + oval(-45, 9, 18, 14, SNOW)
        + oval(-45, 9, 8, 6, SAND, None)
        + shine(-66, -10)
    )


def wheat():
    return (
        line("M0 -53V72", WOOD, 4)
        + leaf(0, -42, 0, 0.78, GOLD)
        + "".join(leaf(0, y, a, 0.85, GOLD) for a in (-43, 43) for y in (-22, -5, 12, 29))
        + leaf(0, 68, -53, 1.46, LIME)
        + leaf(0, 63, 51, 1.36, MINT)
    )


def planter():
    return (
        path("M-44 16L-34 70H34L44 16Z", CORAL)
        + fill("M27 17L22 67H33L42 19Z", BERRY)
        + box(-51, 10, 102, 16, 4, ORANGE)
        + glint(-28, 17, 1)
        + line("M-32 34L-29 46", PAPER, 4.5)
    )


def sunflower():
    petals = "".join(at(oval(0, -30, 10, 21, GOLD, INK, 2.3), 0, -29, 1, a) for a in range(0, 360, 30))
    core = "".join(
        dot(x, -29 + y, 1.9, SAND)
        for x in range(-14, 15, 7)
        for y in range(-14, 15, 7)
        if x * x + y * y < 289
    )
    return (
        line("M0 6V78", PINE, 8)
        + leaf(-1, 67, -58, 1.7, LIME)
        + leaf(0, 57, 51, 1.41, MINT)
        + petals
        + ring(0, -29, 23, COCOA)
        + core
    )


def thistle():
    return (
        line("M0 -7V78", PINE, 7)
        + path("M0 61L-37 56L-27 48L-53 41L-39 35L-65 15L-23 27L-23 18Z", MINT)
        + flip(path("M0 49L-22 44L-19 35L-48 24L-35 18L-62 5L-22 7L-26 -1Z", LIME))
        + path("M-29 -24L-40 -64L-22 -55L-20 -79L-9 -62L1 -83L10 -66L19 -80L23 -55L36 -69L28 -27Z", PLUM)
        + line("M-18 -28L-25 -46M0 -29V-61M18 -28L23 -49", LILAC, 4)
        + path("M-36 -41L-15 -31L-11 -43L3 -31L23 -46L24 -33L38 -38Q30 1 1 1Q-21 -1 -36 -41Z", PINE)
        + line("M-14 -21L-10 -12M5 -23L1 -9M19 -24L14 -16", MINT, 3)
    )


def herb():
    return line("M0 72Q6 5 -4 -51", PINE, 5) + "".join(
        leaf(x, y, deg, sz, c)
        for x, y, deg, sz, c in [
            (0, -30, -10, 1.37, LIME),
            (-1, -10, -55, 1.5, MINT),
            (1, 3, 48, 1.7, TEAL),
            (2, 33, -67, 1.83, LIME),
            (1, 50, 62, 1.6, MINT),
        ]
    )


def steam():
    return "".join(
        at(line("M0 6C18 -14 -17 -24 3 -43", SLATE, 5), x, y) for x, y in [(-28, 0), (0, -12), (28, 0)]
    )


def pot():
    return (
        box(-104, -5, 208, 19, 7, NAVY)
        + path("M-77 -16H77V31Q75 62 47 62H-47Q-77 62 -77 31Z", CORAL)
        + fill("M-65 42Q42 71 56 23V-13H75V31Q73 60 47 60H-47Q-60 59 -65 42Z", BERRY)
        + box(-81, -23, 162, 14, 7, ROSE)
        + line("M-61 2V25", PAPER, 6)
        + at(
            path("M-76 -27Q-60 -53 0 -52Q60 -53 76 -27Z", SILVER)
            + box(-19, -62, 38, 14, 6, NAVY)
            + line("M-44 -36L-31 -40", SNOW, 4),
            -8,
            -9,
            1,
            -8,
        )
    )


def tractor():
    return (
        box(-78, -11, 172, 45, 9, CORAL)
        + box(-54, -66, 65, 64, 5, SKY)
        + box(-63, -71, 84, 11, 4, GOLD)
        + box(48, -48, 13, 39, 4, SLATE)
        + box(43, -52, 22, 9, 3, NAVY)
        + ring(-43, 29, 40, INK)
        + ring(-43, 29, 24, GOLD)
        + ring(-43, 29, 10, SLATE)
        + ring(65, 43, 28, INK)
        + ring(65, 43, 16, GOLD)
        + dot(65, 43, 6, SLATE)
        + line("M21 1V17M31 1V17M41 1V17", COCOA, 3)
        + glint(-25, -45, 1.75, -43)
    )


def plates():
    branch = (
        path("M-111 50Q-3 7 15 -62L27 -61L16 -19L91 -32L96 -21L12 -6Q-25 46 -105 73Z", WOOD)
        + leaf(67, -23, 35, 1.43)
        + leaf(83, -25, 92, 1.41, LIME)
        + leaf(-36, 24, -29, 1.52, LIME)
        + leaf(-26, 23, 81, 1.53)
    )
    frost = at(herb(), 3, 0, 1, 50) + line("M-60 -18L-69 -21M-26 -40L-9 -59M5 -55L18 -66", SNOW, 6)
    ice = at(snowflake(), -81, -43, 0.72) + at(snowflake(), 87, 16, 0.9) + at(snowflake(), -1, 24, 0.57)
    packet = (
        path("M-50 -67H50L45 -46Q58 0 45 47L50 68H-50L-46 47Q-58 1 -46 -46Z", GOLD)
        + line("M-44 -50H44M-44 50H44")
        + ring(0, 0, 35, PAPER)
        + at(apple(), 0, 0, 0.44)
    )
    field = sky("butter") + hills() + fill("M-161 46Q0 -2 161 46V100H-161Z", GOLD)
    flower_pot = at(sunflower(), 0, -15, 0.78) + at(planter(), 0, 11, 0.92)
    spoon = oval(0, -39, 24, 31, SILVER) + box(-7, -11, 14, 86, 6, SLATE) + oval(0, -43, 19, 24, SNOW, None)
    return {
        "eggplant": card(at(eggplant(), 9, 0, 1.1, 22), "butter", 66, 81),
        "pineapple": card(at(pineapple(), 0, 1, 1, -8), "mint", 57, 81),
        "ham": card(at(ham(), -6, 4, 1.03, -5), "butter", 92),
        "pot": card(pot(), "mint", 83, 67),
        "pack": card(at(packet, 0, 2, 1.14, -10), "pool", 68, 81),
        "pour": card(
            at(glass(), -29, 40, 0.6)
            + path("M-14 -35Q-34 -31 -30 16H-20Q-25 -21 -9 -24", SKY, BLUE, 2)
            + at(glass(), 34, -48, 0.74, -113),
            "mint",
        ),
        "gram": card(scale("5 G") + at(spoon, 16, -56, 0.67, -76), "pool", 87, 64),
        "vapour": card(at(steam(), 0, -23) + at(cup(), -8, 26, 0.8), "pool", 68),
        "flavour": thought(at(strawberry_scoop(), 0, 0, 0.62), "girl", "laugh", "rose"),
        "dine": card(
            at(bust("boy", "laugh"), -65, -27, 0.93)
            + at(bust("sister", "smile"), 63, -27, 0.94)
            + box(-125, 21, 250, 52, 12, WOOD)
            + at(meal(egg(), tomato(), glass()), -64, 38, 0.47)
            + at(meal(rice(), carrot(), glass()), 65, 38, 0.49),
            "mint",
            122,
        ),
        "crop": card(at(wheat(), -54, 1, 0.8, -17) + at(wheat(), 59, 1, 0.8, 19) + wheat(), "pool", 88),
        "agriculture": field
        + at(tractor(), -31, 3, 0.91)
        + at(wheat(), 92, 23, 0.81)
        + at(wheat(), 129, 37, 0.64),
        "branch": card(branch, "butter", 0),
        "sunflower": card(at(sunflower(), 0, 4, 1.04), "pool", 55, 87),
        "thistle": card(thistle(), "butter", 36, 82),
        "herb": card(at(herb(), 0, 0, 1.02, 18), "peach", 42, 73),
        "soil": card(
            path("M-93 -12H93L74 69H-74Z", WOOD)
            + path("M-93 -12H93L88 17Q8 6 -87 27Z", COCOA)
            + at(sprout(), 0, -48, 0.83)
            + line("M0 -14V26L-11 45M0 13L24 28M-2 2L-18 17", BUTTER, 3.7)
            + dot(31, 47, 4, SAND)
            + dot(-51, 32, 3.5, SAND)
            + arrow(-105, 28, -15, 1.12, GOLD),
            "pool",
            87,
        ),
        "green_fingers": card(
            at(person("friend", "laugh", "give"), -11, 5, 0.87)
            + at(flower_pot, -85, 23, 0.74, -7)
            + at(flower_pot, 76, 7, 0.95, 5)
            + spark(105, -72, 14, ORANGE)
            + spark(-110, -50, 17, TEAL),
            "mint",
            120,
            83,
        ),
        "frost": card(frost + ice, "pool", 0),
        "climate": card(
            at(sun(), -80, -24, 0.84)
            + cloud(-46, 45, 1.2)
            + at(snowflake(), 68, 32, 1.09)
            + ring(21, 21, 17, CORAL)
            + box(11, -63, 20, 84, 8, SNOW)
            + line("M21 25V-36", CORAL, 10)
            + line("M36 -50H50M36 -32H44M36 -14H50", INK, 3.5)
            + line("M-78 56l-6 12M-47 56l-6 12M-16 56l-6 12", BLUE, 4),
            "butter",
            0,
        ),
        "harmony": card(
            at(butterfly(), -49, -26, 0.82, 18) + at(sunflower(), 35, 14, 0.91) + heart(-19, 46, 17),
            "mint",
            81,
            86,
        ),
        "beauty": card(
            at(flower(), 0, 0, 1.44)
            + leaf(-32, 40, -99, 1.7)
            + spark(80, -40, 24, GOLD)
            + spark(95, -25, 8, ORANGE),
            "mint",
            0,
        ),
    }


def strawberry_scoop():
    from .food import ice_cream, strawberry

    return at(ice_cream(), -18, -6, 0.86, -9) + at(strawberry(), 39, 25, 0.54, 12)
