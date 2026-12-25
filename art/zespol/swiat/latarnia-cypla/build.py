"""Latarnia na Cyplu v02 (swiat.latarnia-cypla): the lighthouse on the cape of Wybrzeze Mgiel, the region's landmark.

The coast road climbs a cut through the cape's table: broad worn steps between rough kerbs, and over them two whale jaw
bones leaning together. A flagged path leads to a plaza paved in the rings of a great lens, on to the stairs of the
knoll's terrace and to the tower's arched door. The tower: a rough granite drum with a stone stair winding round it up
to a balcony one can walk, a tall limestone shaft with one broad slate-dark day mark, a corbelled gallery, the open lamp
room with its ribbed glowing lens under a copper dome, a fish for the wind. The keeper's world: the limewashed cottage
with oilskins by the door and the lamp workshop on its gable, a dry-stone yard with the boat keel-up over the tar pot, the
kale patch, lobster pots, a drying net, the vaulted oil store with its casks and handcart, the signal bell in its arch.
Sea stairs, shelf and jetty (v01) are where they were.

v02 has no turf of its own: the ground is the game's terrain, shaped by gz(x, y) (the placement's relief); the
cliffs' rocky rim, the paths, the walls and the knoll go down into it, so no sheet ends in an edge.

Units: 1 Blender unit = 1 stud. Origin = centre of the plateau at the ground level (the road comes in from -Y, the land
side; the sea is +Y, +X and -X). Waterline at z WATER = -13. Blender Z up, the GLB is Y up (game: x, z, -y). One object
per element group (latarnia_<group>), each with its own material slots, object origin = bottom centre; the 1-stud marker
cube `world_cape_lighthouse_01__ref` sits at the scene origin. v01's script: git history (commit ca7a1ab3).

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--pct 100] [--shots 1234]

Renders (Cycles, 1 thread): <ver>_1 from the road, <ver>_2 the plaza and the tower's foot, <ver>_3 the keeper's yard,
<ver>_4 from above. Terrain, sea, figures are render-only. Montage: python3 montage.py v02 <tris>
"""
import json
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
VER = arg('--ver', 'v02')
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
    'pal': '#4A3C30', 'drzwi': '#2E2017', 'okiennice': '#33605F', 'kora': '#4A3A2E', 'sloj': '#C9A574',
    # pines
    'igly': '#24442F', 'igly2': '#203C2A', 'igly3': '#2B4C35',
    # gear
    'siec': '#A79671', 'korek': '#C78E4A', 'lina': '#A8926A', 'metal': '#1E1E22', 'braz': '#8E6A3A',
    'kadlub': '#5A3D28', 'kadlub2': '#43301F', 'pas': '#2F4652', 'czern': '#121214', 'ryba': '#9EAAB0',
    # v02: the limestone shaft and its slate-dark day mark, limewash, bone, glass floats, oilskin, flowers, gulls
    'kamien3': '#7C7A78', 'wapien': '#C2B79F', 'bazalt_l': '#4C5560', 'fuga': '#66645F', 'tynk': '#CFC7B6', 'dachowka': '#9A5F42',
    'lupek2': '#434D5C', 'kosc': '#D5CAAF', 'kosc_ciemna': '#B7A98A', 'szklo': '#5FA3A0', 'szklo2': '#8DB98E', 'boja': '#C9853B',
    'oliwka': '#C8A03C', 'siec2': '#6F6650', 'ziemia': '#4F4031', 'kapusta': '#6E8F6A', 'wrzos2': '#83617F', 'janowiec': '#D8B23E',
    'zawciag': '#C48AA6', 'biel': '#E6E4DC', 'mewa': '#8E979F',
    # emissive
    'okno': '#F4B862', 'ogien': '#FFB35C', 'latarnia': '#FFD58A', 'zar': '#FFE2A0',
}
EMIT = {'okno': 1.4, 'ogien': 1.6, 'latarnia': 3.0, 'zar': 6.0}
ROUGH = {'metal': 0.45, 'braz': 0.4, 'miedz': 0.55, 'miedz2': 0.55, 'mokry': 0.35, 'wodorost': 0.5, 'szklo': 0.2, 'szklo2': 0.2}
METAL = {'metal': 0.6, 'braz': 0.8}
CTX = {'c_land': '#5C7A3A', 'c_land2': '#557A45', 'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_wet': '#2E3437',
       'c_road': '#6E6050', 'c_pine': '#24442F', 'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660',
       'c_far2': '#465373', 'c_isle': '#34405A', 'c_man': '#C22A22', 'c_foam': '#C9D3DA'}
ALLPAL = dict(PAL, **CTX)

WATER = -13.0
R = random.Random(20261222)
LIGHTS = []                     # (pos, watts, colour)

TX, TY, TZ = 4.0, 36.0, 6.0     # tower axis and the knoll terrace level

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
            # a corner bar: the two faces that show (the glass fills the rest)
            a, b_, z0, z1 = 0.42 * s, 0.3 * s, z + 0.2 * s, z + 1.3 * s
            face('metal', [(x + dx * a, y + dy * a, z0), (x + dx * b_, y + dy * a, z0), (x + dx * b_, y + dy * a, z1), (x + dx * a, y + dy * a, z1)], (0, dy, 0))
            face('metal', [(x + dx * a, y + dy * a, z0), (x + dx * a, y + dy * b_, z0), (x + dx * a, y + dy * b_, z1), (x + dx * a, y + dy * a, z1)], (dx, 0, 0))
    cyl('metal', (x, y, z + 1.3 * s), 0.62 * s, 0.5 * s, 4, 0.1 * s, a0=0.0)
    light((x, y, z + 0.8 * s), watts * s * s)


# ================================================================ the ground (the game's terrain, no turf of the model's)
# v02: the plateau has no grass sheet of its own any more. gz(x, y) is the ground the game draws under the model
# (tools/kit/world_models.py writes it as the placement's relief); every thing stands on it, the rocky rim, the paths
# and the knoll go down into it.
# top edge of the plateau (ccw from the land side, south-west)
OUTLINE = [(-50, -57), (-30, -59), (-10, -59), (10, -58), (30, -57), (44, -54), (42, -44), (36, -32), (33, -20),
           (35, -8), (31, 6), (29, 18), (28.5, 30), (27, 42), (21, 52), (11, 58), (-2, 59), (-13, 54), (-20, 46),
           (-25, 36), (-33, 28), (-42, 20), (-46.5, 10), (-50.5, 4), (-49.5, -6), (-54.5, -13), (-52.5, -22), (-56, -31), (-53, -40)]
# (dz, outset, jitter, material of the band above this ring)
CLIFF = [(-0.9, 1.1, 0.4, 'skala3'), (-4.6, 2.0, 0.9, 'skala'), (-5.3, 3.3, 0.6, 'skala3'),
         (-9.4, 3.9, 1.0, 'skala2'), (-11.6, 4.9, 0.8, 'skala'), (-13.4, 5.6, 0.6, 'wodorost'), (-19.0, 7.4, 0.8, 'mokry')]
ROAD_X = 1.4                    # where the coast road arrives (y -66, 2.6 under the plateau: a cut through the table)
PLAZA = (4.0, -4.0)             # the ring plaza: the worn stone rings of the great lens
YARD_BOX = (-41.5, -11.0, -27.0, 8.0)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def gz(x, y):
    """The ground's height at (x, y)."""
    z = 0.42 * (math.sin(x * 0.12 + 1.1) * math.sin(y * 0.1 + 0.4) + 0.5 * math.sin(x * 0.21 - y * 0.17))
    flat = max(smooth(1.6 - math.hypot(x - PLAZA[0], y - PLAZA[1]) / 14.0),
               smooth(1.0 - max(YARD_BOX[0] - x, x - YARD_BOX[1], YARD_BOX[2] - y, y - YARD_BOX[3], 0.0) / 8.0),
               smooth(1.9 - math.hypot(x - 31.0, y + 28.0) / 7.0), smooth((-40.0 - y) / 8.0))
    z *= 1.0 - flat
    z += 1.6 * smooth((34.0 - math.hypot(x - TX, y - TY)) / 13.0)          # the ground swells up to the knoll
    z -= smooth((-42.0 - y) / 14.0) * smooth((-6.0 - x) / 14.0)             # the land west of the road lies lower
    if y < -42.0:                                                          # the road's cut
        cut = -2.6 * smooth((-43.0 - y) / 23.0)
        z += (cut - z) * smooth((10.0 - abs(x - ROAD_X)) / 4.0)
    return z


def has_ground(x, y):
    """Where the model shapes the game's ground: the plateau, and the road's cut at its land end."""
    return (y > -54.5 and inside(x, y)) or (-66.5 < y <= -54.5 and abs(x - ROAD_X) < 11.0)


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


def resample(pts, step, closed=True):
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b_ = Vector(pts[i]), Vector(pts[(i + 1) % n])
        k = max(1, int((b_ - a).length / step))
        for j in range(k):
            out.append(a.lerp(b_, j / k))
    if not closed:
        out.append(Vector(pts[-1]))
    return out


def quad(m, q):
    b = bm(m)
    b.faces.new([b.verts.new(P(p)) for p in q])


def face(m, pts, out):
    """One face turned towards `out`."""
    v = [Vector(p) for p in pts]
    n = (v[1] - v[0]).cross(v[-1] - v[0])
    quad(m, v if n.dot(Vector(out)) > 0 else v[::-1])


def cliff_mass(outline, levels, z0, seed, top, step=4.0, land=None):
    """A closed rock mass with a flat top (the render's distant shore)."""
    rr = random.Random(seed)
    pts = resample(outline, step)
    n = len(pts)
    rings = []
    for (dz, off, jit, _) in levels:
        ring = []
        for i in range(n):
            d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
            p = pts[i] + Vector((d.y, -d.x)) * off + Vector((rr.uniform(-jit, jit), rr.uniform(-jit, jit)))
            ring.append(Vector((p.x, p.y, z0 + dz + (rr.uniform(-0.35, 0.35) if 0 < -dz < 15 else 0.0))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            if not (land and land(pts[i]) and land(pts[j])):
                quad(levels[k + 1][3], [rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j]])
    if top:
        quad(top, rings[0])


# the rim: the cliff's line from the east shore round the tip to the west one, its lip's height by the point
RIM = []        # [(x, y, lip height)] kept for the collision


def rim_line():
    """The rim's points with their outward normals, lip heights and `e` (0 at the two land ends, where the rock dies
    into the shore's own slope; 1 along the sea)."""
    rr = random.Random(11)
    pts = resample([(44, -56)] + OUTLINE[5:] + [(-53, -50)], 4.2, closed=False)
    n = len(pts)
    out = []
    for i, p in enumerate(pts):
        d = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        e = smooth(min(i, n - 1 - i) / 4.0)
        lip = gz(p.x, p.y) + (0.15 + 0.95 * rr.random() ** 1.5 + (0.9 if i % 7 == 3 else 0.0)) * e - 1.8 * (1 - e)
        if math.hypot(p.x - 33.5, p.y + 28.7) < 5.5:       # the sea stairs go down here
            lip = -0.5
        out.append((p, Vector((d.y, -d.x)), lip, e))
    return out


def cape():
    global G
    G = 'cypel'
    rr = random.Random(12)
    line = rim_line()
    RIM[:] = [(p.x, p.y, lip) for p, _, lip, _ in line]
    rings = []
    inner, crown, edge = [], [], []
    for p, nn, lip, e in line:
        a = p - nn * (7.4 + 1.5 * math.sin(p.x * 0.21 + p.y * 0.33) + rr.uniform(-0.7, 0.7))
        inner.append(Vector((a.x, a.y, gz(a.x, a.y) - 1.2)))
        b_ = p - nn * (4.3 + rr.uniform(-0.5, 0.5))         # (over the terrain's own edge, which falls away some 4 studs in)
        crown.append(Vector((b_.x, b_.y, max(lip - rr.uniform(0.1, 0.4), gz(b_.x, b_.y) - 0.1 if e > 0.5 else -9.0))))
        edge.append(Vector((p.x, p.y, lip)))
    rings += [inner, crown, edge]
    for (dz, off, jit, _) in CLIFF:
        ring = []
        for k, (p, nn, lip, e) in enumerate(line):
            step = 0.55 * math.sin(k * 2.3) * (dz > -12)      # buttresses: every few points the whole face steps out
            q = p + nn * (off + step) * (0.45 + 0.55 * e) + Vector((rr.uniform(-jit, jit), rr.uniform(-jit, jit)))
            ring.append(Vector((q.x, q.y, min(lip - 0.5, dz + (rr.uniform(-0.6, 0.6) if dz > -13 else 0.0)))))
        rings.append(ring)
    mats = ['skala3', 'skala3'] + [c[3] for c in CLIFF]
    for k in range(len(rings) - 1):
        for i in range(len(line) - 1):
            m = mats[k]
            if k in (3, 5) and (i * 7 + k) % 5 == 0:
                m = 'skala3' if m != 'skala3' else 'skala'
            quad(m, [rings[k][i + 1], rings[k][i], rings[k + 1][i], rings[k + 1][i + 1]])
    # boulders sitting in the rim, turf tufts between them: no two studs of the edge alike
    for k, (p, nn, lip, e) in enumerate(line):
        if e < 0.6 or math.hypot(p.x - 33.5, p.y + 28.7) < 9 or (k % 3 and k % 7):
            continue
        q = p - nn * rr.uniform(1.2, 4.6)
        s = rr.uniform(1.1, 2.3)
        rock(('skala', 'skala2')[k % 2], (q.x, q.y, gz(q.x, q.y) + 0.1), (s * 1.3, s, s * 0.75), 1200 + k, 10, flat=0.5)
    for k, (p, nn, lip, e) in enumerate(line):
        if e < 0.6 or k % 4 != 1:
            continue
        q = p + nn * 2.6
        blob(('trawa', 'trawa2')[k % 2], (q.x, q.y, -5.0), (1.9, 1.5, 0.7), 1300 + k, 9, (0, 0, k))
    # the rim's two land ends stop behind boulders that stand in the shore's slope
    for k, (x, y, z, s) in enumerate(((44.5, -54.0, -3.6, (5.2, 4.6, 4.8)), (48.5, -54.5, -8.0, (4.6, 4.2, 4.4)), (40.2, -51.6, -1.9, (4.6, 3.8, 3.3)),
                                      (-53.5, -48.5, -2.4, (3.2, 2.8, 2.9)), (-57.5, -46.5, -6.0, (3.6, 3.2, 3.4)))):
        rock(('skala', 'skala2', 'skala3')[k % 3], (x, y, z), s, 1240 + k, 16)
    # the knoll at the tip: a tiered crag under the tower's terrace, its foot in the swelling ground
    kn = [Vector((TX + (TR + 1.4) * math.cos(a), TY + (TR + 1.4) * math.sin(a))) for a in [2 * math.pi * i / 26 for i in range(26)]]
    lv = [(-0.55, -1.6, 0.1, None), (-0.75, 0.2, 0.3, 'skala3'), (-3.0, 1.1, 0.7, 'skala'), (-3.5, 2.3, 0.5, 'skala3'),
          (-7.5, 3.6, 0.9, 'skala2')]
    cliff_mass(kn, lv, TZ, 14, None, 6.0)
    for k in range(13):
        a = -math.pi / 2 + (k + 1.35) * 2 * math.pi / 15.0
        s = rr.uniform(1.6, 2.7)
        x, y = TX + (TR + 3.2) * math.cos(a), TY + (TR + 3.2) * math.sin(a)
        rock(('skala2', 'skala')[k % 2], (x, y, gz(x, y) + 0.4), (s * 1.25, s, s * 0.95), 1250 + k, 11, flat=0.4)
        if k % 2:
            blob('trawa2', (x * 0.96 + TX * 0.04, y * 0.96 + TY * 0.04, TZ - 1.6), (1.8, 1.5, 0.75), 1280 + k, 9, (0, 0, k))


# ---------------------------------------------------------------- paths
def smooth_path(pts, n=5):
    """Catmull-Rom through plan points."""
    v = [Vector(p) for p in pts]
    v = [v[0] * 2 - v[1]] + v + [v[-1] * 2 - v[-2]]
    out = []
    for i in range(1, len(v) - 2):
        a, b_, c, d = v[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b_) + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    out.append(v[-2])
    return out


PATH_MAIN = [(1.4, -47.5), (0.2, -40), (-0.5, -32), (0.6, -24), (3.0, -15)]
PATH_UP = [(4.0, 6.0), (4.0, 9.4)]
PATH_YARD = [(-6.0, -8.5), (-9.4, -11.7), (-14.4, -14.4)]
PATH_SEA = [(1.6, -28.0), (9, -29.5), (17, -28.0), (25, -27.0), (31.3, -28.4)]
PATH_STORE = [(14.8, -3.2), (19.4, -1.4)]


def trodden(pts, w, seed):
    """The trodden earth under a path: a low cambered bed whose ragged edges go down into the ground."""
    rr = random.Random(seed)
    c = resample([tuple(p) for p in smooth_path(pts)], 3.1, closed=False)
    rows = []
    for i, p in enumerate(c):
        d = (c[min(len(c) - 1, i + 1)] - c[max(0, i - 1)]).normalized()
        nn = Vector((-d.y, d.x))
        row = []
        for t, h in ((-1.0, -0.35), (-0.62, 0.1), (0.0, 0.16), (0.62, 0.1), (1.0, -0.35)):
            q = p + nn * (t * w / 2 * (rr.uniform(0.82, 1.2) if abs(t) > 0.9 else 1.0))
            row.append(Vector((q.x, q.y, gz(q.x, q.y) + h + (0.018 * seed if h > 0 else 0.0) - (0.4 if i in (0, len(c) - 1) else 0.0))))
        rows.append(row)
    for a, b_ in zip(rows, rows[1:]):
        for j in range(4):
            quad('sciezka', [a[j + 1], a[j], b_[j], b_[j + 1]])


def slab(m, x, y, sx, sy, rz, top, seed, n=6, thick=0.8):
    """An irregular flagstone, its top `top` over the ground, its foot in it."""
    rr = random.Random(seed)
    z = gz(x, y) + top
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.22, 0.22)) / n
        k = rr.uniform(0.86, 1.08)
        px, py = math.cos(a) * sx * k, math.sin(a) * sy * k
        pts += [(px * 0.96, py * 0.96, 0.0), (px, py, -thick)]
    hull(m, pts, mtx((x, y, z), (0, 0, rz)))


def flagged(pts, seed, w=5.0, step=2.7):
    """Flagstones along a path: a wide one, then two, uneven, a few gone."""
    rr = random.Random(seed)
    c = resample([tuple(p) for p in smooth_path(pts)], step, closed=False)
    for i, p in enumerate(c):
        d = (c[min(len(c) - 1, i + 1)] - c[max(0, i - 1)]).normalized()
        nn, rz = Vector((-d.y, d.x)), math.atan2(d.y, d.x)
        spots = [(-w * 0.25, w * 0.24), (w * 0.25, w * 0.24)] if i % 2 else [(rr.uniform(-0.4, 0.4), w * 0.36)]
        for j, (o, half) in enumerate(spots):
            q = p + nn * (o + rr.uniform(-0.15, 0.15)) + d * rr.uniform(-0.2, 0.2)
            slab(('bruk', 'bruk2', 'kamien')[(i + j * 2) % 3], q.x, q.y, step * 0.5, half, rz, rr.uniform(0.26, 0.42), seed * 100 + i * 3 + j)


BOLLARDS = ((-6.2, -38.0), (7.4, -28.4), (15.0, -32.6))


def paths():
    global G
    G = 'sciezki'
    trodden([(1.4, -49.0)] + PATH_MAIN[1:] + [(3.6, -10.0)], 8.0, 1)
    trodden([(4.0, 3.0), (4.0, 10.5)], 7.4, 2)
    trodden([(-2.5, -6.5)] + PATH_YARD + [(-17.2, -14.4)], 5.4, 3)
    trodden([(-0.4, -27.0)] + PATH_SEA[1:], 5.4, 4)
    trodden([(11.0, -4.2), (20.8, -1.0)], 5.0, 5)
    flagged(PATH_MAIN, 6, 5.6)
    flagged(PATH_YARD, 7, 3.6)
    flagged(PATH_SEA[1:], 8, 3.6)
    flagged([(4.0, 6.6), (4.0, 9.6)], 9, 5.4)
    flagged(PATH_STORE, 10, 3.4)
    # the way in: eight broad steps up the road's cut, rough kerbs either side
    y = -64.0
    n = 9
    for k in range(n):
        y0, y1 = y + k * 16.0 / n, y + (k + 1) * 16.0 / n
        zt = max(gz(ROAD_X, y1) + 0.12, gz(ROAD_X, y0) + 0.22)
        rs = random.Random(1500 + k)
        xs = [-4.4 + rs.uniform(-0.3, 0.3), rs.uniform(-1.6, 1.6), 4.4 + rs.uniform(-0.3, 0.3)]
        for j in range(2):
            q = [(xs[j] + 0.05, y0 + rs.uniform(-0.12, 0.12)), (xs[j + 1] - 0.05, y0 + rs.uniform(-0.12, 0.12)),
                 (xs[j + 1] - 0.05, y1 + 0.5), (xs[j] + 0.05, y1 + 0.5)]
            zz = zt + 0.02 * j + 0.004 * k
            hull(('kamien', 'bruk2', 'bruk')[(k + j) % 3], [(ROAD_X + a, b_, zz - 1.7) for a, b_ in q] + [(ROAD_X + a, b_, zz) for a, b_ in q])
    for s in (-1, 1):
        for k in range(8):
            yy = -63.0 + k * 2.2
            rr = random.Random(1600 + k * 2 + s)
            h = rr.uniform(0.9, 1.7)
            x = ROAD_X + s * (5.6 + rr.uniform(0.0, 0.5))
            rock(('skala3', 'kamien', 'skala')[k % 3], (x, yy, gz(ROAD_X, yy) + 0.3), (1.25, 1.35, h * 0.8), 1620 + k * 2 + s, 18, flat=0.5)
    # the ring plaza: the great lens' rings in worn stone, some long gone under the grass
    px, py = PLAZA
    cyl('sciezka', (px, py, -1.0), 11.6, 1.12, 22, 11.0)
    cyl('kamien2', (px, py, -0.4), 2.1, 0.86, 10, 2.0)
    for ri, (r0, r1, cnt) in enumerate(((2.45, 4.6, 7), (4.95, 7.3, 11), (7.65, 10.3, 15))):
        for k in range(cnt):
            rr = random.Random(1700 + ri * 40 + k)
            if ri == 2 and rr.random() < 0.16:
                continue
            a0, a1 = 2 * math.pi * (k + 0.35 * ri) / cnt, 2 * math.pi * (k + 1 + 0.35 * ri) / cnt
            g0, g1 = 0.09 / r0, 0.09 / r1
            zt = 0.32 + rr.uniform(-0.07, 0.07)
            r1_ = r1 + rr.uniform(-0.25, 0.25) * (ri == 2)
            am = (a0 + a1) / 2
            pts = []
            for r, a in ((r0, a0 + g0), (r0, a1 - g0), (r1_, a0 + g1), (r1_, a1 - g1), (r1_ * 1.0 + 0.0, am)):
                rx = r / math.cos((a1 - a0) / 2 - g1) * 0.985 if a == am else r
                pts += [(px + rx * math.cos(a), py + rx * math.sin(a), z) for z in (-0.5, zt)]
            hull(('bruk', 'kamien2', 'bruk2')[ri] if k % 4 else 'kamien', pts)
    # storm lanterns on low bollards along the path (a stone foot, the lantern on its top)
    for (x, y) in BOLLARDS:
        bollard(x, y)


def bollard(x, y):
    z = gz(x, y)
    cyl('kamien', (x, y, z - 0.8), 0.95, 2.3, 6, 0.7)
    cyl('k_dark', (x, y, z + 1.5), 0.92, 0.35, 6, 0.92)
    lantern((x, y, z + 1.85), 0.95, 200)


# ================================================================ whale-jaw gate at the way in
def whale_gate():
    """Two jaw bones of a great whale leaning together over the way in, set in stone: the coast's own gate."""
    global G
    G = 'brama'
    x0, y0 = ROAD_X, -46.5
    for s in (-1, 1):
        pts = []
        for t in (0.0, 0.18, 0.38, 0.58, 0.77, 0.9, 1.0):
            x = 7.9 - 7.35 * t ** 2.1 + 1.5 * math.sin(t * math.pi) * 0.9
            pts.append(Vector((x0 + s * x, y0 + 0.25 * s * t, -0.8 + 17.8 * t ** 0.92)))
        rad = [1.25, 1.05, 0.95, 0.85, 0.72, 0.58, 0.42]
        secs = []
        for i, p in enumerate(pts):
            d = (pts[min(6, i + 1)] - pts[max(0, i - 1)]).normalized()
            side = Vector((0, 1, 0))
            up = d.cross(side).normalized()
            secs.append([tuple(p + up * (rad[i] * math.cos(a)) + side * (rad[i] * 0.62 * math.sin(a)))
                         for a in [2 * math.pi * (k + 0.5) / 7 for k in range(7)]])
        loft(['kosc', 'kosc', 'kosc_ciemna', 'kosc', 'kosc', 'kosc', 'kosc_ciemna'], secs, caps=('kosc', 'kosc'))
        fx = x0 + s * 8.0
        z = gz(fx, y0)
        for k in range(5):
            a = 2 * math.pi * k / 5 + 0.3
            rock(('kamien', 'skala3', 'k_dark')[k % 3], (fx + 1.5 * math.cos(a), y0 + 1.5 * math.sin(a), z + 0.2), (1.2, 1.0, 0.95), 1800 + k + s * 9, 10, flat=0.6)
        # rope lashings and a cluster of glass net floats at the foot
        for h in (3.1, 3.5, 3.9):
            t = ((h + 0.8) / 17.8) ** (1 / 0.92)
            x = 7.9 - 7.35 * t ** 2.1 + 1.35 * math.sin(t * math.pi)
            cyl('lina', (x0 + s * x, y0 + 0.05 * s, h), 1.16, 0.32, 8, 1.13, rot=(0, -s * 0.0, 0))
        for k, (dx, dy, r, m) in enumerate(((-1.5, -1.9, 0.62, 'szklo'), (-0.4, -2.4, 0.5, 'szklo2'), (0.6, -2.0, 0.68, 'szklo'))):
            ball(m, (fx + s * dx, y0 + dy, gz(fx + s * dx, y0 + dy) + r * 0.8), r)


def ball(m, c, r):
    blob(m, c, (r, r, r), 5, 14)


# ================================================================ tower
TR = 18.5               # the terrace's parapet
DR0, DR1 = 9.6, 8.7     # the drum's foot and top
BAL = 15.0              # the balcony over the terrace
ST_A0, ST_A1 = math.radians(-52), math.radians(192)     # the outer stair: from right of the door round the back to the left
ST_R0, ST_R1 = 8.7, 12.4


def shaft_r(z):
    """The shaft's radius at the height z over the terrace."""
    return 7.0 - 1.7 * (z - BAL) / 45.0


def arc_wedge(m, r0, r1, a0, a1, z0, z1, taper=0.0, c=None):
    """A block of a ring: r0..r1, a0..a1, z0..z1 (its top `taper` smaller outwards)."""
    x, y = c or (TX, TY)
    pts = []
    for a in (a0, a1):
        pts += [(x + r0 * math.cos(a), y + r0 * math.sin(a), z0), (x + r1 * math.cos(a), y + r1 * math.sin(a), z0),
                (x + r0 * math.cos(a), y + r0 * math.sin(a), z1), (x + (r1 - taper) * math.cos(a), y + (r1 - taper) * math.sin(a), z1)]
    hull(m, pts)


def slit(z, a, r, w=1.3, h=3.0):
    """A lit narrow window under a round hood of three stones (no bars)."""
    with local((TX, TY, z), a):
        boxr('okno', r - 1.0, r + 0.1, -w / 2, w / 2, 0, h)
        boxr('k_dark', r - 0.8, r + 0.55, -w / 2 - 0.6, w / 2 + 0.6, -0.5, 0)
        for s in (-1, 1):
            boxr('kamien', r - 0.8, r + 0.36, s * w / 2, s * (w / 2 + 0.5), 0, h)
        hull('k_dark', [(x, y, zz) for x in (r - 0.8, r + 0.5) for (y, zz) in
                        ((-w / 2 - 0.65, h - 0.1), (w / 2 + 0.65, h - 0.1), (-w / 2 - 0.45, h + 0.75), (w / 2 + 0.45, h + 0.75), (0, h + 1.15))])
    light((TX + (r + 1.4) * math.cos(a), TY + (r + 1.4) * math.sin(a), z + h / 2), 60)


# (height over the terrace, angle, half width in studs): what the masonry leaves open
SLITS = [(24.0, -1.95), (33.0, -0.95), (42.0, -2.05), (50.5, -1.15), (29.0, 0.6), (45.0, 2.4)]


def tower():
    global G
    G = 'wieza'
    x0, y0, z0 = TX, TY, TZ
    rr = random.Random(77)
    # the drum: a rough granite keep in eight courses of real blocks round a solid core
    cyl('k_dark', (x0, y0, z0 - 1.0), DR0 - 0.45, BAL + 1.0, 20, DR1 - 0.45)
    cyl('skala2', (x0, y0, z0 - 1.0), DR0 + 1.1, 2.0, 20, DR0 + 0.75)
    n = 15
    ch = (BAL - 1.0) / 7
    for k in range(7):
        z = z0 + 1.0 + k * ch
        r = DR0 + (DR1 - DR0) * (k + 0.5) / 7
        for i in range(n):
            a0 = 2 * math.pi * (i + 0.5 * (k % 2)) / n
            a1 = a0 + 2 * math.pi / n
            am = (a0 + a1) / 2
            door = abs(math.atan2(math.sin(am + math.pi / 2), math.cos(am + math.pi / 2)))
            if door < 0.36 and k < 5:
                continue
            g = 0.012
            m = ('kamien', 'k_dark', 'kamien3', 'kamien', 'kamien3')[rr.randrange(5)]
            arc_wedge(m, r - 1.0, r + rr.uniform(0.0, 0.3), a0 + g, a1 - g, z + 0.05, z + ch - 0.03, 0.08)
    # the door: a round arch of heavy voussoirs, blue-green planks with iron straps, a fanlight like the lamp above
    with local((x0, y0, z0), -math.pi / 2):
        r = DR0 + 0.75
        w, spring = 2.35, 6.2
        for s in (-1, 1):
            for k in range(4):
                e = 0.25 if k % 2 else 0.0
                boxr(('kamien2', 'kamien')[k % 2], r - 2.2, r + 0.1 + e * 0.4, s * w, s * (w + 1.25 + e), k * spring / 4 + 0.02, (k + 1) * spring / 4 - 0.02)
        for k in range(7):
            a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
            key = k == 3
            pts = []
            for a in (a0 + 0.015, a1 - 0.015):
                for q in (w, w + (1.75 if key else 1.3)):
                    pts += [(xx, q * math.cos(a), spring + q * math.sin(a)) for xx in (r - 2.2, r + (0.4 if key else 0.15))]
            hull('kamien2' if k % 2 else 'kamien', pts)
        boxr('drzwi', r - 1.9, r - 1.0, -w, w, 0.0, spring)
        for k in range(5):
            y = -w + 2 * w * (k + 0.5) / 5
            boxr('okiennice', r - 1.2, r - 0.82 - 0.03 * (k % 2), y - w / 5 + 0.05, y + w / 5 - 0.05, 0.45, spring - 0.15)
        for z in (1.4, 4.6):
            boxr('metal', r - 0.9, r - 0.72, -w + 0.1, w * 0.55, z, z + 0.35)
        cyl('braz', (r - 0.62, w * 0.62, 3.1), 0.3, 0.3, 8)
        hull('okno', [(xx, 0.97 * w * math.cos(a), spring + 0.97 * w * math.sin(a)) for xx in (r - 1.6, r - 1.05) for a in [math.pi * k / 8 for k in range(9)]])
        hull('metal', [(xx, 0.42 * w * math.cos(a), spring + 0.42 * w * math.sin(a)) for xx in (r - 1.3, r - 0.95) for a in [math.pi * k / 6 for k in range(7)]])
        boxr('belki', r - 1.5, r - 0.75, -w, w, spring - 0.2, spring + 0.15)
        boxr('kamien2', r - 1.6, r + 1.7, -w - 0.7, w + 0.7, -0.4, 0.42)
        for s in (-1, 1):       # the door's two lanterns on stone brackets
            hull('kamien2', [(r - 3.1, s * (w + 2.3) + d, z) for d in (-0.6, 0.6) for z in (3.4, 4.9)] + [(r + 1.05, s * (w + 2.3) + d, z) for d in (-0.6, 0.6) for z in (4.5, 4.9)])
            lantern((r + 0.42, s * (w + 2.3), 4.9), 1.0, 260)
    light((x0, y0 - DR0 - 2.0, z0 + 8.0), 200)
    # the outer stair: stone steps let into the drum, solid at their start, on brackets higher up
    ns = 30
    for k in range(ns):
        a0 = ST_A0 + (ST_A1 - ST_A0) * k / ns
        a1 = ST_A0 + (ST_A1 - ST_A0) * (k + 1) / ns
        zt = z0 + BAL * (k + 1) / ns
        under = z0 - 0.3 if k < 9 else zt - 1.15
        arc_wedge('kamien2' if k % 2 else 'bruk2', ST_R0 - 0.6, ST_R1, a0, a1 + 0.025, under, zt)
        if k >= 9 and k % 3 == 0:
            am = (a0 + a1) / 2
            with local((x0, y0, zt), am):
                hull('k_dark', [(ST_R0 - 0.7, y, z) for y in (-0.5, 0.5) for z in (-4.2, -1.1)] + [(ST_R1 - 0.7, y, z) for y in (-0.5, 0.5) for z in (-1.7, -1.1)])
        if k % 3 == 1 and k > 1:        # low outer rail: stone posts and a chain of rope
            am = (a0 + a1) / 2
            p = (x0 + (ST_R1 - 0.35) * math.cos(am), y0 + (ST_R1 - 0.35) * math.sin(am), zt)
            box('metal', (p[0], p[1], p[2] + 1.4), (0.26, 0.26, 2.9), (0, 0, am))
            if k > 4:
                beam('metal', RAIL[0], (p[0], p[1], p[2] + 2.75), 0.2)
            RAIL[0] = (p[0], p[1], p[2] + 2.75)
    # the balcony round the drum's top (open over the stair's last flight), its parapet of low merlon-less stones
    b0, b1 = ST_A1, ST_A0 + 2 * math.pi + math.radians(118)
    nb = 18
    for k in range(nb):
        a0, a1 = b0 + (b1 - b0) * k / nb, b0 + (b1 - b0) * (k + 1) / nb
        arc_wedge('bruk' if k % 2 else 'bruk2', DR1 - 1.4, ST_R1, a0, a1, z0 + BAL - 1.0, z0 + BAL + 0.02 * (k % 2))
        am = (a0 + a1) / 2
        with local((x0, y0, z0 + BAL), am):
            hull('kamien2', [(DR1 - 0.9, y, z) for y in (-0.55, 0.55) for z in (-3.6, -0.95)]
                 + [(ST_R1 - 0.35, y, z) for y in (-0.55, 0.55) for z in (-1.75, -0.95)])
        if k:
            arc_wedge('kamien' if k % 3 else 'k_dark', ST_R1 - 1.0, ST_R1 + 0.12, a0 + 0.004, a1 - 0.004, z0 + BAL - 0.3, z0 + BAL + 2.3 + 0.2 * (k % 2))
    # the drum's top inside the balcony
    cyl('bruk', (x0, y0, z0 + BAL - 0.9), DR1 - 0.35, 0.86, 20, DR1 - 0.35)
    # the shaft: warm limestone in three stages, dark string courses, quoins up every second corner
    stages = [(BAL - 0.5, 27.0, 'wapien'), (27.0, 38.0, 'bazalt_l'), (38.0, 60.0, 'wapien')]
    for za, zb, m in stages:
        cyl(m, (x0, y0, z0 + za), shaft_r(za), zb - za, 12, shaft_r(zb), a0=0.0)
    cyl('k_dark', (x0, y0, z0 + BAL - 0.6), 7.9, 1.8, 12, 7.5, a0=0.0)
    for z in (27.0, 38.0):
        cyl('kamien2', (x0, y0, z0 + z - 0.7), shaft_r(z) + 0.55, 1.4, 12, shaft_r(z) + 0.4, a0=0.0)
    for i in range(12):
        a = 2 * math.pi * i / 12
        z = BAL + 1.4
        k = 0
        while z < 57.6:
            if any(-0.6 < z - q < 1.2 or -3.1 < z - q <= -0.6 for q in (26.6, 37.6)):
                z += 0.5
                continue
            if i % 2 == 0:
                r = shaft_r(z + 0.8)
                hw = 0.17 if (k + i // 2) % 2 else 0.11
                band_m = 'kamien2' if 27.0 < z < 38.0 else ('kamien', 'kamien2')[(k + i) % 2]
                pts = []
                for t in (-hw, 0.0, hw):
                    ra = (r * math.cos(math.pi / 12) / math.cos(math.pi / 12 - abs(t))) + 0.2
                    for zz in (0.06, 2.42):
                        pts.append((x0 + ra * math.cos(a + t), y0 + ra * math.sin(a + t), z0 + z + zz))
                        pts.append((x0 + (ra - 0.8) * math.cos(a + t), y0 + (ra - 0.8) * math.sin(a + t), z0 + z + zz))
                hull(band_m, pts)
            z += 2.5
            k += 1
    for zw, a in SLITS:
        slit(z0 + zw, a, shaft_r(zw) * math.cos(math.pi / 12) + 0.12)
    # the balcony's door, over the great one
    with local((x0, y0, z0 + BAL), -math.pi / 2):
        r = 7.35
        boxr('okiennice', r - 1.0, r + 0.02, -1.5, 1.5, 0.0, 5.6)
        for s in (-1, 1):
            boxr('kamien2', r - 1.0, r + 0.42, s * 1.5, s * 2.3, 0.0, 5.6)
        hull('kamien2', [(x, y, z) for x in (r - 1.0, r + 0.5) for (y, z) in ((-2.45, 5.6), (2.45, 5.6), (-1.9, 6.7), (1.9, 6.7), (0, 7.2))])
        boxr('metal', r - 0.1, r + 0.12, -1.3, 0.8, 1.2, 1.5)
        boxr('metal', r - 0.1, r + 0.12, -1.3, 0.8, 4.0, 4.3)
    crown(x0, y0, z0 + 60.0)


RAIL = [None]


def crown(x0, y0, zg):
    """The gallery on its corbels, the open lamp room with the great ribbed lens, the copper dome."""
    cyl('kamien2', (x0, y0, zg - 4.6), shaft_r(56) + 0.35, 1.0, 12, shaft_r(56) + 0.5, a0=0.0)
    for i in range(16):
        a = 2 * math.pi * i / 16
        with local((x0, y0, zg), a):
            hull('k_dark', [(4.8, y, z) for y in (-0.55, 0.55) for z in (-4.0, 0)] + [(8.6, y, z) for y in (-0.55, 0.55) for z in (-1.0, 0)]
                 + [(6.6, y, -2.9) for y in (-0.55, 0.55)])
    cyl('kamien2', (x0, y0, zg), 9.3, 1.1, 20, 9.5)
    n = 20
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        box('metal', (x0 + 9.0 * math.cos(a), y0 + 9.0 * math.sin(a), zg + 2.5), (0.24, 0.24, 3.0), (0, 0, a))
    for z in (2.5, 3.9):
        band('metal', (x0, y0, zg + z), 9.12, 0.3, n)
        band('metal', (x0, y0, zg + z), 8.88, 0.3, n)
    # the lamp room's stone drum
    zl = zg + 1.1
    cyl('wapien', (x0, y0, zl), 6.4, 2.2, 12, 6.2, a0=0.0)
    cyl('k_dark', (x0, y0, zl + 2.2), 6.6, 0.5, 12, 6.6, a0=0.0)
    g0, g1 = zl + 2.7, zl + 11.0
    # the lens: a beehive of glass rings, brass between them
    prof = [(0.0, 2.6), (0.14, 3.5), (0.3, 4.1), (0.5, 4.4), (0.7, 4.1), (0.86, 3.5), (1.0, 2.6)]
    H = g1 - g0 - 0.6
    for (t0, r0), (t1, r1) in zip(prof, prof[1:]):
        cyl('latarnia', (x0, y0, g0 + 0.3 + H * t0 + 0.1), r0, H * (t1 - t0) - 0.2, 12, r1)
        cyl('braz', (x0, y0, g0 + 0.3 + H * t1 - 0.12), r1 + 0.22, 0.26, 12, r1 + 0.22)
    cyl('braz', (x0, y0, g0), 3.4, 0.3, 12, 3.0)
    for i in range(12):     # the lamp room's posts: verticals only
        a = 2 * math.pi * i / 12
        box('metal', (x0 + 5.75 * math.cos(a), y0 + 5.75 * math.sin(a), (g0 + g1) / 2), (0.42, 0.42, g1 - g0), (0, 0, a))
    # the dome: copper in four curved tiers with ribs, the vent and the fish that shows the wind
    zd = g1
    cyl('miedz2', (x0, y0, zd), 7.3, 0.7, 12, 7.5, a0=0.0)
    dome = [(0.7, 7.1), (2.6, 6.3), (4.6, 4.7), (6.2, 2.6), (7.0, 1.1)]
    for (h0, r0), (h1, r1) in zip(dome, dome[1:]):
        cyl('miedz', (x0, y0, zd + h0), r0, h1 - h0, 12, r1, a0=0.0)
        for i in range(0, 12, 2):
            a = 2 * math.pi * i / 12
            beam('miedz2', (x0 + r0 * math.cos(a), y0 + r0 * math.sin(a), zd + h0), (x0 + r1 * math.cos(a), y0 + r1 * math.sin(a), zd + h1), 0.34, 0.4)
    cyl('miedz2', (x0, y0, zd + 6.9), 1.25, 0.5, 8, 1.25)
    cyl('braz', (x0, y0, zd + 7.4), 0.95, 1.0, 8, 1.15)
    cyl('braz', (x0, y0, zd + 8.4), 1.15, 0.9, 8, 0.3)
    cyl('metal', (x0, y0, zd + 9.2), 0.2, 2.2, 6)
    prism('braz', [(-1.7, 0.75), (-0.6, 0.0), (0.9, -0.3), (2.3, 0.2), (3.0, 0.9), (2.3, 1.55), (0.9, 2.0), (-0.6, 1.7), (-1.7, 1.05), (-3.0, 2.1), (-2.6, 0.9), (-3.0, -0.3)],
          0.35, mtx((x0, y0, zd + 11.0), (0, 0, 0.5)))
    LIGHTS.append(((x0, y0, (g0 + g1) / 2 + 0.0), 9000, (1.0, 0.72, 0.4)))
    for a in (0.6, 2.7, 4.8):
        LIGHTS.append(((x0 + 7.0 * math.cos(a), y0 + 7.0 * math.sin(a), zg + 3.0), 900, (1.0, 0.7, 0.4)))


# ================================================================ knoll terrace, stairs, parapet
STAIR_Y = (7.4, TY - TR + 1.2)


def terrace():
    global G
    G = 'taras'
    x0, y0, z0 = TX, TY, TZ
    cyl('fuga', (x0, y0, z0 - 1.2), TR + 0.2, 1.2, 28, TR)
    # flags in rings between the drum and the parapet
    for ri, (r0, r1, cnt) in enumerate(((10.6, 13.0, 18), (13.15, 15.4, 23), (15.55, 17.7, 27))):
        for k in range(cnt):
            rr = random.Random(2100 + ri * 50 + k)
            a0, a1 = 2 * math.pi * (k + 0.4 * ri) / cnt, 2 * math.pi * (k + 1 + 0.4 * ri) / cnt
            if ri == 0 and ST_A0 < math.atan2(math.sin((a0 + a1) / 2), math.cos((a0 + a1) / 2)) < 0.6:
                continue        # under the stair's solid start
            arc_wedge(('bruk', 'bruk2', 'kamien', 'bruk')[rr.randrange(4)], r0, r1, a0 + 0.07 / r0, a1 - 0.07 / r0, z0 - 0.2, z0 + 0.1 + rr.uniform(0.0, 0.07))
    # the parapet: heavy stones of uneven height, open at the stairs
    n = 34
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        if abs(math.atan2(math.sin(am + math.pi / 2), math.cos(am + math.pi / 2))) < 0.26:
            continue
        rr = random.Random(2300 + i)
        arc_wedge(('kamien', 'k_dark', 'kamien3')[rr.randrange(3)], TR - 0.7, TR + 0.75, a0 + 0.004, a1 - 0.004, z0 - 1.6, z0 + 2.0 + rr.uniform(-0.15, 0.25), 0.15)
        if i % 2 == 0:
            arc_wedge('kamien2', TR - 0.85, TR + 0.85, a0 + 0.012, a1 - 0.012, z0 + 1.8, z0 + 2.6, 0.1)
    # the great stairs from the path
    ys, ye = STAIR_Y
    nst = 10
    zb = gz(TX, ys) + 0.05
    for k in range(nst):
        y, y2 = ys + (ye - ys) * k / nst, ys + (ye - ys) * (k + 1) / nst
        zt = zb + (z0 + 0.12 - zb) * (k + 1) / nst
        j = 0.35 if k % 2 else -0.5
        for a, b_, m in ((-4.0, j, 0), (j, 4.0, 1)):
            boxr(('kamien2', 'bruk2', 'kamien')[(k + m) % 3], x0 + a + 0.02, x0 + b_ - 0.02, y - 0.12 - 0.03 * m, y2 + 0.5, zb - 1.6, zt - 0.02 * m)
    for s in (-1, 1):       # stepped cheek walls, their caps, a lantern at the head and at the foot
        for k in range(3):
            y, y2 = ys - 0.7 + (ye - ys + 0.9) * k / 3, ys - 0.7 + (ye - ys + 0.9) * (k + 1) / 3
            zt = zb + (z0 - zb) * (k + 1) / 3 + 1.1
            boxr(('kamien', 'kamien3', 'kamien')[k], x0 + s * 4.0, x0 + s * 5.5, y, y2, zb - 1.8, zt)
            boxr('k_dark', x0 + s * 3.85, x0 + s * 5.65, y - 0.15, y2 + 0.05, zt, zt + 0.42)
        lantern((x0 + s * 4.75, ys + 0.5, zb + (z0 - zb) / 3 + 1.52), 1.05, 240)
        lantern((x0 + s * 4.75, ye - 0.9, z0 + 1.52), 1.05, 240)
    # the signal bell in its low stone arch at the parapet, facing the way in
    with local((x0 + 11.6, y0 - 11.6, z0), 0.0):
        bell_arch()
    # the keeper's spyglass and bench on the seaward side, the fog horn at the west
    with local((x0 - 13.4, y0 - 8.2, z0 + 0.1), 0.98):
        boxr('deski', -2.4, 2.4, -0.6, 0.6, 1.35, 1.7)
        for s in (-1, 1):
            boxr('kamien3', s * 1.7 - 0.35, s * 1.7 + 0.35, -0.55, 0.55, -0.2, 1.35)
    with local((x0 - 15.0, y0 + 4.5, z0 + 0.1), 2.7):
        boxr('belki', -1.6, 1.2, -0.9, 0.9, 0.0, 0.7)
        hull('belki', [(x, y, z) for x in (-0.9, 0.5) for y in (-0.55, 0.55) for z in (0.7, 1.9)])
        limb('braz', (-1.4, 0, 2.2), (1.2, 0, 2.7), 0.3, 0.5, 8)
        limb('braz', (1.2, 0, 2.7), (3.0, 0, 3.1), 0.5, 1.5, 8)
        limb('czern', (2.97, 0, 3.1), (3.06, 0, 3.12), 1.3, 1.3, 8)
    coil((x0 + 15.6, y0 - 3.4, z0 + 0.1), 0.95)


def bell_arch():
    """A squat arch of rough stone, the bell in its opening close under the crown, a slate cap."""
    w, spring = 2.1, 4.6
    boxr('k_dark', -4.4, 4.4, -1.6, 1.6, -0.3, 0.7)
    for s in (-1, 1):
        for k in range(3):
            e = 0.12 * (k % 2)
            boxr(('kamien', 'kamien3', 'kamien2')[k], s * w, s * (w + 1.7 + e), -1.15 - e, 1.15 + e, 0.7 + k * 1.3, 0.7 + (k + 1) * 1.3 - 0.03)
    for k in range(7):
        a0, a1 = math.pi * k / 7 + 0.015, math.pi * (k + 1) / 7 - 0.015
        pts = [(q * math.cos(a), y, spring + q * math.sin(a)) for a in (a0, a1) for q in (w, w + 1.6) for y in (-1.15, 1.15)]
        hull('kamien2' if k % 2 else 'kamien', pts)
    for s in (-1, 1):
        hull('lupek', [(s * 4.6, y, z) for y in (-1.8, 1.8) for z in (6.5, 7.0)] + [(0, y, z) for y in (-1.8, 1.8) for z in (8.45, 9.0)])
    boxr('belki', -4.0, 4.0, -0.28, 0.28, 5.55, 6.1)
    cyl('braz', (0, 0, 2.55), 1.45, 0.4, 12, 1.32)
    cyl('braz', (0, 0, 2.95), 1.26, 1.7, 12, 0.8)
    cyl('braz', (0, 0, 4.65), 0.8, 0.95, 12, 0.3)
    cyl('metal', (0, 0, 1.95), 0.3, 0.8, 6)
    beam('lina', (0, -0.1, 2.0), (0.35, -0.9, 0.9), 0.14)


# ================================================================ keeper's cottage and yard
CX, CY, CRZ = -25.0, -3.0, 0.08


def slates(p0, u, v, L, H, rows, cols, seed):
    """A slope of real slates: from the eaves' corner p0 along u (length L) and up the slope v (length H)."""
    rr = random.Random(seed)
    p0, u, v = Vector(p0), Vector(u).normalized(), Vector(v).normalized()
    nn = u.cross(v)
    if nn.z < 0:
        nn = -nn
    for r in range(rows):
        t0, t1 = H * r / rows, H * (r + 1) / rows
        x = -0.12
        k = 0
        ws = [rr.uniform(0.75, 1.25) for _ in range(cols)]
        s = (L + 0.24) / sum(ws)
        for w in ws:
            drop = rr.uniform(0.0, 0.34)
            m = 'lupek_l' if rr.random() < 0.3 else ('lupek2' if rr.random() < 0.28 else 'lupek')
            lift = 0.02 + 0.03 * (k % 2)
            a, b_ = x + 0.03, x + w * s - 0.03
            pts = []
            for uu in (a, b_):
                pts += [p0 + u * uu + v * (t0 - drop) + nn * (0.36 + lift), p0 + u * uu + v * (t0 - drop) - nn * 0.05,
                        p0 + u * uu + v * min(H, t1 + 0.1) + nn * (0.1 + lift), p0 + u * uu + v * min(H, t1 + 0.1) - nn * 0.05]
            # (its underside and head lie on the boards: only the top, the butt and the two edges)
            ta, ba, ha, ua, tb, bb, hb, ub = pts
            face(m, (ta, tb, hb, ha), nn)
            face(m, (ta, tb, bb, ba), -v)
            face(m, (ta, ba, ua, ha), -u)
            face(m, (tb, bb, ub, hb), u)
            x += w * s
            k += 1


def roof(W, D, ez, rise, ov=1.2, seed=1):
    """Gabled slate roof, ridge along local X (gables at +-X), eaves at +-Y."""
    hw, hd = W / 2 + ov * 0.8, D / 2 + ov
    slope = rise / (D / 2)
    ze, zr = ez - ov * slope, ez + rise
    H = math.hypot(hd, zr - ze)
    for s in (-1, 1):
        hull('belki', [(x, s * hd, ze + a) for x in (-hw, hw) for a in (0.0, 0.3)] + [(x, 0, zr + a) for x in (-hw, hw) for a in (0.0, 0.3)])
        slates((-hw, s * hd, ze + 0.34), (1, 0, 0), (0, -s * hd, zr - ze), 2 * hw, H, 6, 9, seed * 10 + s)
        for x in (-hw - 0.1, hw + 0.1):
            beam('belki', (x, s * hd, ze + 0.1), (x, 0, zr + 0.4), 0.34, 0.7)
    for k in range(7):
        x0, x1 = -hw + 2 * hw * k / 7, -hw + 2 * hw * (k + 1) / 7
        hull('lupek_l' if k % 2 else 'lupek2', [(x, y, z) for x in (x0 + 0.03, x1 - 0.03) for (y, z) in ((-0.65, zr + 0.35), (0.65, zr + 0.35), (0, zr + 1.05 + 0.05 * (k % 2)))])


def window(c, rz, w=2.0, h=2.4, shutters=True):
    """Plain lit window (no bars): frame, sill, open shutters. Built on the wall plane x = 0 facing +X."""
    with local(c, rz):
        boxr('okno', -0.2, 0.08, -w / 2, w / 2, 0, h)
        boxr('belki', -0.1, 0.32, -w / 2 - 0.4, w / 2 + 0.4, h, h + 0.42)
        boxr('kamien2', -0.1, 0.5, -w / 2 - 0.5, w / 2 + 0.5, -0.4, 0.0)
        for s in (-1, 1):
            boxr('belki', -0.1, 0.24, s * (w / 2), s * (w / 2 + 0.3), 0, h)
            if shutters:
                boxr('okiennice', 0.0, 0.2, s * (w / 2 + 0.35), s * (w / 2 + 0.35 + w * 0.42), 0.05, h - 0.05)
                boxr('belki', 0.16, 0.27, s * (w / 2 + 0.4), s * (w / 2 + 0.3 + w * 0.42), h * 0.72, h * 0.72 + 0.22)
        light((0.9, 0, h / 2), 70)


def porthole(c, rz, r=0.85):
    with local(c, rz):
        for k in range(8):
            a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
            hull('braz', [(x, q * math.cos(a), q * math.sin(a)) for x in (-0.1, 0.24) for a in (a0, a1) for q in (r, r + 0.32)])
        hull('okno', [(x, r * 1.02 * math.cos(a), r * 1.02 * math.sin(a)) for x in (-0.1, 0.1) for a in [2 * math.pi * k / 8 for k in range(8)]])


def coat(c, rz, m='oliwka'):
    """An oilskin on its peg with the sou'wester over it (wall plane x = 0 facing +X)."""
    with local(c, rz):
        boxr('belki', 0.0, 0.18, -0.75, 0.75, 0.5, 0.85)
        hull(m, [(x, y, z) for x, k in ((0.02, 1.0), (0.42, 0.72)) for y, z in ((-0.5 * k, 0.35), (0.5 * k, 0.35), (-0.95 * k, -2.9), (0.95 * k, -2.9))])
        for s in (-1, 1):
            limb(m, (0.22, s * 0.45, 0.15), (0.26, s * 1.0, -1.7), 0.26, 0.22, 5)
        hull(m, [(x, 0.62 * math.cos(a) * k, 0.55 + z) for x in (0.06, 0.5) for a in [2 * math.pi * i / 7 for i in range(7)] for z, k in ((0.0, 1.0), (0.5, 0.55))])


def cottage():
    global G
    G = 'chata'
    W, D, H = 17.0, 10.5, 7.2
    with local((CX, CY, 0.0), CRZ):
        boxr('k_dark', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -0.8, 1.0)
        boxr('tynk', -W / 2, W / 2, -D / 2, D / 2, 0.8, H)
        for x in (-W / 2 + 0.3, W / 2 - 0.3):
            prism('tynk', [(-D / 2, H - 0.05), (0, H + 5.5), (D / 2, H - 0.05)], 0.6, mtx((x, 0, 0), (0, 0, math.pi / 2)))
        rr = random.Random(51)
        for sx in (-1, 1):          # quoins
            for sy in (-1, 1):
                for k in range(5):
                    z = 1.0 + k * 1.24
                    a = 1.5 if k % 2 else 0.85
                    b_ = 0.85 if k % 2 else 1.5
                    boxr(('kamien', 'kamien2')[k % 2], sx * (W / 2 - a), sx * (W / 2 + 0.16), sy * (D / 2 - b_), sy * (D / 2 + 0.16), z + 0.02, z + 1.2)
        for k in range(11):         # rubble showing where the limewash has come away
            x = rr.uniform(-W / 2 + 2.0, W / 2 - 2.0)
            z = rr.uniform(1.3, 2.3) if k % 3 else rr.uniform(5.6, 6.3)
            if -3.2 < x < 2.4 or 3.6 < abs(x) < 7.6 and z > 1.9:
                continue
            for sy in (-1, 1):
                rock('kamien', (x + 0.4 * sy, sy * D / 2, z), (rr.uniform(0.5, 0.9), 0.17, rr.uniform(0.3, 0.45)), 5100 + k * 2 + sy, 8)
        roof(W, D, H, 5.8, 1.3, seed=3)
        # chimney at the east gable: rough stone, a pot
        for k in range(4):
            e = 0.1 * (k % 2)
            boxr(('kamien', 'kamien3')[k % 2], W / 2 - 4.4 - e, W / 2 - 1.8 + e, 0.4 - e, 2.8 + e, H + 2.0 + k * 2.0, H + 4.0 + k * 2.0 - 0.02)
        boxr('k_dark', W / 2 - 4.7, W / 2 - 1.5, 0.1, 3.1, H + 9.95, H + 10.5)
        cyl('dachowka', (W / 2 - 3.1, 1.6, H + 10.5), 0.75, 1.5, 8, 0.6)
        # front (-Y): the door under its slate hood, a lamp, two windows, the oilskins
        boxr('drzwi', -2.0, 1.2, -D / 2 - 0.1, -D / 2 + 0.1, 0.9, 6.0)
        for k in range(4):
            boxr('okiennice', -1.95 + k * 0.79, -1.95 + k * 0.79 + 0.73, -D / 2 - 0.24 - 0.03 * (k % 2), -D / 2, 1.0, 5.9)
        for s, x in ((-1, -2.0), (1, 1.2)):
            for k in range(4):
                boxr(('kamien2', 'kamien')[k % 2], x, x + s * (0.75 + 0.2 * (k % 2)), -D / 2 - 0.34, -D / 2 + 0.1, 0.9 + k * 1.3, 0.9 + (k + 1) * 1.3 - 0.03)
        boxr('kamien2', -3.0, 2.2, -D / 2 - 0.42, -D / 2 + 0.1, 6.0, 6.9)
        cyl('braz', (0.75, -D / 2 - 0.42, 3.2), 0.2, 0.25, 6)
        boxr('k_dark', -2.8, 2.0, -D / 2 - 1.7, -D / 2, -0.4, 0.8)
        boxr('bruk2', -2.3, 1.5, -D / 2 - 2.8, -D / 2 - 1.6, -0.4, 0.42)
        lantern((2.9, -D / 2 - 0.95, 1.6), 0.9, 220)
        boxr('kamien3', 2.3, 3.5, -D / 2 - 1.5, -D / 2 - 0.3, -0.4, 1.6)
        window((-5.7, -D / 2, 2.6), -math.pi / 2)
        window((6.2, -D / 2, 2.6), -math.pi / 2, 1.9)
        coat((-7.9, -D / 2 - 0.16, 4.9), -math.pi / 2)
        # the bench under the window
        boxr('deski', -7.4, -4.0, -D / 2 - 1.5, -D / 2 - 0.6, 1.25, 1.55)
        for x in (-6.9, -4.5):
            boxr('belki', x - 0.2, x + 0.2, -D / 2 - 1.4, -D / 2 - 0.7, -0.3, 1.25)
        # back (+Y, towards the tower), gables
        window((-4.0, D / 2, 2.6), math.pi / 2)
        window((4.2, D / 2, 2.6), math.pi / 2)
        boxr('drzwi', -0.9, 1.1, D / 2 - 0.1, D / 2 + 0.2, 0.9, 5.4)
        boxr('kamien2', -1.4, 1.6, D / 2 - 0.1, D / 2 + 0.34, 5.4, 6.1)
        porthole((W / 2 + 0.0, 0.0, H + 1.7), 0.0)
        porthole((-W / 2 - 0.0, 0.0, H + 1.7), math.pi)
        # the woodshed on the west gable
        x1 = -W / 2 - 5.0
        for yy in (-D / 2 + 0.4, D / 2 - 0.4):
            boxr('belki', x1 - 0.3, x1 + 0.3, yy - 0.3, yy + 0.3, -0.5, 4.3)
        boxr('belki', x1 - 0.35, x1 + 0.35, -D / 2, D / 2, 4.1, 4.6)
        hull('belki', [(-W / 2 + 0.1, y, z) for y in (-D / 2 - 0.6, D / 2 + 0.6) for z in (6.0, 6.25)] + [(x1 - 0.9, y, z) for y in (-D / 2 - 0.6, D / 2 + 0.6) for z in (4.35, 4.6)])
        slates((x1 - 1.0, D / 2 + 0.7, 4.68), (0, -1, 0), (-W / 2 - x1 + 1.0, 0, 1.62), D + 1.4, math.hypot(-W / 2 - x1 + 1.0, 1.62), 3, 8, 77)
        woodpile((-W / 2 - 2.5, 0.0, 0.0), D - 1.6, 3, 0.0)
        workshop(W / 2)


def lens(c, s=1.0):
    """A spare ribbed lens on its brass ring: the lamp room's beehive in small."""
    x, y, z = c
    prof = [(0.0, 0.75), (0.5, 1.15), (1.15, 1.35), (1.8, 1.15), (2.3, 0.75)]
    cyl('braz', (x, y, z), 1.05 * s, 0.22 * s, 10)
    for (h0, r0), (h1, r1) in zip(prof, prof[1:]):
        cyl('szklo', (x, y, z + (0.22 + h0 + 0.04) * s), r0 * s, (h1 - h0 - 0.08) * s, 10, r1 * s)
        cyl('braz', (x, y, z + (0.22 + h1 - 0.06) * s), (r1 + 0.1) * s, 0.12 * s, 10)


def workshop(x0):
    """The lamp workshop: a slate lean-to on the east gable, open to the path: the bench with lamps to trim, the
    spare lens, the oil cans."""
    y0, y1, x1 = -4.6, 4.2, x0 + 4.9
    for y in (y0, y1):
        boxr('belki', x1 - 0.3, x1 + 0.3, y - 0.3, y + 0.3, -0.5, 5.2)
        beam('belki', (x1, y, 3.8), (x1 - 1.5, y, 5.4), 0.28)
    boxr('belki', x1 - 0.32, x1 + 0.32, y0 - 0.6, y1 + 0.6, 5.15, 5.65)
    hull('belki', [(x0 - 0.05, y, z) for y in (y0 - 0.7, y1 + 0.7) for z in (6.75, 7.0)] + [(x1 + 0.9, y, z) for y in (y0 - 0.7, y1 + 0.7) for z in (5.45, 5.7)])
    slates((x1 + 1.0, y0 - 0.8, 5.76), (0, 1, 0), (x0 - x1 - 1.0, 0, 1.3), y1 - y0 + 1.6, math.hypot(x1 + 1.0 - x0, 1.3), 3, 7, 78)
    boxr('bruk', x0 + 0.3, x1 + 0.7, y0 - 0.5, y1 + 0.5, -0.5, 0.24)
    # the bench along the gable
    boxr('deski', x0 + 0.35, x0 + 2.5, y0 + 0.5, y1 - 0.6, 2.3, 2.62)
    for y in (y0 + 0.9, y1 - 1.0):
        boxr('belki', x0 + 0.6, x0 + 2.2, y - 0.2, y + 0.2, 0.2, 2.3)
    lens((x0 + 1.5, y1 - 2.0, 2.62), 1.0)
    lantern((x0 + 1.45, y0 + 1.4, 2.62), 0.85, 200)
    lantern((x0 + 1.5, y0 + 3.2, 2.62), 0.65, 60)
    for k, (dx, dy) in enumerate(((3.3, 3.3), (4.0, 2.2))):       # oil cans on the floor
        cyl('braz', (x0 + dx, y0 + dy + 4.0, 0.24), 0.55, 1.1, 8, 0.5)
        cyl('braz', (x0 + dx, y0 + dy + 4.0, 1.34), 0.5, 0.45, 8, 0.12)
        limb('braz', (x0 + dx + 0.35, y0 + dy + 4.0, 0.8), (x0 + dx + 1.0, y0 + dy + 4.0, 1.75), 0.14, 0.07, 5)
    boxr('stare', x0 + 0.02, x0 + 0.2, y0 + 0.6, y1 - 4.4, 3.8, 5.2)
    for k in range(3):
        boxr('metal', x0 + 0.18, x0 + 0.34, y0 + 1.1 + k * 0.95, y0 + 1.3 + k * 0.95, 3.95 + 0.1 * k, 5.0)


def woodpile(c, L, rows, rz):
    """Logs lying along local X, stacked in rows; sawn ends face -X (out of the shed)."""
    with local(c, rz):
        n = int(L / 1.25)
        boxr('belki', -1.6, 1.6, -L / 2, L / 2, -0.3, 0.2)
        for r in range(rows):
            for i in range(n - r):
                y = -L / 2 + 0.65 + r * 0.62 + i * 1.25
                z = 0.2 + 0.58 + r * 1.02
                cyl('kora', (-1.4, y, z), 0.61, 2.9, 6, rot=(0, math.pi / 2, 0))
                face('sloj', [(-1.43, y + 0.5 * math.cos(a), z + 0.5 * math.sin(a)) for a in [math.pi * q / 3 for q in range(6)]], (-1, 0, 0))


def barrel(c, s=1.0, m='drewno'):
    x, y, z = c
    pts = []
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        for (r, zz) in ((0.78, 0.0), (0.95, 0.9), (0.78, 1.8)):
            pts.append((x + r * s * math.cos(a), y + r * s * math.sin(a), z + zz * s))
    hull(m, pts)
    for zz, r in ((0.2, 0.9), (1.42, 0.9)):
        band('metal', (x, y, z + zz * s), r * s, 0.17 * s, 8)


def cask(c, rz, s=1.0, tap=True):
    """An oil cask lying on its cradle, head to local +X with a brass tap."""
    with local(c, rz, s):
        pts = [(x, r * math.cos(a), 1.15 + r * math.sin(a)) for x, r in ((-1.25, 0.78), (0.0, 1.0), (1.25, 0.78)) for a in [2 * math.pi * (k + 0.5) / 8 for k in range(8)]]
        hull('drewno', pts)
        for x in (-0.85, 0.72):
            cyl('metal', (x, 0, 1.15), 0.98, 0.16, 8, rot=(0, math.pi / 2, 0))
        for x in (-0.8, 0.8):
            hull('belki', [(x + d, y, z) for d in (-0.16, 0.16) for (y, z) in ((-1.0, 0.0), (1.0, 0.0), (-0.95, 0.55), (0.95, 0.55), (0, 0.2))])
        if tap:
            cyl('braz', (1.2, 0, 0.72), 0.13, 0.5, 6, rot=(0, math.pi / 2, 0))
            boxr('braz', 1.5, 1.64, -0.08, 0.08, 0.7, 1.05)


def crate(c, s=1.0, rz=0.0):
    with local(c, rz, s):
        boxr('deski', -0.9, 0.9, -0.9, 0.9, 0.2, 1.6)
        boxr('stare2', -0.96, 0.96, -0.96, 0.96, 0.0, 0.25)
        boxr('stare2', -0.96, 0.96, -0.96, 0.96, 1.55, 1.8)


def coil(c, r=0.8):
    x, y, z = c
    cyl('lina', (x, y, z), r, 0.3, 9)
    cyl('lina', (x, y, z + 0.3), r * 0.82, 0.26, 9)
    cyl('czern', (x, y, z + 0.5), r * 0.36, 0.1, 7)


def pot(c, rz=0.0):
    """Lobster pot: a half-barrel of slats with a net end."""
    with local(c, rz):
        boxr('stare', -0.85, 0.85, -1.1, 1.1, 0.0, 0.18)
        cyl('siec2', (0, -1.0, 0.18), 0.72, 2.0, 8, rot=(-math.pi / 2, 0, 0))
        for yy in (-0.95, 0.0, 0.95):
            for k in range(3):
                a0, a1 = math.pi * k / 3, math.pi * (k + 1) / 3
                hull('stare2', [(q * math.cos(a), yy + d, 0.18 + q * math.sin(a)) for a in (a0, a1) for q in (0.68, 0.84) for d in (-0.1, 0.1)])


def net(p, u, v, L, H, sag=0.35, cells=(6, 3), m='siec'):
    """A real net: diamond mesh of cord over the frame p + u*L + v*H, bellied by its own weight, floats at its foot."""
    p, u, v = Vector(p), Vector(u).normalized(), Vector(v).normalized()
    nn = u.cross(v)
    nx, ny = cells

    def at(i, j):
        s, t = i / nx, j / ny
        return p + u * (L * s) + v * (H * t) + nn * (sag * math.sin(math.pi * s) * math.sin(math.pi * min(1, t * 1.1))) - Vector((0, 0, 0.25 * math.sin(math.pi * s) * (1 - t)))
    for j in range(ny):
        for i in range(nx):
            for a, b_ in (((i, j), (i + 0.5, j + 0.5)), ((i + 0.5, j + 0.5), (i + 1, j + 1)), ((i + 1, j), (i + 0.5, j + 0.5)), ((i + 0.5, j + 0.5), (i, j + 1))):
                strip(m, at(*a), at(*b_), 0.11)
    for i in range(nx):
        beam('lina', at(i, 0), at(i + 1, 0), 0.13)
    for i in range(0, nx + 1, 2):
        c = at(i, 0)
        cyl('korek', (c.x, c.y, c.z - 0.22), 0.3, 0.5, 6)


def strip(m, a, b_, w):
    """A cord as a three-sided bar (cheap)."""
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    s = d.cross(Vector((0, 0, 1)))
    s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0))
    t = d.cross(s)
    ring = [s * w * 0.6 + t * w * 0.35, s * -w * 0.6 + t * w * 0.35, t * -w * 0.7]
    for k in range(3):
        q0, q1 = ring[k], ring[(k + 1) % 3]
        quad(m, [a + q0, b_ + q0, b_ + q1, a + q1])


def net_frame(c, rz, L=8.0, h=4.6):
    """A drying frame: two pairs of leaning poles, a long pole over them, the net down one side."""
    x, y = c[0], c[1]
    with local((x, y, gz(x, y)), rz):
        for yy in (-L / 2, L / 2):
            for s in (-1, 1):
                limb('stare2', (s * 1.9, yy, -0.4), (-s * 0.25, yy, h + 0.5), 0.2, 0.15, 6)
        limb('drewno', (0, -L / 2 - 0.8, h + 0.02), (0, L / 2 + 0.8, h + 0.02), 0.2, 0.17, 6)
        net((1.75, -L / 2 + 0.3, 0.75), (0, 1, 0), (-1.62, 0, h - 0.8), L - 0.6, math.hypot(1.62, h - 0.8))


def drystone(pts, h=2.0, t=1.2, seed=0):
    """Dry-stone wall along a polyline: two uneven courses and a row of stones set on edge."""
    rr = random.Random(seed)
    for i in range(len(pts) - 1):
        a, b_ = Vector(pts[i]), Vector(pts[i + 1])
        d = (b_ - a)
        L = d.length
        d.normalize()
        rz = math.atan2(d.y, d.x)
        z = -0.5
        for course, ch in enumerate((h * 0.5 + 0.5, h * 0.42)):
            s = -t / 2 * (course % 2)
            while s < L + t * 0.3:
                w = rr.uniform(1.5, 2.6)
                e = min(L + t / 2, s + w)
                if e - s < 0.7:
                    break
                k = rr.uniform(0.9, 1.06) * t / 2 * (1.0 if course == 0 else 0.88)
                hh = ch + rr.uniform(-0.12, 0.1)
                p = a + d * ((s + e) / 2)
                hw = (e - s) / 2 - 0.03
                hull(('kamien', 'kamien3', 'k_dark', 'kamien')[rr.randrange(4)],
                     [(sx * hw, sy * k, z) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * hw * 0.95, sy * k * 0.9, z + hh) for sx in (-1, 1) for sy in (-1, 1)],
                     mtx((p.x, p.y, 0), (0, 0, rz)))
                s = e
            z += ch - 0.05
        n = int(L / 1.9)
        for k in range(n):
            p = a + d * ((k + 0.5) * L / n)
            hh = rr.uniform(0.3, 0.55)
            hull('kamien2' if k % 3 else 'kamien', [(sx * 0.85 + sy * 0.12, sy * t * 0.5, zz) for sx in (-1, 1) for sy in (-1, 1) for zz in (0.0,)]
                 + [(sx * 0.7 + sy * 0.12, sy * t * 0.4, hh + 0.08 * sx * (-1) ** k) for sx in (-1, 1) for sy in (-1, 1)], mtx((p.x, p.y, z - 0.1), (0, 0, rz)))


YARD = [(-13.4, -17.4), (-13.4, -25.5), (-40.0, -25.5), (-40.0, -9.5)]
YARD2 = [(-13.4, -11.6), (-13.4, -9.6)]
FENCES = [[(31, -50), (38, -47), (37.4, -40), (33.6, -32.4)], [(31.8, -24.6), (30.2, -17), (32.0, -7), (31.4, 4), (28.4, 11)],
          [(-46, 12), (-39, 20), (-30, 27), (-23.5, 33)]]
OIL = (25.4, -0.8)


def yard():
    global G
    G = 'podworze'
    drystone(YARD, 2.0, 1.3, seed=3)
    drystone(YARD2, 2.0, 1.3, seed=4)
    for yy in (-17.4, -11.6):       # gate pillars with lanterns on top
        for k in range(3):
            e = 0.1 * (k % 2)
            boxr(('kamien', 'kamien3', 'kamien2')[k], -14.4 - e, -12.4 + e, yy - 1.0 - e, yy + 1.0 + e, -0.5 + k * 1.3, 0.8 + k * 1.3 - 0.02)
        boxr('k_dark', -14.65, -12.15, yy - 1.25, yy + 1.25, 3.35, 3.8)
        lantern((-13.4, yy, 3.8), 1.0, 230)
    # the keeper's boat keel-up on its trestles, being tarred: the pot on its embers beside it
    with local((-31.0, -17.6, 2.75), 0.12, rx=math.pi):
        rowboat((0, 0, 0), 0.0, L=10.5, B=3.8, oars=False)
    with local((-31.0, -17.6, 0.0), 0.12):
        for x in (-2.7, 2.7):
            boxr('belki', x - 0.22, x + 0.22, -2.3, 2.3, 1.35, 1.75)
            for s in (-1, 1):
                for d in (-1, 1):
                    beam('belki', (x, s * 1.7, 1.45), (x + d * 0.75, s * 2.0, -0.2), 0.24)
    for k in range(6):
        a = k * math.pi / 3
        rock('k_dark', (-24.2 + 0.95 * math.cos(a), -21.6 + 0.95 * math.sin(a), 0.1), (0.42, 0.36, 0.36), 5300 + k, 8, flat=0.6)
    cyl('ogien', (-24.2, -21.6, -0.1), 0.62, 0.4, 7, 0.3)
    cyl('metal', (-24.2, -21.6, 0.2), 0.6, 1.17, 9, 0.85)
    cyl('czern', (-24.2, -21.6, 1.33), 0.72, 0.08, 9)
    limb('drewno', (-24.1, -21.5, 1.1), (-23.2, -21.0, 2.9), 0.09, 0.09, 5)
    light((-24.2, -21.6, 1.0), 90)
    # chopping block and axe, split logs
    cyl('kora', (-18.2, -20.6, -0.2), 1.0, 1.6, 8)
    cyl('sloj', (-18.2, -20.6, 1.37), 0.9, 0.07, 8)
    beam('drewno', (-18.4, -20.7, 1.7), (-20.0, -21.3, 2.9), 0.18)
    hull('metal', [(-18.55, -20.55 + d, 2.0) for d in (-0.1, 0.1)] + [(-18.8, -20.65 + d, 1.55) for d in (-0.1, 0.1)] + [(-17.95, -20.5, 1.42), (-18.2, -20.75, 1.42)])
    for k, (x, y, a) in enumerate(((-16.4, -21.8, 0.3), (-16.9, -20.4, 1.2), (-19.4, -22.8, 2.4))):
        cyl('kora', (x, y, 0.34), 0.38, 1.6, 6, rot=(math.pi / 2, 0, a))
    # the kale patch in the lee of the wall, edged with stones
    for r in range(2):
        with local((-36.6 + r * 2.9, -13.2, 0.0), 0.0):
            hull('ziemia', [(sx * 1.15, sy * 2.9, -0.3) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 0.8, sy * 2.6, 0.38) for sx in (-1, 1) for sy in (-1, 1)])
            for k in range(4):
                blob(('kapusta', 'igly3')[(k + r) % 2], (0.12 * (-1) ** k, -2.0 + k * 1.33, 0.68), (0.72, 0.68, 0.5), 5400 + k + r * 7, 10)
    barrel((-34.6, -9.4, 0.0), 1.1)
    # lobster pots and buoys stacked at the wall by the gate, seen from the path
    for k, (dx, dy, dz) in enumerate(((0, 0, 0), (1.95, 0.1, 0), (3.9, 0, 0), (0.95, 0.05, 1.0))):
        pot((-20.0 + dx, -28.0 + dy, dz + gz(-17, -28.0)), 0.04 * (k % 3 - 1))
    for k, (x, y, r, m) in enumerate(((-14.4, -27.5, 0.8, 'szklo'), (-13.2, -27.0, 0.62, 'szklo2'), (-13.7, -28.4, 0.7, 'boja'))):
        ball(m, (x, y, gz(x, y) + r * 0.8), r)
    coil((-22.6, -28.4, gz(-22.6, -28.4)), 0.95)
    # the long drying frame outside the wall: the net towards the way in
    net_frame((-23.5, -36.5), math.pi / 2 - 0.42 + math.pi, 9.5, 5.0)
    crate((-30.2, -35.2, gz(-30.2, -35.2)), 1.05, 0.4)
    # heath: heather mounds, gorse in flower, thrift: clear of the paths, the yard, the plaza and the terrace
    rs = random.Random(43)
    k = 0
    while k < 27:
        x, y = rs.uniform(-50, 40), rs.uniform(-53, 48)
        ways = [PATH_MAIN, PATH_YARD, PATH_SEA, PATH_STORE, PATH_UP]
        if not inside(x, y, 5.5) or math.hypot(x - PLAZA[0], y - PLAZA[1]) < 17 or math.hypot(x - TX, y - TY) < TR + 6 \
                or (-43 < x < -5 and -31 < y < 10) or math.hypot(x + 23.5, y + 36.5) < 8 or math.hypot(x - OIL[0], y - OIL[1]) < 9 or math.hypot(x - 20, y + 19) < 5 \
                or any(math.hypot(x - q[0], y - q[1]) < 6.0 for w in ways for q in w) or (abs(x - ROAD_X) < 9 and y < -12) \
                or any(math.hypot(x - q[0], y - q[1]) < 3.4 for q in OUTCROPS) or any(math.hypot(x - q[0], y - q[1]) < 2.6 for q in PINES):
            continue
        z = gz(x, y)
        kind = k % 3
        s = rs.uniform(0.9, 1.7)
        if kind == 0:
            for j in range(3):
                a = j * 2.1 + k
                blob(('wrzos', 'wrzos2')[j % 2], (x + s * 0.9 * math.cos(a), y + s * 0.9 * math.sin(a), z + 0.2 * s), (s * 1.1, s * 0.95, s * 0.6), 5600 + k * 4 + j, 10, (0, 0, a))
        elif kind == 1:
            blob('igly3', (x, y, z + s * 0.55), (s * 1.35, s * 1.15, s * 1.0), 5600 + k * 4, 11)
            for j in range(4):
                a = j * 1.57 + k
                blob('janowiec', (x + s * 0.92 * math.cos(a), y + s * 0.78 * math.sin(a), z + s * 1.0), (0.4, 0.34, 0.32), 9 + j, 6) if j % 2 else blob('janowiec', (x + s * 0.5 * math.cos(a), y + s * 0.5 * math.sin(a), z + s * 1.3), (0.46, 0.4, 0.3), 5 + j, 6)
        else:
            blob('trawa2', (x, y, z + 0.1), (s * 0.9, s * 0.8, 0.35), 5600 + k * 4, 9)
            for j in range(3):
                a = j * 2.1 + k
                blob('zawciag', (x + 0.5 * s * math.cos(a), y + 0.5 * s * math.sin(a), z + 0.36), (0.3, 0.3, 0.24), 7, 6)
        k += 1
    for f in FENCES:
        fence(f)
    # painted net floats hung on the sea fence by the stairs
    for k, (x, y, m) in enumerate(((36.0, -36.7, 'boja'), (35.4, -35.6, 'szklo2'), (34.8, -34.6, 'korek'), (31.0, -21.0, 'szklo'), (30.75, -19.6, 'boja'))):
        ball(m, (x - 0.55, y, gz(x, y) + 1.5), 0.52)
    oil_store()
    for (x, y, z, a) in ((-31.0, -17.6, 3.3, 0.4), (-13.4, -23.0, 2.23, 2.0), (OIL[0] + 1.0, OIL[1], 6.61 + gz(*OIL), 1.2), (TX + 6.7, TY - 17.36, TZ + 1.93, -1.0),
                         (TX + 3.0, TY - 18.7, TZ + 0.0, 0.0), (-20.0, -3.0, 13.62, 2.8)):
        if z > TZ + 0.1 or z < TZ - 0.1:
            gull(x, y, z, a)


def gull(x, y, z, a):
    with local((x, y, z), a):
        hull('biel', [(-0.75, 0, 0.75), (0.45, -0.3, 0.75), (0.45, 0.3, 0.75), (0.1, -0.36, 0.45), (0.1, 0.36, 0.45), (0.0, 0, 0.32), (0.75, 0, 0.95), (0.2, 0, 1.0)])
        for s in (-1, 1):
            hull('mewa', [(0.4, s * 0.22, 0.8), (-1.05, s * 0.14, 0.8), (0.1, s * 0.44, 0.6), (0.2, s * 0.12, 0.96)])
        blob('biel', (0.64, 0, 1.08), (0.27, 0.23, 0.24), 3, 9)
        hull('biel', [(0.25, 0, 0.92), (0.45, -0.17, 0.82), (0.45, 0.17, 0.82), (0.7, 0, 0.88), (0.52, -0.13, 1.08), (0.52, 0.13, 1.08), (0.74, 0, 1.06)])     # the neck
        hull('korek', [(0.8, -0.08, 1.1), (0.8, 0.08, 1.1), (0.8, 0, 0.98), (1.22, 0, 1.02)])
        for s in (-1, 1):
            box('korek', (0.05, s * 0.13, 0.17), (0.08, 0.08, 0.44))


def oil_store():
    """The oil store: a squat vaulted hut of rough stone by the head of the sea stairs, its casks on their cradle, the
    handcart that brings them up."""
    x, y = OIL
    with local((x, y, gz(x, y)), math.pi):          # its door looks at the plaza (local +X)
        L, W, H = 4.4, 3.9, 3.4
        rr = random.Random(61)
        boxr('k_dark', -L - 0.3, L + 0.3, -W - 0.3, W + 0.3, -1.2, 0.5)
        for s in (-1, 1):       # side walls in big stones
            for c in range(2):
                n = 4
                for k in range(n):
                    a, b_ = -L + 2 * L * k / n, -L + 2 * L * (k + 1) / n
                    j = rr.uniform(0.0, 0.18)
                    boxr(('kamien', 'kamien3', 'k_dark')[rr.randrange(3)], a + 0.02, b_ - 0.02, s * (W - 1.0), s * (W + j), 0.5 + c * 1.45, 0.5 + (c + 1) * 1.45 - 0.02)
        # the vault: slabs of slate over a stone barrel, gables under it
        nv = 7
        for k in range(nv):
            a0, a1 = math.pi * k / nv, math.pi * (k + 1) / nv
            for j in range(3):
                xa, xb = -L - 0.6 + (2 * L + 1.2) * j / 3, -L - 0.6 + (2 * L + 1.2) * (j + 1) / 3
                e = 0.05 * ((k + j) % 2)
                hull(('lupek', 'lupek2', 'lupek_l')[(k + 2 * j) % 3], [(xx, q * (W + 0.45) * math.cos(a) / 1.0, H - 0.05 + q * 3.3 * math.sin(a)) for xx in (xa + 0.02, xb - 0.02) for a in (a0 + 0.01, a1 - 0.01) for q in (0.86, 1.0 + e)])
        for xx, m in ((-L + 0.3, 'kamien'), (L - 0.3, 'kamien')):
            hull(m, [(xx + d, 0.9 * W * math.cos(a), H - 0.1 + 2.95 * math.sin(a)) for d in (-0.35, 0.35) for a in [math.pi * k / 8 for k in range(9)]] + [(xx + d, s * (W - 0.6), 0.4) for d in (-0.35, 0.35) for s in (-1, 1)])
        # the front: door, stone surround, the lamp flame painted on a round board
        r = L + 0.05
        boxr('drzwi', r - 0.4, r + 0.1, -1.3, 1.3, 0.5, 3.75)
        for k in range(3):
            boxr('okiennice', r - 0.2, r + 0.2 + 0.03 * (k % 2), -1.25 + k * 0.84, -1.25 + k * 0.84 + 0.8, 0.6, 3.7)
        for s in (-1, 1):
            for k in range(3):
                boxr(('kamien2', 'kamien')[k % 2], r - 0.4, r + 0.34, s * 1.3, s * (2.0 + 0.25 * (k % 2)), 0.5 + k * 1.08, 0.5 + (k + 1) * 1.08 - 0.03)
        boxr('kamien2', r - 0.4, r + 0.42, -2.3, 2.3, 3.75, 4.3)
        boxr('bruk2', r, r + 1.5, -1.9, 1.9, -0.6, 0.35)
        cyl('deski', (r - 0.1, 0, 5.05), 0.7, 0.45, 10, rot=(0, math.pi / 2, 0))
        prism('janowiec', [(-0.27, -0.42), (0.27, -0.42), (0.38, -0.08), (0.2, 0.2), (0.0, 0.62), (-0.2, 0.2), (-0.38, -0.08)], 0.1, mtx((r + 0.36, 0, 5.02), (0, 0, math.pi / 2)))
        # two casks on the cradle by the side that looks down the path, one on top; the lamp on its stone
        for k in range(2):
            cask((-1.3 + k * 2.6 - 0.2, W + 1.75, -0.05), math.pi / 2, 1.1)
        cask((-0.2, W + 1.6, 1.95), math.pi / 2, 1.0)
        boxr('kamien3', L + 0.4, L + 1.6, -W - 0.2, -W + 1.0, -0.8, 1.5)
        lantern((L + 1.0, -W + 0.4, 1.5), 0.95, 220)
    with local((20.0, -19.0, gz(20.0, -19.0)), 0.75):    # the handcart
        boxr('deski', -1.9, 1.9, -1.1, 1.1, 1.35, 1.6)
        for s in (-1, 1):
            boxr('stare', -1.9, 1.9, s * 1.1 - 0.08, s * 1.1 + 0.08, 1.6, 2.2)
            wheel((0.5, s * 1.42, 1.15), 1.15)
            beam('belki', (-1.9, s * 0.75, 1.45), (-4.3, s * 0.75, -0.15), 0.2)
        boxr('belki', 0.35, 0.65, -1.5, 1.5, 1.0, 1.3)
        barrel((-0.7, 0, 1.6), 0.95)
        barrel((1.0, 0.0, 1.6), 0.82)


def wheel(c, r):
    """Cart wheel in the local XZ plane, six spokes."""
    with local(c):
        n = 8
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            hull('belki', [(q * math.cos(a), y, q * math.sin(a)) for a in (a0, a1) for q in (r - 0.2, r) for y in (-0.12, 0.12)])
        for k in range(3):
            a = math.pi * (k + 0.5) / 3
            beam('stare2', (-(r - 0.1) * math.cos(a), 0, -(r - 0.1) * math.sin(a)), ((r - 0.1) * math.cos(a), 0, (r - 0.1) * math.sin(a)), 0.14)
        cyl('metal', (0, -0.2, 0), 0.22, 0.4, 6, rot=(-math.pi / 2, 0, 0))


def fence(pts, h=3.0):
    pts = [Vector(p) for p in pts]
    posts = []
    for i in range(len(pts) - 1):
        a, b_ = pts[i], pts[i + 1]
        n = max(1, int((b_ - a).length / 3.4))
        for k in range(n):
            posts.append(a.lerp(b_, k / n))
    posts.append(pts[-1])
    rr = random.Random(int(pts[0].x * 10))
    zs = [gz(p.x, p.y) for p in posts]
    for i, p in enumerate(posts):
        t = rr.uniform(-0.12, 0.12)
        limb('stare2', (p.x, p.y, zs[i] - 1.6), (p.x + t, p.y + t * 0.5, zs[i] + h + rr.uniform(-0.2, 0.3)), 0.32, 0.26, 4)
    for i in range(len(posts) - 1):
        a, b_ = posts[i], posts[i + 1]
        for zz in (1.15, 2.4):
            beam('stare', (a.x, a.y, zs[i] + zz + rr.uniform(-0.1, 0.1)), (b_.x, b_.y, zs[i + 1] + zz + rr.uniform(-0.12, 0.12)), 0.34, 0.16)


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


OUTCROPS = [(-15, -48, 3.2), (13.5, -40, 2.4), (-44, -46, 4.2), (22.5, -10.5, 1.7), (-18, 17, 2.6), (-48, -26, 3.0)]
PINES = [(-43, -33, 19, 2.0), (-47, -12, 15, 2.4), (-35, 14, 21, 2.2), (-26, 23, 14, 2.6), (-45, 3, 16, 1.9),
         (31, -40, 15, 1.0), (24, -47, 18, 1.0), (17, -53, 12, 1.4), (-37, -46, 13, 1.7)]


def pines():
    global G
    G = 'sosny'
    for k, (x, y, h, a) in enumerate(PINES):
        # lean inland and away from the nearest cliff edge
        d = Vector((-x * 0.012, -1.0)).normalized()
        z = gz(x, y)
        pine(x, y, h, math.atan2(d.y, d.x) + (k % 3 - 1) * 0.15, h * 0.36, 50 + k, z)
        rock('skala3', (x + 1.3, y + 0.9, z + 0.1), (1.7, 1.3, 0.8), 60 + k, 9, flat=0.4)
        for j in range(3 if h > 17 else 0):      # roots gripping the ground
            r = 0.6 + j * 2.1
            limb('kora', (x, y, z + 0.9), (x + 1.7 * math.cos(r), y + 1.7 * math.sin(r), z - 0.35), 0.42 * h / 18, 0.16, 5)


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(31)
    for k, (x, y, s) in enumerate(OUTCROPS):
        z = gz(x, y)
        rock('skala3' if k % 2 else 'skala', (x, y, z + 0.2), (s * 1.3, s, s * 0.85), 400 + k, 13, flat=0.35)
        rock('skala2', (x + s, y + s * 0.6, z + 0.1), (s * 0.6, s * 0.5, s * 0.5), 420 + k, 10, flat=0.35)
        blob('trawa2', (x - s * 0.9, y - s * 0.7, z + 0.05), (s * 0.7, s * 0.5, 0.45), 440 + k, 9)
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
        rock('mokry' if k % 3 == 0 else 'skala2', (q.x, q.y, WATER + s * 0.15 - 0.7), (s * 1.3, s, s * (0.9 if q.y < 36 else 3.6)), 500 + k, 10, flat=0.9 if q.y < 36 else 0.95)
    # sea stacks off the tip: tiers of rock, each standing in the one below
    for k, (x, y, sx, sy, h) in enumerate(((24, 72, 5.0, 4.2, 21.0), (-22, 66, 3.8, 3.4, 13.0), (32, 62, 3.0, 2.8, 8.0))):
        z = WATER - 3.5
        rs = random.Random(610 + k)
        for j, (t0, t1, r0, r1, m) in enumerate(((0.0, 0.3, 1.35, 1.1, 'mokry'), (0.24, 0.62, 1.1, 0.92, 'skala'), (0.58, 0.9, 0.98, 0.66, 'skala3'), (0.86, 1.02, 0.6, 0.34, 'skala'))):
            ox, oy = rs.uniform(-0.3, 0.3) * j, rs.uniform(-0.3, 0.3) * j
            pts = []
            for q in range(7):
                a = 2 * math.pi * (q + rs.uniform(-0.25, 0.25)) / 7
                f = rs.uniform(0.85, 1.1)
                pts += [(x + ox + sx * r0 * f * math.cos(a), y + oy + sy * r0 * f * math.sin(a), z + h * t0),
                        (x + ox + sx * r1 * f * math.cos(a), y + oy + sy * r1 * f * math.sin(a), z + h * (t1 + rs.uniform(-0.03, 0.03)))]
            hull(m, pts)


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
    """Render only: the game's terrain round the cape (teren.json: Logic/MapTerrain without the model, a point every 4
    studs in the model's frame) with the model's own ground gz() drawn into it as the game draws it, the sea, the road."""
    global G
    G = 'ctx'
    rr = random.Random(7)
    t = json.load(open(os.path.join(HERE, 'teren.json')))
    rows, n, k0 = t['rows'], len(t['rows'][0]), t['step']

    def height(x, y):
        i = max(0, min(n - 1, round((x - t['x']) / k0)))
        j = max(0, min(len(rows) - 1, round((y - t['y']) / k0)))
        return gz(x, y) if has_ground(x, y) else rows[j][i]

    def ground(b):
        xs = [-1500] + [t['x'] + k0 * i for i in range(n)] + [1500]
        ys = [-1500] + [t['y'] + k0 * j for j in range(len(rows))] + [600]
        v = [[b.verts.new((x, y, height(x, y) - (4.0 if y > 300 else 0.0))) for y in ys] for x in xs]
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                f = b.faces.new([v[i][j], v[i + 1][j], v[i + 1][j + 1], v[i][j + 1]])
                f.smooth = True
    add_mesh(coll, 'c_ground', ground, material('c_land'))

    def sea(b):
        b.faces.new([b.verts.new(p) for p in ((-6000, -110, WATER), (6000, -110, WATER), (6000, 8000, WATER), (-6000, 8000, WATER))])
    add_mesh(coll, 'c_water', sea, water_material())

    def road(b):        # the coast road up the cut
        c = resample([tuple(p) for p in smooth_path([(31.8, -158), (14, -122), (3.9, -97), (1.6, -80), (1.4, -65)])], 4.0, closed=False)
        rows_ = []
        for i, p in enumerate(c):
            d = (c[min(len(c) - 1, i + 1)] - c[max(0, i - 1)]).normalized()
            s = Vector((-d.y, d.x)) * 3.4
            rows_.append([b.verts.new((q.x, q.y, max(height(q.x, q.y), height(p.x, p.y)) + 0.25)) for q in (p - s, p + s)])
        for a, b_ in zip(rows_, rows_[1:]):
            b.faces.new([a[0], b_[0], b_[1], a[1]])
    add_mesh(coll, 'c_road', road, material('c_road'))
    for k in range(60):
        x, y = rr.uniform(-260, 260), rr.uniform(-420, -115)
        if abs(x - 8) < 34 and y > -200:
            continue
        s = rr.uniform(1.1, 1.9)
        z = height(x, y)
        cyl('c_trunk', (x, y, z - 0.5), 0.5 * s, 2.5 * s, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl(('c_pine', 'c_pine2')[k % 2], (x, y, z + zz * s), rad * s, 3.6 * s, 6, 0.0)
    for k, (x, y, s) in enumerate(((-520, 700, 1.0), (-180, 1200, 0.7), (380, 900, 0.9), (760, 1400, 1.3), (-900, 1500, 1.1))):
        rock('c_isle', (x, y, WATER), (160 * s, 60 * s, 55 * s), 950 + k, 12, flat=0.05)
    # players, 5 studs tall, for the scale
    for (fx, fy, fz, frz) in MEN:
        with local((fx, fy, gz(fx, fy) if fz is None else fz), frz):
            for (x0, x1, y0, y1, z0, z1) in ((-1.0, -0.03, -0.5, 0.5, 0, 2.0), (0.03, 1.0, -0.5, 0.5, 0, 2.0), (-1.0, 1.0, -0.5, 0.5, 2.0, 4.0),
                                             (-1.9, -1.03, -0.45, 0.45, 2.0, 4.0), (1.03, 1.9, -0.45, 0.45, 2.0, 4.0), (-0.6, 0.6, -0.6, 0.6, 4.0, 5.2)):
                boxr('c_man', x0, x1, y0, y1, z0, z1)
    for k, (y, h, x0, x1) in enumerate(((600, 50, -3000, 3000), (1100, 80, -3500, 3500))):
        def wall(b, y=y, h=h, x0=x0, x1=x1):
            b.faces.new([b.verts.new((x0, y, WATER - 1)), b.verts.new((x1, y, WATER - 1)), b.verts.new((x1, y, h)), b.verts.new((x0, y, h))])
        add_mesh(coll, 'c_mist%d' % k, wall, mist_material(name='c_mist%d' % k))


MEN = [(1.4, -73.0, -3.1, 0.0), (2.5, -6.0, 0.35, 0.4), (-8.0, -14.0, None, 1.4), (6.5, 12.0, None, 0.2), (TX + 2.0, TY - 12.6, TZ + 0.15, 0.3),
       (60.0, -0.8, LEDGE_Z + 0.05, 1.6)]


SHEETS = {'sciezka', 'siec', 'okno', 'ogien'}


def drop_buried():
    """Faces nobody can see go before the export: undersides in the ground, whole faces deep in it, faces that lie wholly
    inside other solids (from points all over the face the first thing met along two directions out of it is a back side)."""
    from mathutils.bvhtree import BVHTree
    co, polys = [], []
    for g, items in BM.items():
        for m, b in items.items():
            if m in SHEETS:
                continue
            at = len(co)
            b.verts.index_update()
            co += [v.co.copy() for v in b.verts]
            polys += [[at + v.index for v in f.verts] for f in b.faces]
    tree = BVHTree.FromPolygons(co, polys)

    def within(p, d):
        hit, n, _, _ = tree.ray_cast(p, d, 60.0)
        return hit is not None and n.dot(d) > 0.02
    for g, items in BM.items():
        for m, b in items.items():
            if m == 'siec':
                continue
            b.normal_update()
            gone = []
            for f in b.faces:
                vs = [v.co for v in f.verts]
                if all(has_ground(v.x, v.y) for v in vs) and (
                        all(v.z < gz(v.x, v.y) - 0.7 for v in vs) or f.normal.z < -0.9 and all(v.z < gz(v.x, v.y) - 0.12 for v in vs)):
                    gone.append(f)
                    continue
                if m in SHEETS or g == 'cypel' or f.calc_area() > 60:
                    continue
                c, n = f.calc_center_median(), f.normal
                tilt = (n + (vs[0] - c).normalized() * 0.35).normalized()
                ring = vs + [(a + b_) / 2 for a, b_ in zip(vs, vs[1:] + vs[:1])]
                ks = (0.04, 0.35, 0.7) if f.calc_area() < 14 else (0.02, 0.15, 0.3, 0.45, 0.6, 0.8)
                if all(within(p + n * 0.012, d) for p in [c] + [v.lerp(c, k) for v in ring for k in ks] for d in (n, tilt)):
                    gone.append(f)
            bmesh.ops.delete(b, geom=gone, context='FACES')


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
    ((0.0, -99.0, 2.6), (2.6, 30.0, 27.0), 24, 'PERSP'),           # (1) from the road
    ((-6.0, -30.0, 9.0), (6.0, 24.0, 14.0), 20, 'PERSP'),          # (2) the plaza, the stairs, the tower's foot
    ((-4.0, -31.0, 11.0), (-25.0, -10.0, 3.0), 22, 'PERSP'),       # (3) the keeper's yard and workshop
    ((-52.0, -112.0, 92.0), (3.0, 6.0, 20.0), 23, 'PERSP'),         # (4) from above
    ((80.0, 96.0, 6.0), (4.0, 10.0, 26.0), 24, 'PERSP'),           # (5) check: from the sea, north-east
    ((66.0, -46.0, 16.0), (30.0, -14.0, -3.0), 24, 'PERSP'),       # (6) check: the sea stairs, the oil store's back
    ((6.0, -4.0, 7.0), (24.0, -2.0, 3.0), 24, 'PERSP'),          # (7) check: the oil store
    ((-6.0, 8.0, 12.0), (6.0, 30.0, 12.0), 20, 'PERSP'),           # (8) check: the terrace
    ((2.0, -20.0, 5.0), (-20.0, -4.0, 4.0), 24, 'PERSP'),          # (9) check: the workshop
    ((22.0, 50.0, 11.0), (4.0, 36.0, 14.0), 20, 'PERSP'),          # (a) check: the stair round the drum
    ((4.5, 24.6, 27.0), (-6.0, -20.0, 0.0), 20, 'PERSP'),          # (b) check: from the balcony
    ((34.0, -37.0, 5.0), (42.0, -12.0, -6.0), 20, 'PERSP'),        # (c) check: down the sea stairs
    ((16.0, -44.0, 26.0), (34.0, -18.0, -2.0), 24, 'PERSP'),       # (d) check: the rim by the sea stairs
    ((-44.0, -78.0, 9.0), (-50.0, -30.0, -2.0), 20, 'PERSP'),      # (e) check: the west rim's land end
    ((30.0, -80.0, 10.0), (44.0, -40.0, -2.0), 20, 'PERSP'),       # (f) check: the east rim's land end
    ((9.0, 13.5, 10.5), (12.0, 19.2, 8.6), 50, 'PERSP'),           # (10) check: the gull on the terrace wall
    ((15.0, 17.0, 12.5), (6.5, 26.5, 11.0), 35, 'PERSP'),          # (11) check: the lantern by the door, its bracket
    ((-38.0, -42.0, 4.5), (-46.0, -34.5, 0.3), 35, 'PERSP'),       # (12) check: the thrift on the west shore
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
    sc.view_settings.exposure = float(arg('--exposure', '0.7'))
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
    only = [int(c, 16) for c in (arg('--shots', '1234').split(',') if ',' in arg('--shots', '1234') else arg('--shots', '1234'))]
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        cam.data.lens = lens
        cam.data.clip_end = 8000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i)) if i < 16 else '/tmp/lat/blisko_%d.png' % i
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cape()
    paths()
    whale_gate()
    tower()
    terrace()
    cottage()
    yard()
    sea_stairs()
    jetty()
    pines()
    rocks()
    drop_buried()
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
