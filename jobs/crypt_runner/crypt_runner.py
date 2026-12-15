"""Crypt Runner: a top-down dungeon action game. Standard library only."""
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
import array
import base64
import json
import math
import os
import random
import struct
import sys
import time
import tkinter as tk
import wave
import zlib
from collections import deque

from soundkit import RATE, Sounds, note_hz

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "crypt_runner.json")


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


# ---------- look ----------
VOID = "#0a0a0f"
GOLD = "#ffcc00"
GREEN = "#66dd66"
PURPLE = "#cc44ff"
RED = "#ff4444"
TEXT = "#d8d4e0"
PANEL = "#15131c"
FONT = "DejaVu Sans Mono"

TILE = 25
COLS, ROWS = 32, 22
FIELD_W, FIELD_H = COLS * TILE, ROWS * TILE
BAR_H = 50
WIN_W, WIN_H = FIELD_W, FIELD_H + BAR_H
ZOOM = 1.0                   # how much bigger everything is drawn; choose_zoom() sets it to suit the screen


def choose_zoom(screen_w, screen_h):
    """The biggest size that fits, in half steps so the pixel art stays even. Leaves room for the title and taskbar."""
    return max(1.0, int(min(screen_w / WIN_W, (screen_h - 90) / WIN_H) * 2) / 2)


class ZoomedCanvas(tk.Canvas):
    """A canvas the game draws on as if it were WIN_W x WIN_H; everything comes out ZOOM times bigger."""

    def _create(self, kind, args, options):
        args = [a * ZOOM for a in args]
        if "width" in options:
            options["width"] = options["width"] * ZOOM
        if "font" in options:
            family, size, *style = options["font"]
            options["font"] = (family, round(size * ZOOM), *style)
        return super()._create(kind, args, options)


# ---------- rules of the game (speeds in pixels per second, times in seconds) ----------
MAX_HEALTH = 1000
LOW_HEALTH = 200
HERO_SPEED = 170
HERO_SIZE = 8                # half the width of the hero's collision box
DRAIN_EVERY = 0.5
CONTACT_DAMAGE = 10
CONTACT_EVERY = 0.5          # per monster
FOOD_HEALTH = 100
TREASURE_POINTS = 100
MONSTER_POINTS = 10
SPAWNER_POINTS = 50
SPAWNER_HITS = 3
SPAWN_EVERY = 3.0
MAX_MONSTERS = 12
MAX_BOLTS = 3
SOLID = "#DG"                # walls, locked doors and spawners stop everyone
SPECIAL = "FTKBX"            # food, treasure, keys, potions and the exit stop monsters and bolts, not the hero
BOLT_SPEED = 400
BOLT_RANGE = 230
BOLT_EVERY = 0.22            # shortest time between shots while Space is held
ROUND_SPEEDUP = 1.25         # monsters get this much faster each time the levels start over
MONSTERS = {
    "ghoul": {"hits": 1, "speed": 55},
    "wraith": {"hits": 2, "speed": 100},
}
WRAITH_CHANCE = [0.15, 0.35, 0.55]    # one per level

# Each hero has its own table like this one, so a second hero only needs another table.
HERO_1_CONTROLS = {
    "up": ("up", "w"),
    "down": ("down", "s"),
    "left": ("left", "a"),
    "right": ("right", "d"),
    "shoot": ("space",),
    "bomb": ("e",),
}
GAME_CONTROLS = {
    "p": "pause",
    "return": "restart",
    "kp_enter": "restart",
    "h": "reset_high_score",
    "m": "mute",
}

# ---------- levels ----------
# # wall  . floor  P start  G spawner  F food  K key  D locked door  T treasure  X exit  B bomb potion
# Touching D tiles are one door: one key opens them all.
LEVELS = [
    [
        "################################",
        "#P.......#T.........G...#...X..#",
        "#........#..............#......#",
        "#######..####..#..####..#..#####",
        "#.T...#........#..#.....#......#",
        "#.....#........#..#.....#......#",
        "#..#..##########..#..####..#...#",
        "#.....#...........#.....#......#",
        "#.....#.........F.#.....#......#",
        "#..#..#..#######..#..#..#..#...#",
        "#..#..#T.......#........#..#...#",
        "#..#..#...F....#........#..#...#",
        "#..##########..####..#..#..#####",
        "#.......F#.....#..#K....#......#",
        "#........#.....#..#.....#......#",
        "#..####..#DD####..#######..#...#",
        "#....F#.....#...G.......#..#...#",
        "#.....#.....#...........#.B#...#",
        "####..#######..#..#..#..#..#...#",
        "#....T....T....#...............#",
        "#..............#...............#",
        "################################",
    ],
    [
        "################################",
        "#P....#F.......#..#......T.....#",
        "#.....#........#..#............#",
        "####..#..####..#..#..####..#####",
        "#..#F.........T#..#.....#..D...#",
        "#..#...........#..#.....#T.D...#",
        "#..#######..####..#..#..####...#",
        "#.....#K.#..#...F.......#......#",
        "#.....#..#..#......B....#......#",
        "#..#..#..#..#..#..#..#..#..#...#",
        "#..#.....#..#..#......X.#..#...#",
        "#..#.....#.G#.B#........#..#...#",
        "#..#######..#..#..#..####..#...#",
        "#...F.#.K...#...G.#..#.....#...#",
        "#.....#.....#T....#..#.....#...#",
        "#..#..#..#..##########..####...#",
        "#...T.#.....D.F#......T....#...#",
        "#.....#.....D..#...........#...#",
        "#..#..#######..#..#..#..#..#...#",
        "#..#..............#........#...#",
        "#..#..............#...G....#...#",
        "################################",
    ],
    [
        "################################",
        "#P...T....F.#.......F#......X..#",
        "#...........#........#.........#",
        "####..#..#..####..#..#..#..#...#",
        "#..#.....#...K.#T.#.....#......#",
        "#K.#.....#.T...#..#.....#......#",
        "#..#######..#..#..#..#..########",
        "#........#.....#........#.G....#",
        "#T.......#B...G#........#...F..#",
        "#..#######..####..#######..#...#",
        "#..D........#...T.D...T....#...#",
        "#..D....F...#.....D........#...#",
        "#..##########..#..##########...#",
        "#...........#..............#...#",
        "#.......F.G.#..............#...#",
        "#..#..#..#..#..#..##########...#",
        "#.....#..#.T#.....#........#...#",
        "#.....#.B#..#...G.#....K...#...#",
        "#..#..#..#..#######DD####..#...#",
        "#........#...F.......#.........#",
        "#........#...........#.........#",
        "################################",
    ],
]


# ---------- pixel art ----------
# Every picture is made here, when the game starts: nothing to download. Letters are colours, "." is see-through.
COLOURS = {
    "k": "#14101c", "B": "#3a6fd8", "b": "#24468f", "L": "#7fb0ff", "s": "#e0ac7c", "S": "#b07850",
    "e": "#1a1020", "G": "#ffcc33", "g": "#b07a10", "n": "#6b4423", "N": "#9a6a3a", "w": "#f4f0e0",
    "W": "#b8ad90", "r": "#e03838", "R": "#7a1616", "o": "#ff8a1e", "y": "#ffe27a", "m": "#86a35c",
    "M": "#51693a", "p": "#a64de0", "P": "#4a1c74", "v": "#dcb0ff", "t": "#8a8fa2", "T": "#4a4e60",
}
HERO_DOWN = """
....kkkkk..oo.
...kBLLBBk.yyo
..kBLBBBBbkoyo
..kBkkkkkbk.n.
..kBsesesbk.n.
..kbsssssbk.n.
...kbSSSbk..n.
..kBBGGGBbk.n.
.kBBbBBBbBbksn
.kBbkBLBkbbssn
.ksskBLBbkk.n.
..kkBBLBbbk.n.
...kBBBBbbk.n.
...kkkkkkkk.n."""
HERO_UP = """
....kkkkk..oo.
...kBLLBBk.yyo
..kBLBBBBbkoyo
..kBBLBBBbk.n.
..kBBLBBbbk.n.
..kbBBBBbbk.n.
...kbbbbbk..n.
..kBBBBBBbk.n.
.kBBbBBBbBbksn
.kBbkBBBkbbssn
.ksskBBBbkk.n.
..kkBBBBbbk.n.
...kBBBBbbk.n.
...kkkkkkkk.n."""
HERO_SIDE = """
...kkkkk...oo.
..kBLLBBk.oyyo
.kBLBBBBBk.yo.
.kBBBBkkkk.n..
.kBBBkssek.n..
.kBBBksssk.n..
..kbBBkSk..n..
..kBBBGGk..n..
.kBBBBBBbk.n..
.kBBbLBBkssn..
.kBBbLBBkkkn..
.kBBbBBbk..n..
.kBBBBBbk..n..
.kkkkkkkk..n.."""
HERO_LEGS = {
    "front": ("...knnkknnk...", "...knnk.kk....", "....kk.knnk..."),
    "side": ("..knnkknnk....", "..knk.knnk....", "...knnnk......"),
}
GHOUL_ART = """
....kkkk....
...kmmmMk...
..kmmmmmMk..
..kmrmmrMk..
..kmmkkmMk..
...kwkwkk...
..kknNNnkk..
.kmknNNnkmk.
.kmknnNnkmk.
kmmkNnnnkmmk
kwk.kNnk.kwk"""
GHOUL_LEGS = ("...kMk.kMk..\n..kmk..kk...", "..kMk.kMk...\n...kk..kmk..")
WRAITH_ART = """
....pppp....
...pvvvvp...
..pvpppppp..
..pPPPPPPp..
..pPwPPwPp..
..pPwPPwPp..
..ppPPPPpp..
.pvpPPPPpvp.
pvpppPPpppvp
pp.pvppvp.pp
p..pvppvp..p"""
WRAITH_TAILS = ("...ppvpp....\n...p.pp.p...\n..p...p.....", "....pvppp...\n...pp.p.p...\n.....p...p..")
CHEST_ART = """
..kkkkkkkk..
.kNNNNNNNNk.
kNnnnnnnnnNk
kGGGGGGGGGGk
kkkkkGGkkkkk
kNnnnGGnnnNk
kNnnngGnnnNk
kNnnnnnnnnNk
kGggggggggGk
kkkkkkkkkkkk"""
MEAT_ART = """
.....kkkk...
...kkrrrrk..
..krrorrrRk.
..krorrrrRk.
..krrrrrRRk.
..kRrrrRRk..
..kwkRRkk...
.kwwkkk.....
kwwwk.......
kwkwk.......
.k.k........"""
KEY_ART = """
.kkkk...
kGyyGk..
kGkkGk..
kGkkGk..
kgGGgk..
.kGgk...
.kGgk...
.kGgkk..
.kGGGGk.
.kGgkk..
.kGGGk..
.kkkkk.."""
POTION_ART = """
...kkkk...
...knNk...
...kttk...
...kwvk...
..kwppPk..
.kwppppPk.
kwpvppppPk
kppppvppPk
kppvppppPk
kPpppppPPk
.kPPPPPPk.
..kkkkkk.."""
BONES_ART = """
....kkkkk.....
...kwwwwwk....
...kwwwwwWk...
...krkwkrWk...
...kwwkwwWk...
..kkwkwkwkkk..
.kwwkkkkkwwwk.
kwrwrkwWkwrrwk
kwwwWkWwwkwwWk
kkwkkwwkkWwkkk
kWwwkWkwwwWkWk
.kkkkkkkkkkkk."""
DOOR_ART = """
kkkkkkkkkkkkk
kNnkNnnkNnnNk
kNnkNnnkNnnnk
kttttttttttTk
kNnkNnnkNnnnk
kNnkNnnkNnnnk
kNnkNGGkNnnnk
kNnkNGkkNnnnk
kNnkNnnkNnnnk
kttttttttttTk
kNnkNnnkNnnnk
kNnkNnnkNnnnk
kkkkkkkkkkkkk"""
HEART_ART = """
.kk.kk.
krrkrrk
krwrrRk
krrrrRk
.krrRk.
..kRk..
...k..."""
FLAMES = ("..y..\n..yo.\n.oyo.\n.oyyo\n..oo.\n..n..\n..n..", ".y...\n.oy..\n.oyo.\noyyo.\n.oo..\n..n..\n..n..",
          "...y.\n.oy..\n.yyo.\n.oyo.\n..oo.\n..n..\n..n..")
FLOOR_BITS = ("w..w\n.WW.\nw..w", "w....\nWWWWw\nw...w", ".ww.\nwwwW\nwkkW\n.wW.", "..T.\n.TtT\nT.TT", "T..\nTtT",
              "..T..\nT....\n...tT")


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


PIXELS = {letter: rgb(colour) + (255,) for letter, colour in COLOURS.items()}
PIXELS["."] = (0, 0, 0, 0)


def art(text, tint=None, alpha=255):
    """Turn a drawing made of letters into rows of (red, green, blue, opacity). tint: (colour, strength 0-1)."""
    rows = [[PIXELS[letter] for letter in line] for line in text.strip("\n").split("\n")]
    if tint:
        colour, much = rgb(tint[0]), tint[1]
        rows = [[tuple(int(a + (b - a) * much) for a, b in zip(p, colour)) + (p[3],) for p in row] for row in rows]
    if alpha < 255:
        rows = [[p[:3] + (p[3] * alpha // 255,) for p in row] for row in rows]
    return rows


def picture(lines, width, channels, scale=2):
    """Make a Tk picture from lines of raw pixels (bytes), each pixel drawn scale x scale big (times ZOOM)."""
    scale *= ZOOM
    wide, high = round(width * scale), round(len(lines) * scale)
    columns = [min(width - 1, int(x / scale)) * channels for x in range(wide)]
    rows = [min(len(lines) - 1, int(y / scale)) for y in range(high)]
    raw, made, made_from = bytearray(), b"", None
    for row in rows:
        if row != made_from:
            made, made_from = b"\0" + b"".join([lines[row][i:i + channels] for i in columns]), row
        raw += made

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data)))
    header = struct.pack(">IIBBBBB", wide, high, 8, 6 if channels == 4 else 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes(raw), 1)) + chunk(b"IEND", b"")
    return tk.PhotoImage(data=base64.b64encode(data))


def sprite(rows, scale=2):
    return picture([b"".join(bytes(p) for p in row) for row in rows], len(rows[0]), 4, scale)


def flip(rows):
    return [row[::-1] for row in rows]


def glow(radius, colour, strength):
    """A soft round light (radius in screen pixels)."""
    r, (red, green, blue) = radius // 2, rgb(colour)
    return sprite([[(red, green, blue, int(255 * strength * max(0.0, 1 - math.hypot(x + 0.5, y + 0.5) / r) ** 1.6))
                    for x in range(-r, r)] for y in range(-r, r)])


def blast(radius, rng, frames=6):
    """An explosion as a row of pictures: white-hot, then orange, then dark smoke."""
    r = max(3, radius // 2)
    rough = [rng.uniform(0.72, 1.12) for _ in range(16)]
    made = []
    for f in range(frames):
        t = (f + 1) / frames
        rows = []
        for y in range(-r, r):
            row = []
            for x in range(-r, r):
                turn = (math.atan2(y, x) / math.tau + 1) * 16
                edge = rough[int(turn) % 16] * (1 - turn % 1) + rough[(int(turn) + 1) % 16] * (turn % 1)
                d = math.hypot(x + 0.5, y + 0.5) / r / (edge * (0.45 + 0.5 * t))
                heat = 1.25 - d - t * 0.85 + rng.uniform(-0.12, 0.12)
                if d > 1 or (t > 0.5 and rng.random() < (t - 0.5) * 1.3):
                    row.append((0, 0, 0, 0))
                elif heat > 0.75:
                    row.append((255, 246, 200, 255))
                elif heat > 0.45:
                    row.append((255, 200, 60, 255))
                elif heat > 0.12:
                    row.append((255, 112, 20, 240))
                elif heat > -0.2:
                    row.append((170, 40, 16, 220))
                else:
                    row.append((52, 40, 48, 150))
            rows.append(row)
        made.append(sprite(rows))
    return made


def portal(turn):
    rows = []
    for y in range(-8, 8):
        row = []
        for x in range(-8, 8):
            d, angle = math.hypot(x + 0.5, y + 0.5), math.atan2(y + 0.5, x + 0.5)
            if d > 8:
                row.append((0, 0, 0, 0))
            elif d > 6.2:
                row.append((96, 92, 112, 255) if int(angle * 3 + 20) % 2 else (66, 62, 80, 255))
            else:
                wave = math.sin(angle * 2 + d * 1.1 - turn * math.tau)
                row.append((236, 200, 255, 255) if d < 1.3 or wave > 0.75 else (168, 72, 232, 255) if wave > 0.1
                           else (84, 32, 150, 255) if wave > -0.6 else (34, 12, 66, 255))
        rows.append(row)
    return sprite(rows)


class Art:
    """All the pictures of things that move or can be picked up."""

    def __init__(self):
        rng = random.Random(5)
        self.hero, self.hero_hurt = {}, {}
        for store, tint in ((self.hero, None), (self.hero_hurt, ("#ff2020", 0.6))):
            for way, body, legs in (("down", HERO_DOWN, "front"), ("up", HERO_UP, "front"), ("right", HERO_SIDE, "side")):
                frames = [art(body + "\n" + leg, tint) for leg in HERO_LEGS[legs]]
                store[way] = [sprite(f) for f in frames]
                if way == "right":
                    store["left"] = [sprite(flip(f)) for f in frames]
        ghoul = [art(GHOUL_ART + "\n" + legs) for legs in GHOUL_LEGS]
        wraith = [art(WRAITH_ART + "\n" + tail, alpha=225) for tail in WRAITH_TAILS]
        torn = [art(WRAITH_ART + "\n" + tail, ("#ffffff", 0.35), 135) for tail in WRAITH_TAILS]
        self.monsters = {name: {"right": [sprite(f) for f in frames], "left": [sprite(flip(f)) for f in frames]}
                         for name, frames in (("ghoul", ghoul), ("wraith", wraith), ("torn wraith", torn))}
        self.items = {"F": sprite(art(MEAT_ART)), "T": sprite(art(CHEST_ART)), "K": sprite(art(KEY_ART)),
                      "B": sprite(art(POTION_ART)), "D": sprite(art(DOOR_ART))}
        self.small = {"health": sprite(art(HEART_ART)), "keys": sprite(art(KEY_ART), 1),
                      "bombs": sprite(art(POTION_ART), 1), "score": sprite(art(CHEST_ART), 1)}
        self.portal = [portal(i / 8) for i in range(8)]
        self.bones = sprite(art(BONES_ART))
        self.bones_hit = sprite(art(BONES_ART, ("#ffffff", 0.75)))
        self.flames = [sprite(art(f)) for f in FLAMES]
        self.shadow = sprite([[(0, 0, 0, 110 if (x / 6) ** 2 + (y / 2.4) ** 2 < 1 else 0) for x in range(-6, 7)]
                              for y in range(-2, 3)])
        self.lantern = glow(90, "#ffb050", 0.26)
        self.fire_glow = glow(34, "#ff7a20", 0.6)
        self.red_glow = [glow(r, "#ff2a1a", 0.6) for r in (36, 40, 44, 48)]
        self.purple_glow = glow(52, "#a040ff", 0.5)
        self.item_glow = {"F": glow(22, "#ff6a4a", 0.3), "T": glow(26, "#ffcc33", 0.4), "K": glow(26, "#ffe060", 0.5),
                          "B": glow(26, "#c050ff", 0.5)}
        ball = ((2.2, (255, 250, 210, 255)), (3.4, (255, 190, 50, 255)), (4.6, (255, 104, 16, 255)))
        self.fireball = sprite([[next((c for r, c in ball if math.hypot(x + 0.5, y + 0.5) < r), (0, 0, 0, 0))
                                 for x in range(-5, 5)] for y in range(-5, 5)])
        self.embers = [sprite([[colour if math.hypot(x + 0.5, y + 0.5) < r else (0, 0, 0, 0) for x in range(-3, 3)]
                               for y in range(-3, 3)])
                       for r, colour in ((2.9, (255, 120, 20, 220)), (2.2, (216, 64, 16, 180)), (1.3, (130, 30, 16, 140)))]
        self.pip = sprite([[(20, 8, 8, 255)] * 3, [(20, 8, 8, 255), (255, 196, 60, 255), (20, 8, 8, 255)],
                           [(20, 8, 8, 255)] * 3])
        self.blasts = {size: blast(size, rng) for size in (12, 18, 34, 56, 130)}
        self.dungeons = {}

    def dungeon(self, level):
        """The finished stone maze of a level: (picture, torch places). Made once, then remembered."""
        if level not in self.dungeons:
            self.dungeons[level] = build_dungeon(LEVELS[level], level)
        return self.dungeons[level]


def build_dungeon(level, seed):
    """Paint the walls, the floor and the torchlight, one pixel at a time (at half size, then doubled)."""
    rng = random.Random(100 + seed)
    wide, high = FIELD_W // 2, FIELD_H // 2
    wall = [[tile == "#" for tile in row] for row in level]
    face = [[wall[r][c] and r + 1 < ROWS and not wall[r + 1][c] for c in range(COLS)] for r in range(ROWS)]
    torches = []
    for r, c in sorted(((r, c) for r in range(ROWS) for c in range(COLS) if face[r][c]), key=lambda t: rng.random()):
        if all(math.hypot(r - r2, c - c2) > 5.2 for r2, c2 in torches) and level[r + 1][c] == ".":
            torches.append((r, c))
    # How much light falls on each spot (a rough grid, smoothed below).
    step = 5
    light = []
    for gy in range(high // step + 2):
        row = []
        for gx in range(wide // step + 2):
            red, green, blue = 0.50, 0.50, 0.64
            for r, c in torches:
                d = math.hypot(gx * step - (c * 12.5 + 6), gy * step - (r * 12.5 + 9)) / 62
                if d < 1:
                    power = (1 - d) ** 1.5
                    red, green, blue = red + 0.95 * power, green + 0.55 * power, blue + 0.16 * power
            row.append((red, green, blue))
        light.append(row)
    cloud = [[rng.random() for _ in range(wide // 14 + 2)] for _ in range(high // 14 + 2)]
    stone = [[rng.uniform(0.84, 1.12) for _ in range(64)] for _ in range(64)]
    dither = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    pixels = []
    for y in range(high):
        line = []
        r, v = (y * 2 + 1) // TILE, (y * 2 + 1) % TILE // 2
        for x in range(wide):
            c, u = (x * 2 + 1) // TILE, (x * 2 + 1) % TILE // 2
            fx, fy = x / 14, y / 14
            ix, iy = int(fx), int(fy)
            fx, fy = fx - ix, fy - iy
            patch = ((cloud[iy][ix] * (1 - fx) + cloud[iy][ix + 1] * fx) * (1 - fy)
                     + (cloud[iy + 1][ix] * (1 - fx) + cloud[iy + 1][ix + 1] * fx) * fy)
            grain = rng.uniform(0.93, 1.07)
            if wall[r][c] and face[r][c] and v >= 4:                # the front of a wall: bricks
                brick = (v - 4) // 3
                bx = x + (brick % 2) * 4
                if (v - 4) % 3 == 2 or bx % 8 == 0:
                    colour = (34, 31, 42)
                else:
                    k = stone[(y // 3) % 64][(bx // 8) % 64] * grain * (1.12 if (v - 4) % 3 == 0 else 0.94)
                    colour = (104 * k, 96 * k, 112 * k)
                if patch > 0.62 and rng.random() < (patch - 0.5) * 2.2:
                    colour = (colour[0] * 0.62, colour[1] * 0.98, colour[2] * 0.5)
                if v == 12:
                    colour = (20, 18, 26)
            elif wall[r][c]:                                        # the top of a wall
                k = stone[r * 2 % 64][c * 3 % 64] * grain
                colour = (80 * k, 76 * k, 100 * k)
                if (c == 0 or not wall[r][c - 1]) and u == 0 or (r == 0 or not wall[r - 1][c]) and v == 0 \
                        or (c == COLS - 1 or not wall[r][c + 1]) and u >= 11 or face[r][c] and v == 3:
                    colour = (142, 136, 162)
                elif u == 0 or v == 0:
                    colour = (60, 56, 76)
                elif patch > 0.7 and rng.random() < (patch - 0.6) * 2:
                    colour = (44, 70, 40)
            else:                                                   # the floor: flagstones
                slab = y // 12
                sx = x + (slab % 3) * 7
                if y % 12 == 0 or sx % 19 == 0:
                    colour = (41, 37, 45)
                else:
                    k = stone[slab % 64][(sx // 19 + 7) % 64] * grain * (1.08 if y % 12 == 1 or sx % 19 == 1 else 1)
                    colour = (60 * k, 54 * k, 60 * k)
                if patch > 0.8:
                    colour = (colour[0] * 0.72, colour[1] * 0.85, colour[2] * 0.75)
                if wall[r - 1][c] and v < 4:                        # the shadow under a wall
                    dark = 0.42 + v * 0.13
                    colour = tuple(a * dark for a in colour)
                elif wall[r][c - 1] and u < 2:
                    colour = tuple(a * 0.7 for a in colour)
            line.append(colour)
        pixels.append(line)
    floor = [(r, c) for r in range(1, ROWS - 1) for c in range(1, COLS - 1) if level[r][c] == "."]
    for r, c in rng.sample(floor, 46):                              # bones and rubble
        bit = rng.choice(FLOOR_BITS).split("\n")
        left, top = int(c * 12.5) + rng.randrange(2, 7), int(r * 12.5) + rng.randrange(4, 8)
        for dy, letters in enumerate(bit):
            for dx, letter in enumerate(letters):
                if letter != ".":
                    pixels[top + dy][left + dx] = tuple(a * 0.62 for a in PIXELS[letter][:3])
    lines = []
    for y, line in enumerate(pixels):
        gy, fy = y // step, (y % step) / step
        out = bytearray()
        for x, colour in enumerate(line):
            gx, fx = x // step, (x % step) / step
            a, b, c, d = light[gy][gx], light[gy][gx + 1], light[gy + 1][gx], light[gy + 1][gx + 1]
            spot = dither[y % 4][x % 4] / 16
            for i in range(3):
                glowing = (a[i] * (1 - fx) + b[i] * fx) * (1 - fy) + (c[i] * (1 - fx) + d[i] * fx) * fy
                out.append(min(255, int(colour[i] * int(glowing * 10 + spot) / 10)))
        lines.append(bytes(out))
    return picture(lines, wide, 3), [(c * TILE + TILE / 2, r * TILE + 12) for r, c in torches]


def build_bar():
    """The carved stone strip behind the status text."""
    rng, lines = random.Random(9), []
    for y in range(BAR_H // 2):
        line = bytearray()
        for x in range(WIN_W // 2):
            k = rng.uniform(0.9, 1.1) * (1.9 if y == 0 else 1.5 if y == 1 else 0.6 if y == 24 or x % 50 == 0 else 1.0)
            line += bytes((int(34 * k), int(31 * k), int(43 * k)))
        lines.append(bytes(line))
    return picture(lines, WIN_W // 2, 3)


# ---------- sound ----------
# The team's sound kit plays the sounds. These are richer than its building blocks (several layers at once,
# filters and echo), so they are made here and handed to the kit as finished .wav files.
SOUND_NAMES = ("shoot", "hit", "bones", "ghoul_die", "wraith_die", "spawner_die", "food", "treasure", "key", "potion",
               "door", "exit", "bomb", "hurt", "heartbeat", "gameover", "music")
MUSIC_RATE = 11025


def mix(*layers):
    """Put sounds on top of each other. Each layer is (start in seconds, loudness, samples)."""
    out = [0.0] * max(int(start * RATE) + len(samples) for start, _, samples in layers)
    for start, loud, samples in layers:
        at = int(start * RATE)
        for i, s in enumerate(samples, at):
            out[i] += s * loud
    return out


def tone(start_hz, end_hz, seconds, fade=4.0, overtones=(1.0,), wobble=0.0, attack=0.004):
    n, out, phase = int(seconds * RATE), [], 0.0
    for i in range(n):
        t = i / n
        hz = start_hz * (end_hz / start_hz) ** t
        if wobble:
            hz *= 1 + wobble * math.sin(i / RATE * 45)
        phase += math.tau * hz / RATE
        level = min(1.0, i / (attack * RATE)) * math.exp(-fade * t) * min(1.0, (n - i) / 200)
        out.append(level * sum(a * math.sin(phase * k) for k, a in enumerate(overtones, 1) if a))
    return out


def rush(seconds, start_hz, end_hz, fade=4.0, attack=0.004, seed=1):
    """Filtered noise: wind, fire, crashes. The two pitches say how bright it is at the start and end."""
    rng, n, out, a, b = random.Random(seed), int(seconds * RATE), [], 0.0, 0.0
    for i in range(n):
        t = i / n
        pass_hz = start_hz * (end_hz / start_hz) ** t
        k = 1 - math.exp(-math.tau * pass_hz / RATE)
        a += k * (rng.uniform(-1, 1) - a)
        b += k * (a - b)
        level = min(1.0, i / (attack * RATE)) * math.exp(-fade * t) * min(1.0, (n - i) / 200)
        out.append(b * level * min(6.0, 1 / math.sqrt(k)))
    return out


def echo(samples, gap, keep, times=5):
    """Repeats that get quieter, like a stone hall."""
    return mix((0, 1.0, samples), *((gap * i * (1 + 0.07 * (i % 2)), keep ** i, samples) for i in range(1, times + 1)))


def loudness(samples, peak):
    top = max(abs(s) for s in samples) or 1.0
    return [s / top * peak for s in samples]


def make_effects():
    bell = (1.0, 0.0, 0.5, 0.0, 0.25)
    growl = (1.0, 0.7, 0.5, 0.35, 0.25, 0.15)
    return {
        "shoot": loudness(mix((0, 1.0, rush(0.26, 2600, 500, 4, 0.012)), (0, 0.45, tone(330, 110, 0.18, 4))), 0.30),
        "hit": loudness(mix((0, 1.0, rush(0.09, 1800, 400, 6)), (0, 0.9, tone(170, 70, 0.12, 5))), 0.42),
        "bones": loudness(mix(*((t, v, mix((0, 1, rush(0.04, 5000, 2500, 6, seed=i)), (0, 0.6, tone(hz, hz * 0.8, 0.05, 6))))
                                for i, (t, v, hz) in enumerate(((0, 1, 900), (0.035, 0.7, 1250), (0.08, 0.5, 760))))), 0.42),
        "ghoul_die": loudness(echo(mix((0, 1.0, tone(150, 58, 0.42, 2.5, growl, 0.07, 0.02)),
                                       (0, 0.35, rush(0.3, 900, 200, 4))), 0.09, 0.3, 2), 0.42),
        "wraith_die": loudness(echo(mix((0, 0.6, tone(1150, 260, 0.5, 2.2, (1, 0.3), 0.05, 0.03)),
                                        (0, 0.5, tone(1230, 240, 0.5, 2.2, (1,), 0.06, 0.03)),
                                        (0, 0.5, rush(0.5, 3500, 700, 3, 0.05))), 0.11, 0.42, 3), 0.36),
        "spawner_die": loudness(echo(mix((0, 1.0, rush(0.6, 1500, 120, 4)), (0, 1.0, tone(110, 36, 0.5, 3)),
                                         *((0.05 + i * 0.055, 0.35, rush(0.05, 4500, 2000, 6, seed=i)) for i in range(7))),
                                     0.12, 0.35, 3), 0.62),
        "food": loudness(mix(*((i * 0.1, 1.0, rush(0.07, 2400, 900, 4, 0.01, i)) for i in range(3)),
                             (0.3, 0.6, tone(294, 440, 0.2, 3, (1, 0.3)))), 0.36),
        "treasure": loudness(mix(*((i * 0.055, 0.9, tone(hz, hz, 0.45, 5, bell))
                                   for i, hz in enumerate((1175, 1480, 1760, 2349)))), 0.32),
        "key": loudness(mix((0, 0.8, tone(2100, 2080, 0.3, 6, bell)), (0.07, 0.7, tone(2650, 2630, 0.3, 6, bell)),
                            (0.15, 0.9, tone(1760, 1750, 0.5, 5, bell))), 0.30),
        "potion": loudness(mix(*((i * 0.07, 0.8, tone(hz, hz * 1.7, 0.08, 2)) for i, hz in enumerate((260, 340, 300, 420))),
                               (0.3, 0.5, tone(880, 890, 0.5, 4, bell))), 0.34),
        "door": loudness(echo(mix((0, 0.8, rush(0.05, 4000, 1500, 5)), (0, 0.6, tone(700, 500, 0.06, 5)),
                                  (0.1, 0.5, tone(95, 150, 0.55, 1, growl, 0.16, 0.05)),
                                  (0.62, 1.4, tone(85, 45, 0.3, 4)), (0.62, 0.8, rush(0.2, 700, 150, 5))),
                              0.13, 0.3, 3), 0.46),
        "exit": loudness(echo(mix(*((i * 0.09, 0.7, tone(hz, hz, 0.7, 3, bell))
                                    for i, hz in enumerate((294, 349, 440, 587, 698, 880))),
                                  (0, 0.6, rush(0.9, 300, 3500, 1, 0.5))), 0.16, 0.4, 4), 0.42),
        "bomb": loudness(echo(mix((0, 1.5, tone(130, 28, 0.9, 3)), (0, 1.2, rush(0.9, 3000, 90, 4)),
                                  (0.02, 0.8, rush(0.25, 6000, 900, 5, seed=4))), 0.17, 0.42, 5), 0.85),
        "hurt": loudness(mix((0, 1.0, tone(230, 120, 0.2, 3, growl, 0.04)), (0, 0.6, rush(0.1, 1300, 300, 5))), 0.40),
        "heartbeat": loudness(mix((0, 1.0, tone(115, 62, 0.16, 4, (1, 0.5, 0.2))), (0.2, 0.75, tone(100, 55, 0.18, 4, (1, 0.5, 0.2)))), 0.6),
        "gameover": loudness(echo(mix(*((i * 0.45, 0.8, mix(*((0, 1, tone(hz * k, hz * k, 1.5, 2.5, (1, 0.5, 0.3, 0.15), 0, 0.03))
                                                              for k in (0.5, 1)))) for i, hz in enumerate((294, 277, 233, 220))),
                                      (1.8, 1.0, tone(73, 72, 2.2, 2, (1, 0.6, 0.4, 0.2), 0, 0.05)),
                                      (1.8, 1.2, tone(60, 30, 0.8, 4))), 0.21, 0.38, 4), 0.6),
    }


def make_music():
    """24 seconds of slow crypt music in D minor. Returns (samples, seconds until it should start again)."""
    rate, beat = MUSIC_RATE, 0.75
    length = 32 * beat
    out = [0.0] * int((length + 2.5) * rate)

    def table(overtones):
        return [sum(a * math.sin(math.tau * k * i / 1024) for k, a in enumerate(overtones, 1)) for i in range(1024)]
    organ, harp, deep = table((1, 0.45, 0.2, 0.12)), table((1, 0.35, 0.3, 0, 0.1)), table((1, 0.5, 0.25))

    def note(start, name, seconds, loud, sound, attack, decay):
        step, n, at = 1024 * note_hz(name) / rate, int(seconds * rate), int(start * rate)
        rise, fall, phase = attack * rate, 0.35 * rate, 0.0
        shrink = math.exp(-decay / rate)
        for i in range(at, min(at + n, len(out))):
            j = i - at
            edge = j / rise if j < rise else 1.0
            if n - j < fall:
                edge *= (n - j) / fall
            out[i] += sound[int(phase) & 1023] * loud * edge
            loud *= shrink
            phase += step
    chords = (("D2", "D3 F3 A3"), ("D2", "D3 F3 A3"), ("Bb1", "D3 F3 Bb3"), ("Bb1", "D3 F3 Bb3"),
              ("G1", "D3 G3 Bb3"), ("G1", "D3 G3 Bb3"), ("A1", "C#3 E3 A3"), ("A1", "C#3 E3 G3"))
    tune = ((8, "A4", 2), (10, "Bb4", 1), (11, "A4", 1), (12, "F4", 3), (16, "G4", 2), (18, "Bb4", 1), (19, "D5", 1),
            (20, "Bb4", 2), (22, "G4", 2), (24, "A4", 3), (27, "G4", 1), (28, "E4", 2), (30, "C#4", 2))
    for bar, (bass, names) in enumerate(chords):
        start, names = bar * 4 * beat, names.split()
        note(start, bass, 4 * beat + 0.4, 0.34, deep, 0.15, 0.25)
        for name in names:
            note(start, name, 4 * beat + 0.5, 0.085, organ, 0.6, 0.0)
        pattern = (0, 1, 2, 1, 0, 2, 1, 2)
        for i, which in enumerate(pattern):
            up = names[which][:-1] + str(int(names[which][-1]) + 1)
            note(start + i * beat / 2, up, 1.3, 0.12 if i % 4 else 0.17, harp, 0.005, 3.2)
    for at, name, beats in tune:
        note(at * beat, name, beats * beat + 0.5, 0.15, organ, 0.12, 0.5)
    for b in range(0, 32, 2):                        # a slow, far-away drum
        for i in range(int(0.45 * rate)):
            t = i / rate
            out[int(b * beat * rate) + i] += (0.5 if b % 4 == 0 else 0.26) * math.exp(-9 * t) \
                * math.sin(math.tau * (34 * t + 3.2 * (1 - math.exp(-14 * t))))
    for gap, keep in ((0.19, 0.3), (0.31, 0.22)):    # the echo of the hall
        shift = int(gap * rate)
        for i in range(shift, len(out)):
            out[i] += out[i - shift] * keep
    tail = int(0.4 * rate)
    for i in range(tail):
        out[-1 - i] *= i / tail
    return loudness(out, 0.34), length


def save_wav(path, samples, rate):
    data = array.array("h", (int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(data.tobytes())


def make_sounds(root):
    sounds = Sounds(root, {name: [("rest", 0.05)] for name in SOUND_NAMES})
    for name, samples in make_effects().items():
        save_wav(os.path.join(sounds.folder, name + ".wav"), samples, RATE)
        sounds.lengths[name] = len(samples) / RATE
    samples, length = make_music()
    save_wav(os.path.join(sounds.folder, "music.wav"), samples, MUSIC_RATE)
    sounds.lengths["music"] = length                 # shorter than the file, so the last echo overlaps the restart
    return sounds


# ---------- the game ----------
def new_hero(controls):
    return {"controls": controls, "x": 0.0, "y": 0.0, "face_x": 1.0, "face_y": 0.0,
            "health": MAX_HEALTH, "score": 0, "keys": 0, "potions": 0,
            "reload": 0.0, "flash": 0.0, "look": "right", "walked": 0.0, "walking": False}


class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Crypt Runner")
        global ZOOM
        ZOOM = choose_zoom(self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        self.root.configure(bg=VOID)
        self.canvas = ZoomedCanvas(self.root, width=int(WIN_W * ZOOM), height=int(WIN_H * ZOOM), bg=VOID,
                                   highlightthickness=0)
        self.canvas.pack(expand=True)        # in the middle of the window
        self.maximize()
        self.canvas.create_text(WIN_W / 2, WIN_H / 2, text="Entering the crypt...", fill=TEXT, font=(FONT, 16))
        self.root.update()
        self.sounds = make_sounds(self.root)
        self.art = Art()
        self.bar_picture = build_bar()
        self.high_score = load_high_score()
        self.held = set()            # keys that are down now
        self.releases = {}           # key -> timer that will mark it as up (see key_up)
        self.actions = {"pause": self.toggle_pause, "restart": self.restart,
                        "reset_high_score": self.reset_high_score, "mute": self.mute}
        self.root.bind("<KeyPress>", self.key_down)
        self.root.bind("<KeyRelease>", self.key_up)
        self.root.bind("<FocusOut>", lambda event: self.held.clear())
        self.root.bind("<Button-3>", lambda event: self.mute())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.new_game()
        self.last_tick = time.perf_counter()
        self.tick()

    def maximize(self):
        try:
            self.root.attributes("-zoomed", True)        # Linux
        except tk.TclError:
            try:
                self.root.state("zoomed")                # Windows and Mac
            except tk.TclError:
                pass

    def new_game(self):
        self.hero = new_hero(HERO_1_CONTROLS)
        self.level = 0
        self.round = 1
        self.state = "playing"       # playing, paused or gameover
        self.reset_shown = False
        self.bar_shown = None
        self.load_level()
        self.sounds.start_music("music")

    def load_level(self):
        self.grid = [list(row) for row in LEVELS[self.level]]
        self.monsters, self.bolts, self.effects, self.popups, self.spawners = [], [], [], [], []
        self.clock = 0.0
        self.drain = 0.0
        self.heart = 0.0
        self.banner = 2.5
        self.bomb_flash = 0.0
        self.distance, self.distance_from = {}, None
        self.canvas.delete("all")
        self.bar_shown = None
        picture, self.torches = self.art.dungeon(self.level)
        self.canvas.create_image(0, 0, image=picture, anchor="nw", tags="level")
        for r, row in enumerate(self.grid):
            for c, tile in enumerate(row):
                x, y = c * TILE + TILE / 2, r * TILE + TILE / 2
                if tile == "P":
                    self.hero["x"], self.hero["y"] = x, y
                    self.grid[r][c] = "."
                elif tile == "G":
                    self.spawners.append({"x": x, "y": y, "r": r, "c": c, "hits": SPAWNER_HITS,
                                          "timer": SPAWN_EVERY, "phase": random.random(), "flash": 0.0})
                elif tile in self.art.items:
                    if tile in self.art.item_glow:
                        self.canvas.create_image(x, y, image=self.art.item_glow[tile], tags=f"item_{r}_{c}")
                    self.canvas.create_image(x, y, image=self.art.items[tile], tags=f"item_{r}_{c}")
                elif tile == "X":
                    self.exit = (x, y)

    # ---------- keys ----------
    def key_down(self, event):
        key = event.keysym.lower()
        if key in self.releases:
            self.root.after_cancel(self.releases.pop(key))
        if key in self.held:
            return                   # the keyboard repeating a key that is already down
        self.held.add(key)
        if key in GAME_CONTROLS:
            self.actions[GAME_CONTROLS[key]]()
        elif key in self.hero["controls"]["bomb"]:
            self.use_bomb(self.hero)

    def key_up(self, event):
        # A held key repeats as quick up/down pairs on Linux, so wait a moment before believing the "up".
        key = event.keysym.lower()
        if key in self.releases:
            self.root.after_cancel(self.releases[key])
        self.releases[key] = self.root.after(25, self.key_is_up, key)

    def key_is_up(self, key):
        self.releases.pop(key, None)
        self.held.discard(key)

    def pressed(self, hero, action):
        return any(key in self.held for key in hero["controls"][action])

    def toggle_pause(self):
        if self.state in ("playing", "paused"):
            self.state = "paused" if self.state == "playing" else "playing"

    def restart(self):
        if self.state == "gameover":
            self.new_game()

    def reset_high_score(self):
        if self.state == "gameover":
            self.high_score = 0
            save_high_score(0)
            self.reset_shown = True

    def mute(self):
        self.sounds.toggle_mute()

    def close(self):
        save_high_score(self.high_score)
        self.sounds.stop_music()
        self.root.destroy()

    # ---------- the maze ----------
    def tile_at(self, x, y):
        r, c = int(y // TILE), int(x // TILE)
        return self.grid[r][c] if 0 <= r < ROWS and 0 <= c < COLS else "#"

    def is_free(self, x, y, size, solid=SOLID):
        return all(self.tile_at(x + dx, y + dy) not in solid for dx in (-size, size) for dy in (-size, size))

    def slide(self, thing, dx, dy, size, solid=SOLID):
        """Move as far as the walls allow, each direction on its own, so things slide along walls."""
        if dx and self.is_free(thing["x"] + dx, thing["y"], size, solid):
            thing["x"] += dx
        if dy and self.is_free(thing["x"], thing["y"] + dy, size, solid):
            thing["y"] += dy

    def find_distances(self):
        """Steps to the hero from every tile a monster could walk to: monsters follow the numbers down."""
        start = (int(self.hero["y"] // TILE), int(self.hero["x"] // TILE))
        if start == self.distance_from:
            return
        self.distance_from = start
        self.distance = {start: 0}
        todo = deque([start])
        while todo:
            r, c = todo.popleft()
            for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (r2, c2) not in self.distance and self.grid[r2][c2] not in SOLID + SPECIAL:
                    self.distance[(r2, c2)] = self.distance[(r, c)] + 1
                    todo.append((r2, c2))

    # ---------- the hero ----------
    def add_score(self, hero, points, x, y):
        hero["score"] += points
        self.high_score = max(self.high_score, hero["score"])
        self.popups.append({"x": x, "y": y - 12, "text": f"+{points}", "colour": GOLD, "age": 0.0})

    def move_hero(self, hero, dt):
        dx = self.pressed(hero, "right") - self.pressed(hero, "left")
        dy = self.pressed(hero, "down") - self.pressed(hero, "up")
        hero["walking"] = bool(dx or dy)
        if dx or dy:
            length = math.hypot(dx, dy)
            hero["face_x"], hero["face_y"] = dx / length, dy / length
            step = HERO_SPEED * dt
            hero["look"] = ("right" if dx > 0 else "left") if dx else ("down" if dy > 0 else "up")
            hero["walked"] += step
            self.try_doors(hero, dx, dy)
            self.slide(hero, hero["face_x"] * step, hero["face_y"] * step, HERO_SIZE)
        hero["reload"] = max(0.0, hero["reload"] - dt)
        hero["flash"] = max(0.0, hero["flash"] - dt)
        if self.pressed(hero, "shoot") and hero["reload"] <= 0 and len(self.bolts) < MAX_BOLTS:
            hero["reload"] = BOLT_EVERY
            self.bolts.append({"x": hero["x"], "y": hero["y"], "dx": hero["face_x"], "dy": hero["face_y"],
                               "left": BOLT_RANGE})
            self.sounds.play("shoot")

    def try_doors(self, hero, dx, dy):
        """Walking into a locked door uses a key and opens the whole door."""
        if hero["keys"] < 1:
            return
        reach = HERO_SIZE + 4
        for x, y in ((hero["x"] + dx * reach, hero["y"]), (hero["x"], hero["y"] + dy * reach)):
            if self.tile_at(x, y) == "D":
                hero["keys"] -= 1
                todo = [(int(y // TILE), int(x // TILE))]
                while todo:
                    r, c = todo.pop()
                    if self.grid[r][c] == "D":
                        self.grid[r][c] = "."
                        self.canvas.delete(f"item_{r}_{c}")
                        todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
                self.distance_from = None        # the maze changed: work out the monsters' paths again
                self.sounds.play("door")
                return

    def pick_up(self, hero):
        """Returns True when the hero has reached the exit."""
        r, c = int(hero["y"] // TILE), int(hero["x"] // TILE)
        tile = self.grid[r][c]
        if tile == "X":
            return True
        if tile not in "FTKB":
            return False
        x, y = hero["x"], hero["y"]
        if tile == "F":
            hero["health"] += FOOD_HEALTH
            self.popups.append({"x": x, "y": y - 12, "text": f"+{FOOD_HEALTH} HP", "colour": GREEN, "age": 0.0})
        elif tile == "T":
            self.add_score(hero, TREASURE_POINTS, x, y)
        elif tile == "K":
            hero["keys"] += 1
        elif tile == "B":
            hero["potions"] += 1
        self.grid[r][c] = "."
        self.distance_from = None            # the way is clear now: work out the monsters' paths again
        self.canvas.delete(f"item_{r}_{c}")
        self.sounds.play({"F": "food", "T": "treasure", "K": "key", "B": "potion"}[tile])
        return False

    def use_bomb(self, hero):
        if self.state != "playing" or hero["potions"] < 1:
            return
        hero["potions"] -= 1
        for m in self.monsters:
            self.explode(m["x"], m["y"], 34)
            self.add_score(hero, MONSTER_POINTS, m["x"], m["y"])
        self.monsters = []
        self.explode(hero["x"], hero["y"], 130, 0.5)
        self.bomb_flash = 0.12
        self.sounds.play("bomb")

    def hurt(self, hero, amount):
        hero["health"] = max(0, hero["health"] - amount)
        if hero["health"] == 0 and self.state == "playing":
            self.state = "gameover"
            save_high_score(self.high_score)
            self.sounds.stop_music()
            self.sounds.play("gameover")

    # ---------- everything else that moves ----------
    def explode(self, x, y, size, life=0.35):
        self.effects.append({"x": x, "y": y, "size": size, "life": life, "age": 0.0})

    def move_bolts(self, hero, dt):
        for b in self.bolts:
            step = min(BOLT_SPEED * dt, b["left"])
            pieces = max(1, math.ceil(step / 6))     # small steps, so a bolt can't jump over anything
            for _ in range(pieces):
                b["x"] += b["dx"] * step / pieces
                b["y"] += b["dy"] * step / pieces
                if self.bolt_hits(hero, b):
                    b["left"] = 0
                    break
            else:
                b["left"] -= step
                if b["left"] <= 0:
                    self.explode(b["x"], b["y"], 12, 0.2)
        self.bolts = [b for b in self.bolts if b["left"] > 0]

    def bolt_hits(self, hero, b):
        for m in self.monsters:
            if math.hypot(m["x"] - b["x"], m["y"] - b["y"]) < 12:
                m["hits"] -= 1
                if m["hits"] <= 0:
                    self.monsters.remove(m)
                    self.explode(m["x"], m["y"], 34)
                    self.add_score(hero, MONSTER_POINTS, m["x"], m["y"])
                    self.sounds.play(m["kind"] + "_die")
                else:
                    self.sounds.play("hit")
                    self.explode(b["x"], b["y"], 18, 0.25)
                return True
        tile = self.tile_at(b["x"], b["y"])
        if tile == "G":
            r, c = int(b["y"] // TILE), int(b["x"] // TILE)
            s = next(s for s in self.spawners if (s["r"], s["c"]) == (r, c))
            s["hits"] -= 1
            s["flash"] = 0.08
            self.sounds.play("bones")
            self.explode(b["x"], b["y"], 18, 0.25)
            if s["hits"] <= 0:
                self.spawners.remove(s)
                self.grid[r][c] = "."
                self.distance_from = None
                self.explode(s["x"], s["y"], 56, 0.5)
                self.add_score(hero, SPAWNER_POINTS, s["x"], s["y"])
                self.sounds.play("spawner_die")
            return True
        if tile in "#D" + SPECIAL:
            self.explode(b["x"], b["y"], 12, 0.2)
            return True
        return False

    def run_spawners(self, dt):
        for s in self.spawners:
            s["timer"] -= dt
            s["flash"] = max(0.0, s["flash"] - dt)
            if s["timer"] > 0:
                continue
            s["timer"] += SPAWN_EVERY
            places = [(s["r"] + dr, s["c"] + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]
            places = [(r, c) for r, c in places if self.grid[r][c] not in SOLID + SPECIAL]
            if len(self.monsters) >= MAX_MONSTERS or not places:
                continue
            r, c = random.choice(places)
            chance = min(0.85, WRAITH_CHANCE[self.level] + 0.1 * (self.round - 1))
            kind = "wraith" if random.random() < chance else "ghoul"
            self.monsters.append({"kind": kind, "hits": MONSTERS[kind]["hits"], "bite": 0.0,
                                  "x": c * TILE + TILE / 2, "y": r * TILE + TILE / 2,
                                  "phase": random.uniform(0, 6), "look": "left"})

    def move_monsters(self, hero, dt):
        self.find_distances()
        faster = ROUND_SPEEDUP ** (self.round - 1)
        for m in self.monsters:
            m["bite"] = max(0.0, m["bite"] - dt)
            r, c = int(m["y"] // TILE), int(m["x"] // TILE)
            goal_x, goal_y = hero["x"], hero["y"]
            if self.distance.get((r, c), 0) > 1:
                r2, c2 = min(((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)),
                             key=lambda t: self.distance.get(t, 9999))
                goal_x, goal_y = c2 * TILE + TILE / 2, r2 * TILE + TILE / 2
            dx, dy = goal_x - m["x"], goal_y - m["y"]
            far = math.hypot(dx, dy)
            gap = math.hypot(hero["x"] - m["x"], hero["y"] - m["y"])
            if abs(hero["x"] - m["x"]) > 3:
                m["look"] = "right" if hero["x"] > m["x"] else "left"
            if far > 0.5 and gap > 12:
                step = min(far, MONSTERS[m["kind"]]["speed"] * faster * dt)
                self.slide(m, dx / far * step, dy / far * step, 7, SOLID + SPECIAL)
            if gap < 19 and m["bite"] <= 0:
                m["bite"] = CONTACT_EVERY
                hero["flash"] = 0.12
                self.sounds.play("hurt")
                self.hurt(hero, CONTACT_DAMAGE)
        for i, a in enumerate(self.monsters):        # keep them from standing inside each other
            for b in self.monsters[i + 1:]:
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                gap = math.hypot(dx, dy)
                if gap < 15:
                    if gap < 0.1:
                        dx, dy, gap = 1.0, 0.0, 1.0
                    push = 30 * dt
                    self.slide(a, -dx / gap * push, -dy / gap * push, 7, SOLID + SPECIAL)
                    self.slide(b, dx / gap * push, dy / gap * push, 7, SOLID + SPECIAL)

    def next_level(self):
        self.level += 1
        if self.level == len(LEVELS):
            self.level = 0
            self.round += 1
        self.sounds.play("exit")
        self.load_level()

    # ---------- the loop ----------
    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last_tick)
        self.last_tick = now
        if self.state == "playing":
            self.update(dt)
        self.draw()
        self.root.after(16, self.tick)

    def update(self, dt):
        hero = self.hero
        self.clock += dt
        self.banner = max(0.0, self.banner - dt)
        self.bomb_flash = max(0.0, self.bomb_flash - dt)
        self.move_hero(hero, dt)
        if self.pick_up(hero):
            self.next_level()
            return
        self.move_bolts(hero, dt)
        self.run_spawners(dt)
        self.move_monsters(hero, dt)
        self.drain += dt
        if self.drain >= DRAIN_EVERY:
            self.drain -= DRAIN_EVERY
            self.hurt(hero, 1)
        self.heart = max(0.0, self.heart - dt)
        if hero["health"] < LOW_HEALTH and self.heart <= 0 and self.state == "playing":
            self.heart = 1.2
            self.sounds.play("heartbeat")
        for group, life in ((self.effects, None), (self.popups, 0.8)):
            for e in group:
                e["age"] += dt
            group[:] = [e for e in group if e["age"] < (life or e["life"])]

    def put(self, x, y, picture):
        self.canvas.create_image(x, y, image=picture, tags="moving")

    def draw(self):
        canvas, pictures, hero, now = self.canvas, self.art, self.hero, self.clock
        canvas.delete("moving")
        for i, (x, y) in enumerate(self.torches):
            self.put(x, y, pictures.flames[int(now * 9 + i * 1.7) % 3])
        self.put(*self.exit, pictures.purple_glow)
        self.put(*self.exit, pictures.portal[int(now * 10) % 8])
        for s in self.spawners:
            self.put(s["x"], s["y"], pictures.red_glow[int(2 + 1.9 * math.sin(now * 4 + s["phase"] * 6))])
            self.put(s["x"], s["y"], pictures.bones_hit if s["flash"] > 0 else pictures.bones)
            for i in range(s["hits"]):               # one ember for each hit it can still take
                self.put(s["x"] - 8 + i * 8, s["y"] - 17, pictures.pip)
        self.put(hero["x"], hero["y"], pictures.lantern)
        for who in sorted([hero] + self.monsters, key=lambda thing: thing["y"]):
            x, y = round(who["x"]), round(who["y"])
            self.put(x, y + 9, pictures.shadow)
            if who is hero:
                frame = 1 + int(hero["walked"] / 14) % 2 if hero["walking"] else 0
                self.put(x, y - 5, (pictures.hero_hurt if hero["flash"] > 0 else pictures.hero)[hero["look"]][frame])
            elif who["kind"] == "ghoul":
                self.put(x, y - 3, pictures.monsters["ghoul"][who["look"]][int(now * 5 + who["phase"]) % 2])
            else:
                kind = "wraith" if who["hits"] > 1 else "torn wraith"
                self.put(x, y - 6 + round(2 * math.sin(now * 4 + who["phase"])),
                         pictures.monsters[kind][who["look"]][int(now * 6 + who["phase"]) % 2])
        for b in self.bolts:
            self.put(b["x"], b["y"], pictures.fire_glow)
            for i in (2, 1, 0):
                self.put(b["x"] - b["dx"] * 7 * (i + 1), b["y"] - b["dy"] * 7 * (i + 1), pictures.embers[i])
            self.put(b["x"], b["y"], pictures.fireball)
        for e in self.effects:
            frames = pictures.blasts[e["size"]]
            self.put(e["x"], e["y"], frames[min(len(frames) - 1, int(e["age"] / e["life"] * len(frames)))])
        for p in self.popups:
            canvas.create_text(p["x"], p["y"] - p["age"] * 25, text=p["text"], fill=p["colour"],
                               font=(FONT, 10, "bold"), tags="moving")
        if self.bomb_flash > 0:
            canvas.create_rectangle(0, 0, FIELD_W, FIELD_H, fill=PURPLE, outline="", stipple="gray25", tags="moving")
        self.draw_bar()
        if self.state == "gameover":
            self.draw_panel(190, "GAME OVER", RED, [
                (f"Score: {self.hero['score']}", GOLD), ("Press Enter to play again", TEXT),
                ("High score reset", GOLD) if self.reset_shown else ("Press H to reset the high score", TEXT)])
        elif self.state == "paused":
            self.draw_panel(110, "PAUSED", TEXT, [("Press P to go on", TEXT)])
        elif self.banner > 0:
            lines = [("Monsters are faster now!", RED)] if self.round > 1 and self.level == 0 else []
            if self.level == 0 and self.round == 1:
                lines = [("Arrows or WASD: move    Space: fire", TEXT), ("E: bomb   P: pause   M: sound", TEXT)]
            self.draw_panel(90 + 30 * len(lines), f"LEVEL {self.level + 1}", PURPLE, lines)

    def draw_panel(self, height, title, colour, lines):
        x, top = FIELD_W / 2, (FIELD_H - height) / 2
        for edge, fill, line in ((6, "#000000", "#000000"), (3, "#3b3648", "#6a6380"), (-3, PANEL, colour)):
            self.canvas.create_rectangle(x - 210 - edge, top - edge, x + 210 + edge, top + height + edge, fill=fill,
                                         outline=line, width=2, tags="moving")
        self.canvas.create_text(x + 3, top + 45, text=title, fill="#000000", font=(FONT, 26, "bold"), tags="moving")
        self.canvas.create_text(x, top + 42, text=title, fill=colour, font=(FONT, 26, "bold"), tags="moving")
        for i, (line, line_colour) in enumerate(lines):
            self.canvas.create_text(x, top + 84 + i * 30, text=line, fill=line_colour, font=(FONT, 12),
                                    tags="moving")

    def draw_bar(self):
        """The status bar is only drawn again when something in it has changed."""
        hero, top = self.hero, FIELD_H
        shown = (hero["health"], hero["score"], hero["keys"], hero["potions"], self.level, self.round,
                 self.high_score, self.sounds.is_muted())
        if shown == self.bar_shown:
            return
        self.bar_shown = shown
        canvas, font = self.canvas, (FONT, 10, "bold")
        low = hero["health"] < LOW_HEALTH
        canvas.delete("bar")
        canvas.create_image(0, top, image=self.bar_picture, anchor="nw", tags="bar")
        canvas.create_image(17, top + 18, image=self.art.small["health"], tags="bar")
        canvas.create_rectangle(30, top + 9, 206, top + 27, fill="#1c0708", outline=RED if low else "#6a6380", width=2,
                                tags="bar")
        width = 173 * min(1.0, hero["health"] / MAX_HEALTH)
        for y1, y2, colour in ((11, 15, "#ff7a6a"), (15, 22, "#cc2a2a"), (22, 26, "#8a1818")):
            if width > 1:
                canvas.create_rectangle(32, top + y1, 32 + width, top + y2, fill=colour, outline="", tags="bar")
        canvas.create_text(118, top + 18, text=f"Health: {hero['health']}", fill="white", font=font, tags="bar")
        level = f"Level: {self.level + 1}" + (f" (round {self.round})" if self.round > 1 else "")
        for x, icon, text, colour in ((240, "score", f"Score: {hero['score']}", GOLD), (355, None, level, TEXT),
                                      (505, "keys", f"Keys: {hero['keys']}", GOLD),
                                      (592, "bombs", f"Bombs: {hero['potions']}", "#e08aff"),
                                      (680, None, f"Best: {self.high_score}", TEXT)):
            if icon:
                canvas.create_image(x - 10, top + 18, image=self.art.small[icon], tags="bar")
            canvas.create_text(x, top + 18, text=text, fill=colour, font=font, anchor="w", tags="bar")
        if low:
            canvas.create_text(FIELD_W / 2, top + 39, text="Low health! Find food!", fill=RED, font=font, tags="bar")
        if self.sounds.is_muted():
            canvas.create_text(WIN_W - 10, top + 39, text="SOUND OFF", fill=TEXT, font=(FONT, 9), anchor="e",
                               tags="bar")


if __name__ == "__main__":
    Game().root.mainloop()
