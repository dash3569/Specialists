"""One fight on a grid: who stands where, whose turn it is, and what may be done (no tkinter).

Every square of the cave becomes SPLIT x SPLIT fight squares, so a spot here is (cave x * SPLIT + 0 or 1, ...).
How a round goes: the sides act in the order of their dice. turn says who acts now: "heroes", "monsters" or "over".
    heroes:   walk(), attack(), tend(), swap(), run(), end() and repeat() for any hero who isn't done. The last one to
              finish hands over to the other side.
    monsters: call monster_moves(), then monster_strikes(), again and again until turn changes.
On tied dice both sides act before any blow lands: they wait in `pending`. log holds what happened, in plain words.
It ends when one side is gone. winner: "heroes", "monsters", or "fled" when the party got away the way it came in (`out`).
Monsters can lose their nerve and run for the other ways out of the room (`exits`); those who make it are in `fled`.
"""
import rules_tables as rules
import tactics
from creatures import residents
from level import DOOR, DOORS, JAMMED, LOCKED, ROCK, SECRET
from fight import Harm, Hero, Monster, apply_phase, attacks_per_round, initiative, strike, surprise

SPLIT = 2
ROUND_ABOUT = [(x, y) for y in (-1, 0, 1) for x in (-1, 0, 1) if x or y]
DEAD_END = 4                 # a tunnel with fewer cave squares than this is no way to escape
HELPLESS = {"sleep": "wakes up!", "hold person": "can move again!", "hold monster": "can move again!", "web": "tears loose from the web!",
            "stinking cloud": "can breathe again.", "venom": "shakes off the venom.",
            "grave cold": "feels warm again."}              # spells that stop somebody, and what is said when they end
AT_MERCY = {"sleep", "hold person", "hold monster"}      # one blow is enough
WHILE = 99                   # rounds, for spells that last until something ends them
WIDEST = 13                  # cave squares of a room that a fight uses, from left to right
APART = 3                    # nobody starts closer to the party than this


class Piece:
    """Somebody in the fight. body is a Hero or a Monster from fight.py."""
    def __init__(self, body, name, look, at, side):
        self.body, self.name, self.look, self.at, self.side = body, name, look, at, side
        self.facing = (0, -1)
        self.foe = None              # who they are fighting hand to hand
        self.unaware = False         # taken by surprise, and the first round isn't over
        self.steps, self.swings, self.done = 0, 0, True
        self.free = True             # can still take a free swing at somebody who turns away, this round
        self.effects = {}            # spells working on them: {name: rounds left}
        self.caught_by = {}          # {spell: the level of whoever cast it on them}, for dispel magic
        self.images = 0              # copies made by "mirror image"
        self.hurt = False            # wounded this round, so no casting
        self.last = None             # what repeat() does: ("attack", piece), ("run", None) or ("end", None)
        self.fleeing = False         # a monster whose nerve has broken
        self.tested = False          # a monster that has already checked its own nerve
        self.plan = None             # what a monster is about to do: the hero it goes for, or "run"
        self.gone = False            # out of the fight on their own feet; at is None then
        self.spells_left = (body.kind.breath[1] if body.kind.breath else body.kind.casts) if side == "monsters" else 0
        self.prayed = False          # a cleric who has tried to turn the dead, see turning.py
        self.number = None           # a monster's place in creatures.residents()

    @property
    def standing(self):
        return self.body.standing and not self.gone

    @property
    def asleep(self):
        return "sleep" in self.effects

    @property
    def helpless(self):
        """Asleep, held, stuck or sick: they can do nothing."""
        return any(spell in HELPLESS for spell in self.effects)

    @property
    def at_mercy(self):
        return any(spell in AT_MERCY for spell in self.effects)

    @property
    def weapon(self):
        return self.body.character.weapon_in_hand() if self.side == "heroes" else None

    def shoots(self, weapon=None):
        weapon = weapon or self.weapon
        return bool(weapon) and weapon["name"] in rules.MISSILE_WEAPONS


def far(a, b):
    """Squares between two spots, counting a slanting step as one."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def corners(cave, room, came_from):
    """The corners of a room. Only the part near the party if it is very wide, or nobody could see who is who on the screen."""
    left, top, right, bottom = cave.level.rooms[room].corners
    if right - left >= WIDEST:
        left = max(left, min(came_from[0] - WIDEST // 2, right - WIDEST + 1))
        right = left + WIDEST - 1
    return left, top, right, bottom


def ground(cave, room, came_from):
    """The fight squares of a room, with the way the party came in by. Returns (all squares, where the party starts)."""
    left, top, right, bottom = corners(cave, room, came_from)
    inside = {(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)}
    squares = {spot for spot in inside if cave.looks_like(*spot) == "open"}
    squares.add(came_from)
    behind = [(came_from[0] + dx, came_from[1] + dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))]
    squares.update(spot for spot in behind if cave.looks_like(*spot) in ("open", "doorway"))

    return {small for spot in squares for small in split(spot)}, split(came_from)


def split(spot):
    """The fight squares of a cave square."""
    return [(spot[0] * SPLIT + i, spot[1] * SPLIT + j) for j in range(SPLIT) for i in range(SPLIT)]


def ways_out(cave, room, came_from):
    """(exits, out). exits: where monsters can run, {fight square: (the cave square beyond it, the direction)}. They
    don't run past the party, through stuck doors, through a secret door the party hasn't found, or into a dead end.
    out: the fight squares where a hero who runs leaves the fight."""
    left, top, right, bottom = cave.level.rooms[room].corners
    exits, inside = {}, {(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)}
    left, top, right, bottom = corners(cave, room, came_from)
    opened = {cave.level.tile(*spot) for spot in cave.opened}
    shut = "".join(letter for letter in JAMMED + LOCKED + SECRET if letter not in opened)
    for x in range(left, right + 1):
        for y in range(top, bottom + 1):
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                beyond = (x + dx, y + dy)
                tile = cave.level.tile(*beyond)
                if beyond in inside or beyond == came_from or tile == ROCK \
                        or tile in DOORS and tile != DOOR and beyond not in cave.opened \
                        or len(cave.level.reach(beyond, shut, inside | {came_from})) < DEAD_END:
                    continue
                for spot in split((x, y)):
                    if (spot[0] + dx, spot[1] + dy) in split(beyond):
                        exits[spot] = beyond, (dx, dy)
    tunnel = [(came_from[0] + dx, came_from[1] + dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))]
    tunnel = [(x, y) for x, y in tunnel if cave.looks_like(x, y) in ("open", "doorway")
              and (x, y) not in inside] or [came_from]
    return exits, {small for spot in tunnel for small in split(spot)}


class Battle:
    def __init__(self, heroes, foes, squares, start, low_roof=False, exits=None, out=(), easy=False):
        """heroes: characters. foes: [(kind, look, x, y)] in fight squares. start: the party's squares.
        exits, out: see ways_out(). easy: weaker monsters."""
        self.exits, self.out = exits or {}, set(out)
        self.squares, self.low_roof = squares, low_roof
        middle = (sum(x for x, _ in squares) / len(squares), sum(y for _, y in squares) / len(squares))
        front = sorted(start, key=lambda s: (s[0] - middle[0]) ** 2 + (s[1] - middle[1]) ** 2)
        able = [hero for hero in heroes if Hero(hero).standing]
        self.heroes = [Piece(Hero(hero), hero["name"].split()[0], None, at, "heroes") for hero, at in zip(able, front)]
        self.monsters, taken = [], {piece.at for piece in self.heroes}
        for kind, look, x, y in foes:
            free = [s for s in squares if s not in taken]
            at = min(free, key=lambda s: (min(far(s, h.at) for h in self.heroes) < APART, far(s, (x, y)), s))
            taken.add(at)
            self.monsters.append(Piece(Monster(kind, easy), f"the {kind}", look, at, "monsters"))
        for piece in self.heroes + self.monsters:
            others = self.monsters if piece.side == "heroes" else self.heroes
            self.face(piece, min(others, key=lambda other: far(piece.at, other.at)).at)
        self.scouted = False         # the thief has seen them, and they haven't seen the thief
        self.alone = None            # the thief who was heard: nobody else can do anything in the first round
        self.stone = None            # the colour of the cave
        self.wet = False             # black water on the floor
        self.spoken = ""             # what came of a spell that a monster cast just now, for the screen
        self.outdoors = None         # "day" or "night" for a fight under the sky
        self.band, self.nerve_tested = len(self.monsters), False
        self.beaten = []             # monsters who fell
        self.fled, self.doors_used = [], set()       # monsters who got away, and the cave squares they left through
        self.news = ""               # something the player should be told with the next roll: see take_news()
        self.round, self.dice, self.tied = 0, (0, 0), False
        self.coming, self.pending, self.log = [], [], []
        self.turn, self.winner, self.active = "start", None, None

    @classmethod
    def in_room(cls, cave, room, came_from, heroes):
        squares, start = ground(cave, room, came_from)
        people, left, numbers = residents(cave.level, room), cave.survivors.get(room), cave.present(room)
        foes = [(people[n][0], people[n][1], int(people[n][2] * SPLIT), int(people[n][3] * SPLIT)) for n in numbers]
        made = cls(heroes, foes, squares, start, cave.level.low_roof, *ways_out(cave, room, came_from),
                   easy=cave.easy)
        for n, piece in zip(numbers, made.monsters):
            piece.number = n
            if left and n in left:                   # the party ran from these before
                piece.body.set_health(*left[n])
        made.stone, made.wet = cave.level.stone, cave.level.water
        return made

    def survivors(self):
        """Who is still in the room, for Cave.survivors: {number: (hit points, most hit points)}."""
        return {piece.number: (piece.body.hp, piece.body.max_hp) for piece in self.monsters}

    # ---------- rounds ----------
    def begin(self):
        ours, theirs = surprise()[1], surprise()[1]
        if self.scouted:
            ours, theirs = False, True
        if self.alone:
            ours = theirs = False
            self.log.append(f"{self.alone.name} is alone until the others catch up!")
        for piece in self.monsters:
            if piece.body.kind.runner and self.exits:
                piece.fleeing = True
                self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} runs for help!")
        if theirs:
            self.log.append("You take them by surprise!" if not ours else "Both sides are startled.")
            for monster in self.monsters:
                monster.unaware = True
        elif ours:
            self.log.append("They take you by surprise!")
        self.new_round(ours, theirs)

    def new_round(self, ours=False, theirs=False):
        self.round += 1
        for piece in self.heroes + self.monsters:
            piece.free, piece.hurt = True, False
            for spell, left in list(piece.effects.items()):
                piece.effects[spell] = left - 1
                if left <= 1:
                    del piece.effects[spell]
                    piece.images = 0 if spell == "mirror image" else piece.images
                    if spell == "turned":
                        piece.fleeing = False
                    if piece.standing:
                        self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} " + (
                            HELPLESS.get(spell) or ("turns round again!" if spell == "turned" else f"loses the {spell}.")))
        if self.round > 1:
            for piece in self.monsters:
                piece.unaware = False
            for piece in self.heroes:
                if piece.body.bleeding and not piece.gone:
                    piece.body.bleed()
                    dead = piece.body.character["condition"] == "dead"
                    self.log.append(f"{piece.name} {'has bled to death.' if dead else 'is bleeding!'}")
        heroes, monsters, phases = initiative(ours, theirs)
        self.dice = (heroes, monsters)
        self.tied = any(len(sides) > 1 for sides in phases)
        self.coming = [side for sides in phases for side in sides]
        self.next_side()

    def next_side(self):
        while self.coming:
            self.turn = self.coming.pop(0)
            ready = [piece for piece in getattr(self, self.turn) if piece.standing and not piece.helpless]
            if self.alone and self.round == 1 and self.turn == "heroes" and self.alone in ready:
                ready = [self.alone]
            for piece in ready:
                feet = piece.body.character.move() if self.turn == "heroes" else piece.body.kind.move
                piece.steps, piece.swings, piece.done = feet // rules.MOVE_FT_PER_SQUARE * self.hurry(piece), 0, False
            if ready:
                self.active = ready[0] if self.turn == "heroes" else None
                return
        blows, self.pending = self.pending, []
        if blows:
            self.land(blows)
        if self.turn != "over":
            self.new_round()

    def land(self, blows):
        """Damage is done, and whoever can't take it falls."""
        up = [piece for piece in self.heroes + self.monsters if piece.standing]
        apply_phase(blows)
        wounded = [blow.target for blow in blows if blow.damage]
        for piece in up:
            if any(piece.body is one for one in wounded):
                piece.hurt = True
                piece.effects.pop("sleep", None)
                self.stop_chanting(piece)
            if not piece.standing:
                piece.done = True
                if piece.side == "monsters":
                    self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} falls.")
                else:
                    self.log.append(f"{piece.name} {'is dead!' if piece.body.character['condition'] == 'dead' else 'falls!'}")
        self.beaten += [piece for piece in self.monsters if not piece.standing]
        self.monsters = [piece for piece in self.monsters if piece.standing]
        if not any(piece.body.standing for piece in self.heroes):
            self.turn, self.winner = "over", "monsters"
        elif not self.monsters:
            self.turn, self.winner = "over", "heroes"
        elif not any(piece.standing for piece in self.heroes):
            self.turn, self.winner = "over", "fled"          # they drag along whoever is lying there
        else:
            self.test_nerve()

    def stop_chanting(self, piece):
        """Being hurt, or doing anything else, ends a chant."""
        if piece.effects.pop("chant", None):
            piece.last = None
            self.log.append(f"{piece.name} stops chanting.")

    # ---------- nerve, and running away ----------
    def test_nerve(self):
        """OUR RULE (morale): once for all of them when half are down, and once for each who is nearly finished."""
        if not self.exits:
            return                                           # cornered, so they fight
        if not self.nerve_tested and len(self.monsters) * 2 <= self.band:
            self.nerve_tested = True
            brave = all(piece.body.kind.undead for piece in self.monsters)            # the dead fear nothing but a cleric
            if not brave and self.nerve_breaks("Half of them are down"):
                for piece in (one for one in self.monsters if not one.body.kind.undead):
                    piece.fleeing = True
        for piece in self.monsters:
            if not piece.fleeing and not piece.tested and not piece.body.kind.undead and piece.body.hp < piece.body.max_hp * rules.MORALE_HURT_BELOW:
                piece.tested = True
                piece.fleeing = self.nerve_breaks(f"{piece.name[0].upper()}{piece.name[1:]} is badly hurt")

    def nerve_breaks(self, why):
        die = rules.roll(rules.MORALE_DIE)
        runs = die <= rules.MORALE_FLEES_UP_TO
        self.log.append(f"Nerve: rolled {die}. {'They run!' if runs else 'No running yet.'}")
        self.news = f"{why}. Nerve: rolled {die}, " + (
            f"{rules.MORALE_FLEES_UP_TO} or less. Time to run!" if runs else "so no running.")
        return runs

    def take_news(self):
        news, self.news = self.news, ""
        return news

    def run_way(self, piece):
        """The way towards a way out, as far as this one can get now. None if there is no getting through."""
        goals = self.out if piece.side == "heroes" else self.exits
        away = self.away_from(goals, {foe.at for foe in self.monsters + self.heroes if foe.standing and foe.side != piece.side})
        if piece.at not in away:
            return None
        ways = {piece.at: [], **self.ways(piece, leaving_by=goals)}
        return min(ways.items(), key=lambda one: (away.get(one[0], 999), len(self.risk(piece, one[1])), len(one[1])))[1]

    def run_risk(self, hero, way):
        """Everybody who would get a free swing at a hero who runs this way."""
        foes = self.risk(hero, way)
        end = way[-1] if way else hero.at
        return foes | set(self.leaving(hero, end, None)) if end in self.out else foes

    def run(self, piece):
        """Run for it, and leave the fight if a way out is reached. Returns (the way, the free swings), like walk()."""
        walked, swings = self.walk(piece, self.run_way(piece) or [])
        if piece.side == "heroes":
            piece.last = ("run", None)
        if piece.standing and piece.at in (self.out if piece.side == "heroes" else self.exits):
            for foe in self.leaving(piece, piece.at, None):
                if piece.standing:
                    swings.append((foe, self.free_swing(foe, piece)))
            if piece.standing:
                self.leave(piece)
                return walked, swings
        if piece.side == "heroes" or not piece.standing:
            self.finish(piece)
        return walked, swings

    def leave(self, piece):
        piece.gone, piece.done = True, True
        if piece.side == "monsters":
            self.doors_used.add(self.exits[piece.at][0])
            self.monsters.remove(piece)
            self.fled.append(piece)
        piece.at = None
        self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} gets away.")
        if not self.monsters or not any(hero.standing for hero in self.heroes):
            blows, self.pending = self.pending, []
            self.land(blows)                                 # nobody left to fight: this ends it
        self.finish(piece)

    def finish(self, piece):
        """This one has done what they can this round."""
        piece.done = True
        if self.turn == "over":
            return
        waiting = [other for other in getattr(self, self.turn) if not other.done]
        if not waiting:
            self.next_side()
        elif piece is self.active:
            self.active = waiting[0]

    # ---------- the ground ----------
    def steps_from(self, spot):
        """The squares next to this one. Nobody can squeeze past the corner of a rock."""
        x, y = spot
        return [(x + dx, y + dy) for dx, dy in ROUND_ABOUT if {(x + dx, y + dy), (x + dx, y), (x, y + dy)} <= self.squares]

    def standing_at(self, spot):
        return next((p for p in self.heroes + self.monsters if p.at == spot and p.standing), None)

    def fallen_at(self, spot):
        return next((p for p in self.heroes if p.at == spot and not p.standing), None)

    def away_from(self, spots, blocked=()):
        """{square: how many steps it is from the nearest of these spots}, not going through blocked squares."""
        away, edge, n = {}, set(spots) - set(blocked), 0
        while edge:
            away.update((spot, n) for spot in edge)
            edge = {to for spot in edge for to in self.steps_from(spot) if to not in away and to not in blocked}
            n += 1
        return away

    def held(self):
        """OUR RULE (hold the line): {square: the fighter}. A monster that comes to one of these goes no further this
        round. A fighter needs a hand weapon for it."""
        return {spot: hero for hero in self.heroes if hero.standing and hero.body.character["class"] == "fighter"
                and hero.weapon and not hero.shoots() and not self.falling(hero) for spot in self.steps_from(hero.at)}

    def ways(self, piece, held=True, leaving_by=()):
        """Every square this one can still walk to: {spot: [the squares on the way, the spot itself last]}.
        Friends let you through, enemies don't. The way with the fewest free swings, then the shortest.
        held=False: as if no fighter held the line. leaving_by: squares where a friend doesn't matter, as whoever goes
        there leaves the fight."""
        stops = self.held() if held and piece.side == "monsters" and not piece.fleeing else ()
        enemies = {foe.at for foe in self.monsters + self.heroes if foe.standing and foe.side != piece.side}
        near = any(far(foe, piece.at) <= piece.steps + 1 for foe in enemies)
        best, edge = {piece.at: (0, 0, [])}, {piece.at: ([], frozenset())}
        for n in range(1, piece.steps + 1):
            further = {}
            for spot, (way, foes) in edge.items():
                if way and spot in stops:
                    continue
                for to in self.steps_from(spot):
                    if to == piece.at or to in enemies:
                        continue
                    met = foes.union(self.leaving(piece, spot, to)) if near else foes
                    new = (len(met), n, way + [to])
                    if to not in best or new < best[to]:
                        best[to], further[to] = new, (new[2], met)
            edge = further
        return {spot: way for spot, (_, _, way) in best.items() if way and (spot in leaving_by or not self.standing_at(spot))}

    def safe_ways(self, piece, held=True):
        return {spot: way for spot, way in self.ways(piece, held).items() if not self.risk(piece, way)}

    def leaving(self, piece, spot, to):
        """The enemies who get a free swing when this one steps from spot to the next square (None: out of the fight)."""
        if "invisibility" in piece.effects:
            return []
        return [foe for foe in (self.monsters if piece.side == "heroes" else self.heroes)
                if foe.standing and far(foe.at, spot) == 1 and foe.free and not foe.unaware and not foe.helpless
                and not foe.fleeing and "chant" not in foe.effects and "invisibility" not in foe.effects and not self.falling(foe)
                and (foe.side == "monsters" or foe.weapon and not foe.shoots())
                and foe.at in self.steps_from(spot) and (to is None or foe.at not in self.steps_from(to))]

    def risk(self, piece, way):
        """Everybody who would get a free swing along this way."""
        return {foe for spot, to in zip([piece.at] + way, way) for foe in self.leaving(piece, spot, to)}

    def in_sight(self, a, b):
        """No rock on the straight line between two squares."""
        n = far(a, b) * 2
        return all((int(a[0] + (b[0] - a[0]) * i / n + .5), int(a[1] + (b[1] - a[1]) * i / n + .5)) in self.squares
                   for i in range(1, n))

    def face(self, piece, spot):
        if spot != piece.at:
            piece.facing = tuple((b > a) - (b < a) for a, b in zip(piece.at, spot))

    def behind(self, target, spot, attacker):
        """Would a blow from this spot come from behind? Only if the target isn't free to turn round."""
        busy = self.busy(target, attacker)
        side = (spot[0] - target.at[0]) * target.facing[0] + (spot[1] - target.at[1]) * target.facing[1]
        return side < 0 and not target.helpless and (busy or target.unaware or target.fleeing or "invisibility" in attacker.effects)

    def busy(self, target, attacker):
        """Fighting somebody else who is still next to them."""
        foe = target.foe
        return bool(foe and foe is not attacker and foe.standing and not foe.helpless and foe.at in self.steps_from(target.at))

    def falling(self, piece):
        """Tied round: enough blows are on their way to bring this one down."""
        hp = piece.body.hp if piece.side == "monsters" else piece.body.character["hit_points"]
        return sum(blow.damage for blow in self.pending if blow.target is piece.body) >= hp

    # ---------- what one can do ----------
    def why_not(self, piece, target, weapon=None, spot=None):
        """None if piece can strike target now (or would from spot), else the reason in plain words."""
        spot = spot or piece.at
        if not target.standing or self.falling(target):
            return "That one is finished already."
        if piece.side == "heroes":
            weapon = weapon or piece.weapon
            if not weapon:
                return f"{piece.name} has no weapon in hand."
            if piece.swings and piece.swings >= attacks_per_round(piece.body, target.body, self.round % 2 == 1) * self.hurry(piece):
                return f"{piece.name} has already attacked."
            if piece.shoots(weapon):
                if any(foe.at in self.steps_from(spot) and not foe.helpless for foe in self.monsters):
                    return f"An enemy is too close for {piece.name} to shoot."
                return None if self.in_sight(spot, target.at) else f"{piece.name} can't see that one from here."
        if target.at in self.steps_from(spot):
            return None
        if piece.side == "monsters" and piece.body.kind.bow and not any(
                hero.standing and hero.at in self.steps_from(spot) for hero in self.heroes) and self.in_sight(spot, target.at) \
                and "invisibility" not in target.effects:
            return None
        return "Too far away."

    def targets(self, piece, weapon=None):
        return [foe for foe in (self.monsters if piece.side == "heroes" else self.heroes)
                if not self.why_not(piece, foe, weapon)]

    def way_to(self, piece, target):
        """The way to a square this one can strike target from: [] if here is fine, None if there isn't one.
        A thief goes round the back if that can be done. Never a way that gives an enemy a free swing: the player has
        to choose that by walking."""
        if not self.why_not(piece, target):
            return []
        if piece.swings:
            return None
        sneaky = piece.side == "heroes" and piece.body.character["class"] == "thief" and not piece.shoots()
        good = [(sneaky and not self.behind(target, spot, piece), len(way), way) for spot, way in self.safe_ways(piece).items()
                if not self.why_not(piece, target, spot=spot)]
        return min(good)[2] if good else None

    def walk(self, piece, way):
        """Walk until the end, or until a free swing brings them down. Returns (the way walked, [(enemy, Strike)])."""
        walked, swings = [], []
        if way:
            self.stop_chanting(piece)
        for spot in way:
            for foe in self.leaving(piece, piece.at, spot):
                if piece.standing:
                    swings.append((foe, self.free_swing(foe, piece)))
            if not piece.standing:
                break
            self.face(piece, spot)
            piece.at = spot
            piece.steps -= 1
            walked.append(spot)
        return walked, swings

    def walk_to(self, piece, spot):
        """A hero walks. Returns the same as walk(), or None if it is too far."""
        way = self.ways(piece).get(spot) if not piece.swings else None
        if not way:
            return None
        happened = self.walk(piece, way)
        if piece.standing:
            self.end_if_stuck(piece)
        else:
            self.finish(piece)
        return happened

    def free_swing(self, piece, target):
        """A blow at the back of somebody who turns away."""
        piece.free = False
        blow = strike(piece.body, target.body, rear=True, **self.magic(piece, target),
                      **({"low_roof": self.low_roof} if piece.side == "heroes" else {}))
        blow = blow if self.blind(piece) else self.or_an_image(target, blow)
        self.face(piece, target.at)
        self.tell(piece, "swings at", target, blow)
        return blow

    def tell(self, piece, doing, target, blow):
        """Write a blow in the log, and let it land (now, or at the end of a tied round)."""
        self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} {doing} {target.name}"
                        + (", but it is only an image!" if blow.image else f" for {blow.damage}." if blow.hit else "." if doing != "swings at" else " and misses."))
        self.harm([blow])

    def end_if_stuck(self, piece):
        """Move on by itself when there is nothing left to do."""
        weapons = piece.body.character["weapons"] if not piece.swings else [piece.weapon]
        if not piece.steps and not self.tendable(piece) and not any(self.targets(piece, weapon) for weapon in weapons if weapon):
            self.finish(piece)

    def attack(self, piece, target):
        """One blow at somebody who can be struck (see why_not). Returns the Strike, or a Harm if they were at its mercy."""
        reason = self.why_not(piece, target)
        if reason:
            raise ValueError(reason)
        self.stop_chanting(piece)
        if target.at_mercy and target.side == "monsters" and target.body.kind.hd <= rules.HELPLESS_DIES_UP_TO:
            return self.finish_off(piece, target)
        shot = piece.shoots() if piece.side == "heroes" else target.at not in self.steps_from(piece.at)
        behind = self.behind(target, piece.at, piece) and not shot
        options = {"rear": behind, "unaware": target.unaware, "busy": self.busy(target, piece),
                   "stunned": target.helpless}
        if "invisibility" in piece.effects:
            options["unaware"] = True
        if piece.side == "heroes" or shot:
            options["distance_ft"] = far(piece.at, target.at) * rules.SQUARE_FT
        options.update({"low_roof": self.low_roof} if piece.side == "heroes" else {"shot": shot})
        blow = strike(piece.body, target.body, **options, **self.magic(piece, target))
        blow = blow if self.blind(piece) else self.or_an_image(target, blow)
        piece.effects.pop("invisibility", None)
        self.face(piece, target.at)
        if not shot:
            piece.foe = target
            if not self.busy(target, piece) and not target.fleeing:      # free to turn and face this attacker
                target.foe = piece
                self.face(target, piece.at)
        piece.swings += 1
        piece.steps, piece.last = 0, ("attack", target)
        words = "hits" if blow.hit else "misses"
        if blow.multiplier > 1:
            words = "backstabs" if blow.hit else "fails to backstab"
        self.tell(piece, words, target, blow)
        if piece.side == "monsters" and piece.body.kind.venom and blow.hit and not blow.image and not shot and target.standing \
                and not target.effects.keys() & {"venom", "grave cold"} and not self.saves(target, "death"):
            target.effects["grave cold" if piece.body.kind.undead else "venom"], target.done = rules.roll(rules.VENOM_FOR) + 1, True
            self.log.append(f"{'Grave cold' if piece.body.kind.undead else 'Venom'}! {target.name} can't move.")
            self.news = f"{self.news} {target.name} is numb with {'cold' if piece.body.kind.undead else 'venom'}, and can do nothing for a while.".strip()
        if piece.side == "monsters" and piece.swings >= piece.body.kind.attacks * self.hurry(piece) or not self.targets(piece):
            self.finish(piece)
        return blow

    def magic(self, piece, target):
        """What spells change about a blow."""
        extra = rules.SPELL_NUMBERS["bless"]["to_hit"] if "bless" in piece.effects else 0
        if "protection from evil" in target.effects and piece.side == "monsters" and piece.body.kind.evil:
            extra += rules.SPELL_NUMBERS["protection from evil"]["enemy_to_hit"]
        chant = self.chant_for(piece)
        return {"extra": extra + chant, "more_damage": chant, "shielded": "shield" in target.effects,
                "invisible": "invisibility" in target.effects and not self.blind(piece)}

    def blind(self, piece):
        """It hears its prey, so tricks for the eye are wasted on it."""
        return piece.side == "monsters" and piece.body.kind.blind

    def hurry(self, piece):
        """How many times as fast this one is."""
        return rules.SPELL_NUMBERS["haste"]["times"] if "haste" in piece.effects else 1

    def chant_for(self, piece):
        """What a chanting or praying cleric near this one does to its rolls."""
        numbers = rules.SPELL_NUMBERS["chant"]
        heard = any(hero.standing and spell in hero.effects and far(hero.at, piece.at) <= rules.SPELL_NUMBERS[spell]["reach"]
                    for hero in self.heroes if hero.at for spell in ("chant", "prayer"))
        return heard * (numbers["to_hit"] if piece.side == "heroes" else -numbers["to_hit"])

    def or_an_image(self, target, blow):
        """A blow that hits may have struck one of the copies instead, and that one is gone then."""
        if target.images and blow.hit and rules.roll(f"1d{target.images + 1}") > 1:
            target.images -= 1
            if not target.images:
                target.effects.pop("mirror image", None)
            return blow._replace(image=True)
        return blow

    def saves(self, piece, kind, change=0):
        """A saving throw against a spell."""
        if piece.side == "heroes":
            hero = piece.body.character
            needs = rules.save_needed(hero["class"], hero["level"], kind)
            change += rules.magic_save_bonus(hero["race"], hero["abilities"]["CON"]) + ("shield" in piece.effects)
        else:
            needs = rules.save_needed("fighter", piece.body.level, kind)
        return rules.roll(rules.SAVE_DIE) + change + self.chant_for(piece) >= needs

    def finish_off(self, piece, target):
        """One blow is enough for somebody asleep or held."""
        blow = Harm(target.body, target.body.hp)
        self.face(piece, target.at)
        piece.swings += 1
        piece.steps, piece.last = 0, ("attack", target)
        piece.effects.pop("invisibility", None)
        self.log.append(f"{piece.name} strikes {target.name} {'in its sleep' if target.asleep else 'and it cannot move'}.")
        self.harm([blow])
        if not self.targets(piece):
            self.finish(piece)
        return blow

    def harm(self, blows):
        """Damage lands now, or at the end of a tied round."""
        if self.tied:
            self.pending.extend(blows)
        else:
            self.land(blows)

    def tendable(self, piece):
        near = self.steps_from(piece.at) + [piece.at]
        return [] if piece.swings else [ally for ally in self.heroes if ally.body.bleeding and ally.at in near]

    def tend(self, piece, ally):
        """Bandage somebody who is down. It takes the rest of the turn."""
        if ally not in self.tendable(piece) or not piece.body.tend(ally.body, adjacent=True):
            return False
        self.log.append(f"{piece.name} bandages {ally.name}.")
        self.stop_chanting(piece)
        piece.steps = 0
        self.finish(piece)
        return True

    def next_weapon(self, piece):
        """What swap() would take in hand, or None. Changing is free, but not after attacking."""
        character = piece.body.character
        usable = [weapon for weapon in character["weapons"] if character.may_wield(weapon["name"])]
        if piece.swings or len(usable) < 2:
            return None
        now = piece.weapon
        return usable[(next((i for i, weapon in enumerate(usable) if weapon is now), -1) + 1) % len(usable)]

    def swap(self, piece):
        """Take the next weapon in hand. Returns its name, or None."""
        character, new = piece.body.character, self.next_weapon(piece)
        if not new:
            return None
        for weapon in character["weapons"]:
            weapon["in_hand"] = weapon is new
        return new["name"]

    def end(self, piece):
        if not piece.swings:
            piece.last = ("end", None)
        self.finish(piece)

    def again(self, piece):
        """What "the same again" means now: ("attack", target, way), ("walk", None, way) closer to the nearest enemy,
        ("run", None, []), ("end", None, []), or None if this hero hasn't done anything yet."""
        if not piece.last:
            return None
        doing, target = piece.last
        if doing in ("end", "run"):
            return doing, None, []
        foes = sorted((foe for foe in self.monsters if not self.falling(foe)),
                      key=lambda foe: (foe is not target, far(foe.at, piece.at)))
        for foe in foes:
            way = self.way_to(piece, foe)
            if way is not None:
                return "attack", foe, way
        way = self.way_closer(piece)
        return ("walk", None, way) if way else ("end", None, [])

    def way_closer(self, piece):
        """As near to the enemy as this one can get this round. [] if here is as good as anywhere."""
        away = self.away_from([foe.at for foe in (self.monsters if piece.side == "heroes" else self.heroes)
                               if foe.standing and not self.falling(foe)])
        ways = {piece.at: [], **self.safe_ways(piece)} if not piece.swings else {piece.at: []}
        return min(ways.values(), key=lambda way: (away.get(way[-1] if way else piece.at, 999), len(way)))

    # ---------- the monsters (tactics.py does the thinking) ----------
    def monster_moves(self):
        """The next monster walks. Returns (piece, the way, the free swings at it)."""
        piece = next(monster for monster in self.monsters if not monster.done)
        piece.plan = None
        if piece.fleeing and not self.falling(piece):
            way = self.run_way(piece)
            if way or way is not None and piece.at in self.exits:
                piece.plan = "run"
                return (piece, *self.run(piece))
        if self.spell_spot(piece):
            piece.plan = "cast"
            return piece, [], []
        if "turned" in piece.effects:
            piece.plan = "run"                                   # no way out: as far from the holy sign as it can get
            happened = self.walk(piece, tactics.shrink(self, piece))
            if not piece.standing:                               # cut down from behind on the way
                self.finish(piece)
            return (piece, *happened)
        piece.plan, way = tactics.choose(self, piece)            # this is also for those who can't get away
        if not piece.plan:
            self.say_who_holds(piece)
        return (piece, *self.walk(piece, way))

    def spell_spot(self, piece):
        """Where this one would cast "hold person": the square that reaches the most heroes who can still move. Or None."""
        if not piece.spells_left or piece.hurt or piece.swings:
            return None
        if piece.body.kind.breath:
            near = [hero for hero in self.heroes if hero.standing and far(hero.at, piece.at) <= rules.BREATH_LONG and self.in_sight(piece.at, hero.at)]
            return max((hero.at for hero in near), key=lambda spot: (len(self.in_breath(piece, spot)), -far(spot, piece.at)), default=None)
        numbers, free = rules.SPELL_NUMBERS["hold person"], [hero for hero in self.heroes if hero.standing and not hero.helpless]
        spots = {hero.at: sum(far(other.at, hero.at) <= numbers["reach"] for other in free) for hero in free
                 if far(hero.at, piece.at) <= numbers["range"][0] and self.in_sight(piece.at, hero.at)}
        return max(spots, key=lambda spot: (spots[spot], -far(spot, piece.at)), default=None)

    def in_breath(self, piece, spot):
        """The heroes a breath of fire towards a square would reach, those who lie there not counted."""
        import spells
        covered = spells.cone(self, piece.at, spot, rules.BREATH_LONG)
        return [hero for hero in self.heroes if hero.standing and hero.at in covered]

    def breathe(self, piece):
        """Fire. Half for those who save. The result goes to spoken."""
        spot = self.spell_spot(piece)
        people, damage = self.in_breath(piece, spot), rules.roll(piece.body.kind.breath[0])
        blows = [Harm(hero.body, damage // 2 if self.saves(hero, "breath") else damage) for hero in people]
        self.face(piece, spot)
        piece.spells_left -= 1
        self.spoken = f"It breathes fire! {damage} damage, half for those who save.\n\n" + ", ".join(
            f"{hero.name} {blow.damage}" for hero, blow in zip(people, blows)) + "."
        self.log.append(f"{piece.name} breathes fire!")
        self.harm(blows)
        self.finish(piece)

    def cast_hold(self, piece):
        """The Lantern-Keeper's word. Those who save shake it off. The result goes to spoken."""
        numbers, spot = rules.SPELL_NUMBERS["hold person"], self.spell_spot(piece)
        near = sorted((hero for hero in self.heroes if hero.standing and not hero.helpless and far(hero.at, spot) <= numbers["reach"]),
                      key=lambda hero: far(hero.at, spot))[:numbers["most"]]
        change = numbers["save_change"].get(len(near), 0)
        held = [hero for hero in near if not self.saves(hero, numbers["save"], change)]
        for hero in held:
            hero.effects["hold person"], hero.done = rules.roll(rules.KEEPER_HOLDS) + 1, True
            hero.caught_by["hold person"] = piece.body.kind.hd
            self.stop_chanting(hero)
        piece.spells_left -= 1
        free = [hero.name for hero in near if hero not in held]
        self.spoken = "\"Stand still.\" " + (f"{' and '.join(hero.name for hero in held)} can't move! " if held else "") + (
            f"{' and '.join(free)} shake{'s' * (len(free) == 1)} it off." if free else "")
        self.log.append(f"{piece.name}: hold person!")
        self.finish(piece)

    def say_who_holds(self, piece):
        """It would have got at somebody, but a fighter is in the way."""
        target, way = tactics.choose(self, piece, held=False)
        held = self.held()
        fighter = next((held[spot] for spot in way if spot in held), None)
        if target and fighter:
            self.log.append(f"{fighter.name} holds the line.")

    def monster_strikes(self, piece):
        """Call it after monster_moves(). Returns the target and the Strike, or None if it strikes nobody."""
        if piece.done:                                           # gone, or brought down on the way
            return None
        if piece.plan == "cast":
            (self.breathe if piece.body.kind.breath else self.cast_hold)(piece)
            return None
        targets = self.targets(piece) if piece.plan != "run" else []
        if not targets:
            self.finish(piece)
            return None
        target = piece.plan if piece.plan in targets else targets[int(rules.roll(f"1d{len(targets)}")) - 1]
        return target, self.attack(piece, target)
