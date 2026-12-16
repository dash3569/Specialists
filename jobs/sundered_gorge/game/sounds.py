"""Makes the game's sounds from waves and noise (nothing is downloaded).

soundkit.py (an unchanged copy of tools/soundkit.py) plays them. Its own beeps are too plain for a cave, so these are
made here in layers and handed to it as finished .wav files. To add a sound, add it to make_all() and to NAMES.
A screen plays one with window.play("door"). A sound that repeats while a screen is showing is that screen's "loop".
"""
import math
import os
import random

from soundkit import RATE, Sounds, write_wav

NAMES = ("click", "page", "dice", "step1", "step2", "bump", "door", "stuck", "locked", "room", "town", "torch", "coins",
         "miss", "hit", "wound", "shot", "fall", "down", "danger", "won", "lost", "magic", "heal", "flames", "cloth", "crash")


def layers(*parts):
    """Put sounds on top of each other. Each part is (start in seconds, loudness, samples)."""
    out = [0.0] * max(int(start * RATE) + len(samples) for start, _, samples in parts)
    for start, loud, samples in parts:
        for i, s in enumerate(samples, int(start * RATE)):
            out[i] += s * loud
    return out


def tone(start_hz, end_hz, seconds, fade=4.0, overtones=(1.0,), wobble=0.0, attack=0.004):
    """A note that may slide and fades away. overtones: how strong each higher part is. wobble: roughness."""
    n, out, turn = int(seconds * RATE), [], 0.0
    for i in range(n):
        t = i / n
        hz = start_hz * (end_hz / start_hz) ** t
        if wobble:
            hz *= 1 + wobble * math.sin(i / RATE * 45)
        turn += math.tau * hz / RATE
        level = min(1.0, i / (attack * RATE)) * math.exp(-fade * t) * min(1.0, (n - i) / 200)
        out.append(level * sum([a * math.sin(turn * k) for k, a in enumerate(overtones, 1) if a]))
    return out


def rush(seconds, start_hz, end_hz, fade=4.0, attack=0.004, seed=1):
    """Soft noise: gravel, paper, air. The two pitches say how bright it is at the start and the end."""
    rng, n, out, a, b = random.Random(seed), int(seconds * RATE), [], 0.0, 0.0
    for i in range(n):
        t = i / n
        k = 1 - math.exp(-math.tau * start_hz * (end_hz / start_hz) ** t / RATE)
        a += k * (rng.uniform(-1, 1) - a)
        b += k * (a - b)
        out.append(b * min(1.0, i / (attack * RATE)) * math.exp(-fade * t) * min(1.0, (n - i) / 200)
                   * min(6.0, 1 / math.sqrt(k)))
    return out


def echo(samples, gap, keep, times=3):
    """Repeats that get quieter, like a cave."""
    return layers((0, 1.0, samples), *((gap * i * (1 + 0.07 * (i % 2)), keep ** i, samples) for i in range(1, times + 1)))


def peak(samples, height):
    top = max(abs(s) for s in samples) or 1.0
    return [s / top * height for s in samples]


def footstep(seed, hz):
    """A boot on stone: a soft thump, then grit under the sole."""
    return echo(layers((0, 1.0, tone(hz, hz * 0.55, 0.09, 5)), (0, 0.5, rush(0.05, 1500, 500, 5, seed=seed)),
                       (0.05, 0.35, rush(0.12, 2600, 1300, 4, 0.03, seed + 9))), 0.11, 0.22, 2)


def heavy_door():
    """The latch lifts, the wood rubs softly over the stone, and the door comes to rest. No creak: the owner disliked it."""
    latch = layers((0, 1.0, tone(310, 250, 0.05, 5, (1, 0.5, 0.2))), (0, 0.4, rush(0.03, 2200, 900, 5)))
    rub = rush(0.5, 260, 420, 1.0, 0.15, 7)
    rest = layers((0, 1.0, tone(88, 48, 0.28, 4)), (0, 0.3, rush(0.14, 500, 150, 5, 0.008)))
    return echo(layers((0, 0.45, latch), (0.09, 0.3, latch), (0.16, 0.3, peak(rub, 1.0)), (0.6, 1.0, rest)), 0.14, 0.2, 2)


def burning():
    """Eight seconds of a torch: a breath of air, and crackles. Quiet at both ends, so it can repeat."""
    r, seconds = random.Random(12), 8.0
    n, out, air = int(seconds * RATE), [], 0.0
    for i in range(n):
        air += 0.05 * (r.uniform(-1, 1) - air)
        edge = min(1.0, i / RATE, (n - i) / RATE)
        out.append(air * edge * (0.5 + 0.2 * math.sin(i / RATE * 5.3) + 0.15 * math.sin(i / RATE * 8.9 + 1)))
    for k in range(70):
        loud, length, at = r.uniform(0.1, 1) ** 2, r.choice((25, 50, 110)), int(r.uniform(0.2, seconds - 0.3) * RATE)
        for j in range(length):
            out[at + j] += loud * r.uniform(-1, 1) * (1 - j / length)
    return out


def fighting():
    """The sounds of a fight. Soft and low on purpose: the owner dislikes harsh or buzzy ones."""
    drum = layers((0, 1.0, tone(95, 52, 0.4, 4)), (0, 0.25, rush(0.1, 600, 200, 5)))
    body = layers((0, 1.0, tone(105, 50, 0.22, 5)), (0.02, 0.5, rush(0.2, 700, 200, 4, 0.01, 4)))
    def notes(*which):                                      # (start, loudness, pitch)
        return layers(*((t, v, tone(hz, hz, 1.0, 4, (1, 0.35, 0.12), attack=0.02)) for t, v, hz in which))
    return {
        "miss": peak(rush(0.26, 500, 1700, 2, 0.1, 21), 0.13),
        "hit": peak(layers((0, 1.0, tone(170, 75, 0.14, 5)), (0, 0.6, rush(0.09, 1800, 500, 5, seed=22))), 0.28),
        "wound": peak(layers((0, 1.0, tone(120, 58, 0.22, 4)), (0, 0.4, rush(0.12, 800, 250, 5, seed=23))), 0.30),
        "shot": peak(layers((0, 0.7, tone(240, 170, 0.12, 5, (1, 0.3))), (0.03, 0.8, rush(0.2, 1500, 900, 3, 0.04, 24))), 0.18),
        "fall": peak(layers((0, 0.8, body), (0.16, 0.5, body)), 0.26),
        "down": peak(echo(layers((0, 1.0, body), (0.1, 0.6, tone(196, 147, 0.7, 3, (1, 0.3), attack=0.03))), 0.2, 0.25, 2), 0.28),
        "danger": peak(echo(layers((0, 0.8, drum), (0.24, 1.0, drum)), 0.19, 0.2, 2), 0.30),
        "won": peak(echo(notes((0, 0.7, 196), (0.16, 0.7, 247), (0.32, 0.8, 294), (0.5, 1.0, 392)), 0.21, 0.2, 2), 0.24),
        "lost": peak(echo(notes((0, 0.9, 196), (0.3, 0.9, 175), (0.62, 1.0, 131)), 0.23, 0.25, 2), 0.24),
        "magic": peak(echo(notes((0, 0.6, 440), (0.07, 0.6, 554), (0.14, 0.7, 659), (0.21, 0.6, 880)), 0.15, 0.3), 0.18),
        "heal": peak(echo(notes((0, 0.8, 330), (0.18, 0.8, 415), (0.36, 0.7, 494)), 0.2, 0.25, 2), 0.20),
        "flames": peak(layers((0, 1.0, rush(0.9, 400, 1100, 2.5, 0.12, 25)), (0.05, 0.5, tone(80, 60, 0.6, 3, attack=0.08))), 0.24),
        "cloth": peak(layers((0, 0.8, rush(0.16, 900, 1600, 3, 0.05, 26)), (0.2, 0.7, rush(0.14, 1500, 800, 3, 0.04, 27))), 0.13),
        "crash": peak(echo(layers((0, 1.0, body), (0.02, 0.8, rush(0.35, 1500, 300, 4, seed=28)), (0.18, 0.6, body)), 0.15, 0.25, 2), 0.34),
    }


def make_all():
    """name -> samples. The last number of each is how loud it is, 0 to 1."""
    bell, box = (1.0, 0.0, 0.5, 0.0, 0.25), (1.0, 0.6, 0.3)
    r = random.Random(5)
    rattle = [(t, v, layers((0, 1, rush(0.02, 5000, 2500, 5, seed=i)), (0, 0.8, tone(hz, hz * 0.9, 0.03, 5, box))))
              for i, (t, v, hz) in enumerate([(0.02 + k * 0.075 + r.uniform(0, 0.03), r.uniform(0.4, 1),
                                               r.uniform(700, 1500)) for k in range(9)])]
    thud = layers((0, 1.0, tone(120, 55, 0.2, 5)), (0, 0.5, rush(0.12, 900, 200, 5)))
    return {
        **fighting(),
        "click": peak(layers((0, 1, tone(520, 380, 0.05, 5, box)), (0, 0.4, rush(0.02, 3000, 1200, 5))), 0.16),
        "page": peak(layers((0, 0.7, rush(0.16, 1800, 5200, 1.5, 0.06, 2)), (0.15, 1, rush(0.12, 5200, 1500, 4, 0.02, 3))), 0.16),
        "dice": peak(layers(*rattle), 0.30),
        "step1": peak(footstep(1, 105), 0.26),
        "step2": peak(footstep(2, 92), 0.24),
        "bump": peak(layers((0, 1, tone(140, 70, 0.1, 5)), (0, 0.6, rush(0.1, 1100, 300, 5))), 0.22),
        "door": peak(heavy_door(), 0.32),
        "stuck": peak(echo(layers((0, 1, thud), (0.17, 0.8, thud)), 0.13, 0.25, 2), 0.36),
        "locked": peak(layers(*((t, v, layers((0, 0.8, tone(hz, hz * 0.97, 0.07, 5, (1, 0.2, 0.6, 0.1, 0.4))),
                                              (0, 0.6, rush(0.03, 4500, 2000, 5, seed=i))))
                                for i, (t, v, hz) in enumerate(((0, 1, 900), (0.09, 0.8, 1120), (0.2, 1, 870), (0.29, 0.6, 1040))))), 0.26),
        "room": peak(echo(layers((0, 0.8, tone(147, 147, 1.0, 4, (1, 0.5, 0.25), attack=0.03)),
                                 (0.16, 0.6, tone(220, 220, 1.0, 4, (1, 0.4, 0.2), attack=0.03)),
                                 (0.34, 0.5, tone(262, 262, 1.2, 4, (1, 0.3, 0.2), attack=0.03))), 0.19, 0.3), 0.24),
        "town": peak(echo(layers((0, 1, tone(392, 391, 1.4, 4, bell)), (0.42, 0.9, tone(330, 329, 1.6, 4, bell))), 0.23, 0.25), 0.24),
        "torch": peak(burning(), 0.10),
        # soft clinks of a purse: rounded tones, nothing harsh
        "coins": peak(layers(*((t, v, tone(hz, hz * 0.99, 0.16, 6, (1, 0.0, 0.3, 0.12))) for t, v, hz in (
            (0, 0.8, 1180), (0.07, 0.6, 1420), (0.13, 1, 1060), (0.22, 0.5, 1580), (0.3, 0.7, 1240)))), 0.16),
    }


def make_sounds(root):
    """The kit, loaded with every sound of the game."""
    kit = Sounds(root, {name: [("rest", 0.01)] for name in NAMES})
    for name, samples in make_all().items():
        write_wav(os.path.join(kit.folder, name + ".wav"), samples)
        kit.lengths[name] = len(samples) / RATE
    return kit
