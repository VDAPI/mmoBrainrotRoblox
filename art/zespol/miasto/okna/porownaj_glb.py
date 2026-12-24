"""Numeric comparison of two GLBs: mesh names, triangles, box per mesh, whole box, base colours, pivots.
   python3 porownaj_glb.py old.glb new.glb"""
import json, struct, sys


def read(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n])
    par = {c: i for i, x in enumerate(g['nodes']) for c in x.get('children', [])}
    out = {}
    for i, x in enumerate(g['nodes']):
        t = [0, 0, 0]
        k = i
        while k is not None:
            t = [a + c for a, c in zip(t, g['nodes'][k].get('translation', [0, 0, 0]))]
            k = par.get(k)
        if 'mesh' not in x:
            out['(empty) ' + x['name']] = (0, t, t, None)
            continue
        tris, lo, hi, col = 0, [1e9] * 3, [-1e9] * 3, []
        for p in g['meshes'][x['mesh']]['primitives']:
            a = g['accessors'][p['attributes']['POSITION']]
            tris += g['accessors'][p['indices']]['count'] // 3
            lo = [min(u, v + w) for u, v, w in zip(lo, a['min'], t)]
            hi = [max(u, v + w) for u, v, w in zip(hi, a['max'], t)]
            if 'material' not in p:      # the marker cube of tools/kit/town_models.py
                continue
            m = g['materials'][p['material']]
            col.append((m['name'], tuple(round(c, 3) for c in m['pbrMetallicRoughness'].get('baseColorFactor', [1] * 4))))
        out[x['name']] = (tris, lo, hi, col)
    return out


a, b = read(sys.argv[1]), read(sys.argv[2])
r = lambda v: [round(x, 3) for x in v]
print('NAMES', 'identical' if set(a) == set(b) else 'DIFFER -%s +%s' % (sorted(set(a) - set(b)), sorted(set(b) - set(a))), len(b))
box = [[f(v[1 + k][i] for v in d.values() if v[3]) for i in range(3)] for d in (a, b) for k, f in ((0, min), (1, max))]
print('BOX', r(box[0]), r(box[1]), '->', r(box[2]), r(box[3]))
print('TRIS', sum(v[0] for v in a.values()), '->', sum(v[0] for v in b.values()))
same = 0
for k in sorted(set(a) & set(b)):
    A, B = a[k], b[k]
    d = max(abs(x - y) for x, y in zip(A[1] + A[2], B[1] + B[2]))
    if A[0] == B[0] and d < 0.002 and A[3] == B[3]:
        same += 1
    else:
        print('  %-38s tris %5d -> %5d  box moved %.3f%s' % (k, A[0], B[0], d, '' if A[3] == B[3] else '  MATERIAL DIFFERS'))
print('UNCHANGED meshes', same)
