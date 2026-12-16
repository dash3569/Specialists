"""Runs inside the sandbox: start a tkinter program, poke at it, report errors.

Usage: python3 harness.py PROGRAM SECONDS

Prints "HARNESS: ..." marker lines that specialists.py reads. Any error inside a
tkinter callback (timers, mouse, keyboard) is printed in full and counted.

Once a second it also prints a "HARNESS: watch" line: what is on screen (the
text shown, how many things there are, which ones are moving and their colours).
Together they are the play log, so the reviewer can see what actually happened.
Some clicks are aimed at things that are moving, so a shooting game gets hits.
A button that says START, PLAY, RESUME (or RESTART once the game is over) is clicked
on purpose, because random clicks can miss it and then only the title screen is tested.
"""
import os
import random
import re
import runpy
import subprocess
import sys
import traceback
from collections import Counter
from pathlib import Path

if Path("/home").exists():
    print("HARNESS: not isolated", flush=True)
    sys.exit(3)

import builtins
import tkinter as tk

program, seconds = sys.argv[1], float(sys.argv[2])
options = sys.argv[3].split(",") if len(sys.argv) > 3 else []
sys.argv = [program]
errors = 0
started = False
finished = False
KEYS = ["Left", "Right", "Up", "Down", "space", "Return", "a", "d", "w", "s", "p", "x", "z", "1", "2"]


def report_error(self, kind, value, tb):
    global errors
    errors += 1
    print("HARNESS: callback error", flush=True)
    traceback.print_exception(kind, value, tb, file=sys.stdout)
    sys.stdout.flush()
    if errors >= 3:
        finish(self, early=False)


tk.Tk.report_callback_exception = report_error


def all_widgets(widget):
    found = [widget]
    for child in widget.winfo_children():
        found += all_widgets(child)
    return found


def poke(root):
    """Simulate one random mouse or keyboard action, then schedule the next."""
    if finished:
        return
    try:
        targets = [w for w in all_widgets(root) if w.winfo_ismapped()] or [root]
        w = random.choice(targets)
        x = random.randrange(max(w.winfo_width(), 1))
        y = random.randrange(max(w.winfo_height(), 1))
        roll = random.random()
        moving = moving_now(root)
        # About 1 aimed click and 1 random click a second, so a game's ammo isn't all wasted.
        if moving and roll < 0.04:
            canvas, (x, y) = random.choice(moving)       # aim at something that is moving
            pointer[0] = (x, y)
            canvas.event_generate("<Motion>", x=x, y=y)
            canvas.event_generate("<ButtonPress-1>", x=x, y=y)
            canvas.event_generate("<ButtonRelease-1>", x=x, y=y)
        elif roll < 0.45:
            pointer[0] = (x, y)
            w.event_generate("<Motion>", x=x, y=y)
        elif roll < 0.49:
            pointer[0] = (x, y)
            w.event_generate("<ButtonPress-1>", x=x, y=y)
            w.event_generate("<ButtonRelease-1>", x=x, y=y)
        elif roll < 0.5:
            w.event_generate("<ButtonPress-3>", x=x, y=y)
            w.event_generate("<ButtonRelease-3>", x=x, y=y)
        else:
            key = random.choice(KEYS)
            if root.focus_get() is None and "focus" in options:
                # No window manager on the test screen, so nothing gives the window keyboard focus,
                # and Tk drops key presses sent to an unfocused window. Take the focus ourselves.
                root.focus_force()
            target = root.focus_get() or w
            target.event_generate("<KeyPress>", keysym=key)
            target.event_generate("<KeyRelease>", keysym=key)
    except tk.TclError:
        pass                      # the widget went away; carry on
    except Exception as e:        # a mistake in the tester itself must not count against the program
        print(f"HARNESS: tester problem: {e!r}", flush=True)
    try:
        root.after(40, poke, root)
    except tk.TclError:
        pass


sounds_this_second = Counter()
sounds_total = Counter()


def sound_played(name):
    """Called by the sound kit (instead of playing anything) while under test."""
    sounds_this_second[name] += 1
    sounds_total[name] += 1


builtins._specialists_sound_played = sound_played

last_seen = {}        # canvas -> list of recent Counters of drawn things, one per poke
watch_seen = {}       # canvas -> Counter of drawn things, from the previous watch line
watch_time = [0]
pointer = [(-999, -999)]   # where the tester last put the mouse


def canvases(root):
    return [w for w in all_widgets(root) if isinstance(w, tk.Canvas) and w.winfo_ismapped()]


def colour(canvas, item):
    for option in ("fill", "outline"):
        try:
            value = canvas.itemcget(item, option)
        except tk.TclError:
            continue
        if value:
            return value
    return "?"


def drawn(canvas):
    """What the canvas shows, as a Counter of (kind, colour, position).

    Compared by what is drawn where, not by item number, so it works the same for
    games that move their items and games that delete and redraw every frame.
    """
    found = Counter()
    for item in canvas.find_all():
        if canvas.itemcget(item, "state") == "hidden":
            continue
        kind = canvas.type(item)
        what = canvas.itemcget(item, "text") if kind == "text" else colour(canvas, item)
        found[(kind, what, tuple(round(c) for c in canvas.coords(item)))] += 1
    return found


def center(coords):
    xs, ys = coords[0::2], coords[1::2]
    return (sum(xs) / len(xs), sum(ys) / len(ys)) if xs else None


def moving_now(root):
    """Things that appeared or moved in the last half second, away from the mouse."""
    moving = []
    for canvas in canvases(root):
        now = drawn(canvas)
        history = last_seen.setdefault(canvas, [])
        history.append(now)
        if len(history) < 13:
            continue
        before = history.pop(0)  # the screen about half a second ago (slow things move too little in 40 ms)
        for kind, _, coords in (now - before):
            spot = center(coords)
            if kind in ("text", "line") or not spot:
                continue        # a line's middle is a trail, not the thing itself
            xs, ys = coords[0::2], coords[1::2]
            if max(xs) - min(xs) > 60 or max(ys) - min(ys) > 60:
                continue        # big shapes are scenery or explosions
            px, py = pointer[0]
            if abs(spot[0] - px) < 60 and abs(spot[1] - py) < 60:
                continue        # the crosshair, or an explosion where we just clicked
            if 0 <= spot[0] <= canvas.winfo_width() and 0 <= spot[1] <= canvas.winfo_height():
                moving.append((canvas, (int(spot[0]), int(spot[1]))))
    return moving


def canvas_words(canvas, item):
    """The words a canvas item shows. Words drawn as a picture count when the picture is
    tagged with them in capitals (small letters are a program's own labels, like "enemy")."""
    kind = canvas.type(item)
    if canvas.itemcget(item, "state") == "hidden":
        return ""
    if kind == "text":
        return canvas.itemcget(item, "text")
    if kind == "image":
        return " ".join(t for t in canvas.gettags(item) if t == t.upper())
    return ""


START = re.compile(r"\W*(start|play|begin|resume|continue)\b", re.I)
AGAIN = re.compile(r"\W*(restart|play again|new game|try again)\b", re.I)
OVER = re.compile(r"game over|you (win|won|lose|lost|died)", re.I)
MAX_START_CLICKS = 3           # per button: one that is always on screen must not keep restarting the game
start_clicks = Counter()
clicked_this_second = []


def press_start(root):
    """Click the start button if one is showing, then look again a little later."""
    if finished:
        return
    try:
        found = []             # (words, widget, x, y)
        for w in all_widgets(root):
            if not w.winfo_ismapped():
                continue
            if isinstance(w, tk.Canvas):
                for item in w.find_all():
                    words = canvas_words(w, item)
                    box = w.bbox(item) if words else None
                    if box:
                        found.append((words, w, int((box[0] + box[2]) / 2 - w.canvasx(0)),
                                      int((box[1] + box[3]) / 2 - w.canvasy(0))))
            else:
                try:
                    found.append((str(w.cget("text")), w, w.winfo_width() // 2, w.winfo_height() // 2))
                except tk.TclError:
                    pass
        over = any(OVER.search(f[0]) for f in found)
        # Short texts only: a sentence that begins with "Play" is an instruction, not a button.
        ready = [f for f in found if len(f[0]) <= 24 and start_clicks[f[0]] < MAX_START_CLICKS
                 and ((over and AGAIN.match(f[0])) or (START.match(f[0]) and not AGAIN.match(f[0])))]
        if ready:
            words, w, x, y = ready[0]
            start_clicks[words] += 1
            clicked_this_second.append(words)
            pointer[0] = (x, y)
            w.event_generate("<Enter>", x=x, y=y)       # a tkinter Button only reacts when the mouse is on it
            w.event_generate("<Motion>", x=x, y=y)
            w.event_generate("<ButtonPress-1>", x=x, y=y)
            w.event_generate("<ButtonRelease-1>", x=x, y=y)
    except tk.TclError:
        pass
    except Exception as e:
        print(f"HARNESS: tester problem: {e!r}", flush=True)
    try:
        root.after(1500, press_start, root)
    except tk.TclError:
        pass


def counted(keys):
    tally = Counter(colour for kind, colour, _ in keys if kind != "text")
    top = tally.most_common(6)
    return ", ".join(f"{c} x{n}" for c, n in top) + (" ..." if len(tally) > 6 else "")


def watch(root):
    """Print one line of the play log: what the screen shows this second."""
    if finished:
        return
    watch_time[0] += 1
    parts = []
    try:
        texts = []
        for w in all_widgets(root):
            if isinstance(w, tk.Canvas) and w.winfo_ismapped():
                now = drawn(w)
                before = watch_seen.get(w, Counter())
                watch_seen[w] = now
                changed = list((now - before).elements())
                gone = sum((before - now).values())
                shapes = sum(n for k, n in now.items() if k[0] != "text")
                stacked = sum(n - 1 for k, n in now.items() if k[0] != "text" and n > 1)
                parts.append(f"{shapes} shapes on screen ({stacked} stacked exactly on top of an identical one); "
                             "appeared or moved in the last second: "
                             + (counted(changed) or "nothing") + f"; disappeared: {gone}")
                texts += [k[1] for k in now if k[0] == "text"]
                texts += [canvas_words(w, i) for i in w.find_all() if w.type(i) == "image"]
            elif w.winfo_ismapped():
                try:
                    text = w.cget("text")
                except tk.TclError:
                    text = ""
                if text:
                    texts.append(str(text))
        shown = " | ".join(" ".join(t.split()) for t in texts if t.strip())
        if shown:
            parts.append(f'text: "{shown[:240]}"')
        if clicked_this_second:
            parts.append("the tester clicked: " + ", ".join(f'"{t}"' for t in clicked_this_second))
            clicked_this_second.clear()
        if sounds_this_second:
            parts.append("sounds: " + ", ".join(f"{n} x{c}" for n, c in sounds_this_second.most_common()))
            sounds_this_second.clear()
    except tk.TclError:
        pass
    except Exception as e:
        print(f"HARNESS: tester problem: {e!r}", flush=True)
    print(f"HARNESS: watch {watch_time[0]}s: " + ("; ".join(parts) or "nothing to report"), flush=True)
    try:
        root.after(1000, watch, root)
    except tk.TclError:
        pass


def screenshot():
    try:
        subprocess.run(["xwd", "-root", "-silent", "-out", "/workspace/screenshot.xwd"],
                       timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def finish(root, early):
    global finished
    if finished:
        return
    finished = True
    if sounds_total:
        print("HARNESS: sounds played: " + ", ".join(f"{n} x{c}" for n, c in sounds_total.most_common()),
              flush=True)
    print(f"HARNESS: finishing, {errors} error(s)", flush=True)
    try:
        root.destroy()
    except tk.TclError:
        pass


original_mainloop = tk.Misc.mainloop


def mainloop(self, n=0):
    global started
    if not started:
        started = True
        root = self._root()
        print("HARNESS: mainloop", flush=True)
        root.after(400, poke, root)
        root.after(1000, watch, root)
        root.after(1300, press_start, root)
        root.after(int(seconds * 700), screenshot)
        root.after(int(seconds * 1000), finish, root, False)
    original_mainloop(self, n)
    if not finished:
        print("HARNESS: closed early", flush=True)


tk.Misc.mainloop = mainloop
tk.mainloop = lambda n=0: mainloop(tk._default_root, n)

sys.path.insert(0, os.path.dirname(os.path.abspath(program)))   # so the game can import the sound kit
try:
    runpy.run_path(program, run_name="__main__")
except SystemExit as e:
    code = e.code if isinstance(e.code, int) else 0
    print(f"HARNESS: program exited ({code})", flush=True)
    os._exit(0 if code == 0 and errors == 0 else 1)
except BaseException:
    traceback.print_exc(file=sys.stdout)
    print("HARNESS: crashed", flush=True)
    os._exit(1)
print("HARNESS: ended", flush=True)
os._exit(1 if errors else 0)
