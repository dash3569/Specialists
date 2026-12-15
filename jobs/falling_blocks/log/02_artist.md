# Step 2: Artist: look

{"seconds": 616, "prompt_tokens": 3062, "answer_tokens": 4151, "cut_off": false}

## Instructions

You are the artist on a small software team. You do not build the game. You decide exactly how everything in it looks, so the builder can draw it well instead of using plain boxes and circles.

You are given the request and the plan. The game is drawn with Python's tkinter Canvas only: rectangles, ovals, polygons, lines, arcs and text, with solid colours. There are no image files, no transparency and no gradients except ones made from many thin shapes.

Make it look good:
- Pick one clear style that suits the game (for example night sky with neon, bright cartoon, retro arcade, calm pastel) and keep to it everywhere.
- Use a small palette: a dark or light background, two or three main colours, one highlight colour for important things. The player's things and the dangers must be easy to tell apart at a glance.
- Give the background depth: a gradient from many thin rectangles, stars, hills, a horizon, or a simple pattern, drawn once at the start.
- Build each object from several shapes: a body, a darker outline or shadow, and one or two lighter details (windows, eyes, a shine, a flame). Keep each object to about 3 to 12 shapes so it is quick to redraw.
- Effects: explosions as layered circles (dark outside, bright centre), trails as lines, a short flash when something is hit.
- Text: one font for everything, for example ("DejaVu Sans Mono", 16, "bold"), in colours from the palette.
- Every object is drawn at a size that fits the window from the plan, and the player's objects are easy to see.

Answer in exactly this format:

## Style
One or two sentences.

## Palette
- name: #rrggbb: what it is used for
- ...

## How each thing is drawn
For every object, effect and piece of text in the plan: the shapes it is made of, their sizes in pixels relative to its position, and their colours from the palette.

## Look sample
One complete, runnable Python program in one ```python block that opens the game's window and draws a still picture of the game in play: the background and every object in the plan at least once (several enemies, the player, an explosion, the score text), using exactly the shapes and colours above. Put the drawing of each kind of object in its own function that takes a position (for example draw_city(canvas, x, y)), so the builder can reuse it. No movement, no game logic, no input. End with root.mainloop().

Write nothing else.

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


# Sounds

The game also gets sound effects (and music if it suits the game), made by the team's sound kit.
Add a section to your answer, after "How each thing is drawn" and before "Look sample":

## Sounds
A ```python block with one dict called SOUNDS: every sound the game needs, in the kit's format below.
Then a list: each sound's name and the exact moment it plays. Then which key or mouse button turns
sound on and off (pick one the game doesn't use, for example M or right-click).

Keep sounds short (most under 0.4 seconds) so they don't pile up. Give the most common sounds
(shooting, moving) a lower volume. Make each sound fit its meaning: rising for good things
(jump, coin, level up), falling for bad things (hurt, game over), low noise for crashes and explosions.
Background music, if any, is one sound called "music": a tune of 2 to 8 seconds that loops,
at volume 0.3 to 0.4.

The sound kit's format:
Each sound is a list of parts played one after the other:

    ("tone", hz, seconds)                 one note; optional 4th item: wave
    ("sweep", start_hz, end_hz, seconds)  a slide up or down; optional 5th item: wave
    ("noise", seconds, "low"|"mid"|"high")  a burst: low = boom, mid = crash, high = hiss
    ("notes", "C5 E5 G5 - C6", seconds_each)  a little tune; "-" is a rest; optional 4th item: wave
    ("chord", [hz, hz, ...], seconds)     notes together; optional 4th item: wave
    ("rest", seconds)                     silence
    ("volume", 0.0 to 1.0)                loudness of the parts after it (starts at 0.7)

Waves: "square" (default, classic arcade), "triangle" (soft), "sine" (pure), "saw" (buzzy).
Note names: C D E F G A B, optional # or b, then the octave: C4 is middle C, A4 is 440 Hz.

Write the look reference.

## Answer

## Style
Retro arcade with a dark cyberpunk feel — deep navy background, neon-bright piece colours, and a CRT-monitor aesthetic achieved through solid colour blocks and faint grid lines.

## Palette
- bg: #0a0a1a: window background and empty board cells
- grid: #1a1a3a: faint grid lines and cell borders
- panel: #12122a: side panel background
- border: #3a3a6a: panel and board border accents
- highlight: #e0e0ff: text labels and HUD headings
- value: #ffffff: score/level values
- ghost: #2a2a5a: ghost piece outline fill
- ghost_line: #5a5aaa: ghost piece outline stroke
- gameover: #ff2244: GAME OVER text
- paused: #ffcc00: PAUSED text
- I_cyan: #00f0f0: I-piece
- O_yellow: #f0f000: O-piece
- T_purple: #a000f0: T-piece
- S_green: #00f000: S-piece
- Z_red: #f00000: Z-piece
- J_blue: #0000f0: J-piece
- L_orange: #f0a000: L-piece
- cell_shine: #ffffff: small highlight on each cell (top-left corner)
- cell_shadow: #000000: darker edge on each cell (bottom-right)

## How each thing is drawn

**Board background:** A rectangle filled with `bg` covering the 10×20 cell area. Faint grid lines drawn as 1px lines in `grid` colour at every cell boundary.

**Board border:** A 2px rectangle outline in `border` around the entire board area.

**Filled cells (board and active piece):** Each cell is a filled rectangle in the piece's colour. A 2px lighter line along the top and left edges (`cell_shine` at reduced opacity simulated by a thin rectangle), and a 2px darker line along the bottom and right edges (`cell_shadow`). This gives a beveled 3D look. Cell size: 28×28 pixels.

**Ghost piece:** Each cell drawn as a rectangle filled with `ghost`, outlined with a 1px dashed-style line in `ghost_line` (drawn as four short lines per cell edge).

**Current falling piece:** Same beveled cell style as filled cells, drawn on top of the board.

**Next piece preview:** A small box (4×4 cells max area) in the side panel, background `panel`, bordered by `border`. The piece drawn using the same beveled cell style, centered in the box.

**Side panel:** A rectangle filled with `panel` colour. Text labels in `highlight` (font: "DejaVu Sans Mono", 14, "bold"), values in `value` (font: "DejaVu Sans Mono", 18, "bold").

**Score / Level / Cleared / High Score text:** Left-aligned text in the side panel, label above value.

**GAME OVER overlay:** Large text "GAME OVER" in `gameover` (font: "DejaVu Sans Mono", 32, "bold") centered on the board, with "Press Enter to play again" below in `highlight` (font: "DejaVu Sans Mono", 14, "bold").

**PAUSED overlay:** Text "PAUSED" in `paused` (font: "DejaVu Sans Mono", 32, "bold") centered on the board.

**Row clear flash:** When a row clears, a brief white rectangle overlay across the cleared rows (handled by game logic, not shown in static sample).

## Sounds

```python
SOUNDS = {
    "move": [
        ("tone", 220, 0.04, "square"),
        ("volume", 0.3),
    ],
    "rotate": [
        ("sweep", 300, 500, 0.06, "square"),
        ("volume", 0.3),
    ],
    "lock": [
        ("tone", 150, 0.08, "square"),
        ("noise", 0.06, "low"),
        ("volume", 0.5),
    ],
    "clear": [
        ("notes", "C5 E5 G5 C6 - C6", 0.06, "square"),
        ("volume", 0.6),
    ],
    "clear4": [
        ("notes", "C5 E5 G5 C6 E6 G6 C7 - -", 0.05, "square"),
        ("chord", [523, 659, 784, 1047], 0.3, "square"),
        ("volume", 0.8),
    ],
    "levelup": [
        ("sweep", 200, 800, 0.2, "saw"),
        ("notes", "C5 E5 G5 C6", 0.08, "square"),
        ("volume", 0.6),
    ],
    "gameover": [
        ("sweep", 440, 110, 0.5, "saw"),
        ("noise", 0.3, "low"),
        ("volume", 0.7),
    ],
    "harddrop": [
        ("noise", 0.05, "mid"),
        ("tone", 80, 0.08, "square"),
        ("volume", 0.5),
    ],
    "music": [
        ("notes", "E5 - G5 - A5 - G5 - E5 - D5 - E5 - A5 - C6 - B5 - G5 - E5 - D5 - C5 - D5 - E5 - - - - - -", 0.25, "square"),
        ("volume", 0.35),
    ],
}
```

- **move**: plays on Left/Right arrow press
- **rotate**: plays on Up arrow press
- **lock**: plays when a piece locks into place
- **clear**: plays when 1–3 rows are cleared
- **clear4**: plays when 4 rows are cleared (Tetris!)
- **levelup**: plays when the level increases
- **gameover**: plays when the game ends
- **harddrop**: plays on Space press
- **music**: loops during gameplay

Sound toggle: **M** key toggles all sound on/off.

## Look sample

```python
import tkinter as tk

CELL = 28
BOARD_W = 10
BOARD_H = 20
BOARD_PX_W = BOARD_W * CELL
BOARD_PX_H = BOARD_H * CELL
PANEL_W = 180
WIN_W = BOARD_PX_W + PANEL_W + 60
WIN_H = BOARD_PX_H + 40
BOARD_X = 20
BOARD_Y = 20
PANEL_X = BOARD_X + BOARD_PX_W + 20

# Palette
BG = "#0a0a1a"
GRID = "#1a1a3a"
PANEL_BG = "#12122a"
BORDER = "#3a3a6a"
HIGHLIGHT = "#e0e0ff"
VALUE = "#ffffff"
GHOST_FILL = "#2a2a5a"
GHOST_LINE = "#5a5aaa"
GAMEOVER_COL = "#ff2244"
PAUSED_COL = "#ffcc00"

PIECE_COLORS = {
    "I": "#00f0f0",
    "O": "#f0f000",
    "T": "#a000f0",
    "S": "#00f000",
    "Z": "#f00000",
    "J": "#0000f0",
    "L": "#f0a000",
}

PIECE_SHAPES = {
    "I": [(0,0),(0,1),(0,2),(0,3)],
    "O": [(0,0),(0,1),(1,0),(1,1)],
    "T": [(0,1),(1,0),(1,1),(1,2)],
    "S": [(0,1),(0,2),(1,0),(1,1)],
    "Z": [(0,0),(0,1),(1,1),(1,2)],
    "J": [(0,0),(0,1),(0,2),(1,2)],
    "L": [(0,2),(1,0),(1,1),(1,2)],
}


def draw_background(canvas):
    canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill=BG, outline="")


def draw_board_border(canvas):
    canvas.create_rectangle(
        BOARD_X - 2, BOARD_Y - 2,
        BOARD_X + BOARD_PX_W + 2, BOARD_Y + BOARD_PX_H + 2,
        outline=BORDER, width=2
    )


def draw_grid_lines(canvas):
    for c in range(BOARD_W + 1):
        x = BOARD_X + c * CELL
        canvas.create_line(x, BOARD_Y, x, BOARD_Y + BOARD_PX_H, fill=GRID, width=1)
    for r in range(BOARD_H + 1):
        y = BOARD_Y + r * CELL
        canvas.create_line(BOARD_X, y, BOARD_X + BOARD_PX_W, y, fill=GRID, width=1)


def draw_cell(canvas, px, py, color):
    """Draw a single beveled cell at pixel position (px, py)."""
    canvas.create_rectangle(px, py, px + CELL, py + CELL, fill=color, outline="")
    # Top highlight
    canvas.create_rectangle(px + 1, py + 1, px + CELL - 1, py + 4, fill="#ffffff", outline="")
    # Left highlight
    canvas.create_rectangle(px + 1, py + 1, px + 4, py + CELL - 1, fill="#ffffff", outline="")
    # Bottom shadow
    canvas.create_rectangle(px + 1, py + CELL - 3, px + CELL - 1, py + CELL - 1, fill="#000000", outline="")
    # Right shadow
    canvas.create_rectangle(px + CELL - 3, py + 1, px + CELL - 1, py + CELL - 1, fill="#000000", outline="")


def draw_ghost_cell(canvas, px, py):
    """Draw a ghost cell outline."""
    canvas.create_rectangle(px + 1, py + 1, px + CELL - 1, py + CELL - 1,
                            fill=GHOST_FILL, outline=GHOST_LINE, width=1)


def draw_board_cells(canvas, board):
    """Draw filled cells on the board. board is a 2D list of color strings or None."""
    for r in range(BOARD_H):
        for c in range(BOARD_W):
            if board[r][c]:
                px = BOARD_X + c * CELL
                py = BOARD_Y + r * CELL
                draw_cell(canvas, px, py, board[r][c])


def draw_ghost(canvas, board, piece_cells, piece_color):
    """Draw ghost piece at landing position."""
    # Find lowest valid row
    ghost_cells = find_ghost_position(board, piece_cells)
    for (r, c) in ghost_cells:
        px = BOARD_X + c * CELL
        py = BOARD_Y + r * CELL
        draw_ghost_cell(canvas, px, py)


def find_ghost_position(board, piece_cells):
    """Return ghost cells at lowest position (simple simulation)."""
    ghost = list(piece_cells)
    # Move down as far as possible
    for _ in range(BOARD_H):
        moved = False
        new_cells = [(r + 1, c) for (r, c) in ghost]
        if all(0 <= r < BOARD_H and 0 <= c < BOARD_W and not board[r][c] for (r, c) in new_cells):
            ghost = new_cells
            moved = True
        if not moved:
            break
    return ghost


def draw_falling_piece(canvas, piece_cells, piece_color):
    """Draw the currently falling piece."""
    for (r, c) in piece_cells:
        px = BOARD_X + c * CELL
        py = BOARD_Y + r * CELL
        draw_cell(canvas, px, py, piece_color)


def draw_side_panel(canvas):
    canvas.create_rectangle(PANEL_X, BOARD_Y, PANEL_X + PANEL_W, BOARD_Y + BOARD_PX_H,
                            fill=PANEL_BG, outline=BORDER, width=2)


def draw_next_piece_preview(canvas, piece_name):
    """Draw the next piece preview in the side panel."""
    label_y = BOARD_Y + 20
    canvas.create_text(PANEL_X + PANEL_W // 2, label_y, text="NEXT",
                       fill=HIGHLIGHT, font=("DejaVu Sans Mono", 14, "bold"))
    # Draw the piece shape centered in preview area
    shape = PIECE_SHAPES[piece_name]
    color = PIECE_COLORS[piece_name]
    # Find bounds
    max_r = max(r for r, c in shape)
    max_c = max(c for r, c in shape)
    offset_x = PANEL_X + (PANEL_W - (max_c + 1) * CELL) // 2
    offset_y = label_y + 40
    for (r, c) in shape:
        px = offset_x + c * CELL
        py = offset_y + r * CELL
        draw_cell(canvas, px, py, color)


def draw_score_info(canvas, score, level, cleared, high_score):
    y = BOARD_Y + 200
    items = [("SCORE", score), ("LEVEL", level), ("CLEARED", cleared), ("HIGH SCORE", high_score)]
    for label, value in items:
        canvas.create_text(PANEL_X + 15, y, text=label, anchor="w",
                           fill=HIGHLIGHT, font=("DejaVu Sans Mono", 12, "bold"))
        y += 22
        canvas.create_text(PANEL_X + 15, y, text=str(value), anchor="w",
                           fill=VALUE, font=("DejaVu Sans Mono", 18, "bold"))
        y += 50


def draw_game_over(canvas):
    cx = BOARD_X + BOARD_PX_W // 2
    cy = BOARD_Y + BOARD_PX_H // 2
    canvas.create_text(cx, cy - 20, text="GAME OVER", fill=GAMEOVER_COL,
                       font=("DejaVu Sans Mono", 28, "bold"))
    canvas.create_text(cx, cy + 20, text="Press Enter to play again", fill=HIGHLIGHT,
                       font=("DejaVu Sans Mono", 12, "bold"))


def draw_paused(canvas):
    cx = BOARD_X + BOARD_PX_W // 2
    cy = BOARD_Y + BOARD_PX_H // 2
    canvas.create_text(cx, cy, text="PAUSED", fill=PAUSED_COL,
                       font=("DejaVu Sans Mono", 28, "bold"))


def draw_still():
    root = tk.Tk()
    root.title("Falling Blocks")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=WIN_W, height=WIN_H, bg=BG, highlightthickness=0)
    canvas.pack()

    draw_background(canvas)
    draw_board_border(canvas)
    draw_grid_lines(canvas)
    draw_side_panel(canvas)

    # Simulate a board state with some filled cells
    board = [[None] * BOARD_W for _ in range(BOARD_H)]
    # Fill some bottom rows
    for c in range(7):
        board[BOARD_H - 1][c] = PIECE_COLORS["I"]
    for c in range(3, 10):
        board[BOARD_H - 2][c] = PIECE_COLORS["Z"]
    board[BOARD_H - 3][0] = PIECE_COLORS["T"]
    board[BOARD_H - 3][1] = PIECE_COLORS["T"]
    board[BOARD_H - 3][2] = PIECE_COLORS["T"]
    board[BOARD_H - 4][5] = PIECE_COLORS["L"]
    board[BOARD_H - 4][6] = PIECE_COLORS["L"]
    board[BOARD_H - 4][7] = PIECE_COLORS["L"]
    board[BOARD_H - 3][8] = PIECE_COLORS["S"]
    board[BOARD_H - 3][9] = PIECE_COLORS["S"]
    board[BOARD_H - 2][0] = PIECE_COLORS["J"]
    board[BOARD_H - 2][1] = PIECE_COLORS["J"]
    board[BOARD_H - 1][0] = PIECE_COLORS["O"]
    board[BOARD_H - 1][1] = PIECE_COLORS["O"]

    draw_board_cells(canvas, board)

    # Draw a falling T piece
    falling_piece = [(2, 4), (3, 3), (3, 4), (3, 5)]
    draw_falling_piece(canvas, falling_piece, PIECE_COLORS["T"])

    # Draw ghost for the falling piece
    ghost_cells = find_ghost_position(board, falling_piece)
    for (r, c) in ghost_cells:
        px = BOARD_X + c * CELL
        py = BOARD_Y + r * CELL
        draw_ghost_cell(canvas, px, py)

    # Next piece preview
    draw_next_piece_preview(canvas, "L")

    # Score info
    draw_score_info(canvas, 12400, 5, 42, 34500)

    # Draw game over overlay (to show it can be drawn)
    # draw_game_over(canvas)
    # draw_paused(canvas)

    root.mainloop()


draw_still()
```
