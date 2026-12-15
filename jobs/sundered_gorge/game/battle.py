"""One fight on a grid: who stands where, whose turn it is, and what may be done (no tkinter).

Every square of the cave becomes SPLIT x SPLIT fight squares, so a spot here is (cave x * SPLIT + 0 or 1, ...).
How a round goes: the sides act in the order of their dice. turn says who acts now: "heroes", "monsters" or "over".
    heroes:   walk(), attack(), tend(), swap(), end() and repeat() for any hero who isn't done. The last one to finish
              hands over to the other side.
    monsters: call monster_moves(), then monster_strikes(), again and again until turn changes.
On tied dice both sides act before any blow lands: they wait in `pending`. log holds what happened, in plain words.
"""
import rules_tables as rules
from creatures import residents
from fight import Harm, Hero, Monster, apply_phase, attacks_per_round, initiative, strike, surprise

SPLIT = 2
ROUND_ABOUT = [(x, y) for y in (-1, 0, 1) for x in (-1, 0, 1) if x or y]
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
        self.hurt = False            # wounded this round, so no casting
        self.last = None             # what repeat() does: ("attack", piece) or ("end", None)

    @property
    def standing(self):
        return self.body.standing

    @property
    def asleep(self):
        return "sleep" in self.effects

    @property
    def weapon(self):
        return self.body.character.weapon_in_hand() if self.side == "heroes" else None

    def shoots(self, weapon=None):
        weapon = weapon or self.weapon
        return bool(weapon) and weapon["name"] in rules.MISSILE_WEAPONS


def far(a, b):
    """Squares between two spots, counting a slanting step as one."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def ground(cave, room, came_from):
    """The fight squares of a room, with the way the party came in by. Returns (all squares, where the party starts)."""
    left, top, right, bottom = cave.level.rooms[room].corners
    inside = {(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)}
    squares = {spot for spot in inside if cave.looks_like(*spot) == "open"}
    squares.add(came_from)
    behind = [(came_from[0] + dx, came_from[1] + dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))]
    squares.update(spot for spot in behind if cave.looks_like(*spot) in ("open", "doorway"))

    def split(spot):
        return [(spot[0] * SPLIT + i, spot[1] * SPLIT + j) for j in range(SPLIT) for i in range(SPLIT)]
    return {small for spot in squares for small in split(spot)}, split(came_from)


class Battle:
    def __init__(self, heroes, foes, squares, start, low_roof=False):
        """heroes: characters. foes: [(kind, look, x, y)] in fight squares. start: the party's squares."""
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
            self.monsters.append(Piece(Monster(kind), f"the {kind}", look, at, "monsters"))
        for piece in self.heroes + self.monsters:
            others = self.monsters if piece.side == "heroes" else self.heroes
            self.face(piece, min(others, key=lambda other: far(piece.at, other.at)).at)
        self.round, self.dice, self.tied = 0, (0, 0), False
        self.coming, self.pending, self.log = [], [], []
        self.turn, self.winner, self.active = "start", None, None

    @classmethod
    def in_room(cls, cave, room, came_from, heroes):
        squares, start = ground(cave, room, came_from)
        foes = [(kind, role, int(x * SPLIT), int(y * SPLIT)) for kind, role, x, y in residents(cave.level, room)]
        return cls(heroes, foes, squares, start, cave.level.low_roof)

    # ---------- rounds ----------
    def begin(self):
        ours, theirs = surprise()[1], surprise()[1]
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
                    if piece.standing:
                        self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} " + (
                            "wakes up!" if spell == "sleep" else f"loses the {spell}."))
        if self.round > 1:
            for piece in self.monsters:
                piece.unaware = False
            for piece in self.heroes:
                if piece.body.bleeding:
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
            ready = [piece for piece in getattr(self, self.turn) if piece.standing and not piece.asleep]
            for piece in ready:
                feet = piece.body.character.move() if self.turn == "heroes" else piece.body.kind.move
                piece.steps, piece.swings, piece.done = feet // rules.MOVE_FT_PER_SQUARE, 0, False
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
            if not piece.standing:
                piece.done = True
                if piece.side == "monsters":
                    self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} falls.")
                else:
                    self.log.append(f"{piece.name} {'is dead!' if piece.body.character['condition'] == 'dead' else 'falls!'}")
        self.monsters = [piece for piece in self.monsters if piece.standing]
        if not any(piece.standing for piece in self.heroes):
            self.turn, self.winner = "over", "monsters"
        elif not self.monsters:
            self.turn, self.winner = "over", "heroes"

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

    def ways(self, piece):
        """Every square this one can still walk to: {spot: [the squares on the way, the spot itself last]}.
        Friends let you through, enemies don't. The way with the fewest free swings, then the shortest."""
        enemies = {foe.at for foe in self.monsters + self.heroes if foe.standing and foe.side != piece.side}
        near = any(far(foe, piece.at) <= piece.steps + 1 for foe in enemies)
        best, edge = {piece.at: (0, 0, [])}, {piece.at: ([], frozenset())}
        for n in range(1, piece.steps + 1):
            further = {}
            for spot, (way, foes) in edge.items():
                for to in self.steps_from(spot):
                    if to == piece.at or to in enemies:
                        continue
                    met = foes.union(self.leaving(piece, spot, to)) if near else foes
                    new = (len(met), n, way + [to])
                    if to not in best or new < best[to]:
                        best[to], further[to] = new, (new[2], met)
            edge = further
        return {spot: way for spot, (_, _, way) in best.items() if way and not self.standing_at(spot)}

    def safe_ways(self, piece):
        return {spot: way for spot, way in self.ways(piece).items() if not self.risk(piece, way)}

    def leaving(self, piece, spot, to):
        """The enemies who get a free swing when this one steps from spot to the next square."""
        return [foe for foe in (self.monsters if piece.side == "heroes" else self.heroes)
                if far(foe.at, spot) == 1 and foe.standing and foe.free and not foe.unaware and not foe.asleep and not self.falling(foe)
                and (foe.side == "monsters" or foe.weapon and not foe.shoots())
                and foe.at in self.steps_from(spot) and foe.at not in self.steps_from(to)]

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
        return side < 0 and not target.asleep and (busy or target.unaware)

    def busy(self, target, attacker):
        """Fighting somebody else who is still next to them."""
        foe = target.foe
        return bool(foe and foe is not attacker and foe.standing and not foe.asleep and foe.at in self.steps_from(target.at))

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
            if piece.swings and piece.swings >= attacks_per_round(piece.body, target.body):
                return f"{piece.name} has already attacked."
            if piece.shoots(weapon):
                if any(foe.at in self.steps_from(spot) and not foe.asleep for foe in self.monsters):
                    return f"An enemy is too close for {piece.name} to shoot."
                return None if self.in_sight(spot, target.at) else f"{piece.name} can't see that one from here."
        return None if target.at in self.steps_from(spot) else "Too far away."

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
        self.face(piece, target.at)
        self.tell(piece, "swings at", target, blow)
        return blow

    def tell(self, piece, doing, target, blow):
        """Write a blow in the log, and let it land (now, or at the end of a tied round)."""
        self.log.append(f"{piece.name[0].upper()}{piece.name[1:]} {doing} {target.name}"
                        + (f" for {blow.damage}." if blow.hit else "." if doing != "swings at" else " and misses."))
        self.harm([blow])

    def end_if_stuck(self, piece):
        """Move on by itself when there is nothing left to do."""
        weapons = piece.body.character["weapons"] if not piece.swings else [piece.weapon]
        if not piece.steps and not self.tendable(piece) and not any(self.targets(piece, weapon) for weapon in weapons if weapon):
            self.finish(piece)

    def attack(self, piece, target):
        """One blow at somebody who can be struck (see why_not). Returns the Strike, or a Harm if they were asleep."""
        reason = self.why_not(piece, target)
        if reason:
            raise ValueError(reason)
        if target.asleep and target.body.kind.hd <= rules.HELPLESS_DIES_UP_TO:
            return self.finish_off(piece, target)
        shot = piece.shoots()
        behind = self.behind(target, piece.at, piece) and not shot
        options = {"rear": behind, "unaware": target.unaware, "busy": self.busy(target, piece)}
        if piece.side == "heroes":
            options.update(distance_ft=far(piece.at, target.at) * rules.SQUARE_FT, low_roof=self.low_roof)
        blow = strike(piece.body, target.body, **options, **self.magic(piece, target))
        self.face(piece, target.at)
        if not shot:
            piece.foe = target
            if not self.busy(target, piece):         # free to turn and face this attacker
                target.foe = piece
                self.face(target, piece.at)
        piece.swings += 1
        piece.steps, piece.last = 0, ("attack", target)
        words = "hits" if blow.hit else "misses"
        if blow.multiplier > 1:
            words = "backstabs" if blow.hit else "fails to backstab"
        self.tell(piece, words, target, blow)
        if piece.side == "monsters" or not self.targets(piece):
            self.finish(piece)
        return blow

    def magic(self, piece, target):
        """What spells change about a blow."""
        extra = rules.SPELL_NUMBERS["bless"]["to_hit"] if "bless" in piece.effects else 0
        if "protection from evil" in target.effects and piece.side == "monsters" and piece.body.kind.evil:
            extra += rules.SPELL_NUMBERS["protection from evil"]["enemy_to_hit"]
        return {"extra": extra, "shielded": "shield" in target.effects}

    def finish_off(self, piece, target):
        """One blow is enough for somebody asleep."""
        blow = Harm(target.body, target.body.hp)
        self.face(piece, target.at)
        piece.swings += 1
        piece.steps, piece.last = 0, ("attack", target)
        self.log.append(f"{piece.name} strikes {target.name} in its sleep.")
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
        ("end", None, []), or None if this hero hasn't done anything yet."""
        if not piece.last:
            return None
        doing, target = piece.last
        if doing == "end":
            return "end", None, []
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
        away, edge = {}, [foe.at for foe in (self.monsters if piece.side == "heroes" else self.heroes)
                          if foe.standing and not self.falling(foe)]
        n = 0
        while edge:
            away.update((spot, n) for spot in edge)
            edge = {to for spot in edge for to in self.steps_from(spot) if to not in away}
            n += 1
        ways = {piece.at: [], **self.safe_ways(piece)} if not piece.swings else {piece.at: []}
        return min(ways.values(), key=lambda way: (away.get(way[-1] if way else piece.at, 999), len(way)))

    # ---------- the monsters (simple for now: straight at the nearest hero) ----------
    def monster_moves(self):
        """The next monster walks. Returns (piece, the way)."""
        piece = next(monster for monster in self.monsters if not monster.done)
        return piece, self.walk(piece, self.way_closer(piece))[0]

    def monster_strikes(self, piece):
        """Returns the target and the Strike, or None if nobody is near enough."""
        targets = self.targets(piece)
        if not targets:
            self.finish(piece)
            return None
        target = piece.foe if piece.foe in targets else targets[int(rules.roll(f"1d{len(targets)}")) - 1]
        return target, self.attack(piece, target)
