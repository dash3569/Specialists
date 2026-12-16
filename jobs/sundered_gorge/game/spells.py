"""Casting first-level spells in a fight (no tkinter). The numbers are in rules.SPELL_NUMBERS.

aims(battle, caster, name) gives the squares that may be chosen, touched(...) who or what a choice would reach, and
cast(...) does it. A cast spell is gone from spells_prepared until the caster has slept in town.
"""
import items
import rules_tables as rules
from battle import far
from fight import Harm, Hero

CURE = "cure light wounds"
# What the player has to choose, in plain words. None: nothing, it works on the caster.
CHOOSE = {
    "cure light wounds": "Click yourself or a friend next to you.",
    "bless": "Click the middle of the place to bless. It helps friends who aren't next to an enemy.",
    "protection from evil": "Click yourself or a friend next to you.",
    "magic missile": "Click an enemy in sight. It never misses.",
    "sleep": "Click the middle of a 3 x 3 patch of enemies.",
    "shield": None,
    "burning hands": "Click a square beside you. It burns there and on both sides of it.",
}


OIL = "flask of oil"             # not a spell, but it is aimed like one


def ready_to_learn(hero):
    """The magic-user spells of this hero's levels that work in the game so far."""
    return [name for name in CHOOSE if rules.SPELLS[name]["class"] == hero["class"]]


def choices(hero):
    """What this hero can choose to have ready: only the spells that work in the game so far."""
    return [name for name in hero.castable_spells() if name in CHOOSE]


def table(name):
    return rules.OIL if name == OIL else rules.SPELL_NUMBERS[name]


def numbers(caster, name, what):
    """A number that grows with the caster's level."""
    base, each = table(name)[what]
    return base + each * caster.body.character["level"]


def prepared(caster):
    """{name: how many times} of the spells this one has ready, the ones on scrolls too."""
    character = caster.body.character
    ready = character["spells_prepared"] + [name for name in items.scrolls(character)
                                            if rules.SPELLS[name]["class"] == character["class"]]
    return {name: ready.count(name) for name in dict.fromkeys(ready) if name in CHOOSE}


def why_not(caster):
    """None if this hero can cast something now, else the reason."""
    if not prepared(caster):
        return f"{caster.name} has no spells ready. A night in town brings them back." \
            if caster.body.character.spell_slots()[0] else f"{caster.name} knows no magic."
    if caster.swings:
        return f"{caster.name} has already attacked."
    if caster.hurt:
        return f"{caster.name} was hurt this round and can't concentrate."
    return None


def aims(battle, caster, name):
    """The squares that may be clicked."""
    if name != OIL and CHOOSE[name] is None:
        return {caster.at}
    reach = numbers(caster, name, "range")
    near = {spot for spot in battle.squares if far(spot, caster.at) <= reach}
    if name in ("cure light wounds", "protection from evil"):
        touch = set(battle.steps_from(caster.at)) | {caster.at}
        return {friend.at for friend in battle.heroes if friend.at in touch and can_help(friend, name)}
    if name == "burning hands":
        return set(battle.steps_from(caster.at))
    near = {spot for spot in near if spot == caster.at or battle.in_sight(caster.at, spot)}
    if name == "magic missile":
        return {foe.at for foe in battle.monsters if foe.at in near and not battle.falling(foe)}
    return near


def can_help(friend, name):
    character = friend.body.character
    if character["condition"] != "alive":
        return False
    return character["hit_points"] < character["max_hit_points"] if name == "cure light wounds" else friend.standing


def squares(battle, caster, name, spot):
    """The squares a spell covers when spot is chosen."""
    if name == "burning hands":
        dx, dy = spot[0] - caster.at[0], spot[1] - caster.at[1]
        ring = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
        at = ring.index((dx, dy))
        front = {(caster.at[0] + x, caster.at[1] + y) for x, y in (ring[at - 1], ring[at], ring[(at + 1) % 8])}
        return front & set(battle.steps_from(caster.at))
    reach = table(name).get("reach", 0)
    return {one for one in battle.squares if far(one, spot) <= reach}


def touched(battle, caster, name, spot):
    """Everybody the spell would reach, before any dice."""
    covered = squares(battle, caster, name, spot)
    if name == "bless":
        return [friend for friend in battle.heroes if friend.standing and friend.at in covered
                and not any(foe.at in battle.steps_from(friend.at) and not foe.asleep for foe in battle.monsters)]
    if name in ("sleep", "magic missile", "burning hands", OIL):
        return [foe for foe in battle.monsters if foe.at in covered and not battle.falling(foe)
                and not (name == "sleep" and foe.asleep)]
    standing = [friend for friend in battle.heroes if friend.at in covered and can_help(friend, name)]
    return sorted(standing, key=lambda friend: friend.standing)[:1]          # somebody lying there comes first


def cast(battle, caster, name, spot):
    """Cast it. Returns what happened, in plain words."""
    if why_not(caster) or name not in prepared(caster) or spot not in aims(battle, caster, name):
        raise ValueError("that spell can't be cast there now")
    character = caster.body.character
    if name in character["spells_prepared"]:
        character["spells_prepared"].remove(name)
    else:
        character.take_item(items.SCROLL + name)
    caster.swings, caster.steps = 1, 0
    if character["class"] == "cleric" and rules.percent(
            rules.CLERIC_SPELL_FAILURE.get(character["abilities"]["WIS"], 0)):
        words = "The prayer isn't answered, and the spell is gone."
        battle.log.append(f"{caster.name}'s {name} fails.")
    else:
        battle.log.append(f"{caster.name} casts {name}.")
        words = WORK[name](battle, caster, touched(battle, caster, name, spot))
        if caster.at != spot:
            battle.face(caster, spot)
    battle.finish(caster)
    return words


def oil_left(battle):
    return items.count([one.body.character for one in battle.heroes], OIL)


def throw_oil(battle, piece, spot):
    """A burning flask. Anybody can throw one, instead of attacking. Returns what happened."""
    if piece.swings or not oil_left(battle) or spot not in aims(battle, piece, OIL):
        raise ValueError("no oil can be thrown there now")
    items.use_up([one.body.character for one in battle.heroes], OIL)
    people = touched(battle, piece, OIL, spot)
    damage = rules.roll(rules.OIL["damage"])
    battle.log.append(f"{piece.name} throws burning oil.")
    if piece.at != spot:
        battle.face(piece, spot)
    piece.swings, piece.steps = 1, 0
    battle.harm([Harm(foe.body, damage if foe.at == spot else rules.OIL["splash"]) for foe in people])
    battle.finish(piece)
    middle = [foe for foe in people if foe.at == spot]
    beside = len(people) - len(middle)
    words = f"It bursts over {middle[0].name}: {damage} damage." if middle else "It bursts on the stones."
    return words + (f" {beside} beside it {'is' if beside == 1 else 'are'} splashed for {rules.OIL['splash']}." if beside else "")


def heal_outside(caster, friend):
    """Cure light wounds between fights, on characters. Returns what happened, or None if it can't be done."""
    name = CURE
    if name not in caster["spells_prepared"] or not Hero(caster).standing or friend["condition"] != "alive" \
            or friend["hit_points"] >= friend["max_hit_points"]:
        return None
    caster["spells_prepared"].remove(name)
    if rules.percent(rules.CLERIC_SPELL_FAILURE.get(caster["abilities"]["WIS"], 0)):
        return "The prayer isn't answered, and the spell is gone."
    back = Hero(friend).heal(rules.roll(rules.SPELL_NUMBERS[name]["heals"]))
    return f"{friend['name'].split()[0]} gets {back} hit point{'' if back == 1 else 's'} back."


# ---------- what each one does: (battle, caster, who it reaches) -> words ----------
def names(people):
    """ "Bram", "Bram and Pip", "the gnawer", "3 of them" """
    if len(people) > 2:
        return f"{len(people)} of them"
    return " and ".join(one.name for one in people)


def cure(battle, caster, people):
    return mend(battle, people[0], rules.SPELL_NUMBERS["cure light wounds"]["heals"])


def potion_for(battle, piece):
    """Who a potion would go to if this hero used one now: a friend lying in reach, else the hero. None if nobody."""
    if piece.swings or not items.count([one.body.character for one in battle.heroes], items.POTION):
        return None
    near = battle.steps_from(piece.at) + [piece.at]
    down = [one for one in battle.heroes if one.body.unconscious and one.at in near]
    hurt = piece.body.character["hit_points"] < piece.body.character["max_hit_points"]
    return min(down, key=lambda one: one.body.character["hit_points"]) if down else piece if hurt else None


def drink(battle, piece):
    """Use a potion. It takes the rest of the turn. Returns what happened."""
    friend = potion_for(battle, piece)
    items.use_up([one.body.character for one in battle.heroes], items.POTION)
    battle.log.append(f"{piece.name} drinks a potion." if friend is piece else f"{piece.name} gives {friend.name} a potion.")
    words = mend(battle, friend, rules.POTION_HEALS)
    piece.swings, piece.steps = 1, 0
    battle.finish(piece)
    return words


def mend(battle, friend, dice):
    """Hit points back in a fight. Somebody who was down gets up."""
    was_down = not friend.standing
    back = friend.body.heal(rules.roll(dice))
    words = f"{friend.name} gets {back} hit point{'' if back == 1 else 's'} back."
    if was_down and friend.standing:
        friend.foe, friend.done = None, True
        if any(one is not friend and one.at == friend.at and one.standing for one in battle.heroes + battle.monsters):
            friend.at = min((one for one in battle.squares if not battle.standing_at(one)),
                            key=lambda one: (far(one, friend.at), one))
        words += " They get up, and can act again next round."
    return words


def last(caster, people, name):
    for one in people:
        one.effects[name] = numbers(caster, name, "rounds")


def bless(battle, caster, people):
    last(caster, people, "bless")
    return f"{names(people)[0].upper()}{names(people)[1:]}: +1 to hit for {numbers(caster, 'bless', 'rounds')} rounds." \
        if people else "There is nobody there it can help."


def protect(battle, caster, people):
    last(caster, people, "protection from evil")
    return f"Evil creatures find it harder to hit {people[0].name}, for " \
           f"{numbers(caster, 'protection from evil', 'rounds')} rounds."


def shield(battle, caster, people):
    last(caster, [caster], "shield")
    return f"An unseen shield stands before {caster.name}: armour class {rules.SPELL_NUMBERS['shield']['armour_class']} " \
           f"for {numbers(caster, 'shield', 'rounds')} rounds."


def missile(battle, caster, people):
    table, level = rules.SPELL_NUMBERS["magic missile"], caster.body.character["level"]
    count = max(n for least, n in table["missiles"].items() if level >= least)
    damage = sum(rules.roll(table["damage"]) for _ in range(count))
    battle.harm([Harm(people[0].body, damage)])
    return f"It strikes {people[0].name} for {damage} damage."


def burn(battle, caster, people):
    damage = rules.SPELL_NUMBERS["burning hands"]["damage_per_level"] * caster.body.character["level"]
    battle.harm([Harm(foe.body, damage) for foe in people])
    return f"Flames! {damage} damage to {names(people)}." if people else "Flames! But nobody is there."


def sleep(battle, caster, people):
    """The weakest first. Each size of creature has its own dice."""
    asleep, below = [], (0, 0)
    for most, dice in rules.SPELL_NUMBERS["sleep"]["how_many"]:
        group = [foe for foe in people if below < (foe.body.kind.hd, foe.body.kind.plus) <= most]
        if group:
            asleep += sorted(group, key=lambda foe: foe.body.hp)[:max(0, rules.roll(dice))]
        below = most
    last(caster, asleep, "sleep")
    for foe in asleep:
        foe.done, foe.foe, foe.unaware = True, None, False
    if not asleep:
        return "Nobody falls asleep."
    return f"{names(asleep)[0].upper()}{names(asleep)[1:]} {'falls' if len(asleep) == 1 else 'fall'} asleep! " \
           "One blow finishes a sleeper."


WORK = {"cure light wounds": cure, "bless": bless, "protection from evil": protect, "magic missile": missile,
        "sleep": sleep, "shield": shield, "burning hands": burn}
