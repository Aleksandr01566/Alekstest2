"""Render a still preview from the procedural living-room blockout.
Run after build_rovno_povesit.py with Blender in background mode.
"""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT / "output" / "rovno_povesit_blockout.blend"
PREVIEW = ROOT / "output" / "rovno_povesit_preview.png"

if not BLEND.exists():
    raise FileNotFoundError(BLEND)
bpy.ops.wm.open_mainfile(filepath=str(BLEND))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(PREVIEW)
scene.frame_set(1)
bpy.ops.render.render(write_still=True)
if not PREVIEW.exists() or PREVIEW.stat().st_size < 1000:
    raise RuntimeError("Blockout preview render was not created")
print("Verified blockout preview:", PREVIEW, PREVIEW.stat().st_size)
