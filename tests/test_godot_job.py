"""Runs a whole Godot job with a pretend AI (fixed answers), in a scratch folder: plan, look, two stages with a
mistake to fix, review, lessons. Also checks that Python jobs still work the same way.

    python -X utf8 tests/test_godot_job.py         (needs Godot; no AI model is used; about a minute)
"""
import re
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HOME), str(HOME / "tests")]
import specialists as S  # noqa: E402
from test_godot import BALL, MAIN  # noqa: E402

rules = (S.RULES / "godot_games.md").read_text()
artist = S.load_specialist("artist_godot")["instructions"]
SAMPLE = re.search(r"```gdscript\n(extends Node2D.*?)```", artist, re.S).group(1)       # the artist's own example must work
PLAN = """## Summary
Catch the ball.

## Files
- main.gd: the game.
- ball.gd: the ball. Has: `speed`.
- sounds.gd: sound.

## Things that change
The score.

## Stage 1: The ball
Files: ball.gd, main.gd
The ball falls.

## Stage 2: Colours
Files: main.gd
A new background.

## Checklist
1. The ball falls.
"""
LOOK = f"""## Style
Night.

## Sounds
```python
SOUNDS = {{"catch": [("tone", 440, 0.1)], "miss": [("sweep", 400, 100, 0.2)], "music": [("notes", "C4 E4 G4 -", 0.2)]}}
```
- catch: when the ball is caught

## Look sample
```gdscript
{SAMPLE}```
"""
SPACES = MAIN.replace("\t", "    ")                     # models often indent with spaces
GODOT = {
    "planner_godot": [PLAN], "artist_godot": [LOOK],
    "builder_godot": [f"The game.\n\n### FILE: ball.gd\n```gdscript\n{BALL}```\n\n### FILE: res://main.gd\n```gdscript\n"
                      + SPACES.replace("new_ball()\n    show_score()\n\n\nfunc new", "new_ball()\n    show_scores()\n\n\nfunc new") + "```\n",
                      "NEED FILES: ball.gd",
                      'New colour.\n\n### FILE: main.gd\n<<<<<<< SEARCH\n    draw_rect(Rect2(0, 0, 960, 640), Color("#101828"))\n=======\n'
                      '    draw_rect(Rect2(0, 0, 960, 640), Color("#14532d"))\n>>>>>>> REPLACE\n'],
    "fixer_godot": ["Wrong name.\n\n### FILE: main.gd\n<<<<<<< SEARCH\n\tshow_scores()\n=======\n\tshow_score()\n>>>>>>> REPLACE\n"],
    "reviewer_godot": ["## Play log\nFine.\n\n## Problems\nNone.\n\nVERDICT: PASS"],
    "lesson_writer": ["1. Check that every function you call exists. (from: show_scores)", "No new lessons."],
}
TK = '''import tkinter as tk
root = tk.Tk()
canvas = tk.Canvas(root, width=300, height=200, bg="navy")
canvas.pack()
ball = canvas.create_oval(0, 90, 20, 110, fill="yellow")
def tick():
    canvas.move(ball, 1, 0)
    root.after(16, tick)
tick()
root.mainloop()
'''
PYTHON = {
    "planner": ["## Summary\nA ball.\n\n## Stage 1: Ball\nMove it.\n\n## Checklist\n1. It moves."],
    "artist": ['## Sounds\n```python\nSOUNDS = {"hit": [("tone", 440, 0.1)]}\n```\n\n## Look sample\n```python\n' + TK + "```"],
    "builder": ["The ball.\n\n```python\n" + TK + "```"],
    "reviewer": ["## Problems\nNone.\n\nVERDICT: PASS"], "lesson_writer": ["No new lessons."],
}
used = {}


def pretend(settings, spec, system, user, label):
    queue = answers[Path(settings["live"]).parent.name][spec["file"]]
    used.setdefault(spec["file"], []).append(system + user)
    return queue.pop(0), {"seconds": 1, "prompt_tokens": 1, "answer_tokens": 1, "cut_off": False}


answers = {"godot_job": GODOT, "python_job": PYTHON}
ORIGINAL_ASK, S.ask = S.ask, pretend


class Jobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="test_godot_job_")
        cls.jobs = Path(cls.tmp.name)
        cls.training, S.teaching.TRAINING = S.teaching.TRAINING, cls.jobs / "training"      # keep pretend steps out of the real record

        def run(item):
            job = S.new_job(item[0], "Make a game where you catch a ball.", item[1], "none", cls.jobs)
            S.advance(job, S.load_settings(S.SETTINGS_FILE))
            return job
        with ThreadPoolExecutor(2) as pool:
            cls.godot, cls.python = pool.map(run, [("godot_job", "godot_game"), ("python_job", "tkinter_game")])

    @classmethod
    def tearDownClass(cls):
        S.teaching.TRAINING = cls.training
        cls.tmp.cleanup()

    def test_godot_job(self):
        job, log = self.godot, self.godot.text("progress.log")
        self.assertEqual(job.state["phase"], "done", log)
        self.assertIn("Artist: done", log)
        self.assertIn("asked to see ball.gd", log)
        self.assertEqual(len(job.state["problems"]), 1, job.state["problems"])       # only the planted mistake
        self.assertIn("show_scores", job.state["problems"][0]["error"])
        self.assertEqual(job.text("lessons_so_far.md"), "- Check that every function you call exists.\n")
        self.assertNotIn("Lessons from earlier stages", used["builder_godot"][0])
        self.assertIn("Check that every function you call exists.", used["builder_godot"][1])
        game = job.dir / "game"
        for name in ("project.godot", "main.tscn", "main.gd", "ball.gd", "sounds.gd", "sounds/catch.wav"):
            self.assertTrue((game / name).exists(), name)
        self.assertFalse(list(game.glob("specialists_*")), "the tester must stay out of the real game")
        self.assertNotIn("Tester", (game / "project.godot").read_text())
        self.assertIn("#14532d", (game / "main.gd").read_text())
        self.assertIn("#14532d", job.text("play_log.txt"))
        self.assertEqual(job.state["play_file"], str(game / "project.godot"))
        self.assertIn("Play button", job.text("summary.md"))
        for picture in ("look.png", "screenshot.png"):
            self.assertTrue((job.dir / picture).exists(), picture)
        self.assertIn(rules[:200], used["builder_godot"][0])
        self.assertIn('Sounds.play("jump")', used["builder_godot"][0])
        self.assertNotIn("tkinter", "".join(t for k, v in used.items() if k.endswith("_godot") for t in v))

    def test_python_job_unchanged(self):
        self.assertEqual(self.python.state["phase"], "done", self.python.text("progress.log"))
        self.assertEqual(self.python.state["problems"], [])
        self.assertTrue((self.python.dir / "screenshot.png").exists())

    def test_which_ai(self):
        """The Godot specialists use the AI chosen for big games, unless they are given one of their own."""
        asked = []
        real, S.receive = S.receive, lambda settings, payload, label: asked.append(payload["model"])
        fresh, S.fresh_start = S.fresh_start, lambda settings: None
        S._capabilities.update({"coder": set(), "main": set(), "own": set()})
        try:
            for chosen in ({"builder_multi": "coder"}, {"builder_multi": "coder", "builder_godot": "own"}, {}):
                ORIGINAL_ASK({"model": "main", "models": chosen, "context": 32768}, S.load_specialist("builder_godot"), "s", "u", "l")
        finally:
            S.receive, S.fresh_start = real, fresh
        self.assertEqual(asked, ["coder", "own", "main"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
