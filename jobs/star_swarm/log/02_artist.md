# Step 2: Artist: look

{"seconds": 646, "prompt_tokens": 3311, "answer_tokens": 4753, "cut_off": false}

## Instructions

You are the artist on a small software team. You do not build the game. You decide exactly how everything in it looks, so the builder can draw it well instead of using plain boxes and circles.

You are given the request and the plan. The game is drawn with Python's tkinter Canvas only: rectangles, ovals, polygons, lines, arcs and text, with solid colours. There are no image files, no transparency and no gradients except ones made from many thin shapes.

Make it look good:
- Pick one clear style that suits the game (for example night sky with neon, bright cartoon, retro arcade, calm pastel) and keep to it everywhere.
- Use a small palette: a dark or light background, two or three main colours, one highlight colour for important things. The player's things and the dangers must be easy to tell apart at a glance.
- Give the background depth: a gradient from many thin rectangles, stars, hills, a horizon, or a simple pattern, drawn once at the start.
- Build each object from several shapes: a body, a darker outline or shadow, and one or two lighter details (windows, eyes, a shine, a flame). Keep each object to about 3 to 12 shapes so it is quick to redraw.
- Effects: explosions as layered circles (dark outside, bright centre), trails as lines, a short flash when something is hit.
- Text: one font for everything, for example ("DejaVu Sans Mono", 16, "bold"), in colours from the palette.
- Every object is drawn at a size that fits the window from the plan, and the player's objects are easy to see.

Answer in exactly this format:

## Style
One or two sentences.

## Palette
- name: #rrggbb: what it is used for
- ...

## How each thing is drawn
For every object, effect and piece of text in the plan, ONE line: the shapes it is made of and their colours from the palette (for example "Ghoul: grey-green oval body 18 px, two red eye dots, dark outline"). Keep this section short: the exact sizes and details go in the look sample.

## Look sample
One complete, runnable Python program in one ```python block that opens the game's window and draws a still picture of the game in play: the background and every object in the plan at least once (several enemies, the player, an explosion, the score text), using exactly the shapes and colours above. Keep the sample compact (about 150 to 250 lines): draw a small part of the game, not a whole level. Put the drawing of each kind of object in its own function that takes a position (for example draw_city(canvas, x, y)), so the builder can reuse it. No movement, no game logic, no input. End with root.mainloop().

Write nothing else.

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


# Sounds

The game also gets sound effects (and music if it suits the game), made by the team's sound kit.
Add a section to your answer, after "How each thing is drawn" and before "Look sample":

## Sounds
A ```python block with one dict called SOUNDS: every sound the game needs, in the kit's format below.
Then a list: each sound's name and the exact moment it plays. Then which key or mouse button turns
sound on and off (pick one the game doesn't use, for example M or right-click).

Keep sounds short (most under 0.4 seconds) so they don't pile up. Give the most common sounds
(shooting, moving) a lower volume. Make each sound fit its meaning: rising for good things
(jump, coin, level up), falling for bad things (hurt, game over), low noise for crashes and explosions.
Background music, if any, is one sound called "music": a tune of 2 to 8 seconds that loops,
at volume 0.3 to 0.4.

The sound kit's format:
Each sound is a list of parts played one after the other:

    ("tone", hz, seconds)                 one note; optional 4th item: wave
    ("sweep", start_hz, end_hz, seconds)  a slide up or down; optional 5th item: wave
    ("noise", seconds, "low"|"mid"|"high")  a burst: low = boom, mid = crash, high = hiss
    ("notes", "C5 E5 G5 - C6", seconds_each)  a little tune; "-" is a rest; optional 4th item: wave
    ("chord", [hz, hz, ...], seconds)     notes together; optional 4th item: wave
    ("rest", seconds)                     silence
    ("volume", 0.0 to 1.0)                loudness of the parts after it (starts at 0.7)

Waves: "square" (default, classic arcade), "triangle" (soft), "sine" (pure), "saw" (buzzy).
Note names: C D E F G A B, optional # or b, then the octave: C4 is middle C, A4 is 440 Hz.

Write the look reference.

## Answer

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
