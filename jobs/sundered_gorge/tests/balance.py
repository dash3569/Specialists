"""How hard is each room? A pretend party of the ready-made heroes fights every room of a lair many times, each time rested.

    python3 jobs/sundered_gorge/tests/balance.py [LEVEL] [TIMES] [easy]        (no LEVEL: the level each lair is meant for)

Not one of the automatic tests. The pretend player is simple: it helps those who are down, casts at whoever is there, and
otherwise hits the nearest. A real player who thinks does better. It wears plain plate and +1 weapons from the third level on.
"""
import copy
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game"))
import party  # noqa: E402
import rules_tables as rules  # noqa: E402
import spells  # noqa: E402
import turning  # noqa: E402
from adventure import Adventure, Cave  # noqa: E402
from battle import Battle, far, ground, split, ways_out  # noqa: E402
from creatures import residents  # noqa: E402
from lairs import LAIRS  # noqa: E402

READY = {"cleric": ["cure light wounds", "cure light wounds", "cure light wounds", "hold person", "hold person", "prayer"],
         "magic-user": ["sleep", "magic missile", "stinking cloud", "web", "fireball"]}


def grown(level):
    """The ready-made party at a level, with the gear it would have by then."""
    heroes = party.ready_made()
    game = Adventure(heroes)
    if level > rules.MAX_LEVEL:
        game.done.add("heroes")
    for hero in heroes:
        hero["experience"] = max(hero["experience"], rules.XP_FOR_LEVEL[hero["class"]][level - 1])
    while game.ready_to_rise():
        game.level_up()
    for hero in heroes:
        known = [name for name in READY.get(hero["class"], ()) if name in spells.CHOOSE]
        if hero["class"] == "magic-user":
            hero["spells_known"] = list(dict.fromkeys(hero["spells_known"] + [name for name in known if rules.SPELLS[name]["level"]
                                                      <= sum(map(bool, hero.spell_slots()))]))
        slots, ready = hero.spell_slots(), []
        for place, many in enumerate(slots, 1):
            mine = [name for name in known if rules.SPELLS[name]["level"] == place and name in spells.choices(hero)]
            ready += [mine[n % len(mine)] for n in range(many)] if mine else []
        hero["spells_prepared"] = ready
        hero["hit_points"] = hero["max_hit_points"]
        if level >= 3:
            for weapon in hero["weapons"]:
                weapon["magic"] = max(1, weapon["magic"])
            if hero["class"] in ("fighter", "cleric"):
                for thing in hero["armour"]:
                    if thing["name"] not in ("shield",) and "shield" not in thing["name"]:
                        thing["name"] = "plate mail"
        if level >= 3 and hero["class"] in ("fighter", "cleric"):
            hero.give_item("healing potion", 1)
    return heroes


def act(battle):
    """One hero's turn."""
    piece = battle.active
    down = [one for one in battle.heroes if one.body.unconscious and one.body.bleeding]
    if spells.potion_for(battle, piece) in down:
        spells.drink(battle, piece)
        return
    if not spells.why_not(piece):
        for name in ("cure critical wounds", "cure serious wounds", "cure light wounds", "ice storm", "fireball", "flame strike", "hold monster", "cone of cold", "prayer", "stinking cloud", "web", "hold person", "sleep", "magic missile"):
            if name not in spells.prepared(piece) or name in spells.CURES and not down and piece.body.character["hit_points"] > 6:
                continue
            spots = sorted(spells.aims(battle, piece, name))
            best = max(spots, key=lambda spot: len(spells.touched(battle, piece, name, spot)), default=None)
            if name in spells.AT_EVERYBODY:                   # only where no friend stands
                spots = [spot for spot in spots if all(one.side == "monsters" for one in spells.touched(battle, piece, name, spot))]
                best = max(spots, key=lambda spot: len(spells.touched(battle, piece, name, spot)), default=None)
            if name != "prayer" and (best is None or not spells.touched(battle, piece, name, best)):
                continue
            if name in ("stinking cloud", "web", "hold person", "sleep"):
                foes = [foe for foe in spells.touched(battle, piece, name, best) if not foe.helpless]
                if not foes or name == "sleep" and (foes[0].body.kind.hd > 4):
                    continue
            spells.cast(battle, piece, name, best)
            return
    if not turning.why_not(battle, piece) and sum(foe.body.kind.undead > 0 and not foe.fleeing for foe in battle.monsters) > 1:
        turning.turn(battle, piece)
        return
    tend = battle.tendable(piece)
    if tend and not piece.swings:
        battle.tend(piece, tend[0] if isinstance(tend, list) else tend)
        return
    for swap in (False, True):
        for foe in sorted((foe for foe in battle.monsters if not battle.falling(foe)), key=lambda foe: far(foe.at, piece.at)):
            way = battle.way_to(piece, foe)
            if way is None or battle.risk(piece, way):
                continue
            battle.walk(piece, way)
            if battle.active is piece and foe.standing and not battle.why_not(piece, foe):
                battle.attack(piece, foe)
                return
        if battle.active is not piece or piece.swings:
            return
        if not swap and not battle.swap(piece):
            break
    way = battle.way_closer(piece)
    if way:
        battle.walk(piece, way)
    if battle.active is piece and battle.turn == "heroes":
        battle.end(piece)


def fight(level_map, room, heroes, scouted=False, easy=False):
    cave = Cave(level_map, easy)
    x0, y0, x1, y1 = level_map.rooms[room].corners
    cave.opened = set(level_map.squares("DJLS"))
    door = [spot for spot in level_map.reach(shut="") if not (x0 <= spot[0] <= x1 and y0 <= spot[1] <= y1)
            and any(x0 <= spot[0] + a <= x1 and y0 <= spot[1] + b <= y1 for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)))]
    came = min(door, key=lambda spot: (abs(spot[0] - level_map.start[0]) + abs(spot[1] - level_map.start[1]), spot))
    squares, start = ground(cave, room, came)
    exits, out = ways_out(cave, room, came)
    foes = [(kind, look, round(x * 2), round(y * 2)) for kind, look, x, y in residents(level_map, room)]
    battle = Battle(heroes, foes, squares, start, level_map.low_roof, exits, out, easy)
    battle.scouted = scouted
    return play_out(battle)


def trip(level_map, rooms, level, easy=False):
    """Several rooms one after the other, with no rest between: the party drinks its potions and prays for healing. Returns the number won."""
    heroes = grown(level)
    for done, room in enumerate(rooms):
        if fight(level_map, room, heroes, easy=easy).winner != "heroes":
            return done
        for healer in heroes:
            if healer["class"] == "cleric" and healer["condition"] == "alive":
                while any(spells.heal_outside(healer, one) for one in sorted(heroes, key=lambda one: one["hit_points"])):
                    pass
        if any(hero["condition"] == "dead" for hero in heroes):
            return done + .5
    return len(rooms)


def play_out(battle):
    battle.begin()
    for _ in range(3000):
        if battle.turn == "over":
            break
        if battle.turn == "monsters":
            piece = battle.monster_moves()[0]
            battle.monster_strikes(piece)
        else:
            act(battle)
    return battle


def main():
    numbers = [int(one) for one in sys.argv[1:] if one.isdigit()]
    easy, times = "easy" in sys.argv, numbers[1] if len(numbers) > 1 else 100
    random.seed(1)
    for place, (level_map, _) in enumerate(LAIRS, 1):
        level = numbers[0] if numbers and numbers[0] else place
        print(f"{level_map.name}, a party of level {level}:")
        for room in dict.fromkeys(group.room for group in level_map.groups if group.fights):
            for scouted in (False, True) if room == (level_map.master and level_map.master.room) else (False,):
                won = down = dead = rounds = 0
                for _ in range(times):
                    heroes = copy.deepcopy(grown(level))
                    battle = fight(level_map, room, heroes, scouted, easy)
                    won += battle.winner == "heroes"
                    rounds += battle.round
                    down += sum(hero["hit_points"] <= 0 for hero in heroes)
                    dead += sum(hero["condition"] == "dead" for hero in heroes)
                print(f"  {room + (' (surprised)' if scouted else ''):34} won {100 * won // times:3}%   "
                      f"down {down / times:.1f}   dead {dead / times:.1f}   rounds {rounds / times:.0f}")


if __name__ == "__main__":
    main()
