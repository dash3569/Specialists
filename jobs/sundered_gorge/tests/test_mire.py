"""The Mire-folk: guests, trade, thieves."""
import random
import unittest
from unittest.mock import patch

import items
import mire_mound
import party
import rules_tables as rules
import wandering
import wilds
from adventure import Adventure
from explore import Explore
from mire_mound import HALL, LANDING, MIRE_MOUND, STORE
from mire_trade import MireTrade
from test_explore import FakeWindow


class Mound(unittest.TestCase):
    def setUp(self):
        random.seed(2)
        self.window, self.game = FakeWindow(), Adventure(party.ready_made())
        self.screen = Explore(self.game, MIRE_MOUND, None, None)
        self.window.show(self.screen)
        self.screen.window = self.window
        with patch.object(rules, "WANDER_UP_TO", 0):
            self.press("up")

    def press(self, *names):
        for name in names:
            self.screen.key(self.window, name)
            self.window.wait()

    def test_they_talk_first_and_then_nobody_fights(self):
        self.assertTrue(self.screen.asking)
        self.press("t")
        cave = self.screen.cave
        self.assertTrue(cave.friends)
        self.assertEqual(cave.room().name, LANDING)
        cave.at, cave.facing = (10, 5), 0
        self.screen.stand()
        self.press("up")
        self.assertEqual((cave.room().name, self.screen.fight), (HALL, None))
        self.assertIs(self.window.screen, self.screen)
        self.press("t")
        self.assertIsInstance(self.window.screen, MireTrade)
        self.assertEqual([one.kind for one in wandering.choices(cave)], ["giant rat"])

    def test_trade(self):
        for hero in self.game.heroes:
            hero["gold"] = 200.0
        before = items.count(self.game.heroes, items.POTION)
        for name in ("guide", "potion", "scroll"):
            self.assertTrue(mire_mound.trade(self.game, name)[0])
        self.assertEqual(items.count(self.game.heroes, items.POTION), before + 1)
        self.assertEqual([one[0] for one in mire_mound.wares(self.game)], ["potion"])
        self.game.place = wilds.MARSH
        self.assertIn(wilds.GORGE, wilds.ways(self.game))
        scroll = next(name for hero in self.game.heroes for name in items.scrolls(hero))
        self.assertEqual(rules.SPELLS[scroll]["level"], 3)
        for hero in self.game.heroes:
            hero["gold"] = 1.0
        self.assertFalse(mire_mound.trade(self.game, "potion")[0])

    def test_stealing_ends_the_friendship(self):
        cave = self.screen.cave
        cave.friends = True
        self.screen.asking = None
        cave.at, cave.facing = (17, 9), 1
        self.screen.stand()
        self.press("up")                                     # walking in takes nothing
        self.assertEqual((cave.room().name, cave.friends, cave.taken), (STORE, True, set()))
        self.press("p")
        self.assertIn(mire_mound.THEFT, self.screen.story[1])
        self.assertEqual((cave.friends, cave.angry), (False, True))


if __name__ == "__main__":
    unittest.main()
