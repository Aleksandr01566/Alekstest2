"""Render representative frames from the animated storyboard using Workbench."""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT / "output" / "rovno_povesit_animated.blend"
OUT = ROOT / "output" / "storyboard_frames"

def main():
    if not BLEND.exists():
        raise FileNotFoundError(BLEND)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.type = "SOLID"
    scene.display.shading.background_type = "WORLD"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    cameras = {
        "wide": bpy.data.objects["CAM_Main_Wide"],
        "face": bpy.data.objects["CAM_Character_Close"],
        "picture": bpy.data.objects["CAM_Picture_Insert"],
    }
    frames = [
        (1, "wide"), (120, "face"), (360, "picture"), (450, "wide"),
        (660, "wide"), (840, "wide"), (1080, "face"),
        (1260, "picture"), (1360, "wide"), (1440, "wide")
    ]
    for frame, camera_name in frames:
        scene.camera = cameras[camera_name]
        scene.frame_set(frame)
        path = OUT / ("frame_%04d.png" % frame)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.exists() or path.stat().st_size < 1000:
            raise RuntimeError("Missing storyboard frame: " + str(path))
    print("Verified %d storyboard frames" % len(frames))


if __name__ == "__main__":
    main()
