"""Step 3: making a party, and the menus."""
import random
import unittest
from unittest import mock

import faces
import party
import rules_tables as rules
from character import MAX_NAME, problems_with
from menu import Button, Menu
from party import Maker


def maker(scores, race=None, job=None):
    """A Maker with chosen scores (3 to 18, in the order of the rules)."""
    made = Maker()
    made.dice = {a: [s // 3 + (i < s % 3) for i in range(3)] for a, s in zip(rules.ABILITIES, scores)}
    made.race = made.job = None
    if race:
        made.choose_race(race)
    if job:
        made.choose_class(job)
    return made


class ReadyMade(unittest.TestCase):
    def test_the_four(self):
        four = party.ready_made()
        self.assertEqual([(h["name"], h["race"], h["class"], h["hit_points"], h.armour_class()) for h in four],
                         [("Bram Holloway", "human", "fighter", 16, 2), ("Dorra Flint", "dwarf", "cleric", 13, 4),
                          ("Ilyen Vale", "elf", "magic-user", 8, 7), ("Pip Tansy", "halfling", "thief", 11, 4)])
        self.assertEqual([sum(one[3]) for one in party.READY_MADE], [90] * 4)          # as good as a rolled hero
        self.assertEqual(four[1]["spells_prepared"], ["cure light wounds"] * 3)
        self.assertEqual(four[2]["spells_known"], ["sleep", "magic missile"])
        for hero in four:
            self.assertEqual(problems_with(hero.record), [])
            self.assertIn({"name": "healing potion", "count": 1}, hero["items"])


class Making(unittest.TestCase):
    def test_every_roll_can_become_someone(self):
        random.seed(1)
        for _ in range(300):
            m = Maker()
            races = [r for r in rules.RACES if not m.why_not_race(r)]
            self.assertTrue(races)
            for race in races:
                m.choose_race(race)
                self.assertEqual(m.race, race)
                self.assertTrue(m.classes())
                for job in m.classes():
                    m.choose_class(job)
                    m.spells = []
                    for spell in party.new_spells()[:2] if job == "magic-user" else ():
                        m.toggle_spell(spell)
                    self.assertIsNone(m.still_to_do())
                    hero = m.finish()
                    self.assertEqual(problems_with(hero.record), [])
                    self.assertEqual(hero["abilities"], m.scores())
                    self.assertGreaterEqual(hero["gold"], party.LEAST_GOLD)
                    self.assertIsNotNone(hero.weapon_in_hand())
                    self.assertEqual(bool(hero["spells_prepared"]), job in ("cleric", "magic-user"))

    def test_ones_twos_and_threes_are_rolled_again(self):
        rolls = iter([1, 3, 6, 5, 2, 1, 1, 4] * 6)
        with mock.patch.object(rules, "roll", side_effect=lambda dice: next(rolls)):
            self.assertEqual(rules.roll_ability_dice(), {a: [6, 5, 4] for a in rules.ABILITIES})
        self.assertIsNone(next(rolls, None))                 # every die was used

    def test_new_names_are_not_like_the_others(self):
        others = ["Petra Harrow", "Petra Oakes", "Tobin Marsh"]
        for _ in range(300):
            self.assertFalse(set(party.random_name("human", others).split()) & set(" ".join(others).split()))

    def test_reasons(self):
        m = maker((12, 12, 12, 12, 10, 12))
        self.assertEqual(m.why_not_race("dwarf"), "needs Constitution 12 or more")
        self.assertIsNone(m.why_not_race("elf"))
        self.assertEqual(m.why_not_class("thief"), "choose a race first")
        m.choose_race("halfling")
        self.assertEqual(m.why_not_class("cleric"), "no halfling can be a cleric")
        m.choose_class("cleric")
        self.assertIsNone(m.job)
        self.assertEqual(maker((8, 12, 12, 12, 12, 12), "human").why_not_class("fighter"), "needs Strength 9")

    def test_changing_race_drops_a_class_it_cannot_have(self):
        m = maker((12,) * 6, "human", "magic-user")
        m.toggle_spell("sleep")
        m.choose_race("dwarf")
        self.assertEqual((m.race, m.job, m.spells), ("dwarf", None, []))

    def test_spells_any_two(self):
        m = maker((12,) * 6, "elf", "magic-user")
        self.assertEqual(sorted(party.new_spells()), ["burning hands", "magic missile", "shield", "sleep"])
        self.assertEqual(set(party.new_spells()), set(party.SPELL_WORDS))
        self.assertEqual(m.still_to_do(), "Pick 2 more spells.")
        m.toggle_spell("shield")
        self.assertEqual(m.still_to_do(), "Pick 1 more spell.")
        m.toggle_spell("burning hands")
        m.toggle_spell("sleep")                              # a third is ignored
        hero = m.finish()
        self.assertEqual((hero["spells_known"], hero["spells_prepared"]), (["shield", "burning hands"], ["shield"]))

    def test_names(self):
        m = maker((12,) * 6, "human", "fighter")
        for _ in range(40):
            m.rub_out()
        self.assertEqual(m.still_to_do(), "Give them a name.")
        for letter in "Ann \n" + "x" * 40:
            m.type(letter)
        self.assertEqual(len(m.name), MAX_NAME)
        self.assertIn("already", m.still_to_do([" " + m.name.upper()]))
        m.choose_race("elf")
        self.assertTrue(m.name.startswith("Ann"))            # a typed name is kept

    def test_gold_pays_for_the_gear(self):
        with mock.patch.object(rules, "starting_gold", return_value=150):
            self.assertEqual(maker((12,) * 6, "human", "fighter").finish()["gold"], 150 - 75 - 15 - 15 - 15)


class Faces(unittest.TestCase):
    def test_all_kinds(self):
        for race in rules.RACES:
            for job in rules.RACES[race]["classes"]:
                for _ in range(20):
                    picture = faces.face(party.random_look(race, job), race, job)
                    self.assertEqual((len(picture.rows), len(picture.rows[0])), (28, 26))
        faces.face({}, "human", None)


class Arrows(unittest.TestCase):
    def test_nearest(self):
        a, b, c = (Button(n, x, y, x + 10, y + 10, "", None) for n, x, y in (("a", 0, 0), ("b", 50, 0), ("c", 0, 50)))
        for way, found in (((1, 0), b), ((0, 1), c), ((-1, 0), a), ((0, -1), a)):
            self.assertEqual(Menu.nearest(a, [a, b, c], *way).name, found.name)


if __name__ == "__main__":
    unittest.main()
