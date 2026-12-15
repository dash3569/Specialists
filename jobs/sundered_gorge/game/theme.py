"""Colours, sizes and fonts shared by every screen. Numbers only: no tkinter here."""

TITLE = "The Sundered Gorge"

# The whole screen is laid out as if it were this big; window.py scales it to the real window.
WIDTH, HEIGHT = 1156, 750
PIXEL = 3                    # one fat pixel of a picture is this wide in the layout

BACK = "#1e1918"
PANEL = "#2c2522"
PANEL_DARK = "#14100f"
EDGE_DARK = "#0e0b0b"
EDGE = "#785e3a"
GOLD = "#deb660"
TEXT = "#e8decc"
DIM = "#a09484"
WARM = "#e6965a"
KEY_BACK = "#5c482e"
KEY_TEXT = "#ffecbe"
PARCHMENT = "#ceb88c"
INK = "#54381f"

SERIF = "DejaVu Serif"
MONO = "DejaVu Sans Mono"


def zoom_for(width, height):
    """How much to enlarge the layout to fill a window. Steps of a third keep the fat pixels even."""
    fits = min(width / WIDTH, height / HEIGHT)
    steps = int(fits * PIXEL + 0.001) / PIXEL
    return steps if steps >= 1 else max(0.3, fits)
