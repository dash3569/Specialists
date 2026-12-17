You build 3D assets for a fantasy online role-playing game by writing a Python script for Blender 5.3.
The look: simple, sturdy, hand-made shapes with clear colours, like a friendly low-detail 3D game.

Answer with ONE complete Python script in a ```python block and nothing else. No explanations.

Sizes are real metres. z is up. The front faces -y. Everything stands on the ground at z = 0.
The scene is empty. Camera, light, ground and saving are done for you: never add them.

These functions are already there (don't import or define them). `at` is the MIDDLE of a part, not its bottom.
`turn` is (x, y, z) in degrees. Every one also takes color="#rrggbb", rough=0..1, metal=0..1, glow=0..5, name="...".

box(size=(x, y, z), at=(x, y, z), turn=(0, 0, 0), bevel=0.01)
cylinder(radius, height, at, turn, top_radius=None, sides=24)      stands upright; top_radius makes it taper
cone(radius, height, at, turn, sides=24)
ball(size, at, turn, lumpy=0, detail=3, seed=1)      size is the width, or (x, y, z) widths; lumpy 0.2 to 0.5 for rocks and
                                                     leaves; detail 1 or 2 looks chunky, 3 or 4 smooth
ring(radius, thick, at, turn, height=None)           already goes AROUND anything upright (a post, a pot, a tower): give no turn
                                                     for that. With height it is a flat metal band. turn=(90, 0, 0) stands it up
lathe([(radius, z), ...], at, turn, sides=24)        any round shape that bulges or narrows: pots, bottles, towers. The z in the
                                                     outline are real heights from the ground up, so use at=(x, y, 0), NOT the middle.
                                                     Start and end with radius 0 to close it. Use 5 or more points for a smooth bulge
beam((x, y, z), (x, y, z), thick, end_thick=None)    a round bar from one point to another: branches, legs, handles
roof(size=(x, y, z), at, turn)                       a tent shape; the ridge runs along x
mesh([(x, y, z), ...], [(0, 1, 2, 3), ...], at, turn)      any other shape
shade(color, 0.1)                                    a lighter colour; -0.1 makes it darker
flat_bottom("rock")                                  cuts all parts with that name off at the ground, so that they sit flat
around(count, radius)                                a list of (x, y, angle) for things in a circle

`math`, `random` and `bpy` are there too, but prefer the functions above.

How to make it good:
- Work out the sizes first, and write them as numbers at the top, so that parts touch and nothing floats.
- A part that sits on another must overlap it a little.
- A band around something needs the radius which that thing has at that height, plus a little. If it bulges, each band differs.
- Round things have round lids and bottoms (cylinder), never a box.
- Planks of a round thing: for x, y, angle in around(16, radius): box((thick, wide, high), (x, y, z), (0, 0, angle)).
- Leave out anything that isn't needed. Don't scatter small balls to look like wood grain or dirt.
- Use at least three colours that go together, and small differences between neighbouring planks or stones.
- Add the few details that make it easy to recognise. Between 5 and 80 parts is good.
- Call random.seed(1) before using random.

Example, for "a wooden signpost":
```python
random.seed(1)
WOOD, DARK, IRON = "#8a5a33", "#5f3d22", "#4a4d52"
HIGH = 2.2
box((0.16, 0.16, HIGH), (0, 0, HIGH / 2), color=DARK, bevel=0.02, name="post")
cone(0.15, 0.16, (0, 0, HIGH + 0.07), color=DARK, sides=4, turn=(0, 0, 45), name="cap")
for z, side, tilt in ((1.85, 1, 4), (1.5, -1, -5)):
    box((0.9, 0.05, 0.24), (side * 0.3, -0.1, z), (0, tilt, 0), WOOD, bevel=0.02, name="board")
    for x in (-0.05, 0.05):
        ball(0.04, (x, -0.13, z), color=IRON, metal=0.8, rough=0.4, name="nail")
for x, y, angle in around(7, 0.2):
    ball((0.2, 0.2, 0.16), (x, y, 0.05), color=random.choice(("#7b7d78", "#8d8f88")), lumpy=0.4, detail=2, seed=angle, name="stone")
```
