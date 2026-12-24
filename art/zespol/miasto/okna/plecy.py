"""Back faces a player would look at: rays from round the model; the share of first hits on the back of a face, per mesh
(Roblox draws no backs: a high share = a mesh inside out).   python3 plecy.py a.glb [...]"""
import math, sys
from collections import Counter
import bpy  # noqa: brings mathutils
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from sprawdz_belki import meshes

for path in sys.argv[1:]:
    V, T, N = [], [], []
    for name, P, F in meshes(path):
        T += (F + len(V)).tolist()
        V += [Vector(p) for p in P]
        N += [name] * len(F)
    tree = BVHTree.FromPolygons(V, T, epsilon=0.0)
    lo, hi = np.min(V, 0), np.max(V, 0)
    mid, R = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo)) / 2
    rng = np.random.default_rng(3)
    hit, back = Counter(), Counter()
    for k in range(48):
        a, el = k * 2.399963, math.radians((5, 20, 40, 60)[k % 4])
        d = Vector((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)))
        u = d.cross(Vector((0, 1, 0))).normalized()
        w = u.cross(d)
        for x, y in rng.uniform(-R, R, (2500, 2)):
            p, n, i, _ = tree.ray_cast(mid + d * R * 3 + u * x + w * y, -d)
            if p is not None:
                t = [V[j] for j in T[i]]
                hit[N[i]] += 1
                back[N[i]] += (t[1] - t[0]).cross(t[2] - t[0]).dot(d) < 0
    print('%-26s backs %.1f%%  %s' % (path.split('/')[-1], 100 * sum(back.values()) / sum(hit.values()),
          {k.split('__')[0]: '%d/%d' % (v, hit[k]) for k, v in back.most_common(8) if v > 0.02 * hit[k] and v > 5}))
