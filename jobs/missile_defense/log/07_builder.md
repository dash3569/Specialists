# Step 7: Builder: stage 5

{"seconds": 765, "prompt_tokens": 10215, "answer_tokens": 5400, "cut_off": false}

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
A missile-defense arcade game in an 800×600 tkinter window. The player moves the mouse to aim a green crosshair and left-clicks to fire interceptor missiles from the nearest available base toward the crosshair. Enemy missiles rain down targeting cities and bases; explosions destroy them in chain reactions. Waves escalate in speed and size, with later waves introducing splitting missiles. Game over when all six cities are destroyed; click to restart.

## Things that change

| Object / State | Starts as | Changes by | Ends / Resets by |
|---|---|---|---|
| **Score** | 0 | +100 per enemy missile destroyed; bonus between waves | Resets on game-over restart |
| **High score** | 0 | Updated when score exceeds it | Persists across restarts (in-memory) |
| **Wave number** | 1 | Increments after all enemies in wave are cleared | Resets to 1 on restart |
| **Game state** | PLAYING | Transitions: PLAYING → WAVE_CLEAR → PLAYING → GAME_OVER → PLAYING | Click restarts from GAME_OVER |
| **Cities (6)** | Alive at fixed x positions | Destroyed when enemy missile reaches them | One rebuilt every 10,000 points; all gone → game over |
| **Bases (3)** | Alive with 10 missiles each | Lose missiles on fire; destroyed when hit | Refilled between waves; destroyed bases stop firing |
| **Enemy missiles** | Spawned at top, random x | Move toward targets each frame | Destroyed by explosion, or reach target (destroys city/base) |
| **Player missiles** | Created on click | Fly toward crosshair point | Explode on arrival, creating explosion |
| **Explosions** | Created on missile arrival | Grow then shrink over ~15 frames | Removed when fully shrunk |
| **Crosshair** | Follows mouse | Updates on mouse motion | Always visible during play |
| **Enemy speed/count** | Wave 1 baseline | Scale up each wave | Reset on restart |
| **Splitting missiles** | None | Some enemies split mid-air in later waves | Reset on restart |

## Stage 1: Window, background, static scene, crosshair

Build the 800×600 window with the sky gradient, stars, crescent moon, ground polygon with hills, and bottom dark strip. Draw the three bases (trapezoid shapes with blue missile-bar rectangles) and six cities (building rectangles with lit windows) at the reference positions. Draw the green crosshair that follows mouse motion. Draw the HUD text (score, wave, high score) and the bottom instruction line. The program opens, shows the full static scene, and the crosshair moves with the mouse. No game logic yet.

## Stage 2: Enemy missiles and player missiles

Add enemy missile spawning: missiles appear at random x positions along the top and travel toward random city/base targets at a steady speed. Each frame, move all active enemy missiles and redraw them (red trail line + glowing tip using canvas tags for efficiency). Add player missile firing on left-click: find the base closest to the click x-position that has missiles remaining; decrement that base's count; create a player missile that flies from the base toward the crosshair point. Draw player missiles as dashed light-blue lines. When a player missile reaches its target point, remove it and trigger an explosion (Stage 3 placeholder: just remove the missile for now). Run the game loop with `after(16, ...)` for ~60 fps.

## Stage 3: Explosions, collisions, scoring, city/base destruction

Implement explosions: when a player missile arrives, create a layered explosion (orange → yellow → light-yellow → white circles) that grows over ~8 frames then shrinks over ~8 frames, then disappears. Each frame, check whether any enemy missile tip overlaps any explosion radius; if so, destroy that enemy missile (score +100) and create a new explosion at its position (chain reaction). Check whether an enemy missile reaches its target city or base: if so, destroy that city (draw rubble) or base (mark destroyed, stop firing). Update score display. When all enemies in the current wave are destroyed or have landed, transition to wave-clear state.

## Stage 4: Waves, splitting, city rebuild, game over, restart

Implement wave progression: each new wave increases enemy count and speed. In later waves (wave ≥ 3), some enemy missiles split into 2–3 missiles mid-air at a random height. Between waves, award bonus points for surviving cities and unused base missiles, refill all bases to 10 missiles, and start the next wave. Rebuild one destroyed city every 10,000 points. When all six cities are destroyed, show "GAME OVER — Click to play again" centered on screen. On click, reset everything to initial state (score 0, wave 1, all cities and bases restored). Update high score display.

## Stage 5: Polish and edge cases

Ensure base missile bars update visually as missiles are fired (remove bar rectangles as count decreases). Ensure destroyed bases cannot fire and the firing logic falls through to the next closest base. Verify explosion chain reactions feel satisfying. Confirm smooth 60 fps by using canvas tag-based movement (move existing items rather than delete-and-redraw where possible). Make sure the crosshair is drawn on top of everything. Test that clicking when no base can fire does nothing. Confirm the visual style matches the reference exactly: colors, shapes, sizes, dash patterns, font choices.

## Checklist

1. Window is 800×600 with dark sky gradient background.
2. Stars, crescent moon, ground hills, and dark bottom strip are drawn as in the reference.
3. Six cities are drawn at fixed positions with building shapes and lit windows.
4. Three bases are drawn at left, middle, right with trapezoid shapes and blue missile bars.
5. Destroyed cities show rubble (small dark rectangles and dashed orange oval).
6. Green crosshair follows mouse position at all times.
7. Left-click fires a missile from the base closest to the click point.
8. If the closest base is destroyed or out of missiles, the next closest base fires instead.
9. If no base can fire, nothing happens.
10. Each base starts each wave with 10 missiles; bars decrease visually as missiles are fired.
11. Player missiles fly toward the crosshair point and explode on arrival.
12. Explosions are layered circles (orange, yellow, light-yellow, white) that grow then shrink.
13. Any enemy missile touching an explosion is destroyed and creates its own explosion (chain reaction).
14. Enemy missiles are destroyed when they hit an explosion.
15. Enemy missiles that reach a city destroy it (draw rubble).
16. Enemy missiles that reach a base destroy it (base stops firing).
17. Score increases by 100 per enemy missile destroyed.
18. High score is tracked and displayed.
19. Waves increase in enemy count and speed.
20. In later waves, some enemy missiles split into 2–3 mid-air.
21. Between waves, bonus points are awarded for surviving cities and unused missiles.
22. Between waves, bases are refilled to 10 missiles.
23. One city is rebuilt every 10,000 points.
24. Game over triggers when all six cities are destroyed.
25. Game over screen shows "Click to play again".
26. Clicking on game over restarts the game from the beginning.
27. Animation runs at approximately 60 fps using `after()`.
28. All drawing uses the colors, shapes, and sizes from the reference code.
29. The entire game is in a single Python file using only tkinter and the standard library.


# Build now: stage 5 of 5: Polish and edge cases

Ensure base missile bars update visually as missiles are fired (remove bar rectangles as count decreases). Ensure destroyed bases cannot fire and the firing logic falls through to the next closest base. Verify explosion chain reactions feel satisfying. Confirm smooth 60 fps by using canvas tag-based movement (move existing items rather than delete-and-redraw where possible). Make sure the crosshair is drawn on top of everything. Test that clicking when no base can fire does nothing. Confirm the visual style matches the reference exactly: colors, shapes, sizes, dash patterns, font choices.

# Current code (game.py)

```python
import tkinter as tk
import random
import math

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# Sky gradient
canvas.create_rectangle(0, 0, W, H, fill="#050816", outline="")
for i in range(0, 540, 4):
    t = min(i / 480, 1)
    r, g, b = int(5 + 20 * t), int(8 + 14 * t), int(22 + 40 * t)
    col = f"#{r:02x}{g:02x}{b:02x}"
    canvas.create_rectangle(0, i, W, i + 5, fill=col, outline=col)

# Stars
for _ in range(120):
    x, y = random.randint(0, W), random.randint(0, 420)
    s = random.choice((1, 1, 1, 2))
    canvas.create_oval(x, y, x + s, y + s, fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")

# Crescent moon
canvas.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline="")
canvas.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")

# Ground with hills
pts = [0, H]
for x in range(0, W + 1, 20):
    pts += [x, 520 - 12 * math.sin(x / 70) - 6 * math.sin(x / 23)]
pts += [W, H]
canvas.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
canvas.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")

# Bases (left, middle, right)
base_x_positions = [60, 400, 740]
base_ammo = [10, 10, 10]
base_destroyed = [False, False, False]
base_bar_items = [[], [], []]

def draw_base_bars(base_idx):
    for item in base_bar_items[base_idx]:
        canvas.delete(item)
    base_bar_items[base_idx].clear()
    if base_destroyed[base_idx]:
        return
    bx = base_x_positions[base_idx]
    count = base_ammo[base_idx]
    for i in range(count):
        mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
        item = canvas.create_rectangle(mx, my, mx + 3, my + 7, fill="#8fd3ff", outline="")
        base_bar_items[base_idx].append(item)

for bi in range(3):
    bx = base_x_positions[bi]
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)
    draw_base_bars(bi)

# Cities (6 alive)
city_positions = (130, 200, 270, 530, 600, 670)
city_alive = [True] * 6
city_items = [[] for _ in range(6)]

def draw_city(ci):
    for item in city_items[ci]:
        canvas.delete(item)
    city_items[ci].clear()
    if not city_alive[ci]:
        return
    cx = city_positions[ci]
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        city_items[ci].append(canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6"))
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                city_items[ci].append(canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline=""))
            if random.random() < 0.5:
                city_items[ci].append(canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline=""))

for ci in range(6):
    draw_city(ci)

def destroy_city(ci):
    city_alive[ci] = False
    for item in city_items[ci]:
        canvas.delete(item)
    city_items[ci].clear()
    cx = city_positions[ci]
    for _ in range(9):
        x, y = cx + random.randint(-20, 18), 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(cx - 14, 495, cx + 14, 515, fill="", outline="#ff8a3c", width=1, dash=(2, 3))

def destroy_base(bi):
    base_destroyed[bi] = True
    for item in base_bar_items[bi]:
        canvas.delete(item)
    base_bar_items[bi].clear()

# HUD text
score = 0
high_score = 0
wave = 1
last_rebuild_threshold = 0
game_over = False

score_text = canvas.create_text(20, 18, text="SCORE  0", anchor="w",
                                fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
wave_text = canvas.create_text(W // 2, 18, text="WAVE 1", fill="#ffd66b",
                               font=("DejaVu Sans Mono", 16, "bold"))
hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                             fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
                   fill="#a87a48", font=("DejaVu Sans Mono", 10))

# Crosshair (drawn on top)
crosshair_items = []

def update_crosshair(x, y):
    for item in crosshair_items:
        canvas.delete(item)
    crosshair_items.clear()
    crosshair_items.append(canvas.create_oval(x - 14, y - 14, x + 14, y + 14,
                                              outline="#9dff9d", width=2))
    for dx, dy in ((-22, 0), (22, 0), (0, -22), (0, 22)):
        crosshair_items.append(canvas.create_line(x + dx * 0.45, y + dy * 0.45,
                                                   x + dx, y + dy, fill="#9dff9d", width=2))

def on_mouse_move(event):
    global mouse_x, mouse_y
    mouse_x, mouse_y = event.x, event.y
    update_crosshair(event.x, event.y)

canvas.bind("<Motion>", on_mouse_move)
update_crosshair(W // 2, H // 2)

# --- Game state ---
mouse_x, mouse_y = W // 2, H // 2
enemy_missiles = []
player_missiles = []
explosions = []

spawn_timer = 0
spawn_interval = 60
wave_enemies_remaining = 0
wave_active = True
wave_clear_pending = False

all_targets = list(city_positions) + base_x_positions

def spawn_enemy_missile():
    global wave_enemies_remaining
    sx = random.randint(20, W - 20)
    tx = random.choice(all_targets)
    ty = 520
    speed = 1.5 + wave * 0.3
    line = canvas.create_line(sx, 0, sx, 0, fill="#ff4d4d", width=2)
    tip_outer = canvas.create_oval(0, 0, 0, 0, fill="#ff4d4d", outline="")
    tip_inner = canvas.create_oval(0, 0, 0, 0, fill="#fff2c2", outline="")
    enemy_missiles.append({
        "x": sx, "y": 0, "tx": tx, "ty": ty, "speed": speed,
        "line": line, "tip_outer": tip_outer, "tip_inner": tip_inner,
        "can_split": wave >= 3 and random.random() < 0.3,
        "split_y": random.randint(100, 300)
    })
    wave_enemies_remaining += 1

def fire_player_missile(click_x, click_y):
    if game_over:
        return
    best_idx = -1
    best_dist = float('inf')
    for i in range(len(base_x_positions)):
        if not base_destroyed[i] and base_ammo[i] > 0:
            dist = abs(base_x_positions[i] - click_x)
            if dist < best_dist:
                best_dist = dist
                best_idx = i
    if best_idx == -1:
        return

    base_ammo[best_idx] -= 1
    draw_base_bars(best_idx)
    bx = base_x_positions[best_idx]
    by = 500

    line = canvas.create_line(bx, by, bx, by, fill="#8fd3ff", width=2, dash=(4, 3))
    player_missiles.append({
        "x": bx, "y": by, "tx": click_x, "ty": click_y, "speed": 8,
        "line": line
    })

def on_click(event):
    global game_over
    if game_over:
        restart_game()
        return
    fire_player_missile(event.x, event.y)

canvas.bind("<Button-1>", on_click)

def create_explosion(x, y):
    max_radius = 40
    items = []
    for k in range(4):
        item = canvas.create_oval(0, 0, 0, 0, fill=("#ff6a00", "#ffae00", "#ffe680", "#ffffff")[k], outline="")
        items.append(item)
    explosions.append({"x": x, "y": y, "frame": 0, "max_radius": max_radius, "items": items})

def update_explosions():
    to_remove = []
    for ei, exp in enumerate(explosions):
        exp["frame"] += 1
        total_frames = 16
        f = exp["frame"]
        if f <= 8:
            progress = f / 8.0
            radius = exp["max_radius"] * progress
        else:
            progress = (f - 8) / 8.0
            radius = exp["max_radius"] * (1.0 - progress)

        if radius <= 0:
            to_remove.append(ei)
            continue

        for k, item in enumerate(exp["items"]):
            rr = radius * (1 - k * 0.22)
            if rr <= 0:
                canvas.itemconfig(item, state="hidden")
            else:
                canvas.itemconfig(item, state="normal")
                canvas.coords(item, exp["x"] - rr, exp["y"] - rr, exp["x"] + rr, exp["y"] + rr)

    for ei in sorted(to_remove, reverse=True):
        exp = explosions[ei]
        for item in exp["items"]:
            canvas.delete(item)
        explosions.pop(ei)

def check_explosion_enemy_collisions():
    global score
    score_changed = False
    enemies_to_remove = []

    for ei, exp in enumerate(explosions):
        f = exp["frame"]
        if f <= 8:
            progress = f / 8.0
            radius = exp["max_radius"] * progress
        else:
            progress = (f - 8) / 8.0
            radius = exp["max_radius"] * (1.0 - progress)

        if radius <= 0:
            continue

        for mi, em in enumerate(enemy_missiles):
            if mi in enemies_to_remove:
                continue
            dx = em["x"] - exp["x"]
            dy = em["y"] - exp["y"]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < radius:
                enemies_to_remove.append(mi)
                score_changed = True

    for mi in sorted(enemies_to_remove, reverse=True):
        em = enemy_missiles[mi]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
        enemy_missiles.pop(mi)
        create_explosion(em["x"], em["y"])
        score += 100

    if score_changed:
        canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
        if score > high_score:
            high_score = score
            canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")

def update_enemy_missiles():
    global wave_enemies_remaining
    to_remove = []
    to_split = []

    for i, em in enumerate(enemy_missiles):
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < em["speed"]:
            to_remove.append(i)
            continue
        em["x"] += (dx / dist) * em["speed"]
        em["y"] += (dy / dist) * em["speed"]
        canvas.coords(em["line"], em["x"], 0, em["x"], em["y"])
        canvas.coords(em["tip_outer"], em["x"] - 6, em["y"] - 6, em["x"] + 6, em["y"] + 6)
        canvas.coords(em["tip_inner"], em["x"] - 3, em["y"] - 3, em["x"] + 3, em["y"] + 3)

        if em.get("can_split") and em["y"] >= em["split_y"]:
            to_split.append(i)

    for i in sorted(to_split, reverse=True):
        em = enemy_missiles[i]
        if i < len(enemy_missiles):
            em["can_split"] = False
            num_splits = random.randint(2, 3)
            for _ in range(num_splits):
                new_tx = random.choice(all_targets)
                new_speed = em["speed"] * 1.2
                line = canvas.create_line(em["x"], em["y"], em["x"], em["y"], fill="#ff4d4d", width=2)
                tip_outer = canvas.create_oval(0, 0, 0, 0, fill="#ff4d4d", outline="")
                tip_inner = canvas.create_oval(0, 0, 0, 0, fill="#fff2c2", outline="")
                enemy_missiles.append({
                    "x": em["x"], "y": em["y"], "tx": new_tx, "ty": 520,
                    "speed": new_speed, "line": line,
                    "tip_outer": tip_outer, "tip_inner": tip_inner,
                    "can_split": False, "split_y": 9999
                })
                wave_enemies_remaining += 1

    for i in sorted(to_remove, reverse=True):
        em = enemy_missiles[i]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
        enemy_missiles.pop(i)

        tx = em["tx"]
        hit_city = False
        hit_base = False
        for ci in range(6):
            if abs(tx - city_positions[ci]) < 30:
                hit_city = True
                if city_alive[ci]:
                    destroy_city(ci)
                break
        if not hit_city:
            for bi in range(3):
                if abs(tx - base_x_positions[bi]) < 30:
                    hit_base = True
                    if not base_destroyed[bi]:
                        destroy_base(bi)
                    break

        create_explosion(em["x"], em["y"])

def update_player_missiles():
    to_remove = []
    for i, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            to_remove.append(i)
            continue
        pm["x"] += (dx / dist) * pm["speed"]
        pm["y"] += (dy / dist) * pm["speed"]
        canvas.coords(pm["line"], pm["x"], pm["y"], pm["tx"], pm["ty"])

    for i in sorted(to_remove, reverse=True):
        pm = player_missiles[i]
        canvas.delete(pm["line"])
        player_missiles.pop(i)
        create_explosion(pm["tx"], pm["ty"])

def check_wave_clear():
    global wave_active, wave_enemies_remaining, wave_clear_pending, game_over
    if game_over:
        return
    if wave_active and wave_enemies_remaining <= 0 and len(enemy_missiles) == 0 and not wave_clear_pending:
        wave_active = False
        wave_clear_pending = True
        root.after(2000, start_next_wave)

    if not any(city_alive):
        if not game_over:
            trigger_game_over()

def trigger_game_over():
    global game_over
    game_over = True
    canvas.create_text(W // 2, H // 2 - 20, text="GAME OVER", fill="#ff4d4d",
                       font=("DejaVu Sans Mono", 32, "bold"), tags="gameover")
    canvas.create_text(W // 2, H // 2 + 20, text="Click to play again", fill="#ffd66b",
                       font=("DejaVu Sans Mono", 16), tags="gameover")

def restart_game():
    global score, wave, game_over, wave_active, wave_enemies_remaining
    global spawn_timer, spawn_interval, wave_clear_pending
    global last_rebuild_threshold
    canvas.delete("gameover")

    score = 0
    wave = 1
    game_over = False
    wave_active = True
    wave_enemies_remaining = 0
    spawn_timer = 0
    spawn_interval = 60
    wave_clear_pending = False
    last_rebuild_threshold = 0

    canvas.itemconfig(score_text, text="SCORE  0")
    canvas.itemconfig(wave_text, text="WAVE 1")

    for i in range(len(enemy_missiles)):
        em = enemy_missiles[i]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
    enemy_missiles.clear()

    for pm in player_missiles:
        canvas.delete(pm["line"])
    player_missiles.clear()

    for exp in explosions:
        for item in exp["items"]:
            canvas.delete(item)
    explosions.clear()

    for ci in range(6):
        city_alive[ci] = True
        draw_city(ci)

    for bi in range(3):
        base_destroyed[bi] = False
        base_ammo[bi] = 10
        draw_base_bars(bi)

def check_city_rebuild():
    global last_rebuild_threshold
    new_threshold = (score // 10000) * 10000
    if new_threshold > last_rebuild_threshold:
        last_rebuild_threshold = new_threshold
        for ci in range(6):
            if not city_alive[ci]:
                city_alive[ci] = True
                draw_city(ci)
                break

def start_next_wave():
    global wave, wave_active, wave_enemies_remaining, spawn_interval, spawn_timer, wave_clear_pending, score, high_score
    wave += 1
    wave_active = True
    wave_enemies_remaining = 0
    spawn_timer = 0
    spawn_interval = max(10, 60 - wave * 5)
    wave_clear_pending = False
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")

    # Bonus points for surviving cities and unused missiles
    surviving_cities = sum(city_alive)
    unused_missiles = sum(base_ammo[i] for i in range(3) if not base_destroyed[i])
    bonus = surviving_cities * 50 + unused_missiles * 10
    score += bonus
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    if score > high_score:
        high_score = score
        canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")

    # Refill bases
    for bi in range(3):
        if not base_destroyed[bi]:
            base_ammo[bi] = 10
            draw_base_bars(bi)

def tick():
    global spawn_timer, wave_enemies_remaining

    if wave_active and not game_over:
        spawn_timer += 1
        if spawn_timer >= spawn_interval:
            spawn_timer = 0
            spawn_enemy_missile()

    if not game_over:
        update_enemy_missiles()
        update_player_missiles()
        update_explosions()
        check_explosion_enemy_collisions()
        check_wave_clear()
        check_city_rebuild()

    root.after(16, tick)

root.after(16, tick)
root.mainloop()
```

## Answer

Looking at the code, I need to fix several issues: enemy trail lines should go from origin to current position (not vertical), enemy missiles should target specific cities/bases (not just x), destroyed bases should be visually distinct, crosshair should always be on top, and the wave-clear condition needs to account for all enemies being gone.

```python
import tkinter as tk
import random
import math

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# Sky gradient
canvas.create_rectangle(0, 0, W, H, fill="#050816", outline="")
for i in range(0, 540, 4):
    t = min(i / 480, 1)
    r, g, b = int(5 + 20 * t), int(8 + 14 * t), int(22 + 40 * t)
    col = f"#{r:02x}{g:02x}{b:02x}"
    canvas.create_rectangle(0, i, W, i + 5, fill=col, outline=col)

# Stars
for _ in range(120):
    x, y = random.randint(0, W), random.randint(0, 420)
    s = random.choice((1, 1, 1, 2))
    canvas.create_oval(x, y, x + s, y + s, fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")

# Crescent moon
canvas.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline="")
canvas.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")

# Ground with hills
pts = [0, H]
for x in range(0, W + 1, 20):
    pts += [x, 520 - 12 * math.sin(x / 70) - 6 * math.sin(x / 23)]
pts += [W, H]
canvas.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
canvas.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")

# Bases (left, middle, right)
base_x_positions = [60, 400, 740]
base_ammo = [10, 10, 10]
base_destroyed = [False, False, False]
base_bar_items = [[], [], []]
base_trapezoids = [None, None, None]

def draw_base_bars(base_idx):
    for item in base_bar_items[base_idx]:
        canvas.delete(item)
    base_bar_items[base_idx].clear()
    if base_destroyed[base_idx]:
        return
    bx = base_x_positions[base_idx]
    count = base_ammo[base_idx]
    for i in range(count):
        mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
        item = canvas.create_rectangle(mx, my, mx + 3, my + 7, fill="#8fd3ff", outline="")
        base_bar_items[base_idx].append(item)

for bi in range(3):
    bx = base_x_positions[bi]
    trap = canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)
    base_trapezoids[bi] = trap
    draw_base_bars(bi)

# Cities (6 alive)
city_positions = (130, 200, 270, 530, 600, 670)
city_alive = [True] * 6
city_items = [[] for _ in range(6)]

def draw_city(ci):
    for item in city_items[ci]:
        canvas.delete(item)
    city_items[ci].clear()
    if not city_alive[ci]:
        return
    cx = city_positions[ci]
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        city_items[ci].append(canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6"))
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                city_items[ci].append(canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline=""))
            if random.random() < 0.5:
                city_items[ci].append(canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline=""))

for ci in range(6):
    draw_city(ci)

def destroy_city(ci):
    city_alive[ci] = False
    for item in city_items[ci]:
        canvas.delete(item)
    city_items[ci].clear()
    cx = city_positions[ci]
    for _ in range(9):
        x, y = cx + random.randint(-20, 18), 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(cx - 14, 495, cx + 14, 515, fill="", outline="#ff8a3c", width=1, dash=(2, 3))

def destroy_base(bi):
    base_destroyed[bi] = True
    for item in base_bar_items[bi]:
        canvas.delete(item)
    base_bar_items[bi].clear()
    canvas.itemconfig(base_trapezoids[bi], fill="#3a2f2a", outline="#5a4030")

# HUD text
score = 0
high_score = 0
wave = 1
last_rebuild_threshold = 0
game_over = False

score_text = canvas.create_text(20, 18, text="SCORE  0", anchor="w",
                                fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
wave_text = canvas.create_text(W // 2, 18, text="WAVE 1", fill="#ffd66b",
                               font=("DejaVu Sans Mono", 16, "bold"))
hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                             fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
                   fill="#a87a48", font=("DejaVu Sans Mono", 10))

# Crosshair (drawn on top)
crosshair_items = []

def update_crosshair(x, y):
    for item in crosshair_items:
        canvas.delete(item)
    crosshair_items.clear()
    crosshair_items.append(canvas.create_oval(x - 14, y - 14, x + 14, y + 14,
                                              outline="#9dff9d", width=2))
    for dx, dy in ((-22, 0), (22, 0), (0, -22), (0, 22)):
        crosshair_items.append(canvas.create_line(x + dx * 0.45, y + dy * 0.45,
                                                   x + dx, y + dy, fill="#9dff9d", width=2))

def on_mouse_move(event):
    global mouse_x, mouse_y
    mouse_x, mouse_y = event.x, event.y
    update_crosshair(event.x, event.y)

canvas.bind("<Motion>", on_mouse_move)
update_crosshair(W // 2, H // 2)

# --- Game state ---
mouse_x, mouse_y = W // 2, H // 2
enemy_missiles = []
player_missiles = []
explosions = []

spawn_timer = 0
spawn_interval = 60
wave_enemies_remaining = 0
wave_active = True
wave_clear_pending = False

all_targets = list(city_positions) + base_x_positions

def spawn_enemy_missile():
    global wave_enemies_remaining
    sx = random.randint(20, W - 20)
    tx = random.choice(all_targets)
    ty = 520
    speed = 1.5 + wave * 0.3
    line = canvas.create_line(sx, 0, sx, 0, fill="#ff4d4d", width=2)
    tip_outer = canvas.create_oval(0, 0, 0, 0, fill="#ff4d4d", outline="")
    tip_inner = canvas.create_oval(0, 0, 0, 0, fill="#fff2c2", outline="")
    enemy_missiles.append({
        "x": sx, "y": 0, "tx": tx, "ty": ty, "speed": speed,
        "line": line, "tip_outer": tip_outer, "tip_inner": tip_inner,
        "can_split": wave >= 3 and random.random() < 0.3,
        "split_y": random.randint(100, 300)
    })
    wave_enemies_remaining += 1

def fire_player_missile(click_x, click_y):
    if game_over:
        return
    best_idx = -1
    best_dist = float('inf')
    for i in range(len(base_x_positions)):
        if not base_destroyed[i] and base_ammo[i] > 0:
            dist = abs(base_x_positions[i] - click_x)
            if dist < best_dist:
                best_dist = dist
                best_idx = i
    if best_idx == -1:
        return

    base_ammo[best_idx] -= 1
    draw_base_bars(best_idx)
    bx = base_x_positions[best_idx]
    by = 500

    line = canvas.create_line(bx, by, bx, by, fill="#8fd3ff", width=2, dash=(4, 3))
    player_missiles.append({
        "x": bx, "y": by, "tx": click_x, "ty": click_y, "speed": 8,
        "line": line
    })

def on_click(event):
    global game_over
    if game_over:
        restart_game()
        return
    fire_player_missile(event.x, event.y)

canvas.bind("<Button-1>", on_click)

def create_explosion(x, y):
    max_radius = 40
    items = []
    for k in range(4):
        item = canvas.create_oval(0, 0, 0, 0, fill=("#ff6a00", "#ffae00", "#ffe680", "#ffffff")[k], outline="")
        items.append(item)
    explosions.append({"x": x, "y": y, "frame": 0, "max_radius": max_radius, "items": items})

def update_explosions():
    to_remove = []
    for ei, exp in enumerate(explosions):
        exp["frame"] += 1
        total_frames = 16
        f = exp["frame"]
        if f <= 8:
            progress = f / 8.0
            radius = exp["max_radius"] * progress
        else:
            progress = (f - 8) / 8.0
            radius = exp["max_radius"] * (1.0 - progress)

        if radius <= 0:
            to_remove.append(ei)
            continue

        for k, item in enumerate(exp["items"]):
            rr = radius * (1 - k * 0.22)
            if rr <= 0:
                canvas.itemconfig(item, state="hidden")
            else:
                canvas.itemconfig(item, state="normal")
                canvas.coords(item, exp["x"] - rr, exp["y"] - rr, exp["x"] + rr, exp["y"] + rr)

    for ei in sorted(to_remove, reverse=True):
        exp = explosions[ei]
        for item in exp["items"]:
            canvas.delete(item)
        explosions.pop(ei)

def check_explosion_enemy_collisions():
    global score
    score_changed = False
    enemies_to_remove = []

    for ei, exp in enumerate(explosions):
        f = exp["frame"]
        if f <= 8:
            progress = f / 8.0
            radius = exp["max_radius"] * progress
        else:
            progress = (f - 8) / 8.0
            radius = exp["max_radius"] * (1.0 - progress)

        if radius <= 0:
            continue

        for mi, em in enumerate(enemy_missiles):
            if mi in enemies_to_remove:
                continue
            dx = em["x"] - exp["x"]
            dy = em["y"] - exp["y"]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < radius:
                enemies_to_remove.append(mi)
                score_changed = True

    for mi in sorted(enemies_to_remove, reverse=True):
        em = enemy_missiles[mi]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
        enemy_missiles.pop(mi)
        create_explosion(em["x"], em["y"])
        score += 100

    if score_changed:
        canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
        if score > high_score:
            high_score = score
            canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")

def update_enemy_missiles():
    global wave_enemies_remaining
    to_remove = []
    to_split = []

    for i, em in enumerate(enemy_missiles):
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < em["speed"]:
            to_remove.append(i)
            continue
        em["x"] += (dx / dist) * em["speed"]
        em["y"] += (dy / dist) * em["speed"]
        canvas.coords(em["line"], em["x"], em["y"], em["tx"], em["ty"])
        canvas.coords(em["tip_outer"], em["x"] - 6, em["y"] - 6, em["x"] + 6, em["y"] + 6)
        canvas.coords(em["tip_inner"], em["x"] - 3, em["y"] - 3, em["x"] + 3, em["y"] + 3)

        if em.get("can_split") and em["y"] >= em["split_y"]:
            to_split.append(i)

    for i in sorted(to_split, reverse=True):
        em = enemy_missiles[i]
        if i < len(enemy_missiles):
            em["can_split"] = False
            num_splits = random.randint(2, 3)
            for _ in range(num_splits):
                new_tx = random.choice(all_targets)
                new_speed = em["speed"] * 1.2
                line = canvas.create_line(em["x"], em["y"], em["x"], em["y"], fill="#ff4d4d", width=2)
                tip_outer = canvas.create_oval(0, 0, 0, 0, fill="#ff4d4d", outline="")
                tip_inner = canvas.create_oval(0, 0, 0, 0, fill="#fff2c2", outline="")
                enemy_missiles.append({
                    "x": em["x"], "y": em["y"], "tx": new_tx, "ty": 520,
                    "speed": new_speed, "line": line,
                    "tip_outer": tip_outer, "tip_inner": tip_inner,
                    "can_split": False, "split_y": 9999
                })
                wave_enemies_remaining += 1

    for i in sorted(to_remove, reverse=True):
        em = enemy_missiles[i]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
        enemy_missiles.pop(i)

        tx = em["tx"]
        hit_city = False
        hit_base = False
        for ci in range(6):
            if abs(tx - city_positions[ci]) < 30:
                hit_city = True
                if city_alive[ci]:
                    destroy_city(ci)
                break
        if not hit_city:
            for bi in range(3):
                if abs(tx - base_x_positions[bi]) < 30:
                    hit_base = True
                    if not base_destroyed[bi]:
                        destroy_base(bi)
                    break

        create_explosion(em["x"], em["y"])

def update_player_missiles():
    to_remove = []
    for i, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            to_remove.append(i)
            continue
        pm["x"] += (dx / dist) * pm["speed"]
        pm["y"] += (dy / dist) * pm["speed"]
        canvas.coords(pm["line"], pm["x"], pm["y"], pm["tx"], pm["ty"])

    for i in sorted(to_remove, reverse=True):
        pm = player_missiles[i]
        canvas.delete(pm["line"])
        player_missiles.pop(i)
        create_explosion(pm["tx"], pm["ty"])

def check_wave_clear():
    global wave_active, wave_enemies_remaining, wave_clear_pending, game_over
    if game_over:
        return
    if wave_active and wave_enemies_remaining <= 0 and len(enemy_missiles) == 0 and not wave_clear_pending:
        wave_active = False
        wave_clear_pending = True
        root.after(2000, start_next_wave)

    if not any(city_alive):
        if not game_over:
            trigger_game_over()

def trigger_game_over():
    global game_over
    game_over = True
    canvas.create_text(W // 2, H // 2 - 20, text="GAME OVER", fill="#ff4d4d",
                       font=("DejaVu Sans Mono", 32, "bold"), tags="gameover")
    canvas.create_text(W // 2, H // 2 + 20, text="Click to play again", fill="#ffd66b",
                       font=("DejaVu Sans Mono", 16), tags="gameover")

def restart_game():
    global score, wave, game_over, wave_active, wave_enemies_remaining
    global spawn_timer, spawn_interval, wave_clear_pending
    global last_rebuild_threshold
    canvas.delete("gameover")

    score = 0
    wave = 1
    game_over = False
    wave_active = True
    wave_enemies_remaining = 0
    spawn_timer = 0
    spawn_interval = 60
    wave_clear_pending = False
    last_rebuild_threshold = 0

    canvas.itemconfig(score_text, text="SCORE  0")
    canvas.itemconfig(wave_text, text="WAVE 1")

    for i in range(len(enemy_missiles)):
        em = enemy_missiles[i]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
    enemy_missiles.clear()

    for pm in player_missiles:
        canvas.delete(pm["line"])
    player_missiles.clear()

    for exp in explosions:
        for item in exp["items"]:
            canvas.delete(item)
    explosions.clear()

    for ci in range(6):
        city_alive[ci] = True
        draw_city(ci)

    for bi in range(3):
        base_destroyed[bi] = False
        base_ammo[bi] = 10
        draw_base_bars(bi)
        canvas.itemconfig(base_trapezoids[bi], fill="#6b4a2b", outline="#a87a48")

def check_city_rebuild():
    global last_rebuild_threshold
    new_threshold = (score // 10000) * 10000
    if new_threshold > last_rebuild_threshold:
        last_rebuild_threshold = new_threshold
        for ci in range(6):
            if not city_alive[ci]:
                city_alive[ci] = True
                draw_city(ci)
                break

def start_next_wave():
    global wave, wave_active, wave_enemies_remaining, spawn_interval, spawn_timer, wave_clear_pending, score, high_score
    wave += 1
    wave_active = True
    wave_enemies_remaining = 0
    spawn_timer = 0
    spawn_interval = max(10, 60 - wave * 5)
    wave_clear_pending = False
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")

    # Bonus points for surviving cities and unused missiles
    surviving_cities = sum(city_alive)
    unused_missiles = sum(base_ammo[i] for i in range(3) if not base_destroyed[i])
    bonus = surviving_cities * 50 + unused_missiles * 10
    score += bonus
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    if score > high_score:
        high_score = score
        canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")

    # Refill bases
    for bi in range(3):
        if not base_destroyed[bi]:
            base_ammo[bi] = 10
            draw_base_bars(bi)

def tick():
    global spawn_timer, wave_enemies_remaining

    if wave_active and not game_over:
        spawn_timer += 1
        if spawn_timer >= spawn_interval:
            spawn_timer = 0
            spawn_enemy_missile()

    if not game_over:
        update_enemy_missiles()
        update_player_missiles()
        update_explosions()
        check_explosion_enemy_collisions()
        check_wave_clear()
        check_city_rebuild()

    # Keep crosshair on top
    for item in crosshair_items:
        canvas.tag_raise(item)

    root.after(16, tick)

root.after(16, tick)
root.mainloop()
```
