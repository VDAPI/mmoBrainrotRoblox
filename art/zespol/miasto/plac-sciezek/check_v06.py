"""v06 against v05: nothing moved outside the fountain's middle, figures do not cut each other. Run: python3 check_v06.py"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = ['build.py', '--no-render']
import bpy
from mathutils.bvhtree import BVHTree
import build

LIMIT = 9.75  # inner edge of the basin's coping


def faces(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    res, tris, hi = {}, 0, 0.0
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        hi = max(hi, max(v.z for v in vs))
        tris += len(ob.data.polygons)
        keep = set()
        for p in ob.data.polygons:
            pts = [vs[i] for i in p.vertices]
            c = sum(pts, pts[0] * 0) / 3
            if max(abs(c.x), abs(c.y), (abs(c.x) + abs(c.y)) / math.sqrt(2)) < LIMIT or c.z > 9.6 and math.hypot(c.x, c.y) < 18:
                continue
            keep.add(tuple(sorted(tuple(round(k, 2) + 0.0 for k in v) for v in pts)))
        res[ob.name] = keep
    return res, tris, hi


a, ta, ha = faces(os.path.join(HERE, 'v05.glb'))
b, tb, hb = faces(os.path.join(HERE, 'v06.glb'))
print('TRIS', ta, tb, '%+.1f%%' % (100 * (tb / ta - 1)), 'TOP', round(ha, 2), round(hb, 2), round(hb / ha, 3))
print('NAMES same', set(a) == set(b))
for n in sorted(set(a) | set(b)):
    d = a.get(n, set()) ^ b.get(n, set())
    if d:
        print('DIFF', n, len(d), sorted(d)[:2])
build.build()
bm = build.bm
bm.verts.ensure_lookup_table()
trees = {}
for k, vs in build.PARTS.items():
    ix = {v: i for i, v in enumerate(vs)}
    fs = {f for v in vs for f in v.link_faces}
    trees[k] = BVHTree.FromPolygons([v.co for v in vs], [[ix[v] for v in f.verts] for f in fs])
    print(k, 'z', round(min(v.co.z for v in vs), 2), round(max(v.co.z for v in vs), 2),
          'r', round(max(v.co.xy.length for v in vs), 2))
ks = list(trees)
for i, k in enumerate(ks):
    for m in ks[i + 1:]:
        n = len(trees[k].overlap(trees[m]))
        if n:
            print('CUT', k, m, n)
