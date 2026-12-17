"""Step 2: the character record. The example file must load for ever: never edit it to make a test pass."""
import json
import unittest
from pathlib import Path

import character
import rules_tables as rules
from character import BadCharacter, Character, create, problems_with

EXAMPLE = Path(__file__).with_name("character_format_1.json").read_text()
AVERAGE = dict.fromkeys(rules.ABILITIES, 12)


class Format(unittest.TestCase):
    def test_old_records_still_load_and_come_back_the_same(self):
        hero = Character.from_json(EXAMPLE)
        self.assertEqual(json.loads(hero.to_json()), json.loads(EXAMPLE))    # unknown fields included

    def test_no_field_was_removed_or_renamed(self):
        self.assertLessEqual({
            "format", "id", "name", "race", "class", "level", "experience", "abilities", "exceptional_strength",
            "hit_points", "max_hit_points", "hit_points_by_level", "condition", "armour", "weapons", "items", "gold",
            "spells_known", "spells_prepared", "look", "adventure", "adventures_finished"}, set(character.FIELDS))

    def test_a_new_character_has_every_field(self):
        self.assertEqual(set(create("Ann", "human", "fighter", AVERAGE).record), set(character.FIELDS))

    def test_names_in_other_alphabets_survive(self):
        hero = create("  Zoë   Ørn ", "human", "thief", AVERAGE)
        self.assertEqual(Character.from_json(hero.to_json())["name"], "Zoë Ørn")


class BadRecords(unittest.TestCase):
    def test_every_missing_or_wrong_field_is_reported(self):
        good = json.loads(EXAMPLE)
        for field in character.FIELDS:
            without = {k: v for k, v in good.items() if k != field}
            self.assertTrue(problems_with(without), field)
            for junk in (None, True, object()):
                self.assertTrue(problems_with({**good, field: junk}), (field, junk))

    def test_wrong_values(self):
        good = json.loads(EXAMPLE)
        for change in ({"format": 2}, {"format": "1"}, {"name": " "}, {"name": "x" * 21}, {"name": "a\nb"},
                       {"race": "ogre"}, {"class": "bard"}, {"level": 0}, {"level": 3}, {"experience": -1},
                       {"hit_points": 21}, {"max_hit_points": 99}, {"hit_points_by_level": [13, 0]},
                       {"condition": "sleepy"}, {"gold": -1}, {"gold": float("nan")}, {"gold": float("inf")},
                       {"exceptional_strength": 101}, {"abilities": {"STR": 10}}, {"armour": ["chain mail"]},
                       {"weapons": [{"name": "club"}]}, {"items": [{"name": "torch", "count": 0}]},
                       {"spells_known": [3]}):
            self.assertTrue(problems_with({**good, **change}), change)
            with self.assertRaises(BadCharacter):
                Character({**good, **change})

    def test_damaged_files(self):
        for text in ("", "{", "[]", "null", "7", EXAMPLE[:200], "[" * 100000):
            with self.assertRaises(BadCharacter):
                Character.from_json(text)

    def test_a_broken_record_is_never_written(self):
        hero = Character.from_json(EXAMPLE)
        hero["hit_points"] = 999
        with self.assertRaises(BadCharacter):
            hero.to_json()
        with self.assertRaises(KeyError):
            hero["hitpoints"] = 3

    def test_characters_dont_share_anything(self):
        record = json.loads(EXAMPLE)
        one, two = Character(record), Character(record)
        one.give_item("rope")
        one["abilities"]["STR"] = 3
        self.assertEqual(two.record, record)


class Making(unittest.TestCase):
    def test_race_changes_and_limits(self):
        elf = create("Ivy", "elf", "magic-user", AVERAGE)
        self.assertEqual((elf["abilities"]["DEX"], elf["abilities"]["CON"]), (13, 11))
        self.assertFalse(character.race_allowed({**AVERAGE, "CON": 10}, "dwarf"))     # 11 after the +1
        self.assertTrue(character.race_allowed({**AVERAGE, "CON": 11}, "dwarf"))
        self.assertNotIn("magic-user", character.classes_allowed(AVERAGE, "dwarf"))
        self.assertEqual(character.classes_allowed({**AVERAGE, "INT": 8}, "human"), ["fighter", "cleric", "thief"])
        with self.assertRaises(BadCharacter):
            create("No", "halfling", "cleric", AVERAGE)

    def test_exceptional_strength_is_for_fighters(self):
        strong = {**AVERAGE, "STR": 18}
        self.assertTrue(1 <= create("A", "human", "fighter", strong)["exceptional_strength"] <= 100)
        self.assertEqual(create("B", "human", "cleric", strong)["exceptional_strength"], 0)
        self.assertEqual(create("C", "human", "fighter", AVERAGE)["exceptional_strength"], 0)

    def test_many_random_characters_are_all_good(self):
        made = 0
        for _ in range(400):
            scores = rules.roll_abilities()
            for race in rules.RACES:
                for job in character.classes_allowed(scores, race):
                    hero = create("X", race, job, scores)
                    self.assertEqual(problems_with(hero.record), [])
                    self.assertEqual(Character.from_json(hero.to_json()).record, hero.record)
                    self.assertGreater(hero["hit_points"], 0)
                    hero.armour_class(), hero.move(), hero.castable_spells(), hero.hit_and_damage_bonus()
                    for skill in rules.THIEF_SKILLS:
                        self.assertEqual(hero.thief_skill(skill) > 0, job == "thief")
                    made += 1
        self.assertGreater(made, 500)


class WorkedOut(unittest.TestCase):
    def setUp(self):
        self.hero = Character.from_json(EXAMPLE)

    def test_fighter_numbers(self):
        self.assertEqual(self.hero.strength_text(), "18/00")
        self.assertEqual(self.hero.hit_and_damage_bonus(), (3, 6))
        self.assertEqual(self.hero.armour_class(), 10 - 5 - 1 - 1 - 2)    # chain, its magic, shield, DEX 16
        self.assertEqual(self.hero.armour_class(from_behind=True), 4)
        self.assertEqual(self.hero.move(), 90)
        self.assertEqual(self.hero.weapon_in_hand()["name"], "long sword")

    def test_clumsy_is_still_clumsy_from_behind(self):
        hero = create("Oaf", "human", "fighter", {**AVERAGE, "DEX": 6})
        self.assertEqual((hero.armour_class(), hero.armour_class(True)), (11, 11))

    def test_what_each_class_may_use(self):
        heroes = {job: create("X", "human", job, AVERAGE) for job in rules.CLASSES}
        self.assertEqual([j for j in heroes if heroes[j].may_wear("plate mail")], ["fighter", "cleric"])
        self.assertEqual([j for j in heroes if heroes[j].may_wear("leather")], ["fighter", "cleric", "thief"])
        self.assertEqual([j for j in heroes if heroes[j].may_wear("small shield")], ["fighter", "cleric"])
        self.assertEqual([j for j in heroes if heroes[j].may_wield("long sword")], ["fighter", "thief"])
        self.assertEqual([j for j in heroes if heroes[j].may_wield("dagger (thrown)")],
                         ["fighter", "magic-user", "thief"])
        self.assertFalse(heroes["fighter"].may_wield("banana"))
        with self.assertRaises(ValueError):
            heroes["magic-user"].give_armour("leather", worn=True)

    def test_one_suit_one_shield_one_weapon(self):
        self.hero.give_armour("plate mail", worn=True)
        self.hero.give_weapon("mace", in_hand=True)
        self.assertEqual([a["name"] for a in self.hero["armour"] if a["worn"]], ["large shield", "plate mail"])
        self.assertEqual([w["name"] for w in self.hero["weapons"] if w["in_hand"]], ["mace"])
        self.hero.give_item("torch", 2)
        self.assertEqual(self.hero["items"], [{"name": "torch", "count": 8}])
        self.assertEqual(problems_with(self.hero.record), [])

    def test_spells(self):
        cleric = create("C", "human", "cleric", {**AVERAGE, "WIS": 14})
        self.assertEqual(cleric.spell_slots(), [3, 0, 0, 0, 0])
        self.assertEqual(cleric.castable_spells(), ["cure light wounds", "bless", "protection from evil"])
        mage = create("M", "human", "magic-user", AVERAGE)
        self.assertEqual(mage.castable_spells(), [])
        mage["spells_known"] += ["sleep", "fireball"]
        self.assertEqual(mage.castable_spells(), ["sleep"])                # fireball is too hard so far


if __name__ == "__main__":
    unittest.main()
