"""Sitting with the elder of the Mire-folk: trade, and questions."""
import mire_mound
import shop
import theme
from menu import Button, Menu
from parts import VIEW, draw_cards, draw_keys, draw_story, draw_wilds, small


class MireTrade(Menu):
    first_button = "ask"

    def __init__(self, adventure, back_to):
        super().__init__()
        self.adventure, self.back_to = adventure, back_to
        self.story = ("The elder", "\"Dry-feet pay with shine. Shine is good for lamps. What do you need?\"")

    def buttons(self):
        rows = [Button(name, 34, 100 + i * 80, 314, 142 + i * 80, f"{cost} gold", lambda name=name: self.trade(name), False,
                       shop.purse(self.adventure.heroes) >= cost) for i, (name, cost, _, _) in enumerate(mire_mound.wares(self.adventure))]
        return rows + [Button("ask", 34, 400, 314, 442, "Ask about the shrine", self.ask, size=15),
                       Button("back", 34, 464, 264, 500, "Stand up", self.back, size=15)]

    def trade(self, name):
        done, words = mire_mound.trade(self.adventure, name)
        self.window.play("coins" if done else "click")
        self.story = ("A trade" if done else "The elder", words)
        self.redraw()

    def ask(self):
        self.story = ("The elder", mire_mound.ask(self.adventure))
        self.redraw()

    def back(self):
        self.window.show(self.back_to)

    def draw_page(self, window):
        window.panel(*VIEW)
        window.text(34, 26, "The elder of the Mire-folk", 28, theme.GOLD)
        window.text(820, 38, f"{shop.purse(self.adventure.heroes):g} gold", 16, theme.GOLD, anchor="ne")
        window.box(34, 74, 814, 76, theme.EDGE)
        for i, (name, _, what, more) in enumerate(mire_mound.wares(self.adventure)):
            small(window, 336, 98 + i * 80, what, theme.TEXT, 478, 15)
            small(window, 336, 118 + i * 80, more, theme.DIM, 478, 12)
        draw_wilds(window, "Marsh")
        draw_story(window, *self.story)
        draw_cards(window, self.adventure.heroes)
        draw_keys(window, (("Arrows", "choose"), ("Enter", "trade"), ("Esc", "stand up")))
