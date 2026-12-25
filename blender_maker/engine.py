"""The work behind the window: ask the local AI for a Blender script, run it in a locked box, let the AI look, save.

Every asset has a folder in assets/, with one folder for each version: v1, v2, ... Nothing is ever overwritten.
"""
import base64
import random
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import builders

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
BLENDER = "org.blender.Blender"
BLENDER_SECONDS = 180


def building():
    """Is a Specialists build (specialists.py) running? Looked up in /proc; on Windows there is none to see."""
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if any(a.endswith("specialists.py") for a in (proc / "cmdline").read_bytes().decode(errors="replace").split("\0")):
                return True
        except OSError:
            continue
    return False


class Stop(Exception):
    """Ends the work, with words for the user."""


def load_settings(path=HERE / "settings.txt"):
    s = {}
    for line in Path(path).read_text().splitlines():
        if ":" in line and not line.strip().startswith("#"):
            key, value = line.split(":", 1)
            s[key.strip().lower()] = value.strip()
    return {"model": s.get("model", "gemma4:12b"), "url": s.get("ollama_url", "http://127.0.0.1:11434").rstrip("/"),
            "context": int(s.get("context_size", 24576)), "repairs": int(s.get("max_repairs", 3)),
            "looks": int(s.get("looks", 1)), "think": s.get("think", "no").lower() in ("yes", "true", "on")}


def models(url):
    """The AIs Ollama has, smallest first."""
    with urllib.request.urlopen(url + "/api/tags", timeout=10) as r:
        return [m["name"] for m in sorted(json.load(r)["models"], key=lambda m: m["size"])]


# ---------- the files ----------
def folder_name(words):
    return "_".join(re.findall(r"[a-z0-9]+", words.lower())[:6])[:40].strip("_") or "asset"


def versions(asset):
    found = [p for p in Path(asset).glob("v*") if p.name[1:].isdigit() and (p / "view.png").exists()]
    return sorted(found, key=lambda p: int(p.name[1:]))


def all_assets():
    return sorted((p for p in ASSETS.glob("*") if p.is_dir() and versions(p)), key=lambda p: p.stat().st_mtime, reverse=True)


def new_asset(words):
    name = folder_name(words)
    number, folder = 1, ASSETS / name
    while folder.exists():
        number += 1
        folder = ASSETS / f"{name}_{number}"
    return folder


def about(version):
    try:
        return json.loads((Path(version) / "about.json").read_text())
    except (OSError, ValueError):
        return {}


def find_script(answer):
    """The Python in an answer, or None. An answer that was cut off has no closing marks and doesn't count."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", answer, re.S)
    return max(blocks, key=len).strip() + "\n" if blocks else None


class Maker:
    """Makes one asset, or a new version of one. say(words) is told what happens; made(folder) about each version."""

    def __init__(self, settings, say=print, made=lambda folder: None):
        self.settings, self.say, self.made = settings, say, made
        self.stopped = threading.Event()
        self.reply = self.blender = None

    def stop(self):
        self.stopped.set()
        if self.blender and self.blender.poll() is None:
            self.end_blender()
        if self.reply:
            try:                                            # wakes the thread that is waiting for the next word
                self.reply.fp.raw._sock.shutdown(2)
            except (AttributeError, OSError, ValueError):
                pass

    def check(self):
        if self.stopped.is_set():
            raise Stop("Stopped.")

    # ----- the AI -----
    def make_room(self):
        """Unload every other AI before this one answers: two big ones don't fit in memory, and Ollama gets killed.
        Not while a Specialists build is running: its AIs are busy, and taking them away would break the build."""
        s = self.settings
        try:
            with urllib.request.urlopen(s["url"] + "/api/ps", timeout=5) as r:
                others = [m["name"] for m in json.loads(r.read()).get("models", []) if m["name"] != s["model"]]
        except (OSError, ValueError, KeyError):
            return
        if not others:
            return
        if building():
            self.say(f"A Specialists game is being built, so {', '.join(others)} stays in memory. If it runs out, wait for the build.")
            return
        for name in others:
            self.say(f"Taking {name} out of memory first, to make room...")
            try:
                body = json.dumps({"model": name, "keep_alive": 0}).encode()
                with urllib.request.urlopen(urllib.request.Request(s["url"] + "/api/generate", body,
                                                                   {"Content-Type": "application/json"}), timeout=60) as r:
                    r.read()
            except (OSError, ValueError):
                pass

    def ask(self, messages, label, format=None, **options):
        self.check()
        self.make_room()
        s = self.settings
        body = {"model": s["model"], "messages": messages, "stream": True, "think": s["think"], "keep_alive": "10m",
                "options": {"num_ctx": s["context"], "temperature": 0.4, "num_predict": 7000 + 4000 * s["think"], **options}}
        if format:
            body.update(format=format, think=False)
        request = urllib.request.Request(s["url"] + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        started, shown, words, last = time.monotonic(), 0, [], {}
        self.say(f"{label}: reading the question...")
        try:
            with urllib.request.urlopen(request, timeout=1800) as self.reply:
                for line in self.reply:
                    self.check()
                    last = json.loads(line)
                    if "error" in last:
                        raise Stop(f"The AI reported a problem: {last['error']}")
                    words.append(last.get("message", {}).get("content", ""))
                    if time.monotonic() - shown > 1:
                        shown = time.monotonic()
                        count = "".join(words).count("\n")
                        self.say(f"\r{label}: {int(shown - started)} seconds, " + (f"{count} lines written" if count else "thinking"))
        except urllib.error.HTTPError as e:
            raise Stop(f"Ollama refused ({e.code}). Is {s['model']} still installed?")
        except (OSError, ValueError, AttributeError) as e:
            self.check()
            raise Stop(f"Lost the connection to Ollama. Is it running? ({e})")
        finally:
            self.reply = None
        self.check()
        if not last.get("done"):
            raise Stop("The AI stopped in the middle of its answer, perhaps out of memory.")
        took = time.monotonic() - started
        speed = last.get("eval_count", 0) / max(last.get("eval_duration", 1) / 1e9, .001)
        self.say(f"\r{label}: done in {int(took // 60)} min {int(took % 60)} s ({speed:.1f} word pieces a second)")
        return "".join(words)

    # ----- Blender -----
    def end_blender(self):
        try:
            os.killpg(self.blender.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def run(self, folder):
        """Build folder/asset.py. Returns (True, what was made) or (False, what went wrong)."""
        self.check()
        command = ["flatpak", "run", "--sandbox", "--die-with-parent", "--unshare=network", "--unshare=ipc",
                   f"--filesystem={folder}", f"--filesystem={HERE / 'inside'}:ro", BLENDER,
                   "-b", "--factory-startup", "-P", str(HERE / "inside" / "stage.py"), "--", str(folder)]
        try:
            self.blender = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                            errors="replace", start_new_session=True)
        except FileNotFoundError:
            raise Stop("Flatpak isn't installed, so Blender can't be started.")
        try:
            out, _ = self.blender.communicate(timeout=BLENDER_SECONDS)
        except subprocess.TimeoutExpired:
            self.end_blender()
            self.blender.communicate()
            return False, f"It wasn't finished after {BLENDER_SECONDS} seconds. Use fewer and simpler parts, and no endless loops."
        self.check()
        (folder / "blender.log").write_text(out)
        wrong = re.search(r"PROBLEM_START\n(.*?)\nPROBLEM_END", out, re.S)
        if wrong:
            return False, wrong.group(1)
        made = re.search(r"^MADE (.*)$", out, re.M)
        if made and (folder / "view.png").exists():
            return True, made.group(1)
        return False, "Blender stopped without finishing:\n" + out[-600:]

    # ----- making -----
    def choose(self, words, recipe=None):
        """Let the AI set the dials of a builder. Returns (kind, options), or (None, {}) if no builder fits.

        With a recipe: new settings for something that was already built, and words say what to change.
        """
        wish = words
        if recipe:
            now = {"kind": recipe["kind"], **builders.clean(recipe["kind"], recipe)}
            wish = f"The settings now: {json.dumps(now)}\nChange only what these words ask for, and keep the rest: {words}"
        answer = self.ask([{"role": "system", "content": builders.menu()}, {"role": "user", "content": wish}], "Choosing the settings",
                          format=builders.answer_shape(recipe and recipe["kind"]), num_ctx=4096, num_predict=300, temperature=0.3)
        try:
            picked = json.loads(answer)
            kind = picked.get("kind")
        except (ValueError, AttributeError):
            raise Stop("The AI's answer made no sense. Try again, or use other words.")
        if kind not in builders.KINDS:
            return None, {}
        options = builders.clean(kind, picked)
        self.say(f"It chose: {builders.in_words(kind, **options)}")
        return kind, options

    def build_chosen(self, words, asset=None, recipe=None, request=""):
        """The AI sets the dials and the builder builds. Returns the new version's folder, or None if no builder fits."""
        kind, options = self.choose(words, recipe)
        if kind is None:
            return None
        if recipe and options == builders.clean(kind, recipe):
            raise Stop(f"The {kind} builder has no setting for that, so nothing was changed.")
        by = f"ready-made builder, settings by {self.settings['model']}"
        if recipe:
            return self.build(kind, options, request, asset, words, recipe["seed"], by)
        return self.build(kind, options, words, new_asset(words), by=by)

    def build(self, kind, options, request="", asset=None, change="", seed=None, by="ready-made builder"):
        """Make something with a ready-made builder, without an AI. Returns the new version's folder."""
        options = builders.clean(kind, options)
        seed = random.randint(1, 9999) if seed is None else seed
        asset = Path(asset) if asset else new_asset(builders.in_words(kind, **options))
        facts = {"request": request or builders.in_words(kind, **options), "change": change, "model": by,
                 "builder": {"kind": kind, **options, "seed": seed}}
        work = asset / "work"
        try:
            work.mkdir(parents=True)
            (work / "asset.py").write_text(builders.script(kind, seed=seed, **options))
            self.say("Blender is building it...")
            fine, words = self.run(work)
            if not fine:
                raise Stop("The builder failed: " + words.splitlines()[0])
            return self.keep(work, asset, facts, words)
        finally:
            self.tidy(asset, work)

    def keep(self, work, asset, facts, words):
        number = int(versions(asset)[-1].name[1:]) + 1 if versions(asset) else 1
        (work / "about.json").write_text(json.dumps({**facts, "made": words}, indent=1))
        folder = asset / f"v{number}"
        work.rename(folder)
        self.say(f"Made version {number}: {words}")
        self.made(folder)
        return folder

    def tidy(self, asset, work):
        shutil.rmtree(work, ignore_errors=True)
        if asset.exists() and not any(asset.iterdir()):
            asset.rmdir()

    def make(self, request, asset=None, base=None, change=""):
        """A new asset (asset None), or a changed version of `base`. Returns the last good version's folder."""
        system = {"role": "system", "content": (HERE / "instructions.md").read_text()}
        wish = f"Make this asset: {request}"
        if base:
            wish = (f"This script makes: {request}\n\n```python\n{(Path(base) / 'asset.py').read_text()}```\n\n"
                    f"Change it like this: {change}\nKeep everything else the same. Answer with the complete new script.")
        asset = Path(asset) if asset else new_asset(request)
        work = asset / "work"
        facts = {"request": request, "change": change, "model": self.settings["model"], "from": Path(base).name if base else ""}
        try:
            script = find_script(self.ask([system, {"role": "user", "content": wish}], "Writing the script"))
            good = self.until_it_works(system, wish, script, asset, work, facts)
            for _ in range(self.settings["looks"]):
                pictures = [base64.b64encode((good / name).read_bytes()).decode() for name in ("view.png", "back.png")]
                wanted = request + (f". The latest change asked for: {change}" if change else "")
                # The old request and script go first, so that it knows what it is looking at
                answer = self.ask([system, {"role": "user", "content": wish},
                                   {"role": "assistant", "content": f"```python\n{(good / 'asset.py').read_text()}```"},
                                   {"role": "user", "images": pictures,
                                    "content": (HERE / "look.md").read_text().replace("{request}", wanted)}], "Looking at the picture")
                better = find_script(answer)
                if not better or better == (good / "asset.py").read_text():
                    self.say("It is happy with the picture." if "GOOD" in answer else "It had nothing to improve.")
                    break
                self.say("It wants to improve something.")
                try:
                    good = self.until_it_works(system, wish, better, asset, work, {**facts, "improved": True, "from": good.name})
                except Stop:
                    self.check()
                    self.say(f"The improvement didn't work, so {good.name} stays the newest.")
                    break
            return good
        finally:
            self.tidy(asset, work)

    def until_it_works(self, system, wish, script, asset, work, facts):
        for attempt in range(self.settings["repairs"] + 1):
            if script:
                shutil.rmtree(work, ignore_errors=True)
                work.mkdir(parents=True)
                (work / "asset.py").write_text(script)
                self.say("Blender is building it...")
                fine, words = self.run(work)
                if fine:
                    return self.keep(work, asset, {**facts, "repairs": attempt}, words)
                self.say("Blender refused it: " + words.splitlines()[0])
            else:
                words = "There was no complete script in a ```python block. Write a shorter one."
                self.say("The answer had no complete script in it.")
            if attempt == self.settings["repairs"]:
                break
            talk = [system, {"role": "user", "content": wish}]
            if script:
                talk.append({"role": "assistant", "content": f"```python\n{script}```"})
            talk.append({"role": "user", "content": f"That didn't work. The problem:\n{words}\n\nAnswer with the complete corrected script."})
            script = find_script(self.ask(talk, f"Repairing ({attempt + 1} of {self.settings['repairs']})"))
        raise Stop("It couldn't make a script that works. Try simpler words, or another AI.")


def open_in_blender(version):
    # OpenGL: with Vulkan, Blender 5.3 stopped at once when this was tried (2026-12-17)
    subprocess.Popen(["flatpak", "run", BLENDER, "--gpu-backend", "opengl", str(Path(version) / "asset.blend")], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":                       # without the window: python3 engine.py MODEL what to make
    import sys
    chosen = {**load_settings(), "model": sys.argv[1]}
    try:
        print(Maker(chosen, say=lambda w: None if w.startswith("\r") and "done" not in w else print(w.strip(), flush=True)).make(" ".join(sys.argv[2:])))
    except Stop as e:
        print("STOPPED:", e)
