# Blender Maker

Say what you want and see it in 3D. Start it with:

    python3 /home/al/Projects/Specialists/blender_maker/maker.py

- **Build it** uses the ready-made builders: barrel, crate, rock, tree, pine, fence, house, well, sword, chest. No AI, about 15 seconds.
- **Ask the AI** lets a local Ollama AI choose the builder and set its dials from any words, like "a creepy old tree from a haunted swamp".
  About 40 seconds. If no builder fits, pressing it again lets the AI write the whole shape itself (minutes, and it often looks bad).
- **Change it** understands a new size, color or style by itself, and asks the AI for anything else.
- Every version is kept in `assets/NAME/v1`, `v2`...: `asset.blend` for Blender, `asset.glb` for games, two pictures, and the script.

Scripts run in a locked box (Flatpak sandbox): no internet, and no files but the asset's own folder.

| File | What it is |
|---|---|
| `maker.py` | the window |
| `engine.py` | asks the AI, runs Blender, saves the versions |
| `builders.py` | the ready-made builders and the words they understand; add new ones here |
| `inside/kit.py` | the building blocks every script can use |
| `inside/stage.py` | runs inside Blender: checks, pictures, saving |
| `instructions.md`, `look.md` | what the AI is told when it writes a whole shape (for the dials: `menu()` in `builders.py`) |
| `settings.txt` | which AI, and how often it may repair and look |

Tests (no Blender or AI needed): `python3 -m unittest discover -s blender_maker/tests`
