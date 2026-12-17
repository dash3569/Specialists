"""How the monsters think (no tkinter). battle.py asks; nothing here changes the fight.

Beasts go for whoever is nearest. Everybody else picks the blow most likely to hurt: a back that is turned, poor armour,
somebody nearly down, or a hero their friends are already fighting. Nobody takes a way that gives a hero a free swing,
unless their nerve has broken: then they run for a way out of the room, whatever it costs.
"""
import rules_tables as rules
from fight import harder_to_hit

NEARLY_DOWN = 3          # hit points
WORTH = {"nearly down": .25, "a friend beside them": .08, "the same one again": .1}


def choose(battle, piece, held=True):
    """(the hero to strike, the way to a square next to them), or (None, the way closer).
    held=False: as if no fighter held the line."""
    best = None
    if piece.body.kind.bow:                      # archers stand and shoot, unless somebody is on top of them
        seen = battle.targets(piece)
        if seen and not any(hero.at in battle.steps_from(piece.at) for hero in seen):
            return max(seen, key=lambda hero: (worth(battle, piece, hero, piece.at), -hero.body.character["hit_points"])), []
    for spot, way in {piece.at: [], **battle.safe_ways(piece, held)}.items():
        beside = battle.steps_from(spot)
        for hero in battle.heroes:
            if hero.standing and hero.at in beside and not battle.falling(hero):
                value = (worth(battle, piece, hero, spot), -len(way))
                if best is None or value > best[0]:
                    best = value, hero, way
    return best[1:] if best else (None, closer(battle, piece))


def worth(battle, piece, hero, spot):
    if piece.body.kind.sort is None:             # a beast: only the length of the way counts
        return 0
    character, rear = hero.body.character, battle.behind(hero, spot, piece)
    armour, magic = character.armour_class(from_behind=rear), battle.magic(piece, hero)
    if magic["shielded"]:
        armour = min(armour, rules.SPELL_NUMBERS["shield"]["armour_class"])
    bonus = magic["extra"] + harder_to_hit(character, piece.body.kind) + (rules.ATTACK_MODIFIERS["rear attack"] if rear else 0) \
        + (rules.ATTACK_MODIFIERS["target invisible"] if magic["invisible"] else 0)
    needed = rules.to_hit_needed("fighter", piece.body.level, armour) - bonus
    value = min(1, max(0, (21 - needed) / 20))
    if character["hit_points"] <= NEARLY_DOWN:
        value += WORTH["nearly down"]
    if hero is piece.foe:
        value += WORTH["the same one again"]
    return value + WORTH["a friend beside them"] * sum(
        friend is not piece and friend.at in battle.steps_from(hero.at) for friend in battle.monsters)


def closer(battle, piece):
    """Towards the nearest hero, going round friends who are in the way if that can be done."""
    heroes = [hero.at for hero in battle.heroes if hero.standing and not battle.falling(hero)]
    friends = {friend.at for friend in battle.monsters if friend is not piece}
    away = battle.away_from(heroes, friends)
    if piece.at not in away:
        return battle.way_closer(piece)
    ways = {piece.at: [], **battle.safe_ways(piece)}
    return min(ways.items(), key=lambda one: (away.get(one[0], 999), len(one[1])))[1]


def shrink(battle, piece):
    """The way to the square farthest from every hero."""
    away = battle.away_from([hero.at for hero in battle.heroes if hero.standing])
    ways = {piece.at: [], **battle.ways(piece)}
    return max(ways.items(), key=lambda one: (away.get(one[0], 0), -len(one[1])))[1]
