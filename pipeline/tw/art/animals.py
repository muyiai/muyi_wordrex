"""Animal portraits, wings, fins and habitats."""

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
    SKY,
    SLATE,
    SNOW,
    TEAL,
    WOOD,
    at,
    box,
    card,
    cheeks,
    dot,
    eyes,
    fill,
    flip,
    glint,
    leaf,
    line,
    oval,
    path,
    ring,
    shine,
    smile,
)
from .lettering import label


def pair(side):
    return side + flip(side)


def muzzle(color=PAPER):
    return (
        oval(0, 25, 33, 24, color, None)
        + line("M0 20V26Q-8 37 -16 28M0 26Q8 37 16 28", INK, 3.3)
        + path("M-10 14Q0 10 10 14Q12 18 0 23Q-12 18 -10 14Z", INK)
        + dot(-4, 16, 1.65, SNOW)
    )


def portrait(kind):
    fur = {
        "pig": ROSE,
        "tiger": ORANGE,
        "bear": WOOD,
        "cat": GOLD,
        "monkey": "#b57144",
        "dog": PAPER,
        "panda": SNOW,
        "elephant": "#93bddd",
        "frog": MINT,
    }[kind]
    ears = marks = ""
    mouth, blush, gaze = muzzle(), cheeks(0, 19, 44, 8), eyes(0, 4, 29, 6)
    if kind in ("bear", "tiger", "monkey", "panda"):
        x, y, r = (68, -2, 25) if kind == "monkey" else (48, -47, 21)
        ears = pair(
            ring(x, y, r, INK if kind == "panda" else fur)
            + dot(x, y, r * 0.57, SLATE if kind == "panda" else SAND if kind == "bear" else ROSE)
        )
    if kind == "pig":
        ears = pair(path("M-35 -42Q-48 -74 -77 -65Q-86 -55 -68 -25Z", "#ef8693"))
        mouth = oval(0, 21, 30, 21, "#fa808c") + pair(oval(11, 21, 4, 8, BERRY, None)) + smile(0, 49, 1.1)
        gaze = eyes(0, -4, 32, 6)
    if kind == "cat":
        ears = pair(
            path("M-61 -18Q-71 -49 -61 -73Q-42 -69 -24 -48Z", fur) + fill("M-57 -56L-39 -44L-56 -32Z", ROSE)
        )
        marks = pair(line("M-40 21L-81 16M-41 29L-78 35", INK, 2.6))
    if kind in ("cat", "tiger"):
        marks += fill(
            "M-9 -57Q0 -22 9 -57ZM-32 -51Q-24 -24 -19 -55ZM32 -51Q24 -24 19 -55Z",
            INK if kind == "tiger" else ORANGE,
        )
        if kind == "tiger":
            marks += pair(fill("M-66 -10L-47 -4L-68 1ZM-68 9L-48 16L-66 21Z", INK))
    if kind == "monkey":
        marks = path("M0 -20C-40 -57 -74 9 -33 25C-39 62 39 62 33 25C74 9 40 -57 0 -20Z", PAPER, COCOA, 2.2)
        marks += path("M-12 -56Q-13 -69 -32 -68Q-19 -83 0 -62Q8 -77 22 -69Q7 -67 11 -56", fur)
        mouth = smile(0, 30, 1.7, "laugh") + pair(dot(5, 18, 2))
        blush = cheeks(0, 12, 39)
        gaze = eyes(0, 0, 23, 5.5)
    if kind == "panda":
        marks = pair(at(oval(0, 0, 17, 23, INK, None), -29, 3, 1, 30))
        gaze = pair(ring(26, 0, 7, SNOW, SNOW, 1) + dot(25, 1, 5) + dot(24, -1, 1.8, SNOW))
        mouth = muzzle(SNOW)
        blush = cheeks(0, 27, 40, 9)
    if kind == "dog":
        ears = pair(path("M-26 -49Q-43 -72 -68 -53C-85 -42 -106 13 -77 20Q-64 23 -43 -9Z", WOOD))
        marks = (
            at(oval(0, 0, 27, 36, SAND, None), -31, -13, 1, 30)
            + path("M-13 31V43C-14 62 14 62 13 43V31Z", CORAL, INK, 2.7)
            + line("M0 33V44", BERRY, 2.6)
        )
        mouth = muzzle(PAPER).replace(oval(0, 25, 33, 24, PAPER, None), "")
    if kind == "elephant":
        ears = pair(oval(70, 1, 39, 54, fur) + oval(73, 1, 26, 39, "#ebb2be", None))
        marks = pair(path("M-24 35Q-33 57 -51 49Q-39 41 -39 24Z", PAPER, INK, 2.6))
        mouth = (
            path("M-17 15V45C-17 90 54 93 61 50L41 43C33 64 16 58 16 41V15", fur)
            + line("M-15 23H-1M-15 34H-4M-14 45H-3", SLATE, 3)
            + at(oval(0, 0, 11, 6, SLATE), 51, 46, 1, 20)
        )
        gaze = eyes(0, -5, 30, 5)
    if kind == "frog":
        ears = pair(ring(38, -41, 26, fur))
        gaze = pair(ring(38, -41, 18, SNOW, TEAL, 2) + dot(35, -40, 10) + dot(32, -44, 3, SNOW))
        mouth = line("M-34 5Q0 38 34 5", INK, 4) + pair(dot(6, -8, 2.2))
        blush = cheeks(0, 0, 45, 8)
    face = path("M0 -57C-43 -57 -67 -32 -68 7C-69 49 -35 61 0 61C35 61 69 49 68 7C67 -32 43 -57 0 -57Z", fur)
    return ears + face + marks + blush + gaze + mouth


def duck():
    return (
        pair(oval(25, 62, 24, 8, ORANGE, INK, 3))
        + path("M-46 -6C-74 -79 47 -91 28 -9Q64 13 82 -7Q88 58 13 60C-54 66 -82 29 -46 -6Z", GOLD)
        + path("M-44 -68Q-37 -54 -18 -56Q-20 -69 -30 -74Q-30 -65 -44 -68Z", GOLD, INK, 2.7)
        + ring(-28, -37, 6, INK)
        + dot(-30, -39, 2, SNOW)
        + cheeks(-16, -24, 0, 7)
        + path("M-47 -31L-73 -23Q-71 -12 -45 -15Q-42 -25 -47 -31Z", ORANGE)
        + path("M-3 11Q22 -1 55 19Q33 46 2 31Q-8 26 -3 11Z", BUTTER)
        + line("M28 16L44 20M23 24L35 28", ORANGE, 2.5)
        + line("M-36 -51Q-26 -60 -12 -56", PAPER, 4)
    )


def bird():
    return (
        line("M-16 24L-23 60H-33M13 24L19 60H8", INK, 5)
        + line("M-89 66Q20 55 86 66", COCOA, 8)
        + leaf(63, 62, 35, 0.8)
        + leaf(68, 64, 81, 0.74, LIME)
        + path("M35 1L78 -5L66 6L83 13L43 25Z", BLUE)
        + path("M-53 -23C-47 -72 27 -69 32 -17L53 20Q15 59 -27 39Q-64 25 -53 -23Z", SKY)
        + fill("M-52 -3Q-21 -8 6 39Q-42 49 -52 -3Z", PAPER)
        + path("M-53 -31L-73 -22L-54 -15Z", GOLD)
        + dot(-30, -29, 6)
        + dot(-32, -31, 2, SNOW)
        + oval(-22, -16, 8, 4, ROSE, None)
        + path("M-4 -8Q17 -24 48 5Q22 25 -2 10Q-9 3 -4 -8Z", BLUE)
        + line("M23 0L35 6M14 5L24 10", NAVY, 2.5)
        + glint(-10, -45, 1.1, -8)
    )


def fish():
    return (
        path("M39 1Q77 -37 97 -34Q80 0 97 34Q78 38 39 1Z", ORANGE)
        + path("M-34 -28Q-18 -68 34 -56L27 -27Z", ORANGE)
        + path("M-86 0C-65 -55 27 -57 61 0Q-4 74 -86 0Z", GOLD)
        + path("M-86 0Q-71 -33 -35 -37Q-7 0 -35 34Q-67 25 -86 0Z", BUTTER)
        + path("M-13 -5Q6 -21 26 -4Q2 21 -13 7Z", ORANGE)
        + ring(-55, -6, 7, INK)
        + dot(-57, -8, 2.3, SNOW)
        + line("M-78 6Q-72 10 -67 5", INK, 2.6)
        + line("M0 -27q9 -3 15 0M20 -18l8 3", SNOW, 4)
        + line("M65 0L80 -13M65 5L80 17", BERRY, 2)
    )


def butterfly(color=ORANGE, lower=GOLD):
    side = (
        path("M1 -8C15 -48 68 -79 78 -61C86 -40 71 6 35 11C68 32 41 79 14 49L0 22Z", INK)
        + fill("M10 -6C21 -37 49 -56 66 -57C69 -35 60 -10 45 -3Q32 3 10 2Z", color)
        + fill("M9 12Q54 9 37 46Q13 53 9 12Z", lower)
        + line("M10 1L54 -43L62 -56M23 -13L38 -52M27 -15L64 -23M10 15L35 44M18 25L48 24", INK, 2.6)
        + dot(74, -56, 3, SNOW)
        + dot(73, -44, 2.5, SNOW)
        + dot(69, -33, 2.5, SNOW)
        + dot(64, -22, 2, SNOW)
        + dot(46, 38, 2.5, SNOW)
        + dot(41, 49, 2, SNOW)
        + line("M0 -20Q3 -39 15 -44", INK, 2.5)
        + dot(15, -44, 3)
    )
    return pair(side) + oval(0, 7, 7, 33, INK) + ring(0, -23, 8, INK) + line("M0 -11V9", SLATE, 2.4)


def plates():
    group = {
        k: card(at(portrait(k), 0, 3, 1.06, -6 if k in ("cat", "panda", "monkey", "dog") else 0), t)
        for k, t in zip(
            ("pig", "cat", "bear", "dog", "elephant", "monkey", "tiger", "panda", "frog"),
            ("mint", "lilac", "pool", "mint", "butter", "mint", "pool", "rose", "butter"),
        )
    }
    group.update(
        {
            "duck": card(duck(), "pool", 66, 71),
            "bird": card(bird(), "mint", 0),
            "fish": card(
                at(fish(), 0, 2, 1.08, -9)
                + ring(-111, -33, 7, None, BLUE, 2.7)
                + ring(-95, -53, 4, None, BLUE, 2.2)
                + line("M-65 65q12 -9 24 0t24 0 M38 51q12 -9 24 0t24 0", TEAL, 3),
                "pool",
                0,
            ),
            "zoo": card(
                at(portrait("elephant"), -70, 12, 0.65, -7)
                + at(portrait("tiger"), 70, 9, 0.7, 7)
                + at(portrait("panda"), 0, 24, 0.76)
                + box(-48, -79, 96, 35, 7, GOLD)
                + label("ZOO", 0, -61, 1.1),
                "mint",
                102,
            ),
            "butterfly": card(at(butterfly(LILAC, SKY), -4, 2, 1.18, -12), "butter", 41, 80),
            "monarch_butterfly": card(at(butterfly(), 0, 3, 1.2, 6), "mint", 46, 83),
            "insect": card(
                pair(
                    line("M-34 -19L-60 -38M-45 4H-72M-42 32L-65 56", INK, 5)
                    + line("M0 -47Q4 -68 26 -73", INK, 3)
                    + dot(26, -73, 5)
                )
                + ring(0, -33, 31, INK)
                + oval(0, 13, 56, 55, CORAL)
                + line("M0 -42V67", INK, 4)
                + pair(dot(25, -14, 9) + dot(36, 17, 9) + dot(18, 43, 8))
                + shine(-30, -24),
                "mint",
            ),
        }
    )
    return group
