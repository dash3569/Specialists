## Style
Storybook dusk: dark violet panels edged in bronze, warm lamp gold for what matters. art.py is finished and lies in the game folder. Import it (`import art`) and call it. Never draw figures, walls or panels yourself; plain text with canvas.create_text is fine.

## Colours and fonts in art.py
art.TEXT normal text, art.DIM less important, art.GOLD headings, art.GOOD, art.BAD, art.BREATH; art.FONT, art.FONT_B (bold), art.FONT_S (small), art.FONT_H (big heading).
art.W, art.H the window; art.VIEW (16, 16, 576, 384) the big area on the left; art.SIDE (608, 16, 336, 384) the panel on the right; art.CARDS_Y; art.LOG (16, 540, 928, 88) the message box; art.TILE 48.

## How each thing is drawn
- Title: art.draw_title(c). Town: art.draw_town(c).
- Frame of all other screens, in this order: art.draw_background(c); the picture in VIEW; art.draw_panel(c, *art.SIDE); art.draw_panel(c, *art.LOG); four times art.draw_card(c, i, name, job, level, hp, hp_max, breath, breath_max, active).
- Button: art.draw_button(c, x, y, w, h, label, on=True). A click inside the rectangle counts.
- Message box: four lines at x 30, y 556, 576, 596, 616, anchor "w", art.FONT; the newest in art.TEXT, older ones in art.DIM.
- Dungeon: art.draw_view(c, cells, px, py, facing, theme, master). cells is a list of strings; theme is the place key; master is PLACES[place]["boss"][0].
- Map: art.draw_map(c, cells, seen, px, py, facing). It covers y 56 to 284 of the side panel: put buttons at y 296 or lower, headings at y 34.
- Battle: art.draw_battlefield(c, theme, blocked), then art.draw_mark(c, col, row, kind) with "move", "target" or "active", then art.draw_token(c, col, row, picture, hp, hp_max).
- Big hero or monster: art.draw_figure(c, picture, x, y, size), x and y the middle of the feet.

## Sounds
```python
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
```
step: every step. bump: a wall. door: entering a + square. chest: a chest, or buying. hit, miss: every strike. spell, heal: casting. fall: anybody falls. win: a battle won. level: a level gained. bell: a piece found. music: the title screen. M turns sound on and off.
