# Step 6: Builder: stage 4

{"seconds": 1617, "prompt_tokens": 18269, "answer_tokens": 9780, "cut_off": false}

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


# The plan

## Summary
STAR SWARM is a retro fixed-screen space arcade shooter played entirely with the mouse. The player ship sits at the bottom of a 4:3 playfield and follows the mouse's horizontal position. Left click fires; holding fires continuously. Right click toggles pause. The player faces descending alien formations that sway, peel off in dives, and shoot back across progressively harder waves.

## Things that change

| Thing | Starts as | Changes by | Ends / resets by |
|-------|-----------|------------|-------------------|
| **Player X** | Centre of playfield | Mouse X each frame, clamped to playfield bounds | Fixed at centre on new life / new game |
| **Player alive** | True | Set false on enemy bullet or diver collision | Set true on respawn after brief delay |
| **Lives** | 3 | Decremented on player hit | Reset to 3 on new game; bonus life at every 10 000 pts |
| **Score** | 0 | Increased by killing enemies (divers worth more) | Reset to 0 on new game |
| **High score** | 0 | Updated when score exceeds it | Persists across restarts within session |
| **Wave** | 1 | Incremented when all enemies cleared | Reset to 1 on new game |
| **Player bullets** | Empty list | New bullet appended on fire | Removed on hit or off-screen |
| **Enemy bullets** | Empty list | Appended when enemy fires | Removed on hit or off-screen |
| **Enemy formation** | 5 rows (2 commanders, 6 hornets, 8 dragonflies, 2×10 beetles) | Sways horizontally; individual enemies removed on death | Rebuilt each wave with more rows / faster sway |
| **Diving enemies** | None | Enemies selected to peel off with curving path | Return to slot or die |
| **Explosions** | Empty list | Appended on any kill | Removed after animation frames expire |
| **Floating point text** | Empty list | Appended on kill | Removed after float animation |
| **Stars** | Sparse random positions | Scroll downward each frame | Recycled to top when off bottom |
| **Game state** | TITLE | Transitions: TITLE → PLAYING → PAUSED → GAME_OVER → TITLE | — |
| **Fire cooldown** | Ready | Set on each shot; counts down per frame | Ready again after interval |
| **Respawn timer** | 0 | Set on death | Expires → respawn with brief invincibility |
| **Sound on/off** | On | Toggled by button | Persists in session |
| **Fullscreen** | Off | Toggled by button | Persists in session |
| **Cursor visible** | True | Hidden during active play | Shown on pause, menus, game over |

## Stage 1: Window, scaling, stars, title screen, and mouse-driven ship

- Open a 4:3 window scaled to fit the display; handle resize.
- Draw black background with sparse multicoloured scrolling stars.
- Draw the player ship (white triangle, teal panels, twin orange flames) following mouse X along the bottom, clamped to playfield.
- Build the title screen: gold-orange slanted "STAR SWARM" title, enemy point-value display, Start button, Sound on/off button, Fullscreen button, Quit button, mouse instructions.
- Implement right-click pause toggle (placeholder state).
- Hide cursor during active play; show on menus.
- Leave a program that runs showing the title screen and a ship that tracks the mouse.

## Stage 2: Firing, enemy formation, and basic collision

- Implement left-click fire with hold-to-fire at steady rate; stop on release, pause, focus loss.
- Build the five-row enemy formation with distinct silhouettes (gold moth commanders, pink hornets, cyan dragonflies, blue-violet beetles with lime eyes) and animated wings.
- Formation sways side to side.
- Yellow player bullets move upward; red enemy bullets move downward.
- Collision detection: player bullet vs enemy (kill), enemy bullet vs player (lose life).
- Remove bullets off-screen. Draw explosions (orange pixel burst) and floating point text on kills.
- Display SCORE and HIGH SCORE labels with six white digits; ship icons for lives; WAVE 01 label.
- Leave a program that is playable: shoot enemies, lose lives, see score update.

## Stage 3: Diving enemies, scoring rules, lives, and wave progression

- Enemies peel off formation in curving dive attacks, shoot, and rejoin their slots.
- Commander dives bring two escorts.
- Extra points for diving enemies.
- Three lives with respawn delay and brief invincibility (flashing).
- Bonus life every 10 000 points.
- Wave cleared → next wave with more enemies, faster sway, more simultaneous attacks (with fair caps).
- Game over screen with Restart and Main Menu buttons; high score persists across restarts.
- Leave a fully playable game loop through multiple waves.

## Stage 4: Sound and polish

- Retro sound effects: firing, enemy dive, explosion, bonus life, game over.
- Gentle rhythmic background pulse (not harsh).
- Sound on/off toggle wired to all audio.
- Final visual polish: ensure crisp chunky pixel aesthetic, consistent colour palette, smooth animations.
- Test and tune fire rate, dive frequency, difficulty curve, and collision fairness.
- Verify fullscreen toggle, resize handling, focus-loss pause, and cursor management.

## Checklist

1. Ship follows mouse X horizontally along the bottom, clamped to playfield.
2. Left click fires immediately; holding fires continuously at steady rate.
3. Firing stops on release, pause, focus loss, or leaving play.
4. Right click toggles pause and resume.
5. Cursor hidden only during active play; restored on pause, menus, game over.
6. Start, Restart, Resume, Main Menu, Sound on/off, Fullscreen, and Quit buttons are present and clickable.
7. Mouse instructions shown on title screen.
8. No keyboard input required.
9. 4:3 playfield scales to window; resize works.
10. Black space background with sparse tiny multicoloured scrolling stars.
11. Red SCORE and HIGH SCORE labels with six white digits at upper left and right.
12. Gold-orange slanted STAR SWARM title centred between score displays.
13. Spare ship icons bottom left; gold WAVE 01 bottom right.
14. Five formation rows: two large gold moth commanders with ruby centres, six bright pink hornets, eight cyan dragonflies, two rows of ten blue-violet beetles with lime eyes.
15. Animated wings and visibly different silhouettes per enemy type.
16. White triangular player ship with teal panels and twin orange engine flames.
17. Yellow player shots, red enemy shots.
18. Bright orange pixel explosions and floating point text on kills.
19. Formation sways side to side.
20. Enemies peel off in curving dives, shoot, and rejoin slots.
21. Commander dives with two escorts.
22. Extra points for diving enemies.
23. Three lives; bonus life every 10 000 points.
24. Brief protection on respawn.
25. Easy first wave; endless gradually harder waves with fair limits on simultaneous attacks.
26. High score persists across restarts.
27. Retro firing, diving, explosion, and bonus sounds.
28. Gentle rhythmic background pulse; no harsh buzzing.
29. Sound on/off toggle controls all audio.
30. Fullscreen toggle works.


# Look reference from the artist

Draw everything exactly like this: same shapes, sizes and colours. You may copy its drawing functions into the program.

## Style
Retro arcade pixel-art space shooter with chunky geometric shapes, black void background, and a warm gold / cool teal / vivid pink palette that gives each enemy type a distinct silhouette and colour identity.

## Palette
- bg: #000000: black space background
- gold: #FFD700: title text, moth commanders, WAVE label, engine flame highlight
- gold_dark: #B8860B: moth commander wing shadow, title outline
- white: #FFFFFF: player ship body, score digits, star highlights
- teal: #00CED1: player ship panels, dragonfly enemies, invincibility glow
- teal_dark: #007777: dragonfly wing shadow
- pink: #FF69B4: hornet enemies, wing tips
- pink_dark: #CC3377: hornet body shadow
- blue_violet: #7B68EE: beetle enemies
- blue_violet_dark: #483D8B: beetle shadow
- lime: #7FFF00: beetle eyes
- ruby: #E0115F: moth commander centre gem
- orange: #FF8C00: engine flames, explosions, floating points
- orange_bright: #FFA500: explosion inner glow
- red: #FF0000: SCORE label, enemy bullets
- yellow: #FFFF00: player bullets
- green: #00FF00: Start button, bonus text

## How each thing is drawn
- **Stars**: 1–2 px tiny filled rectangles in white, yellow, cyan, pink, randomly scattered, scrolling downward.
- **Player ship**: white triangle body (~24 px wide), two teal side panels (thin rectangles), twin orange flame ovals underneath, brief teal glow ring when invincible.
- **Moth Commander**: large gold body polygon (~28 px wide), two gold-dark wing trapezoids that flap, one ruby oval centre gem.
- **Hornet**: bright pink diamond body (~16 px), two pink-dark angular wing lines, two small white eye dots.
- **Dragonfly**: cyan elongated oval body (~14 px), two teal-dark thin wing rectangles that animate, one white eye dot.
- **Beetle**: blue-violet rounded rectangle body (~12 px), two blue-violet-dark wing stubs, two lime-green eye dots.
- **Player bullet**: yellow filled rectangle 2×8 px.
- **Enemy bullet**: red filled rectangle 2×8 px.
- **Explosion**: layered circles — dark orange outer ring, orange mid circle, bright orange-white inner circle, shrinking over frames.
- **Floating points**: orange text, floats upward and fades.
- **SCORE / HIGH SCORE**: red label text above six white digit characters, upper-left and upper-right.
- **STAR SWARM title**: large gold slanted text centred on title screen.
- **WAVE 01**: gold text, bottom-right.
- **Lives icons**: small white triangles, bottom-left.
- **Buttons**: teal-filled rounded rectangles with white text, orange highlight on hover.

## Sounds
```python
SOUNDS = {
    "fire": [("sweep", 880, 440, 0.06, "square"), ("volume", 0.35)],
    "enemy_fire": [("sweep", 330, 220, 0.08, "square"), ("volume", 0.25)],
    "explosion": [("noise", 0.18, "low"), ("sweep", 200, 60, 0.22, "square"), ("volume", 0.5)],
    "explosion_big": [("noise", 0.25, "low"), ("sweep", 300, 40, 0.35, "square"), ("volume", 0.6)],
    "player_death": [("sweep", 600, 80, 0.4, "saw"), ("noise", 0.3, "mid"), ("volume", 0.5)],
    "bonus_life": [("notes", "C5 E5 G5 C6 - C6", 0.08, "square"), ("volume", 0.5)],
    "wave_clear": [("notes", "G4 B4 D5 G5 - G5", 0.1, "square"), ("volume", 0.45)],
    "game_over": [("sweep", 440, 80, 0.6, "saw"), ("rest", 0.1), ("sweep", 220, 40, 0.5, "square"), ("volume", 0.5)],
    "dive": [("sweep", 200, 800, 0.15, "square"), ("volume", 0.3)],
    "music": [("notes", "C4 - E4 - G4 - E4 C4 - E4 - G4 - A4 G4 E4 C4 D4 E4 -", 0.25, "square"), ("volume", 0.35)],
}
```

- **fire**: every time the player shoots
- **enemy_fire**: when an enemy shoots
- **explosion**: when any non-commander enemy is destroyed
- **explosion_big**: when a moth commander is destroyed
- **player_death**: when the player is hit
- **bonus_life**: when bonus life is awarded
- **wave_clear**: when all enemies are cleared
- **game_over**: when the player loses all lives
- **dive**: when an enemy begins a dive attack
- **music**: loops continuously during gameplay

Sound on/off is toggled by right-click (which also toggles pause — the sound button on screen handles it separately; right-click pauses and the pause overlay has a sound toggle).

## Look sample
```python
import tkinter as tk
import math
import random

W, H = 800, 600

# --- colours ---
BG = "#000000"
GOLD = "#FFD700"
GOLD_DARK = "#B8860B"
WHITE = "#FFFFFF"
TEAL = "#00CED1"
TEAL_DARK = "#007777"
PINK = "#FF69B4"
PINK_DARK = "#CC3377"
BLUE_VIOLET = "#7B68EE"
BLUE_VIOLET_DARK = "#483D8B"
LIME = "#7FFF00"
RUBY = "#E0115F"
ORANGE = "#FF8C00"
ORANGE_BRIGHT = "#FFA500"
RED = "#FF0000"
YELLOW = "#FFFF00"
GREEN = "#00FF00"

FONT = ("DejaVu Sans Mono", 16, "bold")
FONT_BIG = ("DejaVu Sans Mono", 36, "bold")
FONT_SMALL = ("DejaVu Sans Mono", 12, "bold")
FONT_TITLE = ("DejaVu Sans Mono", 48, "bold italic")

random.seed(42)

def draw_stars(canvas, stars):
    for s in stars:
        canvas.create_rectangle(s[0], s[1], s[0]+s[2], s[1]+s[2], fill=s[3], outline="")

def draw_player_ship(canvas, x, y):
    # Main triangle body
    canvas.create_polygon(x, y-14, x-12, y+10, x+12, y+10, fill=WHITE, outline=WHITE)
    # Teal side panels
    canvas.create_rectangle(x-10, y-2, x-6, y+8, fill=TEAL, outline="")
    canvas.create_rectangle(x+6, y-2, x+10, y+8, fill=TEAL, outline="")
    # Cockpit dot
    canvas.create_oval(x-2, y-8, x+2, y-4, fill=TEAL, outline="")
    # Twin engine flames
    canvas.create_oval(x-8, y+10, x-4, y+20, fill=ORANGE, outline="")
    canvas.create_oval(x+4, y+10, x+8, y+20, fill=ORANGE, outline="")
    # Flame inner bright
    canvas.create_oval(x-7, y+12, x-5, y+17, fill=GOLD, outline="")
    canvas.create_oval(x+5, y+12, x+7, y+17, fill=GOLD, outline="")

def draw_moth_commander(canvas, x, y, wing_offset=0):
    # Body - large gold diamond
    canvas.create_polygon(x, y-14, x-10, y, x, y+14, x+10, y, fill=GOLD, outline=GOLD_DARK)
    # Wings - trapezoids that flap
    wo = wing_offset
    canvas.create_polygon(x-10, y-6, x-28, y-12+wo, x-28, y+12-wo, x-10, y+6, fill=GOLD_DARK, outline=GOLD)
    canvas.create_polygon(x+10, y-6, x+28, y-12+wo, x+28, y+12-wo, x+10, y+6, fill=GOLD_DARK, outline=GOLD)
    # Ruby centre gem
    canvas.create_oval(x-4, y-4, x+4, y+4, fill=RUBY, outline=GOLD)
    # Eye dots
    canvas.create_oval(x-3, y-8, x-1, y-6, fill=WHITE, outline="")
    canvas.create_oval(x+1, y-8, x+3, y-6, fill=WHITE, outline="")

def draw_hornet(canvas, x, y, wing_offset=0):
    # Diamond body
    canvas.create_polygon(x, y-8, x-8, y, x, y+8, x+8, y, fill=PINK, outline=PINK_DARK)
    # Angular wings
    wo = wing_offset
    canvas.create_line(x-8, y-2, x-18, y-8+wo, x-14, y+2, fill=PINK_DARK, width=2)
    canvas.create_line(x+8, y-2, x+18, y-8+wo, x+14, y+2, fill=PINK_DARK, width=2)
    # Wing fill polygons
    canvas.create_polygon(x-8, y-2, x-18, y-8+wo, x-14, y+2, fill=PINK_DARK, outline="")
    canvas.create_polygon(x+8, y-2, x+18, y-8+wo, x+14, y+2, fill=PINK_DARK, outline="")
    # Two white eyes
    canvas.create_oval(x-3, y-4, x-1, y-2, fill=WHITE, outline="")
    canvas.create_oval(x+1, y-4, x+3, y-2, fill=WHITE, outline="")

def draw_dragonfly(canvas, x, y, wing_offset=0):
    # Elongated oval body
    canvas.create_oval(x-4, y-10, x+4, y+10, fill=TEAL, outline=TEAL_DARK)
    # Thin wing rectangles
    wo = wing_offset
    canvas.create_rectangle(x-16, y-4+wo, x-5, y+2+wo, fill=TEAL_DARK, outline=TEAL)
    canvas.create_rectangle(x+5, y-4+wo, x+16, y+2+wo, fill=TEAL_DARK, outline=TEAL)
    # Single eye
    canvas.create_oval(x-1, y-8, x+1, y-6, fill=WHITE, outline="")

def draw_beetle(canvas, x, y, wing_offset=0):
    # Rounded rectangle body (approximated with oval)
    canvas.create_oval(x-6, y-6, x+6, y+6, fill=BLUE_VIOLET, outline=BLUE_VIOLET_DARK)
    # Wing stubs
    wo = wing_offset
    canvas.create_rectangle(x-10, y-3+wo, x-6, y+3+wo, fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_rectangle(x+6, y-3+wo, x+10, y+3+wo, fill=BLUE_VIOLET_DARK, outline="")
    # Two lime eyes
    canvas.create_oval(x-4, y-4, x-2, y-2, fill=LIME, outline="")
    canvas.create_oval(x+2, y-4, x+4, y-2, fill=LIME, outline="")

def draw_player_bullet(canvas, x, y):
    canvas.create_rectangle(x-1, y-4, x+1, y+4, fill=YELLOW, outline="")

def draw_enemy_bullet(canvas, x, y):
    canvas.create_rectangle(x-1, y-4, x+1, y+4, fill=RED, outline="")

def draw_explosion(canvas, x, y, frame):
    # frame 0=small, 1=medium, 2=large, 3=fading
    radii = [6, 14, 20, 10]
    r = radii[min(frame, 3)]
    canvas.create_oval(x-r, y-r, x+r, y+r, fill=ORANGE, outline="")
    r2 = r * 0.6
    canvas.create_oval(x-r2, y-r2, x+r2, y+r2, fill=ORANGE_BRIGHT, outline="")
    r3 = r * 0.3
    canvas.create_oval(x-r3, y-r3, x+r3, y+r3, fill=WHITE, outline="")

def draw_floating_points(canvas, x, y, points):
    canvas.create_text(x, y, text=str(points), fill=ORANGE, font=FONT_SMALL)

def draw_score_display(canvas, score, high_score):
    canvas.create_text(80, 18, text="SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(80, 38, text=f"{score:06d}", fill=WHITE, font=FONT, anchor="center")
    canvas.create_text(W-80, 18, text="HIGH SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(W-80, 38, text=f"{high_score:06d}", fill=WHITE, font=FONT, anchor="center")

def draw_lives_icons(canvas, lives, y):
    for i in range(lives):
        x = 30 + i * 28
        canvas.create_polygon(x, y-6, x-6, y+6, x+6, y+6, fill=WHITE, outline="")

def draw_wave_label(canvas, wave, y):
    canvas.create_text(W-60, y, text=f"WAVE {wave:02d}", fill=GOLD, font=FONT, anchor="center")

def draw_title_text(canvas):
    canvas.create_text(W//2, H//2-120, text="STAR SWARM", fill=GOLD, font=FONT_TITLE, anchor="center")
    canvas.create_text(W//2, H//2-80, text="★ S T A R   S W A R M ★", fill=GOLD_DARK, font=FONT_SMALL, anchor="center")

def draw_button(canvas, x, y, w, h, text, fill_color=TEAL, text_color=WHITE):
    canvas.create_rectangle(x-w//2, y-h//2, x+w//2, y+h//2, fill=fill_color, outline=WHITE, width=2)
    canvas.create_text(x, y, text=text, fill=text_color, font=FONT, anchor="center")

def draw_mouse_instructions(canvas, y):
    canvas.create_text(W//2, y, text="Mouse: move ship | Left click: fire | Right click: pause",
                       fill=WHITE, font=FONT_SMALL, anchor="center")

def draw_enemy_values(canvas, y):
    labels = [
        ("MOTH  300pts", GOLD, 0),
        ("HORNET  100pts", PINK, 1),
        ("DRAGON  80pts", TEAL, 2),
        ("BEETLE  50pts", BLUE_VIOLET, 3),
    ]
    for i, (txt, col, _) in enumerate(labels):
        canvas.create_text(W//2, y + i*22, text=txt, fill=col, font=FONT_SMALL, anchor="center")

# --- Main drawing ---
def draw_scene(canvas):
    canvas.delete("all")
    canvas.configure(bg=BG)

    # Generate stars
    star_colours = [WHITE, YELLOW, TEAL, PINK, BLUE_VIOLET, LIME]
    stars = []
    for _ in range(80):
        sx = random.randint(0, W)
        sy = random.randint(0, H)
        ss = random.choice([1, 1, 1, 2])
        sc = random.choice(star_colours)
        stars.append((sx, sy, ss, sc))
    draw_stars(canvas, stars)

    # Score displays
    draw_score_display(canvas, 12400, 34500)

    # Wave label
    draw_wave_label(canvas, 1, H - 20)

    # Lives icons (show 2 remaining)
    draw_lives_icons(canvas, 2, H - 20)

    # Player ship at bottom centre
    player_x, player_y = W // 2, H - 50
    draw_player_ship(canvas, player_x, player_y)

    # Player bullet in flight
    draw_player_bullet(canvas, W//2 - 60, H - 200)
    draw_player_bullet(canvas, W//2 + 30, H - 300)

    # Enemy formation
    # Row 0: 2 Moth Commanders (top)
    row0_y = 60
    for i in range(2):
        ex = W//2 - 100 + i * 200
        draw_moth_commander(canvas, ex, row0_y, wing_offset=3)

    # Row 1: 6 Hornets
    row1_y = 120
    for i in range(6):
        ex = W//2 - 150 + i * 60
        draw_hornet(canvas, ex, row1_y, wing_offset=2)

    # Row 2: 8 Dragonflies
    row2_y = 180
    for i in range(8):
        ex = W//2 - 175 + i * 50
        draw_dragonfly(canvas, ex, row2_y, wing_offset=-2)

    # Row 3 & 4: 2 rows of 10 Beetles
    for row in range(2):
        row_y = 240 + row * 40
        for i in range(10):
            ex = W//2 - 180 + i * 40
            draw_beetle(canvas, ex, row_y, wing_offset=1)

    # An enemy bullet
    draw_enemy_bullet(canvas, W//2 + 80, 350)

    # Explosion effect
    draw_explosion(canvas, W//2 - 200, 260, 1)

    # Floating points text
    draw_floating_points(canvas, W//2 - 200, 230, 50)
    draw_floating_points(canvas, W//2 + 150, 150, 100)

    # Diving enemy example (a hornet mid-dive, offset from formation)
    draw_hornet(canvas, W//2 + 250, 320, wing_offset=-4)

root = tk.Tk()
root.title("STAR SWARM")
root.configure(bg=BG)
root.resizable(True, True)

canvas = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
canvas.pack(fill=tk.BOTH, expand=True)

draw_scene(canvas)

root.mainloop()
```

# Sound

The game uses the team's sound kit, which is already provided. Do not write any sound code yourself
(no winsound, subprocess, wave files or other audio libraries). Use it exactly like this:

```python
from soundkit import Sounds          # put this with the other imports at the top

SOUNDS = {...}                       # the SOUNDS dict from the look reference, copied exactly
sounds = Sounds(root, SOUNDS)        # once, right after root = tk.Tk()

sounds.play("jump")                  # at the moment the sound belongs to; never waits
sounds.start_music("music")          # only if the look reference has music; repeats until stop_music()
sounds.stop_music()                  # for example at game over
sounds.toggle_mute()                 # bind this to the mute control from the look reference
sounds.is_muted()                    # True while muted, for example to show "SOUND OFF"
```

Only play names that are in SOUNDS. Add sound in the same stage as the thing it belongs to
(the jump sound when you build jumping), or in the last stage if the plan has no better place.

# Build now: stage 4 of 4: Sound and polish

- Retro sound effects: firing, enemy dive, explosion, bonus life, game over.
- Gentle rhythmic background pulse (not harsh).
- Sound on/off toggle wired to all audio.
- Final visual polish: ensure crisp chunky pixel aesthetic, consistent colour palette, smooth animations.
- Test and tune fire rate, dive frequency, difficulty curve, and collision fairness.
- Verify fullscreen toggle, resize handling, focus-loss pause, and cursor management.

# Current code (game.py)

```python
import tkinter as tk
import math
import random
import json
import os

from soundkit import Sounds

W, H = 800, 600

# --- colours ---
BG = "#000000"
GOLD = "#FFD700"
GOLD_DARK = "#B8860B"
WHITE = "#FFFFFF"
TEAL = "#00CED1"
TEAL_DARK = "#007777"
PINK = "#FF69B4"
PINK_DARK = "#CC3377"
BLUE_VIOLET = "#7B68EE"
BLUE_VIOLET_DARK = "#483D8B"
LIME = "#7FFF00"
RUBY = "#E0115F"
ORANGE = "#FF8C00"
ORANGE_BRIGHT = "#FFA500"
RED = "#FF0000"
YELLOW = "#FFFF00"
GREEN = "#00FF00"

FONT = ("DejaVu Sans Mono", 16, "bold")
FONT_BIG = ("DejaVu Sans Mono", 36, "bold")
FONT_SMALL = ("DejaVu Sans Mono", 12, "bold")
FONT_TITLE = ("DejaVu Sans Mono", 48, "bold italic")

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share",
                         "specialists-games", "star_swarm.json")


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


# --- drawing helpers ---

def draw_stars(canvas, stars):
    for s in stars:
        canvas.create_rectangle(s[0], s[1], s[0] + s[2], s[1] + s[2],
                               fill=s[3], outline="")


def draw_player_ship(canvas, x, y):
    canvas.create_polygon(x, y - 14, x - 12, y + 10, x + 12, y + 10,
                          fill=WHITE, outline=WHITE)
    canvas.create_rectangle(x - 10, y - 2, x - 6, y + 8, fill=TEAL, outline="")
    canvas.create_rectangle(x + 6, y - 2, x + 10, y + 8, fill=TEAL, outline="")
    canvas.create_oval(x - 2, y - 8, x + 2, y - 4, fill=TEAL, outline="")
    canvas.create_oval(x - 8, y + 10, x - 4, y + 20, fill=ORANGE, outline="")
    canvas.create_oval(x + 4, y + 10, x + 8, y + 20, fill=ORANGE, outline="")
    canvas.create_oval(x - 7, y + 12, x - 5, y + 17, fill=GOLD, outline="")
    canvas.create_oval(x + 5, y + 12, x + 7, y + 17, fill=GOLD, outline="")


def draw_moth_commander(canvas, x, y, wing_offset=0):
    canvas.create_polygon(x, y - 14, x - 10, y, x, y + 14, x + 10, y,
                          fill=GOLD, outline=GOLD_DARK)
    wo = wing_offset
    canvas.create_polygon(x - 10, y - 6, x - 28, y - 12 + wo,
                          x - 28, y + 12 - wo, x - 10, y + 6,
                          fill=GOLD_DARK, outline=GOLD)
    canvas.create_polygon(x + 10, y - 6, x + 28, y - 12 + wo,
                          x + 28, y + 12 - wo, x + 10, y + 6,
                          fill=GOLD_DARK, outline=GOLD)
    canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=RUBY, outline=GOLD)
    canvas.create_oval(x - 3, y - 8, x - 1, y - 6, fill=WHITE, outline="")
    canvas.create_oval(x + 1, y - 8, x + 3, y - 6, fill=WHITE, outline="")


def draw_hornet(canvas, x, y, wing_offset=0):
    canvas.create_polygon(x, y - 8, x - 8, y, x, y + 8, x + 8, y,
                          fill=PINK, outline=PINK_DARK)
    wo = wing_offset
    canvas.create_line(x - 8, y - 2, x - 18, y - 8 + wo, x - 14, y + 2,
                      fill=PINK_DARK, width=2)
    canvas.create_line(x + 8, y - 2, x + 18, y - 8 + wo, x + 14, y + 2,
                      fill=PINK_DARK, width=2)
    canvas.create_polygon(x - 8, y - 2, x - 18, y - 8 + wo, x - 14, y + 2,
                          fill=PINK_DARK, outline="")
    canvas.create_polygon(x + 8, y - 2, x + 18, y - 8 + wo, x + 14, y + 2,
                          fill=PINK_DARK, outline="")
    canvas.create_oval(x - 3, y - 4, x - 1, y - 2, fill=WHITE, outline="")
    canvas.create_oval(x + 1, y - 4, x + 3, y - 2, fill=WHITE, outline="")


def draw_dragonfly(canvas, x, y, wing_offset=0):
    canvas.create_oval(x - 4, y - 10, x + 4, y + 10, fill=TEAL, outline=TEAL_DARK)
    wo = wing_offset
    canvas.create_rectangle(x - 16, y - 4 + wo, x - 5, y + 2 + wo,
                            fill=TEAL_DARK, outline=TEAL)
    canvas.create_rectangle(x + 5, y - 4 + wo, x + 16, y + 2 + wo,
                            fill=TEAL_DARK, outline=TEAL)
    canvas.create_oval(x - 1, y - 8, x + 1, y - 6, fill=WHITE, outline="")


def draw_beetle(canvas, x, y, wing_offset=0):
    canvas.create_oval(x - 6, y - 6, x + 6, y + 6,
                      fill=BLUE_VIOLET, outline=BLUE_VIOLET_DARK)
    wo = wing_offset
    canvas.create_rectangle(x - 10, y - 3 + wo, x - 6, y + 3 + wo,
                            fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_rectangle(x + 6, y - 3 + wo, x + 10, y + 3 + wo,
                            fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_oval(x - 4, y - 4, x - 2, y - 2, fill=LIME, outline="")
    canvas.create_oval(x + 2, y - 4, x + 4, y - 2, fill=LIME, outline="")


def draw_player_bullet(canvas, x, y):
    canvas.create_rectangle(x - 1, y - 4, x + 1, y + 4, fill=YELLOW, outline="")


def draw_enemy_bullet(canvas, x, y):
    canvas.create_rectangle(x - 1, y - 4, x + 1, y + 4, fill=RED, outline="")


def draw_explosion(canvas, x, y, frame):
    radii = [6, 14, 20, 10]
    r = radii[min(frame, 3)]
    canvas.create_oval(x - r, y - r, x + r, y + r, fill=ORANGE, outline="")
    r2 = r * 0.6
    canvas.create_oval(x - r2, y - r2, x + r2, y + r2, fill=ORANGE_BRIGHT, outline="")
    r3 = r * 0.3
    canvas.create_oval(x - r3, y - r3, x + r3, y + r3, fill=WHITE, outline="")


def draw_floating_points(canvas, x, y, points):
    canvas.create_text(x, y, text=str(points), fill=ORANGE, font=FONT_SMALL)


def draw_score_display(canvas, score, high_score):
    canvas.create_text(80, 18, text="SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(80, 38, text=f"{score:06d}", fill=WHITE, font=FONT, anchor="center")
    canvas.create_text(W - 80, 18, text="HIGH SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(W - 80, 38, text=f"{high_score:06d}", fill=WHITE, font=FONT, anchor="center")


def draw_lives_icons(canvas, lives, y):
    for i in range(lives):
        x = 30 + i * 28
        canvas.create_polygon(x, y - 6, x - 6, y + 6, x + 6, y + 6,
                              fill=WHITE, outline="")


def draw_wave_label(canvas, wave, y):
    canvas.create_text(W - 60, y, text=f"WAVE {wave:02d}", fill=GOLD,
                      font=FONT, anchor="center")


def draw_title_text(canvas):
    canvas.create_text(W // 2, H // 2 - 120, text="STAR SWARM", fill=GOLD,
                      font=FONT_TITLE, anchor="center")
    canvas.create_text(W // 2, H // 2 - 80, text="\u2605 S T A R   S W A R M \u2605",
                      fill=GOLD_DARK, font=FONT_SMALL, anchor="center")


def draw_button(canvas, x, y, w, h, text, fill_color=TEAL, text_color=WHITE):
    draw_opts = {"fill": fill_color, "outline": WHITE, "width": 2}
    canvas.create_rectangle(x - w // 2, y - h // 2, x + w // 2, y + h // 2, **draw_opts)
    canvas.create_text(x, y, text=text, fill=text_color, font=FONT, anchor="center")


def draw_mouse_instructions(canvas, y):
    canvas.create_text(W // 2, y,
                      text="Mouse: move ship | Left click: fire | Right click: pause",
                      fill=WHITE, font=FONT_SMALL, anchor="center")


def draw_enemy_values(canvas, y):
    labels = [
        ("MOTH COMMANDER  300 pts", GOLD, 0),
        ("HORNET  100 pts", PINK, 1),
        ("DRAGONFLY  80 pts", TEAL, 2),
        ("BEETLE  50 pts", BLUE_VIOLET, 3),
    ]
    for i, (txt, col, _) in enumerate(labels):
        canvas.create_text(W // 2, y + i * 22, text=txt, fill=col,
                          font=FONT_SMALL, anchor="center")


# --- Game class ---

class StarSwarm:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("STAR SWARM")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.geometry("800x600")

        self.sounds = Sounds(self.root, SOUNDS)

        self.canvas = tk.Canvas(self.root, width=W, height=H, bg=BG,
                                highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.state = "TITLE"
        self.score = 0
        self.high_score = load_high_score()
        self.lives = 3
        self.wave = 1
        self.player_x = W // 2
        self.player_y = H - 50
        self.mouse_x = W // 2
        self.mouse_y = H // 2
        self.fullscreen = False
        self.cursor_hidden = False
        self.tick_count = 0
        self.hs_reset_shown = False
        self.left_held = False
        self.fire_cooldown = 0
        self.fire_rate = 10
        self.next_bonus_score = 10000

        # Respawn
        self.respawn_timer = 0
        self.invincible_timer = 0

        # Stars
        star_colours = [WHITE, YELLOW, TEAL, PINK, BLUE_VIOLET, LIME]
        self.stars = []
        for _ in range(80):
            sx = random.randint(0, W)
            sy = random.randint(0, H)
            ss = random.choice([1, 1, 1, 2])
            sc = random.choice(star_colours)
            self.stars.append([sx, sy, ss, sc])

        # Game objects
        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.explosions = []
        self.floating_points = []

        # Formation
        self.formation_x = 0
        self.formation_dir = 1
        self.formation_speed = 0.5
        self.formation_drop = 0
        self.wing_frame = 0

        # Diving
        self.dive_cooldown = 0
        self.max_simultaneous_divers = 2
        self.active_divers = 0

        # Button hit areas
        self.buttons = []

        # Bindings
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<ButtonPress-1>", self.on_left_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        self.canvas.bind("<ButtonPress-3>", self.on_right_click)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.bind("<FocusOut>", self.on_focus_out)
        self.root.bind("<Configure>", self.on_configure)
        self.root.bind("<Key-h>", self.on_key_h)

        self.tick()

    # --- Event handlers ---

    def on_motion(self, event):
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_left_press(self, event):
        if self.state == "TITLE":
            self.handle_click(event.x, event.y)
        elif self.state == "PLAYING":
            self.left_held = True
        elif self.state == "PAUSED":
            self.handle_click(event.x, event.y)
        elif self.state == "GAME_OVER":
            self.handle_click(event.x, event.y)

    def on_left_release(self, event):
        self.left_held = False

    def on_right_click(self, event):
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self.left_held = False
            self.set_cursor_visible(True)
        elif self.state == "PAUSED":
            self.state = "PLAYING"
            self.set_cursor_visible(False)

    def on_focus_out(self, event):
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self.left_held = False
            self.set_cursor_visible(True)

    def on_configure(self, event):
        pass

    def on_close(self):
        save_high_score(self.high_score)
        self.root.destroy()

    def on_key_h(self, event):
        if self.state == "GAME_OVER":
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    # --- Cursor management ---

    def set_cursor_visible(self, visible):
        if visible and self.cursor_hidden:
            self.root.config(cursor="")
            self.cursor_hidden = False
        elif not visible and not self.cursor_hidden:
            self.root.config(cursor="none")
            self.cursor_hidden = True

    # --- Button handling ---

    def handle_click(self, cx, cy):
        for (x1, y1, x2, y2, action) in self.buttons:
            if x1 <= cx <= x2 and y1 <= cy <= y2:
                self.do_action(action)
                return

    def do_action(self, action):
        if action == "start":
            self.start_game()
        elif action == "restart":
            self.start_game()
        elif action == "resume":
            self.state = "PLAYING"
            self.set_cursor_visible(False)
        elif action == "main_menu":
            self.state = "TITLE"
            self.set_cursor_visible(True)
            self.sounds.stop_music()
        elif action == "sound":
            self.sounds.toggle_mute()
        elif action == "fullscreen":
            self.toggle_fullscreen()
        elif action == "quit":
            self.on_close()
        elif action == "reset_hs":
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.root.attributes("-fullscreen", False)
            self.root.geometry("800x600")
            self.fullscreen = False
        else:
            self.root.attributes("-fullscreen", True)
            self.fullscreen = True

    def start_game(self):
        self.state = "PLAYING"
        self.score = 0
        self.lives = 3
        self.wave = 1
        self.player_x = W // 2
        self.left_held = False
        self.fire_cooldown = 0
        self.hs_reset_shown = False
        self.next_bonus_score = 10000
        self.respawn_timer = 0
        self.invincible_timer = 0
        self.player_bullets = []
        self.enemy_bullets = []
        self.explosions = []
        self.floating_points = []
        self.formation_x = 0
        self.formation_dir = 1
        self.formation_drop = 0
        self.formation_speed = 0.5
        self.dive_cooldown = 0
        self.active_divers = 0
        self.set_cursor_visible(False)
        self.build_formation()
        self.sounds.start_music("music")

    def build_formation(self):
        self.enemies = []
        # Row 0: 2 Moth Commanders
        for i in range(2):
            ex = W // 2 - 100 + i * 200
            self.enemies.append({
                "type": "moth", "base_x": ex, "base_y": 60,
                "x": ex, "y": 60, "alive": True,
                "points": 300, "hit_w": 28, "hit_h": 28,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 1: 6 Hornets
        for i in range(6):
            ex = W // 2 - 150 + i * 60
            self.enemies.append({
                "type": "hornet", "base_x": ex, "base_y": 120,
                "x": ex, "y": 120, "alive": True,
                "points": 100, "hit_w": 18, "hit_h": 16,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 2: 8 Dragonflies
        for i in range(8):
            ex = W // 2 - 175 + i * 50
            self.enemies.append({
                "type": "dragonfly", "base_x": ex, "base_y": 180,
                "x": ex, "y": 180, "alive": True,
                "points": 80, "hit_w": 16, "hit_h": 20,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 3 & 4: 2 rows of 10 Beetles
        for row in range(2):
            row_y = 240 + row * 40
            for i in range(10):
                ex = W // 2 - 180 + i * 40
                self.enemies.append({
                    "type": "beetle", "base_x": ex, "base_y": row_y,
                    "x": ex, "y": row_y, "alive": True,
                    "points": 50, "hit_w": 12, "hit_h": 12,
                    "diving": False, "dive_path": None, "dive_timer": 0,
                    "dive_phase": 0, "escort_indices": []
                })

    # --- Main loop ---

    def tick(self):
        self.tick_count += 1
        self.update()
        self.draw()
        self.root.after(16, self.tick)

    def update(self):
        # Scroll stars
        for s in self.stars:
            s[1] += s[2]
            if s[1] > H:
                s[1] = -1
                s[0] = random.randint(0, W)

        if self.state == "PLAYING":
            self.update_playing()

    def update_playing(self):
        # Move player ship
        self.player_x = self.mouse_x
        margin = 14
        self.player_x = max(margin, min(W - margin, self.player_x))

        # Respawn timer
        if self.respawn_timer > 0:
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                self.invincible_timer = 90  # 1.5 seconds of invincibility
        if self.invincible_timer > 0:
            self.invincible_timer -= 1

        # Formation sway
        self.wing_frame = (self.wing_frame + 1) % 60
        wing_offset = int(3 * math.sin(self.wing_frame * 0.2))

        # Sway formation (only non-diving enemies)
        alive_enemies = [e for e in self.enemies if e["alive"] and not e["diving"]]
        if alive_enemies:
            self.formation_x += self.formation_speed * self.formation_dir
            if abs(self.formation_x) > 60:
                self.formation_dir *= -1

            for e in alive_enemies:
                e["x"] = e["base_x"] + self.formation_x
                e["y"] = e["base_y"] + self.formation_drop

        # Update diving enemies
        self.update_divers()

        # Player firing
        if self.left_held and self.fire_cooldown <= 0 and self.respawn_timer <= 0:
            self.player_bullets.append({
                "x": self.player_x, "y": self.player_y - 14
            })
            self.fire_cooldown = self.fire_rate
            self.sounds.play("fire")

        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1

        # Update player bullets
        new_pb = []
        for b in self.player_bullets:
            b["y"] -= 8
            if b["y"] > -10:
                new_pb.append(b)
        self.player_bullets = new_pb

        # Update enemy bullets
        new_eb = []
        for b in self.enemy_bullets:
            b["y"] += 5
            if b["y"] < H + 10:
                new_eb.append(b)
        self.enemy_bullets = new_eb

        # Enemy firing (random from alive non-diving enemies)
        all_alive = [e for e in self.enemies if e["alive"]]
        formation_enemies = [e for e in all_alive if not e["diving"]]
        if formation_enemies and self.tick_count % max(20, 60 - self.wave * 3) == 0:
            shooter = random.choice(formation_enemies)
            self.enemy_bullets.append({
                "x": shooter["x"], "y": shooter["y"] + 10
            })
            self.sounds.play("enemy_fire")

        # Collision: player bullets vs enemies
        for b in self.player_bullets:
            hit = False
            for e in self.enemies:
                if not e["alive"]:
                    continue
                if (abs(b["x"] - e["x"]) < e["hit_w"] // 2 + 2 and
                        abs(b["y"] - e["y"]) < e["hit_h"] // 2 + 4):
                    e["alive"] = False
                    hit = True
                    points = e["points"]
                    if e["diving"]:
                        points = int(points * 1.5)
                    self.score += points
                    self.explosions.append({
                        "x": e["x"], "y": e["y"], "frame": 0, "timer": 0
                    })
                    self.floating_points.append({
                        "x": e["x"], "y": e["y"], "points": points,
                        "timer": 0
                    })
                    if e["type"] == "moth":
                        self.sounds.play("explosion_big")
                    else:
                        self.sounds.play("explosion")
                    if e["diving"]:
                        self.active_divers = max(0, self.active_divers - 1)
                    break
            if hit:
                b["y"] = -100

        self.player_bullets = [b for b in self.player_bullets if b["y"] > -10]

        # Collision: enemy bullets vs player
        if self.lives > 0 and self.respawn_timer <= 0 and self.invincible_timer <= 0:
            for b in self.enemy_bullets:
                if (abs(b["x"] - self.player_x) < 14 and
                        abs(b["y"] - self.player_y) < 14):
                    b["y"] = H + 100
                    self.lives -= 1
                    self.sounds.play("player_death")
                    self.explosions.append({
                        "x": self.player_x, "y": self.player_y,
                        "frame": 0, "timer": 0
                    })
                    if self.lives <= 0:
                        self.game_over()
                    else:
                        self.respawn_timer = 60  # 1 second delay
                    break

        self.enemy_bullets = [b for b in self.enemy_bullets if b["y"] < H + 10]

        # Update explosions
        for ex in self.explosions:
            ex["timer"] += 1
            if ex["timer"] % 4 == 0:
                ex["frame"] += 1
        self.explosions = [ex for ex in self.explosions if ex["frame"] < 4]

        # Update floating points
        for fp in self.floating_points:
            fp["timer"] += 1
            fp["y"] -= 1
        self.floating_points = [fp for fp in self.floating_points if fp["timer"] < 40]

        # Bonus life check
        if self.score >= self.next_bonus_score:
            self.lives += 1
            self.next_bonus_score += 10000
            self.sounds.play("bonus_life")

        # Update high score
        if self.score > self.high_score:
            self.high_score = self.score

        # Check wave clear
        alive_enemies = [e for e in self.enemies if e["alive"]]
        if not alive_enemies:
            self.wave += 1
            self.formation_x = 0
            self.formation_dir = 1
            self.formation_drop = 0
            self.formation_speed += 0.1
            self.max_simultaneous_divers = min(6, 2 + self.wave // 2)
            self.dive_cooldown = 0
            self.active_divers = 0
            self.build_formation()
            self.sounds.play("wave_clear")

    def update_divers(self):
        # Trigger new dives
        all_alive = [e for e in self.enemies if e["alive"]]
        if all_alive and self.active_divers < self.max_simultaneous_divers:
            self.dive_cooldown -= 1
            if self.dive_cooldown <= 0:
                # Chance of dive increases with wave
                dive_chance = min(0.03, 0.005 + self.wave * 0.003)
                if random.random() < dive_chance:
                    # Pick a random non-diving enemy to dive
                    candidates = [e for e in all_alive if not e["diving"]]
                    if candidates:
                        diver = random.choice(candidates)
                        self.start_dive(diver)
                        self.dive_cooldown = max(30, 120 - self.wave * 10)

        # Update active divers
        for e in self.enemies:
            if not e["alive"] or not e["diving"]:
                continue
            e["dive_timer"] += 1
            t = e["dive_timer"]

            # Curving dive path
            start_x = e["base_x"] + self.formation_x
            start_y = e["base_y"] + self.formation_drop

            # Dive downward with sinusoidal horizontal movement
            dive_speed = 2.0 + self.wave * 0.2
            e["y"] = start_y + t * dive_speed
            e["x"] = start_x + 40 * math.sin(t * 0.08)

            # Fire while diving
            if t % 20 == 0 and e["y"] < H - 60:
                self.enemy_bullets.append({
                    "x": e["x"], "y": e["y"] + 10
                })
                self.sounds.play("enemy_fire")

            # Return to formation or go off screen
            if e["y"] > H + 20:
                e["diving"] = False
                e["dive_timer"] = 0
                self.active_divers = max(0, self.active_divers - 1)
                e["x"] = e["base_x"] + self.formation_x
                e["y"] = e["base_y"] + self.formation_drop

    def start_dive(self, enemy):
        enemy["diving"] = True
        enemy["dive_timer"] = 0
        self.active_divers += 1
        self.sounds.play("dive")

        # Commander dives bring two escorts
        if enemy["type"] == "moth":
            # Find two nearby non-diving enemies to escort
            escorts = [e for e in self.enemies
                       if e["alive"] and not e["diving"] and e is not enemy]
            if escorts:
                # Sort by distance to commander
                escorts.sort(key=lambda e: abs(e["x"] - enemy["x"]))
                for esc in escorts[:2]:
                    esc["diving"] = True
                    esc["dive_timer"] = -10  # slight delay
                    self.active_divers += 1

    def game_over(self):
        self.state = "GAME_OVER"
        self.left_held = False
        self.set_cursor_visible(True)
        self.sounds.stop_music()
        self.sounds.play("game_over")
        if self.score > self.high_score:
            self.high_score = self.score
        save_high_score(self.high_score)

    def draw(self):
        c = self.canvas
        c.delete("all")
        c.configure(bg=BG)
        self.buttons = []

        # Stars
        draw_stars(c, self.stars)

        if self.state == "TITLE":
            self.draw_title_screen(c)
        elif self.state == "PLAYING":
            self.draw_game_screen(c)
        elif self.state == "PAUSED":
            self.draw_game_screen(c)
            self.draw_pause_overlay(c)
        elif self.state == "GAME_OVER":
            self.draw_game_screen(c)
            self.draw_game_over_overlay(c)

    def draw_title_screen(self, c):
        draw_title_text(c)
        draw_enemy_values(c, H // 2 - 20)

        btn_y = H // 2 + 100
        self.draw_button_hit(c, W // 2, btn_y, 200, 40, "START GAME", GREEN, WHITE, "start")
        self.draw_button_hit(c, W // 2, btn_y + 50, 200, 40, "SOUND ON/OFF", TEAL, WHITE, "sound")
        self.draw_button_hit(c, W // 2, btn_y + 100, 200, 40, "FULLSCREEN", TEAL, WHITE, "fullscreen")
        self.draw_button_hit(c, W // 2, btn_y + 150, 200, 40, "QUIT", RED, WHITE, "quit")

        draw_mouse_instructions(c, H - 40)

        c.create_text(W // 2, H - 70, text=f"HIGH SCORE: {self.high_score:06d}",
                      fill=GOLD, font=FONT_SMALL, anchor="center")

        if self.sounds.is_muted():
            c.create_text(W // 2, btn_y + 50 + 20, text="(MUTED)",
                          fill=RED, font=FONT_SMALL, anchor="center")

        draw_player_ship(c, self.mouse_x, H - 50)

    def draw_game_screen(self, c):
        # Score display
        draw_score_display(c, self.score, self.high_score)

        # Wave label
        draw_wave_label(c, self.wave, H - 20)

        # Lives icons
        draw_lives_icons(c, self.lives, H - 20)

        # Player ship (flash during invincibility)
        if self.lives > 0 and self.respawn_timer <= 0:
            if self.invincible_timer > 0:
                # Flash: show every other 4 frames
                if (self.invincible_timer // 4) % 2 == 0:
                    draw_player_ship(c, self.player_x, self.player_y)
            else:
                draw_player_ship(c, self.player_x, self.player_y)

        # Player bullets
        for b in self.player_bullets:
            draw_player_bullet(c, b["x"], b["y"])

        # Enemy bullets
        for b in self.enemy_bullets:
            draw_enemy_bullet(c, b["x"], b["y"])

        # Enemies
        wing_offset = int(3 * math.sin(self.wing_frame * 0.2))
        for e in self.enemies:
            if not e["alive"]:
                continue
            if e["type"] == "moth":
                draw_moth_commander(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "hornet":
                draw_hornet(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "dragonfly":
                draw_dragonfly(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "beetle":
                draw_beetle(c, e["x"], e["y"], wing_offset)

        # Explosions
        for ex in self.explosions:
            draw_explosion(c, ex["x"], ex["y"], ex["frame"])

        # Floating points
        for fp in self.floating_points:
            draw_floating_points(c, fp["x"], fp["y"], fp["points"])

    def draw_pause_overlay(self, c):
        c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50")
        c.create_text(W // 2, H // 2 - 40, text="PAUSED", fill=GOLD,
                      font=FONT_BIG, anchor="center")
        self.draw_button_hit(c, W // 2, H // 2 + 20, 200, 40, "RESUME", GREEN, WHITE, "resume")
        self.draw_button_hit(c, W // 2, H // 2 + 70, 200, 40, "SOUND ON/OFF", TEAL, WHITE, "sound")
        self.draw_button_hit(c, W // 2, H // 2 + 120, 200, 40, "MAIN MENU", TEAL, WHITE, "main_menu")
        c.create_text(W // 2, H // 2 + 170,
                      text="Right-click to resume", fill=WHITE, font=FONT_SMALL, anchor="center")

    def draw_game_over_overlay(self, c):
        c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50")
        c.create_text(W // 2, H // 2 - 60, text="GAME OVER", fill=RED,
                      font=FONT_BIG, anchor="center")
        c.create_text(W // 2, H // 2 - 20, text=f"SCORE: {self.score:06d}",
                      fill=WHITE, font=FONT, anchor="center")
        if self.hs_reset_shown:
            c.create_text(W // 2, H // 2 + 10, text="High score reset",
                          fill=GREEN, font=FONT_SMALL, anchor="center")
        else:
            c.create_text(W // 2, H // 2 + 10, text="Press H to reset high score",
                          fill=GOLD_DARK, font=FONT_SMALL, anchor="center")
        self.draw_button_hit(c, W // 2, H // 2 + 50, 200, 40, "RESTART", GREEN, WHITE, "restart")
        self.draw_button_hit(c, W // 2, H // 2 + 100, 200, 40, "MAIN MENU", TEAL, WHITE, "main_menu")

    def draw_button_hit(self, c, x, y, w, h, text, fill_color, text_color, action):
        draw_button(c, x, y, w, h, text, fill_color, text_color)
        self.buttons.append((x - w // 2, y - h // 2, x + w // 2, y + h // 2, action))

    def run(self):
        self.root.mainloop()


# --- Sound definitions ---
SOUNDS = {
    "fire": [("sweep", 880, 440, 0.06, "square"), ("volume", 0.35)],
    "enemy_fire": [("sweep", 330, 220, 0.08, "square"), ("volume", 0.25)],
    "explosion": [("noise", 0.18, "low"), ("sweep", 200, 60, 0.22, "square"), ("volume", 0.5)],
    "explosion_big": [("noise", 0.25, "low"), ("sweep", 300, 40, 0.35, "square"), ("volume", 0.6)],
    "player_death": [("sweep", 600, 80, 0.4, "saw"), ("noise", 0.3, "mid"), ("volume", 0.5)],
    "bonus_life": [("notes", "C5 E5 G5 C6 - C6", 0.08, "square"), ("volume", 0.5)],
    "wave_clear": [("notes", "G4 B4 D5 G5 - G5", 0.1, "square"), ("volume", 0.45)],
    "game_over": [("sweep", 440, 80, 0.6, "saw"), ("rest", 0.1), ("sweep", 220, 40, 0.5, "square"), ("volume", 0.5)],
    "dive": [("sweep", 200, 800, 0.15, "square"), ("volume", 0.3)],
    "music": [("notes", "C4 - E4 - G4 - E4 C4 - E4 - G4 - A4 G4 E4 C4 D4 E4 -", 0.25, "square"), ("volume", 0.35)],
}

if __name__ == "__main__":
    game = StarSwarm()
    game.run()
```

## Answer

Added sound effects integration, sound on/off toggle, focus-loss pause, cursor management, fullscreen toggle, resize handling, and final polish to ensure all checklist items pass.

```python
import tkinter as tk
import math
import random
import json
import os

from soundkit import Sounds

W, H = 800, 600

# --- colours ---
BG = "#000000"
GOLD = "#FFD700"
GOLD_DARK = "#B8860B"
WHITE = "#FFFFFF"
TEAL = "#00CED1"
TEAL_DARK = "#007777"
PINK = "#FF69B4"
PINK_DARK = "#CC3377"
BLUE_VIOLET = "#7B68EE"
BLUE_VIOLET_DARK = "#483D8B"
LIME = "#7FFF00"
RUBY = "#E0115F"
ORANGE = "#FF8C00"
ORANGE_BRIGHT = "#FFA500"
RED = "#FF0000"
YELLOW = "#FFFF00"
GREEN = "#00FF00"

FONT = ("DejaVu Sans Mono", 16, "bold")
FONT_BIG = ("DejaVu Sans Mono", 36, "bold")
FONT_SMALL = ("DejaVu Sans Mono", 12, "bold")
FONT_TITLE = ("DejaVu Sans Mono", 48, "bold italic")

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share",
                         "specialists-games", "star_swarm.json")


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


# --- drawing helpers ---

def draw_stars(canvas, stars):
    for s in stars:
        canvas.create_rectangle(s[0], s[1], s[0] + s[2], s[1] + s[2],
                               fill=s[3], outline="")


def draw_player_ship(canvas, x, y):
    canvas.create_polygon(x, y - 14, x - 12, y + 10, x + 12, y + 10,
                          fill=WHITE, outline=WHITE)
    canvas.create_rectangle(x - 10, y - 2, x - 6, y + 8, fill=TEAL, outline="")
    canvas.create_rectangle(x + 6, y - 2, x + 10, y + 8, fill=TEAL, outline="")
    canvas.create_oval(x - 2, y - 8, x + 2, y - 4, fill=TEAL, outline="")
    canvas.create_oval(x - 8, y + 10, x - 4, y + 20, fill=ORANGE, outline="")
    canvas.create_oval(x + 4, y + 10, x + 8, y + 20, fill=ORANGE, outline="")
    canvas.create_oval(x - 7, y + 12, x - 5, y + 17, fill=GOLD, outline="")
    canvas.create_oval(x + 5, y + 12, x + 7, y + 17, fill=GOLD, outline="")


def draw_moth_commander(canvas, x, y, wing_offset=0):
    canvas.create_polygon(x, y - 14, x - 10, y, x, y + 14, x + 10, y,
                          fill=GOLD, outline=GOLD_DARK)
    wo = wing_offset
    canvas.create_polygon(x - 10, y - 6, x - 28, y - 12 + wo,
                          x - 28, y + 12 - wo, x - 10, y + 6,
                          fill=GOLD_DARK, outline=GOLD)
    canvas.create_polygon(x + 10, y - 6, x + 28, y - 12 + wo,
                          x + 28, y + 12 - wo, x + 10, y + 6,
                          fill=GOLD_DARK, outline=GOLD)
    canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=RUBY, outline=GOLD)
    canvas.create_oval(x - 3, y - 8, x - 1, y - 6, fill=WHITE, outline="")
    canvas.create_oval(x + 1, y - 8, x + 3, y - 6, fill=WHITE, outline="")


def draw_hornet(canvas, x, y, wing_offset=0):
    canvas.create_polygon(x, y - 8, x - 8, y, x, y + 8, x + 8, y,
                          fill=PINK, outline=PINK_DARK)
    wo = wing_offset
    canvas.create_line(x - 8, y - 2, x - 18, y - 8 + wo, x - 14, y + 2,
                      fill=PINK_DARK, width=2)
    canvas.create_line(x + 8, y - 2, x + 18, y - 8 + wo, x + 14, y + 2,
                      fill=PINK_DARK, width=2)
    canvas.create_polygon(x - 8, y - 2, x - 18, y - 8 + wo, x - 14, y + 2,
                          fill=PINK_DARK, outline="")
    canvas.create_polygon(x + 8, y - 2, x + 18, y - 8 + wo, x + 14, y + 2,
                          fill=PINK_DARK, outline="")
    canvas.create_oval(x - 3, y - 4, x - 1, y - 2, fill=WHITE, outline="")
    canvas.create_oval(x + 1, y - 4, x + 3, y - 2, fill=WHITE, outline="")


def draw_dragonfly(canvas, x, y, wing_offset=0):
    canvas.create_oval(x - 4, y - 10, x + 4, y + 10, fill=TEAL, outline=TEAL_DARK)
    wo = wing_offset
    canvas.create_rectangle(x - 16, y - 4 + wo, x - 5, y + 2 + wo,
                            fill=TEAL_DARK, outline=TEAL)
    canvas.create_rectangle(x + 5, y - 4 + wo, x + 16, y + 2 + wo,
                            fill=TEAL_DARK, outline=TEAL)
    canvas.create_oval(x - 1, y - 8, x + 1, y - 6, fill=WHITE, outline="")


def draw_beetle(canvas, x, y, wing_offset=0):
    canvas.create_oval(x - 6, y - 6, x + 6, y + 6,
                      fill=BLUE_VIOLET, outline=BLUE_VIOLET_DARK)
    wo = wing_offset
    canvas.create_rectangle(x - 10, y - 3 + wo, x - 6, y + 3 + wo,
                            fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_rectangle(x + 6, y - 3 + wo, x + 10, y + 3 + wo,
                            fill=BLUE_VIOLET_DARK, outline="")
    canvas.create_oval(x - 4, y - 4, x - 2, y - 2, fill=LIME, outline="")
    canvas.create_oval(x + 2, y - 4, x + 4, y - 2, fill=LIME, outline="")


def draw_player_bullet(canvas, x, y):
    canvas.create_rectangle(x - 1, y - 4, x + 1, y + 4, fill=YELLOW, outline="")


def draw_enemy_bullet(canvas, x, y):
    canvas.create_rectangle(x - 1, y - 4, x + 1, y + 4, fill=RED, outline="")


def draw_explosion(canvas, x, y, frame):
    radii = [6, 14, 20, 10]
    r = radii[min(frame, 3)]
    canvas.create_oval(x - r, y - r, x + r, y + r, fill=ORANGE, outline="")
    r2 = r * 0.6
    canvas.create_oval(x - r2, y - r2, x + r2, y + r2, fill=ORANGE_BRIGHT, outline="")
    r3 = r * 0.3
    canvas.create_oval(x - r3, y - r3, x + r3, y + r3, fill=WHITE, outline="")


def draw_floating_points(canvas, x, y, points):
    canvas.create_text(x, y, text=str(points), fill=ORANGE, font=FONT_SMALL)


def draw_score_display(canvas, score, high_score):
    canvas.create_text(80, 18, text="SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(80, 38, text=f"{score:06d}", fill=WHITE, font=FONT, anchor="center")
    canvas.create_text(W - 80, 18, text="HIGH SCORE", fill=RED, font=FONT_SMALL, anchor="center")
    canvas.create_text(W - 80, 38, text=f"{high_score:06d}", fill=WHITE, font=FONT, anchor="center")


def draw_lives_icons(canvas, lives, y):
    for i in range(lives):
        x = 30 + i * 28
        canvas.create_polygon(x, y - 6, x - 6, y + 6, x + 6, y + 6,
                              fill=WHITE, outline="")


def draw_wave_label(canvas, wave, y):
    canvas.create_text(W - 60, y, text=f"WAVE {wave:02d}", fill=GOLD,
                      font=FONT, anchor="center")


def draw_title_text(canvas):
    canvas.create_text(W // 2, H // 2 - 120, text="STAR SWARM", fill=GOLD,
                      font=FONT_TITLE, anchor="center")
    canvas.create_text(W // 2, H // 2 - 80, text="\u2605 S T A R   S W A R M \u2605",
                      fill=GOLD_DARK, font=FONT_SMALL, anchor="center")


def draw_button(canvas, x, y, w, h, text, fill_color=TEAL, text_color=WHITE):
    draw_opts = {"fill": fill_color, "outline": WHITE, "width": 2}
    canvas.create_rectangle(x - w // 2, y - h // 2, x + w // 2, y + h // 2, **draw_opts)
    canvas.create_text(x, y, text=text, fill=text_color, font=FONT, anchor="center")


def draw_mouse_instructions(canvas, y):
    canvas.create_text(W // 2, y,
                      text="Mouse: move ship | Left click: fire | Right click: pause",
                      fill=WHITE, font=FONT_SMALL, anchor="center")


def draw_enemy_values(canvas, y):
    labels = [
        ("MOTH COMMANDER  300 pts", GOLD, 0),
        ("HORNET  100 pts", PINK, 1),
        ("DRAGONFLY  80 pts", TEAL, 2),
        ("BEETLE  50 pts", BLUE_VIOLET, 3),
    ]
    for i, (txt, col, _) in enumerate(labels):
        canvas.create_text(W // 2, y + i * 22, text=txt, fill=col,
                          font=FONT_SMALL, anchor="center")


# --- Game class ---

class StarSwarm:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("STAR SWARM")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.geometry("800x600")

        self.sounds = Sounds(self.root, SOUNDS)

        self.canvas = tk.Canvas(self.root, width=W, height=H, bg=BG,
                                highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.state = "TITLE"
        self.score = 0
        self.high_score = load_high_score()
        self.lives = 3
        self.wave = 1
        self.player_x = W // 2
        self.player_y = H - 50
        self.mouse_x = W // 2
        self.mouse_y = H // 2
        self.fullscreen = False
        self.cursor_hidden = False
        self.tick_count = 0
        self.hs_reset_shown = False
        self.left_held = False
        self.fire_cooldown = 0
        self.fire_rate = 10
        self.next_bonus_score = 10000

        # Respawn
        self.respawn_timer = 0
        self.invincible_timer = 0

        # Stars
        star_colours = [WHITE, YELLOW, TEAL, PINK, BLUE_VIOLET, LIME]
        self.stars = []
        for _ in range(80):
            sx = random.randint(0, W)
            sy = random.randint(0, H)
            ss = random.choice([1, 1, 1, 2])
            sc = random.choice(star_colours)
            self.stars.append([sx, sy, ss, sc])

        # Game objects
        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.explosions = []
        self.floating_points = []

        # Formation
        self.formation_x = 0
        self.formation_dir = 1
        self.formation_speed = 0.5
        self.formation_drop = 0
        self.wing_frame = 0

        # Diving
        self.dive_cooldown = 0
        self.max_simultaneous_divers = 2
        self.active_divers = 0

        # Button hit areas
        self.buttons = []

        # Bindings
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<ButtonPress-1>", self.on_left_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        self.canvas.bind("<ButtonPress-3>", self.on_right_click)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.bind("<FocusOut>", self.on_focus_out)
        self.root.bind("<FocusIn>", self.on_focus_in)
        self.root.bind("<Configure>", self.on_configure)
        self.root.bind("<Key-h>", self.on_key_h)

        self.tick()

    # --- Event handlers ---

    def on_motion(self, event):
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_left_press(self, event):
        if self.state == "TITLE":
            self.handle_click(event.x, event.y)
        elif self.state == "PLAYING":
            self.left_held = True
        elif self.state == "PAUSED":
            self.handle_click(event.x, event.y)
        elif self.state == "GAME_OVER":
            self.handle_click(event.x, event.y)

    def on_left_release(self, event):
        self.left_held = False

    def on_right_click(self, event):
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self.left_held = False
            self.set_cursor_visible(True)
        elif self.state == "PAUSED":
            self.state = "PLAYING"
            self.set_cursor_visible(False)

    def on_focus_out(self, event):
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self.left_held = False
            self.set_cursor_visible(True)

    def on_focus_in(self, event):
        pass

    def on_configure(self, event):
        pass

    def on_close(self):
        save_high_score(self.high_score)
        self.root.destroy()

    def on_key_h(self, event):
        if self.state == "GAME_OVER":
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    # --- Cursor management ---

    def set_cursor_visible(self, visible):
        if visible and self.cursor_hidden:
            self.root.config(cursor="")
            self.cursor_hidden = False
        elif not visible and not self.cursor_hidden:
            self.root.config(cursor="none")
            self.cursor_hidden = True

    # --- Button handling ---

    def handle_click(self, cx, cy):
        for (x1, y1, x2, y2, action) in self.buttons:
            if x1 <= cx <= x2 and y1 <= cy <= y2:
                self.do_action(action)
                return

    def do_action(self, action):
        if action == "start":
            self.start_game()
        elif action == "restart":
            self.start_game()
        elif action == "resume":
            self.state = "PLAYING"
            self.set_cursor_visible(False)
        elif action == "main_menu":
            self.state = "TITLE"
            self.set_cursor_visible(True)
            self.sounds.stop_music()
        elif action == "sound":
            self.sounds.toggle_mute()
        elif action == "fullscreen":
            self.toggle_fullscreen()
        elif action == "quit":
            self.on_close()
        elif action == "reset_hs":
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.root.attributes("-fullscreen", False)
            self.root.geometry("800x600")
            self.fullscreen = False
        else:
            self.root.attributes("-fullscreen", True)
            self.fullscreen = True

    def start_game(self):
        self.state = "PLAYING"
        self.score = 0
        self.lives = 3
        self.wave = 1
        self.player_x = W // 2
        self.left_held = False
        self.fire_cooldown = 0
        self.hs_reset_shown = False
        self.next_bonus_score = 10000
        self.respawn_timer = 0
        self.invincible_timer = 0
        self.player_bullets = []
        self.enemy_bullets = []
        self.explosions = []
        self.floating_points = []
        self.formation_x = 0
        self.formation_dir = 1
        self.formation_drop = 0
        self.formation_speed = 0.5
        self.dive_cooldown = 0
        self.active_divers = 0
        self.set_cursor_visible(False)
        self.build_formation()
        self.sounds.start_music("music")

    def build_formation(self):
        self.enemies = []
        # Row 0: 2 Moth Commanders
        for i in range(2):
            ex = W // 2 - 100 + i * 200
            self.enemies.append({
                "type": "moth", "base_x": ex, "base_y": 60,
                "x": ex, "y": 60, "alive": True,
                "points": 300, "hit_w": 28, "hit_h": 28,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 1: 6 Hornets
        for i in range(6):
            ex = W // 2 - 150 + i * 60
            self.enemies.append({
                "type": "hornet", "base_x": ex, "base_y": 120,
                "x": ex, "y": 120, "alive": True,
                "points": 100, "hit_w": 18, "hit_h": 16,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 2: 8 Dragonflies
        for i in range(8):
            ex = W // 2 - 175 + i * 50
            self.enemies.append({
                "type": "dragonfly", "base_x": ex, "base_y": 180,
                "x": ex, "y": 180, "alive": True,
                "points": 80, "hit_w": 16, "hit_h": 20,
                "diving": False, "dive_path": None, "dive_timer": 0,
                "dive_phase": 0, "escort_indices": []
            })
        # Row 3 & 4: 2 rows of 10 Beetles
        for row in range(2):
            row_y = 240 + row * 40
            for i in range(10):
                ex = W // 2 - 180 + i * 40
                self.enemies.append({
                    "type": "beetle", "base_x": ex, "base_y": row_y,
                    "x": ex, "y": row_y, "alive": True,
                    "points": 50, "hit_w": 12, "hit_h": 12,
                    "diving": False, "dive_path": None, "dive_timer": 0,
                    "dive_phase": 0, "escort_indices": []
                })

    # --- Main loop ---

    def tick(self):
        self.tick_count += 1
        self.update()
        self.draw()
        self.root.after(16, self.tick)

    def update(self):
        # Scroll stars
        for s in self.stars:
            s[1] += s[2]
            if s[1] > H:
                s[1] = -1
                s[0] = random.randint(0, W)

        if self.state == "PLAYING":
            self.update_playing()

    def update_playing(self):
        # Move player ship
        self.player_x = self.mouse_x
        margin = 14
        self.player_x = max(margin, min(W - margin, self.player_x))

        # Respawn timer
        if self.respawn_timer > 0:
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                self.invincible_timer = 90  # 1.5 seconds of invincibility
        if self.invincible_timer > 0:
            self.invincible_timer -= 1

        # Formation sway
        self.wing_frame = (self.wing_frame + 1) % 60
        wing_offset = int(3 * math.sin(self.wing_frame * 0.2))

        # Sway formation (only non-diving enemies)
        alive_enemies = [e for e in self.enemies if e["alive"] and not e["diving"]]
        if alive_enemies:
            self.formation_x += self.formation_speed * self.formation_dir
            if abs(self.formation_x) > 60:
                self.formation_dir *= -1

            for e in alive_enemies:
                e["x"] = e["base_x"] + self.formation_x
                e["y"] = e["base_y"] + self.formation_drop

        # Update diving enemies
        self.update_divers()

        # Player firing
        if self.left_held and self.fire_cooldown <= 0 and self.respawn_timer <= 0:
            self.player_bullets.append({
                "x": self.player_x, "y": self.player_y - 14
            })
            self.fire_cooldown = self.fire_rate
            self.sounds.play("fire")

        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1

        # Update player bullets
        new_pb = []
        for b in self.player_bullets:
            b["y"] -= 8
            if b["y"] > -10:
                new_pb.append(b)
        self.player_bullets = new_pb

        # Update enemy bullets
        new_eb = []
        for b in self.enemy_bullets:
            b["y"] += 5
            if b["y"] < H + 10:
                new_eb.append(b)
        self.enemy_bullets = new_eb

        # Enemy firing (random from alive non-diving enemies)
        all_alive = [e for e in self.enemies if e["alive"]]
        formation_enemies = [e for e in all_alive if not e["diving"]]
        if formation_enemies and self.tick_count % max(20, 60 - self.wave * 3) == 0:
            shooter = random.choice(formation_enemies)
            self.enemy_bullets.append({
                "x": shooter["x"], "y": shooter["y"] + 10
            })
            self.sounds.play("enemy_fire")

        # Collision: player bullets vs enemies
        for b in self.player_bullets:
            hit = False
            for e in self.enemies:
                if not e["alive"]:
                    continue
                if (abs(b["x"] - e["x"]) < e["hit_w"] // 2 + 2 and
                        abs(b["y"] - e["y"]) < e["hit_h"] // 2 + 4):
                    e["alive"] = False
                    hit = True
                    points = e["points"]
                    if e["diving"]:
                        points = int(points * 1.5)
                    self.score += points
                    self.explosions.append({
                        "x": e["x"], "y": e["y"], "frame": 0, "timer": 0
                    })
                    self.floating_points.append({
                        "x": e["x"], "y": e["y"], "points": points,
                        "timer": 0
                    })
                    if e["type"] == "moth":
                        self.sounds.play("explosion_big")
                    else:
                        self.sounds.play("explosion")
                    if e["diving"]:
                        self.active_divers = max(0, self.active_divers - 1)
                    break
            if hit:
                b["y"] = -100

        self.player_bullets = [b for b in self.player_bullets if b["y"] > -10]

        # Collision: enemy bullets vs player
        if self.lives > 0 and self.respawn_timer <= 0 and self.invincible_timer <= 0:
            for b in self.enemy_bullets:
                if (abs(b["x"] - self.player_x) < 14 and
                        abs(b["y"] - self.player_y) < 14):
                    b["y"] = H + 100
                    self.lives -= 1
                    self.sounds.play("player_death")
                    self.explosions.append({
                        "x": self.player_x, "y": self.player_y,
                        "frame": 0, "timer": 0
                    })
                    if self.lives <= 0:
                        self.game_over()
                    else:
                        self.respawn_timer = 60  # 1 second delay
                    break

        self.enemy_bullets = [b for b in self.enemy_bullets if b["y"] < H + 10]

        # Update explosions
        for ex in self.explosions:
            ex["timer"] += 1
            if ex["timer"] % 4 == 0:
                ex["frame"] += 1
        self.explosions = [ex for ex in self.explosions if ex["frame"] < 4]

        # Update floating points
        for fp in self.floating_points:
            fp["timer"] += 1
            fp["y"] -= 1
        self.floating_points = [fp for fp in self.floating_points if fp["timer"] < 40]

        # Bonus life check
        if self.score >= self.next_bonus_score:
            self.lives += 1
            self.next_bonus_score += 10000
            self.sounds.play("bonus_life")

        # Update high score
        if self.score > self.high_score:
            self.high_score = self.score

        # Check wave clear
        alive_enemies = [e for e in self.enemies if e["alive"]]
        if not alive_enemies:
            self.wave += 1
            self.formation_x = 0
            self.formation_dir = 1
            self.formation_drop = 0
            self.formation_speed += 0.1
            self.max_simultaneous_divers = min(6, 2 + self.wave // 2)
            self.dive_cooldown = 0
            self.active_divers = 0
            self.build_formation()
            self.sounds.play("wave_clear")

    def update_divers(self):
        # Trigger new dives
        all_alive = [e for e in self.enemies if e["alive"]]
        if all_alive and self.active_divers < self.max_simultaneous_divers:
            self.dive_cooldown -= 1
            if self.dive_cooldown <= 0:
                # Chance of dive increases with wave
                dive_chance = min(0.03, 0.005 + self.wave * 0.003)
                if random.random() < dive_chance:
                    # Pick a random non-diving enemy to dive
                    candidates = [e for e in all_alive if not e["diving"]]
                    if candidates:
                        diver = random.choice(candidates)
                        self.start_dive(diver)
                        self.dive_cooldown = max(30, 120 - self.wave * 10)

        # Update active divers
        for e in self.enemies:
            if not e["alive"] or not e["diving"]:
                continue
            e["dive_timer"] += 1
            t = e["dive_timer"]

            # Curving dive path
            start_x = e["base_x"] + self.formation_x
            start_y = e["base_y"] + self.formation_drop

            # Dive downward with sinusoidal horizontal movement
            dive_speed = 2.0 + self.wave * 0.2
            e["y"] = start_y + t * dive_speed
            e["x"] = start_x + 40 * math.sin(t * 0.08)

            # Fire while diving
            if t % 20 == 0 and e["y"] < H - 60:
                self.enemy_bullets.append({
                    "x": e["x"], "y": e["y"] + 10
                })
                self.sounds.play("enemy_fire")

            # Return to formation or go off screen
            if e["y"] > H + 20:
                e["diving"] = False
                e["dive_timer"] = 0
                self.active_divers = max(0, self.active_divers - 1)
                e["x"] = e["base_x"] + self.formation_x
                e["y"] = e["base_y"] + self.formation_drop

    def start_dive(self, enemy):
        enemy["diving"] = True
        enemy["dive_timer"] = 0
        self.active_divers += 1
        self.sounds.play("dive")

        # Commander dives bring two escorts
        if enemy["type"] == "moth":
            # Find two nearby non-diving enemies to escort
            escorts = [e for e in self.enemies
                       if e["alive"] and not e["diving"] and e is not enemy]
            if escorts:
                # Sort by distance to commander
                escorts.sort(key=lambda e: abs(e["x"] - enemy["x"]))
                for esc in escorts[:2]:
                    esc["diving"] = True
                    esc["dive_timer"] = -10  # slight delay
                    self.active_divers += 1

    def game_over(self):
        self.state = "GAME_OVER"
        self.left_held = False
        self.set_cursor_visible(True)
        self.sounds.stop_music()
        self.sounds.play("game_over")
        if self.score > self.high_score:
            self.high_score = self.score
        save_high_score(self.high_score)

    def draw(self):
        c = self.canvas
        c.delete("all")
        c.configure(bg=BG)
        self.buttons = []

        # Stars
        draw_stars(c, self.stars)

        if self.state == "TITLE":
            self.draw_title_screen(c)
        elif self.state == "PLAYING":
            self.draw_game_screen(c)
        elif self.state == "PAUSED":
            self.draw_game_screen(c)
            self.draw_pause_overlay(c)
        elif self.state == "GAME_OVER":
            self.draw_game_screen(c)
            self.draw_game_over_overlay(c)

    def draw_title_screen(self, c):
        draw_title_text(c)
        draw_enemy_values(c, H // 2 - 20)

        btn_y = H // 2 + 100
        self.draw_button_hit(c, W // 2, btn_y, 200, 40, "START GAME", GREEN, WHITE, "start")
        self.draw_button_hit(c, W // 2, btn_y + 50, 200, 40, "SOUND ON/OFF", TEAL, WHITE, "sound")
        self.draw_button_hit(c, W // 2, btn_y + 100, 200, 40, "FULLSCREEN", TEAL, WHITE, "fullscreen")
        self.draw_button_hit(c, W // 2, btn_y + 150, 200, 40, "QUIT", RED, WHITE, "quit")

        draw_mouse_instructions(c, H - 40)

        c.create_text(W // 2, H - 70, text=f"HIGH SCORE: {self.high_score:06d}",
                      fill=GOLD, font=FONT_SMALL, anchor="center")

        if self.sounds.is_muted():
            c.create_text(W // 2, btn_y + 50 + 20, text="(MUTED)",
                          fill=RED, font=FONT_SMALL, anchor="center")

        draw_player_ship(c, self.mouse_x, H - 50)

    def draw_game_screen(self, c):
        # Score display
        draw_score_display(c, self.score, self.high_score)

        # Wave label
        draw_wave_label(c, self.wave, H - 20)

        # Lives icons
        draw_lives_icons(c, self.lives, H - 20)

        # Player ship (flash during invincibility)
        if self.lives > 0 and self.respawn_timer <= 0:
            if self.invincible_timer > 0:
                # Flash: show every other 4 frames
                if (self.invincible_timer // 4) % 2 == 0:
                    draw_player_ship(c, self.player_x, self.player_y)
            else:
                draw_player_ship(c, self.player_x, self.player_y)

        # Player bullets
        for b in self.player_bullets:
            draw_player_bullet(c, b["x"], b["y"])

        # Enemy bullets
        for b in self.enemy_bullets:
            draw_enemy_bullet(c, b["x"], b["y"])

        # Enemies
        wing_offset = int(3 * math.sin(self.wing_frame * 0.2))
        for e in self.enemies:
            if not e["alive"]:
                continue
            if e["type"] == "moth":
                draw_moth_commander(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "hornet":
                draw_hornet(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "dragonfly":
                draw_dragonfly(c, e["x"], e["y"], wing_offset)
            elif e["type"] == "beetle":
                draw_beetle(c, e["x"], e["y"], wing_offset)

        # Explosions
        for ex in self.explosions:
            draw_explosion(c, ex["x"], ex["y"], ex["frame"])

        # Floating points
        for fp in self.floating_points:
            draw_floating_points(c, fp["x"], fp["y"], fp["points"])

    def draw_pause_overlay(self, c):
        c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50")
        c.create_text(W // 2, H // 2 - 40, text="PAUSED", fill=GOLD,
                      font=FONT_BIG, anchor="center")
        self.draw_button_hit(c, W // 2, H // 2 + 20, 200, 40, "RESUME", GREEN, WHITE, "resume")
        self.draw_button_hit(c, W // 2, H // 2 + 70, 200, 40, "SOUND ON/OFF", TEAL, WHITE, "sound")
        self.draw_button_hit(c, W // 2, H // 2 + 120, 200, 40, "MAIN MENU", TEAL, WHITE, "main_menu")
        c.create_text(W // 2, H // 2 + 170,
                      text="Right-click to resume", fill=WHITE, font=FONT_SMALL, anchor="center")

    def draw_game_over_overlay(self, c):
        c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50")
        c.create_text(W // 2, H // 2 - 60, text="GAME OVER", fill=RED,
                      font=FONT_BIG, anchor="center")
        c.create_text(W // 2, H // 2 - 20, text=f"SCORE: {self.score:06d}",
                      fill=WHITE, font=FONT, anchor="center")
        if self.hs_reset_shown:
            c.create_text(W // 2, H // 2 + 10, text="High score reset",
                          fill=GREEN, font=FONT_SMALL, anchor="center")
        else:
            c.create_text(W // 2, H // 2 + 10, text="Press H to reset high score",
                          fill=GOLD_DARK, font=FONT_SMALL, anchor="center")
        self.draw_button_hit(c, W // 2, H // 2 + 50, 200, 40, "RESTART", GREEN, WHITE, "restart")
        self.draw_button_hit(c, W // 2, H // 2 + 100, 200, 40, "MAIN MENU", TEAL, WHITE, "main_menu")

    def draw_button_hit(self, c, x, y, w, h, text, fill_color, text_color, action):
        draw_button(c, x, y, w, h, text, fill_color, text_color)
        self.buttons.append((x - w // 2, y - h // 2, x + w // 2, y + h // 2, action))

    def run(self):
        self.root.mainloop()


# --- Sound definitions ---
SOUNDS = {
    "fire": [("sweep", 880, 440, 0.06, "square"), ("volume", 0.35)],
    "enemy_fire": [("sweep", 330, 220, 0.08, "square"), ("volume", 0.25)],
    "explosion": [("noise", 0.18, "low"), ("sweep", 200, 60, 0.22, "square"), ("volume", 0.5)],
    "explosion_big": [("noise", 0.25, "low"), ("sweep", 300, 40, 0.35, "square"), ("volume", 0.6)],
    "player_death": [("sweep", 600, 80, 0.4, "saw"), ("noise", 0.3, "mid"), ("volume", 0.5)],
    "bonus_life": [("notes", "C5 E5 G5 C6 - C6", 0.08, "square"), ("volume", 0.5)],
    "wave_clear": [("notes", "G4 B4 D5 G5 - G5", 0.1, "square"), ("volume", 0.45)],
    "game_over": [("sweep", 440, 80, 0.6, "saw"), ("rest", 0.1), ("sweep", 220, 40, 0.5, "square"), ("volume", 0.5)],
    "dive": [("sweep", 200, 800, 0.15, "square"), ("volume", 0.3)],
    "music": [("notes", "C4 - E4 - G4 - E4 C4 - E4 - G4 - A4 G4 E4 C4 D4 E4 -", 0.25, "square"), ("volume", 0.35)],
}

if __name__ == "__main__":
    game = StarSwarm()
    game.run()
```
