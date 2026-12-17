"""The clans hear about each other, and what each class can do with ears, fingers, faith and old letters."""
import random
import unittest
from unittest.mock import patch

import clans
import party
import rules_tables as rules
import saving
import talents
import traitor
from adventure import OVER, RUMOURS, Adventure
from explore import Explore
from fight_screen import FightScreen
from grenn_caves import GRENN_CAVES
from lairs import LAIRS
from shrine import CRYPTS, DROWNED_LEVEL, UPPER_SHRINE
from test_explore import FakeWindow
from treasure import treasures
from tusk_hall import TUSK_HALL
from warrens import WARRENS

NO_WANDERERS = patch.object(rules, "WANDER_UP_TO", 0)


def explore(game, level, at, facing):
    screen, window = Explore(game, level, None, None), FakeWindow()
    window.show(screen)
    screen.window = window
    screen.cave.at, screen.cave.facing = at, facing
    screen.stand()
    return screen


class Clans(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.game = Adventure(party.ready_made())

    def test_nothing_happens_before_a_lair_falls(self):
        self.game.back_to_town()
        self.assertFalse(self.game.news)

    def test_the_first_fall_brings_guards_and_moves_the_treasure(self):
        grenn, tusks = self.game.cave_of(GRENN_CAVES), self.game.cave_of(TUSK_HALL)
        before = len(grenn.present("the captain's hall")), len(tusks.present("the warlord's seat"))
        self.game.broken.add(clans.WARRENS)
        self.game.back_to_town()
        self.assertEqual((len(grenn.present("the captain's hall")), len(tusks.present("the warlord's seat"))), (before[0] + 2, before[1] + 1))
        self.assertEqual(self.game.pick_up(grenn, clans.STRONGROOM), [])
        self.assertIn(clans.MOVED_AT, [(x, y) for x, y, _, _ in treasures(GRENN_CAVES, (), grenn.moved)])
        self.assertTrue(any("takings" in line for line in self.game.pick_up(grenn, clans.MOVED_TO)))
        self.game.back_to_town()
        self.assertFalse(any("Word has gone" in line for line in self.game.news))
        again = saving.from_record(saving.to_record(self.game))
        self.assertEqual(again.caves[clans.GRENN].moved, grenn.moved)

    def test_the_hostage(self):
        self.game.broken.update((clans.WARRENS, clans.GRENN))
        self.game.back_to_town()
        self.game.back_to_town()
        self.assertTrue(any("miller" in line for line in self.game.news))
        cave = self.game.cave_of(TUSK_HALL)
        self.assertFalse(any("miller" in line for line in self.game.master_beaten(cave)))
        cave.beaten.add(TUSK_HALL.master.room)
        self.assertTrue(any("miller" in line for line in self.game.master_beaten(cave)))
        self.assertEqual(self.game.loot, rules.MILLER_PAYS)

    def test_the_truce(self):
        self.game.broken.update((clans.WARRENS, clans.TUSKS))
        cave = self.game.cave_of(GRENN_CAVES)
        cave.angry = True
        screen = explore(self.game, GRENN_CAVES, (14, 15), 0)
        self.assertTrue(screen.will_talk("the ledge"))
        before = [hero["experience"] for hero in self.game.heroes]
        with NO_WANDERERS:
            for name in ("up", "t"):
                screen.key(screen.window, name)
                screen.window.wait()
        self.assertIn(clans.GRENN, self.game.broken)
        self.assertTrue(cave.friends and all(hero["experience"] > old for hero, old in zip(self.game.heroes, before)))
        cave.at = (17, 3)
        screen.walk("up")
        screen.window.wait()
        self.assertEqual(cave.taken, set())                  # guests don't pick things up by walking over them
        self.assertEqual(self.game.master_beaten(cave), [])  # and the reward comes only once


class Rumours(unittest.TestCase):
    def test_old_news_is_not_told(self):
        for number, over in OVER.items():
            self.assertLess(number, len(RUMOURS))
            for one in over:
                self.assertTrue(one[0].islower() or one in [level.name for level, _ in LAIRS] + [DROWNED_LEVEL.name], one)
        game = Adventure(party.ready_made())
        game.broken.update(level.name for level, _ in LAIRS)
        game.done.update(("gang", "grave", "exposed", "heroes", "back gate"))
        for _ in range(60):
            game.rumour()
            self.assertNotIn(game.heard[-1], [n for n in OVER if OVER[n] & (game.broken | game.done)])
            game.day += 1

    def test_a_priest_is_told_the_truth(self):
        game = Adventure(party.ready_made())
        for game.day in range(2, 40, 2):
            game.rumour()
            self.assertEqual("true" in game.whispered(), RUMOURS[game.heard[-1]][0])
        game.heroes = [hero for hero in game.heroes if hero["class"] != "cleric"]
        self.assertIsNone(game.whispered())


class Talents(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.game = Adventure(party.ready_made())

    def test_listening(self):
        screen = explore(self.game, UPPER_SHRINE, (13, 11), 0)
        self.assertFalse(talents.door_ahead(screen.cave))
        screen.cave.at, screen.cave.facing = (8, 10), 0
        screen.cave.at, screen.cave.facing = (8, 9), 3
        self.assertEqual((talents.door_ahead(screen.cave), talents.behind(screen.cave)), (True, "the bone chapel"))
        with patch.object(rules, "roll", return_value=1), NO_WANDERERS:
            self.assertIn("breathes", talents.listen(screen.cave, self.game.heroes)[3])
            before = screen.cave.steps
            screen.key(screen.window, "h")
            self.assertIn("breathes", screen.story[1])
            self.assertEqual(screen.cave.steps, before + rules.LISTEN_STEPS)
            screen.cave.beaten.add("the bone chapel")
            self.assertIn("empty", talents.listen(screen.cave, self.game.heroes)[3])
        with patch.object(rules, "roll", return_value=100):
            self.assertIn("own heart", talents.listen(screen.cave, self.game.heroes)[3])

    def test_keys_from_a_sleeping_guard(self):
        locked = WARRENS.squares("L")
        self.assertTrue(locked)
        screen = explore(self.game, WARRENS, (13, 15), 0)
        cave = screen.cave
        with patch.object(cave, "lived_in", lambda: ("the lookout", [(13, 14)])):
            self.assertIsNone(talents.pocket_room(cave))
            cave.scouted.add("the lookout")
            with patch.object(rules, "roll", return_value=1):
                screen.key(screen.window, "k")
            self.assertTrue(cave.key)
            self.assertIsNone(talents.pocket_room(cave))     # once for each room
        (x, y), = locked[:1]
        way = next(n for n, (dx, dy) in enumerate(talents.WAYS) if WARRENS.tile(x - dx, y - dy) not in "#")
        dx, dy = talents.WAYS[way]
        cave.at, cave.facing = (x - dx, y - dy), way
        screen.key(screen.window, "p")
        self.assertIn((x, y), cave.opened)

    def test_a_clumsy_hand_means_a_fight(self):
        screen = explore(self.game, WARRENS, (13, 15), 0)
        screen.cave.scouted.add("the lookout")
        with patch.object(screen.cave, "lived_in", lambda: ("the lookout", [(13, 14)])), patch.object(talents.rules, "roll", lambda dice: 100):
            hero, _, _, words = talents.pick_pocket(self.game, screen.cave)
            self.assertIsNone(words)
            screen.cave.scouted.add("the lookout")
        with patch.object(screen.cave, "lived_in", lambda: ("the lookout", [(13, 14)])), \
                patch.object(talents, "pick_pocket", lambda *a: (hero, 100, 50, None)):
            screen.key(screen.window, "k")
        self.assertIsInstance(screen.window.screen, FightScreen)
        self.assertIs(screen.window.screen.battle.alone.body.character, hero)

    def test_a_cleric_feels_it_once(self):
        screen = explore(self.game, UPPER_SHRINE, (13, 13), 0)
        self.assertIn("wicked to the north", talents.sense(screen.cave, self.game.heroes))
        self.assertIsNone(talents.sense(screen.cave, [hero for hero in self.game.heroes if hero["class"] != "cleric"]))
        screen.cave.visited.add("the porch")
        self.assertIsNone(talents.sense(screen.cave, self.game.heroes))

    def test_old_writing(self):
        for level in (UPPER_SHRINE, CRYPTS, DROWNED_LEVEL):
            thing = next(thing for thing in level.things if thing.what in talents.WRITING)
            cave = self.game.enter(level)
            self.assertIn("magic-user could", talents.read(cave, [], thing.what))
            self.assertEqual(cave.opened, set())
            self.assertIn("aloud", talents.read(cave, self.game.heroes, thing.what))
            door = talents.WRITING[thing.what][1]
            if door:
                self.assertEqual((level.tile(*door), cave.opened), ("S", {door}))

    def test_pockets_at_the_inn(self):
        self.game.done.add("clue ink")
        with patch.object(rules, "roll", return_value=1):
            self.assertEqual(traitor.pick_pocket(self.game, self.game.traitor)[0], "A note")
            self.assertEqual(len(traitor.known(self.game)), 2)
            self.assertNotIn("proof", self.game.done)
            self.assertEqual(traitor.pick_pocket(self.game, self.game.traitor)[0], "Not twice a day")


if __name__ == "__main__":
    unittest.main()
