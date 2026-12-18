"""The screens for making a party: choose how, roll up each character, then look the four over."""
import copy
import random

import party
import rules_tables as rules
import theme
import saving
from adventure import Adventure
from menu import Button, Menu
from parts import called, describe, draw_face, small
from thornwatch import Thornwatch

TUMBLE = 5                       # how many ticks the dice roll before they stop


def bonus(number):
    return f"+{number}" if number > 0 else str(number)


def draw_hero(window, x, hero, words):
    """One character as a tall card, 277 wide."""
    window.panel(x, 82, x + 277, 676)
    draw_face(window, x + 18, 100, hero["look"], hero["race"], hero["class"])
    window.text(x + 112, 100, hero["name"], 17, theme.GOLD, width=156)
    small(window, x + 112, 146, describe(hero).replace(" ", "\n", 1), theme.DIM)
    window.text(x + 18, 204, f"HP {hero['hit_points']}/{hero['max_hit_points']}", 16, family=theme.MONO)
    window.text(x + 140, 204, f"AC {hero.armour_class()}", 16, family=theme.MONO)
    for i, ability in enumerate(rules.ABILITIES):
        y = 240 + i * 23
        small(window, x + 18, y, party.ABILITY_NAMES[ability], theme.DIM)
        score = hero.strength_text() if ability == "STR" else str(hero["abilities"][ability])
        window.text(x + 140, y, score, 15, family=theme.MONO)
    window.box(x + 18, 386, x + 259, 388, theme.EDGE)
    gear = [a["name"] for a in hero["armour"]] + [called(w["name"]) for w in hero["weapons"]]
    if len(gear) > 4:
        gear = gear[:3] + [f"and {len(gear) - 3} more things"]
    small(window, x + 18, 398, "\n".join(name.capitalize() for name in gear))
    potion = " and a healing potion" if any(item["name"] == "healing potion" for item in hero["items"]) else ""
    small(window, x + 18, 480, f"{hero['gold']:g} gold{potion}", theme.GOLD)
    if hero.castable_spells():
        ready = hero["spells_prepared"]
        lines = [f"{name.capitalize()}{' x' + str(ready.count(name)) if ready.count(name) > 1 else ''}"
                 for name in dict.fromkeys(ready)]
        others = [name for name in hero["spells_known"] if name not in ready]
        small(window, x + 18, 508, "Ready to cast:", theme.DIM)
        small(window, x + 18, 528, "\n".join(lines))
        if others:
            small(window, x + 18, 554, f"Also knows {others[0]}", theme.DIM)
    elif hero["class"] == "thief":
        small(window, x + 18, 508, "Best at:", theme.DIM)
        best = sorted(rules.THIEF_SKILLS, key=hero.thief_skill, reverse=True)[:3]
        small(window, x + 18, 528, "\n".join(f"{s.capitalize()} {hero.thief_skill(s)}%" for s in best))
    small(window, x + 18, 604, words, theme.WARM, 244)


class ChooseParty(Menu):
    """The ready-made four, or roll your own."""
    first_button = "ready"

    def __init__(self, title_screen):
        super().__init__()
        self.title_screen = title_screen
        self.heroes = party.ready_made()

    def buttons(self):
        friends = [Button("friends", 270, 696, 550, 728, "Bring old friends", self.friends)] if saving.exported() else []
        return [Button("back", 26, 696, 166, 728, "Back", self.back), *friends,
                Button("roll", 560, 696, 840, 728, "Roll up your own", self.roll),
                Button("ready", 850, 696, 1130, 728, "Take these four", self.take)]

    def back(self):
        self.window.show(self.title_screen)

    def roll(self):
        self.window.show(RollUp(self))

    def friends(self):
        self.window.show(OldFriends(self))

    def take(self):
        self.window.show(LookOver(self, self.heroes, self.title_screen))

    def draw_page(self, window):
        window.panel(10, 10, 1146, 74)
        window.text(30, 26, "Who will go to the gorge?", 26, theme.GOLD)
        small(window, 560, 24, "These four are ready now, or make your own.\nHP is health. AC is armour: lower is better.", theme.DIM)
        for i, hero in enumerate(self.heroes):
            draw_hero(window, 10 + i * 286, hero, party.READY_WORDS[hero["name"]])
        window.panel(10, 684, 1146, 740)


class OldFriends(Menu):
    """Heroes written down for later adventures, by this game or another. Who has finished this adventure is a guest here."""
    MOST = 10

    def __init__(self, before):
        super().__init__()
        self.before, self.all, self.chosen = before, saving.exported()[:self.MOST], []

    def buttons(self):
        rows = [Button(hero["id"], 34 + i % 2 * 550, 130 + i // 2 * 90, 264 + i % 2 * 550, 170 + i // 2 * 90, hero["name"],
                       lambda hero=hero: self.pick(hero), hero in self.chosen, size=14) for i, hero in enumerate(self.all)]
        return rows + [Button("back", 26, 696, 166, 728, "Back", self.back),
                       Button("go", 850, 696, 1130, 728, "Take them", self.go, False, bool(self.chosen))]

    @staticmethod
    def finished(hero):
        return theme.TITLE in hero["adventures_finished"]

    def pick(self, hero):
        self.at = hero["id"]
        if hero in self.chosen:
            self.chosen.remove(hero)
        elif len(self.chosen) < 4:
            self.chosen.append(hero)
        self.redraw()

    def back(self):
        self.window.show(self.before)

    def go(self):
        """Places left over go to the ready-made ones, first those of a class that is missing."""
        guests = {hero["id"]: copy.deepcopy(hero.record) for hero in self.chosen if self.finished(hero)}
        have = {hero["class"] for hero in self.chosen}
        names = {hero["name"] for hero in self.chosen}
        others = sorted((hero for hero in self.before.heroes if hero["name"] not in names), key=lambda hero: hero["class"] in have)
        order = list(rules.CLASSES)
        heroes = sorted(self.chosen + others[:4 - len(self.chosen)], key=lambda hero: order.index(hero["class"]))
        for hero in heroes:
            if hero in self.chosen:
                hero["condition"], hero["hit_points"] = "alive", hero["max_hit_points"]
        self.window.show(LookOver(self, heroes, self.before.title_screen, guests))

    def draw_page(self, window):
        window.panel(10, 10, 1146, 676)
        window.text(34, 26, "Old friends", 28, theme.GOLD)
        small(window, 34, 78, "Choose up to four. Those who have already finished this adventure are guests: they gain no experience and no "
                              "treasure, and go home as they came. The others earn both as usual.", theme.DIM, 1080)
        for i, hero in enumerate(self.all):
            small(window, 280 + i % 2 * 550, 134 + i // 2 * 90, f"{describe(hero)}\n{hero['max_hit_points']} health" + (", guest" if self.finished(hero) else ""), theme.TEXT)
        window.panel(10, 684, 1146, 740)
        small(window, 190, 703, f"{len(self.chosen)} chosen. Places left over go to the ready-made heroes.", theme.DIM)


class LookOver(Menu):
    """The finished party, before setting out."""
    first_button = "go"

    def __init__(self, before, heroes, title_screen, guests=None):
        super().__init__()
        self.guests = guests or {}
        self.before, self.heroes, self.title_screen = before, heroes, title_screen
        self.easy = False

    def buttons(self):
        return [Button("back", 26, 696, 166, 728, "Back", self.back),
                Button("normal", 190, 696, 310, 728, "Normal", lambda: self.choose(False), not self.easy),
                Button("easy", 320, 696, 440, 728, "Easy", lambda: self.choose(True), self.easy),
                Button("go", 850, 696, 1130, 728, "Go to Thornwatch", self.go)]

    def choose(self, easy):
        self.easy = easy
        self.redraw()

    def back(self):
        self.window.show(self.before)

    def go(self):
        self.window.play("town")
        game = Adventure(self.heroes, self.easy)
        game.guests = self.guests
        town = Thornwatch(game, self.title_screen)
        town.keep()
        self.window.show(town)

    def draw_page(self, window):
        window.panel(10, 10, 1146, 74)
        window.text(30, 26, "Your party", 26, theme.GOLD)
        jobs = [hero["class"] for hero in self.heroes]
        missing = [job for job in rules.CLASSES if job not in jobs]
        if missing:
            small(window, 260, 34, f"A warning: no {' or '.join(missing)} in this party. It can be done, but it is "
                                   "harder.", theme.WARM)
        for i, hero in enumerate(self.heroes):
            draw_hero(window, 10 + i * 286, hero, party.READY_WORDS.get(hero["name"], ""))
        window.panel(10, 684, 1146, 740)
        small(window, 456, 694, "Monsters are weaker: less health,\nand they miss more often." if self.easy else
              "Monsters fight at full strength.\nYou can't change this later.", theme.DIM)


class RollUp(Menu):
    """Rolling up four characters, one after the other."""
    first_button = "roll"

    def __init__(self, before):
        super().__init__()
        self.before = before
        self.makers = [party.Maker()]
        self.number = 0
        self.tumbling = TUMBLE

    @property
    def maker(self):
        return self.makers[self.number]

    @property
    def typing(self):
        return self.at == "name" and not self.note

    def typed(self, window, letter):
        self.maker.type(letter)
        self.redraw()

    def key(self, window, name):
        if self.typing and name in ("backspace", "delete"):
            self.maker.rub_out()
            self.redraw()
        else:
            super().key(window, name)

    def other_names(self):
        return [m.name for m in self.makers if m is not self.maker]

    # ---------- what the buttons do ----------
    def do(self, action, *details):
        action(*details)
        self.redraw()

    def roll(self):
        self.maker.roll()
        self.tumbling = TUMBLE
        self.redraw()

    def back(self):
        if self.number:
            self.number -= 1
            self.tumbling = 0
            self.redraw()
        else:
            self.window.show(self.before)

    def next(self):
        if self.maker.still_to_do(self.other_names()):
            return
        if self.number == party.PARTY_SIZE - 1:
            heroes = [maker.finish() for maker in self.makers]
            self.window.show(LookOver(self, heroes, self.before.title_screen))
            return
        self.number += 1
        if self.number == len(self.makers):
            self.makers.append(party.Maker([m.name for m in self.makers]))
            self.tumbling = TUMBLE
        self.at = "roll"
        self.redraw()

    def buttons(self):
        m, shown = self.maker, not self.tumbling
        rows = [Button("roll", 28, 356, 248, 390, "Roll again", self.roll)]
        for i, race in enumerate(rules.RACES):
            rows.append(Button(f"race {race}", 526 + i * 152, 112, 670 + i * 152, 144, race.capitalize(),
                               lambda race=race: self.do(m.choose_race, race), m.race == race,
                               shown and not m.why_not_race(race), 16))
        for i, job in enumerate(rules.CLASSES):
            rows.append(Button(f"class {job}", 526 + i * 152, 244, 670 + i * 152, 276, job.capitalize(),
                               lambda job=job: self.do(m.choose_class, job), m.job == job,
                               shown and not m.why_not_class(job), 16))
        if m.race:
            rows += [Button("face", 28, 566, 168, 598, "Another face", lambda: self.do(m.new_look), size=15),
                     Button("name", 190, 480, 482, 514, "", lambda: self.go_to("name")),
                     Button("new name", 190, 566, 340, 598, "Another name", lambda: self.do(m.new_name), size=15)]
        if m.job == "magic-user":
            for i, spell in enumerate(party.new_spells()):
                rows.append(Button(f"spell {spell}", 526, 458 + i * 52, 696, 490 + i * 52, spell.capitalize(),
                                   lambda spell=spell: self.do(m.toggle_spell, spell), spell in m.spells,
                                   spell in m.spells or len(m.spells) < party.NEW_SPELLS, 15))
        last = self.number == party.PARTY_SIZE - 1
        return rows + [Button("back", 26, 696, 166, 728, "Back", self.back),
                       Button("next", 850, 696, 1130, 728, "Meet your party" if last else "Next character", self.next,
                              enabled=shown and not m.still_to_do(self.other_names()))]

    # ---------- drawing ----------
    def tick(self, window):
        if self.tumbling and not self.note:
            if self.tumbling == TUMBLE:
                window.play("dice")
            self.tumbling -= 1
            if self.tumbling:
                self.draw_dice(window)
            else:
                window.redraw()

    def draw_dice(self, window):
        window.canvas.delete("dice")
        for row, ability in enumerate(rules.ABILITIES):
            for i, value in enumerate(self.maker.dice[ability]):
                if self.tumbling:
                    value = random.randint(1, 6)
                self.draw_die(window, 166 + i * 30, 112 + row * 38, value)

    @staticmethod
    def draw_die(window, x, y, value):
        window.box(x, y, x + 26, y + 26, theme.EDGE_DARK, "dice")
        window.box(x + 1, y + 1, x + 25, y + 25, "#b4342c", "dice")
        window.box(x + 1, y + 1, x + 25, y + 4, "#d65a48", "dice")
        spots = {1: (4,), 2: (0, 8), 3: (0, 4, 8), 4: (0, 2, 6, 8), 5: (0, 2, 4, 6, 8), 6: (0, 2, 3, 5, 6, 8)}[value]
        for spot in spots:
            left, top = x + 5 + spot % 3 * 6, y + 6 + spot // 3 * 6
            window.box(left, top, left + 4, top + 4, "#fff2dc", "dice")

    def what_it_does(self, ability, score):
        """A few words about a score, or nothing."""
        char_class = self.maker.job
        if ability == "STR":
            hit, damage = rules.strength_bonus(score)
            return ", ".join([f"{bonus(hit)} to hit"] * bool(hit) + [f"{bonus(damage)} damage"] * bool(damage))
        if ability == "DEX":
            change = rules.DEXTERITY[max(3, min(19, score))][1]
            return f"armour class {bonus(change)}" if change else ""
        if ability == "CON":
            more = rules.constitution_bonus(score, char_class)
            return f"{bonus(more)} health a level" if more else ""
        if ability == "WIS" and char_class == "cleric":
            return f"{rules.spell_slots('cleric', 1, score)[0]} spells a day"
        return ""

    def draw_page(self, window):
        m = self.maker
        window.panel(10, 10, 1146, 62)
        window.text(30, 22, f"Character {self.number + 1} of {party.PARTY_SIZE}", 24, theme.GOLD)
        so_far = [f"{x.name} ({x.job})" for x in self.makers[:self.number]]
        small(window, 330, 20, "With you: " + ", ".join(so_far) if so_far else
              "Every 1, 2 and 3 is rolled again. Roll as often as you like, then choose a race "
              "and a class.", theme.DIM, 800)

        window.panel(10, 70, 500, 406)
        window.text(28, 82, "Ability scores", 18, theme.GOLD)
        scores, rolled = m.scores(), m.rolled()
        for row, ability in enumerate(rules.ABILITIES):
            y = 112 + row * 38
            prime = m.job and rules.CLASSES[m.job]["prime"] == ability
            small(window, 28, y + 4, party.ABILITY_NAMES[ability], theme.GOLD if prime else theme.TEXT)
            if self.tumbling:
                continue
            window.text(290, y + 13, str(scores[ability]), 21, theme.GOLD if prime else theme.TEXT, theme.MONO,
                        anchor="e")
            change = scores[ability] - rolled[ability]
            if change:
                small(window, 296, y + 5, f"({bonus(change)})", theme.DIM, size=13)
            small(window, 338, y + 5, self.what_it_does(ability, scores[ability]), theme.WARM, size=13)
        if m.job:
            small(window, 266, 358, "In gold: what this class needs\nmost. 16 or more also gives\nextra experience.",
                  theme.DIM, size=12)
        self.draw_dice(window)

        window.panel(508, 70, 1146, 406)
        window.text(526, 82, "Race", 18, theme.GOLD)
        window.text(526, 214, "Class", 18, theme.GOLD)
        if not self.tumbling:
            self.draw_words(window, 152, "race", party.RACE_WORDS, m.race, m.why_not_race)
            self.draw_words(window, 284, "class", party.CLASS_WORDS, m.job, m.why_not_class)

        window.panel(10, 414, 500, 676)
        window.text(28, 426, "Name and face", 18, theme.GOLD)
        if m.race:
            draw_face(window, 56, 464, m.look, m.race, m.job)
        else:
            small(window, 28, 464, "These come once you choose a race.", theme.DIM)

        window.panel(508, 414, 1146, 676)
        if m.job == "magic-user":
            window.text(526, 426, f"Pick {party.NEW_SPELLS} spells", 18, theme.GOLD)
            for i, spell in enumerate(party.new_spells()):
                small(window, 708, 458 + i * 52, party.SPELL_WORDS[spell], width=424)
        elif m.job:
            self.draw_kit(window, m)
        else:
            window.text(526, 426, "First gear", 18, theme.GOLD)
            small(window, 526, 460, "This depends on the class.", theme.DIM)
        window.panel(10, 684, 1146, 740)
        if not self.tumbling:
            small(window, 190, 703, m.still_to_do(self.other_names()) or "Ready.", theme.WARM)

    def draw(self, window):
        super().draw(window)
        if self.maker.race and not self.note:            # the name goes on top of its box
            name = self.maker.name + ("_" if self.typing else "")
            window.text(202, 497, name, 17, theme.KEY_TEXT, anchor="w")
            small(window, 190, 520, "Type a name" if self.typing else "Click to type your own", theme.DIM, size=13)

    def draw_words(self, window, y, kind, words, chosen, why_not):
        """What the chosen one is like, and why the grey ones can't be chosen."""
        if chosen:
            small(window, 526, y, words[chosen], width=604)
        shut = [(one, why_not(one)) for one in words if why_not(one)]
        if kind == "class" and not self.maker.race:
            shut = [("class", "choose a race first")]
        for i, (one, reason) in enumerate(shut[:3] if kind == "class" else shut[:2 if chosen else 3]):
            small(window, 526, y + (36 if chosen else 0) + i * 17, f"{one.capitalize()}: {reason}", theme.DIM, size=12)

    def draw_kit(self, window, m):
        kit = party.KITS[m.job]
        window.text(526, 426, "First gear", 18, theme.GOLD)
        small(window, 526, 460, "\n".join(called(name).capitalize() for name in kit["armour"] + kit["weapons"]))
        small(window, 740, 460, "\n".join(f"{name.capitalize()}{' x' + str(count) if count > 1 else ''}"
                                          for name, count in kit["items"].items()))
        small(window, 526, 560, "Paid for from their starting gold. They keep what is left.", theme.DIM, size=13)
