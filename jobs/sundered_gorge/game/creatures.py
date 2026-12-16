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
}
SPOTS = {
    "the lookout": ((12.2, 14.8), (12.8, 14.3), (11.6, 14.4)),
    "the big den": ((12.2, 9.1), (12.9, 9.4), (10, 8), (11, 8.5), (14, 8), (15, 9), (9, 9), (13.5, 7.6)),
    "the chief's den": ((11.8, 2.4), (12.5, 2.7), (13.2, 2.4)),
    "the nest": ((4, 8), (4.7, 8.3), (5, 9), (5.7, 9.3), (5.8, 8.1), (4, 10)),
    "the larder": ((21.2, 8.2), (21.9, 7.7), (20.5, 7.8)),
    "the bone hall": ((20.2, 3.3), (20.9, 2.8)),
}


def residents(level, room):
    """Those who fight in a room: [(kind, role, x, y)]. kind is a name in fight.MONSTERS, role is how it looks."""
    kinds = [group.kind for group in level.groups if group.room == room and group.fights]
    named = {"chief": "gnawer chief", "rat": "giant rat"}
    others = [kind for kind in kinds if kind not in named.values()]
    return [(named.get(role) or others[0], role, x, y) for role, (x, y) in zip(POSES[room], SPOTS[room])] if kinds else []


def portrait(role):
    """Just the head, for the fight grid."""
    whole = rat() if role == "rat" else gnawer(role)
    left, top, right, bottom = (0, 0, 38, 36) if role == "rat" else (7, 0, 54, 42)
    p = Picture(right - left, bottom - top)
    p.rows = [[colour or PLATE for colour in row[left:right]] for row in whole.rows[top:bottom]]
    return p


SIZES = {"young": .42, "chief": .73, "rat": .31}     # how tall each looks in the first-person view; the others .60


def standing_figure(role, x, y, mirrored=False):
    """One figure for the first-person view."""
    rows = (rat() if role == "rat" else gnawer(role)).rows
    return x, y, SIZES.get(role, .60), [row[::-1] for row in rows] if mirrored else rows


def inhabitants(level, beaten=(), survivors=None):
    """Figures for the first-person view. beaten: names of rooms where nobody is left. survivors: see Cave."""
    pictures = {}
    figures = []
    for room in level.rooms:
        if room in beaten:
            continue
        for i, (role, (x, y)) in enumerate(zip(POSES.get(room, ()), SPOTS.get(room, ()))):
            if survivors and room in survivors and i not in survivors[room]:
                continue
            if role not in pictures:
                pictures[role] = rat() if role == "rat" else gnawer(role)
            p = pictures[role]
            rows = [row[::-1] for row in p.rows] if role == "rat" and i % 2 else p.rows
            figures.append((x, y, SIZES.get(role, .60), rows))
    return figures
