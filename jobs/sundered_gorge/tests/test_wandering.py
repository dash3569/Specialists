"""Wandering monsters, and forcing jammed doors."""
import random
import unittest
from unittest.mock import patch

import party
import rules_tables as rules
import wandering
from adventure import Adventure
from explore import Explore
from fight_screen import FightScreen
from level import DOOR, DOORS, JAMMED, LOCKED, SECRET
from test_explore import FakeWindow
from warrens import WARRENS

GNAWERS, RATS = WARRENS.wandering


class Rules(unittest.TestCase):
    def test_doors(self):
        self.assertEqual([rules.force_door_up_to(s) for s in (3, 7, 8, 15, 16, 18, 19)], [1, 1, 2, 2, 3, 3, 5])
        self.assertEqual([rules.force_door_up_to(18, n) for n in (1, 50, 51, 99, 100)], [3, 3, 4, 4, 5])

    def test_talking(self):
        self.assertEqual([rules.talk_chance(c) for c in (3, 10, 18)], [15, 40, 75])


class Wandering(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.game = Adventure(party.ready_made())
        self.cave = self.game.enter(WARRENS)
        self.cave.at = (10, 12)

    def band(self, wander=GNAWERS):
        with patch.object(wandering, "choices", return_value=[wander]):
            return wandering.turn_up(self.cave)

    def test_every_third_turn(self):
        with patch.object(wandering, "rolls_one", return_value=True):
            came = [n for n in range(1, 91) if wandering.step_taken(self.cave)]
        self.assertEqual(came, [30, 60, 90])
        with patch.object(wandering, "rolls_one", return_value=False):
            self.assertFalse(any(wandering.step_taken(self.cave) for _ in range(90)))

    def test_noise_brings_them_with_the_next_step(self):
        with patch.object(wandering, "rolls_one", return_value=True):
            self.assertTrue(wandering.noise(self.cave))
        self.assertTrue(wandering.step_taken(self.cave))
        self.assertIsNone(wandering.step_taken(self.cave))

    def test_about_one_roll_in_six(self):
        hits = sum(wandering.rolls_one() for _ in range(6000))
        self.assertTrue(850 < hits < 1150, hits)

    def test_gnawers_come_out_of_the_den_and_rats_do_not(self):
        for _ in range(60):
            band = self.band()
            numbers = [number for number, _ in band.members]
            self.assertTrue(2 <= len(set(numbers)) == len(numbers) <= 4 and set(numbers) <= set(range(8)))
        self.assertEqual({number for number, _ in self.band(RATS).members}, {None})
        self.cave.beaten.add("the big den")
        self.assertEqual(wandering.choices(self.cave), [RATS])

    def end(self, band, winner, beaten=0, fled=0):
        made = wandering.fight(self.cave, band, self.game.heroes)
        people = made.monsters
        made.beaten, made.fled, made.monsters = people[:beaten], people[beaten:beaten + fled], people[beaten + fled:]
        made.winner = winner
        return made, self.game.after_wandering(self.cave, band, made)

    def test_beating_them_thins_the_den_until_the_party_goes_home(self):
        band = self.band()
        count = len(band.members)
        made, words = self.end(band, "heroes", count)
        self.assertEqual(len(wandering.at_home(self.cave, GNAWERS)), 8 - count)
        self.assertEqual(len(words), 2)
        self.assertTrue(1 <= self.game.loot <= 4)
        self.game.back_to_town()
        self.assertEqual(len(wandering.at_home(self.cave, GNAWERS)), 8)

    def test_the_wounded_go_back_wounded(self):
        band = self.band()
        made = wandering.fight(self.cave, band, self.game.heroes)
        one = made.monsters[0]
        one.body.set_health(1, 6)
        made.winner = "fled"
        self.game.after_wandering(self.cave, band, made)
        self.assertEqual(self.cave.survivors["the big den"][one.number], (1, 6))
        self.assertEqual(len(self.cave.survivors["the big den"]), 8)
        self.assertEqual(self.cave.at, band.back)
        with patch.object(wandering.random, "sample", return_value=[one.number]):
            again = self.band()
        self.assertEqual(wandering.fight(self.cave, again, self.game.heroes).monsters[0].body.hp, 1)

    def test_the_last_of_them_empties_the_den_and_its_treasure_can_be_had(self):
        self.cave.survivors["the big den"] = {3: (2, 5)}
        self.end(self.band(), "heroes", 1)
        self.assertIn("the big den", self.cave.beaten)
        self.assertEqual(wandering.choices(self.cave), [RATS])
        screen, had = Explore(self.game, WARRENS, None, None), self.game.loot
        screen.window, screen.cave.at = FakeWindow(), (12, 10)
        screen.look_round(None)
        self.assertGreater(self.game.loot, had)

    def test_a_fight_can_start_anywhere(self):
        """Every square, with the doors shut and with them open, and with all rooms beaten."""
        places = 0
        for opened in (DOOR, DOORS):
            for beaten in (set(), set(WARRENS.rooms)):
                self.cave.opened, self.cave.beaten = set(WARRENS.squares(opened)) if beaten else set(), beaten
                for self.cave.at in sorted(WARRENS.reach(shut="" if opened == DOORS else JAMMED + LOCKED + SECRET)):
                    band = self.band(RATS)
                    if not band:
                        continue
                    places += 1
                    homes = {group.room for group in WARRENS.groups} - beaten
                    self.assertFalse([s for s in band.squares if (r := WARRENS.room_at(*s)) and r.name in homes])
                    self.assertTrue(3 <= len(band.way) <= 4)
                    made = wandering.fight(self.cave, band, self.game.heroes)
                    self.assertEqual((len(made.heroes), len(made.monsters)), (4, len(band.members)))
                    self.assertEqual(len({p.at for p in made.heroes + made.monsters}), 4 + len(band.members))
                    self.assertTrue({p.at for p in made.heroes + made.monsters} <= made.squares)
                    self.assertGreaterEqual(min(max(abs(h.at[0] - m.at[0]), abs(h.at[1] - m.at[1]))
                                                for h in made.heroes for m in made.monsters), 3)
                    self.assertTrue(made.out <= made.squares and set(made.exits) <= made.squares)
                    self.assertFalse(made.out & set(made.exits))
                    reach = made.away_from([made.heroes[0].at])
                    self.assertEqual(set(reach), made.squares)               # nobody is cut off
        self.assertGreater(places, 150)

    def test_the_strongest_on_their_feet_forces_the_door(self):
        bram = self.game.heroes[0]
        self.cave.at, self.cave.facing = (20, 7), 0
        self.assertTrue(self.cave.jammed_ahead())
        with patch.object(rules, "roll", return_value=6):
            hero, rolled, needs, heard = self.game.force_door(self.cave)
        self.assertEqual((hero, rolled, heard), (bram, 6, False))
        self.assertTrue(self.cave.jammed_ahead())
        bram["hit_points"] = 0
        with patch.object(rules, "roll", return_value=1):
            hero, rolled, needs, heard = self.game.force_door(self.cave)
        self.assertIsNot(hero, bram)
        self.assertTrue(heard)
        self.assertFalse(self.cave.jammed_ahead())
        self.assertEqual(self.cave.step(), "moved")


class OnScreen(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.window, self.home = FakeWindow(), []
        self.game = Adventure(party.ready_made())
        self.screen = Explore(self.game, WARRENS, self.home.append, "the title")
        self.window.show(self.screen)
        self.cave = self.screen.cave
        self.cave.at, self.cave.facing, self.cave.heard = (10, 12), 1, True
        self.screen.stand()
        with patch.object(wandering, "choices", return_value=[GNAWERS]):
            self.press("up")

    def press(self, *names):
        for name in names:
            self.window.screen.key(self.window, name)
            self.window.wait()

    def test_they_block_the_way_until_something_is_chosen(self):
        self.assertTrue(self.screen.band)
        self.assertGreater(len(self.screen.figures), len(wandering.residents(WARRENS, "the big den")))
        at, facing = self.cave.at, self.cave.facing
        self.press("up", "left")
        self.assertEqual((self.cave.at, self.cave.facing), (at, facing))

    def test_hiding_and_talking(self):
        for key in "ht":
            self.setUp()
            people = len(self.screen.figures)
            with patch.object(rules, "percent", return_value=True):
                self.press(key)
            self.assertIsNone(self.screen.band)
            self.assertLess(len(self.screen.figures), people)
            self.assertEqual((self.window.screen, self.game.heroes[0]["experience"]), (self.screen, 0))
            self.setUp()
            with patch.object(rules, "percent", return_value=False):
                self.press(key)
            self.assertIsInstance(self.window.screen, FightScreen)

    def test_rats_do_not_talk(self):
        self.screen.band.wander = RATS
        self.press("t")
        self.assertTrue(self.screen.band)

    def test_fighting_to_the_end(self):
        for hero in self.game.heroes:
            hero["hit_points"] = 500
        self.press("f", "space")
        fight = self.window.screen
        for _ in range(3000):
            if fight.battle.turn == "over":
                break
            hero = fight.battle.active
            hero.last = hero.last or ("attack", fight.battle.monsters[0])
            self.press("space")
        self.press("space")
        self.assertIs(self.window.screen, self.screen)
        self.assertIn("won", self.screen.story[1])
        self.assertGreater(self.game.heroes[0]["experience"], 0)

    def test_forcing_from_the_screen(self):
        self.screen.let_go("", "")
        self.cave.at, self.cave.facing = (20, 7), 0
        self.screen.stand()
        with patch.object(rules, "roll", return_value=6):
            self.press("up", "f")
        self.assertIn("Rolled 6", self.screen.story[1])
        with patch.object(rules, "roll", return_value=2):
            self.press("f")
        self.assertEqual(self.screen.story[0], "The door gives way")
        self.press("f")                                          # nothing more to force


if __name__ == "__main__":
    unittest.main()
