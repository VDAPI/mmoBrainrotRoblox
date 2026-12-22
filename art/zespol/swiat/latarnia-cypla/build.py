"""Latarnia na Cyplu v01 (swiat.latarnia-cypla): the lighthouse on the east cape of Wybrzeże Mgieł, the region's
landmark seen from the whole coast.

A rocky cape juts north into the sea from a straight shore: a heath plateau (grass, heather, rock outcrops) on a
tiered cliff of cold grey rock, wet and weedy at the waterline. On a rocky knoll at the cape's tip a paved round
terrace with a low parapet carries the tall stone tower (78 studs over the plateau): battered plinth, tapering
twelve-sided shaft in two stone tones with dark string courses, slit windows lit warm, the door with its lantern,
a corbelled gallery with a railing and the lantern room (vertical mullions only) with the beacon under a verdigris
copper roof. Beside the tower the fog bell under its little roof and the oil store. On the plateau the keeper's
stone cottage (slate roof, chimney, lit windows, a lean-to with firewood) in a dry-stone yard (chopping block, net
rack, barrels, crates, lobster pots), the dirt path from the land side to the yard gate and up the knoll stairs, a
timber fence along the east cliff, wind-bent seaside pines leaning inland and coastal rocks. Stone steps wind down
the east cliff in three flights with landings to a rock shelf at the waterline and a timber jetty with a moored
rowboat, a lantern post, bollards and gear. Sea stacks and boulders round the foot.

Units: 1 Blender unit = 1 stud. Origin = centre of the plateau at the ground level where the road arrives (the
path comes in from -Y, the land side; the sea is +Y, +X and -X). Waterline at z WATER = -13. Blender Z up, the GLB
is Y up (game: x, z, -y). One object per element group (latarnia_<group>), each with its own material slots, object
origin = bottom centre; the 1-stud marker cube `world_cape_lighthouse_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234]

Renders (1 thread, Cycles, other modellers share the box): <ver>_1 hero from the sea (NE), <ver>_2 3/4 game camera
(SW, over the land), <ver>_3 the jetty and the sea stairs from the water, <ver>_4 player eye on the approach path.
Sea, shore, mist, light glow and figures are render-only. Montage: python3 montage.py v01
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_cape_lighthouse_01'

PAL = {
    # heath on the plateau, the path
    'trawa': '#4F6E45', 'trawa2': '#5B7A4C', 'wrzos': '#6A5670', 'sciezka': '#6E6050', 'sciezka2': '#5F5242',
    # cliff rock (style C rock / slate), wet band, weed
    'skala': '#5C6168', 'skala2': '#4E545B', 'skala3': '#686D74', 'mokry': '#2E3437', 'wodorost': '#34452F',
    # masonry
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59', 'bruk': '#7E7B76', 'bruk2': '#8A867E',
    # roofs, copper
    'lupek': '#343B47', 'lupek_l': '#262B34', 'miedz': '#4E7A70', 'miedz2': '#3A5E56',
    # timber
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3B2A1F', 'stare': '#7E6A55', 'stare2': '#6A5B4B',
    'pal': '#4A3C30', 'drzwi': '#2E2017', 'okiennice': '#2F4652', 'kora': '#4A3A2E', 'sloj': '#C9A574',
    # pines
    'igly': '#24442F', 'igly2': '#203C2A', 'igly3': '#2B4C35',
    # gear
    'siec': '#56625A', 'korek': '#C78E4A', 'lina': '#A8926A', 'metal': '#1E1E22', 'braz': '#8E6A3A',
    'kadlub': '#5A3D28', 'kadlub2': '#43301F', 'pas': '#2F4652', 'czern': '#121214', 'ryba': '#9EAAB0',
    # emissive
    'okno': '#F4B862', 'ogien': '#FFB35C', 'latarnia': '#FFD58A', 'zar': '#FFE2A0',
}
EMIT = {'okno': 1.4, 'ogien': 1.6, 'latarnia': 3.0, 'zar': 6.0}
ROUGH = {'metal': 0.45, 'braz': 0.4, 'miedz': 0.55, 'miedz2': 0.55, 'mokry': 0.35, 'wodorost': 0.5}
METAL = {'metal': 0.6, 'braz': 0.8}
CTX = {'c_land': '#4A6A42', 'c_land2': '#557A45', 'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_wet': '#2E3437',
       'c_road': '#6E6050', 'c_pine': '#24442F', 'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660',
       'c_far2': '#465373', 'c_isle': '#34405A', 'c_man': '#3C4560', 'c_foam': '#C9D3DA'}
ALLPAL = dict(PAL, **CTX)

WATER = -13.0
R = random.Random(20261222)
LIGHTS = []                     # (pos, watts, colour)

TX, TY, TZ = 4.0, 36.0, 4.0     # tower axis and the knoll terrace level
# slit windows of the tower (z over the terrace, angle)
WINS = [(TZ + 11, -0.26), (TZ + 19, 1.83), (TZ + 27, 3.4), (TZ + 35, 4.97), (TZ + 43, 0.79), (TZ + 51, 2.88)]

# ---------------------------------------------------------------- geometry store: group -> material -> bmesh
BM = {}
G = 'misc'
XF = [Matrix.Identity(4)]


def X():
    return XF[-1]


def bm(m):
    return BM.setdefault(G, {}).setdefault(m, bmesh.new())


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class local:
    def __init__(self, c, rz=0.0, s=1.0, rx=0.0):
        self.M = X() @ mtx(c, (rx, 0, rz)) @ Matrix.Scale(s, 4)

    def __enter__(self):
        XF.append(self.M)

    def __exit__(self, *a):
        XF.pop()


def P(p):
    return X() @ Vector(p)


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0), bottom=True):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = X() @ mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in (CUBE_F if bottom else CUBE_F[1:]):
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0), bottom=True):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), rot, bottom)


def hull(m, pts, M=None):
    b = bmesh.new()
    T = X() if M is None else X() @ M
    vs = [b.verts.new(T @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def beam(m, a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hull(m, [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def limb(m, a, b_, r1, r2, n=5):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r1 * math.cos(an), r1 * math.sin(an), 0))
        if r2 > 0.001:
            pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
    if r2 <= 0.001:
        pts.append((0, 0, d.length))
    hull(m, pts, M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0), a0=0.5):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + a0) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        if r2 > 0:
            pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    if r2 <= 0:
        pts.append((0, 0, h))
    hull(m, pts, mtx(c, rot))


def band(m, c, r, h, n=8, r2=None):
    """Open ring band (no caps)."""
    r2 = r if r2 is None else r2
    b = bm(m)
    x, y, z = c
    lo = [b.verts.new(P((x + r * math.cos(2 * math.pi * (i + 0.5) / n), y + r * math.sin(2 * math.pi * (i + 0.5) / n), z))) for i in range(n)]
    hi = [b.verts.new(P((x + r2 * math.cos(2 * math.pi * (i + 0.5) / n), y + r2 * math.sin(2 * math.pi * (i + 0.5) / n), z + h))) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        b.faces.new([lo[i], lo[j], hi[j], hi[i]])


def rock(m, c, s, seed, n=11, flat=0.0):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.72, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def blob(m, c, s, seed, n=10, rot=(0, 0, 0)):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.3, 0.3)
        rad = math.sqrt(max(0.0, 1 - z * z))
        pts.append((rad * math.cos(a) * s[0], rad * math.sin(a) * s[1], z * s[2]))
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M=None):
    """Flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=X() @ (M if M is not None else Matrix.Identity(4)), verts=b.verts)
    merge(b, m)


def poly(m, pts):
    b = bm(m)
    b.faces.new([b.verts.new(P(p)) for p in pts])


def rope(a, b_, sag=0.4, t=0.12, m='lina'):
    a, b_ = Vector(a), Vector(b_)
    mid = (a + b_) / 2 - Vector((0, 0, sag))
    beam(m, a, mid, t)
    beam(m, mid, b_, t)


def loft(mats, secs, inward=(), caps=(None, None)):
    """Closed rings lofted along their order. mats[j] = material of edge j (ring point j -> j+1)."""
    n = len(secs[0])
    W = [[X() @ Vector(p) for p in s] for s in secs]
    for i in range(len(W) - 1):
        ca = sum(W[i], Vector()) / n
        cb = sum(W[i + 1], Vector()) / n
        for j in range(n):
            q = [W[i][j], W[i][(j + 1) % n], W[i + 1][(j + 1) % n], W[i + 1][j]]
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            if nrm.length < 1e-9:
                nrm = (q[2] - q[1]).cross(q[3] - q[1])
            fc = sum(q, Vector()) / 4
            out = fc - (ca + cb) / 2
            ax = (cb - ca).normalized()
            out -= ax * out.dot(ax)
            if (nrm.dot(out) < 0) != (j in inward):
                q.reverse()
            b = bm(mats[j])
            vs = []
            for p in q:
                if not vs or (p - vs[-1].co).length > 1e-6:
                    vs.append(b.verts.new(p))
            if len(vs) >= 3 and (vs[0].co - vs[-1].co).length > 1e-6:
                b.faces.new(vs)
    for k, (ring, other) in enumerate(((W[0], W[1]), (W[-1], W[-2]))):
        m = caps[k]
        if not m:
            continue
        b = bm(m)
        vs = [b.verts.new(p) for p in ring]
        f = b.faces.new(vs)
        f.normal_update()
        c0 = sum(ring, Vector()) / n
        c1 = sum(other, Vector()) / n
        if f.normal.dot(c0 - c1) < 0:
            f.normal_flip()


def light(p, watts, col=(1.0, 0.66, 0.34)):
    LIGHTS.append((tuple(P(p)), watts, col))


def lantern(c, size=1.0, watts=240):
    """Box lantern standing on whatever is under it (post top, pillar, wall bracket)."""
    x, y, z = c
    s = size
    box('metal', (x, y, z + 0.1 * s), (0.9 * s, 0.9 * s, 0.2 * s))
    box('ogien', (x, y, z + 0.75 * s), (0.7 * s, 0.7 * s, 1.1 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.37 * s, y + dy * 0.37 * s, z + 0.75 * s), (0.1 * s, 0.1 * s, 1.1 * s))
    cyl('metal', (x, y, z + 1.3 * s), 0.62 * s, 0.5 * s, 4, 0.1 * s, a0=0.0)
    light((x, y, z + 0.8 * s), watts * s * s)


# ================================================================ the cape (rock mass)
# top edge of the plateau (ccw from the land side, south-west); the land edge (y ~ -57) is buried in the shore
OUTLINE = [(-50, -57), (-30, -59), (-10, -59), (10, -58), (30, -57), (44, -54), (42, -44), (36, -32), (33, -20),
           (35, -8), (31, 6), (27, 18), (25, 30), (24, 42), (19, 51), (10, 57), (-2, 58), (-12, 53), (-19, 45),
           (-24, 36), (-33, 28), (-42, 20), (-48, 8), (-51, -6), (-54, -22), (-54, -40)]
# (dz, outset, jitter, material of the band above this ring)
CLIFF = [(0.0, 0.0, 0.0, None), (-0.9, 1.1, 0.4, 'skala3'), (-4.6, 2.0, 0.9, 'skala'), (-5.3, 3.1, 0.6, 'skala3'),
         (-9.4, 3.9, 1.0, 'skala2'), (-11.6, 4.9, 0.8, 'skala'), (-13.4, 5.6, 0.6, 'wodorost'), (-19.0, 7.4, 0.8, 'mokry')]


def inside(x, y, margin=0.0):
    """Point on the plateau (inside OUTLINE, at least `margin` from its edge)."""
    n = len(OUTLINE)
    c = False
    for i in range(n):
        (x1, y1), (x2, y2) = OUTLINE[i], OUTLINE[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    if not c:
        return False
    for i in range(n):
        a, b_ = Vector(OUTLINE[i]), Vector(OUTLINE[(i + 1) % n])
        p = Vector((x, y))
        t = max(0.0, min(1.0, (p - a).dot(b_ - a) / (b_ - a).length_squared))
        if (a + (b_ - a) * t - p).length < margin:
            return False
    return True


def resample(pts, step):
    out = []
    n = len(pts)
    for i in range(n):
        a, b_ = Vector(pts[i]), Vector(pts[(i + 1) % n])
        k = max(1, int((b_ - a).length / step))
        for j in range(k):
            out.append(a.lerp(b_, j / k))
    return out


def cliff_mass(outline, levels, z0, seed, top, step=4.0, land=None):
    rr = random.Random(seed)
    pts = resample(outline, step)
    n = len(pts)
    nrm = []
    for i in range(n):
        a, b_ = pts[i - 1], pts[(i + 1) % n]
        d = (b_ - a).normalized()
        nrm.append(Vector((d.y, -d.x)))          # ccw outline: outward normal on the right
    rings = []
    for (dz, off, jit, _) in levels:
        ring = []
        for i in range(n):
            p = pts[i] + nrm[i] * off
            if jit:
                p = p + Vector((rr.uniform(-jit, jit), rr.uniform(-jit, jit)))
            z = z0 + dz + (rr.uniform(-0.35, 0.35) if 0 < -dz < 15 else 0.0)
            ring.append(Vector((p.x, p.y, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        m = levels[k + 1][3]
        b = bm(m)
        for i in range(n):
            j = (i + 1) % n
            if land and land(pts[i]) and land(pts[j]):
                continue
            q = [rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j]]
            b.faces.new([b.verts.new(P(p)) for p in q])
    b = bm(top)
    f = b.faces.new([b.verts.new(P(p)) for p in rings[0]])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    return pts


def path_strip(m, pts, w, z=0.04):
    """Flat ribbon along a polyline (the dirt path)."""
    pts = [Vector(p) for p in pts]
    L, Rr = [], []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]
        b_ = pts[min(len(pts) - 1, i + 1)]
        d = (b_ - a).normalized()
        nn = Vector((-d.y, d.x)) * (w / 2)
        L.append(Vector((p.x + nn.x, p.y + nn.y, z)))
        Rr.append(Vector((p.x - nn.x, p.y - nn.y, z)))
    b = bm(m)
    for i in range(len(pts) - 1):
        f = b.faces.new([b.verts.new(P(q)) for q in (Rr[i], Rr[i + 1], L[i + 1], L[i])])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()


PATH_MAIN = [(1, -60), (1, -48), (-1, -36), (-3, -26), (-2, -14), (1, -2), (3, 8), (TX, 13.5)]
PATH_YARD = [(-3, -26), (-8, -23), (-12.5, -19)]
PATH_SEA = [(1, -46), (10, -42), (20, -36), (29, -30), (33, -29)]


def cape():
    global G
    G = 'cypel'
    cliff_mass(OUTLINE, CLIFF, 0.0, 11, 'trawa', 4.2, land=lambda p: p.y < -53.5)
    # the knoll at the tip under the tower terrace
    kn = [(TX + 17.5 * math.cos(a) * (1.0 + 0.06 * math.sin(3 * a)), TY + 16.0 * math.sin(a) * (1.0 + 0.05 * math.cos(2 * a)))
          for a in [2 * math.pi * i / 22 for i in range(22)]]
    cliff_mass(kn, [(0.0, 0.0, 0.0, None), (-0.8, 1.0, 0.3, 'skala3'), (-4.6, 2.4, 1.3, 'skala'),
                    (-9.0, 3.4, 1.4, 'skala3'), (-15.4, 4.8, 1.2, 'skala2'), (-17.4, 5.8, 0.6, 'wodorost'),
                    (-23.0, 7.2, 0.6, 'mokry')], TZ, 12, 'trawa2', 4.0)
    # heather and grass patches, the path
    rr = random.Random(13)
    for k in range(14):
        x, y = rr.uniform(-45, 28), rr.uniform(-52, 40)
        if abs(x - 0) < 7 and y < 10 or (-40 < x < -10 and -26 < y < 6) or (x - TX) ** 2 + (y - TY) ** 2 < 22 ** 2:
            continue
        s = rr.uniform(3.0, 6.0)
        blob('wrzos' if k % 3 == 0 else 'trawa2', (x, y, -0.05), (s, s * 0.7, 0.45), 1300 + k, 9,
             (0, 0, rr.uniform(0, 3)))
    path_strip('sciezka', PATH_MAIN, 5.0)
    path_strip('sciezka', PATH_YARD, 3.6, 0.05)
    path_strip('sciezka', PATH_SEA, 3.4, 0.05)
    for p in ((0, -40), (-2, -20), (2, 2), (14, -40), (24, -33)):
        rock('sciezka2', (p[0] + 1.3, p[1], 0.0), (0.9, 0.7, 0.25), 1400 + int(p[1]), 7, flat=0.2)


# ================================================================ tower
def tower():
    global G
    G = 'wieza'
    x0, y0, z0 = TX, TY, TZ
    # battered plinth (16 sides)
    cyl('k_dark', (x0, y0, z0 - 0.5), 9.6, 1.4, 16, 9.4)
    cyl('kamien', (x0, y0, z0 + 0.9), 9.0, 2.6, 16, 8.0)
    cyl('k_dark', (x0, y0, z0 + 3.5), 8.3, 0.7, 16, 8.3)
    # shaft: twelve sides, tapering 7.6 -> 5.7, two stone tones, string courses
    secs = [(z0 + 4.2, 7.6), (z0 + 22.0, 7.0), (z0 + 42.0, 6.4), (z0 + 60.0, 5.8)]
    for k in range(len(secs) - 1):
        za, ra = secs[k]
        zb, rb = secs[k + 1]
        cyl('kamien' if k == 0 else 'kamien2' if k == 1 else 'kamien', (x0, y0, za), ra, zb - za, 12, rb, a0=0.0)
        if k > 0:
            cyl('k_dark', (x0, y0, za - 0.6), ra + 0.4, 1.2, 12, ra + 0.35, a0=0.0)
    # weathered ashlar: scattered blocks standing slightly proud of the shaft, in three tones
    def rad_at(z):
        for k in range(len(secs) - 1):
            za, ra = secs[k]
            zb, rb = secs[k + 1]
            if za <= z <= zb:
                return ra + (rb - ra) * (z - za) / (zb - za)
        return secs[-1][1]
    rb_ = random.Random(77)
    for k in range(110):
        fi = rb_.randrange(12)
        a = 2 * math.pi * (fi + 0.5) / 12
        zc = rb_.uniform(z0 + 6.0, z0 + 57.0)
        if any(abs(zc - zw) < 2.4 for zw in (z0 + 22.0 - 0.6, z0 + 42.0 - 0.6)):
            continue
        if any(abs(zc - zw) < 2.6 and abs(math.atan2(math.sin(a - aw), math.cos(a - aw))) < 0.5 for zw, aw in WINS):
            continue
        ap = rad_at(zc) * math.cos(math.pi / 12)
        w = rb_.uniform(1.2, 2.4)
        off = rb_.uniform(-0.6, 0.6)
        with local((x0, y0, zc), a):
            boxr(('kamien2', 'k_dark', 'kamien')[k % 3], ap - 0.2, ap + 0.14, off - w / 2, off + w / 2, -0.5, 0.5)
    # wet dark foot of the shaft
    band('mokry', (x0, y0, z0 + 4.2), 7.62, 2.2, 12, 7.57)
    # corbels under the gallery
    zg = z0 + 60.0
    cyl('k_dark', (x0, y0, zg - 1.6), 5.9, 1.6, 12, 6.6, a0=0.0)
    for i in range(12):
        a = 2 * math.pi * i / 12
        with local((x0, y0, zg), a):
            hull('kamien2', [(5.6, sy * 0.55, -3.6) for sy in (-1, 1)] + [(5.6, sy * 0.55, 0) for sy in (-1, 1)]
                 + [(7.9, sy * 0.55, 0) for sy in (-1, 1)] + [(7.9, sy * 0.55, -0.9) for sy in (-1, 1)])
    cyl('k_dark', (x0, y0, zg), 8.6, 1.0, 16, 8.6)
    # gallery railing: posts and one top rail (no mid rails)
    n = 24
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        box('metal', (x0 + 8.25 * math.cos(a), y0 + 8.25 * math.sin(a), zg + 2.4), (0.18, 0.18, 2.8), (0, 0, a))
    band('metal', (x0, y0, zg + 3.6), 8.3, 0.22, n)
    band('metal', (x0, y0, zg + 3.6), 8.18, 0.22, n)
    # lantern room: stone base, glazing with vertical mullions only, rings, copper roof, finial
    zl = zg + 1.0
    cyl('kamien2', (x0, y0, zl), 5.4, 1.8, 12, 5.4, a0=0.0)
    cyl('k_dark', (x0, y0, zl + 1.8), 5.6, 0.4, 12, 5.6, a0=0.0)
    gl0, gl1 = zl + 2.2, zl + 8.6
    cyl('latarnia', (x0, y0, gl0), 4.8, gl1 - gl0, 10, 4.8)
    for i in range(10):
        a = 2 * math.pi * i / 10
        box('metal', (x0 + 4.92 * math.cos(a), y0 + 4.92 * math.sin(a), (gl0 + gl1) / 2), (0.36, 0.36, gl1 - gl0), (0, 0, a))
    cyl('metal', (x0, y0, gl1), 5.3, 0.5, 10, 5.3)
    cyl('miedz', (x0, y0, gl1 + 0.5), 6.0, 0.5, 10, 6.0)
    cyl('miedz', (x0, y0, gl1 + 1.0), 6.0, 5.0, 10, 0.9)
    for i in range(10):     # roof ribs
        a = 2 * math.pi * (i + 0.5) / 10
        beam('miedz2', (x0 + 6.0 * math.cos(a), y0 + 6.0 * math.sin(a), gl1 + 1.0),
             (x0 + 0.95 * math.cos(a), y0 + 0.95 * math.sin(a), gl1 + 6.0), 0.3, 0.4)
    cyl('miedz2', (x0, y0, gl1 + 5.8), 0.9, 1.0, 8, 0.6)
    cyl('braz', (x0, y0, gl1 + 6.8), 0.75, 1.4, 8, 0.0)
    cyl('braz', (x0, y0, gl1 + 6.3), 0.6, 0.5, 8, 0.75)
    # the beacon light: strong warm light inside the lantern room
    LIGHTS.append(((x0, y0, (gl0 + gl1) / 2), 26000, (1.0, 0.72, 0.4)))
    for a in (0.6, 2.7, 4.8):        # three ring lights to light the gallery and the roof underside
        LIGHTS.append(((x0 + 6.8 * math.cos(a), y0 + 6.8 * math.sin(a), zg + 2.0), 900, (1.0, 0.7, 0.4)))
    # slit windows spiralling up (frame: sill, lintel, jambs; no bars)
    for zw, a in WINS:
        t = (zw - (z0 + 4.2)) / 56.0
        r = 7.6 - 1.8 * t
        with local((x0, y0, zw), a):
            boxr('okno', r - 0.3, r + 0.12, -0.45, 0.45, -1.2, 1.2)
            boxr('k_dark', r - 0.2, r + 0.4, -0.85, 0.85, -1.55, -1.2)
            boxr('k_dark', r - 0.2, r + 0.4, -0.85, 0.85, 1.2, 1.75)
            for s in (-1, 1):
                boxr('k_dark', r - 0.2, r + 0.3, s * 0.45, s * 0.8, -1.2, 1.2)
        light((x0 + (r + 1.2) * math.cos(a), y0 + (r + 1.2) * math.sin(a), zw), 60)
    # door towards the knoll stairs (-Y): stone surround, timber leaf, lantern, step
    with local((x0, y0, z0), -math.pi / 2):
        rr_ = 9.0
        boxr('k_dark', rr_ - 1.5, rr_ + 0.6, -2.7, 2.7, 0.0, 0.6)          # threshold slab
        boxr('kamien2', rr_ - 1.6, rr_ + 0.25, -2.6, -1.8, 0.6, 7.6)
        boxr('kamien2', rr_ - 1.6, rr_ + 0.25, 1.8, 2.6, 0.6, 7.6)
        boxr('kamien2', rr_ - 1.6, rr_ + 0.35, -2.9, 2.9, 7.6, 8.8)
        boxr('k_dark', rr_ - 1.6, rr_ + 0.45, -3.1, 3.1, 8.8, 9.3)
        boxr('drzwi', rr_ - 1.3, rr_ - 0.2, -1.8, 1.8, 0.6, 7.6)
        for yy in (-0.9, 0.0, 0.9):
            boxr('belki', rr_ - 0.22, rr_ - 0.1, yy - 0.06, yy + 0.06, 0.7, 7.5)
        boxr('metal', rr_ - 0.2, rr_ - 0.05, 0.9, 1.5, 3.6, 4.0)
        boxr('metal', rr_ + 0.25, rr_ + 1.0, 3.0, 3.4, 5.6, 5.8)
        lantern((rr_ + 0.75, 3.2, 5.8), 0.85, 260)
    # the oil store: a low stone annex on the west side of the tower, lean-to slate roof
    with local((x0, y0, z0), math.pi + 0.35):
        boxr('kamien', 6.0, 12.5, -3.4, 3.4, 0.0, 4.8)
        boxr('k_dark', 5.8, 12.8, -3.6, 3.6, -0.3, 0.5)
        hull('lupek', [(6.0, sy * 4.0, 6.4) for sy in (-1, 1)] + [(13.4, sy * 4.0, 4.5) for sy in (-1, 1)]
             + [(6.0, sy * 4.0, 6.9) for sy in (-1, 1)] + [(13.4, sy * 4.0, 5.0) for sy in (-1, 1)])
        boxr('kamien', 6.0, 12.5, -3.4, 3.4, 4.8, 5.4)
        boxr('drzwi', 12.45, 12.7, -1.2, 1.2, 0.3, 3.8)
        boxr('kamien2', 12.45, 12.8, -1.6, 1.6, 3.8, 4.3)
        # oil casks by the store
        for k, (xx, yy) in enumerate(((14.2, -2.4), (14.6, 2.6))):
            barrel((xx, yy, 0.0), 0.9)


# ================================================================ knoll terrace, stairs, parapet
def terrace():
    global G
    G = 'taras'
    x0, y0, z0 = TX, TY, TZ
    # paving: two tones of flags in rings
    cyl('bruk', (x0, y0, z0 - 0.3), 15.0, 0.35, 20, 15.0)
    rr = random.Random(21)
    for k in range(26):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(10.0, 14.0)
        box('bruk2', (x0 + d * math.cos(a), y0 + d * math.sin(a), z0 + 0.07), (rr.uniform(1.4, 2.4), rr.uniform(1.0, 1.8), 0.14),
            (0, 0, a))
    # low parapet round the edge, gaps for the stairs (south) and the cliff-side lookout (north-east)
    n = 28
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        if abs(math.atan2(math.sin(am + math.pi / 2), math.cos(am + math.pi / 2))) < 0.24:
            continue    # the stairs come up at -Y
        r0, r1 = 14.6, 15.6
        h = 2.2 + (0.25 if i % 2 else 0.0)
        pts = []
        for a in (a0, a1):
            for r in (r0, r1):
                pts += [(x0 + r * math.cos(a), y0 + r * math.sin(a), z0 - 0.3), (x0 + r * math.cos(a), y0 + r * math.sin(a), z0 + h)]
        hull('kamien' if i % 3 else 'k_dark', pts)
    # stairs from the plateau (z 0) up to the terrace (z 4) at -Y
    ys, ye = 14.2, y0 - 15.4
    nst = 6
    for k in range(nst):
        y = ys + (ye - ys) * k / nst
        y2 = ys + (ye - ys) * (k + 1) / nst
        zt = (k + 1) * TZ / nst
        boxr('kamien2' if k % 2 else 'kamien', x0 - 3.2, x0 + 3.2, y - 0.05, y2 + 0.4, -0.6, zt)
    for s in (-1, 1):       # cheek walls
        hull('k_dark', [(x0 + s * 3.2, yy, zz) for yy in (ys - 0.5, ye + 0.6) for zz in (-0.6,)]
             + [(x0 + s * 4.1, yy, zz) for yy in (ys - 0.5, ye + 0.6) for zz in (-0.6,)]
             + [(x0 + s * 3.2, ys - 0.5, 0.8), (x0 + s * 4.1, ys - 0.5, 0.8), (x0 + s * 3.2, ye + 0.6, TZ + 1.2),
                (x0 + s * 4.1, ye + 0.6, TZ + 1.2)])
    # two lantern pillars at the top of the stairs
    for s in (-1, 1):
        boxr('kamien2', x0 + s * 4.0 - 0.75, x0 + s * 4.0 + 0.75, ye - 0.2, ye + 1.3, TZ - 0.3, TZ + 3.4)
        boxr('k_dark', x0 + s * 4.0 - 0.95, x0 + s * 4.0 + 0.95, ye - 0.4, ye + 1.5, TZ + 3.4, TZ + 3.8)
        lantern((x0 + s * 4.0, ye + 0.55, TZ + 3.8), 0.9, 240)
    # the fog bell under its little roof on the west side of the terrace
    bell((x0 - 10.0, y0 + 3.0, z0), 0.5)
    # bench and a coil of rope on the terrace
    with local((x0 + 9.5, y0 - 7.0, z0), 0.9):
        boxr('deski', -2.0, 2.0, -0.6, 0.6, 1.3, 1.6)
        for s in (-1, 1):
            boxr('kamien', s * 1.6 - 0.3, s * 1.6 + 0.3, -0.5, 0.5, 0.0, 1.3)
    coil((x0 - 7.0, y0 - 8.0, z0), 0.8)


def bell(c, rz):
    x, y, z = c
    with local((x, y, z), rz):
        boxr('k_dark', -2.8, 2.8, -1.4, 1.4, -0.3, 0.6)
        for s in (-1, 1):
            boxr('belki', s * 2.0 - 0.35, s * 2.0 + 0.35, -0.35, 0.35, 0.6, 7.6)
            beam('belki', (s * 2.0, 0, 1.2), (s * 2.0, 0.0, 1.21), 0.1)
        boxr('belki', -2.35, 2.35, -0.4, 0.4, 7.6, 8.3)
        # little gabled roof over the beam
        for sy in (-1, 1):
            hull('lupek', [(xx, sy * 1.9, 8.1) for xx in (-3.0, 3.0)] + [(xx, 0, 10.0) for xx in (-3.0, 3.0)]
                 + [(xx, sy * 1.9, 8.45) for xx in (-3.0, 3.0)] + [(xx, 0, 10.35) for xx in (-3.0, 3.0)])
        boxr('belki', -3.1, 3.1, -0.2, 0.2, 10.1, 10.6)
        # bell: short hanger, bronze body with a lip, clapper
        boxr('metal', -0.15, 0.15, -0.15, 0.15, 6.6, 7.6)
        cyl('braz', (0, 0, 4.1), 1.25, 0.35, 10, 1.15)
        cyl('braz', (0, 0, 4.45), 1.1, 1.8, 10, 0.72)
        cyl('braz', (0, 0, 6.25), 0.72, 0.45, 10, 0.3)
        cyl('metal', (0, 0, 3.6), 0.22, 0.6, 6)
        # bell rope down the post side
        beam('lina', (0.9, 0, 4.4), (1.5, 0.1, 1.2), 0.1)


# ================================================================ keeper's cottage and yard
CX, CY, CRZ = -25.0, -3.0, 0.08


def roof(W, D, ez, rise, ov=1.2, mat='lupek', strip=None, rows=4):
    """Gabled roof, ridge along local X (gables at +-X), eaves at +-Y."""
    strip = strip or mat + '_l'
    hw = W / 2 + ov * 0.8
    hd = D / 2 + ov
    slope = rise / (D / 2)
    ze = ez - ov * slope
    zr = ez + rise
    th = 0.45
    for s in (-1, 1):
        pts = []
        for x in (-hw, hw):
            pts += [(x, s * hd, ze), (x, 0, zr), (x, s * hd, ze + th), (x, 0, zr + th)]
        hull(mat, pts)
        for k in range(rows):
            t = (k + 0.4) / rows
            t2 = t - 0.5 / rows
            y1, z1 = s * hd * (1 - t), ze + (zr - ze) * t + th + 0.04
            y2, z2 = s * hd * (1 - t2), ze + (zr - ze) * t2 + th + 0.04
            hull(strip, [(x, y1, z1) for x in (-hw - 0.08, hw + 0.08)] + [(x, y2, z2 - 0.14) for x in (-hw - 0.08, hw + 0.08)]
                 + [(x, y1, z1 + 0.18) for x in (-hw - 0.08, hw + 0.08)])
    beam('belki', (-hw - 0.3, 0, zr + 0.5), (hw + 0.3, 0, zr + 0.5), 0.55)
    for x in (-hw - 0.12, hw + 0.12):
        for s in (-1, 1):
            beam('belki', (x, s * hd, ze + 0.1), (x, 0, zr + 0.55), 0.32, 0.55)
    for x in (-W / 2, W / 2):
        prism('kamien', [(-D / 2, ez), (0, ez + rise - 0.1), (D / 2, ez)], 0.6, mtx((x, 0, 0), (0, 0, math.pi / 2)))


def window(c, rz, w=2.0, h=2.4, shutters=True):
    """Plain lit window (no bars): frame, sill, open shutters. Built on the wall plane x = 0 facing +X."""
    with local(c, rz):
        boxr('okno', -0.2, 0.08, -w / 2, w / 2, 0, h)
        boxr('belki', -0.1, 0.25, -w / 2 - 0.3, w / 2 + 0.3, h, h + 0.35)
        boxr('kamien2', -0.1, 0.45, -w / 2 - 0.4, w / 2 + 0.4, -0.35, 0.0)
        for s in (-1, 1):
            boxr('belki', -0.1, 0.22, s * (w / 2), s * (w / 2 + 0.3), 0, h)
            if shutters:
                boxr('okiennice', 0.0, 0.2, s * (w / 2 + 0.35), s * (w / 2 + 0.35 + w / 2), 0.05, h - 0.05)
        light((0.9, 0, h / 2), 70)


def cottage():
    global G
    G = 'chata'
    W, D, H = 17.0, 10.5, 7.2
    with local((CX, CY, 0.0), CRZ):
        boxr('k_dark', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -0.8, 0.8)
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, 0.8, H)
        # quoins
        for sx in (-1, 1):
            for sy in (-1, 1):
                for k in range(4):
                    z = 1.2 + k * 1.5
                    a = (k % 2)
                    boxr('kamien2', sx * W / 2 - sx * (1.4 if a else 0.8), sx * W / 2 + sx * 0.12,
                         sy * D / 2 - sy * (0.8 if a else 1.4), sy * D / 2 + sy * 0.12, z, z + 1.1)
        roof(W, D, H, 5.6, 1.2)
        # chimney on the east gable
        boxr('kamien', W / 2 - 3.2, W / 2 - 1.2, 0.6, 2.6, H, H + 8.6)
        boxr('k_dark', W / 2 - 3.45, W / 2 - 0.95, 0.35, 2.85, H + 8.6, H + 9.1)
        boxr('czern', W / 2 - 2.9, W / 2 - 1.5, 0.9, 2.3, H + 9.1, H + 9.15)
        # front (-Y): door with a stone surround and a lantern on a bracket, two windows
        boxr('drzwi', -2.0, 1.2, -D / 2 - 0.15, -D / 2 + 0.1, 0.8, 6.0)
        boxr('kamien2', -2.6, -2.0, -D / 2 - 0.3, -D / 2 + 0.1, 0.8, 6.4)
        boxr('kamien2', 1.2, 1.8, -D / 2 - 0.3, -D / 2 + 0.1, 0.8, 6.4)
        boxr('kamien2', -2.8, 2.0, -D / 2 - 0.4, -D / 2 + 0.1, 6.0, 6.8)
        boxr('k_dark', -2.6, 1.8, -D / 2 - 1.4, -D / 2, 0.0, 0.8)          # doorstep
        boxr('metal', 2.3, 2.6, -D / 2 - 1.0, -D / 2, 5.2, 5.4)
        lantern((2.45, -D / 2 - 0.8, 5.4), 0.75, 220)
        window((-5.6, -D / 2, 2.6), -math.pi / 2)
        window((5.6, -D / 2, 2.6), -math.pi / 2)
        # back (+Y, towards the tower), gable windows
        window((-3.0, D / 2, 2.6), math.pi / 2)
        window((4.5, D / 2, 2.6), math.pi / 2, shutters=False)
        window((W / 2, 0.0, 2.8), 0.0, 1.6, 2.2)
        window((-W / 2, -1.5, 2.8), math.pi, 1.6, 2.2, shutters=False)
        # lean-to woodshed on the west gable with firewood
        x1 = -W / 2 - 5.2
        for yy in (-D / 2 + 0.4, D / 2 - 0.4):
            boxr('belki', x1 - 0.3, x1 + 0.3, yy - 0.3, yy + 0.3, 0.0, 4.3)
        boxr('belki', x1 - 0.35, x1 + 0.35, -D / 2, D / 2, 4.1, 4.6)
        hull('lupek', [(-W / 2, y, 6.1) for y in (-D / 2 - 0.8, D / 2 + 0.8)] + [(x1 - 1.0, y, 4.3) for y in (-D / 2 - 0.8, D / 2 + 0.8)]
             + [(-W / 2, y, 6.5) for y in (-D / 2 - 0.8, D / 2 + 0.8)] + [(x1 - 1.0, y, 4.7) for y in (-D / 2 - 0.8, D / 2 + 0.8)])
        woodpile((-W / 2 - 2.6, 0.0, 0.0), D - 1.6, 4, math.pi / 2)


def woodpile(c, L, rows, rz):
    """Logs lying along local Y, stacked in rows; sawn ends face +X/-X."""
    with local(c, rz):
        n = int(L / 0.8)
        boxr('belki', -1.5, 1.5, -L / 2, L / 2, 0.0, 0.25)
        for r in range(rows):
            k = n - r
            for i in range(k):
                x = -L / 2 + 0.4 + (r * 0.4) + i * 0.8
                if x > L / 2 - 0.3:
                    continue
                z = 0.25 + 0.38 + r * 0.7
                cyl('kora', (x, -1.35, z), 0.38, 2.7, 5, rot=(-math.pi / 2, 0, 0))
                cyl('sloj', (x, 1.36, z), 0.32, 0.05, 5, rot=(-math.pi / 2, 0, 0))


def barrel(c, s=1.0, m='drewno'):
    x, y, z = c
    pts = []
    for i in range(7):
        a = 2 * math.pi * (i + 0.5) / 7
        for (r, zz) in ((0.8, 0.0), (0.93, 0.9), (0.8, 1.8)):
            pts.append((x + r * s * math.cos(a), y + r * s * math.sin(a), z + zz * s))
    hull(m, pts)
    for zz in (0.22, 1.45):
        band('metal', (x, y, z + zz * s), 0.89 * s, 0.14 * s, 7)


def crate(c, s=1.0, rz=0.0):
    with local(c, rz, s):
        boxr('deski', -0.9, 0.9, -0.9, 0.9, 0.2, 1.6)
        boxr('stare2', -0.96, 0.96, -0.96, 0.96, 0.0, 0.25)
        boxr('stare2', -0.96, 0.96, -0.96, 0.96, 1.55, 1.8)


def coil(c, r=0.8):
    x, y, z = c
    cyl('lina', (x, y, z), r, 0.3, 8)
    cyl('lina', (x, y, z + 0.3), r * 0.8, 0.25, 8)


def pot(c, rz=0.0):
    """Lobster pot: a half-barrel of slats with a net end."""
    with local(c, rz):
        boxr('stare', -0.8, 0.8, -0.6, 0.6, 0.0, 0.18)
        cyl('siec', (0, -0.6, 0.62), 0.6, 1.2, 6, rot=(-math.pi / 2, 0, 0))
        for yy in (-0.55, 0.0, 0.55):
            hull('stare', [(math.cos(a) * 0.66, yy + dy, 0.62 + math.sin(a) * 0.66) for a in (0, 0.8, 1.6, 2.4, 3.14) for dy in (-0.08, 0.08)])


def net_rack(c, rz, L=6.0):
    with local(c, rz):
        for y in (-L / 2, L / 2):
            for s in (-1, 1):
                beam('stare2', (s * 1.4, y, 0), (0, y, 4.6), 0.25)
        beam('drewno', (0, -L / 2 - 0.3, 4.4), (0, L / 2 + 0.3, 4.4), 0.25)
        hull('siec', [(0, y, 4.45) for y in (-L / 2 + 0.3, L / 2 - 0.3)]
             + [(s * 0.95, y, 1.0 + 0.3 * (y > 0)) for s in (-1, 1) for y in (-L / 2 + 0.6, L / 2 - 0.6)]
             + [(s * 0.55, 0, 2.2) for s in (-1, 1)])
        for s in (-1, 1):
            for k in range(5):
                y = -L / 2 + 0.9 + k * (L - 1.8) / 4
                box('korek', (s * 0.98, y, 1.05 + 0.15 * (y > 0)), (0.3, 0.45, 0.3))


def drystone(pts, h=2.0, t=1.2, gaps=(), seed=0):
    """Dry-stone wall along a polyline; gaps = list of segment indices left open."""
    rr = random.Random(seed)
    for i in range(len(pts) - 1):
        if i in gaps:
            continue
        a, b_ = Vector(pts[i]), Vector(pts[i + 1])
        d = (b_ - a)
        L = d.length
        n = max(1, int(L / 2.6))
        for k in range(n):
            p0 = a + d * (k / n)
            p1 = a + d * ((k + 1) / n)
            hh = h + rr.uniform(-0.25, 0.2)
            dd = (p1 - p0).normalized()
            nn = Vector((-dd.y, dd.x)) * (t / 2)
            q = [p0 - dd * 0.1, p1 + dd * 0.1]
            hull('kamien' if (k + i) % 3 else 'k_dark',
                 [(p.x + s * nn.x, p.y + s * nn.y, z) for p in q for s in (-1, 1) for z in (-0.4,)]
                 + [(p.x + s * nn.x * 0.8, p.y + s * nn.y * 0.8, hh + rr.uniform(-0.15, 0.15)) for p in q for s in (-1, 1)])
        # cap stones
        for k in range(n):
            p = a + d * ((k + 0.5) / n)
            rock('kamien2', (p.x, p.y, h + 0.1), (1.0, 0.7, 0.35), seed * 100 + i * 10 + k, 7, flat=0.3)


YARD = [(-12.5, -16.5), (-12.5, -25.5), (-40.0, -25.5), (-40.0, -9.5)]


def yard():
    global G
    G = 'podworze'
    drystone(YARD, 2.0, 1.2, seed=3)
    drystone([(-12.5, -12.2), (-12.5, -8.0)], 2.0, 1.2, seed=4)
    # gate pillars with lanterns on top, a low timber gate standing open
    for yy in (-16.5, -12.2):
        boxr('kamien2', -13.4, -11.6, yy - 0.9, yy + 0.9, -0.3, 3.0)
        boxr('k_dark', -13.6, -11.4, yy - 1.1, yy + 1.1, 3.0, 3.4)
    lantern((-12.5, -16.5, 3.4), 0.85, 230)
    with local((-12.5, -12.2 - 0.9, 0.0), 2.2):
        for zz in (0.6, 2.0):
            boxr('stare', 0.0, 3.6, -0.1, 0.1, zz, zz + 0.4)
        for xx in (0.2, 1.8, 3.4):
            boxr('stare', xx - 0.12, xx + 0.12, -0.12, 0.12, 0.3, 2.7)
        beam('stare2', (0.3, 0, 0.7), (3.3, 0, 2.3), 0.2, 0.2)
    # yard gear: chopping block and axe, net rack, barrels, crates, pots, a fish line, a cart
    cyl('kora', (-20.0, -19.0, 0.0), 1.0, 1.4, 7)
    cyl('sloj', (-20.0, -19.0, 1.4), 0.95, 0.05, 7)
    beam('drewno', (-20.2, -19.1, 1.45), (-21.2, -19.6, 2.9), 0.16)
    hull('metal', [(-20.0, -19.0, 1.45), (-19.6, -18.85, 1.45), (-20.2, -19.1, 1.9), (-19.7, -18.9, 1.9),
                   (-20.0, -19.0 + 0.12, 1.6), (-19.6, -18.85 + 0.12, 1.6)])
    for k, (x, y) in enumerate(((-21.2, -17.2), (-22.6, -18.4), (-19.0, -17.4), (-18.5, -21.0))):
        cyl('kora', (x, y, 0.0), 0.32, 0.9, 5, rot=(0, 0, k))
    net_rack((-31.0, -20.5, 0.0), 0.0, 7.0)
    for p in ((-36.6, -12.2), (-38.0, -14.0), (-36.4, -14.2)):
        barrel((p[0], p[1], 0.0), 0.95)
    crate((-37.6, -22.8, 0.0), 1.0, 0.2)
    crate((-35.6, -23.4, 0.0), 0.9, -0.3)
    crate((-36.6, -23.0, 1.8), 0.8, 0.5)
    for k, p in enumerate(((-15.8, -23.4), (-17.6, -23.6), (-16.6, -23.4))):
        pot((p[0], p[1], 0.0 if k < 2 else 1.25), 0.1 * k)
    # a fish basket by the door
    cyl('stare', (-18.6, -10.6, 0.0), 0.7, 0.9, 7, 0.9)
    for k in range(3):
        with local((-18.6 + 0.3 * math.cos(k * 2.1), -10.6 + 0.3 * math.sin(k * 2.1), 0.95), k * 2.1, 0.55):
            hull('ryba', [(0, -1.0, 0), (0, 0.6, 0), (0.18, -0.1, 0), (-0.18, -0.1, 0), (0, -0.1, 0.32), (0, -0.1, -0.1)])
    # bench by the cottage door
    with local((CX - 5.5, CY - 7.3, 0.0), CRZ):
        boxr('deski', -1.8, 1.8, -0.5, 0.5, 1.3, 1.6)
        for s in (-1, 1):
            boxr('belki', s * 1.4 - 0.2, s * 1.4 + 0.2, -0.4, 0.4, 0.0, 1.3)
    # a second net rack and a stack of lobster pots outside the yard, by the path
    net_rack((-20.0, -33.0, 0.0), math.pi / 2 + 0.6, 6.0)
    for k, (dx, dy, dz) in enumerate(((0, 0, 0), (1.7, 0.1, 0), (0.85, 0.05, 1.25))):
        pot((-11.0 + dx, -34.5 + dy, dz), 0.05 * k)
    coil((-13.8, -36.0, 0.0), 0.8)
    # heath shrubs (gorse, juniper) on the plateau, clear of the path, the yard and the terrace
    rs = random.Random(41)
    k = 0
    while k < 22:
        x, y = rs.uniform(-50, 32), rs.uniform(-54, 46)
        if abs(x - 0) < 6 and y < 14 or (-42 < x < -10 and -28 < y < 8) or (x - TX) ** 2 + (y - TY) ** 2 < 19 ** 2:
            continue
        if not inside(x, y, 4.0):
            continue
        sz = rs.uniform(1.0, 2.2)
        blob(('igly3', 'trawa2', 'igly')[k % 3], (x, y, sz * 0.45), (sz * 1.4, sz * 1.1, sz * 0.85), 900 + k, 10,
             (0, 0, rs.uniform(0, 3)))
        if k % 4 == 0:
            blob('wrzos', (x + sz, y - sz * 0.4, sz * 0.3), (sz * 0.8, sz * 0.7, sz * 0.5), 950 + k, 8)
        k += 1
    # timber fence along the east cliff and by the sea stairs' head (posts with two rails on their land side)
    fence([(18, -52), (27, -50), (38, -46), (36, -38), (32, -28.5)])
    fence([(31.5, -24.5), (29.5, -16), (31, -6), (27.5, 5)])
    fence([(-46, 12), (-38, 21), (-30, 27), (-23, 33)])


def fence(pts, h=3.2):
    pts = [Vector(p) for p in pts]
    posts = []
    for i in range(len(pts) - 1):
        a, b_ = pts[i], pts[i + 1]
        n = max(1, int((b_ - a).length / 3.2))
        for k in range(n):
            posts.append(a.lerp(b_, k / n))
    posts.append(pts[-1])
    for i, p in enumerate(posts):
        boxr('stare2', p.x - 0.22, p.x + 0.22, p.y - 0.22, p.y + 0.22, -0.4, h + (0.2 if i % 2 else 0.0))
    for i in range(len(posts) - 1):
        a, b_ = posts[i], posts[i + 1]
        for zz in (1.2, 2.6):
            beam('stare', (a.x, a.y, zz), (b_.x, b_.y, zz + (0.12 if i % 2 else -0.08)), 0.18, 0.12)


# ================================================================ sea stairs, landing and jetty
# centre line of the stairs: flights between landings (x, y, z)
STAIRS = [(31.5, -28.5, 0.0), (40.4, -29.0, -2.6), (41.2, -18.5, -6.6), (41.8, -15.5, -6.6), (43.5, -5.5, -10.6), (43.5, -2.5, -10.6)]
LEDGE_Z = -10.8
JETTY_Y = 0.0


def sea_stairs():
    global G
    G = 'schody'
    W = 3.8
    for i in range(len(STAIRS) - 1):
        a, b_ = Vector(STAIRS[i]), Vector(STAIRS[i + 1])
        d = b_ - a
        flat = Vector((d.x, d.y, 0))
        L = flat.length
        dz = d.z
        dirn = flat.normalized()
        rz = math.atan2(dirn.y, dirn.x)
        n = max(1, int(round(abs(dz) / 0.8)))
        zw = WATER - 1.5 - a.z          # local z of the sea bed under the flight
        if abs(dz) < 0.3:
            # landing on a built stone pier against the cliff
            with local((a.x, a.y, a.z), rz):
                boxr('bruk2', -0.6, L + 0.6, -W / 2 - 0.4, W / 2 + 0.4, -0.5, 0.0)
                hull('k_dark', [(x, y, -0.5) for x in (-0.6, L + 0.6) for y in (-W / 2 - 0.4, W / 2 + 3.0)]
                     + [(x, y, zw) for x in (-1.4, L + 1.4) for y in (-W / 2 - 1.6, W / 2 + 3.0)])
                rock('mokry', (L / 2, -W / 2 - 1.8, zw + 1.6), (L / 2 + 1.8, 1.8, 1.6), 790 + i, 10, flat=0.3)
            continue
        with local((a.x, a.y, a.z), rz):
            for k in range(n):
                x0 = L * k / n
                x1 = L * (k + 1) / n
                zt = dz * (k + 1) / n
                boxr('kamien2' if k % 2 else 'bruk2', x0 - 0.05, x1 + 0.25, -W / 2, W / 2, zt - 0.6, zt)
            # the built stair wall under the flight, battered towards the sea, into the cliff on the land side
            hull('k_dark', [(0.0, y, -0.6) for y in (-W / 2, W / 2 + 3.0)] + [(L, y, dz - 0.6) for y in (-W / 2, W / 2 + 3.0)]
                 + [(x, y, zw) for x in (-0.8, L + 0.8) for y in (-W / 2 - 1.4, W / 2 + 3.0)])
            # a darker string course and buttresses on the sea face
            for k in range(2):
                t = (k + 0.5) / 2
                zt = dz * t
                hull('skala2', [(L * t + dx, -W / 2 - dy, z) for dx in (-0.7, 0.7) for (dy, z) in
                                ((0.0, zt - 0.8), (0.3, zt - 1.6), (1.7, zw), (0.0, zw))])
            rock('mokry', (L / 2, -W / 2 - 1.8, zw + 1.4), (L / 2 + 1.5, 1.8, 1.6), 700 + i, 10, flat=0.3)
            # low kerb on the sea side of the flight
            hull('k_dark', [(0.0, -W / 2, 0.5), (L, -W / 2, dz + 0.5), (0.0, -W / 2 - 0.6, 0.5), (L, -W / 2 - 0.6, dz + 0.5),
                            (0.0, -W / 2, -0.6), (L, -W / 2, dz - 0.6), (0.0, -W / 2 - 0.6, -0.6), (L, -W / 2 - 0.6, dz - 0.6)])
    # lantern posts on the landings (lantern sits on the post top)
    for p in ((40.4, -29.0, -2.6), (41.8, -16.5, -6.6)):
        boxr('belki', p[0] + 1.6, p[0] + 2.1, p[1] - 0.25, p[1] + 0.25, p[2], p[2] + 3.6)
        lantern((p[0] + 1.85, p[1], p[2] + 3.6), 0.75, 200)
    # rock shelf at the waterline under the last flight (the landing stage)
    hull('kamien', [(39.0, -6.0, LEDGE_Z), (49.5, -6.0, LEDGE_Z), (49.5, 6.0, LEDGE_Z), (38.0, 6.0, LEDGE_Z),
                    (37.0, -7.5, WATER - 3), (51.0, -7.5, WATER - 3), (51.0, 7.5, WATER - 3), (36.5, 7.5, WATER - 3)])
    hull('mokry', [(36.6, -7.6, WATER - 0.4), (51.1, -7.6, WATER - 0.4), (51.1, 7.6, WATER - 0.4), (36.4, 7.6, WATER - 0.4),
                   (36.4, -7.9, WATER - 3.2), (51.4, -7.9, WATER - 3.2), (51.4, 7.9, WATER - 3.2), (36.2, 7.9, WATER - 3.2)])
    for k in range(5):      # flags on the shelf
        boxr('bruk2', 40 + k * 1.9, 41.6 + k * 1.9, -5.0 + (k % 2) * 0.6, -3.6 + (k % 2) * 0.6, LEDGE_Z, LEDGE_Z + 0.08)
    # gear on the shelf: barrels, coils, a crate, oars against the rock
    barrel((40.5, 3.8, LEDGE_Z), 0.95)
    barrel((42.3, 4.6, LEDGE_Z), 0.9)
    coil((45.5, 4.5, LEDGE_Z), 0.85)
    crate((41.0, -4.0, LEDGE_Z), 0.9, 0.3)
    for k in range(2):
        beam('deski', (38.8 + k * 0.6, 5.0 + k * 0.4, LEDGE_Z), (38.4 + k * 0.6, 4.2 + k * 0.4, LEDGE_Z + 5.0), 0.16, 0.16)


def jetty():
    global G
    G = 'pomost'
    zd = LEDGE_Z + 0.05
    x0, x1 = 49.0, 71.0
    W = 4.6
    # piles in pairs, stringers, planks
    for k in range(6):
        x = x0 + 1.0 + k * (x1 - x0 - 1.5) / 5
        for s in (-1, 1):
            cyl('pal', (x, JETTY_Y + s * (W / 2 + 0.1), WATER - 4.5), 0.38, zd - (WATER - 4.5) + (1.6 if k == 5 else 0.0), 6)
        beam('belki', (x, JETTY_Y - W / 2 - 0.3, zd - 0.7), (x, JETTY_Y + W / 2 + 0.3, zd - 0.7), 0.5)
    for s in (-1, 1):
        boxr('belki', x0, x1, JETTY_Y + s * (W / 2 - 0.6) - 0.25, JETTY_Y + s * (W / 2 - 0.6) + 0.25, zd - 0.95, zd - 0.35)
    nP = int((x1 - x0) / 0.9)
    for k in range(nP):
        x = x0 + k * (x1 - x0) / nP
        boxr('deski' if k % 3 else 'stare', x + 0.04, x + (x1 - x0) / nP - 0.06, JETTY_Y - W / 2, JETTY_Y + W / 2,
             zd - 0.35, zd - 0.05 + (0.03 if k % 2 else 0.0), bottom=False)
    # bollards and a lantern post at the head
    for x in (56.0, 66.0):
        cyl('pal', (x, JETTY_Y - W / 2 + 0.4, zd), 0.38, 1.4, 6, 0.3)
    boxr('belki', x1 - 1.0, x1 - 0.4, JETTY_Y + W / 2 - 0.7, JETTY_Y + W / 2 - 0.1, zd, zd + 4.4)
    lantern((x1 - 0.7, JETTY_Y + W / 2 - 0.4, zd + 4.4), 0.85, 240)
    # rope from the bollard to the boat, nets heaped, a fish basket
    rowboat((61.0, JETTY_Y - W / 2 - 2.3, WATER - 0.2), -0.05)
    rope((56.0, JETTY_Y - W / 2 + 0.4, zd + 1.3), (57.6, JETTY_Y - W / 2 - 2.1, WATER + 1.0), 0.3, 0.1)
    blob('siec', (52.5, JETTY_Y + 1.0, zd + 0.25), (1.4, 1.0, 0.45), 77, 10)
    for k in range(4):
        box('korek', (51.6 + k * 0.6, JETTY_Y + 0.6 + (k % 2) * 0.9, zd + 0.55), (0.32, 0.45, 0.3))
    cyl('stare', (68.0, JETTY_Y + 0.8, zd), 0.7, 0.9, 7, 0.9)
    for k in range(3):
        with local((68.0 + 0.3 * math.cos(k * 2.1), JETTY_Y + 0.8 + 0.3 * math.sin(k * 2.1), zd + 0.95), k * 2.1, 0.55):
            hull('ryba', [(0, -1.0, 0), (0, 0.6, 0), (0.18, -0.1, 0), (-0.18, -0.1, 0), (0, -0.1, 0.32), (0, -0.1, -0.1)])
    pot((60.5, JETTY_Y - 1.4, zd), 0.4)


def oar(a, b_):
    beam('deski', a, b_, 0.16)
    d = (Vector(b_) - Vector(a)).normalized()
    p = Vector(b_) - d * 0.9
    beam('deski', p, Vector(b_) + d * 0.6, 0.12, 0.6)


def rowboat(c, rz, L=8.0, B=2.9, oars=True):
    with local(c, rz + math.pi / 2):
        T = [0.0, 0.15, 0.5, 0.85, 1.0]
        F = [0.55, 0.85, 1.0, 0.8, 0.12]
        ZT = [1.25, 1.1, 1.0, 1.15, 1.45]
        secs = []
        for t, f, zt in zip(T, F, ZT):
            y = -L / 2 + t * L
            w = B / 2 * f
            ins = min(0.18, w * 0.5)
            kz = -0.55 if 0 < t < 1 else -0.1
            secs.append([(-w, y, zt), (-w * 0.8, y, 0.1), (0, y, kz), (w * 0.8, y, 0.1), (w, y, zt),
                         (w - ins, y, zt), (w - ins, y, 0.05), (-(w - ins), y, 0.05), (-(w - ins), y, zt)])
        loft(['kadlub', 'kadlub2', 'kadlub2', 'kadlub', 'belki', 'deski', 'stare', 'deski', 'belki'], secs,
             inward={5, 6, 7}, caps=("kadlub", "kadlub"))
        boxr('pas', -B / 2 - 0.02, B / 2 + 0.02, -L * 0.3, L * 0.3, 0.7, 0.85)
        for y in (-L * 0.15, L * 0.2):
            boxr('deski', -B / 2 + 0.2, B / 2 - 0.2, y - 0.35, y + 0.35, 0.55, 0.75)
        if oars:
            oar((-B / 2 + 0.3, -0.6, 0.9), (B / 2 - 0.2, 2.6, 0.85))
            blob('siec', (0.2, -2.6, 0.5), (0.8, 0.6, 0.3), 78, 8)


# ================================================================ pines and rocks
def pine(x, y, h, lean_a, lean, seed, z0=0.0):
    rr = random.Random(seed)
    d = Vector((math.cos(lean_a), math.sin(lean_a), 0))
    s = h / 18.0
    pts = [Vector((x, y, z0 - 0.5))]
    for t in (0.3, 0.62, 0.86, 1.0):
        k = t ** 1.6
        pts.append(Vector((x, y, z0)) + d * lean * k + Vector((0, 0, h * t)))
    rad = [0.85 * s, 0.7 * s, 0.5 * s, 0.32 * s, 0.12 * s]
    for i in range(len(pts) - 1):
        limb('kora', pts[i], pts[i + 1], rad[i], rad[i + 1], 6)
    # flattened crown clumps swept to the lee side (wind from the sea): per tier a main pad and two side pads
    tiers = [(0.58, 5.0, 1.9), (0.76, 6.2, 2.1), (0.92, 4.4, 1.9), (1.04, 2.6, 1.5)]
    side = Vector((-d.y, d.x, 0))
    for j, (t, r, th) in enumerate(tiers):
        k = t ** 1.6
        c = Vector((x, y, z0)) + d * (lean * k + r * s * 0.3) + Vector((0, 0, h * t)) + side * rr.uniform(-0.8, 0.8)
        mat = ('igly', 'igly2', 'igly3')[(seed + j) % 3]
        blob(mat, tuple(c), (r * s * 0.95, r * s * 0.7, th * s * 1.2), seed * 10 + j, 11,
             (0, 0, math.atan2(d.y, d.x) + rr.uniform(-0.3, 0.3)))
        if j < 3:
            for sg in (-1, 1):
                cc = c + side * sg * r * s * rr.uniform(0.6, 0.85) + d * r * s * rr.uniform(0.0, 0.45) \
                    - Vector((0, 0, th * s * rr.uniform(0.2, 0.6)))
                blob(('igly', 'igly2', 'igly3')[(seed + j + sg + 3) % 3], tuple(cc),
                     (r * s * 0.6, r * s * 0.5, th * s * 0.85), seed * 10 + j + 5 * sg + 50, 9,
                     (0, 0, rr.uniform(0, 3)))
            base = Vector((x, y, z0)) + d * lean * k + Vector((0, 0, h * t - 0.6))
            limb('kora', tuple(base), tuple(c - Vector((0, 0, 0.3))), 0.22 * s, 0.1 * s, 4)


PINES = [(-44, -30, 19, 2.0), (-47, -12, 15, 2.4), (-35, 14, 21, 2.2), (-26, 24, 14, 2.6), (-42, 2, 17, 1.9),
         (24, -44, 17, 1.0), (20, -20, 14, 1.4), (-10, 34, 13, 2.6), (12, -54, 12, 1.4)]


def pines():
    global G
    G = 'sosny'
    for k, (x, y, h, a) in enumerate(PINES):
        # lean inland and away from the nearest cliff edge (a: lean direction, radians)
        d = Vector((-x * 0.012, -1.0)).normalized()     # inland: south, a little towards the cape's spine
        pine(x, y, h, math.atan2(d.y, d.x) + (k % 3 - 1) * 0.15, h * 0.42, 50 + k)
        rock('skala3', (x + 1.2, y - 0.8, 0.0), (1.8, 1.4, 0.7), 60 + k, 8, flat=0.2)


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(31)
    # outcrops on the plateau
    for k, (x, y, s) in enumerate(((-6, -46, 3.4), (16, -30, 2.6), (-44, -46, 4.2), (14, 22, 3.0), (-16, 20, 2.6),
                                   (24, -8, 2.2), (-48, -26, 3.0))):
        rock('skala3' if k % 2 else 'skala', (x, y, 0.2), (s * 1.3, s, s * 0.8), 400 + k, 11, flat=0.25)
        rock('skala2', (x + s, y + s * 0.6, 0.1), (s * 0.6, s * 0.5, s * 0.45), 420 + k, 9, flat=0.25)
    # boulders at the cliff foot along the waterline, wet
    pts = resample(OUTLINE, 9.0)
    for k, p in enumerate(pts):
        if p.y < -50 or rr.random() < 0.3:
            continue
        if 34 < p.x and -10 < p.y < 10:
            continue    # keep the landing clear
        c = Vector((p.x, p.y))
        out = c.normalized() if c.length > 1 else Vector((0, 1))
        q = c + out * rr.uniform(7.0, 11.0)
        s = rr.uniform(2.0, 4.6)
        rock('mokry' if k % 3 == 0 else 'skala2', (q.x, q.y, WATER + s * 0.15), (s * 1.3, s, s * 0.9), 500 + k, 10, flat=0.4)
    # sea stacks off the tip
    for k, (x, y, sx, sy, h) in enumerate(((24, 72, 5.0, 4.2, 20.0), (-22, 66, 3.6, 3.2, 12.0), (32, 62, 2.6, 2.4, 7.0))):
        z = WATER - 3
        rock('skala', (x, y, z + h * 0.5), (sx, sy, h * 0.55), 600 + k, 13, flat=0.0)
        rock('mokry', (x + 0.4, y - 0.2, WATER), (sx * 1.25, sy * 1.25, 1.6), 610 + k, 10, flat=0.3)
        rock('skala3', (x - 0.6, y + 0.3, z + h * 1.02), (sx * 0.6, sy * 0.55, h * 0.16), 620 + k, 9, flat=0.2)


# ================================================================ render-only context
def water_material():
    m = bpy.data.materials.new('c_water')
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*lin('#17454E'), 1)
    p.inputs['Roughness'].default_value = 0.08
    return m


def mist_material(strength=0.55, mix=0.28, col='#8F9BB8', name='c_mist'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin(col), 1)
    em.inputs['Strength'].default_value = strength
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = mix
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs['Surface'])
    return m


def glow_material():
    """Soft halo round the lantern room (stands in for Roblox bloom): emission fading to the rim."""
    m = bpy.data.materials.new('c_glow')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin('#FFC27A'), 1)
    em.inputs['Strength'].default_value = 1.6
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 3.0
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 0.42
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    nt.links.new(inv.outputs[0], pw.inputs[0])
    nt.links.new(pw.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs['Surface'])
    return m


def add_mesh(coll, name, build, mat):
    me = bpy.data.meshes.new(name)
    b = bmesh.new()
    build(b)
    b.to_mesh(me)
    b.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def context_scene(coll):
    global G
    G = 'ctx'
    rr = random.Random(7)

    def sea(b):
        N, S = 60, 8.0
        grid = {}
        for i in range(N + 1):
            for j in range(N + 1):
                x = -N * S / 2 + i * S + 10
                y = -120 + j * S
                grid[i, j] = b.verts.new((x + rr.uniform(-1.5, 1.5) * (0 < i < N), y + rr.uniform(-1.5, 1.5) * (0 < j < N), WATER))
        for i in range(N):
            for j in range(N):
                b.faces.new([grid[i, j], grid[i + 1, j], grid[i + 1, j + 1]])
                b.faces.new([grid[i, j], grid[i + 1, j + 1], grid[i, j + 1]])
        for (x0, x1, y0, y1) in ((-6000, 6000, -120 + N * S, 8000), (-6000, -N * S / 2 + 10, -400, -120 + N * S),
                                 (N * S / 2 + 10, 6000, -400, -120 + N * S)):
            b.faces.new([b.verts.new((x0, y0, WATER)), b.verts.new((x1, y0, WATER)), b.verts.new((x1, y1, WATER)),
                         b.verts.new((x0, y1, WATER))])
    add_mesh(coll, 'c_water', sea, water_material())
    # the shore the cape grows from: a heath shelf at z 0 south of y -56 with cliffs to the sea east and west
    shore = [(-400, -56), (-120, -58), (-80, -62), (-55, -56), (48, -56), (70, -64), (110, -60), (400, -58),
             (400, -500), (-400, -500)]
    cliff_mass(shore, [(0.0, 0.0, 0.0, None), (-1.0, 1.0, 0.5, 'c_rock'), (-6.0, 2.5, 1.0, 'c_rock2'),
                       (-12.0, 4.0, 1.0, 'c_rock'), (-14.0, 5.5, 0.6, 'c_wet'), (-20.0, 7.0, 0.6, 'c_wet')], -0.02, 5,
               'c_land', 6.0, land=lambda p: p.y < -499 or abs(p.x) > 399)
    # the coast road on the land up to the cape
    path_strip('c_road', [(1, -400), (2, -200), (0, -110), (2, -75), (1, -58)], 5.0, 0.03)
    # pines and knolls on the land
    for k in range(70):
        x = rr.uniform(-300, 300)
        y = rr.uniform(-320, -72)
        if abs(x - 1) < 12:
            continue
        s = rr.uniform(1.1, 1.9)
        cyl('c_trunk', (x, y, 0), 0.5 * s, 2.0 * s, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl(('c_pine', 'c_pine2')[k % 2], (x, y, zz * s), rad * s, 3.6 * s, 6, 0.0)
    for k in range(10):
        side = -1 if k % 2 else 1
        rock('c_land2', (side * rr.uniform(40, 240), rr.uniform(-300, -110), -2), (rr.uniform(30, 55), rr.uniform(22, 40), rr.uniform(8, 20)),
             300 + k, 12, flat=0.2)
    # far coast and islands on the horizon
    for k in range(12):
        x = -1400 + k * 240 + rr.uniform(-40, 40)
        y = -900 + rr.uniform(-80, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(140, 200), rr.uniform(90, 150), 5, 0.0, (0, 0, rr.uniform(0, 3)))
    for k, (x, y, s) in enumerate(((-520, 700, 1.0), (-180, 1200, 0.7), (380, 900, 0.9), (760, 1400, 1.3), (-900, 1500, 1.1))):
        rock('c_isle', (x, y, WATER), (160 * s, 60 * s, 55 * s), 950 + k, 12, flat=0.05)
    # figures for scale: on the terrace, in the yard, on the jetty, on the path
    for (fx, fy, fz, frz) in ((TX + 3.0, TY - 12.0, TZ, 0.4), (-18.0, -16.0, 0.0, 2.2), (60.0, -0.8, LEDGE_Z + 0.05, 1.6),
                              (2.0, -30.0, 0.0, 0.1)):
        M = mtx((fx, fy, fz), (0, 0, frz))
        for (x0, x1, y0, y1, z0, z1) in ((-0.55, -0.05, -0.3, 0.3, 0, 2.2), (0.05, 0.55, -0.3, 0.3, 0, 2.2),
                                         (-0.65, 0.65, -0.38, 0.38, 2.2, 4.0), (-1.0, -0.68, -0.3, 0.3, 2.0, 3.9),
                                         (0.68, 1.0, -0.3, 0.3, 2.0, 3.9), (-0.4, 0.4, -0.4, 0.4, 4.0, 5.0)):
            hull('c_man', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], M)
    # mist banks over the sea and a low wisp round the cape foot
    mm = mist_material()
    for k, (y, h, x0, x1) in enumerate(((600, 50, -3000, 3000), (1100, 80, -3500, 3500),
                                        (-520, 60, -3000, 3000), (-760, 120, -3500, 3500))):
        def wall(b, y=y, h=h, x0=x0, x1=x1):
            b.faces.new([b.verts.new((x0, y, WATER - 1)), b.verts.new((x1, y, WATER - 1)), b.verts.new((x1, y, h)),
                         b.verts.new((x0, y, h))])
        add_mesh(coll, 'c_mist%d' % k, wall, mm)
    # a halo round the lantern room (render stand-in for bloom)
    zc = TZ + 60 + 1 + 5.4

    def halo(b):
        bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=12, radius=11.0,
                                  matrix=Matrix.Translation((TX, TY, zc)))
    add_mesh(coll, 'c_glow', halo, glow_material())


# ---------------------------------------------------------------- materials, objects, export, render
def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(ALLPAL[name])
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_group(g, items, coll):
    out = bmesh.new()
    mats = sorted(items)
    for mi, mname in enumerate(mats):
        b = items[mname]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            try:
                nf = out.faces.new([mp[v] for v in f.verts])
                nf.material_index = mi
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    if g != 'ctx':
        bmesh.ops.triangulate(out, faces=out.faces)
    name = ('latarnia_' if g != 'ctx' else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
    coll.objects.link(ob)
    return ob


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (0, 0, 0.5)
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('dusk')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp.color_ramp
    stops = [(0.0, '#B9907E'), (0.04, '#9A93A8'), (0.12, '#5A6890'), (0.36, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


SHOTS = [
    ((-104.0, 112.0, 6.0), (2.0, 4.0, 30.0), 22, 'PERSP'),             # (1) hero from the sea, north-west
    ((94.0, -92.0, 74.0), (6.0, 6.0, 16.0), 22, 'PERSP'),          # (2) 3/4 game camera over the land, south-east
    ((92.0, -46.0, -5.0), (40.0, -12.0, -4.0), 24, 'PERSP'),         # (3) the jetty and the sea stairs from the water
    ((1.0, -88.0, 5.0), (3.0, 20.0, 24.0), 22, 'PERSP'),            # (4) player eye on the approach path
    ((66.0, -34.0, 12.0), (38.0, -16.0, -5.0), 24, 'PERSP'),        # (5) check: the sea stairs
    ((-112.0, -100.0, 86.0), (4.0, 12.0, 22.0), 22, 'PERSP'),       # (6) check: 3/4 from the south-west
    ((-30.0, -50.0, 12.0), (-24.0, -10.0, 3.0), 24, 'PERSP'),       # (7) check: cottage and yard
]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.42'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.6, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-70)), 'XYZ')
    sun.visible_glossy = False
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.6
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(40)), 'XYZ')
    fill.visible_glossy = False
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6 if wgt < 5000 else 3.0
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        cam.data.lens = lens
        cam.data.clip_end = 8000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cape()
    tower()
    terrace()
    cottage()
    yard()
    sea_stairs()
    jetty()
    pines()
    rocks()
    sc = bpy.context.scene
    model = bpy.data.collections.new('latarnia_cypla')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-20s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', len(LIGHTS))
    for p, w, _ in LIGHTS:
        print('  LIGHT (%.1f, %.1f, %.1f) %d' % (p[0], p[1], p[2], w))
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        context_scene(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
