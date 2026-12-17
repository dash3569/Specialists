"""The cave behind the crack: every rolled cave must pass the same checks as the lairs drawn by hand."""
import json
import random
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import creatures
import items
import party
import rolled_cave
import rules_tables as rules
import saving
import test_levels
from adventure import Adventure
from battle import Battle
from fight import MONSTERS
from lairs import level_called
from level import TRAP
from test_battle import Magic
from test_explore import FakeWindow

PLANS = [rolled_cave.roll(6 + n % 5, n) for n in range(40)]
FLOORS = [level for plan in PLANS for level in rolled_cave.levels(plan)]


class TheSameChecks(test_levels.EveryLevel):
    def each(self):
        for cave in FLOORS:
            with self.subTest(cave.name):
                yield cave


class Rolled(unittest.TestCase):
    def test_the_end_can_be_reached_without_keys_or_secrets(self):
        for plan in PLANS:
            floors = rolled_cave.levels(plan)
            for floor in floors:
                reach = floor.reach()
                if floor is floors[-1]:
                    x0, y0, _, _ = floor.rooms[floor.master.room].corners
                    self.assertIn((x0, y0), reach)
                    self.assertTrue(any(find.where == floor.master.room for find in floor.finds))
                else:
                    self.assertIsNone(floor.master)
                    (down, (name, spot, _, _)), = [(at, to) for at, to in floor.stairs.items() if to[3] == "down"]
                    self.assertIn(down, reach)
                    below = next(one for one in floors if one.name == name)
                    self.assertEqual(below.stairs[spot][:2], (floor.name, down))

    def test_everybody_has_room_and_a_picture(self):
        for floor in FLOORS:
            for room in floor.rooms.values():
                living = creatures.residents(floor, room.name)
                spots = [(round(x * 2), round(y * 2)) for _, _, x, y in living]
                self.assertEqual(len(set(spots)), len(spots))
                x0, y0, x1, y1 = room.corners
                self.assertTrue(all(2 * x0 <= x <= 2 * x1 + 1 and 2 * y0 <= y <= 2 * y1 + 1 for x, y in spots))
                wanted = sorted(group.kind for group in floor.groups for _ in range(group.count) if group.room == room.name)
                self.assertEqual(sorted(kind for kind, _, _, _ in living), wanted)
                self.assertTrue(set(wanted) <= set(MONSTERS))

    def test_traps_lie_where_the_map_says(self):
        self.assertTrue(any(floor.traps for floor in FLOORS))
        for floor in FLOORS:
            self.assertEqual(sorted(floor.squares(TRAP)), sorted(floor.traps))

    def test_the_same_seed_gives_the_same_cave_and_others_differ(self):
        self.assertEqual(rolled_cave.roll(7, 5), rolled_cave.roll(7, 5))
        self.assertGreater(len({plan[0] for plan in PLANS}), 35)
        self.assertEqual({len(plan) for plan in PLANS}, {1, 2, 3})


class InAGame(unittest.TestCase):
    def setUp(self):
        random.seed(6)
        self.game = Adventure(party.ready_made())
        self.game.done.add("heroes")

    def test_it_is_saved_and_stays_the_same(self):
        first = rolled_cave.find(self.game)
        self.assertIs(rolled_cave.find(self.game), first)
        cave = self.game.enter(first)
        cave.beaten.add("somewhere")
        again = saving.from_record(json.loads(json.dumps(saving.to_record(self.game))))
        self.assertEqual(again.rolled, self.game.rolled)
        self.assertEqual(again.caves[first.name].beaten, {"somewhere"})
        self.assertEqual(rolled_cave.find(again).rows, first.rows)
        self.assertEqual(level_called(first.name, again).name, first.name)
        self.assertIsNone(level_called(first.name, Adventure(party.ready_made())))

    def test_a_new_one_after_clearing_or_giving_up(self):
        first = rolled_cave.find(self.game)
        self.game.enter(first)
        self.assertFalse(rolled_cave.cleared(self.game))
        last = self.game.cave_of(rolled_cave.levels(self.game.rolled)[-1])
        last.beaten.add(last.level.master.room)
        before = [hero["experience"] for hero in self.game.heroes]
        self.assertTrue(self.game.master_beaten(last))
        self.assertTrue(all(hero["experience"] > old for hero, old in zip(self.game.heroes, before)))
        self.assertTrue(rolled_cave.cleared(self.game))
        rolled_cave.leave_for_good(self.game)
        self.assertFalse(self.game.caves)
        self.assertFalse(rolled_cave.cleared(self.game))
        self.assertNotEqual(rolled_cave.find(self.game).name, first.name)

    def test_it_suits_the_party(self):
        for level, wanted in ((3, 6), (6, 6), (8, 8), (10, 10), (14, 10)):
            for hero in self.game.heroes:
                hero["level"] = level
            self.assertEqual(rolled_cave.cave_level(self.game), wanted)

    def test_better_gear_goes_to_who_needs_it(self):
        heroes = self.game.heroes
        for _ in range(40):
            self.assertTrue(items.find(heroes, "good 2"))
        for hero in heroes:
            for thing in hero["armour"] + hero["weapons"]:
                if thing["magic"] == 2:
                    self.assertIsNone(hero.why_not_use(thing), (hero["class"], thing))
            names = [(thing["name"]) for thing in hero["armour"] + hero["weapons"] if thing["magic"] == 2]
            self.assertEqual(len(names), len(set(names)))


class AtTheCrack(unittest.TestCase):
    def setUp(self):
        random.seed(6)
        import wilds
        import wilds_screen
        self.game = Adventure(party.ready_made())
        self.game.place = wilds.GORGE
        self.screen = wilds_screen.Wilds(self.game, SimpleNamespace(come_home=None), None)
        self.window = FakeWindow()
        self.screen.window = self.window
        self.window.show = lambda screen: setattr(self.window, "screen", screen)
        self.screen.redraw = lambda: None

    def press(self, name):
        next(button for button in self.screen.buttons() if button.name == name).action()

    def test_shut_before_the_ending(self):
        self.press("crack")
        self.assertIsNone(self.game.rolled)
        self.assertIn("choked", self.screen.story[1])

    def test_in_out_and_giving_up(self):
        self.game.done.add("heroes")
        self.press("crack")
        first = self.game.rolled
        self.assertEqual(self.window.screen.cave.level.name, dict(first[0])["name"])
        self.press("crack")
        self.assertEqual([button.name for button in self.screen.buttons()], ["into crack", "other way", "leave crack"])
        self.press("other way")
        self.assertIs(self.game.rolled, first)               # asked first
        self.press("leave crack")
        self.assertIs(self.game.rolled, first)
        self.press("crack")
        self.press("other way")
        self.press("other way")
        self.assertIsNot(self.game.rolled, first)


class Fire(Magic):
    def test_the_wyrm_breathes_three_times_and_no_more(self):
        random.seed(2)
        made = self.make([("cinder-wyrm", "cinder-wyrm", 4, 1)])
        wyrm = made.monsters[0]
        self.put(made, Bram=(4, 4), Pip=(3, 4), Dorra=(4, 5), Ilyen=(0, 2))
        made.turn, made.tied, made.coming = "monsters", False, ["heroes"]
        for hero in made.heroes:
            hero.body.character["hit_points"] = hero.body.character["max_hit_points"] = 99
        wyrm.done, wyrm.hurt = False, False
        self.assertIsInstance(made, Battle)
        with patch.object(rules, "roll", return_value=20), patch.object(made, "saves", side_effect=lambda one, kind, change=0: one.name == "Pip"):
            self.assertEqual(made.monster_moves()[0].plan, "cast")
            self.assertIsNone(made.monster_strikes(wyrm))
        self.assertIn("breathes fire", made.spoken)
        hurt = {hero.name: 99 - hero.body.character["hit_points"] for hero in made.heroes}
        self.assertEqual((hurt["Bram"], hurt["Pip"], hurt["Ilyen"]), (20, 10, 0))
        self.assertEqual(wyrm.spells_left, 2)
        wyrm.spells_left = 0
        self.assertIsNone(made.spell_spot(wyrm))


if __name__ == "__main__":
    unittest.main()
