"""The title screen and the Credits / License screen."""
import random

import theme
import title_art
from license_text import credit_lines


class TitleScreen:
    def __init__(self):
        self.chosen = 0
        self.painting = title_art.paint()
        self.done = 0.0              # how much of the picture is painted
        self.art = None
        self.note = False            # the "not built yet" message
        self.sure = False            # Quit was chosen once
        self.window = None

    def choices(self):
        return (("New game", self.new_game), ("Credits and license", self.credits),
                ("Really quit?" if self.sure else "Quit", self.quit))

    # ---------- choosing ----------
    def new_game(self):
        self.note = True
        self.window.redraw()

    def credits(self):
        self.window.show(CreditsScreen(self))

    def quit(self):
        if self.sure:
            self.window.close()
        else:
            self.sure = True
            self.window.redraw()

    def close_note(self):
        self.note = False
        self.window.redraw()

    def choose(self, number):
        if number != self.chosen:
            self.chosen, self.sure = number, False
            self.window.redraw()

    def key(self, window, name):
        if self.note:
            if name in ("return", "space", "escape"):
                self.close_note()
        elif name in ("left", "up", "right", "down"):
            self.choose((self.chosen + (1 if name in ("right", "down") else -1)) % 3)
        elif name in ("return", "space"):
            self.choices()[self.chosen][1]()
        elif name == "escape" and self.sure:
            self.sure = False
            window.redraw()

    # ---------- drawing ----------
    def draw(self, window):
        self.window = window
        if self.art:
            window.picture("title", self.art, -1, 0)
            for width, colour in ((4, theme.EDGE_DARK), (2, theme.EDGE)):        # a thin frame round it all
                for x0, y0, x1, y1 in ((0, 0, theme.WIDTH, width), (0, theme.HEIGHT - width, theme.WIDTH, theme.HEIGHT),
                                       (0, 0, width, theme.HEIGHT), (theme.WIDTH - width, 0, theme.WIDTH, theme.HEIGHT)):
                    window.box(x0, y0, x1, y1, colour)
            self.draw_flame(window)
        else:
            self.draw_progress(window)
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, -2), (-2, 2), (2, 2), (4, 6)):
            window.text(theme.WIDTH / 2 + dx, 46 + dy, theme.TITLE, 56, "#1c1018", anchor="center")
        window.text(theme.WIDTH / 2, 46, theme.TITLE, 56, "#f0c870", anchor="center")
        window.panel(198, 672, 958, 736)
        for i, (words, action) in enumerate(self.choices()):
            x = 214 + i * 246
            window.button(x, 686, x + 236, 722, words, action, i == self.chosen, lambda i=i: self.choose(i))
        if self.note:
            self.draw_note(window)

    def draw_progress(self, window):
        window.canvas.delete("progress")
        window.box(428, 372, 728, 378, theme.PANEL_DARK, "progress")
        window.box(428, 372, 428 + 300 * self.done, 378, theme.EDGE, "progress")

    def draw_flame(self, window):
        """The fighter's torch, a little different each time."""
        window.canvas.delete("flame")
        x, y = title_art.torch_place()
        lean, tall = random.choice((-1, 0, 0, 1)), random.choice((3, 4, 5))
        for dx, dy, wide, high, colour in ((-1, -2, 4, 3, "#d64616"), (lean, -tall, 2, tall, "#f68a22"),
                                           (0, -2, 2, 2, "#ffd054"), (0, -1, 1, 1, "#fff6c8")):
            left, top = (x + dx) * theme.PIXEL - 1, (y + dy) * theme.PIXEL
            window.box(left, top, left + wide * theme.PIXEL, top + high * theme.PIXEL, colour, "flame")

    def draw_note(self, window):
        window.areas = []
        window.panel(328, 270, 828, 470)
        window.text(578, 302, "The gates are still shut", 22, theme.GOLD, anchor="center")
        window.text(578, 358, "Making your party is being built. It comes in a later step.", 15, family=theme.MONO,
                    bold=False, anchor="center", width=440)
        window.button(498, 408, 658, 444, "Back", self.close_note, True)

    def tick(self, window):
        if self.art:
            if not self.note:
                self.draw_flame(window)
            return
        try:
            for _ in range(12):
                self.done = next(self.painting)
            self.draw_progress(window)
        except StopIteration as finished:
            self.art = finished.value
            window.redraw()


class CreditsScreen:
    LINES = 29                       # how many fit on the page
    LETTERS = 112

    def __init__(self, back_to):
        self.back_to = back_to
        self.lines = credit_lines(self.LETTERS)
        self.first = 0
        self.window = None

    def back(self):
        self.window.show(self.back_to)

    def scroll(self, window, lines):
        last = max(0, len(self.lines) - self.LINES)
        first = max(0, min(last, self.first + lines))
        if first != self.first:
            self.first = first
            window.redraw()

    def key(self, window, name):
        jumps = {"up": -1, "down": 1, "pageup": -self.LINES + 2, "pagedown": self.LINES - 2, "space": self.LINES - 2,
                 "home": -len(self.lines), "end": len(self.lines)}
        if name in ("escape", "return", "backspace"):
            self.back()
        elif name in jumps:
            self.scroll(window, jumps[name])

    def wheel(self, window, steps):
        self.scroll(window, steps * 3)

    def draw(self, window):
        self.window = window
        window.panel(10, 10, 1146, 676)
        window.text(34, 26, "Credits and license", 26, theme.GOLD)
        for i, line in enumerate(self.lines[self.first:self.first + self.LINES]):
            window.text(34, 76 + i * 20, line, 14, family=theme.MONO, bold=False)
        # the scroll bar: click above or below the handle to turn the page
        top, bottom, all_lines = 76, 656, max(self.LINES, len(self.lines))
        start = top + (bottom - top) * self.first / all_lines
        end = top + (bottom - top) * min(all_lines, self.first + self.LINES) / all_lines
        window.box(1114, top, 1128, bottom, theme.PANEL_DARK)
        window.box(1116, start, 1126, end, theme.EDGE)
        window.click_area(1106, top, 1134, start, lambda: self.scroll(window, -self.LINES + 2))
        window.click_area(1106, end, 1134, bottom, lambda: self.scroll(window, self.LINES - 2))
        window.panel(10, 684, 1146, 740)
        window.button(26, 696, 166, 728, "Back", self.back, True)
        window.text(190, 703, "Up and Down, Page Up and Page Down, or the mouse wheel: read on", 14, theme.DIM,
                    theme.MONO, False)
