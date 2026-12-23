"""Checks the GLBs: python3 verify.py [v1 v2]. Triangles and meshes; the cut of every module's two ends (same outline);
rays from the street side that meet the back of a stone face first (a hole in Roblox, where faces have one side)."""
import bpy, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
for v in sys.argv[1:] or ['v1', 'v2']:
    cuts = []
    for n in ('a', 'b', 'naroznik'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, f'{v}_{n}.glb'))
        P, T, tris, meshes, zs = [], [], 0, 0, set()
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
            meshes += 1
            k = len(P)
            P += [o.matrix_world @ q.co for q in o.data.vertices]
            tris += len(o.data.polygons)
            if any(w in o.name for w in ('bluszcz', 'korzen', 'woda')):
                P = P[:k]
                continue
            grassy = 'mech' in o.name
            for f in o.data.polygons:
                if grassy and f.normal.z < 0.5:
                    continue
                T.append([k + i for i in f.vertices])
        tree = BVHTree.FromPolygons(P, T)
        side = lambda s: {(round(p.y, 3), round(p.z, 3)) for p in P if abs(p.x - s * 6) < 1e-3}
        if n != 'naroznik':
            a, b = side(-1), side(1)
            cuts.append((n, len(a ^ b), sorted(a ^ b)[:4]))
        bad = tot = 0
        where = []
        for az in (-60, -30, 0, 30, 60):
            for el in (-25, 0, 25):
                a, e = math.radians(az), math.radians(el)
                d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
                for i in range(56):
                    for j in range(80):
                        q = Vector((-5.6 + i * 0.2 if n != 'naroznik' else -2.8 + i * 0.1, -2.6, 2.2 + j * 0.225))
                        hit, nrm, _, dist = tree.ray_cast(q - d * 20, d, 60)
                        if hit is None or abs(hit.x) > 5.9 or hit.z < 2:
                            continue
                        tot += 1
                        if nrm.dot(d) > 1e-3:
                            bad += 1
                            where.append(tuple(round(c, 1) for c in hit))
        print(f'{v}_{n}: {tris} tris, {meshes} meshes, backs seen {bad}/{tot}', sorted(set(where))[:6])
    print('  end outlines that differ:', cuts)
