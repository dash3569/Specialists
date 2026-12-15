"""A small pixel picture to draw on, in plain Python (no tkinter). window.py puts the result on screen.

Colours are (red, green, blue). They may go outside 0-255 while painting; finish() tidies them up.
"""
import math

BAYER = [[v / 16 - 0.47 for v in row] for row in ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))]


def mix(a, b, t):
    t = 0 if t < 0 else 1 if t > 1 else t
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def times(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def plus(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


class Picture:
    def __init__(self, width, height, colour=(0, 0, 0)):
        self.width, self.height = width, height
        self.rows = [[colour] * width for _ in range(height)]

    def get(self, x, y):
        return self.rows[y][x]

    def put(self, x, y, colour):
        """Set one pixel; anything outside the picture is ignored."""
        x, y = int(x), int(y)
        if 0 <= x < self.width and 0 <= y < self.height:
            self.rows[y][x] = colour

    def rect(self, x0, y0, x1, y1, colour):
        """Filled, both corners included."""
        for y in range(max(0, int(y0)), min(self.height - 1, int(y1)) + 1):
            for x in range(max(0, int(x0)), min(self.width - 1, int(x1)) + 1):
                self.rows[y][x] = colour

    def line(self, points, colour, width=1):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) + 0.5))
            for i in range(steps + 1):
                x, y = round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps)
                for k in range(width):
                    self.put(x - width // 2 + k, y, colour)

    def polygon(self, points, colour):
        for y in range(max(0, math.floor(min(p[1] for p in points))),
                       min(self.height - 1, math.ceil(max(p[1] for p in points))) + 1):
            middle, cuts = y + 0.01, []
            for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
                if (y0 <= middle) != (y1 <= middle):
                    cuts.append(x0 + (middle - y0) * (x1 - x0) / (y1 - y0))
            cuts.sort()
            for a, b in zip(cuts[::2], cuts[1::2]):
                for x in range(round(a), round(b) + 1):
                    self.put(x, y, colour)

    def art(self, x, y, rows, colours, outline=None):
        """Letters as pixels, standing on (x, y): x is the left side, y the bottom row. "." is see-through."""
        cells = {(x + i, y - len(rows) + 1 + j): colours[letter]
                 for j, row in enumerate(rows) for i, letter in enumerate(row) if letter != "."}
        if outline:
            for a, b in cells:
                for near in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if near not in cells:
                        self.put(*near, outline)
        for (a, b), colour in cells.items():
            self.put(a, b, colour)

    def finish(self, step=15):
        """Cut the colours down to a few shades, with a dot pattern between them: the old-game look."""
        for y, row in enumerate(self.rows):
            dots = BAYER[y % 4]
            self.rows[y] = [tuple([0 if v < 0 else 255 if v > 255 else v for v in
                                   [round(c / step + dots[x % 4]) * step for c in colour]])
                            for x, colour in enumerate(row)]

    def ppm(self, size=1.0):
        """The picture as the bytes of a .ppm file, each pixel drawn size times bigger."""
        wide, high = max(1, round(self.width * size)), max(1, round(self.height * size))
        columns = [min(self.width - 1, int(x / size)) for x in range(wide)]
        made, made_from, out = b"", -1, [b"P6 %d %d 255\n" % (wide, high)]
        for y in range(high):
            at = min(self.height - 1, int(y / size))
            if at != made_from:
                row = [bytes(max(0, min(255, int(v))) for v in colour) for colour in self.rows[at]]
                made, made_from = b"".join([row[x] for x in columns]), at
            out.append(made)
        return b"".join(out)
