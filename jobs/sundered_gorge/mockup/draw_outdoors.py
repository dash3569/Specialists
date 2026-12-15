"""Draws mockup_outdoors.png: the first sight of the gorge (an idea of the look, not the game).
Uses the same screen, party and style as draw_mockup.py."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw
import draw_mockup as m

W, H, S = m.W, m.H, m.S
random.seed(11)
LAT = [[random.random() for _ in range(64)] for _ in range(64)]
def noise(x, y):
    xi, yi = math.floor(x), math.floor(y); fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = lambda a, b: LAT[b % 64][a % 64]
    return (g(xi, yi) * (1-fx) + g(xi+1, yi) * fx) * (1-fy) + (g(xi, yi+1) * (1-fx) + g(xi+1, yi+1) * fx) * fy
def fbm(x, y): return noise(x, y) * .55 + noise(x * 2.1, y * 2.1) * .3 + noise(x * 4.3, y * 4.3) * .15
def mix(a, b, t): t = max(0, min(1, t)); return tuple(p + (q - p) * t for p, q in zip(a, b))
def times(a, k): return tuple(p * k for p in a)

pic = Image.new("RGB", (W, H)); put = pic.putpixel; get = pic.getpixel
def clampc(c): return tuple(max(0, min(255, round(v))) for v in c)
SUN = (140, 62)
for y in range(H):                                   # evening sky, sun going down behind the gorge
    for x in range(W):
        c = mix((58, 62, 112), (150, 98, 128), y / 42) if y < 42 else mix((150, 98, 128), (250, 176, 104), (y - 42) / 40)
        r = math.hypot(x - SUN[0], (y - SUN[1]) * 1.1); c = m.add(c, m.mul((120, 80, 36), math.exp(-(r / 34) ** 2)))
        cl = fbm(x / 34 + 3, y / 8 + 1)
        if cl > .54: c = mix(c, (255, 190, 140) if y > 30 else (186, 130, 150), (cl - .54) * 4)
        if r < 9: c = (255, 240, 190)
        put((x, y), clampc(c))
for layer, (base, amp, col) in enumerate(((84, 16, (136, 100, 128)), (92, 12, (100, 78, 104)))):   # far hills
    for x in range(W):
        top = base - amp * fbm(x / 26 + layer * 9, 5 + layer)
        for y in range(int(top), H): put((x, y), clampc(mix(col, (190, 130, 118), (y - top) / 60)))

def edge_l(y): return 104 - (y - 22) * .16 + 9 * math.sin(y / 9) * .5 + 12 * (fbm(1, y / 11) - .5)
def edge_r(y): return 170 + (y - 22) * .13 + 12 * (fbm(7, y / 10) - .5)
def top_l(x): return 14 + 10 * fbm(x / 16, 2) + max(0, x - 62) * .42
def top_r(x): return 20 + 10 * fbm(x / 15, 9) + max(0, 206 - x) * .62
for y in range(H):
    for x in range(W):
        left, right = x < edge_l(y) and y > top_l(x), x > edge_r(y) and y > top_r(x)
        if not (left or right): continue
        depth = (edge_l(y) - x) / 100 if left else (x - edge_r(y)) / 100          # nearer towards the edges
        ledge = (y + 6 * fbm(x / 22, 3) - (x * .10 if left else -x * .10)) / 13
        f = ledge % 1; crack = abs(fbm(x / 9, y / 26 + 20) - .5)
        v = .62 + .5 * fbm(x / 7, y / 5) + (.30 if f < .16 else -.26 if f > .88 else 0) - (.34 if crack < .018 else 0)
        rim = math.exp(-((edge_l(y) - x) if left else (x - edge_r(y))) / 7)
        c = times(mix((132, 88, 84), (120, 76, 54), depth * 1.6), v)
        c = m.add(c, m.mul((118, 66, 26), rim * (.9 if f < .5 else .5)))
        if f < .16 and fbm(x / 6, y / 6 + 40) > .53: c = times((98, 116, 58), v)                  # grass on ledges
        put((x, y), clampc(mix(c, (186, 124, 112), .34 * max(0, 1 - depth * 2.6))))

def path_x(y): t = (y - 104) / 64; return 140 + 26 * math.sin(t * 3.6) * (1 - t * .55) + 8 * t
def ground(x): return 104 + 5 * fbm(x / 18, 12) + abs(x - 138) * .075
for y in range(98, H):
    for x in range(W):
        if y < ground(x): continue
        t = (y - 104) / 64; w = 3 + 33 * max(0, t) ** 1.35; n = fbm(x / 5, y / 3 + 30); q = abs(x - path_x(y)) + 5 * (n - .5)
        g = mix((122, 108, 66), (62, 82, 42), t * 1.5); c = times(g, .66 + .62 * n)
        if q < w: c = times(mix((206, 158, 112), (150, 112, 76), t), .78 + .4 * n)
        elif q < w + 2 + 3 * t: c = times(c, .66)
        put((x, y), clampc(c))

d = ImageDraw.Draw(pic)
def cave(x, y, w, h, glow=None):
    for yy in range(y - h - 3, y + 1):
        for xx in range(x - w - 3, x + w + 4):
            e = ((xx - x) / w) ** 2 + (max(0, y - h * .55 - yy) / (h * .5)) ** 2 + .25 * (fbm(xx / 3, yy / 3) - .5)
            if not (0 <= xx < W and 0 <= yy < H): continue
            if e < 1:
                c = (22, 15, 20)
                if glow: c = m.add(c, m.mul(glow, math.exp(-((xx - x) ** 2 + (yy - y + 2) ** 2) / (w * w * .5))))
                put((xx, yy), clampc(c))
            elif e < 1.5: put((xx, yy), clampc(times(get((xx, yy)), 1.22 if yy < y - h * .6 else .72)))
    d.line((x - w - 2, y + 1, x + w + 2, y + 1), fill=(172, 126, 92))
cave(32, 122, 14, 22); cave(76, 101, 7, 11, (170, 84, 24)); cave(46, 72, 8, 12, (170, 84, 24))
cave(238, 118, 13, 22, (190, 92, 26)); cave(198, 92, 6, 10); cave(232, 66, 6, 10)
for k, x in enumerate((24, 27, 38, 41)):             # bones outside the warrens
    d.line((x, 125 + k % 2, x + 3, 124 + k % 2), fill=(222, 210, 184))
# the shrine, high on the right, with its cold light
for yy in range(8, 62):
    for xx in range(176, W):
        a = math.exp(-((xx - 214) ** 2 + (yy - 35) ** 2) / 170); put((xx, yy), clampc(m.add(get((xx, yy)), m.mul((10, 120, 112), a))))
st, sd, sl = (92, 84, 98), (52, 46, 60), (132, 122, 134)
d.polygon([(200, 25), (214, 15), (228, 25)], fill=st); d.line((200, 25, 214, 15), fill=sl); d.rectangle((201, 26, 227, 28), fill=sl)
d.rectangle((203, 29, 225, 46), fill=sd); d.rectangle((210, 32, 218, 46), fill=(12, 40, 44)); d.rectangle((212, 35, 216, 46), fill=(60, 190, 176))
for x in (203, 207, 220, 224): d.rectangle((x, 29, x + 1, 46), fill=st)
d.rectangle((199, 47, 229, 48), fill=sl); d.rectangle((197, 49, 231, 50), fill=st); d.rectangle((213, 20, 215, 22), fill=(130, 240, 220))
# rough stair up to it
for k in range(15): x = 196 - k * .7 + 5 * math.sin(k / 2); d.line((x, 52 + k * 3, x + 5, 52 + k * 3), fill=(176, 136, 112))
# the sealed crack that only opens after the ending
pts = [(87, 50), (84, 56), (87, 62), (83, 69), (86, 76), (83, 84)]
d.line(pts, fill=(16, 10, 18), width=3); d.line([(x + 2, y) for x, y in pts], fill=(150, 104, 120))
# Grenn lookout with a bow, on the ledge
def lookout(x, y):
    art = ["....hhh......", "...hhhhh..b..", "..khsssh..wb.", "...hesehh.w.b", "....sss...w.b", "...ccccc..w..b", "..ccccccssw..b",
           "..sccccc..w..b", "..sccccc..w.b", "...dbbbd..w.b", "...ccccc..wb.", "...cc.cc..b..", "...ss.ss.....", "...ss.ss.....", "..ddd.ddd...."]
    col = dict(h=(64, 78, 52), s=(156, 166, 152), k=(156, 166, 152), e=(255, 224, 80), c=(104, 66, 44), d=(40, 28, 26), b=(206, 150, 84), w=(232, 224, 204))
    cells = {(x - 5 + a, y - len(art) + b): col[ch] for b, row in enumerate(art) for a, ch in enumerate(row) if ch != "."}
    for a, b in cells:
        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (a + da, b + db) not in cells: put((a + da, b + db), (26, 18, 22))
    for q, c in cells.items(): put(q, c)
lookout(61, 74)
def pine(x, y, h):
    d.rectangle((x - 1, y - h * .2, x + 1, y), fill=(52, 34, 28))
    for row in range(int(h * .9)):
        tier = (row % max(4, h * .22)) / max(4, h * .22); w = (row / h) * h * .28 * (.62 + .55 * tier) + 1; yy = int(y - h + row)
        for xx in range(int(x - w), int(x + w) + 1):
            if 0 <= xx < W and 0 <= yy < H:
                c = times((44, 68, 46), .6 + .7 * noise(xx / 1.7, yy / 1.5)); lit = (xx - x) / (w + .1) * (1 if x < 140 else -1)
                put((xx, yy), clampc(m.add(c, (64, 36, 6)) if lit > .55 else times(c, .8 if tier > .8 else 1)))
for x, y, h in ((104, 110, 13), (112, 109, 10), (172, 110, 12), (181, 112, 15), (92, 116, 19), (204, 121, 22), (58, 134, 34), (262, 140, 44), (8, 152, 62)): pine(x, y, h)
# old signpost and grass close by
d.rectangle((206, 118, 209, 154), fill=(40, 26, 20)); d.rectangle((207, 118, 208, 153), fill=(136, 94, 58))
d.polygon([(190, 122), (224, 121), (224, 132), (190, 133), (184, 127)], fill=(40, 26, 20)); d.polygon([(191, 123), (223, 122), (223, 131), (191, 132), (186, 127)], fill=(158, 112, 68)); d.line((192, 127, 222, 126), fill=(128, 88, 54))
sx, sy = 203, 127                                     # a skull somebody painted on it
d.ellipse((sx-4, sy-4, sx+4, sy+2), fill=(226, 214, 190)); d.rectangle((sx-2, sy+1, sx+2, sy+4), fill=(226, 214, 190)); d.rectangle((sx-2, sy-2, sx-1, sy), fill=(40, 26, 20)); d.rectangle((sx+1, sy-2, sx+2, sy), fill=(40, 26, 20)); d.point((sx, sy+3), fill=(40, 26, 20))
for k in range(250):
    x = random.randrange(W); y = random.randrange(138, H)
    if abs(x - path_x(y)) < 3 + 33 * ((y - 104) / 64) ** 1.35 + 5: continue
    h = 2 + (y - 130) * .17 * random.uniform(.6, 1.2); lean = random.uniform(-2, 2)
    d.line((x, y, x + lean, y - h), fill=random.choice(((50, 72, 36), (78, 98, 48), (120, 122, 60), (38, 56, 32))))
for k in range(16):
    x, y = random.choice((random.randrange(20, 84), random.randrange(214, 262))), random.randrange(144, 166); d.rectangle((x, y, x + 1, y + 1), fill=random.choice(((226, 196, 90), (206, 120, 130), (222, 214, 220))))
for x, y in ((122, 34), (131, 30), (150, 40)): d.line((x-3, y-1, x, y+1), fill=(48, 38, 56)); d.line((x, y+1, x+3, y-1), fill=(48, 38, 56))

STEP = 15; shot = Image.new("RGB", (W, H))
for y in range(H):
    for x in range(W): shot.putpixel((x, y), clampc([round((v + m.BAYER[y % 4][x % 4] * STEP) / STEP) * STEP for v in get((x, y))]))

# ------------------------------------------------ the rest of the screen, changed to suit
img, d, X = m.img, m.d, m.X
img.paste(shot.resize((m.VW, m.VH), Image.NEAREST), (16, 16))
d.rectangle((16, 16, 238, 46), fill=(20, 16, 15)); d.text((26, 20), "The Sundered Gorge", font=m.serif, fill=m.GOLD)
m.panel(X, 10, m.CW - 10, 300, (206, 184, 140)); ink, red = (84, 56, 34), (176, 44, 34)
d.text((X + 18, 20), "The Wilds", font=m.big, fill=(80, 52, 30))
river = [(X+110, 60), (X+104, 100), (X+116, 140), (X+102, 190), (X+92, 240), (X+98, 290)]
d.line(river, fill=(96, 130, 150), width=9, joint="curve"); d.line(river, fill=(140, 172, 184), width=4, joint="curve")
road = [(X+46, 236), (X+76, 214), (X+104, 196), (X+140, 182), (X+172, 150), (X+206, 124), (X+226, 106)]
for a, b in zip(road, road[1:]):
    for k in range(4): t = k / 4; px, py = a[0] + (b[0]-a[0]) * t, a[1] + (b[1]-a[1]) * t; d.ellipse((px-2, py-2, px+2, py+2), fill=ink)
d.rectangle((X+30, 232, X+56, 250), fill=(150, 112, 72), outline=ink, width=2)
for k in (30, 39, 48): d.rectangle((X+k, 226, X+k+6, 233), fill=(150, 112, 72), outline=ink)
for k in range(9): tx, ty = X + 142 + (k % 3) * 17 + (k // 3) * 5, 216 + (k // 3) * 14; d.polygon([(tx, ty-13), (tx-7, ty+3), (tx+7, ty+3)], fill=(104, 118, 70), outline=ink)
for k, (hx, hy) in enumerate(((X+206, 92), (X+232, 80), (X+250, 104), (X+214, 70))): d.line([(hx-13, hy+10), (hx, hy-10), (hx+13, hy+10)], fill=ink, width=3)
for k in range(7): rx, ry = X + 34 + (k % 4) * 14, 112 + (k // 4) * 14 + (k % 2) * 4; d.line((rx, ry, rx, ry-9), fill=ink); d.line((rx-3, ry, rx-4, ry-6), fill=ink); d.line((rx+3, ry, rx+4, ry-6), fill=ink)
f = m.font("DejaVuSerif-Bold.ttf", 12)
for s, x, y in (("Thornwatch", 12, 254), ("Blackwater", 122, 186), ("Weeping Wood", 140, 252), ("Marsh", 34, 132), ("The Gorge", 212, 120)): d.text((X + x, y), s, font=f, fill=ink)
ax, ay = X + 228, 104; d.polygon([(ax, ay-10), (ax-7, ay+6), (ax+7, ay+6)], fill=red, outline=(255, 236, 200))
m.panel(X, 308, m.CW - 10, m.VH + 22); d.text((X + 20, 320), "You reach the gorge", font=m.serif, fill=m.GOLD)
for k, s in enumerate(("The hills split open", "ahead. Smoke drifts", "from the caves, and a", "cold green light burns", "high up on the right.")): d.text((X + 20, 350 + k * 20), s, font=m.small, fill=m.TEXT)
d.text((X + 20, 464), "Something is watching", font=m.small, fill=(230, 150, 90)); d.text((X + 20, 484), "from the left ledge.", font=m.small, fill=(230, 150, 90))
img.save(Path(__file__).with_name("mockup_outdoors.png"))
