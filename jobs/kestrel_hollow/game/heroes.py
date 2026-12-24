"""The party and its rules. No tkinter here, so it can be tested without a window."""
import json
import os
import random

from world import CLASSES, ITEMS, MAX_LEVEL, SPELLS, START_GOLD, STATS, XP_FOR_LEVEL

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "kestrel_hollow", "save.json")


def roll(dice):
    """roll("2d6+2") -> int. An empty text gives 0."""
    if not dice:
        return 0
    count, rest = dice.split("d")
    sides, _, extra = rest.partition("+")
    return sum(random.randint(1, int(sides)) for _ in range(int(count))) + int(extra or 0)


def new_stats():
    """Each stat: the best 3 of 4 six-sided dice."""
    return {stat: sum(sorted(random.randint(1, 6) for _ in range(4))[1:]) for stat in STATS}


class Hero:
    def __init__(self, name, job, stats):
        self.name = name
        self.job = job
        self.stats = stats
        self.level = 1
        self.xp = 0
        self.weapon = CLASSES[job]["weapon"]
        self.armour = CLASSES[job]["armour"]
        self.hp = self.hp_max()
        self.breath = self.breath_max()

    def bonus(self, stat):
        return (self.stats[stat] - 10) // 2

    def hp_max(self):
        c = CLASSES[self.job]
        return max(4, c["hp"] + (self.level - 1) * c["hp_level"] + self.bonus("Heart") * self.level)

    def breath_max(self):
        breath = CLASSES[self.job]["breath"]
        return breath + 2 * (self.level - 1) if breath else 0

    def attack(self):
        return CLASSES[self.job]["attack"] + self.level - 1 + self.bonus("Might")

    def guard(self):
        return CLASSES[self.job]["guard"] + self.bonus("Grace") + ITEMS[self.armour]["guard"]

    def reach(self):
        return ITEMS[self.weapon]["reach"]

    def move(self):
        return CLASSES[self.job]["move"]

    def damage(self):
        return max(1, roll(ITEMS[self.weapon]["damage"]) + self.bonus("Might"))

    def spells(self):
        return [name for name, s in SPELLS.items() if s["job"] == self.job and s["level"] <= self.level]

    def add_xp(self, amount):
        """Add experience. Returns a message for every level gained."""
        self.xp += amount
        messages = []
        while self.level < MAX_LEVEL and self.xp >= XP_FOR_LEVEL[self.level + 1]:
            before = self.hp_max()
            self.level += 1
            self.hp += self.hp_max() - before
            messages.append(f"{self.name} reaches level {self.level}!")
        return messages

    def to_dict(self):
        return {"name": self.name, "job": self.job, "stats": self.stats, "level": self.level, "xp": self.xp,
                "hp": self.hp, "breath": self.breath, "weapon": self.weapon, "armour": self.armour}

    @classmethod
    def from_dict(cls, d):
        hero = cls(d["name"], d["job"], d["stats"])
        for field in ("level", "xp", "hp", "breath", "weapon", "armour"):
            setattr(hero, field, d[field])
        return hero


class Party:
    def __init__(self, heroes):
        self.heroes = heroes
        self.gold = START_GOLD
        self.bag = ["Honey tonic", "Honey tonic"]
        self.pieces = []
        self.seen = {}                  # place key -> set of (x, y)
        self.taken = {}

    def alive(self):
        return [h for h in self.heroes if h.hp > 0]

    def rest(self):
        for h in self.heroes:
            h.hp, h.breath = h.hp_max(), h.breath_max()

    def buy(self, item):
        price = ITEMS[item]["price"]
        if self.gold < price:
            return f"You can't afford the {item}."
        self.gold -= price
        self.bag.append(item)
        return f"Bought: {item}."

    def equip(self, hero, item):
        kind = ITEMS[item]["kind"]
        if item not in self.bag or kind not in ("weapon", "armour"):
            return f"{hero.name} can't wear that."
        if hero.job not in ITEMS[item]["jobs"]:
            return f"A {hero.job} can't use the {item}."
        self.bag.remove(item)
        self.bag.append(getattr(hero, kind))
        setattr(hero, kind, item)
        return f"{hero.name} now uses the {item}."

    def drink(self, hero):
        if "Honey tonic" not in self.bag:
            return "There is no Honey tonic left."
        if hero.hp <= 0:
            return f"{hero.name} has fallen and can't drink."
        if hero.hp >= hero.hp_max():
            return f"{hero.name} isn't hurt."
        self.bag.remove("Honey tonic")
        before = hero.hp
        hero.hp = min(hero.hp_max(), hero.hp + roll(ITEMS["Honey tonic"]["heal"]))
        return f"{hero.name} drinks a Honey tonic: {hero.hp - before} health back."

    def chime(self, healer):
        """Mending Chime outside a battle, for the standing hero who is hurt worst."""
        spell = SPELLS["Mending Chime"]
        hurt = [h for h in self.alive() if h.hp < h.hp_max()]
        if healer.hp <= 0:
            return f"{healer.name} has fallen and can't ring."
        if not hurt:
            return "Nobody who stands is hurt."
        if healer.breath < spell["cost"]:
            return f"{healer.name} has no breath left for it."
        healer.breath -= spell["cost"]
        hero = min(hurt, key=lambda h: h.hp / h.hp_max())
        before = hero.hp
        hero.hp = min(hero.hp_max(), hero.hp + max(1, roll(spell["dice"]) + healer.bonus("Wits")))
        return f"{healer.name} rings a Mending Chime: {hero.name} gets {hero.hp - before} health back."

    def to_dict(self):
        return {"heroes": [h.to_dict() for h in self.heroes], "gold": self.gold, "bag": self.bag, "pieces": self.pieces,
                "seen": {k: sorted(v) for k, v in self.seen.items()},
                "taken": {k: sorted(v) for k, v in self.taken.items()}}

    @classmethod
    def from_dict(cls, d):
        party = cls([Hero.from_dict(h) for h in d["heroes"]])
        party.gold, party.bag, party.pieces = d["gold"], d["bag"], d["pieces"]
        party.seen = {k: {tuple(p) for p in v} for k, v in d["seen"].items()}      # JSON turns pairs into lists
        party.taken = {k: {tuple(p) for p in v} for k, v in d["taken"].items()}
        return party


def save_game(party):
    """Save the party. True when it worked."""
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE + ".new", "w") as f:
            json.dump(party.to_dict(), f)
        os.replace(SAVE_FILE + ".new", SAVE_FILE)
        return True
    except OSError:
        return False


def load_game():
    """The saved party, or None when there is none or it is damaged."""
    try:
        with open(SAVE_FILE) as f:
            return Party.from_dict(json.load(f))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
