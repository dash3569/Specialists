"""RPG mode of the Specialists window: the AI is the game master and plays your companions; you play one hero.

The program does what a small AI gets wrong: it rolls the dice (the AI is given them and must use them in order) and keeps the
record (character sheets, money, XP, people met, quests). Settings: fantasy, sci-fi, modern, post-apocalyptic. The AI ends an answer with RECORD lines when something changed, and the
program applies them. A long adventure stays quick: older turns are folded into "the story so far", and only the newest turns
are sent whole. Every adventure is one file in the games folder.
"""
import random
import re
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import chat_tab
from chat_tab import ChatPage, ask_once, fit, save_chat, size

GAMES = chat_tab.HOME / "games"
STORY_AT = 5000          # tokens of whole turns before the older ones are folded into the story so far
KEEP = 8                 # the newest turns that are always sent whole
MOST_PARTY = 6
RECENT = 10              # EVENT lines kept in the record (older ones are in the story so far)
LATELY = "What happened lately:"
DICE = ((20, 8), (12, 2), (10, 2), (8, 4), (6, 6), (4, 3), (100, 1))     # (sides, how many) rolled for every turn
ATTRIBUTES = ("might", "agility", "wits", "spirit")

def kind(hp, die, armor, might, agility, wits, spirit, good, gear):
    return {"hp": hp, "die": die, "armor": armor, "might": might, "agility": agility, "wits": wits, "spirit": spirit, "good": good, "gear": gear}


# Each setting: its world, its classes (hp, hit die, armor, Might, Agility, Wits, Spirit, good at, gear), a ready party, its money
# and its special rules. The rules above them are the same everywhere.
GENRES = {
    "Fantasy": {
        "world": "a fantasy world of swords, magic, monsters and old ruins",
        "money": "gold",
        "classes": {
            "Fighter": kind(12, 10, 15, 3, 1, 0, 0, "fighting, strength, endurance", ["Longsword (d8)", "Shield", "Chain shirt", "Rope"]),
            "Rogue": kind(8, 6, 13, 0, 3, 1, 0, "stealth, locks, traps, quick hands", ["Dagger (d4)", "Shortbow (d6)", "Leather armour", "Lockpicks"]),
            "Cleric": kind(10, 8, 14, 1, 0, 0, 3, "healing, faith, the undead, insight", ["Mace (d6)", "Holy symbol", "Scale armour", "Bandages"]),
            "Wizard": kind(6, 4, 11, -1, 1, 3, 1, "spells, lore, magic writing", ["Staff (d6)", "Spellbook", "Ink and quill"]),
            "Ranger": kind(10, 8, 13, 1, 3, 1, 0, "tracking, archery, the wild, animals", ["Longbow (d8)", "Short sword (d6)", "Leather armour", "Trail rations"]),
            "Bard": kind(8, 6, 12, 0, 1, 1, 3, "talking, music, charm, stories", ["Rapier (d6)", "Lute", "Fine clothes"]),
        },
        "party": (("Brakka", "Fighter"), ("Nim", "Rogue"), ("Sister Ama", "Cleric"), ("Orrin", "Wizard")),
        "special": "- Spells: a Wizard (Wits) or Cleric (Spirit) can cast level + 2 spells, then needs a night's rest. An attack spell is "
                   "d20 + that attribute against Armor and does 2d6. A Cleric's healing gives d8 + Spirit HP.",
    },
    "Sci-fi": {
        "world": "a science-fiction future of starships, space stations, alien worlds, robots and laser weapons",
        "money": "credits",
        "classes": {
            "Soldier": kind(12, 10, 15, 3, 1, 0, 0, "fighting, heavy weapons, tactics, endurance", ["Laser rifle (d8)", "Combat armour", "Grenade (2d6)", "Ration packs"]),
            "Pilot": kind(8, 6, 12, 0, 3, 1, 0, "flying, driving, quick reflexes, shooting", ["Blaster pistol (d6)", "Flight suit", "Navigation tablet"]),
            "Engineer": kind(8, 6, 12, 1, 0, 3, 0, "repairs, hacking, machines, explosives", ["Blaster pistol (d6)", "Toolkit", "Repair drone", "Work vest"]),
            "Medic": kind(10, 8, 13, 0, 1, 3, 0, "medicine, biology, aliens, staying calm", ["Stun pistol (d4)", "Medkit", "Padded suit"]),
            "Psion": kind(6, 4, 11, -1, 1, 1, 3, "psychic powers, sensing minds, willpower", ["Vibroknife (d4)", "Psi amplifier", "Robes"]),
            "Smuggler": kind(8, 6, 13, 0, 2, 0, 2, "talking, sneaking, lying, trading", ["Blaster pistol (d6)", "Hidden knife (d4)", "Armoured jacket", "Fake ID"]),
        },
        "party": (("Rook", "Soldier"), ("Vex", "Pilot"), ("Dr. Osei", "Medic"), ("Kael", "Psion")),
        "special": "- Psychic powers: a Psion can use level + 2 powers, then needs a long rest. An attack power is d20 + Spirit against "
                   "Armor and does 2d6. A Medic with a medkit heals d8 + Wits HP, level + 2 times, then the medkit needs restocking.\n"
                   "- Ships and machines: repairs, hacking and flying are checks (Engineer with Wits, Pilot with Agility). "
                   "Starship fights work like attacks, with the ship's Armor and weapons.",
    },
    "Modern": {
        "world": "the modern world of today: cities, phones, cars, crime and guns. Nothing supernatural unless the players ask for it",
        "money": "dollars",
        "classes": {
            "Soldier": kind(12, 10, 14, 3, 1, 0, 0, "fighting, guns, tactics, endurance", ["Assault rifle (d8)", "Pistol (d6)", "Kevlar vest", "First aid kit"]),
            "Detective": kind(10, 8, 12, 1, 1, 2, 1, "investigating, noticing, questioning people", ["Pistol (d6)", "Badge", "Flashlight", "Notebook"]),
            "Doctor": kind(8, 6, 11, 0, 0, 3, 1, "medicine, science, staying calm", ["Medical bag", "Scalpel (d4)", "Phone"]),
            "Hacker": kind(6, 6, 11, -1, 1, 3, 1, "computers, hacking, electronics, cameras", ["Laptop", "Taser (d4)", "Phone", "Hoodie"]),
            "Driver": kind(8, 6, 12, 0, 3, 1, 0, "driving, chases, quick reflexes", ["Pistol (d6)", "Car keys", "Leather jacket"]),
            "Con artist": kind(8, 6, 11, 0, 1, 1, 3, "talking, lying, charm, disguises", ["Pocket pistol (d4)", "Smart suit", "Fake IDs"]),
        },
        "party": (("Jack Reyes", "Soldier"), ("Dana Cole", "Detective"), ("Priya", "Hacker"), ("Marco", "Driver")),
        "special": "- No magic. Guns are deadly: shooting uses Agility, and cover adds 2 to 4 to Armor. A Doctor with a medical bag heals "
                   "d8 + Wits HP; a first aid kit heals d4. Hacking, picking locks and driving are checks.\n"
                   "- The police and the law react to what the party does in public.",
    },
    "Post-apocalyptic": {
        "world": "a ruined world after the collapse: wastelands, broken cities, scavengers, raiders, mutants and scarce bullets",
        "money": "scrap",
        "classes": {
            "Soldier": kind(12, 10, 14, 3, 1, 0, 0, "fighting, guns, endurance", ["Hunting rifle (d8)", "Machete (d6)", "Scrap armour", "Canteen"]),
            "Scavenger": kind(8, 6, 12, 0, 2, 2, 0, "searching, sneaking, finding loot", ["Pipe pistol (d6)", "Crowbar (d6)", "Backpack", "Gas mask"]),
            "Mechanic": kind(10, 8, 13, 1, 0, 3, 0, "fixing things, vehicles, building traps", ["Wrench (d6)", "Toolbox", "Welding goggles"]),
            "Medic": kind(8, 6, 11, 0, 1, 3, 0, "medicine, herbs, chemistry", ["Knife (d4)", "Bandages", "Antiseptic", "Rad pills"]),
            "Scout": kind(10, 8, 13, 1, 3, 1, 0, "tracking, archery, surviving the wastes", ["Crossbow (d8)", "Knife (d4)", "Binoculars", "Leather coat"]),
            "Trader": kind(8, 6, 11, 0, 1, 1, 3, "bargaining, talking, knowing people", ["Revolver (d6)", "Trade goods", "Pack mule"]),
        },
        "party": (("Hatch", "Soldier"), ("Wren", "Scavenger"), ("Gears", "Mechanic"), ("Doc Ruth", "Medic")),
        "special": "- No magic. Bullets, food, clean water and fuel are scarce: keep them as gear (\"Bullets x12\") and use them up. "
                   "A Medic heals d8 + Wits HP with supplies.\n"
                   "- Radiation, hunger and thirst are real dangers. Vehicles can be found, fixed (Mechanic, Wits) and fuelled.",
    },
}
GENRE = "Fantasy"
CLASSES = GENRES[GENRE]["classes"]
PARTY = GENRES[GENRE]["party"]

GM = """You are the game master of a tabletop role-playing game on the user's own computer. The setting is {world}.
{players}

# How to run the game
- Describe each scene vividly but briefly (one to three short paragraphs), then stop and ask what the party does.
- Keep to the game record and the story so far. Give real choices with real consequences. Danger is real, but be fair.

# The rules
- A check: d20 + the character's attribute (Might, Agility, Wits or Spirit), +2 if it is something their class is good at. \
Meet or beat the difficulty: easy 8, normal 12, hard 16, very hard 20.
- An attack: d20 + Might (melee) or Agility (ranged) against the target's Armor. A hit does the weapon's die, plus Might in melee.
- Enemies and monsters: choose their HP, Armor (10 to 17) and attack bonus (+0 to +6) to fit them. They attack d20 + bonus against a \
character's Armor and do a weapon's die of damage.
{special}
- At 0 HP a character falls and is dying: healing, or a normal Wits check by a friend, saves them. A night's rest restores all HP.
- Give {money} for treasure and rewards, and 10 to 50 XP to the party for each danger overcome. The program raises levels by itself.

# The dice
The program rolls real dice for every turn and gives them to you under "Dice for this turn". Use them in order, first to last, \
for every roll this turn (the party's and the monsters'). Never make up a roll. Write each roll in square brackets, like: [d20: 14 + 3 = 17 \
against Armor 13: hit]. The program hides the brackets from the players, so also tell what happens in the story. For 2d6 use the next two d6. If a kind of die runs out, stop there and continue next turn.

# The record
The program keeps the party's sheets, money ({money}), XP, the people they met and the quests, and shows them to you as "The game \
record". When something changes, end your answer with a line that says RECORD, then one change per line in only these forms:
HP <name> -<number>
HP <name> +<number>
GOLD +<number>   or   GOLD -<number>   (money, in {money})
XP +<number>
GAIN <name>: <item>
LOSE <name>: <item>
NPC <name>: <who they are, where, how they feel about the party>
QUEST <name>: <what to do, and the newest clue>
DONE <quest name>
EVENT <one sentence: what happened this turn>
Always end with the record, and it always has one EVENT line. Write nothing after it."""

EXAMPLES = """

# Two examples of good answers
They come from other games: never reuse their names, places or story. Notice how the companions act and talk by themselves, the user's hero only does what the user wrote, the answer stops when it is the user's turn, XP comes only when a danger is overcome or a quest is done, a finished quest gets DONE and the whole reward that was promised, and the record is short and exact.

## Example 1 (a sci-fi game; the user plays Rook; the game record said: Catch Silas Vane: bounty of 500 credits)
The user wrote: keep my rifle on silas and hold out my hand. "the drive. now."

A good answer:
Silas Vane, still on the ground, scrambles to his feet and holds out a small, sleek data-drive. "Here! Take it! The drive! The codes, the encryption keys, everything! Just please don't let these people hurt me. I just wanted to make a quick profit!"

Vex takes the drive. It's cold and heavy.

Dr. Osei picks up the dropped plasma pistol from the second Rival Hunter. "I'll be taking this. For evidence."

The second Rival Hunter, still on the ground, groans. "Hey, we yielded! You can't just take our gear!"

Vex checks the data-drive. It's exactly what they were looking for. The bounty is theirs: 500 credits land in the party's account the moment Silas is handed over.

What do you do?

RECORD
GOLD +500
XP +50
DONE Catch Silas Vane
NPC Silas Vane: captured, handed over the data-drive, now in custody
EVENT The party caught Silas Vane, took the data-drive and collected the 500-credit bounty.

## Example 2 (a fantasy game; the user plays Nim)
The user wrote: i'll try to distract it with a thrown rock while brakka creeps around to grab the locket

A good answer:
Nim pulls a smooth stone from the ground and hurls it into the darkness of the well, aiming for the side opposite the serpent. The rock clatters against the stone wall, the sound echoing sharply in the square. The serpent’s head snaps up, hissing loudly as it turns to investigate the disturbance, its body coiling away from the edge.

Seeing the distraction, Brakka moves with surprising speed for a half-orc. He creeps along the far side of the well, keeping low, and uses his short sword to hook the chain or root holding the silver locket. He pulls it free, the metal gleaming in the moonlight, and retreats quickly to join Nim and Ama.

As the locket leaves the vicinity of the water, the serpent lets out a shriek that sounds like tearing metal, then dives deep into the well, the green glow fading into the depths. The whispering returns, louder now, seemingly angry.

Brakka hands the locket to Nim. It’s cold to the touch and engraved with strange runes. "Got it. Wasn’t so hard, was it?" he grins, wiping sweat from his brow.

Sister Ama examines the runes. "These are old. Very old. And the serpent... it wasn't just guarding the locket, Nim. It was bound to it. We might have just freed something, or angered something ancient."

RECORD
XP +30
GAIN Nim: Silver locket (cold, engraved with old runes)
EVENT Nim distracted the well serpent with a rock while Brakka took the silver locket."""

STORY_ASK = ("Here is the story of a role-playing game so far, and what happened next. Write the new \"story so far\": everything a "
             "game master must remember: where the party is, what they did, who they met, what they found, threats, promises and "
             "secrets. At most 300 words of plain prose. Keep every name exactly as written. Answer with the story only.\n\n"
             "# The story so far\n\n{story}\n\n# What happened next\n\n{happened}")
SUMMARIZER = "You write short, exact summaries of role-playing game sessions."
BEGIN = "Begin the adventure. Introduce my hero and the companions in a sentence or two, then describe the opening scene."

TAG = re.compile(r"^[ \t]*[-*•]?[ \t]*\**[ \t]*(HP|GOLD|MONEY|CREDITS|DOLLARS|SCRAP|XP|GAIN|LOSE|NPC|QUEST|DONE|EVENT)\b\**[ \t]*:?[ \t]*(.*?)[ \t]*$", re.M)
RECORD = re.compile(r"^\W*RECORD\W*$", re.M)


# ---------- without a screen ----------

def roll(sides):
    return random.randint(1, sides)


def dice_for_turn(roller=roll):
    return {f"d{sides}": [roller(sides) for _ in range(many)] for sides, many in DICE}


def dice_text(dice):
    return " · ".join(f"{kind}: {', '.join(map(str, rolls))}" for kind, rolls in dice.items())


def genre_of(game):
    return GENRES.get(game.get("genre"), GENRES[GENRE])


def new_character(name, cls, roller=roll, genre=GENRE):
    """A level 1 character of a class, with a few rolled extra HP."""
    t = GENRES[genre]["classes"][cls]
    hp = t["hp"] + roller(4)
    return {"name": name.strip(), "cls": cls, "level": 1, "hp": hp, "max_hp": hp, "armor": t["armor"],
            **{a: t[a] for a in ATTRIBUTES}, "gear": list(t["gear"])}


def new_game(title, members, idea="", rules="", roller=roll, genre=GENRE):
    """members: [(name, class), ...] with classes of the genre (setting)."""
    return {"id": f"{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 1000000:06d}", "title": title.strip()[:40] or "Adventure",
            "rpg": True, "genre": genre, "messages": [], "idea": idea.strip(), "rules": rules.strip(),
            "party": [new_character(n, c, roller, genre) for n, c in members if n.strip()][:MOST_PARTY],
            "gold": sum(roller(6) for _ in range(3)) * 5, "xp": 0, "npcs": [], "quests": [], "story": "", "upto": 0}


def level_for(xp):
    """Level 2 at 100 XP, 3 at 300, 4 at 600, 5 at 1000..."""
    level = 1
    while xp >= 100 * level * (level + 1) // 2:
        level += 1
    return level


def sign(n):
    return f"+{n}" if n >= 0 else str(n)


def record_text(game):
    lines = [f"Party money: {game['gold']} {genre_of(game)['money']}. Party XP: {game['xp']} (next level at {100 * level_for(game['xp']) * (level_for(game['xp']) + 1) // 2})."]
    for c in game["party"]:
        good = genre_of(game)["classes"].get(c["cls"], {}).get("good", "")
        state = " DOWN (dying)" if c["hp"] <= 0 else ""
        lines.append(f"- {c['name']} ({c['cls']}, level {c['level']}{'; good at ' + good if good else ''}): HP {c['hp']}/{c['max_hp']}{state}, "
                     f"Armor {c['armor']}. " + ", ".join(f"{a.title()} {sign(c[a])}" for a in ATTRIBUTES)
                     + f". Gear: {', '.join(c['gear']) or 'nothing'}.")
    if game["npcs"]:
        lines.append("People the party has met:")
        lines += [f"- {name}: {note}" for name, note in game["npcs"]]
    open_quests = [q for q in game["quests"] if not q[2]]
    if open_quests:
        lines.append("Quests:")
        lines += [f"- {name}: {note}" for name, note, _ in open_quests]
    done = [q[0] for q in game["quests"] if q[2]]
    if done:
        lines.append("Finished quests: " + ", ".join(done) + ".")
    if game.get("events"):
        lines.append("What happened lately:")
        lines += [f"- {e}" for e in game["events"][-RECENT:]]
    return "\n".join(lines)


def find(game, name):
    """The party member a name means: the whole name, the first name, or the start of it."""
    name = name.strip().strip("*:").lower()
    if not name:
        return None
    for test in (lambda c: c["name"].lower() == name, lambda c: c["name"].lower().split()[0] == name.split()[0],
                 lambda c: c["name"].lower().startswith(name) or name.startswith(c["name"].lower())):
        for c in game["party"]:
            if c["name"] and test(c):
                return c
    return None


def number(words):
    """(+4 or -4 or 4, whether it had a sign) from text such as "-4", "+ 3 HP", "15 gold"."""
    m = re.search(r"([+-]?)\s*(\d+)", words)
    if not m:
        return None, False
    return (-1 if m.group(1) == "-" else 1) * int(m.group(2)), bool(m.group(1))


def named(rest):
    """("Old Mira", "innkeeper...") from "Old Mira: innkeeper..." (or "Old Mira - innkeeper")."""
    parts = re.split(r"\s*(?::|\s[-–—]\s)\s*", rest, maxsplit=1)
    return parts[0].strip().strip("*"), (parts[1].strip() if len(parts) > 1 else "")


def apply_record(game, reply, roller=roll):
    """Apply the RECORD lines of the game master's answer. Returns what changed, in plain words."""
    changes = []
    for kind, rest in TAG.findall(reply):
        if kind == "HP":
            m = re.match(r"(.+?)\s*:?\s*([+-]?\s*\d+)\s*(?:hp)?\W*$", rest, re.I)
            c = find(game, m.group(1)) if m else None
            if not c:
                changes.append(f"(Couldn't use: HP {rest})")
                continue
            amount, signed = number(m.group(2))
            before = c["hp"]
            c["hp"] = max(0, min(c["max_hp"], before + amount if signed else amount))
            changes.append(f"{c['name']} HP {before} → {c['hp']}" + (" — down!" if c["hp"] == 0 < before else ""))
        elif kind in ("GOLD", "MONEY", "CREDITS", "DOLLARS", "SCRAP", "XP"):
            amount, _ = number(rest)
            if amount is None:
                continue
            kind = "XP" if kind == "XP" else "GOLD"
            key = kind.lower()
            before = game[key]
            game[key] = max(0, before + amount)
            changes.append(f"{genre_of(game)['money'].title() if kind == 'GOLD' else 'XP'} {before} → {game[key]}")
            if kind == "XP":
                changes += level_up(game, roller)
        elif kind in ("GAIN", "LOSE"):
            who, item = named(rest)
            c = find(game, who) if item else None
            if not item:
                item = rest.strip()
            c = c or (game["party"][0] if game["party"] else None)
            if not c or not item:
                continue
            if kind == "GAIN":
                c["gear"].append(item)
                changes.append(f"{c['name']} gained {item}")
            else:
                lost = next((g for g in c["gear"] if g.lower() == item.lower()), None) or next(
                    (g for g in c["gear"] if item.lower() in g.lower() or g.lower() in item.lower()), None)
                if lost:
                    c["gear"].remove(lost)
                    changes.append(f"{c['name']} lost {lost}")
        elif kind == "NPC":
            name, note = named(rest)
            if not name:
                continue
            old = next((n for n in game["npcs"] if n[0].lower() == name.lower()), None)
            if old:
                old[1] = note or old[1]
                changes.append(f"Noted about {name}")
            else:
                game["npcs"].append([name, note])
                changes.append(f"Met {name}")
        elif kind == "QUEST":
            name, note = named(rest)
            if not name:
                continue
            old = next((q for q in game["quests"] if q[0].lower() == name.lower()), None)
            if old:
                old[1] = note or old[1]
                changes.append(f"Quest news: {old[0]}")
            else:
                game["quests"].append([name, note, False])
                changes.append(f"New quest: {name}")
        elif kind == "EVENT":
            if rest.strip():
                game.setdefault("events", []).append(rest.strip())
        elif kind == "DONE":
            name = rest.strip().strip("*.")
            q = next((q for q in game["quests"] if q[0].lower() == name.lower()), None) or next(
                (q for q in game["quests"] if name.lower() in q[0].lower() or q[0].lower() in name.lower()), None) if name else None
            if q and not q[2]:
                q[2] = True
                changes.append(f"Quest done: {q[0]}")
    return changes


def level_up(game, roller=roll):
    changes, target = [], level_for(game["xp"])
    for c in game["party"]:
        gained = 0
        while c["level"] < target:
            c["level"] += 1
            gained += roller(genre_of(game)["classes"].get(c["cls"], {}).get("die", 6))
        if gained:
            c["max_hp"] += gained
            c["hp"] += gained
            changes.append(f"{c['name']} reached level {c['level']} (+{gained} HP)")
    return changes


ROLL = re.compile(r"[ \t]*[\[(][^\[\]()\n]*\bd(?:4|6|8|10|12|20|100)\b[^\[\]()\n]*[\])]")
OPEN_ROLL = re.compile(r"[ \t]*\[[^\]\n]*$")


def for_players(reply, writing=False):
    """What the players see: no RECORD lines and no dice rolls. While it is still being written, a roll that is
    only half there is hidden too."""
    text = without_record(reply)
    text = re.sub(r"^" + ROLL.pattern + r"[ \t]*\.[ \t]*", "", text, flags=re.M)     # "[d20: ...]. Kael" at a line's start
    text = re.sub(r"(?<=[.!?])" + ROLL.pattern + r"[ \t]*\.", "", text)             # "door. [d20: ...]. Vex"
    text = ROLL.sub("", text)
    if writing:
        text = OPEN_ROLL.sub("", text)
        text = re.sub(r"\n[ \t]*[-*•]?[ \t]*\**[ \t]*(R|RE|REC|RECO|RECOR)?[ \t]*$", "", text)
    return re.sub(r"[ \t]+([.,;:!?])", r"\1", text)


def players_text(game):
    """Who plays whom: the user plays one hero; the game master plays everyone else, the companions too."""
    you = find(game, game.get("you") or "") or (game["party"][0] if game["party"] else None)
    others = [c["name"] for c in game["party"] if c is not you]
    if not you:
        return "You play everything: the world, its people and its monsters."
    words = (f"The user plays {you['name']} ({you['cls']}). Never decide what {you['name']} does, says or thinks. "
             "You play everything else: the world, its people and its monsters")
    if others:
        words += (f", and also {you['name']}'s companions in the party: {', '.join(others)}. Give each companion a personality of their own. "
                  "In every turn, have them act, talk and roll by themselves in a way that fits them; they help and advise, "
                  f"and they follow {you['name']}'s lead in big decisions")
    return words + "."


def without_record(reply):
    """The answer as the players see it: the RECORD lines are shown as changes instead."""
    text = TAG.sub("", RECORD.split(reply)[0] if RECORD.search(reply) else reply)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[\s\-*_]+$", "", text)).strip()


def lines_text(rows, done_mark=False):
    return "\n".join((("✓ " if done_mark and row[2] else "") + f"{row[0]}: {row[1]}").rstrip(": ") for row in rows)


def text_lines(text, quests=False):
    """[[name, note], ...] (quests: [[name, note, done], ...]) from what is typed in a box, one per line."""
    rows = []
    for line in text.splitlines():
        line = line.strip().lstrip("-•* ").strip()
        done = quests and line[:1] in "✓✔"
        line = line.lstrip("✓✔ ").strip()
        if not line:
            continue
        name, note = named(line)
        rows.append([name, note, done] if quests else [name, note])
    return rows


def story_text(game):
    """The Story so far box: the story the AI wrote, then what happened in the turns since."""
    events = game.get("events", [])
    lately = (LATELY + "\n" + "\n".join(f"- {e}" for e in events)) if events else ""
    return "\n\n".join(part for part in (game.get("story", "").strip(), lately) if part)


def text_story(typed):
    """(story, events) from the Story so far box."""
    story, _, lately = typed.partition(LATELY)
    return story.strip(), [line.strip().lstrip("-•* ").strip() for line in lately.splitlines() if line.strip().lstrip("-•* ").strip()]


def system_for(game):
    """The game master's instructions. They change only when the story so far does, so Ollama can keep what it already read."""
    genre = genre_of(game)
    words = GM.replace("{players}", players_text(game)).replace("{world}", genre["world"]).replace("{special}", genre["special"]).replace("{money}", genre["money"])
    if len(game["party"]) > 1:
        words += EXAMPLES                  # good answers by an AI, with companions (shown only when there are companions)
    if game.get("idea"):
        words += f"\n\n# The adventure the players asked for\n{game['idea']}"
    if game.get("rules"):
        words += f"\n\n# The players' own rules for you: always follow them\n{game['rules']}"
    if game.get("story"):
        words += f"\n\n# The story so far\n{game['story']}"
    return words


def record_reminder(game):
    """Said at the end of every turn: an AI forgets the record when it is only in its long instructions."""
    money = genre_of(game)["money"]
    hero = find(game, game.get("you") or "") or (game["party"][0] if game["party"] else {"name": "Rook"})
    return ("# Your answer\nWrite what happens next and stop when it is the players' turn. Then end with a line that says RECORD "
            f"and one line for each change: money (GOLD +10 or GOLD -10, in {money}), XP, HP, items (GAIN or LOSE), people met (NPC), "
            "quests (QUEST, DONE), and always one EVENT line. Only what really changed this turn. Give XP +10 to +50 whenever the party "
            "gets past a danger (a fight won, an escape, a lock or a guard got past, a hard deal made), and XP +50 to +100 when a quest is "
            "done. When a quest is done, write DONE with its name and pay the reward that was promised, all of it. "
            "The form, with made-up changes:\n"
            f"RECORD\nEVENT {hero['name']} paid a guard to open the gate.\nGOLD -20\nXP +20\n"
            "NPC Mara: the gate guard, greedy but honest\nQUEST Find the missing courier: last seen at the docks")


def for_gm(game):
    """convert(message, newest) for chat_tab.fit: the dice go with every turn, the game record only with the newest."""
    def convert(message, newest=False):
        if message["role"] == "assistant":
            return {"role": "assistant", "content": message["content"]}
        words = f"# What the party does\n{message['content']}"
        if message.get("dice"):
            words += f"\n\n# Dice for this turn\n{dice_text(message['dice'])}"
        if newest:
            words = f"# The game record\n{record_text(game)}\n\n" + words + "\n\n" + record_reminder(game)
        return {"role": "user", "content": words}
    return convert


def story_cut(game):
    """Where to fold the older turns into the story so far, or None when the turns sent whole are still short."""
    messages, upto = game["messages"], game.get("upto", 0)
    convert = for_gm(game)
    if len(messages) - upto <= KEEP + 2 or sum(size(convert(m)) for m in messages[upto:]) < STORY_AT:
        return None
    cut = len(messages) - KEEP
    while cut < len(messages) and messages[cut]["role"] != "user":
        cut += 1
    return cut if upto < cut < len(messages) else None


def story_request(game, cut):
    happened = "\n\n".join(("The party: " + m["content"]) if m["role"] == "user" else ("Game master: " + for_players(m["content"]))
                           for m in game["messages"][game.get("upto", 0):cut])
    return [{"role": "user", "content": STORY_ASK.format(story=game.get("story") or "(The adventure has just begun.)", happened=happened)}]


# ---------- the page ----------

class RpgPage(ChatPage):
    NEW, DELETE, BOOK = "New adventure…", "Delete this adventure", False
    SONGS = False

    def __init__(self, parent, colours, sans, busy_jobs, folder=None, on_pick=None, on_pause=None):
        """on_pause() pauses every build, so the game master's AI fits in memory."""
        self.boxes, self.folding, self.on_pause, self.pausing = {}, None, on_pause, 0
        super().__init__(parent, colours, sans, busy_jobs, folder or GAMES, on_build=None, on_pick=on_pick)

    def is_game(self):
        return bool(self.chat and self.chat.get("rpg"))

    def build(self):
        super().build()
        bg, panel, text, dim = (self.c[k] for k in ("bg", "panel", "text", "dim"))
        roller = ttk.Menubutton(self.bar, text="🎲 Roll", width=7)
        menu = tk.Menu(roller, tearoff=False)
        for sides in (4, 6, 8, 10, 12, 20, 100):
            menu.add_command(label=f"d{sides}", command=lambda s=sides: self.roll_for_me(s))
        roller["menu"] = menu
        roller.pack(side="left", anchor="s", padx=(0, 8), before=self.entry)

        side = tk.Frame(self.frame, bg=bg, width=360)
        side.pack(side="right", fill="y", padx=(10, 0), before=self.right)
        side.pack_propagate(False)
        self.sheets = ttk.Notebook(side)
        self.sheets.pack(fill="both", expand=True)
        party = tk.Frame(self.sheets, bg=bg)
        self.sheets.add(party, text="Party")
        ttk.Button(party, text="Edit party…", command=self.edit_party).pack(side="bottom", fill="x", pady=(6, 0))
        self.party_view = tk.Text(party, bg=panel, fg=text, font=(self.sans, 10), wrap="word", bd=0, padx=10, pady=8,
                                  highlightthickness=0, state="disabled", cursor="arrow")
        self.party_view.pack(fill="both", expand=True)
        self.party_view.tag_configure("name", font=(self.sans, 11, "bold"), foreground=self.c["accent"], spacing1=8)
        self.party_view.tag_configure("down", foreground=self.c["bad"], font=(self.sans, 10, "bold"))
        self.party_view.tag_configure("dim", foreground=dim)
        for key, title, hint in (("npcs", "People", "One per line, like:  Old Mira: innkeeper in Ravenford, friendly"),
                                 ("quests", "Quests", "One per line, like:  Find the caravan: last seen on the north road\nPut ✓ in front of a finished one."),
                                 ("story", "Story so far", "What happened, one line a turn. When the adventure grows long, the AI sums it up here, so long games stay quick. You can change it."),
                                 ("rules", "Your rules", "Rules the game master always follows, like: keep answers short; no talking animals.")):
            frame = tk.Frame(self.sheets, bg=bg)
            self.sheets.add(frame, text=title)
            tk.Label(frame, text=hint, bg=bg, fg=dim, anchor="w", justify="left", wraplength=340, font=(self.sans, 9)).pack(fill="x", pady=(4, 4))
            box = tk.Text(frame, bg=panel, fg=text, insertbackground=text, font=(self.sans, 10), wrap="word", bd=0, padx=10, pady=8,
                          highlightthickness=0, undo=True)
            box.pack(fill="both", expand=True)
            box.bind("<FocusOut>", lambda e: self.pull())
            self.boxes[key] = box
        self.view.tag_configure("record", foreground=self.c["good"], font=(self.sans, 10))

    # ----- the record on screen -----

    def push(self):
        """Show the game's record in the side panel."""
        game = self.chat if self.is_game() else {"party": [], "gold": 0, "xp": 0, "npcs": [], "quests": [], "story": "", "rules": ""}
        v = self.party_view
        v.configure(state="normal")
        v.delete("1.0", "end")
        if self.is_game():
            v.insert("end", f"{genre_of(game)['money'].title()} {game['gold']}   ·   XP {game['xp']} (level {level_for(game['xp'])})\n", "dim")
        for c in game["party"]:
            v.insert("end", f"{c['name']}\n", "name")
            v.insert("end", f"{c['cls']}, level {c['level']}   ")
            v.insert("end", f"HP {c['hp']}/{c['max_hp']}" + ("  DOWN" if c["hp"] <= 0 else ""), "down" if c["hp"] <= 0 else ())
            v.insert("end", f"   Armor {c['armor']}\n" + "   ".join(f"{a.title()} {sign(c[a])}" for a in ATTRIBUTES) + "\n")
            v.insert("end", ", ".join(c["gear"]) + "\n", "dim")
        if not game["party"]:
            v.insert("end", "Press New adventure to make your party.", "dim")
        v.configure(state="disabled")
        self.shown_text = {"npcs": lines_text(game["npcs"]), "quests": lines_text(game["quests"], True),
                           "story": story_text(game), "rules": game.get("rules", "")}
        for key, box in self.boxes.items():
            box.delete("1.0", "end")
            box.insert("1.0", self.shown_text[key])
            box.edit_reset()

    def pull(self):
        """Keep what was typed in the side panel's boxes."""
        if not self.is_game() or not self.boxes:
            return
        changed = False
        for key, box in self.boxes.items():
            typed = box.get("1.0", "end").strip()
            if typed == self.shown_text.get(key, "").strip():
                continue
            changed = True
            if key == "story":
                self.chat["story"], self.chat["events"] = text_story(typed)
            else:
                self.chat[key] = text_lines(typed, key == "quests") if key in ("npcs", "quests") else typed
            self.shown_text[key] = typed
        if changed:
            save_chat(self.folder, self.chat)

    def show_chat(self):
        super().show_chat()
        if self.boxes:
            self.push()

    def welcome(self):
        if self.is_game():
            self.view.insert("end", "The game master is setting the scene…\n", "dim")
            return
        self.view.insert("end", "Play a role-playing game with the AI as your game master\n", "head")
        self.view.insert("end", "Fantasy, sci-fi, modern or post-apocalyptic: you choose the setting for each adventure.\n", "dim")
        self.view.insert("end", "Press New adventure… to make your party. You play one hero; the AI plays your companions and the world.\n"
                                "The program rolls the dice and keeps your character sheets, money, people and quests on the right.\n"
                                "Say what your hero does, then press Enter. The dice are rolled fairly behind the scenes.\n", "dim")

    def show_message(self, message):
        if message["role"] == "user":
            self.view.insert("end", self.hero() + "\n", "you")
            self.view.insert("end", message["content"] + "\n")
            return
        self.view.insert("end", "Game master\n", "ai")
        self.show_answer(for_players(message["content"]))
        for change in message.get("changes", []):
            self.view.insert("end", "📜 " + change + "\n", "record")
        if message.get("note"):
            self.view.insert("end", message["note"] + "\n", "dim")

    def hero(self):
        if not self.is_game():
            return "You"
        you = find(self.chat, self.chat.get("you") or "") or (self.chat["party"][0] if self.chat["party"] else None)
        return f"You ({you['name']})" if you else "You"

    def speaker(self, model):
        return "Game master" if self.is_game() else model

    def show_writing(self, words):
        if not self.is_game():
            return super().show_writing(words)
        self.view.delete("answer", "end")
        self.view.insert("end", for_players(self.answer, writing=True))

    # ----- adventures -----

    def new_pressed(self):
        if self.answer is not None:
            self.say("Wait for the game master to finish, or press Stop.", "bad")
            return
        NewAdventure(self)

    def new_chat(self):
        self.pull()
        super().new_chat()

    def pick(self):
        self.pull()
        super().pick()

    def start_game(self, title, members, idea="", rules="", genre=GENRE, you=None):
        """Make the adventure and ask the game master for the opening scene. you: the name of the user's hero (else the first)."""
        self.stop()
        self.pull()
        self.chat = new_game(title, members, idea, rules, genre=genre)
        if you and find(self.chat, you):
            self.chat["you"] = find(self.chat, you)["name"]
        elif self.chat["party"]:
            self.chat["you"] = self.chat["party"][0]["name"]
        save_chat(self.folder, self.chat)
        self.fill_list()
        self.show_chat()
        self.send(BEGIN)

    def edit_party(self):
        if not self.is_game():
            self.new_pressed()
            return
        EditParty(self)

    def roll_for_me(self, sides):
        self.entry.insert("insert", f"(I rolled d{sides}: {roll(sides)}) ")
        self.entry.focus_set()

    # ----- talking -----

    def system(self):
        return system_for(self.chat) if self.is_game() else chat_tab.SYSTEM

    def ready(self, messages, context):
        if not self.is_game():
            return fit(messages, context)
        upto = self.chat.get("upto", 0)
        return fit(messages[upto:], context, self.system(), for_gm(self.chat))

    def dress(self, message):
        self.pull()
        message["dice"] = dice_for_turn()

    def send(self, words=None):
        if self.answer is None and not self.is_game():
            self.new_pressed()
            return
        if self.answer is None and self.busy_jobs():
            self.ask_to_pause()
            return
        super().send(words)

    # ----- memory: the game master's AI and a build's AIs don't fit together -----

    def shown(self):
        self.visible = True
        if self.busy_jobs():
            self.ask_to_pause()
        else:
            self.auto_load()

    def start_loading(self, model=None, unload_first=None):
        if self.busy_jobs():
            if unload_first:
                self.unload_quietly(unload_first)
            self.say(f"A game is being built ({', '.join(self.busy_jobs())}), so the game master's AI waits.", "bad")
            return
        super().start_loading(model, unload_first)

    def ask_to_pause(self):
        busy = ", ".join(self.busy_jobs())
        if self.pausing:
            self.say(f"Pausing {busy}… the game master's AI loads when it has stopped.")
            return
        if self.on_pause and messagebox.askyesno(
                "A game is being built", f"{busy} is being built right now. The game master's AI and the builders' AIs "
                                         "don't fit in memory together.\n\nPause the build? Nothing is lost: press Continue "
                                         "on it in the Build tab later."):
            self.on_pause()
            self.pausing = time.monotonic()
            self.say(f"Pausing {busy}… the game master's AI loads when it has stopped.")
            self.frame.after(1000, self.wait_for_pause)
        else:
            self.say(f"{busy} is being built, so the game master waits. Pause it, or come back when it is done.", "bad")

    def wait_for_pause(self):
        if self.busy_jobs() and time.monotonic() - self.pausing < 120:
            self.frame.after(1000, self.wait_for_pause)
            return
        self.pausing = 0
        if self.busy_jobs():
            self.say("The build didn't stop. Stop it in the Build tab.", "bad")
        elif self.visible:
            self.show_ability()
            self.auto_load()

    def free_memory(self):
        """A build is starting: take the game master's AI out of memory (the next turn loads it again)."""
        model, url = self.model.get(), self.settings()[0]
        try:
            if model and model in chat_tab.in_memory(url):      # asked now: what the page last saw may be old
                chat_tab.unload(url, model)
        except (OSError, ValueError):
            pass
        self.loaded.pop(model, None)

    def answered(self, message):
        if not self.is_game():
            return
        message["changes"] = apply_record(self.chat, message["content"])
        self.fold_story()

    def fold_story(self):
        """When the whole turns grow long, the AI folds the older ones into the story so far (in the background)."""
        cut = story_cut(self.chat)
        if cut is None or self.folding:
            return
        url, context, _ = self.settings()
        model, game = self.model.get(), self.chat
        asked, inbox, abilities = story_request(game, cut), self.inbox, self.abilities.get(model, set())
        self.folding = game["id"]

        def work():
            try:
                inbox.put((None, "story", (game["id"], cut, ask_once(url, model, abilities, asked, context, system=SUMMARIZER).strip())))
            except (OSError, ValueError) as e:
                inbox.put((None, "story", (game["id"], cut, "")))
        threading.Thread(target=work, daemon=True).start()

    def news(self, kind, more):
        if kind != "story":
            return
        self.folding = None
        game_id, cut, story = more
        if len(story) < 40:
            return                                 # nothing useful came back: it tries again after the next answer
        if self.is_game() and self.chat["id"] == game_id:
            game = self.chat
        else:
            game = next((g for g in chat_tab.load_chats(self.folder) if g["id"] == game_id), None)
        if not game or game.get("upto", 0) >= cut:
            return
        game["story"], game["upto"] = story, cut
        game["events"] = game.get("events", [])[-3:]          # the older ones are in the story now
        save_chat(self.folder, game)
        if game is self.chat:
            self.push()
            if self.answer is None:
                self.say("The story so far was brought up to date (see its tab), so the next turns stay quick.", "good")

    def finish(self, note="", trouble=False):
        super().finish(note, trouble)
        if self.folding and self.answer is None and not trouble:
            self.say("Writing the story so far in the background…")


# ---------- windows ----------

class NewAdventure:
    def __init__(self, page):
        self.page = page
        c = page.c
        w = self.window = tk.Toplevel(page.frame, bg=c["bg"], padx=16, pady=14)
        w.title("New adventure")
        w.transient(page.frame.winfo_toplevel())

        def label(words, **more):
            tk.Label(w, text=words, bg=c["bg"], fg=more.pop("fg", c["text"]), anchor="w", justify="left", **more).pack(fill="x", pady=(8, 2))
        label("Setting")
        self.genre = ttk.Combobox(w, values=list(GENRES), state="readonly", width=20)
        self.genre.set(GENRE)
        self.genre.pack(anchor="w")
        self.genre.bind("<<ComboboxSelected>>", lambda e: self.genre_picked())
        label("Name of the adventure")
        self.title = tk.Entry(w, bg=c["panel"], fg=c["text"], insertbackground=c["text"], bd=0, font=(page.sans, 11))
        self.title.pack(fill="x", ipady=4)
        self.title.insert(0, "The first adventure")
        label("What kind of adventure? (or leave it empty and the game master chooses). Mixes work too, like: a haunted space station")
        self.idea = tk.Text(w, height=3, bg=c["panel"], fg=c["text"], insertbackground=c["text"], bd=0, wrap="word", font=(page.sans, 10))
        self.idea.pack(fill="x")
        label("Your rules for the game master (optional), like: keep answers short")
        self.rules = tk.Text(w, height=2, bg=c["panel"], fg=c["text"], insertbackground=c["text"], bd=0, wrap="word", font=(page.sans, 10))
        self.rules.pack(fill="x")
        self.classes_note = tk.Label(w, bg=c["bg"], fg=c["dim"], anchor="w", justify="left", wraplength=560)
        self.classes_note.pack(fill="x", pady=(8, 2))
        self.rows = tk.Frame(w, bg=c["bg"])
        self.rows.pack(fill="x")
        self.members = []
        self.genre_picked()
        buttons = tk.Frame(w, bg=c["bg"])
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text="Start the adventure", style="Accent.TButton", command=self.start).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=w.destroy).pack(side="right", padx=8)
        ttk.Button(buttons, text="Add a character", command=self.add).pack(side="left")
        self.title.focus_set()
        self.title.select_range(0, "end")

    def genre_picked(self):
        """A new setting: its classes, and a ready party to start from."""
        genre = GENRES[self.genre.get()]
        self.classes_note.configure(text="Your party (up to 6). Pick the hero you play; the AI plays the others. Classes: " + ", ".join(
            f"{k} ({v['good'].split(',')[0]})" for k, v in genre["classes"].items()))
        for row, _, _ in self.members:
            row.destroy()
        self.members = []
        for name, cls in genre["party"]:
            self.add(name, cls)
        self.you.set(str(self.members[0][0]))

    def add(self, name="", cls=None):
        if len(self.members) >= MOST_PARTY:
            return
        classes = list(GENRES[self.genre.get()]["classes"])
        c = self.page.c
        row = tk.Frame(self.rows, bg=c["bg"])
        row.pack(fill="x", pady=2)
        if not hasattr(self, "you"):
            self.you = tk.StringVar(self.window)
        tk.Radiobutton(row, text="You", variable=self.you, value=str(row), bg=c["bg"], fg=c["text"], selectcolor=c["panel"],
                       activebackground=c["bg"], activeforeground=c["text"]).pack(side="left", padx=(0, 6))
        entry = tk.Entry(row, bg=c["panel"], fg=c["text"], insertbackground=c["text"], bd=0, width=24, font=(self.page.sans, 10))
        entry.insert(0, name)
        entry.pack(side="left", ipady=3)
        choice = ttk.Combobox(row, values=classes, state="readonly", width=14)
        choice.set(cls or classes[0])
        choice.pack(side="left", padx=8)
        one = (row, entry, choice)
        ttk.Button(row, text="Remove", command=lambda: (row.destroy(), self.members.remove(one))).pack(side="left")
        self.members.append(one)

    def start(self):
        members = [(e.get(), ch.get()) for _, e, ch in self.members if e.get().strip()]
        you = next((e.get() for row, e, _ in self.members if str(row) == self.you.get() and e.get().strip()), None)
        if not members:
            messagebox.showinfo("New adventure", "Give at least one character a name.", parent=self.window)
            return
        title, idea, rules = self.title.get(), self.idea.get("1.0", "end"), self.rules.get("1.0", "end")
        genre = self.genre.get()
        self.window.destroy()
        self.page.start_game(title, members, idea, rules, genre, you)


class EditParty:
    """Change the character sheets, gold and XP by hand (the game master's changes can be put right here)."""
    FIELDS = (("name", "Name", 14), ("level", "Level", 5), ("hp", "HP", 5), ("max_hp", "Max HP", 6), ("armor", "Armor", 6),
              ("might", "Might", 5), ("agility", "Agility", 6), ("wits", "Wits", 5), ("spirit", "Spirit", 6), ("gear", "Gear (commas between)", 40))

    def __init__(self, page):
        self.page, game, c = page, page.chat, page.c
        w = self.window = tk.Toplevel(page.frame, bg=c["bg"], padx=16, pady=14)
        w.title("Edit party")
        w.transient(page.frame.winfo_toplevel())
        grid = tk.Frame(w, bg=c["bg"])
        grid.pack(fill="x")
        for col, (_, words, _) in enumerate(self.FIELDS):
            tk.Label(grid, text=words, bg=c["bg"], fg=c["dim"]).grid(row=0, column=col, sticky="w", padx=2)
        self.entries = []
        for r, member in enumerate(game["party"], start=1):
            row = {}
            for col, (key, _, width) in enumerate(self.FIELDS):
                e = tk.Entry(grid, bg=c["panel"], fg=c["text"], insertbackground=c["text"], bd=0, width=width)
                e.insert(0, ", ".join(member[key]) if key == "gear" else str(member[key]))
                e.grid(row=r, column=col, padx=2, pady=2, ipady=3, sticky="we")
                row[key] = e
            self.entries.append((member, row))
        money = tk.Frame(w, bg=c["bg"])
        money.pack(fill="x", pady=(10, 0))
        self.money = {}
        for key, words in (("gold", f"Party {genre_of(game)['money']}"), ("xp", "Party XP")):
            tk.Label(money, text=words, bg=c["bg"], fg=c["dim"]).pack(side="left", padx=(0, 4))
            e = tk.Entry(money, bg=c["panel"], fg=c["text"], insertbackground=c["text"], bd=0, width=8)
            e.insert(0, str(game[key]))
            e.pack(side="left", padx=(0, 14), ipady=3)
            self.money[key] = e
        tk.Label(money, text="You play", bg=c["bg"], fg=c["dim"]).pack(side="left", padx=(0, 4))
        self.you = ttk.Combobox(money, values=[m["name"] for m in game["party"]], state="readonly", width=16)
        hero = find(game, game.get("you") or "") or (game["party"][0] if game["party"] else None)
        self.you.set(hero["name"] if hero else "")
        self.you.pack(side="left")
        buttons = tk.Frame(w, bg=c["bg"])
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text="Save", style="Accent.TButton", command=self.save).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=w.destroy).pack(side="right", padx=8)

    def save(self):
        game = self.page.chat
        try:
            for member, row in self.entries:
                for key, e in row.items():
                    if key == "name":
                        member[key] = e.get().strip() or member[key]
                    elif key == "gear":
                        member[key] = [g.strip() for g in e.get().split(",") if g.strip()]
                    else:
                        member[key] = int(e.get().strip().lstrip("+"))
            for key, e in self.money.items():
                game[key] = max(0, int(e.get().strip()))
            names = [m["name"] for m in game["party"]]
            picked = self.you.current()
            if 0 <= picked < len(names):
                game["you"] = names[picked]          # by place in the list, so a hero renamed here stays yours
        except ValueError:
            messagebox.showinfo("Edit party", "Numbers only in the number boxes (like 12 or -1).", parent=self.window)
            return
        save_chat(self.page.folder, game)
        self.window.destroy()
        self.page.push()
