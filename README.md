# Cartoon Film Pipeline

A Blender-based starter project for turning a character model and a written story into animated short films.

## Current source assets

The original character assets are kept in the repository root for now:

- `white_mesh.obj` — primary 3D mesh to inspect and prepare.
- `character_front (1).svg`, `character_back (1).svg`, `character_three_quarter (1).svg` — character views/reference drawings.
- `character_layers_v2.svg` — layered character artwork; may help with appearance and facial/2D elements.
- JPG/GIF files — retained as visual references until their contents are reviewed.

Nothing in the original asset set is deleted in this setup branch.

## Quick start

1. Install Blender 4.x.
2. Clone this repository and open Blender.
3. In Blender, choose **Scripting**, open `blender/build_preview.py`, and run it.
4. The script imports `white_mesh.obj`, creates a simple studio preview, and saves `output/character_preview.blend`.

The preview script is an initial import/inspection aid, not a finished rig or film generator.

## Planned pipeline

1. Inspect and normalize the supplied character mesh.
2. Prepare a controllable character (rigging, weights, facial controls where feasible).
3. Convert a screenplay into shots, actions, locations, and timing.
4. Generate or assemble environments and props.
5. Animate, light, render, and assemble picture and sound.

Automatic rigging and facial animation depend on the topology and construction of the source model. Some characters will need manual correction.

## Project layout

- `assets/` — organized assets as they are reviewed and migrated.
- `blender/` — Blender Python tools.
- `scenes/` — generated scene descriptions and shot builders.
- `output/` — local renders and Blender files (normally not committed).
- `docs/` — workflow and technical notes.
