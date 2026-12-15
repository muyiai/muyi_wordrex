"""The cast of Wordrex. Heads and limbs share coordinates so poses can tell a story."""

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
    ROSE,
    SAND,
    SILVER,
    SKY,
    SNOW,
    TEAL,
    WOOD,
    arrow,
    at,
    box,
    card,
    cheeks,
    eyes,
    fade,
    flip,
    heart,
    line,
    oval,
    path,
    rays,
    ring,
    smile,
    star,
)

# skin, hair, clothing, cut
APRICOT = "#ffc193"
NUT = "#b97049"
CREAM = "#ffd9b6"
CHESTNUT = "#693d33"
PEOPLE = {
    "boy": (APRICOT, CHESTNUT, BLUE, "short"),
    "girl": (CREAM, INK, CORAL, "buns"),
    "friend": (NUT, INK, GOLD, "curls"),
    "sister": (APRICOT, CHESTNUT, TEAL, "bob"),
    "brother": (CREAM, INK, ORANGE, "short"),
    "mother": (APRICOT, CHESTNUT, BERRY, "bun"),
    "father": (APRICOT, CHESTNUT, TEAL, "part"),
    "grandmother": (CREAM, SILVER, PLUM, "bun"),
    "grandfather": (APRICOT, SILVER, NAVY, "part"),
    "aunt": (CREAM, WOOD, PLUM, "bob"),
    "uncle": (CREAM, INK, NAVY, "part"),
    "student": (CREAM, COCOA, BLUE, "bob"),
    "teacher": (NUT, INK, PLUM, "bun"),
    "teenager": (APRICOT, COCOA, CORAL, "part"),
    "woman": (NUT, INK, CORAL, "curls"),
    "man": (NUT, INK, BLUE, "short"),
}


def head(who="boy", mood="smile", closed=False, glasses=False, beard=False):
    skin, hair, shirt, cut = PEOPLE[who]
    rear = oval(0, -5, 38, 36, hair)
    if cut == "bob":
        rear = box(-41, -38, 82, 72, 26, hair)
    if cut in ("bun", "buns"):
        if cut == "buns":
            rear += ring(-32, -27, 15, hair) + ring(32, -27, 15, hair)
        else:
            rear += ring(0, -38, 16, hair) + line("M-14 -36Q0 -42 14 -36", GOLD, 4)
    if cut == "curls":
        rear += "".join(
            ring(x, y, 15, hair, hair, 3)
            for x, y in [(-31, -14), (-23, -28), (-11, -31), (1, -35), (16, -32), (29, -22), (30, -8)]
        )
    side = ring(34, 6, 9, skin) + line("M35 4Q40 3 38 8", WOOD, 1.8)
    face = side + flip(side) + box(-34, -26, 68, 63, 28, skin)
    bang = {
        "short": "M-35 -4Q-41 -30 -15 -36L-21 -45Q-7 -46 2 -40Q36 -43 35 -4L18 -21L18 -13L10 -20Q-12 -10 -35 -4Z",
        "part": "M-35 -1Q-43 -40 4 -40Q37 -39 35 -1Q25 -6 18 -22Q-2 -8 -35 -1Z",
        "curls": "M-34 -2Q-43 -35 -1 -38Q38 -38 34 -2Q24 -1 21 -14Q14 -6 6 -14Q-5 -6 -15 -14Q-24 -7 -34 -2Z",
        "bun": "M-35 -3Q-38 -39 0 -40Q38 -39 35 -1Q22 -6 11 -24Q-4 -8 -35 -3Z",
    }.get(cut, "M-34 -2Q-42 -40 0 -40Q39 -40 34 -2L19 -5L14 -17L12 -6L-25 -7L-26 -13L-29 -4Z")
    face += path(bang, hair, INK, 2.9) + fade(line("M-20 -27Q-14 -32 -6 -32", SNOW, 3), 0.34)
    if beard:
        face += path("M-33 11Q-12 24 0 16Q12 23 33 11Q31 44 0 45Q-31 44 -33 11Z", hair, INK, 2.7)
    face += cheeks(0, 15, 23, 6) + eyes(0, 6, 14, 3.5, closed)
    if mood in ("sad", "wow", "angry", "anxious"):
        side = line("M-21 -5L-11 -1" if mood == "angry" else "M-21 -1L-12 -5", INK, 2.5)
        face += side + flip(side)
    if mood == "anxious":
        face += path("M26 -4Q16 10 26 11Q36 9 26 -4Z", SKY, INK, 1.6)
    if who in ("grandfather", "grandmother", "teacher") or glasses:
        face += (
            ring(-15, 6, 11, None, INK, 2.4) + ring(15, 6, 11, None, INK, 2.4) + line("M-4 6Q0 3 4 6", INK, 2)
        )
    if who in ("father", "grandfather", "uncle"):
        face += path("M-11 18Q-9 13 0 15Q9 13 11 18Z", hair, INK, 1.8)
    face += (
        line("M-6 23Q0 29 6 23", PAPER, 2.7)
        if beard
        else smile(0, 21, 0.76, "sad" if mood in ("angry", "anxious") else mood)
    )
    return rear + face


def bust(who="boy", mood="smile", closed=False, **opts):
    skin, hair, shirt, cut = PEOPLE[who]
    return (
        path("M-48 55Q-47 20 0 19Q47 19 48 55Q48 64 0 64Q-48 64 -48 55Z", shirt)
        + path("M-17 28Q-17 48 0 42Q17 48 17 28Z", PAPER, INK, 2.4)
        + line("M-29 53V60M29 53V60", INK, 2.6)
        + at(head(who, mood, closed, **opts), 0, -4)
    )


def limb(d, color, width=12):
    return line(d, INK, width + 5.5) + line(d, color, width)


def person(who="boy", mood="smile", pose="stand", *, closed=False):
    """Standing figure, height 164. Left/right wrists can be directed to props."""
    skin, _, shirt, _ = PEOPLE[who]
    poses = {
        "stand": (-40, 23, 40, 23),
        "wave": (-58, -32, 39, 24),
        "cheer": (-52, -39, 52, -39),
        "explain": (-54, -10, 35, 22),
        "think": (-19, -19, 31, 19),
        "give": (-50, -3, 50, -3),
        "point": (-61, 0, 41, 23),
        "run": (-55, -18, 55, 21),
        "clasp": (-5, 6, 5, 6),
        "stretch": (-64, -2, 64, -2),
        "hold": (-17, 15, 17, 15),
        "read": (-27, 12, 27, 12),
    }
    lx, ly, rx, ry = poses[pose] if isinstance(pose, str) else pose
    legs = ""
    for sign in (-1, 1):
        a = sign * (44 if pose == "run" else 14)
        h = (56 if sign == 1 else 65) if pose == "run" else 68
        knee = (0 if sign == 1 else -43) if pose == "run" else a
        legs += limb(f"M{sign * 11} 23L{knee} 47L{a} {h}", NAVY, 15)
        shoe = box(-11, -4, 26, 14, 6, shirt, INK, 2.9) + line("M-8 5H11", PAPER, 2.5)
        legs += at(shoe if sign == 1 else flip(shoe), a, h)
    body = (
        path("M-22 29L-23 -3Q0 -24 23 -3L22 29Z", shirt, INK, 3.2)
        + box(-23, 24, 46, 8, 2, shirt, INK, 2.8)
        + star(0, 10, 8, BUTTER, INK, 1.6)
    )
    arms = ""
    for sign, x, y in ((-1, lx, ly), (1, rx, ry)):
        bend = (
            sign * 32,
            18 if pose in ("think", "clasp", "hold", "read") else 6 if pose == "run" and sign < 0 else 0,
        )
        arms += limb(f"M{sign * 18} 0Q{bend[0]} {bend[1]} {x} {y}", shirt, 12) + ring(
            x, y, 7.8, skin, INK, 2.6
        )
    face = at(head(who, mood, closed), 0, -40, 0.89, -6 if pose in ("wave", "think") else 0)
    return legs + body + arms + face


def relatives(primary, *others):
    size = 1 if len(others) == 1 else 0.82
    if primary in ("son", "daughter", "brother", "sister"):
        mark = "boy" if primary == "son" else "girl" if primary == "daughter" else primary
        side = others[0]
        return card(
            at(bust(side), 50, -4, 1.05) + at(bust(mark), -43, 13, 0.94) + arrow(-46, -57, 90, 0.83),
            "mint",
            100,
        )
    parts = "".join(at(bust(k), x, 10, size) for k, x in zip(others, [48] if len(others) == 1 else [-74, 74]))
    if primary:
        parts += at(bust(primary), -43 if len(others) == 1 else 0, 10, 1.08)
        parts += arrow(-43 if len(others) == 1 else 0, -62, 90, 0.79)
    return card(parts, "butter", 98)


def family():
    return (
        at(bust("mother"), -54, -12, 1.04)
        + at(bust("father"), 54, -12, 1.04)
        + at(bust("girl"), -25, 27, 0.77)
        + at(bust("boy"), 34, 27, 0.77)
        + heart(0, -66, 17)
    )


def body_part(key):
    if key in ("head", "body", "leg", "arm", "hand", "foot"):
        x, y, angle = {
            "head": (93, -51, 171),
            "leg": (68, 48, 180),
            "foot": (66, 73, 180),
            "arm": (64, -41, 118),
            "hand": (105, -21, 155),
            "body": (101, 0, 180),
        }[key]
        shape = person("boy", pose="stretch")
        if key == "body":
            shape += line("M66 -81H77V81H66", BERRY, 4)
            x = 106
        if key == "head":
            shape = at(shape, -15, 1) + ring(-15, -42, 45, None, BERRY, 3.5)
            x = 66
        if key == "arm":
            shape += line("M29 -14V-20H57V-14", BERRY, 3.3)
            x, y, angle = 63, -49, 127
        if key == "leg":
            shape += line("M31 33H38V59H31", BERRY, 3.3)
        return card(shape + arrow(x, y, angle, 1.04), "butter", 54, 81)
    face = at(head("boy"), -17, 4, 1.85)
    face += path("M-18 20l-4 9q4 4 9 0", None, WOOD, 3)
    if key == "skin":
        # Detail window showing the surface and layers, rather than pointing to a facial feature.
        patch = (
            path("M-52 -30L0 -53L55 -31V28L0 53L-52 29Z", ROSE)
            + path("M-52 -17L0 5L55 -18V16L0 39L-52 16Z", GOLD)
            + path("M-52 -30L0 -53L55 -31L0 -7Z", APRICOT)
            + path("M-52 -30V-13L0 10L55 -14V-31L0 -7Z", SAND)
            + line("M-8 -32q0 -12 -7 -19M15 -24q0 -10 -5 -16M-22 -20q0 -6 -6 -12", COCOA, 2.3)
        )
        return card(at(patch, 0, 13, 1.19) + arrow(67, -57, 125), "mint")
    if key == "face":
        return card(face + line("M-83 25Q-72 84 -17 84T49 25", BERRY, 4), "pool", 0)
    if key == "beard":
        return card(at(head("man", beard=True), -17, 1, 1.77) + arrow(64, 59, 183), "pool", 0)
    x, y, a = {
        "ear": (95, 14, 180),
        "eye": (48, 15, 180),
        "nose": (15, 27, 180),
        "mouth": (29, 46, 180),
        "jaw": (45, 74, 180),
        "cheek": (64, 34, 180),
        "skin": (67, 31, 179),
        "throat": (47, 78, 180),
    }[key]
    if key == "throat":
        face = (
            box(-40, -4, 45, 94, 16, APRICOT)
            + at(head(), -18, -22, 1.56)
            + oval(-16, 58, 15, 24, ROSE, WOOD, 2)
        )
        x, y, a = 28, 60, 180
    return card(face + arrow(x, y, a, 0.98), "mint", 0)


def plates():
    group = {
        k: body_part(k)
        for k in "face ear eye nose mouth arm hand head body leg foot jaw beard skin cheek throat".split()
    }
    group.update(
        {
            k: card(at(bust(k), 0, -10, 1.35), tone)
            for k, tone in [
                ("boy", "peach"),
                ("girl", "pool"),
                ("woman", "lilac"),
                ("man", "mint"),
                ("teenager", "butter"),
            ]
        }
    )
    group.update(
        {
            "family": card(family(), "peach", 97),
            "mother": relatives("mother", "girl"),
            "father": relatives("father", "girl"),
            "grandmother": relatives("grandmother", "boy"),
            "grandfather": relatives("grandfather", "boy"),
            "parent": card(
                at(bust("mother"), -45, -3)
                + at(bust("father"), 45, -3)
                + at(bust("boy"), 0, 37, 0.61)
                + arrow(-48, -71, 90, 0.65)
                + arrow(48, -71, 90, 0.65),
                "pool",
                83,
            ),
            "grandparent": card(
                at(bust("grandmother"), -45, 0) + at(bust("grandfather"), 45, 0) + heart(0, -65, 13),
                "mint",
                89,
            ),
            "brother": relatives("brother", "sister"),
            "sister": relatives("sister", "brother"),
            "son": relatives("son", "father"),
            "daughter": relatives("daughter", "father"),
            "aunt": relatives("aunt", "mother", "boy"),
            "uncle": relatives("uncle", "father", "girl"),
            "friend": card(
                at(bust("friend"), -42, 0, 1.1, 9) + at(bust("boy"), 44, 0, 1.1, -9) + heart(-2, -59),
                "butter",
                89,
            ),
            "funny": card(
                at(head("friend", "laugh", True), 0, 2, 1.74, 8)
                + rays(81, -20, -15, 1.4)
                + rays(-78, -36, -146, 1.4)
                + star(84, 42, 13),
                "butter",
            ),
            "happy": card(
                person("girl", "laugh", "cheer", closed=True) + heart(-78, -56, 14) + star(70, -52, 11),
                "mint",
                47,
            ),
        }
    )
    return group
