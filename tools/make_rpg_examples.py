"""Make training examples for a game-master AI: the main AI plays both the game master and the user's hero, and
the program checks every game-master answer. Only answers that pass are kept, in training/rpg_examples/examples.jsonl,
each exactly as the RPG tab would have sent it (the instructions, the turns, the game record), with the answer.

Run it in a terminal to watch:  python3 tools/make_rpg_examples.py [--adventures 20] [--turns 12]
Ctrl+C stops it at any time; everything kept so far is already saved.
"""
import argparse
import json
import random
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import chat_tab                                    # noqa: E402
import rpg_tab as R                                # noqa: E402
import settings_tab                                # noqa: E402

OUT = chat_tab.HOME / "training" / "rpg_examples"
TRIES = 3
PLAYER = ("You are a player at a tabletop role-playing game, typing on a computer. You play {hero}. Read what the game master "
          "just said and type what {hero} does next: one short sentence, sometimes two, the way a real player types, often "
          "casual and in lower case. Mix it up: fight, talk to people, sneak, search, buy or sell, ask the companions what they "
          "think, rest, ask the game master a question, or try something clever or risky. When a quest is close to done, go "
          "for the goal and finish it. Never write the story or the game master's part. Write only what {hero} does or says.")

# Ideas the players asked for (the start of each adventure; the game master writes everything after)
IDEAS = {
    "Fantasy": ["A village's well has started whispering at night.", "Clear the goblins out of an old dwarf mine.",
                "Escort a nervous merchant through haunted woods.", "Someone stole the temple's holy relic during the festival.",
                "A dragon wants a deal, not a fight.", "", "Find the missing heir before the king's council meets.",
                "Pirates raid the river towns, and the guard does nothing."],
    "Sci-fi": ["A derelict ship drifts into the station with its crew missing.", "Smuggle medicine past a blockade.",
               "An AI on a mining colony asks the party for help.", "Win a bounty on a famous con artist.", "",
               "Find out who sabotaged the colony's water plant.", "First contact goes badly on a jungle world."],
    "Modern": ["A tech CEO hires the party to find a leak in her company.", "Rob a casino that cheats its players.",
               "A missing teenager left a strange video behind.", "", "Protect a witness for three days.",
               "Someone in the small town is poisoning the dogs.", "Track a stolen car full of evidence."],
    "Post-apocalyptic": ["Find clean water for a settlement before the summer.", "Raiders demand tribute from the farm.",
                         "A working radio picks up a voice from the old city.", "", "Get a sick child to the doctor two towns over.",
                         "Salvage a working truck from the flooded highway.", "A cult says it has food for everyone."],
}
# Adventures that start near the end of a quest, so the game master gets to finish quests and pay rewards
# (story so far, quest, what the quest says (with the promised reward), people met, the player's first move)
NEAR_END = {
    "Fantasy": [
        ("Hired by Father Aldous, the party tracked the thieves who stole the temple's silver chalice through the marsh. "
         "They learned the gang hides in the ruined mill by the river and that their leader, Wren, sells to a fence in the city.",
         "Recover the chalice", "Father Aldous promised 150 gold for it. The thieves hide in the ruined mill.",
         [("Father Aldous", "priest of the river temple, hired the party"), ("Wren", "leader of the thieves")],
         "we sneak up to the mill and look for a way in"),
        ("The miners of Copperhold paid the party to find out why their tunnels collapse. Deep in the mine the party found "
         "claw marks and a nest of eggs, and heard something huge moving below.",
         "Save the Copperhold mine", "Foreman Gessa promised 200 gold and free tools when the mine is safe.",
         [("Foreman Gessa", "boss of the Copperhold miners")], "we follow the claw marks down to the lowest tunnel"),
        ("Lady Merrin asked the party to bring her runaway son Tobin home before the wedding. They tracked him to a "
         "travelling circus camped outside Harlow, where he is learning to juggle knives.",
         "Bring Tobin home", "Lady Merrin promised 120 gold if he comes home unhurt.",
         [("Lady Merrin", "noblewoman of Harlow, Tobin's mother"), ("Tobin", "her runaway son")], "i walk into the circus camp looking for tobin"),
    ],
    "Sci-fi": [
        ("Station chief Okafor hired the party to find who sabotaged the water plant. The clues point to a maintenance tech, "
         "Lyle Brandt, who was paid by a rival mining company and is about to leave on the next shuttle.",
         "Catch the saboteur", "Chief Okafor promised 300 credits when the saboteur is caught.",
         [("Chief Okafor", "station chief, hired the party"), ("Lyle Brandt", "maintenance tech, the saboteur")],
         "we run for the shuttle dock before brandt gets away"),
        ("The party agreed to deliver a crate of vaccine to the colony on Teska IV. They are in orbit now, but a pirate "
         "ship is waiting near the landing zone.",
         "Deliver the vaccine", "Doctor Vane on Teska IV will pay 400 credits on delivery.",
         [("Doctor Vane", "colony doctor on Teska IV")], "can we come in low behind the moon and land fast"),
        ("A ship's AI called MERIDIAN begged the party to free it from the derelict freighter where pirates locked it up. "
         "The party is aboard, two decks from the core room.",
         "Free MERIDIAN", "MERIDIAN promised the freighter's hidden cargo, worth 250 credits.",
         [("MERIDIAN", "the freighter's AI")], "we head for the core room, quietly"),
    ],
    "Modern": [
        ("A tech CEO, Dana Ruiz, hired the party to find who leaks her company's plans. The trail leads to her head of "
         "security, Paul Kemp, who meets a reporter tonight at a parking garage.",
         "Find the leak", "Dana Ruiz promised 2000 dollars for proof of who it is.",
         [("Dana Ruiz", "tech CEO, hired the party"), ("Paul Kemp", "her head of security")], "we stake out the parking garage with a camera"),
        ("The party is protecting a witness, Marcy Doyle, until her trial tomorrow morning. It is the last night in a "
         "motel off the highway, and a black van has circled the lot twice.",
         "Keep Marcy safe", "The prosecutor promised 1500 dollars when Marcy reaches the courthouse.",
         [("Marcy Doyle", "the witness"), ("the prosecutor", "pays the party")], "i check the van's plates while the others watch marcy"),
        ("Sheriff Boone asked the party who is poisoning the town's dogs. The clues point to the new feed store owner, "
         "Hal Pruitt, who wants the land of the farms nearby.",
         "Stop the poisoner", "Sheriff Boone promised 500 dollars from the town fund.",
         [("Sheriff Boone", "the town sheriff"), ("Hal Pruitt", "feed store owner")], "we go to the feed store after closing time"),
    ],
    "Post-apocalyptic": [
        ("The settlement of Greenhollow asked the party to find clean water. They found an old pumping station two days "
         "away, but raiders use it as a camp. Its valves still work.",
         "Water for Greenhollow", "Elder Maya promised 80 scrap and a home in Greenhollow.",
         [("Elder Maya", "leader of Greenhollow")], "we watch the raider camp from the ridge and count them"),
        ("A mother in Rustwater begged the party to get her sick son, Eli, to the doctor in Haven. They are one day from "
         "Haven, but the bridge ahead is held by a toll gang.",
         "Get Eli to Haven", "Eli's mother promised her late husband's rifle and 40 scrap.",
         [("Eli", "the sick boy"), ("the toll gang", "holds the bridge")], "i walk up to the toll gang and try to talk our way across"),
        ("The farmers of Dry Creek hired the party to stop the raiders who demand tribute. The party found the raider "
         "boss, One-Eye Sal, in a gas station fort with a dozen fighters.",
         "Stop the tribute", "The farmers promised 60 scrap and a share of the harvest.",
         [("One-Eye Sal", "the raider boss")], "we set a fire at the back of the fort to pull them out"),
    ],
}
DANGER = re.compile(r"\b(defeat(?:s|ed)?|kill(?:s|ed)?|slain|slay|escap(?:e|es|ed)|fled|flee(?:s)?|knock(?:s|ed)? (?:him|her|them|it) out|"
                    r"subdue[sd]?|stunned|fought (?:him|her|them|it) off|fights? off|beat(?:s|en)? (?:him|her|them|it)\b|surrender(?:s|ed)?|driv(?:e|es) (?:them|it|him|her) off|routed|falls? dead|collapses?, dead)\b", re.I)

GREY, CYAN, GREEN, RED, YELLOW, BOLD, END = "\033[90m", "\033[96m", "\033[92m", "\033[91m", "\033[93m", "\033[1m", "\033[0m"


SPEAKS = re.compile(r"\byou (say|said|reply|replied|mutter|shout|growl|whisper|snap|ask|answer|tell)\b", re.I)


TALK = r"(?:says?|said|asks?|asked|replies|replied|mutters?|muttered|whispers?|whispered|shouts?|shouted|growls?|growled|snaps?|snapped|hisses|hissed|calls?|called|yells?|yelled|answers?|answered|grins?|laughs?)"


PLAIN = {"The", "A", "An", "He", "She", "They", "His", "Her", "Their", "It", "But", "Then", "When", "As", "With", "In", "On", "At"}


def hero_speaks(story, hero, move):
    """True when the answer gives the user's hero words the user didn't write (by name, not only "you say")."""
    if '"' in move or "“" in move:
        return False                  # the user gave the hero's words; the answer may use them
    name = re.escape(hero.split()[0])
    q = "[\"“”]"
    if re.search(rf"{q}[^\"“”\n]{{1,300}}[,!?.]{q}\s*{name}\b[^.\n\"“”]{{0,25}}\b{TALK}\b", story) or \
            re.search(rf"\b{name}\b[^.\n\"“”]{{0,40}}\b{TALK}\b[^\"“”\n]{{0,25}}{q}", story):
        return True
    first = hero.split()[0]
    for para in story.split("\n\n"):         # a paragraph that starts with the hero and has words in quotes, no one else named before them
        para = para.strip()
        if re.match(rf"{name}\b", para) and re.search(q, para):
            before = re.split(q, para, maxsplit=1)[0]
            if all(w == first or w in PLAIN for w in re.findall(r"\b[A-Z][a-z]+\b", before)):
                return True
    return False


def done_again(game, tags):
    """A DONE line for a quest that was already finished (it would pay the reward twice)."""
    finished = [q[0].lower() for q in game["quests"] if q[2]]
    for kind, rest in tags:
        if kind == "DONE":
            name = rest.split(":")[0].strip().lower()
            if name and any(name == f or name in f or f in name for f in finished):
                return True
    return False


def check(game, answer, move=""):
    """(ok, why not). The program's own checks of one game-master answer; move is what the player typed."""
    if not R.RECORD.search(answer):
        return False, "no RECORD"
    record = R.RECORD.split(answer)[-1]
    lines = [line for line in record.splitlines() if line.strip()]
    tags = R.TAG.findall(record)
    if not any(kind == "EVENT" for kind, _ in tags):
        return False, "no EVENT line"
    stray = [line for line in lines if not R.TAG.match(line)]
    if stray:
        return False, f"something else in the record: {stray[0][:60]}"
    if any(not rest.strip() for _, rest in tags):
        return False, "an empty record line"
    party = {c["name"].lower() for c in game["party"]}
    if any(kind == "NPC" and R.named(rest)[0].lower() in party for kind, rest in tags):
        return False, "a companion written down as a stranger (NPC)"
    story = R.for_players(answer)
    said = {m.group(1).lower()[:4] for m in SPEAKS.finditer(story)}
    if said and '"' not in move and not any(stem in move.lower() for stem in said):
        return False, "it decided what the player's hero says"
    you = R.find(game, game.get("you")) if game.get("you") else None
    if you and hero_speaks(story, you["name"], move):
        return False, "it wrote words for the player's hero"
    if done_again(game, tags):
        return False, "it finished a quest that was already finished (paying twice)"
    if len(story) < 200:
        return False, "too short"
    if len(story) > 3500:
        return False, "too long"
    kinds = {kind for kind, _ in tags}
    if DANGER.search(story) and "XP" not in kinds:
        return False, "a danger was overcome but no XP was given"
    if "DONE" in kinds and not kinds & {"XP", "GOLD", "MONEY", "CREDITS", "DOLLARS", "SCRAP", "GAIN"}:
        return False, "a quest was finished with no reward"
    trial = json.loads(json.dumps(game))
    if any(c.startswith("(Couldn't use") for c in R.apply_record(trial, answer)):
        return False, "a record line the program can't use"
    return True, ""


def stream(url, model, abilities, system, messages, context, show):
    """The whole answer, shown as it comes. (answer, finished)."""
    words, result = [], {}
    done = threading.Event()

    def say(kind, text):
        if kind == "words":
            words.append(text)
            show(text)
        else:
            result["kind"], result["text"] = kind, text
    chat_tab.talk(url, model, abilities, messages, context, say, done, system=system)
    if result.get("kind") == "error":
        raise OSError(result["text"])
    return "".join(words), not result.get("text")


def player_turn(url, model, abilities, game, last_answer, context):
    """The player's move, written by the same AI as the game master's (only one AI is ever in memory)."""
    hero = R.find(game, game["you"])
    party = ", ".join(f"{c['name']} ({c['cls']})" for c in game["party"])
    payload = {"model": model, "stream": False, "keep_alive": chat_tab.STAY, "options": {"num_ctx": context, "num_predict": 200},
               "messages": [{"role": "system", "content": PLAYER.format(hero=hero["name"])},
                            {"role": "user", "content": f"Your party: {party}.\n\nThe game master said:\n{R.for_players(last_answer)}\n\n"
                                                        f"What does {hero['name']} do?"}]}
    if "thinking" in abilities:
        payload["think"] = False
    with chat_tab.request(url + "/api/chat", payload, timeout=900) as r:
        words = json.loads(r.read()).get("message", {}).get("content", "")
    words = words.strip().strip('"').splitlines()[0].strip() if words.strip() else "look around"
    return words[:300]


def wait_for_room(url, gm):
    """Only the game master may be in memory while it answers (the Chat or RPG tab could load another AI)."""
    while True:
        try:
            others = [m for m in chat_tab.in_memory(url) if m != gm]
        except (OSError, ValueError):
            others = []
        if not others:
            return
        print(f"{YELLOW}Waiting: {', '.join(others)} is in memory too, and both don't fit. Unload it (Memory… button) "
              f"or close the Chat/RPG tab; this goes on by itself.{END}", flush=True)
        time.sleep(30)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--adventures", type=int, default=20)
    p.add_argument("--turns", type=int, default=12)
    p.add_argument("--until", default="", help="stop at this time of day, like 07:30")
    p.add_argument("--solo", action="store_true", help="some adventures with one hero alone")
    p.add_argument("--late", type=float, default=0.0, help="share of adventures that start near the end of a quest, like 0.5")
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
    gm = player = s.get("model", "")         # one AI plays both sides: two big ones together ran out of memory
    found = chat_tab.models(url)
    OUT.mkdir(parents=True, exist_ok=True)
    examples = OUT / "examples.jsonl"
    kept = sum(1 for _ in examples.open()) if examples.exists() else 0
    thrown = 0
    print(f"{BOLD}Making game-master examples{END}\nGame master: {gm}\nPlayer: {player}\nKept so far: {kept}\n"
          f"Saved in {examples}\nCtrl+C stops at any time.\n")
    for number in range(1, a.adventures + 1):
        genre = random.choice(list(R.GENRES))
        classes = list(R.GENRES[genre]["classes"])
        members = [(n, c) for n, c in R.GENRES[genre]["party"]]
        if random.random() < 0.5:                  # sometimes other classes, so it sees more than the ready parties
            members = [(n, random.choice(classes)) for n, _ in members]
        members = members[:random.choice((1, 1, 2, 3, 4))] if a.solo else members[:random.choice((2, 3, 4, 4))]
        late = random.random() < a.late
        game = R.new_game(f"Practice {number}", members, "" if late else random.choice(IDEAS[genre]), "", genre=genre)
        game["you"] = random.choice(game["party"])["name"]
        first = R.BEGIN
        if late:                               # the party is already near the end of a quest
            story, quest, note, people, first = random.choice(NEAR_END[genre])
            game["story"], game["quests"], game["npcs"] = story, [[quest, note, False]], [list(p) for p in people]
            game["xp"] = random.choice((0, 60, 150, 320))
            R.level_up(game)
            if len(game["party"]) == 1:         # alone: no "we", no "the others"
                first = re.sub(r"\bwe\b", "i", first).replace(" while the others watch marcy", "")
        game["messages"] = [{"role": "user", "content": first, "dice": R.dice_for_turn()}]
        print(f"{BOLD}{YELLOW}═══ Adventure {number} of {a.adventures}: {genre} ═══{END}")
        print(f"{YELLOW}Party: {', '.join(c['name'] + ' (' + c['cls'] + ')' for c in game['party'])}. You play {game['you']}.")
        print(f"Idea: {game['idea'] or ('(near the end of: ' + game['quests'][0][0] + ')' if late else '(none: the game master makes one up)')}{END}\n")
        for turn in range(1, a.turns + 1):
            if deadline and time.time() >= deadline:
                print(f"{BOLD}It is {a.until}: stopping. Kept {kept} examples, threw out {thrown}.{END}")
                return
            print(f"{CYAN}{BOLD}{game['you']}:{END}{CYAN} {game['messages'][-1]['content']}{END}\n")
            system = R.system_for(game)
            good = None
            for attempt in range(1, TRIES + 1):
                sent, _ = chat_tab.fit(game["messages"], context, system, R.for_gm(game))
                wait_for_room(url, gm)
                print(f"{GREY}Game master (turn {turn}, try {attempt}):{END}")
                started = time.time()
                try:
                    answer, finished = stream(url, gm, found.get(gm, set()), system, sent, context,
                                              lambda t: print(t, end="", flush=True))
                except OSError as e:
                    print(f"\n{RED}{e} Waiting a minute, then trying again.{END}\n")
                    time.sleep(60)
                    continue
                ok, why = check(game, answer, game['messages'][-1]['content']) if finished else (False, "cut off")
                took = time.time() - started
                if ok:
                    good = answer
                    kept += 1
                    with examples.open("a") as f:
                        f.write(json.dumps({"messages": [{"role": "system", "content": system}] + sent +
                                            [{"role": "assistant", "content": answer.strip()}]}, ensure_ascii=False) + "\n")
                    print(f"\n{GREEN}✔ Kept ({took:.0f} s). Kept: {kept}, thrown out: {thrown}{END}\n")
                    break
                thrown += 1
                print(f"\n{RED}✘ Thrown out: {why} ({took:.0f} s). Kept: {kept}, thrown out: {thrown}{END}\n")
            if good is None:
                print(f"{RED}Three answers in a row failed; on to the next adventure.{END}\n")
                break
            game["messages"].append({"role": "assistant", "content": good.strip(), "changes": R.apply_record(game, good)})
            changes = game["messages"][-1]["changes"]
            if changes:
                print(f"{GREY}Record: {'; '.join(changes)}{END}\n")
            (OUT / f"{game['id']}.json").write_text(json.dumps(game, indent=1, ensure_ascii=False))
            if turn < a.turns:
                try:
                    move = player_turn(url, player, found.get(player, set()), game, good, context)   # same memory size: no reload
                except (OSError, ValueError) as e:
                    print(f"{RED}The player AI didn't answer ({e}); on to the next adventure.{END}\n")
                    break
                game["messages"].append({"role": "user", "content": move, "dice": R.dice_for_turn()})
    print(f"{BOLD}Finished. Kept {kept} examples, threw out {thrown}.{END}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Stopped. Everything kept is saved in {OUT / 'examples.jsonl'}.{END}")
