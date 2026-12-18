"""Render four diagnostic views of the supplied character after Y-up -> Z-up conversion.
Run: blender --background --python blender/render_character_turntable.py
"""
from pathlib import Path
import math
import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "white_mesh.obj"
OUT = ROOT / "output" / "character_turntable"


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build():
    if not MODEL.exists():
        raise FileNotFoundError(MODEL)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    if hasattr(bpy.ops.wm, "obj_import"):
        bpy.ops.wm.obj_import(filepath=str(MODEL))
    else:
        bpy.ops.import_scene.obj(filepath=str(MODEL))
    meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("No mesh imported")

    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    center = (lo + hi) * 0.5
    for obj in meshes:
        world = obj.matrix_world.copy()
        for v in obj.data.vertices:
            v.co = world @ v.co - center
        obj.matrix_world = Matrix.Identity(4)
        obj.data.materials.clear()
        clay = bpy.data.materials.get("Diagnostic_Clay") or bpy.data.materials.new("Diagnostic_Clay")
        clay.diffuse_color = (0.48, 0.52, 0.58, 1)
        clay.use_nodes = True
        bsdf = clay.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.48, 0.52, 0.58, 1)
            bsdf.inputs["Roughness"].default_value = 0.72
        obj.data.materials.append(clay)
        for poly in obj.data.polygons:
            poly.use_smooth = True

    # Ground plane and neutral studio.
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.99))
    floor = bpy.context.object
    floor.name = "Diagnostic_Ground"
    floor_mat = bpy.data.materials.new("Ground")
    floor_mat.diffuse_color = (0.055, 0.065, 0.08, 1)
    floor_mat.use_nodes = True
    floor_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.055, 0.065, 0.08, 1)
    floor.data.materials.append(floor_mat)

    for name, loc, energy, size in [
        ("Key", (3, -4, 5), 1500, 4),
        ("Fill", (-4, -2, 2.5), 900, 3),
        ("Rim", (0, 3, 4), 1700, 3),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.shape, data.size = energy, "DISK", size
        lamp = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(lamp)
        lamp.location = loc
        aim(lamp, (0, 0, 0))

    cam_data = bpy.data.cameras.new("Diagnostic_Camera")
    cam = bpy.data.objects.new("Diagnostic_Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.65
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.type = "SOLID"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.62, 0.66, 0.72)
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.12, 0.12, 0.12)
    scene.view_settings.view_transform = "AgX"

    target = (0, 0, 0)
    views = {
        "front": (0, -4.5, 0.15),
        "right": (4.5, 0, 0.15),
        "back": (0, 4.5, 0.15),
        "left": (-4.5, 0, 0.15),
    }
    for label, location in views.items():
        cam.location = location
        aim(cam, target)
        scene.render.filepath = str(OUT / f"{label}.png")
        bpy.ops.render.render(write_still=True)

    expected = [OUT / f"{label}.png" for label in views]
    missing = [str(path) for path in expected if not path.exists() or path.stat().st_size < 1000]
    if missing:
        raise RuntimeError("Missing or empty diagnostic renders: " + ", ".join(missing))
    print("Rendered and verified diagnostic views:", ", ".join(str(p) for p in expected))


if __name__ == "__main__":
    build()
