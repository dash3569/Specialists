# Example: Tile maze from strings, one-lane corridors, movement that turns only at cell centres, reachability check
# Use when: maze, grid, tiles, tile map, level map, walls, corridor, lane, cell, cell centre, turn, stuck in wall, through walls, pac, dots, pellets, flood fill, reachable, row length
import tkinter as tk

TILE = 24
MAZE = [                                      # every row the same length, walls all round
    "###############",
    "#......#......#",
    "#.###..#..###.#",
    "#.............#",
    "#.###.###.###.#",
    "#......P......#",
    "###############",
]
assert all(len(row) == len(MAZE[0]) for row in MAZE), "every maze row must be the same length"
DIRS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def is_wall(col, row):
    return MAZE[row][col] == "#"


def reachable(start):
    """Flood fill: every open cell the player can walk to from start."""
    seen, todo = {start}, [start]
    while todo:
        col, row = todo.pop()
        for dc, dr in DIRS.values():
            nxt = (col + dc, row + dr)
            if not is_wall(*nxt) and nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


class Game:
    def __init__(self, root):
        self.root = root
        rows, cols = len(MAZE), len(MAZE[0])
        self.canvas = tk.Canvas(root, width=cols * TILE, height=rows * TILE, bg="black", highlightthickness=0)
        self.canvas.pack()
        self.dots = {}
        for r, line in enumerate(MAZE):
            for c, ch in enumerate(line):
                x, y = c * TILE, r * TILE
                if ch == "#":
                    self.canvas.create_rectangle(x, y, x + TILE, y + TILE, fill="#2233aa", outline="")
                elif ch == ".":
                    self.dots[(c, r)] = self.canvas.create_oval(x + 10, y + 10, x + 14, y + 14, fill="white", outline="")
                elif ch == "P":
                    self.col, self.row = c, r
        assert set(self.dots) <= reachable((self.col, self.row)), "some dots can't be reached"
        self.px, self.py = self.col * TILE, self.row * TILE     # pixel position (top-left of the cell)
        self.dir, self.wanted = (0, 0), (0, 0)
        self.speed = 2                                           # TILE must divide evenly by speed
        self.player = self.canvas.create_oval(0, 0, TILE, TILE, fill="yellow", outline="")
        for name, d in DIRS.items():
            root.bind(f"<{name.capitalize()}>", lambda e, d=d: setattr(self, "wanted", d))
        self.tick()

    def tick(self):
        if self.px % TILE == 0 and self.py % TILE == 0:          # exactly on a cell centre: the only place to turn
            self.col, self.row = self.px // TILE, self.py // TILE
            if (self.col, self.row) in self.dots:
                self.canvas.delete(self.dots.pop((self.col, self.row)))
            if not is_wall(self.col + self.wanted[0], self.row + self.wanted[1]):
                self.dir = self.wanted
            if is_wall(self.col + self.dir[0], self.row + self.dir[1]):
                self.dir = (0, 0)                                # stop at the wall, snapped to the centre
        self.px += self.dir[0] * self.speed
        self.py += self.dir[1] * self.speed
        self.canvas.coords(self.player, self.px + 2, self.py + 2, self.px + TILE - 2, self.py + TILE - 2)
        self.root.after(16, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Grid maze")
    Game(root)
    root.mainloop()
