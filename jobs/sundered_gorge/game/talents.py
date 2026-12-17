"""What each class notices or can do while exploring (no tkinter): the thief listens at doors and picks pockets, the cleric feels evil,
the magic-user reads what nobody else can."""
import items
import rules_tables as rules
import wandering
from creatures import residents
from fight import Hero
from level import DOORS, ROCK, WAYS

FAR = 7                          # how far behind a door somebody can be heard
# what a magic-user makes of old writing: {a Thing's name: (the words, the secret door it gives away or None)}
WRITING = {
    "floor writing": ("The floor is one long sentence. \"The bones keep the short way down,\" it says, and there is a small drawing: a door, "
                      "behind the shelves in the bone chapel.", (3, 7)),
    "names": ("These aren't only names. \"Here lies the prior who blessed the water, and went into it. No holy sign will move him.\" And "
              "lower: \"The gate of the dead is in the west, below the well.\"", (8, 16)),
    "tide marks": ("Somebody counted here, in the old tongue. \"When he says the word, the ones who stand together stand still together. He "
                   "can say it three times.\"", None),
}


def standing(heroes, job):
    return next((hero for hero in heroes if hero["class"] == job and Hero(hero).standing), None)


# ---------- the thief ----------
def best(heroes, skill):
    able = [hero for hero in heroes if Hero(hero).standing and hero.thief_skill(skill)]
    return max(able, key=lambda hero: hero.thief_skill(skill), default=None)


def door_ahead(cave):
    spot = cave.ahead()
    return cave.level.tile(*spot) in DOORS and spot not in cave.opened and cave.looks_like(*spot) == "door"


def behind(cave):
    """The name of the room behind the door in front, or None if it is too far to hear."""
    (x, y), (dx, dy) = cave.ahead(), WAYS[cave.facing]
    for _ in range(FAR):
        x, y = x + dx, y + dy
        if cave.level.tile(x, y) == ROCK:
            return None
        room = cave.level.room_at(x, y)
        if room:
            return room.name
    return None


def listen(cave, heroes):
    """Returns (the thief or None, the roll, the chance, what is heard). It makes no noise, but the caller lets time pass."""
    hero = best(heroes, "hear noise")
    if not hero:
        return None, 0, 0, ""
    chance, rolled, room = min(95, hero.thief_skill("hear noise") + rules.LISTEN_BONUS), rules.roll("1d100"), behind(cave)
    if rolled > chance:
        return hero, rolled, chance, "Only your own heart."
    if not room or room in cave.beaten or not residents(cave.level, room):
        return hero, rolled, chance, "Nothing at all. It really is empty in there, as far as can be heard."
    people = residents(cave.level, room)
    here = cave.present(room)
    many = "Somebody" if len(here) == 1 else "A few of them" if len(here) < 4 else "A whole crowd"
    dead = all(people[n][0] in ("risen", "risen guard", "barrow dead", "barrow knight", "grave-eater", "drowned prior", "pale swimmer") for n in here)
    return hero, rolled, chance, f"{many}, and {'not one of them breathes.' if dead else 'they have no idea.'}"


def pocket_room(cave):
    """The room whose people can be robbed now: straight ahead, and the thief has been there unseen. Or None."""
    room = cave.lived_in()[0]
    return room if room in cave.scouted and room not in cave.picked else None


def pick_pocket(game, cave):
    """Back in on soft feet. Returns (the thief, the roll, the chance, words or None when it goes wrong)."""
    room, hero = pocket_room(cave), best(game.heroes, "pick pockets")
    chance, rolled = min(95, hero.thief_skill("pick pockets") + rules.POCKET_BONUS), rules.roll("1d100")
    if rolled > chance:
        cave.scouted.discard(room)
        return hero, rolled, chance, None
    cave.picked.add(room)
    locked = [spot for spot in cave.level.squares("L") if spot not in cave.opened]
    if locked and not cave.key:
        cave.key = True
        return hero, rolled, chance, "A ring of keys! Every lock in this lair will open for you now."
    gold = rules.roll(rules.POCKET_GOLD)
    game.loot += gold
    return hero, rolled, chance, f"{gold} gold, out of somebody's belt, and they never felt it."


# ---------- the cleric ----------
def sense(cave, heroes):
    """A bad feeling, once for each room, near a place of the cult. Returns words, or None."""
    priest = standing(heroes, "cleric")
    if not priest or not cave.level.evil or cave.room():
        return None
    for dx, dy in WAYS:
        (x, y) = cave.at
        for _ in range(3):
            x, y = x + dx, y + dy
            if cave.level.tile(x, y) == ROCK:
                break
            room = cave.level.room_at(x, y)
            if room:
                if room.name not in cave.beaten | cave.sensed | cave.visited and any(
                        kind_is_evil(kind) for kind, _, _, _ in residents(cave.level, room.name)):
                    cave.sensed.add(room.name)
                    way = ("north", "east", "south", "west")[WAYS.index((dx, dy))]
                    return f"{items.first_name(priest)} stops, and goes pale. \"There is something wicked to the {way}. It is close.\""
                break
    return None


def kind_is_evil(kind):
    from fight import MONSTERS
    return MONSTERS[kind].evil


# ---------- the magic-user ----------
def read(cave, heroes, thing):
    """Old writing on a Thing. Returns words, or None if there is nothing to read here. It may show a secret door."""
    if thing not in WRITING:
        return None
    mage = standing(heroes, "magic-user")
    if not mage:
        return "It is writing, but none of you can read it. A magic-user could."
    words, door = WRITING[thing]
    if door and door not in cave.opened:
        cave.opened.add(door)
        cave.seen.add(door)
    return f"{items.first_name(mage)} reads it aloud. {words}"


def pass_time(cave, steps):
    """Standing still for a while. Returns a Band if somebody turns up."""
    for _ in range(steps):
        band = wandering.step_taken(cave)
        if band:
            return band
    return None
