"""The traitor inside the walls of Thornwatch, the clues, and the end of the story (no tkinter).

One of SUSPECTS is picked when a new game starts (Adventure.traitor), and is saved with it. Everybody differs from everybody else in
at least one of three things: which hand they write with, the ink they use, and the cloak they wear. Each clue in the shrine gives one
of them away. What has been found out is kept in Adventure.done: "clue hand", "clue ink", "clue cloak", "letters" (the Keeper's),
"proof" (from the traitor's own room), "cleared NAME", "exposed" and "heroes".
"""
import random
from collections import namedtuple

import items
import rules_tables as rules
from fight import Hero

Suspect = namedtuple("Suspect", "name job hand ink cloak words innocent")
SUSPECTS = (
    Suspect("Hobb", "sergeant of the gate", "left", "brown", "grey",
            "Keeps the gate book, in brown ink, with the left hand curled round the pen. Sleeps badly. The grey cloak has been mended often.",
            "Forty unsent letters to a sister in the south."),
    Suspect("Ansa", "keeps the general store", "right", "blue", "brown",
            "Adds up your bill with the right hand, in blue ink, and pats the cat with the other. Goes out late, in a brown cloak.",
            "Love letters. From the smith. You put them back."),
    Suspect("Tam", "helps at the chapel", "left", "blue", "brown",
            "Copies prayers in blue ink, left-handed, and smudges every line. Wears a brown cloak, even indoors, even in summer.",
            "A box full of sweet buns, stolen from the chapel kitchen."),
    Suspect("Corvin", "clerk of the counting house", "right", "blue", "grey",
            "Right hand, blue ink, and not one blot in twenty years. Hangs up the grey cloak on the same nail every morning.",
            "A very bad poem about the sea, in nineteen parts."),
    Suspect("Wenna", "cooks at the Crooked Lamp", "left", "blue", "grey",
            "Chalks the menu left-handed, and writes to the mill in blue ink. Nobody has ever seen what is under the grey cloak.",
            "Under the bed: a sword, well oiled, and a very old medal."),
    Suspect("Dorn", "the smith's right hand", "right", "brown", "brown",
            "Strikes with the right, writes with the right, in brown ink made of rust. The brown cloak is full of small burns.",
            "Love letters. From the keeper of the store. You put them back."),
)
NAMES = tuple(one.name for one in SUSPECTS)
CLUES = ("hand", "ink", "cloak")
BOOKS, DESK = "books", "desk"            # the Things in the shrine that hold a clue
TITLE = "The Sundered Gorge"


def pick():
    return random.Random().choice(NAMES)             # dice of its own: nothing else in the game can give it away


def suspect(name):
    return next(one for one in SUSPECTS if one.name == name)


def the_one(game):
    return suspect(game.traitor)


# ---------- the clues ----------
def clue(game, which, words):
    """Note a clue. Returns the words, or what is said the second time."""
    if f"clue {which}" in game.done:
        return None
    game.done.add(f"clue {which}")
    return words


def look_at(game, thing):
    """A Thing in the shrine that tells something about the traitor. Returns words, or None."""
    one = the_one(game)
    if thing == BOOKS:
        return clue(game, "ink", f"Between two pages lies a note that is newer than the book: \"They come by the goat path. Double the "
                                 f"guard.\" Who in Thornwatch knew that? It is written in {one.ink} ink.")
    if thing == DESK:
        smudge = "The lines are smudged all the way, as if the writer's own hand kept dragging over them: left-handed." if one.hand == "left" \
            else "There isn't one smudge on it: whoever drew this is right-handed."
        return clue(game, "hand", f"A map of Thornwatch, with every guard's round drawn in. Somebody inside the walls made it. {smudge}")
    return None


def freed(game):
    """The prisoner in the cages has seen something. Returns words, or None."""
    return clue(game, "cloak", "A carter from the lower farms climbs out of a cage, and can't stop shaking your hand. \"Somebody from the town "
                               f"came down here, to talk to that Keeper. I never saw the face. But I saw the cloak. It was {the_one(game).cloak}.\"")


def letters(game):
    """What the Keeper's letters say."""
    one = the_one(game)
    game.done.update(("letters", "clue ink", "clue hand"))
    return f"A dozen letters from inside the walls, with no name under them. {one.ink.capitalize()} ink, and a {one.hand}-handed writer. The captain " \
           "must see these."


def known(game):
    """What the party knows, a line for each clue."""
    one, lines = the_one(game), []
    for which, words in (("ink", f"writes in {one.ink} ink"), ("hand", f"is {one.hand}-handed"), ("cloak", f"wears a {one.cloak} cloak")):
        if f"clue {which}" in game.done:
            lines.append(words)
    return lines


def possible(game):
    """The suspects that all the clues so far fit, without those who were cleared."""
    one = the_one(game)
    return [other for other in SUSPECTS if f"cleared {other.name}" not in game.done
            and all(getattr(other, which) == getattr(one, which) for which in CLUES if f"clue {which}" in game.done)]


def suspicious(game):
    """The party knows that there is a traitor at all."""
    return bool(known(game)) or "letters" in game.done


# ---------- at Thornwatch ----------
def confide(game):
    """Somebody tells a priest what they would tell nobody else: one who can't be the traitor. Once. Returns words, or None."""
    priest = next((hero for hero in game.heroes if hero["class"] == "cleric" and Hero(hero).standing), None)
    if not priest or "confided" in game.done or not suspicious(game):
        return None
    innocent = [one for one in possible(game) if one.name != game.traitor] or [one for one in SUSPECTS if one.name != game.traitor]
    one = random.choice(innocent)
    game.done.update(("confided", f"cleared {one.name}"))
    return f"An old woman takes {items.first_name(priest)} aside. \"I wouldn't tell the others. But to a priest... The night the goat path was " \
           f"betrayed, {one.name} sat with my sick boy until morning.\" It wasn't {one.name}."


def search_chance(game):
    """(the thief who would do it, the chance in 100), or (None, 0)."""
    able = [hero for hero in game.heroes if Hero(hero).standing and hero.thief_skill("move quietly")]
    hero = max(able, key=lambda one: one.thief_skill("move quietly"), default=None)
    return hero, min(95, hero.thief_skill("move quietly") + rules.SCOUT_BONUS) if hero else 0


def search_room(game, name):
    """The thief looks round somebody's room. Returns (title, words). Once a day, and being caught costs money."""
    hero, chance = search_chance(game)
    if not hero:
        return "No thief", "None of you can do that without being heard."
    if game.searched_on == game.day:
        return "Not twice a day", "The whole street is awake. Wait until tomorrow."
    game.searched_on = game.day
    rolled, thief = rules.roll("1d100"), items.first_name(hero)
    words = f"{thief} goes up the back stairs. Rolled {rolled}, needs {chance} or less.\n\n"
    if rolled > chance:
        paid = fine(game, rules.CAUGHT_FINE)
        return "Caught!", words + f"A shutter bangs, and {name} is standing in the door with a candle. The guards let {thief} go in the end. " \
                                  f"It costs {paid:g} gold."
    if name == game.traitor:
        game.done.update(("proof", *(f"clue {which}" for which in CLUES)))
        return "Found!", words + "Under a loose board lies a small green lantern, and beside it the Keeper's answers, tied up with string. " \
                                 f"It is {name}! The captain has to hear this."
    game.done.add(f"cleared {name}")
    return "Nothing", words + f"{suspect(name).innocent} Whatever {name} hides, it isn't a drowned lantern."


def pocket_chance(game):
    able = [hero for hero in game.heroes if Hero(hero).standing and hero.thief_skill("pick pockets")]
    hero = max(able, key=lambda one: one.thief_skill("pick pockets"), default=None)
    return hero, min(95, hero.thief_skill("pick pockets") + rules.POCKET_BONUS) if hero else 0


def pick_pocket(game, name):
    """In the crowd at the Crooked Lamp. The traitor carries a note that gives one more clue. It shares the day with search_room()."""
    hero, chance = pocket_chance(game)
    if not hero:
        return "No thief", "None of you has the fingers for that."
    if game.searched_on == game.day:
        return "Not twice a day", "Everybody has a hand on their purse now. Wait until tomorrow."
    game.searched_on = game.day
    rolled, thief = rules.roll("1d100"), items.first_name(hero)
    words = f"{thief} bumps into {name} at the bar. Rolled {rolled}, needs {chance} or less.\n\n"
    if rolled > chance:
        return "Caught!", words + f"\"That is my pocket,\" says {name}, quite loudly. It costs {fine(game, rules.CAUGHT_FINE):g} gold to make it a joke."
    if name != game.traitor:
        return "Nothing", words + "A button, half a biscuit and a shopping list. Everything goes back where it was."
    one = the_one(game)
    new = [which for which in CLUES if f"clue {which}" not in game.done]
    if new:
        game.done.add(f"clue {new[0]}")
    return "A note", words + f"A scrap of paper with a small green lantern drawn on it, and tonight's hour. In {one.ink} ink. That is no shopping " \
                             "list, but the captain will want more than this."


def fine(game, gold):
    """The party pays, as far as it can."""
    import shop
    gold = min(gold, int(shop.purse(game.heroes)))
    if gold:
        shop.pay(game.heroes, gold, game.heroes[0])
    return gold


def accuse(game, name):
    """Before the captain. Returns (title, words)."""
    if not game.done & {"letters", "proof"}:
        return "The captain", "\"That is a heavy word,\" says the captain. \"Bring me something in writing. The Keeper must have kept the " \
                              "letters. Or the traitor has kept the answers.\""
    if game.accused_on == game.day:
        return "The captain", "\"You have accused enough people for one day.\""
    if name != game.traitor:
        game.accused_on = game.day
        game.done.add(f"cleared {name}")
        paid = fine(game, rules.WRONG_FINE)
        return "The wrong one", f"The captain lays the letters beside {name}'s own writing, and looks at them for a long time. \"No. That isn't the " \
                                f"same hand. You owe {name} an apology, and {paid:g} gold.\""
    game.done.add("exposed")
    for hero in game.learners():
        hero["gold"] = round(hero["gold"] + rules.TRAITOR_REWARD, 2)
    return "The traitor", f"{name} reads the first line, and doesn't read on. \"They said the water would take all of you, whatever I did,\" says " \
                          f"{name}. \"I only wanted to be on the dry side.\" The guards take {name} away.\n\nThe captain gives each of you " \
                          f"{rules.TRAITOR_REWARD} gold." + ("" if keeper_beaten(game) else " \"Now for the one who wrote back.\"")


# ---------- the end ----------
def keeper_beaten(game):
    return "The Drowned Level" in game.broken


def finished(game):
    """The Keeper is beaten and the traitor exposed, and the captain hasn't said so yet."""
    return keeper_beaten(game) and "exposed" in game.done and "heroes" not in game.done


def make_heroes(game):
    """The captain's reward. The crack in the gorge is open from now on."""
    game.done.add("heroes")
    for hero in game.learners():
        hero["gold"] = round(hero["gold"] + rules.HERO_REWARD, 2)
        if TITLE not in hero["adventures_finished"]:
            hero["adventures_finished"].append(TITLE)
