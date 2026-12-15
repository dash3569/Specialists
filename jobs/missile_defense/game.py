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
