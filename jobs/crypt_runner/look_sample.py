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
