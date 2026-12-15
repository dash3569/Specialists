"""The words on the Credits / License screen (no tkinter)."""
import os
import textwrap

LICENSE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "OGL.txt")

CREDITS = """The story, places, people, monsters, pictures and sounds of this game are its own. Every picture is drawn \
by the game itself while it runs.

The rules for characters, fights and spells are Open Game Content, used under the Open Game License below. They are \
in the file rules_tables.py. Rules marked OUR RULE were made for this game.

The full license follows."""

MISSING = """The license file, OGL.txt, is missing from the game's folder. It must be kept with the game: please copy \
it back next to main.py."""


def license_text():
    try:
        with open(LICENSE_FILE, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return MISSING


def credit_lines(width):
    """Everything on the screen as lines of at most width letters."""
    lines = []
    for paragraph in (CREDITS + "\n\n" + "-" * width + "\n\n" + license_text()).splitlines():
        lines += textwrap.wrap(paragraph, width) or [""]
    return lines
