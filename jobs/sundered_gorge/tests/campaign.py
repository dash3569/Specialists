"""Does the whole adventure add up? A pretend party plays it from the first day: every room of every lair, resting in between.

    python3 jobs/sundered_gorge/tests/campaign.py [TIMES] [easy]

Not one of the automatic tests. It shows the level each lair is reached at, and how often the party had to be carried home. It fights
room by room like balance.py (no traps, wanderers or talking), buys armour when it can, and sleeps after every fight that hurt it.
"""
import random
import sys

import balance
import party
import rolled_cave
import rules_tables as rules
from adventure import Adventure
from lairs import LAIRS
from shrine import CRYPTS, DROWNED_LEVEL

ORDER = [level for level, _ in LAIRS] + [CRYPTS, DROWNED_LEVEL]


def rest(game):
    game.raise_dead()
    game.back_to_town()
    game.rest()
    while game.ready_to_rise():
        game.night()
        game.level_up()
    for hero in game.heroes:                                 # the pretend player prepares what it knows how to use
        known = [name for name in balance.READY.get(hero["class"], ())]
        if hero["class"] == "magic-user":
            hero["spells_known"] = list(dict.fromkeys(hero["spells_known"] + known[:2 * hero.spell_slots().count(0) or len(known)]))
        ready = []
        for place, many in enumerate(hero.spell_slots(), 1):
            mine = [name for name in known if rules.SPELLS[name]["level"] == place and name in balance.spells.choices(hero)]
            ready += [mine[n % len(mine)] for n in range(many)] if mine else []
        if ready:
            hero["spells_prepared"] = ready
        if hero["class"] in ("fighter", "cleric") and hero["gold"] >= 400:
            for thing in hero["armour"]:
                if "shield" not in thing["name"] and thing["name"] != "plate mail":
                    thing["name"], hero["gold"] = "plate mail", hero["gold"] - 400


def play(easy):
    game, out = Adventure(party.ready_made(), easy), []
    for level in ORDER:
        rest(game)
        begins, lost = "/".join(str(hero["level"]) for hero in game.heroes), 0
        cave = game.cave_of(level)
        rooms = sorted(dict.fromkeys(group.room for group in level.groups if group.fights), key=lambda room: room == level.master.room)
        for room in rooms:
            for _ in range(12):
                battle = balance.fight(level, room, game.heroes, easy=easy)
                game.learn_from(battle)
                if battle.winner == "heroes":
                    cave.beaten.add(room)
                    game.pick_up(cave, room)
                    break
                lost += 1
                game.back_to_town(carried=True)
                rest(game)
            game.master_beaten(cave)
            rest(game)
        for find in level.finds:
            if find.where not in level.rooms:
                game.pick_up(cave, find.where)
        out.append((level.name, begins, lost))
    rest(game)
    game.done.add("heroes")                                  # and then the caves behind the crack
    for number in range(1, 7):
        rest(game)
        begins, lost = "/".join(str(hero["level"]) for hero in game.heroes), 0
        rolled_cave.find(game, random.random())
        for level in rolled_cave.levels(game.rolled):
            cave = game.cave_of(level)
            for room in sorted({group.room for group in level.groups}, key=lambda room: bool(level.master) and room == level.master.room):
                for _ in range(12):
                    battle = balance.fight(level, room, game.heroes, easy=easy)
                    words = game.after_fight(cave, room, battle, cave.at) if battle.winner == "heroes" else game.learn_from(battle)
                    if words is not None and battle.winner == "heroes":
                        break
                    lost += 1
                    game.back_to_town(carried=True)
                    rest(game)
                rest(game)
            for find in level.finds:
                if find.where not in level.rooms:
                    game.pick_up(cave, find.where)
        out.append((f"rolled cave {number}", begins, lost))
        if rolled_cave.cleared(game):
            rolled_cave.leave_for_good(game)
    rest(game)
    out.append(("the end", "/".join(str(hero["level"]) for hero in game.heroes), game.day))
    return out


if __name__ == "__main__":
    random.seed(2)
    times = next((int(one) for one in sys.argv[1:] if one.isdigit()), 5)
    games = [play("easy" in sys.argv) for _ in range(times)]
    for steps in zip(*games):
        print(f"{steps[0][0]:22}", "  ".join(f"{levels} ({number})" for _, levels, number in steps))
    print("(fighter/cleric/magic-user/thief on arrival, and how often they were carried home; at the end: the day)")
