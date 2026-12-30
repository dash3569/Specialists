"""The checks on practice cutscenes: length, and names that change their spelling."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import make_story_examples as M                    # noqa: E402


def scene(one="ELENA", two="MALAKOR", inside="Elena", lines=30):
    body = "\n\n".join(f"{one if n % 2 else two}: Line number {'x' * (n + 1)} is about the old locked door by the river."
                       for n in range(lines))
    return f"CUTSCENE: The Door\n\nSETTING: A river at night.\n\n[The rain falls and {inside} looks up.]\n\n{body}\n\n[The door opens.]"


class Cutscenes(unittest.TestCase):
    def test_good_scene(self):
        self.assertEqual(M.check(scene(), "cutscene", "A scene with Elena and Malakor."), (True, ""))

    def test_name_spelled_two_ways(self):
        for scene_text, request in ((scene(one="ELEAN"), ""), (scene(one="KANE", inside="Victor"), "A scene with Victor Kaine."),
                                    (scene(one="MILLER", inside="Miler"), ""), (scene(one="KAELEN", inside="Kaelon"), "")):
            ok, why = M.check(scene_text, "cutscene", request)
            self.assertFalse(ok)
            self.assertIn("spelled two ways", why)

    def test_other_name_in_the_actions(self):
        text = scene(one="ELIAS", inside="Elias") + "\n\n[Elise stands up.]\n\n[Elise leaves.]"
        self.assertEqual(M.changed_name(text), ("Elias", "Elise"))
        self.assertIsNone(M.changed_name(text, "A scene with Elias and Elise."))

    def test_one_slip_at_the_start_of_an_action(self):
        self.assertEqual(M.changed_name(scene(one="JORDAN", inside="Jordan") + "\n\n[Jordans slides the phone away.]"), ("Jordan", "Jordans"))
        self.assertEqual(M.changed_name(scene(one="SALUCCI", inside="Salucci") + "\n\n[Sallucci kicks the door.]"), ("Salucci", "Sallucci"))

    def test_speech_in_brackets(self):
        ok, why = M.check(scene() + "\n\n[ELENA: Let me go.]", "cutscene")
        self.assertFalse(ok)
        self.assertIn("speech inside", why)

    def test_alike_names_that_are_fine(self):
        self.assertIsNone(M.changed_name(scene(one="MARA", two="MARK"), "A scene where Mark meets Lara and Mara."))
        self.assertIsNone(M.changed_name(scene(one="MILLER", inside="the Millers")))
        self.assertIsNone(M.changed_name(scene(one="VANCE", inside="Someone")  + "\n\n[Dance music starts.]"))

        self.assertIsNone(M.changed_name(scene(one="ALEX", inside="the Apex")))

    def test_the_sample_passes_its_own_checks(self):
        self.assertEqual(M.check(M.storyteller.SAMPLE_SCENE, "cutscene", M.storyteller.SAMPLE_REQUEST), (True, ""))
        self.assertLessEqual(M.words(M.storyteller.SAMPLE_SCENE), 700)

    def test_the_sample_is_shown_only_for_cutscenes(self):
        S, say = M.storyteller, lambda *turns: [{"role": r, "content": c} for r, c in turns]
        self.assertEqual(S.sample_for(say(("user", "Write a cut scene with a dragon")))[1]["content"], S.SAMPLE_SCENE)
        self.assertEqual(S.sample_for(say(("user", "A story about a lighthouse"))), [])
        before = (("user", "A cutscene please"), ("assistant", "CUTSCENE: The Door"))
        self.assertTrue(S.sample_for(say(*before, ("user", "make it shorter"))))
        self.assertEqual(S.sample_for(say(*before, ("user", "now write a story about them"))), [])

    def test_fresh_names_only_for_a_new_story(self):
        fresh, user = M.storyteller.fresh_names, lambda text: {"role": "user", "content": text}
        first = [user("A story about a lighthouse")]
        self.assertEqual(fresh(first, "a"), fresh(first, "a"))
        self.assertGreater(len({fresh(first, n) for n in range(20)}), 15)
        self.assertNotIn("{", fresh(first, "a"))
        chat = first + [{"role": "assistant", "content": "CHAPTER 1: The Lamp"}]
        for more in ("next", "Write the next chapter of the story", "make it sadder"):
            self.assertEqual(fresh(chat + [user(more)], "a"), "")
        self.assertTrue(fresh(chat + [user("Now a cutscene about a train")], "a"))

    def test_the_chat_looks_a_cutscene_over(self):
        look = M.storyteller.look_over
        self.assertEqual(look(scene()), "")
        self.assertIn("Elean and Elena", look(scene(one="ELEAN")))
        self.assertIn("it is long", look(scene(lines=110)))
        self.assertEqual(look("TITLE: The Door\n\n" + scene(one="ELEAN", lines=110)), "")

    def test_worn_out_places(self):
        text = scene().replace("A river", "The river at Oakhaven")
        self.assertIn("worn-out", M.check(text, "cutscene")[1])
        self.assertTrue(M.check(text, "cutscene", "A scene in Oakhaven with Elena.")[0])

    def test_wrong_people(self):
        ask = "A scene where Harriet and Clement meet."
        good = scene(one="HARRIET", two="CLEM", inside="Harriet") + "\n\n[Clement nods.]"
        self.assertEqual(M.check(good, "cutscene", ask), (True, ""))
        for text, why in ((good.replace("HARRIET", "HARLETT"), "spelled two ways: Harriet and Harlett"),
                          (good.replace("[Clement", "[CLEMENt"), "odd capitals: CLEMENt"),
                          (good.replace("[Clement", "[Somebody"), "is missing: Clement"),
                          (good + "\n\n[Mrs. Halloway waves.]", "nobody asked for: Halloway"),
                          (good + "\n\n[Osk mends a net.]", "nobody asked for: Osk")):
            ok, said = M.check(text, "cutscene", ask)
            self.assertFalse(ok)
            self.assertIn(why, said)
        self.assertTrue(M.check(good + "\n\n[Osk mends a net.]", "cutscene", ask + " Osk is there.")[0])
        self.assertTrue(M.check(good + "\n\n[The NPCs run.]", "cutscene", ask)[0])

    def test_two_scenes_in_one_answer(self):
        self.assertEqual(M.check(scene() + "\n\nCUTSCENE: Later\n\n[Morning comes.]", "cutscene"), (False, "more than one scene"))

    def test_speakers_get_capitals(self):
        self.assertEqual(M.tidy("CUTSCENE: The Door\n\nSETTING: Night.\n\nGreta: Hello.\n\nODette: You: go.\n\n[Stig: no.]", "cutscene"),
                         "CUTSCENE: The Door\n\nSETTING: Night.\n\nGRETA: Hello.\n\nODETTE: You: go.\n\n[Stig: no.]")
        self.assertEqual(M.tidy("Greta: Hello.", "short"), "Greta: Hello.")

    def test_requests_are_varied(self):
        asks = [M.cutscene_ask("western") for _ in range(50)]
        self.assertGreater(len(set(asks)), 45)
        self.assertFalse([a for a in asks if "{" in a])

    def test_length(self):
        self.assertTrue(M.check(scene(lines=85), "cutscene")[0])           # about 1,120 words
        ok, why = M.check(scene(lines=110), "cutscene")
        self.assertFalse(ok)
        self.assertIn("230 to 1200", why)


if __name__ == "__main__":
    unittest.main()
