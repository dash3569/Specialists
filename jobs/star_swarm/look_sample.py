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
