"""STAR SWARM: a fixed-screen space shooter steered and fired with the mouse. P pauses.

World holds the rules of play and knows nothing about the screen, so it can be tested on its own.
App draws it with tkinter. Everything is laid out on a 360 x 270 grid of big "art pixels", which
is scaled up to fit whatever size the window is.
"""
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
import base64
import json
import math
import os
import random
import struct
import sys
import time
import tkinter as tk
import zlib

from soundkit import Sounds

W, H = 360, 270                 # the playfield, in art pixels (4:3)
STEP = 1 / 60                   # the rules always advance in steps of this many seconds
SHIP_Y = 232
SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "star_swarm.json")

WHITE, RED, GOLD, ORANGE = "#FFFFFF", "#F01818", "#FFC81E", "#FF8C00"
PINK, CYAN, VIOLET, GREY = "#FF6EB4", "#19DCE6", "#8C96FF", "#A0A0B4"

# ---------- pixel art: one letter per pixel, "." is see-through ----------
ART = {
    "moth": ({"a": "#F3E8C2", "b": "#F1D650", "c": "#F2BA10", "d": "#B49C45", "e": "#DB9608", "f": "#BE7908", "g": "#86580B", "h": "#C3052A", "i": "#5E3806"}, [
        "......................b.............b......................",
        ".......................ag.........ga.......................",
        "........................cd.......dc........................",
        "..acccce................icf.....fci................ecccca..",
        "bbaggggbabbi.............ec.....ce.............ibbabggggabb",
        "ggc...igdggddg...........ec.....ce...........gddggdgi...cgg",
        ".ec...fgi..ifedd..........gg.g.gg..........ddefi..igf...ce.",
        ".cag..ce....iiddbg.........gfbfg.........gbddii....ec..gac.",
        ".ccg.......gf.iicccg........cac........gcccii.fg.......gcc.",
        "...ei..di.ebceggigfbbc...ei.ccc.ie...cbbfgiggecbe.id..ie...",
        "...cg.eci..cccccefigfcb...i.ccc.i...bcfgifeccccc..ice.gc...",
        "...cciig....ifffffggiife..c.iii.c..efiiggfffffi....giicc...",
        "...gcei..ii..feffffffgigibee...eebigigffffffef..ii..iecg...",
        "....fcgiiibg.bbcccccccff.cf.hhh.fc.ffcccccccbb.gbiiigcf....",
        ".....gcbeii...cceefggfff.c.haaah.c.fffggfeecc...iiebcg.....",
        "......gccii...igeeeee....c.hhhhh.c....eeeeegi...iiccg......",
        "........ccc.gccc.....ebc.e.hhhhh.e.cbe.....cccg.ccc........",
        ".........gfdf...igbbceei.ii.hhh.ii.ieecbbgi...fdfg.........",
        "................bbcgfcf..ce.iii.ec..fcfgcbb................",
        "..............gbcgiece..cc.e...e.cc..eceigcbg..............",
        ".............dbiiifeb...ce.ecbce.ec...befiiibd.............",
        ".............bfiibcci...ee..fef..ee...iccbiifb.............",
        "............cc.ibcci.....e..cbc..e.....iccbi.cc............",
        "...........icf.fcg.......c..ccc..c.......gcf.fci...........",
        "...........icfec.............c.............cefci...........",
        "...........ice...............c...............eci...........",
    ]),
    "moth_dive": ({"a": "#FCF4D2", "b": "#F7E26D", "c": "#F6D02F", "d": "#F5BB0C", "e": "#DD9508", "f": "#B7750C", "g": "#875405", "h": "#C00E32", "i": "#603103"}, [
        "..................b.........b..................",
        "..................c.........c..................",
        ".................f...........f.................",
        ".................b...........b.................",
        "ddg..............c...........c..............gdd",
        "dcacccc..........d...........d..........ccccacd",
        ".dciiigcdc.......gbg.......gbg.......cdcgiiicd.",
        ".eeiii...cccg.....fee.ddd.eef.....gccc...iiiee.",
        "..gcgggbc..fab.......egcge.......baf..cbgggcg..",
        "..gbgggabdeiifaf...icdibidci...fafiiedbagggbg..",
        "...dg..fddddeigbd..eaeeaeeae..dbgieddddf..gd...",
        "....degi..iiigiibc.e..dad..e.cbiigiii..iged....",
        "....cbfgg.bbceefgcd...cac...dcgfeecbb.ggfbc....",
        ".....eggi.feedddffe.iidbdii.effdddeef.igge.....",
        ".......fggi.ifffdd.i..dbd..i.ddfffi.iggf.......",
        ".......dcdgddcefg.hah.gcg.hah.gfecddgdcd.......",
        "........edd.......hhhh...hhhh.......dde........",
        "..............fcd.ihhh.h.hhhi.dcf..............",
        "............gbffe..hhh.h.hhh..effbg............",
        "............bfed.fdi..hhh..idf.defb............",
        "...........cbde..ce.d.hhh.d.ec..edbc...........",
        "...........de....c..dd...dd..c....ed...........",
        "...........d.....c...ecace...c.....d...........",
        ".................ed.d.i.i.d.de.................",
        "..................d.fcfcfcf.d..................",
        "....................i.gfg.i....................",
        "....................ediiide....................",
        "......................ebe......................",
        ".....................e...e.....................",
        "......................beb......................",
        "......................dad......................",
        ".......................c.......................",
        ".......................d.......................",
    ]),
    "hornet": ({"a": "#FBBDDC", "b": "#EFAD43", "c": "#F99CCC", "d": "#F464BA", "e": "#A66481", "f": "#E73090", "g": "#BE1D75", "h": "#896013", "i": "#6A0E35"}, [
        "........c.........c........",
        ".........ce.....ec.........",
        "..........di...id..........",
        "eeee......gg...gg......eeee",
        "ccccee....gi...ig....eecccc",
        "ffffcae...ibaaabi...eacffff",
        ".cccccce..bbcacbb..ecccccc.",
        ".iaadddde.b.ddd.b.eddddaai.",
        "..ddfffffi..ddd..ifffffdd..",
        "....aaaccc.gi.ig.cccaaa....",
        ".........i.ggggg.i.........",
        "...........gdcdg...........",
        "........gii..i..iig........",
        ".......gf.i.....i.fg.......",
        ".......f..ihbbbhi..f.......",
        ".......f..i.hhh.i..f.......",
        ".......f....hhh....f.......",
        ".......f....bbb....f.......",
        ".............b.............",
        ".............f.............",
        ".............g.............",
    ]),
    "dragonfly": ({"a": "#E5C80B", "b": "#BDDFE5", "c": "#4CDDE3", "d": "#0DE9EB", "e": "#0EC5CB", "f": "#7495AE", "g": "#05A1A4", "h": "#0E6D75", "i": "#055456"}, [
        "...........gd.....dg...........",
        ".............d...d.............",
        ".............hg.gh.............",
        "..............e.e..............",
        "edcecei......iegei......iececde",
        "dcffhfbedeg...aaa...gedebfhffcd",
        ".ceffbbfcdegg.aaa.ggedcfbbffec.",
        "..dgcegbccged.aaa.degccbgecgd..",
        "...hhhiihi...........ihiihhh...",
        "...........ih..d..hi...........",
        ".....iggeggee.cbc.eeggeggi.....",
        "....igbecbegi.cbc.igebcebgi....",
        "...dhbfcce....gdg....eccfbhd...",
        "...ddcc........g........ccdd...",
        "..............cbc..............",
        "..............cbc..............",
        "...............g...............",
        "..............cbc..............",
        "..............dbd..............",
        "...............g...............",
    ]),
    "beetle": ({"a": "#C0C8F3", "b": "#45CB19", "c": "#92A0FB", "d": "#000000", "e": "#6567F7", "f": "#3445F1", "g": "#23256F"}, [
        "....ec.......ce....",
        ".....fg.....gf.....",
        ".....gc.....cg.....",
        "......f.....f......",
        ".......b...b.......",
        ".....fbab.babf.....",
        "..cc..bbb.bbb..cc..",
        ".cfff....f....fffc.",
        "af..fcag...gacf..fa",
        "a...feeac.caeef...a",
        "a..f.ecea.aece.f..a",
        "..fe.fcea.aecf.ef..",
        "..ce.fcea.aecf.ec..",
        ".cg...eef.fee...gc.",
        ".a....gff.ffg....a.",
        ".a...............a.",
    ]),
    "ship": ({"a": "#F9F9F9", "b": "#F5F5F5", "c": "#DBE5E4", "d": "#91ABAB", "e": "#059E9F"}, [
        ".............a.............",
        ".............a.............",
        ".............a.............",
        "............bab............",
        "............aaa............",
        "............aca............",
        "...........beeeb...........",
        "...........aeeea...........",
        "..........caeeeac..........",
        "..........bceeecb..........",
        "..........b.eee.b..........",
        ".........ba.eee.ab.........",
        ".......dc.a.eee.a.cd.......",
        ".......ab.b.eee.b.ba.......",
        "......bab.bbeeebb.bab......",
        ".....baea.bae.eab.aeab.....",
        "....abcea.bbbbbbb.aecba....",
        "...aabeea.bbbbbbb.aeebaa...",
        "..aabeeea.babdbab.aeeebaa..",
        ".aaeeeeeb.baeeeab.beeeeeaa.",
        "ddeeeaaaa.bb.e.bb.aaaaeeedd",
        "abaab.................baaba",
        "aade...................edaa",
        "a.........................a",
    ]),
    "flame": ({"a": "#FCFAED", "b": "#FEE705", "c": "#F55002", "d": "#F84200"}, [
        ".cac.",
        ".cac.",
        "dbabc",
        "dbabd",
        "dbbbd",
        ".cbc.",
        ".dbd.",
        ".ddc.",
        "..d..",
        "..c..",
        "..c..",
    ]),
    "logo": ({"a": "#F6BD07", "b": "#F9A405", "c": "#EF8D03", "d": "#E96002", "e": "#6D4102"}, [
        "........aaaaaaaaaaaa..aaaaaaaaaaaa....caaaaa......caaaaaaaaae.............bbbbbbbbbbbc..bbbb..........bbbb...cccccb......ccccccccce....cccc........cccce",
        ".......aaaaaaaaaaaae.aaaaaaaaaaaae...aaaaaaa......aaaaaaaaaaa............bbbbbbbbbbbb..dbbbe...eb....bbbb...ccccccb.....cbccccccccc...ccccb.....ecccccd.",
        "......aaaaa.............aaaac.......aaaacaaa....eaaaa....aaaaa.........cbbbbc.........ebbbe...dbb...cbbb...bccecccc....cbbcd....cccc.dccccbb..dcccccce..",
        "......aaaa.............eaaaa.......aaac.baaa....eaaa....caaaa..........cbbbe..........ebbbe..bbbb..cbbb...bbcd.cccc....bbbc....cccc..cbbcccc.dccccccce..",
        ".....aaaaaaaaaaa.......aaaa......eaaad..caaa...eaaaaaaaaaaaa..........cbbbbbbbbbbb...ebbbd.bbbbbb.ebbb...cbce..cbcc...cccccccccccce.ecbbcccccccccccce...",
        ".....aaaaaaaaaaa......eaaae.....eaaae..eaaae...aaaaaaaaaaaee..........bbbbbbbbbbbb...dbbbcebbbbbbebbbe..ecce..eccbe...ccccccccddde.eddcedccdddecddde....",
        ".....aaaaaaaaaaa......aaaa......aaaa...eaaa....aaaaaaaaaab............cbbbbbbbbbbb...cbbbbbbbbbbbbbbb...ddd...eccc...ddddddddddd...dddd.dddddd.dddd.....",
        "...........caaa......aaaa......aaaaaaaaaaaa...aaaa..aaaa.....................cccc...eccccccc.cccdddd..eddddddddddd...dddd.dddd....dddd..dddd..dddd......",
        "..........aaaaa......aaaa.....aaaaaaaaaaaaa...aaaa..aaaa....................ccccc...ecccccc..dddddd..edddddddddddd..dddde.dddd....dddd..ddd...dddd......",
        ".eaaaaaaaaaaaa......aaaa.....aaaaeeeeeaaaae..aaaa....aaaa..........ccccccccccccc...eccccee...ddddd..eddddeeeedddd...dddd...ddd...dddd...de...dddd.......",
        "eaaaaaaaaaaaae.....caaae....caaae.....daaae.daaae....eaaae........dcccccccccccce...cccee.....dddde..dddd.....eddde.dddd....dddd.eddde.......dddde.......",
        "ecccccccccccc......cccc.....cccc.......ccc..cccc......cccc........dddddddddddde....ddd........ddd...ddd.......ddd..ddd......ddd.eddd........dddd........",
    ]),
    "boom": ({"a": "#FDF8C5", "b": "#FCD512", "c": "#F98B04", "d": "#F95603", "e": "#E12D01", "f": "#7A1901"}, [
        "........f......f........ff",
        "..............fe........db",
        ".d.......eef..ed........dc",
        ".d..de...ebdeebd....dd....",
        "....ddefeebbddbceeeec.....",
        ".....feccddcbbdddccde.....",
        "......ebcddcbbddcbbde.....",
        "......ecabbbbbabbbcee.....",
        "......eddbbaaabbbdee......",
        "....eecdbcbaaabbbbcde.....",
        "....dddebdbaaabbeccbd.....",
        ".df....edbabbbabcdef.fdf..",
        ".df....edbbcbbbbdeef.dce..",
        "......febcddbbddbdf.......",
        "......eebedebceebdf.......",
        "......fcefeecdefde.......f",
        ".....e......de...fe.......",
        ".....f......e....ecf......",
        "db..........f.....e.......",
        "fc........df..............",
        "..........df.........e....",
    ]),
}

FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    ":": "00000 00100 00100 00000 00100 00100 00000", "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100", "-": "00000 00000 00000 01110 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 00110 00110", "+": "00000 00100 00100 11111 00100 00100 00000",
}

SOUNDS = {
    "fire": [("volume", 0.28), ("sweep", 1150, 420, 0.09, "triangle")],
    "enemy_fire": [("volume", 0.25), ("sweep", 520, 260, 0.12, "triangle")],
    "dive": [("volume", 0.26), ("sweep", 900, 260, 0.55, "triangle")],
    "explosion": [("volume", 0.45), ("noise", 0.28, "mid")],
    "explosion_big": [("volume", 0.6), ("noise", 0.6, "low")],
    "player_death": [("volume", 0.5), ("sweep", 700, 90, 0.35, "triangle"), ("noise", 0.7, "low")],
    "bonus_life": [("volume", 0.4), ("notes", "C5 E5 G5 C6 E6 C6", 0.08, "triangle")],
    "wave_clear": [("volume", 0.4), ("notes", "G4 B4 D5 G5 - G5", 0.11, "triangle")],
    "game_over": [("volume", 0.4), ("notes", "E4 D4 C4 A3 - A3", 0.22, "triangle")],
    "click": [("volume", 0.3), ("tone", 660, 0.05, "triangle")],
    "boss_warning": [("volume", 0.4), ("sweep", 220, 440, 0.35, "triangle"), ("rest", 0.1),
                     ("sweep", 220, 440, 0.35, "triangle"), ("rest", 0.1), ("sweep", 220, 440, 0.35, "triangle")],
    "boss_hit": [("volume", 0.22), ("sweep", 300, 180, 0.05, "triangle")],
    "boss_angry": [("volume", 0.45), ("sweep", 500, 120, 0.6, "triangle")],
    "boss_down": [("volume", 0.65), ("noise", 0.5, "mid"), ("noise", 1.3, "low")],
    "pulse": [("volume", 0.3), ("notes", "C3 - C3 - G2 - G2 - A2 - A2 - F2 - G2 -", 0.24, "sine")],
}

# ---------- the rules of play ----------

# kind: points, half width and half height for hits
KINDS = {"moth": (300, 18, 10), "hornet": (100, 10, 9), "dragonfly": (80, 11, 8), "beetle": (50, 8, 7),
         "boss": (3000, 32, 18)}
ROWS = [("moth", 2, 108, 36), ("hornet", 6, 38, 62), ("dragonfly", 8, 34, 84),
        ("beetle", 10, 29, 105), ("beetle", 10, 29, 124)]     # kind, how many, spacing, height
FIRE_GAP = 0.2                  # seconds between shots while the button is held
BONUS_EVERY = 10000


def levels(wave):
    """How hard a wave is. Everything has a limit, so late waves stay fair."""
    return {"groups": min(4, 1 + wave // 3),                 # dives going on at once
            "gap": max(0.9, 3.0 - 0.25 * wave),              # seconds between dives
            "speed": min(175, 92 + 8 * wave),                # how fast they dive
            "shots": min(8, 2 + wave // 2),                  # enemy shots on screen at once
            "shot_speed": min(165, 95 + 7 * wave),
            "sway": min(1.5, 0.75 + 0.06 * wave)}


BOSS_EVERY = 10                 # the Hive Queen comes after every so many waves
BOSS_Y = 70


def boss_levels(number):
    """How strong the first, second, third... Queen is. This has limits too."""
    return {"health": min(150, 40 + 20 * number),            # hits she can take
            "points": min(9000, 3000 * number),
            "fan": min(7, 1 + 2 * number),                   # shots in one fan (3, 5, 7)
            "gap": max(1.1, 2.1 - 0.2 * number),             # seconds between attacks
            "shot_speed": min(160, 105 + 10 * number),
            "brood": min(4, 1 + number)}                     # beetles with her at once


class Enemy:
    def __init__(self, kind, slot_x, slot_y):
        self.kind, self.slot_x, self.slot_y = kind, slot_x, slot_y
        self.points, self.hw, self.hh = KINDS[kind]
        self.x, self.y = slot_x, slot_y
        self.state = "formation"        # formation, dive, escort or return
        self.side, self.angle, self.time, self.reload, self.tilt = 1, 0.0, 0.0, 0.0, 0
        self.leader, self.offset = None, 0
        self.health, self.flash, self.attack, self.angry = 1, 0.0, 0, False      # only the Queen uses these


class World:
    """One game from the first wave to the last ship."""

    def __init__(self, high_score=0, rng=None):
        self.rng = rng or random.Random()
        self.high_score = high_score
        self.score, self.lives, self.wave = 0, 3, 1
        self.next_bonus = BONUS_EVERY
        self.ship_x = W / 2
        self.dead = 0.0                 # seconds until the next ship appears
        self.safe = 0.0                 # seconds of protection left
        self.over = False
        self.bosses = 0                 # how many Queens are beaten
        self.new_ship = False           # True once the ship after a lost one is ready
        self.firing = self.fire_now = False
        self.reload = 0.0
        self.clock = 0.0
        self.events = []                # names of sounds to play
        self.shots, self.enemy_shots = [], []
        self.bangs, self.sparks, self.labels = [], [], []
        self.start_wave()

    def start_wave(self):
        self.level = levels(self.wave)
        self.enemies = [Enemy(kind, W / 2 + (i - (count - 1) / 2) * gap, y)
                        for kind, count, gap, y in ROWS for i in range(count)]
        self.enemy_shots = []
        self.arrive = 1.6               # the swarm slides down into place
        self.banner = 2.2
        self.cleared = 0.0
        self.dive_wait = 1.5

    # --- the Hive Queen ---
    @property
    def boss(self):
        return next((e for e in self.enemies if e.kind == "boss"), None)

    def start_boss(self):
        self.boss_level = boss_levels(self.bosses + 1)
        queen = Enemy("boss", W / 2, BOSS_Y)
        queen.state, queen.y, queen.reload = "boss", -40, 0.6
        queen.health = queen.full = self.boss_level["health"]
        self.enemies, self.enemy_shots = [queen], []
        self.arrive, self.banner, self.cleared, self.dive_wait = 0.0, 2.6, 0.0, 2.0
        self.events.append("boss_warning")

    def move_boss(self, e, dt):
        e.time += dt
        e.flash = max(0.0, e.flash - dt)
        coming = min(1.0, e.time / 2.6)
        e.angle += (1.25 if e.angry else 0.85) * dt * (coming == 1.0)
        e.x = W / 2 + 118 * math.sin(e.angle)
        e.y = -40 + (BOSS_Y + 40) * math.sin(coming * math.pi / 2) + 7 * math.sin(e.angle * 2.3)
        if coming < 1.0 or not self.ship_here:
            return
        e.reload -= dt
        if e.reload <= 0:
            [self.boss_fan, self.boss_curtain, self.boss_brood][e.attack % 3](e)
            e.attack += 1
            e.reload = self.boss_level["gap"] * (0.7 if e.angry else 1.0)

    def boss_shot(self, x, y, angle):
        speed = self.boss_level["shot_speed"]
        self.enemy_shots.append([x, y, math.sin(angle) * speed, math.cos(angle) * speed])

    def boss_fan(self, e):
        """Shots spreading out, the middle one towards the ship."""
        aim = max(-0.7, min(0.7, math.atan2(self.ship_x - e.x, SHIP_Y - e.y)))
        count = self.boss_level["fan"]
        for i in range(count):
            self.boss_shot(e.x, e.y + 20, aim + (i - (count - 1) / 2) * 0.24)
        self.events.append("enemy_fire")

    def boss_curtain(self, e):
        """A row of shots straight down, wide enough apart for the ship, with one more left out."""
        hole = self.rng.randrange(6)
        for i in range(6):
            if i != hole:
                self.boss_shot(e.x + (i - 2.5) * 36, e.y + 8, 0.0)
        self.events.append("enemy_fire")

    def boss_brood(self, e):
        """Beetles that dive, and then stay near her and dive again."""
        homes = [x for x in (60, 140, 220, 300) if all(o.slot_x != x for o in self.enemies if o is not e)]
        self.rng.shuffle(homes)
        for x in homes[:max(0, min(2, self.boss_level["brood"] - (len(self.enemies) - 1)))]:
            beetle = Enemy("beetle", x, 116)
            beetle.x, beetle.y = e.x + (12 if x > e.x else -12), e.y + 14
            self.enemies.append(beetle)
            self.start_dive(beetle)

    def hurt_boss(self, e):
        e.health -= 1
        e.flash = 0.07
        if e.health <= 0:
            self.beat_boss(e)
            return
        self.events.append("boss_hit")
        if not e.angry and e.health <= e.full / 2:
            e.angry = True
            self.events.append("boss_angry")

    def beat_boss(self, e):
        self.bosses += 1
        for o in self.enemies:
            if o is not e:
                self.bang(o.x, o.y, 8)
        self.enemies, self.enemy_shots = [], []
        self.bang(e.x, e.y, 60)
        for i in range(9):              # a string of explosions all over her
            self.bangs.append([e.x + self.rng.uniform(-38, 38), e.y + self.rng.uniform(-18, 18), -0.12 * (i + 1)])
        self.labels.append([e.x, e.y - 6, 1.8, str(self.boss_level["points"])])
        self.events.append("boss_down")
        self.earn(self.boss_level["points"])

    # --- the player ---
    def steer(self, x):
        self.ship_x = max(15.0, min(W - 15.0, x))

    def press(self):
        self.firing = self.fire_now = True

    def release(self):
        self.firing = False

    def stop_firing(self):
        self.firing = self.fire_now = False

    @property
    def ship_here(self):
        return self.dead <= 0 and not self.over and self.lives > 0

    # --- one step of time ---
    def step(self, dt=STEP):
        self.clock += dt
        self.banner = max(0.0, self.banner - dt)
        self.arrive = max(0.0, self.arrive - dt)
        if self.lives > 0 and self.dead > 0:
            self.dead -= dt
            if self.dead <= 0:
                self.safe = 2.0
                self.new_ship = True
        elif self.lives <= 0 and not self.over:
            self.dead -= dt
            if self.dead <= 0:
                self.over = True
                self.events.append("game_over")
        else:
            self.safe = max(0.0, self.safe - dt)
        self.shoot(dt)
        self.move_swarm(dt)
        self.move_shots(dt)
        self.hits()
        self.effects(dt)
        if not self.enemies and self.lives > 0:
            if self.cleared == 0:
                self.events.append("wave_clear")
                self.enemy_shots = []
            self.cleared += dt
            if self.cleared > 1.6 and self.dead <= 0:
                if self.wave // BOSS_EVERY > self.bosses:
                    self.start_boss()
                else:
                    self.wave += 1
                    self.start_wave()

    def shoot(self, dt):
        self.reload = max(0.0, self.reload - dt)
        if (self.firing or self.fire_now) and self.ship_here and self.reload <= 0:
            self.shots.append([self.ship_x, SHIP_Y - 14])
            self.reload = FIRE_GAP
            self.fire_now = False       # a quick tap always gives its one shot
            self.events.append("fire")
        if not self.ship_here:
            self.fire_now = False

    def slot(self, e):
        """Where this enemy belongs in the swaying formation right now."""
        sway = 30 * math.sin(self.clock * self.level["sway"])
        drop = 150 * (self.arrive / 1.6) ** 2
        return e.slot_x + sway, e.slot_y - drop + 1.5 * math.sin(self.clock * 2 + e.slot_x * 0.05)

    def move_swarm(self, dt):
        for e in list(self.enemies):
            if e.state == "formation":
                e.x, e.y = self.slot(e)
                e.tilt = 0
            elif e.state == "dive":
                self.dive(e, dt)
            elif e.state == "escort":
                self.escort(e, dt)
            elif e.state == "boss":
                self.move_boss(e, dt)
            else:
                self.fly_back(e, dt)
        self.dive_wait -= dt
        groups = sum(e.state == "dive" for e in self.enemies)
        if self.dive_wait <= 0 and self.arrive <= 0 and self.ship_here and groups < self.level["groups"]:
            waiting = [e for e in self.enemies if e.state == "formation"]
            if waiting:
                moths = [e for e in waiting if e.kind == "moth"]
                self.start_dive(self.rng.choice(moths if moths and self.rng.random() < 0.2 else waiting))
                self.dive_wait = self.level["gap"] * self.rng.uniform(0.7, 1.3) * (0.6 if len(self.enemies) < 7 else 1)

    def start_dive(self, e):
        e.state, e.time, e.angle = "dive", 0.0, -0.2 if e.kind == "moth" else -1.2   # no room above a commander
        e.side = 1 if e.x > W / 2 else -1
        e.reload = 0.5
        self.events.append("dive")
        if e.kind == "moth":            # a commander brings two escorts
            near = sorted((o for o in self.enemies if o.state == "formation" and o.kind == "hornet"),
                          key=lambda o: abs(o.x - e.x))
            for o, offset in zip(near[:2], (-1, 1)):
                o.state, o.leader, o.offset, o.reload = "escort", e, offset, 1.0

    def dive(self, e, dt):
        """Loop up and outwards, then swoop down towards the ship. Never sharper than it can turn."""
        e.time += dt
        want = math.pi / 2
        if e.y < 165:
            aim = math.atan2(SHIP_Y + 30 - e.y, e.side * (self.ship_x - e.x))
            want = max(0.45, min(math.pi - 0.45, aim + 0.55 * math.sin(e.time * 3)))
        turn = 3.4 * dt
        e.angle += max(-turn, min(turn, want - e.angle))
        e.x = max(14, min(W - 14, e.x + e.side * math.cos(e.angle) * self.level["speed"] * dt))
        e.y += math.sin(e.angle) * self.level["speed"] * dt
        across = e.side * math.cos(e.angle)
        e.tilt = 0 if abs(across) < 0.3 else (1 if across > 0 else -1)
        self.enemy_fire(e, dt)
        if e.y > H + 24:
            self.go_home(e)

    def escort(self, e, dt):
        leader = e.leader
        if leader not in self.enemies or leader.state != "dive":
            e.leader = None
            if e.y < 40 or e.y > H:
                self.go_home(e)
            else:                       # the commander is gone: carry on alone
                e.state, e.time, e.angle, e.side = "dive", 0.0, math.pi / 2, 1
            return
        self.move_to(e, leader.x + e.offset * 30, leader.y + 22, self.level["speed"] * 1.8, dt)
        e.tilt = leader.tilt
        self.enemy_fire(e, dt)

    def go_home(self, e):
        e.state, e.leader, e.tilt = "return", None, 0
        e.y = -24                       # off the bottom, back in over the top

    def fly_back(self, e, dt):
        x, y = self.slot(e)
        if self.move_to(e, x, y, 130, dt):
            e.state = "formation"

    @staticmethod
    def move_to(e, x, y, speed, dt):
        far = math.hypot(x - e.x, y - e.y)
        if far <= speed * dt:
            e.x, e.y = x, y
            return True
        e.x += (x - e.x) / far * speed * dt
        e.y += (y - e.y) / far * speed * dt
        return False

    def enemy_fire(self, e, dt):
        e.reload -= dt
        if e.reload <= 0 and 50 < e.y < 180 and self.ship_here and len(self.enemy_shots) < self.level["shots"]:
            lean = max(-30, min(30, (self.ship_x - e.x) * 0.35))
            self.enemy_shots.append([e.x, e.y + 10, lean, self.level["shot_speed"]])
            e.reload = self.rng.uniform(0.6, 1.1)
            self.events.append("enemy_fire")

    def move_shots(self, dt):
        for s in self.shots:
            s[1] -= 300 * dt
        for s in self.enemy_shots:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
        self.shots = [s for s in self.shots if s[1] > -6]
        self.enemy_shots = [s for s in self.enemy_shots if s[1] < H + 6]

    def hits(self):
        for s in list(self.shots):
            for e in self.enemies:
                if abs(s[0] - e.x) <= e.hw + 1 and abs(s[1] - e.y) <= e.hh + 3:
                    self.shots.remove(s)
                    if e.kind == "boss":
                        self.hurt_boss(e)
                    else:
                        self.destroy(e)
                    break
        if not self.ship_here or self.safe > 0:
            return
        for s in self.enemy_shots:
            # the hull is narrow at the nose and wide at the wings
            if -11 < s[1] - SHIP_Y < 13 and abs(s[0] - self.ship_x) < (4 if s[1] < SHIP_Y else 10):
                self.enemy_shots.remove(s)
                self.lose_ship()
                return
        for e in self.enemies:
            if abs(e.x - self.ship_x) < e.hw * 0.8 + 7 and abs(e.y - SHIP_Y) < e.hh * 0.8 + 8:
                self.destroy(e)
                self.lose_ship()
                return

    def destroy(self, e):
        self.enemies.remove(e)
        points = e.points * (1 if e.state == "formation" else 2)      # double while flying
        self.earn(points)
        self.labels.append([e.x, e.y - 14, 0.8, str(points)])
        self.bang(e.x, e.y, 22 if e.kind == "moth" else 12)
        self.events.append("explosion_big" if e.kind == "moth" else "explosion")

    def earn(self, points):
        self.score += points
        self.high_score = max(self.high_score, self.score)
        while self.score >= self.next_bonus:
            self.lives += 1
            self.next_bonus += BONUS_EVERY
            self.events.append("bonus_life")
            self.labels.append([W / 2, 165, 1.6, "BONUS SHIP!"])

    def bang(self, x, y, sparks):
        self.bangs.append([x, y, 0.0])
        for _ in range(sparks):
            a, v = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(20, 95)
            self.sparks.append([x, y, math.cos(a) * v, math.sin(a) * v, self.rng.uniform(0.3, 0.7)])

    def lose_ship(self):
        self.lives -= 1
        self.dead = 1.3 if self.lives > 0 else 2.0
        self.enemy_shots = []
        self.bang(self.ship_x, SHIP_Y, 40)
        self.events.append("player_death")

    def effects(self, dt):
        for b in self.bangs:
            b[2] += dt
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        for t in self.labels:
            t[1] -= 14 * dt
            t[2] -= dt
        self.bangs = [b for b in self.bangs if b[2] < 0.36]
        self.sparks = [s for s in self.sparks if s[4] > 0]
        self.labels = [t for t in self.labels if t[2] > 0]


class Match:
    """One or two players taking turns, each with a World of their own: score, ships, wave and swarm."""

    def __init__(self, players=1, high_score=0, rng=None):
        self.worlds = [World(high_score, rng) for _ in range(players)]
        self.turn = 0

    @property
    def world(self):
        return self.worlds[self.turn]

    @property
    def two(self):
        return len(self.worlds) == 2

    @property
    def over(self):
        return all(w.over for w in self.worlds)

    def step(self):
        """One step of the game. True when the other player's turn begins now."""
        world = self.world
        world.step()
        lost, world.new_ship = world.new_ship or world.over, False
        if not (lost and self.two) or self.worlds[1 - self.turn].over:
            return False
        world.stop_firing()
        self.turn = 1 - self.turn
        self.world.high_score = max(w.high_score for w in self.worlds)
        return True

    def result(self):
        """The line that says who won."""
        a, b = (w.score for w in self.worlds)
        return "A DRAW!" if a == b else f"PLAYER {1 if a > b else 2} WINS!"


# ---------- the high score ----------

def load_high_score():
    try:
        with open(SAVE_FILE) as f:
            return max(0, int(json.load(f).get("high_score", 0)))
    except (OSError, ValueError, AttributeError, TypeError):
        return 0


def save_high_score(value):
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE, "w") as f:
            json.dump({"high_score": value}, f)
    except OSError:
        pass


# ---------- making pictures ----------

def flap(rows, body):
    """The second wing position: everything beyond the body is drawn in towards it."""
    w, mid = len(rows[0]), (len(rows[0]) - 1) / 2
    out = []
    for row in rows:
        new = ""
        for x in range(w):
            d = abs(x - mid)
            if d > body:
                d = body + (d - body) / 0.74
            source = round(mid + d if x > mid else mid - d)
            new += row[source] if 0 <= source < w else "."
        out.append(new)
    return out


def lean(rows, degrees):
    """The picture turned a little, for banking in a dive."""
    w, h = len(rows[0]), len(rows)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    nw, nh = int(w * abs(c) + h * abs(s)) + 1, int(h * abs(c) + w * abs(s)) + 1
    out = []
    for y in range(nh):
        row = ""
        for x in range(nw):
            dx, dy = x - (nw - 1) / 2, y - (nh - 1) / 2
            sx, sy = round(dx * c + dy * s + (w - 1) / 2), round(dy * c - dx * s + (h - 1) / 2)
            row += rows[sy][sx] if 0 <= sx < w and 0 <= sy < h else "."
        out.append(row)
    return out


def write(text, bold=True):
    """Text as rows of pixels."""
    rows = []
    for y in range(7):
        line = ""
        for ch in text:
            bits = FONT[ch].split()[y] if ch in FONT else "00000"
            if bold:
                bits = "".join("1" if "1" in pair else "0" for pair in zip(bits + "0", "0" + bits))
            line += bits + "0"
        rows.append(line[:-1].replace("0", ".").replace("1", "a"))
    return rows


def png(rows, colours, scale):
    """Rows of pixels, blown up with hard edges, as picture data tkinter can read."""
    w, h = len(rows[0]), len(rows)
    out_w, out_h = max(1, round(w * scale)), max(1, round(h * scale))
    rgba = {k: bytes.fromhex(v[1:]) + b"\xff" for k, v in colours.items()}
    rgba["."] = b"\0\0\0\0"
    across = [min(w - 1, int((x + 0.5) * w / out_w)) for x in range(out_w)]
    lines = [b"\0" + b"".join([rgba[row[x]] for x in across]) for row in rows]
    data = b"".join(lines[min(h - 1, int((y + 0.5) * h / out_h))] for y in range(out_h))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return base64.b64encode(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", out_w, out_h, 8, 6, 0, 0, 0))
                            + chunk(b"IDAT", zlib.compress(data, 1)) + chunk(b"IEND", b""))


def draw_queen():
    """The Hive Queen, painted from simple shapes: (rows, colours, colours when angry, colours when hit)."""
    wide, high, mid = 101, 56, 50
    grid = [["."] * wide for _ in range(high)]

    def oval(cx, cy, rx, ry, paint, tilt=0.0):
        """An oval on both sides. paint(r, x, y) gives the letter; r is 0 in the middle and 1 at the edge."""
        c, s = math.cos(tilt), math.sin(tilt)
        for y in range(high):
            for x in range(mid + 1):
                dx, dy = x - cx, y - cy
                r = math.hypot((dx * c + dy * s) / rx, (dy * c - dx * s) / ry)
                if r <= 1 and (letter := paint(r, x, y)):
                    grid[y][mid + x] = grid[y][mid - x] = letter

    def wing(r, x, y):
        if r > 0.9:
            return "k"
        if r > 0.76:
            return "g"
        if abs((y - 24) * 1.0 + (x - 6) * 0.34) % 7 < 1:       # veins
            return "d"
        return "v" if r > 0.42 else "p"

    def spot(r, x, y):
        return "k" if r > 0.84 else "y" if r > 0.56 else "r" if r > 0.26 else "w"

    oval(20, 40, 16, 9, wing, 0.55)                            # lower wings, then the upper ones over them
    oval(28, 20, 23, 12, wing, -0.42)
    oval(33, 18, 6, 5, spot)
    oval(23, 42, 4, 3.4, spot)
    for y in range(28, 54):                                    # striped tail, down to the sting
        half = round(8.5 * math.sqrt(max(0.0, 1 - ((y - 33) / 19) ** 2))) if y < 51 else 0
        for x in range(half + 1):
            letter = "k" if x == half and half else "o" if (y - 28) % 5 < 2 else "y" if x < half * 0.5 else "g"
            grid[y][mid + x] = grid[y][mid - x] = "r" if y >= 50 else letter
    oval(0, 23, 9.5, 9, lambda r, x, y: "k" if r > 0.88 else "g" if r > 0.6 or y > 26 else "y" if r > 0.3 else "w")
    oval(0, 12, 8, 6.5, lambda r, x, y: "k" if r > 0.86 else "g" if y > 13 else "y")
    oval(5, 12, 3, 3.2, lambda r, x, y: "w" if (x, y) == (4, 11) else "r")
    for x, top in ((0, 0), (4, 2), (8, 1)):                    # crown
        for y in range(top, 8):
            for side in (-1, 1):
                grid[y][mid + side * x] = "r" if y == top else "y"
                if y > top + 2:
                    grid[y][mid + side * (x + 1)] = "g"
    for i in range(4):                                         # jaws
        for side in (-1, 1):
            grid[17 + i][mid + side * (5 - i // 2)] = "w" if i == 3 else "o"
    calm = {"k": "#2A0A3A", "g": "#C98A10", "d": "#5A1E8C", "v": "#8A35D0", "p": "#D25AF0", "y": "#FFD23C",
            "r": "#F01830", "w": "#FFF6D8", "o": "#6E3A08"}
    angry = {**calm, "d": "#7A0A14", "v": "#D02828", "p": "#FF7830", "k": "#3A0508"}
    hit = {**dict.fromkeys(calm, "#FFFFFF"), "k": "#FFB0B0"}
    return ["".join(row) for row in grid], calm, angry, hit


def make_pictures():
    """Every picture in the game: name -> (rows, colours)."""
    pictures = {}
    for name, (colours, rows) in ART.items():
        pictures[name] = (rows, colours)
    for name, body in (("moth", 6), ("moth_dive", 6), ("hornet", 4), ("dragonfly", 3), ("beetle", 5)):
        colours, rows = ART[name]
        for frame, shape in enumerate((rows, flap(rows, body))):
            for tilt in (-1, 0, 1):
                pictures[f"{name}{frame}{tilt}"] = (lean(shape, -18 * tilt) if tilt else shape, colours)
    rows, *looks = draw_queen()
    for frame, shape in enumerate((rows, flap(rows, 10))):
        for look, colours in zip(("boss", "boss_angry", "boss_hit"), looks):
            pictures[f"{look}{frame}"] = (shape, colours)
    colours, rows = ART["boom"]
    pictures["boom0"] = (["".join(ch if math.hypot(x - 4.5, y - 4.5) < 4.2 + (x * y) % 3 * 0.5 else "."
                                  for x, ch in enumerate(r[8:18])) for y, r in enumerate(rows[5:15])], colours)
    pictures["boom1"] = (rows, colours)
    pictures["boom2"] = (["".join("." if (x * 7 + y * 5) % 3 == 0 else ch for x, ch in enumerate(r))
                          for y, r in enumerate(rows)], {**colours, **dict.fromkeys("abcdef", "#C83200")})
    colours, rows = ART["flame"]
    pictures["flame1"] = (rows[:4] + rows[6:], colours)
    colours, rows = ART["ship"]
    pictures["spare"] = ([r[::2] for r in rows[::2]], colours)
    return pictures


# ---------- the window ----------

LAYERS = ["stars", "shots", "swarm", "ship", "bangs", "hud", "panel", "button", "words", "edge"]


class Fence:
    """Four invisible lines the mouse can't cross, held by the screen itself (Linux with X11). Without them the game
    can only fetch the mouse back afterwards, and a click in that moment lands on another window. They disappear by
    themselves when the game closes, however it closes."""
    def __init__(self, size):
        self.x11, self.lines, self.where, self.size = None, [], None, size
        if not sys.platform.startswith("linux") or not os.environ.get("DISPLAY"):
            return
        try:
            import ctypes
            x11, fixes = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXfixes.so.3")
            x11.XOpenDisplay.restype = ctypes.c_void_p
            x11.XDefaultRootWindow.restype = fixes.XFixesCreatePointerBarrier.restype = ctypes.c_ulong
            x11.XDefaultRootWindow.argtypes = x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
            x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
            fixes.XFixesCreatePointerBarrier.argtypes = ([ctypes.c_void_p, ctypes.c_ulong] + [ctypes.c_int] * 6
                                                         + [ctypes.c_void_p])
            fixes.XFixesDestroyPointerBarrier.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            fixes.XFixesQueryVersion.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_int)] * 2
            screen = x11.XOpenDisplay(None)
            if not screen:
                return
            major, minor = ctypes.c_int(0), ctypes.c_int(0)
            if fixes.XFixesQueryVersion(screen, ctypes.byref(major), ctypes.byref(minor)) and major.value >= 5:
                self.x11, self.fixes, self.screen = x11, fixes, screen
        except (OSError, AttributeError):
            pass                                    # no fence: keep_mouse_in still fetches the mouse back

    def put(self, where):
        """Fence in (left, top, right, bottom) on the screen, or None to take the fence away."""
        if where == self.where or not self.x11:
            return
        for line in self.lines:
            self.fixes.XFixesDestroyPointerBarrier(self.screen, line)
        self.lines, self.where = [], where
        if where:
            x1, y1, x2, y2 = where
            root = self.x11.XDefaultRootWindow(self.screen)
            wide, high = self.size          # lines right across the screen: shorter ones leak at the corners
            for line in ((x1, 0, x1, high), (x2, 0, x2, high), (0, y1, wide, y1), (0, y2, wide, y2)):
                self.lines.append(self.fixes.XFixesCreatePointerBarrier(self.screen, root, *line, 0, 0, None))
        self.x11.XSync(self.screen, 0)


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("STAR SWARM")
        self.root.configure(bg="black")
        width = max(480, min(1080, int((self.root.winfo_screenheight() - 120) * 4 / 3) // 120 * 120))
        self.root.geometry(f"{width}x{width * 3 // 4}")
        self.root.minsize(360, 270)
        self.canvas = tk.Canvas(self.root, bg="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.sounds = Sounds(self.root, SOUNDS)
        self.pictures = make_pictures()
        self.images = {}                # (name) -> PhotoImage at the current scale
        self.scale, self.left, self.top = 0, 0, 0
        self.marks = {name: self.canvas.create_line(-9, -9, -9, -9, state="hidden") for name in LAYERS}
        self.pools = {}                 # (layer, type) -> [item, what it shows now] to use again each frame
        self.used = {}
        self.state = "title"
        self.match = Match(1, load_high_score())
        self.saved = self.world.high_score
        self.mouse = (W / 2, H / 2)
        self.buttons = []
        self.fence = Fence((self.root.winfo_screenwidth(), self.root.winfo_screenheight()))
        self.held = set()               # the mouse buttons held down to fire
        self.key_up = 0.0               # when the pause key was last let go
        self.ready_at = 0.0             # when the next player's turn screen came up
        self.fullscreen = True
        self.sure = False
        self.clock = 0.0
        self.owed = 0.0
        self.last = time.monotonic()
        rng = random.Random(7)
        self.stars = [[rng.uniform(0, W), rng.uniform(0, H), rng.choice((6, 10, 18)),
                       rng.choice((WHITE, WHITE, GREY, CYAN, "#E632E6", "#3C82FF", GOLD))] for _ in range(60)]
        c = self.canvas
        c.bind("<Motion>", self.on_move)
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<ButtonPress-3>", self.on_press)
        c.bind("<ButtonRelease-3>", self.on_release)
        c.bind("<Leave>", lambda e: self.keep_mouse_in())
        for key in ("p", "P"):
            self.root.bind(f"<KeyPress-{key}>", self.on_pause_key)
            self.root.bind(f"<KeyRelease-{key}>", self.on_pause_key_up)
        c.bind("<Configure>", lambda e: self.fit())
        self.root.bind("<FocusOut>", lambda e: self.root.after(250, self.pause_if_away))
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.update_idletasks()
        self.root.attributes("-fullscreen", True)
        self.fit()
        self.tick()

    @property
    def world(self):
        """The game of the player whose turn it is."""
        return self.match.world

    # --- size ---
    def fit(self):
        """Make the 4:3 playfield as big as the window allows, in the middle."""
        w, h = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        scale = max(0.5, min(w / W, h / H))
        self.left, self.top = (w - W * scale) / 2, (h - H * scale) / 2
        if scale != self.scale:
            self.scale = scale
            self.images = {}

    def to_field(self, event):
        return (event.x - self.left) / self.scale, (event.y - self.top) / self.scale

    # --- the mouse ---
    def on_move(self, event):
        self.mouse = self.to_field(event)

    def on_press(self, event):
        self.mouse = self.to_field(event)
        if self.state == "playing":
            self.world.steer(self.mouse[0])
            if not self.held:
                self.world.press()
            self.held.add(event.num)
            return
        if self.state == "ready":       # not at once: the last player may still be clicking away
            if self.clock - self.ready_at > 0.7:
                self.enter("playing")
            return
        if event.num != 1:
            return
        x, y = self.mouse
        for bx, by, bw, bh, action in self.buttons:
            if abs(x - bx) <= bw / 2 and abs(y - by) <= bh / 2:
                self.sounds.play("click")
                action()
                return

    def on_release(self, event):
        self.held.discard(event.num)
        if not self.held:
            self.world.release()

    def keep_mouse_in(self):
        """While playing, bring the mouse back if it leaves the playfield. Every menu lets it go, and so does
        another window taking over (that pauses the game)."""
        if self.state != "playing" or self.root.focus_displayof() is None:
            self.fence.put(None)
            return
        c = self.canvas
        left, top = c.winfo_rootx() + self.left, c.winfo_rooty() + self.top
        self.fence.put((max(0, int(left)), max(0, int(top)),
                        min(c.winfo_screenwidth(), int(left + W * self.scale)),
                        min(c.winfo_screenheight(), int(top + H * self.scale))))
        x, y = c.winfo_pointerx() - c.winfo_rootx(), c.winfo_pointery() - c.winfo_rooty()
        inside_x = int(min(max(x, self.left + 2), self.left + W * self.scale - 3))
        inside_y = int(min(max(y, self.top + 2), self.top + H * self.scale - 3))
        if abs(inside_x - x) >= 1 or abs(inside_y - y) >= 1:
            c.event_generate("<Motion>", warp=True, x=inside_x, y=inside_y)

    def pause_if_away(self):
        """Another window took over: pause, but not for a moment's interruption."""
        if self.root.focus_displayof() is None:
            self.pause()

    # --- the pause key ---
    def on_pause_key(self, event):
        # A key held down repeats as quick "up, down" pairs: those must not switch pause on and off.
        if time.monotonic() - self.key_up < 0.06:
            return
        if self.state == "playing":
            self.pause()
        elif self.state == "paused":
            self.resume()

    def on_pause_key_up(self, event):
        self.key_up = time.monotonic()

    # --- what the buttons do ---
    def enter(self, state):
        self.state = state
        self.sure = False
        self.buttons = []
        self.held.clear()
        if state != "playing":
            self.fence.put(None)
        self.world.stop_firing()
        self.canvas.configure(cursor="none" if state == "playing" else "")
        if state == "playing":
            self.sounds.start_music("pulse")
        else:
            self.sounds.stop_music()

    def start(self, players=1):
        self.match = Match(players, self.world.high_score)
        self.enter("playing")

    def start_two(self):
        self.start(2)

    def again(self):
        self.start(len(self.match.worlds))

    def pause(self):
        if self.state == "playing":
            self.enter("paused")

    def resume(self):
        self.enter("playing")

    def menu(self):
        self.save()
        self.enter("title")

    def toggle_sound(self):
        self.sounds.toggle_mute()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def reset_high_score(self):
        if not self.sure:
            self.sure = True
            return
        self.sure = False
        self.world.high_score = 0
        self.save()

    def save(self):
        if self.world.high_score != self.saved:
            self.saved = self.world.high_score
            save_high_score(self.saved)

    def quit(self):
        self.save()
        self.sounds.close()
        self.root.destroy()

    # --- time ---
    def tick(self):
        began = time.monotonic()
        passed, self.last = min(0.1, began - self.last), began
        self.keep_mouse_in()
        self.advance(passed)
        self.draw()
        spent = time.monotonic() - began
        self.root.after(max(1, int((STEP - spent) * 1000)), self.tick)

    def advance(self, seconds):
        self.clock += seconds
        for s in self.stars:
            s[1] += s[2] * seconds
            if s[1] > H:
                s[0], s[1] = random.uniform(0, W), 0
        if self.state != "playing":
            return
        world = self.world
        world.steer(self.mouse[0])
        self.owed += seconds
        while self.owed >= STEP:
            self.owed -= STEP
            if self.match.step():
                self.owed = 0.0
                self.ready_at = self.clock
                self.enter("ready")
                break
        for name in dict.fromkeys(world.events):
            self.sounds.play(name)
        world.events.clear()
        if self.match.over:
            self.world.high_score = max(w.high_score for w in self.match.worlds)
            self.save()
            self.enter("over")

    # --- drawing: canvas items are kept and used again, never piled up ---
    def item(self, layer, kind, coords, show, tags=()):
        pool = self.pools.setdefault((layer, kind), [])
        n = self.used.get((layer, kind), 0)
        self.used[layer, kind] = n + 1
        c = self.canvas
        if n == len(pool):
            new = c.create_image(0, 0, anchor="nw") if kind == "image" else c.create_rectangle(0, 0, 1, 1, width=0)
            c.tag_lower(new, self.marks[layer])
            pool.append([new, None, None, True])
        entry = pool[n]
        if entry[1] != (show, tags):
            c.itemconfigure(entry[0], **{"image" if kind == "image" else "fill": show, "tags": tags})
            entry[1] = (show, tags)
        if entry[2] != coords:
            c.coords(entry[0], *coords)
            entry[2] = coords
        if not entry[3]:
            c.itemconfigure(entry[0], state="normal")
            entry[3] = True

    def at(self, x, y):
        return round(self.left + x * self.scale), round(self.top + y * self.scale)

    def box(self, layer, x, y, w, h, colour):
        """A rectangle with its top left corner at x, y."""
        self.item(layer, "box", self.at(x, y) + self.at(x + w, y + h), colour)

    def image(self, name, rows, colours, zoom=1):
        if name not in self.images:
            if len(self.images) > 400:
                self.images = {}        # only after very many different texts
            data = png(rows, colours, self.scale * zoom)
            self.images[name] = tk.PhotoImage(master=self.root, data=data)
        return self.images[name]

    def picture(self, layer, name, x, y, zoom=1):
        rows, colours = self.pictures[name]
        self.item(layer, "image", self.at(x - len(rows[0]) * zoom / 2, y - len(rows) * zoom / 2),
                  self.image((name, zoom), rows, colours, zoom))

    def text(self, layer, words, x, y, colour=WHITE, zoom=1, bold=True):
        rows = write(words, bold)
        self.item(layer, "image", self.at(x - len(rows[0]) * zoom / 2, y - 3.5 * zoom),
                  self.image((words, colour, zoom, bold), rows, {"a": colour}, zoom), (words,))

    def button(self, words, x, y, w, h, colour, action):
        over = abs(self.mouse[0] - x) <= w / 2 and abs(self.mouse[1] - y) <= h / 2
        self.box("button", x - w / 2, y - h / 2, w, h, WHITE if over else colour)
        self.box("button", x - w / 2 + 1, y - h / 2 + 1, w - 2, h - 2, "#283050" if over else "#0C1020")
        self.text("words", words, x, y, WHITE if over else colour)
        self.buttons.append((x, y, w, h, action))

    def draw(self):
        if self.scale <= 0:
            return
        self.used = {}
        self.buttons = []
        for x, y, speed, colour in self.stars:
            self.box("stars", int(x), int(y), 1, 1, colour)
        self.draw_hud()
        if self.state == "title":
            self.draw_title()
        else:
            self.draw_world()
            if self.state == "paused":
                self.draw_paused()
            elif self.state == "ready":
                self.draw_ready()
            elif self.state == "over":
                self.draw_over()
        # black edges hide anything that flies outside the playfield
        w, h = self.canvas.winfo_width() / self.scale, self.canvas.winfo_height() / self.scale
        if self.left >= 1:
            self.box("edge", -w, -h, w, 3 * h, "#000000")
            self.box("edge", W, -h, w, 3 * h, "#000000")
        if self.top >= 1:
            self.box("edge", -w, -h, 3 * w, h, "#000000")
            self.box("edge", -w, H, 3 * w, h, "#000000")
        for key, pool in self.pools.items():
            for entry in pool[self.used.get(key, 0):]:
                if entry[3]:
                    self.canvas.itemconfigure(entry[0], state="hidden")
                    entry[3] = False

    def number(self, value, x, y):
        for i, ch in enumerate(f"{min(value, 999999):06d}"):
            self.text("hud", ch, x + (i - 2.5) * 8, y)

    def draw_hud(self):
        match = self.match
        self.text("hud", f"PLAYER {match.turn + 1}" if match.two and self.state != "title" else "SCORE", 40, 7, RED)
        self.number(self.world.score, 40, 17)
        if match.two and self.state != "title":
            other = match.worlds[1 - match.turn]
            self.text("hud", f"P{2 - match.turn} {other.score:06d}", 40, 28, GREY, 1, False)
        self.text("hud", "HIGH SCORE", 318, 7, RED)
        self.number(self.world.high_score, 318, 17)

    def draw_ship(self, x, y):
        flame = "flame" if int(self.clock * 14) % 2 else "flame1"
        for side in (-1, 1):
            self.picture("ship", flame, x + side * 5.5, y + 16)
        self.picture("ship", "ship", x, y)

    def draw_world(self):
        world = self.world
        self.picture("hud", "logo", W / 2, 9)
        beat = int(self.clock * 5) % 2
        for e in world.enemies:
            if e.kind == "boss":
                look = "boss_hit" if e.flash > 0 else "boss_angry" if e.angry else "boss"
                self.picture("swarm", f"{look}{int(self.clock * (9 if e.angry else 6)) % 2}", e.x, e.y)
                self.box("hud", 119, 22, 122, 6, GREY)
                self.box("hud", 120, 23, 120, 4, "#300010")
                self.box("hud", 120, 23, max(1, round(120 * e.health / e.full)), 4, RED if e.angry else GOLD)
                continue
            name = "moth_dive" if e.kind == "moth" and e.state == "dive" else e.kind
            frame = int(self.clock * 12) % 2 if e.state != "formation" else (beat + int(e.slot_x)) % 2
            self.picture("swarm", f"{name}{frame}{e.tilt}", e.x, e.y)
        for x, y in world.shots:
            self.box("shots", x - 0.5, y - 5, 1, 9, "#FFF000")
        for x, y, *_ in world.enemy_shots:
            self.box("shots", x - 1, y - 3, 2, 6, "#FF1E1E")
            self.box("shots", x - 0.5, y - 2, 1, 3, "#FFD2D2")
        if world.ship_here and not (world.safe > 0 and int(world.safe * 10) % 2):
            self.draw_ship(world.ship_x, SHIP_Y)
        for x, y, _, _, life in world.sparks:
            self.box("bangs", int(x), int(y), 2, 2, GOLD if life > 0.4 else ORANGE if life > 0.2 else "#C83200")
        for i in range(min(8, world.lives - 1)):
            self.picture("hud", "spare", 15 + i * 18, 258)
        self.text("hud", f"WAVE {world.wave:02d}", 328, 260, GOLD)
        for x, y, age in world.bangs:
            if age >= 0:                # some of the Queen's explosions come a little later
                self.picture("bangs", f"boom{min(2, int(age / 0.12))}", x, y)
        for words in (["THE HIVE QUEEN!" if world.boss else f"WAVE {world.wave:02d}"] if world.banner > 0 and world.enemies and self.state == "playing" else []):
            self.text("words", words, W / 2, 165, GOLD, 2)
        for x, y, _, words in world.labels:
            self.text("bangs", words, max(14, min(W - 14, x)), y, WHITE, 1, False)

    def draw_title(self):
        self.picture("hud", "logo", W / 2, 46 + 2 * math.sin(self.clock * 2), 2)
        frame = int(self.clock * 5) % 2
        for kind, x, label, colour in (("moth", 52, "COMMANDER", GOLD), ("hornet", 138, "HORNET", PINK),
                                       ("dragonfly", 222, "DRAGONFLY", CYAN), ("beetle", 306, "BEETLE", VIOLET)):
            self.picture("swarm", f"{kind}{frame}0", x, 92 + 2 * math.sin(self.clock * 3 + x))
            self.text("hud", label, x, 114, colour)
            self.text("hud", f"{KINDS[kind][0]} PTS", x, 125, WHITE, 1, False)
        self.text("hud", "DOUBLE POINTS WHILE THEY DIVE", W / 2, 139, GREY, 1, False)
        self.button("START 1 PLAYER", 110, 161, 134, 24, GOLD, self.start)
        self.button("START 2 PLAYERS", 250, 161, 134, 24, GOLD, self.start_two)
        self.choices(188, 100, (90, 180, 270))
        self.text("hud", "MOVE THE MOUSE TO STEER - HOLD A MOUSE BUTTON TO FIRE", W / 2, 211, WHITE, 1, False)
        self.text("hud", "PRESS P TO PAUSE", W / 2, 222, WHITE, 1, False)
        self.draw_ship(W / 2 + 130 * math.sin(self.clock * 0.7), 245)

    def choices(self, y, w, xs):
        """Sound, fullscreen and quit: the same three buttons on every menu."""
        self.button("SOUND: OFF" if self.sounds.is_muted() else "SOUND: ON", xs[0], y, w - 14, 18, CYAN, self.toggle_sound)
        self.button("WINDOWED" if self.fullscreen else "FULLSCREEN", xs[1], y, w - 14, 18, CYAN, self.toggle_fullscreen)
        self.button("QUIT", xs[2], y, w - 14, 18, RED, self.quit)

    def panel(self, y, h, colour):
        self.box("panel", 30, y, 300, h, colour)
        self.box("panel", 32, y + 2, 296, h - 4, "#000008")

    def draw_paused(self):
        self.panel(66, 130, GOLD)
        self.text("words", "PAUSED", W / 2, 86, GOLD, 2)
        self.button("RESUME", 110, 118, 126, 24, GOLD, self.resume)
        self.button("MAIN MENU", 250, 118, 126, 24, CYAN, self.menu)
        self.choices(150, 94, (86, 180, 274))
        self.text("words", "P ALSO RESUMES", W / 2, 178, GREY, 1, False)

    def draw_ready(self):
        """Between two turns: time to hand over the mouse."""
        turn = self.match.turn
        self.panel(78, 104, GOLD)
        if self.match.worlds[1 - turn].over:
            self.text("words", f"GAME OVER FOR PLAYER {2 - turn}", W / 2, 94, RED)
        self.text("words", f"PLAYER {turn + 1}", W / 2, 118, GOLD, 2)
        self.text("words", "IT IS YOUR TURN", W / 2, 140)
        if self.clock - self.ready_at > 0.7 and int(self.clock * 2.5) % 3:
            self.text("words", "CLICK WHEN YOU ARE READY", W / 2, 162, CYAN)

    def draw_over(self):
        world = self.world
        self.panel(52, 166, RED)
        self.text("words", "GAME OVER", W / 2, 72, RED, 2)
        top = max(w.score for w in self.match.worlds)
        best = top > 0 and top == world.high_score
        if self.match.two:
            for i, w in enumerate(self.match.worlds):
                self.text("words", f"PLAYER {i + 1}  {w.score:06d}", 110 + 140 * i, 94, GOLD if w.score == top else WHITE)
            self.text("words", self.match.result() + (" NEW HIGH SCORE!" if best else ""), W / 2, 107, GOLD)
        else:
            self.text("words", f"SCORE {world.score:06d}", W / 2, 94)
            self.text("words", "NEW HIGH SCORE!" if best else f"YOU REACHED WAVE {world.wave:02d}", W / 2, 107,
                      GOLD if best else GREY)
        self.button("RESTART", 110, 132, 126, 24, GOLD, self.again)
        self.button("MAIN MENU", 250, 132, 126, 24, CYAN, self.menu)
        self.choices(162, 94, (86, 180, 274))
        self.button("SURE? CLICK AGAIN" if self.sure else "RESET HIGH SCORE", W / 2, 194, 150, 16, GREY,
                    self.reset_high_score)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
