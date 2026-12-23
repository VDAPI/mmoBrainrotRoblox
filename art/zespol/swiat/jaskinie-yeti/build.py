"""Jaskinie Yeti v01 (swiat.jaskinie-yeti): the Yeti Caves of Zbocza Yeti in Lodowe Szczyty (lvl 71-80).

A steep cliff of slate, blue ice and snow with a jagged crown and three cave mouths at three heights. In the middle,
on the ground, the ice grotto: a mouth 22 wide under a lip of huge icicles, a hall 26 deep with glowing blue ice walls.
A broad snow ramp climbs the bowl's east side to the first terrace (z 14) with the den (cave B); from it a broad
sloping ledge crosses the face over the grotto's lip to the high terrace (z 31) with the lookout cave (C). Pyramids of
giant snowballs and heaps of boulders lie ready to throw on both terraces and by the grotto. The yetis' home: nests of
fir branches and shaggy fur, stacked stones, clean old bones, giant footprints. By the gate, as a warning, an
expedition's torn tent and a sled crushed under a snowball, its lantern still faintly burning. A frozen waterfall with
its pool in the west, snow-laden firs, ice pillars (two of them the gate). In front a wide flat snow bowl (the plaza).

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). Origin = the bowl's middle at the snow's level. The cliff is
towards +Y, the way in through the gate of ice pillars in the west (-X, game: towards the Grotto road). One object
per element group (yeti_<group>) with its own material slots, object origin = bottom centre; the 1-stud marker cube
`world_yeti_caves_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--pct 50]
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
REF = 'world_yeti_caves_01'
PREFIX = 'yeti_'

PAL = {
    # slate of the cliff (cool), the dark of the caves
    'skala': '#66748C', 'skala2': '#7C8BA4', 'skala3': '#535F76', 'mrok': '#0A0E18', 'ciemny': '#252C3A',
    'kamien': '#7C828C', 'kamien2': '#5F6671',
    # snow (fresh, shaded, trampled) and ice
    'snieg': '#E4EAF1', 'snieg2': '#CBD6E4', 'slad': '#4F6A9C', 'sciezka': '#C2CCDA',
    'lod': '#A9D6EA', 'lod2': '#6EA7C4', 'lod3': '#3F7FA8',
    'lod_g': '#2C86C8', 'lod_g2': '#1D5F9E', 'lod_blask': '#7FE8FF',
    # snow-laden firs, branches, trunks
    'igly': '#24442F', 'igly2': '#2F5640', 'kora': '#3B2E26', 'galaz': '#5A4532',
    # shaggy fur, bones
    'futro': '#D9DCE0', 'futro2': '#AEB6C2', 'kosc': '#DCD0B4', 'kosc2': '#B8AA8C', 'oczodol': '#18161A', 'rog': '#5E5246',
    # the expedition: canvas, planks, rope, metal, the lantern
    'plotno': '#B5652F', 'plotno2': '#8E4A26', 'plotno3': '#D2B98A', 'drewno': '#6B4A30', 'deski': '#8A6644', 'metal': '#2B2B30',
    'lina': '#A8946C', 'ogien': '#FFB35C', 'koc': '#3A5276',
}
EMIT = {'lod_g': 0.55, 'lod_g2': 0.35, 'lod_blask': 2.4, 'ogien': 4.0}
ROUGH = {'lod': 0.2, 'lod2': 0.25, 'lod3': 0.25, 'lod_g': 0.18, 'lod_g2': 0.2, 'lod_blask': 0.2, 'snieg': 0.8, 'metal': 0.5}
METAL = {'metal': 0.5}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_rock': '#5C6880', 'c_rock2': '#4E5970', 'c_road': '#A7AFBC',
       'c_far': '#46506E', 'c_far2': '#3A4462', 'c_farsnow': '#CCD6E6', 'c_man': '#3C4560', 'c_man2': '#8E4A26',
       'c_yeti': '#E6E9EE', 'c_yeti2': '#BCC5D2', 'c_face': '#5F7FA6', 'c_eye': '#101318'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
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




# ---------------------------------------------------------------- the cliff's shape
MHW = 11.0                 # half width of the grotto's mouth
HALL_Y = 17.0              # back wall of the grotto's hall
T_B, T_C = 14.0, 31.0      # heights of the two terraces
CAVE_B = (38.5, 49.5)      # x range of the den's mouth on terrace B
CAVE_C = (-43.0, -32.5)    # x range of the lookout's mouth on terrace C


def path_z(x):
    """Walking height of the terraces: C in the west (31), the sloping ledge over the grotto, B in the east (14)."""
    if x >= 28:
        return T_B
    if x <= -20:
        return T_C
    return T_B + (28 - x) / 48.0 * (T_C - T_B)


def lip(x):
    """Small deterministic wave of the terraces' front edge."""
    return 0.9 * math.sin(x * 0.37) + 0.6 * math.sin(x * 0.83 + 1.3)


def wing(x):
    return (0.0038 if x > 0 else 0.0024) * x * x


def y_low(x, z):
    """Front of the lower mass: leaning back, its middle hollowed, the wings coming forward."""
    return -10.0 - wing(x) + 0.2 * z


def y_up(x, z):
    """Front of the upper mass, behind the terraces."""
    return 9.0 - wing(x) + 0.14 * max(0.0, z - path_z(x))


def arch(x, hw=MHW, jamb=11.0, rise=9.5):
    t = min(1.0, abs(x) / hw)
    return jamb + rise * math.cos(t * math.pi / 2) ** 0.75


def chunk(m, face, x0, x1, z0, z1, yb, seed, jit=1.2, zt=None, zb=None, bulge=1.5):
    """A faceted block of the cliff between x0..x1, z0..z1 (tops/bottoms per side with zt/zb), front on `face`."""
    rr = random.Random(seed)
    pts = []
    for i, x in enumerate((x0, x1)):
        zl = zb[i] if zb else z0
        zh = zt[i] if zt else z1
        for z in (zl, zh):
            pts.append((x + rr.uniform(-0.3, 0.3), face(x, z) + rr.uniform(-0.5, 0.7), z))
            pts.append((x, yb, z))
    zl, zh = min(zb) if zb else z0, max(zt) if zt else z1
    for _ in range(4):
        x = rr.uniform(x0 + 0.15 * (x1 - x0), x1 - 0.15 * (x1 - x0))
        t = rr.uniform(0.15, 0.85)
        zlo = zb[0] + (zb[1] - zb[0]) * (x - x0) / (x1 - x0) if zb else z0
        zhi = zt[0] + (zt[1] - zt[0]) * (x - x0) / (x1 - x0) if zt else z1
        z = zlo + (zhi - zlo) * t
        pts.append((x, face(x, z) - rr.uniform(0.3, bulge) * jit, z))
    hull(m, pts)


def stack(face, x0, x1, z0, tops, yb, seed, mats, hmin=6.5, hmax=11.0, bots=None, skirt=0.35):
    """A column of blocks from z0 (or the arch's bots) to the tops, snow on the steps between them."""
    global G
    rr = random.Random(seed)
    top = min(tops)
    z = max(bots) if bots else z0
    first = True
    sb = 0.0
    k = 0
    while True:
        h = rr.uniform(hmin, hmax)
        z1 = z + h
        last = z1 > top - 3.5
        dy = sb

        def f(x, zz, dy=dy):
            return face(x, zz) + dy
        ja, jb = rr.uniform(-1.0, 0.4), rr.uniform(-0.4, 1.0)
        if abs(x0 - MHW) < 1:       # the grotto's jambs stay straight
            ja = 0.0
        if abs(x1 + MHW) < 1:
            jb = 0.0
        chunk(mats[k % len(mats)], f, x0 + (0 if bots and first else ja), x1 + (0 if bots and first else jb), z - 0.3, z1, yb, seed * 7 + k,
              zt=tops if last else None, zb=bots if (bots and first) else None)
        if last:
            break
        nsb = rr.uniform(-0.8, 1.7)
        if nsb - sb > 0.5:
            snow_ledge(f, x0 + 0.3, x1 - 0.3, z1, seed + k)
        sb = nsb
        z = z1
        first = False
        k += 1


def snow_ledge(face, x0, x1, z, seed, t=0.7, deep=2.4):
    """A snow bolster lying on a step of the face, lipping over its edge."""
    global G
    rr = random.Random(seed + 900)
    old, G = G, 'snieg_polki'
    pts = []
    n = 3
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        y = face(x, z)
        e = 0.35 if i in (0, n) else 1.0
        pts += [(x, y - 0.7 * e - rr.uniform(0, 0.4), z - 0.35), (x, y - 0.2, z + t * e), (x, y + deep, z + t * e * 1.1), (x, y + deep, z - 0.3)]
    hull('snieg', pts)
    if rr.random() < 0.75:
        for i in range(rr.randrange(2, 5)):
            x = rr.uniform(x0 + 0.4, x1 - 0.4)
            icicle((x, face(x, z) - 0.6, z - 0.1), rr.uniform(1.0, 3.2), rr.uniform(0.18, 0.34))
    G = old


def icicle(p, ln, r=0.3, m='lod', n=3, rot=0.3):
    hull(m, [(p[0] + r * math.cos(2 * math.pi * k / n + rot), p[1] + r * math.sin(2 * math.pi * k / n + rot), p[2])
             for k in range(n)] + [(p[0], p[1], p[2] - ln)])


def peak(x, y, z0, z1, rx, ry, lean, seed, m, snow=0.5):
    """A jagged horn of the crown: a leaning faceted spike, its upper part wrapped in snow."""
    rr = random.Random(seed)
    n = 6
    base = [(x + rx * math.cos(a) * rr.uniform(0.85, 1.1), y + ry * math.sin(a) * rr.uniform(0.85, 1.1), z0)
            for a in [2 * math.pi * (i + 0.5) / n for i in range(n)]]
    ax, ay = x + lean[0], y + lean[1]
    top = [(ax + 0.13 * rx * math.cos(a), ay + 0.2 * ry * math.sin(a), z1 + rr.uniform(-0.8, 0.4)) for a in (0.4, 2.4, 4.5)]
    mid = [(p[0] * 0.42 + ax * 0.58 + rr.uniform(-0.5, 0.5), p[1] * 0.42 + ay * 0.58, z0 + (z1 - z0) * rr.uniform(0.45, 0.6)) for p in base]
    hull(m, base + mid + top)
    if snow:
        t0 = 1 - snow
        zc = z0 + (z1 - z0) * t0
        ring = [(p[0] * (1 - t0) * 1.02 + ax * t0, p[1] * (1 - t0) * 1.02 + ay * t0, zc + rr.uniform(-2.6, 1.6)) for p in base]
        ring = [(ax + (q[0] - ax) * 1.2, ay + (q[1] - ay) * 1.2, q[2]) for q in ring]
        hull('snieg', ring + [(ax + (t[0] - ax) * 1.7, ay + (t[1] - ay) * 1.7, t[2] + 0.7) for t in top]
             + [(ax, ay + 0.1, z1 + 1.1)])


def cliff():
    global G
    rock3 = ('skala', 'skala2', 'skala3')
    # ---- lower mass: under terrace C, beside and over the grotto, under terrace B
    G = 'skala_dol'
    for i, (a, b) in enumerate(((-51, -43), (-43, -35.5), (-35.5, -27.5), (-27.5, -19), (-19, -MHW - 0.4))):
        mats = rock3 if i % 2 else rock3[1:] + rock3[:1]
        stack(y_low, a, b, 0.0, (path_z(a) - 0.6, path_z(b) - 0.6), 14.0 if i < 4 else 18.0, 11 + i, mats)
    for i, (a, b) in enumerate(((MHW + 0.4, 20), (20, 28), (28, 36.5), (36.5, 45), (45, 54), (54, 63))):
        stack(y_low, a, b, 0.0, (path_z(a) - 0.6, path_z(b) - 0.6), 18.0 if i == 0 else 14.0, 31 + i, rock3[::-1] if i % 2 else rock3,
              hmin=5.0, hmax=8.5)
    # over the mouth
    xs = [-MHW - 0.4, -6.8, -2.2, 2.4, 7.0, MHW + 0.4]
    for i in range(5):
        a, b = xs[i], xs[i + 1]
        chunk('skala3' if i % 2 else 'skala', y_low, a, b, 0, 0, 16.0, 50 + i, zt=(path_z(a) - 0.6, path_z(b) - 0.6),
              zb=(arch(a), arch(b)), bulge=0.8)
    # ---- upper mass up to the crown, round caves B and C
    G = 'skala_gora'
    cols = [(-51, -43, 47), (-32.5, -24, 57), (-24, -14, 51), (-14, -4, 53), (-4, 6, 48), (6, 17, 50), (17, 28, 43), (28, 38.5, 38),
            (49.5, 57, 33), (57, 64, 25)]
    for i, (a, b, h) in enumerate(cols):
        mats = rock3 if i % 2 else rock3[::-1]
        stack(y_up, a, b, min(path_z(a), path_z(b)) - 1.0, (h + 0.8 * math.sin(a), h + 0.8 * math.sin(b)), 34.0, 71 + i, mats)
    for k, ((a, b), tz, h, jamb, rise) in enumerate(((CAVE_C, T_C, 54, 6.0, 5.0), (CAVE_B, T_B, 41, 6.5, 5.5))):
        c, hw = (a + b) / 2, (b - a) / 2
        for i in range(2):
            x0, x1 = a + i * hw, a + (i + 1) * hw
            zb = [tz + arch(x - c, hw, jamb, rise) for x in (x0, x1)]
            stack(y_up, x0, x1, 0, (h, h + 1), 34.0, 91 + k * 5 + i, rock3, bots=zb)
        # jamb fillets so that the mouth is an arch, not a box; the lining, the floor and the dark
        for sx in (-1, 1):
            hull('skala3', [(c + sx * hw * u, y, tz + v) for u, v in ((1.12, -0.6), (0.86, -0.6), (0.82, jamb * 0.7), (0.55, jamb + rise * 0.62), (1.12, jamb + rise * 0.7))
                            for y in (y_up(c, tz) - 0.5, y_up(c, tz) + 11)])
        yb = y_up(c, tz)
        boxr('mrok', a - 0.5, b + 0.5, yb + 9.5, yb + 11, tz - 0.6, tz + jamb + rise + 1)
        boxr('ciemny', a, b, yb - 1, yb + 10, tz - 0.6, tz + 0.02)
    # behind everything the mountain's shoulder: snowfields falling back to the ground
    G = 'grzbiet'
    for i, (a, b, h) in enumerate(((-66, -44, 40), (-46, -22, 52), (-24, 2, 47), (0, 24, 43), (22, 44, 34), (42, 66, 24))):
        rr = random.Random(130 + i)
        hull('snieg2' if i % 2 else 'snieg', [(x, y, z) for x in (a, b) for y, z in ((22, -0.5), (58 + rr.uniform(-4, 3), -0.5), (33, h - 3))]
             + [((a + b) / 2, 34, h + rr.uniform(-1, 1)), ((a + b) / 2 + rr.uniform(-5, 5), 47, h * 0.42)])
        rock('skala' if i % 2 else 'skala3', ((a + b) / 2 + rr.uniform(-6, 6), 46, h * 0.35), (5, 6, h * 0.3), 140 + i, 10)
    # ---- the crown: horns of rock wrapped in snow, uneven
    G = 'korona'
    horns = [(-47, 20, 44, 57, 6.5, 7, (-1.5, 2)), (-37, 22, 51, 63, 7.5, 8, (2, 1)), (-27, 19, 53, 66, 7.5, 9, (3, 3)), (-18, 21, 48, 61, 6, 7, (-1, 2)),
             (-8, 20, 50, 66, 7, 8, (-2, 2)), (2, 22, 45, 56, 6.5, 7, (1.5, 2)), (12, 20, 47, 62, 7, 8, (2.5, 2)), (23, 21, 40, 51, 7, 7, (1, 2)),
             (34, 22, 35, 47, 6.5, 7, (-1, 2)), (45, 21, 38, 52, 7.5, 8, (2, 2)), (54, 19, 30, 40, 5.5, 7, (1, 1)), (61, 17, 22, 30, 5, 6, (1, 1))]
    for i, (x, y, z0, z1, rx, ry, ln) in enumerate(horns):
        peak(x, y, z0, z1, rx, ry, ln, 150 + i, rock3[i % 3], snow=(0.62, 0.45, 0.55, 0.38)[i % 4])
    # the cornice: snow lying between the horns, lipping over the face
    tops = [(-51, 47), (-43, 47), (-43, 54), (-32.5, 55), (-32.5, 57), (-24, 57), (-24, 51), (-14, 51), (-14, 53), (-4, 53), (-4, 48), (6, 48),
            (6, 50), (17, 50), (17, 43), (28, 43), (28, 38), (38.5, 38), (38.5, 41), (49.5, 42), (49.5, 33), (57, 33), (57, 25), (64, 25)]
    for i in range(0, len(tops), 2):
        (a, z), (b, _) = tops[i], tops[i + 1]
        rr = random.Random(170 + i)
        pts = []
        for t in (0, 0.25, 0.5, 0.75, 1):
            x = a - 0.4 + (b - a + 0.8) * t
            y = y_up(x, z)
            e = 0.5 if t in (0, 1) else 1
            pts += [(x, y - 1.7 * e + rr.uniform(-0.5, 0.5), z - 1.0), (x, y - 1.2 * e, z + 1.0 * e), (x, y + 5, z + 2.2 * e), (x, 33, z + 1.5), (x, 33, z - 0.6)]
        hull('snieg', pts)
        for j in range(4):
            x = rr.uniform(a + 0.5, b - 0.5)
            icicle((x, y_up(x, z) - 1.1, z - 0.8), rr.uniform(1.6, 5.0), rr.uniform(0.25, 0.5), 'lod' if j % 2 else 'lod2')
    # ---- wings: buttresses that end the cliff, spurs breaking the blocks' lines
    G = 'ostrogi'
    for i, (x, y, w, d, h) in enumerate(((66, 4, 6, 12, 18), (67, -8, 5, 7, 9), (-67, 8, 6, 12, 30), (-68, -5, 5, 8, 14))):
        rock(rock3[i % 3], (x, y, h * 0.35), (w, d, h * 0.75), 200 + i, 12, flat=0.45)
        rock('snieg', (x + 0.3, y + 0.5, h * 0.95), (w * 0.62, d * 0.62, h * 0.13 + 0.8), 210 + i, 10)
    for i in range(26):
        up = i % 2
        x = R.uniform(-49, 60)
        lo, hi = (path_z(x) + 9, 40 - abs(x) * 0.12) if up else (2, path_z(x) - 5)
        if hi - lo < 1:
            continue
        z = R.uniform(lo, hi)
        if (not up and abs(x) < MHW + 5) or (up and (CAVE_B[0] - 5 < x < CAVE_B[1] + 5 or CAVE_C[0] - 5 < x < CAVE_C[1] + 5)):
            continue
        s = R.uniform(1.8, 3.6)
        f = y_up if up else y_low
        rock(rock3[i % 3], (x, f(x, z) + 0.2, z), (s * R.uniform(0.9, 1.5), s * 0.65, s * 1.2), 230 + i, 10)


def ice_curtain(face, x, w, z0, z1, seed, off=0.6):
    """A frozen seep on the wall: a few long ribbons of ice of uneven length, thick at the top."""
    rr = random.Random(seed)
    n = max(3, int(w / 1.3))
    for k in range(n):
        xx = x - w / 2 + (k + 0.5) * w / n
        e = 1 - abs(k - (n - 1) / 2) / n
        lo = z0 + (z1 - z0) * (rr.uniform(0.0, 0.25) + 0.5 * (1 - e))
        r = w / n * 0.72
        zs = [z1 + rr.uniform(-0.5, 1.0), z1 - (z1 - lo) * 0.45, lo]
        for j in range(2):
            pts = []
            for q in range(5):
                a = 2 * math.pi * (q + 0.3 * k) / 5
                f0, f1 = (1.0, 0.85) if j == 0 else (0.85, 0.08)
                pts += [(xx + r * f0 * math.cos(a), face(xx, zs[j]) - off + r * f0 * math.sin(a), zs[j]),
                        (xx + r * f1 * math.cos(a), face(xx, zs[j + 1]) - off - 0.3 + r * f1 * math.sin(a), zs[j + 1])]
            hull(('lod', 'lod2', 'lod3')[(k + j) % 3], pts)


def terraces():
    """The walkable snow: terrace B, the sloping ledge over the grotto, terrace C; one surface, its lip over the edge."""
    global G
    G = 'tarasy'
    xs = [-50.5, -44, -38, -32, -26, -20, -14, -8, -2, 4, 10, 16, 22, 28, 34, 40, 46, 52, 57, 63.5]
    for i in range(len(xs) - 1):
        a, b = xs[i], xs[i + 1]
        pts = []
        for x in (a, b):
            z = path_z(x)
            yf = y_low(x, z) - 0.9 + lip(x)
            yb = y_up(x, z) + 1.0
            pts += [(x, yf + 0.7, z), (x, yf, z - 0.55), (x, yf + 0.5, z - 1.5), (x, yb, z), (x, yb, z - 1.2)]
        hull('snieg', pts)
    # snow banked against the wall behind (off the mouths) and soft bolsters on the outer edge
    rr = random.Random(260)
    for i, x in enumerate((-47.5, -28, -21, -12, -3, 6, 15, 24, 32, 55, 60)):
        z = path_z(x)
        rock('snieg2' if i % 3 == 0 else 'snieg', (x, y_up(x, z) - 0.2, z - 0.3), (rr.uniform(3.4, 5), rr.uniform(1.8, 2.6), rr.uniform(1.6, 2.6)), 262 + i, 12, flat=0.1)
    # a lighter trodden trail along the ledges
    A, B = [], []
    for x in [61, 56, 50, 44, 38, 32, 28, 22, 16, 10, 4, -2, -8, -14, -20, -26, -32, -38]:
        z = path_z(x) + 0.05
        m = (y_low(x, z) + y_up(x, z)) / 2 - 0.6 + 0.8 * math.sin(x * 0.2)
        A.append((x, m - 1.7, z))
        B.append((x, m + 1.7, z))
    strip('sciezka', A, B, closed=False)


RAMP = [(30.0, -50.0, 0.0), (41.0, -51.5, 3.2), (50.5, -46.0, 6.8), (56.0, -33.5, 10.8), (57.0, -17.5, 14.0)]
RW = 5.0


def ramp():
    """The broad snow ramp from the bowl's south-east up to terrace B: a bank of snow and rock with a level top."""
    global G
    G = 'rampa'
    fr = []
    for i, p in enumerate(RAMP):
        a = Vector(RAMP[max(0, i - 1)])
        b = Vector(RAMP[min(len(RAMP) - 1, i + 1)])
        d = (b - a)
        d.z = 0
        d.normalize()
        fr.append((Vector(p), Vector((d.y, -d.x, 0))))
    for i in range(len(fr) - 1):
        core, top = [], []
        for p, n in (fr[i], fr[i + 1]):
            for s in (-1, 1):
                top += [p + n * s * RW, p + n * s * (RW + 0.5) + Vector((0, 0, -0.7)), p + n * s * RW * 0.9 + Vector((0, 0, -1.4))]
                core += [p + n * s * (RW - 0.3) + Vector((0, 0, -0.9)), Vector((p.x, p.y, -0.6)) + n * s * (RW + 1.0 + p.z * 0.22)]
        hull('skala' if i % 2 else 'skala2', core)
        hull('snieg', top)
    # boulders and drifts banked against its sides, a low kerb of snow lumps on the outer edge
    rr = random.Random(300)
    for i in range(13):
        t = rr.uniform(0.6, 3.6)
        j = int(t)
        p = fr[j][0].lerp(fr[j + 1][0], t - j)
        n = fr[j][1]
        s = -1 if i % 2 else 1
        q = p + n * s * (RW + 1.6 + p.z * 0.2)
        w = rr.uniform(1.6, 3.0)
        rock('snieg' if i % 3 else ('skala3', 'skala2')[i % 2], (q.x, q.y, p.z * rr.uniform(0.05, 0.35)), (w * 1.2, w, w * rr.uniform(0.8, 1.3)), 310 + i, 11)
    for i in range(9):
        t = 0.8 + i * 0.36
        j = min(3, int(t))
        p = fr[j][0].lerp(fr[j + 1][0], t - j) + fr[j][1] * (RW - 0.3)
        rock('snieg', (p.x, p.y, p.z + 0.2), (1.3, 1.1, rr.uniform(0.7, 1.1)), 330 + i, 9)


# ---------------------------------------------------------------- the ice grotto
def crystal(c, h, seed, tilt=0.45, n=3, light=0.0, m='lod_blask'):
    rr = random.Random(seed)
    for k in range(n):
        hh = h * (1.0 if k == 0 else rr.uniform(0.45, 0.75))
        r = hh * rr.uniform(0.12, 0.17)
        M = mtx(c, (rr.uniform(-tilt, tilt), rr.uniform(-tilt, tilt), rr.uniform(0, 6.28)))
        pts = [(0, 0, hh)]
        for i in range(5):
            a = 2 * math.pi * i / 5
            pts += [(r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), -0.6), (r * math.cos(a), r * math.sin(a), hh * 0.7)]
        hull(m, pts, M)
    if light:
        LIGHTS.append((tuple(Vector(c) + Vector((0, 0, h * 0.6))), light, (0.4, 0.8, 1.0)))


def grotto():
    global G
    rr = random.Random(400)
    y0 = y_low(0, 0) - 0.6
    ny = 4
    ys = [y0 + (HALL_Y - y0) * i / ny for i in range(ny + 1)]
    G = 'grota'
    # walls: tall facets of glowing blue ice, bulging inwards by at most 1 (the hall stays 20 wide)
    for sx in (-1, 1):
        for i in range(ny):
            for j, (z0, z1) in enumerate(((-0.5, 6.0), (5.8, 13.0))):
                pts = []
                for y in ((ys[i] if i or not j else y_low(0, 9) - 0.6), ys[i + 1]):
                    for z in (z0, z1):
                        inn = 0.0 if z < 10 else 1.0
                        pts += [(sx * (MHW - inn + rr.uniform(-0.2, 0.5)), y, z), (sx * (MHW + 2.6), y, z)]
                pts.append((sx * (MHW - rr.uniform(0.5, 1.2)), (ys[i] + ys[i + 1]) / 2 + rr.uniform(-1, 1), (z0 + z1) / 2 + rr.uniform(-1.5, 1.5)))
                hull(('lod_g', 'lod_g2', 'lod3')[(i + j * 2 + (sx > 0)) % 3], pts)
    # vault: arch segments
    seg = 6
    for k in range(seg):
        xa, xb = -MHW - 0.3 + k * (2 * MHW + 0.6) / seg, -MHW - 0.3 + (k + 1) * (2 * MHW + 0.6) / seg
        for i in range(2):
            ya, yb = (ys[2] if i else y_low(0, 18) - 0.7), ys[i * 2 + 2]
            low = i * 1.6
            pts = [(x, y, arch(x) - low * (y == yb or i == 1) + dz) for x in (xa, xb) for y in (ya, yb) for dz in (0, 2.4)]
            pts.append(((xa + xb) / 2, (ya + yb) / 2, arch((xa + xb) / 2) - low - rr.uniform(0.3, 1.1)))
            hull(('lod_g2', 'lod3', 'lod_g')[(k + i) % 3], pts)
    # back wall: broken slabs of ice round a frozen glow
    for k in range(6):
        x = -9.5 + k * 3.8
        hull(('lod_g', 'lod_g2')[k % 2], [(x + dx, HALL_Y + dy, z) for dx in (-2.3, 2.3) for dy, z in ((0.4 + rr.uniform(-0.6, 0.6), -0.5), (rr.uniform(-1.0, 0.4), rr.uniform(9, 12)),
                                                                                                       (0.6, 19.5), (2.6, -0.5), (2.6, 19.5))])
    hull('lod3', [(sx * (MHW + 0.2), y, z) for sx in (-1, 1) for y in (y0 - 1.5, HALL_Y + 0.5) for z in (-0.6, 0.08)])
    # frozen seams of light in the walls, crystals in the corners
    for i, (x, y, z, h) in enumerate(((-9.6, 13.8, 0, 7.5), (9.8, 14.2, 0, 5.5), (-10.2, 2.0, 0, 3.6), (10.2, -2.0, 0, 3.2), (-6.0, 16.0, 0, 3.4), (10.4, 8.0, 0, 2.6))):
        crystal((x, y, z), h, 420 + i, 0.4, 3 if i < 2 else 2)
    for i in range(5):
        x = (-8.5, -4.2, 0.4, 4.8, 8.6)[i]
        z = 5 + 4 * math.sin(i * 2.1) + i * 0.8
        hull('lod_blask', [(x + dx, HALL_Y - 0.9 + dy, z + dz) for dx, dz in ((-0.28, 0), (0.28, 0.2), (0.1, 5.2), (-0.7, -4.2)) for dy in (0, 0.8)])
    # a faint glow in the two high caves
    crystal((-41.6, 8.0, T_C), 3.0, 430, light=130)
    crystal((48.0, 6.0, T_B), 3.2, 431, light=130)
    LIGHTS.append(((0, 11.5, 9.0), 2600, (0.30, 0.68, 1.0)))
    LIGHTS.append(((-3, -1.0, 11.0), 1300, (0.35, 0.72, 1.0)))
    # ice columns inside, off the way
    for i, (x, y, r) in enumerate(((-8.2, 7.0, 1.1), (8.4, 4.4, 0.9))):
        limb('lod', (x, y, -0.3), (x + 0.2, y, 7), r * 1.5, r * 0.7, 6)
        limb('lod', (x + 0.4, y, 17), (x + 0.2, y, 6.8), r * 1.7, r * 0.7, 6)
    G = 'nacieki'
    for i, (f, x, w, z0, z1) in enumerate(((y_low, -39, 7, 6, 29.5), (y_low, -22, 5, 9, 29.5), (y_low, 24, 6, 3, 14.6), (y_up, -19, 6.5, 33, 49), (y_up, 11, 7, 24, 48),
                                           (y_up, 32.5, 5, 18, 36.5), (y_up, -47, 5, 34, 45.5), (y_low, 46, 6, 2, 13), (y_up, 53, 4.5, 18, 31.5), (y_up, -1, 5, 32, 46.5))):
        ice_curtain(f, x, w, z0, z1, 480 + i)
    # ---- the lip: huge icicles, long at the sides, high in the middle (clear 12.5 over the way)
    G = 'sople'
    for row in range(2):
        n = 15 if row == 0 else 10
        for i in range(n):
            x = -MHW + 0.7 + i * (2 * MHW - 1.4) / (n - 1) + rr.uniform(-0.35, 0.35)
            top = arch(x) + 0.7
            lowest = 12.5 if abs(x) < 6.5 else 12.5 - (abs(x) - 6.5) * 1.7
            ln = max(1.5, (top - lowest) * rr.uniform(0.62, 1.0))
            icicle((x, y_low(0, 18) + 0.5 + row * 2.6, top), ln, 0.42 + ln * 0.075, ('lod', 'lod2', 'lod')[i % 3], 5, rr.uniform(0, 3))
    # the fringe under the ledge over the mouth and along both terraces
    for i in range(44):
        x = -49 + i * 2.52 + rr.uniform(-0.8, 0.8)
        z = path_z(x) - 1.0
        big = abs(x) < 17
        icicle((x, y_low(x, z) - 0.7 + lip(x) * 0.9, z), rr.uniform(1.6, 5.6 if big else 3.4), rr.uniform(0.28, 0.55), 'lod' if i % 3 else 'lod2', 4)
    # the brow and jambs: snow-dusted rock framing the mouth
    G = 'ostrogi'
    for sx in (-1, 1):
        for j in range(3):
            z = 1.5 + j * 5.0
            rock(('skala2', 'skala3', 'lod2')[j], (sx * (MHW + 2.0), y_low(MHW, z) - 0.7, z), (2.1, 2.0, 3.4), 440 + j + (sx > 0) * 5, 10)
        rock('snieg', (sx * (MHW + 3.4), y_low(MHW, 0) - 2.4, 0), (3.6, 2.6, 2.4), 450 + sx, 11, flat=0.1)


# ---------------------------------------------------------------- the frozen waterfall and its pool
def waterfall():
    global G
    rr = random.Random(500)
    G = 'skala_dol'
    for i, (a, b, h) in enumerate(((-66, -58.5, 38), (-58.5, -51, 43))):
        stack(lambda x, z: y_low(x, z) + 3.5, a, b, 0.0, (h, h + 1), 30.0, 520 + i, ('skala3', 'skala', 'skala2'))
    # snow on the fall's shoulders and on the steps of the cliff's west side
    G = 'grzbiet'
    hull('snieg', [(x, y, z) for x in (-66.8, -50.8) for y, z in ((1.0, 38.4), (30.5, 38.4), (3, 41), (30, 41.5))] + [(-58, 14, 44)])
    G = 'ostrogi'
    for i, (x, y, z, w, d, h) in enumerate(((-67.5, 2, 6, 4, 6, 13), (-67, 13, 11, 4.5, 7, 17), (-67, 23, 8, 5, 7, 14), (-66.5, -4, 17, 2.5, 4, 8), (-66.5, 8, 28, 2.5, 5, 6))):
        rock(('skala', 'skala2', 'skala3')[i % 3], (x, y, z), (w, d, h), 535 + i, 12)
        rock('snieg', (x, y, z + h * 0.8), (w * 0.8, d * 0.72, 1.6), 545 + i, 10)
    ice_curtain(lambda x, z: y_low(-60, z) + 1.0, -65.2, 2.6, 14, 34, 549)
    G = 'korona'
    peak(-61.5, 16, 36, 47, 6.0, 8, (-1, 2), 530, 'skala2', 0.6)
    peak(-54, 18, 40, 54, 5.5, 8, (1, 2), 531, 'skala', 0.6)
    G = 'wodospad'
    # the ice comes over a notch, falls in ropes, swells on a step at z 20 and spreads to the pool
    yf = lambda z: y_low(-58, z) + 2.6
    hull('lod3', [(x, yf(z) + dy, z) for x in (-63.2, -52.8) for z in (-0.3, 40) for dy in (0.4, 2.0)])
    for k in range(9):
        x = -62.6 + k * 1.18 + rr.uniform(-0.25, 0.25)
        r = rr.uniform(0.85, 1.35)
        path = [(40.6, 1.6, 0.8), (38.5, -0.2, 1.0), (30, -0.6, 1.05), (21.5, -1.2, 1.35), (19.0, -2.8, 1.5), (10, -3.0, 1.25), (3.0, -3.8, 1.5), (-0.3, -5.0, 2.0)]
        for j in range(len(path) - 1):
            pts = []
            for (z, dy, rk) in (path[j], path[j + 1]):
                for q in range(5):
                    t = 2 * math.pi * (q + 0.5 * (j % 2)) / 5
                    pts.append((x + r * rk * math.cos(t) * 0.75, yf(max(z, 0)) + dy + r * rk * 0.8 * math.sin(t), z))
            hull(('lod', 'lod2', 'lod')[(k + j) % 3], pts)
    hull('snieg', [(x, y, z) for x in (-64.5, -51.5) for y, z in ((yf(40) + 0.4, 40.3), (yf(40) + 6, 40.3), (yf(40) + 1.5, 42), (yf(40) + 6, 42))])
    for i in range(9):
        x = -63 + i * 1.25
        icicle((x, yf(20) - 3.6, 19.6), rr.uniform(2, 5.5), 0.4, 'lod', 4)
        icicle((x + 0.5, yf(39) - 0.6, 38.5), rr.uniform(2, 6), 0.42, 'lod2', 4)
    cx, cy = -58.0, -23.0
    pl = [(cx + 9.0 * math.cos(a) * rr.uniform(0.9, 1.08), cy + 6.2 * math.sin(a) * rr.uniform(0.9, 1.08), z) for a in [2 * math.pi * i / 14 for i in range(14)] for z in (-0.2, 0.12)]
    hull('lod2', pl)
    for i in range(6):
        a = rr.uniform(0, 6.28)
        p = Vector((cx + rr.uniform(-5, 5), cy + rr.uniform(-3, 3), 0.15))
        q = p + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(2.5, 5)
        n = Vector((-math.sin(a), math.cos(a), 0)) * 0.13
        poly('snieg', [p - n, q, p + n])
    for i in range(11):
        a = 2 * math.pi * i / 11
        if 0.7 < a < 2.4:
            continue
        rock('snieg', (cx + 9.6 * math.cos(a), cy + 6.9 * math.sin(a), 0), (2.6, 1.6, rr.uniform(0.7, 1.2)), 540 + i, 10, flat=0.1)
    crystal((-49.0, -18.0, 0), 3.8, 560, light=70)
    crystal((-67.0, -17.0, 0), 3.0, 561, n=2)


# ---------------------------------------------------------------- ammunition
def ico(m, c, r, seed, jit=0.07, squash=0.94):
    """A hand-packed giant snowball: a lumpy icosphere."""
    rr = random.Random(seed)
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=1 if r < 1.2 else 2, radius=1.0)
    if r >= 1.2:
        bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    M = mtx(c, (rr.uniform(0, 6), rr.uniform(0, 6), rr.uniform(0, 6)))
    pts = [M @ (v.co * r * rr.uniform(1 - jit, 1 + jit)) for v in b.verts]
    b.free()
    hull(m, [(p.x, p.y, c[2] + (p.z - c[2]) * squash) for p in pts])


def ball(m, c, r, seed):
    """Cheap faceted ball (~36 tris): 20 fibonacci points."""
    rr = random.Random(seed)
    n = 20
    pts = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996 + rr.uniform(-0.12, 0.12)
        q = math.sqrt(1 - z * z)
        k = r * rr.uniform(0.95, 1.05)
        pts.append((q * math.cos(a) * k, q * math.sin(a) * k, z * k))
    hull(m, pts, mtx(c, (rr.uniform(0, 6), rr.uniform(0, 6), 0)))


def snowball_pile(c, r, seed, rows=(3, 2), rz=0.0, zf=None):
    """A pyramid of giant snowballs: a rows[0] x rows[1] base, the next layer in its hollows."""
    rr = random.Random(seed)
    nx, ny = rows
    lay = 0
    k = 0
    ca, sa = math.cos(rz), math.sin(rz)
    while nx > 0 and ny > 0:
        for i in range(nx):
            for j in range(ny):
                lx, ly = (i - (nx - 1) / 2) * 1.92 * r, (j - (ny - 1) / 2) * 1.92 * r
                x, y = c[0] + lx * ca - ly * sa, c[1] + lx * sa + ly * ca
                z = (zf(x) if zf else c[2]) + r * 0.86 + lay * r * 1.42
                ball('snieg' if (i + j + lay) % 3 else 'snieg2', (x, y, z), r * rr.uniform(0.94, 1.05), seed * 31 + k)
                k += 1
        nx -= 1
        ny -= 1
        lay += 1


def boulder_heap(c, n, s, seed, zf=None):
    rr = random.Random(seed)
    for i in range(n):
        a = i * 2.4 + rr.uniform(-0.3, 0.3)
        lvl = 0 if i < n * 0.65 else 1
        d = s * (0.55 + 1.25 * math.sqrt(i / n)) if lvl == 0 else s * 0.6
        x, y = c[0] + d * math.cos(a), c[1] + d * math.sin(a)
        z = (zf(x) if zf else c[2]) + s * (0.55 + lvl * 1.25)
        q = s * rr.uniform(0.85, 1.15)
        rock(('kamien', 'kamien2', 'skala2')[i % 3], (x, y, z), (q, q * 0.92, q * 0.9), seed * 17 + i, 13)
        if lvl or i % 3 == 0:
            rock('snieg', (x, y, z + q * 0.66), (q * 0.6, q * 0.58, q * 0.26), seed * 19 + i, 8)


def ammunition():
    global G
    G = 'kule'
    zf = lambda x: path_z(x)
    snowball_pile((29.5, -8.0, 0), 1.9, 600, (3, 2), 0.1, zf)          # terrace B, west of the den
    snowball_pile((-26.5, -1.0, 0), 1.75, 601, (3, 2), -0.1, zf)       # terrace C, by its edge
    snowball_pile((-19.5, -16.8, 0), 2.3, 602, (3, 2), 0.25)           # beside the grotto, on the ground
    for i, (x, y, r) in enumerate(((-13.2, -21.4, 1.9), (-26.6, -21.5, 1.6), (18.4, -19.0, 2.6), (13.5, -56.5, 2.6), (-33.0, -56.5, 2.2))):
        ball('snieg', (x, y, r * 0.85), r, 620 + i)
    # a half-rolled ball at the end of its furrow
    G = 'glazy'
    boulder_heap((26.5, -19.5, 0), 7, 2.3, 640)
    boulder_heap((-47.0, 0.2, T_C), 5, 1.6, 641)
    boulder_heap((55.5, -5.5, T_B), 6, 1.7, 642)
    boulder_heap((9.0, 2.0, 0), 4, 1.4, 643, zf)
    rr = random.Random(650)
    # loose boulders round the bowl (thrown, half sunk, ringed with pushed-up snow)
    for i, (x, y, s) in enumerate(((45.0, -34.0, 2.2), (-28.0, -58.0, 1.9), (20.5, -58.5, 2.2), (-41.5, -23.0, 2.2), (-64.0, -34.0, 2.6), (7.0, -58.0, 1.6))):
        rock('kamien' if i % 2 else 'kamien2', (x, y, s * 0.35), (s * 1.15, s, s), 660 + i, 13)
        rock('snieg', (x + 0.1, y, s * 1.05), (s * 0.72, s * 0.66, s * 0.3), 670 + i, 9)
        rock('snieg2', (x + rr.uniform(-0.5, 0.5), y - s * 0.75, 0), (s * 1.3, s * 0.7, s * 0.4), 680 + i, 9, flat=0.1)


# ---------------------------------------------------------------- footprints
def footprint(x, y, yaw, left, z=0.0, s=1.0, slope=0.0):
    """A giant footprint: a dark pressed sole and four toes in a rim of pushed-up snow (~3.6 long)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    f = -1 if left else 1

    def P(u, v, h):
        v *= f
        wx = x + (u * ca - v * sa) * s
        return (wx, y + (u * sa + v * ca) * s, z + h + (path_z(wx) - path_z(x) if slope else 0))
    sole = [(-1.55, -0.45), (-1.75, 0.1), (-1.4, 0.6), (-0.2, 0.72), (0.9, 1.0), (1.25, 0.35), (1.2, -0.55), (0.7, -1.0), (-0.3, -0.72)]
    rim = [(u * 1.15, v * 1.24) for u, v in sole]
    flip = (lambda q: q) if f < 0 else (lambda q: list(reversed(q)))
    poly('slad', flip([P(u, v, 0.07) for u, v in reversed(sole)][::-1])[::-1])
    for i in range(len(sole)):
        j = (i + 1) % len(sole)
        for (a, b, ha, hb) in ((sole, rim, 0.05, 0.2), ):
            q = [P(*a[i], ha), P(*a[j], ha), P(*b[j], hb), P(*b[i], hb)]
            poly('snieg2', q if f < 0 else q[::-1])
            o = [(b[i][0] * 1.1, b[i][1] * 1.16), (b[j][0] * 1.1, b[j][1] * 1.16)]
            q = [P(*b[i], hb), P(*b[j], hb), P(*o[1], -0.02), P(*o[0], -0.02)]
            poly('snieg', q if f < 0 else q[::-1])
    for k, (u, v, r) in enumerate(((2.0, 0.98, 0.42), (2.25, 0.25, 0.37), (2.15, -0.45, 0.33), (1.8, -1.05, 0.29))):
        q = [P(u + r * 1.2 * math.cos(a), v + r * math.sin(a), 0.075) for a in [i * math.pi / 3 for i in range(6)]]
        poly('slad', q if f > 0 else q[::-1])


def tracks():
    global G
    G = 'slady'

    def walk(pts, step=4.6, gap=1.35, s=1.15, start=0):
        P = [Vector((*p, 0)) for p in pts]
        d = 0.0
        k = start
        for a, b in zip(P, P[1:]):
            L = (b - a).length
            u = (b - a) / L
            while d < L:
                q = a + u * d + Vector((-u.y, u.x, 0)) * gap * (1 if k % 2 else -1)
                footprint(q.x, q.y, math.atan2(u.y, u.x), bool(k % 2), 0.0, s)
                k += 1
                d += step
            d -= L
    walk([(0.2, -13), (-1.5, -22), (-12, -32), (-30, -39), (-60, -43)])
    walk([(6.5, -16), (11, -30), (19, -43), (30, -50)], start=1)
    for i in range(5):
        x = 24 - i * 5.0
        footprint(x, -1.6 + (1.3 if i % 2 else -1.3), math.pi, bool(i % 2), path_z(x) + 0.08, 1.05, slope=1)


# ---------------------------------------------------------------- firs and ice pillars
def star_tier(m, c, r, h, n, seed, droop=0.8, inner=0.62):
    """One storey of a fir: a shallow star-shaped cone with drooping boughs."""
    rr = random.Random(seed)
    x, y, z = c
    a0 = rr.uniform(0, 6)
    ring = []
    for i in range(2 * n):
        a = a0 + math.pi * i / n
        rad = r * (rr.uniform(0.9, 1.08) if i % 2 == 0 else inner)
        ring.append((x + rad * math.cos(a), y + rad * math.sin(a), z - (droop if i % 2 == 0 else 0.15 * droop)))
    apex, low = (x, y, z + h), (x, y, z + h * 0.12)
    for i in range(2 * n):
        j = (i + 1) % (2 * n)
        poly(m, [ring[i], ring[j], apex])
        poly(m, [ring[j], ring[i], low])


def fir(x, y, h, seed, z=0.0, tiers=5):
    rr = random.Random(seed)
    limb('kora', (x, y, z - 0.5), (x, y, z + h * 0.5), h * 0.035, h * 0.018, 5)
    for k in range(tiers):
        t = k / tiers
        zz = z + h * (0.16 + 0.72 * t)
        r = h * 0.30 * (1 - t) ** 0.85 + 0.5
        th = h * 0.26
        star_tier('igly' if k % 2 else 'igly2', (x, y, zz), r, th, 6, seed * 11 + k, droop=r * 0.32)
        # the load of snow: the same star, smaller and a little higher
        star_tier('snieg' if k % 2 else 'snieg2', (x + rr.uniform(-0.1, 0.1), y, zz + th * 0.13 + 0.12), r * 0.86, th * 0.98, 6, seed * 11 + k, droop=r * 0.25, inner=0.6)


def ice_pillar(x, y, h, r, seed, n=3, z=0.0):
    """A cluster of leaning ice prisms with snow on their broken tops."""
    rr = random.Random(seed)
    for k in range(n):
        hh = h * (1 if k == 0 else rr.uniform(0.35, 0.7))
        q = r * (1 if k == 0 else rr.uniform(0.55, 0.8))
        a = rr.uniform(0, 6.28)
        d = 0 if k == 0 else r * 1.15
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        lx, ly = rr.uniform(-0.09, 0.09) * hh, rr.uniform(-0.09, 0.09) * hh
        pts = []
        cap = []
        cut = rr.uniform(0, 6.28)
        for i in range(6):
            t = 2 * math.pi * i / 6
            zt = hh + 0.55 * q * math.cos(t - cut)
            pts += [(px + q * 1.15 * math.cos(t), py + q * 1.15 * math.sin(t), z - 0.5), (px + lx + q * 0.7 * math.cos(t), py + ly + q * 0.7 * math.sin(t), z + zt)]
            cap += [(px + lx + q * 0.8 * math.cos(t), py + ly + q * 0.8 * math.sin(t), z + zt + 0.02),
                    (px + lx + q * 0.45 * math.cos(t), py + ly + q * 0.45 * math.sin(t), z + zt + 0.6 + q * 0.2)]
        hull(('lod2', 'lod', 'lod3')[k % 3], pts)
        hull('snieg', cap)
    rock('snieg', (x, y - r * 0.8, z), (r * 2.0, r * 1.5, r * 0.6), seed + 5, 11, flat=0.1)


FIRS = [(50.5, -61, 19), (31, -61, 14), (61, -53, 17), (65, -42, 22), (65.5, -31, 16), (-22, -60, 15), (-13, -61.5, 20), (-41, -61, 21), (-50, -63, 14),
        (-67, -29, 14), (13, -61.5, 16), (-31, -62, 13)]


def plants():
    global G
    G = 'swierki'
    for i, (x, y, h) in enumerate(FIRS[:6]):
        fir(x, y, h, 700 + i)
    G = 'swierki2'
    for i, (x, y, h) in enumerate(FIRS[6:]):
        fir(x, y, h, 720 + i)
    fir(61.0, -4.5, 11, 740, T_B - 0.3, 4)
    fir(-14.5, 5.8, 9, 741, path_z(-14.5) - 0.3, 4)
    G = 'slupy'
    # the gate of ice in the west, seracs on the bowl's rim and by the cliff
    ice_pillar(-50.0, -33.0, 17, 2.6, 760)
    ice_pillar(-49.5, -56.0, 20, 2.8, 761)
    ice_pillar(41.0, -24.0, 12, 1.9, 762)
    ice_pillar(-34.5, -17.5, 14, 2.2, 763)
    ice_pillar(1.0, -61.0, 11, 1.9, 764)
    ice_pillar(65.5, -21.0, 21, 2.4, 765, 2)
    G = 'zaspy'
    # low drifts round the bowl's rim, open in the west
    rr = random.Random(780)
    for i, (x, y, rx, ry, h, m) in enumerate(((-36, -61, 12, 5, 2.4, 'snieg'), (-16, -61, 13, 5, 2.8, 'snieg'), (6, -62, 13, 5, 2.4, 'snieg2'), (24, -61, 10, 5, 3.0, 'snieg'),
                                              (53, -61, 7, 4.5, 2.2, 'snieg'), (63, -48, 5, 8, 3.0, 'snieg'), (65, -31, 4.5, 8, 3.6, 'snieg2'), (-66, -31, 4.5, 4, 2.0, 'snieg'),
                                              (39, -20, 5, 5, 2.2, 'snieg'), (-37, -17, 7, 4, 2.6, 'snieg'), (-53, -61, 6, 5, 2.2, 'snieg'), (18, -13.5, 5, 3, 2.0, 'snieg'))):
        rock(m, (x, y, -0.2), (rx, ry, h), 790 + i, 16, flat=0.05)


# ---------------------------------------------------------------- the yetis' home
def pelt(c, L, W, yaw, seed, m='futro'):
    """A shaggy pelt lying on the ground: a low hump with a ragged fringe."""
    rr = random.Random(seed)
    n = 9
    ca, sa = math.cos(yaw), math.sin(yaw)
    ring = []
    for i in range(2 * n):
        a = math.pi * i / n
        k = 1.0 if i % 2 == 0 else 0.72
        k *= rr.uniform(0.92, 1.08)
        u, v = L * k * math.cos(a), W * k * math.sin(a)
        ring.append((c[0] + u * ca - v * sa, c[1] + u * sa + v * ca, c[2] + (0.03 if i % 2 == 0 else 0.22)))
    top = (c[0], c[1], c[2] + 0.55)
    for i in range(2 * n):
        poly(m if i % 3 else 'futro2', [ring[i], ring[(i + 1) % (2 * n)], top])


def nest(c, r, seed):
    """A nest: a thick ring of fir branches, needles sticking out, shaggy fur heaped inside."""
    rr = random.Random(seed)
    x, y, z = c
    n = int(r * 6)
    for i in range(n):
        a = 2 * math.pi * i / n + rr.uniform(-0.1, 0.1)
        rad = r * rr.uniform(0.86, 1.1)
        L = r * rr.uniform(0.38, 0.55)
        zz = z + 0.35 + 0.5 * (i % 3) * r / 4
        t = a + math.pi / 2 + rr.uniform(-0.35, 0.35)
        p = Vector((x + rad * math.cos(a), y + rad * math.sin(a), zz))
        d = Vector((math.cos(t), math.sin(t), rr.uniform(-0.15, 0.22))) * L
        limb('galaz' if i % 2 else 'kora', p - d, p + d, 0.24, 0.1, 4)
        if i % 2 == 0:       # a bough of needles, some with snow
            q = p + d * 0.2
            o = Vector((math.cos(a), math.sin(a), 0))
            w = Vector((-o.y, o.x, 0))
            e = q + o * rr.uniform(0.9, 1.5) + d * 0.8
            hull('igly2' if i % 4 else 'igly', [q - w * 0.7, q + w * 0.7, e + Vector((0, 0, -0.35)), q + Vector((0, 0, 0.5)), q + o * 0.8 + w * 0.9, q + o * 0.8 - w * 0.6 + Vector((0, 0, 0.1))])
    blob('futro2', (x, y, z + 0.35), (r * 0.82, r * 0.82, 0.75), seed + 1, 14)
    for i in range(5):
        a = i * 1.256 + rr.uniform(-0.2, 0.2)
        pelt((x + r * 0.42 * math.cos(a), y + r * 0.42 * math.sin(a), z + 0.7), r * 0.46, r * 0.36, a, seed + 10 + i, 'futro' if i % 2 else 'futro2')
    pelt((x, y, z + 0.95), r * 0.5, r * 0.42, 0.5, seed + 20)


def stone_stack(c, n, s, seed):
    """Flat stones laid one on another."""
    rr = random.Random(seed)
    z = c[2]
    for k in range(n):
        q = s * (1 - 0.13 * k) * rr.uniform(0.9, 1.1)
        h = q * rr.uniform(0.3, 0.42)
        n_ = 7
        a0 = rr.uniform(0, 6)
        ox, oy = rr.uniform(-0.12, 0.12) * s, rr.uniform(-0.12, 0.12) * s
        pts = []
        for i in range(n_):
            a = a0 + 2 * math.pi * i / n_
            e = rr.uniform(0.85, 1.05)
            pts += [(c[0] + ox + q * e * f * math.cos(a), c[1] + oy + q * 0.85 * e * f * math.sin(a), z + zz) for f, zz in ((0.86, 0), (1.0, h * 0.5), (0.84, h))]
        hull(('kamien', 'kamien2', 'skala2')[k % 3], pts)
        z += h
    rock('snieg', (c[0], c[1], z), (s * 0.42, s * 0.38, s * 0.2), seed + 9, 8, flat=0.2)


def bone(a, b_, r, m='kosc'):
    a, b_ = Vector(a), Vector(b_)
    limb(m, a, b_, r * 0.8, r * 0.7, 4)
    for p in (a, b_):
        rock(m, p, (r * 1.6, r * 1.5, r * 1.4), int(abs(p.x * 13 + p.y * 7)) + 3, 7)


def curve_bone(pts, r0, r1, m='kosc'):
    n = len(pts) - 1
    for i in range(n):
        limb(m, pts[i], pts[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, 4)


def skull(c, s, yaw, horns=True):
    """An old, clean skull of a mountain ram."""
    with place(c, rz=yaw):
        hull('kosc', [(x * s, y * s, z * s) for x in (-0.55, 0.55) for y in (-0.35, 0.45) for z in (0, 0.85)] + [(0, 0.05 * s, 1.05 * s), (0, 0.6 * s, 0.5 * s)])
        hull('kosc', [(x * s, y * s, z * s) for x in (-0.28, 0.28) for y in (-0.35, -1.45) for z in (0.05, 0.5)])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.4 * s, -0.36 * s, 0.55 * s), (0.28 * s, 0.12 * s, 0.26 * s), (0, 0, sx * 0.5))
            if horns:
                curve_bone([(sx * u * s, v * s, w * s) for u, v, w in ((0.35, 0.25, 0.85), (0.95, 0.7, 1.25), (1.4, 1.05, 0.85), (1.3, 0.7, 0.3), (1.05, 0.25, 0.35))], 0.26 * s, 0.07 * s, 'rog')


def ribcage(c, yaw, L, s, seed):
    """The clean old rib cage of a mammoth calf, half sunk in the snow: arching ribs on a spine."""
    with place(c, rz=yaw):
        sp = [(-L / 2 + L * i / 6, 0, (2.6 + 0.7 * math.sin(math.pi * i / 6)) * s) for i in range(7)]
        curve_bone(sp, 0.42 * s, 0.32 * s)
        for i in range(1, 6):
            x, _, z = sp[i]
            for side in (-1, 1):
                if (i, side) == (4, 1):
                    continue
                curve_bone([(x, 0, z), (x + 0.2, side * 1.5 * s, z * 1.02), (x + 0.45, side * 2.2 * s, z * 0.55), (x + 0.5, side * 1.8 * s, -0.2)], 0.26 * s, 0.14 * s, 'kosc' if i % 2 else 'kosc2')
        skull((-L / 2 - 2.0 * s, 0.3, 0), 1.5 * s, -math.pi / 2 - 0.3)


def bone_pile(c, n, seed, spread=1.7):
    rr = random.Random(seed)
    for k in range(n):
        a = Vector((c[0] + rr.uniform(-spread, spread), c[1] + rr.uniform(-spread, spread), c[2] + 0.2 + 0.18 * (k % 3)))
        t = rr.uniform(0, 6.28)
        bone(a, a + Vector((math.cos(t), math.sin(t), rr.uniform(-0.05, 0.2))) * rr.uniform(1.3, 2.6), rr.uniform(0.14, 0.22), 'kosc' if k % 3 else 'kosc2')
    skull((c[0] + 0.4, c[1] - 0.6, c[2] + 0.25), 0.95, rr.uniform(-0.8, 0.8))


def home():
    global G
    G = 'legowiska'
    nest((5.6, 11.0, 0.05), 4.0, 800)                       # the great nest in the grotto's hall
    nest((44.0, -3.0, T_B + 0.02), 3.4, 820)                 # the den's, on its threshold
    pelt((-38.0, 3.6, T_C + 0.03), 3.0, 2.0, 0.3, 840)       # the lookout's bed
    pelt((-5.5, -6.5, 0.12), 2.6, 1.7, 0.8, 841, 'futro2')
    G = 'kamienie'
    for i, (c, n, s) in enumerate((((-15.8, -13.2, 0), 6, 1.7), ((15.6, -14.6, 0), 5, 1.5), ((37.5, -12.0, T_B), 5, 1.3), ((49.8, -14.0, T_B), 6, 1.4),
                                   ((-44.5, -4.6, T_C), 6, 1.4), ((-31.0, 3.0, T_C), 4, 1.2), ((-45.0, -35.0, 0), 7, 1.8), ((-44.5, -53.0, 0), 5, 1.6))):
        stone_stack(c, n, s, 850 + i)
    G = 'kosci'
    ribcage((31.5, -34.0, 0), 0.75, 9.0, 1.25, 870)
    bone_pile((-9.5, -13.5, 0), 6, 871)
    bone_pile((36.8, -2.5, T_B), 4, 872, 1.2)
    skull((50.5, -7.4, T_B), 1.1, -0.4)


# ---------------------------------------------------------------- the expedition: a warning by the gate
def expedition():
    global G
    G = 'wyprawa'
    # the torn tent: one end still up on its pole, the ridge fallen to the snow, one wall ripped open
    with place((-37.5, -53.0, 0), rz=0.55):
        L, W, H = 9.0, 3.4, 5.4
        ridge = [(-L / 2, 0, H), (-1.4, 0.2, H * 0.86), (1.6, 0.5, H * 0.5), (L / 2, 0.9, 0.7)]
        left = [(-L / 2 - 0.2, -W, 0.05), (-1.4, -W - 0.2, 0.05), (1.6, -W + 0.1, 0.05), (L / 2, -W + 0.6, 0.05)]
        right = [(-L / 2 - 0.2, W, 0.05), (-1.4, W + 0.2, 0.05), (1.6, W + 0.4, 0.05), (L / 2, W + 0.2, 0.05)]

        def sheet(m, q):
            q = [Vector(p) for p in q]
            nrm = (q[1] - q[0]).cross(q[-1] - q[0]).normalized() * 0.07
            hull(m, [p + nrm for p in q] + [p - nrm for p in q])
        for i in range(3):
            sheet('plotno' if i % 2 == 0 else 'plotno2', [left[i], left[i + 1], ridge[i + 1], ridge[i]])
        # the far wall whole at the front, torn to rags behind
        sheet('plotno2', [right[0], right[1], ridge[1], ridge[0]])
        for a, b, c_ in (((-1.4, W * 0.9, 0.9), (0.2, W * 0.62, 1.9), ridge[1]), ((1.6, W * 0.75, 0.6), (0.4, W * 0.4, 2.0), ridge[2]), ((L / 2, W, 0.1), (2.4, W + 0.2, 0.1), ridge[3])):
            sheet('plotno', [a, b, c_])
        sheet('plotno3', [(-L / 2 - 0.25, -W, 0.05), (-L / 2 - 0.25, -0.7, 0.05), (-L / 2 - 0.1, -0.1, H - 0.1)])
        limb('drewno', (-L / 2 + 0.15, 0, -0.3), (-L / 2 + 0.05, 0, H + 0.15), 0.2, 0.15, 5)
        limb('drewno', (4.2, W + 0.9, 0.15), (7.8, W - 1.6, 0.3), 0.18, 0.13, 5)       # the other pole, thrown aside
        for i, (x, y) in enumerate(((-L / 2 - 0.3, -W), (-1.4, -W - 0.4), (-L / 2 - 0.3, W))):
            limb('drewno', (x, y, -0.2), (x - 0.15, y * 1.05, 0.6), 0.12, 0.08, 4)
        rock('snieg', (2.6, -W - 0.2, 0), (3.6, 1.5, 1.3), 900, 11, flat=0.1)
        rock('snieg', (3.6, 1.0, 0.9), (1.8, 1.5, 0.6), 901, 10)
        # inside: a rolled blanket, a fur sleeping bag
        limb('koc', (-3.4, -1.5, 0.45), (-3.0, 0.9, 0.45), 0.45, 0.45, 7)
        pelt((-1.6, -0.8, 0.05), 1.9, 0.9, 1.2, 902, 'futro2')
    # the crushed sled: snapped in two under a giant snowball, its load spilled
    with place((-33.5, -26.0, 0), rz=-0.35):
        for part, (ox, tilt, rz) in enumerate(((-2.6, 0.24, 0.12), (2.9, -0.30, -0.2))):
            with place((ox, 0, 0.35), rz=rz, ry=tilt):
                for sy in (-1.35, 1.35):
                    hull('drewno', [(x, sy + dy, z) for x, z in ((-2.6, -0.1), (2.4, -0.1), (2.4, 0.22), (-2.6, 0.22)) for dy in (-0.14, 0.14)])
                    if part:
                        hull('drewno', [(x, sy + dy, z) for x, z in ((2.2, -0.1), (2.2, 0.22), (3.5, 0.75), (3.4, 1.05)) for dy in (-0.14, 0.14)])
                        hull('drewno', [(x, sy + dy, z) for x, z in ((3.5, 0.75), (3.4, 1.05), (3.75, 1.8), (3.45, 1.8)) for dy in (-0.14, 0.14)])
                    for x in (-1.8, 0.0, 1.8):
                        boxr('drewno', x - 0.12, x + 0.12, sy - 0.12, sy + 0.12, 0.15, 0.8)
                for j in range(3):
                    y = -1.15 + j * 1.15
                    e = 0.8 * ((j * 7 + part * 3) % 3) / 2
                    boxr('deski', -2.5 + (e if part else 0), 2.4 - (0 if part else e), y - 0.5, y + 0.5, 0.78, 0.98)
        ball('snieg', (0.2, 0.2, 2.5), 2.9, 905)
        for i in range(6):
            a = i * 1.05 + 0.3
            rock('snieg2', (0.2 + 3.4 * math.cos(a), 0.2 + 3.2 * math.sin(a), 0.1), (1.0, 0.8, 0.6), 910 + i, 8)
        for i, (x, y, z, rz, s) in enumerate(((5.6, 2.9, 0.6, 0.4, 1.5), (-5.6, -1.6, 0.5, 1.0, 1.3))):
            box('deski', (x, y, z), (s * 1.3, s, s), (0.25 * (i * 2 - 1), 0.15, rz))
            for k in (-0.32, 0.32):
                box('drewno', (x + math.cos(rz) * k * s, y + math.sin(rz) * k * s, z), (0.16, s * 1.06, s * 1.06), (0.25 * (i * 2 - 1), 0.15, rz))
        for i in range(5):
            a = 0.8 + i * 1.3
            box('deski', (4.4 * math.cos(a), 4.0 * math.sin(a), 0.14), (1.8, 0.35, 0.12), (0.1, 0.05, a * 1.7))
        for k in range(3):
            cyl('lina', (6.6, -1.3, 0.05 + k * 0.17), 0.7 - k * 0.08, 0.17, 8)
        # the lantern in the snow, tipped over, still faintly burning
        with place((-2.6, -4.7, 0.75), rz=0.3, ry=0.35):
            box('ogien', (0, 0, 0), (0.62, 0.62, 0.9))
            for dx in (-1, 1):
                for dy in (-1, 1):
                    box('metal', (dx * 0.36, dy * 0.36, 0), (0.11, 0.11, 1.05))
            box('metal', (0, 0, -0.56), (0.85, 0.85, 0.16))
            cyl('metal', (0, 0, 0.5), 0.6, 0.42, 4, 0.14, (0, 0, math.pi / 4))
            LIGHTS.append((tuple(XF @ Vector((-0.3, -0.4, 1.5))), 260, (1.0, 0.62, 0.3)))


def build_scene():
    cliff()
    terraces()
    ramp()
    grotto()
    waterfall()
    ammunition()
    tracks()
    plants()
    home()
    expedition()


# ---------------------------------------------------------------- the render's surroundings (not in the GLB)
def figure(x, y, z, yaw):
    with place((x, y, z), rz=yaw):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def yeti(x, y, z, yaw, throw=False, s=1.0):
    """A yeti's silhouette about 9 studs tall (the game's monster stands here; render only)."""
    with place((x, y, z), rz=yaw):
        with scaled(s):
            for sx in (-1, 1):
                limb('c_yeti2', (sx * 1.0, 0.1, 0), (sx * 0.9, 0.2, 3.2), 0.85, 1.0, 6)
                rock('c_yeti', (sx * 1.0, -0.4, 0.35), (0.8, 1.2, 0.45), 11, 9)
            blob('c_yeti', (0, 0.1, 4.9), (2.0, 1.5, 2.5), 5, 16)
            blob('c_yeti2', (0, 0.35, 6.6), (2.3, 1.4, 1.2), 6, 14)
            blob('c_yeti', (0, -0.5, 7.9), (1.0, 1.0, 1.15), 7, 14)
            blob('c_face', (0, -1.25, 7.8), (0.62, 0.4, 0.75), 8, 10)
            for sx in (-1, 1):
                box('c_eye', (sx * 0.25, -1.66, 8.0), (0.16, 0.08, 0.14))
                sh = (sx * 2.0, 0.1, 6.7)
                el = (sx * 2.9, -0.4, 8.4) if throw else (sx * 2.9, -0.2, 4.6)
                ha = (sx * 1.7, -0.5, 10.6) if throw else (sx * 2.7, -1.0, 2.4)
                limb('c_yeti', sh, el, 0.85, 0.75, 6)
                limb('c_yeti2', el, ha, 0.8, 0.95, 6)
                blob('c_face', ha, (0.6, 0.6, 0.6), 9, 9)
            if throw:
                ball('snieg', (0, -0.5, 11.9), 1.9, 77)


def pine(x, y, z, h, seed):
    fir_ctx = random.Random(seed)
    limb('kora', (x, y, z - 1), (x, y, z + h * 0.4), h * 0.035, h * 0.02, 5)
    for k in range(4):
        t = k / 4
        r = h * 0.28 * (1 - t) + 0.5
        cyl('igly', (x, y, z + h * (0.15 + 0.7 * t)), r, h * 0.3, 7, 0.0, (0, 0, fir_ctx.uniform(0, 3)))
        cyl('c_snow', (x, y, z + h * (0.2 + 0.7 * t)), r * 0.74, h * 0.26, 7, 0.0, (0, 0, fir_ctx.uniform(0, 3)))


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_snow', -1400, 1400, -1400, 1400, -2.0, -0.03)
    for k in range(60):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(95, 330)
        x, y = d * math.cos(a), d * math.sin(a)
        if x < -60 and -95 < y < 0:
            continue
        rock('c_snow2' if k % 3 == 0 else 'c_snow', (x, y, -1.5), (rr.uniform(16, 34), rr.uniform(12, 26), rr.uniform(3, 8)), 3000 + k, 14, flat=0.05)
    # the trail from the gate to the Grotto road in the west
    P = [(-20, -38.5), (-54, -43), (-78, -45), (-110, -52), (-190, -72), (-330, -80)]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        w = 3.4
        strip('c_road', [(x0, y0 + w, 0.0), (x1, y1 + w, 0.0)], [(x0, y0 - w, 0.0), (x1, y1 - w, 0.0)], closed=False)
    # the map's rim behind: high snowy mountains
    for k in range(17):
        x = -330 + k * 41 + rr.uniform(-12, 12)
        y = 105 + rr.uniform(0, 45) + abs(x) * 0.05
        h = rr.uniform(48, 84)
        peak(x, y, -3, h, 38, 34, (rr.uniform(-6, 6), 6), 3200 + k, 'c_rock' if k % 2 else 'c_rock2', 0.55)
    for k in range(60):
        x, y = rr.uniform(-230, 230), rr.uniform(-240, 70)
        if abs(x) < 80 and y > -78 or (x < -60 and -100 < y < 0) or (y < -60 and -130 < x < 60):
            continue
        pine(x, y, 0, rr.uniform(13, 24), 3300 + k)
    for k in range(18):
        a = 2 * math.pi * k / 18 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(750, 1050)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(230, 430) * (0.6 if y < -300 else 1.0)
        q = h * rr.uniform(0.7, 0.95)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), q, h, 6, 0.0, (0, 0, 0.3 * k))
        cyl('c_farsnow', (x, y, h * 0.6 - 5), q * 0.4 * 1.03, h * 0.4 + 1, 6, 0.0, (0, 0, 0.3 * k))
    figure(-26, -36.5, 0, 1.2)
    figure(-58, -46.5, 0, 1.3)
    yeti(13.0, -17.5, 0, -0.35, s=1.05)
    yeti(-20.5, -5.0, path_z(-20.5), -0.6, True)
    yeti(34.5, -11.0, T_B, -0.5, True, 1.05)
    yeti(17, -31, 0, -1.0)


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
    ramp_ = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp_.inputs[0])
    nt.links.new(ramp_.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp_.color_ramp
    stops = [(0.0, '#D6936C'), (0.08, '#A68CA0'), (0.22, '#55628C'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.0


SHOTS = [
    ((-104.0, -104.0, 40.0), (0.0, -8.0, 20.0), 24, 'PERSP'),      # (1) hero 3/4 from the south-west
    ((74.0, -128.0, 86.0), (-2.0, -16.0, 14.0), 26, 'PERSP'),      # (2) 3/4 game camera from the south-east
    ((-11.0, -45.0, 8.0), (3.0, 0.0, 9.5), 24, 'PERSP'),           # (3) the grotto close up
    ((-83.0, -69.0, 5.4), (-3.0, -12.0, 21.0), 22, 'PERSP'),       # (4) player eye on the trail to the gate
    ((0.0, -5.0, 320.0), (0.0, -5.0, 0.0), 0, 'ORTHO'),            # (5) top-down (check only, not committed)
    ((-30.0, -22.0, 40.0), (44.0, 0.0, 17.0), 24, 'PERSP'),        # (6) terraces (check only)
    ((-20.0, -42.0, 9.0), (-40.0, -34.0, 2.0), 20, 'PERSP'),       # (7) expedition (check only)
]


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
    sc.view_settings.exposure = float(arg('--exposure', '0.3'))
    setup_world()
    for name, en, col, rot in (('sun', 2.3, (1.0, 0.62, 0.44), (62, 0, -62)), ('fill', 0.55, (0.5, 0.62, 1.0), (45, 0, 35))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        L.data.energy = en
        L.data.color = col
        L.data.angle = 0.05
        L.rotation_euler = Euler([math.radians(a) for a in rot], 'XYZ')
        sc.collection.objects.link(L)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        o.visible_camera = False
        o.visible_glossy = False
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    keep = '--scratch' not in argv
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if str(i) not in arg('--shots', '1234'):
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 190.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i)) if i < 5 and keep else '/tmp/yeti-probe/s_%d.png' % i
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('jaskinie_yeti')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-22s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', len(LIGHTS), [(tuple(round(c, 1) for c in p), w) for p, w, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    if '--scratch' not in argv:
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
