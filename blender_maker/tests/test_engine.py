"""python3 -m unittest discover -s blender_maker/tests     A pretend AI answers; Blender itself isn't started."""
import json
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import builders  # noqa: E402
import engine  # noqa: E402

GOOD = "Here:\n```python\nbox()\n```"


class PretendAI:
    """Gives the answers in turn and remembers what it was asked."""

    def __init__(self, answers, wait=0, memory=None):
        self.asked = asked = []
        self.unloaded = unloaded = []
        left = list(answers)

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):                       # /api/ps: the AIs in memory
                if memory is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"models": [{"name": n} for n in memory]}).encode())

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/api/generate":     # keep_alive 0: unloading an AI
                    unloaded.append(body["model"])
                    memory.remove(body["model"])
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"done": true}')
                    return
                asked.append(body)
                self.send_response(200)
                self.end_headers()
                answer = left.pop(0)
                try:
                    for piece in (answer[:5], answer[5:]):
                        self.wfile.write(json.dumps({"message": {"content": piece}}).encode() + b"\n")
                        self.wfile.flush()
                        time.sleep(wait)
                    self.wfile.write(b'{"done": true, "eval_count": 9, "eval_duration": 1000000000}\n')
                except OSError:
                    pass

            def log_message(self, *_):
                pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


class Making(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.old, engine.ASSETS = engine.ASSETS, Path(self.folder.name)
        self.said = []

    def tearDown(self):
        engine.ASSETS = self.old
        self.folder.cleanup()

    def maker(self, answers, blender, looks=0, **more):
        self.ai = PretendAI(answers, **more)
        self.addCleanup(self.ai.server.server_close)
        self.addCleanup(self.ai.server.shutdown)
        maker = engine.Maker({**engine.load_settings(), "url": self.ai.url, "repairs": 2, "looks": looks}, self.said.append)
        results = list(blender)

        def run(folder):
            result = results.pop(0)
            if result[0]:
                for name in ("view.png", "back.png"):
                    (folder / name).write_bytes(b"picture")
            return result
        maker.run = run
        return maker

    def test_other_ais_leave_memory_first(self):
        maker = self.maker([GOOD], [(True, "1 part")], memory=["chat-ai", engine.load_settings()["model"]])
        engine.building, old = (lambda: False), engine.building
        self.addCleanup(setattr, engine, "building", old)
        maker.make("a box")
        self.assertEqual(self.ai.unloaded, ["chat-ai"])          # its own AI stays; the other one went first

    def test_first_time_right(self):
        made = self.maker([GOOD], [(True, "1 part")]).make("a Big, red box!")
        self.assertEqual((made.name, made.parent.name), ("v1", "a_big_red_box"))
        self.assertEqual((made / "asset.py").read_text(), "box()\n")
        self.assertEqual(engine.about(made)["made"], "1 part")
        self.assertFalse((made.parent / "work").exists())

    def test_mistakes_are_sent_back(self):
        self.maker(["no script", GOOD, GOOD], [(False, "TypeError: oh no"), (True, "fine")]).make("box")
        self.assertIn("no complete script", self.ai.asked[1]["messages"][-1]["content"])
        self.assertIn("TypeError: oh no", self.ai.asked[2]["messages"][-1]["content"])

    def test_giving_up_leaves_nothing_behind(self):
        with self.assertRaises(engine.Stop):
            self.maker([GOOD] * 3, [(False, "bad")] * 3).make("box")
        self.assertEqual(list(engine.ASSETS.iterdir()), [])

    def test_looking_improves_or_is_happy(self):
        better = "```python\nbox((2, 2, 2))\n```"
        made = self.maker([GOOD, better, "GOOD"], [(True, "one"), (True, "two")], looks=2).make("box")
        self.assertEqual(made.name, "v2")
        self.assertEqual(len(self.ai.asked[1]["messages"][-1]["images"]), 2)

    def test_a_failed_improvement_keeps_the_good_one(self):
        made = self.maker([GOOD] + ["```python\nbad()\n```"] * 3, [(True, "one")] + [(False, "x")] * 3, looks=1).make("box")
        self.assertEqual(made.name, "v1")

    def test_a_change_is_a_new_version_of_the_same_asset(self):
        first = self.maker([GOOD], [(True, "one")]).make("box")
        second = self.maker([GOOD], [(True, "two")]).make("box", asset=first.parent, base=first, change="make it blue")
        self.assertEqual((second.parent, second.name), (first.parent, "v2"))
        self.assertIn("make it blue", self.ai.asked[0]["messages"][-1]["content"])
        self.assertIn("box()", self.ai.asked[0]["messages"][-1]["content"])
        self.assertTrue(first.exists())

    def test_a_builder_needs_no_ai(self):
        maker = self.maker([], [(True, "x"), (True, "y")])
        first = maker.build("barrel", {"color": "dark"}, "a dark barrel")
        recipe = engine.about(first)["builder"]
        self.assertEqual((recipe["kind"], recipe["size"], recipe["color"], recipe["style"]), ("barrel", "medium", "dark", "closed"))
        second = maker.build("barrel", builders.change(recipe, "make it bigger"), asset=first.parent, seed=recipe["seed"])
        self.assertEqual((second.name, engine.about(second)["builder"]["size"]), ("v2", "big"))
        self.assertEqual(self.ai.asked, [])

    def test_a_failed_build_leaves_nothing_behind(self):
        with self.assertRaises(engine.Stop):
            self.maker([], [(False, "bad")]).build("rock", {})
        self.assertEqual(list(engine.ASSETS.iterdir()), [])

    def test_plain_words(self):
        for words, answer in {"a big dark barrel": ("barrel", {"size": "big", "color": "dark"}, []), "a dragon": (None, {}, ["a", "dragon"]),
                              "a snowy pine tree": ("pine", {"style": "snowy"}, []), "Sword in the stone": ("sword", {"style": "stone"}, []),
                              "an old twisted willow with moss": ("tree", {"age": "old", "crooked": "twisted", "style": "willow", "extras": "moss"}, []),
                              "autumn tree": ("tree", {"color": "autumn"}, []), "treasure chest": ("chest", {"style": "treasure"}, []), "a red house on fire": ("house", {"color": "red"}, ["fire"])}.items():
            self.assertEqual(builders.understand(words), answer)

    def test_changes_the_builder_understands(self):
        recipe = {"kind": "house", "size": "medium", "color": "red", "style": "cottage", "seed": 1}
        self.assertEqual(builders.change(recipe, "make the roof blue")["color"], "blue")
        self.assertEqual(builders.change(recipe, "smaller please")["size"], "small")
        self.assertIsNone(builders.change(recipe, "make the roof blue and add a tower"))       # more than it can do: for the AI
        self.assertIsNone(builders.change(recipe, "make it red"))

    def test_the_ai_sets_the_dials(self):
        answer = json.dumps({"kind": "tree", "size": "huge", "color": "dark", "style": "dead", "crooked": "twisted", "age": "nonsense",
                             "leaves": "few", "extras": "moss"})
        maker = self.maker([answer], [(True, "x")])
        made = maker.build_chosen("a creepy old tree")
        recipe = engine.about(made)["builder"]
        self.assertEqual((recipe["style"], recipe["crooked"], recipe["age"]), ("dead", "twisted", "grown"))      # nonsense becomes normal
        self.assertIn("crooked=1.0", (made / "asset.py").read_text())
        self.assertIn("anyOf", self.ai.asked[0]["format"])
        self.assertEqual(made.parent.name, "a_creepy_old_tree")

    def test_the_ai_may_say_that_nothing_fits(self):
        self.assertIsNone(self.maker(['{"kind": "none"}'], []).build_chosen("a dragon"))
        self.assertEqual(list(engine.ASSETS.iterdir()), [])

    def test_the_ai_changes_a_built_thing(self):
        first = self.maker([], [(True, "x")]).build("tree", {"style": "willow"}, seed=5)
        recipe = engine.about(first)["builder"]
        new = {**{key: value for key, value in recipe.items() if key != "seed"}, "color": "swamp"}
        second = self.maker([json.dumps(new)], [(True, "y")]).build_chosen("more like a bog", first.parent, recipe, "tree")
        after = engine.about(second)["builder"]
        self.assertEqual((second.name, after["color"], after["style"], after["seed"]), ("v2", "swamp", "willow", 5))
        with self.assertRaises(engine.Stop):
            self.maker([json.dumps(new)], []).build_chosen("add a swing", first.parent, after, "tree")

    def test_settings_from_before_the_new_trees_still_work(self):
        old = {"kind": "tree", "size": "huge", "color": "green", "style": "leafy", "seed": 3}
        self.assertEqual(builders.clean("tree", old)["style"], "round")
        self.assertEqual(builders.change(old, "make it smaller")["size"], "big")

    def test_every_script_is_complete(self):
        for kind, about in builders.KINDS.items():
            for style in about["styles"]:
                for color in about["colors"]:
                    compile(builders.script(kind, seed=1, **builders.clean(kind, {"style": style, "color": color})), kind, "exec")

    def test_same_words_twice_make_two_assets(self):
        one, two = (self.maker([GOOD], [(True, "x")]).make("box") for _ in range(2))
        self.assertEqual((one.parent.name, two.parent.name), ("box", "box_2"))

    def test_stop_works_while_the_ai_writes(self):
        maker = self.maker([GOOD], [(True, "x")], wait=20)
        threading.Timer(.5, maker.stop).start()
        started = time.monotonic()
        with self.assertRaises(engine.Stop) as stopped:
            maker.make("box")
        self.assertEqual(str(stopped.exception), "Stopped.")
        self.assertLess(time.monotonic() - started, 5)

    def test_cut_off_scripts_dont_count(self):
        self.assertIsNone(engine.find_script("```python\nbox("))


if __name__ == "__main__":
    unittest.main()
