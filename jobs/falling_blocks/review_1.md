## Play log
The play log shows pieces appearing and falling (gold #ffd600 at 1–2s, orange #ff9100 at 4–9s), with score increasing from soft drops and hard drops, and sounds (move, rotate, hard_drop, lock, music) firing at appropriate moments. The game is functional in its first seconds: pieces spawn, respond to input, lock into place, and the HUD updates correctly. However, the game enters PAUSED state repeatedly (at 1s, 3s, 5s, 7s) during the test, which suggests the simulated P key presses are toggling pause on and off — this is expected from random simulated input and not a code bug.

## Checklist
1. PASS: The playing field is a grid 10 cells wide and 20 cells tall — COLS=10, ROWS=20, board is initialized as `[[None]*COLS for _ in range(ROWS)]`.
2. PASS: Pieces are made of 4 square cells and fall from the top one at a time — all PIECE_SHAPES have exactly 4 cells; spawn_piece places at row 0.
3. PASS: All 7 piece shapes exist: I, O, T, S, Z, L, J, each with its own colour — all defined in PIECE_SHAPES and PIECE_COLORS.
4. PASS: Left arrow moves the falling piece one cell left — on_left calls move_piece(0, -1).
5. PASS: Right arrow moves the falling piece one cell right — on_right calls move_piece(0, 1).
6. PASS: Up arrow rotates the piece clockwise with wall-kick — on_up tries rotation, then left shift, then right shift.
7. PASS: Down arrow performs soft drop (one cell down, 1 point per cell) — on_down moves down and adds 1 to score.
8. PASS: Space performs hard drop (piece drops to bottom, 2 points per cell dropped) — on_space loops until collision, scores 2 per row, then locks.
9. PASS: P pauses and unpauses the game — on_pause toggles self.paused; tick() skips gravity when paused.
10. PASS: Pieces fall one cell at a time on a timer; when they cannot fall further they lock and the next piece appears — tick() uses gravity_timer, calls lock_piece on collision.
11. PASS: Complete rows are cleared and everything above shifts down — clear_rows scans for full rows, deletes them, inserts empty rows at top.
12. PASS: Clearing 1/2/3/4 rows scores 100/300/500/800 points multiplied by the level — score_map in clear_rows is correct.
13. PASS: Every 10 cleared rows the level increases and pieces fall faster — new_level = (rows_cleared // 10) + 1; get_fall_interval decreases with level.
14. PASS: A preview of the next piece is shown beside the field — draw_next_piece is called in draw().
15. PASS: Score, level, cleared rows, and high score are displayed — draw_hud_text shows all four.
16. PASS: A ghost outline shows where the piece will land — get_ghost_row computes landing, draw_ghost_piece draws it.
17. PASS: Game over occurs when a new piece cannot be placed; "GAME OVER" and "Press Enter to play again" are shown — spawn_piece checks collision and sets game_over; draw_game_over_overlay shows text.
18. PASS: Enter starts a new game; high score persists — on_enter resets state and calls spawn_piece; high_score is loaded from file and persists.
19. PASS: The game loop uses root.after(), never while or time.sleep — tick() uses root.after(16, self.tick).
20. PASS: Sound effects play on key actions and background music plays during gameplay — sounds.play called for move, rotate, hard_drop, lock, clear, tetris, level_up, game_over; start_music called on init and restart.
21. PASS: Only standard library is used (plus optional platform audio fallback) — imports are tkinter, random, sys, json, os, and soundkit (optional).
22. PASS: Everything is in one Python file — all code is in game.py.

## Problems
None.

VERDICT: PASS
