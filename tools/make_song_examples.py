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
from make_rpg_examples import stream, wait_for_room, GREY, CYAN, GREEN, RED, YELLOW, BOLD, END   # noqa: E402

OUT = chat_tab.HOME / "training" / "song_examples"
TRIES = 3

SYSTEM = """You write songs for Suno, the AI music maker. Answer every request with exactly these three parts and nothing else:

TITLE: the song's title
STYLE: what goes in Suno's "Style of Music" box: genre, mood, tempo, vocals and the main instruments, as short comma-separated tags, under 200 characters. Never name a real artist or band; Suno refuses them.
LYRICS:
the lyrics, with every part in square brackets on its own line: [Intro], [Verse 1], [Pre-Chorus], [Chorus], [Verse 2], [Bridge], [Outro], and so on. An instrumental part can be a tag alone, like [Guitar Solo] or [Instrumental Break].

Rules for the lyrics:
- Short lines that can be sung, most of them rhyming. Write the chorus out in full every time it comes back.
- Concrete pictures and real feelings, not greeting-card words. A chorus that is easy to remember.
- Backing vocals go in (parentheses). No chords, no notes for the singer, no markdown, no explanations.
- Usually two or three verses, a chorus and a bridge, under 3000 characters in all, unless the person asks for something else.
- If the person asks for a change, write the whole song again with the change made."""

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
ALONE = re.compile(r"intro|outro|instrumental|solo|break|interlude|drop|end|fade|build|hook|riff|beat|silence", re.I)
WORDS = re.compile(r"[a-z']+")


def parts(answer):
    """(title, style, lyrics) or None."""
    m = re.match(r"\s*TITLE:\s*(.+?)\s*\n\s*STYLE:\s*(.+?)\s*\n\s*LYRICS:\s*\n(.*)\Z", answer, re.S)
    return (m.group(1).strip(), m.group(2).strip(), m.group(3).strip()) if m else None


def rhymes(a, b):
    a, b = a.lower().strip(" .,!?;:'\"()-—"), b.lower().strip(" .,!?;:'\"()-—")
    if not a or not b:
        return False
    if a == b:
        return True
    return a[-2:] == b[-2:] or (len(a) > 3 and len(b) > 3 and a[-3:-1] == b[-3:-1])


def check(answer):
    """(ok, why not): the program's own checks of one song."""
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
    for name, sung in sections:
        if not sung and not ALONE.search(name):
            return False, f"an empty [{name}] (write the words out)"
    if any(re.match(r"^[A-G][#b]?m?\d?(\s+[A-G][#b]?m?\d?)+$", line) or re.search(r"\b(chords?|capo|bpm):", line, re.I)
           for line in body):
        return False, "chords or notes in the lyrics"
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
    if sung_lines and paired / sung_lines < 0.4:
        return False, f"hardly rhymes ({paired} of {sung_lines} lines)"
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

    def write(messages):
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
            ok, why = check(answer) if finished else (False, "cut off")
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
        song = write(messages)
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
