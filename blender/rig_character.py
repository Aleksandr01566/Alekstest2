"""Build and validate a first-pass deform rig for white_mesh.obj.
The original OBJ is never modified. The working mesh is normalized to 1.7 m
and kept in its detected source Z-up orientation.
"""
from pathlib import Path
import json
import bpy
from mathutils import Vector, Matrix
import bmesh

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "white_mesh.obj"
OUT = ROOT / "output"
BLEND = OUT / "character_rig_test.blend"
REPORT = OUT / "character_rig_report.json"


def import_mesh():
    if not MODEL.exists():
        raise FileNotFoundError(MODEL)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    if hasattr(bpy.ops.wm, "obj_import"):
        bpy.ops.wm.obj_import(filepath=str(MODEL))
    else:
        bpy.ops.import_scene.obj(filepath=str(MODEL))
    meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if len(meshes) != 1:
        raise RuntimeError("Expected exactly one mesh object, got %d" % len(meshes))
    mesh = meshes[0]
    points = [mesh.matrix_world @ Vector(c) for c in mesh.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (lo + hi) * 0.5
    height = hi.z - lo.z
    if height <= 0:
        raise RuntimeError("Source Z dimension is not positive; refusing to guess orientation")
    factor = 1.7 / height
    world = mesh.matrix_world.copy()
    for v in mesh.data.vertices:
        v.co = (world @ v.co - center) * factor
    mesh.matrix_world = Matrix.Identity(4)
    mesh.name = "CHARACTER_MESH__working_copy"

    # Recalculate normals on the working copy; keep original source file untouched.
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.data.update()
    return mesh, factor


def create_armature():
    data = bpy.data.armatures.new("CHARACTER_RIG")
    rig = bpy.data.objects.new("CHARACTER_RIG", data)
    bpy.context.collection.objects.link(rig)
    rig.show_in_front = True
    rig.display_type = "WIRE"

    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = {}

    def bone(name, head, tail, parent=None, connected=False):
        b = data.edit_bones.new(name)
        b.head = head
        b.tail = tail
        if parent:
            b.parent = bones[parent]
            b.use_connect = connected
        bones[name] = b

    bone("root", (0, 0, -0.84), (0, 0, -0.30))
    bone("pelvis", (0, 0, -0.30), (0, 0, -0.08), "root")
    bone("spine", (0, 0, -0.08), (0, 0, 0.22), "pelvis")
    bone("neck", (0, 0, 0.22), (0, 0, 0.40), "spine", True)
    bone("head", (0, 0, 0.40), (0, 0, 0.78), "neck", True)

    for side, sign in (("L", 1), ("R", -1)):
        bone("clavicle." + side, (0, 0, 0.20), (0.22 * sign, 0, 0.20), "spine")
        bone("upper_arm." + side, (0.22 * sign, 0, 0.20), (0.34 * sign, 0, -0.01), "clavicle." + side, True)
        bone("forearm." + side, (0.34 * sign, 0, -0.01), (0.40 * sign, 0, -0.19), "upper_arm." + side, True)
        bone("hand." + side, (0.40 * sign, 0, -0.19), (0.46 * sign, -0.02, -0.26), "forearm." + side, True)

        bone("thigh." + side, (0.10 * sign, 0, -0.25), (0.12 * sign, 0, -0.53), "pelvis")
        bone("shin." + side, (0.12 * sign, 0, -0.53), (0.13 * sign, 0, -0.78), "thigh." + side, True)
        bone("foot." + side, (0.13 * sign, 0, -0.78), (0.13 * sign, -0.22, -0.82), "shin." + side, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mesh, factor = import_mesh()
    rig = create_armature()

    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception as exc:
        raise RuntimeError("Automatic bone-heat weighting failed: %s" % exc)

    armature_modifiers = [m for m in mesh.modifiers if m.type == "ARMATURE"]
    if not armature_modifiers:
        raise RuntimeError("Armature modifier was not created")
    assigned = 0
    unweighted = 0
    total_weight_min = None
    total_weight_max = 0.0
    for v in mesh.data.vertices:
        total = sum(g.weight for g in v.groups)
        if total > 1e-6:
            assigned += 1
        else:
            unweighted += 1
        total_weight_min = total if total_weight_min is None else min(total_weight_min, total)
        total_weight_max = max(total_weight_max, total)

    report = {
        "source": "white_mesh.obj",
        "working_copy": "CHARACTER_MESH__working_copy",
        "source_orientation": "Z-up (preserved)",
        "normalized_height_m": 1.7,
        "normalization_factor": factor,
        "bones": sorted(b.name for b in rig.data.bones),
        "bone_count": len(rig.data.bones),
        "vertex_count": len(mesh.data.vertices),
        "vertex_groups": len(mesh.vertex_groups),
        "armature_modifiers": len(armature_modifiers),
        "weighted_vertices": assigned,
        "unweighted_vertices": unweighted,
        "weight_sum_min": total_weight_min,
        "weight_sum_max": total_weight_max,
        "status": "PASS" if unweighted == 0 else "REVIEW",
        "note": "First-pass automatic bone-heat weights. Visual deformation tests are still required before production animation."
    }
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print(json.dumps(report, indent=2))
    print("Saved rig test:", BLEND)


if __name__ == "__main__":
    main()
