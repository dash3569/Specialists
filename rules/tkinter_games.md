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

<!-- lessons from job crypt_runner -->
Lessons from building 'crypt_runner':

- Level maps: every row must be exactly the same length, with walls all round. Check each map with a flood fill from the start: the exit and every key and item must be reachable, and each door's key must come before the door.
- Use every tile type the request lists (for example locked doors and spawners) in the maps, not just in the code.
- In SOUNDS, put ("volume", n) before the parts it applies to; after them it does nothing.

<!-- lessons from job missile_defense_2 -->
Lessons from building 'missile_defense_2':

1. When replacing a visual element (e.g. a destroyed city, a base that runs out of missiles), delete the old canvas items for that element before drawing the replacement, or the old drawing remains visible underneath and piles up each frame. (from: missile bars never decreased visually and destroyed cities still looked alive)

2. A wave or round must end when its spawn condition is exhausted AND all active entities are gone — not only when the player destroys them. Check both conditions every tick so that a wave where every enemy reaches the ground still advances. (from: game got stuck when all enemy missiles hit the ground without being shot down)

3. Tuning constants (speeds, growth rates, cooldowns) must be chosen so the game is playable: the player's offensive tools must be fast enough to react to threats, and threats must be slow enough to aim at. Test the ratio between enemy speed and player speed on the first wave. (from: enemy missiles fell too fast while player missiles were too slow to intercept)

<!-- lessons from job missile_defense -->
Lessons from building 'missile_defense':

1. **Declare `global` before any use.** In every function that modifies a module-level variable, place the `global` statement as the very first line of the function body, before any read or write of that name. Python raises a `SyntaxError` if the name appears in an expression earlier in the same function, even if the `global` line is syntactically present. (from: `SyntaxError: name 'high_score' is used prior to global declaration`)

<!-- lessons from job kestrel_hollow, stage 1 (written by Claude) -->
Lessons from building 'kestrel_hollow':

1. A button must be drawn as well as stored: the function that registers a clickable area also draws it, or the player sees an empty screen that still passes the crash test. (from: every button was invisible)

2. Turn data into objects before using it: a list of dicts from a data file is not a list of heroes. Build each object from its dict first. (from: the ready-made party crashed the town screen)

3. Follow the plan's formulas exactly, and work one example through by hand. A score is not its bonus, a "2d6+2" has three numbers in it, and a table indexed by level needs `table[level + 1]` for the next level. (from: bonuses of +16 instead of +3, dice that always gave 0, levels gained one too early)

4. Draw from back to front: background, picture, panels, text, and never a filled panel or background over a picture already drawn. (from: the town picture was hidden)

5. While the player types a name, letters are only letters: switch off one-key shortcuts such as M for mute. Keep the letter as typed and accept "space". (from: typing M muted the game)

6. JSON turns tuples and sets into lists. When loading, turn them back, for example `{tuple(p) for p in saved}`. (from: a saved game that could not be loaded)

7. Something that belongs to a later stage gets a button that says "not open yet". Never import a file that doesn't exist yet or open an empty screen with no way back. (from: places and shops that crashed or trapped the player)

8. Answer with finished code only: one version of each function, and no comments arguing about what the plan means. (from: a function written twice, the first one wrong)

9. No empty functions: every function you write has the code that does its job, and every one that handles a key, a click or a tick is bound or called. A function with only `pass` runs without crashing and does nothing. (from: a basket that never moved and clicks that never scored, in games that passed the crash test)

<!-- lessons from job glow_maze_qwen -->
Lessons from building 'glow_maze_qwen':

1. Grid-based movement must be synchronized with cell centers: moving objects should only change direction or check for walls when they reach or pass the center of a grid square, and they must snap exactly to the center to avoid getting stuck in walls or turning off-center. (from: Glow flying through hedges and turning mid-square)

2. Ensure all scheduled tasks are cancelled or guarded before destroying widgets: any `root.after` loop must check if the canvas or window still exists before calling methods on them, or the program will crash with a `TclError` upon closing. (from: program crashing with "invalid command name" after window closed)

3. Avoid using non-standard tkinter arguments: never use keywords like `opacity` in canvas creation methods; instead, use standard drawing options or implement transparency through alternative methods. (from: crash caused by unknown option "-opacity")

4. Validate sound engine inputs: ensure all duration or note-length parameters passed to sound functions are single numbers rather than lists, unless the specific engine documentation explicitly requires a list. (from: sound engine crash due to list passed as note length)

5. Use fixed dimensions for layout calculations: when drawing UI elements like title screens or buttons, use known constant dimensions rather than `winfo_width()` or `winfo_height()`, which often return 1 before the window is fully realized. (from: empty title screen due to zero-width/height)

6. Check for existence before accessing attributes: ensure that all objects required by a loop (like `self.creatures` or `self.maze.moonflowers`) are fully initialized and populated before the update or draw methods attempt to iterate over them. (from: creatures not spawning or crashing the update loop)
