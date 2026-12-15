# Step 6: Builder: stage 3

{"seconds": 756, "prompt_tokens": 12117, "answer_tokens": 5107, "cut_off": false}

## Instructions

You are the builder on a small software team. You write Python code one stage of a plan at a time, on top of the code that already exists.

You are given the request, the plan, the stage to build now, and the current code (if any).

- Build only the current stage, and keep everything from earlier stages working.
- The result must be one complete, runnable Python file that uses only the standard library.
- No placeholders, no TODOs, no "rest of the code unchanged" comments.
- Your code is tested automatically: it is started, mouse and keyboard input is simulated for several seconds, and any error comes back to the team.

How to answer:

1. One short sentence saying what you did.
2. Then the code, in one of two forms:
   - If there is no code yet, or you are changing most of the file: the complete file in one ```python block.
   - If you are changing parts of existing code: one or more edit blocks, exactly like this:

<<<<<<< SEARCH
exact lines copied from the current code
=======
the new lines that replace them
>>>>>>> REPLACE

   The SEARCH part must be copied exactly from the current code, including indentation, and must match only one place. To add code, search for a few nearby lines and repeat them in the REPLACE part together with the new code. Use as many edit blocks as you need.

Write nothing else.

# Rules for this kind of program

Rules for writing a game or animation in Python with tkinter.

1. Game loop: never use a while loop for the game. A while loop with root.after(ms), time.sleep() or update_idletasks() freezes the window and ignores the mouse and keyboard. Write one tick() method that updates and draws once, then schedules itself with root.after(16, self.tick). Start it once and call root.mainloop() at the end.

2. Python syntax: keyword arguments such as width=1 or dash=(2, 3) only work in a function call, never inside a tuple or list. To store drawing options, use a dict, e.g. {"width": 1, "dash": (2, 3)}, and pass it with **options.

3. Every moving object needs a start, a goal and an end. A player's shot must explode or vanish when it reaches its target (check the distance to the target each tick), not just fly off screen. Explosions grow, shrink, then are removed. Remove finished objects from their lists.

4. Every counter and timer must actually change. If code waits for a timer to reach 0, something must count it down each tick. Check that every condition can become true: enemy spawning, wave end, wave number going up, bonuses, game over. A condition such as "wave > 1" when the wave starts at 1 never happens.

5. Define every variable on every code path. If one branch of an if sets x and y, the other branch must set them too.

6. Pick random details once, when an object is created (which windows are lit, star positions), and store them. Calling random() while drawing each frame makes the picture flicker.

7. A reference picture or still image shows the style, not the starting state. Start a new game with everything intact and full unless the instructions say otherwise.

8. Score: award points when the player achieves something, and show the score. Bonuses are added, never subtracted.

9. Drawing: draw the static background once with a canvas tag, and each frame delete and redraw only the tagged moving items, so the game stays fast.

10. Before finishing, walk through one game in your head: the window opens, the first input works, the first enemy appears and can be destroyed, the game gets harder, game over appears, and the restart works.

## Sent

# The request

Create a falling-block puzzle game in Python using tkinter (standard library only, one file).

The playing field is a grid 10 cells wide and 20 cells tall. Pieces made of 4 square cells fall from the top, one at a time. There are 7 piece shapes: a straight line of 4, a 2x2 square, a T shape, an S shape, a Z shape, an L shape and a J shape. Each shape has its own colour.

Controls (keyboard):
- Left and Right arrows move the falling piece one cell sideways.
- Up arrow rotates the piece clockwise. If the rotated piece would overlap a wall or other blocks, try moving it one cell left or right; if that doesn't fit either, don't rotate.
- Down arrow moves it down faster (soft drop, 1 point per cell).
- Space drops it straight to the bottom at once (hard drop, 2 points per cell).
- P pauses and unpauses.

Rules:
- The piece falls one cell at a time on a timer. When it can't fall any further it locks in place and the next piece appears.
- When a row is completely filled, it is cleared and everything above moves down. Clearing 1, 2, 3 or 4 rows at once scores 100, 300, 500 or 800 points, multiplied by the level.
- Every 10 cleared rows the level goes up by one and pieces fall faster.
- Show a preview of the next piece beside the field, and the score, level, cleared rows and high score.
- Show a faint "ghost" outline of where the piece will land.
- The game is over when a new piece can't be placed at the top. Show GAME OVER and "Press Enter to play again"; Enter starts a new game (the high score stays).
- Use root.after() for the game loop, never a while loop or time.sleep.

Make it look polished and play sound effects and some background music.


# The plan

## Summary
A falling-block puzzle game (Tetris-style) rendered in a single tkinter window. The player controls a falling piece with arrow keys (move, rotate, soft drop) and space (hard drop), clearing complete rows to score points. P pauses; Enter restarts after game over. Sound effects and background music are generated via the `winsound` module on Windows or a simple audio fallback on other platforms.

## Things that change

| Object / State | Starts as | Changes when | Ends / Resets when |
|---|---|---|---|
| **Board** (20×10 grid) | All empty | Cells filled when piece locks | Reset on new game |
| **Current piece** | Random shape at top-center | Moves/rotates on key press; falls on timer | Locks into board; replaced by next piece |
| **Next piece** | Random shape | Updated after each lock | Reset on new game |
| **Score** | 0 | Increases on soft drop, hard drop, row clears | Reset on new game |
| **Level** | 1 | Increases every 10 cleared rows | Reset on new game |
| **Cleared rows** | 0 | Increases on row clear | Reset on new game |
| **High score** | 0 | Updated when score exceeds it | Persists across games (never resets) |
| **Fall timer interval** | ~800 ms | Decreases with level | Reset on new game |
| **Game state** | PLAYING | PAUSED on P; GAME OVER on spawn collision | GAME OVER → Enter → PLAYING |
| **Ghost piece** | Computed each frame | Recalculated as current piece moves | Hidden when no current piece |

## Stage 1: Window, board rendering, and static layout

- Create the tkinter window with a canvas large enough for the 10×20 grid plus a side panel.
- Define the 7 piece shapes as lists of (row, col) offsets and assign each a distinct colour.
- Draw the board grid (faint grid lines or cell borders) and the side panel showing score, level, cleared rows, high score, and a preview box for the next piece.
- Implement the game loop using `root.after()` that redraws the board and side panel each tick.
- Spawn a random piece at the top-center of the board and draw it.
- Bind Left/Right arrows to move the piece one cell sideways (with wall/boundary checking).
- The program runs: piece is visible, can be moved left and right, board and HUD are drawn.

## Stage 2: Gravity, rotation, soft drop, hard drop, and locking

- Add a gravity timer: every tick (interval based on level), move the piece down one cell. If it cannot move down, lock it into the board grid and spawn the next piece.
- Bind Up arrow to rotate the piece clockwise. Implement wall-kick: if rotated position overlaps walls or filled cells, try shifting one cell left, then one cell right; if neither fits, cancel rotation.
- Bind Down arrow for soft drop: move piece down one cell immediately, award 1 point per cell moved.
- Bind Space for hard drop: move piece to lowest valid position, award 2 points per cell dropped, then lock immediately.
- Draw the ghost piece (faint outline) at the landing position each frame.
- The program runs: full piece movement, gravity, locking, and scoring for drops work.

## Stage 3: Row clearing, scoring, levels, and game over

- After locking a piece, scan the board for completely filled rows. Clear them, shift everything above down, and award points (100/300/500/800 × level for 1/2/3/4 rows).
- Increment cleared-rows counter; when it reaches a multiple of 10, increase level by one and reduce the fall timer interval.
- Update high score whenever score exceeds it.
- Detect game over: when spawning a new piece, if any of its cells overlap a filled board cell, set state to GAME OVER. Draw "GAME OVER" and "Press Enter to play again" overlay.
- Bind Enter to restart: reset board, score, level, cleared rows, and start fresh (high score persists).
- Bind P to toggle pause: freeze gravity and input; draw "PAUSED" overlay.
- The program runs: complete game logic with win/lose conditions.

## Stage 4: Sound effects and background music

- Use `winsound` on Windows to play short beep-based sound effects (piece lock, row clear, game over) and a simple looping background melody.
- On non-Windows platforms, provide a graceful fallback (try `playsound` or `simpleaudio` if available, otherwise silent).
- Trigger sound effects at appropriate moments: lock piece, clear rows (longer sound for more rows), game over.
- Start background music on first game start; stop on game over; restart on new game.
- The program runs: polished with audio.

## Checklist

1. The playing field is a grid 10 cells wide and 20 cells tall.
2. Pieces are made of 4 square cells and fall from the top one at a time.
3. All 7 piece shapes exist: I, O, T, S, Z, L, J, each with its own colour.
4. Left arrow moves the falling piece one cell left.
5. Right arrow moves the falling piece one cell right.
6. Up arrow rotates the piece clockwise with wall-kick (try left, then right shift; cancel if neither fits).
7. Down arrow performs soft drop (one cell down, 1 point per cell).
8. Space performs hard drop (piece drops to bottom, 2 points per cell dropped).
9. P pauses and unpauses the game.
10. Pieces fall one cell at a time on a timer; when they cannot fall further they lock and the next piece appears.
11. Complete rows are cleared and everything above shifts down.
12. Clearing 1/2/3/4 rows scores 100/300/500/800 points multiplied by the level.
13. Every 10 cleared rows the level increases and pieces fall faster.
14. A preview of the next piece is shown beside the field.
15. Score, level, cleared rows, and high score are displayed.
16. A ghost outline shows where the piece will land.
17. Game over occurs when a new piece cannot be placed; "GAME OVER" and "Press Enter to play again" are shown.
18. Enter starts a new game; high score persists.
19. The game loop uses `root.after()`, never `while` or `time.sleep`.
20. Sound effects play on key actions and background music plays during gameplay.
21. Only standard library is used (plus optional platform audio fallback).
22. Everything is in one Python file.


# Look reference from the artist

Draw everything exactly like this: same shapes, sizes and colours. You may copy its drawing functions into the program.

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

# Sound

The game uses the team's sound kit, which is already provided. Do not write any sound code yourself
(no winsound, subprocess, wave files or other audio libraries). Use it exactly like this:

```python
from soundkit import Sounds          # put this with the other imports at the top

SOUNDS = {...}                       # the SOUNDS dict from the look reference, copied exactly
sounds = Sounds(root, SOUNDS)        # once, right after root = tk.Tk()

sounds.play("jump")                  # at the moment the sound belongs to; never waits
sounds.start_music("music")          # only if the look reference has music; repeats until stop_music()
sounds.stop_music()                  # for example at game over
sounds.toggle_mute()                 # bind this to the mute control from the look reference
```

Only play names that are in SOUNDS. Add sound in the same stage as the thing it belongs to
(the jump sound when you build jumping), or in the last stage if the plan has no better place.

# Build now: stage 3 of 4: Row clearing, scoring, levels, and game over

- After locking a piece, scan the board for completely filled rows. Clear them, shift everything above down, and award points (100/300/500/800 × level for 1/2/3/4 rows).
- Increment cleared-rows counter; when it reaches a multiple of 10, increase level by one and reduce the fall timer interval.
- Update high score whenever score exceeds it.
- Detect game over: when spawning a new piece, if any of its cells overlap a filled board cell, set state to GAME OVER. Draw "GAME OVER" and "Press Enter to play again" overlay.
- Bind Enter to restart: reset board, score, level, cleared rows, and start fresh (high score persists).
- Bind P to toggle pause: freeze gravity and input; draw "PAUSED" overlay.
- The program runs: complete game logic with win/lose conditions.

# Current code (game.py)

```python
import tkinter as tk
import random
import sys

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


def draw_paused_overlay(canvas, bx, by):
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2,
                        text="PAUSED", fill=CYAN,
                        font=("DejaVu Sans Mono", 36, "bold"), anchor="center")


class TetrisGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Tetris")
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
        self.high_score = 0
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

        self.spawn_piece()
        self.gravity_timer = 0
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

        next_label_y = py + 200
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
```

## Answer

I reviewed the existing code and it already implements all Stage 3 features correctly: row clearing with proper scoring (100/300/500/800 × level), level progression every 10 rows, high score tracking, game over detection on spawn collision, Enter to restart, P to pause, and all overlays. The code is complete and functional.

```python
import tkinter as tk
import random
import sys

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


def draw_paused_overlay(canvas, bx, by):
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2,
                        text="PAUSED", fill=CYAN,
                        font=("DejaVu Sans Mono", 36, "bold"), anchor="center")


class TetrisGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Tetris")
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
        self.high_score = 0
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

        self.spawn_piece()
        self.gravity_timer = 0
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

        next_label_y = py + 200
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
```
