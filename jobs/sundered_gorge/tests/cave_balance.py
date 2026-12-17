"""How hard are the rolled caves? The pretend party of balance.py fights every room of many of them.

    python3 jobs/sundered_gorge/tests/cave_balance.py [CAVES] [easy]

Not one of the automatic tests. For each level: how often it wins an ordinary room and a master's room when it is rested, how often it
gets through a whole floor in one go, and which masters and troops are the hardest.
"""
import random
import sys
from collections import defaultdict

import balance
import rolled_cave
import rules_tables as rules

READY = {"cleric": ["cure light wounds", "hold person", "prayer", "cure serious wounds", "flame strike"],
         "magic-user": ["magic missile", "sleep", "web", "stinking cloud", "fireball", "ice storm", "cone of cold", "hold monster"]}


def party_of(level):
    heroes = balance.grown(level)
    for hero in heroes:
        for thing in hero["weapons"] + hero["armour"]:
            thing["magic"] = max(thing["magic"], 1 + (level >= 8))
    return heroes


def main():
    many = next((int(one) for one in sys.argv[1:] if one.isdigit()), 12)
    easy = "easy" in sys.argv
    balance.READY = {job: balance.READY[job] + READY[job] for job in READY}
    random.seed(1)
    who = defaultdict(list)
    for level in range(rules.MAX_LEVEL, rules.TOP_LEVEL + 1):
        rooms, masters, floors, dead = [], [], [], 0
        for seed in range(many):
            for floor in rolled_cave.levels(rolled_cave.roll(level, 1000 * level + seed)):
                living = sorted({group.room for group in floor.groups}, key=lambda room: bool(floor.master) and room == floor.master.room)
                for room in living:
                    heroes = party_of(level)
                    won = balance.fight(floor, room, heroes, easy=easy).winner == "heroes"
                    dead += sum(hero["condition"] == "dead" for hero in heroes)
                    last = bool(floor.master) and room == floor.master.room
                    (masters if last else rooms).append(won)
                    who[level, last, " + ".join(rolled_cave.describe(floor)[room])].append(won)
                heroes, through = party_of(level), True
                for room in living:
                    if balance.fight(floor, room, heroes, easy=easy).winner != "heroes":
                        through = False
                        break
                    for healer in heroes:
                        if healer["class"] == "cleric" and healer["condition"] == "alive":
                            while any(balance.spells.heal_outside(healer, one) for one in sorted(heroes, key=lambda one: one["hit_points"])):
                                pass
                floors.append(through)
        print(f"level {level}: a room {100 * sum(rooms) // len(rooms)}% of {len(rooms)}, the master {100 * sum(masters) // len(masters)}% of {len(masters)}, "
              f"a whole floor in one go {100 * sum(floors) // len(floors)}%, dead in each fight {dead / (len(rooms) + len(masters)):.2f}", flush=True)
    print("lost most often:")
    for (level, last, people), won in sorted(who.items(), key=lambda one: sum(one[1]) - len(one[1]))[:24]:
        print(f"  level {level}{' master' if last else ''}: {people}: won {sum(won)} of {len(won)}")


if __name__ == "__main__":
    main()
