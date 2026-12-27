"""The two door leaves of the House of the Alchemists stood up (owner 2026-12-27: "a big table blocks the door").

python3 -I postaw.py IN.glb OUT.glb: build.py gave the leaf's height as its width, so both lay flat across the doorway
at chest height. Every leaf keeps its middle and its line from the hinge; its two short sides are swapped, and the iron
straps get thick enough to show on it.
"""
import json
import math
import struct
import sys

import numpy as np

HIGH, THICK, STRAP = 8.4, 0.22, 0.4
src, dst = sys.argv[1:3]
raw = open(src, 'rb').read()
n = struct.unpack('<I', raw[12:16])[0]
g = json.loads(raw[20:20 + n])
head, blob = raw[:28 + n], bytearray(raw[28 + n:])


def view(a, dtype, count):
    acc = g['accessors'][a]
    bv = g['bufferViews'][acc['bufferView']]
    return np.frombuffer(blob, dtype, count, bv.get('byteOffset', 0) + acc.get('byteOffset', 0))


done = 0
for node in g['nodes']:
    if 'mesh' not in node or not any(k in node['name'] for k in ('alch_drzwi__', 'alch_metal__')):
        continue
    for prim in g['meshes'][node['mesh']]['primitives']:
        acc = g['accessors'][prim['attributes']['POSITION']]
        P = view(prim['attributes']['POSITION'], np.float32, acc['count'] * 3).reshape(-1, 3)
        ix = g['accessors'][prim['indices']]
        F = view(prim['indices'], {5123: np.uint16, 5125: np.uint32}[ix['componentType']], ix['count']).reshape(-1, 3)
        _, w = np.unique(P.round(3), axis=0, return_inverse=True)
        w = w.reshape(-1)
        root = list(range(int(w.max()) + 1))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i

        for a, b, c in w[F]:
            root[find(a)] = find(b)
            root[find(b)] = find(c)
        part = np.array([find(i) for i in w])
        for k in np.unique(part):
            s = np.where(part == k)[0]
            q = P[s]
            mid = (q.min(0) + q.max(0)) / 2
            size = q.max(0) - q.min(0)
            leaf = 'drzwi' in node['name'] and size[1] < 0.5 and size[0] > 8
            strap = 'metal' in node['name'] and size[1] < 0.35 and 2.2 < size[2] < 3.2 and 3 < abs(mid[0]) < 4 and mid[2] > 14
            if not (leaf or strap):
                continue
            # the leaf opens 105 degrees: from its hinge outward (+z) and away from the doorway
            side = math.copysign(1, mid[0])
            along = np.array([side * math.sin(math.radians(15)), 0, math.cos(math.radians(15))])
            across = np.array([along[2], 0, -along[0]])
            d = q - mid
            u, v, h = d @ along, d @ across, d[:, 1]
            if leaf:
                v, h = v * THICK / HIGH, h * HIGH / THICK
            else:
                v = v * STRAP / 0.22
            P[s] = mid + np.outer(u, along) + np.outer(v, across) + np.outer(h, [0, 1, 0])
            done += 1
            print(node['name'], q.min(0).round(1), q.max(0).round(1), '->', P[s].min(0).round(1), P[s].max(0).round(1))
        acc['min'], acc['max'] = [float(x) for x in P.min(0)], [float(x) for x in P.max(0)]
assert done == 8, done
js = json.dumps(g, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
open(dst, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)
