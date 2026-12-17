"""The clans hear about each other (no tkinter). What the party does to one lair changes the others, when it is back in town.

The first lair of the three clans that falls: the others post more guards (as after an alarm), and the Grenn move their treasure from
the strongroom to the captain's hall. The second: if the Tusks are left, they take a hostage; if the Grenn are left, they offer a
truce to whoever talks to them at the ledge. What has been told is kept in Adventure.done: "guards up", "moved", "hostage", "truce".
"""
import rules_tables as rules

WARRENS, GRENN, TUSKS = "The Gnawer Warrens", "The Grenn Caves", "The Tusk Hall"
CLANS = (WARRENS, GRENN, TUSKS)
STRONGROOM = (17, 2)                         # where the Grenn keep it, and where they take it
MOVED_TO, MOVED_AT = "the captain's hall", (4.0, 4.2)


def hear(game, lairs):
    """After a trip. lairs: {name: Level}. Returns lines of words for the news."""
    fallen, news = [name for name in CLANS if name in game.broken], []
    left = [name for name in CLANS if name not in game.broken]
    if not fallen or not left:
        return news
    if "guards up" not in game.done:
        game.done.add("guards up")
        for name in left:
            game.cave_of(lairs[name]).raise_alarm()
        news.append("Word has gone round the gorge. The other clans are posting more guards." + (
            "" if "exposed" in game.done else " How did they know your names?"))
        cave = game.cave_of(lairs[GRENN])
        if GRENN in left and "moved" not in game.done and MOVED_TO not in cave.beaten:
            number = next(n for n, find in enumerate(cave.level.finds) if find.where == STRONGROOM)
            if number not in cave.taken:
                game.done.add("moved")
                cave.moved[number] = (MOVED_TO, MOVED_AT)
                news.append("And the Grenn have been carrying heavy boxes all night.")
    elif len(fallen) == 2 and left == [TUSKS] and "hostage" not in game.done:
        game.done.add("hostage")
        news.append("The Tusks have taken the miller, and sit on him. \"Nobody comes into our hall,\" they say, \"or we eat him.\"")
    return news


def truce_ready(game):
    """The Grenn have seen what happened to the others, and want to talk."""
    return game.broken >= {WARRENS, TUSKS} and GRENN not in game.broken


def truce(game, cave):
    """Peace with the Grenn. It counts as a lair that no longer raids. Returns (words, gold)."""
    game.done.add("truce")
    game.broken.add(GRENN)
    cave.friends = True
    game.loot += rules.TRUCE_PAY
    for hero in game.learners():
        hero["experience"] += rules.lair_reward(hero["class"], cave.level.master.level)
    return f"The captain comes down to the ledge herself, without her sword. \"The rats are gone. The Tusks are gone. I can count.\" She drops " \
           f"{rules.TRUCE_PAY} gold at your feet. \"We don't raid the farms, and you don't come up here at night.\" You shake hands on it.\n\n" \
           f"It has taught each of you as much as a battle would have (enough for level {cave.level.master.level}).", rules.TRUCE_PAY


def freed(game, cave):
    """The miller, when the warlord is beaten. Returns words, or None."""
    if "hostage" not in game.done or "miller" in game.done or cave.level.name != TUSKS or cave.level.master.room not in cave.beaten:
        return None
    game.done.add("miller")
    game.loot += rules.MILLER_PAYS
    return f"The miller crawls out from under the throne, flat but whole. He presses {rules.MILLER_PAYS} gold on you."
