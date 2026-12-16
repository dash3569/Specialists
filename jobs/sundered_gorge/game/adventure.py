"""The state of one game: the party, the day, what has been heard (no tkinter). Saving will write this down."""
import random

from level import DOOR, DOORS, JAMMED, ROCK, SECRET, WAYS

# What people say at the Crooked Lamp: (is it true?, the words). The player is never told which are lies.
RUMOURS = (
    (True, "The rat-folk by the mouth of the gorge are cowards. Hit them hard and they run."),
    (True, "The Grenn hate the Gnawers. They might even pay to see them gone."),
    (True, "Something blind hunts in the twisting caves. Keep quiet, and it may pass you by."),
    (True, "The frog-people in the marsh don't want a fight. Bring something to trade."),
    (True, "The Tusks and the Grenn are one good insult away from a war."),
    (True, "A pilgrim lies buried in the Weeping Wood, with something precious."),
    (True, "The rat-folk's chief sits on a heap of junk. But there is a real gem in it."),
    (True, "When the Grenn are raided they send runners for help. Stop the runners."),
    (True, "Those acolytes at the top of the gorge don't leave their dead lying down."),
    (False, "Rat-folk are blind in the dark. Put out your torch and walk right past them."),
    (False, "The frog-people eat travellers. Strike first, that's my advice."),
    (False, "The cave-wyrm is dead. I saw the bones myself."),
    (False, "Nobody camps at the Blackwater ford these days. It's quite safe."),
    (False, "That crack in the gorge wall opens at the full moon."),
    (False, "Whatever else is wrong, you can trust everybody inside these walls."),
)


class Adventure:
    def __init__(self, heroes):
        self.heroes = heroes
        self.spells = {hero["id"]: list(hero["spells_prepared"]) for hero in heroes}     # what each prepares every night
        self.day = 1
        self.heard = []              # numbers of the rumours heard so far, in order
        self.heard_on = 0            # the day of the last one
        self.caves = {}              # level name -> Cave

    def rumour(self):
        """One rumour a day. Asking again the same day gives the same one. New ones come first."""
        if self.heard_on != self.day:
            fresh = [i for i in range(len(RUMOURS)) if i not in self.heard]
            self.heard.append(random.choice(fresh or [i for i in range(len(RUMOURS)) if i != self.heard[-1]]))
            self.heard_on = self.day
        return RUMOURS[self.heard[-1]][1]

    def enter(self, level):
        """Go into a lair by its way in. What was opened and seen there before is still so."""
        cave = self.caves.setdefault(level.name, Cave(level))
        cave.at, cave.facing = level.start, level.facing
        cave.look()
        return cave

    def back_to_town(self):
        """Half a day's march there and half a day back, so it is the next day."""
        self.day += 1
        for cave in self.caves.values():
            cave.survivors.clear()   # a half-cleared room fills up again while the party is away
        self.patch_up()

    def patch_up(self):
        """FOR NOW, until resting and the chapel are built: a night in town heals everybody and wakes the dead.
        Casters prepare the same spells again."""
        for hero in self.heroes:
            hero["spells_prepared"] = list(self.spells[hero["id"]])
            hero["condition"], hero["hit_points"] = "alive", hero["max_hit_points"]


LIGHT = 3                        # how many squares along a tunnel the torch shows well enough to map


class Cave:
    """Where the party is in a lair, and what it has changed or seen there."""
    def __init__(self, level):
        self.level = level
        self.at, self.facing = level.start, level.facing
        self.opened = set()          # squares of doors that stand open
        self.visited = set()         # names of rooms the party has been in
        self.seen = set()            # squares on the map
        self.beaten = set()          # names of rooms where the party has won its fight
        self.survivors = {}          # rooms the party ran from: {name: who is left, see Battle.survivors()}
        self.fled = []               # the kinds of monsters that got away from a fight, for the wandering ones later
        self.look()

    def room(self):
        return self.level.room_at(*self.at)

    def turn(self, steps):
        self.facing = (self.facing + steps) % 4

    def step(self, forwards=True):
        """Try to walk one square. Says what happened: "moved", "rock", "out" (through the way in), "opened" (a door:
        the party is still in front of it), "jammed" or "locked"."""
        way = self.facing if forwards else (self.facing + 2) % 4
        spot = (self.at[0] + WAYS[way][0], self.at[1] + WAYS[way][1])
        if spot == self.outside():
            return "out"
        tile = self.level.tile(*spot)
        if tile in (ROCK, SECRET) and spot not in self.opened:
            return "rock"
        if tile in DOORS and spot not in self.opened:
            if tile == DOOR:
                self.opened.add(spot)
                self.look()
                return "opened"
            return "jammed" if tile == JAMMED else "locked"
        self.at = spot
        self.look()
        return "moved"

    def after_fight(self, room, battle, came_from):
        """The party won, or ran back to the square it came from."""
        self.fled += [piece.body.name for piece in battle.fled]
        self.opened |= {spot for spot in battle.doors_used if self.level.tile(*spot) == DOOR}     # they left them open
        if battle.winner == "fled":
            (x, y), (a, b) = self.at, came_from
            self.survivors[room] = battle.survivors()
            self.at = came_from
            self.facing = WAYS.index((a - x, b - y)) if (a - x, b - y) in WAYS else self.facing     # their backs to it
        else:
            self.beaten.add(room)
            self.survivors.pop(room, None)
        self.look()

    def look(self):
        """Put on the map what the torch shows from here: the room, and a little way along each tunnel."""
        self.seen.add(self.at)
        room = self.room()
        if room:
            left, top, right, bottom = room.corners
            self.seen.update((x, y) for x in range(left, right + 1) for y in range(top, bottom + 1))
        for dx, dy in WAYS:
            for far in range(1, LIGHT + 1):
                spot = (self.at[0] + dx * far, self.at[1] + dy * far)
                look = self.looks_like(*spot)
                if look in ("rock", "outside"):
                    break
                self.seen.add(spot)
                if look == "door":
                    break

    def outside(self):
        """The square of daylight beyond the way in."""
        (x, y), (dx, dy) = self.level.start, WAYS[self.level.facing]
        return (x - dx, y - dy)

    def looks_like(self, x, y):
        """What cave_art.py should paint at a square. A secret door looks like rock, a hidden trap like floor."""
        if (x, y) == self.outside():
            return "outside"
        tile = self.level.tile(x, y)
        if tile in DOORS:
            return "doorway" if (x, y) in self.opened else "rock" if tile == SECRET else "door"
        return "rock" if tile == ROCK else "open"
