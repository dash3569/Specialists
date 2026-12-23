"""The town of Kestrel Hollow: the inn, the shop, the heroes' gear and the roads out."""
import random
from collections import Counter

import art
import heroes
import world


def describe(item):
    """What an item does, in a few words."""
    d = world.ITEMS[item]
    if d["kind"] == "potion":
        return f"heals {d['heal']}"
    if d["kind"] == "armour":
        return f"+{d['guard']} guard"
    return f"{d['damage']} damage" + (f", reach {d['reach']}" if d["reach"] > 1 else "")


def users(item):
    jobs = world.ITEMS[item]["jobs"]
    return "anybody" if len(jobs) in (0, 4) else ", ".join(jobs)


class TownScreen:
    """The game saves itself whenever the party comes here."""

    def __init__(self, app):
        self.app = app
        self.save()

    def save(self):
        if not heroes.save_game(self.app.party):
            self.app.say("The game could not be saved.")

    def missing(self, place):
        """The bell pieces the party still needs before it may go to this place."""
        return [piece for piece in world.PLACES[place]["needs"] if piece not in self.app.party.pieces]

    def draw(self):
        c, party = self.app.canvas, self.app.party
        self.app.draw_frame()
        art.draw_town(c)
        c.create_text(776, 38, text="Kestrel Hollow", fill=art.GOLD, font=art.FONT_B)
        c.create_text(624, 62, text=f"Gold: {party.gold}", anchor="w", fill=art.TEXT, font=art.FONT)
        c.create_text(624, 82, text="Bell pieces: " + (", ".join(party.pieces) or "none yet"), anchor="w", fill=art.TEXT, font=art.FONT)
        price = f"{world.INN_PRICE} gold" if party.gold >= world.INN_PRICE else "free, you look poor"
        self.app.button(624, 100, 304, 30, f"1  Rest at the inn ({price})", self.go_inn)
        self.app.button(624, 138, 304, 30, "2  Shop", self.go_shop)
        self.app.button(624, 176, 304, 30, "3  Heroes and gear", self.go_heroes)
        for i, place in enumerate(world.PLACES):
            missing = self.missing(place)
            self.app.button(624, 214 + i * 38, 304, 30, f"{i + 4}  {world.PLACES[place]['name']}",
                            lambda p=place: self.go_place(p), on=not missing)
            if missing:
                c.create_text(776, 252 + i * 38, text="Shut until you have the " + " and the ".join(missing),
                              fill=art.DIM, font=art.FONT_S)
        c.create_text(776, 362, text="The game saves itself here.  M: sound on or off", fill=art.DIM, font=art.FONT_S)
        c.create_text(776, 380, text="Escape: back to the title", fill=art.DIM, font=art.FONT_S)

    def go_inn(self):
        party = self.app.party
        paid = party.gold >= world.INN_PRICE
        party.gold -= world.INN_PRICE if paid else 0
        party.rest()
        self.save()
        self.app.sounds.play("heal")
        self.app.say("Everybody wakes up well." if paid else "The innkeeper lets you sleep for nothing. Everybody wakes up well.")
        self.app.say(f"Somebody at breakfast says: \"{random.choice(world.RUMOURS)}\"")

    def go_shop(self):
        self.app.show(ShopScreen(self.app, self))

    def go_heroes(self):
        self.app.show(HeroScreen(self.app, self))

    def go_place(self, place):
        if self.missing(place):
            self.app.say(f"{world.PLACES[place]['name']} is shut. You need the {' and the '.join(self.missing(place))}.")
            return
        from explore import ExploreScreen
        self.app.show(ExploreScreen(self.app, place))
        self.app.say(world.PLACES[place]["text"])

    def key(self, keysym):
        action = {"1": self.go_inn, "2": self.go_shop, "3": self.go_heroes}.get(keysym)
        if action:
            action()
        elif keysym in ("4", "5", "6"):
            self.go_place(list(world.PLACES)[int(keysym) - 4])
        elif keysym == "Escape":
            from title import TitleScreen
            self.save()
            self.app.show(TitleScreen(self.app))

    def click(self, x, y):
        pass


class ShopScreen:
    def __init__(self, app, town):
        self.app, self.town = app, town

    def draw(self):
        c, party = self.app.canvas, self.app.party
        self.app.draw_frame()
        art.draw_town(c)
        c.create_text(624, 34, text="The shop", anchor="w", fill=art.GOLD, font=art.FONT_B)
        c.create_text(928, 34, text=f"Gold: {party.gold}", anchor="e", fill=art.GOLD, font=art.FONT_B)
        for i, item in enumerate(world.SHOP_STOCK):
            y, price = 50 + i * 38, world.ITEMS[item]["price"]
            self.app.button(624, y, 304, 22, f"{i + 1}  {item}, {price} gold", lambda n=item: self.buy(n), on=party.gold >= price)
            c.create_text(776, y + 29, text=f"{describe(item)}, for {users(item)}", fill=art.DIM, font=art.FONT_S)
        self.app.button(624, 362, 304, 28, "Back (Esc)", self.leave)

    def buy(self, item):
        before = self.app.party.gold
        self.app.say(self.app.party.buy(item) + (" Put it on under Heroes and gear."
                     if self.app.party.gold < before and world.ITEMS[item]["kind"] != "potion" else ""))
        if self.app.party.gold < before:
            self.app.sounds.play("chest")

    def leave(self):
        self.town.save()
        self.app.show(self.town)

    def key(self, keysym):
        if keysym == "Escape":
            self.leave()
        elif len(keysym) == 1 and "1" <= keysym <= "8":
            self.buy(world.SHOP_STOCK[int(keysym) - 1])

    def click(self, x, y):
        pass


class HeroScreen:
    """Stats, gear and the bag. back: the screen to go back to (the town or a place)."""

    def __init__(self, app, back):
        self.app, self.back = app, back
        self.active_hero = 0
        self.row = 0                     # the bag line that Enter would use

    def lines(self):
        return sorted(Counter(self.app.party.bag).items())

    def draw(self):
        c, hero = self.app.canvas, self.app.party.heroes[self.active_hero]
        self.app.draw_frame()
        art.draw_panel(c, *art.VIEW)
        art.draw_figure(c, hero.job, 460, 300, 210, down=hero.hp <= 0)
        c.create_text(44, 48, text=hero.name, anchor="w", fill=art.GOLD, font=art.FONT_H)
        c.create_text(44, 76, text=f"{hero.job}, level {hero.level}", anchor="w", fill=art.DIM, font=art.FONT)
        for i, stat in enumerate(world.STATS):
            c.create_text(44, 108 + i * 22, text=stat, anchor="w", fill=art.TEXT, font=art.FONT)
            c.create_text(190, 108 + i * 22, text=f"{hero.stats[stat]}  ({hero.bonus(stat):+d})", anchor="e", fill=art.GOLD, font=art.FONT_B)
        after = f"{world.XP_FOR_LEVEL[hero.level + 1]} for level {hero.level + 1}" if hero.level < world.MAX_LEVEL else "top level"
        facts = [f"Health {hero.hp}/{hero.hp_max()}" + (f"     Breath {hero.breath}/{hero.breath_max()}" if hero.breath_max() else ""),
                 f"Attack {hero.attack():+d}     Guard {hero.guard()}     Moves {hero.move()}",
                 f"Weapon: {hero.weapon} ({describe(hero.weapon)}, {hero.bonus('Might'):+d} Might)",
                 f"Armour: {hero.armour} ({describe(hero.armour)})",
                 f"Experience {hero.xp} ({after})",
                 "Spells: " + ", ".join(hero.spells()) if hero.spells() else ""]
        for i, fact in enumerate(facts):
            c.create_text(44, 206 + i * 24, text=fact, anchor="w", fill=art.TEXT, font=art.FONT)
        c.create_text(44, 382, text="1 to 4 or a click on a card: another hero", anchor="w", fill=art.DIM, font=art.FONT_S)
        c.create_text(624, 34, text="The bag", anchor="w", fill=art.GOLD, font=art.FONT_B)
        c.create_text(928, 34, text="click, or arrows and Enter", anchor="e", fill=art.DIM, font=art.FONT_S)
        lines = self.lines()
        for i, (item, count) in enumerate(lines):
            fits = world.ITEMS[item]["kind"] == "potion" or hero.job in world.ITEMS[item]["jobs"]
            label = ("> " if i == self.row % len(lines) else "") + f"{item}{f' x{count}' if count > 1 else ''}: {describe(item)}"
            self.app.button(624, 48 + i * 24, 304, 21, label, lambda n=item: self.use(n), on=fits)
        if not lines:
            c.create_text(776, 70, text="Empty", fill=art.DIM, font=art.FONT)
        if "Mending Chime" in hero.spells():
            self.app.button(300, 340, 270, 28, "Mending Chime (C): 2 breath", self.chime)
        self.app.button(624, 364, 304, 28, "Back (Esc)", self.leave)

    def use(self, item):
        party, hero = self.app.party, self.app.party.heroes[self.active_hero]
        before = list(party.bag)
        potion = world.ITEMS[item]["kind"] == "potion"
        self.app.say(party.drink(hero) if potion else party.equip(hero, item))
        if party.bag != before:
            self.app.sounds.play("heal" if potion else "chest")

    def chime(self):
        """The bellwright heals whoever is hurt worst, outside a battle."""
        party = self.app.party
        before = party.heroes[self.active_hero].breath
        self.app.say(party.chime(party.heroes[self.active_hero]))
        if party.heroes[self.active_hero].breath < before:
            self.app.sounds.play("heal")

    def leave(self):
        if hasattr(self.back, "save"):
            self.back.save()
        self.app.show(self.back)

    def key(self, keysym):
        lines = self.lines()
        if keysym in ("1", "2", "3", "4"):
            self.active_hero = int(keysym) - 1
        elif keysym in ("Up", "Down") and lines:
            self.row = (self.row + (1 if keysym == "Down" else -1)) % len(lines)
        elif keysym == "Return" and lines:
            self.use(lines[self.row % len(lines)][0])
        elif keysym == "c" and "Mending Chime" in self.app.party.heroes[self.active_hero].spells():
            self.chime()
        elif keysym in ("Escape", "h"):
            self.leave()

    def click(self, x, y):
        if art.CARDS_Y <= y <= art.CARDS_Y + art.CARD_H and x >= 16 and (x - 16) % 234 <= art.CARD_W and (x - 16) // 234 < 4:
            self.active_hero = (x - 16) // 234
