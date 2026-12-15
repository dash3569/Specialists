# Rules for the party role-playing game

- `rules_tables.py`: every number the game's rules need, for levels 1 to 6 (abilities, races,
  classes, experience, hit points, spell slots, armour and weapons, to-hit, saving throws,
  thief skills, turning undead, monster levels and experience, 17 spells). Checked against the
  rulebook: all 651 to-hit numbers match.
- `OGL.txt`: the Open Game License. **It must be shipped with the game**, next to rules_tables.py.

How the RPG request should use them (for the planner and builder):

1. rules_tables.py is copied into the game folder as-is and is one of the game's files.
   No other file writes its own tables: they import from it
   (`from rules_tables import to_hit_needed, SAVES, roll`).
2. The game's monsters are its own (own names and looks); give each one hit dice, AC, damage and
   any special abilities, and use monster_attack_level(), monster_hit_points() and monster_xp().
3. Don't use the rulebook's name, or any D&D names or trademarks, in the game's title or text.
   The game shows a "Credits / License" screen that displays OGL.txt.

Source: the free core rules PDF from the official site, kept in ../osric/ (chapters I to III are
Open Game Content; the monster and treasure chapters are not used).
