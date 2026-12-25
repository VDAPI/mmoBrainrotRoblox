"""Obóz Bandytów v03 (swiat.oboz-bandytow): the bandits' camp by the Kupiecki Trakt, Szepczące Łąki (lvl 14-20).

v03 (critics, 2026-12-24: 72; the game stands the model at scale 1.55, so v02's props were giants): every prop is sized for
a player of 5 studs = 3.23 units here (P = 0.66: a barrel 3 studs, a crate 2.4, a tent's door 5.5-7, the cage 7.3 high with
a merchant of 5). The palisade, the gate, the breach, the lookout tree and the origin are v02's.
  * the open middle (19, 4) r 16: only the band's great cloth lies there, flat; round it the sorters' tables under a market
    awning, the hoard, a wagon being taken apart, the fire, kegs, a dice barrel, a grindstone, straw butts, the cage;
  * the strippers' yard (-36, -36) r 13, the Elite's place: the palisade carried on round it, a mouth to the road's side,
    a sally gap into the camp; the captain's seat of a wagon's wheel, loot under a long canvas, the robbers' map;
  * the chief's pavilion is open: rug, bed, coffer, a lamp; the small tents have a bedroll inside;
  * the band's mark: a pale face behind a black mask. No crossed bars, no hanging arms, no red scraps.
  * the second critic (80, "a cheerful fair"): red stripes only on the chief's tent, weathered; two stolen awnings keep faded
    stripes, every other cloth is dirty canvas, hide or dark cloth with patches, one line of rags is left of four; the Elite's
    seat stands on a plank stage under spears, antlers and two tall banners; a fighting platform with a ladder and a barricade
    by the gate; ruts, trodden mud and straw on the floors (their edges slope into the ground, nothing lies level with the ground);
  * the third round (82): the chief's cream is dirty ochre, dark hides over the roof to the gate; floors of two broken earth
    shades and interrupted furrows; a netted stack of crates and a trophy pole over the plaza's west edge.

Units: 1 Blender unit = 1 stud of the art (1.55 in the game). Origin = the middle of the camp's floor, the front faces -Y.
In the game the road runs at y about -72 (render-only context). One object per element (oboz_<element>), its origin at its
bottom's centre. (v02's script: this file before 2026-12-24.)

    /tmp/bpyenv/bin/python build.py [--no-render] [--samples 24] [--shots 1234] [--res 100]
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
VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # wood
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'kora': '#5A4130', 'sloj': '#C9A574',
    'martwe': '#7A6A58', 'martwe2': '#5E5246',
    # stolen market canvas (striped awnings) + patches
    'p_czerw': '#7E3C2E', 'p_krem': '#BBAB8A', 'p_nieb': '#536068', 'p_ziel': '#56645A', 'p_musz': '#99855F',
    # dirty canvas, hide, dark cloth; mud, straw, antler
    'plotno2': '#93836A', 'skora3': '#66503A', 'skora_c': '#454039', 'bloto': '#5E523A', 'bloto2': '#6E6346', 'p_ochra': '#776240',
    'sloma': '#B09A58', 'rog': '#CFC2A2',
    'lata': '#8A7350', 'lata2': '#6B5A44', 'plotno': '#D9CBA8', 'cien': '#1A1612',
    # rope, metal, goods
    'lina': '#B39B6E', 'metal': '#2A2A2E', 'stal': '#9AA0A8', 'zloto': '#D4A548', 'zloto_c': '#B5852F',
    'jablko': '#9DB04A', 'lisc': '#4F7A32', 'beczka': '#7A5233', 'obrecz': '#3A3634',
    'sukno_f': '#5B3A6E', 'sukno_t': '#2F6B6E', 'sukno_s': '#D49A3A', 'dywan': '#51406B', 'dywan2': '#D4B07A',
    'worek': '#A8936A', 'papier': '#E8DDC0', 'tusz': '#4A3626', 'pieczec': '#51406B',
    'kamien': '#8E8C88', 'kamien2': '#6E6C68', 'popiol': '#3A3532', 'pieczen': '#8E4E26', 'pieczen2': '#B0703A',
    # merchant
    'skora': '#E0B48F', 'kupiec_plaszcz': '#2F5A4E', 'kupiec_kaftan': '#C9A050', 'kupiec_spodnie': '#4B3A35',
    'kupiec_czapka': '#5B3A6E', 'pioro': '#E8E2D0', 'broda': '#6B4A30', 'oczy': '#1C1A1A', 'but': '#3A2A20',
    'sztandar': '#2F2B3D', 'woz_farba': '#4C6170', 'woz_kolo': '#8C5A36', 'znak': '#E6D3AE', 'tarcza': '#465260',
    # v02: second wagon, corral, animals
    'woz2_farba': '#5C6B3A', 'woz2_kolo': '#C9963A', 'siano': '#C9AE5A', 'siano2': '#A88E46', 'woda': '#3E5F73',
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
       'c_man': '#C8281E', 'c_arm': '#8E1C16', 'c_flower': '#C9B860'}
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
    if m == 'lina':     # a rope: three sides, no ends
        q = d.to_track_quat('Z', 'Y').to_matrix()
        off = [q @ Vector((0.6 * t * math.cos(k * 2.0944), 0.6 * t * math.sin(k * 2.0944), 0)) for k in range(3)]
        faces(m, [([a + off[k], a + off[(k + 1) % 3], b_ + off[(k + 1) % 3], b_ + off[k]], (a + b_) / 2) for k in range(3)])
        return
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
    if s > 0.9:
        cyl('plomien2', (x, y, z), 0.4 * s, 1.0 * s, 4, 0.0, (0.25, 0, 0.6))


def lantern(c, size=1.0, light=True, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.7 * s), (x, y, z + 0.7 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.5 * s), 0.55 * s, 0.4 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for q in (-1, 1):       # two irons on opposite corners (no crossed bars over the glass)
        box('metal', (x + q * 0.33 * s, y + q * 0.33 * s, z), (0.13 * s, 0.13 * s, 1.0 * s))
    if hang:                # the strapped ones stand on their brackets
        box('metal', (x, y, z - 0.5 * s), (0.75 * s, 0.75 * s, 0.15 * s))
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), 240 * s * s, (1.0, 0.66, 0.34)))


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
STRIPES = {'czerw': ('p_czerw', 'p_ochra'), 'nieb': ('p_nieb', 'p_krem'), 'ziel': ('p_ziel', 'p_musz'),
           'musz': ('p_musz', 'p_krem')}


# plain cloth: (the cloth, its patches)
PLAIN = {'plotno': ('plotno2', ('lata2', 'skora3', 'lata')), 'skory': ('skora3', ('lata2', 'skora_c', 'lata')),
         'ciemne': ('skora_c', ('skora3', 'lata2', 'skora3'))}


def cloth_patch(m, at_, u, v, su, sv, seed, inside, off=0.07):
    """An irregular patch sewn on a slope given as at_(u, v) -> point; `inside`: a point behind the cloth."""
    rr = random.Random(seed)
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    k = seed % 4
    a, b = c[k], c[(k + 1) % 4]
    c[k:k + 1] = [(a[0] * 0.95, a[1] * 0.95), (a[0] * 0.35 + b[0] * 0.65, a[1] * 0.35 + b[1] * 0.65)]      # a torn corner
    p = [Vector(at_(u + su * x * rr.uniform(0.7, 1.05), v + sv * y * rr.uniform(0.7, 1.05))) for x, y in c]
    n = (p[2] - p[0]).cross(p[4] - p[0]).normalized()
    if n.dot(p[0] - Vector(inside)) < 0:
        n = -n
    p = [q + n * off for q in p]
    mid = sum(p, Vector()) / 5
    faces(m, [([mid, p[k], p[(k + 1) % 5]], inside) for k in range(5)])


def ragged(m, p0, p1, n, z, depth, out, seed):
    """A torn hem between p0 and p1 (xy): uneven tongues of cloth, both sides."""
    rr = random.Random(seed)
    p0, p1 = Vector((*p0[:2], z)), Vector((*p1[:2], z))
    o = Vector((out[0], out[1], 0)) * 0.05
    for k in range(n):
        a, b = p0.lerp(p1, k / n), p0.lerp(p1, (k + 1) / n)
        t = [a, b, a.lerp(b, rr.uniform(0.2, 0.8)) - Vector((0, 0, depth * rr.uniform(0.35, 1.2)))]
        faces(m, [([q + o for q in t], a), (t, a + o)])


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
        tri = [Vector((q0.x, q0.y, z)), Vector((q1.x, q1.y, z)), Vector((qm.x, qm.y, z - depth))]
        faces(a if i % 2 == 0 else b, [([p + o for p in tri], tri[0]), (tri, tri[0] + o)])


def market_awning(L=8.0, D=4.5, h0=6.0, h1=4.4, stripes='nieb', ns=8):
    """Stolen market stall canopy. Local: along X, back at y=0 (high), front at y=-D (low)."""
    a, b = STRIPES.get(stripes, ('', ''))
    if stripes in PLAIN:
        m, pp = PLAIN[stripes]
        rr = random.Random(int(L * 10))
        dz = [rr.uniform(-0.12, 0.08) for _ in range(4)]
        for i in range(3):
            x0, x1 = -L / 2 + L * i / 3, -L / 2 + L * (i + 1) / 3
            hull(m, [(x, y, z + w * d - t) for x, d in ((x0, dz[i]), (x1, dz[i + 1])) for y, z, w in ((0, h0, 0), (-D, h1, 1))
                     for t in (0, 0.15)])
        ragged(m, (-L / 2, -D), (L / 2, -D), max(5, int(L)), h1 - 0.06, 0.7, (0, -1), int(L * 7))
        for k, (u, v) in enumerate(((-0.27, 0.6), (0.12, 0.35), (0.34, 0.7))):
            cloth_patch(pp[k], lambda p, q: (p, -D * q, h0 + (h1 - h0) * q), L * u, v, 0.09 * L, 0.22, int(L) + k, (0, -D / 2, 0), 0.1)
    for i in range(0 if stripes in PLAIN else ns):
        x0 = -L / 2 + L * i / ns
        x1 = -L / 2 + L * (i + 1) / ns
        hull(a if i % 2 == 0 else b, [(x0, 0, h0), (x1, 0, h0), (x0, -D, h1), (x1, -D, h1),
                                      (x0, 0, h0 - 0.15), (x1, 0, h0 - 0.15), (x0, -D, h1 - 0.15), (x1, -D, h1 - 0.15)])
    if stripes in STRIPES:
        scallops((-L / 2, -D - 0.02), (L / 2, -D - 0.02), ns, h1 - 0.1, 0.75, a, b, (0, -1))
    for sx in (-1, 1):
        beam('drewno', (sx * (L / 2 - 0.2), -D + 0.2, 0), (sx * (L / 2 - 0.2), -D + 0.2, h1), 0.3)
        beam('drewno', (sx * (L / 2 - 0.2), -0.2, 0), (sx * (L / 2 - 0.2), -0.2, h0), 0.3)
    beam('drewno', (-L / 2, -D + 0.2, h1 - 0.1), (L / 2, -D + 0.2, h1 - 0.1), 0.25)


# ---------------------------------------------------------------- elements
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
    # a roof of dark cloth, patched with hide
    hull('skora_c', [(x, y, z - t) for x in (px - 3.4, px + 3.4) for y, z in ((py + 3.4, pz + 5.0), (py - 3.6, pz + 3.9)) for t in (0, 0.14)])
    ragged('skora_c', (px - 3.4, py - 3.62), (px + 3.4, py - 3.62), 7, pz + 3.86, 0.8, (0, -1), 3)
    for k, (u, v) in enumerate(((-1.7, 0.35), (1.4, 0.62))):
        cloth_patch(('skora3', 'lata2')[k], lambda p, q: (px + p, py + 3.4 - 7.0 * q, pz + 5.0 - 1.1 * q), u, v, 1.0, 0.16, k, (px, py, pz), 0.1)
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
        hull('tusz', [(0.48 * math.cos(a), dy, 0.05 + 0.6 * math.sin(a)) for a in [i * 2 * math.pi / 8 for i in range(8)]
                      for dy in (-0.05, -0.07)])
        hull('papier', [(0.38 * math.cos(a), dy, 0.03 + 0.5 * math.sin(a)) for a in [i * 2 * math.pi / 8 for i in range(8)]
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
        for zz in (1.35, 6.05):
            beam('drewno', (0.1, -D / 2 - 0.3, zz), (2.7, -D / 2 - 0.3, zz), 0.3)
        for xx in (0.1, 2.7):
            beam('drewno', (xx, -D / 2 - 0.3, 1.2), (xx, -D / 2 - 0.3, 6.2), 0.3)
        box('metal', (2.55, -D / 2 - 0.55, 3.2), (0.6, 0.3, 0.7))
        cyl('stal', (2.55, -D / 2 - 0.55, 3.55), 0.22, 0.1, 6, None, (math.pi / 2, 0, 0))
        for k in range(4):
            box('stal', (2.62 + 0.02 * k, -D / 2 - 0.45, 3.9 + 0.32 * k), (0.12, 0.22, 0.3), (0.0, 0.5 * (k % 2), 0))
        # inside: straw, a bucket, the merchant gripping the bars
        boxr('p_musz', -W / 2 + 0.3, W / 2 - 1.2, 0.0, D / 2 - 0.3, 1.0, 1.15)
        cyl('beczka', (2.0, 1.4, 1.0), 0.45, 0.8, 7, 0.55)
        with place((-0.47, -1.05, 1.0)), scaled(0.87):
            merchant((0, 0, 0))
        # a lantern strapped to the corner post, so the captive is seen at night
        lantern((-W / 2, -D / 2 - 0.75, 4.2), 0.8, True)
        box('drewno', (-W / 2, -D / 2 - 0.6, 3.6), (0.6, 0.7, 0.14))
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
    for (x, y, h) in ((cx + 0.8, cy - 0.6, 2.4), (cx + 1.6, cy + 3.8, 3.0)):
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
    for k in range(6):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(1.2, 3.4)
        cyl('zloto', (cx - 0.5 + math.cos(a) * d, cy - 0.3 + math.sin(a) * d, 0.02), 0.2, 0.06, 5)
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
            hp = [(2.5 * math.cos(math.pi * k / 4), fz + 1.6 + 2.35 * math.sin(math.pi * k / 4)) for k in range(5)]
            for k in range(4):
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
                     (31.0, -41.0, 0.24), (33.0, -42.0, 0.24), (40.0, -37.0, 0.2), (41.0, -39.0, 0.2)])
    cyl('sukno_f', (31.6, -41.6, 0.55), 0.55, 2.6, 8, None, (math.pi / 2, 0, 2.6))
    sack((17.5, -38.0, 0), 1.0, (0.4, 0.1, 0.5), 62)
    for k in range(3):  # loose ledger pages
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
        if blanket:   # a dark blanket with a saddle on top
            boxr(blanket, -1.0, 1.4, -1.05, 1.05, 3.95, 4.1)
            for s in (-1, 1):
                boxr(blanket, -1.0, 1.4, s * 1.05 - 0.06, s * 1.05 + 0.06, 2.9, 4.0)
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
        market_awning(18.0, 6.0, 6.6, 5.2, 'plotno')
        for k in range(5):
            boxr('deski', -9.0, 9.0, -0.25, 0.0, 0.2 + k * 1.3, 1.42 + k * 1.3, (0, 0, 0))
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
    for (sx, m) in ((-51.0, 'lata2'), (-41.0, 'p_nieb')):
        with place((sx, y0, 3.0)):
            hull('but', [(-0.7, -0.5, 0.15), (0.7, -0.5, 0.15), (-0.7, 0.5, 0.15), (0.7, 0.5, 0.15), (-0.9, 0, 0.7),
                         (0.8, 0, 0.6)])
            boxr(m, -0.65, 0.65, -0.62, -0.5, -1.5, 0.15)
            boxr(m, -0.65, 0.65, 0.5, 0.62, -1.5, 0.15)
    # the animals
    horse((-41.5, 26.0, 0), 0.55, 'kon', 'grzywa', blanket='skora_c', seed=101)
    horse((-47.0, 22.6, 0), -1.25, 'kon2', 'grzywa2', graze=True, seed=111)
    horse((-46.0, 32.2, 0), 0.15, 'mul', 'grzywa', mule=True, seed=121)


# ---------------------------------------------------------------- v03 helpers
class at:
    """with at(x, y, s, ox, oy, rz): build in the art's old coordinates round (ox, oy), stood at (x, y), sized by s."""

    def __init__(self, x, y, s=1.0, ox=0.0, oy=0.0, rz=0.0):
        self.M = mtx((x, y, 0), (0, 0, rz)) @ Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-ox, -oy, 0)))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


P = 0.66      # a prop's size: at the game's 1.55 a barrel is 3 studs, a crate 2.4, for a player of 5
PL_H = 5.0 / 1.55   # the player in the art's studs (renders only)


def faces(m, polys):
    """Single-sided polygons [(points, a point behind the face)]: no hidden caps, for canvas, stakes and paint."""
    b = bmesh.new()
    for pts, inside in polys:
        pts = [Vector(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.dot(pts[0] - Vector(inside)) < 0:
            pts.reverse()
        b.faces.new([b.verts.new(p) for p in pts])
    merge(b, m)


def stake(m, p, top, r, tip=1.25, n=5, tipm='sloj'):
    """A sharpened palisade stake: the round side and the pale point, nothing underneath."""
    p, top = Vector(p), Vector(top)
    d = (top - p).normalized()
    q = d.to_track_quat('Z', 'Y').to_matrix()
    ring = [q @ Vector((math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0)) for i in range(n)]
    lo = [p + v * r for v in ring]
    hi = [top + v * r * 0.92 for v in ring]
    mid = (p + top) / 2
    faces(m, [([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]], mid) for i in range(n)])
    if tip:
        end = top + d * tip
        faces(tipm, [([hi[i], hi[(i + 1) % n], end], top) for i in range(n)])


def ring(m, r0, r1, h, n, M):
    """A rim: outer and inner side and both faces."""
    def pt(r, i, z):
        a = 2 * math.pi * i / n
        return M @ Vector((r * math.cos(a), r * math.sin(a), z))
    b = bmesh.new()
    for i in range(n):
        j = i + 1
        for q in ((pt(r1, i, -h), pt(r1, j, -h), pt(r1, j, h), pt(r1, i, h)),
                  (pt(r0, j, -h), pt(r0, i, -h), pt(r0, i, h), pt(r0, j, h)),
                  (pt(r0, i, h), pt(r1, i, h), pt(r1, j, h), pt(r0, j, h)),
                  (pt(r1, i, -h), pt(r0, i, -h), pt(r0, j, -h), pt(r1, j, -h))):
            b.faces.new([b.verts.new(p) for p in q])
    merge(b, m)


def wheel(c, r, rot):
    """A cart wheel of five spokes (never four: no cross)."""
    M = mtx(c, rot)
    ring('woz_kolo', r - 0.32, r, 0.2, 9, M)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        ca, sa = math.cos(a), math.sin(a)
        sec = [[M @ Vector((q0 * ca + q * sa * 0.13, q0 * sa - q * ca * 0.13, dz)) for q, dz in
                ((-1, -0.1), (1, -0.1), (1, 0.1), (-1, 0.1))] for q0 in (0.3, r - 0.25)]
        mid = M @ Vector((r / 2 * ca, r / 2 * sa, 0))
        faces('deski', [([sec[0][k], sec[0][(k + 1) % 4], sec[1][(k + 1) % 4], sec[1][k]], mid) for k in range(4)])
    hull('metal', [(0.46 * math.cos(2 * math.pi * i / 5), 0.46 * math.sin(2 * math.pi * i / 5), z)
                   for i in range(5) for z in (-0.32, 0.32)], M)


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), lid='deski'):
    M = mtx(c, rot)
    n = 7

    def pt(rr_, i, z):
        a = 2 * math.pi * (i + 0.5) / n
        return M @ Vector((rr_ * math.cos(a), rr_ * math.sin(a), z))
    mid = M @ Vector((0, 0, h / 2))
    f = []
    for z0, r0, z1, r1 in ((0, 0.85, 0.5, 1.0), (0.5, 1.0, 1.0, 0.85)):
        f += [([pt(r * r0, i, h * z0), pt(r * r0, i + 1, h * z0), pt(r * r1, i + 1, h * z1), pt(r * r1, i, h * z1)], mid)
              for i in range(n)]
    faces('beczka', f)
    lids = [([pt(r * 0.85, i, h) for i in range(n)], mid)]
    if abs(rot[0]) + abs(rot[1]) > 0.5:
        lids.append(([pt(r * 0.85, i, 0) for i in range(n)], mid))
    faces(lid, lids)
    for zz in (0.2, 0.8):
        rr_ = r * (0.85 + 0.3 * 0.2 + 0.04)
        faces('obrecz', [([pt(rr_, i, h * zz - 0.13), pt(rr_, i + 1, h * zz - 0.13), pt(rr_, i + 1, h * zz + 0.13),
                           pt(rr_, i, h * zz + 0.13)], M @ Vector((0, 0, h * zz))) for i in range(n)])


def crate(c, s=2.4, rz=0.0, rot=None, m='deski', fine=False):
    """A packing crate: boards between a dark bottom and top frame (no crossed battens)."""
    rot = rot or (0, 0, rz)
    M = mtx(c, rot)
    h = s / 2
    faces(m, [([M @ Vector(p) for p in ((-h, q * h, -h), (h, q * h, -h), (h, q * h, h), (-h, q * h, h))], M.translation) for q in (-1, 1)] +
          [([M @ Vector(p) for p in ((q * h, -h, -h), (q * h, h, -h), (q * h, h, h), (q * h, -h, h))], M.translation) for q in (-1, 1)])
    for sz in (-1, 1):
        o, i = [[M @ Vector((x * (h + 0.06), y * (h + 0.06), sz * (h + d))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for d in (0.05, -0.31)]
        faces('belki', [(o, M.translation)] + [([o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]], M.translation) for k in range(4)])
    if fine:
        for sy in (-1, 1):
            for sx in (-1, 1):
                hull('belki', [(sx * (h + 0.05) + dx, sy * (h + 0.05) + dy, sz * h) for dx in (0, -sx * 0.32)
                               for dy in (0, -sy * 0.32) for sz in (-1, 1)], M)


def bolt(m, c, L=2.2, r=0.36, rz=0.0, core=True):
    """A bolt of cloth lying on its side, its middle at c."""
    x, y, z = c
    with place((x, y, z), rz=rz):
        cyl(m, (-L / 2, 0, 0), r, L, 7, None, (0, math.pi / 2, 0))
        if core:
            cyl('sloj', (-L / 2 - 0.12, 0, 0), r * 0.35, L + 0.24, 4, None, (0, math.pi / 2, 0))


def emblem(c, r=0.95, back=False):
    """The band's mark: a pale face behind a black mask, painted on cloth (front -Y; `back`: the other side)."""
    with place(c, rz=math.pi if back else 0.0):
        faces('znak', [([(r * x, 0, r * z) for x, z in ((0, 1.3), (0.52, 0.98), (0.86, 0.4), (0.8, -0.2), (0.5, -0.72), (0, -1.12),
                                                        (-0.5, -0.72), (-0.8, -0.2), (-0.86, 0.4), (-0.52, 0.98))], (0, 1, 0))])
        for s in (-1, 1):
            faces('oczy', [([(0, -0.05, r * 0.4), (s * r * 1.1, -0.05, r * 0.66), (s * r * 1.0, -0.05, r * 0.02),
                             (s * r * 0.42, -0.05, -r * 0.24), (0, -0.05, r * 0.02)], (0, 1, 0))])
            faces('znak', [([(s * r * 0.2, -0.1, r * 0.13), (s * r * 0.68, -0.1, r * 0.42), (s * r * 0.62, -0.1, r * 0.12)],
                            (0, 1, 0))])


def flag(x, y, h=8.5, side=1, rz=0.0, w=2.7, drop=3.6):
    """The band's flag: laced to one side of a sharpened pole (no arm, nothing hangs)."""
    with place((x, y, 0), rz=rz):
        stake('kora', (0, 0, -0.5), (0, 0, h), 0.2, 0.8)
        s = side
        er = 0.88 * min(w / 2.7, drop / 3.6)
        z1, z0 = h - 0.4, h - 0.4 - drop
        hull('sztandar', [(s * a, b, z) for b in (-0.05, 0.05) for a, z in
                          ((0.16, z1), (s * 0 + w * 0.55, z1 - 0.25), (w, z1 - 0.1), (0.16, z0), (w, z0 + 0.55))])
        for zz in (z1 - 0.25, (z0 + z1) / 2, z0 + 0.25):
            cyl('lina', (0, 0, zz), 0.27, 0.16, 5)
        emblem((s * (w * 0.52), -0.09, (z0 + z1) / 2 + 0.08), er)
        emblem((s * (w * 0.52), 0.09, (z0 + z1) / 2 + 0.08), er, True)


def torch(c, h=3.4):
    x, y, z = c
    limb('kora', (x, y, z - 0.5), (x, y, z + h), 0.15, 0.12, 5)
    cyl('metal', (x, y, z + h - 0.15), 0.2, 0.36, 5, 0.28)
    flame((x, y, z + h + 0.15), 0.5)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + h + 0.8))), 200, (1.0, 0.55, 0.25)))


def bunting(a, b, n, sag=0.9, cols=('skora_c', 'plotno2', 'skora3')):
    """A line of rags across the sally gap."""
    a, b = Vector(a), Vector(b)

    def pt(t):
        return a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
    side = Vector((-(b - a).y, (b - a).x, 0)).normalized() * 0.04
    for k in range(4):
        beam('lina', pt(k / 4), pt((k + 1) / 4), 0.07)
    for k in range(n):
        p, q = pt((k + 0.2) / n), pt((k + 0.8) / n)
        m = (p + q) / 2 - Vector((0, 0, 0.95))
        faces(cols[k % len(cols)], [([p + side, q + side, m + side], m), ([p - side, q - side, m - side], m + side)])


def planks(a, b, n, w=1.9, seed=0):
    """Boards laid over the mud."""
    rr = random.Random(seed)
    a, b = Vector((*a, 0)), Vector((*b, 0))
    ang = math.atan2(b.y - a.y, b.x - a.x)
    for k in range(n):
        p = a.lerp(b, (k + 0.5) / n)
        box('deski' if k % 3 else 'belki', (p.x + rr.uniform(-0.1, 0.1), p.y + rr.uniform(-0.15, 0.15), 0.1),
            ((b - a).length / n * rr.uniform(0.62, 0.8), w * rr.uniform(0.85, 1.1), 0.2), (0, 0, ang + rr.uniform(-0.1, 0.1)))


def jug(c, h=0.8, m='zloto'):
    x, y, z = c
    cyl(m, (x, y, z), h * 0.32, h * 0.55, 6, h * 0.42)
    cyl(m, (x, y, z + h * 0.55), h * 0.42, h * 0.45, 6, h * 0.2)


def spiked_shield(c, r=0.95, m='tarcza', tilt=0.0, spikes=5):
    """A round shield facing -Y, a spike for its boss and short ones round the rim."""
    with place(c, rx=math.pi / 2 + tilt):
        cyl(m, (0, 0, 0), r, 0.16, 8)
        cyl('metal', (0, 0, 0.14), r * 0.36, 0.14, 5)
        if spikes:
            limb('stal', (0, 0, 0.2), (0, 0, 0.2 + r * 0.95), r * 0.17, 0.0, 4)
        for k in range(spikes):
            a = math.pi / 2 + k * 2 * math.pi / spikes
            limb('stal', (r * 0.78 * math.cos(a), r * 0.78 * math.sin(a), 0.1),
                 (r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), 0.42), r * 0.14, 0.0, 3)


# ---------------------------------------------------------------- floors: nothing flat at the ground's level, every sheet has
# sloped edges whose rim goes under the ground (the camp's ground lies 0 .. 0.1 here)
def level(x, y):
    """A sheet's height: just over the game's ground, 0 on the camp's pad (r 42 round (3, -4)) and 0.1 past it."""
    return 0.1 if math.hypot(x - 3, y + 4) < 38 else 0.17


def sheet(x, y, rx, ry, rz, seed, m, n, lift=0.0):
    """A low sheet of earth with a broken outline, its rim under the ground."""
    h = (level(x, y) if math.hypot(x - 3, y + 4) + max(rx, ry) < 38 else 0.17) + lift
    rr = random.Random(seed * 7 + 3)
    with place((x, y, 0), rz=rz):
        q = [(rx * k * math.cos(a), ry * k * math.sin(a)) for a, k in
             [(2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / n, rr.uniform(0.92, 1.14) if i % 2 else rr.uniform(0.7, 0.94)) for i in range(n)]]
        p, t = [(x_ * 1.22 + 0.12 * math.copysign(1, x_), y_ * 1.22 + 0.12 * math.copysign(1, y_), -0.08) for x_, y_ in q], [(x_, y_, h) for x_, y_ in q]
        faces(m, [([p[i], p[(i + 1) % n], t[(i + 1) % n], t[i]], (0, 0, -5)) for i in range(n)] +
              [([(0, 0, h + 0.02), t[i], t[(i + 1) % n]], (0, 0, -5)) for i in range(n)])


def mud(x, y, rx, ry, rz=0.0, seed=0):
    """A trodden patch: worn earth close to the ground's colour, a darker wet middle off its centre, a crumb by the rim."""
    rr = random.Random(seed + 500)
    c, s = math.cos(rz), math.sin(rz)

    def at_(u, v):
        return x + u * c - v * s, y + u * s + v * c
    sheet(x, y, rx, ry, rz, seed, 'bloto2', 11)
    sheet(*at_(rx * rr.uniform(-0.3, 0.3), ry * rr.uniform(-0.25, 0.25)), rx * 0.52, ry * 0.5, rz + 0.3, seed + 60, 'bloto', 7, 0.06)
    q = rr.choice((-1, 1))
    if seed % 2 == 0:
        sheet(*at_(q * rx * 1.45, ry * rr.uniform(-0.6, 0.6)), 0.75, 0.42, rr.uniform(0, 3), seed + 90, 'bloto2', 5)


def straw(x, y, r, seed=0):
    """Strewn straw: a thin star of stalks."""
    rr = random.Random(seed * 5 + 1)
    n = 14
    p = [(x + r * k * math.cos(a), y + r * k * math.sin(a), z) for a, k, z in
         [(math.pi * i / 7 + rr.uniform(-0.12, 0.12), rr.uniform(0.9, 1.35) if i % 2 else 0.42, -0.02 if i % 2 else 0.13) for i in range(n)]]
    faces('sloma', [([(x, y, 0.27), p[i], p[(i + 1) % n]], (x, y, -5)) for i in range(n)])


def ruts(pts, gauge=4.2, half=0.42, seed=0):
    """Two wheel tracks along a way: broken, uneven furrows of trodden earth, each piece running out into the ground."""
    pts = [Vector((x, y, 0)) for x, y in pts]
    rr = random.Random(seed + 77)

    def along(d):
        for a, b in zip(pts, pts[1:]):
            L = (b - a).length
            if d <= L or b is pts[-1]:
                return a.lerp(b, min(1.0, d / L)), Vector((-(b - a).y, (b - a).x, 0)) / L
            d -= L
    total = sum((b - a).length for a, b in zip(pts, pts[1:]))
    for s in (-1, 1):
        d = rr.uniform(0, 2.5)
        while d < total - 2:
            L = min(rr.uniform(7.0, 14.0), total - d)
            rows = []
            for t in (0.0, rr.uniform(0.1, 0.25), rr.uniform(0.4, 0.6), rr.uniform(0.72, 0.9), 1.0):
                p, n = along(d + L * t)
                p = p + n * (s * gauge / 2 + rr.uniform(-0.22, 0.22))
                w, z = half * rr.uniform(0.7, 1.25), level(p.x, p.y)
                rows.append([p - Vector((0, 0, 0.06))] if t in (0.0, 1.0) else
                            [p + n * (w * u) + Vector((0, 0, z_)) for u, z_ in ((-1, -0.05), (-0.55, z), (0.6, z), (1, -0.05))])
            f = []
            for q in range(3):
                f += [([rows[0][0], rows[1][q], rows[1][q + 1]], (p.x, p.y, -5)), ([rows[3][q], rows[4][0], rows[3][q + 1]], (p.x, p.y, -5))]
                for u, v in ((rows[1], rows[2]), (rows[2], rows[3])):
                    f += [([u[q], v[q], v[q + 1]], (p.x, p.y, -5)), ([u[q], v[q + 1], u[q + 1]], (p.x, p.y, -5))]
            faces('bloto' if rr.random() < 0.35 else 'bloto2', f)
            d += L + rr.uniform(-0.8, 1.6)


def floors():
    """The ways and the edges of the floors: ruts from the road through the gate, mud where the band stands, straw."""
    global G
    G = 'podloga'
    ruts([(7.8, -52.6), (7.0, -45), (6.4, -36), (7.0, -26), (7.0, -18), (8.4, -12.6), (13.0, -9.6), (20.0, -9.0), (27.0, -9.4), (32.5, -8.4)], seed=1)
    ruts([(1.8, -34.2), (-1.5, -34.0), (-7.0, -33.4), (-14.0, -32.8), (-19.5, -32.9), (-23.6, -34.2)], seed=2)
    for k, (x, y, rx, ry, rz) in enumerate((
            (7.0, -21.5, 1.0, 3.2, 0.0), (24.6, -14.4, 3.0, 1.2, 0.05),        # the gate, the platform's foot
            (-14.2, -10.2, 3.4, 2.0, 0.3), (-0.4, 11.4, 4.4, 1.7, 0.1),        # the cage, the fire
            (20.4, 18.6, 3.0, 1.7, -0.1), (30.6, 17.6, 2.4, 1.5, -0.3),        # the tables
            (45.6, -6.2, 1.7, 3.6, 0.0), (-32.6, 6.2, 3.6, 2.0, 0.4),           # the stall, the west tents
            (-34.0, 29.4, 3.0, 2.6, 0.2), (36.6, 20.6, 1.9, 2.6, 0.3),          # the paddock's way in, the east tents
            (52.4, 5.2, 2.6, 3.0, 0.2), (-27.6, -15.6, 3.2, 1.9, 0.0),         # the breach; the yard: its way in,
            (-33.6, -48.0, 4.6, 1.5, 0.05), (-45.0, -42.2, 2.2, 2.8, 0.56),     # the loot, the stage,
            (-48.6, -31.0, 1.5, 3.2, 0.1), (-38.4, -23.6, 3.0, 1.5, 0.1))):   # the spears, the map
        mud(x, y, rx, ry, rz, k)
    for k, (x, y, r) in enumerate(((-13.0, -3.4, 1.1), (-19.0, -9.2, 0.9), (30.8, -12.4, 1.3), (-37.8, 34.6, 1.2), (-39.6, 5.4, 0.8), (49.6, 21.6, 1.1),
                                   (12.4, 29.4, 0.9), (-48.0, -26.6, 1.1), (-30.0, -47.6, 0.9), (-26.6, 6.6, 0.8),
                                   (1.6, 12.2, 0.8), (9.4, -21.8, 0.8), (22.6, 18.0, 0.9), (32.0, 17.2, 0.8), (-34.6, 7.2, 0.9), (-24.8, -16.2, 0.9), (-44.0, -40.6, 0.8))):
        straw(x, y, r, k)
    planks((-24.6, -34.6), (-30.4, -36.4), 5, 2.2, 8)      # boards from the yard's mouth and by the stall, the tables
    planks((43.8, -11.6), (45.0, -14.6), 4, 2.4, 9)
    planks((17.4, 17.6), (20.4, 16.9), 4, 1.8, 10)


# ---------------------------------------------------------------- the palisade, the yard's wall, the gate
FY = -18.0
WALLS = [
    [(-53.5, 40.0), (-55.5, 24.0), (-56.5, 6.0), (-55.0, -9.0), (-50.5, -15.5), (-38.0, -18.6), (-33.0, -18.5)],
    [(-22.6, -18.3), (-20.0, -18.2), (2.6, FY)],
    [(11.4, FY), (24.0, -18.4), (40.0, -17.6), (50.5, -15.0), (55.5, -6.0), (56.3, 1.0)],
    [(56.5, 9.8), (56.5, 12.0), (55.5, 26.0), (54.0, 40.0)],
]
YARD = [(-51.8, -14.6), (-54.0, -22.0), (-54.2, -33.0), (-53.6, -42.0), (-50.0, -48.4), (-44.0, -52.2), (-29.0, -52.8),
        (-22.4, -50.0), (-18.9, -46.0), (-18.0, -39.6)]


def wall(seg, rr, height, step=1.2, tall_ends=0.0):
    pts = [Vector((x, y, 0)) for x, y in seg]
    total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    n = int(total / step)
    for k in range(n + 1):
        d = total * k / n
        for i in range(len(pts) - 1):
            L = (pts[i + 1] - pts[i]).length
            if d <= L + 1e-6:
                p = pts[i].lerp(pts[i + 1], d / L)
                break
            d -= L
        h = height(p, rr)
        if rr.random() < 0.05:
            h *= 0.66      # broken stake
        lean = Vector((rr.uniform(-0.22, 0.22), rr.uniform(-0.22, 0.22), 0))
        low = -1.6 if p.x < -48 or p.y < -47 else -0.5
        stake('belki' if rr.random() < 0.22 else 'kora', p + Vector((0, 0, low)), p + lean + Vector((0, 0, h)),
              rr.uniform(0.45, 0.58))
    centre = Vector((0, 10, 0)) if seg is not YARD else Vector((-36, -36, 0))
    for zz0 in (1.6, 3.6 if seg is YARD else 4.2):
        for i in range(len(seg) - 1):
            a, b = Vector((*seg[i], zz0)), Vector((*seg[i + 1], zz0))
            if (b - a).length < 1:
                continue
            if zz0 > 3 and max(a.y, b.y) < FY + 3 and seg is not YARD:
                a.z = b.z = 3.4
            nrm = Vector((-(b - a).y, (b - a).x, 0)).normalized()
            ins = nrm if nrm.dot(centre - (a + b) / 2) > 0 else -nrm
            beam('deski', a + ins * 0.58, b + ins * 0.58, 0.28, 0.42)


def palisade():
    global G
    G = 'palisada'
    rr = random.Random(11)

    def height(p, rr):
        gate_ = min(abs(p.x - 2.6), abs(p.x - 11.4)) < 3 and p.y < FY + 1
        front = p.y < FY + 2.5 and abs(p.x) < 49.0
        return (rr.uniform(4.6, 5.7) if front else rr.uniform(6.0, 7.3)) + (1.2 if gate_ else 0)
    for k, seg in enumerate(WALLS):
        wall(seg, rr, height, 1.32 if k in (0, 3) else 1.2)
    # the east breach: three stakes knocked flat outward
    for y, ang in ((2.4, 0.25), (5.0, -0.15), (7.6, 0.4)):
        base = Vector((57.0, y, 0.5))
        tipp = base + Vector((5.6 * math.cos(ang), 5.6 * math.sin(ang), 0.1))
        limb('kora', base, tipp, 0.48, 0.44, 5)         # (whole: its foot shows)
        limb('sloj', tipp, tipp + (tipp - base).normalized() * 1.2, 0.44, 0.0, 5)
    # gaps closed with what the wagons gave: side boards and market canvas
    box('woz_farba', (-13.5, -18.95, 2.4), (3.0, 0.22, 1.0), (0, 0.06, 0.03))
    box('deski', (-13.2, -18.95, 3.5), (2.7, 0.22, 0.7), (0, -0.08, 0.03))
    for x0, y, m, m2 in ((-6.4, -18.75, 'plotno2', 'lata2'), (31.0, -18.5, 'skora3', 'skora_c')):
        box(m, (x0 + 1.24, y, 2.9), (3.1, 0.1, 2.5), (0.04, 0, 0.0))
        cloth_patch(m2, lambda u, v: (x0 + u, y, v), 1.8, 2.7, 0.6, 0.6, int(x0) + 9, (x0, 0, 2.9), 0.16)
        ragged(m, (x0 - 0.3, y - 0.05), (x0 + 2.8, y - 0.05), 5, 1.68, 0.6, (0, -1), 5)
        beam('lina', (x0 - 0.5, y - 0.05, 4.2), (x0 + 3.0, y - 0.05, 4.2), 0.09)
    spiked_shield((26.4, -19.05, 3.3), 0.95, 'skora_c')
    spiked_shield((-9.6, -18.72, 3.2), 0.9, 'tarcza')
    wheel((18.6, -19.1, 3.0), 1.3, (math.pi / 2 - 0.05, 0, 0.0))
    wheel((-2.6, -18.75, 2.9), 1.3, (math.pi / 2 - 0.05, 0.4, 0.0))


def yard_wall():
    """The strippers' yard (the Elite's place): the palisade carried on round it, open to the road's side by the wagon
    and through the sally gap into the camp."""
    global G
    G = 'palisada_dziedzinca'
    wall(YARD, random.Random(12), lambda p, rr: rr.uniform(4.4, 5.7), 1.28)
    # the gap's posts and the yard's mouth
    for x, y, h in ((-33.2, -18.5, 7.4), (-22.4, -18.3, 7.4), (-18.0, -38.8, 7.4), (-18.3, -27.2, 7.4)):
        limb('kora', (x, y, -0.6), (x, y, h), 0.62, 0.55, 6)
        limb('sloj', (x, y, h), (x, y, h + 1.2), 0.55, 0.0, 6)
        cyl('lina', (x, y, h - 1.4), 0.66, 0.4, 6)
    for x, y, dx, dy in ((-33.2, -18.5, 0.0, -0.85), (-22.4, -18.3, 0.0, -0.85), (-18.0, -38.8, 0.0, 0.85), (-18.3, -27.2, 0.0, -0.85)):
        lantern((x + dx, y + dy, 4.2), 0.66, True)      # strapped to the post, not hanging
        box('drewno', (x + dx * 0.85, y + dy * 0.85, 3.72), (0.5, 0.5, 0.12), (0, 0, math.atan2(dy, dx)))


def gate():
    global G
    G = 'brama'
    for x in (1.6, 12.4):
        limb('kora', (x, -13.0, -0.5), (x, -13.0, 10.2), 0.8, 0.7, 6)
        limb('sloj', (x, -13.0, 10.2), (x, -13.0, 11.7), 0.7, 0.0, 6)
        for zz in (2.5, 7.4):
            cyl('lina', (x, -13.0, zz), 0.86, 0.5, 6)
    beam('drewno', (0.4, -13.0, 9.0), (13.6, -13.0, 9.0), 0.6, 0.8)
    beam('drewno', (0.8, -13.0, 7.9), (13.2, -13.0, 7.9), 0.35, 0.5)
    for x in (4.2, 9.8):      # short studs between the two beams
        beam('drewno', (x, -13.0, 7.9), (x, -13.0, 9.0), 0.4)
    # the band's cloth stretched over the beams
    hull('sztandar', [(x, y, z) for y in (-13.62, -13.5) for x, z in
                      ((4.7, 9.7), (9.3, 9.8), (4.9, 6.6), (7.1, 5.9), (9.2, 6.8))])
    emblem((7.0, -13.68, 8.0), 1.25)
    emblem((7.0, -13.44, 8.0), 1.25, True)
    for k in range(3):       # traders' boards nailed up as trophies, blank paint
        for x0, m in ((1.6, 'woz_farba'), (12.4, 'p_ziel')):
            box(m if k != 1 else 'deski', (x0, -13.85, 4.0 + k * 0.85), (2.1 - 0.3 * k, 0.16, 0.62), (0, 0.12 * (k - 1), 0))
    # open doors (stake-and-plank), swung inward
    for hx, sgn in ((2.6, 1), (11.4, -1)):
        ang = sgn * math.radians(70)
        with place((hx, -12.6, 0), rz=ang):
            for k in range(5):
                u = sgn * (0.45 + k * 0.85)
                stake('kora', (u, 0, 0.1), (u, 0, 5.4 + 0.3 * (k % 2)), 0.38, 0.8)
            for zz in (1.2, 4.2):
                beam('deski', (sgn * 0.1, 0.42, zz), (sgn * 4.3, 0.42, zz), 0.25, 0.5)
    for x, m in ((1.6, 'skora_c'), (12.4, 'tarcza')):
        spiked_shield((x, -13.86, 6.85), 0.72, m)
    for x in (1.6, 12.4):
        lantern((x, -14.25, 3.0), 0.7, True)
        box('drewno', (x, -14.1, 2.5), (0.55, 0.7, 0.12))
    torch((-0.6, -14.8, 0.0), 3.8)
    torch((14.6, -14.8, 0.0), 3.8)


def fighting_platform():
    """East of the gate, on the palisade's inside: a deck at 5.2 (8 studs in the game) with a ladder at its east end, a
    breastwork of stakes and spiked shields leaning out over the fence, a hide roof over the watchman's half."""
    global G
    G = 'podest'
    x0, x1, yf, yb, z = PLAT
    rr = random.Random(77)
    for x, zf, zb in ((x0 + 0.2, 9.3, 10.7), ((x0 + x1) / 2 + 0.2, 9.3, 10.7), (x1 - 0.2, 7.6, 7.2)):
        limb('kora', (x, yf + 0.3, -0.4), (x, yf + 0.3, zf), 0.27, 0.2, 5)
        limb('kora', (x, yb - 0.2, -0.4), (x, yb - 0.2, zb), 0.27, 0.2, 5)
        beam('belki', (x, yf - 0.2, z - 0.4), (x, yb + 0.2, z - 0.4), 0.32, 0.36)
    for x, s in ((x0 + 0.2, 1), (x1 - 0.2, -1)):
        beam('belki', (x, yb - 0.2, 3.0), (x + s * 1.5, yb - 0.2, z - 0.5), 0.24)
    n = 5
    for k in range(n):
        y = yf + (yb - yf) * (k + 0.5) / n
        boxr('deski' if k % 3 else 'belki', x0 + rr.uniform(-0.25, 0.1), x1 + rr.uniform(-0.1, 0.05), y - 0.37, y + 0.37, z - 0.22, z)
    for k in range(9):          # the breastwork
        x = x0 + 0.25 + k * (x1 - x0 - 0.5) / 8
        stake('belki' if k % 3 == 1 else 'kora', (x, yf + 0.1, z - 0.9), (x + rr.uniform(-0.15, 0.15), yf - 1.15, z + 2.3 + rr.uniform(-0.3, 0.5)),
              0.36, 1.0)
    for x, r, m in ((x0 + 0.9, 0.95, 'tarcza'), (x0 + 3.1, 1.1, 'skora_c'), (x0 + 5.2, 0.9, 'p_ziel')):
        spiked_shield((x, yf - 1.17, z + 1.05), r, m, 0.36)
    # the back rail to the roof's end, the west end's
    beam('kora', (x0, yb - 0.2, z + 1.9), ((x0 + x1) / 2 + 0.3, yb - 0.2, z + 1.8), 0.2)
    beam('kora', (x0 + 0.2, yf + 0.2, z + 1.9), (x0 + 0.2, yb - 0.1, z + 1.9), 0.2)
    # the roof of hides
    xa, xb = x0 - 0.5, (x0 + x1) / 2 + 0.8
    ya, yc, za, zc = yf - 0.5, yb + 0.5, 9.25, 11.0
    for i in range(2):
        u0, u1 = xa + (xb - xa) * i / 2, xa + (xb - xa) * (i + 1) / 2
        hull('skora3', [(u, y, h - t) for u, d in ((u0, -0.1 * i), (u1, -0.1 * (1 - i))) for y, h in ((ya, za + d), (yc, zc + d)) for t in (0, 0.14)])
    ragged('skora3', (xa, ya), (xb, ya), 6, za - 0.06, 0.75, (0, -1), 11)
    for k, (u, v) in enumerate(((1.2, 0.35), (3.4, 0.6))):
        cloth_patch(('skora_c', 'lata2')[k], lambda p, q: (xa + p, ya + (yc - ya) * q, za + (zc - za) * q), u, v, 0.8, 0.2, 21 + k, (xa, yf, 5), 0.14)
    # on the deck: spears at hand, stones to throw, a horn; a lantern strapped to the post by the ladder
    for k in range(3):
        x = x1 - 2.1 + k * 0.35
        beam('drewno', (x, yf + 1.0, z), (x + 0.1, yf - 0.35, z + 4.2), 0.13)
        limb('stal', (x + 0.1, yf - 0.35, z + 4.1), (x + 0.12, yf - 0.6, z + 5.0), 0.16, 0.0, 4)
    for k, (x, y) in enumerate(((x0 + 1.0, yb - 0.9), (x0 + 1.7, yb - 0.8), (x0 + 1.3, yb - 1.4))):
        rock('kamien' if k else 'kamien2', (x, y, z + 0.25), (0.42, 0.38, 0.34), 500 + k, 7)
    lantern((x1 - 0.2, yb + 0.25, 3.4), 0.7, True)
    box('drewno', (x1 - 0.2, yb + 0.1, 2.9), (0.5, 0.6, 0.12))
    # the ladder at the east end
    yl = (yf + yb) / 2 + 0.2
    for s in (-0.7, 0.7):
        beam('deski', (x1 + 1.75, yl + s, 0), (x1 + 0.1, yl + s, z + 0.9), 0.22)
    for k in range(6):
        t = (k + 0.6) / 7
        beam('deski', (x1 + 1.75 - 1.65 * t, yl - 0.8, (z + 0.9) * t), (x1 + 1.75 - 1.65 * t, yl + 0.8, (z + 0.9) * t), 0.18)
    flag(x1 - 0.3, yf + 0.6, 13.6, 1, 0.0, 2.7, 3.8)


PLAT = (13.4, 20.6, -17.3, -13.4, 5.2)      # x0, x1, front y, back y, the deck's height (tools/kit/world_models.py)


def barricade():
    """Outside, under the platform: a wagon's side, crates and barrels behind a log set with spikes, all pointing out."""
    global G
    G = 'barykada'
    abatis(18.8, -23.2, 0.08)
    with place((18.6, -21.6, 0), rz=0.05):
        for k in range(3):
            box(('woz2_farba', 'deski', 'woz_farba')[k], (0.12 * k - 0.4, -0.1 - 0.05 * k, 0.45 + 0.8 * k), (4.8 - 0.7 * k, 0.2, 0.72), (-0.16, 0.03 * (k - 1), 0))
        for x in (-2.2, 1.5):
            stake('belki', (x, 0.15, -0.3), (x + 0.1, 0.3, 3.0), 0.2, 0.7)
        spiked_shield((-0.5, -0.34, 1.6), 0.85, 'tarcza', -0.15)
        crate((2.6, 0.25, 0.75), 1.5, 0.2)
        crate((2.7, 0.3, 2.0), 1.0, -0.2)
        barrel((-3.4, 0.2, 0), 2.0, 0.75)


# ---------------------------------------------------------------- on the road before the camp
def abatis(x, y, rz, n=6):
    """Sharpened poles leaning over a log, all one way: the toll barrier dragged half off the road."""
    with at(x, y, 0.72, 0, 0, rz):
        limb('kora', (-n * 0.85, 0, 0.75), (n * 0.85, 0, 0.75), 0.6, 0.55, 6)
        for k in range(n):
            u = -n * 0.85 + 0.9 + k * 1.55
            stake('belki' if k % 2 else 'kora', (u, 2.0, -0.2), (u + (k - 2.5) * 0.42, -1.9 + 0.5 * (k % 3), 2.9 + 0.5 * (k % 3)), 0.33, 1.0)
        for u in (-2.6, 2.2):
            cyl('lina', (u, 0, 0.75), 0.68, 0.4, 6, None, (0, math.pi / 2, 0))


def spilled_cargo():
    global G
    G = 'ladunek'
    rr = random.Random(21)
    # by the overturned wagon: what the bandits have not carried in yet
    with at(-9.6, -27.4, P):
        barrel((-3.6, 4.0, 0), 3.0)
        barrel((-1.0, 4.6, 0), 2.6)
        barrel((4.6, 0.6, 1.1), 3.0, rot=(math.pi / 2, 0, 0.9))
        crate((-3.4, 0.4, 1.2), 2.4, 0.4, fine=True)
        crate((-1.2, -1.2, 1.0), 2.0, -0.3)
        crate((2.2, 3.4, 1.0), 2.0, 0.7)
        bolt('sukno_f', (-4.6, -2.6, 0.55), 3.2, 0.52, 0.5)
        bolt('sukno_t', (-2.4, -3.6, 0.55), 3.2, 0.52, -0.3)
        bolt('sukno_s', (3.0, -3.0, 0.55), 3.0, 0.55, 1.5)
        hull('sukno_s', [(3.0, -4.5, 0.1), (3.0, -1.5, 0.1), (8.6, -4.2, 0.1), (8.6, -1.6, 0.1),
                         (3.0, -4.5, 0.32), (3.0, -1.5, 0.32), (8.6, -4.2, 0.26), (8.6, -1.6, 0.26)])
        for k in range(8):      # green apples from the burst crate
            apple((-3.4 + rr.uniform(-0.8, 0.8), 0.4 + rr.uniform(-0.8, 0.8), 2.4), 0.36)
        for k in range(9):
            apple((-2.6 + rr.uniform(-2.6, 2.4), -1.9 + rr.uniform(-1.6, 1.2), 0.15), 0.36)
        sack((0.8, 1.0, 0), 1.0, (0.3, 0, 0), 3)
        sack((6.2, 3.4, 0), 0.9, (0, -0.3, 0.3), 4)
    abatis(-7.0, -38.0, 0.35)
    abatis(20.5, -37.0, -0.3)


# ---------------------------------------------------------------- the chief's pavilion
def great_hide(angs, r, z0, Ht, n):
    """Dark hides sewn together and thrown over the roof's side to the gate, a rope along their upper edge."""
    def pt(i, u, v, off):
        p, q = [Vector((r * math.cos(angs[i % n] + k * 2 * math.pi / n), r * math.sin(angs[i % n] + k * 2 * math.pi / n), z0)) for k in (0, 1)]
        g = p.lerp(q, u)
        return g.lerp(Vector((0, 0, Ht)), v) + Vector((g.x, g.y, r * 0.9)).normalized() * off
    # panel: the upper edge's v at its two sides, the torn lower edge (u, v) from right to left
    parts = ((9, 0.45, 0.60, 0.66, ((1, 0.17), (0.8, 0.12), (0.62, 0.25), (0.45, 0.31)), 'skora3'),
             (10, 0.0, 0.66, 0.72, ((1, 0.12), (0.72, 0.09), (0.5, 0.17), (0.25, 0.06), (0, 0.17)), 'skora_c'),
             (11, 0.0, 0.72, 0.67, ((1, 0.10), (0.6, 0.13), (0.3, 0.10), (0, 0.12)), 'skora_c'),
             (0, 0.0, 0.67, 0.70, ((1, 0.21), (0.8, 0.10), (0.55, 0.16), (0.3, 0.03), (0, 0.10)), 'skora3'),
             (1, 0.0, 0.70, 0.58, ((0.6, 0.36), (0.35, 0.24), (0.2, 0.30), (0, 0.21)), 'skora_c'))
    for i, u0, v0, v1, low, m in parts:
        u1 = low[0][0]
        top = [pt(i, u0, v0, 0.14), pt(i, u1, v1, 0.14)]
        faces(m, [(top + [pt(i, u, v, 0.14) for u, v in low], (0, 0, 2))] +
              [([pt(i, *a, 0.14), pt(i, *b, 0.14), pt(i, *b, -0.02), pt(i, *a, -0.02)], pt(i, 0.5, 0.45, 0.0)) for a, b in zip(low, low[1:])])
        beam('lina', pt(i, u0, v0 - 0.02, 0.18), pt(i, u1, v1 - 0.02, 0.18), 0.13)
    for i, u, v, su, sv, m in ((10, 0.55, 0.38, 0.3, 0.09, 'lata2'), (11, 0.42, 0.27, 0.26, 0.07, 'skora3'), (0, 0.5, 0.42, 0.28, 0.08, 'skora_c')):
        cloth_patch(m, lambda a, b: pt(i, a, b, 0.14), u, v, su, sv, i + 3, (0, 0, 4), 0.06)


def pavilion(R_=7.4, Hw=5.2, Ht=14.0, n=12, stripes='czerw'):
    """The chief's tent, open: a door of 5.9 x 7 studs in the game, the light, the bed and the coffer inside."""
    a, b = STRIPES[stripes]
    ent = -math.pi / 2
    angs = [ent + math.pi / n + 2 * math.pi * i / n for i in range(n)]
    Q = lambda an, r, z: (r * math.cos(an), r * math.sin(an), z)  # noqa: E731
    rr_ = R_ + 0.6
    for i in range(n):
        a0 = angs[i]
        a1 = a0 + 2 * math.pi / n
        m = a if i % 2 == 0 else b
        if i < n - 1:
            hull(m, [Q(an, r, z) for an in (a0, a1) for r in (R_, R_ - 0.16) for z in (-0.1, Hw)])
        else:       # the door: two flaps tied back, the lintel cloth above
            hull(m, [Q(an, r, z) for an in (a0, a1) for r in (R_, R_ - 0.16) for z in (Hw - 0.55, Hw)])
            for aa, sgn in ((a0, 1), (a1, -1)):
                am = aa + sgn * 0.05
                hull(b, [Q(aa, R_, Hw), Q(aa + sgn * 0.16, R_, Hw - 0.1), Q(aa, R_, 0), Q(aa, R_ + 0.15, 0),
                         Q(am, R_ + 0.4, 0.8), Q(am, R_ + 0.42, 1.8)])
                cyl('lina', Q(am, R_ + 0.18, 1.8), 0.34, 0.16, 5)
        hull(m, [Q(a0, rr_, Hw - 0.3), Q(a1, rr_, Hw - 0.3), (0, 0, Ht), Q(a0, rr_, Hw - 0.5), Q(a1, rr_, Hw - 0.5),
                 (0, 0, Ht - 0.3)])
        mid = (a0 + a1) / 2
        scallops(Q(a0, rr_ + 0.02, 0)[:2], Q(a1, rr_ + 0.02, 0)[:2], 2, Hw - 0.32, 0.7, b if i % 2 == 0 else a, m,
                 (math.cos(mid), math.sin(mid)))
        if i % 2 == 1 and i < n - 1:
            beam('lina', Q(a0, rr_, Hw - 0.4), Q(a0, rr_ + 2.8, 0.1), 0.07)
    beam('drewno', (0, 0, 0), (0, 0, Ht + 2.6), 0.3)
    cyl('zloto_c', (0, 0, Ht + 2.5), 0.3, 0.45, 6, 0.0)
    hull('sztandar', [(0.15, y, z) for y in (0, 0.06) for z in (Ht + 2.4, Ht + 1.0)] + [(3.0, 0.2, Ht + 1.7)])
    # weathered: patches on the roof and the walls
    for i, u, v, su, sv, pm in ((9, 0.5, 0.42, 0.3, 0.11, 'skora3'), (2, 0.5, 0.18, 0.24, 0.09, 'lata'),
                                (7, 0.5, 0.25, 0.25, 0.1, 'lata2')):
        p, q = Vector(Q(angs[i], rr_, Hw - 0.3)), Vector(Q(angs[i] + 2 * math.pi / n, rr_, Hw - 0.3))
        cloth_patch(pm, lambda u_, v_: p.lerp(q, u_).lerp(Vector((0, 0, Ht)), v_), u, v, su, sv, i, (0, 0, 4), 0.06)
    great_hide(angs, rr_, Hw - 0.3, Ht, n)
    # the awning over the seat: its back edge sewn along the roof just over the eave, narrower than the front, so both
    # corners lie on the roof; its sides on rafters, its front on two poles
    y1, hw, hb, ns = -R_ - 3.7, 4.2, 3.4, 7

    def back(x):
        c1, s1 = rr_ * math.sin(math.pi / n), rr_ * math.cos(math.pi / n)      # the door panel's corner on the eave
        t = max(0.0, abs(x) - c1) / (rr_ * math.sin(3 * math.pi / n) - c1)
        y = -s1 + t * (s1 - rr_ * math.cos(3 * math.pi / n))
        return Vector((x * 0.95, y * 0.95, Hw - 0.3 + (Ht - Hw + 0.3) * 0.05 + 0.12))
    for i in range(ns):
        t0, t1 = -1 + 2 * i / ns, -1 + 2 * (i + 1) / ns
        A, B, C, D = back(t0 * hb), back(t1 * hb), Vector((t1 * hw, y1, Hw - 0.45)), Vector((t0 * hw, y1, Hw - 0.45))
        dn = Vector((0, 0, -0.14))
        faces(b if i % 2 == 0 else a, [([A, B, C], (0, -9, 0)), ([A, C, D], (0, -9, 0)), ([A + dn, B + dn, C + dn], (0, -9, 20)),
                                       ([A + dn, C + dn, D + dn], (0, -9, 20))] +
              ([([A, D, D + dn, A + dn], (0, -9, 5))] if i == 0 else [([B, C, C + dn, B + dn], (0, -9, 5))] if i == ns - 1 else []))
    scallops((-hw, y1 - 0.02), (hw, y1 - 0.02), ns, Hw - 0.45, 0.65, a, b, (0, -1))
    for sx in (-1, 1):
        beam('drewno', (sx * (hw - 0.2), y1 + 0.2, 0), (sx * (hw - 0.2), y1 + 0.2, Hw - 0.3), 0.28)
        beam('drewno', (sx * (hw - 0.2), y1 + 0.35, Hw - 0.7), back(sx * (hb - 0.2)) - Vector((0, 0, 0.3)), 0.2)
        lantern((sx * (hw - 0.2), y1 - 0.12, 2.9), 0.6, True)
    beam('drewno', (-hw - 0.2, y1 + 0.2, Hw - 0.74), (hw + 0.2, y1 + 0.2, Hw - 0.74), 0.24)
    # inside: rug, bed under a fur, coffer, a lamp
    boxr('dywan', -3.0, 3.0, -5.6, 1.6, 0.0, 0.14)
    for y in (-5.6, 1.2):
        boxr('dywan2', -3.0, 3.0, y, y + 0.4, 0.0, 0.18)
    boxr('drewno', -5.4, -1.2, 3.0, 5.4, 0.0, 0.75)
    boxr('worek', -5.2, -1.4, 3.1, 5.3, 0.75, 1.0)
    boxr('p_nieb', -4.1, -1.35, 3.0, 5.4, 0.8, 1.12)
    blob('swieca', (-4.8, 4.2, 1.15), (0.45, 0.8, 0.25), 5, 8)
    with place((2.2, 4.4, 0), rz=-0.4):
        chest((0, 0, 0), 0, True, 0.8)
    crate((4.6, 2.2, 0.75), 1.5, 0.3, m='beczka')
    lantern((0, -0.42, 2.9), 0.75, True)        # on the middle pole: the door glows


def chief_tent():
    global G
    G = 'namiot_herszta'
    TX, TY, RR = 0.0, 28.0, 7.4
    with place((TX, TY, 0)):
        pavilion(RR)
    ay = TY - RR - 3.7
    boxr('deski', TX - 4.3, TX + 4.3, ay + 0.3, TY - RR + 0.3, -0.1, 0.32)
    boxr('dywan', TX - 1.5, TX + 1.5, ay - 1.3, TY - RR + 0.2, 0.0, 0.4)
    for s in (-1, 1):
        boxr('dywan2', TX + s * 1.5 - 0.12, TX + s * 1.5 + 0.12, ay - 1.32, TY - RR + 0.2, 0.0, 0.44)
    with at(TX + 2.75, ay + 2.2, P):     # the chief's seat beside the way in: a tall plank chair, a trader's sign on top
        z = 0.48
        boxr('drewno', -1.15, 1.15, -0.8, 0.8, z, z + 1.45)
        boxr('sukno_t', -0.95, 0.95, -0.85, 0.7, z + 1.45, z + 1.68)
        boxr('drewno', -1.15, 1.15, 0.6, 0.95, z, z + 4.7)
        boxr('sukno_t', -0.8, 0.8, 0.5, 0.62, z + 2.0, z + 4.2)
        for s in (-1, 1):
            boxr('belki', s * 1.0 - 0.18, s * 1.0 + 0.18, -0.8, 0.7, z + 2.3, z + 2.6)
            boxr('belki', s * 1.0 - 0.18, s * 1.0 + 0.18, -0.8, -0.45, z + 1.2, z + 2.4)
            cyl('zloto_c', (s * 1.0, 0.78, z + 4.7), 0.28, 0.55, 5, 0.0)
    with at(TX - 2.8, ay + 2.0, P):
        with place((0, 0, 0.48)):
            chest((0.0, 0.2, 0), 0.15)
            crate((0.4, 0.3, 2.1), 0.9, 0.5)
    for s in (-1, 1):
        flag(TX + s * 6.6, ay - 1.8, 8.6, s, 0.0)
        torch((TX + s * 5.4, ay - 2.2, 0.0), 3.4)


# ---------------------------------------------------------------- tents
def open_tent(L=7.6, W=6.0, H=5.2, stripes='plotno', n=4, sag=0.3, bed='p_nieb', seed=0):
    """A ridge tent of stall canvas, its ridge along X, open at +X: a door 5.5 studs high in the game and a bedroll in it."""
    a = b = PLAIN[stripes][0]
    xs = [-L / 2 + L * i / n for i in range(n + 1)]
    t = 0.12

    def hh(x):
        return H - sag * math.sin(math.pi * (x + L / 2) / L)
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        h0, h1 = hh(x0), hh(x1)
        f = []
        for s in (-1, 1):
            f.append(([(x0, s * W / 2, -0.1), (x1, s * W / 2, -0.1), (x1, 0, h1), (x0, 0, h0)], ((x0 + x1) / 2, 0, 0)))
            f.append(([(x0, s * (W / 2 - t), -0.1), (x1, s * (W / 2 - t), -0.1), (x1, 0, h1 - t * 1.6), (x0, 0, h0 - t * 1.6)],
                      ((x0 + x1) / 2, s * W, H)))
            if i == n - 1:      # the canvas' edge at the door
                f.append(([(x1, s * W / 2, -0.1), (x1, 0, h1), (x1, 0, h1 - t * 1.6), (x1, s * (W / 2 - t), -0.1)], (0, 0, 1)))
        faces(a if i % 2 == 0 else b, f)
    ex = L / 2
    for k, (s, x, v) in enumerate(((1, -1.7, 0.62), (1, 1.3, 0.3), (-1, -0.6, 0.35), (-1, 1.9, 0.68))):
        cloth_patch(PLAIN[stripes][1][(k + seed) % 3], lambda p, q: (p, s * W / 2 * (1 - q), hh(p) * q - 0.1 * (1 - q)),
                    x + 0.25 * (seed % 3 - 1), v, 1.05 - 0.15 * k, 0.19, seed * 9 + k, (0, 0, 0), 0.1)
    faces('lata', [([(-ex + 0.05, -W / 2, -0.1), (-ex + 0.05, W / 2, -0.1), (-ex + 0.05, 0, H)], (0, 0, 1)),
                   ([(-ex + 0.12, -W / 2, -0.1), (-ex + 0.12, W / 2, -0.1), (-ex + 0.12, 0, H)], (-L, 0, 1))])
    for s in (-1, 1):           # the door's flaps turned back over the slopes
        hull(b, [(ex - 0.02, s * W * 0.5, 0.0), (ex - 0.02, s * W * 0.12, H * 0.75), (ex + 0.3, s * W * 0.5, 0.3),
                 (ex - 1.1, s * (W * 0.5 + 0.12), 0.35), (ex + 0.12, s * (W * 0.3), H * 0.45)])
    beam('drewno', (-L / 2 - 0.5, 0, H + 0.08), (L / 2 + 0.5, 0, H + 0.08), 0.22)
    beam('drewno', (-L / 2 - 0.2, 0, 0), (-L / 2 - 0.2, 0, H + 0.2), 0.22)
    beam('drewno', (L / 2 + 0.25, 0.0, 0), (L / 2 + 0.25, 0.0, H + 0.2), 0.2)
    for sy in (-1, 1):
        for xx in (-L / 2 + 0.6, L / 2 - 0.6):
            beam('lina', (xx, sy * (W / 2 - 0.5), 0.9), (xx, sy * (W / 2 + 1.0), 0.0), 0.06)
    # inside
    boxr('lata2', -L / 2 + 0.2, L / 2 - 0.2, -W / 2 + 0.3, W / 2 - 0.3, 0.0, 0.2)
    with place((-0.6, 1.1, 0.2), rz=0.06):
        boxr(bed, -2.0, 1.6, -0.62, 0.62, 0.0, 0.25)
        cyl('worek', (-2.1, -0.6, 0.32), 0.3, 1.2, 6, None, (-math.pi / 2, 0, 0))
    sack((-2.4, -1.3, 0.18), 0.55, (0, 0, seed), seed + 80)


TENTS = [(-42.8, 3.4, 0.1, 'skory', 'p_ziel'), (-25.5, 11.0, math.pi + 0.5, 'plotno', 'p_nieb'),
         (-44.0, -8.0, 0.55, 'ciemne', 'p_nieb'), (42.0, 18.0, math.pi + 0.15, 'plotno', 'p_ziel'),
         (40.0, 31.0, math.pi + 0.35, 'skory', 'sukno_t'), (16.0, 34.0, -math.pi / 2 + 0.2, 'ciemne', 'lata')]


def tents():
    global G
    G = 'namioty'
    for k, (x, y, rz, st, bed) in enumerate(TENTS):
        with place((x, y, 0), rz=rz):
            open_tent(7.6 if k % 2 == 0 else 7.0, 6.0, 5.2 if k % 2 == 0 else 4.9, st, 4, 0.3, bed, k)


# ---------------------------------------------------------------- fires
def campfire():
    """The camp's fire on the plaza's west rim: a low pit, a spit, logs to sit on, turned to the open middle."""
    global G
    G = 'ognisko'
    cx, cy = 0.0, 4.0
    with at(cx, cy, 0.8):
        for k in range(9):
            a = k * 2 * math.pi / 9
            rock('kamien' if k % 3 else 'kamien2', (2.1 * math.cos(a), 2.1 * math.sin(a), 0.25), (0.62, 0.5, 0.42), 40 + k, 8)
        cyl('popiol', (0, 0, 0.0), 1.8, 0.2, 8)
        for k in range(5):
            a = k * 2 * math.pi / 5
            limb('drewno', (1.5 * math.cos(a), 1.5 * math.sin(a), 0.2), (0.2 * math.cos(a), 0.2 * math.sin(a), 1.2), 0.24, 0.18, 5)
        flame((0, 0, 0.3), 1.35)
        flame((0.55, 0.3, 0.3), 0.95)
        flame((-0.5, -0.3, 0.3), 1.0)
        for sx in (-2.7, 2.7):      # forked stakes under the spit
            limb('kora', (sx, 0, -0.3), (sx, 0, 2.6), 0.16, 0.14, 5)
            for q in (-0.35, 0.35):
                limb('kora', (sx, 0, 2.5), (sx, q, 3.1), 0.11, 0.09, 4)
        beam('metal', (-3.3, 0, 2.75), (3.3, 0, 2.75), 0.12)
        blob('pieczen', (0, 0, 2.75), (1.15, 0.55, 0.52), 8, 11)
        LIGHTS.append((tuple(XF @ Vector((0, 0, 3.0))), 1900, (1.0, 0.5, 0.2)))
    for x, y, rz in ((-4.2, 5.4, 1.35), (-2.6, 0.2, 0.75), (-1.0, 8.2, -0.15)):
        with at(x, y, 0.72, 0, 0, rz):
            limb('kora', (-2.0, 0, 0.5), (2.0, 0, 0.5), 0.58, 0.55, 6)
            cyl('sloj', (2.0, 0, 0.5), 0.48, 0.04, 6, None, (0, math.pi / 2, 0))
    with at(1.0, -0.4, P):
        cyl('kora', (0, 0, 0), 0.75, 1.5, 7)
        cyl('sloj', (0, 0, 1.5), 0.68, 0.05, 7)
        cyl('metal', (0.2, 0, 1.55), 0.22, 0.42, 6)


def tripod_pot(x, y, s=0.72):
    """A pot on a tripod over embers."""
    with at(x, y, s):
        for k in range(3):
            a = k * 2 * math.pi / 3 + 0.5
            beam('kora', (1.7 * math.cos(a), 1.7 * math.sin(a), 0), (-0.15 * math.cos(a), -0.15 * math.sin(a), 4.3), 0.18)
        beam('metal', (0, 0, 4.0), (0, 0, 2.5), 0.07)
        cyl('metal', (0, 0, 1.25), 0.75, 1.2, 8, 1.05)
        cyl('pieczen2', (0, 0, 2.35), 0.95, 0.12, 8)
        cyl('popiol', (0, 0, 0.0), 1.2, 0.2, 7)
        flame((0, 0, 0.2), 0.62)
        for k in range(6):
            a = k * 2 * math.pi / 6
            rock('kamien' if k % 2 else 'kamien2', (1.45 * math.cos(a), 1.45 * math.sin(a), 0.2), (0.42, 0.36, 0.34), 70 + k, 7)


def second_fire():
    global G
    G = 'ognisko2'
    cx, cy = -35.5, 0.5
    tripod_pot(cx, cy, 0.8)
    LIGHTS.append((tuple(XF @ Vector((cx, cy, 2.0))), 800, (1.0, 0.5, 0.2)))
    for x, y, rz in ((cx - 0.6, cy + 2.9, 0.2), (cx + 2.8, cy - 0.8, 1.7)):
        with at(x, y, 0.7, 0, 0, rz):
            limb('kora', (-1.8, 0, 0.5), (1.8, 0, 0.5), 0.55, 0.52, 6)
    tripod_pot(-14.0, 25.0, 0.72)


# ---------------------------------------------------------------- loot being sorted
def table(L=5.0, D=1.7, H=1.72):
    boxr('deski', -L / 2, L / 2, -D / 2, D / 2, H - 0.16, H)
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam('drewno', (sx * (L / 2 - 0.35), sy * (D / 2 + 0.1), 0), (sx * (L / 2 - 0.55), sy * (D / 2 - 0.3), H - 0.1), 0.18)
        boxr('drewno', sx * (L / 2 - 0.45) - 0.09, sx * (L / 2 - 0.45) + 0.09, -D / 2 + 0.1, D / 2 - 0.1, H - 0.4, H - 0.14)


def coins(x, y, z, seed, n=5):
    rr = random.Random(seed)
    for k in range(n):
        cyl('zloto', (x + rr.uniform(-0.45, 0.45), y + rr.uniform(-0.3, 0.3), z), 0.13, rr.choice((0.1, 0.22, 0.36)), 5)


def sorting():
    """The heart of the camp: a market awning on the plaza's north rim, two long tables of robbed goods under it, all
    counted into heaps; the band's cloth spread flat in the open middle, for the sharing out."""
    global G
    G = 'sortownia'
    H = 1.72
    with place((25.5, 25.2, 0), rz=-0.12):
        market_awning(12.0, 5.2, 5.4, 4.3, 'ziel', 10)
        # shelves at the back: bolts of cloth by colour, jars, caskets
        for z in (1.1, 2.4):
            boxr('deski', -5.4, 5.4, -1.0, -0.1, z, z + 0.14)
        for x in (-5.4, -1.8, 1.8, 5.4):
            boxr('drewno', x - 0.12, x + 0.12, -1.05, -0.05, 0, 3.4)
        for k, m in enumerate(('sukno_f', 'sukno_t', 'sukno_s', 'p_nieb', 'p_ziel', 'sukno_f', 'sukno_t', 'p_musz', 'sukno_s')):
            bolt(m, (-4.6 + (k % 5) * 0.78 + (3.9 if k > 4 else 0), -0.55, 1.58 if k < 5 else 2.86), 0.95, 0.32, math.pi / 2, False)
        for k in range(4):
            jug((2.4 + k * 0.75, -0.55, 1.24), 0.85, 'zloto' if k % 2 else 'stal')
        for x, y, s in ((-4.4, -0.55, 0.7), (-2.6, -0.55, 0.7)):
            chest((x, y, 2.54), 0, False, 0.5)
        for x in (-4.4, -2.9, 0.0, 3.6):
            crate((x, -0.62, 0.5), 0.95, 0.1 * x)
    with place((21.6, 21.4, 0), rz=-0.06):
        table(5.4)
        coins(-2.0, 0.1, H, 1, 6)
        coins(-1.0, -0.2, H, 2, 4)
        box('papier', (0.1, -0.15, H + 0.05), (0.8, 1.0, 0.1), (0, 0, 0.2))           # the ledger
        beam('pioro', (0.6, 0.2, H + 0.05), (0.85, 0.35, H + 0.6), 0.06)
        jug((1.2, 0.2, H), 0.7)
        jug((1.75, -0.25, H), 0.55, 'stal')
        cyl('zloto_c', (2.2, 0.25, H), 0.4, 0.08, 8, 0.45)
        with at(-3.7, 0.0, 0.62):
            sack((0, 0, 0), 1.0, (0.1, 0, 0), 71)
            sack((0.4, 1.7, 0), 0.9, (0, 0.2, 1), 72, 'plotno')
    with place((29.4, 20.6, 0), rz=-0.3):
        table(5.0)
        bolt('sukno_s', (-1.6, 0, H + 0.32), 1.5, 0.32, math.pi / 2)
        bolt('sukno_t', (-0.9, 0.05, H + 0.32), 1.5, 0.32, math.pi / 2)
        bolt('sukno_f', (-1.25, 0.0, H + 0.88), 1.5, 0.32, math.pi / 2)
        chest((0.7, 0.05, H), 0.15, True, 0.5)
        hull('p_nieb', [(1.6, -0.95, H - 0.9), (2.5, -0.95, H - 0.7), (1.6, -0.85, H + 0.06), (2.5, -0.85, H + 0.06),
                        (1.5, 0.6, H + 0.06), (2.4, 0.6, H + 0.06), (1.6, -0.8, H), (2.5, -0.8, H)])
        with at(3.4, 0.4, P):
            crate((0, 0, 1.0), 2.0, 0.3)
            crate((0.1, 0.1, 2.75), 1.5, -0.2)
    # in the open middle nothing stands: the band's cloth pegged flat, coins and folded wares on it
    with place((19.0, 4.0, 0), rz=0.35):
        # the band's own great cloth, their mark on it, hemmed with hide
        boxr('sztandar', -5.4, 5.4, -4.0, 4.0, -0.1, 0.15)
        for sy in (-1, 1):
            boxr('skora3', -5.6, 5.6, sy * 4.15 - 0.35, sy * 4.15 + 0.35, -0.1, 0.19)
        with place((0, 0, 0.18), rx=-math.pi / 2):
            emblem((0, 0, 0), 2.7)
        for x, y, m in ((-4.3, 2.4, 'sukno_t'), (-4.2, -2.5, 'sukno_s'), (4.4, 2.5, 'sukno_f'), (4.2, -2.4, 'p_ziel')):
            box(m, (x, y, 0.24), (1.5, 1.1, 0.16), (0, 0, x * 0.2 + y))
        rr = random.Random(5)
        for k in range(8):
            a = k * 0.785
            cyl('zloto', (3.9 * math.cos(a) + rr.uniform(-0.3, 0.3), 2.7 * math.sin(a), 0.17), 0.15, 0.08, 5)


def stripped_wagon():
    """A trader's wagon hauled into the camp and taken apart: one side up on blocks, boards and wheels stacked by it."""
    global G
    G = 'woz_rozbierany'
    with at(38.6, -5.6, 0.74, 0, 0, 1.15):
        fz = 2.4
        boxr('belki', -5.0, 5.0, -0.35, 0.35, fz - 0.8, fz - 0.3)
        for xx in (-3.4, 3.4):
            boxr('belki', xx - 0.3, xx + 0.3, -3.1, 3.1, 1.6, 2.1)
        for k in range(4):          # half the floor is still on
            boxr('deski', -5.2 + k * 1.2, -4.15 + k * 1.2, -2.5, 2.5, fz - 0.3, fz)
        for yy in (-2.35, 2.35):
            boxr('belki', -5.2, 5.2, yy - 0.15, yy + 0.15, fz - 0.35, fz - 0.05)
        boxr('p_ziel', -5.2, 0.4, 2.45, 2.65, fz, fz + 0.85)
        boxr('p_ziel', -5.35, -5.15, -2.5, 2.5, fz, fz + 1.5)
        for xx in (-5.0, -2.4, 0.2):
            boxr('belki', xx - 0.18, xx + 0.18, 2.6, 2.85, fz - 0.3, fz + 1.7)
        for xx in (-3.4, 3.4):
            wheel((xx, 3.2, 2.0), 1.95, (math.pi / 2, 0, 0))
        crate((-3.4, -2.6, 0.8), 1.6, 0.2)
        crate((3.4, -2.6, 0.8), 1.6, -0.1)
        wheel((0.4, -3.6, 1.75), 1.95, (math.pi / 2 - 0.3, 0, 0))       # taken off, leaning on the frame
        wheel((6.8, -1.8, 0.25), 1.95, (0.05, 0, 0.4))
        for k in range(6):          # the boards stacked by size
            boxr('p_ziel' if k == 5 else 'deski', -4.6 + 0.1 * (k % 2), 0.2 - 0.12 * k, -5.9 + 0.2 * (k % 2), -5.0 + 0.2 * (k % 2),
                 0.1 + k * 0.17, 0.25 + k * 0.17)
        beam('drewno', (1.6, -0.6, fz + 0.1), (3.0, -0.2, fz + 0.1), 0.16)     # a mallet left on the beam
        box('metal', (3.1, -0.17, fz + 0.12), (0.4, 0.8, 0.4), (0, 0, 0.28))


# ---------------------------------------------------------------- the strippers' yard: the Elite's place
def antler(m, s):
    """One side of a stag's antlers, from the skull plate at the origin."""
    pts = [(0.15, 0, 0), (0.95, -0.1, 0.5), (1.7, -0.15, 1.35), (1.95, -0.1, 2.5)]
    for k in range(3):
        a, b = pts[k], pts[k + 1]
        limb(m, (s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), 0.2 - 0.045 * k, (0.16, 0.11, 0.0)[k], 4)
    for (x, z), (u, v) in (((0.75, 0.38), (0.6, 1.5)), ((1.35, 0.95), (1.05, 2.1)), ((1.75, 1.6), (2.6, 2.05))):
        limb(m, (s * x, -0.12, z), (s * u, -0.3, v), 0.12, 0.0, 4)


def captains_stage():
    """The Elite's seat, seen from both ways into the yard: a plank stage 1.7 studs high in the game with a step cut into
    it, a high seat of wagon boards and taken shields under a fan of spears and a stag's antlers, two fire bowls, two tall
    banners. Its front keeps to y >= -1.4: the free circle round (-36, -36) ends there."""
    H = 1.1
    for k in range(9):
        x = -4.3 + 8.6 * (k + 0.5) / 9
        boxr('deski' if k % 3 else 'belki', x - 0.45, x + 0.45, -0.65 if abs(x) < 1.5 else -1.4 - 0.08 * (k % 2), 2.3, H - 0.18, H - 0.02 * (k % 2))
    for s in (-1, 1):
        boxr('drewno', min(s * 1.45, s * 4.2), max(s * 1.45, s * 4.2), -1.3, -1.12, -0.2, H - 0.18)
        boxr('drewno', s * 4.1 - 0.09, s * 4.1 + 0.09, -1.3, 2.2, -0.2, H - 0.18)
        boxr('belki', s * 1.45 - 0.09, s * 1.45 + 0.09, -1.35, -0.6, -0.2, H - 0.18)
    boxr('drewno', -1.4, 1.4, -0.6, -0.45, 0.5, H - 0.18)
    boxr('deski', -1.4, 1.4, -1.42, -0.5, -0.2, 0.55)            # the step
    hull('skora3', [(-1.0, -0.6, H + 0.01), (1.1, -0.5, H + 0.01), (1.35, 1.0, H + 0.01), (-1.3, 1.0, H + 0.01), (0.1, -0.9, H + 0.01),
                    (0, 0.4, H + 0.12), (-0.9, 0.8, H + 0.12), (0.9, 0.8, H + 0.12)])
    # the seat
    boxr('drewno', -1.2, 1.2, 0.4, 1.5, H, H + 0.95)
    boxr('skora_c', -1.05, 1.05, 0.3, 1.4, H + 0.95, H + 1.12)
    for s in (-1, 1):
        boxr('belki', s * 1.2 - 0.16, s * 1.2 + 0.16, 0.25, 1.5, H, H + 1.75)
        limb('metal', (s * 1.2, 0.4, H + 1.7), (s * 1.2, 0.05, H + 2.15), 0.17, 0.0, 4)
    # the back: boards off three wagons, upright, sawn to points
    for k, (m, h) in enumerate((('woz2_farba', 3.7), ('deski', 4.6), ('woz_farba', 5.5), ('belki', 4.9), ('p_ziel', 3.9))):
        x = (k - 2) * 0.8
        hull(m, [(x + dx, y + 0.05 * z, H + z) for y in (1.55, 1.72) for dx, z in ((-0.37, 0.2), (0.37, 0.2), (-0.37, h - 0.4), (0.37, h - 0.5), (0.05, h))])
    for a in (-52, -27, 27, 52):        # the spears' fan
        t = math.radians(a)
        p0, p1 = Vector((0.9 * math.sin(t), 1.98, H + 2.6)), Vector((5.4 * math.sin(t), 2.05, H + 2.4 + 5.2 * math.cos(t)))
        beam('drewno', p0, p1, 0.14)
        limb('stal', p1, p1 + (p1 - p0).normalized() * 1.0, 0.2, 0.0, 4)
    for x, z, r, m in ((-1.75, 3.0, 0.8, 'tarcza'), (1.75, 3.2, 0.8, 'skora_c')):
        spiked_shield((x, 1.45, H + z), r, m)
    spiked_shield((0.0, 1.5, H + 3.35), 1.0, 'sztandar', 0.0, 0)
    emblem((0.0, 1.2, H + 3.3), 0.72)
    with place((0, 1.62, H + 5.0)):
        box('rog', (0, -0.05, 0.0), (0.55, 0.3, 0.5))
        for s in (-1, 1):
            antler('rog', s)
    # fire bowls on the stage's front corners, the brightest fires of the yard
    for s in (-1, 1):
        x, y = s * 3.45, -0.6
        cyl('kora', (x, y, H), 0.36, 1.0, 6, 0.3)
        cyl('metal', (x, y, H + 0.95), 0.32, 0.5, 7, 0.7)
        flame((x, y, H + 1.3), 1.5)
        flame((x + 0.2, y + 0.15, H + 1.3), 0.9)
        LIGHTS.append((tuple(XF @ Vector((x, y - 0.3, H + 3.2))), 1100, (1.0, 0.52, 0.2)))
        flag(s * 4.75, 1.75, 12.2, s, 0.0, 3.0, 5.0)
    coin_heap((-2.5, 0.9, H), 0.6, 0.45)
    with place((2.65, 0.95, H), rz=-0.25):
        chest((0, 0, 0), 0, True, 0.62)


def yard():
    global G
    G = 'dziedziniec'
    with place((-48.4, -44.4, 0), rz=math.radians(124)):
        captains_stage()
    # the south wall: loot taken off the wagons, by kind, under a long canvas
    with place((-34.8, -51.7, 0), rz=math.pi + 0.03):
        market_awning(9.6, 2.5, 4.9, 4.1, 'ciemne')
        for z in (0.0, 1.16):
            for k in range(4 - int(z > 0)):
                crate((-3.7 + k * 1.3 + (0.6 if z else 0), -1.0, 0.6 + z), 1.15, 0.08 * (k - 1), fine=(k == 1))
        for k in range(3):
            barrel((1.6 + k * 1.25, -1.0, 0), 2.0, 0.6)
        bolt('sukno_f', (2.2, -1.0, 2.32), 2.0, 0.3)
        bolt('sukno_s', (3.4, -0.7, 2.32), 1.6, 0.3)
    # the wheels' heap and planks in the south-east corner
    with place((-25.2, -48.6, 0), rz=0.5):
        for k in range(3):
            wheel((0.1 * k, 0.1 * (k % 2), 0.2 + k * 0.32), 1.45, (0.03 * k, 0.02, k * 0.4))
        wheel((-1.9, -0.75, 1.38), 1.4, (math.pi / 2 - 0.22, 0, 0.0))
        for k in range(4):
            boxr('woz_farba' if k % 2 else 'deski', 1.9, 2.6 + 0.1 * k, -1.4, 1.9 - 0.2 * k, k * 0.2, 0.17 + k * 0.2)
    # weapons by the west wall: spears and axes on a rail
    with at(-52.0, -31.5, 0.72, 0, 0, math.pi / 2):
        weapons()
    # north: a workbench with the robbers' map under the lookout's side, a stool
    with place((-37.6, -20.6, 0), rz=0.03):
        table(4.4, 1.5, 1.65)
        box('papier', (-0.3, 0, 1.7), (2.3, 1.1, 0.05), (0, 0, 0.05))
        faces('tusz', [([(-1.2, -0.2, 1.75), (-0.2, 0.1, 1.75), (0.7, -0.05, 1.75), (0.7, 0.04, 1.75), (-0.2, 0.22, 1.75),
                         (-1.2, -0.08, 1.75)], (0, 0, 0))])
        for x, y in ((-0.8, 0.25), (0.2, -0.2), (0.5, 0.3)):
            cyl('sukno_f', (x, y, 1.72), 0.1, 0.24, 5, 0.03)
        lantern((1.7, 0.1, 1.98), 0.6, True)
        cyl('kora', (-1.6, -1.35, 0), 0.42, 0.95, 6)
    flag(-32.6, -20.6, 7.8, -1, 0.0)
    flag(-19.6, -40.6, 8.4, -1, 0.5)
    for x, y in ((-51.4, -37.0), (-41.6, -50.2), (-27.6, -50.6), (-22.0, -21.0)):
        torch((x, y, 0), 3.4)
    planks((-27.8, -19.5), (-29.6, -26.5), 7, 2.6, 3)
    bunting((-33.2, -18.5, 7.0), (-22.4, -18.3, 7.0), 8, 0.9)


def weapons():
    """A rail of spears and axes and two round shields (no swords standing hilt up)."""
    for sx in (-2.6, 2.6):
        beam('drewno', (sx, -0.8, 0), (sx, 0, 3.6), 0.3)
        beam('drewno', (sx, 0.8, 0), (sx, 0, 3.6), 0.3)
    beam('drewno', (-2.9, 0, 3.5), (2.9, 0, 3.5), 0.3)
    for k in range(4):
        x = -2.0 + k * 0.8
        beam('drewno', (x, -0.9, 0.1), (x + 0.1, 0.1, 5.6), 0.16)
        hull('stal', [(x + 0.1, 0.1, 5.5), (x + 0.1, 0.2, 6.7), (x - 0.14, 0.13, 5.8), (x + 0.34, 0.15, 5.8),
                      (x + 0.1, 0.0, 5.8), (x + 0.1, 0.26, 5.8)])
    for x in (1.2, 2.0):
        beam('drewno', (x, -0.9, 0.1), (x, -0.1, 4.1), 0.18)
        hull('stal', [(x + dx, y - 0.2, z) for y in (-0.05, 0.05) for dx, z in ((0.05, 3.95), (0.05, 3.3), (0.75, 4.2), (0.75, 2.95))])
    for x, m, w in ((-3.6, 'tarcza', 'p_krem'), (3.7, 'p_ziel', 'p_musz')):
        with place((x, -0.6, 1.15), rx=1.3):
            cyl(m, (0, 0, 0), 1.15, 0.16, 9)
            cyl(w, (0, 0, 0.16), 0.7, 0.06, 9)
            cyl('metal', (0, 0, 0.18), 0.32, 0.2, 6)


def weapon_rack():
    global G
    G = 'stojak'
    with at(17.0, -15.0, 0.64, 0, 0, 0.0):       # under the fighting platform
        weapons()
    for x, y, rz in ((29.0, -14.6, 0.1), (33.2, -14.2, -0.1)):      # straw butts, shot full of arrows
        with at(x, y, 0.8, 0, 0, rz + math.pi):
            for sx in (-0.9, 0.9):
                beam('drewno', (sx, -0.5, 0), (sx * 0.5, 0.35, 3.4), 0.18)
            beam('drewno', (0, 1.5, 0), (0, 0.4, 3.3), 0.18)
            with place((0, -0.25, 2.1), rx=math.pi / 2 - 0.2):
                cyl('siano', (0, 0, 0), 1.35, 0.45, 9)
                cyl('p_krem', (0, 0, 0.45), 0.95, 0.04, 9)
                cyl('p_nieb', (0, 0, 0.49), 0.5, 0.04, 9)
                for ax, ay_ in ((0.15, 0.1), (-0.5, 0.4), (0.6, -0.45)):
                    beam('sloj', (ax, ay_, 0.4), (ax * 1.2, ay_ + 0.15, 1.9), 0.07)
                    box('pioro', (ax * 1.2, ay_ + 0.14, 1.75), (0.2, 0.05, 0.4))


def stall():
    """A market stall carried off whole: awning, counter, cloth and crates."""
    global G
    G = 'stragan'
    with at(50.6, -5.8, 0.82, 0, 0, -math.pi / 2 + 0.05):
        market_awning(8.6, 4.4, 6.0, 4.6, 'nieb', 8)
        barrel((-3.0, -2.8, 0), 2.1, 0.8)
        barrel((3.0, -2.8, 0), 2.1, 0.8)
        boxr('deski', -4.0, 4.0, -3.5, -2.1, 2.1, 2.3)
        for k, m in enumerate(('sukno_f', 'sukno_t', 'sukno_s', 'p_ziel')):
            bolt(m, (-2.5 + k * 1.1, -2.8, 2.72), 1.4, 0.42, math.pi / 2)
        jug((2.6, -2.7, 2.3), 0.9)
        crate((2.6, -0.8, 0.95), 1.9, 0.1)
        crate((2.4, -0.8, 2.6), 1.4, -0.2)
        crate((-2.8, -0.9, 0.8), 1.6, 0.3)


# (x, y) of the torches, on the rims only: nothing stands in the open middle (the lights: tools/kit/world_models.py)
TORCHES = [(-9.5, 17.5), (-1.4, -16.6), (-22.0, -14.5), (33.6, 14.6), (-36.0, 13.0), (36.2, 3.4), (-30.0, 34.5), (25.6, -14.6),
           (48.4, 11.0)]


def idlers():
    """Round the plaza's west rim: a barrel for dice and cards, kegs of robbed ale, a grindstone."""
    with at(1.4, -8.6, P):
        barrel((0, 0, 0), 2.7, 1.2)
        for k, (x, y) in enumerate(((-0.4, 0.2), (0.3, -0.4), (0.45, 0.35))):
            box('papier', (x, y, 2.74), (0.35, 0.5, 0.05), (0, 0, k * 0.9))
        coins(-0.1, -0.2, 2.72, 9, 3)
        for k in range(3):
            a = k * 2.1 + 0.6
            cyl('kora', (2.5 * math.cos(a), 2.5 * math.sin(a), 0), 0.75, 1.35, 6)
            cyl('sloj', (2.5 * math.cos(a), 2.5 * math.sin(a), 1.35), 0.66, 0.05, 6)
    with at(-8.4, 9.4, 0.72, 0, 0, 1.1):
        for sx in (-2.0, 2.0):
            boxr('belki', sx - 0.2, sx + 0.2, -1.0, 1.0, 0, 1.1)
        boxr('deski', -2.6, 2.6, -0.9, 0.9, 1.0, 1.2)
        for x in (-1.25, 1.25):
            barrel((x, 1.0, 2.2), 2.2, 1.0, rot=(math.pi / 2, 0, 0))
            cyl('zloto_c', (x, -1.2, 1.75), 0.1, 0.35, 5, None, (-math.pi / 2, 0, 0))
        for x in (-2.3, 0.1, 2.3):
            cyl('metal', (x, -0.65, 1.2), 0.2, 0.42, 6)
    with at(-9.0, -11.2, 0.72, 0, 0, 0.9):
        for sy in (-0.55, 0.55):
            for sx in (-1, 1):
                beam('drewno', (sx * 1.0, sy, 0), (sx * 0.1, sy, 2.0), 0.22)
        cyl('kamien', (0, 0.22, 1.95), 1.05, 0.44, 10, None, (math.pi / 2, 0, 0))
        beam('metal', (0, -0.9, 1.95), (0, 0.8, 1.95), 0.12)
        boxr('beczka', -1.1, 1.1, -0.35, 0.35, 0.2, 0.75)


def props():
    global G
    G = 'drobiazgi'
    idlers()
    for x, y, h in ((26.2, -15.6, 3.0), (-4.2, -15.6, 2.7), (-51.6, -6.6, 3.0), (-50.8, -8.6, 2.6), (51.8, 23.6, 3.0),
                    (30.2, 38.0, 2.6), (-12.2, -14.8, 2.7), (45.8, 12.6, 2.8)):
        with at(x, y, P):
            barrel((0, 0, 0), h)
    for x, y, s, rz in ((-6.2, -15.4, 2.3, 0.3), (-52.4, 13.4, 2.4, 0.2), (50.4, 26.0, 2.4, -0.3), (28.4, 37.4, 2.2, 0.4),
                        (-14.0, -14.6, 2.3, 0.15), (47.2, 14.0, 2.2, 0.5)):
        with at(x, y, P):
            crate((0, 0, s / 2), s, rz)
            if s > 2.25:
                crate((0.15, -0.1, s * 1.36), s * 0.7, -rz)
    for fx, fy in ((52.0, 30.0),):
        with at(fx, fy, 0.75):
            for k in range(3):
                for j in range(3 - k):
                    y = j * 0.8 + k * 0.4
                    limb('drewno', (0, y, 0.4 + k * 0.7), (3.0, y, 0.4 + k * 0.7), 0.38, 0.38, 5)
                    faces('sloj', [([(3.03, y + 0.29 * math.cos(q * 1.257), 0.4 + k * 0.7 + 0.29 * math.sin(q * 1.257)) for q in range(5)],
                                    (0, y, 0.4))])
    for x, y in TORCHES:
        torch((x, y, 0), 3.5)
    planks((7.0, -17.0), (6.2, -8.0), 9, 2.8, 4)
    netted_stack(-18.4, 11.4, 0.35)      # the plaza's west edge, over the low tents
    trophy_pole(-12.6, 6.2, 1.4)


def netted_stack(x, y, rz):
    """Looted crates piled four high (10 studs in the game) under a cargo net pegged to the ground, a hide over the top."""
    with place((x, y, 0), rz=rz):
        for k, (cx, cy, z, s, a, m) in enumerate((
                (-1.0, -1.0, 0.0, 1.9, 0.0, 'deski'), (1.0, -0.98, 0.0, 1.85, 0.05, 'beczka'), (-0.98, 1.0, 0.0, 1.85, 0.04, 'beczka'),
                (1.0, 1.0, 0.0, 1.9, 0.0, 'deski'), (-0.76, -0.72, 1.95, 1.5, 0.06, 'beczka'), (0.78, -0.76, 1.95, 1.45, -0.05, 'woz_farba'),
                (0.0, 0.8, 1.95, 1.5, 0.05, 'deski'), (0.0, 0.0, 3.5, 1.9, 0.12, 'deski'))):
            crate((cx, cy, z + s / 2), s, a, m=m)
        crate((0.05, 0.0, 5.95), 1.05, 0.5, m='beczka')
        # the hide over the top crate
        t = [(q * 0.72, w * 0.7, 6.62) for q, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        e = [(-1.25, -1.05, 5.55), (1.05, -1.2, 5.75), (1.2, 1.1, 5.5), (-1.05, 1.2, 5.8)]
        faces('skora3', [(t, (0, 0, 0))] + [([t[k], t[(k + 1) % 4], e[(k + 1) % 4], e[k]], (0, 0, 5)) for k in range(4)])
        H, b, c = 5.6, 2.45, 1.2        # the net: a sloped side each way, b wide at the ground, c at the top

        def side(a, u, z):
            w = b + (c - b) * z / H
            return Matrix.Rotation(a, 3, 'Z') @ Vector((u * w, -w, z))
        for k in range(4):
            a, f = k * math.pi / 2, []
            for u in (-0.97, -0.5, 0.0, 0.5):
                f.append(([side(a, u - 0.028, 0), side(a, u + 0.028, 0), side(a, u + 0.045, H), side(a, u - 0.045, H)], (0, 0, 2)))
            for z in (0.9, 1.95, 3.0, 4.05, 5.1):
                f.append(([side(a, -1, z - 0.07), side(a, 1, z - 0.07), side(a, 1, z + 0.07), side(a, -1, z + 0.07)], (0, 0, 2)))
            faces('lata', f)
            p = side(a, -1, 0)
            limb('belki', (p.x * 1.06, p.y * 1.06, -0.3), (p.x * 1.1, p.y * 1.1, 0.8), 0.13, 0.1, 4)


def trophy_pole(x, y, rz):
    """The shields of beaten guards strapped round a tall sharpened post, two of their spears (no arm)."""
    with place((x, y, 0), rz=rz):
        stake('kora', (0, 0, -0.5), (0.12, 0, 9.6), 0.36, 1.3, 6)
        for z, r, a, u, tilt, m in ((2.7, 1.1, 0.0, -0.35, 0.16, 'tarcza'), (4.5, 0.85, 0.5, 0.4, 0.05, 'woz2_farba'),
                                    (6.0, 1.05, -0.45, -0.3, 0.2, 'p_ochra'), (7.9, 0.8, 0.25, 0.3, 0.1, 'tarcza'),
                                    (3.7, 1.0, math.pi - 0.3, 0.3, 0.12, 'p_ochra'), (6.6, 0.9, math.pi + 0.3, -0.3, 0.12, 'tarcza')):
            with place((0, 0, 0), rz=a):
                with place((u, -0.38, z), rx=math.pi / 2 - tilt):
                    cyl(m, (0, 0, 0), r, 0.15, 8)
                    cyl('metal', (0, 0, 0.15), r * 0.34, 0.16, 5, r * 0.2)
        for z in (1.5, 5.3, 9.0):
            cyl('lina', (0.05, 0, z), 0.44, 0.26, 6)
        for q in (-1, 1):
            beam('drewno', (q * 0.42, 0.1, -0.2), (q * 1.25, 0.1, 8.0 + q * 0.6), 0.15)
            limb('stal', (q * 1.24, 0.1, 7.9 + q * 0.6), (q * 1.38, 0.1, 9.3 + q * 0.6), 0.22, 0.0, 4)
        for k in range(5):
            a = k * 1.257 + 0.3
            rock('kamien' if k % 2 else 'kamien2', (0.8 * math.cos(a), 0.8 * math.sin(a), 0.2), (0.5, 0.42, 0.42), 210 + k, 7)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.06)
    # trampled dirt: the camp's floor, the yard, the way from the gate to the road
    hull('c_dirt', [(58 * math.cos(a) * (1 + 0.05 * math.sin(3 * a)), 10 + 33 * math.sin(a) * (1 + 0.06 * math.cos(5 * a)), z)
                    for a in [i * 2 * math.pi / 20 for i in range(20)] for z in (-0.3, -0.02)])
    hull('c_dirt', [(-35 + 21 * math.cos(a), -35 + 19 * math.sin(a), z) for a in [i * 2 * math.pi / 14 for i in range(14)]
                    for z in (-0.3, -0.025)])
    hull('c_dirt', [(x, y, z) for x, y in ((-24, -26), (40, -30), (30, -44), (16, -66), (0, -66), (-20, -44), (14, -16), (0, -16))
                    for z in (-0.3, -0.03)])
    # the trade road along X, where the game has it: dirt shoulder + cobbles
    boxr('c_ground', -400, 400, -84, -60, -0.6, 0.0)
    for k in range(150):
        x = -170 + k * 2.3
        for j in range(8):
            y = -80 + j * 2.0 + (k % 2) * 1.0 + rr.uniform(-0.3, 0.3)
            box('c_cobble' if (j + k) % 3 else 'c_cobble2', (x, y, 0.05), (2.15, 1.88, 0.18), (0, 0, rr.uniform(-0.04, 0.04)))

    def outside(x, y, r):
        return abs(x) - 60 > r * 0.8 or y - 44 > r * 0.8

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
            rock('c_hill', (x, rr.uniform(-130, -108), -4), (rr.uniform(20, 30), rr.uniform(14, 20), rr.uniform(6, 12)), 700 + k + side * 9, 11, flat=0.3)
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
        y = rr.uniform(-135, -108)
        if -70 < x < 75:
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
    # the player: 5 studs in the game = 3.23 here
    for (fx, fy, frz) in FIGS:
        with at(fx, fy, 1 / 1.55, 0, 0, frz):
            for x in (-0.5, 0.5):
                boxr('c_man', x - 0.48, x + 0.48, -0.5, 0.5, 0, 2.0)
                boxr('c_arm', x * 2.75 - 0.32, x * 2.75 + 0.32, -0.4, 0.4, 1.7, 3.8)
            boxr('c_man', -1.0, 1.0, -0.5, 0.5, 2.0, 4.0)
            boxr('c_man', -0.6, 0.6, -0.6, 0.6, 4.05, 5.0)
            boxr('c_trunk', -0.45, 0.45, -0.64, -0.6, 4.45, 4.65)


FIGS = [(9.0, -47.0, 0.2), (15.0, 14.5, 0.6), (-11.0, -9.4, 0.9), (-35.0, -33.0, 2.6)]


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


UNSEEN = 0.45


def build_group(g, items, coll):
    out = bmesh.new()
    mats = sorted(items)
    for mi, mname in enumerate(mats):
        b = items[mname]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        b.normal_update()
        if g != 'ctx':      # what lies face down on the ground is never seen
            bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < -0.95 and max(v.co.z for v in f.verts) < UNSEEN], context='FACES')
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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.75'))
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
        ((27.0, -69.0, 10.5), (-5.0, -10.0, 4.2), 21),        # (1) from the road
        ((33.5, -9.0, 8.2), (8.5, 10.7, 2.0), 17.5),            # (2) inside: the middle, the tables, the chief
        ((-23.0, -23.2, 8.2), (-41.0, -43.5, 1.6), 19),       # (3) the Elite's yard
        ((-18.0, -92.0, 82.0), (0.5, -9.0, 0.0), 30),        # (4) from above
    ]
    only = [int(c) for c in arg('--shots', '1234')]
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
    yard_wall()
    with place((0.0, -5.0, 0)):
        gate()
    with place((-22.0, -7.0, 0)):
        dead_tree_lookout()
    with at(-14.6, -24.2, 0.74, -12.5, -21.5):
        wagon()
    spilled_cargo()
    with at(30.0, -35.0, 0.76, 30.0, -35.0):
        wagon2()
    chief_tent()
    with at(-11.8, 14.6, 0.76, -8.2, 6.8, 0.1):
        wanted_board()
    campfire()
    tents()
    second_fire()
    with at(-16.0, -6.0, 0.74, -9.0, -3.2):
        cage()
    with at(12.6, 22.0, P, 11.5, 6.5):
        loot_pile()
    sorting()
    stripped_wagon()
    yard()
    stall()
    weapon_rack()
    fighting_platform()
    barricade()
    floors()
    props()
    with at(-53.0, 37.0, 0.76, -53.0, 37.0):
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
    me = bpy.data.meshes.new('world_bandit_camp_01__ref')       # the 1-stud marker of the import
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material('metal'))
    ref = bpy.data.objects.new('world_bandit_camp_01__ref', me)
    model.objects.link(ref)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        bpy.data.objects.remove(ref)
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
