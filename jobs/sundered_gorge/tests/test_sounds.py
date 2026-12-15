"""Step 8: the sounds."""
import re
import unittest
from pathlib import Path

import sounds


class TheSounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = sounds.make_all()

    def test_all_are_made_and_none_is_silent_or_too_loud(self):
        self.assertEqual(set(self.made), set(sounds.NAMES))
        for name, samples in self.made.items():
            self.assertTrue(0.05 < max(map(abs, samples)) < 0.5, name)

    def test_they_start_and_end_quietly_so_they_do_not_tick(self):
        for name, samples in self.made.items():
            self.assertLess(max(abs(samples[0]), abs(samples[-1])), 0.03, name)

    def test_every_sound_a_screen_plays_exists(self):
        used = set()
        for path in Path(sounds.__file__).parent.glob("*.py"):
            if path.name not in ("soundkit.py", "sounds.py"):
                used.update(re.findall(r'(?:\.play\(|loop = )"(\w+)"', path.read_text()))
        self.assertGreater(len(used), 5)
        self.assertLessEqual(used, set(sounds.NAMES))


if __name__ == "__main__":
    unittest.main()
