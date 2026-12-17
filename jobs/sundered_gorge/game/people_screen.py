"""The people of Thornwatch, one of whom is a traitor; and the ending. The rules are in traitor.py."""
import beasts
import rules_tables as rules
import saving
import theme
import traitor
import wilds
from menu import Button, Menu
from parts import MAP, VIEW, draw_cards, draw_keys, draw_story, small
from pixels import Picture
from sheet import Sheet
from wilds_screen import Wilds

GREY, BROWN, PLATE = (112, 116, 124), (122, 84, 54), (24, 19, 18)
LOOKS = {                        # how everybody looks: hair, beard, what is under the cloak
    "Hobb": ((150, 146, 140), True, (92, 44, 40)), "Ansa": ((120, 60, 36), False, (70, 96, 120)), "Tam": ((190, 150, 80), False, (214, 206, 180)),
    "Corvin": ((40, 36, 40), False, (44, 48, 72)), "Wenna": ((196, 196, 200), False, (176, 168, 150)), "Dorn": ((60, 40, 30), True, (96, 72, 52))}
ROW = 52


def portrait(name):
    """Somebody in their cloak."""
    hair, beard, shirt = LOOKS[name]
    cloak = GREY if traitor.suspect(name).cloak == "grey" else BROWN
    p = beasts.person(cloak, (196, 160, 84), hair=hair, beard=beard, robe=True, weapon=None)
    p.polygon([(27, 34), (33, 34), (36, 66), (24, 66)], shirt)
    p.line([(26, 34), (23, 66)], (26, 18, 16))
    p.line([(34, 34), (37, 66)], (26, 18, 16))
    return p


class People(Menu):
    first_button = traitor.NAMES[0]
    pictures = {}

    def __init__(self, adventure, town):
        super().__init__()
        self.adventure, self.town = adventure, town
        self.who = traitor.NAMES[0]
        told = traitor.confide(adventure)
        self.story = ("To a priest", told) if told else ("The people of Thornwatch", (
            "One of these six writes to the Keeper." if traitor.suspicious(adventure) else
            "Good people, as far as you know. They nod, and go on with their work.") if "exposed" not in adventure.done else
            "Five of them can look each other in the eye again.")

    def buttons(self):
        game = self.adventure
        rows = [Button(name, 34, 90 + i * ROW, 224, 128 + i * ROW, name, lambda name=name: self.choose(name), name == self.who)
                for i, name in enumerate(traitor.NAMES)]
        if traitor.suspicious(game) and "exposed" not in game.done:
            thief, chance = traitor.search_chance(game)
            rows += [Button("search", 244, 416, 442, 452, f"Search room ({chance}%)", self.search, False, thief is not None, 14),
                     Button("pocket", 450, 416, 628, 452, f"Pocket ({traitor.pocket_chance(game)[1]}%)", self.pocket, False, thief is not None, 14),
                     Button("accuse", 636, 416, 814, 452, f"Accuse {self.who}", self.accuse, size=14)]
        return rows + [Button("back", 34, 464, 264, 500, "Back", self.back, size=15)]

    def go_to(self, name):
        if name in traitor.NAMES:
            self.who = name
        super().go_to(name)

    def choose(self, name):
        self.who = name
        self.redraw()

    def search(self):
        title, words = traitor.search_room(self.adventure, self.who)
        self.window.play({"Found!": "won", "Caught!": "stuck"}.get(title, "cloth"))
        self.story = (title, words)
        self.town.keep()
        self.redraw()

    def pocket(self):
        title, words = traitor.pick_pocket(self.adventure, self.who)
        self.window.play({"A note": "page", "Caught!": "stuck"}.get(title, "cloth"))
        self.story = (title, words)
        self.town.keep()
        self.redraw()

    def accuse(self):
        title, words = traitor.accuse(self.adventure, self.who)
        self.window.play("won" if title == "The traitor" else "stuck")
        self.story = (title, words)
        self.town.keep()
        self.redraw()

    def back(self):
        if traitor.finished(self.adventure):
            self.window.show(Ending(self.adventure, self.town))
        else:
            self.window.show(self.town)

    def draw_page(self, window):
        game, one = self.adventure, traitor.suspect(self.who)
        window.panel(*VIEW)
        window.text(34, 26, "The people of Thornwatch", 28, theme.GOLD)
        window.box(34, 74, 814, 76, theme.EDGE)
        if self.who not in People.pictures:
            art = portrait(self.who)
            art.rows = [[colour or PLATE for colour in row] for row in art.rows]
            People.pictures[self.who] = art
        window.box(244, 92, 444, 322, theme.PANEL_DARK)
        window.picture(f"person {self.who}", People.pictures[self.who], 254, 98, pixel=3)
        window.text(462, 94, one.name, 22, theme.GOLD)
        small(window, 462, 126, one.job, theme.DIM, 350)
        small(window, 462, 158, one.words, theme.TEXT, 350)
        if "exposed" in game.done and self.who == game.traitor:
            small(window, 244, 340, "In a cell under the gate tower, where it is quite dry.", theme.WARM, 570)
        elif f"cleared {self.who}" in game.done:
            small(window, 244, 340, "It wasn't this one. You know that for certain.", theme.GOLD, 570)
        window.panel(*MAP)
        window.text(MAP[0] + 18, MAP[1] + 8, "The traitor", 22, theme.GOLD)
        lines = traitor.known(game)
        if "exposed" in game.done:
            lines = [f"was {game.traitor}."]
        for i, words in enumerate(lines or ["Nothing yet. The shrine may tell."]):
            small(window, MAP[0] + 20, 60 + i * 26, f"... {words}" if lines else words, theme.TEXT if lines else theme.DIM, 260)
        if traitor.suspicious(game) and "exposed" not in game.done:
            proof = "You can prove it." if game.done & {"letters", "proof"} else "The captain will want something in writing."
            small(window, MAP[0] + 20, 160, proof, theme.DIM, 260)
        draw_story(window, *self.story)
        draw_cards(window, game.heroes, open_sheet=self.open_sheet)
        draw_keys(window, (("Arrows", "choose"), ("Enter", "do it"), ("Esc", "back"), ("F10", "sound"), ("F11", "full screen")))

    def open_sheet(self, number):
        self.window.play("page")
        self.window.show(Sheet(self.adventure, number, "town", self))


class Ending(Wilds):
    """The captain makes them heroes, in front of the gate."""
    def __init__(self, adventure, town):
        adventure.place, adventure.hour = wilds.TOWN, 12
        super().__init__(adventure, town, None)
        traitor.make_heroes(adventure)
        self.where = saving.export(adventure)
        self.at, self.played = "go on", False
        names = [hero["name"].split()[0] for hero in adventure.heroes]
        self.story = ("Heroes of the frontier", f"The whole town stands at the gate. \"{', '.join(names[:-1])} and {names[-1]}.\" The captain says each "
                      f"name as if it were a title. \"Heroes of the frontier.\"\n\nEach of you gets {rules.HERO_REWARD} gold, and a drink at the "
                      "Crooked Lamp for life.")

    def buttons(self):
        return [Button("go on", 300, HIGH_ROW, 548, HIGH_ROW + 36, "Go on", self.go_on, size=15)]

    def go_on(self):
        self.town.story = ("Heroes", "Far away in the gorge something cracks like a frozen lake. The crack in the wall stands open.\n\n"
                           + ("The four of you are written down for later adventures too." if self.where else ""))
        self.town.keep()
        self.window.show(self.town)

    def back(self):
        self.go_on()

    def go_to(self, name):
        Menu.go_to(self, name)

    def key(self, window, name):
        Menu.key(self, window, name)

    def draw_page(self, window):
        if not self.played:
            self.played = True
            window.play("won")
        window.panel(*VIEW)
        scene = self.scene()
        if scene:
            window.picture(f"ending {scene[0]}", self.crowd(scene[1]), 16, 16)
        for dx, colour in ((2, "#1a1210"), (0, theme.GOLD)):
            window.text(424 + dx, 62 + dx, "Heroes of the Frontier", 36, colour, anchor="center")
        window.panel(*MAP)
        window.text(MAP[0] + 18, MAP[1] + 8, "The Sundered Gorge", 20, theme.GOLD)
        broken = len(self.adventure.broken)
        for i, words in enumerate((f"Days: {self.adventure.day}", f"Lairs broken: {broken}", f"The traitor: {self.adventure.traitor}",
                                   "The Lantern: out")):
            small(window, MAP[0] + 20, 60 + i * 28, words)
        draw_story(window, *self.story)
        draw_cards(window, self.adventure.heroes)
        draw_keys(window, (("Enter", "go on"), ("F10", "sound"), ("F11", "full screen")))

    def crowd(self, scene):
        """The picture with the captain, and some of the town."""
        done = Picture(scene.width, scene.height)
        done.rows = [list(row) for row in scene.rows]
        people = [(portrait(name), x) for name, x in zip([one for one in traitor.NAMES if one != self.adventure.traitor], (12, 58, 184, 228, 100))]
        captain = beasts.person((150, 40, 40), (240, 200, 90), helmet=True, hair=(170, 160, 150))
        for art, x, y in [(art, x, 66 + i % 2 * 6) for i, (art, x) in enumerate(people[:4])] + [(captain, scene.width // 2 - 30, 70)]:
            for dy, row in enumerate(art.rows):
                for dx, colour in enumerate(row):
                    if colour and 0 <= y + dy < scene.height and 0 <= x + dx < scene.width:
                        done.put(x + dx, y + dy, colour)
        return done


HIGH_ROW = 472
