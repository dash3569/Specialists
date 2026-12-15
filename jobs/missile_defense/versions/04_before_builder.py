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
base_positions = [(60, 7), (400, 3), (740, 10)]
for bx, n in base_positions:
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)
    for i in range(n):
        mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
        canvas.create_rectangle(mx, my, mx + 3, my + 7, fill="#8fd3ff", outline="")

# Cities (6 alive)
city_positions = (130, 200, 270, 530, 600, 670)
for cx in city_positions:
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6")
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="")
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="")

# HUD text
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
    update_crosshair(event.x, event.y)

canvas.bind("<Motion>", on_mouse_move)

# Initialize crosshair at center
update_crosshair(W // 2, H // 2)

# --- Game state ---
mouse_x, mouse_y = W // 2, H // 2

# Enemy missiles: list of dicts with x, y, tx, ty, speed, items
enemy_missiles = []
# Player missiles: list of dicts with x, y, tx, ty, speed, items
player_missiles = []

# Base missile counts (mutable)
base_ammo = [10, 10, 10]
base_x_positions = [60, 400, 740]

# Enemy spawn timer
spawn_timer = 0
spawn_interval = 60  # frames between spawns initially
wave = 1

# All possible targets (cities and bases)
all_targets = list(city_positions) + base_x_positions

def spawn_enemy_missile():
    sx = random.randint(20, W - 20)
    tx = random.choice(all_targets)
    ty = 520  # ground level target
    speed = 1.5 + wave * 0.3
    # Draw trail line and glowing tip
    line = canvas.create_line(sx, 0, sx, 0, fill="#ff4d4d", width=2)
    tip_outer = canvas.create_oval(0, 0, 0, 0, fill="#ff4d4d", outline="")
    tip_inner = canvas.create_oval(0, 0, 0, 0, fill="#fff2c2", outline="")
    enemy_missiles.append({
        "x": sx, "y": 0, "tx": tx, "ty": ty, "speed": speed,
        "line": line, "tip_outer": tip_outer, "tip_inner": tip_inner
    })

def fire_player_missile(click_x, click_y):
    # Find the base closest to click_x that has ammo
    best_idx = -1
    best_dist = float('inf')
    for i in range(len(base_x_positions)):
        if base_ammo[i] > 0:
            dist = abs(base_x_positions[i] - click_x)
            if dist < best_dist:
                best_dist = dist
                best_idx = i
    if best_idx == -1:
        return  # No base can fire

    base_ammo[best_idx] -= 1
    bx = base_x_positions[best_idx]
    by = 500  # top of base

    # Draw dashed line and no tip for player missile (it's a trail)
    line = canvas.create_line(bx, by, bx, by, fill="#8fd3ff", width=2, dash=(4, 3))
    player_missiles.append({
        "x": bx, "y": by, "tx": click_x, "ty": click_y, "speed": 8,
        "line": line
    })

def on_click(event):
    fire_player_missile(event.x, event.y)

canvas.bind("<Button-1>", on_click)

def update_enemy_missiles():
    to_remove = []
    for i, em in enumerate(enemy_missiles):
        # Move toward target
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < em["speed"]:
            # Reached target - remove for now (stage 3 will handle destruction)
            to_remove.append(i)
            continue
        # Move
        em["x"] += (dx / dist) * em["speed"]
        em["y"] += (dy / dist) * em["speed"]
        # Update canvas items
        canvas.coords(em["line"], em["x"], 0, em["x"], em["y"])
        canvas.coords(em["tip_outer"], em["x"] - 6, em["y"] - 6, em["x"] + 6, em["y"] + 6)
        canvas.coords(em["tip_inner"], em["x"] - 3, em["y"] - 3, em["x"] + 3, em["y"] + 3)

    # Remove reached missiles in reverse order
    for i in sorted(to_remove, reverse=True):
        em = enemy_missiles[i]
        canvas.delete(em["line"])
        canvas.delete(em["tip_outer"])
        canvas.delete(em["tip_inner"])
        enemy_missiles.pop(i)

def update_player_missiles():
    to_remove = []
    for i, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            # Reached target - remove (stage 3 will add explosion)
            to_remove.append(i)
            continue
        pm["x"] += (dx / dist) * pm["speed"]
        pm["y"] += (dy / dist) * pm["speed"]
        canvas.coords(pm["line"], pm["x"], pm["y"], pm["tx"], pm["ty"])

    for i in sorted(to_remove, reverse=True):
        pm = player_missiles[i]
        canvas.delete(pm["line"])
        player_missiles.pop(i)

def tick():
    global spawn_timer, wave

    # Spawn enemies
    spawn_timer += 1
    if spawn_timer >= spawn_interval:
        spawn_timer = 0
        spawn_enemy_missile()

    update_enemy_missiles()
    update_player_missiles()

    root.after(16, tick)

# Start game loop
root.after(16, tick)

root.mainloop()
