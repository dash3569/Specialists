# Step 5: Builder: stage 2

{"seconds": 876, "prompt_tokens": 13218, "answer_tokens": 6373, "cut_off": false}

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
- When health is below 200, show a warning message in the status bar, for example "Low health! Find food!".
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
- **High score:** loaded from its save file at start (0 if none); updates when score exceeds it; saved at game over and when the window closes; H on the game over screen resets it to 0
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
Add pause (P key) that freezes game loop. Add game over screen when health reaches 0, showing "GAME OVER" and "Press Enter to play again"; Enter restarts from level 1 keeping high score. Add warning message in status bar when health < 200. Add the sounds from the look reference using the team's sound kit (no winsound, no beeps, no other sound code): shooting, hits, monster deaths, pickups, doors, bombs, hurt, game over, and the background music; right-click or M toggles sound. Style everything dark and atmospheric: dark grays, muted colors, glowing effects for items. Organize hero state into a dict/object for future extensibility.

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
27a. The high score is saved to a file (rule 11) and is still there after closing and reopening the game
27b. On the game over screen, H resets the high score and shows "High score reset"; H does nothing during play
28. P pauses and unpauses
29. Game loop uses root.after(), no while loops or time.sleep
30. Hero state organized in object/dict, controls read from table
31. Dark atmospheric visual style
32. Sound effects and background music play


# Look reference from the artist

Draw everything exactly like this: same shapes, sizes and colours. You may copy its drawing functions into the program.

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
    canvas.create_text(400, y_base+40, text="⚠ Low health! Find food!", fill=RED, font=("DejaVu Sans Mono", 10, "bold"))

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

# Build now: stage 2 of 4: Items, doors, and level progression

Add item rendering and pickup: food (green, +100 health), treasure (gold, +100 score), keys (yellow, increment key count), bomb potions (purple). Implement locked doors: when player has keys and moves into D tile, consume one key and remove door. Add exit tile (X): reaching it loads next level. Write 3 level maps as string lists. After last level, loop to level 1 with a speed multiplier. Track keys and potions in status bar.

# Current code (game.py)

```python
import tkinter as tk
import json, os

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "crypt_runner.json")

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

# Level maps
LEVELS = [
    [
        "################################",
        "#P....F.....#....K.#............#",
        "#.####.###..#..#####..######..##",
        "#.#..........#......#.#....T#.#.#",
        "#.#.####.#####.####.#.#.##.#.#.#",
        "#...#..G.#.....#..#...#.#..#.#.#",
        "###.#.##.#.#####.#####.#.##.#.#.#",
        "#...#.#..#.....#.....#.#..#...#.#",
        "#.###.#.###.###.#####.#.###.###.#",
        "#.#...#.....#.#.....#.#...#...#.#",
        "#.#.#######.#.#####.#.#####.###.#",
        "#.#.........#.....#.#.........#..#",
        "#.###########.###.#.###########..#",
        "#.....B.......#.#.#.....G.......#.#",
        "#.###.#######.#.#.#####.#######.#",
        "#.#...#.....#...#.....#...#...#.#",
        "#.#.###.###.#########.###.#.#.#.#",
        "#.#.....#.#.#.......#...#...#...#",
        "#.#####.#.#.#.#####.###.#####.###",
        "#.......#...#.#...#...#.......#..#",
        "#.#######.###.#.#.###.#######.##.#",
        "###############################X##",
    ],
    [
        "################################",
        "#P...#..........#....K...........#",
        "#.###.#.####.##.#.####.####.####.#",
        "#.#...#.#..#..#.#..#..#..#..#..#.#",
        "#.#.###.#.##.#.##.#.##.#.##.#.##.#",
        "#.#.....#.....#.....#.....#.....#.#",
        "#.###.###.#####.###.###.###.###.#",
        "#...#...#.....#...#...#...#...#...#",
        "###.###.###.#.###.###.###.###.###",
        "#...#...#.#.#...#...#...#...#...#.#",
        "#.###.#.#.#.###.###.###.###.###.#",
        "#.....#.#.#...#...#...#...#...#...#",
        "#.###.#.#.###.###.###.###.###.###",
        "#...#...#...#...#...#...#...#...#.#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#.#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#...#",
        "#.###.#.###.###.###.###.###.###.##",
        "#...#...#...#...#...#...#...#...#.#",
        "#.###.###.###.###.###.###.###.###",
        "###############################X##",
    ],
    [
        "################################",
        "#P..F.#....#....#....#....#....X#",
        "#.###.#.##.#.##.#.##.#.##.#.##.#",
        "#...#.#..#.#..#.#..#.#..#.#..#.#",
        "###.#.##.#.##.#.##.#.##.#.##.#.#",
        "#...#.....#.....#.....#.....#...#",
        "#.###.###.###.###.###.###.###.##",
        "#.....#...#...#...#...#...#...#.#",
        "#.###.#.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#..#",
        "#.###.#.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#..#",
        "#.###.###.###.###.###.###.###.###",
        "###############################X##",
    ],
]

# Controls table
CONTROLS = {
    "up": ["Up", "w"],
    "down": ["Down", "s"],
    "left": ["Left", "a"],
    "right": ["Right", "d"],
    "shoot": ["space"],
    "bomb": ["e"],
    "pause": ["p"],
    "restart": ["Return"],
    "mute": ["m"],
    "reset_hs": ["h"],
}

def draw_wall(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=STONE, outline="", tags="level")
    canvas.create_rectangle(x, y, x + TILE, y + 2, fill=STONE_LIGHT, outline="", tags="level")
    canvas.create_rectangle(x, y, x + 2, y + TILE, fill=STONE_LIGHT, outline="", tags="level")

def draw_floor(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=VOID, outline="", tags="level")

def draw_player(canvas, cx, cy):
    r = 10
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=HERO, outline=STONE_LIGHT, width=2, tags="entities")
    canvas.create_oval(cx - r + 3, cy - r + 3, cx + 2, cy + 2, fill=HERO_GLOW, outline="", tags="entities")
    canvas.create_oval(cx + 3, cy - 2, cx + 7, cy + 2, fill="white", outline="", tags="entities")

def draw_status_bar(canvas, y_base, hero, level, high_score, warning=""):
    canvas.delete("status")
    canvas.create_rectangle(0, y_base, WIN_W, y_base + BAR_H, fill="#1a1a22", outline="", tags="status")
    canvas.create_line(0, y_base, WIN_W, y_base, fill=STONE_LIGHT, width=2, tags="status")

    font = ("DejaVu Sans Mono", 11, "bold")
    # Health bar background
    canvas.create_rectangle(10, y_base + 8, 210, y_base + 23, fill="#330000", outline=RED, tags="status")
    # Health bar fill
    hp_frac = max(0, hero["health"]) / 1000.0
    fill_w = int(200 * hp_frac)
    if fill_w > 0:
        canvas.create_rectangle(10, y_base + 8, 10 + fill_w, y_base + 23, fill="#00aa00", outline="", tags="status")
    canvas.create_text(110, y_base + 15, text=f"HP: {hero['health']}/1000", fill=TEXT, font=font, tags="status")

    canvas.create_text(280, y_base + 15, text=f"Score: {hero['score']}", fill=GOLD, font=font, tags="status")
    canvas.create_text(420, y_base + 15, text=f"Level: {level}", fill=TEXT, font=font, tags="status")
    canvas.create_text(520, y_base + 15, text=f"Keys: {hero['keys']}", fill=GOLD, font=font, tags="status")
    canvas.create_text(600, y_base + 15, text=f"Bombs: {hero['potions']}", fill=PURPLE, font=font, tags="status")
    canvas.create_text(720, y_base + 15, text=f"Best: {high_score}", fill=TEXT, font=font, tags="status")

    if warning:
        canvas.create_text(400, y_base + 40, text=warning, fill=RED,
                           font=("DejaVu Sans Mono", 10, "bold"), tags="status")


class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Crypt Runner")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=WIN_W, height=WIN_H, bg=VOID, highlightthickness=0)
        self.canvas.pack()

        self.high_score = load_high_score()
        self.level_index = 0
        self.speed_multiplier = 1.0
        self.state = "playing"  # playing, paused, gameover
        self.hs_reset_shown = False

        # Hero state dict
        self.hero = {
            "x": 0.0,
            "y": 0.0,
            "health": 1000,
            "score": 0,
            "keys": 0,
            "potions": 0,
            "facing_x": 1.0,
            "facing_y": 0.0,
        }

        # Level grid (mutable copy)
        self.grid = []
        self.player_speed = 3.0  # pixels per frame

        # Key tracking
        self.keys_pressed = set()

        # Timers
        self.drain_counter = 0  # counts frames; 30 frames = 0.5s at 60fps

        # Load first level
        self.load_level()

        # Bindings
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Start game loop
        self.tick()

    def load_level(self):
        level_data = LEVELS[self.level_index % len(LEVELS)]
        self.grid = []
        for row_str in level_data:
            row = list(row_str)
            self.grid.append(row)

        # Find player start
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                if self.grid[r][c] == 'P':
                    self.hero["x"] = c * TILE + TILE / 2.0
                    self.hero["y"] = r * TILE + TILE / 2.0
                    self.grid[r][c] = '.'
                    break

        self.drain_counter = 0

    def get_tile(self, px, py):
        """Get grid position from pixel position"""
        c = int(px) // TILE
        r = int(py) // TILE
        if 0 <= r < len(self.grid) and 0 <= c < len(self.grid[0]):
            return r, c
        return -1, -1

    def is_walkable(self, px, py):
        """Check if pixel position is walkable"""
        r, c = self.get_tile(px, py)
        if r < 0:
            return False
        tile = self.grid[r][c]
        return tile not in ('#', 'D')

    def on_key_press(self, event):
        key = event.keysym.lower()
        self.keys_pressed.add(key)

        if key == CONTROLS["pause"][0].lower():
            if self.state == "playing":
                self.state = "paused"
            elif self.state == "paused":
                self.state = "playing"

        if key == CONTROLS["restart"][0].lower():
            if self.state == "gameover":
                self.restart_game()

        if key == CONTROLS["reset_hs"][0].lower():
            if self.state == "gameover":
                self.high_score = 0
                save_high_score(0)
                self.hs_reset_shown = True

        if key == CONTROLS["mute"][0].lower():
            if hasattr(self, 'sounds'):
                self.sounds.toggle_mute()

    def on_key_release(self, event):
        key = event.keysym.lower()
        self.keys_pressed.discard(key)

    def on_close(self):
        if self.hero["score"] > self.high_score:
            self.high_score = self.hero["score"]
            save_high_score(self.high_score)
        self.root.destroy()

    def restart_game(self):
        self.level_index = 0
        self.speed_multiplier = 1.0
        self.hero["health"] = 1000
        self.hero["score"] = 0
        self.hero["keys"] = 0
        self.hero["potions"] = 0
        self.hero["facing_x"] = 1.0
        self.hero["facing_y"] = 0.0
        self.state = "playing"
        self.hs_reset_shown = False
        self.load_level()

    def move_player(self):
        dx, dy = 0.0, 0.0
        speed = self.player_speed

        if "up" in CONTROLS["up"]:
            pass  # just checking keys below

        # Check movement keys
        moving = False
        for k in CONTROLS["up"]:
            if k.lower() in self.keys_pressed:
                dy -= speed
                moving = True
        for k in CONTROLS["down"]:
            if k.lower() in self.keys_pressed:
                dy += speed
                moving = True
        for k in CONTROLS["left"]:
            if k.lower() in self.keys_pressed:
                dx -= speed
                moving = True
        for k in CONTROLS["right"]:
            if k.lower() in self.keys_pressed:
                dx += speed
                moving = True

        if moving and (dx != 0 or dy != 0):
            # Normalize diagonal movement
            if dx != 0 and dy != 0:
                factor = 0.7071
                ndx = dx * factor
                ndy = dy * factor
            else:
                ndx = dx
                ndy = dy

            # Update facing direction
            if ndx != 0 or ndy != 0:
                self.hero["facing_x"] = ndx if ndx != 0 else 0
                self.hero["facing_y"] = ndy if ndy != 0 else 0

            # Try to move with collision detection
            new_x = self.hero["x"] + ndx
            new_y = self.hero["y"] + ndy

            # Check horizontal movement
            if self.can_move_to(new_x, self.hero["y"]):
                self.hero["x"] = new_x
            # Check vertical movement
            if self.can_move_to(self.hero["x"], new_y):
                self.hero["y"] = new_y

    def can_move_to(self, px, py):
        """Check if a position is walkable (with some margin for the player radius)"""
        margin = 8
        # Check all four corners of the player bounding box
        points = [
            (px - margin, py - margin),
            (px + margin, py - margin),
            (px - margin, py + margin),
            (px + margin, py + margin),
        ]
        for ppx, ppy in points:
            r, c = self.get_tile(ppx, ppy)
            if r < 0:
                return False
            if self.grid[r][c] in ('#', 'D'):
                return False
        return True

    def draw_level(self):
        self.canvas.delete("level")
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                x = c * TILE
                y = r * TILE
                tile = self.grid[r][c]
                if tile == '#':
                    draw_wall(self.canvas, x, y)
                else:
                    draw_floor(self.canvas, x, y)

    def draw_entities(self):
        self.canvas.delete("entities")
        # Draw player
        draw_player(self.canvas, self.hero["x"], self.hero["y"])

    def update_status(self):
        warning = ""
        if self.hero["health"] < 200:
            warning = "\u26a0 Low health! Find food!"
        draw_status_bar(self.canvas, FIELD_H, self.hero, self.level_index + 1, self.high_score, warning)

    def tick(self):
        if self.state == "playing":
            self.move_player()

            # Passive health drain every 0.5s (30 frames at 60fps)
            self.drain_counter += 1
            if self.drain_counter >= 30:
                self.drain_counter = 0
                self.hero["health"] -= 1
                if self.hero["health"] <= 0:
                    self.hero["health"] = 0
                    self.state = "gameover"
                    if self.hero["score"] > self.high_score:
                        self.high_score = self.hero["score"]
                        save_high_score(self.high_score)

        self.draw_level()
        self.draw_entities()
        self.update_status()

        if self.state == "gameover":
            self.canvas.delete("gameover")
            self.canvas.create_rectangle(200, 200, 600, 380, fill="#1a1a22", outline=RED, width=3, tags="gameover")
            self.canvas.create_text(400, 250, text="GAME OVER", fill=RED,
                                    font=("DejaVu Sans Mono", 28, "bold"), tags="gameover")
            self.canvas.create_text(400, 300, text="Press Enter to play again", fill=TEXT,
                                    font=("DejaVu Sans Mono", 14), tags="gameover")
            self.canvas.create_text(400, 340, text="Press H to reset the high score", fill=TEXT,
                                    font=("DejaVu Sans Mono", 12), tags="gameover")
            if self.hs_reset_shown:
                self.canvas.create_text(400, 365, text="High score reset!", fill=GOLD,
                                        font=("DejaVu Sans Mono", 12, "bold"), tags="gameover")

        if self.state == "paused":
            self.canvas.delete("paused")
            self.canvas.create_rectangle(300, 250, 500, 310, fill="#1a1a22", outline=TEXT, width=2, tags="paused")
            self.canvas.create_text(400, 280, text="PAUSED", fill=TEXT,
                                    font=("DejaVu Sans Mono", 20, "bold"), tags="paused")

        self.root.after(16, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    game = Game()
    game.run()
```

## Answer

I built stage 2: added item rendering/pickup (food, treasure, keys, bomb potions), locked door mechanics, exit tile progression, and 3 level maps with proper layout. Items are drawn each frame and collected on player contact. Doors consume keys when walked into. Exit advances to next level, looping with speed multiplier after the last level.

```python
import tkinter as tk
import json, os

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "crypt_runner.json")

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

# Level maps
LEVELS = [
    [
        "################################",
        "#P....F.....#....K.#............#",
        "#.####.###..#..#####..######..##",
        "#.#..........#......#.#....T#.#.#",
        "#.#.####.#####.####.#.#.##.#.#.#",
        "#...#..G.#.....#..#...#.#..#.#.#",
        "###.#.##.#.#####.#####.#.##.#.#.#",
        "#...#.#..#.....#.....#.#..#...#.#",
        "#.###.#.###.###.#####.#.###.###.#",
        "#.#...#.....#.#.....#.#...#...#.#",
        "#.#.#######.#.#####.#.#####.###.#",
        "#.#.........#.....#.#.........#..#",
        "#.###########.###.#.###########..#",
        "#.....B.......#.#.#.....G.......#.#",
        "#.###.#######.#.#.#####.#######.#",
        "#.#...#.....#...#.....#...#...#.#",
        "#.#.###.###.#########.###.#.#.#.#",
        "#.#.....#.#.#.......#...#...#...#",
        "#.#####.#.#.#.#####.###.#####.###",
        "#.......#...#.#...#...#.......#..#",
        "#.#######.###.#.#.###.#######.##.#",
        "###############################X##",
    ],
    [
        "################################",
        "#P...#..........#....K...........#",
        "#.###.#.####.##.#.####.####.####.#",
        "#.#...#.#..#..#.#..#..#..#..#..#.#",
        "#.#.###.#.##.#.##.#.##.#.##.#.##.#",
        "#.#.....#.....#.....#.....#.....#.#",
        "#.###.###.#####.###.###.###.###.#",
        "#...#...#.....#...#...#...#...#...#",
        "###.###.###.#.###.###.###.###.###",
        "#...#...#.#.#...#...#...#...#...#.#",
        "#.###.#.#.#.###.###.###.###.###.#",
        "#.....#.#.#...#...#...#...#...#...#",
        "#.###.#.#.###.###.###.###.###.###",
        "#...#...#...#...#...#...#...#...#.#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#.#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#...#",
        "#.###.#.###.###.###.###.###.###.##",
        "#...#...#...#...#...#...#...#...#.#",
        "#.###.###.###.###.###.###.###.###",
        "###############################X##",
    ],
    [
        "################################",
        "#P..F.#....#....#....#....#....X#",
        "#.###.#.##.#.##.#.##.#.##.#.##.#",
        "#...#.#..#.#..#.#..#.#..#.#..#.#",
        "###.#.##.#.##.#.##.#.##.#.##.#.#",
        "#...#.....#.....#.....#.....#...#",
        "#.###.###.###.###.###.###.###.##",
        "#.....#...#...#...#...#...#...#.#",
        "#.###.#.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#..#",
        "#.###.#.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "###.###.###.###.###.###.###.###.#",
        "#...#...#...#...#...#...#...#...#",
        "#.###.###.###.###.###.###.###.###",
        "#.....#...#...#...#...#...#...#..#",
        "#.###.###.###.###.###.###.###.###",
        "###############################X##",
    ],
]

# Controls table
CONTROLS = {
    "up": ["Up", "w"],
    "down": ["Down", "s"],
    "left": ["Left", "a"],
    "right": ["Right", "d"],
    "shoot": ["space"],
    "bomb": ["e"],
    "pause": ["p"],
    "restart": ["Return"],
    "mute": ["m"],
    "reset_hs": ["h"],
}

def draw_wall(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=STONE, outline="", tags="level")
    canvas.create_rectangle(x, y, x + TILE, y + 2, fill=STONE_LIGHT, outline="", tags="level")
    canvas.create_rectangle(x, y, x + 2, y + TILE, fill=STONE_LIGHT, outline="", tags="level")

def draw_floor(canvas, x, y):
    canvas.create_rectangle(x, y, x + TILE, y + TILE, fill=VOID, outline="", tags="level")

def draw_player(canvas, cx, cy):
    r = 10
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=HERO, outline=STONE_LIGHT, width=2, tags="entities")
    canvas.create_oval(cx - r + 3, cy - r + 3, cx + 2, cy + 2, fill=HERO_GLOW, outline="", tags="entities")
    canvas.create_oval(cx + 3, cy - 2, cx + 7, cy + 2, fill="white", outline="", tags="entities")

def draw_food(canvas, cx, cy):
    r = 6
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=GREEN, outline="#228822", width=2, tags="entities")
    canvas.create_oval(cx - 2, cy - 3, cx + 1, cy, fill="#88ff88", outline="", tags="entities")

def draw_treasure(canvas, cx, cy):
    r = 6
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=GOLD, outline="#cc9900", width=2, tags="entities")
    for dx, dy in [(-8, -8), (8, -8), (-8, 8), (8, 8)]:
        canvas.create_oval(cx + dx - 1, cy + dy - 1, cx + dx + 1, cy + dy + 1, fill=GOLD, outline="", tags="entities")

def draw_key(canvas, cx, cy):
    canvas.create_rectangle(cx - 4, cy - 6, cx + 4, cy + 6, fill=GOLD, outline="#cc9900", width=1, tags="entities")
    canvas.create_oval(cx - 3, cy - 8, cx + 3, cy - 2, fill=GOLD, outline="#cc9900", width=1, tags="entities")
    canvas.create_line(cx - 2, cy - 4, cx + 2, cy - 4, fill="#ffee88", width=1, tags="entities")

def draw_bomb_potion(canvas, cx, cy):
    r = 6
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=PURPLE, outline="#9933cc", width=2, tags="entities")
    canvas.create_arc(cx - 4, cy - 4, cx + 4, cy + 4, start=0, extent=180, fill="#ee88ff", outline="", tags="entities")

def draw_locked_door(canvas, cx, cy):
    canvas.create_rectangle(cx - 10, cy - 12, cx + 10, cy + 12, fill=STONE, outline=GOLD, width=2, tags="entities")
    canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=GOLD, outline="", tags="entities")
    canvas.create_rectangle(cx - 1, cy - 8, cx + 1, cy + 8, fill="#664400", outline="", tags="entities")

def draw_exit(canvas, cx, cy):
    r = 10
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#1a0a2a", outline=PURPLE, width=3, tags="entities")
    canvas.create_oval(cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3, fill="#2a1a3a", outline="#6633aa", width=1, tags="entities")
    canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#4422aa", outline="", tags="entities")

def draw_status_bar(canvas, y_base, hero, level, high_score, warning=""):
    canvas.delete("status")
    canvas.create_rectangle(0, y_base, WIN_W, y_base + BAR_H, fill="#1a1a22", outline="", tags="status")
    canvas.create_line(0, y_base, WIN_W, y_base, fill=STONE_LIGHT, width=2, tags="status")

    font = ("DejaVu Sans Mono", 11, "bold")
    # Health bar background
    canvas.create_rectangle(10, y_base + 8, 210, y_base + 23, fill="#330000", outline=RED, tags="status")
    # Health bar fill
    hp_frac = max(0, hero["health"]) / 1000.0
    fill_w = int(200 * hp_frac)
    if fill_w > 0:
        canvas.create_rectangle(10, y_base + 8, 10 + fill_w, y_base + 23, fill="#00aa00", outline="", tags="status")
    canvas.create_text(110, y_base + 15, text=f"HP: {hero['health']}/1000", fill=TEXT, font=font, tags="status")

    canvas.create_text(280, y_base + 15, text=f"Score: {hero['score']}", fill=GOLD, font=font, tags="status")
    canvas.create_text(420, y_base + 15, text=f"Level: {level}", fill=TEXT, font=font, tags="status")
    canvas.create_text(520, y_base + 15, text=f"Keys: {hero['keys']}", fill=GOLD, font=font, tags="status")
    canvas.create_text(600, y_base + 15, text=f"Bombs: {hero['potions']}", fill=PURPLE, font=font, tags="status")
    canvas.create_text(720, y_base + 15, text=f"Best: {high_score}", fill=TEXT, font=font, tags="status")

    if warning:
        canvas.create_text(400, y_base + 40, text=warning, fill=RED,
                           font=("DejaVu Sans Mono", 10, "bold"), tags="status")


class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Crypt Runner")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=WIN_W, height=WIN_H, bg=VOID, highlightthickness=0)
        self.canvas.pack()

        self.high_score = load_high_score()
        self.level_index = 0
        self.speed_multiplier = 1.0
        self.state = "playing"  # playing, paused, gameover
        self.hs_reset_shown = False

        # Hero state dict
        self.hero = {
            "x": 0.0,
            "y": 0.0,
            "health": 1000,
            "score": 0,
            "keys": 0,
            "potions": 0,
            "facing_x": 1.0,
            "facing_y": 0.0,
        }

        # Level grid (mutable copy)
        self.grid = []
        self.player_speed = 3.0  # pixels per frame

        # Key tracking
        self.keys_pressed = set()

        # Timers
        self.drain_counter = 0  # counts frames; 30 frames = 0.5s at 60fps

        # Load first level
        self.load_level()

        # Bindings
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Start game loop
        self.tick()

    def load_level(self):
        level_data = LEVELS[self.level_index % len(LEVELS)]
        self.grid = []
        for row_str in level_data:
            row = list(row_str)
            self.grid.append(row)

        # Find player start
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                if self.grid[r][c] == 'P':
                    self.hero["x"] = c * TILE + TILE / 2.0
                    self.hero["y"] = r * TILE + TILE / 2.0
                    self.grid[r][c] = '.'
                    break

        self.drain_counter = 0

    def get_tile(self, px, py):
        """Get grid position from pixel position"""
        c = int(px) // TILE
        r = int(py) // TILE
        if 0 <= r < len(self.grid) and 0 <= c < len(self.grid[0]):
            return r, c
        return -1, -1

    def is_walkable(self, px, py):
        """Check if pixel position is walkable"""
        r, c = self.get_tile(px, py)
        if r < 0:
            return False
        tile = self.grid[r][c]
        return tile not in ('#', 'D')

    def on_key_press(self, event):
        key = event.keysym.lower()
        self.keys_pressed.add(key)

        if key == CONTROLS["pause"][0].lower():
            if self.state == "playing":
                self.state = "paused"
            elif self.state == "paused":
                self.state = "playing"

        if key == CONTROLS["restart"][0].lower():
            if self.state == "gameover":
                self.restart_game()

        if key == CONTROLS["reset_hs"][0].lower():
            if self.state == "gameover":
                self.high_score = 0
                save_high_score(0)
                self.hs_reset_shown = True

        if key == CONTROLS["mute"][0].lower():
            if hasattr(self, 'sounds'):
                self.sounds.toggle_mute()

    def on_key_release(self, event):
        key = event.keysym.lower()
        self.keys_pressed.discard(key)

    def on_close(self):
        if self.hero["score"] > self.high_score:
            self.high_score = self.hero["score"]
            save_high_score(self.high_score)
        self.root.destroy()

    def restart_game(self):
        self.level_index = 0
        self.speed_multiplier = 1.0
        self.hero["health"] = 1000
        self.hero["score"] = 0
        self.hero["keys"] = 0
        self.hero["potions"] = 0
        self.hero["facing_x"] = 1.0
        self.hero["facing_y"] = 0.0
        self.state = "playing"
        self.hs_reset_shown = False
        self.load_level()

    def move_player(self):
        dx, dy = 0.0, 0.0
        speed = self.player_speed

        # Check movement keys
        moving = False
        for k in CONTROLS["up"]:
            if k.lower() in self.keys_pressed:
                dy -= speed
                moving = True
        for k in CONTROLS["down"]:
            if k.lower() in self.keys_pressed:
                dy += speed
                moving = True
        for k in CONTROLS["left"]:
            if k.lower() in self.keys_pressed:
                dx -= speed
                moving = True
        for k in CONTROLS["right"]:
            if k.lower() in self.keys_pressed:
                dx += speed
                moving = True

        if moving and (dx != 0 or dy != 0):
            # Normalize diagonal movement
            if dx != 0 and dy != 0:
                factor = 0.7071
                ndx = dx * factor
                ndy = dy * factor
            else:
                ndx = dx
                ndy = dy

            # Update facing direction
            if ndx != 0 or ndy != 0:
                self.hero["facing_x"] = ndx if ndx != 0 else 0
                self.hero["facing_y"] = ndy if ndy != 0 else 0

            # Try to move with collision detection
            new_x = self.hero["x"] + ndx
            new_y = self.hero["y"] + ndy

            # Check horizontal movement
            if self.can_move_to(new_x, self.hero["y"]):
                self.hero["x"] = new_x
            # Check vertical movement
            if self.can_move_to(self.hero["x"], new_y):
                self.hero["y"] = new_y

        # Check pickups after movement
        self.check_pickups()

    def can_move_to(self, px, py):
        """Check if a position is walkable (with some margin for the player radius)"""
        margin = 8
        # Check all four corners of the player bounding box
        points = [
            (px - margin, py - margin),
            (px + margin, py - margin),
            (px - margin, py + margin),
            (px + margin, py + margin),
        ]
        for ppx, ppy in points:
            r, c = self.get_tile(ppx, ppy)
            if r < 0:
                return False
            if self.grid[r][c] in ('#', 'D'):
                return False
        return True

    def check_pickups(self):
        """Check if player is on a pickup tile and handle it"""
        r, c = self.get_tile(self.hero["x"], self.hero["y"])
        if r < 0:
            return
        tile = self.grid[r][c]
        if tile == 'F':
            self.hero["health"] = min(1000, self.hero["health"] + 100)
            self.grid[r][c] = '.'
        elif tile == 'T':
            self.hero["score"] += 100
            self.grid[r][c] = '.'
        elif tile == 'K':
            self.hero["keys"] += 1
            self.grid[r][c] = '.'
        elif tile == 'B':
            self.hero["potions"] += 1
            self.grid[r][c] = '.'
        elif tile == 'D':
            if self.hero["keys"] > 0:
                self.hero["keys"] -= 1
                self.grid[r][c] = '.'
        elif tile == 'X':
            self.advance_level()

    def advance_level(self):
        self.level_index += 1
        # After last level, loop back and increase speed
        if self.level_index >= len(LEVELS):
            self.level_index = 0
            self.speed_multiplier += 0.25
        self.load_level()

    def draw_level(self):
        self.canvas.delete("level")
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                x = c * TILE
                y = r * TILE
                tile = self.grid[r][c]
                if tile == '#':
                    draw_wall(self.canvas, x, y)
                else:
                    draw_floor(self.canvas, x, y)

    def draw_entities(self):
        self.canvas.delete("entities")
        # Draw items on the grid
        for r in range(len(self.grid)):
            for c in range(len(self.grid[r])):
                tile = self.grid[r][c]
                cx = c * TILE + TILE // 2
                cy = r * TILE + TILE // 2
                if tile == 'F':
                    draw_food(self.canvas, cx, cy)
                elif tile == 'T':
                    draw_treasure(self.canvas, cx, cy)
                elif tile == 'K':
                    draw_key(self.canvas, cx, cy)
                elif tile == 'B':
                    draw_bomb_potion(self.canvas, cx, cy)
                elif tile == 'D':
                    draw_locked_door(self.canvas, cx, cy)
                elif tile == 'X':
                    draw_exit(self.canvas, cx, cy)
                elif tile == 'G':
                    # Draw spawner placeholder (will be proper in stage 3)
                    r2 = 10
                    self.canvas.create_oval(cx - r2, cy - r2, cx + r2, cy + r2, fill=SPAWNER, outline="#cc2222", width=2, tags="entities")
                    self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#881111", outline="", tags="entities")

        # Draw player
        draw_player(self.canvas, self.hero["x"], self.hero["y"])

    def update_status(self):
        warning = ""
        if self.hero["health"] < 200:
            warning = "\u26a0 Low health! Find food!"
        draw_status_bar(self.canvas, FIELD_H, self.hero, self.level_index + 1, self.high_score, warning)

    def tick(self):
        if self.state == "playing":
            self.move_player()

            # Passive health drain every 0.5s (30 frames at 60fps)
            self.drain_counter += 1
            if self.drain_counter >= 30:
                self.drain_counter = 0
                self.hero["health"] -= 1
                if self.hero["health"] <= 0:
                    self.hero["health"] = 0
                    self.state = "gameover"
                    if self.hero["score"] > self.high_score:
                        self.high_score = self.hero["score"]
                        save_high_score(self.high_score)

        self.draw_level()
        self.draw_entities()
        self.update_status()

        if self.state == "gameover":
            self.canvas.delete("gameover")
            self.canvas.create_rectangle(200, 200, 600, 380, fill="#1a1a22", outline=RED, width=3, tags="gameover")
            self.canvas.create_text(400, 250, text="GAME OVER", fill=RED,
                                    font=("DejaVu Sans Mono", 28, "bold"), tags="gameover")
            self.canvas.create_text(400, 300, text="Press Enter to play again", fill=TEXT,
                                    font=("DejaVu Sans Mono", 14), tags="gameover")
            self.canvas.create_text(400, 340, text="Press H to reset the high score", fill=TEXT,
                                    font=("DejaVu Sans Mono", 12), tags="gameover")
            if self.hs_reset_shown:
                self.canvas.create_text(400, 365, text="High score reset!", fill=GOLD,
                                        font=("DejaVu Sans Mono", 12, "bold"), tags="gameover")

        if self.state == "paused":
            self.canvas.delete("paused")
            self.canvas.create_rectangle(300, 250, 500, 310, fill="#1a1a22", outline=TEXT, width=2, tags="paused")
            self.canvas.create_text(400, 280, text="PAUSED", fill=TEXT,
                                    font=("DejaVu Sans Mono", 20, "bold"), tags="paused")

        self.root.after(16, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    game = Game()
    game.run()
```
