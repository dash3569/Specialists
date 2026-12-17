"""The Shrine of the Drowned Lantern (no tkinter): the last and hardest lair, three levels deep. See level.py for the letters.

The upper shrine: the cult's halls. Here are the first traps of the adventure. From the porch, the straight way goes through the
nave; a side passage (with a trap) reaches the bone chapel, where a secret door comes out beside the stairs.
"""
from level import Find, Group, Level, Master, Room, Thing, Trap, Wander

#        0         1         2
#        012345678901234567890123456
UPPER = ("###########################",     # 0
         "#########.........#########",     # 1   the lantern hall
         "#....####.........###.....#",     # 2   the stairs, the reading room
         "#....D.TD.........D.T.....#",     # 3
         "#....####.........###.....#",     # 4
         "###.#####.........###.....#",     # 5
         "###.#########D#########D###",     # 6
         "###S#########.#########.###",     # 7
         "##.....#...........##.....#",     # 8   the bone chapel, the nave, the sleeping cells
         "##.....D...........D......#",     # 9
         "##.....#...........##.....#",     # 10
         "##.....#...........##.....#",     # 11
         "####.########D#############",     # 12
         "####.########.#############",     # 13
         "####.#####.......####...###",     # 14  the porch, the wax store
         "####..T..........S.T....###",     # 15
         "##########.......####...###",     # 16
         "#############E#############",     # 17
         "###########################")     # 18

PORCH, NAVE, CHAPEL, CELLS, HALL, READING, STAIRS, WAX = (
    "the porch", "the nave", "the bone chapel", "the sleeping cells", "the lantern hall", "the reading room", "the stairs", "the wax store")
ROOMS = (
    Room(PORCH, (10, 14, 16, 16),
         "Wet footprints on old marble, all of them going in. Three robed figures put down their buckets, and pick up iron."),
    Room(NAVE, (8, 8, 18, 11),
         "Pillars like drowned trees. A row of people kneels with their backs to you. Two of them have no flesh on their hands."),
    Room(CHAPEL, (2, 8, 6, 11),
         "Shelves of bones, sorted and labelled. Then a label moves. They climb down one by one, and are in no hurry."),
    Room(CELLS, (21, 8, 25, 11),
         "Straw beds, and a damp robe on every hook. Acolytes sit up and blink at the torch. \"You are not the relief,\" says one."),
    Room(HALL, (9, 1, 17, 5),
         "An iron lantern as big as a cart hangs on a chain, burning green. Under it stands a tall man with a ring of keys. "
         "\"The tide takes everybody,\" he says. \"You are early.\""),
    Room(READING, (21, 2, 25, 5),
         "Books swollen with water, chained to their desks. The ink has run, and it has run uphill."),
    Room(STAIRS, (1, 2, 4, 4),
         "Broad steps go down into the dark, worn hollow in the middle. The air that comes up smells of dust and old flowers."),
    Room(WAX, (21, 14, 23, 16),
         "A hidden store: candles in boxes, and under the candles what the candles are paid with."),
)
GROUPS = (Group(PORCH, "acolyte", 2), Group(PORCH, "lantern guard", 1), Group(NAVE, "acolyte", 2), Group(NAVE, "risen guard", 4),
          Group(CHAPEL, "risen", 8), Group(CELLS, "acolyte", 6), Group(HALL, "acolyte", 2), Group(HALL, "lantern guard", 4),
          Group(HALL, "shrine warden", 1))
PEOPLE = {
    PORCH: (("acolyte", 11.6, 14.6), ("lantern guard", 13.5, 14.4), ("acolyte hook", 15.4, 14.6)),
    NAVE: (("acolyte", 11.5, 8.6), ("risen guard", 12.6, 8.9), ("risen guard", 14.4, 8.9), ("acolyte hook", 15.5, 8.6),
           ("risen guard", 10.5, 9.3), ("risen guard", 16.5, 9.3)),
    CHAPEL: (("risen", 3.5, 8.5), ("risen", 5.5, 8.6), ("risen", 2.6, 9.4), ("risen", 4.5, 9.5), ("risen", 2.6, 10.7), ("risen", 5.4, 10.7),
             ("risen", 4.4, 8.4), ("risen", 3.6, 10.4)),
    CELLS: (("acolyte", 22.5, 8.6), ("acolyte hook", 24.5, 8.5), ("acolyte", 23.6, 10.6), ("acolyte hook", 25.3, 10.4),
            ("acolyte", 23.4, 8.9), ("acolyte", 25.2, 9.3)),
    HALL: (("acolyte", 10.6, 2.4), ("lantern guard", 12, 2.7), ("shrine warden", 13.5, 2.0), ("lantern guard", 15, 2.7),
           ("acolyte hook", 16.4, 2.4), ("lantern guard", 11.2, 3.6), ("lantern guard", 15.8, 3.6)),
}
WANDERING = (Wander("acolyte", "1d3", CELLS, None, "2d6", True), Wander("risen", "1d4", CHAPEL, None, None, False),
             Wander("giant rat", "1d6", None, "rat", None, False))
TRAPS = (
    Trap((6, 15), "a tripwire", "A wet cord, at the height of a shin. It goes up the wall to a net full of stones.",
         "A net opens, and stones come down on everybody!", "2d6", True),
    Trap((7, 3), "a pressing stone", "One flagstone is cleaner than the rest. There are small round holes in the wall beside it.",
         "The stone clicks, and darts fly out of the wall!", "2d6"),
    Trap((20, 3), "a spear trap", "The carved fish in the wall has no teeth. It has a spear.",
         "The stone fish spits out a spear!", "2d8"),
    Trap((19, 15), "a jar on a string", "A jar is balanced over the passage, and it is smoking a little.",
         "The jar bursts, and burning oil splashes over everybody!", "2d6", True),
)
THINGS = (
    Thing((24, 3), "books", "The desks stand in rows, like in a school. On the last one somebody has scratched: I WANT TO GO HOME."),
    Thing((13, 3), "lantern", "The lantern is full of water, and the flame burns at the bottom of it."),
)
FINDS = (
    Find(PORCH, "The poor box", "4d10+20", "coins", (16.4, 14.5)),
    Find(NAVE, "Offerings, in a font", "2d100+50", "coins", (17.6, 8.4)),
    Find(CHAPEL, "Rings on the fingers of the risen", "2d100+60", "ring", (6.4, 8.5)),
    Find(CELLS, "What the acolytes brought with them", "1d100+60", "pack", (21.5, 8.5), ("potion", "potion")),
    Find(HALL, "The warden's strongbox", "2d100+300", "chest", (16.5, 1.5), ("scroll 3", "potion")),
    Find(READING, "A dry page between wet ones", None, "pack", (25.4, 2.5), ("scroll 2",)),
    Find((22, 15), "The candle money", "3d100+250", "hoard", (22.5, 15.5), ("potion", "potion")),
)

UPPER_SHRINE = Level(
    "The Drowned Lantern", UPPER, 0, ROOMS, GROUPS, THINGS, TRAPS, WANDERING, finds=FINDS,
    master=Master(HALL, 5, "The warden is beaten, and the halls of the cult are quiet."), roof=1.6, stone=(104, 132, 126), people=PEOPLE,
    hello="The doors stand open. Water runs down the steps, out of a shrine on top of a mountain. Mind your feet: these people set traps.",
    tunnels="Dressed stone, slick with water. Green light moves on the roof, as if you walked under a river.")

# ---------------------------------------------------------------- the crypts
#          0         1         2
#          012345678901234567890123456
LOWER = ("###########################",     # 0
         "#.....#####.....####......#",     # 1   the abbot's tomb, the foot of the stairs, the knight's tomb
         "#.....#####.....####......#",     # 2
         "#.....#####.....####......#",     # 3
         "#####T#######D#######D#####",     # 4
         "#####D#######.#######.#####",     # 5
         "####...................####",     # 6   the hall of niches
         "####...................####",     # 7
         "####...................####",     # 8
         "####D########D########D####",     # 9
         "####T########T########.####",     # 10
         "#.....#######.######......#",     # 11  the merchant's tomb, the candle chapel
         "#.....###.........##......#",     # 12  the well
         "#.....###.........D.......#",     # 13
         "#########.........##......#",     # 14
         "#########.........#########",     # 15
         "###.....S.........#########",     # 16
         "###E#######################",     # 17  the old gate
         "###########################")     # 18

FOOT, NICHES, ABBOT, KNIGHT, MERCHANT, CANDLES, WELL = (
    "the foot of the stairs", "the hall of niches", "the abbot's tomb", "the knight's tomb", "the merchant's tomb", "the candle chapel",
    "the well")
UPPER_STAIRS, FOOT_STAIRS = (1, 3), (13, 1)
CRYPTS = Level(
    "The Crypts", LOWER, 0,
    (
        Room(FOOT, (11, 1, 15, 3), "The stairs end in dust. Names are cut into every stone here, and most of them are scratched out."),
        Room(NICHES, (4, 6, 22, 8),
             "A long hall of shelves, and a sleeper on every shelf. The torch crackles. All along the wall, heads turn."),
        Room(ABBOT, (1, 1, 5, 3),
             "A stone abbot lies on a stone bed, smiling. Those who stand round it are not smiling. They have waited a long time."),
        Room(KNIGHT, (20, 1, 25, 3),
             "Banners hang in cobweb. The lid of the tomb lies on the floor in two pieces, and its owner sits on the edge and looks at you."),
        Room(MERCHANT, (1, 11, 5, 13),
             "A rich man's tomb, with scales carved over the door. Thin things with long nails look up from what they were eating."),
        Room(CANDLES, (20, 11, 25, 14),
             "A hundred candles. Acolytes with spades, and an open grave. \"We only wake them,\" says one. \"He does the rest.\""),
        Room(WELL, (9, 12, 17, 16),
             "A round black well, with steps going down inside it. Beside it stands a prior, dripping. He drowned long ago, and "
             "it has not stopped him."),
    ),
    (Group(NICHES, "risen", 8), Group(NICHES, "risen guard", 3), Group(ABBOT, "barrow dead", 3), Group(KNIGHT, "barrow knight", 1),
     Group(KNIGHT, "risen guard", 2), Group(MERCHANT, "grave-eater", 5), Group(CANDLES, "acolyte", 4), Group(CANDLES, "lantern guard", 2),
     Group(WELL, "drowned prior", 1), Group(WELL, "barrow dead", 2), Group(WELL, "grave-eater", 2)),
    (Thing((5, 16), "draught", "Fresh air! Grass roots hang from the roof. Somebody carried stones out this way once, and bodies in."),),
    (
        Trap((5, 4), "a blade in the door frame", "A thin slot runs down the door frame, and there is oil in it.",
             "A long blade swings out of the door frame!", "3d6"),
        Trap((4, 10), "a false floor", "The merchant kept his scales to the end: this slab tips.",
             "The floor tips like a pair of scales, and drops you on old spikes!", "2d8"),
        Trap((13, 10), "a breath of the dead", "Little clay mouths in the wall, stopped with wax. The wax is cracked.",
             "The clay mouths open, and grey dust blows over everybody!", "2d6", True),
    ),
    (Wander("risen", "1d6", NICHES, None, None, False), Wander("grave-eater", "1d2", None, "grave-eater", None, False),
     Wander("acolyte", "1d3", CANDLES, None, "2d6", True)),
    finds=(
        Find(ABBOT, "The abbot's silver, under the stone bed", "3d100+200", "chest", (1.6, 1.6), ("scroll 3",)),
        Find(KNIGHT, "The knight's grave goods", "2d100+150", "hoard", (25.4, 1.6), ("blade", "armour")),
        Find(MERCHANT, "The merchant's last bargain", "4d100+300", "chest", (1.6, 12.6), ("potion",)),
        Find(CANDLES, "What the spades have turned up", "2d100+100", "coins", (25.4, 11.6), ("potion", "oil")),
        Find(WELL, "Offerings round the well", "3d100+200", "coins", (9.6, 12.6), ("scroll 3", "potion", "potion")),
    ),
    master=Master(WELL, 6, "The prior lies still at last, and so does everybody he woke."), roof=1.25, stone=(128, 120, 112),
    people={
        NICHES: tuple(("risen", 5.5 + 2.2 * n, 6.4 if n % 2 else 8.5) for n in range(8)) + (
            ("risen guard", 7, 7.4), ("risen guard", 13.5, 7.3), ("risen guard", 19, 7.5)),
        ABBOT: (("barrow dead", 2.4, 1.6), ("barrow dead", 3.5, 1.7), ("barrow dead", 2.4, 2.8)),
        KNIGHT: (("barrow knight", 22.5, 1.7), ("risen guard", 21.2, 1.9), ("risen guard", 23.8, 1.9)),
        MERCHANT: (("grave-eater", 1.7, 12.5), ("grave-eater", 2.7, 13.2), ("grave-eater", 3.7, 12.5), ("grave-eater", 4.6, 13.3),
                   ("grave-eater", 3.2, 13.6)),
        CANDLES: (("acolyte", 21.5, 11.6), ("acolyte hook", 23.5, 11.6), ("acolyte", 24.7, 12.7), ("acolyte hook", 23.4, 13.5),
                  ("lantern guard", 22.4, 12.6), ("lantern guard", 24.5, 13.6)),
        WELL: (("drowned prior", 13.5, 14.6), ("barrow dead", 12, 14.2), ("barrow dead", 15, 14.2), ("grave-eater", 10.7, 13.8),
               ("grave-eater", 16.4, 13.8)),
    },
    hello="You pull the ivy aside, and slip in by the old gate.",
    tunnels="Dry, narrow and very old. Your footsteps sound as if somebody else were making them.")
UPPER_SHRINE.stairs[UPPER_STAIRS] = (CRYPTS.name, FOOT_STAIRS, 2, "down")
CRYPTS.stairs[FOOT_STAIRS] = (UPPER_SHRINE.name, UPPER_STAIRS, 1, "up")
