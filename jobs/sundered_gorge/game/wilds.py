"""The wilds between Thornwatch and the gorge: the road, the hours, the weather of fortune (no tkinter). wilds_screen.py shows it.

Adventure.place is where the party is and Adventure.hour the time of day. Adventure.done holds what has happened out here:
"gang" (the toll gang at the ford is beaten), "spiders" (the wood is safe), "grave" (the pilgrim has been found).
"""
import random

import rules_tables as rules
import wandering
from battle import Battle, far
from fight import Hero
from level import Wander

TOWN, FORD, GORGE, WOOD, MARSH = "Thornwatch", "Blackwater", "The Gorge", "Weeping Wood", "Marsh"
ROADS = {frozenset((TOWN, FORD)): 2, frozenset((FORD, GORGE)): 2, frozenset((FORD, WOOD)): 1, frozenset((TOWN, MARSH)): 2,
         frozenset((FORD, MARSH)): 2}
SECRET_ROAD = frozenset((MARSH, GORGE)), 3               # only with the Mire-folk's guide
NAMES = {TOWN: "Thornwatch", FORD: "the ford", GORGE: "the gorge", WOOD: "the wood", MARSH: "the marsh"}
ORDER = (GORGE, FORD, WOOD, MARSH, TOWN)

ARRIVE = {
    TOWN: "The walls of Thornwatch. From here they look higher than from the inside.",
    FORD: "The road goes down to the Blackwater, and stepping stones lead across.",
    GORGE: "The hills split open ahead. Smoke drifts from the caves, and a cold green light burns high up on the right.",
    WOOD: "Moss hangs from the trees like wet hair. Nothing sings here.",
    MARSH: "Reeds, higher than a man. The path bends, and bends again, and ends at a low mound with two green lamps.",
}
GANG_TEXT = "A pole lies across the road. Men in old army coats get up from a fire. \"Toll,\" says the one with the helmet. \"{toll} " \
            "gold, and you may cross till dark. Or swim.\""

# Who may turn up on the road: (lowest level, highest level of the party, only here or None, Wander)
ANY = (
    (1, 2, None, Wander("wild dog", "1d4+1", None, "dog", None, False)),
    (1, 3, None, Wander("deserter", "1d3", None, "deserter sword", "3d6", True)),
    (3, 99, None, Wander("wolf", "1d4+2", None, "wolf", None, False)),
    (2, 99, GORGE, Wander("grenn raider", "1d4+1", None, "grenn blade", "2d6", True)),
    (3, 99, GORGE, Wander("tusk brute", "1d3", None, "tusk club", "3d6", True)),
    (3, 99, WOOD, Wander("giant spider", "1d3", None, "spider", None, False)),
    (7, 99, None, Wander("ember hound", "1d3+1", None, "ember hound", None, False)),             # they came out of the crack
    (7, 99, GORGE, Wander("deep marauder", "1d4+1", None, "deep marauder", "4d10", True)),
)
CLAN = {"grenn raider": "The Grenn Caves", "tusk brute": "The Tusk Hall"}      # none are left once that lair is beaten
QUIET = (
    "A hawk keeps you company for a while.",
    "You pass a milestone. Somebody has scratched out the number.",
    "Far away, somebody is chopping wood. It stops when you stop.",
    "Wagon tracks turn off the road here, and don't come back.",
    "The grass has been flattened in a circle. Nobody says anything about it.",
    "A pedlar shares the road with you for a mile, and talks for two.",
)


# ---------- time ----------
def clock(hour):
    return f"{int(hour) % 24}:{int(hour * 60) % 60:02}"


def dark(game):
    return not rules.GATE_OPENS <= game.hour < rules.GATE_SHUTS


def pass_time(game, hours):
    game.hour += hours
    if game.hour >= 24:
        game.hour -= 24
        game.day += 1


def visit_hours(steps):
    """How long a visit to a lair took."""
    return max(1, round(steps / rules.STEPS_PER_HOUR * 2) / 2)


# ---------- roads ----------
def ways(game):
    """{place: hours} that can be reached from here."""
    found = {}
    for pair, hours in [*ROADS.items(), *([SECRET_ROAD] if "guide" in game.done else [])]:
        if game.place in pair:
            (there,) = pair - {game.place}
            found[there] = hours
    return {place: found[place] for place in ORDER if place in found}


def party_level(game):
    return round(sum(hero["level"] for hero in game.heroes) / len(game.heroes))


def journey(game, there):
    """Walk to a place. Returns (words about the road, a Wander with how many of them, or None). The party is there afterwards."""
    here, hours = game.place, ways(game)[there]
    meets = rules.roll(rules.ROAD_DIE) <= (rules.ROAD_UP_TO_DARK if dark(game) else rules.ROAD_UP_TO)
    pass_time(game, hours)
    game.place = there
    return random.choice(QUIET), somebody(game, (here, there)) if meets else None


def somebody(game, near=()):
    """(Wander, how many) that may turn up near these places."""
    level, seen = party_level(game), []
    for least, most, only, wander in ANY:
        if least <= level <= most and (only is None or only in near) and CLAN.get(wander.kind) not in game.broken:
            seen.append(wander)
    wander = random.choice(seen)
    return wander, rules.roll(wander.count)


# ---------- the toll gang ----------
GANG = [("deserter sergeant", "sergeant")] + [("deserter", "deserter sword"), ("deserter", "deserter bow")] * 2


def toll_due(game):
    return game.place == FORD and "gang" not in game.done and game.toll_day != game.day


def pay_toll(game):
    import shop
    if not shop.pay(game.heroes, rules.TOLL, game.heroes[0]):
        return False
    game.toll_day = game.day
    return True


def talk_past(game):
    """(who talks, the d100 roll, the chance). It opens the road for today."""
    speaker, rolled = wandering.speaker(game.heroes), rules.roll("1d100")
    chance = rules.talk_chance(speaker["abilities"]["CHA"])
    if rolled <= chance:
        game.toll_day = game.day
    return speaker, rolled, chance


def sneak_past(game):
    """(the thief or None, the roll, the chance). It is easier in the dark."""
    able = [one for one in game.heroes if Hero(one).standing and one.thief_skill("move quietly")]
    if not able:
        return None, 0, 0
    thief = max(able, key=lambda one: one.thief_skill("move quietly"))
    chance = min(95, thief.thief_skill("move quietly") + rules.SNEAK_BONUS + (rules.SNEAK_BONUS if dark(game) else 0))
    rolled = rules.roll("1d100")
    if rolled <= chance:
        game.toll_day = game.day
    return thief, rolled, chance


# ---------- the Weeping Wood ----------
SPIDERS = [("giant spider", "spider")] * 4
PILGRIM = [("risen pilgrim", "risen")]


def pray(game):
    """Say a prayer at the grave: the pilgrim gives what they carried, gladly."""
    import items
    game.done.add("grave")
    people = game.learners()
    return items.find(people, "relic") if people else "You leave the pilgrim in peace."


# ---------- nights outside ----------
def camp(game):
    """Sleep under the sky until morning. Returns (lines of words, (Wander, how many) who came in the night, or None)."""
    import items
    eaters = [hero for hero in game.heroes if hero["condition"] == "alive"]
    fed = items.count(game.heroes, "rations") >= len(eaters)
    if game.hour >= rules.GATE_OPENS:
        game.day += 1
    game.hour = rules.GATE_OPENS
    if fed:
        for _ in eaters:
            items.use_up(game.heroes, "rations")
        for hero in eaters:
            hero["hit_points"] = min(hero["max_hit_points"], hero["hit_points"] + rules.HEALED_PER_DAY)
            hero["spells_prepared"] = list(game.spells[hero["id"]])
        words = ["You share out the rations and take turns at the fire. In the morning every spell is ready again."]
    else:
        words = [f"There aren't enough rations ({len(eaters)} are needed). Nobody sleeps well on an empty stomach: no spells come "
                 "back, and nobody heals."]
    game.refill()
    came = rules.roll(rules.ROAD_DIE) <= rules.CAMP_UP_TO
    return words, somebody(game, (game.place,)) if came else None


# ---------- fights under the sky ----------
WIDE, DEEP = 14, 10


def field(seed=None):
    """(squares, where the party starts, exits for the enemies, the way out for the party): open ground with trees and rocks."""
    rng = random.Random(seed) if seed is not None else random
    start = [(x, y) for y in (DEEP - 3, DEEP - 2) for x in (WIDE // 2 - 1, WIDE // 2)]
    squares = {(x, y) for x in range(WIDE) for y in range(DEEP)}
    for _ in range(9):
        spot = rng.randrange(1, WIDE - 1), rng.randrange(1, DEEP - 3)
        near = {(spot[0] + a, spot[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
        if near <= squares and min(far(spot, one) for one in start) > 1:          # they never touch, so nobody is shut in
            squares.discard(spot)
    exits = {(x, 0): ((x, -1), (0, -1)) for x in range(WIDE)}
    return squares, start, exits, {(x, DEEP - 1) for x in range(WIDE)}


def battle(game, foes):
    """foes: [(kind, look)]."""
    squares, start, exits, out = field()
    middle = WIDE // 2
    places = [(kind, look, middle + (i + 1) // 2 * (-1) ** i * 2, 2 + i % 2) for i, (kind, look) in enumerate(foes)]
    made = Battle(game.heroes, places, squares, start, False, exits, out, game.easy)
    made.outdoors = "night" if dark(game) else "day"
    return made


def after(game, fight, gold=None):
    """What the party gets from a fight out here, in lines of words."""
    words = game.learn_from(fight)
    if fight.winner == "heroes" and gold and fight.beaten:
        found = rules.roll(gold)
        game.loot += found
        words.append(f"In their pockets: {found} gold.")
    return words
