"""Chat mode of the Specialists window: talk to an AI on this computer, with files and pictures.

Every chat is one file in the chats folder, with copies of what was attached. The AI only gets what you send it: it can't
open, change or run anything. Nothing goes to the internet (unless the address in the Settings tab is another computer).
"""
import base64
import json
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
import tkinter as tk
import urllib.error
import urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import rulebook
import songwriter
import storyteller
import settings_tab

HOME = Path(__file__).resolve().parent
CHATS = HOME / "chats"
PICTURES = (".png", ".jpg", ".jpeg")
MOST_TEXT = 60_000                  # characters of one attached file
MOST_PICTURE = 15_000_000           # bytes
REPLY_ROOM = 8000                   # tokens kept free for the answer
STAY = "2h"                         # how long the chat's (and the RPG's) AI stays in memory after its last use (the owner chose 2 hours)
PICTURE_TOKENS = 1200               # a guess at what one picture takes
SYSTEM = ("You are a friendly, helpful assistant in a chat window on the user's own computer. Explain things in plain words. "
          "You see only what the user writes and attaches: you can't open, change or run anything yourself, so never say that you did. "
          "When you write a program, give each complete file in one fenced code block and say what to call it. "
          "When you aren't sure, say so.")


BUILD_ASK = ("Now write the request for the team that will build this game, from everything we said in this chat. "
             "Describe it rather than naming an existing game. Say: what the player sees and does, the controls, the rules, "
             "how scoring and difficulty work, how it ends, and the look (colours, style). Use what I chose; where we didn't "
             "decide something, pick something simple and say it. Plain sentences, no code, no headings.\n\n"
             "Answer in exactly this form:\nNAME: a short job name with letters, numbers and _ only\nREQUEST:\nthe request")


BOOK_ASK = ("# Pages from the {title} rule book\n\nThese pages were looked up in the book's index for my question. Answer from "
            "them: say what the rules are, and name the page you found it on (\"page 129\"). If these pages don't answer it, "
            "say so plainly and suggest other words I could ask with. Don't make up rules. When the answer needs numbers from a table, "
            "first copy the table rows you use exactly as they are written below (each value is named by its column, for "
            "example \"3: 4\" is the value in column 3), then give the value from the column that fits my question.\n\n{pages}\n\n# My question\n\n")


class Unusable(Exception):
    """An attachment or message that can't be sent, with the reason in plain words."""


# ---------- without a screen ----------

def read_attachment(path):
    """{"name", "text"} or {"name", "picture"} (base64) for a file the user picked."""
    path = Path(path)
    try:
        if path.suffix.lower() in PICTURES:
            if path.stat().st_size > MOST_PICTURE:
                raise Unusable(f"{path.name} is too big for a picture (15 MB at most).")
            return {"name": path.name, "picture": base64.b64encode(path.read_bytes()).decode()}
        if path.stat().st_size > MOST_TEXT * 4:
            raise Unusable(f"{path.name} is too big. The AI can read about {MOST_TEXT:,} characters of a file.")
        data = path.read_bytes()
    except OSError as e:
        raise Unusable(f"{path.name} can't be opened ({e.strerror}).")
    if b"\0" in data and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise Unusable(f"{path.name} isn't a text file or a PNG or JPG picture, so the AI can't read it. "
                       "For a PDF or Word file, copy the text and paste it, or save it as .txt first.")
    for code in ("utf-16",) if data.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = data.decode(code)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise Unusable(f"{path.name} can't be read as text.")
    if len(text) > MOST_TEXT:
        raise Unusable(f"{path.name} is too long: {len(text):,} characters, and {MOST_TEXT:,} is the most.")
    return {"name": path.name, "text": text}


def for_ollama(message, newest=False):
    """One saved message as Ollama wants it: attached text goes into the words, pictures beside them.
    The rule book pages looked up for a question go only with the newest one, so old pages don't fill the AI's memory."""
    words, pictures = message["content"], []
    looked_up = message.get("book")
    if newest and looked_up and rulebook.book():
        book = rulebook.book()
        pages = [p for p in looked_up["pages"] if p in book.pages]
        words = BOOK_ASK.format(title=book.title, pages=book.text_for(pages)) + words
    for one in message.get("attached", []):
        if "picture" in one:
            pictures.append(one["picture"])
        else:
            words += f"\n\n# Attached file: {one['name']}\n\n````\n{one['text']}\n````"
    return {"role": message["role"], "content": words, **({"images": pictures} if pictures else {})}


def size(message):
    """Roughly how many tokens a message takes."""
    return len(message["content"]) // 3 + PICTURE_TOKENS * len(message.get("images", [])) + 10


def fit(messages, context, system=SYSTEM, convert=for_ollama):
    """The newest messages that fit in the AI's memory. Returns (messages for Ollama, how many old ones were left out).
    convert(message, newest) turns one saved message into what Ollama gets."""
    room = context - min(REPLY_ROOM, context // 2) - len(system) // 3
    kept = []
    for message in reversed([convert(m, i == len(messages) - 1) for i, m in enumerate(messages)]):
        room -= size(message)
        if room < 0:
            break
        kept.insert(0, message)
    if not kept:
        raise Unusable("This is more than the AI can read at once. Attach fewer or shorter files, or raise Memory in the Settings tab.")
    while kept[0]["role"] != "user":
        kept.pop(0)
    return kept, len(messages) - len(kept)


def pieces(content):
    """Split an answer into ("text", words) and ("code", language, code) parts."""
    parts, at = [], 0
    for m in re.finditer(r"^[ \t]*(`{3,})([^\n`]*)\n(.*?)(?:^[ \t]*\1[ \t]*$|\Z)", content, re.S | re.M):
        if content[at:m.start()].strip():
            parts.append(("text", content[at:m.start()].strip("\n")))
        parts.append(("code", m.group(2).strip(), m.group(3).rstrip("\n")))
        at = m.end()
    if content[at:].strip():
        parts.append(("text", content[at:].strip("\n")))
    return parts


def suggested_name(language):
    ending = {"python": ".py", "py": ".py", "gdscript": ".gd", "gd": ".gd", "javascript": ".js", "js": ".js", "html": ".html", "css": ".css",
              "json": ".json", "c": ".c", "cpp": ".cpp", "c++": ".cpp", "java": ".java", "powershell": ".ps1", "bash": ".sh",
              "markdown": ".md"}.get(language.lower().split(" ")[0] if language else "", ".txt")
    return "program" + ending


def save_chat(folder, chat):
    folder.mkdir(exist_ok=True)
    path = folder / f"{chat['id']}.json"
    new = path.with_suffix(".new")
    new.write_text(json.dumps(chat, ensure_ascii=False), encoding="utf-8")
    os.replace(new, path)


def load_chats(folder):
    """All saved chats, newest first. A damaged file is left alone and not shown."""
    found = []
    for path in folder.glob("*.json"):
        try:
            chat = json.loads(path.read_text(encoding="utf-8"))
            if chat["id"] == path.stem and isinstance(chat["messages"], list) and chat["title"] is not None:
                found.append((path.stat().st_mtime, chat))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return [chat for _, chat in sorted(found, key=lambda one: one[0], reverse=True)]


def request(url, payload=None, timeout=1800):
    data = json.dumps(payload).encode() if payload is not None else None
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}), timeout=timeout)


def models(url):
    """{"gemma4:e4b": {"vision", "thinking", ...}, ...}"""
    with request(url + "/api/tags", timeout=5) as r:
        names = [m["name"] for m in json.loads(r.read()).get("models", [])]
    found = {}
    for name in sorted(names):
        with request(url + "/api/show", {"model": name}, timeout=20) as r:
            abilities = set(json.loads(r.read()).get("capabilities") or [])
        if not abilities or "completion" in abilities:
            found[name] = abilities
    return found


def in_memory(url):
    """The AIs Ollama has in memory now: {"gemma4:e4b": 2.2, ...} (GB)."""
    with request(url + "/api/ps", timeout=5) as r:
        return {m["name"]: m.get("size", 0) / 1e9 for m in json.loads(r.read()).get("models", [])}


def memory_use(url):
    """Every AI in memory: {"name": GB}. Ollama's own figure can be far too low (it said 2.2 GB for an AI using 7.4), so on
    Linux the real use of each AI's runner program is read instead, found by the model file it was started with."""
    with request(url + "/api/ps", timeout=5) as r:
        found = {m["name"]: m.get("size", 0) / 1e9 for m in json.loads(r.read()).get("models", [])}
    if os.name == "nt" or not Path("/proc").exists() or not url.startswith(("http://127.0.0.1", "http://localhost")):
        return found
    used = {}                                          # model file -> GB, from the runners' command lines
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args = (proc / "cmdline").read_bytes().decode(errors="replace").split("\0")
            if "--model" in args:
                pages = int((proc / "statm").read_text().split()[1])
                used[args[args.index("--model") + 1]] = used.get(args[args.index("--model") + 1], 0) + pages * os.sysconf("SC_PAGE_SIZE") / 1e9
        except (OSError, ValueError, IndexError):
            continue
    for name in found:
        try:
            with request(url + "/api/show", {"model": name}, timeout=10) as r:
                files = re.findall(r"^FROM\s+(\S+)", json.loads(r.read()).get("modelfile", ""), re.M)
            real = sum(used.get(f, 0) for f in files)
            if real:
                found[name] = real
        except (OSError, ValueError):
            continue
    return found


def load(url, model, context):
    """Put the AI in memory now, so the first answer doesn't wait for it (an empty request only loads it)."""
    with request(url + "/api/generate", {"model": model, "keep_alive": STAY, "options": {"num_ctx": context}}, timeout=600) as r:
        r.read()


def unload(url, model):
    with request(url + "/api/generate", {"model": model, "keep_alive": 0}, timeout=60) as r:
        r.read()


def talk(url, model, abilities, messages, context, say, stopped, system=SYSTEM):
    """Send the chat and hand over the answer as it is written: say("words", text), then say("done" or "error", text)."""
    payload = {"model": model, "stream": True, "keep_alive": STAY, "messages": [{"role": "system", "content": system}] + messages,
               "options": {"num_ctx": context, "num_predict": min(REPLY_ROOM, context // 2)}}
    if "thinking" in abilities:
        payload["think"] = False
    try:
        with request(url + "/api/chat", payload) as response:
            for line in response:
                if stopped.is_set():
                    return                  # closing the connection makes Ollama stop writing
                chunk = json.loads(line)
                if "error" in chunk:
                    return say("error", f"The AI reported: {chunk['error']}")
                words = chunk.get("message", {}).get("content", "")
                if words:
                    say("words", words)
                if chunk.get("done"):
                    return say("done", "The answer reached its longest length. Write \"go on\" for the rest."
                               if chunk.get("done_reason") == "length" else "")
        say("error", "The answer ended early.")
    except urllib.error.HTTPError as e:
        say("error", f"The AI couldn't answer ({e.code}): {e.read().decode(errors='replace')[:300]}")
    except (OSError, ValueError) as e:
        say("error", f"No answer from Ollama ({e}). Is it running?")


CLIPBOARD = r"""
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if ([Windows.Forms.Clipboard]::ContainsFileDropList()) { [Windows.Forms.Clipboard]::GetFileDropList() }
elseif ([Windows.Forms.Clipboard]::ContainsImage()) { [Windows.Forms.Clipboard]::GetImage().Save($env:CHAT_PICTURE, [Drawing.Imaging.ImageFormat]::Png); $env:CHAT_PICTURE }
"""


def copied_files(folder):
    """Files or a picture (such as a screenshot) on the Windows clipboard, as paths."""
    if os.name != "nt":
        return []
    picture = Path(folder) / f"pasted_{time.strftime('%H%M%S')}.png"
    done = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", CLIPBOARD], capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "CHAT_PICTURE": str(picture)}, stdin=subprocess.DEVNULL, timeout=20,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    return [Path(line.strip()) for line in done.stdout.splitlines() if line.strip()]


def build_request(answer):
    """The job name and request from the AI's answer to BUILD_ASK: (name, request). The name may be ""."""
    name = re.search(r"^\W*NAME\W*:\W*(.+)$", answer, re.M | re.I)
    body = re.split(r"^\W*REQUEST\W*:[\s*_]*", answer, maxsplit=1, flags=re.M | re.I)
    request = (body[1] if len(body) > 1 else re.sub(r"^\W*NAME\W*:.*$", "", answer, flags=re.M | re.I)).strip()
    clean = re.sub(r"[^A-Za-z0-9_]", "", re.sub(r"[\s-]+", "_", name.group(1).strip())).strip("_").lower()[:30] if name else ""
    return clean, request


def ask_once(url, model, abilities, messages, context, timeout=1800, system=SYSTEM):
    """One whole answer, not streamed. Raises OSError or ValueError with a reason when there is none."""
    payload = {"model": model, "stream": False, "keep_alive": STAY, "messages": [{"role": "system", "content": system}] + messages,
               "options": {"num_ctx": context, "num_predict": min(REPLY_ROOM, context // 2)}}
    if "thinking" in abilities:
        payload["think"] = False
    try:
        with request(url + "/api/chat", payload, timeout) as response:
            data = json.loads(response.read())
    except urllib.error.HTTPError as e:
        raise OSError(f"the AI couldn't answer ({e.code})") from e
    if "error" in data:
        raise ValueError(data["error"])
    return data.get("message", {}).get("content", "")


# ---------- the page ----------

class ChatPage:
    NEW, DELETE, BOOK = "New chat", "Delete this chat", True      # the RPG page changes these
    SONGS = True                                                   # the Songwriter (Suno) and Storyteller choices; not in the RPG

    def __init__(self, parent, colours, sans, busy_jobs, folder=None, on_build=None, on_pick=None):
        """on_build(name, request) opens the New game window with them filled in (the "Build this" button).
        on_pick(name) tells the window that a new chat AI was chosen (saved as the Chat AI in settings.txt)."""
        self.c, self.sans, self.busy_jobs, self.folder = colours, sans, busy_jobs, folder or CHATS
        self.on_build, self.on_pick, self.building = on_build, on_pick, False
        self.loaded, self.loading, self.visible, self.next_look, self.previous = {}, None, False, 0, None
        self.frame = tk.Frame(parent, bg=colours["bg"])
        self.attached, self.pictures, self.abilities = [], [], {}
        self.chat, self.answer, self.stopped, self.round = None, None, None, 0
        self.inbox = queue.Queue()
        self.asked_busy = False
        self.build()
        self.new_chat()
        self.fill_list()
        self.look_for_models()
        self.timer = self.frame.after(80, self.tick)
        self.frame.bind("<Destroy>", self.closed)

    def build(self):
        bg, panel, text, dim = (self.c[k] for k in ("bg", "panel", "text", "dim"))
        left = tk.Frame(self.frame, bg=bg, width=230)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        ttk.Button(left, text=self.NEW, style="Accent.TButton", command=self.new_pressed).pack(fill="x", pady=(0, 6))
        ttk.Button(left, text=self.DELETE, command=self.delete_chat).pack(side="bottom", fill="x", pady=(6, 0))
        self.list = tk.Listbox(left, bg=panel, fg=text, bd=0, highlightthickness=0, selectbackground="#3a4150", selectforeground=text,
                               activestyle="none", exportselection=False, font=(self.sans, 10))
        self.list.pack(fill="both", expand=True)
        self.list.bind("<<ListboxSelect>>", lambda e: self.pick())

        right = self.right = tk.Frame(self.frame, bg=bg)
        right.pack(side="left", fill="both", expand=True)
        top = self.top = tk.Frame(right, bg=bg)
        top.pack(fill="x", pady=(0, 6))
        tk.Label(top, text="AI:", bg=bg, fg=dim).pack(side="left")
        self.model = ttk.Combobox(top, state="readonly", width=24)
        self.model.pack(side="left", padx=8)
        self.model.bind("<<ComboboxSelected>>", lambda e: self.picked())
        self.memory_note = tk.Label(top, bg=bg, fg=dim)
        self.memory_note.pack(side="left", padx=(0, 6))
        self.load_button = ttk.Button(top, text="Load", width=8, command=self.load_or_unload)
        self.load_button.pack(side="left", padx=(0, 8))
        ttk.Button(top, text="Memory…", command=lambda: MemoryWindow(self)).pack(side="left", padx=(0, 8))
        self.use_book = tk.BooleanVar(value=False)
        if self.BOOK and rulebook.BOOK.exists():
            tk.Checkbutton(top, text="Rule book: OSRIC", variable=self.use_book, bg=bg, fg=text, selectcolor=panel, activebackground=bg,
                           activeforeground=text, command=self.book_switched).pack(side="right")
        self.songwriter = tk.BooleanVar(value=False)
        self.storyteller = tk.BooleanVar(value=False)
        if self.SONGS:
            tk.Checkbutton(top, text="Storyteller", variable=self.storyteller, bg=bg, fg=text, selectcolor=panel, activebackground=bg,
                           activeforeground=text, command=self.stories_switched).pack(side="right", padx=(8, 0))
            tk.Checkbutton(top, text="Songwriter (Suno)", variable=self.songwriter, bg=bg, fg=text, selectcolor=panel, activebackground=bg,
                           activeforeground=text, command=self.songs_switched).pack(side="right", padx=(8, 0))
        self.note = tk.Label(top, bg=bg, fg=dim, anchor="w")
        self.note.pack(side="left", fill="x", expand=True)

        # From the bottom up, so the chat bar stays in view in a small window
        bar = self.bar = tk.Frame(right, bg=panel, padx=8, pady=8)
        bar.pack(side="bottom", fill="x")
        self.send_button = ttk.Button(bar, text="Send", style="Accent.TButton", command=self.send)
        self.send_button.pack(side="right", anchor="s", padx=(8, 0))
        if self.on_build:
            self.build_button = ttk.Button(bar, text="Build this…", command=self.build_this)
            self.build_button.pack(side="right", anchor="s", padx=(8, 0))
        ttk.Button(bar, text="Add files…", command=self.add_files).pack(side="left", anchor="s", padx=(0, 8))
        self.entry = tk.Text(bar, height=4, bg=bg, fg=text, insertbackground=text, font=(self.sans, 11), wrap="word", bd=0, padx=8, pady=6,
                             highlightthickness=1, highlightbackground="#3a4150", highlightcolor=self.c["accent"], undo=True)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self.enter)
        self.entry.bind("<<Paste>>", self.paste)
        self.chips = tk.Frame(right, bg=bg)
        self.chips.pack(side="bottom", fill="x")

        middle = tk.Frame(right, bg=bg)
        middle.pack(fill="both", expand=True, pady=(0, 6))
        self.view = tk.Text(middle, bg=panel, fg=text, font=(self.sans, 11), wrap="word", bd=0, padx=16, pady=10, highlightthickness=0,
                            spacing2=2, spacing3=4, state="disabled", cursor="arrow")
        scroll = ttk.Scrollbar(middle, command=self.view.yview)
        self.view.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.view.pack(fill="both", expand=True)
        mono = "Consolas" if os.name == "nt" else "DejaVu Sans Mono"
        self.view.tag_configure("you", font=(self.sans, 10, "bold"), foreground=self.c["accent"], spacing1=14)
        self.view.tag_configure("ai", font=(self.sans, 10, "bold"), foreground=self.c["good"], spacing1=14)
        self.view.tag_configure("dim", foreground=dim, font=(self.sans, 10))
        self.view.tag_configure("bad", foreground=self.c["bad"])
        self.view.tag_configure("head", font=(self.sans, 12, "bold"), spacing1=6)
        self.view.tag_configure("bold", font=(self.sans, 11, "bold"))
        self.view.tag_configure("inline", font=(mono, 10), background="#1b1e24")
        self.view.tag_configure("code", font=(mono, 10), background="#1b1e24", lmargin1=12, lmargin2=12, spacing2=0, spacing3=0, wrap="char")
        self.view.tag_raise("sel")

    # ----- which AI -----

    def settings(self):
        s = settings_tab.read_settings(settings_tab.SETTINGS)
        context = s.get("context_size", "32768")
        return (s.get("ollama_url", settings_tab.ADDRESS).rstrip("/"), int(context) if context.isdigit() else 32768,
                s.get("chat_model") or s.get("model", ""))          # the Settings tab's Chat AI, else the main AI

    def look_for_models(self):
        url, inbox = self.settings()[0], self.inbox      # a thread must not hold the window: only Tk's own thread may clean it up

        def work():
            try:
                inbox.put((None, "models", models(url)))
            except Exception as e:
                inbox.put((None, "no models", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def show_ability(self):
        if not self.model.get():
            return
        self.note.configure(fg=self.c["dim"], text="Reads text files and pictures. Runs on your own AI." if "vision" in self.abilities.get(self.model.get(), ())
                            else "Reads text files, but can't see pictures. Runs on your own AI.")

    # ----- the AI in memory -----

    def picked(self):
        """A new chat AI: remember it as the Chat AI, and put it in memory if the chat is open. The AI picked before is
        taken out of memory first (unless a build is using it), because two big AIs don't fit in memory together."""
        model, old = self.model.get(), self.previous
        self.previous = model
        if old == model or old not in self.loaded or (old in self.busy_models() and self.busy_jobs()):
            old = None
        try:
            settings_tab.save_settings(settings_tab.SETTINGS, {"chat_model": model})
        except OSError:
            pass
        if self.on_pick:
            self.on_pick(model)
        self.show_ability()
        if self.visible:
            self.start_loading(unload_first=old)
        elif old:
            self.unload_quietly(old)

    def unload_quietly(self, model):
        url, inbox = self.settings()[0], self.inbox

        def work():
            try:
                unload(url, model)
            except (OSError, ValueError):
                pass
            inbox.put((None, "unloaded", model))
        threading.Thread(target=work, daemon=True).start()

    def shown(self):
        """Chat mode was opened: load its AI now, while you type."""
        self.visible = True
        self.auto_load()

    def auto_load(self):
        """Load the AI by itself only when it is the one the settings name. When that one isn't installed, the list shows
        another, and loading that unasked could fill the memory (a big AI next to the 35B got Ollama killed)."""
        model, wanted = self.model.get(), self.settings()[2]
        if model and model == wanted:
            self.start_loading()
        elif model:
            self.say(f"{wanted or 'The chosen AI'} isn't installed. Pick an AI above, and it loads.", "bad")

    def hidden(self):
        self.visible = False

    def start_loading(self, model=None, unload_first=None):
        model = model or self.model.get()
        if not model or self.loading or (model in self.loaded and not unload_first):
            return
        url, context, _ = self.settings()
        self.loading, inbox = model, self.inbox
        keep = self.busy_models() if self.busy_jobs() else set()       # a running build's AIs stay
        self.show_memory()

        def work():
            try:
                if unload_first:
                    try:
                        unload(url, unload_first)
                    except (OSError, ValueError):
                        pass
                try:        # only one AI at a time for chatting: two big ones don't fit, and Ollama gets killed
                    for other in in_memory(url):
                        if other != model and other not in keep:
                            unload(url, other)
                except (OSError, ValueError):
                    pass
                load(url, model, context)
                inbox.put((None, "loaded", model))
            except (OSError, ValueError) as e:
                inbox.put((None, "not loaded", f"{model}: {e}"))
        threading.Thread(target=work, daemon=True).start()

    def load_or_unload(self):
        model = self.model.get()
        if not model or self.loading:
            return
        if model not in self.loaded:
            self.start_loading()
            return
        if model in self.busy_models() and self.busy_jobs():
            messagebox.showinfo("Unload", f"{model} is also the AI that is building {', '.join(self.busy_jobs())} now, so it stays in memory.")
            return
        url, inbox = self.settings()[0], self.inbox

        def work():
            try:
                unload(url, model)
            except (OSError, ValueError):
                pass
            inbox.put((None, "unloaded", model))
        threading.Thread(target=work, daemon=True).start()

    def busy_models(self):
        """The AIs that building uses (the main AI and the specialists' own)."""
        s = settings_tab.read_settings(settings_tab.SETTINGS)
        return {v for k, v in s.items() if k == "model" or k.startswith("model_")}

    def look_at_memory(self):
        url, inbox = self.settings()[0], self.inbox

        def work():
            try:
                inbox.put((None, "memory", in_memory(url)))
            except (OSError, ValueError):
                inbox.put((None, "memory", {}))
        threading.Thread(target=work, daemon=True).start()

    def show_memory(self):
        model = self.model.get()
        if self.loading:
            self.memory_note.configure(text=f"Loading {self.loading}…", fg=self.c["dim"])
            self.load_button.configure(text="Load", state="disabled")
        elif model in self.loaded:
            self.memory_note.configure(text=f"In memory ({self.loaded[model]:.1f} GB)", fg=self.c["good"])
            self.load_button.configure(text="Unload", state="normal")
        else:
            self.memory_note.configure(text="Not in memory", fg=self.c["dim"])
            self.load_button.configure(text="Load", state="normal" if model else "disabled")

    def book_switched(self):
        if self.use_book.get():
            self.say("Questions now go with the pages the book's index points to. The answer names its pages.")
        else:
            self.show_ability()

    def songs_switched(self):
        if self.songwriter.get():
            self.storyteller.set(False)
        self.helper_switched()
        if self.songwriter.get():
            self.say("Songwriter: ask for a song; you get a title, a style for Suno's \"Style of Music\" box, and the lyrics.")

    def stories_switched(self):
        if self.storyteller.get():
            self.songwriter.set(False)
        self.helper_switched()
        if self.storyteller.get():
            self.say("Storyteller: ask for a short story, a story in chapters (then say next), a story of an RPG adventure "
                     "(paste what happened), or a cutscene for a game.")

    def helper_switched(self):
        """Songwriter or Storyteller was ticked or unticked: the chat remembers it."""
        self.chat["songwriter"], self.chat["storyteller"] = self.songwriter.get(), self.storyteller.get()
        if self.chat["messages"]:
            save_chat(self.folder, self.chat)
        if not self.songwriter.get() and not self.storyteller.get():
            self.show_ability()

    def say(self, words, colour="dim"):
        self.note.configure(text=words, fg=self.c[colour])

    # ----- the list of chats -----

    def fill_list(self):
        self.chats = load_chats(self.folder)
        self.list.delete(0, "end")
        for i, chat in enumerate(self.chats):
            self.list.insert("end", " " + chat["title"])
            if chat["id"] == self.chat["id"]:
                self.list.selection_set(i)

    def new_pressed(self):
        self.new_chat()

    def new_chat(self):
        self.stop()
        self.chat = {"id": f"{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 1000000:06d}", "title": "", "messages": []}
        if self.songwriter.get():
            self.chat["songwriter"] = True              # a new chat keeps the Songwriter or Storyteller choice
        if self.storyteller.get():
            self.chat["storyteller"] = True
        self.list.selection_clear(0, "end")
        self.show_chat()
        self.entry.focus_set()

    def pick(self):
        chosen = self.list.curselection()
        if chosen and self.chats[chosen[0]]["id"] != self.chat["id"]:
            wanted = self.chats[chosen[0]]["id"]
            self.stop()
            self.chat = next(c for c in load_chats(self.folder) if c["id"] == wanted)
            self.songwriter.set(bool(self.chat.get("songwriter")))
            self.storyteller.set(bool(self.chat.get("storyteller")) and not self.songwriter.get())
            self.fill_list()
            self.show_chat()

    def delete_chat(self):
        if not self.chat["messages"]:
            return
        if messagebox.askyesno("Delete this chat", f"Delete \"{self.chat['title']}\" for good?\n\nThe files you attached stay where they are; "
                                                   "only the chat's own copies go."):
            self.stop()
            (self.folder / f"{self.chat['id']}.json").unlink(missing_ok=True)
            self.new_chat()
            self.fill_list()

    # ----- showing the chat -----

    def show_chat(self):
        self.pictures = []
        self.view.configure(state="normal")
        self.view.delete("1.0", "end")
        if not self.chat["messages"]:
            self.welcome()
        for message in self.chat["messages"]:
            self.show_message(message)
        self.view.configure(state="disabled")
        self.view.see("end")

    def welcome(self):
        self.view.insert("end", "What would you like to talk about?\n", "head")
        self.view.insert("end", "Ask a question, or add a program or a picture and ask about it.\n"
                                "Enter sends. Shift+Enter starts a new line. Ctrl+V also pastes screenshots and copied files.\n", "dim")

    def show_message(self, message):
        yours = message["role"] == "user"
        self.view.insert("end", "You\n" if yours else f"{message.get('model', 'AI')}\n", "you" if yours else "ai")
        for one in message.get("attached", []):
            picture = self.small_picture(one) if one["name"].lower().endswith(".png") else None
            if picture:
                self.view.image_create("end", image=picture, pady=4)
                self.view.insert("end", "\n")
            self.view.insert("end", f"📎 {one['name']}\n", "dim")
        if yours:
            self.view.insert("end", message["content"] + "\n")
            if message.get("book"):
                self.show_book(message["book"])
        else:
            self.show_answer(message["content"])
        if message.get("note"):
            self.view.insert("end", message["note"] + "\n", "dim")

    def show_book(self, looked_up):
        found = f" ({looked_up['found']})" if looked_up.get("found") else " (by its words: the index had nothing)"
        self.view.insert("end", f"📖 Looked up in OSRIC: page{'s' if len(looked_up['pages']) > 1 else ''} "
                                f"{', '.join(map(str, looked_up['pages']))}{found}\n", "dim")
        book = rulebook.book()
        pdf = rulebook.BOOK.parent / book.pdf if book and book.pdf else None
        if pdf and pdf.exists():
            row = tk.Frame(self.view, bg=self.c["panel"])
            for page in looked_up["pages"]:
                ttk.Button(row, text=f"Open page {page}", command=lambda p=page: self.open_page(pdf, p + book.offset)).pack(side="left", padx=(0, 4))
            self.view.window_create("end", window=row, pady=2)
            self.view.insert("end", "\n")

    def open_page(self, pdf, pdf_page):
        """The PDF at that page, in the web browser (browsers jump to #page=N; most PDF programs ignore it)."""
        import webbrowser
        webbrowser.open(pdf.resolve().as_uri() + f"#page={pdf_page}")

    def small_picture(self, one):
        try:
            picture = tk.PhotoImage(data=one["picture"])
        except (tk.TclError, KeyError):
            return None
        times = max(1, -(-picture.width() // 360), -(-picture.height() // 240))
        picture = picture.subsample(times) if times > 1 else picture
        self.pictures.append(picture)            # Tk forgets a picture that nobody holds on to
        return picture

    def show_answer(self, content):
        for part in pieces(content):
            if part[0] == "code":
                _, language, code = part
                row = tk.Frame(self.view, bg="#1b1e24")
                tk.Label(row, text=language or "code", bg="#1b1e24", fg=self.c["dim"], font=(self.sans, 9)).pack(side="left", padx=(4, 10))
                ttk.Button(row, text="Copy", command=lambda c=code: self.copy(c)).pack(side="left", padx=2, pady=2)
                ttk.Button(row, text="Save as…", command=lambda c=code, l=language: self.save_code(c, l)).pack(side="left", padx=2, pady=2)
                self.view.window_create("end", window=row, pady=4)
                self.view.insert("end", "\n")
                self.view.insert("end", code + "\n", "code")
                continue
            for line in part[1].split("\n"):
                head = re.match(r"#{1,6}\s+(.*)", line)
                if head:
                    self.view.insert("end", head.group(1).replace("**", "") + "\n", "head")
                    continue
                line = re.sub(r"^(\s*)[*-]\s+", r"\1•  ", line)
                for bit in re.split(r"(\*\*[^*\n]+\*\*|`[^`\n]+`)", line):
                    if len(bit) > 4 and bit.startswith("**") and bit.endswith("**"):
                        self.view.insert("end", bit[2:-2], "bold")
                    elif len(bit) > 2 and bit.startswith("`") and bit.endswith("`"):
                        self.view.insert("end", bit[1:-1], "inline")
                    else:
                        self.view.insert("end", bit)
                self.view.insert("end", "\n")

    def copy(self, words):
        self.frame.clipboard_clear()
        self.frame.clipboard_append(words)
        self.say("Copied.", "good")

    def save_code(self, code, language):
        path = filedialog.asksaveasfilename(parent=self.frame, title="Save the code", initialfile=suggested_name(language))
        if path:
            try:
                Path(path).write_text(code + "\n", encoding="utf-8")
                self.say(f"Saved {Path(path).name}.", "good")
            except OSError as e:
                messagebox.showerror("Save the code", f"Couldn't save: {e}")

    # ----- attachments -----

    def add_files(self):
        self.attach(filedialog.askopenfilenames(parent=self.frame, title="Add files or pictures", filetypes=[
            ("All files", "*.*"), ("Pictures", "*.png *.jpg *.jpeg"), ("Programs and text", "*.py *.gd *.js *.html *.css *.json *.txt *.md *.c *.cpp *.java *.log")]))

    def attach(self, paths):
        trouble = []
        for path in paths:
            try:
                self.attached.append(read_attachment(path))
            except Unusable as e:
                trouble.append(str(e))
        self.show_chips()
        if trouble:
            messagebox.showinfo("Add files", "\n\n".join(trouble))

    def show_chips(self):
        for old in self.chips.winfo_children():
            old.destroy()
        for i, one in enumerate(self.attached):
            name = one["name"] if len(one["name"]) < 28 else one["name"][:25] + "…"
            ttk.Button(self.chips, text=f"📎 {name}  ✕", command=lambda i=i: (self.attached.pop(i), self.show_chips())).grid(
                row=i // 4, column=i % 4, padx=(0, 6), pady=(0, 6), sticky="w")
        if not self.attached:
            self.chips.configure(height=1)

    def paste(self, _event=None):
        try:
            self.frame.clipboard_get()
            return None                          # words: the box pastes them itself
        except tk.TclError:
            pass
        inbox = self.inbox

        def work():
            try:
                with tempfile.TemporaryDirectory(prefix="specialists_paste_") as folder:
                    found, trouble = [], []
                    for path in copied_files(folder):
                        try:
                            found.append(read_attachment(path))
                        except Unusable as e:
                            trouble.append(str(e))
                inbox.put((None, "pasted", (found, trouble)))
            except (OSError, subprocess.SubprocessError) as e:
                inbox.put((None, "pasted", ([], [f"Couldn't paste that ({e}).",])))
        threading.Thread(target=work, daemon=True).start()
        return "break"

    # ----- talking -----

    def enter(self, event):
        if event.state & 1:                      # Shift: a new line
            return None
        self.send()
        return "break"

    # What the RPG page changes: the AI's instructions, how messages are made ready, and what happens after an answer
    def system(self):
        if self.songwriter.get():
            return songwriter.SYSTEM + songwriter.EXAMPLES
        if self.storyteller.get():
            return storyteller.SYSTEM
        return SYSTEM

    def ready(self, messages, context):
        if not self.storyteller.get():
            return fit(messages, context, self.system())
        # Only in what is sent, never in the saved chat: a good cutscene when one is asked for, and fresh names for a new story
        shown = storyteller.sample_for(messages)
        newest = {**messages[-1], "content": messages[-1]["content"] + storyteller.fresh_names(messages, self.chat["id"])}
        kept, left_out = fit(messages[:-1] + [newest], context - sum(size(m) for m in shown), self.system())
        return shown + kept, left_out

    def dress(self, message):
        """Add to a new message before it is saved (here: the rule book pages)."""
        if self.use_book.get() and message["content"] and rulebook.book():
            pages, found = rulebook.book().look_up(message["content"])
            if pages:
                message["book"] = {"pages": pages, "found": found}

    def answered(self, message):
        """An answer was kept (message is already in the chat)."""
        if self.storyteller.get() and not message.get("note"):
            asked = [m["content"] for m in self.chat["messages"] if m["role"] == "user"]
            note = storyteller.look_over(message["content"], " ".join(asked))
            if note:
                message["note"] = note

    def send(self, words=None):
        if self.answer is not None:
            self.stop()
            return
        typed = words is None
        words, model = (self.entry.get("1.0", "end").strip() if typed else words), self.model.get()
        if not words and not self.attached:
            return
        if not model:
            self.say("No AI found. Start Ollama; this looks again by itself.", "bad")
            self.look_for_models()
            return
        message = {"role": "user", "content": words or "Please look at what I attached.", "attached": self.attached}
        self.dress(message)
        pictures = any("picture" in a for m in self.chat["messages"] + [message] for a in m.get("attached", []))
        if pictures and self.abilities.get(model) and "vision" not in self.abilities[model]:
            able = [n for n, a in self.abilities.items() if "vision" in a]
            messagebox.showinfo("Pictures", f"{model} can't see pictures, and there is one in this chat."
                                + (f"\n\nChoose one of these instead: {', '.join(able)}" if able else ""))
            return
        url, context, _ = self.settings()
        try:
            ready, left_out = self.ready(self.chat["messages"] + [message], context)
        except Unusable as e:
            messagebox.showinfo("Too much at once", str(e))
            return
        busy = self.busy_jobs()
        if busy and not self.asked_busy:
            if not messagebox.askyesno("The AI is busy building", f"The AI is working on {', '.join(busy)}.\n\nChatting now slows that down, and your answer "
                                                                  "may be cut off when the next building step starts. Chat anyway?"):
                return
            self.asked_busy = True
        self.chat["title"] = self.chat["title"] or " ".join(message["content"].split())[:40]
        self.chat["messages"].append(message)
        save_chat(self.folder, self.chat)
        self.attached = []
        self.show_chips()
        if typed:
            self.entry.delete("1.0", "end")
        self.fill_list()
        self.show_chat()
        self.answer, self.stopped, self.round = "", threading.Event(), self.round + 1
        self.writing_model, number = model, self.round
        self.view.configure(state="normal")
        self.view.insert("end", self.speaker(model) + "\n", "ai")
        self.view.mark_set("answer", "end-1c")
        self.view.mark_gravity("answer", "left")
        self.view.configure(state="disabled")
        self.view.see("end")
        self.send_button.configure(text="Stop")
        self.say("Thinking… The first answer takes longer while the AI loads."
                 + (f" ({left_out} old messages no longer fit.)" if left_out else ""))
        inbox = self.inbox
        threading.Thread(target=talk, daemon=True, args=(url, model, self.abilities.get(model, set()), ready, context,
                                                         lambda kind, text: inbox.put((number, kind, text)), self.stopped, self.system())).start()

    def build_this(self):
        """Ask the AI to turn this chat into a build request, then open the New game window with it to check."""
        if self.building:
            return
        if self.answer is not None:
            self.say("Wait for the answer to finish, then press Build this.", "bad")
            return
        if not any(m["role"] == "assistant" for m in self.chat["messages"]):
            messagebox.showinfo("Build this", "First talk with the AI about the game you want: how it plays, the controls, "
                                              "the look. Then press Build this, and it writes the request for the builders.")
            return
        model = self.model.get()
        if not model:
            self.say("No AI found. Start Ollama; this looks again by itself.", "bad")
            return
        url, context, _ = self.settings()
        try:
            ready, _ = fit(self.chat["messages"] + [{"role": "user", "content": BUILD_ASK}], context)
        except Unusable as e:
            messagebox.showinfo("Too much at once", str(e))
            return
        self.building = True
        self.build_button.configure(text="Writing the request…", state="disabled")
        self.say("Writing a build request from this chat. You can check and change it before anything starts.")
        inbox, abilities = self.inbox, self.abilities.get(model, set())

        def work():
            try:
                inbox.put((None, "request", build_request(ask_once(url, model, abilities, ready, context))))
            except (OSError, ValueError) as e:
                inbox.put((None, "no request", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def request_written(self, result, trouble=None):
        self.building = False
        self.build_button.configure(text="Build this…", state="normal")
        if trouble or not result[1].strip():
            self.say(f"No request came back ({trouble or 'the answer was empty'}). Try again.", "bad")
            return
        self.show_ability()
        self.on_build(*result)

    def speaker(self, model):
        return model

    def show_writing(self, words):
        """More of the answer has come: add it to what is shown (the RPG page shows it its own way)."""
        self.view.insert("end", words)

    def news(self, kind, more):
        """Other news from a helper thread (the RPG page has its own)."""

    def stop(self):
        if self.answer is not None:
            self.stopped.set()
            self.finish("(You stopped this answer.)")

    def finish(self, note="", trouble=False):
        """Keep the answer, and show it again with its code blocks."""
        content, self.answer = self.answer, None
        self.round += 1                          # whatever still comes in belongs to the past
        if content.strip():
            self.chat["messages"].append({"role": "assistant", "content": content, "model": self.writing_model, **({"note": note} if note else {})})
            self.answered(self.chat["messages"][-1])
            save_chat(self.folder, self.chat)
        self.send_button.configure(text="Send")
        self.show_chat()
        if trouble or (note and not content.strip()):
            self.say(note, "bad" if trouble else "dim")
        else:
            self.show_ability()

    def closed(self, event):
        """The window is closing: no more looking for news, and the AI may stop writing."""
        if event.widget is self.frame:
            self.frame.after_cancel(self.timer)
            if self.stopped:
                self.stopped.set()

    def tick(self):
        try:
            words = ""
            while True:
                try:
                    number, kind, more = self.inbox.get_nowait()
                except queue.Empty:
                    break
                if kind == "models":
                    self.abilities = more
                    self.model["values"] = list(more)
                    if self.model.get() not in more:
                        main = self.settings()[2]
                        self.model.set(main if main in more else next(iter(more), ""))
                    self.previous = self.model.get()
                    self.show_ability()
                    if self.visible:
                        self.auto_load()
                elif kind == "memory":
                    self.loaded = more
                    self.show_memory()
                elif kind in ("loaded", "unloaded", "not loaded"):
                    self.loading = None
                    if kind == "not loaded":
                        self.say(f"Couldn't load {more}", "bad")
                    self.look_at_memory()
                elif kind == "request":
                    self.request_written(more)
                elif kind == "no request":
                    self.request_written(("", ""), more)
                elif kind == "no models":
                    self.say("Ollama doesn't answer. Start it, then press Send to look again.", "bad")
                elif kind == "pasted":
                    self.attached += more[0]
                    self.show_chips()
                    if more[1]:
                        messagebox.showinfo("Paste", "\n\n".join(more[1]))
                elif number is None:
                    self.news(kind, more)
                elif number == self.round and self.answer is not None:
                    if kind == "words":
                        self.answer += more
                        words += more
                    else:
                        words = ""
                        self.finish(more, kind == "error")
            if words and self.answer is not None:
                at_end = self.view.yview()[1] > 0.98
                self.view.configure(state="normal")
                self.show_writing(words)
                self.view.configure(state="disabled")
                if at_end:
                    self.view.see("end")
                self.say("Writing…")
            if time.monotonic() > self.next_look:            # what is in memory, every few seconds
                self.next_look = time.monotonic() + (3 if self.visible else 15)
                self.look_at_memory()
        finally:
            self.timer = self.frame.after(80, self.tick)


class MemoryWindow:
    """Every AI in memory, how much each really uses, and an Unload button for each (the main window's Memory… button)."""
    def __init__(self, page):
        self.page, c = page, page.c
        w = self.window = tk.Toplevel(page.frame, bg=c["bg"], padx=16, pady=14)
        w.title("AIs in memory")
        w.transient(page.frame.winfo_toplevel())
        tk.Label(w, text="The AIs in memory now. Unloading one frees its memory; it loads again by itself the next time it is needed.",
                 bg=c["bg"], fg=c["dim"], wraplength=520, justify="left", anchor="w").pack(fill="x", pady=(0, 10))
        self.rows = tk.Frame(w, bg=c["bg"])
        self.rows.pack(fill="x")
        bottom = tk.Frame(w, bg=c["bg"])
        bottom.pack(fill="x", pady=(12, 0))
        self.total = tk.Label(bottom, bg=c["bg"], fg=c["text"], anchor="w")
        self.total.pack(side="left")
        ttk.Button(bottom, text="Close", command=w.destroy).pack(side="right")
        self.all_button = ttk.Button(bottom, text="Unload all", command=self.unload_all)
        self.all_button.pack(side="right", padx=8)
        self.inbox, self.shown, self.busy, self.last = queue.Queue(), None, set(), {}
        self.look()
        self.timer = w.after(100, self.tick)
        w.bind("<Destroy>", lambda e: e.widget is w and w.after_cancel(self.timer))

    def look(self):
        url, inbox = self.page.settings()[0], self.inbox

        def work():
            try:
                inbox.put(("memory", memory_use(url)))
            except (OSError, ValueError) as e:
                inbox.put(("trouble", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def building_with(self, name):
        return bool(self.page.busy_jobs()) and name in self.page.busy_models()

    def show(self, found):
        c = self.page.c
        if found == self.shown:
            return
        self.shown = found
        for old in self.rows.winfo_children():
            old.destroy()
        if not found:
            tk.Label(self.rows, text="No AI is in memory.", bg=c["bg"], fg=c["dim"]).pack(anchor="w")
        for name, size in sorted(found.items(), key=lambda one: -one[1]):
            row = tk.Frame(self.rows, bg=c["bg"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=name, bg=c["bg"], fg=c["text"], anchor="w", width=46).pack(side="left")
            tk.Label(row, text=f"{size:.1f} GB", bg=c["bg"], fg=c["text"], width=8, anchor="e").pack(side="left", padx=8)
            if name in self.busy:
                tk.Label(row, text="Unloading…", bg=c["bg"], fg=c["dim"]).pack(side="left")
            elif self.building_with(name):
                tk.Label(row, text="A game is being built with it", bg=c["bg"], fg=c["dim"]).pack(side="left")
            else:
                ttk.Button(row, text="Unload", command=lambda n=name: self.unload(n)).pack(side="left")
        self.total.configure(text=f"In all: {sum(found.values()):.1f} GB")
        self.all_button.configure(state="normal" if any(not self.building_with(n) for n in found) else "disabled")

    def unload(self, name):
        self.busy.add(name)
        self.shown = None
        self.show(self.last)
        url, inbox = self.page.settings()[0], self.inbox

        def work():
            try:
                unload(url, name)
            except (OSError, ValueError):
                pass
            inbox.put(("unloaded", name))
        threading.Thread(target=work, daemon=True).start()

    def unload_all(self):
        for name in list(self.last):
            if not self.building_with(name) and name not in self.busy:
                self.unload(name)

    def tick(self):
        try:
            while True:
                kind, more = self.inbox.get_nowait()
                if kind == "memory":
                    self.last = more
                    self.show(more)
                elif kind == "trouble":
                    self.last = {}
                    self.total.configure(text=f"Ollama doesn't answer ({more}).")
                else:
                    self.busy.discard(more)
                    self.page.look_at_memory()
                    self.look()
        except queue.Empty:
            pass
        self.ticks = getattr(self, "ticks", 0) + 1
        if self.ticks % 30 == 0:                       # every 3 seconds
            self.look()
        self.timer = self.window.after(100, self.tick)
