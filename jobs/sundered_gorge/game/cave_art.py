"""Paints the caves as the party sees them: stone, torchlight, and a torch in the hand (no tkinter).

The look is jobs/sundered_gorge/mockup/mockup.png, but quick enough to paint while walking. How it stays quick:
a texture is a list of numbers, each standing for one colour. For every strength of light, shades() works out those
colours once, already cut down to a few shades with the dot pattern. Painting is then only looking things up.

Painter.paint() takes a place in squares (the middle of square 3, 5 is 3.5, 5.5) and a direction in quarter turns
(0 north, 1 east...), which may be in between while the party is turning.
"""
import math
import random

from pixels import BAYER, Picture, mix, plus, times

WIDTH, HEIGHT = 272, 168
FIELD = 0.62                 # how wide the view is
TALL = HEIGHT * 0.92         # how tall a wall one square away looks
BACK = 0.4                   # the eye is this far behind the middle of the square, so near walls fit in the view
STEP = 17                    # the gap between two shades of a colour
LEVELS = 40                  # how many strengths of light
N = 64                       # a texture is this many dots across one square
FLAME = (214, 50, 254, 106)  # the part of the view where the flame moves: left, top, right, bottom (not included)


# ---------- textures: (colours, numbers), the numbers row by row ----------
def stone(seed, base, squares=1):
    """Rough stones with dark gaps. It can be put side by side without a seam. squares: how many wide it is."""
    r, wide = random.Random(seed), N * squares
    points = [(r.randrange(wide), r.randrange(N), r.uniform(0.72, 1.12)) for _ in range(26 * squares)]
    numbers = []
    for y in range(N):
        rows = [((1.35 * (y - b)) ** 2, a, b, s) for a, b, s in points]
        for x in range(wide):
            first = second = 1e9
            for up, a, b, s in rows:
                if up < second:
                    across = abs(x - a)
                    far = min(across, wide - across) ** 2 + up
                    if far < first:
                        first, second, shade, middle = far, first, s, b
                    elif far < second:
                        second = far
            edge = math.sqrt(second) - math.sqrt(first)
            v = shade * (0.38 if edge < 1.3 else 0.8 if edge < 2.6 else 1.13 if y - middle < -2 else 1)
            numbers.append(min(47, round(v * r.uniform(0.92, 1.06) * 35)))
    return [times(base, i / 35) for i in range(48)], numbers


def water(seed, base):
    """Black water with a little light on it. The same kind of thing as stone()."""
    r = random.Random(seed)
    waves = [(r.randint(1, 3), r.randint(2, 6), r.uniform(0, 6.3)) for _ in range(5)]
    numbers = []
    for y in range(N):
        for x in range(N):
            v = sum(math.sin(2 * math.pi * (a * x + b * y) / N + c) for a, b, c in waves) / 5
            numbers.append(max(4, min(47, round(13 + 12 * v + (20 if v > .52 else 0) + r.uniform(-2, 2)))))
    return [times(base, i / 35) for i in range(48)], numbers


def numbered(picture):
    """A texture from a Picture."""
    colours, numbers = {}, []
    for row in picture.rows:
        for colour in row:
            numbers.append(colours.setdefault(tuple(round(v / 4) * 4 for v in colour), len(colours)))
    return list(colours), numbers


def plank(picture, r, x0, y0, x1, y1, colour, upright=True):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            along, across = (y, x - x0) if upright else (x, y - y0)
            grain = 0.9 + 0.1 * math.sin(across * 2.4 + math.sin(along / 9 + x0))
            edge = 0.5 if across == 0 else 1
            picture.put(x, y, times(colour, grain * edge * r.uniform(0.92, 1.06)))


def door():
    r, p, iron = random.Random(4), Picture(N, N), (96, 98, 108)
    for k in range(6):
        plank(p, r, k * 11, 0, min(N - 1, k * 11 + 10), N - 1, times((128, 82, 44), r.uniform(0.86, 1.1)))
    for y in (13, 46):
        p.rect(0, y, N - 1, y + 4, iron)
        p.rect(0, y + 4, N - 1, y + 4, times(iron, 0.5))
        for x in range(6, N, 10):
            p.rect(x, y + 1, x + 1, y + 2, (150, 152, 160))
    p.rect(49, 28, 55, 37, times(iron, 0.6))
    p.rect(50, 29, 54, 36, (190, 160, 80))
    p.rect(52, 32, 52, 34, (30, 22, 18))
    for a, b, c, d in ((0, 0, N - 1, 3), (0, 0, 3, N - 1), (N - 4, 0, N - 1, N - 1)):
        plank(p, r, a, b, c, d, (74, 52, 36), upright=d > 3)
    return numbered(p)


def posts(wall):
    """The side of an open doorway: stone with a wooden frame in it."""
    r, p = random.Random(6), Picture(N, N)
    for y in range(N):
        for x in range(N):
            p.put(x, y, wall[0][wall[1][y * N * 2 + x]])
    for x in (20, 36):
        plank(p, r, x, 0, x + 8, N - 1, (104, 70, 42))
        p.rect(x + 9, 0, x + 9, N - 1, (24, 18, 15))
    plank(p, r, 14, 0, 50, 6, (116, 78, 46), upright=False)
    p.rect(14, 7, 50, 7, (24, 18, 15))
    return numbered(p)


def outside():
    """The way out, seen from inside: evening sky over the hills, with rock all round."""
    r, p = random.Random(8), Picture(N, N)
    for y in range(N):
        for x in range(N):
            p.put(x, y, mix((112, 120, 168), (252, 190, 120), y / 40))
    for base, high, colour in ((42, 6, (122, 100, 116)), (48, 4, (84, 84, 70)), (54, 2, (112, 96, 62))):
        for x in range(N):
            p.rect(x, base - high * math.sin(x / 8 + base) * 0.6 - high * math.sin(x / 19 + high), x, N - 1, colour)
    for y in range(N):
        for x in range(N):
            turn = math.atan2(y - 36, x - 32)
            edge = 27 + 2.2 * math.sin(turn * 5) + 1.8 * math.sin(turn * 11 + 1)
            far = math.hypot(x - 32, (y - 36) * (0.86 if y < 36 else 0.6))
            if far > edge:
                p.put(x, y, times((96, 78, 62), r.uniform(0.8, 1.1) * (1.25 if far < edge + 2 else 0.5)))
    return numbered(p)


def light(strength):
    """The colour of torchlight, warm and bright close by. strength: 0 to LEVELS."""
    return plus(times((1.32, 1.02, 0.70), 1.25 * strength / LEVELS), (0.018, 0.022, 0.05))


def level(distance):
    return round(LEVELS * min(1.25, 1.5 / (1 + 0.16 * distance * distance)) / 1.25)


def dotted(colour, x, y):
    """One colour as three bytes, cut down to a few shades."""
    dot = BAYER[y & 3][x & 3]
    return bytes([max(0, min(255, round(v / STEP + dot) * STEP)) for v in colour])


# ---------- the torch ----------
def hand_and_torch():
    p, (x, y) = Picture(WIDTH, HEIGHT, None), (232, 108)
    low = HEIGHT - 1
    p.polygon([(x - 5, y), (x + 7, y - 2), (x + 20, HEIGHT), (x + 4, HEIGHT)], (44, 28, 18))
    p.polygon([(x - 3, y), (x + 5, y - 1), (x + 17, HEIGHT), (x + 7, HEIGHT)], (126, 82, 44))
    p.polygon([(x - 7, y - 9), (x + 9, y - 11), (x + 9, y + 3), (x - 5, y + 5)], (70, 52, 40))
    p.line([(x - 6, y - 3), (x + 9, y - 5)], (44, 32, 26))
    p.polygon([(x + 10, HEIGHT), (x + 14, low - 11), (x + 40, low - 1), (x + 40, HEIGHT)], (60, 64, 76))

    def rounded(x0, y0, x1, y1, colour):
        p.rect(x0 + 1, y0, x1 - 1, y1, colour)
        p.rect(x0, y0 + 1, x1, y1 - 1, colour)
    rounded(x + 1, HEIGHT - 27, x + 24, HEIGHT - 3, (44, 26, 20))
    for k in range(4):
        top = HEIGHT - 26 + k * 6
        rounded(x + 2 + k, top, x + 21 + k, top + 5, (206, 152, 112))
        p.rect(x + 4 + k, top, x + 17 + k, top, (236, 188, 144))
        p.rect(x + 3 + k, top + 5, x + 20 + k, top + 5, (150, 102, 74))
    rounded(x + 16, HEIGHT - 29, x + 22, HEIGHT - 14, (190, 134, 98))
    return dots_of(p)


def flame(frame):
    """One of the pictures of the burning flame."""
    p, (x, y) = Picture(WIDTH, HEIGHT, None), (233, 102)
    sway, high = ((0, 1), (1.6, 1.05), (0.4, 0.93), (-1.6, 1.02))[frame]
    shape = ((-11, -6), (-13, -18), (-7, -27), (-8, -36), (0, -46), (3, -35), (9, -30), (8, -22), (14, -14), (11, -6),
             (0, -2))
    for size, colour in ((1, (214, 70, 22)), (0.72, (246, 138, 34)), (0.45, (255, 208, 84)), (0.22, (255, 246, 200))):
        p.polygon([(x + a * size - sway * (b * size / 22) ** 2 * (1 if k % 2 else 0.6), y + b * size * high)
                   for k, (a, b) in enumerate(shape)], colour)
    return dots_of(p)


def dots_of(picture):
    """The painted dots of a picture: [(x, y, bytes)]"""
    return [(x, y, dotted(colour, x, y)) for y, row in enumerate(picture.rows) for x, colour in enumerate(row) if colour]


class Glow(dict):
    """Colour -> the same colour with the torch's glow added. Filled in as colours turn up."""
    def __init__(self, extra):
        super().__init__()
        self.extra = extra

    def __missing__(self, colour):
        self[colour] = made = bytes([min(255, a + b) for a, b in zip(colour, self.extra)])
        return made


class Painter:
    def __init__(self, roof=1.0, colour=None, wet=False):
        """roof: how high it is, 1 is a wall's own height. colour: of the stone."""
        self.over = TALL * (roof - 0.5)                      # from the eye up to the roof, as TALL / 2 is down to the floor
        base = colour or (150, 122, 96)
        floor, top = (times(colour, .78), times(colour, .56)) if colour else ((112, 94, 76), (78, 68, 64))
        wall = stone(1, base, 2)
        self.textures = {"rock": wall, "door": door(), "posts": posts(wall), "outside": outside(),
                         "floor": water(2, (86, 134, 138)) if wet else stone(2, floor), "roof": stone(3, top)}
        self.made = {}               # (texture, light, side) -> shades
        self.grounds = {}            # (where in the square, direction) -> floor and roof, column by column
        self.torch = hand_and_torch()
        self.flames = [flame(i) for i in range(4)]
        glows = {}
        self.glow = []
        for y in range(HEIGHT):
            row = []
            for x in range(WIDTH):
                near = math.exp(-(((x - 233) / 46) ** 2 + ((y - 78) / 46) ** 2))
                extra = dotted(times((66, 32, 8), near), x, y)
                row.append(glows.setdefault(extra, Glow(extra)))
            self.glow.append(row)

    def shades(self, name, strength, side=False):
        """[row of the dot pattern][column of it][number in the texture] -> three bytes"""
        key = (name, strength, side)
        if key not in self.made:
            lit = (1, 1, 1) if name == "outside" else times(light(strength), 0.74 if side else 1)
            colours = [[c * k for c, k in zip(colour, lit)] for colour in self.textures[name][0]]
            self.made[key] = [[[dotted(c, x, y) for c in colours] for x in range(4)] for y in range(4)]
        return self.made[key]

    def ground(self, eye_x, eye_y, ahead, right):
        """Floor and roof with no walls, as a list of columns. It is the same in every square, so it is kept."""
        key = tuple(round(v, 4) for v in (eye_x % 1, eye_y % 1, *ahead))
        if key not in self.grounds:
            if len(self.grounds) > 60:
                self.grounds.clear()
            (ax, ay), (rx, ry), rows = ahead, right, []
            for y in range(HEIGHT):
                from_middle = y + 0.5 - HEIGHT / 2
                far = (TALL / 2 if from_middle > 0 else self.over) / abs(from_middle)
                name = "floor" if from_middle > 0 else "roof"
                numbers, shade = self.textures[name][1], self.shades(name, level(far))[y & 3] * (WIDTH // 4)
                u, v = eye_x % 1 + far * (ax - rx * FIELD), eye_y % 1 + far * (ay - ry * FIELD)
                du, dv = 2 * FIELD * far * rx / WIDTH * N, 2 * FIELD * far * ry / WIDTH * N
                u, v = u * N, v * N
                rows.append([s[numbers[(int(v + dv * x) & 63) << 6 | int(u + du * x) & 63]]
                             for x, s in enumerate(shade)])
            self.grounds[key] = list(zip(*rows))
        return self.grounds[key]

    def paint(self, what_is_at, x, y, turn, bob=0, figures=()):
        """The view, as rows of colours. what_is_at(x, y) gives "open", "doorway", or the name of a wall texture.
        bob: how far the torch has dropped, for walking."""
        angle = turn * math.pi / 2
        ax, ay = math.sin(angle), -math.cos(angle)
        rx, ry = -ay, ax
        eye_x, eye_y = x - ax * BACK, y - ay * BACK
        columns, depth = [], []
        for i, ground in enumerate(self.ground(eye_x, eye_y, (ax, ay), (rx, ry))):
            c = (2 * (i + 0.5) / WIDTH - 1) * FIELD
            far, strip = self.column(what_is_at, eye_x, eye_y, ax + rx * c, ay + ry * c, i, ground)
            depth.append(far)
            columns.append(strip)
        rows = [list(row) for row in zip(*columns)]
        visible = []
        for wx, wy, size, picture in figures:
            dx, dy = wx - eye_x, wy - eye_y
            distance = dx * ax + dy * ay
            across = dx * rx + dy * ry
            if .55 < distance < 7 and abs(across) < FIELD * distance + size:
                visible.append((distance, across, size, picture))
        for distance, across, size, picture in sorted(visible, key=lambda item: -item[0]):
            figure(rows, depth, distance, across, size, picture)
        rows = [[g[colour] for g, colour in zip(glow, row)] for glow, row in zip(self.glow, rows)]
        for i, j, colour in self.torch:
            if j + bob < HEIGHT:
                rows[j + bob][i] = colour
        return rows

    def column(self, what_is_at, eye_x, eye_y, dx, dy, i, ground):
        """Follow one line of sight to the first wall, and lay a strip of that wall over the floor and roof."""
        mx, my = math.floor(eye_x), math.floor(eye_y)
        every_x, every_y = abs(1 / dx) if abs(dx) > 1e-9 else 1e9, abs(1 / dy) if abs(dy) > 1e-9 else 1e9
        step_x, step_y = 1 if dx > 0 else -1, 1 if dy > 0 else -1
        next_x = ((mx + 1 - eye_x) if dx > 0 else (eye_x - mx)) * every_x
        next_y = ((my + 1 - eye_y) if dy > 0 else (eye_y - my)) * every_y
        before = "open"
        while True:
            if next_x < next_y:
                far, side = next_x, True
                next_x += every_x
                mx += step_x
            else:
                far, side = next_y, False
                next_y += every_y
                my += step_y
            name = what_is_at(mx, my)
            if name not in ("open", "doorway"):
                break
            before = name
        if name == "rock" and before == "doorway":
            name = "posts"
        far = max(0.05, far)
        wide = 2 * N if name == "rock" else N
        along = int((eye_y + far * dy if side else eye_x + far * dx) * N) % wide
        shade = [four[i & 3] for four in self.shades(name, level(far), side)]
        strip = self.textures[name][1][along::wide]
        high = TALL / far
        foot = (HEIGHT + high) / 2
        top = foot - high
        first, last = max(0, math.ceil(HEIGHT / 2 - self.over / far)), min(HEIGHT, math.ceil(foot))
        each = N / high
        start = -top * each
        if name != "rock" and first < top:                   # bare rock over a door, up to the roof
            edge = min(last, math.ceil(top))
            over = [four[i & 3] for four in self.shades("rock", level(far), side)]
            rock = self.textures["rock"][1][int((eye_y + far * dy if side else eye_x + far * dx) * N) % (2 * N)::2 * N]
            return far, (*ground[:first], *[over[y & 3][rock[int(start + y * each + 64 * N) & 63]] for y in range(first, edge)],
                         *[shade[y & 3][strip[int(start + y * each) & 63]] for y in range(edge, last)], *ground[last:])
        return far, (*ground[:first], *[shade[y & 3][strip[int(start + y * each + 64 * N) & 63]] for y in range(first, last)],
                *ground[last:])

    def flame_on(self, rows, frame, bob=0):
        """The part of the view given by FLAME, with the flame burning in it."""
        left, top, right, bottom = FLAME
        part = [list(row[left:right]) for row in rows[top:bottom]]
        for x, y, colour in self.flames[frame]:
            if left <= x < right and top <= y + bob < bottom:
                part[y + bob - top][x - left] = colour
        return part


def figure(rows, depth, distance, across, size, picture):
    """Project a floor shadow and figure, clipping each column at the first wall."""
    centre = WIDTH / 2 * (1 + across / (FIELD * distance))
    foot = round((HEIGHT + TALL / distance) / 2)
    high = round(TALL * size / distance)
    wide = round(high * len(picture[0]) / len(picture))
    left, top = round(centre - wide / 2), foot - high
    columns = [(x, (x - left) * len(picture[0]) // wide)
               for x in range(max(0, left), min(WIDTH, left + wide)) if distance < depth[x]]
    if not columns:
        return
    tint = plus(times(light(level(distance)), .85), (.16, .16, .16))
    palette = {}
    radius = max(1, round(high * .06))
    for y in range(foot - radius, min(HEIGHT, foot + radius + 1)):
        reach = wide * .42 * math.sqrt(1 - ((y - foot) / radius) ** 2)
        for x, _ in columns:
            if abs(x - centre) < reach:
                rows[y][x] = bytes(channel // 2 for channel in rows[y][x])
    for y in range(max(0, top), min(HEIGHT, foot)):
        source = picture[(y - top) * len(picture) // high]
        for x, u in columns:
            colour = source[u]
            if colour is not None:
                if colour not in palette:
                    palette[colour] = bytes(min(255, round(v * t)) for v, t in zip(colour, tint))
                rows[y][x] = palette[colour]
