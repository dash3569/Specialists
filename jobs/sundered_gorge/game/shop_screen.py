"""The smithy, the general store and the chapel's counter: one screen for all three. shop.py does the sums."""
import items
import rules_tables as rules
import shop
import theme
from fight import with_weapon
from menu import Button, Menu
from parts import draw_keys, full_name, small
from sheet import EXAMPLE, Sheet, span

LEFT, MIDDLE, WIDE = 40, 590, 526
TOP, ROW, ROWS = 196, 37, 10
SHOPS = {                        # title, the tabs: (name, what it says), the welcome
    "smithy": ("The smithy", (("armour", "Armour"), ("weapons", "Hand weapons"), ("missiles", "Bows and throwing"), ("sell", "Sell")),
               "\"Only what you can use, mind. I don't want to see good steel wasted.\""),
    "store": ("The general store", (("store", "Goods"),), "\"Mind the step. And the cat. And the other step.\""),
    "chapel": ("The chapel", (("chapel", "Healing"),), "\"The dead we bring back for nothing. The living can spare a coin.\""),
}


class Shop(Menu):
    def __init__(self, adventure, kind, came_from):
        super().__init__()
        self.adventure, self.kind, self.came_from = adventure, kind, came_from
        self.title, self.tabs, self.says = SHOPS[kind]
        self.tab, self.number = self.tabs[0][0], 0
        self.at = f"hero {self.number}"

    @property
    def hero(self):
        return self.adventure.heroes[self.number]

    # ---------- what is for sale ----------
    def rows(self):
        """[(a name, the words, what it costs or None, what happens, more about it)]"""
        heroes, hero = self.adventure.heroes, self.hero
        if self.tab == "sell":
            things = hero["armour"] + hero["weapons"]
            out = []
            for i, thing in enumerate(things):
                value, used = shop.worth(thing), thing.get("worn") or thing.get("in_hand")
                out.append((f"sell {i}", f"{full_name(thing).capitalize()}{' (in use)' if used else ''}: "
                            + (f"{value:g} gold" if value else "not wanted"), None, lambda thing=thing: shop.sell(hero, thing),
                            "Sold for good. The smith pays half of what it costs new." if value else
                            "The smith doesn't buy magic, or things worth next to nothing."))
            return out
        if self.tab == "chapel":
            out = []
            for one in heroes:
                cost = shop.healing_cost(one)
                if cost is not None:
                    out.append((f"heal {one['id']}", f"Heal {items.first_name(one)} ({one['hit_points']}/{one['max_hit_points']}): "
                                f"{cost:g} gold", cost, lambda one=one: shop.heal(heroes, one),
                                "Well again at once, with no days in bed. Spells still need a night's sleep."))
            return out + [self.ware(items.POTION)]
        names = [name for name in rules.STORE if name != items.POTION] if self.tab == "store" else shop.goods(hero, self.tab)
        return [self.ware(name) for name in names]

    def ware(self, name):
        cost = shop.price(name)
        return (f"buy {name}", f"{name.capitalize()}: {cost:g} gold" if cost else f"{name.capitalize()}: free", cost,
                lambda: shop.buy(self.adventure.heroes, self.hero, name), self.about(name))

    def about(self, name):
        hero = self.hero
        if name in rules.STORE:
            has = items.count(self.adventure.heroes, name)
            return f"{rules.STORE_NOTES[name]} You have {has or 'none'}."
        if name in rules.ARMOUR or name in rules.SHIELDS:
            kind = rules.ARMOUR if name in rules.ARMOUR else rules.SHIELDS
            worn = hero.worn_armour() if name in rules.ARMOUR else hero.worn_shield()
            now = hero.armour_class()
            then = now + kind[name][0] - (kind[worn["name"]][0] - worn["magic"] if worn else 0)
            walk = f" Walks {min(rules.RACES[hero['race']]['move'], kind[name][3]) // rules.MOVE_FT_PER_SQUARE} squares a round." \
                if name in rules.ARMOUR else ""
            return f"Armour class would be {then}, and is {now} now. Lower is better.{walk}"
        dice, bonus, damage = with_weapon(hero, {"name": name, "magic": 0})
        needs = rules.to_hit_needed(hero["class"], hero["level"], EXAMPLE) - bonus
        shots = rules.MISSILE_WEAPONS[name][2] if name in rules.MISSILE_WEAPONS else 1
        return f"{span(dice, damage)} damage. {items.first_name(hero)} hits armour class {EXAMPLE} with {needs} or more." \
            + (f" {shots} shots a round." if shots > 1 else "")

    # ---------- what can be pressed ----------
    def buttons(self):
        out = []
        for i, one in enumerate(self.adventure.heroes):
            x = 24 + i * 222
            out.append(Button(f"hero {i}", x, 24, x + 212, 54, f"{i + 1}  {one['name']}", lambda i=i: self.turn_to(i),
                              i == self.number, size=13))
        out.append(Button("back", 932, 24, 1132, 54, "Back", self.back, size=15))
        if len(self.tabs) > 1:
            for i, (name, words) in enumerate(self.tabs):
                x = LEFT + i * 271
                out.append(Button(f"tab {name}", x, 142, x + 263, 174, words, lambda name=name: self.open_tab(name),
                                  name == self.tab, size=15))
        gold = shop.purse(self.adventure.heroes)
        for i, (name, words, cost, action, _) in enumerate(self.rows()):
            x, y = LEFT if i < ROWS else MIDDLE, TOP + i % ROWS * ROW
            out.append(Button(name, x, y, x + WIDE, y + 31, words, lambda action=action: self.deal(action),
                              enabled=cost is None or cost <= gold, size=14))
        return out

    def turn_to(self, number):
        self.number, self.at = number, f"hero {number}"
        self.window.play("page")
        self.redraw()

    def open_tab(self, name):
        self.tab, self.at = name, f"tab {name}"
        self.redraw()

    def deal(self, action):
        done, self.says = action()
        if done:
            self.window.play("heal" if self.tab == "chapel" and "well again" in self.says else "coins")
        self.redraw()

    def back(self):
        self.window.show(self.came_from)

    def key(self, window, name):
        if self.note is None and name.isdigit() and 1 <= int(name) <= len(self.adventure.heroes):
            self.turn_to(int(name) - 1)
        elif self.note is None and name == "c":
            window.play("page")
            window.show(Sheet(self.adventure, self.number, "town", self))
        else:
            super().key(window, name)

    # ---------- drawing ----------
    def draw_page(self, window):
        window.panel(10, 10, 1146, 678)
        window.text(LEFT, 74, self.title, 28, theme.GOLD)
        heroes = self.adventure.heroes
        window.text(1116, 80, f"The party's gold: {shop.purse(heroes):,g}", 17, theme.GOLD, anchor="ne")
        window.box(LEFT, 124, 1116, 126, theme.EDGE)
        rows = self.rows()
        if not rows:
            small(window, LEFT, TOP + 6, f"{items.first_name(self.hero)} " + (
                "has nothing to sell." if self.tab == "sell" else f"can't use any of it: a {self.hero['class']}'s ways."), theme.DIM)
        window.box(LEFT, 578, 1116, 580, theme.EDGE)
        about = next((more for name, _, _, _, more in rows if name == self.at), "Point at something to hear more about it.")
        small(window, LEFT, 592, about, theme.TEXT, 1076)
        small(window, LEFT, 636, self.says, theme.WARM, 1076)
        draw_keys(window, (("1-4", "who buys"), ("Arrows", "choose"), ("Enter", "buy"), ("C", "character sheet"), ("Esc", "back")))
