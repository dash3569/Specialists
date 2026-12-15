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

# --- Bases (left, middle, right) ---
base_positions = [(60, 7), (400, 3), (740, 10)]
for bx, n in base_positions:
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)
    for i in range(n):
        mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
        canvas.create_rectangle(mx, my, mx + 3, my + 7, fill="#8fd3ff", outline="")

# --- Cities (6) ---
city_x_positions = (130, 200, 270, 530, 600, 670)
for i, cx in enumerate(city_x_positions):
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6")
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="")
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="")

# --- HUD ---
score_text = canvas.create_text(20, 18, text="SCORE  0", anchor="w",
                                fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
wave_text = canvas.create_text(W // 2, 18, text="WAVE 1", fill="#ffd66b",
                               font=("DejaVu Sans Mono", 16, "bold"))
hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                             fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
                   fill="#a87a48", font=("DejaVu Sans Mono", 10))

# --- Crosshair state ---
crosshair_x = W // 2
crosshair_y = H // 2
crosshair_items = []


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
    draw_crosshair()
    root.after(16, tick)


tick()
root.mainloop()
