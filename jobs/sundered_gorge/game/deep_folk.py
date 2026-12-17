"""Figures of those who live behind the crack in the gorge, painted like the others (no tkinter). See creatures.py and beasts.py."""
import beasts
import creatures
from creatures import INK, TOOTH, oval
from pixels import Picture

EMBER, FLAME, HOT = (196, 70, 34), (250, 150, 50), (255, 226, 130)
VIOLET, PALE = (92, 70, 124), (184, 172, 196)


def dyed(p, change):
    """The same picture in other colours. change: a colour -> a colour."""
    p.rows = [[colour if colour is None or colour == INK else tuple(max(0, min(255, int(c))) for c in change(*colour)) for colour in row]
              for row in p.rows]
    return p


def ember_hound():
    p = dyed(beasts.hound("wolf"), lambda r, g, b: (r * .55 + 18, g * .42, b * .4))
    for x, y in ((34, 22), (42, 27), (50, 21), (58, 27), (64, 23), (26, 15)):               # cracks with fire in them
        p.line([(x, y), (x + 4, y + 5)], EMBER, 3)
        p.line([(x, y), (x + 3, y + 4)], FLAME, 1)
    for x in range(30, 66, 6):
        p.polygon([(x - 2, 18), (x + 1, 6), (x + 4, 18)], EMBER)
        p.polygon([(x, 18), (x + 1, 11), (x + 3, 18)], FLAME)
    p.rect(17, 16, 21, 18, HOT)
    return p


def glass_spider():
    return dyed(beasts.spider(), lambda r, g, b: (r * .6 + 30, g * 1.1 + 46, b * 1.1 + 60))


def stone_back():
    """Boulders that stand up."""
    p = Picture(84, 92, None)
    rock, shade, light, moss = (124, 120, 112), (86, 82, 78), (164, 158, 146), (88, 112, 66)

    def block(x0, y0, x1, y1, colour=rock):
        p.polygon([(x0 + 3, y0), (x1 - 4, y0 + 1), (x1, y1 - 5), (x1 - 3, y1), (x0 + 2, y1), (x0, y0 + 6)], INK)
        p.polygon([(x0 + 4, y0 + 2), (x1 - 5, y0 + 3), (x1 - 2, y1 - 5), (x1 - 4, y1 - 2), (x0 + 3, y1 - 2), (x0 + 2, y0 + 7)], colour)
        p.polygon([(x0 + 4, y0 + 2), (x1 - 6, y0 + 3), (x1 - 10, y0 + 7), (x0 + 4, y0 + 8)], light)
        p.line([(x1 - 4, y0 + 8), (x1 - 4, y1 - 5)], shade, 3)
    block(20, 64, 39, 91, shade)
    block(45, 64, 64, 91, shade)
    block(1, 34, 19, 60)
    block(0, 56, 18, 80, shade)
    block(65, 34, 83, 60)
    block(66, 56, 83, 80, shade)
    block(15, 24, 69, 68)
    block(28, 4, 56, 32)
    p.line([(30, 40), (38, 50), (34, 60)], INK, 1)
    p.line([(58, 36), (52, 46), (56, 56)], INK, 1)
    for x, y in ((20, 26), (32, 24), (60, 27), (6, 35), (70, 35), (36, 5)):
        oval(p, x, y, 5, 2, moss)
    for x in (36, 48):
        p.rect(x - 3, 16, x + 3, 20, INK)
        p.rect(x - 1, 17, x + 1, 19, FLAME)
    p.rect(36, 25, 49, 26, INK)
    return p


def wraith():
    """Ash in the shape of a cloak, and nothing in the hood."""
    p = Picture(64, 76, None)
    ash, dark, light = (96, 94, 106), (58, 56, 68), (138, 136, 150)
    p.polygon([(20, 22), (44, 22), (56, 60), (50, 72), (44, 62), (38, 75), (31, 63), (24, 75), (19, 62), (12, 71), (8, 58)], INK)
    p.polygon([(22, 24), (42, 24), (53, 59), (50, 67), (44, 58), (38, 70), (31, 58), (24, 70), (19, 58), (13, 66), (11, 58)], ash)
    p.polygon([(22, 26), (30, 26), (24, 58), (15, 58)], light)
    p.polygon([(36, 26), (42, 26), (51, 58), (42, 56)], dark)
    for side in (-1, 1):
        elbow, hand = (32 + side * 20, 36), (32 + side * 27, 26)
        p.line([(32 + side * 9, 28), elbow, hand], INK, 8)
        p.line([(32 + side * 9, 28), elbow, hand], ash, 5)
        for n in (-4, 0, 4):
            p.line([hand, (hand[0] + n, hand[1] - 9)], PALE, 1)
    p.polygon([(16, 28), (18, 10), (32, 0), (46, 10), (48, 28), (32, 33)], INK)
    p.polygon([(18, 26), (20, 11), (32, 2), (44, 11), (46, 26), (32, 30)], ash)
    oval(p, 32, 17, 9, 11, (16, 14, 24))
    for x in (28, 36):
        p.rect(x - 2, 15, x + 1, 17, (190, 120, 255))
        p.put(x - 1, 16, (240, 220, 255))
    return p


def horned(role):
    """Horned brutes from far below. role: "horned brute" or "horned lord"."""
    p = dyed(creatures.tusk("tusk warlord" if role == "horned lord" else "tusk club"), lambda r, g, b: (r * .95 + 22, g * .62, b * .62))
    for side, x in ((-1, 30), (1, 54)):
        curve = [(x, 12), (x + side * 12, 8), (x + side * 16, 0)]
        p.line(curve, INK, 7)
        p.line(curve, (214, 200, 168), 4)
    return p


def deep_person(role):
    """Grey-skinned people who went down long ago, and liked it."""
    if role == "deep warlock":
        p = beasts.person((58, 40, 84), (200, 120, 255), hood=(42, 30, 62), skin=PALE, beard=False, robe=True, weapon="staff")
    elif role == "deep archer":
        p = beasts.person((70, 66, 92), (150, 150, 170), hood=(50, 46, 70), skin=PALE, beard=False, weapon="bow")
    else:
        p = beasts.person(VIOLET, (170, 170, 190), helmet=True, skin=PALE, hair=(226, 226, 232))
    for x in (26, 34):
        p.rect(x - 2, 17, x + 2, 20, INK)
        p.rect(x - 1, 18, x + 1, 19, (200, 120, 255))
    return p


def hollow_king():
    """A crown, a shroud, and an old grudge."""
    p = beasts.person((86, 30, 44), creatures.GOLD, skin=(196, 190, 166), hair=(150, 146, 138), beard=False, robe=True, weapon="sword")
    p.polygon([(13, 33), (47, 33), (44, 40), (16, 40)], INK)
    p.polygon([(15, 34), (45, 34), (42, 38), (18, 38)], (210, 206, 196))
    for x in (26, 34):
        oval(p, x, 18, 3, 3, INK)
        p.rect(x - 1, 17, x, 18, (255, 90, 60))
    p.rect(25, 25, 35, 29, INK)
    for x in range(26, 35, 3):
        p.rect(x, 25, x + 1, 28, TOOTH)
    p.polygon([(17, 13), (17, 0), (24, 7), (30, 0), (36, 7), (43, 0), (43, 13)], INK)
    p.polygon([(19, 11), (19, 4), (24, 9), (30, 3), (36, 9), (41, 4), (41, 11)], creatures.GOLD)
    p.rect(29, 8, 31, 10, (220, 50, 60))
    return p


def cinder_wyrm():
    """Not a worm: this one has legs, and a fire inside."""
    p = Picture(110, 96, None)
    skin, dark, belly = (112, 40, 36), (70, 26, 30), (226, 150, 84)
    for side in (-1, 1):                                                         # wings
        wing = [(55 + side * 12, 44), (55 + side * 34, 8), (55 + side * 54, 22), (55 + side * 46, 34), (55 + side * 50, 50),
                (55 + side * 36, 50), (55 + side * 30, 62)]
        p.polygon(wing, INK)
        p.polygon([(x - side * 2, y + 2) for x, y in wing], dark)
        for end in wing[1:5:2]:
            p.line([wing[0], end], INK, 2)
    oval(p, 55, 70, 30, 24, INK)
    oval(p, 55, 70, 28, 22, skin)
    oval(p, 55, 76, 16, 17, belly)
    for y in (66, 73, 80, 87):
        p.line([(42, y), (68, y)], (176, 96, 60), 1)
    for side in (-1, 1):
        oval(p, 55 + side * 26, 86, 11, 9, INK)
        oval(p, 55 + side * 26, 86, 9, 7, dark)
        for n in (-6, 0, 6):
            p.polygon([(52 + side * 26 + n, 89), (58 + side * 26 + n, 89), (55 + side * 26 + n, 95)], TOOTH)
    p.line([(55, 60), (55, 36)], INK, 22)
    p.line([(55, 60), (55, 36)], skin, 18)
    p.line([(55, 62), (55, 36)], belly, 7)
    for side in (-1, 1):
        curve = [(55 + side * 9, 16), (55 + side * 18, 8), (55 + side * 17, 0)]
        p.line(curve, INK, 6)
        p.line(curve, (226, 206, 160), 3)
    oval(p, 55, 24, 18, 15, INK)
    oval(p, 55, 24, 16, 13, skin)
    p.polygon([(38, 28), (72, 28), (64, 44), (46, 44)], INK)
    p.polygon([(41, 29), (69, 29), (62, 42), (48, 42)], EMBER)
    p.polygon([(47, 32), (63, 32), (59, 41), (51, 41)], HOT)
    for x in range(41, 68, 5):
        p.polygon([(x, 28), (x + 4, 28), (x + 2, 34)], TOOTH)
    for side in (-1, 1):
        oval(p, 55 + side * 8, 20, 4, 3, INK)
        p.rect(54 + side * 8, 19, 56 + side * 8, 21, HOT)
        p.line([(55 + side * 13, 14), (55 + side * 4, 18)], INK, 2)
        p.put(55 + side * 3, 25, INK)
    return p


NAMES = ("ember hound", "glass spider", "stone-back", "ash-wraith", "horned brute", "horned lord", "deep marauder", "deep archer",
         "deep warlock", "hollow king", "cinder-wyrm")
PAINT = {"ember hound": ember_hound, "glass spider": glass_spider, "stone-back": stone_back, "ash-wraith": wraith, "hollow king": hollow_king,
         "cinder-wyrm": cinder_wyrm, **{role: (lambda role=role: horned(role)) for role in ("horned brute", "horned lord")},
         **{role: (lambda role=role: deep_person(role)) for role in ("deep marauder", "deep archer", "deep warlock")}}
HEAD = {"ember hound": (0, 0, 44, 40), "glass spider": (8, 8, 60, 56), "stone-back": (18, 0, 66, 38), "ash-wraith": (8, 0, 56, 40),
        "horned brute": (12, 0, 72, 54), "horned lord": (12, 0, 72, 54), "cinder-wyrm": (27, 0, 83, 48)}
SIZES = {"ember hound": .8, "glass spider": .8, "stone-back": 1.35, "ash-wraith": 1.1, "horned brute": 1.35, "horned lord": 1.55,
         "deep marauder": 1.0, "deep archer": .98, "deep warlock": 1.05, "hollow king": 1.2, "cinder-wyrm": 1.6}
