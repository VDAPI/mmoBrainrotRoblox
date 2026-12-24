"""miasto.gory-horyzont (R25, prefix gora): four far massifs closing the town's horizon, seen from 900-1700 studs.

    python3 build.py                     -> v2_a.glb .. v2_d.glb
    python3 build.py render [px spp dir] -> v2_1.png (dusk), v2_2.png (day), v2_3.png (the four without haze),
                                            v2_4.png (a, close), v2_5.png (from the street, 6 studs up, day)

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
# spurs: (crest point index, [(x, y, z), ...]) running down from that point; the front ones (y < 0) are the big buttresses.
# face, back = how hard the crest falls away to the front and to the back; along = the same past a crest point's ends.
# tongues: (x, y) where a strip of snow starts; it runs down the gully from there to `to` of the height.
# cut: (x, slope) of a steep plane that shears off the right side.
# walls: (x0, x1, z0, z1) as seen from the front: bare rock above the snow line. w, d, h = the box.
M = {
    'a': dict(w=900, d=680, h=560, seed=11, face=1.55, back=1.9, along=2.6, line=0.45,
              crest=[(-450, 60, 0), (-385, 40, 95), (-312, 35, 285), (-268, 30, 392), (-226, 42, 352), (-150, 20, 362),
                     (-98, 14, 418), (-46, -8, 560), (-12, 8, 522), (52, 26, 462), (92, 44, 356), (138, 30, 344),
                     (196, 6, 424), (222, 28, 334), (296, 50, 236), (372, 40, 118), (450, 50, 0)],
              spurs=[(3, [(-300, -50, 330), (-322, -130, 235), (-300, -215, 95), (-330, -290, 0)]),
                     (7, [(-72, -70, 445), (-34, -150, 330), (-76, -235, 190), (-40, -340, 0)]),
                     (12, [(222, -60, 350), (204, -140, 262), (250, -225, 110), (236, -305, 0)]),
                     (7, [(-60, 130, 330), (-20, 330, 0)])],
              tongues=[(-160, -40), (70, -40), (296, 0)], to=0.27,
              walls=[(-62, 60, 250, 430), (190, 262, 255, 410)]),
    'b': dict(w=1100, d=540, h=420, seed=23, face=1.55, back=1.9, along=2.4, line=0.45,
              crest=[(-550, 20, 0), (-486, 40, 92), (-428, 26, 205), (-372, 10, 318), (-342, 16, 346), (-300, 34, 308),
                     (-222, 44, 300), (-176, 20, 330), (-136, 0, 420), (-104, 12, 388), (-40, 32, 312), (24, 42, 304),
                     (70, 22, 336), (92, 4, 372), (140, 24, 318), (204, 48, 250), (262, 42, 246), (306, 16, 300),
                     (326, 10, 312), (378, 28, 248), (446, 40, 150), (506, 30, 58), (550, 20, 0)],
              spurs=[(4, [(-368, -60, 280), (-350, -130, 205), (-392, -240, 0)]),
                     (6, [(-232, -50, 246), (-206, -120, 185), (-240, -190, 85), (-215, -262, 0)]),
                     (10, [(-30, -45, 268), (-58, -120, 205), (-14, -195, 95), (-40, -270, 0)]),
                     (13, [(122, -60, 296), (150, -130, 205), (128, -245, 0)]),
                     (18, [(352, -55, 236), (330, -130, 150), (372, -235, 0)]),
                     (8, [(-130, 130, 240), (-100, 260, 0)])],
              tongues=[(-140, -40), (55, -30), (245, -10)], to=0.27,
              walls=[(-400, -325, 190, 285), (84, 165, 200, 330)]),
    'c': dict(w=800, d=650, h=480, seed=37, face=1.55, back=1.9, along=3.4, line=0.45,
              crest=[(-400, 40, 0), (-318, 30, 62), (-236, 44, 126), (-150, 30, 186), (-66, 26, 250), (4, 12, 320),
                     (52, 4, 340), (96, -4, 366), (116, 10, 316), (156, 30, 300), (190, 24, 350), (226, 2, 440), (246, -6, 482),
                     (270, 4, 430), (300, 14, 330), (340, 22, 180), (400, 30, 0)],
              spurs=[(3, [(-176, -60, 170), (-160, -140, 122), (-202, -270, 0)]),
                     (6, [(20, -65, 296), (44, -140, 222), (0, -220, 115), (26, -318, 0)]),
                     (12, [(222, -70, 372), (244, -150, 262), (208, -230, 140), (226, -325, 0)]),
                     (12, [(225, 130, 270), (210, 310, 0)])],
              tongues=[(146, -20), (-75, -10), (292, -20)], to=0.27, cut=(450, 2.4),
              walls=[(188, 264, 230, 390), (0, 104, 220, 325)]),
    'd': dict(w=1000, d=600, h=300, seed=53, face=0.98, back=1.3, along=1.6, line=0.47,
              crest=[(-500, 10, 0), (-420, 40, 82), (-352, 15, 176), (-316, 18, 192), (-262, 34, 160), (-190, 40, 178),
                     (-122, 20, 226), (-70, 2, 254), (-20, 20, 236), (40, 24, 262), (88, 4, 300), (118, 14, 262),
                     (196, 40, 196), (262, 28, 206), (300, 20, 218), (350, 30, 142), (420, 40, 72), (500, 20, 0)],
              spurs=[(3, [(-340, -70, 160), (-318, -150, 100), (-350, -250, 0)]),
                     (7, [(-92, -70, 214), (-60, -160, 142), (-104, -285, 0)]),
                     (10, [(120, -70, 246), (102, -150, 178), (150, -230, 82), (128, -300, 0)]),
                     (14, [(322, -80, 156), (296, -160, 88), (330, -250, 0)]),
                     (10, [(100, 130, 160), (110, 290, 0)])],
              tongues=[(-200, -10), (30, -20), (215, -10)], to=0.28,
              walls=[(-135, -50, 145, 225), (86, 170, 150, 250)]),
}


def fbm(x, y, s, seed, octaves=3):
    return noise.fractal(Vector((x / s, y / s, seed * 7.3)), 1.0, 2.0, octaves)


def skeleton(m, r):
    """Segments (p, q, front fall, back fall, fall past the ends): the crest, the spurs, a rib or two off each spur."""
    seg = []
    crest = [Vector(p) for p in m['crest']]
    for a, b in zip(crest, crest[1:]):
        seg.append((a, b, m['face'], m['back'], m['along']))
    soft = min(m['face'] / 1.45, 1)
    for i, pts in m['spurs']:
        line = [crest[i]] + [Vector(p) for p in pts]
        front = pts[-1][1] < 0
        side = r.choice((-1, 1))
        for n, (a, b) in enumerate(zip(line, line[1:])):
            k = ((2.7, 2.35, 2.1, 1.95)[min(n, 3)] if front else 1.9) * soft
            seg.append((a, b, k, k, k))
            if not front or n == 0 or a.z < 0.3 * m['h']:
                continue
            p = a.lerp(b, r.uniform(0.1, 0.5))
            d = (b - a).to_2d().normalized()
            d.rotate(Matrix.Rotation(side * r.uniform(0.7, 1.0), 2))
            run = r.uniform(60, 90)
            seg.append((p, Vector((p.x + d.x * run, p.y + d.y * run, max(p.z - run * r.uniform(1.0, 1.3) * soft, 0))),
                        2 * soft, 2 * soft, 2 * soft))
            side = -side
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
    for a, b, front, back, along in seg:
        dx, dy = b.x - a.x, b.y - a.y
        ln = max(math.hypot(dx, dy), 1e-3)
        s = ((px - a.x) * dx + (py - a.y) * dy) / ln
        t = np.clip(s / ln, 0, 1)
        off = ((px - a.x) * dy - (py - a.y) * dx) / ln           # > 0 in front of a crest running to +X
        k = np.where(off > 0, front, back)
        d = np.hypot((s - t * ln) * along, off * k)
        # hollow profile: steeper by the ridge, easing further down
        Z = np.maximum(Z, a.z + t * (b.z - a.z) - (0.9 * d + 24 * (1 - np.exp(-d / 60))))
    if 'cut' in m:
        Z = np.minimum(Z, (m['cut'][0] - px) * m['cut'][1])
    far = np.clip((m['h'] - Z) / m['h'], 0, 1)
    Z += rough * (6 + 14 * far) * (Y < 60)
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
    vg = ob.vertex_groups.new(name='keep')          # the back, which nobody sees, is collapsed first
    for v in me.vertices:
        vg.add([v.index], 1.0 if v.co.y > 45 else 0.25, 'REPLACE')
    mod.vertex_group, mod.vertex_group_factor = 'keep', 1.0
    dg = bpy.context.evaluated_depsgraph_get()
    out = bmesh.new()
    out.from_mesh(ob.evaluated_get(dg).to_mesh())
    bpy.data.objects.remove(ob)
    return out


def descent(m, X, Y, Z, x, y):
    """The path of water from (x, y) down to `to` of the height, as at most four points."""
    P = Z.copy()
    for _ in range(3):
        P[1:-1, 1:-1] = (P[1:-1, 1:-1] * 2 + P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 6
    i, j = int(np.argmin(abs(X[0] - x))), int(np.argmin(abs(Y[:, 0] - y)))
    path = [(i, j)]
    while P[j, i] > m['to'] * m['h']:
        i2, j2 = min(((i + a, j + b) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0) if (a, b) != (0, 0)),
                     key=lambda q: (P[q[1], q[0]] - P[j, i]) / math.hypot(q[0] - i, q[1] - j))
        if P[j2, i2] >= P[j, i]:
            break
        i, j = i2, j2
        path.append((i, j))
    n = min(3, len(path) - 1)
    return [Vector((X[0, path[round(q * (len(path) - 1) / n)][0]], Y[path[round(q * (len(path) - 1) / n)][1], 0]))
            for q in range(n + 1)]


def cut_tongue(bm, path):
    """Cuts a narrowing strip along the path into the facets; returns its quads (2D) for the paint."""
    n = len(path) - 1
    side = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
        half = 24 - 17 * i / n
        side.append((p + Vector((-d.y, d.x)) * half, p + Vector((d.y, -d.x)) * half))
    quads = []
    for (a, b), (c, d) in zip(side, side[1:]):
        quad = [a, c, d, b]
        mid = sum(quad, Vector((0, 0))) / 4
        reach = max((q - mid).length for q in quad)
        for p, q in ((a, c), (b, d)):
            near = [f for f in bm.faces if (f.calc_center_median().to_2d() - mid).length < reach + 14 and f.normal.y < 0.2]
            no = Vector((-(q - p).y, (q - p).x, 0)).normalized()
            geom = list({x for f in near for x in (f, *f.verts, *f.edges)})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p.to_3d(), plane_no=no, dist=2)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
            bm.normal_update()
        quads.append(quad)
    return quads


def inside(p, quad):
    s = [(b - a).cross(p - a) for a, b in zip(quad, quad[1:] + quad[:1])]
    return min(s) >= -20 or max(s) <= 20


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
    want = LIMIT + 250
    paths = [descent(m, X, Y, Z, *t) for t in m['tongues']]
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
        strips = [q for path in paths for q in cut_tongue(bm, path)]
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1.0)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.normal_update()
        # a face folded over by the collapse would be a hole in Roblox: take another target instead
        if len(bm.faces) <= LIMIT - 5 and all(f.normal.z > 0.01 for f in bm.faces) \
                and all(e.is_manifold or e.is_boundary for e in bm.edges):
            break
        want -= 5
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
    mat, fixed = {}, set()
    for f in bm.faces:
        c, g = paint[f]
        p = f.calc_center_median()
        z = p.z / m['h']
        n = noise.noise(Vector((c.x / 85, c.y / 85, m['seed'])))
        gully = min(max(g / 14, -1), 1)
        shade = f.normal.x > 0.74 + 0.3 * n                          # faces turned from the light
        wall = c.y < 40 and any(a < c.x < b and lo_ < p.z < hi_ for a, b, lo_, hi_ in m['walls'])
        if z > 0.2 and any(inside(c.to_2d(), q) for q in strips) and not wall:
            mat[f] = 'snieg'
            fixed.add(f)
        elif wall:
            mat[f] = 'skala_ciemna' if shade or gully > 0.5 else 'skala'
            fixed.add(f)
        elif z > m['line'] + 0.09 * n - 0.05 * max(gully, 0) and not (f.normal.z < 0.36 and z < 0.85):
            mat[f] = 'snieg'
        elif z < 0.25 + 0.10 * n or (gully > 0.6 and z < 0.42) or shade:
            mat[f] = 'skala_ciemna'
        else:
            mat[f] = 'skala'
    # no lone specks: a face unlike all its neighbours takes their tone
    for _ in range(2):
        for f in bm.faces:
            nb = [mat[g] for e in f.edges for g in e.link_faces if g is not f]
            if nb and mat[f] not in nb and f not in fixed:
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
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'v2_{n}.glb'), use_selection=True, export_yup=True)
    return all_


if __name__ == '__main__':
    a = main()
    if len(sys.argv) > 1:
        import render
        render.run(a, *(sys.argv[2:]))
