"""Flicker check: two faces of different materials that look up, lie in one plane (closer than --tol) and overlap, over all the
given GLBs together (they share one origin). What lies inside a solid is not counted: nobody sees it.

    /tmp/bpyenv/bin/python sprawdz_plaszczyzny.py v03_a.glb v03_b.glb [--tol 0.05] [--min 0.05]      (exit code 1 when any is left)
"""
import sys
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[1:]
opt = lambda k, d: float(argv[argv.index(k) + 1]) if k in argv else d
TOL, MIN = opt('--tol', 0.05), opt('--min', 0.05)
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in [a for a in argv if a.endswith('.glb')]:
    bpy.ops.import_scene.gltf(filepath=p)
bpy.context.view_layer.update()
V, T, up = [], [], []
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or '__ref' in o.name:
        continue
    o.data.calc_loop_triangles()
    base = len(V)
    V += [o.matrix_world @ v.co for v in o.data.vertices]
    for t in o.data.loop_triangles:
        q = tuple(base + i for i in t.vertices)
        T.append(q)
        a, b, c = (V[i] for i in q)
        n = (b - a).cross(c - a)
        if n.length > 1e-6 and n.z / n.length > 0.2:
            n.normalize()
            up.append((o.name, o.data.materials[t.material_index].name, (a, b, c), n))
tree = BVHTree.FromPolygons(V, T)


def clip(P, tri):
    """The part of the flat polygon P inside the triangle (seen from above, counter-clockwise)."""
    for i in range(3):
        a, b = tri[i], tri[(i + 1) % 3]
        side = lambda p: (b.x - a.x) * (p[1] - a.y) - (b.y - a.y) * (p[0] - a.x)
        Q = []
        for k in range(len(P)):
            p, q = P[k - 1], P[k]
            sp, sq = side(p), side(q)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                Q.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            if sq >= 0:
                Q.append(q)
        P = Q
        if len(P) < 3:
            return []
    return P


def buried(p):
    """Inside a solid: on most ways up from the point more faces are left from the inside than entered from the outside."""
    n = 0
    for d in ((0.03, 0.05, 1), (0.6, 0.04, 0.8), (-0.6, 0.03, 0.8), (0.05, 0.6, 0.8), (0.02, -0.6, 0.8)):
        d = Vector(d).normalized()
        q, out = p + Vector((0, 0, 0.05)), 0
        for _ in range(60):
            q, k, _, _ = tree.ray_cast(q, d)
            if q is None:
                break
            out += 1 if k.dot(d) > 0 else -1
            q = q + d * 0.002
        n += out > 0
    return n >= 4


cells = defaultdict(list)
for i, (_, _, t, n) in enumerate(up):
    xs, ys = [p.x for p in t], [p.y for p in t]
    for u in range(int(min(xs) // 6), int(max(xs) // 6) + 1):
        for v in range(int(min(ys) // 6), int(max(ys) // 6) + 1):
            cells[u, v].append(i)
seen, found = set(), defaultdict(lambda: [0.0, None])
for L in cells.values():
    for k, i in enumerate(L):
        gi, mi, ti, ni = up[i]
        zi = min(p.z for p in ti), max(p.z for p in ti)
        for j in L[k + 1:]:
            gj, mj, tj, nj = up[j]
            if mi == mj or ni.dot(nj) < 0.99 or max(p.z for p in tj) < zi[0] - TOL * 5 or min(p.z for p in tj) > zi[1] + TOL * 5 or (i, j) in seen:
                continue
            seen.add((i, j))
            P = clip([(p.x, p.y) for p in ti], tj)
            if not P:
                continue
            area = abs(sum(P[q - 1][0] * P[q][1] - P[q][0] * P[q - 1][1] for q in range(len(P)))) / 2
            z = lambda n, t, p: t[0].z - (n.x * (p[0] - t[0].x) + n.y * (p[1] - t[0].y)) / n.z
            if area < 1e-3 or max(abs(z(ni, ti, p) - z(nj, tj, p)) * ni.z for p in P) > TOL:
                continue
            c = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))
            c = Vector((*c, max(z(ni, ti, c), z(nj, tj, c))))
            if buried(c):
                continue
            f = found[tuple(sorted(((gi, mi), (gj, mj))))]
            f[0] += area
            f[1] = f[1] or tuple(round(q, 2) for q in c)
bad = {k: f for k, f in found.items() if f[0] >= MIN}
for ((ga, ma), (gb, mb)), (a, p) in sorted(bad.items(), key=lambda q: -q[1][0]):
    print('%8.2f  %s/%s  %s/%s  at %s' % (a, ga, ma, gb, mb, p))
print('UP-FACES', len(up), 'IN ONE PLANE', len(bad))
sys.exit(1 if bad else 0)
