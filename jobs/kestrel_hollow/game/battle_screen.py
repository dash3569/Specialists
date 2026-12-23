"""Shows a battle and lets the player lead the heroes, with the mouse or the keyboard."""
import art
from battle import Battle
from world import ITEMS, SPELLS

ARROWS = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0), "w": (0, -1), "s": (0, 1), "a": (-1, 0),
          "d": (1, 0), "KP_Home": (-1, -1), "KP_Prior": (1, -1), "KP_End": (-1, 1), "KP_Next": (1, 1), "KP_Up": (0, -1),
          "KP_Down": (0, 1), "KP_Left": (-1, 0), "KP_Right": (1, 0), "KP_7": (-1, -1), "KP_9": (1, -1), "KP_1": (-1, 1),
          "KP_3": (1, 1), "KP_8": (0, -1), "KP_2": (0, 1), "KP_4": (-1, 0), "KP_6": (1, 0)}


class BattleScreen:
    PAUSE = 450                          # milliseconds before each monster acts

    def __init__(self, app, monster_keys, theme, on_end, boss=False):
        self.app, self.theme, self.on_end = app, theme, on_end
        self.battle = Battle(app.party, monster_keys, boss)
        self.spell = None                # the spell being aimed
        self.aim = 0                     # which of the marked targets Enter would hit
        self.timer = None

    def start(self):
        """Call once, after app.show(this screen)."""
        self.wait_for_monster()

    # ---------- whose turn ----------

    @property
    def mine(self):
        """True while the player may give orders."""
        return self.battle.result is None and self.battle.active.side == "hero"

    @property
    def active_hero(self):
        f = self.battle.active
        return self.app.party.heroes.index(f.hero) if f.hero else -1

    def wait_for_monster(self):
        if self.battle.result is None and self.battle.active.side == "monster" and self.timer is None:
            self.timer = self.app.root.after(self.PAUSE, self.monster_acts)

    def monster_acts(self):
        self.timer = None
        if self.app.screen is self:
            self.after_action(self.battle.monster_turn(self.battle.active), end=True)

    def after_action(self, messages, end=False):
        """Tell what happened, then go on: the same hero, the next fighter, or the end of the battle."""
        self.spell, self.aim = None, 0
        for m in messages:
            self.app.say(m)
        if any("falls!" in m for m in messages):
            self.app.sounds.play("fall")
        elif any(" for " in m and "strikes " in m for m in messages):
            self.app.sounds.play("hit")
        elif any("misses." in m for m in messages):
            self.app.sounds.play("miss")
        b = self.battle
        if b.result is None and (end or (b.active.acted and b.active.steps == 0)):
            for m in b.next_turn():
                self.app.say(m)
        if b.result:
            self.finish()
        else:
            self.wait_for_monster()

    def finish(self):
        if self.timer is not None:
            self.app.root.after_cancel(self.timer)
            self.timer = None
        if self.battle.result == "won":
            messages = self.battle.rewards()
            self.app.sounds.play("level" if len(messages) > 1 else "win")
            for m in messages:
                self.app.say(m)
        self.on_end(self.battle.result)

    # ---------- what the player can do ----------

    def targets(self):
        """The fighters that are marked now."""
        if not self.mine:
            return []
        f = self.battle.active
        return self.battle.spell_targets(f, self.spell) if self.spell else self.battle.enemies_in_reach(f)

    def hit(self, target):
        f = self.battle.active
        if self.spell:
            self.app.sounds.play("heal" if SPELLS[self.spell]["kind"] in ("heal", "guard") else "spell")
            self.after_action(self.battle.cast(f, self.spell, target))
        else:
            self.after_action(self.battle.strike(f, target))

    def choose_spell(self, name):
        if not self.mine:
            return
        targets = self.battle.spell_targets(self.battle.active, name)
        if not targets:
            self.app.say(f"{name} can't be used now: " + self.why_not(name))
        elif SPELLS[name]["kind"] in ("guard", "ring"):
            self.spell = name
            self.hit(targets[0])
        else:
            self.spell, self.aim = name, 0

    def why_not(self, name):
        f = self.battle.active
        if f.acted:
            return "one strike, spell or tonic a turn."
        if f.hero.breath < SPELLS[name]["cost"]:
            return "not enough breath."
        return {"heal": "nobody near is hurt.", "guard": "the note is still sounding."}.get(SPELLS[name]["kind"], "no enemy is near enough.")

    def tonic(self):
        if self.mine and not self.battle.active.acted:
            messages = self.battle.tonic(self.battle.active)
            if self.battle.active.acted:
                self.app.sounds.play("heal")
            self.after_action(messages)

    def flee(self):
        if self.mine and not self.battle.active.acted:
            messages = self.battle.flee(self.battle.active)
            self.after_action(messages)

    def end_turn(self):
        if self.mine:
            self.after_action([], end=True)

    def cancel(self):
        self.spell, self.aim = None, 0

    # ---------- keys and clicks ----------

    def key(self, keysym):
        if not self.mine:
            return
        targets, spells = self.targets(), self.battle.active.hero.spells()
        if keysym in ARROWS:
            if self.spell:
                self.aim += -1 if keysym in ("Left", "Up", "a", "w") else 1
            else:
                self.step(*ARROWS[keysym])
        elif keysym == "Tab":
            self.aim += 1
        elif keysym == "Return" and targets:
            self.hit(targets[self.aim % len(targets)])
        elif keysym in ("1", "2", "3") and int(keysym) <= len(spells):
            self.choose_spell(spells[int(keysym) - 1])
        elif keysym == "space":
            self.end_turn()
        elif keysym == "t":
            self.tonic()
        elif keysym == "f":
            self.flee()
        elif keysym == "Escape":
            self.cancel()

    def step(self, dc, dr):
        f = self.battle.active
        square = (f.col + dc, f.row + dr)
        other = self.battle.at(*square)
        if other and other in self.battle.enemies_in_reach(f):
            self.hit(other)
        elif self.battle.reachable(f).get(square) == 1:
            self.battle.walk(f, square)
            self.app.sounds.play("step")
            self.after_action([])

    def click(self, x, y):
        vx, vy, vw, vh = art.VIEW
        if not self.mine or not (vx <= x < vx + vw and vy <= y < vy + vh):
            return
        f, square = self.battle.active, ((x - vx) // art.TILE, (y - vy) // art.TILE)
        target = self.battle.at(*square)
        if target and target in self.targets():
            self.hit(target)
        elif not self.spell and square in self.battle.reachable(f):
            self.battle.walk(f, square)
            self.app.sounds.play("step")
            self.after_action([])

    # ---------- drawing ----------

    def draw(self):
        c, b, f = self.app.canvas, self.battle, self.battle.active
        self.app.draw_frame()
        art.draw_battlefield(c, self.theme, b.blocked)
        if self.mine and not self.spell:
            for col, row in b.reachable(f):
                art.draw_mark(c, col, row, "move")
        if f.hp > 0:
            art.draw_mark(c, f.col, f.row, "active")
        targets = self.targets()
        for t in targets:
            art.draw_mark(c, t.col, t.row, "target")
        for o in sorted(b.standing(), key=lambda o: o.row):
            art.draw_token(c, o.col, o.row, o.picture, o.hp, o.hp_max)
        if targets:                      # the one Enter would hit
            t = targets[self.aim % len(targets)]
            x, y = art.VIEW[0] + t.col * art.TILE + 24, art.VIEW[1] + t.row * art.TILE
            c.create_polygon(x - 6, y - 5, x + 6, y - 5, x, y + 4, fill=art.GOLD, outline=art.INK)
        self.draw_side(c, b, f)

    def draw_side(self, c, b, f):
        c.create_text(776, 34, text=f"Battle, round {b.round}", fill=art.GOLD, font=art.FONT_B)
        if not self.mine:
            hint = f"{f.name} is moving..."
        elif self.spell:
            hint = f"{self.spell}: click a red square, or Tab and Enter"
        else:
            hint = f"{f.name}: {f.steps} steps left" + (", has acted" if f.acted else ", can act")
        c.create_text(776, 54, text=hint, fill=art.TEXT, font=art.FONT_S)
        for i, o in enumerate(b.order):
            y = 76 + i * 17
            color = art.DIM if o.hp <= 0 else art.GOLD if o is f else art.GOOD if o.hero else art.BAD
            c.create_text(624, y, text=("> " if o is f else "   ") + o.name, anchor="w", fill=color, font=art.FONT_S)
            c.create_text(928, y, text="fallen" if o.hp <= 0 else f"{o.hp}/{o.hp_max}" + (" dazzled" if o.stunned else ""),
                          anchor="e", fill=color, font=art.FONT_S)
        can = self.mine and not f.acted
        self.app.button(624, 222, 148, 27, "End turn (space)", self.end_turn, on=self.mine)
        self.app.button(780, 222, 148, 27, "Flee (F)", self.flee, on=can and not b.boss)
        self.app.button(624, 254, 148, 27, f"Tonic (T): {self.app.party.bag.count('Honey tonic')}", self.tonic,
                        on=can and "Honey tonic" in self.app.party.bag)
        self.app.button(780, 254, 148, 27, "Cancel (Esc)", self.cancel, on=self.spell is not None)
        if self.mine:
            for i, name in enumerate(f.hero.spells()):
                self.app.button(624, 290 + i * 32, 304, 27, f"{i + 1}  {name}  ({SPELLS[name]['cost']} breath)",
                                lambda n=name: self.choose_spell(n), on=bool(b.spell_targets(f, name)))
            if not f.hero.spells():
                weapon = f.hero.weapon
                c.create_text(776, 306, text=f"{weapon}: {ITEMS[weapon]['damage']} damage, reach {f.reach}", fill=art.DIM, font=art.FONT_S)
                c.create_text(776, 326, text="Click a blue dot to walk, a red square to strike.", fill=art.DIM, font=art.FONT_S)
                c.create_text(776, 344, text="Or use the arrow keys, Tab and Enter.", fill=art.DIM, font=art.FONT_S)
