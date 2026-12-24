# Example: Enemies on a grid that chase the player along the shortest path (breadth-first search), or wander when far away
# Use when: enemy ai, chase, follow, hunt, ghost, monster, pathfinding, path, shortest path, bfs, wander, enemies stuck, enemies walk through walls, move toward player
import random
import tkinter as tk
from collections import deque

TILE = 32
MAP = [
    "############",
    "#P....#....#",
    "#.##..#.##.#",
    "#..........#",
    "#.##.##.##.#",
    "#....#....E#",
    "############",
]
STEPS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def open_cell(c, r):
    return MAP[r][c] != "#"


def next_step(start, goal):
    """The first cell to move to on the shortest path from start to goal, or start if there is no path."""
    came = {start: None}
    todo = deque([start])
    while todo:
        cur = todo.popleft()
        if cur == goal:
            while came[cur] != start and came[cur] is not None:
                cur = came[cur]
            return cur
        for dc, dr in STEPS:
            nxt = (cur[0] + dc, cur[1] + dr)
            if nxt not in came and open_cell(*nxt):
                came[nxt] = cur
                todo.append(nxt)
    return start


class Game:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=len(MAP[0]) * TILE, height=len(MAP) * TILE, bg="black", highlightthickness=0)
        self.canvas.pack()
        for r, line in enumerate(MAP):
            for c, ch in enumerate(line):
                if ch == "#":
                    self.canvas.create_rectangle(c * TILE, r * TILE, (c + 1) * TILE, (r + 1) * TILE, fill="#444", outline="")
                elif ch == "P":
                    self.player = (c, r)
                elif ch == "E":
                    self.enemy = (c, r)
        self.frames = 0
        self.tick()

    def tick(self):
        self.frames += 1
        if self.frames % 12 == 0:                     # enemies move one cell every 12 frames
            far = abs(self.enemy[0] - self.player[0]) + abs(self.enemy[1] - self.player[1]) > 8
            if far:                                   # wander: any open neighbour
                options = [(self.enemy[0] + dc, self.enemy[1] + dr) for dc, dr in STEPS]
                self.enemy = random.choice([o for o in options if open_cell(*o)] or [self.enemy])
            else:
                self.enemy = next_step(self.enemy, self.player)
            if self.enemy == self.player:             # demo: caught, so the player jumps to a free corner
                self.player = (1, 1) if self.player != (1, 1) else (10, 5)
        self.draw()
        self.root.after(16, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("moving")
        for (col, row), colour in ((self.player, "yellow"), (self.enemy, "red")):
            c.create_oval(col * TILE + 4, row * TILE + 4, (col + 1) * TILE - 4, (row + 1) * TILE - 4,
                          fill=colour, outline="", tags="moving")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Chase")
    Game(root)
    root.mainloop()
