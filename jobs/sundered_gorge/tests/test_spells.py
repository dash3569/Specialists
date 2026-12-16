"""The second-level spells: in a fight, on the sheet and when a level is gained."""
import random
import unittest
from unittest.mock import patch

import fight
import party
import rules_tables as rules
import spells
from adventure import Adventure
from battle import WHILE
from sheet import Sheet
from test_battle import Magic, piece_of
from test_explore import FakeWindow

GRENN = ("grenn raider", "raider", 4, 1)


class SecondLevel(Magic):
    def three(self, **more):
        return self.make([("grenn raider", "raider", x, 1) for x in (3, 4, 5)], **more)

    def test_hold_person(self):
        made = self.three()
        foes = list(made.monsters)
        dorra = self.ready(made, "Dorra", "hold person")
        self.put(made, Dorra=(4, 4), Bram=(4, 2))
        needs = rules.save_needed("fighter", foes[0].body.level, "spell")
        words = self.cast(made, dorra, "hold person", (4, 1), needs, needs - 1, 1)
        self.assertEqual(sorted(foe.helpless for foe in foes), [False, True, True])
        self.assertIn("1 of 3 resisted", words)
        held = next(foe for foe in foes if foe.helpless)
        made.attack(piece_of(made, "Bram"), held)                     # no dice: it is finished
        self.assertFalse(held.standing)

    def test_hold_is_harder_to_resist_alone_and_leaves_beasts(self):
        made = self.make([GRENN])
        foe = made.monsters[0]
        dorra = self.ready(made, "Dorra", "hold person")
        self.put(made, Dorra=(4, 4))
        self.cast(made, dorra, "hold person", (4, 1), rules.save_needed("fighter", foe.body.level, "spell") + 1)
        self.assertEqual(foe.effects, {"hold person": 5})
        made = self.make([("giant rat", "rat", 4, 1)])
        self.assertEqual(spells.touched(made, self.ready(made, "Dorra", "hold person"), "hold person", (4, 1)), [])

    def test_web_and_cloud_stop_them_and_make_them_easy_to_hit(self):
        for name, spot, dice in (("web", (3, 1), (1, 1)), ("stinking cloud", (4, 1), (1, 3, 1, 3, 1, 3))):
            made = self.three()
            foes = list(made.monsters)
            ilyen, bram = self.ready(made, "Ilyen", name), piece_of(made, "Bram")
            ilyen.body.character["level"] = 3
            self.put(made, Ilyen=(4, 3), Bram=(3, 2))
            self.cast(made, ilyen, name, spot, *dice)
            caught = [foe for foe in foes if foe.helpless]
            self.assertEqual(len(caught), 2 if name == "web" else 3)
            foes[0].body.hp = 9
            blow = self.hit(made, bram, foes[0], die=2)
            self.assertIsInstance(blow, fight.Strike)
            self.assertEqual(blow.bonus, 1 + rules.ATTACK_MODIFIERS["target stunned"])
            self.assertTrue(foes[0].helpless)                         # being hurt doesn't free them

    def test_the_helpless_get_up_again(self):
        made = self.make([GRENN])
        foe = made.monsters[0]
        ilyen = self.ready(made, "Ilyen", "stinking cloud")
        self.put(made, Ilyen=(4, 3))
        self.cast(made, ilyen, "stinking cloud", (4, 1), 1, 2)
        with patch.object(rules, "roll", return_value=3):
            for _ in range(2):
                self.assertTrue(foe.helpless)
                for piece in made.heroes:
                    if not piece.done:
                        made.end(piece)
        self.assertFalse(foe.helpless)

    def test_images_take_the_blows(self):
        made = self.make()
        foe, ilyen = made.monsters[0], self.ready(made, "Ilyen", "mirror image")
        self.cast(made, ilyen, "mirror image", ilyen.at, 1)
        self.assertEqual(ilyen.images, 1)
        foe.at, before = (ilyen.at[0], ilyen.at[1] - 1), ilyen.body.character["hit_points"]
        with patch.object(rules, "roll", side_effect=[20, 3, 2]):     # hits, 3 damage, the copy
            blow = made.attack(foe, ilyen)
        self.assertTrue(blow.hit and blow.image)
        self.assertEqual((ilyen.body.character["hit_points"], ilyen.images, ilyen.effects, ilyen.hurt), (before, 0, {}, False))

    def test_nobody_sees_the_thief(self):
        made = self.make([GRENN])
        foe, pip = made.monsters[0], piece_of(made, "Pip")
        ilyen = self.ready(made, "Ilyen", "invisibility")
        self.put(made, Ilyen=(3, 7), Pip=(4, 7), Bram=(0, 7), Dorra=(1, 7))
        self.assertIsNone(made.why_not(foe, pip))                     # it has a bow
        self.cast(made, ilyen, "invisibility", pip.at)
        self.assertIsNotNone(made.why_not(foe, pip))
        self.assertEqual(made.magic(foe, pip)["invisible"], True)
        foe.facing, foe.foe, foe.body.hp = (0, 1), None, 30
        self.put(made, Pip=(4, 0))
        self.assertFalse(made.risk(pip, [(4, 0), (5, 0), (6, 0)]))
        blow = self.hit(made, pip, foe, damage=4)
        self.assertEqual(blow.multiplier, rules.BACKSTAB_DAMAGE_TIMES[1])
        self.assertNotIn("invisibility", pip.effects)

    def test_chant(self):
        made = self.make([GRENN])
        foe, bram, dorra = made.monsters[0], piece_of(made, "Bram"), self.ready(made, "Dorra", "chant")
        self.put(made, Dorra=(4, 4), Bram=(4, 2))
        self.cast(made, dorra, "chant", dorra.at)
        for piece, change in ((bram, 1), (foe, -1)):
            self.assertEqual([made.magic(piece, dorra)[what] for what in ("extra", "more_damage")], [change, change])
        foe.at = (4, 0)                                               # too far away to hear it
        self.assertEqual(made.magic(foe, bram)["extra"], 0)
        self.assertEqual(made.again(dorra)[0], "end")
        self.assertEqual(dorra.effects, {"chant": WHILE})
        made.land([fight.Harm(dorra.body, 1)])
        self.assertEqual((dorra.effects, made.again(dorra)), ({}, None))
        dorra.effects["chant"], dorra.steps = WHILE, 3
        made.walk(dorra, [(4, 5)])
        self.assertEqual(dorra.effects, {})


class Learning(unittest.TestCase):
    def setUp(self):
        random.seed(5)
        self.game = Adventure(party.ready_made())
        self.bram, self.dorra, self.ilyen, self.pip = self.game.heroes

    def test_level_three_opens_the_second_level(self):
        for hero in (self.dorra, self.ilyen):
            hero["experience"] = 5000
        self.game.level_up()
        self.assertFalse([name for name in self.ilyen["spells_known"] if rules.SPELLS[name]["level"] > 1])
        words = " ".join(self.game.level_up())
        self.assertIn("second-level", words)
        self.assertEqual([rules.SPELLS[name]["level"] for name in self.ilyen["spells_known"]], [1, 1, 1, 2])
        for hero in (self.dorra, self.ilyen):
            levels = [rules.SPELLS[name]["level"] for name in hero["spells_prepared"]]
            self.assertEqual([levels.count(1), levels.count(2), levels.count(3)], hero.spell_slots())
        self.assertIn("hold person", self.dorra["spells_prepared"])
        self.game.rest()
        self.game.back_to_town()
        self.assertIn("hold person", self.dorra["spells_prepared"])

    def test_every_spell_can_be_chosen_on_the_sheet(self):
        self.ilyen["level"], self.dorra["level"] = 4, 4
        for hero in (self.ilyen, self.dorra):
            hero["hit_points_by_level"], hero["max_hit_points"] = [5] * 4, 20
        self.ilyen["spells_known"] = [name for name in spells.CHOOSE if rules.SPELLS[name]["class"] == "magic-user"]
        for number, hero in ((1, self.dorra), (2, self.ilyen)):
            sheet = Sheet(self.game, number, "town", None)
            sheet.window = FakeWindow()
            rows = [button for button in sheet.buttons() if button.name.startswith("spell ")]
            self.assertEqual(len(rows), 5 if number == 1 else 8)
            for button in rows:
                self.assertLessEqual(button.y1, 630)
                button.action()
                self.assertIn(button.name[6:], hero["spells_prepared"])


# the tests of Magic itself run in test_battle.py
for name in [name for name in dir(Magic) if name.startswith("test_")]:
    setattr(SecondLevel, name, None)
del Magic


if __name__ == "__main__":
    unittest.main()
