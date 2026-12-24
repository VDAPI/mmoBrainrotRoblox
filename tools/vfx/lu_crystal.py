"""The crystal of the level-up scenes (Data/VfxMeshes `lu_crystal`): an uneven hexagonal shard, its point at +Y in Roblox.
    bpy-python -I tools/vfx/lu_crystal.py OUT_DIR      -> lu_crystal.fbx, lu_crystal.json (points and faces for the review renders)
"""
import json
import math
import os
import sys

import bpy

SIDES = (0.0, 1.12, 2.0, 3.2, 4.25, 5.15)  # its edges' places round it (radians), uneven like a real crystal
RINGS = ((-0.5, 0.62, 0), (-0.12, 1.0, 0), (0.2, 0.86, 0.06), (0.34, 0.5, 0.1))  # height, width, how far off the middle
TIP = (0.07, 0.5)


def build():
    points, faces = [], []
    for y, wide, off in RINGS:
        points += [(0.5 * wide * math.cos(a) + off * 0.4, y + 0.035 * math.sin(3 * a), 0.5 * wide * math.sin(a)) for a in SIDES]
    points.append((TIP[0], TIP[1], 0))
    n = len(SIDES)
    faces.append(list(range(n)))
    for r in range(len(RINGS) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append([r * n + i, (r + 1) * n + i, (r + 1) * n + j, r * n + j])
    last = (len(RINGS) - 1) * n
    faces += [[last + i, len(points) - 1, last + (i + 1) % n] for i in range(n)]
    return points, faces


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    points, faces = build()
    lo = [min(p[k] for p in points) for k in range(3)]
    hi = [max(p[k] for p in points) for k in range(3)]
    points = [tuple((p[k] - (lo[k] + hi[k]) / 2) / (hi[k] - lo[k]) for k in range(3)) for p in points]  # a cube of one stud
    json.dump({"points": points, "faces": faces}, open(f"{out}/lu_crystal.json", "w"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("lu_crystal")
    me.from_pydata([(-x, z, y) for x, y, z in points], [], faces)  # Roblox (x, y, z) -> Blender, as the exporter turns it back
    me.validate()
    ob = bpy.data.objects.new("lu_crystal", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=f"{out}/lu_crystal.fbx", use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", bake_anim=False)
    print("triangles", sum(len(f) - 2 for f in faces))


main()
