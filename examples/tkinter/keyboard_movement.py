# Example: Smooth movement with held keys (arrows and WASD), kept inside the screen
# Use when: keyboard, keys, arrow keys, wasd, held keys, keypress, keyrelease, smooth movement, player moves, speed, diagonal, stuck key, off screen, clamp, controls
import tkinter as tk

W, H = 640, 480
SPEED = 4                                     # pixels per tick
SIZE = 24


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W, height=H, bg="#103", highlightthickness=0)
        self.canvas.pack()
        self.held = set()                     # names of the keys held down right now
        root.bind("<KeyPress>", lambda e: self.held.add(e.keysym.lower()))
        root.bind("<KeyRelease>", lambda e: self.held.discard(e.keysym.lower()))
        root.bind("<FocusOut>", lambda e: self.held.clear())   # no stuck keys after switching windows
        self.x, self.y = W / 2, H / 2
        self.player = self.canvas.create_rectangle(0, 0, SIZE, SIZE, fill="lime", outline="")
        self.tick()

    def tick(self):
        dx = (("right" in self.held or "d" in self.held) - ("left" in self.held or "a" in self.held))
        dy = (("down" in self.held or "s" in self.held) - ("up" in self.held or "w" in self.held))
        if dx and dy:                         # diagonal: same speed as straight
            dx, dy = dx * 0.7071, dy * 0.7071
        self.x = min(max(self.x + dx * SPEED, SIZE / 2), W - SIZE / 2)   # clamp inside the screen
        self.y = min(max(self.y + dy * SPEED, SIZE / 2), H - SIZE / 2)
        # move the existing item instead of drawing a new one every tick
        self.canvas.coords(self.player, self.x - SIZE / 2, self.y - SIZE / 2, self.x + SIZE / 2, self.y + SIZE / 2)
        self.root.after(16, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Held keys")
    Game(root)
    root.mainloop()
