"""The Sundered Gorge. Start the game with: python3 main.py"""
from pathlib import Path

import saving
from title import TitleScreen
from window import Window

if __name__ == "__main__":
    saving.use(Path.home() / ".local/share/specialists-games")
    Window(TitleScreen()).run()
