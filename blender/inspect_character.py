"""Inspect the supplied character OBJ in Blender and write a compact asset report.
Run: blender --background --python blender/inspect_character.py
"""
from pathlib import Path
import json
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "white_mesh.obj"
OUT = ROOT / "output"
REPORT = OUT / "character_inspection.json"


def main():
    if not MODEL.exists():
        raise FileNotFoundError(MODEL)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    if hasattr(bpy.ops.wm, "obj_import"):
        bpy.ops.wm.obj_import(filepath=str(MODEL))
    else:
        bpy.ops.import_scene.obj(filepath=str(MODEL))
    objects = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not objects:
        raise RuntimeError("No mesh objects imported")

    vertices = faces = edges = uv_layers = 0
    bounds = []
    boundary_edges = nonmanifold_edges = loose_edges = 0
    zero_area_faces = 0
    components = []
    for obj in objects:
        mesh = obj.data
        vertices += len(mesh.vertices)
        faces += len(mesh.polygons)
        edges += len(mesh.edges)
        uv_layers += len(mesh.uv_layers)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        boundary_edges += sum(1 for e in bm.edges if e.is_boundary)
        nonmanifold_edges += sum(1 for e in bm.edges if not e.is_manifold)
        loose_edges += sum(1 for e in bm.edges if not e.link_faces)
        zero_area_faces += sum(1 for f in bm.faces if f.calc_area() < 1e-12)

        # Count connected vertex islands using mesh edge adjacency.
        adjacency = [[] for _ in mesh.vertices]
        for e in mesh.edges:
            a, b = e.vertices
            adjacency[a].append(b)
            adjacency[b].append(a)
        seen = bytearray(len(mesh.vertices))
        island_sizes = []
        for start in range(len(mesh.vertices)):
            if seen[start]:
                continue
            stack = [start]
            seen[start] = 1
            count = 0
            while stack:
                v = stack.pop()
                count += 1
                for n in adjacency[v]:
                    if not seen[n]:
                        seen[n] = 1
                        stack.append(n)
            island_sizes.append(count)
        components.extend(island_sizes)

        for corner in obj.bound_box:
            bounds.append(obj.matrix_world @ Vector(corner))
        bm.free()

    lo = [min(p[i] for p in bounds) for i in range(3)]
    hi = [max(p[i] for p in bounds) for i in range(3)]
    size = [hi[i] - lo[i] for i in range(3)]
    # The source OBJ's dominant vertical axis is Y; show dimensions after conversion.
    converted = Matrix.Rotation(1.5707963267948966, 4, "X")
    points = [converted @ p for p in bounds]
    converted_lo = [min(p[i] for p in points) for i in range(3)]
    converted_hi = [max(p[i] for p in points) for i in range(3)]
    converted_size = [converted_hi[i] - converted_lo[i] for i in range(3)]

    report = {
        "source": "white_mesh.obj",
        "mesh_objects": len(objects),
        "vertices": vertices,
        "edges": edges,
        "triangles_or_polygons": faces,
        "uv_layers": uv_layers,
        "source_bounds_min": lo,
        "source_bounds_max": hi,
        "source_dimensions": size,
        "converted_Y_up_to_Z_up_dimensions": converted_size,
        "boundary_edges": boundary_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "loose_edges": loose_edges,
        "zero_area_faces": zero_area_faces,
        "connected_vertex_islands": len(components),
        "largest_islands_vertex_counts": sorted(components, reverse=True)[:20],
        "note": "OBJ contains no authored UV coordinates or normals; Blender recalculates shading normals on import."
    }
    OUT.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
