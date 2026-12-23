"""Checks the GLBs: python3 verify.py [v1 v2 v3]. Triangles and meshes; the cut of every module's two ends (same outline);
rays from the street side that meet the back of a stone face first, and of these the holes: Roblox draws one side only, so the
ray goes on to the next front, and it is a hole when that is over 1 stud further or missing."""
import bpy, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
for v in sys.argv[1:] or ['v1', 'v2']:
    cuts = []
    for n in ('a', 'b', 'c', 'naroznik') if v == 'v3' else ('a', 'b', 'naroznik'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, f'{v}_{n}.glb'))
        P, T, tris, meshes, zs = [], [], 0, 0, set()
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
            meshes += 1
            k = len(P)
            P += [o.matrix_world @ q.co for q in o.data.vertices]
            tris += len(o.data.polygons)
            if any(w in o.name for w in ('bluszcz', 'korzen', 'woda')) and v != 'v3':       # v3's korzen is also the joints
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
        bad = tot = holes = sky = 0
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
                            p, k = hit, nrm
                            while p is not None and k.dot(d) > 1e-3:
                                p, k = tree.ray_cast(p + d * 0.002, d, 60)[:2]
                            if p is None or (p - hit).length > 1:
                                holes += 1
                                sky += p is None
                                where.append(tuple(round(c, 1) for c in hit))
        print(f'{v}_{n}: {tris} tris, {meshes} meshes, backs seen {bad}/{tot}, holes {holes} (to the sky {sky})', sorted(set(where))[:6])
    print('  end outlines that differ:', cuts)
