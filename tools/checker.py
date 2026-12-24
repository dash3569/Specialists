"""Runs inside the sandbox: play a tkinter program on a fast clock and check that what must be true is true.

Usage: python3 checker.py PROGRAM CHECK_FILE...

Each check file has one function, check(play). It plays the game through `play` and uses assert. Every check gets
a freshly started game. The clock is made up: root.after() and time.time() follow it, so half a minute of play takes a
few seconds, and nothing depends on how busy the computer is.

Prints one line per check: "CHECKER: name PASS", "CHECKER: name FAIL" (the game is wrong) or "CHECKER: name BROKEN"
(the check itself has a mistake), then what happened, then "CHECKER: end".
"""
import builtins
import gc
import heapq
import itertools
import os
import random
import re
import runpy
import subprocess
import sys
import time
import traceback
from pathlib import Path

LIMIT = 45                  # real seconds for one check
START = re.compile(r"\W*(start|play|begin|new game)\b", re.I)


class GameError(Exception):
    """The game itself crashed while it was being checked."""


def run_all(program, files):
    for file in files:
        name = Path(file).stem
        try:
            out = subprocess.run([sys.executable, "-I", "-B", __file__, "--one", program, file], text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMIT).stdout
        except subprocess.TimeoutExpired:
            out = f"RESULT BROKEN\nIt took more than {LIMIT} seconds. Play fewer seconds in one check."
        head, _, rest = out.rpartition("RESULT ")
        if not rest:
            rest = "FAIL\nThe game ended before the check was finished.\n" + head[-1500:]
        verdict, _, detail = rest.partition("\n")
        print(f"CHECKER: {name} {verdict.strip()}\n{detail.strip()[-2500:]}\nCHECKER: end", flush=True)


def run_one(program, file):
    import tkinter as tk
    clock, queue, number = [0.0], [], itertools.count(1)
    cancelled, base = set(), time.time()

    def after(self, ms, func=None, *args):
        if func is None:
            clock[0] += float(ms)
            return None
        ident = f"after#check{next(number)}"
        wait = 1.0 if ms == "idle" else max(1.0, float(ms))
        heapq.heappush(queue, (clock[0] + wait, int(ident[11:]), ident, func, args))
        return ident

    tk.Misc.after = after
    tk.Misc.after_idle = lambda self, func, *args: after(self, "idle", func, *args)
    tk.Misc.after_cancel = lambda self, ident: cancelled.add(ident)
    time.time = lambda: base + clock[0] / 1000
    time.monotonic = time.perf_counter = lambda: 1000 + clock[0] / 1000
    time.sleep = lambda seconds: clock.__setitem__(0, clock[0] + seconds * 1000)

    pending, sounds = [], []
    builtins._specialists_sound_played = sounds.append       # the sound kit reports here instead of playing
    tk.Tk.report_callback_exception = lambda self, kind, value, tb: pending.append(
        "".join(traceback.format_exception(kind, value, tb)))

    class Play:
        def __init__(self, root):
            self._root, self.sounds, self.game = root, sounds, sys.modules["__main__"]

        def _look(self):
            if pending:
                raise GameError(pending[0])

        def run(self, seconds, each=None):
            """Let the game run. each() is called after every step of the game."""
            end = clock[0] + seconds * 1000
            while queue and queue[0][0] <= end:
                due, _, ident, func, args = heapq.heappop(queue)
                if ident in cancelled:
                    continue
                clock[0] = max(clock[0], due)
                try:
                    func(*args)
                except Exception:
                    raise GameError(traceback.format_exc()) from None
                self._look()
                if each and (not queue or queue[0][0] > clock[0]):
                    each()
            clock[0] = max(clock[0], end)
            self._root.update()
            self._look()

        def _send(self, event, key):
            self._root.focus_force()
            self._root.update()
            (self._root.focus_get() or self._root).event_generate(event, keysym=key)
            self._look()

        def press(self, *keys):
            for key in keys:
                self._send("<KeyPress>", key)
                self._send("<KeyRelease>", key)

        def hold(self, key):
            self._send("<KeyPress>", key)

        def release(self, key):
            self._send("<KeyRelease>", key)

        def wander(self, seconds, keys=("Up", "Down", "Left", "Right"), each=None):
            """Play badly: a random key about seven times a second."""
            for _ in range(max(1, round(seconds / 0.15))):
                self.press(random.choice(keys))
                self.run(0.15, each)

        def _widgets(self, w=None):
            w = w or self._root
            return [w] + [x for c in w.winfo_children() for x in self._widgets(c)]

        def click(self, x, y, button=1, widget=None):
            self._root.update()
            w = widget or next((w for w in self._widgets() if isinstance(w, tk.Canvas) and w.winfo_ismapped()), self._root)
            for event in ("<Enter>", "<Motion>", f"<ButtonPress-{button}>", f"<ButtonRelease-{button}>"):
                w.event_generate(event, x=int(x), y=int(y))
            self._look()

        def _texts(self):
            self._root.update()
            found = []
            for w in self._widgets():
                if not w.winfo_ismapped():
                    continue
                if isinstance(w, tk.Canvas):
                    for i in w.find_all():
                        if w.type(i) == "text" and w.itemcget(i, "state") != "hidden" and w.bbox(i):
                            b = w.bbox(i)
                            found.append((w.itemcget(i, "text"), w, (b[0] + b[2]) / 2 - w.canvasx(0),
                                          (b[1] + b[3]) / 2 - w.canvasy(0)))
                else:
                    try:
                        found.append((str(w.cget("text")), w, w.winfo_width() / 2, w.winfo_height() / 2))
                    except tk.TclError:
                        pass
            return [f for f in found if f[0].strip()]

        def text(self):
            """All the words on the screen."""
            return " | ".join(t[0] for t in self._texts())

        def click_text(self, words):
            """Click on the shortest text that contains these words."""
            hits = sorted((t for t in self._texts() if words.lower() in t[0].lower()), key=lambda t: len(t[0]))
            assert hits, f'"{words}" is not on the screen. The screen says: {self.text()[:300]}'
            _, w, x, y = hits[0]
            self.click(x, y, widget=w)

        def start(self):
            """Get from a title screen into the game, and wait out a short "get ready" message."""
            self.run(0.3)
            for way in ("click", "click", "Return", "space"):
                button = [t for t in self._texts() if len(t[0]) <= 24 and START.match(t[0])]
                if not button:
                    break
                words, w, x, y = button[0]
                self.click(x, y, widget=w) if way == "click" else self.press(way)
                self.run(0.3)
            else:
                still = [t[0] for t in self._texts() if t[0] == words]
                assert not still, f'The game does not start: clicking "{words}", Return and space all do nothing.'
            for _ in range(20):
                if not re.search(r"\bready\b", self.text(), re.I):
                    break
                self.run(0.25)

        def objects(self, class_name):
            """Every living object of this class in the game."""
            gc.collect()
            return [o for o in gc.get_objects() if type(o).__name__ == class_name and not isinstance(o, type)]

        def object(self, class_name):
            found = self.objects(class_name)
            if not found:
                raise LookupError(f"The game has no {class_name} object now.")
            return found[-1]

    def result(verdict, detail=""):
        print(f"\nRESULT {verdict}\n{detail}", flush=True)
        os._exit(0)

    def mainloop(self, n=0):
        root = self._root()
        root.deiconify()
        play = Play(root)
        random.seed(1)
        space = {"math": __import__("math"), "random": random}
        try:
            root.update()
            exec(compile(Path(file).read_text(), "check", "exec"), space)
            space["check"](play)
        except AssertionError as e:
            line = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == "check"]
            result("FAIL", (str(e) or f"line {line[-1] if line else '?'} of the check was not true")
                   + f"\nThe screen said: {play.text()[:300]}")
        except GameError as e:
            result("FAIL", f"The game crashed:\n{e}")
        except BaseException:
            result("BROKEN", traceback.format_exc()[-1500:])
        result("PASS")

    tk.Misc.mainloop = mainloop
    tk.mainloop = lambda n=0: mainloop(tk._default_root, n)
    sys.argv = [program]
    sys.path.insert(0, os.path.dirname(os.path.abspath(program)))
    try:
        runpy.run_path(program, run_name="__main__")
    except BaseException:
        result("FAIL", "The game crashed before its window started:\n" + traceback.format_exc()[-1500:])
    result("FAIL", "The game ended without starting its window.")


if __name__ == "__main__":
    if os.name != "nt" and Path("/home").exists():
        print("CHECKER: not isolated", flush=True)
        sys.exit(3)
    if sys.argv[1] == "--one":
        run_one(sys.argv[2], sys.argv[3])
    else:
        run_all(sys.argv[1], sys.argv[2:])
