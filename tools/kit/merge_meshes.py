"""Draws a city building with fewer meshes (2027-01-01, lagi): the meshes of one material become one mesh with their
colours in the vertices, so Roblox draws the building in a third of the calls. Same triangles, same place, same look;
which meshes may join is tools/merge_plan.luau's. Studio trial 2027-01-01 (the pawnshop: 51 -> 15 draw calls): Import 3D
keeps COLOR_0 and shows its numbers as sRGB, so they are written that way, not linear as glTF says.

Reads <dir>/<name>.glb (the import file town_models.py wrote) and writes <out>/<name>_lt.glb for the data's `lighter`
(Util/TownModels: it stands for the building once it is imported), and its row in town_model_costs.json.

    python3 tools/kit/merge_meshes.py <dir> <out> city_pawnshop_01 ...

<dir> holds the accepted import file (git history of art/zespol/miasto/do_importu) where there is one: the art run again
may be cut a little differently.

KitPaint's tone is baked in: after a change of KitPaint or of the building's colours run it again and import again.
Plain Python 3 with numpy, and lune."""
import json
import os
import struct
import subprocess
import sys
import tempfile

import numpy as np

import model_costs

LIMIT = 19000  # triangles of one mesh (Import 3D takes 20 000)
TYPES = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def read(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def values(j, blob, i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    assert 'sparse' not in a and not a.get('normalized')
    t, w = np.dtype(TYPES[a['componentType']]), WIDTH[a['type']]
    at, step = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', w * t.itemsize)
    return np.ndarray((a['count'], w), t, blob, at, (step, t.itemsize))


def meshes(j, blob):
    """(name, positions, normals, triangles) of every mesh, in the file's own frame."""
    def walk(i, m):
        n = j['nodes'][i]
        m = m @ np.array(model_costs.local(n), float)
        if 'mesh' in n:
            parts = []
            for p in j['meshes'][n['mesh']]['primitives']:
                assert p.get('mode', 4) == 4
                v = values(j, blob, p['attributes']['POSITION']) @ m[:3, :3].T + m[:3, 3]
                k = values(j, blob, p['attributes']['NORMAL']) @ np.linalg.inv(m[:3, :3])
                k = k / np.maximum(np.linalg.norm(k, axis=1, keepdims=True), 1e-9)
                f = values(j, blob, p['indices'])[:, 0].astype('<u4').reshape(-1, 3)
                parts.append((v, k, f[:, ::-1] if np.linalg.det(m[:3, :3]) < 0 else f))
            yield (n['name'], *join(parts))
        for c in n.get('children', ()):
            yield from walk(c, m)
    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        yield from walk(r, np.eye(4))


def join(parts):
    """Parts of (positions, normals, triangles[, colours]) as one."""
    at, moved = 0, []
    for p in parts:
        moved.append([p[0], p[1], p[2] + np.uint32(at), *p[3:]])
        at += len(p[0])
    return [np.concatenate(c) for c in zip(*moved)]


def write(path, items):
    blob, views, accs, out, nodes = b'', [], [], [], []

    def put(a, typ, comp, target):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target})
        blob += a.tobytes()
        accs.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': len(a), 'type': typ})
        return len(accs) - 1

    for name, v, k, f, *c in items:
        v = v.astype('<f4')
        at = {'POSITION': put(v, 'VEC3', 5126, 34962), 'NORMAL': put(k.astype('<f4'), 'VEC3', 5126, 34962)}
        accs[at['POSITION']].update(min=v.min(0).tolist(), max=v.max(0).tolist())
        if c:
            at['COLOR_0'] = put(c[0].astype('<f4'), 'VEC4', 5126, 34962)
        prim = {'attributes': at, 'indices': put(f.astype('<u4').ravel(), 'SCALAR', 5125, 34963), 'material': 0}
        out.append({'name': name, 'primitives': [prim]})
        nodes.append({'name': name, 'mesh': len(out) - 1})
    blob += b'\0' * (-len(blob) % 4)
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes,
         'meshes': out, 'materials': [{'name': 'plain', 'pbrMetallicRoughness': {'metallicFactor': 0}}],
         'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    t = json.dumps(j).encode()
    t += b' ' * (-len(t) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(blob)) + struct.pack('<I4s', len(t), b'JSON') + t
                + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def plan_of(name, names):
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, 'names.json'), os.path.join(d, 'plan.json')
        json.dump(names, open(a, 'w'))
        subprocess.run(['lune', 'run', 'tools/merge_plan.luau', name, a, b], cwd=model_costs.ROOT, check=True)
        return json.load(open(b))


def merge(name, source, out):
    new = name + '_lt'
    items = list(meshes(*read(source)))
    plan = plan_of(name, [i[0] for i in items])
    kept, groups = [], {}
    for mesh, v, k, f in items:
        p = plan.get(mesh)
        if p:
            color = np.tile([*p['color'], 1.0], (len(v), 1))
            packs = groups.setdefault(p['into'], [[]])
            if packs[-1] and sum(len(q[2]) for q in packs[-1]) + len(f) > LIMIT:
                packs.append([])
            packs[-1].append((v, k, f, color))
        else:
            kept.append((mesh.replace(name + '__ref', new + '__ref'), v, k, f))
    merged = []
    for into, packs in sorted(groups.items()):
        base, material = into.rsplit('__', 1)
        merged += [('%s%s__%s' % (base, '_%d' % n if n else '', material), *join(p)) for n, p in enumerate(packs)]
    path = os.path.join(out, new + '.glb')
    write(path, kept + merged)
    data = open(path, 'rb').read()
    was, now = model_costs.measure(name, open(source, 'rb').read()), model_costs.measure(new, data)
    total = [sum(m[1] for m in r['meshes']) for r in (was, now)]
    assert total[0] == total[1] and abs(was['h'] - now['h']) < 0.02 and abs(was['w'] - now['w']) < 0.02, (name, was, now)
    print('%s: %d -> %d meshes, %d triangles, biggest %d' % (
        new, len(was['meshes']), len(now['meshes']), total[1], max(m[1] for m in now['meshes'])))
    return new, now


def main():
    source, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    costs = json.load(open(model_costs.OUT))
    for name in names:
        new, row = merge(name, os.path.join(source, name + '.glb'), out)
        costs[new] = {'src': 'art/zespol/miasto/do_importu/%s.glb' % new, **row}
    with open(model_costs.OUT, 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t"%s": %s' % (k, json.dumps(costs[k], separators=(',', ':')))
                                   for k in sorted(costs)) + '\n}\n')


if __name__ == '__main__':
    main()
