"""The fight screen: the grid, the dice, and whose turn it is. battle.py knows the rules; this shows it and asks it."""
import math

import spells
import theme
import turning
from battle import WHILE, far
from cave_art import dotted, light, stone, water
from creatures import portrait
from faces import face
from fight import Harm
from parts import MAGIC, MAP, STORY, VIEW, called, draw_cards, draw_keys, draw_story, full_name, small
from pixels import Picture, mix, times
from sheet import Sheet
from title_art import rough

LEFT, TOP = VIEW[0] + 6, VIEW[1] + 6
WIDE, HIGH = (VIEW[2] - VIEW[0] - 12) // theme.PIXEL, (VIEW[3] - VIEW[1] - 12) // theme.PIXEL
LANDS, FALLS = 280, 480              # milliseconds after the dice: the blow is heard, and then the fall
WALK, READ, GLANCE = 70, 900, 250    # milliseconds: for one square, to read a roll, when nothing much happened
ARROWS = {"up": (0, -1), "right": (1, 0), "down": (0, 1), "left": (-1, 0)}
OURS, THEIRS = "#6f97c8", "#a8402f"
WAY_OUT = "#7fb069"
GOOD, BAD = "#82d26e", "#e0705c"
LEAVE = ("Leave the game?", "This trip will be forgotten: the game was saved when you left Thornwatch.\n\nPress Esc again to leave, or any "
                            "other key to stay.")


def meadow(squares, size, left, top, when):
    """The open field from above. when: "day" or "night". Squares that can't be entered have a bush."""
    shine = (1.15, 1.2, 1.1) if when == "day" else (.42, .5, .72)
    picture = Picture(WIDE, HIGH)
    for y in range(HIGH):
        b, down = divmod(y - top, size)
        for x in range(WIDE):
            a, along = divmod(x - left, size)
            green = mix((112, 116, 66), (72, 94, 48), rough(x / 34, y / 30 + 7) * 1.4)
            colour = times(green, .72 + .5 * rough(x / 4, y / 3 + 30))
            if (a, b) in squares:
                colour = times(colour, .82) if not along or not down else colour
            else:
                off = math.hypot(along - size / 2, down - size / 2) / size
                bush = off + .3 * (rough(x / 3, y / 3) - .5) < .46 or min(abs(x - left), abs(y - top)) < 0
                colour = times((46, 70, 42), .5 + 1.1 * rough(x / 2.5, y / 2.5) - off * .4) if bush else times(colour, .7)
            picture.rows[y][x] = dotted(tuple(c * s for c, s in zip(colour, shine)), x, y)
    return picture


def floor(squares, start, size, left, top, colour=None, wet=False):
    """The cave from above, by torchlight. size: fat pixels in a square. left, top: where square 0, 0 would be."""
    ground, rock = stone(21, times(colour, .95) if colour else (138, 120, 102)), stone(9, times(colour, .28) if colour else (42, 35, 32))
    ground = water(21, (104, 150, 152)) if wet else ground
    x0, y0 = sum(x for x, _ in start) / len(start) + .5, sum(y for _, y in start) / len(start) + .5
    picture = Picture(WIDE, HIGH)
    for y in range(HIGH):
        b, down = divmod(y - top, size)
        for x in range(WIDE):
            a, along = divmod(x - left, size)
            inside = (a, b) in squares
            colours, numbers = ground if inside else rock
            colour = colours[numbers[(y & 63) * 64 + (x & 63)]]
            away = math.hypot((x - left) / size - x0, (y - top) / size - y0)
            glow = light(max(15, 25 - away))
            colour = tuple(c * g for c, g in zip(colour, glow))
            if inside:
                if not along or not down:
                    colour = times(colour, .68)
                if down < 3 and (a, b - 1) not in squares:
                    colour = times(colour, .55)          # the wall's shadow
            elif down > size - 4 and (a, b + 1) in squares:
                colour = times(colour, 1.7)              # the top of the rock catches the light
            picture.rows[y][x] = dotted(colour, x, y)
    return picture


def draw_die(window, x, y, words, dark, bright, r=27):
    """A die with many sides, as in the mock-up. x, y: its middle."""
    def at(*points):
        return [(x + a * r, y + b * r) for a, b in points]
    window.polygon(at((0, -1), (.87, -.5), (.87, .5), (0, 1), (-.87, .5), (-.87, -.5)), dark, "#f0c882", 1)
    window.polygon(at((0, -.62), (.56, .36), (-.56, .36)), bright, "#f0c882", 1)
    for a, b in (((0, -1), (0, -.62)), ((.87, .5), (.56, .36)), ((-.87, .5), (-.56, .36))):
        window.line(at(a, b), "#f0c882")
    window.text(x, y + r * .06, str(words), 15 if r > 20 else 13, "#fff6e0", theme.MONO, anchor="center")


def cap(words):
    return words[0].upper() + words[1:]


class FightScreen:
    loop = "torch"
    pictures = 0                     # how many floors were painted, so each has its own name

    def __init__(self, adventure, battle, story, is_over, title_screen):
        """story: (title, words) to show first. is_over(winner) is called when the player has seen how it ended."""
        self.adventure, self.battle, self.story = adventure, battle, story
        self.is_over, self.title_screen = is_over, title_screen
        self.window = None
        self.roll = None             # (title, Strike, notes): shown in place of the story
        self.silent = set()          # those whose fall has been heard already
        self.next = None             # what happens by itself after a pause; nothing can be chosen meanwhile
        self.leaving = False
        self.sure = None             # the hero who was warned about running past an enemy, and may press R again
        self.casting = None          # "choose" while the list of spells is open, then the spell being aimed
        self.pointed = None          # the square under the mouse, while aiming
        self.shown = {}              # piece -> the square to draw it on while it walks
        xs, ys = [x for x, _ in battle.squares], [y for _, y in battle.squares]
        across, down = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        self.size = min(WIDE // across, HIGH // down, 20)
        self.left = (WIDE - across * self.size) // 2 - min(xs) * self.size
        self.top = (HIGH - down * self.size) // 2 - min(ys) * self.size
        self.floor = meadow(battle.squares, self.size, self.left, self.top, battle.outdoors) if battle.outdoors else floor(
            battle.squares, [piece.at for piece in battle.heroes], self.size, self.left, self.top,
                           battle.stone, battle.wet)
        self.faces = {}              # piece -> (a name for the picture, the picture)
        for piece in battle.heroes:
            c = piece.body.character
            self.faces[piece] = f"piece {c['id']}", face(c["look"], c["race"], c["class"])
        looks = {look: portrait(look) for look in {piece.look for piece in battle.monsters}}
        for piece in battle.monsters:
            self.faces[piece] = f"piece {piece.look}", looks[piece.look]
        FightScreen.pictures += 1
        self.name = f"floor {FightScreen.pictures}"

    # ---------- sounds ----------
    def hear(self, milliseconds, name):
        """Play something a moment from now, unless the fight isn't on the screen any more."""
        self.window.later(milliseconds, lambda: self.window.screen is self and self.window.play(name, .05))

    def hear_blow(self, piece, blow, shot=False):
        if piece.side == "heroes" and piece.shoots() or shot:
            self.window.play("shot")
        self.hear(LANDS, "miss" if not blow.hit or blow.image else "hit" if piece.side == "heroes" else "wound")

    def hear_falls(self):
        """Somebody may have gone down since the last time."""
        fallen = [piece for piece in self.battle.beaten + self.battle.heroes
                  if not piece.body.standing and piece not in self.silent]
        self.silent = {piece for piece in self.battle.beaten + self.battle.heroes if not piece.body.standing}
        if fallen:
            self.hear(FALLS, "down" if any(piece.side == "heroes" for piece in fallen) else "fall")

    # ---------- time ----------
    def after(self, milliseconds, action):
        self.next = action

        def now():
            if self.next is action and self.window.screen is self:
                self.hurry()
        self.window.later(milliseconds, now)

    def hurry(self):
        action, self.next = self.next, None
        action()

    def show_walk(self, piece, came_from, way, then):
        """Move somebody along a way, one square at a time. They are already at the end of it in the battle."""
        if not way:
            self.shown.pop(piece, None)
            then()
            return
        self.shown[piece] = came_from
        self.window.redraw()

        def step():
            self.window.play("step1" if len(way) % 2 else "step2", .1)
            self.show_walk(piece, way[0], way[1:], then)
        self.after(WALK, step)

    # ---------- what the player does ----------
    def key(self, window, name):
        self.window = window
        battle = self.battle
        sure, self.sure = self.sure, None
        if self.casting and not self.next and battle.turn == "heroes" and name in "escape c 1 2 3 4 5 6 7 8 9".split():
            ready = list(spells.prepared(battle.active))
            if name.isdigit():
                if self.casting == "choose" and int(name) <= len(ready):
                    self.aim(ready[int(name) - 1])
                return
            self.stop_casting()
        elif name == "escape":
            if self.leaving:
                window.show(self.title_screen)
                return
            self.leaving = True
        elif self.leaving:
            self.leaving = False
        elif self.next:
            if name in ("space", "return"):
                self.hurry()
            return
        elif battle.turn in ("start", "over"):
            if name in ("space", "return"):
                self.go_on()
            return
        elif self.casting and name in ("space", "return"):
            return
        elif name in ("space", "return"):
            self.again()
            return
        elif name == "c":
            self.open_spells()
        elif name in ARROWS:
            x, y = battle.active.at
            self.choose((x + ARROWS[name][0], y + ARROWS[name][1]))
            return
        elif name == "tab":
            self.casting = None
            self.next_hero()
        elif name == "w":
            self.casting = None
            self.swap()
        elif name == "e":
            self.casting = None
            self.end()
            return
        elif name == "r":
            self.casting = None
            self.run(sure is battle.active)
            return
        elif name == "o":
            self.casting = None
            if not spells.oil_left(battle) or battle.active.swings:
                self.say("No oil now", f"{battle.active.name} has already attacked." if battle.active.swings else
                         "There is no flask of oil left. The store in Thornwatch sells them.")
            else:
                self.aim(spells.OIL)
                return
        elif name == "t":
            self.casting = None
            if self.turn_dead():
                return
        elif name == "d":
            self.casting = None
            if self.drink():
                return
        elif name == "b":
            self.casting = None
            ally = next(iter(battle.tendable(battle.active)), None)
            if ally:
                self.tend(ally)
                return
            self.say("Nobody to bandage", f"{battle.active.name} must be next to somebody who is bleeding.")
        window.redraw()

    def open_sheet(self, number):
        if not self.next:                # opening it would stop what is going on by itself
            self.stop_casting()
            self.leaving = False
            self.window.play("page")
            self.window.show(Sheet(self.adventure, number, "fight", self))

    def go_on(self):
        if self.battle.turn == "over":
            self.is_over(self.battle.winner)
            return
        self.window.play("dice")
        self.battle.begin()
        self.say("The fight begins", " ".join(self.battle.log) or "Nobody is taken by surprise.")
        self.carry_on()

    def say(self, title, words):
        self.story, self.roll = (title, words), None

    def choose(self, spot):
        """A square was clicked: strike who is there, bandage them, take over that hero, or walk there."""
        battle = self.battle
        if self.next or battle.turn != "heroes":
            return
        if self.casting:
            self.cast_at(spot)
            return
        hero, there, down = battle.active, battle.standing_at(spot), battle.fallen_at(spot)
        self.leaving = False
        if there and there.side == "monsters":
            way = battle.way_to(hero, there)
            if way is None:
                reason = battle.why_not(hero, there)
                if not hero.swings and any(far(spot, there.at) == 1 for spot in battle.ways(hero)):
                    reason = f"To get at that one, {hero.name} has to turn away from an enemy, who gets a free swing. " \
                             "Walk first if you want to risk it (red dots)."
                elif reason == "Too far away.":
                    reason = f"It is too far for {hero.name} to reach this round."
                self.say(cap(there.name), reason)
                self.window.redraw()
            else:
                self.go_and_strike(hero, there, way)
        elif there:
            if there.done:
                self.say(there.name, "Has finished for this round.")
            else:
                battle.active = there
            self.window.redraw()
        elif down and down in battle.tendable(hero):
            self.tend(down)
        else:
            self.walk(hero, spot)

    def walk(self, hero, spot):
        came_from = hero.at
        tied, happened = self.battle.tied, self.battle.walk_to(hero, spot)
        if happened:
            way, swings = happened
            self.shown[hero] = came_from
            self.show_swings(hero, swings, tied, lambda: self.show_walk(hero, came_from, way, self.carry_on))
        elif spot in self.battle.squares:
            self.say(hero.name, "Can't walk that far this round." if hero.steps else "Has no steps left this round.")
            self.window.redraw()

    def run(self, sure=False):
        """Make for the way out. If that gives somebody a free swing, say so first."""
        battle, hero = self.battle, self.battle.active
        way = battle.run_way(hero) if not hero.swings else None
        if way is None:
            self.say(hero.name, "Has attacked already, and can't run until the next round." if hero.swings else
                     "There is no getting past them to the way out.")
            self.window.redraw()
            return
        risk = len(battle.run_risk(hero, way))
        if risk and not sure:
            self.sure = hero
            self.say("Run for it?", f"{hero.name} has to turn away from {'an enemy' if risk == 1 else f'{risk} enemies'}, "
                                    "who can swing from behind.\n\nPress R again to run anyway.")
            self.window.redraw()
            return
        came_from, tied = hero.at, battle.tied
        way, swings = battle.run(hero)
        if hero.gone:
            words = "Gets away down the tunnel."
            if battle.turn != "over":
                words += " The fight goes on until everybody on their feet is out."
        else:
            words = "Runs for the way out." if way else "Can't get any further this round."
        self.say(hero.name, words)
        told = self.story
        self.shown[hero] = came_from

        def then():
            if hero.body.standing:
                self.say(*told)
            self.show_walk(hero, came_from, way, self.carry_on)
        self.show_swings(hero, swings, tied, then)

    def show_swings(self, hero, swings, tied, then):
        """The free swings at somebody who turned away, one after the other."""
        if not swings:
            then()
            return
        foe, blow = swings[0]
        self.show_roll(foe, hero, tied, blow, "swings at")
        self.window.redraw()
        self.after(READ, lambda: self.show_swings(hero, swings[1:], tied, then))

    def go_and_strike(self, hero, target, way):
        came_from = hero.at
        self.battle.walk(hero, way)
        self.show_walk(hero, came_from, way, lambda: self.strike(hero, target))

    def strike(self, piece, target):
        tied, asleep = self.battle.tied, target.asleep
        blow = self.battle.attack(piece, target)
        if isinstance(blow, Harm):
            self.window.play("dice")
            self.say(piece.name, f"{cap(target.name)} {'never wakes up' if asleep else 'could not move, and falls'}.\n\n{self.battle.take_news()}".strip())
        else:
            self.show_roll(piece, target, tied, blow)
        self.carry_on()

    def show_roll(self, piece, target, tied, blow, doing="attacks"):
        self.window.play("dice")
        self.hear_blow(piece, blow, doing == "shoots at")
        notes = [f"{cap(target.name)} turned away: a free swing from behind."] if doing == "swings at" else []
        if blow.multiplier > 1:
            notes.append(f"From behind: the damage dice count {blow.multiplier} times!")
        if tied and blow.hit:
            notes.append("Both sides act at once: the blow lands when everybody has acted.")
        news = self.battle.take_news()
        if news:
            notes.append(news)
        self.roll = (f"{cap(piece.name)} {doing} {target.name}", blow, " ".join(notes))

    def tend(self, ally):
        hero = self.battle.active
        self.battle.tend(hero, ally)
        self.window.play("cloth")
        self.say(hero.name, f"Ties a bandage round {ally.name}'s wounds. The bleeding stops.")
        self.carry_on()

    def drink(self):
        hero = self.battle.active
        friend = spells.potion_for(self.battle, hero)
        if not friend:
            self.say("No potion now", f"{hero.name} has already attacked." if hero.swings else
                     "There is no potion left, or nobody in reach needs one.")
            return False
        words = spells.drink(self.battle, hero)
        self.window.play("heal")
        self.say(f"{hero.name} {'drinks a potion' if friend is hero else f'gives {friend.name} a potion'}", words)
        self.carry_on()
        return True

    def turn_dead(self):
        """A cleric holds up the holy sign."""
        hero = self.battle.active
        reason = turning.why_not(self.battle, hero)
        if reason:
            self.say("Not now", reason)
            return False
        words = turning.turn(self.battle, hero)
        self.window.play("magic")
        self.say("The holy sign", words)
        self.carry_on()
        return True

    # ---------- spells ----------
    def open_spells(self):
        reason = spells.why_not(self.battle.active)
        if reason:
            self.say("No spell now", reason)
        else:
            self.casting, self.roll = "choose", None

    def stop_casting(self):
        self.casting = self.pointed = None

    def aim(self, name):
        hero = self.battle.active
        if name != spells.OIL and spells.CHOOSE[name] is None:
            self.cast(name, hero.at)
        elif not spells.aims(self.battle, hero, name):
            self.stop_casting()
            self.say(cap(name), "There is nobody it would help." if name in (*spells.TOUCH, "dispel magic") else
                     "There is nobody in reach and in sight.")
        else:
            self.casting, self.pointed = name, None
        self.window.redraw()

    def cast_at(self, spot):
        """A square was chosen while the spells are open. Choosing one that can't be reached does nothing."""
        if self.casting != "choose" and spot in spells.aims(self.battle, self.battle.active, self.casting):
            if self.casting == spells.OIL:
                self.throw_oil(spot)
            else:
                self.cast(self.casting, spot)

    def cast(self, name, spot):
        hero, tied = self.battle.active, self.battle.tied
        self.stop_casting()
        self.window.play({**dict.fromkeys(spells.CURES, "heal"), "flame strike": "flames", "ice storm": "crash", "cone of cold": "crash", "burning hands": "flames", "fireball": "flames", "lightning bolt": "crash"}.get(name, "magic"))
        words = spells.cast(self.battle, hero, name, spot)
        if tied and name in ("magic missile", "burning hands", *spells.AT_EVERYBODY):
            words += "\n\nBoth sides act at once: the damage lands when everybody has acted."
        news = self.battle.take_news()
        if news:
            words += "\n\n" + news
        self.say(f"{hero.name} casts {name}", words)
        self.carry_on()

    def throw_oil(self, spot):
        hero, tied = self.battle.active, self.battle.tied
        self.stop_casting()
        self.window.play("flames")
        words = spells.throw_oil(self.battle, hero, spot)
        if tied:
            words += "\n\nBoth sides act at once: the damage lands when everybody has acted."
        news = self.battle.take_news()
        self.say(f"{hero.name} throws burning oil", words + (f"\n\n{news}" if news else ""))
        self.carry_on()

    def point(self, spot):
        if self.casting not in (None, "choose") and spot != self.pointed:
            self.pointed = spot
            self.window.redraw()

    def swap(self):
        hero = self.battle.active
        name = self.battle.swap(hero)
        if name:
            self.window.play("cloth")
        self.say(hero.name, f"Takes the {called(name)} in hand." if name else "Can't change weapons after attacking."
                 if hero.swings else "Has no other weapon.")

    def next_hero(self):
        heroes = [piece for piece in self.battle.heroes if not piece.done]
        self.battle.active = heroes[(heroes.index(self.battle.active) + 1) % len(heroes)]

    def end(self):
        self.battle.end(self.battle.active)
        self.carry_on()

    def again(self):
        """One key for the same thing again: go for the same enemy, or the nearest, or wait."""
        hero = self.battle.active
        plan = self.battle.again(hero)
        if not plan:
            self.say("The same again?", f"{hero.name} hasn't done anything yet. Click a square to walk there, or an "
                                        "enemy to attack.")
            self.window.redraw()
            return
        doing, target, way = plan
        if doing == "run":
            self.run()
        elif doing == "attack":
            self.go_and_strike(hero, target, way)
        elif doing == "walk":
            came_from = hero.at
            self.battle.walk(hero, way)
            self.battle.finish(hero)
            self.say(hero.name, "Closes in.")
            self.show_walk(hero, came_from, way, self.carry_on)
        else:
            self.battle.finish(hero)
            self.carry_on()

    # ---------- what happens by itself ----------
    def carry_on(self, pause=READ):
        """After anything that was done: show it, and let the monsters act if it is their turn."""
        self.hear_falls()
        self.window.redraw()
        if self.battle.turn == "monsters":
            self.after(pause, self.monster)
        elif self.battle.turn == "over":
            self.after(pause, self.tell_the_end)

    def monster(self):
        battle = self.battle
        came_from, was_tied = next(piece for piece in battle.monsters if not piece.done).at, battle.tied
        piece, way, swings = battle.monster_moves()

        def strikes():
            tied = battle.tied
            struck = battle.monster_strikes(piece)
            if battle.spoken:
                self.window.play("flames" if piece.body.kind.breath else "magic")
                words, battle.spoken = battle.spoken, ""
                self.say(cap(piece.name), words)
                self.carry_on(2 * READ)
                return
            if struck:
                near = struck[0].at in battle.steps_from(piece.at)
                self.show_roll(piece, struck[0], tied, struck[1], "attacks" if near else "shoots at")
            elif piece.gone:
                self.say(cap(piece.name), "Bolts into the dark, and is gone.")
            self.carry_on(READ if struck or piece.gone else GLANCE)
        self.shown[piece] = came_from
        self.show_swings(piece, swings, was_tied, lambda: self.show_walk(piece, came_from, way, strikes))

    def tell_the_end(self):
        if self.battle.winner != "fled":
            self.window.play("won" if self.battle.winner == "heroes" else "lost")
        if self.battle.winner in ("heroes", "fled"):
            down = [piece.name for piece in self.battle.heroes if piece.body.unconscious]
            dead = [piece.name for piece in self.battle.heroes if piece.body.character["condition"] == "dead"]
            ran = len(self.battle.fled)
            words = "The last of them falls, and it is quiet." if not ran else \
                f"It is quiet. {'One of them' if ran == 1 else f'{ran} of them'} got away into the dark."
            if self.battle.winner == "fled":
                words = "You stumble back down the tunnel. Nobody comes after you." if not self.battle.outdoors else \
                    "You run until your breath gives out. Nobody comes after you."
            if down:
                words += f"\n\n{'Dragged along' if self.battle.winner == 'fled' else 'Bandaged'}, but out cold: {', '.join(down)}."
            if dead:
                words += f"\n\nDead: {', '.join(dead)}. The chapel in Thornwatch can bring them back."
            self.say("You got away" if self.battle.winner == "fled" else "You have won!", words + "\n\n(Space to go on)")
        else:
            self.say("Everybody is down", "The torch rolls away and goes out.\n\n(Space to go on)")
        self.window.redraw()

    # ---------- drawing ----------
    def corner(self, spot):
        """The left top corner of a fight square, in layout units."""
        return (LEFT + (self.left + spot[0] * self.size) * theme.PIXEL, TOP + (self.top + spot[1] * self.size) * theme.PIXEL)

    def draw(self, window):
        self.window = window
        battle = self.battle
        window.panel(*VIEW)
        window.picture(self.name, self.floor, LEFT, TOP)
        self.draw_ways_out(window)
        choosing = battle.turn == "heroes" and not self.next
        if choosing and not self.casting:
            self.draw_choices(window)
        for piece in battle.heroes:
            if not piece.body.standing and piece.at:
                self.draw_piece(window, piece)
        running = [piece for piece in self.shown if piece.gone or not piece.standing and piece.side == "monsters"]
        for piece in battle.monsters + battle.heroes + running:         # running: gone already, but still being shown
            if piece.standing or piece in running:
                self.draw_piece(window, piece)
        if choosing and self.casting not in (None, "choose"):
            self.draw_aim(window)
        for spot in battle.squares:
            x, y = self.corner(spot)
            window.click_area(x, y, x + self.size * theme.PIXEL, y + self.size * theme.PIXEL,
                              lambda spot=spot: self.clicked(spot), lambda spot=spot: self.point(spot))
        self.draw_turn(window)
        if self.leaving:
            draw_story(window, *LEAVE)
        elif choosing and self.casting:
            self.draw_spells(window)
        elif self.roll:
            self.draw_roll(window)
        else:
            draw_story(window, *self.story)
        active = battle.active.body.character if battle.turn == "heroes" and battle.active else None
        done = [piece.body.character for piece in battle.heroes if piece.done] if battle.turn == "heroes" else []
        notes = {piece.body.character["id"]: ", ".join(
            f"{piece.images} image{'s' * (piece.images > 1)} ({left})" if name == "mirror image" else
            cap(name if left > WHILE // 2 else f"{name} ({left})") for name, left in piece.effects.items())
                 for piece in battle.heroes if piece.standing and piece.effects}
        notes.update({piece.body.character["id"]: "Got away" for piece in battle.heroes if piece.gone})
        draw_cards(window, self.adventure.heroes, active, done, notes, self.open_sheet)
        if battle.turn in ("start", "over"):
            draw_keys(window, (("Space", "go on"), ("Esc", "main menu"), ("F10", "sound"), ("F11", "full screen")))
        else:
            other = battle.next_weapon(battle.active) if active else None
            magic = (("C", "cast"),) if active and spells.prepared(battle.active) else ()
            holy = (("T", "turn the dead"),) if active and not turning.why_not(battle, battle.active) else ()
            oil = (("O", "oil"),) if active and not battle.active.swings and spells.oil_left(battle) else ()
            drink = (("D", "drink"),) if active and spells.potion_for(battle, battle.active) else ()
            tend = (("B", "bandage"),) if active and any(piece.body.bleeding for piece in battle.heroes) else ()
            draw_keys(window, (("Click", "walk, attack"), ("Space", "again"), ("Tab", "next hero"),
                               ("W", f"take {full_name(other)}" if other else "weapon"), *magic, *holy, *oil, *drink, *tend,
                               ("R", "run"), ("E", "end"), ("Esc", "menu")))

    def clicked(self, spot):
        if self.battle.turn in ("start", "over") or self.next:
            self.key(self.window, "space")
        else:
            self.choose(spot)

    def draw_spells(self, window):
        """The list of spells ready to cast, or what to do with the one chosen."""
        hero = self.battle.active
        if self.casting != "choose":
            words = "Click where it should burst." if self.casting == spells.OIL else spells.CHOOSE[self.casting]
            if self.pointed in spells.aims(self.battle, hero, self.casting):
                people = spells.touched(self.battle, hero, self.casting, self.pointed)
                words += f"\n\nHere it reaches {spells.names(people)}." if people else "\n\nNobody is there."
                friends = [one for one in people if one.side == "heroes"] if self.casting in spells.AT_EVERYBODY else ()
                if friends:
                    words += f"\n\nCAREFUL: it would hurt {' and '.join(one.name for one in friends)}!"
            draw_story(window, cap(self.casting), words + "\n\n(Esc to choose something else)")
            return
        ready = spells.prepared(hero)
        step = 34 if len(ready) < 10 else 25
        top = min(STORY[1], STORY[3] - 84 - step * len(ready))              # a long list covers the panel above it too
        draw_story(window, f"{hero.name}'s spells", "", top)
        x, y = STORY[0] + 20, top + 44
        for i, (name, count) in enumerate(ready.items()):
            words = f"{i + 1}  {cap(name)}" + (f" x{count}" if count > 1 else "")
            window.button(x, y + i * step, x + 258, y + i * step + step - (6 if step > 30 else 3), words, lambda name=name: self.aim(name),
                          size=14 if step > 30 else 12)
        small(window, x, STORY[3] - 34, "(Esc to do something else)", theme.DIM, size=12)

    def draw_aim(self, window):
        """Blue dots where the spell may go, and a blue frame round everything it covers under the mouse."""
        battle, hero, half = self.battle, self.battle.active, self.size * theme.PIXEL / 2
        allowed = spells.aims(battle, hero, self.casting)
        for spot in allowed:
            x, y = self.corner(spot)
            window.box(x + half - 4, y + half - 4, x + half + 4, y + half + 4, "#101828")
            window.box(x + half - 3, y + half - 3, x + half + 3, y + half + 3, MAGIC)
        if self.pointed in allowed:
            for spot in spells.squares(battle, hero, self.casting, self.pointed):
                self.frame(window, spot, MAGIC, 3)

    def draw_choices(self, window):
        """Dots where the active hero can walk: gold ones for a backstab, red ones where leaving gives a free swing.
        (draw_piece frames who can be struck.)"""
        battle, hero, wide = self.battle, self.battle.active, self.size * theme.PIXEL
        thief = hero.body.character["class"] == "thief" and not hero.shoots()
        for spot, way in battle.ways(hero).items() if not hero.swings else ():
            x, y = self.corner(spot)
            x, y = x + wide / 2, y + wide / 2
            sneaky = thief and any(battle.behind(foe, spot, hero) and not battle.why_not(hero, foe, spot=spot)
                                   for foe in battle.monsters)
            r = 5 if sneaky else 3
            window.box(x - r - 1, y - r - 1, x + r + 1, y + r + 1, "#1a1210")
            window.box(x - r, y - r, x + r, y + r, "#e8604a" if battle.risk(hero, way) else theme.GOLD if sneaky else "#cbb48c")

    def draw_ways_out(self, window):
        """Green squares: the party gets away there. Dark red arrows: where the monsters can run."""
        wide = self.size * theme.PIXEL
        for spot in self.battle.out:
            x, y = self.corner(spot)
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):                 # just the corners of the square
                cx, cy, sx, sy = x + a * wide, y + b * wide, 1 - 2 * a, 1 - 2 * b
                window.box(min(cx, cx + sx * 12), min(cy, cy + sy * 2), max(cx, cx + sx * 12), max(cy, cy + sy * 2), WAY_OUT)
                window.box(min(cx, cx + sx * 2), min(cy, cy + sy * 12), max(cx, cx + sx * 2), max(cy, cy + sy * 12), WAY_OUT)
        for spot, (_, (dx, dy)) in self.battle.exits.items():
            x, y = self.corner(spot)
            mx, my = x + wide / 2 + dx * (wide / 2 + 3), y + wide / 2 + dy * (wide / 2 + 3)
            window.polygon([(mx + dx * 10, my + dy * 10), (mx - dy * 9, my + dx * 9), (mx + dy * 9, my - dx * 9)],
                           THEIRS, "#140c0a", 1)

    def frame(self, window, spot, colour, thick, inside=0):
        (x, y), wide = self.corner(spot), self.size * theme.PIXEL - 2 * inside
        x, y = x + inside, y + inside
        for box in ((x, y, x + wide, y + thick), (x, y + wide - thick, x + wide, y + wide), (x, y, x + thick, y + wide),
                    (x + wide - thick, y, x + wide, y + wide)):
            window.box(*box, colour)

    def draw_piece(self, window, piece):
        spot = self.shown.get(piece, piece.at)
        (x, y), wide = self.corner(spot), self.size * theme.PIXEL
        battle = self.battle
        name, art = self.faces[piece]
        fits = (wide - 4) * window.zoom / max(art.width, art.height)
        pixel = (int(fits) if fits >= 2 else fits) / window.zoom       # whole dots, unless they would be very small
        if piece.side == "monsters":
            struck = battle.turn == "heroes" and not self.next and not self.casting and battle.way_to(battle.active, piece) is not None
            self.frame(window, spot, "#f0603c" if struck else THEIRS, 4 if struck else 2)
        elif piece.body.standing:
            active = battle.turn == "heroes" and piece is battle.active
            self.frame(window, spot, theme.GOLD if active else OURS, 4 if active else 2)
        px, py = x + (wide - art.width * pixel) / 2, y + (wide - art.height * pixel) / 2
        window.picture(name, art, px, py, pixel=pixel)
        if not piece.body.standing:
            self.frame(window, spot, "#4a4038", 2)
            for a, b in (((0, 0), (1, 1)), ((1, 0), (0, 1))):
                window.line([(x + 6 + a[0] * (wide - 12), y + 6 + a[1] * (wide - 12)),
                             (x + 6 + b[0] * (wide - 12), y + 6 + b[1] * (wide - 12))], "#c03428", 2)
            return
        if piece.images or "invisibility" in piece.effects:
            words = f"+{piece.images}" if piece.images else "?"
            window.text(x + wide * .48 + 1, y + 2, words, 15, "#101828")
            window.text(x + wide * .48, y + 1, words, 15, MAGIC)
        if "web" in piece.effects:
            for a, b in ((0, 0), (0, 1)):
                window.line([(x + wide * a, y + wide * b), (x + wide * (1 - a), y + wide * (1 - b))], "#d8dce4", 2)
        if "stinking cloud" in piece.effects:
            for a, b in ((.15, .1), (.5, .0), (.7, .25)):
                window.text(x + wide * a + 1, y + wide * b + 1, "~", 20, "#101828")
                window.text(x + wide * a, y + wide * b, "~", 20, "#8ac04a")
        if piece.effects.keys() & {"hold person", "hold monster"}:
            self.frame(window, spot, MAGIC, 3, 5)
        if piece.helpless and not piece.asleep:
            return
        if piece.asleep:
            for dx, dy, size in ((.62, .2, 13), (.78, .02, 17)):
                window.text(x + wide * dx + 1, y + wide * dy + 1, "z", size, "#101828")
                window.text(x + wide * dx, y + wide * dy, "z", size, MAGIC)
            return
        dx, dy = piece.facing                        # a small arrowhead on the side they face
        n, half = math.hypot(dx, dy), wide / 2
        dx, dy, mx, my = dx / n, dy / n, x + half + dx * (half - 4), y + half + dy * (half - 4)
        window.polygon([(mx + dx * 5, my + dy * 5), (mx - dx * 4 - dy * 6, my - dy * 4 + dx * 6),
                        (mx - dx * 4 + dy * 6, my - dy * 4 - dx * 6)], OURS if piece.side == "heroes" else THEIRS, "#140c0a", 1)
        if piece.side == "monsters" and piece.body.hp < piece.body.max_hp:
            window.box(x + 5, y + wide - 8, x + wide - 5, y + wide - 3, "#100c0c")
            window.box(x + 6, y + wide - 7, x + 6 + (wide - 12) * piece.body.hp / piece.body.max_hp, y + wide - 4, "#ce4234")

    def draw_turn(self, window):
        """In place of the map: the round, who acts first, and what has happened."""
        window.panel(*MAP)
        x, battle = MAP[0] + 20, self.battle
        if battle.turn == "start":
            window.text(x, 22, "A fight!", 22, theme.GOLD)
            small(window, x, 62, "Click a hero's card at any time to see their sheet.", theme.DIM, 258)
            return
        window.text(x, 20, f"Round {battle.round}", 22, theme.GOLD)
        ours, theirs = battle.dice
        draw_die(window, x + 18, 76, ours, "#2e4284", "#4862b2", 20)
        draw_die(window, x + 64, 76, theirs, "#962222", "#c03830", 20)
        small(window, x + 94, 58, f"You {ours}, they {theirs}", size=13)
        small(window, x + 94, 78, "Both sides at once" if battle.tied else "Highest goes first", theme.DIM, size=13)
        now = {"heroes": f"{battle.active.name}'s turn" if battle.active else "", "monsters": "Their turn",
               "over": "It is over"}[battle.turn]
        if battle.turn == "heroes" and battle.active and battle.active.swings:
            now = f"{battle.active.name} can attack again"
        window.text_to_fit(x, 106, now, 258, 15, OURS if battle.turn == "heroes" else BAD, theme.MONO)
        for i, words in enumerate(battle.log[-8:]):
            recent = i >= len(battle.log[-8:]) - 2
            window.text_to_fit(x, 134 + i * 19, words, 258, 13, theme.TEXT if recent else theme.DIM, theme.MONO, False)

    def draw_roll(self, window):
        title, blow, notes = self.roll
        draw_story(window, title, "")
        x, y = STORY[0] + 20, STORY[1]
        draw_die(window, x + 28, y + 74, blow.die, "#962222", "#c03830")
        total = f"Rolled {blow.die}"
        if blow.bonus:
            total += f" {'+' if blow.bonus > 0 else '-'} {abs(blow.bonus)} = {blow.die + blow.bonus}"
        small(window, x + 70, y + 46, f"Needs {blow.needed} or more", theme.DIM)
        small(window, x + 70, y + 66, total)
        words = "Only an image!" if blow.image else "A hit!" if blow.hit else "A miss"
        window.text(x + 70, y + 86, words, 14, GOOD if blow.hit else BAD, theme.MONO)
        if blow.hit and not blow.image:
            draw_die(window, x + 28, y + 132, blow.damage, "#2e4284", "#4862b2", 22)
            small(window, x + 70, y + 123, f"{blow.damage} damage")
        if notes:
            small(window, x, y + 160, notes, theme.GOLD, 262, 12)
