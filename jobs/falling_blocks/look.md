## Style
Retro arcade with a dark neon-glow aesthetic. The board sits on a deep navy void with faint grid lines; each piece type has a bright, saturated colour with a lighter top-left highlight and a darker bottom-right shadow on every cell, giving a beveled 3D look. HUD text uses a monospace font in cyan and white.

## Palette
- bg: #0a0a1a — window / board background
- grid: #1a1a3a — faint grid lines on the board
- hud_panel: #12122a — side panel background
- cyan: #00e5ff — score label, borders, accents
- white: #ffffff — values, highlights
- dim: #3a3a6a — ghost piece outline, inactive text
- i_colour: #00e5ff — I piece (cyan)
- o_colour: #ffd600 — O piece (gold)
- t_colour: #aa00ff — T piece (purple)
- s_colour: #00e676 — S piece (green)
- z_colour: #ff1744 — Z piece (red)
- l_colour: #ff9100 — L piece (orange)
- j_colour: #2979ff — J piece (blue)

## How each thing is drawn

**Board background**: A rectangle filled with `bg` covering the 10×20 cell area. Faint grid lines drawn as thin lines in `grid` colour at each cell boundary.

**Locked cells / falling piece cells**: Each cell is drawn as a filled rectangle in the piece's colour, with a 2px lighter highlight strip on the top and left edges (a lighter version of the colour) and a 2px darker shadow strip on the bottom and right edges, giving a beveled look. Cell size is 28×28 px.

**Ghost piece**: Same cell size, drawn as an outlined rectangle (no fill) in `dim` colour, 2px stroke.

**Next piece preview**: A small box in the side panel with the same beveled cells at the same size, showing the next piece centered in a 4×4 area.

**HUD text**: ("DejaVu Sans Mono", 16, "bold") for labels in `cyan`, ("DejaVu Sans Mono", 18, "bold") for values in `white`. Labels: SCORE, LEVEL, ROWS, HIGH SCORE stacked vertically in the side panel.

**GAME OVER overlay**: Large text ("DejaVu Sans Mono", 32, "bold") in `z_colour` (red), centered over the board. Below it, "Press Enter to play again" in `white`, size 16.

**PAUSED overlay**: Same style, text "PAUSED" in `cyan`, centered over board.

**Board border**: A 3px rectangle outline in `cyan` around the entire 10×20 grid area.

## Sounds

```python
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
```

- **move**: plays on Left/Right arrow press
- **rotate**: plays on Up arrow press
- **hard_drop**: plays on Space press
- **lock**: plays when a piece locks into the board
- **clear**: plays when 1–3 rows are cleared
- **tetris**: plays when 4 rows are cleared (replaces clear)
- **level_up**: plays when the level increases
- **game_over**: plays when the game ends
- **music**: loops during gameplay

Toggle sound on/off with **M** key (not used by game controls).

## Look sample

```python
import tkinter as tk

CELL = 28
COLS = 10
ROWS = 20
BOARD_W = COLS * CELL
BOARD_H = ROWS * CELL
PANEL_W = 200
WIN_W = BOARD_W + PANEL_W + 40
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


def draw_hud_text(canvas, px, py):
    font_label = ("DejaVu Sans Mono", 14, "bold")
    font_value = ("DejaVu Sans Mono", 18, "bold")
    y = py + 20
    labels = [("SCORE", "12450"), ("LEVEL", "3"), ("ROWS", "47"), ("HIGH SCORE", "89200")]
    for label, value in labels:
        canvas.create_text(px + 15, y, text=label, fill=CYAN, font=font_label, anchor="nw")
        y += 28
        canvas.create_text(px + 15, y, text=value, fill=WHITE, font=font_value, anchor="nw")
        y += 40


def draw_next_piece_label(canvas, px, py):
    canvas.create_text(px + PANEL_W // 2, py + 10, text="NEXT", fill=CYAN,
                        font=("DejaVu Sans Mono", 16, "bold"), anchor="n")


def draw_next_piece(canvas, px, py, cells, color, size=CELL):
    min_r = min(r for r, c in cells)
    max_r = max(r for r, c in cells)
    min_c = min(c for r, c in cells)
    max_c = max(c for r, c in cells)
    pw = (max_c - min_c + 1) * size
    ph = (max_r - min_r + 1) * size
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


def draw_paused_overlay(canvas, bx, by):
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2,
                        text="PAUSED", fill=CYAN,
                        font=("DejaVu Sans Mono", 36, "bold"), anchor="center")


# --- Demo still picture ---

def make_demo():
    root = tk.Tk()
    root.title("Tetris - Look Sample")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=WIN_W, height=WIN_H, bg=BG, highlightthickness=0)
    canvas.pack()

    draw_background(canvas)

    bx, by = BOARD_X, BOARD_Y
    draw_board_grid(canvas, bx, by)

    # Fake locked board state
    board = [[None] * COLS for _ in range(ROWS)]
    # Bottom rows partially filled
    bottom_colors = ["I", "O", "T", "S", "Z", "L", "J"]
    for c in range(7):
        board[ROWS - 1][c] = PIECE_COLORS[bottom_colors[c]]
    for c in range(5):
        board[ROWS - 2][c] = PIECE_COLORS[bottom_colors[c]]
    for c in range(3):
        board[ROWS - 3][c] = PIECE_COLORS[bottom_colors[c]]
    board[ROWS - 1][8] = PIECE_COLORS["I"]
    board[ROWS - 1][9] = PIECE_COLORS["O"]
    board[ROWS - 2][7] = PIECE_COLORS["T"]
    board[ROWS - 2][8] = PIECE_COLORS["S"]
    board[ROWS - 3][5] = PIECE_COLORS["L"]
    board[ROWS - 4][6] = PIECE_COLORS["Z"]

    draw_locked_board(canvas, bx, by, board)

    # Current falling piece (T shape, purple) at roughly row 5, col 4
    current_cells = [(0, 1), (1, 0), (1, 1), (1, 2)]  # T shape offsets
    current_row = 5
    current_col = 3
    piece_color = PIECE_COLORS["T"]
    piece_abs = [(current_row + r, current_col + c) for r, c in current_cells]
    draw_piece(canvas, bx, by, piece_abs, piece_color)

    # Ghost piece (same T shape at bottom)
    ghost_row = ROWS - 3
    ghost_cells_abs = [(ghost_row + r, current_col + c) for r, c in current_cells]
    draw_ghost_piece(canvas, bx, by, ghost_cells_abs)

    draw_board_border(canvas, bx, by)

    # Side panel
    px = bx + BOARD_W + 20
    py = by
    draw_hud_panel(canvas, px, py)
    draw_hud_text(canvas, px, py)

    # Next piece preview (S shape, green)
    next_cells = [(0, 0), (0, 1), (1, 1), (1, 2)]  # S shape
    next_y_label = py + 200
    draw_next_piece_label(canvas, px, next_y_label)
    draw_next_piece(canvas, px, next_y_label + 20, next_cells, PIECE_COLORS["S"])

    root.mainloop()


make_demo()
```
