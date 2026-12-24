"""Osada Kultystów v04 (swiat.osada-kultystow): the cult settlement round the Kurhan in Mroczny Bór (upland dark forest).

v04 (critics, 2026-12-24: 82): the Coil, which filled in and read as a blob with a tail, gives way to the Hood Moon; the
Arches (a Wi-Fi icon) to the Antler; the gables' amulets tied to their boards; the hooded huts' roofs patched, mossy,
with glowing mushrooms; the ground's front edge under the game's ground.
v03 (critics, 2026-12-24: ten near-identical plank huts, no skyline, no way to the altar): the settlement gets a
silhouette. On the barrow's crown stands the Tower of the Eye (a stone foot, a jettied timber storey with the great
glowing Eye, a watch room, a tall bent cap; a gabled wing down the west slope, a stair turret on the east): about 63
studs over the gate's ground in the game (scale 1.58). Below it the long assembly hall, the elder's double house and
nine more buildings of six kinds: tall jettied houses, round huts under bent cones, a long turf house, hooded huts, the
herb woman's hut on stilts, the candle maker's open shed. A candle-lit way of rune slabs runs from the gate through the
yard to the altar, and a ritual mark is burnt into the Elite's ground. Kept from v02: the ground, the barrow with its
portal, the ring of carved stones with the altar, the palisade with its gate and side ways, the boundary stones.

The cult's marks are invented (no letters, no real religious signs, no crossing strokes, no T shapes): the
Eye-in-Spiral (an almond eye with a spiral pupil and short rays), the Hood Moon (a moon like a hood
over three sparks), the Antler (a stem forking into two bent tines, a diamond between them), the Stream (a slow wave
with dots beside it), the path's small glyphs.

Units: 1 Blender unit = 1 stud (the game places it at 1.58). Origin = middle of the settlement at about ground level.
Blender Z up, GLB Y up. The gate and the front of everything face Blender -Y. One mesh per material, named
kult_<material>; a 1-stud marker cube `world_cult_village_01__ref` sits at the origin.

    /tmp/bpyenv/bin/python build.py [--ver v04] [--no-render] [--samples 24] [--shots 1234] [--threads 1] [--pct 100]

Writes <ver>.glb and <ver>_1.png (the way in), <ver>_2.png (the yard, player's camera), <ver>_3.png (the Elite's place),
<ver>_4.png (from above). Forest and the red 5-stud player are render-only.
"""
import math
import os
import random
import sys

import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v04')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
MARKER = 'world_cult_village_01__ref'


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- palette (style C, cool dusk; Mroczny Bór)
PAL = {
    # ground
    'trawa': '#3F5A37', 'trawa2': '#36502F', 'trawa_k': '#56683A', 'mech': '#4E6A34', 'ziemia': '#4E4234',
    'ziemia2': '#3E352C', 'mrok': '#08080C',
    # stone
    'k_mid': '#6E7072', 'k_dark': '#4E5053', 'k_light': '#85878A', 'k_v': '#5C5866',
    # dark timber, thatch
    'belki': '#3A2A20', 'deski': '#4C392B', 'deski2': '#3F3026', 'strzecha': '#5A5C46', 'strzecha2': '#403C2E', 'strzecha3': '#4E5440',
    'drzwi': '#2E2219',
    # cloth, paint, bone, feather
    'sztandar': '#33243F', 'sztandar2': '#22202A', 'znak': '#D7CCB0', 'sznur': '#8E7C5C', 'kosc': '#E2D8BE',
    'pioro': '#24232A', 'pioro2': '#5E5246', 'wosk': '#D8CDB0', 'metal': '#232227',
    # emissive: carved glowing sigils, fire, candle flames, the glow inside the huts
    'runa': '#9DFF8A', 'ogien_z': '#5CFF3A', 'ogien_f': '#A050FF', 'plomyk': '#E4FFA0', 'wnetrze': '#7E4CB8',
    'zar': '#C46CFF',
    # v02: the strange garden, the drying racks
    'lodyga': '#4F5E36', 'lisc': '#4A3656', 'lisc2': '#2F4A3A', 'pak': '#C8FF7A', 'pak2': '#D08CFF', 'skora': '#7A6550',
    # v03: shingles (violet, charcoal), old straw, dusky plaster, glowing panes, the scorched floor of the mark
    'dach_f': '#54406B', 'dach_f2': '#614B79', 'dach_f3': '#443358', 'dach_w': '#3F4350', 'dach_w2': '#4B4F5D',
    'dach_w3': '#333642', 'sloma': '#7A6A45', 'sloma2': '#6B5C3C', 'sloma3': '#5C5034', 'tynk_c': '#9A8F9C', 'tynk_c2': '#8B8779',
    'okno': '#C79BFF', 'rygle': '#46342A', 'popiol': '#2C2733',
}
EMIT = {'okno': 1.5, 'runa': 1.8, 'ogien_z': 1.5, 'ogien_f': 1.7, 'plomyk': 1.6, 'wnetrze': 0.9, 'zar': 1.6, 'pak': 1.3, 'pak2': 1.2}
ROUGH = {'metal': 0.45, 'sztandar': 0.95, 'sztandar2': 0.95}
CTX = {'c_ground': '#3A5232', 'c_ground2': '#34492E', 'c_pine': '#203D2B', 'c_pine2': '#27452F', 'c_trunk': '#33281F',
       'c_dead': '#463D35', 'c_rock': '#5E6064', 'c_hill': '#2E4430', 'c_far': '#36425C', 'c_far2': '#424F6E',
       'c_snow': '#DCE5F0', 'c_man': '#C22A22', 'c_cult': '#2A2236', 'c_mist': '#9AA8C0'}

R = random.Random(20261217)

# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
G = 'kult'
XF = Matrix.Identity(4)
FX = []
LIGHTS = []   # (pos, W, colour, game range)
GREEN = (0.5, 1.0, 0.35)
VIOLET = (0.7, 0.4, 1.0)
WARM = (1.0, 0.75, 0.45)


def bm(m):
    return BM.setdefault(G, {}).setdefault(m, bmesh.new())


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def boxM(m, M, c, s):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    b = bm(m)
    vs = [b.verts.new(XF @ M @ (Vector(c) + Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def box(m, c, s, rot=(0, 0, 0)):
    boxM(m, mtx(c, rot), (0, 0, 0), s)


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
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def pole(m, a, b_, r, n=6, r2=None):
    """A round log from a to b (n-sided), radius r tapering to r2."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append(a + q @ Vector((r * math.cos(an), r * math.sin(an), 0)))
        pts.append(b_ + q @ Vector((r2 * math.cos(an), r2 * math.sin(an), 0)))
    hull(m, pts)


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


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=11, flat=0.0, rot=None):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28)) if rot is None else rot))


def quad(m, pts, out):
    """One flat face turned towards `out`."""
    v = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(v)):
        n += v[i].cross(v[(i + 1) % len(v)])
    if n.dot(Vector(out)) < 0:
        v.reverse()
    b = bm(m)
    b.faces.new([b.verts.new(XF @ p) for p in v])


tri = quad


def ribbon(m, p0, p1, width, out):
    """A flat stroke (2 tris) from p0 to p1, facing direction `out`."""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized()
    d = (p1 - p0)
    if d.length < 1e-4:
        d = Vector((0, 0, 1)) * 0.08
        p1 = p0 + d
    side = d.cross(out).normalized() * (width / 2)
    ext = d.normalized() * (width * 0.3)
    quad(m, [p0 - ext - side, p0 - ext + side, p1 + ext + side, p1 + ext - side], out)


# ---------------------------------------------------------------- walls, windows and crooked roofs (wies-mlynska/build.py's)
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



def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)



def fbox(m, x0, x1, y0, y1, z0, z1):
    """Box on a wall face: no back (the +y side sits in the wall)."""
    p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    quad(m, (p[0], p[1], p[5], p[4]), (0, -1, 0))
    quad(m, (p[0], p[2], p[6], p[4]), (-1, 0, 0))
    quad(m, (p[1], p[3], p[7], p[5]), (1, 0, 0))
    quad(m, (p[4], p[5], p[7], p[6]), (0, 0, 1))
    quad(m, (p[0], p[1], p[3], p[2]), (0, 0, -1))


def upright(m, x0, x1, d, z0, z1):
    """Post, jamb or shutter on a wall face: front and the two sides."""
    quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], (0, -1, 0))
    quad(m, [(x0, -d, z0), (x0, 0, z0), (x0, 0, z1), (x0, -d, z1)], (-1, 0, 0))
    quad(m, [(x1, -d, z0), (x1, 0, z0), (x1, 0, z1), (x1, -d, z1)], (1, 0, 0))


def lid(m, c, s, rz=0.0):
    """Box without its bottom."""
    x, y, z = c
    with place((x, y, z), rz=rz):
        a, b_, h = s[0] / 2, s[1] / 2, s[2] / 2
        quad(m, [(-a, -b_, h), (a, -b_, h), (a, b_, h), (-a, b_, h)], (0, 0, 1))
        for q, o_ in ((((-a, -b_), (a, -b_)), (0, -1, 0)), (((-a, b_), (a, b_)), (0, 1, 0)), (((-a, -b_), (-a, b_)), (-1, 0, 0)), (((a, -b_), (a, b_)), (1, 0, 0))):
            quad(m, [(*q[0], -h), (*q[1], -h), (*q[1], h), (*q[0], h)], o_)


def level(m, x0, x1, d, z0, z1, top=True, low=True):
    """Sill, plate or lintel on a wall face: front, top and bottom (one left out where nothing shows it)."""
    quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], (0, -1, 0))
    if top:
        quad(m, [(x0, -d, z1), (x1, -d, z1), (x1, 0, z1), (x0, 0, z1)], (0, 0, 1))
    if low:
        quad(m, [(x0, -d, z0), (x1, -d, z0), (x1, 0, z0), (x0, 0, z0)], (0, 0, -1))


class bent:
    """Everything built inside leans: knots (z, dx, dy, scale), linear between the storeys, so walls, posts and
    windows stay together."""

    def __init__(self, knots):
        self.k = knots

    def f(self, v):
        k = self.k
        z = v.z
        if z <= k[0][0]:
            a = b_ = k[0]
            t = 0
        else:
            for a, b_ in zip(k[:-1], k[1:]):
                if z <= b_[0]:
                    break
            t = (z - a[0]) / (b_[0] - a[0])
        dx, dy, s = (a[i] + (b_[i] - a[i]) * t for i in (1, 2, 3))
        return Vector((v.x * s + dx, v.y * s + dy, z))

    def __enter__(self):
        global BM, XF
        self.bm, self.xf, self.nl, self.nf = BM, XF, len(LIGHTS), len(FX)
        BM, XF = {}, Matrix.Identity(4)

    def __exit__(self, *a):
        global BM, XF, G
        new, BM, XF = BM, self.bm, self.xf
        for g, items in new.items():
            for m, b in items.items():
                for v in b.verts:
                    v.co = self.f(v.co)
                old, G = G, g
                merge(b, m)
                G = old
        for i in range(self.nl, len(LIGHTS)):
            LIGHTS[i] = (tuple(XF @ self.f(Vector(LIGHTS[i][0]))),) + tuple(LIGHTS[i][1:])
        for i in range(self.nf, len(FX)):
            FX[i] = (FX[i][0], tuple(round(q, 1) for q in XF @ self.f(Vector(FX[i][1]))))


# ---------------------------------------------------------------- walls: local face y = 0, outward -y
def win(cx, w, zb, zt, style='t', sh=None, fl=False, fr='rygle', glow='okno'):
    """Glowing window: two transoms ('t') or a diamond lattice ('d'); never a mullion across a transom."""
    x0, x1 = cx - w / 2, cx + w / 2
    quad(glow, [(x0, -0.05, zb), (x1, -0.05, zb), (x1, -0.05, zt), (x0, -0.05, zt)], (0, -1, 0))
    level(fr, x0 - 0.3, x1 + 0.3, 0.34, zt, zt + 0.4, top=False)
    level(fr, x0 - 0.45, x1 + 0.45, 0.5, zb - 0.35, zb, low=False)
    for a in (x0 - 0.3, x1):
        upright(fr, a, a + 0.3, 0.3, zb, zt)
    if style == 't':
        for t in (0.34, 0.67):
            z = zb + (zt - zb) * t
            quad(fr, [(x0, -0.14, z - 0.09), (x1, -0.14, z - 0.09), (x1, -0.14, z + 0.09), (x0, -0.14, z + 0.09)], (0, -1, 0))
    elif style == 'd':
        zm, xm = (zb + zt) / 2, cx
        for (xa, za), (xb, zb_) in (((x0, zm), (xm, zt)), ((xm, zt), (x1, zm)), ((x1, zm), (xm, zb)), ((xm, zb), (x0, zm))):
            quad(fr, [(xa, -0.14, za - 0.12), (xb, -0.14, zb_ - 0.12), (xb, -0.14, zb_ + 0.12), (xa, -0.14, za + 0.12)], (0, -1, 0))
    if sh:
        for sg in (-1, 1):
            a = cx + sg * (w / 2 + 0.38)
            b_ = a + sg * w * 0.5
            upright(sh, min(a, b_), max(a, b_), 0.24, zb - 0.1, zt + 0.1)
    if fl:
        fbox('deski2', x0 - 0.25, x1 + 0.25, -1.15, -0.1, zb - 1.05, zb - 0.35)
        n = 3
        for k in range(n):
            x = x0 + (k + 0.5) * w / n
            blob(('lisc', 'kwiat2', 'kwiat', 'kwiat3')[(k + int(abs(cx * 3))) % 4], (x, -0.68, zb - 0.12), (0.42, 0.42, 0.42), k, 6)


def door(cx, w, zb, zt, m='drzwi', fr='rygle', canopy=None, lamp=1, step=True):
    x0, x1 = cx - w / 2, cx + w / 2
    # boards with a slightly arched head
    quad(m, [(x0, -0.08, zb), (x1, -0.08, zb), (x1, -0.08, zt - 0.7), (cx + w * 0.25, -0.08, zt), (cx - w * 0.25, -0.08, zt), (x0, -0.08, zt - 0.7)], (0, -1, 0))
    for k in (1, 2):
        x = x0 + w * k / 3
        quad(fr, [(x - 0.05, -0.12, zb), (x + 0.05, -0.12, zb), (x + 0.05, -0.12, zt - 0.3), (x - 0.05, -0.12, zt - 0.3)], (0, -1, 0))
    upright(fr, x0 - 0.5, x0, 0.4, zb, zt)
    upright(fr, x1, x1 + 0.5, 0.4, zb, zt)
    fbox(fr, x0 - 0.7, x1 + 0.7, -0.5, 0, zt, zt + 0.55)
    quad('metal', [(x1 - 0.65, -0.16, (zb + zt) / 2 - 0.2), (x1 - 0.3, -0.16, (zb + zt) / 2 - 0.2), (x1 - 0.3, -0.16, (zb + zt) / 2 + 0.2), (x1 - 0.65, -0.16, (zb + zt) / 2 + 0.2)], (0, -1, 0))
    if step:
        fbox('k_light', x0 - 0.5, x1 + 0.5, -2.0, 0, -0.3, max(0.35, zb * 0.55))
        if zb > 0.9:
            fbox('k_mid', x0 - 0.2, x1 + 0.2, -1.1, 0, 0, zb)
    if canopy:
        hull(canopy, [(x, y, z) for x in (x0 - 1.1, x1 + 1.1) for (y, z) in ((-2.6, zt + 0.7), (0, zt + 2.2), (0, zt + 2.6), (-2.6, zt + 1.05))])
        for x in (x0 - 0.6, x1 + 0.6):
            beam('rygle', (x, -0.1, zt - 1.0), (x, -2.1, zt + 0.85), 0.3)
    if lamp:
        x = cx + lamp * (w / 2 + 1.25)
        fbox('metal', x - 0.1, x + 0.1, -0.8, 0, zt + 0.25, zt + 0.4)
        lid('metal', (x, -0.7, zt + 0.1), (0.8, 0.8, 0.25))
        box('okno', (x, -0.7, zt - 0.4), (0.5, 0.5, 0.8))
        LIGHTS.append((tuple(XF @ Vector((x, -1.4, zt - 0.6))), 60, VIOLET, 10))


def posts(L, z0, z1, xs, braces=(), m='rygle', t=0.55):
    """Framing of one storey: sill, plate, posts and single braces, each leaning in its own bay (no X, no rail
    crossing a post)."""
    level(m, -L / 2 - 0.2, L / 2 + 0.2, 0.3, z0, z0 + t, low=False)
    level(m, -L / 2 - 0.2, L / 2 + 0.2, 0.3, z1 - t, z1, top=False)
    for x in [-L / 2 + t / 2, L / 2 - t / 2] + list(xs):
        upright(m, x - t / 2, x + t / 2, 0.26, z0 + t, z1 - t)
    for xa, xb in braces:                     # from the foot at xa to the head at xb
        a, b_ = z0 + t, z1 - t
        s = 0.3 if xb > xa else -0.3
        q = [(xa, -0.2, a), (xa + 2.4 * s, -0.2, a), (xb, -0.2, b_), (xb - 2.4 * s, -0.2, b_)]
        quad(m, q, (0, -1, 0))
        for i, j in ((1, 2), (3, 0)):
            quad(m, [q[i], q[j], (q[j][0], 0, q[j][2]), (q[i][0], 0, q[i][2])], (1 if i == 1 else -1, 0, 0))


def side(W, D, name, e=0.0):
    """Placement of a wall face of a W x D box (grown by e)."""
    return {'f': place((0, -D / 2 - e, 0)), 'b': place((0, D / 2 + e, 0), rz=math.pi),
            'l': place((-W / 2 - e, 0, 0), rz=-math.pi / 2), 'r': place((W / 2 + e, 0, 0), rz=math.pi / 2)}[name]


def ashlar(L, z0, z1, seed, n, m=('k_dark', 'k_light'), skip=(0,)):
    """A few proud stones on a wall face, clear of the openings at the x in `skip`."""
    rr = random.Random(seed)
    for k in range(round(n * 0.7)):
        x, z = rr.uniform(-L / 2 + 1, L / 2 - 1), rr.uniform(z0 + 0.4, z1 - 0.5)
        w, h = rr.uniform(0.6, 1.1), rr.uniform(0.3, 0.45)
        if any(abs(x - q) < 2.1 + w for q in skip) and z > 1.8:
            z = 1.1
        if any(abs(x - q) < 2.4 + w for q in skip[1:]) and z < 1.8:
            continue
        level(m[k % len(m)], x - w, x + w, 0.14, z - h, z + h)


def quoins(W, D, z0, z1, m='k_light'):
    n = max(2, int((z1 - z0) / 1.5))
    for k in range(n):
        a, b_ = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 0.86) / n
        w = 1.5 if k % 2 else 0.9
        for sx in (-1, 1):
            for sy in (-1, 1):
                X, Y = sx * (W / 2 + 0.14), sy * (D / 2 + 0.14)
                xi, yi = X - sx * w, Y - sy * (2.4 - w)
                quad(m, [(X, Y, a), (xi, Y, a), (xi, Y, b_), (X, Y, b_)], (0, sy, 0))
                quad(m, [(X, Y, a), (X, yi, a), (X, yi, b_), (X, Y, b_)], (sx, 0, 0))
                quad(m, [(X, Y, b_), (xi, Y, b_), (xi, Y - sy * 0.14, b_), (X - sx * 0.14, yi, b_), (X, yi, b_)], (0, 0, 1))


# ---------------------------------------------------------------- crooked roofs
def curve(t, bell):
    return (1 - bell) * t + bell * t * t


def roof(x0, x1, f, r, b, mats, rows=4, segs=5, sag=1.0, gov=1.1, ov=1.6, bell=0.36, seed=1, gable='deski', th=0.7,
         barge='rygle', ends=(True, True), ridge=None):
    """Sagging bell-cast shingle roof, ridge along x. f/b = (wall y, wall top z) of the front and back eaves,
    r = (ridge y, ridge z). mats = three shades mixed per shingle patch. Also closes the gables."""
    rr = random.Random(seed)
    xa, xb = x0 - gov, x1 + gov
    us = [i / segs for i in range(segs + 1)]
    xs = [xa + (xb - xa) * u for u in us]
    dip = [-sag * (1 - (2 * u - 1) ** 2) + (rr.uniform(-0.18, 0.18) if 0 < u < 1 else 0) for u in us]
    for sg, (yw, zw) in ((-1, f), (1, b)):
        run = abs(r[0] - yw)
        tw = ov / (ov + run)
        c = curve(tw, bell)
        over = 0.15 + 0.45 * sag                   # the sagging slope still clears the wall's top
        ze = (zw + over - r[1] * c) / (1 - c)
        ye = yw + sg * ov
        ts = [k / rows for k in range(rows + 1)]
        P = [(ye + (r[0] - ye) * t, ze + (r[1] - ze) * curve(t, bell)) for t in ts]
        for i in range(segs):
            for k in range(rows):
                (ya, za), (yb, zb) = P[k], P[k + 1]
                d0, d1 = dip[i], dip[i + 1]
                w0, w1 = 0.25 + 0.75 * ts[k], 0.25 + 0.75 * ts[k + 1]
                lip = (th if k == 0 else 0.34) + rr.uniform(-0.06, 0.08)
                m = mats[rr.choice((0, 0, 1, 2))]
                a0, a1 = (xs[i], ya, za + d0 * w0 + lip), (xs[i + 1], ya, za + d1 * w0 + lip)
                b1, b0 = (xs[i + 1], yb, zb + d1 * w1 + 0.03), (xs[i], yb, zb + d0 * w1 + 0.03)
                quad(m, [a0, a1, b1, b0], (0, sg * 0.3, 1))
                quad(mats[2], [a0, a1, (a1[0], ya, a1[2] - lip - 0.05), (a0[0], ya, a0[2] - lip - 0.05)], (0, sg, 0))
            # soffit from the eave to the wall
            yi, zi = yw - sg * 0.1, zw + 0.1
            quad('rygle', [(xs[i], ye, P[0][1] + dip[i] * 0.25), (xs[i + 1], ye, P[0][1] + dip[i + 1] * 0.25),
                           (xs[i + 1], yi, zi + dip[i + 1] * 0.25), (xs[i], yi, zi + dip[i] * 0.25)], (0, 0, -1))
        for e, (x, xw, out) in enumerate(((xa, x0, -1), (xb, x1, 1))):
            if not ends[e]:
                continue
            for k in range(rows):
                (ya, za), (yb, zb) = P[k], P[k + 1]
                o_ = x + out * 0.03
                quad(barge, [(o_, ya, za + 0.62), (o_, yb, zb + 0.5), (o_, yb, zb - 0.75), (o_, ya, za - 0.45)], (out, 0, 0))
                quad(barge, [(o_, ya, za - 0.45), (o_, yb, zb - 0.75), (xw, yb, zb - 0.75), (xw, ya, za - 0.45)], (0, 0, -1))
            # gable wall
            if gable:
                zlow = min(f[1], b[1])
                xg = xw + out * 0.03
                ks = [yw] + [p[0] for p in P if (p[0] - yw) * -sg > 0.01]
                zs = [zw + over] + [p[1] for p in P if (p[0] - yw) * -sg > 0.01]
                for j in range(len(ks) - 1):
                    quad(gable, [(xg, ks[j], zlow), (xg, ks[j + 1], zlow), (xg, ks[j + 1], zs[j + 1]), (xg, ks[j], zs[j])], (out, 0, 0))
    for i in range(segs):
        for sg in (-1, 1):
            quad(ridge or mats[2], [(xs[i], r[0], r[1] + dip[i] + 0.55), (xs[i + 1], r[0], r[1] + dip[i + 1] + 0.55),
                                    (xs[i + 1], r[0] + sg * 0.85, r[1] + dip[i + 1] - 0.35), (xs[i], r[0] + sg * 0.85, r[1] + dip[i] - 0.35)],
                 (0, sg, 0.5))
    for x, out in ((xa, -1), (xb, 1)):
        quad(ridge or mats[2], [(x + out * 0.1, r[0], r[1] + 0.55), (x + out * 0.1, r[0] - 0.85, r[1] - 0.35), (x + out * 0.1, r[0] + 0.85, r[1] - 0.35)], (out, 0, 0))


def cone_roof(c, r, z0, h, n, mats, rows=4, bell=0.45, seed=1, tip=(0, 0), th=0.6):
    """Round bell-cast shingle roof whose tip leans by `tip`."""
    rr = random.Random(seed)
    cx, cy = c

    def P(k, i, dz=0.0):
        t = k / rows
        a = 2 * math.pi * i / n
        q = r * (1 - t)
        return (cx + q * math.cos(a) + tip[0] * t * t, cy + q * math.sin(a) + tip[1] * t * t, z0 + h * curve(t, bell) + dz)
    for i in range(n):
        o_ = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.6)
        for k in range(rows):
            lip = th if k == 0 else 0.32
            pts = [P(k, i, lip), P(k, i + 1, lip), P(k + 1, i + 1, 0.03), P(k + 1, i, 0.03)]
            if k == rows - 1:
                pts = pts[:3]
            quad(mats[rr.choice((0, 0, 1, 2))], pts, o_)
            quad(mats[2], [P(k, i, lip), P(k, i + 1, lip), P(k, i + 1, -0.05), P(k, i, -0.05)], (o_[0], o_[1], 0))
        quad('rygle', [P(0, i), P(0, i + 1), (cx, cy, z0 + 0.4)], (0, 0, -1))
    cyl(mats[2], (cx + tip[0], cy + tip[1], z0 + h - 0.7), 0.5, 1.6, 6, 0.12)


def dormer(x, yf, z, w, h, depth, mats, wall='deski', seed=1, style='t'):
    """Little house on the front slope: front at y = yf, floor z."""
    lid(wall, (x, yf + depth / 2, z + h / 2), (w, depth, h))
    with place((x, yf, 0)):
        win(0, w * 0.5, z + h * 0.24, z + h * 0.84, style)
        for sx in (-1, 1):
            upright('rygle', sx * w / 2 - 0.2, sx * w / 2 + 0.2, 0.2, z, z + h)
    with place((x, yf + depth / 2, 0), rz=math.pi / 2):
        roof(-depth / 2, depth / 2, (-w / 2, z + h), (0, z + h + w * 0.62), (w / 2, z + h), mats, rows=2, segs=1, sag=0.0,
             gov=0.7, ov=0.7, seed=seed, gable=wall, th=0.4)


def chimney(x, y, z0, z1, s=2.2, m='k_mid', lean=0.3, fire=True):
    zm = z0 + (z1 - z0) * 0.6
    lid(m, (x, y, (z0 + zm) / 2), (s, s, zm - z0))
    box(m, (x + lean * 0.5, y, (zm + z1) / 2 - 0.1), (s * 0.84, s * 0.84, z1 - zm + 0.2), (0, 0.05 if lean > 0 else -0.05, 0))
    box('k_dark', (x + lean, y, z1 + 0.15), (s * 1.12, s * 1.12, 0.6), (0, 0.05 if lean > 0 else -0.05, 0.04))
    cyl('k_dark', (x + lean, y, z1 + 0.4), 0.5, 1.0, 6, 0.4)
    if fire:
        FX.append(('smoke', tuple(round(q, 1) for q in XF @ Vector((x + lean, y, z1 + 1.6)))))



# ---------------------------------------------------------------- the cult's own marks (unit cell x -0.5..0.5, z 0..1)
def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _spiral(cx, cz, r0, r1, turns, n, a0=0.0, sgn=1):
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(a0 + sgn * 2 * math.pi * turns * i / n),
             cz + (r0 + (r1 - r0) * i / n) * math.sin(a0 + sgn * 2 * math.pi * turns * i / n)) for i in range(n + 1)]


def _eye():
    top = [(-0.5 + i / 8, 0.5 + 0.27 * math.sin(math.pi * i / 8)) for i in range(9)]
    bot = [(-0.5 + i / 8, 0.5 - 0.27 * math.sin(math.pi * i / 8)) for i in range(9)]
    pupil = _spiral(0, 0.5, 0.02, 0.17, 1.6, 12, math.pi / 2)
    rays = [[(-0.2, 0.86), (-0.3, 1.0)], [(0, 0.87), (0, 1.02)], [(0.2, 0.86), (0.3, 1.0)]]
    return [top, bot, pupil] + rays


def _moon():
    """The Hood Moon: a tapered moon lying on its horns like a hood, three sparks in a curve under it. Faces, not strokes,
    so it stays open at any size (never one star alone in the hollow, never upright like a faith's crescent, no tail)."""
    tilt = math.radians(-80)

    def lean(x, z):
        return (x * math.cos(tilt) - z * math.sin(tilt), 0.52 + x * math.sin(tilt) + z * math.cos(tilt))
    n = 8
    span = math.radians(118)
    outer = [(0.06 + 0.5 * math.cos(math.pi - span + 2 * span * i / n), 0.5 * math.sin(math.pi - span + 2 * span * i / n)) for i in range(n + 1)]
    a_in = math.atan2(outer[0][1], outer[0][0] - 0.2)
    r_in = math.hypot(outer[0][1], outer[0][0] - 0.2)
    inner = [(0.2 + r_in * math.cos(a_in + 2 * (math.pi - a_in) * i / n), r_in * math.sin(a_in + 2 * (math.pi - a_in) * i / n)) for i in range(n + 1)]
    faces = []
    for i in range(n):
        f = [outer[i], outer[i + 1], inner[i + 1], inner[i]]
        faces.append([lean(*p) for k, p in enumerate(f) if not (i == 0 and k == 3 or i == n - 1 and k == 2)])
    for x, z in ((0.37, 0.31), (0.47, 0.0), (0.37, -0.31)):
        faces.append([lean(x + 0.095 * math.cos(math.pi * (2 * k + 1) / 6), z + 0.095 * math.sin(math.pi * (2 * k + 1) / 6)) for k in range(6)])
    return faces


def _antler():
    """The Antler: a short stem forking into two bent tines, each with a brow point outward, a small diamond held between
    them. Whole tapered faces; no arcs, nothing crossing, no middle prong."""
    faces = [[(-0.075, 0.0), (0.075, 0.0), (0.075, 0.2), (0.0, 0.29), (-0.075, 0.2)]]
    for s in (-1, 1):
        inner = [(0.0, 0.29), (0.25, 0.42), (0.31, 0.68), (0.2, 1.0)]
        outer = [(0.075, 0.2), (0.35, 0.33), (0.45, 0.68), (0.2, 1.0)]
        for k in range(3):
            f = [inner[k], outer[k], outer[k + 1], inner[k + 1]]
            faces.append([(s * x, z) for x, z in (f[:3] if k == 2 else f)])
        faces.append([(s * x, z) for x, z in ((0.35, 0.33), (0.6, 0.52), (0.39, 0.47))])
    return faces + [[(0.0, 0.5), (0.1, 0.63), (0.0, 0.76), (-0.1, 0.63)]]


def _steps():
    """The Stream: a slow vertical wave with three dots beside it."""
    wave = [(0.16 * math.sin(i * math.pi / 6), 1.0 - i / 18) for i in range(19)]
    dots = [[(-0.4, 0.75), (-0.4, 0.8)], [(-0.4, 0.35), (-0.4, 0.4)], [(0.4, 0.55), (0.4, 0.6)]]
    return [wave] + dots


SIGILS = {'eye': _eye(), 'steps': _steps()}
FACES = {'moon': _moon(), 'antler': _antler()}   # marks of whole faces


def sigil(kind, M, size, mat='runa', width=0.18, lift=0.06, pupil=0.0):
    """Draws a mark on the local XZ plane of M (centred on x=0, z from 0 to size), facing local -Y. `pupil` lifts the
    Eye's spiral further off its ground (a cloth's folds)."""
    out = M.to_3x3() @ Vector((0, -1, 0))
    for face in FACES.get(kind, ()):
        quad(mat, [M @ Vector((x * size, -lift, z * size)) for x, z in face], out)
    for k, line in enumerate(SIGILS.get(kind, ())):
        up = lift + (pupil if kind == 'eye' and k == 2 else 0.0)
        pts = [M @ Vector((x * size, -up, z * size)) for x, z in line]
        for p0, p1 in zip(pts, pts[1:]):
            ribbon(mat, p0, p1, width, out)


# ---------------------------------------------------------------- layout (v02: everything of v01 moved back by OY)
OY = 14.0
FIOLET = ('dach_f', 'dach_f2', 'dach_f3')
WEGIEL = ('dach_w', 'dach_w2', 'dach_w3')
SLOMA = ('sloma', 'sloma2', 'sloma3')
DARN = ('strzecha', 'strzecha3', 'mech')
C = Vector((0.0, -7.0 + OY))      # ritual circle centre
RING = 10.0                       # carved stones
MC = Vector((0.0, 19.0 + OY))     # mound centre
MRX, MRY, MH = 17.0, 14.0, 13.0   # mound radii and height (v01: 15 x 12.5, 12)
PY = 12.0 + OY                    # the portal face (y)
P0 = PY - 10.0                    # where the entrance cut starts
NW = 3.3                          # half-width of the cut entrance passage floor
NW2 = 5.0                         # ... where the mound's full height starts again
PRX, PRY = 66.0, 54.0             # the palisade / boundary ellipse
GATE_Y = -52.5
D2R = math.radians
HOUSES = [  # (kind, x, y, facing (deg, the way the door looks), seed, options)
    ('tall', -22.0, -42.0, 25, 1, (FIOLET, 'tynk_c', 1)),       # by the gate, west: the first gable one sees
    ('round', 23.0, -41.5, 150, 2, (WEGIEL, 1.0)),              # by the gate, east
    ('turf', -50.5, -25.0, 4, 3, (1,)),                          # west lane, outer row
    ('shed', -28.0, -20.5, -4, 4, ()),                           # facing the yard
    ('hood', -26.0, -4.0, -18, 5, (DARN, 1.0)),
    ('round', -52.5, 18.0, -12, 6, (SLOMA, 0.95)),
    ('hood', 28.0, -20.0, 186, 7, (SLOMA, 0.95)),             # east, facing the yard
    ('tall', 50.0, -26.0, 176, 8, (WEGIEL, 'tynk_c2', -1)),     # east lane, outer row
    ('turf', 54.5, -7.0, 178, 9, (-1,)),
    ('stilt', 54.0, 20.0, 200, 10, ()),
]
LEADER = (-41.0, 35.0, -38, 21)
HALL = (39.0, 32.0, -100, 22)
GARDEN = (-54.0, -4.0)
RACKS = [(-31.0, 13.0, 0.3), (35.5, -11.0, 0.9)]
FIREPITS = [(-40.0, -13.0), (40.5, -15.0)]
ELITE = (37.9, 6.7)                                              # the Elite's circle (r 11.4 stays free)
SPOTS = [(h[1], h[2]) for h in HOUSES] + [LEADER[:2], HALL[:2]]
FLATS = ([(C.x, C.y, 12.5, 17.0)] + [(x, y, 6.5, 10.0) for x, y in SPOTS[:-2]]
         + [(LEADER[0], LEADER[1], 8.0, 12.0), (HALL[0], HALL[1], 10.0, 14.0), (GARDEN[0], GARDEN[1], 6.0, 9.0),
            (ELITE[0], ELITE[1], 10.5, 13.5)])


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def base(x, y):
    """Upland shelf: rising toward the mound (+Y), a raised back terrace beside the mound (leader, hall), a gentle swell,
    a rim rising beyond the palisade."""
    h = 0.04 * y + 0.6 * math.sin(x * 0.06 + 0.4) * math.cos(y * 0.05 + 1.1) + 0.25 * math.sin(x * 0.17 + y * 0.13)
    h += 1.8 * smooth(14.0, 24.0, y) * smooth(14.0, 22.0, abs(x))
    r = math.hypot(x / (PRX + 2), y / (PRY + 2))
    h += 2.6 * smooth(0.96, 1.2, r) * (0.6 + 0.4 * math.sin(math.atan2(y, x) * 3 + 0.5))
    return h


def mound(x, y):
    d = math.hypot((x - MC.x) / MRX, (y - MC.y) / MRY)
    if d >= 1:
        return 0.0
    m = MH * (0.5 + 0.5 * math.cos(math.pi * d)) ** 0.85
    if y < PY:
        m *= smooth(NW + 0.1, NW2 - 0.1, abs(x))
    return m


def floor_drop(x, y):
    """The entrance passage floor dips toward the portal."""
    if abs(x) < NW2 and P0 < y < PY:
        return -0.9 * smooth(P0, PY - 1.5, y) * (1 - smooth(NW, NW2, abs(x)))
    return 0.0


def ground0(x, y):
    h = base(x, y)
    for fx, fy, r0, r1 in FLATS:
        w = 1 - smooth(r0, r1, math.hypot(x - fx, y - fy))
        if w > 0:
            h = h * (1 - w) + base(fx, fy) * w
    return h


def ground(x, y):
    return ground0(x, y) + mound(x, y) + floor_drop(x, y)


def path_x(y):
    return 1.6 * math.sin(y * 0.11 + 0.8)


GX = (-70.0, 70.0)
GY = (-60.0, 60.0)


def _ell(cx, cy, rx, ry, n, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# earth paths (polylines, half-width): the gate path, a ring round the circle, two lanes and their spurs to the side exits
PATHS = [
    ([(path_x(y), y) for y in range(-62, -4, 2)], 1.9),
    (_ell(C.x, C.y, 17.5, 16.0, 28), 1.6),
    ([(-16.0, 4.0), (-28.0, 4.0), (-40.0, 3.0), (-52.0, 4.5), (-70.0, 4.0)], 1.7),
    ([(16.0, 4.0), (28.0, 3.0), (40.0, 3.0), (52.0, 3.5), (70.0, 3.0)], 1.7),
    ([(-41.0, -44.0), (-40.0, -30.0), (-39.0, -14.0), (-40.0, 3.0), (-38.5, 16.0), (-37.0, 27.0), (-38.0, 30.0)], 1.8),
    ([(41.0, -44.0), (40.0, -30.0), (39.5, -14.0), (40.0, 3.0), (38.0, 14.0), (37.0, 19.0)], 1.8),
    ([(-41.0, -44.0), (-26.0, -47.0), (-10.0, -49.0), (path_x(-50), -50.0), (10.0, -49.0), (26.0, -46.0), (41.0, -44.0)], 1.5),
]


def path_d(x, y):
    """Distance from (x, y) to the nearest path's edge (negative = on the path)."""
    best = 1e9
    for pts, hw in PATHS:
        for a, b_ in zip(pts, pts[1:]):
            best = min(best, seg_dist((x, y), a, b_) - hw)
    return best


def path_g(x, y):
    """Distance from the rune path's middle line."""
    return abs(x - path_x(y)) if y < C.y - 10 else 99.0


def ground_mesh():
    xs = sorted(set([round(GX[0] + i * 3.2, 2) for i in range(45)] + [-NW, NW, -NW2, NW2, -1.6, 1.6]))
    ys = sorted(set([round(GY[0] + i * 3.2, 2) for i in range(39)] + [PY - 0.05, PY, P0 + 1.0, P0 + 4.0, P0 + 7.0]))
    xs = [x for x in xs if GX[0] <= x <= GX[1]]
    ys = [y for y in ys if GY[0] <= y <= GY[1]]
    rr = random.Random(5)
    b = bmesh.new()
    grid = []
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            edge = i in (0, len(xs) - 1) or j in (0, len(ys) - 1)
            jx = 0 if (edge or abs(abs(x) - NW) < 0.01 or abs(abs(x) - NW2) < 0.01) else rr.uniform(-0.35, 0.35)
            jy = 0 if (edge or abs(y - PY) < 0.1) else rr.uniform(-0.35, 0.35)
            px, py = x + jx, y + jy
            if j == 0:
                py += 0.5   # off the line y -60 of the game's relief grid (step 3): the ground laps over this edge too
            if abs(y - (PY - 0.05)) < 0.01 and abs(px) < NW2:
                z = ground0(px, py) + floor_drop(px, py)          # the foot of the earth face behind the portal
            else:
                z = ground(px, py)
            if not edge and mound(px, py) < 0.2 and math.hypot(px - ELITE[0], py - ELITE[1]) > 11.5 and path_g(px, py) > 2.8:
                z += rr.uniform(-0.12, 0.12)
            if edge:
                z = ground(px, py) - 1.2
            row.append(b.verts.new((px, py, z)))
        grid.append(row)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            b.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    # sort the triangles into materials by where they lie
    lay = b.faces.layers.int.new('mat')
    for f in b.faces:
        c = f.calc_center_median()
        x, y = c.x, c.y
        rc = math.hypot(x - C.x, y - C.y)
        mnd = mound(x, y)
        pd = path_d(x, y) + rr.uniform(-0.6, 0.6)
        if abs(x) < NW + 0.6 and P0 - 1.0 < y < PY + 0.3 and f.normal.z > 0.5:
            m = 'ziemia2'
        elif f.normal.z < 0.55:
            m = 'ziemia'
        elif mnd > 0.4:
            m = 'trawa_k' if rr.random() > 0.18 else 'mech'
        elif pd < 0:
            m = 'ziemia'
        elif math.hypot(x - 1, (y + 26) * 1.05) < 14 + 3 * math.sin(math.atan2(y + 26, x) * 5) and rr.random() < 0.72:
            m = 'ziemia' if rr.random() < 0.6 else 'ziemia2'
        elif pd < 1.4 and rr.random() < 0.5:
            m = 'ziemia2'
        elif abs(x - GARDEN[0]) < 7.0 and abs(y - GARDEN[1]) < 5.5:
            m = 'ziemia2'
        elif rc < 3.8:
            m = 'ziemia2'
        elif 5.6 < rc < 8.0 + 0.4 * math.sin(math.atan2(y - C.y, x) * 5):
            m = 'ziemia'
        elif rc < 12.5 and rr.random() < 0.35:
            m = 'ziemia'
        elif any(math.hypot(x - hx, y - hy) < 6.6 for hx, hy in SPOTS) and rr.random() < 0.6:
            m = 'ziemia'
        else:
            m = rr.choice(('trawa', 'trawa', 'trawa2', 'mech' if rr.random() < 0.3 else 'trawa2'))
        f[lay] = MATS.index(m)
    for m in set(MATS):
        sub = bmesh.new()
        vm = {}
        for f in b.faces:
            if MATS[f[lay]] != m:
                continue
            vs = []
            for v in f.verts:
                if v not in vm:
                    vm[v] = sub.verts.new(v.co)
                vs.append(vm[v])
            sub.faces.new(vs)
        if len(sub.faces):
            merge(sub, m)
        else:
            sub.free()
    b.free()


MATS = ['trawa', 'trawa2', 'trawa_k', 'mech', 'ziemia', 'ziemia2']


# ---------------------------------------------------------------- standing stones
def slab_pts(w, d, h, rr):
    """A weathered upright slab: chipped sections, tapering, a ragged top."""
    pts = []
    bulge = rr.uniform(0.0, 0.07)
    for z in (0.0, h * 0.35, h * 0.7):
        t = z / h
        sx = w / 2 * (1 - 0.2 * t + bulge * math.sin(t * math.pi)) * rr.uniform(0.95, 1.05)
        sy = d / 2 * (1 - 0.14 * t)
        for px, py in ((1, 0.5), (0.72, 1), (-0.72, 1), (-1, 0.5), (-1, -0.5), (-0.72, -1), (0.72, -1), (1, -0.5)):
            j = rr.uniform(0.86, 1.0) if abs(py) < 1 else 1.0
            zz = z + (rr.uniform(-0.5, 0.5) if z > 0 else 0)
            pts.append((px * sx * j, py * sy * j, zz))
    sx, sy = w / 2 * 0.72, d / 2 * 0.8
    slope = rr.uniform(-0.2, 0.2) * w
    for px in (-0.9, -0.3, 0.3, 0.9):
        for py in (-0.65, 0.6):
            pts.append((px * sx, py * sy, h - (abs(px) ** 1.5) * h * 0.08 + px * slope + rr.uniform(-0.35, 0.2)))
    return pts


def standing_stone(p, facing, w, d, h, mat, marks, seed, tilt=0.0, mark_size=None, both=False, skirt=True):
    """A carved stone at p (xy) whose carved face looks toward `facing` (an angle); marks are drawn up its face."""
    rr = random.Random(seed)
    x, y = p
    z = ground(x, y) - 1.2
    # local -Y is the carved face: rotate so that -Y points along `facing`
    M = mtx((x, y, z), (0, 0, facing + math.pi / 2)) @ Euler((tilt, 0, 0), 'XYZ').to_matrix().to_4x4()
    hh = h + 1.2
    hull(mat, slab_pts(w, d, hh, rr), M)
    # moss cap and skirt
    hull('mech', [M @ Vector((rr.uniform(-0.3, 0.3) * w, rr.uniform(-0.45, 0.45) * d, hh * rr.uniform(0.9, 0.99) + 0.05))
                  for _ in range(7)] + [M @ Vector((0, 0, hh * 0.86))])
    pts = []
    for k in range(8 if skirt else 0):
        a = 2 * math.pi * k / 8
        pts.append(M @ Vector((math.cos(a) * w * 0.56, math.sin(a) * d * 0.62, 0.9)))
        pts.append(M @ Vector((math.cos(a) * w * 0.52, math.sin(a) * d * 0.58, 1.2 + rr.uniform(0.2, 0.7))))
    if pts:
        hull('mech', pts)
    size = mark_size or min(w * 0.62, 1.9)
    zc = hh * 0.86 - size
    faces = (-1, 1) if both else (-1,)
    for face in faces:
        for k, kind in enumerate(marks):
            zz = zc - k * size * 1.25
            if zz < 1.6:
                break
            sx, sy = w / 2 * (1 - 0.2 * zz / hh), d / 2 * (1 - 0.14 * zz / hh)
            Mf = M @ Matrix.Translation((0, face * (sy + 0.08), zz))
            if face > 0:
                Mf = Mf @ Matrix.Rotation(math.pi, 4, 'Z')
            sigil(kind, Mf, size * (1.0 if k == 0 else 0.8), 'runa', 0.17 + 0.03 * size)
    return M, hh


def circle():
    """Eight carved stones, the candle ring, the trodden ground and the altar."""
    front = -math.pi / 2
    kinds = [['eye', 'steps'], ['moon', 'antler'], ['antler', 'eye'], ['steps', 'moon']]
    spec = [(38, 2.6, 1.5, 6.5), (72, 2.4, 1.4, 5.2), (108, 2.8, 1.6, 7.4), (142, 2.5, 1.5, 6.0)]
    k = 0
    for sgn in (-1, 1):
        for i, (deg, w, d, h) in enumerate(spec):
            a = front + sgn * math.radians(deg + R.uniform(-3, 3))
            p = (C.x + RING * math.cos(a), C.y + RING * math.sin(a))
            facing = a + math.pi + R.uniform(-0.12, 0.12)
            mat = ('k_mid', 'k_dark', 'k_v', 'k_mid')[(i + (sgn > 0)) % 4]
            standing_stone(p, facing, w, d, h, mat, kinds[(i + (sgn > 0) * 2) % 4], 300 + k, R.uniform(-0.06, 0.06))
            # a cluster of candles at the foot of every other stone
            if (i + (sgn > 0)) % 2 == 0:
                fx, fy = C.x + (RING - 1.7) * math.cos(a), C.y + (RING - 1.7) * math.sin(a)
                candles(fx, fy, 2 + (i % 2), 400 + k)
            k += 1
    # candle ring (pairs) on the trodden ring, leaving the path and the way to the mound open
    for i in range(14):
        a = 2 * math.pi * (i + 0.5) / 14
        if abs(math.sin(a)) > 0.94:
            continue
        x, y = C.x + 6.8 * math.cos(a), C.y + 6.8 * math.sin(a)
        candles(x, y, 1 + i % 2, 500 + i, spread=0.35)
    altar()


def candle(x, y, h=0.7, r=0.16, light=False):
    z = ground(x, y) - 0.05
    cyl('wosk', (x, y, z), r, h, 4, r * 0.92, (0, 0, x * 3.1))
    cyl('plomyk', (x, y, z + h + 0.05), 0.1 + r * 0.25, 0.36, 3, 0.0, (0, 0, y * 2.3))
    if light:
        LIGHTS.append(((x, y, z + h + 0.6), 10, (0.85, 1.0, 0.6), 6))


def candles(x, y, n, seed, spread=0.55):
    rr = random.Random(seed)
    for k in range(n):
        a = rr.uniform(0, 6.28)
        rad = 0 if k == 0 else rr.uniform(0.25, spread)
        candle(x + rad * math.cos(a), y + rad * math.sin(a), rr.uniform(0.4, 1.1), rr.uniform(0.13, 0.2), light=(k == 0 and seed % 3 == 0))


def bowl(c, r, mat='metal', fire='ogien_z'):
    x, y, z = c
    cyl(mat, (x, y, z), r * 0.6, r * 0.55, 8, r)
    cyl('zar', (x, y, z + r * 0.42), r * 0.86, 0.1, 8)
    for k, (dx, dy, hh, rad) in enumerate(((0, 0, 1.5, 0.45), (0.32, 0.15, 1.0, 0.3), (-0.3, -0.12, 1.1, 0.3))):
        cyl(fire, (x + dx * r, y + dy * r, z + r * 0.45), rad * r, hh * r, 5, 0.0, (0, 0, k))


def charm(top, length, seed, feathers=2, bones=2):
    """A cord hanging from `top` with small bones and feathers tied along it."""
    rr = random.Random(seed)
    tx, ty, tz = top
    bot = Vector((tx + rr.uniform(-0.1, 0.1), ty + rr.uniform(-0.1, 0.1), tz - length))
    beam('sznur', top, bot, 0.06)
    for k in range(bones):
        z = tz - length * (0.35 + 0.5 * k / max(1, bones))
        p = Vector((tx, ty, z))
        a = rr.uniform(0, 6.28)
        d = Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, 0.55))
        beam('kosc', p - d / 2, p + d / 2, 0.12)
        rock('kosc', p - d / 2, (0.14, 0.14, 0.12), seed * 10 + k, 6)
        rock('kosc', p + d / 2, (0.14, 0.14, 0.12), seed * 10 + k + 5, 6)
    for k in range(feathers):
        a = rr.uniform(0, 6.28)
        p = bot + Vector((0.05 * k, 0, 0.1 * k))
        M = mtx(p, (rr.uniform(-0.3, 0.3), 0, a))
        prism('pioro' if k % 2 == 0 else 'pioro2', [(0, 0), (0.12, -0.25), (0.06, -1.0), (0, -1.15), (-0.06, -1.0), (-0.12, -0.25)],
              0.04, M)


def skull(c, facing, s=1.0, antlers=True):
    """An animal skull (deer), bleached bone, no blood."""
    M = mtx(c, (0, 0, facing + math.pi / 2))
    hull('kosc', [(sx * 0.42 * s, sy * s, sz * s) for sx, sy, sz in
                  ((-1, 0.2, 0.3), (1, 0.2, 0.3), (-1, 0.3, -0.2), (1, 0.3, -0.2), (-0.8, -0.2, 0.45), (0.8, -0.2, 0.45),
                   (-0.4, -1.0, 0.0), (0.4, -1.0, 0.0), (-0.3, -1.05, -0.25), (0.3, -1.05, -0.25), (0, 0.45, 0.1))], M)
    for sx in (-1, 1):
        box('mrok', tuple(M @ Vector((sx * 0.28 * s, -0.32 * s, 0.26 * s))), (0.2 * s, 0.2 * s, 0.14 * s), (0, 0, facing))
    if antlers:
        for sx in (-1, 1):
            p0 = M @ Vector((sx * 0.3 * s, 0.05 * s, 0.4 * s))
            p1 = M @ Vector((sx * 0.9 * s, 0.2 * s, 1.3 * s))
            p2 = M @ Vector((sx * 1.1 * s, 0.1 * s, 2.2 * s))
            beam('kosc', p0, p1, 0.14 * s)
            beam('kosc', p1, p2, 0.11 * s)
            beam('kosc', p1.lerp(p2, 0.3), M @ Vector((sx * 1.5 * s, -0.2 * s, 1.75 * s)), 0.09 * s)


def altar():
    rr = random.Random(41)
    gz = ground(C.x, C.y)
    for sx in (-2.0, 2.0):
        rock('k_dark', (C.x + sx, C.y, gz + 0.3), (0.95, 1.8, 1.2), 2200 + int(sx * 10), 10, 0.4)
    top = gz + 1.45
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz, k in ((0, 1.0), (0.9, 0.93)):
                pts.append((C.x + sx * 3.5 * k + rr.uniform(-0.12, 0.12), C.y + sy * 2.2 * k + rr.uniform(-0.1, 0.1), top + sz))
    for sx, sy in ((0, -1.05), (0, 1.05), (-1.05, 0), (1.05, 0)):
        pts.append((C.x + sx * 3.5, C.y + sy * 2.2, top + 0.45))
    hull('k_v', pts)
    st = top + 0.9
    # the Eye carved in the slab's top, read from the path side (its rays point at the mound)
    Mt = mtx((C.x, C.y - 1.55, st + 0.01), (-math.pi / 2, 0, 0))
    sigil('eye', Mt, 3.1, 'runa', 0.2, 0.0)
    # bowl of green fire, candles at the corners, a skull, feathers and charms laid on it
    bowl((C.x + 2.2, C.y + 0.9, st), 0.75)
    LIGHTS.append(((C.x + 2.2, C.y + 0.9, st + 1.8), 160, GREEN, 18))
    for cx, cy in ((-3.0, -1.6), (-2.6, -1.8), (3.0, -1.6), (-3.0, 1.6), (2.9, 1.7), (2.55, 1.85)):
        candle(C.x + cx, C.y + cy, rr.uniform(0.6, 1.2), 0.18)
    LIGHTS.append(((C.x - 2.8, C.y - 1.6, st + 1.6), 14, (0.85, 1.0, 0.6), 6))
    skull((C.x - 2.1, C.y + 1.0, st + 0.3), -math.pi / 2 + 0.3, 0.6, True)
    for k in range(3):
        M = mtx((C.x - 0.6 + k * 0.5, C.y + 1.6, st + 0.03), (-math.pi / 2, 0, 0.3 + k * 0.25))
        prism('pioro' if k != 1 else 'pioro2', [(0, 0), (0.14, -0.3), (0.07, -1.2), (0, -1.35), (-0.07, -1.2), (-0.14, -0.3)], 0.04, M)
    # candles on the ground round the altar
    for sx, sy in ((-4.4, -2.6), (4.3, -2.7), (-4.3, 2.6), (4.4, 2.5)):
        candles(C.x + sx, C.y + sy, 3, 2300 + int(sx * 10 + sy))


# ---------------------------------------------------------------- braziers
def brazier(x, y, seed):
    rr = random.Random(seed)
    gz = ground(x, y)
    top = gz + 3.2
    legs = []
    for k in range(3):
        a = 2 * math.pi * k / 3 + rr.uniform(-0.2, 0.2)
        foot = Vector((x + 1.15 * math.cos(a), y + 1.15 * math.sin(a), gz - 0.2))
        legs.append(foot)
        beam('metal', foot, (x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), top - 0.2), 0.16)
    cyl('metal', (x, y, top - 0.5), 0.45, 0.8, 7, 1.15)
    cyl('metal', (x, y, top + 0.28), 1.15, 0.12, 7, 1.22)
    cyl('zar', (x, y, top + 0.25), 1.0, 0.12, 7)
    for k, (dx, dy, h, r, m) in enumerate(((0, 0, 3.0, 0.75, 'ogien_f'), (0.35, 0.25, 2.1, 0.5, 'ogien_z'),
                                           (-0.4, 0.1, 2.3, 0.48, 'ogien_f'), (0.05, -0.4, 1.8, 0.45, 'ogien_z'),
                                           (-0.1, 0.45, 1.4, 0.4, 'ogien_f'))):
        cyl(m, (x + dx, y + dy, top + 0.3), r, h * rr.uniform(0.9, 1.1), 5, 0.0, (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), k))
    LIGHTS.append(((x, y, top + 2.0), 300, VIOLET, 22))


# ---------------------------------------------------------------- huts
def charm_lite(top, length, seed):
    """A cheaper charm: a cord, one bone, one feather."""
    rr = random.Random(seed)
    tx, ty, tz = top
    bot = Vector((tx + rr.uniform(-0.1, 0.1), ty + rr.uniform(-0.1, 0.1), tz - length))
    beam('sznur', top, bot, 0.06)
    p = Vector((tx, ty, tz - length * 0.5))
    beam('kosc', p - Vector((0.05, 0, 0.25)), p + Vector((0.05, 0, 0.25)), 0.13)
    M = mtx(bot, (rr.uniform(-0.3, 0.3), 0, rr.uniform(0, 6.28)))
    prism('pioro' if seed % 2 else 'pioro2', [(0, 0), (0.12, -0.25), (0, -1.1), (-0.12, -0.25)], 0.04, M)


# ---------------------------------------------------------------- the cult's houses (v03): five kinds, none a copy of
# another's outline: a tall jettied house, a round hut under a bent cone, a long turf house, a hooded hut (v02's), a hut
# on stilts, a candle maker's open shed; the elder's double house, the long assembly hall, the tower on the barrow


def seat(x, y, facing):
    """A house's place: its front (local -Y) looks along `facing` degrees, its floor on the ground."""
    return place((x, y, ground(x, y) - 0.1), rz=D2R(facing) + math.pi / 2)


def mark_disc(M, r, kind='eye', n=10):
    """A round board with a mark on it, facing local -Y of M (its middle at the origin)."""
    prism('rygle', [(r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)], 0.3, M)
    s = r * 1.55
    sigil(kind, M @ Matrix.Translation((0, -0.17, -s * 0.5)), s, 'runa', 0.16 + 0.03 * r, 0.03)


def great_eye(M, w):
    """The Eye, as a thing: a dark almond in a carved rim, a violet iris with the spiral, five timber rays. w = its width."""
    n = 14
    h = w * 0.31
    up = [(-w / 2 + w * k / (n / 2), h * math.sin(math.pi * k / (n / 2))) for k in range(n // 2 + 1)]
    lens = up + [(x, -z) for x, z in reversed(up[1:-1])]
    prism('rygle', [(x * 1.22, z * 1.36) for x, z in lens], 0.5, M)
    prism('mrok', lens, 0.2, M @ Matrix.Translation((0, -0.22, 0)))
    out = M.to_3x3() @ Vector((0, -1, 0))
    for (xa, za), (xb, zb) in zip(lens, lens[1:] + lens[:1]):
        ribbon('runa', M @ Vector((xa, -0.36, za)), M @ Vector((xb, -0.36, zb)), w * 0.05, out)
    r = h * 0.82
    prism('okno', [(r * math.cos(2 * math.pi * k / 10), r * math.sin(2 * math.pi * k / 10)) for k in range(10)], 0.12, M @ Matrix.Translation((0, -0.36, 0)))
    sp = _spiral(0, 0, 0.1, r * 0.72, 1.7, 13, math.pi / 2)
    for (xa, za), (xb, zb) in zip(sp, sp[1:]):
        ribbon('mrok', M @ Vector((xa, -0.45, za)), M @ Vector((xb, -0.45, zb)), w * 0.045, out)
    for k in range(-2, 3):
        a = math.pi / 2 - k * 0.36
        p0 = Vector((math.cos(a) * w * 0.5, 0, h * 1.1 - abs(k) * w * 0.035))
        p1 = p0 + Vector((math.cos(a), 0, math.sin(a))) * w * (0.3 if k % 2 == 0 else 0.2)
        d = (p1 - p0).normalized()
        q = Vector((-d.z, 0, d.x)) * w * 0.045
        hull('rygle', [M @ (p0 + q + Vector((0, y, 0))) for y in (-0.2, 0.2)] + [M @ (p0 - q + Vector((0, y, 0))) for y in (-0.2, 0.2)] + [M @ p1])


def horns(x, y, z, s=1.0, out=-1):
    """A ridge's end drawn up into a curled timber horn (local coordinates; `out` along y)."""
    P = [Vector((x, y, z)), Vector((x, y + out * 1.1 * s, z + 0.7 * s)), Vector((x, y + out * 1.7 * s, z + 1.9 * s)), Vector((x, y + out * 1.3 * s, z + 3.0 * s))]
    for k in range(3):
        beam('rygle', P[k], P[k + 1], (0.5 - 0.12 * k) * s)


def tall_house(x, y, facing, mats, wall, seed, flip=1):
    """Two storeys jettied over a plank ground floor, a steep swaying gable to the front; leaning."""
    W, D = 8.6, 8.4
    with seat(x, y, facing), bent([(0, 0, 0, 1), (5.6, 0, 0, 1), (11.5, 0.55 * flip, -0.3, 1.03), (24, -1.0 * flip, -0.9, 1)]):
        boxr('k_dark', -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.3, D / 2 + 0.3, -1.4, 0.9)
        boxr('deski2', -W / 2, W / 2, -D / 2, D / 2, 0.9, 5.6)
        with side(W, D, 'f'):
            posts(W, 0.9, 5.6, (0.4 * flip,), t=0.45)
            door(-1.9 * flip, 2.3, 0.5, 4.7, lamp=flip)
            win(2.4 * flip, 1.6, 2.2, 4.4, 'd')
        for n in ('l', 'r', 'b'):
            with side(W, D, n):
                posts(D, 0.9, 5.6, (), [(-3.4, -1.6)], t=0.45)
                if n != 'b':
                    win(0.8, 1.6, 2.2, 4.4, 't')
        j = 0.9
        boxr('rygle', -W / 2 - j - 0.25, W / 2 + j + 0.25, -D / 2 - j - 0.25, D / 2 + j + 0.25, 5.6, 6.1)
        boxr(wall, -W / 2 - j, W / 2 + j, -D / 2 - j, D / 2 + j, 6.1, 11.4)
        for n in ('f', 'l', 'r', 'b'):
            with side(W, D, n, j):
                L = W + 2 * j
                posts(L, 6.1, 11.4, (-1.7, 1.7), [(-L / 2 + 0.4, -2.0), (L / 2 - 0.4, 2.0)], t=0.45)
                win(0, 2.0, 7.7, 10.2, 'd' if n in 'fb' else 't')
        e = W / 2 + j
        with place((0, 0, 0), rz=math.pi / 2):
            roof(-D / 2 - j, D / 2 + j, (-e, 11.4), (0, 21.6), (e, 11.4), mats, rows=4, segs=3, sag=0.8, ov=1.3, seed=seed, gable='deski')
        with side(W + 2 * j, D + 2 * j, 'f', 0.05):
            mark_disc(mtx((0, -0.2, 14.4)), 1.5)
        with side(W + 2 * j, D + 2 * j, 'b', 0.05):
            win(0, 1.5, 13.2, 15.4, 'd')
        horns(0, -D / 2 - j - 1.0, 21.7, 1.1)
        chimney(2.6 * flip, 2.0, 13, 22.6, 1.7, lean=0.5 * flip)
        charm_lite((-3.9 * flip, -D / 2 - j - 0.95, 13.6), 3.4, seed * 3)       # (its end in the gable board)


def round_hut(x, y, facing, mats, seed, s=1.0):
    """A stone drum under a tall bent cone, a small gabled porch."""
    r, n = 4.7, 9
    a0 = -math.pi / 2 - math.pi / n          # a side faces the front
    with seat(x, y, facing), scaled(s), bent([(0, 0, 0, 1.05), (6, 0, 0, 1), (21, 0.2, -0.4, 1)]):
        def ring(m, ra, rb, za, zb):
            for i in range(n):
                b0, b1 = a0 + 2 * math.pi * i / n, a0 + 2 * math.pi * (i + 1) / n
                quad(m, [(ra * math.cos(b0), ra * math.sin(b0), za), (ra * math.cos(b1), ra * math.sin(b1), za),
                         (rb * math.cos(b1), rb * math.sin(b1), zb), (rb * math.cos(b0), rb * math.sin(b0), zb)],
                     (math.cos((b0 + b1) / 2), math.sin((b0 + b1) / 2), 0))
        ring('k_mid', r + 0.45, r + 0.1, -1.4, 2.4)
        ring('tynk_c2', r, r, 2.4, 6.4)
        rf = r * math.cos(math.pi / n)
        for k in range(n):
            a = a0 + 2 * math.pi * (k + 0.5) / n
            with place((rf * math.cos(a), rf * math.sin(a), 0), rz=a + math.pi / 2):
                upright('rygle', -1.75, -1.35, 0.3, -0.5, 6.4)
                if k in (2, 4, 6, 8):
                    win(0.15, 1.4, 3.0, 5.0, 'd')
                elif k:
                    level('k_light', -0.7, 0.5, 0.5, 0.6, 1.2)
        with place((0, -rf, 0)):
            boxr('deski', -1.9, 1.9, -1.6, 0.4, -0.6, 4.9)
            with place((0, -1.6, 0)):
                door(0, 2.2, 0.4, 4.4, lamp=0)
            with place((0, -0.6, 0), rz=math.pi / 2):
                roof(-1.1, 2.0, (-1.9, 4.9), (0, 7.8), (1.9, 4.9), mats, rows=2, segs=2, sag=0.1, gov=0.7, ov=0.7, seed=seed + 1, gable='deski2', ends=(True, False))
            mark_disc(mtx((0, -2.6, 6.6)), 0.9, 'moon', 8)
        cone_roof((0, 0), r + 1.6, 5.8, 13.6, n, mats, rows=5, seed=seed, tip=(1.7, 0.4), bell=0.5)
        beam('rygle', (1.7, 0.4, 19.6), (2.9, 0.2, 20.6), 0.3)
        beam('rygle', (2.9, 0.2, 20.6), (3.1, 0.1, 21.6), 0.22)
        charm_lite((2.7, 0.2, 20.4), 1.8, seed)


def old_roof(y0, y1, half, H, sag, seed, sgn):
    """The hooded hut's great roof grown old: on the side the paths run by (local x of the sign `sgn`) a hole patched
    with odd boards, moss creeping up from the eaves, a family of glowing mushrooms; moss and a smaller patch behind."""
    rr = random.Random(seed + 900)

    def at(s, y, t, up=0.0):
        """A point of the slope: along the ridge, t 0 at the eave .. 1 at the ridge, `up` out of it."""
        u = (y - y0) / (y1 - y0)
        dip = -sag * (1 - (2 * u - 1) ** 2) * (0.25 + 0.75 * t)
        z0_ = (2.0 + 0.15 + 0.45 * sag - H * curve(1.2 / half, 0.25)) / (1 - curve(1.2 / half, 0.25))
        return Vector((s * (half * (1 - t) + up * 0.93), y, z0_ + (H - z0_) * curve(t, 0.25) + dip + 0.2 + up * 0.36))

    def moss(s, y, t, w, h, m='mech'):
        n = 6
        rim, top = [], []
        for k in range(n):
            a = 2 * math.pi * k / n
            q = rr.uniform(0.7, 1.15)
            rim.append(at(s, y + w * q * math.cos(a), min(0.97, max(0.0, t + h * q * math.sin(a))), -0.35))
            top.append(at(s, y + 0.8 * w * q * math.cos(a), min(0.97, max(0.0, t + 0.8 * h * q * math.sin(a))), 0.32))
        hull(m, rim + top)

    def patch(s, y, t, n, w):
        """Boards nailed side by side over a hole, no two of one length."""
        for k in range(n):
            a, b_ = y - w * rr.uniform(0.8, 1.1), y + w * rr.uniform(0.8, 1.1)
            ta, tb = t + k * 0.075, t + k * 0.075 + 0.066
            q = rr.uniform(-0.012, 0.012)
            hull(('deski', 'skora', 'deski2')[(k + seed) % 3], [at(s, yy, tt + (q if yy == a else -q), e) for yy in (a, b_) for tt in (ta, tb) for e in (-0.3, 0.42 + 0.06 * (k % 2))])
    ym = (y0 + y1) / 2
    patch(sgn, ym + 1.9, 0.5, 4, 1.7)
    moss(sgn, ym - 2.9, 0.12, 2.6, 0.16)
    moss(sgn, ym - 0.4, 0.05, 2.4, 0.09)
    moss(sgn, ym + 3.7, 0.14, 1.8, 0.14)
    moss(sgn, ym - 2.6, 0.76, 2.1, 0.13)
    for k, (dy, t, s) in enumerate(((-3.7, 0.18, 1.5), (-2.6, 0.12, 1.1), (-2.7, 0.24, 0.9), (-1.7, 0.2, 1.25), (-2.6, 0.77, 1.0), (3.8, 0.22, 1.0))):
        mushroom(tuple(at(sgn, ym + dy, t, 0.3)), s, seed + k)
    patch(-sgn, ym - 1.6, 0.42, 3, 1.4)
    moss(-sgn, ym + 2.4, 0.13, 2.8, 0.15)


def hood_house(x, y, facing, mats, seed, s=1.0):
    """The cult's old hooded hut: one great roof to the ground, its ridge drawn out over the door like a cowl."""
    W, D, H = 7.6, 8.4, 13.4
    with seat(x, y, facing), scaled(s), bent([(0, 0, 0, 1), (4, 0, 0, 1), (H + 3, 0.5 if seed % 4 == 1 else -0.6, -2.0, 1)]):
        for sx in (-1, 1):
            boxr('k_dark', sx * W / 2 - 0.6, sx * W / 2 + 0.6, -D / 2 - 0.4, D / 2 + 0.4, -1.2, 1.3)
        with place((0, 0, 0), rz=math.pi / 2):
            roof(-D / 2, D / 2, (-W / 2, 2.0), (0, H), (W / 2, 2.0), mats, rows=4, segs=4, sag=0.7, gov=1.4, ov=1.2, bell=0.25, seed=seed, gable='deski', th=0.8)
        old_roof(-D / 2 - 1.4, D / 2 + 1.4, W / 2 + 1.2, H, 0.7, seed, -1)
        for n in 'fb':
            with side(W, D, n):
                boxr('deski2' if n == 'f' else 'deski', -W / 2, W / 2, -0.02, 0.3, -1.0, 2.6)
                for u in (-2.6, 2.6):
                    upright('rygle', u - 0.2, u + 0.2, 0.3, 0, 5.6)
                if n == 'f':
                    door(0, 2.3, 0.2, 4.4, m='okno', lamp=0)
                    mark_disc(mtx((0, -0.3, 7.2)), 1.3)
                else:
                    win(0, 1.7, 2.8, 5.0, 'd')
        horns(0, -D / 2 - 1.3, H + 0.1, 1.5)
        for sx in (-1, 1):
            charm_lite((sx * 1.9, -D / 2 - 1.5, H * 0.66), 1.7, seed + sx)
        LIGHTS.append(((0, -D / 2 - 2.0, 2.6), 60, VIOLET, 10))


def turf_house(x, y, facing, seed, flip=1):
    """Long and low, boulder walls, a turf roof almost to the ground with glowing mushrooms on it, a smoke hood."""
    W, D = 13.0, 7.6
    rr = random.Random(seed)
    with seat(x, y, facing), bent([(0, 0, 0, 1), (4, 0, 0, 1), (11, 0.6 * flip, 0.4, 1)]):
        boxr('k_dark', -W / 2, W / 2, -D / 2, D / 2, -1.4, 3.6)
        for n, L in (('f', W), ('l', D), ('r', D)):
            with side(W, D, n):
                for k in range(int(L / 1.5)):
                    u = -L / 2 + 0.7 + k * 1.5
                    if n == 'f' and abs(u - 2.0 * flip) < 1.9:
                        continue
                    z = rr.uniform(0.2, 0.9)
                    level(('k_mid', 'k_light', 'k_v')[k % 3], u - 0.62, u + 0.62, 0.34, z - 0.5, z + 0.5)
        with side(W, D, 'f'):
            door(2.0 * flip, 2.4, 0.2, 4.2, lamp=-flip)
            win(-2.6 * flip, 2.2, 1.7, 3.3, 't')
        roof(-W / 2, W / 2, (-D / 2, 4.2), (0.3, 10.0), (D / 2, 2.2), DARN, rows=3, segs=5, sag=1.2, ov=1.3, seed=seed, gable='deski2', th=0.9)
        for n in ('l', 'r'):
            with side(W, D, n, 0.05):
                win(0, 1.6, 4.6, 6.8, 'd')
        for sx in (-1, 1):
            beam('rygle', (sx * (W / 2 + 0.9), 1.6, 8.2), (sx * (W / 2 + 1.2), -1.4, 12.4), 0.35)
            beam('rygle', (sx * (W / 2 + 0.9), -1.0, 8.2), (sx * (W / 2 + 1.2), 2.0, 12.0), 0.35)
        # the smoke hood on the ridge
        for sy in (-1, 1):
            box('okno', (-2.5 * flip, 0.3 + sy * 0.3, 9.9), (1.5, 0.5, 1.5))
        hull('strzecha2', [(-2.5 * flip + sx * 1.5, 0.3 + sy * 1.4, 10.6) for sx in (-1, 1) for sy in (-1, 1)] + [(-2.5 * flip + sx * 1.5, 0.3, 12.0) for sx in (-1, 1)])
        for k in range(6):
            u = rr.uniform(-W / 2 + 1, W / 2 - 1)
            v = rr.uniform(0.25, 0.75)
            mushroom((u, -(D / 2 + 1.0) * v, 4.2 + (9.4 - 4.2) * (1 - v) * 0.8), rr.uniform(0.7, 1.2), seed + k)


def mushroom(c, s, seed):
    x, y, z = c
    pole('kosc', (x, y, z - 0.5), (x + 0.1 * s, y, z + 0.7 * s), 0.13 * s, 4, 0.1 * s)
    cyl('pak2' if seed % 2 else 'pak', (x + 0.1 * s, y, z + 0.55 * s), 0.55 * s, 0.5 * s, 6, 0.12 * s)


def stilt_house(x, y, facing, seed):
    """The herb woman's hut on four crooked legs, a stair to its porch, bundles hung to dry below, a leaning cap roof."""
    W, D = 8.0, 7.2
    rr = random.Random(seed)
    zf = 5.2
    with seat(x, y, facing), bent([(0, 0, 0, 1.12), (zf, 0, 0, 1), (10.5, -0.6, 0, 1.04), (20, 0.9, -0.6, 1)]):
        for sx in (-1, 1):
            for sy in (-1, 1):
                a = Vector((sx * 3.4 + rr.uniform(-0.4, 0.4), sy * 3.0 + rr.uniform(-0.4, 0.4), -1.0))
                m_ = Vector((sx * 3.0 + rr.uniform(-0.5, 0.5), sy * 2.6 + rr.uniform(-0.4, 0.4), 2.4))
                b_ = Vector((sx * 3.4, sy * 3.0, zf))
                pole('rygle', a, m_, 0.5, 6, 0.4)
                pole('rygle', m_, b_, 0.4, 6, 0.46)
                rock('k_dark', (a.x, a.y, 0.1), (0.9, 0.8, 0.55), seed * 3 + int(a.x * 4), 7, 0.3)
        boxr('rygle', -W / 2 - 0.5, W / 2 + 0.5, -D / 2 - 2.6, D / 2 + 0.5, zf, zf + 0.5)
        z0 = zf + 0.5
        boxr('deski', -W / 2, W / 2, -D / 2, D / 2, z0, z0 + 4.8)
        with side(W, D, 'f'):
            posts(W, z0, z0 + 4.8, (0.2,), t=0.4)
            door(-1.8, 2.2, z0, z0 + 4.0, step=False, lamp=0)
            win(2.1, 1.8, z0 + 1.6, z0 + 3.7, 't')
        for n in ('l', 'r', 'b'):
            with side(W, D, n):
                posts(D, z0, z0 + 4.8, (), [(-2.8, -1.4)], t=0.4)
                win(0.6, 1.7, z0 + 1.6, z0 + 3.7, 'd')
        roof(-W / 2, W / 2, (-D / 2 - 1.4, z0 + 4.6), (0.6, 19.4), (D / 2, z0 + 4.8), SLOMA, rows=4, segs=3, sag=0.7, ov=1.2, seed=seed, gable='deski2')
        for sx in (-1, 1):
            pole('rygle', (sx * 3.7, -D / 2 - 2.2, z0), (sx * 3.7, -D / 2 - 2.0, z0 + 5.0), 0.22, 5)
            with side(W, D, 'r' if sx > 0 else 'l', 0.05):
                win(-0.4 * sx, 1.5, 12.0, 14.2, 'd')
        level_rail = [(0.2, -D / 2 - 2.1), (3.9, -D / 2 - 2.1)]   # on the porch posts' line
        beam('rygle', (*level_rail[0], z0 + 1.7), (*level_rail[1], z0 + 1.5), 0.2)
        pole('rygle', (*level_rail[0], z0), (*level_rail[0], z0 + 1.8), 0.16, 5)
        # the stair to the porch, at the front's left
        for xx in (-6.6, -3.6):
            beam('rygle', (xx, -D / 2 - 7.2, -0.5), (xx, -D / 2 - 2.4, zf), 0.35, 0.3)
        for k in range(5):
            boxr('deski2', -6.8, -3.4, -D / 2 - 2.6 - 0.9 * (5 - k), -D / 2 - 2.6 - 0.9 * (4 - k), zf * k / 5 - 0.1, zf * k / 5 + 0.35)
        boxr('rygle', -6.9, -0.4, -D / 2 - 2.7, -D / 2 - 0.2, zf, zf + 0.45)
        for k in range(5):
            u = -1.6 + k * 1.2
            cyl('lodyga' if k % 2 else 'strzecha2', (u, -D / 2 - 1.9, zf - 1.9 - 0.3 * (k % 2)), 0.05, 2.0 + 0.3 * (k % 2), 5, 0.4)
        chimney(-2.4, 1.6, 12, 20.6, 1.5, 'k_v', lean=-0.5)
        LIGHTS.append(((1.0, -D / 2 - 1.6, z0 + 2.6), 90, VIOLET, 12))


def candle_shed(x, y, facing, seed):
    """The candle maker's open shed: a sloping plank roof on forked posts, a dipping rack, shelves of burning candles."""
    rr = random.Random(seed)
    W = 9.6
    with seat(x, y, facing), bent([(0, 0, 0, 1), (5, 0.2, 0, 1), (9, 0.7, 0, 1)]):
        boxr('deski2', -W / 2, W / 2, 2.6, 2.9, -0.8, 5.4)
        for k in range(4):
            xx = -W / 2 + 0.3 + k * (W - 0.6) / 3
            pole('rygle', (xx, 2.4, -0.8), (xx, 2.4, 5.6), 0.26, 5)
            if k in (0, 3):
                pole('rygle', (xx, -2.8, -0.8), (xx + 0.2, -2.6, 7.2), 0.3, 5)
        for i in range(5):
            x0 = -W / 2 - 0.9 + i * (W + 1.8) / 5
            m = DARN[0] if i % 2 else 'dach_w'
            q = rr.uniform(-0.2, 0.2)
            hull('deski' if i == 2 else m, [(xx, yy, zz + dz) for xx in (x0, x0 + (W + 1.8) / 5 - 0.06) for yy, zz in ((-4.0 + q, 8.0 + q), (3.9, 5.2)) for dz in (0, 0.45)])
        # three steps of shelves with candles, a wax cauldron on stones, a rack of dipped candles
        for j in range(3):
            zz, yy = 1.1 + j * 1.2, 0.9 + j * 0.65
            boxr('deski', -4.3, 1.2, yy - 0.4, yy + 0.4, zz - 0.15, zz + 0.08)
            for k in range(6):
                xx = -3.9 + k * 0.94 + rr.uniform(-0.2, 0.2)
                h = rr.uniform(0.5, 1.0)
                cyl('wosk', (xx, yy, zz + 0.05), 0.2, h, 4, 0.17)
                cyl('plomyk', (xx, yy, zz + h + 0.1), 0.17, 0.5, 3, 0.0)
        cyl('metal', (3.0, 0.4, 0.5), 0.7, 1.3, 8, 1.25)
        cyl('wosk', (3.0, 0.4, 1.62), 1.1, 0.12, 8)
        for k in range(3):
            rock('k_dark', (3.0 + 0.9 * math.cos(k * 2.1), 0.4 + 0.9 * math.sin(k * 2.1), 0.2), (0.5, 0.5, 0.5), seed + k, 7)
        cyl('ogien_f', (3.0, 0.4, 0.0), 0.7, 0.9, 5, 0.2)
        mark_disc(mtx((0.4, -3.1, 6.9)), 1.0, 'moon', 8)
        LIGHTS.append(((-1.2, -0.6, 3.6), 220, (0.95, 0.8, 0.55), 16))


def elder_house(x, y, facing, seed):
    """The elder's double house: a broad stone floor, a jettied upper one under two crossing gables, horned ridges."""
    W, D = 12.0, 8.6
    with seat(x, y, facing), bent([(0, 0, 0, 1), (6, 0, 0, 1), (12, -0.4, -0.3, 1.02), (24, 0.8, -0.5, 1)]):
        boxr('k_mid', -W / 2, W / 2, -D / 2, D / 2, -1.4, 6.0)
        quoins(W, D, -0.4, 6.0, 'k_dark')
        with side(W, D, 'f'):
            door(-2.6, 2.6, 0.5, 5.0, lamp=1)
            win(-5.0 + 0.2, 1.3, 2.4, 4.6, 'd')
        for n in ('l', 'r', 'b'):
            with side(W, D, n):
                ashlar(D - 2, 0.6, 5.4, seed, 5, ('k_dark', 'k_light'))
                win(0, 1.8, 2.4, 4.6, 'd')
        j = 0.8
        boxr('rygle', -W / 2 - j - 0.2, W / 2 + j + 0.2, -D / 2 - j - 0.2, D / 2 + j + 0.2, 6.0, 6.5)
        boxr('tynk_c', -W / 2 - j, W / 2 + j, -D / 2 - j, D / 2 + j, 6.5, 11.6)
        for n, L in (('f', W), ('l', D), ('r', D), ('b', W)):
            with side(W, D, n, j):
                LL = L + 2 * j
                posts(LL, 6.5, 11.6, (-3.4, 0.2) if L == W else (-1.6, 1.6), [(-LL / 2 + 0.4, -LL / 2 + 2.2)], t=0.45)
                win(-1.7 if L == W else 0, 2.0, 8.0, 10.4, 'd')
        e = D / 2 + j
        roof(-W / 2 - j, W / 2 + j, (-e, 11.6), (0, 20.6), (e, 11.6), WEGIEL, rows=4, segs=4, sag=1.0, ov=1.3, seed=seed, gable='deski2')
        # the crossing bay to the front, on two carved posts
        x0, x1, yb = 0.9, 6.7, -D / 2 - 3.4
        boxr('tynk_c', x0, x1, yb, -D / 2, 6.3, 12.4)
        for xx in (x0 + 0.4, x1 - 0.4):
            pole('rygle', (xx, yb + 0.5, -1.0), (xx, yb + 0.5, 6.4), 0.42, 6, 0.34)
        with place(((x0 + x1) / 2, yb, 0)):
            posts(x1 - x0, 6.3, 12.4, (), t=0.45)
            win(0, 2.8, 7.9, 11.0, 'd')
            mark_disc(mtx((0, -0.2, 14.6)), 1.25)
        with place(((x0 + x1) / 2, (yb + 1.0) / 2, 0), rz=math.pi / 2):
            hh = (1.0 - yb) / 2
            roof(-hh, hh, (-(x1 - x0) / 2, 12.4), (0, 19.6), ((x1 - x0) / 2, 12.4), WEGIEL, rows=3, segs=2, sag=0.4, ov=1.0, seed=seed + 1, gable='deski2', ends=(True, False))
        horns((x0 + x1) / 2, yb - 0.9, 19.7, 1.2)
        for sx in (-1, 1):
            with place((sx * (W / 2 + j + 0.9), 0, 0), rz=math.pi / 2 * sx):
                horns(0, 0, 20.7, 1.1)
        chimney(-4.2, 1.8, 13, 23.0, 1.8, 'k_v', lean=-0.5)
        LIGHTS.append(((3.0, -D / 2 - 5.0, 5.0), 200, VIOLET, 16))


def assembly_hall(x, y, facing, seed):
    """The long hall: low plank walls between leaning buttress posts, a ship of a roof with a deep sway, a deep porch,
    the doors standing open on violet light, the great Eye in the gable."""
    W, D = 11.0, 18.0
    with seat(x, y, facing), bent([(0, 0, 0, 1), (7, 0, 0, 1), (22, 0.7, 0, 1)]):
        boxr('k_dark', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -1.8, 0.8)
        boxr('deski2', -W / 2, W / 2, -D / 2, D / 2, 0.8, 6.0)
        for sx in (-1, 1):
            with side(W, D, 'r' if sx > 0 else 'l'):
                for k in range(5):
                    u = -D / 2 + 0.7 + k * (D - 1.4) / 4
                    beam('rygle', (u, -1.7, -1.2), (u, -0.1, 6.2), 0.55)
                    if k < 4:
                        win(u + (D - 1.4) / 8, 1.7, 2.6, 4.8, 't' if k % 2 else 'd')
        with place((0, 0, 0), rz=math.pi / 2):
            roof(-D / 2, D / 2, (-W / 2, 6.0), (0, 18.4), (W / 2, 6.0), FIOLET, rows=5, segs=5, sag=2.4, gov=1.6, ov=2.0, bell=0.45, seed=seed, gable='deski')
        with side(W, D, 'f'):
            quad('okno', [(-2.0, -0.05, 0.8), (2.0, -0.05, 0.8), (2.0, -0.05, 5.0), (0.9, -0.05, 6.0), (-0.9, -0.05, 6.0), (-2.0, -0.05, 5.0)], (0, -1, 0))
            for s_ in (-1, 1):
                upright('rygle', s_ * 2.3 - 0.3, s_ * 2.3 + 0.3, 0.5, 0, 6.2)
                M = mtx((s_ * 2.0, -0.2, 0), (0, 0, math.pi / 2 - s_ * 2.1 + (math.pi if s_ < 0 else 0)))
                boxM('drzwi', M, (0, 0, 0), (0.01, 0.01, 0.01))
                p0, p1 = Vector((s_ * 2.0, -0.2, 0)), Vector((s_ * 3.4, -1.7, 0))
                hull('drzwi', [p + Vector((0, dy, z)) for p in (p0, p1) for dy in (0, 0.22) for z in (0.8, 5.3)])
            fbox('rygle', -2.9, 2.9, -0.7, 0, 6.1, 6.9)
            fbox('k_light', -3.0, 3.0, -2.2, 0, -1.0, 0.45)
            great_eye(mtx((0, -0.35, 10.4)), 5.2)
        with side(W, D, 'b', 0.05):
            win(0, 2.0, 8.0, 11.0, 'd')
        # the porch posts under the gable's overhang
        for sx in (-1, 1):
            pole('rygle', (sx * 4.6, -D / 2 - 1.9, -1.2), (sx * 4.4, -D / 2 - 1.5, 9.2), 0.42, 6, 0.32)
        horns(0, -D / 2 - 1.5, 18.7, 1.7)
        horns(0, D / 2 + 1.5, 18.7, 1.7, 1)
        # a smoke hood
        box('okno', (0, 1.0, 16.6), (1.4, 1.6, 1.6))
        hull('strzecha2', [(sx * 1.5, 1.0 + sy * 1.5, 17.3) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 1.0 + sy * 1.7, 19.0) for sy in (-1, 1)])
        LIGHTS.append(((0, -D / 2 - 3.0, 4.0), 260, VIOLET, 18))
        FX.append(('smoke', (0, 1.0, 19.4)))


def eye_tower():
    """The Tower of the Eye on the barrow's crown: a stone foot sunk in the mound, a jettied timber storey with the great
    Eye, a watch room, a tall bent cap; a gabled wing stepping down the west slope, a round stair turret on the east."""
    x, y = MC.x, MC.y + 0.8
    g = ground(x, y)
    with place((x, y, 0)), bent([(0, 0, 0, 1), (g + 0.5, 0, 0, 1), (g + 8, 0.7, -0.2, 1.0), (g + 13.5, 1.2, -0.5, 1.0), (g + 27, -1.5, -1.3, 1)]):
        W, D = 9.6, 9.0
        z1 = g + 1.4
        hull('k_dark', [(sx * (W / 2 + e), sy * (D / 2 + e), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((0.9, g - 9), (0, z1))])
        with side(W, D, 'f'):
            ashlar(W, g - 4, z1, 61, 8, ('k_mid', 'k_light', 'k_v'), skip=(0, 0))
            with place((0, -0.42, 0)):               # (out of the foot's batter)
                win(0, 1.8, g - 2.6, g + 0.2, 'd')
            for sx in (-1, 1):                       # long cloths down the stone foot
                xx = sx * 3.0
                pts = [(xx - 0.95, z1), (xx + 0.95, z1), (xx + 0.95, g - 4.6), (xx, g - 5.6), (xx - 0.95, g - 4.6)]
                quad('sztandar', [(a, -0.55, b_) for a, b_ in pts], (0, -1, 0))
                sigil('moon' if sx < 0 else 'antler', mtx((xx, -0.6, g - 2.6)), 1.5, 'znak', 0.2, 0.0)
        # the timber storey with the Eye
        j, z2 = 1.1, g + 8.6
        boxr('rygle', -W / 2 - j - 0.3, W / 2 + j + 0.3, -D / 2 - j - 0.3, D / 2 + j + 0.3, z1, z1 + 0.6)
        boxr('deski2', -W / 2 - j, W / 2 + j, -D / 2 - j, D / 2 + j, z1 + 0.6, z2)
        for n in 'flrb':
            with side(W, D, n, j):
                L = W + 2 * j if n in 'fb' else D + 2 * j
                posts(L, z1 + 0.6, z2, (-4.0, 4.0) if n == 'f' else (-2.0, 2.0), () if n == 'f' else [(-L / 2 + 0.5, -2.4), (L / 2 - 0.5, 2.4)])
                if n == 'f':
                    great_eye(mtx((0, -0.7, (z1 + z2) / 2 + 0.1)), 7.0)
                else:
                    win(0, 2.2, z1 + 2.4, z1 + 5.4, 'd')
        LIGHTS.append(((0, -D / 2 - 5.0, (z1 + z2) / 2 - 1), 500, VIOLET, 26))
        # a skirt of shingles, the watch room
        w2, z3 = 7.6, g + 14.2
        rr = random.Random(5)
        for n in 'flrb':
            with side(W, D, n, 0):
                L = (W if n in 'fb' else D) / 2 + j + 1.0
                dist = (D if n in 'fb' else W) / 2
                yo, yi = -(j + 1.0), dist - w2 / 2
                for k in range(3):
                    a0, a1 = -1 + 2 * k / 3, -1 + 2 * (k + 1) / 3
                    quad(FIOLET[rr.randrange(3)], [(a0 * L, yo, z2 - 0.2), (a1 * L, yo, z2 - 0.2), (a1 * w2 / 2, yi, z2 + 2.6), (a0 * w2 / 2, yi, z2 + 2.6)], (0, -1, 1))
                quad('rygle', [(-L, yo, z2 - 0.2), (L, yo, z2 - 0.2), (L, yo, z2 - 0.7), (-L, yo, z2 - 0.7)], (0, -1, 0))
                quad('rygle', [(-L, yo, z2 - 0.7), (L, yo, z2 - 0.7), (L, 0, z2 - 0.3), (-L, 0, z2 - 0.3)], (0, 0, -1))
        boxr('tynk_c', -w2 / 2, w2 / 2, -w2 / 2, w2 / 2, z2, z3)
        for n in 'flrb':
            with side(w2, w2, n):
                posts(w2, z2 + 2.3, z3, (), t=0.5)
                for u in (-1.6, 1.6):
                    win(u, 1.7, z2 + 3.2, z3 - 0.7, 't')
        cone_roof((0, 0), 6.3, z3 - 0.9, 12.2, 8, FIOLET, rows=5, seed=9, tip=(2.4, -0.6), bell=0.55)
        tip = Vector((2.4, -0.6, z3 + 11.2))
        beam('rygle', tip, tip + Vector((1.5, 0, 0.9)), 0.4)
        beam('rygle', tip + Vector((1.5, 0, 0.9)), tip + Vector((2.0, 0, 2.2)), 0.28)
        charm(tuple(tip + Vector((1.3, 0, 0.8))), 2.6, 3800, 3, 1)
        for sx in (-1, 1):                           # curling horns off the timber storey's front corners
            with place((sx * (W / 2 + j + 0.2), -D / 2 - j, 0), rz=math.pi / 2 * sx * 0.6):
                horns(0, 0, z2 - 1.6, 1.8)
    # the west wing: a hall stepping down the slope
    with place((x - 9.6, y + 0.4, 0)), bent([(0, 0, 0, 1), (g - 4, 0, 0, 1), (g + 6, 0.5, -0.2, 1)]):
        W, D = 10.4, 7.4
        boxr('k_dark', -W / 2 - 0.3, W / 2, -D / 2 - 0.3, D / 2 + 0.3, 0.5, g - 6.6)
        boxr('deski2', -W / 2, W / 2, -D / 2, D / 2, g - 6.6, g - 1.6)
        with side(W, D, 'f'):
            posts(W, g - 6.6, g - 1.6, (-1.8, 1.6), [(-4.9, -2.2)], t=0.45)
            win(-3.4, 1.7, g - 5.0, g - 2.6, 'd')
            win(0, 1.7, g - 5.0, g - 2.6, 'd')
        with side(W, D, 'l'):
            posts(D, g - 6.6, g - 1.6, (-1.5, 1.5), t=0.45)
            win(0, 2.0, g - 5.0, g - 2.6, 't')
        roof(-W / 2, W / 2 + 1, (-D / 2, g - 1.6), (0, g + 5.6), (D / 2, g - 1.6), WEGIEL, rows=4, segs=3, sag=0.9, ov=1.2, seed=33, gable='deski', ends=(True, False))
        with side(W, D, 'l', 0.05):
            mark_disc(mtx((0, -0.2, g + 1.0)), 1.2, 'moon', 8)
        with place((-W / 2 - 1.0, 0, 0), rz=-math.pi / 2):
            horns(0, 0, g + 5.8, 1.2)
        chimney(-1.5, 1.8, g + 1, g + 8.5, 1.6, 'k_v', lean=-0.5)
    # the east turret
    r, n = 3.3, 8
    with place((x + 8.9, y - 0.6, 0)), bent([(0, 0, 0, 1.1), (g - 5, 0, 0, 1), (g + 4, -0.3, 0, 1), (g + 13, 0.4, -0.3, 1)]):
        for za, zb, m, ex in ((0.5, g - 3.5, 'k_mid', 0.15), (g - 3.5, g + 3.6, 'tynk_c2', 0.0)):
            for i in range(n):
                b0, b1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                quad(m, [((r + ex) * math.cos(q), (r + ex) * math.sin(q), z) for q, z in ((b0, za), (b1, za), (b1, zb), (b0, zb))],
                     (math.cos((b0 + b1) / 2), math.sin((b0 + b1) / 2), 0))
        rf = r * math.cos(math.pi / n)
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            with place((rf * math.cos(a), rf * math.sin(a), 0), rz=a + math.pi / 2):
                upright('rygle', -1.38, -1.05, 0.2, g - 3.5, g + 3.6)
                if k in (5, 7, 1):
                    win(0.1, 1.2, g - 1.6 + 0.8 * (k % 3), g + 0.8 + 0.8 * (k % 3), 'd')
        cone_roof((0, 0), r + 1.3, g + 3.0, 10.0, n, WEGIEL, rows=4, seed=34, tip=(0.9, -0.3), bell=0.5)


# ---------------------------------------------------------------- the candle-lit way of rune stones, the ritual mark
GLYPHS = [   # little marks of the path (invented: strokes that never cross)
    [[(-0.3, 0.2), (0.0, 0.45), (-0.3, 0.7)], [(0.1, 0.2), (0.4, 0.45), (0.1, 0.7)]],
    'antler',
    [[(-0.4, 0.3), (-0.15, 0.62), (0.1, 0.32), (0.38, 0.62)], [(-0.4, 0.85), (-0.3, 0.85)], [(0.3, 0.12), (0.4, 0.12)]],
    [_spiral(0, 0.5, 0.05, 0.36, 1.2, 8)],
]


def rune_path():
    """Broad worn slabs from the gate to the altar's ring, every other one cut with a glowing mark; candles on stones
    beside them. Flush with the ground: nothing to stumble on in the yard."""
    rr = random.Random(404)
    k = 0
    y = -57.0
    while y < C.y - 11.4:
        x = path_x(y)
        yaw = math.atan2(path_x(y + 1) - path_x(y - 1), 2.0)
        w, d = rr.uniform(1.75, 2.15), rr.uniform(1.15, 1.45)
        n = 7
        P = []
        for i in range(n):
            a = 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / n
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            u, v = w * q * math.cos(a) * 0.94, d * q * math.sin(a) * 0.94
            P.append((x + u * math.cos(yaw) + v * math.sin(yaw), y - u * math.sin(yaw) + v * math.cos(yaw)))
        zt = max(ground(px, py) for px, py in P) + 0.16
        m = ('k_mid', 'k_v', 'k_light', 'k_mid', 'k_dark')[k % 5]
        quad(m, [(px, py, zt) for px, py in P], (0, 0, 1))
        for i in range(n):
            (xa, ya), (xb, yb) = P[i], P[(i + 1) % n]
            quad('k_dark', [(xa, ya, zt), (xb, yb, zt), (xb, yb, zt - 0.8), (xa, ya, zt - 0.8)], ((xa + xb) / 2 - x, (ya + yb) / 2 - y, 0))
        if k % 2 == 0:
            Mr = mtx((x, y - 0.95, zt + 0.03), (-math.pi / 2, 0, -yaw))
            glyph = GLYPHS[(k // 2) % 4]
            if isinstance(glyph, str):
                sigil(glyph, Mr, 1.9, 'runa', 0.24, 0.0)
                glyph = []
            for line in glyph:
                pts = [Mr @ Vector((a * 1.9, 0, b_ * 1.9)) for a, b_ in line]
                for p0, p1 in zip(pts, pts[1:]):
                    ribbon('runa', p0, p1, 0.24, (0, 0, 1))
        else:
            for sx in ((-1, 1) if k % 4 == 1 else (1 if k % 8 == 3 else -1,)):
                cx, cy = x + sx * 3.1, y + rr.uniform(-0.4, 0.4)
                rock('k_dark', (cx, cy, ground(cx, cy) + 0.05), (0.8, 0.7, 0.4), 420 + k * 3 + sx, 7, 0.2)
                for q in range(3):
                    a = 2.1 * q + rr.random()
                    candle(cx + 0.38 * math.cos(a), cy + 0.38 * math.sin(a), rr.uniform(0.75, 1.5), 0.19)
                if k % 4 == 1 and sx > 0:
                    LIGHTS.append(((x, y, zt + 2.4), 90, (0.8, 0.62, 1.0), 12))
        y += d * 2 + 0.55
        k += 1


def ritual_mark():
    """The mark burnt into the Elite's ground: a double ring, the Eye in it, five low stones on the ring with candles."""
    cx, cy = ELITE
    z = ground(cx, cy) + 0.17

    def ring(r, w, m, n, gap=()):
        for i in range(n):
            if i in gap:
                continue
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            quad(m, [(cx + q * math.cos(a), cy + q * math.sin(a), z) for q, a in ((r, a0), (r + w, a0), (r + w, a1), (r, a1))], (0, 0, 1))
    # a scorched floor under the lines
    quad('popiol', [(cx + 9.4 * math.cos(2 * math.pi * i / 20), cy + 9.4 * math.sin(2 * math.pi * i / 20), z - 0.05) for i in range(20)], (0, 0, 1))
    ring(8.3, 0.5, 'ogien_f', 30)
    ring(6.7, 0.28, 'runa', 25, (3, 4, 12, 13, 21, 22))
    a = math.radians(-130)                      # read from the yard's side
    M = mtx((cx, cy, z + 0.03), (-math.pi / 2, 0, a + math.pi / 2)) @ Matrix.Translation((0, 0, -4.6))
    sigil('eye', M, 9.0, 'runa', 0.42, 0.0)
    for k in range(5):
        b_ = a + math.pi / 5 + 2 * math.pi * k / 5
        px, py = cx + 9.7 * math.cos(b_), cy + 9.7 * math.sin(b_)
        rock('k_v', (px, py, ground(px, py) + 0.1), (1.0, 0.8, 0.6), 640 + k, 8, 0.2)
        for q in range(3):
            c_ = 2.1 * q + k
            candle(px + 0.45 * math.cos(c_), py + 0.45 * math.sin(c_), 0.9 + 0.4 * (q % 2), 0.2)
    LIGHTS.append(((cx, cy, z + 2.5), 260, VIOLET, 20))



# ---------------------------------------------------------------- banners (one-armed poles: the cloth hangs beside the pole)
def banner(x, y, facing, h=9.0, seed=0, side=1):
    rr = random.Random(seed)
    gz = ground(x, y)
    M = mtx((x, y, gz), (0, 0, facing + math.pi / 2))
    pole('belki', M @ Vector((0, 0, -0.6)), M @ Vector((0, 0, h)), 0.2, 6, 0.16)
    # the arm goes out to one side only and ends in a hook; the pole's top ends in a carved knob
    arm_x = side * 2.9
    beam('belki', M @ Vector((0, 0, h - 0.5)), M @ Vector((arm_x, 0, h - 0.5)), 0.2)
    beam('belki', M @ Vector((arm_x, 0, h - 0.5)), M @ Vector((arm_x + side * 0.35, 0, h - 0.05)), 0.16)
    rock('belki', tuple(M @ Vector((0, 0, h + 0.15))), (0.3, 0.3, 0.35), seed + 9, 7)
    for f in (0.3, 0.7):
        charm_lite(tuple(M @ Vector((arm_x * f, 0.12, h - 0.6))), 1.0 + f, seed * 5 + int(f * 10))
    # cloth: vertical strips swaying slightly, a ragged forked tail
    x0, x1 = (0.25, arm_x - side * 0.15) if side > 0 else (arm_x - side * 0.15, -0.25)
    z1, z0 = h - 0.65, h - 6.4
    n = 4
    cols = []
    for i in range(n + 1):
        u = i / n
        xx = x0 + (x1 - x0) * u
        yy = 0.18 * math.sin(u * math.pi * 1.6 + seed)
        zb = z0 + (0.7 if i in (1, 3) else (0 if i == 2 else 0.35)) + rr.uniform(-0.1, 0.1)
        cols.append((xx, yy, zb))
    b = bmesh.new()
    rows = []
    for xx, yy, zb in cols:
        rows.append([b.verts.new(M @ Vector((xx, yy + 0.1 * math.sin(k * 1.4), z1 + (zb - z1) * k / 3))) for k in range(4)])
    for i in range(n):
        for k in range(3):
            b.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
    merge(b, 'sztandar')
    # a darker band at the top, the Eye painted big and the Hood Moon under it, on both faces
    cx = (x0 + x1) / 2
    for face in (-1, 1):
        Mf = M @ Matrix.Translation((cx, face * 0.24, z1 - 3.35))
        if face > 0:
            Mf = Mf @ Matrix.Rotation(math.pi, 4, 'Z')
        sigil('eye', Mf, 2.3, 'znak', 0.22, 0.0, pupil=0.13)
        if face < 0:
            sigil('moon', M @ Matrix.Translation((cx, face * 0.3, z0 + 0.95)), 1.4, 'znak', 0.16, 0.0)
        beam('sztandar2', M @ Vector((x0, face * 0.2, z1 - 0.2)), M @ Vector((x1, face * 0.2, z1 - 0.2)), 0.06, 0.5)


# ---------------------------------------------------------------- the burial mound
def kurhan():
    rr = random.Random(77)
    # kerb stones round the foot, broken at the entrance cut
    n = 30
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = MC.x + MRX * 0.97 * math.cos(a), MC.y + MRY * 0.97 * math.sin(a)
        if abs(x) < NW2 + 1.2 and y < MC.y:
            continue
        if rr.random() < 0.15:
            continue
        rock(rr.choice(('k_mid', 'k_dark', 'k_light')), (x, y, ground0(x, y) + 0.1),
             (rr.uniform(0.9, 1.5), rr.uniform(0.7, 1.1), rr.uniform(0.6, 1.0)), 3000 + k, 9, 0.3,
             (0, 0, a + math.pi / 2 + rr.uniform(-0.2, 0.2)))
    # stacked dry-stone walls lining the cut passage, following the mound's slope
    for sx in (-1, 1):
        y = P0 + 0.2
        while y < PY:
            hgt = mound(sx * NW2, y) + floor_drop(sx * NW, y)
            zf = ground(sx * NW, y)
            ztop = ground(sx * NW2, y) + 0.2
            z = zf - 0.2
            course = 0
            while z < ztop - 0.15:
                ch = rr.uniform(0.6, 0.9)
                ln = rr.uniform(1.3, 2.0)
                xx = sx * (NW + 0.85 + rr.uniform(-0.1, 0.1))
                rock(rr.choice(('k_mid', 'k_dark', 'k_light', 'k_mid')), (xx, y + ln / 2 + (0.5 if course % 2 else 0), z + ch / 2),
                     (1.0, ln / 2 + 0.05, ch / 2 + 0.05), 3100 + int(y * 10) + course * 7 + sx, 8, 0.0, (0, 0, rr.uniform(-0.08, 0.08)))
                z += ch * 0.95
                course += 1
            del hgt
            y += 1.75
        # a flat capstone row along the wall's top
        for k in range(4):
            y0 = P0 + 1.0 + k * 2.3
            rock('k_light', (sx * (NW + 1.0), y0, ground(sx * NW2, y0) + 0.25), (1.2, 1.3, 0.35), 3300 + k + sx * 9, 8, 0.2)
    # the portal: two jambs, a heavy lintel, a darker threshold slab; the dark way in between them
    zf = ground(0, PY - 0.3)
    hj = 4.4
    for sx in (-1, 1):
        hull('k_dark', [(sx * 2.25 + dx, PY - 0.2 + dy, zf - 0.4 + dz) for dx in (-0.75, 0.75) for dy in (-0.6, 0.6)
                        for dz in (0, hj + 0.4)] + [(sx * 2.25, PY - 0.75, zf + hj * 0.6)])
    lz = zf + hj
    hull('k_mid', [(sx * 3.9 + rr.uniform(-0.15, 0.15), PY - 0.25 + dy, lz + dz) for sx in (-1, -0.85, 0.85, 1)
                   for dy in (-0.85, 0.75) for dz in (0, 1.4 if abs(sx) < 1 else 1.2)])
    boxM('mrok', mtx((0, PY - 0.25, zf + hj / 2 - 0.1)), (0, 0, 0), (3.0, 0.2, hj + 0.2))
    boxM('wnetrze', mtx((0, PY - 0.13, zf + 0.6)), (0, 0, 0), (2.4, 0.06, 0.9))   # a faint violet glow low in the dark
    LIGHTS.append(((0, PY - 1.2, zf + 1.2), 90, VIOLET, 12))
    # the Eye carved on the lintel's face, the Antler on the jambs
    sigil('eye', mtx((0, PY - 1.12, lz + 0.12)), 1.25, 'runa', 0.15, 0.0)
    for sx in (-1, 1):
        sigil('antler', mtx((sx * 2.25, PY - 0.82, zf + 1.5)), 1.1, 'runa', 0.14, 0.0)
    rock('k_light', (0, PY - 1.6, zf - 0.15), (2.6, 1.0, 0.3), 3400, 8, 0.2, (0, 0, 0))
    # steps down into the cut: three worn stones
    for k, yy in enumerate((P0 + 0.6, P0 + 3.0, P0 + 5.6)):
        rock('k_mid', (0.2 * math.sin(k), yy, ground(0, yy) - 0.1), (2.3, 0.75, 0.3), 3500 + k, 8, 0.25, (0, 0, 0.05 * k))
    # candles on the passage floor and skulls in niches
    for k, (xx, yy) in enumerate(((-2.4, 4.0), (2.5, 5.8), (-2.5, 8.4), (2.4, 10.4), (-1.9, 10.6))):
        candles(xx, yy + OY, 2 + k % 2, 3600 + k)
    skull((-3.65, 6.8 + OY, ground(-NW, 6.8 + OY) + 1.7), 0.0, 0.45, False)
    skull((3.65, 9.0 + OY, ground(NW, 9.0 + OY) + 2.1), math.pi, 0.45, False)
    # a few small stones and old bones scattered on the slopes
    for k in range(6):
        a = rr.uniform(0.2, math.pi - 0.2) if k % 2 else rr.uniform(math.pi + 0.3, 2 * math.pi - 0.3)
        d = rr.uniform(0.35, 0.85)
        x, y = MC.x + MRX * d * math.cos(a), MC.y + MRY * d * math.sin(a)
        if abs(x) < NW2 + 0.5 and y < PY + 1:
            continue
        rock('k_dark', (x, y, ground(x, y)), (0.6, 0.5, 0.35), 3900 + k, 7, 0.2)


# ---------------------------------------------------------------- gate, banners, extras
def gate():
    # two tall gate stones on the path, their Eye looking at whoever comes up it
    top = []
    for sx in (-1, 1):
        x, y = path_x(GATE_Y) + sx * 4.4, GATE_Y
        M, hh = standing_stone((x, y), -math.pi / 2 + sx * 0.05, 2.7, 1.7, 9.5, 'k_mid' if sx < 0 else 'k_v',
                               ['eye', 'moon'], 4000 + sx, -0.03, 2.0, both=True)
        top.append(M @ Vector((-sx * 0.6, 0, hh - 0.9)))
        candles(x + sx * 1.0, y - 1.4, 3, 4010 + sx)
    LIGHTS.append(((path_x(GATE_Y), GATE_Y - 2.0, ground(0, GATE_Y - 2.0) + 5.0), 50, GREEN, 10))
    # a sagging cord strung between them with bones and feathers hanging from it
    a, b2 = top
    n = 8
    pts = []
    for i in range(n + 1):
        u = i / n
        p = a.lerp(b2, u)
        p.z -= 1.4 * math.sin(math.pi * u)
        pts.append(p)
    for p0, p1 in zip(pts, pts[1:]):
        beam('sznur', p0, p1, 0.08)
    for i in range(1, n):
        if i in (2, 4, 6):
            charm(tuple(pts[i]), 0.6 + 0.5 * (i % 3), 4100 + i, 1, 1)
        else:
            charm_lite(tuple(pts[i]), 0.6 + 0.5 * (i % 3), 4100 + i)


def dead_tree(x, y, seed):
    """A bare dead tree by a hut, hung with charms."""
    rr = random.Random(seed)
    gz = ground(x, y)
    base = Vector((x, y, gz - 0.5))
    top = base + Vector((0.8, -0.4, 11.0))
    pole('belki', base, top, 0.75, 6, 0.2)
    for k, (f, a, L) in enumerate(((0.45, 0.5, 4.2), (0.6, 2.4, 3.6), (0.75, 4.0, 3.0), (0.86, 1.4, 2.2))):
        p = base.lerp(top, f)
        q = p + Vector((math.cos(a) * L, math.sin(a) * L, L * 0.55))
        pole('belki', p, q, 0.28 - 0.04 * k, 5, 0.07)
        charm_lite(tuple(p.lerp(q, 0.7)), 1.3 + 0.4 * (k % 2), seed * 9 + k)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        pole('belki', base + Vector((0, 0, 0.6)), base + Vector((math.cos(a) * 2.0, math.sin(a) * 2.0, 0.2)), 0.35, 5, 0.15)


def outcrops():
    """Old grey rock breaking through the upland by the boundary (the ground climbs there)."""
    for k, (x, y, s_) in enumerate(((-46, -38, 2.6), (47, -37, 2.4), (60, 24, 2.8), (-61, 24, 3.0),
                                   (-62, -14, 2.0), (63, -12, 1.8), (-34, -44, 1.5))):
        rock(('k_dark', 'k_mid')[k % 2], (x, y, ground(x, y) - 0.4), (s_ * 1.4, s_, s_ * 0.7), 5000 + k, 10, 0.3)
        rock('mech', (x + 0.3, y + 0.2, ground(x, y) - 0.4 + s_ * (0.38 if k == 3 else 0.5)), (s_ * 0.9, s_ * 0.7, s_ * 0.2), 5100 + k, 8, 0.3)
    # logs to sit on round the circle and by the fire pits
    for k, (x, y, a) in enumerate(((-15.0, 11.0, 1.2), (15.5, 10.0, -1.1), (-13.5, -1.0, 0.6), (13.0, -2.0, -0.7),
                                   (-43.5, -11.0, 1.4), (-36.6, -17.0, 1.3), (43.6, -12.0, -1.4), (36.4, -18.0, -1.2))):
        g = ground(x, y)
        d = Vector((math.cos(a), math.sin(a), 0)) * 2.2
        pole('belki', Vector((x, y, g + 0.35)) - d, Vector((x, y, g + 0.35)) + d, 0.45, 6)


def _ell_pts(a0, a1, step, rx=PRX, ry=PRY):
    """Points every `step` studs along the boundary ellipse from angle a0 to a1."""
    out = []
    a = a0
    while a < a1:
        out.append((a, rx * math.cos(a), ry * math.sin(a)))
        a += step / math.hypot(rx * math.sin(a), ry * math.cos(a))
    return out


def palisade():
    """Pointed stakes on the front and the sides, rails on the inside, open at the gate and at two side exits."""
    rr = random.Random(88)

    def gap(x, y):
        return abs(x - path_x(y)) < 7.2 and y < 0 or (abs(x) > 48 and abs(y - 3.5) < 4.6)

    for a0, a1 in ((-math.pi / 2 - 1.95, -math.pi / 2), (-math.pi / 2, 0.36)):
        run = []
        for a, x, y in _ell_pts(a0, a1, 1.25):
            if gap(x, y):
                if run:
                    rails(run)
                run = []
                continue
            g = ground(x, y)
            h = rr.uniform(4.4, 6.0)
            out = Vector((math.cos(a) / PRX, math.sin(a) / PRY, 0)).normalized()
            lean = out * rr.uniform(0.0, 0.35)
            r_ = rr.uniform(0.58, 0.7)
            rot = rr.uniform(0, 1.5)
            mat = 'belki' if rr.random() < 0.7 else 'deski2'
            ring0, ring1 = [], []
            for k in range(4):
                an = rot + 2 * math.pi * k / 4
                ring0.append(Vector((x + r_ * math.cos(an), y + r_ * math.sin(an), g - 0.8)))
                ring1.append(Vector((x + lean.x + r_ * 0.9 * math.cos(an), y + lean.y + r_ * 0.9 * math.sin(an), g + h - 1.0)))
            tipv = Vector((x + lean.x * 1.1, y + lean.y * 1.1, g + h))
            for k in range(4):
                k2 = (k + 1) % 4
                mid = (ring0[k] + ring1[k2]) / 2
                oo = mid - Vector((x, y, mid.z))
                quad(mat, [ring0[k], ring0[k2], ring1[k2], ring1[k]], oo)
                tri(mat, [ring1[k], ring1[k2], tipv], oo + Vector((0, 0, 0.6)))
            run.append((x - out.x * 0.55, y - out.y * 0.55, g))
        if run:
            rails(run)
    # taller gate posts with skulls, at the ends of the palisade by the gate
    for sx in (-1, 1):
        x = path_x(GATE_Y) + sx * 7.6
        y = -PRY * math.sqrt(max(0.0, 1 - (x / PRX) ** 2))
        g = ground(x, y)
        pole('belki', (x, y, g - 0.8), (x, y, g + 7.6), 0.55, 6, 0.42)
        skull((x, y - 0.3, g + 7.5), -math.pi / 2, 0.8, True)
        charm_lite((x + sx * 0.5, y - 0.4, g + 6.6), 2.0, 8800 + sx)


def rails(run):
    for i in range(0, len(run) - 1, 6):
        j = min(i + 6, len(run) - 1)
        if j <= i:
            continue
        a, b_ = Vector(run[i]), Vector(run[j])
        for zz in (2.4,):
            beam('belki', (a.x, a.y, a.z + zz), (b_.x, b_.y, b_.z + zz), 0.32)


def boundary_stones():
    """Behind the mound the palisade gives way to a row of old standing stones; every third bears the Eye."""
    rr = random.Random(77)
    k = 0
    for a, x, y in _ell_pts(0.44, math.pi - 0.44, 11.5, PRX - 1.0, PRY - 1.0):
        x += rr.uniform(-0.8, 0.8)
        y += rr.uniform(-0.8, 0.8)
        facing = math.atan2(-y, -x) + rr.uniform(-0.2, 0.2)
        h = rr.uniform(4.0, 6.8)
        marks = ['eye'] if k % 3 == 1 else []
        standing_stone((x, y), facing, rr.uniform(2.0, 2.8), rr.uniform(1.2, 1.6), h, ('k_mid', 'k_dark', 'k_v')[k % 3],
                       marks, 7100 + k, rr.uniform(-0.12, 0.12), 1.6, False, False)
        # a low stone or two between the tall ones
        a2 = a + 4.7 / math.hypot(PRX * math.sin(a), PRY * math.cos(a))
        if a2 < math.pi - 0.44 and k % 2:
            rock('k_dark', ((PRX - 1) * math.cos(a2), (PRY - 1) * math.sin(a2), ground((PRX - 1) * math.cos(a2), (PRY - 1) * math.sin(a2)) + 0.2),
                 (1.1, 0.8, 0.7), 7200 + k, 8, 0.3)
        k += 1


def drying_rack(x, y, ang, seed):
    """Two leaning A-frames and a pole between them, hung with herb bundles, a stretched pelt and a charm."""
    rr = random.Random(seed)
    M = mtx((x, y, ground(x, y)), (0, 0, ang))
    L, hh = 2.4, 3.3
    for sx in (-1, 1):
        apex = M @ Vector((sx * L, 0, hh))
        for sy in (-1, 1):
            q = M @ Vector((sx * L, sy * 1.0, 0))
            pole('belki', (q.x, q.y, ground(q.x, q.y) - 0.3), apex, 0.13, 5, 0.1)
    pole('belki', M @ Vector((-L - 0.4, 0, hh - 0.05)), M @ Vector((L + 0.4, 0, hh - 0.05)), 0.12, 5)
    for k in range(5):
        u = -L + 0.6 + k * (2 * L - 1.2) / 4
        top = M @ Vector((u, 0, hh - 0.15))
        if k == 2:
            # a pelt hung over the pole
            boxM('skora', M, (u, 0, hh - 0.95), (1.4, 0.08, 1.7))
            boxM('skora', M, (u, 0.12, hh - 0.25), (1.3, 0.2, 0.3))
        elif k == 4 and seed % 2:
            charm_lite(tuple(top), 1.4, seed * 3)
        else:
            beam('sznur', top, top - Vector((0, 0, 0.4)), 0.05)
            cyl('lodyga' if k % 2 else 'strzecha2', tuple(top - Vector((0, 0, 1.55))), 0.06, 1.2, 5, rr.uniform(0.3, 0.42))


def firepit(x, y, seed):
    rr = random.Random(seed)
    g = ground(x, y)
    for k in range(7):
        a = 2 * math.pi * k / 7
        rock('k_dark', (x + 1.3 * math.cos(a), y + 1.3 * math.sin(a), g + 0.05), (0.5, 0.42, 0.35), seed + k, 7, 0.2)
    cyl('zar', (x, y, g - 0.05), 1.05, 0.2, 7)
    for k in range(3):
        a = k * 2.1 + rr.uniform(-0.2, 0.2)
        pole('belki', (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), g + 0.1), (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), g + 0.9), 0.14, 5)
    for k, (dx, dy, h, r, m) in enumerate(((0, 0, 1.8, 0.5, 'ogien_f'), (0.3, 0.2, 1.1, 0.3, 'ogien_z'), (-0.3, -0.1, 1.2, 0.32, 'ogien_f'))):
        cyl(m, (x + dx, y + dy, g + 0.2), r, h, 5, 0.0, (0, 0, k))
    LIGHTS.append(((x, y, g + 2.2), 160, VIOLET, 16))


def plant(x, y, kind, seed):
    rr = random.Random(seed)
    g = ground(x, y) + 0.45
    if kind == 0:
        # pod stalks: thin stems, a glowing pod on each, two broad leaves at the foot
        for k in range(rr.choice((2, 3))):
            a = rr.uniform(0, 6.28)
            h = rr.uniform(1.6, 2.8)
            top = Vector((x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), g + h))
            pole('lodyga', (x, y, g - 0.2), top, 0.08, 4, 0.05)
            rock('pak' if (seed + k) % 3 else 'pak2', top + Vector((0, 0, 0.18)), (0.28, 0.28, 0.36), seed * 7 + k, 7)
        for k in range(2):
            a = rr.uniform(0, 6.28)
            d = Vector((math.cos(a), math.sin(a), 0))
            s_ = Vector((-d.y, d.x, 0))
            c0 = Vector((x, y, g))
            hull('lisc2', [c0 - s_ * 0.1, c0 + s_ * 0.1, c0 + d * 0.7 + s_ * 0.38 + Vector((0, 0, 0.35)),
                           c0 + d * 0.7 - s_ * 0.38 + Vector((0, 0, 0.35)), c0 + d * 1.3 + Vector((0, 0, 0.15)),
                           c0 + d * 0.6 + Vector((0, 0, 0.42))])
    elif kind == 1:
        # a violet head of curled leaves with a pale pod in its heart
        rock('lisc', (x, y, g + 0.1), (0.85, 0.85, 0.5), seed, 9, 0.3)
        rock('pak2', (x, y, g + 0.55), (0.25, 0.25, 0.22), seed + 1, 6)
    else:
        # a tall fiddlehead curling into a spiral at the top
        h = rr.uniform(2.4, 3.2)
        pole('lodyga', (x, y, g - 0.2), (x, y, g + h), 0.11, 4, 0.08)
        a0 = rr.uniform(0, 6.28)
        prev = Vector((x, y, g + h))
        for i in range(1, 6):
            an = a0 + i * 1.15
            p = Vector((x + 0.5 * (1 - i / 6) * math.cos(an), y + 0.5 * (1 - i / 6) * math.sin(an), g + h + 0.3 + 0.35 * math.sin(i * 0.9)))
            beam('lisc', prev, p, 0.12)
            prev = p
        rock('pak', prev, (0.14, 0.14, 0.14), seed + 3, 6)


def garden():
    """A wattle-fenced plot of strange glowing plants in three raised beds, open toward the path."""
    gx, gy = GARDEN
    ang = 0.08
    M = mtx((gx, gy, 0), (0, 0, ang))
    hw, hd = 5.6, 4.2
    rr = random.Random(55)
    # fence posts along the four sides, rails between, a gap on the east side facing the path
    corners = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    for i in range(4):
        a, b_ = Vector(corners[i]), Vector(corners[(i + 1) % 4])
        n = max(2, int((b_ - a).length / 2.8))
        posts = []
        for k in range(n + 1):
            u = k / n
            if i == 1 and 0.3 < u < 0.7:
                posts.append(None)
                continue
            q = M @ Vector((*(a.lerp(b_, u)), 0))
            g = ground(q.x, q.y)
            pole('belki', (q.x, q.y, g - 0.4), (q.x, q.y, g + rr.uniform(1.5, 1.9)), 0.12, 4, 0.1)
            posts.append((q.x, q.y, g))
        for p0, p1 in zip(posts, posts[1:]):
            if p0 is None or p1 is None:
                continue
            for zz in (0.95,):
                beam('deski2', (p0[0], p0[1], p0[2] + zz), (p1[0], p1[1], p1[2] + zz), 0.1, 0.16)
    # raised beds and their plants
    for j, by in enumerate((-2.6, 0.0, 2.6)):
        c = M @ Vector((-0.6, by, 0))
        g = ground(c.x, c.y)
        hull('ziemia2', [M @ Vector((sx * 4.0, by + sy * 0.9, 0)) + Vector((0, 0, g + (0.45 if abs(sy) < 1 else -0.2)))
                         for sx in (-1, 1) for sy in (-1, -0.6, 0.6, 1)])
        for k in range(3):
            q = M @ Vector((-3.4 + k * 2.9 + rr.uniform(-0.3, 0.3), by + rr.uniform(-0.2, 0.2), 0))
            plant(q.x, q.y, (0, 1, 0, 2, 1, 0, 0, 1, 2, 0, 1, 0)[j * 4 + k], 5600 + j * 10 + k)
    LIGHTS.append(((gx, gy, ground(gx, gy) + 3.5), 60, (0.75, 1.0, 0.5), 12))


def build_model():
    ground_mesh()
    kurhan()
    circle()
    for k in range(4):
        a = -math.pi / 2 + math.radians((50, 130, -50, -130)[k])
        brazier(C.x + 13.0 * math.cos(a), C.y + 13.0 * math.sin(a), 6000 + k)
    for kind, x, y, f, sd, o_ in HOUSES:
        if kind == 'tall':
            tall_house(x, y, f, o_[0], o_[1], sd, o_[2])
        elif kind == 'round':
            round_hut(x, y, f, o_[0], sd, o_[1])
        elif kind == 'turf':
            turf_house(x, y, f, sd, o_[0])
        elif kind == 'shed':
            candle_shed(x, y, f, sd)
        elif kind == 'stilt':
            stilt_house(x, y, f, sd)
        else:
            hood_house(x, y, f, o_[0], sd, o_[1])
    elder_house(*LEADER)
    ML = mtx((LEADER[0], LEADER[1], 0), (0, 0, D2R(LEADER[2]) + math.pi / 2))
    q = ML @ Vector((-2.5, -13.0, 0))
    brazier(q.x, q.y, 6100)
    assembly_hall(*HALL)
    eye_tower()
    rune_path()
    ritual_mark()
    # braziers framing the yard, at its rim
    for sx in (-1, 1):
        brazier(sx * 18.2, -27.0, 6300 + sx)
    banner(path_x(-45) - 9.0, -46.5, -math.pi / 2 + 0.15, 9.5, 11, 1)
    banner(path_x(-45) + 9.0, -46.5, -math.pi / 2 - 0.15, 9.5, 12, -1)
    gate()
    palisade()
    boundary_stones()
    garden()
    for k, (x, y, a) in enumerate(RACKS):
        drying_rack(x, y, a, 7300 + k)
    for k, (x, y) in enumerate(FIREPITS):
        firepit(x, y, 7400 + k * 10)
    dead_tree(-23.0, 42.0, 71)
    dead_tree(22.0, 41.0, 72)
    outcrops()


def _face(x, y):
    """Huts look toward the circle (the angle the door faces), with a slight twist."""
    return math.atan2(C.y - y, C.x - x) + 0.12 * (1 if x > 0 else -1)


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for mname, b in sorted(store.get('kult', {}).items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, pal[mname]))
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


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
    stops = [(0.0, '#B07E70'), (0.05, '#8A7E9C'), (0.16, '#46527E'), (0.4, '#263058'), (1.0, '#121830')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def pine(x, y, z, s, k):
    cyl('c_trunk', (x, y, z - 0.5), 0.6 * s, 3.0 * s, 5)
    for rad, zz in ((3.6, 2.0), (2.9, 4.8), (2.1, 7.4), (1.3, 9.8)):
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * s), rad * s, 3.9 * s, 6, 0.0, (0, 0, k * 0.7))


def ctx_h(x, y):
    """The forest floor round the model: the model's own ground under it, slopes climbing away from the clearing."""
    r = math.hypot(x / 71.0, y / 61.0)
    z = ground0(x, y) - 0.45
    if r > 1.0:
        z += (r - 1) * 16 * (0.7 + 0.3 * math.sin(math.atan2(y, x) * 3))
    if y > 62:
        z += (y - 62) * 0.25
    return z


def seg_dist(p, a, b):
    p, a, b = Vector((p[0], p[1])), Vector((a[0], a[1])), Vector((b[0], b[1]))
    d = b - a
    t = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
    return (p - (a + d * t)).length


def figure(fx, fy, mat='c_man', hood=False):
    with place((fx, fy, ground(fx, fy)), rz=0.3), scaled(1 / 1.58):
        figure_(0, 0, 0, mat, hood)


def figure_(fx, fy, fz, mat, hood):
    box(mat, (fx - 0.3, fy, fz + 1.1), (0.5, 0.6, 2.2))
    box(mat, (fx + 0.3, fy, fz + 1.1), (0.5, 0.6, 2.2))
    box(mat, (fx, fy, fz + 3.1), (1.3, 0.76, 1.8))
    box(mat, (fx - 0.84, fy, fz + 2.95), (0.32, 0.6, 1.9))
    box(mat, (fx + 0.84, fy, fz + 2.95), (0.32, 0.6, 1.9))
    box(mat, (fx, fy, fz + 4.5), (0.8, 0.8, 1.0))
    if hood:
        # a hooded robe (a cultist stand-in): a cone over the body
        cyl(mat, (fx, fy, fz), 1.0, 4.6, 6, 0.25)
        cyl(mat, (fx, fy, fz + 4.0), 0.6, 1.4, 6, 0.0)


def context_scene(figs, cultists):
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    # the forest floor round the clearing (a coarse heightfield just under the model's edges)
    b = bmesh.new()
    S, N = 320.0, 96
    vs = []
    for j in range(N + 1):
        row = []
        for i in range(N + 1):
            x, y = -S + 2 * S * i / N, -S + 2 * S * j / N
            row.append(b.verts.new((x, y, ctx_h(x, y) + rr.uniform(-0.2, 0.2))))
        vs.append(row)
    for j in range(N):
        for i in range(N):
            b.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bmesh.ops.triangulate(b, faces=b.faces)
    merge(b, 'c_ground')
    # pines on the slopes round the clearing (more behind the mound), some dead trees
    for k in range(230):
        a = rr.uniform(0, 2 * math.pi)
        rx = rr.uniform(1.1, 3.0)
        x, y = 72 * rx * math.cos(a), 62 * rx * math.sin(a)
        if y < -60 and abs(x) < 14 + (-y - 60) * 0.35:
            continue          # keep the path's way open
        if any(seg_dist((x, y), cam, tgt) < 16 or math.hypot(x - cam[0], y - cam[1]) < 26 for cam, tgt, *_ in SHOTS[:3]):
            continue          # and the cameras' view
        z = ctx_h(x, y)
        pine(x, y, z, rr.uniform(1.5, 2.6), k)
    # far snowy peaks
    for k in range(10):
        x = -460 + k * 100 + rr.uniform(-25, 25)
        y = 720 + rr.uniform(-40, 80)
        h = rr.uniform(140, 200)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, 0), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, h * 0.7 - 0.5), r * 0.31, h * 0.3 + 0.6, 5, 0.0, (0, 0, 0))
    for fx, fy in figs:
        figure(fx, fy)
    for fx, fy in cultists:
        figure(fx, fy, 'c_cult', True)
    BM = keep


SHOTS = [   # (eye, target, field of view in degrees, eye height over the ground); figures stand before 1-3
    ((3.0, -78.0, 0.0), (1.0, 0.0, 10.5), 74, 7.6),          # the way in
    ((1.5, -45.0, 0.0), (0.5, 10.0, 9.5), 82, 8.0),          # the yard
    ((27.0, 22.0, 0.0), (45.0, -14.0, 4.0), 80, 9.0),        # the Elite's place
    ((0.0, -112.0, 0.0), (0.0, -4.0, 2.0), 50, 82.0),        # from above
]
FIGS = [(1.5, -68.0), (0.8, -33.0), (33.5, 14.0)]
CULT = [(-4.8, 12.2), (4.9, 11.8), (43.0, 5.0), (-40.0, -10.0), (-37.0, -16.5), (36.0, 19.5), (-36.0, 27.0)]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '1'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '1.05'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.6, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.0
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col, rng) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, eye) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        sc.view_settings.exposure = float(arg('--exposure', '1.05')) + (0.9 if i == 4 else 0.0)
        for o in bpy.data.objects:
            if o.name.startswith('ctx_c_pine') or o.name.startswith('ctx_c_trunk'):
                o.hide_render = (i == 4)
        sun.rotation_euler = Euler((math.radians(28 if i == 4 else 72), 0, math.radians(-40)), 'XYZ')
        if i == 4:
            cam.location.z = eye
        else:
            cam.location.z = ground(loc[0], loc[1]) + eye
        look_at(cam, tgt)
        cam.data.angle = math.radians(lens)
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_model()
    sc = bpy.context.scene
    model = bpy.data.collections.new('osada_kultystow')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'kult_', PAL, model)
    bpy.context.view_layer.update()
    n = tris(objs)
    co = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(c[i] for c in co), 1) for i in range(3)],
          [round(max(c[i] for c in co), 1) for i in range(3)])
    for o in sorted(objs, key=lambda o: -tris([o])):
        print('  ', o.name, tris([o]))
    # the 1-stud marker cube at the origin (tools/studio/sort_imports.luau files the import by it)
    cube = bpy.data.meshes.new(MARKER)
    cb = bmesh.new()
    bmesh.ops.create_cube(cb, size=1.0)
    cb.to_mesh(cube)
    cb.free()
    marker = bpy.data.objects.new(MARKER, cube)
    model.objects.link(marker)
    for o in objs + [marker]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    bpy.data.objects.remove(marker)
    print('LIGHTS (blender xyz, W, colour, game range)')
    for p, w, col, rng in LIGHTS:
        print('  ', tuple(round(c, 1) for c in p), w, tuple(round(c, 2) for c in col), rng)
    if RENDER:
        context_scene(FIGS, CULT)
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
