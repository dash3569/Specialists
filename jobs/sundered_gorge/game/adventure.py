"""The state of one game: the party, the day, what has been heard (no tkinter). Saving will write this down."""
import random

# What people say at the Crooked Lamp: (is it true?, the words). The player is never told which are lies.
RUMOURS = (
    (True, "The rat-folk by the mouth of the gorge are cowards. Hit them hard and they run."),
    (True, "The Grenn hate the Gnawers. They might even pay to see them gone."),
    (True, "Something blind hunts in the twisting caves. Keep quiet, and it may pass you by."),
    (True, "The frog-people in the marsh don't want a fight. Bring something to trade."),
    (True, "The Tusks and the Grenn are one good insult away from a war."),
    (True, "A pilgrim lies buried in the Weeping Wood, with something precious."),
    (True, "The rat-folk's chief sits on a heap of junk. But there is a real gem in it."),
    (True, "When the Grenn are raided they send runners for help. Stop the runners."),
    (True, "Those acolytes at the top of the gorge don't leave their dead lying down."),
    (False, "Rat-folk are blind in the dark. Put out your torch and walk right past them."),
    (False, "The frog-people eat travellers. Strike first, that's my advice."),
    (False, "The cave-wyrm is dead. I saw the bones myself."),
    (False, "Nobody camps at the Blackwater ford these days. It's quite safe."),
    (False, "That crack in the gorge wall opens at the full moon."),
    (False, "Whatever else is wrong, you can trust everybody inside these walls."),
)


class Adventure:
    def __init__(self, heroes):
        self.heroes = heroes
        self.day = 1
        self.heard = []              # numbers of the rumours heard so far, in order
        self.heard_on = 0            # the day of the last one

    def rumour(self):
        """One rumour a day. Asking again the same day gives the same one. New ones come first."""
        if self.heard_on != self.day:
            fresh = [i for i in range(len(RUMOURS)) if i not in self.heard]
            self.heard.append(random.choice(fresh or [i for i in range(len(RUMOURS)) if i != self.heard[-1]]))
            self.heard_on = self.day
        return RUMOURS[self.heard[-1]][1]
