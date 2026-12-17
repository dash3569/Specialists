"""Easy building blocks for asset scripts. Runs inside Blender. Sizes are metres, angles are degrees, z is up.

`at` is always the MIDDLE of a part. Every function returns the Blender object.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

_paints = {}


def paint(color="#888888", rough=0.8, metal=0.0, glow=0.0):
    """A material. color is "#rrggbb"."""
    key = (color, rough, metal, glow)
    if key not in _paints:
        raw = [int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgba = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in raw] + [1]
        m = bpy.data.materials.new(f"paint {color}")
        m.use_nodes = True
        m.diffuse_color = rgba
        node = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for name, value in (("Base Color", rgba), ("Roughness", rough), ("Metallic", metal),
                            ("Emission Color", rgba), ("Emission Strength", glow)):
            node.inputs[name].default_value = value
        _paints[key] = m
    return _paints[key]


def shade(color, amount):
    """A lighter (amount 0.1) or darker (-0.1) colour."""
    parts = [int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, round(p * (1 + amount)))):02x}" for p in parts)


def _finish(bm, name, at, turn, color, rough, metal, glow, bevel=0.0, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.location = at
    thing.rotation_euler = [math.radians(a) for a in turn]
    mesh.materials.append(paint(color, rough, metal, glow))
    if smooth:
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(40))
    if bevel > 0:
        soft = thing.modifiers.new("soft edges", "BEVEL")
        soft.width, soft.segments, soft.limit_method = bevel, 2, "ANGLE"
    return thing


def mesh(points, faces, at=(0, 0, 0), turn=(0, 0, 0), color="#888888", rough=0.8, metal=0.0, glow=0.0, name="shape"):
    """Any shape: a list of (x, y, z) points and a list of faces (point numbers)."""
    bm = bmesh.new()
    made = [bm.verts.new(p) for p in points]
    for face in faces:
        bm.faces.new([made[i] for i in face])
    return _finish(bm, name, at, turn, color, rough, metal, glow, smooth=False)


def box(size=(1, 1, 1), at=(0, 0, 0), turn=(0, 0, 0), color="#888888", rough=0.8, metal=0.0, glow=0.0, bevel=0.01, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = [c * s for c, s in zip(v.co, size)]
    return _finish(bm, name, at, turn, color, rough, metal, glow, min(bevel, min(size) / 4))


def cylinder(radius=0.5, height=1, at=(0, 0, 0), turn=(0, 0, 0), color="#888888", top_radius=None, sides=24,
             rough=0.8, metal=0.0, glow=0.0, name="cylinder"):
    """Stands upright. top_radius makes it narrower or wider at the top; 0 makes a cone."""
    top = radius if top_radius is None else top_radius
    return lathe([(0, -height / 2), (radius, -height / 2), (top, height / 2), (0, height / 2)], at, turn, color, sides,
                 rough, metal, glow, name)


def cone(radius=0.5, height=1, at=(0, 0, 0), turn=(0, 0, 0), color="#888888", sides=24, rough=0.8, metal=0.0, glow=0.0, name="cone"):
    return cylinder(radius, height, at, turn, color, 0, sides, rough, metal, glow, name)


def ball(size=1, at=(0, 0, 0), turn=(0, 0, 0), color="#888888", lumpy=0.0, detail=3, rough=0.8, metal=0.0, glow=0.0,
         seed=1, name="ball"):
    """size: the width, or (x, y, z) widths. lumpy 0.1 to 0.5 makes rocks and leaves. Low detail looks chunky."""
    size = (size,) * 3 if isinstance(size, (int, float)) else size
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=max(1, min(5, int(detail))), radius=0.5)
    away = Vector((seed * 7.3, seed * 3.1, seed * 5.7))
    for v in bm.verts:
        v.co *= 1 + lumpy * noise.noise(v.co * 3.2 + away)
        v.co = [c * s for c, s in zip(v.co, size)]
    return _finish(bm, name, at, turn, color, rough, metal, glow, smooth=detail > 2)


def ring(radius=0.5, thick=0.05, at=(0, 0, 0), turn=(0, 0, 0), color="#888888", height=None, sides=32, rough=0.8,
         metal=0.0, glow=0.0, name="ring"):
    """Lies flat. Without height it is round like a doughnut; with height it is a flat band, like a hoop or a bracelet."""
    if height:
        inner, outer, h = radius - thick / 2, radius + thick / 2, height / 2
        outline = [(inner, -h), (outer, -h), (outer, h), (inner, h)]
    else:
        outline = [(radius + math.cos(a) * thick / 2, math.sin(a) * thick / 2) for a in [i * math.tau / 10 for i in range(10)]]
    return lathe(outline + outline[:1], at, turn, color, sides, rough, metal, glow, name)


def lathe(outline, at=(0, 0, 0), turn=(0, 0, 0), color="#888888", sides=24, rough=0.8, metal=0.0, glow=0.0, name="turned"):
    """A round shape like on a potter's wheel: outline is [(radius, z), ...] from the bottom to the top.

    Unlike the others, `at` is added to the outline's own heights, so at=(x, y, 0) keeps them as they are."""
    sides = max(3, int(sides))
    bm = bmesh.new()
    loops = []
    for radius, z in outline:
        if radius <= 1e-6:
            loops.append([bm.verts.new((0, 0, z))])
        else:
            loops.append([bm.verts.new((radius * math.cos(i * math.tau / sides), radius * math.sin(i * math.tau / sides), z))
                          for i in range(sides)])
    for low, high in zip(loops, loops[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            corners = [low[i % len(low)], low[j % len(low)], high[j % len(high)], high[i % len(high)]]
            corners = list(dict.fromkeys(corners))
            if len(corners) > 2:
                bm.faces.new(corners)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return _finish(bm, name, at, turn, color, rough, metal, glow)


def beam(start, end, thick=0.1, end_thick=None, color="#888888", sides=10, rough=0.8, metal=0.0, glow=0.0, name="beam"):
    """A round bar from one point to another: branches, legs, handles, ropes."""
    start, end = Vector(start), Vector(end)
    way = end - start
    thing = cylinder(thick / 2, max(way.length, 1e-4), (start + end) / 2, (0, 0, 0), color,
                     (thick if end_thick is None else end_thick) / 2, sides, rough, metal, glow, name)
    thing.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    return thing


def roof(size=(2, 2, 1), at=(0, 0, 0), turn=(0, 0, 0), color="#883322", rough=0.8, metal=0.0, glow=0.0, name="roof"):
    """A solid tent shape. The ridge runs along x."""
    x, y, z = (s / 2 for s in size)
    return mesh([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, 0, z), (x, 0, z)],
                [(3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], at, turn, color, rough, metal, glow, name)


def tube(points, radii, color, sides=12, flare=0.0, lobes=5, turn=0.0, name="wood", rough_bark=0.06):
    """A smooth, bending, tapering bar through all the points; flare spreads the first part out into roots."""
    pts = [Vector(p) for p in points]
    # more points, rounded corners
    fine, size_at = [], []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for k in range(4):
            t = k / 4
            fine.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            size_at.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    fine.append(pts[-1]); size_at.append(radii[-1])
    way = (fine[1] - fine[0]).normalized()
    side = way.orthogonal().normalized()
    verts, faces = [], []
    shift = Vector((turn * 3.1, turn * 7.7, 0))
    for i, p in enumerate(fine):
        new = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        side = (side - new * side.dot(new)).normalized()
        up = new.cross(side)
        far = (p - fine[0]).length
        for k in range(sides):
            a = k * math.tau / sides
            r = size_at[i] * (1 + rough_bark * (1 if k % 2 else -1) + 0.12 * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, far * 1.3)) + shift))
            if flare:
                low = max(0, 1 - far / (radii[0] * 4.5)) ** 2.2
                r *= 1 + flare * low * (0.55 + 0.75 * max(0, math.cos(lobes * a + turn)) ** 1.5)
            verts.append(p + side * math.cos(a) * r + up * math.sin(a) * r)
    n = sides
    for i in range(len(fine) - 1):
        for k in range(n):
            faces.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    faces += [tuple(range(n))[::-1], tuple(range(len(verts) - n, len(verts)))]
    thing = mesh([tuple(v) for v in verts], faces, color=color, rough=0.95, name=name)
    thing.data.shade_smooth()
    thing.data.set_sharp_from_angle(angle=math.radians(60))
    return thing


def foliage(clumps, color, leaf=0.15, thick=1.0, name="leaves", bright=1.0):
    """Real leaves around every clump (centre, (x, y, z) radii), lighter where the sun comes and darker below."""
    shades = [shade(color, (v - 0.5) * 0.8 * bright) for v in (0.0, 0.18, 0.36, 0.54, 0.72, 0.9)]
    low = min(c[2] - r[2] for c, r in clumps); high = max(c[2] + r[2] for c, r in clumps)
    verts, faces, kinds, normals = [], [], [], []
    for c, r in clumps:
        c = Vector(c)
        area = (r[0] * r[1] + r[0] * r[2] + r[1] * r[2]) / 3 * 12.5
        for _ in range(int(area / leaf ** 2 * 2.3 * thick)):
            z = random.uniform(-0.8, 1) ; a = random.uniform(0, math.tau); flat = math.sqrt(1 - z * z)
            d = Vector((math.cos(a) * flat, math.sin(a) * flat, z))
            bump = 1 + 0.22 * noise.noise(d * 2.3 + c * 1.7)
            p = c + Vector([d[i] * r[i] for i in range(3)]) * bump * random.uniform(0.8, 1.06)
            out = (d + Vector([random.uniform(-0.5, 0.5) for _ in range(3)])).normalized()
            along = out.cross(Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))).normalized()
            along = (along + Vector((0, 0, -0.35))).normalized()
            across = out.cross(along).normalized()
            s = leaf * random.uniform(0.75, 1.25)
            n = len(verts)
            verts += [p - along * s * 0.6, p + across * s * 0.36, p + along * s * 0.7, p - across * s * 0.36]
            turned = (verts[n + 1] - verts[n]).cross(verts[n + 2] - verts[n]).dot(d) < 0
            faces.append((n + 3, n + 2, n + 1, n) if turned else (n, n + 1, n + 2, n + 3))
            soft = (d * 0.7 + Vector((0, 0, 0.25)) + out * 0.4).normalized()
            normals += [soft] * 4
            light = 0.42 * (p.z - low) / max(high - low, 0.01) + 0.33 * (d.z * 0.5 + 0.5) + random.uniform(-0.12, 0.2) + 0.1
            kinds.append(max(0, min(5, int(light * 6.2))))
        ball((r[0] * 1.5, r[1] * 1.5, r[2] * 1.5), tuple(c), color=shades[1], lumpy=0.25, detail=3, seed=c.x * 3 + c.y, rough=1, name="shadow")
    data = bpy.data.meshes.new(name); data.from_pydata([tuple(v) for v in verts], [], faces)
    for one in shades:
        data.materials.append(paint(one, 0.75))
    data.polygons.foreach_set("material_index", kinds)
    data.shade_smooth()
    data.normals_split_custom_set_from_vertices([tuple(v) for v in normals])
    thing = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(thing)
    return thing


def flat_bottom(name):
    """Cut everything with this name off at the ground, so that rocks sit instead of balancing on a point."""
    for thing in bpy.context.scene.objects:
        if thing.name.split(".")[0] == name:
            for v in thing.data.vertices:
                v.co.z = max(v.co.z, -thing.location.z)


def around(count, radius):
    """For things in a circle: a list of (x, y, angle in degrees)."""
    return [(radius * math.cos(i * math.tau / count), radius * math.sin(i * math.tau / count), i * 360 / count)
            for i in range(count)]


EVERYTHING = {name: value for name, value in list(globals().items())
              if not name.startswith("_") and name not in ("bmesh", "noise")}
