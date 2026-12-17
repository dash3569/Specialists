"""Tricking the Grenn and the Tusks into a war."""
import random
import unittest
from unittest.mock import patch

import feud
import party
import rules_tables as rules
from adventure import Adventure
from battle import Battle
from creatures import inhabitants, residents
from explore import Explore
from fight_screen import FightScreen
from grenn_caves import GRENN_CAVES
from test_explore import FakeWindow
from tusk_hall import TUSK_HALL


class Feud(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.game, self.window = Adventure(party.ready_made()), FakeWindow()

    def at_the_ledge(self, rolled):
        self.screen = Explore(self.game, GRENN_CAVES, None, None)
        self.window.show(self.screen)
        for name in ("up", "up", "up"):
            self.screen.key(self.window, name)
            self.window.wait()
        self.assertTrue(self.screen.asking)
        with patch.object(rules, "roll", lambda dice: rolled if dice == "1d100" else 3):
            self.screen.key(self.window, "l")

    def test_a_lie_they_believe(self):
        self.at_the_ledge(1)
        self.assertEqual((self.game.feud, self.screen.asking, self.screen.cave.at), ("coming", None, (14, 15)))
        self.assertIs(self.window.screen, self.screen)

    def test_a_lie_they_see_through_means_a_fight(self):
        self.at_the_ledge(99)
        self.assertIsNone(self.game.feud)
        self.assertTrue(self.screen.cave.angry)
        self.assertIsInstance(self.window.screen, FightScreen)

    def test_they_trust_a_party_they_have_paid(self):
        before = feud.lie_chance(self.game)
        self.game.grenn_paid = True
        self.assertEqual(feud.lie_chance(self.game), min(95, before + rules.FEUD_TRUST))

    def test_the_arrows_are_found_and_left_with_the_boar(self):
        grenn = self.game.enter(GRENN_CAVES)
        words = self.game.pick_up(grenn, "the bow-maker's cave")
        self.assertTrue(self.game.arrows and feud.FOUND in words)
        screen = Explore(self.game, TUSK_HALL, None, None)
        self.window.show(screen)
        screen.cave.at = (20, 12)
        screen.key(self.window, "l")
        self.assertIsNone(self.game.feud)                    # the boar is still alive
        screen.cave.beaten.add(feud.PEN)
        screen.key(self.window, "l")
        self.assertEqual((self.game.feud, self.game.arrows), ("coming", False))

    def test_the_war_thins_both_clans_for_good(self):
        self.game.feud = "coming"
        before = self.game.heroes[0]["experience"]
        self.game.back_to_town()
        self.assertEqual(self.game.feud, "over")
        self.assertGreater(self.game.heroes[0]["experience"], before)
        self.assertTrue(any("drums" in line for line in self.game.news))
        for level, room, left in ((GRENN_CAVES, "the sleeping cave", 2), (GRENN_CAVES, "the captain's hall", 1),
                                  (TUSK_HALL, "the feasting hall", 2), (TUSK_HALL, "the sleeping pit", 1), (TUSK_HALL, "the warlord's seat", 2)):
            cave = self.game.caves[level.name]
            here = cave.present(room)
            self.assertEqual(len(here), left, room)
            self.assertEqual(len(Battle.in_room(cave, room, next(iter(self.door(level, room))), self.game.heroes).monsters), left)
            kinds = [residents(level, room)[n][0] for n in here]
            for leader in feud.LEADERS:
                self.assertEqual(leader in kinds, any(g.room == room and g.kind == leader for g in level.groups))
            figures = inhabitants(level, cave.beaten, cave.survivors, cave.away | cave.lost)
            self.assertEqual(len(figures), sum(len(cave.present(name)) for name in level.rooms))
        self.game.back_to_town()
        self.assertFalse(any("drums" in line for line in self.game.news))      # only once
        self.assertEqual(len(self.game.caves[TUSK_HALL.name].present("the feasting hall")), 2)

    def door(self, level, room):
        left, top, right, bottom = level.rooms[room].corners
        inside = {(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)}
        return [(x + dx, y + dy) for x, y in inside for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))
                if (x + dx, y + dy) not in inside and level.tile(x + dx, y + dy) in ".DE"]

    def test_the_alarm_still_brings_the_captains_guards(self):
        self.game.feud = "coming"
        self.game.back_to_town()
        cave = self.game.caves[GRENN_CAVES.name]
        cave.raise_alarm()
        self.assertEqual(len(cave.present("the captain's hall")), 3)

    def test_no_war_when_one_clan_is_beaten(self):
        self.game.arrows = True
        self.game.broken.add(GRENN_CAVES.name)
        cave = self.game.enter(TUSK_HALL)
        cave.beaten.add(feud.PEN)
        cave.at = (20, 12)
        self.assertFalse(feud.can_plant(self.game, cave))


if __name__ == "__main__":
    unittest.main()
