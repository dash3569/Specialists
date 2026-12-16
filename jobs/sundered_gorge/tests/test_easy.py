"""Easy or Normal: chosen with the party, and felt in every fight."""
import random
import unittest
from unittest.mock import patch

import adventure
import party
import rules_tables as rules
import wandering
from battle import Battle
from grenn_caves import GRENN_CAVES
from party_screens import LookOver
from test_explore import FakeWindow
from warrens import WARRENS


def start(easy):
    """The adventure that comes out of the party screen."""
    window, screen = FakeWindow(), LookOver(None, party.ready_made(), None)
    screen.window = window
    if easy:
        next(b for b in screen.buttons() if b.name == "easy").action()
    chosen = {b.name for b in screen.buttons() if b.chosen}
    screen.go()
    return window.screen.adventure, chosen


class Easy(unittest.TestCase):
    def setUp(self):
        random.seed(6)

    def test_normal_unless_chosen(self):
        for easy, button in ((False, "normal"), (True, "easy")):
            game, chosen = start(easy)
            self.assertEqual((game.easy, chosen), (easy, {button}))

    def test_every_kind_of_fight(self):
        for easy in (False, True):
            game, _ = start(easy)
            cave = game.enter(WARRENS)
            battle = Battle.in_room(cave, "the lookout", (12, 16), game.heroes)
            cave.at = (10, 12)
            with patch.object(wandering, "choices", return_value=[WARRENS.wandering[1]]):
                band = wandering.turn_up(cave)
            wanderers = wandering.fight(cave, band, game.heroes)
            for piece in battle.monsters + wanderers.monsters:
                self.assertEqual(piece.body.to_hit, rules.EASY_TO_HIT if easy else 0)

    def test_help_that_comes_later_is_weaker_too(self):
        hall = "the captain's hall"
        for easy, health in ((False, 8), (True, 6)):
            cave = start(easy)[0].enter(GRENN_CAVES)
            cave.survivors[hall] = {0: (3, 8)}
            with patch.object(adventure.rules, "monster_hit_points", return_value=8):
                cave.raise_alarm()
            self.assertEqual(cave.survivors[hall], {0: (3, 8), 3: (health, health), 4: (health, health)})


if __name__ == "__main__":
    unittest.main()
