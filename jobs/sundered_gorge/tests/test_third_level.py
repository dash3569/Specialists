"""The third-level spells."""
import random
import unittest
from unittest.mock import patch

import rules_tables as rules
import spells
from test_battle import Magic, piece_of

RAT, GRENN = ("giant rat", "rat", 4, 1), ("grenn raider", "raider", 4, 1)


class ThirdLevel(Magic):
    def setUp(self):
        random.seed(2)

    def caster(self, made, name, spell, level=5):
        piece = self.ready(made, name, spell)
        piece.body.character["level"] = level
        return piece

    def test_fireball_burns_friends_too_and_a_save_halves_it(self):
        made = self.make([GRENN])
        ilyen, bram, foe = self.caster(made, "Ilyen", "fireball"), piece_of(made, "Bram"), made.monsters[0]
        self.put(made, Ilyen=(4, 5), Bram=(4, 2), Dorra=(0, 5), Pip=(1, 5))
        foe.at, foe.body.hp, bram.body.character["hit_points"] = (4, 1), 90, 90
        self.assertEqual({one.name for one in spells.touched(made, ilyen, "fireball", (4, 1))}, {"Bram", foe.name})
        with patch.object(made, "saves", side_effect=lambda one, kind, change=0: one is foe), \
                patch.object(rules, "roll", return_value=20):
            spells.cast(made, ilyen, "fireball", (4, 1))
        if made.pending:
            made.land(made.pending)
        self.assertEqual((90 - foe.body.hp, 90 - bram.body.character["hit_points"]), (10, 20))

    def test_a_bolt_is_a_line_that_stops_at_the_rock(self):
        made = self.make([GRENN])
        line = spells.bolt(made, (3, 5), (3, 4))
        self.assertTrue(all(x == 3 for x, _ in line))
        self.assertLessEqual(len(line), 8)
        self.assertTrue(line <= made.squares)
        self.assertNotIn((3, 5), line)

    def test_haste_doubles_steps_and_blows(self):
        made = self.make([GRENN])
        ilyen, bram = self.caster(made, "Ilyen", "haste"), piece_of(made, "Bram")
        self.put(made, Ilyen=(4, 4), Bram=(4, 3), Dorra=(3, 4), Pip=(3, 3))
        spells.cast(made, ilyen, "haste", ilyen.at)
        self.assertTrue(all("haste" in hero.effects for hero in made.heroes))
        self.assertEqual((made.hurry(bram), made.hurry(made.monsters[0])), (2, 1))

    def test_prayer_helps_while_the_cleric_moves_and_does_not_add_to_a_chant(self):
        made = self.make([GRENN])
        dorra, foe = self.caster(made, "Dorra", "prayer"), made.monsters[0]
        self.put(made, Dorra=(4, 4))
        spells.cast(made, dorra, "prayer", dorra.at)
        self.assertEqual((made.chant_for(dorra), made.chant_for(foe)), (1, -1))
        made.stop_chanting(dorra)
        dorra.effects["chant"] = 99
        self.assertEqual(made.chant_for(dorra), 1)

    def test_dispel_magic_frees_friends_but_not_enemies(self):
        made = self.make([GRENN])
        dorra, bram, foe = self.caster(made, "Dorra", "dispel magic"), piece_of(made, "Bram"), made.monsters[0]
        self.put(made, Dorra=(4, 4), Bram=(4, 3))
        self.assertEqual(spells.aims(made, dorra, "dispel magic"), set())
        bram.effects["hold person"], foe.effects["web"] = 9, 9
        with patch.object(rules, "percent", return_value=True):
            spells.dispel(made, dorra, spells.touched(made, dorra, "dispel magic", bram.at))
        self.assertEqual((bram.effects, foe.effects), ({}, {"web": 9}))

    def test_a_held_hero_is_easy_to_hit_but_not_finished_at_once(self):
        made = self.make([GRENN])
        bram, foe = piece_of(made, "Bram"), made.monsters[0]
        self.put(made, Bram=(4, 2))
        foe.at, bram.effects["hold person"] = (4, 1), 5
        made.turn, foe.done, foe.swings = "monsters", False, 0
        blow = made.attack(foe, bram)
        self.assertGreaterEqual(blow.bonus, rules.ATTACK_MODIFIERS["target stunned"])


if __name__ == "__main__":
    unittest.main()
