import tkinter as tk
import json, os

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

# Palette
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

TILE = 25
COLS, ROWS = 32, 22
FIELD_W, FIELD_H = COLS * TILE, ROWS * TILE
BAR_H = 50
WIN_W, WIN_H = FIELD_W, FIELD_H + BAR_H

# Level maps
LEVELS = [
    [
        "################################",
        "#P....F.....#....K.#............#",
        "#.####.###..#..#####..######..##",
        "#.#..........#......#.#....T#.#.#",
        "#.#.####.#####.####.#.#.##.#.#.#",
        "#...#..G.#.....#..#...#.#..#.#.#",
        "###.#.##.#.#####.#####.#.##.#.#.#",
        "#...#.#..#.....#.....#.#..#...#.#",
        "#.###.#.###.###.#####.#.###.###.#",
        "#.#...#.....#.#.....#.#...#...#.#",
        "#.#.#######.#.#####.#.#####.###.#",
        "#.#.........#.....#.#.........#..#",
        "#.###########.###.#.###########..#",
        "#.....B.......#.#.#.....G.......#.#",
        "#.###.#######.#.#.#####.#######.#",
        "#.#...#.....#...#.....#...#...#.#",
        "#.#.###.###.#########.###.#.#.#.#",
        "#.#.....#.#.#.......#...#...#...#",
        "#.#####.#.#.#.#####.###.#####.###",
        "#.......#...#.#...#...#.......#..#",
        "#.#######.###.#.#.###.#######.##.#",
        "###############################X##",
    ],
    [
        "################################",
        "#P...#..........#....K...........#",
        "#.###.#.####.##.#.####.####.####.#",
        "#.#...#.#..#..#.#..#..#..#..#..#.#",
        "#.#.###.#.##.#.##.#.##.#.##.#.##.#",
        "#.#.....#.....#.....#.....#.....#.#",
        "#.###.###.#####.###.###.###.###.#",
        "#...#...#.....#...#...#...#...#...#",
        "###.###.###.#.###.###.###.###.###",
        "#...#...#.#.#...#...#...#...#...#.#",
        "#.###.#.#.#.###.###.###.###.###.#",
        "#.....#.#.#...#...#...#...#...#...#",
        "#.###.#.#.###.###.###.###.###.###",
        "#...#...#...#...#...#...#...#...#.#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#.#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#...#",
        "#.###.#.###.###.###.###.###.###.##",
        "#...#...#...#...#...#...#...#...#.#",
        "#.###.###.###.###.###.###.###.###",
        "###############################X##",
    ],
    [
        "################################",
        "#P..F.#....#....#....#....#....X#",
        "#.###.#.##.#.##.#.##.#.##.#.##.#",
        "#...#.#..#.#..#.#..#.#..#.#..#.#",
        "###.#.##.#.##.#.##.#.##.#.##.#.#",
        "#...#.....#.....#.....#.....#...#",
        "#.###.###.###.###.###.###.###.##",
        "#.....#...#...#...#...#...#...#.#",
        "#.###.#.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#..#",
        "#.###.#.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#..#",
        "#.###.###.###.###.###.###.###.###",
        "###############################X##",
    ],
]

# Controls table
CONTROLS = {
    "up": ["Up", "w"],
    "down": ["Down", "s"],
    "left": ["Left", "a"],
    "right": ["Right", "d"],
    "shoot": ["space"],
    "bomb": ["e"],
    "pause": ["p"],
    "restart": ["Return"],
    "mute": ["m"],
    "reset_hs": ["h"],
}

def draw_wall(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=STONE, outline="", tags="level")
    canvas.create_rectangle(x, y, x + TILE, y + 2, fill=STONE_LIGHT, outline="", tags="level")
    canvas.create_rectangle(x, y, x + 2, y + TILE, fill=STONE_LIGHT, outline="", tags="level")

def draw_floor(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=VOID, outline="", tags="level")

def draw_player(canvas, cx, cy):
    r = 10
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=HERO, outline=STONE_LIGHT, width=2, tags="entities")
    canvas.create_oval(cx - r + 3, cy - r + 3, cx + 2, cy + 2, fill=HERO_GLOW, outline="", tags="entities")
    canvas.create_oval(cx + 3, cy - 2, cx + 7, cy + 2, fill="white", outline="", tags="entities")

def draw_food(canvas, cx, cy):
    r = 6
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=GREEN, outline="#228822", width=2, tags="entities")
    canvas.create_oval(cx - 2, cy - 3, cx + 1, cy, fill="#88ff88", outline="", tags="entities")

def draw_treasure(canvas, cx, cy):
    r = 6
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=GOLD, outline="#cc9900", width=2, tags="entities")
    for dx, dy in [(-8, -8), (8, -8), (-8, 8), (8, 8)]:
        canvas.create_oval(cx + dx - 1, cy + dy - 1, cx + dx + 1, cy + dy + 1, fill=GOLD, outline="", tags="entities")

def draw_key(canvas, cx, cy):
    canvas.create_rectangle(cx - 4, cy - 6, cx + 4, cy + 6, fill=GOLD, outline="#cc9900", width=1, tags="entities")
    canvas.create_oval(cx - 3, cy - 8, cx + 3, cy - 2, fill=GOLD, outline="#cc9900", width=1, tags="entities")
    canvas.create_line(cx - 2, cy - 4, cx + 2, cy - 4, fill="#ffee88", width=1, tags="entities")

def draw_bomb_potion(canvas, cx, cy):
    r = 6
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=PURPLE, outline="#9933cc", width=2, tags="entities")
    canvas.create_arc(cx - 4, cy - 4, cx + 4, cy + 4, start=0, extent=180, fill="#ee88ff", outline="", tags="entities")

def draw_locked_door(canvas, cx, cy):
    canvas.create_rectangle(cx - 10, cy - 12, cx + 10, cy + 12, fill=STONE, outline=GOLD, width=2, tags="entities")
    canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=GOLD, outline="", tags="entities")
    canvas.create_rectangle(cx - 1, cy - 8, cx + 1, cy + 8, fill="#664400", outline="", tags="entities")

def draw_exit(canvas, cx, cy):
    r = 10
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#1a0a2a", outline=PURPLE, width=3, tags="entities")
    canvas.create_oval(cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3, fill="#2a1a3a", outline="#6633aa", width=1, tags="entities")
    canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#4422aa", outline="", tags="entities")

def draw_status_bar(canvas, y_base, hero, level, high_score, warning=""):
    canvas.delete("status")
    canvas.create_rectangle(0, y_base, WIN_W, y_base + BAR_H, fill="#1a1a22", outline="", tags="status")
    canvas.create_line(0, y_base, WIN_W, y_base, fill=STONE_LIGHT, width=2, tags="status")

    font = ("DejaVu Sans Mono", 11, "bold")
    # Health bar background
    canvas.create_rectangle(10, y_base + 8, 210, y_base + 23, fill="#330000", outline=RED, tags="status")
    # Health bar fill
    hp_frac = max(0, hero["health"]) / 1000.0
    fill_w = int(200 * hp_frac)
    if fill_w > 0:
        canvas.create_rectangle(10, y_base + 8, 10 + fill_w, y_base + 23, fill="#00aa00", outline="", tags="status")
    canvas.create_text(110, y_base + 15, text=f"HP: {hero['health']}/1000", fill=TEXT, font=font, tags="status")

    canvas.create_text(280, y_base + 15, text=f"Score: {hero['score']}", fill=GOLD, font=font, tags="status")
    canvas.create_text(420, y_base + 15, text=f"Level: {level}", fill=TEXT, font=font, tags="status")
    canvas.create_text(520, y_base + 15, text=f"Keys: {hero['keys']}", fill=GOLD, font=font, tags="status")
    canvas.create_text(600, y_base + 15, text=f"Bombs: {hero['potions']}", fill=PURPLE, font=font, tags="status")
    canvas.create_text(720, y_base + 15, text=f"Best: {high_score}", fill=TEXT, font=font, tags="status")

    if warning:
        canvas.create_text(400, y_base + 40, text=warning, fill=RED,
                           font=("DejaVu Sans Mono", 10, "bold"), tags="status")


class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Crypt Runner")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=WIN_W, height=WIN_H, bg=VOID, highlightthickness=0)
        self.canvas.pack()

        self.high_score = load_high_score()
        self.level_index = 0
        self.speed_multiplier = 1.0
        self.state = "playing"  # playing, paused, gameover
        self.hs_reset_shown = False

        # Hero state dict
        self.hero = {
            "x": 0.0,
            "y": 0.0,
            "health": 1000,
            "score": 0,
            "keys": 0,
            "potions": 0,
            "facing_x": 1.0,
            "facing_y": 0.0,
        }

        # Level grid (mutable copy)
        self.grid = []
        self.player_speed = 3.0  # pixels per frame

        # Key tracking
        self.keys_pressed = set()

        # Timers
        self.drain_counter = 0  # counts frames; 30 frames = 0.5s at 60fps

        # Load first level
        self.load_level()

        # Bindings
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Start game loop
        self.tick()

    def load_level(self):
        level_data = LEVELS[self.level_index % len(LEVELS)]
        self.grid = []
        for row_str in level_data:
            row = list(row_str)
            self.grid.append(row)

        # Find player start
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                if self.grid[r][c] == 'P':
                    self.hero["x"] = c * TILE + TILE / 2.0
                    self.hero["y"] = r * TILE + TILE / 2.0
                    self.grid[r][c] = '.'
                    break

        self.drain_counter = 0

    def get_tile(self, px, py):
        """Get grid position from pixel position"""
        c = int(px) // TILE
        r = int(py) // TILE
        if 0 <= r < len(self.grid) and 0 <= c < len(self.grid[0]):
            return r, c
        return -1, -1

    def is_walkable(self, px, py):
        """Check if pixel position is walkable"""
        r, c = self.get_tile(px, py)
        if r < 0:
            return False
        tile = self.grid[r][c]
        return tile not in ('#', 'D')

    def on_key_press(self, event):
        key = event.keysym.lower()
        self.keys_pressed.add(key)

        if key == CONTROLS["pause"][0].lower():
            if self.state == "playing":
                self.state = "paused"
            elif self.state == "paused":
                self.state = "playing"

        if key == CONTROLS["restart"][0].lower():
            if self.state == "gameover":
                self.restart_game()

        if key == CONTROLS["reset_hs"][0].lower():
            if self.state == "gameover":
                self.high_score = 0
                save_high_score(0)
                self.hs_reset_shown = True

        if key == CONTROLS["mute"][0].lower():
            if hasattr(self, 'sounds'):
                self.sounds.toggle_mute()

    def on_key_release(self, event):
        key = event.keysym.lower()
        self.keys_pressed.discard(key)

    def on_close(self):
        if self.hero["score"] > self.high_score:
            self.high_score = self.hero["score"]
            save_high_score(self.high_score)
        self.root.destroy()

    def restart_game(self):
        self.level_index = 0
        self.speed_multiplier = 1.0
        self.hero["health"] = 1000
        self.hero["score"] = 0
        self.hero["keys"] = 0
        self.hero["potions"] = 0
        self.hero["facing_x"] = 1.0
        self.hero["facing_y"] = 0.0
        self.state = "playing"
        self.hs_reset_shown = False
        self.load_level()

    def move_player(self):
        dx, dy = 0.0, 0.0
        speed = self.player_speed

        # Check movement keys
        moving = False
        for k in CONTROLS["up"]:
            if k.lower() in self.keys_pressed:
                dy -= speed
                moving = True
        for k in CONTROLS["down"]:
            if k.lower() in self.keys_pressed:
                dy += speed
                moving = True
        for k in CONTROLS["left"]:
            if k.lower() in self.keys_pressed:
                dx -= speed
                moving = True
        for k in CONTROLS["right"]:
            if k.lower() in self.keys_pressed:
                dx += speed
                moving = True

        if moving and (dx != 0 or dy != 0):
            # Normalize diagonal movement
            if dx != 0 and dy != 0:
                factor = 0.7071
                ndx = dx * factor
                ndy = dy * factor
            else:
                ndx = dx
                ndy = dy

            # Update facing direction
            if ndx != 0 or ndy != 0:
                self.hero["facing_x"] = ndx if ndx != 0 else 0
                self.hero["facing_y"] = ndy if ndy != 0 else 0

            # Try to move with collision detection
            new_x = self.hero["x"] + ndx
            new_y = self.hero["y"] + ndy

            # Check horizontal movement
            if self.can_move_to(new_x, self.hero["y"]):
                self.hero["x"] = new_x
            # Check vertical movement
            if self.can_move_to(self.hero["x"], new_y):
                self.hero["y"] = new_y

        # Check pickups after movement
        self.check_pickups()

    def can_move_to(self, px, py):
        """Check if a position is walkable (with some margin for the player radius)"""
        margin = 8
        # Check all four corners of the player bounding box
        points = [
            (px - margin, py - margin),
            (px + margin, py - margin),
            (px - margin, py + margin),
            (px + margin, py + margin),
        ]
        for ppx, ppy in points:
            r, c = self.get_tile(ppx, ppy)
            if r < 0:
                return False
            if self.grid[r][c] in ('#', 'D'):
                return False
        return True

    def check_pickups(self):
        """Check if player is on a pickup tile and handle it"""
        r, c = self.get_tile(self.hero["x"], self.hero["y"])
        if r < 0:
            return
        tile = self.grid[r][c]
        if tile == 'F':
            self.hero["health"] = min(1000, self.hero["health"] + 100)
            self.grid[r][c] = '.'
        elif tile == 'T':
            self.hero["score"] += 100
            self.grid[r][c] = '.'
        elif tile == 'K':
            self.hero["keys"] += 1
            self.grid[r][c] = '.'
        elif tile == 'B':
            self.hero["potions"] += 1
            self.grid[r][c] = '.'
        elif tile == 'D':
            if self.hero["keys"] > 0:
                self.hero["keys"] -= 1
                self.grid[r][c] = '.'
        elif tile == 'X':
            self.advance_level()

    def advance_level(self):
        self.level_index += 1
        # After last level, loop back and increase speed
        if self.level_index >= len(LEVELS):
            self.level_index = 0
            self.speed_multiplier += 0.25
        self.load_level()

    def draw_level(self):
        self.canvas.delete("level")
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                x = c * TILE
                y = r * TILE
                tile = self.grid[r][c]
                if tile == '#':
                    draw_wall(self.canvas, x, y)
                else:
                    draw_floor(self.canvas, x, y)

    def draw_entities(self):
        self.canvas.delete("entities")
        # Draw items on the grid
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                tile = self.grid[r][c]
                cx = c * TILE + TILE // 2
                cy = r * TILE + TILE // 2
                if tile == 'F':
                    draw_food(self.canvas, cx, cy)
                elif tile == 'T':
                    draw_treasure(self.canvas, cx, cy)
                elif tile == 'K':
                    draw_key(self.canvas, cx, cy)
                elif tile == 'B':
                    draw_bomb_potion(self.canvas, cx, cy)
                elif tile == 'D':
                    draw_locked_door(self.canvas, cx, cy)
                elif tile == 'X':
                    draw_exit(self.canvas, cx, cy)
                elif tile == 'G':
                    # Draw spawner placeholder (will be proper in stage 3)
                    r2 = 10
                    self.canvas.create_oval(cx - r2, cy - r2, cx + r2, cy + r2, fill=SPAWNER, outline="#cc2222", width=2, tags="entities")
                    self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#881111", outline="", tags="entities")

        # Draw player
        draw_player(self.canvas, self.hero["x"], self.hero["y"])

    def update_status(self):
        warning = ""
        if self.hero["health"] < 200:
            warning = "\u26a0 Low health! Find food!"
        draw_status_bar(self.canvas, FIELD_H, self.hero, self.level_index + 1, self.high_score, warning)

    def tick(self):
        if self.state == "playing":
            self.move_player()

            # Passive health drain every 0.5s (30 frames at 60fps)
            self.drain_counter += 1
            if self.drain_counter >= 30:
                self.drain_counter = 0
                self.hero["health"] -= 1
                if self.hero["health"] <= 0:
                    self.hero["health"] = 0
                    self.state = "gameover"
                    if self.hero["score"] > self.high_score:
                        self.high_score = self.hero["score"]
                        save_high_score(self.high_score)

        self.draw_level()
        self.draw_entities()
        self.update_status()

        if self.state == "gameover":
            self.canvas.delete("gameover")
            self.canvas.create_rectangle(200, 200, 600, 380, fill="#1a1a22", outline=RED, width=3, tags="gameover")
            self.canvas.create_text(400, 250, text="GAME OVER", fill=RED,
                                    font=("DejaVu Sans Mono", 28, "bold"), tags="gameover")
            self.canvas.create_text(400, 300, text="Press Enter to play again", fill=TEXT,
                                    font=("DejaVu Sans Mono", 14), tags="gameover")
            self.canvas.create_text(400, 340, text="Press H to reset the high score", fill=TEXT,
                                    font=("DejaVu Sans Mono", 12), tags="gameover")
            if self.hs_reset_shown:
                self.canvas.create_text(400, 365, text="High score reset!", fill=GOLD,
                                        font=("DejaVu Sans Mono", 12, "bold"), tags="gameover")

        if self.state == "paused":
            self.canvas.delete("paused")
            self.canvas.create_rectangle(300, 250, 500, 310, fill="#1a1a22", outline=TEXT, width=2, tags="paused")
            self.canvas.create_text(400, 280, text="PAUSED", fill=TEXT,
                                    font=("DejaVu Sans Mono", 20, "bold"), tags="paused")

        self.root.after(16, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    game = Game()
    game.run()
