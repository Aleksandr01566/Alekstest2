"""Procedural first-pass set and storyboard block for "Ровно повесить".
Blender 4.x. Run from the repository root or Blender's Text Editor.
This creates a stylized living room, picture, lighting, cameras and timeline beats.
The source OBJ is imported unchanged; character rigging is a separate stage.
"""
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "white_mesh.obj"
RIG_BLEND = ROOT / "output" / "character_rig_test.blend"
OUT = ROOT / "output"
BLEND = OUT / "rovno_povesit_blockout.blend"
FPS = 24
DURATION = 60


def mat(name, color, rough=0.7, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    return m


def cube(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("Soft_edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new("Weighted_normals", "WEIGHTED_NORMAL")
    return o


def uv_sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, loc, energy, size, color, target):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.shape, d.size, d.color = energy, "DISK", size, color
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    aim(o, target)
    return o


def assign_character_materials(mesh):
    palette = [
        mat("CHAR_Hair_Deep", (0.025, 0.035, 0.055), 0.48),
        mat("CHAR_Hair_Green_Accent", (0.045, 0.30, 0.16), 0.5),
        mat("CHAR_Face_Skin", (0.68, 0.36, 0.24), 0.62),
        mat("CHAR_Hoodie_Mustard", (0.88, 0.56, 0.055), 0.78),
        mat("CHAR_Denim_Blue", (0.075, 0.18, 0.36), 0.82),
        mat("CHAR_Limb_Skin", (0.66, 0.34, 0.23), 0.68),
        mat("CHAR_Glove_Dark", (0.035, 0.045, 0.055), 0.65),
        mat("CHAR_Shoe_Red", (0.62, 0.045, 0.055), 0.48),
        mat("CHAR_Shoe_Green", (0.06, 0.34, 0.16), 0.48),
        mat("CHAR_Sole_Ivory", (0.78, 0.73, 0.62), 0.7),
    ]
    mesh.data.materials.clear()
    for material in palette:
        mesh.data.materials.append(material)

    for poly in mesh.data.polygons:
        p = poly.center
        x, y, z = p.x, p.y, p.z
        ax = abs(x)
        if z < -0.835:
            index = 9
        elif z < -0.77:
            index = 7 if x < 0 else 8
        elif z < -0.47:
            index = 5
        elif z < -0.14 and ax < 0.34:
            index = 4
        elif z < -0.14 and ax >= 0.34:
            index = 6 if z > -0.30 else 5
        elif z < 0.43:
            index = 3
        elif z < 0.68 and y < -0.19 and ax < 0.16:
            index = 2
        elif z > 0.65 and x > 0.12 and y < 0.05:
            index = 1
        else:
            index = 0
        poly.material_index = index
        poly.use_smooth = True


def import_character():
    # Prefer the validated rig generated earlier in the CI pipeline.
    if RIG_BLEND.exists():
        wanted = {"CHARACTER_RIG", "CHARACTER_MESH__working_copy"}
        with bpy.data.libraries.load(str(RIG_BLEND), link=False) as (data_from, data_to):
            data_to.objects = [name for name in data_from.objects if name in wanted]
        imported = [obj for obj in data_to.objects if obj is not None]
        for obj in imported:
            bpy.context.collection.objects.link(obj)
        rigs = [obj for obj in imported if obj.type == "ARMATURE"]
        if len(rigs) != 1:
            raise RuntimeError("Rig file did not contain exactly one armature")
        rig = rigs[0]
        character_meshes = [obj for obj in imported if obj.type == "MESH"]
        if len(character_meshes) != 1:
            raise RuntimeError("Rig file did not contain exactly one character mesh")
        assign_character_materials(character_meshes[0])
        rig.location = (0.90, -2.75, 0.87)
        rig["pipeline_note"] = "First-pass deform rig with automatic weights; production deformation review pending."
        return rig

    # Fallback for local runs where the rig test has not yet been generated.
    if not MODEL.exists():
        raise FileNotFoundError(f"Missing character model: {MODEL}")
    if hasattr(bpy.ops.wm, "obj_import"):
        bpy.ops.wm.obj_import(filepath=str(MODEL))
    else:
        bpy.ops.import_scene.obj(filepath=str(MODEL))
    meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("OBJ import produced no mesh objects")
    for obj in meshes:
        assign_character_materials(obj)
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (lo + hi) * 0.5
    height = max(hi.z - lo.z, 1e-5)
    root = bpy.data.objects.new("CHARACTER_ROOT__rig_pending", None)
    bpy.context.collection.objects.link(root)
    factor = 1.7 / height
    for obj in meshes:
        world_matrix = obj.matrix_world.copy()
        for vertex in obj.data.vertices:
            vertex.co = (world_matrix @ vertex.co - center) * factor
        obj.matrix_world = Matrix.Identity(4)
        obj.parent = root
    root.location = (0.90, -2.75, 0.87)
    root["pipeline_note"] = "Fallback imported mesh; validated rig file was not found."
    return root


def build():
    OUT.mkdir(exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    wall = mat("Wall__warm_cream", (0.72, 0.62, 0.48))
    side = mat("Wall__muted_sage", (0.25, 0.38, 0.34))
    floor_m = mat("Floor__honey_oak", (0.32, 0.17, 0.085))
    trim = mat("Trim__ivory", (0.88, 0.81, 0.68))
    sofa_m = mat("Sofa__terracotta", (0.48, 0.16, 0.105))
    dark = mat("Metal__dark_bronze", (0.12, 0.09, 0.065), 0.3, 0.65)
    canvas = mat("Canvas__soft_blue", (0.22, 0.42, 0.56))
    gold = mat("Frame__brushed_gold", (0.55, 0.34, 0.11), 0.28, 0.65)
    green = mat("Plant__leaf", (0.12, 0.30, 0.17))
    ceramic = mat("Ceramic__warm_white", (0.83, 0.76, 0.62))

    # Room shell: open front for camera, with architectural trim and a cozy palette.
    floor = cube("ROOM_Floor", (0, 0, -0.12), (8, 7, 0.24), floor_m, 0.04)
    back = cube("ROOM_Back_Wall", (0, 3.35, 2.0), (8, 0.22, 4), wall, 0.035)
    left = cube("ROOM_Left_Wall", (-3.9, 0, 2), (0.2, 6.7, 4), side, 0.03)
    right = cube("ROOM_Right_Wall", (3.9, 0, 2), (0.2, 6.7, 4), wall, 0.03)
    for x in (-3.55, 3.55):
        cube("Baseboard", (x, 3.20, 0.12), (0.12, 0.12, 0.24), trim, 0.02)
    cube("Back_Baseboard", (0, 3.20, 0.12), (7.7, 0.12, 0.24), trim, 0.02)
    cube("Ceiling_Cornice", (0, 3.18, 3.88), (7.8, 0.16, 0.18), trim, 0.025)

    # Feature picture on the back wall; the slight initial tilt is the story's visual hook.
    frame = cube("PICTURE_Gold_Frame", (0.75, 3.12, 2.35), (1.35, 0.12, 1.75), gold, 0.055)
    art = cube("PICTURE_Canvas", (0.75, 3.045, 2.35), (1.16, 0.025, 1.56), canvas, 0.008)
    frame.rotation_euler[1] = 0.10
    art.rotation_euler[1] = 0.10
    # Small abstract landscape on canvas.
    uv_sphere("Painting_Sun", (0.48, 3.012, 2.72), (0.20, 0.025, 0.20), gold)
    hill = cube("Painting_Hill", (0.82, 3.008, 2.05), (0.82, 0.02, 0.28), green, 0.08)

    # Furniture, deliberately designed as clean stylized shapes.
    cube("SOFA_Base", (-0.9, -0.45, 0.42), (2.65, 1.0, 0.48), sofa_m, 0.18)
    cube("SOFA_Back", (-0.9, 0.02, 0.98), (2.65, 0.28, 1.05), sofa_m, 0.16)
    for x in (-1.85, -0.9, 0.05):
        cube("SOFA_Cushion", (x, -0.56, 0.73), (0.84, 0.72, 0.22), mat("Cushion_" + str(x), (0.72, 0.42, 0.25)), 0.10)
    cube("COFFEE_Table_Top", (-0.55, -2.05, 0.52), (2.0, 0.95, 0.14), floor_m, 0.10)
    for x in (-1.35, 0.25):
        for y in (-2.35, -1.75):
            cube("Coffee_Table_Leg", (x, y, 0.25), (0.10, 0.10, 0.5), dark, 0.025)
    cube("RUG", (-0.5, -1.65, 0.015), (3.6, 2.1, 0.035), mat("Rug__dusty_blue", (0.13, 0.23, 0.28)), 0.04)

    # Sideboard and decor.
    cube("SIDEBOARD", (2.55, 1.85, 0.62), (1.65, 0.65, 1.15), floor_m, 0.07)
    for z in (0.42, 0.72):
        for x in (2.1, 2.55, 3.0):
            uv_sphere("Drawer_Knob", (x, 1.505, z), (0.035, 0.025, 0.035), gold)
    cube("LAMP_Stem", (2.6, 1.75, 1.65), (0.055, 0.055, 0.85), dark, 0.02)
    uv_sphere("LAMP_Shade", (2.6, 1.75, 2.12), (0.32, 0.25, 0.22), ceramic)

    # Potted plant in the left corner.
    uv_sphere("PLANT_Pot", (-3.0, 1.8, 0.34), (0.34, 0.34, 0.34), ceramic)
    for i, (dx, dz) in enumerate(((-0.25, 0.45), (0.0, 0.65), (0.25, 0.5), (-0.12, 0.9), (0.18, 0.95))):
        leaf = uv_sphere("PLANT_Leaf_%02d" % i, (-3.0 + dx, 1.8, 0.55 + dz), (0.13, 0.10, 0.32), green)
        leaf.rotation_euler[1] = dx * 1.8

    character = import_character()

    # Camera and cinematic lighting.
    bpy.ops.object.camera_add(location=(0.0, -11.8, 5.0))
    camera = bpy.context.object
    camera.name = "CAM_Main_Wide"
    aim(camera, (0, 0.65, 1.55))
    camera.data.lens = 42
    bpy.context.scene.camera = camera
    area("LIGHT_Key_Softbox", (-3.5, -3.0, 6.0), 950, 5.0, (1.0, 0.78, 0.58), (0, 1, 1))
    area("LIGHT_Fill", (4.0, -2.0, 4.0), 650, 4.0, (0.68, 0.82, 1.0), (0, 1, 1))
    area("LIGHT_Back_Rim", (0, 2.2, 5.5), 1100, 3.0, (1.0, 0.86, 0.68), (0, 0, 1))
    area("LIGHT_Lamp_Glow", (2.6, 1.5, 2.5), 90, 1.0, (1.0, 0.58, 0.25), (2.6, 1.5, 0))

    # Block the main gag beats as timeline markers. Character acting is added after rig validation.
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 50  # fast previs; final render preset is a later stage
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FPS * DURATION
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.filepath = str(OUT / "rovno_povesit_preview.mp4")
    scene.world.color = (0.12, 0.12, 0.12)
    for frame_no, label in [
        (1, "01 — Establish crooked picture"),
        (120, "02 — Character notices"),
        (300, "03 — First attempt: adjust picture"),
        (480, "04 — Tilts the wall"),
        (660, "05 — Tilts the house"),
        (840, "06 — Tilts the planet"),
        (1080, "07 — Picture finally level; everyone floats"),
        (1260, "08 — Nail falls out; picture drops"),
        (1440, "09 — End gag / hold"),
    ]:
        scene.timeline_markers.new(label, frame=frame_no)

    # A gentle camera push-in for previs, with clear keyframes for later refinement.
    camera.data.lens = 42
    camera.data.keyframe_insert(data_path="lens", frame=1)
    camera.data.lens = 48
    camera.data.keyframe_insert(data_path="lens", frame=300)
    camera.data.lens = 42
    camera.data.keyframe_insert(data_path="lens", frame=1440)

    scene.view_settings.view_transform = "AgX"
    scene["project_title"] = "Ровно повесить"
    scene["stage"] = "procedural environment and rigged character blockout; acting animation pending"
    scene["next_steps"] = "review automatic skin weights, animate acting and picture gag, build planet/space sequence, final lighting, render and sound"
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print("Saved:", BLEND)
    print("Character root:", character.name)
    print("Timeline markers:", len(scene.timeline_markers))


if __name__ == "__main__":
    build()
