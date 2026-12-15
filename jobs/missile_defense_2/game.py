import tkinter as tk
import random
import math
import json
import os
from soundkit import Sounds

SOUNDS = {
    "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
    "boom": [("volume", 0.6), ("noise", 0.7, "low")],
    "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
    "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],
    "split": [("volume", 0.25), ("sweep", 1500, 2400, 0.12, "sine")],
    "empty": [("volume", 0.25), ("sweep", 160, 120, 0.09)],
    "wave": [("volume", 0.3), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14)],
    "bonus": [("volume", 0.3), ("notes", "C5 E5 G5 C6", 0.1, "triangle")],
    "game_over": [("volume", 0.35), ("notes", "A4 G4 E4 C4", 0.28, "triangle")],
}

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "missile_defense.json")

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

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
sounds = Sounds(root, SOUNDS)
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# --- Game state ---
score = 0
wave = 1
high_score = load_high_score()
game_state = "playing"
next_rebuild_threshold = 10000

base_x_positions = [60, 400, 740]
base_missiles = [10, 10, 10]
base_alive = [True, True, True]
base_items = []

city_x_positions = (130, 200, 270, 530, 600, 670)
city_alive = [True] * 6

enemy_missiles = []
player_missiles = []
explosions = []

crosshair_x = W // 2
crosshair_y = H // 2
crosshair_items = []

spawn_timer = 0
spawn_interval = 90
enemies_in_wave = 8
enemies_spawned_this_wave = 0
enemies_killed_this_wave = 0
wave_transition_timer = 0

# HUD text items (will be set by redraw_background)
score_text = None
wave_text = None
hi_text = None
mute_text = None
game_over_text = None
game_over_sub = None


def draw_base_missile_bars():
    global base_items
    for items in base_items:
        for item in items:
            canvas.delete(item)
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
    for _ in range(9):
        x = cx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(cx - 14, 495, cx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_base_rubble(bx):
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#3a2f2a", outline="#5a4030", width=2)
    for _ in range(9):
        x = bx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(bx - 14, 495, bx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_city_buildings(cx):
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6",
                               tags=("city", f"city_{cx}"))
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="",
                                       tags=("city", f"city_{cx}"))
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="",
                                       tags=("city", f"city_{cx}"))


def draw_base_trapezoid(bx):
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)


def spawn_enemy_missile():
    global enemies_spawned_this_wave
    sx = random.randint(50, W - 50)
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
    speed = 0.7 + wave * 0.12
    can_split = wave >= 3 and random.random() < 0.3
    enemy_missiles.append({"x": sx, "y": 0, "sx": sx, "tx": tx, "ty": ty,
                           "speed": speed, "items": [], "can_split": can_split,
                           "split_done": False})
    enemies_spawned_this_wave += 1


def spawn_split_missiles(parent):
    global enemies_spawned_this_wave
    num_children = random.randint(2, 3)
    targets = []
    for i, cx in enumerate(city_x_positions):
        if city_alive[i]:
            targets.append((cx, 520))
    for i, bx in enumerate(base_x_positions):
        if base_alive[i]:
            targets.append((bx, 510))
    if not targets:
        return
    for _ in range(num_children):
        tx, ty = random.choice(targets)
        speed = parent["speed"] * 1.1
        enemy_missiles.append({
            "x": parent["x"], "y": parent["y"], "sx": parent["x"],
            "tx": tx, "ty": ty, "speed": speed, "items": [],
            "can_split": False, "split_done": True
        })
        enemies_spawned_this_wave += 1


def spawn_player_missile(bx, tx, ty):
    sy = 500
    speed = 12.0
    player_missiles.append({"x": bx, "y": sy, "tx": tx, "ty": ty,
                            "speed": speed, "items": []})


def create_explosion(x, y):
    max_radius = 40
    explosions.append({"x": x, "y": y, "radius": 0, "max_radius": max_radius,
                       "phase": "grow", "items": []})


def update_enemies():
    global score, enemies_killed_this_wave
    to_remove = []
    to_split = []

    for idx, em in enumerate(enemy_missiles):
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)

        if em["can_split"] and not em["split_done"] and em["y"] > 100 and em["y"] < 400:
            if random.random() < 0.02:
                to_split.append(idx)
                em["split_done"] = True

        if dist < em["speed"]:
            tx, ty = em["tx"], em["ty"]
            hit = False
            for i, cx in enumerate(city_x_positions):
                if city_alive[i] and abs(tx - cx) < 30 and ty >= 500:
                    city_alive[i] = False
                    canvas.delete(f"city_{cx}")
                    draw_city_rubble(cx)
                    create_explosion(cx, 520)
                    sounds.play("city_hit")
                    hit = True
                    break
            if not hit:
                for i, bx in enumerate(base_x_positions):
                    if base_alive[i] and abs(tx - bx) < 30 and ty >= 490:
                        base_alive[i] = False
                        for item in base_items[i]:
                            canvas.delete(item)
                        base_items[i] = []
                        draw_base_rubble(bx)
                        create_explosion(bx, 520)
                        sounds.play("city_hit")
                        hit = True
                        break
            to_remove.append(idx)
        else:
            em["x"] += (dx / dist) * em["speed"]
            em["y"] += (dy / dist) * em["speed"]

    for idx in sorted(to_split, reverse=True):
        if idx < len(enemy_missiles):
            parent = enemy_missiles[idx]
            spawn_split_missiles(parent)
            sounds.play("split")
            for item in parent["items"]:
                canvas.delete(item)
            enemy_missiles.pop(idx)

    for idx in sorted(to_remove, reverse=True):
        em = enemy_missiles[idx]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(idx)

    for em in enemy_missiles:
        for item in em["items"]:
            canvas.delete(item)
        em["items"] = []
        em["items"].append(canvas.create_line(em["sx"], 0, em["x"], em["y"],
                                              fill="#ff4d4d", width=2))
        em["items"].append(canvas.create_oval(em["x"] - 6, em["y"] - 6,
                                              em["x"] + 6, em["y"] + 6,
                                              fill="#ff4d4d", outline=""))
        em["items"].append(canvas.create_oval(em["x"] - 3, em["y"] - 3,
                                              em["x"] + 3, em["y"] + 3,
                                              fill="#fff2c2", outline=""))


def update_player_missiles():
    to_remove = []
    for idx, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            create_explosion(pm["tx"], pm["ty"])
            sounds.play("pop")
            to_remove.append(idx)
        else:
            pm["x"] += (dx / dist) * pm["speed"]
            pm["y"] += (dy / dist) * pm["speed"]

    for idx in sorted(to_remove, reverse=True):
        pm = player_missiles[idx]
        for item in pm["items"]:
            canvas.delete(item)
        player_missiles.pop(idx)

    for pm in player_missiles:
        for item in pm["items"]:
            canvas.delete(item)
        pm["items"] = []
        pm["items"].append(canvas.create_line(pm["x"], pm["y"], pm["tx"], pm["ty"],
                                              fill="#8fd3ff", width=2, dash=(4, 3)))


def update_explosions():
    global score, enemies_killed_this_wave
    to_remove = []
    for idx, ex in enumerate(explosions):
        if ex["phase"] == "grow":
            ex["radius"] += 5
            if ex["radius"] >= ex["max_radius"]:
                ex["phase"] = "shrink"
        else:
            ex["radius"] -= 1
            if ex["radius"] <= 0:
                to_remove.append(idx)

    for idx in sorted(to_remove, reverse=True):
        ex = explosions[idx]
        for item in ex["items"]:
            canvas.delete(item)
        explosions.pop(idx)

    enemies_to_remove = []
    for ei, em in enumerate(enemy_missiles):
        for ex in explosions:
            dx = em["x"] - ex["x"]
            dy = em["y"] - ex["y"]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < ex["radius"]:
                enemies_to_remove.append(ei)
                score += 100
                enemies_killed_this_wave += 1
                create_explosion(em["x"], em["y"])
                sounds.play("boom")
                break

    for ei in sorted(enemies_to_remove, reverse=True):
        em = enemy_missiles[ei]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(ei)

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
    global high_score
    if score > high_score:
        high_score = score
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")
    canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")
    if mute_text is not None:
        try:
            muted = sounds.is_muted()
        except Exception:
            muted = False
        if muted:
            canvas.itemconfig(mute_text, text="SOUND OFF", state="normal")
        else:
            canvas.itemconfig(mute_text, text="", state="hidden")


def check_city_rebuild():
    global score, next_rebuild_threshold, city_alive
    if score >= next_rebuild_threshold:
        next_rebuild_threshold += 10000
        for i in range(len(city_alive)):
            if not city_alive[i]:
                city_alive[i] = True
                draw_city_buildings(city_x_positions[i])
                break


def check_wave_complete():
    global wave, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave
    global wave_transition_timer, score
    if (enemies_spawned_this_wave >= enemies_in_wave
            and len(enemy_missiles) == 0):
        cities_alive_count = sum(city_alive)
        missiles_remaining = sum(base_missiles[i] for i in range(3) if base_alive[i])
        score += cities_alive_count * 500 + missiles_remaining * 50
        sounds.play("bonus")
        wave += 1
        sounds.play("wave")
        spawn_interval = max(20, 90 - wave * 8)
        enemies_in_wave = 5 + wave * 3
        enemies_spawned_this_wave = 0
        enemies_killed_this_wave = 0
        for i in range(len(base_alive)):
            if base_alive[i]:
                base_missiles[i] = 10
        draw_base_missile_bars()
        wave_transition_timer = 60


def check_game_over():
    global game_state, high_score
    if not any(city_alive):
        game_state = "game_over"
        sounds.play("game_over")
        if score > high_score:
            high_score = score
        save_high_score(high_score)


def redraw_background():
    global score_text, wave_text, hi_text, mute_text, game_over_text, game_over_sub

    canvas.create_rectangle(0, 0, W, H, fill="#050816", outline="")
    for i in range(0, 540, 4):
        t = min(i / 480, 1)
        r, g, b = int(5 + 20 * t), int(8 + 14 * t), int(22 + 40 * t)
        col = f"#{r:02x}{g:02x}{b:02x}"
        canvas.create_rectangle(0, i, W, i + 5, fill=col, outline=col)

    for _ in range(120):
        x, y = random.randint(0, W), random.randint(0, 420)
        s = random.choice((1, 1, 1, 2))
        canvas.create_oval(x, y, x + s, y + s,
                          fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")

    canvas.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline="")
    canvas.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")

    pts = [0, H]
    for x in range(0, W + 1, 20):
        pts += [x, 520 - 12 * math.sin(x / 70) - 6 * math.sin(x / 23)]
    pts += [W, H]
    canvas.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
    canvas.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")

    for cx in city_x_positions:
        draw_city_buildings(cx)

    for bx in base_x_positions:
        draw_base_trapezoid(bx)

    score_text = canvas.create_text(20, 18, text="SCORE  0", anchor="w",
                                    fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
    wave_text = canvas.create_text(W // 2, 18, text="WAVE 1",
                                   fill="#ffd66b", font=("DejaVu Sans Mono", 16, "bold"))
    hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                                 fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
    mute_text = canvas.create_text(W - 20, 38, text="", anchor="e",
                                   fill="#ff4d4d", font=("DejaVu Sans Mono", 10))
    canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
                       fill="#a87a48", font=("DejaVu Sans Mono", 10))

    game_over_text = canvas.create_text(W // 2, H // 2, text="", fill="#ff4d4d",
                                        font=("DejaVu Sans Mono", 36, "bold"))
    game_over_sub = canvas.create_text(W // 2, H // 2 + 50, text="", fill="#ffd66b",
                                       font=("DejaVu Sans Mono", 16))


def reset_game():
    global score, wave, game_state, next_rebuild_threshold
    global spawn_timer, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave, wave_transition_timer
    global city_alive, base_missiles, base_alive, base_items
    global enemy_missiles, player_missiles, explosions, crosshair_items, mute_text
    # base_items reset below

    score = 0
    wave = 1
    game_state = "playing"
    next_rebuild_threshold = 10000
    spawn_timer = 0
    spawn_interval = 90
    enemies_in_wave = 8
    enemies_spawned_this_wave = 0
    enemies_killed_this_wave = 0
    wave_transition_timer = 0
    city_alive = [True] * 6
    base_missiles = [10, 10, 10]
    base_alive = [True, True, True]
    enemy_missiles = []
    player_missiles = []
    explosions = []
    crosshair_items = []
    base_items = []
    canvas._hs_reset_shown = False

    canvas.delete("all")
    redraw_background()
    draw_base_missile_bars()


def on_click(event):
    global game_state
    if game_state == "game_over":
        reset_game()
        return

    click_x, click_y = event.x, event.y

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
        sounds.play("fire")
    else:
        sounds.play("empty")


canvas.bind("<Button-1>", on_click)
canvas.bind("<Button-3>", lambda e: sounds.toggle_mute())


def on_mouse_move(event):
    global crosshair_x, crosshair_y
    crosshair_x = event.x
    crosshair_y = event.y


canvas.bind("<Motion>", on_mouse_move)

def on_h_key(event):
    global high_score
    if game_state == "game_over":
        high_score = 0
        save_high_score(high_score)
        canvas._hs_reset_shown = True
        canvas.itemconfig(game_over_sub, text="High score reset")

root.bind("h", on_h_key)
root.bind("H", on_h_key)

def on_close():
    save_high_score(high_score)
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)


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
    global spawn_timer, game_state, wave_transition_timer

    if game_state == "playing":
        if wave_transition_timer > 0:
            wave_transition_timer -= 1
        else:
            spawn_timer += 1
            if spawn_timer >= spawn_interval:
                spawn_timer = 0
                if enemies_spawned_this_wave < enemies_in_wave:
                    spawn_enemy_missile()

        update_enemies()
        update_player_missiles()
        update_explosions()
        check_city_rebuild()
        check_wave_complete()
        check_game_over()

    elif game_state == "game_over":
        canvas.itemconfig(game_over_text, text="GAME OVER")
        if not hasattr(canvas, '_hs_reset_shown') or not canvas._hs_reset_shown:
            canvas.itemconfig(game_over_sub, text="Click to play again\nPress H to reset the high score")
        else:
            canvas.itemconfig(game_over_sub, text="High score reset")

    update_hud()
    draw_crosshair()
    root.after(16, tick)


# Initial setup
canvas._hs_reset_shown = False
redraw_background()
draw_base_missile_bars()

tick()
root.mainloop()
