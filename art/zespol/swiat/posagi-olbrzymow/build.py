"""Posągi Olbrzymów v02 (swiat.posagi-olbrzymow): the Giants' Statues on the crest of Szlak Olbrzymów (lvl 75).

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

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as rzb  # noqa: E402

VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_giant_statues_01'
PREFIX = 'posagi_'

PAL = {
    # the giants' weathered cool granite: body, darker folds/beard/hair, light worn edges, face, carved grooves
    'granit': '#7A7F88', 'granit2': '#636872', 'granit3': '#9297A0', 'twarz': '#848993', 'oczy': '#1C1F27',
    'rzezba': '#3A3E48',
    # slate crags, plateau rock, flagstones, steps
    'skala': '#626973', 'skala2': '#757C86', 'skala3': '#525963', 'bruk': '#7E7B76', 'bruk2': '#6A6762',
    'stopnie': '#8A8781',
    # snow and ice
    'snieg': '#DCE5F0', 'snieg2': '#C3CEDD', 'lod': '#8DB8DA',
    # wood, rope, iron, lantern glow
    'deski': '#6B5844', 'deski2': '#58483A', 'belki': '#3B2A1F', 'lina': '#A8946C', 'metal': '#2A2A2E',
    'ogien': '#FFB35C', 'zar': '#FF7A30',
    # wind-bent pines
    'kora': '#3E3228', 'igly': '#24442F', 'igly2': '#203C2A', 'igly3': '#2B4C35',
}
EMIT = {'ogien': 2.4, 'zar': 2.2}
ROUGH = {'lod': 0.15, 'snieg': 0.7, 'snieg2': 0.75, 'metal': 0.5}
METAL = {'metal': 0.5}
CTX = {'c_snow': '#D6DFEB', 'c_snow2': '#C2CCDA', 'c_rock': '#4A5058', 'c_rock2': '#565C64', 'c_far': '#46506A',
       'c_far2': '#3A4460', 'c_trail': '#77746F', 'c_man': '#C22A22', 'c_pine': '#203C2A', 'c_pine2': '#24442F'}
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
    turn = XF.to_3x3().determinant() < 0   # a mirrored frame
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in (reversed(f.verts) if turn else f.verts)]).smooth = f.smooth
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
    """A slate crag w x d at its foot, h high: beds of rock broken back one over another, clefts down its sides, snow on
    every ledge (v02: sculpted; before: one smooth dark prism)."""
    rr = random.Random(seed)
    n = max(3, round(h / rr.uniform(4.2, 6.2)))
    zs = [0.0]
    for i in range(n):
        zs.append(zs[-1] + rr.uniform(0.6, 1.4))
    zs = [q / zs[-1] for q in zs]
    yaw = rr.uniform(-0.25, 0.25)
    beds = []
    for i in range(n):
        t = (zs[i] + zs[i + 1]) / 2
        k = (1 + (top - 1) * t ** 1.2) * rr.uniform(0.80, 1.02)
        beds.append((lean[0] * t + rr.uniform(-0.05, 0.05) * w, lean[1] * t + rr.uniform(-0.05, 0.05) * d, w / 2 * k, d / 2 * k * rr.uniform(0.9, 1.05),
                     zs[i] * h - (1.8 if i == 0 else 0.3), zs[i + 1] * h, yaw + rr.uniform(-0.16, 0.16)))
    small = h < 20

    def fn(P):
        f = None
        for (x, y, a, b, z0, z1, ya) in beds:
            q = rzb.slab(rzb.rot(P, (x, y, (z0 + z1) / 2), rz=ya), (a, b, (z1 - z0) / 2), min(a, b, (z1 - z0) / 2) * 0.35)
            f = q if f is None else rzb.smin(f, q, 0.4)
        # (upright joints: the beds' faces broken into columns)
        an = np.arctan2(P[..., 1], P[..., 0])
        return f - (0.05 * min(w, d)) * bay(an * 4.0 + 1.5 * rzb.noise(P, 0.10, seed), 1.0) * (0 if small else np.clip(np.hypot(P[..., 0], P[..., 1]) / (0.3 * w) - 0.6, 0, 1)) + (0.42 if small else 0.8) * rzb.noise(P, 0.42 if small else 0.22, seed)
    ex, ey = w * 0.56 + abs(lean[0]) + 0.8, d * 0.56 + abs(lean[1]) + 0.8
    lo, hi = (-ex, -ey, -1.7), (ex, ey, h + 1.4)
    step = max(max(w, d) / 26, h / 70, 0.42)
    m2 = {'skala': 'skala2', 'skala2': 'skala', 'skala3': 'skala'}.get(m, m)
    zones = [] if small or m[:2] == 'c_' else [(m2, lambda P: np.cos(P[:, 2] * 0.24 + 0.8 * rzb.noise(P, 0.10, seed)) + 0.35)]
    sh = rzb.Shape(fn, lo, hi, step, 440 if h > 40 else 220 if h > 20 else 100)
    v, f, mats = rzb.paint(sh.v, sh.f, zones, m)
    with place(c):
        put(mats, v, f)
        if snow:
            sv, sf = rzb.snow(fn, lo, (hi[0], hi[1], hi[2] + 1.6), step, 190 if h > 40 else 90 if h > 20 else 44, 1.6, 0.85, (), 0.6, 0.25, seed, 6.0)
            put('snieg', sv, sf)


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


# ---------------------------------------------------------------- sculpted pieces (v02: ../rzezba.py)
def faces(m, polys, hint=None):
    """Open surface from point loops; hint (Vector or f(centroid)->Vector) says which side the normal faces."""
    b = bmesh.new()
    for p in polys:
        vs = [b.verts.new(Vector(q)) for q in p]
        try:
            f = b.faces.new(vs)
        except ValueError:
            continue
        f.normal_update()
        if hint is not None:
            c = f.calc_center_median()
            h = hint(c) if callable(hint) else Vector(hint)
            if f.normal.dot(h) < 0:
                f.normal_flip()
    merge(b, m)


def put(m, v, f, smooth=True):
    """a sculpted mesh (arrays) in the current frame; m: a material or a list, one per triangle"""
    if len(f) == 0:
        return
    ms = np.array([m] * len(f) if isinstance(m, str) else m)
    for mm in sorted(set(ms.tolist())):
        b = bmesh.new()
        vs = {}
        for t in f[ms == mm]:
            q = []
            for i in t:
                if i not in vs:
                    vs[i] = b.verts.new(Vector(v[i]))
                q.append(vs[i])
            try:
                b.faces.new(q).smooth = smooth
            except ValueError:
                pass
        merge(b, mm)


def curve(pts, k):
    """k points along the Catmull-Rom curve through pts, evenly by length"""
    P = [np.array(p, float) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for j in range(12):
            t = j / 12
            a, b, c, d = P[i - 1:i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(out, out[1:])])])
    return [tuple(np.array([np.interp(q, L, [o[x] for o in out]) for x in range(3)])) for q in np.linspace(0, L[-1], k)]


def ribbon(m, line, w):
    """a crack: a tapering dark strip lying on a surface; line: (point, normal) pairs"""
    L, Rr = [], []
    for i, (q, n) in enumerate(line):
        a = line[max(0, i - 1)][0]
        b = line[min(len(line) - 1, i + 1)][0]
        s = (b - a).normalized().cross(n).normalized() * w * (0.0 if i in (0, len(line) - 1) else 1 - 0.6 * i / len(line))
        L.append(tuple(q + s + n * 0.03))
        Rr.append(tuple(q - s + n * 0.03))
    for i in range(len(line) - 1):
        nm = line[i][1]
        polys = [[L[i], L[i + 1], Rr[i + 1], Rr[i]]]
        if i == 0:
            polys = [[L[0], L[1], Rr[1]]]
        elif i == len(line) - 2:
            polys = [[L[i], L[i + 1], Rr[i]]]
        faces(m, polys, tuple(nm))


def crack(tree, pts, w, seed=0, m='oczodol', wob=0.35):
    """a crack running over a surface near the given points (snapped on to `tree`)"""
    rr = random.Random(seed)
    line = []
    dense = curve(pts, max(5, len(pts) * 3))
    for i, p in enumerate(dense):
        q = Vector(p) + (Vector([rr.uniform(-wob, wob) for _ in range(3)]) if 0 < i < len(dense) - 1 else Vector())
        h = tree.find_nearest(q)
        n = h[1]
        if n.dot(h[0] - Vector((0, 1.5, 5))) < 0:
            n = -n
        line.append((h[0], n))
    ribbon(m, line, w)


def cone_down(m, c, r, L, n=5):
    b = bmesh.new()
    top = [b.verts.new(Vector((c[0] + r * math.cos(6.2832 * i / n), c[1] + r * math.sin(6.2832 * i / n), c[2]))) for i in range(n)]
    tip = b.verts.new(Vector((c[0], c[1], c[2] - L)))
    for i in range(n):
        b.faces.new([top[(i + 1) % n], top[i], tip]).smooth = True
    merge(b, m)


class mirrored:
    """the frame of the giant of side s: its middle at the plan point, local +x away from the road"""

    def __init__(self, s, c=(0, 0, 0)):
        self.M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s, 1, 1, 1))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def sym(P, e=0.01):
    return np.stack([np.sqrt(P[..., 0] ** 2 + e), P[..., 1], P[..., 2]], -1)


def column(P, prof, y0=0.0):
    """an upright form of elliptic sections: prof = (z, rx, ry) rows"""
    z = P[..., 2]
    zs = [q[0] for q in prof]
    a, b = np.interp(z, zs, [q[1] for q in prof]), np.interp(z, zs, [q[2] for q in prof])
    k = np.sqrt((P[..., 0] / a) ** 2 + ((P[..., 1] - y0) / b) ** 2)
    return np.maximum((k - 1) * np.minimum(a, b) * 0.9, np.maximum(zs[0] - z, z - zs[-1]))


def bay(x, sharp=1.0):
    """carved folds: rounded ridges with sharp valleys, -1 (valley) .. 0"""
    return -(1 - np.abs(np.sin(x))) ** sharp


# the giant's head: origin under the chin, the face to -y
def head_parts(P):
    S = sym(P)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    face = rzb.ball(P, (0, -0.1, 5.6), (3.35, 3.4, 3.9))
    face = rzb.smin(face, rzb.ball(P, (0, -0.9, 2.5), (2.8, 2.8, 2.7)), 0.9)
    face = rzb.smin(face, rzb.ball(S, (1.9, -2.55, 3.75), (1.15, 1.05, 0.8)), 0.6)                       # cheekbones
    face = rzb.smin(face, rzb.chain(S, [(0.15, -3.75, 5.1), (1.6, -3.85, 5.75), (3.2, -2.3, 5.9)], [0.62, 0.72, 0.5], 0.2), 0.35)
    face = rzb.cut(face, rzb.ball(S, (1.45, -4.1, 4.5), (1.0, 1.25, 0.6)), 0.2)                           # the eyes' hollows
    face = rzb.smin(face, rzb.ball(S, (1.42, -2.85, 4.42), (0.75, 0.55, 0.5)), 0.12)
    nose = rzb.smin(rzb.cone(P, (0, -3.75, 5.0), (0, -4.75, 3.1), 0.42, 0.68), rzb.ball(S, (0.6, -4.2, 2.95), (0.5, 0.6, 0.42)), 0.3)
    face = rzb.smin(face, nose, 0.25)
    face = rzb.smin(face, rzb.ball(S, (3.4, 0.0, 4.0), (0.45, 0.9, 1.25)), 0.25)                          # ears
    b = rzb.chain(P, [(0, -2.6, 1.2), (0, -3.4, -2.2), (0, -3.5, -5.8), (0, -3.2, -9.0)], [2.75, 2.5, 1.75, 0.35], 0.6)
    b = rzb.smax(b, np.abs(y + 3.2) - 1.75, 0.8)
    b = b - 0.30 * bay(x * 1.9 + 0.5 * np.sin(z * 0.7), 0.8)
    b = rzb.smin(b, rzb.chain(S, [(3.15, -0.6, 4.6), (3.0, -1.6, 2.2), (2.2, -2.9, 0.2)], [0.45, 0.85, 1.0], 0.3), 0.5)  # whiskers
    mo = rzb.chain(S, [(0.25, -4.35, 2.35), (1.5, -4.35, 1.95), (2.5, -3.9, 0.7), (2.75, -4.0, -1.2)], [0.5, 0.62, 0.55, 0.12], 0.2)
    b = rzb.smin(b, mo - 0.08 * bay(z * 3.0 + x * 1.2), 0.12)
    b = rzb.cut(b, rzb.cone(P, (-0.9, -4.6, 1.45), (0.9, -4.6, 1.45), 0.3, 0.3), 0.15)
    band = rzb.ball(P, (0, -3.35, -4.6), (2.45, 2.15, 1.0))
    band = np.maximum(band, np.abs(z + 4.6) - 0.62)
    hair = rzb.ball(P, (0, 0.9, 5.2), (3.75, 3.3, 4.1))
    hair = np.maximum(hair, -(y + 0.55 - 0.32 * np.maximum(z - 6.6, 0) * 3.0))
    hair = rzb.smin(hair, rzb.chain(S, [(3.2, 0.4, 5.0), (3.3, 0.2, 1.6), (2.9, -0.2, -1.8)], [0.8, 0.95, 0.4], 0.4), 0.5)
    hair = rzb.smin(hair, rzb.chain(P, [(0, 2.8, 4.0), (0, 3.9, 0.0), (0, 5.0, -3.0)], [3.1, 2.5, 1.5], 0.6), 0.8)
    hair = hair - 0.26 * bay(x * 2.2 + 0.4 * np.sin(z * 0.8), 0.8)
    # the braid down the back, plait after plait
    t = np.clip((-2.6 - z) / 11.0, 0, 1)
    yb = 5.2 + 1.4 * t
    w = (1.75 - 0.75 * t) * (0.82 + 0.24 * np.abs(np.sin(z * 1.35)))
    br = np.sqrt((x / 1.0) ** 2 + ((y - yb) / 0.8) ** 2) - w
    br = np.maximum(br - 0.16 * bay((z + np.abs(x) * 1.1) * 2.7, 0.9), np.maximum(-13.4 - z, z + 1.8))
    hair = rzb.smin(hair, br, 0.4)
    tie = np.maximum(np.sqrt(x ** 2 + ((y - 6.5) / 0.8) ** 2) - 1.45, np.abs(z + 12.1) - 0.5)
    crown = np.maximum(column(P, [(6.35, 3.95, 4.0), (7.75, 3.8, 3.85)], 0.05), -column(P, [(6.0, 3.3, 3.3), (8.0, 3.2, 3.2)], 0.05))
    crown = np.minimum(crown, np.maximum(rzb.ball(P, (0, -3.9, 7.4), (1.0, 0.75, 1.35)), -7.0 + 0 * z))
    return face, np.minimum(b, 9e9), hair, np.minimum(np.minimum(band, tie), crown)


def head_field(P):
    a, b, c, d = head_parts(P)
    return np.minimum(rzb.smin(rzb.smin(a, b, 0.12), c, 0.12), d) + 0.05 * rzb.noise(P, 1.3, 4)


# the giant's body: local x away from the road, y back, z over the plate; the arms and the hammer with it
def cloak(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    a = np.arctan2(x, y - 0.5)
    t = np.clip((34.0 - z) / 31.0, 0, 1)
    f = column(P, [(3.05, 9.2, 6.4), (12.0, 8.7, 6.0), (24.0, 8.3, 5.5), (31.0, 8.6, 5.3), (35.5, 7.4, 4.4)], 0.5)
    f = f - (0.35 + 1.5 * t ** 0.8) * bay(a * 5.5 + 0.35 * np.sin(z * 0.22) + 0.6, 0.85)
    return np.maximum(f, -(y - 0.9 - 0.10 * (34 - z) * 0.35))


def collar(P, seed=0):
    """the fur over the shoulders: tufts in two rows"""
    a = np.arctan2(P[..., 0], P[..., 1] - 0.4)
    z = P[..., 2]
    g = np.maximum(column(P, [(29.4, 10.6, 6.6), (32.0, 11.0, 6.4), (35.4, 8.0, 5.0), (37.2, 3.6, 3.4)], 0.4), 0)
    f = column(P, [(29.2, 10.3, 6.4), (32.2, 11.1, 6.3), (35.6, 8.2, 4.9), (37.6, 3.2, 3.2)], 0.4) + 0 * g
    hem = 30.6 + 1.25 * np.abs(np.sin(a * 7.0)) + 0.5 * np.sin(a * 3 + seed)
    f = f - 0.55 * bay(a * 7.0, 0.8) + 0.35 * bay((z - 0.8 * np.abs(np.sin(a * 7.0))) * 1.5, 1.4)
    return np.maximum(f, (hem - z) * 0.75)


def shield(P):
    Q = rzb.rot(P, (0, 7.6, 17.2), rx=-0.10)
    r = np.sqrt(Q[..., 0] ** 2 + Q[..., 2] ** 2)
    plate = np.maximum(r - 5.6, np.abs(Q[..., 1] - (0.9 - 0.035 * r * r)) - 0.5)
    rim = np.sqrt((r - 5.5) ** 2 + (Q[..., 1] - 0.1) ** 2) - 0.62
    boss = rzb.ball(Q, (0, 1.2, 0), (1.45, 1.3, 1.45))
    ring = np.sqrt((r - 2.55) ** 2 + (Q[..., 1] - 1.15) ** 2) - 0.28
    return np.minimum(plate, np.minimum(ring, boss)), rim


def body_parts(P):
    S = sym(P)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    a = np.arctan2(x, -(y - 0.2))
    t = np.clip((21.0 - z) / 18.0, 0, 1)
    robe = column(P, [(2.9, 8.3, 6.0), (8.0, 7.5, 5.3), (21.5, 6.6, 4.4)], 0.2)
    robe = robe - (0.15 + 0.75 * t) * bay(a * 6.0 + 0.5 * np.sin(z * 0.25), 0.7)
    panel = np.maximum(np.maximum(np.abs(x) - 2.75, np.abs(y + 5.35 + 0.05 * (12 - z)) - 0.75), np.abs(z - 12.6) - 8.6)
    feet = rzb.ball(rzb.rot(S, (3.5, -6.1, 3.0), rz=0.12), (0, 0, 0.5), (1.95, 3.4, 2.1))
    feet = np.maximum(feet, 2.9 - z)
    torso = rzb.ball(P, (0, 0.2, 25.6), (6.6, 4.5, 6.2))
    torso = rzb.smin(torso, rzb.ball(S, (3.1, -0.7, 30.6), (4.7, 4.5, 4.2)), 0.9)
    torso = rzb.smin(torso, rzb.cone(S, (0, 0.3, 36.8), (7.2, 0.3, 34.2), 2.9, 2.2), 1.2)
    torso = rzb.smin(torso, rzb.ball(S, (8.4, 0.3, 33.3), (3.3, 3.4, 3.3)), 1.0)
    # the arm holding the lintel, the arm on the hammer
    up = rzb.chain(P, [(-8.4, 0.2, 33.6), (-12.6, -0.7, 39.6)], [2.7, 2.15])
    up = rzb.smin(up, rzb.ball(P, (-10.2, -0.9, 37.0), (2.4, 2.4, 2.9)), 0.8)
    up = rzb.smin(up, rzb.chain(P, [(-12.6, -0.7, 39.6), (-11.9, -0.8, 42.4), (-10.3, -0.7, 46.4)], [2.1, 2.35, 1.6], 0.5), 0.5)
    hand = rzb.slab(P - np.array([-10.15, -0.7, 47.2]), (2.0, 1.7, 1.05), 0.5)
    fing = np.minimum.reduce([rzb.chain(P, [(q, -2.2, 47.4), (q, -3.75, 48.3), (q, -3.8, 49.7)], [0.55, 0.5, 0.42]) for q in (-11.6, -10.65, -9.7, -8.8)])
    up = rzb.smin(up, np.minimum(hand, fing), 0.3)
    dn = rzb.chain(P, [(8.4, 0.2, 33.3), (11.5, -1.2, 26.4)], [2.7, 2.2])
    dn = rzb.smin(dn, rzb.ball(P, (10.4, -1.1, 30.2), (2.4, 2.4, 2.9)), 0.8)
    dn = rzb.smin(dn, rzb.chain(P, [(11.5, -1.2, 26.4), (11.7, -2.6, 24.4), (11.6, -4.6, 21.8)], [2.1, 2.3, 1.6], 0.5), 0.5)
    dn = rzb.smin(dn, rzb.slab(P - np.array([11.6, -5.0, 20.9]), (1.9, 1.9, 1.0), 0.7), 0.5)
    dn = np.minimum(dn, np.minimum.reduce([rzb.chain(P, [(q, -6.3, 21.0), (q, -6.9, 19.9), (q, -6.6, 18.9)], [0.52, 0.5, 0.42]) for q in (10.4, 11.25, 12.1, 12.9)]))
    skin = rzb.smin(torso, np.minimum(up, dn), 0.5)
    belt = np.maximum(column(P, [(20.5, 7.5, 5.2), (23.3, 7.3, 5.1)], 0.3), 0 * z - 9)
    belt = np.minimum(belt, rzb.ball(P, (0, -4.9, 21.9), (1.9, 0.9, 1.9)))

    def ringed(p, q, r, half):
        """a bracer round the bone p-q"""
        p, q = np.array(p), np.array(q)
        u = (q - p) / np.linalg.norm(q - p)
        d = P - (p + q) / 2
        h = d @ u
        return np.maximum(np.sqrt(np.maximum((d * d).sum(-1) - h * h, 0)) - r, np.abs(h) - half)
    gold = np.minimum(ringed((-11.6, -0.8, 43.1), (-10.8, -0.75, 45.2), 2.35, 0.95), ringed((11.7, -3.2, 23.6), (11.65, -4.0, 22.6), 2.4, 0.85))
    gold = np.minimum(gold, np.minimum(ringed((-9.8, -0.1, 35.6), (-10.4, -0.2, 36.5), 2.85, 0.4), ringed((9.5, -0.25, 30.9), (9.9, -0.4, 30.0), 2.85, 0.4)))
    ham = np.maximum(np.sqrt((x - 11.6) ** 2 + (y + 5.1) ** 2) - 1.25, np.maximum(8.0 - z, z - 20.4))
    return robe, panel, feet, skin, np.minimum(belt, gold), ham


def body_field(P, seed=0):
    robe, panel, feet, skin, belt, ham = body_parts(P)
    sp, rim = shield(P)
    f = rzb.smin(np.minimum(np.minimum(robe, panel), feet), skin, 0.2)
    f = np.minimum(np.minimum(f, belt), np.minimum(cloak(P), ham))
    f = np.minimum(f, np.minimum(collar(P), np.minimum(sp, rim)))
    if seed:   # the weather's bites: a slab gone from the cloak's hem, a chip off the shoulder
        for (c, r) in (((7.5, 8.0, 5.0), 3.2), ((-6.0, 8.2, 14.0), 1.7), ((-9.8, 3.0, 34.5), 1.5)) if seed == 1 else (((-7.8, 7.6, 7.5), 2.8), ((10.8, 3.4, 33.6), 1.8)):
            f = rzb.cut(f, rzb.ball(P, c, r) + 0.5 * rzb.noise(P, 1.1, 7), 0.15)
    return f + 0.07 * rzb.noise(P, 0.9, 5)


SHAPES = {}


def shape(key, fn, lo, hi, step, tris, zones=(), base='granit'):
    if key not in SHAPES:
        sh = rzb.Shape(fn, lo, hi, step, tris)
        SHAPES[key] = (sh,) + rzb.paint(sh.v, sh.f, zones, base)
    return SHAPES[key]


def head(c, k=1.0, rz=0.0, rx=0.0, ry=0.0, cap=True, tris=1000, key='glowa'):
    """a giant's head, sculpted: origin under the chin, the face to -y"""
    zones = [('granit2', lambda P: np.minimum(head_parts(P)[1], head_parts(P)[2]) - 0.1 - np.maximum(0, 0.06 - (head_parts(P)[0] + 9) * 0)),
             ('twarz', lambda P: np.maximum(head_parts(P)[0] - 0.1, 0.16 - np.minimum(head_parts(P)[1], head_parts(P)[2]))),
             ('granit3', lambda P: head_parts(P)[3] - 0.12),
             ('oczy', lambda P: np.maximum(rzb.ball(sym(P), (1.45, -3.75, 4.42), (1.0, 0.95, 0.42)), -3.62 - P[:, 1]))]
    sh, v, f, mats = shape(key, head_field, (-5, -6.4, -13.8), (5, 8.6, 10), 0.3, tris, zones, 'twarz')
    with place(c, rz=rz, rx=rx, ry=ry), scaled(k):
        put(mats, v, f)
        if cap:
            for q, L in (((0.0, -3.5, -9.1), 2.2), ((0.9, -3.9, -7.0), 1.5), ((-1.0, -3.9, -6.6), 1.8), ((2.3, -3.9, -0.8), 1.1), ((-2.4, -3.9, -0.8), 1.4),
                         ((0.5, -4.7, 2.5), 0.8)):
                icicle(q, L, 0.26)
            sv, sf = rzb.snow(head_field, (-5, -5, 2.0), (5, 5, 11.4), 0.34, 220, 1.0, 0.55, (), 5.9, 0.1, 3)
            put('snieg', sv, sf)


def giant(s, seed):
    """One colossal giant carved from the cliff, facing the approach (-Y): local +x points away from the road. The inner
    arm holds up its half of the broken lintel, the outer hand rests on a great stone hammer; on the back a cloak in deep
    folds under a fur collar, the braid and a round shield (v02: the way from the Frost Peaks meets the backs first)."""
    rr = random.Random(seed)
    k = 1 if s < 0 else 2
    zones = [('granit2', lambda P: np.minimum(cloak(P), body_parts(P)[5]) - 0.15),
             ('granit2', lambda P: collar(P) - 0.15),
             ('granit3', lambda P: np.minimum(body_parts(P)[4], np.minimum(shield(P)[1], body_parts(P)[1])) - 0.13),
             ('granit', lambda P: shield(P)[0] - 0.12)]
    with mirrored(s, (s * GX, 0, 0)):
        # plinth carved out of the cliff's foot, two steps, dressed corners and a carved band
        hull('granit2', [(x, y, z) for x in (-9.0, 17.0) for y in (-12.0, 9.0) for z in (-0.6, 2.0)])
        hull('granit3', [(x, y, z) for x in (-8.2, 16.0) for y in (-11.2, 8.0) for z in (2.0, 3.0)])
        for (xa, ya, xb, yb, nx, ny) in ((-8.4, -12.0, 16.4, -12.0, 0, -1), (-8.4, 9.0, 16.4, 9.0, 0, 1), (-9.0, -11.4, -9.0, 8.4, -1, 0)):
            n = 9 if nx == 0 else 7
            for i in range(n):
                t = (i + 0.5) / n
                q = (xa + (xb - xa) * t + nx * 0.05, ya + (yb - ya) * t + ny * 0.05, 0.95)
                L = (abs(xb - xa) + abs(yb - ya)) / n
                if rr.random() < 0.12:
                    continue
                box('rzezba' if i % 2 else 'granit', q, (L * 0.62 if nx == 0 else 0.34, 0.34 if nx == 0 else L * 0.62, 0.95), (0, 0, 0))
        icicle_row((-7.8, -11.6, 2.0), (15.6, -11.6, 2.0), 8, seed + 1, 1.3, 0.22)
        icicle_row((-7.8, 8.5, 2.0), (15.6, 8.5, 2.0), 8, seed + 2, 1.5, 0.22)
        fld = (lambda P: body_field(P, k))
        sh, v, f, mats = shape('cialo%d' % k, fld, (-15.4, -10, 2.8), (15.4, 10.2, 50.6), 0.45, 2200, zones)
        put(mats, v, f)
        tree = sh.bvh()
        # cracks through the stone
        for j, (pts, w) in enumerate((([(3.0, -4, 32), (4.5, -4, 29), (3.8, -4, 26), (5.4, -4, 24)], 0.16), ([(-7, 7, 26), (-5.5, 7, 22), (-6.4, 7, 17)], 0.2),
                                      ([(5.5, 8, 12), (4.8, 8, 8), (6.2, 8, 4)], 0.18), ([(-4, -6, 14), (-5, -6, 9), (-4.4, -6, 5)], 0.16))[k - 1::1]):
            crack(tree, pts, w, seed + 40 + j, 'rzezba', 0.3)
        sv, sf = rzb.snow(fld, (-15, -9.6, 3.6), (15, 10.0, 49.0), 0.5, 520, 1.25, 0.72, [tree], 3.4, 0.2, 9 + k)
        put('snieg', sv, sf)
        # the carved panel down the robe's front, the belt's marks, the shield's zigzag
        with place((0, -6.45, 12.4), rx=0.05):
            for j in range(5):
                up = 1
                for dx in (-1, 1):
                    box('rzezba', (dx * 0.78, 0, 6.2 - j * 3.1), (0.42, 0.34, 2.3), (0, dx * up * 0.72, 0))
                box('rzezba', (0, 0, 4.7 - j * 3.1), (0.62, 0.34, 0.62), (0, 0.785, 0))
        for gx in (-5.2, -3.4, 3.4, 5.2):
            yb = 0.3 - 5.1 * math.sqrt(max(0, 1 - (gx / 7.45) ** 2))
            box('rzezba', (gx, yb - 0.02, 21.9), (0.75, 0.34, 0.75), (0, 0.785, 0))
        for j in range(12):
            a0, a1 = 2 * math.pi * j / 12, 2 * math.pi * (j + 0.5) / 12
            for (a, r0, r1) in ((a0, 3.35, 4.6), ):
                pass
            q0 = [(r * math.cos(a), 7.6 + 0.9 - 0.035 * r * r + 0.55, 17.2 + r * math.sin(a)) for (r, a) in ((3.4, a0), (4.65, a1))]
            q1 = [(r * math.cos(a), 7.6 + 0.9 - 0.035 * r * r + 0.55, 17.2 + r * math.sin(a)) for (r, a) in ((4.65, a1), (3.4, a0 + 2 * math.pi / 12))]
            for q in (q0, q1):
                a, b = [Vector((p[0], p[1] + (p[2] - 17.2) * 0.10, p[2])) for p in q]
                beam('rzezba', tuple(a), tuple(b), 0.3, 0.3)
        icicles(tree, [(-9 + i * 1.5, 6.6 - 0.05 * abs(i - 6) ** 2, 27.5) for i in range(13)], seed + 60, 0.8, 2.6, 0.28)
        icicles(tree, [(-13.6 + i * 0.8, -0.6, 36.0) for i in range(4)] + [(10.0 + i * 0.7, -1.5, 22.0) for i in range(4)], seed + 61, 0.8, 2.2, 0.25)
        # the great hammer, head down on the plinth
        cyl('granit3', (11.6, -5.1, 8.2), 1.9, 1.3, 8, 1.6)
        hb = []
        for y, sc_ in ((-10.6, 0.82), (-10.0, 1.0), (0.0, 1.0), (0.6, 0.82)):
            hb += [(11.6 + dx * sc_, y, z) for dx in (-2.8, 2.8) for z in (3.0 + (1 - sc_) * 1.6, 8.4 - (1 - sc_) * 1.6)]
        hull('granit2', hb)
        for yb in (-8.6, -1.4):
            hull('granit3', [(11.6 + dx, yb + dy, z) for dx in (-2.98, 2.98) for dy in (-0.5, 0.5) for z in (2.95, 8.58)])
        for sx in (-1, 1):
            for dz in (-1, 1):
                beam('rzezba', (11.6 + sx * 2.8, -6.9, 5.7 - dz * 1.1), (11.6 + sx * 2.8, -5.0, 5.7 + dz * 1.1), 0.3, 0.4) if dz > 0 else None
            beam('rzezba', (11.6 + sx * 2.8, -5.0, 6.8), (11.6 + sx * 2.8, -3.1, 4.6), 0.3, 0.4)
        snow_pad((11.6, -7.2, 8.5), 2.4, 2.8, 0.7, seed + 11)
        for (x, y, rx, ry, h) in ((11.0, 5.0, 4.5, 2.6, 1.2), (-6.0, -8.8, 2.0, 2.2, 0.8), (0.0, -10.2, 3.4, 1.1, 0.6), (-5.0, 7.0, 3.4, 1.2, 0.8)):
            snow_pad((x, y, 3.0), rx, ry, h, seed + 12 + int(x))
    global G
    G = 'glowy'   # (a mesh of its own: the giants stay under 5k triangles)
    head((s * GX, -0.35, 36.4), 1.1, rz=-s * 0.16, rx=0.10)


def icicles(tree, pts, seed, lo=0.8, hi=2.6, r=0.2, m='lod'):
    """icicles from the undersides over the given points (rays up)"""
    rr = random.Random(seed)
    for (x, y, z) in pts:
        h = tree.ray_cast(Vector((x, y, z)), Vector((0, 0, 1)))
        if h[0] is None or h[3] > 9:
            continue
        cone_down(m, tuple(h[0] + Vector((0, 0, 0.2))), r * rr.uniform(0.8, 1.3), rr.uniform(lo, hi))


BOWLS = [(-10.6, -15.6, 0.0), (10.6, -15.6, 0.0), (-10.4, 14.6, 0.0), (10.4, 14.6, 0.0), (36.6, 33.4, 3.2), (36.6, 48.6, 3.2)]


def bowl(c, s=1.0, seed=0):
    """a big stone fire bowl: a footed pedestal with a carved ring, the bowl's thick lip, coals and tall flames"""
    x, y, z = c
    cyl('bruk2', (x, y, z - 0.3), 1.9 * s, 0.8 * s, 8, 1.75 * s)
    cyl('granit2', (x, y, z + 0.5 * s), 1.05 * s, 2.0 * s, 8, 0.85 * s)
    cyl('granit3', (x, y, z + 1.3 * s), 1.2 * s, 0.4 * s, 6)
    cyl('granit2', (x, y, z + 2.4 * s), 1.0 * s, 1.5 * s, 10, 2.35 * s)
    cyl('granit3', (x, y, z + 3.8 * s), 2.5 * s, 0.55 * s, 10, 2.45 * s)
    for i in range(4):
        a = 2 * math.pi * (i + 0.5) / 4
        box('rzezba', (x + math.cos(a) * 2.42 * s, y + math.sin(a) * 2.42 * s, z + 4.07 * s), (0.34 * s, 0.9 * s, 0.34 * s), (0, 0, a))
    cyl('zar', (x, y, z + 4.2 * s), 1.95 * s, 0.35 * s, 8, 1.5 * s)
    rr = random.Random(seed)
    for k, (dx, dy, h, r) in enumerate(((0, 0, 4.6, 0.95), (0.85, 0.3, 3.0, 0.62), (-0.75, 0.45, 3.4, 0.62), (0.1, -0.85, 2.6, 0.58), (-0.55, -0.6, 2.2, 0.5))):
        lean = rr.uniform(-0.3, 0.3)
        hull('ogien' if k % 2 == 0 else 'zar', [(x + (dx + r * math.cos(a)) * s, y + (dy + r * math.sin(a)) * s, z + (4.4 + h * 0.3) * s) for a in
                                               [i * 1.2566 + k for i in range(5)]] +
             [(x + dx * 0.9 * s, y + dy * 0.9 * s, z + 4.3 * s), (x + (dx * 0.6 + lean) * s, y + dy * 0.6 * s, z + (4.4 + h) * s)])
    LIGHTS.append((tuple(XF @ Vector((x, y, z + 6.4 * s))), 2600 * s * s, (1.0, 0.55, 0.25)))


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
    glyph_band(g0, g1, -d - 0.12, (z0 + z1) / 2, 2.2, seed + 1, k=1.5)
    for zz in (z0 + 0.65, z1 - 0.65):
        hull('granit3', [(P(x, 0, 0)[0], y, z) for x in (-10.0, 16.5) for y in (d - 0.2, d + 0.25) for z in (zz - 0.3, zz + 0.3)])
    glyph_band(g0, g1, d + 0.12, (z0 + z1) / 2, 2.2, seed + 2, k=1.5)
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
    """A third giant further up the plateau, shattered at the knees: the stump of its robe on its plinth, the torso on its
    back in the snow, an arm, the head by the road (the pieces cut from the same sculpture)."""
    x0, y0 = -38.0, 40.0
    zones = [('granit2', lambda P: np.minimum(cloak(P), collar(P)) - 0.15),
             ('granit3', lambda P: np.minimum(body_parts(P)[4], body_parts(P)[1]) - 0.13)]

    def stump(P):
        jag = 10.2 + 1.6 * rzb.noise(P, 0.45, 12) + 1.1 * rzb.noise(P, 1.2, 5) - 0.35 * P[..., 0]
        return np.maximum(np.maximum(body_field(P), P[..., 2] - jag), np.abs(P[..., 0]) - 10.2)

    def trunk(P):
        jag = 21.4 + 1.1 * rzb.noise(P, 0.6, 6)
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        robe, panel, feet, skin, belt, ham = body_parts(P)
        f = np.minimum(np.minimum(skin, belt), np.minimum(np.minimum(cloak(P), robe), collar(P, 1)))
        f = np.maximum(f, np.maximum(jag - z, z - 36.6 - 0.5 * rzb.noise(P, 1.0, 3)))
        return np.maximum(f, np.maximum(-10.0 - x + 0.5 * rzb.noise(P, 1.0, 8), x - 11.2)) + 0.07 * rzb.noise(P, 0.9, 5)
    with place((x0, y0, 0), rz=0.25):
        hull('granit2', [(x, y, z) for x in (-10.0, 10.0) for y in (-9.0, 8.0) for z in (-0.6, 2.0)])
        hull('granit3', [(x, y, z) for x in (-9.2, 9.2) for y in (-8.2, 7.2) for z in (2.0, 3.0)])
        _, v, f, mats = shape('kikut', stump, (-10.6, -10, 2.8), (10.6, 10, 16.5), 0.45, 700, zones)
        put(mats, v, f)
        sv, sf = rzb.snow(stump, (-10.6, -9.8, 3.4), (10.6, 9.8, 17.5), 0.5, 220, 1.0, 0.6, (), 5.0, 0.2, 21)
        put('snieg', sv, sf)
        # broken hammer head beside the plinth
        hull('granit2', [(x, y, z) for x in (10.8, 15.0) for y in (-6.0, 3.6) for z in (-0.4, 3.8)])
        hull('granit3', [(x, y, z) for x in (10.65, 15.15) for y in (-4.9, -3.9) for z in (-0.4, 3.95)])
        snow_pad((12.9, -0.4, 3.7), 1.8, 3.4, 0.6, 305)
    for i, (x, y, sz) in enumerate(((-50.0, 30.0, 2.6), (-27.0, 33.0, 2.0), (-46.0, 54.0, 2.3), (-31.0, 51.0, 1.6),
                                    (-52.0, 44.0, 1.5))):
        rock('granit', (x, y, 0.3), (sz * 1.5, sz * 1.2, sz), 320 + i, 10, flat=0.35)
        snow_pad((x, y, sz * 0.55), sz * 0.9, sz * 0.8, 0.5, 330 + i)
    # its torso lies on its back, the belt to the plinth it fell from, the shoulders to the giants
    with place((-50.0, 20.0, 0.0), rz=1.2 + math.pi):
        sh, v, f, mats = shape('tulow', trunk, (-11.6, -6.6, 19.5), (11.6, 8.0, 38.4), 0.45, 560, zones)
        lay = (lambda q: np.stack([q[:, 2] - 28.6, -q[:, 0], 2.7 - q[:, 1]], 1))
        put(mats, lay(v), f)

        def lying(P):
            return trunk(np.stack([-P[..., 1], 2.7 - P[..., 2], P[..., 0] + 28.6], -1))
        sv, sf = rzb.snow(lying, (-9.4, -11.6, 1.0), (10, 11.6, 11.5), 0.5, 330, 1.1, 0.8, (), 2.4, 0.25, 22)
        put('snieg', sv, sf)
        snow_pad((-2.0, 9.5, 0.0), 6.0, 2.5, 1.4, 353)
        snow_pad((1.0, -10.5, 0.0), 6.5, 2.0, 1.1, 354)
    # the head by the road, sunk in the snow to the beard, gazing over the plaza
    _, v, f, mats = shape('glowa_zwalona', lambda P: np.maximum(head_field(P), -3.4 + 0.5 * rzb.noise(P, 0.9, 2) - P[..., 2]), (-5, -6.4, -4.6),
                          (5, 7.4, 10), 0.3, 1150,
                          [('granit2', lambda P: np.minimum(head_parts(P)[1], head_parts(P)[2]) - 0.1), ('granit3', lambda P: head_parts(P)[3] - 0.12),
                           ('oczy', lambda P: np.maximum(rzb.ball(sym(P), (1.45, -3.75, 4.42), (1.0, 0.95, 0.42)), -3.62 - P[:, 1]))], 'twarz')
    with place((-19.5, 24.0, 2.0), rz=2.35, rx=-0.22, ry=0.30), scaled(1.3):
        put(mats, v, f)
        sv, sf = rzb.snow(head_field, (-5, -5, 2.0), (5, 5, 11.4), 0.34, 170, 1.1, 0.6, (), 5.9, 0.15, 4)
        put('snieg', sv, sf)
    snow_pad((-16.6, 27.2, 0.0), 4.4, 3.4, 1.5, 340)
    snow_pad((-23.0, 21.0, 0.0), 5.0, 3.6, 2.0, 341)


# ---------------------------------------------------------------- cliffs, plateau, steps, bridge
def cliffs():
    for s in (-1, 1):
        def P(x, y):
            return (s * GX + s * x, y, 0.0)
        sd = 500 + (0 if s < 0 else 50)
        # (v02: the slab behind the giant, 58 high, is gone: only the quarry's stump it was cut from, so the backs show)
        crag('skala', P(9.0, 17.0), 20, 8, 6.5, sd + 1, lean=(0, 0.5), top=0.75)
        crag('skala2', P(25.5, 3.0), 17, 22, 57, sd + 2, lean=(-s * 1.0, 0), top=0.62)
        crag('skala', P(36.0, -6.0), 20, 22, 34, sd + 3, lean=(s * 2.0, 0), top=0.7)
        crag('skala3', P(36.0, 17.0), 20, 18, 24, sd + 4, top=0.7)
        crag('skala2', P(31.0, -21.0), 12, 10, 11, sd + 5, top=0.65)
        crag('skala', P(45.0, 6.0), 14, 16, 15, sd + 6, top=0.7)
        crag('skala3', P(20.0, 25.0), 10, 9, 10, sd + 7, top=0.6)
        crag('skala2', P(46.0, -24.0), 14, 12, 8, sd + 8, top=0.7)
        # drifts heaped against the crags' feet
        for i, (x, y, rx, ry) in enumerate(((14.0, -14.5, 5.0, 2.6), (30.0, -12.5, 6.0, 2.8), (14.0, 22.5, 4.5, 2.2),
                                            (36.0, 8.5, 4.0, 3.0), (42.0, -22.0, 4.0, 3.0))):
            p = P(x, y)
            snow_pad((p[0], p[1], 0.0), rx, ry, 1.6, sd + 20 + i)


PLAT = [(-6.0, -38.0), (-22.0, -38.5), (-40.0, -36.0), (-56.0, -38.0), (-63.0, -26.0), (-62.0, -4.0), (-65.0, 18.0),
        (-62.0, 40.0), (-64.0, 58.0), (-50.0, 66.0), (-24.0, 64.0), (-6.0, 66.0)]


DISC = (0.0, 41.0, 11.0)   # the plaza's paved ring: middle, radius


def medallion(rr):
    """the summit plaza's heart: a great paved disc of two rings of slabs round one stone, the giants' zigzag cut in it"""
    x0, y0, r0 = DISC
    for (ra, rb, n, m) in ((3.4, 6.7, 11, 'bruk'), (7.0, 11.0, 18, 'stopnie')):
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n + 0.02 * 5 / ra, 2 * math.pi * (i + 1) / n - 0.02 * 5 / ra
            if rr.random() < 0.08:
                continue
            k = rb * (1 if rr.random() < 0.8 else 0.93)
            h = rr.uniform(0.22, 0.36)
            hull(m if rr.random() < 0.7 else 'bruk2', [(x0 + r * math.cos(a), y0 + r * math.sin(a), z) for r in (ra, k) for a in (a0, (a0 + a1) / 2, a1) for z in (-0.2, h)])
            if ra > 5:
                for (u0, r_, u1, q_) in ((a0, 7.9, (a0 + a1) / 2, 9.9), ((a0 + a1) / 2, 9.9, a1, 7.9)):
                    beam('rzezba', (x0 + r_ * math.cos(u0), y0 + r_ * math.sin(u0), h), (x0 + q_ * math.cos(u1), y0 + q_ * math.sin(u1), h), 0.1, 0.34)
    cyl('granit3', (x0, y0, -0.2), 3.1, 0.6, 12)
    for i in range(20):   # a spiral
        a, b = 0.55 * i, 0.55 * (i + 1)
        beam('rzezba', (x0 + (0.3 + 0.115 * i) * math.cos(a), y0 + (0.3 + 0.115 * i) * math.sin(a), 0.4),
             (x0 + (0.3 + 0.115 * (i + 1)) * math.cos(b), y0 + (0.3 + 0.115 * (i + 1)) * math.sin(b), 0.4), 0.1, 0.3)


def rim_stones():
    """the summit's dressed edge: [(x, y, width along, depth, height, yaw, standing stone)], open for the way"""
    rr = random.Random(77)
    out = []
    path = [(-63.5, 12.0), (-64.0, 22.0), (-61.5, 40.0), (-62.5, 56.0), (-50.0, 64.5), (-24.0, 62.8), (-13.5, 64.0)]
    for side in (-1, 1):
        pts = [Vector((x * -side, y)) for x, y in path]
        k = 0
        for a, b in zip(pts, pts[1:]):
            L = (b - a).length
            n = max(1, round(L / 4.4))
            for i in range(n):
                p = a.lerp(b, (i + 0.5) / n)
                yaw = math.atan2(b.y - a.y, b.x - a.x)
                k += 1
                if k % 4 == 2:
                    out.append((p.x, p.y, 2.6, 1.7, rr.uniform(6.5, 9.0), yaw + rr.uniform(-0.1, 0.1), True))
                elif rr.random() > 0.14:
                    out.append((p.x, p.y, L / n * rr.uniform(0.86, 0.97), 2.0, rr.choice((1.3, 1.9, 2.5, 2.7)), yaw + rr.uniform(-0.04, 0.04), False))
        e = pts[-1]
        out.append((e.x, e.y, 3.2, 2.4, 10.5, 0.0, True))   # the two gate stones by the way out
    return out


def rim():
    """a low wall of squared blocks round the summit's edge, a standing stone every few, snow on them"""
    rr = random.Random(78)
    for i, (x, y, w, d, h, yaw, tall) in enumerate(rim_stones()):
        with place((x, y, 0), rz=yaw):
            if tall:
                lx = rr.uniform(-0.25, 0.25)
                hull('granit' if i % 2 else 'granit2', [(sx * w / 2, sy * d / 2, -0.5) for sx in (-1, 1) for sy in (-1, 1)] +
                     [(sx * w * 0.44 + lx, sy * d * 0.42, h * 0.86 - 0.3 * sx) for sx in (-1, 1) for sy in (-1, 1)] + [(lx + 0.3, sy * 0.35, h) for sy in (-1, 1)])
                for sy in ((1, ) if 1 < abs(yaw) < 2 and x > 0 else (-1, 1) if h > 10 else (-1, )):   # (the side to the plaza)
                    for j in range(3):
                        z = h * 0.3 + j * h * 0.17
                        yy = sy * d * (0.5 - 0.07 * z / h)
                        for dx in (-1, 1):
                            box('rzezba', (lx * z / h + dx * 0.45, yy, z), (0.26, 0.26, 1.25), (0, dx * 0.78, 0))
                snow_pad((lx + 0.1, 0, h * 0.93), w * 0.36, d * 0.36, 0.6, 1300 + i, n=6)
            else:
                rows = 1 if h < 1.6 else 2
                for r in range(rows):
                    hh = h / rows
                    o = 0.12 * (r % 2)
                    hull(('bruk2', 'granit2', 'bruk')[(i + r) % 3], [(sx * (w / 2 - 0.05 - o * rr.random()), sy * (d / 2 - o), z) for sx in (-1, 1) for sy in (-1, 1)
                                                                  for z in (r * hh - (0.5 if r == 0 else 0), (r + 1) * hh - 0.06)])
                if i % 2:
                    snow_pad((0, 0, h - 0.1), w * 0.44, d * 0.44, 0.45, 1300 + i, n=7)
        if i % 3 == 0:
            snow_pad((x * 0.97, y * 0.97, 0), 2.6, 1.6, 0.9, 1400 + i, n=7)


def plateau():
    """The summit: a snowy rock table (top at 0, sides to -10) with the paved way, flat outcrops and drifts."""
    rr = random.Random(41)
    outline = PLAT + [(-x, y) for x, y in reversed(PLAT)]
    outline = [(x + (rr.uniform(-1.5, 1.5) if abs(x) > 8 else 0), y) for x, y in outline]
    top = [(x, y, 0.0) for x, y in outline]
    bot = [(x, y, -10.0) if abs(x) < 25 and y < -30 else (x * 1.06, y * 1.05 + 1.0, -10.0) for x, y in outline]
    poly('snieg', [(x * 0.965, y * 0.965 if y > 0 else y, z) for x, y, z in top])
    # (v02: the plate's edge slopes under the snow round it: no dark line across the way out)
    lip = [(x * 1.03, y * 1.03 if y > 0 else y, -0.9 if y > -30 else -0.2) for x, y, z in top]
    strip('snieg', [(x * 0.965, y * 0.965 if y > 0 else y, z) for x, y, z in top], lip)
    strip('skala', lip, bot)
    # flagstones of the old processional way, rows staggered (never a 4-way joint)
    y = -37.6
    row = 0
    medallion(rr)
    while y < 65.0:
        L = rr.uniform(2.6, 3.4)
        split = -1.6 if row % 2 else 1.7
        for xa, xb in ((-6.0, split - 0.12), (split + 0.12, 6.0)):
            if rr.random() < 0.07 or math.hypot(max(0, abs(xb + xa) / 2 - 2), y + L / 2 - DISC[1]) < DISC[2] + 1.2:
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
    for i, (x, y, rx, ry) in enumerate(((22.0, 46.0, 6.0, 4.0), (30.0, -30.0, 5.0, 3.5),
                                        (-44.0, -14.0, 6.5, 4.5), (52.0, 12.0, 5.0, 6.0), (-55.0, 22.0, 4.5, 6.0))):
        snow_pad((x, y, 0.0), rx, ry, 0.9, 620 + i, m='skala2', n=8)
    for i, (x, y, rx, ry, h) in enumerate(((-30.0, -28.0, 9.0, 5.0, 1.3), (40.0, 22.0, 8.0, 5.0, 1.4), (24.0, 57.0, 8.0, 3.6, 1.2),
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
    for (cx, cy) in ((x1 - 1.0, y0 + 1.0), (x1 - 1.0, y1 - 1.0)):   # corner stones
        hull('granit2', [(cx + sx * 1.3, cy + sy * 1.3, z) for sx in (-1, 1) for sy in (-1, 1) for z in (H - 0.6, H + 2.4)] + [(cx, cy, H + 4.0)])
        snow_pad((cx, cy, H + 3.0), 0.9, 0.9, 1.1, 60)


def bowls():
    for i, c in enumerate(BOWLS):
        bowl(c, 1.0 if c[2] == 0 else 0.8, 80 + i)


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
    for i, (x, y, h) in enumerate(((-44.0, -24.0, 13.0), (30.0, -30.0, 12.0), (-46.0, 10.0, 14.0), (27.5, 26.5, 11.0),
                                   (-28.0, 58.0, 12.0), (52.0, 60.0, 10.0))):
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
                lantern((x, py, top), 1.35)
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
             (57.0, 24.0, 14.0, 0.0), (24.0, 58.5, 11.0, 0.0), (-34.0, -34.0, 9.0, 0.0),
             (46.0, 58.0, 8.0, 0.0), (-50.0, 48.0, 9.0, 0.0), (60.0, 52.0, 10.0, 0.0),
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
            globals()['XF'] = XF @ Matrix.Scale(1 / 1.42, 4)   # 5 studs in the game's size
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-1.8, -43.0, 0.1, 0.0), (3.0, 61.0, 0.0, 3.1), (13.0, 47.0, 0.0, 2.0), (-1.0, 12.0, 0.3, 0.0)]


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
                nf.smooth = f.smooth
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
    for e in out.edges:   # sculpted (smooth) faces keep their hard edges
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < 0.6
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
    sc.render.resolution_percentage = int(arg('--pct', '100'))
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
    fill.data.energy = 2.0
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
        ((1.0, -57.0, 7.0), (0.0, 0.0, 24.5), 19, 'PERSP'),          # (1) over the bridge: the two giants
        ((2.5, 73.0, 8.0), (-1.0, 0.0, 17.5), 19, 'PERSP'),          # (2) from the Frost Peaks: the plaza, the backs
        ((25.0, 57.0, 7.0), (-17.0, 25.0, 6.0), 22, 'PERSP'),        # (3) the summit plaza, the fallen head
        ((64.0, 112.0, 84.0), (-2.0, 10.0, 6.0), 30, 'PERSP'),       # (4) from above
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),         # (5) top-down footprint (check only)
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
    G = 'krawedz'
    rim()
    G = 'misy'
    bowls()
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
    with open(os.path.join(HERE, 'stats.txt'), 'w') as f:
        f.write('tris=%d objects=%d\n' % (n, len(objs)))
        for o in objs:
            f.write('%s %d\n' % (o.name, tris([o])))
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
