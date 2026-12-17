"""The traitor, the clues, and the ending."""
import random
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

import party
import rules_tables as rules
import saving
import traitor
from adventure import CAGES, Adventure
from character import problems_with
from explore import Explore
from people_screen import Ending, People
from shrine import DROWNED_LEVEL, LANTERN, READING, UPPER_SHRINE
from test_explore import FakeWindow
from thornwatch import Thornwatch


class Story(unittest.TestCase):
    def setUp(self):
        random.seed(8)
        self.game = Adventure(party.ready_made())
        for hero in self.game.heroes:
            hero["gold"] = 100.0
        self.town = Thornwatch(self.game, None)
        self.town.window = self.window = FakeWindow()

    def wrong(self):
        return next(name for name in traitor.NAMES if name != self.game.traitor)

    def test_the_clues_tell_everybody_apart(self):
        for one, other in combinations(traitor.SUSPECTS, 2):
            self.assertNotEqual((one.hand, one.ink, one.cloak), (other.hand, other.ink, other.cloak))
        for one in traitor.SUSPECTS:                         # and what is seen of them agrees
            for word in (one.hand, one.ink + " ink", one.cloak + " cloak"):
                self.assertIn(word, one.words.lower().replace("the right, in", "right, in"), one.name)

    def test_it_differs_from_game_to_game_and_is_saved(self):
        self.assertEqual({Adventure(party.ready_made()).traitor for _ in range(200)}, set(traitor.NAMES))
        for name in traitor.NAMES:
            self.game.traitor = name
            self.assertEqual(saving.from_record(saving.to_record(self.game)).traitor, name)

    def test_every_clue_can_be_found_and_fits(self):
        for name in traitor.NAMES:
            game = Adventure(party.ready_made())
            game.traitor = name
            self.assertEqual(len(traitor.possible(game)), 6)
            screen = Explore(game, UPPER_SHRINE, None, None)
            screen.window = FakeWindow()
            screen.cave.at = next(thing.at for thing in UPPER_SHRINE.things if thing.what == traitor.BOOKS)
            self.assertEqual(screen.cave.room().name, READING)
            screen.look_round(None)
            self.assertIn("clue ink", game.done)
            below = Explore(game, DROWNED_LEVEL, None, None)
            below.window = FakeWindow()
            below.cave.at = next(thing.at for thing in DROWNED_LEVEL.things if thing.what == traitor.DESK)
            below.look_round(None)
            self.assertIn("clue hand", game.done)
            below.cave.beaten.add(CAGES)
            self.assertIn("carter", " ".join(game.master_beaten(below.cave)))
            self.assertEqual(game.master_beaten(below.cave), [])
            self.assertEqual([one.name for one in traitor.possible(game)], [name])

    def test_a_priest_hears_of_somebody_innocent(self):
        self.assertIsNone(traitor.confide(self.game))        # nobody is suspected yet
        self.game.done.add("clue ink")
        words = traitor.confide(self.game)
        cleared = next(flag for flag in self.game.done if flag.startswith("cleared"))
        self.assertIn(cleared.split()[1], words)
        self.assertNotIn(self.game.traitor, cleared)
        self.assertIsNone(traitor.confide(self.game))

    def test_the_captain_wants_proof(self):
        self.assertIn("in writing", traitor.accuse(self.game, self.game.traitor)[1])
        self.assertNotIn("exposed", self.game.done)

    def test_the_wrong_one(self):
        self.game.done.add("letters")
        wrong = self.wrong()
        self.assertEqual(traitor.accuse(self.game, wrong)[0], "The wrong one")
        self.assertEqual(sum(hero["gold"] for hero in self.game.heroes), 400 - rules.WRONG_FINE)
        self.assertIn("one day", traitor.accuse(self.game, self.game.traitor)[1])
        self.game.day += 1
        self.assertEqual(traitor.accuse(self.game, self.game.traitor)[0], "The traitor")

    def test_a_thief_in_the_night(self):
        with patch.object(rules, "roll", return_value=1):
            self.assertEqual(traitor.search_room(self.game, self.wrong())[0], "Nothing")
            self.assertEqual(traitor.search_room(self.game, self.game.traitor)[0], "Not twice a day")
            self.game.day += 1
            self.assertEqual(traitor.search_room(self.game, self.game.traitor)[0], "Found!")
        self.assertEqual(traitor.accuse(self.game, self.game.traitor)[0], "The traitor")
        self.game.day += 1
        with patch.object(rules, "roll", return_value=100):
            self.assertEqual(traitor.search_room(self.game, self.wrong())[0], "Caught!")

    def test_the_ending_in_either_order(self):
        for last in ("keeper", "traitor"):
            game = Adventure(party.ready_made())
            town = Thornwatch(game, None)
            town.window = window = FakeWindow()
            cave = game.enter(DROWNED_LEVEL)
            gold = [hero["gold"] for hero in game.heroes]
            with tempfile.TemporaryDirectory() as folder, patch.dict(saving.PLACE, {"party": Path(folder)}):
                if last == "traitor":
                    cave.beaten.add(LANTERN)
                    game.master_beaten(cave)
                    game.pick_up(cave, LANTERN)
                    town.come_home()
                    self.assertIs(window.screen, town)
                    people = People(game, town)
                    window.show(people)
                    people.window = window
                    people.who = game.traitor
                    people.accuse()
                    people.back()
                else:
                    game.done.add("proof")
                    traitor.accuse(game, game.traitor)
                    self.assertFalse(traitor.finished(game))
                    cave.beaten.add(LANTERN)
                    game.master_beaten(cave)
                    town.come_home()
                ending = window.screen
                self.assertIsInstance(ending, Ending)
                ending.window = window
                ending.go_on()
                self.assertIs(window.screen, town)
                self.assertEqual(len(list(Path(folder).glob("*.json"))), 4)
            for hero, before in zip(game.heroes, gold):
                self.assertEqual(hero["adventures_finished"], [traitor.TITLE])
                self.assertGreaterEqual(hero["gold"], before + rules.HERO_REWARD)
                self.assertFalse(problems_with(hero.record))
            town.come_home()
            self.assertIs(window.screen, town)               # only once


if __name__ == "__main__":
    unittest.main()
