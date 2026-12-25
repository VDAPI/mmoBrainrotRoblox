"""Turns the inside-out solids of finished import GLBs right side out, in place of a rebuild (R38). Roblox draws a mesh
from its front only, so such a beam showed its far wall: dotted lines and holes in the game, whole in Blender's renders.
Only closed solids with a negative signed volume and end-less wooden beams (a tube of 8 triangles, `tube`) are turned; cloth,
panes, leaves and the inner walls of rooms (KEEP) stay. Names, box and pivot do not change.
   python3 odwroc.py OUT_DIR a.glb [b.glb ...]"""
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sprawdz_belki import judge, pieces  # noqa: E402

KEEP = ('wewn', 'sala', 'strop', '__ref')
SIZES = {5126: 4, 5123: 2, 5125: 4, 5121: 1}


def closed(P, T):
    _, w = np.unique(np.round(P[T.ravel()], 4), axis=0, return_inverse=True)
    w = w.reshape(-1, 3)
    e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), axis=1)
    return bool((np.unique(e, axis=0, return_counts=True)[1] % 2 == 0).all())


def tube(P, T):
    """An end-less beam: its walls face each other in pairs. A soffit, a room's lining or a target's face do not (R39)."""
    if len(T) != 8:
        return False
    k = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    return bool(np.linalg.norm(k.sum(0)) < 0.12 * np.linalg.norm(k, axis=1).sum())


def turn(path, out):
    b = bytearray(open(path, 'rb').read())
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])

    def view(i, k):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        assert 'sparse' not in a and 'byteStride' not in v, path
        t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]
        at = 28 + n + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(b, t, a['count'] * {'SCALAR': 1, 'VEC3': 3}[a['type']], at).reshape(-1, k)
    done, turned, big = set(), {}, []
    for x in g['nodes']:
        if 'mesh' not in x or any(k in x['name'] for k in KEEP):
            continue
        for p in g['meshes'][x['mesh']]['primitives']:
            if p['indices'] in done:
                continue
            done.add(p['indices'])
            P = view(p['attributes']['POSITION'], 3).astype(float)
            F, N = view(p['indices'], 3), view(p['attributes']['NORMAL'], 3)
            row = {tuple(f): i for i, f in enumerate(F.tolist())}
            for T in pieces(P, F.astype(int)):
                if judge(P, T) >= 0 or not (closed(P, T) or ('Wood' in x['name'] and tube(P, T))):
                    continue
                size = np.ptp(P[T.ravel()], axis=0)
                if size.min() < 0.05:       # a sheet, not a beam
                    continue
                if np.sort(size)[1] > 8:
                    big.append((x['name'], [round(float(s), 1) for s in size]))
                for f in T.tolist():
                    F[row[tuple(f)]] = (f[0], f[2], f[1])
                N[np.unique(T)] *= -1
                turned[x['name']] = turned.get(x['name'], 0) + 1
    if turned:
        open(out, 'wb').write(b)
    print('%-28s turned %4d %s%s' % (os.path.basename(path), sum(turned.values()), turned, ' BIG %s' % big if big else ''))


if __name__ == '__main__':
    for path in sys.argv[2:]:
        turn(path, os.path.join(sys.argv[1], os.path.basename(path)))
