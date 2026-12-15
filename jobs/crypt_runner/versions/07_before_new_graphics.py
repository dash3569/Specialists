"""Crypt Runner: a top-down dungeon action game. Standard library only."""
import json
import math
import os
import random
import time
import tkinter as tk
from collections import deque

from soundkit import Sounds

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "crypt_runner.json")


def load_high_score():
    try:
        with open(SAVE_FILE) as f:
            return int(json.load(f).get("high_score", 0))
    except (OSError, ValueError, AttributeError, TypeError):
        return 0


def save_high_score(value):
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE, "w") as f:
            json.dump({"high_score": value}, f)
    except OSError:
        pass


# ---------- look ----------
VOID = "#0a0a0f"
STONE = "#2a2a35"
STONE_LIGHT = "#3d3d4a"
HERO = "#4488ff"
HERO_GLOW = "#66aaff"
GHOUL = "#8b4513"
WRAITH = "#9933cc"
FIRE = "#ff6600"
FIRE_CORE = "#ffaa00"
GOLD = "#ffcc00"
GREEN = "#44cc44"
PURPLE = "#cc44ff"
RED = "#ff3333"
TEXT = "#cccccc"
SPAWNER = "#ff4444"
PANEL = "#1a1a22"
FONT = "DejaVu Sans Mono"

TILE = 25
COLS, ROWS = 32, 22
FIELD_W, FIELD_H = COLS * TILE, ROWS * TILE
BAR_H = 50
WIN_W, WIN_H = FIELD_W, FIELD_H + BAR_H

# ---------- rules of the game (speeds in pixels per second, times in seconds) ----------
MAX_HEALTH = 1000
LOW_HEALTH = 200
HERO_SPEED = 170
HERO_SIZE = 8                # half the width of the hero's collision box
DRAIN_EVERY = 0.5
CONTACT_DAMAGE = 10
CONTACT_EVERY = 0.5          # per monster
FOOD_HEALTH = 100
TREASURE_POINTS = 100
MONSTER_POINTS = 10
SPAWNER_POINTS = 50
SPAWNER_HITS = 3
SPAWN_EVERY = 3.0
MAX_MONSTERS = 12
MAX_BOLTS = 3
BOLT_SPEED = 400
BOLT_RANGE = 230
BOLT_EVERY = 0.22            # shortest time between shots while Space is held
ROUND_SPEEDUP = 1.25         # monsters get this much faster each time the levels start over
MONSTERS = {
    "ghoul": {"hits": 1, "speed": 55},
    "wraith": {"hits": 2, "speed": 100},
}
WRAITH_CHANCE = [0.15, 0.35, 0.55]    # one per level

SOUNDS = {
    "shoot": [("volume", 0.4), ("sweep", 800, 400, 0.08)],
    "hit": [("volume", 0.5), ("noise", 0.1, "mid")],
    "pickup": [("volume", 0.5), ("sweep", 400, 800, 0.1)],
    "door": [("volume", 0.5), ("sweep", 200, 600, 0.15)],
    "monster_die": [("volume", 0.5), ("sweep", 300, 100, 0.12)],
    "bomb": [("volume", 0.6), ("noise", 0.3, "low"), ("sweep", 100, 50, 0.2)],
    "hurt": [("volume", 0.4), ("sweep", 200, 100, 0.1)],
    "gameover": [("volume", 0.6), ("notes", "C4 A3 F3 D3 - C3", 0.2)],
    "music": [("volume", 0.2), ("notes", "C4 E4 G4 C5 G4 E4 C4 - E4 G4 C5 G5 C5 G5 E4 C4 -", 0.25, "triangle")],
}

# Each hero has its own table like this one, so a second hero only needs another table.
HERO_1_CONTROLS = {
    "up": ("up", "w"),
    "down": ("down", "s"),
    "left": ("left", "a"),
    "right": ("right", "d"),
    "shoot": ("space",),
    "bomb": ("e",),
}
GAME_CONTROLS = {
    "p": "pause",
    "return": "restart",
    "kp_enter": "restart",
    "h": "reset_high_score",
    "m": "mute",
}

# ---------- levels ----------
# # wall  . floor  P start  G spawner  F food  K key  D locked door  T treasure  X exit  B bomb potion
# Touching D tiles are one door: one key opens them all.
LEVELS = [
    [
        "################################",
        "#P.......#T.........G...#...X..#",
        "#........#..............#......#",
        "#######..####..#..####..#..#####",
        "#.T...#........#..#.....#......#",
        "#.....#........#..#.....#......#",
        "#..#..##########..#..####..#...#",
        "#.....#...........#.....#......#",
        "#.....#.........F.#.....#......#",
        "#..#..#..#######..#..#..#..#...#",
        "#..#..#T.......#........#..#...#",
        "#..#..#...F....#........#..#...#",
        "#..##########..####..#..#..#####",
        "#.......F#.....#..#K....#......#",
        "#........#.....#..#.....#......#",
        "#..####..#DD####..#######..#...#",
        "#....F#.....#...G.......#..#...#",
        "#.....#.....#...........#.B#...#",
        "####..#######..#..#..#..#..#...#",
        "#....T....T....#...............#",
        "#..............#...............#",
        "################################",
    ],
    [
        "################################",
        "#P....#F.......#..#......T.....#",
        "#.....#........#..#............#",
        "####..#..####..#..#..####..#####",
        "#..#F.........T#..#.....#..D...#",
        "#..#...........#..#.....#T.D...#",
        "#..#######..####..#..#..####...#",
        "#.....#K.#..#...F.......#......#",
        "#.....#..#..#......B....#......#",
        "#..#..#..#..#..#..#..#..#..#...#",
        "#..#.....#..#..#......X.#..#...#",
        "#..#.....#.G#.B#........#..#...#",
        "#..#######..#..#..#..####..#...#",
        "#...F.#.K...#...G.#..#.....#...#",
        "#.....#.....#T....#..#.....#...#",
        "#..#..#..#..##########..####...#",
        "#...T.#.....D.F#......T....#...#",
        "#.....#.....D..#...........#...#",
        "#..#..#######..#..#..#..#..#...#",
        "#..#..............#........#...#",
        "#..#..............#...G....#...#",
        "################################",
    ],
    [
        "################################",
        "#P...T....F.#.......F#......X..#",
        "#...........#........#.........#",
        "####..#..#..####..#..#..#..#...#",
        "#..#.....#...K.#T.#.....#......#",
        "#K.#.....#.T...#..#.....#......#",
        "#..#######..#..#..#..#..########",
        "#........#.....#........#.G....#",
        "#T.......#B...G#........#...F..#",
        "#..#######..####..#######..#...#",
        "#..D........#...T.D...T....#...#",
        "#..D....F...#.....D........#...#",
        "#..##########..#..##########...#",
        "#...........#..............#...#",
        "#.......F.G.#..............#...#",
        "#..#..#..#..#..#..##########...#",
        "#.....#..#.T#.....#........#...#",
        "#.....#.B#..#...G.#....K...#...#",
        "#..#..#..#..#######DD####..#...#",
        "#........#...F.......#.........#",
        "#........#...........#.........#",
        "################################",
    ],
]


# ---------- drawing ----------
def circle(canvas, x, y, r, tags, **options):
    options.setdefault("outline", "")
    canvas.create_oval(x - r, y - r, x + r, y + r, tags=tags, **options)


def draw_wall(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=STONE, outline="", tags="level")
    canvas.create_rectangle(x, y, x + TILE, y + 2, fill=STONE_LIGHT, outline="", tags="level")
    canvas.create_rectangle(x, y + 2, x + 2, y + TILE, fill=STONE_LIGHT, outline="", tags="level")


def draw_food(canvas, x, y, tags):
    circle(canvas, x, y, 10, tags, fill="#0f240f")
    circle(canvas, x, y, 6, tags, fill=GREEN, outline="#228822", width=2)
    canvas.create_oval(x - 2, y - 3, x + 1, y, fill="#88ff88", outline="", tags=tags)


def draw_treasure(canvas, x, y, tags):
    circle(canvas, x, y, 11, tags, fill="#2a230a")
    circle(canvas, x, y, 6, tags, fill=GOLD, outline="#cc9900", width=2)
    circle(canvas, x, y, 2, tags, fill="#fff0a0")
    for dx, dy in ((-8, -8), (8, -8), (-8, 8), (8, 8)):
        circle(canvas, x + dx, y + dy, 1, tags, fill=GOLD)


def draw_key(canvas, x, y, tags):
    circle(canvas, x, y, 11, tags, fill="#2a230a")
    circle(canvas, x, y - 4, 4, tags, fill="#2a230a", outline=GOLD, width=2)
    canvas.create_line(x, y, x, y + 8, fill=GOLD, width=2, tags=tags)
    canvas.create_line(x, y + 4, x + 4, y + 4, fill=GOLD, width=2, tags=tags)
    canvas.create_line(x, y + 7, x + 4, y + 7, fill=GOLD, width=2, tags=tags)


def draw_potion(canvas, x, y, tags):
    circle(canvas, x, y, 11, tags, fill="#240f2c")
    canvas.create_rectangle(x - 2, y - 9, x + 2, y - 4, fill="#ee88ff", outline="", tags=tags)
    circle(canvas, x, y + 1, 6, tags, fill=PURPLE, outline="#9933cc", width=2)
    canvas.create_arc(x - 4, y - 3, x + 4, y + 5, start=0, extent=180, fill="#ee88ff", outline="", tags=tags)


def draw_door(canvas, x, y, tags):
    canvas.create_rectangle(x - 12, y - 12, x + 12, y + 12, fill="#4a3210", outline=GOLD, width=2, tags=tags)
    circle(canvas, x, y - 2, 3, tags, fill=GOLD)
    canvas.create_rectangle(x - 1, y, x + 1, y + 6, fill=GOLD, outline="", tags=tags)


def draw_exit(canvas, x, y, tags):
    circle(canvas, x, y, 12, tags, fill="#1c0c28")
    circle(canvas, x, y, 10, tags, fill="#1a0a2a", outline=PURPLE, width=3)
    circle(canvas, x, y, 7, tags, fill="#2a1a3a", outline="#6633aa")
    circle(canvas, x, y, 3, tags, fill="#4422aa")


ITEM_DRAWING = {"F": draw_food, "T": draw_treasure, "K": draw_key, "B": draw_potion,
                "D": draw_door, "X": draw_exit}


def draw_hero(canvas, hero, flashing):
    x, y = hero["x"], hero["y"]
    circle(canvas, x, y, 13, "moving", fill="#101c34")
    circle(canvas, x, y, 10, "moving", fill=RED if flashing else HERO, outline=STONE_LIGHT, width=2)
    canvas.create_oval(x - 7, y - 7, x + 2, y + 2, fill="#ff8888" if flashing else HERO_GLOW, outline="",
                       tags="moving")
    circle(canvas, x + hero["face_x"] * 6, y + hero["face_y"] * 6, 2.5, "moving", fill="white")


def draw_monster(canvas, m, now):
    x, y = m["x"], m["y"]
    if m["kind"] == "ghoul":
        x += math.sin(now * 8 + m["phase"]) * 1.2
        circle(canvas, x, y, 8, "moving", fill=GHOUL, outline="#5a2d0c", width=2)
        eye, size = RED, 1.6
    else:
        circle(canvas, x, y, 10.5 + math.sin(now * 5 + m["phase"]), "moving", outline="#bb66dd", width=2)
        circle(canvas, x, y, 8, "moving", fill=WRAITH if m["hits"] > 1 else "#5c1f7a", outline="#6622aa", width=2)
        eye, size = "white", 1.6
    circle(canvas, x - 3, y - 2, size, "moving", fill=eye)
    circle(canvas, x + 3, y - 2, size, "moving", fill=eye)


def draw_spawner(canvas, s, now):
    x, y = s["x"], s["y"]
    beat = (now * 0.8 + s["phase"]) % 1.0
    circle(canvas, x, y, 10 + 6 * beat, "moving", outline="#aa2c2c" if beat < 0.5 else "#551a1a")
    circle(canvas, x, y, 10, "moving", fill=SPAWNER, outline="#cc2222", width=2)
    circle(canvas, x, y, 5 + math.sin(now * 5 + s["phase"]), "moving", fill="#881111")
    for i in range(s["hits"]):          # one spark for each hit it can still take
        circle(canvas, x - 5 + i * 5, y - 14, 1.5, "moving", fill=FIRE_CORE)


def draw_bolt(canvas, b):
    for i, colour in ((3, "#4a1e00"), (2, "#8a3800"), (1, "#c45000")):
        circle(canvas, b["x"] - b["dx"] * 5 * i, b["y"] - b["dy"] * 5 * i, 4 - i * 0.8, "moving", fill=colour)
    circle(canvas, b["x"], b["y"], 4, "moving", fill=FIRE)
    circle(canvas, b["x"], b["y"], 2, "moving", fill=FIRE_CORE)


def draw_explosion(canvas, e):
    grow = e["age"] / e["life"]
    r = e["size"] * (0.4 + 0.6 * grow)
    circle(canvas, e["x"], e["y"], r, "moving", outline="#aa2200" if grow < 0.6 else "#440000", width=2)
    if grow < 0.75:
        circle(canvas, e["x"], e["y"], r * 0.7 * (1 - grow), "moving", fill=FIRE)
        circle(canvas, e["x"], e["y"], r * 0.4 * (1 - grow), "moving", fill="#ffee99")


# ---------- the game ----------
def new_hero(controls):
    return {"controls": controls, "x": 0.0, "y": 0.0, "face_x": 1.0, "face_y": 0.0,
            "health": MAX_HEALTH, "score": 0, "keys": 0, "potions": 0,
            "reload": 0.0, "flash": 0.0}


class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Crypt Runner")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=WIN_W, height=WIN_H, bg=VOID, highlightthickness=0)
        self.canvas.pack()
        self.sounds = Sounds(self.root, SOUNDS)
        self.high_score = load_high_score()
        self.held = set()            # keys that are down now
        self.releases = {}           # key -> timer that will mark it as up (see key_up)
        self.actions = {"pause": self.toggle_pause, "restart": self.restart,
                        "reset_high_score": self.reset_high_score, "mute": self.mute}
        self.root.bind("<KeyPress>", self.key_down)
        self.root.bind("<KeyRelease>", self.key_up)
        self.root.bind("<FocusOut>", lambda event: self.held.clear())
        self.root.bind("<Button-3>", lambda event: self.mute())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.new_game()
        self.last_tick = time.perf_counter()
        self.tick()

    def new_game(self):
        self.hero = new_hero(HERO_1_CONTROLS)
        self.level = 0
        self.round = 1
        self.state = "playing"       # playing, paused or gameover
        self.reset_shown = False
        self.bar_shown = None
        self.load_level()
        self.sounds.start_music("music")

    def load_level(self):
        self.grid = [list(row) for row in LEVELS[self.level]]
        self.monsters, self.bolts, self.effects, self.popups, self.spawners = [], [], [], [], []
        self.clock = 0.0
        self.drain = 0.0
        self.banner = 2.5
        self.bomb_flash = 0.0
        self.distance, self.distance_from = {}, None
        self.canvas.delete("all")
        self.bar_shown = None
        for r, row in enumerate(self.grid):
            for c, tile in enumerate(row):
                x, y = c * TILE + TILE / 2, r * TILE + TILE / 2
                if tile == "#":
                    draw_wall(self.canvas, c * TILE, r * TILE)
                    continue
                if random.random() < 0.3:        # cracks in the floor, chosen once per level
                    fx, fy = x + random.uniform(-9, 5), y + random.uniform(-9, 9)
                    self.canvas.create_line(fx, fy, fx + random.uniform(2, 6), fy + random.uniform(-3, 3),
                                            fill="#191922", tags="level")
                if tile == "P":
                    self.hero["x"], self.hero["y"] = x, y
                    self.grid[r][c] = "."
                elif tile == "G":
                    self.spawners.append({"x": x, "y": y, "r": r, "c": c, "hits": SPAWNER_HITS,
                                          "timer": SPAWN_EVERY, "phase": random.random()})
                elif tile in ITEM_DRAWING:
                    ITEM_DRAWING[tile](self.canvas, x, y, f"item_{r}_{c}")

    # ---------- keys ----------
    def key_down(self, event):
        key = event.keysym.lower()
        if key in self.releases:
            self.root.after_cancel(self.releases.pop(key))
        if key in self.held:
            return                   # the keyboard repeating a key that is already down
        self.held.add(key)
        if key in GAME_CONTROLS:
            self.actions[GAME_CONTROLS[key]]()
        elif key in self.hero["controls"]["bomb"]:
            self.use_bomb(self.hero)

    def key_up(self, event):
        # A held key repeats as quick up/down pairs on Linux, so wait a moment before believing the "up".
        key = event.keysym.lower()
        if key in self.releases:
            self.root.after_cancel(self.releases[key])
        self.releases[key] = self.root.after(25, self.key_is_up, key)

    def key_is_up(self, key):
        self.releases.pop(key, None)
        self.held.discard(key)

    def pressed(self, hero, action):
        return any(key in self.held for key in hero["controls"][action])

    def toggle_pause(self):
        if self.state in ("playing", "paused"):
            self.state = "paused" if self.state == "playing" else "playing"

    def restart(self):
        if self.state == "gameover":
            self.new_game()

    def reset_high_score(self):
        if self.state == "gameover":
            self.high_score = 0
            save_high_score(0)
            self.reset_shown = True

    def mute(self):
        self.sounds.toggle_mute()

    def close(self):
        save_high_score(self.high_score)
        self.sounds.stop_music()
        self.root.destroy()

    # ---------- the maze ----------
    def tile_at(self, x, y):
        r, c = int(y // TILE), int(x // TILE)
        return self.grid[r][c] if 0 <= r < ROWS and 0 <= c < COLS else "#"

    def is_free(self, x, y, size):
        return all(self.tile_at(x + dx, y + dy) not in "#DG" for dx in (-size, size) for dy in (-size, size))

    def slide(self, thing, dx, dy, size):
        """Move as far as the walls allow, each direction on its own, so things slide along walls."""
        if dx and self.is_free(thing["x"] + dx, thing["y"], size):
            thing["x"] += dx
        if dy and self.is_free(thing["x"], thing["y"] + dy, size):
            thing["y"] += dy

    def find_distances(self):
        """Steps to the hero from every tile the hero could walk to: monsters follow the numbers down."""
        start = (int(self.hero["y"] // TILE), int(self.hero["x"] // TILE))
        if start == self.distance_from:
            return
        self.distance_from = start
        self.distance = {start: 0}
        todo = deque([start])
        while todo:
            r, c = todo.popleft()
            for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (r2, c2) not in self.distance and self.grid[r2][c2] not in "#DG":
                    self.distance[(r2, c2)] = self.distance[(r, c)] + 1
                    todo.append((r2, c2))

    # ---------- the hero ----------
    def add_score(self, hero, points, x, y):
        hero["score"] += points
        self.high_score = max(self.high_score, hero["score"])
        self.popups.append({"x": x, "y": y - 12, "text": f"+{points}", "colour": GOLD, "age": 0.0})

    def move_hero(self, hero, dt):
        dx = self.pressed(hero, "right") - self.pressed(hero, "left")
        dy = self.pressed(hero, "down") - self.pressed(hero, "up")
        if dx or dy:
            length = math.hypot(dx, dy)
            hero["face_x"], hero["face_y"] = dx / length, dy / length
            step = HERO_SPEED * dt
            self.try_doors(hero, dx, dy)
            self.slide(hero, hero["face_x"] * step, hero["face_y"] * step, HERO_SIZE)
        hero["reload"] = max(0.0, hero["reload"] - dt)
        hero["flash"] = max(0.0, hero["flash"] - dt)
        if self.pressed(hero, "shoot") and hero["reload"] <= 0 and len(self.bolts) < MAX_BOLTS:
            hero["reload"] = BOLT_EVERY
            self.bolts.append({"x": hero["x"], "y": hero["y"], "dx": hero["face_x"], "dy": hero["face_y"],
                               "left": BOLT_RANGE})
            self.sounds.play("shoot")

    def try_doors(self, hero, dx, dy):
        """Walking into a locked door uses a key and opens the whole door."""
        if hero["keys"] < 1:
            return
        reach = HERO_SIZE + 4
        for x, y in ((hero["x"] + dx * reach, hero["y"]), (hero["x"], hero["y"] + dy * reach)):
            if self.tile_at(x, y) == "D":
                hero["keys"] -= 1
                todo = [(int(y // TILE), int(x // TILE))]
                while todo:
                    r, c = todo.pop()
                    if self.grid[r][c] == "D":
                        self.grid[r][c] = "."
                        self.canvas.delete(f"item_{r}_{c}")
                        todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
                self.distance_from = None        # the maze changed: work out the monsters' paths again
                self.sounds.play("door")
                return

    def pick_up(self, hero):
        """Returns True when the hero has reached the exit."""
        r, c = int(hero["y"] // TILE), int(hero["x"] // TILE)
        tile = self.grid[r][c]
        if tile == "X":
            return True
        if tile not in "FTKB":
            return False
        x, y = hero["x"], hero["y"]
        if tile == "F":
            hero["health"] += FOOD_HEALTH
            self.popups.append({"x": x, "y": y - 12, "text": f"+{FOOD_HEALTH} HP", "colour": GREEN, "age": 0.0})
        elif tile == "T":
            self.add_score(hero, TREASURE_POINTS, x, y)
        elif tile == "K":
            hero["keys"] += 1
        elif tile == "B":
            hero["potions"] += 1
        self.grid[r][c] = "."
        self.canvas.delete(f"item_{r}_{c}")
        self.sounds.play("pickup")
        return False

    def use_bomb(self, hero):
        if self.state != "playing" or hero["potions"] < 1:
            return
        hero["potions"] -= 1
        for m in self.monsters:
            self.explode(m["x"], m["y"], 18)
            self.add_score(hero, MONSTER_POINTS, m["x"], m["y"])
        self.monsters = []
        self.explode(hero["x"], hero["y"], 120, 0.5)
        self.bomb_flash = 0.12
        self.sounds.play("bomb")

    def hurt(self, hero, amount):
        hero["health"] = max(0, hero["health"] - amount)
        if hero["health"] == 0 and self.state == "playing":
            self.state = "gameover"
            save_high_score(self.high_score)
            self.sounds.stop_music()
            self.sounds.play("gameover")

    # ---------- everything else that moves ----------
    def explode(self, x, y, size, life=0.35):
        self.effects.append({"x": x, "y": y, "size": size, "life": life, "age": 0.0})

    def move_bolts(self, hero, dt):
        for b in self.bolts:
            step = min(BOLT_SPEED * dt, b["left"])
            pieces = max(1, math.ceil(step / 6))     # small steps, so a bolt can't jump over anything
            for _ in range(pieces):
                b["x"] += b["dx"] * step / pieces
                b["y"] += b["dy"] * step / pieces
                if self.bolt_hits(hero, b):
                    b["left"] = 0
                    break
            else:
                b["left"] -= step
                if b["left"] <= 0:
                    self.explode(b["x"], b["y"], 6, 0.15)
        self.bolts = [b for b in self.bolts if b["left"] > 0]

    def bolt_hits(self, hero, b):
        for m in self.monsters:
            if math.hypot(m["x"] - b["x"], m["y"] - b["y"]) < 12:
                m["hits"] -= 1
                self.sounds.play("hit")
                if m["hits"] <= 0:
                    self.monsters.remove(m)
                    self.explode(m["x"], m["y"], 18)
                    self.add_score(hero, MONSTER_POINTS, m["x"], m["y"])
                    self.sounds.play("monster_die")
                else:
                    self.explode(b["x"], b["y"], 8, 0.2)
                return True
        tile = self.tile_at(b["x"], b["y"])
        if tile == "G":
            r, c = int(b["y"] // TILE), int(b["x"] // TILE)
            s = next(s for s in self.spawners if (s["r"], s["c"]) == (r, c))
            s["hits"] -= 1
            self.sounds.play("hit")
            self.explode(b["x"], b["y"], 8, 0.2)
            if s["hits"] <= 0:
                self.spawners.remove(s)
                self.grid[r][c] = "."
                self.distance_from = None
                self.explode(s["x"], s["y"], 30, 0.5)
                self.add_score(hero, SPAWNER_POINTS, s["x"], s["y"])
                self.sounds.play("monster_die")
            return True
        if tile in "#D":
            self.explode(b["x"], b["y"], 6, 0.15)
            return True
        return False

    def run_spawners(self, dt):
        for s in self.spawners:
            s["timer"] -= dt
            if s["timer"] > 0:
                continue
            s["timer"] += SPAWN_EVERY
            places = [(s["r"] + dr, s["c"] + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]
            places = [(r, c) for r, c in places if self.grid[r][c] not in "#DG"]
            if len(self.monsters) >= MAX_MONSTERS or not places:
                continue
            r, c = random.choice(places)
            chance = min(0.85, WRAITH_CHANCE[self.level] + 0.1 * (self.round - 1))
            kind = "wraith" if random.random() < chance else "ghoul"
            self.monsters.append({"kind": kind, "hits": MONSTERS[kind]["hits"], "bite": 0.0,
                                  "x": c * TILE + TILE / 2, "y": r * TILE + TILE / 2,
                                  "phase": random.uniform(0, 6)})

    def move_monsters(self, hero, dt):
        self.find_distances()
        faster = ROUND_SPEEDUP ** (self.round - 1)
        for m in self.monsters:
            m["bite"] = max(0.0, m["bite"] - dt)
            r, c = int(m["y"] // TILE), int(m["x"] // TILE)
            goal_x, goal_y = hero["x"], hero["y"]
            if self.distance.get((r, c), 0) > 1:
                r2, c2 = min(((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)),
                             key=lambda t: self.distance.get(t, 9999))
                goal_x, goal_y = c2 * TILE + TILE / 2, r2 * TILE + TILE / 2
            dx, dy = goal_x - m["x"], goal_y - m["y"]
            far = math.hypot(dx, dy)
            gap = math.hypot(hero["x"] - m["x"], hero["y"] - m["y"])
            if far > 0.5 and gap > 12:
                step = min(far, MONSTERS[m["kind"]]["speed"] * faster * dt)
                self.slide(m, dx / far * step, dy / far * step, 7)
            if gap < 19 and m["bite"] <= 0:
                m["bite"] = CONTACT_EVERY
                hero["flash"] = 0.12
                self.sounds.play("hurt")
                self.hurt(hero, CONTACT_DAMAGE)
        for i, a in enumerate(self.monsters):        # keep them from standing inside each other
            for b in self.monsters[i + 1:]:
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                gap = math.hypot(dx, dy)
                if gap < 15:
                    if gap < 0.1:
                        dx, dy, gap = 1.0, 0.0, 1.0
                    push = 30 * dt
                    self.slide(a, -dx / gap * push, -dy / gap * push, 7)
                    self.slide(b, dx / gap * push, dy / gap * push, 7)

    def next_level(self):
        self.level += 1
        if self.level == len(LEVELS):
            self.level = 0
            self.round += 1
        self.sounds.play("door")
        self.load_level()

    # ---------- the loop ----------
    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last_tick)
        self.last_tick = now
        if self.state == "playing":
            self.update(dt)
        self.draw()
        self.root.after(16, self.tick)

    def update(self, dt):
        hero = self.hero
        self.clock += dt
        self.banner = max(0.0, self.banner - dt)
        self.bomb_flash = max(0.0, self.bomb_flash - dt)
        self.move_hero(hero, dt)
        if self.pick_up(hero):
            self.next_level()
            return
        self.move_bolts(hero, dt)
        self.run_spawners(dt)
        self.move_monsters(hero, dt)
        self.drain += dt
        if self.drain >= DRAIN_EVERY:
            self.drain -= DRAIN_EVERY
            self.hurt(hero, 1)
        for group, life in ((self.effects, None), (self.popups, 0.8)):
            for e in group:
                e["age"] += dt
            group[:] = [e for e in group if e["age"] < (life or e["life"])]

    def draw(self):
        canvas = self.canvas
        canvas.delete("moving")
        for s in self.spawners:
            draw_spawner(canvas, s, self.clock)
        for m in self.monsters:
            draw_monster(canvas, m, self.clock)
        for b in self.bolts:
            draw_bolt(canvas, b)
        draw_hero(canvas, self.hero, self.hero["flash"] > 0)
        for e in self.effects:
            draw_explosion(canvas, e)
        for p in self.popups:
            canvas.create_text(p["x"], p["y"] - p["age"] * 25, text=p["text"], fill=p["colour"],
                               font=(FONT, 10, "bold"), tags="moving")
        if self.bomb_flash > 0:
            canvas.create_rectangle(0, 0, FIELD_W, FIELD_H, fill=PURPLE, outline="", stipple="gray25", tags="moving")
        self.draw_bar()
        if self.state == "gameover":
            self.draw_panel(190, "GAME OVER", RED, [
                (f"Score: {self.hero['score']}", GOLD), ("Press Enter to play again", TEXT),
                ("High score reset", GOLD) if self.reset_shown else ("Press H to reset the high score", TEXT)])
        elif self.state == "paused":
            self.draw_panel(110, "PAUSED", TEXT, [("Press P to go on", TEXT)])
        elif self.banner > 0:
            lines = [("Monsters are faster now!", RED)] if self.round > 1 and self.level == 0 else []
            if self.level == 0 and self.round == 1:
                lines = [("Arrows or WASD: move    Space: fire", TEXT), ("E: bomb   P: pause   M: sound", TEXT)]
            self.draw_panel(90 + 30 * len(lines), f"LEVEL {self.level + 1}", PURPLE, lines)

    def draw_panel(self, height, title, colour, lines):
        x, top = FIELD_W / 2, (FIELD_H - height) / 2
        self.canvas.create_rectangle(x - 210, top, x + 210, top + height, fill=PANEL, outline=colour, width=2,
                                     tags="moving")
        self.canvas.create_text(x, top + 42, text=title, fill=colour, font=(FONT, 26, "bold"), tags="moving")
        for i, (line, line_colour) in enumerate(lines):
            self.canvas.create_text(x, top + 84 + i * 30, text=line, fill=line_colour, font=(FONT, 12),
                                    tags="moving")

    def draw_bar(self):
        """The status bar is only drawn again when something in it has changed."""
        hero, top = self.hero, FIELD_H
        shown = (hero["health"], hero["score"], hero["keys"], hero["potions"], self.level, self.round,
                 self.high_score, self.sounds.is_muted())
        if shown == self.bar_shown:
            return
        self.bar_shown = shown
        canvas, font = self.canvas, (FONT, 10, "bold")
        low = hero["health"] < LOW_HEALTH
        canvas.delete("bar")
        canvas.create_rectangle(0, top, WIN_W, WIN_H, fill=PANEL, outline="", tags="bar")
        canvas.create_line(0, top, WIN_W, top, fill=STONE_LIGHT, width=2, tags="bar")
        canvas.create_rectangle(10, top + 8, 210, top + 25, fill="#330000", outline=RED if low else STONE_LIGHT,
                                tags="bar")
        width = 200 * min(1.0, hero["health"] / MAX_HEALTH)
        if width > 1:
            canvas.create_rectangle(11, top + 9, 10 + width, top + 25, fill="#aa1111" if low else "#118811",
                                    outline="", tags="bar")
        canvas.create_text(110, top + 17, text=f"Health: {hero['health']}", fill="white", font=font, tags="bar")
        level = f"Level: {self.level + 1}" + (f" (round {self.round})" if self.round > 1 else "")
        for x, text, colour in ((225, f"Score: {hero['score']}", GOLD), (345, level, TEXT),
                                (495, f"Keys: {hero['keys']}", GOLD), (570, f"Bombs: {hero['potions']}", PURPLE),
                                (660, f"Best: {self.high_score}", TEXT)):
            canvas.create_text(x, top + 17, text=text, fill=colour, font=font, anchor="w", tags="bar")
        if low:
            canvas.create_text(FIELD_W / 2, top + 38, text="Low health! Find food!", fill=RED, font=font, tags="bar")
        if self.sounds.is_muted():
            canvas.create_text(WIN_W - 10, top + 38, text="SOUND OFF", fill=TEXT, font=(FONT, 9), anchor="e",
                               tags="bar")


if __name__ == "__main__":
    Game().root.mainloop()
