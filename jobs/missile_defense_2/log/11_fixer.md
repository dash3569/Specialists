# Step 11: Fixer: fix, problems from the player

{"seconds": 1143, "prompt_tokens": 10872, "answer_tokens": 7750, "cut_off": false}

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

1. The missile bars under each base never go down when I fire. Every click draws all the bars again on top of the old ones without deleting the old ones, so the bars always look full and hidden shapes pile up and slow the game down.
2. When an enemy missile hits a city, rubble is drawn but the city's buildings are never erased, so a destroyed city still looks almost alive.
3. The game gets stuck: if every enemy in a wave hits the ground and I shoot none of them down, the next wave never starts and no more enemies come. A wave should end when all its enemies have been spawned and none are left flying, whether I shot any or not.
4. When an enemy missile reaches the ground it should explode there (use create_explosion), and a destroyed base should look destroyed (dark rubble colour instead of its normal colours).

# Play log of the last automatic test

- 1s: 411 shapes on screen; appeared or moved in the last second: #ffd66b x89, #cfe3ff x45, #8fb0d8 x39, #ffffff x36, #8fd3ff x30, #22406a x24 ...; disappeared: 0; text: "SCORE 0 | WAVE 1 | HI 0 | mouse aim click fire from nearest base"
- 2s: 507 shapes on screen; appeared or moved in the last second: #8fd3ff x85, #9dff9d x5, #ff4d4d x2, #ff6a00 x2, #ffae00 x2, #ffe680 x2 ...; disappeared: 5; text: "SCORE 0 | WAVE 1 | HI 0 | mouse aim click fire from nearest base"
- 3s: 529 shapes on screen; appeared or moved in the last second: #8fd3ff x26, #9dff9d x5, #ff6a00 x2, #ffae00 x2, #ffe680 x2, #ffffff x2; disappeared: 19; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 4s: 575 shapes on screen; appeared or moved in the last second: #8fd3ff x51, #9dff9d x5, #ff4d4d x2, #fff2c2 x1; disappeared: 13; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 5s: 576 shapes on screen; appeared or moved in the last second: #9dff9d x5, #ff4d4d x4, #fff2c2 x2; disappeared: 10; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 6s: 576 shapes on screen; appeared or moved in the last second: #9dff9d x5, #ff4d4d x4, #fff2c2 x2; disappeared: 11; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 7s: 629 shapes on screen; appeared or moved in the last second: #8fd3ff x46, #ff4d4d x6, #9dff9d x5, #fff2c2 x3, #ff6a00 x1, #ffae00 x1 ...; disappeared: 11; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 8s: 631 shapes on screen; appeared or moved in the last second: #ff4d4d x8, #9dff9d x5, #fff2c2 x4, #ff6a00 x1, #ffae00 x1, #ffe680 x1 ...; disappeared: 19; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"
- 9s: 627 shapes on screen; appeared or moved in the last second: #ff4d4d x8, #9dff9d x5, #fff2c2 x4; disappeared: 21; text: "SCORE 100 | WAVE 1 | HI 100 | mouse aim click fire from nearest base"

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

# --- Game state ---
score = 0
wave = 1
high_score = 0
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
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6")
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="")
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="")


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
    speed = 1.5 + wave * 0.2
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
    speed = 6.0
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
                    draw_city_rubble(cx)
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
            ex["radius"] += 3
            if ex["radius"] >= ex["max_radius"]:
                ex["phase"] = "shrink"
        else:
            ex["radius"] -= 2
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
            and len(enemy_missiles) == 0
            and enemies_killed_this_wave > 0):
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
    global game_state
    if not any(city_alive):
        game_state = "game_over"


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
        canvas.itemconfig(game_over_sub, text="Click to play again")

    update_hud()
    draw_crosshair()
    root.after(16, tick)


# Initial setup
redraw_background()
draw_base_missile_bars()

tick()
root.mainloop()
```

## Answer

Looking at the four reported problems:

1. **Missile bars never decrease visually**: `draw_base_missile_bars()` creates new rectangles each call but never deletes the old ones first.
2. **Destroyed city still looks alive**: `draw_city_rubble` adds rubble but never removes the city's building rectangles.
3. **Wave never ends if all enemies hit ground**: `check_wave_complete` requires `enemies_killed_this_wave > 0`, so a wave where every enemy lands never completes.
4. **No explosion on ground hit; destroyed base keeps normal colors**: ground hits don't call `create_explosion`, and base trapezoid isn't redrawn in rubble style.

The root causes: (a) `draw_base_missile_bars` doesn't delete old items, (b) city buildings aren't tagged so they can't be erased, (c) wave-complete check has an impossible condition, (d) ground-hit path is missing explosion and base rubble redraw.

<<<<<<< SEARCH
def draw_base_missile_bars():
    global base_items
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
=======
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
>>>>>>> REPLACE

<<<<<<< SEARCH
def draw_city_buildings(cx):
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6")
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="")
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="")
=======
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
>>>>>>> REPLACE

<<<<<<< SEARCH
            for i, cx in enumerate(city_x_positions):
                if city_alive[i] and abs(tx - cx) < 30 and ty >= 500:
                    city_alive[i] = False
                    draw_city_rubble(cx)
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
                        hit = True
                        break
            to_remove.append(idx)
=======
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
>>>>>>> REPLACE

<<<<<<< SEARCH
    if (enemies_spawned_this_wave >= enemies_in_wave
            and len(enemy_missiles) == 0
            and enemies_killed_this_wave > 0):
=======
    if (enemies_spawned_this_wave >= enemies_in_wave
            and len(enemy_missiles) == 0):
>>>>>>> REPLACE

<<<<<<< SEARCH
def draw_base_rubble(bx):
    for _ in range(9):
        x = bx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(bx - 14, 495, bx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))
=======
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
>>>>>>> REPLACE

Now let me also make sure `base_items` is properly initialized so the first call to `draw_base_missile_bars` doesn't fail (it starts as `[]` which is fine), and that `reset_game` also clears `base_items`:

The `reset_game` function already sets `base_items` via `global base_items` but doesn't reset it to `[]` — let me check... it does set it indirectly through `draw_base_missile_bars()` after `canvas.delete("all")`. But `base_items` is listed in the global declaration and not explicitly reset. Let me verify:

Looking at `reset_game`, it declares `global base_items` but never assigns it. After `canvas.delete("all")`, the old items are gone from the canvas but `base_items` still holds stale item IDs. Then `draw_base_missile_bars()` is called which (with the fix) tries to delete old items — but those IDs are now invalid after `canvas.delete("all")`. Let me fix that:

<<<<<<< SEARCH
    enemy_missiles = []
    player_missiles = []
    explosions = []
    crosshair_items = []

    canvas.delete("all")
    redraw_background()
    draw_base_missile_bars()
=======
    enemy_missiles = []
    player_missiles = []
    explosions = []
    crosshair_items = []
    base_items = []

    canvas.delete("all")
    redraw_background()
    draw_base_missile_bars()
>>>>>>> REPLACE

And I need to add `base_items` to the global declaration in `reset_game`:

<<<<<<< SEARCH
def reset_game():
    global score, wave, game_state, next_rebuild_threshold
    global spawn_timer, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave, wave_transition_timer
    global city_alive, base_missiles, base_alive, base_items
    global enemy_missiles, player_missiles, explosions, crosshair_items
=======
def reset_game():
    global score, wave, game_state, next_rebuild_threshold
    global spawn_timer, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave, wave_transition_timer
    global city_alive, base_missiles, base_alive, base_items
    global enemy_missiles, player_missiles, explosions, crosshair_items
    # base_items reset below
>>>>>>> REPLACE

Wait, `base_items` is already in the global declaration. The issue is just that it's not being reset to `[]` before `draw_base_missile_bars` is called. My fix above (adding `base_items = []` in the body) handles that. Let me remove the unnecessary comment I just added:

Actually, let me re-examine. The `global base_items` is already declared. The fix I made to `draw_base_missile_bars` deletes old items before creating new ones. In `reset_game`, after `canvas.delete("all")`, the old item IDs in `base_items` are invalid. So I need to reset `base_items = []` before calling `draw_base_missile_bars()`. My fix above does that. Good.

Let me also verify the `base_items` global is properly declared in `reset_game` — yes it is: `global city_alive, base_missiles, base_alive, base_items`.

Now let me provide the complete corrected file to be safe, since there are multiple interacting fixes:

```python
import tkinter as tk
import random
import math

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# --- Game state ---
score = 0
wave = 1
high_score = 0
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

# HUD text items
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
    speed = 1.5 + wave * 0.2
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
    speed = 6.0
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
            ex["radius"] += 3
            if ex["radius"] >= ex["max_radius"]:
                ex["phase"] = "shrink"
        else:
            ex["radius"] -= 2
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
    global game_state
    if not any(city_alive):
        game_state = "game_over"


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
        canvas.itemconfig(game_over_sub, text="Click to play again")

    update_hud()
    draw_crosshair()
    root.after(16, tick)


# Initial setup
redraw_background()
draw_base_missile_bars()

tick()
root.mainloop()
```
