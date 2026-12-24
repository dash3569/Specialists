# Example: Score, lives, an extra life every 10,000 points, saved high score with H to reset on the game over screen
# Use when: score, points, lives, life, extra life, bonus life, high score, save, json, game over, reset high score, hud, top bar, counters
import json
import os
import tkinter as tk

GAME_NAME = "example_game"
SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", GAME_NAME + ".json")
EXTRA_LIFE_EVERY = 10000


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


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=640, height=480, bg="black", highlightthickness=0)
        self.canvas.pack()
        self.high = load_high_score()
        self.message = ""
        root.bind("<KeyPress-h>", self.reset_high)
        root.bind("<space>", lambda e: self.new_game() if self.over else None)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.new_game()
        self.tick()

    def new_game(self):
        self.score, self.lives, self.over, self.message = 0, 3, False, ""
        self.next_extra = EXTRA_LIFE_EVERY            # the score that gives the next extra life

    def add_points(self, n):
        self.score += n
        while self.score >= self.next_extra:          # 'while': a big bonus can pass two thresholds
            self.lives += 1
            self.next_extra += EXTRA_LIFE_EVERY
        if self.score > self.high:
            self.high = self.score

    def lose_life(self):
        self.lives -= 1
        if self.lives <= 0:
            self.over = True
            save_high_score(self.high)

    def reset_high(self, event=None):
        if self.over:                                 # only on the game over screen, never during play
            self.high = 0
            save_high_score(0)
            self.message = "High score reset"

    def close(self):
        save_high_score(self.high)
        self.root.destroy()

    def tick(self):
        if not self.over:
            self.add_points(50)                       # demo: points flow in, and a life is lost now and then
            if self.score % 7000 == 0:
                self.lose_life()
        c = self.canvas
        c.delete("hud")
        c.create_text(10, 10, anchor="nw", fill="white", font=("Arial", 14), tags="hud",
                      text=f"SCORE {self.score}    HIGH {self.high}    LIVES {self.lives}")
        if self.over:
            c.create_text(320, 220, fill="red", font=("Arial", 30, "bold"), text="GAME OVER", tags="hud")
            c.create_text(320, 270, fill="white", font=("Arial", 14), tags="hud",
                          text=self.message or "SPACE to play again  -  press H to reset the high score")
        self.root.after(16, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Score and lives")
    Game(root)
    root.mainloop()
