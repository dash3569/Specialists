# Example: Shots, enemies and explosions in lists: hit tests, removing finished objects, explosions that grow and vanish
# Use when: collision, hit, overlap, bullet, shot, shoot, fire, enemy, enemies, explosion, remove, list, destroyed, disappears, off screen, piles up, slow, lag, distance, target
import random
import tkinter as tk

W, H = 640, 480


def overlap(a, b):
    """Boxes are (x1, y1, x2, y2)."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W, height=H, bg="black", highlightthickness=0)
        self.canvas.pack()
        self.shots, self.enemies, self.blasts = [], [], []
        self.score = 0
        self.frames = 0
        root.bind("<space>", self.fire)
        self.tick()

    def fire(self, event=None):
        self.shots.append({"x": W / 2, "y": H - 30, "vy": -8})

    def tick(self):
        self.frames += 1
        if self.frames % 40 == 0:
            self.enemies.append({"x": random.randint(20, W - 40), "y": -20, "vy": 1.5})
        if self.frames % 25 == 0:
            self.fire()                                   # demo: fire by itself too
        for s in self.shots:
            s["y"] += s["vy"]
        for e in self.enemies:
            e["y"] += e["vy"]
        for s in self.shots:
            for e in self.enemies:
                if not e.get("dead") and overlap((s["x"] - 2, s["y"] - 6, s["x"] + 2, s["y"] + 6),
                                                 (e["x"], e["y"], e["x"] + 24, e["y"] + 16)):
                    s["dead"] = e["dead"] = True          # mark now, remove after the loops
                    self.score += 100
                    self.blasts.append({"x": e["x"] + 12, "y": e["y"] + 8, "r": 2, "grow": 2})
                    break
        for b in self.blasts:                             # grow, then shrink, then gone
            b["r"] += b["grow"]
            if b["r"] >= 24:
                b["grow"] = -2
        # remove finished objects: never remove from a list while looping over it
        self.shots = [s for s in self.shots if not s.get("dead") and s["y"] > -10]
        self.enemies = [e for e in self.enemies if not e.get("dead") and e["y"] < H]
        self.blasts = [b for b in self.blasts if b["r"] > 0]
        self.draw()
        self.root.after(16, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("moving")
        for s in self.shots:
            c.create_rectangle(s["x"] - 2, s["y"] - 6, s["x"] + 2, s["y"] + 6, fill="yellow", outline="", tags="moving")
        for e in self.enemies:
            c.create_rectangle(e["x"], e["y"], e["x"] + 24, e["y"] + 16, fill="red", outline="", tags="moving")
        for b in self.blasts:
            c.create_oval(b["x"] - b["r"], b["y"] - b["r"], b["x"] + b["r"], b["y"] + b["r"],
                          fill="orange", outline="", tags="moving")
        c.create_text(10, 10, anchor="nw", fill="white", text=f"Score {self.score}", tags="moving")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Collisions")
    Game(root)
    root.mainloop()
