"""When is the online helper asked, and does it stop at its limits? Everything is pretend: no AI, no Godot, no internet.

    python -X utf8 tests/test_online_helper.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME))
import specialists as S  # noqa: E402

STATS = {"seconds": 1, "prompt_tokens": 1, "answer_tokens": 1, "cut_off": False}
BAD = {"passed": False, "kind": "codecheck", "reason": "pretend failure", "output": "- main.gd line 1: pretend"}
GOOD = {"passed": True, "reason": "ok", "output": ""}
CODE = "Changed.\n\n### FILE: main.gd\n```gdscript\nextends Node2D\n# {}\n```\n"


class Finished(Exception):
    pass


class Online(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="test_online_")
        self.kept = S.ask, S.test, S.online_helper.ask, S.online_helper.find_claude, S.godot_kit.find_godot
        training, S.teaching.TRAINING = S.teaching.TRAINING, Path(self.tmp.name) / "training"     # keep pretend steps out of the real record
        self.addCleanup(setattr, S.teaching, "TRAINING", training)
        S.online_helper.find_claude = lambda: "claude"
        S.godot_kit.find_godot = lambda setting="": Path("godot")
        self.local, self.online, self.lessons, self.lesson = [], [], [], "No new lessons."
        self.local_answer, self.online_answer = CODE.format("local"), CODE.format("online")
        self.passes = lambda job: False
        S.ask = self.pretend_local
        S.online_helper.ask = self.pretend_online
        S.test = lambda job: GOOD if self.passes(job) else BAD
        self.settings = {**S.load_settings(S.SETTINGS_FILE), "online": "claude", "online_per_stage": 2, "online_per_game": 10}

    def tearDown(self):
        S.ask, S.test, S.online_helper.ask, S.online_helper.find_claude, S.godot_kit.find_godot = self.kept
        self.tmp.cleanup()

    def pretend_local(self, settings, spec, system, user, label):
        if "Lesson writer" in label:
            self.lessons.append(user)
            if isinstance(self.lesson, Exception):
                raise self.lesson
            return self.lesson, STATS
        if "stage 3" in label:
            self.last_system = system
            raise Finished
        self.local.append(user)
        return self.local_answer, STATS

    def pretend_online(self, system, user, model, **more):
        self.online.append(user)
        if isinstance(self.online_answer, Exception):
            raise self.online_answer
        return self.online_answer, STATS

    def job(self, **state):
        folder = Path(self.tmp.name) / "game_job"
        (folder / "game").mkdir(parents=True)
        (folder / "request.md").write_text("A farm game.")
        (folder / "plan.md").write_text("## Files\nmain.gd: the game.\n")
        (folder / "problem.txt").write_text("- main.gd line 1: pretend")
        (folder / "game" / "main.gd").write_text("extends Node2D\n")
        stages = [{"title": f"Part {n}", "text": f"Files: main.gd\nDETAILS-{n}"} for n in (1, 2, 3)]
        (folder / "job.json").write_text(json.dumps({
            "recipe": "godot_game", "pause": "none", "phase": "fix", "stages": stages, "stage": 1, "fixes": 0, "fix_for": "stage",
            "review_round": 0, "step": 0, "problems": [], "steps": [], **state}))
        return S.Job(folder)

    def test_only_after_all_local_tries_then_stops_at_the_limit(self):
        job = self.job()
        S.advance(job, self.settings)
        self.assertEqual((len(self.local), len(self.online)), (job.recipe["max_fixes"], 2))
        self.assertEqual((job.state["phase"], job.state["stage"]), ("stuck", 1))
        self.assertIn("DETAILS-2", self.local[0])
        self.assertIn("DETAILS-2", self.online[0])

    def test_a_good_answer_carries_on_with_the_local_ai(self):
        self.passes = lambda job: "# online" in job.code()
        job = self.job()
        self.assertRaises(Finished, S.advance, job, self.settings)
        self.assertEqual(len(self.online), 1)
        self.assertEqual((job.state["phase"], job.state["stage"]), ("build", 2))

    def test_a_review_problem_asks_online_before_it_is_skipped(self):
        reviewing = {"fix_for": "review", "review_round": 1, "todo": ["The cow never moves."], "todo_from": "The reviewer:",
                     "todo_kind": "review", "todo_total": 1}
        for online, helped in ((CODE.format("online"), True), (S.online_helper.Unavailable("no internet"), False)):
            with self.subTest(helped=helped):
                self.online.clear()
                self.online_answer = online
                self.passes = lambda job: "# online" in job.code()
                job = self.job(**reviewing, fixes=6)
                (job.dir / S.BEFORE_FIX).write_text(json.dumps(job.files()))
                real, S.next_problem = S.next_problem, self.stop_here
                try:
                    self.assertRaises(Finished, S.advance, job, self.settings)
                finally:
                    S.next_problem = real
                self.assertEqual(len(self.online), 1)
                self.assertEqual("# online" in job.code(), helped)
                self.assertEqual("The cow never moves." in job.state.get("unresolved", ""), not helped)
                self.tmp.cleanup()

    def stop_here(self, job):
        raise Finished

    def test_online_steps_are_not_training_material(self):
        self.passes = lambda job: "# online" in job.code()
        self.assertRaises(Finished, S.advance, self.job(), self.settings)
        kept = S.teaching.read_steps()
        self.assertEqual(len(kept), 6)
        self.assertFalse([k for k in kept if "# online" in k["answer"]])

    def test_online_fixes_reach_the_lesson_writer(self):
        self.online_answer = CODE.format("online").replace("Changed.", "ONLINE-REASON.")
        job = self.job(problems=[{"stage": 2, "found_by": "test", "problem": "first", "error": "e"}])
        S.advance(job, self.settings)
        fixes = [f for p in job.state["problems"] for f in p.get("fixes", [])]
        self.assertEqual(fixes.count("ONLINE-REASON."), 2)
        self.assertEqual(len(job.state["problems"]), 1 + job.recipe["max_fixes"] + 2)      # every failed test is kept
        self.assertTrue(all(len(p.get("fixes", [])) <= 1 for p in job.state["problems"]))  # each fix beside its own problem
        self.local.clear()
        job.state["phase"] = "lessons"
        S.advance(job, self.settings)
        self.assertIn("ONLINE-REASON.", self.lessons[-1])

    def test_a_stage_teaches_the_next_one(self):
        self.passes = lambda job: "# online" in job.code()
        self.lesson = "\n".join(f"{n}. Rule number {n} is a good rule. (from: x)" for n in range(1, 6))
        job = self.job(problems=[{"stage": 2, "found_by": "test", "problem": "first", "error": "e"}])
        (job.dir / "lessons_so_far.md").write_text("".join(f"- Older rule number {n}.\n" for n in range(12)))
        self.assertRaises(Finished, S.advance, job, self.settings)
        self.assertIn("Last fix, after which it worked: Changed.", self.lessons[0])
        self.assertEqual(self.lessons[0].count("after which it worked"), 1)
        rules = job.text("lessons_so_far.md").splitlines()
        self.assertEqual((len(rules), rules[-1]), (12, "- Rule number 3 is a good rule."))
        self.assertIn("Rule number 3 is a good rule.", self.last_system)
        self.assertFalse(S.Job(job.dir).state["lessons_due"])

    def test_lesson_trouble_never_stops_the_job(self):
        self.passes = lambda job: True
        self.lesson = S.Stop("the AI went away")
        job = self.job(problems=[{"stage": 2, "found_by": "test", "problem": "first", "error": "e"}])
        self.assertRaises(Finished, S.advance, job, self.settings)
        self.assertEqual((len(self.lessons), job.state["stage"]), (1, 2))

    def test_no_lessons_without_mistakes_or_after_a_repair_by_hand(self):
        self.passes = lambda job: True
        old = [{"stage": 2, "found_by": "test", "problem": "first", "error": "e", "fixes": ["wrong idea"]}]
        for state in ({"phase": "build"}, {"phase": "stuck", "problems": old}):
            with self.subTest(state["phase"]):
                self.assertRaises(Finished, S.advance, self.job(**state), self.settings)
                self.assertEqual(self.lessons, [])
                self.tmp.cleanup()

    def test_copy_and_paste(self):
        self.passes = lambda job: "# online" in job.code()
        problem = [{"stage": 2, "found_by": "test", "problem": "first", "error": "e"}]
        job = self.job(phase="stuck", problems=problem)
        request = S.write_paste_request(job).read_text()
        for words in (S.PASTE_MARK, "DETAILS-2", "pretend", "### FILE: main.gd", "How to answer this time"):
            self.assertIn(words, request)
        self.assertNotIn(str(HOME), request)
        before = job.code()
        for useless in (request, "Sorry, I can't.", "x\n\n### FILE: sounds.gd\n```gdscript\nextends Node\n```\n"):
            self.assertRaises(S.Stop, S.use_pasted_answer, job, useless)
            self.assertEqual((job.code(), job.state["phase"]), (before, "stuck"))
        S.use_pasted_answer(job, CODE.format("wrong"))
        self.assertEqual((job.state["phase"], job.state["stage"]), ("stuck", 1))
        S.use_pasted_answer(job, CODE.format("online"))
        self.assertEqual((job.state["phase"], job.state["stage"], job.state["lessons_due"]), ("build", 2, 2))
        self.assertEqual(len(list((job.dir / "versions").iterdir())), 2)
        self.assertEqual((self.local, self.online), ([], []))
        self.assertIn("Build now: stage 3", S.write_paste_request(job).read_text())

    def test_nothing_to_copy_when_the_test_passed(self):
        job = self.job(phase="stuck")
        (job.dir / "last_test.txt").write_text("PASSED: fine")
        self.assertRaisesRegex(S.Stop, "Press Continue", S.write_paste_request, job)

    def finished(self):
        job = self.job(phase="done", problems=[{"stage": 1, "found_by": "test", "problem": "PROBLEM-1", "error": "e"}])
        (job.dir / "lessons.md").write_text("1. A wrong rule.\n2. A good rule.\n")
        return job

    def with_rules(self, action):
        """Run something that adds to the rules with a scratch rules folder."""
        kept, S.RULES = S.RULES, Path(self.tmp.name) / "rules"
        S.RULES.mkdir(exist_ok=True)
        (S.RULES / "godot_games.md").write_text("Old rules.\n")
        load, S.load_settings = S.load_settings, lambda path: self.settings
        try:
            action()
            return (S.RULES / "godot_games.md").read_text()
        finally:
            S.RULES, S.load_settings = kept, load

    def test_lessons_are_checked_before_they_can_be_added(self):
        self.settings["check_lessons"] = True
        self.online_answer = S.online_helper.Unavailable("over the limit")
        job = self.finished()
        self.assertFalse(S.check_lessons(job, self.settings))
        self.assertEqual(self.with_rules(lambda: self.assertRaisesRegex(S.Stop, "not added", S.accept_lessons, job)), "Old rules.\n")
        self.online_answer = "Sure! 1. Something."
        self.assertFalse(S.check_lessons(job, self.settings))
        self.assertIn("A wrong rule", job.text("lessons.md"))
        self.online_answer = "## Checked lessons\n1. A good rule.\n\n## What I changed\nDropped the wrong rule."
        self.assertTrue(S.check_lessons(job, self.settings))
        self.assertIn("PROBLEM-1", self.online[-1])
        self.assertEqual(job.text("lessons.md"), "1. A good rule.\n")
        self.assertIn("A wrong rule", job.text("lessons_unchecked.md"))
        rules = self.with_rules(lambda: S.accept_lessons(job))
        self.assertIn("A good rule.", rules)
        self.assertNotIn("wrong rule", rules)

    def test_lessons_checked_when_a_game_finishes(self):
        self.settings["check_lessons"], self.lesson = True, "1. A wrong rule."
        self.online_answer = "## Checked lessons\nNo new lessons.\n\n## What I changed\nDropped it."
        job = self.job(phase="lessons")
        S.advance(job, self.settings)
        self.assertEqual((job.state["phase"], job.state["lessons_checked"], job.text("lessons.md")), ("done", "Claude Code", "No new lessons.\n"))

    def test_lessons_checked_by_copy_and_paste(self):
        self.settings.update(check_lessons=True, online="off")
        job = self.finished()

        def steps():
            request = S.write_paste_request(job).read_text()
            self.assertIn("A wrong rule", request)
            self.assertRaises(S.Stop, S.use_pasted_answer, job, request)
            S.use_pasted_answer(job, "## Checked lessons\n1. A good rule.\n\n## What I changed\nOne dropped.")
            S.accept_lessons(job)
        self.assertIn("A good rule.", self.with_rules(steps))
        self.assertEqual(self.online, [])

    def test_game_limit(self):
        job = self.job(online_total=10)
        S.advance(job, self.settings)
        self.assertEqual((len(self.online), job.state["phase"]), (0, "stuck"))

    def test_continue_does_not_reset_the_stage_limit(self):
        job = self.job(online_total=2, online_by_stage={"2": 2}, phase="stuck")
        S.advance(job, self.settings)
        self.assertEqual((len(self.online), job.state["phase"]), (0, "stuck"))

    def test_off(self):
        job = self.job()
        S.advance(job, {**self.settings, "online": "off"})
        self.assertEqual((len(self.online), job.state["phase"]), (0, "stuck"))

    def test_not_available_is_not_counted(self):
        self.online_answer = S.online_helper.Unavailable("not signed in")
        job = self.job()
        S.advance(job, self.settings)
        self.assertEqual((job.state["phase"], job.state["online_total"]), ("stuck", 0))
        self.assertIn("not signed in", job.text("progress.log"))

    def test_unusable_local_answers_lead_to_help(self):
        self.local_answer = "Sorry, no code."
        self.passes = lambda job: "# online" in job.code()
        for phase in ("fix", "build"):
            with self.subTest(phase):
                self.online.clear()
                job = self.job(phase=phase)
                self.assertRaises(Finished, S.advance, job, self.settings)
                self.assertEqual((len(self.online), job.state["stage"]), (1, 2))
                self.tmp.cleanup()

    def test_only_scripts_can_be_written(self):
        self.online_answer = "Hi.\n\n### FILE: ../../evil.gd\n```gdscript\nextends Node2D\n```\n"
        job = self.job()
        S.advance(job, self.settings)
        self.assertEqual(job.state["phase"], "stuck")
        self.assertEqual([p.name for p in (job.dir / "game").iterdir()], ["main.gd"])

    def test_no_tools(self):
        line = S.online_helper.command("sonnet")
        self.assertEqual(line[line.index("--tools") + 1], "")
        self.assertIn("--strict-mcp-config", line)


if __name__ == "__main__":
    unittest.main(verbosity=1)
