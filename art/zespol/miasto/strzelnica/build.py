"""miasto.strzelnica v1: "Gniazdo Sokolnikow" (Falconers' Nest), the Hunter class landmark at the Meadows gate.

An ancient tree grown into a broken piece of the city wall; a spiral stair around the trunk climbs to a lookout deck
with a huge carved falcon head (gilded beak over the edge, green glowing eyes) and fanned carved wings; a hunters' hut
on the deck, a rope bridge to a wooden watchtower above the archery range; at the trunk a vendor counter under a hide
awning, straw targets with arrows, bow rack, hay bales, an antler gate as the entrance; green lanterns (#5FAF4A).

Units: 1 Blender unit = 1 stud, Z up, entrance towards -Y, plaza about 70 x 60 centred on the origin.
GLB is exported Y up (glTF), so Blender -Y is Roblox +Z... the exporter maps Blender (x, y, z) to glTF (x, z, -y).

    python3 build.py                 build + export v01.glb + print triangle counts
    python3 build.py --shot 1|2|3    build + render v01_<n>.png (Cycles CPU)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v01'
argv = sys.argv[1:]
SHOT = int(argv[argv.index('--shot') + 1]) if '--shot' in argv else 0
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 32

bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(1307)
noise.seed_set(11) if hasattr(noise, 'seed_set') else None

# ---------------------------------------------------------------------------------------------------- materials


def hexc(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)  # sRGB -> linear


MATDEFS = {
    # name: (hex, roughness, metallic, emission strength)
    'bark': ('#4A3426', 0.92, 0, 0),
    'bark_dark': ('#36261C', 0.95, 0, 0),
    'moss': ('#4E6B2A', 0.95, 0, 0),
    'moss_light': ('#62813A', 0.95, 0, 0),
    'stone': ('#8A8070', 0.9, 0, 0),
    'stone_dark': ('#6B6356', 0.92, 0, 0),
    'wood': ('#5A3F2C', 0.85, 0, 0),
    'wood_dark': ('#3F2C20', 0.88, 0, 0),
    'wood_light': ('#7A5A3E', 0.8, 0, 0),
    'carved': ('#9A7A55', 0.7, 0, 0),
    'carved_dark': ('#5E4530', 0.75, 0, 0),
    'gold': ('#C9A24A', 0.35, 0.7, 0),
    'leaf': ('#3D5E2A', 0.85, 0, 0),
    'leaf_light': ('#557A33', 0.85, 0, 0),
    'leaf_dark': ('#2C4520', 0.9, 0, 0),
    'rope': ('#8C7650', 0.9, 0, 0),
    'hay': ('#C9A55A', 0.95, 0, 0),
    'hay_dark': ('#9A7B3E', 0.95, 0, 0),
    'tgt_cream': ('#DDD1AE', 0.85, 0, 0),
    'tgt_black': ('#2E2622', 0.85, 0, 0),
    'tgt_red': ('#8E2F24', 0.8, 0, 0),
    'hide': ('#8A6844', 0.9, 0, 0),
    'hide_dark': ('#6A4E33', 0.9, 0, 0),
    'hide_pale': ('#B39A74', 0.9, 0, 0),
    'bone': ('#C9B994', 0.6, 0, 0),
    'iron': ('#2F2F34', 0.55, 0.6, 0),
    'cloth': ('#3E6E34', 0.85, 0, 0),
    'feather': ('#E6DFCF', 0.8, 0, 0),
    'roof': ('#4B3A2E', 0.9, 0, 0),
    'glow': ('#5FAF4A', 0.5, 0, 9.0),
    'eye': ('#7FDA5E', 0.3, 0, 14.0),
}
MATS = {}
MAT_ORDER = list(MATDEFS)


def make_mat(name, hx, rough, metal, emit):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    col = hexc(hx)
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*col, 1)
        p.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*col, 1)
    return m


for k, (hx, ro, me, em) in MATDEFS.items():
    MATS[k] = make_mat(k, hx, ro, me, em)
MI = {k: i for i, k in enumerate(MAT_ORDER)}

# ---------------------------------------------------------------------------------------------------- geometry


class Group:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()


GROUPS = {}


def grp(name):
    if name not in GROUPS:
        GROUPS[name] = Group(name)
    return GROUPS[name]


CUR = [None]
XF = [Matrix()]  # current pre-transform applied to all new geometry


def use(name):
    CUR[0] = grp(name)


def M(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(scale))


def assign(faces, mat, smooth=False):
    for f in faces:
        f.normal_update()
        name = mat(f) if callable(mat) else mat
        f.material_index = MI[name]
        f.smooth = smooth


def faces_of(verts):
    return list({f for v in verts for f in v.link_faces})


def add_mesh(verts, faces, mat, Mx=None, smooth=False):
    bm = CUR[0].bm
    Mx = XF[0] @ (Mx or Matrix())
    vs = [bm.verts.new(Mx @ Vector(v)) for v in verts]
    fs = []
    for f in faces:
        try:
            fs.append(bm.faces.new([vs[i] for i in f]))
        except ValueError:
            pass
    assign(fs, mat, smooth)
    return fs


def box(loc, size, mat, rot=(0, 0, 0)):
    bm = CUR[0].bm
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=XF[0] @ M(loc, rot, size))
    fs = faces_of(r['verts'])
    assign(fs, mat)
    return fs


def boxM(Mx, mat):
    bm = CUR[0].bm
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=XF[0] @ Mx)
    fs = faces_of(r['verts'])
    assign(fs, mat)
    return fs


def beam(a, b, w, h, mat, roll=0.0):
    """A box from point a to point b with cross-section w x h."""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat('X', 'Z')
    Mx = Matrix.LocRotScale((a + b) / 2, q, Vector((d.length, w, h)))
    if roll:
        Mx = Mx @ Matrix.Rotation(roll, 4, 'X')
    return boxM(Mx, mat)


def cyl(loc, r1, r2, h, n, mat, rot=(0, 0, 0), smooth=False, caps=True):
    """Cone/cylinder along local +Z from loc, base radius r1, top r2."""
    verts, faces = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        verts.append((r1 * math.cos(a), r1 * math.sin(a), 0))
    for k in range(n):
        a = 2 * math.pi * k / n
        verts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    for k in range(n):
        faces.append((k, (k + 1) % n, n + (k + 1) % n, n + k))
    if caps:
        faces.append(tuple(reversed(range(n))))
        if r2 > 0.001:
            faces.append(tuple(range(n, 2 * n)))
    return add_mesh(verts, faces, mat, M(loc, rot), smooth)


def cyl_between(a, b, r1, r2, n, mat, smooth=False):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat('Z', 'Y')
    Mx = Matrix.LocRotScale(a, q, Vector((1, 1, 1)))
    verts, faces = [], []
    for ring, (r, z) in enumerate(((r1, 0), (r2, d.length))):
        for k in range(n):
            ang = 2 * math.pi * k / n
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
    for k in range(n):
        faces.append((k, (k + 1) % n, n + (k + 1) % n, n + k))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(n, 2 * n)))
    return add_mesh(verts, faces, mat, Mx, smooth)


def tube(pts, radii, n, mat, caps=True, smooth=True, bump=0.0, bump_f=0.35, Mx=None):
    pts = [Vector(p) for p in pts]
    if not hasattr(radii, '__len__'):
        radii = [radii] * len(pts)
    T = []
    for i in range(len(pts)):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        T.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = T[0].cross(up).normalized()
    verts = []
    for i, p in enumerate(pts):
        if i > 0:
            N = T[i - 1].rotation_difference(T[i]) @ N
            N = (N - T[i] * N.dot(T[i])).normalized()
        B = T[i].cross(N)
        for k in range(n):
            ang = 2 * math.pi * k / n
            d = N * math.cos(ang) + B * math.sin(ang)
            r = radii[i]
            if bump:
                r *= 1 + bump * noise.noise(p * bump_f + d * 0.8)
            verts.append(p + d * r)
    faces = []
    for i in range(len(pts) - 1):
        for k in range(n):
            faces.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if caps:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range((len(pts) - 1) * n, len(pts) * n)))
    return add_mesh(verts, faces, mat, Mx, smooth)


def prism(poly, z0, z1, mat, Mx=None, top_mat=None):
    """2D polygon (CCW in local XY) extruded from z0 to z1."""
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for k in range(n):
        faces.append((k, (k + 1) % n, n + (k + 1) % n, n + k))
    fs = add_mesh(verts, faces, mat, Mx)
    if top_mat:
        for f in fs:
            if len(f.verts) == n and f.normal.z > 0.5:
                f.material_index = MI[top_mat]
    return fs


def blob(center, size, sub, mat, amp=0.25, freq=0.6, smooth=True, seed=0.0):
    bm = CUR[0].bm
    r = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=Matrix())
    c = Vector(center)
    off = Vector((seed * 7.1, seed * 3.3, seed * 5.7))
    for v in r['verts']:
        d = v.co.copy()
        k = 1 + amp * noise.noise(d * freq * 2.0 + off)
        v.co = XF[0] @ (c + Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * k)
    fs = faces_of(r['verts'])
    assign(fs, mat, smooth)
    return fs


def blobM(Mx, sub, mat, amp=0.0, smooth=True):
    bm = CUR[0].bm
    r = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=Matrix())
    for v in r['verts']:
        d = v.co.copy()
        if amp:
            d *= 1 + amp * noise.noise(d * 1.3)
        v.co = XF[0] @ Mx @ d
    fs = faces_of(r['verts'])
    assign(fs, mat, smooth)
    return fs


def moss_up(base, thr=0.55, alt='moss'):
    return lambda f: alt if f.normal.z > thr else base


def J(a):
    return R.uniform(-a, a)

# ---------------------------------------------------------------------------------------------------- tree


TX, TY = 9.0, 13.0


def trunk_axis(z):
    return Vector((TX + 0.9 * math.sin(z * 0.085) - 0.4, TY + 0.7 * math.sin(z * 0.07 + 1.2) - 0.6, z))


def trunk_r(z):
    flare = 2.4 * math.exp(-z / 2.2)
    if z < 30:
        r = 4.1 - 1.0 * (z / 30)
    else:
        r = 3.1 - 0.12 * (z - 30)
    return r + flare


use('tree')
# trunk
zs = [-1.0, 0.0, 0.8, 1.8, 3.0, 4.5, 6.5, 9, 12, 15, 18, 21, 24, 27, 30, 32.5, 35, 37.5, 40]
tube([trunk_axis(z) for z in zs], [trunk_r(z) for z in zs], 16, moss_up('bark', 0.5), caps=True, bump=0.22,
     bump_f=0.45)

# big roots: ground roots spreading to the front and sides
ground_roots = [(-150, 13), (-110, 11), (-75, 14), (-35, 10), (200, 9), (165, 12), (120, 8)]
for ang, ln in ground_roots:
    a = math.radians(ang + J(8))
    d = Vector((math.cos(a), math.sin(a), 0))
    base = trunk_axis(2.5)
    pts, rr = [], []
    for i in range(9):
        t = i / 8
        r0 = trunk_r(2.5) * 0.7
        p = base + d * (r0 * 0.6 + t * ln) + Vector((0, 0, 3.2 * (1 - t) ** 1.6 - 0.6 + 0.9 * math.sin(t * 6.0) * (1 - t)))
        p += d.cross(Vector((0, 0, 1))) * math.sin(t * 4 + ang) * 1.2
        pts.append(p)
        rr.append(1.9 * (1 - t) ** 1.2 + 0.18)
    tube(pts, rr, 7, moss_up('bark', 0.72), bump=0.15)

# roots that climb over the wall top and pour down its front face
for side in (-1, 1):
    for j, (dz, off) in enumerate(((10.0, 0.0), (8.0, -1.6))):
        base = trunk_axis(dz) + Vector((side * trunk_r(dz) * 0.6, 1.0 + off * 0.3, 0))
        wx = TX + side * (6.5 + 3.0 * j)
        pts = [base,
               base + Vector((side * 2.0, 0.5, 2.0)),
               Vector((TX + side * 5.2, 16.0 + off * 0.4, 12.9)),
               Vector((wx, 15.8 + off * 0.6, 12.8)),
               Vector((wx + side * 2.2, 14.6 + off, 12.6)),
               Vector((wx + side * 3.0, 12.9, 10.5)),
               Vector((wx + side * 3.3, 12.75, 6.0)),
               Vector((wx + side * 3.8, 12.5, 2.0)),
               Vector((wx + side * 4.4, 11.6, -0.4))]
        tube(pts, [1.5, 1.4, 1.2, 1.05, 0.9, 0.75, 0.6, 0.45, 0.25], 7, moss_up('bark_dark', 0.6), bump=0.12)

# branches carrying the crown
branches = [  # (angle deg, start z, length, end height gain)
    (-45, 35.5, 13, 6), (15, 34.5, 13, 5), (70, 35.0, 12, 7), (130, 36.0, 12, 5), (195, 35.0, 13, 6),
    (-150, 37.0, 10, 5),
]
CANOPY = []
for ang, z0, ln, gain in branches:
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a), 0))
    base = trunk_axis(z0)
    pts, rr = [], []
    for i in range(7):
        t = i / 6
        pts.append(base + d * (t * ln) + Vector((0, 0, gain * math.sin(t * math.pi * 0.6) + J(0.3))))
        rr.append(1.7 * (1 - t) + 0.35)
    tube(pts, rr, 7, moss_up('bark', 0.55))
    CANOPY.append(pts[-1])
    # one twig fork
    mid = pts[3]
    a2 = a + math.radians(R.choice((-45, 45)))
    d2 = Vector((math.cos(a2), math.sin(a2), 0.5)).normalized()
    tube([mid, mid + d2 * 3, mid + d2 * 6], [0.7, 0.45, 0.2], 5, 'bark')
    CANOPY.append(mid + d2 * 6)

# foliage: a few big lumpy clumps (each 2 overlapping blobs)
use('leaves')
leaf_cols = ['leaf', 'leaf_light', 'leaf_dark']
top = trunk_axis(40)
clumps = [(top + Vector((0, 0, 0.5)), 9.5, 5.6)]
for i, p in enumerate(CANOPY):
    if i % 2 == 0:
        clumps.append((p + Vector((0, 0, 1.5)), 7.0 + J(1.0), 4.4))
    else:
        clumps.append((p + Vector((0, 0, 1.0)), 5.0, 3.4))
for i, (c, rad, rz) in enumerate(clumps):
    col = leaf_cols[i % 3]
    blob(c, (rad, rad * 0.95, rz), 3 if rad > 6 else 2, col, amp=0.3, freq=0.5, seed=i)
    if rad > 6:
        blob(c + Vector((J(3), J(3), rz * 0.45)), (rad * 0.65, rad * 0.6, rz * 0.7), 2,
             leaf_cols[(i + 1) % 3], amp=0.3, freq=0.7, seed=i + 20)

# hanging vines / moss strands under the crown
use('tree')
for i in range(10):
    a = R.uniform(0, 2 * math.pi)
    rr = R.uniform(5, 12)
    p = trunk_axis(35) + Vector((math.cos(a) * rr, math.sin(a) * rr, R.uniform(-0.5, 1.5)))
    if math.sin(a) < -0.5 and rr < 10:  # keep the falcon front clear
        continue
    ln = R.uniform(3, 7)
    tube([p, p + Vector((J(0.4), J(0.4), -ln * 0.5)), p + Vector((J(0.6), J(0.6), -ln))], [0.28, 0.18, 0.05], 4,
         'moss_light', caps=False)

# ---------------------------------------------------------------------------------------------------- wall


use('wall')
WY = 15.5  # wall centre line, 4 thick, 12.5 high, crenellated


def wall_seg(x0, x1, h, broken_left=False, broken_right=False):
    box(((x0 + x1) / 2, WY, h / 2), (x1 - x0, 4.0, h), moss_up('stone', 0.6))
    # plinth
    box(((x0 + x1) / 2, WY - 0.3, 0.6), (x1 - x0 + 0.2, 4.8, 1.6), 'stone_dark')
    # merlons
    x = x0 + 0.8
    while x + 1.8 < x1:
        hh = 2.0 + J(0.2)
        box((x + 0.9, WY - 1.3, h + hh / 2), (1.8, 1.4, hh), moss_up('stone', 0.6))
        x += 3.2
    # walkway parapet back lip
    box(((x0 + x1) / 2, WY + 1.6, h + 0.4), (x1 - x0, 0.8, 0.8), moss_up('stone', 0.6))
    # string courses (darker stone bands) on the front face
    for zc in (4.2, 8.6):
        box(((x0 + x1) / 2, WY - 2.08, zc + J(0.1)), (x1 - x0, 0.35, 0.55), 'stone_dark')
    # stones jutting from the face (block rows)
    for k in range(int((x1 - x0) / 2.2)):
        bx = x0 + 1.2 + k * 2.2 + J(0.6)
        bz = R.uniform(1.8, h - 1.5)
        box((bx, WY - 2.05, bz), (R.uniform(1.6, 2.6), 0.3, R.uniform(0.9, 1.3)),
            R.choice(('stone_dark', 'stone', 'moss')))


wall_seg(-12.0, 4.5, 12.5)
wall_seg(13.0, 35.0, 12.5)
# broken left end: tumbled stepped blocks
for i, (x, z, s) in enumerate(((-13.4, 1.2, 2.6), (-13.1, 3.6, 2.3), (-12.8, 5.7, 1.9), (-12.6, 7.4, 1.5),
                                 (-15.6, 0.6, 1.5), (-16.8, 0.4, 1.1))):
    box((x, WY + J(0.5), z), (s, s * 1.4, s * 0.95), moss_up('stone_dark', 0.6), rot=(J(4), J(4), J(12)))
# fallen stones by the roots
for i in range(5):
    box((R.uniform(-10, 30), WY - R.uniform(3, 6), 0.4), (R.uniform(0.8, 1.6),) * 2 + (0.8,), 'stone_dark',
        rot=(J(10), J(10), R.uniform(0, 90)))

# ---------------------------------------------------------------------------------------------------- spiral stair


use('stair')
A0 = math.radians(-150)
N_STEPS = 46
Z_TOP = 28.4
DA = math.radians(14.2)
rail_pts = []
for i in range(N_STEPS):
    z = 0.5 + i * (Z_TOP - 0.5) / (N_STEPS - 1)
    a = A0 + i * DA
    c = trunk_axis(z)
    ri = trunk_r(z) - 0.4
    ro = ri + 3.2
    rm = (ri + ro) / 2
    w = rm * DA + 0.35
    d = Vector((math.cos(a), math.sin(a), 0))
    p = c + d * rm
    box((p.x, p.y, z), (ro - ri, w, 0.35), 'wood' if i % 3 else 'wood_light', rot=(J(1.5), J(1.5), math.degrees(a)))
    if i % 3 == 0:
        # strut from the step's outer edge into the trunk below
        po = c + d * (ro - 0.3)
        pin = trunk_axis(z - 2.8) + d * (trunk_r(z - 2.8) - 0.5)
        beam(po + Vector((0, 0, -0.2)), pin, 0.35, 0.35, 'wood_dark')
        # rail post
        pp = c + d * (ro - 0.25)
        box((pp.x, pp.y, z + 1.6), (0.3, 0.3, 3.0), 'wood_dark', rot=(0, 0, math.degrees(a)))
        rail_pts.append(Vector((pp.x, pp.y, z + 3.0)))
    if i == 20 or i == 38:
        STAIR_LANTERN = (c + d * (ro - 0.25), z + 3.1)
tube(rail_pts, 0.13, 5, 'rope', caps=True, smooth=True)

# ---------------------------------------------------------------------------------------------------- deck


use('deck')
PC = Vector((TX - 0.6, TY - 2.6, 0))
PZ = 28.4
PR = 12.0
NS = 16
HOLE = set()
for s in range(NS):  # inner sectors cut out where the stair arrives
    mid = 2 * math.pi * (s + 0.5) / NS
    for i in range(N_STEPS - 9, N_STEPS):
        a = (A0 + i * DA) % (2 * math.pi)
        dd = abs((mid - a + math.pi) % (2 * math.pi) - math.pi)
        if dd < math.pi / NS + 0.08:
            HOLE.add(s)
tc = trunk_axis(PZ)
for s in range(NS):
    a0, a1 = 2 * math.pi * s / NS, 2 * math.pi * (s + 1) / NS
    ri = trunk_r(PZ) - 0.3
    rmid = ri + 3.8
    zt = PZ + 0.35 + J(0.05)
    def P(c, r, a):
        return (c.x + r * math.cos(a), c.y + r * math.sin(a))
    outer = [P(tc, rmid, a0), P(PC, PR, a0), P(PC, PR, a1), P(tc, rmid, a1)]
    prism(outer, zt - 0.7, zt, 'wood_light' if s % 2 else 'wood')
    if s not in HOLE:
        inner = [P(tc, ri, a0), P(tc, rmid, a0), P(tc, rmid, a1), P(tc, ri, a1)]
        prism(inner, zt - 0.7, zt, 'wood' if s % 2 else 'wood_light')
    # radial joist under the deck + strut to the trunk
    a = a0
    po = Vector((*P(PC, PR - 0.4, a), PZ - 0.7))
    pi_ = Vector((*P(tc, ri + 0.3, a), PZ - 0.7))
    beam(pi_, po, 0.5, 0.6, 'wood_dark')
    if s % 2 == 0:
        ptr = trunk_axis(PZ - 7) + Vector((math.cos(a), math.sin(a), 0)) * (trunk_r(PZ - 7) - 0.4)
        beam(ptr, po + (pi_ - po) * 0.25, 0.55, 0.55, 'wood_dark')
# rim beam
for s in range(NS):
    a0, a1 = 2 * math.pi * s / NS, 2 * math.pi * (s + 1) / NS
    p0 = Vector((PC.x + PR * math.cos(a0), PC.y + PR * math.sin(a0), PZ - 0.45))
    p1 = Vector((PC.x + PR * math.cos(a1), PC.y + PR * math.sin(a1), PZ - 0.45))
    beam(p0, p1, 0.6, 0.9, 'wood_dark')

# railing (front three sectors are the carved wings)
FRONT = math.radians(-90 - 18)  # falcon looks to -Y, turned a bit to the west (market)
for s in range(NS):
    a0, a1 = 2 * math.pi * s / NS, 2 * math.pi * (s + 1) / NS
    mid = (a0 + a1) / 2
    if abs((mid - FRONT + math.pi) % (2 * math.pi) - math.pi) < math.radians(40):
        continue
    if abs((mid - math.radians(180) + math.pi) % (2 * math.pi) - math.pi) < math.radians(12):
        continue  # bridge exit to the west
    p0 = Vector((PC.x + (PR - 0.4) * math.cos(a0), PC.y + (PR - 0.4) * math.sin(a0), PZ + 0.35))
    p1 = Vector((PC.x + (PR - 0.4) * math.cos(a1), PC.y + (PR - 0.4) * math.sin(a1), PZ + 0.35))
    box((p0.x, p0.y, p0.z + 1.7), (0.45, 0.45, 3.4), 'wood_dark', rot=(0, 0, math.degrees(a0)))
    beam(p0 + Vector((0, 0, 3.3)), p1 + Vector((0, 0, 3.3)), 0.35, 0.3, 'wood')
    beam(p0 + Vector((0, 0, 1.6)), p1 + Vector((0, 0, 1.6)), 0.25, 0.25, 'wood_dark')

# ---------------------------------------------------------------------------------------------------- falcon head


use('falcon')
fa = math.degrees(FRONT) + 90  # local -Y -> world FRONT
FB = Vector((PC.x + (PR - 1.6) * math.cos(FRONT), PC.y + (PR - 1.6) * math.sin(FRONT), PZ + 0.3))
FM = M(FB, (0, 0, fa), (1.55, 1.55, 1.55))

def local(fn, Mx):
    XF[0] = Mx
    fn()
    XF[0] = Matrix()


def falcon_parts():
    cyl((0, 0, 0), 2.0, 1.6, 3.6, 10, 'carved_dark', smooth=True)
    # skull
    blobM(M((0, 0, 5.4), (8, 0, 0), (2.5, 3.1, 2.5)), 2, 'carved', amp=0.06)
    # crown feathers sweeping back
    for i, (x, z, ln) in enumerate(((0, 7.2, 4.0), (-1.0, 6.8, 3.4), (1.0, 6.8, 3.4))):
        prism([(-0.5, 0), (0.5, 0), (0.15, ln), (-0.15, ln)], -0.2, 0.2, 'carved_dark',
              M((x, 1.2, z), (90 + 25, 0, x * 8), (1, 1, 1)))
    # brow ridges (fierce look)
    for sx in (-1, 1):
        blobM(M((sx * 1.35, -1.9, 6.35), (0, sx * 18, sx * -12), (1.25, 1.3, 0.45)), 1, 'carved_dark')
        # eye
        blobM(M((sx * 1.65, -1.75, 5.7), (0, 0, 0), (0.55, 0.55, 0.55)), 2, 'eye')
        # dark "moustache" stripe of a falcon
        blobM(M((sx * 1.9, -1.2, 4.3), (12, sx * 10, 0), (0.6, 0.9, 1.5)), 1, 'carved_dark')
    # upper beak: hooked, gilded
    tube([(0, -2.2, 5.6), (0, -3.6, 5.6), (0, -4.9, 5.15), (0, -5.7, 4.3), (0, -5.8, 3.4), (0, -5.4, 2.9)],
         [1.35, 1.15, 0.9, 0.6, 0.32, 0.06], 8, 'gold')
    # lower beak
    tube([(0, -2.1, 4.4), (0, -3.6, 4.2), (0, -4.6, 4.0)], [0.95, 0.6, 0.1], 7, 'gold')
    # cere (base of the beak)
    blobM(M((0, -2.4, 5.5), (0, 0, 0), (1.45, 0.6, 1.0)), 1, 'carved_dark')
    # neck ruff feathers
    for k in range(10):
        a = 2 * math.pi * k / 10
        rot_z = math.degrees(a) + 90
        prism([(-0.65, 0), (0.65, 0), (0.0, 2.6)], -0.15, 0.15, 'carved' if k % 2 else 'carved_dark',
              M((math.cos(a) * 1.9, math.sin(a) * 1.9, 4.0), (-120, 0, rot_z), (1, 1, 1)))
    # wings: fanned carved feather planks along the front rail
    for sx in (-1, 1):
        for k in range(7):
            ln = 4.6 + k * 0.6
            ang = 60 + k * 8.5
            prism([(-0.55, 0), (0.55, 0), (0.45, ln * 0.85), (0.0, ln), (-0.45, ln * 0.85)], -0.18, 0.18,
                  'carved' if k % 2 == 0 else 'wood_light',
                  M((sx * 1.6, 0.9 + k * 0.12, 2.6), (90 - 8, 0, 0), (1, 1, 1)) @ M(rot=(0, sx * ang, 0)))
            if k % 2 == 0:  # gilded tips
                prism([(-0.3, 0), (0.3, 0), (0.0, 0.9)], -0.2, 0.2, 'gold',
                      M((sx * 1.6, 0.9 + k * 0.12, 2.6), (90 - 8, 0, 0), (1, 1, 1))
                      @ M(rot=(0, sx * ang, 0)) @ M((0, ln * 0.82, 0)))


local(falcon_parts, FM)

# green banners hanging under the wings
use('deck')
for sx in (-1, 1):
    a = FRONT + sx * math.radians(52)
    p = Vector((PC.x + (PR + 0.1) * math.cos(a), PC.y + (PR + 0.1) * math.sin(a), PZ))
    rz = math.degrees(a) + 90
    prism([(-1.4, 0), (1.4, 0), (1.4, -6.5), (0, -5.2), (-1.4, -6.5)], -0.06, 0.06, 'cloth',
          M(p, (90, 0, rz)) @ M((0, 0, 0)))
    box((p.x, p.y, p.z + 0.1), (3.2, 0.25, 0.25), 'wood_dark', rot=(0, 0, rz))
    # gold falcon-feather sigil on the banner
    prism([(-0.4, 0), (0.4, 0), (0.0, 2.2)], -0.1, 0.1, 'gold', M(p, (90, 0, rz)) @ M((0, -4.3, -0.03), (0, 0, 0)))

# ---------------------------------------------------------------------------------------------------- hunters' hut on the deck


use('hut')
HC = Vector((PC.x + 6.0, PC.y + 6.2, PZ + 0.35))
HR = 30  # rotation
HM = M(HC, (0, 0, HR))
hw, hd, hh = 6.5, 7.0, 4.8
XF[0] = HM
# log walls: stacked horizontal logs
for row in range(5):
    z = 0.5 + row * 0.95
    for (a, b) in (((-hw / 2, -hd / 2), (hw / 2, -hd / 2)), ((hw / 2, -hd / 2), (hw / 2, hd / 2)),
                   ((hw / 2, hd / 2), (-hw / 2, hd / 2)), ((-hw / 2, hd / 2), (-hw / 2, -hd / 2))):
        if row < 3 and a[1] == -hd / 2 and b[1] == -hd / 2:  # door gap in the front wall
            tube([(a[0] - 0.4, a[1], z), (-0.9, a[1], z)], 0.5, 6, 'wood' if row % 2 else 'wood_dark', smooth=False)
            tube([(0.9, a[1], z), (b[0] + 0.4, b[1], z)], 0.5, 6, 'wood' if row % 2 else 'wood_dark', smooth=False)
            continue
        ax = Vector((*a, z)); bx = Vector((*b, z))
        dd = (bx - ax).normalized()
        tube([ax - dd * 0.45, bx + dd * 0.45], 0.5, 6, 'wood' if (row + (a[0] > 0)) % 2 else 'wood_dark', smooth=False)
# filler box inside the logs (no gaps visible)
box((0, 0, hh / 2), (hw - 0.6, hd - 0.6, hh), 'wood_dark')
# door frame + door
box((0, -hd / 2 - 0.1, 1.6), (1.8, 0.3, 3.2), 'wood_light')
box((0, -hd / 2 - 0.25, 3.35), (2.6, 0.4, 0.4), 'wood_dark')
# gables (triangles) front/back
rh = 4.3
for y in (-hd / 2 + 0.1, hd / 2 - 0.1):
    prism([(-hw / 2, 0), (hw / 2, 0), (0, rh)], -0.25, 0.25, 'wood_dark', M((0, y, hh), (90, 0, 0)))
# round glowing window in the front gable + antlers on the apex
cyl((0, -hd / 2 - 0.15, hh + 1.5), 0.85, 0.85, 0.3, 10, 'glow', rot=(90, 0, 0))
cyl((0, -hd / 2 - 0.05, hh + 1.5), 1.1, 1.1, 0.2, 10, 'wood_light', rot=(90, 0, 0))
# roof: two steep slabs with overhang, moss on top
L = math.hypot(hw / 2, rh) + 1.0
ang = math.degrees(math.atan2(rh, hw / 2))
for sx in (-1, 1):
    cx = sx * (hw / 4 + 0.15)
    box((cx, 0, hh + rh / 2 + 0.35), (L, hd + 2.0, 0.45), moss_up('roof', 0.85, 'moss'), rot=(0, -sx * ang, 0))
    # shingle step rows for texture
    for k in range(3):
        t = 0.2 + k * 0.28
        px = sx * (hw / 2 + 0.6) * (1 - t)
        pz = hh + rh * t + 0.62
        box((px, 0, pz), (0.5, hd + 2.1, 0.22), 'wood_dark', rot=(0, -sx * ang, 0))
box((0, 0, hh + rh + 0.55), (0.6, hd + 2.3, 0.6), 'wood_dark')
XF[0] = Matrix()


def antler(base, side, s, Mx=None, mat='bone'):
    """A stag antler: main beam sweeping out/back/up with 4 tines. side = +-1 (x direction)."""
    b = Vector(base)
    beam_pts = [b]
    for i in range(1, 6):
        t = i / 5
        beam_pts.append(b + Vector((side * s * (0.9 * t + 0.25 * math.sin(t * 3)), s * 0.25 * math.sin(t * 2.5),
                                    s * (1.5 * t - 0.25 * t * t))))
    tube(beam_pts, [s * 0.11 * (1 - 0.6 * i / 5) for i in range(6)], 5, mat, Mx=Mx)
    for i, (k, ln, out) in enumerate(((1, 0.55, -0.1), (2, 0.6, 0.15), (4, 0.5, 0.25), (5, 0.45, -0.2))):
        p = beam_pts[k]
        tip = p + Vector((side * s * out, -s * 0.45 * ln, s * ln))
        midp = (p + tip) / 2 + Vector((0, -s * 0.05, s * 0.05))
        tube([p, midp, tip], [s * 0.07, s * 0.05, s * 0.01], 3, mat, Mx=Mx)


for sx in (-1, 1):
    antler((sx * 0.3, -hd / 2 - 0.3, hh + rh + 0.3), sx, 1.6, Mx=HM)

# ---------------------------------------------------------------------------------------------------- rope bridge + watchtower


use('tower')
WT = Vector((-22.0, 9.5, 0))
WZ = 22.0
leg = 3.4
for sx in (-1, 1):
    for sy in (-1, 1):
        tube([WT + Vector((sx * leg * 1.25, sy * leg * 1.25, -0.5)), WT + Vector((sx * leg * 0.82, sy * leg * 0.82, WZ + 4.6))],
             [0.6, 0.45], 7, 'wood_dark', smooth=False)
# cross braces on two faces each level
for z0, z1 in ((2.0, 9.5), (10.5, 18.0)):
    for sx, sy, ax in ((0, -1, 'x'), (0, 1, 'x'), (-1, 0, 'y'), (1, 0, 'y')):
        def lp(z, s):
            k = leg * (1.25 - 0.43 * (z / (WZ + 4.6)))
            if ax == 'x':
                return WT + Vector((s * k, sy * k, z))
            return WT + Vector((sx * k, s * k, z))
        beam(lp(z0, -1), lp(z1, 1), 0.3, 0.3, 'wood')
        beam(lp(z0, 1), lp(z1, -1), 0.3, 0.3, 'wood')
# deck
box((WT.x, WT.y, WZ), (7.6, 7.6, 0.6), moss_up('wood', 0.8, 'wood_light'))
for k in range(4):
    a = math.radians(45 + 90 * k)
    box((WT.x + math.cos(a) * 3.0, WT.y + math.sin(a) * 3.0, WZ + 1.6), (0.35, 0.35, 2.6), 'wood_dark')
for sx, sy, w, d in ((0, -1, 7.4, 0.3), (0, 1, 7.4, 0.3), (-1, 0, 0.3, 7.4), (1, 0, 0.3, 7.4)):
    if sx == 1:
        for zz in (WZ + 1.6, WZ + 2.9):  # opening towards the bridge (east side): split rail
            box((WT.x + 3.6, WT.y - 2.6, zz), (0.3, 2.2, 0.3), 'wood')
            box((WT.x + 3.6, WT.y + 2.6, zz), (0.3, 2.2, 0.3), 'wood')
        continue
    for zz in (WZ + 1.6, WZ + 2.9):
        box((WT.x + sx * 3.6, WT.y + sy * 3.6, zz), (w, d, 0.3), 'wood')
# pointed roof on the legs
cyl((WT.x, WT.y, WZ + 4.6), 5.6, 0.0, 4.6, 4, moss_up('roof', 0.9), rot=(0, 0, 45))
cyl((WT.x, WT.y, WZ + 9.0), 0.12, 0.12, 2.6, 5, 'wood_dark')
prism([(0, 0), (3.0, -0.6), (0, -1.2)], -0.05, 0.05, 'cloth', M((WT.x, WT.y, WZ + 11.5), (90, 0, 0)))
# ladder on the south face
lx0, ly0 = WT.x, WT.y - leg * 1.15
for sx in (-0.8, 0.8):
    beam((lx0 + sx, ly0 - 0.6, 0), (lx0 + sx, WT.y - 3.9, WZ), 0.22, 0.22, 'wood')
for k in range(15):
    t = (k + 0.5) / 15
    yy = (ly0 - 0.6) + ((WT.y - 3.9) - (ly0 - 0.6)) * t
    box((lx0, yy, WZ * t), (1.8, 0.18, 0.18), 'wood_light')

use('bridge')
A = Vector((PC.x - PR + 0.3, PC.y + 0.0, PZ + 0.35))
B = Vector((WT.x + 3.8, WT.y, WZ + 0.3))
NP = 22
dvec = (B - A)
side = Vector((-dvec.y, dvec.x, 0)).normalized()
plank_pts = []
for k in range(NP + 1):
    t = k / NP
    p = A + dvec * t + Vector((0, 0, -2.4 * 4 * t * (1 - t)))
    plank_pts.append(p)
for k in range(NP):
    p = (plank_pts[k] + plank_pts[k + 1]) / 2
    a = math.degrees(math.atan2(dvec.y, dvec.x))
    box((p.x, p.y, p.z), (0.75, 3.0 + J(0.2), 0.18), 'wood_light' if k % 3 else 'wood', rot=(J(3), J(2), a + J(4)))
for sgn in (-1, 1):
    hand = [plank_pts[k] + side * 1.55 * sgn + Vector((0, 0, 2.8 + 1.1 * 4 * (k / NP) * (1 - k / NP))) for k in range(NP + 1)]
    low = [plank_pts[k] + side * 1.45 * sgn + Vector((0, 0, -0.1)) for k in range(NP + 1)]
    tube(hand[::2], 0.12, 5, 'rope')
    tube(low[::2], 0.1, 4, 'rope')
    for k in range(0, NP + 1, 4):
        beam(low[k], hand[k], 0.08, 0.08, 'rope')

# ---------------------------------------------------------------------------------------------------- archery range


use('range')


def hay_bale(loc, rot_z=0.0, s=1.0):
    bm = CUR[0].bm
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=M(loc, (J(2), J(2), rot_z), (3.0 * s, 1.6 * s, 1.4 * s)))
    vs = r['verts']
    edges = list({e for v in vs for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=vs + edges, offset=0.22 * s, segments=1, affect='EDGES')
    fs = faces_of([v for v in bm.verts if (v.co - Vector(loc)).length < 2.2 * s])
    assign([f for f in fs if f.material_index == 0], lambda f: 'hay' if f.normal.z > -0.3 else 'hay_dark')
    for dx in (0.0,):
        boxM(M(loc, (0, 0, rot_z)) @ M((dx * s, 0, 0), (0, 0, 0), (0.12, 1.65 * s, 1.45 * s)), 'rope')


def arrow(tip, direction, ln=2.8, fletch='feather'):
    d = Vector(direction).normalized()
    tip = Vector(tip)
    tail = tip - d * ln
    cyl_between(tip, tail, 0.07, 0.07, 3, 'wood_light')
    q = d.to_track_quat('Z', 'Y')
    for k in range(2):
        Mx = Matrix.LocRotScale(tail + d * 0.45, q, Vector((1, 1, 1))) @ Matrix.Rotation(math.pi / 2 * k, 4, 'Z')
        prism([(-0.02, -0.5), (0.28, -0.6), (0.28, 0.1), (0.0, 0.25)], -0.02, 0.02, fletch,
              Mx @ Matrix.Rotation(math.pi / 2, 4, 'Y'))


# backstop: two rows of hay bales
for row in range(2):
    for k in range(8):
        x = -33.5 + k * 3.25 + (1.6 if row else 0) + J(0.2)
        if row == 1 and k == 7:
            continue
        hay_bale((x, 6.2 + J(0.2), 0.7 + row * 1.45), J(5))
for k in range(3):
    hay_bale((-31.0 + k * 6.8, 6.6, 3.6), J(8), 0.95)

TARGETS = [(-31.0, 0.0), (-24.5, 0.0), (-18.0, 0.0), (-11.5, 0.0)]
for i, (x, tilt) in enumerate(TARGETS):
    c = Vector((x, 3.5, 3.6))
    rot = (90 + 10, 0, J(6))
    Tm = M(c, rot)
    # straw boss
    XF[0] = Tm
    tube([(0, 0, -0.5), (0, 0, 0.45)], [2.5, 2.5], 16, 'hay', caps=True, smooth=False)
    for k, (rr, mat) in enumerate(((2.25, 'tgt_cream'), (1.7, 'tgt_black'), (1.15, 'tgt_red'), (0.55, 'gold'))):
        add_mesh([(rr * math.cos(2 * math.pi * q / 16), rr * math.sin(2 * math.pi * q / 16), 0.47 + k * 0.03)
                  for q in range(16)], [tuple(range(16))], mat)
    XF[0] = Matrix()
    # easel legs
    for lx, ly in ((-1.8, 0.4), (1.8, 0.4), (0.0, -2.2)):
        tube([c + Vector((lx * 0.4, 0.6, 1.2)), c + Vector((lx, 1.0 + (2.0 if ly < 0 else 0), -3.7))], [0.18, 0.2], 5,
             'wood_dark', smooth=False)
    # arrows stuck in it
    front = (Tm.to_3x3() @ Vector((0, 0, 1))).normalized()
    for j in range(3 if i != 2 else 4):
        off = Vector((R.uniform(-1.3, 1.3), 0, R.uniform(-1.2, 1.2)))
        if j == 0:
            off = Vector((R.uniform(-0.3, 0.3), 0, R.uniform(-0.3, 0.3)))
        tip = c + off + front * 0.3
        dirv = -front + Vector((J(0.15), 0, J(0.1)))
        arrow(tip, dirv, fletch='cloth' if (i + j) % 2 else 'feather')
# stray arrows in the bales and the ground
for k in range(6):
    tip = Vector((R.uniform(-33, -9), 5.2, R.uniform(0.6, 2.6)))
    arrow(tip, (J(0.2), 1, J(0.1)))
for k in range(3):
    tip = Vector((R.uniform(-30, -12), R.uniform(-4, 1), 0.0))
    arrow(tip, (J(0.4), 0.6, -1))

# shooting line: log on stumps, quiver barrels
SL = -14.0
tube([(-33, SL, 1.2), (-21, SL + 0.3, 1.25), (-9, SL, 1.2)], 0.45, 7, 'wood', smooth=False)
for x in (-32, -21, -10):
    cyl((x, SL, 0), 0.8, 0.7, 1.0, 8, moss_up('wood_dark', 0.5, 'wood_light'))
for x in (-28.5, -15.5):
    cyl((x, SL - 1.8, 0), 0.75, 0.85, 1.6, 10, 'wood_dark')
    for k in range(7):
        a = k * 0.9
        tip = Vector((x + math.cos(a) * 0.4, SL - 1.8 + math.sin(a) * 0.4, 0.4))
        cyl_between(tip, tip + Vector((J(0.25), J(0.25), 2.7)), 0.06, 0.06, 3, 'wood_light')
        prism([(-0.15, 0), (0.15, 0), (0.15, 0.6), (-0.15, 0.6)], -0.02, 0.02, 'feather' if k % 2 else 'cloth',
              M(tip + Vector((0, 0, 2.2)), (90, 0, k * 40)))

# bow rack (A-frame) near the shooting line
BR = Vector((-6.5, -11.0, 0))
for sx in (-2.2, 2.2):
    beam(BR + Vector((sx, -0.9, 0)), BR + Vector((sx, 0, 3.4)), 0.3, 0.3, 'wood_dark')
    beam(BR + Vector((sx, 0.9, 0)), BR + Vector((sx, 0, 3.4)), 0.3, 0.3, 'wood_dark')
beam(BR + Vector((-2.6, 0, 3.3)), BR + Vector((2.6, 0, 3.3)), 0.32, 0.32, 'wood')
beam(BR + Vector((-2.4, -0.6, 0.6)), BR + Vector((2.4, -0.6, 0.6)), 0.22, 0.22, 'wood')
for k in range(4):
    x = -1.6 + k * 1.05
    bp = []
    for j in range(9):
        t = j / 8
        bp.append(BR + Vector((x, -0.6 - 0.55 * math.sin(t * math.pi) - 0.08, 0.6 + t * 3.1)))
    tube(bp, [0.09, 0.12, 0.14, 0.15, 0.17, 0.15, 0.14, 0.12, 0.09], 5, 'wood_light' if k % 2 else 'wood')
    beam(bp[0] + Vector((0, 0.04, 0)), bp[-1] + Vector((0, 0.04, 0)), 0.03, 0.03, 'feather')

# ---------------------------------------------------------------------------------------------------- vendor counter


use('vendor')
VC = Vector((19.5, 2.5, 0))
box((VC.x, VC.y, 1.6), (9.0, 2.4, 3.2), 'wood_dark')
box((VC.x, VC.y - 0.15, 3.35), (9.6, 2.9, 0.3), 'wood_light')
for k in range(5):
    box((VC.x - 3.6 + k * 1.8, VC.y - 1.25, 1.55), (1.6, 0.18, 2.9 + J(0.15)), 'wood' if k % 2 else 'wood_dark',
        rot=(0, J(1.5), 0))
# hide panel nailed on the front
prism([(-1.4, -1.0), (-0.9, -1.3), (0.9, -1.2), (1.5, -0.8), (1.2, 0.9), (0.4, 1.2), (-0.8, 1.1), (-1.5, 0.6)],
      -0.04, 0.04, 'hide_pale', M((VC.x, VC.y - 1.4, 1.8), (90, 0, 0)))
# awning poles and hide roof sloping to the front
for sx in (-4.8, 4.8):
    beam((VC.x + sx, VC.y - 2.6, 0), (VC.x + sx, VC.y - 2.6, 6.2), 0.35, 0.35, 'wood_dark')
    beam((VC.x + sx, VC.y + 2.4, 0), (VC.x + sx, VC.y + 2.4, 7.6), 0.35, 0.35, 'wood_dark')
beam((VC.x - 5.2, VC.y - 2.6, 6.1), (VC.x + 5.2, VC.y - 2.6, 6.1), 0.3, 0.3, 'wood')
beam((VC.x - 5.2, VC.y + 2.4, 7.5), (VC.x + 5.2, VC.y + 2.4, 7.5), 0.3, 0.3, 'wood')
slope = math.degrees(math.atan2(1.4, 5.0))
for k, (x, w, mat) in enumerate(((-3.3, 4.2, 'hide'), (0.2, 4.0, 'hide_dark'), (3.4, 4.0, 'hide'))):
    poly = [(-w / 2, -3.2), (-w / 2 + 0.6, -3.6), (0.0, -3.1), (w / 2 - 0.5, -3.7), (w / 2, -3.0),
            (w / 2 + 0.2, 2.9), (-w / 2 - 0.1, 3.0)]
    prism(poly, -0.06, 0.06, mat, M((VC.x + x, VC.y - 0.1, 6.85 + 0.04 * k), (slope + J(2), J(3), J(3))))
# goods: quivers with arrows, rolled pelts, feather bundle, bow on display
for k, x in enumerate((-3.2, -2.2)):
    cyl((VC.x + x, VC.y, 3.5), 0.38, 0.45, 1.8, 8, 'hide_dark', rot=(J(8), J(8), 0))
    for j in range(4):
        tip = Vector((VC.x + x + J(0.15), VC.y + J(0.15), 4.2))
        cyl_between(tip, tip + Vector((J(0.2), J(0.2), 1.4)), 0.05, 0.05, 3, 'wood_light')
        prism([(-0.12, 0), (0.12, 0), (0.12, 0.45), (-0.12, 0.45)], -0.02, 0.02, 'cloth' if j % 2 else 'feather',
              M(tip + Vector((0, 0, 1.1)), (90, 0, j * 45)))
for k, x in enumerate((0.0, 1.3)):
    cyl((VC.x + x - 0.6, VC.y + 0.3, 4.0), 0.5, 0.5, 1.2, 8, 'hide' if k else 'hide_pale', rot=(0, 90, J(10)))
blobM(M((VC.x + 3.3, VC.y + 0.2, 3.9), (0, 0, 30), (0.9, 0.35, 0.35)), 1, 'feather')
bp = [Vector((VC.x - 4.2 + 8.4 * j / 8, VC.y + 2.3, 5.0 + 0.9 * math.sin(j / 8 * math.pi))) for j in range(9)]
tube(bp, [0.1, 0.13, 0.15, 0.17, 0.18, 0.17, 0.15, 0.13, 0.1], 5, 'wood_light')
beam(bp[0], bp[-1], 0.03, 0.03, 'feather')
# drying frame with a stretched hide beside the counter
DF = Vector((VC.x + 7.0, VC.y + 1.0, 0))
for sx in (-1.6, 1.6):
    beam(DF + Vector((sx, 0, 0)), DF + Vector((sx * 0.9, 0, 5.4)), 0.25, 0.25, 'wood_dark')
beam(DF + Vector((-1.8, 0, 5.0)), DF + Vector((1.8, 0, 5.0)), 0.22, 0.22, 'wood_dark')
beam(DF + Vector((-1.9, 0, 1.2)), DF + Vector((1.9, 0, 1.2)), 0.22, 0.22, 'wood_dark')
prism([(-1.1, 1.4), (-0.6, 1.1), (0.6, 1.1), (1.1, 1.4), (1.0, 3.6), (0.4, 3.9), (-0.4, 3.9), (-1.0, 3.6)],
      -0.04, 0.04, 'hide', M(DF + Vector((0, -0.05, 0)), (90, 0, 0)))
# barrels and crates
for (x, y, s) in ((VC.x - 6.2, VC.y + 0.5, 1.0), (VC.x - 6.9, VC.y + 2.3, 0.9)):
    cyl((x, y, 0), 0.85 * s, 0.85 * s, 2.0 * s, 10, moss_up('wood', 0.6, 'wood_dark'))
    for zz in (0.3, 1.6):
        cyl((x, y, zz * s), 0.9 * s, 0.9 * s, 0.15, 10, 'iron')
box((VC.x + 5.6, VC.y - 2.2, 0.7), (1.6, 1.4, 1.4), 'wood_light', rot=(0, 0, 12))
box((VC.x + 5.8, VC.y - 2.2, 1.8), (1.2, 1.1, 0.8), 'wood', rot=(0, 0, -8))

# ---------------------------------------------------------------------------------------------------- antler gate (entrance)


use('gate')
GZ = Vector((0.0, -27.0, 0))
for sx in (-1, 1):
    px = GZ.x + sx * 6.0
    tube([(px, GZ.y, -0.5), (px + sx * 0.1, GZ.y, 6), (px, GZ.y, 11.0)], [1.0, 0.85, 0.75], 9,
         moss_up('wood_dark', 0.6), smooth=True, bump=0.08)
    cyl((px, GZ.y, 11.0), 0.95, 0.4, 1.2, 9, 'wood_dark', smooth=True)
    for k, z in enumerate((3.5, 6.0, 8.5)):  # antlers climbing the posts, pointing outwards
        antler((px + sx * 0.7, GZ.y - 0.2, z), sx, 1.9 - k * 0.2)
    # stone foot
    cyl((px, GZ.y, 0), 1.6, 1.3, 1.1, 8, 'stone_dark')
# lintel: two crossed curved logs
for dz in (0.0, 0.9):
    pts = [Vector((GZ.x + 6.6 * (2 * t - 1), GZ.y + J(0.05), 10.2 + dz + 1.6 * math.sin(t * math.pi))) for t in
           [i / 6 for i in range(7)]]
    tube(pts, 0.55 - dz * 0.15, 8, 'wood' if dz else 'wood_dark')
# crown of great antlers on top (the "antler gate")
for sx in (-1, 1):
    antler((GZ.x + sx * 0.8, GZ.y, 12.4), sx, 3.7)
    antler((GZ.x + sx * 3.8, GZ.y + 0.1, 11.8), sx, 2.6)
# skull plate -> carved wooden falcon shield in the centre instead
cyl((GZ.x, GZ.y - 0.6, 12.0), 1.5, 1.5, 0.5, 10, 'carved', rot=(90, 0, 0), smooth=False)
blobM(M((GZ.x, GZ.y - 0.95, 12.1), (0, 0, 0), (0.6, 0.4, 0.8)), 1, 'gold')
# hanging sign: bow and arrow
for sx in (-1.6, 1.6):
    beam((GZ.x + sx, GZ.y, 10.0), (GZ.x + sx, GZ.y, 8.6), 0.06, 0.06, 'rope')
box((GZ.x, GZ.y, 8.0), (4.4, 0.3, 1.3), 'wood_light')
bp = [Vector((GZ.x - 1.5 + 3.0 * j / 6, GZ.y - 0.2, 8.0 + 0.45 * math.sin(j / 6 * math.pi) - 0.2)) for j in range(7)]
tube(bp, 0.07, 4, 'gold')
beam((GZ.x - 1.7, GZ.y - 0.2, 7.9), (GZ.x + 1.7, GZ.y - 0.2, 7.9), 0.08, 0.08, 'gold')

# low log fences along the plaza sides
for x0, y0, x1, y1 in ((-35, -24, -35, 4), (35, -24, 35, 6)):
    p0, p1 = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    n = max(2, int((p1 - p0).length / 4.5))
    posts = [p0 + (p1 - p0) * (k / n) for k in range(n + 1)]
    for p in posts:
        cyl((p.x + J(0.2), p.y + J(0.2), -0.3), 0.32, 0.26, 3.6 + J(0.3), 5, 'wood_dark', rot=(J(3), J(3), 0))
    for zz in (1.4, 2.8):
        tube([p + Vector((0, 0, zz + J(0.1))) for p in (posts[0], posts[len(posts) // 2], posts[-1])], 0.17, 5, 'wood')

# ---------------------------------------------------------------------------------------------------- green lanterns


use('lanterns')
LANTERNS = []


def lantern(top, hang=0.0, post=None):
    """Iron cage with a green glowing core; top = hook point."""
    t = Vector(top)
    if hang:
        beam(t, t - Vector((0, 0, hang)), 0.05, 0.05, 'iron')
        t = t - Vector((0, 0, hang))
    cyl(t - Vector((0, 0, 0.55)), 0.65, 0.12, 0.55, 4, 'iron', rot=(0, 0, 45))
    box(t - Vector((0, 0, 1.2)), (0.62, 0.62, 1.0), 'glow')
    for sx in (-1, 1):
        box(t + Vector((sx * 0.34, sx * 0.34, -1.2)), (0.1, 0.1, 1.15), 'iron')
    box(t - Vector((0, 0, 1.78)), (0.82, 0.82, 0.16), 'iron')
    LANTERNS.append(t - Vector((0, 0, 1.2)))


def lantern_post(x, y, h=5.0):
    beam((x, y, 0), (x, y, h), 0.32, 0.32, 'wood_dark')
    beam((x, y, h - 0.3), (x + 1.2, y, h - 0.3), 0.22, 0.22, 'wood_dark')
    lantern((x + 1.1, y, h - 0.4), hang=0.3)


for sx in (-1, 1):  # gate
    lantern((GZ.x + sx * 4.6, GZ.y - 0.3, 10.8), hang=1.2)
lantern((VC.x - 4.8, VC.y - 2.7, 6.0), hang=0.6)        # counter
lantern((VC.x + 4.8, VC.y - 2.7, 6.0), hang=0.6)
lantern_post(-20.0, -16.5)                               # shooting line
lantern((STAIR_LANTERN[0].x, STAIR_LANTERN[0].y, STAIR_LANTERN[1]), hang=0.2)
for s in (3, 7, 11):                                     # under the deck rim
    a = 2 * math.pi * s / NS
    lantern((PC.x + PR * math.cos(a), PC.y + PR * math.sin(a), PZ - 0.9), hang=1.0)
for p in CANOPY[0:6:2]:                                  # hanging in the crown
    lantern(p + Vector((0, 0, -1.0)), hang=2.4)
lantern((WT.x + 3.0, WT.y - 3.0, WZ + 4.4), hang=0.8)    # watchtower
for k in (7, 15):                                        # bridge
    p = plank_pts[k] + side * 1.55 + Vector((0, 0, 2.9))
    lantern(p, hang=0.4)

# ---------------------------------------------------------------------------------------------------- objects


def build_objects():
    objs = []
    for name, g in GROUPS.items():
        me = bpy.data.meshes.new(name)
        g.bm.normal_update()
        g.bm.to_mesh(me)
        for k in MAT_ORDER:
            me.materials.append(MATS[k])
        ob = bpy.data.objects.new('strzelnica_' + name, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


OBJS = build_objects()


def tri_count(objs):
    total, per = 0, {}
    for o in objs:
        o.data.calc_loop_triangles()
        n = len(o.data.loop_triangles)
        per[o.name] = n
        total += n
    return total, per


total, per = tri_count(OBJS)
print('TRIANGLES', total, per)
mins = Vector((1e9,) * 3)
maxs = Vector((-1e9,) * 3)
for o in OBJS:
    for v in o.data.vertices:
        mins = Vector(map(min, mins, v.co))
        maxs = Vector(map(max, maxs, v.co))
print('BOUNDS', tuple(round(c, 1) for c in mins), tuple(round(c, 1) for c in maxs))

if not SHOT:
    # drop unused material slots so the GLB only carries used materials
    for o in OBJS:
        used = {p.material_index for p in o.data.polygons}
        bpy.context.view_layer.objects.active = o
        for o2 in OBJS:
            o2.select_set(o2 == o)
        bpy.ops.object.material_slot_remove_unused()
    for o in OBJS:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VER + '.glb'), export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)
    print('EXPORTED', os.path.join(HERE, VER + '.glb'))
    sys.exit(0)

# ---------------------------------------------------------------------------------------------------- render


sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX' if SHOT != 3 else 'Standard'
try:
    sc.view_settings.look = 'AgX - Punchy' if SHOT != 3 else 'None'
except Exception:
    pass
sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, SHOT))

world = bpy.data.worlds.new('w')
sc.world = world
try:
    world.use_nodes = True
except Exception:
    pass
nt = world.node_tree
bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
SUN_ELEV, SUN_AZ = 34.0, 215.0  # afternoon, sun from the south-west (front-left)
if SHOT == 3:
    bg.inputs[0].default_value = (0.92, 0.92, 0.9, 1)
    bg.inputs[1].default_value = 1.0
    black = bpy.data.materials.new('sil')
    try:
        black.use_nodes = True
    except Exception:
        pass
    p = next(n for n in black.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1)
    p.inputs['Roughness'].default_value = 1.0
    p.inputs['Specular IOR Level'].default_value = 0.0
    bpy.context.view_layer.material_override = black
    sc.cycles.samples = 8
else:
    sky = nt.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'SINGLE_SCATTERING', 'HOSEK_WILKIE'):
        try:
            sky.sky_type = t
            break
        except Exception:
            pass
    try:
        sky.sun_elevation = math.radians(SUN_ELEV)
        sky.sun_rotation = math.radians(SUN_AZ)
        sky.sun_disc = False
    except Exception:
        pass
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.22

    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 4.2
    sun.color = (1.0, 0.88, 0.72)
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new('sun', sun)
    sc.collection.objects.link(so)
    # the sun shines from azimuth SUN_AZ (measured from +X towards +Y), elevation SUN_ELEV
    d = Vector((math.cos(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_ELEV)),
                math.sin(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_ELEV)), math.sin(math.radians(SUN_ELEV))))
    so.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()

    # render-only ground: grass + packed-earth plaza + path to the gate
    gm = bpy.data.meshes.new('ground')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=400)
    bm.to_mesh(gm)
    go = bpy.data.objects.new('ground', gm)
    sc.collection.objects.link(go)
    gm.materials.append(make_mat('grass', '#55703A', 0.95, 0, 0))
    dm = bpy.data.meshes.new('plaza')
    bm = bmesh.new()
    vs = [bm.verts.new((37 * math.cos(2 * math.pi * k / 40) * (1 + 0.04 * math.sin(k * 1.7)),
                        31 * math.sin(2 * math.pi * k / 40) * (1 + 0.04 * math.cos(k * 2.3)), 0.03)) for k in range(40)]
    bm.faces.new(vs)
    path = [bm.verts.new(c) for c in ((-4.5, -24, 0.04), (4.5, -24, 0.04), (5.5, -80, 0.04), (-5.5, -80, 0.04))]
    bm.faces.new(path)
    bm.to_mesh(dm)
    do = bpy.data.objects.new('plaza', dm)
    sc.collection.objects.link(do)
    dm.materials.append(make_mat('earth', '#8A6E4E', 0.95, 0, 0))
    # a few green point lights at the lanterns (as in game: <= 6)
    for p in LANTERNS[:6]:
        l = bpy.data.lights.new('lamp', 'POINT')
        l.energy = 150
        l.color = hexc('#5FAF4A')
        l.shadow_soft_size = 0.4
        lo = bpy.data.objects.new('lamp', l)
        lo.location = p
        sc.collection.objects.link(lo)

cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_end = 2000
if SHOT == 1:     # 3/4 from the player's eye height
    cam.location = (-20.0, -44.0, 5.5)
    target = Vector((4.0, 4.0, 20.0))
    cam_d.lens = 22
elif SHOT == 2:   # game camera, ~35 degrees down, further away
    cam.location = (-58.0, -92.0, 80.0)
    target = Vector((0.0, 2.0, 12.0))
    cam_d.lens = 30
else:             # silhouette, front
    cam.location = (8.0, -105.0, 22.0)
    target = Vector((2.0, 4.0, 20.0))
    cam_d.lens = 30
cam.rotation_euler = (target - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.render.render(write_still=True)
print('RENDERED', sc.render.filepath)
