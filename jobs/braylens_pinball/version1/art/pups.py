"""Paints the six pups for Braylen's pinball with Pillow. python3 pups.py OUT.png makes a sheet of all six."""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont

W = 1400                     # painted this big, then shrunk for smooth edges
K = W / 1200
OX, OY = 600, 650            # the middle of the head
OUTLINE = (38, 24, 44)


def P(x, y):
    return ((OX + x) * K, (OY + y) * K)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def blank():
    return Image.new("L", (W, W), 0)


def ellipse(x, y, rx, ry, turn=0):
    pts = []
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for i in range(120):
        a = i * math.pi / 60
        u, v = rx * math.cos(a), ry * math.sin(a)
        pts.append(P(x + u * c - v * s, y + u * s + v * c))
    m = blank()
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def curve(points, closed=True, steps=14):
    """A smooth line through the points (Catmull-Rom)."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        if closed:
            p = [points[(i + k) % n] for k in (-1, 0, 1, 2)]
        else:
            p = [points[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2)]
        for j in range(steps):
            t = j / steps
            out.append(tuple(0.5 * (2 * p[1][d] + (p[2][d] - p[0][d]) * t
                       + (2 * p[0][d] - 5 * p[1][d] + 4 * p[2][d] - p[3][d]) * t * t
                       + (3 * p[1][d] - p[0][d] - 3 * p[2][d] + p[3][d]) * t ** 3) for d in (0, 1)))
    if not closed:
        out.append(points[-1])
    return out


def blob(points):
    m = blank()
    ImageDraw.Draw(m).polygon([P(*p) for p in curve(points)], fill=255)
    return m


def poly(points):
    m = blank()
    ImageDraw.Draw(m).polygon([P(*p) for p in points], fill=255)
    return m


def stroke(points, width, smooth=True):
    m = blank()
    d = ImageDraw.Draw(m)
    pts = [P(*p) for p in (curve(points, False) if smooth else points)]
    r = width * K / 2
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=255, width=max(1, int(r * 2)))
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return m


def both(a, b):
    return ImageChops.lighter(a, b)


def inside(a, b):
    return ImageChops.multiply(a, b)


def flip(points):
    return [(-x, y) for x, y in points]


def soft(m, r):
    return m.filter(ImageFilter.GaussianBlur(r * K))


def grow(m, r):
    """The shape made r bigger all round."""
    return soft(m, r).point(lambda v: 0 if v < 8 else min(255, (v - 8) * 12))


def shifted(m, dx, dy):
    return ImageChops.offset(m, int(dx * K), int(dy * K))


class Art:
    def __init__(self):
        self.img = Image.new("RGBA", (W, W), (0, 0, 0, 0))

    def paint(self, mask, color, alpha=1.0):
        if alpha < 1:
            mask = mask.point(lambda v: int(v * alpha))
        layer = Image.new("RGBA", (W, W), tuple(color) + (255,))
        layer.putalpha(mask)
        self.img.alpha_composite(layer)

    def solid(self, mask, color, outline=9, shade=0.45, light=0.4, dark=None, bright=None, depth=45, fur=0, seed=1,
              center=(0, 0), drop=0.0):
        """One rounded shape: drop shadow, outline, colour, shadow at lower right, light at upper left, fur."""
        if drop:
            self.paint(inside(soft(shifted(mask, 8, 22), 16), self.img.getchannel("A")), (20, 8, 40), drop)
        if outline:
            self.paint(grow(mask, outline), OUTLINE)
        self.paint(mask, color)
        dark = dark or mix(color, (70, 25, 80), 0.6)
        bright = bright or mix(color, (255, 250, 235), 0.75)
        away = ImageChops.invert(soft(shifted(mask, -depth * .55, -depth), depth * 0.8))
        self.paint(inside(mask, away), dark, shade)
        if fur:
            self.fur(mask, color, fur, seed, center)
        near = ImageChops.invert(soft(shifted(mask, depth * .4, depth * .7), depth * 0.6))
        self.paint(inside(mask, near), bright, light)

    def fur(self, mask, color, amount, seed, center):
        rng = random.Random(seed)
        for tone, alpha in ((mix(color, (60, 20, 60), 0.5), 0.30), (mix(color, (255, 255, 250), 0.6), 0.38)):
            m = blank()
            d = ImageDraw.Draw(m)
            for _ in range(int(1500 * amount)):
                x, y = rng.uniform(-470, 470), rng.uniform(-470, 470)
                a = math.atan2(y - center[1] + 60, x - center[0]) + rng.uniform(-.35, .35)
                n = rng.uniform(16, 36)
                bend = rng.uniform(-6, 6)
                p = [P(x, y), P(x + math.cos(a) * n / 2 - math.sin(a) * bend, y + math.sin(a) * n / 2 + math.cos(a) * bend),
                     P(x + math.cos(a) * n, y + math.sin(a) * n)]
                d.line(p, fill=255, width=int(3 * K), joint="curve")
            self.paint(inside(soft(m, 0.8), mask), tone, alpha)

    def line(self, points, width, color=OUTLINE, alpha=1.0):
        self.paint(stroke(points, width), color, alpha)


HEAD = [(0, -285), (150, -262), (262, -160), (300, -20), (322, 70), (296, 160), (215, 246), (110, 292), (0, 304)]


def head_points(wide=1.0, tufts=True):
    right = [(x * wide, y) for x, y in HEAD]
    if tufts:                                        # cheek fluff
        right[4:6] = [(318 * wide, 48), (352 * wide, 92), (314 * wide, 108), (334 * wide, 160), (286 * wide, 166)]
    return right + flip(right[1:-1])[::-1]


def eyes(a, iris, y=-22, gap=122, size=1.0, look=(0.0, 0.1), lids=None):
    for side in (-1, 1):
        x = side * gap
        white = ellipse(x, y, 79 * size, 93 * size, side * 5)
        a.paint(grow(white, 8), OUTLINE)
        a.paint(white, (255, 255, 255))
        a.paint(inside(white, soft(ellipse(x, y - 98 * size, 100 * size, 52 * size), 12)), (120, 120, 190), 0.6)
        ix, iy = x - side * 13 + look[0] * 20, y + look[1] * 60
        ring = inside(white, ellipse(ix, iy, 61 * size, 70 * size))
        a.paint(ring, mix(iris, (10, 0, 30), 0.65))
        a.paint(inside(white, ellipse(ix, iy, 53 * size, 62 * size)), iris)
        a.paint(inside(white, soft(ellipse(ix, iy + 34 * size, 36 * size, 25 * size), 8)), mix(iris, (255, 255, 220), 0.65), 0.9)
        a.paint(inside(white, ellipse(ix, iy - 3, 35 * size, 43 * size)), (18, 8, 26))
        a.paint(ellipse(ix - 19 * size, iy - 30 * size, 20 * size, 24 * size), (255, 255, 255))
        a.paint(ellipse(ix + 23 * size, iy + 27 * size, 9 * size, 10 * size), (255, 255, 255), 0.95)
        # upper lid line and little lashes
        a.line([(x - side * 72 * size, y - 48 * size), (x - side * 30 * size, y - 91 * size), (x + side * 32 * size, y - 93 * size),
                (x + side * 80 * size, y - 42 * size)], 12)


def brows(a, color, y=-158, gap=122, tilt=10, width=24):
    for s in (-1, 1):
        a.line([(s * (gap - 42), y + tilt * .2), (s * gap, y - 17), (s * (gap + 44), y + tilt)], width, color)


def muzzle(a, color, nose=(48, 30, 46), wide=1.0, mouth="smile", tongue=True, fur=0.8, seed=4):
    m = both(both(ellipse(-64 * wide, 142, 95 * wide, 76), ellipse(64 * wide, 142, 95 * wide, 76)), ellipse(0, 108, 84 * wide, 72))
    if mouth == "open":
        jaw = blob([(-82, 180), (0, 206), (82, 180), (70, 238), (34, 276), (0, 284), (-34, 276), (-70, 238)])
        a.paint(grow(jaw, 8), OUTLINE)
        a.paint(jaw, (124, 24, 50))
        if tongue:
            t = inside(jaw, ellipse(0, 268, 54, 48))
            a.paint(t, (255, 122, 142))
            a.paint(inside(t, soft(ellipse(-12, 246, 24, 10), 5)), (255, 200, 206), .9)
            a.line([(0, 240), (0, 272)], 5, (214, 74, 104))
    a.paint(inside(soft(shifted(m, 4, 16), 14), a.img.getchannel("A")), (50, 20, 60), 0.35)
    a.solid(m, color, outline=0, shade=0.32, light=0.45, depth=34, fur=fur * .5, seed=seed, center=(0, 110))
    a.line([(0, 116), (0, 168)], 10)
    a.line([(-118 * wide, 160), (-98 * wide, 192), (-50 * wide, 206), (0, 170)], 11)
    a.line([(118 * wide, 160), (98 * wide, 192), (50 * wide, 206), (0, 170)], 11)
    for s in (-1, 1):
        for dx, dy in ((58, 138), (84, 128), (76, 156)):
            a.paint(ellipse(s * dx * wide, dy, 5, 5), mix(color, OUTLINE, 0.55))
    n = blob([(-56, 66), (-30, 50), (0, 47), (30, 50), (56, 66), (50, 96), (20, 121), (0, 127), (-20, 121), (-50, 96)])
    a.solid(n, nose, outline=6, shade=0.5, light=0.25, depth=22)
    a.paint(soft(ellipse(-16, 66, 22, 9, -8), 2), (255, 255, 255), 0.85)


def blush(a, color=(255, 110, 130), alpha=0.42):
    for s in (-1, 1):
        a.paint(inside(soft(ellipse(s * 226, 104, 50, 32), 14), a.img.getchannel("A")), color, alpha)


def floppy(a, color, inner=None, s=1, long=1.0, seed=2, fur=1.0):
    pts = [(150, -262), (238, -285), (330, -222), (392, -84), (404, 60 * long), (368, 168 * long), (312, 186 * long), (268, 110 * long),
           (250, -10), (214, -120)]
    pts = [(x * s, y) for x, y in pts]
    a.solid(blob(pts), color, shade=0.5, light=0.35, fur=fur, seed=seed, center=(200 * s, -300), drop=0.4)


def pointed(a, color, inner, s=1, seed=3, lean=0, tip=None):
    pts = [(88, -232), (150, -372), (236 + lean, -476), (282 + lean, -440), (310, -300), (292, -120), (190, -160)]
    a.solid(blob([(x * s, y) for x, y in pts]), color, fur=1, seed=seed, center=(170 * s, -100))
    if tip:
        area = inside(blob([(x * s, y) for x, y in pts]), soft(ellipse((255 + lean) * s, -470, 100, 110), 14))
        a.paint(area, tip, .9)
    pts = [(146, -232), (186, -344), (244 + lean, -418), (270, -298), (262, -170)]
    a.solid(blob([(x * s, y) for x, y in pts]), inner, outline=0, shade=0.6, light=0.1, depth=50)


def biscuit(a):
    cream = (250, 222, 172)
    a.solid(blob(head_points()), cream, fur=1, seed=11)
    ear = (226, 172, 106)
    floppy(a, ear, s=-1); floppy(a, ear, s=1, seed=5)
    a.paint(inside(soft(ellipse(0, -60, 52, 190), 22), blob(head_points())), (255, 244, 220), 0.75)
    blush(a)
    eyes(a, (128, 74, 34)); brows(a, (196, 136, 76))
    muzzle(a, (255, 246, 226), wide=1.06)
    # baker hat
    puff = [(-176, -262), (-236, -330), (-232, -420), (-158, -470), (-96, -466), (-52, -522), (20, -536), (84, -504), (112, -462), (186, -462),
            (238, -408), (232, -322), (176, -262)]
    a.solid(blob(puff), (252, 252, 255), shade=0.42, dark=(130, 140, 205), drop=.35)
    for p in ([(-110, -270), (-122, -330), (-104, -390)], [(0, -270), (-4, -350), (8, -420)], [(108, -270), (124, -326), (110, -384)]):
        a.line(p, 9, (176, 184, 226), .85)
    band = blob([(-190, -292), (-90, -312), (0, -318), (90, -312), (190, -292), (194, -234), (180, -206), (90, -228), (0, -234), (-90, -228), (-180, -206), (-194, -234)])
    a.solid(band, (222, 34, 52), shade=0.5, light=0.35, depth=26, drop=.4)
    a.line([(-176, -280), (0, -304), (176, -280)], 6, (255, 170, 170), .7)


def jingle(a):
    brown = (156, 92, 48)
    pointed(a, brown, (236, 160, 140), -1); pointed(a, brown, (236, 160, 140), 1, seed=8)
    collar(a)
    a.solid(blob(head_points(.98)), brown, fur=1, seed=12)
    h = blob(head_points(.98))
    tan = (232, 178, 116)
    a.paint(inside(h, soft(both(ellipse(-205, 168, 130, 120), ellipse(205, 168, 130, 120)), 9)), tan, .95)
    a.paint(inside(h, soft(blob([(0, -280), (30, -180), (40, -60), (60, 60), (-60, 60), (-40, -60), (-30, -180)]), 7)), (255, 240, 216), .95)
    for s in (-1, 1):
        a.paint(soft(ellipse(s * 122, -156, 40, 24, s * 12), 3), tan)
    blush(a, (255, 100, 100), .4)
    eyes(a, (72, 148, 66))
    muzzle(a, (255, 236, 206))
    bell(a)


def collar(a):
    c = blob([(-236, 222), (-120, 312), (0, 336), (120, 312), (236, 222), (244, 300), (130, 388), (0, 410), (-130, 388), (-244, 300)])
    a.solid(c, (138, 62, 196), shade=.5, depth=28)
    for x, y in ((-188, 304), (-118, 346), (118, 346), (188, 304)):
        a.solid(ellipse(x, y, 13, 13), (255, 216, 92), outline=4, depth=8)


def bell(a):
    gold = (255, 196, 44)
    b = ellipse(0, 404, 82, 82)
    a.solid(b, gold, shade=.65, light=.7, dark=(170, 84, 10), depth=32, drop=.5)
    a.line([(-78, 396), (0, 412), (78, 396)], 9, (150, 78, 10))
    a.line([(0, 428), (0, 468)], 11, (80, 40, 20))
    a.paint(ellipse(0, 430, 15, 15), (80, 40, 20))
    a.paint(soft(ellipse(-30, 366, 22, 14, -30), 3), (255, 255, 240), .95)
    a.solid(ellipse(0, 322, 24, 18), gold, outline=6, depth=10)


def tinker(a):
    grey = (146, 154, 172)
    pointed(a, grey, (238, 168, 168), -1, seed=21)
    a.solid(blob(head_points(.98)), grey, fur=1.2, seed=13)
    # the folded ear
    a.solid(blob([(106, -270), (196, -330), (292, -300), (372, -196), (392, -86), (350, -44), (286, -82), (236, -142), (170, -196)]),
            mix(grey, (70, 74, 100), .35), fur=1, seed=22, center=(180, -300), drop=.45)
    h = blob(head_points(.98))
    a.paint(inside(h, soft(ellipse(0, 190, 250, 130), 16)), (226, 230, 240), .9)
    a.paint(inside(h, soft(ellipse(0, -90, 36, 160), 14)), (214, 220, 232), .8)
    # fringe
    tuft = poly(curve([(-78, -262), (-70, -300), (-84, -338)], False) + curve([(-84, -338), (-44, -322), (-26, -306)], False)
                + curve([(-26, -306), (-22, -350), (6, -392)], False) + curve([(6, -392), (18, -346), (32, -312)], False)
                + curve([(32, -312), (58, -334), (94, -340)], False) + curve([(94, -340), (76, -300), (80, -258), (46, -206), (12, -226), (-14, -190), (-40, -226)], False))
    a.solid(tuft, (206, 212, 226), outline=8, depth=26, fur=1, seed=23, center=(0, -150))
    blush(a)
    eyes(a, (58, 122, 206), size=.95)
    # round brass glasses
    for s in (-1, 1):
        ring = ImageChops.subtract(ellipse(s * 122, -20, 124, 124), ellipse(s * 122, -20, 102, 102))
        a.paint(inside(ellipse(s * 122, -20, 104, 104), poly([(s * 122 - 90, 60), (s * 122 - 40, 90), (s * 122 + 70, -110), (s * 122 + 20, -130)])), (255, 255, 255), .16)
        a.solid(ring, (238, 176, 58), outline=6, shade=.6, light=.8, dark=(140, 70, 10), depth=14, drop=.35)
        a.solid(stroke([(s * 240, -44), (s * 300, -66)], 20), (238, 176, 58), outline=6, depth=10)
    a.solid(stroke([(-22, -46), (0, -58), (22, -46)], 20), (238, 176, 58), outline=6, depth=10)
    muzzle(a, (240, 242, 248), wide=1.1, mouth="smile", fur=1.4)
    for s in (-1, 1):
        a.line([(s * 92, -176), (s * 128, -190), (s * 172, -172)], 26, (226, 230, 240))


def comet(a):
    black = (58, 60, 84)
    blue = (140, 160, 220)
    for s in (-1, 1):
        a.solid(blob([(s * x, y) for x, y in ((96, -240), (140, -352), (226, -418), (318, -392), (374, -300), (352, -252), (300, -226), (292, -130), (200, -180))]),
                black, bright=blue, dark=(16, 14, 34), fur=.8, seed=31 + s, center=(180 * s, -100))
        a.solid(blob([(s * x, y) for x, y in ((206, -398), (318, -392), (374, -300), (350, -252), (288, -262), (226, -318))]),
                mix(black, (20, 18, 40), .3), bright=blue, outline=6, depth=26, drop=.4)
    # scarf behind and below
    silver = (206, 214, 232)
    tail = blob([(120, 300), (214, 318), (250, 420), (238, 494), (150, 500), (132, 410)])
    a.solid(tail, silver, dark=(86, 96, 150), shade=.6)
    for y in (424, 462):
        a.line([(146, y + 4), (238, y - 6)], 12, (112, 132, 196), .9)
    for x in (156, 180, 204, 228):
        a.line([(x, 494), (x + 2, 520)], 10, (206, 214, 232))
    a.solid(blob([(-262, 206), (-130, 300), (0, 322), (130, 300), (262, 206), (278, 292), (150, 396), (0, 418), (-150, 396), (-278, 292)]),
            silver, dark=(86, 96, 150), shade=.6, depth=36)
    for x, y, t in ((-210, 298, 40), (-110, 356, 22), (0, 374, 0), (110, 356, -22), (210, 298, -40)):
        c, s = math.cos(math.radians(90 + t)), math.sin(math.radians(90 + t))
        a.line([(x - c * 34, y - s * 34), (x + c * 34, y + s * 34)], 10, (150, 164, 210), .8)
    h = blob(head_points(.98))
    a.solid(h, black, bright=blue, dark=(14, 12, 32), fur=1, seed=14, light=.55)
    a.paint(inside(h, soft(both(ellipse(-190, 190, 110, 80), ellipse(190, 190, 110, 80)), 14)), (112, 118, 156), .6)
    star = []
    for i in range(10):
        r = 66 if i % 2 == 0 else 29
        star.append((r * math.sin(i * math.pi / 5), -192 - r * math.cos(i * math.pi / 5)))
    a.paint(soft(poly(star), 20), (200, 220, 255), .8)
    a.solid(grow(poly(star), 5), (255, 255, 255), outline=0, shade=.25, light=0, depth=20)
    blush(a, (255, 100, 160), .38)
    eyes(a, (250, 176, 40), y=-14)
    muzzle(a, (236, 238, 250), nose=(30, 26, 44))


def maple(a):
    rus = (206, 96, 42)
    pointed(a, rus, (250, 206, 186), -1, seed=41, lean=66, tip=(70, 32, 30)); pointed(a, rus, (250, 206, 186), 1, seed=42, lean=66, tip=(70, 32, 30))
    h = blob(head_points(1.04))
    a.solid(h, rus, fur=1.1, seed=15)
    cheeks = None
    for s in (-1, 1):
        c = blob([(s * x, y) for x, y in ((30, 60), (70, -120), (130, -176), (192, -130), (236, 0), (350, 60), (360, 200), (200, 330), (0, 330))])
        cheeks = c if cheeks is None else both(cheeks, c)
    a.paint(inside(h, soft(cheeks, 5)), (255, 250, 244))
    low = inside(inside(h, cheeks), ImageChops.invert(soft(shifted(h, -24, -46), 34)))
    a.paint(low, (150, 120, 180), .5)
    blush(a, (255, 110, 130), .5)
    eyes(a, (64, 176, 222), y=-8)
    muzzle(a, (255, 255, 255))
    teal = (22, 160, 162)
    a.solid(blob([(-222, -186), (-216, -300), (-130, -396), (0, -428), (130, -396), (216, -300), (222, -186), (0, -226)]), teal, shade=.55, depth=50, drop=.3)
    for i, y in enumerate((-284, -336)):
        zig = [(x, y - 54 * (1 - (x / 230) ** 2) + (16 if (j % 2) else -6)) for j, x in enumerate(range(-186 + i * 36, 190 - i * 36, 31))]
        a.paint(inside(stroke(zig, 12, smooth=False), blob([(-214, -186), (-208, -300), (-124, -388), (0, -420), (124, -388), (208, -300), (214, -186), (0, -226)])), (236, 255, 250), .95)
    a.solid(blob([(-246, -236), (-120, -292), (0, -306), (120, -292), (246, -236), (252, -172), (228, -146), (120, -200), (0, -216), (-120, -200), (-228, -146), (-252, -172)]),
            (240, 252, 250), dark=(90, 150, 180), shade=.55, depth=30, drop=.45)
    for x in range(-210, 211, 42):
        y = -268 + (x / 246) ** 2 * 66
        a.line([(x, y - 14), (x * 1.02, y + 46)], 7, (150, 204, 208), .8)
    rng = random.Random(6)
    pom = ellipse(0, -452, 62, 60)
    for i in range(26):
        t = i * math.tau / 26
        pom = both(pom, ellipse(60 * math.cos(t), -452 + 58 * math.sin(t), 15 + rng.random() * 7, 15 + rng.random() * 7))
    a.solid(pom, (255, 255, 255), dark=(120, 150, 200), shade=.55, depth=26, fur=1, center=(0, -420), drop=.4)


def button(a):
    white = (252, 250, 248)
    patch = (150, 92, 52)
    shade = (150, 140, 196)
    h = blob(head_points())
    a.solid(h, white, dark=shade, fur=.8, seed=16)
    a.paint(inside(h, blob([(40, -60), (60, -190), (130, -290), (330, -270), (340, 0), (270, 96), (150, 112), (64, 50)])), patch)
    a.paint(inside(h, blob([(-330, 90), (-236, 110), (-210, 190), (-260, 260), (-350, 220)])), patch)
    a.paint(inside(h, ImageChops.invert(soft(shifted(h, -26, -46), 36))), (70, 40, 100), .3)
    for s, c, d in ((-1, white, shade), (1, patch, None)):
        a.solid(blob([(s * x, y) for x, y in ((126, -274), (214, -344), (318, -318), (392, -214), (414, -96), (376, -36), (310, -62), (256, -126), (190, -196))]),
                c, dark=d, fur=1, seed=50 + s, center=(180 * s, -320), drop=.4)
    blush(a, (255, 110, 140), .5)
    eyes(a, (116, 74, 170))
    muzzle(a, (255, 255, 255), nose=(70, 40, 52))
    # striped bow on one ear
    bx, by = -206, -318
    red = (226, 36, 62)

    def at(pts):
        c, s = math.cos(-.25), math.sin(-.25)
        return [(bx + x * c - y * s, by + x * s + y * c) for x, y in pts]
    for s in (-1, 1):
        tail = blob(at([(s * 8, 20), (s * 44, 44), (s * 100, 130), (s * 60, 124), (s * 36, 156), (s * 4, 60)]))
        a.solid(tail, red, depth=20, drop=.35)
    for s in (-1, 1):
        loop = blob(at([(s * 8, -14), (s * 70, -84), (s * 146, -104), (s * 178, -50), (s * 176, 40), (s * 136, 84), (s * 66, 62), (s * 8, 22)]))
        a.solid(loop, red, shade=0, light=0, drop=.4)
        for k in (46, 96, 146):
            a.paint(inside(loop, stroke(at([(s * k, -130), (s * (k + 16), 0), (s * k, 120)]), 22)), (255, 248, 244))
        a.paint(inside(loop, ImageChops.invert(soft(shifted(loop, -18, -32), 22))), (100, 10, 60), .5)
        a.paint(inside(loop, ImageChops.invert(soft(shifted(loop, 10, 20), 14))), (255, 255, 255), .45)
        a.line(at([(s * 24, 0), (s * 60, -12), (s * 84, -30)]), 7, (130, 10, 44), .8)
    a.solid(blob(at([(-34, -34), (0, -42), (34, -34), (40, 0), (34, 36), (0, 42), (-34, 36), (-40, 0)])), red, depth=20, light=.6, drop=.4)


PUPS = [("Biscuit", biscuit), ("Jingle", jingle), ("Tinker", tinker), ("Comet", comet), ("Maple", maple), ("Button", button)]
BULBS = 16


def base(lit, tint):
    """The round bumper behind a pup: dark rim with bulbs, and a glowing middle."""
    a = Art()
    if lit:
        a.paint(soft(ellipse(0, 0, 490, 490), 24), (255, 196, 90), .85)
    a.solid(ellipse(0, 0, 478, 478), (196, 30, 54), outline=10, shade=.6, depth=40, light=.5)
    a.solid(ellipse(0, 0, 396, 396), (244, 190, 70), outline=0, shade=.6, light=.7, dark=(130, 60, 10), depth=26)
    a.paint(ellipse(0, 0, 378, 378), mix(tint, (10, 10, 50), .55 if not lit else .1))
    a.paint(inside(ellipse(0, 0, 378, 378), soft(ellipse(0, -40, 270, 270), 70)), mix(tint, (255, 255, 255), .35 if not lit else .75), .8)
    for i in range(BULBS):
        t = (i + .5) * math.tau / BULBS
        x, y = 437 * math.cos(t), 437 * math.sin(t)
        if lit:
            a.paint(soft(ellipse(x, y, 52, 52), 14), (255, 240, 150), .9)
        c = (255, 246, 190) if lit else (150, 92, 72)
        a.solid(ellipse(x, y, 27, 27), c, outline=5, depth=12, shade=.5 if not lit else .15, light=.7)
        a.paint(ellipse(x - 8, y - 9, 8, 7), (255, 255, 255), .9)
    return a.img


TINTS = {"Biscuit": (70, 150, 220), "Jingle": (60, 170, 130), "Tinker": (220, 110, 90), "Comet": (130, 110, 230), "Maple": (70, 110, 210), "Button": (50, 170, 180)}


def pup(name):
    a = Art()
    dict(PUPS)[name](a)
    return a.img


def bumper(name, lit, scale=.86):
    b = base(lit, TINTS[name])
    n = int(W * scale)
    p = pup(name).resize((n, n), Image.LANCZOS)
    b.alpha_composite(p, (int(OX * K - OX * K * scale), int(OY * K - OY * K * scale + 22 * K)))
    return b


def sheet(path, cell=480):
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(n, i % 2 == 1) for i, (n, _) in enumerate(PUPS)]
    w, hgt = cell * 3, (cell + 60) * 2
    out = Image.new("RGB", (w, hgt))
    d = ImageDraw.Draw(out)
    for y in range(hgt):
        d.line([(0, y), (w, y)], fill=mix((16, 24, 74), (74, 48, 128), y / hgt))
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
    with ProcessPoolExecutor(3) as pool:
        for i, img in enumerate(pool.map(bumper, *zip(*jobs))):
            x, y = (i % 3) * cell, (i // 3) * (cell + 60)
            img = img.resize((cell, cell), Image.LANCZOS)
            out.paste(img, (x, y + 4), img)
            d.text((x + cell / 2, y + cell + 24), PUPS[i][0], font=font, fill=(255, 244, 214), anchor="mm", stroke_width=4, stroke_fill=(40, 20, 60))
    out.save(path + ".tmp", "PNG")
    import os
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    sheet(sys.argv[1])
