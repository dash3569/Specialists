"""Paints everything except the pups' faces: python3 scene.py  (writes ../game/assets/big and /small).

The whole picture is 1600 x 900 units. The table is the middle part, x 460 to 1140.
"""
import math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "game"))
import pups
import table as T
from pups import curve, mix

TX = 460
INK = (34, 20, 48)
FONT = "/usr/share/fonts/truetype/ubuntu/Ubuntu[wdth,wght].ttf"
BULB = [(255, 70, 80), (255, 206, 70), (80, 220, 120), (90, 170, 255), (255, 130, 220)]


class Pic:
    def __init__(self, w, h, k, back=(0, 0, 0, 0)):
        self.k, self.img = k, Image.new("RGBA", (round(w * k), round(h * k)), back)

    def _put(self, mask, box, c1, c2=None, alpha=1.0):
        """Colour a mask in (top colour to bottom colour) and lay it on the picture."""
        w, h = mask.size
        if alpha < 1:
            mask = mask.point(lambda v: int(v * alpha))
        if c2 is None:
            layer = Image.new("RGBA", (w, h), tuple(c1) + (255,))
        else:
            g = Image.linear_gradient("L").resize((w, h))
            layer = Image.composite(Image.new("RGB", (w, h), c2), Image.new("RGB", (w, h), c1), g).convert("RGBA")
        layer.putalpha(mask)
        x, y = box
        W, H = self.img.size
        l, t = max(0, -x), max(0, -y)
        r, b = min(w, W - x), min(h, H - y)
        if r > l and b > t:
            self.img.alpha_composite(layer.crop((l, t, r, b)), (x + l, y + t))

    def fill(self, pts, c1, c2=None, alpha=1.0, blur=0, outline=0, ink=INK, clip=None):
        k = self.k
        pad = int((blur * 3 + outline) * k) + 3
        xs, ys = [p[0] * k for p in pts], [p[1] * k for p in pts]
        x0, y0 = int(min(xs)) - pad, int(min(ys)) - pad
        w, h = int(max(xs)) + pad - x0 + 1, int(max(ys)) + pad - y0 + 1
        m = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(m)
        loc = [(x - x0, y - y0) for x, y in zip(xs, ys)]
        if outline:
            o = Image.new("L", (w, h), 0)
            od = ImageDraw.Draw(o)
            od.polygon(loc, fill=255)
            od.line(loc + loc[:2], fill=255, width=max(1, int(outline * 2 * k)), joint="curve")
            self._put(o, (x0, y0), ink)
        d.polygon(loc, fill=255)
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur * k))
        self._put(m, (x0, y0), c1, c2, alpha)

    def line(self, pts, width, color, alpha=1.0, blur=0):
        k = self.k
        r = width * k / 2
        pad = int(r + blur * 3 * k) + 3
        xs, ys = [p[0] * k for p in pts], [p[1] * k for p in pts]
        x0, y0 = int(min(xs)) - pad, int(min(ys)) - pad
        m = Image.new("L", (int(max(xs)) + pad - x0 + 1, int(max(ys)) + pad - y0 + 1), 0)
        d = ImageDraw.Draw(m)
        loc = [(x - x0, y - y0) for x, y in zip(xs, ys)]
        d.line(loc, fill=255, width=max(1, round(2 * r)), joint="curve")
        for x, y in (loc[0], loc[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur * k))
        self._put(m, (x0, y0), color, None, alpha)

    def oval(self, x, y, rx, ry, c1, c2=None, **o):
        self.fill([(x + rx * math.cos(i * math.tau / 60), y + ry * math.sin(i * math.tau / 60)) for i in range(60)], c1, c2, **o)

    def box(self, x, y, w, h, r, c1, c2=None, **o):
        pts = []
        for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
            for i in range(9):
                a = math.radians(a0 + i * 90 / 8)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.fill(pts, c1, c2, **o)

    def glow(self, x, y, r, color, alpha=1.0):
        n = max(2, int(2 * r * self.k))
        m = Image.radial_gradient("L").resize((n, n)).point(lambda v: int(255 * max(0.0, 1 - v / 180) ** 2.2))
        self._put(m, (int((x - r) * self.k), int((y - r) * self.k)), color, None, alpha)

    def ball(self, x, y, r, color, outline=1.2):
        self.oval(x, y, r, r, mix(color, (255, 255, 255), .25), mix(color, (40, 0, 60), .45), outline=outline)
        self.oval(x - r * .3, y - r * .35, r * .3, r * .24, (255, 255, 255), alpha=.9)

    def done(self, over=2):
        w, h = self.img.size
        # shrink with the colour weighted by how solid it is, so edges have no dark fringe
        return self.img.convert("RGBa").resize((round(w / over), round(h / over)), Image.LANCZOS).convert("RGBA")


def bulb(p, x, y, r, color, on=True):
    if on:
        p.glow(x, y, r * 5, color, .75)
        p.oval(x, y, r, r, mix(color, (255, 255, 255), .55), color)
        p.oval(x - r * .25, y - r * .3, r * .35, r * .3, (255, 255, 255))
    else:
        p.oval(x, y, r, r, mix(color, (20, 10, 50), .3), mix(color, (20, 10, 50), .6))


def snow_cap(p, x1, y1, x2, y2, thick, rng, outline=2):
    """Snow lying along a line, with a lumpy lower edge."""
    n = max(3, int(math.hypot(x2 - x1, y2 - y1) / 16))
    top = [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n - thick * (.7 + .25 * math.sin(i * 1.7)) * (0.55 if i in (0, n) else 1)) for i in range(n + 1)]
    low = [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n + (rng.uniform(.15, .8) if i % 2 else .1) * thick) for i in range(n, -1, -1)]
    p.fill(curve(top + low), (255, 255, 255), (186, 204, 246), outline=outline)


def sky(p, rng):
    W, H = p.img.size
    stops = [(0, (8, 12, 48)), (.3, (24, 26, 90)), (.52, (64, 46, 136)), (.68, (126, 84, 172)), (1, (150, 110, 190))]
    d = ImageDraw.Draw(p.img)
    for y in range(H):
        t = y / H
        for (a, c), (b, e) in zip(stops, stops[1:]):
            if a <= t <= b:
                d.line([(0, y), (W, y)], fill=mix(c, e, (t - a) / (b - a)) + (255,))
                break
    for _ in range(330):
        x, y = rng.uniform(0, 1600), rng.uniform(0, 1) ** 1.3 * 500
        r = rng.choice((.6, .8, .8, 1.1, 1.6))
        if r > 1:
            p.glow(x, y, r * 7, (190, 210, 255), .5)
        p.oval(x, y, r, r, (255, 255, 246), alpha=rng.uniform(.5, 1))
    # northern lights: hanging curtains of fine streaks
    small = Image.new("RGBA", (1600, 900), (60, 240, 160, 0))
    for base, height, amp, ph, col, strong in ((250, 210, 46, 0.4, (60, 240, 150), 225), (330, 170, 36, 2.2, (60, 220, 190), 180), (180, 150, 30, 4.0, (130, 230, 130), 150)):
        lay = Image.new("RGBA", (1600, 900), col + (0,))
        ld = ImageDraw.Draw(lay)
        for x in range(0, 1600, 2):
            y = base + amp * math.sin(x / 170 + ph) + amp * .5 * math.sin(x / 67 + ph * 2)
            power = strong * (.55 + .45 * math.sin(x / 110 + ph * 3)) * (.8 + .2 * math.sin(x / 9.0) * math.sin(x / 23.0))
            hh = height * (.75 + .25 * math.sin(x / 53 + ph))
            for j in range(24):
                t = j / 24
                a = power * (1 - t) ** 1.6 * min(1, t * 9 + .15)
                ld.line([(x, y - hh * t), (x, y - hh * (t + 1 / 24))], fill=mix(col, (170, 90, 255), t * .8) + (int(max(0, a)),), width=2)
        small.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    p.img.alpha_composite(small.resize(p.img.size, Image.BICUBIC))


def hill(p, pts, c1, c2, rim=(236, 242, 255)):
    top = curve(pts, False)
    p.fill(top + [(pts[-1][0], 960), (pts[0][0], 960)], c1, c2)
    p.line(top, 3, rim, .8, blur=1)


def mountains(p):
    for pts, c1, c2 in (([(-20, 560), (90, 430), (170, 500), (290, 380), (420, 520), (520, 450), (640, 540), (760, 430), (900, 540), (1010, 440), (1130, 530), (1260, 390), (1390, 500), (1490, 420), (1620, 540)], (116, 112, 190), (150, 120, 196)),):
        p.fill(pts + [(1620, 900), (-20, 900)], c1, c2)
        for i in range(1, len(pts) - 1):
            x, y = pts[i]
            if pts[i - 1][1] > y < pts[i + 1][1]:
                l, r = pts[i - 1], pts[i + 1]
                a = .42
                lx, ly, rx, ry = x + (l[0] - x) * a, y + (l[1] - y) * a, x + (r[0] - x) * a, y + (r[1] - y) * a
                p.fill([(x, y), (rx, ry), (x + (rx - x) * .55, ry - 14), (x + (rx - x) * .2, ry + 8), (x + (lx - x) * .3, ly - 12), (x + (lx - x) * .6, ly + 8), (lx, ly)], (236, 240, 255), (184, 184, 232))


def pine(p, x, y, h, rng, dark=0.0):
    g1, g2 = mix((40, 128, 104), (50, 50, 120), dark), mix((14, 64, 70), (40, 36, 100), dark)
    p.oval(x, y + 2, h * .3, h * .05, (50, 50, 120), alpha=.35, blur=3)
    p.box(x - h * .035, y - h * .12, h * .07, h * .13, 1, (110, 70, 60), (70, 40, 50))
    for i in range(4):
        top, w, hh = y - h * (.40 + .2 * i), h * (.30 - .055 * i), h * .30
        pts = [(x, top - hh * .35), (x + w * .45, top + hh * .25), (x + w, top + hh * .95), (x + w * .5, top + hh * .86), (x, top + hh), (x - w * .5, top + hh * .86), (x - w, top + hh * .95), (x - w * .45, top + hh * .25)]
        p.fill(pts, g1, g2, outline=1.6, ink=mix((16, 34, 60), (50, 44, 110), dark))
        s = mix((250, 252, 255), (150, 150, 220), dark)
        p.fill(curve([(x, top - hh * .36), (x + w * .32, top + hh * .2), (x + w * .26, top + hh * .4), (x + w * .1, top + hh * .2), (x - w * .08, top + hh * .42), (x - w * .22, top + hh * .22), (x - w * .4, top + hh * .4), (x - w * .28, top + hh * .1)]), s, mix(s, (150, 170, 230), .4))


def cottage(p, x, y, w, h, wall, roof, rng, door=True, s=1.0):
    """x is the middle, y the ground."""
    k = w / 130
    p.glow(x, y, w * .95, (255, 190, 90), .35)
    cx = x + w * .26
    p.box(cx - 9 * k, y - h - w * .46, 19 * k, w * .36, 1, (170, 80, 80), (110, 50, 70), outline=2)
    snow_cap(p, cx - 11 * k, y - h - w * .46, cx + 12 * k, y - h - w * .46, 8 * k, rng)
    for i in range(5):
        p.oval(cx + 5 * i * k + 6 * math.sin(i), y - h - w * .56 - i * 15 * k, (6 + i * 3) * k, (5 + i * 2.4) * k, (220, 215, 245), alpha=.32 - i * .05, blur=2)
    peak, over = (x, y - h - w * .5), w * .6
    p.fill([(x - w / 2, y), (x - w / 2, y - h), peak, (x + w / 2, y - h), (x + w / 2, y)], mix(wall, (255, 230, 190), .25), mix(wall, (60, 20, 80), .3), outline=2.4)
    for j in range(1, int(h / (13 * k)) + 1):
        p.line([(x - w / 2 + 2, y - j * 13 * k), (x + w / 2 - 2, y - j * 13 * k)], 1.1, mix(wall, (50, 10, 60), .55), .6)
    ex, ey = over, y - h + w * .1
    for sgn in (-1, 1):
        p.line([peak, (x + sgn * ex, ey)], 12 * k, INK)
        p.line([peak, (x + sgn * ex, ey)], 8 * k, roof)
    # snow on the roof
    th = 15 * k
    n, up, low = 8, [], []
    for i in range(-n, n + 1):
        t = i / n
        yy = peak[1] + abs(t) * (ey - peak[1])
        up.append((x + t * ex * 1.03, yy - th * (1.1 if abs(i) < n else .5)))
        low.append((x + t * ex * 1.03, yy + (th * .42 if i % 2 else -th * .12)))
    p.fill(curve(up + low[::-1]), (255, 255, 255), (190, 206, 248), outline=2.2)
    for i in range(-6, 7):
        t = i / 6.6
        bulb(p, x + t * ex, peak[1] + abs(t) * (ey - peak[1]) + 12 * k, 2.7 * k, BULB[i % 5])

    def window(wx, wy, ww, wh):
        p.glow(wx, wy, ww * 1.9, (255, 200, 90), .7)
        p.box(wx - ww / 2 - 3 * k, wy - wh / 2 - 3 * k, ww + 6 * k, wh + 6 * k, 3 * k, (250, 240, 230), (210, 190, 200), outline=1.6)
        p.box(wx - ww / 2, wy - wh / 2, ww, wh, 2 * k, (255, 246, 170), (255, 176, 66))
        p.line([(wx, wy - wh / 2), (wx, wy + wh / 2)], 2.2 * k, (250, 236, 220))
        p.line([(wx - ww / 2, wy), (wx + ww / 2, wy)], 2.2 * k, (250, 236, 220))
        snow_cap(p, wx - ww / 2 - 4 * k, wy + wh / 2 + 4 * k, wx + ww / 2 + 4 * k, wy + wh / 2 + 4 * k, 5 * k, rng, 1)
    window(x - w * .27, y - h * .56, w * .2, h * .36)
    window(x + w * .27, y - h * .56, w * .2, h * .36)
    p.glow(x, y - h - w * .13, w * .2, (255, 200, 90), .7)
    p.oval(x, y - h - w * .13, w * .085, w * .085, (255, 246, 170), (255, 180, 70), outline=2.5 * k, ink=(250, 240, 230))
    if door:
        dw, dh = w * .2, h * .68
        pts = [(x - dw / 2, y), (x - dw / 2, y - dh * .7)] + [(x - dw / 2 * math.cos(a * math.pi / 10), y - dh * .7 - dh * .3 * math.sin(a * math.pi / 10)) for a in range(11)] + [(x + dw / 2, y)]
        p.fill(pts, (60, 150, 110) if roof[0] > 150 else (206, 50, 60), (24, 80, 80) if roof[0] > 150 else (130, 20, 60), outline=2)
        for i in range(10):
            a = i * math.tau / 10
            p.oval(x + 7.5 * k * math.cos(a), y - dh * .62 + 7.5 * k * math.sin(a), 3.6 * k, 3.6 * k, (70, 180, 90), (20, 100, 60))
        p.oval(x, y - dh * .62 + 8 * k, 3.4 * k, 2.8 * k, (240, 50, 60))
    snow_cap(p, x - w * .62, y + 5 * k, x + w * .62, y + 5 * k, 11 * k, rng, 0)


def star_points(x, y, r, inner=.46, turn=0):
    return [(x + (r if i % 2 == 0 else r * inner) * math.sin(i * math.pi / 5 + turn), y - (r if i % 2 == 0 else r * inner) * math.cos(i * math.pi / 5 + turn)) for i in range(10)]


def big_tree(p, x, y, h, phase, rng):
    p.glow(x, y - h * .5, h * .8, (255, 214, 120), .5)
    p.oval(x, y + 4, h * .42, 14, (40, 34, 100), alpha=.45, blur=5)
    p.box(x - 14, y - 36, 28, 40, 3, (130, 80, 56), (80, 44, 50), outline=2.2)
    tiers = 6
    edges = []
    for i in range(tiers):
        t = i / (tiers - 1)
        low = y - 24 - t * h * .68
        w = h * (.43 - .31 * t)
        top = low - h * (.30 - .07 * t)
        n = 8 - i
        pts = [(x, top)]
        pts += [(x + w * .34, top + (low - top) * .45), (x + w, low - 4)]
        scallop = []
        for j in range(n * 2 + 1):
            u = 1 - j / n
            scallop.append((x + w * u, low + 10 * (1 - u * u) + (0 if j % 2 == 0 else 9)))
        pts += scallop[1:-1] + [(x - w, low - 4), (x - w * .34, top + (low - top) * .45)]
        p.fill(pts, (64, 176, 104), (12, 84, 74), outline=2.4, ink=(10, 40, 52))
        p.fill([(x - w * .05, top + 6), (x - w * .3, top + (low - top) * .5), (x - w * .86, low - 3), (x - w * .45, low - 2)], (150, 232, 150), alpha=.22, blur=4)
        p.fill([(x + w * .1, top + 10), (x + w * .34, top + (low - top) * .5), (x + w * .97, low - 4), (x + w * .5, low + 4)], (4, 30, 70), alpha=.3, blur=4)
        for _ in range(int(60 * (1.2 - t))):                    # needles
            u, v = rng.uniform(-.8, .8), rng.uniform(.35, .95)
            nx, ny = x + u * w * v, top + (low - top) * v
            p.line([(nx, ny), (nx + u * 8, ny + 7)], 1.1, rng.choice(((130, 220, 140), (16, 90, 76))), .55)
        for s in (-1, 1):                                       # snow on the tips
            p.fill(curve([(x + s * w * 1.0, low - 7), (x + s * w * .72, low - 22), (x + s * w * .58, low - 14), (x + s * w * .7, low - 6), (x + s * w * .86, low + 1)]), (255, 255, 255), (190, 210, 250))
        edges.append((low, w))
    n = 0
    for i, (low, w) in enumerate(edges):
        sway = [(x + w * .84 * u, low - 15 + 14 * (1 - u * u)) for u in [j / 10 - 1 for j in range(21)]]
        p.line(sway, 3.6, (150, 90, 20)); p.line(sway, 2.2, (255, 220, 110))
        m = 7 - i if i < 5 else 2
        for j in range(m):
            u = (j + .5) / m * 2 - 1
            bx, by = x + w * .8 * u, low - 12 + 14 * (1 - u * u)
            n += 1
            if (j + i) % 2:
                p.ball(bx, by + 7, 7.2 - i * .5, BULB[(n * 2) % 5])
            else:
                bulb(p, bx, by + 2, 4.2 - i * .2, BULB[n % 5], (n // 2) % 2 == phase)
    sy = y - h * 1.0
    p.glow(x, sy, 75, (255, 236, 130), .95)
    p.fill(star_points(x, sy, 25), (255, 244, 150), (255, 176, 40), outline=2.6, ink=(150, 80, 10))
    p.fill(star_points(x - 2, sy - 2, 13), (255, 255, 225), alpha=.8, blur=1.5)


def present(p, x, y, w, h, c, ribbon):
    p.oval(x, y + 2, w * .62, 6, (40, 34, 100), alpha=.4, blur=3)
    p.box(x - w / 2, y - h, w, h, 3, mix(c, (255, 255, 255), .2), mix(c, (50, 0, 80), .35), outline=2.2)
    p.box(x - w * .55, y - h - 4, w * 1.1, h * .26, 2, mix(c, (255, 255, 255), .35), c, outline=2.2)
    p.box(x - w * .08, y - h - 4, w * .16, h + 4, 0.5, ribbon, mix(ribbon, (80, 0, 60), .3))
    for s in (-1, 1):
        p.fill(curve([(x, y - h - 4), (x + s * w * .16, y - h - 17), (x + s * w * .32, y - h - 15), (x + s * w * .28, y - h - 5)]), mix(ribbon, (255, 255, 255), .25), ribbon, outline=1.8)


def snowman(p, x, y, s):
    p.oval(x, y + 2, 44 * s, 8 * s, (40, 34, 100), alpha=.4, blur=4)
    for dy, r in ((-32, 36), (-84, 27), (-126, 20)):
        p.oval(x, y + dy * s, r * s, r * s * .95, (255, 255, 255), (170, 190, 240), outline=2.4)
    for sx in (-1, 1):
        p.line([(x + sx * 24 * s, y - 90 * s), (x + sx * 56 * s, y - 112 * s)], 4 * s, (90, 54, 50))
        p.oval(x + sx * 7 * s, y - 131 * s, 2.8 * s, 3.4 * s, INK)
        p.oval(x + sx * 12 * s, y - 121 * s, 4 * s, 3 * s, (255, 140, 150), alpha=.6, blur=1)
    p.fill([(x, y - 127 * s), (x + 20 * s, y - 121 * s), (x, y - 120 * s)], (255, 160, 60), (230, 100, 30), outline=1.4)
    p.line(curve([(x - 7 * s, y - 116 * s), (x, y - 113 * s), (x + 7 * s, y - 116 * s)], False), 2 * s, INK)
    p.fill(curve([(x - 22 * s, y - 112 * s), (x, y - 104 * s), (x + 22 * s, y - 112 * s), (x + 22 * s, y - 102 * s), (x, y - 94 * s), (x - 22 * s, y - 102 * s)]), (230, 50, 66), (160, 20, 60), outline=2)
    p.fill([(x + 8 * s, y - 100 * s), (x + 20 * s, y - 102 * s), (x + 22 * s, y - 70 * s), (x + 10 * s, y - 70 * s)], (230, 50, 66), (160, 20, 60), outline=2)
    for dy in (-92, -80, -42):
        p.oval(x - 2 * s, y + dy * s, 3 * s, 3 * s, INK)
    p.box(x - 15 * s, y - 172 * s, 30 * s, 28 * s, 2, (70, 60, 100), (36, 28, 60), outline=2)
    p.box(x - 15 * s, y - 153 * s, 30 * s, 7 * s, 0.5, (230, 50, 66))
    p.box(x - 25 * s, y - 147 * s, 50 * s, 6 * s, 2, (70, 60, 100), (36, 28, 60), outline=2)


def lamp(p, x, y, h):
    p.box(x - 3, y - h, 6, h, 1, (90, 90, 130), (44, 40, 80), outline=1.8)
    p.glow(x, y - h - 14, 70, (255, 214, 120), .8)
    p.fill([(x - 11, y - h), (x - 15, y - h - 26), (x + 15, y - h - 26), (x + 11, y - h)], (255, 250, 200), (255, 190, 80), outline=2.4)
    p.fill([(x - 19, y - h - 26), (x, y - h - 40), (x + 19, y - h - 26)], (90, 90, 130), (50, 44, 90), outline=2)
    snow_cap(p, x - 17, y - h - 32, x + 17, y - h - 32, 7, random.Random(3), 1.5)


def candy(p, path, width, stripe=19, slant=9, outline=2.4, red=(226, 28, 52)):
    """A red and white striped bar along a path."""
    pts, s = [path[0]], [0.0]
    for a, b in zip(path, path[1:]):
        d = math.dist(a, b)
        n = max(1, int(d / 2))
        for i in range(1, n + 1):
            pts.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)); s.append(s[-1] + d / n)
    total = s[-1]

    def at(d):
        d = max(0, min(total, d))
        i = min(len(pts) - 2, max(0, int(d / total * (len(pts) - 1)) - 2))
        while i < len(pts) - 2 and s[i + 1] < d:
            i += 1
        f = 0 if s[i + 1] == s[i] else min(1, (d - s[i]) / (s[i + 1] - s[i]))
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 2)]
        L = math.dist(a, b)
        return pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f, -(b[1] - a[1]) / L, (b[0] - a[0]) / L

    def off(d, o):
        x, y, nx, ny = at(d)
        return x + nx * o, y + ny * o
    smooth = pts[::5] + [pts[-1]]
    p.line(smooth, width + outline * 2, INK)
    p.line(smooth, width, (255, 252, 252))
    d, h = -slant, width / 2
    while d < total:
        a = [off(d + i * stripe / 6, -h) for i in range(7)]
        b = [off(d + slant + i * stripe / 6, h) for i in range(6, -1, -1)]
        if d + slant > 0:
            p.fill(a + b, red)
        d += stripe * 2
    ds = [i * total / 80 for i in range(81)]
    p.line([off(q, h * .55) for q in ds], width * .35, (60, 0, 60), .32, blur=width * .1)
    p.line([off(q, -h * .45) for q in ds], width * .17, (255, 255, 255), .8, blur=width * .04)


def board(p, x, y, w, h, rng):
    p.oval(x, y + h + 10, w * .46, 10, (10, 0, 50), alpha=.4, blur=8)
    p.box(x - w / 2, y, w, h, 16, (255, 220, 110), (196, 110, 30), outline=3)
    p.box(x - w / 2 + 8, y + 8, w - 16, h - 16, 10, (40, 34, 110), (24, 18, 74), outline=1.5, ink=(120, 60, 20))
    n = int(w / 24)
    for i in range(n + 1):
        u = i / n
        bulb(p, x - w / 2 + 14 + (w - 28) * u, y + h - 3, 3.4, BULB[i % 5])
    snow_cap(p, x - w / 2 - 4, y + 3, x + w / 2 + 4, y + 3, 15, rng, 2.4)


def font(size):
    f = ImageFont.truetype(FONT, int(size))
    f.set_variation_by_axes([100, 800])
    return f


def words(p, x, y, text, size, c1, c2, ink=INK, edge=.11, snow=False, glow=None, rim=None, shadow=True):
    """Big shiny lettering with the middle at x, y."""
    k = p.k
    f = font(size * k)
    L, t, r, b = f.getbbox(text)
    e = int(size * edge * k)
    pad = e * 4 + int(size * .3 * k)
    m = Image.new("L", (r - L + pad * 2, b - t + pad * 2), 0)
    ImageDraw.Draw(m).text((pad - L, pad - t), text, font=f, fill=255)
    fat = Image.new("L", m.size, 0)
    ImageDraw.Draw(fat).text((pad - L, pad - t), text, font=f, fill=255, stroke_width=e)
    px, py = int(x * k - m.width / 2), int(y * k - m.height / 2)
    if glow:
        p._put(fat.filter(ImageFilter.GaussianBlur(e * 1.6)), (px, py), glow, None, .8)
    if rim:
        fatter = Image.new("L", m.size, 0)
        ImageDraw.Draw(fatter).text((pad - L, pad - t), text, font=f, fill=255, stroke_width=int(e * 1.7))
        p._put(fatter, (px, py + int(e * .3)), INK)
        fatter = Image.new("L", m.size, 0)
        ImageDraw.Draw(fatter).text((pad - L, pad - t), text, font=f, fill=255, stroke_width=int(e * 1.4))
        p._put(fatter, (px, py), rim)
    if shadow:
        p._put(fat, (px, py + int(e * .7)), ink)
    p._put(fat, (px, py), ink)
    col = Image.composite(Image.new("RGB", m.size, c2), Image.new("RGB", m.size, c1),
                          Image.linear_gradient("L").resize((m.width, b - t)).crop((0, -pad, m.width, b - t + pad)))
    col.putalpha(m)
    p.img.alpha_composite(col.crop((max(0, -px), max(0, -py), m.width, m.height)), (max(0, px), max(0, py)))
    if snow:
        cap = ImageChops.subtract(m, ImageChops.offset(m, 0, int(size * .13 * k)))
        rng = random.Random(len(text))
        cut = Image.new("L", m.size, 0)
        d = ImageDraw.Draw(cut)
        d.rectangle([0, 0, m.width, pad + (b - t) * .42], fill=255)
        cap = ImageChops.multiply(cap, cut)
        g = max(1, int(size * .035 * k))
        cap = cap.filter(ImageFilter.GaussianBlur(g)).point(lambda v: max(0, min(255, (v - 50) * 5)))
        p._put(cap, (px, py - int(size * .02 * k)), (255, 255, 255), (214, 226, 255))
    else:
        shine = ImageChops.subtract(m, ImageChops.offset(m, int(size * .02 * k), int(size * .05 * k)))
        p._put(shine, (px, py), (255, 255, 255), None, .55)


def village(k, table=False):
    """The whole 1600 x 900 view, with the table's walls but not the pups."""
    rng = random.Random(12)
    p = Pic(1600, 900, k)
    sky(p, rng)
    p.glow(1490, 90, 150, (200, 214, 255), .6)
    p.oval(1490, 90, 42, 42, (255, 252, 232), (226, 222, 240))
    for dx, dy, r in ((-12, -8, 9), (14, 10, 12), (8, -18, 5), (-16, 16, 6)):
        p.oval(1490 + dx, 90 + dy, r, r, (206, 204, 230), alpha=.6)
    mountains(p)
    hill(p, [(-20, 590), (140, 548), (330, 596), (520, 552), (700, 590), (900, 556), (1080, 590), (1270, 545), (1440, 590), (1620, 556)], (186, 190, 238), (130, 130, 206))
    for x, y, h in ((30, 592, 90), (84, 580, 70), (455, 590, 80), (530, 575, 74), (1050, 600, 78), (1120, 600, 86), (1185, 585, 70), (1530, 585, 92), (1580, 580, 72), (250, 596, 60), (1400, 596, 66)):
        pine(p, x, y, h, rng, .55)
    for x, y, w, h, wall, roof in ((200, 606, 74, 44, (214, 120, 90), (150, 60, 70)), (360, 612, 66, 42, (120, 150, 200), (190, 60, 70)), (1290, 602, 74, 44, (216, 150, 90), (110, 60, 130)), (1450, 610, 66, 42, (180, 110, 150), (190, 60, 70))):
        cottage(p, x, y, w, h, wall, roof, rng)
    hill(p, [(-20, 668), (160, 640), (380, 672), (600, 640), (800, 668), (1000, 638), (1220, 672), (1430, 636), (1620, 668)], (208, 216, 250), (140, 146, 222))
    for x, y, h in ((36, 712, 150), (452, 716, 130), (1146, 716, 136), (1566, 712, 156)):
        pine(p, x, y, h, rng, .12)
    for x, y, w, h, wall, roof in ((566, 676, 78, 46, (206, 110, 84), (176, 50, 66)), (984, 674, 78, 46, (100, 150, 190), (120, 60, 140)),
                                   (170, 742, 150, 84, (200, 104, 78), (176, 50, 66)), (352, 752, 118, 70, (96, 146, 186), (190, 60, 70)),
                                   (1262, 752, 122, 70, (214, 164, 96), (120, 60, 140)), (1440, 742, 154, 86, (190, 90, 110), (176, 50, 66))):
        if not (table and TX < x < TX + T.WIDTH):
            cottage(p, x, y, w, h, wall, roof, rng)
    hill(p, [(-20, 772), (200, 752), (440, 782), (640, 752), (780, 742), (920, 752), (1140, 782), (1380, 752), (1620, 776)], (232, 238, 255), (136, 142, 220))
    return p


def foreground(p):
    rng = random.Random(5)
    for path in ([(100, 900), (150, 850), (170, 800), (172, 756)], [(1500, 900), (1460, 850), (1442, 800), (1440, 756)]):
        for i, (x, y) in enumerate(curve(path, False, 7)):
            p.oval(x + (9 if i % 2 else -9), y, 7 * (y - 600) / 250, 3.4 * (y - 600) / 250, (130, 140, 214), alpha=.5)
    snowman(p, 300, 862, 1.0)
    present(p, 376, 868, 52, 42, (80, 170, 230), (255, 216, 90))
    present(p, 420, 876, 38, 32, (230, 60, 80), (255, 255, 255))
    lamp(p, 60, 846, 104); lamp(p, 1545, 846, 104)
    present(p, 1180, 872, 56, 46, (90, 190, 110), (240, 60, 70))
    present(p, 1228, 878, 38, 30, (180, 100, 220), (255, 220, 100))
    pine(p, 1330, 866, 150, rng)
    for i in range(140):
        x, y = rng.uniform(0, 1600), rng.uniform(770, 896)
        p.oval(x, y, 1.2, 1.2, (255, 255, 255), alpha=rng.uniform(.4, 1))


def table_walls(p):
    cx, cy, rx, ry = T.ARCH
    arch = [(TX + cx - (rx + 9) * math.cos(i * math.pi / 60), cy - (ry + 9) * math.sin(i * math.pi / 60)) for i in range(61)]
    inside = [(TX + cx - rx * math.cos(i * math.pi / 60), cy - ry * math.sin(i * math.pi / 60)) for i in range(61)]
    p.fill([(TX + T.LEFT, 905)] + inside + [(TX + T.RIGHT, 905)], (10, 10, 60), (20, 16, 80), alpha=.34)
    return [(TX + 9, 910)] + arch + [(TX + T.RIGHT + 9, 910)]


def ramp_shape(ramp, half, a=0.0, b=None, n=70):
    b = ramp.length if b is None else b
    at = [a + (b - a) * i / n for i in range(n + 1)]
    return [ramp.side(q, -half) for q in at] + [ramp.side(q, half) for q in reversed(at)]


RAMP_COLOURS = [((226, 28, 52), (150, 214, 255)), ((24, 150, 84), (190, 200, 255))]


def arrow(p, ramp, q, on, ox, oy):
    x, y, tx, ty = ramp.at(q)
    at = lambda u, v: (x + tx * u - ty * v - ox, y + ty * u + tx * v - oy)
    pts = [at(9, 0), at(-4, 10), at(-1, 0), at(-4, -10)]
    if on:
        p.glow(x - ox, y - oy, 26, (255, 220, 90), .9)
        p.fill(pts, (255, 255, 210), (255, 220, 90), outline=1.4, ink=(160, 80, 10))
    else:
        p.fill(pts, (150, 110, 90), outline=1.2)


def paint_ramp(p, i, ox, oy):
    """A see-through icy slide with candy rails."""
    ramp = T.RAMPS[i]
    red, ice = RAMP_COLOURS[i]
    move = lambda pts: [(x - ox, y - oy) for x, y in pts]
    h = T.RAMP_HALF
    p.fill(move(ramp_shape(ramp, h)), ice, mix(ice, (120, 120, 240), .5), alpha=.36)
    p.fill(move(ramp_shape(ramp, h, 0, 34, 8)), (236, 244, 255), (170, 184, 226), alpha=.85)     # the metal lip
    q = 46
    while q < ramp.length - 6:
        p.line(move([ramp.side(q, -h), ramp.side(q + 5, 0), ramp.side(q, h)]), 1.3, (255, 255, 255), .34)
        q += 18
    p.line(move([ramp.side(q, -h * .5) for q in [ramp.length * j / 90 for j in range(91)]]), 5, (255, 255, 255), .26, blur=1.6)
    for off in (-h - 1, h + 1):
        candy(p, move([ramp.side(ramp.length * j / 110, off) for j in range(111)]), 5.4, 8, 3, 1.5, red)
    for q in (12, 33, 54):
        arrow(p, ramp, q, False, ox, oy)
    for q in (ramp.top, ramp.length * .66, ramp.length * .86):
        for off in (-h - 1, h + 1):
            x, y = ramp.side(q, off)
            p.ball(x - ox, y - oy, 5, (255, 200, 60), 1.4)


def sling(p, i, lit, ox=0.0, oy=0.0):
    a, b, c = [(x - ox, y - oy) for x, y in T.SLINGS[i]]
    mx, my = (a[0] + b[0] * 1.3 + c[0] * .7) / 3, (a[1] + b[1] * 1.15 + c[1] * .85) / 3
    if lit:
        p.line([a, c], 22, (255, 230, 120), .9, blur=7)
    else:
        p.line([(x + 3, y + 8) for x, y in (a, b, c, a)], 12, (6, 0, 40), .45, blur=4)
    p.line([a, b, c, a], 13.5, INK)
    p.fill([a, b, c], (255, 120, 120) if lit else (60, 186, 120), (214, 30, 60) if lit else (14, 96, 84))
    p.line([a, b, c, a], 9, (255, 252, 240) if lit else (240, 244, 255))
    p.line([a, c], 9, (255, 214, 70) if lit else (232, 40, 62))
    p.line([(a[0], a[1] - 2), (c[0], c[1] - 2)], 2, (255, 255, 255), .6)
    for x, y in (a, b, c):
        p.ball(x, y, 5, (255, 200, 60), 1.2)
    p.fill(star_points(mx, my, 12), (255, 250, 190), (255, 196, 60), outline=1.6, ink=(120, 60, 10))


def letter(p, x, y, text, on):
    if on:
        p.glow(x, y, 34, (255, 220, 90), 1)
    p.oval(x, y, 14, 14, (255, 250, 180) if on else (70, 60, 150), (255, 190, 50) if on else (40, 30, 100), outline=2, ink=(255, 220, 120) if not on else (150, 70, 10))
    ImageDraw.Draw(p.img).text((x * p.k, y * p.k), text, font=font(18 * p.k), fill=(170, 20, 50) if on else (170, 170, 230), anchor="mm")


def workshop(p, x, y, on):
    for i in range(10):
        a = i * math.tau / 10 + .31
        bulb(p, x + 24 * math.cos(a), y + 24 * math.sin(a), 3, (255, 214, 80), on)
    if on:
        p.glow(x, y, 44, (255, 200, 80), .7)
    p.oval(x, y, 17, 17, (255, 226, 130), (190, 110, 30), outline=2)
    p.oval(x, y, 12.5, 12.5, (14, 6, 40), (60, 40, 120))


def gift(p, i, ox, oy):
    """A present seen from the front, standing on the line of drop targets."""
    x, y = T.GIFTS[i][0] - ox, T.GIFTS[i][1] - oy
    present(p, x, y + 11, 23, 20, ((232, 44, 70), (60, 160, 236), (160, 84, 226))[i], ((255, 224, 100), (255, 255, 255), (255, 210, 90))[i])


def table_front(p, path):
    rng = random.Random(8)
    g = lambda x: TX + x
    wall, lane, right = T.LANE_WALL, T.LANE_X, T.RIGHT
    # launch lane
    p.fill([(g(wall + 5), 240), (g(right), 215), (g(right), 900), (g(wall + 5), 900)], (60, 60, 160), (26, 20, 90), alpha=.75)
    for y in range(300, 760, 70):
        p.fill([(g(lane), y - 11), (g(lane + 11), y + 5), (g(lane), y), (g(lane - 11), y + 5)], (255, 224, 120), alpha=.75)
    p.box(g(lane - 13), 823, 26, 9, 3, (255, 220, 110), (190, 110, 30), outline=2)
    for i in range(6):
        a, b = (g(lane - 10), 838 + i * 11), (g(lane + 10), 844 + i * 11)
        p.line([a, b], 4.6, INK); p.line([a, b], 2.6, (210, 216, 236))
    # snow banks under the guides
    for (x1, y1, x2, y2), s in zip(T.GUIDES, (1, -1)):
        pts = [(x1, y1), (x2, y2), (x2 + 10 * s, 830), (x2 - 4 * s, 905), (x1, 905)]
        p.fill([(g(x), y) for x, y in pts], (240, 244, 255), (134, 144, 224), outline=2.4)
        for _ in range(26):
            u, v = rng.uniform(.04, .9), rng.uniform(0, 1)
            x, y = x1 + (x2 - x1) * u, y1 + (y2 - y1) * u + 22
            p.oval(g(x), y + (895 - y) * v, 1.4, 1.4, (255, 255, 255), alpha=.9)
        candy(p, [(g(x1), y1), (g(x2), y2)], 18, 14, 8)
    # painted on the table: lanes, workshop, names of things
    for x, y0, _, y1 in T.POSTS:
        p.line([(g(x) + 2, y0 + 6), (g(x) + 2, y1 + 6)], 9, (6, 0, 40), .4, blur=3)
        candy(p, [(g(x), y0), (g(x), y1)], 8, 8, 4, 2)
        p.ball(g(x), y0, 5.5, (255, 200, 60), 1.5)
    for t, x, y in T.LETTERS:
        letter(p, g(x), y, t, False)
    cottage(p, g(T.HOLE[0]), T.HOLE[1] - 17, 46, 19, (214, 104, 80), (176, 50, 66), rng, False)
    workshop(p, g(T.HOLE[0]), T.HOLE[1], False)
    words(p, g(T.HOLE[0]), T.HOLE[1] + 35, "SANTA'S WORKSHOP", 12, (255, 255, 255), (255, 226, 150), edge=.16)
    words(p, g(246), 572, "SLEIGH RIDE", 14, (255, 255, 255), (255, 190, 190), edge=.16)
    words(p, g(406), 552, "ICE SLIDE", 14, (255, 255, 255), (180, 255, 200), edge=.16)
    (x1, y1), (x2, y2) = T.GIFTS[0], T.GIFTS[2]
    p.line([(g(x1 - 13), y1 + 12), (g(x2 + 13), y2 + 12)], 7, INK)
    p.line([(g(x1 - 13), y1 + 12), (g(x2 + 13), y2 + 12)], 4, (90, 80, 170))
    for i in (0, 1):
        sling(p, i, False, -TX, 0)
        shade = ramp_shape(T.RAMPS[i], T.RAMP_HALF + 3, 40)
        p.fill([(g(x + 7), y + 15) for x, y in shade], (6, 0, 40), alpha=.38, blur=5)
    candy(p, [(g(wall), 910), (g(wall), 238)], 10, 13, 6)
    candy(p, path, 18)
    p.ball(g(wall), 236, 8, (255, 200, 60), 2)


def side_signs(p):
    rng = random.Random(9)
    gold = ((255, 250, 190), (255, 190, 60))
    board(p, 230, 196, 310, 132, rng); words(p, 230, 238, "SCORE", 30, *gold)
    board(p, 230, 372, 310, 112, rng); words(p, 230, 411, "HIGH SCORE", 25, *gold)
    board(p, 1370, 196, 310, 132, rng); words(p, 1370, 238, "BALLS", 30, *gold)
    board(p, 1370, 372, 310, 148, rng)
    for i, (a, b) in enumerate((("CTRL", "flippers"), ("SPACE", "launch"), ("P", "pause"), ("M", "sound"))):
        y = 407 + i * 27
        f1 = font(17 * p.k)
        d = ImageDraw.Draw(p.img)
        if i == 0:
            for ax in (1270, 1324):
                p.box(ax - 25, y - 10, 50, 21, 5, (255, 255, 255), (200, 206, 236), outline=1.6)
                d.text((ax * p.k, y * p.k), "CTRL", font=font(14 * p.k), fill=(200, 30, 60), anchor="mm")
        else:
            w = 70 if len(a) > 1 else 28
            p.box(1297 - w / 2, y - 10, w, 21, 5, (255, 255, 255), (200, 206, 236), outline=1.6)
            d.text((1297 * p.k, y * p.k), a, font=font(14 * p.k), fill=(200, 30, 60), anchor="mm")
        d.text((1364 * p.k, y * p.k), b, font=f1, fill=(236, 240, 255), anchor="lm")


def silver_ball(p, x, y, r):
    """A sleigh bell."""
    p.oval(x, y, r, r, (250, 252, 255), (120, 130, 170), outline=r * .13, ink=(30, 26, 60))
    p.oval(x + r * .1, y + r * .25, r * .75, r * .62, (70, 80, 130), alpha=.28, blur=r * .12)
    p.line([(x - r * .92, y + r * .08), (x, y + r * .26), (x + r * .92, y + r * .08)], r * .13, (70, 76, 120), .9)
    p.line([(x, y + r * .42), (x, y + r * .78)], r * .16, (40, 40, 80))
    p.oval(x, y + r * .42, r * .16, r * .16, (40, 40, 80))
    p.oval(x - r * .34, y - r * .42, r * .32, r * .22, (255, 255, 255))
    p.oval(x + r * .42, y - r * .3, r * .1, r * .1, (255, 255, 255), alpha=.8)


def flipper(k, side, angle):
    size = 220
    p = Pic(size, size, k)
    c = size / 2
    s = 1 if side == 0 else -1
    L = T.FLIPPER_LEN
    ca, sa = math.cos(angle) * s, math.sin(angle)
    at = lambda u, v: (c + u * ca - v * sa * s, c + u * sa + v * ca * s)

    def shape(r1, r2):
        return [at(-r1 * math.sin(a), -r1 * math.cos(a)) for a in [math.pi - i * math.pi / 14 for i in range(15)]] + \
               [at(L + r2 * math.sin(a), -r2 * math.cos(a)) for a in [i * math.pi / 14 for i in range(15)]]
    p.fill([(x + 2, y + 7) for x, y in shape(12, 9)], (10, 0, 50), alpha=.4, blur=3)
    p.fill(shape(12.5, 9), (255, 80, 90), (190, 10, 50), outline=2.4)
    p.fill([at(24, -7.6), at(84, -6), at(84, 1), at(24, 2)], (255, 255, 255), alpha=.95)
    p.line([at(6, -7), at(86, -5.5)], 2.4, (255, 255, 255), .65, blur=.6)
    p.oval(c, c, 7.5, 7.5, (255, 232, 140), (210, 130, 30), outline=1.8)
    p.oval(c - 2, c - 2.4, 2, 1.8, (255, 255, 255))
    return p


def title(k):
    p = village(k)
    foreground(p)
    W, H = p.img.size
    words(p, 800, 92, "Braylen's", 96, (255, 120, 120), (206, 14, 46), ink=(90, 4, 40), edge=.07, snow=True, rim=(255, 250, 250), glow=(255, 180, 120))
    words(p, 800, 214, "North Pole Pinball", 112, (255, 246, 160), (255, 160, 30), ink=(140, 50, 10), edge=.07, snow=True, rim=(255, 250, 250), glow=(255, 180, 120))
    spots = [(175 + i * 250, 440 + (18 if i % 2 else 0)) for i in range(6)]
    for (n, _), (x, y) in zip(pups.PUPS, spots):
        words(p, x, y + 136, n, 30, (255, 255, 255), (255, 232, 180), edge=.13)
    words(p, 800, 686, "Merry Christmas, Braylen!", 66, (255, 255, 255), (190, 226, 255), ink=(30, 50, 140), edge=.1, glow=(60, 60, 170))
    words(p, 800, 752, "Love, Pappy", 44, (255, 190, 200), (255, 110, 130), ink=(110, 10, 50), edge=.11)
    return p, spots


def paste(pic, im, x, y):
    """Lay a finished (already big) picture with its middle at x, y units."""
    pic.img.alpha_composite(im, (int(x * pic.k - im.width / 2), int(y * pic.k - im.height / 2)))


def bumpers():
    """Each pup painted once, lights off and on, trimmed to a square round the rim's middle."""
    out = {}
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(n, lit) for n, _ in pups.PUPS for lit in (False, True)]
    with ProcessPoolExecutor(3) as pool:
        for job, im in zip(jobs, pool.map(pups.bumper, *zip(*jobs))):
            cx, cy, r = pups.OX * pups.K, pups.OY * pups.K, int(545 * pups.K)
            out[job] = im.crop((int(cx) - r, int(cy) - r, int(cx) + r, int(cy) + r))
    return out


def sized(im, units, k):
    """Shrink a bumper so that its rim's radius is `units`."""
    n = round(2 * 545 / 488 * units * k)
    return im.convert("RGBa").resize((n, n), Image.LANCZOS).convert("RGBA")


def main(folder, s, faces):
    folder.mkdir(parents=True, exist_ok=True)
    k = s * 2

    def save(im, name, solid=False):
        (im.convert("RGB") if solid else im).save(folder / f"{name}.png", optimize=True)
    p, spots = title(k)
    for (n, _), (x, y) in zip(pups.PUPS, spots):
        paste(p, sized(faces[n, False], 112, k), x, y)
    plain = p.done()
    save(plain, "title", True)
    for i, ((n, _), (x, y)) in enumerate(zip(pups.PUPS, spots)):
        paste(p, sized(faces[n, True], 112, k), x, y)
    lit = p.done()
    for i, (x, y) in enumerate(spots):
        save(lit.crop(tuple(round(v * s) for v in (x - 124, y - 124, x + 124, y + 124))), f"title_lit_{i}", True)

    for phase in (0, 1):
        p = village(k, True)
        big_tree(p, TX + T.MIDDLE, 722, 182, phase, random.Random(2))
        for x, y, w, h, c, r in ((730, 734, 32, 26, (230, 60, 80), (255, 226, 110)), (756, 742, 24, 19, (90, 180, 240), (255, 255, 255)), (822, 734, 34, 27, (150, 90, 220), (255, 220, 100))):
            present(p, x, y, w, h, c, r)
        foreground(p)
        path = table_walls(p)
        table_front(p, path)
        for n, x, y in T.PUPS:
            p.oval(TX + x + 3, y + 8, T.PUP_R + 3, T.PUP_R + 3, (4, 0, 40), alpha=.5, blur=5)
            words(p, TX + x, y + T.PUP_R + 13, n, 14, (255, 255, 255), (255, 230, 180), edge=.17)
        side_signs(p)
        im = p.done()
        full = im.crop((round(TX * s), 0, round(TX * s) + round(T.WIDTH * s), round(900 * s)))
        if phase == 0:
            save(full, "table", True)
            save(im.crop((0, 0, round(TX * s), round(900 * s))), "left", True)
            save(im.crop((round(TX * s) + round(T.WIDTH * s), 0, im.width, round(900 * s))), "right", True)
        else:
            save(full.crop(tuple(round(v * s) for v in (210, 490, 422, 750))), "tree_b", True)
    for i, (n, _) in enumerate(pups.PUPS):
        for lit in (False, True):
            save(sized(faces[n, lit], T.PUP_R, s), f"pup{i}_{'on' if lit else 'off'}")
            save(sized(faces[n, lit], T.PUP_R * 1.14, s), f"pup{i}_{'on' if lit else 'off'}_big")
    for i, ramp in enumerate(T.RAMPS):
        x0, y0, x1, y1 = ramp.box()
        p = Pic(x1 - x0, y1 - y0, k); paint_ramp(p, i, x0, y0); save(p.done(), f"ramp{i}")
        x, y, _, _ = ramp.at(33)
        p = Pic(90, 110, k)
        for q in (12, 33, 54):
            arrow(p, ramp, q, True, x - 45, y - 55)
        save(p.done(), f"arrows{i}")
        (ax, ay), _, (cx, cy) = T.SLINGS[i]
        p = Pic(140, 200, k); sling(p, i, True, (ax + cx) / 2 - 70, (ay + cy) / 2 - 100); save(p.done(), f"sling{i}")
    for i, (t, x, y) in enumerate(T.LETTERS):
        p = Pic(70, 70, k); letter(p, 35, 35, t, True); save(p.done(), f"letter{i}")
        p = Pic(50, 56, k); gift(p, i, T.GIFTS[i][0] - 25, T.GIFTS[i][1] - 30); save(p.done(), f"gift{i}")
    for side in (0, 1):                       # the spinner, from flat on to nearly edge on
        for j in range(6):
            h = 12 * (1 - j / 5.4)
            p = Pic(64, 36, k)
            c = ((255, 90, 100), (190, 14, 50)) if side == 0 else ((255, 236, 140), (240, 160, 40))
            p.fill([(10, 22 + h), (58, 22 + h), (58, 24 - h), (10, 24 - h)], (6, 0, 40), alpha=.35, blur=2)
            p.box(8, 18 - h, 48, 2 * h, min(4, h * .9), *c, outline=2)
            if h > 3:
                p.fill([(x, 18 + (y - 18) * h / 12) for x, y in star_points(32, 18, 9)], (255, 250, 200) if side == 0 else (230, 40, 70), outline=1)
                for x in (16, 48):
                    p.oval(x, 18, 2.6, 2.6 * h / 12, (255, 255, 255))
            for x in (5, 59):
                p.ball(x, 18, 4.5, (255, 200, 60), 1.4)
            save(p.done(), f"spin{side}_{j}")
    p = Pic(96, 96, k); workshop(p, 48, 48, True); save(p.done(), "hole")
    p = Pic(26, 26, k); silver_ball(p, 13, 13, 10); save(p.done(), "ball")
    p = Pic(56, 56, k); silver_ball(p, 28, 28, 23); save(p.done(), "bell")
    p = Pic(40, 40, k); p.oval(20, 20, 10, 9, (0, 0, 30), alpha=.5, blur=3); save(p.done(), "shadow")
    for side in (0, 1):
        for i in range(9):
            im = flipper(k, side, T.REST + (T.RAISED - T.REST) * i / 8).done()
            save(im, f"flip{side}_{i}")
    for i, r in enumerate((1.6, 2.4, 3.4)):
        p = Pic(14, 14, k); p.oval(7, 7, r, r, (255, 255, 255), alpha=.9, blur=.6); save(p.done(), f"flake{i}")
    for i, c in enumerate(((255, 226, 90), (255, 255, 255), (255, 140, 190))):
        for j, r in enumerate((6, 10)):
            p = Pic(30, 30, k); p.glow(15, 15, 15, c, .6); p.fill(star_points(15, 15, r, turn=i * .3), mix(c, (255, 255, 255), .4), c, outline=1.4); save(p.done(), f"star{i}_{j}")
    for i, c in enumerate(BULB):
        for j, r in enumerate((7, 11)):
            p = Pic(24, 24, k); p.glow(12, 12, r, c, 1); p.oval(12, 12, r * .24, r * .24, (255, 255, 255)); save(p.done(), f"spark{i}_{j}")
    gold, ice, rose = ((255, 250, 190), (255, 176, 40)), ((255, 255, 255), (170, 216, 255)), ((255, 210, 210), (255, 90, 110))
    for name, text, size, (a, b) in (("msg_launch", "PRESS SPACE TO LAUNCH", 35, gold), ("msg_great1", "GREAT JOB,", 76, gold), ("msg_great2", "BRAYLEN!", 92, gold),
                                     ("msg_lost", "BALL LOST", 70, ice), ("msg_over", "GAME OVER", 80, rose), ("msg_paused", "PAUSED", 80, ice),
                                     ("msg_space", "Press SPACE to play", 46, gold)):
        p = Pic(740 if size < 93 else 600, size * 2, k); words(p, p.img.width / k / 2, size, text, size, a, b, edge=.1, glow=(20, 10, 70), rim=(120, 20, 60) if size > 60 else None)
        im = p.done(); save(im.crop(im.getbbox()), name)


if __name__ == "__main__":
    faces = bumpers()
    out = Path(__file__).resolve().parent.parent / "game" / "assets"
    main(out / "big", 1.2, faces)
    if "quick" not in sys.argv:
        main(out / "small", 0.8, faces)
