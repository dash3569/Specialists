"""The slots with saved games: to load one from the title, or to save in one from town."""
import time

import saving
import theme
from menu import Button, Menu
from parts import small

ROW = 106


class Saves(Menu):
    def __init__(self, back_to, title_screen, adventure=None):
        """adventure: save this one. None: load."""
        super().__init__()
        self.back_to, self.title_screen, self.adventure = back_to, title_screen, adventure
        self.slots, self.sure = saving.slots(), None
        self.at = str((adventure.slot if adventure else saving.newest()) or 1)

    def buttons(self):
        return [Button(str(slot), 34, 92 + i * ROW, 234, 136 + i * ROW, self.words(slot, what), lambda slot=slot: self.choose(slot),
                       False, bool(self.adventure) or isinstance(what, dict)) for i, (slot, what) in enumerate(self.slots)] \
            + [Button("back", 26, 696, 166, 728, "Back", self.back)]

    def words(self, slot, what):
        if not self.adventure:
            return f"Play game {slot}"
        return "Really replace it?" if self.sure == slot else "Save again" if slot == self.adventure.slot else \
            f"Save as game {slot}" if not what else f"Replace game {slot}"

    def go_to(self, name):
        if name != self.at:
            self.sure = None
        super().go_to(name)

    def choose(self, slot):
        if self.adventure:
            what = dict(self.slots)[slot]
            if what and slot != self.adventure.slot and self.sure != slot:
                self.at, self.sure = str(slot), slot
                self.redraw()
                return
            done = saving.save(self.adventure, slot)
            self.slots, self.sure = saving.slots(), None
            self.window.play("page")
            self.say(f"Game {slot}", "Saved. From now on this game saves itself here when you come home to Thornwatch." if done else
                     "It couldn't be saved. Is the disk full?")
            return
        from thornwatch import Thornwatch
        game = saving.load(slot)
        if not game:
            self.say(f"Game {slot}", "This save can't be read.")
            return
        self.window.play("town")
        town = Thornwatch(game, self.title_screen)
        town.story = ("Thornwatch", "The guards on the wall know you by now. The gate swings open.")
        self.window.show(town)

    def back(self):
        self.window.show(self.back_to)

    def draw_page(self, window):
        window.panel(10, 10, 1146, 676)
        window.text(34, 26, "Save the game" if self.adventure else "Saved games", 28, theme.GOLD)
        window.box(34, 74, 1122, 76, theme.EDGE)
        for i, (slot, what) in enumerate(self.slots):
            y = 92 + i * ROW
            if isinstance(what, dict):
                window.text(260, y, ", ".join(f"{name}, {job} {level}" for name, job, level in what["who"]), 15, theme.TEXT, width=860)
                when = time.strftime("%d %B %Y, %H:%M", time.localtime(what["saved"]))
                small(window, 260, y + 46, f"Day {what['day']}. {'Easy' if what['easy'] else 'Normal'}. Saved on {when}.", theme.DIM)
            else:
                small(window, 260, y + 12, "This save can't be read." if what else "Empty", theme.WARM if what else theme.DIM)
        if not self.slots:
            small(window, 34, 100, "This copy of the game doesn't know where to keep its saves.", theme.DIM)
        window.panel(10, 684, 1146, 740)
        small(window, 190, 703, "The game also saves itself every time you come home to Thornwatch.", theme.DIM)
