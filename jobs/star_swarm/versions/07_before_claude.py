import tkinter as tk
import math
import random
import json
import os

from soundkit import Sounds

W, H = 800, 600

# --- colours ---
BG = "#000000"
GOLD = "#FFD700"
GOLD_DARK = "#B8860B"
WHITE = "#FFFFFF"
TEAL = "#00CED1"
TEAL_DARK = "#007777"
PINK = "#FF69B4"
PINK_DARK = "#CC3377"
BLUE_VIOLET = "#7B68EE"
BLUE_VIOLET_DARK = "#483D8B"
LIME = "#7FFF00"
RUBY = "#E0115F"
ORANGE = "#FF8C00"
ORANGE_BRIGHT = "#FFA500"
RED = "#FF0000"
YELLOW = "#FFFF00"
GREEN = "#00FF00"

FONT = ("DejaVu Sans Mono", 16, "bold")
FONT_BIG = ("DejaVu Sans Mono", 36, "bold")
FONT_SMALL = ("DejaVu Sans Mono", 12, "bold")
FONT_TITLE = ("DejaVu Sans Mono", 48, "bold italic")

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share",
                         "specialists-games", "star_swarm.json")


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


# --- drawing helpers ---

def draw_stars(canvas, stars):
    for s in stars:
        canvas.create_rectangle(s[0], s[1], s[0] + s[2], s[1] + s[2],
                               fill=s[3], outline="")


def draw_player_ship(canvas, x, y):
    canvas.create_polygon(x, y - 14, x - 12, y + 10, x + 12, y + 10,
                          fill=WHITE, outline=WHITE)
    canvas.create_rectangle(x - 10, y - 2, x - 6, y + 8, fill=TEAL, outline="")
    canvas.create_rectangle(x + 6, y - 2, x + 10, y + 8, fill=TEAL, outline="")
    canvas.create_oval(x - 2, y - 8, x + 2, y - 4, fill=TEAL, outline="")
    canvas.create_oval(x - 8, y + 10, x - 4, y + 20, fill=ORANGE, outline="")
    canvas.create_oval(x + 4, y + 10, x + 8, y + 20, fill=ORANGE, outline="")
    canvas.create_oval(x - 7, y + 12, x - 5, y + 17, fill=GOLD, outline="")
    canvas.create_oval(x + 5, y + 12, x + 7, y + 17, fill=GOLD, outline="")


def draw_moth_commander(canvas, x, y, wing_offset=0):
    canvas.create_polygon(x, y - 14, x - 10, y, x, y + 14, x + 10, y,
                          fill=GOLD, outline=GOLD_DARK)
    wo = wing_offset
    canvas.create_polygon(x - 10, y - 6, x - 28, y - 12 + wo,
                          x - 28, y + 12 - wo, x - 10, y + 6,
                          fill=GOLD_DARK, outline=GOLD)
    canvas.create_polygon(x + 10, y - 6, x + 28, y - 12 + wo,
                          x + 28, y + 12 - wo, x + 10, y + 6,
                          fill=GOLD_DARK, outline=GOLD)
    canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=RUBY, outline=GOLD)
    canvas.create_oval(x - 3, y - 8, x - 1, y - 6, fill=WHITE, outline="")
    canvas.create_oval(x + 1, y - 8, x + 3, y - 6, fill=WHITE, outline="")


def draw_hornet(canvas, x, y, wing_offset=0):
    canvas.create_polygon(x, y - 8, x - 8, y, x, y + 8, x + 8, y,
                          fill=PINK, outline=PINK_DARK)
    wo = wing_offset
    canvas.create_line(x - 8, y - 2, x - 18, y - 8 + wo, x - 14, y + 2,
                      fill=PINK_DARK, width=2)
    canvas.create_line(x + 8, y - 2, x + 18, y - 8 + wo, x + 14, y + 2,
                      fill=PINK_DARK, width=2)
    canvas.create_polygon(x - 8, y - 2, x - 18, y - 8 + wo, x - 14, y + 2,
                          fill=PINK_DARK, outline="")
    canvas.create_polygon(x + 8, y - 2, x + 18, y - 8 + wo, x + 14, y + 2,
                          fill=PINK_DARK, outline="")
    canvas.create_oval(x - 3, y - 4, x - 1, y - 2, fill=WHITE, outline="")
    canvas.create_oval(x + 1, y - 4, x + 3, y - 2, fill=WHITE, outline="")


def draw_dragonfly(canvas, x, y, wing_offset=0):
    canvas.create_oval(x - 4, y - 10, x + 4, y + 10, fill=TEAL, outline=TEAL_DARK)
    wo = wing_offset
    canvas.create_rectangle(x - 16, y - 4 + wo, x - 5, y + 2 + wo,
                            fill=TEAL_DARK, outline=TEAL)
    canvas.create_rectangle(x + 5, y - 4 + wo, x + 16, y + 2 + wo,
                            fill=TEAL_DARK, outline=TEAL)
    canvas.create_oval(x - 1, y - 8, x + 1, y - 6, fill=WHITE, outline="")


def draw_beetle(canvas, x, y, wing_offset=0):
    canvas.create_oval(x - 6, y - 6, x + 6, y + 6,
                      fill=BLUE_VIOLET, outline=BLUE_VIOLET_DARK)
    wo = wing_offset
    canvas.create_rectangle(x - 10, y - 3 + wo, x - 6, y + 3 + wo,
                            fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_rectangle(x + 6, y - 3 + wo, x + 10, y + 3 + wo,
                            fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_oval(x - 4, y - 4, x - 2, y - 2, fill=LIME, outline="")
    canvas.create_oval(x + 2, y - 4, x + 4, y - 2, fill=LIME, outline="")


def draw_player_bullet(canvas, x, y):
    canvas.create_rectangle(x - 1, y - 4, x + 1, y + 4, fill=YELLOW, outline="")


def draw_enemy_bullet(canvas, x, y):
    canvas.create_rectangle(x - 1, y - 4, x + 1, y + 4, fill=RED, outline="")


def draw_explosion(canvas, x, y, frame):
    radii = [6, 14, 20, 10]
    r = radii[min(frame, 3)]
    canvas.create_oval(x - r, y - r, x + r, y + r, fill=ORANGE, outline="")
    r2 = r * 0.6
    canvas.create_oval(x - r2, y - r2, x + r2, y + r2, fill=ORANGE_BRIGHT, outline="")
    r3 = r * 0.3
    canvas.create_oval(x - r3, y - r3, x + r3, y + r3, fill=WHITE, outline="")


def draw_floating_points(canvas, x, y, points):
    canvas.create_text(x, y, text=str(points), fill=ORANGE, font=FONT_SMALL)


def draw_score_display(canvas, score, high_score):
    canvas.create_text(80, 18, text="SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(80, 38, text=f"{score:06d}", fill=WHITE, font=FONT, anchor="center")
    canvas.create_text(W - 80, 18, text="HIGH SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(W - 80, 38, text=f"{high_score:06d}", fill=WHITE, font=FONT, anchor="center")


def draw_lives_icons(canvas, lives, y):
    for i in range(lives):
        x = 30 + i * 28
        canvas.create_polygon(x, y - 6, x - 6, y + 6, x + 6, y + 6,
                              fill=WHITE, outline="")


def draw_wave_label(canvas, wave, y):
    canvas.create_text(W - 60, y, text=f"WAVE {wave:02d}", fill=GOLD,
                      font=FONT, anchor="center")


def draw_title_text(canvas):
    canvas.create_text(W // 2, H // 2 - 120, text="STAR SWARM", fill=GOLD,
                      font=FONT_TITLE, anchor="center")
    canvas.create_text(W // 2, H // 2 - 80, text="\u2605 S T A R   S W A R M \u2605",
                      fill=GOLD_DARK, font=FONT_SMALL, anchor="center")


def draw_button(canvas, x, y, w, h, text, fill_color=TEAL, text_color=WHITE):
    draw_opts = {"fill": fill_color, "outline": WHITE, "width": 2}
    canvas.create_rectangle(x - w // 2, y - h // 2, x + w // 2, y + h // 2, **draw_opts)
    canvas.create_text(x, y, text=text, fill=text_color, font=FONT, anchor="center")


def draw_mouse_instructions(canvas, y):
    canvas.create_text(W // 2, y,
                      text="Mouse: move ship | Left click: fire | Right click: pause",
                      fill=WHITE, font=FONT_SMALL, anchor="center")


def draw_enemy_values(canvas, y):
    labels = [
        ("MOTH COMMANDER  300 pts", GOLD, 0),
        ("HORNET  100 pts", PINK, 1),
        ("DRAGONFLY  80 pts", TEAL, 2),
        ("BEETLE  50 pts", BLUE_VIOLET, 3),
    ]
    for i, (txt, col, _) in enumerate(labels):
        canvas.create_text(W // 2, y + i * 22, text=txt, fill=col,
                          font=FONT_SMALL, anchor="center")


# --- Game class ---

class StarSwarm:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("STAR SWARM")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.geometry("800x600")

        self.sounds = Sounds(self.root, SOUNDS)

        self.canvas = tk.Canvas(self.root, width=W, height=H, bg=BG,
                                highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.state = "TITLE"
        self.score = 0
        self.high_score = load_high_score()
        self.lives = 3
        self.wave = 1
        self.player_x = W // 2
        self.player_y = H - 50
        self.mouse_x = W // 2
        self.mouse_y = H // 2
        self.fullscreen = False
        self.cursor_hidden = False
        self.tick_count = 0
        self.hs_reset_shown = False
        self.left_held = False
        self.fire_cooldown = 0
        self.fire_rate = 10
        self.next_bonus_score = 10000

        # Respawn
        self.respawn_timer = 0
        self.invincible_timer = 0

        # Stars
        star_colours = [WHITE, YELLOW, TEAL, PINK, BLUE_VIOLET, LIME]
        self.stars = []
        for _ in range(80):
            sx = random.randint(0, W)
            sy = random.randint(0, H)
            ss = random.choice([1, 1, 1, 2])
            sc = random.choice(star_colours)
            self.stars.append([sx, sy, ss, sc])

        # Game objects
        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.explosions = []
        self.floating_points = []

        # Formation
        self.formation_x = 0
        self.formation_dir = 1
        self.formation_speed = 0.5
        self.formation_drop = 0
        self.wing_frame = 0

        # Diving
        self.dive_cooldown = 0
        self.max_simultaneous_divers = 2
        self.active_divers = 0

        # Button hit areas
        self.buttons = []

        # Bindings
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<ButtonPress-1>", self.on_left_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        self.canvas.bind("<ButtonPress-3>", self.on_right_click)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.bind("<FocusOut>", self.on_focus_out)
        self.root.bind("<FocusIn>", self.on_focus_in)
        self.root.bind("<Configure>", self.on_configure)
        self.root.bind("<Key-h>", self.on_key_h)

        self.tick()

    # --- Event handlers ---

    def on_motion(self, event):
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_left_press(self, event):
        if self.state == "TITLE":
            self.handle_click(event.x, event.y)
        elif self.state == "PLAYING":
            self.left_held = True
        elif self.state == "PAUSED":
            self.handle_click(event.x, event.y)
        elif self.state == "GAME_OVER":
            self.handle_click(event.x, event.y)

    def on_left_release(self, event):
        self.left_held = False

    def on_right_click(self, event):
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self.left_held = False
            self.set_cursor_visible(True)
        elif self.state == "PAUSED":
            self.state = "PLAYING"
            self.set_cursor_visible(False)

    def on_focus_out(self, event):
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self.left_held = False
            self.set_cursor_visible(True)

    def on_focus_in(self, event):
        pass

    def on_configure(self, event):
        pass

    def on_close(self):
        save_high_score(self.high_score)
        self.root.destroy()

    def on_key_h(self, event):
        if self.state == "GAME_OVER":
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    # --- Cursor management ---

    def set_cursor_visible(self, visible):
        if visible and self.cursor_hidden:
            self.root.config(cursor="")
            self.cursor_hidden = False
        elif not visible and not self.cursor_hidden:
            self.root.config(cursor="none")
            self.cursor_hidden = True

    # --- Button handling ---

    def handle_click(self, cx, cy):
        for (x1, y1, x2, y2, action) in self.buttons:
            if x1 <= cx <= x2 and y1 <= cy <= y2:
                self.do_action(action)
                return

    def do_action(self, action):
        if action == "start":
            self.start_game()
        elif action == "restart":
            self.start_game()
        elif action == "resume":
            self.state = "PLAYING"
            self.set_cursor_visible(False)
        elif action == "main_menu":
            self.state = "TITLE"
            self.set_cursor_visible(True)
            self.sounds.stop_music()
        elif action == "sound":
            self.sounds.toggle_mute()
        elif action == "fullscreen":
            self.toggle_fullscreen()
        elif action == "quit":
            self.on_close()
        elif action == "reset_hs":
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.root.attributes("-fullscreen", False)
            self.root.geometry("800x600")
            self.fullscreen = False
        else:
            self.root.attributes("-fullscreen", True)
            self.fullscreen = True

    def start_game(self):
        self.state = "PLAYING"
        self.score = 0
        self.lives = 3
        self.wave = 1
        self.player_x = W // 2
        self.left_held = False
        self.fire_cooldown = 0
        self.hs_reset_shown = False
        self.next_bonus_score = 10000
        self.respawn_timer = 0
        self.invincible_timer = 0
        self.player_bullets = []
        self.enemy_bullets = []
        self.explosions = []
        self.floating_points = []
        self.formation_x = 0
        self.formation_dir = 1
        self.formation_drop = 0
        self.formation_speed = 0.5
        self.dive_cooldown = 0
        self.active_divers = 0
        self.set_cursor_visible(False)
        self.build_formation()
        self.sounds.start_music("music")

    def build_formation(self):
        self.enemies = []
        # Row 0: 2 Moth Commanders
        for i in range(2):
            ex = W // 2 - 100 + i * 200
            self.enemies.append({
                "type": "moth", "base_x": ex, "base_y": 60,
                "x": ex, "y": 60, "alive": True,
                "points": 300, "hit_w": 28, "hit_h": 28,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 1: 6 Hornets
        for i in range(6):
            ex = W // 2 - 150 + i * 60
            self.enemies.append({
                "type": "hornet", "base_x": ex, "base_y": 120,
                "x": ex, "y": 120, "alive": True,
                "points": 100, "hit_w": 18, "hit_h": 16,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 2: 8 Dragonflies
        for i in range(8):
            ex = W // 2 - 175 + i * 50
            self.enemies.append({
                "type": "dragonfly", "base_x": ex, "base_y": 180,
                "x": ex, "y": 180, "alive": True,
                "points": 80, "hit_w": 16, "hit_h": 20,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 3 & 4: 2 rows of 10 Beetles
        for row in range(2):
            row_y = 240 + row * 40
            for i in range(10):
                ex = W // 2 - 180 + i * 40
                self.enemies.append({
                    "type": "beetle", "base_x": ex, "base_y": row_y,
                    "x": ex, "y": row_y, "alive": True,
                    "points": 50, "hit_w": 12, "hit_h": 12,
                    "diving": False, "dive_path": None, "dive_timer": 0,
                    "dive_phase": 0, "escort_indices": []
                })

    # --- Main loop ---

    def tick(self):
        self.tick_count += 1
        self.update()
        self.draw()
        self.root.after(16, self.tick)

    def update(self):
        # Scroll stars
        for s in self.stars:
            s[1] += s[2]
            if s[1] > H:
                s[1] = -1
                s[0] = random.randint(0, W)

        if self.state == "PLAYING":
            self.update_playing()

    def update_playing(self):
        # Move player ship
        self.player_x = self.mouse_x
        margin = 14
        self.player_x = max(margin, min(W - margin, self.player_x))

        # Respawn timer
        if self.respawn_timer > 0:
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                self.invincible_timer = 90  # 1.5 seconds of invincibility
        if self.invincible_timer > 0:
            self.invincible_timer -= 1

        # Formation sway
        self.wing_frame = (self.wing_frame + 1) % 60
        wing_offset = int(3 * math.sin(self.wing_frame * 0.2))

        # Sway formation (only non-diving enemies)
        alive_enemies = [e for e in self.enemies if e["alive"] and not e["diving"]]
        if alive_enemies:
            self.formation_x += self.formation_speed * self.formation_dir
            if abs(self.formation_x) > 60:
                self.formation_dir *= -1

            for e in alive_enemies:
                e["x"] = e["base_x"] + self.formation_x
                e["y"] = e["base_y"] + self.formation_drop

        # Update diving enemies
        self.update_divers()

        # Player firing
        if self.left_held and self.fire_cooldown <= 0 and self.respawn_timer <= 0:
            self.player_bullets.append({
                "x": self.player_x, "y": self.player_y - 14
            })
            self.fire_cooldown = self.fire_rate
            self.sounds.play("fire")

        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1

        # Update player bullets
        new_pb = []
        for b in self.player_bullets:
            b["y"] -= 8
            if b["y"] > -10:
                new_pb.append(b)
        self.player_bullets = new_pb

        # Update enemy bullets
        new_eb = []
        for b in self.enemy_bullets:
            b["y"] += 5
            if b["y"] < H + 10:
                new_eb.append(b)
        self.enemy_bullets = new_eb

        # Enemy firing (random from alive non-diving enemies)
        all_alive = [e for e in self.enemies if e["alive"]]
        formation_enemies = [e for e in all_alive if not e["diving"]]
        if formation_enemies and self.tick_count % max(20, 60 - self.wave * 3) == 0:
            shooter = random.choice(formation_enemies)
            self.enemy_bullets.append({
                "x": shooter["x"], "y": shooter["y"] + 10
            })
            self.sounds.play("enemy_fire")

        # Collision: player bullets vs enemies
        for b in self.player_bullets:
            hit = False
            for e in self.enemies:
                if not e["alive"]:
                    continue
                if (abs(b["x"] - e["x"]) < e["hit_w"] // 2 + 2 and
                        abs(b["y"] - e["y"]) < e["hit_h"] // 2 + 4):
                    e["alive"] = False
                    hit = True
                    points = e["points"]
                    if e["diving"]:
                        points = int(points * 1.5)
                    self.score += points
                    self.explosions.append({
                        "x": e["x"], "y": e["y"], "frame": 0, "timer": 0
                    })
                    self.floating_points.append({
                        "x": e["x"], "y": e["y"], "points": points,
                        "timer": 0
                    })
                    if e["type"] == "moth":
                        self.sounds.play("explosion_big")
                    else:
                        self.sounds.play("explosion")
                    if e["diving"]:
                        self.active_divers = max(0, self.active_divers - 1)
                    break
            if hit:
                b["y"] = -100

        self.player_bullets = [b for b in self.player_bullets if b["y"] > -10]

        # Collision: enemy bullets vs player
        if self.lives > 0 and self.respawn_timer <= 0 and self.invincible_timer <= 0:
            for b in self.enemy_bullets:
                if (abs(b["x"] - self.player_x) < 14 and
                        abs(b["y"] - self.player_y) < 14):
                    b["y"] = H + 100
                    self.lives -= 1
                    self.sounds.play("player_death")
                    self.explosions.append({
                        "x": self.player_x, "y": self.player_y,
                        "frame": 0, "timer": 0
                    })
                    if self.lives <= 0:
                        self.game_over()
                    else:
                        self.respawn_timer = 60  # 1 second delay
                    break

        self.enemy_bullets = [b for b in self.enemy_bullets if b["y"] < H + 10]

        # Update explosions
        for ex in self.explosions:
            ex["timer"] += 1
            if ex["timer"] % 4 == 0:
                ex["frame"] += 1
        self.explosions = [ex for ex in self.explosions if ex["frame"] < 4]

        # Update floating points
        for fp in self.floating_points:
            fp["timer"] += 1
            fp["y"] -= 1
        self.floating_points = [fp for fp in self.floating_points if fp["timer"] < 40]

        # Bonus life check
        if self.score >= self.next_bonus_score:
            self.lives += 1
            self.next_bonus_score += 10000
            self.sounds.play("bonus_life")

        # Update high score
        if self.score > self.high_score:
            self.high_score = self.score

        # Check wave clear
        alive_enemies = [e for e in self.enemies if e["alive"]]
        if not alive_enemies:
            self.wave += 1
            self.formation_x = 0
            self.formation_dir = 1
            self.formation_drop = 0
            self.formation_speed += 0.1
            self.max_simultaneous_divers = min(6, 2 + self.wave // 2)
            self.dive_cooldown = 0
            self.active_divers = 0
            self.build_formation()
            self.sounds.play("wave_clear")

    def update_divers(self):
        # Trigger new dives
        all_alive = [e for e in self.enemies if e["alive"]]
        if all_alive and self.active_divers < self.max_simultaneous_divers:
            self.dive_cooldown -= 1
            if self.dive_cooldown <= 0:
                # Chance of dive increases with wave
                dive_chance = min(0.03, 0.005 + self.wave * 0.003)
                if random.random() < dive_chance:
                    # Pick a random non-diving enemy to dive
                    candidates = [e for e in all_alive if not e["diving"]]
                    if candidates:
                        diver = random.choice(candidates)
                        self.start_dive(diver)
                        self.dive_cooldown = max(30, 120 - self.wave * 10)

        # Update active divers
        for e in self.enemies:
            if not e["alive"] or not e["diving"]:
                continue
            e["dive_timer"] += 1
            t = e["dive_timer"]

            # Curving dive path
            start_x = e["base_x"] + self.formation_x
            start_y = e["base_y"] + self.formation_drop

            # Dive downward with sinusoidal horizontal movement
            dive_speed = 2.0 + self.wave * 0.2
            e["y"] = start_y + t * dive_speed
            e["x"] = start_x + 40 * math.sin(t * 0.08)

            # Fire while diving
            if t % 20 == 0 and e["y"] < H - 60:
                self.enemy_bullets.append({
                    "x": e["x"], "y": e["y"] + 10
                })
                self.sounds.play("enemy_fire")

            # Return to formation or go off screen
            if e["y"] > H + 20:
                e["diving"] = False
                e["dive_timer"] = 0
                self.active_divers = max(0, self.active_divers - 1)
                e["x"] = e["base_x"] + self.formation_x
                e["y"] = e["base_y"] + self.formation_drop

    def start_dive(self, enemy):
        enemy["diving"] = True
        enemy["dive_timer"] = 0
        self.active_divers += 1
        self.sounds.play("dive")

        # Commander dives bring two escorts
        if enemy["type"] == "moth":
            # Find two nearby non-diving enemies to escort
            escorts = [e for e in self.enemies
                       if e["alive"] and not e["diving"] and e is not enemy]
            if escorts:
                # Sort by distance to commander
                escorts.sort(key=lambda e: abs(e["x"] - enemy["x"]))
                for esc in escorts[:2]:
                    esc["diving"] = True
                    esc["dive_timer"] = -10  # slight delay
                    self.active_divers += 1

    def game_over(self):
        self.state = "GAME_OVER"
        self.left_held = False
        self.set_cursor_visible(True)
        self.sounds.stop_music()
        self.sounds.play("game_over")
        if self.score > self.high_score:
            self.high_score = self.score
        save_high_score(self.high_score)

    def draw(self):
        c = self.canvas
        c.delete("all")
        c.configure(bg=BG)
        self.buttons = []

        # Stars
        draw_stars(c, self.stars)

        if self.state == "TITLE":
            self.draw_title_screen(c)
        elif self.state == "PLAYING":
            self.draw_game_screen(c)
        elif self.state == "PAUSED":
            self.draw_game_screen(c)
            self.draw_pause_overlay(c)
        elif self.state == "GAME_OVER":
            self.draw_game_screen(c)
            self.draw_game_over_overlay(c)

    def draw_title_screen(self, c):
        draw_title_text(c)
        draw_enemy_values(c, H // 2 - 20)

        btn_y = H // 2 + 100
        self.draw_button_hit(c, W // 2, btn_y, 200, 40, "START GAME", GREEN, WHITE, "start")
        self.draw_button_hit(c, W // 2, btn_y + 50, 200, 40, "SOUND ON/OFF", TEAL, WHITE, "sound")
        self.draw_button_hit(c, W // 2, btn_y + 100, 200, 40, "FULLSCREEN", TEAL, WHITE, "fullscreen")
        self.draw_button_hit(c, W // 2, btn_y + 150, 200, 40, "QUIT", RED, WHITE, "quit")

        draw_mouse_instructions(c, H - 40)

        c.create_text(W // 2, H - 70, text=f"HIGH SCORE: {self.high_score:06d}",
                      fill=GOLD, font=FONT_SMALL, anchor="center")

        if self.sounds.is_muted():
            c.create_text(W // 2, btn_y + 50 + 20, text="(MUTED)",
                          fill=RED, font=FONT_SMALL, anchor="center")

        draw_player_ship(c, self.mouse_x, H - 50)

    def draw_game_screen(self, c):
        # Score display
        draw_score_display(c, self.score, self.high_score)

        # Wave label
        draw_wave_label(c, self.wave, H - 20)

        # Lives icons
        draw_lives_icons(c, self.lives, H - 20)

        # Player ship (flash during invincibility)
        if self.lives > 0 and self.respawn_timer <= 0:
            if self.invincible_timer > 0:
                # Flash: show every other 4 frames
                if (self.invincible_timer // 4) % 2 == 0:
                    draw_player_ship(c, self.player_x, self.player_y)
            else:
                draw_player_ship(c, self.player_x, self.player_y)

        # Player bullets
        for b in self.player_bullets:
            draw_player_bullet(c, b["x"], b["y"])

        # Enemy bullets
        for b in self.enemy_bullets:
            draw_enemy_bullet(c, b["x"], b["y"])

        # Enemies
        wing_offset = int(3 * math.sin(self.wing_frame * 0.2))
        for e in self.enemies:
            if not e["alive"]:
                continue
            if e["type"] == "moth":
                draw_moth_commander(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "hornet":
                draw_hornet(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "dragonfly":
                draw_dragonfly(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "beetle":
                draw_beetle(c, e["x"], e["y"], wing_offset)

        # Explosions
        for ex in self.explosions:
            draw_explosion(c, ex["x"], ex["y"], ex["frame"])

        # Floating points
        for fp in self.floating_points:
            draw_floating_points(c, fp["x"], fp["y"], fp["points"])

    def draw_pause_overlay(self, c):
        c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50")
        c.create_text(W // 2, H // 2 - 40, text="PAUSED", fill=GOLD,
                      font=FONT_BIG, anchor="center")
        self.draw_button_hit(c, W // 2, H // 2 + 20, 200, 40, "RESUME", GREEN, WHITE, "resume")
        self.draw_button_hit(c, W // 2, H // 2 + 70, 200, 40, "SOUND ON/OFF", TEAL, WHITE, "sound")
        self.draw_button_hit(c, W // 2, H // 2 + 120, 200, 40, "MAIN MENU", TEAL, WHITE, "main_menu")
        c.create_text(W // 2, H // 2 + 170,
                      text="Right-click to resume", fill=WHITE, font=FONT_SMALL, anchor="center")

    def draw_game_over_overlay(self, c):
        c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50")
        c.create_text(W // 2, H // 2 - 60, text="GAME OVER", fill=RED,
                      font=FONT_BIG, anchor="center")
        c.create_text(W // 2, H // 2 - 20, text=f"SCORE: {self.score:06d}",
                      fill=WHITE, font=FONT, anchor="center")
        if self.hs_reset_shown:
            c.create_text(W // 2, H // 2 + 10, text="High score reset",
                          fill=GREEN, font=FONT_SMALL, anchor="center")
        else:
            c.create_text(W // 2, H // 2 + 10, text="Press H to reset high score",
                          fill=GOLD_DARK, font=FONT_SMALL, anchor="center")
        self.draw_button_hit(c, W // 2, H // 2 + 50, 200, 40, "RESTART", GREEN, WHITE, "restart")
        self.draw_button_hit(c, W // 2, H // 2 + 100, 200, 40, "MAIN MENU", TEAL, WHITE, "main_menu")

    def draw_button_hit(self, c, x, y, w, h, text, fill_color, text_color, action):
        draw_button(c, x, y, w, h, text, fill_color, text_color)
        self.buttons.append((x - w // 2, y - h // 2, x + w // 2, y + h // 2, action))

    def run(self):
        self.root.mainloop()


# --- Sound definitions ---
SOUNDS = {
    "fire": [("sweep", 880, 440, 0.06, "square"), ("volume", 0.35)],
    "enemy_fire": [("sweep", 330, 220, 0.08, "square"), ("volume", 0.25)],
    "explosion": [("noise", 0.18, "low"), ("sweep", 200, 60, 0.22, "square"), ("volume", 0.5)],
    "explosion_big": [("noise", 0.25, "low"), ("sweep", 300, 40, 0.35, "square"), ("volume", 0.6)],
    "player_death": [("sweep", 600, 80, 0.4, "saw"), ("noise", 0.3, "mid"), ("volume", 0.5)],
    "bonus_life": [("notes", "C5 E5 G5 C6 - C6", 0.08, "square"), ("volume", 0.5)],
    "wave_clear": [("notes", "G4 B4 D5 G5 - G5", 0.1, "square"), ("volume", 0.45)],
    "game_over": [("sweep", 440, 80, 0.6, "saw"), ("rest", 0.1), ("sweep", 220, 40, 0.5, "square"), ("volume", 0.5)],
    "dive": [("sweep", 200, 800, 0.15, "square"), ("volume", 0.3)],
    "music": [("notes", "C4 - E4 - G4 - E4 C4 - E4 - G4 - A4 G4 E4 C4 D4 E4 -", 0.25, "square"), ("volume", 0.35)],
}

if __name__ == "__main__":
    game = StarSwarm()
    game.run()
