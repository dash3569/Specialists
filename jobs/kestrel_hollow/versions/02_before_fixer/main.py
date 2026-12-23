import tkinter as tk
from soundkit import Sounds
import art
import world

SOUNDS = {
    "step": [("volume", 0.15), ("noise", 0.05, "low")],
    "bump": [("volume", 0.3), ("tone", 90, 0.08, "triangle")],
    "door": [("volume", 0.3), ("sweep", 140, 90, 0.18, "saw")],
    "chest": [("volume", 0.4), ("notes", "G4 B4 D5 G5", 0.07, "triangle")],
    "hit": [("volume", 0.4), ("noise", 0.08, "mid"), ("tone", 120, 0.05)],
    "miss": [("volume", 0.2), ("noise", 0.08, "high")],
    "spell": [("volume", 0.35), ("sweep", 400, 1200, 0.25, "sine")],
    "heal": [("volume", 0.35), ("notes", "E5 G5 B5", 0.1, "sine")],
    "fall": [("volume", 0.4), ("sweep", 300, 60, 0.35, "triangle")],
    "win": [("volume", 0.4), ("notes", "D4 G4 B4 D5 - D5", 0.11, "triangle")],
    "level": [("volume", 0.4), ("notes", "C5 F5 A5 C6", 0.1)],
    "bell": [("volume", 0.6), ("chord", [196, 392, 523, 659], 1.4, "sine")],
    "music": [("volume", 0.3), ("notes", "A3 E4 G4 E4 D4 F4 A4 - G3 D4 F4 D4 E4 G3 A3 -", 0.32, "triangle")],
}

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(world.TITLE)
        self.root.geometry("960x640")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=960, height=640, bg="black", highlightthickness=0)
        self.canvas.pack()
        self.sounds = Sounds(self.root, SOUNDS)
        self.party = None
        self.buttons = []
        self.messages = []
        self.muted = False
        self.screen = None
        
        self.root.bind("<KeyPress>", self._key_pressed)
        self.root.bind("<Button-1>", self._click_pressed)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        from title import TitleScreen
        self.show(TitleScreen(self))

    def show(self, screen):
        self.screen = screen
        self.redraw()

    def say(self, text):
        self.messages.append(text)
        if len(self.messages) > 4:
            self.messages.pop(0)
        self.redraw()

    def button(self, x, y, w, h, label, command, on=True):
        self.buttons.append({'x': x, 'y': y, 'w': w, 'h': h, 'label': label, 'command': command, 'on': on})

    def _key_pressed(self, event):
        if event.keysym == 'm':
            self.sounds.toggle_mute()
            self.muted = self.sounds.is_muted()
        if self.screen:
            self.screen.key(event.keysym)
        self.redraw()

    def _click_pressed(self, event):
        x, y = event.x, event.y
        for b in self.buttons:
            if b['on'] and b['x'] <= x <= b['x'] + b['w'] and b['y'] <= y <= b['y'] + b['h']:
                b['command']()
                break
        else:
            if self.screen:
                self.screen.click(x, y)
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        self.buttons = []
        if self.screen:
            self.screen.draw()

    def draw_frame(self):
        art.draw_background(self.canvas)
        art.draw_panel(self.canvas, *art.VIEW)
        art.draw_panel(self.canvas, *art.SIDE)
        art.draw_panel(self.canvas, *art.LOG)
        
        # Hero cards
        for i, hero in enumerate(self.party.heroes):
            y_pos = art.CARDS_Y + i * 60
            art.draw_card(self.canvas, i, hero.name, hero.job, hero.level, 
                          hero.hp, hero.hp_max(), hero.breath, hero.breath_max(), 
                          hero.hp > 0, "hero_card")

        # Message box
        for i, msg in enumerate(self.messages):
            color = art.TEXT if i == len(self.messages) - 1 else art.DIM
            self.canvas.create_text(30, 556 + i * 20, text=msg, fill=color, anchor="w", font=art.FONT)

    def on_close(self):
        if self.party:
            import heroes
            heroes.save_game(self.party)
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
