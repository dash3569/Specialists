"""The Grenn caves: the second lair (no tkinter). See level.py for what the letters mean.

High, cold and wide, with one long gallery that everything opens into. The captain can be reached through the gallery, or by
the old back way, behind a secret door in the bow-maker's cave. If a scout gets away from a fight, two more raiders wait
beside the captain (away).
"""
from level import Find, Group, Level, Master, Room, Thing, Wander

#        0         1         2
#        01234567890123456789012345678
ROWS = ("#############################",     # 0
        "###.........#################",     # 1   the captain's hall
        "###.........##....##.......##",     # 2       the strongroom, the sleeping cave
        "#.S.........L.....##.......##",     # 3
        "#.#.........##....##.......##",     # 4
        "#.#.........########.......##",     # 5
        "#.####D################D#####",     # 6
        "#.####.################.#####",     # 7
        "#.#........................##",     # 8   the long gallery
        "#.#........................##",     # 9
        "#.#........................##",     # 10
        "#.###D########.########J#####",     # 11
        "#.###.########.########.#####",     # 12
        "#.#......###.....###......###",     # 13  the bow-maker's cave, the ledge, the cold store
        "#.S......###.....###......###",     # 14
        "###......#####.#####......###",     # 15
        "###......#####.#####......###",     # 16
        "##############E##############",     # 17
        "#############################")     # 18

ROOMS = (
    Room("the ledge", (12, 13, 16, 14),
         "A shelf of rock over the valley. Grey faces, strung bows. \"That's far enough,\" says one of them."),
    Room("the long gallery", (3, 8, 26, 10),
         "Your footsteps come back to you from far away. The roof is lost in the dark, and the torch finds only one wall."),
    Room("the bow-maker's cave", (3, 13, 8, 16),
         "Curls of wood on the floor, and bow staves drying in rows. Two of the Grenn look up from their work."),
    Room("the cold store", (20, 13, 25, 16),
         "Ice-cold water runs down the walls. Stolen barrels and sacks are stacked up here, with the farms' marks on them."),
    Room("the sleeping cave", (20, 2, 26, 5),
         "Hammocks, hung high between iron hooks. Some of them swing, and some of them are empty already."),
    Room("the captain's hall", (3, 1, 11, 5),
         "Torn banners hang from a roof as high as a chapel's. A tall grey captain puts down her cup, and picks up a sword."),
    Room("the strongroom", (14, 2, 17, 4),
         "No dust in here. Somebody counts all of this every evening."),
)
GROUPS = (
    Group("the ledge", "grenn raider", 2),
    Group("the ledge", "grenn scout", 1),
    Group("the bow-maker's cave", "grenn raider", 2),
    Group("the sleeping cave", "grenn raider", 4),
    Group("the captain's hall", "grenn raider", 4),
    Group("the captain's hall", "grenn captain", 1),
)
WANDERING = (Wander("grenn raider", "1d2", "the sleeping cave", None, "1d6", True),
             Wander("grenn scout", "1d2", None, "grenn scout", "1d4", True),
             Wander("giant rat", "1d4", None, "rat", None, False))
THINGS = (
    Thing((25, 16), "barrels", "Salt pork, apples and lamp oil: what went missing from half the farms in the valley."),
    Thing((17, 2), "strongbox", "Coins in neat piles, each with a scrap of paper. The Grenn are careful robbers."),
)
FINDS = (
    Find("the ledge", "A purse for the night watch", "4d10", "coins", (15.6, 13.4)),
    Find("the bow-maker's cave", "The bow-maker's savings", "1d100", "chest", (8.4, 15.6), ("potion", "grenn arrows")),
    Find("the sleeping cave", "Purses, left under the pillows", "2d100", "coins", (25.5, 2.5)),
    Find("the captain's hall", "The captain's chest", "1d100+150", "chest", (10.5, 1.6), ("potion",)),
    Find((25, 16), "Among the barrels", None, "pack", (25.5, 16.4), ("oil", "oil", "potion")),
    Find((17, 2), "The Grenn's takings", "2d100+250", "hoard", (17.5, 2.5), ("armour", "scroll")),
)
MASTER = Master("the captain's hall", 3, "Their captain is beaten, and the Grenn are scattered.")

GRENN_CAVES = Level("The Grenn Caves", ROWS, 0, ROOMS, GROUPS, THINGS, (), WANDERING, finds=FINDS, master=MASTER,
                    roof=1.7, stone=(116, 128, 140), away={"the captain's hall": (3, 4)}, parley="the ledge",
                    hello="You climb the goat path, light a torch and step in out of the wind.",
                    tunnels="A cold draught pulls at the torch. The walls are dry here, and cut straight.")
