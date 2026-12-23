import art
import world

class TownScreen:
    def __init__(self, app):
        self.app = app

    def draw(self):
        art.draw_town(self.app.canvas)
        self.app.draw_frame()
        
        # Side panel buttons
        self.app.button(624, 100, 320, 30, "1 Inn", self.go_inn)
        self.app.button(624, 140, 320, 30, "2 Shop", self.go_shop)
        self.app.button(624, 180, 320, 30, "3 Heroes", self.go_heroes)
        
        # Places
        y_place = 220
        for i, (key, data) in enumerate(world.PLACES.items()):
            # Check if place is available
            needed = data.get('needs', [])
            available = True
            msg = data['name']
            for n in needed:
                if n not in self.app.party.pieces:
                    available = False
                    msg += f" (Needs {n})"
                    break
            
            btn_y = y_place + i * 35
            if available:
                self.app.button(624, btn_y, 320, 30, msg, lambda k=key: self.go_place(k))
            else:
                # Draw a non-clickable button/text
                self.app.canvas.create_rectangle(624, btn_y, 944, btn_y+30, fill="#333", outline="#555")
                self.app.canvas.create_text(784, btn_y+15, text=msg, fill="#888", font=art.FONT_S)

        self.app.button(624, 580, 320, 30, "Save Game", self.save)

    def go_inn(self):
        from town import InnScreen # We'll implement this in stage 2
        # For now, just a placeholder
        self.app.say("The inn is closed (Stage 2).")

    def go_shop(self):
        from town import ShopScreen
        self.app.show(ShopScreen(self.app))

    def go_heroes(self):
        from town import HeroScreen
        self.app.show(HeroScreen(self.app, self))

    def go_place(self, key):
        from explore import ExploreScreen
        self.app.show(ExploreScreen(self.app, key))

    def save(self):
        import heroes
        heroes.save_game(self.app.party)
        self.app.say("Game saved.")

    def key(self, keysym):
        if keysym == '1': self.go_inn()
        if keysym == '2': self.go_shop()
        if keysym == '3': self.go_heroes()
        if keysym == '4': self.go_place('tannery')
        if keysym == '5': self.go_place('forest')
        if keysym == '6': self.go_place('observatory')

    def click(self, x, y):
        pass

# Placeholder classes for Stage 2
class InnScreen:
    def __init__(self, app): self.app = app
    def draw(self): self.app.draw_frame()
    def key(self, k): pass
    def click(self, x, y): pass

class ShopScreen:
    def __init__(self, app): self.app = app
    def draw(self): self.app.draw_frame()
    def key(self, k): pass
    def click(self, x, y): pass

class HeroScreen:
    def __init__(self, app, back): 
        self.app = app
        self.back = back
    def draw(self): self.app.draw_frame()
    def key(self, k): pass
    def click(self, x, y): pass
