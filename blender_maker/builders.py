"""The ready-made builders: things the window can make at once, without an AI.

Each function below is copied into the asset's own script together with one line that calls it, so every asset stays a
complete script that can be changed later, by hand or by the AI. Inside Blender the functions of inside/kit.py are
there (box, lathe, shade, ...); a builder may use those and nothing else from this file.

To add one: write a function (size, colors, style, seed), and describe it in KINDS. size 1 is the normal size.
"""
import inspect
import re

# flake8: noqa: F821  (box, lathe and the rest only exist inside Blender)


def barrel(size, colors, style, seed):
    random.seed(seed)
    wood, iron = colors
    high, middle, end, count = 1.0 * size, 0.40 * size, 0.31 * size, 16
    def wide(z):                                          # the radius at a height: it bulges in the middle
        return end + (middle - end) * (1 - (2 * z / high - 1) ** 2)
    levels = [high * i / 8 for i in range(9)]
    half, thick = math.pi / count * 0.955, 0.035 * size
    for i in range(count):                                # the staves
        mid, points, faces = i * math.tau / count, [], []
        for z in levels:
            for r, a in ((wide(z), mid - half), (wide(z), mid + half), (wide(z) - thick, mid + half), (wide(z) - thick, mid - half)):
                points.append((r * math.cos(a), r * math.sin(a), z))
        for k in range(8):
            for j in range(4):
                faces.append((4 * k + j, 4 * k + (j + 1) % 4, 4 * k + 4 + (j + 1) % 4, 4 * k + 4 + j))
        mesh(points, faces + [(3, 2, 1, 0), (32, 33, 34, 35)], color=shade(wood, random.uniform(-0.14, 0.12)), name="stave")
    inside = [(0, 0.04 * size)] + [(wide(z) - thick * 0.6, max(z, 0.04 * size)) for z in levels[:-1]]
    top = high * 0.94
    if style == "closed":
        lathe(inside + [(wide(top) - thick * 0.6, top), (0, top)], color=shade(wood, -0.15), name="lid")
        for i in range(-2, 3):
            x = i * 0.11 * size
            long = 2 * math.sqrt((end * 0.97) ** 2 - x ** 2)
            box((0.006 * size, long, 0.01 * size), (x, 0, top), color=shade(wood, -0.5), bevel=0, name="gap")
        cylinder(0.03 * size, 0.04 * size, (0.12 * size, -0.1 * size, top + 0.01 * size), color=shade(wood, -0.4), name="plug")
    else:
        lathe(inside, color=shade(wood, -0.55), name="bottom")
        fill = {"water": "#3f7f9c", "apples": shade(wood, -0.4)}.get(style)
        if fill:
            cylinder(wide(high * 0.82) - thick * 0.7, 0.02 * size, (0, 0, high * 0.82), color=fill, rough=0.08, name="filling")
        if style == "apples":
            for x, y, angle in [(0, 0, 0)] + around(6, 0.11 * size) + around(11, 0.215 * size):
                ball(0.12 * size, (x, y, high * (0.95 - 0.3 * math.hypot(x, y) / size) + random.uniform(-0.01, 0.01) * size),
                     color=random.choice(("#b8322a", "#c94a30", "#9fae3c")), rough=0.35, name="apple")
    for low in (0.07, 0.24, 0.70, 0.87):                  # the bands follow the bulge
        a, b = low * high, (low + 0.06) * high
        lathe([(wide(a) - 0.01 * size, a), (wide(a) + 0.012 * size, a), (wide(b) + 0.012 * size, b), (wide(b) - 0.01 * size, b),
               (wide(a) - 0.01 * size, a)], color=iron, metal=0.8, rough=0.45, sides=32, name="band")
        turn, z = random.uniform(0, 6.28), (a + b) / 2
        ball(0.028 * size, ((wide(z) + 0.012 * size) * math.cos(turn), (wide(z) + 0.012 * size) * math.sin(turn), z), color=shade(iron, 0.3),
             metal=0.8, rough=0.4, detail=2, name="rivet")


def crate(size, colors, style, seed):
    random.seed(seed)
    wood, frame = colors
    s, thick, edge = 0.9 * size, 0.04 * size, 0.1 * size
    h = s / 2
    box((s - 0.06 * size, s - 0.06 * size, s - 0.06 * size), (0, 0, h), color=shade(wood, -0.55), bevel=0, name="inside")
    count = 5
    wide = (s - 0.04 * size) / count
    for i in range(count):                                # planks on all sides
        p = (i - (count - 1) / 2) * wide
        for side in (-1, 1):
            def tint():
                return shade(wood, random.uniform(-0.12, 0.12))
            box((s - thick, thick, wide * 0.94), (0, side * (h - thick / 2 - 0.015 * size), h + p), color=tint(), bevel=0.006 * size, name="plank")
            box((thick, s - thick, wide * 0.94), (side * (h - thick / 2 - 0.015 * size), 0, h + p), color=tint(), bevel=0.006 * size, name="plank")
        box((s - thick, wide * 0.94, thick), (0, p, s - thick / 2 - 0.015 * size), color=shade(wood, random.uniform(-0.12, 0.12)), bevel=0.006 * size, name="plank")
    place = h - edge / 2 + 0.02 * size
    for a in (-1, 1):                                     # the frame
        for b in (-1, 1):
            box((edge, edge, s + 0.04 * size), (a * place, b * place, h), color=shade(frame, random.uniform(-0.08, 0.08)), bevel=0.012 * size, name="post")
            for z in (edge / 2 - 0.02 * size, s - edge / 2 + 0.02 * size):
                if b == 1:
                    box((s, edge * 0.9, edge * 0.9), (0, a * place, z), color=shade(frame, random.uniform(-0.08, 0.08)), bevel=0.012 * size, name="rail")
                    box((edge * 0.9, s, edge * 0.9), (a * place, 0, z), color=shade(frame, random.uniform(-0.08, 0.08)), bevel=0.012 * size, name="rail")
                if style == "iron":
                    box((edge * 1.5,) * 3, (a * (place - 0.015 * size), b * (place - 0.015 * size), z), color="#4b4e55", metal=0.8, rough=0.45, bevel=0.015 * size, name="corner")
    if style == "braced":
        long = (s - 2 * edge) * 1.36
        for side in (-1, 1):
            box((long, thick, edge * 0.85), (0, side * (h - 0.005 * size), h), (0, 45, 0), shade(frame, 0.05), bevel=0.008 * size, name="brace")
            box((thick, long, edge * 0.85), (side * (h - 0.005 * size), 0, h), (45, 0, 0), shade(frame, 0.05), bevel=0.008 * size, name="brace")


def rock(size, colors, style, seed):
    random.seed(seed)
    stone, moss = colors
    def one(x, y, wide, high, mossy=False):
        number, turn = random.randint(1, 9999) / 10, random.uniform(0, 360)
        dims = (wide, wide * random.uniform(0.7, 0.95), high)
        tint = shade(stone, random.uniform(-0.1, 0.1))
        ball(dims, (x, y, high * 0.36), (0, 0, turn), tint, lumpy=0.75, detail=3, seed=number, rough=0.95, name="rock")
        if mossy:                                         # the same shape, smaller and higher: it peeps out on top
            ball((dims[0] * 0.9, dims[1] * 0.9, high * 0.9), (x, y, high * 0.36 + high * 0.085), (0, 0, turn), moss, lumpy=0.75, detail=3, seed=number, rough=1, name="moss")
    if style == "tall":
        one(0, 0, 0.75 * size, 2.6 * size, False)
        for x, y, angle in around(5, 0.42 * size):
            one(x * random.uniform(0.9, 1.2), y * random.uniform(0.9, 1.2), random.uniform(0.2, 0.4) * size, random.uniform(0.15, 0.3) * size)
    elif style == "pile":
        for x, y, angle in around(6, 0.5 * size):
            wide = random.uniform(0.4, 0.75) * size
            one(x * random.uniform(0.8, 1.2), y * random.uniform(0.8, 1.2), wide, wide * 0.75)
        one(0, 0, 0.95 * size, 1.15 * size)
    else:
        one(0, 0, 1.3 * size, 1.0 * size, style == "mossy")
        one(0.62 * size, -0.35 * size, 0.5 * size, 0.38 * size, style == "mossy")
        one(-0.4 * size, -0.6 * size, 0.3 * size, 0.22 * size)
    flat_bottom("rock")
    for thing in bpy.context.scene.objects:               # chipped, not smooth
        for face in thing.data.polygons:
            face.use_smooth = False


def tree(size, colors, style, seed, crooked=0.3, age=0.5, leaves=0.8, extras="none"):
    random.seed(seed)
    bark, leaf = colors
    full, moss, mushrooms = leaves, extras in ("moss", "both"), extras in ("mushrooms", "both")
    fruit = "#c2362c" if extras == "fruit" else None
    if style == "birch":
        bark = "#e2ddd2"
    high = {"tall": 3.6, "birch": 3.6, "willow": 2.1, "dead": 2.1}.get(style, 1.75) * size
    thick = (0.14 + 0.16 * age) * size * (0.55 if style == "birch" else 0.8 if style == "tall" else 1)
    tips = []
    def wander(start, way, long, wide, steps, bend, lift):
        """A path that bends, and how wide it is along the way."""
        path, wides, p, d = [Vector(start)], [wide], Vector(start), Vector(way).normalized()
        for i in range(steps):
            d = (d + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.6, 0.6))) * bend + Vector((0, 0, lift))).normalized()
            p = p + d * long / steps
            path.append(p.copy()); wides.append(wide * (1 - 0.6 * (i + 1) / steps))
        return path, wides, d
    def limb(start, way, long, wide, left):
        path, wides, d = wander(start, way, long, wide, 4, 0.16 + 0.42 * crooked, 0.1 if style != "dead" else 0.04)
        tube(path, wides, shade(bark, random.uniform(-0.06, 0.06)), sides=8 if left else 6, turn=random.random() * 9, name="branch")
        if left:
            for k in range(random.choice((2, 3)) if style != "dead" else 3):
                at = path[random.choice((2, 3, 4))] if k else path[4]
                spread = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.15, 0.75)))
                limb(at, d * 0.75 + spread * 0.85, long * random.uniform(0.5, 0.72) * (1 if style == "dead" else 0.5), wide * (0.4 if k else 0.42), left - 1)
        else:
            tips.append((path[-1], long))
        if left == 1: tips.append((path[-1], long))
    lean = Vector((random.uniform(-1, 1), random.uniform(-1, 1), 0)) * 0.35 * crooked
    trunk, wides, d = wander((0, 0, -0.04 * size), lean * 0.5 + Vector((0, 0, 1)), high, thick, 6, 0.04 + 0.26 * crooked, 0.22)
    trunk[1].x, trunk[1].y = trunk[1].x * 0.3, trunk[1].y * 0.3          # it leaves the ground straight up
    trunk.insert(0, Vector((0, 0, -0.35 * size)))
    wides = [thick * 1.02] + [thick * (1 - 0.5 * i / 6) for i in range(7)]
    tube(trunk, wides, bark, sides=16, flare=0.0, turn=seed, name="trunk")
    trunk = trunk[1:]
    for x, y, angle in around(5 + int(3 * age), 1):          # roots that run down the trunk and into the ground
        a = math.radians(angle) + random.uniform(-0.3, 0.3) + seed; w = Vector((math.cos(a), math.sin(a), 0)); s2 = Vector((-w.y, w.x, 0)) * random.uniform(-0.5, 0.5)
        far = thick * random.uniform(1.3, 2.3) * (0.75 + 0.6 * age)
        tube([w * thick * 0.35 + Vector((0, 0, thick * 2.6)), w * thick * 0.72 + Vector((0, 0, thick * 1.1)), w * (thick + far * 0.35) + s2 * far * 0.2 + Vector((0, 0, thick * 0.22)), w * (thick + far) + s2 * far + Vector((0, 0, thick * 0.03))],
             [thick * 0.42, thick * 0.5, thick * 0.34, thick * 0.05], shade(bark, random.uniform(-0.07, 0.04)), sides=10, turn=a, name="root")
    if style == "birch":
        for i in range(26):
            k = random.uniform(0.3, 5.6); i0 = int(k); p = trunk[i0].lerp(trunk[i0 + 1], k - i0); r = thick * (1 - 0.5 * k / 6)
            a = random.uniform(0, 360)
            box((0.02 * size, r * random.uniform(0.6, 1.2), random.uniform(0.015, 0.05) * size), tuple(p + Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * r * 0.97), (0, 0, a), "#33302e", bevel=0, name="mark")
    for wood in ("trunk", "root"): flat_bottom(wood)
    count = {"birch": 11, "tall": 9, "dead": 6}.get(style, 6)
    for i in range(count):
        a = i * 2.4 + random.uniform(-0.35, 0.35)
        part = {"birch": 0.4, "tall": 0.5, "dead": 0.5}.get(style, 0.66); part += (1 - part) * i / (count - 1)
        k = min(5.99, part * 6); p = trunk[int(k)].lerp(trunk[int(k) + 1], k - int(k))
        long = {"birch": 0.8 * (1.35 - part), "tall": 1.15 * (1.5 - part), "dead": 1.15, "willow": 1.0}.get(style, 1.15) * size * random.uniform(0.85, 1.1)
        up = 0.85 if style in ("birch",) else 0.55 + 0.5 * (part - 0.6)
        limb(p, (math.cos(a), math.sin(a), up), long, thick * (0.42 if style != "birch" else 0.3), 2 if style == "dead" else 1)
    limb(trunk[-1], d, 0.7 * size, thick * 0.48, 1)
    if style == "dead":
        p = trunk[2]; a = -0.8                                  # a dark hollow
        ball((0.5 * thick, 0.9 * thick, 1.5 * thick), tuple(p + Vector((math.cos(a), math.sin(a), 0)) * thick * 0.72), (0, 0, math.degrees(a)), "#15100d", name="hollow")
    clumps = []
    if full > 0 and style != "dead":
        random.shuffle(tips)
        keep = tips[:max(3, int(len(tips) * min(1, 0.35 + 0.65 * full)))]
        base = {"birch": 0.33, "tall": 0.46, "willow": 0.5}.get(style, 0.55) * size
        middle = trunk[-1] + Vector((0, 0, 0.15 * size))
        for p, long in keep:
            if style != "birch":
                p = p.lerp(middle, 0.28)                       # keeps the crown together
            p.z = max(p.z, high * (0.8 if style != "tall" else 0.62)) if style != "birch" else p.z
            r = base * random.uniform(0.6, 1.1) * (0.75 + 0.3 * full)
            clumps.append((tuple(p + Vector((0, 0, 0.1 * size))), (r, r * random.uniform(0.85, 1.1), r * 0.68)))
        if style != "birch":
            top = trunk[-1]
            for _ in range(int(9 * full)):
                r = base * random.uniform(0.7, 1.15)
                clumps.append((tuple(top + Vector((random.uniform(-0.75, 0.75), random.uniform(-0.75, 0.75), random.uniform(0.1, 0.75))) * size), (r, r, r * 0.75)))
        foliage(clumps, leaf, leaf=0.15 * size * (0.75 if style == "birch" else 1))
    if style == "willow":                                       # hanging curtains
        verts, faces, kinds = [], [], []
        shades = [shade(leaf, v) for v in (-0.3, -0.15, 0.0, 0.15, 0.3)]
        for c, r in clumps:
            for _ in range(11):
                a = random.uniform(0, math.tau); x, y = c[0] + math.cos(a) * r[0] * 0.95, c[1] + math.sin(a) * r[1] * 0.95
                z, end = c[2] + random.uniform(-0.1, 0.15) * size, random.uniform(0.45, 1.5) * size
                drift = Vector((math.cos(a), math.sin(a), 0)) * 0.10
                tone = random.randrange(5)
                while z > end:
                    for s in (-1, 1):
                        b = random.uniform(0, math.tau); w = Vector((math.cos(b), math.sin(b), 0)); q = Vector((x, y, z)); n = len(verts)
                        tip = q + w * 0.07 * size * s + Vector((0, 0, -0.15 * size)); cross = Vector((-w.y, w.x, 0)) * 0.026 * size
                        mid = q.lerp(tip, 0.5)
                        verts += [q, mid + cross, tip, mid - cross]; faces.append((n, n + 1, n + 2, n + 3))
                        kinds.append(max(0, min(4, tone + random.choice((-1, 0, 0, 1)))))
                    x += drift.x * 0.085 * size; y += drift.y * 0.085 * size; z -= 0.075 * size
        data = bpy.data.meshes.new("curtain"); data.from_pydata([tuple(v) for v in verts], [], faces)
        for one in shades: data.materials.append(paint(one, 0.8))
        data.polygons.foreach_set("material_index", kinds)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("curtain", data))
    if fruit:
        for c, r in clumps:
            for _ in range(3):
                a, z = random.uniform(0, math.tau), random.uniform(-0.5, 0.4); f = math.sqrt(1 - z * z)
                ball(0.13 * size, (c[0] + math.cos(a) * f * r[0] * 1.04, c[1] + math.sin(a) * f * r[1] * 1.04, c[2] + z * r[2]), color=fruit, rough=0.35, detail=2, name="fruit")
    if moss:
        for _ in range(26):                                     # moss on the trunk and roots
            k = random.uniform(0.0, 3.2); p = trunk[int(k)].lerp(trunk[int(k) + 1], k - int(k)); r = thick * (1 - 0.5 * k / 6)
            a = random.uniform(0, math.tau)
            ball((0.2 * size, 0.2 * size, 0.28 * size), tuple(p + Vector((math.cos(a), math.sin(a), 0)) * r * 1.0), color=random.choice(("#6f8a3a", "#5f7a34", "#82984a")), lumpy=0.5, detail=3, seed=a, rough=1, name="moss")
    if mushrooms:
        for _ in range(9):
            a, far = random.uniform(-2.4, 0.7), thick * random.uniform(2.2, 3.8); x, y, h = math.cos(a) * far, math.sin(a) * far, random.uniform(0.08, 0.2) * size
            cylinder(h * 0.16, h, (x, y, h / 2), color="#e8dcc4", sides=8, name="stem")
            lathe([(0, h * 0.8), (h * 0.5, h * 0.82), (h * 0.42, h * 1.08), (h * 0.2, h * 1.25), (0, h * 1.3)], (x, y, 0), color=random.choice(("#b8402e", "#c8643a")), sides=12, name="cap")


def pine(size, colors, style, seed):
    random.seed(seed)
    bark, leaf = colors
    layers = {"tall": 8, "small": 4}.get(style, 6)
    cylinder(0.16 * size, 1.2 * size, (0, 0, 0.55 * size), color=bark, top_radius=0.12 * size, sides=10, name="trunk")
    step, start = 0.5 * size, 0.55 * size
    for i in range(layers):
        left = 1 - i / layers
        wide, high, z = (0.3 + 0.95 * left) * size, 0.95 * size, start + i * step
        points, count = [], 20                            # a star-shaped skirt with hanging tips
        turn = random.uniform(0, 360)
        for k in range(count):
            r = wide * ((1.0 if k % 2 else 0.74) + random.uniform(-0.05, 0.05))
            a = k * math.tau / count
            points.append((r * math.cos(a), r * math.sin(a), -0.1 * size if k % 2 else 0.03 * size))
        points += [(0, 0, high), (0, 0, 0.16 * size)]
        faces = [(k, (k + 1) % count, count) for k in range(count)] + [((k + 1) % count, k, count + 1) for k in range(count)]
        tilt = (random.uniform(-3, 3), random.uniform(-3, 3), turn)
        mesh(points, faces, (0, 0, z), tilt, shade(leaf, -0.12 + 0.3 * i / layers + random.uniform(-0.03, 0.03)), rough=0.95, name="needles")
        if style == "snowy":
            snow = [(p[0] * 0.72, p[1] * 0.72, (p[2] + (high - p[2]) * 0.28) + 0.05 * size) for p in points[:count]] + [(0, 0, high + 0.06 * size), (0, 0, high * 0.35)]
            mesh(snow, faces, (0, 0, z), tilt, "#eef3f8", rough=0.6, name="snow")


def fence(size, colors, style, seed):
    random.seed(seed)
    wood, post = colors
    long, high = 2.4 * size, 1.0 * size                   # pieces of the same size fit next to each other
    for i in range(3):
        x = (i - 1) * long / 2
        lean = random.uniform(-3, 3) if style != "broken" else random.uniform(-9, 9)
        tall = high * random.uniform(1.02, 1.1)
        box((0.13 * size, 0.13 * size, tall), (x, 0, tall / 2), (lean / 2, lean / 2, 0), shade(post, random.uniform(-0.1, 0.1)), bevel=0.015 * size, name="post")
        if style != "picket":
            cone(0.12 * size, 0.09 * size, (x + math.sin(math.radians(lean / 2)) * tall / 2, -math.sin(math.radians(lean / 2)) * tall / 2, tall + 0.035 * size), (0, 0, 45), shade(post, 0.1), sides=4, name="cap")
    if style == "picket":
        for z in (0.3, 0.72):
            box((long, 0.05 * size, 0.09 * size), (0, -0.06 * size, z * high), color=shade(wood, -0.1), bevel=0.008 * size, name="rail")
        count, w, t = 13, 0.065 * size, 0.018 * size
        for i in range(count):
            h = high * random.uniform(0.93, 1.0)
            face = [(-w, 0.07 * size), (w, 0.07 * size), (w, h - w), (0, h), (-w, h - w)]
            points = [(x, y, z) for y in (-t, t) for x, z in face]
            mesh(points, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(k, k + 5, (k + 1) % 5 + 5, (k + 1) % 5) for k in range(5)],
                 ((i + 0.5 - count / 2) * long / count, -0.1 * size, 0), (0, random.uniform(-1.5, 1.5), 0), shade(wood, random.uniform(-0.07, 0.07)), name="picket")
        return
    for part in (-1, 1):
        for z in (0.32, 0.6, 0.86):
            tilt = random.uniform(-2, 2)
            if style == "broken" and random.random() < 0.45:
                tilt = random.choice((-1, 1)) * random.uniform(14, 24)
                if random.random() < 0.5:                 # snapped off: only the end at the middle post is left
                    box((long * 0.24, 0.05 * size, 0.12 * size), (part * long * 0.11, -0.08 * size, z * high), (0, tilt / 2, 0), shade(wood, -0.15), bevel=0.01 * size, name="stump")
                    box((long * 0.3, 0.12 * size, 0.05 * size), (part * long * 0.3, -0.45 * size * random.uniform(0.7, 1.2), 0.03 * size), (0, 0, random.uniform(-40, 40)), shade(wood, -0.1), bevel=0.01 * size, name="fallen")
                    continue
            box((long / 2 + 0.02 * size, 0.05 * size, 0.13 * size), (part * (long / 4 + 0.016 * size), -0.08 * size, z * high), (0, tilt, 0), shade(wood, random.uniform(-0.12, 0.12)), bevel=0.012 * size, name="rail")


def house(size, colors, style, seed):
    random.seed(seed)
    tiles, wall, timber = colors
    floors = 2 if style == "tall" else 1
    stone = "#8b8a84"
    if style == "hut":                                    # round, with a pointed roof
        r, h = 1.9 * size, 2.0 * size
        cylinder(r + 0.12 * size, 0.3 * size, (0, 0, 0.1 * size), color=stone, sides=18, name="base")
        cylinder(r, h, (0, 0, h / 2), color=wall, sides=18, name="wall")
        for x, y, angle in around(9, r):
            cylinder(0.08 * size, h, (x, y, h / 2), color=shade(timber, random.uniform(-0.1, 0.1)), sides=8, name="post")
        for i in range(5):
            low, up = 1 - i / 5, 1 - (i + 1.35) / 5
            cylinder((r + 0.5 * size) * low + 0.08 * size, 0.62 * size, (0, 0, h + 0.1 * size + i * 0.42 * size), color=shade(tiles, random.uniform(-0.08, 0.08)), top_radius=max(0.02 * size, (r + 0.5 * size) * up), sides=18, name="roof")
        ball(0.22 * size, (0, 0, h + 2.13 * size), color=timber, name="knob")
        front, wide, deep, h0 = -r, 2 * r, 2 * r, h
    else:
        wide, deep, h0 = (4.6 if floors == 1 else 4.0) * size, 3.6 * size, 2.4 * size
        h, front, t = h0 * floors, -deep / 2, 0.16 * size
        rise = 1.75 * size
        box((wide + 0.2 * size, deep + 0.2 * size, 0.4 * size), (0, 0, 0.1 * size), color=stone, bevel=0.04 * size, name="base")
        box((wide, deep, h), (0, 0, h / 2), color=wall, bevel=0, name="wall")
        roof((wide, deep, rise), (0, 0, h + rise / 2 - 0.01 * size), color=wall, name="gable")
        for a in (-1, 1):                                 # the timber frame
            for b in (-1, 1):
                box((t, t, h), (a * wide / 2, b * deep / 2, h / 2), color=timber, bevel=0.015 * size, name="timber")
            for f in range(floors + 1):
                z = max(0.36 * size, min(h - t / 2, f * h0))
                box((wide, t, t), (0, a * deep / 2, z), color=timber, bevel=0.015 * size, name="timber")
                box((t, deep, t), (a * wide / 2, 0, z), color=timber, bevel=0.015 * size, name="timber")
            box((t, t, rise * 0.92), (a * wide / 2, 0, h + rise * 0.45), color=timber, bevel=0.015 * size, name="timber")
            for f in range(floors):
                for b in (-1, 1):
                    beam((a * wide / 2, b * deep * 0.46, h0 * f + 0.5 * size), (a * wide / 2, b * deep * 0.2, h0 * f + h0 - 0.1 * size), 0.15 * size, color=timber, sides=6, name="brace")
        slope, over = math.atan2(rise, deep / 2), 0.4 * size
        long, rows = math.hypot(rise, deep / 2) + over, 7
        for side in (-1, 1):                              # overlapping rows of tiles
            for i in range(rows):
                d = (i + 0.5) * long / rows               # from the ridge down
                y, z = side * d * math.cos(slope), h + rise - d * math.sin(slope)
                count = 9
                for k in range(count):
                    w = (wide + 0.7 * size) / count
                    box((w * 0.97, long / rows * 1.3, 0.09 * size), ((k + 0.5 - count / 2) * w, y, z + 0.1 * size), (-side * (math.degrees(slope) - 5), 0, 0),
                        shade(tiles, random.uniform(-0.1, 0.1)), bevel=0.012 * size, name="tile")
        box((wide + 0.8 * size, 0.22 * size, 0.18 * size), (0, 0, h + rise + 0.13 * size), color=shade(tiles, -0.2), bevel=0.04 * size, name="ridge")
        x, y = wide * 0.27, deep * 0.2
        box((0.6 * size, 0.6 * size, 2.0 * size), (x, y, h + rise * 0.95), color=shade(stone, -0.08), bevel=0.03 * size, name="chimney")
        box((0.76 * size, 0.76 * size, 0.16 * size), (x, y, h + rise * 0.95 + 1.0 * size), color=shade(stone, 0.1), bevel=0.03 * size, name="chimney")
        box((0.4 * size, 0.4 * size, 0.04 * size), (x, y, h + rise * 0.95 + 1.09 * size), color="#222222", bevel=0, name="soot")
    door = 0 if style == "hut" else -wide * 0.2
    box((1.0 * size, 0.2 * size, 1.85 * size), (door, front, 1.0 * size), color=timber, bevel=0.02 * size, name="door frame")
    for i in range(4):
        box((0.195 * size, 0.1 * size, 1.66 * size), (door + (i - 1.5) * 0.2 * size, front - 0.08 * size, 0.98 * size), color=shade(timber, 0.45 + random.uniform(-0.08, 0.08)), bevel=0.008 * size, name="door")
    ball(0.09 * size, (door + 0.28 * size, front - 0.16 * size, 0.95 * size), color="#c9a24a", metal=0.9, rough=0.3, name="knob")
    box((1.2 * size, 0.55 * size, 0.2 * size), (door, front - 0.3 * size, 0.08 * size), color=shade(stone, 0.12), bevel=0.04 * size, name="step")
    def window(x, y, z, side):
        turned = 90 if side else 0
        def at(along, out, up):
            return (x + out, y + along, z + up) if side else (x + along, y - out, z + up)
        box((0.85 * size, 0.14 * size, 0.85 * size), at(0, 0, 0), (0, 0, turned), timber, bevel=0.02 * size, name="window frame")
        box((0.66 * size, 0.06 * size, 0.66 * size), at(0, 0.06 * size, 0), (0, 0, turned), "#ffd98a", glow=0.7, bevel=0, name="glass")
        for dims in ((0.05 * size, 0.06 * size, 0.7 * size), (0.7 * size, 0.06 * size, 0.05 * size)):
            box(dims, at(0, 0.08 * size, 0), (0, 0, turned), timber, bevel=0, name="bar")
        box((0.95 * size, 0.2 * size, 0.08 * size), at(0, 0.08 * size, -0.45 * size), (0, 0, turned), shade(timber, 0.2), bevel=0.01 * size, name="sill")
    if style != "hut":
        window(wide * 0.22, front - 0.02 * size, 1.4 * size, False)
        window(wide / 2 + 0.02 * size, 0, 1.4 * size, True)
        if floors == 2:
            for x in (-wide * 0.22, wide * 0.22):
                window(x, front - 0.02 * size, h0 + 1.3 * size, False)
            window(wide / 2 + 0.02 * size, 0, h0 + 1.3 * size, True)


def well(size, colors, style, seed):
    random.seed(seed)
    stone, wood, tiles = colors
    r, rows, count, tall = 0.72 * size, 4, 14, 0.21 * size
    for row in range(rows):
        for k in range(count):
            a = (k + row % 2 / 2) * math.tau / count
            box((0.26 * size, math.tau * r / count * 0.98, tall * 0.96), (r * math.cos(a), r * math.sin(a), (row + 0.5) * tall), (0, 0, math.degrees(a)),
                shade(stone, random.uniform(-0.14, 0.14)), bevel=0.03 * size, name="stone")
    high = rows * tall
    ring(r, 0.24 * size, (0, 0, high / 2 - 0.02 * size), color=shade(stone, -0.4), height=high - 0.06 * size, name="mortar")
    for k in range(10):
        a = k * math.tau / 10
        box((0.36 * size, math.tau * r / 10 * 0.98, 0.1 * size), (r * math.cos(a), r * math.sin(a), high + 0.04 * size), (0, 0, math.degrees(a)), shade(stone, 0.12 + random.uniform(-0.08, 0.08)), bevel=0.025 * size, name="rim")
    cylinder(r, 0.04 * size, (0, 0, high * 0.45), color="#2f6f8c", rough=0.05, name="water")
    if style == "open":
        bucket = (0.62 * size, -0.35 * size, high + 0.09 * size)
    else:
        for side in (-1, 1):
            box((0.13 * size, 0.13 * size, 1.95 * size), (side * r, 0, 0.98 * size), color=wood, bevel=0.015 * size, name="post")
        up = 1.45 * size
        beam((-r - 0.15 * size, 0, up), (r + 0.3 * size, 0, up), 0.11 * size, color=shade(wood, 0.15), name="axle")
        beam((-0.16 * size, 0, up), (0.16 * size, 0, up), 0.17 * size, color="#c9b282", name="rope")
        beam((r + 0.28 * size, 0, up), (r + 0.28 * size, -0.2 * size, up - 0.18 * size), 0.05 * size, color="#4b4e55", metal=0.8, name="crank")
        beam((r + 0.27 * size, -0.2 * size, up - 0.18 * size), (r + 0.48 * size, -0.2 * size, up - 0.18 * size), 0.06 * size, color=shade(wood, 0.3), name="crank")
        for side in (-1, 1):
            for i in range(4):
                box((2.1 * size, 0.27 * size, 0.05 * size), (0, side * (0.1 + 0.195 * i) * size, (2.36 - 0.125 * i) * size), (-side * 28, 0, 0), shade(tiles, random.uniform(-0.12, 0.12)), bevel=0.01 * size, name="roof")
            roof((0.1 * size, 1.0 * size, 0.5 * size), (side * r, 0, 2.08 * size), color=shade(wood, -0.1), name="gable")
        box((2.14 * size, 0.12 * size, 0.1 * size), (0, 0, 2.42 * size), color=shade(tiles, -0.2), bevel=0.02 * size, name="ridge")
        bucket = (0, 0, high + 0.12 * size)
        beam((0, -0.07 * size, up), (0, 0, bucket[2] + 0.42 * size), 0.035 * size, color="#c9b282", name="rope")
    x, y, z = bucket
    lathe([(0, 0), (0.11 * size, 0), (0.15 * size, 0.26 * size), (0.13 * size, 0.26 * size), (0.1 * size, 0.05 * size), (0, 0.05 * size)], (x, y, z), color=shade(wood, 0.25), sides=14, name="bucket")
    for part in (0.05, 0.19):
        ring((0.115 + part * 0.15) * size, 0.02 * size, (x, y, z + part * size), color="#4b4e55", height=0.03 * size, metal=0.8, name="hoop")
    for side in (-1, 1):
        beam((x + side * 0.145 * size, y, z + 0.24 * size), (x, y, z + 0.43 * size), 0.018 * size, color="#4b4e55", metal=0.8, name="handle")


def sword(size, colors, style, seed):
    random.seed(seed)
    blade, gold, grip = colors
    shine = 1.6 if blade in ("#ff7a30", "#7fd4ff") else 0  # fire and ice glow
    long = {"great": 1.35, "short": 0.55}.get(style, 0.9) * size
    w, t = {"great": 0.075, "short": 0.055}.get(style, 0.05) * size, 0.014 * size
    hold = {"great": 0.34}.get(style, 0.2) * size
    parts = set(bpy.data.objects)
    bend = (lambda part: 0.22 * size * part ** 2) if style == "curved" else (lambda part: 0)
    points, faces, steps = [], [], 10
    for i in range(steps + 1):                            # a blade with a ridge on both sides
        part = i / steps
        thin = 1 - 0.25 * part if style != "curved" else 1 + 0.5 * math.sin(part * math.pi) * part
        x, z = bend(part * 0.9), part * long * 0.88
        points += [(x - w * thin, 0, z), (x, -t, z), (x + w * thin, 0, z), (x, t, z)]
    for i in range(steps):
        faces += [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for j in range(4)]
    points.append((bend(1.0), 0, long))
    last = 4 * steps
    faces += [(last + j, last + (j + 1) % 4, last + 4) for j in range(4)] + [(3, 2, 1, 0)]
    mesh(points, faces, color=blade, metal=0.35 if not shine else 0.1, rough=0.25, glow=shine, name="blade")
    wide = {"great": 0.21, "short": 0.11}.get(style, 0.15) * size
    for side in (-1, 1):
        beam((0, 0, -0.015 * size), (side * wide, 0, 0.015 * size), 0.05 * size, 0.035 * size, color=gold, metal=0.85, rough=0.3, name="guard")
        ball(0.055 * size, (side * wide, 0, 0.017 * size), color=gold, metal=0.85, rough=0.3, name="guard")
    ball((0.075 * size, 0.06 * size, 0.075 * size), (0, 0, -0.01 * size), color=gold, metal=0.85, rough=0.3, name="guard")
    for i in range(8):                                    # the wrapped grip
        cylinder(0.021 * size, hold / 8 * 1.02, (0, 0, -0.035 * size - (i + 0.5) * hold / 8), color=shade(grip, 0.18 if i % 2 else -0.1), top_radius=0.024 * size, sides=12, name="grip")
    ball(0.075 * size, (0, 0, -0.06 * size - hold), color=gold, metal=0.85, rough=0.3, name="pommel")
    ball(0.04 * size, (0, -0.027 * size, -0.06 * size - hold), color=random.choice(("#c22a3a", "#2a6ac2", "#2aa35a")), rough=0.1, name="gem")
    if style == "stone":                                  # point down in a rock: turn the whole sword over
        bpy.context.view_layer.update()
        turned = __import__("mathutils").Matrix.Translation((0, 0, 0.95 * size)) @ __import__("mathutils").Matrix.Rotation(math.pi, 4, "Y")
        for part in [p for p in bpy.data.objects if p not in parts]:
            part.matrix_world = turned @ part.matrix_world
        for x, y, wide, high in ((0, 0, 0.95, 0.62), (0.42, -0.2, 0.4, 0.3), (-0.38, -0.25, 0.34, 0.26)):
            ball((wide * size, wide * 0.85 * size, high * size), (x * size, y * size, high * 0.36 * size), color=shade("#85888a", random.uniform(-0.1, 0.1)), lumpy=0.7, detail=2, seed=random.randint(1, 999), rough=0.95, name="rock")
        flat_bottom("rock")


def chest(size, colors, style, seed):
    random.seed(seed)
    wood, trim = colors
    wide, deep, high, t = 1.1 * size, 0.7 * size, 0.48 * size, 0.05 * size
    r = deep / 2
    for i in range(3):                                    # the body: planks and a bottom
        z, h = (i + 0.5) * high / 3, high / 3 * 0.95
        for side in (-1, 1):
            box((wide, t, h), (0, side * (r - t / 2), z), color=shade(wood, random.uniform(-0.12, 0.12)), bevel=0.008 * size, name="plank")
            box((t, deep - 2 * t, h), (side * (wide / 2 - t / 2), 0, z), color=shade(wood, random.uniform(-0.12, 0.12)), bevel=0.008 * size, name="plank")
    box((wide - 0.02 * size, deep - 0.02 * size, t), (0, 0, t / 2), color=shade(wood, -0.4), name="bottom")
    hinge, turn = (0, r, high + 0.005 * size), (-105, 0, 0) if style != "closed" else (0, 0, 0)
    def half(x0, x1, outer, inner, color, steps=14, first=0.0, last=math.pi, **look):
        """Part of the round lid, measured from the hinge, so that the whole lid can turn."""
        points, faces = [], []
        for i in range(steps + 1):
            a = first + (last - first) * i / steps
            for x, radius in ((x0, outer), (x1, outer), (x1, inner), (x0, inner)):
                points.append((x, -r + radius * math.cos(a), radius * math.sin(a) * 0.82))
        for i in range(steps):
            faces += [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for j in range(4)]
        n = 4 * steps
        return mesh(points, faces + [(3, 2, 1, 0), (n, n + 1, n + 2, n + 3)], hinge, turn, color, name="lid", **look)
    for i in range(6):
        gap = math.pi / 6
        half(-wide / 2, wide / 2, r, r - t, shade(wood, random.uniform(-0.12, 0.12)), 3, i * gap + 0.02, (i + 1) * gap - 0.02)
    half(-wide / 2 + 0.01 * size, wide / 2 - 0.01 * size, r - 0.01 * size, r - t + 0.01 * size, shade(wood, -0.5))
    for side in (-1, 1):
        edge = side * (wide / 2 - 0.005 * size)
        half(min(edge, edge - side * t), max(edge, edge - side * t), r - 0.012 * size, 0.001 * size, shade(wood, -0.15))
    for x in (-0.36 * wide, 0, 0.36 * wide) if style != "plain" else ():
        w = 0.045 * size
        half(x - w, x + w, r + 0.015 * size, r - 0.02 * size, trim, metal=0.8, rough=0.4)
        for side in (-1, 1):
            box((2 * w, 0.03 * size, high), (x, side * (r + 0.002 * size), high / 2), color=trim, metal=0.8, rough=0.4, bevel=0.006 * size, name="band")
            for z in (0.12, 0.85):
                ball(0.035 * size, (x, side * (r + 0.017 * size), z * high), color=shade(trim, 0.35), metal=0.8, rough=0.35, detail=2, name="rivet")
    for a in (-1, 1):
        for b in (-1, 1):
            box((0.1 * size, 0.1 * size, 0.1 * size), (a * (wide / 2 - 0.035 * size), b * (r - 0.035 * size), 0.04 * size), color=trim, metal=0.8, rough=0.4, bevel=0.012 * size, name="corner")
        ring(0.08 * size, 0.025 * size, (a * (wide / 2 + 0.02 * size), 0, high * 0.6), (0, 90, 0), trim, metal=0.8, rough=0.4, name="handle")
    box((0.17 * size, 0.05 * size, 0.19 * size), (0, -r - 0.025 * size, high - 0.1 * size), color="#c9a24a", metal=0.85, rough=0.3, bevel=0.015 * size, name="lock")
    cylinder(0.02 * size, 0.02 * size, (0, -r - 0.05 * size, high - 0.085 * size), (90, 0, 0), "#1c1c1c", name="keyhole")
    box((0.016 * size, 0.02 * size, 0.05 * size), (0, -r - 0.05 * size, high - 0.115 * size), color="#1c1c1c", bevel=0, name="keyhole")
    if style == "treasure":
        ball((wide * 0.9, deep * 0.86, 0.42 * size), (0, 0, high - 0.1 * size), color="#c99a2e", metal=0.7, rough=0.4, lumpy=0.2, name="gold")
        for i in range(60):
            a, far = random.uniform(0, math.tau), math.sqrt(random.random())
            x, y = math.cos(a) * far * wide * 0.41, math.sin(a) * far * deep * 0.38
            cylinder(0.042 * size, 0.012 * size, (x, y, high - 0.1 * size + 0.215 * size * math.sqrt(max(0, 1 - far ** 2 * 0.8))), (random.uniform(-40, 40), random.uniform(-40, 40), 0),
                     random.choice(("#f0c040", "#e0ac34", "#f6d468")), sides=12, metal=0.8, rough=0.3, name="coin")
        for x, y, color in ((-0.25, -0.08, "#c22a3a"), (0.2, -0.12, "#2a6ac2"), (0.02, 0.05, "#2aa35a"), (0.33, 0.05, "#c22a3a")):
            ball(0.1 * size, (x * size, y * size, high + 0.1 * size), color=color, detail=1, rough=0.08, name="gem")


# For each builder: its colours (names and their hex codes), its styles (the first is the normal one) and other words for it
WOODS = {"oak": ("#9a6a3c", "#4b4e55"), "dark": ("#5d3f28", "#3d4046"), "pale": ("#c49a66", "#5c5f66"), "red": ("#8f4030", "#3d4046"),
         "gold": ("#7a4a2a", "#c9a24a")}
LEAVES = {"green": ("#6e5038", "#5f8f3a"), "dark": ("#4a4038", "#3f6e36"), "autumn": ("#574030", "#d27a2a"), "red": ("#574030", "#b0402c"),
          "pink": ("#4e3a36", "#eaa2bc"), "yellow": ("#6b4a30", "#d8b23c"), "swamp": ("#4f4a3c", "#76803c"), "purple": ("#4a3c48", "#8d62b8")}
# More dials than size, color and style: {dial: {choice: its value}}. The normal choice of each is in NORMAL.
TREE_DIALS = {"crooked": {"straight": 0.1, "slightly": 0.3, "crooked": 0.65, "twisted": 1.0},
              "age": {"young": 0.15, "grown": 0.5, "old": 0.8, "ancient": 1.0},
              "leaves": {"few": 0.35, "some": 0.6, "full": 0.85},
              "extras": {one: one for one in ("none", "moss", "mushrooms", "both", "fruit")}}
NORMAL = {"crooked": "slightly", "age": "grown", "leaves": "full", "extras": "none"}
STONES = {"grey": ("#868a8c", "#6f8f3e"), "brown": ("#94806a", "#7a8f3e"), "dark": ("#56595f", "#55763a"), "sand": ("#c9ab7c", "#93a04c"),
          "red": ("#9c6050", "#7a8f3e")}
KINDS = {
    "barrel": {"make": barrel, "colors": WOODS, "styles": ("closed", "open", "water", "apples"), "words": ("barrels", "cask", "keg")},
    "crate": {"make": crate, "colors": {"oak": ("#a3743f", "#7d5530"), "dark": ("#6a4a30", "#49321f"), "pale": ("#c9a06a", "#a37a4a"),
                                       "red": ("#9a4a38", "#6d3024")}, "styles": ("braced", "plain", "iron"), "words": ("crates", "box", "boxes")},
    "rock": {"make": rock, "colors": STONES, "styles": ("boulder", "mossy", "pile", "tall"), "words": ("rocks", "stone", "stones", "boulders")},
    "tree": {"make": tree, "colors": LEAVES, "styles": ("round", "tall", "birch", "willow", "dead"), "words": ("trees", "oak", "birches", "willows"),
             "dials": TREE_DIALS, "same": {"leafy": "round", "oak": "round", "bent": "crooked", "gnarled": "twisted", "mossy": "moss", "moss": "moss",
                                           "mushroom": "mushrooms", "toadstools": "mushrooms", "apple": "fruit", "apples": "fruit", "sapling": "young",
                                           "bare": "dead", "purple": "purple", "swampy": "swamp", "big": "big", "sparse": "few", "bushy": "full"}},
    "pine": {"make": pine, "colors": {"green": ("#5d4230", "#3f7a48"), "dark": ("#4a3626", "#2a5238"), "blue": ("#5d4a40", "#4a7c80"),
                                     "yellow": ("#5d4230", "#8f9a3c")}, "styles": ("full", "tall", "small", "snowy"),
             "words": ("pines", "fir", "firs", "spruce", "evergreen")},
    "fence": {"make": fence, "colors": {"oak": ("#94683e", "#74502f"), "dark": ("#5d4330", "#463122"), "white": ("#e4e2da", "#cfccc2"),
                                       "grey": ("#8c867c", "#706a62")}, "styles": ("rail", "picket", "broken"), "words": ("fences", "fencing")},
    "house": {"make": house, "colors": {"red": ("#a8452f", "#e6d8ba", "#5a3c26"), "blue": ("#45648c", "#e4e0d2", "#4d3826"),
                                       "thatch": ("#c8a154", "#dccca8", "#5d432c"), "grey": ("#5f656e", "#d4cdbc", "#463426"),
                                       "green": ("#4f7a50", "#e8dcc0", "#5a3c26")}, "styles": ("cottage", "tall", "hut"),
              "words": ("houses", "cottages", "home", "cabin", "huts")},
    "well": {"make": well, "colors": {"grey": ("#8d908f", "#7a5433", "#8f4a34"), "brown": ("#9c8870", "#6a4a30", "#7a5433"),
                                     "dark": ("#5d6066", "#4a3424", "#45505c"), "sand": ("#c9ab7c", "#8a6038", "#a8603c")},
             "styles": ("roofed", "open"), "words": ("wells",)},
    "sword": {"make": sword, "colors": {"steel": ("#dfe5ea", "#c9a24a", "#5a3524"), "dark": ("#5a5f6a", "#8a8f98", "#2a2a30"),
                                       "gold": ("#e6bf58", "#b8862c", "#6a2430"), "fire": ("#ff7a30", "#5a4438", "#3a2420"),
                                       "ice": ("#7fd4ff", "#b4c4d4", "#2c4a78")}, "styles": ("long", "short", "great", "curved", "stone"),
              "words": ("swords", "blade", "dagger", "greatsword", "longsword", "shortsword", "scimitar")},
    "chest": {"make": chest, "colors": WOODS, "styles": ("closed", "treasure", "open"), "words": ("chests",)},
}
SIZES = {"tiny": 0.5, "small": 0.75, "medium": 1.0, "big": 1.35, "huge": 1.8}
SAME = {"large": "big", "giant": "huge", "little": "small", "normal": "medium", "wooden": "oak", "brown": "oak", "light": "pale", "gray": "grey",
        "black": "dark", "orange": "autumn", "blossom": "pink", "cherry": "pink", "straw": "thatch", "thatched": "thatch", "moss": "mossy",
        "snow": "snowy", "golden": "gold", "flaming": "fire", "burning": "fire", "frozen": "ice", "icy": "ice", "silver": "steel", "iron": "steel",
        "simple": "plain", "full": "treasure", "closed": "closed", "empty": "open", "bare": "dead", "old": "broken", "standing": "tall",
        "greatsword": "great", "longsword": "long", "shortsword": "short", "dagger": "short", "scimitar": "curved", "huts": "hut",
        "apple": "apples", "blue": "blue", "slate": "grey", "metal": "iron", "purple": "pink"}
FILLER = set("a an the of with and in it its make made me please one some is be to for my please i want would like that this more now bands band "
             "roof wood blades leaves top on colour color coloured colored size sized looking style".split())


def understand(words, kind=None):
    """Read plain words. Returns (kind or None, {"size", "color", "style"} that were named, words it didn't know)."""
    left = re.findall(r"[a-z]+", words.lower())
    asked = kind
    if kind is None:                                      # "a chest of gold", "sword in the stone": the first one named counts
        for word in left:
            kind = next((k for k, about in KINDS.items() if word == k or word in about["words"]
                         or word in about["styles"] and word in ("hut", "cottage", "boulder", "birch", "willow")), None)
            if kind:
                break
        if kind in ("tree", "chest", "rock"):             # "a pine tree", "a treasure chest"
            kind = next((k for k in ("pine",) if k in left or any(w in left for w in KINDS[k]["words"])), kind)
    if kind is None:
        return None, {}, left
    about, found, strange = KINDS[kind], {}, []
    for word in left:
        same = {**SAME, **about.get("same", {})}
        options = [word] + ([same[word]] if word in same else [])
        known = False
        for option in options:
            for name, choices in (("size", SIZES), ("style", about["styles"]), ("color", about["colors"]), *about.get("dials", {}).items()):
                if option in choices and name not in found:
                    found[name], known = option, True
                    break
            if known:
                break
        own = asked is None and (word == kind or word in about["words"]) or word in (kind, "tree", "trees")
        if not known and not own and word not in FILLER:
            strange.append(word)
    return kind, found, strange


def change(recipe, words):
    """New options for something a builder made, or None if these words are more than the builder understands."""
    text, sizes = " ".join(re.findall(r"[a-z]+", words.lower())), list(SIZES)
    place = sizes.index(recipe["size"])
    for step, names in ((1, r"\b(bigger|larger)\b"), (-1, r"\b(smaller|littler)\b")):
        if re.search(names, text):
            place, text = max(0, min(len(sizes) - 1, place + step)), re.sub(names, " ", text)
    _, found, strange = understand(text, recipe["kind"])
    old = clean(recipe["kind"], recipe)
    new = {**old, "size": sizes[place], **found}
    return None if strange or new == old else new


def normal(kind):
    about = KINDS[kind]
    return {"size": "medium", "color": next(iter(about["colors"])), "style": about["styles"][0],
            **{dial: NORMAL[dial] for dial in about.get("dials", {})}}


def choices(kind):
    """Every dial of a builder and what it can be set to."""
    about = KINDS[kind]
    return {"size": list(SIZES), "color": list(about["colors"]), "style": list(about["styles"]),
            **{dial: list(values) for dial, values in about.get("dials", {}).items()}}


def clean(kind, options):
    """A complete set of options: anything missing or unknown (an older version's, or a mistake of the AI) becomes normal."""
    return {dial: options[dial] if options.get(dial) in allowed else normal(kind)[dial] for dial, allowed in choices(kind).items()}


# ---------- what the AI is told, and the shape its answer must have ----------
MEANING = """Pick the 3D model builder that makes what the user names. Set its dials to fit the mood of the words.
If none makes that thing, answer kind "none". A dragon is not a rock.

"""


def menu():
    """Short on purpose: a local AI reads it again for every wish, at about 17 words a second."""
    return MEANING + f"size: {' '.join(SIZES)}\n" + "\n".join(
        f"{kind}: " + "; ".join(f"{dial} {' '.join(values)}" for dial, values in choices(kind).items() if dial != "size") for kind in KINDS)


def answer_shape(kind=None):
    def one(name):
        dials = {"kind": {"type": "string", "enum": [name]}, **{d: {"type": "string", "enum": v} for d, v in choices(name).items()}}
        return {"type": "object", "properties": dials, "required": list(dials)}
    if kind:
        return one(kind)
    return {"anyOf": [one(name) for name in KINDS] + [{"type": "object", "properties": {"kind": {"type": "string", "enum": ["none"]}}, "required": ["kind"]}]}

def script(kind, size, color, style, seed, **dials):
    """The complete asset script: the builder itself and the line that calls it."""
    about = KINDS[kind]
    return (f"{inspect.getsource(about['make'])}\n\n"
            f"{kind}(size={SIZES[size]}, colors={about['colors'][color]}, style={style!r}, seed={seed}"
            + "".join(f", {dial}={about['dials'][dial][value]!r}" for dial, value in dials.items()) + ")\n")


def in_words(kind, size, color, style, seed=None, **dials):
    more = [f"{value} leaves" if dial == "leaves" else {"both": "moss and mushrooms"}.get(value, value)
            for dial, value in dials.items() if value != NORMAL[dial]]
    return " ".join(word for word in (size if size != "medium" else "", color, style, kind) if word) + (", " + ", ".join(more) if more else "")
