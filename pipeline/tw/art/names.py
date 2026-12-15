"""Example school name tags. Family names are shared by a group, not a colour."""

from .ink import (
    BLUE,
    BUTTER,
    CORAL,
    GOLD,
    INK,
    PLUM,
    SNOW,
    TEAL,
    at,
    box,
    card,
    glint,
    star,
)
from .lettering import label
from .people import bust, head

# The cast is fictional. These cards illustrate names, not specific people.
GIVEN = {
    "Alice": "sister",
    "Bob": "friend",
    "Cindy": "girl",
    "Dale": "boy",
    "Eric": "brother",
    "Frank": "teenager",
    "Grace": "student",
    "Helen": "woman",
    "Gina": "girl",
    "Jenny": "sister",
    "Alan": "teenager",
    "Tom": "brother",
    "Mike": "boy",
    "Jack": "friend",
    "Mary": "aunt",
    "Linda": "woman",
    "Jane": "student",
    "Sally": "girl",
    "Kate": "sister",
    "Paul": "boy",
    "Anna": "girl",
    "John": "friend",
    "David": "teenager",
    "Bill": "brother",
}
FAMILY = {
    "Brown": ("father", "boy", "mother"),
    "Miller": ("teacher", "friend", "man"),
    "Green": ("mother", "girl", "father"),
    "Smith": ("aunt", "sister", "uncle"),
}


def name_tag(name, portrait, n):
    tone, edge = (("butter", TEAL), ("pool", CORAL), ("lilac", BLUE), ("mint", PLUM))[n % 4]
    tag = (
        box(-98, -59, 196, 124, 16, edge)
        + box(-98, -64, 196, 123, 16, SNOW)
        + box(-42, -80, 84, 25, 10, edge)
        + glint(-20, -70, 1.23)
        + box(-84, 11, 168, 37, 8, BUTTER, None)
        + label(name, 0, 30, 1.17)
        + portrait
    )
    return card(at(tag, 0, 2, 1, 3 if n % 2 else -3), tone, 102, 80)


def plates():
    tags = {}
    for n, (name, who) in enumerate(GIVEN.items()):
        pic = at(head(who, "laugh" if n % 4 == 1 else "smile", glasses=n % 5 == 2), 0, -22, 0.68)
        pic += star(-54, -21, 10, GOLD, INK, 2) + star(54, -21, 10, GOLD, INK, 2)
        tags["name_" + name.lower()] = name_tag(name, pic, n)
    for n, (name, (l, m, r)) in enumerate(FAMILY.items()):
        pic = at(bust(l), -47, -26, 0.51) + at(bust(r), 47, -26, 0.51) + at(bust(m), 0, -18, 0.42)
        tags["name_" + name.lower()] = name_tag(name, pic, n)
    return tags
