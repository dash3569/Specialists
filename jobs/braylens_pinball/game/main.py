#!/usr/bin/env python3
"""Braylen's North Pole Pinball. Start with: python3 main.py  (add --window for a window instead of full screen)

The rules and the ball are in table.py. The pictures and sounds in assets/ were made by the programs in ../art/.
"""
import json
import math
import os
import random
import shutil
import sys
import time
import tkinter as tk
from tkinter import font as tkfont

import table as T
from soundkit import Sounds

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "braylens_pinball.json")
SIDE = 460                    # how wide the village is on each side of the table, in units
NIGHT = "#0a0e34"
# Simple stand-ins, used only if a sound file is missing.
SOUNDS = {"flip": [("volume", .2), ("tone", 190, .05, "sine")], "launch": [("volume", .3), ("sweep", 400, 1200, .3, "sine")],
          "bonus": [("volume", .4), ("notes", "G5 B5 D6 G6", .15, "sine")], "lost": [("volume", .3), ("notes", "B4 G4", .25, "sine")],
          "music": [("volume", .12), ("notes", "B4 - D5 G5 - E5 E5 G5 C6 A5 - -", .5, "sine")]}
for _n, _hz in (("ramp", 600), ("prize", 1400), ("sling", 150), ("lane", 990), ("gift", 1100), ("spin", 1500), ("hole", 400), ("kickout", 700)):
    SOUNDS[_n] = [("volume", .25), ("tone", _hz, .1, "sine")]
for _i, _n in enumerate(("G5", "A5", "B5", "D6", "E6", "G6")):
    SOUNDS[f"pup{_i}"] = [("volume", .35), ("notes", _n, .4, "sine")]


def load_high_score():
    try:
        with open(SAVE_FILE) as f:
            return max(0, int(json.load(f).get("high_score", 0)))
    except (OSError, ValueError, AttributeError, TypeError):
        return 0


def save_high_score(value):
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE + ".new", "w") as f:
            json.dump({"high_score": value}, f)
        os.replace(SAVE_FILE + ".new", SAVE_FILE)
    except OSError:
        pass


class BellSounds(Sounds):
    """The sound kit, playing the ready-made files in assets/sounds."""

    def __init__(self, root):
        super().__init__(root, SOUNDS)
        for name in SOUNDS:
            source = os.path.join(ASSETS, "sounds", name + ".wav")
            try:
                size = os.path.getsize(source)
                shutil.copyfile(source, os.path.join(self.folder, name + ".wav"))
                self.lengths[name] = (size - 44) / 2 / 22050
            except OSError:
                pass


class Snow:
    """Flakes falling down one canvas."""

    def __init__(self, game, canvas, width, count):
        self.canvas, self.width = canvas, width
        self.flakes = []
        for _ in range(count):
            size = random.choice((0, 0, 1, 1, 2))
            x, y = random.uniform(0, width), random.uniform(0, 900 * game.s)
            item = canvas.create_image(x, y, image=game.pic(f"flake{size}"))
            self.flakes.append([item, x, y, (18 + 12 * size) * game.s, random.uniform(0, 6)])
        self.bottom = 900 * game.s + 10

    def move(self, dt, now):
        for f in self.flakes:
            f[2] += f[3] * dt
            if f[2] > self.bottom:
                f[1], f[2] = random.uniform(0, self.width), -10
            self.canvas.coords(f[0], f[1] + 9 * math.sin(now * .7 + f[4]), f[2])


class Sparks:
    """Stars and fireworks: little pictures that fly, fall and vanish."""

    def __init__(self, game, canvas):
        self.game, self.canvas, self.bits = game, canvas, []

    def burst(self, x, y, names, count, speed, life, fall, start=0):
        s = self.game.s
        for i in range(count):
            a = math.tau * i / count + random.uniform(-.15, .15)
            v = speed * random.uniform(.55, 1) * s
            name = random.choice(names)
            bx, by = (x + start * math.cos(a)) * s, (y + start * math.sin(a)) * s
            item = self.canvas.create_image(bx, by, image=self.game.pic(name + "_1"), tags="spark")
            self.bits.append([item, bx, by, v * math.cos(a), v * math.sin(a), life * random.uniform(.7, 1), name, fall * s, False])
        self.canvas.tag_raise("box")
        self.canvas.tag_raise("message")

    def move(self, dt):
        keep = []
        for b in self.bits:
            b[5] -= dt
            if b[5] <= 0:
                self.canvas.delete(b[0])
                continue
            b[3] *= 1 - 1.4 * dt
            b[4] += b[7] * dt - 1.4 * b[4] * dt
            b[1] += b[3] * dt
            b[2] += b[4] * dt
            self.canvas.coords(b[0], b[1], b[2])
            if b[5] < .3 and not b[8]:
                b[8] = True
                self.canvas.itemconfig(b[0], image=self.game.pic(b[6] + "_0"))
            keep.append(b)
        self.bits = keep

    def clear(self):
        self.canvas.delete("spark")
        self.bits = []


class Game:
    def __init__(self, root, windowed=False):
        self.root = root
        root.title("Braylen's North Pole Pinball")
        root.configure(bg=NIGHT, cursor="arrow" if windowed else "none")
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        room = sh - 80 if windowed else sh
        self.folder, self.s = ("big", 1.2) if room >= 1080 else ("small", 0.8)
        if windowed:
            sw, sh = min(sw, round(1600 * self.s)), round(900 * self.s)
            root.geometry(f"{sw}x{sh}")
            root.resizable(False, False)
        else:
            root.geometry(f"{sw}x{sh}+0+0")
            root.attributes("-fullscreen", True)
        self.pics = {}
        self.size = (sw, sh)
        self.table = T.Table(load_high_score())
        self.sounds = BellSounds(root)
        self.screen = "title"
        self.paused = False
        self.reset_done = False
        self.held, self.letting_go = set(), {}
        self.shown = {}
        self.build()
        root.bind("<KeyPress>", self.key_down)
        root.bind("<KeyRelease>", self.key_up)
        root.bind("<FocusOut>", self.lost_focus)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.focus_force()
        self.last = time.perf_counter()
        self.left_over = 0.0
        self.frame = 0
        self.sounds.start_music("music")
        self.tick()

    # ---- pictures and layout
    def pic(self, name):
        if name not in self.pics:
            try:
                self.pics[name] = tk.PhotoImage(file=os.path.join(ASSETS, self.folder, name + ".png"))
            except tk.TclError:                      # a missing picture must not stop the game
                image = tk.PhotoImage(width=24, height=24)
                image.put("#d04050", to=(0, 0, 24, 24))
                self.pics[name] = image
        return self.pics[name]

    def build(self):
        s, (sw, sh) = self.s, self.size
        tw, side, high = round(T.WIDTH * s), round(SIDE * s), round(900 * s)
        x0, y0 = (sw - tw) // 2, max(0, (sh - high) // 2)
        make = lambda w: tk.Canvas(self.root, width=w, height=high, bg=NIGHT, highlightthickness=0, bd=0)
        self.left, self.mid, self.right = make(side), make(tw), make(side)
        self.left.place(x=x0 - side, y=y0)
        self.right.place(x=x0 + tw, y=y0)
        self.mid.place(x=x0, y=y0)
        for canvas, name in ((self.left, "left"), (self.mid, "table"), (self.right, "right")):
            canvas.create_image(0, 0, image=self.pic(name), anchor="nw")
        self.tree = self.mid.create_image(210 * s, 490 * s, image=self.pic("tree_b"), anchor="nw", state="hidden")
        self.snow = [Snow(self, self.left, side, 22), Snow(self, self.mid, tw, 14), Snow(self, self.right, side, 22)]

        family = next((f for f in ("Ubuntu", "Cantarell", "DejaVu Sans") if f in tkfont.families(self.root)), "Helvetica")
        big, medium = (family, -round(50 * s), "bold"), (family, -round(34 * s), "bold")

        def number(canvas, x, y, font, colour):
            return [canvas.create_text(x * s + d, y * s + d, text="0", font=font, fill=c) for d, c in ((3, "#0a0620"), (0, colour))]
        self.score_text = number(self.left, 230, 284, big, "#ffffff")
        self.high_text = number(self.left, 230, 446, medium, "#ffe28a")
        self.bells = [self.right.create_image((230 + (i - 1) * 74) * s, 284 * s, image=self.pic("bell")) for i in range(3)]
        self.mute_text = self.right.create_text(230 * s, 548 * s, text="", font=(family, -round(22 * s), "bold"), fill="#ffffff")

        m = self.mid
        self.letters = [m.create_image(x * s, y * s, image=self.pic(f"letter{i}"), state="hidden") for i, (_, x, y) in enumerate(T.LETTERS)]
        self.hole = m.create_image(T.HOLE[0] * s, T.HOLE[1] * s, image=self.pic("hole"), state="hidden")
        self.gifts = [m.create_image(x * s, (y - 2) * s, image=self.pic(f"gift{i}")) for i, (x, y) in enumerate(T.GIFTS)]
        self.slings = [m.create_image((a[0] + c[0]) / 2 * s, (a[1] + c[1]) / 2 * s, image=self.pic(f"sling{i}"), state="hidden") for i, (a, _, c) in enumerate(T.SLINGS)]
        self.sling_glow = [0.0, 0.0]
        sx, sy, _ = T.SPINNER
        self.spinner = m.create_image(sx * s, sy * s, image=self.pic("spin0_0"))
        for i in range(12):
            self.pic(f"spin{i // 6}_{i % 6}")
        self.pups = [m.create_image(x * s, y * s, image=self.pic(f"pup{i}_off")) for i, (_, x, y) in enumerate(T.PUPS)]
        self.bump = [0.0] * 6
        for i in range(6):
            for look in ("on", "off_big", "on_big"):
                self.pic(f"pup{i}_{look}")
        self.gate = m.create_line(*[v * s for v in T.GATE[:4]], width=6 * s, fill="#ffd25a", capstyle="round", state="hidden")
        self.shadow = m.create_image(0, 0, image=self.pic("shadow"))
        self.flippers = [m.create_image(T.PIVOTS[i][0] * s, T.PIVOTS[i][1] * s, image=self.pic(f"flip{i}_0")) for i in (0, 1)]
        self.ball = m.create_image(0, 0, image=self.pic("ball"))
        self.ramps = [m.create_image(r.box()[0] * s, r.box()[1] * s, image=self.pic(f"ramp{i}"), anchor="nw") for i, r in enumerate(T.RAMPS)]
        self.arrows = [m.create_image(r.at(33)[0] * s, r.at(33)[1] * s, image=self.pic(f"arrows{i}"), state="hidden") for i, r in enumerate(T.RAMPS)]
        self.popups, self.small_font = [], (family, -round(22 * s), "bold")
        for i in (0, 1):
            for j in range(9):
                self.pic(f"flip{i}_{j}")
        for kind, n in (("star", 3), ("spark", 5)):
            for i in range(n):
                self.pic(f"{kind}{i}_0"), self.pic(f"{kind}{i}_1")

        def message(name, *parts):
            for part, y in parts:
                m.create_image(T.MIDDLE * s, y * s, image=self.pic(part), tags=("message", name), state="hidden")
        message("launch", ("msg_launch", 610))
        # the ball is still in play during this one, so it goes beside the table, never over it
        self.great = [(c, c.create_image(230 * s, 640 * s, image=self.pic(part), tags="message", state="hidden"))
                      for c, part in ((self.left, "msg_great1"), (self.right, "msg_great2"))]
        message("lost", ("msg_lost", 560))
        message("over", ("msg_over", 470))
        message("paused", ("msg_paused", 560))
        self.notes = []
        for y in (548, 590, 632, 674):
            back = m.create_text(T.MIDDLE * s + 2, y * s + 2, text="", font=(family, -round(25 * s), "bold"), fill="#12082c", tags="message", state="hidden")
            front = m.create_text(T.MIDDLE * s, y * s, text="", font=(family, -round(25 * s), "bold"), fill="#ffffff", tags="message", state="hidden")
            self.notes.append((back, front))
        self.note_box = m.create_rectangle(64 * s, 415 * s, 568 * s, 705 * s, fill="#1c1650", outline="#ffd25a", width=4, state="hidden", tags="box")
        m.tag_raise("message")
        self.sparks = [Sparks(self, c) for c in (self.left, self.mid, self.right)]
        self.next_rocket = 0.0

        # the title page lies on top of everything
        wide = round(1600 * s)
        self.title = make(wide)
        self.title_x = (sw - wide) // 2
        self.title_y = y0
        self.title.place(x=self.title_x, y=y0)
        self.title.create_image(0, 0, image=self.pic("title"), anchor="nw")
        self.snow.append(Snow(self, self.title, wide, 34))
        self.title_pups = [self.title.create_image((175 + i * 250) * s, (440 + (18 if i % 2 else 0)) * s, image=self.pic(f"title_lit_{i}"), state="hidden") for i in range(6)]
        self.press = self.title.create_image(800 * s, 832 * s, image=self.pic("msg_space"))

    # ---- keys. Holding a key makes the computer send release/press pairs: wait a moment before believing a release.
    def key_down(self, event):
        key = event.keysym.lower() if len(event.keysym) == 1 else event.keysym
        if key in self.letting_go:
            self.root.after_cancel(self.letting_go.pop(key))
        if key in self.held:
            return
        self.held.add(key)
        self.pressed(key)

    def key_up(self, event):
        key = event.keysym.lower() if len(event.keysym) == 1 else event.keysym
        if key in self.letting_go:
            self.root.after_cancel(self.letting_go.pop(key))
        self.letting_go[key] = self.root.after(25, self.let_go, key)

    def let_go(self, key):
        self.letting_go.pop(key, None)
        self.held.discard(key)
        if key in ("Control_L", "Control_R"):
            self.table.flip(0 if key == "Control_L" else 1, False)

    def lost_focus(self, event):
        if event.widget is self.root:
            for key in list(self.held):
                self.let_go(key)

    def pressed(self, key):
        t = self.table
        if key == "Escape":
            if self.screen == "play" and t.phase != "over" and not self.paused:
                self.paused = True                     # the first Escape only pauses, in case it was a slip
            else:
                self.quit()
        elif key == "m":
            if not self.sounds.toggle_mute():
                self.sounds.start_music("music")
        elif self.screen == "title":
            if key == "space":
                self.start()
        elif key == "p":
            if t.phase != "over":
                self.paused = not self.paused
        elif self.paused:
            return
        elif key in ("Control_L", "Control_R") and t.phase != "over":
            t.flip(0 if key == "Control_L" else 1, True)
        elif key == "space":
            if t.phase == "over":
                self.start()
            else:
                t.launch()
        elif key == "h" and t.phase == "over":
            t.high_score = 0
            self.reset_done = True
            save_high_score(0)

    def start(self):
        self.screen = "play"
        self.reset_done = self.new_best = False
        for sparks in self.sparks:
            sparks.clear()
        self.mid.delete("popup")
        self.popups = []
        self.table.new_game()
        self.title.place_forget()

    def quit(self):
        self.keep_best()
        self.sounds.close()
        self.root.destroy()

    def keep_best(self):
        if not self.reset_done and self.table.score > self.table.high_score:
            self.table.high_score = self.table.score
            save_high_score(self.table.score)
            return True
        return False

    # ---- the game loop
    def tick(self):
        now = time.perf_counter()
        dt = min(.05, now - self.last)
        self.last = now
        self.frame += 1
        if self.screen == "title":
            self.draw_title(dt, now)
        else:
            if not self.paused:
                self.left_over += dt * T.STEPS
                while self.left_over >= 1:
                    self.left_over -= 1
                    self.table.step()
                self.happenings()
                self.effects(dt, now)
            self.draw(now)
        spent = (time.perf_counter() - now) * 1000
        self.root.after(max(2, round(16 - spent)), self.tick)

    def happenings(self):
        events, self.table.events = self.table.events, []
        for event in events:
            what = event[0]
            if what == "pup":
                i = event[1]
                self.bump[i] = .34
                self.sounds.play(f"pup{i}")
                self.sparks[1].burst(T.PUPS[i][1], T.PUPS[i][2], ("star0", "star1", "star2"), 9, 190, .75, 160, T.PUP_R)
            elif what in ("flip", "launch", "bonus", "lost"):
                self.sounds.play(what)
                if what == "bonus":
                    self.next_rocket = 0.0
            elif what == "points":
                self.popup(event[1], event[2], event[3])
            elif what in ("sling", "gift", "spin", "hole", "kickout"):
                self.sounds.play(what)
                if what == "sling":
                    self.sling_glow[event[1]] = .18
                elif what == "gift":
                    self.sparks[1].burst(*T.GIFTS[event[1]], ("star0", "star1"), 6, 150, .6, 160)
            elif what == "letter":
                self.sounds.play("lane")
            elif what == "ramp":
                self.sounds.play("ramp")
            elif what in ("joy", "all_gifts", "over_the_top"):
                self.sounds.play("prize")
                x, y = (320, 90) if what == "joy" else T.GIFTS[1] if what == "all_gifts" else T.RAMPS[event[1]].at(T.RAMPS[event[1]].top)[:2]
                self.sparks[1].burst(x, y, ("star0", "star1", "star2"), 16, 230, .9, 160)
            elif what == "over":
                self.new_best = self.keep_best()

    def popup(self, points, x, y):
        """A little "+500" that floats up."""
        s = self.s
        items = [self.mid.create_text(x * s + d, y * s + d, text=f"+{points:,}", font=self.small_font, fill=c, tags="popup")
                 for d, c in ((2, "#12082c"), (0, "#fff0a0"))]
        self.popups.append([items, 1.1])
        self.mid.tag_raise("box")
        self.mid.tag_raise("message")

    def effects(self, dt, now):
        for p in self.popups:
            p[1] -= dt
            for item in p[0]:
                if p[1] <= 0:
                    self.mid.delete(item)
                else:
                    self.mid.move(item, 0, -34 * dt * self.s)
        self.popups = [p for p in self.popups if p[1] > 0]
        self.sling_glow = [max(0.0, g - dt) for g in self.sling_glow]
        if self.table.party > .8:
            self.next_rocket -= dt
            if self.next_rocket <= 0:
                self.next_rocket = .3
                which = self.frame % 3
                x = random.uniform(80, 410) if which != 1 else random.uniform(90, 480)
                colours = random.sample([f"spark{i}" for i in range(5)], 2)
                self.sparks[which].burst(x, random.uniform(70, 330), colours, 20, 260, 1.2, 110)
        for sparks in self.sparks:
            sparks.move(dt)
        self.snow[1].move(dt, now)
        side = 0 if self.frame % 2 else 2               # the two sides take turns, to keep things quick
        self.snow[side].move(dt * 2, now)
        self.bump = [max(0.0, b - dt) for b in self.bump]

    def change(self, canvas, item, **options):
        """itemconfig, but only when something is different, so nothing is redrawn for no reason."""
        key = (id(canvas), item)
        if self.shown.get(key) != options:
            self.shown[key] = options
            canvas.itemconfig(item, **options)

    def draw(self, now):
        t, s, m = self.table, self.s, self.mid
        for i in range(6):
            lit, look = i in t.lit, ""
            if t.party > 0:
                lit = int(now * 6 + i) % 2 == 0
            if self.bump[i] > 0:
                lit = int(self.bump[i] / .07) % 2 == 0
                look = "_big" if self.bump[i] > .12 else ""
            self.change(m, self.pups[i], image=self.pic(f"pup{i}_{'on' if lit else 'off'}{look}"))
        for i in (0, 1):
            step = round((t.angles[i] - T.REST) / (T.RAISED - T.REST) * 8)
            self.change(m, self.flippers[i], image=self.pic(f"flip{i}_{step}"))
        hide = "hidden" if t.phase in ("lost", "over") else "normal"
        self.change(m, self.ball, state=hide)
        self.change(m, self.shadow, state=hide)
        m.coords(self.ball, t.x * s, t.y * s)
        m.coords(self.shadow, (t.x + 4) * s, (t.y + 7) * s)
        riding = t.ramp is not None
        if self.shown.get("riding") != riding:                # over the ramps while riding one, under them if not
            self.shown["riding"] = riding
            if riding:
                m.tag_raise(self.shadow, self.arrows[1])
                m.tag_raise(self.ball, self.shadow)
            else:
                m.tag_lower(self.ball, self.ramps[0])
                m.tag_lower(self.shadow, self.ball)
        joy = any(e == "letter" for e, _ in (w for w in t.wait if isinstance(w, tuple)))
        for i in range(3):
            self.change(m, self.letters[i], state="normal" if i in t.letters or (joy and not t.letters and int(now * 10) % 2) else "hidden")
            self.change(m, self.gifts[i], state="normal" if i in t.gifts else "hidden")
        for i in (0, 1):
            self.change(m, self.slings[i], state="normal" if self.sling_glow[i] > 0 else "hidden")
            beat = 8 if t.ramp == i else 1.6
            self.change(m, self.arrows[i], state="normal" if (now * beat + i * .5) % 1 < .5 else "hidden")
        self.change(m, self.hole, state="normal" if t.in_hole > 0 and int(now * 8) % 2 == 0 else "hidden")
        face = math.cos(t.spin_turn * math.tau)
        self.change(m, self.spinner, image=self.pic(f"spin{0 if face > 0 else 1}_{min(5, int((1 - abs(face)) * 5.99))}"))
        self.change(m, self.gate, state="normal" if t.gate else "hidden")
        self.change(m, self.tree, state="normal" if int(now * 1.4) % 2 else "hidden")
        for item in self.score_text:
            self.change(self.left, item, text=f"{t.score:,}")
        for item in self.high_text:
            self.change(self.left, item, text=f"{t.high_score if self.reset_done else max(t.high_score, t.score):,}")
        for i, bell in enumerate(self.bells):
            self.change(self.right, bell, state="normal" if i < t.balls else "hidden")
        self.change(self.right, self.mute_text, text="SOUND OFF" if self.sounds.is_muted() else "")

        if self.paused:
            message = "paused"
        elif t.phase == "over":
            message = "over"
        elif t.phase == "lost":
            message = "lost"
        elif t.phase == "ready":
            message = "launch" if now % 1.1 < .8 else ""
        else:
            message = ""
        for name in ("launch", "lost", "over", "paused"):
            self.change(m, name, state="normal" if name == message else "hidden")
        for canvas, item in self.great:
            self.change(canvas, item, state="normal" if t.party > 0 and (t.party < 3 or now % .5 < .36) else "hidden")
        lines = []
        if message == "over":
            lines = [f"Score  {t.score:,}", ("New high score!  " if self.new_best and not self.reset_done else "High score  ") + f"{t.high_score:,}",
                     "Press SPACE to play again", "High score reset" if self.reset_done else "Press H to reset the high score"]
        elif message == "paused":
            lines = ["", "", "P to play on", "Esc to quit"]
        if message in ("over", "paused"):
            m.coords(self.note_box, 64 * s, (415 if message == "over" else 490) * s, 568 * s, 705 * s)
        self.change(m, self.note_box, state="normal" if message in ("over", "paused") else "hidden")
        for i, pair in enumerate(self.notes):
            for item in pair:
                self.change(m, item, text=lines[i] if lines else "", state="normal" if lines else "hidden")

    def draw_title(self, dt, now):
        if self.frame % 2:
            self.snow[3].move(dt * 2, now)
        which = int(now * 2.2) % 6
        for i, item in enumerate(self.title_pups):
            self.change(self.title, item, state="normal" if i == which else "hidden")
        self.change(self.title, self.press, state="normal" if now % 1.2 < .85 else "hidden")


def main():
    root = tk.Tk(className="Braylen's Pinball")
    Game(root, windowed="--window" in sys.argv)
    root.mainloop()


if __name__ == "__main__":
    main()
