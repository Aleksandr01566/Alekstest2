"""Render a 60-second 12 fps Workbench animatic frame sequence."""
from pathlib import Path
import sys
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

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    start_index = int(args[0]) if len(args) > 0 else 1
    end_index = int(args[1]) if len(args) > 1 else 720
    if not (1 <= start_index <= end_index <= 720):
        raise ValueError("Chunk range must be within 1..720")
    for index in range(start_index, end_index + 1):
        frame = 1 + 2 * (index - 1)
        scene.frame_set(frame)
        scene.camera = bpy.data.objects[camera_for(frame)]
        scene.render.filepath = str(OUT / ("frame_%04d.png" % index))
        bpy.ops.render.render(write_still=True)
        if index % 20 == 0 or index == end_index:
            print("Rendered animatic frame %d / 720" % index)
    expected = end_index - start_index + 1
    chunk_files = [OUT / ("frame_%04d.png" % i) for i in range(start_index, end_index + 1)]
    missing = [str(path) for path in chunk_files if not path.exists() or path.stat().st_size < 1000]
    if missing:
        raise RuntimeError("Missing frames in chunk: " + ", ".join(missing))
    print("Rendered chunk %d-%d (%d frames)" % (start_index, end_index, expected))


if __name__ == "__main__":
    main()
