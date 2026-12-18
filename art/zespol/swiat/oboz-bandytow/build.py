"""Obóz Bandytów v02 (swiat.oboz-bandytow): bandit camp in a ravine by the Kupiecki Trakt, Szepczące Łąki (lvl 14-20).

A ramshackle camp right off the trade road. On the road shoulder lies a looted merchant wagon on its side, its cargo
spilled onto the cobbles (crates, barrels, bolts of cloth unrolling, apples), with a log cheval-de-frise dragged half
across the road. Behind it a palisade of sharpened stakes with a crude open gate (striped rag banner, lantern,
torches). Inside: patched ridge tents sewn from stolen striped market awnings, the chief's big striped pavilion with a
hanging lantern and a wanted-poster board (invented faces), a campfire with a roasting spit and log benches, a loot
pile (chests, sacks, gold candlesticks, rolled rug, coins), a stolen market stall used as a lean-to, a weapon rack,
and a wooden cage with a worried (unhurt) merchant. A dead tree outside the corner carries the lookout platform.

v02 (owner: "super ale troche powieksz"): ~2x footprint (about 115 x 92 studs incl. the road). Wider palisade with a
breach on the east side, the chief's pavilion bigger at the back with banner poles, 6 ridge tents in two clusters
(second small campfire on the west), a second looted wagon on the road (propped on a crate, horses gone) with a felled
tree across the road beyond it, a corral with a lean-to stable made from a stolen stall awning holding two stolen
horses and a pack mule, and a wide open middle for monsters to roam.

Units: 1 Blender unit = 1 stud. Origin = centre of the camp floor (campfire at 0, 4). Road along X at y = -36
(render-only context; the wagon and spilled cargo sit on its north shoulder). Front of the camp faces -Y.
Separate objects, one per element (oboz_<element>), each with its own material slots; object origin = bottom centre.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 123]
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # wood
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'kora': '#5A4130', 'sloj': '#C9A574',
    'martwe': '#7A6A58', 'martwe2': '#5E5246',
    # stolen market canvas (striped awnings) + patches
    'p_czerw': '#A2442F', 'p_krem': '#E6D3AE', 'p_nieb': '#3F587A', 'p_ziel': '#3F6B5A', 'p_musz': '#C9963A',
    'lata': '#8A7350', 'lata2': '#6B5A44', 'plotno': '#D9CBA8', 'cien': '#1A1612',
    # rope, metal, goods
    'lina': '#B39B6E', 'metal': '#2A2A2E', 'stal': '#9AA0A8', 'zloto': '#D4A548', 'zloto_c': '#B5852F',
    'jablko': '#B8352A', 'lisc': '#4F7A32', 'beczka': '#7A5233', 'obrecz': '#3A3634',
    'sukno_f': '#5B3A6E', 'sukno_t': '#2F6B6E', 'sukno_s': '#D49A3A', 'dywan': '#7A2E2A', 'dywan2': '#D4B07A',
    'worek': '#A8936A', 'papier': '#E8DDC0', 'tusz': '#4A3626', 'pieczec': '#9E2A22',
    'kamien': '#8E8C88', 'kamien2': '#6E6C68', 'popiol': '#3A3532', 'pieczen': '#8E4E26', 'pieczen2': '#B0703A',
    # merchant
    'skora': '#E0B48F', 'kupiec_plaszcz': '#2F5A4E', 'kupiec_kaftan': '#C9A050', 'kupiec_spodnie': '#4B3A35',
    'kupiec_czapka': '#6B1F24', 'pioro': '#E8E2D0', 'broda': '#6B4A30', 'oczy': '#1C1A1A', 'but': '#3A2A20',
    'sztandar': '#6B1F24', 'woz_farba': '#4A6E8A', 'woz_kolo': '#B5652F', 'znak': '#E6D3AE', 'tarcza': '#3F587A',
    # v02: second wagon, corral, animals
    'woz2_farba': '#7A3B2E', 'woz2_kolo': '#C9963A', 'siano': '#C9AE5A', 'siano2': '#A88E46', 'woda': '#3E5F73',
    'kon': '#6B4630', 'kon2': '#B8AC98', 'mul': '#5E554C', 'grzywa': '#2E2420', 'grzywa2': '#E8E0CC',
    'pysk': '#3A302A', 'kopyto': '#2A2420',
    # light
    'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'plomien2': '#FFD27A', 'swieca': '#EFE6D2',
}
EMIT = {'ogien': 1.8, 'plomien': 1.2, 'plomien2': 1.8}
ROUGH = {'metal': 0.45, 'stal': 0.35, 'zloto': 0.35, 'zloto_c': 0.4, 'jablko': 0.55}
METAL = {'metal': 0.6, 'stal': 0.8, 'zloto': 0.85, 'zloto_c': 0.8}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_ground': '#6A5A45', 'c_dirt': '#7A6850',
       'c_cobble': '#8A867E', 'c_cobble2': '#77736C', 'c_rock': '#6E6A63', 'c_rock2': '#605D58', 'c_pine': '#24442F',
       'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_man': '#3C4560', 'c_flower': '#C9B860'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261217)
LIGHTS = []


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group -> material -> bmesh
BM = {}
G = 'misc'
XF = Matrix.Identity(4)


def merge(src, m):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class scaled:
    def __init__(self, s):
        self.M = Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


class place:
    """with place(c, rz): build in local coordinates."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0):
        self.M = mtx(c, (rx, ry, rz))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bmesh.new()
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])
    merge(b, m)


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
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
    pts = [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def limb(m, a, b_, r1, r2, n=5):
    """Tapered round timber/branch from a (radius r1) to b (radius r2)."""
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


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        if r2 > 0:
            pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    if r2 <= 0:
        pts.append((0, 0, h))
    hull(m, pts, mtx(c, rot))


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


def flame(c, s=1.0):
    x, y, z = c
    cyl('plomien', (x, y, z), 0.5 * s, 1.6 * s, 5, 0.0)
    cyl('plomien2', (x, y, z), 0.28 * s, 1.0 * s, 4, 0.0, (0, 0, 0.6))


def lantern(c, size=1.0, light=True, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.7 * s), (x, y, z + 0.7 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.5 * s), 0.55 * s, 0.4 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.34 * s, y + dy * 0.34 * s, z), (0.1 * s, 0.1 * s, 1.0 * s))
    box('metal', (x, y, z - 0.5 * s), (0.75 * s, 0.75 * s, 0.15 * s))
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), 240 * s * s, (1.0, 0.66, 0.34)))


def torch(c, h=5.0):
    x, y, z = c
    limb('kora', (x, y, z - 0.5), (x, y, z + h), 0.22, 0.17, 5)
    cyl('metal', (x, y, z + h - 0.2), 0.32, 0.5, 5, 0.42)
    flame((x, y, z + h + 0.25), 0.8)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + h + 1.0))), 260, (1.0, 0.55, 0.25)))


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), lid='deski'):
    M = mtx(c, rot)
    pts = []
    for zz, rr_ in ((0, r * 0.85), (h * 0.5, r), (h, r * 0.85)):
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            pts.append((rr_ * math.cos(a), rr_ * math.sin(a), zz))
    hull('beczka', pts, M)
    for zz, rr_ in ((h * 0.18, r * 0.93), (h * 0.82, r * 0.93)):
        hull('obrecz', [(rr_ * 1.04 * math.cos(2 * math.pi * (i + 0.5) / 8),
                         rr_ * 1.04 * math.sin(2 * math.pi * (i + 0.5) / 8), zz + dz)
                        for i in range(8) for dz in (-0.14, 0.14)], M)
    hull(lid, [(r * 0.8 * math.cos(2 * math.pi * (i + 0.5) / 8), r * 0.8 * math.sin(2 * math.pi * (i + 0.5) / 8),
                h + dz) for i in range(8) for dz in (-0.05, 0.04)], M)


def crate(c, s=2.4, rz=0.0, rot=None, m='deski'):
    rot = rot or (0, 0, rz)
    M = mtx(c, rot)
    h = s / 2
    pts = [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)
    # dark frame boards on the edges of two faces
    for sy in (-1, 1):
        for sx in (-1, 1):
            hull('belki', [(sx * (h + 0.05) + dx, sy * (h + 0.05) + dy, sz * h) for dx in (0, -sx * 0.32)
                           for dy in (0, -sy * 0.32) for sz in (-1, 1)], M)
    for sz in (-1, 1):
        hull('belki', [(sx * (h + 0.05), sy * (h + 0.05), sz * (h + 0.04) + dz)
                       for sx in (-1, 1) for sy in (-1, 1) for dz in (0, -sz * 0.3)], M)


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


def apple(c, s=0.42):
    x, y, z = c
    cyl('jablko', (x, y, z), s, s * 0.9, 5, s * 0.75)


def coin_heap(c, r, h, m='zloto'):
    cyl(m, c, r, h, 7, r * 0.25)


# ---------------------------------------------------------------- canvas
STRIPES = {'czerw': ('p_czerw', 'p_krem'), 'nieb': ('p_nieb', 'p_krem'), 'ziel': ('p_ziel', 'p_musz'),
           'musz': ('p_musz', 'p_krem')}


def ridge_tent(L=10.0, W=8.0, H=7.0, stripes='czerw', n=9, sag=0.45, flap=True):
    """Local: ridge along X (-L/2..L/2), entrance at +X, ground z=0."""
    a, b = STRIPES[stripes]
    xs = [-L / 2 + L * i / n for i in range(n + 1)]
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        h0 = H - sag * math.sin(math.pi * (x0 + L / 2) / L)
        h1 = H - sag * math.sin(math.pi * (x1 + L / 2) / L)
        w0 = W / 2 + 0.15 * math.sin(math.pi * (x0 + L / 2) / L)
        w1 = W / 2 + 0.15 * math.sin(math.pi * (x1 + L / 2) / L)
        hull(a if i % 2 == 0 else b, [(x0, -w0, 0), (x0, w0, 0), (x0, 0, h0), (x1, -w1, 0), (x1, w1, 0), (x1, 0, h1)])
    # dark entrance and tied-back flaps
    ex = L / 2 + 0.05
    hull('cien', [(ex, -W * 0.28, 0), (ex, W * 0.28, 0), (ex, 0, H * 0.72), (ex + 0.05, -W * 0.28, 0),
                  (ex + 0.05, W * 0.28, 0), (ex + 0.05, 0, H * 0.72)])
    if flap:
        for s in (-1, 1):
            hull(a, [(ex, s * W * 0.28, 0), (ex, s * W * 0.05, H * 0.72), (ex + 0.55, s * W * 0.36, 0.2),
                     (ex + 0.25, s * W * 0.25, H * 0.5), (ex + 0.6, s * W * 0.33, 1.4)])
            beam('lina', (ex + 0.4, s * W * 0.31, 1.3), (ex + 0.1, s * W * 0.33, 1.6), 0.12)
    # ridge pole, poles, ropes, pegs
    beam('drewno', (-L / 2 - 0.7, 0, H + 0.12), (L / 2 + 0.7, 0, H + 0.12), 0.32)
    for sx in (-1, 1):
        beam('drewno', (sx * (L / 2 + 0.35), 0, 0), (sx * (L / 2 + 0.35), 0, H + 0.3), 0.3)
        beam('lina', (sx * (L / 2 + 0.6), 0, H + 0.1), (sx * (L / 2 + 3.2), 0, 0.15), 0.08)
        beam('drewno', (sx * (L / 2 + 3.2), 0, -0.2), (sx * (L / 2 + 3.25), 0, 0.5), 0.18)
    for sy in (-1, 1):
        for xx in (-L / 2 + 0.6, 0, L / 2 - 0.6):
            beam('lina', (xx, sy * (W / 2 - 0.2), 0.5), (xx, sy * (W / 2 + 1.6), 0.0), 0.07)
            beam('drewno', (xx, sy * (W / 2 + 1.6), -0.2), (xx, sy * (W / 2 + 1.6), 0.4), 0.16)


def slope_patch(mm, u, v, pw, ph, side, W, H):
    ang = math.atan2(H, W / 2)
    y = side * (W / 2) * (1 - v)
    z = H * v
    rx = -side * (math.pi / 2 - ang)
    nrm = Vector((0, side * math.sin(ang), math.cos(ang)))
    box(mm, Vector((u, y, z)) + nrm * 0.07, (pw, ph, 0.1), (rx, 0, 0))
    # stitches: two tiny dark bars
    box('tusz', Vector((u - pw / 2, y, z)) + nrm * 0.1, (0.08, ph * 0.9, 0.06), (rx, 0, 0))


def scallops(p0, p1, n, z, depth, a, b, out):
    """Hanging triangular valance between p0 and p1 (xy), top at z; out = outward normal (xy)."""
    p0, p1 = Vector(p0), Vector(p1)
    o = Vector((out[0], out[1], 0)) * 0.08
    for i in range(n):
        q0 = p0.lerp(p1, i / n)
        q1 = p0.lerp(p1, (i + 1) / n)
        qm = (q0 + q1) / 2
        pts = []
        for d in (Vector((0, 0, 0)), o):
            pts += [Vector((q0.x, q0.y, z)) + d, Vector((q1.x, q1.y, z)) + d, Vector((qm.x, qm.y, z - depth)) + d]
        hull(a if i % 2 == 0 else b, pts)


def pavilion(R_=6.2, Hw=6.2, Ht=13.0, n=12, stripes='czerw'):
    """Chief's tent. Local: centre at origin, entrance facing -Y (angle -90 deg)."""
    a, b = STRIPES[stripes]
    ent = -math.pi / 2
    angs = [ent + math.pi / n + 2 * math.pi * i / n for i in range(n)]  # panel i between angs[i] and angs[i+1]
    P = lambda an, r, z: (r * math.cos(an), r * math.sin(an), z)  # noqa: E731
    for i in range(n):
        a0, a1 = angs[i], angs[(i + 1) % n] if i + 1 < n else angs[0] + 2 * math.pi
        is_door = i == n - 1  # panel spanning the entrance angle
        m = a if i % 2 == 0 else b
        if not is_door:
            hull(m, [P(a0, R_, 0), P(a1, R_, 0), P(a0, R_, Hw), P(a1, R_, Hw),
                     P(a0, R_ - 0.2, 0), P(a1, R_ - 0.2, 0), P(a0, R_ - 0.2, Hw), P(a1, R_ - 0.2, Hw)])
        else:
            # door: dark opening + two tied-back flaps
            hull('cien', [P(a0, R_ - 0.3, 0), P(a1, R_ - 0.3, 0), P(a0, R_ - 0.3, Hw), P(a1, R_ - 0.3, Hw),
                          P(a0, R_ - 0.5, 0), P(a1, R_ - 0.5, 0), P(a0, R_ - 0.5, Hw), P(a1, R_ - 0.5, Hw)])
            for aa, sgn in ((a0, 1), (a1, -1)):
                am = aa + sgn * 0.08
                hull(b, [P(aa, R_, Hw), P(aa, R_ + 0.15, Hw), P(aa, R_, 0), P(aa, R_ + 0.15, 0),
                         P(am, R_ + 0.5, 0.8), P(am, R_ + 0.6, 1.6), P(am, R_ + 0.45, 2.4)])
                beam('lina', P(am, R_ + 0.55, 1.9), P(aa, R_ + 0.1, 2.3), 0.1)
        # roof panel
        rr_ = R_ + 0.7
        hull(m, [P(a0, rr_, Hw - 0.4), P(a1, rr_, Hw - 0.4), (0, 0, Ht), P(a0, rr_, Hw - 0.65), P(a1, rr_, Hw - 0.65),
                 (0, 0, Ht - 0.3)])
        # valance
        q0, q1 = P(a0, rr_ + 0.02, 0), P(a1, rr_ + 0.02, 0)
        mid = (a0 + a1) / 2
        scallops(q0[:2], q1[:2], 2, Hw - 0.42, 0.9, b if i % 2 == 0 else a, a if i % 2 == 0 else b,
                 (math.cos(mid), math.sin(mid)))
        # guy rope from the roof edge
        if i % 2 == 0:
            beam('lina', P(a0, rr_, Hw - 0.5), P(a0, rr_ + 4.2, 0.1), 0.08)
            beam('drewno', P(a0, rr_ + 4.2, -0.2), P(a0, rr_ + 4.25, 0.5), 0.18)
    # crown: pole, cap, pennant
    beam('drewno', (0, 0, Ht - 1.0), (0, 0, Ht + 3.2), 0.3)
    cyl('zloto_c', (0, 0, Ht + 3.1), 0.3, 0.45, 6, 0.0)
    hull('sztandar', [(0.15, 0, Ht + 2.9), (0.15, 0, Ht + 1.8), (3.2, 0.3, Ht + 2.5), (0.15, 0.06, Ht + 2.9),
                      (0.15, 0.06, Ht + 1.8)])
    # front awning (stolen market awning) on two poles
    y0, y1 = -R_ + 0.4, -R_ - 4.2
    hw = 3.6
    ns = 7
    for i in range(ns):
        x0 = -hw + 2 * hw * i / ns
        x1 = -hw + 2 * hw * (i + 1) / ns
        hull(b if i % 2 == 0 else a, [(x0, y0, Hw + 0.6), (x1, y0, Hw + 0.6), (x0, y1, Hw - 0.5), (x1, y1, Hw - 0.5),
                                      (x0, y0, Hw + 0.45), (x1, y0, Hw + 0.45), (x0, y1, Hw - 0.65), (x1, y1, Hw - 0.65)])
    scallops((-hw, y1 - 0.02), (hw, y1 - 0.02), ns, Hw - 0.55, 0.8, a, b, (0, -1))
    for sx in (-1, 1):
        beam('drewno', (sx * (hw - 0.2), y1 + 0.2, 0), (sx * (hw - 0.2), y1 + 0.2, Hw - 0.3), 0.32)
        beam('lina', (sx * (hw - 0.2), y1 + 0.2, Hw - 0.5), (sx * (hw + 2.0), y1 - 1.6, 0.1), 0.08)
    beam('drewno', (-hw - 0.2, y1 + 0.2, Hw - 0.45), (hw + 0.2, y1 + 0.2, Hw - 0.45), 0.26)
    # hanging lantern on the awning beam
    lantern((1.4, y1 + 0.2, Hw - 2.3), 1.0, True, 1.3)
    # sacking patches on two wall panels
    for i, (u0, zz) in enumerate(((0.9, 2.6), (2.7, 4.2))):
        an = angs[u0 and int(u0 * 3)] + 0.12
        box('lata', P(an, R_ + 0.06, zz), (1.4, 0.1, 1.2), (0, 0, an + math.pi / 2))
    # chief's seat + rug inside the door (seen through)
    boxr('dywan', -2.2, 2.2, -4.8, 0.5, 0.0, 0.08)


def market_awning(L=8.0, D=4.5, h0=6.0, h1=4.4, stripes='nieb', ns=8):
    """Stolen market stall canopy. Local: along X, back at y=0 (high), front at y=-D (low)."""
    a, b = STRIPES[stripes]
    for i in range(ns):
        x0 = -L / 2 + L * i / ns
        x1 = -L / 2 + L * (i + 1) / ns
        hull(a if i % 2 == 0 else b, [(x0, 0, h0), (x1, 0, h0), (x0, -D, h1), (x1, -D, h1),
                                      (x0, 0, h0 - 0.15), (x1, 0, h0 - 0.15), (x0, -D, h1 - 0.15), (x1, -D, h1 - 0.15)])
    scallops((-L / 2, -D - 0.02), (L / 2, -D - 0.02), ns, h1 - 0.1, 0.75, a, b, (0, -1))
    for sx in (-1, 1):
        beam('drewno', (sx * (L / 2 - 0.2), -D + 0.2, 0), (sx * (L / 2 - 0.2), -D + 0.2, h1), 0.3)
        beam('drewno', (sx * (L / 2 - 0.2), -0.2, 0), (sx * (L / 2 - 0.2), -0.2, h0), 0.3)
    beam('drewno', (-L / 2, -D + 0.2, h1 - 0.1), (L / 2, -D + 0.2, h1 - 0.1), 0.25)


# ---------------------------------------------------------------- elements
def palisade():
    global G
    G = 'palisada'
    rr = random.Random(11)
    FY = -18.0          # front line (gate at x 1.6..12.4)
    # path: left side (back -> front), front with the gate gap, right side (front -> back)
    path = [(-53.5, 40.0), (-55.5, 24.0), (-56.5, 6.0), (-55.0, -9.0), (-50.5, -15.5), (-38.0, -18.6), (-20.0, -18.2),
            (2.6, FY)], \
           [(11.4, FY), (24.0, -18.4), (40.0, -17.6), (50.5, -15.0), (55.5, -6.0), (56.5, 12.0), (55.5, 26.0),
            (54.0, 40.0)]
    breach = lambda p: p.x > 50 and 1.0 < p.y < 9.5  # noqa: E731  east breach (fallen stakes)
    for seg in path:
        pts = [Vector((x, y, 0)) for x, y in seg]
        total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
        n = int(total / 1.1)
        samples = []
        for k in range(n + 1):
            d = total * k / n
            for i in range(len(pts) - 1):
                L = (pts[i + 1] - pts[i]).length
                if d <= L + 1e-6:
                    samples.append(pts[i].lerp(pts[i + 1], d / L))
                    break
                d -= L
        for p in samples:
            if breach(p):
                continue
            near_gate = min(abs(p.x - 2.6), abs(p.x - 11.4)) < 3 and p.y < FY + 1
            front = p.y < FY + 2.5 and abs(p.x) < 49.0
            h = (rr.uniform(4.6, 5.8) if front else rr.uniform(6.2, 7.6)) + (1.2 if near_gate else 0)
            if rr.random() < 0.07:
                h *= 0.62  # broken stake
            r = rr.uniform(0.42, 0.56)
            lean = Vector((rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), 0))
            top = p + lean + Vector((0, 0, h))
            limb('kora', p + Vector((0, 0, -0.4)), top, r, r * 0.92, 5)
            tip = top + (top - p).normalized() * 1.25
            limb('sloj', top - (top - p).normalized() * 0.05, tip, r * 0.92, 0.0, 5)
        # two lashed rails on the inside (broken off at the breach)
        for zz0 in (1.6, 4.4):
            for i in range(len(seg) - 1):
                zz = zz0 if zz0 < 3 or (seg[i][1] > FY + 2 or seg[i + 1][1] > FY + 2) else 3.6
                a = Vector((*seg[i], zz))
                b = Vector((*seg[i + 1], zz))
                nrm = Vector((-(b - a).y, (b - a).x, 0)).normalized()
                ins = nrm if nrm.dot(Vector((0, 10, 0)) - (a + b) / 2) > 0 else -nrm
                if a.x > 50 and b.x > 50 and (min(a.y, b.y) < 9.5 < max(a.y, b.y) or min(a.y, b.y) < 1 < max(a.y, b.y)):
                    # split around the breach
                    for (pa, pb) in ((a, a.lerp(b, (1.0 - a.y) / (b.y - a.y) if b.y != a.y else 0)),
                                     (a.lerp(b, (9.5 - a.y) / (b.y - a.y)), b)):
                        if (pb - pa).length > 0.5:
                            beam('deski', pa + ins * 0.62, pb + ins * 0.62, 0.34, 0.5)
                    continue
                beam('deski', a + ins * 0.62, b + ins * 0.62, 0.34, 0.5)
    # the breach: three stakes knocked flat outward, one leaning
    for k, (y, ang) in enumerate(((2.4, 0.25), (5.0, -0.15), (7.6, 0.4))):
        base = Vector((56.3, y, 0.5))
        tipp = base + Vector((6.4 * math.cos(ang), 6.4 * math.sin(ang), 0.2))
        limb('kora', base, tipp, 0.5, 0.46, 5)
        limb('sloj', tipp, tipp + (tipp - base).normalized() * 1.2, 0.46, 0.0, 5)
    limb('kora', (56.2, 9.0, -0.4), (59.5, 9.8, 5.0), 0.5, 0.46, 5)
    limb('sloj', (59.5, 9.8, 5.0), (60.1, 9.95, 6.0), 0.46, 0.0, 5)
    # patches: a wagon board and a striped canvas over gaps on the front
    box('woz_farba', (-30.5, -18.9, 2.4), (3.4, 0.25, 1.3), (0, 0.06, 0.05))
    box('deski', (-30.2, -18.9, 3.7), (3.0, 0.25, 0.9), (0, -0.08, 0.05))
    for i in range(5):
        box('p_czerw' if i % 2 == 0 else 'p_krem', (-14.6 + i * 0.85, -18.95, 2.6), (0.85, 0.12, 3.4),
            (0.04 * (i % 3), 0, 0))
    beam('lina', (-14.9, -19.0, 4.3), (-10.9, -19.0, 4.3), 0.1)
    for i in range(5):
        box('p_nieb' if i % 2 == 0 else 'p_krem', (31.0 + i * 0.85, -18.35, 2.8), (0.85, 0.12, 3.2),
            (0.04 * (i % 3), 0, 0))
    beam('lina', (30.7, -18.4, 4.4), (34.7, -18.4, 4.4), 0.1)


def gate():
    global G
    G = 'brama'
    for x in (1.6, 12.4):
        limb('kora', (x, -13.0, -0.5), (x, -13.0, 11.0), 0.8, 0.7, 6)
        limb('sloj', (x, -13.0, 11.0), (x, -13.0, 12.6), 0.7, 0.0, 6)
        for zz in (2.5, 8.0):
            cyl('lina', (x, -13.0, zz), 0.86, 0.5, 6)
    beam('drewno', (0.4, -13.0, 9.6), (13.6, -13.0, 9.6), 0.7, 0.9)
    beam('drewno', (1.6, -13.0, 6.8), (4.4, -13.0, 9.5), 0.45)
    beam('drewno', (12.4, -13.0, 6.8), (9.6, -13.0, 9.5), 0.45)
    # rag banner: bandit mark (crossed daggers made of two bars) on a dark red rag with a torn hem
    hull('sztandar', [(5.2, -13.55, 9.2), (8.8, -13.55, 9.2), (5.2, -13.55, 5.6), (8.8, -13.55, 5.9), (7.0, -13.55, 5.2),
                      (5.2, -13.45, 9.2), (8.8, -13.45, 9.2), (5.2, -13.45, 5.6), (8.8, -13.45, 5.9)])
    for s in (-1, 1):
        box('znak', (7.0, -13.62, 7.3), (0.32, 0.06, 2.8), (0, s * 0.62, 0))
    box('znak', (7.0, -13.64, 7.3), (0.9, 0.06, 0.9), (0, 0.785, 0))
    # open doors (stake-and-plank), swung inward
    for hx, sgn in ((2.6, 1), (11.4, -1)):
        ang = sgn * math.radians(70)
        with place((hx, -12.6, 0), rz=ang):
            for k in range(5):
                u = sgn * (0.45 + k * 0.85)
                limb('kora', (u, 0, 0.1), (u, 0, 6.6 + 0.3 * (k % 2)), 0.38, 0.36, 5)
                limb('sloj', (u, 0, 6.6 + 0.3 * (k % 2)), (u, 0, 7.5 + 0.3 * (k % 2)), 0.36, 0.0, 5)
            for zz in (1.2, 4.8):
                beam('deski', (sgn * 0.1, 0.42, zz), (sgn * 4.3, 0.42, zz), 0.25, 0.55)
            beam('deski', (sgn * 0.3, 0.42, 1.2), (sgn * 4.1, 0.42, 4.8), 0.25, 0.45)
    lantern((7.0, -13.7, 4.3), 1.0, True, 4.0)
    torch((0.0, -14.4, 0.0), 6.0)
    torch((14.0, -14.4, 0.0), 6.0)


def dead_tree_lookout():
    global G
    G = 'czatownia'
    tx, ty = -24.5, -18.5
    rr = random.Random(5)
    # gnarled trunk: tapered segments with a slight wander, flared roots
    pts = [Vector((tx, ty, -0.5)), Vector((tx + 0.4, ty + 0.2, 5)), Vector((tx - 0.2, ty + 0.5, 10.5)),
           Vector((tx + 0.3, ty + 0.1, 15.5)), Vector((tx + 1.2, ty - 0.3, 20.5)), Vector((tx + 2.0, ty - 0.6, 24.0))]
    rads = [1.7, 1.35, 1.15, 0.95, 0.6, 0.25]
    for i in range(len(pts) - 1):
        limb('martwe', pts[i], pts[i + 1] + (pts[i + 1] - pts[i]).normalized() * 0.3, rads[i], rads[i + 1], 7)
    for k in range(5):
        an = k * 2 * math.pi / 5 + 0.4
        limb('martwe2', (tx, ty, 1.4), (tx + 3.2 * math.cos(an), ty + 3.2 * math.sin(an), -0.3), 0.8, 0.2, 5)
    # bare branches above the platform and below
    br = [((tx + 0.2, ty + 0.3, 12.0), (tx - 4.5, ty + 1.5, 15.0), 0.5), ((tx + 0.3, ty, 18.5), (tx - 3.5, ty - 2.5, 23.5), 0.42),
          ((tx + 0.8, ty, 19.5), (tx + 4.8, ty + 2.5, 23.0), 0.4), ((tx - 4.5, ty + 1.5, 15.0), (tx - 6.5, ty + 1.0, 17.8), 0.25),
          ((tx - 3.5, ty - 2.5, 23.5), (tx - 4.0, ty - 4.2, 25.5), 0.2), ((tx + 4.8, ty + 2.5, 23.0), (tx + 6.5, ty + 2.0, 25.0), 0.2),
          ((tx, ty + 0.4, 8.0), (tx + 4.0, ty + 3.0, 10.5), 0.42), ((tx + 4.0, ty + 3.0, 10.5), (tx + 5.2, ty + 4.5, 12.6), 0.22)]
    for a, b, r in br:
        limb('martwe', a, b, r, r * 0.45, 5)
    # platform at 14
    pz = 14.0
    px, py = tx + 0.6, ty + 0.2
    for k in range(7):
        y = py - 3.0 + k * 1.0
        box('deski', (px + rr.uniform(-0.15, 0.15), y, pz), (6.6 + rr.uniform(-0.4, 0.4), 0.92, 0.3), (0, 0, rr.uniform(-0.03, 0.03)))
    for s in (-1, 1):
        beam('belki', (px + s * 2.8, py - 3.6, pz - 0.4), (px + s * 2.8, py + 3.6, pz - 0.4), 0.5)
        beam('belki', (px + s * 2.8, py - 2.0, pz - 0.5), (tx + s * 0.6, ty, pz - 4.5), 0.35)  # braces to the trunk
    # posts and rails, front (-Y) side railing of crooked branches
    for cx, cy in ((px - 3.0, py - 3.2), (px + 3.0, py - 3.2), (px - 3.0, py + 3.2), (px + 3.0, py + 3.2)):
        limb('kora', (cx, cy, pz - 0.2), (cx, cy, pz + 3.4), 0.22, 0.2, 5)
    for (ax, ay), (bx, by) in (((px - 3.0, py - 3.2), (px + 3.0, py - 3.2)), ((px - 3.0, py - 3.2), (px - 3.0, py + 3.2)),
                               ((px + 3.0, py - 3.2), (px + 3.0, py + 3.2))):
        for zz in (1.4, 2.9):
            beam('kora', (ax, ay, pz + zz), (bx, by, pz + zz + 0.12), 0.2)
    # striped canvas roof stolen from a stall
    for i in range(6):
        x0 = px - 3.4 + 6.8 * i / 6
        x1 = px - 3.4 + 6.8 * (i + 1) / 6
        hull('p_musz' if i % 2 == 0 else 'p_krem', [(x0, py + 3.4, pz + 5.0), (x1, py + 3.4, pz + 5.0), (x0, py - 3.6, pz + 3.9),
                                                    (x1, py - 3.6, pz + 3.9), (x0, py + 3.4, pz + 4.86), (x1, py + 3.4, pz + 4.86),
                                                    (x0, py - 3.6, pz + 3.76), (x1, py - 3.6, pz + 3.76)])
    scallops((px - 3.4, py - 3.62), (px + 3.4, py - 3.62), 6, pz + 3.8, 0.7, 'p_musz', 'p_krem', (0, -1))
    for cx in (px - 3.0, px + 3.0):
        limb('kora', (cx, py + 3.2, pz + 3.4), (cx, py + 3.2, pz + 4.9), 0.2, 0.2, 5)
        limb('kora', (cx, py - 3.2, pz + 3.4), (cx, py - 3.2, pz + 3.9), 0.2, 0.2, 5)
    # ladder up the trunk on the camp side
    lx, ly = px + 1.2, py + 3.6
    for s in (-0.7, 0.7):
        beam('deski', (lx + s, ly + 2.0, 0), (lx + s, ly + 0.1, pz), 0.25)
    for k in range(12):
        t = (k + 0.5) / 12
        beam('deski', (lx - 0.8, ly + 2.0 - 1.9 * t, pz * t), (lx + 0.8, ly + 2.0 - 1.9 * t, pz * t), 0.2)
    # lantern and a horn hung on the rail, a coiled rope
    lantern((px + 2.6, py - 3.5, pz + 2.6), 0.9, True, 0.6)
    limb('sloj', (px - 1.6, py - 3.35, pz + 2.6), (px - 0.4, py - 3.5, pz + 2.3), 0.12, 0.32, 6)
    cyl('lina', (px - 1.6, py + 1.8, pz + 0.15), 0.7, 0.35, 7, None)
    # sitting log for the watchman + bow leaning
    box('deski', (px, py + 1.6, pz + 0.7), (2.4, 0.9, 0.9))


def wagon():
    """Overturned merchant wagon on the road shoulder, open bed facing the road (-Y)."""
    global G
    G = 'woz'
    with place((-12.5, -21.5, 2.6), rz=0.12, rx=-(math.pi / 2 - 0.08)):
        # local upright wagon: bed x -5.2..5.2, y -2.5..2.5, floor at z=0 (raised later by the rotation)
        boxr('deski', -5.2, 5.2, -2.5, 2.5, -0.3, 0.0)
        for sy in (-1, 1):
            for k in range(3):
                boxr('woz_farba' if k != 1 else 'deski', -5.2, 5.2, sy * 2.5 - 0.12, sy * 2.5 + 0.12, 0.05 + k * 0.75, 0.75 + k * 0.75)
            for xx in (-5.0, -1.7, 1.7, 5.0):
                boxr('belki', xx - 0.22, xx + 0.22, sy * 2.62 - 0.15, sy * 2.62 + 0.15, -0.3, 2.4)
        boxr('deski', 5.0, 5.3, -2.5, 2.5, 0.0, 2.2)    # front board
        boxr('belki', -5.4, -5.1, -2.6, 2.6, 1.4, 1.8)   # tailboard bar (tailboard gone)
        # chassis underneath (faces the camp after the tip-over)
        for xx in (-3.4, 3.4):
            boxr('belki', xx - 0.3, xx + 0.3, -3.2, 3.2, -1.0, -0.4)   # axles
        boxr('belki', -5.0, 5.0, -0.35, 0.35, -0.8, -0.3)
        beam('belki', (5.0, 0, -0.6), (9.6, 0.4, -0.2), 0.4)   # draw pole
        beam('belki', (9.6, -1.3, -0.2), (9.6, 1.5, -0.2), 0.3)
        # three of the four wheels on (upper two stick into the air)
        for xx, sy in ((-3.4, -1), (3.4, -1)):
            wheel((xx, sy * 3.25, -0.7), 2.0, (math.pi / 2, 0, 0))
        # canvas bows: two still standing with the torn cover, one snapped
        for xx in (1.2, 3.8):
            hp = []
            for k in range(7):
                a = math.pi * k / 6
                hp.append((2.5 * math.cos(a), 2.3 + 2.6 * math.sin(a)))
            for k in range(6):
                beam('drewno', (xx, hp[k][0], hp[k][1]), (xx, hp[k + 1][0], hp[k + 1][1]), 0.22)
        for k in range(6):
            a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
            x1 = 4.0 if k < 4 else 2.6
            hull('plotno', [(xx, 2.6 * math.cos(a), 2.3 + 2.7 * math.sin(a)) for xx in (0.2, x1) for a in (a0, a1)] +
                 [(xx, 2.45 * math.cos(a), 2.3 + 2.55 * math.sin(a)) for xx in (0.2, x1) for a in (a0, a1)])
        hull('plotno', [(0.2, -2.6, 2.3), (0.2, 2.6, 2.3), (-1.8, -2.4, 1.0), (-2.6, 1.8, 2.1), (0.2, 0.0, 4.9), (-1.2, 0.5, 3.2)])
        for sy in (-1, 1):
            beam('drewno', (-3.5, sy * 2.5, 2.4), (-3.5, sy * 1.6, 4.4), 0.22)
    # the 4th wheel lying flat by the road, the cover draped on the ground
    wheel((-3.4, -27.0, 0.3), 2.0, (0.12, 0, 0.3))
    hull('plotno', [(-17.0, -25.5, 0.0), (-8.5, -25.0, 0.0), (-9.5, -28.8, 0.0), (-16.0, -28.0, 0.0), (-12.0, -24.8, 0.7),
                    (-14.5, -26.0, 0.9), (-17.0, -25.5, 0.15), (-9.5, -28.8, 0.12)])
    hull('plotno', [(-16.0, -23.5, 0.5), (-11.0, -23.4, 0.6), (-16.4, -25.6, 0.0), (-10.6, -25.4, 0.0), (-13.0, -24.2, 1.8)])


def wheel(c, r, rot):
    M = mtx(c, rot)
    n = 10
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        pts = []
        for a in (a0, a1):
            for rr_ in (r, r - 0.32):
                for z in (-0.22, 0.22):
                    pts.append((rr_ * math.cos(a), rr_ * math.sin(a), z))
        hull('woz_kolo', pts, M)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        hull('deski', [(0.3 * math.cos(a) + dx, 0.3 * math.sin(a) + dy, dz) for dx, dy in ((0, 0),) for dz in (-0.1, 0.1)] +
             [((r - 0.3) * math.cos(a) + q * math.sin(a) * 0.12, (r - 0.3) * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)] +
             [(0.4 * math.cos(a) + q * math.sin(a) * 0.12, 0.4 * math.sin(a) - q * math.cos(a) * 0.12, dz)
              for q in (-1, 1) for dz in (-0.12, 0.12)], M)
    hull('metal', [(0.5 * math.cos(2 * math.pi * i / 6), 0.5 * math.sin(2 * math.pi * i / 6), z)
                   for i in range(6) for z in (-0.35, 0.35)], M)


def spilled_cargo():
    global G
    G = 'ladunek'
    rr = random.Random(21)
    # barrels: one standing, one on its side rolled onto the road, one broken open
    barrel((-19.5, -24.0, 0), 3.0)
    barrel((-7.0, -27.5, 1.1), 3.0, rot=(math.pi / 2, 0, 0.9))
    barrel((-21.5, -21.6, 0), 2.6)
    # crates, one burst with apples
    crate((-16.5, -27.6, 1.2), 2.4, 0.4)
    crate((-15.6, -29.6, 1.0), 2.0, -0.3, rot=(0.2, 0.15, -0.3))
    crate((-5.6, -23.6, 1.0), 2.0, 0.7)
    crate((-10.5, -30.0, 0.55), 2.2, rot=(math.pi / 2 - 0.25, 0, 0.5))
    # bolts of cloth: two lying, one unrolled across the road
    for (x, y, rz, m) in ((-12.2, -27.6, 0.3, 'sukno_f'), (-13.8, -29.2, -0.5, 'sukno_t')):
        cyl(m, (x, y, 0.55), 0.55, 3.4, 8, None, (math.pi / 2, 0, rz))
    cyl('sukno_s', (-8.0, -31.5, 0.55), 0.55, 3.2, 8, None, (math.pi / 2, 0, 1.4))
    hull('sukno_s', [(-8.4, -31.0, 0.02), (-8.4, -32.6, 0.02), (1.5, -33.4, 0.02), (1.5, -35.0, 0.02),
                     (-8.4, -31.0, 0.12), (-8.4, -32.6, 0.12), (1.5, -33.4, 0.08), (1.5, -35.0, 0.08)])
    # apples
    for k in range(34):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(0, 5.5) ** 0.8
        apple((-14.0 + math.cos(a) * d * 1.5, -28.4 + math.sin(a) * d * 0.8, 0.0))
    for k in range(8):
        apple((-16.5 + rr.uniform(-0.8, 0.8), -27.6 + rr.uniform(-0.8, 0.8), 2.4))
    for k in range(6):
        cyl('lisc', (-14.0 + rr.uniform(-4, 4), -28.4 + rr.uniform(-2, 2), 0.02), 0.3, 0.05, 4, None, (0, 0, rr.uniform(0, 3)))
    # sacks of flour / grain, one split
    sack((-18.2, -26.6, 0), 1.0, (0.3, 0, 0), 3)
    sack((-6.2, -25.8, 0), 0.9, (0, -0.4, 0.3), 4)
    hull('swieca', [(-5.0, -26.8, 0.0), (-3.2, -27.6, 0.0), (-4.6, -28.6, 0.0), (-4.3, -27.6, 0.4)])
    # cheval-de-frise of sharpened logs dragged half across the road
    with place((8.0, -27.5, 0), rz=-0.15):
        limb('kora', (-6.5, 0, 1.6), (6.5, 0, 1.6), 0.55, 0.5, 6)
        for k in range(6):
            x = -5.4 + k * 2.15
            s = 1 if k % 2 == 0 else -1
            limb('kora', (x, -s * 2.6, -0.1), (x, s * 2.6, 3.2), 0.28, 0.24, 5)
            limb('sloj', (x, s * 2.6, 3.2), (x, s * 3.25, 3.6), 0.24, 0.0, 5)
            limb('kora', (x + 0.5, s * 2.4, -0.1), (x + 0.5, -s * 2.4, 3.2), 0.28, 0.24, 5)
            limb('sloj', (x + 0.5, -s * 2.4, 3.2), (x + 0.5, -s * 3.05, 3.6), 0.24, 0.0, 5)
            cyl('lina', (x + 0.25, 0, 1.6), 0.62, 0.35, 6, None, (0, math.pi / 2, 0))


def chief_tent():
    global G
    G = 'namiot_herszta'
    TX, TY, RR = 0.0, 28.0, 8.2
    with place((TX, TY, 0)):
        pavilion(RR, 7.0, 17.0, 14, 'czerw')
    ay = TY - RR - 4.2           # front edge of the awning
    # chief's chest and seat under the awning: a carved chair on a plank dais with a rug
    boxr('deski', TX - 4.0, TX + 4.0, ay + 0.6, TY - RR + 0.2, 0, 0.5)
    boxr('dywan', TX - 3.2, TX + 3.2, ay - 1.6, TY - RR, 0.5, 0.58)
    boxr('dywan2', TX - 3.2, TX + 3.2, ay - 1.6, ay - 1.2, 0.5, 0.62)
    crate((TX - 2.6, ay + 2.0, 1.2), 1.4, 0.2, m='beczka')
    sx = TX + 1.4
    boxr('drewno', sx - 1.0, sx + 1.0, ay + 2.2, ay + 3.6, 0.5, 2.1)    # seat block
    boxr('drewno', sx - 1.0, sx + 1.0, ay + 3.4, ay + 3.8, 2.1, 5.0)    # tall backrest
    for s in (-1, 1):
        cyl('zloto_c', (sx + s * 1.0, ay + 3.6, 5.0), 0.25, 0.5, 5, 0.0)
        boxr('drewno', sx + s * 1.0 - 0.2, sx + s * 1.0 + 0.2, ay + 2.2, ay + 3.6, 2.1, 3.0)   # arm rests
    boxr('dywan2', sx - 0.9, sx + 0.9, ay + 2.2, ay + 3.4, 2.1, 2.25)
    boxr('p_czerw', sx - 0.7, sx + 0.7, ay + 3.3, ay + 3.42, 2.6, 4.6)
    # two banner poles flanking the approach (bandit mark: crossed daggers on a dark red rag)
    for s in (-1, 1):
        px, py = TX + s * 6.5, ay - 2.5
        limb('kora', (px, py, -0.4), (px, py, 11.0), 0.32, 0.26, 6)
        limb('sloj', (px, py, 11.0), (px, py, 12.0), 0.26, 0.0, 6)
        beam('drewno', (px - 1.9, py, 10.3), (px + 1.9, py, 10.3), 0.25)
        hull('sztandar', [(px - 1.6, py - 0.05, 10.2), (px + 1.6, py - 0.05, 10.2), (px - 1.6, py - 0.05, 5.6),
                          (px + 1.6, py - 0.05, 5.9), (px, py - 0.05, 5.0), (px - 1.6, py + 0.05, 10.2),
                          (px + 1.6, py + 0.05, 10.2), (px - 1.6, py + 0.05, 5.6), (px + 1.6, py + 0.05, 5.9)])
        for t in (-1, 1):
            box('znak', (px, py - 0.12, 7.9), (0.3, 0.06, 2.6), (0, t * 0.62, 0))
        box('znak', (px, py - 0.14, 7.9), (0.8, 0.06, 0.8), (0, 0.785, 0))
        torch((px + s * 1.4, py - 0.6, 0.0), 5.5)


def wanted_board():
    global G
    G = 'tablica'
    with place((-8.2, 6.8, 0), rz=0.35):
        for sx in (-1.9, 1.9):
            limb('kora', (sx, 0, -0.4), (sx, 0, 6.0), 0.22, 0.2, 5)
        boxr('deski', -2.3, 2.3, -0.15, 0.15, 2.3, 5.6)
        for k in range(4):
            box('belki', (0, -0.18, 2.6 + k * 0.85), (4.6, 0.06, 0.05))
        hull('deski', [(-2.7, -0.6, 6.0), (2.7, -0.6, 6.0), (-2.7, 0.4, 6.4), (2.7, 0.4, 6.4),
                       (-2.7, -0.6, 5.85), (2.7, -0.6, 5.85), (-2.7, 0.4, 6.25), (2.7, 0.4, 6.25)])
        poster(-1.15, 4.05, 0.06, 'kapelusz')
        poster(1.15, 4.15, -0.08, 'broda')
        poster(0.05, 2.75, 0.04, 'opaska', small=True)


def poster(u, z, tilt, face, small=False):
    w, h = (1.7, 2.2) if not small else (1.5, 1.1)
    y = -0.2
    with place((u, y, z), ry=tilt):
        boxr('papier', -w / 2, w / 2, -0.04, 0.0, -h / 2, h / 2)
        if small:  # reward notice: ink lines + red seal
            for k in range(3):
                boxr('tusz', -0.55, 0.55 - 0.2 * (k % 2), -0.08, -0.04, 0.25 - k * 0.25, 0.33 - k * 0.25)
            cyl('pieczec', (0.45, -0.07, -0.35), 0.2, 0.05, 6, None, (math.pi / 2, 0, 0))
            return
        boxr('tusz', -0.62, 0.62, -0.08, -0.04, 0.78, 0.94)        # heading bar
        boxr('tusz', -0.5, 0.5, -0.08, -0.04, -0.82, -0.74)        # reward line
        boxr('tusz', -0.35, 0.35, -0.08, -0.04, -0.98, -0.92)
        cyl('pieczec', (0.55, -0.07, -0.78), 0.17, 0.05, 6, None, (math.pi / 2, 0, 0))
        # portrait: ink head outline (dark oval with a paper face inside), features in ink
        hull('tusz', [(0.48 * math.cos(a), dy, 0.05 + 0.6 * math.sin(a)) for a in [i * 2 * math.pi / 10 for i in range(10)]
                      for dy in (-0.05, -0.07)])
        hull('papier', [(0.38 * math.cos(a), dy, 0.03 + 0.5 * math.sin(a)) for a in [i * 2 * math.pi / 10 for i in range(10)]
                        for dy in (-0.07, -0.09)])
        for ex in (-0.15, 0.15):
            boxr('tusz', ex - 0.06, ex + 0.06, -0.11, -0.09, 0.14, 0.24)
        boxr('tusz', -0.05, 0.05, -0.11, -0.09, -0.08, 0.08)        # nose
        if face == 'kapelusz':   # wide-brimmed hat, thin moustache, scar line
            boxr('tusz', -0.7, 0.7, -0.11, -0.09, 0.5, 0.6)
            hull('tusz', [(-0.38, -0.1, 0.58), (0.38, -0.1, 0.58), (-0.28, -0.1, 0.84), (0.28, -0.1, 0.84),
                          (-0.38, -0.12, 0.58), (0.38, -0.12, 0.58), (-0.28, -0.12, 0.84), (0.28, -0.12, 0.84)])
            boxr('tusz', -0.24, 0.24, -0.11, -0.09, -0.2, -0.14)
            boxr('tusz', 0.2, 0.25, -0.11, -0.09, 0.0, 0.35, (0, 0.4, 0))
        elif face == 'broda':    # bald, bushy brows, big beard
            hull('tusz', [(-0.38, -0.1, -0.05), (0.38, -0.1, -0.05), (0.0, -0.1, -0.62), (-0.3, -0.1, -0.4), (0.3, -0.1, -0.4),
                          (-0.38, -0.12, -0.05), (0.38, -0.12, -0.05), (0.0, -0.12, -0.62)])
            for ex in (-0.15, 0.15):
                boxr('tusz', ex - 0.12, ex + 0.12, -0.11, -0.09, 0.29, 0.34)
            boxr('papier', -0.1, 0.1, -0.13, -0.11, -0.22, -0.16)  # mouth gap in the beard


def campfire():
    global G
    G = 'ognisko'
    cx, cy = 0.0, 1.0
    for k in range(9):
        a = k * 2 * math.pi / 9
        rock('kamien' if k % 3 else 'kamien2', (cx + 2.1 * math.cos(a), cy + 2.1 * math.sin(a), 0.25), (0.6, 0.5, 0.45), 40 + k, 9)
    cyl('popiol', (cx, cy, 0.0), 1.8, 0.12, 8)
    for k in range(5):
        a = k * 2 * math.pi / 5
        limb('drewno', (cx + 1.5 * math.cos(a), cy + 1.5 * math.sin(a), 0.1), (cx + 0.2 * math.cos(a), cy + 0.2 * math.sin(a), 1.6),
             0.24, 0.18, 5)
    flame((cx, cy, 0.3), 1.9)
    flame((cx + 0.5, cy + 0.3, 0.3), 1.2)
    flame((cx - 0.5, cy - 0.2, 0.3), 1.3)
    LIGHTS.append((tuple(XF @ Vector((cx, cy, 3.2))), 2600, (1.0, 0.5, 0.2)))
    # roasting spit: forked stakes + rod + a roast with a crank handle
    for sx in (-2.6, 2.6):
        limb('kora', (cx + sx, cy, -0.3), (cx + sx, cy, 3.2), 0.16, 0.14, 5)
        limb('kora', (cx + sx, cy, 3.0), (cx + sx * 1.12, cy, 3.9), 0.12, 0.1, 5)
        limb('kora', (cx + sx, cy, 3.0), (cx + sx * 0.9, cy, 3.9), 0.12, 0.1, 5)
    beam('metal', (cx - 3.2, cy, 3.35), (cx + 3.2, cy, 3.35), 0.12)
    beam('metal', (cx + 3.2, cy, 3.35), (cx + 3.2, cy, 2.6), 0.1)
    blob('pieczen', (cx, cy, 3.35), (1.4, 0.75, 0.7), 8, 12)
    blob('pieczen2', (cx - 0.8, cy, 3.5), (0.5, 0.5, 0.45), 9, 8)
    # log benches, a stump with a mug, bedrolls
    for (x, y, rz) in ((-4.6, 2.0, 1.4), (3.6, -3.0, 0.6), (4.4, 4.2, -0.6)):
        with place((x, y, 0.55), rz=rz):
            limb('kora', (-1.8, 0, 0), (1.8, 0, 0), 0.6, 0.55, 6)
            cyl('sloj', (-1.82, 0, 0), 0.5, 0.05, 6, None, (0, math.pi / 2, 0))
    cyl('kora', (-3.2, -2.8, 0), 0.6, 1.0, 6)
    cyl('metal', (-3.1, -2.8, 1.0), 0.22, 0.45, 6)
    cyl('kora', (-3.2, -2.8, 1.0), 0.5, 0.05, 6)
    for (x, y, rz, m) in ((-1.5, -6.5, 0.3, 'p_ziel'), (3.0, -8.2, -0.2, 'lata')):
        with place((x, y, 0), rz=rz):
            boxr(m, -1.0, 1.0, -2.3, 1.6, 0, 0.3)
            cyl(m, (-1.0, 1.6, 0.4), 0.45, 2.0, 7, None, (0, math.pi / 2, 0))


def tents():
    global G
    G = 'namioty'
    # west cluster around the second fire
    with place((-43.0, 3.0, 0), rz=0.1):
        ridge_tent(10.0, 7.6, 6.6, 'nieb', 9, 0.45)
        slope_patch('lata', -2.4, 0.38, 1.6, 1.3, -1, 7.6, 6.6)
        slope_patch('lata2', 1.8, 0.55, 1.2, 1.0, -1, 7.6, 6.6)
        slope_patch('p_czerw', -1.0, 0.45, 1.3, 1.2, 1, 7.6, 6.6)
    with place((-25.0, 11.0, 0), rz=math.pi + 0.5):
        ridge_tent(9.0, 7.0, 6.2, 'ziel', 8, 0.35)
        slope_patch('lata', 0.6, 0.4, 1.4, 1.4, -1, 7.0, 6.2)
        slope_patch('p_krem', -2.2, 0.3, 1.2, 1.0, 1, 7.0, 6.2)
    with place((-41.0, -9.5, 0), rz=0.75):
        ridge_tent(8.0, 6.6, 5.8, 'czerw', 7, 0.4)
        slope_patch('lata2', -1.2, 0.4, 1.4, 1.1, -1, 6.6, 5.8)
    # east cluster
    with place((42.0, 18.0, 0), rz=math.pi + 0.15):
        ridge_tent(10.0, 7.6, 6.6, 'musz', 9, 0.5)
        slope_patch('lata2', -1.6, 0.45, 1.8, 1.4, 1, 7.6, 6.6)
        slope_patch('p_nieb', 1.4, 0.3, 1.2, 1.1, -1, 7.6, 6.6)
    with place((38.0, 32.0, 0), rz=math.pi - 0.25):
        ridge_tent(9.0, 7.0, 6.2, 'nieb', 8, 0.4)
        slope_patch('lata', -1.0, 0.45, 1.4, 1.2, 1, 7.0, 6.2)
    with place((22.0, 33.0, 0), rz=-math.pi / 2 + 0.1):
        ridge_tent(8.0, 6.6, 5.8, 'ziel', 7, 0.35)
        slope_patch('p_czerw', 0.8, 0.4, 1.2, 1.1, -1, 6.6, 5.8)


def second_fire():
    """Small cooking fire of the west cluster: stones, embers, a pot on a hook, two log seats, bedrolls."""
    global G
    G = 'ognisko2'
    cx, cy = -33.0, 0.0
    for k in range(7):
        a = k * 2 * math.pi / 7
        rock('kamien' if k % 2 else 'kamien2', (cx + 1.5 * math.cos(a), cy + 1.5 * math.sin(a), 0.2), (0.45, 0.4, 0.38),
             70 + k, 8)
    cyl('popiol', (cx, cy, 0.0), 1.3, 0.1, 7)
    for k in range(4):
        a = k * 2 * math.pi / 4 + 0.4
        limb('drewno', (cx + 1.1 * math.cos(a), cy + 1.1 * math.sin(a), 0.1), (cx + 0.15 * math.cos(a),
             cy + 0.15 * math.sin(a), 1.1), 0.18, 0.14, 5)
    flame((cx, cy, 0.2), 1.2)
    LIGHTS.append((tuple(XF @ Vector((cx, cy, 2.4))), 900, (1.0, 0.5, 0.2)))
    limb('kora', (cx - 1.8, cy, -0.3), (cx - 1.8, cy, 3.4), 0.15, 0.13, 5)
    beam('kora', (cx - 1.8, cy, 3.3), (cx + 0.3, cy, 3.6), 0.14)
    beam('metal', (cx + 0.2, cy, 3.6), (cx + 0.2, cy, 2.4), 0.06)
    cyl('metal', (cx + 0.2, cy, 1.5), 0.65, 1.0, 7, 0.8)
    for (x, y, rz) in ((cx - 0.5, cy + 3.4, 0.2), (cx + 3.2, cy - 1.0, 1.7)):
        with place((x, y, 0.5), rz=rz):
            limb('kora', (-1.5, 0, 0), (1.5, 0, 0), 0.5, 0.48, 6)
    for (x, y, rz, m) in ((cx - 1.0, cy - 4.0, 0.1, 'p_nieb'), (cx + 2.0, cy - 4.6, -0.3, 'lata2')):
        with place((x, y, 0), rz=rz):
            boxr(m, -1.0, 1.0, -2.3, 1.6, 0, 0.3)
            cyl(m, (-1.0, 1.6, 0.4), 0.45, 2.0, 7, None, (0, math.pi / 2, 0))


def cage():
    global G
    G = 'klatka'
    with place((-9.0, -3.2, 0), rz=0.3):
        W, D, H = 5.6, 5.0, 6.4
        boxr('belki', -W / 2 - 0.5, W / 2 + 0.5, -D / 2 - 0.3, -D / 2 + 0.5, 0, 0.6)   # skids
        boxr('belki', -W / 2 - 0.5, W / 2 + 0.5, D / 2 - 0.5, D / 2 + 0.3, 0, 0.6)
        boxr('deski', -W / 2, W / 2, -D / 2, D / 2, 0.6, 1.0)
        for cx in (-W / 2, W / 2):
            for cy in (-D / 2, D / 2):
                boxr('drewno', cx - 0.35, cx + 0.35, cy - 0.35, cy + 0.35, 0.6, H + 0.4)
        for z in (1.0, H):
            for sy in (-1, 1):
                beam('drewno', (-W / 2, sy * D / 2, z), (W / 2, sy * D / 2, z), 0.4)
            for sx in (-1, 1):
                beam('drewno', (sx * W / 2, -D / 2, z), (sx * W / 2, D / 2, z), 0.4)
        rr = random.Random(9)
        # bars: front (-Y) has the door between x -0.9..1.3
        for side in range(4):
            n = 6 if side else 4
            for k in range(1, n):
                t = k / n
                if side < 2:
                    sy = -1 if side == 0 else 1
                    p = (-W / 2 + W * t, sy * D / 2, 0)
                else:
                    sx = -1 if side == 2 else 1
                    p = (sx * W / 2, -D / 2 + D * t, 0)
                lx = rr.uniform(-0.08, 0.08)
                limb('kora', (p[0] + lx, p[1], 1.0), (p[0] - lx, p[1], H), 0.17, 0.15, 5)
                cyl('lina', (p[0], p[1], H - 0.5), 0.21, 0.22, 5)
        # roof planks with a sagging tarp
        for k in range(5):
            box('deski', (-W / 2 + 0.5 + k * 1.15, 0, H + 0.45), (1.05, D + 1.0, 0.25), (0, 0, rr.uniform(-0.04, 0.04)))
        # door (right half of the front): frame, diagonal brace, chain + padlock
        beam('drewno', (0.4, -D / 2 - 0.35, 1.8), (2.4, -D / 2 - 0.35, 5.4), 0.25)
        for zz in (1.6, 5.4):
            beam('drewno', (0.1, -D / 2 - 0.3, zz), (2.7, -D / 2 - 0.3, zz), 0.3)
        box('metal', (2.55, -D / 2 - 0.55, 3.2), (0.6, 0.3, 0.7))
        cyl('stal', (2.55, -D / 2 - 0.55, 3.55), 0.22, 0.1, 6, None, (math.pi / 2, 0, 0))
        for k in range(4):
            box('stal', (2.62 + 0.02 * k, -D / 2 - 0.45, 3.9 + 0.32 * k), (0.12, 0.22, 0.3), (0.0, 0.5 * (k % 2), 0))
        # inside: straw, a bucket, the merchant gripping the bars
        boxr('p_musz', -W / 2 + 0.3, W / 2 - 1.2, 0.0, D / 2 - 0.3, 1.0, 1.15)
        cyl('beczka', (2.0, 1.4, 1.0), 0.45, 0.8, 7, 0.55)
        merchant((-0.7, -1.35, 1.0))
    beam('metal', (-10.9, -6.4, 6.7), (-11.8, -7.6, 6.7), 0.14)
    beam('metal', (-10.9, -6.4, 5.9), (-11.4, -7.1, 6.7), 0.1)
    lantern((-11.8, -7.6, 5.3), 0.8, True, 0.7)
    LIGHTS.append((tuple(XF @ Vector((-8.0, -8.0, 4.6))), 120, (1.0, 0.7, 0.4)))  # render: lantern spill onto the captive


def merchant(c):
    """Captured merchant, ~5 studs tall, facing -Y, hands on the bars, worried brows (unhurt)."""
    x, y, z = c
    with place((x, y, z)):
        # legs and shoes
        for x0, x1 in ((-0.55, -0.1), (0.1, 0.55)):
            boxr('kupiec_spodnie', x0, x1, -0.25, 0.25, 0.3, 2.0)
            boxr('but', x0 - 0.04, x1 + 0.04, -0.45, 0.3, 0.0, 0.42)
        # long coat over a golden tunic, a belt with an empty purse
        hull('kupiec_plaszcz', [(-0.78, -0.42, 1.2), (0.78, -0.42, 1.2), (-0.78, 0.42, 1.2), (0.78, 0.42, 1.2),
                                (-0.72, -0.38, 3.75), (0.72, -0.38, 3.75), (-0.72, 0.38, 3.75), (0.72, 0.38, 3.75)])
        boxr('kupiec_kaftan', -0.36, 0.36, -0.45, -0.38, 1.6, 3.7)
        boxr('but', -0.8, 0.8, -0.46, 0.44, 2.2, 2.45)
        box('zloto_c', (0, -0.48, 2.32), (0.3, 0.06, 0.25))
        boxr('worek', 0.45, 0.8, -0.55, -0.3, 1.7, 2.25)
        boxr('kupiec_plaszcz', -0.82, 0.82, -0.44, 0.44, 3.55, 3.85)  # collar / shoulders
        # arms raised to the bars (hands at the front bars)
        for s in (-1, 1):
            beam('kupiec_plaszcz', (s * 0.85, 0, 3.6), (s * 0.95, -1.0, 3.2), 0.42)
            beam('kupiec_plaszcz', (s * 0.95, -1.0, 3.2), (s * 0.75, -1.45, 3.75), 0.38)
            box('skora', (s * 0.73, -1.55, 3.85), (0.32, 0.3, 0.38))
        # head
        hull('skora', [(sx * 0.48, sy * 0.45, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (3.9, 4.75)] +
             [(sx * 0.38, sy * 0.35, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (3.8, 4.85)])
        box('skora', (0, -0.5, 4.22), (0.18, 0.18, 0.22))           # nose
        # face: eyes, worried brows (inner ends raised), small open mouth, short beard
        for s in (-1, 1):
            box('oczy', (s * 0.2, -0.47, 4.38), (0.12, 0.04, 0.14))
            box('broda', (s * 0.21, -0.48, 4.6), (0.28, 0.05, 0.07), (0, s * 0.45, 0))
        box('oczy', (0, -0.47, 4.0), (0.18, 0.04, 0.1))
        hull('broda', [(-0.5, -0.47, 4.05), (0.5, -0.47, 4.05), (-0.42, -0.47, 3.72), (0.42, -0.47, 3.72), (0, -0.5, 3.45),
                       (-0.5, -0.3, 4.05), (0.5, -0.3, 4.05), (0, -0.3, 3.5)])
        box('skora', (0, -0.52, 3.98), (0.32, 0.04, 0.16))
        box('oczy', (0, -0.55, 3.98), (0.16, 0.03, 0.08))
        # merchant's cap with a feather
        cyl('kupiec_czapka', (0, 0, 4.75), 0.62, 0.32, 8, 0.66)
        cyl('kupiec_czapka', (0.05, 0.05, 5.05), 0.5, 0.4, 8, 0.25)
        hull('pioro', [(0.5, 0.1, 5.0), (0.55, 0.2, 5.0), (1.3, 0.7, 5.95), (1.0, 0.5, 5.7), (0.6, 0.1, 5.2)])


def loot_pile():
    global G
    G = 'lupy'
    cx, cy = 11.5, 6.5
    rr = random.Random(31)
    # chests: one open with gold, one closed, small casket
    chest((cx - 1.0, cy + 1.2, 0), 0.25, open_=True)
    chest((cx + 2.4, cy + 2.4, 0), -0.4)
    chest((cx + 2.8, cy + 2.6, 2.0), 0.1, s=0.7)
    # sacks
    for k, (x, y, s) in enumerate(((cx + 3.4, cy - 0.6, 1.0), (cx + 4.4, cy + 0.8, 0.9), (cx - 3.0, cy + 2.8, 1.1),
                                   (cx + 1.6, cy - 1.8, 0.75))):
        sack((x, y, 0), s, (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), rr.uniform(0, 3)), 50 + k)
    # gold candlesticks, a goblet, a platter
    for (x, y, h) in ((cx + 0.8, cy - 0.6, 2.4), (cx - 2.6, cy - 0.6, 2.0), (cx + 1.6, cy + 3.8, 3.0)):
        cyl('zloto', (x, y, 0), 0.45, 0.15, 6, 0.3)
        cyl('zloto', (x, y, 0.15), 0.12, h - 0.3, 6)
        cyl('zloto', (x, y, h - 0.25), 0.32, 0.18, 6, 0.38)
        cyl('swieca', (x, y, h - 0.1), 0.13, 0.7, 6)
        flame((x, y, h + 0.6), 0.25)
    cyl('zloto', (cx - 1.5, cy - 1.6, 0), 0.25, 0.1, 6, 0.1)
    cyl('zloto', (cx - 1.5, cy - 1.6, 0.1), 0.08, 0.4, 5)
    cyl('zloto', (cx - 1.5, cy - 1.6, 0.5), 0.12, 0.5, 6, 0.32)
    cyl('zloto_c', (cx + 0.2, cy - 2.4, 0.05), 0.9, 0.1, 8, 0.75, (0.25, 0, 0))
    # coin heaps and scattered coins
    coin_heap((cx - 0.2, cy - 0.4, 0), 1.0, 0.55)
    for k in range(10):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(1.2, 3.4)
        cyl('zloto', (cx - 0.5 + math.cos(a) * d, cy - 0.3 + math.sin(a) * d, 0.02), 0.2, 0.06, 6)
    # rolled rug leaning on the pile, a second unrolled under it
    cyl('dywan', (cx - 4.2, cy + 0.2, 0.2), 0.6, 4.8, 8, None, (math.radians(62), 0, 0.5))
    cyl('dywan2', (cx - 4.2, cy + 0.2, 0.2), 0.62, 0.3, 8, None, (math.radians(62), 0, 0.5))
    boxr('dywan', cx - 3.2, cx + 3.6, cy - 2.6, cy + 3.6, 0.0, 0.06)
    boxr('dywan2', cx - 3.2, cx + 3.6, cy - 2.6, cy - 2.2, 0.0, 0.08)
    boxr('dywan2', cx - 3.2, cx + 3.6, cy + 3.2, cy + 3.6, 0.0, 0.08)
    # a gilded mirror frame leaning against the chest
    with place((cx - 1.3, cy + 3.2, 0), rz=0.3, rx=-0.25):
        boxr('zloto', -0.9, 0.9, -0.1, 0.1, 0.0, 2.6)
        boxr('stal', -0.7, 0.7, -0.14, -0.1, 0.2, 2.4)


def chest(c, rz, open_=False, s=1.0):
    with place(c, rz=rz):
        W, D, H = 2.6 * s, 1.6 * s, 1.3 * s
        boxr('beczka', -W / 2, W / 2, -D / 2, D / 2, 0, H)
        for sx in (-1, 0, 1):
            boxr('obrecz', sx * (W / 2 - 0.25 * s) - 0.12 * s, sx * (W / 2 - 0.25 * s) + 0.12 * s, -D / 2 - 0.05, D / 2 + 0.05, 0, H + 0.02)
        if open_:
            # lid tipped open backwards, gold heaped inside
            with place((0, D / 2, H), rx=-1.9):
                boxr('beczka', -W / 2, W / 2, 0, D, -0.05, 0.4 * s)
                boxr('obrecz', -0.15, 0.15, 0, D + 0.05, -0.08, 0.45 * s)
            hull('zloto', [(-W / 2 + 0.2, -D / 2 + 0.2, H - 0.2), (W / 2 - 0.2, -D / 2 + 0.2, H - 0.2),
                           (-W / 2 + 0.2, D / 2 - 0.2, H - 0.2), (W / 2 - 0.2, D / 2 - 0.2, H - 0.2),
                           (-0.3, 0, H + 0.6), (0.4, 0.1, H + 0.5)])
            cyl('zloto', (0.9 * s, -D / 2 - 0.4, 0.0), 0.5, 0.25, 6, 0.1)
        else:
            hull('beczka', [(sx * W / 2, sy * D / 2, H) for sx in (-1, 1) for sy in (-1, 1)] +
                 [(sx * W / 2, sy * D * 0.3, H + 0.5 * s) for sx in (-1, 1) for sy in (-1, 1)])
            box('zloto_c', (0, -D / 2 - 0.05, H - 0.1), (0.35 * s, 0.1, 0.4 * s))


def stall():
    """Stolen market stall used as a lean-to: striped awning, crates of goods, bolts of cloth."""
    global G
    G = 'stragan'
    with place((50.0, -6.0, 0), rz=-math.pi / 2 + 0.05):
        market_awning(9.0, 4.6, 6.2, 4.6, 'nieb', 9)
        # counter made of planks over two barrels
        barrel((-3.2, -2.8, 0), 2.6)
        barrel((3.2, -2.8, 0), 2.6)
        boxr('deski', -4.2, 4.2, -3.6, -2.0, 2.6, 2.9)
        # bolts of cloth on the counter and stacked behind
        for k, m in enumerate(('sukno_f', 'sukno_t', 'sukno_s', 'p_czerw')):
            cyl(m, (-2.6 + k * 1.5, -2.8, 3.45), 0.5, 1.4, 8, None, (math.pi / 2, 0, 0))
        for k, m in enumerate(('sukno_s', 'sukno_f', 'sukno_t')):
            cyl(m, (-2.0, -0.6 - k * 1.1, 0.55), 0.55, 3.0, 8, None, (0, math.pi / 2, 0))
        crate((2.6, -0.8, 1.2), 2.4, 0.1)
        crate((2.4, -0.8, 3.4), 2.0, -0.2)
        crate((-3.4, -0.9, 1.0), 2.0, 0.3)


def weapon_rack():
    global G
    G = 'stojak'
    with place((15.5, -9.5, 0), rz=0.05):
        for sx in (-2.6, 2.6):
            beam('drewno', (sx, -0.8, 0), (sx, 0, 4.2), 0.3)
            beam('drewno', (sx, 0.8, 0), (sx, 0, 4.2), 0.3)
        beam('drewno', (-2.9, 0, 4.0), (2.9, 0, 4.0), 0.3)
        beam('drewno', (-2.7, -0.5, 1.4), (2.7, -0.5, 1.4), 0.25)
        for k in range(4):     # spears
            x = -2.0 + k * 1.2
            beam('drewno', (x, -0.7, 0.1), (x + 0.1, 0.15, 6.0), 0.16)
            hull('stal', [(x + 0.1, 0.15, 6.0), (x + 0.1, 0.2, 7.0), (x - 0.12, 0.15, 6.1), (x + 0.32, 0.18, 6.1),
                          (x + 0.1, 0.05, 6.1), (x + 0.1, 0.27, 6.1)])
        for x in (-1.4, 1.0):  # swords hanging point-down
            boxr('stal', x - 0.14, x + 0.14, -0.62, -0.58, 1.0, 3.6)
            boxr('metal', x - 0.5, x + 0.5, -0.66, -0.54, 3.6, 3.8)
            boxr('belki', x - 0.1, x + 0.1, -0.64, -0.56, 3.8, 4.5)
        # axe leaning, a round shield
        beam('drewno', (3.4, -0.9, 0), (3.1, -0.4, 3.2), 0.18)
        hull('stal', [(3.1, -0.4, 3.2), (3.1, -0.4, 2.4), (3.9, -0.5, 3.4), (3.9, -0.5, 2.2), (3.1, -0.3, 3.2), (3.9, -0.35, 3.4)])
        with place((-3.8, -0.4, 1.3), rx=1.35, rz=0.2):
            cyl('tarcza', (0, 0, 0), 1.25, 0.18, 10)
            cyl('metal', (0, 0, 0.18), 0.35, 0.18, 6)
            box('p_krem', (0, 0, 0.19), (2.3, 0.35, 0.05))


def props():
    global G
    G = 'drobiazgi'
    # barrels and crates by the gate, the tents and the walls; firewood stacks; torches around the camp
    barrel((26.0, -14.5, 0), 3.0)
    barrel((-3.0, -14.5, 0), 2.6)
    crate((-5.6, -14.2, 1.2), 2.4, 0.3)
    crate((-5.2, -14.0, 3.2), 1.6, -0.2)
    barrel((-51.5, -6.0, 0), 3.0)
    barrel((-50.0, -8.8, 0), 2.6)
    crate((-52.0, 14.0, 1.2), 2.4, 0.2)
    crate((49.0, 26.0, 1.2), 2.4, -0.3)
    barrel((51.5, 23.5, 0), 3.0)
    crate((28.0, 38.0, 1.0), 2.0, 0.4)
    barrel((31.0, 38.5, 0), 2.6)
    for (fx, fy) in ((-53.5, 8.5), (51.5, 30.0)):  # firewood stacks along the walls
        for k in range(3):
            for j in range(3 - k):
                y = fy + j * 0.8 + k * 0.4
                limb('drewno', (fx, y, 0.4 + k * 0.7), (fx + 3.2, y, 0.4 + k * 0.7), 0.38, 0.38, 6)
                cyl('sloj', (fx + 3.22, y, 0.4 + k * 0.7), 0.3, 0.04, 6, None, (0, math.pi / 2, 0))
    for (x, y) in ((-8.0, 17.0), (9.0, 2.0), (-20.0, -11.5), (22.0, 8.0), (-36.0, 12.0), (34.0, 4.0),
                   (-30.0, 34.5), (28.0, -10.0), (46.0, 8.0)):
        torch((x, y, 0), 5.5)
    # cauldron on a tripod between the chief's tent and the west tents
    with place((-15.0, 24.0, 0)):
        for k in range(3):
            a = k * 2 * math.pi / 3
            beam('kora', (1.7 * math.cos(a), 1.7 * math.sin(a), 0), (0, 0, 4.2), 0.2)
        beam('metal', (0, 0, 4.2), (0, 0, 2.6), 0.08)
        cyl('metal', (0, 0, 1.2), 0.8, 1.4, 8, 1.1)
        cyl('popiol', (0, 0, 0.0), 1.0, 0.1, 7)
        flame((0, 0, 0.1), 0.6)
    # straw training dummy with a striped rag (open ground by the east tents)
    with place((30.0, 14.0, 0), rz=-0.5):
        limb('kora', (0, 0, -0.4), (0, 0, 5.6), 0.2, 0.18, 5)
        beam('kora', (-1.6, 0, 4.2), (1.6, 0, 4.3), 0.18)
        blob('siano', (0, 0, 3.4), (0.8, 0.6, 1.2), 3, 10)
        blob('siano', (0, 0, 5.0), (0.5, 0.5, 0.5), 4, 8)
        boxr('p_czerw', -0.82, 0.82, -0.66, -0.55, 2.6, 3.0)


def wagon2():
    """Second looted wagon standing on the road: a front wheel gone (corner propped on a crate), the cover slashed,
    the tailboard dropped as a ramp, the cargo dragged out, the shafts empty (the horses are in the corral)."""
    global G
    G = 'woz2'
    with place((30.0, -35.0, 0), rz=-0.18):
        fz = 2.7
        boxr('deski', -5.2, 5.2, -2.5, 2.5, fz - 0.3, fz)
        for sy in (-1, 1):
            for k in range(2):
                boxr('woz2_farba' if k == 0 else 'deski', -5.2, 5.2, sy * 2.5 - 0.12, sy * 2.5 + 0.12,
                     fz + 0.05 + k * 0.8, fz + 0.8 + k * 0.8)
            for xx in (-5.0, -1.7, 1.7, 5.0):
                boxr('belki', xx - 0.22, xx + 0.22, sy * 2.62 - 0.15, sy * 2.62 + 0.15, fz - 0.3, fz + 1.9)
        boxr('woz2_farba', 5.0, 5.3, -2.5, 2.5, fz, fz + 1.7)
        boxr('belki', -5.0, 5.0, -0.35, 0.35, fz - 0.8, fz - 0.3)
        for xx in (-3.4, 3.4):
            boxr('belki', xx - 0.3, xx + 0.3, -3.3, 3.3, 1.75, 2.3)
        # tailboard dropped onto the road as a ramp
        hull('woz2_farba', [(-5.25, -2.4, fz - 0.1), (-5.25, 2.4, fz - 0.1), (-5.45, -2.4, fz + 0.1),
                            (-5.45, 2.4, fz + 0.1), (-8.2, -2.4, 0.0), (-8.2, 2.4, 0.0), (-8.25, -2.4, 0.25),
                            (-8.25, 2.4, 0.25)])
        # wheels: three on, the front-right one lies by the road; that corner sits on a crate
        for (xx, sy) in ((-3.4, -1), (-3.4, 1), (3.4, 1)):
            wheel((xx, sy * 3.2, 2.0), 2.0, (math.pi / 2, 0, 0))
        crate((3.4, -2.0, 1.05), 2.1, 0.15)
        wheel((7.6, -5.8, 0.25), 2.0, (0.08, 0, 0.5))
        for k in range(4):  # two snapped spokes next to it
            beam('deski', (5.8 + k * 0.6, -3.6 - k * 0.3, 0.1), (6.6 + k * 0.6, -4.0 - k * 0.4, 0.12), 0.18)
        # empty shafts resting on the road, a dangling harness collar
        for sy in (-1, 1):
            beam('belki', (5.2, sy * 1.0, 2.1), (11.0, sy * 1.3, 0.25), 0.32)
        beam('belki', (9.4, -1.3, 0.7), (9.4, 1.3, 0.7), 0.25)
        cyl('but', (11.6, 0.0, 0.35), 0.9, 0.35, 8, None, (0.15, 1.2, 0))
        # canvas bows (three) with the cover slashed open in two places
        bows = (-3.6, 0.0, 3.6)
        for xx in bows:
            hp = [(2.55 * math.cos(math.pi * k / 6), fz + 1.6 + 2.4 * math.sin(math.pi * k / 6)) for k in range(7)]
            for k in range(6):
                beam('drewno', (xx, hp[k][0], hp[k][1]), (xx, hp[k + 1][0], hp[k + 1][1]), 0.22)
        for (xa, xb, skip) in ((-4.4, -0.1, {2}), (0.1, 4.4, {3, 4})):
            for k in range(6):
                if k in skip:
                    continue
                a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
                hull('plotno', [(xx, 2.65 * math.cos(a), fz + 1.6 + 2.5 * math.sin(a)) for xx in (xa, xb) for a in (a0, a1)] +
                     [(xx, 2.5 * math.cos(a), fz + 1.6 + 2.35 * math.sin(a)) for xx in (xa, xb) for a in (a0, a1)])
        # slashed flaps hanging down
        hull('plotno', [(0.3, -2.6, fz + 3.1), (3.9, -2.6, fz + 3.1), (0.8, -2.9, fz + 1.2), (3.4, -2.8, fz + 0.9),
                        (2.0, -3.1, fz + 0.4)])
        hull('plotno', [(-3.0, 1.3, fz + 4.0), (-1.0, 1.3, fz + 4.0), (-2.2, 2.9, fz + 2.6), (-1.4, 2.8, fz + 2.2)])
        # left inside: a couple of sacks and a crate
        sack((-2.0, 0.8, fz), 0.9, (0, 0.2, 0.3), 61)
        crate((1.6, 0.6, fz + 1.0), 2.0, 0.4)
    # cargo dragged out onto the road (world coordinates)
    chest_open_empty((22.0, -31.2, 0), 0.4)
    barrel((19.0, -34.5, 1.15), 3.0, rot=(math.pi / 2, 0, 2.2))
    barrel((20.5, -29.8, 0), 2.6)
    for k in range(7):  # a burst barrel: loose staves
        a = k * 0.9
        beam('beczka', (24.5 + math.cos(a) * 1.4, -38.5 + math.sin(a) * 1.2, 0.12),
             (24.5 + math.cos(a) * 1.4 + math.cos(a + 1.2) * 2.6, -38.5 + math.sin(a) * 1.2 + math.sin(a + 1.2) * 2.6, 0.2),
             0.18, 0.5)
    hull('obrecz', [(24.5 + 1.2 * math.cos(2 * math.pi * i / 8), -38.5 + 1.2 * math.sin(2 * math.pi * i / 8), z)
                    for i in range(8) for z in (0.0, 0.18)])
    crate((23.0, -41.5, 1.0), 2.0, 0.6, rot=(0.0, 0.25, 0.6))
    crate((36.5, -40.0, 1.2), 2.4, -0.2)
    for (x, y, rz, m) in ((26.5, -42.0, 0.9, 'sukno_t'), (34.0, -29.2, -0.2, 'sukno_s')):
        cyl(m, (x, y, 0.55), 0.55, 3.4, 8, None, (math.pi / 2, 0, rz))
    hull('sukno_f', [(31.0, -41.0, 0.02), (33.0, -42.0, 0.02), (40.0, -37.0, 0.02), (41.0, -39.0, 0.02),
                     (31.0, -41.0, 0.12), (33.0, -42.0, 0.12), (40.0, -37.0, 0.08), (41.0, -39.0, 0.08)])
    cyl('sukno_f', (31.6, -41.6, 0.55), 0.55, 2.6, 8, None, (math.pi / 2, 0, 2.6))
    sack((17.5, -38.0, 0), 1.0, (0.4, 0.1, 0.5), 62)
    for k in range(5):  # loose ledger pages
        box('papier', (27.0 + k * 1.3, -36.0 - (k % 2) * 1.5, 0.04), (0.9, 1.2, 0.04), (0, 0, k * 0.7))
    # felled tree across the road beyond the wagon (the ambush stopped both wagons)
    with place((50.0, -36.0, 0), rz=1.45):
        limb('kora', (-11.0, 0, 1.2), (11.0, 0, 0.8), 1.2, 0.7, 7)
        cyl('sloj', (11.0, 0, 0.8), 0.72, 0.05, 7, None, (0, math.pi / 2, 0))
        for k, (x, ang, L) in enumerate(((-7.0, 0.9, 4.5), (-2.0, -1.0, 3.6), (3.0, 0.7, 3.2), (6.5, -0.6, 2.6),
                                         (-4.5, 2.2, 3.0))):
            limb('kora', (x, 0, 1.1), (x + L * 0.4, L * math.sin(ang), 1.1 + L * abs(math.cos(ang)) * 0.6), 0.35, 0.12, 5)
        for k in range(5):  # root plate on the north end
            a = k * 2 * math.pi / 5
            limb('martwe2', (-11.0, 0, 1.4), (-12.5, 2.0 * math.cos(a), 1.4 + 2.0 * math.sin(a)), 0.5, 0.15, 5)
        boxr('sloj', -11.2, -10.6, -0.6, 0.6, -0.4, 0.0)


def chest_open_empty(c, rz):
    with place(c, rz=rz):
        W, D, H = 2.6, 1.6, 1.3
        boxr('beczka', -W / 2, W / 2, -D / 2, D / 2, 0, 0.2)
        for sy in (-1, 1):
            boxr('beczka', -W / 2, W / 2, sy * D / 2 - 0.1 * sy - 0.1, sy * D / 2 - 0.1 * sy + 0.1, 0, H)
        for sx in (-1, 1):
            boxr('beczka', sx * W / 2 - 0.2, sx * W / 2, -D / 2, D / 2, 0, H)
        boxr('obrecz', -0.15, 0.15, -D / 2 - 0.05, D / 2 + 0.05, 0, H + 0.02)
        with place((0.3, -D - 1.0, 0), rz=0.5):   # the pried-off lid lying in front
            boxr('beczka', -W / 2, W / 2, -D / 2, D / 2, 0, 0.35)
            boxr('obrecz', -0.15, 0.15, -D / 2, D / 2, 0.35, 0.42)


def horse(c, rz, col, mane, graze=False, mule=False, blanket=None, seed=0):
    """Stolen horse (or pack mule), local forward = +X, about 4.4 studs at the withers."""
    with place(c, rz=rz), scaled(0.86 if mule else 1.0):
        blob(col, (0, 0, 3.45), (2.2, 0.95, 1.0), seed, 12)
        blob(col, (1.35, 0, 3.55), (1.0, 0.92, 1.05), seed + 1, 10)
        blob(col, (-1.4, 0, 3.6), (1.05, 0.98, 1.05), seed + 2, 10)
        for lx in (1.45, -1.5):
            for ly in (-0.5, 0.5):
                kx = 0.1 if (lx > 0 and ly > 0 and graze) else 0.0
                limb(col, (lx, ly, 3.1), (lx + kx, ly, 0.45), 0.34, 0.2, 5)
                box('kopyto', (lx + kx, ly, 0.22), (0.46, 0.44, 0.44))
        if graze:
            nb, nt = Vector((1.9, 0, 3.9)), Vector((3.1, 0, 1.9))
            hb, ht = Vector((3.0, 0, 2.1)), Vector((3.5, 0, 0.45))
        else:
            nb, nt = Vector((1.9, 0, 3.9)), Vector((2.75, 0, 5.75))
            hb, ht = Vector((2.65, 0, 5.85)), Vector((4.05, 0, 4.75))
        limb(col, nb, nt, 0.68, 0.42, 6)
        limb(col, hb, ht, 0.46, 0.3, 6)
        limb('pysk', ht - (ht - hb).normalized() * 0.35, ht + (ht - hb).normalized() * 0.05, 0.31, 0.27, 6)
        up = Vector((0, 0, 1))
        side = Vector((0, 1, 0))
        for s in (-1, 1):
            ep = hb + (ht - hb) * 0.28 + side * s * 0.4
            box('oczy', ep, (0.18, 0.06, 0.14))
            eb = hb + side * s * 0.22 + up * 0.2
            elen = 1.0 if mule else 0.55
            limb(col if not mule else 'mul', eb, eb + Vector((-0.25, s * 0.25 * (2 if mule else 1), elen)), 0.15, 0.0, 4)
        # mane along the top of the neck, forelock, tail
        if mule:
            beam(mane, nb + Vector((-0.2, 0, 0.7)), nt + Vector((0, 0, 0.45)), 0.22, 0.12)
            limb(col, (-2.3, 0, 3.9), (-2.6, 0, 2.2), 0.14, 0.1, 4)
            limb(mane, (-2.6, 0, 2.3), (-2.65, 0, 1.4), 0.24, 0.05, 5)
        else:
            beam(mane, nb + Vector((-0.35, 0, 0.75)), nt + Vector((-0.15, 0, 0.45)), 0.3, 0.26)
            limb(mane, hb + up * 0.3, hb + (ht - hb) * 0.3 + up * 0.35, 0.18, 0.05, 4)
            limb(mane, (-2.2, 0, 4.0), (-2.9, 0, 1.4), 0.32, 0.12, 5)
        if blanket:   # a merchant's striped blanket with a saddle on top
            for i in range(4):
                x0 = -1.0 + i * 0.6
                boxr(STRIPES[blanket][i % 2], x0, x0 + 0.6, -1.05, 1.05, 3.95, 4.1)
                for s in (-1, 1):
                    boxr(STRIPES[blanket][i % 2], x0, x0 + 0.6, s * 1.05 - 0.06, s * 1.05 + 0.06, 2.9, 4.0)
            hull('but', [(-0.6, -0.7, 4.1), (0.6, -0.7, 4.1), (-0.6, 0.7, 4.1), (0.6, 0.7, 4.1), (-0.85, 0, 4.75),
                         (0.7, 0, 4.6)])
        if mule:      # pack saddle with two sacks
            boxr('lata', -0.9, 0.9, -1.0, 1.0, 4.0, 4.35)
            beam('drewno', (-0.7, 0, 4.55), (0.7, 0, 4.55), 0.25)
            for s in (-1, 1):
                sack((0.0, s * 1.35, 2.5), 0.75, (s * 0.15, 0, 0), seed + 5 + s, 'worek')


def corral():
    """Corral of rough rails with a lean-to stable roofed by a stolen striped stall awning; two stolen horses, a mule."""
    global G
    G = 'zagroda'
    x0, x1, y0, y1 = -53.0, -32.0, 18.0, 37.0
    gate_y = (24.0, 30.0)  # opening on the east side, towards the camp
    rr = random.Random(41)
    sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, gate_y[0])), ((x1, gate_y[1]), (x1, y1)), ((x1, y1), (x0, y1)),
             ((x0, y1), (x0, y0))]
    for (ax, ay), (bx, by) in sides:
        a, b = Vector((ax, ay, 0)), Vector((bx, by, 0))
        n = max(1, int((b - a).length / 3.4 + 0.5))
        for k in range(n + 1):
            p = a.lerp(b, k / n)
            h = rr.uniform(3.6, 4.2)
            limb('kora', p + Vector((0, 0, -0.3)), p + Vector((rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), h)),
                 0.27, 0.23, 5)
        for zz in (1.5, 3.0):
            beam('deski', a + Vector((0, 0, zz)), b + Vector((0, 0, zz + rr.uniform(-0.15, 0.15))), 0.28, 0.45)
    lantern((x1, gate_y[0], 4.75), 0.8, True)
    # the gate: two rails swung open on a post
    with place((x1, gate_y[1], 0), rz=0.9):
        for zz in (1.5, 3.0):
            beam('deski', (0, 0, zz), (0, -5.6, zz - 0.2), 0.28, 0.45)
        beam('deski', (0, -0.2, 1.4), (0, -5.4, 3.0), 0.24, 0.4)
        limb('kora', (0, -5.7, 0.2), (0, -5.7, 3.3), 0.2, 0.18, 5)
    # lean-to stable along the back: stolen striped awning on posts
    with place(((x0 + x1) / 2 + 0.5, y1 - 0.3, 0)):
        market_awning(18.0, 6.0, 6.6, 5.2, 'ziel', 12)
        for k in range(9):
            boxr('deski', -9.0, 9.0, -0.25, 0.0, 0.2 + k * 0.72, 0.85 + k * 0.72, (0, 0, 0))
        for k in (-4.5, 4.5):                 # stall divider
            boxr('deski', k - 0.15, k + 0.15, -4.5, 0.0, 0.0, 2.6)
        # hay bales stacked under the roof, loose hay, a trough and buckets
        for (hx, hy, hz, rz) in ((-7.4, -1.2, 0, 0.05), (-5.6, -1.3, 0, -0.1), (-6.6, -1.2, 1.2, 0.1),
                                 (6.2, -1.2, 0, 0.0), (7.6, -1.6, 0, 0.3)):
            with place((hx, hy, hz), rz=rz):
                boxr('siano', -0.9, 0.9, -0.6, 0.6, 0, 1.2)
                for t in (-0.45, 0.45):
                    boxr('lina', t - 0.07, t + 0.07, -0.63, 0.63, -0.02, 1.22)
        hull('siano2', [(-2.5, -1.0, 0), (2.4, -0.8, 0), (-2.0, -3.2, 0), (2.2, -3.0, 0), (0.0, -1.6, 1.0),
                        (-1.0, -2.0, 0.8), (1.2, -1.2, 0.9)])
        lantern((4.4, -5.8, 4.2), 0.8, True, 0.8)
    # water trough (half log) along the south rails, a bucket, saddles hanging on the rail
    with place((-46.0, y0 + 1.2, 0)):
        boxr('deski', -3.2, 3.2, -0.6, 0.6, 0.0, 1.2)
        boxr('woda', -2.9, 2.9, -0.4, 0.4, 1.0, 1.15)
        boxr('belki', -3.3, 3.3, -0.7, 0.7, 1.1, 1.3)
    cyl('beczka', (-42.3, y0 + 1.3, 0.0), 0.5, 0.9, 7, 0.6)
    for (sx, m) in ((-51.0, 'p_czerw'), (-41.0, 'p_nieb')):
        with place((sx, y0, 3.0)):
            hull('but', [(-0.7, -0.5, 0.15), (0.7, -0.5, 0.15), (-0.7, 0.5, 0.15), (0.7, 0.5, 0.15), (-0.9, 0, 0.7),
                         (0.8, 0, 0.6)])
            boxr(m, -0.65, 0.65, -0.62, -0.5, -1.5, 0.15)
            boxr(m, -0.65, 0.65, 0.5, 0.62, -1.5, 0.15)
    # the animals
    horse((-41.5, 26.0, 0), 0.55, 'kon', 'grzywa', blanket='czerw', seed=101)
    horse((-47.0, 22.6, 0), -1.25, 'kon2', 'grzywa2', graze=True, seed=111)
    horse((-46.0, 32.2, 0), 0.15, 'mul', 'grzywa', mule=True, seed=121)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.06)
    # camp floor of trampled dirt (two overlapping blobs) + the track from the gate to the road
    hull('c_dirt', [(57 * math.cos(a) * (1 + 0.05 * math.sin(3 * a)), 11 + 30 * math.sin(a) * (1 + 0.08 * math.cos(5 * a)), z)
                    for a in [i * 2 * math.pi / 20 for i in range(20)] for z in (-0.3, -0.02)])
    hull('c_dirt', [(x, y, z) for x in (2.0, 12.0) for y in (-30.0, -16.0) for z in (-0.3, -0.03)])
    # the trade road along X: dirt shoulder + cobbles
    boxr('c_ground', -400, 400, -50, -22, -0.6, 0.0)
    for k in range(260):
        x = -300 + k * 2.3
        for j in range(9):
            y = -44 + j * 2.0 + (k % 2) * 1.0 + rr.uniform(-0.3, 0.3)
            if -44.5 < y < -27.5:
                box('c_cobble' if (j + k) % 3 else 'c_cobble2', (x, y, 0.05), (2.15, 1.88, 0.18), (0, 0, rr.uniform(-0.04, 0.04)))

    def outside(x, y, r):
        return abs(x) - 58 > r * 0.55 or y - 42 > r * 0.55 or (y < -52 - r * 0.5)

    # the ravine: grassy banks rising behind and to the sides, rock outcrops, pines on the rims
    k = 0
    while k < 30:
        a = rr.uniform(0.0, math.pi)
        d = rr.uniform(62, 100)
        x = math.cos(a) * d * 1.35
        y = 14 + math.sin(a) * d * 0.8
        sx_, sy_ = rr.uniform(22, 34), rr.uniform(18, 28)
        hgt = rr.uniform(14, 28)
        if not outside(x, y, max(sx_, sy_)):
            continue
        rock('c_hill' if k % 3 else 'c_grass2', (x, y, -hgt * 0.25), (sx_, sy_, hgt), 300 + k, 12, flat=0.3)
        k += 1
    k = 0
    while k < 14:
        a = rr.uniform(0.1, math.pi - 0.1)
        d = rr.uniform(55, 70)
        x = math.cos(a) * d * 1.3
        y = 14 + math.sin(a) * d * 0.7
        hgt = rr.uniform(8, 16)
        if not outside(x, y, 9):
            continue
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, hgt * 0.15), (rr.uniform(5, 9), rr.uniform(5, 8), hgt), 900 + k, 10)
        k += 1
    for side in (-1, 1):  # low banks along the road
        for k in range(6):
            x = side * rr.uniform(60, 150)
            rock('c_hill', (x, rr.uniform(-95, -68), -4), (rr.uniform(20, 30), rr.uniform(14, 20), rr.uniform(6, 12)), 700 + k + side * 9, 11, flat=0.3)
    k = 0
    while k < 110:
        a = rr.uniform(0.0, math.pi)
        d = rr.uniform(66, 140)
        x = math.cos(a) * d * 1.35
        y = 14 + math.sin(a) * d
        if not outside(x, y, 6):
            continue
        z = max(0.0, min(24, (d - 62) * 0.42))
        sc_ = rr.uniform(0.9, 1.6)
        cyl('c_trunk', (x, y, z - 1), 0.5 * sc_, 2.5 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z - 1 + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
        k += 1
    for k in range(22):  # pines along the far side of the road
        x = rr.uniform(-170, 170)
        y = rr.uniform(-95, -60)
        if -60 < x < 60 and y > -75:
            continue
        sc_ = rr.uniform(1.0, 1.5)
        cyl('c_trunk', (x, y, -1), 0.5 * sc_, 2.5 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, -1 + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    for k in range(10):
        x = -460 + k * 100 + rr.uniform(-25, 25)
        y = 560 + rr.uniform(-40, 80)
        h = rr.uniform(150, 230)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    # 5-stud figure (player) by the cage
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-29.8, 25.0, 1.3), (-12.0, -11.5, 0.3)]


# ---------------------------------------------------------------- materials, objects, export, render
def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(ALLPAL[name])
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        if name.startswith('plomien'):
            p.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
            p.inputs['Emission Color'].default_value = (1.0, 0.2, 0.03, 1) if name == 'plomien' else (1.0, 0.55, 0.12, 1)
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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(0.0, min(zs)))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('oboz_' if g != 'ctx' else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.6, 0.4)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-38)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((56.0, -73.0, 21.0), (-6.0, -2.0, 4.0), 23),      # (1) from the road
        ((-62.0, -84.0, 62.0), (2.0, 6.0, 0.0), 26),       # (2) 3/4 overview
        ((-23.0, 12.5, 5.4), (-42.0, 26.5, 3.0), 20),       # (3) player height at the corral gate
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    global G
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palisade()
    with place((0.0, -5.0, 0)):
        gate()
    with place((-22.0, -7.0, 0)):
        dead_tree_lookout()
    with place((-8.0, -7.0, 0)):
        wagon()
        spilled_cargo()
    wagon2()
    chief_tent()
    with place((-2.8, 7.2, 0)):
        wanted_board()
    with place((0.0, 3.0, 0)):
        campfire()
    tents()
    second_fire()
    with place((-7.0, -2.8, 0)):
        cage()
    with place((5.5, 13.5, 0)):
        loot_pile()
    stall()
    with place((4.5, -3.5, 0)):
        weapon_rack()
    props()
    corral()
    sc = bpy.context.scene
    model = bpy.data.collections.new('oboz_bandytow')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
