"""Things with a use: healing potions, scrolls, and good weapons that are found (no tkinter).

The party shares its potions: whoever needs one drinks it, whoever carries it. A scroll goes to somebody of its class, who
can read it once in a fight like a spell that is ready, or copy it into a spell book.
"""
import random

import rules_tables as rules
from fight import Hero

POTION, SCROLL = "healing potion", "scroll of "
GOOD_ARMOUR = (("fighter", "large shield"), ("cleric", "chain mail"), ("thief", "leather"))
# Who gets the good weapon from a hoard: the first class the party has, and what suits it.
GOOD_WEAPONS = (("fighter", "long sword"), ("thief", "long sword"), ("cleric", "mace"), ("magic-user", "dagger"))


def first_name(hero):
    return hero["name"].split()[0]


def count(heroes, name):
    return sum(item["count"] for hero in heroes for item in hero["items"] if item["name"] == name)


def use_up(heroes, name):
    """One less of something, whoever has it."""
    next(hero for hero in heroes if count([hero], name)).take_item(name)


# ---------- potions ----------
def can_drink(heroes, hero):
    return count(heroes, POTION) > 0 and hero["condition"] == "alive" and hero["hit_points"] < hero["max_hit_points"]


def drink(heroes, hero):
    """Outside a fight. Returns what happened, or None if it can't be done."""
    if not can_drink(heroes, hero):
        return None
    use_up(heroes, POTION)
    back = Hero(hero).heal(rules.roll(rules.POTION_HEALS))
    return f"{first_name(hero)} gets {back} hit point{'' if back == 1 else 's'} back."


# ---------- scrolls ----------
def scrolls(hero):
    """The spells this hero has on scrolls."""
    return [item["name"][len(SCROLL):] for item in hero["items"] if item["name"].startswith(SCROLL)]


def to_copy(hero):
    """The first spell on a scroll that would be new in this hero's spell book, or None."""
    return next((name for name in scrolls(hero) if hero["class"] == "magic-user" and name not in hero["spells_known"]
                 and rules.SPELLS[name]["class"] == "magic-user"), None)


def copy_scroll(hero):
    name = to_copy(hero)
    if name:
        hero.take_item(SCROLL + name)
        hero["spells_known"].append(name)
    return name


def scroll_for(heroes, level=1):
    """(who gets a scroll that is found, the spell on it), or None if nobody could read one."""
    for job in ("magic-user", "cleric"):
        reader = next((hero for hero in heroes if hero["class"] == job), None)
        if reader:
            first = [name for name, spell in rules.SPELLS.items() if spell["class"] == job and spell["level"] == level]
            new = [name for name in first if name not in reader["spells_known"]] if job == "magic-user" else first
            return reader, random.choice(new or first)
    return None


# ---------- finding something ----------
BEST_ARMOUR = {"fighter": ("plate mail", "large shield"), "cleric": ("plate mail",), "thief": ("studded leather",)}
BEST_WEAPON = {"fighter": ("long sword", "long bow"), "cleric": ("mace",), "thief": ("long sword", "sling"), "magic-user": ("dagger", "staff")}


def find_better(heroes, magic):
    """Something for a hero who has nothing as good of its kind. Gold's worth in potions if they all have."""
    wanted = []
    for hero in heroes:
        for field, best in (("armour", BEST_ARMOUR), ("weapons", BEST_WEAPON)):
            for name in best.get(hero["class"], ()):
                has = max((thing["magic"] for thing in hero[field] if thing["name"] == name), default=0)
                if has < magic:
                    wanted.append((has, random.random(), hero, field, name))
    if not wanted:
        owner = min(heroes, key=lambda hero: count([hero], POTION))
        owner.give_item(POTION, 3)
        return f"Three healing potions! {first_name(owner)} packs them."
    _, _, owner, field, name = min(wanted, key=lambda one: one[:2])
    (owner.give_armour if field == "armour" else owner.give_weapon)(name, magic=magic)
    return f"A {name} +{magic}! {first_name(owner)} packs it (C to use it)."


def find(heroes, what):
    """what: "potion", "oil", "scroll" (or "scroll 2": of the second level), "weapon" (+1), "blade" (+2), "relic", "armour", or "good 3": a weapon or armour +3 that is better than what somebody has. Gives it to whoever suits it best, and says so."""
    if what.startswith("scroll"):
        found = scroll_for(heroes, int(what[7:] or 1))
        if found:
            reader, name = found
            reader.give_item(SCROLL + name)
            return f"A scroll of {name}! {first_name(reader)} takes it."
        what = "potion"                              # nobody reads magic
    if what.startswith("good"):
        return find_better(heroes, int(what[5:]))
    if what == "armour":
        found = next(((hero, name) for job, name in GOOD_ARMOUR for hero in heroes if hero["class"] == job), None)
        if found:
            owner, name = found
            owner.give_armour(name, magic=1)
            return f"A {name} +1! {first_name(owner)} packs it (C to use it)."
        what = "potion"
    if what == "oil":
        owner = min(heroes, key=lambda hero: count([hero], "flask of oil"))
        owner.give_item("flask of oil")
        return f"A flask of oil! {first_name(owner)} packs it."
    if what == "relic":                              # the pilgrim's: for somebody who prays, if there is one
        owner = next((hero for hero in heroes if hero["class"] == "cleric"), None)
        if owner:
            owner.give_weapon("mace", magic=2)
            return f"The pilgrim's mace +2! {first_name(owner)} packs it (C to use it)."
        what = "blade"
    if what in ("weapon", "blade"):
        magic = 2 if what == "blade" else 1
        job, name = next((job, name) for job, name in GOOD_WEAPONS if any(hero["class"] == job for hero in heroes))
        owner = next(hero for hero in heroes if hero["class"] == job)
        owner.give_weapon(name, magic=magic)
        return f"A {name} +{magic}! {first_name(owner)} packs it (C to use it)."
    owner = min(heroes, key=lambda hero: count([hero], POTION))
    owner.give_item(POTION)
    return f"A healing potion! {first_name(owner)} packs it. Anybody can drink it."
