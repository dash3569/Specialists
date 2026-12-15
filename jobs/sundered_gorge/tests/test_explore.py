"""Step 6: walking through a cave, and the picture of it."""
import unittest
from collections import deque

import cave_art
import party
from adventure import Adventure, Cave
from explore import Explore
from level import DOOR, FLOOR, JAMMED, LOCKED, SECRET, TRAP, WAY_IN
from warrens import WARRENS


class FakeWindow:
    """Stands in for the real window. Time passes only when wait() is called."""
    def __init__(self):
        self.screen, self.todo, self.pictures = None, [], 0

    def show(self, screen):
        self.screen = screen

    def redraw(self):
        pass

    def dots(self, name, rows, x, y):
        self.pictures += name == "view"

    def later(self, milliseconds, action):
        self.todo.append(action)

    def wait(self):
        while self.todo:
            self.todo.pop(0)()


class Walking(unittest.TestCase):
    def test_walking_reaches_everything_that_is_not_hidden_or_stuck(self):
        """Really walk it, with turn() and step(), from every square in all four directions."""
        seen, todo = {WARRENS.start}, deque([WARRENS.start])
        cave = Cave(WARRENS)
        happened = set()
        while todo:
            spot = todo.popleft()
            for way in range(4):
                cave.at, cave.facing = spot, way
                for _ in range(2):                       # the first try may only open a door
                    result = cave.step()
                    happened.add(result)
                    if result == "moved":
                        break
                if cave.at not in seen:
                    seen.add(cave.at)
                    todo.append(cave.at)
        self.assertEqual(seen, WARRENS.reach(shut=JAMMED + LOCKED + SECRET))
        self.assertEqual(happened, {"moved", "rock", "out", "opened", "jammed", "locked"})

    def test_backwards_and_turning(self):
        cave = Cave(WARRENS)
        self.assertEqual((cave.step(), cave.at), ("moved", (12, 16)))
        cave.turn(-1)
        self.assertEqual((cave.facing, cave.step()), (3, "rock"))
        cave.turn(1)
        self.assertEqual((cave.step(False), cave.at), ("moved", WARRENS.start))
        self.assertEqual((cave.step(False), cave.at), ("out", WARRENS.start))

    def test_doors_stay_open_after_going_home(self):
        game = Adventure(party.ready_made())
        cave = game.enter(WARRENS)
        cave.at, cave.facing = (12, 7), 0
        self.assertEqual([cave.step(), cave.step(), cave.step()], ["moved", "opened", "moved"])
        again = game.enter(WARRENS)
        self.assertEqual((again.at, again.facing), (WARRENS.start, WARRENS.facing))
        self.assertEqual(again.looks_like(12, 5), "doorway")

    def test_hidden_things_do_not_show(self):
        cave = Cave(WARRENS)
        for tile, look in ((SECRET, "rock"), (TRAP, "open"), (FLOOR, "open"), (WAY_IN, "open"), (DOOR, "door"),
                           (JAMMED, "door"), (LOCKED, "door")):
            self.assertEqual({cave.looks_like(*spot) for spot in WARRENS.squares(tile)}, {look})


class Screen(unittest.TestCase):
    def setUp(self):
        self.window, self.home = FakeWindow(), []
        self.game = Adventure(party.ready_made())
        self.screen = Explore(self.game, WARRENS, lambda: self.home.append(1), "the title")
        self.window.show(self.screen)

    def press(self, *names):
        for name in names:
            self.screen.key(self.window, name)
            self.window.wait()

    def test_a_room_is_described_once(self):
        self.press("up")
        self.assertEqual(self.screen.story[0], "In the tunnels")
        self.press("up")
        self.assertIn("knuckle-stones", self.screen.story[1])
        self.press("down", "up")
        self.assertIn("been here before", self.screen.story[1])

    def test_keys_pressed_while_moving(self):
        self.screen.key(self.window, "up")
        for name in ("up", "up", "right"):               # a held key must not pile up, but the turn is kept
            self.screen.key(self.window, name)
        self.window.wait()
        self.assertEqual((self.screen.cave.at, self.screen.cave.facing), ((12, 16), 1))

    def test_walking_out_takes_a_day(self):
        self.press("down")
        self.assertEqual((self.home, self.game.day), ([1], 2))

    def test_leaving_needs_escape_twice(self):
        self.press("escape", "up")
        self.assertEqual((self.window.screen, self.screen.cave.at), (self.screen, WARRENS.start))
        self.press("escape", "escape")
        self.assertEqual(self.window.screen, "the title")


class Pictures(unittest.TestCase):
    def test_every_view_can_be_painted(self):
        painter, cave = cave_art.Painter(), Cave(WARRENS)
        cave.opened = set(WARRENS.squares(DOOR + JAMMED + LOCKED + SECRET))
        for i, (x, y) in enumerate(sorted(WARRENS.reach(shut=""))):
            for turn in (i % 4, i % 4 + 0.25):
                rows = painter.paint(cave.looks_like, x + 0.5, y + 0.5, turn, i % 4)
                self.assertEqual((len(rows), {len(row) for row in rows}), (cave_art.HEIGHT, {cave_art.WIDTH}))
        self.assertEqual({len(colour) for row in painter.flame_on(rows, 0) for colour in row}, {3})


if __name__ == "__main__":
    unittest.main()
