"""How many triangles of two GLBs with the same surfaces look the other way: python3 roznica_scian.py old.glb new.glb"""
import sys
from collections import Counter
import numpy as np
from sprawdz_belki import meshes, pieces, judge


def tris(path):
    c = Counter()
    for name, P, F in meshes(path):
        for t in np.round(P[F], 3):
            n = np.cross(t[1] - t[0], t[2] - t[0])
            n = tuple(np.round(n / max(np.linalg.norm(n), 1e-9), 2) + 0.0)
            c[(tuple(np.round(t.mean(0), 2) + 0.0), n)] += 1
    return c


def left(path):
    return sum(judge(P, T) < 0 for _, P, F in meshes(path) for T in pieces(P, F))


a, b = tris(sys.argv[1]), tris(sys.argv[2])
print('%-36s tris %5d -> %5d  turned %4d  pieces inside out %3d -> %d' % (
    sys.argv[2].split('/')[-1], sum(a.values()), sum(b.values()), sum((a - b).values()), left(sys.argv[1]), left(sys.argv[2])))
