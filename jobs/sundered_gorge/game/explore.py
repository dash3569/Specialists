"""Walking through a lair in first person."""
import theme
from battle import Battle
from cave_art import FLAME, Painter
from creatures import inhabitants, residents
from fight_screen import LEAVE, FightScreen
from maps import draw_big, draw_small
from parts import VIEW, draw_cards, draw_keys, draw_story
from sheet import Sheet

FRAMES, PAUSE = 4, 38                # pictures for one step or turn, and the milliseconds between them
BOB = (2, 3, 2, 0)                   # how far the torch drops during a step
LEFT, TOP = VIEW[0] + 6, VIEW[1] + 6

TUNNELS = ("In the tunnels", "Low, narrow and dark. The torch hisses, and small things scurry away from the light.")
SAID = {
    "opened": ("The door", "The latch lifts, and it swings heavily open."),
    "jammed": ("A jammed door", "It is swollen tight in its frame. Somebody strong could break it down, with a lot of "
                                "noise.\n\n(Forcing doors isn't built yet.)"),
    "locked": ("A locked door", "A good lock, and well oiled. Somebody cares about what is in there.\n\n"
                                "(Picking locks isn't built yet.)"),
}
WON = "The fight is won."
RAN = "You catch your breath. They are still in there, and they know you now."


class Explore:
    loop = "torch"                   # the sound that goes on all the time
    painter = None                   # made the first time it is needed, then kept

    def __init__(self, adventure, level, go_home, title_screen):
        """go_home(carried): called when the party walks out, or is carried out after losing a fight."""
        if not Explore.painter:
            Explore.painter = Painter()
        self.adventure, self.cave = adventure, adventure.enter(level)
        self.figures = inhabitants(level, self.cave.beaten, self.cave.survivors)
        self.go_home, self.title_screen = go_home, title_screen
        self.window = None
        self.coming = []             # the pictures still to show: (x, y, turn, bob)
        self.moving = None           # the key being carried out
        self.waiting = None          # a key pressed meanwhile
        self.fight = None            # a fight about to start: (the room's name, where the party came from)
        self.leaving = False
        self.big_map = False         # the whole map is open, in place of the view
        self.left_foot = False
        self.flicker = 0
        self.rows = None
        self.story = (level.name, "You light a torch and duck inside.")
        self.stand()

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
        if name == "c":
            self.open_sheet(0)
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

    def walk(self, name):
        (x, y, turn, _), room, came_from = self.pose, self.cave.room(), self.cave.at
        happened = self.cave.step(name == "up")
        if happened == "moved":
            self.left_foot = not self.left_foot
            self.window.play("step1" if self.left_foot else "step2")
            nx, ny = self.cave.at[0] + 0.5, self.cave.at[1] + 0.5
            self.look_round(room)
            self.meet(room, came_from)
            self.go(name, [(x + (nx - x) * i / FRAMES, y + (ny - y) * i / FRAMES, turn, BOB[i - 1])
                           for i in range(1, FRAMES + 1)])
        elif happened == "out":
            self.adventure.back_to_town()
            self.go_home(False)
        elif happened == "rock":
            self.window.play("bump", 0.5)
        elif happened in SAID:
            self.window.play({"opened": "door", "jammed": "stuck", "locked": "locked"}[happened], 0.6)
            self.story = SAID[happened]
            self.rows = None
            self.window.redraw()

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
            self.story = TUNNELS
        if thing:
            self.story = (self.story[0], thing.look)
        found = self.adventure.pick_up(cave, cave.at)
        if found:
            self.window.play("coins", .2)
            self.story = (self.story[0], "\n\n".join([self.story[1], *found]))

    def meet(self, room_before, came_from):
        """Somebody who wants to fight may live here."""
        room = self.cave.room()
        if room and room != room_before and room.name not in self.cave.beaten and residents(self.cave.level, room.name):
            self.fight = (room.name, came_from)

    def start_fight(self):
        (room, came_from), self.fight, self.waiting = self.fight, None, None
        battle = Battle.in_room(self.cave, room, came_from, self.adventure.heroes)

        def is_over(winner):
            gains = self.adventure.after_fight(self.cave, room, battle, came_from)
            if winner == "monsters":
                self.adventure.back_to_town(carried=True)
                self.go_home(True)
                return
            self.figures = inhabitants(self.cave.level, self.cave.beaten, self.cave.survivors)
            title, words = ("Back in the tunnel", RAN) if winner == "fled" else (self.story[0], WON)
            self.story = (title, "\n\n".join([words, *gains]))
            if any("gold" in line for line in gains):
                self.window.play("coins")
            self.stand()
            self.window.show(self)
        title, words = self.story
        self.window.show(FightScreen(self.adventure, battle, (title, words + "\n\n(Space to fight)"), is_over,
                                     self.title_screen))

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
        self.stand()
        window.redraw()
        if self.fight:
            self.start_fight()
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
        draw_keys(window, (("Up Down", "walk"), ("Left Right", "turn"), ("C", "character sheet"), *ends, ("F10", "sound"), ("F11", "full screen")))

    def draw_first_person(self, window):
        window.panel(*VIEW)
        self.draw_view(window)
        name = self.cave.level.name
        window.box(LEFT, TOP, LEFT + window.text_width(name, 17) + 22, TOP + 30, theme.PANEL_DARK)
        window.text(LEFT + 10, TOP + 15, name, 17, theme.GOLD, anchor="w")
        right, bottom = VIEW[2] - 6, VIEW[3] - 6
        for x0, x1, key in ((LEFT, LEFT + 200, "left"), (LEFT + 200, right - 200, "up"), (right - 200, right, "right")):
            window.click_area(x0, TOP, x1, bottom, lambda key=key: self.key(window, key))
