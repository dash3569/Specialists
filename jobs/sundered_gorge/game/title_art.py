"""Paints the title picture: the gorge at sunset, with the party on the road (no tkinter).

The same scene as jobs/sundered_gorge/mockup/mockup_outdoors.png, painted bigger. Places are measured in the
mock-up's own pixels; K turns them into this picture's pixels.

paint() is a generator: it does a little at a time and yields how far it has got (0 to 1), so the window
never freezes. The finished Picture is the generator's return value.
"""
import math
import random

from pixels import Picture, mix, plus, times

WIDTH, HEIGHT = 386, 250
K = HEIGHT / 168
LEFT = (272 - WIDTH / K) / 2          # the sides of the mock-up that don't fit are cut off

_rng = random.Random(11)
_GRID = [[_rng.random() for _ in range(65)] for _ in range(65)]
for _row in _GRID:
    _row[64] = _row[0]
_GRID[64] = _GRID[0]


def noise(x, y):
    """Smooth random bumps, 0 to 1."""
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    above, below, a = _GRID[yi & 63], _GRID[(yi & 63) + 1], xi & 63
    top = above[a] + (above[a + 1] - above[a]) * fx
    return top + (below[a] + (below[a + 1] - below[a]) * fx - top) * fy


def rough(x, y):
    return noise(x, y) * 0.55 + noise(x * 2.1, y * 2.1) * 0.3 + noise(x * 4.3, y * 4.3) * 0.15


def place(x, y):
    """Mock-up position to picture position."""
    return (x - LEFT) * K, y * K


def left_edge(y):
    return 104 - (y - 22) * 0.16 + 4.5 * math.sin(y / 9) + 12 * (rough(1, y / 11) - 0.5)


def right_edge(y):
    return 170 + (y - 22) * 0.13 + 12 * (rough(7, y / 10) - 0.5)


def path_middle(y):
    t = (y - 104) / 64
    return 140 + 26 * math.sin(t * 3.6) * (1 - t * 0.55) + 8 * t


def sky(x, y):
    colour = (mix((58, 62, 112), (150, 98, 128), y / 42) if y < 42
              else mix((150, 98, 128), (250, 176, 104), (y - 42) / 40))
    far = math.hypot(x - 140, (y - 62) * 1.1)
    if far < 9:
        return (255, 240, 190)
    colour = plus(colour, (120, 80, 36), math.exp(-(far / 34) ** 2))
    cloud = rough(x / 34 + 3, y / 8 + 1)
    if cloud > 0.54:
        colour = mix(colour, (255, 190, 140) if y > 30 else (186, 130, 150), (cloud - 0.54) * 4)
    return colour


def cliff(x, y, inside, is_left, wave):
    """Rock in crooked layers. inside: how far in from the cliff's edge."""
    deep = inside / 100
    ledge = ((y + 6 * wave - (x if is_left else -x) * 0.10) / 13) % 1
    crack = abs(noise(x / 5, y / 14 + 20) - 0.5)
    light = 0.62 + 0.5 * rough(x / 7, y / 5) + (0.30 if ledge < 0.16 else -0.26 if ledge > 0.88 else 0)
    if crack < 0.02:
        light -= 0.34
    if ledge < 0.16 and noise(x / 4, y / 4 + 40) > 0.6:
        colour = times((98, 116, 58), light)                     # grass on the ledges
    else:
        colour = plus(times(mix((132, 88, 84), (120, 76, 54), deep * 1.6), light), (118, 66, 26),
                      math.exp(-inside / 7) * (0.9 if ledge < 0.5 else 0.5))
    return mix(colour, (186, 124, 112), 0.34 * max(0, 1 - deep * 2.6))


def meadow(x, y, middle):
    t = (y - 104) / 64
    wide, n = 3 + 33 * max(0, t) ** 1.35, rough(x / 5, y / 3 + 30)
    off = abs(x - middle) + 5 * (n - 0.5)
    if off < wide:
        return times(mix((206, 158, 112), (150, 112, 76), t), 0.78 + 0.4 * n)
    colour = times(mix((122, 108, 66), (62, 82, 42), t * 1.5), 0.66 + 0.62 * n)
    return times(colour, 0.66) if off < wide + 2 + 3 * t else colour


def paint(tidy=True):
    """tidy: False leaves the last step, finish(), to somebody else: see outdoors.py."""
    picture = Picture(WIDTH, HEIGHT)
    across = [x / K + LEFT for x in range(WIDTH)]
    hills = [[base - amp * rough(x / 26 + layer * 9, 5 + layer) for x in across]
             for layer, (base, amp) in enumerate(((84, 16), (92, 12)))]
    cliff_top = [min(14 + 10 * rough(x / 16, 2) + max(0, x - 62) * 0.42 if x < 125 else 999,
                     20 + 10 * rough(x / 15, 9) + max(0, 206 - x) * 0.62 if x > 125 else 999) for x in across]
    waves = [rough(x / 22, 3) for x in across]
    ground = [104 + 5 * rough(x / 18, 12) + abs(x - 138) * 0.075 for x in across]
    for row in range(HEIGHT):
        y, line = row / K, []
        edge_l, edge_r, middle = left_edge(y), right_edge(y), path_middle(y)
        for i, x in enumerate(across):
            if y >= ground[i]:
                line.append(meadow(x, y, middle))
            elif y > cliff_top[i] and x < edge_l:
                line.append(cliff(x, y, edge_l - x, True, waves[i]))
            elif y > cliff_top[i] and x > edge_r:
                line.append(cliff(x, y, x - edge_r, False, waves[i]))
            elif y >= hills[1][i]:
                line.append(mix((100, 78, 104), (190, 130, 118), (y - hills[1][i]) / 60))
            elif y >= hills[0][i]:
                line.append(mix((136, 100, 128), (190, 130, 118), (y - hills[0][i]) / 60))
            else:
                line.append(sky(x, y))
        picture.rows[row] = line
        if row % 4 == 3:
            yield row / HEIGHT * 0.85
    for cave_x, cave_y, wide, high, glow in CAVES:
        paint_cave(picture, cave_x, cave_y, wide, high, glow)
    yield 0.88
    paint_shrine(picture)
    crack = [place(x, y) for x, y in ((87, 50), (84, 56), (87, 62), (83, 69), (86, 76), (83, 84))]
    picture.line(crack, (16, 10, 18), 4)
    picture.line([(x + 3, y) for x, y in crack], (150, 104, 120))
    yield 0.9
    paint_grass(picture)
    for x, y, high in PINES:
        paint_pine(picture, x, y, high)
        yield 0.93
    for x, y in ((122, 34), (131, 30), (150, 40)):               # birds
        x, y = place(x, y)
        picture.line([(x - 4, y - 2), (x, y + 1), (x + 4, y - 2)], (48, 38, 56))
    paint_party(picture)
    if tidy:
        picture.finish()
    return picture


CAVES = ((32, 122, 14, 22, None), (76, 101, 7, 11, (170, 84, 24)), (46, 72, 8, 12, (170, 84, 24)),
         (238, 118, 13, 22, (190, 92, 26)), (198, 92, 6, 10, None), (232, 66, 6, 10, None))
PINES = ((104, 110, 13), (112, 109, 10), (172, 110, 12), (181, 112, 15), (92, 116, 19), (204, 121, 22),
         (58, 134, 34), (262, 140, 44), (14, 152, 62))


def paint_cave(picture, x, y, wide, high, glow):
    x, y = place(x, y)
    wide, high = wide * K, high * K
    for py in range(int(y - high - 4), int(y) + 1):
        for px in range(int(x - wide - 5), int(x + wide + 6)):
            if not (0 <= px < WIDTH and 0 <= py < HEIGHT):
                continue
            off = (((px - x) / wide) ** 2 + (max(0, y - high * 0.55 - py) / (high * 0.5)) ** 2
                   + 0.25 * (rough(px / 4, py / 4) - 0.5))
            if off < 1:
                colour = (22, 15, 20)
                if glow:
                    colour = plus(colour, glow, math.exp(-((px - x) ** 2 + (py - y + 3) ** 2) / (wide * wide * 0.5)))
                picture.put(px, py, colour)
            elif off < 1.5:
                picture.put(px, py, times(picture.get(px, py), 1.22 if py < y - high * 0.6 else 0.72))
    picture.line([(x - wide - 3, y + 1), (x + wide + 3, y + 1)], (172, 126, 92))


def paint_shrine(picture):
    """The Shrine of the Drowned Lantern, high on the right, with its cold light."""
    middle_x, middle_y = place(214, 35)
    for y in range(int(8 * K), int(62 * K)):
        for x in range(int(middle_x - 60), min(WIDTH, int(middle_x + 60))):
            near = math.exp(-((x - middle_x) ** 2 + (y - middle_y) ** 2) / (170 * K * K))
            picture.put(x, y, plus(picture.get(x, y), (10, 120, 112), near))
    stone, shade, edge = (92, 84, 98), (52, 46, 60), (132, 122, 134)

    def box(x0, y0, x1, y1, colour):
        (a, b), (c, d) = place(x0, y0), place(x1 + 1, y1 + 1)
        picture.rect(a, b, c - 1, d - 1, colour)
    picture.polygon([place(200, 26), place(214, 15), place(229, 26)], stone)
    picture.line([place(200, 26), place(214, 15)], edge)
    box(203, 29, 225, 46, shade)
    box(210, 32, 218, 46, (12, 40, 44))
    box(212, 35, 216, 46, (60, 190, 176))
    for x in (203, 207, 220, 224):
        box(x, 29, x + 1, 46, stone)
    box(201, 26, 227, 28, edge)
    box(199, 47, 229, 48, edge)
    box(197, 49, 231, 50, stone)
    box(213, 20, 215, 22, (130, 240, 220))
    for k in range(22):                                          # the rough stair up to it
        x, y = place(196 - k * 0.48 + 5 * math.sin(k / 3), 52 + k * 2)
        picture.line([(x, y), (x + 7, y)], (176, 136, 112))


def paint_grass(picture):
    rng = random.Random(4)
    for _ in range(420):
        x, y = rng.uniform(LEFT, 272 - LEFT), rng.uniform(136, 168)
        if abs(x - path_middle(y)) < 8 + 33 * ((y - 104) / 64) ** 1.35:
            continue
        high, (px, py) = 3 + (y - 130) * 0.2 * rng.uniform(0.6, 1.2), place(x, y)
        picture.line([(px, py), (px + rng.uniform(-3, 3), py - high)],
                     rng.choice(((50, 72, 36), (78, 98, 48), (120, 122, 60), (38, 56, 32))))
    for _ in range(26):                                          # flowers
        x, y = place(rng.choice((rng.uniform(20, 84), rng.uniform(214, 262))), rng.uniform(140, 166))
        picture.rect(x, y, x + 1, y + 1, rng.choice(((226, 196, 90), (206, 120, 130), (222, 214, 220))))


def paint_pine(picture, x, y, high):
    sunny = 1 if x < 140 else -1
    x, y = place(x, y)
    high *= K
    picture.rect(x - 1, y - high * 0.2, x + 1, y, (52, 34, 28))
    branch = max(4, high * 0.22)
    for row in range(int(high * 0.9)):
        tier, py = (row % branch) / branch, int(y - high + row)
        wide = row * 0.28 * (0.62 + 0.55 * tier) + 1
        for px in range(int(x - wide), int(x + wide) + 1):
            colour = times((44, 68, 46), 0.6 + 0.7 * noise(px / 2.2, py / 2))
            lit = (px - x) / (wide + 0.1) * sunny
            picture.put(px, py, plus(colour, (64, 36, 6)) if lit > 0.55 else times(colour, 0.8 if tier > 0.8 else 1))


# The four adventurers from behind, walking up the road. h hair or hat, s skin, b body, d dark, x what they carry.
PARTY = (
    (-25, 4, ("....hhhh...", "...hhhhhh..", "...hhhhhh..", "...hhhhhh..", "....ssss...", "..bbbbbbbb.", ".bbbbbbbbbb",
              ".bbbxxxxbbb", ".bbxxxxxxbb", ".sbxxxxxxbs", "..bxxxxxxb.", "..bbxxxxbb.", "..bbbxxbbb.", "...bbbbbb..",
              "...dd..dd..", "...dd..dd..", "...dd..dd..", "..ddd..ddd."),
     {"h": (150, 156, 170), "b": (116, 122, 138), "s": (214, 160, 118), "d": (58, 48, 46), "x": (138, 44, 38)}),
    (-9, 9, ("...hhhh...", "..hhhhhh..", "..hhhhhh..", "..hhhhhh..", "..hhhhhh..", ".bbhhhhbb.", "bbbbhhbbbb", "bbbbbbbbbb",
             "sbbbbbbbbs", ".bbbbbbbb.", ".bbbbbbbb.", "..dd..dd..", "..dd..dd..", ".ddd..ddd."),
     {"h": (186, 84, 34), "b": (206, 200, 180), "s": (222, 160, 124), "d": (70, 54, 44)}),
    (5, 3, ("...hhhh...x", "..hhhhhh..x", "..hhhhhh..x", "..hhhhhh..x", "..hhhhhh..x", "..bhhhhb..x", ".bbhhhhbb.x",
            ".bbbhhbbbbs", ".bbbbbbbb.x", ".bbbbbbbb.x", "..bbbbbb..x", "..bbbbbb..x", "..bbbbbb..x", ".bbbbbbbb.x",
            ".bbbbbbbb.x", ".bbbbbbbb.x", ".bbbbbbbb.x", "..dd..dd..x"),
     {"h": (226, 214, 160), "b": (66, 74, 160), "s": (236, 204, 172), "d": (46, 40, 60), "x": (136, 94, 58)}),
    (20, 8, ("..hhhh..", ".hhhhhh.", ".hhhhhh.", ".hhhhhh.", ".bhhhhb.", "bbbbbbbb", "bbbbbbbb", "sbbbbbbs", ".bbbbbb.",
             ".bbbbbb.", "..d..d..", "..d..d..", ".dd..dd."),
     {"h": (60, 88, 48), "b": (72, 104, 58), "s": (226, 172, 126), "d": (64, 46, 34)}),
)
PARTY_AT = (160, 135)         # where they stand, in the mock-up's pixels
TORCH = (-29, -13)            # the top of the fighter's torch, measured from there


def paint_party(picture):
    x, y = place(*PARTY_AT)
    x, y = int(x), int(y)
    for dx, dy, rows, _ in PARTY:                                # their shadows fall towards us
        for j in range(9):
            for i in range(len(rows[0]) - 1):
                px, py = x + dx + i + j // 3, y + dy + j
                if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                    picture.put(px, py, times(picture.get(px, py), 0.62 + j * 0.03))
    for dx, dy, rows, colours in sorted(PARTY, key=lambda one: one[1]):
        picture.art(x + dx, y + dy, rows, colours, (26, 18, 22))
    torch_x, torch_y = torch_place()
    picture.line([(torch_x, torch_y + 1), (torch_x + 4, torch_y + 11)], (126, 82, 44), 2)


def torch_place():
    """Where the flame goes, in this picture's pixels. title.py draws it, because it moves."""
    x, y = place(*PARTY_AT)
    return int(x) + TORCH[0], int(y) + TORCH[1]
