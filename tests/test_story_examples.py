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

    def test_the_chat_shows_the_sample(self):
        self.assertIn(M.storyteller.SAMPLE_SCENE, M.storyteller.EXAMPLES)

    def test_worn_out_places(self):
        text = scene().replace("A river", "The river at Oakhaven")
        self.assertIn("worn-out", M.check(text, "cutscene")[1])
        self.assertTrue(M.check(text, "cutscene", "A scene in Oakhaven with Elena.")[0])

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
