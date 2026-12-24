"""Import package: a built GLB under its game name, plus the `<name>__ref` marker cube tools/studio/sort_imports.luau
looks for. The meshes' bytes stay as built; an empty parent at the origin goes.

python3 pakuj.py <built.glb> <game name>"""
import json
import os
import struct
import sys

src, name = sys.argv[1:3]
b = open(src, 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
g = json.loads(b[20:20 + n])
data = bytearray(b[28 + n:])
nodes = []
for x in g['nodes']:
    if 'mesh' in x:
        nodes.append(x)
    else:
        assert not any(x.get('translation', [0, 0, 0])), x
v, m, idx = [], [], []
for ax in range(3):
    for s in (-1, 1):
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        base = len(v)
        for p, r in q if s > 0 else q[::-1]:
            c = [0.0] * 3
            c[ax], c[(ax + 1) % 3], c[(ax + 2) % 3] = s / 2, p / 2, r / 2
            v.append(c)
            m.append([float(s) if i == ax else 0.0 for i in range(3)])
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
while len(data) % 4:
    data.append(0)
acc = []
for raw, extra in ((b''.join(struct.pack('<3f', *p) for p in v), {'componentType': 5126, 'count': 24, 'type': 'VEC3',
                    'min': [-0.5] * 3, 'max': [0.5] * 3}),
                   (b''.join(struct.pack('<3f', *p) for p in m), {'componentType': 5126, 'count': 24, 'type': 'VEC3'}),
                   (struct.pack('<36H', *idx), {'componentType': 5123, 'count': 36, 'type': 'SCALAR'})):
    g['bufferViews'].append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(raw)})
    data += raw
    acc.append(len(g['accessors']))
    g['accessors'].append({'bufferView': len(g['bufferViews']) - 1, **extra})
g['materials'].append({'name': name + '__ref', 'pbrMetallicRoughness': {'baseColorFactor': [0.216, 0.216, 0.216, 1]}})
g['meshes'].append({'name': name + '__ref', 'primitives': [{'attributes': {'POSITION': acc[0], 'NORMAL': acc[1]},
                                                            'indices': acc[2], 'material': len(g['materials']) - 1}]})
g['nodes'] = [{'name': name + '__ref', 'mesh': len(g['meshes']) - 1, 'translation': [0, 0.5, 0]}] + nodes
g['scenes'] = [{'name': 'Scene', 'nodes': list(range(len(g['nodes'])))}]
g['buffers'][0]['byteLength'] = len(data)
while len(data) % 4:
    data.append(0)
j = json.dumps(g, separators=(',', ':')).encode()
j += b' ' * (-len(j) % 4)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + '.glb')
with open(out, 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(data)) + struct.pack('<I4s', len(j), b'JSON') + j +
            struct.pack('<I4s', len(data), b'BIN\0') + data)
print('PACK', out, os.path.getsize(out))
