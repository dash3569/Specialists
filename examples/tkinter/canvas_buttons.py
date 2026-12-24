# Example: Buttons drawn on the canvas (title screen, menus) that light up under the mouse and react to clicks
# Use when: button, buttons, menu, title screen, start button, click, mouse, hover, options, invisible button, nothing happens when clicked, screen, choose
import tkinter as tk

W, H = 640, 480


class Menu:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W, height=H, bg="#101820", highlightthickness=0)
        self.canvas.pack()
        self.buttons = []                     # each: {"box": (x1, y1, x2, y2), "text", "action"}
        self.hover = None
        self.status = "Choose something"
        self.canvas.bind("<Motion>", self.on_move)
        self.canvas.bind("<Button-1>", self.on_click)
        self.show_title()

    def add_button(self, x, y, text, action, w=220, h=48):
        """Register AND draw: a button that is only stored is invisible."""
        self.buttons.append({"box": (x - w // 2, y - h // 2, x + w // 2, y + h // 2), "text": text, "action": action})

    def show_title(self):
        self.buttons = []
        self.add_button(W // 2, 220, "START", lambda: self.set_status("Starting the game..."))
        self.add_button(W // 2, 290, "HOW TO PLAY", lambda: self.set_status("Arrows move, space fires"))
        self.add_button(W // 2, 360, "QUIT", self.root.destroy)
        self.draw()

    def set_status(self, text):
        self.status = text
        self.draw()

    def button_at(self, x, y):
        for b in self.buttons:
            x1, y1, x2, y2 = b["box"]
            if x1 <= x <= x2 and y1 <= y <= y2:
                return b
        return None

    def on_move(self, event):
        b = self.button_at(event.x, event.y)
        if b is not self.hover:
            self.hover = b
            self.draw()

    def on_click(self, event):
        b = self.button_at(event.x, event.y)
        if b:
            b["action"]()

    def draw(self):
        c = self.canvas
        c.delete("all")                       # a menu changes rarely, so redrawing it all is fine
        c.create_text(W // 2, 110, text="MY GAME", fill="#ffd23f", font=("Arial", 40, "bold"))
        for b in self.buttons:
            lit = b is self.hover
            c.create_rectangle(*b["box"], fill="#3a86ff" if lit else "#1d3557", outline="white", width=2)
            x1, y1, x2, y2 = b["box"]
            c.create_text((x1 + x2) // 2, (y1 + y2) // 2, text=b["text"], fill="white", font=("Arial", 16, "bold"))
        c.create_text(W // 2, 440, text=self.status, fill="#aaaaaa", font=("Arial", 13))


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Canvas buttons")
    Menu(root)
    root.mainloop()
