"""The character record: everything the game knows about one adventurer (no tkinter).

THE RECORD NEVER CHANGES SHAPE. Later adventures read these records, so fields may be added, but never renamed,
removed or given a new meaning. tests/character_format_1.json is a saved example that must always load.

One character as JSON ("format": 1):
    format                1
    id                    random letters and digits: tells two characters with the same name apart
    name, race, class     race and class are the names used in rules_tables.py
    level, experience     whole numbers
    abilities             {"STR": 17, "INT": ...}, with the race's changes already made
    exceptional_strength  the d% roll of a fighter with STR 18 (1 to 100, 100 is written 18/00), or 0
    hit_points            now; 0 or less is unconscious
    max_hit_points        always the sum of hit_points_by_level
    hit_points_by_level   what each level gave, constitution bonus included: [12, 7]
    condition             "alive" or "dead"
    armour                [{"name": "chain mail", "magic": 0, "worn": true}], shields too
    weapons               [{"name": "long sword", "magic": 0, "in_hand": true}]
    items                 [{"name": "torch", "count": 6}]
    gold                  gold pieces; may have a fraction (hundredths)
    spells_known          a magic-user's spell book. Clerics know every spell they can cast, so theirs is empty
    spells_prepared       one entry for each spell ready to cast; the same spell can be there twice
    look                  how the face is drawn (see the party screens); may be empty
    adventure             the adventure the character was made in
    adventures_finished   titles of adventures the character has finished
Anything else found in a record is kept and written back unchanged.
"""
import copy
import json
import random

import rules_tables as rules
import theme

FORMAT = 1
CONDITIONS = ("alive", "dead")
# Every field, and what it must be. This list is the format: only ever add to it (and give new fields a default).
FIELDS = {
    "format": int, "id": str, "name": str, "race": str, "class": str, "level": int, "experience": int,
    "abilities": dict, "exceptional_strength": int, "hit_points": int, "max_hit_points": int,
    "hit_points_by_level": list, "condition": str, "armour": list, "weapons": list, "items": list, "gold": float,
    "spells_known": list, "spells_prepared": list, "look": dict, "adventure": str, "adventures_finished": list,
}
MAX_NAME = 20


class BadCharacter(ValueError):
    """A record can't be used. problems is a list of reasons in plain words."""

    def __init__(self, problems):
        super().__init__(" ".join(problems))
        self.problems = problems


# ---------- making one ----------
def adjusted(scores, race):
    """Rolled scores after the race's changes."""
    changes = rules.RACES[race]["adjust"]
    return {a: scores[a] + changes.get(a, 0) for a in rules.ABILITIES}


def race_allowed(scores, race):
    after = adjusted(scores, race)
    return all(low <= after[a] <= high for a, (low, high) in rules.RACES[race]["limits"].items())


def classes_allowed(scores, race):
    """The classes a character of this race with these rolled scores may take (none if the race isn't allowed)."""
    if not race_allowed(scores, race):
        return []
    after = adjusted(scores, race)
    return [c for c in rules.RACES[race]["classes"]
            if all(after[a] >= least for a, least in rules.CLASSES[c]["minimum"].items())]


def create(name, race, char_class, scores, gold=None, look=None):
    """A new level 1 character from rolled scores (before the race's changes)."""
    if char_class not in classes_allowed(scores, race):
        raise BadCharacter([f"These scores don't allow a {race} {char_class}."])
    abilities = adjusted(scores, race)
    hit_points = rules.first_level_hit_points(char_class, abilities["CON"])
    return Character({
        "format": FORMAT, "id": f"{random.SystemRandom().getrandbits(64):016x}", "name": " ".join(name.split()),
        "race": race, "class": char_class, "level": 1, "experience": 0, "abilities": abilities,
        "exceptional_strength": (rules.roll("1d100") if char_class == "fighter" and abilities["STR"] == 18 else 0),
        "hit_points": hit_points, "max_hit_points": hit_points, "hit_points_by_level": [hit_points],
        "condition": "alive", "armour": [], "weapons": [], "items": [],
        "gold": float(rules.starting_gold(char_class) if gold is None else gold),
        "spells_known": [], "spells_prepared": [], "look": look or {}, "adventure": theme.TITLE,
        "adventures_finished": []})


# ---------- checking one ----------
def is_whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def problems_with(record):
    """Reasons this record can't be used, in plain words. An empty list means it is fine."""
    if not isinstance(record, dict):
        return ["This isn't a character."]
    if record.get("format") != FORMAT or not is_whole(record.get("format")):
        return [f"This character is saved in a way this game doesn't know (format {record.get('format')!r})."]
    wrong = []
    for field, kind in FIELDS.items():
        value = record.get(field)
        if field not in record:
            wrong.append(f"'{field}' is missing.")
        elif not (is_whole(value) if kind is int else is_whole(value) or isinstance(value, float) if kind is float
                  else isinstance(value, kind)):
            wrong.append(f"'{field}' is not the right kind of value.")
    if wrong:
        return wrong
    if not record["name"].strip() or len(record["name"]) > MAX_NAME or not record["name"].isprintable():
        wrong.append(f"The name must have 1 to {MAX_NAME} letters.")
    if record["race"] not in rules.RACES:
        wrong.append(f"This game has no race called {record['race']!r}.")
    if record["class"] not in rules.CLASSES:
        wrong.append(f"This game has no class called {record['class']!r}.")
    for ability in rules.ABILITIES:
        score = record["abilities"].get(ability)
        if not is_whole(score) or not 1 <= score <= 25:
            wrong.append(f"{ability} must be a number from 1 to 25.")
    if not 0 <= record["exceptional_strength"] <= 100:
        wrong.append("The exceptional strength roll must be from 0 to 100.")
    if record["level"] < 1:
        wrong.append("The level must be at least 1.")
    if record["experience"] < 0:
        wrong.append("Experience can't be below 0.")
    if not 0 <= record["gold"] < float("inf"):
        wrong.append("Gold can't be below 0.")
    gained = record["hit_points_by_level"]
    if len(gained) != record["level"] or not all(is_whole(n) and n >= 1 for n in gained):
        wrong.append("There must be one hit point number, 1 or more, for each level.")
    elif record["max_hit_points"] != sum(gained):
        wrong.append("The most hit points must be what all the levels gave together.")
    if record["hit_points"] > record["max_hit_points"]:
        wrong.append("Hit points can't be above the most the character can have.")
    if record["condition"] not in CONDITIONS:
        wrong.append("The condition must be alive or dead.")
    for field, flag in (("armour", "worn"), ("weapons", "in_hand")):
        for thing in record[field]:
            if not (isinstance(thing, dict) and isinstance(thing.get("name"), str) and is_whole(thing.get("magic"))
                    and isinstance(thing.get(flag), bool)):
                wrong.append(f"Something in '{field}' is written wrongly.")
    for thing in record["items"]:
        if not (isinstance(thing, dict) and isinstance(thing.get("name"), str) and is_whole(thing.get("count"))
                and thing["count"] >= 1):
            wrong.append("Something in 'items' is written wrongly.")
    for field in ("spells_known", "spells_prepared", "adventures_finished"):
        if not all(isinstance(name, str) for name in record[field]):
            wrong.append(f"Something in '{field}' is written wrongly.")
    return wrong


# ---------- using one ----------
class Character:
    """One adventurer. The record is in .record; the rest works things out from it and the rules tables."""

    def __init__(self, record):
        problems = problems_with(record)
        if problems:
            raise BadCharacter(problems)
        self.record = copy.deepcopy(record)

    def __getitem__(self, field):
        return self.record[field]

    def __setitem__(self, field, value):
        if field not in self.record:
            raise KeyError(field)                # a spelling mistake must not make a new field
        self.record[field] = value

    # ---------- to and from text ----------
    def to_json(self):
        problems = problems_with(self.record)
        if problems:
            raise BadCharacter(problems)         # never write a broken record over a good one
        return json.dumps(self.record, indent=2, ensure_ascii=False, allow_nan=False) + "\n"

    @classmethod
    def from_json(cls, text):
        try:
            return cls(json.loads(text))
        except (json.JSONDecodeError, RecursionError):
            raise BadCharacter(["This file is damaged or isn't a character."]) from None

    # ---------- worked out from the rules ----------
    def strength_text(self):
        strength, roll = self["abilities"]["STR"], self["exceptional_strength"]
        return f"18/{roll % 100:02d}" if strength == 18 and roll else str(strength)

    def hit_and_damage_bonus(self):
        """From strength, for fighting hand to hand."""
        return rules.strength_bonus(self["abilities"]["STR"], self["exceptional_strength"])

    def dexterity(self):
        """(missile and surprise bonus, armour class change)"""
        return rules.DEXTERITY[max(3, min(19, self["abilities"]["DEX"]))]

    def worn_armour(self):
        return next((a for a in self["armour"] if a["worn"] and a["name"] in rules.ARMOUR), None)

    def worn_shield(self):
        return next((a for a in self["armour"] if a["worn"] and a["name"] in rules.SHIELDS), None)

    def weapon_in_hand(self):
        return next((w for w in self["weapons"] if w["in_hand"]), None)

    def armour_class(self, from_behind=False):
        """Lower is better. From behind, the shield and quick feet don't help."""
        armour, shield, quick = self.worn_armour(), self.worn_shield(), self.dexterity()[1]
        result = 10
        if armour:
            result += rules.ARMOUR[armour["name"]][0] - armour["magic"]
        if shield and not from_behind:
            result += rules.SHIELDS[shield["name"]][0] - shield["magic"]
        return result + (max(0, quick) if from_behind else quick)

    def move(self):
        """Feet a turn: the slower of the race's own speed and what the armour allows."""
        armour = self.worn_armour()
        own = rules.RACES[self["race"]]["move"]
        return min(own, rules.ARMOUR[armour["name"]][3]) if armour else own

    def may_wear(self, name):
        job = rules.CLASSES[self["class"]]
        if name in rules.SHIELDS:
            return job["shield"]
        return name in rules.ARMOUR and (job["armour"] == "any" or job["armour"] != "none" and name in job["armour"])

    def may_wield(self, name):
        allowed, plain = rules.CLASSES[self["class"]]["weapons"], name.replace(" (thrown)", "")
        real = name in rules.WEAPONS or name in rules.MISSILE_WEAPONS
        return real and (allowed == "any" or plain in allowed)

    def spell_slots(self):
        """How many spells of level 1, 2, 3, 4 and 5 can be prepared."""
        return rules.spell_slots(self["class"], self["level"], self["abilities"]["WIS"])

    def castable_spells(self):
        """Names of the spells the character can prepare, in the order of the rules."""
        slots = self.spell_slots()
        return [name for name, spell in rules.SPELLS.items()
                if spell["class"] == self["class"] and slots[spell["level"] - 1] > 0
                and (self["class"] == "cleric" or name in self["spells_known"])]

    def thief_skill(self, skill):
        """Chance in percent; 0 for anyone who isn't a thief."""
        if self["class"] != "thief":
            return 0
        return rules.thief_skill(skill, self["level"], min(19, self["abilities"]["DEX"]), self["race"])

    def gain(self, experience):
        """Add experience, with what this hero gets on top. Returns how much it was."""
        got = int(experience * rules.xp_percent(self["class"], self["race"], self["abilities"]) / 100)
        self["experience"] += got
        return got

    def prepare(self, name):
        """Have a spell ready after the next night's rest. If every slot of its level is taken, the oldest choice gives
        way. Returns False if this hero can't prepare it."""
        if name not in self.castable_spells():
            return False
        level = rules.SPELLS[name]["level"]
        ready = self["spells_prepared"]
        same = [other for other in ready if rules.SPELLS[other]["level"] == level]
        if len(same) >= self.spell_slots()[level - 1]:
            ready.remove(same[0])
        ready.append(name)
        return True

    # ---------- things carried ----------
    def why_not_use(self, thing):
        """None if this hero can wear or wield something from their armour or weapons, else the reason."""
        name = thing["name"]
        if name in rules.ARMOUR or name in rules.SHIELDS:
            return None if self.may_wear(name) else f"A {self['class']} can't wear {name}."
        return None if self.may_wield(name) else f"A {self['class']} can't use a {name}."

    def use(self, thing):
        """Put armour or a shield on, or take it off; or take a weapon in hand. Returns the reason if it can't be done."""
        reason = self.why_not_use(thing)
        if reason:
            return reason
        if any(thing is weapon for weapon in self["weapons"]):
            for weapon in self["weapons"]:
                weapon["in_hand"] = weapon is thing
            return None
        kind = rules.SHIELDS if thing["name"] in rules.SHIELDS else rules.ARMOUR
        wear = not thing["worn"]
        for other in self["armour"]:             # one suit and one shield at a time
            if other["name"] in kind:
                other["worn"] = wear and other is thing
        return None

    def give_armour(self, name, worn=False, magic=0):
        if name not in rules.ARMOUR and name not in rules.SHIELDS:
            raise ValueError(f"no armour called {name}")
        if worn:
            if not self.may_wear(name):
                raise ValueError(f"a {self['class']} can't wear {name}")
            kind = rules.SHIELDS if name in rules.SHIELDS else rules.ARMOUR
            for other in self["armour"]:         # one suit and one shield at a time
                if other["name"] in kind:
                    other["worn"] = False
        self["armour"].append({"name": name, "magic": magic, "worn": worn})

    def give_weapon(self, name, in_hand=False, magic=0):
        if name not in rules.WEAPONS and name not in rules.MISSILE_WEAPONS:
            raise ValueError(f"no weapon called {name}")
        if in_hand:
            if not self.may_wield(name):
                raise ValueError(f"a {self['class']} can't use a {name}")
            for other in self["weapons"]:
                other["in_hand"] = False
        self["weapons"].append({"name": name, "magic": magic, "in_hand": in_hand})

    def give_item(self, name, count=1):
        for item in self["items"]:
            if item["name"] == name:
                item["count"] += count
                return
        self["items"].append({"name": name, "count": count})

    def take_item(self, name):
        """One less of it. Raises StopIteration if there is none."""
        item = next(item for item in self["items"] if item["name"] == name)
        item["count"] -= 1
        if not item["count"]:
            self["items"].remove(item)
