"""Create the first animated 60-second storyboard pass for Ровно повесить."""
from pathlib import Path
import math
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
SOURCE = OUT / "rovno_povesit_blockout.blend"
DEST = OUT / "rovno_povesit_animated.blend"


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_camera(name, location, target, lens):
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(cam)
    cam.location = location
    data.lens = lens
    aim(cam, target)
    return cam


def key_rotation(obj, axis, keys):
    for frame, value in keys:
        obj.rotation_euler[axis] = value
        obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=frame)


def key_location(obj, axis, keys):
    for frame, value in keys:
        obj.location[axis] = value
        obj.keyframe_insert(data_path="location", index=axis, frame=frame)


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 1440
    scene.render.fps = 24

    rig = bpy.data.objects.get("CHARACTER_RIG")
    if rig is None:
        raise RuntimeError("Validated CHARACTER_RIG not found in blockout")
    mesh = bpy.data.objects.get("CHARACTER_MESH__working_copy")
    if mesh is None:
        raise RuntimeError("Rigged character mesh not found")

    # The character faces the crooked picture on the back wall.
    rig.rotation_euler[2] = math.pi
    rig.keyframe_insert(data_path="rotation_euler", index=2, frame=1)
    rig.keyframe_insert(data_path="rotation_euler", index=2, frame=1440)

    # A pivot keeps the frame, canvas and artwork aligned as one prop.
    picture_names = {"PICTURE_Gold_Frame", "PICTURE_Canvas", "Painting_Sun", "Painting_Hill"}
    picture_objects = [o for o in scene.objects if o.name in picture_names]
    picture_pivot = bpy.data.objects.new("PICTURE_PIVOT", None)
    scene.collection.objects.link(picture_pivot)
    picture_pivot.location = (0.75, 3.12, 2.35)
    for obj in picture_objects:
        world = obj.matrix_world.copy()
        obj.parent = picture_pivot
        obj.matrix_world = world

    # A small nail is the final physical punchline.
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.014, depth=0.18, location=(0.75, 3.00, 3.24))
    nail = bpy.context.object
    nail.name = "PICTURE_Nail"
    nail.rotation_euler[0] = math.pi / 2
    nail_mat = bpy.data.materials.new("Nail__dark_steel")
    nail_mat.diffuse_color = (0.12, 0.13, 0.15, 1)
    nail_mat.use_nodes = True
    nail_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.12, 0.13, 0.15, 1)
    nail_mat.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = 0.72
    nail.data.materials.append(nail_mat)
    nail_world = nail.matrix_world.copy()
    nail.parent = picture_pivot
    nail.matrix_world = nail_world

    # Parent the set to a single pivot; leave cameras and lights independent.
    set_root = bpy.data.objects.new("SET_ROOT__animated", None)
    scene.collection.objects.link(set_root)
    excluded = {rig, set_root}
    for obj in list(scene.objects):
        if obj in excluded or obj.type in {"CAMERA", "LIGHT"}:
            continue
        if obj.parent is not None:
            continue
        world = obj.matrix_world.copy()
        obj.parent = set_root
        obj.matrix_world = world

    # New coverage cameras: a face close-up and a picture insert.
    face_cam = add_camera("CAM_Character_Close", (0.9, 0.65, 1.95), (0.9, -2.75, 1.55), 58)
    picture_cam = add_camera("CAM_Picture_Insert", (0.75, 0.0, 2.35), (0.75, 3.12, 2.35), 42)
    # The face camera rides with the room; the picture insert follows the picture as it falls.
    face_world = face_cam.matrix_world.copy()
    face_cam.parent = set_root
    face_cam.matrix_world = face_world
    picture_world = picture_cam.matrix_world.copy()
    picture_cam.parent = picture_pivot
    picture_cam.matrix_world = picture_world

    main_cam = bpy.data.objects.get("CAM_Main_Wide")
    if main_cam is None:
        raise RuntimeError("Main wide camera not found")
    scene.camera = main_cam

    # Character acting: notice, reach, correct, recoil, then float.
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.keyframe_insert(data_path="rotation_euler", frame=1)
        pb.keyframe_insert(data_path="rotation_euler", frame=1440)

    head = rig.pose.bones["head"]
    for frame, angle in [(1, 0.0), (120, 0.10), (180, -0.08), (240, 0.0), (1080, 0.12), (1160, -0.18), (1260, 0.0), (1440, 0.0)]:
        head.rotation_euler[1] = angle
        head.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)

    upper = rig.pose.bones["upper_arm.L"]
    fore = rig.pose.bones["forearm.L"]
    for frame, angle in [(1, 0.0), (300, 0.0), (350, 0.82), (405, 0.95), (450, 0.0), (1440, 0.0)]:
        upper.rotation_euler[0] = angle
        upper.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)
    for frame, angle in [(1, 0.0), (300, 0.0), (350, -0.38), (405, -0.50), (450, 0.0), (1440, 0.0)]:
        fore.rotation_euler[0] = angle
        fore.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)

    # The picture is corrected briefly, then the whole room starts to tilt.
    key_rotation(picture_pivot, 1, [(1, 0.10), (300, 0.10), (405, 0.0), (450, 0.0), (840, 0.0), (1080, 0.0), (1260, 0.0), (1300, 0.65), (1360, 1.10), (1440, 1.10)])
    key_location(picture_pivot, 2, [(1, 0.0), (1260, 0.0), (1300, -0.55), (1360, -2.0), (1440, -2.2)])
    key_rotation(set_root, 1, [(1, 0.0), (480, 0.0), (540, 0.10), (660, 0.28), (840, 0.82), (1080, 1.45), (1200, 1.45), (1440, 1.45)])

    # The character follows the room tilt, then drifts free in the final gag.
    key_rotation(rig, 1, [(1, 0.0), (480, 0.0), (540, 0.10), (660, 0.28), (840, 0.82), (1080, 1.45), (1200, 1.45), (1440, 1.45)])
    key_location(rig, 2, [(1, 0.87), (1080, 0.87), (1140, 1.05), (1200, 1.32), (1260, 1.45), (1440, 1.45)])
    key_location(nail, 2, [(1, nail.location.z), (1260, nail.location.z), (1290, nail.location.z - 0.55), (1320, nail.location.z - 1.15)])

    # Cinematic coverage with camera-bound timeline markers.
    for marker in list(scene.timeline_markers):
        scene.timeline_markers.remove(marker)
    coverage = [
        (1, "01 — Wide: crooked picture", main_cam),
        (120, "02 — Close: character notices", face_cam),
        (300, "03 — Insert: hand and picture", picture_cam),
        (450, "04 — Wide: first correction", main_cam),
        (480, "05 — The wall begins to tilt", main_cam),
        (660, "06 — The house follows", main_cam),
        (840, "07 — The world tips", main_cam),
        (1080, "08 — Weightlessness", face_cam),
        (1260, "09 — The nail gives way", picture_cam),
        (1360, "10 — The picture drops", main_cam),
        (1440, "11 — Final hold", main_cam),
    ]
    for frame, label, camera in coverage:
        marker = scene.timeline_markers.new(label, frame=frame)
        marker.camera = camera

    # Keep the animated master ready for final-quality rendering.
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.filepath = str(OUT / "rovno_povesit_final.mp4")
    scene.view_settings.view_transform = "AgX"
    scene["stage"] = "60-second animated storyboard pass; pose and timing review required before final render"
    scene["duration_seconds"] = 60
    scene["frame_rate"] = 24
    scene["story_note"] = "Character faces the picture; one-arm reach, brief correction, room tilt, floating gag, falling nail and picture."
    for action in bpy.data.actions:
        for fcurve in action.fcurves:
            for key in fcurve.keyframe_points:
                key.interpolation = "BEZIER"
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST))
    print("Saved animated master:", DEST)
    print("Camera cuts:", len(coverage), "Frame range:", scene.frame_start, scene.frame_end)


if __name__ == "__main__":
    main()
