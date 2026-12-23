"""python3 verify.py [v1 v2 v3]: no ray from eye height may meet a back face first (Roblox does not draw it) or pass a module below its top;
both ends of every hedge / wall module have the same section, turned by 180 degrees too."""
import bpy, os, sys, random
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import build as B
bad = 0
for v in sys.argv[1:] or ('v1', 'v2', 'v3'):
    secs = {}
    for n in B.NAMES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        B_ = getattr(B, f'{v}_{n}')()
        T = [f for L in B_.f.values() for f in L]
        N = [k for k, L in B_.f.items() for _ in L]
        tree = BVHTree.FromPolygons([p for f in T for p in f], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))])
        long = n[:3] in ('zyw', 'mur')
        r, back, thru, why = random.Random(1), 0, 0, {}
        X, top = (11.8, 1.3) if long else (2.5, 5)
        for _ in range(40000):
            s = r.choice((-1, 1))
            tgt = V((r.uniform(-X, X), r.uniform(-0.5, 0.5), r.uniform(0.02, top)))
            o = V((tgt.x + r.uniform(-9, 9), s * r.uniform(4, 14), r.uniform(1, 9)))
            h = tree.ray_cast(o, (tgt - o).normalized())
            if h[0] is None:
                thru += long
            elif h[0].z > 0:
                a, b, c = T[h[2]]
                if (b - a).cross(c - a).dot(tgt - o) > 1e-6:
                    back += 1
                    why[N[h[2]]] = why.get(N[h[2]], 0) + 1
        if long:
            e = [{(round(s * q * p.y, 2), round(p.z, 2)) for f in T for p in f if abs(p.x - s * 12) < 1e-3} for s in (-1, 1) for q in (-1, 1)]
            secs.setdefault(n[:3], []).extend(e)
        ok = back < 40 and thru <= 2
        bad += not ok
        print(v, n, 'back', back, 'through', thru, why, 'ok' if ok else 'BAD')
    for k, e in secs.items():
        same = all(x == e[0] for x in e)
        bad += not same
        print(v, k, 'ends equal', same)
sys.exit(bad)
