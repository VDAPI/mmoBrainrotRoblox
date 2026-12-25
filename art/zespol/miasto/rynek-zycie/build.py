"""Rynek: life on the great square (miasto.rynek-zycie, R26), v2: the tavern's garden, the herald's stage, a merchant's
wagon being unloaded, the big fruit and flower stall.

    python3 build.py [--only ogrodek,herold,woz,owoce] [--render ogrodek_1,...,razem_1] [--samples 16] [--threads 3] [--no-glb]

1 Blender unit = 1 stud, Z up, front = -Y, pivot = centre of the footprint on the ground. GLB is Y up. One mesh per
material, `ryz_<model>_<part>__<Roblox material>`, colour in the material, no textures, no lights."""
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


COL = {  # part: (Roblox material, colour, roughness)
    'belki': ('Wood', '#3B2A1F', 0.86),
    'deski': ('WoodPlanks', '#6A5139', 0.9),
    'deski_stare': ('WoodPlanks', '#4F3E2F', 0.92),
    'plotno': ('Fabric', '#B9AC8E', 0.97),
    'plotno_stare': ('Fabric', '#6F644F', 0.97),
    'czerwien': ('Fabric', '#7A3B35', 0.95),
    'bordo': ('Fabric', '#6C3830', 0.95),
    'lupek': ('Fabric', '#2F4652', 0.95),
    'granat': ('Fabric', '#1E2A44', 0.95),
    'zloto': ('SmoothPlastic', '#C9A050', 0.45),
    'zolte': ('SmoothPlastic', '#A28337', 0.8),
    'fiolet': ('SmoothPlastic', '#4A3548', 0.8),
    'cyna': ('SmoothPlastic', '#97928A', 0.5),
    'zelazo': ('SmoothPlastic', '#1E1E22', 0.55),
    'lisc': ('Grass', '#46683A', 0.95),
    'okna': ('Neon', '#FFB35C', 0.4),
    'zar': ('Neon', '#D8702C', 0.4),
}
MATS = {}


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


for k_, (_, h_, r_) in COL.items():
    MATS[k_] = material(k_, h_, r_, 0.42 if k_ in ('okna', 'zar') else 0)

# ------------------------------------------------------------------------------------------------ geometry kit
GEO = {}
XF = [Matrix()]


class at:
    """Local frame: at(x, y, z, yaw) or at(matrix)."""
    def __init__(self, x=0, y=0, z=0, yaw=0.0, pitch=0.0):
        self.m = x if isinstance(x, Matrix) else Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ \
            Matrix.Rotation(pitch, 4, 'X')

    def __enter__(self):
        XF.append(XF[-1] @ self.m)

    def __exit__(self, *a):
        XF.pop()


def solid(m, verts, faces, drop=None, smooth=False):
    """A closed piece: normals out, then the faces `drop(normal, centre)` picks are left out."""
    b = bmesh.new()
    vs = [b.verts.new(v) for v in verts]
    for f in faces:
        b.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.normal_update()
    if drop:
        bmesh.ops.delete(b, geom=[f for f in b.faces if drop(f.normal, f.calc_center_median())], context='FACES_ONLY')
    vv, ff, sm = GEO.setdefault(m, ([], [], []))
    b.verts.index_update()
    o = len(vv)
    vv.extend(XF[-1] @ v.co for v in b.verts)
    for f in b.faces:
        ff.append([v.index + o for v in f.verts])
        sm.append(smooth)
    b.free()


def raw(m, verts, faces, smooth=False):
    """Faces as given (their winding is the visible side)."""
    vv, ff, sm = GEO.setdefault(m, ([], [], []))
    o = len(vv)
    vv.extend(XF[-1] @ Vector(v) for v in verts)
    ff.extend([i + o for i in f] for f in faces)
    sm.extend([smooth] * len(faces))


down = lambda n, c: n.z < -0.9
back = lambda n, c: n.y > 0.9
no_ends = lambda n, c: abs(n.z) > 0.9


def loft(m, rings, drop=None, smooth=False, tip=None):
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(rings) - 1)
         for i in range(n)]
    f.append(list(range(n)))
    o = (len(rings) - 1) * n
    if tip is None:
        f.append([o + i for i in range(n)])
    else:
        v.append(tip)
        f += [[o + i, o + (i + 1) % n, len(v) - 1] for i in range(n)]
    solid(m, v, f, drop, smooth)


def rect(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def box(m, x0, x1, y0, y1, z0, z1, bottom=False, drop=None, jt=0.0):
    J = lambda: rng.uniform(-jt, jt)
    r1 = [(x + J(), y + J(), z + J()) for x, y, z in rect(x0, x1, y0, y1, z1)] if jt else rect(x0, x1, y0, y1, z1)
    loft(m, [rect(x0, x1, y0, y1, z0), r1], drop if drop else (None if bottom else down))


def lathe(m, n, prof, cx=0, cy=0, drop=down, smooth=False, jt=0.0, a0=None, sy=1.0):
    """n-gon lathe; prof [(radius, z)]; the last radius 0 = a tip."""
    a0 = PI / n if a0 is None else a0
    rs = [[(cx + r * math.cos(a0 + 2 * PI * i / n) * (1 + rng.uniform(-jt, jt)),
            cy + sy * r * math.sin(a0 + 2 * PI * i / n) * (1 + rng.uniform(-jt, jt)), z) for i in range(n)]
          for r, z in prof if r > 0]
    loft(m, rs, drop, smooth, (cx, cy, prof[-1][1]) if prof[-1][0] == 0 else None)


def beam(m, p, q, w, d, up=(0, 0, 1), drop=None, w1=None, d1=None, ends=True):
    """A squared timber from p to q (w across, d along `up`)."""
    p, q = Vector(p), Vector(q)
    t, u = (q - p).normalized(), Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0))
    s = t.cross(u).normalized()
    u = s.cross(t)
    rs = [[c + s * a * ww / 2 + u * b * dd / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
          for c, ww, dd in ((p, w, d), (q, w1 or w, d1 or d))]
    loft(m, rs, drop if ends else (lambda n, c: abs(n.dot(t)) > 0.95))


def rod(m, pts, r, n=4, r1=None, smooth=False):
    """A bent rod through pts (ends open: they sit in something)."""
    P = [Vector(p) for p in pts]
    V, F = [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        s = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((0, 1, 0))).normalized()
        u = s.cross(t)
        k = i / (len(P) - 1)
        rr = r + ((r1 or r) - r) * k
        V += [p + (s * math.cos(PI / n + 2 * PI * j / n) + u * math.sin(PI / n + 2 * PI * j / n)) * rr for j in range(n)]
    for i in range(len(P) - 1):
        F += [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n)]
    # turned outward by hand (an open tube)
    a, b, c = (V[i] for i in F[0][:3])
    if (b - a).cross(c - a).dot((a + c) / 2 - (P[0] + P[1]) / 2) < 0:
        F = [f[::-1] for f in F]
    raw(m, V, F, smooth)


def prism(m, pts, y0, y1, drop=None):
    """(x, z) polygon extruded along y."""
    loft(m, [[(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts]], drop)


def cloth(fn, cols, nv, th=0.05, u0=0.0, u1=1.0, pick=None, smooth=False):
    """A two-sided sheet fn(u, v) -> point; `cols` stripes along u, nv steps along v; the under side lies `th` lower."""
    n = len(cols)
    for i, m in enumerate(cols):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        for s in (0, 1):
            V, F = [], []
            for k in range(nv + 1):
                V += [Vector(fn(a, k / nv)), Vector(fn(b, k / nv))]
            nr = (V[1] - V[0]).cross(V[2] - V[0]).normalized()
            if nr.z < 0:
                nr = -nr
            if s:
                V = [v - nr * th for v in V]
            for k in range(nv):
                f = [2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2]
                up = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).dot(nr) > 0
                F.append(f if up != bool(s) else f[::-1])
            raw(m, V, F, smooth)


def valance(cols, p, q, h, tail='round', bow=0.0, out=(0, -1, 0)):
    """Hanging tongues along p-q, seen from both sides; `bow` = sag of the line in the middle."""
    p, q, out = Vector(p), Vector(q), Vector(out)
    n = len(cols)
    P = lambda t: p.lerp(q, t) - Vector((0, 0, bow * 4 * t * (1 - t)))
    for i, m in enumerate(cols):
        a, b = P(i / n), P((i + 1) / n)
        hh = h * rng.uniform(0.94, 1.06)
        D = lambda x, k: a.lerp(b, x) - Vector((0, 0, hh * k)) + out * (0.05 + 0.08 * k)
        V = [D(0, 0), D(1, 0), D(1, 0.62), D(0.5, 1.0), D(0, 0.62)] if tail == 'point' else \
            [D(0, 0), D(1, 0), D(1, 0.6), D(0.72, 0.95), D(0.28, 0.95), D(0, 0.6)]
        f = list(range(len(V)))
        if (V[1] - V[0]).cross(V[2] - V[0]).dot(out) < 0:
            f = f[::-1]
        raw(m, V, [f])
        raw(m, [v - out * 0.03 for v in V], [f[::-1]])


# ------------------------------------------------------------------------------------------------ small things
def fruit(m, x, y, z, r, n=5, sz=0.92):
    """The visible upper part of a round fruit (the lower part lies in the heap)."""
    a = rng.uniform(0, 1.2)
    prof = [(r * 0.98, z - r * 0.25), (r * 0.8, z + r * 0.5 * sz), (0, z + r * 0.84 * sz)] if n < 6 else \
        [(r * 0.86, z - r * 0.42 * sz), (r, z + r * 0.12), (r * 0.62, z + r * 0.72 * sz), (0, z + r * 0.84 * sz)]
    lathe(m, n, prof, x, y, lambda q, c: q.z < -0.75, smooth=True, a0=a)


def bloom(m, x, y, z, r, n=5, lean=(0.0, 0.0)):
    """A round flower head sunk in the leaves; it leans along `lean` (radians over x, y) and a little its own way."""
    a = rng.uniform(0, 1.2)
    t = Vector((lean[0] + rng.uniform(-0.3, 0.3), lean[1] + rng.uniform(-0.3, 0.3)))
    with at(Matrix.Translation((x, y, z)) @ Matrix.Rotation(t.length, 4, Vector((-t.y, t.x, 0)).normalized())):
        V = [(r * math.cos(a + 2 * PI * i / n), r * math.sin(a + 2 * PI * i / n), -r * 0.12) for i in range(n)]
        raw(m, V + [(0, 0, r * 0.75)], [[i, (i + 1) % n, n] for i in range(n)], True)


def leaves(x, y, z, rx, ry, h, n=8):
    """A low uneven mound of leaves with a broad top."""
    J = lambda: rng.uniform(0.86, 1.14)
    R = [[(x + rx * k * math.cos(2 * PI * (i + tw) / n) * j, y + ry * k * math.sin(2 * PI * (i + tw) / n) * j, z + h * zz * J())
          for i in range(n) for j in (J(),)] for k, zz, tw in ((0.9, 0.0, 0), (1.1, 0.5, 0.3), (0.62, 1.0, 0.1))]
    loft('lisc', R, down)


def mug(x, y, z, yaw=0.0, s=1.0):
    with at(x, y, z, yaw):
        lathe('cyna', 5, [(0.26 * s, 0), (0.23 * s, 0.52 * s)], drop=no_ends)
        lathe('plotno', 5, [(0.27 * s, 0.49 * s), (0, 0.57 * s)])
        beam('cyna', (0.27 * s, 0, 0.12 * s), (0.27 * s, 0, 0.42 * s), 0.1 * s, 0.24 * s, drop=lambda q, c: q.z < -0.9 or q.x < -0.9)


def bowl(m, x, y, z, food):
    lathe('cyna', 6, [(0.24, z), (0.46, z + 0.24)], x, y, no_ends)
    lathe(m, 6, [(0.42, z + 0.2), (0, z + 0.36)], x, y)


def lantern(x, y, z, s=1.0, dark='belki', bars=True):
    """A standing table / post lantern: foot, warm glass, four bars, a pyramid roof and a knob."""
    lathe(dark, 4, [(0.36 * s, z), (0.3 * s, z + 0.12 * s)], x, y)
    lathe('okna', 4, [(0.25 * s, z + 0.12 * s), (0.25 * s, z + 0.72 * s)], x, y, no_ends)
    for sx in (-1, 1) if bars else ():
        for sy in (-1, 1):
            beam(dark, (x + sx * 0.2 * s, y + sy * 0.2 * s, z + 0.1 * s), (x + sx * 0.2 * s, y + sy * 0.2 * s, z + 0.74 * s),
                 0.08 * s, 0.08 * s, ends=False)
    lathe(dark, 4, [(0.4 * s, z + 0.7 * s), (0, z + 1.2 * s)], x, y, None)


def wall_lantern(x, y, z, s=1.0, dark='belki'):
    """Flat on a face looking to -Y (its plane at y): back plate, shelf, the lantern on the shelf."""
    box(dark, x - 0.26 * s, x + 0.26 * s, y - 0.09, y, z - 0.35 * s, z + 1.35 * s, True, back)
    prism(dark, [(x - 0.26 * s, z), (x - 0.12 * s, z - 0.4 * s), (x + 0.12 * s, z - 0.4 * s), (x + 0.26 * s, z)], y - 0.75 * s, y - 0.05, back)
    lantern(x, y - 0.45 * s, z, s, dark)


def barrel(x, y, z, s=1.0, n=8, wood='deski', iron='zelazo', tap=False, open_=None, yaw=0.0):
    r, h = 0.95 * s, 2.5 * s
    with at(x, y, z, yaw):
        lathe(wood, n, [(r * 0.8, 0), (r, h * 0.36), (r, h * 0.64), (r * 0.8, h)])
        for q, k in ((0.13, 0.885), (0.62, 1.02), (0.88, 0.885)):
            lathe(iron, n, [(r * k + 0.02, h * q - 0.08 * s), (r * k + 0.02, h * q + 0.08 * s)], drop=no_ends)
        if open_:
            lathe(open_, n, [(r * 0.7, h), (r * 0.5, h + 0.06)])
        else:
            lathe(iron if iron != wood else wood, n, [(r * 0.8, h - 0.02), (r * 0.8, h + 0.001)], drop=lambda q, c: True)
            lathe('belki', n, [(r * 0.66, h - 0.01), (r * 0.66, h + 0.04)], drop=lambda q, c: q.z < 0.9)


def crate(x, y, z, w, d, h, yaw=0.0, m='deski', edge='belki', lid=True):
    """Two broad boards a side between corner posts, a lid of planks with a rope-worn gap; no crossed battens."""
    with at(x, y, z, yaw):
        box(edge, -w / 2 + 0.06, w / 2 - 0.06, -d / 2 + 0.06, d / 2 - 0.06, 0.02, h - 0.06, drop=down if not lid else no_ends)
        for k in range(2):
            j = rng.uniform(0, 0.03)
            box(m, -w / 2 + j, w / 2 - j, -d / 2 + j, d / 2 - j, 0.06 + k * h / 2, h / 2 - 0.05 + k * h / 2, True, no_ends)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = sx * (w / 2 - 0.1), sy * (d / 2 - 0.1)
                box(edge, cx - 0.15, cx + 0.15, cy - 0.15, cy + 0.15, 0, h + 0.02)
        if lid:
            for k in range(3):
                a = -w / 2 - 0.05 + k * (w + 0.1) / 3
                box(m, a + 0.025, a + (w + 0.1) / 3 - 0.025, -d / 2 - 0.05, d / 2 + 0.05, h, h + 0.14 + rng.uniform(0, 0.05))


def open_crate(w, d, h, m='deski', inside='belki'):
    """At the local frame's origin: four boards with thickness, a dark bed for the goods at 0.6 h."""
    t = 0.12
    loft(m, [rect(-w / 2 + 0.06, w / 2 - 0.06, -d / 2 + 0.06, d / 2 - 0.06, 0), rect(-w / 2, w / 2, -d / 2, d / 2, h)], no_ends)
    for a in ((-w / 2, w / 2, -d / 2, -d / 2 + t), (-w / 2, w / 2, d / 2 - t, d / 2), (-w / 2, -w / 2 + t, -d / 2, d / 2), (w / 2 - t, w / 2, -d / 2, d / 2)):
        raw(m, rect(*a, h), [[0, 1, 2, 3]])
    A, B = rect(-w / 2 + t, w / 2 - t, -d / 2 + t, d / 2 - t, h), rect(-w / 2 + t, w / 2 - t, -d / 2 + t, d / 2 - t, h * 0.6)
    raw(inside, A + B, [[(i + 1) % 4, i, 4 + i, 4 + (i + 1) % 4] for i in range(4)] + [[4, 5, 6, 7]])


def picket(x0, x1, y, z1, th=0.16, m='deski'):
    s = 0.12
    prism(m, [(x0, 0.12), (x1, 0.12), (x1, z1 - s), ((x0 + x1) / 2, z1 + s), (x0, z1 - s)], y - th / 2, y + th / 2,
          lambda n, c: n.z < -0.9 or abs(n.x) > 0.95)


def sack(x, y, z, s=1.0, m='plotno', yaw=0.0):
    with at(x, y, z, yaw):
        lathe(m, 6, [(0.62 * s, 0), (0.84 * s, 0.45 * s), (0.66 * s, 1.15 * s), (0.2 * s, 1.5 * s), (0.36 * s, 1.8 * s)], jt=0.07, sy=0.85)
        lathe('belki', 6, [(0.25 * s, 1.44 * s), (0.25 * s, 1.56 * s)], drop=no_ends)


# =============================================================================================== (a) tavern garden
def table(x, y, yaw, L, seed):
    R = random.Random(seed)
    with at(x, y, 0, yaw):
        for i in range(2):
            y0 = -1.15 + i * 1.16
            e = R.uniform(-0.12, 0.12)
            box('deski', -L / 2 + e, L / 2 + e, y0 + 0.02, y0 + 1.13, 2.66, 2.88 + R.uniform(0, 0.04))
        for sx in (-1, 1):
            xx = sx * (L / 2 - 0.8)
            loft('belki', [rect(xx - 0.14, xx + 0.14, -k, k, z) for k, z in ((1.0, 0), (0.46, 1.3), (0.85, 2.66))], no_ends)
        beam('belki', (-L / 2 + 0.8, 0, 1.0), (L / 2 - 0.8, 0, 1.0), 0.2, 0.3, ends=False)
        for sy in (-1, 1):
            q = R.uniform(-0.05, 0.05)
            with at(R.uniform(-0.2, 0.2), sy * 2.05, 0, q):
                box('deski', -L / 2 + 0.2, L / 2 - 0.2, -0.48, 0.48, 1.42, 1.64, jt=0.02)
                for sx in (-1, 1):
                    xx = sx * (L / 2 - 1.0)
                    box('belki', xx - 0.13, xx + 0.13, -0.38, 0.38, 0, 1.42, drop=no_ends)
        T = 2.9
        k = R.choice((-1, 1))
        lantern(0.15 * k, 0.05, T, 0.95, bars=False)
        for a, b in ((-L * 0.36, -0.7), (-L * 0.1, 0.72), (L * 0.34, 0.62)):
            mug(a + R.uniform(-0.15, 0.15), b, T, R.uniform(0, 6))
        bowl('lisc' if seed % 2 else 'zloto', L * 0.27, -0.4, T, 1)
        if seed % 2:        # a loaf on a board
            raw('belki', rect(-L * 0.2 - 0.45, -L * 0.2 + 0.45, -0.78, -0.18, T + 0.05), [[0, 1, 2, 3]])
            with at(-L * 0.2, -0.48, T, 0.2):
                lathe('zloto', 5, [(0.36, 0.06), (0.38, 0.22), (0.2, 0.42)], smooth=True, sy=0.6)
        else:               # a jug
            with at(-L * 0.17, -0.45, T, 1):
                lathe('cyna', 5, [(0.2, 0), (0.33, 0.3), (0.16, 0.7), (0.22, 0.86)])
                beam('cyna', (0.44, 0, 0.26), (0.32, 0, 0.76), 0.08, 0.09)


def planter(x, y, yaw, L, seed):
    R = random.Random(seed)
    with at(x, y, 0, yaw):
        for k in range(2):
            box('deski', -L / 2 + k * 0.05, L / 2 - k * 0.05, -0.55, 0.55, 0.15 + k * 0.72, 0.83 + k * 0.72, True, no_ends)
        for sx in (-1, 1):
            box('belki', *sorted((sx * (L / 2 - 0.22), sx * (L / 2 + 0.06))), -0.62, 0.62, 0, 1.66)
        leaves(0, 0, 1.45, L * 0.5, 0.62, 0.72, 8)
        for i in range(6):
            q = i % 3
            bloom('zloto' if (i + seed) % 3 else 'plotno', -L * 0.4 + L * 0.8 * i / 5, (-0.42, 0.05, 0.4)[q], (2.02, 2.16, 2.04)[q], 0.19, lean=(0, (-0.5, 0, 0.5)[q]))


def ogrodek():
    X0, X1, Y0, Y1, EZ, RZ = -10.2, -0.6, -5.3, 5.3, 8.8, 12.0
    CX = (X0 + X1) / 2
    # the frame: four posts on heavy feet, plates, two trusses (rafters and a collar)
    posts = [(X0, Y0), (X0, Y1), (X1, Y0), (X1, Y1), (10.2, Y0), (10.2, Y1)]
    for x, y in posts:
        hi = EZ if x < 0 else 8.6
        box('belki', x - 0.55, x + 0.55, y - 0.55, y + 0.55, 0, 0.5, jt=0.04)
        beam('belki', (x, y, 0.4), (x, y, hi), 0.46, 0.46, w1=0.38, d1=0.38, ends=x > 0)
        if x > 0:
            lathe('zloto', 4, [(0.16, hi), (0.27, hi + 0.25), (0, hi + 0.6)], x, y)
    for x in (X0, X1):
        beam('belki', (x, Y0 - 0.5, EZ), (x, Y1 + 0.5, EZ), 0.4, 0.42)
        for y, s in ((Y0, 1), (Y1, -1)):
            beam('belki', (x, y, EZ - 1.6), (x, y + s * 1.5, EZ - 0.1), 0.26, 0.28, ends=False)
    for y in (Y0, Y1):
        for s in (-1, 1):
            beam('belki', (CX + s * 5.1, y, EZ - 0.1), (CX, y, RZ - 0.1), 0.34, 0.36, ends=False)
        beam('belki', (X0 - 0.1, y, EZ + 0.02), (X1 + 0.1, y, EZ + 0.02), 0.32, 0.4, ends=False)
    beam('belki', (CX, Y0 - 0.55, RZ), (CX, Y1 + 0.55, RZ), 0.34, 0.34)
    for y in (Y0 - 0.55, Y1 + 0.55):
        lathe('zloto', 5, [(0.14, RZ + 0.1), (0.3, RZ + 0.42), (0, RZ + 0.95)], CX, y)
    # the canvas: two sagging striped slopes with tongues at the eaves
    n = 7
    cols = ['plotno' if i % 2 else 'lupek' for i in range(n)]
    for s in (-1, 1):
        def fn(u, v, s=s):
            sag = 0.6 * math.sin(PI * v) * math.sin(PI * u) ** 0.8
            return (CX + s * 5.55 * (1 - v), Y0 - 0.45 + (Y1 - Y0 + 0.9) * u, EZ + 0.18 + (RZ + 0.06 - EZ) * v - sag + 0.12)
        cloth(fn, cols, 3)
        x = CX + s * 5.55
        valance(cols, (x, Y0 - 0.45, EZ + 0.31), (x, Y1 + 0.45, EZ + 0.31), 0.8, out=(s, 0, 0))
    # the tavern's sign in the gable: a gilt tankard on dark boards
    prism('belki', [(CX - 1.7, EZ + 0.2), (CX + 1.7, EZ + 0.2), (CX + 1.45, EZ + 1.75), (CX, EZ + 2.6), (CX - 1.45, EZ + 1.75)], Y0 - 0.3, Y0 - 0.05)
    y = Y0 - 0.3
    prism('zloto', [(CX - 0.58, EZ + 0.4), (CX + 0.42, EZ + 0.4), (CX + 0.36, EZ + 1.45), (CX - 0.52, EZ + 1.45)], y - 0.14, y, back)
    prism('plotno', [(CX - 0.64, EZ + 1.4), (CX + 0.48, EZ + 1.4), (CX + 0.38, EZ + 1.72), (CX + 0.05, EZ + 1.84), (CX - 0.2, EZ + 1.74), (CX - 0.55, EZ + 1.76)], y - 0.18, y, back)
    for a, b in (((0.4, 1.28), (0.85, 1.2)), ((0.85, 1.28), (0.8, 0.58)), ((0.84, 0.66), (0.38, 0.62))):
        beam('zloto', (CX + a[0], y - 0.06, EZ + a[1]), (CX + b[0], y - 0.06, EZ + b[1]), 0.12, 0.16, up=(0, 1, 0))
    # lampions on the lines round the open half
    def line(p, q, k):
        P = lambda t: Vector(p).lerp(Vector(q), t) - Vector((0, 0, 0.4 * 4 * t * (1 - t)))
        rod('belki', [P(i / 4) for i in range(5)], 0.05, 3)
        for i in range(k):      # all of one size, 2.7 apart, the lowest tassel 7.05 over the ground
            c = P((i + 0.5) / k)
            r = 0.3
            lathe('okna', 6, [(r * 0.62, c.z - 0.71), (r, c.z - 0.46), (r * 0.62, c.z - 0.16)], c.x, c.y, no_ends)
            lathe('belki', 6, [(r * 0.74, c.z - 0.2), (0, c.z + 0.03)], c.x, c.y)
            lathe('lupek', 5, [(r * 0.68, c.z - 0.68), (0, c.z - 0.9)], c.x, c.y, lambda q, k: q.z > 0.9)
    H = 8.35
    line((X1, Y0, H), (10.2, Y0, H), 4)
    line((X1, Y1, H), (10.2, Y1, H), 4)
    line((10.2, Y0, H), (10.2, Y1, H), 4)
    # tables
    table(-5.5, -2.55, 0.03, 6.0, 1)
    table(-4.6, 2.75, -0.03, 5.6, 2)
    table(4.6, 3.2, 0.06, 5.6, 3)
    table(7.0, -2.75, PI / 2 + 0.05, 5.2, 4)
    # the ale barrel on its cradle by the side fence, clear of the post's foot and of the pickets, its tap to the front
    for y in (2.65, 4.05):
        box('belki', -9.85, -8.15, y - 0.16, y + 0.16, 0, 1.2, drop=down)
    with at(Matrix.Translation((-9.0, 4.6, 2.0)) @ Matrix.Rotation(PI / 2, 4, 'X')):
        barrel(0, 0, 0, 1.0, 7, 'deski', 'belki')
    beam('zloto', (-9.0, 2.15, 1.5), (-9.0, 1.7, 1.5), 0.16, 0.16)
    beam('zloto', (-9.0, 1.82, 1.5), (-9.0, 1.82, 1.85), 0.1, 0.26)
    # fence with planters; the way in at the front between x 0.6 and 4.4
    def run(x0, x1):    # along local x at y = 0
        k = max(1, round((x1 - x0) / 1.25))
        for i in range(k):
            a = x0 + (x1 - x0) * i / k
            picket(a + 0.05, a + (x1 - x0) / k - 0.05, 0, 1.95 + rng.uniform(-0.12, 0.12))
        beam('belki', (x0, 0.18, 1.45), (x1, 0.18, 1.45), 0.2, 0.26, ends=False)
    F = 6.5
    with at(0, -F, 0):
        planter(-9.0, 0, 0, 3.2, 1), run(-7.3, -4.3), planter(-2.6, 0, 0, 3.2, 2)
        run(-0.9, 0.5), planter(6.1, 0, 0, 3.0, 3), run(7.7, 10.8)
        for x in (0.62, 4.45):
            box('belki', x - 0.2, x + 0.2, -0.2, 0.2, 0, 2.6)
            lantern(x, 0, 2.6, 1.05)
    with at(0, F, 0, PI):
        run(-10.8, -1.7), planter(0, 0, 0, 3.2, 4), run(1.7, 10.8)
    for s in (-1, 1):
        with at(s * 10.8, 0, 0, s * PI / 2):
            run(-6.4, -1.7), planter(0, 0, 0, 3.2, 7 + s), run(1.7, 6.4)


# =============================================================================================== (b) herald's stage
def flame(x, y, z, s=1.0):
    for a, r, h, o in ((0, 0.42, 1.7, 0.0), (2.0, 0.27, 1.15, 0.24), (4.1, 0.25, 0.95, 0.26), (5.3, 0.2, 0.7, 0.3)):
        cx, cy = x + o * s * math.cos(a), y + o * s * math.sin(a)
        R = [[(cx + r * s * k * math.cos(2 * PI * i / 5 + a + tw) + dx * s, cy + r * s * k * math.sin(2 * PI * i / 5 + a + tw), z + h * s * q)
              for i in range(5)] for k, q, tw, dx in ((0.7, 0, 0, 0), (1.0, 0.3, 0.3, 0.02), (0.55, 0.64, 0.7, 0.07))]
        loft('zar', R[:2], no_ends)
        loft('okna', R[1:], down, tip=(cx + 0.02 * s, cy + 0.05 * s, z + h * s))


def fire_basket(x, y):
    for i in range(3):
        a = PI / 2 + i * 2 * PI / 3
        rod('zelazo', [(x + 0.95 * math.cos(a), y + 0.95 * math.sin(a), 0), (x + 0.22 * math.cos(a), y + 0.22 * math.sin(a), 1.7),
                       (x + 0.38 * math.cos(a), y + 0.38 * math.sin(a), 3.0)], 0.12, 4)
    lathe('zelazo', 6, [(0.3, 1.6), (0.3, 1.8)], x, y, None)
    lathe('zelazo', 8, [(0.35, 2.85), (0.62, 3.1), (0.66, 3.32)], x, y, None)
    for i in range(8):
        a = PI / 8 + i * PI / 4
        beam('zelazo', (x + 0.6 * math.cos(a), y + 0.6 * math.sin(a), 3.2), (x + 0.84 * math.cos(a), y + 0.84 * math.sin(a), 4.35), 0.11, 0.11)
    lathe('zelazo', 8, [(0.78, 3.88), (0.8, 4.02)], x, y, no_ends)
    lathe('zar', 8, [(0.6, 3.32), (0.5, 3.6)], x, y, None)
    flame(x, y, 3.55, 1.12)


def pleats(m, trim, x0, x1, y, z0, z1, n, amp=0.16, pull=0.0):
    """A hung curtain: zigzag folds, gathered towards `pull` at two thirds down; a gilt hem. Both sides."""
    V, F, H = [], [], []
    zs = [z1, z0 + (z1 - z0) * 0.32, z0 + 0.4, z0]
    for k, z in enumerate(zs):
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            if pull:
                g = {0: 0, 1: 0.55, 2: 0.4, 3: 0.38}[k]
                c = x0 if pull < 0 else x1
                x = c + (x - c) * (1 - g)
            V.append((x, y + (amp if i % 2 else -amp) * (0.6 if k == 1 else 1), z))
    w = n + 1
    for s in (1, -1):
        for k in range(3):
            fs = [[(k + 1) * w + i, (k + 1) * w + i + 1, k * w + i + 1, k * w + i][::s] for i in range(n)]
            raw(trim if k == 2 else m, V, fs)


def herold():
    ZT = 2.1
    # the stage: a dark carcass, uneven planks along y, corner posts
    box('belki', -4.7, 4.7, -1.75, 3.7, 0, ZT - 0.24)
    xs = [-5 + 10 * i / 9 for i in range(10)]
    for i in range(9):
        e = rng.uniform(-0.08, 0.05)
        box('deski' if i % 3 else 'belki', xs[i] + 0.025, xs[i + 1] - 0.025, -2.0 + e, 3.95, ZT - 0.24, ZT + rng.uniform(-0.03, 0.03), True)
    for s in (-1, 1):       # boarded sides and back
        for i in range(5):
            y0 = -1.7 + i * 1.08
            box('belki', *sorted((s * 4.68, s * (4.76 + rng.uniform(0, 0.05)))), y0 + 0.03, y0 + 1.05, 0.05, ZT - 0.26, drop=lambda n, c: abs(n.x) < 0.9)
        box('belki', *sorted((s * 4.55, s * 5.0)), -1.9, -1.45, 0, ZT - 0.24)
    # three steps with closed risers
    for i in range(3):
        z = ZT * (i + 1) / 4
        y0 = -4.0 + i * 0.68
        box('belki', -1.6, 1.6, y0 + 0.08, -1.8, 0, z - 0.16)
        box('deski', -1.75, 1.75, y0, y0 + 0.78, z - 0.18, z, True, jt=0.02)
    for s in (-1, 1):
        prism_y = [(-4.0, 0), (-1.8, 0), (-1.8, ZT - 0.2), (-2.3, ZT - 0.2), (-4.0, 0.62)]
        loft('belki', [[(xx, a, b) for a, b in prism_y] for xx in sorted((s * 1.7, s * 1.95))], down)
    # the skirt of the stage: navy swags with a gilt hem on both sides of the steps
    for s in (-1, 1):
        x0, x1 = s * 2.0, s * 4.5
        N = 6
        V = []
        for i in range(N + 1):
            t = i / N
            sw = abs(math.sin(PI * t * 2)) * 0.42
            x, y = x0 + (x1 - x0) * t, -2.06 - 0.07 * (i % 2)
            V += [(x, -2.03, ZT - 0.02), (x, y - 0.02, 0.92 - sw), (x, y - 0.02, 0.74 - sw)]
        for q, m in ((0, 'granat'), (1, 'zloto')):
            raw(m, V, [[i * 3 + q + 1, (i + 1) * 3 + q + 1, (i + 1) * 3 + q, i * 3 + q][::s] for i in range(N)])
        box('zloto', *sorted((x0, x1)), -2.12, -1.98, ZT - 0.12, ZT + 0.02, True)
    # four posts and the tent roof of the canopy
    PX, YF, YB, EZ = 4.35, 0.35, 3.45, 9.6
    for x in (-PX, PX):
        for y in (YF, YB):
            box('belki', x - 0.4, x + 0.4, y - 0.4, y + 0.4, ZT, ZT + 0.55)
            beam('belki', (x, y, ZT), (x, y, EZ), 0.44, 0.44, ends=False)
            lathe('zloto', 4, [(0.38, ZT + 4.4), (0.38, ZT + 4.62)], x, y, None, a0=PI / 4)
            lathe('zloto', 4, [(0.4, EZ - 0.55), (0.46, EZ - 0.3)], x, y, None, a0=PI / 4)
        beam('belki', (x, YF - 0.4, EZ), (x, YB + 0.4, EZ), 0.36, 0.36)
    for y in (YF, YB):
        beam('belki', (-PX - 0.4, y, EZ), (PX + 0.4, y, EZ), 0.36, 0.36)
    CY, AZ = (YF + YB) / 2, 13.6
    A, B = 5.0, 2.15
    # hipped cloth roof, hollowed like a tent; stripes alternate on the long sides
    def slope(p, q, r0, r1, cols):
        P, Q, R0, R1 = map(Vector, (p, q, r0, r1))
        def fn(u, v):
            c = P.lerp(Q, u).lerp(R0.lerp(R1, u), v)
            c.z -= 0.62 * math.sin(PI * v)
            return c
        cloth(fn, cols, 3)
    z0 = EZ + 0.25
    c4 = [(-A, CY - B, z0), (A, CY - B, z0), (A, CY + B, z0), (-A, CY + B, z0)]
    ridge = [(-2.1, CY, AZ), (2.1, CY, AZ)]
    L = ['granat', 'zloto', 'granat', 'granat', 'granat', 'zloto', 'granat']
    slope(c4[0], c4[1], ridge[0], ridge[1], L)
    slope(c4[2], c4[3], ridge[1], ridge[0], L)
    slope(c4[1], c4[2], ridge[1], ridge[1], ['granat', 'zloto', 'granat'])
    slope(c4[3], c4[0], ridge[0], ridge[0], ['granat', 'zloto', 'granat'])
    beam('zloto', (-2.3, CY, AZ + 0.02), (2.3, CY, AZ + 0.02), 0.26, 0.26)
    for x in (-2.1, 2.1):
        lathe('zloto', 6, [(0.2, AZ), (0.14, AZ + 0.45), (0.36, AZ + 0.8), (0.14, AZ + 1.15), (0, AZ + 1.9)], x, CY)
    for p, q, k, o in ((c4[0], c4[1], 11, (0, -1, 0)), (c4[2], c4[3], 11, (0, 1, 0)), (c4[1], c4[2], 5, (1, 0, 0)), (c4[3], c4[0], 5, (-1, 0, 0))):
        valance(['zloto' if i % 2 else 'granat' for i in range(k)], p, q, 1.0, 'point', out=o)
    # the back: boards low, drawn curtains, the middle banner with the herald's horn
    for i in range(8):
        a = -PX + 0.2 + i * (2 * PX - 0.4) / 8
        box('belki', a + 0.02, a + (2 * PX - 0.4) / 8 - 0.02, YB - 0.1, YB + 0.1, ZT, ZT + 2.0 + rng.uniform(-0.05, 0.05))
    beam('belki', (-PX, YB, ZT + 2.05), (PX, YB, ZT + 2.05), 0.36, 0.26, ends=False)
    for s in (-1, 1):
        pleats('granat', 'zloto', s * 4.1, s * 1.75, YB - 0.28, ZT + 0.15, EZ - 0.15, 7, 0.17, pull=-1)
        lathe('zloto', 6, [(0.62, ZT + 2.42), (0.62, ZT + 2.66)], s * 3.6, YB - 0.3, None, sy=0.55)
    yb = YB - 0.42
    bn = lambda k, e=0: [(-1.62 * k, EZ - 0.2 - e), (-1.62 * k, ZT + 1.35 + e), (0, ZT + 0.55 + e * 1.2), (1.62 * k, ZT + 1.35 + e), (1.62 * k, EZ - 0.2 - e)]
    prism('zloto', bn(1.0), yb, yb + 0.08)
    prism('granat', bn(0.89, 0.18), yb - 0.04, yb + 0.02, back)
    prism('granat', bn(0.89, 0.18), yb + 0.05, yb + 0.12, lambda n, c: n.y < -0.9)
    prism('zloto', [(-0.8, 7.0), (0, 5.9), (0.8, 7.0), (0, 8.1)], yb + 0.1, yb + 0.19, lambda n, c: n.y < -0.9)
    # a chest of rolled proclamations behind the pulpit
    with at(-3.0, 2.1, ZT, 0.12):
        open_crate(1.5, 1.0, 0.95)
        for k in range(6):
            a, b = -0.5 + 0.2 * k, (-0.25, 0.2, -0.05)[k % 3]
            rod('plotno', [(a, b, 0.5), (a + 0.12 * (k % 2) - 0.05, b, 1.3 + 0.12 * (k % 3))], 0.12, 5)
            with at(a + 0.12 * (k % 2) - 0.05, b, 1.3 + 0.12 * (k % 3)):
                raw('plotno', [(0.115 * math.cos(PI * 2 * q / 5), 0.115 * math.sin(PI * 2 * q / 5), 0) for q in range(5)], [list(range(5))])
    # horn: a tapering arc, its bell and bands in parchment, hung on a cord
    hz, pts = 6.35, []
    for i in range(8):
        a = PI * (1.12 + 0.76 * i / 7)
        pts.append((0.92 * math.cos(a) - 0.12, yb - 0.46, hz + 0.6 + 0.92 * math.sin(a)))
    rod('zloto', pts, 0.08, 6, 0.3, smooth=True)
    d = (Vector(pts[-1]) - Vector(pts[-2])).normalized()
    rod('zloto', [pts[-1], Vector(pts[-1]) + d * 0.3], 0.3, 6, 0.47, smooth=True)
    with at(Matrix.Translation(Vector(pts[-1]) + d * 0.27) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()):
        lathe('plotno', 6, [(0.43, 0), (0.43, 0.01)], drop=lambda n, c: n.z < 0.5)
    rod('plotno', [pts[1], (-0.1, yb - 0.12, hz + 1.5), pts[6]], 0.05, 3)
    prism('zloto', [(-0.42, 8.5), (0, 7.95), (0.42, 8.5), (0, 9.05)], yb - 0.12, yb, back)
    # pulpit: a panelled desk with a scroll
    with at(-2.75, -0.85, ZT, 0.0):
        box('belki', -0.85, 0.85, -0.5, 0.6, 0, 0.28)
        loft('deski', [rect(-0.62, 0.62, -0.34, 0.42, 0.28), rect(-0.7, 0.7, -0.4, 0.46, 2.55)], no_ends)
        for s in (-1, 1):
            beam('belki', (s * 0.66, -0.4, 0.25), (s * 0.74, -0.46, 2.6), 0.18, 0.18, ends=False)
        with at(0, -0.02, 2.75, 0, math.radians(-16)):      # leans to the reader, who stands behind it
            box('belki', -0.98, 0.98, -0.62, 0.72, -0.12, 0.08, True)
            box('plotno', -0.62, 0.62, -0.42, 0.52, 0.08, 0.13)
            for yy in (-0.46, 0.56):
                rod('plotno', [(-0.7, yy, 0.18), (0.7, yy, 0.18)], 0.13, 5)
                beam('zloto', (-0.85, yy, 0.18), (0.85, yy, 0.18), 0.09, 0.09)
        prism('granat', [(-0.46, 2.45), (-0.46, 1.1), (0, 0.7), (0.46, 1.1), (0.46, 2.45)], -0.52, -0.42, back)
        prism('zloto', [(-0.24, 1.7), (0, 1.36), (0.24, 1.7), (0, 2.04)], -0.58, -0.5, back)
    # the great drum, tipped towards the square on a trestle
    with at(2.85, -0.55, ZT):
        for s in (-1, 1):
            for yy in (-0.55, 0.75):
                beam('belki', (s * 1.0, yy, 0), (s * 0.72, yy * 0.8, 1.35), 0.2, 0.2, ends=False)
            beam('belki', (s * 0.78, -0.75, 1.05), (s * 0.78, 0.95, 1.25), 0.2, 0.24)
        with at(0, 0.05, 1.15, 0, math.radians(24)):
            n = 12
            lathe('granat', n, [(1.12, 0.05), (1.2, 0.8), (1.12, 1.55)], smooth=False)
            for z in (0.1, 1.42):
                lathe('zloto', n, [(1.22, z), (1.22, z + 0.22)], drop=None)
            lathe('plotno', n, [(1.1, 1.6), (1.02, 1.7)])
            for i in range(n):       # cords in a zigzag
                a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
                u, w = (0.3, 1.42) if i % 2 else (1.42, 0.3)
                p = lambda a, z: (1.21 * math.cos(a), 1.21 * math.sin(a), z)
                rod('plotno', [p(a0, u), p((a0 + a1) / 2, (u + w) / 2), p(a1, w)], 0.04, 3)
            for s in (-1, 1):
                beam('belki', (s * 0.35, -0.7, 1.78), (s * 0.15 + 0.1, 0.6, 1.8), 0.09, 0.09)
                lathe('plotno', 5, [(0.12, 1.66), (0.17, 1.82), (0, 1.98)], s * 0.35, -0.75)
    for s in (-1, 1):
        fire_basket(s * 5.5, -3.15)


# =============================================================================================== (c) merchant's wagon
def wheel(x, y, z, r, spokes, side):
    """In the xz plane; the iron tyre, felloes, spokes and the hub (it sticks out on `side`)."""
    n, w = 10, 0.16
    ring = lambda rr, yy: [(rr * math.cos(2 * PI * i / n), yy, rr * math.sin(2 * PI * i / n)) for i in range(n)]
    with at(x, y, z):
        for m, ro, ri, t in (('zelazo', r, r - 0.09, w + 0.03), ('belki', r - 0.06, r - 0.36, w)):
            V = ring(ro, -t) + ring(ro, t) + ring(ri, -t) + ring(ri, t)
            F = []
            for i in range(n):
                j = (i + 1) % n
                if m == 'zelazo':
                    F.append([i, n + i, n + j, j])
                else:
                    F.append([2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i])
                F += [[i, j, 2 * n + j, 2 * n + i], [n + j, n + i, 3 * n + i, 3 * n + j]]
            raw(m, V, F)
        for i in range(spokes):
            a = 2 * PI * i / spokes + 0.2
            beam('deski', (0.2 * math.cos(a), 0, 0.2 * math.sin(a)), ((r - 0.3) * math.cos(a), 0, (r - 0.3) * math.sin(a)), 0.15, 0.17, up=(0, 1, 0), ends=False)
        for a, b, rr, m in ((-0.24, 0.24, 0.36, 'belki'), (0.24, 0.42, 0.24, 'zelazo')):
            rs = [[(rr * k * math.cos(2 * PI * i / 7), side * yy, rr * k * math.sin(2 * PI * i / 7)) for i in range(7)] for yy, k in ((a, 1), (b, 0.85))]
            loft(m, rs, lambda q, c, s=side: abs(q.y) > 0.9 and (q.y * s < 0 or m == 'belki'))


def bolt(x, y, z, L, r, m, yaw=0.0, ties=(-0.27, 0.27)):
    """A roll of cloth along local x: the pale lining at the ends, the loose edge on top."""
    n = 7
    with at(x, y, z, yaw):
        J = [1 + rng.uniform(-0.05, 0.05) for _ in range(n)]
        ring = lambda xx, k: [(xx, r * k * J[i] * math.cos(PI / 8 + 2 * PI * i / n), r * k * J[i] * math.sin(PI / 8 + 2 * PI * i / n)) for i in range(n)]
        loft(m, [ring(-L / 2, 1), ring(L / 2, 1)])
        core = 'plotno' if m != 'plotno' else 'belki'
        for s in (-1, 1):
            f = list(range(n))
            raw(core, ring(s * (L / 2 + 0.02), 0.55), [f if s > 0 else f[::-1]])
        beam(m, (-L / 2 + 0.06, r * 0.5, r * 0.93), (L / 2 - 0.06, r * 0.5, r * 0.93), 0.5 * r, 0.09, ends=False)
        for xx in (L * t for t in ties):
            loft('belki', [[(xx + d, p[1] * 1.03, p[2] * 1.03) for p in ring(xx, 1)] for d in (-0.06, 0.06)], lambda q, c: abs(q.x) > 0.9)


def woz():
    YC, Z0, HL = 2.35, 2.7, 4.0        # the body's middle line, floor height, half length
    X0, X1 = -4.7, 3.3
    with at(0, YC, 0):
        # chassis
        beam('belki', (X0 - 0.2, 0, 2.05), (X1 - 0.1, 0, 2.05), 0.42, 0.42)
        for x, r, k in ((-3.35, 1.5, 7), (1.85, 1.8, 7)):
            beam('belki', (x, -1.85, r), (x, 1.85, r), 0.34, 0.36)
            beam('belki', (x, -1.45, 2.42), (x, 1.45, 2.42), 0.4, 0.45)
            if r < 1.7:
                box('belki', x - 0.2, x + 0.2, -0.9, 0.9, r + 0.1, 2.3)
            for s in (-1, 1):
                wheel(x, s * 1.98, r, r, k, s)
        # shafts resting on the ground
        for s in (-1, 1):
            beam('belki', (-3.6, s * 0.75, 1.75), (-6.95, s * 0.95, 0.16), 0.24, 0.26, w1=0.17, d1=0.17)
        beam('belki', (-5.55, -0.92, 0.85), (-5.55, 0.92, 0.85), 0.2, 0.2)
        # floor and flared sides: three boards a side, standards, tail board let down
        box('deski', X0, X1, -1.45, 1.45, Z0 - 0.15, Z0 + 0.06, True)
        for s in (-1, 1):
            for k in range(3):
                z = Z0 + 0.02 + k * 0.6
                y0, y1 = s * (1.42 + 0.1 * k), s * (1.42 + 0.1 * (k + 1))
                e = rng.uniform(-0.06, 0.06)
                rs = [[(xx, y0, z), (xx, y1, z + 0.55), (xx, y1 + s * 0.14, z + 0.55), (xx, y0 + s * 0.14, z)] for xx in (X0 + e, X1 + e)]
                loft('deski', rs)
            for x in (X0 + 0.15, -2.1, 0.4, X1 - 0.15):
                beam('belki', (x, s * 1.52, Z0 - 0.25), (x, s * 1.92, Z0 + 1.95), 0.26, 0.2, up=(0, 1, 0))
            beam('belki', (X0 - 0.1, s * 1.84, Z0 + 1.86), (X1 + 0.1, s * 1.84, Z0 + 1.86), 0.26, 0.2)
        for k in range(3):
            box('deski', X0 - 0.12, X0 + 0.02, -1.45 - 0.1 * k, 1.45 + 0.1 * k, Z0 + k * 0.6, Z0 + k * 0.6 + 0.55, True)
        box('zelazo', X0 - 0.18, X0 - 0.1, -1.3, -1.1, Z0, Z0 + 1.7), box('zelazo', X0 - 0.18, X0 - 0.1, 1.1, 1.3, Z0, Z0 + 1.7)
        # bows and the tilt: it covers three bays, the last is thrown back
        zb, W, H = Z0 + 1.9, 1.88, 2.55
        arc = lambda a, k=1.0: (W * k * math.cos(a) * (1 + 0.10 * math.sin(a)), zb + H * k * math.sin(a) ** 0.85)
        bows = [X0 + 0.1, -2.6, -0.55, 1.35, X1 - 0.1]
        for i, x in enumerate(bows):
            if i in (3, 4):
                rod('belki', [(x, *arc(PI * j / 7)) for j in range(8)], 0.12, 4)
        N = 8
        TX = bows[3]
        xs = [bows[0] - 0.55, bows[0]] + [bows[0] + (TX - bows[0]) * i / 5 for i in range(1, 6)]
        for side in (1, 0):
            V, F = [], []
            for i, x in enumerate(xs):
                k = 1.07 if i else 0.86
                k += (-0.045, 0.035)[i % 2] if i > 1 else 0
                if not side:
                    k -= 0.035
                for j in range(N + 1):
                    y, z = arc(PI * j / N, k)
                    if j in (0, N):
                        z = zb - 0.42 + (0.1 if i % 2 else 0)
                        y = math.copysign(W * (1.13 if side else 1.06), y) if i else y
                    V.append((x, y, z))
            w = N + 1
            for i in range(len(xs) - 1):
                for j in range(N):
                    f = [i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1]
                    f = f[::-1] if side else f     # R39: the outer cloth looks out
                    F.append(f)
            # the hem: weathered dark by the road, its upper edge uneven
            keep, low = [], []
            for f in F:
                js = {i % w for i in f}
                (low if js == {0, 1} or js == {N - 1, N} else keep).append(f)
            raw('plotno', V, keep)
            mid = {}
            for i in range(len(xs)):
                for lo_, up_ in ((0, 1), (N, N - 1)):
                    mid[i * w + lo_] = Vector(V[i * w + lo_]).lerp(Vector(V[i * w + up_]), 0.42 + (0.09 if (i + lo_) % 3 else -0.05))
            for f in low:
                edge = [i for i in f if i in mid]
                raw('plotno_stare', [V[i] if i in mid else mid[i - 1 if i - 1 in mid else i + 1] for i in f], [[0, 1, 2, 3]])
                raw('plotno', [mid[i] if i in mid else V[i] for i in f], [[0, 1, 2, 3]])
            if side:        # patches sewn on, each a little askew
                for i, j, u0, u1, v0, v1, sk in ((2, 6, 0.12, 0.86, 0.1, 0.66, 0.1), (4, 5, 0.2, 0.8, 0.25, 0.95, -0.12), (5, 7, -0.1, 0.55, 0.72, 1.0, 0.08), (3, 1, 0.15, 0.85, 0.3, 0.9, 0.1),
                                                 (1, 5, 0.25, 0.75, 0.0, 0.5, 0.08)):
                    A, B, C, D = (Vector(V[q]) for q in (i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1))
                    P = lambda u, v: A.lerp(B, u).lerp(D.lerp(C, u), v)
                    q = [P(u0, v0), P(u1, v0 + sk), P(u1 + 0.05, v1 + sk), P(u0 + 0.04, v1)]
                    nr = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
                    if nr.dot(q[0] - Vector((q[0].x, 0, zb))) < 0:
                        nr, q = -nr, q[::-1]
                    raw('plotno_stare', [p + nr * 0.07 for p in q], [[0, 1, 2, 3]])
        # the rolled part over the last covered bow
        rod('plotno', [(TX + 0.12, *arc(PI * j / N, 1.08)) for j in range(N + 1)], 0.27, 5)
        # the front of the tilt drawn to a dark oval
        V = [(xs[0] + 0.02, *arc(PI * j / N, 0.86)) for j in range(N + 1)]
        V = [(x, y, z if j not in (0, N) else zb - 0.32) for j, (x, y, z) in enumerate(V)]
        c = (xs[0] + 0.25, 0, zb + 1.0)
        inn = [tuple(Vector(v).lerp(Vector(c), 0.42)) for v in V]
        raw('plotno', V + inn, [[j, j + 1, N + 2 + j, N + 1 + j] for j in range(N)] + [[N, 0, N + 1, 2 * N + 1]])
        raw('belki', inn, [list(range(N + 1))])
        # the load in the open end
        bolt(1.0, -0.85, Z0 + 0.56, 3.6, 0.5, 'granat', ties=()), bolt(1.1, 0.25, Z0 + 0.56, 3.7, 0.5, 'czerwien', ties=())
        bolt(1.0, -0.3, Z0 + 1.42, 3.5, 0.5, 'plotno', ties=())
        with at(0, -2.02, 0):       # the wagon's lamp on the front standard
            wall_lantern(X0 + 0.55, 0.12, Z0 + 0.95, 1.0, 'zelazo')
        # tail board let down, and the ramp
        for s in (-0.7, 0.7):
            beam('deski', (X1 + 0.02, s, Z0 - 0.02), (X1 + 3.35, s, 0.1), 1.1, 0.16)
            for q in (0.27, 0.62):
                p = Vector((X1, s, Z0 + 0.08)).lerp(Vector((X1 + 3.35, s, 0.2)), q)
                beam('belki', p + Vector((0, -0.5, 0.02)), p + Vector((0, 0.5, 0.02)), 0.14, 0.12)
    # cloth on a low pallet, in a heap
    for x in (-3.0, -0.4):
        box('belki', x - 0.18, x + 0.18, -4.2, -1.6, 0, 0.3)
    for i in range(3):
        box('deski', -3.55, 0.15, -4.25 + i * 0.92, -3.4 + i * 0.92, 0.3, 0.46 + rng.uniform(0, 0.04), True)
    ms = ['granat', 'czerwien', 'plotno', 'czerwien', 'granat', 'plotno']
    i = 0
    for k, ys in enumerate(((-3.75, -2.85, -1.95), (-3.3, -2.4), (-2.85,))):
        for y in ys:
            bolt(-1.7 + rng.uniform(-0.15, 0.15), y, 0.95 + k * 0.78, 3.3, 0.46, ms[i], rng.uniform(-0.03, 0.03))
            i += 1
    # barrels and a sack on the left
    barrel(-5.9, -0.9, 0, 1.0, 7), barrel(-4.7, -2.75, 0, 1.0, 7, yaw=0.3)
    sack(-6.15, -3.0, 0, 1.0), sack(-5.1, -4.0, 0, 0.8, yaw=1.0)
    # crates on the right
    crate(6.7, -0.75, 0, 2.1, 2.0, 1.9, 0.06), crate(6.65, -0.7, 2.05, 1.6, 1.5, 1.35, -0.18), crate(6.6, -3.2, 0, 1.8, 1.7, 1.5, -0.1, lid=False)
    with at(6.6, -3.2, 0, -0.1):
        for k, m in ((-0.45, 'czerwien'), (0.0, 'granat'), (0.45, 'plotno')):
            with at(Matrix.Translation((k, -0.05, 1.5)) @ Matrix.Rotation(PI / 2 - 0.25 * (k > 0) + 0.12, 4, 'Y')):
                bolt(0, 0, 0, 1.6, 0.24, m, ties=())
    # the scales: a beam on an A trestle, a sack against brass weights
    SX, SY = 2.35, -2.9
    for yy in (-0.55, 0.55):
        for s in (-1, 1):
            beam('belki', (SX + s * 1.15, SY + yy * 1.6, 0), (SX + s * 0.1, SY + yy * 0.3, 5.1), 0.22, 0.22, ends=False)
        beam('belki', (SX - 0.98, SY + yy * 1.45, 0.75), (SX + 0.98, SY + yy * 1.45, 0.75), 0.16, 0.2, ends=False)
    box('belki', SX - 0.3, SX + 0.3, SY - 0.42, SY + 0.42, 4.95, 5.25, True)
    tilt = 0.09
    arm = [Vector((SX + 1.45 * u, SY, 4.35 + 0.16 * (1 - u * u) - tilt * 1.65 * u * 1.4)) for u in (-1, -0.5, 0, 0.5, 1)]
    for a, b in zip(arm, arm[1:]):
        beam('zelazo', a, b, 0.16, 0.24)
    with at(Matrix.Translation((SX, SY - 0.12, 4.5)) @ Matrix.Rotation(PI / 2, 4, 'X')):
        lathe('plotno', 7, [(0.3, -0.24), (0.3, 0.02)], drop=None)
    prism('zelazo', [(SX - 0.07, 4.6), (SX + 0.07, 4.6), (SX + 0.02, 5.6)], SY - 0.3, SY - 0.24)
    for p in (arm[0], arm[-1]):
        zp = p.z - 2.75
        for k in range(3):
            a = PI / 2 + 2 * PI * k / 3
            rod('zelazo', [p, (p.x + 0.62 * math.cos(a), p.y + 0.62 * math.sin(a), zp + 0.16)], 0.04, 3)
        lathe('zelazo', 7, [(0.45, zp), (0.72, zp + 0.2)], p.x, p.y, None)
    sack(arm[-1].x, SY, arm[-1].z - 2.57, 0.7)
    for dx, dy, s in ((-0.24, -0.08, 1.0), (0.24, 0.1, 0.8)):
        lathe('zelazo', 5, [(0.27 * s, arm[0].z - 2.57), (0.21 * s, arm[0].z - 2.57 + 0.62 * s), (0.1 * s, arm[0].z - 2.57 + 0.68 * s), (0.13 * s, arm[0].z - 2.57 + 0.86 * s)], arm[0].x + dx, SY + dy)


# =============================================================================================== (d) fruit stall
def owoce():
    X, YF, YB = 4.75, -2.0, 3.2
    ZF, ZB = 7.7, 10.0
    # posts, plates, short braces
    for x in (-X, X):
        for y, h in ((YF, ZF), (YB, ZB)):
            box('belki', x - 0.42, x + 0.42, y - 0.42, y + 0.42, 0, 0.45, jt=0.03)
            beam('belki', (x, y, 0.4), (x, y, h), 0.42, 0.42, ends=False)
    for y, h in ((YF, ZF), (YB, ZB)):
        beam('belki', (-X - 0.5, y, h), (X + 0.5, y, h), 0.36, 0.38)
        for s in (-1, 1):
            beam('belki', (s * X, y, h - 1.7), (s * (X - 1.6), y, h - 0.1), 0.26, 0.28, ends=False)
    for x in (-X, X):
        beam('belki', (x, YF, ZF - 0.75), (x, YB, ZB - 0.75), 0.3, 0.32, ends=False)
    # the awning: broad stripes, a belly between the plates, a lip over the front and a short fall behind
    n = 10
    cols = ['bordo' if i % 2 else 'plotno' for i in range(n)]
    prof = [(YB + 0.75, ZB - 0.55), (YB, ZB + 0.32), (1.5, 9.0), (-0.3, 8.22), (YF - 0.1, ZF + 0.26), (YF - 1.25, ZF - 0.32)]
    def fn(u, v):
        k = v * (len(prof) - 1)
        i = min(int(k), len(prof) - 2)
        a, b = prof[i], prof[i + 1]
        t = k - i
        x = -X - 0.7 + (2 * X + 1.4) * u
        return (x, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 0.10 * math.cos(2 * PI * u * n / 2) * (0 < i < 4))
    cloth(fn, cols, len(prof) - 1)
    y, z = prof[-1]
    valance(cols, (-X - 0.7, y, z + 0.02), (X + 0.7, y, z + 0.02), 1.15)
    y, z = prof[0]
    valance(cols, (X + 0.7, y, z + 0.02), (-X - 0.7, y, z + 0.02), 0.8, out=(0, 1, 0))
    # back wall of boards to the shoulder
    for i in range(9):
        a = -X + 0.2 + i * (2 * X - 0.4) / 9
        box('deski', a + 0.03, a + (2 * X - 0.4) / 9 - 0.03, YB - 0.1, YB + 0.1, 0.1, 4.3 + rng.uniform(-0.1, 0.1))
    beam('belki', (-X, YB, 4.4), (X, YB, 4.4), 0.5, 0.22, ends=False)
    # the stepped counter: a boarded front, three shelves with crates tipped to the buyer
    CX0, CX1 = -4.5, 2.35
    for k, (y0, y1, z) in enumerate(((-2.75, -1.35, 1.25), (-1.35, 0.05, 2.1), (0.05, 1.45, 2.95))):
        for i in range(5 if k == 0 else 1):
            m = 5 if k == 0 else 1
            a = CX0 + i * (CX1 - CX0) / m
            box('belki' if k else 'deski', a + 0.02 * (k == 0), a + (CX1 - CX0) / m - 0.02 * (k == 0), y0 + 0.12, y1, 0 if k == 0 else z - 0.9, z - 0.14,
                drop=lambda q, c, k=k: abs(q.z) > 0.9)
        box('belki', CX0 - 0.1, CX1 + 0.1, y0, y1 + 0.05, z - 0.14, z, True)
    for x in (CX0, CX1):
        box('belki', x - 0.08, x + 0.08, -1.3, 1.45, 0, 2.8, drop=down)
    # crates: 4 in a row
    kinds = [['jablka', 'cytryny', 'sliwki', 'kapusta'], ['gruszki', 'winogrona', 'jablka', 'dynie'], ['kapusta', 'jablka', 'cytryny', 'winogrona']]
    w = (CX1 - CX0) / 4
    for k, (yy, z) in enumerate(((-2.08, 1.24), (-0.7, 2.09), (0.72, 2.94))):
        for i, kind in enumerate(kinds[k]):
            with at(CX0 + (i + 0.5) * w, yy, z + 0.06, rng.uniform(-0.03, 0.03), math.radians(15)):
                W, D, H = w - 0.14, 1.28, 0.62
                open_crate(W, D, H, 'deski', 'belki')
                m, r, nx, ny, sz = {'jablka': ('bordo', 0.25, 3, 2, 0.95), 'cytryny': ('zolte', 0.23, 3, 2, 0.85), 'sliwki': ('fiolet', 0.22, 3, 2, 0.95),
                                    'kapusta': ('lisc', 0.40, 2, 1, 0.95), 'gruszki': ('zolte', 0.25, 3, 2, 1.35), 'winogrona': ('fiolet', 0.2, 3, 2, 0.9),
                                    'dynie': ('zolte', 0.42, 2, 1, 0.72)}[kind]
                loft(m, [rect(-W / 2 + 0.13, W / 2 - 0.13, -D / 2 + 0.13, D / 2 - 0.13, H * 0.62), rect(-W / 2 + 0.3, W / 2 - 0.3, -D / 2 + 0.3, D / 2 - 0.3, H * 0.95)], down)
                for a in range(nx):
                    for b in range(ny):
                        fx = -W / 2 + 0.1 + (W - 0.2) * (a + 0.5 + (0.22 if b % 2 else -0.12) * (ny > 1)) / nx
                        fy = -D / 2 + 0.14 + (D - 0.28) * (b + 0.5) / ny
                        fruit(m, fx, fy, H * 0.95 + rng.uniform(-0.02, 0.05), r * rng.uniform(0.95, 1.08), 6 if r > 0.35 else 5, sz)
                if nx == 3:     # one on top
                    fruit(m, 0.05, 0.0, H * 0.95 + r * 0.95, r, 5, sz)
                if kind == 'winogrona' or kind == 'jablka' and k == 0:
                    for sx in (-1, 1):
                        raw('lisc', [(sx * 0.35, -0.55, H + 0.12), (sx * 0.62, -0.3, H + 0.3), (sx * 0.3, -0.12, H + 0.26)], [[0, 1, 2], [0, 2, 1]])
    # flowers on the right: two steps of buckets, the tall ones behind
    box('belki', 2.75, 5.55, 0.1, 1.5, 0, 1.5), box('deski', 2.65, 5.65, 0.0, 1.55, 1.5, 1.66, True)
    def bucket(x, y, z, m, s=1.0, tall=0.0, m2=None):
        lathe('deski', 7, [(0.42 * s, z), (0.56 * s, z + 0.95 * s)], x, y)
        lathe('belki', 7, [(0.52 * s, z + 0.58 * s), (0.54 * s, z + 0.72 * s)], x, y, no_ends)
        h = z + 0.9 * s
        J = lambda: rng.uniform(0.85, 1.15)
        n = 6
        R = [[(x + r * s * math.cos(2 * PI * i / n) * j, y + r * s * math.sin(2 * PI * i / n) * j, h + zz * s) for i in range(n) for j in (J(),)]
             for r, zz in ((0.42, -0.05), (0.78, 0.45 + tall))]
        loft('lisc', R, down, tip=(x, y, h + (0.8 + tall) * s))
        k = 7
        for i in range(k):
            a = 2 * PI * i / k + rng.uniform(-0.25, 0.25)
            q = (0.42 if i % 2 else 0.7) + rng.uniform(-0.05, 0.05)
            bloom(m2 if m2 and i % 3 == 0 else m, x + q * s * math.cos(a), y + q * s * math.sin(a), h + ((0.63 if i % 2 else 0.5) + tall) * s,
                  0.165 * s * rng.uniform(0.92, 1.12), lean=(0.5 * math.cos(a), 0.5 * math.sin(a)))
        bloom(m, x + 0.04, y, h + (0.78 + tall) * s, 0.165 * s)
    bucket(3.4, 0.75, 1.66, 'zolte', 1.0, 0.35), bucket(4.85, 0.75, 1.66, 'bordo', 1.0, 0.25, 'zolte')
    bucket(3.35, -1.0, 0, 'fiolet', 1.1, 0.2), bucket(3.55, -2.85, 0, 'bordo', 1.0), bucket(5.35, -0.7, 0, 'plotno', 1.05, 0.15, 'zolte')
    bucket(5.35, -2.95, 0, 'zolte', 0.95, 0.0, 'fiolet')
    # pumpkins and a tipped basket at the left front corner
    for x, y, r in ((-5.35, -2.9, 0.62), (-4.5, -3.45, 0.42)):
        lathe('zolte', 8, [(r * 0.7, 0), (r, r * 0.45), (r * 0.8, r * 1.0), (r * 0.25, r * 1.12)], x, y, smooth=True)
        beam('lisc', (x, y, r), (x + 0.1, y, r * 1.12 + 0.28), 0.14, 0.14)
    with at(-5.35, -0.6, 0, 0.2):
        open_crate(1.3, 1.9, 1.3)
        loft('bordo', [rect(-0.5, 0.5, -0.8, 0.8, 0.8), rect(-0.35, 0.35, -0.6, 0.6, 1.25)], down)
        for a, b in ((-0.28, -0.55), (0.25, -0.5), (-0.25, 0.02), (0.28, 0.08), (-0.27, 0.58), (0.24, 0.6), (0, -0.2), (0.02, 0.34)):
            fruit('bordo', a, b, 1.28 + (0.24 if abs(a) < 0.1 else 0), 0.29)
    # lanterns on the front posts and one on the back wall
    for s in (-1, 1):
        wall_lantern(s * X, YF - 0.21, 4.9, 1.05)
    lantern(-1.1, YB, 4.5, 1.1)
    # a string of onions and herbs under the front plate, close to the posts
    for x in (-2.9, 2.9):
        q = x * 0.02
        rod('belki', [(x, YF, ZF - 0.1), (x + q, YF, ZF - 1.6)], 0.05, 3)
        for i in range(3):
            bm = 'lisc' if abs(x) > 2.5 else 'zolte'
            lathe(bm, 5, [(0.12, ZF - 0.75 - i * 0.36), (0.24, ZF - 0.55 - i * 0.36), (0, ZF - 0.3 - i * 0.36)], x + (0.09 if i % 2 else -0.09), YF, None)


# ======================================================================================================= objects
def flush(root_name, short):
    root = bpy.data.objects.new(root_name, None)
    SC.collection.objects.link(root)
    tris, lo, hi, per = 0, Vector((1e9,) * 3), Vector((-1e9,) * 3), {}
    for m, (vv, ff, sm) in GEO.items():
        name = 'ryz_%s_%s__%s' % (short, m, COL[m][0])
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in vv], [], ff)
        me.materials.append(MATS[m])
        me.polygons.foreach_set('use_smooth', sm)
        ob = bpy.data.objects.new(name, me)
        SC.collection.objects.link(ob)
        ob.parent = root
        per[m] = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += per[m]
        for v in vv:
            for i in range(3):
                lo[i], hi[i] = min(lo[i], v[i]), max(hi[i], v[i])
    GEO.clear()
    print('MODEL %-22s tris %4d meshes %2d  min %s max %s' % (root_name, tris, len(per), [round(c, 2) for c in lo],
                                                            [round(c, 2) for c in hi]), per)
    if tris > 3500 or len(per) > 8:
        print('  OVER BUDGET')
    return root


ALL = {'ogrodek': (ogrodek, 'city_rynek_garden_01'), 'herold': (herold, 'city_rynek_herald_01'),
       'woz': (woz, 'city_rynek_wagon_01'), 'owoce': (owoce, 'city_rynek_fruit_01')}
MODELS = {}
for k_ in (arg('--only') or ','.join(ALL)).split(','):
    rng.seed(26)
    ALL[k_][0]()
    MODELS[k_] = flush(ALL[k_][1], k_)
    if '--no-glb' not in sys.argv:
        bpy.ops.object.select_all(action='DESELECT')
        for o in (MODELS[k_], *MODELS[k_].children):
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'v2_%s.glb' % k_), use_selection=True, export_format='GLB',
                                  export_yup=True, export_apply=True)
if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
