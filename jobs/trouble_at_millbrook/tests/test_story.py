"""The story maker's own checks, without an AI."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import specialists  # noqa: E402
import story_maker  # noqa: E402

WORLD = (story_maker.MILLBROOK / "world.md").read_text()
ROUTE = (("town hall", "talk"), ("tavern", "search"), ("forest road", "fight"), ("old ruins", "puzzle"), ("dungeon gate", "sneak"), ("deepest chamber", "fight"))


def plan():
    tasks = [{"number": i, "title": f"Task {i}", "place": place, "asked_by": "Ann" if i == 1 else "none", "why_now": "because", "goal": "go", "obstacle": kind,
              "obstacle_is": "a thing", "other_way": "round it", "needs": [f"clue {i - 1}"] if i > 1 else [], "gives": [f"clue {i}"] if i < 6 else []}
             for i, (place, kind) in enumerate(ROUTE, 1)]
    return {"title": "T", "idea": "I", "start": "S", "twist": "W", "ending": "E",
            "villain": {"name": "V", "what": "w", "wants": "w", "why": "y", "weakness": "k"},
            "people": [{"name": name, "job": "j", "place": "tavern", "wants": "w", "secret": "none"} for name in ("Ann", "Bo", "Cy", "Di")], "tasks": tasks}


class Checks(unittest.TestCase):
    def wrong(self, change):
        one = copy.deepcopy(plan())
        change(one)
        return " ".join(story_maker.problems(one, WORLD))

    def test_a_good_plan(self):
        self.assertEqual(story_maker.problems(plan(), WORLD), [])
        self.assertIn("### 6. Task 6 (deepest chamber)", story_maker.in_words(plan()))

    def test_what_is_refused(self):
        for change, words in (
                (lambda p: p["tasks"][3].update(needs=["a key"]), 'needs "a key"'),
                (lambda p: p["tasks"][3].update(needs=["clue 5"]), 'needs "clue 5"'),
                (lambda p: p["tasks"][2].update(place="the moon"), "not a place in the world"),
                (lambda p: p["tasks"][0].update(place="lake shore"), "first task must be in the town"),
                (lambda p: p["tasks"][5].update(place="tavern"), "last task must be in the dungeon"),
                (lambda p: p["tasks"].pop(), "6 to 8 tasks"),
                (lambda p: p["tasks"][2].update(asked_by="Zed"), "not one of the people"),
                (lambda p: p["tasks"][2].update(obstacle="war"), "obstacle must be one of"),
                (lambda p: p["tasks"][2].update(gives=["dust"]), "Nothing that task 3 gives"),
                (lambda p: p["tasks"][3].update(gives=["clue 4", "Clue  1"]), 'Task 4 gives "Clue  1", but the heroes already have that'),
                (lambda p: p["tasks"][2].pop("goal"), "Every task must have"),
                (lambda p: p["people"].pop(), "4 to 6 people"),
                (lambda p: p["people"][0].update(place="old crypt"), "not a place in the town"),
                (lambda p: p["villain"].pop("weakness"), "no \"weakness\""),
                (lambda p: p.pop("twist"), '"twist" is missing')):
            with self.subTest(words):
                self.assertIn(words, self.wrong(change))

    def test_reading_answers(self):
        self.assertEqual(story_maker.read_plan('Here:\n```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(story_maker.read_plan('{"a": 1}'), {"a": 1})
        for bad in ("", "no plan", "```json\n{\n```", "```json\n[1]\n```"):
            with self.assertRaises(ValueError):
                story_maker.read_plan(bad)

    def test_the_checker_must_prove_it(self):
        good = "\n".join(f"{label}: task 2, \"words\"" for label in story_maker.QUESTIONS)
        for verdict in ("\n\nPROBLEMS:\nPASS", "\n**PROBLEMS:** PASS"):
            self.assertTrue(story_maker.passes(good + verdict))
        self.assertTrue(story_maker.passes(good.replace("TWIST HINTS:", "1. **TWIST HINTS:**") + "\nPROBLEMS:\nPASS"))
        self.assertFalse(story_maker.passes("PASS"))
        self.assertFalse(story_maker.passes(good + "\nPROBLEMS:\n1. Task 2 is dull."))
        for word in ("MISSING", "WRONG, he knows", "**MISSING**"):
            bad = good.replace('VILLAIN: task 2, "words"', f"VILLAIN: {word}") + "\nPROBLEMS:\nPASS"
            self.assertFalse(story_maker.passes(bad))
            self.assertEqual([one.split(":")[0] for one in story_maker.unproven(bad)], ["VILLAIN"])
        role = specialists.load_specialist("story_checker")["instructions"]
        for label in story_maker.QUESTIONS:
            self.assertIn(f"\n{label}: ", role)

    def test_the_roles_exist(self):
        for role in ("story_planner", "quest_writer", "story_checker"):
            self.assertGreater(len(specialists.load_specialist(role)["instructions"]), 300)

    def test_a_whole_run(self):
        """With a pretend AI: a bad plan is sent back, the checker's problems too, and a stopped story carries on."""
        bad = plan()
        bad["tasks"][3]["needs"] = ["a key"]
        asked, stop = [], [True]

        def pretend(settings, spec, system, user, label):
            asked.append(spec["file"])
            if len(asked) == 6 and stop[0]:
                raise specialists.Stop("stopped")
            answers = {"story_planner": json.dumps(bad if len(asked) == 1 else plan()), "story_checker": "1. Task 2 is dull.", "quest_writer": "Words."}
            return answers[spec["file"]], {"cut_off": False, "seconds": 1}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(specialists, "ask", pretend), mock.patch("builtins.print"), \
                mock.patch.object(specialists, "unload_model"):
            words = ["--jobs", folder]
            self.assertEqual(specialists.main([*words, "new", "s", "Surprise me.", "--recipe", "millbrook_story"]), 1)
            self.assertEqual(specialists.open_job(Path(folder), "s").state["phase"], "story_words")
            stop[0] = False
            self.assertEqual(specialists.main([*words, "continue", "s"]), 0)
            job = specialists.open_job(Path(folder), "s")
            self.assertEqual((job.state["phase"], len(job.state["steps"])), ("done", 7))
            self.assertIn("# What the player reads", job.text("story.md"))
            specialists.main([*words, "status"])
        self.assertEqual(asked, ["story_planner"] * 2 + ["story_checker", "story_planner"] + ["quest_writer"] * 4)


if __name__ == "__main__":
    unittest.main()
