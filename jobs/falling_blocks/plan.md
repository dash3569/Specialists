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
