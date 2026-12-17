"""Treasure as the party sees it: small pictures painted once, for the first-person view (no tkinter)."""
import random

from creatures import INK, oval
from level import DEEP
from pixels import Picture

GOLD, BRIGHT, OLD = (214, 168, 62), (255, 232, 140), (150, 106, 36)
SILVER, WOOD, DARK_WOOD, IRON = (188, 194, 204), (128, 84, 46), (84, 52, 30), (74, 72, 80)
CLOTH, BONE = (112, 86, 58), (214, 204, 176)


def coin(p, x, y, colour=GOLD):
    oval(p, x, y, 2, 1, INK)
    p.rect(x - 1, y - 1, x + 1, y, colour)
    p.put(x - 1, y - 1, BRIGHT)


def heap(p, left, right, top, bottom, seed, colours):
    """A rounded heap of small shiny things."""
    r, middle, half = random.Random(seed), (left + right) / 2, (right - left) / 2
    for y in range(top, bottom + 1):
        reach = round(half * ((y - top + 1) / (bottom - top + 1)) ** .6)
        p.rect(round(middle) - reach, y, round(middle) + reach, y, INK)
        for x in range(round(middle) - reach + 1, round(middle) + reach, 3):
            p.rect(x, y, x + 1, y, r.choice(colours))
    for _ in range((right - left) // 3):
        y = r.randrange(top + 2, bottom)
        reach = int(half * ((y - top + 1) / (bottom - top + 1)) ** .6) - 3
        if reach > 0:
            coin(p, round(middle) + r.randint(-reach, reach), y, r.choice(colours[:2]))


def sparkle(p, x, y, colour=(255, 255, 240)):
    p.rect(x - 2, y, x + 2, y, colour)
    p.rect(x, y - 2, x, y + 2, colour)


def coins():
    p = Picture(30, 12, None)
    heap(p, 2, 27, 3, 11, 4, (GOLD, OLD, GOLD, BRIGHT))
    sparkle(p, 11, 4)
    return p


def chest():
    p = Picture(44, 34, None)
    p.rect(2, 12, 41, 33, INK)
    p.rect(4, 2, 39, 13, INK)
    p.rect(5, 4, 38, 11, DARK_WOOD)
    for y in (6, 9):
        p.rect(5, y, 38, y, WOOD)
    heap(p, 5, 38, 8, 15, 7, (GOLD, BRIGHT, OLD))
    p.rect(4, 16, 39, 31, WOOD)
    for y in (20, 26):
        p.rect(4, y, 39, y, DARK_WOOD)
    for x in (4, 35):
        p.rect(x, 16, x + 4, 31, IRON)
    p.rect(19, 16, 24, 22, GOLD)
    p.rect(21, 18, 22, 20, INK)
    sparkle(p, 28, 9)
    return p


def hoard():
    """The chief's: coins, cups, and one red gem that outshines the rest."""
    p = Picture(84, 50, None)
    heap(p, 2, 81, 12, 49, 11, (GOLD, BRIGHT, OLD, GOLD, SILVER))
    for x, y in ((20, 26), (62, 30)):                       # cups
        p.rect(x - 6, y - 8, x + 6, y + 1, INK)
        p.rect(x - 5, y - 7, x + 5, y, GOLD)
        p.rect(x - 4, y - 7, x - 3, y - 1, BRIGHT)
        p.rect(x - 1, y + 1, x + 1, y + 5, OLD)
        p.rect(x - 4, y + 6, x + 4, y + 7, GOLD)
    p.polygon([(34, 12), (42, 4), (50, 12), (42, 23)], INK)
    p.polygon([(36, 12), (42, 6), (48, 12), (42, 20)], (206, 34, 52))
    p.polygon([(38, 11), (42, 7), (42, 13)], (255, 150, 150))
    sparkle(p, 47, 7)
    sparkle(p, 22, 17)
    return p


def junk():
    """Spoons, buckles and broken glass, taller than a halfling."""
    p = Picture(84, 76, None)
    heap(p, 2, 81, 6, 75, 23, ((128, 122, 116), SILVER, (112, 84, 60), (92, 116, 108), (84, 78, 78)))
    for x, y, lean in ((24, 40, 5), (55, 30, -6), (42, 56, 4), (64, 58, 5)):          # spoons
        p.line([(x, y), (x + lean, y - 13)], INK, 4)
        p.line([(x, y), (x + lean, y - 13)], SILVER, 2)
        oval(p, x + lean, y - 15, 4, 3, INK)
        oval(p, x + lean, y - 15, 3, 2, SILVER)
    oval(p, 40, 33, 8, 8, INK)                              # a dented plate
    oval(p, 40, 33, 7, 7, (168, 150, 112))
    oval(p, 40, 33, 4, 4, (132, 116, 84))
    for x, y in ((31, 24), (60, 46), (20, 62)):
        sparkle(p, x, y)
    return p


def pack():
    p = Picture(36, 32, None)
    oval(p, 18, 19, 15, 12, INK)
    oval(p, 18, 19, 13, 10, CLOTH)
    p.rect(6, 8, 30, 17, INK)
    p.rect(7, 9, 29, 16, (138, 108, 74))
    for x in (12, 24):
        p.rect(x, 9, x + 1, 27, DARK_WOOD)
        p.rect(x - 1, 17, x + 2, 20, GOLD)
    p.line([(13, 8), (15, 3), (21, 3), (23, 8)], DARK_WOOD, 2)
    return p


def ring():
    """A silver ring on a bone, in a small heap of bones."""
    p = Picture(40, 18, None)
    for a, b in (((4, 15), (30, 11)), ((8, 10), (35, 15))):
        p.line([a, b], INK, 5)
        p.line([a, b], BONE, 3)
        for x, y in (a, b):
            oval(p, x, y, 3, 2, BONE)
    p.line([(14, 12), (25, 3)], INK, 5)
    p.line([(14, 12), (25, 3)], BONE, 3)
    p.rect(17, 6, 22, 9, INK)
    p.rect(18, 6, 21, 8, SILVER)
    sparkle(p, 22, 5)
    return p


def trap():
    """What the thief leaves in front of a trap: a chalk cross on the floor, and a small warning flag."""
    p = Picture(44, 30, None)
    p.line([(4, 27), (40, 18)], (226, 224, 214), 3)
    p.line([(8, 18), (37, 28)], (226, 224, 214), 3)
    p.line([(22, 23), (22, 2)], INK, 4)
    p.line([(22, 22), (22, 3)], WOOD, 2)
    p.polygon([(23, 2), (39, 7), (23, 13)], INK)
    p.polygon([(24, 4), (36, 7), (24, 11)], (206, 60, 44))
    return p


def stairs(way):
    """Broad steps: "down" into a black hole in the floor, or "up" to some green light."""
    if way == "down":
        p = Picture(76, 30, None)
        p.polygon([(10, 0), (66, 0), (75, 29), (0, 29)], INK)
        for i in range(5):
            y, inset = 27 - i * 5, 3 + i * 5
            shade = 150 - i * 30
            p.rect(inset, y - 3, 75 - inset, y, (shade, shade * 15 // 16, shade * 7 // 8))
            p.rect(inset, y, 75 - inset, y, INK)
        return p
    p = Picture(70, 84, None)
    p.rect(4, 0, 65, 83, INK)
    for i in range(11):
        y, inset = 82 - i * 6, 6 + i * 2
        shade = 148 - i * 6
        p.rect(inset, y - 5, 69 - inset, y - 4, (shade + 24, shade + 30, shade + 20))
        p.rect(inset, y - 3, 69 - inset, y, (shade * 2 // 3, shade * 3 // 4, shade * 2 // 3))
    p.rect(28, 4, 41, 15, (96, 190, 150))
    return p


def deep():
    """Deep water: a black pool with rings in it."""
    p = Picture(90, 22, None)
    oval(p, 45, 11, 44, 10, INK)
    oval(p, 45, 11, 42, 9, (8, 16, 22))
    for wide, high in ((30, 6), (17, 3)):
        oval(p, 45, 11, wide, high, (52, 98, 104))
        oval(p, 45, 11, wide - 2, high - 1, (8, 16, 22))
    return p


def wheel():
    """The rusty wheel of the sluice."""
    p = Picture(60, 72, None)
    p.rect(25, 30, 34, 71, INK)
    p.rect(27, 30, 32, 71, IRON)
    oval(p, 30, 30, 29, 29, INK)
    oval(p, 30, 30, 26, 26, (150, 84, 48))
    oval(p, 30, 30, 20, 20, None)
    for a, b in (((4, 30), (56, 30)), ((30, 4), (30, 56)), ((12, 12), (48, 48)), ((48, 12), (12, 48))):
        p.line([a, b], INK, 6)
        p.line([a, b], (150, 84, 48), 3)
    oval(p, 30, 30, 6, 6, INK)
    oval(p, 30, 30, 4, 4, (196, 120, 70))
    return p


PAINT = {"trap": trap, "coins": coins, "chest": chest, "hoard": hoard, "junk": junk, "pack": pack, "ring": ring}
SIZES = {"trap": .24, "deep": .2, "wheel": .8, "down": .3, "up": 1.0, "coins": .12, "chest": .27, "hoard": .40, "junk": .62, "pack": .24, "ring": .13}    # height, like creatures.SIZES
made = {}                        # name -> rows


def treasures(level, taken=(), moved=None):
    """Figures for the first-person view, for what is still there. taken, moved: see Cave."""
    figures = []
    for number, find in enumerate(level.finds):
        if find.look and number not in taken:
            if find.look not in made:
                made[find.look] = PAINT[find.look]().rows
            at = moved[number][1] if moved and number in moved else find.at
            figures.append((*at, SIZES[find.look], made[find.look]))
    return figures


def warnings(cave):
    """Figures for stairs, and for the traps that were found and are still armed."""
    if "trap" not in made:
        made["trap"] = trap().rows
    if cave.level.wheel and "wheel" not in made:
        made["wheel"], made["deep"] = wheel().rows, deep().rows
    water = [(x + .5, y + .5, SIZES["deep"], made["deep"]) for x, y in cave.level.squares(DEEP)] if not cave.drained else []
    if cave.level.wheel:
        water.append((cave.level.wheel[0] + .4, cave.level.wheel[1] + .5, SIZES["wheel"], made["wheel"]))
    for way in {one[3] for one in cave.level.stairs.values()} - made.keys():
        made[way] = stairs(way).rows
    return water + [(x + .5, y + .5, SIZES[way], made[way]) for (x, y), (_, _, _, way) in cave.level.stairs.items()] + \
        [(x + .5, y + .5, SIZES["trap"], made["trap"]) for x, y in cave.traps_known - cave.traps_gone]
