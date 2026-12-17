"""Making a party: rolling up characters, what they start with, and the ready-made four (no tkinter)."""
import random

import rules_tables as rules
from character import MAX_NAME, adjusted, classes_allowed, create, race_allowed

PARTY_SIZE = 4
NEW_SPELLS = 2               # how many spells a new magic-user's player picks

ABILITY_NAMES = {"STR": "Strength", "INT": "Intelligence", "WIS": "Wisdom", "DEX": "Dexterity",
                 "CON": "Constitution", "CHA": "Charisma"}
CLASS_WORDS = {
    "fighter": "The best in a fight: most health, any armour, any weapon. Stands in front.",
    "cleric": "Heals the party and drives off the risen dead. Good armour, blunt weapons only.",
    "magic-user": "Weak at first, but one spell can end a fight. No armour. You pick two spells.",
    "thief": "Sneaks, listens, opens locks, finds traps, and strikes hard from behind.",
}
RACE_WORDS = {
    "human": "Can take any class, and learns fast: 10% extra experience.",
    "dwarf": "Tough, resists magic and poison, sees in the dark, notices traps in stone.",
    "elf": "Quick, sees in the dark, finds secret doors, hardly ever put to sleep or charmed.",
    "halfling": "Small and nimble, resists magic and poison, deadly with a bow or sling.",
}
SPELL_WORDS = {
    "sleep": "Puts a whole group of weak monsters to sleep, with no way to resist.",
    "magic missile": "A dart of force that never misses: 2 to 5 damage.",
    "shield": "Makes you hard to hit for the rest of the fight.",
    "burning hands": "Flames in front of you. Weak now, stronger as you level up.",
}
# OUR RULE: a new character's first gear is chosen for them and paid from their starting gold. What is left is
# theirs to spend, and nobody starts with less than LEAST_GOLD.
LEAST_GOLD = 5
KITS = {
    "fighter": {"armour": ["chain mail", "large shield"], "weapons": ["long sword", "short bow"],
                "items": {"torch": 3, "rope": 1, "rations": 3}},
    "cleric": {"armour": ["chain mail"], "weapons": ["mace"], "items": {"holy symbol": 1, "torch": 2, "rations": 3}},
    "magic-user": {"armour": [], "weapons": ["staff", "dart (thrown)", "dagger"], "items": {"spell book": 1, "torch": 2, "rations": 3}},
    "thief": {"armour": ["leather"], "weapons": ["short sword", "sling"],
              "items": {"thieves' tools": 1, "torch": 2, "rations": 3}},
}
NAMES = {
    "human": "Aldric Anwen Bertil Corin Edda Garrick Hesta Joran Katrin Lorcan Maren Petra Rowan Sable Tobin Una Wystan",
    "dwarf": "Balgrim Brenna Dagna Durrik Gerta Hild Korgan Magda Norri Orla Ruk Sigrun Thrain Ulfa",
    "elf": "Aelis Caladin Elowen Faelan Ithil Liriel Maelis Nimue Saelor Sylvar Thessaly Vael",
    "halfling": "Bindy Clover Dill Fenwick Hob Merrily Nell Odo Perrin Posy Robin Tam Teasel Wilf",
}
SURNAMES = {
    "human": "Ashdown Blackwood Carrow Fairlie Harrow Marsh Oakes Reed Stane Thorne Wick",
    "dwarf": "Anvil Coalbeard Deepdelve Granite Ironfoot Ore Slate Stonehand",
    "elf": "Brightwater Dusk Fern Moonwell Silverleaf Starling Willow",
    "halfling": "Appleby Barley Burrows Greenhill Puddle Thistle Underbough",
}
SKINS = ("#f6d7b8", "#e2ac7e", "#d6a076", "#b47a50", "#8a5a38", "#5e3c28")
HAIRS = ("#2c2220", "#54361f", "#6e421e", "#ba5422", "#c89a4a", "#e2d6a0", "#b4b0ac", "#7a2c22")
CLOTHES = {"fighter": ("#80869a", "#7a5a4a", "#5a6a7c"), "cleric": ("#cec8b4", "#8c8494", "#b49a6a"),
           "magic-user": ("#424aa0", "#6a3a86", "#2e6a68"), "thief": ("#48683a", "#4a4450", "#6a4a36")}


def random_look(race, char_class):
    """A face: colours and what is on it. faces.py draws it."""
    beard = random.random() < {"dwarf": 0.65, "human": 0.35}.get(race, 0)
    return {"skin": random.choice(SKINS), "hair": random.choice(HAIRS), "long_hair": random.random() < 0.5,
            "beard": beard, "head": {"fighter": random.choice(("helmet", "none")), "thief": random.choice(("hood", "none")),
                                     "magic-user": random.choice(("hat", "none", "none"))}.get(char_class, "none"),
            "clothes": random.choice(CLOTHES[char_class])}


def random_name(race, others=()):
    """A first name and surname that nobody in others has."""
    taken = set(" ".join(others).split())
    while True:
        name = f"{random.choice(NAMES[race].split())} {random.choice(SURNAMES[race].split())}"
        if len(name) <= MAX_NAME and not taken & set(name.split()):
            return name


def price(name):
    for table, column in ((rules.ARMOUR, 1), (rules.SHIELDS, 1), (rules.WEAPONS, 2), (rules.MISSILE_WEAPONS, 4)):
        if name in table:
            return table[name][column]
    raise KeyError(name)


def equip(hero):
    """Give a new character the first gear of their class and take its price from their gold."""
    kit = KITS[hero["class"]]
    for name in kit["armour"]:
        hero.give_armour(name, worn=True)
    for i, name in enumerate(reversed(kit["weapons"])):
        hero.give_weapon(name, in_hand=i == len(kit["weapons"]) - 1)
    hero["weapons"].reverse()                    # the main weapon first
    for name, count in kit["items"].items():
        hero.give_item(name, count)
    cost = sum(price(name) for name in kit["armour"] + kit["weapons"])
    hero["gold"] = float(max(LEAST_GOLD, round(hero["gold"] - cost, 2)))


def prepare_first_spells(hero, first="cure light wounds"):
    """Fill the level 1 slots, so a new caster is ready to go."""
    slots = hero.spell_slots()[0]
    if slots and first in hero.castable_spells():
        hero["spells_prepared"] = [first] * slots


# ---------- rolling one up ----------
class Maker:
    """One character being made. Everything the player can do on that screen is a method here."""

    def __init__(self, other_names=()):
        self.other_names = other_names           # of those already in the party
        self.race = self.job = None
        self.name, self.own_name = "", False     # own_name: the player typed it, so don't replace it
        self.spells = []
        self.look = None
        self.roll()

    def roll(self):
        """Three dice for each ability (1s, 2s and 3s rolled again), all done again until at least one race and class is possible."""
        while True:
            self.dice = rules.roll_ability_dice()
            if any(classes_allowed(self.rolled(), race) for race in rules.RACES):
                break
        if self.race and not classes_allowed(self.rolled(), self.race):
            self.race = None
        self.check_class()

    def rolled(self):
        return {a: sum(dice) for a, dice in self.dice.items()}

    def scores(self):
        """As they will be: with the race's changes, once a race is chosen."""
        return adjusted(self.rolled(), self.race) if self.race else self.rolled()

    def classes(self):
        return classes_allowed(self.rolled(), self.race) if self.race else []

    def check_class(self):
        if self.job not in self.classes():
            self.job = None
            self.spells = []

    def why_not_race(self, race):
        """None if the race can be chosen, else the reason."""
        if classes_allowed(self.rolled(), race):
            return None
        if race_allowed(self.rolled(), race):
            return "no class fits these scores"
        after = adjusted(self.rolled(), race)
        wrong = [f"{ABILITY_NAMES[a]} {low} or more" if after[a] < low else f"{ABILITY_NAMES[a]} {high} or less"
                 for a, (low, high) in rules.RACES[race]["limits"].items() if not low <= after[a] <= high]
        return "needs " + " and ".join(wrong)

    def why_not_class(self, job):
        if not self.race:
            return "choose a race first"
        if job in self.classes():
            return None
        if job not in rules.RACES[self.race]["classes"]:
            return f"no {self.race} can be a {job}"
        scores = self.scores()
        return "needs " + " and ".join(f"{ABILITY_NAMES[a]} {least}" for a, least in
                                       rules.CLASSES[job]["minimum"].items() if scores[a] < least)

    def choose_race(self, race):
        if self.why_not_race(race) or race == self.race:
            return
        self.race = race
        self.check_class()
        if not self.own_name:
            self.new_name()
        self.new_look()

    def choose_class(self, job):
        if self.why_not_class(job) or job == self.job:
            return
        self.job, self.spells = job, []
        self.new_look()

    def new_name(self):
        if self.race:
            self.name, self.own_name = random_name(self.race, self.other_names), False

    def new_look(self):
        if self.race:
            self.look = random_look(self.race, self.job or rules.RACES[self.race]["classes"][0])

    def type(self, letter):
        if len(self.name) < MAX_NAME and letter.isprintable():
            self.name, self.own_name = self.name + letter, True

    def rub_out(self):
        self.name, self.own_name = self.name[:-1], True

    def toggle_spell(self, spell):
        if spell in self.spells:
            self.spells.remove(spell)
        elif len(self.spells) < NEW_SPELLS:
            self.spells.append(spell)

    def still_to_do(self, other_names=()):
        """What is missing, in plain words, or None when the character is ready."""
        if not self.race:
            return "Choose a race."
        if not self.job:
            return "Choose a class."
        name = " ".join(self.name.split())
        if not name:
            return "Give them a name."
        if name.lower() in (" ".join(other.split()).lower() for other in other_names):
            return "Someone in the party already has that name."
        if self.job == "magic-user" and len(self.spells) < NEW_SPELLS:
            return f"Pick {NEW_SPELLS - len(self.spells)} more spell{'s' if len(self.spells) < NEW_SPELLS - 1 else ''}."
        return None

    def finish(self):
        hero = create(self.name, self.race, self.job, self.rolled(), look=dict(self.look))
        equip(hero)
        if self.job == "magic-user":
            hero["spells_known"] = list(self.spells)
            prepare_first_spells(hero, self.spells[0])
        else:
            prepare_first_spells(hero)
        return hero


def new_spells():
    return [name for name, spell in rules.SPELLS.items() if spell["class"] == "magic-user" and spell["level"] == 1]


# ---------- the ready-made four ----------
# Scores are before the race's changes, in the order STR INT WIS DEX CON CHA. Each adds up to 90, the average of a rolled hero.
READY_MADE = (
    ("Bram Holloway", "human", "fighter", (17, 13, 13, 16, 17, 14), 30, "Old soldier. Stands in front.",
     {"skin": "#d6a076", "hair": "#543620", "long_hair": False, "beard": True, "head": "helmet", "clothes": "#808694"}),
    ("Dorra Flint", "dwarf", "cleric", (15, 13, 17, 14, 17, 14), 20, "Heals, scolds, and fears nothing dead.",
     {"skin": "#dea07c", "hair": "#ba5422", "long_hair": True, "beard": False, "head": "none", "clothes": "#cec8b4"}),
    ("Ilyen Vale", "elf", "magic-user", (13, 18, 14, 16, 16, 13), 40, "Curious about all the wrong books.",
     {"skin": "#ecccac", "hair": "#e2d6a0", "long_hair": True, "beard": False, "head": "none", "clothes": "#424aa0"}),
    ("Pip Tansy", "halfling", "thief", (15, 14, 13, 17, 16, 15), 50, "Goes first, quietly. Comes back richer.",
     {"skin": "#e2ac7e", "hair": "#6e421e", "long_hair": False, "beard": False, "head": "hood", "clothes": "#48683a"}),
)
# What they have on top of the gear in KITS (the owner found them too weak without it): a potion each, and this.
READY_ARMOUR = {"Dorra Flint": "medium shield"}
READY_WORDS = {one[0]: one[5] for one in READY_MADE}


def ready_made():
    party = []
    for name, race, job, scores, gold, _, look in READY_MADE:
        hero = create(name, race, job, dict(zip(rules.ABILITIES, scores)), gold=0, look=dict(look))
        equip(hero)
        if name in READY_ARMOUR:
            hero.give_armour(READY_ARMOUR[name], worn=True)
        hero.give_item("healing potion")
        hero["gold"] = float(gold)
        if job == "magic-user":
            hero["spells_known"] = ["sleep", "magic missile"]
            prepare_first_spells(hero, "sleep")
        else:
            prepare_first_spells(hero)
        party.append(hero)
    return party
