"""python3 -m unittest discover -s tests   (no window needed; saves go to a temporary folder)"""
import os
import random
import unittest
from collections import Counter

import player                     # sets the temporary home folder and the paths: keep it first
import art
import heroes
import world
from battle import Battle, distance
from battle_screen import BattleScreen
from explore import EndingScreen, ExploreScreen
from title import MakePartyScreen, TitleScreen
from town import HeroScreen, ShopScreen, TownScreen


def party():
    return heroes.Party([heroes.Hero(d["name"], d["job"], dict(d["stats"])) for d in world.READY_PARTY])


def app():
    a = player.FakeApp()
    a.party = party()
    a.screen = TownScreen(a)
    return a


def turn_of(battle, job):
    """Give the turn to this hero."""
    f = next(f for f in battle.fighters if f.hero and f.hero.job == job)
    battle.turn, f.acted, f.steps = battle.order.index(f), False, f.move
    return f


class World(unittest.TestCase):
    def test_maps(self):
        for key, p in world.PLACES.items():
            letters = Counter("".join(p["map"]))
            self.assertEqual({len(r) for r in p["map"]}, {16})
            self.assertEqual((letters["E"], letters["X"], letters["T"]), (1, 1, len(p["notes"])), key)
            todo = [(x, y) for y, r in enumerate(p["map"]) for x, w in enumerate(r) if w == "E"]
            for x, y in todo:
                todo += [n for dx, dy in world.DIRS for n in [(x + dx, y + dy)] if p["map"][n[1]][n[0]] != "#" and n not in todo]
            self.assertEqual(len(todo), sum(n for w, n in letters.items() if w != "#"), key)

    def test_pictures_and_shop(self):
        for m in world.MONSTERS:
            self.assertIn(m, art.FIGURES)
        for name in world.SHOP_STOCK:
            self.assertIn(name, world.ITEMS)


class Heroes(unittest.TestCase):
    def test_numbers(self):
        oda = party().heroes[0]
        self.assertEqual((oda.bonus("Might"), oda.bonus("Wits"), oda.hp_max(), oda.attack(), oda.guard()), (3, -1, 18, 6, 12))
        rolls = {heroes.roll("2d6+2") for _ in range(4000)}
        self.assertEqual((min(rolls), max(rolls), heroes.roll("")), (4, 14, 0))

    def test_levels(self):
        oda = party().heroes[0]
        oda.hp = 5
        self.assertEqual((oda.add_xp(119), oda.level), ([], 1))
        oda.add_xp(1)
        self.assertEqual((oda.level, oda.hp), (2, 15))
        oda.add_xp(99999)
        self.assertEqual(oda.level, world.MAX_LEVEL)

    def test_gear(self):
        p = party()
        p.gold = 100
        p.buy("Scaled jack")
        before = p.heroes[0].guard()
        p.equip(p.heroes[3], "Scaled jack")                  # a Lampwright can't
        self.assertIn("Scaled jack", p.bag)
        p.equip(p.heroes[0], "Scaled jack")
        self.assertEqual((p.heroes[0].guard(), p.gold), (before + 2, 40))
        self.assertIn("Quilted coat", p.bag)
        self.assertNotIn("Scaled jack", p.bag)
        p.buy("Bellmetal plate")
        self.assertEqual(p.gold, 40)

    def test_save(self):
        p = party()
        p.seen, p.taken, p.pieces = {"tannery": {(1, 1), (2, 1)}}, {"orchard": {(4, 1)}}, ["Tongue"]
        p.heroes[1].weapon, p.heroes[2].breath = "Twin sickles", 1
        self.assertTrue(heroes.save_game(p))
        q = heroes.load_game()
        self.assertEqual((q.to_dict(), q.seen, q.taken), (p.to_dict(), p.seen, p.taken))
        for broken in ("{oops", "[]", "{}"):
            with open(heroes.SAVE_FILE, "w") as f:
                f.write(broken)
            self.assertIsNone(heroes.load_game())
        os.remove(heroes.SAVE_FILE)


class Battles(unittest.TestCase):
    def setUp(self):
        random.seed(1)
        self.party = party()
        for h in self.party.heroes:
            h.add_xp(400)
            h.breath = h.breath_max()
        self.b = Battle(self.party, ["muffling", "muffling", "tin_sentry"])

    def near(self, f, monster, col, row):
        monster.col, monster.row = col, row
        self.b.blocked = set()

    def test_walk(self):
        f = turn_of(self.b, "Warden")
        reach = self.b.reachable(f)
        self.assertTrue(reach and max(reach.values()) <= f.move and not set(reach) & self.b.blocked)
        self.assertFalse(any((o.col, o.row) in reach for o in self.b.standing()))
        square = next(s for s, n in reach.items() if n == 3)
        self.b.walk(f, square)
        self.assertEqual(((f.col, f.row), f.steps), (square, f.move - 3))

    def test_strike(self):
        f, sentry = turn_of(self.b, "Warden"), self.b.fighters[-1]
        self.assertEqual(self.b.enemies_in_reach(f), [])
        self.near(f, sentry, f.col + 1, f.row)
        self.assertEqual(self.b.enemies_in_reach(f), [sentry])
        hits = 0
        for _ in range(4000):
            sentry.hp = sentry.hp_max
            hits += "hits for" in self.b.strike(f, sentry)[0] or sentry.hp < sentry.hp_max
        self.assertAlmostEqual(hits / 4000, (21 - (sentry.guard - f.attack)) / 20, delta=.03)
        self.assertEqual(self.b.enemies_in_reach(f), [])     # one strike a turn

    def test_every_spell(self):
        sentry = self.b.fighters[-1]
        for name, spell in world.SPELLS.items():
            f = turn_of(self.b, spell["job"])
            f.hero.breath = f.hero.breath_max()
            self.near(f, sentry, f.col + 2, f.row)
            sentry.hp, sentry.stunned, self.party.heroes[0].hp = sentry.hp_max, 0, 5
            targets = self.b.spell_targets(f, name)
            self.assertTrue(targets, name)
            breath = f.hero.breath
            self.b.cast(f, name, sentry if sentry in targets else targets[0])
            self.assertEqual(f.hero.breath, breath - spell["cost"])
            self.assertEqual(self.b.spell_targets(f, name), [], "one spell a turn")
            if spell["kind"] in ("bolt", "blast", "ring"):
                self.assertLess(sentry.hp, sentry.hp_max, name)
            elif spell["kind"] == "heal":
                self.assertGreater(self.party.heroes[0].hp, 5)
            elif spell["kind"] == "stun":
                self.assertEqual(sentry.stunned, 2)
            else:
                self.assertEqual(self.b.guard_of(f), f.guard + 2)

    def test_dazzled_monsters_miss_two_turns(self):
        sentry = self.b.fighters[-1]
        sentry.stunned = 2
        acted = []
        for _ in range(len(self.b.order) * 3):
            self.b.next_turn()
            acted.append(self.b.active is sentry)
        self.assertIn(sum(acted), (1, 2))
        self.assertEqual(sentry.stunned, 0)

    def test_flee(self):
        f = turn_of(self.b, "Thornblade")
        fled = 0
        for _ in range(3000):
            self.b.result = None
            self.b.flee(f)
            fled += self.b.result == "fled"
        self.assertAlmostEqual(fled / 3000, (21 - (11 - f.hero.bonus("Grace"))) / 20, delta=.04)
        boss = Battle(self.party, ["vatmother"], boss=True)
        boss.flee(turn_of(boss, "Thornblade"))
        self.assertIsNone(boss.result)

    def test_monsters_come_and_the_battle_ends(self):
        for seed in range(30):
            random.seed(seed)
            b = Battle(party(), ["inkhound", "inkhound", "reedjack"])
            for _ in range(2000):
                if b.result:
                    break
                if b.active.side == "monster":
                    b.monster_turn(b.active)
                    spots = [(o.col, o.row) for o in b.standing()]
                    self.assertEqual(len(spots), len(set(spots)))
                b.next_turn()
            self.assertEqual(b.result, "lost")


class Screens(unittest.TestCase):
    def test_town(self):
        a = app()
        a.party.heroes[0].hp = 0
        a.screen.key("1")
        self.assertEqual((a.party.heroes[0].hp, a.party.gold), (18, world.START_GOLD - world.INN_PRICE))
        a.party.gold = 2
        a.screen.key("1")
        self.assertEqual(a.party.gold, 2)
        a.screen.key("6")
        self.assertIsInstance(a.screen, TownScreen)
        a.party.pieces = ["Tongue", "Yoke"]
        a.screen.key("6")
        self.assertEqual(a.screen.place, "observatory")

    def test_shop_and_gear_by_keyboard(self):
        a = app()
        a.party.gold = 200
        a.screen.key("2")
        a.screen.key("5")
        self.assertIn("Tower hammer", a.party.bag)
        a.screen.key("Escape")
        a.screen.key("3")
        a.screen.key("Down")
        a.screen.key("Return")
        self.assertEqual(a.party.heroes[0].weapon, "Tower hammer")
        a.screen.click(16 + 234 * 2 + 10, art.CARDS_Y + 10)
        self.assertEqual(a.screen.active_hero, 2)
        a.party.heroes[0].hp = 3
        a.screen.key("c")
        self.assertGreater(a.party.heroes[0].hp, 3)
        a.screen.key("Escape")
        self.assertEqual(heroes.load_game().heroes[0].weapon, "Tower hammer")

    def test_walls_block_and_leaving_only_at_the_entrance(self):
        a = app()
        a.screen.key("4")
        s = a.screen
        s.key("Left")
        s.key("Up")
        self.assertEqual((s.x, s.y), (1, 1))
        s.key("Right")
        s.key("Up")
        s.key("l")
        self.assertIs(a.screen, s)
        s.key("Down")
        s.key("l")
        self.assertIsInstance(a.screen, TownScreen)

    def fight_result(self, result, place="tannery", boss=False):
        a = app()
        a.party.gold = 100
        s = a.screen = ExploreScreen(a, place)
        s.before, spot = (s.x, s.y), next((x, y) for y, r in enumerate(s.map) for x, w in enumerate(r) if w == ("X" if boss else "m"))
        s.x, s.y = spot
        s.arrive()
        self.assertIsInstance(a.screen, BattleScreen)
        a.screen.battle.result = result
        a.screen.finish()
        return a, s, spot

    def test_after_battles(self):
        a, s, spot = self.fight_result("won")
        self.assertTrue(a.screen is s and spot in s.taken and a.party.heroes[0].xp > 0)
        a, s, spot = self.fight_result("fled")
        self.assertTrue(a.screen is s and spot not in s.taken and (s.x, s.y) == s.before)
        a, s, spot = self.fight_result("lost")
        self.assertTrue(isinstance(a.screen, TownScreen) and a.party.gold == 50 and len(a.party.alive()) == 4 and spot not in s.taken)
        a, s, spot = self.fight_result("won", boss=True)
        self.assertEqual((a.party.pieces, a.heard["bell"]), (["Tongue"], 1))

    def test_ending(self):
        a = app()
        a.party.pieces = ["Tongue", "Yoke"]
        s = a.screen = ExploreScreen(a, "observatory")
        s.after_fight("won", (6, 7), True)
        self.assertIsInstance(a.screen, EndingScreen)
        self.assertEqual(len(heroes.load_game().pieces), 3)
        a.screen.click(5, 5)
        self.assertIsInstance(a.screen, TitleScreen)

    def test_new_game_asks_before_replacing_a_save(self):
        a = app()
        a.party.gold = 777
        heroes.save_game(a.party)
        t = a.screen = TitleScreen(a)
        t.key("1")
        self.assertTrue(a.screen is t and t.warned and heroes.load_game().gold == 777)
        t.key("3")
        self.assertEqual(a.party.gold, 777)
        t = a.screen = TitleScreen(a)
        t.key("1")
        t.key("1")
        self.assertEqual(a.party.gold, world.START_GOLD)

    def test_rolling_heroes(self):
        a, made = app(), []
        s = a.screen = MakePartyScreen(a, made.extend)
        for k in ("2", "M", "i", "m", "space", "A", "Return", "1", "Return", "3", "Return", "4", "Return"):
            s.key(k)
        self.assertEqual([h.name for h in made], ["Mim A", "Fenn Sallow", "Brother Tam", "Isket Rue"])

    def test_whole_game(self):
        random.seed(11)
        a = app()
        self.assertEqual(player.Player(a, a.wait).play(), "finished")
        silent = {"bump", "music"} - set(a.heard)
        self.assertEqual({"step", "door", "chest", "hit", "miss", "spell", "heal", "fall", "bell"} - set(a.heard), set(), silent)


if __name__ == "__main__":
    unittest.main()
