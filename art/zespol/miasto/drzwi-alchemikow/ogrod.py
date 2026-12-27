"""The garden on the alchemists' terrace gets its lawn and soil back (2026-12-27, seen in the game: black ground).

python3 -I ogrod.py IN.glb OUT.glb: the model's lawn (`alch_trawa*`, `alch_ziemia`) is hidden in the game, for the
city's terrain lies there, but the terrain does not reach the raised terrace. The triangles over the terrace move to
parts of their own (`alch_ogrod*`, `alch_grzadki`), which stay in sight.
"""
import copy
import json
import struct
import sys

import numpy as np

PARTS = {
    'alch_trawa__Grass': 'alch_ogrod__Grass',
    'alch_trawa_ciemna__Grass': 'alch_ogrod_ciemny__Grass',
    'alch_ziemia__Ground': 'alch_grzadki__Ground',
}
# the terrace's top inside its walls (glTF axes: x, y up, z); the lawn lay 0.02 over the black fill, which flickers
BOX = np.array([[-40.8, 7.3, -15.4], [-19.5, 8.6, 23.0]])
LIFT = 0.06
src, dst = sys.argv[1:3]
raw = open(src, 'rb').read()
n = struct.unpack('<I', raw[12:16])[0]
g = json.loads(raw[20:20 + n])
blob = bytearray(raw[28 + n:])
TYPES = {5123: np.uint16, 5125: np.uint32}


def read(i, dtype, width):
    a = g['accessors'][i]
    v = g['bufferViews'][a['bufferView']]
    at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(blob), dtype, a['count'] * width, at).reshape(-1, width)


def write(like, data):
    while len(blob) % 4:
        blob.append(0)
    raw_ = data.tobytes()
    view = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw_)}
    if 'target' in g['bufferViews'][g['accessors'][like]['bufferView']]:
        view['target'] = g['bufferViews'][g['accessors'][like]['bufferView']]['target']
    blob.extend(raw_)
    g['bufferViews'].append(view)
    a = copy.deepcopy(g['accessors'][like])
    a.update(bufferView=len(g['bufferViews']) - 1, byteOffset=0, count=len(data))
    if 'min' in a:
        a['min'], a['max'] = data.min(0).tolist(), data.max(0).tolist()
    g['accessors'].append(a)
    return len(g['accessors']) - 1


WIDTH = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def subset(prim, F, lift=0.0):
    used, back = np.unique(F, return_inverse=True)
    out = copy.deepcopy(prim)
    for key, i in prim['attributes'].items():
        a = g['accessors'][i]
        dtype = {5126: np.float32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        data = read(i, dtype, WIDTH[a['type']])[used].copy()
        if key == 'POSITION':
            data[:, 1] += lift
        out['attributes'][key] = write(i, data)
    kind = TYPES[g['accessors'][prim['indices']]['componentType']]
    out['indices'] = write(prim['indices'], back.reshape(-1, 1).astype(kind))
    return out


for i, node in list(enumerate(g['nodes'])):
    if node['name'] not in PARTS:
        continue
    prims, new = g['meshes'][node['mesh']]['primitives'], []
    for k, prim in enumerate(prims):
        P = read(prim['attributes']['POSITION'], np.float32, 3)
        F = read(prim['indices'], TYPES[g['accessors'][prim['indices']]['componentType']], 1).reshape(-1, 3)
        T = P[F]
        up = ((T >= BOX[0]) & (T <= BOX[1])).all((1, 2))
        print(node['name'], len(F), '->', int(up.sum()))
        if up.any():
            new.append(subset(prim, F[up], LIFT))
            prims[k] = subset(prim, F[~up])
    if new:
        g['meshes'].append({'name': PARTS[node['name']], 'primitives': new})
        child = {**node, 'name': PARTS[node['name']], 'mesh': len(g['meshes']) - 1}
        g['nodes'].append(child)
        for holder in g['nodes'] + g['scenes']:
            kids = holder.get('children') or holder.get('nodes')
            if kids and i in kids:
                kids.append(len(g['nodes']) - 1)
while len(blob) % 4:
    blob.append(0)
g['buffers'][0]['byteLength'] = len(blob)
text = json.dumps(g, separators=(',', ':')).encode()
text += b' ' * (-len(text) % 4)
with open(dst, 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)))
    f.write(struct.pack('<I4s', len(text), b'JSON') + text)
    f.write(struct.pack('<I4s', len(blob), b'BIN\0') + blob)
