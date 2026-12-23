"""Render scene of v5 (never exported): scene4's surroundings; gravel and streets are cut into the lawn (one level, one
edge), as the game paints them on the terrain."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
from shapely import constrained_delaunay_triangles
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
import scene as S
import scene4 as S4
import uklad5 as U

HERE = S.HERE
SHOTS = {**S4.SHOTS,
         '1': ((40, -66, 38), (5.5, 0.0, 0), 19, 1.35),
         '8': ((35.0, -12.5, 6.0), (44.6, -10.6, 0.6), 24, 0.6),
         '9': ((-8, -2.5, 10), (-32, -20, 0.8), 20, 0.75)}
NOCATH = '1'            # shots without the cathedral between the camera and the graveyard


def file_of(B, name):
    return next(v for v in ('v5', 'v4', 'v3') if any(n == name for n, _, _ in B.PIECES[v]))


def strip(pts, w, rr, jit=0.16):
    """Path as a polygon: scene.path_mesh's smoothing, square ends, softer edge."""
    fine = []
    for a, c in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, c) / 1.2))
        fine += [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(n)]
    fine.append(pts[-1])
    for _ in range(3):
        fine = [fine[0]] + [((p[0] + 2 * q[0] + r[0]) / 4, (p[1] + 2 * q[1] + r[1]) / 4) for p, q, r in zip(fine, fine[1:], fine[2:])] + [fine[-1]]
    l, m = [], []
    for i, p in enumerate(fine):
        q, r = fine[max(i - 1, 0)], fine[min(i + 1, len(fine) - 1)]
        d = Vector((r[0] - q[0], r[1] - q[1])).normalized()
        n, j = Vector((-d.y, d.x)), 0 if i == len(fine) - 1 else jit
        l.append(Vector(p) + n * (w + rr.uniform(-j, j)))
        m.append(Vector(p) - n * (w + rr.uniform(-j, j)))
    return Polygon([tuple(v) for v in l + m[::-1]]).buffer(0)


def lay(poly, m, name):
    b = bmesh.new()
    for t in constrained_delaunay_triangles(poly).geoms:
        f = b.faces.new([b.verts.new((x, y, 0)) for x, y in list(t.exterior.coords)[:3]])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    S.mesh(b, m, name)


def render(B, shots, samples, pct):
    B.reset()
    rr = random.Random(7)
    if shots[0] == 'kit':
        return S.kit_shots(B, 'v5', shots[1:], samples, pct)
    kits, lights = {}, {}
    L = U.layout()
    for name in {i[0] for i in L} - {'cis'}:
        ver = file_of(B, name)
        kits[name] = S.glb(os.path.join(HERE, f'{ver}_{name}.glb'))
        B.LIGHTS.clear()
        next(f for n, f, _ in B.PIECES[ver] if n == name)()
        lights[name] = list(B.LIGHTS)
    S4.town(rr)
    streets = []
    for o in [o for o in bpy.data.objects if o.name.startswith('street')]:
        streets += [Polygon([o.data.vertices[k].co[:2] for k in f.vertices]).buffer(0.01) for f in o.data.polygons]
        bpy.data.objects.remove(o)
    gravel = unary_union([strip(p, w / 2, rr) for _, p, w in U.PATHS] + [strip([(0, -26), (0, -20)], 3.2, rr)] +
                         [Polygon([(x + (r + rr.uniform(-0.15, 0.15)) * math.cos(a), y + (r + rr.uniform(-0.15, 0.15)) * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))]) for x, y, r in U.PLAZA]).buffer(0)
    street = unary_union(streets).difference(gravel)
    lay(gravel, S.flat('gravel', '#75706A', nz=1.6, hex2='#575048'), 'gravel')
    lay(street, S.flat('street2', '#6E6A66', nz=0.8, hex2='#54504C'), 'streets')
    lay(sbox(-700, -700, 700, 700).difference(gravel).difference(street), S.flat('grass', '#4E6B3E', nz=0.35, hex2='#35502F'), 'ground')
    solid = [U.fp(i) for i in L if i[0] not in ('mur', 'naroznik', 'brama')]
    inner = Polygon(U.OUT).buffer(-1.2)
    from shapely import prepare
    bare = unary_union([gravel.buffer(0.15)] + solid)
    prepare(bare), prepare(inner)
    tuft = bmesh.new()
    for _ in range(2200):
        x, y = rr.uniform(U.W, U.E), rr.uniform(U.S, U.AY)
        if not inner.contains(Point(x, y)) or bare.contains(Point(x, y)):
            continue
        for k in range(3):
            a, h = rr.uniform(0, 6.28), rr.uniform(0.3, 0.75)
            p = Vector((x + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.2, 0.2), -0.02))
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.09
            tuft.faces.new([tuft.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), h)))])
    S.mesh(tuft, S.flat('tuft', '#55753F'), 'tufts')
    ym = [S.flat('y%d' % i, c) for i, c in enumerate(('#24422F', '#1F3A2A', '#33291F'))]
    for name, x, y, r, s, lean in L:
        if name == 'cis':
            S.yew(ym, x, y, 0.62 * s, rr)
            continue
        M = Matrix.Translation((x, y, -0.05 if lean != (0.0, 0.0) else 0)) @ Matrix.Rotation(math.radians(r), 4, 'Z') @ Matrix.Rotation(math.radians(lean[0]), 4, 'X') @ Matrix.Rotation(math.radians(lean[1]), 4, 'Y')
        S.put(kits[name], M @ Matrix.Diagonal((s if name == 'mur' else 1, 1, 1, 1)))
        for p, e in lights[name]:       # Roblox bloom stand-in, render only
            S.lamp('POINT', M @ Vector(p), 130 * e, (1.0, 0.66, 0.36), size=0.3)
    coat, skin = S.flat('coat', '#1E2A44'), S.flat('skin', '#B99A80')
    for x, y, yaw in ((4.6, -26.8, 0.5), (-15, 4.8, 1.2), (34.6, 8.2, 1.4), (29.0, 30, 0.2), (-21.3, -4.4, 0.8), (-20, -30, 1.5)):
        for m, parts in ((coat, (((0, 0, 1.0), (1.5, 0.8, 2.0)), ((0, 0, 2.95), (1.8, 1.0, 1.9)))), (skin, (((0, 0, 4.4), (1.0, 1.0, 1.0)),))):
            b = bmesh.new()
            for c, d in parts:
                S.rbox(b, c, d)
            S.mesh(b, m, 'npc', (x, y, 0), yaw)
    S4.peaks(rr)
    cath = [o for o in bpy.data.objects if o.name.split('.')[0] in ('mass', 'win') and all((o.matrix_world @ v.co).y < -45 for v in o.data.vertices)]
    sc, cam, cd = S.setup(samples, pct, (math.radians(58), 0, math.radians(-38)), 0.55)
    for s in shots:
        loc, tgt, lens, ex = SHOTS[s]
        for o in cath:
            o.hide_render = s in NOCATH
        sc.view_settings.exposure = ex
        S.shoot(sc, cam, cd, loc, tgt, lens, os.path.join(HERE, f'v5_{s}.png') if pct == 100 else f'/tmp/cmentarz/v5_{s}.png')
