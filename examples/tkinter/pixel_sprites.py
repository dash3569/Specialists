# Example: Pixel-art sprites drawn from text pictures, with two animation frames and flipping, moved with canvas.move
# Use when: sprite, pixel art, pixels, character, draw player, draw enemy, animation, frames, walk animation, flip, facing, flicker, colours, palette, image, picture, tags
import tkinter as tk

PIXEL = 4
PALETTE = {"K": "#111111", "Y": "#ffd23f", "R": "#e63946", "W": "#ffffff", "B": "#3a86ff"}
FRAMES = [                                    # "." is see-through; every row the same length
    ["..YYYY..", ".YYYYYY.", "YKYYKYYY", "YYYYYYYY", "YRRRRRRY", ".YYYYYY.", "..Y..Y..", ".YY..YY."],
    ["..YYYY..", ".YYYYYY.", "YKYYKYYY", "YYYYYYYY", "YYRRRRYY", ".YYYYYY.", "..Y..Y..", "..YY.YY."],
]


def draw_sprite(canvas, rows, x, y, tag, flip=False):
    """Draw one frame as small rectangles that share a tag, so the whole sprite moves or is deleted as one."""
    for r, line in enumerate(rows):
        for c, ch in enumerate(line[::-1] if flip else line):
            if ch in PALETTE:
                canvas.create_rectangle(x + c * PIXEL, y + r * PIXEL, x + (c + 1) * PIXEL, y + (r + 1) * PIXEL,
                                        fill=PALETTE[ch], outline="", tags=tag)


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=480, height=240, bg="#0b1b2b", highlightthickness=0)
        self.canvas.pack()
        self.x, self.y, self.vx = 40, 100, 2
        self.frame, self.frames = 0, 0
        self.redraw()
        self.tick()

    def redraw(self):
        self.canvas.delete("hero")
        draw_sprite(self.canvas, FRAMES[self.frame], self.x, self.y, "hero", flip=self.vx < 0)

    def tick(self):
        self.frames += 1
        self.x += self.vx
        if self.x < 10 or self.x > 440:
            self.vx = -self.vx                # turn round: the next redraw is flipped
            self.redraw()
        if self.frames % 10 == 0:             # change frame 6 times a second, not every tick
            self.frame = 1 - self.frame
            self.redraw()
        else:
            self.canvas.move("hero", self.vx, 0)   # cheap: move the drawn pixels, don't redraw them
        self.root.after(16, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Pixel sprites")
    Game(root)
    root.mainloop()
