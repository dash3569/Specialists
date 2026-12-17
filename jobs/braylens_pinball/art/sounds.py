"""Makes the game's sounds: python3 sounds.py FOLDER. Original bell sounds and an original little waltz."""
import array, math, random, sys, wave
from pathlib import Path
R = 22050
STEP = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def hz(n):
    s = STEP[n[0]] + (1 if "#" in n else 0)
    return 440 * 2 ** ((s + 12 * (int(n[-1]) - 4)) / 12)


def add(buf, at, f, secs, vol, partials=((1, 1, 1), (2, .28, .6), (4, .1, .3)), attack=.004):
    """Adds one struck note. partials: (times the pitch, loudness, how long it rings)."""
    i0, n = int(at * R), int(secs * R)
    if len(buf) < i0 + n:
        buf.extend([0.0] * (i0 + n - len(buf)))
    for mul, loud, ring in partials:
        w = 2 * math.pi * f * mul / R
        if w > 2.8:
            continue
        fade = math.exp(-5.0 / (n * ring))
        c, s, cw, sw, e = 1.0, 0.0, math.cos(w), math.sin(w), vol * loud
        rise = max(1, int(attack * R))
        for i in range(n):
            c, s = c * cw - s * sw, s * cw + c * sw
            buf[i0 + i] += s * e * (i / rise if i < rise else 1) * (1 if i < n - 200 else (n - i) / 200)
            e *= fade


BELL = ((1, 1, 1), (2.0, .4, .7), (2.76, .25, .45), (5.4, .12, .2))
SOFT = ((1, 1, 1), (2, .12, .5))


def jingles(buf, at, vol, rng, n=7):
    for _ in range(n):
        add(buf, at + rng.uniform(0, .16), rng.uniform(3600, 5600), .16, vol * rng.uniform(.4, 1), ((1, 1, .7),))


def save(folder, name, buf, peak):
    top = max(abs(v) for v in buf)
    data = array.array("h", (int(v / top * peak * 32767) for v in buf))
    with wave.open(str(folder / f"{name}.wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(R); f.writeframes(data.tobytes())


def tune():
    beat = .52
    bars = [("G", "B4 2 D5 1"), ("Em", "G5 2 E5 1"), ("C", "E5 1 G5 1 C6 1"), ("D", "A5 3"),
            ("G", "G5 2 B5 1"), ("Em", "E5 1.5 F#5 .5 G5 1"), ("Am", "C5 1 E5 1 A5 1"), ("D", "F#5 3"),
            ("C", "E5 2 G5 1"), ("D", "F#5 1 A5 1 D6 1"), ("Bm", "D6 2 B5 1"), ("Em", "G5 3"),
            ("C", "A5 1 G5 1 E5 1"), ("Am", "C5 2 E5 1"), ("D", "D5 1 E5 1 F#5 1"), ("G", "G5 3")]
    chords = {"G": "G3 B3 D4", "Em": "E3 G3 B3", "C": "C3 G3 E4", "D": "D3 A3 F#4", "Am": "A3 C4 E4", "Bm": "B3 D4 F#4"}
    buf, at = [0.0] * R, 0.0
    for turn in (0, 1):
        for chord, melody in bars:
            low = chords[chord].split()
            pattern = [0, 1, 2] if turn == 0 else [0, 1, 2, 1, 2, 1]
            for i, p in enumerate(pattern):
                add(buf, at + i * 3 * beat / len(pattern), hz(low[p]), 1.5, .2 if i else .3, SOFT, .01)
            t, parts = at, melody.split()
            for note, beats in zip(parts[::2], map(float, parts[1::2])):
                add(buf, t, hz(note), 1.0 + beats * .5, .42)
                if turn == 1:
                    add(buf, t + beat / 2, hz(note) * 2, .9, .07)
                t += beats * beat
            at += 3 * beat
    end = int(at * R)
    for i in range(end, len(buf)):            # the last notes ring on into the start of the next time round
        buf[i - end] += buf[i]
    return buf[:end]


def main(folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(3)
    for i, n in enumerate(("G5", "A5", "B5", "D6", "E6", "G6")):
        b = []; add(b, 0, hz(n), .7, 1, BELL); jingles(b, 0, .16, rng); save(folder, f"pup{i}", b, .5)
    b = []
    add(b, 0, 190, .07, 1, ((1, 1, .8), (2.3, .4, .4)), .001); save(folder, "flip", b, .3)
    b = []
    for i, n in enumerate("D5 G5 B5 D6 G6".split()):
        add(b, i * .07, hz(n), .5, .5, BELL)
    jingles(b, .3, .2, rng, 14); save(folder, "launch", b, .42)
    b = []
    for i, n in enumerate("G5 B5 D6 G6 D6 G6 B6".split()):
        add(b, i * .13, hz(n), .9, .6, BELL)
    for n in "G4 B4 D5 G5 B5 D6".split():
        add(b, 1.0, hz(n), 1.8, .35, BELL)
    for k in range(6):
        jingles(b, .2 + k * .3, .16, rng)
    save(folder, "bonus", b, .6)
    b = []
    for i, n in enumerate("B4 A4 G4 D4".split()):
        add(b, i * .2, hz(n), .8, .6, SOFT, .015)
    save(folder, "lost", b, .4)
    b = []
    for i, n in enumerate("G4 A4 B4 D5 E5 G5 A5 B5 D6 G6".split()):
        add(b, i * .055, hz(n), .45, .4, SOFT)
    jingles(b, .1, .15, rng, 12); save(folder, "ramp", b, .36)
    b = []
    for i, n in enumerate("D6 G6 B6 D7".split()):
        add(b, i * .09, hz(n), .8, .5, BELL)
    jingles(b, .2, .2, rng, 14); save(folder, "prize", b, .5)
    b = []; add(b, 0, 150, .16, 1, ((1, 1, 1), (2, .4, .5)), .002); add(b, .03, 300, .14, .5, SOFT); save(folder, "sling", b, .4)
    b = []; add(b, 0, hz("B5"), .35, 1, BELL); add(b, .07, hz("E6"), .4, .8, BELL); save(folder, "lane", b, .36)
    b = []; add(b, 0, 420, .1, 1, ((1, 1, .8), (2.7, .4, .4)), .001); add(b, .05, hz("D6"), .5, .7, BELL); save(folder, "gift", b, .42)
    b = []; add(b, 0, 1500, .05, 1, ((1, 1, .6), (2.3, .3, .3)), .001); save(folder, "spin", b, .16)
    b = []
    for i, n in enumerate("G5 E5 C5 G4".split()):
        add(b, i * .1, hz(n), .5, .5, SOFT)
    for t in (.62, .78, .94):                  # tap, tap, tap: somebody is busy in there
        add(b, t, 900, .06, .5, ((1, 1, .7), (2.6, .4, .3)), .001)
    save(folder, "hole", b, .42)
    b = []; add(b, 0, 220, .12, .8, SOFT); add(b, .04, hz("G5"), .5, .5, BELL); add(b, .1, hz("D6"), .5, .5, BELL); save(folder, "kickout", b, .42)
    save(folder, "music", tune(), .2)


if __name__ == "__main__":
    main(sys.argv[1])
