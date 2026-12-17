"""Step 5: the cave maps. Every lair added later goes in LEVELS and gets the same checks."""
import re
import unittest

import level
import rules_tables as rules
import treasure
from level import DOORS, JAMMED, LOCKED, ROCK, SECRET, TRAP, WAY_IN, WAYS
from lairs import LAIRS, OTHERS
from warrens import WARRENS

LEVELS = (*(level for level, _ in LAIRS), *OTHERS)


class EveryLevel(unittest.TestCase):
    def each(self):
        for cave in LEVELS:
            with self.subTest(cave.name):
                yield cave

    def test_the_map_is_drawn_properly(self):
        for cave in self.each():
            self.assertEqual({len(row) for row in cave.rows}, {cave.width})
            self.assertLessEqual(set("".join(cave.rows)), set("#.ETDJLS~"))
            self.assertTrue(len(cave.squares(WAY_IN)) == 1 or cave.start in cave.stairs)
            for x, y in cave.squares("".join(set("".join(cave.rows)) - {ROCK})):      # a rock border all round
                self.assertTrue(0 < x < cave.width - 1 and 0 < y < cave.height - 1, (x, y))

    def test_every_square_can_be_reached(self):
        for cave in self.each():
            everything = set(cave.squares("".join(set("".join(cave.rows)) - {ROCK})))
            self.assertEqual(cave.reach(shut=""), everything)

    def test_doors_stand_between_two_walls_and_lead_somewhere(self):
        for cave in self.each():
            for x, y in cave.squares(DOORS):
                solid = [cave.tile(x + dx, y + dy) == ROCK for dx, dy in WAYS]
                self.assertIn(solid, ([True, False] * 2, [False, True] * 2), (x, y))

    def test_rooms(self):
        for cave in self.each():
            taken = {}
            for room in cave.rooms.values():
                left, top, right, bottom = room.corners
                for spot in [(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)]:
                    self.assertNotIn(spot, taken, room.name)
                    self.assertNotEqual(cave.tile(*spot), ROCK, (room.name, spot))
                    self.assertEqual(cave.room_at(*spot), room)
                    taken[spot] = room.name
                self.assertGreater(len(room.arrive), 20)
            for x, y in cave.squares("."):                   # any wide-open space belongs to a named room
                block = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
                if all(cave.tile(*spot) != ROCK for spot in block):
                    self.assertTrue(all(spot in taken for spot in block), (x, y))

    def test_what_is_inside(self):
        for cave in self.each():
            for group in cave.groups:
                self.assertIn(group.room, cave.rooms)
                left, top, right, bottom = cave.rooms[group.room].corners
                self.assertLessEqual(group.count, (right - left + 1) * (bottom - top + 1))
            for thing in cave.things:
                self.assertEqual(cave.tile(*thing.at), ".", thing)
            self.assertEqual(sorted(cave.traps), sorted(cave.squares(TRAP)))
            for trap in cave.traps.values():
                self.assertGreater(rules.roll(trap.damage), 0)
            for find in cave.finds:
                self.assertTrue(find.where in cave.rooms or cave.tile(*find.where) == ".", find)
                if find.look:                                # it lies where it is found
                    self.assertIn(find.look, treasure.PAINT)
                    spot = tuple(int(n) for n in find.at)
                    self.assertTrue(spot == find.where or cave.room_at(*spot).name == find.where, find)
            for wander in cave.wandering:
                self.assertTrue(re.fullmatch(r"\d+d\d+([+-]\d+)?", wander.count))
                self.assertTrue(wander.home in cave.rooms or wander.home is None and wander.look)

    def test_outside_is_rock(self):
        for cave in self.each():
            for spot in ((-1, 0), (0, -1), (cave.width, 0), (0, cave.height)):
                self.assertEqual(cave.tile(*spot), ROCK)


class TheWarrens(unittest.TestCase):
    def rooms(self, **how):
        return {room.name for spot in WARRENS.reach(**how) if (room := WARRENS.room_at(*spot))}

    def squares(self, *names):
        return {spot for spot in WARRENS.reach(shut="") if (r := WARRENS.room_at(*spot)) and r.name in names}

    def test_without_a_thief_only_the_extras_are_out_of_reach(self):
        self.assertEqual(set(WARRENS.rooms) - self.rooms(), {"the junk store", "the hidden hole"})

    def test_three_ways_to_the_chief(self):
        den, bones = self.squares("the big den"), self.squares("the bone hall")
        self.assertIn("the chief's den", self.rooms(without=bones))                       # through the den
        self.assertIn("the chief's den", self.rooms(without=den))                         # through the jammed door
        self.assertNotIn("the chief's den", self.rooms(without=den, shut=JAMMED + LOCKED + SECRET))
        self.assertNotIn("the chief's den", self.rooms(without=den | bones))
        self.assertIn("the chief's den", self.rooms(without=den | bones, shut=JAMMED + LOCKED))   # the crawl

    def test_the_party_starts_looking_into_the_cave(self):
        dx, dy = WAYS[WARRENS.facing]
        x, y = WARRENS.start
        self.assertNotEqual(WARRENS.tile(x + dx, y + dy), ROCK)
        self.assertEqual(level.WAY_NAMES[WARRENS.facing], "north")


if __name__ == "__main__":
    unittest.main()
