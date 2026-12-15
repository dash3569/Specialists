"""Draws mockup.png: an idea of how the game should look (not the game itself)."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

random.seed(7)
def mul(a, *bs):
    for b in bs: a = [p * q for p, q in zip(a, b if isinstance(b, (list, tuple)) else (b,) * 3)]
    return a
def add(a, b): return [p + q for p, q in zip(a, b if isinstance(b, (list, tuple)) else (b,) * 3)]
W, H, S = 272, 168, 3                      # first-person view in fat pixels, and how big each one is
GRID = ["###########",
        "#....#....#",
        "#.##...##.#",
        "#.##.#.##.#",
        "###..#..###",
        "#D...#....#",
        "####.#.####",
        "####.#.####",
        "####.######",
        "###########"]
PX, PY, ANG = 4.5, 8.35, -math.pi / 2


def stone(seed, base):
    r = random.Random(seed); n = 64
    t = [[None] * n for _ in range(n)]
    pts = [(r.randrange(n), r.randrange(n), r.uniform(.72, 1.12)) for _ in range(26)]
    for y in range(n):
        for x in range(n):
            d = sorted((math.hypot(min(abs(x-a), n-abs(x-a)), 1.35*(y-b)), s, a, b) for a, b, s in pts)
            edge = d[1][0] - d[0][0]
            v = d[0][1] * (0.38 if edge < 1.3 else 0.8 if edge < 2.6 else 1)
            v *= 1.13 if (y - d[0][3]) < -2 and edge >= 1.3 else 1
            t[y][x] = mul(base, v * r.uniform(.92, 1.06))
    return t

WALL = stone(1, (150, 122, 96)); FLOOR = stone(2, (112, 94, 76)); CEIL = stone(3, (78, 68, 64))
DOOR = [[None] * 64 for _ in range(64)]
for x in range(64):
    shade = 0.45 if x % 11 == 0 else random.uniform(.85, 1.08)
    for y in range(64):
        c = mul((128, 82, 44), shade)
        if 12 <= y < 17 or 46 <= y < 51: c = (92, 94, 104)
        if 30 <= y < 36 and 50 <= x < 55: c = (190, 160, 80)
        if y < 3 or x < 3 or x > 60: c = (60, 44, 32)
        DOOR[y][x] = c

BAYER = [[v / 16 - .47 for v in row] for row in ([0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5])]
def light(d):                              # torchlight: warm and bright close by, then dark
    return add(mul((1.32, 1.02, .70), min(1.25, 1.5 / (1 + .16 * d * d))), (.018, .022, .05))

view = [[None] * W for _ in range(H)]; depth = [0] * W; FOV = .62; horizon = H * .5; glow = []
dx, dy = math.cos(ANG), math.sin(ANG); plx, ply = -dy * FOV, dx * FOV
for x in range(W):
    c = 2 * x / W - 1; rx, ry = dx + plx * c, dy + ply * c
    mx, my = int(PX), int(PY); ex, ey = abs(1 / rx) if rx else 1e9, abs(1 / ry) if ry else 1e9
    sx, sy = (1 if rx > 0 else -1), (1 if ry > 0 else -1)
    tx = ((mx + 1 - PX) if rx > 0 else (PX - mx)) * ex; ty = ((my + 1 - PY) if ry > 0 else (PY - my)) * ey
    while True:
        if tx < ty: tx += ex; mx += sx; side = 0
        else: ty += ey; my += sy; side = 1
        if GRID[my][mx] in "#D": break
    d = max(.05, (tx - ex) if side == 0 else (ty - ey)); depth[x] = d
    u = (PY + d * ry if side == 0 else PX + d * rx) % 1; tex = DOOR if GRID[my][mx] == "D" else WALL
    h = H * .92 / d; top = horizon - h / 2
    for y in range(H):
        if top <= y < top + h:
            view[y][x] = mul(tex[int((y - top) / h * 64) % 64][int(u * 64) % 64], light(d), .74 if side == 0 else 1)
        else:
            q = H * .92 / 2 / max(.5, abs(y + .5 - horizon)); fx, fy = PX + q * rx, PY + q * ry
            view[y][x] = mul((FLOOR if y > horizon else CEIL)[int(fy * 64) % 64][int(fx * 64) % 64], light(q))


def gnawer(weapon):
    """Rat-folk, drawn small: hunched, big ears, red eyes, long tail."""
    im = Image.new("RGBA", (60, 66)); g = ImageDraw.Draw(im)
    fur, dk, lt, pink, out = (128, 98, 74), (88, 64, 50), (164, 130, 98), (206, 140, 128), (28, 20, 20)
    g.arc((34, 40, 58, 66), 250, 110, fill=pink, width=2)
    g.ellipse((17, 54, 28, 64), fill=out); g.ellipse((32, 54, 43, 64), fill=out)
    g.ellipse((18, 54, 27, 62), fill=dk); g.ellipse((33, 54, 42, 62), fill=dk)
    g.ellipse((13, 27, 47, 60), fill=out); g.ellipse((15, 29, 45, 58), fill=fur)
    g.polygon([(16, 36), (44, 36), (42, 54), (18, 54)], fill=(98, 74, 44)); g.polygon([(18, 37), (30, 37), (28, 53), (20, 53)], fill=(124, 94, 56))
    g.rectangle((16, 49, 44, 51), fill=(52, 38, 28)); g.rectangle((28, 48, 32, 52), fill=(200, 170, 80))
    for ex in (10, 38): g.ellipse((ex, 4, ex + 12, 18), fill=out); g.ellipse((ex + 1, 5, ex + 11, 17), fill=fur); g.ellipse((ex + 3, 7, ex + 9, 15), fill=pink)
    g.ellipse((14, 10, 46, 36), fill=out); g.ellipse((16, 12, 44, 34), fill=fur); g.ellipse((19, 13, 35, 24), fill=lt)
    g.ellipse((23, 22, 37, 38), fill=out); g.ellipse((24, 22, 36, 36), fill=lt); g.ellipse((28, 25, 32, 29), fill=(50, 26, 30))
    g.rectangle((28, 33, 29, 37), fill=(245, 240, 215)); g.rectangle((31, 33, 32, 37), fill=(245, 240, 215))
    for ex in (19, 35): g.ellipse((ex, 17, ex + 6, 23), fill=out); g.rectangle((ex + 2, 19, ex + 4, 21), fill=(255, 70, 40)); g.point((ex + 2, 19), fill=(255, 220, 160))
    for a in (20, 23): g.line((24, a + 8, 14, a + 5), fill=(200, 190, 170)); g.line((36, a + 8, 46, a + 5), fill=(200, 190, 170))
    g.line((16, 38, 9, 46), fill=out, width=6); g.line((16, 38, 9, 46), fill=fur, width=4)
    g.line((44, 38, 51, 44), fill=out, width=6); g.line((44, 38, 51, 44), fill=fur, width=4)
    if weapon == "spear":
        g.line((8, 62, 8, 14), fill=(110, 76, 44), width=2); g.polygon([(5, 15), (8, 4), (12, 15)], fill=(190, 196, 206))
    else:
        g.polygon([(50, 44), (53, 43), (57, 26), (53, 28)], fill=(196, 202, 212)); g.line((48, 44, 55, 46), fill=(160, 120, 60), width=2)
    return im

def sprite(a, wx, wy, size):
    rx, ry = wx - PX, wy - PY; inv = 1 / (plx * dy - dx * ply)
    tx, d = inv * (dy * rx - dx * ry), inv * (-ply * rx + plx * ry)
    cx = W / 2 * (1 + tx / d); h = H * .92 / d * size; aw, ah = a.size; w = h * aw / ah; foot = horizon + H * .46 / d
    for x in range(W):                     # soft shadow, then the figure
        for y in range(int(foot - h * .07), min(H, int(foot + h * .06))):
            if ((x - cx) / (w * .42)) ** 2 + ((y - foot) / (h * .06)) ** 2 < 1 and d < depth[x]: view[y][x] = mul(view[y][x], .45)
    for x in range(max(0, int(cx - w / 2)), min(W, int(cx + w / 2))):
        if d < depth[x]:
            for y in range(max(0, int(foot - h)), min(H, int(foot))):
                p = a.getpixel((max(0, min(aw - 1, int((x - cx + w / 2) / w * aw))), max(0, min(ah - 1, int((y - foot + h) / h * ah)))))
                if p[3] > 0: view[y][x] = mul(p[:3], add(mul(light(d), .85), .16))

sprite(gnawer("spear"), 4.74, 5.35, .60); sprite(gnawer("knife"), 4.24, 5.9, .58)

def hand_torch():
    im = Image.new("RGBA", (W, H)); g = ImageDraw.Draw(im); x, y = 232, 108
    g.polygon([(x-5, y), (x+7, y-2), (x+20, H), (x+4, H)], fill=(44, 28, 18)); g.polygon([(x-3, y), (x+5, y-1), (x+17, H), (x+7, H)], fill=(126, 82, 44))
    g.polygon([(x-7, y-9), (x+9, y-11), (x+9, y+3), (x-5, y+5)], fill=(70, 52, 40))
    for r, col in ((1, (214, 70, 22)), (.72, (246, 138, 34)), (.45, (255, 208, 84)), (.22, (255, 246, 200))):
        pts = [(-11, -6), (-13, -18), (-7, -27), (-8, -36), (0, -46), (3, -35), (9, -30), (8, -22), (14, -14), (11, -6), (0, -2)]
        g.polygon([(x + 1 + a * r, y - 6 + b * r) for a, b in pts], fill=col)
    g.polygon([(x+10, H), (x+14, H-12), (x+40, H-2), (x+40, H)], fill=(60, 64, 76))
    g.rounded_rectangle((x+1, H-27, x+24, H-3), 6, fill=(44, 26, 20))
    for k in range(4):
        g.rounded_rectangle((x+2+k, H-26+k*6, x+21+k, H-21+k*6), 2, fill=(206, 152, 112)); g.line((x+4+k, H-26+k*6, x+17+k, H-26+k*6), fill=(236, 188, 144))
    g.rounded_rectangle((x+16, H-29, x+22, H-14), 3, fill=(190, 134, 98))
    return im
torch, STEP = hand_torch(), 17
shot = Image.new("RGB", (W, H))
for y in range(H):
    for x in range(W):
        halo = math.exp(-(((x - 233) / 46) ** 2 + ((y - 78) / 46) ** 2))
        p = torch.getpixel((x, y)); c = p[:3] if p[3] else add(view[y][x], (66 * halo, 32 * halo, 8 * halo))
        shot.putpixel((x, y), tuple(max(0, min(255, round((v + BAYER[y % 4][x % 4] * STEP) / STEP) * STEP)) for v in c))

# ------------------------------------------------------------- the whole screen
F = "/usr/share/fonts/truetype/dejavu/"
def font(n, size): return ImageFont.truetype(F + n, size)
serif, mono, small, big = font("DejaVuSerif-Bold.ttf", 17), font("DejaVuSansMono-Bold.ttf", 15), font("DejaVuSansMono.ttf", 14), font("DejaVuSerif-Bold.ttf", 22)
VW, VH = W * S, H * S; CW, CH = VW + 340, VH + 246
img = Image.new("RGB", (CW, CH), (30, 25, 24)); d = ImageDraw.Draw(img)
GOLD, TEXT, DIM, RED, GREEN, BLUE = (222, 182, 96), (232, 222, 204), (160, 148, 132), (206, 66, 52), (94, 170, 84), (92, 140, 214)
def panel(x0, y0, x1, y1, fill=(44, 37, 34)):
    d.rectangle((x0, y0, x1, y1), fill=(14, 11, 11)); d.rectangle((x0+2, y0+2, x1-2, y1-2), fill=(120, 94, 58)); d.rectangle((x0+4, y0+4, x1-4, y1-4), fill=(14, 11, 11)); d.rectangle((x0+6, y0+6, x1-6, y1-6), fill=fill)
panel(10, 10, VW + 22, VH + 22); img.paste(shot.resize((VW, VH), Image.NEAREST), (16, 16))
d.rectangle((16, 16, 16 + 222, 46), fill=(20, 16, 15)); d.text((26, 20), "The Gnawer Warrens", font=serif, fill=GOLD)
# map
X = VW + 32; panel(X, 10, CW - 10, 300, (206, 184, 140)); d.text((X + 18, 20), "Map", font=big, fill=(80, 52, 30)); q = 24; ox, oy = X + 22, 52
seen = {(4, y) for y in range(2, 9)} | {(3, 4), (3, 5), (2, 5), (1, 5), (5, 2), (6, 2)}
ink = (84, 56, 34)
for (a, b) in seen:
    r = (ox + a*q, oy + b*q - 20, ox + a*q + q, oy + b*q - 20 + q); d.rectangle(r, fill=(232, 214, 174))
for (a, b) in seen:
    x0, y0 = ox + a*q, oy + b*q - 20
    for (da, db, line) in ((0, -1, (x0, y0, x0+q, y0)), (0, 1, (x0, y0+q, x0+q, y0+q)), (-1, 0, (x0, y0, x0, y0+q)), (1, 0, (x0+q, y0, x0+q, y0+q))):
        c = GRID[b+db][a+da]
        if c != ".": d.line(line, fill=ink, width=3)
a0, b0 = ox + 4*q + q//2, oy + 8*q - 20 + q//2; d.polygon([(a0, b0-9), (a0-7, b0+7), (a0+7, b0+7)], fill=(176, 44, 34))
d.rectangle((ox+1*q-3, oy+5*q-20+5, ox+1*q+3, oy+6*q-20-5), fill=(140, 88, 44))
d.text((ox + 7*q + 12, oy + 6*q - 8), "N", font=serif, fill=ink); d.line((ox+7*q+18, oy+6*q+38, ox+7*q+18, oy+6*q+14), fill=ink, width=2)
# dice and story
panel(X, 308, CW - 10, VH + 22)
d.text((X + 20, 320), "Pip listens at the bend", font=serif, fill=GOLD)
for cx0, cy0, digit, col, lit in ((X + 42, 384, "0", (150, 34, 34), (192, 56, 48)), (X + 84, 400, "7", (46, 66, 132), (72, 98, 178))):
    edge = (240, 200, 130)                 # two ten-sided dice for a percentage roll
    d.polygon([(cx0, cy0-26), (cx0+24, cy0-2), (cx0+24, cy0+6), (cx0, cy0+26), (cx0-24, cy0+6), (cx0-24, cy0-2)], fill=col, outline=edge)
    d.polygon([(cx0, cy0-26), (cx0+14, cy0+4), (cx0, cy0+13), (cx0-14, cy0+4)], fill=lit, outline=edge)
    d.line((cx0-24, cy0+2, cx0-14, cy0+4), fill=edge); d.line((cx0+14, cy0+4, cx0+24, cy0+2), fill=edge); d.line((cx0, cy0+13, cx0, cy0+26), fill=edge)
    d.text((cx0, cy0 - 3), digit, font=mono, fill=(255, 246, 224), anchor="mm")
for k, (s, c) in enumerate((("Hear noise", TEXT), ("Needs 15 or less", DIM), ("Rolled 07", TEXT), ("Success!", (130, 210, 110)))): d.text((X + 122, 352 + k * 20), s, font=small, fill=c)
for k, s in enumerate(("Scratching, and the", "squeak of voices. Two", "of them, just ahead.")): d.text((X + 20, 446 + k * 20), s, font=small, fill=TEXT)
# party
def face(x, y, who):
    g = Image.new("RGB", (26, 28), (58, 48, 46)); p = ImageDraw.Draw(g)
    skin = {"Bram": (214, 160, 118), "Dorra": (222, 160, 124), "Ilyen": (236, 204, 172), "Pip": (226, 172, 126)}[who]; hair = {"Bram": (84, 54, 32), "Dorra": (186, 84, 34), "Ilyen": (226, 214, 160), "Pip": (110, 66, 30)}[who]
    body = {"Bram": (128, 134, 148), "Dorra": (206, 200, 180), "Ilyen": (66, 74, 160), "Pip": (72, 104, 58)}[who]
    p.rectangle((3, 22, 22, 28), fill=body); p.rectangle((10, 19, 15, 23), fill=skin)
    if who == "Ilyen": p.rectangle((5, 4, 20, 22), fill=hair); p.polygon([(7, 11), (2, 8), (7, 15)], fill=skin); p.polygon([(18, 11), (23, 8), (18, 15)], fill=skin)
    if who == "Dorra": p.rectangle((4, 5, 21, 20), fill=hair)
    p.rectangle((7, 6, 18, 18), fill=skin); p.rectangle((8, 18, 17, 19), fill=skin)
    p.rectangle((6, 4, 19, 7), fill=hair)
    if who == "Bram": p.rectangle((5, 2, 20, 7), fill=(150, 156, 170)); p.rectangle((12, 7, 13, 12), fill=(150, 156, 170)); p.rectangle((7, 15, 18, 19), fill=hair); p.rectangle((11, 16, 14, 16), fill=(150, 80, 70))
    elif who == "Pip": p.rectangle((4, 3, 21, 8), fill=(60, 88, 48)); p.rectangle((4, 8, 6, 18), fill=(60, 88, 48)); p.rectangle((19, 8, 21, 18), fill=(60, 88, 48))
    if who != "Bram": p.rectangle((11, 16, 14, 16), fill=(170, 84, 76))
    if who == "Dorra": p.rectangle((4, 20, 8, 25), fill=hair); p.rectangle((17, 20, 21, 25), fill=hair); p.rectangle((12, 23, 13, 27), fill=GOLD); p.rectangle((11, 24, 14, 24), fill=GOLD)
    for ex in (9, 15): p.rectangle((ex, 10, ex + 1, 11), fill=(30, 26, 34))
    p.point((12, 13), fill=tuple(int(c * .8) for c in skin)); img.paste(g.resize((78, 84), Image.NEAREST), (x, y))
cw = (CW - 20 - 24) // 4; y = VH + 30
for k, (n, full, kind, hp, mx, ac, note) in enumerate((("Bram", "Bram Holloway", "Human fighter 1", 11, 11, 4, "Long sword"), ("Dorra", "Dorra Flint", "Dwarf cleric 1", 5, 8, 5, "Mace   Spells 2"), ("Ilyen", "Ilyen Vale", "Elf magic-user 1", 4, 4, 9, "Staff  Spells 1"), ("Pip", "Pip Tansy", "Halfling thief 1", 6, 6, 6, "Short sword"))):
    x = 10 + k * (cw + 8); panel(x, y, x + cw, y + 144); d.rectangle((x+13, y+15, x+95, y+103), fill=(120, 94, 58)); face(x + 15, y + 17, n)
    d.text((x + 106, y + 14), full, font=serif, fill=GOLD); d.text((x + 106, y + 38), kind, font=small, fill=DIM)
    d.text((x + 106, y + 60), f"HP {hp}/{mx}", font=mono, fill=TEXT); d.text((x + 196, y + 60), f"AC {ac}", font=mono, fill=TEXT)
    d.rectangle((x+106, y+84, x+cw-18, y+96), fill=(16, 12, 12)); d.rectangle((x+108, y+86, x+108 + int((cw-128) * hp / mx), y+94), fill=GREEN if hp / mx > .7 else (214, 160, 50))
    d.text((x + 16, y + 112), note, font=small, fill=TEXT)
y += 152; panel(10, y, CW - 10, y + 50)
xx0 = 28
for key, what in (("Arrows", "move"), ("M", "map"), ("C", "character sheet"), ("L", "listen"), ("S", "search"), ("R", "rest"), ("T", "talk"), ("F", "fight")):
    w = d.textlength(key, font=mono); d.rectangle((xx0, y + 14, xx0 + w + 12, y + 37), fill=(92, 72, 46)); d.text((xx0 + 6, y + 16), key, font=mono, fill=(255, 236, 190)); xx0 += w + 20
    d.text((xx0, y + 17), what, font=small, fill=TEXT); xx0 += d.textlength(what, font=small) + 22
img.save(Path(__file__).with_name("mockup.png")); print(img.size, xx0)
