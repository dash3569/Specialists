"""The state of one game: the party, the day, what has been heard (no tkinter). saving.py writes all of it down, so a new field
must be a number, words, or a list, set, tuple or dictionary of those."""
import random

import clans
import feud
import items
import rules_tables as rules
import spells
import traitor
import wandering
from creatures import residents
from fight import Hero, Monster
from mire_mound import THEFT
from level import DEEP, DOOR, DOORS, JAMMED, LOCKED, ROCK, SECRET, WAY_IN, WAYS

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
    (True, "They set traps in that shrine. Take a thief, and take a rope."),
    (True, "The Keeper up there says one word, and people freeze. Never stand close together."),
    (True, "Hold up a holy sign, and the weak dead run from it. I've seen it done."),
    (True, "The shrine has a back gate, they say. The monks carried their dead in through it."),
    (False, "The Lantern-Keeper is only an old hermit with a cough. Harmless."),
)
# Rumours that are old news once something has happened: {number: names of broken lairs, or words in Adventure.done}
OVER = {0: {"The Gnawer Warrens"}, 1: {"The Gnawer Warrens", "The Grenn Caves"}, 2: {"The Coiled Dark"}, 4: {"The Grenn Caves", "The Tusk Hall"},
        5: {"grave"}, 6: {"The Gnawer Warrens"}, 7: {"The Grenn Caves"}, 9: {"The Gnawer Warrens"}, 11: {"The Coiled Dark"}, 12: {"gang"},
        13: {"heroes"}, 14: {"exposed"}, 15: {"heroes"}, 16: {"The Drowned Level"}, 17: {"heroes"}, 18: {"back gate"}, 19: {"The Drowned Level"}}


CAGES = "the cages"              # a room in the drowned level, with a prisoner
LETTERS = "letters"              # the Keeper's, from the traitor
GRENN_PAY = 100                  # gold


class Adventure:
    def __init__(self, heroes, easy=False):
        self.heroes = heroes
        self.easy = easy             # weaker monsters; chosen when the game starts
        self.spells = {hero["id"]: list(hero["spells_prepared"]) for hero in heroes}     # what each prepares every night
        self.slot = None             # where it is saved
        self.guests = {}             # {id: the record they came with} of heroes who finished this adventure before: they gain nothing here
        self.day = 1
        self.hour = rules.GATE_OPENS     # the time of day, 0 to 24
        self.place = "Thornwatch"    # where the party is, see wilds.py
        self.toll_day = 0            # the day for which the toll at the ford is paid
        self.done = set()            # what has happened in the story, in short words: see wilds.py
        self.traitor = traitor.pick()    # who it is in this game
        self.searched_on = self.accused_on = 0   # the last days of a search of a room, and of a wrong accusation
        self.heard = []              # numbers of the rumours heard so far, in order
        self.heard_on = 0            # the day of the last one
        self.caves = {}              # level name -> Cave
        self.loot = 0                # gold found on this trip. It is shared out, and gives experience, at home
        self.news = []               # what the last trip brought home, in plain words
        self.grenn_paid = False      # the Grenn have paid for the Gnawers
        self.arrows = False          # the party carries the Grenn's arrows, see feud.py
        self.feud = None             # "coming" when the two clans have been tricked, "over" after their war
        self.rolled = None           # the plan of the cave behind the crack, once somebody has been in, see rolled_cave.py
        self.broken = set()          # names of lairs whose master is beaten: the reward comes only once

    def rumour(self):
        """One rumour a day. Asking again the same day gives the same one. New ones come first."""
        if self.heard_on != self.day:
            good = [i for i in range(len(RUMOURS)) if not (OVER.get(i, set()) & (self.broken | self.done)) and i != (self.heard or [None])[-1]]
            self.heard.append(random.choice([i for i in good if i not in self.heard] or good))
            self.heard_on = self.day
        return RUMOURS[self.heard[-1]][1]

    def whispered(self):
        """Some people tell a priest what they wouldn't tell the others: is today's rumour true? Every other day. Or None."""
        priest = next((hero for hero in self.heroes if hero["class"] == "cleric" and Hero(hero).standing), None)
        if not priest or self.day % 2 or not self.heard:
            return None
        return f"The cook bends down to {items.first_name(priest)}: \"" + (
            "That one is true, I'd swear to it.\"" if RUMOURS[self.heard[-1]][0] else "Don't believe a word of that.\"")

    def cave_of(self, level):
        """What is known of a lair, whether the party has been there or not."""
        return self.caves.setdefault(level.name, Cave(level, self.easy))

    def enter(self, level, at=None, facing=None, steps=0):
        """Go into a lair by its way in, or by stairs (at), after so many steps on the level before. What was opened and seen there before is still so."""
        cave = self.cave_of(level)
        cave.steps, cave.heard = steps, False
        cave.noise = cave.quiet = cave.fooled = 0
        cave.warning = False
        cave.at, cave.facing = at or level.start, level.facing if facing is None else facing
        cave.look()
        return cave

    # ---------- experience and treasure ----------
    def after_fight(self, cave, room, battle, came_from):
        """Write down how a fight ended. Returns what the party gets from it, in plain words."""
        cave.after_fight(room, battle, came_from)
        words = self.learn_from(battle) + self.warned(cave, battle)
        if battle.winner == "heroes":
            words += self.pick_up(cave, room)
        return words + self.master_beaten(cave)

    def master_beaten(self, cave):
        """The one-time reward for breaking a lair, however its master fell, and what a freed prisoner has to say."""
        words = [traitor.freed(self) if CAGES in cave.beaten else None, clans.freed(self, cave)]
        return self.broken_now(cave) + [line for line in words if line]

    def broken_now(self, cave):
        master = cave.level.master
        if not master or master.room not in cave.beaten or cave.level.name in self.broken:
            return []
        self.broken.add(cave.level.name)
        for hero in self.learners():
            hero["experience"] += rules.lair_reward(hero["class"], master.level)
        return [f"{master.words} It has taught each of you enough for level {master.level}."]

    def throw_noise(self, cave):
        """A magic-user makes a noise far away, and the wyrm goes after it. It costs a spell that was ready, the least one.
        Returns (hero, the spell), or None."""
        for hero in self.heroes:
            if hero["class"] == "magic-user" and Hero(hero).standing and hero["spells_prepared"]:
                name = min(hero["spells_prepared"], key=lambda one: rules.SPELLS[one]["level"])
                hero["spells_prepared"].remove(name)
                cave.noise, cave.fooled = 0, rules.WYRM_FOOLED_STEPS
                return hero, name
        return None

    def after_wandering(self, cave, band, battle):
        """The same for a fight with wandering monsters. They only carry a few coins."""
        wandering.settle(cave, band, battle)
        words = self.learn_from(battle) + self.warned(cave, battle)
        if battle.winner == "heroes" and band.wander.gold and battle.beaten:
            gold = rules.roll(band.wander.gold)
            self.loot += gold
            words.append(f"In their pockets: {gold} gold.")
        return words + self.master_beaten(cave)

    def warned(self, cave, battle):
        """A runner who got away brings help to the lair's master."""
        if any(piece.body.kind.runner for piece in battle.fled) and cave.raise_alarm():
            return ["The scout got away. Their captain will be ready for you, and not alone."]
        return []

    def scout(self, cave):
        """The best thief on their feet looks at the room ahead. Returns (hero or None, the d100 roll, the chance, the room)."""
        able = [one for one in self.heroes if Hero(one).standing and one.thief_skill("move quietly")]
        room, _ = cave.lived_in()
        if not able or not room:
            return None, 0, 0, room
        hero = max(able, key=lambda one: one.thief_skill("move quietly"))
        rolled, chance = rules.roll("1d100"), min(95, hero.thief_skill("move quietly") + rules.SCOUT_BONUS)
        if rolled <= chance and not (cave.alarm and room == cave.level.master.room):     # they are waiting for the party
            cave.scouted.add(room)
        return hero, rolled, chance, room

    def parley(self, cave):
        """Talking with the Grenn on the ledge. They pay, once, to be rid of the Gnawers. Returns (words, gold)."""
        if clans.truce_ready(self):
            return clans.truce(self, cave)
        if "The Gnawer Warrens" not in self.broken:
            return f"\"You want to be useful? There are rats at the bottom of our gorge. Break them, and there's {GRENN_PAY} gold " \
                   "in it. Now get off our ledge.\"", 0
        if self.grenn_paid:
            return "\"You've had your gold. Next time we shoot first.\"", 0
        self.grenn_paid = True
        self.loot += GRENN_PAY
        return f"\"So it was you who broke the rats? Ha!\" A purse lands at your feet: {GRENN_PAY} gold. \"Don't think it makes us " \
               "friends.\"", GRENN_PAY

    def learn_from(self, battle):
        """Experience for the beaten, and less for those who ran. Returns a line of words, if it was anything."""
        worth = sum(foe.body.xp for foe in battle.beaten) + sum(foe.body.xp for foe in battle.fled) * rules.FLED_XP
        return [f"Experience: {self.learn(worth)}."] if worth else []

    def force_door(self, cave):
        """The strongest hero on their feet throws themselves at the jammed door in front. Returns (hero, the roll, the
        highest roll that does it, whether somebody heard it)."""
        def chance(hero):
            return rules.force_door_up_to(hero["abilities"]["STR"], hero["exceptional_strength"])
        hero = max((one for one in self.heroes if Hero(one).standing), key=lambda one: (chance(one), one["abilities"]["STR"]))
        rolled, needs = rules.roll(rules.DOOR_DIE), chance(hero)
        if rolled <= needs:
            cave.opened.add(cave.ahead())
            cave.look()
        return hero, rolled, needs, wandering.noise(cave)

    def pick_lock(self, cave):
        """The best thief on their feet tries the locked door in front. Returns (hero or None, the d100 roll, the chance,
        whether somebody is coming). Failing takes time, and time brings company."""
        able = [one for one in self.heroes if Hero(one).standing and one.thief_skill("open locks")]
        if not able:
            return None, 0, 0, False
        hero = max(able, key=lambda one: one.thief_skill("open locks"))
        rolled, chance = rules.roll("1d100"), hero.thief_skill("open locks")
        if rolled <= chance:
            cave.opened.add(cave.ahead())
            cave.look()
            return hero, rolled, chance, False
        return hero, rolled, chance, wandering.noise(cave)

    def unlock(self, cave):
        """With the keys of this lair."""
        cave.opened.add(cave.ahead())
        cave.look()

    def search(self, cave):
        """Look for secret doors: all round the room, or beside the party in a tunnel. Returns (hero, the roll, the highest
        roll that finds one, the squares found, whether somebody is coming). The roll is the same if there is nothing."""
        def up_to(one):
            return rules.search_up_to(one["class"], one["race"])
        hero = max((one for one in self.heroes if Hero(one).standing), key=up_to)
        rolled, needs = rules.roll(rules.SEARCH_DIE), up_to(hero)
        found = cave.secrets_near() if rolled <= needs else []
        cave.opened.update(found)
        cave.look()
        return hero, rolled, needs, found, wandering.noise(cave)

    def learners(self):
        """Those who can gain something: not the guests, who have done this before."""
        return [hero for hero in self.heroes if hero["id"] not in self.guests]

    def learn(self, worth):
        """Share experience equally between all four, the dead too. Returns it in words: some get a little on top."""
        got = [hero.gain(worth / len(self.heroes)) for hero in self.learners()] or [0]
        return f"{got[0]} each" if min(got) == max(got) else f"{min(got)} to {max(got)} each"

    def pick_up(self, cave, where):
        """Take the treasure of a room or a square, if it is still there. Returns a line of words for each thing."""
        words = []
        for number, find in enumerate(cave.level.finds):
            if (cave.moved[number][0] if number in cave.moved else find.where) == where and number not in cave.taken:
                cave.taken.add(number)
                gold = rules.roll(find.gold) if find.gold else 0
                if cave.friends and where in cave.level.stores:
                    cave.friends, cave.angry = False, True
                    words.append(THEFT)
                self.loot += gold
                words.append(f"{find.words}: {gold} gold." if gold else f"{find.words}.")
                for what in find.items:
                    if what == LETTERS:
                        words.append(traitor.letters(self))
                    elif what == feud.ARROWS:
                        self.arrows = True
                        words.append(feud.FOUND)
                    else:
                        words.append(items.find(self.learners(), what) if self.learners() else "You leave what you don't need.")
        return words

    # ---------- home ----------
    def back_to_town(self, carried=False):
        """Half a day's march there and half a day back, so it is the next day. carried: all four fell, and the guards
        brought them home. The treasure is shared out. news tells about it."""
        self.news, lost = [], ""
        if carried:
            lost = "Half the treasure is gone. " if self.loot else ""
            self.loot = int(self.loot * rules.CARRIED_HOME_KEEPS)
            for hero in self.heroes:
                hero["condition"], hero["hit_points"] = "alive", max(1, hero["hit_points"])
        if self.loot:
            share = round(self.loot / len(self.heroes), 2)
            for hero in self.learners():
                hero["gold"] = round(hero["gold"] + share, 2)
            self.news.append(f"{lost}Treasure: {share:g} gold each. Experience: {self.learn(self.loot * rules.XP_PER_GOLD)}.")
        self.loot = 0
        self.place = "Thornwatch"
        self.refill()
        from lairs import LAIRS
        lairs = {level.name: level for level, _ in LAIRS}
        if self.feud == "coming":
            self.news.append(feud.war(self, lairs))
        self.news += clans.hear(self, lairs)
        self.night()

    def refill(self):
        """A night has passed: a half-cleared room fills up again."""
        for cave in self.caves.values():
            cave.scouted.clear()
            cave.picked.clear()
            cave.survivors.clear()

    def night(self):
        """A night in town: one day on, a little healing, and the spells are ready again."""
        self.day += 1
        self.hour = rules.GATE_OPENS
        for hero in self.heroes:
            if hero["condition"] == "alive":
                hero["hit_points"] = min(hero["max_hit_points"], hero["hit_points"] + rules.HEALED_PER_DAY)
            hero["spells_prepared"] = list(self.spells[hero["id"]])

    def most_levels(self):
        """How high a hero can rise: further once the main quest is done."""
        return rules.TOP_LEVEL if "heroes" in self.done else rules.MAX_LEVEL

    def ready_to_rise(self):
        """Those who have the experience for another level."""
        def most(hero):
            scores = hero["abilities"]
            return min(self.most_levels(), rules.level_for_xp(hero["class"], hero["experience"]),
                       rules.race_level_limit(hero["race"], hero["class"], scores["STR"], scores["INT"]))
        return [hero for hero in self.heroes if hero["condition"] == "alive" and hero["level"] < most(hero)]

    def level_up(self):
        """After a rest in town: one level for everybody who has earned it. Returns a line of words for each."""
        words = []
        for hero in self.ready_to_rise():
            more = rules.hit_points_for_new_level(hero["class"], hero["abilities"]["CON"], hero["level"] + 1)
            hero["hit_points_by_level"].append(more)
            hero["level"] += 1
            hero["max_hit_points"] += more
            hero["hit_points"] += more
            line = f"{items.first_name(hero)} is level {hero['level']} now: {more} more health"
            if hero["class"] == "magic-user":
                new = spells.new_spell(hero)
                if new:
                    hero["spells_known"].append(new)
                    line += f", and a new spell, {new}"
            else:
                before = rules.spell_slots(hero["class"], hero["level"] - 1, hero["abilities"]["WIS"])
                for which, now, then in zip(("first", "second", "third", "fourth", "fifth"), hero.spell_slots(), before):
                    if now and not then:
                        line += f", and {which}-level spells (choose them with C)"
            hero["spells_prepared"] = list(spells.fill(hero, self.spells[hero["id"]]))
            words.append(line + ".")
        return words

    def hurt(self):
        """Those whom rest would help."""
        return [hero for hero in self.heroes if hero["condition"] == "alive" and hero["hit_points"] < hero["max_hit_points"]]

    def rest(self):
        """Stay until everybody who is alive is well. Every day the clerics pray for nothing but healing.
        Returns how many days it took."""
        before = self.day
        while self.hurt():
            for healer in self.heroes:
                if healer["class"] == "cleric":
                    healer["spells_prepared"] = [spells.CURE] * healer.spell_slots()[0]
                    while self.hurt() and spells.heal_outside(healer, max(
                            self.hurt(), key=lambda hero: hero["max_hit_points"] - hero["hit_points"])):
                        pass
            self.night()
        return self.day - before

    def dead(self):
        return [hero for hero in self.heroes if hero["condition"] == "dead"]

    def raise_dead(self):
        """The chapel does it for nothing. They wake with a single hit point. Returns who they are."""
        raised = self.dead()
        for hero in raised:
            hero["condition"], hero["hit_points"] = "alive", 1
        return raised


SCOUTS = 5                       # how many squares ahead a thief can scout
LIGHT = 3                        # how many squares along a tunnel the torch shows well enough to map


class Cave:
    """Where the party is in a lair, and what it has changed or seen there."""
    def __init__(self, level, easy=False):
        self.level, self.easy = level, easy
        self.away = {(room, n) for room, numbers in level.away.items() for n in numbers}    # see Level; nobody once alarmed
        self.lost = set()            # {(room, n)}: those who died in the war of the clans, see feud.py
        self.alarm = False           # somebody got away and warned the others
        self.friends = False         # the party is a guest here: nobody fights
        self.angry = False           # the party has fought here: no more talking
        self.scouted = set()         # rooms the thief has looked into, unseen
        self.at, self.facing = level.start, level.facing
        self.opened = set()          # squares of doors that stand open
        self.visited = set()         # names of rooms the party has been in
        self.seen = set()            # squares on the map
        self.beaten = set()          # names of rooms where the party has won its fight
        self.taken = set()           # numbers of the treasures in level.finds that were picked up
        self.survivors = {}          # rooms the party ran from: {name: who is left, see Battle.survivors()}
        self.fled = []               # the kinds of monsters that got away from a fight, for the wandering ones later
        self.moved = {}              # {number of a treasure: (where, at)}: somebody has put it somewhere else, see clans.py
        self.picked = set()          # rooms where the thief has picked a pocket on this trip
        self.key = False             # the party has the keys of this lair
        self.sensed = set()          # rooms that a cleric has had a bad feeling about
        self.drained = False         # somebody turned the wheel, and the deep water is gone (Level.wheel)
        self.traps_known = set()     # squares of traps that were found, or went off
        self.traps_gone = set()      # squares of traps that can't go off any more
        self.traps_passed = set()    # squares of traps that a thief didn't notice in passing: one look each
        self.creeping = False        # slow and quiet, where something listens (Level.hunter)
        self.noise = 0               # how much the hunter has heard, see wandering.listen()
        self.quiet = 0               # quiet steps since it last heard something
        self.warning = False         # the hunter was just heard moving, and the player hasn't been told
        self.fooled = 0              # steps for which it hears nothing but a noise far away
        self.steps = 0               # squares walked on this visit
        self.heard = False           # somebody is on their way to the party, see wandering.py
        self.look()

    def present(self, room):
        """The numbers (see creatures.residents) of those who are in a room now."""
        if room in self.survivors:
            return sorted(self.survivors[room])
        return [n for n in range(len(residents(self.level, room))) if (room, n) not in self.away | self.lost]

    def raise_alarm(self):
        """Somebody ran for help and made it. True if that changes anything."""
        new, self.alarm = not self.alarm and self.level.master.room not in self.beaten, True
        self.away.clear()
        for room, numbers in self.level.away.items():
            if room in self.survivors:
                for n in numbers:
                    if (room, n) in self.lost:
                        continue
                    one = Monster(residents(self.level, room)[n][0], self.easy)
                    self.survivors[room].setdefault(n, (one.hp, one.max_hp))
        return new

    def lived_in(self):
        """The room with people in it that lies straight ahead, and the squares up to it: (name, way). Or (None, [])."""
        (x, y), (dx, dy), way = self.at, WAYS[self.facing], []
        for _ in range(SCOUTS):
            x, y = x + dx, y + dy
            if self.looks_like(x, y) not in ("open", "doorway") or (x, y) in self.traps_known - self.traps_gone \
                    or self.level.tile(x, y) == DEEP and not self.drained:
                break
            way.append((x, y))
            room = self.level.room_at(x, y)
            if room and room is not self.room() and room.name not in self.beaten and residents(self.level, room.name):
                return room.name, way
        return None, []

    def ahead(self):
        """The square in front of the party."""
        dx, dy = WAYS[self.facing]
        return self.at[0] + dx, self.at[1] + dy

    def jammed_ahead(self):
        return self.level.tile(*self.ahead()) == JAMMED and self.ahead() not in self.opened

    def locked_ahead(self):
        return self.level.tile(*self.ahead()) == LOCKED and self.ahead() not in self.opened

    def secrets_near(self):
        """Secret doors that a search from here could find, and that aren't found yet."""
        room, here = self.room(), [self.at]
        if room:
            left, top, right, bottom = room.corners
            here = [(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)]
        near = {(x + dx, y + dy) for x, y in here for dx, dy in WAYS}
        return sorted(spot for spot in near if self.level.tile(*spot) == SECRET and spot not in self.opened)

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
        if tile == DEEP and not self.drained:
            return "deep"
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
        elif battle.winner == "heroes":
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
        """The square of daylight beyond the way in, or None for a level that is only reached by stairs."""
        if self.level.tile(*self.level.start) != WAY_IN:
            return None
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
