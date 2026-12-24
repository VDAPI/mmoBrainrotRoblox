"""Counts the boxes that are inside out in a GLB: every connected piece (corners welded by place) whose faces all look at
its own middle (closed: signed volume < 0; a box without its ends: the same sum over the open shell).
   python3 sprawdz_belki.py a.glb [b.glb ...]"""
import json, struct, sys
import numpy as np


def meshes(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])
    data = b[28 + n:]

    def acc(i):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]
        k = {'SCALAR': 1, 'VEC3': 3, 'VEC2': 2, 'VEC4': 4}[a['type']]
        return np.frombuffer(data, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    for x in g['nodes']:
        if 'mesh' in x and '__ref' not in x['name']:
            for p in g['meshes'][x['mesh']]['primitives']:
                yield x['name'], acc(p['attributes']['POSITION']).astype(float), acc(p['indices']).reshape(-1, 3).astype(int)


def pieces(P, F):
    _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    w = w.ravel()
    par = list(range(w.max() + 1))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for a, b, c in w[F]:
        ra = find(a)
        par[find(b)] = ra
        par[find(c)] = find(ra)
    out = {}
    for f in F:
        out.setdefault(find(w[f[0]]), []).append(f)
    return [np.array(v) for v in out.values()]


def judge(P, T):
    """-1 inside out, 1 right way, 0 mixed or flat"""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    q, w = np.unique(np.round(P[T.ravel()], 4), axis=0, return_inverse=True)
    w = w.reshape(-1, 3)
    e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), axis=1)
    if len(q) > 3 and (np.unique(e, axis=0, return_counts=True)[1] % 2 == 0).all():      # closed: signed volume
        vol = (np.cross(a, b) * c).sum() / 6
        return 0 if abs(vol) < 1e-6 else -1 if vol < 0 else 1
    mid = q.mean(0)
    s = (np.cross(b - a, c - a) * ((a + b + c) / 3 - mid)).sum(1)
    e = np.abs(s) > 1e-7
    if not e.any() or len(q) < 6:
        return 0
    return -1 if (s[e] < 0).all() else 1 if (s[e] > 0).all() else 0


if __name__ == '__main__':
    for path in sys.argv[1:]:
        tot = bad = tb = tt = 0
        per = {}
        for name, P, F in meshes(path):
            tt += len(F)
            for T in pieces(P, F):
                j = judge(P, T)
                tot += j != 0
                if j < 0:
                    bad += 1
                    tb += len(T)
                    per[name] = per.get(name, 0) + 1
        print('%-34s inside out %4d of %4d pieces (%5d of %6d tris) %s' % (path.split('/miasto/')[-1], bad, tot, tb, tt, per))
