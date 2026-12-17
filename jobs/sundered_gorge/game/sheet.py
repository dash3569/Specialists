"""The character sheet: one hero on old paper. Gear is changed here, and spells are chosen here.

It is opened from the cave, the town or a fight, and goes back there. where says what may be done:
"town" (change gear, choose spells), "cave" (change gear, heal each other) or "fight" (only look).
"""
import re

import items
import party
import rules_tables as rules
import spells
import theme
from fight import with_weapon
from menu import Button, Menu
from parts import called, describe, draw_face, draw_keys

INK, FADED, RED, BLUE = theme.INK, "#8a6c48", "#9c2a1e", "#2c4a7c"
LEFT, MIDDLE, RIGHT = 40, 400, 780           # where the three columns start
WIDE = 336                                   # how wide a column is
EXAMPLE = 7                                  # the armour class of an ordinary Gnawer


def span(dice, bonus=0):
    """ "1d8", 1 -> "2 to 9" """
    count, sides, sign, more = re.fullmatch(r"(\d*)d(\d+)(?:([+-])(\d+))?", dice).groups()
    count, more = int(count or 1), int(more or 0) * (-1 if sign == "-" else 1) + bonus
    least = rules.LEAST_DAMAGE
    return f"{max(least, count + more)} to {max(least, count * int(sides) + more)}"


def signed(number):
    return f"+{number}" if number > 0 else str(number)


def ability_note(hero, ability):
    """What a score does for this hero, in a few words."""
    score = hero["abilities"][ability]
    if ability == "STR":
        hit, damage = hero.hit_and_damage_bonus()
        return ", ".join([f"{signed(hit)} to hit"] * bool(hit) + [f"{signed(damage)} damage"] * bool(damage))
    if ability == "DEX":
        shoot, armour = hero.dexterity()
        return ", ".join([f"{signed(shoot)} shooting"] * bool(shoot) + [f"AC {signed(armour)}"] * bool(armour))
    if ability == "CON":
        bonus = rules.constitution_bonus(score, hero["class"])
        return f"{signed(bonus)} health a level" if bonus else ""
    if ability == "WIS" and hero["class"] == "cleric":
        fails = rules.CLERIC_SPELL_FAILURE.get(score)
        extra = rules.CLERIC_BONUS_SPELLS.get(min(score, 19), [0])[0]
        return f"spells fail {fails}%" if fails else f"{extra} extra spell{'s' * (extra > 1)}" if extra else ""
    return ""


class Sheet(Menu):
    first_button = "back"

    def __init__(self, adventure, number, where, came_from):
        """number: which hero, 0 to 3. came_from: the screen to go back to."""
        super().__init__()
        self.adventure, self.number, self.where, self.came_from = adventure, number, where, came_from
        self.loop = getattr(came_from, "loop", None)
        self.says = {"town": "Click gear to change it. Casters choose their spells here too.",
                     "cave": "Click gear to change it. Spells are chosen in Thornwatch.",
                     "fight": "There is no time to change anything in a fight. W changes weapons there."}[where]

    @property
    def hero(self):
        return self.adventure.heroes[self.number]

    # ---------- what can be pressed ----------
    def buttons(self):
        hero, out = self.hero, []
        for i, one in enumerate(self.adventure.heroes):
            x = 24 + i * 222
            out.append(Button(f"hero {i}", x, 24, x + 212, 54, f"{i + 1}  {one['name']}", lambda i=i: self.turn_to(i),
                              i == self.number, size=13))
        out.append(Button("back", 932, 24, 1132, 54, "Back", self.back, size=15))
        if self.where == "fight":
            return out
        gear = self.gear()
        pitch = 34 if len(gear) < 10 else max(15, 300 // len(gear))
        for n, (kind, i, thing) in enumerate(gear[:20]):
            y = 112 + n * pitch
            used = thing["worn"] if kind == "armour" else thing["in_hand"]
            words = called(thing["name"]).capitalize() + (f" {signed(thing['magic'])}" if thing["magic"] else "")
            words += (" (worn)" if kind == "armour" else " (in hand)") if used else ""
            out.append(Button(f"{kind} {i}", RIGHT, y, RIGHT + WIDE, y + min(28, pitch - 3), words, lambda thing=thing: self.use(thing),
                              used, size=14 if pitch > 28 else 12 if pitch > 20 else 9))
        party_of_four = self.adventure.heroes
        if items.can_drink(party_of_four, hero):
            left = items.count(party_of_four, items.POTION)
            out.append(Button("drink", LEFT, 564, LEFT + WIDE, 592, f"Drink a healing potion ({left} left)", self.drink, size=14))
        if items.to_copy(hero):
            out.append(Button("copy", LEFT, 598, LEFT + WIDE, 626, f"Copy scroll: {items.to_copy(hero)}", self.copy, size=14))
        if self.where == "town":
            able = spells.choices(hero)
            columns = 2 if len(able) > 5 else 1
            many = len(able) > 8                                        # then there is only room for small ones
            wide, high = (WIDE + 8) // columns - 8, 22 if many else 33 if len(able) < 5 or columns == 2 else 31
            for i, name in enumerate(able):
                count = hero["spells_prepared"].count(name)
                x, y = MIDDLE + i % columns * (wide + 8), (456 if many else 476) + i // columns * high
                ready = (f" (ready x{count})" if count > 1 else " (ready)" if count else "") if columns == 1 else f" x{count}" * bool(count)
                out.append(Button(f"spell {name}", x, y, x + wide, y + (20 if many else 28), name.capitalize() + ready,
                                  lambda name=name: self.prepare(name), bool(count), size=14 if columns == 1 else 11 if many else 12))
        elif any(name in hero["spells_prepared"] for name in spells.CURES) and hero["hit_points"] > 0 and hero["condition"] == "alive":
            hurt = [one for one in self.adventure.heroes if one["condition"] == "alive"
                    and one["hit_points"] < one["max_hit_points"]]
            for i, one in enumerate(hurt):
                y = 486 + i * 33
                out.append(Button(f"heal {one['id']}", MIDDLE, y, MIDDLE + WIDE, y + 28,
                                  f"Heal {one['name'].split()[0]} ({one['hit_points']}/{one['max_hit_points']})",
                                  lambda one=one: self.heal(one), size=14))
        return out

    def gear(self):
        """[("armour" or "weapon", its number, the thing)]"""
        return [("armour", i, thing) for i, thing in enumerate(self.hero["armour"])] \
            + [("weapon", i, thing) for i, thing in enumerate(self.hero["weapons"])]

    def turn_to(self, number):
        if number < len(self.adventure.heroes):
            self.number, self.at = number, f"hero {number}"
            self.window.play("page")
            self.redraw()

    def use(self, thing):
        before = self.hero.armour_class()
        reason = self.hero.use(thing)
        after = self.hero.armour_class()
        self.says = reason or (f"Armour class is now {after} (it was {before}). Lower is better." if after != before else
                               f"{called(thing['name']).capitalize()}: ready to use.")
        self.redraw()

    def prepare(self, name):
        self.hero.prepare(name)
        self.adventure.spells[self.hero["id"]] = list(self.hero["spells_prepared"])
        self.says = f"{name.capitalize()}: {spells.SAYS.get(name) or rules.SPELLS[name]['effect']}"
        self.redraw()

    def heal(self, friend):
        self.says = spells.heal_outside(self.hero, friend) or "That can't be done now."
        self.window.play("heal")
        self.redraw()

    def drink(self):
        self.says = items.drink(self.adventure.heroes, self.hero) or "That can't be done now."
        self.window.play("heal")
        self.redraw()

    def copy(self):
        name = items.copy_scroll(self.hero)
        self.says = f"{name.capitalize()} is in the spell book now, and the scroll is blank. Choose it in Thornwatch."
        self.window.play("page")
        self.redraw()

    def back(self):
        self.window.show(self.came_from)

    def key(self, window, name):
        if name.isdigit() and 1 <= int(name) <= len(self.adventure.heroes):
            self.turn_to(int(name) - 1)
        elif name in ("c", "s"):
            self.back()
        else:
            super().key(window, name)

    # ---------- drawing ----------
    def heading(self, window, x, y, words):
        window.text(x, y, words, 17, INK)
        window.box(x, y + 25, x + WIDE, y + 27, INK)

    def row(self, window, x, y, words, value, note="", colour=INK):
        window.text(x, y, words, 14, FADED, theme.MONO, False)
        window.text(x + 130, y, value, 15, colour, theme.MONO)
        if note:
            window.text(x + WIDE, y + 1, note, 12, FADED, theme.MONO, False, anchor="ne")

    def draw_page(self, window):
        hero = self.hero
        window.panel(10, 10, 1146, 678, theme.PARCHMENT)
        draw_face(window, LEFT, 76, hero["look"], hero["race"], hero["class"])
        window.text_to_fit(LEFT + 100, 74, hero["name"], WIDE - 100, 22, INK)
        window.text(LEFT + 100, 106, describe(hero), 14, FADED, theme.MONO, False)
        self.draw_health(window, hero)
        self.heading(window, LEFT, 186, "Ability scores")
        for i, ability in enumerate(rules.ABILITIES):
            score = hero.strength_text() if ability == "STR" else str(hero["abilities"][ability])
            self.row(window, LEFT, 222 + i * 24, party.ABILITY_NAMES[ability], score, ability_note(hero, ability))
        self.heading(window, LEFT, 386, "Saving throws")
        for i, (kind, words) in enumerate((("wand", "Wands"), ("breath", "Breath"), ("death", "Poison, death"),
                                           ("petrify", "Stone"), ("spell", "Spells"))):
            magic = rules.magic_save_bonus(hero["race"], hero["abilities"]["CON"]) if kind in ("wand", "death", "spell") else 0
            self.row(window, LEFT, 422 + i * 24, words, f"{rules.save_needed(hero['class'], hero['level'], kind)} or more",
                     f"{signed(magic)} to the roll" if magic else "")
        self.draw_fighting(window, hero)
        self.draw_magic(window, hero)
        self.draw_gear(window, hero)
        window.box(24, 634, 1132, 636, FADED)
        window.text_to_fit(LEFT, 646, self.says, 1076, 14, BLUE, theme.MONO, False)
        if self.where == "fight":
            draw_keys(window, (("1-4", "hero"), ("Esc", "back")))
        else:
            draw_keys(window, (("1-4", "hero"), ("Arrows", "choose"), ("Enter", "use"), ("Esc", "back")))

    def draw_health(self, window, hero):
        down = hero["hit_points"] <= 0
        words = "Dead" if hero["condition"] == "dead" else f"Health {hero['hit_points']} of {hero['max_hit_points']}"
        window.text(LEFT + 100, 128, words, 15, RED if down or hero["condition"] == "dead" else INK, theme.MONO)
        level = hero["level"]
        needs = rules.XP_FOR_LEVEL[hero["class"]]
        most = self.adventure.most_levels()
        more = f" (next level at {needs[level]:,})" if level < most else ""
        if level < most and hero["experience"] >= needs[level]:
            more = f" (enough for level {level + 1})"
        window.text_to_fit(LEFT + 100, 150, f"Experience {hero['experience']:,}{more}", WIDE - 100, 12, FADED, theme.MONO,
                           False)

    def draw_fighting(self, window, hero):
        self.heading(window, MIDDLE, 74, "Fighting")
        armour, shield = hero.worn_armour(), hero.worn_shield()
        worn = " and ".join(one["name"] for one in (armour, shield) if one) or "no armour"
        self.row(window, MIDDLE, 112, "Armour class", str(hero.armour_class()), "lower is better")
        window.text(MIDDLE + 130, 133, worn, 12, FADED, theme.MONO, False)
        weapon = hero.weapon_in_hand()
        self.row(window, MIDDLE, 160, "In hand", called(weapon["name"]).capitalize() if weapon else "Nothing")
        if weapon:
            dice, bonus, damage = with_weapon(hero, weapon)
            needs = rules.to_hit_needed(hero["class"], hero["level"], EXAMPLE) - bonus
            self.row(window, MIDDLE, 184, "To hit", f"{needs} or more", f"against AC {EXAMPLE}")
            self.row(window, MIDDLE, 208, "Damage", span(dice, damage))
            shots = rules.MISSILE_WEAPONS.get(weapon["name"])
            if shots:
                self.row(window, MIDDLE, 232, "Shots", f"{shots[2]} a round")
        self.row(window, MIDDLE, 256, "Walks", f"{hero.move() // rules.MOVE_FT_PER_SQUARE} squares", "a round")
        if hero["class"] == "thief":
            self.heading(window, MIDDLE, 300, "Thief skills")
            for i, skill in enumerate(rules.THIEF_SKILLS):
                self.row(window, MIDDLE, 336 + i * 24, skill.capitalize(), f"   {hero.thief_skill(skill)}%")

    def draw_magic(self, window, hero):
        slots = hero.spell_slots()
        if not slots[0]:
            return
        self.heading(window, MIDDLE, 300, "Spells")
        ready = hero["spells_prepared"]
        self.row(window, MIDDLE, 336, "Each night", f"{slots[0]} level 1" + "".join(
            f", {many} level {level}" for level, many in enumerate(slots[1:], 2) if many) if not slots[3] else
                 " + ".join(str(many) for many in slots if many))
        words = ", ".join(f"{name}{f' x{ready.count(name)}' if ready.count(name) > 1 else ''}" for name in dict.fromkeys(ready))
        window.text(MIDDLE, 362, f"Ready: {words or 'none left today'}", 14 if len(words) < 120 else 11, INK, theme.MONO, False, width=WIDE)
        if self.where == "town":
            window.text(MIDDLE, 416, "Choose what to have ready. If every\nplace is taken, the oldest gives way.", 13, FADED,
                        theme.MONO, False)
        elif hero["spells_known"]:
            window.text(MIDDLE, 416, f"Spell book: {', '.join(hero['spells_known'])}", 13 if len(hero['spells_known']) < 9 else 11, FADED, theme.MONO, False,
                        width=WIDE)

    def draw_gear(self, window, hero):
        self.heading(window, RIGHT, 74, "Gear")
        gear = self.gear()
        if self.where == "fight":
            for i, (kind, _, thing) in enumerate(gear):
                used = thing["worn"] if kind == "armour" else thing["in_hand"]
                window.text(RIGHT, 112 + i * 24, called(thing["name"]).capitalize() + (
                    (" (worn)" if kind == "armour" else " (in hand)") if used else ""), 14, INK if used else FADED, theme.MONO, False)
        self.heading(window, RIGHT, 420, "In the pack")
        for i, item in enumerate(hero["items"][:6]):
            self.row(window, RIGHT, 456 + i * 22, item["name"].capitalize(), f"   {item['count']}" if item["count"] > 1 else "")
        self.row(window, RIGHT, 596, "Gold", f"   {hero['gold']:g}",
                 f"+{self.adventure.loot} to share" if self.adventure.loot else "")
