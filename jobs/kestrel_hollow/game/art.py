"""All pictures of The Bells of Kestrel Hollow, drawn on a tkinter Canvas. Finished: call it, don't rewrite it."""
import math
import random

W, H = 960, 640                                  # the window
VIEW = (16, 16, 576, 384)                        # x, y, w, h of the dungeon view, town picture and battlefield
SIDE = (608, 16, 336, 384)                       # the panel on the right: map, lists, buttons
CARDS_Y, CARD_W, CARD_H = 412, 226, 116          # the four hero cards: x = 16 + i * 234
LOG = (16, 540, 928, 88)                         # the message box at the bottom: 4 lines of text
TILE = 48                                        # battle squares: 12 across, 8 down, inside VIEW

INK, PANEL, PANEL_2, EDGE = "#14121f", "#211d33", "#2e2848", "#7a5a34"
TEXT, DIM, GOLD, GOOD, BAD, BREATH = "#f0e4cc", "#9a90ac", "#f2b84b", "#7fcf8a", "#e2604f", "#6fb7e8"
FONT, FONT_B, FONT_H, FONT_S = ("DejaVu Sans", 11), ("DejaVu Sans", 11, "bold"), ("DejaVu Serif", 20, "bold"), ("DejaVu Sans", 9)

# wall, mortar, floor, floor line, ceiling, accent
THEMES = {
    "tannery": ((92, 104, 84), (38, 46, 42), (70, 60, 48), (44, 38, 32), (28, 32, 34), "#8fb573"),
    "orchard": ((112, 98, 158), (52, 42, 92), (52, 62, 84), (34, 40, 62), (18, 16, 44), "#c9a8ff"),
    "observatory": ((132, 98, 62), (54, 38, 34), (48, 50, 70), (30, 30, 48), (24, 22, 38), "#ffcf6b"),
}


def rgb(color, light=1.0):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * light))) for v in color)


# ---------- panels, buttons, cards ----------

def draw_background(c):
    """The window's frame. Draw once per screen, first."""
    c.create_rectangle(0, 0, W, H, fill=INK, outline="", tags="bg")
    for i in range(0, W, 24):
        c.create_line(i, 0, i - 200, H, fill="#191628", tags="bg")


def draw_panel(c, x, y, w, h, tag="ui"):
    c.create_rectangle(x - 3, y - 3, x + w + 3, y + h + 3, fill=EDGE, outline="#3b2a1c", tags=tag)
    c.create_rectangle(x, y, x + w, y + h, fill=PANEL, outline=INK, tags=tag)
    for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
        c.create_oval(px - 4, py - 4, px + 4, py + 4, fill=GOLD, outline="#3b2a1c", tags=tag)


def draw_button(c, x, y, w, h, label, tag="ui", on=True):
    """A button. Clicks are handled by the screen that drew it."""
    c.create_rectangle(x + 2, y + 3, x + w + 2, y + h + 3, fill=INK, outline="", tags=tag)
    c.create_rectangle(x, y, x + w, y + h, fill="#5b4327" if on else PANEL_2, outline=GOLD if on else DIM, tags=tag)
    c.create_line(x + 3, y + 2, x + w - 3, y + 2, fill="#8d6a3f" if on else PANEL_2, tags=tag)
    c.create_text(x + w / 2, y + h / 2, text=label, font=FONT_B, fill=TEXT if on else DIM, tags=tag)


def draw_bar(c, x, y, w, part, color, tag="ui"):
    c.create_rectangle(x, y, x + w, y + 8, fill=INK, outline="#4a4266", tags=tag)
    if part > 0:
        c.create_rectangle(x + 1, y + 1, x + 1 + (w - 2) * min(1, part), y + 7, fill=color, outline="", tags=tag)


def draw_card(c, i, name, job, level, hp, hp_max, breath, breath_max, active=False, tag="ui"):
    """Hero card number i (0 to 3) in the row under the view."""
    x, y = 16 + i * 234, CARDS_Y
    c.create_rectangle(x, y, x + CARD_W, y + CARD_H, fill=PANEL_2 if active else PANEL, width=2 if active else 1,
                       outline=GOLD if active else EDGE, tags=tag)
    c.create_rectangle(x + 6, y + 6, x + 82, y + CARD_H - 6, fill="#3a3358", outline=EDGE, tags=tag)
    draw_figure(c, job, x + 44, y + CARD_H - 8, 94, tag, down=hp <= 0)
    c.create_text(x + 90, y + 16, text=name, anchor="w", font=FONT_B, fill=TEXT if hp > 0 else BAD, tags=tag)
    c.create_text(x + 90, y + 34, text=f"{job}, level {level}", anchor="w", font=FONT_S, fill=DIM, tags=tag)
    c.create_text(x + 90, y + 54, text=f"Health {max(0, hp)}/{hp_max}" if hp > 0 else "Fallen", anchor="w", font=FONT_S, fill=TEXT, tags=tag)
    draw_bar(c, x + 90, y + 62, 126, max(0, hp) / max(1, hp_max), GOOD if hp * 3 > hp_max else BAD, tag)
    if breath_max:
        c.create_text(x + 90, y + 84, text=f"Breath {breath}/{breath_max}", anchor="w", font=FONT_S, fill=TEXT, tags=tag)
        draw_bar(c, x + 90, y + 92, 126, breath / breath_max, BREATH, tag)


# ---------- figures: every one is drawn in a box 100 wide and 100 high, feet at the bottom middle ----------

class Pen:
    def __init__(self, c, x, y, size, tag, light=1.0):
        self.c, self.x, self.y, self.k, self.tag, self.light = c, x - size / 2, y - size, size / 100, tag, light

    def col(self, color):
        if self.light >= 0.99 or not color:
            return color
        return rgb([int(color[i:i + 2], 16) for i in (1, 3, 5)], self.light)

    def pts(self, p):
        return [(self.x if i % 2 == 0 else self.y) + v * self.k for i, v in enumerate(p)]

    def poly(self, color, *p, line=INK, smooth=False):
        self.c.create_polygon(self.pts(p), fill=self.col(color), outline=line, smooth=smooth, tags=self.tag)

    def oval(self, color, *p, line=INK):
        self.c.create_oval(self.pts(p), fill=self.col(color), outline=line, tags=self.tag)

    def line(self, color, width, *p):
        self.c.create_line(self.pts(p), fill=self.col(color), width=max(1, width * self.k), capstyle="round", joinstyle="round", tags=self.tag)


def _warden(p):
    p.poly("#4a3a2c", 36, 72, 48, 72, 47, 99, 34, 99); p.poly("#4a3a2c", 52, 72, 64, 72, 67, 99, 53, 99)
    p.poly("#8c4a2f", 30, 36, 70, 36, 74, 78, 26, 78); p.poly("#a8623c", 44, 36, 56, 36, 58, 78, 42, 78)
    p.oval("#d8a47c", 39, 12, 61, 38); p.poly("#6d7480", 36, 24, 40, 9, 50, 5, 60, 9, 64, 24)
    p.poly("#5b3a22", 41, 29, 59, 29, 55, 42, 45, 42)
    p.line("#8a6a44", 4, 78, 18, 78, 92); p.poly("#b9c2cc", 78, 18, 94, 14, 96, 36, 78, 34)
    p.poly("#b9772f", 10, 40, 40, 40, 40, 78, 25, 92, 10, 78); p.poly("#e2a94c", 21, 50, 29, 50, 33, 70, 17, 70)


def _thornblade(p):
    p.poly("#26352c", 38, 70, 47, 70, 43, 99, 33, 99); p.poly("#26352c", 53, 70, 62, 70, 69, 99, 58, 99)
    p.poly("#2f6b4c", 36, 36, 64, 36, 70, 76, 50, 70, 30, 76); p.line("#c9a24a", 3, 35, 60, 65, 60)
    p.poly("#24523b", 32, 36, 50, 4, 68, 36, 60, 42, 40, 42); p.oval("#c98f69", 41, 19, 59, 38)
    p.poly("#8d2f3c", 40, 30, 60, 30, 57, 40, 43, 40)
    for a, b in ((22, 1), (78, -1)):
        p.line("#2f6b4c", 7, 50 - 15 * b, 42, a, 58)
        p.line("#d9e2ea", 4, a, 58, a - 12 * b, 46, a - 10 * b, 30, a + 1 * b, 22)


def _bellwright(p):
    p.poly("#c98a2e", 36, 34, 64, 34, 74, 98, 26, 98); p.poly("#e8c273", 45, 34, 55, 34, 58, 98, 42, 98)
    p.oval("#9a6a4a", 39, 10, 61, 36); p.poly("#f0ead8", 40, 26, 60, 26, 57, 46, 50, 52, 43, 46)
    p.poly("#6b3f6e", 36, 18, 50, 6, 64, 18, 60, 21, 40, 21)
    p.line("#c98a2e", 9, 62, 40, 80, 48); p.line("#5b3a22", 4, 80, 48, 80, 38)
    p.poly("#f2c84f", 74, 52, 86, 52, 92, 74, 68, 74); p.oval("#7a5a1f", 76, 71, 84, 80)
    p.line("#c98a2e", 9, 38, 40, 26, 62)


def _lampwright(p):
    p.poly("#38407f", 37, 36, 63, 36, 72, 98, 28, 98); p.poly("#59639f", 47, 36, 53, 36, 56, 98, 44, 98)
    p.oval("#e6bd98", 40, 12, 60, 36); p.poly("#a03f2d", 37, 26, 40, 8, 60, 8, 64, 30, 58, 18, 44, 18)
    p.oval("#f2c84f", 41, 21, 49, 29); p.oval("#f2c84f", 51, 21, 59, 29)
    p.line("#7a5a34", 4, 24, 14, 24, 98); p.line("#38407f", 8, 40, 42, 24, 54)
    p.oval("#5b4a2a", 12, 8, 36, 36); p.oval("#ffb93d", 15, 11, 33, 33); p.oval("#fff3c0", 20, 16, 28, 28, line="")


def _muffling(p):
    p.poly("#6b5a52", 20, 98, 14, 66, 30, 40, 50, 34, 70, 40, 86, 66, 80, 98, smooth=True)
    for x in range(22, 80, 9):
        p.poly("#8d786b", x, 64, x + 9, 64, x + 4, 78); p.poly("#8d786b", x, 80, x + 9, 80, x + 4, 94)
    p.oval("#cdbba4", 30, 40, 70, 70); p.oval(INK, 35, 46, 48, 60); p.oval(INK, 52, 46, 65, 60)
    p.oval("#ffe28a", 39, 50, 44, 55, line=""); p.oval("#ffe28a", 56, 50, 61, 55, line="")
    p.line("#cdbba4", 3, 40, 42, 30, 22, 18, 20); p.line("#cdbba4", 3, 60, 42, 70, 22, 82, 20)


def _reedjack(p):
    for x, y in ((38, 99), (62, 99)):
        p.line("#7d8a3c", 5, 50, 62, x - 4 if x < 50 else x + 4, 80, x, y)
    for i in range(5):
        p.line(("#a3ad4f", "#7d8a3c")[i % 2], 5, 42 + i * 4, 30, 44 + i * 3, 64)
    p.line("#c9b458", 4, 40, 48, 60, 48); p.line("#7d8a3c", 4, 42, 36, 24, 50, 14, 34); p.line("#7d8a3c", 4, 58, 36, 76, 46, 88, 20)
    p.poly("#d6cf9a", 84, 22, 90, 2, 94, 20); p.poly("#8a5a30", 38, 30, 36, 8, 50, 2, 64, 8, 62, 30)
    p.oval("#ff8a3c", 41, 14, 48, 21); p.oval("#ff8a3c", 53, 14, 60, 21); p.line(INK, 2, 43, 26, 57, 26)
    for x in (40, 47, 54, 61):
        p.line("#a3ad4f", 2, x, 6, x + (x - 50) * .6, -8)


def _inkhound(p):
    for x in (24, 36, 62, 74):
        p.poly("#1c2140", x, 70, x + 9, 70, x + 7, 99, x - 2, 99, line="#4e5a99")
    p.poly("#262c54", 14, 60, 30, 46, 66, 46, 84, 56, 82, 80, 20, 80, line="#4e5a99", smooth=True)
    p.line("#262c54", 6, 18, 60, 6, 44, 10, 32)
    p.poly("#1c2140", 62, 58, 66, 34, 74, 22, 80, 34, 98, 46, 94, 58, 78, 64, line="#4e5a99")
    p.oval("#6ff0e0", 77, 38, 84, 45, line=""); p.poly("#e8ecff", 84, 54, 88, 62, 90, 54, 93, 60, 95, 52)
    for x, y in ((30, 84), (50, 86), (68, 84)):
        p.oval("#262c54", x, y, x + 6, y + 9, line="")


def _glasswing(p):
    for s in (1, -1):
        m = lambda v: 50 + s * v
        p.poly("#a8dcf0", m(4), 44, m(26), 8, m(46), 14, m(42), 38, line="#e8fbff")
        p.poly("#c9a8ff", m(4), 50, m(40), 46, m(34), 68, m(14), 66, line="#f0e6ff")
        p.line("#e8fbff", 1, m(5), 46, m(38), 18); p.line("#7a5fb0", 2, m(3), 66, m(12), 80, m(8), 92)
        p.line("#c9a8ff", 2, m(3), 28, m(10), 14)
    p.poly("#7a5fb0", 44, 36, 56, 36, 58, 60, 50, 92, 42, 60, line="#f0e6ff"); p.poly("#c9a8ff", 47, 40, 52, 40, 51, 76)
    p.oval("#5a4390", 41, 24, 59, 40); p.oval("#ff6fa8", 42, 28, 49, 36); p.oval("#ff6fa8", 51, 28, 58, 36)


def _tin_sentry(p):
    p.poly("#59606b", 32, 76, 44, 76, 44, 99, 28, 99); p.poly("#59606b", 56, 76, 68, 76, 72, 99, 56, 99)
    p.poly("#8c96a3", 26, 34, 74, 34, 78, 58, 72, 80, 28, 80, 22, 58)
    for y in (42, 70):
        p.line("#59606b", 2, 26, y, 74, y)
    p.oval("#3a2a1c", 40, 46, 60, 66); p.oval("#ff9a3c", 44, 50, 56, 62); p.line("#3a2a1c", 2, 50, 46, 50, 66)
    p.poly("#a9b3bf", 34, 34, 36, 14, 50, 7, 64, 14, 66, 34); p.poly(INK, 38, 20, 62, 20, 62, 27, 38, 27); p.oval("#ff5a3c", 46, 19, 54, 28)
    p.line("#707a86", 8, 25, 42, 12, 58, 14, 74); p.line("#707a86", 8, 75, 42, 88, 54, 86, 70)
    p.poly("#b9772f", 78, 68, 94, 68, 98, 88, 74, 88); p.oval("#a9b3bf", 7, 70, 21, 84)


def _vatmother(p):
    p.poly("#5a7a4e", 16, 66, 24, 34, 50, 20, 76, 34, 84, 66, smooth=True)
    for x, y in ((28, 38), (66, 32), (44, 28), (74, 46)):
        p.oval("#86a768", x, y, x + 8, y + 8)
    p.oval("#e8d86a", 28, 26, 42, 42); p.oval("#e8d86a", 58, 26, 72, 42); p.oval(INK, 33, 32, 37, 40); p.oval(INK, 63, 32, 67, 40)
    p.poly("#35203a", 28, 50, 50, 46, 72, 50, 64, 60, 36, 60, smooth=True)
    p.line("#5a7a4e", 9, 20, 56, 6, 66, 8, 84); p.line("#5a7a4e", 9, 80, 56, 94, 66, 92, 84)
    p.poly("#7a4f2e", 12, 62, 88, 62, 80, 99, 20, 99)
    for x in (28, 43, 58, 72):
        p.line("#52331e", 2, x, 63, x + (50 - x) * .12, 98)
    p.line("#8c96a3", 4, 14, 70, 86, 70); p.line("#8c96a3", 4, 18, 90, 82, 90)


def _prism_stag(p):
    for x in (28, 38, 60, 70):
        p.poly("#8ec8e8", x, 66, x + 7, 66, x + 5, 99, x + 1, 99, line="#f0fbff")
    p.poly("#7fb4e0", 20, 50, 34, 44, 68, 46, 78, 56, 70, 72, 26, 72, line="#f0fbff")
    p.poly("#b9e4f8", 34, 44, 52, 45, 44, 71, 26, 72, line="#f0fbff"); p.poly("#d8b8ff", 52, 45, 68, 46, 60, 71, line="#f0fbff")
    p.poly("#7fb4e0", 64, 48, 68, 26, 80, 24, 78, 58, line="#f0fbff"); p.poly("#b9e4f8", 68, 28, 72, 18, 82, 18, 96, 32, 90, 38, 78, 34, line="#f0fbff")
    p.oval("#ff6fa8", 78, 22, 84, 28)
    for color, pts in (("#ffd76b", (74, 18, 66, 4, 54, -4)), ("#ff9ad0", (66, 4, 70, -8)), ("#8ff0c8", (78, 18, 86, 4, 96, -4)), ("#d8b8ff", (86, 4, 82, -8))):
        p.line(color, 4, *pts)


def _hushwarden(p):
    p.poly("#2c2a3e", 34, 34, 66, 34, 84, 92, 72, 88, 66, 99, 54, 90, 46, 99, 36, 89, 26, 98, 16, 92)
    p.poly("#45415f", 44, 36, 56, 36, 60, 88, 50, 84, 42, 90)
    p.line("#2c2a3e", 9, 36, 42, 16, 52, 10, 38); p.line("#2c2a3e", 9, 64, 42, 84, 54, 92, 44)
    for x, y in ((10, 38), (92, 44)):
        for d in (-5, 0, 5):
            p.line("#d8d2c0", 2, x, y, x + d, y - 12)
    p.poly("#8c7a4a", 40, 4, 60, 4, 66, 22, 74, 38, 26, 38, 34, 22); p.line("#c9b26b", 3, 27, 36, 73, 36)
    p.line(INK, 3, 54, 4, 49, 14, 56, 22, 50, 34); p.oval("#d8fff4", 37, 23, 45, 30); p.oval("#d8fff4", 58, 23, 66, 30)
    p.line("#5b4a2a", 4, 50, 38, 50, 46); p.oval("#5b4a2a", 46, 44, 54, 52)


FIGURES = {"Warden": _warden, "Thornblade": _thornblade, "Bellwright": _bellwright, "Lampwright": _lampwright,
           "muffling": _muffling, "reedjack": _reedjack, "inkhound": _inkhound, "glasswing": _glasswing,
           "tin_sentry": _tin_sentry, "vatmother": _vatmother, "prism_stag": _prism_stag, "hushwarden": _hushwarden}


def draw_figure(c, kind, x, y, size, tag="ui", down=False, light=1.0):
    """A hero (by class name) or monster (by its key in world.MONSTERS). x, y: the middle of its feet."""
    if down:
        c.create_oval(x - size * .3, y - size * .12, x + size * .3, y, fill="#3a3044", outline="", tags=tag)
        c.create_text(x, y - size * .3, text="✝", font=("DejaVu Sans", max(8, int(size * .3))), fill=DIM, tags=tag)
        return
    FIGURES[kind](Pen(c, x, y, size, tag, light))


# ---------- the battlefield ----------

def draw_battlefield(c, theme, blocked=(), tag="field"):
    """The 12 x 8 squares. blocked: a set of (col, row) with rubble that nobody can enter."""
    wall, mortar, floor, line, _, accent = THEMES[theme]
    x0, y0, w, h = VIEW
    rnd = random.Random(7)
    c.create_rectangle(x0 - 3, y0 - 3, x0 + w + 3, y0 + h + 3, fill=EDGE, outline="", tags=tag)
    for row in range(8):
        for col in range(12):
            x, y, s = x0 + col * TILE, y0 + row * TILE, rnd.uniform(.88, 1.12)
            c.create_rectangle(x, y, x + TILE, y + TILE, fill=rgb(floor, s), outline=rgb(line), tags=tag)
            if rnd.random() < .25:
                a, b = x + rnd.randint(6, 30), y + rnd.randint(6, 36)
                c.create_line(a, b, a + 7, b + 4, a + 12, b + 1, fill=rgb(line), tags=tag)
            if (col, row) in blocked:
                c.create_polygon(x + 4, y + 42, x + 10, y + 16, x + 25, y + 7, x + 41, y + 18, x + 45, y + 42, fill=rgb(wall), outline=INK, tags=tag)
                c.create_polygon(x + 10, y + 16, x + 25, y + 7, x + 28, y + 24, x + 14, y + 30, fill=rgb(wall, 1.3), outline="", tags=tag)


def draw_mark(c, col, row, kind, tag="mark"):
    """Colour a battle square. kind: 'move' (blue), 'target' (red), 'active' (gold)."""
    color = {"move": BREATH, "target": BAD, "active": GOLD}[kind]
    x, y = VIEW[0] + col * TILE, VIEW[1] + row * TILE
    c.create_rectangle(x + 3, y + 3, x + TILE - 3, y + TILE - 3, outline=color, width=3 if kind != "move" else 1, tags=tag)
    if kind == "move":
        c.create_oval(x + 21, y + 21, x + 27, y + 27, fill=color, outline="", tags=tag)


def draw_token(c, col, row, kind, hp, hp_max, tag="token"):
    """A fighter standing on a battle square, with a small health bar."""
    x, y = VIEW[0] + col * TILE, VIEW[1] + row * TILE
    c.create_oval(x + 8, y + 36, x + 40, y + 46, fill="#1a1626", outline="", tags=tag)
    draw_figure(c, kind, x + 24, y + 43, 40, tag)
    c.create_rectangle(x + 5, y + 44, x + 43, y + 47, fill=INK, outline="", tags=tag)
    c.create_rectangle(x + 5, y + 44, x + 5 + 38 * max(0, hp) / max(1, hp_max), y + 47,
                       fill=GOOD if kind in ("Warden", "Thornblade", "Bellwright", "Lampwright") else BAD, outline="", tags=tag)


# ---------- the first-person view ----------

SCALE = [1.45, .80, .46, .27, .165, .10]         # half the corridor's width at each distance, as part of half the view


def _clip(points, x0, y0, x1, y1):
    for axis, limit, keep_less in ((0, x0, False), (0, x1, True), (1, y0, False), (1, y1, True)):
        out = []
        for i, a in enumerate(points):
            b = points[i - 1]
            a_in, b_in = (a[axis] <= limit, b[axis] <= limit) if keep_less else (a[axis] >= limit, b[axis] >= limit)
            if a_in != b_in:
                t = (limit - b[axis]) / (a[axis] - b[axis])
                out.append((b[0] + (a[0] - b[0]) * t, b[1] + (a[1] - b[1]) * t))
            if a_in:
                out.append(a)
        points = out
        if not points:
            return []
    return points


def draw_view(c, cells, px, py, facing, theme, master="", tag="view"):
    """What the party sees. cells: the map as a list of strings (or lists of letters), see world.PLACES.
    master: the picture of the monster that stands on an X. Delete the tag 'view' before drawing again."""
    vx, vy, vw, vh = VIEW
    wall, mortar, floor, fline, ceiling, accent = THEMES[theme]
    mx, my = vx + vw / 2, vy + vh * .47
    fx, fy = [(0, -1), (1, 0), (0, 1), (-1, 0)][facing]
    rx, ry = -fy, fx

    def cell(d, side):
        x, y = px + fx * d + rx * side, py + fy * d + ry * side
        return cells[y][x] if 0 <= y < len(cells) and 0 <= x < len(cells[y]) else "#"

    def quad(points, color, line=""):
        pts = _clip(points, vx, vy, vx + vw, vy + vh)
        if len(pts) > 2:
            c.create_polygon([v for p in pts for v in p], fill=color, outline=line, tags=tag)

    def face(xa, ha, xb, hb, light, seed, door, detail):
        """A wall from x = xa (half height ha) to x = xb (half height hb)."""
        def at(u, v):
            h = ha + (hb - ha) * u
            return xa + (xb - xa) * u, my + h * v
        quad([at(0, -1), at(1, -1), at(1, 1), at(0, 1)], rgb(mortar, light))
        rnd = random.Random(seed)
        rows, cols = ((7, 4), (6, 3), (4, 2))[detail]
        for r in range(rows):
            v0, v1 = -1 + 2 * r / rows + .02, -1 + 2 * (r + 1) / rows - .02
            for k in range(-1, cols):
                u0 = max(0, (k + (r % 2) * .5) / cols + .012)
                u1 = min(1, (k + 1 + (r % 2) * .5) / cols - .012)
                if u1 > u0:
                    s = light * rnd.uniform(.82, 1.14)
                    quad([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)], rgb(wall, s))
                    if theme == "orchard" and detail < 2 and rnd.random() < .5:
                        quad([at(u0, v0), at((u0 + u1) / 2, v0), at(u0, v1)], rgb(wall, s * 1.35))
        if door:
            quad([at(.16, -.72), at(.84, -.72), at(.84, 1), at(.16, 1)], rgb((52, 34, 24), light))
            for k in range(4):
                a = .2 + k * .15
                quad([at(a, -.66), at(a + .14, -.66), at(a + .14, 1), at(a, 1)], rgb((136, 88, 48), light * (1 + .08 * (k % 2))))
            for v in (-.4, .5):
                quad([at(.2, v), at(.8, v), at(.8, v + .1), at(.2, v + .1)], rgb((84, 88, 98), light))
            quad([at(.68, .08), at(.75, .08), at(.75, .2), at(.68, .2)], rgb((242, 200, 90), light))

    # ceiling and floor, darker towards the middle
    for i in range(14):
        t = i / 14
        c.create_rectangle(vx, vy + (my - vy) * t, vx + vw, vy + (my - vy) * (t + 1 / 14) + 1, fill=rgb(ceiling, 1.3 - t), outline="", tags=tag)
        c.create_rectangle(vx, vy + vh - (vy + vh - my) * (t + 1 / 14) - 1, vx + vw, vy + vh - (vy + vh - my) * t, fill=rgb(floor, 1.15 - t), outline="", tags=tag)
    if theme != "tannery":                       # stars: the orchard is outdoors, the observatory has a painted ceiling
        rnd = random.Random(px * 31 + py * 17 + facing)
        for _ in range(34):
            x, y = vx + rnd.random() * vw, vy + rnd.random() * (my - vy) * .8
            c.create_oval(x, y, x + 2, y + 2, fill=accent if rnd.random() < .3 else "#d8d8f0", outline="", tags=tag)
    for d in range(1, 6):
        y = my + SCALE[d] * vh * .62
        if y < vy + vh:
            c.create_line(vx, y, vx + vw, y, fill=rgb(fline), tags=tag)
    for side in range(-7, 8, 2):
        a, b = SCALE[5], SCALE[0]
        quad([(mx + side * a * vw / 2, my + a * vh * .62), (mx + side * b * vw / 2, my + b * vh * .62), (mx + side * b * vw / 2 + 3, my + b * vh * .62)], rgb(fline))

    for d in range(4, -1, -1):
        near, far = SCALE[d], SCALE[d + 1]
        ln, light = near * vw / 2, max(.22, 1.12 - d * .22)
        hn, hf, lf = near * vh * .62, far * vh * .62, far * vw / 2
        for side in (-3, 3, -2, 2, -1, 1, 0):
            what = cell(d, side)
            seed = (px + fx * d + rx * side) * 101 + (py + fy * d + ry * side) * 7
            if what in "#+":
                if side < 0:
                    face(mx + (2 * side + 1) * ln, hn, mx + (2 * side + 1) * lf, hf, light * .74, seed + 1, what == "+", 0 if d < 2 else 2)
                elif side > 0:
                    face(mx + (2 * side - 1) * ln, hn, mx + (2 * side - 1) * lf, hf, light * .74, seed + 2, what == "+", 0 if d < 2 else 2)
                if d > 0:
                    face(mx + (2 * side - 1) * ln, hn, mx + (2 * side + 1) * ln, hn, light, seed, what == "+", 0 if d < 2 else 1 if d < 3 else 2)
            elif d > 0 and what in "CTEXm" and abs(side) <= 1:
                mid = (near + far) / 2
                x, y, s = mx + 2 * side * mid * vw / 2, my + mid * vh * .62, mid * vh * 1.05
                if vx + s * .5 < x < vx + vw - s * .5:
                    _thing(c, what, x, min(y, vy + vh - 4), s, light, accent, master, tag)
    c.create_rectangle(vx - 2, vy - 2, vx + vw + 2, vy + vh + 2, outline=EDGE, width=4, tags=tag)


def _thing(c, what, x, y, s, light, accent, master, tag):
    p = Pen(c, x, y, s, tag, min(1, light))
    c.create_oval(x - s * .36, y - s * .06, x + s * .36, y + s * .04, fill="#17131f", outline="", tags=tag)
    if what == "C":
        p.poly("#7a4a26", 24, 70, 76, 70, 74, 98, 26, 98); p.poly("#9a6233", 22, 70, 28, 56, 72, 56, 78, 70)
        p.line("#e2b04a", 3, 25, 71, 75, 71); p.poly("#f2c84f", 45, 66, 55, 66, 55, 80, 45, 80)
    elif what == "T":
        p.poly("#6d6a78", 34, 98, 36, 46, 50, 38, 64, 46, 66, 98)
        for v in (56, 65, 74):
            p.line(accent, 3, 42, v, 58, v)
    elif what == "E":
        p.poly("#e8dcae", 28, 98, 28, 40, 50, 22, 72, 40, 72, 98); p.poly("#fff8dc", 36, 98, 36, 46, 50, 34, 64, 46, 64, 98)
    elif what == "m":
        for dx, dy in ((34, 60), (56, 52), (46, 74)):
            p.oval("#ffe28a", dx, dy, dx + 4, dy + 4); p.oval("#ffe28a", dx + 8, dy, dx + 12, dy + 4)
    elif what == "X" and master:
        draw_figure(c, master, x, y, s * .95, tag, light=min(1, light))


def draw_map(c, cells, seen, px, py, facing, tag="map"):
    """The map in the side panel. seen: a set of (x, y) squares the party has seen."""
    x0, y0, s = SIDE[0] + 16, SIDE[1] + 40, 19
    colors = {"#": "#4d4468", "+": "#a8703c", "C": GOLD, "T": BREATH, "E": GOOD, "X": BAD, "m": "#c9855a"}
    for y, row in enumerate(cells):
        for x, what in enumerate(row):
            if (x, y) in seen:
                a, b = x0 + x * s, y0 + y * s
                c.create_rectangle(a, b, a + s, b + s, fill="#4d4468" if what == "#" else "#1a1730", outline="#2a2540", tags=tag)
                if what in colors and what != "#":
                    c.create_oval(a + 5, b + 5, a + s - 5, b + s - 5, fill=colors[what], outline="", tags=tag)
    a, b = x0 + px * s + s / 2, y0 + py * s + s / 2
    dx, dy = [(0, -1), (1, 0), (0, 1), (-1, 0)][facing]
    c.create_polygon(a + dx * 8, b + dy * 8, a - dx * 6 - dy * 6, b - dy * 6 + dx * 6, a - dx * 6 + dy * 6, b - dy * 6 - dx * 6, fill=TEXT, outline=INK, tags=tag)


# ---------- the town and the title ----------

def _hollow(c, x, y, w, h, tag):
    """Kestrel Hollow at dusk, with the empty bell tower."""
    for i in range(24):
        t = i / 24
        c.create_rectangle(x, y + h * .7 * t, x + w, y + h * .7 * (t + 1 / 24) + 1, fill=rgb((40 + 170 * t, 34 + 78 * t, 82 + 14 * t)), outline="", tags=tag)
    rnd = random.Random(3)
    for _ in range(40):
        a, b = x + rnd.random() * w, y + rnd.random() * h * .28
        c.create_oval(a, b, a + 2, b + 2, fill="#e8dcf0", outline="", tags=tag)
    for color, base, tall, seed in (("#4a3a68", .62, .30, 5), ("#332a50", .70, .22, 9)):
        rnd = random.Random(seed)
        pts = [x, y + h]
        for i in range(13):
            pts += [x + w * i / 12, y + h * (base - tall * rnd.random())]
        c.create_polygon(pts + [x + w, y + h], fill=color, outline="", tags=tag)
    c.create_rectangle(x, y + h * .72, x + w, y + h, fill="#2b2a3c", outline="", tags=tag)
    rnd = random.Random(12)
    for i in range(9):                           # houses
        a, b, s = x + w * (i + .1) / 9, y + h * (.86 + .05 * (i % 2)), w / 11
        roof = ("#8c4a3a", "#6b4a5c", "#7a5a34")[i % 3]
        if i != 4:
            c.create_rectangle(a, b - s * .75, a + s, b, fill=("#54465c", "#4a4058")[i % 2], outline=INK, tags=tag)
            c.create_polygon(a - 5, b - s * .75, a + s / 2, b - s * 1.4, a + s + 5, b - s * .75, fill=roof, outline=INK, tags=tag)
            for k in (.2, .6):
                c.create_rectangle(a + s * k, b - s * .5, a + s * (k + .2), b - s * .25, fill="#ffcf6b" if rnd.random() < .75 else "#2b2640", outline=INK, tags=tag)
    a, b, s = x + w * .5, y + h * .88, w * .055      # the tower
    c.create_polygon(a - s, b, a - s * .8, b - h * .52, a + s * .8, b - h * .52, a + s, b, fill="#6b5f7c", outline=INK, tags=tag)
    c.create_rectangle(a - s * .5, b - h * .49, a + s * .5, b - h * .33, fill="#1c1830", outline=INK, tags=tag)
    c.create_line(a, b - h * .49, a + 3, b - h * .39, fill="#c9b26b", width=2, tags=tag)
    c.create_polygon(a - s * 1.1, b - h * .52, a, b - h * .70, a + s * 1.1, b - h * .52, fill="#8c4a3a", outline=INK, tags=tag)
    for i in range(16):                          # the Hush, creeping in
        a, b = x + w * i / 16, y + h * (.95 + .02 * (i % 3))
        c.create_oval(max(x, a - 10), b - 14, min(x + w, a + w / 11), y + h, fill=("#8d8aa0", "#a19eb2")[i % 2], outline="", tags=tag)


def draw_town(c, tag="view"):
    """The town picture, in the same place as the dungeon view."""
    x, y, w, h = VIEW
    _hollow(c, x, y, w, h, tag)
    c.create_rectangle(x - 2, y - 2, x + w + 2, y + h + 2, outline=EDGE, width=4, tags=tag)


def draw_title(c, tag="bg"):
    """The whole title picture with the game's name. Leave y 400 to 600 for buttons."""
    _hollow(c, 0, 0, W, H, tag)
    for d, color in ((3, INK), (0, GOLD)):
        c.create_text(W / 2 + d, 28 + d, text="THE BELLS OF", font=("DejaVu Serif", 24, "bold"), fill=color, tags=tag)
        c.create_text(W / 2 + d, 74 + d, text="KESTREL HOLLOW", font=("DejaVu Serif", 46, "bold"), fill=color, tags=tag)
    for i, kind in enumerate(("Warden", "Thornblade", "Bellwright", "Lampwright")):
        draw_figure(c, kind, (130, 250, 710, 830)[i], 590, 150, tag)
