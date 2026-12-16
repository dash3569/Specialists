"""At the gate: which cave to go to. The map of the wilds takes its place in milestone 5."""
import theme
from explore import Explore
from lairs import LAIRS
from menu import Button, Menu
from parts import VIEW, draw_cards, draw_keys, draw_story, draw_wilds, small
from sheet import Sheet

ROW = 92


class Gate(Menu):
    first_button = "lair 0"

    def __init__(self, adventure, town, title_screen):
        super().__init__()
        self.adventure, self.town, self.title_screen = adventure, town, title_screen

    def buttons(self):
        return [Button(f"lair {i}", 34, 100 + i * ROW, 314, 144 + i * ROW, level.name, lambda level=level: self.enter(level))
                for i, (level, _) in enumerate(LAIRS)] + [Button("back", 34, 464, 264, 500, "Stay in town", self.back, size=15)]

    def enter(self, level):
        self.window.play("door")
        self.window.show(Explore(self.adventure, level, self.town.come_home, self.title_screen))

    def back(self):
        self.window.show(self.town)

    def key(self, window, name):
        if name == "c":
            window.play("page")
            window.show(Sheet(self.adventure, 0, "town", self))
        else:
            super().key(window, name)

    def open_sheet(self, number):
        self.window.play("page")
        self.window.show(Sheet(self.adventure, number, "town", self))

    def draw_page(self, window):
        window.panel(*VIEW)
        window.text(34, 26, "Where to?", 30, theme.GOLD)
        window.box(34, 74, 814, 76, theme.EDGE)
        for i, (level, words) in enumerate(LAIRS):
            broken = level.name in self.adventure.broken
            small(window, 336, 104 + i * ROW, words + (" You have beaten it." if broken else ""),
                  theme.TEXT if self.at == f"lair {i}" else theme.DIM, 478, 14)
        draw_wilds(window, "Thornwatch")
        draw_story(window, "At the gate", "The guards lift the bar. \"Half a day to the gorge. Be back before dark, or bring a good "
                                          "story.\"")
        draw_cards(window, self.adventure.heroes, open_sheet=self.open_sheet)
        draw_keys(window, (("Arrows", "choose"), ("Enter", "set out"), ("C", "character sheet"), ("Esc", "stay in town")))
