import art
import world
import heroes

class TitleScreen:
    def __init__(self, app):
        self.app = app

    def draw(self):
        art.draw_title(self.app.canvas)
        self.app.button(330, 420, 300, 40, "Start with the ready-made party", self.start_ready)
        self.app.button(330, 480, 300, 40, "Roll your own heroes", self.start_roll)
        
        # Check for loaded game
        loaded = heroes.load_game()
        if loaded:
            self.app.button(330, 540, 300, 40, "Go on with the saved game", lambda: self.start_loaded(loaded))

    def start_ready(self):
        self.app.sounds.start_music("music")
        from town import TownScreen
        party = heroes.Party(world.READY_PARTY)
        for line in world.INTRO:
            self.app.say(line)
        self.app.party = party
        self.app.show(TownScreen(self.app))

    def start_roll(self):
        self.app.sounds.start_music("music")
        from title import MakePartyScreen
        self.app.show(MakePartyScreen(self.app))

    def start_loaded(self, party):
        self.app.sounds.start_music("music")
        self.app.party = party
        for line in world.INTRO:
            self.app.say(line)
        from town import TownScreen
        self.app.show(TownScreen(self.app))

    def key(self, keysym):
        if keysym == '1': self.start_ready()
        if keysym == '2': self.start_roll()
        if keysym == '3':
            loaded = heroes.load_game()
            if loaded: self.start_loaded(loaded)

    def click(self, x, y):
        pass

class MakePartyScreen:
    def __init__(self, app):
        self.app = app
        self.hero_index = 0
        self.current_hero_data = {}
        self.temp_heroes = []
        self.name_buffer = ""
        self.stats_to_roll = []
        self.roll_again = False
        self.setup_next_hero()

    def setup_next_hero(self):
        if self.hero_index >= 4:
            self.app.party = heroes.Party(self.temp_heroes)
            for line in world.INTRO:
                self.app.say(line)
            from town import TownScreen
            self.app.show(TownScreen(self.app))
            return

        self.current_hero_data = {'name': '', 'job': '', 'stats': {}}
        self.name_buffer = ""
        self.roll_again = False
        
        # Pick a job (for simplicity in stage 1, we'll cycle or let them pick)
        # The prompt says: "pick a class (4 buttons with the class text)"
        # We'll start with no job selected.
        self.current_hero_data['job'] = None
        self.stats_to_roll = []
        for s in world.STATS:
            self.stats_to_roll.append(0)

    def roll_stats(self):
        self.roll_again = True
        self.stats_to_roll = []
        for _ in range(len(world.STATS)):
            r = [random.randint(1, 6) for _ in range(4)]
            r.sort()
            self.stats_to_roll.append(sum(r[1:]))

    def draw(self):
        art.draw_background(self.app.canvas)
        art.draw_panel(self.app.canvas, *art.VIEW)
        art.draw_panel(self.app.canvas, *art.SIDE)
        art.draw_panel(self.app.canvas, *art.LOG)

        if self.current_hero_data['job'] is None:
            self.app.canvas.create_text(480, 100, text="Pick a Class", fill=art.GOLD, font=art.FONT_B)
            idx = 0
            for job in world.CLASSES:
                self.app.button(330, 150 + idx * 50, 300, 40, job, lambda j=job: self.select_job(j))
                idx += 1
        else:
            # Show stats
            self.app.canvas.create_text(480, 50, text=f"Hero {self.hero_index + 1}/4", fill=art.GOLD, font=art.FONT_B)
            
            # Class buttons (if we need to change)
            # Actually, once job is picked, we show stats.
            y_off = 100
            for i, s in enumerate(world.STATS):
                val = self.stats_to_roll[i] if self.roll_again else "?"
                self.app.canvas.create_text(350, y_off + i * 30, text=f"{s}:", fill=art.TEXT, font=art.FONT)
                self.app.canvas.create_text(500, y_off + i * 30, text=str(val), fill=art.TEXT, font=art.FONT)
            
            self.app.button(330, 250, 140, 40, "Roll again", self.roll_stats)
            
            # Name entry
            self.app.canvas.create_text(480, 320, text="Name:", fill=art.TEXT, font=art.FONT)
            self.app.canvas.create_text(480, 350, text=self.name_buffer if self.name_buffer else "...", fill=art.GOLD, font=art.FONT)
            
            self.app.button(330, 400, 140, 40, "Keep hero", self.keep_hero)

    def select_job(self, job):
        self.current_hero_data['job'] = job
        self.roll_stats()

    def keep_hero(self):
        name = self.name_buffer
        if not name:
            # If empty, use ready-made name if available, else "Hero"
            name = world.READY_PARTY[self.hero_index]['name']
        
        # Create the hero object
        h = heroes.Hero(name, self.current_hero_data['job'], 
                        dict(zip(world.STATS, self.stats_to_roll)))
        self.temp_heroes.append(h)
        self.hero_index += 1
        self.setup_next_hero()

    def key(self, keysym):
        if keysym == 'BackSpace':
            self.name_buffer = self.name_buffer[:-1]
        elif len(keysym) == 1 and keysym.isalpha():
            if len(self.name_buffer) < 12:
                self.name_buffer += keysym.capitalize()
        elif keysym == '1' and self.current_hero_data['job'] is None:
            # Just a shortcut for the first job? No, let's not overcomplicate.
            pass

    def click(self, x, y):
        pass

import random # needed for roll_stats
