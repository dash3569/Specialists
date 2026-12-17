"""The Mire-folk's mound in the marsh (no tkinter). See level.py for what the letters mean.

Frog-like people who don't want a fight. Their sentries talk first. Who answers with words becomes a guest (Cave.friends): nobody
fights, and the elder trades (mire_trade.py). Who steals from the store, or fights, has the whole mound against them.
"""
import rules_tables as rules
from level import Find, Group, Level, Room, Thing, Wander

#        0         1         2
#        012345678901234567890123
ROWS = ("########################",     # 0
        "########........########",     # 1   the elder's hall
        "########........########",     # 2
        "#####...........########",     # 3
        "#####.##........########",     # 4
        "#####.####.#############",     # 5
        "#.....####.#######.....#",     # 6   the nursery pools, the store
        "#.....####.#######.....#",     # 7
        "#.....####.#######.....#",     # 8
        "#...............L......#",     # 9
        "#.....####.#######.....#",     # 10
        "######.###.#############",     # 11
        "######.##......#########",     # 12  the landing
        "######.........#########",     # 13
        "#########......#########",     # 14
        "###########E############",     # 15
        "########################")     # 16

LANDING, HALL, STORE = "the landing", "the elder's hall", "the reed store"
ROOMS = (
    Room(LANDING, (9, 12, 14, 14),
         "Wet steps, green lamps, and three spears that point at you. The faces behind them are wide and worried. \"Dry-feet! Why?\""),
    Room("the nursery pools", (1, 6, 5, 10),
         "Warm, shallow pools, and a hundred round eyes just above the water. When you bend down there are none."),
    Room(HALL, (8, 1, 15, 4),
         "Reed mats, smoke, and an old, old frog in a cloak of feathers. \"Sit,\" it says. \"Drip. Then we talk.\""),
    Room(STORE, (18, 6, 22, 10),
         "Baskets up to the roof: dried fish, fishing spears, and shells with something shining in them."),
)
GROUPS = (Group(LANDING, "mire-folk", 3), Group(HALL, "mire-folk", 4), Group(HALL, "mire-folk elder", 1))
PEOPLE = {
    LANDING: (("mire spear", 11.5, 12.6), ("mire spear", 10.2, 13.1), ("mire spear", 13.4, 13.0)),
    HALL: (("mire spear", 9.4, 2.3), ("mire spear", 14.4, 2.3), ("mire spear", 8.9, 3.4), ("mire spear", 14.9, 3.4), ("mire elder", 12.0, 1.9)),
}
WANDERING = (Wander("mire-folk", "1d3", HALL, None, "1d6", True), Wander("giant rat", "1d4", None, "rat", None, False))
THINGS = (Thing((3, 8), "pools", "A very small frog-person climbs onto your boot, looks up, and falls off again."),)
FINDS = (
    Find(STORE, "River pearls, in shells", "2d100+60", "coins", (21.5, 7.5), ("potion",)),
    Find(HALL, "The elder's chest", "1d100+50", "chest", (14.6, 1.5)),
)

MIRE_MOUND = Level("The Mire Mound", ROWS, 0, ROOMS, GROUPS, THINGS, (), WANDERING, finds=FINDS, roof=1.15, stone=(112, 116, 78),
                   parley=LANDING, people=PEOPLE, friendly=True, stores=(STORE,),
                   hello="Reed walls, woven tight as a basket. It smells of fish and warm mud.",
                   tunnels="The floor gives a little with every step. Behind the reeds, something splashes away.")

WELCOME = "{name} puts the weapons down, slowly, and says what you came for. The three talk all at once, in bubbles. Then the spears go " \
          "up. \"Guests,\" says the oldest, as if it were a new word. \"The elder sits up ahead. Touch nothing. Drip where you like.\""
THEFT = "Somebody saw you. A cry goes round the mound like a ring in water. You are nobody's guest any more."


def friends_now(game):
    """The party is welcome here."""
    cave = game.caves.get(MIRE_MOUND.name)
    return bool(cave and cave.friends)


# what the elder trades: (name, price, the words, what is said)
def wares(game):
    """[(name, gold, what it is, more about it)] that the elder will trade now."""
    out = []
    if "guide" not in game.done:
        out.append(("guide", rules.GUIDE_PRICE, "A guide through the marsh",
                    "The dry way to the gorge, past the ford and its toll. Once you have walked it, you know it for good."))
    out.append(("potion", rules.MIRE_POTION, "A healing potion", "It is green, and it moves. It works as well as the chapel's."))
    if "mire scroll" not in game.done:
        out.append(("scroll", rules.MIRE_SCROLL, "A scroll that fell in the water", "\"It glows. The children can't sleep.\" Magic of the third level."))
    return out


def trade(game, name):
    """Returns (True or False, what happens)."""
    import items
    import shop
    price = next(cost for one, cost, _, _ in wares(game) if one == name)
    if not shop.pay(game.heroes, price, game.heroes[0]):
        return False, "\"Not enough shine,\" says the elder, and is sorry about it."
    if name == "guide":
        game.done.add("guide")
        return True, "A young one called Plip ties a lamp to its spear. \"Step where I step. Not there. Not there either.\"\n\nThere is a way " \
                     "from the marsh to the gorge now."
    if name == "scroll":
        game.done.add("mire scroll")
        return True, items.find(game.heroes, "scroll 3")
    return True, items.find(game.heroes, "potion")


def ask(game):
    """What the elder knows about the shrine."""
    return "\"The light up there was a good light once. Then the water came in, and somebody lit it again, from below. The Keeper says a " \
           "word and dry-feet stand still like herons. Don't stand together when he says it. And the dead ones? They don't like your " \
           "holy signs.\""
