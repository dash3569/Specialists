"""Every lair that is built, in the order they are offered at the gate: (the level, what is said about it)."""
from grenn_caves import GRENN_CAVES
from tusk_hall import TUSK_HALL
from warrens import WARRENS

LAIRS = (
    (WARRENS, "Low tunnels at the foot of the gorge, full of rat-folk. The easiest of the caves."),
    (GRENN_CAVES, "Higher up: grey raiders with bows, behind a guarded ledge. For a party of the second level."),
    (TUSK_HALL, "A hall as high as a church. Big, slow brutes and their boar. For a party of the third level."),
)
