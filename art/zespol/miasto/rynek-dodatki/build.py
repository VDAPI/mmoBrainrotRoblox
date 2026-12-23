"""Rynek: the Hall of Fame pavilion and the planters (miasto.rynek-dodatki, R21), versions v1, v2 and v3.

    python3 build.py --variant 1|2|3 [--render 1,2,4 | 3 | cam] [--samples 24] [--pct 100] [--no-glb]

v1 "wiata kupiecka": a timber hall with a steep front gable in slate over the board, a gilt laurel in the gable, stepped
   square plinths; octagonal planters with a plank bench round them (a: two clipped balls, b: a clipped cone).
v2 "kamienny portal": the board in a dressed-stone portal between two octagonal turrets with slate spires, class banners
   on the turrets, plinths with corner columns; round carved stone bowls (a: three clipped plates, b: a clipped cube).

v3 = v1 without the louvre: the wall over the board closed with planks, lighter gable planks, plinths with corner columns
   and coursed stones, smaller two-coloured flowers, a round-topped clipped cone.

1 Blender unit = 1 stud, Z up, front = -Y. Pavilion: origin = Data/Town/fame `board` on the ground (Blender x = world x,
Blender y = -world z for facing 180); planter: origin = the plaza spot. GLB is Y up. One mesh per material,
`ryn_<part>__<Roblox material>`, colour in the material, no textures, no lights.
The code's own parts keep their places: the board 12 x 6 x 0.4 at (0, 0, 5), plaques 2.6 x 1.3 x 0.12 at
(plinth, y - 1.46, 1.8), standing height 3.7."""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


VAR = int(arg('--variant', '1'))
SHOTS = [s for s in (arg('--render', '') or '').split(',') if s]
V3 = VAR == 3
rng = random.Random(2100 + VAR)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
PI = math.pi


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


COL = {  # part: (Roblox material, colour, roughness)
    'kamien': ('Slate', '#7E7A72', 0.9),
    'kamien_ciemny': ('Slate', '#55524C', 0.93),
    'kamien_jasny': ('Slate', '#98938A', 0.88),
    'kamien_brudny': ('Slate', '#676155', 0.94),
    'belki': ('Wood', '#3B2A1F', 0.85),
    'deski': ('WoodPlanks', '#33251C', 0.9),
    'dach': ('Slate', '#343B47', 0.82),
    'dach_listwy': ('Slate', '#252A33', 0.86),
    'zloto': ('SmoothPlastic', '#C9A050', 0.42),
    'okna': ('Neon', '#FFB35C', 0.4),
    'klasa_wojownik': ('Fabric', '#A8483A', 0.9),
    'klasa_lowca': ('Fabric', '#4A8450', 0.9),
    'klasa_mag': ('Fabric', '#4672B0', 0.9),
    'klasa_kaplan': ('Fabric', '#D0AE58', 0.9),
    'lawka': ('Wood', '#54402F', 0.88),
    'lisc': ('Grass', '#46683A', 0.95),
    'lisc_ciemny': ('Grass', '#2E4A2C', 0.95),
    'kwiaty': ('SmoothPlastic', '#B5524A', 0.85),
}
if V3:
    COL['deski'] = ('WoodPlanks', '#6A5139', 0.9)
    COL['zolte'] = ('SmoothPlastic', '#D9B44A', 0.85)
KLASY = ['klasa_wojownik', 'klasa_lowca', 'klasa_mag', 'klasa_kaplan']  # Data/Classes.order = plinths 1..4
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


for k, (_, h, r) in COL.items():
    MATS[k] = material(k, h, r, 3.0 if k == 'okna' else 0)

# ------------------------------------------------------------------------------------------------ geometry
GEO = {}
XF = [Matrix()]


class at:
    def __init__(self, x=0, y=0, z=0, yaw=0.0):
        self.m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z')

    def __enter__(self):
        XF.append(XF[-1] @ self.m)

    def __exit__(self, *a):
        XF.pop()


def solid(m, verts, faces, drop=None):
    """A closed piece: normals made to point out, then the faces `drop(normal, centre)` picks are left out."""
    b = bmesh.new()
    vs = [b.verts.new(v) for v in verts]
    for f in faces:
        b.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.normal_update()
    if drop:
        dead = [f for f in b.faces if drop(f.normal, f.calc_center_median())]
        bmesh.ops.delete(b, geom=dead, context='FACES_ONLY')
    vv, ff = GEO.setdefault(m, ([], []))
    b.verts.index_update()
    o = len(vv)
    vv.extend(XF[-1] @ v.co for v in b.verts)
    ff.extend([v.index + o for v in f.verts] for f in b.faces)
    b.free()


def down(n, c):
    return n.z < -0.9


def loft(m, rings, drop=None, cap0=True, cap1=True):
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = []
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append([k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i])
    if cap0:
        f.append(list(range(n)))
    if cap1:
        f.append([(len(rings) - 1) * n + i for i in range(n)])
    solid(m, v, f, drop)


def rect(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def box(m, x0, x1, y0, y1, z0, z1, bottom=False, drop=None, ch=0.0, jt=0.0):
    """ch = the top edge's chamfer; jt = wear of the top corners."""
    rs = [rect(x0, x1, y0, y1, z0)]
    if ch:
        rs.append(rect(x0, x1, y0, y1, z1 - ch))
        rs.append(rect(x0 + ch, x1 - ch, y0 + ch, y1 - ch, z1))
    else:
        rs.append(rect(x0, x1, y0, y1, z1))
    if jt:
        rs[1:] = [[(x + rng.uniform(-jt, jt), y + rng.uniform(-jt, jt), z + rng.uniform(-jt, jt)) for x, y, z in r]
                  for r in rs[1:]]
    d = drop if drop else (None if bottom else down)
    loft(m, rs, d)


def poly(m, n, prof, a0=None, cx=0, cy=0, drop=down, sx=1.0, sy=1.0, cap1=True, jt=0.0):
    """Regular n-gon lathe; prof [(apothem, z)], a flat side to the front."""
    a0 = PI / n if a0 is None else a0
    k = 1 / math.cos(PI / n)
    rs = [[(cx + sx * r * k * math.cos(a0 + 2 * PI * i / n - PI / 2) * (1 + rng.uniform(-jt, jt)),
            cy + sy * r * k * math.sin(a0 + 2 * PI * i / n - PI / 2) * (1 + rng.uniform(-jt, jt)), z) for i in range(n)]
          for r, z in prof]
    if prof[-1][0] < 0.02:      # a tip
        n_ = len(rs) - 1
        v = [p for r in rs[:-1] for p in r] + [(cx, cy, prof[-1][1])]
        f = [[q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i] for q in range(n_ - 1)
             for i in range(n)]
        f += [[(n_ - 1) * n + i, (n_ - 1) * n + (i + 1) % n, n_ * n] for i in range(n)]
        f.append(list(range(n)))
        solid(m, v, f, drop)
    else:
        loft(m, rs, drop, cap1=cap1)


def beam(m, p, q, w, d, up=(0, 0, 1), drop=None, bend=0.0):
    """A squared timber from p to q (w across, d along `up`)."""
    p, q = Vector(p), Vector(q)
    t = (q - p).normalized()
    u = Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0))
    s = t.cross(u).normalized()
    u = s.cross(t)
    rs = [[c + s * a * w / 2 + u * b * d / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c in (p, q)]
    loft(m, rs, drop)


def prism(m, pts, y0, y1, drop=None):
    """(x, z) polygon extruded along y."""
    loft(m, [[(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts]], drop)


def back(n, c):
    return n.y > 0.9


def ball(m, x, y, z, r, segs=8, rows=5, sz=1.0, two=None, jt=0.05, ph=0.0):
    """A clipped green: faceted, the underside in the darker green (`two`)."""
    sd = rng.uniform(0, 99)
    rs = []
    for k in range(rows + 1):
        a = -PI / 2 + PI * k / rows
        rs.append((r * math.cos(a), r * sz * math.sin(a)))
    V = [(0, 0, rs[0][1])]
    for (rr, zz) in rs[1:-1]:
        V += [(rr * math.cos(ph + 2 * PI * i / segs), rr * math.sin(ph + 2 * PI * i / segs), zz) for i in range(segs)]
    V.append((0, 0, rs[-1][1]))
    V = [tuple(Vector(v) * (1 + jt * 2 * noise.noise(Vector(v) * 1.7 / r + Vector((sd, 0, 0)))) + Vector((x, y, z)))
         for v in V]
    F = []
    n = segs
    for i in range(n):
        F.append([0, 1 + (i + 1) % n, 1 + i])
        F.append([len(V) - 1, 1 + (rows - 2) * n + i, 1 + (rows - 2) * n + (i + 1) % n])
        for k in range(rows - 2):
            F.append([1 + k * n + i, 1 + k * n + (i + 1) % n, 1 + (k + 1) * n + (i + 1) % n, 1 + (k + 1) * n + i])
    if two:
        green(V, F)
    else:
        solid(m, V, F)


def green(V, F):
    """Clipped leaves: the underside and every sixth facet in the darker green."""
    dark = lambda n, c: n.z < -0.12 or (n.z < 0.9 and math.sin(c.x * 12.9 + c.y * 78.2 + c.z * 37.7) * 437.5 % 1 < 0.17)
    solid('lisc', V, F, dark)
    solid('lisc_ciemny', V, F, lambda n, c: not dark(n, c))


def lathe_green(n, prof, jt=0.03, cx=0, cy=0, twist=0.0):
    V = [(cx + r * math.cos(PI / n + 2 * PI * i / n + k * twist) * (1 + rng.uniform(-jt, jt)),
          cy + r * math.sin(PI / n + 2 * PI * i / n + k * twist) * (1 + rng.uniform(-jt, jt)), z) for k, (r, z) in enumerate(prof) for i in range(n)]
    F = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(prof) - 1)
         for i in range(n)]
    green(V, F + [list(range(n)), [(len(prof) - 1) * n + i for i in range(n)]])


def shield(m, x, y, z, w, h, d=0.1, rim=True):
    """A small heater shield on a face looking to -Y (its plane at y)."""
    def pts(k):
        return [(x + a * w / 2 * k, z + b * h / 2 * k) for a, b in
                ((-1, 1), (-1, -0.1), (-0.62, -0.62), (0, -1), (0.62, -0.62), (1, -0.1), (1, 1))]
    if rim:
        prism('zloto', pts(1.0), y - d * 0.6, y, back)
        if V3:      # the field lies on the rim: its face only
            prism(m, pts(0.76), y - d * 0.6 - 0.012, y, lambda n, c: n.y > -0.9)
        else:
            prism(m, pts(0.76), y - d, y, back)
    else:
        prism(m, pts(1.0), y - d, y, back)


def wreath(x, y, z, r, n=9, s=1.0):
    """A gilt laurel, open at the top, on a face looking to -Y: two arcs of overlapping leaves and a knot."""
    for sg in (-1, 1):
        for k in range(n):
            a = -PI / 2 + sg * (0.16 + k * (PI * 0.80) / (n - 1))
            cx, cz = x + r * math.cos(a), z + r * math.sin(a)
            for o in (-1, 1):
                t = a + sg * (PI / 2) + o * 0.55
                L, W = 0.62 * s, 0.15 * s
                dx, dz = math.cos(t), math.sin(t)
                tip = (cx + dx * L, y - 0.06, cz + dz * L)
                m1 = (cx + dx * L * 0.42 - dz * W, y - 0.02, cz + dz * L * 0.42 + dx * W)
                m2 = (cx + dx * L * 0.42 + dz * W, y - 0.02, cz + dz * L * 0.42 - dx * W)
                mid = (cx + dx * L * 0.4, y - 0.17, cz + dz * L * 0.4)
                b = (cx, y - 0.04, cz)
                # open at the back: seen from the front only
                open_piece('zloto', [b, m2, tip, m1, mid], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    prism('zloto', [(x - 0.3 * s, z - r - 0.05), (x, z - r - 0.35 * s), (x + 0.3 * s, z - r - 0.05), (x, z - r + 0.25 * s)],
          y - 0.2, y, back)


def open_piece(m, V, F):
    """Loose triangles, turned to face -Y."""
    vv, ff = GEO.setdefault(m, ([], []))
    o = len(vv)
    vv.extend(XF[-1] @ Vector(v) for v in V)
    for f in F:
        a, b, c = (Vector(V[i]) for i in f[:3])
        if (b - a).cross(c - a).y > 0:
            f = f[::-1]
        ff.append([i + o for i in f])


def lantern(x, y, z, s=1.0, back_plate=True):
    """A wall lantern flat on a face looking to -Y: a back plate, a roof, four corner bars' worth of glass, a foot."""
    if back_plate:
        box('dach_listwy', x - 0.3 * s, x + 0.3 * s, y - 0.1, y, z - 0.75 * s, z + 0.95 * s, bottom=True, drop=back)
    c = y - 0.46 * s
    poly('okna', 4, [(0.25 * s, z - 0.42 * s), (0.31 * s, z + 0.42 * s)], cx=x, cy=c, drop=lambda n, k: abs(n.z) > 0.8)
    poly('dach_listwy', 4, [(0.2 * s, z - 0.6 * s), (0.36 * s, z - 0.42 * s)], cx=x, cy=c, drop=None)
    poly('dach_listwy', 4, [(0.46 * s, z + 0.42 * s), (0.12 * s, z + 0.8 * s)], cx=x, cy=c, drop=None)
    poly('zloto', 4, [(0.09 * s, z + 0.8 * s), (0.0, z + 1.1 * s)], cx=x, cy=c)


def slate_slope(e0, e1, r0, r1, rows, tone='dach', over=0.12, seed=0):
    """One roof plane in courses (the lower edge e0-e1, the ridge r0-r1): every course stands `over` proud of the next
    one, its lip in the batten colour, and is broken into 3-4 slates of slightly different height."""
    e0, e1, r0, r1 = map(Vector, (e0, e1, r0, r1))
    nrm = (e1 - e0).cross(r0 - e0).normalized()
    if nrm.z < 0:
        nrm = -nrm
    rr = random.Random(seed)
    for k in range(rows):
        a, b = k / rows, (k + 1) / rows
        w = ((e1 - e0) * (1 - a) + (r1 - r0) * a).length
        n = max(1, round(w / 3.3))
        cuts = [0] + sorted((i + rr.uniform(-0.25, 0.25)) / n for i in range(1, n)) + [1]
        for i in range(n):
            P = lambda s, t: (e0.lerp(e1, s)).lerp(r0.lerp(r1, s), t)
            c0, c1 = cuts[i], cuts[i + 1]
            up = over * rr.uniform(0.75, 1.35)
            lo = a - rr.uniform(0, 0.16) / rows if k else a
            A, B, C, D = P(c0, lo) + nrm * up, P(c1, lo) + nrm * up, P(c1, b) + nrm * 0.0, P(c0, b) + nrm * 0.0
            A0, B0 = P(c0, lo), P(c1, lo)
            t = tone if rr.random() > 0.17 else 'dach_listwy'
            face_dir(t, [A, B, C, D], nrm)
            face_dir('dach_listwy', [A0, B0, B, A], (e0 - r0).normalized())


def face_dir(m, pts, nrm):
    vv, ff = GEO.setdefault(m, ([], []))
    o = len(vv)
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if n.length < 1e-6:
        n = (pts[2] - pts[0]).cross(pts[3] - pts[0])
    P = pts if n.dot(nrm) > 0 else pts[::-1]
    vv.extend(XF[-1] @ Vector(p) for p in P)
    ff.append([o + i for i in range(len(P))])


def board_frame():
    """The model's own field behind the code's 12 x 6 x 0.4 board (thinner, so it never fights it), and the gilt frame."""
    box('belki' if V3 else 'deski', -6.02, 6.02, -0.17, 0.17, 1.98, 8.02, drop=lambda n, c: abs(n.y) < 0.9)
    for z0, z1 in ((1.62, 2.0), (8.0, 8.38)):
        box('zloto', -6.42, 6.42, -0.32, 0.32, z0, z1, bottom=True)
    for s in (-1, 1):
        a, b = sorted((s * 6.0, s * 6.38))
        box('zloto', a, b, -0.32, 0.32, 2.0, 8.0, drop=lambda n, c: abs(n.z) > 0.9)
        for z in (1.81, 8.19):
            for yy in (-0.34, 0.34):
                box('zloto', s * 6.2 - 0.32, s * 6.2 + 0.32, yy - 0.12, yy + 0.12, z - 0.32, z + 0.32, bottom=True,
                    drop=lambda n, c: n.y * yy < -0.05)


PLINTHS = [(-14, -10), (-8, -10), (8, -10), (14, -10)]


def plaque_frame(y=-1.40):
    """Round the code's plaque (2.6 x 1.3 at z 1.8, its face at y - 1.52)."""
    for z0, z1 in ((1.03, 1.15), (2.45, 2.57)):
        box('zloto', -1.42, 1.42, y - 0.16, y, z0, z1, bottom=True, drop=back)
    for s in (-1, 1):
        a, b = sorted((s * 1.3, s * 1.42))
        box('zloto', a, b, y - 0.16, y, 1.15, 2.45, drop=lambda n, c: n.y > 0.9 or abs(n.z) > 0.9)


def no_ends(n, c):
    return abs(n.z) > 0.9


# =================================================================================================== v1 pavilion
def louvre_1(AZ, Yf, Yb):
    poly('zloto', 6, [(0.2, AZ + 0.2), (0.16, AZ + 0.7), (0.42, AZ + 1.05), (0.16, AZ + 1.4), (0.0, AZ + 2.5)], cy=Yf + 0.35)
    poly('zloto', 6, [(0.2, AZ + 0.2), (0.3, AZ + 0.7), (0.0, AZ + 1.3)], cy=Yb - 0.35)
    # the lit louvre on the ridge: a slate box, warm glass between four posts, a small pyramid roof
    with at(0, -0.9):
        box('dach_listwy', -0.95, 0.95, -0.95, 0.95, AZ - 1.1, AZ + 0.75)
        box('belki', -1.05, 1.05, -1.05, 1.05, AZ + 0.75, AZ + 0.95, bottom=True)
        box('okna', -0.62, 0.62, -0.62, 0.62, AZ + 0.95, AZ + 2.2, drop=no_ends)
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('belki', (sx * 0.74, sy * 0.74, AZ + 0.9), (sx * 0.74, sy * 0.74, AZ + 2.25), 0.28, 0.28, drop=no_ends)
        poly('dach_listwy', 4, [(1.32, AZ + 2.15), (1.32, AZ + 2.32)], drop=lambda n, c: n.z > 0.9)
        poly('dach', 4, [(1.3, AZ + 2.32), (0.62, AZ + 3.4), (0.0, AZ + 5.4)])
        poly('zloto', 5, [(0.16, AZ + 5.0), (0.34, AZ + 5.5), (0.0, AZ + 6.7)])


def pavilion_1():
    # a low floor of worn slabs (its top at 0.4), the step the old board had
    X, Y0, Y1 = 9.3, -4.6, 1.75
    box('kamien_ciemny', -X, X, Y0, Y1, 0, 0.28)
    xs = [-X + 0.2, -5.3, -1.7, 2.1, 5.5, X - 0.2]
    for i in range(5):
        box(('kamien', 'kamien_brudny', 'kamien', 'kamien_jasny', 'kamien')[i], xs[i] + 0.04, xs[i + 1] - 0.04, Y0 + 0.2,
            -1.9, 0.2, 0.42, ch=0.06, jt=0.025)
    box('kamien_brudny', -X + 0.2, X - 0.2, -1.84, Y1 - 0.15, 0.2, 0.4)
    # four posts on stone feet: the back pair holds the board, the front pair the gable
    PX = 7.45
    for s in (-1, 1):
        for y in (0.35, -3.6):
            with at(s * PX, y):
                box('kamien_ciemny', -0.95, 0.95, -0.95, 0.95, 0.3, 0.85, ch=0.08, jt=0.02)
                box('kamien', -0.75, 0.75, -0.75, 0.75, 0.85, 1.75, drop=no_ends)
                box('kamien_brudny', -0.79, 0.79, -0.79, 0.79, 1.75, 2.5, ch=0.0, drop=no_ends)
                loft('kamien_jasny', [rect(-0.92, 0.92, -0.92, 0.92, 2.5), rect(-0.92, 0.92, -0.92, 0.92, 2.72),
                                      rect(-0.56, 0.56, -0.56, 0.56, 2.98)])
                box('belki', -0.5, 0.5, -0.5, 0.5, 2.9, 10.3, drop=no_ends)
                box('belki', -0.66, 0.66, -0.66, 0.66, 9.2, 9.6, bottom=True)
        # wall plates along the sides, with braces
        box('belki', s * PX - 0.42, s * PX + 0.42, -5.0, 1.9, 9.95, 10.7, bottom=True)
        beam('belki', (s * PX, -3.2, 7.4), (s * PX, -1.0, 10.0), 0.5, 0.45)
        lantern(s * PX, -4.1, 6.3, 1.0)
        # the braces of the front gable (short, high: the board stays clear)
        a, b, c = (s * (PX - 0.35), -3.6, 7.5), (s * (PX - 1.1), -3.6, 9.0), (s * (PX - 2.5), -3.6, 10.0)
        beam('belki', a, b, 0.5, 0.5, up=(0, 1, 0))
        beam('belki', b, c, 0.5, 0.5, up=(0, 1, 0))
    # the board between the back posts
    board_frame()
    box('belki', -7.1, 7.1, -0.0, 0.7, 8.55, 9.25, bottom=True)
    box('belki', -7.1, 7.1, 0.0, 0.7, 0.95, 1.55, bottom=True)
    if V3:      # the wall over the board and beside it, closed with dark planks in the board's own plane
        hid = lambda n, c: abs(n.z) > 0.9 or abs(c.x) > 6.99     # inside the posts
        for i in range(8):
            d = (0.0, 0.07, 0.02, 0.09)[i % 4] + rng.uniform(0, 0.02)
            box('belki', -7.0 + 1.75 * i, -5.25 + 1.75 * i, 0.12 - d, 0.55 + d, 9.2, 10.75, drop=hid)
        box('belki', -7.1, 7.1, 0.02, 0.62, 8.3, 8.6, bottom=True)
        for s in (-1, 1):
            box('belki', *sorted((s * 6.3, s * 7.0)), 0.1, 0.5, 1.5, 8.6, drop=hid)
    # the front tie beam: bowed a little up in the middle, four class shields on it, a gilt line below
    pts = [(-8.4, 9.95), (8.4, 9.95), (8.4, 10.75), (4, 10.92), (0, 11.0), (-4, 10.92), (-8.4, 10.75)]
    prism('belki', pts, -4.05, -3.2)
    box('zloto', -7.0, 7.0, -4.12, -4.05, 9.98, 10.12, bottom=True, drop=back)
    for i, k in enumerate(KLASY):
        shield(k, (-5.1, -1.75, 1.75, 5.1)[i], -4.05, 10.42, 1.25, 1.45, 0.2)
    # the roof: steep, with a kick at the eaves; ridge along y
    EX, EZ, KX, KZ, AZ, Yf, Yb = 9.7, 9.7, 7.2, 11.6, 20.6, -5.5, 2.5
    for s in (-1, 1):
        slate_slope((s * EX, Yf, EZ), (s * EX, Yb, EZ), (s * KX, Yf, KZ), (s * KX, Yb, KZ), 2, seed=10 + s)
        slate_slope((s * KX, Yf, KZ), (s * KX, Yb, KZ), (0, Yf, AZ), (0, Yb, AZ), 9, seed=20 + s)
        # the underside
        for a, b in (((EX, EZ), (KX, KZ)), ((KX, KZ), (0, AZ))):
            P = [Vector((s * a[0], Yf, a[1] - 0.02)), Vector((s * a[0], Yb, a[1] - 0.02)),
                 Vector((s * b[0], Yb, b[1] - 0.02)), Vector((s * b[0], Yf, b[1] - 0.02))]
            face_dir('belki' if V3 else 'deski', P, Vector((-s * 0.7, 0, -0.7)))
        # barge boards, front and back
        for y in (Yf, Yb):
            y0, y1 = (y - 0.12, y + 0.22) if y < 0 else (y - 0.22, y + 0.12)
            inner = (lambda n, c: abs(n.x) > 0.99 and min(abs(c.x), abs(abs(c.x) - KX)) < 0.01) if V3 else None
            prism('belki', [(s * (EX + 0.1), EZ - 0.35), (s * (EX + 0.05), EZ + 0.22), (s * KX, KZ + 0.24),
                            (s * KX * 1.0, KZ - 0.5)], y0, y1, inner)
            prism('belki', [(s * KX, KZ - 0.5), (s * KX, KZ + 0.24), (0, AZ + 0.3), (0, AZ - 0.85)], y0, y1, inner)
    # ridge, finials
    prism('dach_listwy', [(-0.34, AZ - 0.15), (0, AZ + 0.42), (0.34, AZ - 0.15)], Yf - 0.05, Yb + 0.05)
    if V3:      # smooth gilt buds, no side points
        for yy, q in ((Yf + 0.35, 1.0), (Yb - 0.35, 0.85)):
            poly('zloto', 7 if yy < 0 else 6, [(0.26 * q, AZ + 0.1), (0.2 * q, AZ + 0.55 * q), (0.46 * q, AZ + 0.85 * q), (0.53 * q, AZ + 1.2 * q),
                              (0.38 * q, AZ + 1.62 * q), (0.17 * q, AZ + 1.95 * q)][:9 if yy < 0 else 5] + [(0.0, AZ + 2.15 * q)], cy=yy)
    else:
        louvre_1(AZ, Yf, Yb)
    # low plank sides between the posts, a rail on top
    for s in (-1, 1):
        for i in range(4):
            y = -2.75 + i * 0.62
            box('deski', s * PX - 0.1 + rng.uniform(-0.03, 0.03), s * PX + 0.1, y, y + 0.56, 0.35, 2.6 + rng.uniform(-0.1, 0.05),
                drop=lambda n, c: abs(n.x) < 0.9)
        box('belki', s * PX - 0.24, s * PX + 0.24, -2.85, -0.4, 2.5, 2.78, bottom=True, drop=lambda n, c: abs(n.y) > 0.9)
    # the front gable: upright planks of uneven depth, two raking struts, the gilt laurel round the city's rhomb
    for y, sgn, col in ((-3.9, -1, 'deski'), (0.9, 1, 'deski')):
        for q in (0.02, -0.02):     # the backing behind the joints, seen from both sides
            face_dir('dach_listwy', [Vector((x, y - sgn * 0.02 + q * 0.5, z)) for x, z in
                                     ((-7.1, 10.7), (7.1, 10.7), (7.1, KZ), (0, AZ - 0.35), (-7.1, KZ))], Vector((0, q, 0)))
        n = 9
        for i in range(n):
            x0, x1 = -7.0 + 14.0 * i / n, -7.0 + 14.0 * (i + 1) / n
            top = lambda x: KZ - 0.1 + (AZ - KZ - 0.35) * (1 - abs(x) / KX)
            d = rng.uniform(0.0, 0.1)
            P = [(x0 + 0.04, 10.8), (x1 - 0.04, 10.8), (x1 - 0.04, top(x1))]
            if x0 < 0 < x1:
                P.append((0, top(0)))
            P.append((x0 + 0.04, top(x0)))
            Q = [Vector((px, y + sgn * d, pz)) for px, pz in P]
            face_dir(col, Q, Vector((0, sgn, 0)))
    box('belki', -7.0, 7.0, 0.55, 0.95, 10.6, 11.1, bottom=True)
    for s in (-1, 1):
        beam('belki', (s * 5.7, -4.0, 10.9), (s * 2.35, -4.0, 14.6), 0.42, 0.4, up=(0, 1, 0))
    if V3:      # the back gable: the same struts and a gilt rhomb
        for s in (-1, 1):
            beam('belki', (s * 5.7, 1.05, 11.0), (s * 2.35, 1.05, 14.7), 0.42, 0.3, up=(0, 1, 0), drop=lambda n, c: n.y < -0.9)
        prism('zloto', [(-0.72, 13.5), (0, 12.5), (0.72, 13.5), (0, 14.5)], 0.95, 1.2, lambda n, c: n.y < -0.9)
        prism('klasa_mag', [(-0.46, 13.5), (0, 12.86), (0.46, 13.5), (0, 14.14)], 1.0, 1.215, lambda n, c: n.y < 0.9)
    beam('belki', (-3.6, -4.02, 16.25), (3.6, -4.02, 16.25), 0.4, 0.45)
    wreath(0, -4.02, 13.45, 1.62, n=8, s=1.1)
    prism('zloto', [(-0.72, 13.5), (0, 12.5), (0.72, 13.5), (0, 14.5)], -4.2, -3.9, back)
    prism('klasa_mag', [(-0.46, 13.5), (0, 12.86), (0.46, 13.5), (0, 14.14)], -4.27, -3.9, back)
    # plinths: two worn steps, a panelled shaft, a gilt band under a heavy cornice (standing height 3.7)
    for i, (px, py) in enumerate(PLINTHS):
        if V3:
            plinth_3(i, px, py)
            continue
        with at(px, py):
            box('kamien_ciemny', -2.2, 2.2, -2.2, 2.2, 0, 0.5, ch=0.09, jt=0.03)
            box('kamien', -1.85, 1.85, -1.85, 1.85, 0.5, 0.92, ch=0.12, jt=0.02)
            box('kamien_brudny', -1.5, 1.5, -1.4, 1.4, 0.9, 3.2, drop=no_ends)
            for sx in (-1, 1):
                a, b = sorted((sx * 1.44, sx * 1.74))
                for y0 in (-1.6, 1.2):
                    box('kamien', a, b, y0, y0 + 0.4, 0.9, 3.12, drop=no_ends)
            box('zloto', -1.8, 1.8, -1.66, 1.66, 3.1, 3.26, bottom=True)
            loft('kamien_jasny', [rect(-1.62, 1.62, -1.5, 1.5, 3.24), rect(-1.95, 1.95, -1.95, 1.95, 3.42),
                                  rect(-1.95, 1.95, -1.95, 1.95, 3.6), rect(-1.85, 1.85, -1.85, 1.85, 3.7)], None)
            plaque_frame()
            shield(KLASY[i], 0, -1.4, 2.84, 0.6, 0.5, 0.24, rim=True)


def plinth_3(i, px, py):
    """Cut corners with columns; the shaft is laid of whole stones, the darker ones at the ground and under the cornice."""
    cut = lambda r, c, z: [(-r + c, -r, z), (r - c, -r, z), (r, -r + c, z), (r, r - c, z), (r - c, r, z),
                           (-r + c, r, z), (-r, r - c, z), (-r, -r + c, z)]
    with at(px, py):
        loft('kamien_ciemny', [cut(2.2, 0.42, 0), cut(2.14, 0.42, 0.5)], down)
        loft('kamien', [cut(1.92, 0.38, 0.5), cut(1.72, 0.3, 0.95)], down)
        box('kamien_brudny', -1.42, 1.42, -1.4, 1.4, 0.9, 3.15, drop=lambda n, c: n.y > -0.9)
        # stones: (from, to, z0, z1, tone) on a face; every one stands a little proud and is bevelled
        T = ('kamien_ciemny', 'kamien_brudny', 'kamien', 'kamien_ciemny', 'kamien_brudny')
        side = [(-1.3, 0.15, 0.94, 1.66), (0.15, 1.3, 0.94, 1.66), (-1.3, 1.3, 1.66, 2.42), (-1.3, -0.2, 2.42, 3.1),
                (-0.2, 1.3, 2.42, 3.1)]
        for f, yaw in enumerate((PI / 2, -PI / 2, PI)):
            with at(0, 0, 0, yaw):
                tone = {0: (0, 2, 2, 1, 0), 1: (2, 0, 2, 0, 2), 2: (0, 2, 2, 2, 1)}[(f + i) % 3]
                for (x0, x1, z0, z1), t in zip(side, tone):
                    stone(T[t], x0, x1, z0, z1, -1.4 if yaw == PI else -1.42)
        for (x0, x1), t in zip(((-1.3, -0.36), (0.36, 1.3)), ((0, 2) if i % 2 else (2, 0))):
            stone(T[t], x0, x1, 2.6, 3.1, -1.4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                poly('kamien_jasny', 5 if sy < 0 else 4, [(0.25, 0.92), (0.21, 3.12)], cx=sx * 1.56, cy=sy * 1.52, drop=no_ends)
        loft('zloto', [cut(1.84, 0.3, 3.1), cut(1.84, 0.3, 3.24)], no_ends)
        loft('kamien_jasny', [cut(1.78, 0.3, 3.24), cut(2.0, 0.36, 3.45), cut(1.93, 0.34, 3.7)], down)
        plaque_frame()
        shield(KLASY[i], 0, -1.4, 2.84, 0.6, 0.5, 0.24, rim=True)


def stone(m, x0, x1, z0, z1, y):
    """One dressed stone in a wall looking to -Y: a bevelled face, closed joints behind it."""
    g, d = 0.05, rng.uniform(0.045, 0.07)
    A = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    B = [(x0 + g, y - d, z0), (x1 - g, y - d, z0), (x1 - g, y - d, z1 - g), (x0 + g, y - d, z1 - g)]
    loft(m, [A, B], lambda n, c: n.y > 0.9 or n.z < -0.9)


# =================================================================================================== v2 pavilion
def pavilion_2():
    X, Y0, Y1 = 7.2, -3.2, 1.7
    box('kamien_ciemny', -X, X, Y0, Y1, 0, 0.26)
    xs = [-X + 0.2, -3.6, 0.3, 3.7, X - 0.2]
    for i in range(4):
        box(('kamien', 'kamien_jasny', 'kamien', 'kamien_brudny')[i], xs[i] + 0.04, xs[i + 1] - 0.04, Y0 + 0.2, Y1 - 0.15,
            0.2, 0.42, ch=0.06, jt=0.025)
    TX = 8.0
    # the turrets: banded octagons, a lit slit, a gallery, a slate spire
    for s in (-1, 1):
        with at(s * TX, 0.1):
            poly('kamien_ciemny', 8, [(2.0, 0), (2.0, 0.7), (1.66, 1.05)], cap1=False)
            z = 1.0
            for k, (h, m) in enumerate(((2.5, 'kamien_brudny'), (2.4, 'kamien'), (2.5, 'kamien_brudny'), (2.3, 'kamien'))):
                r = 1.52 - 0.012 * k + (0.05 if k % 2 else 0)
                poly(m, 8, [(r, z), (r, z + h)], drop=no_ends)
                z += h
            # corbelled gallery
            poly('kamien_ciemny', 8, [(1.45, z), (1.95, z + 0.6), (1.95, z + 0.95)], drop=lambda n, c: n.z > 0.9)
            poly('kamien', 8, [(1.62, z + 0.9), (1.62, z + 2.7)], drop=no_ends)
            for k in range(8):
                with at(0, 0, 0, k * PI / 4):
                    if k in (0, 1, 7, 2, 6) or k == 4:
                        box('okna', -0.32, 0.32, -1.68, -1.6, z + 1.25, z + 2.35, drop=lambda n, c: n.y > -0.9)
                    if k in (0, 1, 2, 5, 6, 7):
                        beam('kamien_jasny', (0.68, -1.64, z + 0.95), (0.68, -1.64, z + 2.7), 0.26, 0.26, up=(0, 1, 0),
                             drop=no_ends)
            zz = z + 2.65
            poly('dach_listwy', 8, [(2.3, zz), (2.34, zz + 0.18)], drop=lambda n, c: n.z > 0.9)
            poly('dach', 8, [(2.28, zz + 0.16), (1.62, zz + 1.35)], drop=no_ends, cap1=False)
            poly('dach_listwy', 8, [(1.78, zz + 1.2), (1.60, zz + 1.42)], drop=no_ends)
            poly('dach', 8, [(1.62, zz + 1.38), (0.98, zz + 3.6)], drop=no_ends, cap1=False)
            poly('dach_listwy', 8, [(1.12, zz + 3.45), (0.95, zz + 3.66)], drop=no_ends)
            poly('dach', 8, [(0.96, zz + 3.62), (0.12, zz + 7.0)], drop=no_ends, cap1=False)
            poly('zloto', 6, [(0.2, zz + 6.7), (0.16, zz + 7.1), (0.4, zz + 7.45), (0.15, zz + 7.8), (0.0, zz + 9.2)])
            # class banners on the two diagonal faces to the square: a gilt rail, the cloth with a swallow tail
            for q, yaw in ((0, -PI / 4), (1, PI / 4)):
                i = q if s < 0 else 2 + q
                with at(0, 0, 0, yaw):
                    box('zloto', -0.68, 0.68, -1.86, -1.68, 9.0, 9.18, bottom=True)
                    prism(KLASY[i], [(-0.54, 9.0), (-0.54, 4.5), (0, 5.15), (0.54, 4.5), (0.54, 9.0)], -1.8, -1.72)
                    prism('zloto', [(-0.32, 7.4), (0, 6.9), (0.32, 7.4), (0, 7.9)], -1.84, -1.8, back)
            lantern(0, -1.56, 6.0, 1.05)
    # the wall between them: the plinth course, the board's reveal, the lintel of wedge stones, the frieze
    box('kamien_brudny', -6.7, 6.7, -0.75, 0.75, 0.4, 1.3, ch=0.12)
    for s in (-1, 1):
        a, b = sorted((s * 6.35, s * 6.85))
        box('kamien', a, b, -0.75, 0.75, 1.2, 8.5, drop=no_ends)
    board_frame()
    n = 9
    for i in range(n):
        x0, x1 = -6.8 + 13.6 * i / n, -6.8 + 13.6 * (i + 1) / n
        t = 0.22 * ((i + 0.5) / n - 0.5) * 2
        key = i == n // 2
        d = 0.98 if key else 0.8 + rng.uniform(0, 0.05)
        prism('kamien_jasny' if key else ('kamien', 'kamien_brudny')[i % 2],
              [(x0 + 0.03 - t * 0.0, 8.42), (x1 - 0.03, 8.42), (x1 - 0.03 + t, 9.75 + (0.35 if key else 0)),
               (x0 + 0.03 + t, 9.75 + (0.35 if key else 0))], -d, d)
    box('kamien', -6.9, 6.9, -0.7, 0.7, 9.6, 11.6, drop=no_ends)
    box('zloto', -6.6, 6.6, -0.78, -0.7, 11.2, 11.36, bottom=True, drop=back)
    # the steep pent roof on the wall, its ridge along x, carried on consoles over the board
    ER, YR, RZ = 11.5, 2.15, 16.6
    for s in (-1, 1):
        slate_slope((-6.5, s * YR, ER), (6.5, s * YR, ER), (-6.5, 0, RZ), (6.5, 0, RZ), 5, seed=40 + s)
        face_dir('belki', [Vector((-6.5, s * YR, ER - 0.02)), Vector((6.5, s * YR, ER - 0.02)),
                           Vector((6.5, s * 0.6, ER - 0.02)), Vector((-6.5, s * 0.6, ER - 0.02))], Vector((0, 0, -1)))
        box('belki', -6.5, 6.5, *sorted((s * YR, s * (YR - 0.25))), ER - 0.3, ER + 0.06, bottom=True)
        for x in (-5.6, -2.9, 2.9, 5.6):
            loft('belki', [[(x + dx, s * yy, zz) for yy, zz in ((0.68, 9.9), (0.68, 11.2), (2.0, 11.2), (1.75, 10.8))]
                           for dx in (-0.2, 0.2)])
    prism_x('dach_listwy', [(-0.32, RZ - 0.2), (0, RZ + 0.38), (0.32, RZ - 0.2)], -6.5, 6.5)
    # the stone gable before the roof: the laurel round the rhomb, a gilt finial, scrolled shoulders
    g = [(-2.6, 10.05), (2.6, 10.05), (2.6, 13.0), (2.15, 13.35), (2.0, 14.6), (0, 17.2), (-2.0, 14.6), (-2.15, 13.35),
         (-2.6, 13.0)]
    prism('kamien', g, -2.05, -0.7)
    for s in (-1, 1):
        prism('kamien_jasny', [(s * 1.9, 14.35), (s * 2.35, 14.6), (0, 17.7), (0, 17.0)], -2.25, -0.6)
        prism('kamien_jasny', [(s * 1.95, 13.2), (s * 2.9, 12.9), (s * 2.9, 13.2), (s * 1.95, 13.8)], -2.25, -0.6)
        prism('kamien_ciemny', [(s * 2.1, 10.05), (s * 2.6, 10.05), (s * 2.35, 9.2), (s * 2.1, 9.0)], -1.75, -0.7)
    box('kamien_ciemny', -2.75, 2.75, -2.2, -0.7, 9.95, 10.25, bottom=True)
    wreath(0, -2.05, 13.3, 1.4, n=8, s=1.0)
    prism('zloto', [(-0.6, 13.35), (0, 12.45), (0.6, 13.35), (0, 14.25)], -2.28, -2.0, back)
    prism('dach_listwy', [(-0.38, 13.35), (0, 12.78), (0.38, 13.35), (0, 13.92)], -2.35, -2.0, back)
    poly('zloto', 6, [(0.24, 17.4), (0.18, 17.9), (0.42, 18.25), (0.0, 19.4)], cy=-1.4)
    # plinths: cut corners with columns, a round-cut foot; a lantern stone between the plinths of a pair
    for i, (px, py) in enumerate(PLINTHS):
        with at(px, py):
            poly('kamien_ciemny', 8, [(2.2, 0), (2.12, 0.5)], jt=0.004)
            cut = lambda r, c, z: [(-r + c, -r, z), (r - c, -r, z), (r, -r + c, z), (r, r - c, z), (r - c, r, z),
                                   (-r + c, r, z), (-r, r - c, z), (-r, -r + c, z)]
            loft('kamien', [cut(1.86, 0.4, 0.5), cut(1.6, 0.3, 0.95)], lambda n, c: abs(n.z) > 0.95)
            box('kamien_brudny', -1.44, 1.44, -1.4, 1.4, 0.9, 3.25, drop=no_ends)
            for sx in (-1, 1):
                poly('kamien_jasny', 6, [(0.25, 0.9), (0.21, 3.1)], cx=sx * 1.56, cy=-1.5, drop=no_ends)
                poly('kamien_jasny', 4, [(0.21, 0.9), (0.21, 3.1)], cx=sx * 1.54, cy=1.48, drop=no_ends)
            loft('zloto', [cut(1.8, 0.3, 3.08), cut(1.8, 0.3, 3.22)], lambda n, c: n.z > 0.9)
            loft('kamien_jasny', [cut(1.76, 0.3, 3.22), cut(2.0, 0.36, 3.42), cut(2.0, 0.36, 3.6), cut(1.88, 0.34, 3.7)],
                 down)
            plaque_frame()
            shield(KLASY[i], 0, -1.4, 2.84, 0.62, 0.5, 0.24, rim=True)
    for x in (-11, 11):
        with at(x, -10.6):
            poly('kamien', 4, [(0.55, 0), (0.55, 0.5), (0.4, 0.7), (0.36, 2.7), (0.56, 2.95), (0.56, 3.1)])
            poly('okna', 4, [(0.3, 3.1), (0.36, 3.95)], drop=no_ends)
            poly('dach_listwy', 4, [(0.56, 3.92), (0.5, 4.08), (0.1, 4.6)], drop=None)
            poly('zloto', 4, [(0.12, 4.55), (0.0, 5.0)])


def prism_x(m, pts, x0, x1):
    loft(m, [[(x0, y, z) for y, z in pts], [(x1, y, z) for y, z in pts]])


# ======================================================================================================= planters
def flowers(r, z, n, size, ph=0.0, leaf='lisc', bloom='kwiaty'):
    """A ring of leafy tufts (four-sided, leaning out) with a bloom on each."""
    for i in range(n):
        a = ph + 2 * PI * i / n + rng.uniform(-0.08, 0.08)
        s = size * rng.uniform(0.85, 1.2)
        with at(r * math.cos(a), r * math.sin(a), z, a + rng.uniform(-0.3, 0.3)):
            poly(leaf, 5, [(s * 0.66, 0), (s * 0.34, s * 0.5)], jt=0.08)
            t, h = s * 0.4, s * 0.62        # one round bloom: a low eight-faced bud on the leaves
            solid(bloom, [(t, 0, h), (0, t, h), (-t, 0, h), (0, -t, h), (0, 0, h + t * 0.62), (0, 0, h - t * 0.5)],
                  [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]],
                  lambda n, c: n.z < 0)


def flowers_3(r, z, n, size, ph, first):
    """Leafy tufts with two small round buds on each, red and yellow."""
    for i in range(n):
        a = ph + 2 * PI * i / n + rng.uniform(-0.1, 0.1)
        s = size * rng.uniform(0.85, 1.15)
        with at(r * math.cos(a), r * math.sin(a), z, a + rng.uniform(-0.25, 0.25)):
            poly('lisc', 4, [(s * 0.62, 0), (s * 0.3, s * 0.45)], jt=0.12)
            for k, (x, y, h) in enumerate(((0.16, -0.3, 0.6), (0.06, 0.32, 0.46))):
                t = s * 0.21 * rng.uniform(0.9, 1.1)
                x, y, h, w = x * s, y * s, h * s, rng.uniform(0, 1.5)
                # an octahedron lying on a face: a flat top, no point, reads round
                V = [(x + t * 1.05 * math.cos(w + q * PI / 3), y + t * 1.05 * math.sin(w + q * PI / 3), h + t * (0.6, -0.6)[q % 2])
                     for q in range(6)]
                solid('zolte' if (i + k + first) % 3 == 0 else 'kwiaty', V,
                      [[0, 2, 4], [1, 3, 5]] + [[q, (q + 1) % 6, (q + 2) % 6] for q in range(6)])


def planter_1(kind):
    # the octagonal trough: a dark foot, the wall, a worn light rim, earth
    poly('kamien' if V3 else 'kamien_ciemny', 8, [(2.0, 0), (2.0, 0.32), (1.88, 0.42)], drop=no_ends, cap1=False)
    poly('kamien', 8, [(1.86, 0.3), (1.82, 1.75)], drop=no_ends, jt=0.004)
    poly('kamien', 8, [(1.8, 1.72), (2.02, 1.84), (2.02, 2.02), (1.9, 2.1), (1.55, 2.1), (1.52, 1.9)],
         drop=lambda n, c: abs(n.z) > 0.999 and (c.x ** 2 + c.y ** 2) < 0.1)
    poly('lawka', 8, [(1.56, 1.8), (1.56, 1.96)], drop=lambda n, c: n.z < 0.9)
    # the bench: eight planks with mitred ends on stone consoles
    k = math.tan(PI / 8)
    for i in range(8):
        with at(0, 0, 0, i * PI / 4):
            dz = rng.uniform(-0.03, 0.03)
            r0, r1, z0, z1 = 1.84, 2.93, 1.12, 1.34
            loft('lawka', [[(-r0 * k + 0.05, -r0, z), (r0 * k - 0.05, -r0, z), (r1 * k - 0.05, -r1, z),
                            (-r1 * k + 0.05, -r1, z)] for z in (z0, z1 + dz)], back if not V3 else lambda n, c: abs(n.y) > 0.9 and c.y > -2 or n.z < -0.9)
        with at(0, 0, 0, (i + 0.5) * PI / 4):
            loft('lawka' if V3 else 'kamien_ciemny', [[(dx, -2.0, 0.0), (dx, -2.0, 1.12), (dx, -2.95, 1.12), (dx, -2.55, 0.0)]
                                   for dx in (-0.2, 0.2)], lambda n, c: n.y > 0.9 or abs(n.z) > 0.9)
    poly('lawka', 5, [(0.24, 1.9), (0.14, 3.9)] if V3 else [(0.26, 1.9), (0.17, 2.4), (0.15, 3.9)], drop=no_ends)
    if kind == 'a':
        ball('lisc', 0, 0, 5.0, 1.75, 8, 5, 0.94, 'lisc_ciemny', jt=0.17 if V3 else 0.05)
        poly('lawka', 4, [(0.13, 6.3), (0.12, 7.0)], drop=no_ends)
        ball('lisc', 0, 0, 7.55, 1.02, 7, 4, 0.94, 'lisc_ciemny', ph=0.3)
    elif V3:    # a clipped sugar loaf, its top cut and rounded
        lathe_green(8, [(1.0, 2.9), (1.68, 3.5), (1.52, 5.2), (1.1, 7.0), (0.74, 7.95), (0.3, 8.3)], jt=0.045,
                    twist=0.22)
    else:
        # a tall clipped cone, its facets wound round it
        lathe_green(8, [(1.0, 2.9), (1.7, 3.5), (1.42, 5.0), (1.02, 6.6), (0.56, 8.0), (0.06, 9.2)], twist=0.3)
    if V3:
        flowers_3(1.12, 1.94, 5, 0.8, 0.2 if kind == 'a' else 0.7, 0 if kind == 'a' else 1)
        return
    flowers(1.08, 1.94, 6, 0.8, 0.2 if kind == 'a' else 0.7)


def planter_2(kind):
    # a round carved bowl on a stepped foot; the lower step is a seat's height
    poly('kamien_ciemny', 10, [(2.84, 0), (2.84, 0.5), (2.7, 0.64)])
    poly('kamien', 10, [(1.55, 0.6), (1.35, 0.95), (2.05, 1.55), (2.32, 2.25)], drop=no_ends, cap1=False)
    poly('kamien', 10, [(2.3, 2.2), (2.55, 2.32), (2.55, 2.6), (2.05, 2.66), (2.0, 2.45)],
         drop=lambda n, c: c.x ** 2 + c.y ** 2 < 0.1)
    poly('lawka', 10, [(2.06, 2.3), (2.06, 2.5)], drop=lambda n, c: n.z < 0.9)
    # the carving: five rhombs under the rim
    for i in range(5):
        with at(0, 0, 0, i * 2 * PI / 5):
            V = [(-0.6, -2.12, 1.86), (0, -1.86, 1.36), (0.6, -2.12, 1.86), (0, -2.33, 2.27), (0, -2.27, 1.86)]
            open_piece('kamien', V, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    if kind == 'a':     # a tree trained in three clipped plates
        poly('lawka', 5, [(0.32, 2.4), (0.2, 3.0), (0.14, 8.0)], drop=no_ends)
        for (x, y, z, r, h) in ((0.0, 0, 4.1, 2.35, 1.15), (0.1, 0.05, 6.0, 1.65, 1.0), (0, 0, 7.65, 1.0, 1.15)):
            lathe_green(8, [(r * 0.62, z), (r, z + h * 0.42), (r * 0.66, z + h)], cx=x, cy=y)
    else:               # a clipped cube on a stem, a small one on top
        poly('lawka', 5, [(0.32, 2.4), (0.2, 3.0), (0.17, 4.4)], drop=no_ends)
        def cube(x, y, z, r, h, a):
            with at(x, y, z, a):
                c = r * 0.2
                def ring(q, zz):
                    return [(-q + c, -q, zz), (q - c, -q, zz), (q, -q + c, zz), (q, q - c, zz), (q - c, q, zz),
                            (-q + c, q, zz), (-q, q - c, zz), (-q, -q + c, zz)]
                R = [ring(r - 0.2, 0), ring(r, 0.3), ring(r * 1.02, h - 0.35), ring(r - 0.25, h)]
                V = [p for q in R for p in q]
                green(V, [[k * 8 + i, k * 8 + (i + 1) % 8, k * 8 + 8 + (i + 1) % 8, k * 8 + 8 + i] for k in range(3)
                          for i in range(8)] + [list(range(8)), list(range(24, 32))])
        cube(0, 0, 4.15, 1.68, 2.9, 0.0)
        poly('lawka', 4, [(0.13, 7.0), (0.12, 7.6)], drop=no_ends)
        cube(0, 0, 7.45, 0.86, 1.45, 0.0)
    flowers(1.46, 2.46, 7, 0.92, 0.1)


# ======================================================================================================= objects
def flush(root_name, prefix_objs):
    root = bpy.data.objects.new(root_name, None)
    SC.collection.objects.link(root)
    tris, lo, hi, per = 0, Vector((1e9,) * 3), Vector((-1e9,) * 3), {}
    for m, (vv, ff) in GEO.items():
        me = bpy.data.meshes.new('ryn_%s__%s' % (m, COL[m][0]))
        me.from_pydata([tuple(v) for v in vv], [], ff)
        me.materials.append(MATS[m])
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
        b.to_mesh(me)
        b.free()
        ob = bpy.data.objects.new('ryn_%s_%s__%s' % (prefix_objs, m, COL[m][0]), me)
        SC.collection.objects.link(ob)
        ob.parent = root
        t = sum(len(p.vertices) - 2 for p in me.polygons)
        per[m] = t
        tris += t
        for v in me.vertices:
            for i in range(3):
                lo[i], hi[i] = min(lo[i], v.co[i]), max(hi[i], v.co[i])
    GEO.clear()
    print('MODEL %-22s tris %4d meshes %2d  min %s max %s' % (root_name, tris, len(per), [round(c, 3) for c in lo],
                                                            [round(c, 3) for c in hi]), per)
    return root


def export(root, name):
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for c in root.children:
        c.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, name), use_selection=True, export_format='GLB',
                              export_yup=True, export_apply=True)


MODELS = {}
for name, fn, n in (('pawilon', pavilion_2 if VAR == 2 else pavilion_1, 'city_fame_%02d' % VAR),
                    ('donica_a', lambda: (planter_2 if VAR == 2 else planter_1)('a'), 'city_planter_a_%02d' % VAR),
                    ('donica_b', lambda: (planter_2 if VAR == 2 else planter_1)('b'), 'city_planter_b_%02d' % VAR)):
    fn()
    MODELS[name] = flush(n, {'pawilon': 'pawilon'}.get(name, name.replace('_', '')))
    if '--no-glb' not in sys.argv:
        export(MODELS[name], 'v%d_%s.glb' % (VAR, name))

if SHOTS:
    exec(compile(open(os.path.join(HERE, 'scena.py')).read(), 'scena.py', 'exec'))
