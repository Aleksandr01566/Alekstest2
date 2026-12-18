# Cartoon Film Pipeline — «Ровно повесить»

Blender-based production pipeline for a short stylized 3D comedy. The working branch is `film-pipeline`; the original `main` branch and source assets are kept untouched.

## Source assets

- `white_mesh.obj` — primary character mesh.
- JPG/GIF turnaround, expression, hand and pose sheets — visual reference set matching the supplied hoodie/shorts character.
- SVG sheets — retained as a separate alternate design; do not mix their design details into the OBJ character.
- All original source assets are preserved. Generated files live under `output/` and are not committed.

## Current pipeline

1. **Mesh inspection** — the OBJ is one connected, closed mesh with 96,097 vertices and 192,270 triangles. Source Z is the dominant axis; the model is already Z-up.
2. **Character preparation** — a working copy is normalized to 1.7 m. A 19-bone skeleton is generated. Bone Heat failed on the fused mesh, so a nearest-bone-segment fallback assigns weights to all vertices. This is a first-pass rig; joint deformation still needs artistic review.
3. **Environment** — a procedural living room is built with sofa, coffee table, rug, sideboard, lamp, plant and crooked picture.
4. **Animation** — a 60-second / 24 fps storyboard master includes character reach, picture correction, room tilt, planet reveal, weightlessness and the falling-picture gag. Camera cuts are defined by timeline markers.
5. **Sound** — `audio/generate_audio.py` creates an original 60-second music-and-effects mix using Python's standard library.
6. **Previsualization** — Workbench renders representative frames and a 12 fps / 640×360 animatic video. This is a timing and staging preview, not the final high-quality render.

## Quick start

Install Blender 4.x and FFmpeg, then run these commands from the repository root:

```bash
blender --background --python blender/inspect_character.py
blender --background --python blender/rig_character.py
blender --background --python blender/build_rovno_povesit.py
blender --background --python blender/animate_rovno_povesit.py
python3 audio/generate_audio.py
blender --background --python blender/render_movie_preview.py
ffmpeg -y -framerate 12 -i output/movie_frames/frame_%04d.png -i output/audio/rovno_povesit_mix.wav -c:v libx264 -pix_fmt yuv420p -crf 22 -c:a aac -b:a 160k -movflags +faststart -shortest output/rovno_povesit_animatic.mp4
```

For a smaller storyboard review, use `blender/render_animation_keyframes.py` to render ten key frames.

## Final render

The animated master is saved as `output/rovno_povesit_animated.blend`. The current MP4 is an animatic preview. A final-quality render should be made from this master using Eevee at 1920×1080 / 24 fps, followed by final sound-level, timing and deformation review. The rig's automatic fallback weights are not a substitute for manual skin-weight refinement.

## Project layout

- `audio/` — original sound generator.
- `blender/` — inspection, rigging, scene, animation and render scripts.
- `docs/` — asset review, shot list, script and sound cue sheet.
- `output/` — local Blender files, previews, audio and video (ignored by git).
