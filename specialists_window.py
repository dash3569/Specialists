#!/usr/bin/env python3
"""A window for the Specialists program: see your jobs, start and continue them,
look at the plan, the artist's look and sounds, test screenshots, and play the result.

It runs specialists.py underneath, exactly as the terminal commands do, so the two
can be mixed freely. Start it with:  python3 specialists_window.py
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

HOME = Path(__file__).resolve().parent
JOBS = HOME / "jobs"
REQUESTS = HOME / "requests"
LOGS = HOME / "logs"
PROGRAM = HOME / "specialists.py"
REFRESH_MS = 2000

BG, PANEL, TEXT, DIM, ACCENT, GOOD, BAD, WARN = ("#1e2128", "#272b33", "#e6e6e6", "#9aa3ad",
                                                 "#6cb6ff", "#7ee787", "#ff7b72", "#f2cc60")
FONT = ("DejaVu Sans", 10)
BOLD = ("DejaVu Sans", 10, "bold")
TITLE = ("DejaVu Sans", 13, "bold")
MONO = ("DejaVu Sans Mono", 10)

PHASES = {"plan": "planning", "plan_ready": "plan ready", "art": "designing the look",
          "build": "building", "fix": "fixing a test failure", "review_fix": "fixing review problems",
          "review": "reviewing", "lessons": "writing lessons", "done": "done", "stuck": "stuck"}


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


def running_jobs():
    """Specialists commands running right now (from this window, the terminal, or anywhere): name -> pid."""
    found = {}
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args = (proc / "cmdline").read_bytes().decode(errors="replace").split("\0")
        except OSError:
            continue
        for i, a in enumerate(args):
            if a.endswith("specialists.py") and i + 2 < len(args) and args[i + 1] in ("new", "continue", "fix"):
                found[args[i + 2]] = int(proc.name)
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


# ---------- the window ----------

class Window:
    def __init__(self, root):
        self.root = root
        self.selected = None
        self.images = {}
        self.shown = {}          # tab -> what is shown, so text isn't reset while you scroll
        root.title("Specialists")
        root.geometry("1240x780")
        root.minsize(900, 560)
        root.configure(bg=BG)
        self.style()
        self.build()
        self.refresh()

    def style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, font=FONT)
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=PANEL, foreground=DIM, padding=(12, 5))
        s.map("TNotebook.Tab", background=[("selected", BG)], foreground=[("selected", TEXT)])
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=26,
                    borderwidth=0)
        s.configure("Treeview.Heading", background=BG, foreground=DIM, font=BOLD)
        s.map("Treeview", background=[("selected", "#3a4150")])
        s.configure("TButton", background="#343a46", foreground=TEXT, padding=(8, 5), borderwidth=0)
        s.map("TButton", background=[("active", "#434b5a"), ("disabled", "#2a2e36")],
              foreground=[("disabled", "#5c636e")])
        s.configure("Accent.TButton", background="#2f6fb3")
        s.map("Accent.TButton", background=[("active", "#3b82cf"), ("disabled", "#2a2e36")])
        s.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG, borderwidth=0, arrowcolor=DIM)

    def build(self):
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text="Specialists", font=("DejaVu Sans", 16, "bold"), bg=BG, fg=TEXT).pack(side="left")
        self.busy = tk.Label(top, text="", font=FONT, bg=BG, fg=DIM)
        self.busy.pack(side="left", padx=16)
        ttk.Button(top, text="New game…", style="Accent.TButton", command=self.new_job).pack(side="right")

        body = tk.PanedWindow(self.root, orient="horizontal", bg=BG, sashwidth=6, bd=0)
        body.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        left = tk.Frame(body, bg=BG)
        self.tree = ttk.Treeview(left, columns=("status", "time"), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Job")
        self.tree.heading("status", text="Status")
        self.tree.heading("time", text="AI time")
        self.tree.column("#0", width=150)
        self.tree.column("status", width=190)
        self.tree.column("time", width=80, anchor="e")
        self.tree.pack(fill="both", expand=True)
        self.show_archived = tk.BooleanVar(value=False)
        tk.Checkbutton(left, text="Show archived", variable=self.show_archived, command=self.refresh_once,
                       bg=BG, fg=DIM, selectcolor=PANEL, activebackground=BG, activeforeground=TEXT,
                       font=FONT).pack(anchor="w", pady=(4, 0))
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.select())
        for colour in (ACCENT, GOOD, BAD, WARN, DIM):
            self.tree.tag_configure(colour, foreground=colour)
        body.add(left, minsize=300, width=420)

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

        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill="both", expand=True, padx=(10, 0))
        self.texts = {}
        for name in ("Progress", "Plan", "Summary"):
            self.texts[name] = self.text_tab(name)
        self.look_tab = self.picture_tab("Look")
        self.sound_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.sound_tab, text="Sounds")
        self.shot_tab = self.picture_tab("Test screenshot")
        self.texts["Play log"] = self.text_tab("Play log")
        self.tabs.bind("<<NotebookTabChanged>>", lambda e: self.show_job(force=True))
        self.enable(None, None)

    def text_tab(self, name):
        frame = tk.Frame(self.tabs, bg=BG)
        text = tk.Text(frame, bg=PANEL, fg=TEXT, font=MONO, wrap="word", bd=0, padx=10, pady=8,
                       insertbackground=TEXT, highlightthickness=0)
        bar = ttk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        text.tag_configure("h", font=("DejaVu Sans", 12, "bold"), foreground=ACCENT, spacing1=8)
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

    # ----- refreshing -----

    def refresh(self):
        try:
            self.update_list()
            self.show_job()
        finally:
            self.root.after(REFRESH_MS, self.refresh)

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
        elif state.get("phase") == "plan_ready":
            detail = "Read the Plan and Look tabs (and listen to the Sounds). Change them in the job folder if " \
                     "you like, then press Continue to build the game."
        elif state.get("phase") == "stuck":
            detail = "The fixer couldn't make the tests pass. See Progress for the problem. Press Continue to try " \
                     "again, or Report a problem to describe what to change."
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
        elif tab == "Test screenshot":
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
        player = next((p for p in ("pw-play", "paplay", "aplay") if shutil.which(p)), None)
        if not player:
            messagebox.showinfo("Sounds", "No sound player found (pw-play, paplay or aplay).")
            return
        subprocess.Popen([player, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def enable(self, state, running):
        phase = state.get("phase") if state else None
        rules = {
            "play": bool(state) and phase == "done",
            "continue": bool(state) and not running and phase not in ("done",),
            "fix": bool(state) and not running and phase in ("done", "stuck"),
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
        if self.running and name not in self.running:
            if not messagebox.askyesno(
                    "The AI is busy",
                    f"The AI is already working on {', '.join(self.running)}.\n\nIf you start this too, both "
                    "will run at about half speed. Start anyway?"):
                return False
        LOGS.mkdir(exist_ok=True)
        log = open(LOGS / f"{name}.log", "a")
        log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M')}: {' '.join(args)} =====\n")
        log.flush()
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
        game = Path(state.get("play_file") or JOBS / self.selected / "game.py")
        if not game.exists():
            messagebox.showinfo("Play", "This job has no game file yet.")
            return
        subprocess.Popen([sys.executable, str(game)], cwd=str(game.parent), stdin=subprocess.DEVNULL,
                         start_new_session=True)

    def do_continue(self):
        self.launch(self.selected, "continue", self.selected)

    def do_stop(self):
        pid = self.running.get(self.selected)
        if pid and messagebox.askyesno("Stop", f"Stop working on {self.selected}?\n\nNothing is lost: press "
                                               "Continue later to carry on from the last finished step."):
            try:
                os.kill(pid, signal.SIGINT)
            except OSError:
                pass

    def do_lessons(self):
        lessons = read_text(JOBS / self.selected / "lessons.md").strip()
        if not messagebox.askyesno("Accept lessons", "Add these lessons to the rules that future builders, "
                                                     f"fixers and reviewers follow?\n\n{lessons[:1500]}"):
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

    def new_job(self):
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
        text.insert("1.0", "Create a ... game in Python using tkinter (standard library only, one file).\n\n")
        big = tk.BooleanVar(value=False)
        tk.Checkbutton(dialog, text="Big game (several files: role-playing and adventure games, anything large)",
                       variable=big, bg=BG, fg=TEXT, selectcolor=PANEL, activebackground=BG,
                       activeforeground=TEXT, font=FONT).pack(anchor="w", padx=14)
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
                           "--recipe", "tkinter_big_game" if big.get() else "tkinter_game"):
                dialog.destroy()
                self.selected = None
                self.root.after(1500, lambda: self.tree.exists(name) and self.tree.selection_set(name))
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
    main()
