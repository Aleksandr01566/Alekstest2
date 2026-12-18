"""Render selected Eevee frames to evaluate final-look lighting and materials."""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT / "output" / "rovno_povesit_animated.blend"
OUT = ROOT / "output" / "eevee_samples"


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
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.use_gtao = True
        scene.eevee.gtao_distance = 3.0
        scene.eevee.gtao_factor = 1.25
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"

    frames = [1, 120, 360, 450, 660, 840, 1080, 1260, 1360, 1440]
    for frame in frames:
        scene.frame_set(frame)
        scene.camera = bpy.data.objects[camera_for(frame)]
        scene.render.filepath = str(OUT / ("frame_%04d.png" % frame))
        bpy.ops.render.render(write_still=True)
        path = OUT / ("frame_%04d.png" % frame)
        if not path.exists() or path.stat().st_size < 1000:
            raise RuntimeError("Missing Eevee sample: " + str(path))
    print("Rendered Eevee samples:", len(frames))


if __name__ == "__main__":
    main()
