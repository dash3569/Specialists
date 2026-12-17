"""Saving, loading, and carrying heroes to other adventures (no tkinter).

Nothing is ever written until use() has said where: main.py does that, and the tests give a temporary folder. A save is one
JSON file for each slot. Everything in Adventure and in each Cave goes in by itself, so a new field there needs nothing here,
and a save from before it was added gets what the field starts with. Cave levels are found again by their names.
The export folder holds one file for each hero, in the shape of character.py, for later adventures to read.
"""
import json
import os
import time
from pathlib import Path

from adventure import Adventure, Cave
from character import BadCharacter, Character

FORMAT, GAME = 1, "The Sundered Gorge"
SLOTS = (1, 2, 3, 4, 5)
NOT_SAVED = ("heroes", "caves", "slot")          # these are written in their own way, or not at all
PLACE = {"saves": None, "party": None}


def use(folder):
    """folder: where all the games keep their things, ~/.local/share/specialists-games."""
    folder = Path(folder)
    PLACE.update(saves=folder / "sundered_gorge" / "saves", party=folder / "party_export")


# ---------- Python's values as JSON and back ----------
def pack(value):
    if isinstance(value, dict):
        return {"dict": [[pack(key), pack(one)] for key, one in value.items()]}
    if isinstance(value, (set, frozenset)):
        return {"set": [pack(one) for one in sorted(value, key=repr)]}
    if isinstance(value, tuple):
        return {"tuple": [pack(one) for one in value]}
    if isinstance(value, list):
        return [pack(one) for one in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(f"{value!r} can't be saved")


def unpack(value):
    if isinstance(value, list):
        return [unpack(one) for one in value]
    if isinstance(value, dict):
        (kind, inside), = value.items()
        if kind == "dict":
            return {unpack(key): unpack(one) for key, one in inside}
        return {"set": set, "tuple": tuple}[kind](unpack(one) for one in inside)
    return value


def fields(thing, without):
    return {name: pack(value) for name, value in vars(thing).items() if name not in without}


def fill_in(thing, saved):
    """Only fields that this version of the game still has."""
    for name, value in saved.items():
        if name in vars(thing):
            setattr(thing, name, unpack(value))


# ---------- a whole game ----------
def to_record(game):
    return {"format": FORMAT, "game": GAME, "saved": time.time(), "heroes": [hero.record for hero in game.heroes],
            "adventure": fields(game, NOT_SAVED),
            "caves": {name: fields(cave, ("level",)) for name, cave in game.caves.items()}}


def from_record(record):
    from lairs import level_called
    if record.get("format") != FORMAT or record.get("game") != GAME:
        raise ValueError("not a save of this game")
    game = Adventure([Character(one) for one in record["heroes"]])
    fill_in(game, record["adventure"])
    for name, saved in record["caves"].items():
        level = level_called(name, game)
        if level:
            game.caves[name] = cave = Cave(level, game.easy)
            fill_in(cave, saved)
    return game


def write(path, record):
    """First beside it, then in its place, so a crash never leaves half a save."""
    path.parent.mkdir(parents=True, exist_ok=True)
    beside = path.with_suffix(".new")
    with open(beside, "w", encoding="utf-8") as file:
        json.dump(record, file, ensure_ascii=False, indent=1, allow_nan=False)
        file.flush()
        os.fsync(file.fileno())
    os.replace(beside, path)


def path_of(slot):
    return PLACE["saves"] / f"slot{slot}.json"


def save(game, slot=None):
    """Into its own slot, or into this one from now on. A new game takes the first empty slot. True if it was written: there
    may be no empty slot, or no room on the disk."""
    if PLACE["saves"] is None:
        return False
    slot = slot or game.slot or next((one for one in SLOTS if not path_of(one).exists()), None)
    if slot is None:
        return False
    try:
        write(path_of(slot), to_record(game))
    except OSError:
        return False
    game.slot = slot
    return True


def load(slot):
    """The Adventure in a slot, or None if it can't be read."""
    try:
        with open(path_of(slot), encoding="utf-8") as file:
            game = from_record(json.load(file))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, BadCharacter):
        return None
    game.slot = slot
    return game


def slots():
    """[(slot, what is in it)]: None if it is empty, "damaged", or {"who", "day", "easy", "saved"}."""
    found = []
    for slot in SLOTS if PLACE["saves"] else ():
        if not path_of(slot).exists():
            found.append((slot, None))
            continue
        game = load(slot)
        found.append((slot, "damaged" if not game else {
            "who": [(hero["name"].split()[0], hero["class"], hero["level"]) for hero in game.heroes], "day": game.day,
            "easy": game.easy, "saved": path_of(slot).stat().st_mtime}))
    return found


def newest():
    """The slot that was saved last, or None."""
    full = [(what["saved"], slot) for slot, what in slots() if isinstance(what, dict)]
    return max(full)[1] if full else None


# ---------- heroes who go on to other adventures ----------
def export(game):
    """One file for each hero. Somebody who was only a guest goes back as they came. Returns the folder, or None."""
    if PLACE["party"] is None:
        return None
    try:
        for hero in game.heroes:
            record = game.guests.get(hero["id"], hero.record)
            json.loads(Character(record).to_json())                  # never write a broken one over a good one
            write(PLACE["party"] / f"{''.join(letter for letter in hero['id'] if letter.isalnum())}.json", record)
    except (OSError, BadCharacter):
        return None
    return PLACE["party"]


def exported():
    """The heroes in the export folder that this game can read, the strongest first."""
    found = []
    for path in sorted(PLACE["party"].glob("*.json")) if PLACE["party"] and PLACE["party"].is_dir() else ():
        try:
            found.append(Character.from_json(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, BadCharacter):
            continue
    unique = {hero["id"]: hero for hero in found}
    return sorted(unique.values(), key=lambda hero: (-hero["level"], hero["name"]))
