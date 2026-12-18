# Asset review

## Preserved source files

The initial repository scan found a primary OBJ mesh, four SVG character/reference files, a collection of JPG images, and one GIF.

The SVG files contain vector paths and named groups such as body-part layers. They should be retained as useful character design references while the OBJ mesh is evaluated.

## Pending checks

- Confirm whether the OBJ contains a complete watertight surface mesh, multiple disconnected parts, or a point-cloud-like export.
- Inspect scale, orientation, normals, UVs, and material assignments in Blender.
- Review JPG/GIF contents to identify turnarounds, texture references, or redundant exports.
- Compare the OBJ silhouette with the front/back/three-quarter SVG references.
- Determine whether the character has separate facial geometry suitable for facial controls.

Do not delete source references until these checks are complete.
