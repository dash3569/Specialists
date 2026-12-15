# Step 22: Lesson writer: lessons

{"seconds": 147, "prompt_tokens": 4822, "answer_tokens": 211, "cut_off": false}

## Instructions

You write lessons for future builders. You are given a request and every problem that was found while a program was built for it (test errors and reviewer findings), with how each was fixed, plus the rules the team already has.

Write 1 to 6 short rules that would have prevented these problems in a different program of the same kind.

- Make each rule general, not about this program. Write "every countdown timer must be decreased somewhere each frame", not "decrease spawn_timer in update()".
- Skip one-off typos and anything the existing rules already cover.
- Each rule: one or two sentences, then "(from: the problem it comes from)".

Answer with a numbered list only. If nothing deserves a new rule, write "No new lessons."

## Sent

# The request

Write a complete, playable missile-defense arcade game in Python 3 as ONE file,
using only the standard library (tkinter for graphics — no pygame, no other installs).

IMPORTANT — THE LOOK: the code at the bottom is a still picture of exactly how the game must look.
Reuse its drawing code, colors, shapes and sizes (sky, stars, moon, hills, bases with missile bars,
city skylines with lit windows, rubble for destroyed cities, red enemy trails with glowing tips,
dotted light-blue player trails, layered orange/yellow/white explosions, green crosshair,
score/wave/high score text). Make it move; do not change the style.

The game:
- 800x600 window. 6 cities and 3 missile bases (left, middle, right) as in the picture.
- Enemy missiles fall from the top toward cities and bases.
- Mouse only, no keyboard controls. The mouse moves the crosshair. Left-click fires one missile
  toward the crosshair from the base closest to the click point. If that base is destroyed or
  out of missiles, fire from the next closest base that can fire. If none can fire, nothing happens.
  Each base has 10 missiles per wave (shown as the blue bars).
- Player missiles fly to the crosshair point and explode into a growing, then shrinking circle.
  Any enemy missile touching an explosion is destroyed (and makes its own explosion — chain reactions).
- A hit city or base is destroyed and drawn as rubble.
- Waves get faster and bigger. Later waves: some enemy missiles split into 2-3 missiles mid-air.
- Between waves: bonus points for each surviving city and unused missile, then refill the bases.
  Rebuild one city every 10,000 points.
- Game over when all cities are gone, with "Click to play again".
- Smooth animation (about 60 frames per second using after()). Redraw only what moves
  or use canvas tags so it stays fast.

Write the whole file, complete and working — no placeholders. Name it missile_defense.py.

LOOK REFERENCE CODE:
# LOOK REFERENCE for the missile-defense game: a still picture showing the exact style
# (colors, shapes, sizes). The real game should draw everything this way, but animated.
import tkinter as tk, random, math
random.seed(7)
W, H = 800, 600
root = tk.Tk(); root.title("Missile Defense — look reference")
c = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0); c.pack()
# sky gradient
c.create_rectangle(0, 0, W, H, fill="#050816", outline="")
for i in range(0, 540, 4):
    t = min(i / 480, 1); r, g, b = int(5 + 20*t), int(8 + 14*t), int(22 + 40*t)
    col = f"#{r:02x}{g:02x}{b:02x}"
    c.create_rectangle(0, i, W, i+5, fill=col, outline=col)
for _ in range(120):
    x, y, s = random.randint(0, W), random.randint(0, 420), random.choice((1, 1, 1, 2))
    c.create_oval(x, y, x+s, y+s, fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")
c.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline=""); c.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")
# ground with hills
pts = [0, H]; 
for x in range(0, W+1, 20): pts += [x, 520 - 12*math.sin(x/70) - 6*math.sin(x/23)]
pts += [W, H]; c.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
c.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")
# bases
for bx, n in ((60, 7), (400, 3), (740, 10)):
    c.create_polygon(bx-38, 530, bx-22, 500, bx+22, 500, bx+38, 530, fill="#6b4a2b", outline="#a87a48", width=2)
    for i in range(n):
        mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
        c.create_rectangle(mx, my, mx+3, my+7, fill="#8fd3ff", outline="")
# cities (one destroyed)
for i, cx in enumerate((130, 200, 270, 530, 600, 670)):
    if i == 4:
        for _ in range(9):
            x, y = cx + random.randint(-20, 18), 518 + random.randint(-6, 4)
            c.create_rectangle(x, y, x+random.randint(3, 8), y+random.randint(3, 6), fill="#3a2f2a", outline="")
        c.create_oval(cx-14, 495, cx+14, 515, fill="", outline="#ff8a3c", width=1, dash=(2, 3))
        continue
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        c.create_rectangle(x, 525-h, x+9, 525, fill="#22406a", outline="#4f86c6")
        for wy in range(525-h+4, 523, 6):
            if random.random() < .6: c.create_rectangle(x+2, wy, x+4, wy+2, fill="#ffd66b", outline="")
            if random.random() < .5: c.create_rectangle(x+5, wy, x+7, wy+2, fill="#ffd66b", outline="")
# enemy missiles with trails
for sx, ex, ey in ((120, 210, 300), (330, 280, 210), (450, 560, 380), (700, 640, 150), (560, 520, 90)):
    c.create_line(sx, 0, ex, ey, fill="#ff4d4d", width=2)
    c.create_oval(ex-6, ey-6, ex+6, ey+6, fill="#ff4d4d", outline=""); c.create_oval(ex-3, ey-3, ex+3, ey+3, fill="#fff2c2", outline="")
# split missile
c.create_line(330, 210, 250, 330, fill="#ff4d4d", width=2); c.create_oval(247, 327, 253, 333, fill="#fff2c2", outline="")
# player missiles and explosions
c.create_line(740, 500, 590, 250, fill="#8fd3ff", width=2, dash=(4, 3))
for ex, ey, r in ((590, 250, 42), (360, 300, 30)):
    for k, col in enumerate(("#ff6a00", "#ffae00", "#ffe680", "#ffffff")):
        rr = r * (1 - k*0.22); c.create_oval(ex-rr, ey-rr, ex+rr, ey+rr, fill=col, outline="")
c.create_line(60, 500, 360, 300, fill="#8fd3ff", width=2, dash=(4, 3))
# crosshair
x, y = 470, 330
c.create_oval(x-14, y-14, x+14, y+14, outline="#9dff9d", width=2)
for dx, dy in ((-22, 0), (22, 0), (0, -22), (0, 22)): c.create_line(x + dx*0.45, y + dy*0.45, x+dx, y+dy, fill="#9dff9d", width=2)
# HUD
c.create_text(20, 18, text="SCORE  12,450", anchor="w", fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
c.create_text(W//2, 18, text="WAVE 4", fill="#ffd66b", font=("DejaVu Sans Mono", 16, "bold"))
c.create_text(W-20, 18, text="HI  30,000", anchor="e", fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
c.create_text(W//2, 585, text="mouse  aim      click  fire from nearest base", fill="#a87a48", font=("DejaVu Sans Mono", 10))
root.mainloop()


# Problems found while building it

- Stage 2, found by test: Reading the code found 1 mistake(s) that will crash the program when that code runs.
  Error: Line 190: syntax error: '(' was never closed. Python can't even start the program.
  Fix: The code has a syntax error on line 190 where `ex["phase"] == "shrink"` uses `==` (comparison) instead of `=` (assignment), and there's a duplicate line right after it. I'll remove the erroneous line.
- Stage 2, found by test: Reading the code found 1 mistake(s) that will crash the program when that code runs.
  Error: Line 190: syntax error: '(' was never closed. Python can't even start the program.
  Fix: The code is missing the HUD text items (`score_text`, `wave_text`, `hi_text`) and the bottom instruction text that `update_hud()` references, which would cause a `NameError` crash. I also need to add wave-advance logic, city rebuilding, game-over state, and splitting missiles. Here is the complete fixed file:
- Stage review, found by player: 1. The missile bars under each base never go down when I fire. Every click draws all the bars again on top of the old ones without deleting the old ones, so the bars always look full and hidden shapes pile up and slow the game down.
- Stage review, found by player: 2. When an enemy missile hits a city, rubble is drawn but the city's buildings are never erased, so a destroyed city still looks almost alive.
- Stage review, found by player: 3. The game gets stuck: if every enemy in a wave hits the ground and I shoot none of them down, the next wave never starts and no more enemies come. A wave should end when all its enemies have been spawned and none are left flying, whether I shot any or not.
- Stage review, found by player: 4. When an enemy missile reaches the ground it should explode there (use create_explosion), and a destroyed base should look destroyed (dark rubble colour instead of its normal colours).
  Fix: Looking at the four reported problems: 1. **Missile bars never decrease visually**: `draw_base_missile_bars()` creates new rectangles each call but never deletes the old ones first. 2. **Destroyed city still looks alive**: `draw_city_rubble` adds rubble but never removes the city's building rectangles. 3. **Wave never ends if all enemies hit ground**: `check_wave_complete` requires `enemies_killed
- Stage review, found by player: 1. The enemy missiles fall too fast. Right now spawn_enemy_missile uses speed = 1.5 + wave * 0.2 pixels per frame, so on wave 1 a missile crosses the screen in about 5 seconds. Make them slower: speed = 0.7 + wave * 0.12, so wave 1 takes about 12 seconds to fall and the game still gets harder each wave. Split missiles should keep their 1.1 times the parent's speed.
- Stage review, found by player: 2. The player's defense is too slow. In spawn_player_missile, raise the player missile speed from 6.0 to 12.0 pixels per frame. In update_explosions, make explosions grow faster (radius += 5 instead of 3) and stay at full size a little longer before shrinking (shrink by 1 instead of 2), so they are easier to hit with. Keep max_radius at 40.
  Fix: Looking at the two reported problems: 1. Enemy missile speed is too fast (`1.5 + wave * 0.2` → `0.7 + wave * 0.12`) 2. Player missile speed too slow (`6.0` → `12.0`), explosion growth too slow (`+= 3` → `+= 5`), shrink too fast (`-= 2` → `-= 1`) The cause is simply that the tuning constants are too aggressive. Split missiles already use `parent["speed"] * 1.1`, so they'll automatically inherit the
- Stage review, found by player: 1. The high score is lost when the game is closed. Save it to a file and load it when the game starts, following rule 11 in the rules exactly (use GAME_NAME missile_defense). Save it when a game ends with a new high score and when the window is closed.
- Stage review, found by player: 2. Let me reset the high score: on the game over screen show "Press H to reset the high score" under "Click to play again". Pressing H there sets the high score to 0, saves it, updates the HI display and shows "High score reset" until the next game starts. H does nothing during play. Bind H on the window (root), since the game is otherwise mouse-only.
  Fix: The high score was never persisted to disk and there was no H-key reset on the game-over screen. I added JSON-based high score persistence (load on start, save on game over and window close) and an H-key binding that resets the high score only during game over.
- Stage review, found by player: 1. The game has no sound at all. Add sound effects using the team's sound kit (already provided; do not write any sound code yourself, no winsound, subprocess or wave files). Use it exactly like this:
- Stage review, found by player: At the top with the other imports: from soundkit import Sounds
- Stage review, found by player: Add this SOUNDS dict exactly as written:
- Stage review, found by player: SOUNDS = {
- Stage review, found by player: "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
- Stage review, found by player: "boom": [("volume", 0.6), ("noise", 0.7, "low")],
- Stage review, found by player: "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
- Stage review, found by player: "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],
  Fix: The code is missing sound integration. I need to add the `soundkit` import, create the `SOUNDS` dict, instantiate `Sounds`, call `sounds.play()` at the right moments, and add right-click mute toggle with "SOUND OFF" display.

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

11. High score: every game keeps a high score that is saved between plays, and can be reset.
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

1. When replacing a visual element (e.g. a destroyed city, a base that runs out of missiles), delete the old canvas items for that element before drawing the replacement, or the old drawing remains visible underneath and piles up each frame. (from: missile bars never decreased visually and destroyed cities still looked alive)

2. A wave or round must end when its spawn condition is exhausted AND all active entities are gone — not only when the player destroys them. Check both conditions every tick so that a wave where every enemy reaches the ground still advances. (from: game got stuck when all enemy missiles hit the ground without being shot down)

3. Tuning constants (speeds, growth rates, cooldowns) must be chosen so the game is playable: the player's offensive tools must be fast enough to react to threats, and threats must be slow enough to aim at. Test the ratio between enemy speed and player speed on the first wave. (from: enemy missiles fell too fast while player missiles were too slow to intercept)
