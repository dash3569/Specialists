"""An edit that doesn't fit the code is asked for again by itself. No model is used: its answers are made up here."""
import unittest

from test_one_problem import BAD, GOOD, OneProblem, edit, sp  # noqa: F401

CODE = "".join(f"def f{i}():\n    return {i}\n\n\n" for i in range(60)) + "a = 1\nb = 1\n"


class EditAgain(OneProblem):
    def setUp(self):
        super().setUp()
        self.job.code_path.write_text(CODE)

    def test_only_the_wrong_edit_is_asked_again(self):
        self.report("1. First thing.")
        self.run_job([edit("a = 1", "a = 2") + edit("def f7():\n    return 'seven'", "def f7():\n    return 70"),
                      edit("def f7():\n    return 7", "def f7():\n    return 70")], [GOOD])
        self.assertEqual(self.job.code(), CODE.replace("a = 1", "a = 2").replace("return 7\n", "return 70\n"))
        sent = self.asked[1][1]
        self.assertIn("First thing", sent)
        self.assertIn("def f7():\n    return 7\n", sent)
        self.assertNotIn("def f50():", sent)                # not the whole program
        self.assertEqual(self.job.state["phase"], "review")

    def test_the_same_edit_twice_is_no_mistake(self):
        self.report("1. First thing.")
        self.run_job([edit("a = 1", "a = 2") + edit("a = 1", "a = 2")], [GOOD])
        self.assertEqual(self.job.code(), CODE.replace("a = 1", "a = 2"))
        self.assertEqual(len(self.asked), 1)

    def test_an_edit_that_fits_several_places(self):
        self.job.code_path.write_text("x = 1\n\n\ndef f():\n    x = 0\n\n\ndef g():\n    x = 0\n")
        self.report("1. First thing.")
        self.run_job([edit("    x = 0", "    x = 5"), edit("def g():\n    x = 0", "def g():\n    x = 5")], [GOOD])
        self.assertEqual(self.job.code(), "x = 1\n\n\ndef f():\n    x = 0\n\n\ndef g():\n    x = 5\n")

    def test_already_done(self):
        self.report("1. First thing.")
        self.run_job([edit("a = 1", "a = 2") + edit("zzz = 3", "b = 1"), "ALREADY DONE"], [GOOD])
        self.assertEqual(self.job.code(), CODE.replace("a = 1", "a = 2"))

    def test_never_right_leaves_the_program_alone(self):
        self.report()
        self.run_job([edit("a = 1", "a = 2") + edit("zzz = 3", "zzz = 4"), "sorry", edit("yyy = 3", "yyy = 4")], [])
        self.assertEqual(self.job.code(), CODE)             # nothing half done
        self.assertIn("First thing", self.job.state["unresolved"])
        self.assertEqual(self.job.state["todo"], ["Second thing."])

    def test_too_many_wrong_edits_ask_for_everything_again(self):
        self.report("1. First thing.")
        self.run_job(["".join(edit(f"zz{i} = 3", "q = 1") for i in range(6)), edit("a = 1", "a = 2")], [GOOD])
        self.assertIn("def f50():", self.asked[1][1])
        self.assertIn("SEARCH/REPLACE", self.asked[1][1][-300:])
        self.assertEqual(self.job.code(), CODE.replace("a = 1", "a = 2"))

    def test_several_files(self):
        asked = []

        def repair(bad):
            asked.append((bad.name, len(bad.failed)))
            return bad.code + "# repaired\n"
        answer = ("### FILE: main.py\n" + edit("a = 1", "a = 2") + "\n### FILE: board.py\n"
                  + edit("c = 1", "c = 2") + edit("nope", "c = 3"))
        files = {"main.py": "a = 1\n", "board.py": "c = 1\n"}
        self.assertEqual(sp.apply_multi_answer(answer, files, repair),
                         {"main.py": "a = 2\n", "board.py": "c = 2\n# repaired\n"})
        self.assertEqual(asked, [("board.py", 1)])
        with self.assertRaisesRegex(ValueError, "board.py: Edit block 2"):
            sp.apply_multi_answer(answer, files)


for name in [n for n in dir(OneProblem) if n.startswith("test_")]:
    setattr(EditAgain, name, None)                          # those run from their own file
del OneProblem

if __name__ == "__main__":
    unittest.main()
