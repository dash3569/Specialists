"""Pictures of the places in the wilds, by day, dusk and night (no tkinter). They match mockup/mockup_outdoors.png.

painting(place) is a generator like title_art.paint(): it paints a little at a time, and its value at the end is a raw Picture in
which the sky is only marked. lit(raw, hour) puts the sky of that hour in, and its light on the land.
"""
import math
import random

import title_art
from pixels import Picture, mix, plus, times
from title_art import noise, rough

WIDTH, HEIGHT = 272, 168
MARK = -100000                   # so dark in red can only be sky; what was added on top of it is kept
SKY = (MARK, 0, 0)


# ---------- the sky ----------
def period(hour):
    hour %= 24
    return "night" if hour < 5 or hour >= 21 else "dawn" if hour < 8 else "day" if hour < 17 else "dusk"


# top, bottom, clouds, and the light on the land
LIGHT = {"dawn": ((96, 112, 168), (250, 196, 150), (255, 214, 190), (1.0, .93, .96)),
         "day": ((74, 124, 186), (188, 212, 222), (240, 242, 240), (1.04, 1.1, 1.06)),
         "dusk": ((58, 62, 112), (250, 176, 104), (255, 190, 140), (1.0, .95, .9)),
         "night": ((10, 14, 36), (38, 48, 84), (44, 52, 82), (.27, .34, .55))}
SUN = {"dawn": (60, 74, 8, (255, 236, 190), (110, 70, 30)), "day": (206, 22, 8, (255, 250, 220), (40, 36, 20)),
       "dusk": (140, 62, 9, (255, 240, 190), (120, 80, 36)), "night": (196, 28, 7, (226, 230, 236), (26, 32, 46))}


def sky(x, y, when):
    top, bottom, clouds, _ = LIGHT[when]
    sun_x, sun_y, size, sun, glow = SUN[when]
    colour = mix(top, bottom, y / 82)
    far = math.hypot(x - sun_x, (y - sun_y) * 1.1)
    if far < size:
        return mix(sun, (186, 192, 206), .7) if when == "night" and noise(x / 3, y / 3) > .62 else sun
    colour = plus(colour, glow, math.exp(-(far / 34) ** 2))
    cloud = rough(x / 34 + 3, y / 8 + 1)
    if cloud > .54:
        return mix(colour, clouds, (cloud - .54) * 4)
    if when == "night" and (x * 7919 + y * 104729) % 331 == 0:
        return (220, 224, 240)
    return colour


def lit(raw, hour):
    """The finished picture at that hour. Pixels marked as sky get the sky, the land its light. Lamps stay bright."""
    when = period(hour)
    (r, g, b), done = LIGHT[when][3], Picture(raw.width, raw.height)
    for y, row in enumerate(raw.rows):
        done.rows[y] = [plus(sky(x, y, when), (c[0] - MARK, c[1], c[2])) if c[0] < MARK / 2
                        else (c[0] * r, c[1] * g, c[2] * b) if len(c) == 3 and not (when == "night" and max(c) - min(c) > 105) else c[:3] for x, c in enumerate(row)]
    done.finish()
    return done


def lamp(colour):
    """A fourth number: this pixel gives light itself, and isn't darker at night."""
    return (*colour, 1)


# ---------- the gorge: the title picture, smaller and without the party ----------
def gorge():
    """title_art.py paints it. It measures everything by a few numbers of its own: they are changed only while it is at work for us,
    so the title picture may be half finished meanwhile."""
    ours = {"WIDTH": WIDTH, "HEIGHT": HEIGHT, "K": 1.0, "LEFT": 0.0, "sky": lambda x, y: SKY, "paint_party": lambda picture: None}
    theirs = {name: getattr(title_art, name) for name in ours}
    work = title_art.paint(tidy=False)
    while True:
        vars(title_art).update(ours)
        try:
            far = next(work)
        except StopIteration as finished:
            return finished.value
        finally:
            vars(title_art).update(theirs)
        yield far


# ---------- pieces for the others ----------
def land(horizon, ground, hills=((84, 16), (92, 12))):
    """Sky, far hills, and ground(x, y) below the horizon(x)."""
    picture = Picture(WIDTH, HEIGHT)
    tops = [[base - amp * rough(x / 26 + layer * 9, 5 + layer) for x in range(WIDTH)] for layer, (base, amp) in enumerate(hills)]
    edge = [horizon(x) for x in range(WIDTH)]
    for y in range(HEIGHT):
        picture.rows[y] = [ground(x, y) if y >= edge[x] else
                           mix((100, 98, 104), (170, 140, 128), (y - tops[1][x]) / 60) if y >= tops[1][x] else
                           mix((136, 118, 138), (190, 150, 138), (y - tops[0][x]) / 60) if y >= tops[0][x] else SKY
                           for x in range(WIDTH)]
        if y % 4 == 3:
            yield y / HEIGHT * .8
    return picture


def grass(x, y, t, seed=30):
    return times(mix((122, 108, 66), (62, 82, 42), t * 1.5), .66 + .62 * rough(x / 5, y / 3 + seed))


def earth(x, y, t):
    return times(mix((206, 158, 112), (150, 112, 76), t), .78 + .4 * rough(x / 5, y / 3 + 30))


def blades(picture, where, count, seed, reeds=False):
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.uniform(0, WIDTH), rng.uniform(112, 168)
        if not where(x, y):
            continue
        high = (3 + (y - 104) * .2) * rng.uniform(.6, 1.2) * (2.6 if reeds else 1)
        colour = rng.choice(((50, 72, 36), (78, 98, 48), (120, 122, 60), (38, 56, 32)) if not reeds else
                            ((96, 104, 56), (124, 118, 64), (66, 84, 48), (142, 132, 76)))
        lean = rng.uniform(-3, 3)
        picture.line([(x, y), (x + lean, y - high)], colour)
        if reeds and rng.random() < .4:
            picture.rect(x + lean - 1, y - high - 3, x + lean, y - high + 2, (92, 60, 38))


def pine(picture, x, y, high):
    title_place, title_k = title_art.place, title_art.K
    title_art.place, title_art.K = (lambda a, b: (a, b)), 1.0
    try:
        title_art.paint_pine(picture, x, y, high)
    finally:
        title_art.place, title_art.K = title_place, title_k


def fire(picture, x, y):
    picture.line([(x - 5, y), (x + 5, y - 2)], (70, 48, 34), 2)
    picture.line([(x - 5, y - 2), (x + 5, y)], (70, 48, 34), 2)
    for dy in range(-30, 12):
        for dx in range(-30, 31):
            if 0 <= x + dx < WIDTH and 0 <= y + dy < HEIGHT:
                old, near = picture.get(x + dx, y + dy), math.exp(-(dx * dx + dy * dy * 2) / 260)
                if near > .08 and old[0] > MARK / 2 and len(old) == 3:
                    picture.put(x + dx, y + dy, plus(old, (120, 56, 10), near))
    for w, h, colour in ((4, 10, (214, 70, 22)), (3, 7, (246, 138, 34)), (1, 4, (255, 226, 120))):
        picture.polygon([(x - w, y - 2), (x, y - 2 - h), (x + w, y - 2)], lamp(colour))


# ---------- Thornwatch from outside ----------
def town():
    def road(y):
        return 136 + 10 * math.sin((y - 100) / 18)

    def ground(x, y):
        t = (y - 104) / 64
        wide = 9 + 30 * max(0, t) ** 1.2
        return earth(x, y, t) if abs(x - road(y)) < wide + 4 * (rough(x / 4, y / 3) - .5) else grass(x, y, t)
    picture = yield from land(lambda x: 106 + 3 * rough(x / 18, 12), ground)
    stone, dark = (126, 112, 104), (74, 64, 64)

    def wall(x0, y0, x1, y1, shade=1.0):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                course = (y - y0) // 6
                seam = (y - y0) % 6 == 0 or (x + course % 2 * 5) % 11 == 0
                picture.put(x, y, times(dark if seam else stone, shade * (.8 + .4 * rough(x / 5, y / 4))))
        for x in range(x0, x1 - 2, 9):
            picture.rect(x, y0 - 5, x + 5, y0, times(stone, shade * .95))
            picture.line([(x, y0 - 6), (x + 5, y0 - 6)], times(stone, shade * 1.3))
    for x, high, wide in ((44, 34, 24), (84, 26, 20), (196, 30, 22), (232, 38, 20)):           # roofs behind the wall
        picture.polygon([(x - wide, 74), (x, 74 - high), (x + wide, 74)], (112, 58, 46))
        picture.polygon([(x - wide, 74), (x, 74 - high), (x, 74)], (140, 74, 54))
        picture.rect(x + 4, 62, x + 7, 66, lamp((255, 206, 110)))
    yield .85
    wall(0, 70, 271, 116, .9)
    for x in (92, 164):
        wall(x, 48, x + 24, 120, 1.08)
        picture.rect(x + 10, 66, x + 13, 76, (24, 18, 20))
    wall(116, 60, 164, 72)
    picture.rect(120, 78, 160, 119, (30, 20, 20))                                               # the gateway
    for x in range(120, 161):
        top = 78 + int(((x - 140) / 20) ** 2 * 10)
        picture.line([(x, 72), (x, top)], times(stone, .8 + .3 * rough(x / 4, 3)))
    for x in range(122, 160, 6):
        picture.line([(x, 84), (x, 96)], (84, 78, 80))                                          # the raised bars
    for x in (116, 163):
        picture.rect(x - 1, 84, x + 1, 92, (60, 44, 34))
        picture.polygon([(x - 2, 84), (x, 77), (x + 2, 84)], lamp((250, 150, 44)))
    yield .92
    blades(picture, lambda x, y: abs(x - road(y)) > 16 + 30 * max(0, (y - 104) / 64) ** 1.2 and y > 122, 300, 5)
    for x, y, high in ((14, 136, 40), (256, 140, 46), (36, 128, 24)):
        pine(picture, x, y, high)
    return picture


# ---------- the Blackwater ford ----------
def ford(gang=True):
    def bank(x):
        return 122 + 5 * math.sin(x / 31) + 3 * rough(x / 9, 4)

    def near(x):
        return 146 + 4 * math.sin(x / 23 + 2) + 4 * rough(x / 8, 9)

    def road(y):
        return 150 - (y - 110) * .5

    def ground(x, y):
        t = (y - 104) / 64
        if bank(x) < y < near(x):
            ripple = rough(x / 14, y / 2.2 + 50)
            colour = mix((44, 66, 78), (30, 44, 60), (y - bank(x)) / 24)
            if abs(x - road(y)) < 26 and ripple > .46:
                return mix(colour, (170, 178, 176), .45)                                          # shallow, over the stones
            return plus(colour, (70, 78, 80), max(0, ripple - .55) * 3)
        if abs(y - bank(x)) < 2 or abs(y - near(x)) < 2:
            return times((96, 82, 62), .7 + .5 * rough(x / 3, y))
        return earth(x, y, t) if abs(x - road(y)) < 6 + 22 * max(0, t) ** 1.2 else grass(x, y, t)
    picture = yield from land(lambda x: 102 + 4 * rough(x / 18, 12), ground)
    rng = random.Random(8)
    for i in range(7):                                                                           # stepping stones
        x, y = 144 - i * 2 + rng.uniform(-3, 3), 124 + i * 3.6
        for dy in range(-2, 3):
            w = round(6 * (1 - (dy / 3) ** 2) ** .5)
            picture.rect(x - w, y + dy, x + w, y + dy, times((132, 124, 118), 1.15 - .16 * (dy + 2)))
    yield .88
    for x, y, high in ((22, 116, 34), (44, 112, 24), (8, 124, 44), (246, 118, 40), (226, 112, 26), (262, 126, 50)):
        pine(picture, x, y, high)
        yield .92
    if gang:                                                                                     # the toll gang's camp
        for x, y, size, cloth in ((196, 116, 17, (134, 116, 86)), (80, 115, 13, (112, 98, 80))):
            picture.polygon([(x - size, y), (x, y - size), (x + size, y)], times(cloth, .7))
            picture.polygon([(x - size, y), (x, y - size), (x + size * .5, y)], cloth)
            picture.polygon([(x - size * .5, y), (x - size * .1, y - size * .7), (x + size * .15, y)], (34, 26, 26))
            picture.line([(x, y - size), (x, y - size - 4)], (70, 50, 38))
        picture.line([(116, 118), (178, 114)], (34, 24, 24), 4)                                   # a pole across the road
        picture.line([(116, 118), (178, 114)], (150, 108, 66), 2)
        for x, y in ((117, 124), (177, 120)):
            picture.line([(x, y), (x, y - 14)], (84, 58, 40), 3)
        fire(picture, 222, 121)
    blades(picture, lambda x, y: y > near(x) + 4 and abs(x - road(y)) > 8 + 22 * max(0, (y - 104) / 64) ** 1.2, 260, 6)
    blades(picture, lambda x, y: 0 < y - bank(x) < 4 and abs(x - road(y)) > (94 if gang else 40), 900, 3, True)
    return picture


# ---------- the Weeping Wood ----------
def wood(webs=True, grave=False):
    def ground(x, y):
        t = (y - 96) / 72
        colour = times(mix((60, 62, 44), (38, 46, 32), t), .6 + .7 * rough(x / 5, y / 3 + 12))
        return mix(colour, (96, 76, 56), .5) if abs(x - 140 - 18 * math.sin(y / 14)) < 5 + 22 * max(0, t) else colour
    picture = yield from land(lambda x: 98 + 4 * rough(x / 12, 2), ground, ((76, 10), (84, 10)))
    for y in range(0, 100):                                                                      # mist and leaves
        for x in range(WIDTH):
            leaf = rough(x / 11, y / 8 + 70) + (46 - y) / 70 + abs(x - 138) / 420
            if leaf > .72:
                picture.put(x, y, times((46, 62, 44), .5 + .9 * noise(x / 2.5, y / 2.5)))
            elif y > 40:
                picture.put(x, y, mix(picture.get(x, y) if picture.get(x, y)[0] > MARK / 2 else (112, 124, 122), (104, 116, 112), .7))
        if y % 20 == 19:
            yield .8
    rng = random.Random(21)
    trunks = sorted([(rng.uniform(0, 272), rng.uniform(100, 112)) for _ in range(16)] + [(18, 140), (62, 124), (214, 126), (258, 146)],
                    key=lambda one: one[1])
    for x, foot in trunks:
        if abs(x - 140) < 22:
            continue
        big = (foot - 92) / 7
        for y in range(0, int(foot) + 1):
            wide = big * (.75 + .35 * (y / foot) ** 6 * 2) + 1
            lean = 5 * math.sin(y / 34 + x)
            for px in range(int(x + lean - wide), int(x + lean + wide) + 1):
                side = (px - x - lean) / (wide + .1)
                bark = times(mix((84, 76, 74), (44, 36, 34), (foot - 98) / 30), (.7 + .6 * noise(px / 1.6, y / 7)) * (1.05 - .45 * side))
                picture.put(px, y, bark)
        for k in range(int(big)):                                                                # drooping moss: it weeps
            px = x + rng.uniform(-14, 14)
            top = rng.uniform(20, 50)
            picture.line([(px, top), (px + rng.uniform(-2, 2), top + rng.uniform(16, 40))], (84, 100, 72))
    yield .92
    if webs:
        for cx, cy, size in ((92, 64, 30), (190, 78, 24), (36, 92, 20)):
            spokes = [(cx + size * math.cos(a * math.pi / 5), cy + size * .9 * math.sin(a * math.pi / 5)) for a in range(10)]
            for spot in spokes:
                picture.line([(cx, cy), spot], (176, 184, 184))
            for ring in (.35, .6, .85):
                points = [(cx + (x - cx) * ring, cy + (y - cy) * ring) for x, y in spokes]
                picture.line(points + points[:1], (150, 160, 162))
    if grave:
        x, y = 172, 128
        picture.polygon([(x - 16, y + 6), (x - 12, y), (x + 14, y), (x + 20, y + 6)], (70, 58, 44))
        picture.rect(x - 8, y - 18, x + 7, y, (38, 36, 40))
        picture.rect(x - 7, y - 17, x + 6, y, (136, 136, 134))
        picture.rect(x - 7, y - 17, x - 4, y, (166, 166, 160))
        picture.line([(x, y - 14), (x, y - 5)], (70, 70, 74))
        picture.line([(x - 3, y - 11), (x + 3, y - 11)], (70, 70, 74))
        for dx in (-12, -4, 6, 13):
            picture.put(x + dx, y + 3, (230, 226, 240))
    blades(picture, lambda x, y: abs(x - 140 - 18 * math.sin(y / 14)) > 10 + 22 * max(0, (y - 96) / 72), 260, 9)
    return picture


# ---------- the reed marsh ----------
def marsh():
    def wet(x, y):
        return rough(x / 26, y / 7 + 5) > .5 and not abs(x - 130 - 30 * math.sin(y / 17)) < 7 + (y - 104) * .12

    def ground(x, y):
        t = (y - 104) / 64
        if wet(x, y):
            return plus(mix((70, 88, 84), (36, 52, 54), t), (80, 84, 76), max(0, rough(x / 16, y / 1.6 + 9) - .56) * 3)
        return times(mix((118, 112, 72), (70, 78, 44), t * 1.3), .66 + .6 * rough(x / 5, y / 3 + 8))
    picture = yield from land(lambda x: 100 + 2 * rough(x / 20, 1), ground)
    for x in range(60, 142):                                                                     # the Mire-folk's mound
        high = 30 * max(0, 1 - ((x - 100) / 40) ** 2) ** .7
        for y in range(int(112 - high), 113):
            picture.put(x, y, times(mix((104, 96, 60), (62, 66, 42), (y - 82) / 30), .6 + .7 * rough(x / 4, y / 2 + 3)))
    for dy in range(-12, 1):
        w = round(8 * (1 - (dy / 13) ** 2) ** .5)
        picture.rect(100 - w, 112 + dy, 100 + w, 112 + dy, (22, 26, 24))
    for x, y in ((88, 100), (113, 101)):
        picture.line([(x, y + 12), (x, y - 4)], (88, 70, 48), 2)
        picture.rect(x - 2, y - 8, x + 2, y - 4, lamp((150, 232, 140)))
    yield .88
    for x, y, high in ((232, 112, 30), (252, 118, 42)):
        picture.line([(x, y), (x - 2, y - high)], (62, 54, 50), 4)                                # drowned trees
        for k, (dx, dy) in enumerate(((-12, -8), (10, -12), (-8, -16), (7, -20))):
            picture.line([(x - 1, y - high * (.35 + .15 * k)), (x + dx, y - high * (.35 + .15 * k) + dy)], (62, 54, 50), 2)
    blades(picture, lambda x, y: not (abs(x - 130 - 30 * math.sin(y / 17)) < 9 + (y - 104) * .14) and not (62 < x < 138 and y < 118), 620, 2, True)
    return picture


def painting(place, done=()):
    """done: what has happened, see Adventure.done."""
    return {"Thornwatch": town, "The Gorge": gorge, "Marsh": marsh, "Blackwater": lambda: ford("gang" not in done),
            "Weeping Wood": lambda: wood("spiders" not in done, "spiders" in done)}[place]()


def look(place, hour, done=()):
    """What a picture depends on: the same look is the same picture."""
    return place, period(hour), tuple(flag for flag in ("gang", "spiders") if flag in done)
