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
          "think, rest, ask the game master a question, or try something clever or risky. Never write the story or the game "
          "master's part. Write only what {hero} does or says.")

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
DANGER = re.compile(r"\b(defeat(?:s|ed)?|kill(?:s|ed)?|slain|slay|escap(?:e|es|ed)|fled|flee(?:s)?|knock(?:s|ed)? (?:him|her|them|it) out|"
                    r"subdue[sd]?|stunned|fought (?:him|her|them|it) off|fights? off|beat(?:s|en)? (?:him|her|them|it)\b|surrender(?:s|ed)?|driv(?:e|es) (?:them|it|him|her) off|routed|falls? dead|collapses?, dead)\b", re.I)

GREY, CYAN, GREEN, RED, YELLOW, BOLD, END = "\033[90m", "\033[96m", "\033[92m", "\033[91m", "\033[93m", "\033[1m", "\033[0m"


SPEAKS = re.compile(r"\byou (say|said|reply|replied|mutter|shout|growl|whisper|snap|ask|answer|tell)\b", re.I)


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
        members = members[:random.choice((2, 3, 4, 4))]
        game = R.new_game(f"Practice {number}", members, random.choice(IDEAS[genre]), "", genre=genre)
        game["you"] = random.choice(game["party"])["name"]
        game["messages"] = [{"role": "user", "content": R.BEGIN, "dice": R.dice_for_turn()}]
        print(f"{BOLD}{YELLOW}═══ Adventure {number} of {a.adventures}: {genre} ═══{END}")
        print(f"{YELLOW}Party: {', '.join(c['name'] + ' (' + c['cls'] + ')' for c in game['party'])}. You play {game['you']}.")
        print(f"Idea: {game['idea'] or '(none: the game master makes one up)'}{END}\n")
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
