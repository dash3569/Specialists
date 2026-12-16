# Step 8: Lesson writer: lessons

{"seconds": 106, "prompt_tokens": 1584, "answer_tokens": 5, "cut_off": false}

## Instructions

You write lessons for future builders. You are given a request and every problem that was found while a program was built for it (test errors and reviewer findings), with how each was fixed, plus the rules the team already has.

Write 1 to 6 short rules that would have prevented these problems in a different program of the same kind.

- Make each rule general, not about this program. Write "every countdown timer must be decreased somewhere each frame", not "decrease spawn_timer in update()".
- Skip one-off typos and anything the existing rules already cover.
- Each rule: one or two sentences, then "(from: the problem it comes from)".

Answer with a numbered list only. If nothing deserves a new rule, write "No new lessons."

## Sent

# The request

Build STAR SWARM, an original retro fixed-screen space arcade shooter. Everything must be playable with the mouse alone.

Mouse controls
- Move the mouse horizontally and the ship follows its X position directly along the bottom. Clamp to the playfield, account for scaling and window offsets, and keep it responsive.
- Left click fires immediately. Hold left for continuous fire at a steady rate. Stop on release, pause, focus loss or leaving play.
- Right click toggles pause and resume. Hide the cursor only during active play. Restore it on pause, menus, and game over.
- Big clearly clickable Start, Restart, Resume, Main Menu, Sound on/off, Fullscreen and Quit buttons where appropriate. Show mouse instructions. Never require keyboard input.

Art direction from the owner's preview
- Scale a 4:3 playfield to the window. Crisp chunky pixel art, black space, sparse tiny multicoloured scrolling stars. Red SCORE and HIGH SCORE labels above six white digits at upper left and right. Gold-orange slanted STAR SWARM title centred between them. Spare ship icons bottom left and gold WAVE 01 bottom right.
- Five formation rows starting with two large gold moth commanders with ruby centres, six bright pink hornets, eight cyan dragonflies, then two rows of ten blue-violet beetles with lime eyes. Animated wings and visibly different silhouettes.
- White triangular ship with teal panels and twin orange engine flames. Yellow player shots, red enemy shots, bright orange pixel explosions and floating points. Draw original art in code.

Play
- Formation sways side to side. Enemies peel off in curving dives, shoot and rejoin their slots. Sometimes a commander dives with two escorts. Extra points for diving enemies. Three lives, bonus life every 10000 points, brief protection on respawn. Easy first wave, then endless gradually harder waves with fair limits on simultaneous attacks. Keep the high score across restarts.
- Animated title screen with enemy point values. Retro firing, diving, explosion and bonus sounds, gentle rhythmic background pulse. Avoid harsh buzzing.
- Test mouse movement and held fire, menus, pause, resizing and fullscreen, collision detection, score, lives, wave changes and restarting.


# Problems found while building it

None.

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
