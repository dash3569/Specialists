"""The game's window: scaling, drawing helpers, and passing keys and clicks to the screen being shown.

A screen is an object with:
    draw(window)          draw everything, using the helpers below and the layout size in theme.py
    key(window, name)     a key was pressed: "up", "return", "escape", "a"...
    tick(window)          optional: called about 8 times a second, for things that move
    wheel(window, steps)  optional: mouse wheel, -1 up or 1 down
    loop                  optional: the name of a sound that repeats while this screen is showing
    typed(window, letter) optional: while screen.typing is True, letters go here and not to key()
Anything clickable is made with button() or click_area().
"""
import time
import tkinter as tk
import tkinter.font as tkfont

import theme
from sounds import make_sounds

TICK = 120                    # milliseconds


class Window:
    def __init__(self, first_screen):
        self.root = tk.Tk()
        self.root.title(theme.TITLE)
        self.root.configure(bg=theme.BACK)
        self.root.geometry(f"{theme.WIDTH}x{theme.HEIGHT}")
        self.root.minsize(theme.WIDTH // 2, theme.HEIGHT // 2)
        self.canvas = tk.Canvas(self.root, bg=theme.BACK, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.zoom, self.left, self.top = 1.0, 0, 0
        self.size = None
        self.full_screen = False
        self.waiting = None
        self.areas = []              # what can be clicked: (x0, y0, x1, y1, action, when_pointed_at)
        self.images = {}             # name -> (zoom it was made for, Tk picture)
        self.moving = {}             # name -> Tk picture, see dots
        self.widths = {}             # (font, words) -> width, see text_width
        self.sounds = make_sounds(self.root)
        self.heard = {}              # sound -> when it was last played
        self.screen = first_screen
        self.canvas.bind("<Configure>", self.resized)
        self.canvas.bind("<Button-1>", self.clicked)
        self.canvas.bind("<Motion>", self.pointed)
        self.canvas.bind("<Button-4>", lambda event: self.wheel(-1))
        self.canvas.bind("<Button-5>", lambda event: self.wheel(1))
        self.canvas.bind("<MouseWheel>", lambda event: self.wheel(-1 if event.delta > 0 else 1))
        self.root.bind("<KeyPress>", self.key)
        self.canvas.focus_set()
        self.maximize()
        self.tick()

    def maximize(self):
        try:
            self.root.attributes("-zoomed", True)        # Linux
        except tk.TclError:
            try:
                self.root.state("zoomed")                # Windows and Mac
            except tk.TclError:
                pass

    def run(self):
        self.root.mainloop()

    def close(self):
        self.root.destroy()

    # ---------- what happens ----------
    def show(self, screen):
        loop = getattr(screen, "loop", None)
        if loop != getattr(self.screen, "loop", None):
            if loop:
                self.sounds.start_music(loop)
            else:
                self.sounds.stop_music()
        self.screen = screen
        self.redraw()

    def play(self, name, gap=0.0):
        """Play a sound from sounds.py. gap: not again within this many seconds, for when a key is held down."""
        now = time.monotonic()
        if now - self.heard.get(name, -100) >= gap:
            self.heard[name] = now
            self.sounds.play(name)

    def resized(self, event):
        if (event.width, event.height) == self.size:
            return
        self.size = (event.width, event.height)
        if self.waiting:
            self.root.after_cancel(self.waiting)
        self.waiting = self.root.after(60, self.fit)     # wait until the size stops changing

    def fit(self):
        self.waiting = None
        width, height = self.size
        self.zoom = theme.zoom_for(width, height)
        self.left = max(0, round((width - theme.WIDTH * self.zoom) / 2))
        self.top = max(0, round((height - theme.HEIGHT * self.zoom) / 2))
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        self.areas = []
        if len(self.images) > 40:        # old portraits: they are made again if they are needed
            self.images.clear()
        self.canvas.configure(cursor="")
        self.screen.draw(self)
        if self.sounds.is_muted():
            self.text(theme.WIDTH - 16, theme.HEIGHT - 7, "Sound off (F10)", 11, theme.WARM, theme.MONO, anchor="e")

    def tick(self):
        if self.size and not self.waiting and hasattr(self.screen, "tick"):
            self.screen.tick(self)
        self.root.after(TICK, self.tick)

    def key(self, event):
        name = event.keysym.lower()
        if name == "f11":
            self.full_screen = not self.full_screen
            self.root.attributes("-fullscreen", self.full_screen)
            return
        if name == "f10":
            self.sounds.toggle_mute()
            self.redraw()
            return
        if getattr(self.screen, "typing", False) and event.char and event.char.isprintable():
            self.screen.typed(self, event.char)
            return
        self.screen.key(self, {"kp_enter": "return", "prior": "pageup", "next": "pagedown"}.get(name, name))

    def wheel(self, steps):
        if hasattr(self.screen, "wheel"):
            self.screen.wheel(self, steps)

    def area_at(self, event):
        x, y = (event.x - self.left) / self.zoom, (event.y - self.top) / self.zoom
        for area in reversed(self.areas):                # the newest is on top
            if area[0] <= x <= area[2] and area[1] <= y <= area[3]:
                return area
        return None

    def clicked(self, event):
        area = self.area_at(event)
        if area:
            area[4]()

    def pointed(self, event):
        area = self.area_at(event)
        self.canvas.configure(cursor="hand2" if area else "")
        if area and area[5]:
            area[5]()

    # ---------- drawing, in layout units ----------
    def x(self, value):
        return self.left + value * self.zoom

    def y(self, value):
        return self.top + value * self.zoom

    def box(self, x0, y0, x1, y1, fill, tags=()):
        self.canvas.create_rectangle(self.x(x0), self.y(y0), self.x(x1), self.y(y1), fill=fill, outline="", tags=tags)

    def panel(self, x0, y0, x1, y1, fill=theme.PANEL, tags=()):
        """A dark panel with a thin brass edge, like every panel in the mock-ups."""
        for edge, colour in ((0, theme.EDGE_DARK), (2, theme.EDGE), (4, theme.EDGE_DARK), (6, fill)):
            self.box(x0 + edge, y0 + edge, x1 - edge, y1 - edge, colour, tags)

    def font(self, size, family=theme.SERIF, bold=True):
        return (family, -max(6, round(size * self.zoom)), "bold" if bold else "normal")

    def text(self, x, y, words, size=17, colour=theme.TEXT, family=theme.SERIF, bold=True, anchor="nw", width=None,
             tags=()):
        return self.canvas.create_text(self.x(x), self.y(y), text=words, fill=colour, anchor=anchor, tags=tags,
                                       font=self.font(size, family, bold), width=width * self.zoom if width else 0)

    def text_width(self, words, size=17, family=theme.SERIF, bold=True):
        """How wide one line will be, in layout units."""
        font = self.font(size, family, bold)
        if (font, words) not in self.widths:             # measuring is slow, so remember the answers
            if len(self.widths) > 2000:
                self.widths.clear()
            self.widths[font, words] = tkfont.Font(root=self.root, font=font).measure(words)
        return self.widths[font, words] / self.zoom

    def text_to_fit(self, x, y, words, width, size=17, colour=theme.TEXT, family=theme.SERIF, bold=True):
        """One line, in smaller letters if it would be too wide."""
        while size > 9 and self.text_width(words, size, family, bold) > width:
            size -= 1
        self.text(x, y, words, size, colour, family, bold)

    def line(self, points, colour, width=1, smooth=False, tags=()):
        self.canvas.create_line(*[v for x, y in points for v in (self.x(x), self.y(y))], fill=colour, smooth=smooth,
                                width=max(1, width * self.zoom), capstyle="round", tags=tags)

    def polygon(self, points, fill, outline="", width=1, tags=()):
        self.canvas.create_polygon(*[v for x, y in points for v in (self.x(x), self.y(y))], fill=fill, outline=outline,
                                   width=width * self.zoom, tags=tags)

    def picture(self, name, art, x, y, tags=(), pixel=theme.PIXEL):
        """Show a pixels.Picture. The Tk copy is kept under its name until the window changes size.
        pixel: how wide one of its pixels is in the layout."""
        size = pixel * self.zoom
        if self.images.get(name, (None,))[0] != size:
            self.images[name] = (size, tk.PhotoImage(data=art.ppm(size), format="ppm"))
        self.canvas.create_image(self.x(x), self.y(y), image=self.images[name][1], anchor="nw", tags=tags)

    def dots(self, name, rows, x, y):
        """Show rows of colours (three bytes each) quickly, for pictures that change all the time. If it is already on
        the screen it changes in place. Anything drawn over it stays on top."""
        size = theme.PIXEL * self.zoom
        times = round(size)
        if abs(size - times) > 0.001:                    # only in a very small window
            wide, high = range(round(len(rows[0]) * size)), range(round(len(rows) * size))
            rows, times = [[rows[int(j / size)][int(i / size)] for i in wide] for j in high], 1
        image = tk.PhotoImage(data=b"P6 %d %d 255\n" % (len(rows[0]), len(rows)) + b"".join([b"".join(r) for r in rows]),
                              format="ppm")
        if times > 1:
            image = image.zoom(times)
        if self.canvas.find_withtag(name):
            self.canvas.itemconfigure(name, image=image)
        else:
            self.canvas.create_image(self.x(x), self.y(y), image=image, anchor="nw", tags=name)
        self.moving[name] = image                        # Tk forgets a picture that nothing holds

    def later(self, milliseconds, action):
        self.root.after(milliseconds, action)

    def click_area(self, x0, y0, x1, y1, action, when_pointed_at=None):
        self.areas.append((x0, y0, x1, y1, action, when_pointed_at))

    def button(self, x0, y0, x1, y1, words, action, chosen=False, when_pointed_at=None, size=17, enabled=True,
               pointed_at=None):
        """chosen: filled in. pointed_at: gold edge (the same as chosen if not given). Not enabled: grey."""
        edge = chosen if pointed_at is None else pointed_at
        self.box(x0, y0, x1, y1, theme.GOLD if edge else theme.EDGE if enabled else "#453a2c")
        self.box(x0 + 2, y0 + 2, x1 - 2, y1 - 2, theme.KEY_BACK if chosen else theme.PANEL_DARK)
        self.text((x0 + x1) / 2, (y0 + y1) / 2, words, size, theme.KEY_TEXT if chosen else theme.TEXT if enabled
                  else "#6c6256", anchor="center")
        if enabled:
            self.click_area(x0, y0, x1, y1, action, when_pointed_at)
