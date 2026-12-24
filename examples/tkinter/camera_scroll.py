# Example: A level bigger than the window: the camera follows the player and only the visible tiles are drawn
# Use when: scroll, scrolling, camera, big level, large map, world bigger than screen, follow player, viewport, offset, side scroller, world coordinates, slow drawing, minimap
import tkinter as tk

W, H = 640, 480
TILE = 32
WORLD = ["#" * 60] + ["#" + ("." * 10 + "#") * 5 + "...." + "#" for _ in range(38)] + ["#" * 60]
WORLD_W, WORLD_H = len(WORLD[0]) * TILE, len(WORLD) * TILE


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W, height=H, bg="#1b1b1b", highlightthickness=0)
        self.canvas.pack()
        self.x, self.y = 2.5 * TILE, 2.5 * TILE      # the player, in WORLD pixels
        self.vx, self.vy = 3, 2
        self.tick()

    def camera(self):
        """Top-left corner of the view in world pixels: centred on the player, never past the world's edge."""
        cx = min(max(self.x - W / 2, 0), WORLD_W - W)
        cy = min(max(self.y - H / 2, 0), WORLD_H - H)
        return cx, cy

    def tick(self):
        self.x += self.vx                             # demo: the player bounces round the whole world
        self.y += self.vy
        if not TILE < self.x < WORLD_W - TILE:
            self.vx = -self.vx
        if not TILE < self.y < WORLD_H - TILE:
            self.vy = -self.vy
        self.draw()
        self.root.after(16, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("all")
        cx, cy = self.camera()
        first_col, first_row = int(cx // TILE), int(cy // TILE)
        for row in range(first_row, min(first_row + H // TILE + 2, len(WORLD))):   # only what is on screen
            for col in range(first_col, min(first_col + W // TILE + 2, len(WORLD[0]))):
                if WORLD[row][col] == "#":
                    sx, sy = col * TILE - cx, row * TILE - cy  # world -> screen: subtract the camera
                    c.create_rectangle(sx, sy, sx + TILE, sy + TILE, fill="#6b4f3a", outline="#3b2b20")
        px, py = self.x - cx, self.y - cy
        c.create_oval(px - 10, py - 10, px + 10, py + 10, fill="cyan", outline="")
        c.create_rectangle(W - 130, 10, W - 10, 10 + 120 * WORLD_H // WORLD_W, outline="white")   # minimap
        c.create_oval(W - 130 + 120 * self.x / WORLD_W - 2, 10 + 120 * self.y / WORLD_W - 2,
                      W - 130 + 120 * self.x / WORLD_W + 2, 10 + 120 * self.y / WORLD_W + 2, fill="cyan", outline="")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Camera")
    Game(root)
    root.mainloop()
