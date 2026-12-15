import tkinter as tk
import random
import sys
import json
import os

try:
    from soundkit import Sounds
except ImportError:
    Sounds = None

CELL = 28
COLS = 10
ROWS = 20
BOARD_W = COLS * CELL
BOARD_H = ROWS * CELL
PANEL_W = 200
WIN_W = BOARD_W + PANEL_W + 60
WIN_H = BOARD_H + 40
BOARD_X = 20
BOARD_Y = 20

BG = "#0a0a1a"
GRID = "#1a1a3a"
HUD_PANEL = "#12122a"
CYAN = "#00e5ff"
WHITE = "#ffffff"
DIM = "#3a3a6a"

PIECE_COLORS = {
    "I": "#00e5ff",
    "O": "#ffd600",
    "T": "#aa00ff",
    "S": "#00e676",
    "Z": "#ff1744",
    "L": "#ff9100",
    "J": "#2979ff",
}

PIECE_SHAPES = {
    "I": [(0, 1), (1, 1), (2, 1), (3, 1)],
    "O": [(0, 0), (0, 1), (1, 0), (1, 1)],
    "T": [(0, 1), (1, 0), (1, 1), (1, 2)],
    "S": [(0, 1), (0, 2), (1, 0), (1, 1)],
    "Z": [(0, 0), (0, 1), (1, 1), (1, 2)],
    "L": [(0, 1), (1, 1), (2, 1), (2, 0)],
    "J": [(0, 0), (0, 1), (1, 1), (2, 1)],
}

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "falling_blocks.json")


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


SOUNDS = {
    "lock": [
        ("tone", 220, 0.06, "square"),
        ("tone", 330, 0.06, "square"),
    ],
    "clear": [
        ("notes", "C5 E5 G5 C6", 0.07, "square"),
    ],
    "tetris": [
        ("notes", "C5 E5 G5 C6 E6 G6", 0.06, "square"),
    ],
    "level_up": [
        ("sweep", 300, 900, 0.25, "square"),
    ],
    "game_over": [
        ("notes", "G4 E4 C4 G3", 0.2, "triangle"),
        ("rest", 0.1),
        ("noise", 0.3, "low"),
    ],
    "move": [
        ("tone", 600, 0.03, "square"),
    ],
    "hard_drop": [
        ("sweep", 800, 200, 0.08, "square"),
        ("noise", 0.05, "mid"),
    ],
    "rotate": [
        ("tone", 500, 0.04, "square"),
        ("tone", 700, 0.04, "square"),
    ],
    "music": [
        ("notes", "E4 G4 A4 B4 - A4 G4 E4 D4 E4 - G4 A4 - G4 E4 D4 C4 D4 - E4 - - -", 0.25, "triangle"),
    ],
}


def lighten(hex_color, factor=0.35):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    r = min(255, int(r + (255 - r) * factor))
    g = min(255, int(g + (255 - g) * factor))
    b = min(255, int(b + (255 - b) * factor))
    return f"#{r:02x}{g:02x}{b:02x}"


def darken(hex_color, factor=0.35):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    r = max(0, int(r * (1 - factor)))
    g = max(0, int(g * (1 - factor)))
    b = max(0, int(b * (1 - factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def draw_background(canvas):
    canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill=BG, outline="")


def draw_board_grid(canvas, bx, by):
    canvas.create_rectangle(bx, by, bx + BOARD_W, by + BOARD_H, fill=BG, outline="")
    for c in range(COLS + 1):
        canvas.create_line(bx + c * CELL, by, bx + c * CELL, by + BOARD_H, fill=GRID, width=1)
    for r in range(ROWS + 1):
        canvas.create_line(bx, by + r * CELL, bx + BOARD_W, by + r * CELL, fill=GRID, width=1)


def draw_board_border(canvas, bx, by):
    canvas.create_rectangle(bx - 2, by - 2, bx + BOARD_W + 2, by + BOARD_H + 2,
                            outline=CYAN, width=3)


def draw_cell(canvas, x, y, color, size=CELL):
    canvas.create_rectangle(x + 1, y + 1, x + size - 1, y + size - 1, fill=color, outline="")
    canvas.create_rectangle(x + 1, y + 1, x + size - 1, y + 5, fill=lighten(color, 0.4), outline="")
    canvas.create_rectangle(x + 1, y + 1, x + 5, y + size - 1, fill=lighten(color, 0.25), outline="")
    canvas.create_rectangle(x + 1, y + size - 5, x + size - 1, y + size - 1, fill=darken(color, 0.4), outline="")
    canvas.create_rectangle(x + size - 5, y + 1, x + size - 1, y + size - 1, fill=darken(color, 0.25), outline="")


def draw_ghost_cell(canvas, x, y, size=CELL):
    canvas.create_rectangle(x + 2, y + 2, x + size - 2, y + size - 2,
                            outline=DIM, width=2, fill="")


def draw_ghost_piece(canvas, bx, by, cells, size=CELL):
    for (r, c) in cells:
        draw_ghost_cell(canvas, bx + c * size, by + r * size, size)


def draw_piece(canvas, bx, by, cells, color, size=CELL):
    for (r, c) in cells:
        draw_cell(canvas, bx + c * size, by + r * size, color, size)


def draw_locked_board(canvas, bx, by, board, size=CELL):
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c]:
                draw_cell(canvas, bx + c * size, by + r * size, board[r][c], size)


def draw_hud_panel(canvas, px, py):
    canvas.create_rectangle(px, py, px + PANEL_W, py + BOARD_H, fill=HUD_PANEL, outline=CYAN, width=2)


def draw_hud_text(canvas, px, py, score, level, rows_cleared, high_score):
    font_label = ("DejaVu Sans Mono", 14, "bold")
    font_value = ("DejaVu Sans Mono", 18, "bold")
    y = py + 20
    labels = [("SCORE", str(score)), ("LEVEL", str(level)), ("ROWS", str(rows_cleared)), ("HIGH SCORE", str(high_score))]
    for label, value in labels:
        canvas.create_text(px + 15, y, text=label, fill=CYAN, font=font_label, anchor="nw")
        y += 28
        canvas.create_text(px + 15, y, text=value, fill=WHITE, font=font_value, anchor="nw")
        y += 40


def draw_next_piece_label(canvas, px, py):
    canvas.create_text(px + PANEL_W // 2, py + 10, text="NEXT", fill=CYAN,
                        font=("DejaVu Sans Mono", 16, "bold"), anchor="n")


def draw_next_piece(canvas, px, py, cells, color, size=CELL):
    if not cells:
        return
    min_r = min(r for r, c in cells)
    max_r = max(r for r, c in cells)
    min_c = min(c for r, c in cells)
    max_c = max(c for r, c in cells)
    pw = (max_c - min_c + 1) * size
    ox = px + (PANEL_W - pw) // 2
    oy = py + 30
    for (r, c) in cells:
        draw_cell(canvas, ox + (c - min_c) * size, oy + (r - min_r) * size, color, size)


def draw_game_over_overlay(canvas, bx, by):
    canvas.create_rectangle(bx, by, bx + BOARD_W, by + BOARD_H, fill="", outline="")
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2 - 20,
                        text="GAME OVER", fill="#ff1744",
                        font=("DejaVu Sans Mono", 30, "bold"), anchor="center")
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2 + 20,
                        text="Press Enter to play again", fill=WHITE,
                        font=("DejaVu Sans Mono", 14, "bold"), anchor="center")
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2 + 50,
                        text="Press H to reset the high score", fill=WHITE,
                        font=("DejaVu Sans Mono", 14, "bold"), anchor="center")


def draw_paused_overlay(canvas, bx, by):
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2,
                        text="PAUSED", fill=CYAN,
                        font=("DejaVu Sans Mono", 36, "bold"), anchor="center")


class TetrisGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Falling Blocks")
        self.root.resizable(False, False)

        self.sounds = None
        if Sounds is not None:
            try:
                self.sounds = Sounds(self.root, SOUNDS)
            except Exception:
                self.sounds = None

        self.canvas = tk.Canvas(self.root, width=WIN_W, height=WIN_H, bg=BG, highlightthickness=0)
        self.canvas.pack()

        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.level = 1
        self.rows_cleared = 0
        self.high_score = load_high_score()
        self.paused = False
        self.game_over = False
        self.hs_reset_shown = False

        self.current_piece = None
        self.current_color = None
        self.current_cells = None
        self.current_row = 0
        self.current_col = 0

        self.next_piece = None
        self.next_color = None
        self.next_cells = None

        self.piece_tag = "piece"
        self.ghost_tag = "ghost"
        self.overlay_tag = "overlay"
        self.hud_tag = "hud"

        self.root.bind("<Left>", self.on_left)
        self.root.bind("<Right>", self.on_right)
        self.root.bind("<Up>", self.on_up)
        self.root.bind("<Down>", self.on_down)
        self.root.bind("<space>", self.on_space)
        self.root.bind("<p>", self.on_pause)
        self.root.bind("<P>", self.on_pause)
        self.root.bind("<Return>", self.on_enter)
        self.root.bind("<m>", self.on_mute)
        self.root.bind("<M>", self.on_mute)
        self.root.bind("<h>", self.on_h)
        self.root.bind("<H>", self.on_h)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.spawn_piece()
        self.gravity_timer = 0
        if self.sounds:
            self.sounds.start_music("music")
        self.tick()

    def get_fall_interval(self):
        return max(100, 800 - (self.level - 1) * 70)

    def spawn_piece(self):
        if self.next_piece is not None:
            self.current_piece = self.next_piece
            self.current_color = self.next_color
            self.current_cells = self.next_cells
        else:
            self.current_piece = random.choice(list(PIECE_SHAPES.keys()))
            self.current_color = PIECE_COLORS[self.current_piece]
            self.current_cells = PIECE_SHAPES[self.current_piece]

        self.current_row = 0
        self.current_col = (COLS - 3) // 2

        self.next_piece = random.choice(list(PIECE_SHAPES.keys()))
        self.next_color = PIECE_COLORS[self.next_piece]
        self.next_cells = PIECE_SHAPES[self.next_piece]

        if self.check_collision(self.current_row, self.current_col, self.current_cells):
            self.game_over = True
            if self.sounds:
                self.sounds.play("game_over")
                self.sounds.stop_music()

    def check_collision(self, row, col, cells):
        for (r, c) in cells:
            abs_r = row + r
            abs_c = col + c
            if abs_c < 0 or abs_c >= COLS or abs_r >= ROWS:
                return True
            if abs_r >= 0 and self.board[abs_r][abs_c]:
                return True
        return False

    def get_absolute_cells(self, row, col, cells):
        return [(row + r, col + c) for (r, c) in cells]

    def lock_piece(self):
        abs_cells = self.get_absolute_cells(self.current_row, self.current_col, self.current_cells)
        for (r, c) in abs_cells:
            if 0 <= r < ROWS and 0 <= c < COLS:
                self.board[r][c] = self.current_color
        if self.sounds:
            self.sounds.play("lock")
        self.clear_rows()
        self.spawn_piece()

    def clear_rows(self):
        rows_to_clear = []
        for r in range(ROWS):
            if all(self.board[r][c] for c in range(COLS)):
                rows_to_clear.append(r)

        num_cleared = len(rows_to_clear)
        if num_cleared == 0:
            return

        for r in sorted(rows_to_clear, reverse=True):
            del self.board[r]
            self.board.insert(0, [None] * COLS)

        score_map = {1: 100, 2: 300, 3: 500, 4: 800}
        self.score += score_map.get(num_cleared, 0) * self.level
        self.rows_cleared += num_cleared

        if self.sounds:
            if num_cleared == 4:
                self.sounds.play("tetris")
            else:
                self.sounds.play("clear")

        new_level = (self.rows_cleared // 10) + 1
        if new_level > self.level:
            self.level = new_level
            if self.sounds:
                self.sounds.play("level_up")

        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)

    def move_piece(self, dr, dc):
        if self.game_over or self.paused:
            return
        new_row = self.current_row + dr
        new_col = self.current_col + dc
        if not self.check_collision(new_row, new_col, self.current_cells):
            self.current_row = new_row
            self.current_col = new_col

    def rotate_cells_cw(self, cells):
        return [(-c, r) for (r, c) in cells]

    def on_left(self, event=None):
        if not self.game_over and not self.paused:
            self.move_piece(0, -1)
            if self.sounds:
                self.sounds.play("move")

    def on_right(self, event=None):
        if not self.game_over and not self.paused:
            self.move_piece(0, 1)
            if self.sounds:
                self.sounds.play("move")

    def on_up(self, event=None):
        if self.game_over or self.paused:
            return
        rotated = self.rotate_cells_cw(self.current_cells)
        if not self.check_collision(self.current_row, self.current_col, rotated):
            self.current_cells = rotated
            if self.sounds:
                self.sounds.play("rotate")
        elif not self.check_collision(self.current_row, self.current_col - 1, rotated):
            self.current_cells = rotated
            self.current_col -= 1
            if self.sounds:
                self.sounds.play("rotate")
        elif not self.check_collision(self.current_row, self.current_col + 1, rotated):
            self.current_cells = rotated
            self.current_col += 1
            if self.sounds:
                self.sounds.play("rotate")

    def on_down(self, event=None):
        if self.game_over or self.paused:
            return
        new_row = self.current_row + 1
        if not self.check_collision(new_row, self.current_col, self.current_cells):
            self.current_row = new_row
            self.score += 1
            if self.score > self.high_score:
                self.high_score = self.score

    def on_space(self, event=None):
        if self.game_over or self.paused:
            return
        if self.sounds:
            self.sounds.play("hard_drop")
        rows_dropped = 0
        while not self.check_collision(self.current_row + 1, self.current_col, self.current_cells):
            self.current_row += 1
            rows_dropped += 1
        self.score += rows_dropped * 2
        if self.score > self.high_score:
            self.high_score = self.score
        self.lock_piece()

    def on_pause(self, event=None):
        if self.game_over:
            return
        self.paused = not self.paused

    def on_enter(self, event=None):
        if not self.game_over:
            return
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.level = 1
        self.rows_cleared = 0
        self.hs_reset_shown = False
        self.paused = False
        self.game_over = False
        self.current_piece = None
        self.current_color = None
        self.current_cells = None
        self.current_row = 0
        self.current_col = 0
        self.next_piece = None
        self.next_color = None
        self.next_cells = None
        self.gravity_timer = 0
        self.spawn_piece()
        if self.sounds:
            self.sounds.start_music("music")

    def on_mute(self, event=None):
        if self.sounds:
            self.sounds.toggle_mute()

    def on_h(self, event=None):
        if self.game_over:
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    def on_close(self):
        save_high_score(self.high_score)
        self.root.destroy()

    def get_ghost_row(self):
        ghost_row = self.current_row
        while not self.check_collision(ghost_row + 1, self.current_col, self.current_cells):
            ghost_row += 1
        return ghost_row

    def tick(self):
        if not self.game_over and not self.paused:
            self.gravity_timer += 16
            if self.gravity_timer >= self.get_fall_interval():
                self.gravity_timer = 0
                new_row = self.current_row + 1
                if not self.check_collision(new_row, self.current_col, self.current_cells):
                    self.current_row = new_row
                else:
                    self.lock_piece()

        self.draw()
        self.root.after(16, self.tick)

    def draw(self):
        self.canvas.delete("all")
        draw_background(self.canvas)

        bx, by = BOARD_X, BOARD_Y
        draw_board_grid(self.canvas, bx, by)
        draw_locked_board(self.canvas, bx, by, self.board)

        if not self.game_over:
            ghost_row = self.get_ghost_row()
            ghost_abs = self.get_absolute_cells(ghost_row, self.current_col, self.current_cells)
            draw_ghost_piece(self.canvas, bx, by, ghost_abs)

            piece_abs = self.get_absolute_cells(self.current_row, self.current_col, self.current_cells)
            draw_piece(self.canvas, bx, by, piece_abs, self.current_color)

        draw_board_border(self.canvas, bx, by)

        px = bx + BOARD_W + 20
        py = by
        draw_hud_panel(self.canvas, px, py)
        draw_hud_text(self.canvas, px, py, self.score, self.level, self.rows_cleared, self.high_score)

        next_label_y = py + 322
        draw_next_piece_label(self.canvas, px, next_label_y)
        draw_next_piece(self.canvas, px, next_label_y + 20, self.next_cells, self.next_color)

        if self.game_over:
            draw_game_over_overlay(self.canvas, bx, by)
        elif self.paused:
            draw_paused_overlay(self.canvas, bx, by)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    game = TetrisGame()
    game.run()
