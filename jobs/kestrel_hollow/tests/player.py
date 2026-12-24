"""An automatic player that plays the whole game through its own screens.
    python3 tests/player.py watch [FOLDER]   in the real window; saves pictures in FOLDER
    python3 tests/player.py many N SEED      N games without a window, to judge the difficulty
Saves go to a temporary folder, never the player's own."""
import os
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS

os.environ["HOME"] = tempfile.mkdtemp()
sys.dont_write_bytecode = True
JOB = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(JOB / "game"), str(JOB.parent.parent / "tools")]
import art
import heroes
import world
from battle import distance
from battle_screen import BattleScreen
from explore import EndingScreen, ExploreScreen
from town import TownScreen

WEAPON_WORTH = {"Militia axe": 4.5, "Tower hammer": 7, "Hooked knife": 3.5, "Twin sickles": 6, "Striker mallet": 3.5,
                "Bronze striker": 5.5, "Lamp pole": 2.5, "Coil thrower": 4.5}


class FakeApp:
    """Stands in for the window."""

    def __init__(self):
        self.party, self.screen, self.queue, self.heard, self.messages = None, None, [], Counter(), []
        self.sounds = NS(play=lambda n: self.heard.update([n]), start_music=lambda n: None, stop_music=lambda: None)
        self.root = NS(after=lambda ms, f: self.queue.append(f) or 1, after_cancel=lambda t: self.queue.clear())

    def show(self, screen):
        self.screen = screen

    def say(self, text):
        self.messages.append(text)

    def wait(self):
        if self.queue:
            self.queue.pop(0)()


class Player:
    def __init__(self, app, wait, snap=lambda name: None):
        self.app, self.wait, self.snap = app, wait, snap
        self.stats, self.steps = Counter(), 0

    def key(self, k):
        if hasattr(self.app, "_key_pressed"):
            self.app._key_pressed(NS(keysym=k))
            self.wait()
        else:
            self.app.screen.key(k)

    def click(self, x, y):
        if hasattr(self.app, "_click_pressed"):
            self.app._click_pressed(NS(x=x, y=y))
            self.wait()
        else:
            self.app.screen.click(x, y)

    # ---------- battles ----------

    def fight(self):
        s = self.app.screen
        b = s.battle
        self.stats["battles"] += 1
        self.snap("boss_" + s.theme if b.boss else "battle")
        while self.app.screen is s:
            if s.mine:
                self.hero_turn(s, b, b.active)
            else:
                self.wait()

    def spell(self, s, b, f, name, target=None):
        if name not in f.hero.spells() or not b.spell_targets(f, name):
            return False
        s.choose_spell(name)
        if self.app.screen is s and s.spell:
            self.snap(name.replace(" ", "_"))
            s.hit(target if target in s.targets() else s.targets()[0])
        self.stats[name] += 1
        return True

    def hero_turn(self, s, b, f):
        foes, friends = b.standing("monster"), b.standing("hero")
        if not f.acted:
            weak = [h for h in friends if h.hp * 2 < h.hp_max and distance(f, h) <= 5]
            if f.hp * 3 < f.hp_max and "Honey tonic" in self.app.party.bag:
                self.stats["tonic"] += 1
                return self.key("t")
            if weak and self.spell(s, b, f, "Mending Chime", min(weak, key=lambda h: h.hp)):
                return
            if b.boss and self.spell(s, b, f, "Steady Note"):
                return
            if sum(distance(f, o) <= 2 for o in foes) >= 2 and self.spell(s, b, f, "Bright Toll"):
                return
            crowd = [o for o in foes if distance(f, o) <= 6 and sum(distance(o, p) <= 1 for p in foes) >= 2
                     and not any(distance(o, h) <= 1 for h in friends)]
            if crowd and self.spell(s, b, f, "Flare", crowd[0]):
                return
            big = max(foes, key=lambda o: o.hp)
            if b.boss and big.hp > 25 and not big.stunned and distance(f, big) <= 5 and self.spell(s, b, f, "Dazzle", big):
                return
            if (len(foes) > 1 or b.boss) and self.spell(s, b, f, "Spark", min(foes, key=lambda o: o.hp)):
                return
        if b.enemies_in_reach(f):
            return self.key("Return")
        if not f.acted and f.steps:
            before = b.paths(f)

            def gap(q):
                return min(max(abs(q[0] - o.col), abs(q[1] - o.row)) for o in foes)
            near = [q for q in before if gap(q) <= f.reach]
            path = b.path_to(before, min(near, key=lambda q: len(b.path_to(before, q)))) if near else []
            if path:
                col, row = path[:f.steps][-1]
                self.click(art.VIEW[0] + col * 48 + 20, art.VIEW[1] + row * 48 + 20)
                if self.app.screen is not s or b.active is not f or b.enemies_in_reach(f):
                    return
        self.key("space")

    # ---------- town ----------

    def shopping(self):
        self.key("1")
        self.key("2")
        self.snap("shop")
        p = self.app.party
        for hero in p.heroes:
            for kind in ("weapon", "armour"):
                def worth(name):
                    return WEAPON_WORTH[name] if kind == "weapon" else world.ITEMS[name]["guard"]
                better = [n for n in world.SHOP_STOCK if world.ITEMS[n]["kind"] == kind and hero.job in world.ITEMS[n]["jobs"]
                          and world.ITEMS[n]["price"] <= p.gold - 25 and worth(n) > worth(getattr(hero, kind))]
                if better:
                    item = max(better, key=worth)
                    self.key(str(world.SHOP_STOCK.index(item) + 1))
                    p.equip(hero, item)
                    self.stats["gear"] += 1
        while p.bag.count("Honey tonic") < 4 and p.gold >= 30:
            self.key("1")
        self.key("Escape")
        self.key("3")
        self.key("2")
        self.snap("hero")
        self.key("Escape")

    # ---------- exploring ----------

    @property
    def tired(self):
        h = self.app.party.heroes
        return sum(x.hp for x in h) < .6 * sum(x.hp_max() for x in h) or any(x.hp <= 0 for x in h)

    def go(self, s, letters):
        """Walk to the nearest of these letters. Returns "there", "none", "tired" or "gone" (woke up in town, or the end)."""
        while True:
            if isinstance(self.app.screen, BattleScreen):
                self.fight()
                continue
            if self.app.screen is not s:
                return "gone"
            if self.tired and letters != "E":
                return "tired"
            if s.what(s.x, s.y) in letters:
                return "there"
            before, todo, goal = {(s.x, s.y): None}, [(s.x, s.y)], None
            for q in todo:
                if s.what(*q) in letters:
                    goal = q
                    break
                if s.what(*q) in "Xm" and q != (s.x, s.y):
                    continue                     # don't walk through a waiting monster
                for dx, dy in world.DIRS:
                    n = (q[0] + dx, q[1] + dy)
                    if s.what(*n) != "#" and n not in before:
                        before[n] = q
                        todo.append(n)
            if goal is None:
                return "none"
            while before[goal] != (s.x, s.y):
                goal = before[goal]
            face = world.DIRS.index((goal[0] - s.x, goal[1] - s.y))
            while s.facing != face:
                self.key("Right" if (face - s.facing) % 4 < 3 else "Left")
            self.key("Up")
            self.steps += 1
            if self.steps in (4, 40, 90):
                self.snap(f"walk{self.steps}")

    def play(self):
        for number, place in enumerate(world.PLACES):
            while world.PLACES[place]["piece"] not in self.app.party.pieces:
                self.stats["trips " + place] += 1
                if self.stats["trips " + place] > 30:
                    return f"stuck at {place}"
                self.shopping()
                self.key(str(4 + number))
                self.snap(place)
                s = self.app.screen
                if not any(w in "CTm" for row in s.cells() for w in row):
                    end = self.go(s, "X")                 # all is explored and everybody is rested: the master
                else:
                    end = "there"
                    while end == "there":
                        end = self.go(s, "CTm")
                        if end == "there" and s.what(s.x, s.y) == "m":
                            end = "tired"                 # fled back onto it: can't happen, but never loop
                if self.app.screen is s:
                    end = self.go(s, "E")
                    if self.app.screen is s:
                        self.key("l")
                if end == "gone" and world.PLACES[place]["piece"] not in self.app.party.pieces:
                    self.stats["lost " + place] += 1
            self.stats["level after " + place] = self.app.party.heroes[0].level
        self.snap("ending")
        return "finished" if isinstance(self.app.screen, EndingScreen) else "no ending"


def many(count, seed):
    total, ends = Counter(), Counter()
    for g in range(count):
        random.seed(seed * 1000 + g)
        app = FakeApp()
        app.party = heroes.Party([heroes.Hero(d["name"], d["job"], dict(d["stats"])) for d in world.READY_PARTY])
        app.screen = TownScreen(app)
        p = Player(app, app.wait)
        ends[p.play()] += 1
        total.update(p.stats)
        total["steps"] += p.steps
        total["gold at the end"] += app.party.gold
    print(dict(ends))
    print({k: round(v / count, 1) for k, v in sorted(total.items())}, flush=True)


def watch(folder):
    import tkinter as tk
    import traceback

    from PIL import ImageGrab

    import main
    BattleScreen.PAUSE = 20
    random.seed(4)
    root = tk.Tk()
    errors, shots = [], set()

    def failed(*a):
        errors.append(a)
        traceback.print_exception(*a)
    root.report_callback_exception = failed
    app = main.App(root)
    root.geometry("+80+60")
    root.attributes("-topmost", True)
    app.sounds.toggle_mute()

    def wait():
        root.update()
        time.sleep(.01)
        root.update()

    def snap(name):
        if name in shots or not folder:
            return
        shots.add(name)
        app.redraw()
        root.update()
        time.sleep(.35)
        root.update()
        x, y = root.winfo_rootx(), root.winfo_rooty()
        ImageGrab.grab((x, y, x + 960, y + 640), xdisplay=os.environ.get("DISPLAY", ":0")).save(f"{folder}/{name}.png")

    app._key_pressed(NS(keysym="1"))
    p = Player(app, wait, snap)
    print("The game was", p.play(), "| errors:", len(errors), "|", dict(p.stats), "| steps", p.steps)
    saved = heroes.load_game()
    print("saved game has all three pieces:", saved.pieces == ["Tongue", "Yoke", "Rim"])
    p.key("Return")
    print("back at the title:", type(app.screen).__name__)
    root.destroy()


if __name__ == "__main__":
    if sys.argv[1] == "watch":
        watch(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        many(int(sys.argv[2]), int(sys.argv[3]))
