"""A cave level: a grid of squares drawn with letters, and questions about it (no tkinter).

Letters:  # rock   . floor   E the way in and out (floor)   T a hidden trap (looks like floor)
          D door   J jammed door (must be forced)   L locked door (pick it, or find the key)
          S secret door (looks like rock until it is found)
x goes right (east) from 0, y goes down (south) from 0. Directions are 0 north, 1 east, 2 south, 3 west.

A Level never changes while playing. What the party has opened, found or set off belongs in the game's state.
"""
from collections import deque, namedtuple

ROCK, FLOOR, WAY_IN, TRAP, DOOR, JAMMED, LOCKED, SECRET = "#.ETDJLS"
DEEP = "~"                       # water too deep to cross, until somebody turns the wheel
DOORS = DOOR + JAMMED + LOCKED + SECRET
WAYS = ((0, -1), (1, 0), (0, 1), (-1, 0))
WAY_NAMES = ("north", "east", "south", "west")

# corners are (left, top, right, bottom), all inside the room. arrive: said the first time the party walks in.
Room = namedtuple("Room", "name corners arrive")
# who lives where. kind: a monster's name. fights: False for those who only fight if attacked.
Group = namedtuple("Group", "room kind count fights", defaults=(True,))
# something to find. at: the square. what: its name in the code. look: what the party sees.
Thing = namedtuple("Thing", "at what look")
# treasure. where: a room's name (found once its fight is won) or a square (found by walking there). gold: dice.
# It may be None. items: what else is there, see items.find().
# look: its picture, a name in treasure.PAINT, or None. at: where it lies, as in creatures.SPOTS.
Find = namedtuple("Find", "where words gold look at items", defaults=(None, None, ()))
# beating this room breaks the lair. level: what the reward is worth, see rules_tables.lair_reward().
Master = namedtuple("Master", "room level words")
# who walks about. count, gold: dice (gold may be None). home: the room they come from, or None. look: how they look if
# they have no home. talks: can be talked to.
Wander = namedtuple("Wander", "kind count home look gold talks")
# found: what the thief sees. sprung: what happens. all: it hits everybody, not just one.
Trap = namedtuple("Trap", "at name found sprung damage all", defaults=(False,))


class Level:
    def __init__(self, name, rows, facing, rooms, groups=(), things=(), traps=(), wandering=(), low_roof=False, finds=(), master=None,
                 roof=1.0, stone=None, away=None, parley=None, people=None, friendly=False, stores=(), start=None, water=False, wheel=None, evil=False, hello="You light a torch and duck inside.", hunter=None,
                 tunnels="Low, narrow and dark. The torch hisses, and small things scurry away from the light."):
        """low_roof: tall people fight badly here. roof: how high it looks, 1 for the warrens. stone: the colour of the walls.
        away: {room: the numbers of those who only come there once the alarm is raised}. parley: a room whose people talk
        before they fight. hello, tunnels: what is said at the way in and in the tunnels."""
        self.roof, self.stone, self.away, self.parley = roof, stone, away or {}, parley
        self.hello, self.tunnels = hello, tunnels
        self.people = people or {}   # {room: ((look, x, y), ...)}: who stands where. The first lairs have this in creatures.py
        self.friendly, self.stores = friendly, stores    # who talks is a guest here, unless something is taken from these rooms
        self.hunter = hunter         # a Wander who hunts the party by sound, see wandering.listen()
        self.name, self.rows, self.facing = name, rows, facing
        self.rooms = {room.name: room for room in rooms}
        self.groups, self.things, self.wandering = groups, things, wandering
        self.low_roof = low_roof
        self.stairs = {}             # {square: (the name of another level, the square there, the direction to look, "up" or "down")}
        self.finds, self.master = finds, master
        self.traps = {trap.at: trap for trap in traps}
        self.width, self.height = len(rows[0]), len(rows)
        self.evil = evil             # a cleric feels it, see talents.sense()
        self.water, self.wheel = water, wheel    # black water on every floor; the square of the wheel that lets the deep water out
        self.start = start or next((x, y) for y, row in enumerate(rows) for x, tile in enumerate(row) if tile == WAY_IN)

    def tile(self, x, y):
        """The letter at a square. Everything outside the map is rock."""
        return self.rows[y][x] if 0 <= x < self.width and 0 <= y < self.height else ROCK

    def squares(self, letters):
        return [(x, y) for y, row in enumerate(self.rows) for x, tile in enumerate(row) if tile in letters]

    def room_at(self, x, y):
        """The Room a square is in, or None in the tunnels."""
        for room in self.rooms.values():
            left, top, right, bottom = room.corners
            if left <= x <= right and top <= y <= bottom:
                return room
        return None

    def reach(self, start=None, shut=LOCKED + SECRET, without=()):
        """Every square that can be walked to. shut: door letters that stay closed. without: squares to keep out of."""
        start = start or self.start
        found, todo = {start}, deque([start])
        while todo:
            x, y = todo.popleft()
            for dx, dy in WAYS:
                spot = (x + dx, y + dy)
                if spot not in found and spot not in without and self.tile(*spot) not in ROCK + shut:
                    found.add(spot)
                    todo.append(spot)
        return found
