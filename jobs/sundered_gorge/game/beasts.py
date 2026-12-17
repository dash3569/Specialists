"""More figures for creatures.py, painted the same way: the wilds (no tkinter)."""
from creatures import DARK, GOLD, INK, TOOTH, eye, oval
from pixels import Picture

SKIN, SKIN_DARK = (206, 158, 120), (156, 108, 80)


def hound(role):
    """role: "wolf" or "dog", side on."""
    big = role == "wolf"
    coat, dark, pale = ((112, 112, 122), (72, 72, 84), (160, 158, 160)) if big else ((150, 116, 72), (104, 76, 48), (190, 156, 108))
    p = Picture(84, 56, None)
    p.line([(66, 22), (78, 18), (82, 28)], INK, 7)
    p.line([(66, 22), (78, 18), (81, 27)], coat, 5)
    for x in (30, 38, 58, 66):
        p.line([(x, 34), (x - 2, 52)], INK, 7)
        p.line([(x, 34), (x - 2, 51)], dark if x in (38, 66) else coat, 5)
        p.rect(x - 6, 52, x + 1, 54, INK)
    oval(p, 48, 26, 24, 12, INK)
    oval(p, 48, 26, 22, 10, coat)
    oval(p, 48, 31, 16, 5, pale)
    for x in range(30, 66, 5):
        p.polygon([(x - 3, 19), (x + 1, 11 if big else 15), (x + 4, 19)], dark)
    oval(p, 24, 20, 14, 12, INK)
    oval(p, 24, 20, 12, 10, coat)
    for x in (20, 31):
        p.polygon([(x - 5, 13), (x, 0), (x + 5, 13)], INK)
        p.polygon([(x - 3, 12), (x, 4), (x + 3, 12)], dark)
    p.polygon([(16, 17), (0, 23), (2, 30), (18, 32)], INK)
    p.polygon([(16, 19), (2, 24), (3, 27), (17, 28)], pale)
    p.rect(0, 22, 3, 25, INK)
    p.polygon([(4, 29), (16, 29), (14, 33)], (120, 34, 40))
    for x in (5, 9, 13):
        p.polygon([(x - 1, 28), (x + 2, 28), (x, 32)], TOOTH)
    eye(p, 19, 17)
    return p


def spider():
    p = Picture(92, 58, None)
    body, pale = (66, 56, 70), (112, 96, 112)
    for k, (kx, ky, fx) in enumerate(((10, 8, 0), (18, 2, 10), (30, 0, 26), (62, 0, 66), (74, 2, 82), (82, 8, 91))):
        start = (40 + (k - 2.5) * 5, 30)
        p.line([start, (kx, ky), (fx, 55)], INK, 5)
        p.line([start, (kx, ky), (fx, 54)], body, 3)
        p.line([(kx - 2, ky + 2), (kx + 2, ky + 2)], pale, 2)
    oval(p, 56, 26, 20, 17, INK)
    oval(p, 56, 26, 18, 15, body)
    oval(p, 52, 20, 10, 6, pale)
    for x, y in ((58, 18), (62, 26), (56, 32)):
        oval(p, x, y, 3, 3, (150, 52, 60))
    oval(p, 30, 34, 13, 12, INK)
    oval(p, 30, 34, 11, 10, body)
    for x, y in ((24, 29), (31, 27), (37, 31), (27, 34), (34, 35)):
        oval(p, x, y, 2, 2, INK)
        p.rect(x, y, x + 1, y + 1, (255, 90, 60))
    for x in (25, 34):
        p.polygon([(x - 3, 42), (x + 3, 42), (x, 53)], INK)
        p.polygon([(x - 1, 42), (x + 1, 42), (x, 50)], TOOTH)
    return p


def person(cloth, trim, *, hood=None, hair=(86, 56, 36), skin=SKIN, beard=True, helmet=False, robe=False, weapon="sword"):
    """Somebody from the front, 60 x 70."""
    p = Picture(60, 70, None)
    shade = tuple(c * 2 // 3 for c in cloth)
    bright = tuple(min(255, c * 5 // 4) for c in cloth)
    if robe:
        p.polygon([(20, 30), (40, 30), (48, 68), (12, 68)], INK)
        p.polygon([(21, 32), (39, 32), (46, 66), (14, 66)], cloth)
        p.polygon([(22, 34), (28, 34), (24, 66), (16, 66)], bright)
        p.polygon([(34, 34), (38, 34), (45, 66), (38, 66)], shade)
    else:
        for x in (24, 36):
            p.rect(x - 5, 50, x + 4, 68, INK)
            p.rect(x - 4, 50, x + 3, 63, (76, 62, 52))
            p.rect(x - 4, 63, x + 3, 67, (48, 36, 30))
        p.polygon([(16, 31), (44, 31), (42, 55), (18, 55)], INK)
        p.polygon([(18, 32), (42, 32), (40, 54), (20, 54)], cloth)
        p.polygon([(19, 33), (28, 33), (27, 53), (21, 53)], bright)
    p.rect(19, 46, 41, 48, (48, 36, 30))
    p.rect(28, 45, 32, 49, trim)
    for arm in ([(18, 34), (10, 47)], [(42, 34), (50, 47)]):
        p.line(arm, INK, 8)
        p.line(arm, shade if not robe else cloth, 6)
        oval(p, *arm[1], 4, 4, INK)
        oval(p, *arm[1], 3, 3, skin)
    oval(p, 30, 19, 12, 13, INK)
    oval(p, 30, 19, 10, 11, skin)
    if beard:
        p.polygon([(21, 22), (39, 22), (36, 31), (30, 33), (24, 31)], hair)
        p.rect(26, 25, 34, 26, (110, 50, 44))
    else:
        p.rect(26, 27, 33, 27, (120, 64, 56))
    for x in (26, 34):
        p.rect(x - 2, 17, x + 2, 20, (236, 228, 212))
        p.rect(x, 17, x + 1, 20, INK)
        p.line([(x - 3, 15), (x + 3, 15)], INK)
    p.rect(29, 20, 31, 23, tuple(c * 4 // 5 for c in skin))
    if helmet:
        p.polygon([(17, 15), (20, 5), (30, 1), (40, 5), (43, 15)], INK)
        p.polygon([(19, 14), (22, 6), (30, 3), (38, 6), (41, 14)], (148, 152, 162))
        p.polygon([(20, 13), (23, 7), (29, 4), (27, 13)], (198, 202, 212))
        p.rect(29, 10, 31, 20, (120, 124, 134))
    elif hood:
        p.polygon([(15, 30), (16, 10), (30, 1), (44, 10), (45, 30), (40, 16), (30, 9), (20, 16)], INK)
        p.polygon([(17, 27), (18, 11), (30, 3), (42, 11), (43, 27), (39, 14), (30, 7), (21, 14)], hood)
    else:
        p.polygon([(18, 18), (19, 8), (30, 3), (41, 8), (42, 18), (38, 11), (22, 11)], INK)
        p.polygon([(20, 14), (21, 9), (30, 5), (39, 9), (40, 14), (37, 10), (23, 10)], hair)
    if weapon == "sword":
        p.line([(51, 47), (55, 14)], INK, 5)
        p.line([(51, 47), (55, 14)], (206, 212, 222), 3)
        p.line([(46, 43), (56, 44)], trim, 3)
    elif weapon == "bow":
        bend = [(50, 22), (57, 34), (57, 56), (50, 68)]
        p.line(bend, INK, 5)
        p.line(bend, (140, 96, 56), 3)
        p.line([(50, 22), (50, 68)], (220, 214, 200))
    elif weapon == "staff":
        p.line([(51, 68), (51, 8)], INK, 5)
        p.line([(51, 67), (51, 9)], (120, 82, 50), 3)
        oval(p, 51, 7, 5, 5, INK)
        oval(p, 51, 7, 4, 4, trim)
    elif weapon == "mace":
        p.line([(51, 47), (54, 24)], INK, 5)
        p.line([(51, 47), (54, 24)], (120, 82, 50), 3)
        oval(p, 54, 20, 6, 6, INK)
        oval(p, 54, 20, 5, 5, (128, 130, 140))
        p.rect(51, 17, 53, 19, (200, 204, 214))
    return p


def deserter(role):
    if role == "sergeant":
        return person((122, 44, 40), GOLD, helmet=True, hair=(70, 66, 64))
    return person((96, 100, 78), (150, 144, 130), hood=None if role == "deserter sword" else (86, 74, 58), hair=(112, 76, 44),
                  weapon="sword" if role == "deserter sword" else "bow")


def cultist(role):
    """The people of the Drowned Lantern: wet green robes."""
    if role == "shrine warden":
        return person((44, 82, 84), (120, 240, 190), hair=(188, 190, 186), robe=True, weapon="staff")
    if role == "lantern guard":
        return person((58, 92, 86), (120, 240, 190), helmet=True, hair=(60, 50, 44))
    return person((74, 104, 92), (150, 200, 170), hood=(52, 76, 70), beard=False, robe=True, weapon="mace" if role == "acolyte" else "sword")


def barrow(role):
    """The old dead of the crypts, in mail and shrouds. The prior is wet, and swollen, and has a drowned lantern."""
    if role == "drowned prior":
        p = person((52, 78, 86), (96, 220, 190), hood=(38, 56, 64), skin=(146, 170, 160), beard=False, robe=True, weapon="staff")
        for x, y in ((18, 50), (27, 60), (38, 56), (41, 40), (22, 38)):              # weed
            p.line([(x, y), (x + 1, y + 7)], (70, 120, 70), 2)
    elif role == "barrow knight":
        p = person((70, 72, 84), (170, 140, 70), helmet=True, skin=(176, 168, 144), hair=(150, 146, 138))
    else:
        p = person((122, 116, 100), (88, 80, 70), hood=(142, 136, 118), skin=(150, 148, 122), beard=False, robe=True, weapon=None)
        for y in (38, 46, 54):
            p.line([(17, y + 3), (43, y)], (92, 86, 74), 2)
    for x in (26, 34):                                                           # no whites: only a cold light
        p.rect(x - 2, 17, x + 2, 20, INK)
        p.rect(x - 1, 18, x, 19, (110, 240, 216))
    return p


def swimmer():
    """A pale swimmer: somebody who drowned here, and stayed."""
    p = person((168, 184, 180), (120, 140, 140), hair=(54, 74, 70), skin=(196, 212, 204), beard=False, robe=True, weapon=None)
    for x in (19, 22, 38, 41):                                                   # long wet hair
        p.line([(x, 12), (x - (1 if x < 30 else -1), 36)], (54, 74, 70), 2)
    for x in (26, 34):
        p.rect(x - 2, 17, x + 2, 20, INK)
    p.rect(27, 26, 33, 29, (40, 52, 56))
    p.polygon([(8, 69), (14, 62), (46, 62), (52, 69)], (40, 78, 84))
    return p


def worm():
    """The lake-worm: a neck like a tree out of black water."""
    p = Picture(84, 92, None)
    skin, dark, pale = (70, 104, 104), (44, 72, 76), (166, 190, 170)
    neck = [(46, 90), (54, 70), (46, 50), (38, 34), (40, 20)]
    for wide, colour in ((24, INK), (20, skin)):
        p.line(neck, colour, wide)
    p.line([(x - 4, y) for x, y in neck], pale, 6)
    for x, y in ((58, 76), (58, 62), (50, 44), (46, 32)):
        p.polygon([(x, y), (x + 10, y - 6), (x + 3, y + 5)], INK)
        p.polygon([(x, y), (x + 7, y - 4), (x + 2, y + 3)], dark)
    oval(p, 30, 18, 24, 14, INK)
    oval(p, 30, 18, 22, 12, skin)
    p.polygon([(4, 20), (40, 22), (34, 34), (10, 32)], INK)
    p.polygon([(7, 22), (37, 24), (32, 31), (12, 30)], (96, 36, 44))
    for x in range(9, 36, 5):
        p.polygon([(x, 22), (x + 4, 22), (x + 2, 28)], (236, 230, 206))
    for x in (20, 38):
        oval(p, x, 13, 4, 4, INK)
        oval(p, x, 13, 3, 3, (226, 226, 150))
        p.rect(x, 11, x, 15, INK)
    oval(p, 46, 88, 34, 4, (40, 78, 84))
    return p


def keeper():
    """The Lantern-Keeper: white robe, hood, no face to speak of, and the drowned lantern."""
    p = person((196, 204, 190), (120, 240, 190), hood=(160, 172, 160), hair=(220, 224, 214), robe=True, weapon="staff")
    p.polygon([(21, 34), (39, 34), (35, 50), (25, 50)], (44, 92, 88))
    p.rect(28, 37, 32, 44, (120, 240, 190))
    p.rect(44, 1, 58, 19, INK)                                                   # the lantern on the staff
    p.rect(46, 3, 56, 17, (30, 80, 76))
    oval(p, 51, 11, 4, 5, (90, 230, 180))
    oval(p, 51, 12, 2, 3, (226, 255, 236))
    return p


def eater():
    """A grave-eater: thin, bent, long in the arm and the nail."""
    p = Picture(62, 60, None)
    skin, dark = (138, 132, 110), (98, 92, 80)
    for a, b, c in (((24, 40), (14, 48), (18, 58)), ((36, 40), (46, 48), (42, 58))):
        for wide, colour in ((8, INK), (5, dark)):
            p.line([a, b], colour, wide)
            p.line([b, c], colour, wide)
    oval(p, 30, 33, 14, 12, INK)
    oval(p, 30, 33, 12, 10, skin)
    for y in (29, 33, 37):
        p.line([(23, y), (37, y)], dark)
    for side in (-1, 1):
        a, b, c = (30 + side * 11, 28), (30 + side * 24, 38), (30 + side * 20, 52)
        for wide, colour in ((7, INK), (4, skin)):
            p.line([a, b], colour, wide)
            p.line([b, c], colour, wide)
        for n in (-3, 0, 3):
            p.line([c, (c[0] + n, 59)], (222, 216, 190), 1)
    oval(p, 30, 15, 12, 13, INK)
    oval(p, 30, 15, 10, 11, skin)
    for x in (25, 35):
        oval(p, x, 12, 4, 4, INK)
        p.rect(x - 1, 11, x + 1, 13, (230, 214, 90))
    p.rect(23, 20, 37, 25, INK)
    for x in range(24, 37, 3):
        p.rect(x, 20, x + 1, 22, (232, 226, 200))
        p.rect(x, 24, x + 1, 25, (232, 226, 200))
    return p


def risen(role="risen"):
    """Bones in rags, with a cold light in the eyes. role: "risen", or "risen guard" with a helmet and a sword."""
    guard = role == "risen guard"
    p = Picture(60, 70, None)
    bone, shade, rag = (214, 206, 182), (150, 140, 122), (74, 68, 78) if not guard else (84, 60, 56)
    for x in (24, 36):
        p.line([(x, 48), (x - 1, 66)], INK, 6)
        p.line([(x, 48), (x - 1, 66)], bone, 3)
        p.rect(x - 2, 55, x, 58, shade)
        p.rect(x - 6, 65, x + 2, 68, INK)
        p.rect(x - 5, 66, x + 1, 67, bone)
    p.rect(27, 30, 32, 50, INK)
    p.rect(28, 30, 31, 50, shade)
    for y in (33, 37, 41):                                                       # ribs
        p.line([(19, y + 2), (30, y), (41, y + 2)], INK, 5)
        p.line([(20, y + 2), (30, y), (40, y + 2)], bone, 2)
    p.polygon([(17, 44), (43, 44), (46, 60), (40, 56), (36, 62), (30, 56), (24, 63), (20, 56), (14, 60)], INK)
    p.polygon([(19, 45), (41, 45), (43, 57), (39, 54), (35, 60), (30, 54), (24, 60), (20, 54), (17, 57)], rag)
    p.polygon([(15, 30), (28, 30), (22, 44), (17, 42)], rag)
    for arm in ([(17, 32), (11, 42), (6, 36)], [(43, 32), (50, 41), (51, 48)]):
        p.line(arm, INK, 5)
        p.line(arm, bone, 3)
    for dx in (-3, 0, 3):
        p.line([(6, 36), (6 + dx, 30)], bone)
    oval(p, 30, 17, 11, 12, INK)
    oval(p, 30, 17, 9, 10, bone)
    p.rect(24, 26, 36, 31, INK)
    p.rect(25, 26, 35, 30, shade)
    for x in (26, 29, 32, 35):
        p.rect(x, 27, x, 30, INK)
    for x in (26, 34):
        oval(p, x, 17, 3, 3, INK)
        p.rect(x - 1, 16, x, 17, (110, 240, 216))
    p.rect(29, 21, 31, 23, INK)
    if guard:
        p.polygon([(17, 14), (20, 5), (30, 1), (40, 5), (43, 14)], INK)
        p.polygon([(19, 13), (22, 6), (30, 3), (38, 6), (41, 13)], (110, 104, 92))
        p.line([(51, 48), (55, 14)], INK, 5)
        p.line([(51, 48), (55, 14)], (150, 132, 112), 3)
        p.line([(46, 43), (56, 45)], (120, 92, 52), 3)
    return p


def frog(role):
    """The Mire-folk: wide mouths, round eyes, and a spear; the elder has a cloak of feathers and a staff."""
    elder = role == "mire elder"
    p = Picture(64, 62, None)
    skin, dark, pale = ((122, 140, 96), (84, 100, 70), (176, 184, 136)) if elder else ((96, 146, 78), (62, 102, 58), (190, 204, 130))
    if elder:
        p.polygon([(14, 28), (46, 28), (54, 58), (6, 58)], INK)
        p.polygon([(16, 29), (44, 29), (52, 57), (8, 57)], (96, 74, 92))
        for i in range(5):
            for j in range(3):
                x, y = 12 + i * 9 - j % 2 * 4, 36 + j * 8
                p.polygon([(x, y), (x + 6, y), (x + 3, y + 8)], ((176, 156, 120), (128, 92, 84), (206, 196, 170))[(i + j) % 3])
    for side in (-1, 1):                                                         # folded legs and long feet
        x = 30 + side * 14
        oval(p, x, 48, 8, 9, INK)
        oval(p, x, 48, 6, 7, dark)
        p.polygon([(x - side * 4, 55), (x + side * 10, 60), (x - side * 6, 60)], INK)
        p.polygon([(x - side * 3, 56), (x + side * 7, 59), (x - side * 5, 59)], skin)
    if not elder:
        oval(p, 30, 42, 14, 14, INK)
        oval(p, 30, 42, 12, 12, skin)
        oval(p, 30, 45, 8, 9, pale)
        p.polygon([(20, 49), (40, 49), (37, 58), (23, 58)], (122, 98, 60))
    oval(p, 30, 22, 20, 12, INK)                                                 # the head
    oval(p, 30, 22, 18, 10, skin)
    oval(p, 30, 27, 14, 5, pale)
    p.line([(13, 25), (20, 29), (40, 29), (47, 25)], INK, 2)
    for x in (18, 42):
        oval(p, x, 11, 7, 7, INK)
        oval(p, x, 11, 5, 5, (232, 206, 96))
        p.rect(x - 3, 10, x + 3, 12, INK)
        if elder:
            p.rect(x - 5, 6, x + 5, 8, dark)
    for x in (27, 33):
        p.put(x, 20, INK)
    for x, y in ((14, 20), (24, 14), (38, 16), (46, 21)):
        p.rect(x, y, x + 1, y + 1, dark)
    p.line([(44, 38), (53, 40)], INK, 6)
    p.line([(44, 38), (53, 40)], skin, 4)
    p.line([(54, 60), (54, 6)], INK, 5)
    p.line([(54, 59), (54, 7)], (138, 102, 60), 3)
    if elder:
        oval(p, 54, 6, 6, 6, INK)
        oval(p, 54, 6, 4, 4, (150, 240, 170))
    else:
        p.polygon([(50, 9), (54, 0), (58, 9)], INK)
        p.polygon([(52, 8), (54, 2), (56, 8)], (222, 214, 190))
    return p


# looks that always belong to one kind of monster, see creatures.residents()
KINDS = {"pale swimmer": "pale swimmer", "lake-worm": "lake-worm", "lantern keeper": "Lantern-Keeper", **{one: one for one in ("barrow dead", "barrow knight", "drowned prior", "grave-eater")}, "risen": "risen", "risen guard": "risen guard", "acolyte": "acolyte", "acolyte hook": "acolyte", "lantern guard": "lantern guard",
         "shrine warden": "shrine warden", "mire elder": "mire-folk elder"}
PAINT = {"mire spear": lambda: frog("mire spear"), "mire elder": lambda: frog("mire elder"), "risen": risen, "risen guard": lambda: risen("risen guard"),"wolf": lambda: hound("wolf"), "dog": lambda: hound("dog"), "spider": spider,
         "pale swimmer": swimmer, "lake-worm": worm, "lantern keeper": keeper, "grave-eater": eater, **{role: (lambda role=role: barrow(role)) for role in ("barrow dead", "barrow knight", "drowned prior")},
         **{role: (lambda role=role: cultist(role)) for role in ("acolyte", "acolyte hook", "lantern guard", "shrine warden")},
         **{role: (lambda role=role: deserter(role)) for role in ("deserter sword", "deserter bow", "sergeant")}}
# the part of the picture that is the head, for the fight grid
HEAD = {"lake-worm": (0, 0, 60, 46), "grave-eater": (8, 0, 54, 36), "mire spear": (4, 0, 60, 48), "mire elder": (4, 0, 60, 48), "wolf": (0, 0, 44, 40), "dog": (0, 0, 44, 40), "spider": (8, 8, 60, 56)}
SIZES = {"mire spear": .74, "mire elder": .82, "risen": .95, "risen guard": 1.0, "wolf": .72, "dog": .58, "spider": .62, "deserter sword": .98, "deserter bow": .98, "sergeant": 1.04,
         "pale swimmer": .98, "lake-worm": 1.35, "lantern keeper": 1.15, "grave-eater": .8, "barrow dead": .98, "barrow knight": 1.12, "drowned prior": 1.2, "acolyte": .96, "acolyte hook": .96, "lantern guard": 1.02, "shrine warden": 1.15}
PERSON = (6, 0, 54, 42)
BEASTS = ("wolf", "dog", "spider")

import deep_folk  # noqa: E402  (it needs the painters above)

KINDS.update({name: name for name in deep_folk.NAMES})
PAINT.update(deep_folk.PAINT)
HEAD.update(deep_folk.HEAD)
SIZES.update(deep_folk.SIZES)
