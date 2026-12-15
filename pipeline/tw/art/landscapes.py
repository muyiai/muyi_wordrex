"""Terrains, weather and voyages. Each scene is drawn in world coordinates."""

from .animals import fish
from .everyday import mountain
from .ink import (
    BLUE,
    BUTTER,
    COCOA,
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
    fade,
    fill,
    flip,
    glint,
    line,
    oval,
    paper,
    path,
    rays,
    ring,
    spark,
)
from .lettering import label
from .timepieces import moon, snowflake, sun
from .travel import car
from .wildlife import waves


def sky(tone="pool"):
    if tone == "night":
        return (
            paper("night", False)
            + at(moon(), -86, -54, 0.53)
            + "".join(
                spark(x, y, r, BUTTER)
                for x, y, r in [(-24, -44, 7), (62, -83, 6), (91, -47, 8), (104, -25, 4), (-136, -78, 6)]
            )
        )
    return paper(tone, False) + at(sun(), 81, -48, 0.65) + cloud(-82, -47, 1.16) + cloud(138, -33, 0.91)


def pine(x=0, y=0, s=1, color=TEAL):
    return at(
        box(-8, 20, 16, 54, 3, WOOD)
        + path("M0 -81L-41 -22L-27 -23L-55 17L-38 15L-65 53H65L38 15L55 17L27 -23L41 -22Z", color)
        + fill("M0 -75L39 -25L25 -26L51 14L34 12L60 51H0Z", PINE)
        + line("M-24 -21L0 -30L22 -23M-33 14L0 4L34 14", INK, 2.8),
        x,
        y,
        s,
    )


def dunes():
    return (
        sky("butter")
        + fill("M-160 23Q-74 -32 58 25L160 -3V100H-160Z", SAND)
        + fill("M-160 57Q-89 -3 16 25T160 1V100H-160Z", GOLD)
        + fill("M-160 54Q-55 93 49 50T160 32V100H-160Z", ORANGE)
        + line("M-160 56Q-63 90 29 57M42 52Q78 37 100 31", BUTTER, 4)
        + line("M-52 6Q-28 6 -6 14M7 16l6 2", BUTTER, 3)
    )


def hills():
    return (
        fill("M-160 1Q-94 -50 -26 12T160 -37V100H-160Z", TEAL)
        + fill("M-160 -22Q-63 0 8 54Q96 -12 160 1V100H-160Z", MINT)
        + fill("M-160 52Q-53 20 29 60Q76 20 160 12V100H-160Z", PINE)
    )


def valley():
    return (
        sky()
        + at(mountain(), 2, -1, 0.72)
        + fill("M-160 -51Q-83 -40 7 44Q72 -12 160 -36V101H-160Z", TEAL)
        + fill("M-160 -10Q-99 -12 -10 55Q76 10 160 1V101H-160Z", MINT)
        + fill("M4 40Q45 44 23 57Q-9 73 43 77Q68 79 82 100H7Q-3 88 -35 82Q-62 69 7 56Q30 49 4 40Z", BLUE)
        + line("M-2 71q16 9 36 8M5 59l9 -3", SKY, 3)
        + pine(-122, 13, 0.68)
        + pine(-73, 30, 0.4)
        + pine(130, 40, 0.69)
    )


def terraces():
    d = sky("butter") + fill("M-160 46Q-107 -50 -24 -27T160 23V101H-160Z", TEAL)
    for i, (x, y, c) in enumerate(
        [
            (31, -38, LIME),
            (15, -21, MINT),
            (-12, -4, LIME),
            (-39, 15, GOLD),
            (-77, 34, LIME),
            (-116, 61, GOLD),
        ]
    ):
        d += path(f"M{x} {y} Q{x + 20} {y - 23} 166 {y - 17}V105H{x - 14}Z", PINE, INK, 2)
        d += path(
            f"M{x} {y} Q{x + 26} {y - 26} 167 {y - 20}L166 {y - 4}Q{x + 97} {y - 16} {x + 49} {y + 3}Q{x - 10} {y + 13} {x} {y}Z",
            c,
            INK,
            2,
        )
    return (
        d
        + fill("M-160 31Q-115 22 -101 69Q-136 95 -160 97Z", LIME)
        + pine(-139, -6, 0.50)
        + pine(-110, 5, 0.34)
    )


def boat(x=0, y=0, s=1):
    return at(
        path("M-78 22H80Q70 53 45 56H-44Q-68 46 -78 22Z", CORAL)
        + line("M-60 35H60", PAPER, 4)
        + line("M0 -77V22", COCOA, 5)
        + path("M-7 -68L-63 11L-7 9Z", SNOW)
        + path("M7 -55L56 11H7Z", BUTTER)
        + path("M2 -76L32 -69L2 -60Z", CORAL),
        x,
        y,
        s,
    )


def waterfall():
    return (
        sky()
        + hills()
        + fill("M-160 6L-116 -8L-46 -17L34 -16L160 4V100H-160Z", SLATE)
        + fill("M-160 16L-93 3L-76 40L-28 57L69 30L96 14L160 11V100H-160Z", NAVY)
        + path("M-48 -16H36Q34 34 67 70H-80Q-46 37 -48 -16Z", SKY)
        + line("M-45 -11H32M-32 -1Q-28 31 -51 59M-16 -8L-19 37M3 -6Q1 39 13 55M25 -5Q21 26 37 47", SNOW, 5)
        + fill("M-160 61H160V100H-160Z", TEAL)
        + cloud(-46, 73, 1.23)
        + cloud(36, 65, 1.3)
        + cloud(0, 70, 0.85)
        + line("M-125 83H-45M-26 83H-10M19 76H51M66 76H91", SKY, 4)
        + pine(-110, -31, 0.45)
        + pine(-81, -34, 0.32)
        + pine(107, -29, 0.5)
    )


def rainbow():
    arcs = "".join(
        path(f"M{-r} 44A{r} {r} 0 0 1 {r} 44", None, c, 11)
        for r, c in zip(range(125, 54, -11), (CORAL, ORANGE, GOLD, LIME, TEAL, BLUE, PLUM))
    )
    return arcs + cloud(-98, 62, 1.6) + cloud(100, 59, 1.5) + spark(-52, -1, 11) + spark(43, 17, 12)


def storm(lightning=True, rain=True):
    d = paper("night", False)
    if rain:
        d += "".join(
            at(line("M0 0l-12 22", SKY, 3.9), x + dy, y)
            for y, dy in [(-21, 0), (19, 14), (60, 0)]
            for x in range(-122, 145, 32)
        )
    d += path(
        "M-107 -20Q-147 -28 -123 -52Q-117 -64 -84 -63Q-53 -110 -11 -72"
        "Q38 -103 67 -65Q136 -69 128 -32Q126 -20 106 -20Z",
        SLATE,
    )
    d += cloud(-13, -12, 2.1, SILVER)
    if lightning:
        d += path("M-2 -36L-46 28L-5 23L-23 87L52 -2L8 3L37 -36Z", GOLD)
        d += glint(6, -24, 0.95, -56) + rays(60, 6, 2, 1.13, BUTTER) + rays(-55, 18, 188, 1.19, BUTTER)
    return d


def umbrella():
    return (
        line("M0 -57V51Q-6 76 -22 61", INK, 7)
        + path("M-92 1Q-89 -57 0 -65Q86 -61 92 1Q66 -13 44 1Q22 -13 0 1Q-19 -13 -45 1Q-71 -13 -92 1Z", CORAL)
        + path("M-45 1Q-44 -47 0 -65Q43 -44 44 1Q22 -13 0 1Q-19 -13 -45 1Z", GOLD)
        + line("M0 -75V-65", INK, 6)
        + glint(-61, -33, 1.2, -39)
    )


def reef():
    coral = line("M0 32V-25M0 2Q-23 3 -24 -21M0 14Q25 17 25 -13", INK, 16) + line(
        "M0 32V-25M0 2Q-23 3 -24 -21M0 14Q25 17 25 -13", CORAL, 10
    )
    return (
        box(-160, -100, 320, 200, 0, SKY, None)
        + fade(fill("M-56 -100L-127 100H-89L-35 -100ZM-20 -100L-72 100H-60L-13 -100Z", SNOW), 0.43)
        + fill("M-160 45Q-113 8 -45 64Q43 94 160 17V100H-160Z", TEAL)
        + fill("M-160 54Q-27 98 160 49V100H-160Z", SAND)
        + oval(25, 77, 99, 17, SLATE)
        + at(coral, 9, 26, 1.51, -16)
        + at(coral, 80, 41, 1.03, 22)
        + at(coral, -77, 53, 0.9, 6)
        + at(fish(), 73, -54, 0.54)
        + at(flip(fish()), -74, -23, 0.41)
        + ring(-20, -48, 5, None, SNOW, 2.8)
        + ring(-10, -65, 8, None, SNOW, 3)
    )


def plates():
    canyon_side = (
        path("M-167 -78L-108 -69L-85 -25H-52L-44 24L-11 61L-157 100H-167Z", SAND)
        + fill("M-88 -23L-53 -23L-44 24L-11 60L-93 68Z", WOOD)
        + line("M-158 -42L-110 -39M-161 -25H-99M-161 19L-106 10M-164 40L-98 27M-82 -1L-61 -4", COCOA, 3)
    )
    tower = (
        box(-54, 0, 108, 65, 3, PAPER)
        + box(-60, -3, 120, 12, 3, SLATE)
        + path("M-51 -4A51 51 0 0 1 51 -4Z", MINT)
        + path("M-9 -4Q-10 -55 15 -53L39 -32Q18 -39 16 -4Z", NAVY)
        + at(box(-12, -64, 24, 66, 4, SLATE) + box(-17, -64, 34, 10, 2, SKY), 7, -17, 1, 51)
        + box(-17, 29, 34, 36, 6, WOOD)
        + ring(-31, 27, 7, SKY)
        + ring(31, 27, 7, SKY)
    )
    cliffs = fill("M-160 -48L-47 8L-9 108H-160ZM160 -42L48 7L12 110H160Z", TEAL)
    channel = (
        box(-160, -100, 320, 200, 0, SKY, None)
        + fill("M-160 -100H-45Q-81 -23 -32 3T-52 101H-160Z", MINT)
        + fill("M160 -100H25Q-17 -25 36 3T12 101H160Z", LIME)
    )
    shelf = path("M-150 44L-61 -21L139 -17L61 53L-128 67Z", SNOW) + path(
        "M-150 44L61 53L139 -17V-1L61 75L-144 67Z", SKY
    )
    ocean = paper("pool", False) + fill("M-160 -100H160V100H-160Z", SKY)
    world = (
        ocean
        + fill(
            "M-160 -100H-39L-60 -55L-80 -51L-91 -13L-39 25L-48 44L-74 74L-91 101H-100L-109 29L-99 12L-136 -18L-160 -32Z",
            MINT,
        )
        + fill(
            "M160 -100H76L54 -72L80 -49L36 -44L13 -12L24 14L56 14L79 66L106 48L131 3L109 -41L160 -42Z", LIME
        )
    )
    return {
        "pine": card(pine(0, 0, 1.04), "butter"),
        "rainbow": paper("pool", False) + rainbow(),
        "terrace": terraces(),
        "steep": sky()
        + path("M-167 89L-73 66L16 -79H166V105H-167Z", TEAL)
        + line("M-58 77L31 -63H160", LIME, 7)
        + arrow(-49, -13, -60, 1.7)
        + pine(97, -42, 0.39),
        "valley": valley() + arrow(5, 0, 89, 1.12, GOLD),
        "path": sky()
        + hills()
        + fill("M-18 36Q-80 49 12 58Q75 68 -64 102H47Q120 66 27 54Q-54 50 -18 36Z", BUTTER)
        + pine(-120, -2, 0.82)
        + pine(77, 7, 0.45),
        "canyon": sky("peach")
        + hills()
        + canyon_side
        + flip(canyon_side)
        + fill("M0 28Q-40 46 -9 61T-82 100H-3Q67 80 13 60T0 28Z", SKY),
        "basin": sky()
        + hills()
        + path("M-164 -28Q-108 -27 -76 35Q-20 61 65 37Q98 -26 164 -28V110H-164Z", PINE)
        + oval(0, 46, 83, 21, LIME)
        + oval(14, 46, 44, 11, SKY)
        + arrow(0, 2, 90, 1.11, GOLD),
        "waterfall": waterfall(),
        "narrow": sky()
        + cliffs
        + path("M-49 10L-11 102H14L50 9Q-2 27 -49 10Z", SAND)
        + arrow(-54, 57, 0, 1.05, GOLD)
        + arrow(54, 57, 180, 1.05, GOLD),
        "tunnel": sky()
        + path("M-200 101Q-68 -179 47 -42L186 101Z", TEAL)
        + path("M-75 75V29A75 75 0 0 1 75 29V75Z", SILVER)
        + path("M-58 79V29A58 58 0 0 1 58 29V79Z", INK)
        + fill("M-38 25H38L102 102H-102Z", SLATE)
        + at(car(), -10, 44, 0.47)
        + line("M15 85L21 98M6 62L10 72", PAPER, 5),
        "desert": dunes()
        + line("M-94 40V-28M-94 10Q-122 13 -122 -10M-94 -1Q-66 0 -66 -19", INK, 20)
        + line("M-94 40V-28M-94 10Q-122 13 -122 -10M-94 -1Q-66 0 -66 -19", PINE, 14),
        "observatory": sky("night") + hills() + at(tower, 12, 0, 1.13) + pine(-116, 33, 0.51),
        "reef": reef(),
        "channel": channel + at(boat(), -12, -24, 0.48) + arrow(-84, 23, 22, 0.92) + arrow(90, 42, 191, 0.92),
        "atlantic": world
        + label("ATLANTIC", -14, -26, 0.64, NAVY, 4.6)
        + at(boat(), -7, 18, 0.44)
        + line("M-18 46H7M-13 53H-4", SNOW, 3),
        "sail": sky()
        + waves(33)
        + at(boat(), 0, -4, 1.1)
        + waves(61, TEAL)
        + line("M-124 -8h28M-145 6h52", BLUE, 3.5),
        "sheet": ocean + shelf + at(snowflake(), -17, 17, 0.54) + glint(64, 13, 2, -28, SKY),
        "thunder": storm(True, False),
        "the_elements": storm() + at(flip(umbrella()), -61, 30, 0.54, -36),
        "rain_cats_and_dogs": storm(False, True)
        + at(umbrella(), 0, 29, 0.8, -8)
        + line("M-129 88H-68M-103 80H-59M56 85H118", SKY, 4),
        "breathtaking": sky("night")
        + path("M-160 -5Q-60 -14 16 -55T180 -80", MINT, MINT, 12)
        + at(mountain(), 7, 6, 1.22)
        + waves(62, BLUE)
        + pine(-110, 44, 0.69)
        + pine(127, 21, 0.77),
        "grand": sky("peach")
        + at(mountain(), 0, 13, 1.56)
        + cloud(-56, 41, 1.6)
        + cloud(125, 32, 0.95)
        + pine(133, 50, 0.59),
        "shallow": sky()
        + fill("M-160 18H160V99H-160Z", SKY)
        + fill("M-160 27Q-49 32 160 81V102H-160Z", GOLD)
        + line("M-160 18H160", BLUE, 3)
        + at(fish(), 81, 42, 0.32)
        + arrow(-46, -10, 90, 1),
        "platform": sky()
        + hills()
        + box(-71, 1, 21, 100, 2, WOOD)
        + box(55, 1, 21, 100, 2, WOOD)
        + box(-107, -8, 214, 24, 5, SAND)
        + line("M-99 -8V-49H98V-8M-53 -49V-8M22 -49V-8", INK, 5)
        + arrow(0, -53, 90, 0.96),
    }
