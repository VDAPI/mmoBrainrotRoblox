"""miasto.gory-horyzont (R25, prefix gora): four far massifs closing the town's horizon, seen from 900-1700 studs.

    python3 build.py                     -> v1_a.glb .. v1_d.glb
    python3 build.py render [px spp dir] -> v1_1.png (dusk), v1_2.png (day), v1_3.png (the four without haze), v1_4.png (a, close)

Axes: 1 unit = 1 stud, Z up, the seen face to -Y, pivot = centre of the base box, base z = 0, open underneath.
A massif is a skeleton of ridges (a crest and the spurs running down from it, each with ribs of its own). The height
field is the highest ridge over every point, falling away faster near the crest (hollow faces, gullies where two ridges
meet). The field is then collapsed to large uneven facets, so the edges stay on the crests and in the gullies.
"""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, noise, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 7.0
LIMIT = 900
COL = {'skala': ('6C737C', 'Rock'), 'skala_ciemna': ('4B525C', 'Rock'), 'snieg': ('F2F5F8', 'Snow')}

# crest: (x, y, z) from left to right; peaks and saddles never evenly spaced or equally high.
# spurs: (crest point index, [(x, y, z), ...]) running down from that point; the front ones (y < 0) are seen.
# steep = how hard the faces fall off; line = where the snow starts; tris = the collapse's target; w, d, h = the box.
SPREAD = 1.22              # the spurs run this much further out than written below
M = {
    'a': dict(w=900, d=680, h=560, seed=11, tris=885, steep=1.0, line=0.45,
              crest=[(-440, 60, 20), (-345, 25, 165), (-262, 45, 330), (-222, 40, 318), (-150, 5, 372), (-88, 24, 432),
                     (-34, -8, 566), (-6, 10, 512), (28, 26, 498), (58, 44, 372), (118, 28, 346), (184, 6, 418), (204, 30, 322),
                     (300, 60, 190), (380, 30, 110), (445, 50, 10)],
              spurs=[(2, [(-285, -60, 215), (-335, -150, 95), (-350, -240, 0)]),
                     (4, [(-172, -85, 250), (-150, -170, 130), (-190, -270, 0)]),
                     (6, [(-62, -70, 430), (-28, -135, 285), (-58, -205, 160), (-20, -290, 0)]),
                     (8, [(74, -62, 330), (92, -140, 180), (75, -225, 70), (112, -280, 0)]),
                     (11, [(215, -70, 275), (250, -140, 150), (238, -230, 40), (270, -270, 0)]),
                     (13, [(335, -60, 100), (380, -150, 0)]),
                     (6, [(-60, 120, 330), (-20, 260, 20)]), (2, [(-290, 160, 150), (-300, 250, 0)]),
                     (11, [(200, 140, 210), (240, 260, 0)])]),
    'b': dict(w=1100, d=540, h=420, seed=23, tris=885, steep=1.0, line=0.45,
              crest=[(-545, 20, 10), (-470, 45, 130), (-412, 12, 226), (-338, 18, 345), (-318, 28, 232), (-250, 48, 205),
                     (-196, 24, 262), (-150, 0, 424), (-118, 16, 384), (-56, 30, 330), (-6, 40, 238), (62, 26, 250),
                     (84, 4, 378), (128, 26, 318), (222, 52, 176), (272, 28, 206), (330, 8, 306), (350, 30, 200),
                     (452, 40, 120), (548, 20, 5)],
              spurs=[(3, [(-385, -70, 215), (-430, -150, 80), (-425, -215, 0)]),
                     (5, [(-262, -50, 130), (-290, -140, 45), (-280, -190, 0)]),
                     (7, [(-150, -65, 300), (-112, -140, 160), (-150, -235, 0)]),
                     (9, [(-20, -60, 190), (12, -150, 70), (-10, -210, 0)]),
                     (12, [(118, -60, 250), (162, -130, 125), (142, -225, 0)]),
                     (15, [(268, -60, 130), (262, -150, 0)]),
                     (16, [(358, -70, 190), (412, -150, 60), (420, -200, 0)]),
                     (7, [(-130, 130, 220), (-100, 235, 0)]), (3, [(-350, 130, 160), (-380, 215, 0)]),
                     (12, [(120, 130, 180), (130, 225, 0)]), (16, [(330, 120, 140), (340, 205, 0)])]),
    'c': dict(w=800, d=650, h=480, seed=37, tris=885, steep=1.0, line=0.45,
              crest=[(-395, 40, 5), (-318, 20, 120), (-240, 42, 205), (-196, 26, 268), (-146, 4, 392), (-98, -10, 438),
                     (-62, 32, 296), (2, 42, 262), (50, 26, 330), (104, 28, 356), (128, -4, 486), (170, 18, 424),
                     (222, 44, 236), (268, 30, 214), (330, 40, 96), (398, 30, 5)],
              spurs=[(2, [(-275, -65, 120), (-300, -170, 0)]),
                     (4, [(-158, -65, 320), (-178, -140, 170), (-150, -215, 75), (-190, -275, 0)]),
                     (5, [(-62, -70, 250), (-50, -150, 120), (-72, -235, 0)]),
                     (8, [(38, -55, 235), (60, -140, 110), (28, -240, 0)]),
                     (10, [(172, -66, 340), (150, -138, 210), (192, -212, 85), (172, -280, 0)]),
                     (12, [(268, -60, 135), (300, -170, 0)]),
                     (4, [(-120, 130, 250), (-150, 260, 0)]), (10, [(140, 130, 260), (170, 260, 0)])]),
    'd': dict(w=1000, d=600, h=300, seed=53, tris=885, steep=0.72, line=0.47,
              crest=[(-495, 10, 5), (-405, 40, 88), (-322, 15, 176), (-282, 22, 160), (-205, 45, 128), (-122, 20, 212),
                     (-62, 0, 252), (-28, 14, 240), (38, 32, 262), (92, 5, 304), (124, 20, 240), (205, 50, 168),
                     (262, 30, 190), (300, 22, 150), (392, 45, 72), (498, 20, 5)],
              spurs=[(2, [(-352, -70, 110), (-392, -160, 30), (-380, -210, 0)]),
                     (4, [(-222, -60, 75), (-250, -160, 0)]),
                     (6, [(-92, -75, 175), (-140, -150, 85), (-120, -250, 0)]),
                     (8, [(18, -70, 160), (30, -160, 65), (-10, -240, 0)]),
                     (9, [(140, -70, 205), (128, -140, 110), (182, -250, 0)]),
                     (12, [(292, -70, 105), (330, -150, 25), (320, -210, 0)]),
                     (6, [(-70, 130, 130), (-90, 250, 0)]), (9, [(110, 130, 150), (120, 250, 0)]),
                     (2, [(-320, 130, 80), (-340, 220, 0)]), (12, [(270, 120, 80), (280, 220, 0)])]),
}

CREST = 2.0                # the fall beside the crest


def fbm(x, y, s, seed, octaves=3):
    return noise.fractal(Vector((x / s, y / s, seed * 7.3)), 1.0, 2.0, octaves)


def skeleton(m, r):
    """Segments (p, q, fall): crest, spurs, and short ribs branching off the front spurs."""
    seg = []
    crest = [Vector(p) for p in m['crest']]
    for a, b in zip(crest, crest[1:]):
        seg.append((a, b, CREST))
    for i, pts in m['spurs']:
        line = [crest[i]] + [Vector((x, y * SPREAD, z)) for x, y, z in pts]
        front = pts[-1][1] < 0
        for a, b in zip(line, line[1:]):
            seg.append((a, b, 1.45 if front else 1.7))
        if not front:
            continue
        side = r.choice((-1, 1))
        for a, b in zip(line, line[1:]):
            if a.z < 90:
                continue
            p = a.lerp(b, r.uniform(0.35, 0.75))
            d = (b - a).to_2d().normalized()
            d.rotate(Matrix.Rotation(side * r.uniform(0.75, 1.1), 2))
            run = r.uniform(55, 95) * (0.6 + p.z / m['h'])
            q = Vector((p.x + d.x * run, p.y + d.y * run, max(p.z - run * r.uniform(0.95, 1.3), 0)))
            seg.append((p, q, 1.75))
            side = -side
    # couloir ribs straight off the crest, between the spurs
    for a, b in zip(crest, crest[1:]):
        if min(a.z, b.z) < 0.35 * m['h'] or (b - a).length < 45:
            continue
        p = a.lerp(b, r.uniform(0.3, 0.7))
        run = r.uniform(60, 100)
        seg.append((p, Vector((p.x + r.uniform(-35, 35), p.y - run, p.z - run * r.uniform(1.0, 1.3))), 1.9))
    return seg


def field(m):
    """Height over a grid (X, Y, Z arrays), before the collapse."""
    r = random.Random(m['seed'])
    seg = skeleton(m, r)
    nx, ny = int(m['w'] * 1.4 / STEP), int(m['d'] * 1.4 / STEP)
    xs, ys = np.linspace(-m['w'] * .7, m['w'] * .7, nx), np.linspace(-m['d'] * .7, m['d'] * .7, ny)
    X, Y = np.meshgrid(xs, ys)
    wx, wy, rough = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    for j in range(ny):
        for i in range(nx):
            x, y = X[j, i], Y[j, i]
            wx[j, i] = fbm(x, y, 95, m['seed']) * 13
            wy[j, i] = fbm(x, y, 95, m['seed'] + 40) * 13
            rough[j, i] = fbm(x, y, 60, m['seed'] + 80, 2)
    px, py = X + wx, Y + wy
    Z = np.full_like(X, -400.0)
    for a, b, k in seg:
        dx, dy = b.x - a.x, b.y - a.y
        ln = max(math.hypot(dx, dy), 1e-3)
        s = ((px - a.x) * dx + (py - a.y) * dy) / ln
        t = np.clip(s / ln, 0, 1)
        # past its ends a ridge drops faster than to its sides: the crest keeps its cliffs and notches
        d = np.hypot((s - t * ln) * (1.7 if k == CREST else 1), ((px - a.x) * dy - (py - a.y) * dx) / ln)
        # hollow profile: a third steeper by the ridge, easing further down
        fall = m['steep'] * k * (0.88 * d + 26 * (1 - np.exp(-d / 50)))
        Z = np.maximum(Z, a.z + t * (b.z - a.z) - fall)
    far = np.clip((m['h'] - Z) / m['h'], 0, 1)
    Z += rough * (9 + 14 * far) * (Y < 60)
    rim = max(Z[0].max(), Z[-1].max(), Z[:, 0].max(), Z[:, -1].max())
    assert rim < 0, f'the field is cut by its edge ({rim:.0f})'
    return X, Y, np.maximum(Z, -45)


def concave(Z):
    """> 0 in the gullies, < 0 on the ridges."""
    out = np.zeros_like(Z)
    k = 5
    P = np.pad(Z, k, mode='edge')
    ny, nx = Z.shape
    for dy, dx in ((0, k), (0, -k), (k, 0), (-k, 0), (k - 1, k - 1), (k - 1, 1 - k), (1 - k, k - 1), (1 - k, 1 - k)):
        out += P[k + dy:k + dy + ny, k + dx:k + dx + nx]
    return out / 8 - Z


def collapse(bm, target):
    me = bpy.data.meshes.new('t')
    bm.to_mesh(me)
    ob = bpy.data.objects.new('t', me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('d', 'DECIMATE')
    mod.ratio = target / len(me.polygons)
    mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    out = bmesh.new()
    out.from_mesh(ob.evaluated_get(dg).to_mesh())
    bpy.data.objects.remove(ob)
    return out


def massif(name):
    m = M[name]
    X, Y, Z = field(m)
    con = concave(Z)
    ny, nx = Z.shape

    def at(A, x, y):
        i = int(round((x - X[0, 0]) / (X[0, 1] - X[0, 0])))
        j = int(round((y - Y[0, 0]) / (Y[1, 0] - Y[0, 0])))
        return float(A[min(max(j, 0), ny - 1), min(max(i, 0), nx - 1)])

    src = bmesh.new()
    vs = [[src.verts.new((X[j, i], Y[j, i], Z[j, i])) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            q = (vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])
            if max(v.co.z for v in q) > -44:
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    src.faces.new(f)
    bmesh.ops.delete(src, geom=[v for v in src.verts if not v.link_faces], context='VERTS')
    want = m['tris'] + 330
    while True:
        bm = collapse(src, want)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0),
                               plane_no=(0, 0, 1), clear_inner=True, dist=0.5)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=3)
        # only the largest island stays
        left, best = set(bm.faces), []
        while left:
            isl, todo = [], [left.pop()]
            while todo:
                f = todo.pop()
                isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g in left:
                            left.remove(g), todo.append(g)
            best = max(best, isl, key=len)
        keep = set(best)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context='FACES')
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        if sum(f.normal.z for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.normal_update()
        # a face folded over by the collapse would be a hole in Roblox: take another target instead
        if len(bm.faces) <= m['tris'] and all(f.normal.z > 0.01 for f in bm.faces):
            break
        want -= 7
    for v in bm.verts:
        if v.is_boundary:
            v.co.z = 0
    # to the exact box
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    raw = {v: v.co.copy() for v in bm.verts}
    box = (m['w'], m['d'], m['h'])
    paint = {}
    for f in bm.faces:
        c = sum((raw[v] for v in f.verts), Vector()) / 3
        paint[f] = (c, at(con, c.x, c.y))
    for v in bm.verts:
        for i in (0, 1):
            v.co[i] = (v.co[i] - (lo[i] + hi[i]) / 2) * box[i] / (hi[i] - lo[i])
        v.co.z *= box[2] / hi[2]
    for v in [v for v in bm.verts if v.is_boundary]:
        v.co.z = 0
    bm.normal_update()
    # paint
    steep = {}
    for f in bm.faces:
        c, g = paint[f]
        steep[f] = f.normal.z + 0.10 * min(max(g / 12, -1), 1) - 0.10 * noise.noise(Vector((c.x / 70, c.y / 70, 9)))
    high = sorted(steep[f] for f in bm.faces if f.calc_center_median().z > m['line'] * m['h'])
    bare = high[int(len(high) * 0.27)]           # over a quarter of the high faces are too steep to hold snow
    mat = {}
    for f in bm.faces:
        c, g = paint[f]
        z = f.calc_center_median().z / m['h']
        n = noise.noise(Vector((c.x / 85, c.y / 85, m['seed'])))
        gully = min(max(g / 12, -1), 1)
        line = m['line'] + 0.07 * n - 0.17 * max(gully, 0) + 0.05 * max(-gully, 0)
        cliff = steep[f] < bare and z < 0.9 + 0.1 * n
        if z > line and not cliff:
            mat[f] = 'snieg'
        elif z < 0.13 + 0.09 * n + 0.08 * max(gully, 0) or (z < 0.8 and f.normal.x > 0.55 + 0.5 * n):
            mat[f] = 'skala_ciemna'
        else:
            mat[f] = 'skala'
    # no lone specks: a face unlike all its neighbours takes their tone
    for _ in range(2):
        for f in bm.faces:
            nb = [mat[g] for e in f.edges for g in e.link_faces if g is not f]
            if nb and mat[f] not in nb:
                mat[f] = max(set(nb), key=nb.count)
    return bm, mat


def rgb(h):
    return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
                 for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1,)


def material(key):
    mt = bpy.data.materials.get(key)
    if not mt:
        mt = bpy.data.materials.new(key)
        mt.use_nodes = True
        b = mt.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = rgb(COL[key][0])
        b.inputs['Roughness'].default_value = 0.95
    return mt


def make(name):
    bm, mat = massif(name)
    obs = []
    for key, (_, rbx) in COL.items():
        n = f'gora_{name}_{key}__{rbx}'
        me = bpy.data.meshes.new(n)
        part, idx = bmesh.new(), {}
        for f in bm.faces:
            if mat[f] == key:
                part.faces.new([idx.setdefault(v, None) or idx.__setitem__(v, part.verts.new(v.co)) or idx[v]
                                for v in f.verts])
        part.to_mesh(me)
        me.materials.append(material(key))
        ob = bpy.data.objects.new(n, me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    co = [v.co for v in bm.verts]
    size = [(round(min(c[i] for c in co), 1), round(max(c[i] for c in co), 1)) for i in range(3)]
    down = sum(f.normal.z <= 0 for f in bm.faces)
    wire = sum(not e.is_manifold and not e.is_boundary for e in bm.edges)
    holes = sum(e.is_boundary and max(v.co.z for v in e.verts) > 0.01 for e in bm.edges)
    per = {k: sum(x == k for x in mat.values()) for k in COL}
    print(f'{name}: tris {len(bm.faces)} {per} box {size} down {down} nonmanifold {wire} holes {holes}')
    assert len(bm.faces) <= LIMIT and not down and not holes and not wire
    return obs


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    all_ = {n: make(n) for n in M}
    for n, obs in all_.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'v1_{n}.glb'), use_selection=True, export_yup=True)
    return all_


if __name__ == '__main__':
    a = main()
    if len(sys.argv) > 1:
        import render
        render.run(a, *(sys.argv[2:]))
