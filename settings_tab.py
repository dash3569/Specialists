"""The Settings tab of the Specialists window: which AI does which job, and how hard the processor works.

The choices are kept in settings.txt, which specialists.py reads each time a job is started or continued.
"""
import json
import os
import re
import threading
import tkinter as tk
import urllib.request
from pathlib import Path
from tkinter import messagebox, ttk

HOME = Path(__file__).resolve().parent
SETTINGS = HOME / "settings.txt"
SPECIALISTS = HOME / "specialists"
SAME = "Same as the main AI"
LIKE_BIG = "Same as for big games"          # the Godot specialists, unless they get an AI of their own
AUTO = "Automatic (normal)"
MEMORY = {8192: "8k: small, saves memory", 16384: "16k: saves memory", 32768: "32k: normal", 65536: "64k: big, may not fit"}
ADDRESS = "http://127.0.0.1:11434"


# ---------- without a screen ----------

def read_settings(path):
    """The 'key: value' lines, as specialists.py reads them."""
    found = {}
    for line in Path(path).read_text().splitlines() if Path(path).exists() else []:
        if line.strip() and not line.strip().startswith("#") and ":" in line:
            key, value = line.split(":", 1)
            found[key.strip().lower()] = value.strip()
    return found


def save_settings(path, changes):
    """Change these lines and leave all the others, comments too. None takes a line out."""
    path, left, lines = Path(path), dict(changes), []
    for line in path.read_text().splitlines() if path.exists() else []:
        key = line.split(":", 1)[0].strip().lower() if ":" in line and not line.strip().startswith("#") else None
        if key not in changes:
            lines.append(line)
        elif left.get(key) is not None:
            lines.append(f"{key}: {left.pop(key)}")
    lines += [f"{key}: {value}" for key, value in left.items() if value is not None]
    new = path.with_suffix(".new")
    new.write_text("\n".join(lines) + "\n")
    os.replace(new, path)            # in one go, so a job never reads half a file


def roles():
    """{"story_checker": "Story checker", ...}"""
    found = {}
    for path in sorted(SPECIALISTS.glob("*.md")):
        name = re.search(r"^name:\s*(.+)$", path.read_text(), re.M)
        found[path.stem] = (name.group(1).strip() if name else path.stem) + (" (big games)" if path.stem.endswith("_multi") else
                                                                                " (Godot)" if path.stem.endswith("_godot") else "")
    return found


def same(role):
    """What a specialist without an AI of its own uses."""
    path = SPECIALISTS / f"{role}.md"
    return LIKE_BIG if path.exists() and re.search(r"^same_model_as:", path.read_text(), re.M) else SAME


def installed(url):
    """{"gemma4:26b": 18.7, ...}: the AIs that Ollama has, with their size in GB."""
    with urllib.request.urlopen(url.rstrip("/") + "/api/tags", timeout=4) as answer:
        return {one["name"]: one["size"] / 1e9 for one in json.loads(answer.read()).get("models", [])}


def temperature(root="/sys/class/hwmon"):
    """The processor's temperature in degrees C, or None."""
    for chip in Path(root).glob("hwmon*"):
        try:
            if (chip / "name").read_text().strip() in ("coretemp", "k10temp", "zenpower"):
                return round(int((chip / "temp1_input").read_text()) / 1000)
        except (OSError, ValueError):
            pass
    return None


# ---------- the tab ----------

class SettingsTab:
    def __init__(self, tabs, colours, path=SETTINGS):
        self.path, self.colours, self.sizes, self.answers = path, colours, {}, []
        bg, panel, text, dim = (colours[name] for name in ("bg", "panel", "text", "dim"))
        style = ttk.Style()
        style.configure("TCombobox", fieldbackground=panel, background="#343a46", foreground=text, arrowcolor=text, borderwidth=0)
        style.map("TCombobox", fieldbackground=[("readonly", panel)], foreground=[("readonly", text)], selectbackground=[("readonly", panel)],
                  selectforeground=[("readonly", text)])
        for name, value in (("background", panel), ("foreground", text), ("selectBackground", "#3a4150"), ("selectForeground", text)):
            tabs.option_add(f"*TCombobox*Listbox.{name}", value)
        self.frame = tk.Frame(tabs, bg=bg)
        tabs.add(self.frame, text="Settings")

        top = tk.Frame(self.frame, bg=bg)
        top.pack(fill="x", padx=10, pady=(10, 4))
        ttk.Button(top, text="Save", style="Accent.TButton", command=self.save).pack(side="left")
        ttk.Button(top, text="Undo", command=self.load).pack(side="left", padx=6)
        self.note = tk.Label(top, bg=bg, fg=dim, anchor="w", justify="left")
        self.note.pack(side="left", padx=8)
        self.heat = tk.Label(top, bg=bg, fg=dim)
        self.heat.pack(side="right")

        # All the rest scrolls, for a small window
        canvas = tk.Canvas(self.frame, bg=bg, highlightthickness=0)
        bar = ttk.Scrollbar(self.frame, command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True, padx=(10, 0))
        inside = tk.Frame(canvas, bg=bg)
        canvas.create_window(0, 0, window=inside, anchor="nw")
        inside.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        def heading(row, words, more):
            tk.Label(inside, text=words, bg=bg, fg=colours["accent"], font=("Segoe UI" if os.name == "nt" else "DejaVu Sans", 11, "bold")).grid(row=row, column=0, columnspan=4, sticky="w",
                                                                                                          pady=(10, 0))
            tk.Label(inside, text=more, bg=bg, fg=dim, justify="left", wraplength=640).grid(row=row + 1, column=0, columnspan=4, sticky="w", pady=(0, 4))

        def choice(row, column, words, width=19):
            tk.Label(inside, text=words, bg=bg, fg=text).grid(row=row, column=column, sticky="w", padx=(0, 8), pady=3)
            box = ttk.Combobox(inside, state="readonly", width=width)
            box.grid(row=row, column=column + 1, sticky="w", padx=(0, 16), pady=3)
            for wheel in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
                box.bind(wheel, lambda e: "break")          # scrolling must not change a choice by accident
            return box

        heading(0, "The AI", "The main AI does every job that has no AI of its own below. Memory is how much it can read and write in one go.")
        self.main = choice(2, 0, "Main AI")
        self.memory = choice(2, 2, "Memory")
        tk.Label(inside, text="Address", bg=bg, fg=text).grid(row=3, column=0, sticky="w", pady=3)
        self.address = tk.Entry(inside, bg=panel, fg=text, insertbackground=text, relief="flat", width=22)
        self.address.grid(row=3, column=1, sticky="w", ipady=3)
        self.address.bind("<Return>", lambda e: self.look())
        tk.Label(inside, text="Where the AI runs (for another PC later).", bg=bg, fg=dim).grid(row=3, column=2, columnspan=2, sticky="w")

        heading(4, "The processor", "Fewer threads: cooler and slower. More than the number of real cores mostly makes heat, not speed.")
        self.threads = choice(6, 0, "Threads")
        self.threads["values"] = [AUTO] + [str(n) for n in range(1, (os.cpu_count() or 4) + 1)]

        heading(7, "The chat", "The AI that Chat mode starts with. A small one answers sooner; you can still pick another in the chat.")
        self.chat = choice(9, 0, "Chat AI")

        heading(10, "Who uses which AI", "For example, a different AI as the story checker may catch mistakes that the writer doesn't see.")
        self.roles = {}
        names = roles()
        order = sorted(names, key=lambda one: (not one.startswith(("story", "quest")), one.endswith("_godot"), one.endswith("_multi"), one))
        half = (len(order) + 1) // 2
        for i, role in enumerate(order):
            self.roles[role] = choice(12 + i % half, 2 * (i // half), names[role])
        self.load()

    def say(self, words, colour="dim"):
        self.note.configure(text=words, fg=self.colours[colour])

    def load(self):
        s = read_settings(self.path)
        self.main.set(s.get("model", ""))
        size = s.get("context_size", "32768")
        self.sizes_shown = {**{str(k): v for k, v in MEMORY.items()}}
        self.sizes_shown.setdefault(size, f"{size} tokens")
        self.memory["values"] = list(self.sizes_shown.values())
        self.memory.set(self.sizes_shown[size])
        self.address.delete(0, "end")
        self.address.insert(0, s.get("ollama_url", ADDRESS))
        threads = s.get("cpu_threads", "auto")
        self.threads.set(threads if threads.isdigit() and threads != "0" else AUTO)
        for role, box in self.roles.items():
            box.set(s.get(f"model_{role}", same(role)))
        self.chat.set(s.get("chat_model", SAME))
        self.say("")
        self.look()

    def look(self):
        """Ask which AIs are installed, without holding up the window."""
        url, answers = self.address.get().strip(), self.answers      # a thread must not hold the window: only Tk's own thread may clean it up

        def work():
            try:
                answers.append((url, installed(url), ""))
            except Exception as e:
                answers.append((url, {}, str(e)))
        threading.Thread(target=work, daemon=True).start()

    def tick(self):
        """Called every two seconds by the window."""
        degrees = temperature()
        if degrees is not None:
            colour = "bad" if degrees >= 90 else "warn" if degrees >= 80 else "good"
            self.heat.configure(text=f"Processor: {degrees}°C", fg=self.colours[colour])
        if self.answers:
            _, self.sizes, trouble = self.answers[-1]
            self.answers.clear()
            names = sorted(self.sizes)
            self.main["values"] = names
            for role, box in self.roles.items():
                box["values"] = [same(role)] + names
            self.chat["values"] = [SAME] + names
            if trouble:
                self.say("No AI answers at that address.", "bad")

    def save(self):
        url, main = self.address.get().strip().rstrip("/"), self.main.get()
        if not re.fullmatch(r"https?://[^\s/]+", url):
            messagebox.showinfo("Settings", f"The address should look like this:\n{ADDRESS}")
            return
        if not main:
            messagebox.showinfo("Settings", "Choose a main AI first.")
            return
        chosen = ({main, self.chat.get()} | {box.get() for box in self.roles.values()}) - {SAME, LIKE_BIG}
        missing = sorted(chosen - set(self.sizes)) if self.sizes else []
        if missing and not messagebox.askyesno("Settings", f"Not installed at that address: {', '.join(missing)}.\n\nJobs that need it will stop. "
                                                           "Save anyway?"):
            return
        threads = self.threads.get()
        changes = {"model": main, "ollama_url": url, "cpu_threads": "auto" if threads == AUTO else threads,
                   "context_size": next(size for size, words in self.sizes_shown.items() if words == self.memory.get())}
        changes.update({f"model_{role}": None if box.get() in (SAME, LIKE_BIG) else box.get() for role, box in self.roles.items()})
        changes["chat_model"] = None if self.chat.get() == SAME else self.chat.get()
        try:
            save_settings(self.path, changes)
        except OSError as e:
            messagebox.showerror("Settings", f"Couldn't save: {e}")
            return
        self.say("Saved. Used from the next start or Continue.", "good")
        self.look()
