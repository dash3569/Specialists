"""Make training examples for a storytelling AI: the main AI writes what a person asks for and then the story, and the
program checks every story. Four kinds: short stories, stories in chapters (with "next" turns), stories from the practice
RPG adventures, and cutscene scripts. Kept ones go to training/story_examples/examples.jsonl.

Run it in a terminal to watch:  python3 tools/make_story_examples.py [--stories 200] [--until 07:30]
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
import storyteller                                 # noqa: E402
from make_rpg_examples import stream, wait_for_room, GREY, CYAN, GREEN, RED, YELLOW, BOLD, END   # noqa: E402

OUT = chat_tab.HOME / "training" / "story_examples"
ADVENTURES = chat_tab.HOME / "training" / "rpg_examples"
TRIES = 3
SYSTEM = storyteller.SYSTEM

GENRES = ["fantasy", "science fiction", "horror", "mystery", "western", "post-apocalyptic", "crime", "romance", "comedy",
          "adventure", "ghost story", "fairy tale", "cyberpunk", "war story", "sports story", "small-town drama", "heist",
          "survival", "space opera", "detective noir", "children's bedtime story", "fable", "superhero", "historical"]
TOPICS = ["a lighthouse keeper who finds a message in a bottle", "two rival chefs stuck in a snowstorm", "a robot that wants to be a farmer",
          "a thief who steals the wrong painting", "a girl who can hear the dead", "the last train out of a dying city",
          "a dragon who is afraid of fire", "a detective with one day left before retirement", "a family road trip gone wrong",
          "a soldier writing letters home", "a haunted pawn shop", "an old man and a stray dog", "a colony ship that wakes up early",
          "a magician who loses her magic", "a small town where everyone lies on Tuesdays", "a cowboy hunting a ghost horse",
          "two kids who find a door in the woods", "a mechanic who fixes time machines", "a knight who refuses to fight",
          "a hacker who finds her own obituary", "a storm that brings strangers to an inn", "a widow who opens a bakery",
          "a pirate who gets seasick", "the night the power went out for good", "a boxer's last fight", "a wish that goes wrong"]
ASK_SHORT = ("You are a person asking an AI storyteller for a story. Type one request the way a real person types, often casual, "
             "one to three sentences. {how} Write only the request.")
HOWS = ["Ask for a {genre} story about {topic}.", "Ask for a short story about {topic}; say the mood you want.",
        "Ask for a {genre} story about {topic} and name the main character.", "Ask for a funny story about {topic}.",
        "Ask for a {genre} story about {topic} with a twist ending.", "Ask for a {genre} story about {topic}, told by the main character (\"I\")."]
ASK_CHAPTERS = ("You are a person asking an AI storyteller to start a long story that will go on in chapters. Type one request the "
                "way a real person types, one to three sentences: a {genre} story about {topic}. Write only the request.")
ASK_NEXT = ("You are reading a story an AI storyteller is writing for you in chapters. This is the last chapter:\n\n{chapter}\n\n"
            "Type what you say next, the way a real person types, short. {how} Write only that.")
NEXTS = ["Just ask for the next chapter.", "Ask for the next chapter and say one thing you want to happen in it.",
         "Ask for the next chapter and say which character you want more of."]
ASK_CUTSCENE = ("You are making a video game and ask an AI writer for a cutscene. Type one request the way a real person types, "
                "one to three sentences: a {genre} game, a scene where {scene}. The main characters are called {names}. {detail} "
                "Write only the request.")
SCENES = ["the hero meets the villain for the first time", "the party arrives at a ruined town", "a friend betrays the hero",
          "the crew wakes up on a strange planet", "the boss of the level reveals a secret", "the hero returns home after the war",
          "two rivals agree to work together", "a merchant warns the hero about the road ahead", "the hero's mentor dies",
          "the final battle is about to begin", "the hero finds a mysterious map", "the town is attacked at night"]
SCENES += ["two old friends say goodbye at a crossroads", "the hero talks their way past a guard", "somebody has eaten the last of the food",
           "a prisoner offers the hero a deal", "the crew votes on whether to turn back", "the hero gives back something they stole",
           "a child asks the hero a hard question", "the party finds someone already living in their hideout",
           "the hero loses a bet", "a messenger brings news nobody believes", "two siblings argue over what their father left them",
           "the villain asks the hero for help"]
# Names and places the AI doesn't reach for by itself (left alone it writes Elara, Kael and Jax in rainy Oakhaven every time)
PEOPLE = ["Agnes", "Tobias", "Ines", "Desmond", "Priya", "Walt", "Noor", "Hector", "Bridget", "Osman", "Lucille", "Pavel", "Yusuf",
          "Greta", "Clement", "Ruth", "Tomasz", "Odette", "Femi", "Harriet", "Ignacio", "Sunniva", "Barton", "Mei", "Lorcan", "Delphine",
          "Amos", "Zofia", "Curtis", "Imogen", "Rafael", "Nettie", "Dmitri", "Winnie", "Kofi", "Marguerite", "Stig", "Paloma", "Edwin", "Tamsin"]
PLACES = ["Pell's Crossing", "Saltmarsh Row", "Dunmoor", "Kettle Hill", "Port Harrow", "Three Wells", "Cinder Flats", "Marrow Bay", "Low Tansy",
          "Quarry Nine", "Gullet Pass", "Hobb's End", "Station Forty", "Windlass", "Red Clover", "the Sumps", "Tallow Street", "Brackwater"]
MOODS = ["It happens at noon on a hot, dry day.", "It is a clear, freezing morning.", "It happens in the middle of a noisy market.",
         "It is snowing.", "It is a windy afternoon.", "It happens at sunset, in fine weather.", "It happens in a warm, crowded kitchen.",
         "It happens on something that is moving, like a cart, a train or a ship.", "It is a quiet Sunday.", "Fog has come in."]
WORN = ["oakhaven", "aethelgard", "blackwood"]       # places the AI uses again and again


def cutscene_ask(genre):
    """What to ask the pretend person for: other names each time, and often a place or the weather."""
    detail = random.choice((f"The place is called {random.choice(PLACES)}.", random.choice(MOODS),
                            f"The place is called {random.choice(PLACES)}. {random.choice(MOODS)}"))
    return ASK_CUTSCENE.format(genre=genre, scene=random.choice(SCENES), names=" and ".join(random.sample(PEOPLE, 2)), detail=detail)


ASK_RPG = ("Here is a role-playing game we played.\n\nSetting: {genre}\nThe party: {party}\n{idea}\nWhat happened:\n{events}\n\n"
           "{how}")
RPG_HOWS = ["Write this adventure as a story, like a chapter in a novel.", "turn this into a story please",
            "Can you write what happened as a short story? Tell it from {hero}'s side.",
            "write our adventure up as a story, make it exciting"]

CLICHES = ["shiver ran down", "little did", "the air was thick", "testament to", "tapestry", "a wave of", "barely above a whisper",
           "eyes widened", "let out a breath", "heart pounded", "in that moment", "unbeknownst", "the weight of", "elara",
           "a mix of", "sent shivers", "time seemed to", "it was as if"]
CHATTER = re.compile(r"^(?:sure|here is|here's|okay|of course|certainly|i hope|let me know|would you like|what do you think)\b", re.I | re.M)
NAME = re.compile(r"\b[A-Z][a-z]{2,}\b")
COMMON = {"The", "And", "But", "She", "Her", "His", "They", "Then", "When", "What", "There", "This", "That", "Chapter", "Title",
          "Setting", "Cutscene", "Not", "For", "With", "Its", "Their", "Was", "Now", "One", "Two", "Yes", "Just", "Even", "Only",
          "Still", "Who", "How", "Why", "Where", "All", "Some", "After", "Before", "Once", "From", "Into", "Over", "You", "Your",
          "Our", "Him", "Them", "Out", "Back", "God", "Every", "Each", "Nothing", "Something", "Maybe", "Well", "Like", "Too",
          "Behind", "Inside", "Outside", "Above", "Below", "Then", "Somewhere", "Someone", "Everyone", "Because", "While", "Until"}


def words(text):
    return len(re.findall(r"[A-Za-z']+", text))


def one_letter_apart(a, b):
    """True when one letter was added, left out or swapped with its neighbour, or changed in a longer name (short names
    with one letter changed, like Alex and Apex or Mara and Maya, are usually two different names)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        wrong = [i for i in range(len(a)) if a[i] != b[i]]
        return (len(wrong) == 1 and len(a) >= 6) or (len(wrong) == 2 and wrong[1] == wrong[0] + 1
                                   and a[wrong[0]] == b[wrong[1]] and a[wrong[1]] == b[wrong[0]])
    small, big = sorted((a, b), key=len)
    return any(big[:i] + big[i + 1:] == small for i in range(len(big)))


def changed_name(text, request=""):
    """(speaker, other spelling) when a cutscene spells a speaker's name in two ways (ELEAN and Elena), or None.
    Two names the person asked for are two people, however alike. A plural (the Millers) is fine."""
    def names(t):                                  # capitals in the middle of a sentence: names, not first words
        return {w.lower() for w in re.findall(r"(?<=[a-z,] )[A-Z][A-Za-z]{3,}\b", t)}
    speakers = {w.lower() for line in re.findall(r"^([A-Z][A-Za-z .'-]{0,30}): \S", text, re.M)
                for w in re.findall(r"[A-Za-z]{4,}", line)} - {"cutscene", "setting"}
    asked = names(request)
    # Whoever starts an [action] line twice or more, and is never a plain word: Elise, when the speaker is ELIAS
    starts = [w.lower() for w in re.findall(r"^\[([A-Z][A-Za-z]{4,})\b", text, re.M)]
    for speaker in sorted(speakers):               # one slip is enough here: "[Jordans slides the phone" or "[Sallucci kicks"
        for other in sorted(set(starts) - speakers - asked):
            if one_letter_apart(speaker, other) and not re.search(rf"\b{other}\b", text):
                return speaker.capitalize(), other.capitalize()
    acting = {w for w in starts if starts.count(w) > 1 and not re.search(rf"\b{w}\b", text)}
    for speaker in sorted(speakers):
        for other in sorted(acting - speakers - asked):
            if other[:3] == speaker[:3] and len(other) == len(speaker):
                return speaker.capitalize(), other.capitalize()
    for speaker in sorted(speakers):
        for other in sorted(names(text) | asked | speakers):
            if speaker in asked and other in asked:
                continue
            if other in (speaker + "s", speaker[:-1] if speaker.endswith("s") else ""):
                continue
            if one_letter_apart(speaker, other):
                return speaker.capitalize(), other.capitalize()
    return None


def check(answer, kind, request="", before=""):
    """(ok, why not): the program's own checks of one story. before: the chapters already written (for a next chapter)."""
    text = answer.strip()
    if re.search(r"\*\*|^#|```", text, re.M):
        return False, "markdown in the answer"
    if CHATTER.search(text[:200]) or CHATTER.search(text[-300:]):
        return False, "chatter before or after the story"
    if text and text[-1] not in ".!?\"”’)]*—":
        return False, "it stops in the middle"
    first = text.split("\n", 1)[0]
    head = {"short": "TITLE: ", "rpg": "TITLE: ", "chapter": "CHAPTER ", "cutscene": "CUTSCENE: "}[kind]
    if not first.startswith(head):
        return False, f"it doesn't start with {head.strip()}"
    size = words(text)
    low, high = {"short": (750, 1700), "chapter": (750, 1700), "rpg": (550, 1700), "cutscene": (230, 1200)}[kind]
    if re.search(r"\b(?:short|quick|brief)\b", request.lower()) and kind == "short":
        low = 500
    if not low <= size <= high:
        return False, f"{size} words (should be {low} to {high})"
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    if len(set(paragraphs)) < len(paragraphs):
        return False, "a paragraph is repeated"
    sentences = [s.strip().lower() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 30]
    if len(set(sentences)) < len(sentences):
        return False, "a sentence is repeated"
    found = [c for c in CLICHES if c in text.lower()]
    if len(found) >= 3:
        return False, f"clichés: {', '.join(found[:3])}"
    if kind == "cutscene":
        if not re.search(r"^SETTING: ", text, re.M):
            return False, "no SETTING line"
        body = [line for line in paragraphs[1:] if not line.startswith("SETTING: ")]
        bad = [line for line in body if not (re.match(r"^\[[^\]]+\]$", line) or re.match(r"^[A-Z][A-Za-z .'-]{0,30}: \S", line))]
        if bad:
            return False, f"a line that is neither [action] nor NAME: words: {bad[0][:50]}"
        speakers = {line.split(":", 1)[0] for line in body if not line.startswith("[")}
        boxed = [line for line in body if any(line.upper().startswith(f"[{name.upper()}: ") for name in speakers)]
        if boxed:
            return False, f"speech inside [brackets]: {boxed[0][:50]}"
        if len(speakers) < 2:
            return False, "fewer than two people speak"
        worn = [w for w in WORN if w in text.lower() and w not in request.lower()]
        if worn:
            return False, f"a worn-out place name: {worn[0].capitalize()}"
        changed = changed_name(text, request)
        if changed:
            return False, f"a name is spelled two ways: {changed[0]} and {changed[1]}"
    if kind == "rpg":
        if re.search(r"\b(?:XP|HP|RECORD|EVENT|GOLD [+-]|d20|quest log)\b", text):
            return False, "game words in the story"
        party = re.search(r"The party: (.*)", request)
        names = [n.strip().split()[0] for n in re.findall(r"([A-Z][\w' ]+?) \(", party.group(1))] if party else []
        missing = [n for n in names if n not in text]
        if missing:
            return False, f"a hero is missing from the story: {missing[0]}"
    if kind == "chapter" and before:
        old = {n for n in NAME.findall(before) if n not in COMMON}
        if old and not old & set(NAME.findall(text)):
            return False, "none of the earlier characters are in the next chapter"
        number = len(re.findall(r"^CHAPTER \d+", before, re.M)) + 1
        if not first.startswith(f"CHAPTER {number}"):
            return False, f"it should be CHAPTER {number}"
    named = re.search(r"\bnamed ([A-Z][a-z]+)", request)
    if named and named.group(1) not in text:
        return False, f"the name the person asked for is missing: {named.group(1)}"
    return True, ""


def ask(url, model, abilities, prompt, context, size=300):
    payload = {"model": model, "stream": False, "keep_alive": chat_tab.STAY,
               "options": {"num_ctx": context, "num_predict": size, "temperature": 1.0},
               "messages": [{"role": "user", "content": prompt}]}
    if "thinking" in abilities:
        payload["think"] = False
    with chat_tab.request(url + "/api/chat", payload, timeout=900) as r:
        text = json.loads(r.read()).get("message", {}).get("content", "")
    return text.strip().strip('"').strip()[:1200]


def adventure_request(how_pick=None):
    """A request to retell one of the practice adventures, or None when there are none."""
    games = [json.loads(p.read_text()) for p in sorted(ADVENTURES.glob("*.json"))]
    games = [g for g in games if len(g.get("events", [])) >= 6]
    if not games:
        return None
    game = random.choice(games)
    events = game["events"]
    start = random.randint(0, max(0, len(events) - 12))
    part = events[start:start + random.randint(6, 12)]
    party = ", ".join(f"{c['name']} ({c['cls']})" for c in game["party"])
    hero = random.choice(game["party"])["name"]
    idea = f"The adventure: {game['idea']}\n" if game.get("idea") and start == 0 else ""
    if game.get("story") and start > 0:
        idea += f"Before this: {game['story'][:600]}\n"
    how = (how_pick or random.choice(RPG_HOWS)).format(hero=hero)
    return ASK_RPG.format(genre=game["genre"], party=party, idea=idea, events="\n".join(f"- {e}" for e in part), how=how)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stories", type=int, default=1000)
    p.add_argument("--until", default="", help="stop at this time of day, like 07:30")
    p.add_argument("--kinds", default="", help="only these kinds, like cutscene,rpg (short, chapter, rpg, cutscene)")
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
    print(f"{BOLD}Making storytelling examples{END}\nAI: {model}\nKept so far: {kept}\nSaved in {examples}\nCtrl+C stops at any time.\n")

    def late():
        return deadline and time.time() >= deadline

    def write(messages, kind, request, before=""):
        nonlocal kept, thrown
        shown = [{"role": "user", "content": storyteller.SAMPLE_REQUEST}, {"role": "assistant", "content": storyteller.SAMPLE_SCENE}] if kind == "cutscene" else []
        for attempt in range(1, TRIES + 1):
            wait_for_room(url, model)
            print(f"{GREY}Storyteller ({kind}, try {attempt}):{END}")
            started = time.time()
            try:
                answer, finished = stream(url, model, abilities, SYSTEM, shown + messages, context, lambda t: print(t, end="", flush=True))
            except OSError as e:
                print(f"\n{RED}{e} Waiting a minute, then trying again.{END}\n")
                time.sleep(60)
                continue
            ok, why = check(answer, kind, request, before) if finished else (False, "cut off")
            took = time.time() - started
            if ok:
                kept += 1
                with examples.open("a") as f:
                    f.write(json.dumps({"kind": kind, "messages": [{"role": "system", "content": SYSTEM}] + messages +
                                        [{"role": "assistant", "content": answer.strip()}]}, ensure_ascii=False) + "\n")
                print(f"\n{GREEN}✔ Kept ({took:.0f} s). Kept: {kept}, thrown out: {thrown}{END}\n")
                return answer.strip()
            thrown += 1
            print(f"\n{RED}✘ Thrown out: {why} ({took:.0f} s). Kept: {kept}, thrown out: {thrown}{END}\n")
            if late():
                return None
        return None

    kinds = ["short", "short", "chapter", "rpg", "cutscene"]
    if a.kinds:
        kinds = [k.strip() for k in a.kinds.split(",") if k.strip()]
        wrong = [k for k in kinds if k not in ("short", "chapter", "rpg", "cutscene")]
        if wrong:
            p.error("unknown kind: " + ", ".join(wrong))
        print(f"Only making: {', '.join(kinds)}")
    for number in range(1, a.stories + 1):
        if late():
            print(f"{BOLD}It is {a.until}: stopping. Kept {kept} examples, threw out {thrown}.{END}")
            return
        kind = random.choice(kinds)
        genre, topic = random.choice(GENRES), random.choice(TOPICS)
        try:
            if kind == "short":
                request = ask(url, model, abilities, ASK_SHORT.format(how=random.choice(HOWS).format(genre=genre, topic=topic)), context)
            elif kind == "chapter":
                request = ask(url, model, abilities, ASK_CHAPTERS.format(genre=genre, topic=topic), context)
            elif kind == "cutscene":
                request = ask(url, model, abilities, cutscene_ask(genre), context)
            else:
                request = adventure_request()
                if request is None:
                    continue
        except (OSError, ValueError) as e:
            print(f"{RED}No request came ({e}); waiting a minute.{END}\n")
            time.sleep(60)
            continue
        print(f"{BOLD}{YELLOW}═══ Story {number} ({kind}) ═══{END}\n{CYAN}{BOLD}Person:{END}{CYAN} {request}{END}\n")
        messages = [{"role": "user", "content": request}]
        story = write(messages, kind, request)
        if kind != "chapter" or not story:
            continue
        chapters = story
        for _ in range(random.choice((1, 1, 2))):          # one or two "next" turns
            if late():
                break
            try:
                more = ask(url, model, abilities, ASK_NEXT.format(chapter=story[-3000:], how=random.choice(NEXTS)), context, 120)
            except (OSError, ValueError):
                break
            print(f"{CYAN}{BOLD}Person:{END}{CYAN} {more}{END}\n")
            messages = messages + [{"role": "assistant", "content": story}, {"role": "user", "content": more}]
            story = write(messages, "chapter", more, chapters)
            if not story:
                break
            chapters += "\n\n" + story
    print(f"{BOLD}Finished. Kept {kept} examples, threw out {thrown}.{END}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Stopped. Everything kept is saved in {OUT / 'examples.jsonl'}.{END}")
