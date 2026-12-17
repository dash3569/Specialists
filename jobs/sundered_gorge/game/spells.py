"""Casting spells in a fight (no tkinter). The numbers are in rules.SPELL_NUMBERS.

aims(battle, caster, name) gives the squares that may be chosen, touched(...) who or what a choice would reach, and
cast(...) does it. A cast spell is gone from spells_prepared until the caster has slept in town.
"""
import random

import items
import rules_tables as rules
from battle import HELPLESS, WHILE, far
from fight import Harm, Hero

CURE = "cure light wounds"
CURES = (CURE, "cure serious wounds", "cure critical wounds")
# What the player has to choose, in plain words. None: nothing, it works on the caster.
CHOOSE = {
    "cure light wounds": "Click yourself or a friend next to you.",
    "bless": "Click the middle of the place to bless. It helps friends who aren't next to an enemy.",
    "protection from evil": "Click yourself or a friend next to you.",
    "magic missile": "Click an enemy in sight. It never misses.",
    "sleep": "Click the middle of a 3 x 3 patch of enemies.",
    "shield": None,
    "burning hands": "Click a square beside you. It burns there and on both sides of it.",
    "chant": None,
    "hold person": "Click the middle of a 3 x 3 patch. It can hold up to three people, but no beasts or giants.",
    "invisibility": "Click yourself or a friend next to you.",
    "web": "Click the left top corner of the 2 x 2 patch to fill with web.",
    "mirror image": None,
    "stinking cloud": "Click the middle of a 5 x 5 patch of enemies.",
    "prayer": None,
    "dispel magic": "Click the middle of a 7 x 7 patch. It frees friends from magic, and takes it from enemies.",
    "fireball": "Click the middle of a 5 x 5 patch. It burns EVERYBODY there, friends too!",
    "lightning bolt": "Click a square: the bolt flies 8 squares that way, through EVERYBODY, friends too!",
    "haste": None,
    "cure serious wounds": "Click yourself or a friend next to you.",
    "protective circle": None,
    "cure critical wounds": "Click yourself or a friend next to you.",
    "flame strike": "Click the middle of a 3 x 3 patch. It burns EVERYBODY there, friends too!",
    "ice storm": "Click the middle of a 5 x 5 patch. It strikes EVERYBODY there, friends too!",
    "fear": "Click a square: the fear goes that way, 6 squares far and wider and wider. Enemies run from it.",
    "hold monster": "Click the middle of a 3 x 3 patch. It can hold up to four living enemies of any kind.",
    "cone of cold": "Click a square: the cold goes that way, 5 squares far and wider and wider, through friends too!",
}
# What the character sheet says about them, where the words in rules.SPELLS are too much like a rule book.
SAYS = {
    "protective circle": "Friends next to the cleric are protected from evil: evil creatures find it harder to hit them.",
    "flame strike": "A column of fire: 6d8 damage to everybody in a 3 x 3 patch, friends too. Those who save take half.",
    "ice storm": "Hailstones: 3d10 damage to everybody in a 5 x 5 patch, friends too. There is no saving from it.",
    "fear": "Enemies in front of the caster run for their lives, unless they save. It does nothing to the dead.",
    "hold monster": "Up to four living enemies of any kind can't move, unless they save. They are easy to hit.",
    "cone of cold": "1d4+1 damage for each level to everybody in a cone 5 squares long, friends too. Those who save take half.",
    "chant": "Friends within 3 squares hit and hurt more, and enemies less, until the cleric is hurt or does something else.",
    "hold person": "Up to three people (not giants) can't move, unless they save. One blow finishes them. It is hardest to resist alone.",
    "invisibility": "Nobody can shoot them, blows at them mostly miss, and a thief can backstab. It ends when they attack.",
    "web": "Enemies in a 2 x 2 patch are stuck for the rest of the fight, unless they save, and easy to hit.",
    "mirror image": "1 to 4 copies of the caster appear. A blow that hits may only strike a copy.",
    "prayer": "Friends within 6 squares hit and hurt more, and enemies less. Unlike a chant, the cleric can go on fighting.",
    "dispel magic": "May end enemy magic on friends (being held, for one), and magic that helps enemies, in a 7 x 7 patch.",
    "fireball": "1d6 damage for each level to everybody in a 5 x 5 patch, friends too. Those who save take half.",
    "lightning bolt": "1d6 damage for each level to everybody on a line of 8 squares, friends too. Those who save take half.",
    "haste": "From the next round on, friends within 6 squares walk twice as far and strike twice as often.",
    "stinking cloud": "Enemies in a 5 x 5 patch are sick for 2 to 5 rounds, unless they save. They do nothing and are easy to hit.",
}
TOUCH = (*CURES, "protection from evil", "invisibility")
AT_ENEMIES = ("sleep", "magic missile", "burning hands", "hold person", "web", "stinking cloud", "fear", "hold monster")
NOT_UNDEAD = ("sleep", "hold person", "stinking cloud", "fear", "hold monster")      # the dead don't sleep, breathe or listen
AT_EVERYBODY = ("fireball", "lightning bolt", "flame strike", "ice storm", "cone of cold")
FROM_HERE = ("lightning bolt", "fear", "cone of cold")     # they start at the caster and go towards a square
HARMFUL = tuple(name for name in HELPLESS if name in rules.SPELLS)         # what dispel magic ends on a friend; anything else it ends on an enemy
FIRST_CHOICE = ("cure light wounds", "hold person")     # what a cleric has ready until the player chooses


CONE_WIDE = .5                   # how far to the side a cone reaches, for each square ahead
OIL = "flask of oil"             # not a spell, but it is aimed like one


def ready_to_learn(hero):
    """The magic-user spells of this hero's levels that work in the game so far."""
    slots = hero.spell_slots()
    return [name for name in CHOOSE if rules.SPELLS[name]["class"] == hero["class"] and slots[rules.SPELLS[name]["level"] - 1]]


def new_spell(hero):
    """What a magic-user learns with a level: something of a new spell level if nothing of it is known yet. Or None."""
    new = [name for name in ready_to_learn(hero) if name not in hero["spells_known"]]
    levels = {rules.SPELLS[name]["level"] for name in hero["spells_known"]}
    first = [name for name in new if rules.SPELLS[name]["level"] not in levels]
    return random.choice(first or new) if new else None


def fill(hero, ready):
    """Put something in every slot that is still empty, and return the list."""
    for level, slots in enumerate(hero.spell_slots(), 1):
        can = [name for name in choices(hero) if rules.SPELLS[name]["level"] == level]
        missing = slots - sum(rules.SPELLS[name]["level"] == level for name in ready)
        if can and missing > 0:
            ready += [next((name for name in FIRST_CHOICE if name in can), can[0])] * missing
    return ready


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
    if name in TOUCH:
        touch = set(battle.steps_from(caster.at)) | {caster.at}
        return {friend.at for friend in battle.heroes if friend.at in touch and can_help(friend, name)}
    if name == "burning hands":
        return set(battle.steps_from(caster.at))
    near = {spot for spot in near if spot == caster.at or battle.in_sight(caster.at, spot)}
    if name == "dispel magic":
        return {spot for spot in near if touched(battle, caster, name, spot)}
    if name in FROM_HERE:
        return near - {caster.at}
    if name == "magic missile":
        return {foe.at for foe in battle.monsters if foe.at in near and not battle.falling(foe)}
    return near


def can_help(friend, name):
    character = friend.body.character
    if character["condition"] != "alive":
        return False
    return character["hit_points"] < character["max_hit_points"] if name in CURES else friend.standing


def squares(battle, caster, name, spot):
    """The squares a spell covers when spot is chosen."""
    if name == "burning hands":
        dx, dy = spot[0] - caster.at[0], spot[1] - caster.at[1]
        ring = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
        at = ring.index((dx, dy))
        front = {(caster.at[0] + x, caster.at[1] + y) for x, y in (ring[at - 1], ring[at], ring[(at + 1) % 8])}
        return front & set(battle.steps_from(caster.at))
    if name == "web":
        return {(spot[0] + x, spot[1] + y) for x in (0, 1) for y in (0, 1)} & battle.squares
    if name == "lightning bolt":
        return bolt(battle, caster.at, spot)
    if "cone" in table(name):
        return cone(battle, caster.at, spot, table(name)["cone"])
    reach = table(name).get("reach", 0)
    return {one for one in battle.squares if far(one, spot) <= reach}


def bolt(battle, start, towards):
    """The straight line of squares from beside the start, through a square, until it meets the rock."""
    dx, dy = towards[0] - start[0], towards[1] - start[1]
    n, line = max(abs(dx), abs(dy)), []
    for i in range(1, table("lightning bolt")["long"] + 1):
        one = (int(start[0] + dx * i / n + .5), int(start[1] + dy * i / n + .5))
        if one not in battle.squares:
            break
        line.append(one)
    return set(line)


def cone(battle, start, towards, long):
    """The squares in sight that lie roughly that way: about as wide at the end as it is long."""
    dx, dy = towards[0] - start[0], towards[1] - start[1]
    found = set()
    for spot in battle.squares:
        x, y = spot[0] - start[0], spot[1] - start[1]
        ahead, aside = x * dx + y * dy, abs(x * dy - y * dx)
        if ahead > 0 and far(spot, start) <= long and aside <= ahead * CONE_WIDE and battle.in_sight(start, spot):
            found.add(spot)
    return found


def spoiled(one):
    """The spells that dispel magic could end on somebody."""
    return [name for name in one.effects if (name in HARMFUL) == (one.side == "heroes") and name != "turned"]


def touched(battle, caster, name, spot):
    """Everybody the spell would reach, before any dice."""
    covered = squares(battle, caster, name, spot)
    if name in AT_EVERYBODY:
        return [one for one in battle.heroes + battle.monsters if one.at in covered and not battle.falling(one)
                and (one.side == "monsters" or one.body.character["condition"] == "alive")]
    if name == "dispel magic":
        return [one for one in battle.heroes + battle.monsters if one.at in covered and spoiled(one)]
    if name == "protective circle":
        return [friend for friend in battle.heroes if friend.at in covered and friend.standing]
    if name == "haste":
        return [friend for friend in battle.heroes if friend.at in covered and friend.standing][:caster.body.character["level"]]
    if name == "bless":
        return [friend for friend in battle.heroes if friend.standing and friend.at in covered
                and not any(foe.at in battle.steps_from(friend.at) and not foe.helpless for foe in battle.monsters)]
    if name in AT_ENEMIES or name == OIL:
        foes = [foe for foe in battle.monsters if foe.at in covered and not battle.falling(foe) and name not in foe.effects]
        if name == "hold person":                    # no beasts, and those nearest the middle first
            foes = sorted((foe for foe in foes if foe.body.kind.sort and not foe.body.kind.large), key=lambda foe: far(foe.at, spot))[:table(name)["most"]]
        foes = [foe for foe in foes if not (foe.body.kind.sort == "undead" and name in NOT_UNDEAD)]
        return sorted(foes, key=lambda foe: far(foe.at, spot))[:table(name)["most"]] if name == "hold monster" else foes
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
    battle.stop_chanting(caster)
    if name in AT_ENEMIES + AT_EVERYBODY:
        caster.effects.pop("invisibility", None)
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
    battle.stop_chanting(piece)
    piece.effects.pop("invisibility", None)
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
    """The least healing spell that is ready, between fights, on characters. Returns what happened, or None if it can't be done."""
    name = next((one for one in CURES if one in caster["spells_prepared"]), None)
    if not name or not Hero(caster).standing or friend["condition"] != "alive" \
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


def cure(name):
    return lambda battle, caster, people: mend(battle, people[0], table(name)["heals"])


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
    battle.stop_chanting(piece)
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


def circle(battle, caster, people):
    for one in people:
        one.effects["protection from evil"] = numbers(caster, "protective circle", "rounds")
    return f"A quiet light. Evil creatures find it harder to hit {names(people)}, for the rest of the fight."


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


def chant(battle, caster, people):
    caster.effects["chant"], caster.last = WHILE, ("end", None)          # the same again: go on chanting
    return f"{caster.name} chants. Friends within {table('chant')['reach']} squares hit and hurt more, enemies less.\n\nEnd the " \
           "turn (Space or E) to go on chanting. It stops when the cleric is hurt or does something else."


def stop(battle, people, name, rounds, what):
    """Those who don't save can do nothing for some rounds. rounds() is asked for each. Returns the words."""
    change = table(name).get("save_change", 0)
    if isinstance(change, dict):
        change = change.get(len(people), 0)
    caught = [foe for foe in people if not battle.saves(foe, table(name)["save"], change)]
    for foe in caught:
        foe.effects[name] = rounds()
        foe.done, foe.foe, foe.unaware = True, None, False
    if not people:
        return "There is nobody there it can stop."
    saved = len(people) - len(caught)
    words = f"{names(caught)[0].upper()}{names(caught)[1:]} {'is' if len(caught) == 1 else 'are'} {what}" if caught else ""
    return " ".join([words] * bool(words) + [f"{saved} of {len(people)} resisted it."] * bool(saved))


def hold(battle, caster, people):
    return stop(battle, people, "hold person", lambda: numbers(caster, "hold person", "rounds"), "held! One blow finishes them.")


def hold_any(battle, caster, people):
    return stop(battle, people, "hold monster", lambda: numbers(caster, "hold monster", "rounds"), "held, and easy to hit!")


def frighten(battle, caster, people):
    """It works like the cleric's turning of the dead."""
    if not people:
        return "There is nobody there it can frighten."
    caught = [foe for foe in people if not battle.saves(foe, table("fear")["save"])]
    for foe in caught:
        foe.effects["turned"], foe.fleeing = numbers(caster, "fear", "rounds") + 1, True
    return f"{names(caught)[0].upper()}{names(caught)[1:]} run{'s' * (len(caught) == 1)} for {'its life' if len(caught) == 1 else 'their lives'}!" \
        if caught else "They shiver, and come on."


def web(battle, caster, people):
    return stop(battle, people, "web", lambda: numbers(caster, "web", "rounds"), "stuck fast, and easy to hit!")


def cloud(battle, caster, people):
    return stop(battle, people, "stinking cloud", lambda: rules.roll(table("stinking cloud")["sick_for"]),
                "too sick to fight, and easy to hit!")


def hide(battle, caster, people):
    people[0].effects["invisibility"] = WHILE
    return f"{people[0].name} can't be seen, until they attack somebody."


def mirror(battle, caster, people):
    last(caster, [caster], "mirror image")
    caster.images = rules.roll(table("mirror image")["images"])
    return f"{caster.images} cop{'y' if caster.images == 1 else 'ies'} of {caster.name} appear{'s' * (caster.images == 1)}. " \
           "A blow that hits may only strike a copy."


def pray(battle, caster, people):
    last(caster, [caster], "prayer")
    return f"{caster.name} prays aloud. For {numbers(caster, 'prayer', 'rounds')} rounds, friends within " \
           f"{table('prayer')['reach']} squares hit and hurt more, and enemies less."


def dispel(battle, caster, people):
    numbers, ended = table("dispel magic"), []
    for one in people:
        for name in spoiled(one):
            above = caster.body.character["level"] - one.caught_by.get(name, caster.body.character["level"])
            if rules.percent(numbers["chance"] + above * numbers["above" if above > 0 else "below"]):
                del one.effects[name]
                if name == "mirror image":
                    one.images = 0
                ended.append(f"{one.name}: the {name} is gone.")
    return "\n".join(ended) or "The magic there is too strong."


def blast(name, what):
    """Damage for everybody there, half for those who save."""
    def work(battle, caster, people):
        level, save = caster.body.character["level"], table(name)["save"]
        if "each_level" in table(name):
            dice, more = table(name)["each_level"]
            damage = sum(rules.roll(dice) + more for _ in range(level))
        else:
            damage = rules.roll(table(name).get("dice") or f"{level}{table(name)['damage']}")
        blows = [Harm(one.body, damage // 2 if save and battle.saves(one, save) else damage) for one in people]
        battle.harm(blows)
        if not people:
            return f"{what} But nobody is there."
        hurt = ", ".join(f"{one.name} {blow.damage}" for one, blow in zip(people, blows))
        return f"{what} {damage} damage{', half for those who save' if save else ''}.\n\n{hurt[0].upper()}{hurt[1:]}."
    return work


def haste(battle, caster, people):
    last(caster, people, "haste")
    return f"{names(people)[0].upper()}{names(people)[1:]}: the world slows down around them. From the next round on they walk twice as " \
           f"far and strike twice as often, for {numbers(caster, 'haste', 'rounds') - 1} rounds."


WORK = {"prayer": pray, "dispel magic": dispel, "fireball": blast("fireball", "The air itself burns!"), "haste": haste,
        "lightning bolt": blast("lightning bolt", "A white crack of thunder!"), "chant": chant, "hold person": hold, "invisibility": hide, "web": web, "mirror image": mirror, "stinking cloud": cloud,
        **{name: cure(name) for name in CURES}, "protective circle": circle, "hold monster": hold_any, "fear": frighten,
        "flame strike": blast("flame strike", "A column of fire comes down!"), "ice storm": blast("ice storm", "Hailstones as big as fists!"),
        "cone of cold": blast("cone of cold", "A white, biting wind!"), "bless": bless, "protection from evil": protect, "magic missile": missile,
        "sleep": sleep, "shield": shield, "burning hands": burn}
