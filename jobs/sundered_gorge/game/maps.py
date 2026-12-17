"""Draws the map of a lair: only what the party has seen so far."""
import theme
from level import DEEP, WAYS
from parts import MAP, VIEW

PAPER, RED = "#e8d6ae", "#b02c22"
WOOD = "#8c5830"
SMALL, SMALL_WIDE, SMALL_HIGH = 21, 13, 11       # the corner map: size of a square, and how many fit


def draw_small(window, cave, open_big):
    """The corner map, with the party in the middle."""
    window.panel(*MAP, theme.PARCHMENT)
    window.text(MAP[0] + 18, MAP[1] + 8, "Map", 22, "#50341e")
    left, top = cave.at[0] - SMALL_WIDE // 2, cave.at[1] - SMALL_HIGH // 2
    squares = [(x, y) for x, y in cave.seen if 0 <= x - left < SMALL_WIDE and 0 <= y - top < SMALL_HIGH]
    draw_squares(window, cave, squares, MAP[0] + 12 - left * SMALL, MAP[1] + 46 - top * SMALL, SMALL)
    window.box(MAP[2] - 44, MAP[1] + 6, MAP[2] - 16, MAP[1] + 50, theme.PARCHMENT)
    draw_north(window, MAP[2] - 30, MAP[1] + 12)
    window.click_area(*MAP, open_big)


def draw_big(window, cave, close):
    """The whole lair, in place of the view, with the names of the rooms the party has been in."""
    window.panel(*VIEW, theme.PARCHMENT)
    window.text(VIEW[0] + 22, VIEW[1] + 14, cave.level.name, 22, "#50341e")
    draw_north(window, VIEW[2] - 40, VIEW[1] + 18)
    BIG = min(26, (VIEW[2] - VIEW[0] - 40) // cave.level.width, (VIEW[3] - VIEW[1] - 22) // cave.level.height)
    left = (VIEW[0] + VIEW[2]) / 2 - cave.level.width * BIG / 2
    top = (VIEW[1] + VIEW[3]) / 2 - cave.level.height * BIG / 2 + 16
    draw_squares(window, cave, cave.seen, left, top, BIG)
    for name in cave.visited:
        x0, y0, x1, y1 = cave.level.rooms[name].corners
        if x0 == x1:                                     # too small to write in: the name goes beside it
            window.text(left + (x1 + 1) * BIG + 6, top + (y0 + y1 + 1) * BIG / 2, name, 11, theme.INK, anchor="w")
            continue
        if cave.room() and cave.room().name == name and y1 > y0:
            y1 = cave.at[1] - 1 if cave.at[1] - y0 > y1 - cave.at[1] else y1          # keep clear of the party
            y0 = y0 if y1 < cave.at[1] else cave.at[1] + 1
        window.canvas.create_text(window.x(left + (x0 + x1 + 1) * BIG / 2), window.y(top + (y0 + y1 + 1) * BIG / 2),
                                  text=name, fill=theme.INK, justify="center", font=window.font(11),
                                  width=max(64, (x1 - x0 + 1) * BIG - 6) * window.zoom)
    window.click_area(*VIEW, close)


def draw_north(window, x, y):
    window.text(x, y, "N", 15, theme.INK, anchor="n")
    window.line([(x, y + 34), (x, y + 21)], theme.INK, 2)
    window.polygon([(x, y + 17), (x - 4, y + 24), (x + 4, y + 24)], theme.INK)


def draw_squares(window, cave, squares, left, top, size):
    """left, top: where square 0, 0 goes."""
    def at(x, y):
        return left + x * size, top + y * size
    for spot in squares:
        x, y = at(*spot)
        window.box(x, y, x + size + 0.5, y + size + 0.5, PAPER)
    for spot in squares:
        x, y = at(*spot)
        corners = [(x, y), (x + size, y), (x + size, y + size), (x, y + size)]
        walls = [cave.looks_like(spot[0] + dx, spot[1] + dy) for dx, dy in WAYS]
        for i, wall in enumerate(walls):
            if wall == "rock":
                window.line([corners[i], corners[(i + 1) % 4]], theme.INK, 2.5)
            elif wall == "outside":                      # the way out: an arrow pointing to it
                (dx, dy), mx, my, far = WAYS[i], x + size / 2, y + size / 2, size * 0.95
                window.polygon([(mx + dx * far, my + dy * far), (mx + dx * far * 0.6 + dy * 5, my + dy * far * 0.6 + dx * 5),
                                (mx + dx * far * 0.6 - dy * 5, my + dy * far * 0.6 - dx * 5)], theme.INK)
        if cave.level.tile(*spot) == DEEP and not cave.drained:
            window.box(x + 1, y + 1, x + size - 1, y + size - 1, "#4a7c86")
        if spot in cave.level.stairs:
            for i in range(1, 5):
                window.line([(x + 3, y + size * i / 5), (x + size - 3, y + size * i / 5)], theme.INK, 2)
        if spot in cave.traps_known - cave.traps_gone:
            for a, b in (((.25, .25), (.75, .75)), ((.75, .25), (.25, .75))):
                window.line([(x + a[0] * size, y + a[1] * size), (x + b[0] * size, y + b[1] * size)], RED, 2.5)
        look = cave.looks_like(*spot)
        if look in ("door", "doorway"):
            middle, thick, upright = size / 2, size * 0.14, walls[0] == "rock"
            for a, b in (((0, 1),) if look == "door" else ((0, 0.25), (0.75, 1))):       # open: only the posts
                if upright:
                    window.box(x + middle - thick, y + a * size, x + middle + thick, y + b * size, WOOD)
                else:
                    window.box(x + a * size, y + middle - thick, x + b * size, y + middle + thick, WOOD)
    x, y = at(cave.at[0] + 0.5, cave.at[1] + 0.5)
    (dx, dy), k = WAYS[cave.facing], size * 0.36
    window.polygon([(x + dx * k, y + dy * k), (x - dx * k + dy * k * 0.8, y - dy * k + dx * k * 0.8),
                    (x - dx * k - dy * k * 0.8, y - dy * k - dx * k * 0.8)], RED, "#ffecc8", 1)
