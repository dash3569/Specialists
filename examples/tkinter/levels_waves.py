# Example: Waves and levels: spawn a set number of enemies, end the wave when all are spawned AND gone, get harder, new colours each level
# Use when: wave, waves, level, levels, next level, difficulty, harder, faster, spawn, spawning, stuck after wave, wave never ends, level up, colours change, round, stage
import random
import tkinter as tk

W, H = 640, 480
LEVEL_COLOURS = ["#2b9348", "#3a86ff", "#ff006e", "#fb5607", "#8338ec", "#ffbe0b"]


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W, height=H, bg="black", highlightthickness=0)
        self.canvas.pack()
        self.level = 1
        self.start_wave()
        self.tick()

    def start_wave(self):
        self.to_spawn = 4 + self.level * 2            # how many enemies this wave has in total
        self.spawn_timer = 0
        self.spawn_gap = max(15, 60 - self.level * 5)  # frames between enemies: shorter each level
        self.speed = 1.0 + self.level * 0.3
        self.enemies = []
        self.pause = 90                               # show "LEVEL n" for 1.5 seconds first
        self.colour = LEVEL_COLOURS[(self.level - 1) % len(LEVEL_COLOURS)]
        self.canvas.configure(bg="#050510")

    def tick(self):
        if self.pause > 0:
            self.pause -= 1                           # every timer must count down somewhere
        else:
            self.spawn_timer -= 1
            if self.to_spawn > 0 and self.spawn_timer <= 0:
                self.enemies.append({"x": random.randint(20, W - 20), "y": -10})
                self.to_spawn -= 1
                self.spawn_timer = self.spawn_gap
            for e in self.enemies:
                e["y"] += self.speed
            # demo: enemies leave at the bottom (or would be shot); either way they are gone
            self.enemies = [e for e in self.enemies if e["y"] < H]
            if self.to_spawn == 0 and not self.enemies:   # both: nothing left to come, nothing left alive
                self.level += 1
                self.start_wave()
        self.draw()
        self.root.after(16, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("moving")
        for e in self.enemies:
            c.create_oval(e["x"] - 10, e["y"] - 10, e["x"] + 10, e["y"] + 10, fill=self.colour, outline="", tags="moving")
        c.create_text(10, 10, anchor="nw", fill="white", tags="moving",
                      text=f"Level {self.level}   left to come {self.to_spawn}   on screen {len(self.enemies)}")
        if self.pause > 0:
            c.create_text(W // 2, H // 2, fill=self.colour, font=("Arial", 32, "bold"), text=f"LEVEL {self.level}", tags="moving")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Levels and waves")
    Game(root)
    root.mainloop()
