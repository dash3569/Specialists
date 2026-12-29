"""Storyteller in Chat: short stories, long stories in chapters, stories from the user's RPG adventures, and cutscene scripts.

SYSTEM is also what tools/make_story_examples.py teaches with. The app adds
fresh names to a request (fresh_names), shows the AI a sample cutscene when one is asked for (sample_for), and looks a finished cutscene over (look_over).
"""
import random
import re

SYSTEM = """You are a storyteller. Write what the person asks for, and nothing else: no greeting, no notes before or after, no questions at the end, no markdown.

Short story: start with a line "TITLE: " and the title, then a blank line, then the story. A complete story with a beginning, a middle and a real ending, 800 to 1500 words unless the person asks for another length.

A story in chapters: start with "CHAPTER 1: " and the chapter's name, then the chapter, 800 to 1500 words, ending at a point that makes the reader want the next one. When the person says next or asks for a change of direction, write the next chapter ("CHAPTER 2: ...") and keep every name, place and fact from the chapters before.

A story from a role-playing game: the person gives the party and what happened. Turn it into a chapter of a novel, 600 to 1500 words, in the past tense and the third person, with "TITLE: " first. Keep the heroes' names and what they did; add the feelings, sights and sounds the game left out. No dice, no game words like XP, HP or quest.

A cutscene for a game: start with "CUTSCENE: " and its name, then "SETTING: " and one or two sentences of where and when. Then the scene, one line each: what is seen or done in [square brackets], and speech as NAME: words. Keep it short: aim for 500 to 700 words, about 20 to 30 lines in all, and never more than 1200 words. At least two people speak. Spell every name the same way each time. End as soon as the scene has made its point, on a moment that leads into play.

How to write well:
- Show what happens through actions, details and talk instead of explaining feelings.
- Every character sounds like themselves. Give people plain, believable names.
- Plain, vivid words. No clichés like "a shiver ran down her spine", "little did they know", "the air was thick with", "a testament to" or "tapestry".
- Never repeat a paragraph or a sentence. Vary how sentences begin."""

# A cutscene of the right length and layout, written by Claude. The app and tools/make_story_examples.py show it to
# the AI as if it were an earlier answer. It is never saved with the practice examples.
SAMPLE_REQUEST = ("Can you write a cutscene for my fantasy game where Wren tries to cross the river, and Osk the ferryman won't take "
                  "her money?")
SAMPLE_SCENE = """CUTSCENE: The Fare

SETTING: A ferry landing on a wide brown river, early morning. Three goats are tied to the only post.

[Wren comes down the bank with a pack on one shoulder and mud to her knees. Osk sits on an upturned bucket, mending a net. He does not get up.]

WREN: How much to cross?

OSK: Depends who's asking.

WREN: Someone with four silver and no patience.

[She holds out the coins. Osk looks at her boots, then at the empty scabbard on her belt.]

OSK: Keep it. I took a man over last night. Paid me in gold. He had a sword too long for him, with a blue cord round the grip.

[Wren's hand goes to the scabbard. A scrap of the same blue cord still hangs from it.]

WREN: Was he hurt?

OSK: Limping. Laughing about it, though.

WREN: That's my brother. He laughs when he's scared.

OSK: Then he was very scared.

[Osk ties off the net, bites the thread and spits it into the water.]

OSK: He asked me to burn the boat once he was over. Gave me a second coin for it.

WREN: And you're still sitting next to it.

OSK: I've had this boat longer than I've had teeth missing. I told him yes and went to bed.

[A horn sounds from the woods behind them. The goats all turn their heads the same way. Wren does too.]

OSK: Friends of yours?

WREN: No.

OSK: Friends of his?

WREN: They were, until he took what they were guarding.

[Osk stands at last. He is much taller than he looked. He unties the goats one by one and slaps the first on the rump, and they trot off up the bank toward the horn.]

WREN: What are you doing?

OSK: Goats get in the way. It's what they're best at. Can you use a pole?

WREN: I can learn.

OSK: You can learn quickly.

[He throws her the long pole. She catches it badly. They shove the ferry off the mud together, and Osk jumps aboard as the first rider breaks out of the trees.]

RIDER: You there! Bring that boat back!

OSK: We're closed!

[An arrow thuds into the bucket where he was sitting. Osk stares at it.]

OSK: I liked that bucket.

WREN: I'll pay you for it.

OSK: You'll pay me by keeping us off the rocks. Left side. Now!

[The current takes the ferry and swings it round. Black rocks rise out of the water ahead. Wren plants the pole.]"""

# Names and places the AI doesn't reach for by itself (left alone it writes Elara, Kael and Jax in rainy Oakhaven every time)
PEOPLE = ["Agnes", "Tobias", "Ines", "Desmond", "Priya", "Walt", "Noor", "Hector", "Bridget", "Osman", "Lucille", "Pavel", "Yusuf",
          "Greta", "Clement", "Ruth", "Victor", "Odette", "Femi", "Harriet", "Martin", "Ada", "Barton", "Mei", "Lorcan", "Rosa",
          "Amos", "Hugo", "Curtis", "Nell", "Rafael", "Nettie", "Dmitri", "Winnie", "Kofi", "Martha", "Stig", "Paloma", "Edwin", "Tamsin"]
PLACES = ["Pell's Crossing", "Saltmarsh Row", "Dunmoor", "Kettle Hill", "Port Harrow", "Three Wells", "Cinder Flats", "Marrow Bay", "Low Tansy",
          "Quarry Nine", "Gullet Pass", "Hobb's End", "Station Forty", "Windlass", "Red Clover", "the Sumps", "Tallow Street", "Brackwater"]
# Goes at the end of the request itself: the AI ignored the same words among its instructions (tried 2026-12-29)
FRESH = """

(For anyone I haven't named, use these names: {people}. For a place I haven't named: {place}. Keep every name already used. No rain or storm unless I asked for it.)"""


def fresh_names(messages, chat_id):
    """What to add to the newest request so that a new story gets fresh names, or "" (a next chapter or a change keeps its own)."""
    asked = messages[-1]["content"]
    started = any(m["role"] == "assistant" for m in messages[:-1])
    if started and (re.search(r"\bnext\b", asked, re.I) or not re.search(r"\b(?:story|tale|cut[ -]?scene)\b", asked, re.I)):
        return ""
    pick = random.Random(f"{chat_id} {len(messages)}")
    return FRESH.format(people=", ".join(pick.sample(PEOPLE, 4)), place=pick.choice(PLACES))


LONGEST_CUTSCENE = 1200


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


def sample_for(messages):
    """The sample request and scene to put before the chat's own messages when the newest one is about a cutscene, else []."""
    if not messages:
        return []
    asked = messages[-1]["content"]
    earlier = next((m["content"] for m in reversed(messages[:-1]) if m["role"] == "assistant"), "")
    about = re.search(r"\bcut[ -]?scenes?\b", asked, re.I)
    if not about and earlier.lstrip().startswith("CUTSCENE:"):          # "make it shorter", but not "now write a story"
        about = not re.search(r"\b(?:story|stories|chapter|tale)\b", asked, re.I)
    if not about:
        return []
    return [{"role": "user", "content": SAMPLE_REQUEST}, {"role": "assistant", "content": SAMPLE_SCENE}]


def look_over(answer, request=""):
    """What the person should know about a finished cutscene, or "" (the program's own checks; other stories are left alone)."""
    if not answer.lstrip().startswith("CUTSCENE:"):
        return ""
    found = []
    changed = changed_name(answer, request)
    if changed:
        found.append(f"a name may be spelled two ways, {changed[0]} and {changed[1]}")
    if words(answer) > LONGEST_CUTSCENE:
        found.append(f"it is long ({words(answer):,} words); you can ask for a shorter one")
    return f"(Checked by the program: {'; '.join(found)}.)" if found else ""
