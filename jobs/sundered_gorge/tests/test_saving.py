"""Saving, loading, and heroes who go from one game to another. Everything in a temporary folder."""
import json
import tempfile
import unittest
from pathlib import Path

import party
import saving
import theme
from adventure import Adventure
from coiled_dark import COILED_DARK
from party_screens import ChooseParty, LookOver, OldFriends
from saves_screen import Saves
from test_bot import play
from test_explore import FakeWindow
from thornwatch import Thornwatch
from warrens import WARRENS


class Temporary(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        saving.use(self.folder.name)
        self.addCleanup(self.folder.cleanup)
        self.addCleanup(saving.PLACE.update, saves=None, party=None)


class Saving(Temporary):
    def test_everything_comes_back(self):
        """After random trips through the whole game, with fights, doors, treasure and shops."""
        for seed in (1, 3, 4):
            saving.PLACE["saves"] = None                # or the random player would leave town for the title
            game = play(seed, 500, False)[0]
            saving.use(self.folder.name)
            game.slot = None
            self.assertTrue(saving.save(game, 1))
            again = saving.load(1)
            self.assertEqual([hero.record for hero in again.heroes], [hero.record for hero in game.heroes])
            for name, value in vars(game).items():
                if name not in saving.NOT_SAVED:
                    self.assertEqual(getattr(again, name), value, name)
            self.assertEqual(set(again.caves), set(game.caves))
            for name, cave in game.caves.items():
                for field, value in vars(cave).items():
                    self.assertEqual(getattr(again.caves[name], field), value, f"{name}: {field}")

    def test_the_kinds_of_values(self):
        for value in (None, True, 3, 2.5, "x", [1, [2]], (1, 2), {(1, 2), (3, 4)}, {"a": {0: (3, 8)}}, set(), {}):
            self.assertEqual(saving.unpack(json.loads(json.dumps(saving.pack(value)))), value)
        with self.assertRaises(TypeError):
            saving.pack(object())

    def test_an_old_save_gets_new_fields(self):
        game = Adventure(party.ready_made())
        game.enter(WARRENS)
        record = json.loads(json.dumps(saving.to_record(game)))
        del record["adventure"]["feud"]
        del record["caves"][WARRENS.name]["noise"]
        record["adventure"]["from_a_later_version"] = 5
        record["caves"]["A cave that is gone"] = {}
        again = saving.from_record(record)
        self.assertEqual((again.feud, again.caves[WARRENS.name].noise, len(again.caves)), (None, 0, 1))

    def test_slots(self):
        first, second = (Adventure(party.ready_made()) for _ in range(2))
        self.assertTrue(saving.save(first) and saving.save(second) and saving.save(first))
        self.assertEqual((first.slot, second.slot), (1, 2))
        self.assertEqual([bool(what) for _, what in saving.slots()], [True, True, False, False, False])
        for _ in range(3):
            self.assertTrue(saving.save(Adventure(party.ready_made())))
        extra = Adventure(party.ready_made())
        self.assertFalse(saving.save(extra))                    # no empty slot: nothing is written over
        self.assertIsNone(extra.slot)
        self.assertTrue(saving.save(extra, 2))

    def test_a_damaged_save_is_said_to_be_damaged(self):
        saving.save(Adventure(party.ready_made()))
        for words in ("", "{", "[]", "null", '{"format": 1}', '{"format": 1, "game": "The Sundered Gorge", "heroes": [{}]}'):
            saving.path_of(1).write_text(words)
            self.assertIsNone(saving.load(1), words)
            self.assertEqual(saving.slots()[0], (1, "damaged"))
        self.assertIsNone(saving.newest())

    def test_without_a_place_nothing_is_written(self):
        saving.PLACE.update(saves=None, party=None)
        game = Adventure(party.ready_made())
        self.assertFalse(saving.save(game))
        self.assertEqual((saving.slots(), saving.exported(), saving.export(game)), ([], [], None))


class Guests(Temporary):
    def test_there_and_back(self):
        game = Adventure(party.ready_made())
        folder = saving.export(game)
        self.assertEqual(len(list(Path(folder).glob("*.json"))), 4)
        self.assertEqual({hero["id"] for hero in saving.exported()}, {hero["id"] for hero in game.heroes})
        (Path(folder) / "broken.json").write_text("{")
        self.assertEqual(len(saving.exported()), 4)

    def test_guests_gain_nothing(self):
        game = Adventure(party.ready_made())
        guest, other = game.heroes[0], game.heroes[1]
        game.guests = {guest["id"]: json.loads(json.dumps(guest.record))}
        gold, others_gold = guest["gold"], other["gold"]
        cave = game.enter(COILED_DARK)
        cave.beaten.add("the wyrm's coils")
        game.master_beaten(cave)
        game.pick_up(cave, "the wyrm's coils")
        game.back_to_town()
        self.assertEqual((guest["experience"], guest["gold"]), (0, gold))
        self.assertGreater(other["gold"], others_gold)
        guest["gold"] = 9999.0
        saving.export(game)
        self.assertEqual(next(hero for hero in saving.exported() if hero["id"] == guest["id"])["gold"], gold)

    def test_the_screens(self):
        window = FakeWindow()
        choose = ChooseParty("the title")
        choose.window = window
        self.assertNotIn("friends", [button.name for button in choose.buttons()])
        done = Adventure(party.ready_made())
        done.heroes[0]["adventures_finished"].append(theme.TITLE)
        for hero in done.heroes:
            hero["condition"], hero["hit_points"] = "dead", 0
        saving.export(done)
        self.assertIn("friends", [button.name for button in choose.buttons()])
        friends = OldFriends(choose)
        friends.window = window
        veteran = next(hero for hero in friends.all if hero["id"] == done.heroes[0]["id"])
        fresh = next(hero for hero in friends.all if hero["id"] == done.heroes[1]["id"])
        friends.pick(veteran)
        friends.pick(fresh)
        friends.go()
        self.assertIsInstance(window.screen, LookOver)
        self.assertEqual(len({hero["name"] for hero in window.screen.heroes}), 4)
        window.screen.window = window
        window.screen.go()
        game = window.screen.adventure
        self.assertEqual(set(game.guests), {veteran["id"]})      # only who finished this adventure is a guest
        self.assertTrue(all(hero["condition"] == "alive" and hero["hit_points"] == hero["max_hit_points"] for hero in game.heroes))
        game.learn(400)
        self.assertEqual(veteran["experience"], 0)
        self.assertGreater(fresh["experience"], 0)
        self.assertTrue(saving.path_of(1).exists())


class Screens(Temporary):
    def test_save_replace_and_load(self):
        window = FakeWindow()
        towns = []
        for _ in range(2):
            town = Thornwatch(Adventure(party.ready_made()), "the title")
            town.window = window
            town.keep()
            towns.append(town)
        towns[0].adventure.day = 8
        towns[0].save()
        screen = window.screen
        screen.window = window
        screen.choose(2)                                         # somebody else's: it asks first
        self.assertEqual(saving.load(2).day, 1)
        screen.choose(2)
        self.assertEqual((saving.load(2).day, towns[0].adventure.slot), (8, 2))
        load = Saves("the title", "the title")
        load.window = window
        self.assertEqual(load.at, "2")
        load.choose(2)
        self.assertEqual((type(window.screen), window.screen.adventure.day), (Thornwatch, 8))

    def test_leaving_town_saves(self):
        window = FakeWindow()
        town = Thornwatch(Adventure(party.ready_made()), "the title")
        town.window = window
        town.leave()
        self.assertEqual((window.screen, saving.newest()), ("the title", 1))


if __name__ == "__main__":
    unittest.main()
