"""The title screen, and rolling your own four heroes."""
import art
import heroes
import world


def begin(app, party):
    """Start playing with this party, in the town."""
    from town import TownScreen
    app.sounds.stop_music()
    app.party = party
    app.messages.clear()
    app.show(TownScreen(app))


class TitleScreen:
    def __init__(self, app):
        self.app = app
        self.saved = heroes.load_game()
        self.warned = False              # a new game replaces the saved one: ask first
        app.sounds.start_music("music")

    def draw(self):
        art.draw_title(self.app.canvas)
        self.app.button(330, 420, 300, 40, "1  Start with the ready-made party", self.start_ready)
        self.app.button(330, 470, 300, 40, "2  Roll your own heroes", self.start_roll)
        self.app.button(330, 520, 300, 40, "3  Go on with the saved game", self.start_saved, on=self.saved is not None)
        if self.warned:
            self.app.canvas.create_text(480, 400, text="This replaces your saved game! Choose it again to go on.", fill=art.TEXT, font=art.FONT_B)

    def sure(self):
        """False the first time, when there is a saved game that would be lost."""
        if self.saved and not self.warned:
            self.warned = True
            return False
        return True

    def start_ready(self):
        if not self.sure():
            return
        self.new_game([heroes.Hero(d["name"], d["job"], dict(d["stats"])) for d in world.READY_PARTY])

    def new_game(self, four):
        begin(self.app, heroes.Party(four))
        for line in world.INTRO:
            self.app.say(line)

    def start_roll(self):
        if not self.sure():
            return
        self.app.show(MakePartyScreen(self.app, self.new_game))

    def start_saved(self):
        if self.saved:
            begin(self.app, self.saved)
            self.app.say("Back in Kestrel Hollow.")

    def key(self, keysym):
        action = {"1": self.start_ready, "2": self.start_roll, "3": self.start_saved}.get(keysym)
        if action:
            action()

    def click(self, x, y):
        pass


class MakePartyScreen:
    def __init__(self, app, done):
        self.app = app
        self.done = done                # called with the four heroes
        self.made = []
        self.next_hero()

    def next_hero(self):
        self.job = None
        self.stats = heroes.new_stats()
        self.name = ""

    @property
    def typing(self):
        return self.job is not None     # M is then a letter, not the sound switch

    def draw(self):
        c = self.app.canvas
        art.draw_background(c)
        art.draw_panel(c, *art.VIEW)
        art.draw_panel(c, *art.SIDE)
        art.draw_panel(c, *art.LOG)
        c.create_text(304, 44, text=f"Hero {len(self.made) + 1} of 4", fill=art.GOLD, font=art.FONT_H)
        if self.job is None:
            c.create_text(304, 76, text="Pick a class", fill=art.TEXT, font=art.FONT)
            for i, (job, data) in enumerate(world.CLASSES.items()):
                self.app.button(154, 100 + i * 72, 300, 34, f"{i + 1}  {job}", lambda j=job: self.pick(j))
                c.create_text(304, 146 + i * 72, text=data["text"], fill=art.DIM, font=art.FONT_S)
            hint = "Press 1 to 4 or click. Escape goes back to the title."
        else:
            preview = heroes.Hero("", self.job, self.stats)
            c.create_text(60, 90, text=self.job, anchor="w", fill=art.TEXT, font=art.FONT_B)
            for i, (stat, value) in enumerate(self.stats.items()):
                c.create_text(60, 122 + i * 26, text=stat, anchor="w", fill=art.TEXT, font=art.FONT)
                c.create_text(210, 122 + i * 26, text=f"{value}  ({preview.bonus(stat):+d})", anchor="e", fill=art.GOLD, font=art.FONT_B)
            c.create_text(60, 238, text=f"Health {preview.hp_max()}   Attack {preview.attack():+d}   Guard {preview.guard()}",
                          anchor="w", fill=art.DIM, font=art.FONT)
            art.draw_figure(c, self.job, 470, 250, 160)
            c.create_text(60, 284, text="Name:", anchor="w", fill=art.TEXT, font=art.FONT)
            usual = world.READY_PARTY[len(self.made)]["name"]
            c.create_text(120, 284, text=self.name + "_" if self.name else f"_   (empty: {usual})", anchor="w",
                          fill=art.GOLD if self.name else art.DIM, font=art.FONT_B)
            self.app.button(60, 320, 150, 40, "Roll again", self.roll_again)
            self.app.button(224, 320, 150, 40, "Keep this hero", self.keep)
            self.app.button(388, 320, 150, 40, "Another class", self.other_class)
            hint = "Type a name. Enter keeps the hero, Tab rolls again, Escape picks another class."
        c.create_text(30, 556, text=hint, anchor="w", fill=art.TEXT, font=art.FONT)
        c.create_text(776, 44, text="Your party", fill=art.GOLD, font=art.FONT_B)
        for i, hero in enumerate(self.made):
            art.draw_figure(c, hero.job, 660, 140 + i * 84, 72)
            c.create_text(710, 96 + i * 84, text=hero.name, anchor="w", fill=art.TEXT, font=art.FONT_B)
            c.create_text(710, 116 + i * 84, text=hero.job, anchor="w", fill=art.DIM, font=art.FONT_S)

    def pick(self, job):
        self.job = job

    def other_class(self):
        self.job = None

    def roll_again(self):
        self.stats = heroes.new_stats()

    def keep(self):
        name = self.name.strip() or world.READY_PARTY[len(self.made)]["name"]
        self.made.append(heroes.Hero(name, self.job, self.stats))
        if len(self.made) == 4:
            self.done(self.made)
        else:
            self.next_hero()

    def key(self, keysym):
        if self.job is None:
            if keysym in ("1", "2", "3", "4"):
                self.pick(list(world.CLASSES)[int(keysym) - 1])
            elif keysym == "Escape":
                self.app.show(TitleScreen(self.app))
        elif keysym == "BackSpace":
            self.name = self.name[:-1]
        elif keysym == "Return":
            self.keep()
        elif keysym == "Tab":
            self.roll_again()
        elif keysym == "Escape":
            self.other_class()
        elif len(self.name) < 12:
            if len(keysym) == 1 and keysym.isalpha():
                self.name += keysym
            elif keysym == "space" and self.name:
                self.name += " "

    def click(self, x, y):
        pass
