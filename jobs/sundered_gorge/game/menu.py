"""Menu: a screen made of buttons, for the mouse or the keyboard.

A screen based on Menu lists its buttons in buttons() and draws the rest in draw_page(). The arrow keys move to the
nearest button in that direction, Tab to the next one, Enter or Space presses it, Escape calls back().
"""
from collections import namedtuple

import theme

Button = namedtuple("Button", "name x0 y0 x1 y1 words action chosen enabled size", defaults=(False, True, 17))
WAYS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


class Menu:
    first_button = None          # the name of the button that starts with the gold edge

    def __init__(self):
        self.window = None
        self.at = self.first_button
        self.note = None             # a message on top of everything: (title, words)

    # ---------- for each screen to fill in ----------
    def buttons(self):
        return []

    def draw_page(self, window):
        pass

    def back(self):
        pass

    # ---------- the same for all ----------
    def redraw(self):
        self.window.redraw()

    def say(self, title, words):
        self.note = (title, words)
        self.redraw()

    def press(self, button):
        self.window.play("click")
        button.action()

    def close_note(self):
        self.window.play("click")
        self.note = None
        self.redraw()

    def go_to(self, name):
        if name != self.at:
            self.at = name
            self.redraw()

    def draw(self, window):
        self.window = window
        self.draw_page(window)
        buttons = [b for b in self.buttons() if b.enabled]
        if buttons and self.at not in [b.name for b in buttons]:
            self.at = buttons[0].name
        for b in self.buttons():
            window.button(b.x0, b.y0, b.x1, b.y1, b.words, lambda b=b: self.press(b), b.chosen, lambda name=b.name: self.go_to(name),
                          b.size, b.enabled, b.name == self.at)
        if self.note:
            window.areas = []
            window.panel(298, 262, 858, 482)
            window.text(578, 296, self.note[0], 22, theme.GOLD, anchor="center")
            window.text(578, 362, self.note[1], 15, family=theme.MONO, bold=False, anchor="center", width=500)
            window.button(498, 424, 658, 460, "Back", self.close_note, True)

    def key(self, window, name):
        if self.note:
            if name in ("return", "space", "escape"):
                self.close_note()
            return
        buttons = [b for b in self.buttons() if b.enabled]
        here = next((b for b in buttons if b.name == self.at), None)
        if name == "escape":
            self.back()
        elif not here:
            return
        elif name in ("return", "space"):
            self.press(here)
        elif name in ("tab", "iso_left_tab"):
            step = 1 if name == "tab" else -1
            self.go_to(buttons[(buttons.index(here) + step) % len(buttons)].name)
        elif name in WAYS:
            self.go_to(self.nearest(here, buttons, *WAYS[name]).name)

    @staticmethod
    def nearest(here, buttons, dx, dy):
        """The closest button that way. Being straight ahead counts for more than being near."""
        best, least = here, None
        for b in buttons:
            ahead = ((b.x0 + b.x1 - here.x0 - here.x1) * dx + (b.y0 + b.y1 - here.y0 - here.y1) * dy) / 2
            if b is here or ahead <= 4:
                continue
            if dx:
                aside = max(0, b.y0 - here.y1, here.y0 - b.y1)
            else:
                aside = max(0, b.x0 - here.x1, here.x0 - b.x1)
            distance = ahead + 3 * aside + (abs(b.x0 - here.x0) * 0.1 if dy else abs(b.y0 - here.y0) * 0.1)
            if least is None or distance < least:
                best, least = b, distance
        return best
