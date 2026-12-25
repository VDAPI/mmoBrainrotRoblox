"""Loose parts of a GLB: groups of pieces that touch neither the ground nor anything that stands on it.
    /tmp/bpyenv/bin/python luzne.py v03.glb [touch=0.03] [ground=0.3]      (Blender axes: z up, the gate at -y)"""
import os
import sys

import bpy
from mathutils.bvhtree import BVHTree

path = os.path.abspath(sys.argv[1])
TOUCH = float(sys.argv[2]) if len(sys.argv) > 2 else 0.03
GROUND = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
V, T, own, up = [], [], [], []


def find(a):
    while up[a] != a:
        up[a] = up[up[a]]
        a = up[a]
    return a


def join(a, b):
    a, b = find(a), find(b)
    if a != b:
        up[a] = b


for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.endswith('__ref'):
        continue
    at = {}
    ids = []
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        k = tuple(round(c, 3) for c in p)
        if k not in at:
            at[k] = len(V)
            V.append(p)
            up.append(len(up))
        ids.append(at[k])
    o.data.calc_loop_triangles()
    for t in o.data.loop_triangles:
        q = [ids[i] for i in t.vertices]
        if len(set(q)) == 3:
            T.append(q)
            own.append(o.name)
            join(q[0], q[1])
            join(q[1], q[2])
pieces = len({find(t[0]) for t in T})
tree = BVHTree.FromPolygons(V, T)
for a, b in tree.overlap(tree):
    if a != b:
        join(T[a][0], T[b][0])
for t in T:                                    # near things: the corners, the edges' middles and the face's centre
    a, b, c = (V[i] for i in t)
    for p in (a, b, c, (a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3):
        for _, _, k, _ in tree.find_nearest_range(p, TOUCH):
            join(t[0], T[k][0])
group = {}
for t, o in zip(T, own):
    g = group.setdefault(find(t[0]), {'n': 0, 'o': set(), 'v': set()})
    g['n'] += 1
    g['o'].add(o)
    g['v'].update(t)
loose = []
for g in group.values():
    lo = [min(V[i][k] for i in g['v']) for k in range(3)]
    hi = [max(V[i][k] for i in g['v']) for k in range(3)]
    if lo[2] > GROUND:
        d = 9.9                                # how far the nearest other thing is
        ks = [k for k in range(len(T)) if T[k][0] not in g['v']]
        rest = BVHTree.FromPolygons(V, [T[k] for k in ks])
        for i in g['v']:
            d = min(d, rest.find_nearest(V[i])[3])
        loose.append((d, g['n'], sorted(g['o']), lo, hi))
print('TRIS', len(T), 'PIECES', pieces, 'GROUPS', len(group), 'LOOSE', len(loose))
for d, n, o, lo, hi in sorted(loose, key=lambda q: -q[0]):
    print('  gap %.2f  %4d tris  %s  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f' % (d, n, '+'.join(o), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
