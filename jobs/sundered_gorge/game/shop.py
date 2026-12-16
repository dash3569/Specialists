"""Buying, selling and paid healing (no tkinter). The four share one purse: whoever buys pays first, the others chip in."""
import items
import rules_tables as rules
from fight import Hero

MOST_GEAR = 9                    # pieces of armour and weapons one hero can carry


def price(name):
    """What something costs new, in gold."""
    if name in rules.ARMOUR or name in rules.SHIELDS:
        return rules.ARMOUR[name][1] if name in rules.ARMOUR else rules.SHIELDS[name][1]
    if name in rules.MISSILE_WEAPONS:
        return rules.MISSILE_WEAPONS[name][4]
    return rules.WEAPONS[name][2] if name in rules.WEAPONS else rules.STORE[name]


def purse(heroes):
    return round(sum(hero["gold"] for hero in heroes), 2)


def pay(heroes, cost, first):
    """Take the gold, from first and then the others. False if there isn't enough."""
    if purse(heroes) < cost:
        return False
    for hero in [first] + [one for one in heroes if one is not first]:
        part = min(hero["gold"], cost)
        hero["gold"], cost = round(hero["gold"] - part, 2), round(cost - part, 2)
    return True


def goods(hero, kind):
    """Names of what the smith has that this hero can use. kind: "armour", "weapons" or "missiles"."""
    if kind == "armour":
        return [name for name in [*rules.ARMOUR, *rules.SHIELDS] if hero.may_wear(name)]
    return [name for name in (rules.WEAPONS if kind == "weapons" else rules.MISSILE_WEAPONS)
            if hero.may_wield(name) and name != "dart"]         # darts are thrown: see MISSILE_WEAPONS


def buy(heroes, hero, name):
    """Returns (True or False, what is said about it). Better armour is put on at once."""
    gear = name not in rules.STORE
    short = items.first_name(hero)
    if gear and len(hero["armour"]) + len(hero["weapons"]) >= MOST_GEAR:
        return False, f"{short} can't carry any more. Sell something first."
    if not pay(heroes, price(name), hero):
        return False, "There isn't enough gold for that."
    if not gear:
        hero.give_item(name)
        return True, f"{short} packs the {name}."
    if name in rules.ARMOUR or name in rules.SHIELDS:
        before = hero.armour_class()
        worn = [thing for thing in hero["armour"] if thing["worn"]]
        hero.give_armour(name, worn=True)
        after = hero.armour_class()
        if after < before:
            return True, f"{short} puts on the {name}. Armour class is now {after} (it was {before})."
        for thing in hero["armour"]:                            # what was worn is as good: keep it on
            thing["worn"] = any(thing is one for one in worn)
        return True, f"{short} packs the {name}. What is worn now is at least as good."
    hero.give_weapon(name, in_hand=not hero.weapon_in_hand())
    return True, f"{short} packs the {name.replace(' (thrown)', '')}. Take it in hand on the character sheet."


def worth(thing):
    """What the smith gives for armour or a weapon. None: he doesn't buy magic, or it is worth nothing."""
    value = round(price(thing["name"]) * rules.SELL_PART, 2)
    return None if thing["magic"] or value < .01 else value


def sell(hero, thing):
    value = worth(thing)
    if value is None:
        return False, "The smith shakes his head: he won't buy that."
    for pile in (hero["armour"], hero["weapons"]):
        for i, one in enumerate(pile):
            if one is thing:
                del pile[i]
                hero["gold"] = round(hero["gold"] + value, 2)
                return True, f"Sold the {thing['name'].replace(' (thrown)', '')} for {value:g} gold."
    return False, "It is gone already."


def healing_cost(hero):
    """For making this hero well, or None if they don't need it (or are dead)."""
    missing = hero["max_hit_points"] - hero["hit_points"]
    return missing * rules.HEALING_COST_PER_POINT if missing and hero["condition"] == "alive" else None


def heal(heroes, hero):
    cost = healing_cost(hero)
    if cost is None:
        return False, "There is nothing to heal."
    if not pay(heroes, cost, hero):
        return False, "There isn't enough gold for that. A bed at the inn is free."
    Hero(hero).heal(hero["max_hit_points"] - hero["hit_points"])
    return True, f"{items.first_name(hero)} is well again."
