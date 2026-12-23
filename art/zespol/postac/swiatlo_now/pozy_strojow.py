"""Every outfit in the poses the moon must clear, as plain triangles for the gap test (render.py odstepy).

    bpy-python -I pozy_strojow.py OUT_DIR OUTFIT.glb ...

One OUTFIT.npz each: rest, and both halves of the running stride of tools/postac/stroje with what hangs (capes, tails)
left down ("run0", "run20") or streaming back 37 degrees
("run37", "run237"; the widest Config.Cloth lets a cape swing: maxSwing 0.5 rad and a third more at its lower fold). Blender axes, studs.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HANGS = ("Cape", "HoodTail", "ScarfTail", "TurbanTail", "Lantern")


def stride(arm, half, stream):
    a, b = ("Left", "Right") if half == 1 else ("Right", "Left")
    turns = {a + "UpperLeg": -48, a + "LowerLeg": 25, b + "UpperLeg": 40, b + "LowerLeg": 75, a + "UpperArm": 45,
             a + "LowerArm": -40, b + "UpperArm": -45, b + "LowerArm": -70}
    for bone in arm.data.bones:
        if bone.name.startswith(HANGS) and not bone.parent.name.startswith(HANGS):
            turns[bone.name] = stream
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()
        if half and pb.name in turns:
            axis = pb.bone.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))
            pb.matrix_basis = Matrix.Rotation(math.radians(turns[pb.name]), 4, axis)
    bpy.context.view_layer.update()


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for path in sys.argv[2:]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=path)
        arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Icosphere")
               and not any(k in o.name for k in ("Cage", "Att", "mask"))]
        data = {}
        for name, half, stream in (("rest", 0, 0), ("run0", 1, 0), ("run20", 2, 0), ("run37", 1, 37), ("run237", 2, 37)):
            stride(arm, half, stream)
            dg = bpy.context.evaluated_depsgraph_get()
            tris = []
            for o in obs:
                me = o.evaluated_get(dg).to_mesh()
                me.calc_loop_triangles()
                vs = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get("co", vs)
                m = np.array(o.matrix_world)
                vs = vs.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
                ix = np.empty(len(me.loop_triangles) * 3, int)
                me.loop_triangles.foreach_get("vertices", ix)
                tris.append(vs[ix.reshape(-1, 3)])
            data[name] = np.concatenate(tris).astype(np.float32)
        np.savez_compressed(os.path.join(out, os.path.basename(path)[:-4] + ".npz"), **data)
        print(os.path.basename(path), {k: len(v) for k, v in data.items()}, [round(float(v), 2) for v in data["rest"].reshape(-1, 3).max(0)], flush=True)


main()
