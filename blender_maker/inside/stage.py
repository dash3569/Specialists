"""Runs inside Blender, in the locked box: builds asset.py, checks it, takes two pictures and saves the files.

    blender -b --factory-startup -P stage.py -- FOLDER        (FOLDER holds asset.py)
"""
import math
import os
import sys
import traceback

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

FOLDER = sys.argv[sys.argv.index("--") + 1]
SIZE = 560


def stop(words):
    print("\nPROBLEM_START\n" + words.strip() + "\nPROBLEM_END", flush=True)
    sys.stdout.flush()
    os._exit(3)


def corners(things):
    bpy.context.view_layer.update()
    return [thing.matrix_world @ Vector(c) for thing in things for c in thing.bound_box]


def build():
    path = os.path.join(FOLDER, "asset.py")
    source = open(path).read()
    try:
        exec(compile(source, "asset.py", "exec"), {"__name__": "__main__", **kit.EVERYTHING})
    except BaseException as e:                  # also when the script calls exit()
        lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == "asset.py"]
        line = lines[-1] if lines else getattr(e, "lineno", None)
        words = f"{type(e).__name__}: {e}"
        if line:
            words += f"\nin line {line}: {source.splitlines()[line - 1].strip() if line <= source.count(chr(10)) + 1 else ''}"
        stop(words)


def look_at(camera, way, points):
    """Turn the camera, then move it and zoom so that everything fits."""
    camera.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    turn = camera.matrix_world.to_3x3()
    right, up = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0))
    xs, ys = [p.dot(right) for p in points], [p.dot(up) for p in points]
    reach = max((p.length for p in points), default=1)
    camera.location = right * (max(xs) + min(xs)) / 2 + up * (max(ys) + min(ys)) / 2 + way * (reach * 3 + 5)
    camera.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.2
    camera.data.clip_end = reach * 8 + 20


def main():
    for thing in list(bpy.data.objects):
        bpy.data.objects.remove(thing)
    build()
    scene = bpy.context.scene
    for thing in list(bpy.data.objects):        # its own lights and cameras would spoil the matching pictures
        if thing.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(thing)
    things = [t for t in scene.objects if t.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")]
    if not things:
        stop("The script ran but made nothing to see.")
    points = corners(things)
    if not all(math.isfinite(c) for p in points for c in p):
        stop("Some parts have impossible sizes or places.")
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    size = high - low
    if max(size) < 0.01 or max(size) > 200:
        stop(f"The whole thing is {max(size):.4g} metres big. Use real sizes in metres.")
    shift = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))     # stand it on the ground, in the middle
    for thing in scene.objects:
        if thing.parent is None:
            thing.matrix_world.translation -= shift
    points = corners(things)

    group = bpy.data.objects.new("asset", None)
    scene.collection.objects.link(group)
    for thing in things:
        if thing.parent is None:
            thing.parent = group
    bpy.ops.object.select_all(action="DESELECT")
    for thing in [group, *things]:
        thing.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(FOLDER, "asset.glb"), use_selection=True, export_apply=True)

    # The same camera and light for every asset, so that they all match
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = "ORTHO"
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.2, 0.12, (1, 0.95, 0.86)
    sun.rotation_euler = [math.radians(a) for a in (48, 8, -20)]
    for thing in (camera, sun):
        scene.collection.objects.link(thing)
    scene.camera = camera
    scene.world = scene.world or bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    sky = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if sky:
        sky.inputs[0].default_value, sky.inputs[1].default_value = (0.55, 0.66, 0.85, 1), 0.7
    scene.view_settings.view_transform = "Standard"
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 40, True
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    front, back = Vector((1, -1, 0.82)).normalized(), Vector((-1, 1, 0.82)).normalized()
    look_at(camera, front, points)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FOLDER, "asset.blend"))

    bpy.ops.mesh.primitive_plane_add(size=max(size) * 60, location=(0, 0, -0.001))       # only for the pictures
    bpy.context.object.data.materials.append(kit.paint("#7d8577", 1.0))
    for way, name in ((front, "view.png"), (back, "back.png")):
        look_at(camera, way, points)
        scene.render.filepath = os.path.join(FOLDER, name)
        bpy.ops.render.render(write_still=True)
    faces = sum(len(t.data.polygons) for t in things if t.type == "MESH")
    print(f"\nMADE {len(things)} parts, {faces} faces, {size.x:.2f} x {size.y:.2f} x {size.z:.2f} metres (wide, deep, high)", flush=True)


try:
    main()
except Exception:
    stop(traceback.format_exc()[-1500:])
