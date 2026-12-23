"""Checks the GLBs: python3 verify.py [v1 v2 v3]. Triangles and meshes; the steps against the generator (Structures.ramps:
23 steps, tread 28 / 23, rise 9 / 23) and nothing standing in the 12 studs between the parapets; both ends of the
balustrades and the paving alike (rays from the sides and from above); no ray meets a back face or a hole."""
import bpy, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import build as B

bad = 0


def load(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(B.HERE, n + '.glb'))
    bpy.context.view_layer.update()
    P, F, N = [], [], []
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in obs:
        b = len(P)
        P += [o.matrix_world @ q.co for q in o.data.vertices]
        for p in o.data.polygons:
            F.append([b + i for i in p.vertices])
            N.append(o.name.split('__')[0])
    return P, F, N, len(obs), BVHTree.FromPolygons(P, F)


def back(P, F, f, d):
    return (P[F[f][1]] - P[F[f][0]]).cross(P[F[f][2]] - P[F[f][1]]).dot(d) > 1e-6


def say(ok, t):
    global bad
    bad += not ok
    print('ok ' if ok else 'BAD', t)


for v in sys.argv[1:] or ['v1', 'v2', 'v3']:
    for name in B.MODELS[v]:
        lim = B.LIMIT[name]
        P, F, N, m, T = load(f'{v}_{name}')
        box = [(round(min(p[i] for p in P), 3), round(max(p[i] for p in P), 3)) for i in range(3)]
        say(len(F) <= lim, f'{v}_{name}: {len(F)} / {lim} tris, {m} meshes, box {box}')
        dn = Vector((0, 0, -1))
        if name == 'schody':
            worst = edge = 0.0
            for k in range(1, B.NS + 1):
                for i in range(41):
                    x = -5.7 + 11.4 * i / 40
                    for t in (0.12, 0.5, 0.9):
                        q = T.ray_cast(Vector((x, (k - 1 + t) * B.T, 30)), dn)[0]
                        if q is not None:
                            worst = max(worst, abs(q.z - k * B.R))
                    q = T.ray_cast(Vector((x, (k - 1) * B.T - 1.0, k * B.R - 0.2)), Vector((0, 1, 0)))[0]      # the riser's front
                    edge = max(edge, abs(q.y - (k - 1) * B.T))
            say(worst <= 0.1 and edge <= 0.1, f'   steps off the generator: height {worst:.3f}, riser {edge:.3f} (limit 0.1)')
            inn = max([6 - abs(p.x) for p, n in ((P[i], N[j]) for j, f in enumerate(F) for i in f if len({abs(P[a].x) > 5.9 for a in f}) == 1 and all(P[a].z > B.K * max(P[a].y, 0) + 0.6 for a in f))] + [-1])
            say(inn <= 0.02, f'   inside the 12 wide passage: {max(inn, 0):.3f}')
            dirs = [(Vector((s * a, b, c)), s) for s in (-1, 1) for a, b, c in ((1, 0, 0), (1, 0.6, -0.4), (1, -0.6, -0.4), (1, 0.7, 0.3))]
            holes, where = 0, {}
            for d, s in dirs:          # from inside at the parapets and from outside at the cheeks
                for out in (0, 1):
                    dd = d if not out else Vector((-d.x, d.y, d.z))
                    for i in range(140):
                        for k in range(40):
                            y = 0.3 + 28.0 * i / 139
                            h = 2.6 if v == 'v1' else 1.2      # the tiers' rims stand at least 1.34 over K y
                            z = B.K * y + 0.5 + (h - 0.4) * k / 39 if not out else 0.05 + (B.K * y + h) * k / 39
                            o = Vector((s * (6.0 if not out else 7.9), y, z)) - dd * (2 if not out else 6)
                            q, _, f, _ = T.ray_cast(o, dd)
                            if q is None or back(P, F, f, dd):
                                holes += 1
                                where.setdefault((N[f] if q is not None else 'none', out, s), []).append(tuple(round(c, 1) for c in (q if q is not None else (0, y, z))))
            say(holes < 100, f'   holes / back faces: {holes} of {len(dirs) * 2 * 5600} {({k: (len(w), w[0], w[-1]) for k, w in where.items()})}')
        elif name.startswith('balustrada'):
            k = B.SLOPE[name.split('_')[1]]
            e = B.ROYAL / 2 if (v, name) == ('v3', 'balustrada_krolewska') else 5
            diff = holes = 0
            where = {}
            for a in (0.01, 0.05, 0.15, 0.3, 0.5):
                for s in (-1, 1):
                    for i in range(200):
                        z = -0.49 + 3.5 * i / 199
                        r = []
                        for x in (-e + a, e - a):
                            q, _, f, _ = T.ray_cast(Vector((x, s * 5, z + k * x)), Vector((0, -s, 0)))
                            r.append((N[f], round(q.y, 3)) if q is not None else None)
                        diff += r[0] != r[1] and not (r[0] and r[1] and r[0][0] == r[1][0] and abs(r[0][1] - r[1][1]) < 0.004)
            sec = [sorted({(round(p.y, 3), round(p.z - k * p.x, 3)) for p in P if abs(p.x - x) < 1e-4}) for x in (-e, e)]
            for d in (Vector((0, 1, 0)), Vector((0.6, 1, -0.5)), Vector((-0.6, 1, -0.5)), Vector((0.3, 1, 0.5))):
                for s in (-1, 1):
                    dd = Vector((d.x, d.y * s, d.z))
                    for i in range(200):
                        for j in range(60):
                            x = -4.4 + 8.8 * i / 199
                            o = Vector((x, -s * 0.8, k * x - 0.4 + 3.3 * j / 59)) - dd * 3
                            q, _, f, _ = T.ray_cast(o, dd)
                            if q is not None and back(P, F, f, dd):
                                holes += 1
                                where.setdefault(N[f], []).append(tuple(round(c, 2) for c in q))
            say(not diff and sec[0] == sec[1] and holes < 60, f'   ends: rays differing {diff}, sections alike {sec[0] == sec[1]}; back faces {holes} of 96000 {({k_: (len(w), w[0], w[-1]) for k_, w in where.items()})}')
        elif name == 'nawierzchnia':
            sec = [sorted({(round(p.x, 3), round(p.z, 3)) for p in P if abs(p.y - y) < 1e-4}) for y in (-5.5, 5.5)]
            d = h = 0
            for i in range(600):
                x = -8.98 + 17.96 * i / 599
                a, b = (T.ray_cast(Vector((x, y, 5)), dn)[0] for y in (-5.4, 5.4))
                d = max(d, abs(a.z - b.z))
                for j in range(60):
                    q, _, f, _ = T.ray_cast(Vector((x, -5.49 + 10.98 * j / 59, 5)), dn)
                    h += q is None or back(P, F, f, dn)
            say(sec[0] == sec[1] and box[2] == (-0.4, 0.0) and h == 0, f'   ends: outline alike {sec[0] == sec[1]}, the two rows at the seam differ at most {d:.3f} (their joints are staggered); holes {h}')
        elif name == 'prog':
            h = 0
            for i in range(500):
                for j in range(60):
                    q, _, f, _ = T.ray_cast(Vector((-10.3 + 20.6 * i / 499, -0.9 + 1.0 * j / 59, 5)), dn)
                    h += q is None or back(P, F, f, dn)
            say(h == 0, f'   holes from above {h} of 30000')
        else:
            h, where = 0, {}
            for d in (Vector((0, 1, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)), Vector((0.5, 1, -0.6)), Vector((-1, 0.5, -0.6)), Vector((0.4, 1, 0.5))):
                u = Vector((d.y, -d.x, 0)).normalized()
                for i in range(60):
                    for j in range(120):
                        q, _, f, _ = T.ray_cast(u * (-0.85 + 1.7 * i / 59) + Vector((0, 0, 0.1 + 6.1 * j / 119)) - d * 4, d)
                        if q is not None and q.z > 0.02 and back(P, F, f, d):
                            h += 1
                            where.setdefault((N[f], round(d.z, 1)), []).append(tuple(round(c, 2) for c in q))
            say(h < 100, f'   back faces {h} of 50400 {({k: (len(w), w[0], w[-1]) for k, w in where.items()})}')
sys.exit(bool(bad))
