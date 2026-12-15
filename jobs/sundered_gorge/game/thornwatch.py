"""Thornwatch, the safe town: a menu of its places. Pictures of them come later."""
import theme
from explore import Explore
from menu import Button, Menu
from parts import VIEW, draw_cards, draw_keys, draw_story, draw_wilds, small
from sheet import Sheet
from warrens import WARRENS

# name, what the sign says, what is seen from outside, what it is for (None: it is open)
PLACES = (
    ("gate", "The gate", "The road to the gorge starts here. The night watch shuts it at dark.", None),
    ("inn", "The Crooked Lamp", "Warm, loud and a little crooked. Somebody always knows something.", None),
    ("chapel", "The chapel", "Healing and potions, and the dead brought back for nothing.",
     "The priest isn't here yet. For now, a night in town heals everybody, even the dead."),
    ("smithy", "The smithy", "Swords, shields and armour. You hear it before you see it.",
     "The smith is still lighting the fire. The shops come once fighting is built."),
    ("store", "The general store", "Rope, torches, oil and rations, and a bell on the door.",
     "The shelves are still empty. The shops come once fighting is built."),
)
ARRIVE = ("You reach Thornwatch", "The last walled town before the wilds. Guards look you over from the wall, shrug, "
                                  "and let you in.\n\nHalf a day's march away, the gorge is waiting.")
BACK_AGAIN = ("Back in Thornwatch", "It is dark by the time you knock at the gate. The guards count you, look surprised, and "
                                   "let you in.\n\nA new day, and perhaps some new talk at the inn.")
CARRIED = ("Carried home", "You wake in Thornwatch. The guards found you at the mouth of the gorge, and carried all four of "
                           "you back.\n\nNobody says a word about it. They don't have to.")


class Thornwatch(Menu):
    first_button = "gate"

    def __init__(self, adventure, title_screen):
        super().__init__()
        self.adventure, self.title_screen = adventure, title_screen
        self.story = ARRIVE
        self.leaving = False         # "Main menu" was chosen once

    def buttons(self):
        rows = [Button(name, 34, 92 + i * 70, 264, 134 + i * 70, sign, lambda name=name: self.visit(name))
                for i, (name, sign, _, _) in enumerate(PLACES)]
        return rows + [Button("leave", 34, 464, 264, 500, "Really leave?" if self.leaving else "Main menu", self.leave,
                              size=15)]

    def go_to(self, name):
        if name != self.at:
            self.leaving = False
        super().go_to(name)

    def visit(self, name):
        self.at, self.leaving = name, False
        if name == "inn":
            self.window.play("door")
            words = self.adventure.rumour()
            self.story = ("At the Crooked Lamp", f"Somebody leans over and says:\n\n\"{words}\"\n\nIs it true? Hard to say.")
            self.redraw()
            return
        if name == "gate":
            self.window.play("door")
            self.window.show(Explore(self.adventure, WARRENS, self.come_home, self.title_screen))
            return
        for one, sign, _, not_yet in PLACES:
            if one == name:
                self.say(sign, not_yet)

    def come_home(self, carried=False):
        """carried: the party lost a fight."""
        self.story = CARRIED if carried else BACK_AGAIN
        self.window.play("town")
        self.window.show(self)

    def open_sheet(self, number):
        self.leaving = False
        self.window.play("page")
        self.window.show(Sheet(self.adventure, number, "town", self))

    def key(self, window, name):
        if name == "c" and not self.note:
            self.open_sheet(0)
        else:
            super().key(window, name)

    def back(self):
        self.at = "leave"
        self.leave()

    def leave(self):
        if self.leaving:
            self.window.show(self.title_screen)
        else:
            self.leaving = True
            self.redraw()

    def draw_page(self, window):
        window.panel(*VIEW)
        window.text(34, 26, "Thornwatch", 30, theme.GOLD)
        window.text(820, 36, f"Day {self.adventure.day}", 17, theme.DIM, anchor="ne")
        window.box(34, 74, 814, 76, theme.EDGE)
        for i, (_, _, outside, _) in enumerate(PLACES):
            small(window, 286, 104 + i * 70, outside, theme.TEXT if self.at == PLACES[i][0] else theme.DIM, 530, 14)
        small(window, 286, 474, "Your party will be lost: the game can't save yet." if self.leaving else
              "Back to the title screen.", theme.WARM if self.leaving else theme.DIM)
        draw_wilds(window, "Thornwatch")
        draw_story(window, *self.story)
        draw_cards(window, self.adventure.heroes, open_sheet=self.open_sheet)
        draw_keys(window, (("Arrows", "choose"), ("Enter", "go in"), ("C", "character sheet"), ("Esc", "main menu"), ("F10", "sound"), ("F11", "full screen")))
