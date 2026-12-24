"""Exploring a place in first person, one square at a time, and the ending."""
import random

import art
import world

QUIET_STEPS = 8                          # steps without a chance encounter after arriving or after a battle


class ExploreScreen:
    def __init__(self, app, place):
        self.app, self.place, self.data = app, place, world.PLACES[place]
        self.map = self.data["map"]
        self.taken = app.party.taken.setdefault(place, set())
        self.seen = app.party.seen.setdefault(place, set())
        self.x, self.y = next((x, y) for y, row in enumerate(self.map) for x, what in enumerate(row) if what == "E")
        self.facing = next(f for f in range(4) if self.what(self.x + world.DIRS[f][0], self.y + world.DIRS[f][1]) != "#")
        self.before = (self.x, self.y)   # where the party goes back to when it flees
        self.quiet = QUIET_STEPS
        self.look()

    def what(self, x, y):
        """The letter on a square; anything used up counts as floor."""
        return "." if (x, y) in self.taken else self.map[y][x]

    def cells(self):
        return ["".join(self.what(x, y) for x in range(len(row))) for y, row in enumerate(self.map)]

    def look(self):
        """The party sees its own square and the 8 around it."""
        self.seen |= {(self.x + dx, self.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}

    # ---------- moving ----------

    def turn(self, way):
        self.facing = (self.facing + way) % 4

    def step(self, way):
        dx, dy = world.DIRS[self.facing]
        x, y = self.x + dx * way, self.y + dy * way
        if self.what(x, y) == "#":
            self.app.sounds.play("bump")
            self.app.say("A wall." if way > 0 else "There is a wall behind you.")
            return
        self.before = (self.x, self.y)
        self.x, self.y = x, y
        self.quiet -= 1
        self.app.sounds.play("door" if self.what(x, y) == "+" else "step")
        self.look()
        self.arrive()

    def arrive(self):
        """Whatever waits on the square the party has just entered."""
        what, party, here = self.what(self.x, self.y), self.app.party, (self.x, self.y)
        if what == "C":
            self.taken.add(here)
            gold = random.randint(self.data["chest_gold"] // 2, self.data["chest_gold"])
            party.gold += gold
            tonic = random.random() < 1 / 3
            if tonic:
                party.bag.append("Honey tonic")
            self.app.sounds.play("chest")
            self.app.say(f"A chest! {gold} gold" + (" and a Honey tonic." if tonic else "."))
        elif what == "T":
            self.taken.add(here)
            spots = [(x, y) for y, row in enumerate(self.map) for x, w in enumerate(row) if w == "T"]
            self.app.say(self.data["notes"][spots.index(here)])
        elif what == "E":
            self.app.say("The way back to town. Press L to leave.")
        elif what == "m":
            self.fight(random.choice(self.data["groups"]), here)
        elif what == "X":
            self.fight(self.data["boss"], here, boss=True)
        elif self.quiet <= 0 and what == "." and random.random() < self.data["chance"]:
            self.fight(random.choice(self.data["groups"]), None)

    # ---------- battles ----------

    def fight(self, monsters, here, boss=False):
        """here: the square that is empty after a win, or None for a chance encounter."""
        from battle_screen import BattleScreen
        screen = BattleScreen(self.app, monsters, self.place, lambda result: self.after_fight(result, here, boss), boss)
        self.app.show(screen)
        names = [world.MONSTERS[m]["name"] for m in monsters]
        self.app.say(f"{names[0]} rises before you!" if boss else "Out of the dark: " + ", ".join(names) + "!")
        screen.start()

    def after_fight(self, result, here, boss):
        party = self.app.party
        self.quiet = QUIET_STEPS
        if result == "lost":
            from town import TownScreen
            party.gold //= 2
            party.rest()
            self.app.show(TownScreen(self.app))
            self.app.say("Everything goes quiet. You wake up at the inn, and half your gold is gone.")
            return
        if result == "fled":
            self.x, self.y = self.before
            self.app.show(self)
            return
        if here:
            self.taken.add(here)
        self.app.show(self)
        if boss:
            piece = self.data["piece"]
            party.pieces.append(piece)
            self.app.sounds.play("bell")
            if len(party.pieces) == len(world.PLACES):
                self.app.show(EndingScreen(self.app))
            else:
                self.app.say(f"You have found the {piece} of the Great Bell! Take it home.")

    # ---------- the screen ----------

    def draw(self):
        c, cells = self.app.canvas, self.cells()
        self.app.draw_frame()
        art.draw_view(c, cells, self.x, self.y, self.facing, self.place, self.data["boss"][0])
        c.create_text(624, 34, text=self.data["name"], anchor="w", fill=art.GOLD, font=art.FONT_B)
        c.create_text(928, 34, text=world.DIR_NAMES[self.facing], anchor="e", fill=art.TEXT, font=art.FONT_B)
        art.draw_map(c, cells, self.seen, self.x, self.y, self.facing)
        self.app.button(624, 296, 96, 30, "Turn left", lambda: self.turn(-1))
        self.app.button(728, 296, 96, 30, "Forward", lambda: self.step(1))
        self.app.button(832, 296, 96, 30, "Turn right", lambda: self.turn(1))
        self.app.button(624, 334, 96, 30, "Heroes (H)", self.heroes)
        self.app.button(728, 334, 96, 30, "Back", lambda: self.step(-1))
        self.app.button(832, 334, 96, 30, "Leave (L)", self.leave, on=self.map[self.y][self.x] == "E")
        c.create_text(776, 384, text="Arrow keys or W A S D to walk and turn", fill=art.DIM, font=art.FONT_S)

    def heroes(self):
        from town import HeroScreen
        self.app.show(HeroScreen(self.app, self))

    def leave(self):
        if self.map[self.y][self.x] == "E":
            from town import TownScreen
            self.app.show(TownScreen(self.app))
            self.app.say("Back in Kestrel Hollow. The garden walls have never looked so good.")
        else:
            self.app.say("You can only leave by the way you came in: the green dot on the map.")

    def key(self, keysym):
        if keysym in ("Up", "w"):
            self.step(1)
        elif keysym in ("Down", "s"):
            self.step(-1)
        elif keysym in ("Left", "a"):
            self.turn(-1)
        elif keysym in ("Right", "d"):
            self.turn(1)
        elif keysym == "h":
            self.heroes()
        elif keysym == "l":
            self.leave()

    def click(self, x, y):
        pass


class EndingScreen:
    def __init__(self, app):
        import heroes
        self.app = app
        app.party.rest()
        heroes.save_game(app.party)

    def draw(self):
        c = self.app.canvas
        art.draw_title(c)
        art.draw_panel(c, 130, 180, 700, 180)
        for i, line in enumerate(world.ENDING):
            c.create_text(480, 212 + i * 30, text=line, fill=art.TEXT, font=art.FONT)
        c.create_text(480, 338, text="Click, or press Enter", fill=art.GOLD, font=art.FONT_B)

    def leave(self):
        from title import TitleScreen
        self.app.show(TitleScreen(self.app))

    def key(self, keysym):
        if keysym in ("Return", "Escape"):
            self.leave()

    def click(self, x, y):
        self.leave()
