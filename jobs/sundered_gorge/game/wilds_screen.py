"""The wilds on the screen: where the party is, what it sees there, and where it can go. The rules are in wilds.py."""
import time

import clans
import creatures
import outdoors
import rolled_cave
import rules_tables as rules
import theme
import wandering
import wilds
from explore import Explore
from fight import plural
from fight_screen import LEAVE, FightScreen
from lairs import LAIRS
from shrine import CRYPTS
from menu import Button, Menu
from mire_mound import MIRE_MOUND
from parts import VIEW, draw_cards, draw_keys, draw_story, draw_wilds
from pixels import Picture
from sheet import Sheet

MOUTHS = ((76, 101), (46, 72), (32, 122), (198, 92), (214, 35))     # where the caves of LAIRS are in the picture of the gorge
CRACK = (236, 190)                  # the way into the rolled cave
BACK_GATE = (560, 176)              # the crypts' own way out, once it is found
LOW, HIGH = 480, 430                                     # the two rows of buttons
GATE_SHUT = "The gate is shut. A lantern swings over the wall. \"Come back when it's light!\" calls a guard, and then, more " \
            "quietly: \"Or is somebody dropping {bribe} gold?\""


class Wilds(Menu):
    raw, shown = {}, {}              # pictures that were painted already, see outdoors.look()

    def __init__(self, adventure, town, title_screen):
        super().__init__()
        self.adventure, self.town, self.title_screen = adventure, town, title_screen
        self.story = ("On the road", "The guards lift the bar. \"The gate shuts at dark. Be back before that, or take rations along.\"")
        self.band = None             # (Wander, how many) in front of the party
        self.came_from = wilds.TOWN
        self.work = None             # (look, the generator) while a picture is being painted
        self.leaving = False
        self.at_crack = False        # choosing what to do at the crack: True, or "sure" when asked about giving a cave up
        self.morning = []            # words about the night, when it didn't end in peace
        self.at = "go " + (wilds.FORD if adventure.place == wilds.TOWN else wilds.GORGE)

    # ---------- what can be chosen ----------
    def buttons(self):
        game = self.adventure
        if self.band:
            talk = self.band[0].talks
            return self.row(HIGH, [("fight", "F  Fight", self.fight_band, True), ("hide", "H  Hide", self.hide, True),
                                   ("talk", "T  Talk", self.talk, talk)])
        if wilds.toll_due(game):
            return self.row(HIGH, [("pay", f"P  Pay {rules.TOLL} gold", self.pay, True), ("talk", "T  Talk", self.talk_toll, True),
                                   ("sneak", "S  Sneak past", self.sneak, True), ("fight", "F  Fight", self.fight_gang, True)]) \
                + self.row(LOW, [("back", f"Back to {wilds.NAMES[self.came_from]}", self.turn_back, True)])
        if game.place == wilds.TOWN:
            first = [("in", "Go in", self.go_in, True)] if not wilds.dark(game) else [
                ("bribe", f"Pay {rules.GATE_BRIBE} gold", self.bribe, True)]
        else:
            first = []
        if self.at_crack and game.rolled:
            return self.row(HIGH, [("into crack", "Go in", self.into_crack, True), ("other way", "Look for another way in", self.other_way, True),
                                   ("leave crack", "Step back", self.step_back, True)])
        walks = [(f"go {place}", f"To {wilds.NAMES[place]} ({hours} h)", lambda place=place: self.go(place), True)
                 for place, hours in wilds.ways(game).items()]
        camp = [("camp", "Sleep here", self.camp, True)] if game.place != wilds.TOWN or wilds.dark(game) else []
        rows = self.row(LOW, first + walks + camp)
        if game.place == wilds.WOOD and "grave" not in game.done:
            rows += self.row(HIGH, [("search", "Look for the pilgrim", self.search, True)] if "spiders" not in game.done else [
                ("pray", "Say a prayer", self.pray, True), ("dig", "Open the grave", self.dig, True)])
        if game.place == wilds.MARSH:
            rows += self.row(HIGH, [("mound", "Into the mound", lambda: self.enter(MIRE_MOUND), True)])
        if game.place == wilds.GORGE:
            for i, ((level, _), (x, y)) in enumerate(zip(LAIRS, MOUTHS)):
                x0 = min(654, max(26, 18 + x * theme.PIXEL - 85))
                rows.append(Button(f"lair {i}", x0, 20 + y * theme.PIXEL, x0 + 170, 48 + y * theme.PIXEL, level.name,
                                   lambda level=level: self.enter(level), size=13))
            x, y = CRACK
            rows.append(Button("crack", x, y, x + 170, y + 28, "The crack", self.look_at_crack, size=13))
            if "back gate" in game.done:
                x, y = BACK_GATE
                rows.append(Button("back gate", x, y, x + 170, y + 28, "The old gate", lambda: self.enter(CRYPTS), size=13))
        return rows

    @staticmethod
    def row(y, things):
        wide = min(200, (800 - 8 * (len(things) - 1)) // len(things))
        return [Button(name, 24 + i * (wide + 8), y, 24 + i * (wide + 8) + wide, y + 34, words, action, False, enabled, 13)
                for i, (name, words, action, enabled) in enumerate(things)]

    def go_to(self, name):
        self.leaving = False
        if name.startswith("lair") and name != self.at:
            level, words = LAIRS[int(name.split()[1])]
            self.story = (level.name, words + ("" if level.name not in self.adventure.broken else " You have made peace with them." if level.name == clans.GRENN and "truce" in self.adventure.done
                                                else " You have beaten it."))
        super().go_to(name)

    def tell(self, title, *words):
        self.story = (title, "\n\n".join(word for word in words if word))
        self.redraw()

    # ---------- walking ----------
    def go(self, there):
        self.came_from = self.adventure.place
        self.at_crack = False
        road, self.band = wilds.journey(self.adventure, there)
        self.window.play("step1")
        self.window.later(250, lambda: self.window.play("step2"))
        if self.band:
            self.face_band()
            return
        self.arrive(road)

    def arrive(self, *before):
        """Say what is here. before: words about the way."""
        game = self.adventure
        place, words = game.place, wilds.ARRIVE[game.place]
        if wilds.toll_due(game):
            words = wilds.GANG_TEXT.format(toll=rules.TOLL)
            self.window.play("danger")
        elif place == wilds.FORD and "gang" in game.done:
            words += " The gang's camp is cold and empty."
        elif place == wilds.WOOD:
            words += " " + ("Somewhere in here a pilgrim lies buried." if "spiders" not in game.done else
                            "Among the roots stands a small gravestone." if "grave" not in game.done else "The pilgrim rests in peace.")
        elif place == wilds.TOWN and wilds.dark(game):
            words = GATE_SHUT.format(bribe=rules.GATE_BRIBE)
        self.at = "in" if place == wilds.TOWN else "pay" if wilds.toll_due(game) else f"go {wilds.FORD}" if place != wilds.FORD else \
            f"go {wilds.TOWN if self.came_from != wilds.TOWN else wilds.GORGE}"
        if place == wilds.GORGE and self.came_from != wilds.GORGE:
            self.at = next((f"lair {i}" for i, (level, _) in enumerate(LAIRS) if level.name not in game.broken), "lair 0")
        if place == wilds.MARSH:
            self.at = "mound"
        if place == wilds.WOOD and "grave" not in game.done:
            self.at = "search" if "spiders" not in game.done else "pray"
        title = wilds.NAMES[place]
        before, self.morning = [*before, *self.morning], []
        self.tell(title[0].upper() + title[1:], *before, words)

    def turn_back(self):
        self.go(self.came_from)

    def enter(self, level):
        self.window.play("door")
        self.window.show(Explore(self.adventure, level, self.town.come_home, self.title_screen, outside=self.come_out))

    # ---------- the crack in the wall ----------
    def look_at_crack(self):
        """Shut until the ending. After that: straight in the first time, later there is something to choose."""
        game = self.adventure
        if "heroes" not in game.done:
            self.window.play("bump", .5)
            self.tell("The crack", "A crack runs down the wall of the gorge, as high as a church, and choked with fallen stone. Not even a "
                                   "thief could get in. Cold air comes out between the stones, in and out, like breath.")
            return
        if not game.rolled:
            self.into_crack()
            return
        cave, self.at_crack = rolled_cave.levels(game.rolled)[0], True
        done = rolled_cave.cleared(game)
        self.at = "other way" if done else "into crack"
        self.tell("The crack", f"Behind it lies {cave.name}. " + ("Its master is beaten. What you left there is still there." if done else
                                                                  "You aren't done with it yet."),
                  "Behind the first stones the way forks. Take another turn, and you come to another cave.")

    def into_crack(self):
        self.at_crack = False
        self.enter(rolled_cave.find(self.adventure))

    def other_way(self):
        """A new cave. If the old one isn't cleared the player is asked again."""
        if not rolled_cave.cleared(self.adventure) and self.at_crack != "sure":
            self.at_crack = "sure"
            name = rolled_cave.levels(self.adventure.rolled)[0].name
            self.tell("Give up?", f"Stones are loose here. If you go another way, you won't find {name} again, nor anything you left in it.",
                      "Choose it once more if you are sure.")
            return
        rolled_cave.leave_for_good(self.adventure)
        self.into_crack()

    def step_back(self):
        self.at_crack, self.at = False, "crack"
        self.tell("The gorge", "You step back into the open.")

    def come_out(self, cave):
        new = cave.level is CRYPTS and "back gate" not in self.adventure.done
        if new:
            self.adventure.done.add("back gate")
        self.come_outside(cave, new)

    def come_outside(self, cave, new_gate):
        """Out of a lair again, some hours later."""
        hours = wilds.visit_hours(cave.steps)
        wilds.pass_time(self.adventure, hours)
        self.came_from = self.adventure.place
        self.window.play("room")
        self.window.show(self)
        lines = [f"You blink in the {'starlight' if wilds.dark(self.adventure) else 'daylight'}. It is {wilds.clock(self.adventure.hour)}."]
        if new_gate:
            lines.append("An old gate, behind ivy, below the shrine. From now on you can go straight into the crypts.")
        if self.adventure.loot:
            lines.append(f"You carry {self.adventure.loot} gold worth of treasure. It counts once it is home.")
        if any(hero["condition"] == "dead" or hero["hit_points"] <= 0 for hero in self.adventure.heroes):
            lines.append("The others carry those who can't walk.")
        self.at = f"go {wilds.GORGE if self.adventure.place == wilds.MARSH and 'guide' in self.adventure.done else wilds.FORD}"
        self.tell("Outside", *lines)

    def go_in(self):
        self.adventure.back_to_town()
        self.town.come_home(False)

    def bribe(self):
        import shop
        if shop.pay(self.adventure.heroes, rules.GATE_BRIBE, self.adventure.heroes[0]):
            self.window.play("coins")
            self.go_in()
        else:
            self.tell("Not enough", "You turn out your pockets. The guard looks at what is there, and shuts the hatch.")

    def camp(self):
        words, self.band = wilds.camp(self.adventure)
        self.window.play("torch")
        if self.band:
            self.morning = words
            self.face_band("Something wakes the one on watch. ")
            return
        self.tell("Morning", *words)

    # ---------- somebody on the road ----------
    def name_of_band(self):
        wander, count = self.band
        return f"a {wander.kind}" if count == 1 else f"{count} {plural(wander.kind)}"

    def face_band(self, before=""):
        self.window.play("danger")
        name, heroes = self.name_of_band(), self.adventure.heroes
        self.at = "fight"
        self.tell("Somebody is coming", f"{before}{name[0].upper()}{name[1:]}!", f"Hiding works {rules.HIDE_CHANCE} times in 100. " + (
            f"Talking: {wandering.talk_chance(heroes)}, with {wandering.speaker(heroes)['name'].split()[0]} doing it."
            if self.band[0].talks else "There is no talking to these."))

    def let_go(self, words):
        self.band = None
        self.arrive(words)

    def hide(self):
        if wandering.hide():
            self.window.play("cloth")
            self.let_go("You lie flat in the grass until they are gone.")
        else:
            self.fight_band("They have seen you!")

    def talk(self):
        if not self.band[0].talks:
            return
        if wandering.talk(self.adventure.heroes):
            self.let_go("They listen, shrug, and go their way.")
        else:
            self.fight_band("They don't care for your words.")

    def fight_band(self, words="You raise your weapons."):
        wander, count = self.band
        self.fight([(wander.kind, wander.look)] * count, words, lambda winner: self.fought(winner), wander.gold)

    def fight(self, foes, words, then, gold=None):
        self.band = None
        made = wilds.battle(self.adventure, foes)

        def is_over(winner):
            if winner == "monsters":
                self.adventure.back_to_town(carried=True)
                self.town.come_home(True)
                return
            self.gains = wilds.after(self.adventure, made, gold)
            self.window.show(self)
            then(winner)
        self.window.show(FightScreen(self.adventure, made, ("A fight in the open", words + "\n\n(Space to fight)"), is_over, self.title_screen))

    def fought(self, winner):
        self.arrive("They are beaten." if winner == "heroes" else "You shake them off at last.", *self.gains)

    # ---------- the toll gang ----------
    def pay(self):
        if wilds.pay_toll(self.adventure):
            self.window.play("coins")
            self.tell("Paid", "The pole goes up. \"Pleasure doing business.\" It is good until midnight.")
            self.forward()
        else:
            self.tell("Not enough", "They look into your purse, and laugh. No.")

    def forward(self):
        self.at = f"go {wilds.GORGE if self.came_from != wilds.GORGE else wilds.TOWN}"
        self.redraw()

    def talk_toll(self):
        speaker, rolled, chance = wilds.talk_past(self.adventure)
        name = speaker["name"].split()[0]
        dice = f"Rolled {rolled}, needs {chance} or less."
        if rolled <= chance:
            self.tell("A good story", f"{name} knows a sergeant they served with, or says so. {dice} The pole goes up, for today.")
            self.forward()
        else:
            self.fight_gang(f"{name} says the wrong name. {dice} They pick up their weapons.")

    def sneak(self):
        thief, rolled, chance = wilds.sneak_past(self.adventure)
        if not thief:
            self.tell("Sneak past", "Nobody here knows how to move that quietly.")
            return
        name, dice = thief["name"].split()[0], f"Rolled {rolled}, needs {chance} or less."
        if rolled <= chance:
            self.window.play("cloth")
            self.tell("Past them", f"{name} finds a place upstream where the bank is soft and the alders hang low. {dice} Nobody calls out.")
            self.forward()
        else:
            self.fight_gang(f"{name} steps on a pot. {dice} They are all awake now.")

    def fight_gang(self, words="\"Shame,\" says the sergeant, and draws."):
        def then(winner):
            if winner != "heroes":
                self.adventure.place = self.came_from
                self.arrive("You run until you can't hear them any more.", *self.gains)
                return
            self.adventure.done.add("gang")
            self.arrive("The last of them throws down his sword and wades away. Nobody will ask for a toll here again.", *self.gains)
        self.fight(wilds.GANG, words, then, "6d20+60")

    # ---------- the Weeping Wood ----------
    def search(self):
        wilds.pass_time(self.adventure, 1)

        def then(winner):
            if winner != "heroes":
                self.adventure.place = wilds.FORD
                self.came_from = wilds.WOOD
                self.arrive("You don't stop running before the trees do.", *self.gains)
                return
            self.adventure.done.add("spiders")
            self.arrive("Nothing moves in the webs any more.", *self.gains)
            self.at = "pray"
            self.redraw()
        self.fight(wilds.SPIDERS, "You follow old footprints between the trees. Something follows you, above. Then it drops.", then)

    def pray(self):
        found = wilds.pray(self.adventure)
        self.window.play("heal")
        self.tell("The pilgrim's grave", "You clear away the leaves and say what there is to say. The wind stops for a moment. Under the stone, "
                                         "wrapped in oilcloth, lies something that wants to be carried on.", found)

    def dig(self):
        def then(winner):
            if winner != "heroes":
                self.adventure.place = wilds.FORD
                self.came_from = wilds.WOOD
                self.arrive("It doesn't follow you out of the trees.", *self.gains)
                return
            self.adventure.done.add("grave")
            import items
            people = self.adventure.learners()
            found = items.find(people, "relic") if people else ""
            self.arrive("The pilgrim lies down again. You take what you came for.", found, *self.gains)
        self.fight(wilds.PILGRIM, "The spade hits wood. Something hits back.", then, "1d100+100")

    # ---------- keys ----------
    def key(self, window, name):
        if name != "escape":
            self.leaving = False
        elif self.at_crack and not self.note:
            self.step_back()
            return
        letters = {button.words[0].lower(): button for button in self.buttons() if button.enabled and button.words[1:3] == "  "}
        if not self.note and name in letters:
            self.press(letters[name])
        elif not self.note and name == "c":
            self.open_sheet(0)
        else:
            super().key(window, name)

    def back(self):
        if self.leaving:
            self.window.show(self.title_screen)
        elif self.adventure.place == wilds.TOWN and not wilds.dark(self.adventure) and not self.band:
            self.go_in_again()
        else:
            self.leaving = True
            self.redraw()

    def go_in_again(self):
        """Straight back through the gate on the same morning takes no day."""
        if self.adventure.hour == rules.GATE_OPENS and not self.adventure.loot:
            self.window.show(self.town)
        else:
            self.go_in()

    def open_sheet(self, number):
        self.window.play("page")
        self.window.show(Sheet(self.adventure, number, "cave", self))

    # ---------- drawing ----------
    def scene(self):
        """The picture of this place at this hour, or None while it is being painted."""
        game = self.adventure
        look = outdoors.look(game.place, game.hour, game.done)
        if look not in Wilds.shown:
            key = (look[0], look[2])
            if key not in Wilds.raw:
                if not self.work or self.work[0] != key:
                    self.work = key, outdoors.painting(game.place, game.done)
                return None
            Wilds.shown[look] = outdoors.lit(Wilds.raw[key], game.hour)
        return look, Wilds.shown[look]

    def tick(self, window):
        if not self.work:
            return
        until = time.perf_counter() + .08
        while time.perf_counter() < until:
            try:
                next(self.work[1])
            except StopIteration as finished:
                Wilds.raw[self.work[0]], self.work = finished.value, None
                window.redraw()
                return

    def with_band(self, scene):
        """The picture with whoever is in front of the party."""
        done = Picture(scene.width, scene.height)
        done.rows = [list(row) for row in scene.rows]
        wander, count = self.band
        rows = creatures.paint(wander.look).rows
        show = min(count, 4)
        for i in range(show):
            left = scene.width // 2 - len(rows[0]) // 2 + round((i - (show - 1) / 2) * 58)
            top = 136 - len(rows) - (i % 2) * 8
            for y, row in enumerate(rows):
                for x, colour in enumerate(row if i % 2 == 0 else row[::-1]):
                    if colour:
                        done.put(left + x, top + y, colour)
        return done

    def draw_page(self, window):
        game = self.adventure
        window.panel(*VIEW)
        scene = self.scene()
        if scene and self.band:
            window.picture(f"band {scene[0]} {self.band[0].kind} {self.band[1]}", self.with_band(scene[1]), 16, 16)
        elif scene:
            window.picture(f"wilds {scene[0]}", scene[1], 16, 16)
        title = wilds.NAMES[game.place]
        title = title[0].upper() + title[1:]
        window.box(14, 14, 34 + window.text_width(title, 17), 42, theme.PANEL_DARK)
        window.text(24, 28, title, 17, theme.GOLD, anchor="w")
        clock = f"Day {game.day}, {wilds.clock(game.hour)}"
        wide = window.text_width(clock, 15)
        window.box(834 - wide - 20, 14, 834, 42, theme.PANEL_DARK)
        window.text(824, 28, clock, 15, theme.WARM if wilds.dark(game) else theme.GOLD, anchor="e")
        draw_wilds(window, game.place)
        draw_story(window, *(LEAVE if self.leaving else self.story))
        draw_cards(window, game.heroes, open_sheet=self.open_sheet)
        draw_keys(window, (("Arrows", "choose"), ("Enter", "do it"), ("C", "character sheet"), ("Esc", "main menu"), ("F10", "sound"),
                           ("F11", "full screen")))
