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

program, seconds = sys.argv[1], float(sys.argv[2])
options = sys.argv[3].split(",") if len(sys.argv) > 3 else []
sys.argv = [program]
WINDOWS = os.name == "nt"

if WINDOWS:
    if "guard" not in options:              # Windows has no sandbox: the guard below is the protection
        print("HARNESS: not isolated", flush=True)
        sys.exit(3)
elif Path("/home").exists():
    print("HARNESS: not isolated", flush=True)
    sys.exit(3)

if WINDOWS:
    # The program's window goes on a desktop of its own that nobody sees, so the test never covers
    # the owner's windows or takes their keyboard. Must happen before the first window is made.
    import ctypes
    import zlib
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    user32.CreateDesktopW.restype = wintypes.HANDLE
    user32.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD,
                                      wintypes.DWORD, ctypes.c_void_p]
    user32.SetThreadDesktop.argtypes = [wintypes.HANDLE]
    user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                                ctypes.c_void_p, wintypes.UINT]
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    if "visible" not in options:
        desktop = user32.CreateDesktopW(f"SpecialistsTest{os.getpid()}", None, None, 0, 0x10000000, None)
        if not desktop or not user32.SetThreadDesktop(desktop):
            print(f"HARNESS: tester problem: no hidden desktop (error {ctypes.get_last_error()})", flush=True)

import builtins
import tkinter as tk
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


def vanished(before, now):
    """How many shapes went away since the last second. Text that changed is not a shape going away, and neither is
    a shape that moved: it is counted per kind and colour, as what was there before minus what is there now."""
    was, is_now = Counter(), Counter()
    for (kind, colour, _), n in before.items():
        if kind != "text":
            was[(kind, colour)] += n
    for (kind, colour, _), n in now.items():
        if kind != "text":
            is_now[(kind, colour)] += n
    return sum((was - is_now).values())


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
                gone = vanished(before, now)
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


def screenshot(root=None):
    if WINDOWS:
        try:
            with harness_access():
                windows_screenshot(root)
        except Exception as e:
            print(f"HARNESS: tester problem: screenshot failed: {e!r}", flush=True)
        return
    try:
        subprocess.run(["xwd", "-root", "-silent", "-out", "/workspace/screenshot.xwd"],
                       timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


class BITMAPINFOHEADER(ctypes.Structure if WINDOWS else object):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32)] if WINDOWS else []


def grab(hwnd, width, height, flags):
    """The window's picture as BGRA bytes, drawn by the window itself (works on a hidden desktop)."""
    screen = user32.GetDC(hwnd)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, width, height)
    old = gdi32.SelectObject(memory, bitmap)
    try:
        user32.PrintWindow(hwnd, memory, flags)
        header = BITMAPINFOHEADER()
        header.biSize, header.biWidth, header.biHeight = ctypes.sizeof(header), width, -height
        header.biPlanes, header.biBitCount, header.biCompression = 1, 32, 0
        pixels = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(memory, bitmap, 0, height, pixels, ctypes.byref(header), 0)
        return pixels.raw
    finally:
        gdi32.SelectObject(memory, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(hwnd, screen)


def windows_screenshot(root):
    """Save the program's window as screenshot.png in the workspace (plain zlib: nothing to install)."""
    root.update_idletasks()
    hwnd = root.winfo_id()
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    if width < 2 or height < 2:
        return
    pixels = b""
    for flags in (3, 1, 0):         # 3: everything incl. what the screen composer draws; 1: client area
        pixels = grab(hwnd, width, height, flags)
        if len(set(pixels[i:i + 3] for i in range(0, len(pixels), 4 * 97))) > 1:
            break                    # not one flat colour: a real picture
    rgb = bytearray(width * height * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = pixels[2::4], pixels[1::4], pixels[0::4]
    rows = b"".join(b"\0" + bytes(rgb[y * width * 3:(y + 1) * width * 3]) for y in range(height))

    def chunk(kind, data):
        return (len(data).to_bytes(4, "big") + kind + data
                + (zlib.crc32(kind + data) & 0xFFFFFFFF).to_bytes(4, "big"))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", width.to_bytes(4, "big") + height.to_bytes(4, "big") + bytes([8, 2, 0, 0, 0]))
           + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))
    with open(os.path.join(os.path.dirname(os.path.abspath(program)), "screenshot.png"), "wb") as f:
        f.write(png)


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
        root.after(int(seconds * 700), screenshot, root)
        root.after(int(seconds * 1000), finish, root, False)
    original_mainloop(self, n)
    if not finished:
        print("HARNESS: closed early", flush=True)


tk.Misc.mainloop = mainloop
tk.mainloop = lambda n=0: mainloop(tk._default_root, n)

# ---------- the Windows guard ----------
# Linux runs the program in bubblewrap, which can't see the owner's files at all. Windows has nothing
# like it, so Python's own audit hooks stand guard: every file the program opens, every program it
# tries to start and every network connection is checked first. It is meant for code written by the
# owner's own AI models, not for code written to break out on purpose.

guard_off = [False]           # True while the tester itself works (screenshots)


class harness_access:
    def __enter__(self):
        guard_off[0] = True

    def __exit__(self, *exc):
        guard_off[0] = False


BLOCKED = {
    "subprocess.Popen": "starting another program", "os.system": "starting another program",
    "os.exec": "starting another program", "os.spawn": "starting another program",
    "os.posix_spawn": "starting another program", "os.startfile": "opening files or programs",
    "os.kill": "stopping other programs", "ctypes.dlopen": "loading system libraries",
    "ctypes.call_function": "calling Windows directly", "socket.connect": "using the network",
    "socket.bind": "using the network", "socket.sendto": "using the network",
    "socket.getaddrinfo": "using the network", "socket.gethostbyname": "using the network",
    "winreg.OpenKey": "reading the Windows registry", "winreg.CreateKey": "changing the Windows registry",
    "winreg.ConnectRegistry": "reading the Windows registry", "webbrowser.open": "opening a web browser",
}
WRITE_EVENTS = {"os.remove": [0], "os.rename": [0, 1], "os.mkdir": [0], "os.rmdir": [0], "os.chmod": [0],
                "os.truncate": [0], "os.utime": [0], "shutil.rmtree": [0], "shutil.copyfile": [1],
                "shutil.move": [0, 1], "os.symlink": [1], "os.link": [1]}
READ_EVENTS = {"os.listdir": [0], "os.scandir": [0], "glob.glob": [0]}


def install_guard():
    scratch = os.path.dirname(os.path.dirname(os.path.abspath(program)))   # workspace and home live here
    norm = lambda p: os.path.normcase(os.path.abspath(p))
    readable = [norm(p) for p in {sys.base_prefix, sys.prefix, sys.exec_prefix, scratch}]
    writable = [norm(scratch)]

    def inside(path, roots):
        if isinstance(path, int) or path is None:
            return True          # an already open file
        if isinstance(path, bytes):
            path = path.decode(errors="replace")
        path = norm(os.fspath(path) or ".")
        return any(path == r or path.startswith(r.rstrip(os.sep) + os.sep) for r in roots)

    def refuse(what):
        print(f"HARNESS: blocked: the program tried {what}", flush=True)
        raise PermissionError(f"The Specialists test blocked this: {what}. A game must only use its own "
                              "folder and the player's home folder, and must not start programs or use the network.")

    def hook(event, args):
        if guard_off[0]:
            return
        if event in BLOCKED:
            refuse(BLOCKED[event])
        elif event == "import" and args and str(args[0]).split(".")[0] in ("ctypes", "_ctypes"):
            refuse("calling Windows directly (ctypes)")
        elif event == "open":
            path, mode, flags = (list(args) + [None, None, 0])[:3]
            writing = bool(mode and any(c in str(mode) for c in "wax+")) or bool(
                (flags or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
            if not inside(path, writable if writing else readable):
                refuse(f"{'writing' if writing else 'reading'} a file outside the game's folders ({path})")
        elif event in WRITE_EVENTS:
            for i in WRITE_EVENTS[event]:
                if i < len(args) and not inside(args[i], writable):
                    refuse(f"changing files outside the game's folders ({args[i]})")
        elif event in READ_EVENTS:
            for i in READ_EVENTS[event]:
                if i < len(args) and args[i] is not None and not inside(args[i], readable):
                    refuse(f"looking through folders outside the game's folders ({args[i]})")

    # The tester keeps its own hold on ctypes (for screenshots); forget it here, so a game's
    # "import ctypes" really imports, and the import can be refused.
    for name in [n for n in sys.modules if n.split(".")[0] in ("ctypes", "_ctypes")]:
        del sys.modules[name]
    sys.addaudithook(hook)


sys.path.insert(0, os.path.dirname(os.path.abspath(program)))   # so the game can import the sound kit
if WINDOWS:
    install_guard()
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
