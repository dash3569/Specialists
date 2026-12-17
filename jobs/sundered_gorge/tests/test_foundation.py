"""Step 1: the files every later step stands on."""
import ast
import os
import re
import unittest
from pathlib import Path
from unittest import mock

import license_text
import pixels
import theme
import title_art

GAME = Path(license_text.__file__).resolve().parent
RULES = GAME.parents[2] / "references" / "rpg_rules"
DRAWS = {"window.py"}                # the only files allowed to import tkinter


class Files(unittest.TestCase):
    def test_rules_and_license_are_unchanged_copies(self):
        for name in ("rules_tables.py", "OGL.txt"):
            self.assertEqual((GAME / name).read_bytes(), (RULES / name).read_bytes(), name)
        self.assertEqual((GAME / "soundkit.py").read_bytes(), (GAME.parents[2] / "tools" / "soundkit.py").read_bytes())

    def test_only_drawing_files_use_tkinter_and_nothing_needs_installing(self):
        allowed = {"array", "base64", "collections", "copy", "json", "functools", "heapq", "pathlib", "math", "os", "random", "re", "sys", "textwrap", "time", "soundkit"}
        own = {p.stem for p in GAME.glob("*.py")}
        for path in set(GAME.glob("*.py")) - {GAME / "soundkit.py"}:         # the kit has its own rules
            for node in ast.walk(ast.parse(path.read_text())):
                names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                         else [node.module] if isinstance(node, ast.ImportFrom) else [])
                for name in names:
                    top = name.split(".")[0]
                    if top == "tkinter":
                        self.assertIn(path.name, DRAWS)
                    else:
                        self.assertIn(top, allowed | own, f"{path.name} imports {name}")

    def test_no_trademarks_in_the_game(self):
        for path in GAME.glob("*.py"):
            self.assertIsNone(re.search(r"osric|dungeons\s*(&|and)\s*dragons|\bd&d\b|\btsr\b|wizards of the coast",
                                        path.read_text(), re.I), path.name)


class License(unittest.TestCase):
    def test_the_whole_license_is_on_the_screen(self):
        shown = " ".join(" ".join(license_text.credit_lines(100)).split())
        self.assertIn(" ".join((RULES / "OGL.txt").read_text(encoding="utf-8").split()), shown)

    def test_lines_fit(self):
        self.assertLessEqual(max(map(len, license_text.credit_lines(60))), 60)

    def test_missing_file_is_explained(self):
        with mock.patch.object(license_text, "LICENSE_FILE", os.path.join(os.sep, "nowhere", "OGL.txt")):
            self.assertIn("missing", " ".join(license_text.credit_lines(80)))


class Scaling(unittest.TestCase):
    def test_zoom(self):
        self.assertAlmostEqual(theme.zoom_for(1920, 1006), 4 / 3)
        self.assertAlmostEqual(theme.zoom_for(theme.WIDTH, theme.HEIGHT), 1)
        for width, height in ((1920, 1080), (1366, 700), (800, 600), (3840, 2100), (1280, 800)):
            zoom = theme.zoom_for(width, height)
            self.assertLessEqual(zoom * theme.WIDTH, width + 1)
            self.assertLessEqual(zoom * theme.HEIGHT, height + 1)


class Pictures(unittest.TestCase):
    def test_title_picture(self):
        painting, seen = title_art.paint(), []
        while True:
            try:
                seen.append(next(painting))
            except StopIteration as done:
                picture = done.value
                break
        self.assertEqual(seen, sorted(seen))
        self.assertLessEqual(seen[-1], 1)
        self.assertEqual({len(row) for row in picture.rows}, {title_art.WIDTH})
        self.assertGreater(len({c for row in picture.rows for c in row}), 100)
        self.assertGreaterEqual(title_art.WIDTH * theme.PIXEL, theme.WIDTH)
        self.assertEqual(title_art.HEIGHT * theme.PIXEL, theme.HEIGHT)

    def test_ppm_sizes(self):
        picture = pixels.Picture(4, 3, (10, 20, 30))
        picture.put(99, 99, (0, 0, 0))                       # outside: ignored
        for size, wide, high in ((1, 4, 3), (3, 12, 9), (2.5, 10, 8), (0.5, 2, 2)):
            data = picture.ppm(size)
            head = b"P6 %d %d 255\n" % (wide, high)
            self.assertTrue(data.startswith(head))
            self.assertEqual(len(data), len(head) + wide * high * 3)


if __name__ == "__main__":
    unittest.main()
