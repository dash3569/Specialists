"""Picking locks, and searching for secret doors."""
import unittest
from unittest.mock import patch

import party
import rules_tables as rules
import wandering
from adventure import Adventure
from explore import Explore
from test_explore import FakeWindow
from warrens import WARRENS


class Thief(unittest.TestCase):
    def setUp(self):
        self.window, self.game = FakeWindow(), Adventure(party.ready_made())
        self.screen = Explore(self.game, WARRENS, None, None)
        self.cave = self.screen.cave
        self.cave.beaten.update(WARRENS.rooms)
        self.window.show(self.screen)
        self.thief = next(hero for hero in self.game.heroes if hero["class"] == "thief")

    def press(self, name, roll, heard=False):
        with patch.object(rules, "roll", lambda dice: roll), patch.object(wandering, "noise", lambda cave: heard):
            self.screen.key(self.window, name)
            self.window.wait()

    def stand(self, at, facing):
        self.cave.at, self.cave.facing = at, facing
        self.screen.stand()

    def test_the_junk_store_can_be_opened(self):
        self.stand((21, 12), 2)
        chance = self.thief.thief_skill("open locks")
        self.press("p", chance + 1, True)
        self.assertTrue(self.cave.locked_ahead())
        self.assertIn("coming this way", self.screen.story[1])
        self.press("p", chance)
        self.assertFalse(self.cave.locked_ahead())
        self.assertEqual(self.cave.step(), "moved")

    def test_only_a_thief_on_their_feet_can(self):
        self.stand((21, 12), 2)
        self.thief["hit_points"] = 0
        self.press("p", 1)
        self.assertTrue(self.cave.locked_ahead())

    def test_secret_doors(self):
        for at, door, way in (((5, 15), (2, 15), "west"), ((1, 4), (2, 4), "east"), ((8, 2), (9, 2), "east")):
            self.stand(at, 0)
            self.press("s", 6)
            self.assertNotIn(door, self.cave.opened)
            self.press("s", 3)
            self.assertIn(door, self.cave.opened)
            self.assertIn(f"{way} wall", self.screen.story[1])
            self.assertEqual(self.cave.looks_like(*door), "doorway")

    def test_finding_nothing_gives_nothing_away(self):
        self.stand((5, 15), 0)                       # there is a door here, but the roll is too high
        self.press("s", 6)
        missed = self.screen.story
        self.cave.opened.add((2, 15))
        self.press("s", 6)
        self.assertEqual(self.screen.story, missed)

    def test_every_treasure_can_be_reached_now(self):
        self.cave.opened.update(WARRENS.squares("JLS"))
        seen = WARRENS.reach(shut="")
        self.assertTrue(all(find.where in seen for find in WARRENS.finds if not isinstance(find.where, str)))

    def test_elves_and_thieves_search_best(self):
        self.assertEqual([rules.search_up_to(*who) for who in (("fighter", "human"), ("fighter", "elf"), ("thief", "elf"))], [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
