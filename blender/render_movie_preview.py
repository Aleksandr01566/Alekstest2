"""Render a 60-second 12 fps Workbench animatic frame sequence."""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT / "output" / "rovno_povesit_animated.blend"
OUT = ROOT / "output" / "movie_frames"


def camera_for(frame):
    if frame < 120:
        return "CAM_Main_Wide"
    if frame < 300:
        return "CAM_Character_Close"
    if frame < 450:
        return "CAM_Picture_Insert"
    if frame < 1080:
        return "CAM_Main_Wide"
    if frame < 1260:
        return "CAM_Character_Close"
    if frame < 1360:
        return "CAM_Picture_Insert"
    return "CAM_Main_Wide"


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
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 20

    frames = range(1, 1440, 2)  # 720 frames at 12 fps = 60 seconds
    for index, frame in enumerate(frames, start=1):
        scene.frame_set(frame)
        scene.camera = bpy.data.objects[camera_for(frame)]
        scene.render.filepath = str(OUT / ("frame_%04d.png" % index))
        bpy.ops.render.render(write_still=True)
        if index % 60 == 0:
            print("Rendered %d / 720 animatic frames" % index)
    if len(list(OUT.glob("frame_*.png"))) != 720:
        raise RuntimeError("Expected 720 animatic frames")
    print("Rendered 720 frames to", OUT)


if __name__ == "__main__":
    main()
