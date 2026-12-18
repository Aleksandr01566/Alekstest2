"""Import the supplied OBJ and build a simple studio preview.

Run this script from Blender's Scripting workspace.
Tested design target: Blender 4.x. The script deliberately keeps the
original source asset untouched.
"""
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "white_mesh.obj"
OUTPUT_DIR = ROOT / "output"
OUTPUT_BLEND = OUTPUT_DIR / "character_preview.blend"


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights):
        # Remove only unused datablocks from this generated preview scene.
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def import_obj(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Character OBJ not found: {path}")

    # Blender 4.0+ built-in OBJ importer.
    if hasattr(bpy.ops.wm, "obj_import"):
        bpy.ops.wm.obj_import(filepath=str(path))
    elif hasattr(bpy.ops.import_scene, "obj"):
        bpy.ops.import_scene.obj(filepath=str(path))
    else:
        raise RuntimeError("This Blender build has no OBJ importer enabled.")

    imported = [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]
    if not imported:
        imported = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not imported:
        raise RuntimeError("The OBJ importer did not produce any mesh objects.")
    return imported


def world_bounds(objects):
    points = []
    for obj in objects:
        for corner in obj.bound_box:
            points.append(obj.matrix_world @ Vector(corner))
    if not points:
        raise RuntimeError("Could not calculate character bounds.")
    minimum = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    maximum = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return minimum, maximum


def aim_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_material(name, color, roughness=0.65):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def add_area_light(name, location, energy, size, target):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim_at(obj, target)
    return obj


def build():
    if not MODEL.exists():
        raise FileNotFoundError(
            f"Expected model at {MODEL}. Keep white_mesh.obj in the repository root."
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()
    character = import_obj(MODEL)

    minimum, maximum = world_bounds(character)
    center = (minimum + maximum) * 0.5
    dimensions = maximum - minimum
    largest = max(dimensions.x, dimensions.y, dimensions.z, 1.0)

    # Keep the source geometry intact; only place the imported collection sensibly.
    for obj in character:
        obj.location -= center

    floor_z = -max(dimensions.z * 0.5, 0.5) - largest * 0.08
    bpy.ops.mesh.primitive_plane_add(size=largest * 8, location=(0, 0, floor_z))
    floor = bpy.context.object
    floor.name = "Preview_Floor"
    floor.data.materials.append(make_material("Studio_Floor", (0.055, 0.075, 0.11)))

    target = (0.0, 0.0, 0.0)
    add_area_light("Key_Light", (largest * 1.5, -largest * 2.0, largest * 2.0),
                   1800, largest * 1.4, target)
    add_area_light("Fill_Light", (-largest * 1.8, -largest, largest * 0.8),
                   900, largest * 1.8, target)
    add_area_light("Rim_Light", (0, largest * 1.8, largest * 1.6),
                   2200, largest * 1.2, target)

    camera_data = bpy.data.cameras.new("Preview_Camera")
    camera = bpy.data.objects.new("Preview_Camera", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = (largest * 2.2, -largest * 3.2, largest * 1.5)
    aim_at(camera, target)
    camera_data.lens = 50
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUTPUT_DIR / "character_preview.png")
    scene.render.film_transparent = False

    world = scene.world or bpy.data.worlds.new("Studio_World")
    scene.world = world
    world.color = (0.12, 0.12, 0.12)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
    print(f"Preview scene saved: {OUTPUT_BLEND}")
    print(f"Imported mesh objects: {len(character)}")
    print(f"Original bounds: {tuple(round(v, 3) for v in dimensions)}")


if __name__ == "__main__":
    build()
