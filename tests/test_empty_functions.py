"""The code check finds functions left empty, from the last stage on."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import codecheck  # noqa: E402
import specialists  # noqa: E402

GAME = '''
class Game:
    def __init__(self):
        pass

    def move(self, event):
        """Move the basket."""
        pass

    def click(self, event):
        ...

    def tick(self):
        self.x = 1
'''

BASE = '''
class Shape:
    def draw(self):
        pass

class Ball(Shape):
    def draw(self):
        print("ball")

def nothing():
    pass
'''


class EmptyFunctions(unittest.TestCase):
    def test_finds_empty_methods(self):
        found = codecheck.empty_functions(GAME)
        self.assertEqual(len(found), 2)
        self.assertIn("`Game.move`", found[0])
        self.assertIn("`Game.click`", found[1])

    def test_skips_dunder_and_base_classes(self):
        found = codecheck.empty_functions(BASE)
        self.assertEqual(len(found), 1)
        self.assertIn("`nothing`", found[0])
        self.assertEqual(codecheck.empty_functions(BASE, {"Shape"}), found)

    def test_bad_code_gives_nothing(self):
        self.assertEqual(codecheck.empty_functions("def (:"), [])

    def test_only_from_the_last_stage(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "game.py"
            path.write_text(GAME)
            self.assertIsNone(specialists.check_code(path))
            result = specialists.check_code(path, empty_too=True)
            self.assertFalse(result["passed"])
            self.assertIn("left empty", result["reason"])
            path.write_text(GAME + "\nprint(missing_name)\n")
            result = specialists.check_code(path, empty_too=True)
            self.assertIn("crash", result["reason"])

    def test_last_stage_or_later(self):
        class Job:
            state = {"stages": ["a", "b", "c"], "stage": 1}
        self.assertFalse(specialists.last_stage_or_later(Job))
        Job.state["stage"] = 2
        self.assertTrue(specialists.last_stage_or_later(Job))
        Job.state["stage"] = 3
        self.assertTrue(specialists.last_stage_or_later(Job))
        Job.state = {"stages": [], "stage": 0}
        self.assertFalse(specialists.last_stage_or_later(Job))


if __name__ == "__main__":
    unittest.main()
