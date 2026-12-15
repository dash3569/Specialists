"""Draws the small portraits (no tkinter). 26 x 28 fat pixels, in the style of the approved mock-up."""
from pixels import Picture, times

WIDTH, HEIGHT = 26, 28
BACKGROUND = (58, 48, 46)
STEEL = (150, 156, 170)
GOLD = (222, 182, 96)


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def face(look, race, char_class):
    """look is a character record's "look" (party.random_look makes one). Anything missing gets a plain default."""
    skin, hair = rgb(look.get("skin", "#e2ac7e")), rgb(look.get("hair", "#54361f"))
    clothes, head = rgb(look.get("clothes", "#80869a")), look.get("head", "none")
    long_hair, beard = look.get("long_hair", False), look.get("beard", False)
    picture = Picture(WIDTH, HEIGHT, BACKGROUND)
    box = picture.rect
    wide = 1 if race == "dwarf" else 0               # dwarfs are broad
    box(3 - wide, 22, 22 + wide, 27, clothes)
    box(3 - wide, 22, 22 + wide, 22, times(clothes, 1.2))
    box(10, 19, 15, 23, skin)
    box(10, 20, 15, 20, times(skin, 0.8))            # the chin's shadow
    if long_hair:
        box(5 - wide, 5, 20 + wide, 21, hair)
        box(5 - wide, 5, 5 - wide, 21, times(hair, 0.8))
        box(20 + wide, 5, 20 + wide, 21, times(hair, 0.8))
    if race == "elf":
        picture.polygon([(7, 11), (2, 8), (7, 15)], skin)
        picture.polygon([(18, 11), (23, 8), (18, 15)], skin)
    elif not long_hair:
        box(6, 11, 6, 13, times(skin, 0.9))          # ears
        box(19, 11, 19, 13, times(skin, 0.9))
    box(7, 6, 18, 18, skin)
    box(8, 18, 17, 19, skin)
    box(7, 6, 7, 18, times(skin, 0.9))
    box(6, 4, 19, 7, hair)                           # the fringe
    if not long_hair:
        box(6, 7, 6, 10, hair)
        box(19, 7, 19, 10, hair)
    if race == "halfling" and head == "none":        # curls
        for x in range(6, 20, 3):
            box(x, 3, x + 1, 4, times(hair, 1.15))
            picture.put(x + 1, 8, hair)
    if beard:
        low = 24 if race == "dwarf" else 20
        box(7, 15, 18, 19, hair)
        box(9, 20, 16, low, hair)
        box(11, 20, 11, low, times(hair, 0.8))
        box(14, 20, 14, low, times(hair, 0.8))
    box(11, 16, 14, 16, (150, 80, 70) if beard else (170, 84, 76))
    for x in (9, 15):
        box(x, 9, x + 1, 9, times(hair, 0.75))       # eyebrows
        box(x, 10, x + 1, 11, (30, 26, 34))
    box(12, 12, 12, 13, times(skin, 0.8))
    if race == "dwarf" and long_hair and not beard:  # plaits
        box(4, 20, 8, 25, hair)
        box(17, 20, 21, 25, hair)
        box(4, 24, 8, 24, GOLD)
        box(17, 24, 21, 24, GOLD)
    if char_class == "cleric":                       # the holy symbol
        low = 1 if beard and race == "dwarf" else 0
        box(12, 23 + low, 13, 27, GOLD)
        box(11, 24 + low, 14, 24 + low, GOLD)
    if head == "helmet":
        box(5, 2, 20, 7, STEEL)
        box(6, 1, 19, 1, times(STEEL, 1.2))
        box(5, 7, 20, 7, times(STEEL, 0.7))
        box(12, 7, 13, 12, STEEL)
    elif head == "hood":
        cloth, dark = times(clothes, 0.85), times(clothes, 0.6)
        box(4, 3, 21, 8, cloth)
        box(6, 2, 19, 2, cloth)
        box(4, 8, 6, 20, cloth)
        box(19, 8, 21, 20, cloth)
        box(7, 8, 18, 8, dark)
    elif head == "hat":
        dark = times(clothes, 0.7)
        picture.polygon([(7, 5), (14, -3), (18, 5)], clothes)
        box(3, 5, 22, 6, dark)
        box(8, 4, 17, 4, GOLD)
    return picture
