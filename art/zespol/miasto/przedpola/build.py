"""Forecourts of the big buildings (miasto.przedpola, R26): four yards that fill the bare lawns, version v3 (the ore yard: v4).

    python3 build.py [--only forge,ore,archery,arena] [--render 1,2,3 | cam] [--samples 16] [--pct 100] [--no-glb]

forge   city_yard_forge_01    the Great Forge's store yard: coal bay under a plank roof, ingots, ore cart on rails,
        anvil on a stump, quench trough, slag heap with embers
ore     city_yard_ore_01      ore heap behind a plank stay, barrow, tool rack, crates
archery city_yard_archery_01  three packed-earth lanes between low fences, the shooting line's beam, bow racks, bench, butts
arena   city_yard_arena_01    the Arena's ticket booth, queue barriers, fire basket, pennants

1 Blender unit = 1 stud, Z up, front = -Y, origin = the middle of the yard at ground level; GLB is Y up. One mesh per
material, `prz_<yard>_<part>__<Roblox material>`, colour in the material, no textures, no PointLights. Every yard stands on
a thin pad (top at most 0.3) whose ragged rim goes down to -0.6, for uneven ground."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
PI = math.pi


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


SHOTS = [s for s in (arg('--render', '') or '').split(',') if s]
rng = random.Random(26)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


COL = {  # part: (Roblox material, colour, roughness); the town's own colours, at most 8 per yard
    'ziemia': ('Ground', '#5F5242', 0.98),
    'ziemia_ciemna': ('Ground', '#463C32', 0.98),
    'tor': ('Ground', '#7A6A52', 0.98),
    'kamien': ('Slate', '#7E7A72', 0.92),
    'kamien_ciemny': ('Slate', '#55524C', 0.94),
    'belki': ('Wood', '#3B2A1F', 0.86),
    'deski': ('WoodPlanks', '#6A5139', 0.9),
    'dach': ('Slate', '#343B47', 0.82),
    'gont': ('Slate', '#4B3A35', 0.9),
    'wegiel': ('Slate', '#1F2026', 0.6),
    'zelazo': ('Metal', '#4C5561', 0.5),
    'ruda': ('Slate', '#573D31', 0.92),
    'ruda_ciemna': ('Slate', '#3A2E2A', 0.94),
    'miedz': ('Slate', '#9A6E48', 0.8),
    'ochra': ('Fabric', '#AE8B4C', 0.96),
    'czern': ('Fabric', '#1E1E22', 0.92),
    'skora': ('Fabric', '#8C3326', 0.85),
    'krem': ('Fabric', '#CFC7B6', 0.92),
    'czerwien': ('Fabric', '#6E342D', 0.92),
    'zloto': ('SmoothPlastic', '#C9A050', 0.45),
    'zar': ('Neon', '#D8702C', 0.5),
    'okna': ('Neon', '#FFB35C', 0.5),
}


def material(name, hexc, rough, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


MATS = {k: material(k, h, r, 0.42 if t == 'Neon' else 0) for k, (t, h, r) in COL.items()}

# ------------------------------------------------------------------------------------------------ geometry
GEO = {}
XF = [Matrix()]
U = rng.uniform


class at:
    def __init__(self, x=0, y=0, z=0, yaw=0.0, tilt=0.0, roll=0.0):
        self.m = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @
                  Matrix.Rotation(roll, 4, 'Y'))

    def __enter__(self):
        XF.append(XF[-1] @ self.m)

    def __exit__(self, *a):
        XF.pop()


def solid(m, verts, faces, drop=None):
    """A closed piece: normals turned out, then the faces `drop(normal, centre)` picks are left out."""
    b = bmesh.new()
    vs = [b.verts.new(v) for v in verts]
    for f in faces:
        b.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.normal_update()
    if drop:
        bmesh.ops.delete(b, geom=[f for f in b.faces if drop(f.normal, f.calc_center_median())], context='FACES_ONLY')
    vv, ff = GEO.setdefault(m, ([], []))
    b.verts.index_update()
    o = len(vv)
    vv.extend(XF[-1] @ v.co for v in b.verts)
    ff.extend([v.index + o for v in f.verts] for f in b.faces)
    b.free()


def down(n, c):
    return n.z < -0.9


def ends(n, c):
    return abs(n.z) > 0.9


def loft(m, rings, drop=None, cap0=True, cap1=True):
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i]
         for k in range(len(rings) - 1) for i in range(n)]
    if cap0:
        f.append(list(range(n)))
    if cap1:
        f.append([(len(rings) - 1) * n + i for i in range(n)])
    solid(m, v, f, drop)


def box(m, x0, x1, y0, y1, z0, z1, drop=down, jt=0.0, taper=0.0):
    """jt = wear of the top corners; taper = how much the top draws in."""
    t = taper
    r0 = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    r1 = [(x0 + t, y0 + t, z1), (x1 - t, y0 + t, z1), (x1 - t, y1 - t, z1), (x0 + t, y1 - t, z1)]
    if jt:
        r1 = [tuple(a + U(-jt, jt) for a in p) for p in r1]
    loft(m, [r0, r1], drop)


def frame(p, q, up=(0, 0, 1)):
    t = (Vector(q) - Vector(p)).normalized()
    u = Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0))
    s = t.cross(u).normalized()
    return t, s, s.cross(t)


def beam(m, p, q, w, d=None, up=(0, 0, 1), drop=None, w2=None):
    """A squared timber from p to q (w across, d along `up`; w2 = width at q)."""
    d = d or w
    k = (w2 / w) if w2 else 1
    _, s, u = frame(p, q, up)
    loft(m, [[Vector(c) + s * a * w / 2 * f + u * b * d / 2 * f for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
             for c, f in ((p, 1), (q, k))], drop)


def cyl(m, p, q, r, n=7, r2=None, cap0=True, cap1=True, ph=0.0, drop=None):
    _, s, u = frame(p, q)
    r2 = r if r2 is None else r2
    loft(m, [[Vector(c) + (s * math.cos(ph + 2 * PI * i / n) + u * math.sin(ph + 2 * PI * i / n)) * k for i in range(n)]
             for c, k in ((p, r), (q, r2))], drop, cap0, cap1)


def tube(m, pts, rs, n=4):
    pts = [Vector(p) for p in pts]
    out = []
    for i, p in enumerate(pts):
        _, s, u = frame(pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)])
        out.append([p + (s * math.cos(2 * PI * (k + .5) / n) + u * math.sin(2 * PI * (k + .5) / n)) * rs[i] for k in range(n)])
    loft(m, out)


def lathe(m, n, prof, cx=0, cy=0, drop=down, jt=0.0, ph=None, cap0=True, cap1=True):
    """prof [(radius, z)]; a last radius of 0 makes a tip."""
    ph = PI / n if ph is None else ph
    rs = [[(cx + r * math.cos(ph + 2 * PI * i / n) * (1 + U(-jt, jt)), cy + r * math.sin(ph + 2 * PI * i / n) * (1 + U(-jt, jt)), z)
           for i in range(n)] for r, z in prof if r > 0.01]
    if prof[-1][0] < 0.02:
        k = len(rs) - 1
        v = [p for r in rs for p in r] + [(cx, cy, prof[-1][1])]
        f = [[q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i] for q in range(k) for i in range(n)]
        f += [[k * n + i, k * n + (i + 1) % n, (k + 1) * n] for i in range(n)] + [list(range(n))]
        solid(m, v, f, drop)
    else:
        loft(m, rs, drop, cap0, cap1)


def prism(m, pts, y0, y1, drop=None):
    loft(m, [[(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts]], drop)


def lump(m, x, y, z, r, flat=0.75, drop=down):
    """A broken stone / coal / ore piece: a five-sided block with a skewed top."""
    a = U(0, 6)
    n = 5
    k0 = [U(.8, 1.15) for _ in range(n)]
    ox, oy = U(-.25, .25) * r, U(-.25, .25) * r
    R = [[(x + r * f * k0[i] * math.cos(a + 2 * PI * i / n) + ox * g, y + r * f * k0[i] * math.sin(a + 2 * PI * i / n) + oy * g,
           z + h * r * flat + (U(-.12, .12) * r if g else 0)) for i in range(n)] for f, h, g in ((1, -.35, 0), (.95, .45, .5), (.5, 1.0, 1))]
    loft(m, R, drop)


def heap(m, x, y, z, rx, ry, h, n=11, rows=4, rough=0.22, seed=0, m2=None, share=0.3):
    """A tipped heap: faceted, facets of the second colour in it."""
    rr = random.Random(seed)
    V, F = [], []
    for k in range(rows):
        t = k / rows
        for i in range(n):
            a = 2 * PI * (i + .5 * (k % 2)) / n
            q = (1 - t) ** 0.85 * (1 + rr.uniform(-rough, rough) * (1.0 if k else 0.6))
            V.append((x + rx * q * math.cos(a), y + ry * q * math.sin(a), z + h * (t ** 0.95) + (rr.uniform(-.1, .1) * h if k else 0)))
    V.append((x + rr.uniform(-.1, .1) * rx, y, z + h))
    for k in range(rows - 1):
        for i in range(n):
            j = (i + 1) % n
            a, b, c, d = k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i
            F += ([[a, b, d], [b, c, d]] if k % 2 == 0 else [[a, b, c], [a, c, d]])
    F += [[(rows - 1) * n + i, (rows - 1) * n + (i + 1) % n, len(V) - 1] for i in range(n)]
    F.append(list(range(n)))
    if m2:
        pick = lambda c: math.sin(c.x * 12.9 + c.y * 78.2 + c.z * 37.7) * 437.5 % 1 < share
        solid(m, V, F, lambda q, c: q.z < -.9 or pick(c))
        solid(m2, V, F, lambda q, c: q.z < -.9 or not pick(c))
    else:
        solid(m, V, F, down)


def pad(m, x, y, top=0.2, n=22, seed=1, rough=0.55, p=4.0, bed=None):
    """The yard's thin ground: a ragged superellipse, its rim sloping down to -0.6."""
    rr = random.Random(seed)
    ring = []
    for i in range(n):
        a = 2 * PI * (i + rr.uniform(-.25, .25)) / n
        c, s = math.cos(a), math.sin(a)
        q = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
        ring.append((x * q * c, y * q * s, rr.uniform(0, rough)))
    def R(off, z, w):
        out = []
        for px, py, j in ring:
            l = math.hypot(px, py)
            k = (l - off - j) / l
            out.append((px * k, py * k, z + rr.uniform(-w, w)))
        return out
    loft(m, [R(0.0, -0.6, 0), R(0.25, top * .35, .04), R(0.95, top, 0)], down)


def boards(m, a, b, c, z0, hs, alt=None, axis='x', jt=0.07):
    """A wall of lying boards from a to b, its middle plane at c: every board leans out at its foot over the one below,
    so the seams read; a full core, seen from both sides."""
    z = z0
    for i, h in enumerate(hs):
        e0, e1 = a + U(-jt, jt), b + U(-jt, jt)
        lo, hi = .17 + U(-.02, .03), .08
        R = [[(e0, c - lo, z), (e1, c - lo, z), (e1, c + lo, z), (e0, c + lo, z)],
             [(e0, c - hi, z + h), (e1, c - hi, z + h), (e1, c + hi, z + h), (e0, c + hi, z + h)]]
        if axis == 'y':
            R = [[(y, x, zz) for x, y, zz in q] for q in R]
        loft(alt if alt and i % 3 == 1 else m, R, None if i else down)
        z += h


def lantern(x, y, z, s=1.0, metal='belki', glass='okna'):
    """A standing lantern, its foot at z."""
    lathe(metal, 4, [(.42 * s, z), (.42 * s, z + .14 * s)], x, y)
    lathe(glass, 4, [(.3 * s, z + .14 * s), (.4 * s, z + 1.0 * s)], x, y, ends)
    lathe(metal, 4, [(.6 * s, z + 1.0 * s), (.16 * s, z + 1.42 * s), (0, z + 1.75 * s)], x, y, None)


def flame(x, y, z, s=1.0):
    """Four leaning tongues: a deep orange foot, #FFB35C above it."""
    for a, r, h, o in ((0, .44, 1.75, 0), (2.0, .3, 1.2, .3), (4.1, .28, 1.0, .32), (5.3, .22, .75, .34)):
        cx, cy = x + o * s * math.cos(a), y + o * s * math.sin(a)
        R = [[(cx + r * s * k * math.cos(2 * PI * i / 5 + a + tw) + dx * s, cy + r * s * k * math.sin(2 * PI * i / 5 + a + tw), z + h * s * q)
              for i in range(5)] for k, q, tw, dx in ((.7, 0, 0, 0), (1, .3, .3, .02), (.55, .64, .7, .07))]
        loft('zar', R[:2], ends)
        v = R[1] + R[2] + [(cx + .02 * s, cy + .05 * s, z + h * s)]
        solid('okna', v, [[i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i] for i in range(5)] + [[5 + i, 5 + (i + 1) % 5, 10] for i in range(5)] + [list(range(5))], down)


def firebasket(x, y, h=3.0, metal='zelazo', glow='zar', coal=None):
    for i in range(3):
        a = PI / 2 + 2 * PI * i / 3
        c, s = math.cos(a), math.sin(a)
        beam(metal, (x + c * 1.0, y + s * 1.0, 0.1), (x + c * .38, y + s * .38, h), .2, .2)
    lathe(metal, 8, [(.35, h - .5), (.95, h + .25), (1.12, h + .7), (.98, h + .78)], x, y, None)
    lathe(coal or metal, 6, [(.85, h + .7), (.5, h + 1.0)], x, y)
    flame(x, y, h + .85, 1.15)


def wheel(m, hub, c, ax, r, w, n=10, spokes=True):
    """A cart wheel: a disc of planks with an iron tyre standing proud."""
    c, a = Vector(c), Vector(ax)
    cyl(m, c - a * w / 2, c + a * w / 2, r, n)
    cyl(hub, c - a * (w / 2 + .1), c + a * (w / 2 + .1), r * .28, 6)


# ======================================================================================================== forge
def shed(x0, x1, y0, y1, zf, zb):
    """One roof plane of broad shingles from the eave y0 up to the ridge y1: every other course shifted by half a
    shingle, their feet ragged."""
    n, k = 5, 4
    nz = Vector((0, -(zb - zf), abs(y1 - y0) * (1 if y1 > y0 else -1))).normalized()
    nz = nz if nz.z > 0 else -nz
    for i in range(n):
        a, b = i / n, (i + 1) / n
        T = [0] + [(j + .5 * (i % 2 == 0) + U(-.1, .1)) / k for j in range(0 if i % 2 == 0 else 1, k)] + [1]
        cuts = [x0 + (x1 - x0) * t for t in T]
        cuts[0] += U(-.1, .1)
        cuts[-1] += U(-.1, .1)
        for j in range(len(cuts) - 1):
            e = U(-.055, .0) if i else U(-.1, .02)
            P = lambda x, t: Vector((x, y0 + (y1 - y0) * t, zf + (zb - zf) * t))
            A, B, C, D = P(cuts[j], a + e), P(cuts[j + 1], a + e), P(cuts[j + 1], b), P(cuts[j], b)
            up = U(.15, .26)
            loft('belki' if (i * 3 + j * 2) % 9 == 0 else 'gont', [[A, B, C, D], [A + nz * up, B + nz * up, C + nz * .05, D + nz * .05]])


def shovel(p, q, m='deski', head='zelazo'):
    """Handle from the grip q down to p; the blade goes on past p."""
    p, q = Vector(p), Vector(q)
    beam(m, p, q, .16, drop=None)
    t = (p - q).normalized()
    beam(head, p - t * .1, p + t * 1.0, .62, .07, w2=.36)


def pick(p, q, m='deski', head='zelazo'):
    """A pickaxe standing on its head at p, the handle up to q: a curved head."""
    p, q = Vector(p), Vector(q)
    beam(m, p, q, .17)
    t, s, u = frame(p, q)
    tube(head, [p + s * -1.05 + t * .42, p + s * -.55 + t * .1, p, p + s * .55 + t * .1, p + s * 1.05 + t * .42],
         [.05, .13, .19, .13, .05], 4)


def ingot(m, x, y, z, l=1.7, w=.62, h=.42):
    r0 = [(x - w / 2, y - l / 2, z), (x + w / 2, y - l / 2, z), (x + w / 2, y + l / 2, z), (x - w / 2, y + l / 2, z)]
    d = .1
    r1 = [(x - w / 2 + d, y - l / 2 + d, z + h), (x + w / 2 - d, y - l / 2 + d, z + h), (x + w / 2 - d, y + l / 2 - d, z + h),
          (x - w / 2 + d, y + l / 2 - d, z + h)]
    loft(m, [r0, r1], down)


def forge():
    pad('ziemia_ciemna', 9.3, 6.3, .2, seed=3)
    # worn flags in front of the anvil and along the rails, kerb stones
    for x, y, r in ((-3.2, -3.9, .95), (-1.5, -4.2, .8), (-.4, -2.5, .7), (-4.9, -3.6, .7), (-2.2, -.1, .8), (-.2, -.7, .6),
                    (-6.9, -4.9, .55), (1.0, -4.9, .6)):
        a = U(0, 6)
        k = [U(.75, 1.1) for _ in range(6)]
        loft('kamien', [[(x + r * g * k[i] * 1.2 * math.cos(a + i * PI / 3), y + r * g * k[i] * math.sin(a + i * PI / 3), z)
                         for i in range(6)] for g, z in ((1, .1), (.93, .29))], down)
    # --- the coal bay under its roof
    X0, X1, Y0, Y1 = -8.3, -1.6, .9, 5.3
    YM, ZE, ZR = (Y0 + Y1) / 2, 5.75, 8.7
    for x in (X0, X1):
        for y in (Y0, Y1):
            box('belki', x - .24, x + .24, y - .24, y + .24, .0, 5.7, drop=ends)
        beam('belki', (x, Y0 - .3, 5.75), (x, Y1 + .3, 5.75), .36, .36)
        for y, s_ in ((Y0, -1), (Y1, 1)):
            beam('belki', (x, y + s_ * .85, ZE - .15), (x, YM, ZR - .22), .3, .3, up=(0, 0, 1))
        s = 1 if x == X0 else -1
        beam('belki', (x + s * .1, Y0, 4.2), (x + s * 1.35, Y0, 5.55), .26, .26, up=(0, 1, 0))
        o = -s * .05
        loft('deski', [[(x + o + d, Y0, 5.8), (x + o + d, Y1, 5.8), (x + o + d, Y1, 6.52), (x + o + d, YM, ZR + .02), (x + o + d, Y0, 6.52)] for d in (-.08, .08)])
        box('kamien', x - .48, x + .48, Y0 - .48, Y0 + .48, .05, .62, jt=.05, taper=.06)
    box('belki', X0 - .5, X1 + .5, Y0 - .2, Y0 + .2, 5.45, 5.8, drop=None)
    box('belki', X0 - .5, X1 + .5, Y1 - .2, Y1 + .2, 5.45, 5.8, drop=None)
    shed(X0 - .85, X1 + .85, Y0 - 1.05, YM, ZE - .25, ZR)
    shed(X0 - .85, X1 + .85, Y1 + 1.05, YM, ZE - .25, ZR)
    beam('belki', (X0 - 1.0, YM, ZR + .16), (X1 + 1.0, YM, ZR + .16), .42, .34)
    boards('deski', X0, X1, Y1 - .1, .12, (.62, .58, .66, .6, .62), 'belki')
    for x in (X0, X1):
        boards('deski', Y0 + .2, Y1 - .1, x, .12, (.62, .58, .66, .5), 'belki', 'y')
    boards('deski', X0 + .2, X1 - .2, Y0, .12, (.6,))
    heap('wegiel', (X0 + X1) / 2 - .3, 3.3, .15, 3.6, 2.25, 2.75, n=11, rows=4, rough=.12, seed=5)
    for x, y, z, r in ((-6.6, 2.0, 1.1, .5), (-5.1, 1.8, 1.3, .55), (-3.4, 2.1, 1.05, .5), (-4.4, 2.6, 2.2, .5), (-6.0, 3.0, 2.2, .45),
                       (-2.6, 2.8, 1.0, .4), (-7.3, 2.6, .9, .4), (-4.3, -.1, .3, .38), (-3.2, .1, .28, .26), (-5.6, .0, .28, .3),
                       (-1.0, .3, .28, .24), (-6.5, -.3, .26, .22), (-3.8, -.8, .26, .2)):
        lump('wegiel', x, y, z, r)
    shovel((-6.95, .35, .95), (-7.5, .72, 3.9))
    # the bay's lantern: a bracket board on the front post, the lantern standing on it
    box('belki', X1 - .42, X1 + .42, Y0 - .95, Y0 - .2, 3.7, 3.9, drop=None)
    beam('belki', (X1, Y0 - .22, 2.9), (X1, Y0 - .8, 3.75), .22, .22, up=(1, 0, 0))
    lantern(X1, Y0 - .58, 3.9, .95, 'zelazo', 'zar')
    # --- slag heap with embers
    heap('wegiel', 1.9, 3.7, .12, 2.1, 1.8, 1.45, n=10, rows=3, rough=.2, seed=9, m2='kamien', share=.2)
    for x, y, z, r in ((1.2, 2.55, .85, .42), (2.5, 2.6, .8, .36), (1.8, 3.1, 1.25, .4), (.65, 3.2, .8, .3), (2.9, 3.4, .8, .32), (1.7, 2.0, .35, .27)):
        lump('zar', x, y, z, r * .82)
    for x, y, z, r in ((1.6, 2.35, .55, .42), (2.1, 2.75, 1.05, .4), (.9, 2.75, .75, .36), (3.1, 2.7, .45, .4), (2.4, 2.05, .3, .32), (.35, 2.4, .3, .3), (1.5, 3.0, 1.3, .3)):
        lump('wegiel', x, y, z, r)
    # --- ingots on skids: a pyramid, one just out of the mould
    with at(6.2, 3.3, 0, -.12):
        for y in (-1.45, -.35, .75, 1.8):
            box('belki', -2.3, 2.3, y - .16, y + .16, .1, .5, drop=None)
        z = .5
        for k, n in enumerate((6, 5, 4, 2)):
            for i in range(n):
                for y in (-.55, 1.2):
                    if k == 3 and y > 0:
                        continue
                    ingot('zelazo', (i - (n - 1) / 2) * .68 + U(-.03, .03), y + U(-.05, .05), z)
            z += .42
        with at(-.1, 1.2, .5 + 3 * .42, .22):       # the last one, lying flat on the rear half of the third layer
            ingot('zelazo', 0, 0, 0, 1.7)
    # --- the ore cart on its short track
    with at(4.6, -2.7, .0, .14):
        for y in (-1.0, 1.0):
            beam('zelazo', (-3.6, y, .46), (4.0, y, .46), .17, .24, drop=down)
        for i in range(6):
            x = -3.1 + i * 1.3
            box('belki', x - .24, x + .24, -1.6 + U(-.12, .12), 1.6 + U(-.12, .12), .05, .34, jt=.02)
        # buffer stop
        for y in (-1.0, 1.0):
            beam('belki', (3.7, y, .1), (3.7, y, 1.75), .36, .36, drop=down)
            beam('belki', (4.45, y, .2), (3.75, y, 1.35), .26, .26, up=(0, 1, 0))
        beam('belki', (3.5, -1.6, 1.45), (3.5, 1.6, 1.45), .42, .42)
        with at(-.4, 0, 0):
            for x in (-.95, .95):
                for s in (-1, 1):
                    cyl('zelazo', (x, s * .86, 1.02), (x, s * 1.12, 1.02), .46, 9)
                cyl('belki', (x, -.86, 1.02), (x, .86, 1.02), .12, 4, cap0=False, cap1=False)
            box('belki', -1.75, 1.75, -.8, .8, 1.3, 1.55, drop=None)
            R = lambda ex, ey, z: [(-ex, -ey, z), (ex, -ey, z), (ex, ey, z), (-ex, ey, z)]
            zs = (1.55, 2.2, 2.85, 3.4)
            for i in range(3):
                f = lambda z: (1.35 + (z - 1.55) * .3, .85 + (z - 1.55) * .22)
                a, b = f(zs[i]), f(zs[i + 1])
                o = .05 if i == 1 else 0
                loft('deski' if i != 1 else 'belki', [R(a[0] + o, a[1] + o, zs[i]), R(b[0] + o, b[1] + o, zs[i + 1])], ends)
            loft('zelazo', [R(1.97, 1.33, 3.3), R(2.0, 1.36, 3.52), R(1.7, 1.06, 3.52), R(1.68, 1.04, 3.2)], None, False, False)
            for x in (-1.15, 1.15):
                for s in (-1, 1):
                    beam('zelazo', (x * .93, s * .9, 1.5), (x * 1.0, s * 1.33, 3.35), .2, .1, up=(0, 1, 0), drop=lambda n, c: abs(n.z) > .9)
            box('gont', -1.7, 1.7, -1.06, 1.06, 3.2, 3.3)
            heap('gont', 0, 0, 3.2, 1.72, 1.08, .8, n=8, rows=2, rough=.12, seed=2)
            for x, y, z, r in ((-.75, -.3, 0, .46), (.5, -.42, 0, .46), (.05, .15, 0, .5), (1.05, .2, 0, .4), (-1.0, .35, 0, .38), (-.2, -.6, 0, .3)):
                z = 3.2 + .8 * max(0, 1 - math.hypot(x / 1.72, y / 1.08)) + .02        # bedded in the heap's own slope
                lump('kamien' if r == .4 else 'gont', x, y, z, r)
            beam('belki', (1.75, 0, 1.42), (2.75, 0, 1.5), .22, .22)
    for x, y, r in ((2.0, -4.6, .36), (3.1, -5.0, .28), (6.8, -4.9, .34), (1.6, -3.7, .22)):
        lump('gont', x, y, .28, r)
    # --- the anvil on its stump
    with at(-3.0, -2.2, 0, -.18):
        lathe('belki', 9, [(1.12, .1), (.95, .5), (.9, 1.75)], drop=down, jt=.05)
        lathe('kamien', 9, [(1.02, 1.28), (1.01, 1.52)], drop=down)
        lathe('deski', 9, [(.8, 1.76), (.78, 1.79)])
        prism('zelazo', [(-.75, 1.78), (.75, 1.78), (.62, 2.0), (.36, 2.12), (.36, 2.42), (.62, 2.6), (.95, 2.68), (.95, 3.05), (-.85, 3.05),
                         (-.85, 2.72), (-.4, 2.5), (-.36, 2.12), (-.62, 2.0)], -.36, .36)
        loft('zelazo', [[(-.84, -.3, 2.72), (-.84, .3, 2.72), (-.84, .3, 3.04), (-.84, -.3, 3.04)],
                        [(-1.4, -.2, 2.82), (-1.4, .2, 2.82), (-1.4, .2, 3.04), (-1.4, -.2, 3.04)],
                        [(-1.95, -.04, 2.98), (-1.95, .04, 2.98), (-1.95, .04, 3.05), (-1.95, -.04, 3.05)]])
        for y in (-.35, .35):       # worn bright edges of the face, heel, waist foot and horn
            beam('kamien', (-.88, y, 3.03), (.97, y, 3.03), .1, .1)
        beam('kamien', (.95, -.4, 3.03), (.95, .4, 3.03), .1, .1)
        beam('zar', (.1, -.12, 3.11), (1.35, -.2, 3.11), .24, .12)      # the bar being worked
        beam('zelazo', (1.3, -.2, 3.11), (2.2, -.25, 3.13), .2, .11)
        # the sledge: its head on the ground, the handle on the stump
        beam('deski', (1.5, -.75, .5), (.72, .15, 2.0), .15)
        with at(1.55, -.82, .22, -.86):
            box('zelazo', -.5, .5, -.28, .28, .0, .55, drop=down)
    # --- the quench trough, hollowed from a log
    with at(-6.6, -2.7, 0, .3):
        for x in (-1.35, 1.35):
            box('belki', x - .22, x + .22, -.85, .85, .1, .55)
        P = [(-.95, 1.75), (-1.0, 1.1), (-.7, .55), (.7, .55), (1.0, 1.1), (.95, 1.75), (.7, 1.75), (.6, 1.4), (-.6, 1.4), (-.7, 1.75)]
        loft('deski', [[(x, y, z) for y, z in P] for x in (-2.1, 2.1)])
        for x in (-2.1, 1.9):
            box('belki', x, x + .2, -.98, .98, .6, 1.78, drop=None)
        box('zelazo', -1.92, 1.92, -.68, .68, 1.4, 1.58, drop=lambda n, c: n.z < .9)
        for x in (-1.2, 1.2):
            loft('kamien', [[(x - .1, y * 1.03, z * 1.0 - (.02 if z < .6 else 0)) for y, z in P[:6]], [(x + .1, y * 1.03, z - (.02 if z < .6 else 0)) for y, z in P[:6]]])
        beam('zelazo', (.2, -.2, 1.5), (.75, -1.05, 2.6), .1)      # tongs left in the water
        beam('zelazo', (.25, -.1, 1.5), (.98, -.98, 2.55), .1)
    # kerb: a few big stones at the pad's corners
    for x, y, r in ((-8.4, -5.0, .6), (8.6, .9, .55), (8.2, 5.3, .7), (4.0, 5.4, .45), (-8.9, .1, .4)):
        lump('kamien', x, y, .15, r)


# ========================================================================================================== ore
def spoked(c, r, w=.24, n=12, spokes=7):
    """The barrow's wheel in its xz plane: an iron tyre, wooden felloes set back in it, seven spokes, an iron nave."""
    with at(*c):
        ring = lambda q, y: [(q * math.cos(2 * PI * i / n), y, q * math.sin(2 * PI * i / n)) for i in range(n)]
        for m, ro, ri, h in (('zelazo', r, r - .07, w / 2), ('belki', r - .06, r - .19, w / 2 - .04)):
            v = ring(ro, -h) + ring(ro, h) + ring(ri, h) + ring(ri, -h)
            solid(m, v, [[k * n + i, k * n + (i + 1) % n, (k + 1) % 4 * n + (i + 1) % n, (k + 1) % 4 * n + i] for k in range(4) for i in range(n)])
        for i in range(spokes):
            a = 2 * PI * i / spokes + .2
            beam('deski', (.1 * math.cos(a), 0, .1 * math.sin(a)), ((r - .15) * math.cos(a), 0, (r - .15) * math.sin(a)), .1, .12, up=(0, 1, 0), drop=None)
        cyl('belki', (0, -.17, 0), (0, .17, 0), .19, 8)
        cyl('zelazo', (0, -.27, 0), (0, .27, 0), .11, 6)


def crate(x, y, z, w, d, h, yaw=0.0, open_=False, fill=None):
    """Lying boards between four corner posts; no diagonal and no middle batten."""
    with at(x, y, z, yaw):
        for i in range(3):
            o = .04 if i == 1 else 0
            R = lambda e, z_: [(-w / 2 + e, -d / 2 + e, z_), (w / 2 - e, -d / 2 + e, z_), (w / 2 - e, d / 2 - e, z_), (-w / 2 + e, d / 2 - e, z_)]
            loft('deski', [R(.02 - o * .5, h * i / 3), R(.1 - o * .5, h * (i + 1) / 3)], down if not open_ else (lambda q, c, l=i == 2: q.z < -.9 or (l and q.z > .9)))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('belki', sx * (w / 2 - .09) - .13, sx * (w / 2 - .09) + .13, sy * (d / 2 - .09) - .13, sy * (d / 2 - .09) + .13, 0, h + .05, drop=down)
        if open_:
            for a in ((-w / 2, w / 2, -d / 2, -d / 2 + .16), (-w / 2, w / 2, d / 2 - .16, d / 2), (-w / 2, -w / 2 + .16, -d / 2 + .1, d / 2 - .1), (w / 2 - .16, w / 2, -d / 2 + .1, d / 2 - .1)):
                box('deski', *a, h - .5, h + .02, drop=down)
            box(fill, -w / 2 + .1, w / 2 - .1, -d / 2 + .1, d / 2 - .1, h - .35, h - .25)
            for i in range(5):
                lump(fill if i % 3 else 'miedz', U(-.3, .3) * w, U(-.3, .3) * d, h - .12, U(.28, .4))
        else:
            for yy in (-d / 4, d / 4):
                box('belki', -w / 2 + .1, w / 2 - .1, yy - .13, yy + .13, h, h + .1)


def ore():
    pad('ziemia', 5.3, 4.3, .2, n=20, seed=8, rough=.45, p=7)
    # the plank stay behind the heap, a corner
    for x, h in ((-4.5, 3.3), (-2.0, 3.5), (.5, 3.2)):
        box('belki', x - .2, x + .2, 3.35, 3.75, 0, h, jt=.06)
    boards('belki', -4.75, .8, 3.18, .1, (.62, .56, .66, .52, .56))
    box('belki', -4.7, -4.3, .55, .95, 0, 2.7, jt=.06)
    boards('belki', .6, 3.1, -4.25, .1, (.62, .56, .66, .4), None, 'y')
    heap('ruda', -1.9, 1.05, .1, 2.75, 2.35, 3.15, n=12, rows=5, rough=.13, seed=14, m2='ruda_ciemna', share=.3)
    # v4: three copper pieces only, pressed into the slope (their former neighbours are plain ore now)
    for x, y, z, r, m in ((-2.55, -.08, 1.68, .42, 'miedz'), (-1.6, -.75, .8, .55, 'ruda_ciemna'), (-.5, -.35, .85, .5, 'ruda'), (-2.7, -.88, .6, .41, 'miedz'),
                          (-1.15, .28, 2.02, .39, 'miedz'), (-1.75, .85, 2.62, .46, 'ruda'), (.3, .7, .75, .5, 'ruda'), (-3.5, .5, .9, .5, 'ruda_ciemna'),
                          (-3.2, -1.6, .3, .38, 'ruda_ciemna'), (-1.7, -1.35, .28, .3, 'ruda_ciemna'), (-.1, -.95, .3, .36, 'ruda'), (.75, -.4, .28, .34, 'ruda_ciemna'),
                          (-2.4, -1.75, .28, .24, 'ruda'), (.9, 1.5, .4, .4, 'ruda'), (-3.05, .75, 1.7, .42, 'ruda')):
        lump(m, x, y, z, r)
    shovel((-3.05, -.35, 1.55), (-3.75, -1.55, 4.0))
    # the barrow
    with at(1.85, -2.3, 0, -2.95):
        spoked((0, 0, .76), .6)
        for s in (-1, 1):
            beam('belki', (-.12, s * .32, .76), (4.3, s * .82, 1.35), .18, .2)
            beam('belki', (2.75, s * .62, 1.1), (2.9, s * .72, .06), .18, .2)
        R = lambda x0, x1, e, z: [(x0, -e, z), (x1, -e, z), (x1, e, z), (x0, e, z)]
        loft('deski', [R(.75, 2.75, .55, 1.05), R(.35, 3.0, .95, 2.05)], lambda n, c: n.z > .9)
        loft('belki', [R(.3, 3.05, 1.0, 1.95), R(.28, 3.07, 1.02, 2.12), R(.48, 2.88, .84, 2.12), R(.55, 2.8, .78, 1.8)], None, False, False)
        box('ruda', .5, 2.85, -.82, .82, 1.8, 1.9)
        heap('ruda', 1.7, 0, 1.75, 1.25, .85, .85, n=8, rows=2, rough=.1, seed=4)
        lump('ruda_ciemna', 1.35, -.2, 2.3, .42)
        lump('miedz', 2.15, .15, 2.24, .26)
        lump('ruda_ciemna', 1.65, .38, 2.25, .32)
    # the tool rack: two slanted posts, the tools stand on their heads against the top rail
    with at(2.9, 2.55, 0, -.3):
        for x in (-1.75, 1.75):
            beam('belki', (x, .55, .0), (x, .25, 3.3), .3, .3)
            beam('belki', (x, 1.15, .1), (x, .38, 2.5), .22, .22, up=(1, 0, 0))
        beam('belki', (-2.05, .25, 3.3), (2.05, .25, 3.3), .34, .34)
        box('belki', 1.4, 2.1, -.1, .6, 3.47, 3.62, drop=None)
        lantern(1.75, .25, 3.62, .85, 'zelazo')
        box('belki', -1.6, 1.6, .3, .6, .1, .45)
        for x, k in ((-1.15, 'p'), (-.2, 's'), (.5, 's'), (1.2, 'h')):
            p, q = Vector((x, -.75, .5)), Vector((x + U(-.08, .08), .1, 4.15 + U(-.25, .25)))
            if k == 'p':
                pick((x, -.7, .32), q)
            elif k == 's':
                shovel(p + (q - p).normalized() * .75, q)
            else:
                beam('deski', p, q, .17)
                with at(x, -.8, .18):
                    box('zelazo', -.3, .3, -.5, .5, 0, .58, drop=None)
    # crates: one shut, one open with sorted ore
    crate(3.9, -.05, .2, 1.75, 1.6, 1.4, .12)      # v4: both half a stud back, the front one was on the pad's rim
    crate(3.9, -2.0, .2, 1.7, 1.5, 1.15, .3, True, 'ruda')
    lump('ruda_ciemna', -4.2, -2.9, .15, .5)
    lump('ruda_ciemna', 4.6, 3.4, .15, .45)


# ====================================================================================================== archery
def bow(x, y, z, l=3.7, m='deski'):
    """A strung bow lying along local x, its belly up, the string level below it."""
    with at(x, y, z):
        P = [(l / 2 * t, 0, .74 - .74 * abs(t) ** 1.7 + (.16 if abs(t) > .95 else 0)) for t in (-1, -.8, -.5, -.18, .18, .5, .8, 1)]
        tube(m, P, [.06, .1, .13, .15, .15, .13, .1, .06], 4)
        cyl('czern', (-.24, 0, .72), (.24, 0, .72), .17, 5)
        beam('ochra', (P[0][0] + .06, 0, .1), (P[-1][0] - .06, 0, .1), .045, .045, drop=ends)


def arrow_ends(x, y, z, n=4, s=.2):
    """Fletched ends standing out of a quiver."""
    for i in range(n):
        a = 2 * PI * i / n + .4
        px, py = x + s * math.cos(a), y + s * math.sin(a)
        beam('deski', (px, py, z - .1), (px, py, z + .45), .06, drop=ends)
        box('czern' if i % 2 else 'ochra', px - .035, px + .035, py - .12, py + .12, z + .35, z + .85, drop=None, taper=.02)


def quiver(x, y, z, tilt=0.0, yaw=0.0):
    with at(x, y, z, yaw, tilt):
        lathe('skora', 6, [(.22, 0), (.33, 1.75)], drop=down)
        lathe('belki', 6, [(.36, 1.55), (.37, 1.8)], drop=ends)
        arrow_ends(0, 0, 1.8)


def bowrack():
    """A low rack along local x, its face to -y: A-frames at both ends, a top rail, three bows lying one over the other
    on pegs below the rail, two quivers on the foot board."""
    for s in (-1, 1):
        for q in (-1, 1):
            beam('belki', (s * 1.75, q * .8, -.1), (s * 1.75, q * .08, 3.95), .28, .28, up=(1, 0, 0))
        beam('belki', (s * 1.75, -.62, .75), (s * 1.75, .62, .75), .2, .2)
    beam('belki', (-2.1, 0, 4.0), (2.1, 0, 4.0), .4, .36)
    for z in (1.75, 2.45, 3.15):
        y = -.8 + .72 * (z + .1) / 4.05
        beam('belki', (-1.75, y + .02, z - .1), (1.75, y + .02, z - .1), .14, .16)
    for z, m in ((1.45, 'deski'), (2.15, 'belki'), (2.85, 'deski')):
        bow(0, -.8 + .72 * (z + .3) / 4.05 - .28, z, 3.7, m)
    box('deski', -1.7, 1.7, -.5, .5, .6, .74, drop=None)


def butt(x, y, arrows=3):
    """A thick square mat of pressed straw, leaning back on a tripod: two spread front legs, one behind; a broad painted
    face with a red middle (the Lodge's own range next door has round boards)."""
    with at(x, y, .1, U(-.04, .04)):
        CZ, H = 3.25, 1.62
        for s in (-1, 1):
            beam('deski', (s * 1.9, -.7, 0), (s * .42, .5, 5.75), .32, .32, up=(0, 1, 0), drop=down)
        beam('deski', (0, 1.3, 0), (0, .66, 5.6), .3, .3, up=(0, 1, 0), drop=down)
        box('deski', -1.85, 1.85, -.78, .1, 1.3, 1.6, drop=None)       # the ledge the mat stands on
        with at(0, -.2, CZ, 0, -.1):
            for i in range(4):          # rolls of straw, sewn together
                z0, z1 = -H + i * H / 2, -H + (i + 1) * H / 2
                e = U(-.04, .04)
                loft('ochra', [[(-1.7, -.26, z0), (1.7, -.26, z0), (1.7, .26, z0), (-1.7, .26, z0)],
                               [(-1.78 + e, -.36, (z0 + z1) / 2), (1.78 + e, -.36, (z0 + z1) / 2), (1.78 + e, .36, (z0 + z1) / 2), (-1.78 + e, .36, (z0 + z1) / 2)],
                               [(-1.7, -.26, z1), (1.7, -.26, z1), (1.7, .26, z1), (-1.7, .26, z1)]],
                     lambda q, c, i=i: abs(q.z) > .97 and not (i == 3 and q.z > 0))
            for r, m, d in ((1.46, 'czern', .42), (1.06, 'ochra', .47), (.62, 'skora', .53)):
                cyl(m, (0, -.2, 0), (0, -d, 0), r, 14, cap0=False)
            for i in range(arrows):
                px, pz = U(-.75, .75), U(-.7, .75)
                q = Vector((px + U(-.12, .12), -1.9, pz + U(.1, .3)))
                p = Vector((px, -.45, pz))
                beam('deski', p, q, .08, drop=None)
                d = (q - p).normalized()
                beam('czern', q - d * .45, q + d * .05, .05, .28)


def pennant(m, x, y, z0, z1, l, h, trim=None, wave=.25, sg=1, tip=.30):
    """A flag flying straight off its pole, tapered; no cross-arm."""
    n = 4
    T, B = [], []
    for i in range(n + 1):
        t = i / n
        yy = y + wave * math.sin(t * 5.2) * t
        T.append((x + sg * l * t, yy, z1 - h * .16 * t - .1 * math.sin(t * 4)))
        B.append((x + sg * l * t, yy, z1 - h + h * (tip * t) - .1 * math.sin(t * 4)))
    def strip(mm, A, C, off):
        for i in range(n):
            loft(mm, [[Vector(p) + Vector((0, -off, 0)) for p in (A[i], A[i + 1], C[i + 1], C[i])],
                      [Vector(p) + Vector((0, off, 0)) for p in (A[i], A[i + 1], C[i + 1], C[i])]],
                 lambda q, c: abs(q.x) > .85 and sg * (c.x - x) < l * .95)
    lerp = lambda A, C, f: [tuple(Vector(a).lerp(Vector(c), f)) for a, c in zip(A, C)]
    strip(m, T, B, .035)
    if trim:
        strip(trim, lerp(T, B, .38), lerp(T, B, .6), .07)


def archery():
    pad('ziemia_ciemna', 7.5, 12.3, .16, n=28, seed=21, rough=.5, p=9)
    LX = (-4.3, 0, 4.3)
    for i, x in enumerate(LX):      # the lanes, each worn a little differently
        rr = random.Random(40 + i)
        n = 8
        L = [(x - 1.72 + rr.uniform(-.16, .16), -5.2 + 14.1 * k / n) for k in range(n + 1)]
        Rr = [(x + 1.72 + rr.uniform(-.16, .16), -5.2 + 14.1 * k / n) for k in range(n + 1)]
        P = L + Rr[::-1]
        loft('tor', [[(a, b, .05) for a, b in P], [(a, b, .28) for a, b in P]], down)
    # low fences between them: a half-log on short stakes, a ground board under it
    for x in (-6.45, -2.15, 2.15, 6.45):
        ys = [-4.7, -1.5, 1.7, 4.9, 8.1]
        for y in ys:
            box('belki', x - .16, x + .16, y - .16, y + .16, 0, 1.28 + U(-.05, .05), drop=ends)
        zz = [1.36 + U(-.07, .07) for _ in ys]
        for k in range(4):
            a, b = ys[k] - (.35 if k == 0 else 0), ys[k + 1] + (.35 if k == 3 else 0)
            beam('deski', (x + U(-.05, .05), a, zz[k]), (x + U(-.05, .05), b, zz[k + 1]), .36, .24)
        box('deski', x - .07, x + .07, ys[0], ys[-1], .1, .52, drop=down)
    # the shooting line: a hewn beam across all lanes, held by stakes
    beam('belki', (-6.9, -6.1, .42), (6.9, -6.1, .42), .55, .55, up=(0, 0, 1))
    box('ochra', -6.7, 6.7, -6.24, -5.96, .66, .72)
    for x in (-6.0, -2.15, 2.15, 6.0):
        for y in (-6.5, -5.7):
            box('belki', x - .13, x + .13, y - .1, y + .1, .0, .92, jt=.04)
    for x, y in ((-6.95, -6.1), (6.95, -6.1)):     # end posts with a lantern on top
        box('belki', x - .24, x + .24, y - .24, y + .24, 0, 4.4, drop=ends)
        lathe('belki', 4, [(.3, 4.1), (.55, 4.4)], x, y, None)
        lantern(x, y, 4.4, 1.0)
    # the racks stand along the lanes at the yard's sides, faces to the middle; the bench in the front right corner:
    # x -4.6..2.7 stays free from the front edge to the shooting line
    with at(-5.5, -8.4, .1, PI / 2 - .06):
        bowrack()
    with at(5.5, -8.4, .1, -PI / 2 + .06):
        bowrack()
    quiver(-5.35, -10.85, .12)       # one quiver by the left rack's near end, one on the bench
    with at(4.4, -11.2, .12, .0):
        box('deski', -1.7, 1.7, -.44, -.02, 1.3, 1.5, drop=None, jt=.03)
        box('deski', -1.65, 1.75, .03, .46, 1.3, 1.5, drop=None, jt=.03)
        for x in (-1.25, 1.25):
            box('belki', x - .16, x + .16, -.38, .4, -.35, 1.3, drop=ends)
        beam('belki', (-1.25, 0, .5), (1.25, 0, .5), .16, .24)
        quiver(1.15, .0, 1.5)
    # the butts, a dark backstop of boards behind them
    for x, a in zip(LX, (2, 2, 3)):
        butt(x, 9.3, arrows=a)
    for x in (-6.5, -2.15, 2.15, 6.5):
        box('belki', x - .2, x + .2, 11.0, 11.4, 0, 5.75 + U(-.15, .15), jt=.06)
    hs = (1.05, .95, 1.1, 1.0, 1.05)
    for k in range(3):
        z = .15
        for i, h in enumerate(hs):
            if (k, i) in ((1, 4),):
                z += h
                continue
            x0, x1 = (-6.6, -2.15, 2.15)[k], (-2.15, 2.15, 6.6)[k]
            o = (0, .05, .02)[(i + k) % 3]
            box('belki', x0 + (U(-.1, .1) if k == 0 else 0), x1 + (U(-.1, .1) if k == 2 else 0), 10.78 - o, 11.0, z, z + h,
                drop=lambda n, c, l=(i == len(hs) - 1 or k == 1 and i == 3): n.z < -.9 or (n.z > .9 and not l))
            z += h


# ======================================================================================================== arena
def slate_slope(e0, e1, r0, r1, rows, tone='dach', over=0.12, seed=0, lip='belki'):
    """One roof plane in courses, every course proud of the next, broken into slates."""
    e0, e1, r0, r1 = map(Vector, (e0, e1, r0, r1))
    nrm = (e1 - e0).cross(r0 - e0).normalized()
    if nrm.z < 0:
        nrm = -nrm
    rr = random.Random(seed)
    for k in range(rows):
        a, b = k / rows, (k + 1) / rows
        w = ((e1 - e0) * (1 - a) + (r1 - r0) * a).length
        n = max(1, round(w / 2.2))
        cuts = [0] + [(i + rr.uniform(-0.2, 0.2)) / n for i in range(1, n)] + [1]
        for i in range(n):
            P = lambda s, t: (e0.lerp(e1, s)).lerp(r0.lerp(r1, s), t)
            c0, c1, up = cuts[i], cuts[i + 1], over * rr.uniform(0.8, 1.3)
            A, B, C, D = P(c0, a) + nrm * up, P(c1, a) + nrm * up, P(c1, b), P(c0, b)
            face_dir(tone, [A, B, C, D], nrm)
            face_dir(lip if k else tone, [P(c0, a) - nrm * .02, P(c1, a) - nrm * .02, B, A], (e0 - r0).normalized())


def face_dir(m, pts, nrm):
    vv, ff = GEO.setdefault(m, ([], []))
    o = len(vv)
    P = []
    for p in pts:
        if not P or (p - P[-1]).length > 1e-4:
            P.append(p)
    n = (P[1] - P[0]).cross(P[2] - P[0])
    if n.dot(nrm) < 0:
        P = P[::-1]
    vv.extend(XF[-1] @ Vector(p) for p in P)
    ff.append([o + i for i in range(len(P))])


def barrier(pts, sag=.42):
    """Dark iron posts with gilt knobs, a heavy rope sagging from one to the next."""
    for x, y in pts:
        lathe('dach', 6, [(.44, .1), (.4, .36), (.2, .5)], x, y)
        lathe('dach', 6, [(.15, .45), (.13, 2.75)], x, y, ends)
        lathe('dach', 6, [(.21, 2.3), (.21, 2.62)], x, y, None)
        lathe('zloto', 6, [(.13, 2.72), (.25, 2.93), (0, 3.2)], x, y, None)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        P = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 2.5 - sag * 4 * t * (1 - t)) for t in (0, .25, .5, .75, 1)]
        tube('czerwien', P, [.1] * 5, 4)


def arena():
    pad('dach', 7.3, 4.8, .2, n=22, seed=33, rough=.55, p=5)
    # flags of the yard, worn, with the dark bed between them
    rr = random.Random(12)
    y = -4.0
    r = 0
    while y < 3.6:
        h = (1.35, 1.6, 1.25, 1.5, 1.4)[r % 5]
        x = -6.4 + rr.uniform(0, .5)
        while x < 6.2:
            w = rr.uniform(1.5, 2.5)
            x1 = min(x + w, 6.35)
            corner = (max(abs(x), abs(x1)) / 6.9) ** 5 + (max(abs(y), abs(y + h)) / 4.6) ** 5
            hidden = x > -6.0 and x1 < -.2 and y > .3
            if x1 - x > .7 and corner < 1.25 and rr.random() > .06 and not hidden:
                box('kamien', x + .06, x1 - .06, y + .06, y + h - .06, .08, .27 + rr.uniform(0, .03), taper=.05)
            x = x1
        y += h
        r += 1
    # --- the booth
    X0, X1, Y0, Y1 = -5.9, -.4, .3, 4.1
    box('kamien', X0 - .25, X1 + .25, Y0 - .25, Y1 + .25, .1, .75, taper=.03)
    box('kamien', X0 - .15, X1 + .15, Y0 - .15, Y1 + .15, .75, 1.5, taper=.06, drop=ends)
    box('belki', X0 - .22, X1 + .22, Y0 - .22, Y1 + .22, 1.5, 1.85, drop=None)
    WX0, WX1, WZ0, WZ1 = -4.6, -1.7, 3.0, 5.3      # the window
    TOP = 6.5
    n = 5                                    # sides and back: standing boards
    for sx, x in ((-1, X0), (1, X1)):
        for i in range(n):
            a, b = Y0 + (Y1 - Y0) * i / n, Y0 + (Y1 - Y0) * (i + 1) / n
            o = (0, .06, .02, .07, .01)[i]
            xs = sorted((x + sx * o, x - sx * .2))
            box('deski', *xs, a, b, 1.85, TOP, drop=lambda q, c, s=sx: abs(q.z) > .9 or q.x * s < -.9)
    for i in range(7):
        a, b = X0 + (X1 - X0) * i / 7, X0 + (X1 - X0) * (i + 1) / 7
        o = (0, .06, .02, .07, .01, .05, .03)[i]
        box('deski', a, b, Y1 - .2, Y1 + o, 1.85, TOP, drop=lambda q, c: abs(q.z) > .9 or q.y < -.9)
    fr = lambda q, c: q.y > .9                # front boards round the window
    for i, (a, b) in enumerate(((X0, -5.25), (-5.25, WX0), (WX1, -1.05), (-1.05, X1))):
        box('deski', a, b, Y0 - (.05 if i % 2 else 0), Y0 + .2, 1.85, TOP, drop=lambda q, c: abs(q.z) > .9 or q.y > .9)
    box('deski', WX0, WX1, Y0, Y0 + .2, 1.85, WZ0, drop=lambda q, c: q.y > -.9)
    box('deski', WX0, WX1, Y0, Y0 + .2, WZ1, TOP, drop=lambda q, c: q.y > -.9)
    # the lit room behind it: a warm back wall, dark reveals, a shelf with rolls, a coin tray
    box('okna', WX0 - .1, WX1 + .1, 1.5, 1.6, WZ0 - .2, WZ1 + .2, drop=lambda q, c: q.y > -.9)
    for a, b, c, d in ((WX0 - .3, WX0, WZ0 - .2, WZ1 + .2), (WX1, WX1 + .3, WZ0 - .2, WZ1 + .2)):
        box('belki', a, b, Y0 - .16, 1.52, c, d, drop=lambda q, c_: q.y > .9)
    box('belki', WX0 - .5, WX1 + .5, Y0 - .2, 1.52, WZ1, WZ1 + .3, drop=None)
    box('belki', WX0 - .6, WX1 + .6, Y0 - .95, 1.52, WZ0 - .28, WZ0, drop=None)       # the counter
    for x in (WX0 - .1, WX1 + .1):
        beam('belki', (x, Y0 - .02, 1.95), (x, Y0 - .7, WZ0 - .25), .22, .24, up=(1, 0, 0))
    box('belki', -4.0, -2.9, .55, 1.15, 3.0, 3.6)                       # the clerk's strongbox, a shelf of rolls and jars
    box('zloto', -3.6, -3.3, .5, 1.2, 3.0, 3.66)
    box('belki', WX0, WX1, 1.05, 1.5, 4.15, 4.29, drop=None)
    for x, r_, h_, m in ((-4.25, .2, .55, 'czerwien'), (-3.8, .16, .7, 'dach'), (-3.35, .2, .45, 'zloto'), (-2.6, .2, .6, 'czerwien'), (-2.1, .17, .5, 'dach')):
        lathe(m, 6, [(r_, 4.29), (r_ * .8, 4.29 + h_)], x, 1.25)
    for x, y, z in ((-2.25, -.2, 3.0), (-2.05, -.35, 3.0), (-2.45, -.4, 3.0)):
        lathe('zloto', 6, [(.13, z), (.13, z + U(.12, .4))], x, y)
    box('kamien', -4.1, -3.2, -.45, .05, 3.0, 3.07)      # the list of fights
    # corner posts and the plate under the roof
    for x in (X0, X1):
        for y in (Y0, Y1):
            box('belki', x - .24, x + .24, y - .24, y + .24, 1.85, TOP, drop=ends)
    box('belki', X0 - .34, X1 + .34, Y0 - .34, Y1 + .34, TOP - .05, TOP + .35, drop=None)
    # a steep hipped roof with flared eaves and a gilt ball
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    ex, ey = (X1 - X0) / 2 + 1.05, (Y1 - Y0) / 2 + 1.05
    R0 = [Vector((cx + a * ex, cy + b * ey, TOP + .1)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    R1 = [Vector((cx + a * (ex - 1.35), cy + b * (ey - 1.1), TOP + 1.35)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    R2 = [Vector((cx + a * .75, cy, TOP + 5.6)) for a in (-1, 1, 1, -1)]
    loft('belki', [[p + Vector((0, 0, -.12)) for p in R0], R0], lambda q, c: q.z > .9)
    for i in range(4):
        j = (i + 1) % 4
        slate_slope(R0[i], R0[j], R1[i], R1[j], 1, seed=i)
        slate_slope(R1[i], R1[j], R2[i], R2[j], 4, seed=10 + i)
    for i in range(4):
        beam('belki', R0[i] + Vector((0, 0, .08)), R1[i] + Vector((0, 0, .06)), .26, .2)
        beam('belki', R1[i] + Vector((0, 0, .06)), R2[i] + Vector((0, 0, .1)), .26, .2)
    beam('belki', R2[0] + Vector((-.25, 0, .1)), R2[1] + Vector((.25, 0, .1)), .34, .3)
    for s in (-1, 1):
        lathe('zloto', 6, [(.1, TOP + 5.75), (.12, TOP + 6.2), (.3, TOP + 6.5), (0, TOP + 7.1)], cx + s * .75, cy, None)
    # the striped canopy over the counter, on two struts
    k = 6
    ax0, ax1 = WX0 - .75, WX1 + .75
    for i in range(k):
        a, b = ax0 + (ax1 - ax0) * i / k, ax0 + (ax1 - ax0) * (i + 1) / k
        m = 'dach' if i % 2 else 'czerwien'
        q = [(a, Y0 - .06, 6.3), (b, Y0 - .06, 6.3), (b, -1.75, 5.45), (a, -1.75, 5.45)]
        loft(m, [q, [(x, y, z + .1) for x, y, z in q]])
        mid = (a + b) / 2
        loft(m, [[(a, -1.78, 5.52), (b, -1.78, 5.52), (b, -1.78, 5.12), (mid, -1.78, 4.88), (a, -1.78, 5.12)],
                 [(a, -1.7, 5.52), (b, -1.7, 5.52), (b, -1.7, 5.12), (mid, -1.7, 4.88), (a, -1.7, 5.12)]])
    beam('zloto', (ax0 - .05, -1.76, 5.55), (ax1 + .05, -1.76, 5.55), .12, .12)
    for x in (ax0 + .1, ax1 - .1):
        beam('belki', (x, Y0 - .05, 4.1), (x, -1.6, 5.42), .16, .18, up=(1, 0, 0))
    # the sign: a gilt laurel wreath, open at the top and tied below, on a dark board of the small dormer
    prism('belki', [(-4.35, 6.9), (-1.95, 6.9), (-1.95, 8.75), (-3.15, 9.45), (-4.35, 8.75)], -.85, 1.2, lambda q, c: q.y > .9)
    prism('dach', [(-4.12, 7.08), (-2.18, 7.08), (-2.18, 8.62), (-3.15, 9.17), (-4.12, 8.62)], -.92, -.8, lambda q, c: q.y > .9)
    for s in (-1, 1):
        beam('belki', (-3.15 + s * 1.5, -.72, 8.58), (-3.15, -.72, 9.5), .5, .2, up=(0, 1, 0))
        P = lambda a, r=.72: Vector((-3.15 + s * r * math.sin(a), -1.0, 7.98 - r * math.cos(a)))
        tube('zloto', [P(a) for a in (.05, .7, 1.4, 2.1, 2.6)], [.07, .07, .06, .05, .03], 4)
        for k in range(6):
            a = .42 + k * .42
            for o in (-1, 1):       # a pair of leaves, laid along the ring and spread from it
                p, d = P(a), (P(a + .1) - P(a)).normalized()
                n_ = Vector((d.z, 0, -d.x)) * (o if s > 0 else -o)
                l, tip = .4 - .025 * k, None
                c = p + d * l * .5 + n_ * .17
                tip = p + d * l * 1.05 + n_ * .27
                w_ = (d * -.35 + n_).normalized() * .1
                solid('zloto', [p, c + w_, tip, c - w_, c + Vector((0, -.1, 0))], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [0, 1, 2, 3]], lambda q, c_: q.y > .9)
        beam('czerwien', (-3.15, -1.02, 7.27), (-3.15 + s * .42, -1.02, 6.98), .2, .06, up=(0, 1, 0))
    box('czerwien', -3.27, -3.03, -1.14, -.95, 7.17, 7.4, drop=None)
    # a lantern on the counter's end and a door at the back (the clerk's)
    lantern(WX1 + .32, -.42, 3.0, .62)
    box('belki', -2.6, -.85, Y1 + .02, Y1 + .16, 1.85, 5.7, drop=lambda q, c: q.y < -.9)
    # --- the queue: a gate 3.4 clear in the front row, between two taller posts with gilt heads, well right of the window; then left to the counter
    barrier([(-6.2, -1.2), (-6.2, -3.55), (-3.55, -3.55), (-.9, -3.55), (1.75, -3.55)])
    barrier([(5.55, -3.55), (5.55, -.75), (3.15, -.75), (.75, -.75)])
    for x in (1.75, 5.55):
        lathe('dach', 6, [(.2, 2.6), (.17, 4.5)], x, -3.55, ends)
        lathe('dach', 6, [(.27, 4.35), (.27, 4.6)], x, -3.55, None)
        lathe('zloto', 6, [(.17, 4.58), (.36, 4.9), (0, 5.4)], x, -3.55, None)
    # --- the fire basket and two flagpoles
    firebasket(2.0, 1.95, 2.9, 'dach', 'okna', 'belki')
    for x, y, h, m, t in ((4.4, 3.3, 11.2, 'czerwien', 'zloto'), (6.0, 1.1, 8.7, 'dach', 'zloto')):
        lathe('kamien', 6, [(.8, .05), (.72, .6), (.42, .9)], x, y)
        lathe('belki', 6, [(.2, .9), (.13, h)], x, y, ends)
        lathe('zloto', 5, [(.12, h - .02), (.26, h + .25), (0, h + .85)], x, y, None)
        pennant(m, x - .1, y, 0, h - .3, 3.3, 2.2, t, sg=-1)


# ====================================================================================================== objects
def flush(key, root_name):
    root = bpy.data.objects.new(root_name, None)
    SC.collection.objects.link(root)
    tris, lo, hi, per = 0, Vector((1e9,) * 3), Vector((-1e9,) * 3), {}
    for m, (vv, ff) in GEO.items():
        name = 'prz_%s_%s__%s' % (key, m, COL[m][0])
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in vv], [], ff)
        me.materials.append(MATS[m])
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.to_mesh(me)
        b.free()
        ob = bpy.data.objects.new(name, me)
        SC.collection.objects.link(ob)
        ob.parent = root
        per[m] = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += per[m]
        for v in me.vertices:
            for i in range(3):
                lo[i], hi[i] = min(lo[i], v.co[i]), max(hi[i], v.co[i])
    GEO.clear()
    print('MODEL %-22s tris %4d meshes %2d  min %s max %s' % (root_name, tris, len(per), [round(c, 2) for c in lo],
                                                            [round(c, 2) for c in hi]), per)
    if tris > 3500 or len(per) > 8:
        print('OVER BUDGET')
    return root


def export(root, path):
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for c in root.children:
        c.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_yup=True, export_apply=True)


MODELS = {}
for name, fn in (('forge', forge), ('ore', ore), ('archery', archery), ('arena', arena)):
    if name not in arg('--only', 'forge,ore,archery,arena').split(','):
        continue
    rng.seed(name)
    fn()
    MODELS[name] = flush(name, 'city_yard_%s_01' % name)
    if '--no-glb' not in sys.argv:
        export(MODELS[name], os.path.join(HERE, '%s_%s.glb' % ('v4' if name == 'ore' else 'v3', name)))
if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
