# Step 2: Artist: look

{"seconds": 662, "prompt_tokens": 3527, "answer_tokens": 4172, "cut_off": false}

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

Create a top-down dungeon action game called "Crypt Runner" in Python using tkinter (standard library only, one file).

The player is a hero exploring a dungeon seen from above. Each level is one screen: a maze of stone walls on a grid of 32 x 22 tiles, each tile 25 pixels, so the field is 800 x 550 pixels, with a status bar of 50 pixels below it (window 800 x 600).

Levels:
- Write at least 3 level maps in the code as lists of strings, one character per tile: # wall, . floor, P player start, G monster spawner, F food, K key, D locked door, T treasure, X exit, B bomb potion.
- Every level must be possible to finish: the exit can be reached, and every locked door that blocks the way has a key that can be reached before it.
- Reaching the exit goes to the next level. After the last level, start again from level 1 with monsters 25% faster.

The hero:
- Moves with the arrow keys or W A S D, in 8 directions (two keys at once move diagonally), smoothly (not tile by tile), and cannot walk through walls or locked doors.
- Faces the direction it last moved. Space throws a short-range fire bolt in that direction (at most 3 bolts on screen at once). Bolts stop at walls.
- Starts with 1000 health. Health goes down by 1 every half second on its own, and by 10 each time a monster touches the hero (at most once every half second per monster).
- Food gives 100 health. Treasure gives 100 points. Keys are collected and shown in the status bar; walking into a locked door with a key uses the key and removes the door.
- B (the bomb potion) is collected; pressing E uses one: every monster on the screen is destroyed (with points).
- The game is over when health reaches 0.

Monsters:
- Spawners (G) create a monster next to themselves every 3 seconds, up to 12 monsters on the screen at once. A spawner takes 3 bolt hits to destroy and gives 50 points.
- Monsters walk toward the hero and cannot pass through walls; when blocked, they slide along the wall or try the other direction so they don't get stuck forever.
- A bolt destroys a monster: 10 points.
- There are two kinds of monster: slow "ghouls" (destroyed by 1 bolt) and fast "wraiths" (destroyed by 2 bolts). Later levels have more wraiths.

Screen:
- The status bar shows health, score, level, keys, bomb potions and the high score.
- When health is below 200, show a warning message in the status bar, for example "Hero needs food!".
- Game over shows GAME OVER and "Press Enter to play again"; Enter starts a new game from level 1 (the high score stays).
- P pauses and unpauses.
- Use root.after() for the game loop, never a while loop or time.sleep.

Keep the code organised so a second hero could be added later: keep each hero's state (position, facing, health, keys, potions, score) together in one object or dict, and read its controls from a table of keys, not from hard-coded keys spread through the code.

Make it look polished, dark and atmospheric, and play sound effects and some background music.


High score: save the high score to a file so it is kept between plays, load it when the game starts, and let the player reset it: on the game over screen show "Press H to reset the high score"; pressing H there sets it to 0 and saves it. (See rule 11.)


# The plan

## Summary
A top-down dungeon action game where the player navigates maze levels using arrow keys or WASD, throws fire bolts with Space, collects keys to open locked doors, and reaches an exit to advance. Monsters spawn from spawners and chase the player; the game ends when health reaches zero. The player controls movement in 8 directions, attacks with bolts, and uses collected items (keys, bomb potions) to survive increasingly difficult levels.

## Things that change
- **Player position (x, y):** starts at P tile; changes each frame based on held keys; resets on new game
- **Player facing direction:** starts right; changes on movement input; persists until next move
- **Player health:** starts 1000; decreases by 1 every 0.5s passively, by 10 on monster contact; increases by 100 on food pickup; ends game at 0
- **Player keys collected:** starts 0; increases on K pickup; decreases when opening D door
- **Player bomb potions:** starts 0; increases on B pickup; decreases when E pressed
- **Player score:** starts 0; increases on monster kill (+10), spawner kill (+50), treasure (+100); persists across levels, resets on game over
- **High score:** starts 0; updates when score exceeds it; persists across games
- **Current level:** starts 1; increases on reaching X; wraps to 1 after last level (monsters speed up 25%)
- **Active bolts:** max 3 on screen; created on Space press; move each frame; destroyed on wall hit or monster kill
- **Monsters:** spawned by G every 3s, max 12; move toward player each frame; destroyed by bolts (1 hit ghoul, 2 hits wraith)
- **Spawner health:** starts 3; decreases on bolt hit; destroyed at 0
- **Game state:** playing, paused, game over; changes on P press or health reaching 0
- **Timers:** passive health drain (0.5s), spawner cooldown (3s), monster contact damage cooldown (0.5s per monster)

## Stage 1: Window, grid rendering, and player movement
Build the 800x600 window with dark background. Render the tile grid (32x22, 25px tiles) from a level map string list. Draw walls as dark gray, floor as black, player as a colored square. Implement smooth player movement with arrow keys and WASD in 8 directions. Player cannot walk through walls or locked doors. Track player position as float coordinates. Draw the status bar showing health, score, level, keys, potions. Use root.after() for the game loop at ~60fps.

## Stage 2: Items, doors, and level progression
Add item rendering and pickup: food (green, +100 health), treasure (gold, +100 score), keys (yellow, increment key count), bomb potions (purple). Implement locked doors: when player has keys and moves into D tile, consume one key and remove door. Add exit tile (X): reaching it loads next level. Write 3 level maps as string lists. After last level, loop to level 1 with a speed multiplier. Track keys and potions in status bar.

## Stage 3: Monsters, spawners, and combat
Add monster spawner tiles (G) that create monsters every 3 seconds, max 12 per level. Implement two monster types: ghouls (slow, 1 HP) and wraiths (fast, 2 HP). Monsters pathfind toward player, sliding along walls when blocked. Add passive health drain (1 per 0.5s) and contact damage (10 per 0.5s per monster). Implement fire bolts: Space throws in facing direction, max 3 active, destroyed on wall or monster hit. Bolt kills monster: +10 score. Spawner takes 3 hits, gives +50 score. Implement bomb potion: E key destroys all monsters on screen with points.

## Stage 4: Game states, polish, and audio
Add pause (P key) that freezes game loop. Add game over screen when health reaches 0, showing "GAME OVER" and "Press Enter to play again"; Enter restarts from level 1 keeping high score. Add warning message in status bar when health < 200. Implement sound effects using winsound or simple beep generation for: bolt fire, monster death, item pickup, door open, bomb explosion. Add background music loop if possible with standard library. Style everything dark and atmospheric: dark grays, muted colors, glowing effects for items. Organize hero state into a dict/object for future extensibility.

## Checklist
1. Window is 800x600 pixels with 800x550 game field and 50px status bar
2. Grid is 32x22 tiles, each 25x25 pixels
3. At least 3 level maps defined as string lists with all specified tile types
4. Every level is completable (exit reachable, all locked doors have accessible keys)
5. Player moves smoothly with arrow keys and WASD in 8 directions
6. Player cannot walk through walls or locked doors
7. Player faces last movement direction
8. Space throws fire bolt in facing direction, max 3 on screen
9. Bolts stop at walls
10. Player starts with 1000 health
11. Health decreases by 1 every 0.5 seconds passively
12. Health decreases by 10 on monster contact (max once per 0.5s per monster)
13. Food gives 100 health
14. Treasure gives 100 points
15. Keys are collected and shown in status bar
16. Walking into locked door with key uses key and removes door
17. Bomb potion collected with B tile, used with E key to destroy all monsters
18. Game over when health reaches 0
19. Spawners create monsters every 3 seconds, max 12 monsters on screen
20. Spawners take 3 bolt hits to destroy, give 50 points
21. Monsters walk toward player, cannot pass walls, slide along walls when blocked
22. Bolt destroys monster for 10 points
23. Two monster types: slow ghouls (1 bolt) and fast wraiths (2 bolts)
24. Later levels have more wraiths
25. Status bar shows health, score, level, keys, bomb potions, high score
26. Warning message shown when health below 200
27. Game over shows message and Enter restarts from level 1, high score persists
28. P pauses and unpauses
29. Game loop uses root.after(), no while loops or time.sleep
30. Hero state organized in object/dict, controls read from table
31. Dark atmospheric visual style
32. Sound effects and background music play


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
Dark dungeon atmosphere with muted stone tones and glowing accent colors for interactive elements, creating a claustrophobic but readable top-down view.

## Palette
- void: #0a0a0f: background floor, empty space
- stone: #2a2a35: wall tiles, structural elements
- stone_light: #3d3d4a: wall highlights, edges
- hero: #4488ff: player body
- hero_glow: #66aaff: player highlight/shine
- ghoul: #8b4513: slow monster body
- wraith: #9933cc: fast monster body
- fire: #ff6600: fire bolts, flame effects
- fire_core: #ffaa00: bolt center glow
- gold: #ffcc00: treasure, keys, score text
- green: #44cc44: food items
- purple: #cc44ff: bomb potions
- red: #ff3333: health warning, damage flash
- text: #cccccc: status bar text, UI
- spawner: #ff4444: monster spawner glow

## How each thing is drawn
**Wall tile:** Dark gray rectangle (stone) with lighter edge lines (stone_light) on top and left sides for depth, 25x25px.

**Floor:** Void color fill, no decoration.

**Player:** Hero blue circle 20px diameter, hero_glow highlight oval on top-left quarter, small white dot for eye direction indicator.

**Ghoul:** Brown circle 16px, darker brown outline, two red dot eyes, slight wobble animation.

**Wraith:** Purple circle 16px, lighter purple glow ring around it, two white dot eyes, appears more ethereal.

**Fire bolt:** Fire orange circle 8px with fire_core yellow center 4px, short trail of 3 fading circles behind it.

**Food:** Green circle 12px with darker green outline, small shine highlight.

**Treasure:** Gold circle 12px with sparkle dots around it, brighter center.

**Key:** Gold small rectangle 8x12px with rounded top, shine line.

**Bomb potion:** Purple circle 12px with lighter purple swirl pattern inside.

**Spawner:** Red pulsing circle 20px, darker red center, animated pulse rings outward.

**Locked door:** Stone colored rectangle with gold keyhole shape in center, slightly recessed look.

**Exit:** Void black circle with subtle purple glow ring, appears as portal.

**Status bar:** Dark rectangle background, text in text color, health bar as red/green gradient rectangle.

**Explosion:** Layered circles: dark red outer ring, orange middle, yellow-white core, expanding and fading.

## Sounds
```python
SOUNDS = {
    "shoot": [("sweep", 800, 400, 0.08), ("volume", 0.4)],
    "hit": [("noise", 0.1, "mid"), ("volume", 0.5)],
    "pickup": [("sweep", 400, 800, 0.1), ("volume", 0.5)],
    "door": [("sweep", 200, 600, 0.15), ("volume", 0.5)],
    "monster_die": [("sweep", 300, 100, 0.12), ("volume", 0.5)],
    "bomb": [("noise", 0.3, "low"), ("sweep", 100, 50, 0.2), ("volume", 0.6)],
    "hurt": [("sweep", 200, 100, 0.1), ("volume", 0.4)],
    "gameover": [("notes", "C4 A3 F3 D3 - C3", 0.2), ("volume", 0.6)],
    "music": [("notes", "C4 E4 G4 C5 G4 E4 C4 - E4 G4 C5 G5 C5 G5 E4 C4 -", 0.25), ("volume", 0.35)],
}
```

- **shoot:** every time player fires a bolt
- **hit:** when bolt hits a monster or spawner
- **pickup:** when collecting food, treasure, key, or bomb potion
- **door:** when unlocking a door
- **monster_die:** when a monster is destroyed
- **bomb:** when bomb potion explodes
- **hurt:** when player takes contact damage from monster
- **gameover:** when health reaches 0
- **music:** loops continuously during gameplay

Sound toggle: **M key** mutes/unmutes all sounds.

## Look sample
```python
import tkinter as tk
import random

# Palette
VOID = "#0a0a0f"
STONE = "#2a2a35"
STONE_LIGHT = "#3d3d4a"
HERO = "#4488ff"
HERO_GLOW = "#66aaff"
GHOUL = "#8b4513"
WRAITH = "#9933cc"
FIRE = "#ff6600"
FIRE_CORE = "#ffaa00"
GOLD = "#ffcc00"
GREEN = "#44cc44"
PURPLE = "#cc44ff"
RED = "#ff3333"
TEXT = "#cccccc"
SPAWNER = "#ff4444"

TILE = 25
COLS, ROWS = 32, 22
FIELD_W, FIELD_H = COLS * TILE, ROWS * TILE
BAR_H = 50
WIN_W, WIN_H = FIELD_W, FIELD_H + BAR_H

def draw_wall(canvas, x, y):
    """Draw a wall tile at pixel position"""
    canvas.create_rectangle(x, y, x+TILE, y+TILE, fill=STONE, outline="")
    canvas.create_rectangle(x, y, x+TILE, y+2, fill=STONE_LIGHT, outline="")
    canvas.create_rectangle(x, y, x+2, y+TILE, fill=STONE_LIGHT, outline="")

def draw_floor(canvas, x, y):
    """Draw floor tile"""
    canvas.create_rectangle(x, y, x+TILE, y+TILE, fill=VOID, outline="")

def draw_player(canvas, cx, cy):
    """Draw player at center position"""
    r = 10
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=HERO, outline=STONE_LIGHT, width=2)
    canvas.create_oval(cx-r+3, cy-r+3, cx+2, cy+2, fill=HERO_GLOW, outline="")
    canvas.create_oval(cx+3, cy-2, cx+7, cy+2, fill="white", outline="")

def draw_ghoul(canvas, cx, cy):
    """Draw ghoul monster"""
    r = 8
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=GHOUL, outline="#5a2d0c", width=2)
    canvas.create_oval(cx-4, cy-3, cx-1, cy, fill=RED, outline="")
    canvas.create_oval(cx+1, cy-3, cx+4, cy, fill=RED, outline="")

def draw_wraith(canvas, cx, cy):
    """Draw wraith monster"""
    r = 8
    canvas.create_oval(cx-r-2, cy-r-2, cx+r+2, cy+r+2, fill="#bb66dd", outline="")
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=WRAITH, outline="#6622aa", width=2)
    canvas.create_oval(cx-3, cy-2, cx, cy+1, fill="white", outline="")
    canvas.create_oval(cx+1, cy-2, cx+4, cy+1, fill="white", outline="")

def draw_fire_bolt(canvas, cx, cy):
    """Draw fire bolt projectile"""
    canvas.create_oval(cx-4, cy-4, cx+4, cy+4, fill=FIRE, outline="")
    canvas.create_oval(cx-2, cy-2, cx+2, cy+2, fill=FIRE_CORE, outline="")
    for i, alpha in enumerate([0.6, 0.4, 0.2]):
        r = 3 - i
        ox = cx - 8 - i*6
        canvas.create_oval(ox-r, cy-r, ox+r, cy+r, fill=FIRE, outline="", stipple="gray50")

def draw_food(canvas, cx, cy):
    """Draw food item"""
    r = 6
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=GREEN, outline="#228822", width=2)
    canvas.create_oval(cx-2, cy-3, cx+1, cy, fill="#88ff88", outline="")

def draw_treasure(canvas, cx, cy):
    """Draw treasure"""
    r = 6
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=GOLD, outline="#cc9900", width=2)
    for dx, dy in [(-8,-8),(8,-8),(-8,8),(8,8)]:
        canvas.create_oval(cx+dx-1, cy+dy-1, cx+dx+1, cy+dy+1, fill=GOLD, outline="")

def draw_key(canvas, cx, cy):
    """Draw key item"""
    canvas.create_rectangle(cx-4, cy-6, cx+4, cy+6, fill=GOLD, outline="#cc9900", width=1)
    canvas.create_oval(cx-3, cy-8, cx+3, cy-2, fill=GOLD, outline="#cc9900", width=1)
    canvas.create_line(cx-2, cy-4, cx+2, cy-4, fill="#ffee88", width=1)

def draw_bomb_potion(canvas, cx, cy):
    """Draw bomb potion"""
    r = 6
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=PURPLE, outline="#9933cc", width=2)
    canvas.create_arc(cx-4, cy-4, cx+4, cy+4, start=0, extent=180, fill="#ee88ff", outline="")

def draw_spawner(canvas, cx, cy):
    """Draw monster spawner"""
    r = 10
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=SPAWNER, outline="#cc2222", width=2)
    canvas.create_oval(cx-5, cy-5, cx+5, cy+5, fill="#881111", outline="")
    canvas.create_oval(cx-r-4, cy-r-4, cx+r+4, cy+r+4, outline=SPAWNER, width=1)

def draw_locked_door(canvas, cx, cy):
    """Draw locked door"""
    canvas.create_rectangle(cx-10, cy-12, cx+10, cy+12, fill=STONE, outline=GOLD, width=2)
    canvas.create_oval(cx-4, cy-4, cx+4, cy+4, fill=GOLD, outline="")
    canvas.create_rectangle(cx-1, cy-8, cx+1, cy+8, fill="#664400", outline="")

def draw_exit(canvas, cx, cy):
    """Draw exit portal"""
    r = 10
    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill="#1a0a2a", outline=PURPLE, width=3)
    canvas.create_oval(cx-r+3, cy-r+3, cx+r-3, cy+r-3, fill="#2a1a3a", outline="#6633aa", width=1)
    canvas.create_oval(cx-3, cy-3, cx+3, cy+3, fill="#4422aa", outline="")

def draw_status_bar(canvas, y_base):
    """Draw status bar"""
    canvas.create_rectangle(0, y_base, WIN_W, y_base+BAR_H, fill="#1a1a22", outline="")
    canvas.create_line(0, y_base, WIN_W, y_base, fill=STONE_LIGHT, width=2)
    
    font = ("DejaVu Sans Mono", 12, "bold")
    # Health bar
    canvas.create_rectangle(10, y_base+10, 210, y_base+25, fill="#330000", outline=RED)
    canvas.create_rectangle(10, y_base+10, 160, y_base+25, fill="#00aa00", outline="")
    canvas.create_text(110, y_base+17, text="HP: 800/1000", fill=TEXT, font=font)
    
    canvas.create_text(280, y_base+17, text="Score: 1250", fill=GOLD, font=font)
    canvas.create_text(420, y_base+17, text="Level: 2", fill=TEXT, font=font)
    canvas.create_text(520, y_base+17, text="Keys: 2", fill=GOLD, font=font)
    canvas.create_text(600, y_base+17, text="Bombs: 1", fill=PURPLE, font=font)
    canvas.create_text(720, y_base+17, text="Best: 5000", fill=TEXT, font=font)
    
    # Warning
    canvas.create_text(400, y_base+40, text="⚠ Hero needs food!", fill=RED, font=("DejaVu Sans Mono", 10, "bold"))

def draw_explosion(canvas, cx, cy, stage=0):
    """Draw explosion effect"""
    sizes = [20, 14, 8]
    colors = ["#440000", FIRE, FIRE_CORE]
    for i, (s, c) in enumerate(zip(sizes, colors)):
        if i <= stage:
            canvas.create_oval(cx-s, cy-s, cx+s, cy+s, fill=c, outline="")

def render_game():
    root = tk.Tk()
    root.title("Crypt Runner")
    root.resizable(False, False)
    
    canvas = tk.Canvas(root, width=WIN_W, height=WIN_H, bg=VOID, highlightthickness=0)
    canvas.pack()
    
    # Sample level layout
    level = [
        "##############################",
        "#P....F.....#....K.#..........#",
        "#.####.###..#..#####..######..#",
        "#.#..........#......#.#....T#.#",
        "#.#.####.#####.####.#.#.##.#.#",
        "#...#..G.#.....#..#...#.#..#.#",
        "###.#.##.#.#####.#####.#.##.#.#",
        "#...#.#..#.....#.....#.#..#...#",
        "#.###.#.###.###.#####.#.###.###",
        "#.#...#.....#.#.....#.#...#...#",
        "#.#.#######.#.#####.#.#####.###",
        "#.#.........#.....#.#.........#",
        "#.###########.###.#.###########",
        "#.....B.......#.#.#.....G.......#",
        "#.###.#######.#.#.#####.#######",
        "#.#...#.....#...#.....#...#...#",
        "#.#.###.###.#########.###.#.#.#",
        "#.#.....#.#.#.......#...#...#.#",
        "#.#####.#.#.#.#####.###.#####.#",
        "#.......#...#.#...#...#.......#",
        "#.#######.###.#.#.###.#######.#",
        "###########################X####",
    ]
    
    # Draw tiles
    for row_idx, row in enumerate(level):
        for col_idx, char in enumerate(row):
            x = col_idx * TILE
            y = row_idx * TILE
            cx, cy = x + TILE//2, y + TILE//2
            
            if char == '#':
                draw_wall(canvas, x, y)
            elif char == 'X':
                draw_exit(canvas, cx, cy)
            elif char == 'D':
                draw_locked_door(canvas, cx, cy)
            elif char == 'G':
                draw_spawner(canvas, cx, cy)
            elif char == 'F':
                draw_food(canvas, cx, cy)
            elif char == 'T':
                draw_treasure(canvas, cx, cy)
            elif char == 'K':
                draw_key(canvas, cx, cy)
            elif char == 'B':
                draw_bomb_potion(canvas, cx, cy)
    
    # Draw entities
    draw_player(canvas, 12, 37)  # Player at P position
    
    # Draw some monsters
    draw_ghoul(canvas, 162, 137)
    draw_ghoul(canvas, 312, 212)
    draw_wraith(canvas, 462, 287)
    draw_wraith(canvas, 612, 162)
    
    # Draw fire bolts
    draw_fire_bolt(canvas, 200, 162)
    draw_fire_bolt(canvas, 350, 287)
    
    # Draw explosion
    draw_explosion(canvas, 500, 200, stage=2)
    
    # Draw status bar
    draw_status_bar(canvas, FIELD_H)
    
    root.mainloop()

if __name__ == "__main__":
    render_game()
```
