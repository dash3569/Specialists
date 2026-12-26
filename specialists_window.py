#!/usr/bin/env python3
"""A window for the Specialists program: see your jobs, start and continue them,
look at the plan, the artist's look and sounds, test screenshots, and play the result.

It runs specialists.py underneath, exactly as the terminal commands do, so the two
can be mixed freely. Start it with:  python3 specialists_window.py
"""
import ctypes
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import messagebox, ttk

import settings_tab
from chat_tab import ChatPage
from rpg_tab import RpgPage
from settings_tab import SettingsTab

HOME = Path(__file__).resolve().parent
JOBS = HOME / "jobs"
REQUESTS = HOME / "requests"
LOGS = HOME / "logs"
PROGRAM = HOME / "specialists.py"
REFRESH_MS = 2000
STORY = "millbrook_story"        # the recipe whose jobs are stories, not games

BG, PANEL, TEXT, DIM, ACCENT, GOOD, BAD, WARN = ("#1e2128", "#272b33", "#e6e6e6", "#9aa3ad",
                                                 "#6cb6ff", "#7ee787", "#ff7b72", "#f2cc60")
WINDOWS = os.name == "nt"
SANS = "Segoe UI" if WINDOWS else "DejaVu Sans"
FONT = (SANS, 10)
BOLD = (SANS, 10, "bold")
TITLE = (SANS, 13, "bold")
MONO = ("Consolas" if WINDOWS else "DejaVu Sans Mono", 10)

PHASES = {"plan": "planning", "plan_ready": "plan ready", "art": "designing the look",
          "build": "building", "fix": "fixing a test failure", "review_fix": "fixing review problems",
          "review": "reviewing", "checks": "checking what must be true", "lessons": "writing lessons", "story_check": "checking the story",
          "story_repair": "improving the story", "story_words": "writing the words", "done": "done", "stuck": "stuck"}


# ---------- reading jobs and processes ----------

ARCHIVED = "archived.txt"     # a job folder with this file is hidden from the list (nothing is moved)


def is_archived(folder):
    return (Path(folder) / ARCHIVED).exists()


def read_job(folder):
    try:
        return json.loads((folder / "job.json").read_text())
    except (OSError, ValueError):
        return None


def read_text(path, limit=None):
    try:
        text = Path(path).read_text(errors="replace")
    except OSError:
        return ""
    return text[-limit:] if limit else text


def windows_alive(pid):
    """True if the Windows process with this id is still running."""
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)      # may only ask about it
    if not handle:
        return False
    code = ctypes.c_ulong()
    try:
        ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return code.value == 259                                         # STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def running_jobs():
    """Specialists commands running right now (from this window, the terminal, or anywhere): name -> pid."""
    found = {}
    if WINDOWS:       # no /proc: specialists.py leaves running.txt in the job's folder while it works
        for marker in JOBS.glob("*/running.txt"):
            try:
                pid = int(marker.read_text().strip())
            except (OSError, ValueError):
                continue
            if windows_alive(pid):
                found[marker.parent.name] = pid
        return found
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args = (proc / "cmdline").read_bytes().decode(errors="replace").split("\0")
        except OSError:
            continue
        for i, a in enumerate(args):
            if not a.endswith("specialists.py"):
                continue
            j = i + 1
            while j < len(args) and args[j].startswith("--"):      # skip options such as --settings FILE
                j += 1 if "=" in args[j] else 2
            if j + 1 < len(args) and args[j] in ("new", "continue", "fix"):
                found[args[j + 1]] = int(proc.name)
    return found


def fmt_time(seconds):
    seconds = int(seconds)
    if seconds >= 3600:
        return f"{seconds // 3600} h {seconds % 3600 // 60} min"
    return f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"


def describe(state, running):
    phase = state.get("phase", "?")
    label = PHASES.get(phase, phase)
    stages = state.get("stages") or []
    if phase in ("build", "fix") and stages:
        label += f" (stage {min(state.get('stage', 0) + 1, len(stages))} of {len(stages)})"
    if running:
        return label, ACCENT
    if phase == "done":
        return "done", GOOD
    if phase == "stuck":
        return "stuck: needs you", BAD
    if phase == "plan_ready":
        return "waiting for you: plan ready", WARN
    return f"paused ({label})", WARN


def live_line(name):
    """The newest 'words written' line for a running job, from whichever log it writes to."""
    candidates = list(LOGS.glob("*.log")) + list(HOME.glob("*.log"))
    candidates.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)
    for path in candidates[:6]:
        tail = read_text(path, 6000)
        if name not in read_text(path, 200000)[-200000:]:
            continue
        lines = [l.strip() for l in tail.splitlines() if l.strip()]
        for line in reversed(lines):
            if "words written" in line or "done in" in line or re.match(r"\d\d:\d\d:\d\d", line):
                return line
    return ""


# ---------- the terminal at the bottom ----------

class RawClick(ctypes.Structure):
    """The start of X's XIRawEvent: enough to see which mouse button was pressed."""
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                ("display", ctypes.c_void_p), ("extension", ctypes.c_int), ("evtype", ctypes.c_int),
                ("time", ctypes.c_ulong), ("deviceid", ctypes.c_int), ("sourceid", ctypes.c_int),
                ("detail", ctypes.c_int)]


class ClickMask(ctypes.Structure):
    _fields_ = [("deviceid", ctypes.c_int), ("mask_len", ctypes.c_int), ("mask", ctypes.c_char_p)]


class ClickCookie(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                ("display", ctypes.c_void_p), ("extension", ctypes.c_int), ("evtype", ctypes.c_int),
                ("cookie", ctypes.c_uint), ("data", ctypes.c_void_p)]


class XHelper:
    """The few things Tk can't do for another program's window inside ours: resize it, give it the
    keyboard, and tell when it is clicked. Only watches clicks; it never blocks the mouse or keyboard."""

    def __init__(self):
        self.x, self.xi = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXi.so.6")
        x, ptr, ulong, num = self.x, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int
        for name, result, args in (
                ("XOpenDisplay", ptr, [ctypes.c_char_p]), ("XSetErrorHandler", ptr, [ptr]),
                ("XDefaultRootWindow", ulong, [ptr]), ("XConnectionNumber", num, [ptr]),
                ("XQueryTree", num, [ptr, ulong] + [ptr] * 4), ("XFree", num, [ptr]),
                ("XQueryPointer", num, [ptr, ulong] + [ptr] * 7), ("XSync", num, [ptr, num]),
                ("XMoveResizeWindow", num, [ptr, ulong, num, num, ctypes.c_uint, ctypes.c_uint]),
                ("XSetInputFocus", num, [ptr, ulong, num, ulong]), ("XPending", num, [ptr]),
                ("XNextEvent", num, [ptr, ptr]), ("XGetEventData", num, [ptr, ptr]),
                ("XFreeEventData", None, [ptr, ptr])):
            getattr(x, name).restype, getattr(x, name).argtypes = result, args
        self.xi.XISelectEvents.argtypes = [ptr, ulong, ptr, num]
        self.xi.XIQueryVersion.argtypes = [ptr, ptr, ptr]
        self.display = x.XOpenDisplay(None)
        if not self.display:
            raise OSError("no X display")
        self.root = x.XDefaultRootWindow(self.display)
        self.fd = x.XConnectionNumber(self.display)
        # The terminal can close at any moment; X's normal answer to that would end this whole program
        self.ignore = ctypes.CFUNCTYPE(num, ptr, ptr)(lambda _d, _e: 0)
        major, minor = num(2), num(0)
        self.xi.XIQueryVersion(self.display, ctypes.byref(major), ctypes.byref(minor))
        mask = ClickMask(1, 2, bytes([0, 1 << 7]))        # all mice, XI_RawButtonPress (15)
        self.xi.XISelectEvents(self.display, self.root, ctypes.byref(mask), 1)
        x.XSync(self.display, 0)

    def safely(self, action):
        previous = self.x.XSetErrorHandler(ctypes.cast(self.ignore, ctypes.c_void_p))
        try:
            result = action()
            self.x.XSync(self.display, 0)
            return result
        finally:
            self.x.XSetErrorHandler(previous)

    def child(self, window):
        root, parent, count = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_uint()
        children = ctypes.POINTER(ctypes.c_ulong)()
        ok = self.safely(lambda: self.x.XQueryTree(
            self.display, window, *map(ctypes.byref, (root, parent, children, count))))
        if not ok or not count.value:
            return None
        found = children[0]
        self.x.XFree(children)
        return found

    def resize(self, window, width, height):
        self.safely(lambda: self.x.XMoveResizeWindow(self.display, window, 0, 0, max(width, 1), max(height, 1)))

    def focus(self, window):
        self.safely(lambda: self.x.XSetInputFocus(self.display, window, 2, 0))     # 2 = RevertToParent

    def windows_under_mouse(self):
        """Every window under the mouse, outermost first (a window covered by another isn't included)."""
        found, window = [], self.root
        while window and len(found) < 30:
            child, r = ctypes.c_ulong(), [ctypes.c_ulong()] + [ctypes.c_int() for _ in range(5)]
            ok = self.safely(lambda: self.x.XQueryPointer(
                self.display, window, ctypes.byref(r[0]), ctypes.byref(child), *map(ctypes.byref, r[1:])))
            window = child.value if ok else 0
            if window:
                found.append(window)
        return found

    def clicked(self):
        """True if a mouse button (not the wheel) was pressed since the last call."""
        event, hit = (ctypes.c_long * 24)(), False
        while self.x.XPending(self.display):
            self.x.XNextEvent(self.display, event)
            if self.x.XGetEventData(self.display, event):
                data = ctypes.cast(event, ctypes.POINTER(ClickCookie)).contents.data
                hit |= ctypes.cast(data, ctypes.POINTER(RawClick)).contents.detail in (1, 2, 3)
                self.x.XFreeEventData(self.display, event)
        return hit


try:
    PRCTL = ctypes.CDLL(None).prctl                  # Linux only; found now, because the new process may only call it
except (OSError, AttributeError, TypeError):
    PRCTL = None


def end_with_parent():
    """In the new xterm, before it starts: Linux ends it when this window's program ends, even when that is killed."""
    if PRCTL:
        PRCTL(1, signal.SIGTERM)                     # 1 = PR_SET_PDEATHSIG (not SIGHUP: nohup makes it ignored)


class Terminal(tk.Frame):
    """A real terminal (xterm) living inside the window, so full-screen programs such as Claude Code work."""

    KEYS = ("Ctrl Shift <Key>C: copy-selection(CLIPBOARD) \\n"
            "Ctrl Shift <Key>V: insert-selection(CLIPBOARD) \\n"
            "Shift <Key>Insert: insert-selection(CLIPBOARD)")

    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.proc = None
        self.holder = None
        self.fit_timer = None
        self.has_keyboard = False
        try:
            self.x = XHelper()
            self.tk.createfilehandler(self.x.fd, tk.READABLE, lambda *_: self.mouse_clicked())
        except (OSError, AttributeError):
            self.x = None      # the terminal still works, but keeps its first size
        self.winfo_toplevel().bind("<FocusIn>", self.window_focused, add="+")
        self.bind("<Destroy>", lambda event: self.stop() if event.widget is self else None, add="+")   # no xterm left behind
        self.note = tk.Frame(self, bg=PANEL)
        self.message = tk.Label(self.note, bg=PANEL, fg=DIM, font=FONT)
        self.message.pack(pady=(24, 8))
        ttk.Button(self.note, text="Open terminal", command=self.start).pack()

    def start(self):
        if self.running():
            return
        if not shutil.which("xterm"):
            self.show_note("The terminal needs xterm. Install it with:  sudo apt install xterm")
            return
        self.note.pack_forget()
        # A fresh holder each time: X destroys the old one's contents when a terminal ends
        if self.holder:
            self.holder.destroy()
        self.holder = tk.Frame(self, bg=PANEL)
        self.holder.pack(fill="both", expand=True)
        self.holder.bind("<Configure>", self.resized)
        self.update_idletasks()
        self.proc = subprocess.Popen(
            ["xterm", "-into", str(self.holder.winfo_id()), "-tn", "xterm-256color", "-u8",
             "-fa", MONO[0], "-fs", str(MONO[1]), "-bg", PANEL, "-fg", TEXT, "-cr", ACCENT,
             "-b", "6", "-bw", "0", "-sl", "5000", "+sb", "-geometry", "300x80",
             "-xrm", "XTerm*selectToClipboard: true",
             "-xrm", "XTerm*VT100.translations: #override " + self.KEYS],
            cwd=str(HOME), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            preexec_fn=end_with_parent)
        self.after(500, self.watch)
        for delay in (400, 1200, 3000):      # xterm takes a moment to appear; then fit it to the panel
            self.after(delay, self.fit)

    def resized(self, _event=None):
        if self.fit_timer:
            self.after_cancel(self.fit_timer)
        self.fit_timer = self.after(80, self.fit)

    def fit(self):
        """Make xterm fill the panel. Tk doesn't pass size changes on to it, so ask X directly."""
        self.fit_timer = None
        xterm = self.xterm()
        if xterm:
            self.x.resize(xterm, self.holder.winfo_width(), self.holder.winfo_height())

    def xterm(self):
        """xterm's own window inside the panel, once it has appeared."""
        return self.x.child(self.holder.winfo_id()) if self.x and self.holder and self.running() else None

    def mouse_clicked(self):
        """Clicking the terminal gives it the keyboard until you click somewhere else in the window."""
        if not self.x.clicked() or not self.holder:
            return
        under, xterm = self.x.windows_under_mouse(), self.xterm()
        if xterm and xterm in under:
            self.take_keyboard()
        elif self.winfo_toplevel().winfo_id() in under:
            if self.has_keyboard:
                self.has_keyboard = False
                self.winfo_toplevel().focus_force()

    def take_keyboard(self):
        xterm = self.xterm()
        if xterm and self.winfo_viewable():
            self.has_keyboard = True
            self.x.focus(xterm)

    def window_focused(self, event):
        # Coming back to this window (Alt+Tab, say): carry on typing in the terminal if that's where you were
        if self.has_keyboard and event.widget is self.winfo_toplevel():
            self.after(50, lambda: self.has_keyboard and self.take_keyboard())

    def watch(self):
        if self.running():
            self.after(500, self.watch)
        elif self.proc:
            self.proc = None
            self.lose_keyboard()
            self.show_note("The terminal was closed.")

    def lose_keyboard(self):
        if self.has_keyboard:
            self.has_keyboard = False
            self.winfo_toplevel().focus_force()

    def show_note(self, text):
        if self.holder:
            self.holder.destroy()
            self.holder = None
        self.message.config(text=text)
        self.note.pack(fill="both", expand=True)

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def busy_with(self):
        """Name of the program running in the terminal, or "" if it is just sitting at the prompt."""
        def children(pid):
            try:
                return Path(f"/proc/{pid}/task/{pid}/children").read_text().split()
            except OSError:
                return []
        if not self.running():
            return ""
        for shell in children(self.proc.pid):
            for program in children(shell):
                return read_text(f"/proc/{program}/comm").strip() or "a program"
        return ""

    def stop(self):
        if self.x:
            try:
                self.tk.deletefilehandler(self.x.fd)
            except tk.TclError:
                pass
        if self.running():
            self.proc.terminate()
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None


class WindowsTerminal(tk.Frame):
    """Windows can't put a terminal inside another window, so this panel opens one beside it,
    already in the Specialists folder (for specialists.py commands or Claude Code)."""

    def __init__(self, parent):
        super().__init__(parent, bg=PANEL)
        tk.Label(self, text="Terminal commands run in a window of their own on Windows.", bg=PANEL, fg=DIM,
                 font=FONT).pack(pady=(24, 8))
        ttk.Button(self, text="Open a terminal in the Specialists folder", command=self.open).pack()
        tk.Label(self, text="In it, type for example:   specialists status", bg=PANEL, fg=DIM,
                 font=MONO).pack(pady=(10, 0))

    def open(self):
        if shutil.which("wt"):
            subprocess.Popen(["wt", "-d", str(HOME)])
        else:
            subprocess.Popen(["cmd", "/k", "title Specialists"], cwd=str(HOME),
                             creationflags=subprocess.CREATE_NEW_CONSOLE)

    def start(self):
        pass

    def stop(self):
        pass

    def busy_with(self):
        return ""

    def lose_keyboard(self):
        pass

    def take_keyboard(self):
        pass


# ---------- the window ----------

class Window:
    def __init__(self, root):
        self.root = root
        self.selected = None
        self.images = {}
        self.shown = {}          # tab -> what is shown, so text isn't reset while you scroll
        root.title("Specialists")
        root.geometry("1240x960")
        root.minsize(900, 560)
        root.configure(bg=BG)
        self.style()
        self.build()
        self.timer = None
        self.refresh()
        root.bind("<Destroy>", self.closed)
        root.protocol("WM_DELETE_WINDOW", self.close)
        if self.terminal:
            root.after(300, self.terminal.start)

    def style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, font=FONT)
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=PANEL, foreground=DIM, padding=(6, 5))
        s.map("TNotebook.Tab", background=[("selected", BG)], foreground=[("selected", TEXT)])
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=26,
                    borderwidth=0)
        s.configure("Treeview.Heading", background=BG, foreground=DIM, font=BOLD)
        s.map("Treeview", background=[("selected", "#3a4150")])
        s.configure("TButton", background="#343a46", foreground=TEXT, padding=(8, 5), borderwidth=0,
                    width=-4)         # as wide as its words, so the whole row of buttons fits
        s.map("TButton", background=[("active", "#434b5a"), ("disabled", "#2a2e36")],
              foreground=[("disabled", "#5c636e")])
        s.configure("Accent.TButton", background="#2f6fb3")
        s.map("Accent.TButton", background=[("active", "#3b82cf"), ("disabled", "#2a2e36")])
        s.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG, borderwidth=0, arrowcolor=DIM)

    def build(self):
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text="Specialists", font=(SANS, 16, "bold"), bg=BG, fg=TEXT).pack(side="left")
        self.modes = {}
        for mode, words in (("build", "Build"), ("chat", "Chat"), ("rpg", "RPG")):
            self.modes[mode] = ttk.Button(top, text=words, command=lambda m=mode: self.switch(m))
            self.modes[mode].pack(side="left", padx=(14 if mode == "build" else 4, 0))
        self.busy = tk.Label(top, text="", font=FONT, bg=BG, fg=DIM)
        self.busy.pack(side="left", padx=16)
        self.new_game_button = ttk.Button(top, text="New game…", style="Accent.TButton", command=self.new_job)
        self.new_game_button.pack(side="right")
        self.new_story_button = ttk.Button(top, text="New story…", style="Accent.TButton", command=self.new_story)
        self.new_story_button.pack(side="right", padx=(0, 8))
        wanted = settings_tab.read_settings(settings_tab.SETTINGS).get("show_terminal", "yes").lower() in ("yes", "true", "on")
        if wanted:
            self.terminal_button = ttk.Button(top, text="Hide terminal", command=self.toggle_terminal)
            self.terminal_button.pack(side="right", padx=8)

        self.rows = tk.PanedWindow(self.root, orient="vertical", bg=BG, sashwidth=8, bd=0)
        self.rows.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        body = tk.PanedWindow(self.rows, orient="horizontal", bg=BG, sashwidth=6, bd=0)
        self.rows.add(body, minsize=260, stretch="always")
        self.terminal = (WindowsTerminal if WINDOWS else Terminal)(self.rows) if wanted else None
        if self.terminal:
            self.rows.add(self.terminal, minsize=100, height=280, stretch="never")

        left = tk.Frame(body, bg=BG)
        self.tree = ttk.Treeview(left, columns=("status", "time"), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Job")
        self.tree.heading("status", text="Status")
        self.tree.heading("time", text="AI time")
        # The time keeps its full width. When the list is narrow, the other two give way.
        time_wide = max(tkfont.Font(root=self.root, font=f).measure(words) for f, words in (
            (FONT, "88 h 88 min"), (BOLD, "AI time"))) + 24
        self.tree.column("#0", width=150, minwidth=80)
        self.tree.column("status", width=250, minwidth=80)
        self.tree.column("time", width=time_wide, minwidth=time_wide, stretch=False, anchor="e")
        self.tree.pack(fill="both", expand=True)
        self.show_archived = tk.BooleanVar(value=False)
        tk.Checkbutton(left, text="Show archived", variable=self.show_archived, command=self.refresh_once,
                       bg=BG, fg=DIM, selectcolor=PANEL, activebackground=BG, activeforeground=TEXT,
                       font=FONT).pack(anchor="w", pady=(4, 0))
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.select())
        for colour in (ACCENT, GOOD, BAD, WARN, DIM):
            self.tree.tag_configure(colour, foreground=colour)
        body.add(left, minsize=320, width=410 + time_wide)

        right = tk.Frame(body, bg=BG)
        body.add(right, minsize=500)
        head = tk.Frame(right, bg=BG)
        head.pack(fill="x", padx=(10, 0))
        self.title = tk.Label(head, text="Pick a job on the left", font=TITLE, bg=BG, fg=TEXT, anchor="w")
        self.title.pack(fill="x")
        self.status = tk.Label(head, text="", font=FONT, bg=BG, fg=DIM, anchor="w", justify="left",
                               wraplength=640)
        self.status.pack(fill="x", pady=(2, 6))
        buttons = tk.Frame(head, bg=BG)
        buttons.pack(fill="x", pady=(0, 6))
        self.buttons = {}
        for key, text, style in (("play", "▶ Play", "Accent.TButton"), ("continue", "Continue", "TButton"),
                                 ("fix", "Report problem…", "TButton"), ("stop", "Stop", "TButton"),
                                 ("lessons", "Accept lessons", "TButton"), ("archive", "Archive", "TButton"),
                                 ("folder", "Folder", "TButton")):
            b = ttk.Button(buttons, text=text, style=style, command=getattr(self, "do_" + key))
            b.pack(side="left", padx=(0, 6))
            self.buttons[key] = b

        online = tk.Frame(head, bg=BG)
        online.pack(fill="x", pady=(0, 6))
        tk.Label(online, text="Help from ChatGPT or another AI chat:", bg=BG, fg=DIM, font=FONT).pack(side="left", padx=(0, 8))
        for key, text in (("copy", "Copy for online AI"), ("paste", "Paste answer…")):
            b = ttk.Button(online, text=text, command=getattr(self, "do_" + key))
            b.pack(side="left", padx=(0, 6))
            self.buttons[key] = b

        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill="both", expand=True, padx=(10, 0))
        self.texts = {}
        for name in ("Progress", "Live", "Plan", "Story", "Summary"):
            self.texts[name] = self.text_tab(name)
        self.look_tab = self.picture_tab("Look")
        self.sound_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.sound_tab, text="Sounds")
        self.shot_tab = self.picture_tab("Screenshot")
        self.texts["Play log"] = self.text_tab("Play log")
        self.settings = SettingsTab(self.tabs, {"bg": BG, "panel": PANEL, "text": TEXT, "dim": DIM, "accent": ACCENT, "good": GOOD, "bad": BAD, "warn": WARN})
        self.tabs.bind("<<NotebookTabChanged>>", lambda e: self.show_job(force=True))
        self.enable(None, None)
        colours = {"bg": BG, "panel": PANEL, "text": TEXT, "dim": DIM, "accent": ACCENT, "good": GOOD, "bad": BAD}
        self.chat = ChatPage(self.root, colours, SANS, running_jobs, on_build=self.build_from_chat, on_pick=self.chat_ai_picked)
        self.rpg = RpgPage(self.root, colours, SANS, running_jobs, on_pick=self.chat_ai_picked, on_pause=self.pause_builds)
        self.switch("build")

    def chat_ai_picked(self, model):
        """The chat and the RPG game master share one AI (the Settings tab's Chat AI)."""
        self.settings.chat.set(model)
        for page in (self.chat, self.rpg):
            if page.model.get() != model and model in page.model["values"]:
                page.model.set(model)
                page.previous = model
                page.show_ability()

    def pause_builds(self):
        """Pause every build, for the RPG (its AI and the builders' don't fit in memory together). Continue carries on later."""
        for name, pid in running_jobs().items():
            if WINDOWS:
                (JOBS / name / "stop.txt").write_text("stop\n")
                self.root.after(10000, self.make_sure_stopped, name, pid)
                continue
            try:
                os.kill(pid, signal.SIGINT)
            except OSError:
                pass
        self.root.after(1500, self.refresh_once)

    def switch(self, mode):
        """Show the jobs, the chat or the RPG. Whatever is going on in the others carries on."""
        pages = {"build": self.rows, "chat": self.chat.frame, "rpg": self.rpg.frame}
        self.mode = mode
        for button in (self.new_game_button, self.new_story_button):     # no building while the RPG is open (the owner's choice)
            button.configure(state="disabled" if mode == "rpg" else "normal")
        if mode != "build" and self.terminal:
            self.terminal.lose_keyboard()
        for name, frame in pages.items():
            if name != mode:
                frame.pack_forget()
        pages[mode].pack(fill="both", expand=True, padx=12, pady=(4, 12))
        for name, button in self.modes.items():
            button.configure(style="Accent.TButton" if name == mode else "TButton")
        for name, page in (("chat", self.chat), ("rpg", self.rpg)):
            if name == mode:
                page.entry.focus_set()
                page.shown()
            else:
                page.hidden()

    def text_tab(self, name):
        frame = tk.Frame(self.tabs, bg=BG)
        text = tk.Text(frame, bg=PANEL, fg=TEXT, font=MONO, wrap="word", bd=0, padx=10, pady=8,
                       insertbackground=TEXT, highlightthickness=0)
        bar = ttk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        text.tag_configure("h", font=(SANS, 12, "bold"), foreground=ACCENT, spacing1=8)
        text.tag_configure("dim", foreground=DIM)
        text.tag_configure("good", foreground=GOOD)
        text.tag_configure("bad", foreground=BAD)
        text.configure(state="disabled")
        self.tabs.add(frame, text=name)
        return text

    def picture_tab(self, name):
        frame = tk.Frame(self.tabs, bg=BG)
        label = tk.Label(frame, bg=BG, fg=DIM, font=FONT, justify="left")
        label.pack(anchor="nw", padx=10, pady=10)
        self.tabs.add(frame, text=name)
        return label

    # ----- the terminal -----

    def toggle_terminal(self):
        hide = str(self.terminal) in [str(p) for p in self.rows.panes()]
        if hide:
            self.terminal_height = self.terminal.winfo_height()
            self.terminal.lose_keyboard()
            self.rows.forget(self.terminal)      # only hidden: whatever runs in it keeps running
        else:
            self.rows.add(self.terminal, minsize=100, height=self.terminal_height, stretch="never")
            self.root.after(200, self.terminal.take_keyboard)
        self.terminal_button.config(text="Show terminal" if hide else "Hide terminal")

    def close(self):
        program = self.terminal.busy_with() if self.terminal else None
        if program and not messagebox.askyesno(
                "Something is running in the terminal",
                f"Closing this window also closes the terminal, which is running: {program}\n\n"
                "(Jobs started with the window's own buttons keep going.)\n\nClose anyway?"):
            return
        if self.terminal:
            self.terminal.stop()
        self.root.destroy()

    # ----- refreshing -----

    def refresh(self):
        try:
            self.update_list()
            self.show_job()
            self.settings.tick()
        finally:
            self.timer = self.root.after(REFRESH_MS, self.refresh)

    def closed(self, event):
        if event.widget is self.root and self.timer:
            self.root.after_cancel(self.timer)

    def update_list(self):
        self.running = running_jobs()
        folders = sorted((p for p in JOBS.glob("*") if (p / "job.json").exists()
                          and (self.show_archived.get() or not is_archived(p))),
                         key=lambda p: (p / "job.json").stat().st_mtime, reverse=True)
        names = [f.name for f in folders]
        for item in self.tree.get_children():
            if item not in names:
                self.tree.delete(item)
        for i, folder in enumerate(folders):
            state = read_job(folder)
            if state is None:
                continue
            label, colour = describe(state, folder.name in self.running)
            if is_archived(folder):
                label, colour = "archived: " + label, DIM
            seconds = sum(st.get("seconds", 0) for st in state.get("steps", []))
            values = (("● " if folder.name in self.running else "") + label, fmt_time(seconds))
            if self.tree.exists(folder.name):
                self.tree.item(folder.name, values=values, tags=(colour,))
                self.tree.move(folder.name, "", i)
            else:
                self.tree.insert("", i, iid=folder.name, text=folder.name, values=values, tags=(colour,))
        if self.running:
            self.busy.configure(text="Working on: " + ", ".join(self.running), fg=ACCENT)
        else:
            self.busy.configure(text="The AI is free", fg=DIM)
        if self.selected is None and names:
            self.tree.selection_set(names[0])

    def select(self):
        chosen = self.tree.selection()
        self.selected = chosen[0] if chosen else None
        self.shown = {}
        self.show_job(force=True)

    def show_job(self, force=False):
        name = self.selected
        if not name:
            return
        folder = JOBS / name
        state = read_job(folder)
        if state is None:
            return
        running = name in self.running
        label, colour = describe(state, running)
        self.title.configure(text=name)
        detail = ""
        if running:
            detail = live_line(name)
        elif state.get("recipe") == STORY and state.get("phase") == "done":
            detail = "Finished. Read it in the Story tab."
        elif state.get("phase") == "plan_ready":
            detail = "Read the Plan and Look tabs (and listen to the Sounds). Change them in the job folder if " \
                     "you like, then press Continue to build the game."
        elif state.get("phase") == "stuck":
            detail = "The fixer couldn't make the tests pass. See Progress for the problem. Press Continue to try " \
                     "again, Report a problem to describe what to change, or ask an online AI with the Copy and Paste buttons."
        elif state.get("phase") == "done":
            detail = "Finished. Press Play to try it. Found something wrong? Press Report a problem."
        else:
            detail = "Stopped part way. Press Continue to carry on from where it stopped."
        self.status.configure(text=f"{label}" + (f"\n{detail}" if detail else ""), fg=colour)
        self.enable(state, running)

        tab = self.tabs.tab(self.tabs.select(), "text")
        if tab == "Progress":
            text = read_text(folder / "progress.log")
            if running:
                live = live_line(name)
                if live and "words written" in live:
                    text += f"\n{live}\n"
            self.set_text("Progress", text, follow=True)
        elif tab == "Live":
            self.set_text("Live", read_text(folder / "live.txt") or "Nothing yet. What the specialists write shows up here while they work.", follow=True)
        elif tab == "Story":
            self.set_text("Story", read_text(folder / "story.md") or ("The story is put together when the job finishes. Watch the Live tab until then."
                          if state.get("recipe") == STORY else "This job is a game, not a story."))
        elif tab == "Plan":
            self.set_text("Plan", read_text(folder / "plan.md") or "No plan yet.")
        elif tab == "Summary":
            self.set_text("Summary", read_text(folder / "summary.md") or "The summary is written when the job "
                          "finishes.")
        elif tab == "Play log":
            self.set_text("Play log", (read_text(folder / "last_test.txt").split("\n")[0] + "\n\n"
                                       + read_text(folder / "play_log.txt")).strip() or "No test has run yet.")
        elif tab == "Look":
            self.set_picture(self.look_tab, folder / "look.png",
                             "No look yet. The artist designs it right after the plan.\n(Jobs whose request "
                             "already contains drawing code skip the artist.)", force)
        elif tab == "Screenshot":
            self.set_picture(self.shot_tab, folder / "screenshot.png",
                             "No screenshot yet: one is taken during each test.", force)
        elif tab == "Sounds":
            self.show_sounds(folder, force)

    def set_text(self, tab, text, follow=False):
        if self.shown.get(tab) == text:
            return
        self.shown[tab] = text
        widget = self.texts[tab]
        at_end = widget.yview()[1] > 0.98
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        for line in text.splitlines():
            tag = ("h" if line.startswith("#") else
                   "bad" if re.search(r"\b(Failed|FAILED|stuck|Stuck|couldn't)\b", line) else
                   "good" if re.search(r"\b(Passed|PASSED|PASS|Done)\b", line) else
                   "dim" if "words written" in line else "")
            widget.insert("end", (line.lstrip("# ") if tag == "h" else line) + "\n", tag)
        widget.configure(state="disabled")
        if follow and at_end or self.shown.get(tab + "_first") is None:
            widget.see("end" if follow else "1.0")
        self.shown[tab + "_first"] = True

    def set_picture(self, label, path, missing, force):
        stamp = (str(path), path.stat().st_mtime if path.exists() else 0)
        if not force and self.shown.get(str(label)) == stamp:
            return
        self.shown[str(label)] = stamp
        if not path.exists():
            label.configure(image="", text=missing)
            return
        try:
            image = tk.PhotoImage(file=str(path))
        except tk.TclError:
            label.configure(image="", text=f"Couldn't show {path.name}.")
            return
        room_w = max(300, self.tabs.winfo_width() - 30)
        room_h = max(200, self.tabs.winfo_height() - 60)
        shrink = max(1, -(-image.width() // room_w), -(-image.height() // room_h))
        if shrink > 1:
            image = image.subsample(shrink)
        self.images[str(label)] = image
        label.configure(image=image, text="")

    def show_sounds(self, folder, force):
        files = sorted((folder / "sounds").glob("*.wav")) if (folder / "sounds").exists() else []
        stamp = tuple(f.name for f in files)
        if not force and self.shown.get("sounds") == stamp:
            return
        self.shown["sounds"] = stamp
        for child in self.sound_tab.winfo_children():
            child.destroy()
        if not files:
            tk.Label(self.sound_tab, text="No sounds yet. The artist picks them along with the look.",
                     bg=BG, fg=DIM, font=FONT).pack(anchor="nw", padx=10, pady=10)
            return
        tk.Label(self.sound_tab, text="Click a sound to hear it.", bg=BG, fg=DIM,
                 font=FONT).pack(anchor="nw", padx=10, pady=(10, 4))
        uses = self.sound_uses(folder)
        grid = tk.Frame(self.sound_tab, bg=BG)
        grid.pack(anchor="nw", padx=10)
        for i, f in enumerate(files):
            ttk.Button(grid, text="▶ " + f.stem, command=lambda f=f: self.play_sound(f)).grid(
                row=i, column=0, sticky="w", pady=2)
            tk.Label(grid, text=uses.get(f.stem, ""), bg=BG, fg=DIM, font=FONT, wraplength=520,
                     justify="left").grid(row=i, column=1, sticky="w", padx=10)

    def sound_uses(self, folder):
        """'name: when it plays' lines from the artist's Sounds section."""
        look = read_text(folder / "look.md")
        part = look.split("## Sounds", 1)[1].split("\n## ", 1)[0] if "## Sounds" in look else ""
        part = re.sub(r"```.*?```", "", part, flags=re.S)
        uses = {}
        for line in part.splitlines():
            m = re.match(r"\s*[-*\d.)]*\s*\**`?\"?([A-Za-z_][A-Za-z0-9_]*)`?\"?\**\s*[:–—-]\s*(.+)", line)
            if m:
                uses.setdefault(m.group(1), m.group(2).strip())
        return uses

    def play_sound(self, path):
        if WINDOWS:
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            return
        player = next((p for p in ("pw-play", "paplay", "aplay") if shutil.which(p)), None)
        if not player:
            messagebox.showinfo("Sounds", "No sound player found (pw-play, paplay or aplay).")
            return
        subprocess.Popen([player, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def lessons_wait(self, state):
        """True when the selected job's lessons must still be checked by an online AI."""
        lessons = read_text(JOBS / self.selected / "lessons.md").strip() if self.selected else ""
        wanted = settings_tab.read_settings(settings_tab.SETTINGS).get("check_lessons", "no").lower() in ("yes", "true", "on")
        return bool(wanted and state and state.get("phase") == "done" and lessons and "no new lessons" not in lessons.lower()
                    and not state.get("lessons_checked"))

    def enable(self, state, running):
        phase = state.get("phase") if state else None
        story = bool(state) and state.get("recipe") == STORY
        godot = bool(state) and state.get("recipe") == "godot_game"
        rules = {
            "play": bool(state) and not story and (phase == "done" or bool(godot and (JOBS / self.selected / "game" / "main.gd").exists())),
            "copy": bool(state) and not running and (godot and phase in ("stuck", "fix", "build") or self.lessons_wait(state)),
            "paste": bool(state) and not running and (godot and phase in ("stuck", "fix", "build") or self.lessons_wait(state)),
            "continue": bool(state) and not running and phase not in ("done",),
            "fix": bool(state) and not running and phase in ("done", "stuck") and not story,
            "stop": bool(running),
            "lessons": bool(state) and phase == "done" and bool(read_text(JOBS / self.selected / "lessons.md")
                                                                if self.selected else ""),
            "archive": bool(state) and not running,
            "folder": bool(state),
        }
        archived = bool(self.selected) and is_archived(JOBS / self.selected)
        self.buttons["archive"].configure(text="Unarchive" if archived else "Archive")
        for key, on in rules.items():
            self.buttons[key].state(["!disabled"] if on else ["disabled"])

    # ----- actions -----

    def launch(self, name, *args):
        """Run a specialists.py command in the background; its output goes to logs/NAME.log."""
        if getattr(self, "mode", "build") == "rpg":
            messagebox.showinfo("The RPG is open", "Building is off while the RPG is open. Switch to Build first.")
            return False
        if self.running and name not in self.running:
            if not messagebox.askyesno(
                    "The AI is busy",
                    f"The AI is already working on {', '.join(self.running)}.\n\nIf you start this too, both "
                    "will run at about half speed. Start anyway?"):
                return False
        self.rpg.free_memory()                 # the RPG's AI stays loaded for hours: make room for the builders' AIs
        LOGS.mkdir(exist_ok=True)
        log = open(LOGS / f"{name}.log", "a")
        log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M')}: {' '.join(args)} =====\n")
        log.flush()
        if WINDOWS:
            subprocess.Popen([sys.executable, "-X", "utf8", "-u", str(PROGRAM), *args], cwd=str(HOME), stdout=log,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            subprocess.Popen([sys.executable, "-u", str(PROGRAM), *args], cwd=str(HOME), stdout=log,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        log.close()
        self.root.after(800, self.refresh_once)
        return True

    def refresh_once(self):
        self.update_list()
        self.show_job(force=True)

    def do_play(self):
        state = read_job(JOBS / self.selected) or {}
        project = JOBS / self.selected / "game" / "project.godot"        # a Godot game can be tried before it is finished
        game = Path(state.get("play_file") or (project if project.exists() else JOBS / self.selected / "game.py"))
        if not game.exists():
            messagebox.showinfo("Play", "This job has no game file yet.")
            return
        if game.suffix == ".godot":
            sys.path.insert(0, str(HOME / "tools"))
            import godot_kit
            try:
                godot = godot_kit.find_godot(settings_tab.read_settings(settings_tab.SETTINGS).get("godot_path", ""))
            except godot_kit.GodotMissing as e:
                messagebox.showinfo("Play", str(e))
                return
            subprocess.Popen([str(godot), "--path", str(game.parent)], cwd=str(game.parent), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        if WINDOWS:
            subprocess.Popen([sys.executable, "-X", "utf8", str(game)], cwd=str(game.parent),
                             stdin=subprocess.DEVNULL)
        else:
            subprocess.Popen([sys.executable, str(game)], cwd=str(game.parent), stdin=subprocess.DEVNULL,
                             start_new_session=True)

    def do_continue(self):
        self.launch(self.selected, "continue", self.selected)

    def do_copy(self):
        name = self.selected
        result = subprocess.run([sys.executable, "-X", "utf8", str(PROGRAM), "--jobs", str(JOBS), "copy-request", name], cwd=str(HOME),
                                capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            messagebox.showinfo("Copy for online AI", (result.stdout + result.stderr).strip()[-600:] or "That didn't work.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(read_text(JOBS / name / "ask_online.txt"))
        messagebox.showinfo("Copy for online AI", ("Copied: the lessons to check, with the problems they came from.\n\n"
                             if self.lessons_wait(read_job(JOBS / name)) else "Copied: the game's scripts, its plan and the problem.\n\n") +
                            "1. Paste it into ChatGPT or another AI chat (Ctrl+V) and send it.\n"
                            "2. Press the Copy button under its answer.\n"
                            "3. Come back here and press Paste answer.\n\n"
                            "What you paste goes to that company over the internet.")

    def do_paste(self):
        name = self.selected
        needed = "## Checked lessons" if self.lessons_wait(read_job(JOBS / name)) else "### FILE:"
        dialog = self.dialog(f"Paste an answer: {name}", "Paste the AI's whole answer here (Ctrl+V). Use the Copy button under its answer, so that "
                             "nothing is lost. The game is kept as it was in the versions folder, and the answer is tested in Godot.")
        text = dialog.add_text(16)
        try:
            copied = self.root.clipboard_get()
        except tk.TclError:              # empty, or a picture
            copied = ""
        if needed in copied and "[Request from Specialists" not in copied:
            text.insert("1.0", copied)

        def use():
            answer = text.get("1.0", "end").strip()
            if "[Request from Specialists" in answer:
                messagebox.showinfo("Paste answer", "This is the request, not the answer. Copy the AI's answer first.", parent=dialog)
                return
            if needed.strip("# ") not in answer:
                messagebox.showinfo("Paste answer", f"There is no \"{needed}\" line in this. Use the Copy button under the AI's answer, "
                                    "and paste all of it.", parent=dialog)
                return
            REQUESTS.mkdir(exist_ok=True)
            path = REQUESTS / f"{name}_answer_{time.strftime('%Y%m%d_%H%M%S')}.txt"
            path.write_text(answer + "\n")
            if self.launch(name, "paste-answer", name, str(path)):
                dialog.destroy()
                self.tabs.select(0)
        dialog.add_buttons("Use and test it", use)

    def do_stop(self):
        pid = self.running.get(self.selected)
        if pid and messagebox.askyesno("Stop", f"Stop working on {self.selected}?\n\nNothing is lost: press "
                                               "Continue later to carry on from the last finished step."):
            if WINDOWS:          # no Ctrl+C to send: ask the job to stop itself, and make sure it does
                (JOBS / self.selected / "stop.txt").write_text("stop\n")
                self.root.after(10000, self.make_sure_stopped, self.selected, pid)
                return
            try:
                os.kill(pid, signal.SIGINT)
            except OSError:
                pass

    def make_sure_stopped(self, name, pid):
        if running_jobs().get(name) == pid:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
            (JOBS / name / "running.txt").unlink(missing_ok=True)
        self.refresh_once()

    def do_lessons(self):
        lessons = read_text(JOBS / self.selected / "lessons.md").strip()
        if self.lessons_wait(read_job(JOBS / self.selected)):
            if messagebox.askyesno("Accept lessons", "These lessons haven't been checked by an online AI yet, so they can't be added.\n\n"
                                   "Ask Claude Code to check them now? The lessons, the rules and the problems go over the internet. "
                                   "See the Progress tab, then press Accept lessons again.\n\n"
                                   "(For ChatGPT, choose No and use Copy for online AI.)"):
                self.launch(self.selected, "check-lessons", self.selected)
                self.tabs.select(0)
            return
        check = read_text(JOBS / self.selected / "lessons_check.md").strip()
        if check:
            lessons = f"{lessons[:1500]}\n\n{check[:900]}"
        if not messagebox.askyesno("Accept lessons", "Add these lessons to the rules that future builders, "
                                                     f"fixers and reviewers follow?\n\n{lessons[:2500]}"):
            return
        result = subprocess.run([sys.executable, str(PROGRAM), "accept-lessons", self.selected], cwd=str(HOME),
                                capture_output=True, text=True)
        messagebox.showinfo("Accept lessons", (result.stdout + result.stderr).strip() or "Done.")

    def do_archive(self):
        marker = JOBS / self.selected / ARCHIVED
        if marker.exists():
            marker.unlink()
        else:
            marker.write_text("This job is hidden from the Specialists window's list. Nothing was moved or "
                              "deleted; tick 'Show archived' to see it, or delete this file.\n")
            if not self.show_archived.get():
                self.selected = None
        self.refresh_once()

    def do_folder(self):
        if WINDOWS:
            os.startfile(str(JOBS / self.selected))
            return
        subprocess.Popen(["xdg-open", str(JOBS / self.selected)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)

    def do_fix(self):
        name = self.selected
        dialog = self.dialog(f"Report a problem: {name}",
                             "Describe what's wrong, one problem per line. Say what happened and what should "
                             "happen instead, for example:\n\"The enemies are too fast. On wave 1 they should "
                             "take about 10 seconds to reach the bottom.\"")
        text = dialog.add_text(8)
        def send():
            problems = text.get("1.0", "end").strip()
            if len(problems) < 5:
                messagebox.showinfo("Report a problem", "Describe the problem first.", parent=dialog)
                return
            REQUESTS.mkdir(exist_ok=True)
            path = REQUESTS / f"{name}_problems_{time.strftime('%Y%m%d_%H%M%S')}.txt"
            path.write_text(problems + "\n")
            if self.launch(name, "fix", name, str(path)):
                dialog.destroy()
                self.tabs.select(0)
        dialog.add_buttons("Send to the fixer", send)

    def build_from_chat(self, name, request):
        """The chat's "Build this": the New game window, filled in, on the jobs side. Nothing starts until Start is pressed."""
        self.switch("build")
        while name and (JOBS / name).exists():
            stem, _, number = name.rpartition("_")
            name = f"{stem}_{int(number) + 1}" if stem and number.isdigit() else f"{name}_2"
        self.new_job(request, name)

    def new_job(self, request="", name=""):
        dialog = self.dialog("New game", "Describe the game. Say how it's controlled, the rules, how scoring "
                                         "and difficulty work, and how it ends. Describe it rather than naming an "
                                         "existing game. Add a style if you like (\"neon arcade\", \"cosy cartoon\").")
        row = tk.Frame(dialog, bg=BG)
        row.pack(fill="x", padx=14, pady=(0, 6))
        tk.Label(row, text="Job name:", bg=BG, fg=TEXT, font=BOLD).pack(side="left")
        name_entry = tk.Entry(row, bg=PANEL, fg=TEXT, insertbackground=TEXT, font=FONT, relief="flat", width=28)
        name_entry.pack(side="left", padx=8, ipady=3)
        tk.Label(row, text="(letters, numbers, _ and -)", bg=BG, fg=DIM, font=FONT).pack(side="left")
        text = dialog.add_text(14)
        dialog.geometry("680x600")
        kinds = {"tkinter_game": ("Small Python game (one file)",
                                  "Create a ... game in Python using tkinter (standard library only, one file).\n\n"),
                 "tkinter_big_game": ("Big Python game (several files: role-playing and adventure games, anything large)",
                                      "Create a ... game in Python using tkinter (standard library only, several files).\n\n"),
                 "godot_game": ("Godot game (smoother movement and more effects; 2D)", "Create a 2D ... game in Godot 4.\n\n")}
        kind = tk.StringVar(value="tkinter_game")
        text.insert("1.0", kinds["tkinter_game"][1] + request)
        name_entry.insert(0, name)

        def change_kind():          # swap the opening line, unless it has been changed by hand
            now = text.get("1.0", "end-1c")
            for _, opening in kinds.values():
                if now.startswith(opening.strip()):
                    text.delete("1.0", f"1.0 + {len(opening.strip())} chars")
                    text.insert("1.0", kinds[kind.get()][1].strip())
                    break
        for value, (words, _) in kinds.items():
            tk.Radiobutton(dialog, text=words, variable=kind, value=value, command=change_kind, bg=BG, fg=TEXT,
                           selectcolor=PANEL, activebackground=BG, activeforeground=TEXT, font=FONT).pack(anchor="w", padx=14)
        pause = tk.BooleanVar(value=True)
        tk.Checkbutton(dialog, text="Stop after the plan and look so I can check them first", variable=pause,
                       bg=BG, fg=TEXT, selectcolor=PANEL, activebackground=BG, activeforeground=TEXT,
                       font=FONT).pack(anchor="w", padx=14)
        def start():
            name = name_entry.get().strip()
            request = text.get("1.0", "end").strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
                messagebox.showinfo("New game", "Give the job a name: letters, numbers, _ and - only.",
                                    parent=dialog)
                return
            if (JOBS / name).exists():
                messagebox.showinfo("New game", f"There is already a job called {name}.", parent=dialog)
                return
            if len(request) < 80:
                messagebox.showinfo("New game", "Describe the game in more detail.", parent=dialog)
                return
            REQUESTS.mkdir(exist_ok=True)
            path = REQUESTS / f"{name}.txt"
            path.write_text(request + "\n")
            if self.launch(name, "new", name, str(path), "--pause", "after_plan" if pause.get() else "none",
                           "--recipe", kind.get()):
                dialog.destroy()
                self.selected = None
                self.root.after(1500, lambda: self.tree.exists(name) and self.tree.selection_set(name))
        dialog.add_buttons("Start", start)

    def new_story(self):
        dialog = self.dialog("New story for Trouble at Millbrook", "The story planner, story checker and quest writer make a new story. Leave the box "
                             "empty for a surprise, or say what it should be about, for example: \"Something is wrong with the bread.\"")
        text = dialog.add_text(8)
        pause = tk.BooleanVar(value=False)
        tk.Checkbutton(dialog, text="Stop after the plan so I can read it first", variable=pause, bg=BG, fg=TEXT, selectcolor=PANEL,
                       activebackground=BG, activeforeground=TEXT, font=FONT).pack(anchor="w", padx=14)

        def start():
            number = 1
            while (JOBS / f"{STORY}_{number}").exists():
                number += 1
            name, wish = f"{STORY}_{number}", text.get("1.0", "end").strip()
            REQUESTS.mkdir(exist_ok=True)
            path = REQUESTS / f"{name}.txt"
            path.write_text((wish or "Surprise me with the ingredients.") + "\n")
            if self.launch(name, "new", name, str(path), "--recipe", STORY, "--pause", "after_plan" if pause.get() else "none"):
                dialog.destroy()
                self.selected = None
                self.root.after(1500, lambda: self.tree.exists(name) and (self.tree.selection_set(name), self.tabs.select(1)))
        dialog.add_buttons("Start", start)

    def dialog(self, title, help_text):
        d = tk.Toplevel(self.root, bg=BG)
        d.title(title)
        d.transient(self.root)
        d.geometry("680x520")
        tk.Label(d, text=title, font=TITLE, bg=BG, fg=TEXT).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(d, text=help_text, font=FONT, bg=BG, fg=DIM, wraplength=640, justify="left").pack(
            anchor="w", padx=14, pady=(0, 8))

        def add_text(height):
            t = tk.Text(d, height=height, bg=PANEL, fg=TEXT, font=MONO, wrap="word", bd=0, padx=8, pady=6,
                        insertbackground=TEXT, highlightthickness=1, highlightbackground="#3a4150")
            t.pack(fill="both", expand=True, padx=14, pady=(0, 8))
            t.focus_set()
            return t

        def add_buttons(label, action):
            row = tk.Frame(d, bg=BG)
            row.pack(fill="x", padx=14, pady=(0, 12))
            ttk.Button(row, text=label, style="Accent.TButton", command=action).pack(side="right")
            ttk.Button(row, text="Cancel", command=d.destroy).pack(side="right", padx=6)

        d.add_text, d.add_buttons = add_text, add_buttons
        return d


def main():
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    if WINDOWS and not sys.flags.utf8_mode:
        # Windows reads text in its old code page unless asked; every file here is UTF-8
        subprocess.Popen([sys.executable, "-X", "utf8", *sys.argv])
        sys.exit(0)
    main()
