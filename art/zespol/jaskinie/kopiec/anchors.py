"""Ties the webs to the rock: python3 anchors.py view.json        after layout.py, whenever place.json changes.
From every rim point of a web and every loose thread (webs.json, written by build.py) a strand runs on to the nearest rock in
its direction and 3 studs into it. All strands of the spider pit are one mesh: cave_warren_web_anchors_01.glb, origin at the
pit's centre; its entry is added to place.json. Prints how deep the ends sit."""
import json, math, os, sys

import bpy, bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gobkit as K

D = json.load(open(sys.argv[1]))
WEBS = json.load(open(os.path.join(HERE, 'webs.json')))
PP = os.path.join(HERE, 'place.json')
place = [p for p in json.load(open(PP)) if 'web_anchors' not in p['glb']]
half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
N, IN, PI = len(F), 3.0, math.pi
room = next(r for r in D['rooms'] if r['i'] == 5)
O = Vector((room['x'], -room['z'], 0))


def corner(i, j):
    """floor and ceiling of a grid point; in the rock both meet half way up, as the drawn wall does"""
    if 0 <= i < N and 0 <= j < N and F[j][i] is not False:
        return F[j][i], min(C[j][i], 90)
    v = [(F[b][a] + min(C[b][a], F[b][a] + 40)) / 2 for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1)
         if 0 <= a < N and 0 <= b < N and F[b][a] is not False]
    return (sum(v) / len(v),) * 2 if v else None


def solid(p):
    """p in Blender axes of the world (x, -z, y)"""
    u, v = (p.x + half) / st, (-p.y + half) / st
    i, j = math.floor(u), math.floor(v); u -= i; v -= j
    q = [corner(i, j), corner(i + 1, j), corner(i, j + 1), corner(i + 1, j + 1)]
    if any(c is None for c in q):
        return True
    w = [(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v]
    return not sum(a * c[0] for a, c in zip(w, q)) < p.z < sum(a * c[1] for a, c in zip(w, q))


def run(p, d, far=45.0):
    """distance along d to where the next IN studs are all rock"""
    k = 0.0
    while k < far:
        if all(solid(p + d * (k + e * .5)) for e in range(int(IN * 2) + 1)):
            return k
        k += .25


# the drawn cave (the same quads caveview.py builds): how deep a point sits, measured to the nearest surface
from mathutils.bvhtree import BVHTree
V, Q = [], []
for j in range(N - 1):
    for i in range(N - 1):
        q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        if any(F[b_][a_] is not False for a_, b_ in q):
            for h in (0, 1):
                Q.append([len(V) + e for e in range(4)])
                V += [Vector((a_ * st - half, half - b_ * st, (corner(a_, b_) or (0, 0))[h])) for a_, b_ in q]
tree = BVHTree.FromPolygons(V, Q)
deep = lambda q: tree.find_nearest(q)[3] if solid(q) else 0.0


def finish(q, n):
    """run on in the rock until the end is IN studs from the drawn surface (or as deep as this rock gets in 9 studs)"""
    v = [(deep(q + n * u * .5), -u) for u in range(19)]
    u = next((-u for d_, u in v if d_ >= IN), -max(v)[1])
    return q + n * u * .5


ends, longest, already = [], 0, 0
for e in place:
    name = e['glb'].split('cave_warren_')[-1][:-7]
    if name not in WEBS:
        continue
    s = e['s'] if isinstance(e['s'], list) else [e['s']] * 3
    M = (Matrix.Translation((e['p'][0], -e['p'][2], e['p'][1])) @ Matrix.Rotation(math.radians(e['rot']), 4, 'Z') @ Matrix.Diagonal((*s, 1)))
    back = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    for hub, *rim in WEBS[name]:
        for q in rim:
            a, p = M @ Vector(hub), M @ Vector(q)
            d = (p - a).normalized()
            best = None
            for up in (0, .35, .8, 1.5):
                for bk in ((0, .4, .9, 1.6) if name != 'web_canopy' else (0,)):
                    n = (d + Vector((0, 0, up)) * (d.z > -.35) + back * bk).normalized()
                    k = run(p, n)
                    if k is not None and (best is None or k * (1 + .5 * (1 - n.dot(d))) + 3 * (1 - n.dot(d)) < best[0]):
                        best = (k * (1 + .5 * (1 - n.dot(d))) + 3 * (1 - n.dot(d)), k, n)
            if not best:
                print('NO ROCK', name, p); continue
            _, k, n = best
            end = finish(p + n * (k + IN), n)
            assert solid(end)
            longest = max(longest, k)
            already += k == 0
            r = .13 if name == 'web_canopy' else .1
            K.limb('w', p - O - n * .1, end - O, r, r * 1.7, 3)
            if k > 5:  # long strands fork before the rock
                side = n.cross(Vector((0, 0, 1)) if abs(n.z) < .9 else Vector((1, 0, 0))).normalized()
                for sg in (-1, 1):
                    m, f = p + n * k * .6, (n + side * sg * .45).normalized()
                    g = run(m, f)
                    if g is not None and g < k:
                        e2 = finish(m + f * (g + IN), f)
                        K.limb('w', m - O, e2 - O, r * .6, r, 3)
                        ends.append((m, e2))
            ends.append((p, end))
            # where the strand (or the web's own spoke) meets the rock: a fan of short threads glued to it
            o, t = (a, d) if k == 0 else (p, n)
            u = 0.0
            while not solid(o + t * u):
                u += .2
            if u < .6:
                continue
            c = o + t * (u - 1.5)
            x = t.cross(Vector((.3, .2, 1)).normalized()).normalized(); y = t.cross(x)
            for g in range(4):
                f = (t + (x * math.cos(g * PI / 2 + .6) + y * math.sin(g * PI / 2 + .6)) * 1.15).normalized()
                v = 0.0
                while v < 6 and not solid(c + f * v):
                    v += .2
                if v < 6 and u > 1.5:
                    K.limb('w', c - O, c + f * (v + .5) - O, r * .55, r * 1.1, 3)

D_ = sorted(deep(e) for _, e in ends)
print(f'depth of the ends under the drawn surface: least {D_[0]:.1f}, {sum(d_ >= IN - .05 for d_ in D_)} of {len(D_)} at {IN:.0f} or more; nearer than 1:', sum(d_ < 1 for d_ in D_))

b = K.BM['w']
bmesh.ops.triangulate(b, faces=b.faces)
lit = bpy.data.materials.new('pajeczyna'); lit.use_nodes = True
n = lit.node_tree.nodes['Principled BSDF']
n.inputs['Base Color'].default_value = (*[((int('C4CABB'[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)], 1)
n.inputs['Roughness'].default_value = .9
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
me = bpy.data.meshes.new('m'); b.to_mesh(me); me.materials.append(lit)
bpy.context.scene.collection.objects.link(bpy.data.objects.new('cave_warren_web_anchors_01_pajeczyna__SmoothPlastic', me))
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'cave_warren_web_anchors_01.glb'), export_format='GLB', export_yup=True)
place.append({'glb': 'art/zespol/jaskinie/kopiec/cave_warren_web_anchors_01.glb', 'p': [round(room['x'], 1), 0, round(room['z'], 1)], 'rot': 0, 's': 1})
json.dump(place, open(PP, 'w'), indent=0)
print(f'{len(ends)} strands, all end in the rock; {already} rims were there already; longest in the air {longest:.0f}; {len(me.polygons)} triangles')
