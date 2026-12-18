"""Build and validate a first-pass deform rig for white_mesh.obj.
The original OBJ is never modified. The working mesh is normalized to 1.7 m
and kept in its detected source Z-up orientation.
"""
from pathlib import Path
import json
import math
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


def distance_to_segment(point, start, end):
    segment = end - start
    length_sq = segment.length_squared
    if length_sq <= 1e-12:
        return (point - start).length
    t = max(0.0, min(1.0, (point - start).dot(segment) / length_sq))
    closest = start + t * segment
    return (point - closest).length


def assign_spatial_fallback_weights(mesh, rig):
    # Bone heat can fail on dense fused stylized meshes. Use a deterministic
    # nearest-segment blend as a safe first-pass fallback, never leave vertices unweighted.
    for group in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(group)
    groups = {bone.name: mesh.vertex_groups.new(name=bone.name) for bone in rig.data.bones if bone.use_deform}
    segments = [(bone.name, bone.head_local.copy(), bone.tail_local.copy()) for bone in rig.data.bones if bone.use_deform]
    sigma = 0.105
    for vertex in mesh.data.vertices:
        point = vertex.co
        ranked = sorted((distance_to_segment(point, head, tail), name) for name, head, tail in segments)
        nearest = ranked[:3]
        raw = [(name, math.exp(-((distance / sigma) ** 2))) for distance, name in nearest]
        total = sum(weight for _, weight in raw)
        if total <= 1e-12:
            raw = [(nearest[0][1], 1.0)]
            total = 1.0
        for name, weight in raw:
            if weight / total > 1e-5:
                groups[name].add([vertex.index], weight / total, "REPLACE")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mesh, factor = import_mesh()
    rig = create_armature()

    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    armature_modifiers = [m for m in mesh.modifiers if m.type == "ARMATURE"]
    if not armature_modifiers:
        # Ensure a working armature modifier even when automatic bone heat fails.
        modifier = mesh.modifiers.new("CHARACTER_RIG", "ARMATURE")
        modifier.object = rig
        armature_modifiers = [modifier]

    assigned = 0
    for v in mesh.data.vertices:
        if sum(g.weight for g in v.groups) > 1e-6:
            assigned += 1
    weight_method = "automatic_bone_heat"
    if assigned != len(mesh.data.vertices):
        assign_spatial_fallback_weights(mesh, rig)
        weight_method = "nearest_bone_segment_fallback"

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
        "weight_method": weight_method,
        "status": "PASS" if unweighted == 0 else "FAIL",
        "note": "Spatial fallback is an initial approximation for this fused mesh. Joint deformation and silhouette must be reviewed in posed renders before production animation."
    }
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if unweighted:
        raise RuntimeError("Rig validation failed: %d unweighted vertices" % unweighted)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print(json.dumps(report, indent=2))
    print("Saved rig test:", BLEND)


if __name__ == "__main__":
    main()
