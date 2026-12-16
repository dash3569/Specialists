"""Combat without a window or save files."""
import unittest
from unittest.mock import patch

import fight
import rules_tables as rules
from party import ready_made


class Combat(unittest.TestCase):
    def setUp(self):
        self.bram, self.dorra, self.ilyen, self.pip = map(fight.Hero, ready_made())
        self.foe = fight.Monster("gnawer")

    def roll_strike(self, attacker, target, die, damage=3, **options):
        with patch.object(rules, "roll", side_effect=[die, damage]) as roll:
            result = fight.strike(attacker, target, **options)
            self.assertEqual(roll.call_count, 2 if result.hit else 1)
            return result

    def test_surprise_and_order(self):
        with patch.object(rules, "roll", side_effect=[2, 2, 6, 1, 1, 3, 4, 4, 5, 1]):
            self.assertEqual(fight.surprise(), (2, True))
            self.assertEqual(fight.surprise(1), (2, False))
            self.assertEqual(fight.initiative(True), (6, 1, [("monsters",)]))
            self.assertEqual(fight.initiative()[2], [("monsters",), ("heroes",)])
            self.assertEqual(fight.initiative(True, True)[2], [])
            self.assertEqual(fight.initiative()[2], [("heroes",), ("monsters",)])

    def test_tied_round_both_fall(self):
        with patch.object(rules, "roll", return_value=3):
            self.assertEqual(fight.initiative()[2], [("heroes", "monsters")])
        self.bram.character["hit_points"] = self.foe.hp = 1
        blows = [self.roll_strike(a, b, 20) for a, b in [(self.bram, self.foe), (self.foe, self.bram)]]
        self.assertTrue(self.foe.standing)
        fight.apply_phase(blows)
        self.assertFalse(self.foe.standing)
        self.assertTrue(self.bram.bleeding)
        with self.assertRaises(ValueError):
            fight.strike(self.bram, fight.Monster("giant rat"))

    def test_exact_hit_and_miss(self):
        miss = self.roll_strike(self.bram, self.foe, 11)
        hit = self.roll_strike(self.bram, self.foe, 12)
        self.assertEqual((miss.damage, hit.needed, hit.damage), (0, 13, 4))
        self.assertEqual(self.roll_strike(self.foe, self.bram, 16).damage, 0)
        rear = self.roll_strike(self.foe, self.bram, 14, rear=True)
        self.assertEqual((rear.needed, rear.bonus, rear.damage), (16, 2, 3))

    def test_easy_monsters_are_weaker(self):
        with patch.object(rules, "roll", return_value=8):
            easy, usual = fight.Monster("gnawer guard", True), fight.Monster("gnawer guard")
        self.assertEqual((easy.hp, easy.max_hp, usual.hp), (6, 6, 8))
        with patch.object(rules, "roll", return_value=1):
            self.assertEqual(fight.Monster("giant rat", True).hp, 1)
        self.assertEqual(self.roll_strike(usual, self.bram, 20).bonus, 0)
        self.assertEqual(self.roll_strike(easy, self.bram, 20).bonus, rules.EASY_TO_HIT)

    def test_backstab_only_from_behind_and_only_dice_multiplied(self):
        self.pip.character.give_weapon("short sword", in_hand=True, magic=1)
        for options in ({"busy": True}, {"unaware": True}):
            hit = self.roll_strike(self.pip, self.foe, 9, rear=True, **options)
            self.assertEqual((hit.bonus, hit.damage), (5, 7))
        for options in ({"busy": True}, {"rear": True}):
            self.assertEqual(self.roll_strike(self.pip, self.foe, 20, **options).damage, 4)

    def test_sling_uses_dex_and_race_and_range(self):
        self.pip.character.give_weapon("sling", in_hand=True)
        near = self.roll_strike(self.pip, self.foe, 9, distance_ft=35)
        far = self.roll_strike(self.pip, self.foe, 9, distance_ft=36)
        self.assertEqual((near.bonus, near.damage, far.bonus, far.damage), (5, 3, 3, 0))

    def test_monsters_and_extra_attacks(self):
        self.bram.character["level"] = 3
        for name, count in [("giant rat", 3), ("gnawer", 3), ("gnawer guard", 1), ("gnawer chief", 1)]:
            foe = fight.Monster(name)
            self.assertGreater(foe.hp, 0)
            self.assertEqual(foe.xp, rules.monster_xp(foe.kind.hd, foe.kind.plus, foe.hp))
            self.assertEqual(fight.attacks_per_round(self.bram, foe), count)
            self.assertEqual(fight.attacks_per_round(self.dorra, foe), 1)

    def test_tending_stops_bleeding_but_another_wound_kills(self):
        hero = self.pip
        hero.wound(hero.character["hit_points"])
        self.assertTrue(hero.unconscious)
        self.assertFalse(self.bram.tend(hero, adjacent=False))
        hero.bleed()
        self.assertTrue(self.bram.tend(hero, adjacent=True))
        hero.bleed()
        self.assertEqual(hero.character["hit_points"], -1)
        hero.wound(1)
        self.assertEqual(hero.character["condition"], "dead")
        self.assertFalse(self.bram.tend(hero, adjacent=True))

    def test_death_by_bleeding_or_one_heavy_blow(self):
        self.bram.wound(self.bram.character["hit_points"] + 9)
        self.assertTrue(self.bram.unconscious)
        self.bram.bleed()
        self.dorra.wound(self.dorra.character["hit_points"] + 10)
        for hero in (self.bram, self.dorra):
            self.assertEqual(hero.character["condition"], "dead")
            self.assertFalse(hero.bleeding)

    def test_blow_lands_before_the_next_swing(self):
        self.bram.character["level"] = 3
        self.foe.hp = 1
        fight.apply_phase([self.roll_strike(self.bram, self.foe, 20)])
        self.assertFalse(self.foe.standing)
        with self.assertRaises(ValueError):
            fight.strike(self.bram, self.foe)

    def test_bandaged_hero_does_not_bleed_in_the_next_fight(self):
        self.pip.wound(self.pip.character["hit_points"] + 2)
        self.assertTrue(self.bram.tend(self.pip, adjacent=True))
        again = fight.Hero(self.pip.character)
        again.bleed()
        self.assertEqual(again.character["hit_points"], -2)
        again.wound(1)
        self.assertEqual(again.character["condition"], "dead")

    def test_weak_hit_still_hurts(self):
        self.ilyen.character["abilities"]["STR"] = 5
        self.assertEqual(self.roll_strike(self.ilyen, self.foe, 20, damage=1).damage, 1)
        self.assertEqual(self.roll_strike(self.ilyen, self.foe, 1).damage, 0)
