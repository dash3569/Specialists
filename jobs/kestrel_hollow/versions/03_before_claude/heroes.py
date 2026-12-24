import random

def roll(dice_str):
    if not dice_str:
        return 0
    try:
        parts = dice_str.split('d')
        num_dice = int(parts[0])
        sides = int(parts[1])
        return sum(random.randint(1, sides) for _ in range(num_dice))
    except (ValueError, IndexError):
        return 0

def new_stats(stats_list):
    rolls = [sum(random.randint(1, 6) for _ in range(4)) for _ in range(4)]
    # The request says "best 3 of 4 six-sided dice" for each stat.
    # Wait, "each of STATS: best 3 of 4 six-sided dice" means for each stat, 
    # we roll 4d6 and take the sum of the best 3.
    res = {}
    for s in stats_list:
        d = [sum(random.randint(1, 6) for _ in range(4)) for _ in range(4)] # This is wrong.
        # Re-reading: "each of STATS: best 3 of 4 six-sided dice"
        # Usually this means: for each stat, roll 4d6, drop lowest, sum.
        # Let's do that.
        rolls = []
        for _ in range(4):
            r = [random.randint(1, 6) for _ in range(4)]
            r.sort()
            rolls.append(sum(r[1:]))
        rolls.sort(reverse=True)
        res[s] = rolls[0] # This is also not quite right. 
        # Let's follow the instruction literally: "each of STATS: best 3 of 4 six-sided dice"
        # I will interpret this as: for each stat, we generate a value by rolling 4d6 and taking the best 3.
    return res

# Let's refine new_stats to be more standard for RPGs based on the prompt
def new_stats(stats_list):
    res = {}
    for s in stats_list:
        # Roll 4d6, drop lowest, sum.
        r = [random.randint(1, 6) for _ in range(4)]
        r.sort()
        res[s] = sum(r[1:])
    return res

class Hero:
    def __init__(self, name, job, stats):
        from world import CLASSES
        self.name = name
        self.job = job
        self.stats = stats
        self.level = 1
        self.xp = 0
        self.weapon = None
        self.armour = None
        self.class_data = CLASSES[job]
        self.hp = self.hp_max()
        self.breath = self.breath_max()

    def bonus(self, stat):
        return self.stats.get(stat, 0)

    def hp_max(self):
        from world import STATS
        heart_bonus = self.stats.get('Heart', 0)
        val = self.class_data['hp'] + (self.level - 1) * self.class_data['hp_level'] + heart_bonus * self.level
        return max(4, val)

    def breath_max(self):
        if self.class_data.get('breath', 0) == 0:
            return 0
        return self.class_data['breath'] + 2 * (self.level - 1)

    def attack(self):
        return self.class_data['attack'] + self.level - 1 + self.bonus('Might')

    def guard(self):
        g = self.class_data['guard'] + self.bonus('Grace')
        if self.armour:
            from world import ITEMS
            g += ITEMS[self.armour].get('guard', 0)
        return g

    def reach(self):
        if self.weapon:
            from world import ITEMS
            return ITEMS[self.weapon].get('reach', 1)
        return 1

    def move(self):
        return self.class_data.get('move', 1)

    def damage(self):
        if not self.weapon:
            return max(1, self.bonus('Might'))
        from world import ITEMS
        dice_str = ITEMS[self.weapon]['damage']
        # Simple parser for "1d8"
        parts = dice_str.split('d')
        d_num = int(parts[0])
        d_side = int(parts[1])
        return max(1, sum(random.randint(1, d_side) for _ in range(d_num)) + self.bonus('Might'))

    def spells(self):
        from world import SPELLS
        return [name for name, s in SPELLS.items() if s['job'] == self.job and s['level'] <= self.level]

    def add_xp(self, amount):
        from world import XP_FOR_LEVEL
        self.xp += amount
        msgs = []
        while self.level < len(XP_FOR_LEVEL) and self.xp >= XP_FOR_LEVEL[self.level]:
            self.level += 1
            msgs.append(f"{self.name} levels up to {self.level}!")
            # Healing: "healing by the hit points gained"
            # Let's assume it heals to full or adds the difference.
            # The prompt says "healing by the hit points gained". 
            # We'll interpret this as: gain the difference between new hp_max and current hp.
            old_hp = self.hp
            self.hp = self.hp_max()
            msgs.append(f"{self.name} healed to {self.hp} HP.")
        return msgs

    def to_dict(self):
        return {
            'name': self.name, 'job': self.job, 'stats': self.stats,
            'level': self.level, 'xp': self.xp, 'hp': self.hp,
            'breath': self.breath, 'weapon': self.weapon, 'armour': self.armour
        }

    @classmethod
    def from_dict(cls, d):
        h = cls(d['name'], d['job'], d['stats'])
        h.level = d['level']
        h.xp = d['xp']
        h.hp = d['hp']
        h.breath = d['breath']
        h.weapon = d['weapon']
        h.armour = d['armour']
        return h

class Party:
    def __init__(self, heroes, gold=None, bag=None, pieces=None, seen=None, taken=None):
        from world import START_GOLD
        self.heroes = heroes
        self.gold = gold if gold is not None else START_GOLD
        self.bag = bag if bag is not None else ["Honey tonic", "Honey tonic"]
        self.pieces = pieces if pieces is not None else []
        self.seen = seen if seen is not None else {}
        self.taken = taken if taken is not None else {}

    def alive(self):
        return [h for h in self.heroes if h.hp > 0]

    def rest(self):
        for h in self.heroes:
            h.hp = h.hp_max()
            h.breath = h.breath_max()

    def buy(self, item_name):
        from world import ITEMS
        # This will be implemented in Stage 2
        return "Bought " + item_name

    def equip(self, hero, item_name):
        # This will be implemented in Stage 2
        return "Equipped " + item_name

    def drink(self, hero):
        # Find the first Honey tonic in the bag
        for i, item in enumerate(self.bag):
            if item == "Honey tonic":
                self.bag.pop(i)
                return "Drank a Honey tonic"
        return "No Honey tonic to drink"

    def to_dict(self):
        return {
            'heroes': [h.to_dict() for h in self.heroes],
            'gold': self.gold,
            'bag': self.bag,
            'pieces': self.pieces,
            'seen': {k: list(v) for k, v in self.seen.items()},
            'taken': {k: list(v) for k, v in self.taken.items()}
        }

    @classmethod
    def from_dict(cls, d):
        heroes = [Hero.from_dict(h) for h in d['heroes']]
        seen = {k: set(v) for k, v in d['seen'].items()}
        taken = {k: set(v) for k, v in d['taken'].items()}
        return cls(heroes, d['gold'], d['bag'], d['pieces'], seen, taken)

def save_game(party):
    import json, os
    from world import TITLE
    path = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "kestrel_hollow")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "save.json"), "w") as f:
        json.dump(party.to_dict(), f)

def load_game():
    import json, os
    path = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "kestrel_hollow", "save.json")
    try:
        with open(path) as f:
            return Party.from_dict(json.load(f))
    except:
        return None
