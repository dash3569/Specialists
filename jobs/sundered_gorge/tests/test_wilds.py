"""The wilds: the road, the clock, the ford, the wood and nights outside."""
import random
import unittest
from unittest.mock import patch

import items
import outdoors
import party
import rules_tables as rules
import wilds
from adventure import Adventure
from explore import Explore
from fight_screen import FightScreen
from test_explore import FakeWindow
from thornwatch import Thornwatch
from warrens import WARRENS
from wilds import FORD, GORGE, MARSH, TOWN, WOOD
from wilds_screen import MOUTHS, Wilds


def quiet():
    return patch.object(rules, "ROAD_UP_TO", 0), patch.object(rules, "ROAD_UP_TO_DARK", 0), patch.object(rules, "CAMP_UP_TO", 0)


class Quiet(unittest.TestCase):
    def setUp(self):
        random.seed(3)
        for patcher in quiet():
            patcher.start()
            self.addCleanup(patcher.stop)
        self.game = Adventure(party.ready_made())


class Roads(Quiet):
    def test_there_and_back_before_dark(self):
        for there in (FORD, GORGE):
            wilds.journey(self.game, there)
        self.assertEqual((self.game.place, self.game.hour), (GORGE, rules.GATE_OPENS + 4))
        wilds.pass_time(self.game, wilds.visit_hours(240))
        for there in (FORD, TOWN):
            wilds.journey(self.game, there)
        self.assertFalse(wilds.dark(self.game))
        self.game.back_to_town()
        self.assertEqual((self.game.day, self.game.hour, self.game.place), (2, rules.GATE_OPENS, TOWN))

    def test_every_place_has_a_way_back(self):
        for place in (TOWN, FORD, GORGE, WOOD, MARSH):
            self.game.place = place
            for there in wilds.ways(self.game):
                self.game.place = there
                self.assertIn(place, wilds.ways(self.game))
        self.game.place = MARSH
        self.assertNotIn(GORGE, wilds.ways(self.game))
        self.game.done.add("guide")
        self.assertIn(GORGE, wilds.ways(self.game))

    def test_midnight_is_another_day(self):
        self.game.hour = 23
        wilds.pass_time(self.game, 2)
        self.assertEqual((self.game.day, self.game.hour), (2, 1))

    def test_who_turns_up_suits_the_party(self):
        for level in range(1, 10):
            for hero in self.game.heroes:
                hero["level"] = level
            for near in ((TOWN, FORD), (FORD, GORGE), (FORD, WOOD)):
                kinds = {wilds.somebody(self.game, near)[0].kind for _ in range(40)}
                self.assertTrue(kinds)
                self.assertNotIn("wild dog" if level > 2 else "wolf", kinds)
        self.game.broken.add("The Grenn Caves")
        self.assertNotIn("grenn raider", {wilds.somebody(self.game, (FORD, GORGE))[0].kind for _ in range(60)})


class Toll(Quiet):
    def setUp(self):
        super().setUp()
        self.game.place = FORD

    def test_paying_is_good_for_a_day(self):
        self.assertTrue(wilds.toll_due(self.game))
        before = sum(hero["gold"] for hero in self.game.heroes)
        self.assertTrue(wilds.pay_toll(self.game))
        self.assertAlmostEqual(sum(hero["gold"] for hero in self.game.heroes), before - rules.TOLL)
        self.assertFalse(wilds.toll_due(self.game))
        self.game.day += 1
        self.assertTrue(wilds.toll_due(self.game))
        for hero in self.game.heroes:
            hero["gold"] = 0.0
        self.assertFalse(wilds.pay_toll(self.game))

    def test_sneaking_is_easier_in_the_dark(self):
        light = wilds.sneak_past(self.game)[2]
        self.game.hour = 22
        self.assertGreater(wilds.sneak_past(self.game)[2], light)

    def test_beaten_they_are_gone_for_good(self):
        self.game.done.add("gang")
        self.assertFalse(wilds.toll_due(self.game))


class Camp(Quiet):
    def test_rations_bring_spells_back(self):
        for hero in self.game.heroes:
            hero["spells_prepared"], hero["hit_points"] = [], 1
        had = items.count(self.game.heroes, "rations")
        self.game.place, self.game.hour = GORGE, 21
        wilds.camp(self.game)
        self.assertEqual((self.game.day, self.game.hour), (2, rules.GATE_OPENS))
        self.assertEqual(items.count(self.game.heroes, "rations"), had - 4)
        self.assertTrue(any(hero["spells_prepared"] for hero in self.game.heroes))
        self.assertTrue(all(hero["hit_points"] == 2 for hero in self.game.heroes))

    def test_hungry(self):
        for hero in self.game.heroes:
            hero.record["items"] = [item for item in hero["items"] if item["name"] != "rations"]
            hero["spells_prepared"] = []
        self.game.hour = 2
        wilds.camp(self.game)
        self.assertEqual((self.game.day, any(hero["spells_prepared"] for hero in self.game.heroes)), (1, False))


class Field(unittest.TestCase):
    def test_nobody_is_shut_in(self):
        for seed in range(60):
            squares, start, exits, out = wilds.field(seed)
            self.assertTrue(set(start) | set(exits) | out <= squares)
            found, edge = {start[0]}, [start[0]]
            while edge:
                x, y = edge.pop()
                for spot in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if spot in squares and spot not in found:
                        found.add(spot)
                        edge.append(spot)
            self.assertEqual(found, squares)

    def test_fights_to_the_end(self):
        """The gang, the spiders and the pilgrim, with the pretend player of balance.py."""
        import balance
        random.seed(5)
        for foes in (wilds.GANG, wilds.SPIDERS, wilds.PILGRIM):
            game = Adventure(balance.grown(3))
            made = balance.play_out(wilds.battle(game, foes))
            self.assertEqual(made.turn, "over")
            self.assertTrue(made.winner)
            if made.winner != "monsters":
                self.assertTrue(wilds.after(game, made, "1d6"))

    def test_venom_stops_a_hero_for_a_while(self):
        import balance
        game = Adventure(balance.grown(3))
        made = wilds.battle(game, wilds.SPIDERS[:1])
        spider, hero = made.monsters[0], made.heroes[0]
        hero.at, made.turn, spider.done, spider.swings = (spider.at[0], spider.at[1] + 1), "monsters", False, 0
        hero.body.character["hit_points"] = 30
        with patch.object(made, "saves", return_value=False), patch("battle.strike", return_value=__import__("fight").Strike(
                hero.body, 20, 2, 0, 1, 1, 0)):
            made.attack(spider, hero)
        self.assertTrue(hero.helpless)
        self.assertFalse(hero.at_mercy)


class Screen(Quiet):
    def setUp(self):
        super().setUp()
        self.window = FakeWindow()
        self.town = Thornwatch(self.game, "the title")
        self.town.window = self.window
        self.town.visit("gate")
        self.screen = self.window.screen
        self.screen.window = self.window

    def names(self):
        return [button.name for button in self.screen.buttons() if button.enabled]

    def test_to_a_lair_and_home_again(self):
        self.screen.key(self.window, "return")                                   # Enter goes the way most people want
        self.assertEqual(self.game.place, FORD)
        self.assertEqual(self.names(), ["pay", "talk", "sneak", "fight", "back"])
        self.screen.key(self.window, "p")
        self.screen.key(self.window, "return")
        self.assertEqual((self.game.place, self.screen.at), (GORGE, "lair 0"))
        self.screen.key(self.window, "return")
        cave = self.window.screen
        self.assertIsInstance(cave, Explore)
        self.assertIs(cave.cave.level, WARRENS)
        cave.window, self.game.loot = self.window, 40
        cave.key(self.window, "down")
        self.assertIs(self.window.screen, self.screen)
        self.assertEqual((self.game.day, self.game.hour, self.game.loot), (1, rules.GATE_OPENS + 5, 40))
        for _ in range(2):
            self.screen.key(self.window, "return")
        self.assertEqual((self.game.place, self.screen.at), (TOWN, "in"))
        self.screen.key(self.window, "return")
        self.assertIs(self.window.screen, self.town)
        self.assertEqual((self.game.day, self.game.loot), (2, 0))

    def test_the_gate_is_shut_at_night(self):
        self.game.hour = 21
        self.assertNotIn("in", self.names())
        self.screen.at = "bribe"
        self.screen.key(self.window, "return")
        self.assertIs(self.window.screen, self.town)

    def test_the_wood(self):
        self.game.place = WOOD
        self.assertIn("search", self.names())
        self.screen.search()
        self.assertIsInstance(self.window.screen, FightScreen)
        self.window.screen.battle.winner = "heroes"
        self.window.screen.is_over("heroes")
        self.assertIn("pray", self.names())
        self.screen.pray()
        self.assertTrue(any(weapon["magic"] == 2 for hero in self.game.heroes for weapon in hero["weapons"]))
        self.assertNotIn("pray", self.names())

    def test_losing_a_fight_out_here(self):
        self.game.place = FORD
        self.screen.fight_gang()
        self.window.screen.is_over("monsters")
        self.assertIs(self.window.screen, self.town)
        self.assertEqual(self.game.place, TOWN)

    def test_meeting_somebody(self):
        with patch.object(rules, "ROAD_UP_TO", 6):
            self.screen.go(MARSH)
        self.assertTrue(self.screen.band)
        self.assertIn("fight", self.names())
        with patch("wandering.hide", return_value=True):
            self.screen.hide()
        self.assertIsNone(self.screen.band)
        with patch.object(rules, "CAMP_UP_TO", 6):
            self.screen.camp()
        self.screen.fight_band()
        self.assertIsInstance(self.window.screen, FightScreen)


class Pictures(unittest.TestCase):
    def test_all_places_at_all_hours(self):
        for place in (TOWN, FORD, GORGE, WOOD, MARSH):
            work = outdoors.painting(place)
            while True:
                try:
                    next(work)
                except StopIteration as finished:
                    raw = finished.value
                    break
            for hour in (2, 6, 12, 19):
                picture = outdoors.lit(raw, hour)
                self.assertEqual((len(picture.rows), {len(row) for row in picture.rows}), (168, {272}))
                self.assertTrue(all(len(colour) == 3 and 0 <= min(colour) and max(colour) <= 255 for row in picture.rows for colour in row))

    def test_the_title_picture_is_left_alone(self):
        import title_art
        before = title_art.WIDTH, title_art.K, title_art.sky
        work = outdoors.painting(GORGE)
        next(work)
        self.assertEqual((title_art.WIDTH, title_art.K, title_art.sky), before)

    def test_every_lair_has_a_mouth(self):
        from lairs import LAIRS
        self.assertGreaterEqual(len(MOUTHS), len(LAIRS))


if __name__ == "__main__":
    unittest.main()
