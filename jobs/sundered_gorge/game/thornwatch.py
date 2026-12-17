"""Thornwatch, the safe town: a menu of its places. Pictures of them come later."""
import saving
import theme
import traitor
from menu import Button, Menu
from people_screen import Ending, People
from parts import VIEW, draw_cards, draw_keys, draw_story, draw_wilds, small
from saves_screen import Saves
from sheet import Sheet
from shop_screen import Shop
from wilds_screen import Wilds

# name, what the sign says, what is seen from outside, what it is for (None: it is open)
PLACES = (
    ("gate", "The gate", "The road to the gorge starts here. The night watch shuts it at dark.", None),
    ("inn", "The Crooked Lamp", "Warm, loud and a little crooked. Somebody always knows something.", None),
    ("beds", "Beds at the inn", "Straw, a blanket and a bolt on the door. Rest until everybody is well.", None),
    ("chapel", "The chapel", "Healing and potions, and the dead brought back for nothing.", None),
    ("smithy", "The smithy", "Swords, shields and armour. You hear it before you see it.",
     None),
    ("store", "The general store", "Rope, torches, oil and rations, and a bell on the door.",
     None),
    ("people", "The townsfolk", "Who lives here, and who could be trusted. The captain listens, too.", None),
)
ROW = 52                     # from one place to the next
ARRIVE = ("You reach Thornwatch", "The last walled town before the wilds. Guards look you over from the wall, shrug, "
                                  "and let you in.\n\nHalf a day's march away, the gorge is waiting.")
BACK_AGAIN = ("Back in Thornwatch", "It is dark when you knock at the gate. The guards count you, and let you in.")
CARRIED = ("Carried home", "The guards carried all four of you back, and the priest did the rest.")


class Thornwatch(Menu):
    first_button = "gate"

    def __init__(self, adventure, title_screen):
        super().__init__()
        self.adventure, self.title_screen = adventure, title_screen
        self.story = ARRIVE
        self.leaving = False         # "Main menu" was chosen once
        self.kept = True             # the last time it saved itself, that worked

    def buttons(self):
        rows = [Button(name, 34, 90 + i * ROW, 264, 130 + i * ROW, sign, lambda name=name: self.visit(name))
                for i, (name, sign, _, _) in enumerate(PLACES)]
        return rows + [Button("leave", 34, 464, 264, 500, "Really leave?" if self.leaving else "Main menu", self.leave, size=15),
                       Button("save", 286, 464, 516, 500, "Save the game", self.save, size=15),
                       Button("export", 538, 464, 814, 500, "For later adventures", self.export, size=15)]

    def keep(self):
        """Save by itself. A game without a slot finds an empty one."""
        self.kept = saving.save(self.adventure)

    def save(self):
        self.leaving = False
        self.window.show(Saves(self, self.title_screen, self.adventure))

    def export(self):
        self.leaving = False
        folder = saving.export(self.adventure)
        self.say("For later adventures", f"The party as it is now is written down for other adventures, in {folder}." if folder else
                 "It couldn't be written. Is the disk full?")

    def go_to(self, name):
        if name != self.at:
            self.leaving = False
        super().go_to(name)

    def visit(self, name):
        self.at, self.leaving = name, False
        if name == "inn":
            self.window.play("door")
            words = self.adventure.rumour()
            self.story = ("At the Crooked Lamp", f"Somebody leans over and says:\n\n\"{words}\"\n\n{self.adventure.whispered() or 'Is it true? Hard to say.'}")
            self.redraw()
            return
        if name == "beds":
            self.rest()
            return
        if name == "chapel" and self.adventure.dead():
            self.pray()
            return
        if name == "people":
            self.window.play("door")
            self.window.show(People(self.adventure, self))
            return
        if name in ("smithy", "store", "chapel"):
            self.window.play("door")
            self.window.show(Shop(self.adventure, name, self))
            return
        if name == "gate":
            cannot = [hero["name"].split()[0] for hero in self.adventure.heroes
                      if hero["condition"] == "dead" or hero["hit_points"] <= 0]
            if cannot:
                self.say("The gate", f"The guards shake their heads: {' and '.join(cannot)} can't even stand. "
                                     "Try the chapel for the dead, and a bed for the rest.")
                return
            self.keep()
            self.window.play("door")
            self.window.show(Wilds(self.adventure, self, self.title_screen))
            return
        for one, sign, _, not_yet in PLACES:
            if one == name:
                self.say(sign, not_yet)

    def rest(self):
        if not self.adventure.hurt() and not self.adventure.ready_to_rise():
            self.say("Beds at the inn", "Everybody who could use a bed is well already.")
            return
        days = self.adventure.rest()
        if not days:
            self.adventure.night()
            days = 1
        risen = self.adventure.level_up()
        words = f"{'A day passes' if days == 1 else f'{days} days pass'}. Soup, sleep and clean bandages."
        dead = self.adventure.dead()
        words += f"\n\nEverybody is well, but for {' and '.join(hero['name'].split()[0] for hero in dead)}: that is work " \
                 "for the chapel." if dead else "\n\nEverybody is well again, and every spell is ready."
        if risen:
            words = words.split("\n\n")[0] + "\n\n" + "\n".join(risen)
            if self.adventure.ready_to_rise():
                words += "\nAnother night would teach more."
        self.story = ("Stronger" if risen else "Rested", words)
        self.keep()
        self.window.play("won" if risen else "town")
        self.redraw()

    def pray(self):
        raised = [hero["name"].split()[0] for hero in self.adventure.raise_dead()]
        self.story = ("At the chapel", f"The priest talks for a long time to somebody who isn't there.\n\n{' and '.join(raised)} "
                                       f"{'opens their' if len(raised) == 1 else 'open their'} eyes, very weak. A few days in bed "
                                       "would help.")
        self.keep()
        self.window.play("heal")
        self.redraw()

    def come_home(self, carried=False):
        """carried: the party lost a fight."""
        title, words = CARRIED if carried else BACK_AGAIN
        dead = [hero["name"].split()[0] for hero in self.adventure.dead()]
        lines = [words, *self.adventure.news]
        if dead:
            lines.append(f"{' and '.join(dead)} must go to the chapel.")
        elif self.adventure.hurt():
            lines.append("Some of you could use a bed.")
        risen = [hero["name"].split()[0] for hero in self.adventure.ready_to_rise()]
        if risen:
            lines.append(f"A night at the inn, and {' and '.join(risen) if len(risen) < 4 else 'all of you'} will be a level higher.")
        if traitor.suspicious(self.adventure) and not self.adventure.done & {"exposed", "told of traitor"}:
            self.adventure.done.add("told of traitor")
            lines.append("Somebody in this town is a traitor. Look at the townsfolk with new eyes.")
        self.keep()
        self.story = (title, "\n\n".join(lines))
        self.window.play("town")
        self.window.show(Ending(self.adventure, self) if traitor.finished(self.adventure) else self)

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
        self.keep()
        if self.leaving or self.kept:
            self.leaving = False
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
            small(window, 286, 101 + i * ROW, outside, theme.TEXT if self.at == PLACES[i][0] else theme.DIM, 530, 14)
        if not self.kept:
            small(window, 300, 46, "Not saved! Choose \"Save the game\".", theme.WARM)
        elif self.adventure.slot:
            small(window, 300, 46, f"Saved as game {self.adventure.slot}", theme.DIM)
        draw_wilds(window, "Thornwatch")
        draw_story(window, *self.story)
        draw_cards(window, self.adventure.heroes, open_sheet=self.open_sheet)
        draw_keys(window, (("Arrows", "choose"), ("Enter", "go in"), ("C", "character sheet"), ("Esc", "main menu"), ("F10", "sound"), ("F11", "full screen")))
