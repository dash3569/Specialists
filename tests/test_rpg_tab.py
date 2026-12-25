"""RPG mode: the record, the dice, the story so far, and a turn in the window with a pretend Ollama.

    python -X utf8 tests/test_rpg_tab.py          (a window shows for a moment; no AI model is used)
"""
import gc
import json
import sys
import tempfile
import threading
import time
import tkinter as tk
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME))
import chat_tab as C  # noqa: E402
import rpg_tab as R  # noqa: E402
import specialists_window as W  # noqa: E402

TURN = ("The goblin lunges at Brakka (d20: 14 + 2 = 16 against Armor 15: a hit) and cuts him.\n\n"
        "What does the party do?\n\nRECORD\nHP Brakka -4\nGOLD +15\nXP +120\nGAIN Nim: Silver key\n"
        "NPC Old Mira: innkeeper in Ravenford, friendly\nQUEST Find the caravan: last seen on the north road\n"
        "EVENT A goblin ambushed the party on the road.\n")
STORY = "The party met Old Mira in Ravenford and set out along the north road to find the lost caravan."


def fixed(n):
    return lambda sides: min(n, sides)


def party_game():
    return R.new_game("Test", [("Brakka", "Fighter"), ("Nim", "Rogue")], roller=fixed(2))


class Record(unittest.TestCase):
    def test_new_party(self):
        game = party_game()
        brakka, nim = game["party"]
        self.assertEqual((brakka["hp"], brakka["max_hp"], brakka["armor"], brakka["might"]), (14, 14, 15, 3))
        self.assertIn("Lockpicks", nim["gear"])
        self.assertEqual(game["gold"], 30)
        self.assertTrue(game["rpg"])

    def test_dice(self):
        dice = R.dice_for_turn()
        self.assertEqual(len(dice["d20"]), 8)
        self.assertTrue(all(1 <= r <= 20 for r in dice["d20"]))
        self.assertTrue(all(1 <= r <= 4 for r in dice["d4"]))
        self.assertIn("d20: ", R.dice_text(dice))

    def test_applying_the_record(self):
        game = party_game()
        changes = R.apply_record(game, TURN, roller=fixed(5))
        brakka, nim = game["party"]
        self.assertEqual(brakka["hp"], 10 + 5)                     # 14 - 4, then level 2 gave +5
        self.assertEqual((brakka["level"], nim["level"]), (2, 2))
        self.assertEqual((game["gold"], game["xp"]), (45, 120))
        self.assertIn("Silver key", nim["gear"])
        self.assertEqual(game["npcs"], [["Old Mira", "innkeeper in Ravenford, friendly"]])
        self.assertEqual(game["quests"], [["Find the caravan", "last seen on the north road", False]])
        self.assertIn("Brakka HP 14 → 10", changes)
        self.assertIn("Brakka reached level 2 (+5 HP)", changes)

        later = "**RECORD**\n- **HP** Nim: -50\n- LOSE Nim: silver key\nDONE find the caravan\nNPC Old Mira: now angry\nHP Gorbag -3\n"
        changes = R.apply_record(game, later)
        self.assertEqual(nim["hp"], 0)
        self.assertIn("down", " ".join(changes))
        self.assertNotIn("Silver key", nim["gear"])
        self.assertTrue(game["quests"][0][2])
        self.assertEqual(game["npcs"], [["Old Mira", "now angry"]])
        self.assertIn("(Couldn't use: HP Gorbag -3)", changes)
        self.assertIn("DOWN", R.record_text(game))
        self.assertIn("Finished quests: Find the caravan", R.record_text(game))

    def test_the_players_see_no_record(self):
        shown = R.without_record(TURN)
        self.assertTrue(shown.endswith("What does the party do?"), shown)
        self.assertNotIn("GOLD", shown)
        self.assertEqual(R.without_record("Quiet night.\nXP +10"), "Quiet night.")

    def test_settings(self):
        for genre, info in R.GENRES.items():
            self.assertEqual(len(info["classes"]), 6, genre)
            self.assertTrue(all(cls in info["classes"] for _, cls in info["party"]), genre)
            game = R.new_game("T", info["party"], genre=genre, roller=fixed(1))
            system = R.system_for(game)
            self.assertIn(info["world"], system)
            self.assertNotIn("{", system.split("# The dice")[0])
            self.assertIn(info["money"], R.record_text(game))
        game = R.new_game("T", [("Rook", "Soldier"), ("Kael", "Psion")], genre="Sci-fi", roller=fixed(2))
        self.assertIn("Psion", R.system_for(game))
        self.assertNotIn("Wizard", R.system_for(game))
        changes = R.apply_record(game, "RECORD\nCREDITS +50\nXP +100", roller=fixed(3))
        self.assertIn("Credits 30 → 80", changes)
        self.assertEqual(game["party"][1]["max_hp"], 6 + 2 + 3)          # a Psion's hit die, from the sci-fi classes
        old = R.new_game("T", R.PARTY)
        del old["genre"]                                                 # adventures saved before there were settings
        self.assertIn("Spells", R.system_for(old))

    def test_no_dice_on_screen(self):
        reply = "Nim fires [d20: 14 + 3 = 17 against Armor 13: hit] and the goblin drops (d6: 5).\nRECORD\nXP +10"
        self.assertEqual(R.for_players(reply), "Nim fires and the goblin drops.")
        self.assertEqual(R.for_players("Brakka swings [d20: 1", writing=True), "Brakka swings")
        self.assertEqual(R.for_players("The door creaks.\nREC", writing=True), "The door creaks.")
        self.assertEqual(R.for_players("A plain [note] stays."), "A plain [note] stays.")
        self.assertEqual(R.for_players("It pulses. [d20: 7 + 1 = 8 against Difficulty 12: easy]. Vex wins.\n"
                                       "[d20: 3 + 0 = 3: miss]. Kael looks... closer [d6: 4]."),
                         "It pulses. Vex wins.\nKael looks... closer.")     # no stray dots where a roll was

    def test_the_ai_plays_the_companions(self):
        game = party_game()
        system = R.system_for(game)
        self.assertIn("The user plays Brakka (Fighter). Never decide what Brakka does", system)
        self.assertIn("# Two examples of good answers", system)                # it is shown what a good answer looks like
        self.assertLess(system.index("# Two examples"), system.index("# The adventure") if "# The adventure" in system else len(system))
        self.assertIn("companions in the party: Nim", system)
        game["you"] = "Nim"
        self.assertIn("The user plays Nim (Rogue)", R.system_for(game))
        self.assertIn("companions in the party: Brakka", R.system_for(game))
        alone = R.new_game("T", [("Brakka", "Fighter")])
        self.assertNotIn("companions", R.system_for(alone))

    def test_events_and_the_story_box(self):
        game = party_game()
        R.apply_record(game, TURN)
        self.assertEqual(game["events"], ["A goblin ambushed the party on the road."])
        self.assertIn("What happened lately:\n- A goblin ambushed", R.record_text(game))
        game["story"] = STORY
        box = R.story_text(game)
        self.assertTrue(box.startswith(STORY))
        self.assertEqual(R.text_story(box + "\n- They camped by the river."),
                         (STORY, ["A goblin ambushed the party on the road.", "They camped by the river."]))
        self.assertEqual(R.text_story("Just a story."), ("Just a story.", []))

    def test_every_turn_asks_for_the_record(self):
        game = R.new_game("T", R.GENRES["Sci-fi"]["party"], genre="Sci-fi")
        convert = R.for_gm(game)
        turn = {"role": "user", "content": "We leave.", "dice": {"d20": [3]}}
        newest = convert(turn, True)["content"]
        self.assertTrue(newest.rstrip().endswith("last seen at the docks"))       # the reminder is the last thing it reads
        self.assertIn("in credits", newest)
        self.assertIn("always one EVENT line", newest)
        self.assertIn("XP +20", newest)                                       # it is asked for XP every turn
        self.assertIn("pay the reward that was promised", newest)
        self.assertNotIn("# Your answer", convert(turn, False)["content"])

    def test_levels(self):
        self.assertEqual([R.level_for(x) for x in (0, 99, 100, 299, 300, 600, 1000)], [1, 1, 2, 2, 3, 4, 5])

    def test_typed_boxes(self):
        rows = R.text_lines("Find the caravan: north road\n✓ Kill the rats: done\n\n- Visit Mira", quests=True)
        self.assertEqual(rows, [["Find the caravan", "north road", False], ["Kill the rats", "done", True], ["Visit Mira", "", False]])
        self.assertEqual(R.lines_text(rows, True), "Find the caravan: north road\n✓ Kill the rats: done\nVisit Mira")

    def test_what_the_game_master_gets(self):
        game = party_game()
        game["rules"], game["story"] = "Keep answers short.", STORY
        system = R.system_for(game)
        self.assertIn("Keep answers short.", system)
        self.assertIn(STORY, system)
        convert = R.for_gm(game)
        turn = {"role": "user", "content": "Brakka attacks.", "dice": {"d20": [7]}}
        self.assertIn("# The game record", convert(turn, True)["content"])
        self.assertNotIn("# The game record", convert(turn, False)["content"])     # old turns stay the same: Ollama keeps them
        self.assertIn("d20: 7", convert(turn, False)["content"])

    def test_story_so_far(self):
        game = party_game()
        self.assertIsNone(R.story_cut(game))
        for i in range(12):
            game["messages"] += [{"role": "user", "content": f"turn {i} " + "x" * 2000, "dice": {"d20": [1]}},
                                 {"role": "assistant", "content": f"answer {i} " + "y" * 2000 + "\nRECORD\nGOLD +1"}]
        cut = R.story_cut(game)
        self.assertEqual(cut, len(game["messages"]) - R.KEEP)
        self.assertEqual(game["messages"][cut]["role"], "user")
        asked = R.story_request(game, cut)[0]["content"]
        self.assertIn("turn 0", asked)
        self.assertNotIn("turn 11", asked)
        self.assertNotIn("GOLD +1", asked)


class Ollama(BaseHTTPRequestHandler):
    asked, memory, loads = [], {}, []

    def log_message(self, *a):
        pass

    def reply(self, *things):
        self.send_response(200)
        self.end_headers()
        for thing in things:
            self.wfile.write(json.dumps(thing).encode() + b"\n")

    def do_GET(self):
        if self.path == "/api/ps":
            return self.reply({"models": [{"name": n, "size": 2_000_000_000} for n in Ollama.memory]})
        self.reply({"models": [{"name": "seer"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/show":
            return self.reply({"capabilities": ["completion"]})
        if self.path == "/api/generate":
            Ollama.loads.append((body["model"], body.get("keep_alive")))
            if body.get("keep_alive") == 0:
                Ollama.memory.pop(body["model"], None)
            else:
                Ollama.memory[body["model"]] = True
            return self.reply({"done": True})
        Ollama.asked.append(body)
        if body.get("stream") is False:
            return self.reply({"message": {"role": "assistant", "content": STORY}, "done": True})
        self.reply(*({"message": {"content": TURN[i:i + 20]}} for i in range(0, len(TURN), 20)), {"done": True, "done_reason": "stop"})


class Pretend(unittest.TestCase):
    """A window with a pretend Ollama and scratch folders."""
    def setUp(self):
        gc.disable()
        self.addCleanup(gc.enable)
        self.addCleanup(gc.collect)
        self.tmp = tempfile.TemporaryDirectory(prefix="test_rpg_")
        self.dir = Path(self.tmp.name)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Ollama)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        Ollama.asked, Ollama.memory, Ollama.loads = [], {}, []
        self.kept = W.JOBS, C.CHATS, R.GAMES, C.settings_tab.SETTINGS, R.STORY_AT
        W.JOBS, C.CHATS, R.GAMES, C.settings_tab.SETTINGS = self.dir / "jobs", self.dir / "chats", self.dir / "games", self.dir / "settings.txt"
        W.JOBS.mkdir()
        C.settings_tab.SETTINGS.write_text(f"model: seer\nollama_url: http://127.0.0.1:{self.server.server_port}\ncontext_size: 32768\n")

    def tearDown(self):
        W.JOBS, C.CHATS, R.GAMES, C.settings_tab.SETTINGS, R.STORY_AT = self.kept
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def until(self, root, true, seconds=8):
        end = time.monotonic() + seconds
        while not true():
            self.assertLess(time.monotonic(), end, "took too long")
            root.update()
            time.sleep(0.01)



class Window(Pretend):
    def test_an_adventure(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            window.switch("rpg")
            root.update()
            page = window.rpg
            self.assertTrue(page.party_view.winfo_ismapped())
            self.assertFalse(window.chat.entry.winfo_ismapped())
            self.until(root, lambda: page.model.get() == "seer")

            page.new_pressed()                                     # the New adventure window, with a party ready
            dialogs = [w for w in page.frame.winfo_children() if isinstance(w, tk.Toplevel)]
            self.assertEqual(len(dialogs), 1)
            new = dialogs[0]
            boxes = [w for w in new.winfo_children() if isinstance(w, R.ttk.Combobox)]
            boxes[0].set("Modern")
            boxes[0].event_generate("<<ComboboxSelected>>")
            root.update()
            classes = [w.get() for f in new.winfo_children() if isinstance(f, tk.Frame)
                       for row in f.winfo_children() if isinstance(row, tk.Frame) for w in row.winfo_children() if isinstance(w, R.ttk.Combobox)]
            self.assertEqual(classes, ["Soldier", "Detective", "Hacker", "Driver"])
            dialogs[0].destroy()

            page.start_game("Caravan", [("Brakka", "Fighter"), ("Nim", "Rogue")], "A lost caravan.", "Keep answers short.", you="Nim")
            self.until(root, lambda: page.answer is None and page.chat["messages"])
            first = Ollama.asked[0]
            self.assertIn("game master", first["messages"][0]["content"])
            self.assertIn("Keep answers short.", first["messages"][0]["content"])
            self.assertIn("The user plays Nim", first["messages"][0]["content"])
            self.assertIn("# The game record", first["messages"][-1]["content"])
            self.assertIn("# Dice for this turn", first["messages"][-1]["content"])
            game = C.load_chats(R.GAMES)[0]
            self.assertEqual(game["party"][0]["hp"], game["party"][0]["max_hp"] - 4)
            self.assertEqual(game["npcs"][0][0], "Old Mira")
            shown = page.view.get("1.0", "end")
            self.assertIn("Game master", shown)
            self.assertIn("📜 Brakka HP", shown)
            self.assertNotIn("RECORD", shown)
            self.assertNotIn("d20", shown)                         # the dice are rolled, but not shown
            self.assertNotIn("Dice for this turn", shown)
            self.assertIn("You (Nim)", shown)
            self.assertIn("The goblin lunges at Brakka and cuts him.", shown)
            self.assertIn("Old Mira", page.boxes["npcs"].get("1.0", "end"))
            self.assertIn("A goblin ambushed the party", page.boxes["story"].get("1.0", "end"))
            self.assertIn("Silver key", page.party_view.get("1.0", "end"))

            page.boxes["rules"].delete("1.0", "end")               # what is typed in the side panel is kept
            page.boxes["rules"].insert("1.0", "No talking animals.")
            R.STORY_AT = 1                                          # fold the story at once
            page.entry.insert("1.0", "Brakka drinks a potion.")
            page.send()
            self.until(root, lambda: page.answer is None)
            for _ in range(4):
                page.send("We walk on.")
                self.until(root, lambda: page.answer is None)
            self.assertIn("No talking animals.", Ollama.asked[1]["messages"][0]["content"])
            self.until(root, lambda: page.chat.get("story"))
            self.assertEqual(page.chat["story"], STORY)
            self.assertGreater(page.chat["upto"], 0)
            self.assertTrue(page.boxes["story"].get("1.0", "end").startswith(STORY))
            self.assertLessEqual(len(page.chat["events"]), 4)
            page.entry.insert("1.0", "Onward.")
            page.send()
            self.until(root, lambda: page.answer is None)
            last = Ollama.asked[-1]["messages"]
            self.assertIn(STORY, last[0]["content"])
            self.assertNotIn("Begin the adventure", json.dumps(last))   # the oldest turns went into the story
            self.assertEqual(C.load_chats(window.chat.folder), [])     # adventures aren't chats
        finally:
            root.destroy()


class Memory(Pretend):
    def test_no_building_while_the_rpg_is_open(self):
        root = tk.Tk()
        said, kept = [], R.messagebox.showinfo
        R.messagebox.showinfo = lambda title, words, **more: said.append(words)
        try:
            window = W.Window(root)
            window.switch("rpg")
            root.update()
            self.assertEqual(str(window.new_game_button.cget("state")), "disabled")
            self.assertFalse(window.launch("game", "continue", "game"))
            self.assertIn("Building is off while the RPG is open", said[-1])
            window.switch("build")
            self.assertEqual(str(window.new_game_button.cget("state")), "normal")
        finally:
            R.messagebox.showinfo = kept
            root.destroy()

    def test_a_build_takes_the_game_masters_memory(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            page = window.rpg
            window.switch("rpg")
            self.until(root, lambda: "seer" in Ollama.memory)
            window.switch("build")
            page.free_memory()                                     # what starting a build does first
            self.assertEqual(Ollama.loads[-1], ("seer", 0))
            self.assertNotIn("seer", Ollama.memory)
        finally:
            root.destroy()

    def test_pausing_a_build_for_the_rpg(self):
        root = tk.Tk()
        asked, kept = [], R.messagebox.askyesno
        R.messagebox.askyesno = lambda title, words, **more: asked.append(words) or True
        try:
            window = W.Window(root)
            page = window.rpg
            building = {"lantern_run": 99}
            page.busy_jobs = lambda: building
            paused = []
            page.on_pause = lambda: paused.append(1)
            self.until(root, lambda: page.model.get() == "seer")
            window.switch("rpg")
            root.update()
            self.assertIn("lantern_run is being built", asked[-1])
            self.assertEqual(paused, [1])
            time.sleep(0.3)
            root.update()
            self.assertEqual(Ollama.loads, [])                     # nothing loads while the build is still going
            building.clear()                                       # the build stopped: the game master's AI loads
            self.until(root, lambda: "seer" in Ollama.memory)
        finally:
            R.messagebox.askyesno = kept
            root.destroy()


if __name__ == "__main__":
    unittest.main()
