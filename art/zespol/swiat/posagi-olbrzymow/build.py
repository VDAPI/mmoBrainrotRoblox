"""Posągi Olbrzymów v01 (swiat.posagi-olbrzymow): the Giants' Statues on the crest of Szlak Olbrzymów (lvl 75).

The high trail from Duskwood to Frostpeak climbs the last flight of a carved stair, crosses a cleft on an old
plank-and-rope stretch and reaches a small snowy summit plateau. There the road (12 studs, kept clear) passes between
two colossal giants of a forgotten mountain people, carved out of the slate cliff: ~50 studs tall, robed and belted,
with stern frowning faces, braided-band beards and plain stone circlets. Each rests its outer hand on a great stone
hammer standing head-down on the plinth and holds up with its inner hand its half of a broken stone lintel over the
road (the missing middle lies beside the road in two pieces). Snow sits on their shoulders, heads, hammers and the
lintel; icicles hang from the lintel, the hands, the beards and the plinths. On the plateau a third giant stands
shattered at the knees, its head lying on its cheek beside the road; six giants' cairns (as PassTerrain builds them),
wind-bent pines, drifts and a raised summit table with stone steps, the tallest cairn and two lanterns. Wide open
snow on both sides of the way, before and behind the giants, is left free for monsters and players.

Units: 1 Blender unit = 1 stud. Origin = the road's centre between the giants at plateau level (z 0). The trail
comes up from -Y (Duskwood, game +Z) and leaves to +Y (Frostpeak). Blender Z up, the GLB is Y up. One object per
element group (posagi_<group>), own material slots, origin = bottom centre; the 1-stud marker cube
`world_giant_statues_01__ref` sits at the scene origin. Invented glyphs only (chevrons, dots, strokes): no religious
symbols, no crossing bars, nothing hanging.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234]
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
REF = 'world_giant_statues_01'
PREFIX = 'posagi_'

PAL = {
    # the giants' weathered cool granite: body, darker folds/beard/hair, light worn edges, face, carved grooves
    'granit': '#7A7F88', 'granit2': '#636872', 'granit3': '#9297A0', 'twarz': '#848993', 'oczy': '#1C1F27',
    'rzezba': '#3A3E48',
    # slate crags, plateau rock, flagstones, steps
    'skala': '#4E545B', 'skala2': '#5C6168', 'skala3': '#3C4149', 'bruk': '#7E7B76', 'bruk2': '#6A6762',
    'stopnie': '#8A8781',
    # snow and ice
    'snieg': '#DCE5F0', 'snieg2': '#C3CEDD', 'lod': '#8DB8DA',
    # wood, rope, iron, lantern glow
    'deski': '#6B5844', 'deski2': '#58483A', 'belki': '#3B2A1F', 'lina': '#A8946C', 'metal': '#2A2A2E',
    'ogien': '#FFB35C',
    # wind-bent pines
    'kora': '#3E3228', 'igly': '#24442F', 'igly2': '#203C2A', 'igly3': '#2B4C35',
}
EMIT = {'ogien': 2.4}
ROUGH = {'lod': 0.15, 'snieg': 0.7, 'snieg2': 0.75, 'metal': 0.5}
METAL = {'metal': 0.5}
CTX = {'c_snow': '#D6DFEB', 'c_snow2': '#C2CCDA', 'c_rock': '#4A5058', 'c_rock2': '#565C64', 'c_far': '#46506A',
       'c_far2': '#3A4460', 'c_trail': '#77746F', 'c_man': '#3C4560', 'c_pine': '#203C2A', 'c_pine2': '#24442F'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []
GX = 17.0          # |x| of the giants' centres; the road runs along y, |x| < 6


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



# ---------------------------------------------------------------- extra primitives
def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def strip(m, A, B, closed=True, mats=None):
    """Quads between two point loops of equal length (A outer/upper, B inner/lower)."""
    n = len(A)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        mm = mats(i) if mats else m
        b = bmesh.new()
        vs = [b.verts.new(XF @ Vector(p)) for p in (A[i], A[j], B[j], B[i])]
        b.faces.new(vs)
        BMg = BM.setdefault(G, {}).setdefault(mm, bmesh.new())
        mp = {v: BMg.verts.new(v.co) for v in b.verts}
        BMg.faces.new([mp[v] for v in vs])
        b.free()


# ---------------------------------------------------------------- small shared pieces
def icicle(c, L, r=0.32):
    """An icicle hanging from c, L studs long."""
    limb('lod', c, (c[0], c[1], c[2] - L), r, 0.0, 4)


def icicle_row(a, b, n, seed, Lmax=3.0, r=0.3, skip=None):
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    for i in range(n):
        p = a.lerp(b, (i + rr.uniform(0.15, 0.85)) / n)
        if skip and skip(p):
            continue
        icicle(tuple(p), rr.uniform(0.6, 1.0) * Lmax, r * rr.uniform(0.8, 1.2))


def snow_pad(c, rx, ry, h, seed, m='snieg', n=9, rz=0.0):
    """A flattened snow lump / drift: wide base at c[2], rounded top h above."""
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rz
        k = rr.uniform(0.85, 1.1)
        pts.append((c[0] + rx * k * math.cos(a), c[1] + ry * k * math.sin(a), c[2] - 0.2))
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.4 + rz
        k = rr.uniform(0.45, 0.65)
        pts.append((c[0] + rx * k * math.cos(a), c[1] + ry * k * math.sin(a), c[2] + h * rr.uniform(0.75, 1.0)))
    hull(m, pts)


def crag(m, c, w, d, h, seed, lean=(0.0, 0.0), top=0.5, snow=True):
    """Tall slate crag: an irregular tapering prism w x d at its foot, h high; a snow cap on top."""
    rr = random.Random(seed)
    base, mid, tops = [], [], []
    for i in range(7):
        a = 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / 7
        k = rr.uniform(0.85, 1.05)
        base.append((c[0] + w / 2 * k * math.cos(a), c[1] + d / 2 * k * math.sin(a), c[2] - 1.5))
    for i in range(6):
        a = 2 * math.pi * (i + rr.uniform(-0.25, 0.25)) / 6 + 0.5
        k = rr.uniform(0.78, 0.98) * (1 + top) / 2
        mid.append((c[0] + lean[0] * 0.5 + w / 2 * k * math.cos(a), c[1] + lean[1] * 0.5 + d / 2 * k * math.sin(a),
                    c[2] + h * rr.uniform(0.45, 0.62)))
    for i in range(5):
        a = 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / 5 + 0.2
        k = rr.uniform(0.7, 1.0) * top
        tops.append((c[0] + lean[0] + w / 2 * k * math.cos(a), c[1] + lean[1] + d / 2 * k * math.sin(a),
                     c[2] + h * rr.uniform(0.88, 1.0)))
    hull(m, base + mid + tops)
    if snow:
        cx = sum(p[0] for p in tops) / 5
        cy = sum(p[1] for p in tops) / 5
        cap = [(cx + (p[0] - cx) * 1.06, cy + (p[1] - cy) * 1.06, p[2] + 0.6) for p in tops]
        low = [(cx + (p[0] - cx) * 1.02, cy + (p[1] - cy) * 1.02, p[2] - 1.6) for p in tops]
        hull('snieg', cap + low)
    return tops


def lantern(c, s=1.0):
    """A square iron lantern standing on top of a post or stone (never hanging)."""
    x, y, z = c
    box('metal', (x, y, z + 0.1 * s), (0.9 * s, 0.9 * s, 0.2 * s))
    box('ogien', (x, y, z + 0.75 * s), (0.62 * s, 0.62 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.36 * s, y + dy * 0.36 * s, z + 0.75 * s), (0.12 * s, 0.12 * s, 1.1 * s))
    cyl('metal', (x, y, z + 1.3 * s), 0.62 * s, 0.5 * s, 4, 0.08 * s, (0, 0, math.pi / 4))
    LIGHTS.append((tuple(XF @ Vector((x, y, z + 0.8 * s))), 220 * s * s, (1.0, 0.66, 0.34)))


def glyph_band(x0, x1, y, z, step, seed, m='rzezba', k=1.0):
    """Invented giants' ornament on a front face: a zigzag of carved strokes with a dot in every other bay
    (no letters, no crosses)."""
    n = int(abs(x1 - x0) / step)
    for i in range(n):
        u = x0 + (x1 - x0) * (i + 0.5) / n
        up = i % 2
        box(m, (u, y, z), (0.34 * k, 0.3, step * 1.22 / k * k), (0, (0.78 if up else -0.78), 0))
        if up:
            box(m, (u, y, z + 0.75 * k), (0.42 * k, 0.3, 0.42 * k), (0, 0.78, 0))
        else:
            box(m, (u, y, z - 0.75 * k), (0.42 * k, 0.3, 0.42 * k), (0, 0.78, 0))


# ---------------------------------------------------------------- the giants
def head(c, k=1.0, rz=0.0, rx=0.0, ry=0.0, cap=True, beard=1.0, side_snow=False):
    """A giant's head, origin under the chin, face towards -Y: stern frowning brow, deep eyes, broad nose,
    moustache and a squared beard with one band, a plain stone circlet, long hair at the back."""
    with place(c, rz=rz, rx=rx, ry=ry):
        with scaled(k):
            rows = ((0.0, 2.6, -3.0, 2.0), (2.5, 3.3, -3.6, 2.8), (5.6, 3.4, -3.5, 3.2), (8.4, 2.9, -2.8, 2.6))
            hull('twarz', [(sx * w, y, z) for (z, w, y0, y1) in rows for sx in (-1, 1) for y in (y0, y1)])
            # frowning brow: two ridges sloping down to the root of the nose
            for sx in (-1, 1):
                beam('granit3', (sx * 3.15, -3.55, 6.15), (sx * 0.15, -3.85, 5.25), 1.05, 1.15)
                box('oczy', (sx * 1.45, -3.5, 4.45), (1.55, 0.4, 0.85))
                box('twarz', (sx * 1.45, -3.55, 3.85), (1.7, 0.35, 0.35))       # heavy lower lid
                box('twarz', (sx * 3.45, -0.2, 3.6), (0.6, 1.5, 2.2))         # ears
            hull('twarz', [(sx * 0.45, -3.75, 5.2) for sx in (-1, 1)] + [(sx * 0.95, -4.75, 2.55) for sx in (-1, 1)]
                 + [(sx * 1.0, -3.5, 2.4) for sx in (-1, 1)])
            # moustache drooping to the beard, the closed mouth
            for sx in (-1, 1):
                hull('granit2', [(sx * 0.1, -4.05, 2.55), (sx * 0.1, -3.6, 2.6), (sx * 1.9, -3.95, 2.15), (sx * 2.5, -3.6, 1.1),
                                 (sx * 2.2, -3.3, 1.0), (sx * 0.1, -3.9, 2.05)])
            box('oczy', (0, -3.62, 1.55), (1.6, 0.3, 0.22))
            if beard > 0:
                b = beard
                hull('granit2', [(sx * 3.05, -2.9, 2.2) for sx in (-1, 1)] + [(sx * 2.7, -3.75, 1.4) for sx in (-1, 1)]
                     + [(sx * 2.3, -4.15, 1.4 - 4.0 * b) for sx in (-1, 1)] + [(sx * 1.3, -4.0, 1.4 - 7.5 * b) for sx in (-1, 1)]
                     + [(0, -3.6, 1.4 - 9.0 * b)] + [(sx * 2.6, -0.8, 1.2) for sx in (-1, 1)]
                     + [(sx * 1.6, -1.6, 1.4 - 6.5 * b) for sx in (-1, 1)])
                if b > 0.6:
                    hull('granit3', [(sx * 2.0, y, z) for sx in (-1, 1) for y in (-4.45, -2.0) for z in (-3.6, -2.8)])
                    icicle((0, -3.75, 1.4 - 8.8 * b), 2.2, 0.35)
                    icicle((0.8, -3.9, 1.4 - 7.6 * b), 1.5, 0.28)
                    icicle((-0.9, -3.9, 1.4 - 7.4 * b), 1.7, 0.28)
            # circlet and long hair at the back
            hull('granit3', [(3.55 * math.cos(a), -0.25 + 3.45 * math.sin(a), z) for a in
                             [2 * math.pi * (i + 0.5) / 10 for i in range(10)] for z in (6.3, 7.35)])
            hull('granit2', [(sx * 3.25, y, z) for sx in (-1, 1) for (y, z) in ((1.2, 8.1), (3.3, 6.5), (3.9, 0.0), (2.4, -2.8), (0.8, -2.4))])
            if cap:
                hull('snieg', [(sx * 3.0, y, 8.05) for sx in (-1, 1) for y in (-2.9, 2.7)]
                     + [(sx * 2.0, y, 9.05) for sx in (-1, 1) for y in (-1.8, 1.7)])
            if side_snow:
                hull('snieg', [(x, y, z) for x in (3.25, 4.2) for (y, z) in ((-3.1, 2.4), (-3.1, 6.0), (2.4, 7.4), (2.6, 1.0))]
                     + [(4.4, -0.3, 4.2)])


def giant(s, seed):
    """One colossal giant carved from the cliff, facing the approach (-Y). Local +x points away from the road.
    The inner arm holds up its half of the broken stone lintel, the outer hand rests on a great stone hammer."""
    cx, cy = s * GX, 0.0

    def P(x, y, z):
        return (cx + s * x, cy + y, z)

    def ring(x, y, z, rx, ry, n=8):
        return [P(x + rx * math.cos(2 * math.pi * (i + 0.5) / n), y + ry * math.sin(2 * math.pi * (i + 0.5) / n), z)
                for i in range(n)]

    rr = random.Random(seed)
    # plinth carved out of the cliff's foot, two steps
    hull('granit2', [P(x, y, z) for x in (-9.0, 17.0) for y in (-12.0, 9.0) for z in (-0.6, 2.0)])
    hull('granit3', [P(x, y, z) for x in (-8.2, 16.0) for y in (-11.2, 8.0) for z in (2.0, 3.0)])
    icicle_row(P(-7.8, -11.4, 2.0), P(15.6, -11.4, 2.0), 9, seed + 1, 1.3, 0.22)
    # feet under the robe's hem
    for fx in (-1, 1):
        x0, x1 = (1.2, 5.6) if fx > 0 else (-5.6, -1.2)
        hull('granit', [P(x, -3.0, z) for x in (x0, x1) for z in (3.0, 6.4)] + [P(x, -8.6, z) for x in (x0 + 0.35, x1 - 0.35) for z in (3.0, 4.7)]
             + [P(x, -7.2, 5.6) for x in (x0 + 0.4, x1 - 0.4)])
    # robe, folds, belt with glyphs
    hull('granit', ring(0, 0.2, 3.0, 7.9, 5.6) + ring(0, 0.3, 12.0, 7.3, 5.0) + ring(0, 0.4, 21.0, 6.8, 4.4))
    for fx in (-4.8, -2.0, 1.4, 4.4):
        beam('granit2', P(fx, -5.55, 3.4), P(fx * 0.92, -4.45, 20.6), 0.75, 1.0)
    hull('granit3', ring(0, 0.4, 20.6, 7.25, 4.85) + ring(0, 0.4, 23.0, 7.15, 4.75))
    for i, gx in enumerate((-4.6, -2.3, 0.0, 2.3, 4.6)):
        u = P(gx, -5.05, 21.8)
        if i % 2 == 0:
            box('rzezba', (u[0] - 0.2, u[1], u[2]), (0.24, 0.3, 1.0), (0, 0.42, 0))
            box('rzezba', (u[0] + 0.2, u[1], u[2]), (0.24, 0.3, 1.0), (0, -0.42, 0))
        else:
            box('rzezba', u, (0.4, 0.3, 0.4))
    # torso, mantle on the back, shoulders, neck
    hull('granit', ring(0, 0.4, 22.6, 6.6, 4.4) + ring(0, 0.2, 29.0, 8.0, 4.9) + ring(0, 0.4, 34.2, 8.6, 3.9))
    hull('granit2', [P(x, y, z) for x in (-8.8, 8.8) for (y, z) in ((1.6, 35.2), (5.2, 34.0), (6.4, 8.0), (4.6, 3.2))])
    for sx in (-1, 1):
        blob('granit', P(sx * 8.5, 0.3, 33.3), (3.5, 3.7, 3.0), seed + 3 + sx, 12)
        snow_pad(P(sx * 8.9, 0.6, 35.6), 2.3, 2.7, 1.0, seed + 5 + sx)
    cyl('granit', P(0, 0.3, 33.0), 2.6, 4.2, 8)
    for sx in (-1, 1):
        cyl('granit3', P(sx * 6.0, -4.0, 31.6), 1.3, 0.7, 8, 1.0, (math.pi / 2 - 0.25, 0, 0))
    # a squat stone lantern post at the plinth's corner by the road
    cyl('bruk2', P(-7.0, -13.6, -0.3), 1.0, 3.6, 6, 0.8)
    lantern(P(-7.0, -13.6, 3.3), 1.1)
    head(P(0, -0.35, 36.4), 1.1, rz=-s * 0.16, rx=0.12)
    # raised inner arm under the lintel
    sh, el, wr = Vector(P(-8.4, 0.2, 33.6)), Vector(P(-12.6, -0.7, 39.6)), Vector(P(-10.3, -0.7, 46.4))
    limb('granit', sh, el, 2.8, 2.35, 7)
    blob('granit', tuple(el), (2.45, 2.45, 2.45), seed + 7, 10)
    limb('granit', el, wr, 2.25, 1.95, 7)
    limb('granit3', el.lerp(wr, 0.62), el.lerp(wr, 0.84), 2.25, 2.2, 7)
    hull('granit', [P(x, y, z) for x in (-11.9, -8.4) for y in (-2.1, 0.8) for z in (46.0, 48.25)])
    for fx in (-11.5, -10.7, -9.9, -9.1):
        box('granit', P(fx, -3.55, 48.7), (0.72, 0.85, 1.9))
    # lowered outer arm, the hand on the hammer's pommel
    sh, el, wr = Vector(P(8.4, 0.2, 33.3)), Vector(P(11.5, -1.2, 26.4)), Vector(P(11.6, -4.6, 21.8))
    limb('granit', sh, el, 2.8, 2.35, 7)
    blob('granit', tuple(el), (2.4, 2.4, 2.4), seed + 8, 10)
    limb('granit', el, wr, 2.25, 1.95, 7)
    limb('granit3', el.lerp(wr, 0.6), el.lerp(wr, 0.82), 2.25, 2.2, 7)
    blob('granit', P(11.6, -5.1, 20.8), (2.3, 2.3, 1.9), seed + 9, 10)
    # the great hammer, head down on the plinth (handle meets the head's top: no crossing)
    limb('granit2', P(11.6, -5.1, 8.4), P(11.6, -5.1, 20.0), 1.35, 1.2, 6)
    cyl('granit3', P(11.6, -5.1, 8.2), 1.8, 1.2, 6)
    hb = []
    for y, sc_ in ((-10.6, 0.82), (-10.0, 1.0), (0.0, 1.0), (0.6, 0.82)):
        hb += [P(11.6 + dx * sc_, -5.0 + y + 5.0, z) for dx in (-2.8, 2.8) for z in (3.0 + (1 - sc_) * 1.6, 8.4 - (1 - sc_) * 1.6)]
    hull('granit2', hb)
    for yb in (-8.6, -1.4):
        hull('granit3', [P(11.6 + dx, yb + dy, z) for dx in (-2.95, 2.95) for dy in (-0.5, 0.5) for z in (2.95, 8.55)])
    snow_pad(P(11.6, -5.0, 8.5), 2.5, 4.6, 0.8, seed + 11)
    # snow on the plinth around the feet, a lichen patch on the robe's hem
    snow_pad(P(11.0, 4.5, 3.0), 4.5, 3.0, 1.0, seed + 12)
    snow_pad(P(-6.4, -8.8, 3.0), 2.0, 2.2, 0.7, seed + 13)
    snow_pad(P(2.0, -9.6, 3.0), 3.4, 1.4, 0.6, seed + 14)
    # icicles under the raised hand and the shoulder pads
    icicle_row(P(-11.8, -2.0, 46.0), P(-8.6, -2.0, 46.0), 3, seed + 15, 2.2, 0.3)
    icicle_row(P(6.6, -2.4, 35.4), P(10.8, -2.4, 35.0), 3, seed + 16, 1.6, 0.25)


def lintel(s, seed):
    """Half of the broken stone lintel: from the cliff (outer end) over the giant's raised hand to a ragged break."""
    rr = random.Random(seed)

    def P(x, y, z):
        return (s * GX + s * x, y, z)

    z0, z1, d = 48.25, 53.8, 3.3
    hull('granit2', [P(x, y, z) for x in (-10.5, 22.0) for y in (-d, d) for z in (z0, z1)])
    # ragged break: chunks of different length
    hull('granit2', [P(x, y, z) for x in (-11.0, -12.6) for y in (-d, d * 0.2) for z in (z0 + 1.6, z1 - 0.3)])
    hull('granit2', [P(x, y, z) for x in (-11.0, -14.1) for y in (-d * 0.3, d) for z in (z0 + 2.6, z1)])
    hull('granit2', [P(x, y, z) for x in (-10.4, -11.8) for y in (-d, d) for z in (z0, z0 + 1.8)])
    # carved frame strips and the glyph row on its front
    for zz in (z0 + 0.65, z1 - 0.65):
        hull('granit3', [P(x, y, z) for x in (-10.0, 16.5) for y in (-d - 0.25, -d + 0.2) for z in (zz - 0.3, zz + 0.3)])
    g0, g1 = P(-9.0, 0, 0)[0], P(15.0, 0, 0)[0]
    glyph_band(g0, g1, -d - 0.12, (z0 + z1) / 2, 1.6, seed + 1, k=1.2)
    # snow along its top, icicles under both long edges (none where the hand holds it)
    hull('snieg', [P(x, y, z) for x in (-10.6, 21.5) for y in (-d - 0.1, d + 0.1) for z in (z1 - 0.2, z1 + 0.25)]
         + [P(x, y, z1 + 0.85) for x in (-9.5, 16.0) for y in (-d * 0.55, d * 0.55)])
    hull('snieg', [P(x, y, z) for x in (-11.2, -14.0) for y in (-d * 0.3, d) for z in (z1 - 0.1, z1 + 0.5)])
    for yy in (-d - 0.05, d + 0.05):
        icicle_row(P(-10.2, yy, z0), P(17.0, yy, z0), 12, seed + (3 if yy < 0 else 4), 3.4, 0.33,
                   skip=lambda p: abs(abs(p.x) - (GX - 10.15)) < 2.2 or abs(abs(p.x) - GX) < 3.6)


def lintel_fallen():
    """The lintel's missing middle lies beside the road, broken in two, half sunk into the snow."""
    with place((-15.0, -23.0, 1.2), rz=0.42, rx=0.08):
        hull('granit2', [(x, y, z) for x in (-5.6, 4.2) for y in (-3.1, 3.1) for z in (-1.4, 4.1)])
        for zz in (-0.75, 3.45):
            hull('granit3', [(x, y, z) for x in (-5.4, 4.0) for y in (-3.35, -2.95) for z in (zz - 0.3, zz + 0.3)])
        glyph_band(-4.6, 3.6, -3.25, 1.35, 1.6, 77, k=1.2)
        hull('snieg', [(x, y, z) for x in (-5.4, 4.0) for y in (-2.9, 2.9) for z in (4.0, 4.5)] + [(x, 0, 5.0) for x in (-4.0, 2.6)])
    with place((-24.5, -17.0, 0.4), rz=1.3, rx=0.35, ry=0.2):
        hull('granit2', [(x, y, z) for x in (-2.5, 2.6) for y in (-2.9, 3.0) for z in (-1.0, 3.4)])
        snow_pad((0, 0.6, 3.3), 2.0, 2.0, 0.6, 78)
    for i, (x, y, sz) in enumerate(((-11.4, -30.0, 1.3), (-19.0, -29.5, 1.0), (-9.6, -18.5, 0.9), (12.0, -21.0, 1.1),
                                    (10.5, -16.0, 0.7), (-27.5, -24.0, 1.4))):
        rock('granit2', (x, y, 0.2), (sz * 1.4, sz, sz * 0.8), 90 + i, 9, flat=0.3)
    snow_pad((-15.0, -26.6, 0.0), 6.5, 2.0, 1.3, 79)


def broken_giant():
    """A third giant further up the plateau, shattered at the knees; its head lies by the road."""
    x0, y0 = -38.0, 40.0
    rr = random.Random(301)
    with place((x0, y0, 0), rz=0.25):
        hull('granit2', [(x, y, z) for x in (-10.0, 10.0) for y in (-9.0, 8.0) for z in (-0.6, 2.0)])
        hull('granit3', [(x, y, z) for x in (-9.2, 9.2) for y in (-8.2, 7.2) for z in (2.0, 3.0)])
        for fx in (-1, 1):
            hull('granit', [(fx * x, -3.0, z) for x in (1.2, 5.6) for z in (3.0, 6.4)] + [(fx * x, -8.4, z) for x in (1.6, 5.2) for z in (3.0, 4.7)])
        base = [(7.9 * math.cos(2 * math.pi * (i + 0.5) / 8), 0.2 + 5.6 * math.sin(2 * math.pi * (i + 0.5) / 8), 3.0) for i in range(8)]
        top = [(7.5 * math.cos(2 * math.pi * (i + 0.5) / 8), 0.3 + 5.2 * math.sin(2 * math.pi * (i + 0.5) / 8), rr.uniform(8.5, 10.5)) for i in range(8)]
        hull('granit', base + top)
        # the shattered stumps standing out of the break
        hull('granit', [(x, y, z) for x in (-6.4, -1.0) for y in (-3.6, 4.0) for z in (9.0, 14.6)] + [(-4.5, 0.5, 16.2)])
        hull('granit', [(x, y, z) for x in (1.2, 6.0) for y in (-3.0, 3.6) for z in (9.0, 12.4)])
        for fx in (-4.6, -1.8, 1.6, 4.4):
            beam('granit2', (fx, -5.55, 3.4), (fx * 0.97, -5.15, 8.6), 0.75, 1.0)
        snow_pad((-3.7, 0.3, 14.6), 2.6, 3.4, 1.0, 302)
        snow_pad((3.6, 0.3, 12.3), 2.3, 3.0, 0.9, 303)
        snow_pad((0.0, 0.5, 9.8), 6.5, 4.6, 0.6, 304)
        # broken hammer head beside the plinth, pieces of the body around
        hull('granit2', [(x, y, z) for x in (10.8, 15.0) for y in (-6.0, 3.6) for z in (-0.4, 3.8)])
        snow_pad((12.9, -1.2, 3.7), 1.8, 4.2, 0.6, 305)
    for i, (x, y, sz) in enumerate(((-50.0, 30.0, 2.6), (-27.0, 33.0, 2.0), (-46.0, 54.0, 2.3), (-29.0, 50.0, 1.6),
                                    (-52.0, 44.0, 1.5))):
        rock('granit', (x, y, 0.3), (sz * 1.5, sz * 1.2, sz), 320 + i, 10, flat=0.35)
        snow_pad((x, y, sz * 0.55), sz * 0.9, sz * 0.8, 0.5, 330 + i)
    # its torso lies on its back on the plaza: chest, belt, one shoulder and the stub of an arm
    with place((-50.0, 20.0, 0.0), rz=1.2):
        hull('granit', [(x, y, z) for (x, hw, hz) in ((-7.5, 6.4, 6.6), (0.0, 7.8, 7.6), (6.0, 8.4, 6.4)) for y in (-hw, hw) for z in (-0.4, hz)])
        hull('granit3', [(x, y, z) for x in (-8.6, -6.6) for y in (-6.6, 6.6) for z in (-0.3, 6.9)])
        blob('granit', (6.0, -8.0, 3.6), (3.4, 3.2, 3.4), 350, 12)
        limb('granit', (6.6, -9.0, 3.2), (-1.0, -11.5, 2.4), 2.6, 2.3, 7)
        hull('granit2', [(x, y, z) for x in (6.0, 9.5) for y in (-3.0, 3.0) for z in (-0.3, 3.6)])
        hull('granit2', [(x, y, z) for (x, y, z) in ((5.0, -3.5, 7.0), (5.0, 3.5, 7.0), (0.0, -2.8, 7.9), (0.0, 2.8, 7.9), (-4.0, 0.0, 7.5), (2.0, 0.0, 6.5))])
        snow_pad((0.5, 0.5, 7.6), 6.0, 5.0, 1.1, 351)
        snow_pad((6.0, -8.0, 6.8), 2.0, 2.0, 0.6, 352)
        snow_pad((-2.0, 9.5, 0.0), 6.0, 2.5, 1.6, 353)
    # the fallen head, on its cheek, face to the road and the approach
    head((-19.5, 24.0, 3.6), 1.18, rz=0.25, ry=-1.48, cap=False, beard=0.55, side_snow=True)
    snow_pad((-23.5, 26.5, 0.0), 6.0, 4.0, 1.6, 340)
    snow_pad((-15.0, 20.5, 0.0), 3.5, 2.2, 0.9, 341)


# ---------------------------------------------------------------- cliffs, plateau, steps, bridge
def cliffs():
    for s in (-1, 1):
        def P(x, y):
            return (s * GX + s * x, y, 0.0)
        sd = 500 + (0 if s < 0 else 50)
        crag('skala', P(8.5, 14.0), 30, 15, 58, sd + 1, lean=(0, 1.0), top=0.62)
        crag('skala2', P(24.0, 3.0), 18, 26, 57, sd + 2, lean=(s * 1.0, 0), top=0.6)
        crag('skala', P(36.0, -6.0), 20, 22, 34, sd + 3, lean=(s * 2.0, 0), top=0.7)
        crag('skala3', P(36.0, 17.0), 20, 18, 24, sd + 4, top=0.7)
        crag('skala2', P(31.0, -21.0), 12, 10, 11, sd + 5, top=0.65)
        crag('skala', P(45.0, 6.0), 14, 16, 15, sd + 6, top=0.7)
        crag('skala3', P(20.0, 25.0), 10, 9, 10, sd + 7, top=0.6)
        crag('skala2', P(46.0, -24.0), 14, 12, 8, sd + 8, top=0.7)
        # drifts heaped against the crags' feet
        for i, (x, y, rx, ry) in enumerate(((14.0, -14.5, 5.0, 2.6), (30.0, -12.5, 6.0, 2.8), (17.0, 24.0, 3.5, 3.0),
                                            (36.0, 8.5, 4.0, 3.0), (42.0, -22.0, 4.0, 3.0))):
            p = P(x, y)
            snow_pad((p[0], p[1], 0.0), rx, ry, 1.6, sd + 20 + i)


PLAT = [(-6.0, -38.0), (-22.0, -38.5), (-40.0, -36.0), (-56.0, -38.0), (-63.0, -26.0), (-62.0, -4.0), (-65.0, 18.0),
        (-62.0, 40.0), (-64.0, 58.0), (-50.0, 66.0), (-24.0, 64.0), (-6.0, 66.0)]


def plateau():
    """The summit: a snowy rock table (top at 0, sides to -10) with the paved way, flat outcrops and drifts."""
    rr = random.Random(41)
    outline = PLAT + [(-x, y) for x, y in reversed(PLAT)]
    outline = [(x + (rr.uniform(-1.5, 1.5) if abs(x) > 8 else 0), y) for x, y in outline]
    top = [(x, y, 0.0) for x, y in outline]
    bot = [(x, y, -10.0) if abs(x) < 25 and y < -30 else (x * 1.06, y * 1.05 + 1.0, -10.0) for x, y in outline]
    poly('snieg2', top)
    strip('skala', top, bot)
    # flagstones of the old processional way, rows staggered (never a 4-way joint)
    y = -37.6
    row = 0
    while y < 65.0:
        L = rr.uniform(2.6, 3.4)
        split = -1.6 if row % 2 else 1.7
        for xa, xb in ((-6.0, split - 0.12), (split + 0.12, 6.0)):
            if rr.random() < 0.07:
                continue
            hgt = rr.uniform(0.18, 0.34)
            m = 'bruk' if rr.random() < 0.65 else 'bruk2'
            hull(m, [(x, yy, z) for x in (xa + 0.05, xb - 0.05) for yy in (y + 0.06, y + L - 0.06) for z in (-0.2, hgt)])
        y += L + 0.12
        row += 1
    # kerb drifts along the way
    for sx in (-1, 1):
        yy = -34.0
        while yy < 62.0:
            if not (-13 < yy < 11):
                snow_pad((sx * rr.uniform(7.4, 8.4), yy, 0.0), rr.uniform(1.6, 2.4), rr.uniform(3.0, 5.0), rr.uniform(0.5, 0.9),
                         int(yy * 7 + sx * 3 + 600))
            yy += rr.uniform(6.0, 9.0)
    # bare wind-scoured rock outcrops on the plaza
    for i, (x, y, rx, ry) in enumerate(((22.0, 46.0, 6.0, 4.0), (-14.0, 56.0, 5.0, 3.0), (30.0, -30.0, 5.0, 3.5),
                                        (-44.0, -14.0, 6.5, 4.5), (52.0, 12.0, 5.0, 6.0), (-55.0, 22.0, 4.5, 6.0))):
        snow_pad((x, y, 0.0), rx, ry, 0.9, 620 + i, m='skala2', n=8)
    for i, (x, y, rx, ry, h) in enumerate(((-30.0, -28.0, 9.0, 5.0, 1.3), (40.0, 22.0, 8.0, 5.0, 1.4), (14.0, 56.0, 9.0, 4.0, 1.2),
                                           (-56.0, 2.0, 5.0, 10.0, 2.0), (58.0, -8.0, 5.0, 9.0, 1.8), (-24.0, 60.0, 8.0, 4.0, 1.4))):
        snow_pad((x, y, 0.0), rx, ry, h, 640 + i, n=11)


def summit():
    """A small raised summit table east of the way with stone steps, the tallest cairn and two lanterns."""
    x0, x1, y0, y1, H = 34.0, 56.0, 30.0, 52.0, 3.2
    hull('skala2', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (-0.5, H - 0.5)])
    rr = random.Random(55)
    # a rim of squared blocks round its top
    for (a, b) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))):
        n = 6
        for i in range(n):
            p = Vector(a).lerp(Vector(b), (i + 0.5) / n)
            box('bruk2', (p.x, p.y, H - 0.2), (3.2, 3.2, 0.9 + rr.uniform(0, 0.3)), (0, 0, rr.uniform(-0.06, 0.06)))
    hull('stopnie', [(x, y, z) for x in (x0 + 1.5, x1 - 1.5) for y in (y0 + 1.5, y1 - 1.5) for z in (H - 0.6, H)])
    for i in range(4):
        hull('stopnie', [(x, y, z) for x in (x0 - 1.6 * (4 - i), x0 + 0.2) for y in (36.0, 46.0) for z in (-0.3, 0.8 * (i + 1))])
    for sy in (35.0, 47.0):
        hull('bruk2', [(x, y, z) for x in (x0 - 6.8, x0 + 0.4) for y in (sy - 1.0, sy + 1.0) for z in (-0.3, 1.0)] + [(x0 + 0.2, sy, H + 0.4)])
    snow_pad((x1 - 4.0, y0 + 4.0, H), 3.5, 3.0, 0.7, 56)
    snow_pad((x0 + 3.0, y1 - 3.0, H), 3.0, 2.5, 0.6, 57)
    snow_pad((x1 + 1.0, (y0 + y1) / 2, 0.0), 3.0, 9.0, 2.2, 58)
    cairn(47.0, 42.0, 16.0, 59, z0=H)
    for (px, py) in ((x0 + 1.6, 34.0), (x0 + 1.6, 48.0)):
        cyl('bruk2', (px, py, H - 0.2), 0.8, 2.4, 6, 0.65)
        lantern((px, py, H + 2.2), 1.0)


def cairn(x, y, h, seed, z0=0.0):
    """A giants' cairn (as in PassTerrain): 5 flat stones, each a little off centre, snow on top."""
    rr = random.Random(seed)
    r = h * 0.3
    z = z0 - 0.5
    for i in range(5):
        k = 1 - 0.16 * i
        t = h / 5 * (1.05 - 0.06 * i)
        yaw = math.radians(37 * i + h * 11)
        L = 2 * r * k
        ox, oy = math.cos(yaw * 2.3) * r * 0.08, math.sin(yaw * 2.3) * r * 0.08
        M = mtx((x + ox, y + oy, z), (rr.uniform(-0.04, 0.04), rr.uniform(-0.04, 0.04), yaw))
        pts = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts.append((sx * L / 2 * rr.uniform(0.9, 1.0), sy * L * 0.85 / 2 * rr.uniform(0.9, 1.0), 0.0))
                pts.append((sx * L / 2 * 0.86, sy * L * 0.85 / 2 * 0.86, t))
        for i2 in range(4):
            a = 2 * math.pi * i2 / 4 + 0.78
            pts.append((L * 0.56 * math.cos(a), L * 0.48 * math.sin(a), t * 0.5))
        hull('granit2' if i % 2 else 'granit', pts, M)
        z += t * 0.92
    snow_pad((x, y, z - 0.1), r * 0.62, r * 0.55, 0.8, seed + 1)
    snow_pad((x + r * 0.4, y - r * 0.3, z0), r * 1.2, r * 0.8, 1.0, seed + 2)


def cairns():
    for i, (x, y, h) in enumerate(((-44.0, -24.0, 13.0), (30.0, -30.0, 12.0), (-46.0, 10.0, 14.0), (24.0, 30.0, 11.0),
                                   (-18.0, 52.0, 12.0), (52.0, 62.0, 10.0))):
        cairn(x, y, h, 700 + i * 10)


def steps():
    """The last flight of the carved stair up to the cleft, 12 steps of 0.7, with rock cheeks."""
    hull('skala', [(x, y, z) for x in (-11.0, 11.0) for y in (-70.0, -48.0) for z in (-12.0, -8.6)])
    for i in range(12):
        y0 = -68.0 + i * 1.6
        zt = -8.4 + 0.7 * (i + 1)
        hull('stopnie' if i % 3 else 'bruk2', [(x, y, z) for x in (-8.0, 8.0) for y in (y0, -48.0) for z in (-9.0, zt)])
    hull('skala3', [(x, y, z) for x in (-18.0, 18.0) for y in (-48.2, -47.6) for z in (-16.0, -0.2)])
    for s in (-1, 1):
        crag('skala', (s * 13.0, -61.0, -9.0), 8, 16, 9, 810 + s, top=0.6)
        crag('skala2', (s * 13.5, -51.0, -7.0), 8, 8, 10, 820 + s, top=0.55)
        crag('skala3', (s * 26.0, -46.0, -9.0), 14, 14, 12, 830 + s, top=0.55)
        for i in range(3):
            snow_pad((s * 7.4, -66.0 + i * 6.5, -8.4 + 0.7 * (i * 4 + 1)), 0.9, 1.8, 0.5, 840 + i + s * 5)
    # the cleft under the bridge: its far wall and a snowy floor
    hull('skala3', [(x, y, z) for x in (-18.0, 18.0) for y in (-38.4, -37.8) for z in (-16.0, -0.2)])
    hull('snieg2', [(x, y, z) for x in (-18.0, 18.0) for y in (-48.0, -38.0) for z in (-16.5, -15.6)])
    rock('skala3', (-4.0, -43.0, -15.6), (3.0, 2.4, 1.6), 851, 9)
    rock('skala3', (5.0, -42.0, -15.6), (2.4, 2.0, 1.4), 852, 9)
    icicle_row((-9.5, -38.5, -0.3), (9.5, -38.5, -0.3), 10, 853, 2.6, 0.3)
    icicle_row((-9.5, -47.5, -0.3), (9.5, -47.5, -0.3), 10, 854, 2.6, 0.3)


def bridge():
    """An old plank-and-rope stretch over the cleft: weathered planks, two stringers, posts with one rope rail along
    their tops (end posts taller, a lantern standing on each)."""
    rr = random.Random(61)
    y0, y1 = -49.2, -36.8
    for sx in (-4.4, 4.4):
        boxr('belki', sx - 0.45, sx + 0.45, y0 - 0.6, y1 + 0.6, -1.15, -0.35)
    n = 13
    for i in range(n):
        ya = y0 + (y1 - y0) * i / n
        L = (y1 - y0) / n - 0.12
        xa, xb = -6.3 + rr.uniform(0, 0.25), 6.3 - rr.uniform(0, 0.25)
        if i == 5:
            xb = 3.9
        m = 'deski2' if rr.random() < 0.35 else 'deski'
        hull(m, [(x, y, z) for x in (xa, xb) for y in (ya + 0.06, ya + L) for z in (-0.35, 0.05 + rr.uniform(0, 0.08))],
             mtx((0, 0, 0), (rr.uniform(-0.015, 0.015), 0, 0)))
    for s in (-1, 1):
        x = s * 6.7
        posts = (y0 - 0.4, (y0 + y1) / 2, y1 + 0.4)
        for j, py in enumerate(posts):
            top = 5.4 if j != 1 else 3.4
            beam('belki', (x, py, -2.5), (x, py, top), 0.75)
            if j != 1:
                lantern((x, py, top), 0.9)
        for a, b in ((posts[0], posts[1]), (posts[1], posts[2])):
            mid = (a + b) / 2
            beam('lina', (x - s * 0.45, a, 3.25), (x - s * 0.45, mid, 3.0), 0.22)
            beam('lina', (x - s * 0.45, mid, 3.0), (x - s * 0.45, b, 3.25), 0.22)
    snow_pad((-5.2, -40.0, 0.05), 1.0, 1.6, 0.35, 62)
    snow_pad((5.0, -46.5, 0.05), 1.1, 1.4, 0.3, 63)


# ---------------------------------------------------------------- wind-bent pines
def pine(x, y, h, seed, z0=0.0, bend=1.7):
    """A wind-bent mountain pine: trunk curved east (+x), branches flagged to the lee side, snow on the tiers."""
    rr = random.Random(seed)
    b = bend * rr.uniform(0.8, 1.2)
    pts = [Vector((x, y, z0 - 0.5)), Vector((x + 0.08 * h * b, y, z0 + 0.35 * h)),
           Vector((x + 0.22 * h * b, y + 0.03 * h, z0 + 0.7 * h)), Vector((x + 0.36 * h * b, y + 0.04 * h, z0 + h))]
    rads = (0.11 * h, 0.08 * h, 0.055 * h, 0.02 * h)
    for i in range(3):
        limb('kora', pts[i], pts[i + 1], rads[i], rads[i + 1], 5)
    tiers = 5
    for j in range(tiers):
        t = 0.3 + 0.7 * j / tiers
        seg = min(2, int(t * 3))
        u = t * 3 - seg
        c = pts[seg].lerp(pts[seg + 1], u)
        r = h * (0.36 - 0.055 * j) * rr.uniform(0.9, 1.1)
        hh = h * 0.24
        off = r * 0.45 * b
        m = ('igly', 'igly2', 'igly3')[(j + seed) % 3]
        ring = []
        for i in range(7):
            a = 2 * math.pi * i / 7
            stretch = 1.0 + 0.5 * max(0.0, math.cos(a)) * b - 0.3 * max(0.0, -math.cos(a))
            ring.append((c.x + off * 0.5 + r * stretch * math.cos(a), c.y + r * 0.8 * math.sin(a), c.z - hh * 0.15 + 0.4 * math.cos(a) * b))
        hull(m, ring + [(c.x + off * 0.7, c.y, c.z + hh)])
        if j % 2 == 0 or j == tiers - 1:
            sr = [(p[0] + (c.x + off * 0.5 - p[0]) * 0.3, p[1] + (c.y - p[1]) * 0.3, p[2] + hh * 0.32) for p in ring]
            hull('snieg', sr + [(c.x + off * 0.7, c.y, c.z + hh + 0.25)] + [(p[0], p[1], p[2] - 0.35) for p in sr])


def pines():
    spots = [(-56.0, -24.0, 14.0, 0.0), (-58.0, 30.0, 12.0, 0.0), (-36.0, 60.0, 13.0, 0.0), (54.0, -18.0, 12.0, 0.0),
             (59.0, 24.0, 14.0, 0.0), (22.0, 62.0, 11.0, 0.0), (-34.0, -34.0, 9.0, 0.0), (-28.0, 22.0, 10.0, 0.0),
             (8.0, 50.0, 8.0, 0.0), (-50.0, 48.0, 9.0, 0.0), (60.0, 52.0, 10.0, 0.0),
             (-20.0, -58.0, 9.0, -5.0), (21.0, -62.0, 8.0, -6.0)]
    for i, (x, y, h, z) in enumerate(spots):
        pine(x, y, h * 1.25, 900 + i, z0=z)
        snow_pad((x, y, z), h * 0.18, h * 0.15, 0.6, 950 + i)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    n = 40
    sq = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1400 / max(abs(math.cos(a)), abs(math.sin(a)))
        sq.append((k * math.cos(a), k * math.sin(a), -8.6))
    # high ground round the summit (z -0.8) with the sunken approach gully and the cleft cut out of it
    poly('c_snow', [(-1400, -1400, -0.8), (-18, -1400, -0.8), (-18, -38, -0.8), (18, -38, -0.8), (18, -1400, -0.8),
                    (1400, -1400, -0.8), (1400, 1400, -0.8), (-1400, 1400, -0.8)])
    boxr('c_snow2', -18, 18, -1400, -48, -9.6, -8.6)
    boxr('c_snow2', -18, 18, -48, -38, -17, -16)
    for sx in (-1, 1):
        boxr('c_rock', sx * 18 - 1, sx * 18 + 1, -1400, -38, -17, -0.8)
    # the trail coming up from Duskwood, running on down the far side
    boxr('c_trail', -6.0, 6.0, -260.0, -69.0, -8.7, -8.45)
    boxr('c_trail', -6.0, 6.0, 65.0, 260.0, -0.9, -0.6)
    # the pass's flanking ridges and the far snowy peaks
    for s in (-1, 1):
        for k in range(9):
            y = -330 + k * 85 + rr.uniform(-25, 25)
            h = rr.uniform(110, 190)
            r = h * rr.uniform(0.75, 0.95)
            x = s * (r + rr.uniform(85, 130) + abs(y) * 0.1)
            rz = rr.uniform(0, 3)
            cyl('c_rock' if k % 2 else 'c_rock2', (x, y, -12), r, h, 6, 0.0, (0, 0, rz))
            cyl('c_snow2', (x, y, -12 + h * 0.6), r * 0.41, h * 0.405, 6, 0.0, (0, 0, rz))
    # the pass's near rock shoulders, low and broad, flanking the summit
    for s in (-1, 1):
        for k in range(8):
            y = -200 + k * 50 + rr.uniform(-12, 12)
            h = rr.uniform(22, 48) + (12 if -60 < y < 60 else 0)
            crag('c_rock' if k % 2 else 'c_rock2', (s * rr.uniform(100, 125), y, -1), rr.uniform(55, 75), rr.uniform(45, 60), h,
                 4200 + k + (0 if s < 0 else 50), top=0.38, snow=False)
            cyl('c_snow2', (s * rr.uniform(100, 125), y, -1 + h * 0.35), rr.uniform(14, 20), h * 0.2, 6, 0.0)
    for k in range(16):
        x = -1800 + k * 240 + rr.uniform(-70, 70)
        y = 900 + rr.uniform(-100, 500)
        h = rr.uniform(260, 520)
        r = h * rr.uniform(0.75, 1.0)
        rz = rr.uniform(0, 3)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -20), r, h, 6, 0.0, (0, 0, rz))
        cyl('c_snow', (x, y, -20 + h * 0.62), r * 0.39, h * 0.385, 6, 0.0, (0, 0, rz))
    for k in range(12):
        x = -1400 + k * 260 + rr.uniform(-60, 60)
        y = -900 - rr.uniform(0, 300)
        h = rr.uniform(180, 330)
        cyl('c_far2', (x, y, -30), h * 0.9, h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -30 + h * 0.66), h * 0.3, h * 0.34, 6, 0.0)
    # dark pine stands down the slopes
    k = 0
    while k < 70:
        x, y = rr.uniform(-240, 240), rr.uniform(-320, 260)
        if abs(x) < 75 and -75 < y < 75 or abs(x) < 14:
            continue
        h = rr.uniform(9, 16)
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, -9), h * 0.3, h, 6, 0.0)
        k += 1
    for (fx, fy, fz, frz) in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-2.0, -26.0, 0.25, 0.3), (2.5, 14.0, 0.25, 2.8), (-1.5, -58.0, -5.6, 0.0)]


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
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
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
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(68), 0, math.radians(-62)), 'XYZ')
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
        ((-44.0, -128.0, 34.0), (0.0, 2.0, 25.0), 26, 'PERSP'),        # (1) the gateway from the approach, wide
        ((118.0, -66.0, 104.0), (-6.0, 10.0, 6.0), 28, 'PERSP'),      # (2) 3/4 game camera
        ((62.0, -74.0, 34.0), (-4.0, 2.0, 22.0), 24, 'PERSP'),        # (3) the east giant's face and hammer, from the forecourt
        ((2.4, -63.0, -1.6), (0.0, 0.0, 30.0), 18, 'PERSP'),          # (4) player eye on the stair before the bridge
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),            # (5) top-down footprint (check only)
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 160.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global G
    for s in (-1, 1):
        G = 'olbrzym_' + ('zachodni' if s < 0 else 'wschodni')
        giant(s, 100 if s < 0 else 200)
        G = 'nadproze'
        lintel(s, 150 if s < 0 else 250)
    G = 'nadproze'
    lintel_fallen()
    G = 'olbrzym_obalony'
    broken_giant()
    G = 'skaly'
    cliffs()
    G = 'plaskowyz'
    plateau()
    G = 'schody'
    steps()
    G = 'szczyt'
    summit()
    G = 'kopce'
    cairns()
    G = 'kladka'
    bridge()
    G = 'sosny'
    pines()
    sc = bpy.context.scene
    model = bpy.data.collections.new('posagi_olbrzymow')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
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
