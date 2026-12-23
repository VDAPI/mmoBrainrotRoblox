"""Checks the GLBs of a version: python3 verify.py [v1 v2 v3]. Triangles, meshes, box; the ends: rays from the street at the
same distance from the left and the right end of both lengths must meet the same mesh at the same depth;
and no ray, straight or slanting, may meet a back face first (under 80 of 200000: slits at the piers' and slabs' joints).
v3: the middle wall stays within 1.2 of its face at 14 studs; the posts are checked from all four sides."""
import bpy, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import build as B

bad = 0
for v in sys.argv[1:] or ['v1', 'v2', 'v3']:
    for size, H in B.HS.items():
        ref = None
        for L in (22, 9):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=os.path.join(B.HERE, f'{v}_{size}_{L}.glb'))
            bpy.context.view_layer.update()
            obs = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name)
            P, F, N = [], [], []
            for o in obs:
                b = len(P)
                P += [o.matrix_world @ q.co for q in o.data.vertices]
                for p in o.data.polygons:
                    F.append([b + i for i in p.vertices])
                    N.append(o.name.split('__')[0])
            box = [(round(min(p[i] for p in P), 3), round(max(p[i] for p in P), 3)) for i in range(3)]
            tree = BVHTree.FromPolygons(P, F)
            ends = []
            for s in (-1, 1):
                e = []
                for i in range(1, 12):            # 0.1 .. 1.1 studs from the end (the overlap is 1.2 wide in the game)
                    for k in range(400):
                        z = -1.49 + (H + 1.48) * (k + 0.5) / 400
                        hit, _, f, _ = tree.ray_cast(Vector((s * (L / 2 - i * 0.1), -9, z)), Vector((0, 1, 0)))
                        e.append((N[f], round(hit.y, 3)) if hit else None)
                ends.append(e)
            ref = ref or ends[0]
            same = lambda a, b: a == b or (a and b and a[0] == b[0] and abs(a[1] - b[1]) < 0.002)
            diff = [sum(not same(a, b) for a, b in zip(ref, e)) for e in ends]
            why = {}
            holes = 0                             # rays that pass through the whole face
            for i in range(200):
                for k in range(200):
                    for d in (Vector((0, 1, 0)), Vector((0.5, 1, -0.45)), Vector((-0.5, 1, -0.45)), Vector((0.6, 1, 0.35)), Vector((-0.6, 1, 0.35))):
                        o = Vector((-L / 2 + 0.05 + (L - 0.1) * i / 199, -1.7, -1.4 + (H + 1.3) * k / 199))
                        hit, _, f, _ = tree.ray_cast(o - d * 6, d)
                        if hit is None and abs(o.x) < L / 2 - 1.5 and d.z == 0:
                            holes += 1
                        elif hit and (P[F[f][1]] - P[F[f][0]]).cross(P[F[f][2]] - P[F[f][1]]).dot(d) > 1e-6 and abs(o.x) < L / 2 - 1.5 and o.z < H - 3:
                            holes += 1
                            why.setdefault((N[f], (d.x, d.z)), []).append((round(hit.x, 1), round(hit.y, 2), round(hit.z, 1)))            # first thing met is a back face: seen through in Roblox
            ok = not sum(diff) and holes < 80 and len(obs) <= 8 and len(F) <= B.LIMIT[size, L] and box[1][0] >= -2.45 and box[2] == (-1.5, H)
            bad += not ok
            print(f'{v}_{size}_{L}: {len(F)} tris, {len(obs)} meshes, box {box}, end rays differing {diff}, holes/back faces {holes}', 'ok' if ok else 'BAD', {k: (len(q), q[0], q[-1]) for k, q in why.items()})
            if v == 'v3' and size == 'sredni':
                f = (-box[1][0] - B.YF) * 14 / 12
                bad += f > 1.2
                print(f'   at 14 studs {f:.3f} before the face', 'ok' if f <= 1.2 else 'BAD')
    for size, H in B.HS.items() if v == 'v3' else ():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(B.HERE, f'v3_naroznik_{size}.glb'))
        bpy.context.view_layer.update()
        obs = [o for o in bpy.data.objects if o.type == 'MESH']
        P, F = [], []
        for o in obs:
            b = len(P)
            P += [o.matrix_world @ q.co for q in o.data.vertices]
            F += [[b + i for i in p.vertices] for p in o.data.polygons]
        box = [(round(min(p[i] for p in P), 3), round(max(p[i] for p in P), 3)) for i in range(3)]
        tree, back = BVHTree.FromPolygons(P, F), 0
        for d in (Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((1, 0, 0))):
            u = Vector((d.y, -d.x, 0))
            for t in (Vector(), u * 0.6, u * -0.6, Vector((0, 0, -0.45)), Vector((0, 0, 0.35))):
                for i in range(100):
                    for k in range(200):
                        o = u * (-1.42 + 2.84 * i / 99) - d * 1.5 + Vector((0, 0, -1.4 + (H + 1.3) * k / 199))
                        hit, _, f, _ = tree.ray_cast(o - (d + t) * 6, d + t)
                        back += hit is None or (P[F[f][1]] - P[F[f][0]]).cross(P[F[f][2]] - P[F[f][1]]).dot(d + t) > 1e-6
        ok = len(F) <= B.POST[size] and len(obs) <= 8 and box[2] == (-1.5, H + 0.08) and back < 80
        bad += not ok
        print(f'v3_naroznik_{size}: {len(F)} tris, {len(obs)} meshes, box {box}, holes/back faces {back}', 'ok' if ok else 'BAD')
sys.exit(bad)
