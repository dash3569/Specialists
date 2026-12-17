"""Every lair that is built, in the order they are offered at the gate: (the level, what is said about it)."""
import rolled_cave
from coiled_dark import COILED_DARK
from grenn_caves import GRENN_CAVES
from mire_mound import MIRE_MOUND
from shrine import CRYPTS, DROWNED_LEVEL, UPPER_SHRINE
from tusk_hall import TUSK_HALL
from warrens import WARRENS

LAIRS = (
    (WARRENS, "Low tunnels at the foot of the gorge, full of rat-folk. The easiest of the caves."),
    (GRENN_CAVES, "Higher up: grey raiders with bows, behind a guarded ledge. For a party of the second level."),
    (TUSK_HALL, "A hall as high as a church. Big, slow brutes and their boar. For a party of the third level."),
    (COILED_DARK, "A winding tunnel where something blind is listening. Tread softly. For a party of the fourth level."),
    (UPPER_SHRINE, "The cult's own halls, at the very top, and what lies under them. Go in and out; nobody does it in one day. For the fifth level."),
)

# not offered in the gorge from the start: the mound is in the marsh, the rest is under the shrine
OTHERS = (MIRE_MOUND, CRYPTS, DROWNED_LEVEL)


def level_called(name, game=None):
    """A level by its name, or None. For saved games and for stairs. game: its rolled cave counts too."""
    rolled = rolled_cave.levels(game.rolled) if game and game.rolled else ()
    return next((level for level in (*(level for level, _ in LAIRS), *OTHERS, *rolled) if level.name == name), None)
