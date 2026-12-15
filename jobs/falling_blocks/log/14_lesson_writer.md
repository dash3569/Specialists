# Step 14: Lesson writer: lessons

{"seconds": 52, "prompt_tokens": 2236, "answer_tokens": 5, "cut_off": false}

## Instructions

You write lessons for future builders. You are given a request and every problem that was found while a program was built for it (test errors and reviewer findings), with how each was fixed, plus the rules the team already has.

Write 1 to 6 short rules that would have prevented these problems in a different program of the same kind.

- Make each rule general, not about this program. Write "every countdown timer must be decreased somewhere each frame", not "decrease spawn_timer in update()".
- Skip one-off typos and anything the existing rules already cover.
- Each rule: one or two sentences, then "(from: the problem it comes from)".

Answer with a numbered list only. If nothing deserves a new rule, write "No new lessons."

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


High score: save the high score to a file so it is kept between plays, load it when the game starts, and let the player reset it: on the game over screen show "Press H to reset the high score"; pressing H there sets it to 0 and saves it. (See rule 11.)


# Problems found while building it

- Stage review, found by player: 1. The high score is lost when the game is closed. Save it to a file and load it when the game starts, following rule 11 in the rules exactly (use GAME_NAME falling_blocks). Save it when a game ends with a new high score and when the window is closed.
- Stage review, found by player: 2. Let me reset the high score: on the game over screen show "Press H to reset the high score" under "Press Enter to play again". Pressing H there sets the high score to 0, saves it, updates the HIGH SCORE display and shows "High score reset" until the next game starts. H does nothing during play.
- Stage review, found by player: 3. The window title says "Tetris". Change it to "Falling Blocks", and don't use the word Tetris anywhere the player can see it.
- Stage review, found by player: 4. In the side panel, the "NEXT" label and the next-piece preview overlap the "HIGH SCORE" label and value. Move the NEXT label and preview lower so nothing overlaps.
  Fix: Looking at the four problems: 1. **High score not persisted**: No file I/O exists for the high score. Need to add `json`/`os` imports, load/save functions, and wire them into game-over and window-close. 2. **No H-to-reset**: The game-over overlay doesn't mention H, and no `<h>` binding exists. 3. **Title says "Tetris"**: `self.root.title("Tetris")` — change to "Falling Blocks". 4. **NEXT overlaps 
- Stage review, found by player: 1. The word NEXT is still drawn on top of the HIGH SCORE label in the side panel (they overlap). The
- Stage review, found by player: side panel shows SCORE, LEVEL, ROWS and HIGH SCORE, each a label with its value under it, starting
- Stage review, found by player: near the top. Move the NEXT label and the next-piece preview further down so the NEXT label starts
- Stage review, found by player: at least 30 pixels below the HIGH SCORE value, and nothing in the panel overlaps anything else.
- Stage review, found by player: Check the y positions in the drawing code (next_label_y) against the height the four labels and
- Stage review, found by player: values use.
  Fix: The `draw_hud_text` function uses 68 pixels per label/value pair (28 + 40), so four pairs starting at `py + 20` end at `py + 292`. The NEXT label was placed at `py + 230`, overlapping the HIGH SCORE value. Moving it to `py + 322` puts it at least 30 pixels below.

# Rules we already have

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

11. High score: every game keeps a high score that is saved between plays, and can be reset. Exception: if the request says the game has no high score (for example a role-playing game that saves its characters instead), follow the request and skip this rule.
   - Save it in a small JSON file in the player's home folder, named after the game, and load it when the game starts:

     ```python
     import json, os
     SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "GAME_NAME.json")

     def load_high_score():
         try:
             with open(SAVE_FILE) as f:
                 return int(json.load(f).get("high_score", 0))
         except (OSError, ValueError, AttributeError, TypeError):
             return 0          # no file yet, or a damaged one: start from 0

     def save_high_score(value):
         try:
             os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
             with open(SAVE_FILE, "w") as f:
                 json.dump({"high_score": value}, f)
         except OSError:
             pass              # can't save: the game keeps running
     ```
     Replace GAME_NAME with the game's name in lower case with underscores (for example falling_blocks).
   - Save whenever a game ends with a new high score, and when the window is closed (root.protocol("WM_DELETE_WINDOW", ...): save, then root.destroy()).
   - Reset: on the game over screen, show "Press H to reset the high score". Pressing H there sets the high score to 0, saves it, and shows "High score reset" until the next game starts. H does nothing during play, so it can't be pressed by accident. Mouse-only games bind H on the window too.

## Answer

No new lessons.
