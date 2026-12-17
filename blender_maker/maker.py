"""Blender Maker: say what you want and see it in 3D. Start this file.

Ten kinds of things have ready-made builders and need no AI. Your own AI can set their dials from your words.
"""
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import ttk

import builders
import engine

BG, PANEL, TEXT, DIM, ACCENT = "#1f2227", "#2b2f36", "#e8e6e1", "#9aa0a8", "#e0a050"
FONT, BOLD = ("DejaVu Sans", 11), ("DejaVu Sans", 11, "bold")


class Window:
    def __init__(self, root):
        self.root, self.settings = root, engine.load_settings()
        self.news, self.maker, self.version, self.picture = queue.Queue(), None, None, None
        self.unfit = None                                # the last words that no builder could make
        root.title("Blender Maker")
        root.configure(bg=BG)
        root.geometry("1120x970")
        root.minsize(1100, 955)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, font=FONT, fieldbackground=PANEL, bordercolor="#444a54",
                        lightcolor=PANEL, darkcolor=PANEL, arrowcolor=TEXT)
        style.configure("TButton", background=PANEL, padding=6)
        style.map("TButton", background=[("active", "#3a3f48")], foreground=[("disabled", "#666b73")])
        style.configure("TCombobox", background=PANEL)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXT)])
        root.option_add("*TCombobox*Listbox.background", PANEL)
        root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.build()
        self.refresh()
        self.show_models()
        self.buttons()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.listen)

    def label(self, parent, words, **more):
        return tk.Label(parent, text=words, **{"bg": BG, "fg": DIM, "font": FONT, "anchor": "w", "justify": "left", **more})

    def entry(self, parent, action):
        box = tk.Entry(parent, bg=PANEL, fg=TEXT, font=FONT, insertbackground=TEXT, relief="flat", highlightthickness=1,
                       highlightbackground="#444a54", highlightcolor=ACCENT)
        box.bind("<Return>", lambda e: action())
        return box

    def build(self):
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=14, pady=(12, 6))
        self.label(top, "What would you like?", fg=TEXT, font=BOLD).pack(side="left")
        self.model = ttk.Combobox(top, state="readonly", width=20)
        self.model.pack(side="right")
        self.label(top, "AI: ").pack(side="right")

        row = tk.Frame(self.root, bg=BG)
        row.pack(fill="x", padx=14)
        self.wish = self.entry(row, self.build_words)
        self.wish.pack(side="left", fill="x", expand=True, ipady=7)
        self.build_button = ttk.Button(row, text="Build it", command=self.build_words)
        self.build_button.pack(side="left", padx=(8, 0))
        self.make_button = ttk.Button(row, text="Ask the AI", command=self.make)
        self.make_button.pack(side="left", padx=(8, 0))
        self.stop_button = ttk.Button(row, text="Stop", command=self.stop)
        self.stop_button.pack(side="left", padx=(8, 0))

        row = tk.Frame(self.root, bg=BG)
        row.pack(fill="x", padx=14, pady=(8, 0))
        self.label(row, "Or pick:").pack(side="left")
        self.picks = {}
        for key, words in (("kind", ""), ("size", "size"), ("color", "color"), ("style", "style")):
            if words:
                self.label(row, words).pack(side="left", padx=(14, 0))
            box = self.picks[key] = ttk.Combobox(row, state="readonly", width=10)
            box.pack(side="left", padx=(6, 0))
        self.picks["kind"]["values"] = list(builders.KINDS)
        self.picks["size"]["values"] = list(builders.SIZES)
        self.picks["kind"].bind("<<ComboboxSelected>>", lambda e: self.set_picks(self.picks["kind"].get()))
        self.more = tk.Frame(self.root, bg=BG, height=34)          # the dials that only some builders have
        self.more.pack(fill="x", padx=14, pady=(6, 0))
        self.more.pack_propagate(False)
        self.another_button = ttk.Button(row, text="Another like it", command=self.another)
        self.another_button.pack(side="right")
        self.pick_button = ttk.Button(row, text="Build this", command=self.build_picks)
        self.pick_button.pack(side="right", padx=(0, 8))
        self.set_picks("barrel")

        low = tk.Frame(self.root, bg=BG)                        # packed before the middle, so it never gets squeezed out
        low.pack(side="bottom", fill="x", padx=14, pady=(6, 12))
        self.log = tk.Text(low, height=6, bg=PANEL, fg=TEXT, font=("DejaVu Sans Mono", 10), relief="flat", padx=8, pady=6,
                           wrap="word", state="disabled")
        self.log.pack(fill="x")

        middle = tk.Frame(self.root, bg=BG)
        middle.pack(fill="both", expand=True, padx=14, pady=8)
        left = tk.Frame(middle, bg=BG)
        left.pack(side="left", fill="y")
        self.label(left, "Your assets").pack(anchor="w")
        self.list = tk.Listbox(left, bg=PANEL, fg=TEXT, font=FONT, width=26, relief="flat", selectbackground=ACCENT,
                               selectforeground="#1f2227", highlightthickness=0, exportselection=False, activestyle="none")
        self.list.pack(fill="y", expand=True)
        self.list.bind("<<ListboxSelect>>", lambda e: self.pick())

        right = tk.Frame(middle, bg=BG)
        right.pack(side="right", fill="y", padx=(10, 0))
        self.label(right, "Version").pack(anchor="w")
        self.which = ttk.Combobox(right, state="readonly", width=24)
        self.which.pack(anchor="w")
        self.which.bind("<<ComboboxSelected>>", lambda e: self.show(self.shown[self.which.current()]))
        self.facts = self.label(right, "", wraplength=230)
        self.facts.pack(anchor="w", pady=8)
        self.back = tk.BooleanVar()
        tk.Checkbutton(right, text="See the back", variable=self.back, command=lambda: self.show(self.version), bg=BG, fg=TEXT,
                       selectcolor=PANEL, activebackground=BG, activeforeground=TEXT, font=FONT, highlightthickness=0).pack(anchor="w")
        self.open_button = ttk.Button(right, text="Open in Blender", command=lambda: engine.open_in_blender(self.version))
        self.open_button.pack(fill="x", pady=(8, 4))
        self.folder_button = ttk.Button(right, text="Show the files", command=lambda: subprocess.Popen(["xdg-open", str(self.version)]))
        self.folder_button.pack(fill="x")
        self.label(right, "What you change by hand in Blender stays in that version's file. The builders and the AI don't see it.",
                   wraplength=230, font=("DejaVu Sans", 9)).pack(anchor="w", pady=8)

        centre = tk.Frame(middle, bg=BG)
        centre.pack(side="left", fill="both", expand=True, padx=(10, 0))
        row = tk.Frame(centre, bg=BG)
        row.pack(side="bottom", fill="x", pady=(8, 0))
        self.label(row, "Change: ", fg=TEXT).pack(side="left")
        self.change = self.entry(row, self.alter)
        self.change.pack(side="left", fill="x", expand=True, ipady=6)
        self.change_button = ttk.Button(row, text="Change it", command=self.alter)
        self.change_button.pack(side="left", padx=(8, 0))
        self.view = tk.Label(centre, bg=PANEL, fg=DIM, font=FONT, text="Type something above, like\na big dark barrel\nand press Enter")
        self.view.pack(fill="both", expand=True)

    # ---------- showing ----------
    def show_models(self):
        try:
            names = engine.models(self.settings["url"])
        except (OSError, ValueError):
            names = []
            self.say("Ollama doesn't answer, so the AI can't help now. The ready-made builders work without it.")
        self.model["values"] = names
        if names:
            self.model.set(self.settings["model"] if self.settings["model"] in names else names[0])

    def refresh(self, choose=None):
        self.assets = engine.all_assets()
        self.list.delete(0, "end")
        for asset in self.assets:
            self.list.insert("end", " " + asset.name.replace("_", " "))
        if choose in self.assets:
            self.list.selection_set(self.assets.index(choose))
            self.pick()

    def pick(self):
        if self.list.curselection():
            self.shown = engine.versions(self.assets[self.list.curselection()[0]])
            self.which["values"] = [f"{v.name[1:]}: {engine.about(v).get('change') or ('improved' if engine.about(v).get('improved') else 'first')}" for v in self.shown]
            self.which.current(len(self.shown) - 1)
            self.show(self.shown[-1])

    def show(self, version):
        if not version:
            return
        self.version, facts = version, engine.about(version)
        try:
            self.picture = tk.PhotoImage(file=version / ("back.png" if self.back.get() else "view.png"))
            self.view.configure(image=self.picture, text="")
        except tk.TclError:
            self.view.configure(image="", text="The picture is missing.")
        recipe = facts.get("builder")
        if recipe:
            self.set_picks(recipe["kind"], recipe)
        self.facts.configure(text=f"{facts.get('request', '')}\n\n{facts.get('made', '')}\n\nMade by {facts.get('model', '?')}")
        self.buttons()

    def say(self, words):
        self.log.configure(state="normal")
        if words.startswith("\r"):                       # takes the place of the last line
            self.log.delete("end-2l linestart", "end-1c")
            words = words[1:]
        self.log.insert("end", words + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def buttons(self):
        busy = self.maker is not None
        recipe = self.version and engine.about(self.version).get("builder")
        for button, on in ((self.build_button, not busy), (self.pick_button, not busy), (self.another_button, not busy and recipe),
                           (self.make_button, not busy and self.model.get()), (self.stop_button, busy), (self.change_button, not busy and self.version),
                           (self.open_button, self.version), (self.folder_button, self.version)):
            button.configure(state="normal" if on else "disabled")

    # ---------- working ----------
    def set_picks(self, kind, options=None):
        choices = builders.choices(kind)
        for old in self.more.winfo_children():
            old.destroy()
        for key in list(self.picks):
            if key not in ("kind", "size", "color", "style"):
                del self.picks[key]
        for key, values in choices.items():
            if key not in self.picks:
                self.label(self.more, key).pack(side="left", padx=(0 if len(self.picks) == 4 else 14, 0))
                self.picks[key] = ttk.Combobox(self.more, state="readonly", width=11)
                self.picks[key].pack(side="left", padx=(6, 0))
            self.picks[key]["values"] = values
        for key, value in {"kind": kind, **builders.clean(kind, options or {})}.items():
            self.picks[key].set(value)

    def build_words(self):
        words = self.wish.get().strip()
        if not words or self.maker:
            return
        kind, options, strange = builders.understand(words)
        if not kind:
            self.say(f"\nThere is no ready-made builder for that. There are builders for: {', '.join(builders.KINDS)}.\n"
                     "Press \"Ask the AI\" to let your own AI try it (this takes several minutes).")
            return
        self.set_picks(kind, options)
        if strange:
            self.say(f"\nThe {kind} builder doesn't know: {', '.join(strange)}. It leaves that out.")
        self.start(words, lambda maker: maker.build(kind, options, words), "ready-made")

    def build_picks(self):
        kind = self.picks["kind"].get()
        options = {key: box.get() for key, box in self.picks.items() if key != "kind"}
        self.start(builders.in_words(kind, **options), lambda maker: maker.build(kind, options), "ready-made")

    def another(self):
        """The same settings with other dice: a new version of the same asset."""
        version, facts = self.version, engine.about(self.version)
        recipe = {key: value for key, value in facts["builder"].items() if key not in ("kind", "seed")}
        self.start("another like it", lambda maker: maker.build(facts["builder"]["kind"], recipe, facts["request"], version.parent, "another"), "ready-made")

    def make(self):
        if self.wish.get().strip():
            words = self.wish.get().strip()
            if words == self.unfit:                      # asked again: let it write the shape itself
                self.start(words, lambda maker: maker.make(words), self.model.get())
                return

            def job(maker):
                if maker.build_chosen(words) is None:
                    self.news.put(("unfit", words))
                    raise engine.Stop(f"None of the builders can make that. They make: {', '.join(builders.KINDS)}.\n"
                                      "Press \"Ask the AI\" again to let it build the shape by itself. That takes minutes and often looks bad.")
            self.start(words, job, self.model.get())

    def alter(self):
        if self.version and self.change.get().strip():
            version, facts, change = self.version, engine.about(self.version), self.change.get().strip()
            request, recipe = facts.get("request", version.parent.name), facts.get("builder")
            new = recipe and builders.change(recipe, change)
            if new:                                      # the builder can do this by itself
                self.start(change, lambda maker: maker.build(recipe["kind"], new, request, version.parent, change, recipe["seed"]), "ready-made")
            elif self.model.get():
                self.start(change, (lambda maker: maker.build_chosen(change, version.parent, recipe, request)) if recipe else
                           (lambda maker: maker.make(request, version.parent, version, change)), self.model.get())
            else:
                self.say("\nThe builder doesn't understand that change, and there is no AI to ask.")

    def start(self, title, job, who):
        if self.maker:
            return
        self.say(f"\n{title}  ({who})")
        maker = self.maker = engine.Maker({**self.settings, "model": self.model.get()}, lambda words: self.news.put(("say", words)),
                                          lambda folder: self.news.put(("made", folder)))
        self.buttons()

        def work():
            try:
                job(maker)
                self.news.put(("done", "Finished."))
            except engine.Stop as e:
                self.news.put(("done", str(e)))
            except Exception as e:
                self.news.put(("done", f"Something went wrong: {type(e).__name__}: {e}"))
        threading.Thread(target=work, daemon=True).start()

    def stop(self):
        if self.maker:
            self.maker.stop()

    def listen(self):
        while not self.news.empty():
            kind, what = self.news.get()
            if kind == "made":
                self.refresh(what.parent)
            elif kind == "unfit":
                self.unfit = what
            else:
                self.say(what)
                if kind == "done":
                    self.maker = None
                    if what == "Finished.":
                        self.change.delete(0, "end")
                    self.buttons()
        self.root.after(100, self.listen)

    def close(self):
        self.stop()
        self.root.destroy()


if __name__ == "__main__":
    main = tk.Tk()
    Window(main)
    main.mainloop()
