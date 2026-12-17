"""Warrens figures painted once on transparent pixel pictures. Positions are in cave squares."""
from pixels import Picture

INK, FUR, DARK, LIGHT = (28, 20, 20), (128, 98, 74), (88, 64, 50), (164, 130, 98)
PINK, GOLD, TOOTH = (206, 140, 128), (200, 170, 80), (245, 240, 215)
PLATE = (58, 34, 32)             # behind a portrait
WHISKER, RED = (200, 190, 170), (255, 70, 40)


def oval(p, x, y, w, h, colour):
    for dy in range(-h, h + 1):
        reach = round(w * (1 - (dy / (h + .5)) ** 2) ** .5)
        p.rect(x - reach, y + dy, x + reach, y + dy, colour)


def ear(p, x, y):
    oval(p, x, y, 6, 7, INK)
    oval(p, x, y, 5, 6, FUR)
    oval(p, x, y, 3, 4, PINK)


def eye(p, x, y):
    oval(p, x, y, 3, 3, INK)
    p.rect(x - 1, y - 1, x + 1, y + 1, RED)
    p.put(x - 1, y - 1, (255, 220, 160))


def gnawer(role):
    """The two poses from mockup/draw_mockup.py, plus the chief and the nest."""
    p = Picture(60, 66, None)
    p.line([(38, 63), (50, 64), (57, 58), (57, 49), (51, 42), (44, 41)], PINK, 2)
    for x in (22, 38):
        oval(p, x, 59, 6, 5, INK)
        oval(p, x, 58, 5, 4, DARK)
    belly = 21 if role == "chief" else 17
    oval(p, 30, 44, belly, 16, INK)
    oval(p, 30, 44, belly - 2, 14, FUR)
    p.polygon([(16, 36), (44, 36), (42, 54), (18, 54)], (98, 74, 44))
    p.polygon([(18, 37), (30, 37), (28, 53), (20, 53)], (124, 94, 56))
    p.rect(16, 49, 44, 51, (52, 38, 28))
    p.rect(28, 48, 32, 52, GOLD)
    for x in (16, 44):
        ear(p, x, 11)
        arm = [(x, 38), (9 if x == 16 else 51, 45)]
        p.line(arm, INK, 6)
        p.line(arm, FUR, 4)
    oval(p, 30, 23, 16, 13, INK)
    oval(p, 30, 23, 14, 11, FUR)
    oval(p, 27, 18, 8, 5, LIGHT)
    oval(p, 30, 30, 7, 8, INK)
    oval(p, 30, 29, 6, 7, LIGHT)
    oval(p, 30, 27, 2, 2, (50, 26, 30))
    for x in (28, 31):
        p.rect(x, 33, x + 1, 37, TOOTH)
    for x in (22, 38):
        eye(p, x, 20)
    for y in (28, 31):
        p.line([(24, y), (14, y - 3)], WHISKER)
        p.line([(36, y), (46, y - 3)], WHISKER)
    if role == "spear":
        p.rect(7, 14, 8, 62, (110, 76, 44))
        p.polygon([(5, 15), (8, 4), (12, 15)], (190, 196, 206))
    elif role == "knife":
        p.polygon([(50, 44), (53, 43), (57, 26), (53, 28)], (196, 202, 212))
        p.rect(48, 44, 55, 45, (160, 120, 60))
    elif role == "chief":
        oval(p, 30, 9, 13, 8, (113, 34, 68))
        p.rect(17, 7, 43, 10, GOLD)
        oval(p, 30, 12, 23, 3, (151, 48, 80))
        for x, y in ((39, 4), (43, 6), (39, 9), (35, 6)):
            oval(p, x, y, 3, 2, TOOTH)
        oval(p, 39, 6, 2, 2, GOLD)
    return p


GREY, GREY_DARK, GREY_LIGHT = (134, 142, 146), (92, 98, 106), (172, 180, 182)


def grenn(role):
    """Lean grey raiders. role: "grenn bow", "grenn blade", "grenn scout" or "grenn captain"."""
    p, captain, scout = Picture(60, 66, None), role == "grenn captain", role == "grenn scout"
    cloth, trim = ((96, 36, 40), GOLD) if captain else ((70, 84, 62), (122, 104, 66)) if scout else ((74, 62, 54), (120, 98, 70))
    if captain or scout:                                     # a cloak behind
        p.polygon([(18, 28), (42, 28), (50, 62), (10, 62)], INK)
        p.polygon([(19, 29), (41, 29), (48, 61), (12, 61)], tuple(c // 2 for c in cloth))
    for x in (23, 36):                                       # legs and boots
        p.rect(x - 4, 48, x + 4, 64, INK)
        p.rect(x - 3, 48, x + 3, 60, GREY_DARK)
        p.rect(x - 3, 59, x + 3, 63, (60, 44, 34))
    p.polygon([(16, 30), (44, 30), (42, 54), (18, 54)], INK)
    p.polygon([(18, 31), (42, 31), (40, 53), (20, 53)], cloth)
    p.polygon([(19, 32), (29, 32), (28, 52), (21, 52)], tuple(min(255, c * 5 // 4) for c in cloth))
    p.rect(18, 45, 42, 47, (46, 34, 28))
    p.rect(28, 44, 32, 48, trim)
    for arm in ([(17, 33), (9, 45)], [(43, 33), (51, 45)]):
        p.line(arm, INK, 7)
        p.line(arm, GREY, 5)
        oval(p, *arm[1], 3, 3, GREY_LIGHT)
    for side in (-1, 1):                                     # long ears
        p.polygon([(30 + side * 10, 17), (30 + side * 23, 9), (30 + side * 11, 23)], INK)
        p.polygon([(30 + side * 10, 18), (30 + side * 20, 11), (30 + side * 11, 22)], GREY)
    oval(p, 30, 18, 12, 13, INK)
    oval(p, 30, 18, 11, 12, GREY)
    oval(p, 27, 14, 6, 5, GREY_LIGHT)
    for x in (25, 35):
        p.rect(x - 3, 16, x + 3, 19, INK)
        p.rect(x - 2, 17, x + 2, 18, (250, 214, 96))
        p.rect(x, 17, x, 18, INK)
    p.line([(21, 13), (28, 15)], INK, 2)
    p.line([(39, 13), (32, 15)], INK, 2)
    p.rect(29, 19, 31, 22, GREY_DARK)
    p.rect(25, 25, 35, 26, INK)
    for x in (26, 34):
        p.rect(x, 22, x, 25, TOOTH)
    if captain:                                              # a helmet with a crest, and a long sword
        p.polygon([(17, 13), (20, 4), (30, 1), (40, 4), (43, 13)], INK)
        p.polygon([(19, 12), (22, 5), (30, 3), (38, 5), (41, 12)], (150, 156, 166))
        p.rect(18, 11, 42, 12, GOLD)
        p.polygon([(28, 4), (30, 0), (33, 0), (32, 11), (28, 11)], (178, 44, 44))
        p.line([(52, 46), (56, 14)], INK, 5)
        p.line([(52, 46), (56, 14)], (206, 212, 222), 3)
        p.line([(47, 42), (57, 44)], GOLD, 3)
    elif scout:                                              # a hood
        p.polygon([(16, 22), (18, 6), (30, 0), (42, 6), (44, 22), (40, 12), (30, 6), (20, 12)], INK)
        p.polygon([(18, 18), (20, 7), (30, 2), (40, 7), (42, 18), (39, 10), (30, 5), (21, 10)], cloth)
        p.polygon([(50, 46), (53, 45), (56, 31), (53, 32)], (196, 202, 212))
    else:
        p.rect(19, 8, 41, 10, (120, 44, 40))                 # a headband
        p.line([(41, 9), (48, 14)], (120, 44, 40), 2)
        if role == "grenn bow":
            bow = [(10, 18), (4, 28), (3, 42), (4, 54), (10, 62)]
            p.line(bow, INK, 4)
            p.line(bow, (150, 104, 58), 2)
            p.line([(10, 18), (10, 62)], WHISKER)
            p.line([(44, 24), (50, 34)], (110, 76, 44), 5)   # a quiver
            for x in (43, 46, 49):
                p.line([(x, 24), (x + 1, 18)], TOOTH)
        else:
            p.polygon([(50, 46), (54, 44), (57, 22), (52, 24)], INK)
            p.polygon([(51, 45), (53, 44), (56, 24), (53, 26)], (196, 202, 212))
    return p


HIDE, HIDE_DARK, HIDE_LIGHT = (150, 116, 84), (104, 78, 60), (188, 152, 112)


def tusk(role):
    """Big, slow brutes with a lower jaw like a boar's. role: "tusk club", "tusk bone" or "tusk warlord"."""
    p, lord = Picture(84, 84, None), role == "tusk warlord"
    for x in (30, 54):                                       # short thick legs
        p.rect(x - 9, 58, x + 9, 82, INK)
        p.rect(x - 8, 58, x + 8, 79, HIDE_DARK)
        p.rect(x - 8, 76, x + 8, 81, (70, 54, 44))
        for toe in (-5, 0, 5):
            p.rect(x + toe - 1, 79, x + toe + 1, 81, TOOTH)
    if lord:                                                 # a bear's skin behind the shoulders
        p.polygon([(10, 24), (74, 24), (80, 74), (4, 74)], INK)
        p.polygon([(12, 26), (72, 26), (77, 72), (7, 72)], (72, 50, 40))
    for side in (-1, 1):                                     # arms down to the knees
        arm = [(42 + side * 24, 32), (42 + side * 33, 46), (42 + side * 32, 58)]
        p.line(arm, INK, 14)
        p.line(arm, HIDE, 11)
        oval(p, *arm[2], 7, 6, INK)
        oval(p, *arm[2], 6, 5, HIDE_LIGHT)
    oval(p, 42, 30, 27, 13, INK)
    oval(p, 42, 30, 25, 11, HIDE)
    oval(p, 42, 47, 25, 20, INK)
    oval(p, 42, 47, 23, 18, HIDE)
    oval(p, 39, 45, 16, 13, HIDE_LIGHT)
    p.rect(42, 50, 43, 52, HIDE_DARK)
    p.polygon([(19, 56), (65, 56), (60, 72), (50, 67), (42, 74), (33, 67), (24, 72)], INK)
    p.polygon([(21, 57), (63, 57), (59, 70), (50, 65), (42, 72), (33, 65), (25, 70)], (96, 72, 46))
    p.rect(18, 55, 66, 58, (52, 38, 28))
    p.line([(18, 28), (62, 57)], (52, 38, 28), 4)            # a strap
    for side in (-1, 1):                                     # small round ears
        oval(p, 42 + side * 17, 13, 4, 4, INK)
        oval(p, 42 + side * 17, 13, 3, 3, HIDE_DARK)
    oval(p, 42, 18, 16, 15, INK)
    oval(p, 42, 18, 14, 13, HIDE)
    oval(p, 38, 11, 8, 5, HIDE_LIGHT)
    p.rect(30, 13, 54, 15, INK)                              # one heavy brow
    for x in (35, 49):
        p.rect(x - 2, 16, x + 2, 18, INK)
        p.rect(x - 1, 16, x + 1, 17, (255, 176, 60))
    oval(p, 42, 20, 5, 3, HIDE_DARK)
    for x in (40, 44):
        p.rect(x, 20, x, 21, INK)
    oval(p, 42, 28, 14, 6, INK)
    oval(p, 42, 28, 12, 5, HIDE_LIGHT)
    p.rect(32, 25, 52, 26, INK)
    for side in (-1, 1):                                     # the tusks
        p.polygon([(42 + side * 7, 29), (42 + side * 12, 29), (42 + side * 15, 15), (42 + side * 11, 22)], INK)
        p.polygon([(42 + side * 8, 28), (42 + side * 11, 28), (42 + side * 14, 17), (42 + side * 11, 22)], TOOTH)
    if lord:                                                 # a crown of knives, and an axe
        p.rect(28, 5, 56, 9, INK)
        p.rect(29, 6, 55, 8, GOLD)
        for x in (30, 36, 42, 48, 54):
            p.polygon([(x - 2, 6), (x, 0), (x + 2, 6)], (206, 212, 222))
        p.line([(73, 70), (76, 14)], INK, 6)
        p.line([(73, 70), (76, 14)], (110, 76, 44), 4)
        p.polygon([(75, 10), (62, 6), (58, 18), (62, 32), (75, 26)], INK)
        p.polygon([(74, 12), (63, 9), (60, 18), (63, 29), (74, 24)], (170, 176, 188))
        p.polygon([(63, 9), (60, 18), (63, 29), (62, 18)], (230, 234, 240))
    elif role == "tusk bone":                                # somebody's very large thigh bone
        p.line([(74, 60), (77, 20)], INK, 8)
        p.line([(74, 60), (77, 20)], (214, 204, 176), 5)
        for x in (74, 80):
            oval(p, x, 16, 4, 4, INK)
            oval(p, x, 16, 3, 3, (214, 204, 176))
    else:                                                    # a club with nails in it
        p.polygon([(71, 62), (77, 62), (83, 16), (76, 8), (67, 14)], INK)
        p.polygon([(72, 60), (76, 60), (81, 17), (76, 10), (69, 15)], (110, 76, 44))
        p.polygon([(72, 58), (74, 58), (74, 12), (70, 16)], (142, 100, 60))
        for x, y in ((72, 18), (78, 22), (73, 30), (77, 36)):
            p.rect(x - 1, y - 1, x + 1, y + 1, (190, 196, 206))
    return p


def boar():
    """The Tusks' cave-boar, side on with its head low."""
    p = Picture(96, 62, None)
    dark, coat, pale = (58, 48, 50), (92, 78, 76), (126, 110, 104)
    for x in (34, 46, 72, 84):
        p.rect(x - 4, 42, x + 4, 60, INK)
        p.rect(x - 3, 42, x + 3, 56, dark)
        p.rect(x - 3, 57, x + 3, 59, (200, 190, 170))
    p.line([(88, 26), (94, 22), (92, 16)], INK, 3)
    oval(p, 62, 30, 30, 19, INK)
    oval(p, 62, 30, 28, 17, coat)
    oval(p, 66, 36, 22, 9, dark)
    for x in range(24, 88, 4):                               # bristles along the back
        y = 12 + abs(x - 52) // 6
        p.polygon([(x - 3, y + 6), (x + 1, y - 7), (x + 4, y + 6)], INK)
    oval(p, 30, 32, 19, 17, INK)
    oval(p, 30, 32, 17, 15, coat)
    oval(p, 28, 26, 10, 6, pale)
    oval(p, 13, 41, 12, 9, INK)
    oval(p, 13, 41, 10, 7, pale)
    oval(p, 5, 41, 4, 6, INK)
    oval(p, 5, 41, 3, 5, PINK)
    for y in (39, 43):
        p.rect(4, y, 5, y, INK)
    for x in (30, 42):
        p.polygon([(x - 5, 20), (x + 1, 6), (x + 6, 20)], INK)
        p.polygon([(x - 3, 19), (x + 1, 9), (x + 4, 19)], PINK)
    eye(p, 23, 29)
    p.line([(8, 48), (24, 49)], INK, 2)
    for a, b in (((14, 49), (10, 32)), ((23, 49), (21, 34))):
        p.line([a, (a[0] - 5, a[1] - 7), b], INK, 5)
        p.line([a, (a[0] - 5, a[1] - 7), b], TOOTH, 3)
    p.line([(48, 18), (56, 30)], (160, 96, 88), 2)           # an old scar
    return p


def wyrm():
    """The blind wyrm of the Coiled Dark: white coils, and a head that is mostly mouth."""
    p = Picture(104, 84, None)
    pale, shade, deep, belly = (206, 204, 196), (160, 158, 160), (104, 100, 112), (232, 222, 208)
    for x, y, w, h in ((62, 68, 40, 14), (66, 54, 34, 13), (58, 42, 26, 12)):      # the coils, lowest first
        oval(p, x, y, w, h, INK)
        oval(p, x, y, w - 2, h - 2, shade)
        oval(p, x - 2, y - 3, w - 6, h - 6, pale)
        for i in range(-w + 8, w - 6, 8):                                         # rings round the body
            p.line([(x + i, y - h + 5), (x + i + 3, y + h - 4)], deep, 1)
    p.line([(50, 46), (34, 40), (26, 24)], INK, 23)                                # the neck
    p.line([(50, 46), (34, 40), (26, 24)], shade, 19)
    p.line([(48, 43), (33, 37), (24, 24)], pale, 11)
    for x, y in ((46, 46), (39, 43), (33, 38), (29, 31)):
        p.line([(x - 3, y + 6), (x + 3, y - 7)], deep, 1)
    oval(p, 24, 19, 20, 17, INK)
    oval(p, 24, 19, 18, 15, pale)
    oval(p, 27, 10, 11, 4, belly)
    for x in (16, 33):                                                           # skin where eyes should be
        oval(p, x, 11, 3, 2, shade)
        p.line([(x - 3, 11), (x + 3, 11)], deep, 1)
    oval(p, 21, 24, 14, 10, INK)
    oval(p, 21, 24, 12, 8, (120, 34, 48))
    oval(p, 21, 25, 7, 5, (60, 14, 28))
    for i, x in enumerate(range(10, 34, 4)):
        p.polygon([(x - 2, 17 + abs(x - 21) // 4), (x + 2, 17 + abs(x - 21) // 4), (x, 23)], TOOTH)
        p.polygon([(x - 2, 32 - abs(x - 21) // 4), (x + 2, 32 - abs(x - 21) // 4), (x, 27)], TOOTH)
    for a, b in (((8, 26), (0, 34)), ((34, 26), (42, 33))):                        # feelers, always moving
        p.line([a, b], INK, 3)
        p.line([a, b], belly, 1)
    return p


def cricket():
    """A cave cricket as big as a dog: pale, with no eyes."""
    p = Picture(78, 48, None)
    shell, dark, pale = (186, 168, 140), (126, 106, 88), (222, 208, 180)
    for a, b, c in (((46, 26), (62, 4), (72, 44)), ((42, 28), (54, 8), (60, 45))):  # the jumping legs
        p.line([a, b, c], INK, 6)
        p.line([a, b, c], dark, 3)
    for x in (22, 30, 38):
        p.line([(x, 30), (x - 8, 44)], INK, 4)
        p.line([(x, 30), (x - 8, 44)], shell, 2)
    oval(p, 40, 25, 19, 10, INK)
    oval(p, 40, 25, 17, 8, shell)
    oval(p, 38, 22, 13, 4, pale)
    for x in range(28, 56, 6):
        p.line([(x, 18), (x + 3, 32)], dark, 1)
    oval(p, 18, 24, 10, 10, INK)
    oval(p, 18, 24, 8, 8, shell)
    oval(p, 16, 21, 5, 3, pale)
    p.polygon([(10, 28), (15, 31), (9, 36)], INK)
    p.polygon([(17, 31), (22, 30), (17, 37)], INK)
    for path in (((15, 16), (8, 4), (0, 2)), ((20, 15), (22, 4), (34, 0))):        # long feelers
        p.line(path, INK, 2)
    return p


def paint(role):
    import beasts
    if role in beasts.PAINT:
        return beasts.PAINT[role]()
    if role in ("wyrm", "cricket"):
        return wyrm() if role == "wyrm" else cricket()
    for start, painter in (("grenn", grenn), ("tusk", tusk)):
        if role.startswith(start):
            return painter(role)
    return rat() if role == "rat" else boar() if role == "boar" else gnawer(role)


def rat():
    p = Picture(76, 38, None)
    tail = [(47, 24), (58, 30), (69, 28), (74, 20), (72, 14), (67, 12)]
    p.line(tail, INK, 4)
    p.line(tail, PINK, 2)
    for x in (17, 29, 42, 52):
        oval(p, x, 33, 5, 3, INK)
        p.rect(x - 4, 33, x + 2, 35, PINK)
        p.put(x - 2, 35, DARK)
    oval(p, 39, 18, 21, 15, INK)
    oval(p, 39, 18, 19, 13, (78, 67, 66))
    oval(p, 39, 13, 16, 8, (115, 105, 97))
    oval(p, 46, 23, 9, 8, (95, 82, 78))
    for x in (13, 30):
        ear(p, x, 10)
    oval(p, 21, 20, 15, 12, INK)
    oval(p, 21, 19, 13, 10, (112, 96, 88))
    oval(p, 17, 25, 9, 6, LIGHT)
    for x in (12, 24):
        eye(p, x, 19)
    for y in (25, 28):
        p.line([(11, y), (0, y - 2)], WHISKER)
        p.line([(22, y), (36, y - 2)], WHISKER)
    p.rect(13, 29, 18, 33, INK)
    for x in (14, 17):
        p.rect(x, 29, x, 32, TOOTH)
    oval(p, 16, 25, 3, 2, INK)
    p.rect(15, 24, 17, 25, PINK)
    return p


# How everybody stands until the party comes in. battle.py starts a fight from the same places.
POSES = {
    "the lookout": ("knife", "spear", "knife"),
    "the big den": ("spear", "knife") * 4,
    "the chief's den": ("spear", "chief", "spear"),
    "the nest": ("young", "old") * 3,
    "the larder": ("rat", "rat", "rat"),
    "the bone hall": ("rat", "rat"),
    "the ledge": ("grenn bow", "grenn bow", "grenn scout"),
    "the bow-maker's cave": ("grenn bow", "grenn blade"),
    "the sleeping cave": ("grenn bow", "grenn blade", "grenn bow", "grenn blade"),
    "the captain's hall": ("grenn bow", "grenn captain", "grenn bow", "grenn blade", "grenn bow"),       # the last two: alarm
    "the feasting hall": ("tusk club", "tusk bone", "tusk club"),
    "the boar's pen": ("boar",),
    "the sleeping pit": ("tusk club", "tusk bone"),
    "the warlord's seat": ("tusk club", "tusk warlord", "tusk bone", "tusk club"),       # the last one: alarm
    "the cricket cave": ("cricket",) * 4,
    "the wyrm's coils": ("wyrm",),
}
SPOTS = {
    "the lookout": ((12.2, 14.8), (12.8, 14.3), (11.6, 14.4)),
    "the big den": ((12.2, 9.1), (12.9, 9.4), (10, 8), (11, 8.5), (14, 8), (15, 9), (9, 9), (13.5, 7.6)),
    "the chief's den": ((11.8, 2.4), (12.5, 2.7), (13.2, 2.4)),
    "the nest": ((4, 8), (4.7, 8.3), (5, 9), (5.7, 9.3), (5.8, 8.1), (4, 10)),
    "the larder": ((21.2, 8.2), (21.9, 7.7), (20.5, 7.8)),
    "the bone hall": ((20.2, 3.3), (20.9, 2.8)),
    "the ledge": ((13.5, 13.4), (15.1, 13.3), (14.5, 13.1)),
    "the bow-maker's cave": ((4.4, 15.6), (6.5, 15.4)),
    "the sleeping cave": ((22.5, 2.5), (24.3, 3.3), (25.3, 2.6), (21.3, 3.4)),
    "the captain's hall": ((4.5, 1.6), (6.6, 2.4), (8.7, 1.6), (5.3, 2.8), (9.6, 2.6)),
    "the feasting hall": ((5.4, 10.3), (3.4, 11.6), (4.4, 9.2)),
    "the boar's pen": ((20.9, 12.6),),
    "the sleeping pit": ((23.5, 3.6), (24.6, 5.4)),
    "the warlord's seat": ((11.3, 2.5), (13.5, 1.8), (15.7, 2.5), (13.4, 3.6)),
    "the cricket cave": ((6.5, 4.4), (5.4, 6.4), (4.4, 4.6), (7.4, 6.6)),
    "the wyrm's coils": ((18.4, 7.6),),
}


def people(level, room):
    """[(look, x, y)] of everybody who lives in a room."""
    return level.people.get(room) or [(role, x, y) for role, (x, y) in zip(POSES.get(room, ()), SPOTS.get(room, ()))]


def residents(level, room):
    """Those who fight in a room: [(kind, role, x, y)]. kind is a name in fight.MONSTERS, role is how it looks."""
    kinds = [group.kind for group in level.groups if group.room == room and group.fights]
    named = {"chief": "gnawer chief", "rat": "giant rat", "grenn scout": "grenn scout", "grenn captain": "grenn captain",
             "boar": "cave-boar", "wyrm": "cave-wyrm", "cricket": "cave cricket", "tusk warlord": "tusk warlord"}
    import beasts
    named.update(beasts.KINDS)
    others = [kind for kind in kinds if kind not in named.values()]
    return [(named.get(role) or others[0], role, x, y) for role, x, y in people(level, room)] if kinds else []


def portrait(role):
    """Just the head, for the fight grid."""
    import beasts
    whole = paint(role)
    left, top, right, bottom = beasts.HEAD.get(role, beasts.PERSON) if role in beasts.PAINT else (0, 0, 38, 36) if role == "rat" else (0, 4, 54, 58) if role == "boar" else (0, 0, 50, 44) if role == "wyrm" else \
        (0, 0, 48, 42) if role == "cricket" else \
        (12, 0, 72, 54) if role.startswith("tusk") else (7, 0, 54, 42)
    p = Picture(right - left, bottom - top)
    p.rows = [[colour or PLATE for colour in row[left:right]] for row in whole.rows[top:bottom]]
    return p


# how tall each looks in the first-person view; the others .60
SIZES = {"young": .42, "chief": .73, "rat": .31, "grenn captain": .92, "grenn bow": .82, "grenn blade": .82, "grenn scout": .76,
         "boar": .72, "wyrm": 1.1, "cricket": .5, "tusk club": 1.3, "tusk bone": 1.3, "tusk warlord": 1.5}


def size_of(role):
    import beasts
    return SIZES.get(role) or beasts.SIZES.get(role, .60)


def standing_figure(role, x, y, mirrored=False):
    """One figure for the first-person view."""
    rows = paint(role).rows
    return x, y, size_of(role), [row[::-1] for row in rows] if mirrored else rows


def inhabitants(level, beaten=(), survivors=None, away=()):
    """Figures for the first-person view. beaten: names of rooms where nobody is left. survivors: see Cave. away: {(room, number)} of those who
    aren't there yet."""
    pictures = {}
    figures = []
    for room in level.rooms:
        if room in beaten:
            continue
        for i, (role, x, y) in enumerate(people(level, room)):
            if survivors and room in survivors and i not in survivors[room]:
                continue
            if (room, i) in away:
                continue
            if role not in pictures:
                pictures[role] = paint(role)
            p = pictures[role]
            rows = [row[::-1] for row in p.rows] if role in ("rat", "boar", "cricket") and i % 2 else p.rows
            figures.append((x, y, size_of(role), rows))
    return figures
