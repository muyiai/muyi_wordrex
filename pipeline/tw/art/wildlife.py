"""Animal portraits and encounters in the field."""

from .animals import butterfly, fish, portrait
from .everyday import camera
from .ink import (
    BLUE,
    BUTTER,
    COCOA,
    CORAL,
    GOLD,
    INK,
    LIME,
    MINT,
    ORANGE,
    PAPER,
    PINE,
    PLUM,
    ROSE,
    SAND,
    SKY,
    SLATE,
    SNOW,
    TEAL,
    WOOD,
    arrow,
    at,
    box,
    card,
    cheeks,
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
    paper,
    path,
    rays,
    ring,
    shine,
    smile,
    spark,
)
from .timepieces import sun


def waves(y=61, color=SKY):
    return at(
        path("M-180 0q20 -18 40 0t40 0t40 0t40 0t40 0t40 0t40 0t40 0t40 0V60H-180Z", color, INK, 2.6)
        + line("M-130 12h34m12 0h8M-45 28h30M53 10h41m11 0h12M120 26h19", SNOW, 5),
        0,
        y,
    )


def whale():
    return (
        path(
            "M32 24Q79 41 92 -3Q63 -3 60 -31Q85 -34 102 -16Q118 -35 143 -31Q138 -4 114 0"
            "Q104 71 -31 69C-114 70 -142 30 -114 -19C-92 -59 -24 -59 3 -24Q17 -9 32 24Z",
            BLUE,
        )
        + path("M-119 16Q-82 35 -51 7Q-22 65 52 53Q-32 88 -94 52Q-113 42 -119 16Z", PAPER)
        + line("M-101 23L-89 52M-84 22L-64 60M-70 19L-38 63", SAND, 2.5)
        + path("M-23 22Q-14 53 19 53Q21 35 4 23", SKY)
        + ring(-65, -7, 6, INK)
        + dot(-67, -9, 2.4, SNOW)
        + oval(-48, 4, 10, 5, ROSE, None)
        + line("M-96 -24l11 -8m8 -3 4 -1", SKY, 4.7)
        + path(
            "M-52 -51Q-50 -82 -73 -70C-92 -81 -68 -94 -51 -81Q-43 -75 -41 -68"
            "Q-30 -94 -12 -84C2 -74 -8 -61 -20 -69Q-32 -81 -38 -51Z",
            MINT,
            INK,
            2.8,
        )
    )


def dolphin():
    return (
        path(
            "M104 35Q88 -25 48 -44Q35 -74 0 -68Q11 -60 13 -51"
            "C-38 -64 -80 -38 -89 -4Q-124 12 -121 23Q-118 32 -84 24"
            "Q-66 33 -39 12Q2 -28 87 36Q80 59 54 68Q78 77 99 58Q115 70 133 57Q110 56 104 35Z",
            SLATE,
        )
        + fill("M-116 24L-78 10Q-65 18 -49 2Q10 -42 87 33Q6 -26 -40 15Q-59 31 -82 22Q-104 29 -116 24Z", SNOW)
        + line("M-111 21L-87 13Q-74 23 -61 9", INK, 2.6)
        + path("M-21 -5Q-17 24 22 30Q6 14 15 -3", SLATE)
        + ring(-66, -7, 5, INK)
        + dot(-67, -9, 2, SNOW)
        + shine(-39, -36, -20)
    )


def dinosaur():
    return (
        path("M-3 -37L12 -54L18 -30L40 -39L39 -16L60 -24L57 -1L78 0L70 14L85 23L65 30Z", ORANGE)
        + box(-45, 27, 26, 46, 9, TEAL)
        + box(31, 20, 23, 53, 8, TEAL)
        + path(
            "M-74 -11C-116 -6 -124 -36 -97 -47Q-90 -78 -54 -79"
            "Q-22 -82 -20 -48L-13 -10Q14 -38 47 -5Q81 30 112 4Q117 58 46 53H-26Q-71 51 -74 -11Z",
            MINT,
        )
        + fill("M-69 -13Q-66 43 -28 51L22 51Q-36 34 -44 -21Z", BUTTER)
        + path("M-37 26L-37 68Q-36 80 -64 75Q-72 73 -67 61L-64 30", MINT)
        + path("M30 29L30 66Q28 80 2 75Q-5 72 1 60L2 28", MINT)
        + ring(-62, -54, 6, INK)
        + dot(-64, -56, 2.4, SNOW)
        + dot(-100, -36, 3, INK)
        + line("M-106 -20Q-84 -16 -78 -28")
        + oval(-51, -37, 8, 4, ROSE, None)
        + dot(9, 0, 8, TEAL)
        + dot(31, 4, 5, TEAL)
        + dot(47, 15, 4, TEAL)
        + line("M-57 68v7m7 -7v7M11 68v7m8 -7v7", INK, 2.1)
        + shine(-65, -69, -8)
    )


def camel():
    return (
        path("M-57 12L-57 72H-38L-42 61L-32 21M52 22L53 72H75L70 62L70 14", WOOD)
        + line("M75 -8Q101 3 93 35", COCOA, 5)
        + oval(93, 33, 4, 8, COCOA)
        + path(
            "M-114 -42Q-113 -56 -94 -61Q-89 -77 -68 -74Q-50 -92 -50 -69L-56 -65"
            "Q-43 -57 -46 -18Q-32 -61 -14 -48Q-4 -44 6 -29"
            "C31 -77 73 -52 81 -3Q86 18 51 27L45 62L51 74H28L26 26"
            "H-19L-16 65L-11 74H-35L-43 28Q-69 17 -72 -36Q-97 -27 -114 -42Z",
            SAND,
        )
        + fill("M-56 -7Q-42 13 -25 15L52 17L43 25H-39Q-51 18 -56 -7Z", WOOD)
        + dot(-79, -59, 4)
        + dot(-105, -48, 2.8)
        + line("M-110 -40Q-97 -35 -91 -43", INK, 2.6)
        + path("M-24 -15Q9 -6 43 -15L41 11Q2 18 -24 10Z", CORAL)
        + line("M-19 -4L-9 5L1 -4L11 5L21 -4L31 5L39 -4", BUTTER, 4)
    )


def eagle():
    wing = path(
        "M4 -7Q21 -57 133 -79Q128 -57 89 -46L127 -52Q122 -32 83 -26L114 -28Q104 -10 65 -8L92 -5Q66 28 5 13Z",
        COCOA,
    ) + path("M7 -17Q43 -46 98 -60Q62 -21 9 -4Z", WOOD, INK, 2.6)
    return (
        path("M-14 32L-37 67Q0 84 37 67L12 32Z", PAPER)
        + line("M-12 69L-4 48M12 69L4 48", SAND, 3)
        + wing
        + flip(wing)
        + oval(0, 9, 26, 43, WOOD)
        + path("M-36 6Q-29 -9 -26 -24C-22 -63 33 -54 29 -20L35 7L18 1L9 15L-4 6L-18 14L-22 2Z", SNOW)
        + eyes(0, -24, 13, 4.2)
        + line("M-20 -34L-7 -30M20 -34L7 -30", INK, 3)
        + path("M-11 -13Q-2 -26 11 -13L0 1Z", GOLD)
        + path("M-18 38l-6 12l7 -1l5 6l5 -14M18 38l6 12l-7 -1l-5 6l-5 -14", GOLD)
    )


def caterpillar():
    return (
        path("M-131 41Q-21 5 115 48Q-25 117 -131 41Z", MINT)
        + line("M-107 45L127 47", PINE, 3)
        + "".join(
            ring(x, y + 18, 6, WOOD) + ring(x, y, r, c)
            for x, y, r, c in [
                (80, 22, 16, LIME),
                (55, 14, 22, MINT),
                (26, 0, 26, LIME),
                (-7, 7, 25, MINT),
                (-37, 18, 24, LIME),
            ]
        )
        + line("M-82 -17Q-84 -48 -98 -49M-64 -20Q-62 -53 -47 -55")
        + ring(-98, -49, 5, ORANGE)
        + ring(-47, -55, 5, ORANGE)
        + ring(-71, 4, 37, LIME)
        + eyes(-75, 0, 15, 4.2)
        + cheeks(-74, 10, 22, 6)
        + smile(-75, 13)
        + shine(-87, -22)
    )


def sprout():
    return (
        path("M-56 44Q-36 13 -15 19Q4 0 33 24L54 44Z", WOOD)
        + line("M0 26Q1 3 -4 -28", PINE, 6)
        + leaf(-2, -2, 48, 1.28)
        + leaf(-2, 8, -51, 1.17, LIME)
    )


def plates():
    flight = path("M-16 3Q-9 -8 0 0Q8 -9 17 0Q6 -1 0 9Z", INK)
    flock = "".join(
        at(flight, x, y, s)
        for x, y, s in [(-91, -25, 0.6), (-41, -48, 0.82), (4, -72, 0.57), (-37, 1, 0.85), (34, -28, 1.24)]
    )
    skies = paper("pool", False) + at(sun(), 83, -45, 0.71) + cloud(-89, -53, 0.94) + cloud(13, 1, 0.7)
    moving = skies + flock + fill("M-160 47Q-74 -32 33 62Q95 2 160 29V100H-160Z", TEAL) + waves(70)
    waves_back = paper("pool", False) + cloud(-110, -52, 0.93) + cloud(113, -48, 1.05)
    monarch = at(head_crown(), 0, -4, 0.97)
    return {
        "whale": waves_back + at(whale(), 0, 7, 0.98) + waves(58),
        "dolphin": waves_back
        + at(dolphin(), -3, 0, 1.01, -8)
        + waves(67, TEAL)
        + line("M-78 57l-12 -6M-63 55l-4 -12M-54 53l4 -7", BLUE, 4.2),
        "dinosaur": card(dinosaur(), "butter", 111),
        "camel": skies
        + fill("M-160 37Q-27 -10 160 42V101H-160Z", GOLD)
        + fill("M-160 73Q52 23 160 59V101H-160Z", SAND)
        + oval(0, 76, 96, 8, WOOD, None)
        + camel(),
        "eagle": paper("pool", False)
        + cloud(-75, -53, 1.1)
        + cloud(88, 53, 1.3)
        + at(eagle(), 0, 8, 1.04, -8),
        "caterpillar": card(caterpillar(), "butter", 0),
        "creature": card(
            at(butterfly(), -66, -33, 0.53, -15)
            + at(fish(), 51, 33, 0.69)
            + at(portrait("frog"), -32, 37, 0.5),
            "mint",
            103,
        ),
        "organism": card(
            microbe(-38, 0, 1.15, -40) + microbe(61, -32, 0.63, 17) + microbe(70, 37, 0.51, 43), "lilac", 0
        ),
        "living": card(at(sprout(), 0, 4, 1.65) + heart(57, -35, 18, CORAL, 11), "butter", 90),
        "migration": moving + arrow(64, 38, 14, 1.22, BUTTER),
        "migrate": moving + at(butterfly(), -63, 34, 0.69, -12) + at(butterfly(), 63, 23, 0.52, 16),
        "monarch": card(monarch, "butter", 75),
        "survive": paper("peach", False)
        + at(sun(), 77, -53, 0.63)
        + fill("M-160 8L160 19V101H-160Z", SAND)
        + line(
            "M-160 63L-117 49L-92 56L-64 42M-37 100L-10 73L-14 59L15 39M160 55L112 68L72 58M-91 56L-101 77",
            WOOD,
            3.2,
        )
        + at(sprout(), 0, -3, 1.27)
        + glint(44, -34, 1.05, -40)
        + rays(-51, -41, -160, 0.87, PINE),
        "capture": card(
            at(butterfly(), -83, -19, 0.72, -16) + at(camera(), 47, 14, 0.84) + spark(90, -40, 16, GOLD),
            "mint",
            110,
        ),
    }


def microbe(x, y, s, a):
    return at(
        "".join(at(line("M0 -36v-10", PLUM, 3), 0, 0, 1, deg) for deg in range(0, 360, 30))
        + ring(0, 0, 36, MINT)
        + ring(0, 0, 29, LIME, TEAL, 2.4)
        + oval(-5, -4, 13, 8, PLUM)
        + dot(8, 13, 4, TEAL)
        + dot(15, -14, 3.7, TEAL)
        + dot(-17, 11, 3.3, PINE)
        + shine(-23, -18),
        x,
        y,
        s,
        a,
    )


def head_crown():
    from .people import head

    return (
        path("M-68 74Q-62 14 0 18Q62 14 68 74Z", CORAL)
        + path("M-45 26L0 67L45 26", PAPER)
        + ring(0, 56, 8, GOLD)
        + at(head("father", beard=True), 0, 2, 1.12)
        + path("M-36 -33L-47 -72L-18 -53L0 -83L18 -53L47 -72L36 -33Z", GOLD)
        + box(-39, -43, 78, 14, 5, ORANGE)
        + ring(0, -46, 9, CORAL)
    )
