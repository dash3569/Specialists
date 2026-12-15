import tkinter as tk
import random
import math

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# --- Sky gradient ---
canvas.create_rectangle(0, 0, W, H, fill="#050816", outline="")
for i in range(0, 540, 4):
    t = min(i / 480, 1)
    r, g, b = int(5 + 20 * t), int(8 + 14 * t), int(22 + 40 * t)
    col = f"#{r:02x}{g:02x}{b:02x}"
    canvas.create_rectangle(0, i, W, i + 5, fill=col, outline=col)

# --- Stars ---
for _ in range(120):
    x, y = random.randint(0, W), random.randint(0, 420)
    s = random.choice((1, 1, 1, 2))
    canvas.create_oval(x, y, x + s, y + s, fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")

# --- Moon (crescent) ---
canvas.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline="")
canvas.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")

# --- Ground with hills ---
pts = [0, H]
for x in range(0, W + 1, 20):
    pts += [x, 520 - 12 * math.sin(x / 70) - 6 * math.sin(x / 23)]
pts += [W, H]
canvas.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
canvas.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")

# --- Game state ---
score = 0
wave = 1
high_score = 0

base_x_positions = [60, 400, 740]
base_missiles = [10, 10, 10]
base_alive = [True, True, True]
base_items = []  # list of lists of canvas item ids for missile bars

city_x_positions = (130, 200, 270, 530, 600, 670)
city_alive = [True] * 6

enemy_missiles = []  # list of dicts: x, y, tx, ty, speed, items
player_missiles = []  # list of dicts: x, y, tx, ty, speed, items
explosions = []  # list of dicts: x, y, radius, max_radius, phase, items

crosshair_x = W // 2
crosshair_y = H // 2
crosshair_items = []

spawn_timer = 0
spawn_interval = 90  # frames between enemy spawns initially


def draw_base_missile_bars():
    """Redraw the missile bars for all bases."""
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
    """Draw rubble for a destroyed city."""
    for _ in range(9):
        x = cx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(cx - 14, 495, cx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_base_rubble(bx):
    """Draw rubble for a destroyed base."""
    for _ in range(9):
        x = bx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(bx - 14, 495, bx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def spawn_enemy_missile():
    """Spawn an enemy missile from the top heading toward a random target."""
    sx = random.randint(50, W - 50)
    # Pick a random alive city or base as target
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
    items = []
    enemy_missiles.append({"x": sx, "y": 0, "tx": tx, "ty": ty, "speed": speed, "items": items})


def spawn_player_missile(bx, tx, ty):
    """Spawn a player missile from base bx toward (tx, ty)."""
    sy = 500
    speed = 6.0
    items = []
    player_missiles.append({"x": bx, "y": sy, "tx": tx, "ty": ty, "speed": speed, "items": items})


def create_explosion(x, y):
    """Create a multi-layered explosion at (x, y)."""
    max_radius = 40
    items = []
    explosions.append({"x": x, "y": y, "radius": 0, "max_radius": max_radius,
                       "phase": "grow", "items": items})


def update_enemies():
    """Move enemy missiles and check if they reach targets."""
    global score
    to_remove = []
    for idx, em in enumerate(enemy_missiles):
        # Move toward target
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < em["speed"]:
            # Reached target - destroy it
            tx, ty = em["tx"], em["ty"]
            # Check if target is a city or base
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
                        # Clear base missile bars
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

    # Remove reached enemies (reverse order to preserve indices)
    for idx in sorted(to_remove, reverse=True):
        em = enemy_missiles[idx]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(idx)

    # Draw enemy missiles
    for em in enemy_missiles:
        # Clear old items
        for item in em["items"]:
            canvas.delete(item)
        em["items"] = []
        # Draw trail line from top to current position
        em["items"].append(canvas.create_line(em["x"], 0, em["x"], em["y"],
                                              fill="#ff4d4d", width=2))
        # Draw glowing tip
        em["items"].append(canvas.create_oval(em["x"] - 6, em["y"] - 6, em["x"] + 6, em["y"] + 6,
                                              fill="#ff4d4d", outline=""))
        em["items"].append(canvas.create_oval(em["x"] - 3, em["y"] - 3, em["x"] + 3, em["y"] + 3,
                                              fill="#fff2c2", outline="")


def update_player_missiles():
    """Move player missiles and create explosions when they reach target."""
    to_remove = []
    for idx, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            # Reached target - create explosion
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

    # Draw player missiles
    for pm in player_missiles:
        for item in pm["items"]:
            canvas.delete(item)
        pm["items"] = []
        pm["items"].append(canvas.create_line(pm["x"], pm["y"], pm["tx"], pm["ty"],
                                              fill="#8fd3ff", width=2, dash=(4, 3)))


def update_explosions():
    """Grow then shrink explosions, check for enemy hits."""
    global score
    to_remove = []
    for idx, ex in enumerate(explosions):
        if ex["phase"] == "grow":
            ex["radius"] += 3
            if ex["radius"] >= ex["max_radius"]:
                ex["phase"] == "shrink"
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

    # Check enemy missiles against explosions
    enemies_to_remove = []
    for ei, em in enumerate(enemy_missiles):
        for ex in explosions:
            dx = em["x"] - ex["x"]
            dy = em["y"] - ex["y"]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < ex["radius"]:
                enemies_to_remove.append(ei)
                score += 100
                break

    for ei in sorted(enemies_to_remove, reverse=True):
        em = enemy_missiles[ei]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(ei)

    # Draw explosions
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
    """Update HUD text."""
    global high_score
    if score > high_score:
        high_score = score
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")
    canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")


def on_click(event):
    """Handle left-click: fire from closest base with missiles."""
    global score
    click_x, click_y = event.x, event.y

    # Find closest base that can fire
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
    global spawn_timer

    # Spawn enemies periodically
    spawn_timer += 1
    if spawn_timer >= spawn_interval:
        spawn_timer = 0
        spawn_enemy_missile()

    update_enemies()
    update_player_missiles()
    update_explosions()
    update_hud()
    draw_crosshair()
    root.after(16, tick)


# Initial draw of base missile bars
draw_base_missile_bars()

tick()
root.mainloop()
