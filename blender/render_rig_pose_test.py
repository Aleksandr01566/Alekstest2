"""Render simple pose tests to inspect the first-pass character skin weights."""
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT / "output" / "character_rig_test.blend"
OUT = ROOT / "output" / "rig_pose_tests"


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def clear_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def main():
    if not BLEND.exists():
        raise FileNotFoundError(BLEND)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    rig = bpy.data.objects.get("CHARACTER_RIG")
    mesh = bpy.data.objects.get("CHARACTER_MESH__working_copy")
    if rig is None or mesh is None:
        raise RuntimeError("Rig or character mesh missing from rig test blend")

    if not mesh.data.materials:
        clay = bpy.data.materials.new("Pose_Test_Clay")
        clay.diffuse_color = (0.62, 0.66, 0.72, 1)
        mesh.data.materials.append(clay)
    for poly in mesh.data.polygons:
        poly.use_smooth = True

    bpy.ops.object.camera_add(location=(0, -4.5, 0.08))
    cam = bpy.context.object
    cam.name = "Rig_Pose_Test_Camera"
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.25
    aim(cam, (0, 0, 0))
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
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    poses = {
        "neutral": {},
        "reach_left_x": {"upper_arm.L": (0.75, 0, 0), "forearm.L": (-0.35, 0, 0)},
        "reach_left_z": {"upper_arm.L": (0, 0, 0.75), "forearm.L": (0, 0, -0.35)},
        "reach_forward_z": {"upper_arm.L": (0, 0, 0.85), "forearm.L": (0, 0, -0.45)},
        "both_arms_z": {"upper_arm.L": (0, 0, 0.65), "upper_arm.R": (0, 0, -0.65)},
    }
    for name, rotations in poses.items():
        clear_pose(rig)
        rig.rotation_euler[2] = 3.14159265 if name == "reach_forward_z" else 0.0
        if name == "reach_forward_z":
            cam.location = (0, 4.5, 0.08)
        else:
            cam.location = (0, -4.5, 0.08)
        aim(cam, (0, 0, 0))
        for bone_name, rotation in rotations.items():
            rig.pose.bones[bone_name].rotation_euler = rotation
        scene.frame_set(1)
        scene.render.filepath = str(OUT / (name + ".png"))
        bpy.ops.render.render(write_still=True)
        path = OUT / (name + ".png")
        if not path.exists() or path.stat().st_size < 1000:
            raise RuntimeError("Missing pose test render: " + str(path))

    print("Verified pose tests:", ", ".join(sorted(p.name for p in OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
