"""Maps, time, cause and effect, changing scenes and discovery."""

from .animals import bird, butterfly
from .counting import tick
from .everyday import mountain, photo
from .garden import planter, sunflower
from .home import box_open, parcel, phone, telephone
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
    PINE,
    PLUM,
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
    heart,
    leaf,
    line,
    path,
    rays,
    ring,
    spark,
    star,
)
from .landscapes import hills, sky, umbrella, valley
from .lettering import label
from .people import head, person
from .relations import contrast
from .school import book, pencil, ruler
from .sports import medal
from .study import lens, paper_sheet, scroll, stack, test_form
from .timepieces import calendar, clock, flower, grid, moon, sun
from .travel import door, house, map_sheet, pin, suitcase, tower
from .voices import hand_over, thought
from .wildlife import sprout


def compass():
    return (
        ring(0, -68, 13, None, COCOA, 5)
        + ring(0, 0, 68, GOLD)
        + ring(0, 0, 58, PAPER)
        + "".join(at(line("M0 -53V-46", SLATE, 3), 0, 0, 1, a) for a in range(0, 360, 15))
        + at(path("M-12 0L0 -53L12 0Z", CORAL) + path("M-12 0L0 53L12 0Z", SKY), 0, 0, 1, 31)
        + ring(0, 0, 6, INK)
        + label("N", 0, -35, 0.63, NAVY, 4)
    )


def stamp(inside, color=SNOW):
    return (
        box(-43, -49, 86, 98, 4, color) + box(-36, -42, 72, 84, 3, None, SLATE, 1.8) + at(inside, 0, 0, 0.43)
    )


def new_day(n, color=TEAL):
    return calendar(label(n, 0, 16, 1.93), color)


def clock_row():
    return "".join(
        at(clock(hour, 0, c), i * 87 - 87, 9, 0.57)
        for i, (hour, c) in enumerate([(9, SLATE), (10, TEAL), (11, SLATE)])
    )


def arrow_path():
    return line("M-88 68C-36 -9 -37 8 -10 -9S43 -68 104 -30", INK, 4) + arrow(101, -32, 27, 0.85, GOLD)


def plates():
    sequence = (
        at(new_day(3), -86, -9, 0.59)
        + arrow(-30, -9, 0, 0.59)
        + at(new_day(6, CORAL), 29, -9, 0.59)
        + tick(89, 26, 0.54)
    )
    map_in_hand = at(person("teenager", "smile", "hold"), -53, 6, 0.91) + at(map_sheet(), -53, 18, 0.43, -8)
    discovery = at(house(), 45, 16, 0.86) + map_in_hand + label("!", -97, -45, 1.43, PLUM, 4, -9)
    days = calendar(grid() + "".join(ring(-30, y, 5.2, CORAL, BERRY, 1.6) for y in (-11, 6, 23, 40)))
    token = at(pin(), 47, -28, 0.89)
    now = box(-43, -47, 86, 114, 10, BUTTER, ORANGE, 3) + clock_row() + arrow(0, -67, 90, 0.57)
    search = at(map_sheet(), -13, 0, 1.01) + at(pin(), 4, 0, 0.64) + lens(3, -3, 1.14, 4)
    trip = sky() + hills() + at(mountain(), -13, -11, 0.86) + map_in_hand + at(compass(), 81, 27, 0.79)
    full = box(-32, -60, 64, 120, 4, PAPER) + line("M-19 -45V44M-4 -45V44M11 -45V44", WOOD, 3)
    memory = at(photo(at(head("boy"), 1, -10, 0.69)), 1, 0, 0.6, 6)
    pay = at(person("friend", "smile", "give"), -74, 0, 0.87) + at(parcel(), -10, 12, 0.51)
    old = at(fade(house(), 0.75), -78, 0, 0.81) + at(tower(), 70, 0, 0.8)
    watch = at(clock(), 0, 1, 0.96)
    question = label("?", 0, 0, 2.36, PLUM, 4)
    surprise = at(door(), 42, -4, 0.91) + spark(68, -14, 22, GOLD) + rays(104, -23, -17, 1.13, GOLD)
    hero = at(person("teenager", "smile", "run"), -58, 13, 0.76)
    target = ring(0, 0, 60, SNOW) + ring(0, 0, 46, CORAL) + ring(0, 0, 30, SNOW) + ring(0, 0, 16, BERRY)
    measure = at(ruler(), 0, 40, 1.03) + at(pencil(), -10, -20, 0.91, 0)
    daisy = at(flower(), 0, -24, 0.66) + line("M0 5V52", PINE, 5) + leaf(0, 44, -58, 0.89)
    return {
        "explore": card(at(map_sheet(), -42, -3, 0.89) + at(compass(), 64, 14, 0.88), "pool", 124),
        "adventure": trip,
        "surroundings": valley() + at(person("girl", "smile", "give"), 0, 31, 0.67),
        "seek": card(search, "lilac", 0),
        "determine": card(at(map_sheet(), -10, 0, 1.07) + token + tick(69, 36, 0.63), "mint", 0),
        "measure": card(measure + line("M-92 -5V6M73 -5V6", TEAL, 3.4), "mint", 101, 72),
        "come_across": card(discovery, "butter", 111),
        "opportunity": card(hero + surprise, "pool", 110),
        "approach": card(
            at(door(), 68, -1, 0.94)
            + at(person("friend", "smile", "run"), -86, 5, 0.83)
            + arrow(-16, 8, 0, 0.91),
            "mint",
            112,
        ),
        "deliver": card(at(house(), 70, -6, 0.83) + pay + arrow(-5, -57, 0, 0.65), "mint", 117),
        "drag": card(
            at(suitcase(), -67, 13, 0.81, 16)
            + line("M-53 -44L23 -3", INK, 4.8)
            + at(person("boy", "flat", "run"), 75, 9, 0.88)
            + arrow(-8, 49, 0, 1.08),
            "pool",
            122,
            82,
        ),
        "misadventure": card(
            at(person("girl", "wow", "give"), 58, 2, 0.92)
            + at(suitcase(), -67, 32, 0.66, -72)
            + at(book(), -72, -42, 0.36, -33)
            + at(pencil(), -18, 19, 0.37, -46)
            + rays(-119, -41, -140, 0.79, CORAL),
            "peach",
            110,
        ),
        "acquire": card(hand_over(book(), "teacher", "student", True), "mint", 110),
        "gain": card(
            at(person("friend", "laugh", "cheer"), -39, 3, 0.96)
            + at(medal(), 61, 15, 0.8)
            + label("+", 61, -65, 1.14, TEAL, 5),
            "butter",
            100,
        ),
        "moment": card(
            at(clock(), -21, -5, 1.12) + lens(31, -22, 0.95, 10) + line("M-14 -4L38 -31", BERRY, 3.6),
            "mint",
            84,
            80,
        ),
        "memory": thought(memory, "teenager", "smile", "peach"),
        "regularly": card(at(days, 0, 5, 1.07) + arrow(-104, 27, 0, 0.93), "pool", 78, 86),
        "currently": card(now, "mint", 0),
        "appointed": card(
            at(new_day(8), -52, 5, 0.89) + at(clock(3, 0), 52, 4, 0.84) + tick(94, 51, 0.53), "pool", 111
        ),
        "postpone": card(sequence, "lilac", 0),
        "throughout": card(
            at(sun(), -89, -11, 0.61)
            + watch
            + at(moon(), 97, -9, 0.56)
            + line("M-108 68H112", TEAL, 5)
            + arrow(104, 68, 0, 0.71),
            "pool",
            0,
        ),
        "former": card(old + arrow(-80, -78, 90, 0.65) + arrow(3, 30, 0, 0.67, SKY), "butter", 115, 78),
        "nowadays": contrast(telephone(), phone(), arrow(), "mint"),
        "forever": card(
            path("M0 0C-135 -161 -135 161 0 0C135 -161 135 161 0 0Z", None, INK, 19)
            + line("M0 0C-135 -161 -135 161 0 0C135 -161 135 161 0 0Z", PLUM, 12)
            + heart(0, -1, 24),
            "lilac",
            0,
        ),
        "destiny": card(
            arrow_path()
            + at(person("brother"), -94, 32, 0.59)
            + star(101, -33, 31)
            + spark(129, -67, 14, ORANGE),
            "butter",
            0,
        ),
        "lose_track_of": card(
            at(phone(), -70, 1, 0.87)
            + line("M-24 0H-12M-1 0H10M23 0H33", SLATE, 4)
            + at(question, 81, 0)
            + tick(5, 0, 0.41, False),
            "pool",
            0,
        ),
        "unfold": contrast(full, scroll(), arrow(), "butter"),
        "collection": card(
            at(stamp(butterfly()), -78, -8, 0.99, -12)
            + at(stamp(bird(), BUTTER), 1, -7, 1.01, 2)
            + at(stamp(flower(), PAPER), 83, 7, 0.92, 16),
            "mint",
            121,
            73,
        ),
        "organise": card(
            at(paper_sheet(), -86, 2, 0.61, 16)
            + at(paper_sheet(), -62, 6, 0.59, -13)
            + arrow(2, 0, 0, 0.72)
            + at(stack(), 81, 0, 0.77),
            "pool",
            113,
            64,
        ),
        "wind_up": card(
            at(clock(), -32, 0, 0.94)
            + ring(30, 1, 11, GOLD)
            + line("M40 1H81", COCOA, 10)
            + ring(88, -15, 17, GOLD)
            + ring(88, 17, 17, GOLD)
            + path("M56 -36Q98 -69 122 -20", None, TEAL, 4)
            + arrow(120, -27, 68, 0.69),
            "mint",
            104,
            76,
        ),
        "aim": card(
            at(target, 32, 0, 1.11) + line("M-104 52L7 10", NAVY, 6) + arrow(1, 11, -22, 1.23, GOLD),
            "pool",
            85,
        ),
        "mystery": card(
            at(box_open(at(question, 0, -47)), 0, 6) + spark(85, -33, 15, GOLD) + spark(-72, -66, 11, BLUE),
            "lilac",
            87,
        ),
        "recover": contrast(
            at(head("boy", "sad"), 0, 0, 1.17),
            at(head("boy", "smile"), 0, 0, 1.17) + heart(42, -43, 19),
            arrow(),
            "mint",
        ),
        "completion": card(at(test_form(), -30, 1, 1.03) + tick(51, 11, 1.09), "mint", 95),
        "improve": contrast(paper_sheet("C", BERRY), paper_sheet("A+", TEAL, True), arrow(), "pool"),
        "effect": contrast(at(sprout(), 0, 6, 1.1), at(sunflower(), 0, 0, 0.97), arrow(), "pool"),
        "therefore": contrast(
            cloud(0, 4, 1.81, SLATE) + line("M-36 17l-12 22M0 17l-12 22M36 17l-12 22", BLUE, 6),
            umbrella(),
            arrow(),
            "mint",
        ),
        "maintain": card(
            at(daisy, -63, -9)
            + at(planter(), -63, 13, 0.92)
            + at(daisy, 63, -9)
            + at(planter(), 63, 13, 0.92)
            + label("=", 0, -2, 1.61, TEAL, 5),
            "mint",
            111,
            84,
        ),
        "tend": card(
            "".join(
                at(
                    cloud(0, 0, 1.18, SLATE) + line("M-19 12l-8 14M-1 12l-8 14M17 12l-8 14", BLUE, 4),
                    x,
                    -24,
                    0.8,
                )
                for x in [-105, -36, 33]
            )
            + at(sun(), 106, -31, 0.57)
            + label("IT OFTEN RAINS", 0, 45, 0.91, INK, 3.6),
            "pool",
            0,
        ),
    }
