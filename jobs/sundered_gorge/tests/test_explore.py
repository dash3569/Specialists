"""Step 6: walking through a cave, and the picture of it."""
import unittest
from collections import Counter, deque

import cave_art
import party
from adventure import Adventure, Cave
from creatures import inhabitants
from explore import Explore
from level import DOOR, FLOOR, JAMMED, LOCKED, SECRET, TRAP, WAY_IN
from warrens import WARRENS


class FakeWindow:
    """Stands in for the real window. Time passes only when wait() is called."""
    def __init__(self):
        self.screen, self.todo, self.pictures = None, [], 0
        self.played = []

    def show(self, screen):
        self.screen = screen

    def play(self, name, gap=0.0):
        self.played.append(name)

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


class TheMap(unittest.TestCase):
    def test_it_starts_small_and_fills_in(self):
        cave = Cave(WARRENS)
        self.assertEqual(cave.seen, {(12, 17), (12, 16), (12, 15), (12, 14)})
        cave.step()
        cave.step()
        self.assertTrue({(11, 14), (13, 15)} <= cave.seen)                     # the whole lookout
        self.assertNotIn((12, 7), cave.seen)

    def test_it_never_gives_a_secret_away(self):
        """Walk everywhere without finding secrets: nothing behind them, or the doors themselves, may be mapped."""
        cave, can_reach = Cave(WARRENS), WARRENS.reach(shut=JAMMED + LOCKED + SECRET)
        cave.opened = set(WARRENS.squares(DOOR))
        for cave.at in sorted(can_reach):
            cave.look()
        self.assertEqual(cave.seen, can_reach | set(WARRENS.squares(JAMMED + LOCKED)))

    def test_a_shut_door_hides_what_is_behind_it(self):
        cave = Cave(WARRENS)
        cave.at, cave.facing = (12, 6), 0
        cave.look()
        self.assertIn((12, 5), cave.seen)
        self.assertNotIn((12, 4), cave.seen)
        cave.step()
        self.assertIn((12, 4), cave.seen)

    def test_it_is_kept_when_the_party_goes_home(self):
        game = Adventure(party.ready_made())
        cave = game.enter(WARRENS)
        cave.step()
        cave.step()
        seen = set(cave.seen)
        self.assertEqual(game.enter(WARRENS).seen, seen)


class Screen(unittest.TestCase):
    def setUp(self):
        self.window, self.home = FakeWindow(), []
        self.game = Adventure(party.ready_made())
        self.screen = Explore(self.game, WARRENS, self.home.append, "the title")
        self.screen.cave.beaten.update(WARRENS.rooms)          # nobody to fight: see test_battle.py for that
        self.screen.cave.taken.update(range(len(WARRENS.finds)))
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

    def test_sounds(self):
        self.press("up", "up", "left", "up", "up", "m", "m")
        self.assertEqual(self.window.played, ["step1", "step2", "room", "step1", "bump", "page", "page"])
        self.window.played.clear()
        for at, sound in (((12, 6), "door"), ((20, 7), "stuck"), ((21, 12), "locked")):
            self.screen.cave.at, self.screen.cave.facing = at, 2 if sound == "locked" else 0
            self.screen.stand()
            self.press("up")
            self.assertEqual(self.window.played.pop(), sound)

    def test_the_big_map(self):
        self.press("m", "up", "right")                   # walking goes on with the map open
        self.assertEqual((self.screen.big_map, self.screen.cave.at, self.screen.cave.facing), (True, (12, 16), 1))
        self.press("escape")                             # closes the map and does not ask to leave
        self.assertEqual((self.screen.big_map, self.screen.leaving), (False, False))

    def test_walking_out_takes_a_day(self):
        self.press("down")
        self.assertEqual((self.home, self.game.day), ([False], 2))

    def test_leaving_needs_escape_twice(self):
        self.press("escape", "up")
        self.assertEqual((self.window.screen, self.screen.cave.at), (self.screen, WARRENS.start))
        self.press("escape", "escape")
        self.assertEqual(self.window.screen, "the title")


class Pictures(unittest.TestCase):
    def test_room_populations(self):
        expected = Counter()
        for group in WARRENS.groups:
            expected[group.room] += group.count
        actual = Counter(WARRENS.room_at(int(x), int(y)).name for x, y, _, _ in inhabitants(WARRENS))
        self.assertEqual(actual, expected)

    def test_larder_door_hides_rats(self):
        painter, cave = cave_art.Painter(), Cave(WARRENS)
        rats = [f for f in inhabitants(WARRENS) if 7 <= f[1] < 10 and f[0] > 18]
        self.assertEqual(len(rats), 3)

        def view(figures):
            return painter.paint(cave.looks_like, 21.5, 11.5, 0, figures=figures)

        self.assertEqual(view(rats), view([]))
        cave.opened.add((21, 10))
        self.assertNotEqual(view(rats), view([]))

    def test_every_view_can_be_painted(self):
        figures = inhabitants(WARRENS)
        painter, cave = cave_art.Painter(), Cave(WARRENS)
        cave.opened = set(WARRENS.squares(DOOR + JAMMED + LOCKED + SECRET))
        for i, (x, y) in enumerate(sorted(WARRENS.reach(shut=""))):
            for turn in (i % 4, i % 4 + 0.25):
                rows = painter.paint(cave.looks_like, x + 0.5, y + 0.5, turn, i % 4, figures)
                self.assertEqual((len(rows), {len(row) for row in rows}), (cave_art.HEIGHT, {cave_art.WIDTH}))
        self.assertEqual({len(colour) for row in painter.flame_on(rows, 0) for colour in row}, {3})


if __name__ == "__main__":
    unittest.main()
