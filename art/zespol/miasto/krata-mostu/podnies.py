"""The portcullis of Most Zamkowy drawn up under the arch (owner 2026-12-27: his head went through the bars).

python3 -I podnies.py IN.glb OUT.glb: edits only the lattice inside the `metal` mesh of city_bridge_castle_01. The
teeth end TIP over the bridge's water level (the way through is at 14.0, the arch's top at 24.3), the bars that the arch
hides are dropped, one cross bar stays.
"""
import json
import struct
import sys

import numpy as np

TIP = 22.9      # 8.9 over the way: a rider's head and some
TOOTH = 0.5
CROSS = 23.55   # the one cross bar left
SPRING, HALF, RAD = 19.0, 3.6, 0.8 * 7.2


def arch(y):
    return SPRING + max(RAD ** 2 - (abs(y) + RAD - HALF) ** 2, 0) ** 0.5


src, dst = sys.argv[1:3]
raw = open(src, 'rb').read()
n = struct.unpack('<I', raw[12:16])[0]
g = json.loads(raw[20:20 + n])
blob = bytearray(raw[28 + n:])
node = next(x for x in g['nodes'] if x['name'].startswith('city_bridge_castle_01_metal'))
prim = g['meshes'][node['mesh']]['primitives'][0]


def view(a, dtype, width, total=None):
    acc = g['accessors'][a]
    bv = g['bufferViews'][acc['bufferView']]
    start = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
    out = np.frombuffer(blob, dtype, total or acc['count'] * width, start)
    return out.reshape(-1, width)


P = view(prim['attributes']['POSITION'], np.float32, 3)
F = view(prim['indices'], np.uint16, 3, g['accessors'][prim['indices']]['count'])
# pieces: triangles joined by shared corners
_, weld = np.unique(P.round(3), axis=0, return_inverse=True)
weld = weld.reshape(-1)
root = list(range(weld.max() + 1))


def find(i):
    while root[i] != i:
        root[i] = root[root[i]]
        i = root[i]
    return i


for a, b, c in weld[F]:
    root[find(a)] = find(b)
    root[find(b)] = find(c)
part = np.array([find(i) for i in weld])
bars = 0
for k in np.unique(part):
    s = np.where(part == k)[0]
    lo, hi = P[s].min(0), P[s].max(0)
    if not (-27.45 < lo[0] and hi[0] < -26.95 and lo[1] > 17.4 and max(abs(lo[2]), abs(hi[2])) < 3.7):
        continue
    mid = (lo[2] + hi[2]) / 2
    if hi[2] - lo[2] > 0.5:  # a cross bar: the third one becomes the only one
        keep = abs((lo[1] + hi[1]) / 2 - 20.75) < 0.2
        if keep:
            P[s, 1] += CROSS - (lo[1] + hi[1]) / 2
            w = np.sqrt(RAD ** 2 - (CROSS + 0.09 - SPRING) ** 2) - (RAD - HALF)
            P[s, 2] = np.sign(P[s, 2]) * w
    else:
        keep = arch(mid) - TIP - TOOTH > 0.1
        if keep and hi[1] - lo[1] < 0.7:  # a tooth
            t = (P[s, 1] - lo[1]) / (hi[1] - lo[1])
            P[s, 1] = TIP + TOOTH * t
        elif keep:
            top = P[s, 1] > (lo[1] + hi[1]) / 2
            P[s, 1] = np.where(top, arch(mid) + 0.1, TIP + TOOTH)
    if not keep:
        P[s] = P[s[0]]  # no area
    bars += 1
    print('kept' if keep else 'dropped', lo.round(2), hi.round(2), '->', P[s].min(0).round(2), P[s].max(0).round(2))
print(bars, 'pieces')
# the dropped pieces' triangles go: F is compacted in place and its count cut
a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
good = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-7
left = F[good].copy()
print(len(F), '->', len(left), 'triangles')
F[:len(left)] = left
g['accessors'][prim['indices']]['count'] = int(len(left) * 3)
used = P[np.unique(left)]
# unused corners move onto a used one so the box is right
idle = np.setdiff1d(np.arange(len(P)), np.unique(left))
P[idle] = used[0]
acc = g['accessors'][prim['attributes']['POSITION']]
acc['min'], acc['max'] = [float(v) for v in P.min(0)], [float(v) for v in P.max(0)]
js = json.dumps(g, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
open(dst, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)
