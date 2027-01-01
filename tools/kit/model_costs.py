"""Measures the city's Blender models for tools/TownCells.luau (2026-12-23, miasto-plynnosc): meshes, triangles and mesh
sizes of every model of Data/KitColors and Data/Town/Models, read from the accepted GLB files (the working tree or any
commit of the git history: the import files are removed once they are in the place). Writes
tools/kit/town_model_costs.json, one model per line:
  "<model>": { "src": "<glb>", "h": height, "w": widest side (studs of the GLB, the `__ref` marker in),
               "meshes": [["<mesh>", triangles, longest side], ...] }
A mesh with several materials counts once per material (Import 3D makes one MeshPart of each). Plain Python 3, no
Blender: python3 tools/kit/model_costs.py
"""
import json
import os
import re
import struct
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = os.path.join(ROOT, 'src/shared/Data/Town/Models')
OUT = os.path.join(ROOT, 'tools/kit/town_model_costs.json')
# models whose data was written from the art's build.py: the import file it exported
GAME = 'art/zespol/pvp/arena/game/%s.glb'
FIXED = {n: GAME % n for n in ('city_arena_01', 'city_arenacleric_01', 'city_arenahunter_01', 'city_arenamage_01',
                               'city_arenawarrior_01')}
FIXED.update({n: 'art/zespol/miasto/do_importu/%s.glb' % n for n in (  # miasto-lzejsze
    'city_arena_lt_01', 'city_arenacleric_lt_01', 'city_arenahunter_lt_01', 'city_arenamage_lt_01',
    'city_arenawarrior_lt_01',
    'city_archery_01_lt', 'city_clothhall_01_lt', 'city_pawnshop_01_lt')})  # merge_meshes.py


def git(*args):
    return subprocess.run(['git', '-C', ROOT, *args], capture_output=True, check=True).stdout


def read(path):
    if os.path.exists(os.path.join(ROOT, path)):
        return open(os.path.join(ROOT, path), 'rb').read()
    commit = git('log', '--all', '-1', '--format=%H', '--diff-filter=AM', '--', path).decode().strip()
    return git('show', '%s:%s' % (commit, path))


def sources():
    out = dict(FIXED)
    for line in open(os.path.join(ROOT, 'src/shared/Data/KitColors.luau'), encoding='utf-8'):
        m = re.match(r'\t(\w+) = table\.freeze\(\{ -- (\S+) (\S+\.glb)', line)
        if m:
            out[m[1]] = '/%s/%s' % (m[2], m[3])
    for name in sorted(os.listdir(MODELS)):
        head = open(os.path.join(MODELS, name), encoding='utf-8').read(500)
        m = re.search(r'(\S+\.glb) \((?:miasto|pvp)\.([\w-]+)', head)
        out[name[:-5]] = '/%s/%s' % (m[2], m[1])
    return out


def matmul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def local(node):
    if 'matrix' in node:
        m = node['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    s = node.get('scale', [1, 1, 1])
    t = node.get('translation', [0, 0, 0])
    rot = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
           [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
           [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[rot[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]


def measure(name, data):
    assert data[:4] == b'glTF', name
    gltf = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
    nodes, acc = gltf['nodes'], gltf['accessors']
    meshes, lo, hi = [], [1e9] * 3, [-1e9] * 3
    # several kit models in one file: the subtree of the parent named after the model
    own = [i for i, n in enumerate(nodes) if n.get('name') == name and n.get('children')]
    children = {c for n in nodes for c in n.get('children', [])}
    unit = [[float(r == c) for c in range(4)] for r in range(4)]
    stack = [(i, unit) for i in (own[:1] or [i for i in range(len(nodes)) if i not in children])]
    while stack:
        i, parent = stack.pop()
        m = matmul(parent, local(nodes[i]))
        stack += [(c, m) for c in nodes[i].get('children', [])]
        if 'mesh' not in nodes[i]:
            continue
        for p in gltf['meshes'][nodes[i]['mesh']]['primitives']:
            box = acc[p['attributes']['POSITION']]
            pts = [[(box['min'], box['max'])[(k >> a) & 1][a] for a in range(3)] + [1] for k in range(8)]
            pts = [[sum(m[r][c] * q[c] for c in range(4)) for r in range(3)] for q in pts]
            a = [min(q[r] for q in pts) for r in range(3)]
            b = [max(q[r] for q in pts) for r in range(3)]
            lo, hi = [min(u, v) for u, v in zip(lo, a)], [max(u, v) for u, v in zip(hi, b)]
            tris = (acc[p['indices']] if 'indices' in p else box)['count'] // 3
            meshes.append([nodes[i].get('name', '?'), tris, round(max(v - u for u, v in zip(a, b)), 2)])
    size = [v - u for u, v in zip(lo, hi)]  # glTF: y up
    return {'h': round(size[1], 2), 'w': round(max(size[0], size[2]), 2), 'meshes': sorted(meshes)}


def main():
    files = set(git('log', '--all', '--format=', '--name-only', '--diff-filter=AM', '--', '*.glb').decode().split('\n'))
    # the exports not committed yet
    files |= set(git('ls-files', '-co', '--exclude-standard', '--', '*.glb').decode().split('\n'))
    rows = []
    for name, tail in sorted(sources().items()):
        ends = ('/do_importu/%s.glb' % name, tail)
        path = FIXED.get(name) or next(f for e in ends for f in sorted(files) if f.endswith(e))
        rows.append('\t"%s": %s' % (name, json.dumps({'src': path, **measure(name, read(path))}, separators=(',', ':'))))
    with open(OUT, 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join(rows) + '\n}\n')
    print(len(rows), 'models ->', OUT)


if __name__ == '__main__':
    main()
