"""The battle rules on a 12 x 8 grid. No tkinter here: battle_screen.py shows it and passes on the player's choices."""
import random

from heroes import roll
from world import ITEMS, MONSTERS, SPELLS

COLS, ROWS = 12, 8
STEPS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def distance(a, b):
    return max(abs(a.col - b.col), abs(a.row - b.row))


class Fighter:
    """One hero or monster in a battle. A hero's health is kept in the Hero itself."""

    def __init__(self, col, row, hero=None, monster=None):
        self.col, self.row, self.hero = col, row, hero
        self.side = "hero" if hero else "monster"
        if hero:
            self.name, self.picture = hero.name, hero.job
            self.hp_max, self.attack, self.guard = hero.hp_max(), hero.attack(), hero.guard()
            self.reach, self.move = hero.reach(), hero.move()
        else:
            m = MONSTERS[monster]
            self.name, self.picture, self.data = m["name"], monster, m
            self.hp_max, self.attack, self.guard, self.reach, self.move = m["hp"], m["attack"], m["guard"], m["reach"], m["move"]
            self._hp = m["hp"]
        self.stunned = 0                # turns it still misses
        self.steps = self.move          # squares it may still walk this turn
        self.acted = False              # has struck, cast, drunk or tried to flee this turn

    @property
    def hp(self):
        return self.hero.hp if self.hero else self._hp

    @hp.setter
    def hp(self, value):
        value = max(0, min(self.hp_max, value))
        if self.hero:
            self.hero.hp = value
        else:
            self._hp = value

    def damage(self):
        return self.hero.damage() if self.hero else roll(self.data["damage"])


class Battle:
    """Every action returns a list of messages. result is None, "won", "lost" or "fled"."""

    def __init__(self, party, monster_keys, boss=False):
        self.party, self.boss = party, boss
        self.round, self.result, self.hero_guard = 1, None, 0
        rows = [1, 3, 4, 6]
        self.fighters = [Fighter(1 if h.job in ("Warden", "Thornblade") else 0, rows[i], hero=h)
                         for i, h in enumerate(party.heroes) if h.hp > 0]
        places = random.sample([(c, r) for c in (10, 11) for r in range(1, 7)], len(monster_keys))
        self.fighters += [Fighter(c, r, monster=k) for (c, r), k in zip(places, monster_keys)]
        names = [f.name for f in self.fighters]
        for name in set(n for n in names if names.count(n) > 1):
            for number, f in enumerate([f for f in self.fighters if f.name == name], 1):
                if f.side == "monster":
                    f.name = f"{name} {number}"
        self.blocked = self._rubble()
        dice = {f: random.randint(1, 20) + (f.hero.bonus("Grace") if f.hero else 0) for f in self.fighters}
        self.order = sorted(self.fighters, key=lambda f: dice[f], reverse=True)
        self.turn = 0

    def _rubble(self):
        """4 to 7 blocked squares that never cut the field in two."""
        while True:
            blocked = {(random.randint(3, 8), random.randint(0, 7)) for _ in range(random.randint(4, 7))}
            seen, todo = {(0, 0)}, [(0, 0)]
            while todo:
                c, r = todo.pop()
                for dc, dr in STEPS:
                    n = (c + dc, r + dr)
                    if 0 <= n[0] < COLS and 0 <= n[1] < ROWS and n not in blocked and n not in seen:
                        seen.add(n)
                        todo.append(n)
            if len(blocked) >= 4 and len(seen) + len(blocked) == COLS * ROWS:
                return blocked

    # ---------- who and where ----------

    @property
    def active(self):
        return self.order[self.turn]

    def standing(self, side=None):
        return [f for f in self.fighters if f.hp > 0 and side in (None, f.side)]

    def at(self, col, row):
        return next((f for f in self.standing() if (f.col, f.row) == (col, row)), None)

    def paths(self, f):
        """Every square f could walk to with no limit on steps: {(col, row): the square before it}."""
        taken = {(o.col, o.row) for o in self.standing() if o is not f} | self.blocked
        before, todo = {(f.col, f.row): None}, [(f.col, f.row)]
        for square in todo:                          # grows while we walk through it: breadth first
            for dc, dr in STEPS:
                n = (square[0] + dc, square[1] + dr)
                if 0 <= n[0] < COLS and 0 <= n[1] < ROWS and n not in taken and n not in before:
                    before[n] = square
                    todo.append(n)
        return before

    @staticmethod
    def path_to(before, square):
        path = []
        while before[square] is not None:
            path.append(square)
            square = before[square]
        return path[::-1]

    def reachable(self, f):
        """{(col, row): steps} for the squares f can still walk to this turn."""
        before = self.paths(f)
        found = {s: len(self.path_to(before, s)) for s in before if s != (f.col, f.row)}
        return {s: n for s, n in found.items() if n <= f.steps}

    def enemies_in_reach(self, f):
        if f.acted:
            return []
        return [o for o in self.standing() if o.side != f.side and distance(f, o) <= f.reach]

    # ---------- actions ----------

    def walk(self, f, square):
        steps = self.reachable(f).get(square)
        if steps:
            f.col, f.row = square
            f.steps -= steps

    def guard_of(self, f):
        return f.guard + (self.hero_guard if f.hero else 0)

    def strike(self, f, target):
        f.acted = True
        die, needed = random.randint(1, 20), self.guard_of(target)
        sums = f"{die} + {f.attack} = {die + f.attack} against {needed}"
        if die != 20 and (die == 1 or die + f.attack < needed):
            return [f"{f.name} strikes at {target.name}: {sums}, misses."]
        hurt = f.damage() * (2 if die == 20 else 1)
        return [f"{f.name} strikes {target.name}: {sums}, {'a perfect hit' if die == 20 else 'hits'} for {hurt}."] + self._hurt(target, hurt)

    def _hurt(self, target, amount):
        target.hp -= amount
        messages = [] if target.hp > 0 else [f"{target.name} falls!"]
        if not self.standing("monster"):
            self.result = "won"
        elif not self.standing("hero"):
            self.result = "lost"
        return messages

    def spell_targets(self, f, spell):
        """The fighters a spell can be aimed at. Empty: nobody. guard and ring need no aim: they give [f]."""
        s = SPELLS[spell]
        if f.acted or f.hero.breath < s["cost"]:
            return []
        if s["kind"] == "guard":
            return [] if self.hero_guard else [f]
        if s["kind"] == "ring":
            return [f] if any(distance(f, o) <= s["area"] for o in self.standing("monster")) else []
        if s["kind"] == "heal":
            return [o for o in self.standing("hero") if distance(f, o) <= s["range"] and o.hp < o.hp_max]
        return [o for o in self.standing("monster") if distance(f, o) <= s["range"]]

    def cast(self, f, spell, target):
        s = SPELLS[spell]
        f.acted = True
        f.hero.breath -= s["cost"]
        power = max(1, roll(s["dice"]) + f.hero.bonus("Wits"))
        if s["kind"] == "heal":
            before = target.hp
            target.hp += power
            return [f"{f.name} rings a Mending Chime: {target.name} gets {target.hp - before} health back."]
        if s["kind"] == "guard":
            self.hero_guard = 2
            return [f"{f.name} holds a Steady Note: every hero gets +2 guard for this battle."]
        if s["kind"] == "stun":
            target.stunned = 2
            return [f"{f.name} dazzles {target.name}, who misses 2 turns."]
        if s["kind"] == "bolt":
            hit = [target]
        elif s["kind"] == "ring":
            hit = [o for o in self.standing("monster") if distance(f, o) <= s["area"]]
        else:                                        # blast: friends too close are burnt as well
            hit = [o for o in self.standing() if distance(target, o) <= s["area"]]
        messages = [f"{f.name} casts {spell}: {power} damage to {', '.join(o.name for o in hit)}."]
        for o in hit:
            messages += self._hurt(o, power)
        return messages

    def tonic(self, f):
        before = len(self.party.bag)
        message = self.party.drink(f.hero)
        f.acted = f.acted or len(self.party.bag) < before
        return [message]

    def flee(self, f):
        if self.boss:
            return ["There is no fleeing from the master of a lair!"]
        f.acted, f.steps = True, 0
        die, bonus = random.randint(1, 20), f.hero.bonus("Grace")
        if die + bonus >= 11:
            self.result = "fled"
            return [f"{f.name} finds a way out: {die} {bonus:+d} against 11. The party runs!"]
        return [f"{f.name} finds no way out: {die} {bonus:+d} against 11."]

    # ---------- turns ----------

    def next_turn(self):
        """Go on to the next fighter who stands. Returns messages about anybody who is dazzled."""
        messages = []
        while self.result is None:
            self.turn += 1
            if self.turn == len(self.order):
                self.turn, self.round = 0, self.round + 1
            f = self.active
            if f.hp <= 0:
                continue
            f.steps, f.acted = f.move, False
            if not f.stunned:
                break
            f.stunned -= 1
            messages.append(f"{f.name} is dazzled and does nothing.")
        return messages

    def monster_turn(self, f):
        """Walk towards the nearest hero and strike if one is in reach."""
        if not self.enemies_in_reach(f):
            before, heroes = self.paths(f), self.standing("hero")

            def gap(square):
                return min(max(abs(square[0] - h.col), abs(square[1] - h.row)) for h in heroes)
            good = [s for s in before if gap(s) <= f.reach]
            if good:
                path = self.path_to(before, min(good, key=lambda s: len(self.path_to(before, s))))
                if path:
                    self.walk(f, path[:f.steps][-1])
            else:                                    # everybody is crowded in: come as close as possible
                square = min([(f.col, f.row), *self.reachable(f)], key=gap)
                if square != (f.col, f.row):
                    self.walk(f, square)
        near = self.enemies_in_reach(f)
        return self.strike(f, min(near, key=lambda h: (distance(f, h), h.hp))) if near else []

    def rewards(self):
        """After a win: gold for the party, experience for every hero (half for those who fell)."""
        monsters = [f.data for f in self.fighters if f.side == "monster"]
        xp, gold = sum(m["xp"] for m in monsters), sum(m["gold"] for m in monsters)
        self.party.gold += gold
        messages = [f"Victory! The heroes earn {xp} experience and find {gold} gold."]
        levels = [m for h in self.party.heroes for m in h.add_xp(xp if h.hp > 0 else xp // 2)]
        return messages + ([" ".join(levels)] if levels else [])
