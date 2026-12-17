"""Walking through a lair in first person."""
import clans
import feud
import mire_mound
import rules_tables as rules
import talents
import theme
import traitor
import traps
import wandering
from battle import Battle
from cave_art import FLAME, Painter
from creatures import inhabitants, residents, standing_figure
from fight import Hero, plural
from fight_screen import LEAVE, FightScreen
from level import WAY_NAMES, WAYS
from maps import draw_big, draw_small
from mire_trade import MireTrade
from parts import VIEW, draw_cards, draw_keys, draw_story
from sheet import Sheet
from treasure import treasures, warnings

FRAMES, PAUSE = 4, 38                # pictures for one step or turn, and the milliseconds between them
BOB = (2, 3, 2, 0)                   # how far the torch drops during a step
LEFT, TOP = VIEW[0] + 6, VIEW[1] + 6

SAID = {
    "opened": ("The door", "The latch lifts, and it swings heavily open."),
    "deep": ("Deep water", "The floor stops here. The torch shows black water, and no bottom, and once, something white. Nobody swims "
                           "that in armour.\n\nThere must be a way to let it out."),
    "jammed": ("A jammed door", "It is swollen tight in its frame. The strongest of you could force it, with a lot of "
                                "noise.\n\nFace it and press F to try."),
    "locked": ("A locked door", "A good lock, and well oiled. Somebody cares about what is in there.\n\n"
                                "Face it and press P to let a thief try."),
}
WON = "The fight is won."
TAKEN = "You have taken everything here that was worth having."
COMING = "Something heard that. It is coming this way."
BESIDE = (-.22, .22, 0, .4)          # where the wanderers stand, left and right of the middle of the way
RAN = "You catch your breath. They are still in there, and they know you now."


class Explore:
    loop = "torch"                   # the sound that goes on all the time
    painters = {}                    # level name -> Painter: made the first time it is needed, then kept

    def __init__(self, adventure, level, go_home, title_screen, outside=None, stairs=None):
        """go_home(carried): called when the party is carried home after losing a fight. outside(cave): when it walks out; without it,
        it goes home then too. stairs: (square, direction, steps so far) when it comes from another level."""
        self.outside = outside
        if level.name not in Explore.painters:
            Explore.painters[level.name] = Painter(level.roof, level.stone, level.water)
        self.painter = Explore.painters[level.name]
        self.adventure, self.cave = adventure, adventure.enter(level, *(stairs or ()))
        self.figures = self.in_sight()
        self.go_home, self.title_screen = go_home, title_screen
        self.window = None
        self.coming = []             # the pictures still to show: (x, y, turn, bob)
        self.moving = None           # the key being carried out
        self.waiting = None          # a key pressed meanwhile
        self.fight = None            # a fight about to start: (the room's name, where the party came from)
        self.turning_up = None       # a Band about to show itself, when this step is over
        self.asking = None           # (room, where the party came from) while its people wait for an answer
        self.band = None             # the Band in front of the party, while the player chooses what to do
        self.leaving = False
        self.big_map = False         # the whole map is open, in place of the view
        self.left_foot = False
        self.flicker = 0
        self.rows = None
        self.story = (level.name, level.hello)
        if stairs:
            self.cave.visited.add(self.cave.room().name)
            self.story = (level.name, self.cave.room().arrive)
        self.stand()

    def in_sight(self):
        """Everybody at home, and the treasure nobody has taken yet."""
        cave = self.cave
        return inhabitants(cave.level, cave.beaten, cave.survivors, cave.away | cave.lost) + treasures(cave.level, cave.taken, cave.moved) + warnings(cave)

    # ---------- moving ----------
    def stand(self):
        """The party stands still in the middle of its square."""
        self.pose = (self.cave.at[0] + 0.5, self.cave.at[1] + 0.5, self.cave.facing, 0)
        self.rows = None

    def key(self, window, name):
        self.window = window
        if self.coming:
            # A held key would pile up, so walking on needs a new press. Turns may be tapped quickly.
            if name != self.moving or name in ("left", "right"):
                self.waiting = name
            return
        if self.band and not self.leaving and name in ("f", "h", "t", "return", "space"):
            self.answer({"h": "hide", "t": "talk"}.get(name, "fight"))
            return
        if self.asking and not self.leaving and name in ("f", "t", "return", "space"):
            self.reply(name != "t")
            return
        if self.asking and not self.leaving and name == "l" and feud.possible(self.adventure):
            self.lie()
            return
        if name == "m" or name == "escape" and self.big_map:
            self.leaving = False
            self.show_map(not self.big_map)
            return
        if name == "escape":
            if self.leaving:
                window.show(self.title_screen)
            else:
                self.leaving = True
                window.redraw()
            return
        if self.leaving:
            self.leaving = False
            window.redraw()
            return
        if name in ("d", "e", "l") and not self.band and not self.asking and traps.ahead(self.cave):
            {"d": self.disarm, "e": self.edge_past, "l": self.lure}[name]()
            return
        if name == "c":
            self.open_sheet(0)
        elif self.band or self.asking:
            return                   # no walking away from them without hiding, talking or fighting
        elif name == "f":
            self.force()
        elif name == "g" and self.at_wheel():
            self.turn_wheel()
        elif name == "g" and self.cave.at in self.cave.level.stairs:
            self.climb()
        elif name == "t" and self.can_trade():
            self.trade()
        elif name == "t":
            self.scout()
        elif name == "p" and self.can_steal():
            self.steal()
        elif name == "p":
            self.pick_lock()
        elif name == "h":
            self.listen()
        elif name == "k":
            self.pick_pocket()
        elif name == "s":
            self.search()
        elif name == "l":
            self.plant()
        elif name == "q":
            self.creep()
        elif name == "n":
            self.throw_noise()
        elif name in ("left", "right"):
            self.turn(name, 1 if name == "right" else -1)
        elif name in ("up", "down"):
            self.walk(name)

    def open_sheet(self, number):
        if not self.coming and not self.fight:
            self.leaving = False
            self.window.play("page")
            self.window.show(Sheet(self.adventure, number, "cave", self))

    def show_map(self, big):
        self.big_map = big
        self.window.play("page")
        self.window.redraw()

    def turn(self, name, way):
        x, y, turn, _ = self.pose
        self.cave.turn(way)
        self.go(name, [(x, y, turn + way * i / FRAMES, 0) for i in range(1, FRAMES + 1)])

    def walk(self, name, careful=False):
        """careful: they have edged past the trap in front."""
        (x, y, turn, _), room, came_from = self.pose, self.cave.room(), self.cave.at
        way = self.cave.facing if name == "up" else (self.cave.facing + 2) % 4
        onto = (came_from[0] + WAYS[way][0], came_from[1] + WAYS[way][1])
        if not careful and traps.armed(self.cave, onto) and self.stopped_by_trap(onto, name):
            return
        happened = self.cave.step(name == "up")
        if happened == "moved":
            self.left_foot = not self.left_foot
            self.window.play("step1" if self.left_foot else "step2")
            nx, ny = self.cave.at[0] + 0.5, self.cave.at[1] + 0.5
            self.look_round(room)
            if not careful and traps.armed(self.cave, onto):
                self.window.play("crash")
                self.story = ("A trap!", "\n\n".join(traps.spring(self.cave, self.adventure.heroes, onto)))
                if not any(Hero(hero).standing for hero in self.adventure.heroes):
                    self.adventure.back_to_town(carried=True)
                    self.go_home(True)
                    return
            self.meet(room, came_from)
            if not self.fight:
                self.turning_up = wandering.step_taken(self.cave)
                if self.cave.warning:
                    self.cave.warning = False
                    self.window.play("stuck", 0.3)
                    self.story = ("Listen!", "Somewhere behind the rock something very long drags itself over stone, and stops. It is "
                                             "nearer than it was.\n\nQ: creep along.  N: throw a noise.")
            self.go(name, [(x + (nx - x) * i / FRAMES, y + (ny - y) * i / FRAMES, turn, BOB[i - 1])
                           for i in range(1, FRAMES + 1)])
        elif happened == "out" and self.outside:
            self.outside(self.cave)
        elif happened == "out":
            self.adventure.back_to_town()
            self.go_home(False)
        elif happened == "rock":
            self.window.play("bump", 0.5)
        elif happened in SAID:
            self.window.play({"opened": "door", "jammed": "stuck", "locked": "locked", "deep": "bump"}[happened], 0.6)
            self.story = SAID[happened]
            self.rows = None
            self.window.redraw()

    def at_wheel(self):
        return self.cave.at == self.cave.level.wheel and not self.cave.drained

    def turn_wheel(self):
        """Let the deep water out."""
        self.cave.drained = True
        self.window.play("crash")
        self.refresh()
        self.tell("The wheel turns", "It takes all of you. Rust breaks, the wheel screams, and far below a gate falls open. The thunder in the "
                                     "wall grows quiet, and somewhere a long, long breath is drawn. The deep water is running out.", wandering.noise(self.cave))

    def climb(self):
        """Take the stairs the party stands on."""
        from lairs import level_called
        name, spot, facing, way = self.cave.level.stairs[self.cave.at]
        self.window.play("step1")
        self.window.later(180, lambda: self.window.play("step2"))
        self.window.show(Explore(self.adventure, level_called(name, self.adventure), self.go_home, self.title_screen, self.outside,
                                 (spot, facing, self.cave.steps)))

    # ---------- traps ----------
    def stopped_by_trap(self, spot, name):
        """In front of a trap the party knows, or that the thief notices just in time."""
        cave = self.cave
        if spot not in cave.traps_known:
            if spot in cave.traps_passed:
                return False
            cave.traps_passed.add(spot)
            found = traps.notice(cave, self.adventure.heroes, [spot])
            if not found:
                return False
            self.window.play("stuck", .3)
            self.found_trap(*found)
            return True
        trap = traps.armed(cave, spot)
        self.window.play("bump", .5)
        self.tell(trap.name[0].upper() + trap.name[1:], trap.found + "\n\n" + (self.trap_choices() if name == "up" else "It is behind you."))
        return True

    def found_trap(self, hero, trap):
        self.refresh()
        self.tell("\"Stop!\"", f"{hero['name'].split()[0]} has found {trap.name}. {trap.found}\n\n{self.trap_choices()}")

    def trap_choices(self):
        hero, (clumsy, needs, rope) = traps.thief(self.adventure.heroes), traps.careful(self.adventure.heroes)
        return (f"Disarm: {traps.chance(hero)} in 100. " if hero else "") + \
            f"Edge past: {clumsy['name'].split()[0]} needs {needs} or less on 1d20{', with the rope' if rope else ''}."

    def disarm(self):
        done = traps.disarm(self.cave, self.adventure.heroes)
        if not done:
            self.tell("A trap", "None of you knows how to take one apart.")
            return
        hero, rolled, needs, how, words = done
        self.window.play({"done": "locked", "fails": "stuck", "sprung": "crash"}[how])
        self.refresh()
        said = f"{hero['name'].split()[0]} kneels down. Rolled {rolled}, needs {needs} or less. "
        heard = how != "done" and wandering.noise(self.cave)
        if how == "sprung":
            self.after_trap("A slip", [said, *words], heard)
        else:
            self.tell("Disarmed" if how == "done" else "Not yet", said + (
                "A click, and it is only a thing on the floor." if how == "done" else "It won't come loose, but it hasn't gone off either."), heard)

    def edge_past(self):
        hero, rolled, needs, words = traps.edge_past(self.cave, self.adventure.heroes)
        said = f"One at a time, backs to the wall. {hero['name'].split()[0]} goes last. Rolled {rolled}, needs {needs} or less."
        if words:
            self.window.play("crash")
            self.refresh()
            self.after_trap("So nearly", [said, *words], wandering.noise(self.cave))
            return
        self.walk("up", careful=True)
        if not self.fight and not self.turning_up:
            self.story = ("Past it", said + " Everybody is across.")

    def after_trap(self, title, words, heard):
        """It went off. If that was the last of them, the guards carry the party home."""
        if not any(Hero(hero).standing for hero in self.adventure.heroes):
            self.adventure.back_to_town(carried=True)
            self.go_home(True)
            return
        self.tell(title, "\n\n".join(words), heard)

    def lure(self):
        """Make a noise and let whoever comes walk into it."""
        came = traps.lure(self.cave, self.adventure.heroes)
        if not came:
            self.tell("Nobody comes", "You whistle, and wait. There is nobody left to hear it, or no way for them to come.")
            return
        band, battle, words = came
        self.window.play("crash")
        self.cave.angry = self.cave.angry or band.wander.talks

        def is_over(winner):
            self.finish_fight(winner, self.adventure.after_wandering(self.cave, band, battle), "In the tunnels")
        if battle.winner:
            gains = self.adventure.after_wandering(self.cave, band, battle)
            self.refresh()
            self.tell("Into the trap", "\n\n".join([words, *gains]))
            return
        self.refresh()
        self.window.show(FightScreen(self.adventure, battle, ("Into the trap", words + "\n\n(Space to fight)"), is_over, self.title_screen))

    def look_round(self, room_before):
        """What to say after a step."""
        cave, room = self.cave, self.cave.room()
        thing = next((t for t in cave.level.things if t.at == cave.at), None)
        if room and room != room_before:
            title = room.name[0].upper() + room.name[1:]
            if room.name in cave.visited:
                self.story = (title, "You have been here before.")
            else:
                cave.visited.add(room.name)
                self.window.play("room")
                self.story = (title, room.arrive)
        elif not room:
            self.story = ("In the tunnels", cave.level.tunnels)
        if thing:
            here = {n for n, find in enumerate(cave.level.finds) if find.where == cave.at}
            self.story = (self.story[0], TAKEN if here and here <= cave.taken else thing.look)
            read = talents.read(cave, self.adventure.heroes, thing.what)
            if read:
                self.story = (self.story[0], f"{thing.look}\n\n{read}")
            told = traitor.look_at(self.adventure, thing.what)
            if told:
                self.story = ("A clue", told)
                self.window.play("page")
        feeling = talents.sense(cave, self.adventure.heroes)
        if feeling:
            self.window.play("stuck", .3)
            self.story = ("A bad feeling", feeling)
        found = self.adventure.pick_up(cave, cave.at) if not cave.friends else []
        if room and room.name in cave.beaten:        # everybody from here may have fallen while wandering about
            found += self.adventure.pick_up(cave, room.name) if not cave.friends else []      # a guest has to mean it: steal()
        if found:
            self.window.play("coins", .2)
            self.story = (self.story[0], "\n\n".join([self.story[1], *found]))

    def meet(self, room_before, came_from):
        """Somebody who wants to fight may live here."""
        room = self.cave.room()
        if room and room != room_before and not self.cave.friends and room.name not in self.cave.beaten and residents(self.cave.level, room.name):
            self.fight = (room.name, came_from)

    def will_talk(self, room):
        """The Grenn on the ledge talk first, as long as the party has done them no harm."""
        cave = self.cave
        ready = clans.truce_ready(self.adventure) and cave.level.name == clans.GRENN           # then they swallow a lot
        return room == cave.level.parley and (not cave.angry or ready) and room not in cave.scouted

    def reply(self, fight):
        """An answer to people who talk first: fight, or talk and go."""
        asked, self.asking = self.asking, None
        if fight:
            self.fight = asked
            self.start_fight()
            return
        if self.cave.level.friendly:
            self.cave.friends = True
            self.window.play("town")
            self.tell("Guests", mire_mound.WELCOME.format(name=wandering.speaker(self.adventure.heroes)["name"].split()[0]))
            return
        words, gold = self.adventure.parley(self.cave)
        self.cave.at = asked[1]
        self.window.play("coins" if gold else "click")
        self.stand()
        self.tell("Talking with the Grenn", words)

    def listen(self):
        """The thief puts an ear to the door."""
        if not talents.door_ahead(self.cave):
            return
        hero, rolled, chance, heard = talents.listen(self.cave, self.adventure.heroes)
        if not hero:
            self.tell("At the door", "You hear your own boots, and your own breath. A thief would hear more.")
            return
        self.window.play("cloth")
        self.tell("At the door", f"{hero['name'].split()[0]} puts an ear to the wood. Rolled {rolled}, needs {chance} or less.\n\n{heard}")
        self.turning_up = talents.pass_time(self.cave, rules.LISTEN_STEPS)
        if self.turning_up:
            self.face_band()

    def pick_pocket(self):
        """Back among people who suspect nothing."""
        room = talents.pocket_room(self.cave)
        if not room or not talents.best(self.adventure.heroes, "pick pockets"):
            return
        hero, rolled, chance, words = talents.pick_pocket(self.adventure, self.cave)
        said = f"{hero['name'].split()[0]} goes back in. Rolled {rolled}, needs {chance} or less. "
        if words:
            self.window.play("coins")
            self.tell("Light fingers", said + words)
            return
        self.caught(hero, room, said + "A hand closes round a wrist. The others will need a moment to get there!")

    def caught(self, hero, room, words):
        """The thief was noticed in a room, and is alone until the others catch up."""
        way = self.cave.lived_in()[1]
        came_from = ([self.cave.at] + way)[-2]
        self.cave.at = way[-1]
        self.cave.visited.add(room)
        self.cave.look()
        self.story = ("Heard!", words)
        self.fight = room, came_from
        self.start_fight(hero)

    def can_steal(self):
        """There is something to take in a storeroom of the people whose guest the party is."""
        cave, room = self.cave, self.cave.room()
        return cave.friends and bool(room) and room.name in cave.level.stores and any(
            find.where == room.name and n not in cave.taken for n, find in enumerate(cave.level.finds))

    def steal(self):
        self.window.play("coins")
        self.tell("Thieves", "\n\n".join(self.adventure.pick_up(self.cave, self.cave.room().name)))
        self.refresh()

    def can_trade(self):
        room = self.cave.room()
        return self.cave.friends and bool(room) and room.name == mire_mound.HALL

    def trade(self):
        self.window.play("page")
        self.window.show(MireTrade(self.adventure, self))

    def lie(self):
        """Tell the Grenn that the Tusks are coming for them."""
        believed, rolled, chance = feud.lie(self.adventure, self.cave)
        name = wandering.speaker(self.adventure.heroes)["name"].split()[0]
        words = f"\"The Tusks are coming down for your stores,\" says {name}. \"We heard them counting clubs.\" Rolled {rolled}, " \
                f"needs {chance} or less.\n\n"
        asked, self.asking = self.asking, None
        if believed:
            self.cave.at = asked[1]
            self.window.play("click")
            self.stand()
            self.tell("A useful lie", words + "The scout's eyes go wide. \"Let them come. No. Let's go first.\" Behind the ledge "
                                              "somebody is already shouting for bows. Better be far away tonight.")
            return
        self.story = ("They don't believe it", words + "\"The Tusks can't count,\" says the scout, and draws a bow.")
        self.fight = asked
        self.start_fight()

    def creep(self):
        """Slow and quiet, or back to walking. Only where something listens."""
        if not wandering.hunting(self.cave):
            return
        thief = any(one["class"] == "thief" and one["condition"] == "alive" and one["hit_points"] > 0 for one in self.adventure.heroes)
        self.cave.creeping = False if self.cave.creeping else "thief" if thief else "slowly"
        self.window.play("cloth")
        self.tell("On tiptoe" if self.cave.creeping else "Walking", (
            "You wrap your boots in rags and move one at a time. It takes twice as long, but hardly makes a sound."
            + (" The thief goes first, and shows you where to step." if thief else "")) if self.cave.creeping else
            "You walk on as usual. Your steps ring through the tunnel.")

    def throw_noise(self):
        """The magic-user sends the hunter after a noise that isn't there."""
        if not wandering.hunting(self.cave):
            return
        done = self.adventure.throw_noise(self.cave)
        if not done:
            self.tell("Fooling the wyrm", "That takes a magic-user with a spell still ready.")
            return
        hero, spell = done
        self.window.play("magic")
        self.tell("A voice in the dark", f"{hero['name'].split()[0]} bends the magic of {spell} into something else: far away, somebody "
                                         "laughs, and runs. Stone scrapes as something very long turns round to follow.")

    def plant(self):
        """Leave the Grenn's arrows where the Tusks will find them."""
        if feud.can_plant(self.adventure, self.cave):
            feud.plant(self.adventure)
            self.window.play("cloth")
            self.tell("Grey feathers", "You push the Grenn's arrows into the dead boar, one by one, and tread some grey feathers "
                                       "into the straw.\n\nThe Tusks loved that beast. Better be far away tonight.")

    def scout(self):
        """Send the thief to look at the room ahead."""
        hero, rolled, chance, room = self.adventure.scout(self.cave)
        if not room:
            self.tell("Scouting ahead", "There is nobody to spy on straight ahead, as far as you can tell.")
            return
        if not hero:
            self.tell("Scouting ahead", "None of you can move quietly enough for that.")
            return
        name = hero["name"].split()[0]
        words = f"{name} slips off into the dark. Rolled {rolled}, needs {chance} or less. "
        if rolled <= chance:
            people = [residents(self.cave.level, room)[n][0] for n in self.cave.present(room)]
            counts = [f"{people.count(kind)} {kind if people.count(kind) == 1 else plural(kind)}" for kind in dict.fromkeys(people)]
            self.window.play("cloth")
            self.tell("Back without a sound", f"{words}In {room}: {' and '.join(counts)}. " + (
                "They suspect nothing: go in, and you take them by surprise." if room in self.cave.scouted else
                "They have been warned, and they are waiting for you."))
            return
        self.caught(hero, room, f"{words}A stone rolls. They are on their feet, and {name} is alone until you catch up.")

    def start_fight(self, alone=None):
        """alone: the hero who was caught scouting."""
        (room, came_from), self.fight, self.waiting = self.fight, None, None
        self.window.play("danger")
        battle = Battle.in_room(self.cave, room, came_from, self.adventure.heroes)
        self.cave.angry = True
        asleep = wandering.hunting(self.cave) and room == self.cave.level.hunter.home and self.cave.noise < rules.WYRM_ASLEEP
        battle.scouted = room in self.cave.scouted or asleep
        if asleep:
            self.story = (self.story[0], self.story[1] + "\n\nIt hasn't heard you. Strike first!")
        self.cave.scouted.discard(room)
        battle.alone = next((piece for piece in battle.heroes if piece.body.character is alone), None)

        def is_over(winner):
            self.finish_fight(winner, self.adventure.after_fight(self.cave, room, battle, came_from), self.story[0])
        title, words = self.story
        self.window.show(FightScreen(self.adventure, battle, (title, words + "\n\n(Space to fight)"), is_over,
                                     self.title_screen))

    # ---------- wandering monsters ----------
    def face_band(self):
        """They are there: turn towards them, and ask what to do."""
        self.band, self.turning_up, self.waiting = self.turning_up, None, None
        cave, way = self.cave, [self.cave.at, *self.band.way]
        cave.facing = WAYS.index((way[1][0] - way[0][0], way[1][1] - way[0][1]))
        dx, dy = WAYS[cave.facing]
        far = 2 if way[2] == (way[0][0] + 2 * dx, way[0][1] + 2 * dy) else 1
        x, y = way[0][0] + .5 + dx * far, way[0][1] + .5 + dy * far
        people = [standing_figure(look, x - dy * side + dx * .15 * i, y + dx * side + dy * .15 * i, i % 2 == 1)
                  for i, ((_, look), side) in enumerate(zip(self.band.members, BESIDE if len(self.band.members) > 1 else (0,)))]
        self.figures = self.in_sight() + people
        self.big_map = False
        self.window.play("danger")
        words = f"{self.band.name[0].upper()}{self.band.name[1:]} in the torchlight!"
        chance = wandering.talk_chance(self.adventure.heroes)
        self.story = ("Somebody is coming", f"{words}\n\nHiding works {wandering.rules.HIDE_CHANCE} times in 100. " + (
            f"Talking: {chance}, with {wandering.speaker(self.adventure.heroes)['name'].split()[0]} doing it."
            if self.band.wander.talks else "There is no talking to these."))
        self.stand()
        self.window.redraw()

    def answer(self, what):
        """fight, hide or talk."""
        band = self.band
        if what == "talk" and not band.wander.talks:
            return
        if what == "fight":
            self.fight_band("You raise your weapons.")
        elif what == "hide":
            if wandering.hide():
                self.let_go("Not a sound", "You press against the cold rock and hold your breath. " + (
                    "Coil after coil slides past, close enough to touch." if band.wander is self.cave.level.hunter else "They go by."))
            else:
                self.fight_band("They sniff the air, and look straight at you.")
        elif wandering.talk(self.adventure.heroes):
            self.let_go("Fair words", "They look at your weapons, and at each other. They have somewhere else to be.")
        else:
            self.fight_band("They listen with their heads on one side. Then they reach for their weapons.")

    def let_go(self, title, words):
        self.band, self.story = None, (title, words)
        self.refresh()
        self.window.redraw()

    def refresh(self):
        """Who can be seen, after something changed."""
        self.figures = self.in_sight()
        self.stand()

    def fight_band(self, words):
        band, self.band = self.band, None
        self.cave.angry = self.cave.angry or band.wander.talks
        battle = wandering.fight(self.cave, band, self.adventure.heroes)

        def is_over(winner):
            self.finish_fight(winner, self.adventure.after_wandering(self.cave, band, battle), "In the tunnels")
        self.window.show(FightScreen(self.adventure, battle, ("Wandering monsters", words + "\n\n(Space to fight)"), is_over,
                                     self.title_screen))

    def force(self):
        """Throw somebody at the jammed door in front."""
        if not self.cave.jammed_ahead():
            return
        hero, rolled, needs, heard = self.adventure.force_door(self.cave)
        done = rolled <= needs
        self.window.play("crash" if done else "stuck")
        words = f"{hero['name'].split()[0]} throws a shoulder at it. Rolled {rolled}, needs {needs} or less. " + (
            "It bursts open!" if done else "It groans, and holds.")
        self.story = ("The door gives way" if done else "A jammed door", words + (f"\n\n{COMING}" if heard else "") + (
            "" if done else "\n\nF to try again."))
        self.rows = None
        self.window.redraw()

    def pick_lock(self):
        if not self.cave.locked_ahead():
            return
        if self.cave.key:
            self.adventure.unlock(self.cave)
            self.window.play("door")
            self.tell("The right key", "The third key on the ring fits. It turns without a sound.")
            return
        hero, rolled, chance, heard = self.adventure.pick_lock(self.cave)
        if not hero:
            self.window.play("locked")
            self.tell("A locked door", "None of you knows how to pick a lock.")
            return
        done, name = rolled <= chance, hero["name"].split()[0]
        self.window.play("door" if done else "locked")
        words = f"{name} kneels down with a bent wire. Rolled {rolled}, needs {chance} or less. "
        words += "Click! It swings open." if done else "The lock won't give."
        self.tell("The lock opens" if done else "A locked door", words, heard, "" if done else "P to try again.")

    def search(self):
        hero, rolled, needs, found, heard = self.adventure.search(self.cave)
        seen = traps.notice(self.cave, self.adventure.heroes, traps.near(self.cave))
        if seen:
            self.window.play("stuck", .3)
            self.found_trap(*seen)
            return
        name, where = hero["name"].split()[0], "the walls all round the room" if self.cave.room() else "the rock on both sides"
        words = f"{name} feels along {where}. Rolled {rolled}, needs {needs} or less. "
        if found:
            self.window.play("door")
            which = [WAY_NAMES[self.way_to(spot)] for spot in found]
            words += f"A stone moves! There is a secret door in the {' and the '.join(dict.fromkeys(which))} wall."
        else:
            self.window.play("cloth")
            words += "Nothing. If there is a hidden door here, it hides well."
        self.tell("A secret door!" if found else "Searching", words, heard)

    def way_to(self, spot):
        """The direction (a number in WAYS) of a door from the room or square the party is in."""
        room = self.cave.room()
        inside = (lambda x, y: self.cave.level.room_at(x, y) is room) if room else (lambda x, y: (x, y) == self.cave.at)
        return next(i for i, (dx, dy) in enumerate(WAYS) if inside(spot[0] - dx, spot[1] - dy))

    def tell(self, title, words, heard=False, more=""):
        """Show what came of something the party tried in the cave."""
        self.story = (title, "\n\n".join(line for line in (words, COMING if heard else "", more) if line))
        self.rows = None
        self.window.redraw()

    def finish_fight(self, winner, gains, where):
        """Back to the cave after a fight, or home if it was lost. gains: lines of words."""
        if winner == "monsters":
            self.adventure.back_to_town(carried=True)
            self.go_home(True)
            return
        title, words = ("Back in the tunnel", RAN) if winner == "fled" else (where, WON)
        if wandering.noise(self.cave):
            gains = [*gains, COMING]
        self.story = (title, "\n\n".join([words, *gains]))
        if any("gold" in line or "packs it" in line or "takes it" in line for line in gains):
            self.window.play("coins")
        self.refresh()
        self.window.show(self)

    def go(self, name, poses):
        self.moving, self.coming = name, poses[-1:] if self.big_map else poses
        self.next_picture()

    def next_picture(self):
        window = self.window
        if window.screen is not self or not self.coming:
            return
        self.pose, self.rows = self.coming.pop(0), None
        if self.coming:
            self.draw_view(window)
            window.later(PAUSE, self.next_picture)
            return
        if not self.band:
            self.figures = self.in_sight()           # something may have been picked up
        self.stand()
        window.redraw()
        if self.fight and self.will_talk(self.fight[0]):
            self.asking, self.fight, self.waiting = self.fight, None, None
            self.big_map = False
            self.story = (self.story[0], self.story[1] + "\n\nFight them, or talk?")
            self.window.redraw()
            return
        if self.fight:
            self.start_fight()
            return
        if self.turning_up:
            self.face_band()
            return
        name, self.waiting = self.waiting, None
        if name:
            self.key(window, name)

    def tick(self, window):
        self.flicker = (self.flicker + 1) % 4
        if not self.coming and not self.big_map:
            self.draw_flame(window)

    # ---------- drawing ----------
    def draw_view(self, window):
        if not self.rows:
            x, y, turn, bob = self.pose
            self.rows = self.painter.paint(self.cave.looks_like, x, y, turn, bob, self.figures)
        window.dots("view", self.rows, LEFT, TOP)
        self.draw_flame(window)

    def draw_flame(self, window):
        if self.rows:
            window.dots("flame", self.painter.flame_on(self.rows, self.flicker, self.pose[3]),
                        LEFT + FLAME[0] * theme.PIXEL, TOP + FLAME[1] * theme.PIXEL)

    def draw(self, window):
        self.window = window
        if self.big_map:
            draw_big(window, self.cave, lambda: self.show_map(False))
        else:
            self.draw_first_person(window)
        draw_small(window, self.cave, lambda: self.show_map(not self.big_map))
        draw_story(window, *(LEAVE if self.leaving else self.story))
        draw_cards(window, self.adventure.heroes, open_sheet=self.open_sheet)
        ends = (("M", "close the map"),) if self.big_map else (("M", "map"), ("Esc", "main menu"))
        quiet = (("Q", "walk" if self.cave.creeping else "creep"), ("N", "throw a noise")) if wandering.hunting(self.cave) else ()
        draw_keys(window, (("Up Down", "walk"), ("Left Right", "turn"), ("S", "search"), *quiet, ("C", "sheet" if quiet else "character sheet"), *ends, ("F10", "sound"), *(() if quiet else (("F11", "full screen"),))))

    def draw_first_person(self, window):
        window.panel(*VIEW)
        self.draw_view(window)
        name = self.cave.level.name
        window.box(LEFT, TOP, LEFT + window.text_width(name, 17) + 22, TOP + 30, theme.PANEL_DARK)
        window.text(LEFT + 10, TOP + 15, name, 17, theme.GOLD, anchor="w")
        right, bottom = VIEW[2] - 6, VIEW[3] - 6
        words = f"Gold {int(sum(hero['gold'] for hero in self.adventure.heroes)):,}"
        if self.adventure.loot:
            words += f"  +{self.adventure.loot:,} found"
        window.box(right - window.text_width(words, 15) - 22, TOP, right, TOP + 30, theme.PANEL_DARK)
        window.text(right - 10, TOP + 15, words, 15, theme.GOLD, anchor="e")
        if wandering.hunting(self.cave):
            words, bad = wandering.how_near(self.cave)
            words = f"The wyrm: {words}"
            window.box(LEFT, TOP + 34, LEFT + window.text_width(words, 15) + 22, TOP + 60, theme.PANEL_DARK)
            window.text(LEFT + 10, TOP + 47, words, 15, (theme.DIM, theme.TEXT, theme.GOLD, theme.WARM)[bad], anchor="w")
        if self.band:
            ways = [("F  Fight", "fight", True), ("H  Hide", "hide", True), ("T  Talk", "talk", self.band.wander.talks)]
            for i, (words, what, can) in enumerate(ways):
                x = LEFT + 24 + i * 190
                window.button(x, bottom - 56, x + 176, bottom - 18, words, lambda what=what: self.answer(what), enabled=can)
            return
        if self.asking:
            ways = [("F  Fight", lambda: self.reply(True)), ("T  Talk", lambda: self.reply(False))]
            if feud.possible(self.adventure):
                ways.append((f"L  Blame the Tusks ({feud.lie_chance(self.adventure)}%)", self.lie))
            for i, (words, do) in enumerate(ways):
                x = LEFT + 24 + i * 190
                window.button(x, bottom - 56, x + (176 if i < 2 else 330), bottom - 18, words, do)
            return
        for x0, x1, key in ((LEFT, LEFT + 200, "left"), (LEFT + 200, right - 200, "up"), (right - 200, right, "right")):
            window.click_area(x0, TOP, x1, bottom, lambda key=key: self.key(window, key))
        if feud.can_plant(self.adventure, self.cave) and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 324, bottom - 18, "L  Leave the Grenn's arrows", self.plant)
            return
        if self.at_wheel() and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 264, bottom - 18, "G  Turn the wheel", self.turn_wheel)
            return
        if self.cave.at in self.cave.level.stairs and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 244, bottom - 18, f"G  Go {self.cave.level.stairs[self.cave.at][3]}", self.climb)
            return
        if traps.ahead(self.cave) and not self.coming:
            able = traps.thief(self.adventure.heroes) is not None
            for i, (words, do, can) in enumerate((("D  Disarm it", self.disarm, able), ("E  Edge past", self.edge_past, True),
                                                  ("L  Lure one in", self.lure, True))):
                x = LEFT + 24 + i * 200
                window.button(x, bottom - 56, x + 188, bottom - 18, words, do, enabled=can)
            return
        if self.cave.jammed_ahead() and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 244, bottom - 18, "F  Force the door", self.force)
        if self.cave.locked_ahead() and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 244, bottom - 18, "P  Use the key" if self.cave.key else "P  Pick the lock", self.pick_lock)
        if talents.door_ahead(self.cave) and not self.coming and talents.best(self.adventure.heroes, "hear noise"):
            x = LEFT + (256 if self.cave.locked_ahead() or self.cave.jammed_ahead() else 24)
            window.button(x, bottom - 56, x + 220, bottom - 18, "H  Listen", self.listen)
        if self.can_steal() and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 244, bottom - 18, "P  Pocket it", self.steal)
        if self.can_trade() and not self.coming:
            window.button(LEFT + 24, bottom - 56, LEFT + 264, bottom - 18, "T  Sit with the elder", self.trade)
        elif not self.coming and not self.cave.friends and self.cave.lived_in()[0] and any(hero["class"] == "thief" for hero in self.adventure.heroes):
            window.button(LEFT + 24, bottom - 56, LEFT + 244, bottom - 18, "T  Scout ahead", self.scout)
            if talents.pocket_room(self.cave):
                window.button(LEFT + 256, bottom - 56, LEFT + 476, bottom - 18, "K  Pick a pocket", self.pick_pocket)
