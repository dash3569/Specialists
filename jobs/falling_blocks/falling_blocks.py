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
import sys
import json
import os

try:
    from soundkit import Sounds
except ImportError:
    Sounds = None

CELL = 28
COLS = 10
ROWS = 20
BOARD_W = COLS * CELL
BOARD_H = ROWS * CELL
PANEL_W = 200
WIN_W = BOARD_W + PANEL_W + 60
WIN_H = BOARD_H + 40
BOARD_X = 20
BOARD_Y = 20

BG = "#0a0a1a"
GRID = "#1a1a3a"
HUD_PANEL = "#12122a"
CYAN = "#00e5ff"
WHITE = "#ffffff"
DIM = "#3a3a6a"

PIECE_COLORS = {
    "I": "#00e5ff",
    "O": "#ffd600",
    "T": "#aa00ff",
    "S": "#00e676",
    "Z": "#ff1744",
    "L": "#ff9100",
    "J": "#2979ff",
}

PIECE_SHAPES = {
    "I": [(0, 1), (1, 1), (2, 1), (3, 1)],
    "O": [(0, 0), (0, 1), (1, 0), (1, 1)],
    "T": [(0, 1), (1, 0), (1, 1), (1, 2)],
    "S": [(0, 1), (0, 2), (1, 0), (1, 1)],
    "Z": [(0, 0), (0, 1), (1, 1), (1, 2)],
    "L": [(0, 1), (1, 1), (2, 1), (2, 0)],
    "J": [(0, 0), (0, 1), (1, 1), (2, 1)],
}

SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "falling_blocks.json")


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


SOUNDS = {
    "lock": [
        ("tone", 220, 0.06, "square"),
        ("tone", 330, 0.06, "square"),
    ],
    "clear": [
        ("notes", "C5 E5 G5 C6", 0.07, "square"),
    ],
    "tetris": [
        ("notes", "C5 E5 G5 C6 E6 G6", 0.06, "square"),
    ],
    "level_up": [
        ("sweep", 300, 900, 0.25, "square"),
    ],
    "game_over": [
        ("notes", "G4 E4 C4 G3", 0.2, "triangle"),
        ("rest", 0.1),
        ("noise", 0.3, "low"),
    ],
    "move": [
        ("tone", 600, 0.03, "square"),
    ],
    "hard_drop": [
        ("sweep", 800, 200, 0.08, "square"),
        ("noise", 0.05, "mid"),
    ],
    "rotate": [
        ("tone", 500, 0.04, "square"),
        ("tone", 700, 0.04, "square"),
    ],
    "music": [
        ("notes", "E4 G4 A4 B4 - A4 G4 E4 D4 E4 - G4 A4 - G4 E4 D4 C4 D4 - E4 - - -", 0.25, "triangle"),
    ],
}


def lighten(hex_color, factor=0.35):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    r = min(255, int(r + (255 - r) * factor))
    g = min(255, int(g + (255 - g) * factor))
    b = min(255, int(b + (255 - b) * factor))
    return f"#{r:02x}{g:02x}{b:02x}"


def darken(hex_color, factor=0.35):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    r = max(0, int(r * (1 - factor)))
    g = max(0, int(g * (1 - factor)))
    b = max(0, int(b * (1 - factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def draw_background(canvas):
    canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill=BG, outline="")


def draw_board_grid(canvas, bx, by):
    canvas.create_rectangle(bx, by, bx + BOARD_W, by + BOARD_H, fill=BG, outline="")
    for c in range(COLS + 1):
        canvas.create_line(bx + c * CELL, by, bx + c * CELL, by + BOARD_H, fill=GRID, width=1)
    for r in range(ROWS + 1):
        canvas.create_line(bx, by + r * CELL, bx + BOARD_W, by + r * CELL, fill=GRID, width=1)


def draw_board_border(canvas, bx, by):
    canvas.create_rectangle(bx - 2, by - 2, bx + BOARD_W + 2, by + BOARD_H + 2,
                            outline=CYAN, width=3)


def draw_cell(canvas, x, y, color, size=CELL):
    canvas.create_rectangle(x + 1, y + 1, x + size - 1, y + size - 1, fill=color, outline="")
    canvas.create_rectangle(x + 1, y + 1, x + size - 1, y + 5, fill=lighten(color, 0.4), outline="")
    canvas.create_rectangle(x + 1, y + 1, x + 5, y + size - 1, fill=lighten(color, 0.25), outline="")
    canvas.create_rectangle(x + 1, y + size - 5, x + size - 1, y + size - 1, fill=darken(color, 0.4), outline="")
    canvas.create_rectangle(x + size - 5, y + 1, x + size - 1, y + size - 1, fill=darken(color, 0.25), outline="")


def draw_ghost_cell(canvas, x, y, size=CELL):
    canvas.create_rectangle(x + 2, y + 2, x + size - 2, y + size - 2,
                            outline=DIM, width=2, fill="")


def draw_ghost_piece(canvas, bx, by, cells, size=CELL):
    for (r, c) in cells:
        draw_ghost_cell(canvas, bx + c * size, by + r * size, size)


def draw_piece(canvas, bx, by, cells, color, size=CELL):
    for (r, c) in cells:
        draw_cell(canvas, bx + c * size, by + r * size, color, size)


def draw_locked_board(canvas, bx, by, board, size=CELL):
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c]:
                draw_cell(canvas, bx + c * size, by + r * size, board[r][c], size)


def draw_hud_panel(canvas, px, py):
    canvas.create_rectangle(px, py, px + PANEL_W, py + BOARD_H, fill=HUD_PANEL, outline=CYAN, width=2)


def draw_hud_text(canvas, px, py, score, level, rows_cleared, high_score):
    font_label = ("DejaVu Sans Mono", 14, "bold")
    font_value = ("DejaVu Sans Mono", 18, "bold")
    y = py + 20
    labels = [("SCORE", str(score)), ("LEVEL", str(level)), ("ROWS", str(rows_cleared)), ("HIGH SCORE", str(high_score))]
    for label, value in labels:
        canvas.create_text(px + 15, y, text=label, fill=CYAN, font=font_label, anchor="nw")
        y += 28
        canvas.create_text(px + 15, y, text=value, fill=WHITE, font=font_value, anchor="nw")
        y += 40


def draw_next_piece_label(canvas, px, py):
    canvas.create_text(px + PANEL_W // 2, py + 10, text="NEXT", fill=CYAN,
                        font=("DejaVu Sans Mono", 16, "bold"), anchor="n")


def draw_next_piece(canvas, px, py, cells, color, size=CELL):
    if not cells:
        return
    min_r = min(r for r, c in cells)
    max_r = max(r for r, c in cells)
    min_c = min(c for r, c in cells)
    max_c = max(c for r, c in cells)
    pw = (max_c - min_c + 1) * size
    ox = px + (PANEL_W - pw) // 2
    oy = py + 30
    for (r, c) in cells:
        draw_cell(canvas, ox + (c - min_c) * size, oy + (r - min_r) * size, color, size)


def draw_game_over_overlay(canvas, bx, by):
    canvas.create_rectangle(bx, by, bx + BOARD_W, by + BOARD_H, fill="", outline="")
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2 - 20,
                        text="GAME OVER", fill="#ff1744",
                        font=("DejaVu Sans Mono", 30, "bold"), anchor="center")
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2 + 20,
                        text="Press Enter to play again", fill=WHITE,
                        font=("DejaVu Sans Mono", 14, "bold"), anchor="center")
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2 + 50,
                        text="Press H to reset the high score", fill=WHITE,
                        font=("DejaVu Sans Mono", 14, "bold"), anchor="center")


def draw_paused_overlay(canvas, bx, by):
    canvas.create_text(bx + BOARD_W // 2, by + BOARD_H // 2,
                        text="PAUSED", fill=CYAN,
                        font=("DejaVu Sans Mono", 36, "bold"), anchor="center")


class TetrisGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Falling Blocks")
        self.root.resizable(False, False)

        self.sounds = None
        if Sounds is not None:
            try:
                self.sounds = Sounds(self.root, SOUNDS)
            except Exception:
                self.sounds = None

        self.canvas = tk.Canvas(self.root, width=WIN_W, height=WIN_H, bg=BG, highlightthickness=0)
        self.canvas.pack()

        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.level = 1
        self.rows_cleared = 0
        self.high_score = load_high_score()
        self.paused = False
        self.game_over = False
        self.hs_reset_shown = False

        self.current_piece = None
        self.current_color = None
        self.current_cells = None
        self.current_row = 0
        self.current_col = 0

        self.next_piece = None
        self.next_color = None
        self.next_cells = None

        self.piece_tag = "piece"
        self.ghost_tag = "ghost"
        self.overlay_tag = "overlay"
        self.hud_tag = "hud"

        self.root.bind("<Left>", self.on_left)
        self.root.bind("<Right>", self.on_right)
        self.root.bind("<Up>", self.on_up)
        self.root.bind("<Down>", self.on_down)
        self.root.bind("<space>", self.on_space)
        self.root.bind("<p>", self.on_pause)
        self.root.bind("<P>", self.on_pause)
        self.root.bind("<Return>", self.on_enter)
        self.root.bind("<m>", self.on_mute)
        self.root.bind("<M>", self.on_mute)
        self.root.bind("<h>", self.on_h)
        self.root.bind("<H>", self.on_h)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.spawn_piece()
        self.gravity_timer = 0
        if self.sounds:
            self.sounds.start_music("music")
        self.tick()

    def get_fall_interval(self):
        return max(100, 800 - (self.level - 1) * 70)

    def spawn_piece(self):
        if self.next_piece is not None:
            self.current_piece = self.next_piece
            self.current_color = self.next_color
            self.current_cells = self.next_cells
        else:
            self.current_piece = random.choice(list(PIECE_SHAPES.keys()))
            self.current_color = PIECE_COLORS[self.current_piece]
            self.current_cells = PIECE_SHAPES[self.current_piece]

        self.current_row = 0
        self.current_col = (COLS - 3) // 2

        self.next_piece = random.choice(list(PIECE_SHAPES.keys()))
        self.next_color = PIECE_COLORS[self.next_piece]
        self.next_cells = PIECE_SHAPES[self.next_piece]

        if self.check_collision(self.current_row, self.current_col, self.current_cells):
            self.game_over = True
            if self.sounds:
                self.sounds.play("game_over")
                self.sounds.stop_music()

    def check_collision(self, row, col, cells):
        for (r, c) in cells:
            abs_r = row + r
            abs_c = col + c
            if abs_c < 0 or abs_c >= COLS or abs_r >= ROWS:
                return True
            if abs_r >= 0 and self.board[abs_r][abs_c]:
                return True
        return False

    def get_absolute_cells(self, row, col, cells):
        return [(row + r, col + c) for (r, c) in cells]

    def lock_piece(self):
        abs_cells = self.get_absolute_cells(self.current_row, self.current_col, self.current_cells)
        for (r, c) in abs_cells:
            if 0 <= r < ROWS and 0 <= c < COLS:
                self.board[r][c] = self.current_color
        if self.sounds:
            self.sounds.play("lock")
        self.clear_rows()
        self.spawn_piece()

    def clear_rows(self):
        rows_to_clear = []
        for r in range(ROWS):
            if all(self.board[r][c] for c in range(COLS)):
                rows_to_clear.append(r)

        num_cleared = len(rows_to_clear)
        if num_cleared == 0:
            return

        for r in sorted(rows_to_clear, reverse=True):
            del self.board[r]
            self.board.insert(0, [None] * COLS)

        score_map = {1: 100, 2: 300, 3: 500, 4: 800}
        self.score += score_map.get(num_cleared, 0) * self.level
        self.rows_cleared += num_cleared

        if self.sounds:
            if num_cleared == 4:
                self.sounds.play("tetris")
            else:
                self.sounds.play("clear")

        new_level = (self.rows_cleared // 10) + 1
        if new_level > self.level:
            self.level = new_level
            if self.sounds:
                self.sounds.play("level_up")

        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)

    def move_piece(self, dr, dc):
        if self.game_over or self.paused:
            return
        new_row = self.current_row + dr
        new_col = self.current_col + dc
        if not self.check_collision(new_row, new_col, self.current_cells):
            self.current_row = new_row
            self.current_col = new_col

    def rotate_cells_cw(self, cells):
        return [(-c, r) for (r, c) in cells]

    def on_left(self, event=None):
        if not self.game_over and not self.paused:
            self.move_piece(0, -1)
            if self.sounds:
                self.sounds.play("move")

    def on_right(self, event=None):
        if not self.game_over and not self.paused:
            self.move_piece(0, 1)
            if self.sounds:
                self.sounds.play("move")

    def on_up(self, event=None):
        if self.game_over or self.paused:
            return
        rotated = self.rotate_cells_cw(self.current_cells)
        if not self.check_collision(self.current_row, self.current_col, rotated):
            self.current_cells = rotated
            if self.sounds:
                self.sounds.play("rotate")
        elif not self.check_collision(self.current_row, self.current_col - 1, rotated):
            self.current_cells = rotated
            self.current_col -= 1
            if self.sounds:
                self.sounds.play("rotate")
        elif not self.check_collision(self.current_row, self.current_col + 1, rotated):
            self.current_cells = rotated
            self.current_col += 1
            if self.sounds:
                self.sounds.play("rotate")

    def on_down(self, event=None):
        if self.game_over or self.paused:
            return
        new_row = self.current_row + 1
        if not self.check_collision(new_row, self.current_col, self.current_cells):
            self.current_row = new_row
            self.score += 1
            if self.score > self.high_score:
                self.high_score = self.score

    def on_space(self, event=None):
        if self.game_over or self.paused:
            return
        if self.sounds:
            self.sounds.play("hard_drop")
        rows_dropped = 0
        while not self.check_collision(self.current_row + 1, self.current_col, self.current_cells):
            self.current_row += 1
            rows_dropped += 1
        self.score += rows_dropped * 2
        if self.score > self.high_score:
            self.high_score = self.score
        self.lock_piece()

    def on_pause(self, event=None):
        if self.game_over:
            return
        self.paused = not self.paused

    def on_enter(self, event=None):
        if not self.game_over:
            return
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.level = 1
        self.rows_cleared = 0
        self.hs_reset_shown = False
        self.paused = False
        self.game_over = False
        self.current_piece = None
        self.current_color = None
        self.current_cells = None
        self.current_row = 0
        self.current_col = 0
        self.next_piece = None
        self.next_color = None
        self.next_cells = None
        self.gravity_timer = 0
        self.spawn_piece()
        if self.sounds:
            self.sounds.start_music("music")

    def on_mute(self, event=None):
        if self.sounds:
            self.sounds.toggle_mute()

    def on_h(self, event=None):
        if self.game_over:
            self.high_score = 0
            save_high_score(0)
            self.hs_reset_shown = True

    def on_close(self):
        save_high_score(self.high_score)
        self.root.destroy()

    def get_ghost_row(self):
        ghost_row = self.current_row
        while not self.check_collision(ghost_row + 1, self.current_col, self.current_cells):
            ghost_row += 1
        return ghost_row

    def tick(self):
        if not self.game_over and not self.paused:
            self.gravity_timer += 16
            if self.gravity_timer >= self.get_fall_interval():
                self.gravity_timer = 0
                new_row = self.current_row + 1
                if not self.check_collision(new_row, self.current_col, self.current_cells):
                    self.current_row = new_row
                else:
                    self.lock_piece()

        self.draw()
        self.root.after(16, self.tick)

    def draw(self):
        self.canvas.delete("all")
        draw_background(self.canvas)

        bx, by = BOARD_X, BOARD_Y
        draw_board_grid(self.canvas, bx, by)
        draw_locked_board(self.canvas, bx, by, self.board)

        if not self.game_over:
            ghost_row = self.get_ghost_row()
            ghost_abs = self.get_absolute_cells(ghost_row, self.current_col, self.current_cells)
            draw_ghost_piece(self.canvas, bx, by, ghost_abs)

            piece_abs = self.get_absolute_cells(self.current_row, self.current_col, self.current_cells)
            draw_piece(self.canvas, bx, by, piece_abs, self.current_color)

        draw_board_border(self.canvas, bx, by)

        px = bx + BOARD_W + 20
        py = by
        draw_hud_panel(self.canvas, px, py)
        draw_hud_text(self.canvas, px, py, self.score, self.level, self.rows_cleared, self.high_score)

        next_label_y = py + 322
        draw_next_piece_label(self.canvas, px, next_label_y)
        draw_next_piece(self.canvas, px, next_label_y + 20, self.next_cells, self.next_color)

        if self.game_over:
            draw_game_over_overlay(self.canvas, bx, by)
        elif self.paused:
            draw_paused_overlay(self.canvas, bx, by)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    game = TetrisGame()
    game.run()
