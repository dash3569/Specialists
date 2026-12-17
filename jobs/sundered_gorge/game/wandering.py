"""Wandering monsters: when they turn up, who they are, where they stand, and what is left of them (no tkinter).

step_taken() counts the party's steps and says when somebody turns up. Noise (a fight, forcing a door) calls noise():
whoever heard it comes as soon as the party has taken another step. turn_up() makes the Band. The party can then hide(),
talk(), or fight() it, and settle() writes down how the fight ended. Clan members come out of a room's number (home), so
beating them thins that room out; when nobody is left there, that clan sends no more.
"""
import random

import rules_tables as rules
from battle import SPLIT, Battle, split
from creatures import residents
from fight import Hero, Monster, plural
from level import DOOR, DOORS, ROCK, WAYS, WAY_IN

NEAR, AHEAD = 2, 4               # cave squares around the party, and how far away a band turns up at most
CLOSEST = 3                      # a band never turns up nearer than this


class Band:
    """A few wanderers. members: [(their number in the home room or None, how they look)]. way: the cave squares from
    the party to them. squares: the cave squares where a fight would be."""
    def __init__(self, wander, members, way, squares):
        self.wander, self.members, self.way, self.squares = wander, members, way, squares
        self.back = None             # the cave square where the party ends up if it runs

    @property
    def name(self):
        count, kind = len(self.members), self.wander.kind
        return f"a {kind}" if count == 1 else f"{count} {plural(kind)}"


# ---------- when ----------
def rolls_one():
    return rules.roll(rules.WANDER_DIE) <= rules.WANDER_UP_TO


def step_taken(cave):
    """After a step: a Band if somebody turns up, else None."""
    if hunting(cave):
        listen(cave)
        if cave.noise >= rules.WYRM_COMES:
            band = turn_up(cave, cave.level.hunter)
            if band:
                cave.noise = rules.WYRM_ASLEEP
                return band
    for _ in range(2 if cave.creeping else 1):               # creeping takes twice as long
        cave.steps += 1
        if cave.steps % (rules.STEPS_PER_TURN * rules.WANDER_EVERY_TURNS) == 0 and rolls_one():
            if hunting(cave) and not cave.fooled and rules.percent(rules.WYRM_WARNS):     # only the sound of it, nearer than before
                cave.warning, cave.noise = True, min(rules.WYRM_COMES - 1, cave.noise + 1)
            else:
                cave.heard = True
    if not cave.heard:
        return None
    band = turn_up(cave)
    if band:
        cave.heard = False           # if there was no room for them here, they come a little later
    return band


def hunting(cave):
    """Something hunts by sound here, and it is still alive."""
    return bool(cave.level.hunter) and cave.level.hunter.home not in cave.beaten


def listen(cave, loud=0):
    """The hunter hears a step, or something loud (how much). A thief in front creeps best."""
    if cave.fooled > 0:
        cave.fooled -= not loud
        return
    if not loud:
        chance = rules.WYRM_HEARS_STEP if not cave.creeping else \
            rules.WYRM_HEARS_THIEF if cave.creeping == "thief" else rules.WYRM_HEARS_CREEPING
        loud = int(rules.percent(chance))
    cave.noise = min(rules.WYRM_COMES, cave.noise + loud)
    cave.quiet = 0 if loud else cave.quiet + 1
    if cave.quiet >= rules.WYRM_CALMS:
        cave.noise, cave.quiet = max(0, cave.noise - 1), 0


def how_near(cave):
    """(words for the screen, 0 to 3 for how bad it is)."""
    if cave.fooled:
        return "chasing a noise", 0
    if cave.noise < rules.WYRM_ASLEEP // 2:
        return "asleep", 0
    if cave.noise < rules.WYRM_ASLEEP:
        return "stirring", 1
    return ("listening", 2) if cave.noise < rules.WYRM_COMES - 2 else ("COMING", 3)


def noise(cave):
    """Something loud happened. True if somebody heard it and is on their way."""
    if hunting(cave):
        listen(cave, rules.WYRM_HEARS_NOISE)
    if rolls_one() and choices(cave):
        cave.heard = True
        return True
    return False


# ---------- who ----------
def at_home(cave, wander):
    """The numbers of those who are still in a band's home room, or None for creatures that belong to no room."""
    if wander.home is None:
        return None
    if wander.home in cave.beaten:
        return []
    return cave.present(wander.home)


def choices(cave):
    """The kinds that could still turn up."""
    master = cave.level.master
    over = master and master.room in cave.beaten         # then nobody who can be talked to is left to send
    return [one for one in cave.level.wandering if at_home(cave, one) != [] and not (cave.friends and one.talks) and not (over and one.talks and not one.home)]


def turn_up(cave, who=None):
    """A Band somewhere near the party, or None if there is no place or nobody left for it. who: only this Wander."""
    kinds, place = [who] if who else choices(cave), find_place(cave)
    if not kinds or not place:
        return None
    wander = random.choice(kinds)
    count, home = rules.roll(wander.count), at_home(cave, wander)
    if home is None:
        members = [(None, wander.look)] * count
    else:
        people = residents(cave.level, wander.home)
        members = [(n, people[n][1]) for n in random.sample(home, min(count, len(home)))]
    return Band(wander, members, *place)


# ---------- where ----------
def spread(cave, start, most):
    """{cave square: how many steps it is from start}, through open ground only, and never into a room where somebody
    lives."""
    homes = {group.room for group in cave.level.groups} - cave.beaten

    def free(spot):
        room = cave.level.room_at(*spot)
        return cave.looks_like(*spot) in ("open", "doorway") and not (room and room.name in homes)
    found, edge = ({start: 0} if free(start) else {}), [start]
    for n in range(1, most + 1):
        edge = [spot for x, y in edge for spot in ((x + dx, y + dy) for dx, dy in WAYS)] if found else []
        edge = [spot for spot in dict.fromkeys(edge) if spot not in found and free(spot)]
        found.update((spot, n) for spot in edge)
    return found


def find_place(cave):
    """(the way from the party to the band, the squares for a fight), or None if it is too cramped here."""
    ours = spread(cave, cave.at, AHEAD)
    distance = max(ours.values(), default=0)
    if distance < CLOSEST:
        return None
    spot = random.choice([one for one, steps in ours.items() if steps == distance])
    theirs = spread(cave, spot, AHEAD + NEAR)
    way = [cave.at]
    while way[-1] != spot:
        x, y = way[-1]
        way.append(min(((x + dx, y + dy) for dx, dy in WAYS), key=lambda one: theirs.get(one, 99)))
    squares = {one for one, steps in ours.items() if steps <= NEAR} | {one for one in ours if theirs.get(one, 99) <= NEAR} \
        | set(way)
    return way[1:], squares


def edges(cave, band):
    """(exits for the band, squares where the party gets away). See battle.ways_out()."""
    theirs = spread(cave, band.way[-1], 2 * (AHEAD + NEAR))
    ours = spread(cave, cave.at, 2 * (AHEAD + NEAR))
    exits, out = {}, set()
    for x, y in band.squares:
        beyond = [((x + dx, y + dy), (dx, dy)) for dx, dy in WAYS if (x + dx, y + dy) not in band.squares]
        beyond = [(spot, way) for spot, way in beyond if cave.level.tile(*spot) != ROCK and (
            cave.level.tile(*spot) not in DOORS or cave.level.tile(*spot) == DOOR or spot in cave.opened)]
        if ours[x, y] < theirs[x, y]:                        # behind the party: its own way out
            if beyond or cave.level.tile(x, y) == WAY_IN:
                out.add((x, y))
            continue
        for spot, (dx, dy) in beyond:
            exits.update({small: (spot, (dx, dy)) for small in split((x, y)) if (small[0] + dx, small[1] + dy) in split(spot)})
    return exits, out


# ---------- what the party does ----------
def hide():
    """Press against the wall and hope. True if they go by."""
    return rules.percent(rules.HIDE_CHANCE)


def speaker(heroes):
    """The one with the most charm of those on their feet."""
    return max((hero for hero in heroes if Hero(hero).standing), key=lambda hero: hero["abilities"]["CHA"])


def talk_chance(heroes):
    return rules.talk_chance(speaker(heroes)["abilities"]["CHA"])


def talk(heroes):
    """True if they let the party go in peace."""
    return rules.percent(talk_chance(heroes))


def fight(cave, band, heroes):
    """The Battle against a band, where the party stands now."""
    exits, out = edges(cave, band)
    kind, (x, y) = band.wander.kind, band.way[-1]
    foes = [(kind, look, x * SPLIT + i % 2, y * SPLIT + i // 2 % 2) for i, (_, look) in enumerate(band.members)]
    made = Battle(heroes, foes, {small for spot in band.squares for small in split(spot)}, split(cave.at), cave.level.low_roof,
                  exits, {small for spot in out for small in split(spot)}, cave.easy)
    band.back = min(out, key=lambda spot: (abs(spot[0] - cave.at[0]) + abs(spot[1] - cave.at[1]), spot)) if out else cave.at
    made.stone, made.wet = cave.level.stone, cave.level.water
    left = cave.survivors.get(band.wander.home, {})
    for (number, _), piece in zip(band.members, made.monsters):
        piece.number = number
        if number in left:                       # wounded in an earlier fight
            piece.body.set_health(*left[number])
    return made


def settle(cave, band, battle):
    """Those who fell or ran are gone from their room for now; the others go back to it, wounds and all."""
    cave.opened |= {spot for spot in battle.doors_used if cave.level.tile(*spot) == DOOR}
    home = band.wander.home
    if home:
        if home not in cave.survivors:
            everybody = {n: Monster(residents(cave.level, home)[n][0], cave.easy) for n in cave.present(home)}
            cave.survivors[home] = {n: (one.hp, one.max_hp) for n, one in everybody.items()}
        left = cave.survivors[home]
        for piece in battle.beaten + battle.fled:
            left.pop(piece.number, None)
        left.update(battle.survivors())
        if not left:
            del cave.survivors[home]
            cave.beaten.add(home)
    if battle.winner == "fled":
        cave.at = band.back
    cave.look()
