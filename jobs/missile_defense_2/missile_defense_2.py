# ---------- sound kit (from Specialists; the game's own code follows) ----------
import sys as _sys, types as _types
_soundkit = _types.ModuleType("soundkit")
exec(compile(r'''"""Sound kit: retro sound effects and little tunes for tkinter games, standard library only.

The sounds are made from simple waves when the game starts (nothing to download)
and played with pw-play, paplay or aplay, whichever is installed. Without any of
them the game just runs silently.

How a game uses it:

    from soundkit import Sounds

    SOUNDS = {
        "jump":  [("sweep", 300, 900, 0.15)],
        "coin":  [("tone", 988, 0.07), ("tone", 1319, 0.15)],
        "boom":  [("noise", 0.6, "low")],
        "tune":  [("volume", 0.4), ("notes", "C5 E5 G5 E5 C5 - G4 -", 0.15, "triangle")],
    }
    sounds = Sounds(root, SOUNDS)
    sounds.play("jump")             # play a sound (several can play at once)
    sounds.start_music("tune")      # repeat a sound until stop_music()
    sounds.stop_music()
    sounds.toggle_mute()            # for example on right-click or the M key
    sounds.is_muted()               # True while muted (to show "SOUND OFF")

Each sound is a list of parts played one after the other:

    ("tone", hz, seconds)                 one note; optional 4th item: wave
    ("sweep", start_hz, end_hz, seconds)  a slide up or down; optional 5th item: wave
    ("noise", seconds, "low"|"mid"|"high")  a burst: low = boom, mid = crash, high = hiss
    ("notes", "C5 E5 G5 - C6", seconds_each)  a little tune; "-" is a rest; optional 4th item: wave
    ("chord", [hz, hz, ...], seconds)     notes together; optional 4th item: wave
    ("rest", seconds)                     silence
    ("volume", 0.0 to 1.0)                loudness of the parts after it (starts at 0.7)

Waves: "square" (default, classic arcade), "triangle" (soft), "sine" (pure), "saw" (buzzy).
Note names: C D E F G A B, optional # or b, then the octave: C4 is middle C, A4 is 440 Hz.
"""
import array
import atexit
import builtins
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import wave

RATE = 22050
WAVES = ("square", "triangle", "sine", "saw")
NOTE_STEPS = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
MAX_SECONDS = 30
MAX_PLAYING = 8
MIN_GAP = 0.03          # the same sound can't restart faster than this (seconds)


class SoundError(ValueError):
    """A sound in the list is written wrongly. The message says which and how."""


def note_hz(name):
    """'A4' -> 440.0, 'C#5' -> 554.4"""
    text = name.strip()
    if len(text) < 2 or text[0].upper() not in NOTE_STEPS:
        raise SoundError(f"'{name}' is not a note. Write notes like C4, F#5 or Bb3, or - for a rest.")
    step, rest = NOTE_STEPS[text[0].upper()], text[1:]
    if rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    try:
        octave = int(rest)
    except ValueError:
        raise SoundError(f"'{name}' is not a note: it needs an octave number, like C4 or A5.") from None
    return 440.0 * 2 ** ((step + 12 * (octave - 4)) / 12)


def _wave(kind, phase):
    p = phase % (2 * math.pi)
    if kind == "sine":
        return math.sin(p)
    if kind == "square":
        return 0.6 if p < math.pi else -0.6
    if kind == "triangle":
        x = p / (2 * math.pi)
        return 4 * x - 1 if x < 0.5 else 3 - 4 * x
    return (p / math.pi - 1) * 0.6          # saw


def _shape(i, n, decay):
    """Quick fade in, fade out at the end, and a gentle decay so notes don't click."""
    attack = min(1.0, i / (RATE * 0.004))
    release = min(1.0, (n - i) / (RATE * 0.01))
    return attack * release * math.exp(-decay * i / n)


def _slide(f0, f1, seconds, kind, decay=1.5):
    n, out, phase = max(1, int(RATE * seconds)), [], 0.0
    for i in range(n):
        phase += 2 * math.pi * (f0 + (f1 - f0) * i / n) / RATE
        out.append(_wave(kind, phase) * _shape(i, n, decay))
    return out


def _noise(seconds, colour, seed):
    rng = random.Random(seed)
    smooth = {"low": 0.06, "mid": 0.25, "high": 0.9}[colour]
    n, out, y = max(1, int(RATE * seconds)), [], 0.0
    for i in range(n):
        y += smooth * (rng.uniform(-1, 1) - y)
        s = y * (2.5 if colour == "low" else 1.4 if colour == "mid" else 1.0)
        if colour == "low":
            s += 0.5 * math.sin(2 * math.pi * 50 * i / RATE) * math.exp(-5 * i / n)
        out.append(max(-1.0, min(1.0, s)) * _shape(i, n, 4.0))
    return out


def _number(value, what, name, low=0.0, high=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise SoundError(f"Sound '{name}': {what} must be a number, not {value!r}.")
    if value < low or (high is not None and value > high):
        raise SoundError(f"Sound '{name}': {what} must be between {low} and {high}, not {value}."
                         if high is not None else f"Sound '{name}': {what} must be at least {low}, not {value}.")
    return float(value)


def _wave_kind(part, index, name):
    kind = part[index] if len(part) > index else "square"
    if kind not in WAVES:
        raise SoundError(f"Sound '{name}': unknown wave {kind!r}. Use one of: {', '.join(WAVES)}.")
    return kind


def make_samples(name, parts):
    """Turn one sound's list of parts into samples between -1 and 1."""
    if not isinstance(parts, (list, tuple)) or not parts:
        raise SoundError(f"Sound '{name}' must be a list of parts, like [(\"tone\", 440, 0.2)].")
    out, volume = [], 0.7
    for number, part in enumerate(parts):
        if not isinstance(part, (list, tuple)) or not part or not isinstance(part[0], str):
            raise SoundError(f"Sound '{name}', part {number + 1}: each part is a tuple that starts with "
                             f"its kind, like (\"tone\", 440, 0.2). Got {part!r}.")
        kind = part[0]
        try:
            if kind == "volume":
                volume = _number(part[1], "the volume", name, 0.0, 1.0)
                continue
            if kind == "tone":
                samples = _slide(_number(part[1], "the pitch (Hz)", name, 20, 12000),
                                 _number(part[1], "the pitch (Hz)", name, 20, 12000),
                                 _number(part[2], "the length (seconds)", name, 0.005, MAX_SECONDS),
                                 _wave_kind(part, 3, name))
            elif kind == "sweep":
                samples = _slide(_number(part[1], "the start pitch (Hz)", name, 20, 12000),
                                 _number(part[2], "the end pitch (Hz)", name, 20, 12000),
                                 _number(part[3], "the length (seconds)", name, 0.005, MAX_SECONDS),
                                 _wave_kind(part, 4, name))
            elif kind == "noise":
                colour = part[2] if len(part) > 2 else "mid"
                if colour not in ("low", "mid", "high"):
                    raise SoundError(f"Sound '{name}': noise must be \"low\", \"mid\" or \"high\", not {colour!r}.")
                samples = _noise(_number(part[1], "the length (seconds)", name, 0.005, MAX_SECONDS), colour,
                                 seed=sum(map(ord, name)) + number)
            elif kind == "notes":
                if not isinstance(part[1], str):
                    raise SoundError(f"Sound '{name}': notes are one string, like \"C5 E5 G5 - C6\".")
                each = _number(part[2], "the length of each note (seconds)", name, 0.02, 5)
                wave_kind = _wave_kind(part, 3, name)
                samples = []
                for note in part[1].split():
                    samples += ([0.0] * int(RATE * each) if note == "-" else
                                _slide(note_hz(note), note_hz(note), each, wave_kind, decay=2.0))
            elif kind == "chord":
                if not isinstance(part[1], (list, tuple)) or not part[1]:
                    raise SoundError(f"Sound '{name}': a chord needs a list of pitches, like [262, 330, 392].")
                seconds = _number(part[2], "the length (seconds)", name, 0.005, MAX_SECONDS)
                wave_kind = _wave_kind(part, 3, name)
                voices = [_slide(f, f, seconds, wave_kind)
                          for f in (note_hz(p) if isinstance(p, str) else _number(p, "a chord pitch", name, 20, 12000)
                                    for p in part[1])]
                samples = [sum(v[i] for v in voices) / len(voices) for i in range(len(voices[0]))]
            elif kind == "rest":
                samples = [0.0] * int(RATE * _number(part[1], "the rest length (seconds)", name, 0, MAX_SECONDS))
            else:
                raise SoundError(f"Sound '{name}': unknown part {kind!r}. "
                                 "Use tone, sweep, noise, notes, chord, rest or volume.")
        except SoundError as e:
            if str(e).startswith("Sound '"):
                raise
            raise SoundError(f"Sound '{name}', part {number + 1}: {e}") from None
        except IndexError:
            raise SoundError(f"Sound '{name}', part {number + 1} {part!r} is missing a value. "
                             "See the list of parts at the top of soundkit.py.") from None
        out += [s * volume for s in samples]
        if len(out) > RATE * MAX_SECONDS:
            raise SoundError(f"Sound '{name}' is longer than {MAX_SECONDS} seconds.")
    return out


def write_wav(path, samples):
    data = array.array("h", (int(max(-1.0, min(1.0, s)) * 0.8 * 32767) for s in samples))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())


class Sounds:
    """Makes every sound in the list when created, then plays them by name."""

    def __init__(self, root, sounds, muted=False):
        if not isinstance(sounds, dict) or not sounds:
            raise SoundError("Sounds(root, SOUNDS) needs a dict of sounds, like {\"jump\": [(\"sweep\", 300, 900, 0.15)]}.")
        self.root = root
        self.muted = muted
        self.lengths = {}
        self.playing = []
        self.last = {}
        self.music = None
        self.music_job = None
        self.music_proc = None
        self.test_hook = getattr(builtins, "_specialists_sound_played", None)   # set by the tester
        self.player = None if self.test_hook else next(
            (p for p in ("pw-play", "paplay", "aplay") if shutil.which(p)), None)
        self.folder = tempfile.mkdtemp(prefix="game_sounds_")
        atexit.register(self.close)
        for name, parts in sounds.items():
            samples = make_samples(str(name), parts)
            write_wav(os.path.join(self.folder, f"{name}.wav"), samples)
            self.lengths[name] = len(samples) / RATE

    def _start(self, name):
        if name not in self.lengths:
            raise SoundError(f"No sound called '{name}'. The sounds are: {', '.join(self.lengths)}.")
        if self.test_hook:
            self.test_hook(name)
            return None
        if self.muted or not self.player:
            return None
        self.playing = [p for p in self.playing if p.poll() is None]
        if len(self.playing) >= MAX_PLAYING:
            return None
        command = [self.player, os.path.join(self.folder, f"{name}.wav")]
        if self.player == "aplay":
            command.insert(1, "-q")
        try:
            proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
        except OSError:
            self.player = None          # the player doesn't work here: stay silent
            return None
        self.playing.append(proc)
        return proc

    def play(self, name):
        """Play a sound once. Never waits: the game keeps running while it plays."""
        now = time.monotonic()
        if name in self.lengths and now - self.last.get(name, -1.0) < MIN_GAP:
            return
        self.last[name] = now
        self._start(name)

    def start_music(self, name):
        """Play a sound over and over (background music) until stop_music()."""
        self.stop_music()
        if name not in self.lengths:
            raise SoundError(f"No sound called '{name}'. The sounds are: {', '.join(self.lengths)}.")
        self.music = name
        self._music_loop()

    def _music_loop(self):
        if self.music is None:
            return
        self.music_proc = self._start(self.music)
        self.music_job = self.root.after(max(50, int(self.lengths[self.music] * 1000)), self._music_loop)

    def stop_music(self):
        self.music = None
        if self.music_job is not None:
            try:
                self.root.after_cancel(self.music_job)
            except Exception:
                pass
            self.music_job = None
        if self.music_proc is not None and self.music_proc.poll() is None:
            self.music_proc.kill()
        self.music_proc = None

    def is_muted(self):
        return self.muted

    def toggle_mute(self):
        """Turn all sound off or back on. Returns True when muted."""
        self.muted = not self.muted
        if self.muted:
            for proc in self.playing:
                if proc.poll() is None:
                    proc.kill()
            if self.music_proc is not None and self.music_proc.poll() is None:
                self.music_proc.kill()
        return self.muted

    def close(self):
        self.music = None
        for proc in self.playing + ([self.music_proc] if self.music_proc else []):
            if proc.poll() is None:
                proc.kill()
        shutil.rmtree(self.folder, ignore_errors=True)
''', "soundkit.py", "exec"), _soundkit.__dict__)
_sys.modules["soundkit"] = _soundkit
# ---------- end of sound kit ----------
import tkinter as tk
import random
import math
import json
import os
from soundkit import Sounds

SOUNDS = {
    "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
    "boom": [("volume", 0.6), ("noise", 0.7, "low")],
    "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
    "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],
    "split": [("volume", 0.25), ("sweep", 1500, 2400, 0.12, "sine")],
    "empty": [("volume", 0.25), ("sweep", 160, 120, 0.09)],
    "wave": [("volume", 0.3), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14), ("sweep", 620, 830, 0.14), ("sweep", 830, 620, 0.14)],
    "bonus": [("volume", 0.3), ("notes", "C5 E5 G5 C6", 0.1, "triangle")],
    "game_over": [("volume", 0.35), ("notes", "A4 G4 E4 C4", 0.28, "triangle")],
}

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "missile_defense.json")

def load_high_score():
    try:
        with open(SAVE_FILE) as f:
            return int(json.load(f).get("high_score", 0))
    except (OSError, ValueError, AttributeError, TypeError):
        return 0

def save_high_score(value):
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE, "w") as f:
            json.dump({"high_score": value}, f)
    except OSError:
        pass

W, H = 800, 600

root = tk.Tk()
root.title("Missile Defense")
sounds = Sounds(root, SOUNDS)
canvas = tk.Canvas(root, width=W, height=H, bg="#050816", highlightthickness=0)
canvas.pack()

# --- Game state ---
score = 0
wave = 1
high_score = load_high_score()
game_state = "playing"
next_rebuild_threshold = 10000

base_x_positions = [60, 400, 740]
base_missiles = [10, 10, 10]
base_alive = [True, True, True]
base_items = []

city_x_positions = (130, 200, 270, 530, 600, 670)
city_alive = [True] * 6

enemy_missiles = []
player_missiles = []
explosions = []

crosshair_x = W // 2
crosshair_y = H // 2
crosshair_items = []

spawn_timer = 0
spawn_interval = 90
enemies_in_wave = 8
enemies_spawned_this_wave = 0
enemies_killed_this_wave = 0
wave_transition_timer = 0

# HUD text items (will be set by redraw_background)
score_text = None
wave_text = None
hi_text = None
mute_text = None
game_over_text = None
game_over_sub = None


def draw_base_missile_bars():
    global base_items
    for items in base_items:
        for item in items:
            canvas.delete(item)
    base_items = []
    for bi, bx in enumerate(base_x_positions):
        items = []
        if base_alive[bi]:
            n = base_missiles[bi]
            for i in range(n):
                mx, my = bx - 15 + (i % 5) * 7, 520 - (i // 5) * 9
                items.append(canvas.create_rectangle(mx, my, mx + 3, my + 7,
                                                    fill="#8fd3ff", outline=""))
        base_items.append(items)


def draw_city_rubble(cx):
    for _ in range(9):
        x = cx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(cx - 14, 495, cx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_base_rubble(bx):
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#3a2f2a", outline="#5a4030", width=2)
    for _ in range(9):
        x = bx + random.randint(-20, 18)
        y = 518 + random.randint(-6, 4)
        canvas.create_rectangle(x, y, x + random.randint(3, 8), y + random.randint(3, 6),
                                fill="#3a2f2a", outline="")
    canvas.create_oval(bx - 14, 495, bx + 14, 515, fill="", outline="#ff8a3c",
                      width=1, dash=(2, 3))


def draw_city_buildings(cx):
    for j, h in enumerate((18, 30, 22, 26)):
        x = cx - 22 + j * 11
        canvas.create_rectangle(x, 525 - h, x + 9, 525, fill="#22406a", outline="#4f86c6",
                               tags=("city", f"city_{cx}"))
        for wy in range(525 - h + 4, 523, 6):
            if random.random() < 0.6:
                canvas.create_rectangle(x + 2, wy, x + 4, wy + 2, fill="#ffd66b", outline="",
                                       tags=("city", f"city_{cx}"))
            if random.random() < 0.5:
                canvas.create_rectangle(x + 5, wy, x + 7, wy + 2, fill="#ffd66b", outline="",
                                       tags=("city", f"city_{cx}"))


def draw_base_trapezoid(bx):
    canvas.create_polygon(bx - 38, 530, bx - 22, 500, bx + 22, 500, bx + 38, 530,
                          fill="#6b4a2b", outline="#a87a48", width=2)


def spawn_enemy_missile():
    global enemies_spawned_this_wave
    sx = random.randint(50, W - 50)
    targets = []
    for i, cx in enumerate(city_x_positions):
        if city_alive[i]:
            targets.append((cx, 520))
    for i, bx in enumerate(base_x_positions):
        if base_alive[i]:
            targets.append((bx, 510))
    if not targets:
        return
    tx, ty = random.choice(targets)
    speed = 0.7 + wave * 0.12
    can_split = wave >= 3 and random.random() < 0.3
    enemy_missiles.append({"x": sx, "y": 0, "sx": sx, "tx": tx, "ty": ty,
                           "speed": speed, "items": [], "can_split": can_split,
                           "split_done": False})
    enemies_spawned_this_wave += 1


def spawn_split_missiles(parent):
    global enemies_spawned_this_wave
    num_children = random.randint(2, 3)
    targets = []
    for i, cx in enumerate(city_x_positions):
        if city_alive[i]:
            targets.append((cx, 520))
    for i, bx in enumerate(base_x_positions):
        if base_alive[i]:
            targets.append((bx, 510))
    if not targets:
        return
    for _ in range(num_children):
        tx, ty = random.choice(targets)
        speed = parent["speed"] * 1.1
        enemy_missiles.append({
            "x": parent["x"], "y": parent["y"], "sx": parent["x"],
            "tx": tx, "ty": ty, "speed": speed, "items": [],
            "can_split": False, "split_done": True
        })
        enemies_spawned_this_wave += 1


def spawn_player_missile(bx, tx, ty):
    sy = 500
    speed = 12.0
    player_missiles.append({"x": bx, "y": sy, "tx": tx, "ty": ty,
                            "speed": speed, "items": []})


def create_explosion(x, y):
    max_radius = 40
    explosions.append({"x": x, "y": y, "radius": 0, "max_radius": max_radius,
                       "phase": "grow", "items": []})


def update_enemies():
    global score, enemies_killed_this_wave
    to_remove = []
    to_split = []

    for idx, em in enumerate(enemy_missiles):
        dx = em["tx"] - em["x"]
        dy = em["ty"] - em["y"]
        dist = math.sqrt(dx * dx + dy * dy)

        if em["can_split"] and not em["split_done"] and em["y"] > 100 and em["y"] < 400:
            if random.random() < 0.02:
                to_split.append(idx)
                em["split_done"] = True

        if dist < em["speed"]:
            tx, ty = em["tx"], em["ty"]
            hit = False
            for i, cx in enumerate(city_x_positions):
                if city_alive[i] and abs(tx - cx) < 30 and ty >= 500:
                    city_alive[i] = False
                    canvas.delete(f"city_{cx}")
                    draw_city_rubble(cx)
                    create_explosion(cx, 520)
                    sounds.play("city_hit")
                    hit = True
                    break
            if not hit:
                for i, bx in enumerate(base_x_positions):
                    if base_alive[i] and abs(tx - bx) < 30 and ty >= 490:
                        base_alive[i] = False
                        for item in base_items[i]:
                            canvas.delete(item)
                        base_items[i] = []
                        draw_base_rubble(bx)
                        create_explosion(bx, 520)
                        sounds.play("city_hit")
                        hit = True
                        break
            to_remove.append(idx)
        else:
            em["x"] += (dx / dist) * em["speed"]
            em["y"] += (dy / dist) * em["speed"]

    for idx in sorted(to_split, reverse=True):
        if idx < len(enemy_missiles):
            parent = enemy_missiles[idx]
            spawn_split_missiles(parent)
            sounds.play("split")
            for item in parent["items"]:
                canvas.delete(item)
            enemy_missiles.pop(idx)

    for idx in sorted(to_remove, reverse=True):
        em = enemy_missiles[idx]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(idx)

    for em in enemy_missiles:
        for item in em["items"]:
            canvas.delete(item)
        em["items"] = []
        em["items"].append(canvas.create_line(em["sx"], 0, em["x"], em["y"],
                                              fill="#ff4d4d", width=2))
        em["items"].append(canvas.create_oval(em["x"] - 6, em["y"] - 6,
                                              em["x"] + 6, em["y"] + 6,
                                              fill="#ff4d4d", outline=""))
        em["items"].append(canvas.create_oval(em["x"] - 3, em["y"] - 3,
                                              em["x"] + 3, em["y"] + 3,
                                              fill="#fff2c2", outline=""))


def update_player_missiles():
    to_remove = []
    for idx, pm in enumerate(player_missiles):
        dx = pm["tx"] - pm["x"]
        dy = pm["ty"] - pm["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < pm["speed"]:
            create_explosion(pm["tx"], pm["ty"])
            sounds.play("pop")
            to_remove.append(idx)
        else:
            pm["x"] += (dx / dist) * pm["speed"]
            pm["y"] += (dy / dist) * pm["speed"]

    for idx in sorted(to_remove, reverse=True):
        pm = player_missiles[idx]
        for item in pm["items"]:
            canvas.delete(item)
        player_missiles.pop(idx)

    for pm in player_missiles:
        for item in pm["items"]:
            canvas.delete(item)
        pm["items"] = []
        pm["items"].append(canvas.create_line(pm["x"], pm["y"], pm["tx"], pm["ty"],
                                              fill="#8fd3ff", width=2, dash=(4, 3)))


def update_explosions():
    global score, enemies_killed_this_wave
    to_remove = []
    for idx, ex in enumerate(explosions):
        if ex["phase"] == "grow":
            ex["radius"] += 5
            if ex["radius"] >= ex["max_radius"]:
                ex["phase"] = "shrink"
        else:
            ex["radius"] -= 1
            if ex["radius"] <= 0:
                to_remove.append(idx)

    for idx in sorted(to_remove, reverse=True):
        ex = explosions[idx]
        for item in ex["items"]:
            canvas.delete(item)
        explosions.pop(idx)

    enemies_to_remove = []
    for ei, em in enumerate(enemy_missiles):
        for ex in explosions:
            dx = em["x"] - ex["x"]
            dy = em["y"] - ex["y"]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < ex["radius"]:
                enemies_to_remove.append(ei)
                score += 100
                enemies_killed_this_wave += 1
                create_explosion(em["x"], em["y"])
                sounds.play("boom")
                break

    for ei in sorted(enemies_to_remove, reverse=True):
        em = enemy_missiles[ei]
        for item in em["items"]:
            canvas.delete(item)
        enemy_missiles.pop(ei)

    for ex in explosions:
        for item in ex["items"]:
            canvas.delete(item)
        ex["items"] = []
        r = ex["radius"]
        if r > 0:
            for k, col in enumerate(("#ff6a00", "#ffae00", "#ffe680", "#ffffff")):
                rr = r * (1 - k * 0.22)
                if rr > 0:
                    ex["items"].append(canvas.create_oval(ex["x"] - rr, ex["y"] - rr,
                                                          ex["x"] + rr, ex["y"] + rr,
                                                          fill=col, outline=""))


def update_hud():
    global high_score
    if score > high_score:
        high_score = score
    canvas.itemconfig(score_text, text=f"SCORE  {score:,}")
    canvas.itemconfig(wave_text, text=f"WAVE {wave}")
    canvas.itemconfig(hi_text, text=f"HI  {high_score:,}")
    if mute_text is not None:
        try:
            muted = sounds.is_muted()
        except Exception:
            muted = False
        if muted:
            canvas.itemconfig(mute_text, text="SOUND OFF", state="normal")
        else:
            canvas.itemconfig(mute_text, text="", state="hidden")


def check_city_rebuild():
    global score, next_rebuild_threshold, city_alive
    if score >= next_rebuild_threshold:
        next_rebuild_threshold += 10000
        for i in range(len(city_alive)):
            if not city_alive[i]:
                city_alive[i] = True
                draw_city_buildings(city_x_positions[i])
                break


def check_wave_complete():
    global wave, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave
    global wave_transition_timer, score
    if (enemies_spawned_this_wave >= enemies_in_wave
            and len(enemy_missiles) == 0):
        cities_alive_count = sum(city_alive)
        missiles_remaining = sum(base_missiles[i] for i in range(3) if base_alive[i])
        score += cities_alive_count * 500 + missiles_remaining * 50
        sounds.play("bonus")
        wave += 1
        sounds.play("wave")
        spawn_interval = max(20, 90 - wave * 8)
        enemies_in_wave = 5 + wave * 3
        enemies_spawned_this_wave = 0
        enemies_killed_this_wave = 0
        for i in range(len(base_alive)):
            if base_alive[i]:
                base_missiles[i] = 10
        draw_base_missile_bars()
        wave_transition_timer = 60


def check_game_over():
    global game_state, high_score
    if not any(city_alive):
        game_state = "game_over"
        sounds.play("game_over")
        if score > high_score:
            high_score = score
        save_high_score(high_score)


def redraw_background():
    global score_text, wave_text, hi_text, mute_text, game_over_text, game_over_sub

    canvas.create_rectangle(0, 0, W, H, fill="#050816", outline="")
    for i in range(0, 540, 4):
        t = min(i / 480, 1)
        r, g, b = int(5 + 20 * t), int(8 + 14 * t), int(22 + 40 * t)
        col = f"#{r:02x}{g:02x}{b:02x}"
        canvas.create_rectangle(0, i, W, i + 5, fill=col, outline=col)

    for _ in range(120):
        x, y = random.randint(0, W), random.randint(0, 420)
        s = random.choice((1, 1, 1, 2))
        canvas.create_oval(x, y, x + s, y + s,
                          fill=random.choice(("#ffffff", "#cfe3ff", "#8fb0d8")), outline="")

    canvas.create_oval(660, 50, 720, 110, fill="#dfe7f2", outline="")
    canvas.create_oval(675, 45, 735, 105, fill="#0a1024", outline="")

    pts = [0, H]
    for x in range(0, W + 1, 20):
        pts += [x, 520 - 12 * math.sin(x / 70) - 6 * math.sin(x / 23)]
    pts += [W, H]
    canvas.create_polygon(pts, fill="#2a1d12", outline="#5a3d22", width=2)
    canvas.create_rectangle(0, 560, W, H, fill="#1c130b", outline="")

    for cx in city_x_positions:
        draw_city_buildings(cx)

    for bx in base_x_positions:
        draw_base_trapezoid(bx)

    score_text = canvas.create_text(20, 18, text="SCORE  0", anchor="w",
                                    fill="#ffffff", font=("DejaVu Sans Mono", 16, "bold"))
    wave_text = canvas.create_text(W // 2, 18, text="WAVE 1",
                                   fill="#ffd66b", font=("DejaVu Sans Mono", 16, "bold"))
    hi_text = canvas.create_text(W - 20, 18, text="HI  0", anchor="e",
                                 fill="#8fb0d8", font=("DejaVu Sans Mono", 16, "bold"))
    mute_text = canvas.create_text(W - 20, 38, text="", anchor="e",
                                   fill="#ff4d4d", font=("DejaVu Sans Mono", 10))
    canvas.create_text(W // 2, 585, text="mouse  aim      click  fire from nearest base",
                       fill="#a87a48", font=("DejaVu Sans Mono", 10))

    game_over_text = canvas.create_text(W // 2, H // 2, text="", fill="#ff4d4d",
                                        font=("DejaVu Sans Mono", 36, "bold"))
    game_over_sub = canvas.create_text(W // 2, H // 2 + 50, text="", fill="#ffd66b",
                                       font=("DejaVu Sans Mono", 16))


def reset_game():
    global score, wave, game_state, next_rebuild_threshold
    global spawn_timer, spawn_interval, enemies_in_wave
    global enemies_spawned_this_wave, enemies_killed_this_wave, wave_transition_timer
    global city_alive, base_missiles, base_alive, base_items
    global enemy_missiles, player_missiles, explosions, crosshair_items, mute_text
    # base_items reset below

    score = 0
    wave = 1
    game_state = "playing"
    next_rebuild_threshold = 10000
    spawn_timer = 0
    spawn_interval = 90
    enemies_in_wave = 8
    enemies_spawned_this_wave = 0
    enemies_killed_this_wave = 0
    wave_transition_timer = 0
    city_alive = [True] * 6
    base_missiles = [10, 10, 10]
    base_alive = [True, True, True]
    enemy_missiles = []
    player_missiles = []
    explosions = []
    crosshair_items = []
    base_items = []
    canvas._hs_reset_shown = False

    canvas.delete("all")
    redraw_background()
    draw_base_missile_bars()


def on_click(event):
    global game_state
    if game_state == "game_over":
        reset_game()
        return

    click_x, click_y = event.x, event.y

    best_idx = -1
    best_dist = float("inf")
    for i, bx in enumerate(base_x_positions):
        if base_alive[i] and base_missiles[i] > 0:
            dist = abs(click_x - bx)
            if dist < best_dist:
                best_dist = dist
                best_idx = i

    if best_idx >= 0:
        base_missiles[best_idx] -= 1
        draw_base_missile_bars()
        spawn_player_missile(base_x_positions[best_idx], click_x, click_y)
        sounds.play("fire")
    else:
        sounds.play("empty")


canvas.bind("<Button-1>", on_click)
canvas.bind("<Button-3>", lambda e: sounds.toggle_mute())


def on_mouse_move(event):
    global crosshair_x, crosshair_y
    crosshair_x = event.x
    crosshair_y = event.y


canvas.bind("<Motion>", on_mouse_move)

def on_h_key(event):
    global high_score
    if game_state == "game_over":
        high_score = 0
        save_high_score(high_score)
        canvas._hs_reset_shown = True
        canvas.itemconfig(game_over_sub, text="High score reset")

root.bind("h", on_h_key)
root.bind("H", on_h_key)

def on_close():
    save_high_score(high_score)
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)


def draw_crosshair():
    global crosshair_items
    for item in crosshair_items:
        canvas.delete(item)
    crosshair_items = []
    x, y = crosshair_x, crosshair_y
    crosshair_items.append(canvas.create_oval(x - 14, y - 14, x + 14, y + 14,
                                              outline="#9dff9d", width=2))
    for dx, dy in ((-22, 0), (22, 0), (0, -22), (0, 22)):
        crosshair_items.append(canvas.create_line(x + dx * 0.45, y + dy * 0.45,
                                                  x + dx, y + dy, fill="#9dff9d", width=2))


def tick():
    global spawn_timer, game_state, wave_transition_timer

    if game_state == "playing":
        if wave_transition_timer > 0:
            wave_transition_timer -= 1
        else:
            spawn_timer += 1
            if spawn_timer >= spawn_interval:
                spawn_timer = 0
                if enemies_spawned_this_wave < enemies_in_wave:
                    spawn_enemy_missile()

        update_enemies()
        update_player_missiles()
        update_explosions()
        check_city_rebuild()
        check_wave_complete()
        check_game_over()

    elif game_state == "game_over":
        canvas.itemconfig(game_over_text, text="GAME OVER")
        if not hasattr(canvas, '_hs_reset_shown') or not canvas._hs_reset_shown:
            canvas.itemconfig(game_over_sub, text="Click to play again\nPress H to reset the high score")
        else:
            canvas.itemconfig(game_over_sub, text="High score reset")

    update_hud()
    draw_crosshair()
    root.after(16, tick)


# Initial setup
canvas._hs_reset_shown = False
redraw_background()
draw_base_missile_bars()

tick()
root.mainloop()
