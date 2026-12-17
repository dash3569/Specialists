"""Fight rules. The grid supplies position, range, and the player's chosen actions.
When one side acts alone, call apply_phase([blow]) straight after each strike, so a beaten monster falls at once and
nobody wastes a blow on it. On tied initiative BOTH sides share the phase: collect every strike from both sides, then
call apply_phase once, so neither loses a return blow.
"""
from collections import namedtuple

import rules_tables as rules


# move: feet a turn, like a character's. sort: what "to_hit_bonus_vs" in rules.RACES looks at, or None.
# evil: "protection from evil" works against it.
# bow: (damage, how far each step of range is, in feet), or None. runner: goes for help as soon as a fight starts.
# attacks: blows a round. blind: magic that fools the eye does nothing.
# venom: whoever is bitten must save, or can do nothing for a while.
# undead: 0, or how hard they are for a cleric to turn, 1 to 8 (rules.TURN_UNDEAD). 99: nobody turns these.
# casts: how often it can cast "hold person" in a fight.
# breath: (dice, how many times in a fight): fire over everybody in front of it, half for those who save.
# large: bigger than a person, so weapons do their other damage, and "hold person" doesn't work.
Kind = namedtuple("Kind", "hd plus ac damage move sort evil bow runner large attacks blind venom undead casts breath",
                  defaults=(None, False, False, 1, False, False, 0, 0, None))

MONSTERS = {
    "giant rat": Kind(1, -4, 8, "1d3", 120, None, False),
    "gnawer": Kind(1, -2, 7, "1d4", 90, "goblin-kind", True),
    "gnawer guard": Kind(1, 0, 6, "1d6", 90, "goblin-kind", True),
    "gnawer chief": Kind(2, 0, 5, "1d6+1", 90, "goblin-kind", True),
    "grenn raider": Kind(1, 0, 6, "1d6", 90, "grenn", True, ("1d6", 50)),
    "grenn scout": Kind(1, -1, 7, "1d4", 120, "grenn", True, None, True),
    "grenn captain": Kind(3, 0, 4, "1d8+1", 90, "grenn", True),
    "tusk brute": Kind(3, 1, 6, "1d10", 60, "giant-kind", True, large=True),
    "tusk warlord": Kind(5, 0, 4, "1d10+2", 60, "giant-kind", True, large=True),
    "cave cricket": Kind(2, 0, 6, "1d6", 120, None, False, blind=True),
    "cave-wyrm": Kind(10, 0, 4, "2d8", 90, None, False, large=True, attacks=2, blind=True),
    "wild dog": Kind(1, -1, 7, "1d4", 120, None, False),
    "wolf": Kind(2, 2, 7, "1d4+1", 150, None, False),
    "deserter": Kind(1, 1, 6, "1d6", 90, "human", False, ("1d6", 60)),
    "deserter sergeant": Kind(3, 0, 4, "1d8+1", 90, "human", False),
    "giant spider": Kind(2, 2, 6, "1d6", 120, None, False, venom=True),
    "risen pilgrim": Kind(4, 0, 6, "1d8", 60, "undead", True, undead=3),
    "risen": Kind(1, 1, 7, "1d6", 90, "undead", True, undead=1),
    "risen guard": Kind(3, 0, 5, "1d8", 60, "undead", True, undead=2),
    "grave-eater": Kind(2, 0, 6, "1d6", 90, "undead", True, attacks=2, venom=True, undead=3),
    "barrow dead": Kind(4, 0, 5, "1d8", 60, "undead", True, undead=4),
    "barrow knight": Kind(7, 0, 2, "1d10+2", 60, "undead", True, attacks=2, undead=5),
    "drowned prior": Kind(9, 0, 2, "1d10+3", 60, "undead", True, attacks=2, undead=99),
    "pale swimmer": Kind(5, 0, 5, "1d10", 90, "undead", True, undead=5),
    "lake-worm": Kind(9, 0, 4, "2d8", 90, None, False, large=True, attacks=2),
    "Lantern-Keeper": Kind(10, 0, 1, "1d8+3", 90, "human", True, attacks=2, casts=rules.KEEPER_SPELLS),
    "acolyte": Kind(2, 0, 6, "1d6+1", 90, "human", True),
    "lantern guard": Kind(3, 0, 4, "1d8+1", 90, "human", True),
    "shrine warden": Kind(8, 0, 2, "1d10+3", 90, "human", True, attacks=2),
    "mire-folk": Kind(1, 1, 6, "1d6", 90, "mire", False),
    "mire-folk elder": Kind(4, 0, 5, "1d8", 60, "mire", False),
    # behind the crack in the gorge, for heroes of the sixth level and more
    "ember hound": Kind(5, 0, 5, "1d10", 150, None, True),
    "glass spider": Kind(5, 3, 4, "1d8", 120, None, False, venom=True),
    "stone-back": Kind(8, 0, 2, "2d8", 60, None, False, large=True),
    "ash-wraith": Kind(6, 0, 4, "1d8", 120, "undead", True, venom=True, undead=7),
    "horned brute": Kind(7, 0, 4, "2d6+1", 90, "giant-kind", True, large=True),
    "horned lord": Kind(11, 0, 2, "2d6+4", 90, "giant-kind", True, large=True, attacks=2),
    "deep marauder": Kind(4, 1, 3, "1d10+1", 90, "human", True),
    "deep archer": Kind(3, 1, 5, "1d6+1", 90, "human", True, ("1d8", 60)),
    "deep warlock": Kind(8, 0, 3, "1d8+1", 90, "human", True, casts=3),
    "hollow king": Kind(11, 0, 0, "1d10+4", 90, "undead", True, attacks=2, undead=8, casts=2),
    "cinder-wyrm": Kind(12, 0, 1, "2d8+2", 90, None, True, large=True, attacks=2, breath=("6d6", 3)),
    "cave-boar": Kind(6, 0, 5, "3d4+1", 150, None, False, large=True),
}


def plural(kind):
    """ "gnawers", "wolves", "risen", "barrow dead" """
    return kind if kind.endswith(("risen", "dead", "folk")) else kind[:-1] + "ves" if kind == "wolf" else kind + "s"


class Monster:
    def __init__(self, name, easy=False):
        """easy: weaker, for an Easy game."""
        self.name = name
        self.kind = kind = MONSTERS[name]
        self.to_hit = rules.EASY_TO_HIT if easy else 0
        self.hp = rules.monster_hit_points(kind.hd, kind.plus)
        if easy:
            self.hp = max(1, round(self.hp * rules.EASY_HEALTH))
        self.max_hp = self.hp
        self.level = rules.monster_attack_level(kind.hd, kind.plus)
        self.xp = rules.monster_xp(kind.hd, kind.plus, self.max_hp)

    def set_health(self, hp, max_hp):
        """Somebody the party has met before."""
        self.hp, self.max_hp = hp, max_hp
        self.xp = rules.monster_xp(self.kind.hd, self.kind.plus, max_hp)

    @property
    def standing(self):
        return self.hp > 0

    def wound(self, damage):
        self.hp = max(0, self.hp - max(0, damage))


class Hero:
    """Keep one wrapper per character during combat. Wounds go straight onto the record.
    Anyone already down when a fight starts was bandaged after the last one, so they don't bleed."""
    def __init__(self, character):
        self.character = character
        self.bleeding = False

    @property
    def standing(self):
        return self.character["condition"] == "alive" and self.character["hit_points"] > 0

    @property
    def unconscious(self):
        return self.character["condition"] == "alive" and self.character["hit_points"] <= 0

    def _lose_hp(self, amount, fatal=False):
        hero = self.character
        hero["hit_points"] -= amount
        if fatal or hero["hit_points"] <= rules.DEATH_AT:
            hero["condition"] = "dead"
        self.bleeding = self.unconscious

    def wound(self, damage):
        if damage > 0 and self.character["condition"] == "alive":
            self._lose_hp(damage, fatal=self.unconscious)

    def heal(self, amount):
        """Returns how many hit points came back. It stops the bleeding too."""
        hero = self.character
        if hero["condition"] != "alive":
            return 0
        before = hero["hit_points"]
        hero["hit_points"] = min(hero["max_hit_points"], before + amount)
        self.bleeding = False
        return hero["hit_points"] - before

    def bleed(self):
        """Once per round while down. Blood loss isn't a new wound."""
        if self.bleeding and self.unconscious:
            self._lose_hp(rules.BLEED_PER_ROUND)

    def tend(self, ally, *, adjacent):
        if self.standing and adjacent and ally.unconscious and ally.bleeding:
            ally.bleeding = False
            return True
        return False


def surprise(bonus=0):
    """Roll once per side before the first round. Return the die and whether the side misses it."""
    die = rules.roll(rules.SIDE_DIE)
    return die, die + bonus <= rules.SURPRISED_UP_TO


def initiative(heroes_surprised=False, monsters_surprised=False):
    """Return the two dice (heroes first) and phases. Only pass surprise on round one."""
    heroes = rules.roll(rules.SIDE_DIE)
    monsters = rules.roll(rules.SIDE_DIE)
    sides = []
    if not heroes_surprised:
        sides.append("heroes")
    if not monsters_surprised:
        sides.append("monsters")
    if monsters > heroes:
        sides.reverse()
    phases = [tuple(sides)] if heroes == monsters and sides else [(side,) for side in sides]
    return heroes, monsters, phases


def attacks_per_round(hero, target, odd=False):
    """Check the target again before each extra swing. odd: this is the first round, the third and so on."""
    if not hero.standing:
        return 0
    c = hero.character
    weapon = c.weapon_in_hand()
    if not weapon:
        return 0
    if weapon["name"] in rules.MISSILE_WEAPONS:
        return rules.MISSILE_WEAPONS[weapon["name"]][2]
    if c["class"] == "fighter" and (target.kind.hd, target.kind.plus) < rules.FULL_HIT_DIE:
        return c["level"]
    if c["class"] == "fighter" and c["level"] >= rules.FIGHTER_EXTRA_FROM and odd:
        return 2
    return 1


# Damage without a roll to hit, for apply_phase: magic, or a blow at somebody asleep.
Harm = namedtuple("Harm", "target damage")


# image: it only struck a mirror image.
class Strike(namedtuple("Strike", "target die needed bonus damage_roll multiplier damage_bonus image", defaults=(False,))):
    __slots__ = ()

    @property
    def hit(self):
        return self.die + self.bonus >= self.needed

    @property
    def damage(self):
        if not self.hit or self.image:
            return 0
        return max(rules.LEAST_DAMAGE, self.damage_roll * self.multiplier + self.damage_bonus)


def with_weapon(character, weapon, large=False):
    """(damage dice, to-hit bonus, damage bonus) of somebody with a weapon. large: what the target is."""
    name = weapon["name"]
    bonus, damage_bonus = character.hit_and_damage_bonus()
    if name in rules.MISSILE_WEAPONS:
        dice, bonus = rules.MISSILE_WEAPONS[name][1 if large else 0], character.dexterity()[0]
        if not name.endswith("(thrown)"):
            damage_bonus = 0
    else:
        dice = rules.WEAPONS[name][1 if large else 0]
    skilled = rules.RACES[character["race"]].get("weapon_to_hit", {})
    bonus += skilled.get("bow" if name.endswith(" bow") else name, 0) + weapon["magic"]
    return dice, bonus, damage_bonus + weapon["magic"]


def harder_to_hit(character, kind):
    """Giants and their like find it hard to hit a dwarf."""
    return rules.RACES[character["race"]].get("attacked_penalty_from", {}).get(kind.sort, 0)


def strike(attacker, target, *, rear=False, unaware=False, busy=False,
           prone=False, stunned=False, invisible=False, distance_ft=0, low_roof=False, extra=0, shielded=False, shot=False,
           more_damage=0):
    """Roll without applying damage. 
    extra, more_damage: from spells. shielded: the target has cast shield. shot: a monster uses its bow."""
    if not attacker.standing or not target.standing:
        raise ValueError("Both sides of a strike must be standing.")
    multiplier = 1
    backstab = False
    if isinstance(attacker, Monster):
        job, level = "fighter", attacker.level
        ac = target.character.armour_class(from_behind=rear or prone or stunned)
        if shielded:
            ac = min(ac, rules.SPELL_NUMBERS["shield"]["against_arrows" if shot else "armour_class"])
        dice = attacker.kind.bow[0] if shot else attacker.kind.damage
        bonus = max(0, (distance_ft - 1) // attacker.kind.bow[1]) * rules.RANGE_PENALTY if shot else 0
        bonus += attacker.to_hit + harder_to_hit(target.character, attacker.kind)
        damage_bonus = 0
    else:
        c = attacker.character
        job, level = c["class"], c["level"]
        ac = target.kind.ac
        weapon = c.weapon_in_hand()
        if not weapon:
            raise ValueError("Choose a weapon first.")
        name = weapon["name"]
        dice, bonus, damage_bonus = with_weapon(c, weapon, target.kind.large)
        if name in rules.MISSILE_WEAPONS:
            step = rules.MISSILE_WEAPONS[name][3]
            bonus += max(0, (distance_ft - 1) // step) * rules.RANGE_PENALTY
        else:
            backstab = job == "thief" and rear and (unaware or busy)
            if backstab:
                multiplier = rules.BACKSTAB_DAMAGE_TIMES[min(level, rules.TOP_LEVEL)]
        bonus += rules.RACES[c["race"]].get("to_hit_bonus_vs", {}).get(target.kind.sort, 0)
        if low_roof and c["race"] in rules.TALL_RACES:
            bonus += rules.LOW_ROOF_TO_HIT

    bonus += extra
    mods = rules.ATTACK_MODIFIERS
    if rear:
        bonus += mods["backstab" if backstab else "rear attack"]
    if prone:
        bonus += mods["target prone"]
    if stunned:
        bonus += mods["target stunned"]
    if invisible:
        bonus += mods["target invisible"]
    needed = rules.to_hit_needed(job, level, ac)
    die = rules.roll(rules.ATTACK_DIE)
    damage_roll = rules.roll(dice) if die + bonus >= needed else 0
    return Strike(target, die, needed, bonus, damage_roll, multiplier, damage_bonus + more_damage)


def apply_phase(strikes):
    """Land one blow, or all the blows of a tied phase together, before anyone newly unconscious can bleed."""
    totals = {}
    for blow in strikes:
        totals[blow.target] = totals.get(blow.target, 0) + blow.damage
    for target, damage in totals.items():
        target.wound(damage)
