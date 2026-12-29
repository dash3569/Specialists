"""Every program file the window needs is in the Windows installer's list (a missing one means Specialists won't start)."""
import re
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent


class Installer(unittest.TestCase):
    def test_every_imported_file_is_listed(self):
        listed = set(re.findall(r'^Source: "\.\.\\(\w+)\.py"', (HOME / "windows" / "specialists.iss").read_text(encoding="utf-8"), re.M))
        todo, seen = ["specialists_window", "specialists"], set()
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            text = (HOME / f"{name}.py").read_text(encoding="utf-8")
            todo += [n for n in re.findall(r"^\s*(?:import|from) (\w+)", text, re.M) if (HOME / f"{n}.py").exists()]
        self.assertIn("storyteller", seen)
        self.assertEqual(seen - listed, set())


if __name__ == "__main__":
    unittest.main()
