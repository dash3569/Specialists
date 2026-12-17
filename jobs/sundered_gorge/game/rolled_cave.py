"""The cave behind the crack in the gorge: rolled whole when the party first walks in (no tkinter).

roll(party's level) makes a plan: nothing but words, numbers and tuples, so it goes into the saved game as it is
(Adventure.rolled) and the cave stays the same even if the tables here change later. levels(plan) makes Level objects out of it.
The tables follow the book's "Random Dungeon Generation" (sizes, number of exits, room contents, treasure, stairs), changed where
the game needs it: everything fits on the map, every floor can be walked to its end, and the treasure has limits.
"""
import random
from functools import lru_cache
from heapq import heappop, heappush

import rules_tables as rules
from fight import MONSTERS, plural
from level import WAYS, Find, Group, Level, Master, Room, Thing, Trap, Wander

WIDE, HIGH = 27, 19              # like the other lairs
ROCK, OPEN = "#", "."

# ---------------------------------------------------------------- the tables
# (highest roll of d20, size in squares of 10 ft). The book's smallest rooms are too small to fight in.
CHAMBERS = ((4, (3, 3)), (6, (3, 3)), (8, (4, 4)), (10, (3, 4)), (13, (4, 3)), (15, (5, 4)), (17, (6, 4)), (20, (5, 5)))
EMPTY, FOES, FOES_AND_TREASURE, TRICK, TREASURE = "empty", "foes", "foes and treasure", "trick", "treasure"
CONTENTS = ((7, EMPTY), (11, FOES), (17, FOES_AND_TREASURE), (19, TRICK), (20, TREASURE))     # 18, stairs, is done apart
DOOR_KINDS = ((9, "D"), (12, "J"), (20, OPEN))
# treasure: (highest roll of d20, dice of gold for each level of the cave)
GOLD = ((5, "2d10"), (10, "3d10+10"), (14, "4d10+20"), (17, "5d10+30"), (20, "6d10+60"))
MAGIC = ((9, "potion"), (12, "scroll"), (16, "good"), (20, "oil"))

# Who lives there. cost: how hard one is, next to the others. A theme is (words for the name, stone, roof, evil, troops, masters, wanderers).
# troops: (from which cave level, up to which, ((kind, part of the cost), ...), what is seen on walking in)
COST = {"risen guard": 4, "barrow dead": 6, "barrow knight": 15, "grave-eater": 5, "ash-wraith": 11, "hollow king": 36, "pale swimmer": 7,
        "deep marauder": 6, "deep archer": 5, "deep warlock": 22, "horned brute": 11, "horned lord": 34, "ember hound": 7, "glass spider": 8,
        "stone-back": 14, "cinder-wyrm": 42, "tusk brute": 5, "cave-boar": 8, "lantern guard": 4}
THEMES = {
    "dead": (("Ashen", "Silent", "Sunken", "Crowned"), (112, 110, 124), 1.5, True, (
        (6, 7, (("risen guard", 1),), "Old soldiers stand in a row, as if somebody had just said: wait here."),
        (6, 8, (("barrow dead", .7), ("grave-eater", .3)), "Something is being eaten. It stops, and the eaters look round."),
        (6, 10, (("ash-wraith", 1),), "The air is full of ash. Then the ash has hands."),
        (7, 8, (("barrow knight", .6), ("risen guard", .4)), "A knight with no face draws a sword, and his men fall in behind him."),
        (8, 10, (("ash-wraith", .5), ("barrow knight", .5)), "Cold comes off the walls like breath. The torch burns blue."),
        (8, 10, (("barrow knight", 1),), "Knights stand along both walls, with room for you to walk between them. Nobody is that stupid."),
        (9, 10, (("hollow king", .4), ("barrow knight", .6)), "A small king with a small crown. He was never buried with the great ones, and it still hurts."),
    ), (("hollow king", "barrow knight", "On a throne of shields sits a king with nothing behind his eyes. \"Kneel,\" he says. It echoes for a long time.",
         "The crown rolls over the floor and comes to rest. Nobody picks it up."),
        ("hollow king", "ash-wraith", "A crowned thing stands in a ring of ash and counts its court. You seem to be on the list.",
         "The king falls apart like an old curtain, and the ash settles.")), (("risen guard", "1d4+1"), ("ash-wraith", "1d2"))),
    "deep folk": (("Violet", "Hidden", "Whispering", "Grey"), (102, 90, 122), 1.4, True, (
        (6, 7, (("deep marauder", 1),), "Pale people in violet look up from a map. It is a map of Thornwatch."),
        (6, 8, (("deep archer", .5), ("deep marauder", .5)), "Violet eyes in the dark, and then the creak of bows."),
        (6, 10, (("glass spider", 1),), "Webs like window glass, from wall to wall. What made them is at home."),
        (7, 10, (("deep warlock", .6), ("deep marauder", .4)), "Someone in a long robe is drawing a circle on the floor. \"Not yet,\" they say, annoyed."),
        (8, 10, (("glass spider", .6), ("deep marauder", .4)), "Riders are putting saddles on spiders. They are nearly done."),
        (8, 10, (("deep warlock", 1),), "People with staffs sit in a ring, humming one note. It stops, and they all look at you."),
        (9, 10, (("deep warlock", .5), ("stone-back", .5)), "Somebody in a robe snaps their fingers, and the boulders get up."),
    ), (("deep warlock", "deep marauder", "A table of black stone, and a whole council round it. The one with the staff sighs. \"Upstairs people.\"",
         "The violet light goes out, all through the caves."),
        ("deep warlock", "glass spider", "A warlock sits in the middle of a web as big as a sail, and is not caught in it at all.",
         "The staff breaks, and every web in the cave falls like rain.")), (("deep marauder", "1d3"), ("glass spider", "1d2"))),
    "fire": (("Burning", "Cinder", "Red", "Smoking"), (98, 84, 84), 1.8, False, (
        (6, 7, (("ember hound", 1),), "A heap of glowing coals gets up, shakes itself, and shows its teeth."),
        (6, 10, (("horned brute", 1),), "Horned giants sit round a forge. They are not making anything. They just like the heat."),
        (6, 10, (("stone-back", 1),), "The boulders here have moss on their shoulders. Then they have shoulders."),
        (7, 10, (("horned brute", .6), ("ember hound", .4)), "A brute with a whip, and a pack on chains. He lets go of the chains."),
        (8, 10, (("stone-back", .6), ("ember hound", .4)), "Stone steps forward on one side of the cave, and fire on the other."),
        (9, 10, (("horned lord", .4), ("horned brute", .6)), "A horned lord in a tin crown is holding court. He would like to be a great one."),
        (9, 10, (("cinder-wyrm", .5), ("ember hound", .5)), "A young wyrm, only as big as a barn, with hounds asleep along its side. None of them is asleep now."),
    ), (("cinder-wyrm", "", "The cave is as warm as an oven, and the hill of gold in the middle is breathing. One eye opens.",
         "The fire in its throat goes out with a sigh. It is the biggest thing any of you has ever seen lie still."),
        ("horned lord", "horned brute", "The lord of the horned ones wears a crown, and has bent it to fit over the horns. Nobody laughs.",
         "The horned lord falls, and dust comes down from the roof.")), (("ember hound", "1d3"), ("horned brute", "1d2"))),
    "stone": (("Broken", "Echoing", "Crooked", "Nameless"), (126, 118, 104), 2.0, False, (
        (6, 10, (("stone-back", 1),), "A wall gets up and turns round."),
        (6, 7, (("tusk brute", .6), ("cave-boar", .4)), "Tusks, a long way from home, with a boar on a rope. \"Our cave,\" says one. \"Now.\""),
        (6, 9, (("glass spider", 1),), "Something clicks overhead, like glasses on a tray."),
        (7, 10, (("horned brute", 1),), "Horned shapes are throwing rocks at a mark on the wall. They are glad of a better one."),
        (8, 10, (("stone-back", .5), ("horned brute", .5)), "A giant with horns leans on a boulder. The boulder leans back."),
        (9, 10, (("horned lord", .4), ("stone-back", .6)), "A horned lord is stacking stones, and the stones are helping."),
    ), (("horned lord", "stone-back", "Two pillars hold up the roof, and between them sits a horned lord. Then the pillars let go of the roof.",
         "The horned lord falls, and the stones are only stones again."),
        ("horned lord", "tusk brute", "A great horned thing is teaching Tusks to march. It is not going well, and it is in no mood for guests.",
         "The horned lord falls. The Tusks, if there are any left, will tell nobody.")), (("stone-back", "1d2"), ("tusk brute", "1d3"))),
}
GUARDS = 6                       # at most so many round a master
SECOND_WORDS = ("Hollow", "Deeps", "Halls", "Ways", "Vaults", "Galleries")
FLOORS = ("", ", second floor", ", third floor")
# (the name, what is seen): used once in a cave each
PLACES = (
    ("the dripping cave", "Water falls from the roof, one drop at a time, into a bowl it has made for itself."),
    ("the cracked hall", "A crack runs across the floor and up both walls. You can't see the bottom."),
    ("the mushroom cave", "Mushrooms as high as a table. Somebody has cut steps into the biggest."),
    ("the bone heap", "Bones are piled against the wall, big ones below and small ones on top."),
    ("the salt cave", "The walls are white, and glitter. They taste of salt: somebody always has to try."),
    ("the fallen pillars", "Pillars lie about like spilled matches. Nobody remembers what they held up."),
    ("the low cave", "The roof comes down so far that you could touch it."),
    ("the old camp", "A ring of stones, black inside. The ash is cold, but not very cold."),
    ("the round room", "Somebody has made this room perfectly round, and then gone away."),
    ("the crystal cave", "Crystals stand out of the walls and throw the torchlight back in pieces."),
    ("the chimney", "A hole in the roof goes up and up. There is one star at the end of it."),
    ("the painted cave", "Red hands on the wall, hundreds of them. Some have six fingers."),
    ("the well room", "A well with no rope. Something far below says your words back to you, a little too late."),
    ("the long gallery", "Empty frames hang on the walls, and all of them are straight."),
    ("the dry pool", "Steps go down into a pool with no water in it. There is one shoe at the bottom."),
    ("the iron room", "Rust has run down the walls in long red streaks, and the floor rings under your boots."),
    ("the root cave", "Roots as thick as an arm come through the roof. There must be a wood up there."),
    ("the quiet room", "Your steps make no sound here. It is hard to stay for long."),
    ("the wall of doors", "Seven doors are carved into the wall. They are only carved. You check."),
    ("the sand floor", "Fine white sand, with one line of footprints. They stop in the middle."),
    ("the bell cave", "A bell hangs here, without a tongue. It hums when you go past."),
    ("the steep room", "The floor leans so much that a dropped coin would roll away from you."),
    ("the green cave", "Moss glows on every stone, just enough to see your hands by."),
    ("the store", "Shelves, and broken jars. Whatever it was, the mice had it long ago."),
)
TRAPS = (
    ("a tripwire", "A thin cord across the way, at the height of a shin.", "The cord snaps, and stones come down on everybody!", True),
    ("a loose flagstone", "One stone sits a finger higher than the rest.", "The stone sinks, and a blade swings out of the wall!", False),
    ("a row of small holes", "A neat row of holes in the wall, and scratches opposite.", "Darts hiss out of the wall!", False),
    ("a vent", "The stones round a hole in the floor are black with soot.", "Fire roars out of the floor, over everybody!", True),
    ("a false floor", "The dust lies flat here. Too flat.", "The floor drops away under somebody's feet!", False),
)
HOARDS = ("A heap of old coins", "A split sack", "A box under a loose stone", "Coins in a broken jar", "A dead traveller's purse", "A chest with no lock left")
LOOKS = ("coins", "pack", "chest", "ring", "coins", "chest")


def on(table, die):
    return next(result for most, result in table if die <= most)


# ---------------------------------------------------------------- the ground
def apart(new, rooms):
    """Is there rock enough between a new room and the others for a tunnel and its walls?"""
    x0, y0, x1, y1 = new
    return all(x0 > b1 + 3 or x1 < a0 - 3 or y0 > d1 + 3 or y1 < c0 - 3 for a0, c0, b1, d1 in rooms)


def lay_rooms(dice, many):
    """Corners of rooms that don't touch. The first is at the bottom, where the way in or the stairs are."""
    x = dice.randint(3, WIDE - 8)
    rooms = [(x, HIGH - 5, x + dice.choice((3, 4)), HIGH - 3)]
    for _ in range(400):
        if len(rooms) == many:
            break
        wide, high = on(CHAMBERS, dice.randint(1, 20))
        left, top = dice.randint(1, WIDE - 1 - wide), dice.randint(1, HIGH - 1 - high)
        new = (left, top, left + wide - 1, top + high - 1)
        if apart(new, rooms):
            rooms.append(new)
    return rooms


def walls(room):
    """{square just outside a room, not at its corners: the direction out}"""
    x0, y0, x1, y1 = room
    found = {(x, y0 - 1): 0 for x in range(x0, x1 + 1)} | {(x, y1 + 1): 2 for x in range(x0, x1 + 1)}
    return found | {(x1 + 1, y): 1 for y in range(y0, y1 + 1)} | {(x0 - 1, y): 3 for y in range(y0, y1 + 1)}


def dig(dice, rows, rooms, one, two):
    """A tunnel from one room to another, round all the rooms, along older tunnels where it can. Returns its squares or None."""
    near = {(x, y) for a, b, c, d in rooms for x in range(a - 1, c + 2) for y in range(b - 1, d + 2)}
    starts, ends = walls(rooms[one]), walls(rooms[two])

    def inside(x, y):
        return 0 < x < WIDE - 1 and 0 < y < HIGH - 1
    todo, came, noise = [], {}, {}
    for spot, way in starts.items():
        dx, dy = WAYS[way]
        first = (spot[0] + dx, spot[1] + dy)
        if inside(*spot) and inside(*first) and first not in near and not next_door(rows, spot):
            heappush(todo, (dice.random(), first, spot))
    targets = {}
    for spot, way in ends.items():
        dx, dy = WAYS[way]
        if inside(*spot) and not next_door(rows, spot):
            targets.setdefault((spot[0] + dx, spot[1] + dy), spot)
    while todo:
        cost, spot, before = heappop(todo)
        if spot in came:
            continue
        came[spot] = before
        if spot in targets:
            way = [targets[spot], spot]
            while way[-1] in came:
                way.append(came[way[-1]])
            return way
        for dx, dy in WAYS:
            x, y = spot[0] + dx, spot[1] + dy
            if inside(x, y) and (x, y) not in near and (x, y) not in came:
                beside = sum(rows[y + b][x + a] != ROCK for a, b in WAYS)
                noise.setdefault((x, y), dice.random() * .8)
                heappush(todo, (cost + (.3 if rows[y][x] != ROCK else 1 + 2 * (beside > 1)) + noise[x, y], (x, y), spot))
    return None


def next_door(rows, spot):
    """Is there a door right beside this place in the wall already?"""
    return any(rows[spot[1] + dy][spot[0] + dx] in "DJLS" for dx, dy in WAYS if 0 <= spot[1] + dy < HIGH and 0 <= spot[0] + dx < WIDE)


def middle(room):
    return (room[0] + room[2]) / 2, (room[1] + room[3]) / 2


def carve(dice, many):
    """(rows as lists, the rooms, {room number: how many rooms away from the start}, the rooms at the end of a tunnel), or None if it went wrong."""
    rooms = lay_rooms(dice, many)
    if len(rooms) < many:
        return None
    rows = [[ROCK] * WIDE for _ in range(HIGH)]
    for x0, y0, x1, y1 in rooms:
        for y in range(y0, y1 + 1):
            rows[y][x0:x1 + 1] = OPEN * (x1 - x0 + 1)
    steps, exits = {0: 0}, {n: 0 for n in range(many)}

    def join(one, two):
        way = dig(dice, rows, rooms, one, two)
        if not way:
            return False
        for x, y in way[1:-1]:
            rows[y][x] = OPEN
        for x, y in (way[0], way[-1]):
            if rows[y][x] == ROCK:
                rows[y][x] = on(DOOR_KINDS, dice.randint(1, 20))
        exits[one] += 1
        exits[two] += 1
        return True
    while len(steps) < many:
        left = [n for n in range(many) if n not in steps]
        one, two = min(((a, b) for a in steps for b in left), key=lambda pair: (
            sum(abs(p - q) for p, q in zip(middle(rooms[pair[0]]), middle(rooms[pair[1]]))) + steps[pair[0]] + dice.random() * 4))
        if not join(one, two):
            return None
        steps[two] = steps[one] + 1
    ends = [n for n in range(1, many) if exits[n] == 1]
    if dice.random() < .6:                                                       # a way round
        pairs = [(a, b) for a in steps for b in steps if a < b and a not in ends[-2:] and b not in ends[-2:]]
        if pairs:
            join(*dice.choice(pairs))
            ends = [n for n in range(1, many) if exits[n] == 1]
    return rows, rooms, steps, ends


# ---------------------------------------------------------------- what is in it
def troop(dice, parts, points, room):
    """[kinds] worth about so many points, and no more than the room can hold."""
    space = min(10, (room[2] - room[0] + 1) * (room[3] - room[1] + 1) // 2)
    people = []
    for kind, part in parts:
        people += [kind] * max(1, round(points * part / COST[kind] + dice.uniform(-.3, .3)))
    while len(people) > space:
        people.remove(max(set(people), key=people.count))
    return people


def stand(dice, rows, room, people, master=None):
    """((look, x, y), ...): everybody on a spot of their own, away from the doors and from each other."""
    x0, y0, x1, y1 = room
    doors = [spot for spot in walls(room) if rows[spot[1]][spot[0]] != ROCK]
    free = [(x / 2 + .2, y / 2 + .2) for x in range(2 * x0, 2 * x1 + 2) for y in range(2 * y0, 2 * y1 + 2)]
    placed = []
    for look in people:
        def worth(spot):
            door = min((abs(spot[0] - a - .3) + abs(spot[1] - b - .3) for a, b in doors), default=9)
            near = min((max(abs(spot[0] - a), abs(spot[1] - b)) for _, a, b in placed), default=9)
            return min(near, 1.5) * 3 + min(door, 4) * (2 if look == master else .8) + dice.random()
        spot = max(free, key=worth)
        free.remove(spot)
        placed.append((look, *spot))
    return tuple(placed)


def treasure(dice, level, where, room, rich=False):
    """A Find. The book multiplies it all by the cave's level; the things of magic are counted here instead."""
    gold = sum(rules_roll(dice, on(GOLD, dice.randint(1, 20))) for _ in range(level)) * (2 if rich else 1)
    things = []
    if rich:
        things = [f"good {good(level)}", "potion", "potion", f"scroll {top_scroll(level)}"]
    elif dice.randint(1, 20) >= 13:
        what = on(MAGIC, dice.randint(1, 20))
        things = [{"good": f"good {max(1, good(level) - 1)}", "scroll": f"scroll {dice.randint(1, top_scroll(level))}"}.get(what, what)]
    if room:
        x0, y0, x1, y1 = room
        at = (dice.choice((x0 + .4, x1 + .6)), dice.choice((y0 + .4, y1 + .6)))
    else:
        at = (where[0] + .5, where[1] + .5)
    number = dice.randrange(len(HOARDS))
    return (where, "The hoard" if rich else HOARDS[number], str(gold), "hoard" if rich else LOOKS[number], at, tuple(things))


def good(level):
    return 2 if level < 9 else 3


def top_scroll(level):
    return next(n for n in range(5, 0, -1) if rules.SPELL_SLOTS["magic-user"][min(level, rules.TOP_LEVEL) - 1][n - 1])


def rules_roll(dice, text):
    """Like rules.roll, with dice of our own."""
    many, rest = text.split("d")
    sides, _, more = rest.partition("+")
    return sum(dice.randint(1, int(sides)) for _ in range(int(many))) + int(more or 0)


def floor(dice, level, theme, places, last, number, name):
    """One floor as plain values, or None if it has to be rolled again. last: the master lives here."""
    _, stone, roof, evil, troops, masters, wanderers = THEMES[theme]
    made = carve(dice, dice.choice((6, 7, 7, 8)))
    if not made:
        return None
    rows, corners, steps, ends = made
    many = len(corners)
    far = max(range(1, many), key=lambda n: (steps[n], (corners[n][2] - corners[n][0]) * (corners[n][3] - corners[n][1])))     # the end of the floor
    size = [(c - a + 1) * (d - b + 1) for a, b, c, d in corners]
    if steps[far] < 2 or last and size[far] < 12:
        return None
    contents = {n: on(CONTENTS, dice.choice([die for die in range(1, 21) if die != 18])) for n in range(1, many) if n != far}
    if not 2 <= sum(one in (FOES, FOES_AND_TREASURE) for one in contents.values()) <= 5:
        return None
    for n in ends:                                                               # side rooms may be locked or hidden
        if n != far and contents[n] in (TREASURE, FOES_AND_TREASURE, TRICK) and dice.random() < .6:
            (x, y), = [spot for spot in walls(corners[n]) if rows[spot[1]][spot[0]] != ROCK]
            rows[y][x] = dice.choice("LS")
    names = [places.pop() for _ in corners]
    points = rules.CAVE_POINTS[min(level, rules.TOP_LEVEL)] * (1 + rules.CAVE_DEEPER * number)
    rooms, groups, people, finds, things, traps = [], [], [], [], [], []
    for n, (title, words) in enumerate(names):
        here = []
        if n == far and last:
            chief, guards, seen, _ = dice.choice(masters)
            left = max(0, points * rules.CAVE_MASTER - COST[chief])
            here = [chief] + (troop(dice, ((guards, 1),), left, corners[n])[:GUARDS] if guards and left >= COST[guards] / 2 else [])
            finds.append(treasure(dice, level, title, corners[n], rich=True))
        elif n and contents.get(n) in (FOES, FOES_AND_TREASURE):
            _, _, parts, seen = dice.choice([one for one in troops if one[0] <= level <= one[1]])
            here = troop(dice, parts, points * dice.uniform(.8, 1.15), corners[n])
            if contents[n] == FOES_AND_TREASURE:
                finds.append(treasure(dice, level, title, corners[n]))
        if here:
            looks = [dice.choice(("tusk club", "tusk bone")) if kind == "tusk brute" else "boar" if kind == "cave-boar" else kind for kind in here]
            people.append((title, stand(dice, rows, corners[n], looks, here[0] if n == far and last else None)))
            groups += [(title, kind, here.count(kind)) for kind in dict.fromkeys(here)]
            words = f"{words} {seen}"
        elif contents.get(n) in (TREASURE, TRICK):
            x0, y0, x1, y1 = corners[n]
            spot = (dice.randint(x0, x1), dice.randint(y0, y1))
            finds.append(treasure(dice, level, spot, None))
        rooms.append((title, corners[n], words))
    # traps in the tunnels, never beside a door
    halls = [(x, y) for y in range(1, HIGH - 1) for x in range(1, WIDE - 1) if rows[y][x] == OPEN
             and not any(a - 1 <= x <= c + 1 and b - 1 <= y <= d + 1 for a, b, c, d in corners)]
    halls = [(x, y) for x, y in halls if sum(rows[y + b][x + a] != ROCK for a, b in WAYS) == 2
             and all(rows[y + b][x + a] in "#." for a, b in WAYS)]
    tricks = 1 + sum(one == TRICK for one in contents.values())
    for spot in dice.sample(halls, min(len(halls), tricks)):
        if all(abs(spot[0] - other[0][0]) + abs(spot[1] - other[0][1]) > 2 for other in traps):
            title, found, sprung, everybody = dice.choice(TRAPS)
            rows[spot[1]][spot[0]] = "T"
            traps.append((spot, title, found, sprung, f"{level // 2}d6", everybody))
    # the way in, or the stairs
    x0, y0, x1, y1 = corners[0]
    start = (dice.randint(x0, x1), y1 + 1)
    if number == 0:
        rows[start[1]][start[0]] = "E"
    else:
        start = (start[0], y1)
    a, b, c, d = corners[far]
    down = None if last else (dice.randint(a, c), dice.randint(b, d))
    wander = tuple((kind, count, None, {"tusk brute": "tusk club"}.get(kind, kind), "3d10" if MONSTERS[kind].sort == "human" else None,
                    MONSTERS[kind].sort == "human") for kind, count in wanderers)
    return {"name": name + FLOORS[number], "rows": tuple("".join(row) for row in rows), "rooms": tuple(rooms), "groups": tuple(groups),
            "people": tuple(people), "finds": tuple(finds), "traps": tuple(traps), "wandering": wander, "start": start, "down": down,
            "stone": stone, "roof": roof, "evil": evil,
            "master": (names[far][0], min(level + 1, rules.TOP_LEVEL), next(one[3] for one in masters if one[2] == seen_in(rooms[far], masters))) if last else None}


def seen_in(room, masters):
    """Which master's words are in this room's."""
    return next(one[2] for one in masters if one[2] in room[2])


def roll(level, seed=None, not_called=()):
    """A whole new cave for a party of this level: ((name, value), ...) for each floor. Plain values only."""
    dice = random.Random(seed)
    level = max(rules.MAX_LEVEL, min(level, rules.TOP_LEVEL))
    theme = dice.choice(sorted(THEMES))
    names = [f"The {first} {second}" for first in THEMES[theme][0] for second in SECOND_WORDS]
    name = dice.choice([one for one in names if one not in not_called] or names)
    many = on(((8, 1), (16, 2), (20, 3)), dice.randint(1, 20))
    places = list(PLACES)
    dice.shuffle(places)
    floors = []
    for number in range(many):
        for _ in range(3000):
            left = list(places)
            made = floor(dice, level, theme, left, number == many - 1, number, name)
            if made and fits(made):
                break
        else:
            raise RuntimeError("no cave would fit")
        places = left
        floors.append(tuple(made.items()))
    return tuple(floors)


def fits(made):
    """Everything that matters can be walked to, without a key and without finding a secret door. And tunnels are narrow."""
    level = build(tuple(made.items()))
    for x in range(WIDE - 1):
        for y in range(HIGH - 1):
            block = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
            if all(level.tile(*spot) != ROCK and not level.room_at(*spot) for spot in block):
                return False
    reach = level.reach()
    everywhere = level.reach(shut="")
    end = made["master"][0] if made["master"] else None
    for room in level.rooms.values():
        x0, y0, _, _ = room.corners
        if (x0, y0) not in everywhere or room.name == end and (x0, y0) not in reach:
            return False
    return not made["down"] or made["down"] in reach


# ---------------------------------------------------------------- out of the plan
def build(plan):
    """One floor of a plan as a Level."""
    one = dict(plan)
    name, number = one["name"], next(n for n in (2, 1, 0) if one["name"].endswith(FLOORS[n]))
    return Level(
        name, one["rows"], 0, [Room(*room) for room in one["rooms"]], [Group(*group) for group in one["groups"]],
        [Thing(one["down"], "steps", "Rough steps go down here, into air that is colder still.")] if one["down"] else (),
        [Trap(*trap) for trap in one["traps"]], [Wander(*wander) for wander in one["wandering"]], finds=[Find(*find) for find in one["finds"]],
        master=Master(*one["master"]) if one["master"] else None, roof=one["roof"], stone=one["stone"], people=dict(one["people"]),
        start=one["start"], evil=one["evil"],
        hello="You squeeze through the crack, one after the other. Behind it the dark opens up, and nobody has ever drawn a map of it."
        if number == 0 else "The steps end. It is deeper here, and quieter.",
        tunnels="A tunnel that nobody made, or somebody made very long ago. Far away, something moves a stone.")


@lru_cache(maxsize=4)
def levels(plan):
    """All the floors of a plan, joined by their stairs."""
    floors = [build(one) for one in plan]
    for upper, lower, one in zip(floors, floors[1:], plan):
        down = dict(one)["down"]
        upper.stairs[down] = (lower.name, lower.start, 0, "down")
        lower.stairs[lower.start] = (upper.name, down, 2, "up")
    return tuple(floors)


def describe(level):
    """For tests and for looking at it: who is in which room."""
    return {room: [f"{sum(g.count for g in level.groups if g.room == room and g.kind == kind)} {plural(kind)}" for kind in dict.fromkeys(
        g.kind for g in level.groups if g.room == room)] for room in level.rooms}


# ---------------------------------------------------------------- in a game
def cave_level(game):
    """What a new cave is rolled for: the party's middle level."""
    return max(rules.MAX_LEVEL, min(rules.TOP_LEVEL, round(sum(hero["level"] for hero in game.heroes) / len(game.heroes))))


def find(game, seed=None):
    """The way in of the cave behind the crack. A new one is rolled if there is none."""
    if not game.rolled:
        game.rolled = roll(cave_level(game), seed, {name.split(",")[0] for name in game.broken})
    return levels(game.rolled)[0]


def cleared(game):
    """Is its master beaten?"""
    return bool(game.rolled) and levels(game.rolled)[-1].name in game.broken


def leave_for_good(game):
    """The party looks for another way in. What was left in the old cave is gone."""
    for level in levels(game.rolled):
        game.caves.pop(level.name, None)
    game.rolled = None
