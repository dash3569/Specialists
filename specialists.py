#!/usr/bin/env python3
"""Specialists: build a program with a local Ollama model, one specialist at a time.

Each specialist is a text file of instructions in the specialists folder. A recipe
says which specialist does which job. The same model plays every part, so only
one model is ever loaded. Every step's work is saved as plain files in the job's
folder, so you can read or edit anything between steps.

    python3 specialists.py new NAME REQUEST [--recipe NAME] [--pause after_plan|every_step|none]
    python3 specialists.py continue NAME
    python3 specialists.py status [NAME]
    python3 specialists.py test NAME            (run the job's current program again)
    python3 specialists.py fix NAME PROBLEMS    (problems you found while playing: text or a file)
    python3 specialists.py accept-lessons NAME  (add the job's lessons to the recipe's rules)

REQUEST is a text file, or the request itself in quotes.
"""
import argparse
import ast
import datetime
import http.client
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path(__file__).resolve().parent
SPECIALISTS = HOME / "specialists"
RECIPES = HOME / "recipes"
RULES = HOME / "rules"
HARNESS = HOME / "tools" / "harness.py"
SOUNDKIT = HOME / "tools" / "soundkit.py"
sys.path.insert(0, str(HOME / "tools"))
import codecheck  # noqa: E402  (reads code without running it)
import soundkit   # noqa: E402  (to check the artist's sound list and make preview files)
import godot_kit  # noqa: E402  (for games made with Godot: its project files, checks and test runs)
import online_helper  # noqa: E402  (asks Claude Code when the local AI is stuck)
PAUSES = ("after_plan", "every_step", "none")
SETTINGS_FILE = HOME / "settings.txt"


class Stop(Exception):
    """Something the user has to sort out: printed as a message, not a traceback."""


class Unusable(Stop):
    """The AI answered twice without usable code."""


# ---------- settings, specialists and recipes ----------

def read_pairs(path):
    """Read 'key: value' lines, ignoring blank lines and # comments."""
    pairs = {}
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and ":" in line:
            key, value = line.split(":", 1)
            pairs[key.strip().lower()] = value.strip()
    return pairs


def load_settings(path):
    s = read_pairs(path)
    return {"model": s.get("model", "qwen4:35b-a3b"),
            "url": s.get("ollama_url", "http://127.0.0.1:11434").rstrip("/"),
            "context": int(s.get("context_size", "32768")),
            "threads": int(s["cpu_threads"]) if s.get("cpu_threads", "").isdigit() else 0,       # 0: Ollama decides
            "models": {key[len("model_"):]: value for key, value in s.items() if key.startswith("model_") and value},
            "godot": s.get("godot_path", ""),          # only needed if Godot is somewhere unusual
            "think_level": s.get("think_level", "low").lower(),
            "online": s.get("online_helper", "off").lower(),          # claude: ask Claude Code when stuck (Godot games)
            "online_model": s.get("online_model", "sonnet"),
            "check_lessons": s.get("check_lessons", "no").lower() in ("yes", "true", "on"),   # by an online AI, before they can be added
            "online_per_stage": int(s.get("online_tries_per_stage", "2")),
            "online_per_game": int(s.get("online_tries_per_game", "10"))}


# Models that always think before answering and take a level instead of on/off.
LEVEL_THINKERS = ("gpt-oss",)
THINK_ROOM = 4000    # extra answer tokens for those models' thinking, so the answer itself isn't cut off


def load_specialist(name):
    path = SPECIALISTS / f"{name}.md"
    if not path.exists():
        raise Stop(f"No specialist called '{name}' (expected {path}).")
    text = path.read_text()
    header = {}
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if match:
        for line in match.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                header[key.strip().lower()] = value.strip()
        text = text[match.end():]
    return {"file": name,
            "name": header.get("name", name.replace("_", " ").title()),
            "model": header.get("model") or None,
            "like": header.get("same_model_as") or None,     # use the AI chosen for this specialist, unless it has its own
            "temperature": float(header.get("temperature", "0.3")),
            "think": header.get("think", "no").lower() in ("yes", "true", "on"),
            "max_output": int(header.get("max_output", "8000")),
            "instructions": text.strip()}


def load_recipe(name):
    path = RECIPES / f"{name}.txt"
    if not path.exists():
        raise Stop(f"No recipe called '{name}' (expected {path}).")
    r = read_pairs(path)
    recipe = {"name": name,
              "output_file": r.get("output_file", "program.py"),
              "run_seconds": float(r.get("run_seconds", "10")),
              "max_fixes": int(r.get("max_fixes_per_stage", "3")),
              "max_review_rounds": int(r.get("max_review_rounds", "2")),
              "pause": r.get("pause", "after_plan"),
              "rules": r.get("rules", ""),
              "artist": r.get("artist", ""),
              "sound_kit": r.get("sound_kit", "no").lower() in ("yes", "true", "on"),
              "stage_lessons": r.get("lessons_after_each_stage", "no").lower() in ("yes", "true", "on"),
              "layout": r.get("layout", "single").lower()}
    if recipe["layout"] not in ("single", "multi", "story", "godot"):
        raise Stop(f"Recipe {name}: layout must be single, multi, story or godot.")
    for job in ("planner", "builder", "fixer", "reviewer", "lesson_writer", "story_planner", "story_checker", "quest_writer"):
        recipe[job] = r.get(job, job)
    if recipe["pause"] not in PAUSES:
        raise Stop(f"Recipe {name}: pause must be one of {', '.join(PAUSES)}.")
    return recipe


def rules_text(recipe):
    if not recipe["rules"]:
        return ""
    path = RULES / f"{recipe['rules']}.md"
    return path.read_text().strip() if path.exists() else ""


# ---------- talking to the model ----------

_capabilities = {}


def model_capabilities(settings, model):
    if model not in _capabilities:
        try:
            data = post(settings["url"] + "/api/show", {"model": model}, timeout=30)
            _capabilities[model] = set(json.loads(data.read()).get("capabilities") or [])
        except urllib.error.HTTPError as e:
            raise Stop(f"Ollama doesn't have the model '{model}' ({e.code}). Check settings.txt.")
    return _capabilities[model]


def post(url, payload, timeout):
    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.URLError as e:
        if isinstance(e, urllib.error.HTTPError):
            raise
        raise Stop(f"Can't reach Ollama at {url} ({e.reason}). Is it running?")


def ask(settings, spec, system, user, label):
    """Send one request to the model, showing progress. Returns (answer, stats)."""
    chosen = settings.get("models", {})
    model = chosen.get(spec["file"]) or spec["model"] or chosen.get(spec.get("like")) or settings["model"]
    payload = {"model": model, "stream": True, "keep_alive": "20m",
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": user}],
               "options": {"num_ctx": settings["context"], "temperature": spec["temperature"],
                           "num_predict": spec["max_output"]}}
    if settings.get("threads"):
        payload["options"]["num_thread"] = settings["threads"]
    if "thinking" in model_capabilities(settings, model):
        if model.startswith(LEVEL_THINKERS):
            payload["think"] = "medium" if spec["think"] else settings.get("think_level", "low")
            payload["options"]["num_predict"] = spec["max_output"] + THINK_ROOM
        else:
            payload["think"] = spec["think"]
    prompt_tokens = (len(system) + len(user)) // 3
    if prompt_tokens + spec["max_output"] > settings["context"]:
        print(f"  Warning: this request (~{prompt_tokens:,} tokens) plus the answer may not fit "
              f"in the model's {settings['context']:,}-token memory.")
    for last_try in (False, True):
        fresh_start(settings)
        try:
            return receive(settings, payload, label)
        except LOST as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise
            why = f"The AI stopped in the middle of its answer ({type(e).__name__}), most likely out of memory."
            if last_try or not ollama_back(settings):
                raise Stop(f"{why}\nThe finished steps are saved: press Continue to try this one again.")
            print(f"\n  {why} Trying this step once more.", flush=True)


# What a request ends with when Ollama is shut down while it works
LOST = (ConnectionError, http.client.HTTPException, urllib.error.HTTPError, TimeoutError,
        json.JSONDecodeError)            # the last line arrived half written


def ollama_back(settings, seconds=120):
    """Wait for Ollama to start again after it was shut down. True when it answers."""
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        time.sleep(2)
        try:
            urllib.request.urlopen(settings["url"] + "/api/ps", timeout=10).close()
            return True
        except Exception:
            pass
    return False


def fresh_start(settings, seconds=60):
    """Empty the AI's memory before a step. Ollama keeps a copy of each finished request (about 1 GB each),
    and after a few steps they went over its memory limit, so it was shut down and the job stopped."""
    try:
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            with urllib.request.urlopen(settings["url"] + "/api/ps", timeout=10) as r:
                if not json.loads(r.read()).get("models"):
                    return
            unload_model(settings)
            time.sleep(1)
    except Exception:
        pass                     # the request itself reports an Ollama that doesn't answer


LIVE = "live.txt"                # in the job's folder: what is being written right now, for the window


def receive(settings, payload, label):
    """Send the request and collect the answer as it is written. Returns (answer, stats)."""
    live, live_at, head = settings.get("live"), 0.0, f"# {label}\n\n"
    started, last_shown, answer, thinking, final = time.monotonic(), 0.0, [], 0, {}
    tty = sys.stdout.isatty()
    with post(settings["url"] + "/api/chat", payload, timeout=1800) as response:
        for line in response:
            chunk = json.loads(line)
            if "error" in chunk:
                raise Stop(f"Ollama error: {chunk['error']}")
            message = chunk.get("message", {})
            answer.append(message.get("content", ""))
            thinking += bool(message.get("thinking"))
            now = time.monotonic()
            if live and answer and (chunk.get("done") or now - live_at > 1):
                live_at = now
                Path(live).write_text(head + "".join(answer) + "\n")
            if chunk.get("done"):
                final = chunk
            elif now - last_shown > (2 if tty else 60):
                last_shown = now
                words = len("".join(answer).split())
                note = f"{label}: {int(now - started)}s, {words:,} words written"
                note += f", thinking ({thinking:,} tokens)" if thinking and not words else ""
                print(("\r  " + note + "   ") if tty else ("  " + note), end="" if tty else "\n", flush=True)
    if not final:
        raise ConnectionError("the answer ended early")
    seconds = time.monotonic() - started
    stats = {"seconds": round(seconds), "prompt_tokens": final.get("prompt_eval_count", 0),
             "answer_tokens": final.get("eval_count", 0), "cut_off": final.get("done_reason") == "length"}
    rate = stats["answer_tokens"] / max(final.get("eval_duration", 1) / 1e9, 0.001)
    print(("\r" if tty else "") + f"  {label}: done in {fmt_time(seconds)} "
          f"({stats['answer_tokens']:,} tokens, {rate:.1f}/s)" + " " * 20)
    return "".join(answer).strip(), stats


# ---------- reading code out of answers ----------

EDIT_BLOCK = re.compile(r"<{5,9} ?SEARCH[^\n]*\n(.*?)\n?={5,9}[^\n]*\n(.*?)\n?>{5,9} ?REPLACE", re.S)
CODE_BLOCK = re.compile(r"```(?:python|py|gdscript|GDScript|gd)?[ \t]*\n(.*?)\n```", re.S)


def explanation(answer):
    """The text before the first code or edit block (the model's short explanation)."""
    cut = len(answer)
    for marker in ("```", "<<<<<<<", "### FILE:", "## FILE:"):
        if marker in answer:
            cut = min(cut, answer.index(marker))
    return " ".join(answer[:cut].split())[:400]


def apply_answer(answer, code):
    """Turn a builder or fixer answer into the new program. Raises ValueError if unusable."""
    edits = EDIT_BLOCK.findall(answer)
    if edits:
        if not code:
            raise ValueError("You sent SEARCH/REPLACE edit blocks, but there is no code yet.")
        for i, (old, new) in enumerate(edits, 1):
            code = apply_edit(code, old, new, i)
        return code
    blocks = CODE_BLOCK.findall(answer)
    if blocks:
        return max(blocks, key=len).rstrip() + "\n"
    stripped = answer.strip()
    if stripped.startswith(("import ", "from ", "#!", '"""', "#", "extends ")):
        return stripped + "\n"
    raise ValueError("Your answer contained no code: no ```python block and no SEARCH/REPLACE blocks.")


def apply_edit(code, old, new, number):
    if old and code.count(old) == 1:
        return code.replace(old, new, 1)
    # Forgive differences in trailing spaces and blank lines at the ends.
    lines = code.split("\n")
    want = [l.rstrip() for l in old.strip("\n").split("\n")]
    have = [l.rstrip() for l in lines]
    found = [i for i in range(len(have) - len(want) + 1) if have[i:i + len(want)] == want]
    if len(found) == 1:
        i = found[0]
        return "\n".join(lines[:i] + new.strip("\n").split("\n") + lines[i + len(want):])
    if not found:
        raise ValueError(f"Edit block {number}: its SEARCH text was not found in the current code.")
    raise ValueError(f"Edit block {number}: its SEARCH text matches {len(found)} places; it must match one.")


def parse_plan(plan):
    """Return the plan's stages as a list of {title, text}."""
    parts = re.split(r"^#{1,3}\s*Stage\s*(\d+)\s*[:.\-–]?\s*(.*)$", plan, flags=re.M | re.I)
    stages = []
    for i in range(1, len(parts) - 2, 3):
        body = re.split(r"^#{1,3}\s", parts[i + 2], maxsplit=1, flags=re.M)[0]
        stages.append({"title": parts[i + 1].strip() or f"Stage {parts[i]}", "text": body.strip()})
    return stages or [{"title": "Whole program", "text": "Build everything in the plan."}]


def plan_section(plan, name):
    """The text under a "## name" heading, up to the next heading. Lines inside ``` code blocks are never
    taken for headings (Python comments start with # too)."""
    found, inside_code, out = False, False, []
    for line in plan.splitlines():
        if line.lstrip().startswith("```"):
            inside_code = not inside_code
        elif not inside_code and re.match(r"#{1,3}\s", line):
            if found:
                break
            found = re.match(rf"#{{1,3}}\s*{re.escape(name)}", line, re.I) is not None
            continue
        if found:
            out.append(line)
    return "\n".join(out).strip()


# ---------- testing the program in a sandbox ----------

def find_xvfb():
    return shutil.which("Xvfb") or next(
        (str(p) for p in [HOME / "tools" / "xvfb" / "usr" / "bin" / "Xvfb"] if p.exists()), None)


def clear_dead_screen(number):
    """Remove the files a test screen leaves behind if it was killed (only ours, only if it's gone)."""
    lock, sock = Path(f"/tmp/.X{number}-lock"), Path(f"/tmp/.X11-unix/X{number}")
    try:
        if lock.exists():
            if lock.stat().st_uid != os.getuid():
                return
            pid = int(lock.read_text().strip() or 0)
            try:
                os.kill(pid, 0)
                return                                   # still running: not ours to touch
            except ProcessLookupError:
                pass
            except PermissionError:
                return
            lock.unlink()
        if sock.exists() and sock.lstat().st_uid == os.getuid():
            sock.unlink()
    except (OSError, ValueError):
        pass


def stop_xvfb(number, proc):
    """Ask the test screen to quit so it removes its own files; force it only if it won't."""
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    clear_dead_screen(number)


def start_xvfb(xvfb):
    for number in range(90, 200):
        clear_dead_screen(number)
        if Path(f"/tmp/.X11-unix/X{number}").exists() or Path(f"/tmp/.X{number}-lock").exists():
            continue
        proc = subprocess.Popen([xvfb, f":{number}", "-screen", "0", "1280x800x24", "-nolisten", "tcp"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(50):
            if Path(f"/tmp/.X11-unix/X{number}").exists():
                return number, proc
            if proc.poll() is not None:
                break
            time.sleep(0.1)
        proc.kill()
    raise Stop("Couldn't start the invisible test screen (Xvfb).")


def run_program(code_path, seconds, screenshot_to=None, project_dir=None):
    """Start the program in a sandbox on an invisible screen and poke at it.

    The sandbox can't see your files (only a scratch copy of the program) and
    has no network. Returns {passed, reason, output}.
    """
    if os.name == "nt":
        return run_program_windows(code_path, seconds, screenshot_to, project_dir)
    bwrap, xvfb = shutil.which("bwrap"), find_xvfb()
    if not bwrap:
        raise Stop("bubblewrap (bwrap) isn't installed, so the program can't be tested safely.")
    if not xvfb:
        raise Stop("The invisible test screen (Xvfb) is missing. Install it with: sudo apt install xvfb")
    name = Path(code_path).name
    with tempfile.TemporaryDirectory(prefix="specialists_run_") as tmp:
        work = Path(tmp) / "workspace"
        work.mkdir()
        sources = sorted(Path(project_dir).glob("*.py")) if project_dir else [Path(code_path)]
        for source in sources:
            shutil.copy(source, work / source.name)
        if any("soundkit" in source.read_text() for source in sources):
            shutil.copy(SOUNDKIT, work / "soundkit.py")
        display, xproc = start_xvfb(xvfb)
        socket = f"/tmp/.X11-unix/X{display}"
        cmd = [bwrap, "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent",
               "--new-session", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
               "--setenv", "HOME", "/tmp", "--setenv", "DISPLAY", f":{display}",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib64", "/lib64", "--ro-bind-try", "/etc/fonts", "/etc/fonts",
               "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", "/tmp/.X11-unix",
               "--bind", socket, socket, "--bind", str(work), "/workspace",
               "--ro-bind", str(HARNESS), "/harness.py", "--chdir", "/workspace",
               "--", "/usr/bin/python3", "-I", "-B", "/harness.py", f"/workspace/{name}", str(seconds), "focus"]
        timed_out = False
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, start_new_session=True)
            try:
                raw, _ = proc.communicate(timeout=seconds + 20)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(proc.pid, signal.SIGKILL)
                raw, _ = proc.communicate()
        finally:
            stop_xvfb(display, xproc)
        output = raw.decode("utf-8", "replace")
        shot = work / "screenshot.xwd"
        if screenshot_to and shot.exists():
            save_screenshot(shot, screenshot_to)
    return judge_run(output, proc.returncode, timed_out, seconds)


def windows_python():
    """python.exe beside the running Python (the window itself may run as pythonw.exe)."""
    exe = Path(sys.executable)
    console = exe.with_name("python.exe")
    return str(console if console.exists() else exe)


def run_program_windows(code_path, seconds, screenshot_to=None, project_dir=None):
    """The Windows test run. There is no bubblewrap, so the tester guards the program itself
    (tools/harness.py, "guard"): it may only read Python's own files and its scratch folder, may only
    write in the scratch folder, and may not start programs or use the network. Its window opens on
    a hidden desktop, so it never covers or takes the keyboard from yours. Returns {passed, reason, output}."""
    name = Path(code_path).name
    with tempfile.TemporaryDirectory(prefix="specialists_run_", ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        work, home = root / "workspace", root / "home"
        for folder in (work, home, home / "AppData" / "Roaming", home / "AppData" / "Local", home / "Temp"):
            folder.mkdir(parents=True)
        sources = sorted(Path(project_dir).glob("*.py")) if project_dir else [Path(code_path)]
        for source in sources:
            shutil.copy(source, work / source.name)
        if any("soundkit" in source.read_text() for source in sources):
            shutil.copy(SOUNDKIT, work / "soundkit.py")
        shutil.copy(HARNESS, root / "harness.py")
        env = {"SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"),
               "PATH": str(Path(sys.executable).parent), "USERPROFILE": str(home), "HOME": str(home),
               "HOMEDRIVE": str(home)[:2], "HOMEPATH": str(home)[2:],
               "APPDATA": str(home / "AppData" / "Roaming"), "LOCALAPPDATA": str(home / "AppData" / "Local"),
               "TEMP": str(home / "Temp"), "TMP": str(home / "Temp")}
        for key in ("TCL_LIBRARY", "TK_LIBRARY"):
            if os.environ.get(key):
                env[key] = os.environ[key]
        cmd = [windows_python(), "-I", "-B", "-X", "utf8", str(root / "harness.py"), str(work / name),
               str(seconds), "focus,guard"]
        timed_out = False
        proc = subprocess.Popen(cmd, cwd=str(work), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            raw, _ = proc.communicate(timeout=seconds + 20)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            raw, _ = proc.communicate()
        output = raw.decode("utf-8", "replace")
        shot = work / "screenshot.png"
        if screenshot_to and shot.exists():
            shutil.copy(shot, screenshot_to)
    return judge_run(output, proc.returncode, timed_out, seconds)


def judge_run(output, returncode, timed_out, seconds):
    if "HARNESS: not isolated" in output:
        raise Stop("The sandbox isn't isolating the program from your files, so testing was stopped.")
    started = "HARNESS: mainloop" in output
    errors = output.count("HARNESS: callback error")
    if timed_out and not started:
        reason = (f"The program never reached root.mainloop() within {seconds:.0f} seconds. It is probably "
                  "stuck in its own loop (for example a while loop or time.sleep), which freezes tkinter "
                  "and ignores all input. Run the game loop with root.after() and end with root.mainloop().")
    elif timed_out:
        reason = ("The window stopped responding: when asked to close, it didn't. Something blocks the "
                  "tkinter event loop (a while loop, time.sleep, or a very long calculation in a callback).")
    elif not started and "Traceback" in output:
        reason = "The program crashed before its window started."
    elif not started:
        reason = "The program ended without ever starting its window (root.mainloop() was never called)."
    elif errors:
        reason = (f"{errors} error(s) happened while the program was running, in timer or "
                  "input callbacks (mouse and keyboard input was simulated).")
    elif returncode != 0:
        reason = "The program exited with an error after its window closed."
    elif leak := shape_leak(output):
        reason = leak
    else:
        note = " It closed its own window before the test ended." if "HARNESS: closed early" in output else ""
        return {"passed": True, "reason": f"Ran {seconds:.0f} seconds with simulated input, no errors.{note}",
                "output": output}
    return {"passed": False, "reason": reason, "output": output}


LEAK_STACKED = 100     # this many more identical shapes stacked on each other, still rising: a leak
LEAK_TOTAL = 1500      # or this many more shapes in all: far more than any game needs


def shape_leak(output):
    """Shapes that pile up on the canvas: usually something redrawn without deleting the old one.

    A redraw that forgets to delete leaves identical copies in the same place, so it is measured by
    shapes stacked exactly on top of an identical one. Things that legitimately pile up (blocks
    landing, rubble, a growing snake) are in different places and don't count.
    """
    found = re.findall(r"^HARNESS: watch \d+s: (\d+) shapes on screen \((\d+) stacked", output, re.M)
    if len(found) < 5:
        return None
    totals, stacked = [int(t) for t, _ in found], [int(k) for _, k in found]

    def growing(counts, limit):
        start, end = counts[1], counts[-1]           # second 1 can still be setting up
        rising = sum(b >= a for a, b in zip(counts[1:], counts[2:])) / max(1, len(counts) - 2)
        return end - start >= limit and rising >= 0.8 and counts[-1] > counts[-3]

    # Healthy games have no identical copies stacked up, so any big pile of them is a leak.
    if max(stacked[1:]) - stacked[1] >= LEAK_STACKED or growing(totals, LEAK_TOTAL):
        return (f"Shapes keep piling up on the canvas: {totals[1]} to {totals[-1]} in {len(totals) - 1} seconds, "
                f"of which {stacked[1]} to {stacked[-1]} are exact copies stacked on top of an identical shape. "
                "Something is being drawn again (each frame, each click, or each update) without deleting the "
                "shapes drawn before, so old copies pile up underneath: the screen shows stale things and the "
                "game gets slower and slower. Delete the old shapes (canvas.delete with the saved ids or a "
                "tag) before drawing new ones, or move them with canvas.coords instead of drawing them again. "
                f"Shapes on screen each second: {', '.join(map(str, totals))}; "
                f"stacked copies: {', '.join(map(str, stacked))}.")
    return None


def save_screenshot(xwd_path, png_path):
    """Convert an X window dump to PNG (needs Pillow; skipped quietly without it)."""
    try:
        import struct
        from PIL import Image
        data = Path(xwd_path).read_bytes()
        h = struct.unpack(">25I", data[:100])
        width, height, per_line, colors, order = h[4], h[5], h[12], h[19], h[7]
        start = h[0] + colors * 12
        image = Image.frombuffer("RGBX", (width, height), data[start:start + per_line * height], "raw",
                         "BGRX" if order == 0 else "XRGB", per_line, 1).convert("RGB")
        box = image.getbbox()                       # trim the empty black screen around the window
        (image.crop(box) if box else image).save(png_path)
    except Exception:
        pass


def play_log(output):
    """The once-a-second "watch" lines from a test run, as readable text."""
    lines = [l[len("HARNESS: watch "):] for l in output.splitlines() if l.startswith("HARNESS: watch ")]
    return "\n".join(f"- {l}" for l in lines)


def run_report(result, seconds):
    """What the fixer is told about a failed run: the reason and the first error in full."""
    if result.get("kind") == "codecheck":
        return ("The code was read by an automatic checker (it was not run, because these mistakes would "
                f"crash it when the lines are reached).\nResult: {result['reason']}\n\n"
                f"Mistakes found:\n{result['output']}")
    if result.get("report"):             # Godot games: the report is already written
        return result["report"]
    out = "\n".join(l for l in result["output"].splitlines() if not l.startswith("HARNESS: ")
                    or "callback error" in l)
    first = out.find("Traceback")
    detail = out[first:first + 3000] if first >= 0 else out[-3000:]
    more = out.count("Traceback") - 1
    return (f"The program was started and mouse and keyboard input was simulated for {seconds:.0f} seconds.\n"
            f"Result: {result['reason']}\n\nError output:\n{detail.strip() or '(none)'}"
            + (f"\n\n({more} more error(s) after this one, not shown.)" if more > 0 else ""))


# ---------- jobs ----------

PROVIDED = ("soundkit.py", "sounds.gd")      # files the program gives every game: never written by a model


class Job:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.state_file = self.dir / "job.json"
        self.state = json.loads(self.state_file.read_text())
        self.recipe = load_recipe(self.state["recipe"])
        self.godot = self.recipe["layout"] == "godot"
        self.multi = self.recipe["layout"] == "multi" or self.godot      # several files in the game folder
        self.ending, self.language = (".gd", "gdscript") if self.godot else (".py", "python")
        self.code_dir = self.dir / "game" if self.multi else self.dir
        self.code_path = self.code_dir / self.recipe["output_file"]      # the file that starts the program

    def save(self):
        self.state_file.write_text(json.dumps(self.state, indent=2))

    def text(self, name):
        path = self.dir / name
        return path.read_text() if path.exists() else ""

    def code(self):
        return self.code_path.read_text() if self.code_path.exists() else ""

    def files(self):
        """name -> source for every file of the program."""
        if not self.multi:
            return {self.code_path.name: self.code()} if self.code_path.exists() else {}
        if not self.code_dir.exists():
            return {}
        return {p.name: p.read_text() for p in sorted(self.code_dir.glob("*" + self.ending)) if p.name not in PROVIDED}

    def note(self, message):
        line = f"{datetime.datetime.now():%H:%M:%S}  {message}"
        print(line)
        with open(self.dir / "progress.log", "a") as f:
            f.write(line + "\n")


def new_job(name, request, recipe_name, pause, jobs_dir):
    folder = jobs_dir / name
    if folder.exists():
        raise Stop(f"A job called '{name}' already exists in {folder}. Pick another name, or "
                   f"continue it with: python3 specialists.py continue {name}")
    recipe = load_recipe(recipe_name)
    path = Path(request).expanduser()
    text = path.read_text() if path.is_file() else request
    if len(text.strip()) < 10:
        raise Stop("The request is empty or too short.")
    folder.mkdir(parents=True)
    (folder / "request.md").write_text(text.strip() + "\n")
    state = {"recipe": recipe_name, "pause": pause or recipe["pause"], "phase": "plan",
             "stages": [], "stage": 0, "fixes": 0, "fix_for": "stage", "review_round": 0,
             "step": 0, "problems": [], "steps": [], "created": f"{datetime.datetime.now():%Y-%m-%d %H:%M}"}
    (folder / "job.json").write_text(json.dumps(state, indent=2))
    return Job(folder)


def call(job, settings, role, user, label):
    """Run one specialist and keep a full record of what was sent and received."""
    spec = load_specialist(job.recipe[role])
    system = spec["instructions"]
    rules = rules_text(job.recipe)
    if rules and role in ("builder", "fixer", "reviewer"):
        system += "\n\n# Rules for this kind of program\n\n" + rules
    learned = job.text(LEARNED).strip()
    if learned and role in ("builder", "fixer", "reviewer"):
        system += "\n\n# Lessons from earlier stages of this game\n\n" + learned
    job.state["step"] += 1
    n = job.state["step"]
    live = job.dir / LIVE
    live.write_text(f"# {spec['name']}: {label}\n\n(reading what it was given...)\n")
    if settings.get("ask_online"):
        answer, stats = call_online(job, settings, system, user)
        label += ", online"
    else:
        answer, stats = ask({**settings, "live": live}, spec, system, user, f"{spec['name']} ({label})")
    (job.dir / "log").mkdir(exist_ok=True)
    (job.dir / "log" / f"{n:02d}_{spec['file']}.md").write_text(
        f"# Step {n}: {spec['name']}: {label}\n\n{json.dumps(stats)}\n\n## Instructions\n\n{system}\n\n"
        f"## Sent\n\n{user}\n\n## Answer\n\n{answer}\n")
    job.state["steps"].append({"step": n, "who": spec["name"], "what": label, **stats})
    if stats["cut_off"]:
        job.note(f"  Note: the answer hit the {spec['max_output']:,}-token limit and was cut off.")
    return answer


# ---------- lessons ----------

LEARNED = "lessons_so_far.md"            # in the job's folder: used for the rest of this game only
LESSONS_A_STAGE, LESSONS_A_GAME = 3, 12  # few and short: they are sent with every step


def problems_text(problems):
    """The problems with the fixes that were tried, saying which fix ended each stage's trouble."""
    last = {p["stage"]: i for i, p in enumerate(problems) if p.get("fixes")}
    lines = []
    for i, p in enumerate(problems):
        lines.append(f"- Stage {p['stage']}, found by {p['found_by']}: {p['problem']}")
        if p.get("error"):
            lines.append(f"  Error: {p['error']}")
        fixes = [f for f in p.get("fixes", []) if f]
        for n, fix in enumerate(fixes):
            worked = i == last.get(p["stage"]) and n == len(fixes) - 1
            lines.append(f"  {'Last fix, after which it worked' if worked else 'Fix tried, but the test still failed'}: {fix}")
    return "\n".join(lines)


def learn_from_stage(job, settings, number):
    """Write lessons from one stage's mistakes, for the rest of this game. Never stops the job."""
    problems = [p for p in job.state["problems"] if p["stage"] == number]
    known = [l for l in job.text(LEARNED).splitlines() if l.startswith("- ")]
    job.note(f"Lesson writer: what stage {number} taught")
    try:
        answer = call(job, settings, "lesson_writer",
                      f"# Problems found while building stage {number}\n\n{problems_text(problems)}\n\n"
                      "Fixes that didn't work may have explained the problem wrongly: trust the error messages and the last fix.\n"
                      f"Write at most {LESSONS_A_STAGE} rules.\n\n# Rules we already have\n\n"
                      + "\n\n".join(x for x in (rules_text(job.recipe), "\n".join(known)) if x), f"lessons, stage {number}")
    except Stop as e:
        job.note(f"  No lessons this time: {e}")
        return
    new = []
    for line in re.findall(r"^\s*\d+[.)]\s*(.+)$", answer, re.M):
        rule = "- " + re.sub(r"\s*\(from:.*$", "", line).strip()[:300]
        if len(rule) > 12 and "no new lessons" not in rule.lower() and rule not in known + new:
            new.append(rule)
    new = new[:LESSONS_A_STAGE]
    if new:
        (job.dir / LEARNED).write_text("\n".join((known + new)[-LESSONS_A_GAME:]) + "\n")
        for rule in new:
            job.note(f"  Learned: {rule[2:]}")
    else:
        job.note("  No new lessons.")


# ---------- a stronger AI checks the lessons before they can become rules ----------

CHECK_LESSONS = """You check lessons that a small AI wrote after building a game. If they are accepted, they become rules that other
small AIs follow in every later game of this kind, so a wrong rule does lasting harm. You get the rules the team already has, the
problems that were found with the fixes that were tried, and the lessons.

For each lesson:
- Is it true? For Godot games it must be right for Godot 4. Correct it, or drop it if it can't be made right.
- Does it follow from the problems? Explanations of fixes that didn't work are often wrong: don't trust them.
- Is it general and useful for other games? Drop what is only about this game.
- Is it new? Drop what the existing rules already say, and anything that contradicts them unless the existing rule is wrong.
Keep each rule to one or two short, plain sentences. Don't add rules about things that never went wrong. At most 6 rules.

Answer in exactly this form:

## Checked lessons
1. The rule.
(or only the words: No new lessons.)

## What I changed
One short line for each lesson you corrected or dropped, and why."""


def lessons_need_check(job, settings):
    lessons = job.text("lessons.md").strip()
    return bool(settings["check_lessons"] and lessons and "no new lessons" not in lessons.lower() and not job.state.get("lessons_checked"))


def lessons_message(job):
    return (f"# Rules the team already has\n\n{rules_text(job.recipe) or 'None yet.'}\n\n# Problems found while building the game\n\n"
            f"{problems_text(job.state['problems']) or 'None.'}\n\n# The lessons to check\n\n{job.text('lessons.md').strip()}")


def keep_checked_lessons(job, answer, who):
    """Put the checked lessons in place of the first ones, which are kept beside them. ValueError if unusable."""
    checked = plan_section(answer, "Checked lessons")
    rules = re.findall(r"^\s*\d+[.)]\s*(.+)$", checked, re.M)[:6]
    if not rules and "no new lessons" not in checked.lower():
        raise ValueError('there is no "## Checked lessons" part with a numbered list in it.')
    shutil.copy(job.dir / "lessons.md", job.dir / "lessons_unchecked.md")
    (job.dir / "lessons.md").write_text(("\n".join(f"{i}. {r.strip()}" for i, r in enumerate(rules, 1)) or "No new lessons.") + "\n")
    changes = plan_section(answer, "What I changed") or "(nothing said)"
    (job.dir / "lessons_check.md").write_text(f"Checked by {who}.\n\n{changes}\n")
    job.state["lessons_checked"] = who
    job.save()
    job.note(f"  Lessons checked by {who}: {len(rules)} to keep." + (" Press Accept lessons to add them." if rules else ""))


def check_lessons(job, settings):
    """Ask Claude Code to check the lessons. True when they are checked. Never stops the job."""
    if settings.get("online") != "claude":
        job.note("  The lessons still need a check: use Copy for online AI and Paste answer.")
        return False
    job.note("Claude Code: checking the lessons online...")
    try:
        answer, _ = online_helper.ask(CHECK_LESSONS, lessons_message(job).replace(str(HOME), "Specialists"), settings["online_model"],
                                      short="You check short programming rules. Follow the instructions in the message exactly. Answer with text only.")
        keep_checked_lessons(job, answer, "Claude Code")
        return True
    except (online_helper.Unavailable, ValueError) as e:
        job.note(f"  The lessons are not checked yet: {e}")
        job.note("  Press Accept lessons to ask again, or use Copy for online AI and Paste answer.")
        return False


# ---------- help from an online AI ----------

def online_on(job, settings):
    return settings.get("online") == "claude" and job.godot


def online_key(job):
    return str(job.state["stage"] + 1) if job.state["fix_for"] == "stage" else "review"


def online_left(job, settings):
    """How many more times the online AI may be asked: for this stage and for the whole game."""
    s = job.state
    return min(settings["online_per_stage"] - s.get("online_by_stage", {}).get(online_key(job), 0),
               settings["online_per_game"] - s.get("online_total", 0))


def call_online(job, settings, system, user):
    """One request to Claude Code. It is counted (and saved) before it is sent, so the limits always hold."""
    if online_left(job, settings) <= 0:
        raise online_helper.Unavailable("the limit for online help is used up.")
    s, key = job.state, online_key(job)

    def count(n):
        s["online_total"] = s.get("online_total", 0) + n
        s.setdefault("online_by_stage", {})[key] = s.get("online_by_stage", {}).get(key, 0) + n
        job.save()
    count(1)
    job.note(f"  Asking Claude Code online for help (time {s['online_by_stage'][key]} of {settings['online_per_stage']} for this stage, "
             f"{s['online_total']} of {settings['online_per_game']} for this game)...")
    try:
        return online_helper.ask(system, user.replace(str(HOME), "Specialists"), settings["online_model"])
    except online_helper.Unavailable:
        count(-1)
        raise


def online_help(job, settings, role, extra, label):
    """Let the online AI do one step. Returns what it said, or None when there is no help to be had."""
    if not online_on(job, settings):
        return None
    focus = list(job.files())
    if role == "builder":
        focus += [f for f in stage_files(job, job.state["stages"][job.state["stage"]]) if f not in focus]
    job.online = True                    # it can read far more at once than a local AI
    try:
        return use_code(job, {**settings, "ask_online": True}, role, code_message(job, extra, focus, role), label, focus) or "done"
    except (online_helper.Unavailable, Unusable) as e:
        job.note(f"  No online help: {e}")
        return None
    finally:
        job.online = False


# ---------- help from an AI chat in the browser: the person copies and pastes ----------

PASTE_MARK = "[Request from Specialists: paste all of this into an AI chat]"
PASTE_FILE = "ask_online.txt"
PASTE_HOW = """# How to answer this time

This replaces what was said above about how to answer. Start with one or two sentences: the cause and what you changed.
Then, for each file you change, a line

### FILE: name.gd

followed by the complete new file in one ```gdscript block. No SEARCH/REPLACE blocks, and leave nothing out of a file.
Don't send files you didn't change. If you can't see everything you need, say so instead of guessing."""


def paste_role(job):
    """Which work an AI chat could do now: "fixer", "builder", or a Stop that says why none."""
    phase = job.state["phase"]
    if not job.godot:
        raise Stop("Copy and paste help is only for Godot games.")
    if phase == "build":
        return "builder"
    if phase not in ("stuck", "fix"):
        raise Stop("There is nothing to ask right now: this job isn't stuck.")
    if job.text("last_test.txt").startswith("PASSED"):
        raise Stop("The last test passed, so there is nothing to fix. Press Continue.")
    return "fixer"


def write_paste_request(job):
    """Everything an AI chat needs, as one text in the job's folder."""
    path = job.dir / PASTE_FILE
    if job.state["phase"] == "done" and lessons_need_check(job, load_settings(SETTINGS_FILE)):
        path.write_text(f"{PASTE_MARK}\n\n{CHECK_LESSONS}\n\n{lessons_message(job)}\n".replace(str(HOME), "Specialists"))
        return path
    role, s = paste_role(job), job.state
    if role == "fixer":
        extra, focus = problem_message(job), list(job.files())
    else:
        st = s["stages"][s["stage"]]
        extra = f"# Build now: stage {s['stage'] + 1} of {len(s['stages'])}: {st['title']}\n\n{st['text']}"
        focus = list(job.files()) + [f for f in stage_files(job, st) if f not in job.files()]
    job.online = True                    # every file in full
    text = "\n\n".join(x for x in (PASTE_MARK, load_specialist(job.recipe[role])["instructions"],
                                    "# Rules for this kind of program\n\n" + rules_text(job.recipe),
                                    job.text(LEARNED).strip() and "# Lessons from earlier stages of this game\n\n" + job.text(LEARNED).strip(),
                                    code_message(job, extra, focus, role), PASTE_HOW) if x)
    path.write_text(text.replace(str(HOME), "Specialists") + "\n")
    return path


def use_pasted_answer(job, answer):
    """Put an AI chat's answer into the game and test it. The local AI isn't used."""
    if job.state["phase"] == "done" and lessons_need_check(job, load_settings(SETTINGS_FILE)):
        try:
            if PASTE_MARK in answer:
                raise ValueError("this is the request, not the answer. Copy the AI's answer first.")
            keep_checked_lessons(job, answer, "an online AI chat")
        except ValueError as e:
            job.note(f"  The checked lessons couldn't be used, and nothing was changed: {e}")
            raise Stop("The pasted answer couldn't be used.")
        return
    role, s = paste_role(job), job.state
    job.note("Answer pasted from an online AI")
    try:
        if PASTE_MARK in answer:
            raise ValueError("this is the request, not the answer. Copy the AI's answer first.")
        changed = apply_multi_answer(answer, job.files())
        wrong = [n for n in changed if not n.endswith(job.ending)]
        if wrong:
            raise ValueError(f"{wrong[0]}: every file of this program must be a {job.ending} file.")
    except ValueError as e:
        job.note(f"  The answer couldn't be used, and nothing was changed: {e}")
        job.note("  Tip: use the Copy button under the AI's answer, so the ### FILE lines and code blocks come along.")
        raise Stop("The pasted answer couldn't be used.")
    s["step"] += 1
    said = explanation(answer) or "(no explanation given)"
    save_changes(job, changed, "pasted")
    (job.dir / "log").mkdir(exist_ok=True)
    (job.dir / "log" / f"{s['step']:02d}_pasted.md").write_text(f"# Step {s['step']}: answer pasted from an online AI\n\n{answer}\n")
    s["steps"].append({"step": s["step"], "who": "Online AI", "what": "pasted answer", "seconds": 0, "prompt_tokens": 0,
                       "answer_tokens": 0, "cut_off": False})
    job.note(f"  Online AI: {said}")
    number = "review" if s["fix_for"] == "review" else s["stage"] + 1
    if role == "fixer" and s["problems"] and s["problems"][-1]["stage"] == number:
        s["problems"][-1].setdefault("fixes", []).append(said)
    result = test(job)
    if result["passed"]:
        after_good_run(job)
        job.note("  It works. Press Continue to carry on.")
    else:
        s["phase"] = "stuck"
        s["problems"].append({"stage": number, "found_by": "test", "problem": result["reason"], "error": first_error(result["output"])})
        (job.dir / "problem.txt").write_text(run_report(result, job.recipe["run_seconds"]))
        job.note("  Still not right. Press Copy for online AI again to send the new problem, or Continue to let the local AI try.")
    job.save()


def problem_message(job):
    """What the fixer is told: the problem, and what the stage should do."""
    s = job.state
    text = f"# Problems to fix\n\n{job.text('problem.txt')}"
    if s["fix_for"] == "stage" and s["stage"] < len(s["stages"]):
        st = s["stages"][s["stage"]]
        text += f"\n\n# What this stage should do: {st['title']}\n\n{st['text']}"
    return text


SOUND_KIT_USE = """# Sound

The game uses the team's sound kit, which is already provided. Do not write any sound code yourself
(no winsound, subprocess, wave files or other audio libraries). Use it exactly like this:

```python
from soundkit import Sounds          # put this with the other imports at the top

SOUNDS = {...}                       # the SOUNDS dict from the look reference, copied exactly
sounds = Sounds(root, SOUNDS)        # once, right after root = tk.Tk()

sounds.play("jump")                  # at the moment the sound belongs to; never waits
sounds.start_music("music")          # only if the look reference has music; repeats until stop_music()
sounds.stop_music()                  # for example at game over
sounds.toggle_mute()                 # bind this to the mute control from the look reference
sounds.is_muted()                    # True while muted, for example to show "SOUND OFF"
```

Only play names that are in SOUNDS. Add sound in the same stage as the thing it belongs to
(the jump sound when you build jumping), or in the last stage if the plan has no better place."""


GODOT_SOUND_USE = """# Sound

The sound helper `Sounds` is already in the project and ready in every script. The artist's sounds are already
loaded into it. Do not copy the SOUNDS dict into the game, do not make a sounds file or any AudioStreamPlayer.
Just call it:

```gdscript
Sounds.play("jump")        # at the moment the sound belongs to
Sounds.start_music()       # only if the look reference has a sound called "music"; repeats until stop_music()
Sounds.stop_music()
Sounds.toggle_mute()       # call this when Input.is_action_just_pressed("mute")
Sounds.is_muted()          # true while muted
```

Only play names that are in the look reference's SOUNDS. Add each sound in the same stage as the thing it belongs to."""


def look_text(job):
    look = job.text("look.md").strip()
    if not look:
        return ""
    text = (f"# Look reference from the artist\n\nDraw everything exactly like this: same shapes, sizes and "
            f"colours. You may copy its drawing functions into the program.\n\n{look}\n\n")
    if uses_sound(job):
        text += (GODOT_SOUND_USE if job.godot else SOUND_KIT_USE) + "\n\n"
    return text


def uses_sound(job):
    return job.recipe.get("sound_kit") and bool(sound_list(job.text("look.md")))


def sound_list(look):
    """The SOUNDS dict from the artist's Sounds section, read as plain data (never run)."""
    import ast
    section = plan_section(look, "Sounds")
    for block in re.findall(r"```python\n(.*?)```", section, re.S):
        try:
            tree = ast.parse(block)
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SOUNDS"
                                                    for t in node.targets):
                try:
                    return ast.literal_eval(node.value)
                except ValueError:
                    return None
    return None


def code_message(job, extra, focus=None, role="builder"):
    if job.multi:
        return multi_code_message(job, extra, focus, role)
    code = job.code()
    return (f"# The request\n\n{job.text('request.md')}\n\n# The plan\n\n{job.text('plan.md')}\n\n"
            f"{look_text(job)}{extra}\n\n"
            + (f"# Current code ({job.recipe['output_file']})\n\n```python\n{code}```" if code
               else "# Current code\n\nThere is no code yet. Write the complete file."))


def use_code(job, settings, role, user, label, focus=None):
    """Ask the builder or fixer for code and apply it; one retry if the answer is unusable."""
    if job.multi:
        return use_multi_code(job, settings, role, user, label, focus)
    for attempt in (1, 2):
        answer = call(job, settings, role, user, label if attempt == 1 else label + ", retry")
        try:
            new_code = apply_answer(answer, job.code())
            break
        except ValueError as e:
            job.note(f"  The answer couldn't be used: {e}")
            if attempt == 2:
                raise Stop(f"The {role} twice gave an answer that couldn't be used. See the log folder.")
            user += (f"\n\n# Your last answer could not be used\n\n{e}\n"
                     "Answer again with the complete file in one ```python block.")
    old = job.code()
    if old:
        versions = job.dir / "versions"
        versions.mkdir(exist_ok=True)
        (versions / f"{job.state['step']:02d}_before_{role}.py").write_text(old)
    job.code_path.write_text(new_code)
    return explanation(answer)


# ---------- programs made of several files ----------

FILE_HEADER = re.compile(r"^#{2,4}\s*FILE:\s*`?(?:res://)?([A-Za-z_][A-Za-z0-9_]*\.(?:py|gd))`?\s*$", re.M)
NEED_FILES = re.compile(r"NEED FILES?:\s*(.+)", re.I)


def outline(name, source):
    """A short map of one file: its classes, methods, functions and settings, made by reading the code."""
    if name.endswith(".gd"):
        return godot_kit.outline(name, source)
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return f"{name}: (can't be read: syntax error on line {e.lineno})"

    def args(fn):
        a = fn.args
        names = [x.arg for x in a.posonlyargs + a.args]
        if a.vararg:
            names.append("*" + a.vararg.arg)
        names += [x.arg for x in a.kwonlyargs]
        if a.kwarg:
            names.append("**" + a.kwarg.arg)
        return ", ".join(names)

    def doc(node):
        text = ast.get_docstring(node) or ""
        return f"  # {text.strip().splitlines()[0][:90]}" if text.strip() else ""

    lines = [f"{name} ({len(source.splitlines())} lines){doc(tree)}"]
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bases = ", ".join(ast.unparse(b) for b in node.bases)
            lines.append(f"  class {node.name}({bases}){doc(node)}")
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    lines.append(f"      def {item.name}({args(item)}){doc(item)}")
                elif isinstance(item, ast.Assign):
                    for t in item.targets:
                        if isinstance(t, ast.Name):
                            lines.append(f"      {t.id} = {ast.unparse(item.value)[:60]}")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            lines.append(f"  def {node.name}({args(node)}){doc(node)}")
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                if isinstance(t, ast.Name):
                    value = ast.unparse(node.value)[:60] if node.value is not None else ""
                    lines.append(f"  {t.id} = {value}")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            lines.append("  " + ast.unparse(node)[:100])
    return "\n".join(lines)


def top_level_names(source):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                names |= {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For)):
            for sub in ast.walk(node):
                if isinstance(sub, (ast.FunctionDef, ast.ClassDef)):
                    names.add(sub.name)
                elif isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                    names.add(sub.id)
                elif isinstance(sub, (ast.Import, ast.ImportFrom)):
                    names |= {(a.asname or a.name).split(".")[0] for a in sub.names}
    return names


def cross_file_problems(files):
    """One file using something another file of the program doesn't have."""
    modules = {name[:-3]: source for name, source in files.items()}
    names = {m: top_level_names(src) for m, src in modules.items()}
    problems = []
    for name, source in files.items():
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        imported_as = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module in modules and names[node.module] is not None:
                for a in node.names:
                    if a.name != "*" and a.name not in names[node.module]:
                        problems.append(f"{name} line {node.lineno}: imports `{a.name}` from {node.module}.py, but "
                                        f"{node.module}.py has no `{a.name}` (ImportError when the game starts). "
                                        f"What {node.module}.py has: {', '.join(sorted(names[node.module]))[:300]}")
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name in modules:
                        imported_as[a.asname or a.name] = a.name
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                    and node.value.id in imported_as):
                module = imported_as[node.value.id]
                if names[module] is not None and node.attr not in names[module]:
                    problems.append(f"{name} line {node.lineno}: uses `{node.value.id}.{node.attr}`, but "
                                    f"{module}.py has no `{node.attr}` (AttributeError when that line runs).")
    return sorted(set(problems))


def planned_files(job):
    """File names listed in the plan's Files section, in order."""
    found = []
    for name in re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*\.(?:py|gd))\b", plan_section(job.text("plan.md"), "Files")):
        if name not in found and name not in PROVIDED and name.endswith(job.ending):
            found.append(name)
    return found


def stage_files(job, stage):
    """The files a stage works on: from its 'Files:' line, else every planned file."""
    if not job.multi:
        return None
    m = re.search(r"^\s*\**Files?\**\s*:\s*(.+)$", stage["text"], re.M | re.I)
    listed = re.findall(r"([A-Za-z_][A-Za-z0-9_]*\.(?:py|gd))", m.group(1)) if m else []
    return [f for f in listed if f not in PROVIDED and f.endswith(job.ending)] or planned_files(job) or [job.code_path.name]


def problem_files(job, text):
    """The files a problem report talks about (by name or in a traceback)."""
    if not job.multi:
        return None
    files = job.files()
    named = [n for n in files if re.search(rf"(?<![A-Za-z0-9_]){re.escape(n)}\b", text)]
    if named:
        return named
    s = job.state
    if s.get("fix_for") == "stage" and s.get("stages"):
        return stage_files(job, s["stages"][min(s["stage"], len(s["stages"]) - 1)])
    return list(files)


def code_budget(job, role):
    """Roughly how many characters of code fit next to the instructions, plan and answer."""
    if getattr(job, "online", False):
        return 300000
    settings_context = load_settings(SETTINGS_FILE)["context"] if SETTINGS_FILE.exists() else 32768
    spec = load_specialist(job.recipe[role])
    room_tokens = settings_context - spec["max_output"] - 2500 - (len(rules_text(job.recipe))
                                                                    + len(spec["instructions"])) // 3
    return max(6000, room_tokens * 3 - len(job.text(LEARNED)) - len(job.text("plan.md")) - len(job.text("request.md"))
               - len(job.text("look.md")) - 3000)


def multi_code_message(job, extra, focus, role):
    files = job.files()
    budget = code_budget(job, role)
    order = [f for f in (focus or []) if f in files] + [f for f in files if f not in (focus or [])]
    if role == "reviewer" or focus is None:
        order = [job.code_path.name] + [f for f in files if f != job.code_path.name] if files else []
    shown, used = [], 0
    for name in order:
        size = len(files[name]) + 40
        if name in (focus or order) and used + size <= budget:
            shown.append(name)
            used += size
    outlined = [n for n in files if n not in shown]
    missing = [f for f in (focus or []) if f not in files]
    joined = ('Files use each other with preload (for example `const Enemy = preload("res://enemy.gd")`, then '
              '`Enemy.new()`).' if job.godot else "Files import each other by name (for example `from board import Board`).")
    parts = [f"# The request\n\n{job.text('request.md')}\n\n# The plan\n\n{job.text('plan.md')}\n\n"
             f"{look_text(job)}{extra}\n\n# The program\n\nIt is made of several files in one folder and starts "
             f"with {job.code_path.name}. {joined}"]
    if not files:
        parts.append("There is no code yet.")
    if outlined:
        parts.append("## Outline of the other files (shown in short: what each one has)\n\n"
                     + "\n\n".join(outline(n, files[n]) for n in outlined))
    for name in shown:
        parts.append(f"### FILE: {name}\n```{job.language}\n{files[name].rstrip()}\n```")
    if missing and role != "reviewer":
        parts.append("Files the plan lists for this work that don't exist yet (write them in full): "
                     + ", ".join(missing))
    if role != "reviewer" and outlined:
        parts.append("To change a file that is only outlined above, first ask for it: answer with only the line "
                     f"NEED FILES: name{job.ending} (one or more names) and you will be sent it in full.")
    return "\n\n".join(parts)


def apply_multi_answer(answer, files):
    """Split an answer into '### FILE: name.py' parts and apply each. Returns {name: new source}."""
    heads = list(FILE_HEADER.finditer(answer))
    if not heads:
        if EDIT_BLOCK.search(answer) or CODE_BLOCK.search(answer):
            raise ValueError("Put a line '### FILE: ' and the file's name before the code or edit blocks of each file, "
                             "so it's clear which file they belong to.")
        raise ValueError("Your answer contained no code: no '### FILE: ' parts with a ``` code block "
                         "or SEARCH/REPLACE blocks.")
    changed = {}
    for i, head in enumerate(heads):
        name = head.group(1)
        part = answer[head.end():heads[i + 1].start() if i + 1 < len(heads) else len(answer)]
        current = changed.get(name, files.get(name, ""))
        if name in PROVIDED:
            raise ValueError(f"{name} is provided by the team and already works: don't write or change it. Use other files.")
        if name.endswith(".gd"):             # Godot indents with tabs; models often send spaces
            part, current = godot_kit.tabs(part), godot_kit.tabs(current)
        try:
            changed[name] = apply_answer(part, current)
        except ValueError as e:
            if "SEARCH text was not found" in str(e) and name not in files:
                raise ValueError(f"{name}: there is no such file yet, so write it in full in a ``` code block.")
            raise ValueError(f"{name}: {e}") from None
    return changed


def use_multi_code(job, settings, role, user, label, focus):
    """The builder or fixer for a multi-file program: it may ask for files first, then sends edits per file."""
    focus = list(focus or [])
    asked = 0
    attempt = 1
    while True:
        answer = call(job, settings, role, user, label if attempt == 1 and not asked else label + ", again")
        wanted = NEED_FILES.search(answer)
        if wanted and not FILE_HEADER.search(answer) and asked < 2:
            names = [n for n in re.findall(r"([A-Za-z_][A-Za-z0-9_]*\.(?:py|gd))", wanted.group(1))
                     if n in job.files() and n not in focus]
            if names:
                asked += 1
                focus += names
                job.note(f"  The {role} asked to see {', '.join(names)} in full.")
                user = code_message(job, _extra_of(user), focus, role)
                continue
        try:
            changed = apply_multi_answer(answer, job.files())
            wrong = [n for n in changed if not n.endswith(job.ending)]
            if wrong:
                raise ValueError(f"{wrong[0]}: every file of this program must be a {job.ending} file.")
            break
        except ValueError as e:
            job.note(f"  The answer couldn't be used: {e}")
            if attempt == 2:
                raise Unusable(f"The {role} twice gave an answer that couldn't be used. See the log folder.")
            attempt += 1
            user += (f"\n\n# Your last answer could not be used\n\n{e}\n"
                     f"Answer again. Before each file's code write a line '### FILE: name{job.ending}', then either "
                     f"SEARCH/REPLACE edit blocks for that file or the complete file in one ```{job.language} block.")
    save_changes(job, changed, role)
    return explanation(answer)


def save_changes(job, changed, role):
    """Keep a copy of the game as it was, then write the changed files."""
    if job.files():
        snapshot = job.dir / "versions" / f"{job.state['step']:02d}_before_{role}"
        snapshot.mkdir(parents=True, exist_ok=True)
        for name, source in job.files().items():
            (snapshot / name).write_text(source)
    job.code_dir.mkdir(parents=True, exist_ok=True)
    for name, source in changed.items():
        (job.code_dir / name).write_text(source)
    job.note(f"  Changed: {', '.join(changed)}")


def _extra_of(user):
    """The task part of a code message (between the look reference and the program), to rebuild it."""
    start = user.find("# Build now:")
    if start < 0:
        start = user.find("# Problems to fix")
    end = user.find("\n\n# The program\n\n")
    return user[start:end] if start >= 0 and end > start else ""


def check_code(code_path):
    """Read the code for mistakes that crash only when a line is reached (no running)."""
    problems = codecheck.check(Path(code_path).read_text(), Path(code_path).name)
    if not problems:
        return None
    return {"passed": False, "kind": "codecheck", "output": "\n".join(f"- {p}" for p in problems),
            "reason": f"Reading the code found {len(problems)} mistake(s) that will crash the program "
                      "when that code runs."}


def check_project(job):
    """The code check for every file of a multi-file program, plus checks across files."""
    files = job.files()
    if job.code_path.name not in files:
        return {"passed": False, "kind": "codecheck", "output": f"- {job.code_path.name} is missing.",
                "reason": f"The program has no {job.code_path.name}, the file that starts it."}
    problems = []
    for name, source in files.items():
        problems += [f"{name}: {p}" for p in codecheck.check(source, name)]
    problems += cross_file_problems(files)
    if not problems:
        return None
    return {"passed": False, "kind": "codecheck", "output": "\n".join(f"- {p}" for p in problems),
            "reason": f"Reading the code found {len(problems)} mistake(s) that will crash the program "
                      "when that code runs."}


def godot_test(files, name, seconds, sounds=None, screenshot_to=None):
    """Check and run a Godot game in a scratch copy."""
    try:
        return godot_kit.test_game(files, name, seconds, sounds, screenshot_to, load_settings(SETTINGS_FILE)["godot"])
    except (godot_kit.GodotMissing, OSError) as e:
        raise Stop(str(e))


def test(job):
    seconds = job.recipe["run_seconds"]
    if job.godot:
        job.note(f"  Checking the scripts, then testing the game in Godot ({seconds:.0f} seconds of simulated play)...")
        godot_kit.write_project(job.code_dir, job.dir.name, job.dir / "sounds")
        result = godot_test(job.files(), job.dir.name, seconds, job.dir / "sounds", job.dir / "screenshot.png")
        return record_test(job, result, result.get("kind") != "codecheck")
    result = check_project(job) if job.multi else check_code(job.code_path)
    if result:
        job.note("  Code check: " + result["reason"])
        (job.dir / "last_test.txt").write_text(f"FAILED: {result['reason']}\n\n{result['output']}")
        return result
    job.note(f"  Testing the program ({seconds:.0f} seconds of simulated play, in the sandbox)...")
    result = run_program(job.code_path, seconds, screenshot_to=job.dir / "screenshot.png",
                         project_dir=job.code_dir if job.multi else None)
    return record_test(job, result)


def record_test(job, result, ran=True):
    """Keep what a test found in the job's folder."""
    if not ran:
        job.note("  Code check: " + result["reason"])
        (job.dir / "last_test.txt").write_text(f"FAILED: {result['reason']}\n\n{result['output']}")
        return result
    log = play_log(result["output"])
    (job.dir / "play_log.txt").write_text(log + "\n" if log else "(nothing recorded)\n")
    job.state["runs"] = job.state.get("runs", 0) + 1
    (job.dir / "last_test.txt").write_text(f"{'PASSED' if result['passed'] else 'FAILED'}: "
                                           f"{result['reason']}\n\n{result['output']}")
    job.note(f"  {'Passed' if result['passed'] else 'Failed'}: {result['reason']}")
    return result


def after_good_run(job):
    s = job.state
    s["fixes"] = 0
    if s["fix_for"] == "review":
        s["phase"] = "review"
    else:
        if job.recipe["stage_lessons"] and any(p["stage"] == s["stage"] + 1 and p.get("fixes") for p in s["problems"]):
            s["lessons_due"] = s["stage"] + 1
        s["stage"] += 1
        s["phase"] = "build" if s["stage"] < len(s["stages"]) else "review"


def advance(job, settings):
    """Carry the job forward until it pauses, gets stuck or is done."""
    s, r = job.state, job.recipe
    if r["layout"] == "story":
        import story_maker
        story_maker.advance(job, settings)
        return
    if job.godot:                        # say so now, not after the AI has worked for an hour
        try:
            godot_kit.find_godot(settings.get("godot", ""))
        except godot_kit.GodotMissing as e:
            raise Stop(str(e))
    while True:
        if s.get("lessons_due"):
            learn_from_stage(job, settings, s["lessons_due"])
            s["lessons_due"] = None
            job.save()
        phase = s["phase"]
        made_call = True
        if phase == "plan":
            job.note("Planner: writing the plan")
            plan = call(job, settings, "planner",
                        f"# The request\n\n{job.text('request.md')}\n\nWrite the plan.", "plan")
            (job.dir / "plan.md").write_text(plan + "\n")
            s["phase"] = "art" if needs_art(job) else "plan_ready"
            if r.get("artist") and s["phase"] == "plan_ready":
                job.note("  The request already includes drawing code, so it is used as the look reference "
                         "(no artist step).")
            job.save()
            if s["phase"] == "plan_ready" and s["pause"] in ("after_plan", "every_step"):
                stages = parse_plan(plan)
                job.note(f"Paused: the plan has {len(stages)} stage(s): "
                         + "; ".join(st["title"] for st in stages))
                job.note(f"Read or edit {job.dir / 'plan.md'}, then run: "
                         f"python3 specialists.py continue {job.dir.name}")
                return
        elif phase == "art":
            make_look(job, settings)
            s["phase"] = "plan_ready"
            job.save()
            if s["pause"] in ("after_plan", "every_step"):
                stages = parse_plan(job.text("plan.md"))
                job.note(f"Paused: the plan has {len(stages)} stage(s): "
                         + "; ".join(st["title"] for st in stages))
                job.note(f"Read or edit {job.dir / 'plan.md'} and the look in {job.dir / 'look.md'}"
                         + (f" (picture: {job.dir / 'look.png'})" if (job.dir / "look.png").exists() else "")
                         + f", then run: python3 specialists.py continue {job.dir.name}")
                return
            made_call = False
        elif phase == "plan_ready":
            s["stages"] = parse_plan(job.text("plan.md"))
            s["stage"], s["phase"], s["fix_for"] = 0, "build", "stage"
            made_call = False
        elif phase == "build":
            i, stages = s["stage"], s["stages"]
            st = stages[i]
            job.note(f"Builder: stage {i + 1} of {len(stages)}: {st['title']}")
            focus = stage_files(job, st)
            extra = f"# Build now: stage {i + 1} of {len(stages)}: {st['title']}\n\n{st['text']}"
            try:
                said = use_code(job, settings, "builder", code_message(job, extra, focus), f"stage {i + 1}", focus)
            except Unusable:
                if not online_on(job, settings):
                    raise
                s["build_tries"] = s.get("build_tries", 0) + 1
                job.save()
                if s["build_tries"] < 3:
                    job.note("  Trying this stage again.")
                    continue
                s["build_tries"] = 0
                said = online_help(job, settings, "builder", extra, f"stage {i + 1}")
                if said is None:
                    job.save()
                    raise
            s["build_tries"] = 0
            job.note(f"  Builder: {said}" if said else "  Builder: done")
            result = test(job)
            if result["passed"]:
                after_good_run(job)
            else:
                s["phase"], s["fix_for"], s["fixes"] = "fix", "stage", 0
                s["problems"].append({"stage": i + 1, "found_by": "test", "problem": result["reason"],
                                      "error": first_error(result["output"])})
                (job.dir / "problem.txt").write_text(run_report(result, r["run_seconds"]))
        elif phase in ("fix", "review_fix"):
            if phase == "fix" and s["fixes"] >= r["max_fixes"]:
                said = online_help(job, settings, "fixer", problem_message(job), "fix")
                if said is not None:
                    job.note(f"  Claude Code: {said}")
                    if s["problems"]:
                        s["problems"][-1].setdefault("fixes", []).append(said)
                    result = test(job)
                    if result["passed"]:
                        job.note("  The online help worked. The local AI carries on.")
                        after_good_run(job)
                    else:
                        s["problems"].append({"stage": "review" if s["fix_for"] == "review" else s["stage"] + 1,
                                              "found_by": "test", "problem": result["reason"],
                                              "error": first_error(result["output"])})
                        (job.dir / "problem.txt").write_text(run_report(result, r["run_seconds"]))
                    job.save()
                    continue
                s["phase"] = "stuck"
                job.save()
                job.note(f"Stuck: the program still fails after {r['max_fixes']} fixes. The problem is in "
                         f"{job.dir / 'problem.txt'}. You can fix {job.code_path.name} yourself and run: "
                         f"python3 specialists.py continue {job.dir.name}")
                return
            where = (f"stage {s['stage'] + 1}" if s["fix_for"] == "stage" and phase == "fix"
                     else f"review round {s['review_round']}" if s["review_round"] else "problems from the player")
            s["fixes"] += phase == "fix"
            job.note(f"Fixer: {where}" + (f", attempt {s['fixes']}" if phase == "fix" else ""))
            focus = problem_files(job, job.text("problem.txt"))
            try:
                said = use_code(job, settings, "fixer", code_message(job, problem_message(job), focus, "fixer"), f"fix, {where}", focus)
            except Unusable:
                if phase == "review_fix" or not online_on(job, settings):
                    raise
                job.note("  That counts as a failed try.")
                job.save()
                continue
            job.note(f"  Fixer: {said}" if said else "  Fixer: done")
            if s["problems"]:
                s["problems"][-1].setdefault("fixes", []).append(said)
            result = test(job)
            if result["passed"]:
                after_good_run(job)
            else:
                if phase == "review_fix":
                    s["fixes"] = 0
                s["phase"], s["fix_for"] = "fix", s["fix_for"] if phase == "fix" else "review"
                s["problems"].append({"stage": "review" if s["fix_for"] == "review" else s["stage"] + 1,
                                      "found_by": "test", "problem": result["reason"],
                                      "error": first_error(result["output"])})
                (job.dir / "problem.txt").write_text(run_report(result, r["run_seconds"]))
        elif phase == "review":
            s["review_round"] += 1
            n = s["review_round"]
            job.note(f"Reviewer: round {n}")
            review = call(job, settings, "reviewer", code_message(
                job, f"# Checklist from the plan\n\n{plan_section(job.text('plan.md'), 'Checklist')}\n\n"
                     f"# Automatic test result\n\n{job.text('last_test.txt').split(chr(10))[0]}\n\n"
                     f"# Play log\n\nWhat the screen showed each second of the automatic test. Mouse and "
                     f"keyboard input was simulated; some clicks were aimed at things that were moving.\n\n"
                     f"{job.text('play_log.txt').strip() or '(nothing recorded)'}"
                     + ("\n\nThe play log's \"sounds:\" part lists which sounds played that second. If something "
                        "happened on screen whose sound never played (for example explosions with no boom), that "
                        "is a problem; so is a sound playing at the wrong moment or many times a second."
                        if uses_sound(job) else ""), None, "reviewer"),
                f"review {n}")
            (job.dir / f"review_{n}.md").write_text(review + "\n")
            verdict = re.findall(r"VERDICT:\s*\**\s*(PASS|FIX)", review, re.I)
            problems = plan_section(review, "Problems")
            if verdict and verdict[-1].upper() == "PASS":
                job.note("  Reviewer: PASS")
                s["phase"] = "lessons"
            elif n > r["max_review_rounds"]:
                job.note("  Reviewer still found problems, but the review rounds are used up.")
                s["unresolved"] = problems or review[-1500:]
                s["phase"] = "lessons"
            else:
                job.note("  Reviewer: problems found, sending them to the fixer")
                for line in re.findall(r"^\s*\d+[.)]\s*(.+)$", problems, re.M)[:8]:
                    s["problems"].append({"stage": "review", "found_by": "reviewer", "problem": line[:400]})
                (job.dir / "problem.txt").write_text(
                    "The reviewer read the code and the play log and found these problems:\n\n"
                    + (problems or review) + "\n\n# Play log of the last automatic test\n\n"
                    + (job.text("play_log.txt").strip() or "(nothing recorded)"))
                s["phase"], s["fix_for"], s["fixes"] = "review_fix", "review", 0
        elif phase == "lessons":
            job.note("Lesson writer: turning the problems into rules")
            found, learned = problems_text(s["problems"]), job.text(LEARNED).strip()
            lessons = call(job, settings, "lesson_writer",
                           f"# The request\n\n{job.text('request.md')}\n\n# Problems found while building it\n\n"
                           f"{found or 'None.'}\n\n"
                           + (f"# Lessons used during this game\n\nWrite the good ones down again, in general words.\n\n{learned}\n\n"
                              if learned else "") + f"# Rules we already have\n\n{rules_text(r) or 'None yet.'}",
                           "lessons")
            (job.dir / "lessons.md").write_text(lessons + "\n")
            s["lessons_checked"] = None
            for old in ("lessons_unchecked.md", "lessons_check.md"):
                (job.dir / old).unlink(missing_ok=True)
            if lessons_need_check(job, settings):
                check_lessons(job, settings)
            play_file = make_standalone(job)
            if job.multi:
                if any("soundkit" in source for source in job.files().values()):
                    shutil.copy(SOUNDKIT, job.code_dir / "soundkit.py")
                job.note(f"  The game is the folder {job.code_dir}; it starts with {job.code_path.name}.")
            elif play_file != job.code_path:
                job.note(f"  Built {play_file.name}: the game with the sound kit inside, as one file.")
                check = run_program(play_file, 3)
                if not check["passed"]:
                    job.note(f"  But that file failed its test ({check['reason']}); use {job.code_path.name} "
                             "with soundkit.py next to it instead.")
                    shutil.copy(SOUNDKIT, job.dir / "soundkit.py")
                    play_file = job.code_path
            s["play_file"] = str(play_file)
            s["phase"] = "done"
            job.save()
            write_summary(job)
            job.note(f"Done. {how_to_play(job, play_file)}")
            job.note(f"Summary: {job.dir / 'summary.md'}")
            return
        elif phase in ("done", "stuck"):
            if phase == "stuck":
                s["phase"], s["fixes"] = "fix", 0
                job.note("Retrying from the stuck point (test first).")
                result = test(job)
                if result["passed"]:
                    after_good_run(job)
                    s["lessons_due"] = None      # repaired by hand: the AI's own explanations were wrong
                else:
                    (job.dir / "problem.txt").write_text(run_report(result, r["run_seconds"]))
                job.save()
                continue
            job.note("This job is already done.")
            return
        else:
            raise Stop(f"Unknown phase '{phase}' in job.json.")
        job.save()
        if made_call and s["pause"] == "every_step" and s["phase"] not in ("done", "stuck"):
            job.note(f"Paused after this step. Continue with: python3 specialists.py continue {job.dir.name}")
            return


def needs_art(job):
    """An artist step, unless the recipe has none or the request already has drawing code."""
    request = job.text("request.md")
    has_drawing_code = "```python" in request or "```gdscript" in request or ("import tkinter" in request and "create_" in request)
    return bool(job.recipe.get("artist")) and not has_drawing_code


def make_look(job, settings):
    """The artist writes look.md; its sample is test-run in the sandbox and photographed as look.png."""
    user = (f"# The request\n\n{job.text('request.md')}\n\n# The plan\n\n{job.text('plan.md')}\n\n"
            + (SOUND_ASK if job.recipe.get("sound_kit") else "")
            + ("Sound is turned on and off with the M key in this game.\n\n" if job.godot and job.recipe.get("sound_kit") else "")
            + "Write the look reference.")
    job.note("Artist: deciding how everything looks")
    sample_path = job.dir / f"look_sample{job.ending}"
    for attempt in (1, 2):
        look = call(job, settings, "artist", user, "look" if attempt == 1 else "look, retry")
        (job.dir / "look.md").write_text(look.strip() + "\n")
        blocks = re.findall(rf"```{'(?:gdscript|gd)' if job.godot else 'python'}\n(.*?)```", plan_section(look, "Look sample") or look,
                            re.S | re.I)
        sound_problem = check_sounds(job, look) if job.recipe.get("sound_kit") else None
        if sound_problem:
            problem = reason = sound_problem
        elif not blocks:
            problem = reason = f"The answer had no ```{job.language} block with the look sample."
        else:
            sample_path.write_text(max(blocks, key=len))
            if job.godot:
                job.note("  Trying the look sample (3 seconds, in Godot)...")
                sample_path.write_text(godot_kit.tabs(sample_path.read_text()))
                result = godot_test({"main.gd": sample_path.read_text()}, "look", 3, job.dir / "sounds", job.dir / "look.png")
            else:
                result = check_code(sample_path)
            if not result:
                job.note("  Trying the look sample (3 seconds, in the sandbox)...")
                result = run_program(sample_path, 3, screenshot_to=job.dir / "look.png")
            if result["passed"]:
                job.note(f"  Artist: done. Picture of the look: {job.dir / 'look.png'}")
                return
            problem, reason = run_report(result, 3), result["reason"]
        job.note(f"  The look reference had a problem: {reason}" + (" Asking the artist again." if attempt == 1 else ""))
        user += (f"\n\n# Your last look sample did not work\n\n{problem}\n\n"
                 "Answer again in the same format, with a look sample that runs.")
    job.note("  Going on with the artist's description; its sample still doesn't run, so the builder "
             "should use the descriptions rather than copy the sample.")


SOUND_ASK = f"""# Sounds

The game also gets sound effects (and music if it suits the game), made by the team's sound kit.
Add a section to your answer, after "How each thing is drawn" and before "Look sample":

## Sounds
A ```python block with one dict called SOUNDS: every sound the game needs, in the kit's format below.
Then a list: each sound's name and the exact moment it plays. Then which key or mouse button turns
sound on and off (pick one the game doesn't use, for example M or right-click).

Keep sounds short (most under 0.4 seconds) so they don't pile up. Give the most common sounds
(shooting, moving) a lower volume. Make each sound fit its meaning: rising for good things
(jump, coin, level up), falling for bad things (hurt, game over), low noise for crashes and explosions.
Background music, if any, is one sound called "music": a tune of 2 to 8 seconds that loops,
at volume 0.3 to 0.4.

The sound kit's format:
Each sound is a list of parts {soundkit.__doc__.split("Each sound is a list of parts", 1)[1].split("Note names:", 1)[0].strip()}
Note names: C D E F G A B, optional # or b, then the octave: C4 is middle C, A4 is 440 Hz.

"""


def check_sounds(job, look):
    """Check the artist's SOUNDS and save each one as a .wav you can listen to. None when all is well."""
    sounds = sound_list(look)
    if not sounds:
        return ('The Sounds section needs a ```python block with SOUNDS = {...}, written as plain data '
                '(numbers, strings, lists and tuples only).')
    if not isinstance(sounds, dict):
        return "SOUNDS must be a dict of name: list of parts."
    folder = job.dir / "sounds"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    for name, parts in sounds.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            return f"Sound names must be simple words like jump or game_over, not {name!r}."
        try:
            soundkit.write_wav(folder / f"{name}.wav", soundkit.make_samples(name, parts))
        except soundkit.SoundError as e:
            return f"A sound in SOUNDS is written wrongly: {e}"
    return None


def how_to_play(job, play_file):
    if job.godot:
        return "Play it with the Play button in the Specialists window (or open project.godot in Godot)."
    return f"Play it with: python3 {play_file}"


def make_standalone(job):
    """One file to play: the game with the sound kit built in. Returns its path."""
    if job.godot:
        return job.code_dir / "project.godot"
    if job.multi:
        return job.code_path
    code = job.code()
    if not re.search(r"^\s*(from soundkit import|import soundkit)", code, re.M):
        return job.code_path
    kit = SOUNDKIT.read_text()
    if "\'\'\'" in kit:
        return job.code_path
    block = ("# ---------- sound kit (from Specialists; the game's own code follows) ----------\n"
             "import sys as _sys, types as _types\n"
             "_soundkit = _types.ModuleType(\"soundkit\")\n"
             "exec(compile(r\'\'\'" + kit + "\'\'\', \"soundkit.py\", \"exec\"), _soundkit.__dict__)\n"
             "_sys.modules[\"soundkit\"] = _soundkit\n"
             "# ---------- end of sound kit ----------\n")
    # Put the kit at the very top (after a #! line, the docstring and any __future__ imports). The game's
    # own import of it can be anywhere, even indented inside try:, because the kit is registered as a module.
    lines = code.splitlines(keepends=True)
    first = 0
    if lines and lines[0].startswith("#!"):
        first = 1
    try:
        tree = ast.parse(code)
        body = tree.body
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            first = max(first, body[0].end_lineno)
            body = body[1:]
        for node in body:
            if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                first = max(first, node.end_lineno)
            else:
                break
    except SyntaxError:
        pass
    standalone = "".join(lines[:first]) + block + "".join(lines[first:])
    path = job.dir / f"{job.dir.name}.py"
    path.write_text(standalone)
    return path


def first_error(output):
    lines = [l for l in output.splitlines() if re.match(r"^[A-Za-z_.]*(Error|Exception)\b", l)]
    lines = lines or [l[2:] for l in output.splitlines() if l.startswith("- ") and re.search(r"[Ll]ine \d", l)]
    return lines[0][:300] if lines else ""


def fmt_time(seconds):
    seconds = int(seconds)
    return f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"


def write_summary(job):
    s = job.state
    total = sum(st["seconds"] for st in s["steps"])
    lines = [f"# {job.dir.name}", "",
             f"- Result: **{'finished' if s['phase'] == 'done' else s['phase']}**"
             + (", reviewer still had concerns" if s.get("unresolved") else ""),
             f"- Program: `{job.code_dir if job.multi else job.code_path}`"
             + (f" ({len(job.files())} files, starts with {job.code_path.name})" if job.multi else ""),
             *([f"- {how_to_play(job, s['play_file'])}"] if s.get("play_file") else []),
             *([f"- Look picture from the artist: `{job.dir / 'look.png'}`"] if (job.dir / "look.png").exists() else []),
             *([f"- Sounds from the artist, to listen to: `{job.dir / 'sounds'}`"] if (job.dir / "sounds").exists() else []), f"- Model time: {fmt_time(total)} over {len(s['steps'])} steps, "
             f"{s.get('runs', 0)} test runs", f"- Problems found and fixed along the way: {len(s['problems'])}", "",
             "## Steps", "", "| # | Specialist | Task | Time | Tokens written |", "|---|---|---|---|---|"]
    lines += [f"| {st['step']} | {st['who']} | {st['what']} | {fmt_time(st['seconds'])} | {st['answer_tokens']:,} |"
              for st in s["steps"]]
    if s["problems"]:
        lines += ["", "## Problems", ""]
        lines += [f"- {'Review' if p['stage'] == 'review' else 'Stage ' + str(p['stage'])} ({p['found_by']}): "
                  f"{p['problem']}" + (f" `{p['error']}`" if p.get("error") else "") for p in s["problems"]]
    if s.get("unresolved"):
        lines += ["", "## Reviewer's remaining concerns", "", s["unresolved"]]
    lines += ["", "## Proposed lessons", "", job.text("lessons.md").strip() or "(none)", "",
              f"To add these to the rules, edit lessons.md if you like, then run: "
              f"`python3 specialists.py accept-lessons {job.dir.name}`"]
    (job.dir / "summary.md").write_text("\n".join(lines) + "\n")


# ---------- command line ----------

RUNNING = "running.txt"          # in a job's folder while a command works on it: the process id
STOP = "stop.txt"                # the window writes this to ask the job to stop (Windows has no Ctrl+C to send)


class Working:
    """While a job is being worked on: mark it as running, and stop safely when asked to."""

    def __init__(self, job):
        self.job = job

    def __enter__(self):
        (self.job.dir / STOP).unlink(missing_ok=True)
        (self.job.dir / RUNNING).write_text(f"{os.getpid()}\n")
        import threading
        threading.Thread(target=self.watch, daemon=True).start()
        return self

    def watch(self):
        while True:
            time.sleep(1)
            stop = self.job.dir / STOP
            if stop.exists():
                stop.unlink(missing_ok=True)
                print("\nStopped. Nothing is lost: continue later with 'continue'.", flush=True)
                self.done()
                os._exit(130)          # the step being written is lost; every finished step is saved

    def done(self):
        try:
            marker = self.job.dir / RUNNING
            if marker.read_text().strip() == str(os.getpid()):
                marker.unlink()
        except OSError:
            pass

    def __exit__(self, *exc):
        self.done()
        return False


def main(argv=None):
    p = argparse.ArgumentParser(description="Build programs with a local model, one specialist at a time.")
    p.add_argument("--settings", default=str(HOME / "settings.txt"))
    p.add_argument("--jobs", default=str(HOME / "jobs"), help="folder that holds the jobs")
    sub = p.add_subparsers(dest="command", required=True)
    n = sub.add_parser("new", help="start a new job")
    n.add_argument("name")
    n.add_argument("request", help="a text file with the request, or the request itself in quotes")
    n.add_argument("--recipe", default="tkinter_game")
    n.add_argument("--pause", choices=PAUSES)
    n.add_argument("--model", help="use this model for this job instead of the one in the settings file")
    sub.add_parser("continue", help="carry on with a job").add_argument("name")
    sub.add_parser("status", help="show jobs").add_argument("name", nargs="?")
    sub.add_parser("test", help="test a job's current program again").add_argument("name")
    sub.add_parser("accept-lessons", help="add a job's lessons to the rules").add_argument("name")
    sub.add_parser("copy-request", help="write a request that you can paste into an AI chat").add_argument("name")
    sub.add_parser("check-lessons", help="let Claude Code check a job's lessons").add_argument("name")
    u = sub.add_parser("paste-answer", help="use an answer from an AI chat, and test it")
    u.add_argument("name")
    u.add_argument("answer", help="a text file with the whole answer")
    f = sub.add_parser("fix", help="send problems you found while playing to the fixer")
    f.add_argument("name")
    f.add_argument("problems", help="a text file with the problems, or the problems themselves in quotes")
    a = p.parse_args(argv)
    jobs_dir = Path(a.jobs)
    try:
        return run_command(a, jobs_dir)
    finally:
        if a.command in ("new", "continue", "fix"):
            unload_model(load_settings(a.settings))


def run_command(a, jobs_dir):
    try:
        if a.command == "new":
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", a.name):
                raise Stop("Use only letters, numbers, - _ and . in the job name.")
            job = new_job(a.name, a.request, a.recipe, a.pause, jobs_dir)
            if a.model:
                job.state["model"] = a.model
                job.save()
            job.note(f"New job '{a.name}' using the {a.recipe} recipe (pause: {job.state['pause']})"
                     + (f", model {a.model}." if a.model else "."))
            with Working(job):
                advance(job, job_settings(job, load_settings(a.settings)))
        elif a.command == "continue":
            job = open_job(jobs_dir, a.name)
            with Working(job):
                advance(job, job_settings(job, load_settings(a.settings)))
        elif a.command == "status":
            show_status(jobs_dir, a.name)
        elif a.command == "test":
            job = open_job(jobs_dir, a.name)
            if not job.code_path.exists():
                raise Stop("This job has no program yet.")
            result = test(job)
            print(run_report(result, job.recipe["run_seconds"]))
            if result.get("kind") != "codecheck":
                print("\nPlay log (what the screen showed each second):\n" + (play_log(result["output"]) or "(none)"))
        elif a.command == "accept-lessons":
            accept_lessons(open_job(jobs_dir, a.name))
        elif a.command == "copy-request":
            print(f"Written: {write_paste_request(open_job(jobs_dir, a.name))}")
        elif a.command == "check-lessons":
            job, settings = open_job(jobs_dir, a.name), load_settings(a.settings)
            if not lessons_need_check(job, settings):
                raise Stop("There are no lessons waiting for a check.")
            with Working(job):
                return 0 if check_lessons(job, settings) else 1
        elif a.command == "paste-answer":
            job = open_job(jobs_dir, a.name)
            with Working(job):
                use_pasted_answer(job, Path(a.answer).read_text())
        elif a.command == "fix":
            job = open_job(jobs_dir, a.name)
            report_problems(job, a.problems)
            with Working(job):
                advance(job, job_settings(job, load_settings(a.settings)))
    except Stop as e:
        print(f"\n{e}")
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Nothing is lost: continue later with 'continue'.")
        return 130
    return 0


def job_settings(job, settings):
    """The settings with the job's own model, if it was started with --model."""
    return {**settings, "model": job.state["model"]} if job.state.get("model") else settings


def unload_model(settings):
    """Free the models' memory when a job ends or pauses. Ollama's memory use creeps up over many hours
    of nonstop use (it was killed for running out of memory once), and a fresh load starts clean."""
    try:
        with urllib.request.urlopen(settings["url"] + "/api/ps", timeout=10) as r:
            loaded = [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception:
        loaded = [settings["model"]]
    for model in loaded or [settings["model"]]:
        try:
            post(settings["url"] + "/api/generate", {"model": model, "keep_alive": 0}, timeout=60).close()
        except Exception:
            pass


def report_problems(job, problems):
    """Problems the person found by playing: they go to the fixer, then testing and review as usual."""
    s = job.state
    if not job.code_path.exists():
        raise Stop("This job has no program yet.")
    if s["phase"] not in ("done", "stuck"):
        raise Stop(f"This job is still in the '{s['phase']}' step. Let it finish (python3 specialists.py "
                   f"continue {job.dir.name}) before reporting problems.")
    path = Path(problems).expanduser()
    text = (path.read_text() if path.is_file() else problems).strip()
    if len(text) < 5:
        raise Stop("Describe the problems you found.")
    (job.dir / "problem.txt").write_text(
        "The person who played the game found these problems. They are certain: they saw them happen. "
        "Find the cause of each one in the code and fix it.\n\n" + text
        + "\n\n# Play log of the last automatic test\n\n" + (job.text("play_log.txt").strip() or "(nothing recorded)"))
    for line in [l.strip(" -*\t") for l in text.splitlines() if l.strip()][:8]:
        s["problems"].append({"stage": "review", "found_by": "player", "problem": line[:400]})
    s["phase"], s["fix_for"], s["fixes"], s["review_round"] = "review_fix", "review", 0, 0
    s.pop("unresolved", None)
    job.save()
    job.note(f"Problems from the player sent to the fixer: {text[:200]}")


def open_job(jobs_dir, name):
    folder = jobs_dir / name
    if not (folder / "job.json").exists():
        raise Stop(f"No job called '{name}' in {jobs_dir}.")
    return Job(folder)


def show_status(jobs_dir, name):
    folders = [jobs_dir / name] if name else sorted(p for p in jobs_dir.glob("*") if (p / "job.json").exists())
    if not folders:
        print("No jobs yet.")
    for folder in folders:
        job = open_job(jobs_dir, folder.name)
        s = job.state
        stage = f", stage {min(s['stage'] + 1, len(s['stages']))} of {len(s['stages'])}" if s["stages"] else ""
        print(f"{folder.name}: {s['phase']}{stage}, {len(s['steps'])} steps, "
              f"{fmt_time(sum(st['seconds'] for st in s['steps']))} of model time")


def accept_lessons(job):
    lessons = job.text("lessons.md").strip()
    if not lessons or "no new lessons" in lessons.lower():
        raise Stop("This job has no lessons to add.")
    if lessons_need_check(job, load_settings(SETTINGS_FILE)):
        raise Stop("These lessons haven't been checked by an online AI yet, so they were not added.\n"
                   f"Run: python3 specialists.py check-lessons {job.dir.name}")
    if not job.recipe["rules"]:
        raise Stop("This job's recipe has no rules file (add 'rules: NAME' to the recipe).")
    path = RULES / f"{job.recipe['rules']}.md"
    marker = f"<!-- lessons from job {job.dir.name} -->"
    existing = path.read_text() if path.exists() else ""
    if marker in existing:
        raise Stop("These lessons were already added.")
    path.write_text(existing.rstrip() + f"\n\n{marker}\nLessons from building '{job.dir.name}':\n\n{lessons}\n")
    print(f"Added to {path}. Future builders, fixers and reviewers will see them.")


if __name__ == "__main__":
    if os.name == "nt" and not sys.flags.utf8_mode:
        # Windows reads and writes text in its old code page unless asked; the files here are UTF-8
        sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))
    sys.exit(main())
