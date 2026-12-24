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
    python3 specialists.py training [--export FILE] [--max-chars N]  (the steps recorded for training a model)

REQUEST is a text file, or the request itself in quotes.
"""
import argparse
import ast
import datetime
import difflib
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
CHECKER = HOME / "tools" / "checker.py"
SOUNDKIT = HOME / "tools" / "soundkit.py"
sys.path.insert(0, str(HOME / "tools"))
import codecheck  # noqa: E402  (reads code without running it)
import teaching  # noqa: E402  (worked examples, and the record of every step for training)
import soundkit   # noqa: E402  (to check the artist's sound list and make preview files)
PAUSES = ("after_plan", "every_step", "none")
SETTINGS_FILE = HOME / "settings.txt"


class Stop(Exception):
    """Something the user has to sort out: printed as a message, not a traceback."""


class Unusable(Stop):
    """A specialist gave two answers in a row that couldn't be used."""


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
            "think_level": s.get("think_level", "low").lower()}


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
              "tester": r.get("tester", ""),
              "examples": r.get("examples", ""),
              "sound_kit": r.get("sound_kit", "no").lower() in ("yes", "true", "on"),
              "layout": r.get("layout", "single").lower()}
    if recipe["layout"] not in ("single", "multi", "story"):
        raise Stop(f"Recipe {name}: layout must be single, multi or story.")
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
    model = settings.get("models", {}).get(spec["file"]) or spec["model"] or settings["model"]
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
CODE_BLOCK = re.compile(r"```(?:python|py)?[ \t]*\n(.*?)\n```", re.S)


def explanation(answer):
    """The text before the first code or edit block (the model's short explanation)."""
    cut = len(answer)
    for marker in ("```", "<<<<<<<", "### FILE:", "## FILE:"):
        if marker in answer:
            cut = min(cut, answer.index(marker))
    return " ".join(answer[:cut].split())[:400]


def apply_answer(answer, code):
    """Turn a builder or fixer answer into the new program. Raises ValueError if unusable."""
    if EDIT_BLOCK.search(answer):
        if not code:
            raise ValueError("You sent SEARCH/REPLACE edit blocks, but there is no code yet.")
        code, failed = apply_edits(answer, code)
        if failed:
            raise BadEdits(code, failed)
        return code
    blocks = CODE_BLOCK.findall(answer)
    if blocks:
        return max(blocks, key=len).rstrip() + "\n"
    stripped = answer.strip()
    if stripped.startswith(("import ", "from ", "#!", '"""', "#")):
        return stripped + "\n"
    raise ValueError("Your answer contained no code: no ```python block and no SEARCH/REPLACE blocks.")


class BadEdits(ValueError):
    """Some edit blocks didn't fit the code. Keeps the program with all the others in place."""
    def __init__(self, code, failed, name=""):
        super().__init__("; ".join(f["why"] for f in failed))
        self.code, self.failed, self.name = code, failed, name


def apply_edits(answer, code):
    """Apply every edit block that fits. Returns the new program and the blocks that didn't fit."""
    failed, done = [], set()
    for i, (old, new) in enumerate(EDIT_BLOCK.findall(answer), 1):
        try:
            code = apply_edit(code, old, new, i)
            done.add((old.strip(), new.strip()))
        except ValueError as e:
            if (old.strip(), new.strip()) not in done:      # models sometimes write the same edit twice
                failed.append({"old": old, "new": new, "why": str(e)})
    return code, failed


def nearest_code(code, old, around=15):
    """The parts of the program an edit block most likely meant, each with some lines around it."""
    lines, want = code.split("\n"), [l.strip() for l in old.strip("\n").split("\n")]
    have = [l.strip() for l in lines]
    weight = {l: len(l) for l in want if l}
    size, scores = len(want), []
    for i in range(max(1, len(have) - size + 1)):
        window = have[i:i + size]
        exact = sum(weight[l] for l in set(window) & set(weight))
        scores.append((exact, -i))
    best = max(scores)[0]
    if best < max(12, sum(weight.values()) * 0.25):         # no line is the same: compare letter by letter
        text = "\n".join(want)
        scores = [(difflib.SequenceMatcher(None, text, "\n".join(have[i:i + size]), autojunk=False).ratio(), -i)
                  for i in range(max(1, len(have) - size + 1))]
        best = max(scores)[0]
    parts = []
    for score, i in sorted(scores, reverse=True):
        i = -i
        if score < best * 0.95 or len(parts) == 3:
            break
        if all(abs(i - j) > size for j in parts):
            parts.append(i)
    return [(max(0, i - around) + 1, "\n".join(lines[max(0, i - around):i + size + around])) for i in sorted(parts)]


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
    # Small models sometimes write "Stage -4" or "Stage #2": the stages are counted in order, so the slip doesn't matter
    parts = re.split(r"^#{1,3}\s*\**\s*Stage\s*[-–#]?\s*(\d+)\**\s*[:.\-–]?\s*\**\s*(.*?)\**\s*$", plan, flags=re.M | re.I)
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


def sandbox_command(bwrap, display, work, tool, args):
    """Run one of our tools on a scratch copy of the program: no network, and none of your files."""
    socket = f"/tmp/.X11-unix/X{display}"
    return [bwrap, "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent",
            "--new-session", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
            "--setenv", "HOME", "/tmp", "--setenv", "DISPLAY", f":{display}",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64", "--ro-bind-try", "/etc/fonts", "/etc/fonts",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", "/tmp/.X11-unix",
            "--bind", socket, socket, "--bind", str(work), "/workspace",
            "--ro-bind", str(tool), f"/{Path(tool).name}", "--chdir", "/workspace",
            "--", "/usr/bin/python3", "-I", "-B", f"/{Path(tool).name}", *args]


def run_checks(code_path, checks):
    """Play the program in the sandbox and see whether what must be true is true (tools/checker.py).
    checks is {name: source of a check}. Returns {name: (PASS, FAIL or BROKEN, what happened)}."""
    bwrap, xvfb = shutil.which("bwrap"), find_xvfb()
    if not checks or not bwrap or not xvfb:
        return {}
    with tempfile.TemporaryDirectory(prefix="specialists_check_") as tmp:
        work = Path(tmp) / "workspace"
        work.mkdir()
        shutil.copy(code_path, work / Path(code_path).name)
        if "soundkit" in Path(code_path).read_text():
            shutil.copy(SOUNDKIT, work / "soundkit.py")
        for name, source in checks.items():
            (work / f"{name}.py").write_text(source)
        display, xproc = start_xvfb(xvfb)
        try:
            output = subprocess.run(
                sandbox_command(bwrap, display, work, CHECKER, [f"/workspace/{Path(code_path).name}",
                                                               *(f"/workspace/{name}.py" for name in checks)]),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=60 + 50 * len(checks)).stdout.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            output = ""
        finally:
            stop_xvfb(display, xproc)
    if "CHECKER: not isolated" in output:
        raise Stop("The sandbox isn't isolating the program from your files, so testing was stopped.")
    found = {m[0]: (m[1], m[2].strip()) for m in
             re.findall(r"^CHECKER: (\w+) (PASS|FAIL|BROKEN)\n(.*?)^CHECKER: end$", output, re.M | re.S)}
    return {name: found.get(name, ("BROKEN", "The check gave no result. " + output[-500:])) for name in checks}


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
        cmd = sandbox_command(bwrap, display, work, HARNESS, [f"/workspace/{name}", str(seconds), "focus"])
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
    if result.get("kind") == "checks":
        return (f"The program was started and played by automatic checks.\nResult: {result['reason']}\n\n"
                + result["output"].split("\n\nHARNESS: ")[0])
    if result.get("kind") == "codecheck":
        return ("The code was read by an automatic checker (it was not run, because these mistakes would "
                f"crash it when the lines are reached).\nResult: {result['reason']}\n\n"
                f"Mistakes found:\n{result['output']}")
    out = "\n".join(l for l in result["output"].splitlines() if not l.startswith("HARNESS: ")
                    or "callback error" in l)
    first = out.find("Traceback")
    detail = out[first:first + 3000] if first >= 0 else out[-3000:]
    more = out.count("Traceback") - 1
    return (f"The program was started and mouse and keyboard input was simulated for {seconds:.0f} seconds.\n"
            f"Result: {result['reason']}\n\nError output:\n{detail.strip() or '(none)'}"
            + (f"\n\n({more} more error(s) after this one, not shown.)" if more > 0 else ""))


# ---------- jobs ----------

class Job:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.state_file = self.dir / "job.json"
        self.state = json.loads(self.state_file.read_text())
        self.recipe = load_recipe(self.state["recipe"])
        self.multi = self.recipe["layout"] == "multi"
        self.code_dir = self.dir / "game" if self.multi else self.dir
        self.code_path = self.code_dir / self.recipe["output_file"]      # the file that starts the program
        self.pending = []          # builder and fixer steps waiting for the test result (for the training record)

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
        return {p.name: p.read_text() for p in sorted(self.code_dir.glob("*.py")) if p.name != "soundkit.py"}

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
    job.state["step"] += 1
    n = job.state["step"]
    live = job.dir / LIVE
    live.write_text(f"# {spec['name']}: {label}\n\n(reading what it was given...)\n")
    answer, stats = ask({**settings, "live": live}, spec, system, user, f"{spec['name']} ({label})")
    (job.dir / "log").mkdir(exist_ok=True)
    (job.dir / "log" / f"{n:02d}_{spec['file']}.md").write_text(
        f"# Step {n}: {spec['name']}: {label}\n\n{json.dumps(stats)}\n\n## Instructions\n\n{system}\n\n"
        f"## Sent\n\n{user}\n\n## Answer\n\n{answer}\n")
    job.state["steps"].append({"step": n, "who": spec["name"], "what": label, **stats})
    if role in teaching.RECORDED_ROLES:
        model = settings.get("models", {}).get(spec["file"]) or spec["model"] or settings["model"]
        stage = job.state.get("stage")
        job.pending.append(teaching.record(job.dir.name, role, label, model, system, user, answer,
                                           stage + 1 if isinstance(stage, int) else None))
        if stats["cut_off"]:
            job.pending[-1]["result"] = "unusable"
    if stats["cut_off"]:
        job.note(f"  Note: the answer hit the {spec['max_output']:,}-token limit and was cut off.")
    return answer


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


def look_text(job):
    look = job.text("look.md").strip()
    if not look:
        return ""
    text = (f"# Look reference from the artist\n\nDraw everything exactly like this: same shapes, sizes and "
            f"colours. You may copy its drawing functions into the program.\n\n{look}\n\n")
    if uses_sound(job):
        text += SOUND_KIT_USE + "\n\n"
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


def worked_examples(job, task, role):
    """Matching worked examples for the builder and fixer (the recipe's 'examples' line names the set)."""
    if role not in ("builder", "fixer") or not job.recipe.get("examples"):
        return ""
    text = teaching.examples_text(job.recipe["examples"], task)
    if text:
        names = re.findall(r"^## .+ \((\w+\.py)\)$", text, re.M)
        job.note(f"  Worked examples sent: {', '.join(names)}")
    return text


def code_message(job, extra, focus=None, role="builder"):
    if job.multi:
        return multi_code_message(job, extra, focus, role)
    code = job.code()
    return (f"# The request\n\n{job.text('request.md')}\n\n# The plan\n\n{job.text('plan.md')}\n\n"
            f"{look_text(job)}{worked_examples(job, extra, role)}{extra}\n\n"
            + (f"# Current code ({job.recipe['output_file']})\n\n```python\n{code}```" if code
               else "# Current code\n\nThere is no code yet. Write the complete file."))


MAX_REPAIRS = 4        # with more edits than this that don't fit, the whole answer is asked for again


def repair_edits(job, settings, role, bad, label):
    """Ask again for only the edits that didn't fit the code, one at a time. The model gets the edit and the code
    near it, not the whole program: reading the whole program takes most of the time. Returns the new program."""
    code = bad.code
    if len(bad.failed) > MAX_REPAIRS:
        raise bad
    task = job.text("problem.txt").split("# Play log of the last automatic test")[0].strip() if role == "fixer" else ""
    for k, edit in enumerate(bad.failed, 1):
        old, new, why = edit["old"], edit["new"], edit["why"]
        for attempt in (1, 2):
            job.note(f"  Asking again for only that edit ({k} of {len(bad.failed)})"
                     + (", second try" if attempt == 2 else ""))
            places = "\n\n".join(f"From line {n}:\n```python\n{part}\n```" for n, part in nearest_code(code, old))
            answer = call(job, settings, role, (
                (f"# The problem you were fixing\n\n{task}\n\n" if task else "")
                + f"# One edit to correct{' in ' + bad.name if bad.name else ''}\n\nYour other edits are in the program. "
                f"This one could not be used. {why}\n\n<<<<<<< SEARCH\n{old}\n=======\n{new}\n>>>>>>> REPLACE\n\n"
                f"# The program now, near that place (not the whole program)\n\n{places}\n\n"
                "# What to answer\n\nOnly this edit again, as one SEARCH/REPLACE block whose SEARCH lines are copied exactly "
                "from the code above and fit only one place. Never write out the whole program. "
                "If the program already has this change, answer only: ALREADY DONE"), f"{label}, one edit again")
            if not EDIT_BLOCK.search(answer):
                if not re.search(r"^\W*ALREADY DONE\W*$", answer, re.M):
                    mark_unusable(job)
                if re.search(r"^\W*ALREADY DONE\W*$", answer, re.M):
                    job.note(f"  The {role} says that change is already in the program.")
                    break
                why = "Your last answer had no SEARCH/REPLACE block."
                continue
            code, failed = apply_edits(answer, code)
            if not failed:
                break
            mark_unusable(job)
            old, new, why = failed[0]["old"], failed[0]["new"], failed[0]["why"]
        else:
            raise Unusable(f"The {role} could not correct an edit that doesn't fit the code. See the log folder.")
    return code


def mark_unusable(job, which=-1):
    """The last recorded answer couldn't be used: keep it out of the good training examples."""
    if job.pending:
        job.pending[which]["result"] = "unusable"


def answer_again(has_code):
    return ("Answer again with SEARCH/REPLACE edit blocks. Only if most of the program changes, send the complete file in "
            "one ```python block." if has_code else "Answer again with the complete file in one ```python block.")


def use_code(job, settings, role, user, label, focus=None):
    """Ask the builder or fixer for code and apply it; one retry if the answer is unusable."""
    teaching.settle(job.pending, "not tested")        # steps from before that never reached a test
    if job.multi:
        return use_multi_code(job, settings, role, user, label, focus)
    for attempt in (1, 2):
        answer = call(job, settings, role, user, label if attempt == 1 else label + ", retry")
        wrong = CHECK_WRONG.search(answer)
        if wrong and job.state.get("fix_for") == "checks" and not EDIT_BLOCK.search(answer) and not CODE_BLOCK.search(answer):
            raise CheckWrong(wrong.group(1).strip()[:300])
        try:
            try:
                new_code = apply_answer(answer, job.code())
            except BadEdits as bad:
                job.note(f"  {bad}")
                mark_unusable(job)
                new_code = repair_edits(job, settings, role, bad, label)
            break
        except ValueError as e:
            job.note(f"  The answer couldn't be used: {e}")
            mark_unusable(job)
            if attempt == 2:
                raise Unusable(f"The {role} twice gave an answer that couldn't be used. See the log folder.")
            user += (f"\n\n# Your last answer could not be used\n\n{e}\n"
                     + answer_again(bool(job.code())))
    old = job.code()
    if old:
        versions = job.dir / "versions"
        versions.mkdir(exist_ok=True)
        (versions / f"{job.state['step']:02d}_before_{role}.py").write_text(old)
    job.code_path.write_text(new_code)
    return explanation(answer)


# ---------- programs made of several files ----------

FILE_HEADER = re.compile(r"^#{2,4}\s*FILE:\s*`?([A-Za-z_][A-Za-z0-9_]*\.py)`?\s*$", re.M)
NEED_FILES = re.compile(r"NEED FILES?:\s*(.+)", re.I)


def outline(name, source):
    """A short map of one file: its classes, methods, functions and settings, made by reading the code."""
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
    for name in re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*\.py)\b", plan_section(job.text("plan.md"), "Files")):
        if name not in found and name != "soundkit.py":
            found.append(name)
    return found


def stage_files(job, stage):
    """The files a stage works on: from its 'Files:' line, else every planned file."""
    if not job.multi:
        return None
    m = re.search(r"^\s*\**Files?\**\s*:\s*(.+)$", stage["text"], re.M | re.I)
    listed = re.findall(r"([A-Za-z_][A-Za-z0-9_]*\.py)", m.group(1)) if m else []
    return [f for f in listed if f != "soundkit.py"] or planned_files(job) or [job.code_path.name]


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
    settings_context = load_settings(SETTINGS_FILE)["context"] if SETTINGS_FILE.exists() else 32768
    spec = load_specialist(job.recipe[role])
    room_tokens = settings_context - spec["max_output"] - 2500 - (len(rules_text(job.recipe))
                                                                    + len(spec["instructions"])) // 3
    return max(6000, room_tokens * 3 - len(job.text("plan.md")) - len(job.text("request.md"))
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
    parts = [f"# The request\n\n{job.text('request.md')}\n\n# The plan\n\n{job.text('plan.md')}\n\n"
             f"{look_text(job)}{worked_examples(job, extra, role)}{extra}\n\n# The program\n\nIt is made of several files in one folder and starts "
             f"with {job.code_path.name}. Files import each other by name (for example `from board import Board`)."]
    if not files:
        parts.append("There is no code yet.")
    if outlined:
        parts.append("## Outline of the other files (shown in short: what each one has)\n\n"
                     + "\n\n".join(outline(n, files[n]) for n in outlined))
    for name in shown:
        parts.append(f"### FILE: {name}\n```python\n{files[name].rstrip()}\n```")
    if missing and role != "reviewer":
        parts.append("Files the plan lists for this work that don't exist yet (write them in full): "
                     + ", ".join(missing))
    if role != "reviewer" and outlined:
        parts.append("To change a file that is only outlined above, first ask for it: answer with only the line "
                     "NEED FILES: name.py (one or more names) and you will be sent it in full.")
    return "\n\n".join(parts)


def apply_multi_answer(answer, files, repair=None):
    """Split an answer into '### FILE: name.py' parts and apply each. Returns {name: new source}.
    repair is called with the edits of an existing file that didn't fit, and returns that file's new source."""
    heads = list(FILE_HEADER.finditer(answer))
    if not heads:
        if EDIT_BLOCK.search(answer) or CODE_BLOCK.search(answer):
            raise ValueError("Put a line '### FILE: name.py' before the code or edit blocks of each file, "
                             "so it's clear which file they belong to.")
        raise ValueError("Your answer contained no code: no '### FILE: name.py' parts with a ```python block "
                         "or SEARCH/REPLACE blocks.")
    changed = {}
    for i, head in enumerate(heads):
        name = head.group(1)
        part = answer[head.end():heads[i + 1].start() if i + 1 < len(heads) else len(answer)]
        current = changed.get(name, files.get(name, ""))
        try:
            changed[name] = apply_answer(part, current)
        except BadEdits as bad:
            bad.name = name
            if not repair:
                raise ValueError(f"{name}: {bad}") from None
            changed[name] = repair(bad)
        except ValueError as e:
            if "SEARCH text was not found" in str(e) and name not in files:
                raise ValueError(f"{name}: there is no such file yet, so write it in full in a ```python block.")
            raise ValueError(f"{name}: {e}") from None
    return changed


def use_multi_code(job, settings, role, user, label, focus):
    """The builder or fixer for a multi-file program: it may ask for files first, then sends edits per file."""
    focus = list(focus or [])
    asked = 0
    attempt = 1
    while True:
        answer = call(job, settings, role, user, label if attempt == 1 and not asked else label + ", again")
        first_answer = len(job.pending) - 1
        wanted = NEED_FILES.search(answer)
        if wanted and not FILE_HEADER.search(answer) and asked < 2:
            names = [n for n in re.findall(r"([A-Za-z_][A-Za-z0-9_]*\.py)", wanted.group(1))
                     if n in job.files() and n not in focus]
            if names:
                if job.pending:
                    job.pending[-1]["result"] = "asked for files"
                asked += 1
                focus += names
                job.note(f"  The {role} asked to see {', '.join(names)} in full.")
                user = code_message(job, _extra_of(user), focus, role)
                continue
        try:
            def repair(bad):
                job.note(f"  {bad.name}: {bad}")
                mark_unusable(job, first_answer)
                return repair_edits(job, settings, role, bad, label)
            changed = apply_multi_answer(answer, job.files(), repair)
            break
        except ValueError as e:
            job.note(f"  The answer couldn't be used: {e}")
            mark_unusable(job)
            if attempt == 2:
                raise Unusable(f"The {role} twice gave an answer that couldn't be used. See the log folder.")
            attempt += 1
            user += (f"\n\n# Your last answer could not be used\n\n{e}\n"
                     "Answer again. Before each file's code write a line '### FILE: name.py', then either "
                     "SEARCH/REPLACE edit blocks for that file or the complete file in one ```python block.")
    if job.files():
        snapshot = job.dir / "versions" / f"{job.state['step']:02d}_before_{role}"
        snapshot.mkdir(parents=True, exist_ok=True)
        for name, source in job.files().items():
            (snapshot / name).write_text(source)
    job.code_dir.mkdir(parents=True, exist_ok=True)
    for name, source in changed.items():
        (job.code_dir / name).write_text(source)
    job.note(f"  Changed: {', '.join(changed)}")
    return explanation(answer)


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


def test(job):
    seconds = job.recipe["run_seconds"]
    result = check_project(job) if job.multi else check_code(job.code_path)
    if result:
        job.note("  Code check: " + result["reason"])
        teaching.settle(job.pending, "failed", result["reason"])
        (job.dir / "last_test.txt").write_text(f"FAILED: {result['reason']}\n\n{result['output']}")
        return result
    job.note(f"  Testing the program ({seconds:.0f} seconds of simulated play, in the sandbox)...")
    result = run_program(job.code_path, seconds, screenshot_to=job.dir / "screenshot.png",
                         project_dir=job.code_dir if job.multi else None)
    log = play_log(result["output"])
    (job.dir / "play_log.txt").write_text(log + "\n" if log else "(nothing recorded)\n")
    if result["passed"]:
        result = still_true(job, result)
    job.state["runs"] = job.state.get("runs", 0) + 1
    teaching.settle(job.pending, "passed" if result["passed"] else "failed", result["reason"])
    (job.dir / "last_test.txt").write_text(f"{'PASSED' if result['passed'] else 'FAILED'}: "
                                           f"{result['reason']}\n\n{result['output']}")
    job.note(f"  {'Passed' if result['passed'] else 'Failed'}: {result['reason']}")
    return result


def after_good_run(job):
    s = job.state
    s["fixes"] = 0
    if s["fix_for"] in ("review", "checks"):
        next_problem(job)
    elif checks_to_write(job):
        s["phase"] = "checks"
    else:
        next_stage(job)


def next_stage(job):
    s = job.state
    s["stage"] += 1
    s["phase"], s["fix_for"], s["fixes"] = "build" if s["stage"] < len(s["stages"]) else "review", "stage", 0


# ---------- what must be true: checks that play the game ----------
#
# The planner lists what must be true, and in which stage. After each stage the tester writes one small check for
# each of them, and tools/checker.py plays the game with it. job.state["checks"] has one entry for each:
# {"stage", "text", "code", "status"}. Status: "new" (not run yet), "true", "false" (waiting for the fixer),
# "broken" (the check itself fails: write it again), "dropped" (no usable check) or "unfixed".

MUST_BE_TRUE = re.compile(r"^\s*\d+[.)]\s*\W*Stage\s*(\d+)\W+(.+)$", re.M | re.I)


def must_be_true(plan):
    """The plan's "Must be true" list as [(stage number, statement)]."""
    return [(int(n), text.strip().strip("*").strip()) for n, text in MUST_BE_TRUE.findall(plan_section(plan, "Must be true"))]


def checks_to_write(job):
    """The checks the tester still has to write for the stages built so far. Returns their numbers."""
    s = job.state
    if not job.recipe.get("tester") or job.multi or os.name == "nt" or not s["stages"]:
        return []
    checks, last = s.setdefault("checks", {}), len(s["stages"])
    if not checks:
        for i, (stage, text) in enumerate(must_be_true(job.text("plan.md")), 1):
            checks[str(i)] = {"stage": min(max(stage, 1), last), "text": text, "code": "", "status": "new"}
    return [i for i, c in checks.items() if c["stage"] <= s["stage"] + 1
            and (c["status"] == "broken" or (c["status"] == "new" and not c["code"]))]


def play_checks(job, names):
    checks = job.state["checks"]
    found = run_checks(job.code_path, {f"check_{i}": checks[i]["code"] for i in names if checks[i]["code"]})
    return {name[6:]: result for name, result in found.items()}


def still_true(job, result):
    """Play the checks after a good test run. What was true must still be true, and so must what is being fixed now."""
    s = job.state
    checks = s.get("checks", {})
    known = [i for i, c in checks.items() if c["status"] in ("true", "false")]
    if not known or not job.recipe.get("tester"):
        return result
    now = s["todo_checks"][0] if s["fix_for"] == "checks" and s.get("todo_checks") else None
    job.note(f"  Playing the game to check {len(known)} thing(s) that must be true...")
    wrong = []
    for i, (verdict, detail) in play_checks(job, known).items():
        c = checks[i]
        c["seen"] = detail
        if verdict == "PASS":
            c["status"] = "true"
        elif verdict == "BROKEN" and i != now:
            c["status"] = "broken"               # the program changed under it: written again after the next stage
        elif c["status"] == "true" or i == now:
            wrong.append((i, detail))
    if not wrong:
        return result
    return {**result, "passed": False, "kind": "checks",
            "reason": f"{len(wrong)} thing(s) that must be true are not: " + "; ".join(checks[i]["text"] for i, _ in wrong),
            "output": "\n\n".join(check_report(checks[i], detail) for i, detail in wrong) + "\n\n" + result["output"]}


def check_report(check, detail):
    return (f"This must be true: {check['text']}\nBut when the game was played: {detail}\n\n"
            f"The check that played it:\n\n```python\n{check['code'].strip()}\n```")


CHECK_PART = re.compile(r"^#+\s*CHECK\s*(\d+)[^\n]*\n(.*?)(?=^#+\s*CHECK\s*\d+|\Z)", re.M | re.S | re.I)


def write_checks(job, settings):
    """The tester writes the checks for this stage, and they are played. Whatever isn't true goes to the fixer."""
    s = job.state
    wanted, notes = checks_to_write(job), {}          # also makes the list the first time
    checks = s.setdefault("checks", {})
    for attempt in (1, 2):
        if not wanted:
            break
        job.note(f"Tester: stage {s['stage'] + 1}: {'writing' if attempt == 1 else 'correcting'} {len(wanted)} check(s)")
        ask_for = "\n\n".join(f"CHECK {i}: {checks[i]['text']}" + notes.get(i, "") for i in wanted)
        answer = call(job, settings, "tester",
                      f"# The plan\n\n{job.text('plan.md')}\n\n# The game so far (stage {s['stage'] + 1} of "
                      f"{len(s['stages'])} is built)\n\n```python\n{job.code()}```\n\n"
                      f"# Write these checks\n\n{ask_for}", f"checks, stage {s['stage'] + 1}")
        for i, part in CHECK_PART.findall(answer):
            block = CODE_BLOCK.search(part)
            if i in wanted and block and "def check(" in block.group(1):
                checks[i].update(code=block.group(1) + "\n", status="new")
        for i in wanted:
            if checks[i]["status"] != "new":
                checks[i]["code"] = ""
        for i, (verdict, detail) in play_checks(job, wanted).items():
            checks[i]["status"] = {"PASS": "true", "FAIL": "false"}.get(verdict, "broken")
            checks[i]["seen"] = detail
            notes[i] = (f"\nYour last check for this one has a mistake of its own:\n```python\n{checks[i]['code']}```\n{detail}"
                        if verdict == "BROKEN" else f"\n{detail}")
        wanted = [i for i in wanted if not checks[i]["code"] or checks[i]["status"] == "broken"]
    for i in wanted:
        checks[i].update(status="dropped")
        job.note(f"  No usable check for: {checks[i]['text']}")
    (job.dir / "checks").mkdir(exist_ok=True)
    for i, c in checks.items():
        if c["code"]:
            (job.dir / "checks" / f"check_{i}.py").write_text(f"# Must be true: {c['text']}\n{c['code']}")
    here = [i for i, c in checks.items() if c["stage"] <= s["stage"] + 1]
    false = [i for i in here if checks[i]["status"] == "false"]
    job.note(f"  Must be true: {sum(checks[i]['status'] == 'true' for i in here)} of {len(here)} are"
             + "".join(f"\n    NOT TRUE: {checks[i]['text']}" for i in false))
    if not false:
        next_stage(job)
        return
    for i in false:
        s["problems"].append({"stage": s["stage"] + 1, "found_by": "tester", "problem": checks[i]["text"]})
    s["todo_checks"] = list(false)
    set_problems(job, [check_report(checks[i], checks[i]["seen"]) for i in false],
                 "The game was played by an automatic check, and this was not true. Find the cause in the game's code and "
                 "fix it. You can't change the check. Only if the game is right and the check itself is wrong, answer "
                 "with one line and no code: CHECK WRONG: the reason", "checks")


class CheckWrong(Stop):
    """The fixer says the check is mistaken, not the game."""


CHECK_WRONG = re.compile(r"^\W*CHECK WRONG\W+(.+)", re.M)


# ---------- one problem at a time ----------

BEFORE_FIX = "before_fix.json"     # the program as it was before the problem being fixed now


def split_problems(text):
    """A numbered list as separate problems, each with the lines that belong to it. Anything else is one problem."""
    parts = re.split(r"^(?=\d{1,2}[.)]\s)", text.strip(), flags=re.M)
    items = [re.sub(r"^\d{1,2}[.)]\s+", "", part).strip() for part in parts[1:]]
    items = [item for item in items if item]
    if not items:
        return [text.strip()]
    intro = parts[0].strip()
    return [f"{intro}\n\n{item}" if intro else item for item in items]


def start_problem(job):
    """Write problem.txt for the first problem still on the list, and remember the program as it is now."""
    s = job.state
    (job.dir / "problem.txt").write_text(
        f"{s['todo_from']}\n\n{s['todo'][0]}\n\nFix only this one problem. Any others are handled separately."
        "\n\n# Play log of the last automatic test\n\n" + (job.text("play_log.txt").strip() or "(nothing recorded)"))
    (job.dir / BEFORE_FIX).write_text(json.dumps(job.files()))
    s["phase"], s["fix_for"], s["fixes"] = "review_fix", s.get("todo_kind", "review"), 0


def set_problems(job, problems, said_by, kind="review"):
    """Put problems (a list, or a text with a numbered list) in line for the fixer, which gets them one by one."""
    job.state["todo"] = split_problems(problems) if isinstance(problems, str) else list(problems)
    job.state["todo_from"], job.state["todo_kind"] = said_by, kind
    job.state["todo_total"] = len(job.state["todo"])
    start_problem(job)


def next_problem(job):
    """The first problem on the list is dealt with: go on with the next one, or to the review after the last.
    After what wasn't true in a stage comes the next stage."""
    s = job.state
    s["todo"] = s.get("todo", [])[1:]
    if s["fix_for"] == "checks":                    # one fix often makes several things true
        checks = s["checks"]
        s["todo_checks"] = [i for i in s["todo_checks"][1:] if checks[i]["status"] == "false"]
        s["todo"] = [check_report(checks[i], checks[i]["seen"]) for i in s["todo_checks"]]
    if s["todo"]:
        start_problem(job)
    elif s["fix_for"] == "checks":
        (job.dir / BEFORE_FIX).unlink(missing_ok=True)
        next_stage(job)
    else:
        s["phase"], s["fixes"] = "review", 0
        (job.dir / BEFORE_FIX).unlink(missing_ok=True)


def skip_problem(job, why):
    """Put the program back as it was before this problem, note the problem as not fixed, and go on."""
    s = job.state
    before = json.loads(job.text(BEFORE_FIX) or "{}")
    if before:
        for name in job.files():
            if name not in before:
                (job.code_dir / name).unlink()
        for name, source in before.items():
            (job.code_dir / name).write_text(source)
    job.note(f"  Not fixed: {why} The program is back as it was before this problem; going on without it.")
    what = s["todo"][0]
    if s["fix_for"] == "checks":
        check = s["checks"][s["todo_checks"][0]]
        check["status"], what = "unfixed", check["text"]
    s["unresolved"] = (s.get("unresolved", "") + f"\n\n- Not fixed: {what}").strip()
    next_problem(job)


def advance(job, settings):
    """Carry the job forward until it pauses, gets stuck or is done."""
    s, r = job.state, job.recipe
    if r["layout"] == "story":
        import story_maker
        story_maker.advance(job, settings)
        return
    while True:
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
            said = use_code(job, settings, "builder", code_message(
                job, f"# Build now: stage {i + 1} of {len(stages)}: {st['title']}\n\n{st['text']}", focus),
                f"stage {i + 1}", focus)
            job.note(f"  Builder: {said}" if said else "  Builder: done")
            result = test(job)
            if result["passed"]:
                after_good_run(job)
            else:
                s["phase"], s["fix_for"], s["fixes"] = "fix", "stage", 0
                s["problems"].append({"stage": i + 1, "found_by": "test", "problem": result["reason"],
                                      "error": first_error(result["output"])})
                (job.dir / "problem.txt").write_text(run_report(result, r["run_seconds"]))
        elif phase == "checks":
            write_checks(job, settings)
        elif phase in ("fix", "review_fix"):
            one_by_one = s["fix_for"] in ("review", "checks") and bool(s.get("todo"))
            if phase == "fix" and s["fixes"] >= r["max_fixes"] and one_by_one:
                skip_problem(job, f"the program still fails after {r['max_fixes']} more fixes.")
                job.save()
                continue
            if phase == "fix" and s["fixes"] >= r["max_fixes"]:
                s["phase"] = "stuck"
                job.save()
                job.note(f"Stuck: the program still fails after {r['max_fixes']} fixes. The problem is in "
                         f"{job.dir / 'problem.txt'}. You can fix {job.code_path.name} yourself and run: "
                         f"python3 specialists.py continue {job.dir.name}")
                return
            where = (f"stage {s['stage'] + 1}" if s["fix_for"] == "stage" and phase == "fix"
                     else f"stage {s['stage'] + 1}, what must be true" if s["fix_for"] == "checks"
                     else f"review round {s['review_round']}" if s["review_round"] else "problems from the player")
            s["fixes"] += phase == "fix"
            if one_by_one:
                where += f", problem {s['todo_total'] - len(s['todo']) + 1} of {s['todo_total']}"
            job.note(f"Fixer: {where}" + (f", attempt {s['fixes']}" if phase == "fix" else "")
                     + (f": {' '.join(s['todo'][0].split())[:120]}" if one_by_one and phase == "review_fix" else ""))
            focus = problem_files(job, job.text("problem.txt"))
            try:
                said = use_code(job, settings, "fixer", code_message(
                    job, f"# Problems to fix\n\n{job.text('problem.txt')}", focus, "fixer"), f"fix, {where}", focus)
            except CheckWrong as e:
                check = s["checks"][s["todo_checks"][0]]
                check["status"] = "dropped"
                job.note(f"  Fixer: the check is wrong, not the game: {e}")
                s["unresolved"] = (s.get("unresolved", "") + f"\n\n- Please look at this while playing: {check['text']} "
                                   f"The automatic check said no, the fixer said the check is wrong: {e}").strip()
                next_problem(job)
                job.save()
                if s["pause"] == "every_step":
                    job.note(f"Paused after this step. Continue with: python3 specialists.py continue {job.dir.name}")
                    return
                continue
            except Unusable:
                if not one_by_one:
                    raise
                skip_problem(job, "the fixer twice gave an answer that couldn't be used.")
                job.save()
                if s["pause"] == "every_step":
                    job.note(f"Paused after this step. Continue with: python3 specialists.py continue {job.dir.name}")
                    return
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
                s["phase"], s["fix_for"] = "fix", s["fix_for"] if phase == "fix" or one_by_one else "review"
                s["problems"].append({"stage": "review" if s["fix_for"] == "review" else s["stage"] + 1,
                                      "found_by": "test", "problem": result["reason"],
                                      "error": first_error(result["output"])})
                (job.dir / "problem.txt").write_text(
                    run_report(result, r["run_seconds"])
                    + (f"\n\n# What was being fixed when this went wrong\n\n{s['todo'][0]}" if one_by_one else ""))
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
                s["unresolved"] = (s.get("unresolved", "") + "\n\n" + (problems or review[-1500:])).strip()
                s["phase"] = "lessons"
            else:
                job.note("  Reviewer: problems found, sending them to the fixer")
                for line in re.findall(r"^\s*\d+[.)]\s*(.+)$", problems, re.M)[:8]:
                    s["problems"].append({"stage": "review", "found_by": "reviewer", "problem": line[:400]})
                set_problems(job, problems or review,
                             "The reviewer read the code and the play log and found this problem. If the code shows that "
                             "the reviewer is mistaken, make the smallest harmless edit (a comment) and say so.")
        elif phase == "lessons":
            job.note("Lesson writer: turning the problems into rules")
            found = "\n".join(
                f"- Stage {p['stage']}, found by {p['found_by']}: {p['problem']}"
                + (f"\n  Error: {p['error']}" if p.get("error") else "")
                + "".join(f"\n  Fix: {f}" for f in p.get("fixes", []) if f) for p in s["problems"])
            lessons = call(job, settings, "lesson_writer",
                           f"# The request\n\n{job.text('request.md')}\n\n# Problems found while building it\n\n"
                           f"{found or 'None.'}\n\n# Rules we already have\n\n{rules_text(r) or 'None yet.'}",
                           "lessons")
            (job.dir / "lessons.md").write_text(lessons + "\n")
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
            job.note(f"Done. Play it with: python3 {play_file}")
            job.note(f"Summary: {job.dir / 'summary.md'}")
            return
        elif phase in ("done", "stuck"):
            if phase == "stuck":
                s["phase"], s["fixes"] = "fix", 0
                job.note("Retrying from the stuck point (test first).")
                result = test(job)
                if result["passed"]:
                    after_good_run(job)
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
    has_drawing_code = "```python" in request or ("import tkinter" in request and "create_" in request)
    return bool(job.recipe.get("artist")) and not has_drawing_code


def make_look(job, settings):
    """The artist writes look.md; its sample is test-run in the sandbox and photographed as look.png."""
    user = (f"# The request\n\n{job.text('request.md')}\n\n# The plan\n\n{job.text('plan.md')}\n\n"
            + (SOUND_ASK if job.recipe.get("sound_kit") else "") + "Write the look reference.")
    job.note("Artist: deciding how everything looks")
    sample_path = job.dir / "look_sample.py"
    for attempt in (1, 2):
        look = call(job, settings, "artist", user, "look" if attempt == 1 else "look, retry")
        (job.dir / "look.md").write_text(look.strip() + "\n")
        blocks = re.findall(r"```python\n(.*?)```", plan_section(look, "Look sample") or look, re.S)
        sound_problem = check_sounds(job, look) if job.recipe.get("sound_kit") else None
        if sound_problem:
            problem = reason = sound_problem
        elif not blocks:
            problem = reason = "The answer had no ```python block with the look sample."
        else:
            sample_path.write_text(max(blocks, key=len))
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


def make_standalone(job):
    """One file to play: the game with the sound kit built in. Returns its path."""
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
             *([f"- Play it: `python3 {s['play_file']}`"] if s.get("play_file") else []),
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
    t = sub.add_parser("training", help="show the recorded steps, or export the good ones for training a model")
    t.add_argument("--export", metavar="FILE", help="write the passed steps to FILE as chat examples (.jsonl)")
    t.add_argument("--max-chars", type=int, default=0,
                   help="leave out steps longer than this many characters (a small graphics card needs short ones)")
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
        elif a.command == "training":
            print(teaching.summary())
            if a.export:
                written, skipped = teaching.export(a.export, a.max_chars)
                print(f"Wrote {written} good step(s) to {a.export}"
                      + (f"; left out {skipped} longer than {a.max_chars:,} characters." if skipped else "."))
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
    for line in [l.strip(" -*\t") for l in text.splitlines() if l.strip()][:8]:
        s["problems"].append({"stage": "review", "found_by": "player", "problem": line[:400]})
    s["review_round"] = 0
    s.pop("unresolved", None)
    set_problems(job, text, "The person who played the game found this problem. They are certain: they saw it happen. "
                            "Find its cause in the code and fix it.")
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
