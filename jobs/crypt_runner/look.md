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
