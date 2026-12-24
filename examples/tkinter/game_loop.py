# Example: Game loop with title screen, pause, game over, restart and safe closing
# Use when: game loop, tick, root.after, while loop, freezes, title screen, start, press space, pause, game over, restart, close window, invalid command name, tclerror, states
import tkinter as tk

W, H = 640, 480


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W, height=H, bg="black", highlightthickness=0)
        self.canvas.pack()
        self.canvas.create_rectangle(0, H - 40, W, H, fill="#224", outline="", tags="background")  # drawn once
        self.state = "title"                  # title -> playing <-> paused -> over -> playing
        self.after_id = None
        root.bind("<space>", self.on_space)
        root.bind("<KeyPress-p>", self.on_pause)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.new_game()
        self.tick()                           # start the loop ONCE; it keeps itself going

    def new_game(self):
        self.score = 0
        self.frames = 0

    def on_space(self, event=None):
        if self.state in ("title", "over"):
            self.new_game()
            self.state = "playing"

    def on_pause(self, event=None):
        if self.state == "playing":
            self.state = "paused"
        elif self.state == "paused":
            self.state = "playing"

    def update(self):                         # game rules: only runs while playing
        self.frames += 1
        if self.frames % 60 == 0:             # about once a second
            self.score += 10
        if self.frames >= 60 * 20:            # this demo ends after 20 seconds
            self.state = "over"

    def draw(self):
        c = self.canvas
        c.delete("moving")                    # redraw only what changes, never the background
        c.create_text(10, 10, anchor="nw", fill="white", font=("Arial", 14),
                      text=f"Score {self.score}", tags="moving")
        message = {"title": "PRESS SPACE TO START", "paused": "PAUSED - press P",
                   "over": "GAME OVER - press SPACE"}.get(self.state)
        if message:
            c.create_text(W // 2, H // 2, fill="yellow", font=("Arial", 26, "bold"), text=message, tags="moving")

    def tick(self):
        if self.state == "playing":
            self.update()
        self.draw()
        self.after_id = self.root.after(16, self.tick)   # about 60 frames a second, never a while loop

    def close(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)        # stop the loop first, then close
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Game loop")
    root.resizable(False, False)
    Game(root)
    root.mainloop()
