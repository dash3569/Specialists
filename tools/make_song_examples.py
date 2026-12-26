"""Make training examples for a Suno songwriting AI: the main AI writes what a person asks for and then the song, and
the program checks every song. Only songs that pass are kept, in training/song_examples/examples.jsonl, each as the
instructions, the request (and sometimes a change asked for afterwards) and the answer.

Run it in a terminal to watch:  python3 tools/make_song_examples.py [--songs 200] [--until 12:00]
Ctrl+C stops it at any time; everything kept so far is already saved.
"""
import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import chat_tab                                    # noqa: E402
import settings_tab                                # noqa: E402
import songwriter                                  # noqa: E402
from make_rpg_examples import stream, wait_for_room, GREY, CYAN, GREEN, RED, YELLOW, BOLD, END   # noqa: E402

OUT = chat_tab.HOME / "training" / "song_examples"
TRIES = 3

SYSTEM = songwriter.SYSTEM

ASKER = ("You are a person asking an AI songwriter (a chat helper, not Suno itself) to write a song you will make with Suno. Type one request to it the way a real person "
         "types, often casual, sometimes in lower case, one to three sentences. {how} Write only the request.")
HOWS = ["Ask for a song about {topic} in the style of {genre}.",
        "Ask for a {genre} song about {topic}, and say what kind of singer you want.",
        "Ask for a song about {topic}; say the mood you want but leave the genre to the songwriter.",
        "Ask for a {genre} song and tell a short story from your own life about {topic} for it to be based on.",
        "Ask for a short, catchy {genre} song about {topic}, just a verse and a chorus or two.",
        "Ask for a {genre} song about {topic} and give one line or phrase you want in the chorus.",
        "Ask for a funny {genre} song about {topic}."]
GENRES = ["country", "outlaw country", "bluegrass", "classic rock", "southern rock", "hard rock", "heavy metal", "punk",
          "grunge", "pop", "synth-pop", "80s new wave", "dance pop", "R&B", "soul", "Motown", "blues", "delta blues", "jazz",
          "swing", "folk", "Irish folk", "sea shanty", "gospel", "hip hop", "boom bap rap", "trap", "reggae", "ska", "funk",
          "disco", "EDM", "house", "lo-fi", "indie rock", "emo", "power ballad", "acoustic singer-songwriter", "Tejano",
          "mariachi", "zydeco", "doo-wop", "surf rock", "rockabilly", "cinematic orchestral", "video game boss battle",
          "medieval tavern", "western", "children's song", "lullaby", "Christmas"]
TOPICS = ["an old pickup truck", "a dog that passed away", "falling in love at a laundromat", "a small town after the mill closed",
          "working the night shift", "a road trip with your best friend", "your grandmother's kitchen", "getting sober",
          "a breakup over text message", "winning against the odds", "a ghost in an old house", "a dragon guarding gold",
          "a spaceship far from home", "the end of the world", "a summer that never ends", "missing someone overseas",
          "raising kids", "being broke but happy", "a storm coming in", "a fishing trip", "a cat that runs the house",
          "a hero's last stand", "a tavern full of adventurers", "a robot learning to love", "fixing up an old house",
          "a wedding day", "a high school reunion", "leaving home at eighteen", "a farmer praying for rain", "a lighthouse keeper",
          "coffee on a Monday morning", "a lost treasure map", "a wasteland survivor", "a train that never stops",
          "the stars over the desert", "standing up to a bully", "a fire in the forge", "a soldier coming home",
          "a pirate crew", "a haunted highway", "video games all night", "a neighbor who mows at 6 a.m."]
CHANGES = ["make the chorus catchier", "make it more upbeat", "make it sadder", "add a bridge", "shorten it",
           "change it to a female singer", "make it more {genre}", "make the second verse tell more of the story",
           "it's too wordy, simplify it", "give it a stronger ending"]
ASK_CHANGE = ("You are a person using an AI songwriter. It just wrote you this song:\n\n{song}\n\nType one short request to "
              "change it, the way a real person types, about this: {change}. Write only the request.")

SECTION = re.compile(r"^\[([^\]]+)\]\s*$")
INSTRUMENTS = ["guitar", "banjo", "fiddle", "violin", "drum", "piano", "bass", "horn", "trumpet", "sax", "string", "synth",
               "organ", "harmonica", "mandolin", "accordion", "cello", "flute", "keys", "percussion", "steel", "808"]
SOUNDS = re.compile(r"\b(?:" + "|".join(INSTRUMENTS) + r")|\b(?:solo|fade|strum|swell|riff|instrumental|beat drops|sound of|"
                    r"music|silence|applause|crowd noise|thunder|rain falls|static|hum of|clang|strike)\b", re.I)
ALONE = re.compile(r"intro|outro|instrumental|solo|break|interlude|drop|end|fade|build|hook|riff|beat|silence|"
                   + "|".join(INSTRUMENTS) + r"|strum|swell|sound|music|crowd|applause|rain|wind|thunder|static", re.I)
WORDS = re.compile(r"[a-z']+")


def parts(answer):
    """(title, style, lyrics) or None."""
    m = re.match(r"\s*TITLE:\s*(.+?)\s*\n\s*STYLE:\s*(.+?)\s*\n\s*LYRICS:\s*\n(.*)\Z", answer, re.S)
    return (m.group(1).strip(), m.group(2).strip(), m.group(3).strip()) if m else None


def rime(word):
    """The end of a word from its last vowel sound on: night -> ight, away -> ay, fire -> ire, kick -> ick."""
    word = re.sub(r"[’']", "", word.lower())
    word = re.sub(r"in$", "ing", word)                      # workin' rhymes with working
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]                                    # dreams rhymes with seems
    m = re.search(r"([aeiouy]+[^aeiouy]*e?)$", word) if re.search(r"[^aeiouy]e$", word) and len(word) > 3 else None
    m = m or re.search(r"([aeiouy]+[^aeiouy]*)$", word)
    return m.group(1) if m else word


def rhymes(a, b):
    a, b = a.lower().strip(" .,!?;:'\"()-—"), b.lower().strip(" .,!?;:'\"()-—")
    if not a or not b or a == b:
        return False                                        # the same word again is not a rhyme
    ra, rb = rime(a), rime(b)
    if ra == rb:
        return True
    same_sound = [("ight", "ite"), ("ay", "ey"), ("ee", "ea"), ("ire", "yre"), ("own", "oun"), ("ow", "o"), ("ue", "oo"),
                  ("ain", "ane"), ("ore", "our"), ("ore", "oor"), ("ough", "uff"), ("ough", "off"), ("ome", "um"), ("umb", "um"),
                  ("eat", "eet"), ("ear", "eer"), ("ine", "ign"), ("ole", "oal"), ("ole", "oul"), ("oal", "oul"),
                  ("oor", "our"), ("eam", "eem"), ("ade", "ayed"), ("ise", "ize")]
    return any((ra.endswith(x) and rb.endswith(y)) or (ra.endswith(y) and rb.endswith(x)) for x, y in same_sound)


def check(answer, request=""):
    """(ok, why not): the program's own checks of one song; request is what the person asked for (only for a new song)."""
    got = parts(answer)
    if not got:
        return False, "not the TITLE / STYLE / LYRICS form"
    title, style, lyrics = got
    if len(title) > 80 or not title:
        return False, "a bad title"
    if not 20 <= len(style) <= 200:
        return False, f"the style is {len(style)} characters (should be 20 to 200)"
    if re.search(r"\b(style of|sounds? like|inspired by|à la|feat\.?)\b", style, re.I):
        return False, "the style names an artist"
    if re.search(r"\*\*|^#|```", answer, re.M):
        return False, "markdown in the answer"
    lines = [line.strip() for line in lyrics.splitlines() if line.strip()]
    sections, body = [], []
    for line in lines:
        m = SECTION.match(line)
        if m:
            sections.append([m.group(1), []])
        elif not sections:
            return False, "lyrics before the first [part]"
        else:
            sections[-1][1].append(line)
            body.append(line)
    names = [name.lower() for name, _ in sections]
    if not any(n.startswith("verse") for n in names) or not any("chorus" in n for n in names):
        return False, "no [Verse] or no [Chorus]"
    lyric_part = re.compile(r"^(?:verse|chorus|pre-chorus|post-chorus|bridge|refrain|hook)\b", re.I)
    for i, (name, sung) in enumerate(sections):
        cue_next = i + 1 < len(sections) and not lyric_part.match(sections[i + 1][0])   # [Bridge] then [Steel guitar solo]
        if not sung and lyric_part.match(name) and not cue_next:
            return False, f"an empty [{name}] (write the words out)"
    if any(re.match(r"^[A-G][#b]?m?\d?(\s+[A-G][#b]?m?\d?)+$", line) or re.search(r"\b(chords?|capo|bpm):", line, re.I)
           for line in body):
        return False, "chords or notes in the lyrics"
    for line in body:
        if line.startswith("(") and SOUNDS.search(line):
            return False, f"a sound note in (parentheses), which Suno would sing: {line[:50]}"
    if any(len(line) > 90 for line in body):
        return False, "a line too long to sing"
    size = len(lyrics)
    if size < 350:
        return False, "too short"
    if size > 3200:
        return False, "too long"
    paired = 0
    for _, sung in sections:
        ends = [(WORDS.findall(line.lower()) or [""])[-1] for line in sung if not line.startswith("(")]
        for i, end in enumerate(ends):
            if any(rhymes(end, ends[j]) for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(ends) and j != i):
                paired += 1
    sung_lines = sum(1 for line in body if not line.startswith("("))
    if sung_lines and paired / sung_lines < 0.45:
        return False, f"hardly rhymes ({paired} of {sung_lines} lines)"
    asked = request.lower()
    if re.search(r"\b(?:just|only) (?:a|one) verse|\bshort\b", asked):
        if sum(1 for n in names if n.startswith("verse")) > (1 if re.search(r"(?:just|only) (?:a|one) verse", asked) else 2) or size > 1800:
            return False, "the person asked for a short song"
    for line in re.findall(r"[\"“]([^\"”]{6,80})[\"”]?", request):   # a line the person wants in it
        words = re.sub(r"[^a-z ]", "", line.lower()).split()
        if words and " ".join(words[:4]) not in re.sub(r"[^a-z ]", "", lyrics.lower().replace("\n", " ")):
            return False, f"the line the person asked for is missing: {line[:40]}"
    for voice in ("female", "male", "woman", "man", "girl", "guy"):
        if re.search(rf"\b{voice}\b (?:singer|vocal|voice)", asked):
            wanted = "female" if voice in ("female", "woman", "girl") else "male"
            if not re.search(rf"\b{wanted}\b", style.lower()):
                return False, f"the person asked for a {wanted} singer"
    seen = {}
    for line in body:
        seen[line.lower()] = seen.get(line.lower(), 0) + 1
    if max(seen.values()) > 8:
        return False, "one line repeated too many times"
    return True, ""


def ask(url, model, abilities, prompt, context):
    """A short answer from the same AI, not shown as it comes."""
    payload = {"model": model, "stream": False, "keep_alive": chat_tab.STAY,
               "options": {"num_ctx": context, "num_predict": 300, "temperature": 1.0},
               "messages": [{"role": "user", "content": prompt}]}
    if "thinking" in abilities:
        payload["think"] = False
    with chat_tab.request(url + "/api/chat", payload, timeout=900) as r:
        words = json.loads(r.read()).get("message", {}).get("content", "")
    return words.strip().strip('"').strip()[:600]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--songs", type=int, default=1000)
    p.add_argument("--until", default="", help="stop at this time of day, like 12:00")
    a = p.parse_args()
    deadline = None
    if a.until:
        hour, minute = map(int, a.until.split(":"))
        now = time.localtime()
        deadline = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, hour, minute, 0, 0, 0, -1))
        if deadline <= time.time():
            deadline += 24 * 3600
    s = settings_tab.read_settings(settings_tab.SETTINGS)
    url = s.get("ollama_url", settings_tab.ADDRESS).rstrip("/")
    context = int(s.get("context_size", "32768")) if s.get("context_size", "").isdigit() else 32768
    model = s.get("model", "")
    abilities = chat_tab.models(url).get(model, set())
    OUT.mkdir(parents=True, exist_ok=True)
    examples = OUT / "examples.jsonl"
    kept = sum(1 for _ in examples.open()) if examples.exists() else 0
    thrown = 0
    print(f"{BOLD}Making Suno songwriting examples{END}\nAI: {model}\nKept so far: {kept}\nSaved in {examples}\n"
          f"Ctrl+C stops at any time.\n")

    def write(messages, request=""):
        """The checked song for these messages, or None after three failed tries."""
        nonlocal kept, thrown
        for attempt in range(1, TRIES + 1):
            wait_for_room(url, model)
            print(f"{GREY}Songwriter (try {attempt}):{END}")
            started = time.time()
            try:
                answer, finished = stream(url, model, abilities, SYSTEM, messages, context,
                                          lambda t: print(t, end="", flush=True))
            except OSError as e:
                print(f"\n{RED}{e} Waiting a minute, then trying again.{END}\n")
                time.sleep(60)
                continue
            ok, why = check(answer, request) if finished else (False, "cut off")
            took = time.time() - started
            if ok:
                kept += 1
                with examples.open("a") as f:
                    f.write(json.dumps({"messages": [{"role": "system", "content": SYSTEM}] + messages +
                                        [{"role": "assistant", "content": answer.strip()}]}, ensure_ascii=False) + "\n")
                print(f"\n{GREEN}✔ Kept ({took:.0f} s). Kept: {kept}, thrown out: {thrown}{END}\n")
                return answer.strip()
            thrown += 1
            print(f"\n{RED}✘ Thrown out: {why} ({took:.0f} s). Kept: {kept}, thrown out: {thrown}{END}\n")
        return None

    for number in range(1, a.songs + 1):
        if deadline and time.time() >= deadline:
            print(f"{BOLD}It is {a.until}: stopping. Kept {kept} examples, threw out {thrown}.{END}")
            return
        genre, topic = random.choice(GENRES), random.choice(TOPICS)
        how = random.choice(HOWS).format(genre=genre, topic=topic)
        try:
            request = ask(url, model, abilities, ASKER.format(how=how), context)
        except (OSError, ValueError) as e:
            print(f"{RED}No request came ({e}); waiting a minute.{END}\n")
            time.sleep(60)
            continue
        print(f"{BOLD}{YELLOW}═══ Song {number} ({genre}, {topic}) ═══{END}\n{CYAN}{BOLD}Person:{END}{CYAN} {request}{END}\n")
        messages = [{"role": "user", "content": request}]
        song = write(messages, request)
        if song and random.random() < 0.3 and not (deadline and time.time() >= deadline):
            change = random.choice(CHANGES).format(genre=random.choice(GENRES))
            try:
                more = ask(url, model, abilities, ASK_CHANGE.format(song=song, change=change), context)
            except (OSError, ValueError):
                continue
            print(f"{CYAN}{BOLD}Person:{END}{CYAN} {more}{END}\n")
            write(messages + [{"role": "assistant", "content": song}, {"role": "user", "content": more}])
    print(f"{BOLD}Finished. Kept {kept} examples, threw out {thrown}.{END}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Stopped. Everything kept is saved in {OUT / 'examples.jsonl'}.{END}")
