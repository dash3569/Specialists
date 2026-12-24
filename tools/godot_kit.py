"""Everything Specialists needs for games made with Godot 4.

The AI models only write the game's scripts (.gd files). This file writes the rest of the Godot project
(project.godot, main.tscn, the sound helper), reads the scripts for mistakes, and runs the game for a test.

The test run on Windows: the game's window opens on a hidden desktop, so it never covers the owner's windows
or takes the keyboard. The game can't start other programs or touch the clipboard, can use 3 GB of memory at
most, and its saved files go to a scratch folder. Before anything runs, the scripts are read and refused if
they use a part of Godot that a game has no need for (other programs, the network, files elsewhere on the
computer). Like the tkinter tester's guard, that is meant for code the owner's own AI models write, not for
code written to break out on purpose.
"""
import os
import re
import shutil
import tempfile
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent / "godot"
WIDTH, HEIGHT = 960, 640
OWN_FILES = ("sounds.gd",)          # scripts Specialists provides: never the model's to write
INSTALL = "winget install --id GodotEngine.GodotEngine --exact"


class GodotMissing(Exception):
    pass


def find_godot(setting=""):
    """The Godot 4 program: from settings.txt (godot_path), or wherever it is normally installed."""
    if os.name != "nt":                   # say so before the AI has worked for an hour
        raise GodotMissing("Godot games can only be built and tested on Windows for now.")
    if setting:
        if Path(setting).is_file():
            return Path(setting)
        raise GodotMissing(f"settings.txt says godot_path: {setting}, but there is no such file.")
    places = [HERE, Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
              Path(os.environ.get("PROGRAMFILES", "")) / "WinGet" / "Packages"]
    found = []
    for place in places:
        if place.is_dir():
            found += [p for pattern in ("Godot_v4*.exe", "GodotEngine.GodotEngine_*/Godot_v4*.exe")
                      for p in place.glob(pattern) if "console" not in p.name]
    if found:
        return max(found, key=lambda p: [int(n) for n in re.findall(r"\d+", p.name)])
    on_path = shutil.which("godot")
    if on_path:
        return Path(on_path)
    raise GodotMissing("Godot isn't installed. Install it by typing this in a terminal, then try again:\n  " + INSTALL)


# ---------- the project files ----------

KEYS = {"left": 4194319, "up": 4194320, "right": 4194321, "down": 4194322, "escape": 4194305, "enter": 4194309,
        "space": 32}
ACTIONS = {"move_left": ["left", "A"], "move_right": ["right", "D"], "move_up": ["up", "W"],
           "move_down": ["down", "S"], "jump": ["space", "up", "W"], "fire": ["space", "mouse"],
           "restart": ["R", "enter"], "pause": ["P", "escape"], "mute": ["M"]}


def project_text(name, extra_autoload=""):
    def event(key):
        if key == "mouse":
            return 'Object(InputEventMouseButton,"device":-1,"button_index":1)'
        return f'Object(InputEventKey,"device":-1,"physical_keycode":{KEYS.get(key) or ord(key)})'
    actions = "\n".join(f'{action}={{\n"deadzone": 0.2,\n"events": [{", ".join(event(k) for k in keys)}]\n}}'
                        for action, keys in ACTIONS.items())
    title = re.sub(r'["\\\n]', "", name)
    return f"""; Written by Specialists. It is made again at every test, so changes here are lost.
config_version=5

[application]

config/name="{title}"
run/main_scene="res://main.tscn"
run/flush_stdout_on_print=true

[autoload]

Sounds="*res://sounds.gd"
{extra_autoload}
[display]

window/size/viewport_width={WIDTH}
window/size/viewport_height={HEIGHT}
window/stretch/mode="canvas_items"

[input]

{actions}

[rendering]

renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
"""


def scene_text(script, root):
    return (f'[gd_scene load_steps=2 format=3]\n\n[ext_resource type="Script" path="res://{script}" id="1"]\n\n'
            f'[node name="Main" type="{root}"]\nscript = ExtResource("1")\n')


def write_project(folder, name, sounds=None, extra_autoload=""):
    """Write (or refresh) everything in the game's folder that the models don't write."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    main = folder / "main.gd"
    extends = re.search(r"^\s*extends\s+([A-Z]\w*)", main.read_text(encoding="utf-8") if main.exists() else "", re.M)
    (folder / "project.godot").write_text(project_text(name, extra_autoload), encoding="utf-8")
    (folder / "main.tscn").write_text(scene_text("main.gd", extends.group(1) if extends else "Node2D"), encoding="utf-8")
    shutil.copy(HERE / "sounds.gd", folder / "sounds.gd")
    if sounds and Path(sounds).is_dir():
        (folder / "sounds").mkdir(exist_ok=True)
        for wav in Path(sounds).glob("*.wav"):
            shutil.copy(wav, folder / "sounds" / wav.name)


# ---------- reading the scripts without running them ----------

def tabs(text):
    """Indent with tabs, as Godot does: models often send 4 spaces, and a file that mixes them won't load."""
    def fix(match):
        lead = match.group(0).replace("    ", "\t")
        return lead.replace(" ", "") if "\t" in lead else lead
    return re.sub(r"^[ \t]+(?=\S)", fix, text, flags=re.M)


def without_text(source):
    """The code with comments blanked and strings emptied, and the strings by line: [(line, string)]."""
    out, strings, i, line = [], [], 0, 1
    while i < len(source):
        c = source[i]
        if c == "#":
            while i < len(source) and source[i] != "\n":
                i += 1
            continue
        if c in "\"'":
            quote = c * 3 if source.startswith(c * 3, i) else c
            start, i = line, i + len(quote)
            text = []
            while i < len(source) and not source.startswith(quote, i):
                if source[i] == "\\":
                    text.append(source[i:i + 2])
                    i += 2
                    continue
                if source[i] == "\n":
                    if len(quote) == 1:
                        break               # not closed: Godot will report it
                    line += 1
                    out.append("\n")
                text.append(source[i])
                i += 1
            strings.append((start, "".join(text)))
            out.append('""')
            i += len(quote)
            continue
        line += c == "\n"
        out.append(c)
        i += 1
    return "".join(out), strings


OS_ALLOWED = {"get_name", "has_feature", "is_debug_build", "get_keycode_string", "low_processor_usage_mode"}
FORBIDDEN = {
    "using the network": r"HTTPRequest|HTTPClient|TCPServer|UDPServer|StreamPeer\w*|PacketPeer\w*|WebSocket\w*|ENet\w*|WebRTC\w*"
                         r"|MultiplayerPeer\w*|IP|UPNP\w*|JavaScriptBridge|JavaClassWrapper",
    "loading or making program code while running": r"GDExtension\w*|Expression|ClassDB|GDScript|GDScriptNativeClass|CSharpScript"
                         r"|source_code|load_resource_pack|set_script|str_to_var|bytes_to_var_with_objects|EngineDebugger",
    "reaching files outside the game": r"DirAccess|ResourceSaver|globalize_path|ZIPPacker|ZIPReader|PCKPacker",
    "using the clipboard": r"clipboard_\w+",
    "reaching hidden parts of Godot": r"get_singleton|EditorInterface|EditorScript|EditorPlugin|NativeMenu",
}
OLD_GODOT = [     # Godot 3 ways that models often write: (what it looks like, what to write in Godot 4)
    (r"^\s*(?<!@)onready\s+var\b", "`onready var` is Godot 3. Write `@onready var`."),
    (r"^\s*(?<!@)export\s*(\(.*?\))?\s*var\b", "`export var` is Godot 3. Write `@export var`."),
    (r"\byield\s*\(", "`yield` is Godot 3. Write `await get_tree().create_timer(1.0).timeout` or use a counter in _process."),
    (r"\bKinematicBody2D\b", "`KinematicBody2D` is Godot 3. Use `CharacterBody2D`."),
    (r"\bPool(Vector2|Color|String|Int|Real|Byte)Array\b", "`Pool...Array` is Godot 3. Use `Packed...Array`, for example PackedVector2Array."),
    (r"\.instance\s*\(\s*\)", "`.instance()` is Godot 3. Use `.instantiate()` for a scene or `.new()` for a script."),
    (r"\brand_range\s*\(", "`rand_range` is Godot 3. Use `randf_range` or `randi_range`."),
    (r"\bdeg2rad\s*\(|\brad2deg\s*\(", "Godot 4 calls these `deg_to_rad` and `rad_to_deg`."),
    (r"\bmove_and_slide\s*\(\s*[^)\s]", "In Godot 4 `move_and_slide()` takes no arguments: set `velocity` first."),
    (r"\bconnect\s*\(\s*\"\"\s*,\s*self\s*,", "This `connect` is Godot 3. Write `thing.signal_name.connect(function_name)`."),
    (r"\bBUTTON_(LEFT|RIGHT)\b(?<!MOUSE_BUTTON_LEFT)(?<!MOUSE_BUTTON_RIGHT)", "Use `MOUSE_BUTTON_LEFT` or `MOUSE_BUTTON_RIGHT`."),
]

PYTHON = [        # Python that slips into GDScript, with what to write
    (r"^\s*def\s+\w+", "`def` is Python. Write `func`."),
    (r"\b(True|False|None)\b", "Python's `True`, `False` and `None` are `true`, `false` and `null` here."),
    (r"\bf\"\"", "f-strings are Python. Write `\"Score: %d\" % score`, or `\"%d of %d\" % [a, b]` for more than one."),
    (r"^\s*(import\s+\w|from\s+\w+\s+import\b)", "`import` is Python. Use `const Enemy = preload(\"res://enemy.gd\")` for the game's own files; nothing else is needed."),
    (r"(?<![\w.])random\.\w+\s*\(", "Python's `random` doesn't exist. Use `randf_range(a, b)`, `randi_range(a, b)` or `list.pick_random()`."),
    (r"(?<![\w.])math\.\w+", "Python's `math` doesn't exist. Write `sin()`, `cos()`, `sqrt()`, `floor()` and `PI` directly."),
    (r"^\s*(try\s*:|except\b|raise\b|with\s.+\sas\s)", "`try`, `except`, `raise` and `with` don't exist here. Check first with `if` instead."),
    (r"\blambda\b", "`lambda` is Python. Write `func(x): return x * 2`."),
    (r"[\[(][^\[\]]*\S\s+for\s+\w+\s+in\s", "List comprehensions are Python. Use a `for` loop with `append()`, or `list.filter(func(x): return ...)`."),
    (r"\w\s*(\+\+|--)\s*$", "`++` and `--` don't exist. Write `x += 1` or `x -= 1`."),
    (r"//", "`//` doesn't exist. Whole numbers already divide to a whole number; otherwise use `floor(a / b)`. Comments start with `#`."),
]


def read_check(files):
    """Mistakes and forbidden things found by reading: ["main.gd line 3: ..."]. files: {name: source}."""
    problems = []
    if "main.gd" not in files:
        return ["main.gd is missing: it is the script that starts the game."]
    for name, source in files.items():
        code, strings = without_text(source)

        def say(line, words):
            problems.append(f"{name} line {line}: {words}")
        for n, text in enumerate(code.split("\n"), 1):
            for m in re.finditer(r"(?<![\w.])OS\b(?:\s*\.\s*(\w+))?", text):
                if m.group(1) not in OS_ALLOWED:
                    say(n, f"`{m.group(0)}` is not allowed: a game must not run programs or reach into the computer. Use `Time` for "
                           "the time and `user://` files for saving.")
            for what, names in FORBIDDEN.items():
                for m in re.finditer(rf"(?<!\w)({names})(?!\w)", text):
                    say(n, f"`{m.group(1)}` is not allowed ({what}). Do this without it.")
            if re.match(r"\s*@tool\b", text):
                say(n, "`@tool` is not allowed in a game script. Remove it.")
            if re.match(r"\s*class_name\b", text):
                say(n, "`class_name` doesn't work here. Remove the line; other files use this one with "
                       f"`const Name = preload(\"res://{name}\")`.")
            for pattern, words in OLD_GODOT + PYTHON:
                if re.search(pattern, text):
                    say(n, words)
        for n, text in strings:
            if re.match(r"[A-Za-z]:[\\/]|\\\\|file:|uid:", text) or re.search(r"\.\.[\\/]", text) and "://" in text \
                    or re.match(r"/(home|etc|usr|tmp|var|mnt)\b", text):
                say(n, f"the path \"{text[:60]}\" is not allowed: a game only uses res:// and user:// files.")
            m = re.fullmatch(r"res://([\w./-]+\.\w+)", text)
            if m and m.group(1) not in files and m.group(1) not in OWN_FILES + ("main.tscn",) \
                    and not m.group(1).startswith("sounds/"):
                kind = m.group(1).rsplit(".", 1)[1]
                say(n, f"there is no file {text}. " + (f"The game's scripts are: {', '.join(files)}." if kind == "gd" else
                       "The game has no picture, font or scene files: draw things in _draw() and make nodes in code."))
    return problems


def outline(name, source):
    """A short map of one script: what it extends, its signals, settings and functions."""
    lines = [f"{name} ({len(source.splitlines())} lines)"]
    for line in source.splitlines():
        if re.match(r"(extends|signal|const|enum|@export|@onready|static var|var|func|static func|class)\b", line):
            lines.append("  " + line.split("  #")[0].rstrip()[:110])
        elif re.match(r"\t(static func|func)\b", line):
            lines.append("      " + line.strip()[:110])
    return "\n".join(lines)


# ---------- starting Godot, shut in ----------

def run_shut_in(command, folder, env, timeout, hidden=True):
    """Start a program on a hidden desktop, unable to start others. Returns (exit code or None if stopped)."""
    import ctypes
    from ctypes import wintypes as w
    import subprocess
    kernel, user = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32", use_last_error=True)

    class Startup(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR), ("x", w.DWORD), ("y", w.DWORD),
                    ("xs", w.DWORD), ("ys", w.DWORD), ("xc", w.DWORD), ("yc", w.DWORD), ("fill", w.DWORD), ("flags", w.DWORD),
                    ("show", w.WORD), ("cb2", w.WORD), ("res2", ctypes.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]

    class Process(ctypes.Structure):
        _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]

    class Limits(ctypes.Structure):       # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", w.DWORD), ("min_set", ctypes.c_size_t),
                    ("max_set", ctypes.c_size_t), ("active", w.DWORD), ("affinity", ctypes.c_size_t), ("priority", w.DWORD),
                    ("scheduling", w.DWORD), ("io", ctypes.c_uint64 * 6), ("process_memory", ctypes.c_size_t),
                    ("job_memory", ctypes.c_size_t), ("peak1", ctypes.c_size_t), ("peak2", ctypes.c_size_t)]

    kernel.CreateJobObjectW.restype = w.HANDLE
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    kernel.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    kernel.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
    kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
    kernel.ResumeThread.argtypes = [w.HANDLE]
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL, w.DWORD, ctypes.c_void_p,
                                      w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]
    user.CreateDesktopW.restype = w.HANDLE
    user.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
    user.CloseDesktop.argtypes = [w.HANDLE]

    def must(ok, what):
        if not ok:
            raise OSError(f"The tester couldn't {what} (Windows error {ctypes.get_last_error()}).")
        return ok

    desktop = job = None
    p = Process()
    try:
        startup = Startup()
        startup.cb = ctypes.sizeof(startup)
        if hidden:
            name = f"SpecialistsGodot{uuid.uuid4().hex}"
            desktop = must(user.CreateDesktopW(name, None, None, 0, 0x10000000, None), "make a hidden desktop")
            startup.desktop = f"winsta0\\{name}"
        job = must(kernel.CreateJobObjectW(None, None), "make a shut-in job")
        limits = Limits()
        limits.flags = 0x2000 | 0x8 | 0x200 | 0x400      # end with us; 1 program only; memory limit; no crash dialogs
        limits.active, limits.job_memory = 1, 3 * 1024 ** 3
        must(kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)), "set the limits")
        no_reach = w.DWORD(0x2 | 0x4 | 0x8 | 0x10 | 0x80)   # clipboard (read, write), system settings, display settings, log off
        must(kernel.SetInformationJobObject(job, 4, ctypes.byref(no_reach), 4), "set the window limits")
        block = ctypes.create_unicode_buffer("\0".join(f"{k}={v}" for k, v in sorted(env.items(), key=lambda kv: kv[0].upper())) + "\0\0")
        line = ctypes.create_unicode_buffer(subprocess.list2cmdline([str(c) for c in command]))
        flags = 0x4 | 0x400 | 0x08000000                 # suspended until it is shut in; unicode env; no console
        must(kernel.CreateProcessW(None, line, None, None, False, flags, block, str(folder), ctypes.byref(startup), ctypes.byref(p)),
             "start Godot")
        if not kernel.AssignProcessToJobObject(job, p.process):
            kernel.TerminateProcess(p.process, 1)
            must(False, "shut Godot in")
        kernel.ResumeThread(p.thread)
        until = time.monotonic() + timeout
        while kernel.WaitForSingleObject(p.process, 200):    # short waits, so Ctrl+C and Stop still work
            if time.monotonic() > until:
                kernel.TerminateJobObject(job, 1)
                kernel.WaitForSingleObject(p.process, 5000)
                return None
        code = w.DWORD()
        kernel.GetExitCodeProcess(p.process, ctypes.byref(code))
        return code.value
    finally:
        for handle in (p.thread, p.process, job):
            if handle:
                kernel.CloseHandle(handle)
        if desktop:
            user.CloseDesktop(desktop)


def run_godot(godot, work, home, arguments, timeout, hidden=True):
    """Run Godot on the project in work. Returns (exit code or None if it had to be stopped, everything it printed)."""
    keep = ("SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "COMMONPROGRAMFILES",
            "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "OS")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    system = os.environ.get("SYSTEMROOT", r"C:\Windows")
    env.update({"PATH": rf"{system}\System32;{system}", "USERPROFILE": str(home), "HOME": str(home),
                "APPDATA": str(home / "Roaming"), "LOCALAPPDATA": str(home / "Local"), "TEMP": str(home / "Temp"),
                "TMP": str(home / "Temp")})
    for folder in ("Roaming", "Local", "Temp"):
        (home / folder).mkdir(parents=True, exist_ok=True)
    log = home / "godot.log"
    log.unlink(missing_ok=True)
    code = run_shut_in([godot, "--path", work, "--log-file", log, "--audio-driver", "Dummy", *arguments], work, env, timeout, hidden)
    return code, log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""


# ---------- what Godot reported ----------

def errors_in(log, files):
    """The mistakes Godot reported in the game's own scripts, each once: [{"file", "line", "what", "times"}]."""
    found = {}
    blocks = re.split(r"^(?=(?:USER )?(?:SCRIPT )?ERROR:|HARNESS:|CHECK:|WARNING:|USER WARNING:)", log, flags=re.M)
    for block in blocks:
        head = re.match(r"(?:USER )?(?:SCRIPT )?ERROR:\s*(.+)", block)
        if not head:
            continue
        spots = [(f, int(n)) for f, n in re.findall(r"res://([\w./-]+\.gd):(\d+)", block) if f in files]
        if not spots:
            continue                        # Godot's own chatter, or a repeat like "Failed to load script"
        what = head.group(1).strip()
        if what.startswith("Failed to load script"):
            continue
        key = (*spots[0], what)
        found.setdefault(key, {"file": spots[0][0], "line": spots[0][1], "what": what, "times": 0})["times"] += 1
    return list(found.values())


HINTS = [
    (r"Cannot infer the type", "Use `=` instead of `:=` here, or write the type: `var speed: float = ...`."),
    (r"not found in base|Nonexistent function", "The object has no such function or variable: check its spelling and that the script or node type has it."),
    (r"previously freed", "The object was already removed. Check `is_instance_valid(thing)` first, and take it out of your lists when you free it."),
    (r"on a (base object of type 'Nil'|null)", "The variable is still null here: set it before it is used."),
    (r"Mixed use of tabs and spaces|Unindent|Expected indented block", "Indent with tabs only."),
    (r"already exists in parent class|has the same name as|redefined|same signature|signature doesn't match",
     "Every node already has something with this name. Choose another name for yours."),
    (r"while iterating|size changed|Out of bounds", "Don't change a list while going through it: use `for x in list.duplicate():`."),
    (r"InputMap action", "Only these actions exist: " + ", ".join(ACTIONS) + ", and Godot's own ui_left, ui_right, ui_up, ui_down, ui_accept."),
]


def describe(errors, files):
    """The errors as the fixer sees them: where, what, the line of code itself, and a hint."""
    lines = []
    for e in errors[:8]:
        source = files.get(e["file"], "").splitlines()
        code = source[e["line"] - 1].strip() if 0 < e["line"] <= len(source) else ""
        text = f"- {e['file']} line {e['line']}: {e['what']}" + (f" (happened {e['times']} times)" if e["times"] > 1 else "")
        if code:
            text += f"\n    the line: {code[:160]}"
        hint = next((h for p, h in HINTS if re.search(p, e["what"])), "")
        lines.append(text + (f"\n    hint: {hint}" if hint else ""))
    if len(errors) > 8:
        lines.append(f"({len(errors) - 8} more mistakes, not shown.)")
    return "\n".join(lines)


# ---------- the test ----------

def check(files, godot, work, home):
    """Read the scripts, then let Godot load each one without playing. None when all is well."""
    def failed(problems, count):
        return {"passed": False, "kind": "codecheck", "output": problems,
                "reason": f"Reading the scripts found {count} mistake(s) that stop the game from working."}
    problems = read_check(files)
    if problems:
        return failed("\n".join(f"- {p}" for p in problems), len(problems))       # not run at all
    shutil.copy(HERE / "check.gd", work / "specialists_check.gd")
    (work / "specialists_check.tscn").write_text(scene_text("specialists_check.gd", "Node"), encoding="utf-8")
    code, log = run_godot(godot, work, home, ["--headless", "res://specialists_check.tscn"], 60)
    errors = errors_in(log, files)
    if errors:
        return failed(describe(errors, files), len(errors))
    if "CHECK: done" not in log:
        return failed(f"- Godot could not load the scripts (exit code {code}).\n{log[-1500:]}", 1)
    bad = re.findall(r"^CHECK: bad (.+)$", log, re.M)
    if bad:
        return failed("\n".join(f"- {b}: Godot can't load this script.\n{log[-1200:]}" for b in bad), len(bad))
    return None


def leak(log):
    """Things that pile up: the number of nodes keeps rising fast through the whole test."""
    counts = [int(n) for n in re.findall(r"^HARNESS: watch \d+s: (\d+) things in the game", log, re.M)]
    if len(counts) >= 4 and counts[-1] - counts[1] >= 300 and all(b >= a for a, b in zip(counts[1:], counts[2:])):
        return ("Things keep piling up: the number of nodes in the game went " + ", ".join(map(str, counts)) + ", second by second. "
                "Something is made again and again and never removed. Call queue_free() on things that are finished or off the screen, "
                "and make labels and backgrounds once in _ready(), not every frame.")
    return None


def judge(code, log, files, seconds):
    errors = errors_in(log, files)
    started = "HARNESS: started" in log
    watched = "\n".join(l for l in log.splitlines() if l.startswith("HARNESS: "))
    if errors:
        reason = f"{sum(e['times'] for e in errors)} error(s) happened while the game was running ({len(errors)} different)."
    elif code is None and not started:
        reason = (f"The game never got going within {seconds:.0f} seconds. It is probably stuck in a loop that never ends in _ready() or "
                  "_init(). Do repeated work in _process(delta), a little each frame.")
    elif code is None:
        reason = ("The game froze: it stopped responding while running. Look for a while loop that never ends, or a loop that adds to the "
                  "list it goes through.")
    elif not started:
        reason = f"Godot stopped before the game started (exit code {code})."
    elif code != 0:
        reason = f"The game crashed (exit code {code})."
    elif piled := leak(log):
        reason = piled
    elif "HARNESS: empty screen" in log:
        reason = ("Nothing can be seen: the whole window stayed one flat colour. Check that the things to draw are added with add_child(), "
                  "are inside the window, and are drawn in _draw().")
    else:
        note = " It closed its own window before the test ended." if "HARNESS: closed early" in log else ""
        return {"passed": True, "reason": f"Ran {seconds:.0f} seconds with simulated input, no errors.{note}", "output": watched}
    detail = describe(errors, files)
    if not detail and code not in (0, None):
        detail = log[-1500:]
    return {"passed": False, "reason": reason, "output": watched + ("\n" + detail if detail else ""),
            "report": f"The game was started in Godot and mouse and keyboard input was simulated for {seconds:.0f} seconds.\n"
                      f"Result: {reason}" + (f"\n\nMistakes:\n{detail}" if detail else "")}


def test_game(files, name, seconds, sounds=None, screenshot_to=None, godot_path="", hidden=True):
    """Check and run a game given as {file name: source}. Returns {passed, reason, output}."""
    godot = find_godot(godot_path)
    if os.name != "nt":
        raise GodotMissing("Godot games can only be tested on Windows for now.")
    with tempfile.TemporaryDirectory(prefix="specialists_godot_", ignore_cleanup_errors=True) as tmp:
        work, home = Path(tmp) / "game", Path(tmp) / "home"
        work.mkdir()
        for file, source in files.items():
            (work / file).write_text(source, encoding="utf-8")
        write_project(work, name, sounds)
        problem = check(files, godot, work, home)
        if problem:
            return problem
        shutil.copy(HERE / "tester.gd", work / "specialists_tester.gd")
        write_project(work, name, sounds, 'SpecialistsTester="*res://specialists_tester.gd"\n')
        code, log = run_godot(godot, work, home, ["--disable-vsync", "--max-fps", "60", "--", str(seconds)], seconds + 25, hidden)
        shot = work / "screenshot.png"
        if screenshot_to and shot.exists():
            shutil.copy(shot, screenshot_to)
        return judge(code, log, files, seconds)
