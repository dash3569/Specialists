"""The Tusk hall: the third lair (no tkinter). See level.py for what the letters mean.

As high as a church, and nothing in it is narrow. The warlord can be reached straight through the giants' road, through the
sleeping pit, or a thief's way: the locked store behind the feasting hall has a secret door to the warlord's seat.
Everybody here is slow: a party that keeps its distance and shoots has a great advantage.
"""
from level import Find, Group, Level, Master, Room, Thing, Wander

#        0         1         2
#        012345678901234567890123456
ROWS = ("###########################",     # 0
        "#########.........#########",     # 1   the warlord's seat
        "##....###.........#########",     # 2   the store
        "##......S.........##......#",     # 3                        the sleeping pit
        "##....###.........D.......#",     # 4
        "##....###.........##......#",     # 5
        "####L########D######......#",     # 6
        "####.########.######......#",     # 7
        "#........##.....######.####",     # 8   the feasting hall, the giants' road
        "#........##.....######D####",     # 9
        "#........D......##.......##",     # 10                     the boar's pen
        "#........##.....##.......##",     # 11
        "#........##.....D........##",     # 12
        "#........##.....##.......##",     # 13
        "###########.....##.......##",     # 14
        "#############.#############",     # 15
        "#############.#############",     # 16
        "#############E#############",     # 17
        "###########################")     # 18

ROOMS = (
    Room("the giants' road", (11, 8, 15, 14),
         "You stop, and look up. The roof is somewhere above the torchlight. Each step worn into this floor is as long as a "
         "halfling, lying down."),
    Room("the feasting hall", (1, 8, 8, 13),
         "A table made of whole trees, and a fire you could roast an ox in. Somebody has. The ones who are eating it put down "
         "their bones and stand up, and up."),
    Room("the boar's pen", (18, 10, 24, 14),
         "Straw, mud, and a smell that makes your eyes water. Something as big as a cart turns round in the dark."),
    Room("the sleeping pit", (20, 3, 25, 7),
         "Heaps of skins as high as your waist. The snoring stops."),
    Room("the store", (2, 2, 5, 5),
         "Barrels, saddles, half a cart, and a church bell. Whatever a Tusk picks up ends up in here."),
    Room("the warlord's seat", (9, 1, 17, 5),
         "A throne cut from the rock, with a crown of knives above it. The crown moves. \"Little people,\" says a voice like a "
         "millstone, \"in MY hall.\""),
)
GROUPS = (
    Group("the feasting hall", "tusk brute", 3),
    Group("the boar's pen", "cave-boar", 1),
    Group("the sleeping pit", "tusk brute", 2),
    Group("the warlord's seat", "tusk brute", 3),
    Group("the warlord's seat", "tusk warlord", 1),
)
WANDERING = (Wander("tusk brute", "1d2", "the sleeping pit", None, "2d6", True),
             Wander("cave-boar", "1d1", "the boar's pen", None, None, False),
             Wander("giant rat", "1d4+1", None, "rat", None, False))
THINGS = (
    Thing((2, 5), "bell", "The bell of some village church. It must have taken four horses to move."),
    Thing((13, 1), "throne", "The seat is as high as your chin."),
)
FINDS = (
    Find("the feasting hall", "Coins, spilled and forgotten under the table", "2d100", "coins", (4.5, 12.4)),
    Find("the boar's pen", "Somebody's pack, in the straw. The boar didn't care for it", None, "pack", (23.5, 13.4),
         ("potion", "scroll")),
    Find("the sleeping pit", "A chest used as a pillow", "2d100+50", "chest", (24.5, 3.6)),
    Find("the warlord's seat", "The warlord's tribute", "3d100+200", "hoard", (16.4, 1.6), ("potion", "weapon")),
    Find((3, 2), "Good silver, among the saddles", "2d100+150", "junk", (3.5, 2.5), ("armour", "potion")),
)
MASTER = Master("the warlord's seat", 4, "Their warlord is down, and the hall is very quiet.")

TUSK_HALL = Level("The Tusk Hall", ROWS, 0, ROOMS, GROUPS, THINGS, (), WANDERING, finds=FINDS, master=MASTER, roof=2.4,
                  away={"the warlord's seat": (3,)}, stone=(150, 104, 78), hello="The way in is as high as a barn door. You light a torch and feel very small.",
                  tunnels="Even the passages are as wide as a road. Far off, something heavy is being dragged.")
