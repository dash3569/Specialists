"""Chat mode with a pretend Ollama and scratch folders.

    python -X utf8 tests/test_chat_tab.py          (a window shows for a moment; no AI model is used)
"""
import base64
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
import specialists_window as W  # noqa: E402

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
ANSWER = "Here **you** go:\n\n```python\nprint('hi')\n```\nDone."
REQUEST_ANSWER = ("NAME: Lantern Run!\nREQUEST:\nA small lantern floats through a dark cave. The arrow keys move it. "
                  "Collect sparks for 10 points each; the cave speeds up every 30 seconds. Touching a wall ends the game.")


class Ollama(BaseHTTPRequestHandler):
    asked, slow, memory, loads = [], False, {}, []

    def log_message(self, *a):
        pass

    def reply(self, *things):
        self.send_response(200)
        self.end_headers()
        for thing in things:
            self.wfile.write(json.dumps(thing).encode() + b"\n")
            self.wfile.flush()

    def do_GET(self):
        if self.path == "/api/ps":
            return self.reply({"models": [{"name": n, "size": 2_200_000_000} for n in Ollama.memory]})
        self.reply({"models": [{"name": "seer"}, {"name": "coder"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/show":
            return self.reply({"capabilities": ["completion"] + (["vision", "thinking"] if body["model"] == "seer" else [])})
        if self.path == "/api/generate":                 # loading (or with keep_alive 0, unloading) an AI
            Ollama.loads.append((body["model"], body.get("keep_alive")))
            if body.get("keep_alive") == 0:
                Ollama.memory.pop(body["model"], None)
            else:
                Ollama.memory[body["model"]] = True
            return self.reply({"done": True})
        Ollama.asked.append(body)
        if body.get("stream") is False:
            return self.reply({"message": {"role": "assistant", "content": REQUEST_ANSWER}, "done": True})
        if Ollama.slow:
            self.send_response(200)
            self.end_headers()
            try:
                for _ in range(200):
                    self.wfile.write(json.dumps({"message": {"content": "word "}}).encode() + b"\n")
                    self.wfile.flush()
                    time.sleep(0.02)
            except OSError:
                pass
            return None
        return self.reply(*({"message": {"content": c}} for c in ANSWER), {"done": True, "done_reason": "stop"})


class Chat(unittest.TestCase):
    def setUp(self):
        # A closed window must be cleaned up by the thread that made it, or Tk ends the whole program
        gc.disable()
        self.addCleanup(gc.enable)
        self.addCleanup(gc.collect)
        self.tmp = tempfile.TemporaryDirectory(prefix="test_chat_")
        self.dir = Path(self.tmp.name)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Ollama)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        Ollama.asked, Ollama.slow, Ollama.memory, Ollama.loads = [], False, {}, []
        self.kept = W.JOBS, C.CHATS, C.settings_tab.SETTINGS, C.messagebox.showinfo, C.messagebox.askyesno
        W.JOBS, C.CHATS, C.settings_tab.SETTINGS = self.dir / "jobs", self.dir / "chats", self.dir / "settings.txt"
        W.JOBS.mkdir()
        C.settings_tab.SETTINGS.write_text(f"model: seer\nollama_url: http://127.0.0.1:{self.server.server_port}\ncontext_size: 32768\n")
        self.said = []
        C.messagebox.showinfo = lambda title, words, **more: self.said.append(words)
        C.messagebox.askyesno = lambda title, words, **more: self.said.append(words) or True

    def tearDown(self):
        W.JOBS, C.CHATS, C.settings_tab.SETTINGS, C.messagebox.showinfo, C.messagebox.askyesno = self.kept
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def until(self, root, true, seconds=8):
        end = time.monotonic() + seconds
        while not true():
            self.assertLess(time.monotonic(), end, "took too long")
            root.update()
            time.sleep(0.01)

    def test_a_chat_in_the_window(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            root.update()
            window.switch("chat")
            root.update()
            page = window.chat
            self.assertTrue(page.entry.winfo_ismapped())
            self.assertFalse(window.tree.winfo_ismapped())
            self.until(root, lambda: page.model.get() == "seer")
            (self.dir / "game.py").write_text("SECRET = 1\n")
            (self.dir / "shot.png").write_bytes(PNG)
            (self.dir / "bad.exe").write_bytes(b"MZ\0\0")
            page.attach([self.dir / "game.py", self.dir / "shot.png", self.dir / "bad.exe"])
            self.assertEqual(len(page.attached), 2)
            self.assertIn("bad.exe", self.said[-1])
            page.entry.insert("1.0", "What is this?")
            page.send()
            self.until(root, lambda: page.answer is None)
            asked = Ollama.asked[0]
            self.assertIn("SECRET = 1", asked["messages"][1]["content"])
            self.assertEqual(asked["messages"][1]["images"], [base64.b64encode(PNG).decode()])
            self.assertFalse(asked["think"])
            saved = C.load_chats(C.CHATS)
            self.assertEqual((saved[0]["title"], saved[0]["messages"][1]["content"]), ("What is this?", ANSWER))
            shown = page.view.get("1.0", "end")
            self.assertIn("print('hi')", shown)
            self.assertNotIn("```", shown)
            self.assertNotIn("**", shown)
            self.assertEqual(page.attached, [])

            page.model.set("coder")                      # can't see the picture that is in this chat
            page.entry.insert("1.0", "And now?")
            page.send()
            self.assertIn("can't see pictures", self.said[-1])
            self.assertEqual(len(Ollama.asked), 1)

            page.new_chat()                              # keeps what was typed; then stop in the middle
            Ollama.slow = True
            page.send()
            self.until(root, lambda: page.answer and "word" in page.answer)
            page.send()
            self.assertIsNone(page.answer)
            self.assertIn("stopped", page.chat["messages"][-1]["note"])
            self.assertEqual(len(C.load_chats(C.CHATS)), 2)
            page.delete_chat()
            self.assertEqual([c["title"] for c in C.load_chats(C.CHATS)], ["What is this?"])
            self.assertEqual(page.list.size(), 1)
            window.switch("build")
            root.update()
            self.assertTrue(window.tree.winfo_ismapped())
            self.assertFalse(page.entry.winfo_ismapped())
        finally:
            root.destroy()

    def test_build_this(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            started = []
            window.launch = lambda name, *args: started.append(args) or True
            (W.JOBS / "lantern_run").mkdir()                     # the name is taken: it gets a number
            window.switch("chat")
            page = window.chat
            self.until(root, lambda: page.model.get() == "seer")
            page.build_this()                                    # nothing talked about yet
            self.assertIn("First talk", self.said[-1])
            self.assertEqual(Ollama.asked, [])
            page.entry.insert("1.0", "I want a cave game with a lantern.")
            page.send()
            self.until(root, lambda: page.answer is None)
            page.build_this()
            self.assertEqual(str(page.build_button.cget("state")), "disabled")
            dialogs = lambda: [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
            self.until(root, lambda: dialogs())
            asked = Ollama.asked[-1]
            self.assertIn("I want a cave game", json.dumps(asked["messages"]))
            self.assertIn("NAME:", asked["messages"][-1]["content"])
            dialog = dialogs()[0]
            text = [w for w in dialog.winfo_children() if isinstance(w, tk.Text)]
            text = text[0] if text else next(w for f in dialog.winfo_children() for w in f.winfo_children() if isinstance(w, tk.Text))
            written = text.get("1.0", "end")
            self.assertTrue(written.startswith("Create a ... game in Python using tkinter"), written)
            self.assertIn("A small lantern floats", written)
            self.assertNotIn("NAME", written)
            entry = next(w for f in dialog.winfo_children() for w in [f, *f.winfo_children()] if isinstance(w, tk.Entry))
            self.assertEqual(entry.get(), "lantern_run_2")
            self.assertTrue(window.tree.winfo_ismapped())
            self.assertEqual(started, [])                         # nothing starts until Start is pressed
            self.assertEqual(str(page.build_button.cget("state")), "normal")
            self.assertEqual(len(C.load_chats(C.CHATS)[0]["messages"]), 2)   # the request isn't added to the chat
        finally:
            root.destroy()

    @unittest.skipUnless(C.rulebook.book(), "no book.json")
    def test_rule_book(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            window.switch("chat")
            page = window.chat
            self.until(root, lambda: page.model.get() == "seer")
            page.use_book.set(True)
            page.entry.insert("1.0", "How much damage does fireball do?")
            page.send()
            self.until(root, lambda: page.answer is None)
            sent = Ollama.asked[-1]["messages"][-1]["content"]
            self.assertIn("Pages from the OSRIC rule book", sent)
            self.assertIn("## Page 82", sent)
            saved = C.load_chats(C.CHATS)[0]["messages"][0]
            self.assertIn(82, saved["book"]["pages"])
            self.assertNotIn("## Page", saved["content"])           # the chat keeps the question, not the pages
            self.assertIn("Looked up in OSRIC", page.view.get("1.0", "end"))
            page.use_book.set(False)
            page.entry.insert("1.0", "Thanks!")
            page.send()
            self.until(root, lambda: page.answer is None)
            messages = Ollama.asked[-1]["messages"]
            self.assertNotIn("## Page", json.dumps(messages))        # old pages don't go again
        finally:
            root.destroy()

    def test_songwriter(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            window.switch("chat")
            page = window.chat
            self.until(root, lambda: page.model.get() == "seer")
            page.songwriter.set(True)
            page.songs_switched()
            page.entry.insert("1.0", "A song about my old truck")
            page.send()
            self.until(root, lambda: page.answer is None)
            system = Ollama.asked[-1]["messages"][0]["content"]
            self.assertIn("You write songs for Suno", system)
            self.assertIn("# Two examples of good answers", system)
            self.assertTrue(C.load_chats(C.CHATS)[0].get("songwriter"))       # the chat remembers it is a song chat
            page.new_chat()
            self.assertTrue(page.chat.get("songwriter"))                     # a new chat keeps the choice
            page.songwriter.set(False)
            page.songs_switched()
            page.entry.insert("1.0", "Hello")
            page.send()
            self.until(root, lambda: page.answer is None)
            self.assertEqual(Ollama.asked[-1]["messages"][0]["content"], C.SYSTEM)
            page.list.selection_clear(0, "end")
            song_chat = next(i for i, c in enumerate(page.chats) if c.get("songwriter"))
            page.list.selection_set(song_chat)
            page.pick()
            self.assertTrue(page.songwriter.get())                           # picking the song chat turns it back on
            self.assertFalse(window.rpg.SONGS if getattr(window, "rpg", None) else C.ChatPage.SONGS is False)
            page.new_chat()
            page.storyteller.set(True)
            page.stories_switched()
            self.assertFalse(page.songwriter.get())                          # one helper at a time
            page.entry.insert("1.0", "A story about a lighthouse")
            page.send()
            self.until(root, lambda: page.answer is None)
            self.assertIn("You are a storyteller", Ollama.asked[-1]["messages"][0]["content"])
            self.assertNotIn("The Fare", json.dumps(Ollama.asked[-1]["messages"]))        # the sample is only for cutscenes
            page.entry.insert("1.0", "Now a cutscene about a lighthouse")
            page.send()
            self.until(root, lambda: page.answer is None)
            sent = Ollama.asked[-1]["messages"]
            self.assertIn("CUTSCENE: The Fare", sent[2]["content"])
            self.assertTrue(sent[-1]["content"].startswith("Now a cutscene about a lighthouse\n\n(For anyone I haven't named"))
            self.assertEqual([m["content"] for m in page.chat["messages"] if m["role"] == "user"][-1], "Now a cutscene about a lighthouse")
            self.assertNotIn("The Fare", json.dumps(page.chat))                           # and never saved in the chat
            page.chat["messages"].append({"role": "assistant", "content": "CUTSCENE: X\n\n[Elena waits by the door.]\n\nELEAN: Hello.\n\n[Then Elena leaves.]"})
            page.answered(page.chat["messages"][-1])
            self.assertIn("two ways", page.chat["messages"][-1]["note"])
            page.songwriter.set(True)
            page.songs_switched()
            self.assertFalse(page.storyteller.get())
        finally:
            root.destroy()

    def test_loading_and_unloading(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            page = window.chat
            self.until(root, lambda: page.model.get() == "seer")
            root.update()
            self.assertEqual(Ollama.loads, [])                       # nothing is loaded while the jobs are shown
            window.switch("chat")
            self.until(root, lambda: "seer" in page.loaded)          # opening the chat loads its AI
            self.assertEqual(Ollama.loads[0][0], "seer")
            self.assertIn("In memory", page.memory_note.cget("text"))
            self.assertEqual(page.load_button.cget("text"), "Unload")
            page.load_or_unload()
            self.until(root, lambda: "seer" not in page.loaded)
            self.assertEqual(Ollama.loads[-1], ("seer", 0))
            self.assertEqual(page.load_button.cget("text"), "Load")
            page.model.set("coder")                                  # another chat AI: remembered and loaded
            page.picked()
            self.until(root, lambda: "coder" in page.loaded)
            self.assertIn("chat_model: coder", C.settings_tab.SETTINGS.read_text())
            self.assertEqual(window.settings.chat.get(), "coder")
            self.assertNotIn("model: coder", C.settings_tab.SETTINGS.read_text().replace("chat_model", ""))   # building keeps its AI
            window.running = {"game": 1}
            page.busy_jobs = lambda: ["game"]
            page.model.set("seer")                                   # the main AI, busy building: it stays
            Ollama.memory["seer"] = True
            page.look_at_memory()
            self.until(root, lambda: "seer" in page.loaded)
            page.load_or_unload()
            self.assertIn("stays in memory", self.said[-1])
        finally:
            root.destroy()

    def test_a_missing_ai_isnt_swapped_for_another_unasked(self):
        C.settings_tab.SETTINGS.write_text(C.settings_tab.SETTINGS.read_text() + "chat_model: not_installed\n")
        root = tk.Tk()
        try:
            window = W.Window(root)
            page = window.chat
            window.switch("chat")
            self.until(root, lambda: page.model.get() == "coder")    # the first in the list is shown, but not loaded
            time.sleep(0.3)
            root.update()
            self.assertEqual(Ollama.loads, [])
            self.assertIn("isn't installed", page.note.cget("text"))
        finally:
            root.destroy()

    def test_the_memory_window(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            page = window.rpg
            Ollama.memory.update({"seer": True, "coder": True})
            memory = C.MemoryWindow(page)
            buttons = lambda: [b for row in memory.rows.winfo_children() for b in row.winfo_children()
                               if isinstance(b, C.ttk.Button) and b.cget("text") == "Unload"]
            self.until(root, lambda: len(buttons()) == 2)
            self.assertIn("In all: 4.4 GB", memory.total.cget("text"))
            names = [row.winfo_children()[0].cget("text") for row in memory.rows.winfo_children()]
            buttons()[names.index("coder")].invoke()                  # the AI the page doesn't use can be unloaded too
            self.until(root, lambda: "coder" not in Ollama.memory)
            self.assertIn(("coder", 0), Ollama.loads)
            self.until(root, lambda: list(memory.last) == ["seer"] and len(buttons()) == 1)
            page.busy_jobs = lambda: ["game"]                         # the AI a build uses can't be unloaded here
            memory.shown = None
            memory.show(memory.last)
            self.assertEqual(buttons(), [])
            self.assertIn("being built", " ".join(w.cget("text") for row in memory.rows.winfo_children()
                                                  for w in row.winfo_children() if isinstance(w, tk.Label)))
        finally:
            root.destroy()

    def test_another_ai_takes_the_old_ones_place(self):
        root = tk.Tk()
        try:
            window = W.Window(root)
            page = window.chat
            Ollama.memory["left-over"] = True                        # another AI is still in memory (left by a practice run)
            window.switch("chat")
            self.until(root, lambda: "seer" in page.loaded)
            self.assertNotIn("left-over", Ollama.memory)             # it went first, so the two don't fill the memory
            self.assertIn(("left-over", 0), Ollama.loads)
            page.model.set("coder")                                  # two big AIs don't fit: the old one goes first
            page.picked()
            self.until(root, lambda: "coder" in page.loaded and "seer" not in page.loaded)
            self.assertEqual(Ollama.loads[-2:], [("seer", 0), ("coder", C.STAY)])
            self.assertEqual(window.rpg.model.get(), "coder")        # the RPG uses the same AI
        finally:
            root.destroy()

    def test_reading_the_request(self):
        self.assertEqual(C.build_request(REQUEST_ANSWER)[0], "lantern_run")
        self.assertTrue(C.build_request(REQUEST_ANSWER)[1].startswith("A small lantern"))
        self.assertEqual(C.build_request("**NAME:** star-fall\n**REQUEST:** Stars fall."), ("star_fall", "Stars fall."))
        self.assertEqual(C.build_request("Just a description."), ("", "Just a description."))

    def test_long_chats_and_files(self):
        old = [{"role": r, "content": f"{n} " + "x" * 9000} for n in range(20) for r in ("user", "assistant")]
        kept, left_out = C.fit(old + [{"role": "user", "content": "new"}], 32768)
        self.assertEqual((kept[0]["role"], kept[-1]["content"]), ("user", "new"))
        self.assertEqual(len(kept) + left_out, 41)
        self.assertLess(sum(C.size(m) for m in kept), 32768 - C.REPLY_ROOM)
        self.assertRaises(C.Unusable, C.fit, [{"role": "user", "content": "x" * 200000}], 32768)
        long = self.dir / "long.txt"
        long.write_text("x" * (C.MOST_TEXT + 1))
        self.assertRaisesRegex(C.Unusable, "too long", C.read_attachment, long)
        (self.dir / "odd.txt").write_bytes("caf\u00e9".encode("cp1252"))
        self.assertEqual(C.read_attachment(self.dir / "odd.txt")["text"], "caf\u00e9")

    def test_code_blocks(self):
        self.assertEqual(C.pieces("a\n```py\nx = 1\n```\nb"), [("text", "a"), ("code", "py", "x = 1"), ("text", "b")])
        self.assertEqual(C.pieces("```\nnot finished"), [("code", "", "not finished")])
        self.assertEqual(C.suggested_name("gdscript"), "program.gd")

    def test_damaged_chat_is_skipped(self):
        C.CHATS.mkdir()
        (C.CHATS / "x.json").write_text("{half")
        self.assertEqual(C.load_chats(C.CHATS), [])

    def test_no_ollama(self):
        said = []
        C.talk("http://127.0.0.1:9", "m", set(), [{"role": "user", "content": "hi"}], 8192, lambda *a: said.append(a), threading.Event())
        self.assertEqual(said[0][0], "error")


if __name__ == "__main__":
    unittest.main(verbosity=2)
