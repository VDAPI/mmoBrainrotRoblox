"""The bare skin check of "Gwiezdna suknia": rays from 18 sides and three heights at the exported outfit on body B in the rest,
the walk and both halves of the run. A ray that meets a body part before any cloth is a hole. The throat under the
chin (in the ruff, under the head) is left out. Prints, for every pose and part, the rays that met skin, and the same for the
trousers and boots that come through the skirt: rays that meet them where the panel or a skirt half lies less than 0.12 behind (also in
the saddle; at rest that is mostly the leg seen under the hem), and of these the ones with the cream panel itself behind.

    /tmp/bpyenv/bin/python -I tools/postac/stroje/gwiezdna_suknia_skora.py A.glb
"""

import collections
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gwiezdna_suknia as M  # noqa: E402,I001
import bpy  # noqa: E402
import lclib  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

STEP = 0.022


def pose(arm, name):
    stride = "run" if name == "run2" else name
    holder = type("B", (), {"arm": arm})()  # up to v5 the holder's pose() ignored the name: "walk" was the rest pose
    holder.pose = lambda n: lclib.set_pose(holder, n)
    M.ZK.set_pose(holder, "rest" if name == "sit" else stride)
    if name == "sit":
        M.set_pose(holder, "sit")
    if name == "run2":
        pb = arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
    for (bone, _, _), deg in zip(M.CAPE_CHAIN, M.CAPE_SWING[stride]):
        ax = (arm.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
        arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(deg), 4, ax)
    bpy.context.view_layer.update()


def surface(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs, own = [], [], []
    for ob in meshes:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        n = len(vs)
        vs += [ev.matrix_world @ v.co for v in me.vertices]
        for p in me.polygons:
            fs.append([n + i for i in p.vertices])
            own.append(ob.name)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs), own


def panel_only(ob):
    """The cream panel alone, cut from the exported skirt layer: the connected part that lies round x = 0."""
    me = ob.data
    root = {}

    def find(a):
        while root.setdefault(a, a) != a:
            a = root[a] = root[root[a]]
        return a
    key = [tuple(round(c, 4) for c in v.co) for v in me.vertices]
    for p in me.polygons:
        for i in p.vertices[1:]:
            root[find(key[i])] = find(key[p.vertices[0]])
    group = collections.defaultdict(list)
    for v in me.vertices:
        group[find(key[v.index])].append(v.co.x)
    mid = {g for g, xs in group.items() if abs(sum(xs) / len(xs)) < 0.1}
    return {p.index for p in me.polygons if find(key[p.vertices[0]]) in mid}


def main():
    lclib.clear()
    bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Ico")]
    skirts = [o for o in meshes if o.name.startswith("L3_")]
    mid = panel_only(skirts[0])
    for name in ("rest", "walk", "run", "run2", "sit"):
        pose(arm, name)
        tree, own = surface(meshes)
        apron, _ = surface(skirts)
        bare, knee, front = collections.Counter(), 0, 0
        for yaw in range(0, 360, 20):
            y = math.radians(yaw)
            for pitch in (0.0, 0.18, 0.70):
                d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
                r = Vector((math.cos(y), math.sin(y), 0))
                u = d.cross(r)
                for i in range(-100, 101):
                    for j in range(-100, 75):
                        h, _, f, _ = tree.ray_cast(Vector((0, 0, 0.4)) + r * (i * STEP) + u * (j * STEP) + d * 12, -d)
                        if h and own[f].startswith("Body_") and not (own[f] == "Body_UpperTorso" and h.z > 1.6):
                            bare[own[f]] += 1
                        if h and own[f].startswith(("L1_", "L6_")) and h.y < 0.1:
                            q, _, k, _ = apron.ray_cast(h, -d, 0.12)
                            knee += q is not None
                            front += q is not None and k in mid
        print(name, "skin", dict(bare) or "none", "| legs through the skirt", knee, "the panel", front, flush=True)


if __name__ == "__main__":
    main()
