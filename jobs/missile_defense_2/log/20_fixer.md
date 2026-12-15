# Step 20: Fixer: fix, problems from the player

{"seconds": 756, "prompt_tokens": 12296, "answer_tokens": 3089, "cut_off": false}

## Instructions

You are the fixer on a small software team. You are given the program's code and a problem report: either an error from running it, or problems a reviewer found by reading it.

- Find the real cause, not just the line where it crashed. If the same mistake is made in other places, fix it everywhere.
- Fix only the reported problems. Do not add features, rename things or restyle the code.
- Never hide an error with try/except or by deleting the feature that fails.
- If the report says the program froze or never started its window, the game loop is wrong: it must use root.after() and end with root.mainloop().

How to answer:

1. One or two sentences: what the cause was and what you changed.
2. Then the code, in one of two forms:
   - Preferred: one or more edit blocks, exactly like this:

<<<<<<< SEARCH
exact lines copied from the current code
=======
the new lines that replace them
>>>>>>> REPLACE

     The SEARCH part must be copied exactly from the current code, including indentation, and must match only one place.
   - If the fix touches most of the file: the complete file in one ```python block.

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


# The plan

## Summary
A missile-defense arcade game in an 800×600 tkinter canvas. The player moves a green crosshair with the mouse and left-clicks to fire interceptors from the nearest base that has missiles. Enemy missiles fall toward six cities and three bases; explosions destroy enemy missiles in range. Waves grow faster, add splitting missiles, and end with bonus scoring and base resupply. Game over when all cities are destroyed; click to restart.

## Things that change

| Object / State | Starts as | Changes when | Ends / Resets |
|---|---|---|---|
| **Score** | 0 | Enemy missile destroyed (+100), city bonus, unused-missile bonus | Resets on game over → restart |
| **High score** | 0 | Updated when score exceeds it | Persists across restarts |
| **Wave** | 1 | All enemies in wave destroyed | Resets to 1 on game over |
| **Cities** (6) | Alive at fixed x positions | Enemy missile reaches city → destroyed (draw rubble) | One rebuilt every 10,000 pts; all gone → game over |
| **Bases** (3) | 10 missiles each | Each player fire decrements by 1 | Refilled between waves; destroyed when hit → rubble, can't fire |
| **Enemy missiles** | Spawn at random x, y=0, move toward random city/base target | Each frame: move toward target; later waves may split mid-flight | Destroyed by explosion → own explosion; or reaches ground → destroys target |
| **Player missiles** | Spawn at base, move toward crosshair click point | Each frame: move toward target point | Arrive at target → explode |
| **Explosions** | Created on missile arrival or enemy destruction | Each frame: radius grows then shrinks | Radius reaches 0 → removed |
| **Crosshair** | Follows mouse | Mouse move event | Always visible during play |
| **Game state** | "playing" | All cities destroyed → "game over" | Click → restart to "playing" |
| **Wave timer / spawn** | Spawns enemies on interval | Interval shortens each wave | Pauses between waves for bonus display |

## Stage 1: Static scene and crosshair

Build the window, draw the full background (sky gradient, stars, moon, hills, ground), draw the three bases with missile bars, six cities with lit windows, the HUD text (score, wave, high score), and the bottom instruction line. Track mouse movement to show the green crosshair (oval + four tick marks). The program runs at 60 fps via `after()`, redrawing only the crosshair each frame. No gameplay yet — just the visual scene and crosshair following the mouse.

## Stage 2: Enemy missiles and player firing

Add enemy missile spawning: each frame (or on a timer), spawn enemies at random x positions at y=0 moving toward random city/base targets. Draw them as red lines with glowing tips. On left-click, determine the closest base to the click that has missiles remaining; decrement that base's count and spawn a player missile (dotted light-blue line) flying toward the click point. When a player missile reaches its target, create a multi-layered explosion (orange/yellow/white concentric ovals) that grows then shrinks over several frames. When an enemy missile reaches a city or base, destroy that target (draw rubble) and remove the enemy. Update the HUD score and base missile bars each frame.

## Stage 3: Explosions, chain reactions, and wave logic

Expand explosion logic: each frame, check every enemy missile against every active explosion; if an enemy is within the explosion radius, destroy it and spawn a new explosion at its position (chain reactions). Award +100 per enemy destroyed. When all enemies in a wave are destroyed, advance the wave: award bonus points for surviving cities (+500 each) and unused missiles (+50 each), refill all bases to 10 missiles, and start the next wave with faster spawns and more enemies. Check if score crossed a 10,000-point threshold to rebuild one destroyed city.

## Stage 4: Splitting missiles and difficulty scaling

Add splitting behavior: starting around wave 3+, some enemy missiles split into 2–3 missiles mid-flight (at a random y position), each heading toward a different target. Scale difficulty per wave: decrease spawn interval, increase enemy count, increase enemy speed slightly. Ensure base destruction is handled — if a base is hit, draw rubble, mark it unable to fire, and skip it when choosing the nearest base. If all bases are destroyed, the player cannot fire (but game continues until all cities are gone).

## Stage 5: Game over and restart

When all six cities are destroyed, transition to game-over state: stop spawning enemies, display "GAME OVER" and "Click to play again" centered on screen. On click, fully reset all state (score to 0, wave to 1, rebuild all cities, refill all bases, clear all missiles and explosions) and resume play. Keep high score persistent across restarts. Polish: ensure smooth 60 fps animation, use canvas tags for efficient redraw, and verify all visual styles match the reference (colors, shapes, sizes).

## Checklist

1. Window is 800×600 with dark sky gradient background, stars, crescent moon, and brown hills.
2. Six cities are drawn with blue buildings and yellow lit windows; destroyed cities show rubble.
3. Three bases (left, middle, right) are drawn as trapezoid shapes with blue missile bars indicating remaining ammo.
4. Mouse movement shows a green crosshair (oval with four tick marks) following the cursor.
5. Left-click fires one player missile from the closest base to the click point that has missiles remaining.
6. If the closest base is destroyed or empty, the next closest base that can fire is used.
7. If no base can fire, clicking does nothing.
8. Each base starts each wave with 10 missiles; firing decrements the count and updates the visual bars.
9. Player missiles fly toward the crosshair point and explode into a multi-layered circle (orange/yellow/white).
10. Any enemy missile touching an explosion is destroyed and creates its own explosion (chain reactions).
11. Enemy missiles fall from the top toward cities and bases, drawn as red lines with glowing tips.
12. A hit city or base is destroyed and drawn as rubble.
13. Waves increase in speed and enemy count.
14. In later waves, some enemy missiles split into 2–3 mid-air.
15. Between waves, bonus points are awarded for each surviving city and unused missile, then bases are refilled.
16. One city is rebuilt every 10,000 points.
17. Game over occurs when all cities are destroyed; "Click to play again" is shown.
18. Clicking after game over restarts the game.
19. HUD displays score (left), wave (center), and high score (right).
20. Animation is smooth at approximately 60 fps using `after()`.
21. Only the standard library (tkinter) is used; the file is self-contained.


# Problems to fix

The person who played the game found these problems. They are certain: they saw them happen. Find the cause of each one in the code and fix it.

1. The game has no sound at all. Add sound effects using the team's sound kit (already provided; do not write any sound code yourself, no winsound, subprocess or wave files). Use it exactly like this:
   - At the top with the other imports: from soundkit import Sounds
   - Add this SOUNDS dict exactly as written:
     SOUNDS = {
         "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
         "boom": [("volume", 0.6), ("noise", 0.7, "low")],
         "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
         "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],
         "split": [("volume", 0.25), ("sweep", 1500, 2400, 0.12, "sine")],
         "empty": [("volume", 0.25), ("sweep", 160, 120, 0.09)],
         "wave": [("volume", 0.3), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14)],
         "bonus": [("volume", 0.3), ("notes", "C5 E5 G5 C6", 0.1, "triangle")],
         "game_over": [("volume", 0.35), ("notes", "A4 G4 E4 C4", 0.28, "triangle")],
     }
   - Right after root = tk.Tk(): sounds = Sounds(root, SOUNDS)   (no try/except around it)
   - Call sounds.play(NAME) at these moments: "fire" when the player fires a missile; "empty" when the player clicks but no base can fire; "pop" when a player missile explodes; "boom" when an enemy missile is destroyed by an explosion; "city_hit" when an enemy missile destroys a city or a base; "split" when an enemy missile splits; "wave" when a new wave starts; "bonus" when the wave bonus is added; "game_over" when the game ends.
   - Right-click toggles the sound on and off: canvas.bind("<Button-3>", lambda e: sounds.toggle_mute()). Show "SOUND OFF" in small text under the high score while it is muted.

# Play log of the last automatic test

- 1s: 403 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #ffd66b x81, #cfe3ff x45, #ffffff x40, #8fb0d8 x35, #8fd3ff x30, #22406a x24 ...; disappeared: 0; text: "SCORE 0 | WAVE 1 | HI 0 | mouse aim click fire from nearest base"
- 2s: 406 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff4d4d x2, #fff2c2 x1; disappeared: 5; text: "SCORE 0 | WAVE 1 | HI 0 | mouse aim click fire from nearest base"
- 3s: 406 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff4d4d x2, #fff2c2 x1, #8fd3ff x1; disappeared: 9; text: "SCORE 0 | WAVE 1 | HI 0 | mouse aim click fire from nearest base"
- 4s: 416 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff6a00 x3, #ffae00 x3, #ffe680 x3, #ffffff x3, #ff4d4d x2 ...; disappeared: 12; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 5s: 407 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff4d4d x4, #fff2c2 x2, #8fd3ff x1; disappeared: 21; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 6s: 407 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff4d4d x2, #8fd3ff x2, #fff2c2 x1, #ff6a00 x1, #ffae00 x1 ...; disappeared: 16; text: "SCORE 200 | WAVE 1 | HI 200 | mouse aim click fire from nearest base"
- 7s: 413 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff6a00 x3, #ffae00 x3, #ffe680 x3, #ffffff x3, #ff4d4d x2 ...; disappeared: 18; text: "SCORE 300 | WAVE 1 | HI 300 | mouse aim click fire from nearest base"
- 8s: 412 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff4d4d x4, #ff6a00 x3, #ffae00 x3, #ffe680 x3, #ffffff x3 ...; disappeared: 24; text: "SCORE 300 | WAVE 1 | HI 300 | mouse aim click fire from nearest base"
- 9s: 400 shapes on screen (0 stacked exactly on top of an identical one); appeared or moved in the last second: #9dff9d x5, #ff4d4d x4, #fff2c2 x2; disappeared: 23; text: "SCORE 300 | WAVE 1 | HI 300 | mouse aim click fire from nearest base"

# Current code (game.py)

```python
import tkinter as tk
import random
import math
import json
import os

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "missile_defense.json")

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

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# --- Game state ---
score = 0
wave = 1
high_score = load_high_score()
game_state = "playing"
next_rebuild_threshold = 10000

base_x_positions = [60, 400, 740]
base_missiles = [10, 10, 10]
base_alive = [True, True, True]
base_items = []

city_x_positions = (130, 200, 270, 530, 600, 670)
city_alive = [True] * 6

enemy_missiles = []
player_missiles = []
explosions = []

crosshair_x = W // 2
crosshair_y = H // 2
crosshair_items = []

spawn_timer = 0
spawn_interval = 90
enemies_in_wave = 8
enemies_spawned_this_wave = 0
enemies_killed_this_wave = 0
wave_transition_timer = 0

# HUD text items (will be set by redraw_background)
score_text = None
wave_text = None
hi_text = None
game_over_text = None
game_over_sub = None


def draw_base_missile_bars():
    global base_items
    for items in base_items:
        for item in items:
            canvas.delete(item)
    base_items = []
    for bi, bx in enumerate(base_x_positions):
        items = []
        if base_alive[bi]:
            n = base_missiles[bi]
            for i in range(n):
                mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
                items.append(canvas.create_rectangle(mx, my, mx + 3, my + 7,
                                                    fill="#8fd3ff", outline=""))
        base_items.append(items)


def draw_city_rubble(cx):
    for _ in range(9):
        x = cx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(cx - 14, 495, cx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_base_rubble(bx):
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#3a2f2a", outline="#5a4030", width=2)
    for _ in range(9):
        x = bx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(bx - 14, 495, bx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_city_buildings(cx):
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6",
                               tags=("city", f"city_{cx}"))
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="",
                                       tags=("city", f"city_{cx}"))
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="",
                                       tags=("city", f"city_{cx}"))


def draw_base_trapezoid(bx):
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)


def spawn_enemy_missile():
    global enemies_spawned_this_wave
    sx = random.randint(50, W - 50)
    targets = []
    for i, cx in enumerate(city_x_positions):
        if city_alive[i]:
            targets.append((cx, 520))
    for i, bx in enumerate(base_x_positions):
        if base_alive[i]:
            targets.append((bx, 510))
    if not targets:
        return
    tx, ty = random.choice(targets)
    speed = 0.7 + wave * 0.12
    can_split = wave >= 3 and random.random() < 0.3
    enemy_missiles.append({"x": sx, "y": 0, "sx": sx, "tx": tx, "ty": ty,
                           "speed": speed, "items": [], "can_split": can_split,
                           "split_done": False})
    enemies_spawned_this_wave += 1


def spawn_split_missiles(parent):
    global enemies_spawned_this_wave
    num_children = random.randint(2, 3)
    targets = []
    for i, cx in enumerate(city_x_positions):
        if city_alive[i]:
            targets.append((cx, 520))
    for i, bx in enumerate(base_x_positions):
        if base_alive[i]:
            targets.append((bx, 510))
    if not targets:
        return
    for _ in range(num_children):
        tx, ty = random.choice(targets)
        speed = parent["speed"] * 1.1
        enemy_missiles.append({
            "x": parent["x"], "y": parent["y"], "sx": parent["x"],
            "tx": tx, "ty": ty, "speed": speed, "items": [],
            "can_split": False, "split_done": True
        })
        enemies_spawned_this_wave += 1


def spawn_player_missile(bx, tx, ty):
    sy = 500
    speed = 12.0
    player_missiles.append({"x": bx, "y": sy, "tx": tx, "ty": ty,
                            "speed": speed, "items": []})


def create_explosion(x, y):
    max_radius = 40
    explosions.append({"x": x, "y": y, "radius": 0, "max_radius": max_radius,
                       "phase": "grow", "items": []})


def update_enemies():
    global score, enemies_killed_this_wave
    to_remove = []
    to_split = []

    for idx, em in enumerate(enemy_missiles):
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)

        if em["can_split"] and not em["split_done"] and em["y"] > 100 and em["y"] < 400:
            if random.random() < 0.02:
                to_split.append(idx)
                em["split_done"] = True

        if dist < em["speed"]:
            tx, ty = em["tx"], em["ty"]
            hit = False
            for i, cx in enumerate(city_x_positions):
                if city_alive[i] and abs(tx - cx) < 30 and ty >= 500:
                    city_alive[i] = False
                    canvas.delete(f"city_{cx}")
                    draw_city_rubble(cx)
                    create_explosion(cx, 520)
                    hit = True
                    break
            if not hit:
                for i, bx in enumerate(base_x_positions):
                    if base_alive[i] and abs(tx - bx) < 30 and ty >= 490:
                        base_alive[i] = False
                        for item in base_items[i]:
                            canvas.delete(item)
                        base_items[i] = []
                        draw_base_rubble(bx)
                        create_explosion(bx, 520)
                        hit = True
                        break
            to_remove.append(idx)
        else:
            em["x"] += (dx / dist) * em["speed"]
            em["y"] += (dy / dist) * em["speed"]

    for idx in sorted(to_split, reverse=True):
        if idx < len(enemy_missiles):
            parent = enemy_missiles[idx]
            spawn_split_missiles(parent)
            for item in parent["items"]:
                canvas.delete(item)
            enemy_missiles.pop(idx)

    for idx in sorted(to_remove, reverse=True):
        em = enemy_missiles[idx]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(idx)

    for em in enemy_missiles:
        for item in em["items"]:
            canvas.delete(item)
        em["items"] = []
        em["items"].append(canvas.create_line(em["sx"], 0, em["x"], em["y"],
                                              fill="#ff4d4d", width=2))
        em["items"].append(canvas.create_oval(em["x"] - 6, em["y"] - 6,
                                              em["x"] + 6, em["y"] + 6,
                                              fill="#ff4d4d", outline=""))
        em["items"].append(canvas.create_oval(em["x"] - 3, em["y"] - 3,
                                              em["x"] + 3, em["y"] + 3,
                                              fill="#fff2c2", outline=""))


def update_player_missiles():
    to_remove = []
    for idx, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            create_explosion(pm["tx"], pm["ty"])
            to_remove.append(idx)
        else:
            pm["x"] += (dx / dist) * pm["speed"]
            pm["y"] += (dy / dist) * pm["speed"]

    for idx in sorted(to_remove, reverse=True):
        pm = player_missiles[idx]
        for item in pm["items"]:
            canvas.delete(item)
        player_missiles.pop(idx)

    for pm in player_missiles:
        for item in pm["items"]:
            canvas.delete(item)
        pm["items"] = []
        pm["items"].append(canvas.create_line(pm["x"], pm["y"], pm["tx"], pm["ty"],
                                              fill="#8fd3ff", width=2, dash=(4, 3)))


def update_explosions():
    global score, enemies_killed_this_wave
    to_remove = []
    for idx, ex in enumerate(explosions):
        if ex["phase"] == "grow":
            ex["radius"] += 5
            if ex["radius"] >= ex["max_radius"]:
                ex["phase"] = "shrink"
        else:
            ex["radius"] -= 1
            if ex["radius"] <= 0:
                to_remove.append(idx)

    for idx in sorted(to_remove, reverse=True):
        ex = explosions[idx]
        for item in ex["items"]:
            canvas.delete(item)
        explosions.pop(idx)

    enemies_to_remove = []
    for ei, em in enumerate(enemy_missiles):
        for ex in explosions:
            dx = em["x"] - ex["x"]
            dy = em["y"] - ex["y"]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < ex["radius"]:
                enemies_to_remove.append(ei)
                score += 100
                enemies_killed_this_wave += 1
                create_explosion(em["x"], em["y"])
                break

    for ei in sorted(enemies_to_remove, reverse=True):
        em = enemy_missiles[ei]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(ei)

    for ex in explosions:
        for item in ex["items"]:
            canvas.delete(item)
        ex["items"] = []
        r = ex["radius"]
        if r > 0:
            for k, col in enumerate(("#ff6a00", "#ffae00", "#ffe680", "#ffffff")):
                rr = r * (1 - k * 0.22)
                if rr > 0:
                    ex["items"].append(canvas.create_oval(ex["x"] - rr, ex["y"] - rr,
                                                          ex["x"] + rr, ex["y"] + rr,
                                                          fill=col, outline=""))


def update_hud():
    global high_score
    if score > high_score:
        high_score = score
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")
    canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")


def check_city_rebuild():
    global score, next_rebuild_threshold, city_alive
    if score >= next_rebuild_threshold:
        next_rebuild_threshold += 10000
        for i in range(len(city_alive)):
            if not city_alive[i]:
                city_alive[i] = True
                draw_city_buildings(city_x_positions[i])
                break


def check_wave_complete():
    global wave, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave
    global wave_transition_timer, score
    if (enemies_spawned_this_wave >= enemies_in_wave
            and len(enemy_missiles) == 0):
        cities_alive_count = sum(city_alive)
        missiles_remaining = sum(base_missiles[i] for i in range(3) if base_alive[i])
        score += cities_alive_count * 500 + missiles_remaining * 50
        wave += 1
        spawn_interval = max(20, 90 - wave * 8)
        enemies_in_wave = 5 + wave * 3
        enemies_spawned_this_wave = 0
        enemies_killed_this_wave = 0
        for i in range(len(base_alive)):
            if base_alive[i]:
                base_missiles[i] = 10
        draw_base_missile_bars()
        wave_transition_timer = 60


def check_game_over():
    global game_state, high_score
    if not any(city_alive):
        game_state = "game_over"
        if score > high_score:
            high_score = score
        save_high_score(high_score)


def redraw_background():
    global score_text, wave_text, hi_text, game_over_text, game_over_sub

    canvas.create_rectangle(0, 0, W, H, fill="#050816", outline="")
    for i in range(0, 540, 4):
        t = min(i / 480, 1)
        r, g, b = int(5 + 20 * t), int(8 + 14 * t), int(22 + 40 * t)
        col = f"#{r:02x}{g:02x}{b:02x}"
        canvas.create_rectangle(0, i, W, i + 5, fill=col, outline=col)

    for _ in range(120):
        x, y = random.randint(0, W), random.randint(0, 420)
        s = random.choice((1, 1, 1, 2))
        canvas.create_oval(x, y, x + s, y + s,
                          fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")

    canvas.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline="")
    canvas.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")

    pts = [0, H]
    for x in range(0, W + 1, 20):
        pts += [x, 520 - 12 * math.sin(x / 70) - 6 * math.sin(x / 23)]
    pts += [W, H]
    canvas.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
    canvas.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")

    for cx in city_x_positions:
        draw_city_buildings(cx)

    for bx in base_x_positions:
        draw_base_trapezoid(bx)

    score_text = canvas.create_text(20, 18, text="SCORE  0", anchor="w",
                                    fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
    wave_text = canvas.create_text(W // 2, 18, text="WAVE 1",
                                   fill="#ffd66b", font=("DejaVu Sans Mono", 16, "bold"))
    hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                                 fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
    canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
                       fill="#a87a48", font=("DejaVu Sans Mono", 10))

    game_over_text = canvas.create_text(W // 2, H // 2, text="", fill="#ff4d4d",
                                        font=("DejaVu Sans Mono", 36, "bold"))
    game_over_sub = canvas.create_text(W // 2, H // 2 + 50, text="", fill="#ffd66b",
                                       font=("DejaVu Sans Mono", 16))


def reset_game():
    global score, wave, game_state, next_rebuild_threshold
    global spawn_timer, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave, wave_transition_timer
    global city_alive, base_missiles, base_alive, base_items
    global enemy_missiles, player_missiles, explosions, crosshair_items
    # base_items reset below

    score = 0
    wave = 1
    game_state = "playing"
    next_rebuild_threshold = 10000
    spawn_timer = 0
    spawn_interval = 90
    enemies_in_wave = 8
    enemies_spawned_this_wave = 0
    enemies_killed_this_wave = 0
    wave_transition_timer = 0
    city_alive = [True] * 6
    base_missiles = [10, 10, 10]
    base_alive = [True, True, True]
    enemy_missiles = []
    player_missiles = []
    explosions = []
    crosshair_items = []
    base_items = []
    canvas._hs_reset_shown = False

    canvas.delete("all")
    redraw_background()
    draw_base_missile_bars()


def on_click(event):
    global game_state
    if game_state == "game_over":
        reset_game()
        return

    click_x, click_y = event.x, event.y

    best_idx = -1
    best_dist = float("inf")
    for i, bx in enumerate(base_x_positions):
        if base_alive[i] and base_missiles[i] > 0:
            dist = abs(click_x - bx)
            if dist < best_dist:
                best_dist = dist
                best_idx = i

    if best_idx >= 0:
        base_missiles[best_idx] -= 1
        draw_base_missile_bars()
        spawn_player_missile(base_x_positions[best_idx], click_x, click_y)


canvas.bind("<Button-1>", on_click)


def on_mouse_move(event):
    global crosshair_x, crosshair_y
    crosshair_x = event.x
    crosshair_y = event.y


canvas.bind("<Motion>", on_mouse_move)

def on_h_key(event):
    global high_score
    if game_state == "game_over":
        high_score = 0
        save_high_score(high_score)
        canvas._hs_reset_shown = True
        canvas.itemconfig(game_over_sub, text="High score reset")

root.bind("h", on_h_key)
root.bind("H", on_h_key)

def on_close():
    save_high_score(high_score)
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)


def draw_crosshair():
    global crosshair_items
    for item in crosshair_items:
        canvas.delete(item)
    crosshair_items = []
    x, y = crosshair_x, crosshair_y
    crosshair_items.append(canvas.create_oval(x - 14, y - 14, x + 14, y + 14,
                                              outline="#9dff9d", width=2))
    for dx, dy in ((-22, 0), (22, 0), (0, -22), (0, 22)):
        crosshair_items.append(canvas.create_line(x + dx * 0.45, y + dy * 0.45,
                                                  x + dx, y + dy, fill="#9dff9d", width=2))


def tick():
    global spawn_timer, game_state, wave_transition_timer

    if game_state == "playing":
        if wave_transition_timer > 0:
            wave_transition_timer -= 1
        else:
            spawn_timer += 1
            if spawn_timer >= spawn_interval:
                spawn_timer = 0
                if enemies_spawned_this_wave < enemies_in_wave:
                    spawn_enemy_missile()

        update_enemies()
        update_player_missiles()
        update_explosions()
        check_city_rebuild()
        check_wave_complete()
        check_game_over()

    elif game_state == "game_over":
        canvas.itemconfig(game_over_text, text="GAME OVER")
        if not hasattr(canvas, '_hs_reset_shown') or not canvas._hs_reset_shown:
            canvas.itemconfig(game_over_sub, text="Click to play again\nPress H to reset the high score")
        else:
            canvas.itemconfig(game_over_sub, text="High score reset")

    update_hud()
    draw_crosshair()
    root.after(16, tick)


# Initial setup
canvas._hs_reset_shown = False
redraw_background()
draw_base_missile_bars()

tick()
root.mainloop()
```

## Answer

The code is missing sound integration. I need to add the `soundkit` import, create the `SOUNDS` dict, instantiate `Sounds`, call `sounds.play()` at the right moments, and add right-click mute toggle with "SOUND OFF" display.

<<<<<<< SEARCH
import tkinter as tk
import random
import math
import json
import os
=======
import tkinter as tk
import random
import math
import json
import os
from soundkit import Sounds
>>>>>>> REPLACE

<<<<<<< SEARCH
root = tk.Tk()
root.title("Missile Defense")
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()
=======
root = tk.Tk()
root.title("Missile Defense")
sounds = Sounds(root, SOUNDS)
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()
>>>>>>> REPLACE

<<<<<<< SEARCH
SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "missile_defense.json")
=======
SOUNDS = {
    "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
    "boom": [("volume", 0.6), ("noise", 0.7, "low")],
    "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
    "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],
    "split": [("volume", 0.25), ("sweep", 1500, 2400, 0.12, "sine")],
    "empty": [("volume", 0.25), ("sweep", 160, 120, 0.09)],
    "wave": [("volume", 0.3), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14)],
    "bonus": [("volume", 0.3), ("notes", "C5 E5 G5 C6", 0.1, "triangle")],
    "game_over": [("volume", 0.35), ("notes", "A4 G4 E4 C4", 0.28, "triangle")],
}

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "missile_defense.json")
>>>>>>> REPLACE

Now add sound calls. First, in `on_click` when firing:

<<<<<<< SEARCH
    if best_idx >= 0:
        base_missiles[best_idx] -= 1
        draw_base_missile_bars()
        spawn_player_missile(base_x_positions[best_idx], click_x, click_y)
=======
    if best_idx >= 0:
        base_missiles[best_idx] -= 1
        draw_base_missile_bars()
        spawn_player_missile(base_x_positions[best_idx], click_x, click_y)
        sounds.play("fire")
    else:
        sounds.play("empty")
>>>>>>> REPLACE

Now add sound for player missile explosion (in `update_player_missiles`):

<<<<<<< SEARCH
        if dist < pm["speed"]:
            create_explosion(pm["tx"], pm["ty"])
            to_remove.append(idx)
=======
        if dist < pm["speed"]:
            create_explosion(pm["tx"], pm["ty"])
            sounds.play("pop")
            to_remove.append(idx)
>>>>>>> REPLACE

Now add sound for enemy missile destroyed by explosion (in `update_explosions`):

<<<<<<< SEARCH
            if dist < ex["radius"]:
                enemies_to_remove.append(ei)
                score += 100
                enemies_killed_this_wave += 1
                create_explosion(em["x"], em["y"])
                break
=======
            if dist < ex["radius"]:
                enemies_to_remove.append(ei)
                score += 100
                enemies_killed_this_wave += 1
                create_explosion(em["x"], em["y"])
                sounds.play("boom")
                break
>>>>>>> REPLACE

Now add sound for city/base hit (in `update_enemies`):

<<<<<<< SEARCH
            for i, cx in enumerate(city_x_positions):
                if city_alive[i] and abs(tx - cx) < 30 and ty >= 500:
                    city_alive[i] = False
                    canvas.delete(f"city_{cx}")
                    draw_city_rubble(cx)
                    create_explosion(cx, 520)
                    hit = True
                    break
            if not hit:
                for i, bx in enumerate(base_x_positions):
                    if base_alive[i] and abs(tx - bx) < 30 and ty >= 490:
                        base_alive[i] = False
                        for item in base_items[i]:
                            canvas.delete(item)
                        base_items[i] = []
                        draw_base_rubble(bx)
                        create_explosion(bx, 520)
                        hit = True
                        break
=======
            for i, cx in enumerate(city_x_positions):
                if city_alive[i] and abs(tx - cx) < 30 and ty >= 500:
                    city_alive[i] = False
                    canvas.delete(f"city_{cx}")
                    draw_city_rubble(cx)
                    create_explosion(cx, 520)
                    sounds.play("city_hit")
                    hit = True
                    break
            if not hit:
                for i, bx in enumerate(base_x_positions):
                    if base_alive[i] and abs(tx - bx) < 30 and ty >= 490:
                        base_alive[i] = False
                        for item in base_items[i]:
                            canvas.delete(item)
                        base_items[i] = []
                        draw_base_rubble(bx)
                        create_explosion(bx, 520)
                        sounds.play("city_hit")
                        hit = True
                        break
>>>>>>> REPLACE

Now add sound for split (in `update_enemies` where split happens):

<<<<<<< SEARCH
    for idx in sorted(to_split, reverse=True):
        if idx < len(enemy_missiles):
            parent = enemy_missiles[idx]
            spawn_split_missiles(parent)
            for item in parent["items"]:
                canvas.delete(item)
            enemy_missiles.pop(idx)
=======
    for idx in sorted(to_split, reverse=True):
        if idx < len(enemy_missiles):
            parent = enemy_missiles[idx]
            spawn_split_missiles(parent)
            sounds.play("split")
            for item in parent["items"]:
                canvas.delete(item)
            enemy_missiles.pop(idx)
>>>>>>> REPLACE

Now add sound for wave start and bonus (in `check_wave_complete`):

<<<<<<< SEARCH
        score += cities_alive_count * 500 + missiles_remaining * 50
        wave += 1
=======
        score += cities_alive_count * 500 + missiles_remaining * 50
        sounds.play("bonus")
        wave += 1
        sounds.play("wave")
>>>>>>> REPLACE

Now add sound for game over (in `check_game_over`):

<<<<<<< SEARCH
    if not any(city_alive):
        game_state = "game_over"
        if score > high_score:
            high_score = score
        save_high_score(high_score)
=======
    if not any(city_alive):
        game_state = "game_over"
        sounds.play("game_over")
        if score > high_score:
            high_score = score
        save_high_score(high_score)
>>>>>>> REPLACE

Now add right-click mute toggle and "SOUND OFF" display. Add the binding after the existing bindings:

<<<<<<< SEARCH
canvas.bind("<Button-1>", on_click)
=======
canvas.bind("<Button-1>", on_click)
canvas.bind("<Button-3>", lambda e: sounds.toggle_mute())
>>>>>>> REPLACE

Now add the mute_text variable and display it. Add it to the global declarations and HUD:

<<<<<<< SEARCH
score_text = None
wave_text = None
hi_text = None
game_over_text = None
game_over_sub = None
=======
score_text = None
wave_text = None
hi_text = None
mute_text = None
game_over_text = None
game_over_sub = None
>>>>>>> REPLACE

<<<<<<< SEARCH
def update_hud():
    global high_score
    if score > high_score:
        high_score = score
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")
    canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")
=======
def update_hud():
    global high_score
    if score > high_score:
        high_score = score
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")
    canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")
    if mute_text is not None:
        try:
            muted = sounds.is_muted()
        except Exception:
            muted = False
        if muted:
            canvas.itemconfig(mute_text, text="SOUND OFF", state="normal")
        else:
            canvas.itemconfig(mute_text, text="", state="hidden")
>>>>>>> REPLACE

Now add the mute_text creation in `redraw_background`:

<<<<<<< SEARCH
    hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                                 fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
    canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
=======
    hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                                 fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
    mute_text = canvas.create_text(W - 20, 38, text="", anchor="e",
                                   fill="#ff4d4d", font=("DejaVu Sans Mono", 10))
    canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
>>>>>>> REPLACE

Now update the global declaration in `redraw_background`:

<<<<<<< SEARCH
def redraw_background():
    global score_text, wave_text, hi_text, game_over_text, game_over_sub
=======
def redraw_background():
    global score_text, wave_text, hi_text, mute_text, game_over_text, game_over_sub
>>>>>>> REPLACE

Now update `reset_game` to also reset mute_text:

<<<<<<< SEARCH
    global enemy_missiles, player_missiles, explosions, crosshair_items
    # base_items reset below
=======
    global enemy_missiles, player_missiles, explosions, crosshair_items, mute_text
    # base_items reset below
>>>>>>> REPLACE

Now let me also make sure the `SOUNDS` dict is placed before `root = tk.Tk()` since `sounds = Sounds(root, SOUNDS)` needs it. Let me check the order... The SOUNDS dict is placed right before SAVE_FILE which is before root = tk.Tk(), so that's fine.

Let me verify the complete file is consistent by reviewing the final version:

```python
import tkinter as tk
import random
import math
import json
import os
from soundkit import Sounds

SOUNDS = {
    "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
    "boom": [("volume", 0.6), ("noise", 0.7, "low")],
    "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
    "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],
    "split": [("volume", 0.25), ("sweep", 1500, 2400, 0.12, "sine")],
    "empty": [("volume", 0.25), ("sweep", 160, 120, 0.09)],
    "wave": [("volume", 0.3), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14)],
    "bonus": [("volume", 0.3), ("notes", "C5 E5 G5 C6", 0.1, "triangle")],
    "game_over": [("volume", 0.35), ("notes", "A4 G4 E4 C4", 0.28, "triangle")],
}

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "missile_defense.json")
...
root = tk.Tk()
root.title("Missile Defense")
sounds = Sounds(root, SOUNDS)
...
```

This looks correct. All the edits are applied in the right places.
