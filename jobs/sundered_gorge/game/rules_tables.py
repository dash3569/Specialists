"""Rules tables for the party role-playing game: characters, combat, spells, experience.

Levels 1 to 10: up to 6 during the main quest, the rest for the cave after it. Pure data plus a few small helper functions; this file imports
nothing from the game and draws nothing, so any file of the game can import it.

Where the numbers come from: the open game rules (Open Game Content) of the free
first-edition-style rulebook described in OGL.txt, chapters I to III: abilities, races,
classes, equipment, spells, combat and experience. Monsters are NOT taken from it; the
game makes its own monsters with the monster rules at the bottom of this file.
Anything marked "OUR RULE" is a choice made for this computer game, not from the book.

This whole file is Open Game Content under the Open Game License v1.0a (see OGL.txt).
"""
import random

# ---------------------------------------------------------------- dice

def roll(dice):
    """Roll dice written like "3d6", "1d4+1", "2d4-1", "d20" or a plain number like "5"."""
    text = str(dice).replace(" ", "").lower()
    bonus = 0
    for sign in "+-":
        if sign in text[1:]:
            head, tail = text.rsplit(sign, 1)
            text, bonus = head, int(tail) * (1 if sign == "+" else -1)
            break
    if "d" not in text:
        return int(text) + bonus
    count, sides = text.split("d")
    return sum(random.randint(1, int(sides)) for _ in range(int(count or 1))) + bonus


def percent(chance):
    """True with the given chance in percent (a d% roll of chance or less)."""
    return random.randint(1, 100) <= chance


# ---------------------------------------------------------------- ability scores
# Scores are 3d6 each, in order. OUR RULE: a die that shows less than ABILITY_LEAST_DIE is rolled again until it
# doesn't (so scores are 12 to 18), and the player may re-roll the whole set as often as they like.
ABILITY_LEAST_DIE = 4

ABILITIES = ["STR", "INT", "WIS", "DEX", "CON", "CHA"]

def roll_ability_dice():
    """The three dice kept for each ability: every 1, 2 and 3 is rolled again."""
    def die():
        while (shown := roll("1d6")) < ABILITY_LEAST_DIE:
            pass
        return shown
    return {a: [die() for _ in range(3)] for a in ABILITIES}


def roll_abilities():
    return {a: sum(dice) for a, dice in roll_ability_dice().items()}


# Strength: (to-hit bonus, damage bonus). Only fighters roll exceptional strength:
# a fighter with STR 18 rolls d% and keeps it (18/01 to 18/00); 18/00 counts as 19 below.
STRENGTH = {3: (-3, -1), 4: (-2, -1), 5: (-2, -1), 6: (-1, 0), 7: (-1, 0), 8: (0, 0), 9: (0, 0),
            10: (0, 0), 11: (0, 0), 12: (0, 0), 13: (0, 0), 14: (0, 0), 15: (0, 0), 16: (0, 1),
            17: (1, 1), 18: (1, 2), 19: (3, 6)}
EXCEPTIONAL_STRENGTH = [  # (lowest d%, highest d%, to-hit bonus, damage bonus) for 18/xx
    (1, 50, 1, 3), (51, 75, 2, 3), (76, 90, 2, 4), (91, 99, 2, 5), (100, 100, 3, 6)]


def strength_bonus(strength, percentile=0):
    """(to-hit, damage) for a strength score; percentile is the 18/xx roll (0 = none)."""
    if strength == 18 and percentile:
        for low, high, hit, dmg in EXCEPTIONAL_STRENGTH:
            if low <= percentile <= high:
                return hit, dmg
    return STRENGTH[max(3, min(19, strength))]


# Dexterity: (missile to-hit bonus, armour class adjustment). The AC adjustment is ADDED to AC,
# and lower AC is better, so -2 is good. The same number as the missile bonus is the surprise bonus.
DEXTERITY = {3: (-3, 4), 4: (-2, 3), 5: (-1, 2), 6: (0, 1), 7: (0, 0), 8: (0, 0), 9: (0, 0),
             10: (0, 0), 11: (0, 0), 12: (0, 0), 13: (0, 0), 14: (0, 0), 15: (0, -1),
             16: (1, -2), 17: (2, -3), 18: (3, -4), 19: (3, -4)}

# Constitution: hit points added (or taken) per hit die. Fighters get more at 17 and 18.
# A hit die never gives less than 1 hit point.
CONSTITUTION_HP = {3: -2, 4: -1, 5: -1, 6: -1, 7: 0, 8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 0, 14: 0,
                   15: 1, 16: 2, 17: 2, 18: 2, 19: 2}
CONSTITUTION_HP_FIGHTER = {17: 3, 18: 4, 19: 5}


def constitution_bonus(con, char_class):
    if char_class == "fighter" and con in CONSTITUTION_HP_FIGHTER:
        return CONSTITUTION_HP_FIGHTER[con]
    return CONSTITUTION_HP[max(3, min(19, con))]


# Wisdom: bonus to saving throws against mental magic (charm, hold, sleep-type spells).
WISDOM_SAVE = {3: -3, 4: -2, 5: -1, 6: -1, 7: -1, 8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 0, 14: 0,
               15: 1, 16: 2, 17: 3, 18: 4, 19: 5}

# Clerics with high wisdom get extra spells: wisdom -> extra spells of spell level 1, 2, 3, 4, 5.
# OUR RULE (usual reading): extra spells of a spell level only count once the cleric can cast that level.
CLERIC_BONUS_SPELLS = {13: [1, 0, 0, 0, 0], 14: [2, 0, 0, 0, 0], 15: [2, 1, 0, 0, 0], 16: [2, 2, 0, 0, 0],
                       17: [2, 2, 1, 0, 0], 18: [2, 2, 1, 1, 0], 19: [3, 2, 1, 1, 0]}
# Clerics with low wisdom sometimes fail to cast: chance in percent that a spell fizzles (and is used up).
CLERIC_SPELL_FAILURE = {9: 15, 10: 10, 11: 5, 12: 1}


# ---------------------------------------------------------------- races
# adjust: added to the rolled scores. limits: (lowest, highest) allowed AFTER adjusting.
# A race is only allowed if every score is inside its limits.
# OUR RULE: no race has a highest level in any class (the rulebook limits non-humans), so every
# level_limit is empty and race_level_limit() always gives 99.
# save_bonus_per_3_5_con: +1 to saves against magic (spells, wands, staves, rods) and against
# poison for every full 3.5 points of constitution (CON 14 gives +4).

RACES = {
    "human": {
        "adjust": {}, "limits": {}, "classes": ["fighter", "cleric", "magic-user", "thief"],
        "move": 120, "infravision": 0, "level_limit": {},
        "xp_bonus_percent": 10,      # OUR RULE: humans learn fast (other races have no such entry: use 0)
        "notes": "Learns fast: 10% extra experience."},
    "dwarf": {
        "adjust": {"CON": 1, "CHA": -1},
        "limits": {"STR": (8, 18), "DEX": (3, 17), "CON": (12, 19), "INT": (3, 18), "WIS": (3, 18), "CHA": (3, 16)},
        "classes": ["fighter", "cleric", "thief"], "move": 90, "infravision": 60,
        "level_limit": {},
        "save_bonus_per_3_5_con": True,
        "to_hit_bonus_vs": {"goblin-kind": 1},      # goblins, hobgoblins, orcs and their like
        "attacked_penalty_from": {"giant-kind": -4},  # giants, ogres, trolls and their like hit dwarfs at -4
        "notes": "Sees in the dark 60 ft. Notices traps in stonework 50% of the time when looking."},
    "elf": {
        "adjust": {"DEX": 1, "CON": -1},
        "limits": {"STR": (3, 18), "DEX": (7, 19), "CON": (8, 17), "INT": (8, 18), "WIS": (3, 18), "CHA": (8, 18)},
        "classes": ["fighter", "cleric", "magic-user", "thief"], "move": 120, "infravision": 60,
        "level_limit": {},
        "resist_sleep_charm": 90,                    # percent chance to shrug off sleep and charm magic
        "weapon_to_hit": {"bow": 1, "long sword": 1, "short sword": 1},
        "notes": "Sees in the dark 60 ft. Finds secret doors 2 in 6 when searching (1 in 6 just passing)."},
    "halfling": {
        "adjust": {"STR": -1, "DEX": 1},
        "limits": {"STR": (6, 17), "DEX": (8, 19), "CON": (10, 18), "INT": (6, 18), "WIS": (3, 17), "CHA": (3, 18)},
        "classes": ["fighter", "thief"], "move": 90, "infravision": 60,
        "level_limit": {},
        "save_bonus_per_3_5_con": True,
        "weapon_to_hit": {"bow": 3, "sling": 3},
        "notes": "Sees in the dark 60 ft. Excellent shots with bows and slings."},
}


def race_level_limit(race, char_class, strength=0, intelligence=0):
    """Highest level the race may reach in the class (99 = no limit)."""
    limit = RACES[race]["level_limit"].get(char_class, 99)
    if isinstance(limit, dict):
        score = intelligence if char_class == "magic-user" else strength
        return next(v for k, v in sorted(limit.items(), reverse=True) if score >= k)
    return limit


def magic_save_bonus(race, con):
    return int(con / 3.5) if RACES[race].get("save_bonus_per_3_5_con") else 0


# ---------------------------------------------------------------- classes

CLASSES = {
    "fighter": {
        "hit_die": 10, "minimum": {"STR": 9, "DEX": 6, "CON": 7, "WIS": 6, "CHA": 6},
        "prime": "STR", "armour": "any", "shield": True,
        "weapons": "any",
        "start_gold": "3d6+2", "start_gold_times": 10,
        "notes": "Against creatures of less than 1 hit die, attacks once per level each round."},
    "cleric": {
        "hit_die": 8, "minimum": {"STR": 6, "CON": 6, "INT": 6, "WIS": 9, "CHA": 6},
        "prime": "WIS", "armour": "any", "shield": True,
        "weapons": ["club", "flail", "war hammer", "mace", "staff"],   # blunt weapons only
        "start_gold": "3d6", "start_gold_times": 10,
        "notes": "Casts cleric spells; turns undead."},
    "magic-user": {
        "hit_die": 4, "minimum": {"STR": 3, "DEX": 6, "CON": 6, "INT": 9, "WIS": 6, "CHA": 6},
        "prime": "INT", "armour": "none", "shield": False,
        "weapons": ["dagger", "dart", "staff"],
        "start_gold": "2d4", "start_gold_times": 10,
        "notes": "Casts magic-user spells; may wear no armour at all."},
    "thief": {
        "hit_die": 6, "minimum": {"STR": 6, "DEX": 9, "CON": 6, "INT": 6, "CHA": 6},
        "prime": "DEX", "armour": ["leather", "studded leather"], "shield": False,
        "weapons": ["club", "dagger", "dart", "sling", "short sword", "long sword", "broad sword", "scimitar"],
        "start_gold": "2d6", "start_gold_times": 10,
        "notes": "Thief skills; backstab."},
}
# OUR RULE: every character is skilled with every weapon its class may use (no proficiency slots).
# OUR RULE: a prime score (STR for fighters, WIS clerics, INT magic-users, DEX thieves) of 16 or more
#           gives +10% experience points. A human's own 10% (see RACES) is added to it: 20% in all.

MAX_LEVEL = 6            # during the main quest
TOP_LEVEL = 10           # after it. OUR RULE: the tables stop here, and so do the levels

# Experience points needed to BE each level (index 0 = level 1).
XP_FOR_LEVEL = {
    "fighter":    [0, 1900, 4250, 7750, 16000, 35000, 75000, 125000, 250000, 500000],
    "cleric":     [0, 1550, 2900, 6000, 13250, 27000, 55000, 110000, 220000, 450000],
    "magic-user": [0, 2400, 4800, 10250, 22000, 40000, 60000, 80000, 140000, 250000],
    "thief":      [0, 1250, 2500, 5000, 10000, 20000, 40000, 70000, 110000, 160000],
}


def level_for_xp(char_class, xp):
    return max(i + 1 for i, need in enumerate(XP_FOR_LEVEL[char_class]) if xp >= need)


# From the level after this one on, a class gets no more hit dice, only this many hit points a level.
LAST_HIT_DIE = {"fighter": (9, 3), "cleric": (9, 2)}


def hit_points_for_new_level(char_class, con, level=2):
    """Roll one hit die plus the constitution bonus, at least 1. level: the new one.
    OUR RULE: at level 1 a character gets the hit die's full value plus the bonus instead of rolling,
    and FIRST_LEVEL_EXTRA on top."""
    last, flat = LAST_HIT_DIE.get(char_class, (TOP_LEVEL, 0))
    if level > last:
        return flat
    return max(1, roll(f"1d{CLASSES[char_class]['hit_die']}") + constitution_bonus(con, char_class))


# OUR RULE: everybody starts with this many hit points on top, so one unlucky blow hurts less (the owner's choice).
FIRST_LEVEL_EXTRA = 3


def first_level_hit_points(char_class, con):
    return max(1, CLASSES[char_class]["hit_die"] + constitution_bonus(con, char_class)) + FIRST_LEVEL_EXTRA


def starting_gold(char_class):
    c = CLASSES[char_class]
    return roll(c["start_gold"]) * c["start_gold_times"]


# Spells a caster can prepare per day: SPELL_SLOTS[class][level - 1] = [spell level 1, 2, 3, 4, 5]
SPELL_SLOTS = {
    "cleric":     [[1, 0, 0, 0, 0], [2, 0, 0, 0, 0], [2, 1, 0, 0, 0], [3, 2, 0, 0, 0], [3, 3, 1, 0, 0], [3, 3, 2, 0, 0],
                   [3, 3, 2, 1, 0], [3, 3, 3, 2, 0], [4, 4, 3, 2, 1], [4, 4, 3, 3, 2]],
    "magic-user": [[1, 0, 0, 0, 0], [2, 0, 0, 0, 0], [2, 1, 0, 0, 0], [3, 2, 0, 0, 0], [4, 2, 1, 0, 0], [4, 3, 2, 0, 0],
                   [4, 3, 2, 1, 0], [4, 3, 3, 2, 0], [4, 4, 3, 2, 1], [4, 4, 3, 2, 2]],
}


def spell_slots(char_class, level, wisdom=0):
    if char_class not in SPELL_SLOTS:
        return [0] * 5
    slots = list(SPELL_SLOTS[char_class][min(level, TOP_LEVEL) - 1])
    if char_class == "cleric":
        extra = CLERIC_BONUS_SPELLS.get(min(wisdom, 19), [0] * 5)
        slots = [s + (e if s > 0 else 0) for s, e in zip(slots, extra)]
    return slots


# ---------------------------------------------------------------- armour class and gear
# Armour class starts at 10 (no armour). Lower is better. AC = 10 + armour + shield + DEX adjustment.

ARMOUR = {  # name: (AC change, cost in gold, weight in lb, fastest move in ft)
    "leather": (-2, 5, 15, 120), "padded": (-2, 4, 10, 90), "studded leather": (-3, 15, 20, 90),
    "ring mail": (-3, 30, 35, 90), "scale mail": (-4, 45, 40, 60), "chain mail": (-5, 75, 30, 90),
    "banded mail": (-6, 90, 35, 90), "splint mail": (-6, 80, 40, 60), "plate mail": (-7, 400, 45, 60),
}
SHIELDS = {"small shield": (-1, 10, 5), "medium shield": (-1, 12, 8), "large shield": (-1, 15, 10)}

WEAPONS = {  # name: (damage vs man-sized or smaller, damage vs larger, cost in gold, weight)
    "battle axe": ("1d8", "1d8", 5, 7), "hand axe": ("1d6", "1d4", 1, 5), "club": ("1d4", "1d3", 0.02, 3),
    "dagger": ("1d4", "1d3", 2, 1), "dart": ("1d3", "1d2", 0.2, 0.5), "flail": ("1d6+1", "2d4", 3, 10),
    "war hammer": ("1d4+1", "1d4", 1, 5), "mace": ("1d6+1", "1d6", 10, 10), "morning star": ("2d4", "1d6+1", 5, 12),
    "spear": ("1d6", "1d8", 1, 5), "staff": ("1d6", "1d6", 0, 5), "halberd": ("1d10", "2d6", 9, 18),
    "short sword": ("1d6", "1d8", 8, 3), "long sword": ("1d8", "1d12", 15, 7), "broad sword": ("2d4", "1d6+1", 10, 8),
    "scimitar": ("1d8", "1d8", 15, 5), "two-handed sword": ("1d10", "3d6", 30, 25),
}
MISSILE_WEAPONS = {  # name: (damage small/medium, damage large, shots per round, range step in ft, cost, weight)
    # Each full range step beyond the first gives -2 to hit. Bows need arrows (2 gp a dozen).
    "short bow": ("1d6", "1d6", 2, 50, 15, 8), "long bow": ("1d6", "1d6", 2, 70, 60, 12),
    "light crossbow": ("1d4+1", "1d4+1", 1, 60, 12, 4), "sling": ("1d4+1", "1d6+1", 1, 35, 0.5, 0.5),
    "dagger (thrown)": ("1d4", "1d4", 2, 10, 2, 1), "dart (thrown)": ("1d3", "1d2", 3, 15, 0.2, 0.5),
    "spear (thrown)": ("1d6", "1d8", 1, 15, 1, 5), "hand axe (thrown)": ("1d6", "1d4", 1, 10, 1, 5),
}
# Strength damage bonus counts for thrown weapons but not for bows, crossbows or slings.


# ---------------------------------------------------------------- hitting (attack tables)
# To attack, roll d20. Hit if the roll is at least to_hit_needed(...) after adding bonuses.
# The tables in the rulebook work like this: each class and level has a number T;
# the roll needed against armour class AC is T - AC, except that 20 is needed for a band of
# six steps before the numbers go above 20 (a natural 20 is not automatic past that).

TO_HIT_T = {
    "fighter":    {0: 21, 1: 20, 2: 19, 3: 18, 4: 17, 5: 16, 6: 15, 7: 14, 8: 13, 9: 12, 10: 11, 11: 10, 12: 9},
    "cleric":     {1: 20, 2: 20, 3: 20, 4: 18, 5: 18, 6: 18, 7: 16, 8: 16, 9: 16, 10: 14},
    "magic-user": {1: 21, 2: 21, 3: 21, 4: 21, 5: 21, 6: 19, 7: 19, 8: 19, 9: 19, 10: 19},
    "thief":      {1: 21, 2: 21, 3: 21, 4: 21, 5: 19, 6: 19, 7: 19, 8: 19, 9: 16, 10: 16},
}


def to_hit_needed(char_class, level, armour_class):
    """The d20 roll needed (before bonuses) to hit this armour class. Monsters use "fighter" with
    their equivalent level from monster_attack_level()."""
    raw = TO_HIT_T[char_class][max(min(TO_HIT_T[char_class]), min(level, max(TO_HIT_T[char_class])))] - armour_class
    if raw <= 20:
        return raw
    return 20 if raw <= 25 else raw - 5


# Bonuses to the attack roll (added to the d20):
ATTACK_MODIFIERS = {
    "rear attack": 2,          # also ignores the target's shield and DEX bonus
    "target prone": 4,         # also ignores shield and DEX bonus
    "target stunned": 4,       # also ignores shield and DEX bonus
    "target invisible": -4,
    "backstab": 4,             # thief, from behind, target unaware OR (OUR RULE) busy fighting another character
}
# A sleeping (magic sleep) or held target is hit automatically and takes full damage
# (OUR RULE: in this game one such blow kills it outright if it has 4 hit dice or less).
BACKSTAB_DAMAGE_TIMES = {1: 2, 2: 2, 3: 2, 4: 2, 5: 3, 6: 3, 7: 3, 8: 3, 9: 4, 10: 4}   # weapon dice only, not bonuses


# ---------------------------------------------------------------- saving throws
# Roll d20; the save succeeds on this number or more (after bonuses).
# Kinds: "wand" (rods, staves, wands), "breath", "death" (death magic, paralysis, poison),
#        "petrify" (turning to stone, shape changing), "spell" (any other magic)
SAVE_KINDS = ["wand", "breath", "death", "petrify", "spell"]
SAVES = {  # class: list of (highest level of the band, [wand, breath, death, petrify, spell])
    "fighter":    [(0, [18, 20, 16, 17, 19]), (2, [16, 17, 14, 15, 17]), (4, [15, 16, 13, 14, 16]),
                   (6, [13, 13, 11, 12, 14]), (8, [12, 12, 10, 11, 13]), (10, [10, 9, 8, 9, 11]), (12, [9, 8, 7, 8, 10])],
    "cleric":     [(3, [14, 16, 10, 13, 15]), (6, [13, 15, 9, 12, 14]), (9, [11, 13, 7, 10, 12]),
                   (12, [10, 12, 6, 9, 11])],
    "magic-user": [(5, [11, 15, 14, 13, 12]), (10, [9, 13, 13, 11, 10])],
    "thief":      [(4, [14, 16, 13, 12, 15]), (8, [12, 15, 12, 11, 13]), (12, [10, 14, 11, 10, 11])],
}


def save_needed(char_class, level, kind):
    for top, numbers in SAVES[char_class]:
        if level <= top:
            return numbers[SAVE_KINDS.index(kind)]
    return SAVES[char_class][-1][1][SAVE_KINDS.index(kind)]


# ---------------------------------------------------------------- thieves
THIEF_SKILLS = ["climb walls", "find traps", "hear noise", "hide in shadows", "move quietly",
                "open locks", "pick pockets"]
THIEF_SKILL_BY_LEVEL = {  # percent
    1: [80, 25, 10, 20, 20, 30, 35], 2: [82, 29, 13, 25, 25, 34, 39], 3: [84, 33, 16, 30, 30, 38, 43],
    4: [86, 37, 19, 35, 35, 42, 47], 5: [88, 41, 22, 40, 40, 46, 51], 6: [90, 45, 25, 45, 45, 50, 55],
    7: [91, 49, 28, 50, 50, 54, 59], 8: [92, 53, 31, 55, 55, 58, 63], 9: [93, 57, 34, 60, 60, 62, 67],
    10: [94, 61, 37, 65, 65, 66, 71]}
THIEF_DEX_ADJUST = {  # DEX: changes in the same order (climb, traps, hear, hide, quiet, locks, pockets)
    9: [0, -15, 0, -10, -20, -10, -15], 10: [0, -10, 0, -5, -15, -5, -10], 11: [0, -5, 0, 0, -10, 0, -5],
    12: [0, 0, 0, 0, -5, 0, 0], 16: [0, 0, 0, 0, 0, 5, 0], 17: [0, 5, 0, 5, 5, 10, 0],
    18: [0, 10, 0, 10, 10, 15, 5], 19: [0, 15, 0, 15, 15, 20, 15]}
THIEF_RACE_ADJUST = {
    "human": [5, 0, 0, 0, 0, 5, 0], "dwarf": [-10, 15, 0, 0, -5, 15, 0],
    "elf": [-5, 5, 5, 10, 5, -5, 5], "halfling": [-15, 0, 5, 15, 15, 0, 5]}


def thief_skill(skill, level, dex, race):
    i = THIEF_SKILLS.index(skill)
    value = (THIEF_SKILL_BY_LEVEL[min(level, TOP_LEVEL)][i] + THIEF_DEX_ADJUST.get(dex, [0] * 7)[i]
             + THIEF_RACE_ADJUST[race][i])
    return max(1, min(99, value))


# ---------------------------------------------------------------- turning undead (clerics)
# Undead come in types 1 (weakest) to 8. Roll d20 against the number: success sends 2d6 of
# them fleeing for 3d4 rounds. "T" = turned with no roll. "D" = destroyed with no roll (1d6+6 of
# them). None = cannot be turned at this level. A failed attempt can't be repeated this battle.
TURN_UNDEAD = {  # cleric level: [type 1, 2, 3, 4, 5, 6, 7, 8]
    1: [10, 13, 16, 19, 20, None, None, None], 2: [7, 10, 13, 16, 19, 20, None, None], 3: [4, 7, 10, 13, 16, 19, 20, None],
    4: ["T", "T", 4, 7, 10, 13, 16, 19], 5: ["T", "T", "T", 4, 7, 10, 13, 16], 6: ["D", "D", "T", "T", 4, 7, 10, 13],
    7: ["D", "D", "D", "T", "T", 4, 7, 10], 8: ["D", "D", "D", "D", "T", "T", 4, 7], 9: ["D"] * 6 + ["T", 4]}


# ---------------------------------------------------------------- the battle round
# 1. Surprise, once at the start: each side rolls d6; 1 = surprised for 1 segment, 2 = for 2.
#    OUR RULE: a side that is surprised loses its first round instead (simpler on a grid).
# 2. Each round, casters choose their spell BEFORE initiative.
# 3. Initiative: each SIDE rolls d6, higher side acts first; on a tie both sides act at once
#    (damage still happens even if the attacker dies in the same moment).
# 4. A caster who takes damage before the spell goes off loses the spell (it is used up).
# 5. Fighters attack once a round at levels 1-6, but against creatures of less than 1 full hit die
#    they get one attack per level each round. From FIGHTER_EXTRA_FROM on they strike three times in two rounds with a hand
#    weapon. OUR RULE: that is twice in the first round, the third and so on.
# Hit points: at 0 a character falls unconscious and loses 1 hit point a round (bleeding) until
# someone tends them (OUR RULE: an ally spends their action next to them) or they reach -10 and die.
# Any new wound while unconscious kills. Resting heals 1 hit point a day; four weeks of rest heals fully.
# OUR RULE: grid combat uses 10 ft squares; a character moves (move rate / 30) squares a round
# (120 -> 4 squares, 90 -> 3, 60 -> 2) and may move and then attack an enemy next to them.
SQUARE_FT = 10
FIGHTER_EXTRA_FROM = 7
MOVE_FT_PER_SQUARE = 30
# OUR RULE: where the roof is low (the Gnawer warrens), tall people fight badly: this is added to their to-hit rolls.
TALL_RACES = ("human", "elf")
LOW_ROOF_TO_HIT = -1
# OUR RULE: whoever steps away from an enemy next to them turns their back: that enemy gets a free swing from behind
# (ATTACK_MODIFIERS "rear attack"). Each fighter gets one free swing a round, and needs a hand weapon for it.
# OUR RULE: nobody can shoot or throw while an enemy is next to them.
# OUR RULE (hold the line): a monster that comes next to a fighter with a hand weapon goes no further that round, unless it
# is running away.
# OUR RULE (retreat): heroes run for the way they came in. Once everybody on their feet is out the fight is over, and they
# have dragged the fallen along.
# ---------------------------------------------------------------- exploring a lair
# Every third turn of exploring, 1d6: on a 1 something turns up. Noise (a fight, forcing a door) calls for an extra roll.
STEPS_PER_TURN = 10      # OUR RULE: this many squares walked are one turn
WANDER_EVERY_TURNS = 3
WANDER_DIE, WANDER_UP_TO = "1d6", 1
# OUR RULE: hiding from wanderers works this often (percent), and talking this often, changed by the speaker's Charisma.
HIDE_CHANCE = 50
TALK_CHANCE = 40
REACTION = {3: -25, 4: -20, 5: -15, 6: -10, 7: -5, 13: 5, 14: 10, 15: 15, 16: 25, 17: 30, 18: 35, 19: 40}
# OUR RULE: forcing a jammed door. The strongest hero rolls 1d6 and needs this or less. Anybody may try again and again.
DOOR_DIE = "1d6"
FORCE_DOOR = ((3, 1), (8, 2), (16, 3), (19, 5))      # (strength from, highest roll that does it)
FORCE_DOOR_EXCEPTIONAL = ((51, 4), (100, 5))         # for 18/xx

# OUR RULE: searching a room, or the tunnel beside the party, for secret doors. The best searcher rolls SEARCH_DIE and needs
# this or less. Every search, and every try at a lock that fails, takes time: roll for wanderers, as for noise.
SEARCH_DIE = "1d6"
# OUR RULE: a thief alone in the dark is quieter than one in a fight: this is added to "move quietly" for scouting ahead.
SCOUT_BONUS = 40
SEARCH_UP_TO, SEARCH_UP_TO_ELF, SEARCH_UP_TO_THIEF = 1, 2, 3
# OUR RULES: the blind wyrm of the Coiled Dark hunts by sound. It has heard 0 to WYRM_COMES; at the top it finds the party. These
# are chances in 100 that a step is heard, and what other things add. Creeping takes twice as long (for the wanderers' dice), and
# every WYRM_CALMS quiet steps it forgets a little. Below WYRM_ASLEEP it is asleep in its coils, and can be surprised there.
WYRM_COMES, WYRM_ASLEEP, WYRM_CALMS = 8, 4, 6
WYRM_HEARS_STEP, WYRM_HEARS_CREEPING, WYRM_HEARS_THIEF = 40, 12, 5      # the last: creeping behind a thief
WYRM_HEARS_NOISE = 2
WYRM_WARNS = 50                  # how often a wanderer's die gives only the sound of the wyrm, moving closer
WYRM_FOOLED_STEPS = 25           # a magic-user throws a noise far away, for the price of a spell: it hears nothing for so long
# OUR RULE: a healing potion gives this many hit points back.
POTION_HEALS = "1d8+1"
# ---------------------------------------------------------------- the shops of Thornwatch (OUR RULES, all of them)
# Armour and weapons cost what their tables say. The smith buys at this part of the price, and never magic.
SELL_PART = 1 / 2
HEALING_COST_PER_POINT = 1       # gold, at the chapel. Bringing back the dead is free
STORE = {"healing potion": 40, "flask of oil": 6, "torch": 0.1, "rope": 1, "rations": 0.5}
STORE_NOTES = {
    "healing potion": "Gives 2 to 9 hit points back. Anybody can drink it, in a fight too (D).",
    "flask of oil": "Burns. Throw it in a fight (O): 1 to 6 damage where it lands, and 1 to enemies beside that.",
    "torch": "Your torches don't burn down, so you won't need more for now.",
    "rope": "Helps everybody to edge past a trap. One is enough.",
    "rations": "For a night outside: one for each hero, and spells come back as in a bed.",
}
# ---------------------------------------------------------------- the wilds (OUR RULES, all of them)
# The party leaves at GATE_OPENS o'clock. The gate shuts at dark; then the guards want a bribe, or the party sleeps outside.
GATE_OPENS, GATE_SHUTS, GATE_BRIBE = 7, 20, 10
STEPS_PER_HOUR = 60              # in a lair: one square a minute
# Each leg of a journey rolls ROAD_DIE: up to this, somebody turns up. So does a night outside.
ROAD_DIE, ROAD_UP_TO, ROAD_UP_TO_DARK, CAMP_UP_TO = "1d6", 1, 2, 2
TOLL, SNEAK_BONUS = 8, 25        # the gang at the ford: gold for a day, and what is added to "move quietly" (twice in the dark)
GUIDE_PRICE, MIRE_POTION, MIRE_SCROLL = 40, 28, 220      # what the elder of the Mire-folk asks, in gold
VENOM_FOR = "1d4"                # rounds that a spider's bite stops somebody who doesn't save (kind "death")

# ---------------------------------------------------------------- the traitor and the ending (OUR RULES)
CAUGHT_FINE, WRONG_FINE = 25, 100        # gold: for a thief caught in somebody's room, and for accusing the wrong one
TRAITOR_REWARD, HERO_REWARD = 150, 1000  # gold for each hero: for exposing the traitor, and at the very end

# ---------------------------------------------------------------- talents and clans (OUR RULES)
LISTEN_BONUS, LISTEN_STEPS = 45, 10      # added to "hear noise" at a door, when there is time; it takes as long as so many squares
POCKET_BONUS, POCKET_GOLD = 20, "3d10"   # added to "pick pockets" of people who suspect nothing
TRUCE_PAY, MILLER_PAYS = 200, 150        # gold: from the Grenn for peace, and from the Tusks' hostage

# ---------------------------------------------------------------- the rolled cave (OUR RULES; rolled_cave.py has the tables)
# How much trouble lives in one room of a cave for a party of this level, in points of rolled_cave.COST. Measured with tests/cave_balance.py.
CAVE_POINTS = {6: 36, 7: 52, 8: 84, 9: 120, 10: 160}
CAVE_DEEPER = .1                 # more for each floor further down
CAVE_MASTER = 2.1                # the master's room, next to the others

# ---------------------------------------------------------------- traps (OUR RULES; the thief's skill is from the book)
TRAP_BONUS = 25                  # added to "find traps" for noticing one, and for disarming it: they are old and wet
TRAP_SLIP = 40                   # who misses the disarming roll by more than this sets it off
TRAP_SAVE = "wand"               # whoever saves takes half
TRAP_ON_MONSTERS = 2             # they don't see it coming: the damage counts so many times
# The Lantern-Keeper casts "hold person" as a cleric does (the same saves), but for fewer rounds than the book, and only so often.
# Wounding the Keeper first stops it for that round, as with any caster.
KEEPER_SPELLS, KEEPER_HOLDS = 3, "1d3+1"
BREATH_LONG = 5                  # fight squares: how far a wyrm's fire goes. Kind "breath" saves for half
ROPE_BONUS = 4                   # on the d20 for edging past, which needs the clumsiest hero's Dexterity or less

# A burning flask always lands where it is thrown. range: fight squares.
OIL = {"range": (4, 0), "reach": 1, "damage": "1d6", "splash": 1}


def search_up_to(char_class, race):
    return max(SEARCH_UP_TO, SEARCH_UP_TO_ELF if race == "elf" else 0, SEARCH_UP_TO_THIEF if char_class == "thief" else 0)


def talk_chance(charisma):
    return TALK_CHANCE + REACTION.get(max(3, min(19, charisma)), 0)


def force_door_up_to(strength, percentile=0):
    """The highest roll of DOOR_DIE that forces a jammed door."""
    best = max([most for least, most in FORCE_DOOR if strength >= least], default=1)
    if strength == 18:
        best = max([best] + [most for least, most in FORCE_DOOR_EXCEPTIONAL if percentile >= least])
    return best


SIDE_DIE = "d6"
SURPRISED_UP_TO = 2
ATTACK_DIE = "d20"
RANGE_PENALTY = -2
BLEED_PER_ROUND = 1
LEAST_DAMAGE = 1         # OUR RULE: a hit always does at least this much, however weak the attacker
FULL_HIT_DIE = (1, 0)  # (hit dice, extra points)
DEATH_AT = -10


# ---------------------------------------------------------------- experience
# Experience comes from defeated monsters and from treasure: 1 xp per gold piece of treasure
# carried back to town. OUR RULE: experience is shared equally by the whole
# party, including characters who died on the trip.
# OUR RULE: experience always keeps counting (nothing is lost, even past level 6, so characters carried
# into a later expansion can catch up). Levelling up is free: rest in town with enough
# experience and the character goes up, one level per rest, and never above MAX_LEVEL until the main quest is done.
TRAINING_COST_PER_LEVEL = 0
XP_PER_GOLD = 1
FLED_XP = 1 / 2          # OUR RULE: a monster that ran away gives this part of its experience
FEUD_TRUST = 20          # OUR RULE: added to the talking chance when the Grenn, once they have paid the party, hear a lie
CARRIED_HOME_KEEPS = 1 / 2   # OUR RULE: when the whole party falls, this part of the trip's treasure is left
HEALED_PER_DAY = 1       # by resting; a cleric's spells come on top


def xp_percent(char_class, race, abilities):
    """What a character gets of every experience point: 100, or more for a high prime score and for humans."""
    prime = CLASSES[char_class]["prime"]
    return 100 + (10 if abilities[prime] >= 16 else 0) + RACES[race].get("xp_bonus_percent", 0)


def lair_reward(char_class, level):
    """OUR RULE: beating a lair's master teaches each character as much as their class needs to get from the level
    before this one to this one. It is given once for each lair, to all four, with nothing added."""
    return XP_FOR_LEVEL[char_class][level - 1] - XP_FOR_LEVEL[char_class][level - 2]


# ---------------------------------------------------------------- monsters (the game makes its own)
# A monster has hit dice (HD) written like 1, 2+1 or 1-1 (whole d8s plus or minus a few points).
# It attacks and saves as a fighter of its "equivalent level":
#   less than 1-1 HD: level 0;  exactly 1-1: level 1;  1 HD: level 2;  1+1 to 2: level 3;
#   2+1 to 3: level 4;  3+1 to 4: level 5; ... and so on (one more each hit die).

def monster_attack_level(hit_dice, plus=0):
    """hit_dice is the number of d8s, plus the extra points (negative for 1-1)."""
    if hit_dice < 1 or (hit_dice == 1 and plus < -1):
        return 0
    if hit_dice == 1 and plus <= 0:
        return 1 if plus == -1 else 2
    return hit_dice + (2 if plus > 0 else 1)


def monster_xp_band(hit_dice, plus=0):
    """Experience uses its own bands: less than 1-1 -> 0; 1-1 to 1 -> 1; 1+1 to 2 -> 2; 2+1 to 3 -> 3; ..."""
    if hit_dice < 1 or (hit_dice == 1 and plus < -1):
        return 0
    return hit_dice + (1 if plus > 0 else 0)


def monster_hit_points(hit_dice, plus=0):
    return max(1, roll(f"{max(1, hit_dice)}d8") + plus)


# OUR RULE: in an Easy game monsters have this part of their hit points, and this is added to their to-hit rolls.
EASY_HEALTH = 3 / 4
EASY_TO_HIT = -2


# Experience for defeating a monster: base + per hit point, plus a bonus for each special ability
# (casts spells, poison, paralysis, needs magic weapons, three or more attacks) and for each
# exceptional ability (breath weapon, very strong spells, gaze that petrifies, very low AC).
MONSTER_XP = [  # (band from monster_xp_band, base, per hit point, each special, each exceptional)
    (0, 5, 1, 3, 25), (1, 10, 1, 5, 35), (2, 30, 1, 10, 50), (3, 50, 2, 15, 60), (4, 75, 3, 30, 70),
    (5, 110, 4, 45, 80), (6, 160, 6, 70, 120), (7, 225, 8, 120, 200), (8, 350, 10, 200, 300),
    (9, 600, 12, 300, 400)]


def monster_xp(hit_dice, plus, hit_points, specials=0, exceptionals=0):
    band = min(len(MONSTER_XP) - 1, monster_xp_band(hit_dice, plus))
    _, base, per_hp, special, exceptional = MONSTER_XP[band]
    return base + per_hp * hit_points + special * specials + exceptional * exceptionals

# OUR RULE (morale): a monster group checks morale when half of it is down, and a single monster
# when it is below a quarter of its hit points: roll d20; on 1-6 (1-3 for brave or mindless
# monsters, never for undead) it flees. Fleeing monsters can be attacked from the rear. Monsters with no way out fight on.
# Gnawers, rats, guards and the chief all use the ordinary number (the owner's choice).
MORALE_DIE = "d20"
MORALE_FLEES_UP_TO = 6
MORALE_HURT_BELOW = 1 / 4


# ---------------------------------------------------------------- spells
# Written in our own words, for a game on 10 ft squares. "rounds" are battle rounds.
# range and area are in squares. save: None, "negates" (save and nothing happens),
# "half" (save for half damage). Save kind is "spell" unless the spell says otherwise.
# A caster prepares spells after a night's rest, one per slot; casting uses it up.

SPELLS = {
    # ---- cleric, level 1
    "cure light wounds": {"class": "cleric", "level": 1, "range": 1, "target": "one ally (touch)",
        "save": None, "effect": "Heals 1d8 hit points (never above the maximum). Does nothing to undead."},
    "bless": {"class": "cleric", "level": 1, "range": 6, "area": "allies in a 5x5 square area not yet in melee",
        "duration": 6, "save": None, "effect": "Allies get +1 to hit."},
    "protection from evil": {"class": "cleric", "level": 1, "range": 1, "target": "one ally (touch)",
        "duration": "3 per caster level", "save": None,
        "effect": "Evil creatures get -2 to hit the protected ally; the ally gets +2 on saves against them."},
    # ---- cleric, level 2
    "chant": {"class": "cleric", "level": 2, "range": 0, "area": "allies and enemies within 3 squares",
        "duration": "while the cleric keeps chanting (no other action, no moving)", "save": None,
        "effect": "Allies +1 to hit, damage and saves; enemies -1. Ends if the cleric is hurt."},
    "hold person": {"class": "cleric", "level": 2, "range": 6, "target": "1 to 3 human-sized people (not animals or monsters)",
        "duration": "4 + 1 per caster level", "save": "negates",
        "effect": "Targets cannot move or act. Save at -2 if only one target, -1 each if two."},
    # ---- cleric, level 3
    "prayer": {"class": "cleric", "level": 3, "range": 0, "area": "allies and enemies within 6 squares",
        "duration": "1 per caster level", "save": None,
        "effect": "Like chant (+1 / -1 to hit, damage and saves), but the cleric may move and act normally."},
    "dispel magic": {"class": "cleric", "level": 3, "range": 6, "area": "3 square radius",
        "save": None, "effect": "Each spell effect in the area ends on a 50% chance, +5% per level the "
        "caster is above the one who cast it, -2% per level below. Spells being cast there are lost."},
    # ---- magic-user, level 1
    "magic missile": {"class": "magic-user", "level": 1, "range": "6 + 1 per caster level", "target": "enemies of the caster's choice",
        "save": None, "effect": "1 missile at level 1, 2 at level 3, 3 at level 5; each always hits for "
        "1d4+1 damage. Blocked completely by a shield spell."},
    "sleep": {"class": "magic-user", "level": 1, "range": "3 + 1 per caster level", "area": "radius 1.5 squares (a 3x3 block)",
        "duration": "5 per caster level", "save": None,
        "effect": "Weakest creatures fall asleep first: up to 4d4 creatures of 1 HD or less, 2d4 of 1+ to 2 HD, "
        "1d4 of 2+ to 3 HD, 1d2 of 3+ to 4 HD, 0 or 1 of 4+1 to 4+4; nothing bigger. Sleepers are hit "
        "automatically. Elves resist 90% of the time. Undead never sleep."},
    "shield": {"class": "magic-user", "level": 1, "range": 0, "target": "the caster", "duration": "5 per caster level",
        "save": None, "effect": "Stops magic missiles. The caster's AC becomes 2 against thrown weapons, 3 against "
        "arrows and bolts, 4 against everything else (if better than normal). +1 to saves."},
    "burning hands": {"class": "magic-user", "level": 1, "range": 0, "area": "the 3 squares in front of the caster",
        "save": None, "effect": "1 damage per caster level to each creature there."},
    # ---- magic-user, level 2
    "invisibility": {"class": "magic-user", "level": 2, "range": 1, "target": "one willing creature (touch)",
        "duration": "until the creature attacks", "save": None,
        "effect": "Cannot be seen; attacks against it are at -4 and it can't be singled out from afar."},
    "web": {"class": "magic-user", "level": 2, "range": "half a square per caster level", "area": "a 2x2 block of squares",
        "duration": "20 per caster level", "save": "special",
        "effect": "Creatures there save (kind 'spell') at -2: fail = stuck and helpless until freed; "
        "succeed = can move out at 1 square a round. The web blocks the squares."},
    "mirror image": {"class": "magic-user", "level": 2, "range": 0, "target": "the caster", "duration": "2 per caster level",
        "save": None, "effect": "1d4 copies of the caster appear. Each attack picks at random among caster "
        "and copies; a copy that is hit vanishes."},
    "stinking cloud": {"class": "magic-user", "level": 2, "range": 3, "area": "radius 2 squares",
        "duration": "1 per caster level", "save": "negates (kind 'death')",
        "effect": "Fail: helpless with sickness for 1d4+1 rounds. Even those who save can only leave the cloud."},
    # ---- magic-user, level 3
    "fireball": {"class": "magic-user", "level": 3, "range": "10 + 1 per caster level", "area": "radius 2 squares",
        "save": "half", "effect": "1d6 damage per caster level to every creature in the area, friend or foe."},
    "lightning bolt": {"class": "magic-user", "level": 3, "range": "4 + 1 per caster level", "area": "a straight line 8 squares long",
        "save": "half", "effect": "1d6 damage per caster level to every creature on the line."},
    "haste": {"class": "magic-user", "level": 3, "range": 6, "target": "1 willing creature per caster level",
        "duration": "3 + 1 per caster level", "save": None,
        "effect": "Targets move twice as far and attack twice as often (not cast spells faster)."},
    # ---- cleric, levels 4 and 5
    "cure serious wounds": {"class": "cleric", "level": 4, "range": 1, "target": "one ally (touch)",
        "save": None, "effect": "Heals 2d8+1 hit points (never above the maximum)."},
    "protective circle": {"class": "cleric", "level": 4, "range": 0, "area": "every friend within 1 square", "duration": "10 per caster level",
        "save": None, "effect": "Protection from evil for all of them: evil creatures get -2 to hit."},
    "cure critical wounds": {"class": "cleric", "level": 5, "range": 1, "target": "one ally (touch)",
        "save": None, "effect": "Heals 3d8+3 hit points (never above the maximum)."},
    "flame strike": {"class": "cleric", "level": 5, "range": 6, "area": "a column of fire",
        "save": "half", "effect": "6d8 damage to every creature in it."},
    # ---- magic-user, levels 4 and 5
    "ice storm": {"class": "magic-user", "level": 4, "range": "1 per caster level", "area": "40 x 40 ft",
        "save": None, "effect": "Hailstones: 3d10 damage to every creature there, and no saving throw."},
    "fear": {"class": "magic-user", "level": 4, "range": 0, "area": "a cone 6 squares long", "duration": "1 per caster level",
        "save": "negates", "effect": "Creatures run from the caster as fast as they can."},
    "hold monster": {"class": "magic-user", "level": 5, "range": "half a square per caster level", "target": "1 to 4 living creatures",
        "duration": "1 per caster level", "save": "negates", "effect": "Targets of any kind cannot move or act."},
    "cone of cold": {"class": "magic-user", "level": 5, "range": 0, "area": "a cone half a square long per caster level",
        "save": "half", "effect": "1d4+1 damage per caster level to every creature in the cone."},
}

# The numbers of the spells that work in fights so far, for the code (SPELLS above says the same in words).
# (a, b) means a + b per caster level: range in squares, rounds in battle rounds. reach: squares round the middle one.
# OUR RULE: these first-level spells only touch the enemies (or the friends) they are meant for.
# OUR RULE: a caster who was hurt earlier in the round can't concentrate and can't cast until the next one. This stands
# in for points 2 and 4 of the battle round: nobody has to choose a spell before initiative, and no spell is lost.
SPELL_NUMBERS = {
    "cure light wounds": {"range": (1, 0), "heals": "1d8"},
    "bless": {"range": (6, 0), "reach": 2, "rounds": (6, 0), "to_hit": 1},
    "protection from evil": {"range": (1, 0), "rounds": (0, 3), "enemy_to_hit": -2},
    "magic missile": {"range": (6, 1), "damage": "1d4+1", "missiles": {1: 1, 3: 2, 5: 3}},
    "sleep": {"range": (3, 1), "reach": 1, "rounds": (0, 5),       # how many: (up to these hit dice, plus), dice
              "how_many": (((1, 0), "4d4"), ((2, 0), "2d4"), ((3, 0), "1d4"), ((4, 0), "1d2"), ((4, 4), "1d2-1"))},
    "shield": {"rounds": (0, 5), "armour_class": 4, "against_arrows": 3},
    "burning hands": {"range": (1, 0), "damage_per_level": 1},
    # Second level. OUR RULES: only enemies are caught in a web or a cloud, and those who save aren't troubled at all. The
    # cloud is gone at once, only the sickness lasts. A web reaches one square per level (the book's half is too short here).
    # Enemies who are stuck or sick are hit like stunned ones; one blow finishes somebody held, like a sleeper.
    # Chant: "to_hit" counts for damage too, and against the enemies' own rolls and saves.
    "chant": {"reach": 3, "to_hit": 1},
    "hold person": {"range": (6, 0), "reach": 1, "most": 3, "rounds": (4, 1), "save": "spell", "save_change": {1: -2, 2: -1}},
    # OUR RULE: nobody gets a free swing at somebody invisible, and an invisible thief can backstab from behind.
    "invisibility": {"range": (1, 0)},
    "web": {"range": (0, 1), "rounds": (0, 20), "save": "spell", "save_change": -2},
    "mirror image": {"rounds": (0, 2), "images": "1d4"},
    "stinking cloud": {"range": (3, 0), "reach": 2, "sick_for": "1d4+1", "save": "death"},
    # Third level. A fireball and a lightning bolt burn friends too; a save halves the damage (kind "spell"). OUR RULES: a bolt
    # starts beside the caster and stops at the rock; haste needs no choosing, it reaches every friend near the caster, and works
    # from the next round on; dispel magic only frees friends and only takes away what helps the enemies; a prayer and a chant
    # don't add up.
    "prayer": {"reach": 6, "to_hit": 1, "rounds": (0, 1)},
    "dispel magic": {"range": (6, 0), "reach": 3, "chance": 50, "above": 5, "below": 2},
    "fireball": {"range": (10, 1), "reach": 2, "damage": "d6", "save": "spell"},
    "lightning bolt": {"range": (8, 0), "long": 8, "damage": "d6", "save": "spell"},
    "haste": {"reach": 6, "rounds": (3, 1), "times": 2},
    # Fourth and fifth level. OUR RULES: the flame strike is 3 squares wide and the ice storm 5, like a fireball; hold monster reaches
    # one square per level and only takes enemies; a cone is as wide as it is long, and always 5 squares long for the cold one;
    # fear only works on enemies, and not on the dead.
    "cure serious wounds": {"range": (1, 0), "heals": "2d8+1"},
    "cure critical wounds": {"range": (1, 0), "heals": "3d8+3"},
    "protective circle": {"reach": 1, "rounds": (0, 10)},
    "flame strike": {"range": (6, 0), "reach": 1, "dice": "6d8", "save": "spell"},
    "ice storm": {"range": (0, 1), "reach": 2, "dice": "3d10", "save": None},
    "fear": {"range": (6, 0), "cone": 6, "rounds": (0, 1), "save": "spell"},
    "hold monster": {"range": (0, 1), "reach": 1, "most": 4, "rounds": (0, 1), "save": "spell"},
    "cone of cold": {"range": (5, 0), "cone": 5, "each_level": ("1d4", 1), "save": "spell"},
}
SAVE_DIE = "d20"
HELPLESS_DIES_UP_TO = 4         # hit dice: one blow kills a sleeper this big or smaller
