"""miasto.strzelnica v5: "Gniazdo Sokolnikow" (Falconers' Nest), the Hunter class landmark at the Meadows gate.

Style C "Chlodny zmierzch" (docs/wyglad/STYL.md). An ancient tree stands on a raised stone terrace (retaining wall
of fitted blocks, stairs down to the range) and grows into a broken piece of the city wall; its roots pour over the
terrace edge down to the plaza. A spiral stair climbs the trunk to a lookout deck; a big carved falcon head of dark
wood (matte brass beak, small green eyes) juts out in front of the crown towards the gate and the market, its long
feather wings spread almost flat. Broken, layered leaf masses in cold dark greens with hanging moss and lianas;
hunters' hut on the deck, rope bridge to a watchtower; at the foot of the terrace a vendor counter, straw targets,
bow rack, a few hay bales, an antler gate as the entrance; warm lanterns (#FFB35C).
v3: falcon head 1.5x, pushed out in front of a crown trimmed by ~30%; the plaza is split into two tiers (the archery
range 3 studs below the vendor plaza, block retaining wall and steps between them); the plot is a real slope (model
terrain from about -5 in the south-west to +13 behind the terrace); no ivy decals; corner turret with merlons on the
old wall, rock piles hide the root "posts" at the wall feet.
v4: the falcon is carved from paler wood (#8A6646, about two tones above the dark crown) with a dark horn beak and
warm #FFB35C eyes, 3 studs further out in front of the leaves; target centres ochre / rust (#8E3A2A); the vendor
plaza breaks at its edges (a low block retaining wall with steps under the gate, the ground there 4.6 lower, a rocky
east bank 5 lower, rocks on the corners, a cobbled path); wall blocks ~40% smaller, the darkest stone (#5E5C59) on
the ground rows and under coping / merlons; new "Tor Lowiecki": plank boar, stag and wolf on the west slope and a
swinging target on the range.
v5: a new eagle head turned towards the antler gate (three quarters from the approach) and bowed a little: a big
glowing eye in a dark socket under a heavy brow, a hooked beak of pale horn (#C9A35A) with a dark mouth line, long
feathers lying in rows down the nape and neck, a ruff 30% shorter; the hanging target stands on a tripod now.
v6: the neck sits in the tree: a burl under it held by five boughs that grow out of the trunk and grip its underside
and back (no straight struts); neck feathers of uneven length, the bottom rows shorter; a smaller amber iris in a dark
ring under a lid; wings of narrow curved feathers with scapulars over the joint; paler crown, darker lower neck.

Units: 1 Blender unit = 1 stud, Z up, entrance towards -Y, plaza about 70 x 60 centred on the origin (plaza z = 0,
terrace top z = ZT). Every exported mesh holds one material and is named strzelnica_<zone>_<mat>__<RobloxMaterial>.
GLB is exported Y up (glTF): Blender (x, y, z) -> glTF/Roblox (x, z, -y), so Blender -Y is Roblox +Z.

    python3 build.py                 build + export v06.glb + print triangle counts
    python3 build.py --shot 1..4     build + render v06_<n>.png (Cycles CPU)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v06'
argv = sys.argv[1:]
SHOT = int(argv[argv.index('--shot') + 1]) if '--shot' in argv else 0
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 32
OUT = argv[argv.index('--out') + 1] if '--out' in argv else None

bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(1307)

# ---------------------------------------------------------------------------------------------------- materials


def hexc(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)  # sRGB -> linear


MATDEFS = {
    # name: (hex, roughness, metallic, emission strength, Roblox material); colours from docs/wyglad/STYL.md
    'bark': ('#4A3A2E', 0.92, 0, 0, 'Wood'),
    'bark_dark': ('#2E2219', 0.95, 0, 0, 'Wood'),
    'moss': ('#3F6136', 0.95, 0, 0, 'Grass'),
    'moss_hang': ('#55624A', 0.95, 0, 0, 'Fabric'),
    'stone': ('#8E8C88', 0.9, 0, 0, 'Slate'),
    'stone_dark': ('#5E5C59', 0.92, 0, 0, 'Slate'),
    'stone_light': ('#A7A49D', 0.88, 0, 0, 'Slate'),
    'mortar': ('#3E3C39', 0.95, 0, 0, 'Concrete'),
    'rock': ('#5C6168', 0.9, 0, 0, 'Rock'),
    'rock_dark': ('#4E545B', 0.92, 0, 0, 'Rock'),
    'earth': ('#5F5242', 0.95, 0, 0, 'Ground'),
    'grass': ('#557A45', 0.95, 0, 0, 'Grass'),
    'wood': ('#5A4433', 0.85, 0, 0, 'WoodPlanks'),
    'wood_dark': ('#3B2A1F', 0.88, 0, 0, 'Wood'),
    'wood_light': ('#6E5640', 0.8, 0, 0, 'WoodPlanks'),
    'carved': ('#3B2A1F', 0.75, 0, 0, 'Wood'),
    'carved_dark': ('#2A1E16', 0.8, 0, 0, 'Wood'),
    'carved_mid': ('#4E3A2B', 0.75, 0, 0, 'Wood'),
    'brass': ('#9A7A48', 0.6, 0.5, 0, 'SmoothPlastic'),
    'leaf_a': ('#24442F', 0.85, 0, 0, 'SmoothPlastic'),
    'leaf_b': ('#203C2A', 0.88, 0, 0, 'SmoothPlastic'),
    'leaf_c': ('#2B4C35', 0.85, 0, 0, 'SmoothPlastic'),
    'rope': ('#7D6E55', 0.9, 0, 0, 'Fabric'),
    'hay': ('#A8915E', 0.95, 0, 0, 'Fabric'),
    'hay_dark': ('#7F6C45', 0.95, 0, 0, 'Fabric'),
    'cream': ('#CFC7B6', 0.85, 0, 0, 'Fabric'),
    'tgt_black': ('#2A2724', 0.85, 0, 0, 'Fabric'),
    'tgt_red': ('#8E3A2A', 0.85, 0, 0, 'Fabric'),
    'hide': ('#7A5E45', 0.9, 0, 0, 'Fabric'),
    'hide_dark': ('#5C4634', 0.9, 0, 0, 'Fabric'),
    'hide_pale': ('#A08C70', 0.9, 0, 0, 'Fabric'),
    'bone': ('#C9B89A', 0.6, 0, 0, 'SmoothPlastic'),
    'iron': ('#1E1E22', 0.55, 0.5, 0, 'SmoothPlastic'),
    'cloth': ('#1E2A44', 0.85, 0, 0, 'Fabric'),
    'roof': ('#343B47', 0.9, 0, 0, 'Slate'),
    'glow': ('#FFB35C', 0.5, 0, 4.5, 'Neon'),
    'eye': ('#FFB35C', 0.4, 0, 0.75, 'Neon'),
    # v4: the falcon is carved from paler, weathered wood (~2 tones above the dark crown) with a dark horn beak
    'falcon': ('#8A6646', 0.75, 0, 0, 'Wood'),
    'falcon_mid': ('#A07A52', 0.72, 0, 0, 'Wood'),
    'falcon_dark': ('#634832', 0.8, 0, 0, 'Wood'),
    'beak': ('#C9A35A', 0.55, 0, 0, 'SmoothPlastic'),
    'ochre': ('#B5893E', 0.85, 0, 0, 'Fabric'),
    'cobble': ('#7E7B76', 0.9, 0, 0, 'Cobblestone'),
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


for k, (hx, ro, me, em, _rb) in MATDEFS.items():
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
    """2D polygon in local XY extruded from z0 to z1 (v5: a clockwise one is turned, its normals pointed inwards)."""
    if sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly))) < 0:
        poly = list(reversed(poly))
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

LIFT = [Matrix()]  # base transform for the parts standing on the terrace


def lifted(on):
    LIFT[0] = Matrix.Translation((0, 0, ZT)) if on else Matrix()
    XF[0] = LIFT[0]


def local(fn, Mx):
    XF[0] = LIFT[0] @ Mx
    fn()
    XF[0] = LIFT[0]


def slab(loc, size, mat, rot_z=0.0, omit='+y'):
    """Box without one hidden face (omit: '+y', '-y', '-z' or None) -> 10 triangles instead of 12."""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = {'-z': (3, 2, 1, 0), '+z': (4, 5, 6, 7), '-y': (0, 1, 5, 4), '+y': (2, 3, 7, 6),
         '-x': (3, 0, 4, 7), '+x': (1, 2, 6, 5)}
    om = (omit,) if isinstance(omit, str) or omit is None else tuple(omit)
    faces = [fc for k, fc in f.items() if k not in om]
    return add_mesh(v, faces, mat, M(loc, (0, 0, rot_z)))


def leaf_mass(c, r, h, mat, rng, rot=None):
    """Broken, faceted leaf mass: 3 jittered octagon rings (narrow bottom, wide middle, narrow top), 44 triangles."""
    n = 8
    rot = rng.uniform(0, 6.28) if rot is None else rot
    verts = []
    for rr, zz in ((0.55, -0.5), (1.0, 0.0), (0.42, 0.5)):
        for k in range(n):
            a = rot + 2 * math.pi * k / n + rng.uniform(-0.18, 0.18)
            j = rng.uniform(0.75, 1.2)
            verts.append((c[0] + math.cos(a) * r * rr * j, c[1] + math.sin(a) * r * rr * j,
                          c[2] + h * zz + rng.uniform(-0.18, 0.18) * h))
    faces = [tuple(reversed(range(n))), tuple(range(2 * n, 3 * n))]
    for ring in range(2):
        for k in range(n):
            o = ring * n
            faces.append((o + k, o + (k + 1) % n, o + n + (k + 1) % n, o + n + k))
    return add_mesh(verts, faces, mat)


def basis_M(loc, y_dir, z_hint):
    """Matrix whose local +Y points along y_dir and local +Z as close as possible to z_hint."""
    Y = Vector(y_dir).normalized()
    Z = Vector(z_hint)
    Z = (Z - Y * Z.dot(Y)).normalized()
    X = Y.cross(Z)
    Mx = Matrix((X, Y, Z)).transposed().to_4x4()
    Mx.translation = Vector(loc)
    return Mx


# ---------------------------------------------------------------------------------------------------- terrace (plaza z = 0)

ZT = 7.0          # terrace top above the plaza
EY = 2.0          # terrace front edge (retaining wall face), y
TX0, TX1 = -16.0, 37.0
TY1 = 26.0
SXC = -5.5        # centre of the stair from the plaza up to the terrace
SW = 5.0          # its width
N_TS = 14         # steps
RUN = 0.8

# ---------------------------------------------------------------------------------------------------- terrain (slope)
# Flat platforms (x0, x1, y0, y1, level); the ground between and around them is a real slope that falls to the
# south-west and climbs behind the terrace (the terrace is cut into the hillside).
ZL = -3.0          # lower tier: the archery range, 3 studs below the vendor plaza
XW = -11.5         # retaining wall between the vendor plaza (x > XW) and the range (x < XW)
LSY0, LSY1 = -21.0, -17.0   # steps from the plaza down to the range (y span), at the wall
PLAT = [(XW, 42.0, -30.0, EY, 0.0),            # vendor plaza with the gate
        (-40.0, XW, -24.0, EY, ZL),            # range, south part (shooting line, bow rack)
        (-40.0, TX0, EY, 19.0, ZL),            # range, north part (targets, backstop, watchtower)
        (TX0, TX1, EY, TY1, ZT - 0.5)]         # under the terrace prism (hidden)
TEXT = (-50.0, 54.0, -44.0, 40.0)              # model terrain extent


def rect_d(x, y, r):
    dx = max(r[0] - x, 0.0, x - r[1])
    dy = max(r[2] - y, 0.0, y - r[3])
    return math.hypot(dx, dy)


def trend(x, y):
    """Regional slope away from the platforms: rises to the north, falls to the south and west."""
    t = 0.0
    if y > 22:
        t += min(9.0, 0.42 * (y - 22))
    if y < -30:
        t -= min(6.0, 0.2 * (-30 - y))
    if x < -40:
        t -= min(5.0, 0.22 * (-40 - x))
    if x > 40 and y > 10:
        t += min(3.0, 0.12 * (x - 40))
    if x > 46 and y <= 10:
        t -= min(3.0, 0.1 * (x - 46))
    return t + 2.2 * noise.noise(Vector((x * 0.045, y * 0.045, 0.7)))


PSY = -30.0        # vendor plaza south edge (gate side): a retaining wall, the ground below is DROP lower
PEX = 42.0         # vendor plaza east edge: a rocky bank down by DROP
DROP = 4.6
SWX1 = 24.0        # the south retaining wall runs from XW to here; further east the bank is rocky
GATE_HW = 3.4      # half width of the gap with steps under the antler gate


def clamp01(v):
    return max(0.0, min(1.0, v))


def edge_drop(x, y):
    """v4: the vendor plaza is no longer a flat deck: its south and east edges break down by about 4.5-5 studs."""
    d = 0.0
    if y < PSY and x > XW - 8.0:
        width = 0.35 + 2.8 * clamp01((x - SWX1 + 2.0) / 4.0)   # sharp under the wall, a rocky slope further east
        t = clamp01((PSY - y) / width)
        d = max(d, DROP * t * t * (3 - 2 * t) * clamp01((x - (XW - 8.0)) / 8.0))
    if x > PEX and y < 10.0:
        t = clamp01((x - PEX) / 3.2)
        d = max(d, (DROP + 0.6) * t * t * (3 - 2 * t) * clamp01((10.0 - y) / 8.0))
    return d


def H(x, y):
    """Ground height of the plot (and of the render-only land around it)."""
    for r in PLAT:
        if r[0] <= x <= r[1] and r[2] <= y <= r[3]:
            return r[4]
    ws, hs, dmin = 0.0, 0.0, 1e9
    for r in PLAT[:3] + [(TX0, TX1, EY, TY1, ZT)]:
        d = rect_d(x, y, r)
        dmin = min(dmin, d)
        w = 1.0 / (d * d + 0.3) ** 1.5
        ws += w
        hs += w * r[4]
    s = min(1.0, dmin / 14.0)
    s = s * s * (3 - 2 * s)
    return hs / ws + trend(x, y) * s - edge_drop(x, y)


def on_platform(x, y):
    return any(r[0] <= x <= r[1] and r[2] <= y <= r[3] for r in PLAT)


use('ground')
breaks_x = [XW, -40.0, TX0, TX1, 42.0, 44.2]
breaks_y = [-30.0, -30.4, -33.2, -24.0, EY, 19.0, TY1]


def grid_lines(a0, a1, step, breaks):
    v = [a0 + step * i for i in range(int((a1 - a0) / step) + 1)]
    for b in breaks:
        v += [b - 0.05, b + 0.05]
    v = sorted(v)
    out = [v[0]]
    for q in v[1:]:
        if q - out[-1] > 0.04:
            out.append(q)
    return out


gx = grid_lines(TEXT[0], TEXT[1], 6.0, breaks_x)
gy = grid_lines(TEXT[2], TEXT[3], 6.0, breaks_y)
gbm = CUR[0].bm
GV = [[gbm.verts.new((x, y, H(x, y) - 0.02)) for x in gx] for y in gy]
gfaces = []
for j in range(len(gy) - 1):
    for i in range(len(gx) - 1):
        f = gbm.faces.new((GV[j][i], GV[j][i + 1], GV[j + 1][i + 1], GV[j + 1][i]))
        c = f.calc_center_median()
        f.normal_update()
        if on_platform(c.x, c.y):
            f.material_index = MI['earth']
        elif f.normal.z < 0.45:
            f.material_index = MI['rock_dark']
        elif f.normal.z < 0.8:
            f.material_index = MI['rock']
        else:
            f.material_index = MI['grass']
        gfaces.append(f)
# merge the flat platform quads into n-gons (far fewer triangles); slopes stay as quads
bmesh.ops.dissolve_limit(gbm, angle_limit=math.radians(0.5), use_dissolve_boundaries=False,
                         verts=list(gbm.verts), edges=list(gbm.edges), delimit={'MATERIAL'})

use('base')
# body of the terrace: dark mortar core, earth top (reaches down to the range level on the left)
outline = [(TX0, EY), (TX1, EY), (TX1 + 1.5, 10.0), (TX1 + 0.5, TY1), (TX0 - 1.0, TY1), (TX0 - 2.5, 12.0)]
prism(outline, ZL - 0.6, ZT, 'mortar', top_mat='earth')
# grass patches on the top
for k in range(7):
    cx, cy = R.uniform(TX0 + 3, TX1 - 3), R.uniform(EY + 3, TY1 - 2)
    if abs(cx - 9) < 7 and abs(cy - 13) < 7:
        continue
    poly = [(cx + math.cos(2 * math.pi * q / 7) * R.uniform(2.0, 4.0), cy + math.sin(2 * math.pi * q / 7) * R.uniform(1.5, 3.0))
            for q in range(7)]
    add_mesh([(x, y, ZT + 0.04) for x, y in poly], [tuple(range(7))], 'grass')

# retaining wall: fitted blocks in 3 stone shades over the dark mortar (the gaps read as joints)
ROW_H = 1.1   # v4: blocks ~40% smaller than v3 (1.8 rows, 2.6-4.2 wide)


def block_course(x0, x1, y_face, z0, z1, rot_z=0.0, cx=0.0, cy=0.0, skip=None, dark_top=True):
    """Rows of blocks on a face along +X (local), protruding towards -Y; optional rotation about (cx, cy).
    v4: smaller blocks of uneven size; the darkest shade (#5E5C59) on the ground row(s) and under the coping or
    merlons, lighter stone in between. Each block is only its front and top face (4 triangles): the side gaps read
    as joints against the dark mortar behind."""
    nrow = max(1, round((z1 - z0) / ROW_H))
    rh = (z1 - z0) / nrow
    Rz = Matrix.Rotation(math.radians(rot_z), 4, 'Z')
    for row in range(nrow):
        x = x0 + (R.uniform(0.3, 0.9) if row % 2 else 0.0)
        hj = R.uniform(-0.08, 0.08)
        edge = row == 0 or (row == 1 and nrow > 4) or (dark_top and row == nrow - 1)
        while x < x1 - 0.3:
            w = min(R.choice((R.uniform(1.3, 1.9), R.uniform(1.9, 2.6))), x1 - x)
            if w < 0.6:
                break
            xm = x + w / 2
            if skip and skip(xm):
                x += w
                continue
            zc = z0 + rh * (row + 0.5) + hj
            p = Rz @ Vector((xm, y_face - 0.2 + R.uniform(-0.06, 0.1), zc))
            if edge:
                mat = R.choices(('stone_dark', 'stone'), (5, 1))[0]
            else:
                mat = R.choices(('stone', 'stone_light', 'stone_dark'), (5, 3, 1))[0]
            bh = rh - R.uniform(0.14, 0.24)
            slab((p.x + cx, p.y + cy, p.z), (w - 0.18, 0.5, bh), mat, rot_z=rot_z + R.uniform(-1.2, 1.2),
                 omit=('+y', '-z', '-x', '+x'))
            x += w


# front face (gap for the stair); over the range it starts 3 studs lower
block_course(XW, TX1, EY, 0.0, ZT, skip=lambda xm: abs(xm - SXC) < SW / 2 + 0.4)
block_course(TX0, XW, EY, ZL, ZT)
# coping stones along the top edge
x = TX0
while x < TX1:
    w = R.uniform(2.6, 3.6)
    if abs(x + w / 2 - SXC) > SW / 2 + 0.8:
        slab((x + w / 2, EY - 0.05, ZT + 0.28), (w - 0.12, 1.5, 0.56), R.choice(('stone_light', 'stone')), omit='-z')
    x += w
# rocky left flank and corners (faceted rock instead of blocks)
for (cx, cy, cz, sx, sy, sz) in ((TX0 - 1.6, 4.5, 2.6, 3.4, 3.0, 3.4), (TX0 - 2.4, 10.5, 3.4, 3.0, 4.2, 4.0),
                                 (TX0 - 1.8, 17.5, 3.0, 3.2, 4.0, 3.8), (TX0 - 0.6, 23.5, 2.6, 3.0, 3.0, 3.2),
                                 (TX1 + 1.4, 4.0, 2.4, 2.8, 2.6, 3.0), (TX1 + 1.8, 14.0, 3.2, 2.8, 4.5, 3.8)):
    if cx < 0:  # the left flank stands on the range, 3 studs lower: taller rocks
        cz, sz = cz + ZL * 0.55, sz * 1.35
    blob((cx, cy, cz), (sx, sy, sz), 1, R.choice(('rock', 'rock_dark')), amp=0.3, freq=0.9, smooth=False,
         seed=cx + cy)
# boulders at the foot of the retaining wall
for k in range(5):
    bx = R.uniform(TX0 + 2, TX1 - 2)
    if abs(bx - SXC) < 5 or 14 < bx < 30:
        continue
    blob((bx, EY - 1.4, 0.4 if bx > XW else ZL + 0.4), (R.uniform(0.9, 1.5), 0.9, 0.8), 1, 'rock_dark', amp=0.25,
         smooth=False, seed=bx)

# retaining wall between the vendor plaza and the range (faces -X), with coping and a gap for the steps
box((XW + 0.15, (-24.0 + EY) / 2, (ZL - 0.08) / 2), (0.5, EY + 24.0, -ZL - 0.08), 'mortar')
block_course(-EY, 24.0, XW, ZL, 0.0, rot_z=-90,
             skip=lambda xm: -LSY1 - 0.4 < xm < -LSY0 + 0.4)
y = -24.0
while y < EY - 0.5:
    w = min(R.uniform(2.6, 3.6), EY - y)
    if not (LSY0 - 0.6 < y + w / 2 < LSY1 + 0.6):
        slab((XW - 0.1, y + w / 2, 0.22), (1.4, w - 0.12, 0.44), R.choice(('stone_light', 'stone')), omit='-z')
    y += w
# wall end: a corner pier of big blocks and tumbled rocks where the wall dies into the slope
box((XW - 0.3, -24.6, ZL / 2 + 0.25), (1.8, 1.8, -ZL + 0.9), 'stone_dark', rot=(0, 0, 4))
for k, (dx, dy, s_) in enumerate(((-1.6, -26.0, 1.5), (0.8, -26.6, 1.3), (-2.8, -24.2, 1.1))):
    blob((XW + dx, dy, ZL + 0.5 + k * 0.4), (s_ * 1.2, s_, s_ * 0.9), 1, 'rock_dark' if k % 2 else 'rock', amp=0.3,
         smooth=False, seed=40 + k)
# steps down to the range: solid stone blocks with low cheek walls
NLS = 5
for i in range(NLS):
    top = ZL * i / NLS  # 0, -0.6, ... -2.4: the first block is a landing flush with the plaza
    x = XW - 0.9 * (i + 0.5)
    slab((x, (LSY0 + LSY1) / 2, (top + ZL) / 2), (0.92, LSY1 - LSY0, top - ZL + 0.01), 'stone_light' if i % 2 else 'stone',
         omit='-z')
for yy in (LSY0 - 0.45, LSY1 + 0.45):
    poly = [(XW + 0.2, ZL), (XW + 0.2, 0.6), (XW - 0.6, 0.6), (XW - 0.9 * NLS - 0.4, ZL + 0.7), (XW - 0.9 * NLS - 0.4, ZL)]
    prism([(x, z) for x, z in poly], -0.45, 0.45, 'stone_dark', M((0, yy, 0), (90, 0, 0)))

# stair from the plaza up to the terrace, with stone cheek walls
for i in range(N_TS):
    zt = (i + 1) * ZT / N_TS
    y = EY - (N_TS - i) * RUN + RUN / 2
    slab((SXC, y + 0.1, zt - 0.3), (SW, RUN + 0.2, 0.6), 'stone_light' if i % 3 else 'stone', omit='+y')
    slab((SXC, y + 0.1, (zt - 0.6) / 2), (SW - 0.4, RUN + 0.2, max(0.1, zt - 0.6)), 'mortar', omit='+y')
for sx in (-1, 1):
    x = SXC + sx * (SW / 2 + 0.45)
    poly = [(EY - N_TS * RUN - 0.4, 0.0), (EY + 0.3, 0.0), (EY + 0.3, ZT + 0.9), (EY - 0.8, ZT + 0.9),
            (EY - N_TS * RUN - 0.4, 1.2)]
    prism([(y, z) for y, z in poly], -0.45, 0.45, 'stone_dark', M((x, 0, 0), (90, 0, 90)))
    slab((x, EY - N_TS * RUN * 0.5 - 0.2, 0), (1.0, 1.0, 1.0), 'stone', omit=None)

# v4: the south edge of the vendor plaza (gate side) is a low retaining wall of small blocks; the ground below is
# ~4.6 studs lower, steps go down under the antler gate; the east edge breaks into a rocky bank; rocks on the corners
box(((XW + SWX1) / 2, PSY - 0.2, -(DROP + 0.7) / 2), (SWX1 - XW, 0.4, DROP + 0.7), 'mortar')
block_course(XW, SWX1, PSY - 0.4, -DROP - 0.3, 0.0, skip=lambda xm: abs(xm) < GATE_HW + 0.2, dark_top=False)
x = XW
while x < SWX1 - 0.4:
    w = min(R.uniform(2.0, 2.8), SWX1 - x)
    if abs(x + w / 2) > GATE_HW + 0.6:
        slab((x + w / 2, PSY - 0.35, 0.2), (w - 0.1, 1.1, 0.4), R.choice(('stone_light', 'stone')), omit=('-z', '+y'))
    x += w
NGS = 6
for i in range(NGS):
    top = -DROP * i / NGS  # the first block is a landing flush with the plaza
    slab((0.0, PSY - 0.4 - 0.95 * (i + 0.5), (top - DROP - 1.2) / 2), (2 * GATE_HW, 0.97, top + DROP + 1.2),
         'stone_light' if i % 2 else 'stone', omit=('-z', '+y'))
for sx in (-1, 1):
    poly = [(PSY - 0.3, -DROP - 1.0), (PSY - 0.3, 0.5), (PSY - 1.2, 0.5), (PSY - 0.95 * NGS - 0.5, -DROP + 0.6),
            (PSY - 0.95 * NGS - 0.5, -DROP - 1.0)]
    prism(poly, -0.5, 0.5, 'stone_dark', M((sx * (GATE_HW + 0.5), 0, 0), (90, 0, 90)))
# rocks: plaza corners, the wall ends and along the east bank
for k, (rx, ry, rz, sx_, sy_, sz_) in enumerate((
        (XW - 0.8, PSY - 1.2, -2.6, 2.6, 2.4, 2.9), (SWX1 + 1.2, PSY - 1.0, -1.9, 2.4, 2.2, 2.6),
        (PEX + 0.6, PSY - 0.6, -1.8, 3.0, 2.8, 3.0), (PEX + 1.0, EY + 0.5, -0.6, 2.8, 2.6, 3.0),
        (PEX + 1.4, -22.0, -2.0, 2.0, 2.6, 2.0), (PEX + 1.2, -9.0, -1.8, 1.8, 2.8, 2.2),
        (SWX1 + 6.0, PSY - 2.6, -3.4, 2.0, 1.6, 1.8), (-40.6, -24.8, -4.2, 2.4, 2.2, 2.6))):
    blob((rx, ry, rz), (sx_, sy_, sz_), 1, 'rock' if k % 2 else 'rock_dark', amp=0.3, freq=0.9, smooth=False,
         seed=70 + k)
# a cobbled path from the gate to the terrace stair breaks up the bare plaza, grass creeps in at the edges
path = [(-GATE_HW, PSY - 0.05), (GATE_HW, PSY - 0.05), (3.6, -24.0), (2.4, -18.0), (-1.6, -13.5), (SXC + SW / 2, -9.6),
        (SXC - SW / 2, -9.6), (-8.4, -13.0), (-4.6, -18.5), (-3.8, -24.5)]
add_mesh([(x, y, 0.03) for x, y in path], [tuple(range(len(path)))], 'cobble')
for (cx, cy, rx, ry) in ((36.0, -27.5, 4.5, 2.2), (39.5, -16.0, 2.4, 5.0), (-8.5, -27.5, 3.0, 2.0),
                         (16.0, -28.6, 4.0, 1.4)):
    poly = [(cx + math.cos(2 * math.pi * q / 7) * rx * R.uniform(0.7, 1.1),
             cy + math.sin(2 * math.pi * q / 7) * ry * R.uniform(0.7, 1.1)) for q in range(7)]
    add_mesh([(x, y, 0.04) for x, y in poly], [tuple(range(7))], 'grass')

# ---------------------------------------------------------------------------------------------------- tree (on the terrace)

TX, TY = 9.0, 13.0
TREE_TOP = 52.0


def trunk_axis(z):
    return Vector((TX + 0.9 * math.sin(z * 0.085) - 0.4, TY + 0.7 * math.sin(z * 0.07 + 1.2) - 0.6, z))


def trunk_r(z):
    flare = 2.4 * math.exp(-z / 2.2)
    if z < 30:
        r = 4.1 - 1.0 * (z / 30)
    else:
        r = 3.1 - 0.095 * (z - 30)
    return r + flare


use('tree')
lifted(True)
zs = [-1.0, 0.0, 0.8, 1.8, 3.0, 4.5, 6.5, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42.5, 46, 49, TREE_TOP]
tube([trunk_axis(z) for z in zs], [trunk_r(z) for z in zs], 14, moss_up('bark', 0.5), caps=True, bump=0.22,
     bump_f=0.45)

# roots on the terrace (back and sides)
for ang, ln in ((200, 9), (165, 12), (120, 8), (-160, 9), (60, 7)):
    a = math.radians(ang + J(8))
    d = Vector((math.cos(a), math.sin(a), 0))
    base = trunk_axis(2.5)
    pts, rr = [], []
    for i in range(7):
        t = i / 6
        p = base + d * (trunk_r(2.5) * 0.42 + t * ln) + Vector((0, 0, 3.2 * (1 - t) ** 1.6 - 0.6 + 0.9 * math.sin(t * 6.0) * (1 - t)))
        p += d.cross(Vector((0, 0, 1))) * math.sin(t * 4 + ang) * 1.2
        pts.append(p)
        rr.append(1.9 * (1 - t) ** 1.2 + 0.18)
    tube(pts, rr, 6, moss_up('bark', 0.72), bump=0.15)

# roots that climb over the old wall top and pour down its front face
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
        tube(pts, [1.5, 1.4, 1.2, 1.05, 0.9, 0.75, 0.6, 0.45, 0.25], 6, moss_up('bark_dark', 0.6), bump=0.12)

# branches carrying the crown (none in front of the falcon)
FRONT = math.radians(-140)   # falcon looks south-west: between the antler gate (-Y) and the market (west)
# v3: the crown is trimmed by ~30% (shorter branches, smaller masses, nothing over the falcon) so the head reads
branches = [(-45, 46.5, 11, 6), (10, 45.5, 11, 5), (65, 47.0, 10.5, 7), (125, 46.0, 10.5, 5), (172, 48.0, 9, 6)]
CANOPY = []
FORKS = []
for ang, z0, ln, gain in branches:
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a), 0))
    base = trunk_axis(z0)
    pts, rr = [], []
    for i in range(6):
        t = i / 5
        pts.append(base + d * (t * ln) + Vector((0, 0, gain * math.sin(t * math.pi * 0.6) + J(0.3))))
        rr.append(1.6 * (1 - t) + 0.35)
    tube(pts, rr, 6, moss_up('bark', 0.55))
    CANOPY.append(pts[-1])
    # one fork, turned away from the falcon's front
    mid = pts[3]
    sgn = 1 if ((a + math.radians(45) - FRONT + math.pi) % (2 * math.pi) - math.pi) ** 2 > \
        ((a - math.radians(45) - FRONT + math.pi) % (2 * math.pi) - math.pi) ** 2 else -1
    a2 = a + sgn * math.radians(45)
    d2 = Vector((math.cos(a2), math.sin(a2), 0.5)).normalized()
    tube([mid, mid + d2 * 3, mid + d2 * 6], [0.7, 0.45, 0.2], 4, 'bark')
    FORKS.append(mid + d2 * 6)

# crown: broken, layered leaf masses in three cold greens (no round balls)
use('leaves')
LR = random.Random(77)
cols = ['leaf_a', 'leaf_b', 'leaf_c']
top = trunk_axis(TREE_TOP)


def off_front(q, lim):
    return abs((math.atan2(q.y - TY, q.x - TX) - FRONT + math.pi) % (2 * math.pi) - math.pi) > math.radians(lim)


clumps = [(top + Vector((0, 0, 1.5)), 9.5, 6.0)]
clumps += [(p + Vector((0, 0, 1.2)), 7.2 + J(0.6), 4.6) for p in CANOPY]
clumps += [(p + Vector((0, 0, 0.6)), 5.2, 3.4) for i, p in enumerate(FORKS) if i % 2 == 0 and off_front(p, 60)]
for i in range(len(CANOPY)):  # fill the gaps between neighbouring branch tips (not over the falcon)
    q = (CANOPY[i] + CANOPY[(i + 1) % len(CANOPY)]) / 2
    q = trunk_axis(q.z) + (q - trunk_axis(q.z)) * 0.75
    if off_front(q, 70) and i % 2 == 0:
        clumps.append((q + Vector((0, 0, 3.0)), 6.0, 3.6))
MOSS_PTS = []
for i, (c, rad, h) in enumerate(clumps):
    c = Vector(c)
    # lower broad drooping tier, middle tier, small top tier, each a darker/lighter green
    tiers = [(c + Vector((J(0.8), J(0.8), -h * 0.32)), rad * 1.05, h * 0.5),
             (c + Vector((J(1.5), J(1.5), h * 0.12)), rad * 0.82, h * 0.55),
             (c + Vector((J(1.2), J(1.2), h * 0.55)), rad * 0.5, h * 0.45)]
    for k, (tc_, tr, th) in enumerate(tiers):
        leaf_mass(tc_, tr, th, cols[(i + k) % 3], LR)
    for q in range(2 if rad > 6.5 else 1):
        a = LR.uniform(0, 2 * math.pi)
        MOSS_PTS.append(tiers[0][0] + Vector((math.cos(a) * rad * 0.7, math.sin(a) * rad * 0.7, -h * 0.22)))

# hanging moss strands under the leaf masses and lianas sagging between branches
use('tree')
for p in MOSS_PTS:
    ln = LR.uniform(4.0, 9.0)
    tube([p, p + Vector((J(0.4), J(0.4), -ln * 0.5)), p + Vector((J(0.7), J(0.7), -ln))], [0.32, 0.22, 0.06], 3,
         'moss_hang', caps=False, smooth=False)
for i in range(len(CANOPY)):
    p0, p1 = CANOPY[i], CANOPY[(i + 1) % len(CANOPY)]
    if i % 2:
        continue
    pts = []
    for k in range(7):
        t = k / 6
        q = p0.lerp(p1, t) + Vector((0, 0, -6.0 * 4 * t * (1 - t) - 1.0))
        pts.append(q)
    tube(pts, 0.16, 3, 'moss', caps=False, smooth=False)

# ---------------------------------------------------------------------------------------------------- old wall (on the terrace)

use('wall')
WY = 15.5  # wall centre line, 4 thick, 12.5 high, crenellated


def wall_seg(x0, x1, h):
    box(((x0 + x1) / 2, WY, h / 2), (x1 - x0, 4.0, h), 'mortar')
    box(((x0 + x1) / 2, WY - 0.3, 0.7), (x1 - x0 + 0.4, 4.9, 1.4), 'stone_dark')       # plinth
    block_course(x0, x1, WY - 2.0, 1.4, h)                                             # front blocks
    x = x0 + 0.8
    while x + 1.8 < x1:                                                                 # merlons
        hh = 2.0 + J(0.2)
        box((x + 0.9, WY - 1.3, h + hh / 2), (1.8, 1.4, hh), moss_up(R.choice(('stone', 'stone_dark')), 0.6))
        x += 3.2
    box(((x0 + x1) / 2, WY + 1.6, h + 0.4), (x1 - x0, 0.8, 0.8), moss_up('stone', 0.6))  # back lip
    box(((x0 + x1) / 2, WY - 2.25, h - 0.25), (x1 - x0, 0.5, 0.5), 'stone_light')       # cornice


# v3: the top edge steps (broken low left, high right) and ends in a corner turret; no ivy decals
wall_seg(-12.0, -4.0, 10.5)
wall_seg(-4.0, 4.5, 12.5)
wall_seg(13.0, 24.0, 12.5)
wall_seg(24.0, 32.0, 14.5)
# corner turret with corbels and merlons: courses of 8-sided stone rings in three shades
TU = Vector((33.8, WY - 0.4, 0))
TUR, TUH = 4.2, 19.0
NC = 7
for k in range(NC):
    z0 = 0.0 + TUH * k / NC
    r = TUR * (1.06 - 0.06 * k / NC)
    cyl((TU.x, TU.y, z0), r, r * 0.995, TUH / NC - 0.12, 8, R.choices(('stone', 'stone_dark', 'stone_light'), (5, 4, 2))[0],
        rot=(0, 0, 22.5 + (11.25 if k % 2 else 0)), caps=False)
    cyl((TU.x, TU.y, z0 + TUH / NC - 0.12), r - 0.12, r - 0.12, 0.12, 8, 'mortar', rot=(0, 0, 22.5), caps=False)
box((TU.x, TU.y, 0.7), (TUR * 2 + 0.8, TUR * 2 + 0.8, 1.4), 'stone_dark', rot=(0, 0, 8))   # plinth
cyl((TU.x, TU.y, TUH - 0.1), TUR - 0.1, TUR + 0.9, 1.2, 8, 'stone_light', rot=(0, 0, 22.5), caps=False)  # corbel
cyl((TU.x, TU.y, TUH + 1.1), TUR + 0.9, TUR + 0.9, 0.5, 8, moss_up('stone', 0.6), rot=(0, 0, 22.5))      # walk
for k in range(8):                                                                    # merlons
    a = math.radians(22.5 + 45 * k)
    box((TU.x + math.cos(a) * (TUR + 0.45), TU.y + math.sin(a) * (TUR + 0.45), TUH + 1.6 + 1.1),
        (1.0, 2.3, 2.2 + (0.4 if k % 3 == 0 else 0.0)), moss_up('stone_dark' if k % 2 else 'stone', 0.6),
        rot=(0, 0, math.degrees(a)))
for k in (2, 5):                                                                      # arrow slits
    a = math.radians(-90 + (k - 3.5) * 22)
    box((TU.x + math.cos(a) * (TUR - 0.05), TU.y + math.sin(a) * (TUR - 0.05), 6.0 + k * 1.6), (0.5, 0.5, 2.2), 'iron',
        rot=(0, 0, math.degrees(a)))
cyl((TU.x, TU.y, TUH + 1.6), 0.12, 0.12, 6.5, 4, 'wood_dark')                         # pennant
prism([(0, 0), (3.4, -0.7), (0, -1.4)], -0.05, 0.05, 'cloth', M((TU.x, TU.y, TUH + 8.0), (90, 0, -40)))
# rock piles at the feet of the roots that pour down the wall (no bare "posts")
for side in (-1, 1):
    for j in range(2):
        wx = TX + side * (6.5 + 3.0 * j)
        blob((wx + side * 3.9, 12.3, 1.1), (2.3, 1.7, 2.3), 1, 'rock' if j else 'rock_dark', amp=0.3, freq=0.9,
             smooth=False, seed=wx)
# broken left end: tumbled stepped blocks
for i, (x, z, s) in enumerate(((-13.4, 1.2, 2.6), (-13.1, 3.6, 2.3), (-12.8, 5.7, 1.9), (-12.6, 7.4, 1.5),
                                 (-15.0, 0.6, 1.5))):
    box((x, WY + J(0.5), z), (s, s * 1.4, s * 0.95), moss_up('stone_dark', 0.6), rot=(J(4), J(4), J(12)))
for i in range(3):
    box((R.uniform(-10, 30), WY - R.uniform(3, 6), 0.4), (R.uniform(0.8, 1.6),) * 2 + (0.8,), 'stone_dark',
        rot=(J(10), J(10), R.uniform(0, 90)))

# ---------------------------------------------------------------------------------------------------- spiral stair (terrace)

use('stair')
A0 = math.radians(-150)
N_STEPS = 46
Z_TOP = 28.4
DA = math.radians(14.2)
rail_pts = []
STAIR_LANTERN = None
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
        po = c + d * (ro - 0.3)
        pin = trunk_axis(z - 2.8) + d * (trunk_r(z - 2.8) - 0.5)
        beam(po + Vector((0, 0, -0.2)), pin, 0.35, 0.35, 'wood_dark')
        pp = c + d * (ro - 0.25)
        box((pp.x, pp.y, z + 1.6), (0.3, 0.3, 3.0), 'wood_dark', rot=(0, 0, math.degrees(a)))
        rail_pts.append(Vector((pp.x, pp.y, z + 3.0)))
    if i == 33:
        STAIR_LANTERN = (c + d * (ro - 0.25), z + 3.1)
tube(rail_pts, 0.13, 4, 'rope', caps=True, smooth=True)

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


def P2(c, r, a):
    return (c.x + r * math.cos(a), c.y + r * math.sin(a))


for s in range(NS):
    a0, a1 = 2 * math.pi * s / NS, 2 * math.pi * (s + 1) / NS
    ri = trunk_r(PZ) - 0.3
    rmid = ri + 3.8
    zt = PZ + 0.35 + J(0.05)
    outer = [P2(tc, rmid, a0), P2(PC, PR, a0), P2(PC, PR, a1), P2(tc, rmid, a1)]
    prism(outer, zt - 0.7, zt, 'wood_light' if s % 2 else 'wood')
    if s not in HOLE:
        inner = [P2(tc, ri, a0), P2(tc, rmid, a0), P2(tc, rmid, a1), P2(tc, ri, a1)]
        prism(inner, zt - 0.7, zt, 'wood' if s % 2 else 'wood_light')
    a = a0
    po = Vector((*P2(PC, PR - 0.4, a), PZ - 0.7))
    pi_ = Vector((*P2(tc, ri + 0.3, a), PZ - 0.7))
    beam(pi_, po, 0.5, 0.6, 'wood_dark')
    if s % 2 == 0:
        ptr = trunk_axis(PZ - 7) + Vector((math.cos(a), math.sin(a), 0)) * (trunk_r(PZ - 7) - 0.4)
        beam(ptr, po + (pi_ - po) * 0.25, 0.55, 0.55, 'wood_dark')
for s in range(NS):  # rim beam
    a0, a1 = 2 * math.pi * s / NS, 2 * math.pi * (s + 1) / NS
    p0 = Vector((PC.x + PR * math.cos(a0), PC.y + PR * math.sin(a0), PZ - 0.45))
    p1 = Vector((PC.x + PR * math.cos(a1), PC.y + PR * math.sin(a1), PZ - 0.45))
    beam(p0, p1, 0.6, 0.9, 'wood_dark')


def ang_d(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


BRIDGE_A = math.radians(172)
for s in range(NS):  # railing (the falcon and its wings take the front)
    a0, a1 = 2 * math.pi * s / NS, 2 * math.pi * (s + 1) / NS
    mid = (a0 + a1) / 2
    if ang_d(mid, FRONT) < math.radians(34) or ang_d(mid, BRIDGE_A) < math.radians(12):
        continue
    p0 = Vector((PC.x + (PR - 0.4) * math.cos(a0), PC.y + (PR - 0.4) * math.sin(a0), PZ + 0.35))
    p1 = Vector((PC.x + (PR - 0.4) * math.cos(a1), PC.y + (PR - 0.4) * math.sin(a1), PZ + 0.35))
    box((p0.x, p0.y, p0.z + 1.7), (0.45, 0.45, 3.4), 'wood_dark', rot=(0, 0, math.degrees(a0)))
    beam(p0 + Vector((0, 0, 3.3)), p1 + Vector((0, 0, 3.3)), 0.35, 0.3, 'wood')
    beam(p0 + Vector((0, 0, 1.6)), p1 + Vector((0, 0, 1.6)), 0.25, 0.25, 'wood_dark')

# ---------------------------------------------------------------------------------------------------- falcon head

use('falcon')
FS = 3.15                     # carving scale (v3: 1.5x v2): the skull is about 15 studs across
WK = 0.62                     # wing feathers shortened so the span stays about as in v2
fa = math.degrees(FRONT) + 90  # local -Y -> world FRONT
FDIR = Vector((math.cos(FRONT), math.sin(FRONT), 0))
FSIDE = Vector((-FDIR.y, FDIR.x, 0))
HEAD_A = math.radians(-124)   # v5: the approach through the gate sees the beak and one eye in three quarters
FB = Vector((PC.x, PC.y, 0)) + FDIR * (PR + 6.2) + Vector((0, 0, PZ - 2.5))  # v4: 3 studs further out, clear of the leaves
FM = M(FB, (0, 0, math.degrees(HEAD_A) + 90), (FS, FS, FS))
# a cantilever pair under the deck; the v6 boughs that carry the neck are built after the head
for sx in (-1, 1):
    beam(Vector((PC.x, PC.y, PZ - 0.6)) + FDIR * (PR - 5.0) + FSIDE * sx * 2.6,
         FB + FDIR * 1.0 + FSIDE * sx * 2.6 + Vector((0, 0, 0.4)), 1.0, 1.2, 'wood_dark')


def blade(root, d, nrm, ln, w, mat, rise=0.0, sweep=0.0, th=0.1):
    """A curved wing feather with a raised midrib on both faces: rise bends the tip along the width, sweep back."""
    v, f = [], []
    for t, k in ((0.0, 0.55), (0.4, 1.0), (0.78, 0.8)):
        x, z = rise * t * t, -sweep * t * t
        v += [(x - w * k / 2, ln * t, z), (x, ln * t, z + th), (x + w * k / 2, ln * t, z), (x, ln * t, z - th)]
    v.append((rise, ln, -sweep))
    for i in (0, 4):
        f += [(i + q, i + (q + 1) % 4, i + 4 + (q + 1) % 4, i + 4 + q) for q in range(4)]
    f += [(8 + q, 8 + (q + 1) % 4, 12) for q in range(4)] + [(3, 2, 1, 0)]
    add_mesh(v, f, mat, basis_M(root, d, nrm))


def falcon_wings():
    # v6: narrow curved feathers in three overlapping rows, scapulars over the joint with the nape
    for sx in (-1, 1):
        blobM(M((sx * 2.0, 0.7, 3.7), (0, 0, 0), (1.15, 0.9, 0.9)), 1, 'falcon_dark', smooth=False)   # shoulder
        # basis_M gives local +X = d x nrm: down on the +x wing, up on the other one
        for k in range(10):  # flight feathers, the lowest ones longest
            jit = noise.noise(Vector((k * 2.3 + 0.4, sx * 1.7, 0.6)))
            e, b = math.radians(-7 + k * 4.4 + jit * 4), math.radians(4 + k * 4.6)
            ln = (4.75 - k * 0.2) * (1 + jit * 0.28)
            d = Vector((sx * math.cos(e) * math.cos(b), math.sin(b) * math.cos(e), math.sin(e)))
            blade(Vector((sx * 1.9, 0.75 + k * 0.09, 3.15 + k * 0.13)), d, (0, -1, 0.2), ln, 0.74,
                  ('falcon', 'falcon_dark', 'falcon_mid')[k % 3], -sx * 0.55, 0.45, 0.09)
        for k in range(6):  # coverts
            jit = noise.noise(Vector((k * 1.9 + 7.4, sx * 2.1, 0.2)))
            e = math.radians(-9 + k * 9)
            d = Vector((sx * math.cos(e), 0.12 + 0.05 * k, math.sin(e)))
            blade(Vector((sx * 1.85, 0.42 + k * 0.08, 3.2 + k * 0.2)), d, (0, -1, 0.2), 2.75 * (1 + jit * 0.35), 0.86,
                  'falcon_mid' if k % 2 else 'falcon_dark', -sx * 0.3, 0.1, 0.1)
        for k in range(4):  # scapulars: from under the nape feathers out over the shoulder
            d = Vector((sx * 0.9, 0.42 - 0.12 * k, -0.02 - 0.16 * k))
            blade(Vector((sx * (1.35 + 0.08 * k), 0.75 - 0.27 * k, 4.75 - 0.42 * k)), d, (sx * 0.35, -0.75, 0.6),
                  2.5 - 0.12 * k, 1.15, 'falcon' if k % 2 else 'falcon_mid', -sx * 0.1, 0.35, 0.16)


local(falcon_wings, FM)
bmesh.ops.recalc_face_normals(CUR[0].bm, faces=list(CUR[0].bm.faces))

# v5: the head itself, built upright in the carving's own space, then bowed and turned towards the gate
use('head')
BOW = 13.0                    # degrees the skull looks down at the people below


def loft(rings, mat, caps=True, Mx=None):
    n = len(rings[0])
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
             for i in range(len(rings) - 1) for k in range(n)]
    if caps:
        faces += [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return add_mesh([v for r in rings for v in r], faces, mat, Mx)


def feather(root, d, nrm, ln, w, mat, th=0.1):
    """A carved lance-shaped feather with a raised midrib; closed, 10 triangles."""
    v = [(-w * 0.32, 0, 0), (w * 0.32, 0, 0), (w * 0.5, ln * 0.4, 0), (0, ln, 0), (-w * 0.5, ln * 0.4, 0),
         (0, 0, th), (0, ln * 0.4, th * 1.5)]
    f = [(0, 5, 6, 4), (5, 1, 2, 6), (4, 6, 3), (6, 2, 3), (0, 1, 5), (0, 4, 3, 2, 1)]
    add_mesh(v, f, mat, basis_M(root, d, nrm))


# neck and skull: (z, centre y, half width, half depth)
NECK = [(-0.9, 0.35, 0.7, 0.7), (-0.5, 0.35, 1.25, 1.25), (0.1, 0.35, 1.6, 1.6), (1.3, 0.3, 1.7, 1.75), (2.6, 0.2, 1.75, 1.9), (3.9, 0.0, 1.95, 2.3),
        (5.0, -0.2, 2.12, 2.65), (6.0, -0.25, 2.12, 2.7), (6.9, -0.05, 1.75, 2.4), (7.5, 0.25, 1.0, 1.5)]


def neck_at(z):
    for a, b in zip(NECK, NECK[1:]):
        if z <= b[0]:
            t = max(0.0, (z - a[0]) / (b[0] - a[0]))
            return [a[i] + (b[i] - a[i]) * t for i in range(4)]
    return list(NECK[-1])


def on_neck(z, a):
    """Point and outward normal on the neck surface; a = 0 at the nape (+Y), +-pi at the throat."""
    _, cy, rx, ry = neck_at(z)
    p = Vector((rx * math.sin(a), cy + ry * math.cos(a), z))
    _, cy2, rx2, ry2 = neck_at(z + 0.2)
    q = Vector((rx2 * math.sin(a), cy2 + ry2 * math.cos(a), min(z + 0.2, NECK[-1][0])))
    side = Vector((rx * math.cos(a), -ry * math.sin(a), 0)).normalized()
    up = (q - p).normalized()
    return p, up, up.cross(side).normalized() * (1 if up.cross(side).dot(Vector((math.sin(a), math.cos(a), 0))) > 0 else -1)


def eagle_head():
    loft([[(rx * math.sin(2 * math.pi * k / 12), cy + ry * math.cos(2 * math.pi * k / 12), z) for k in range(12)]
          for z, cy, rx, ry in NECK],
         lambda f: 'falcon_mid' if (c := f.calc_center_median()).z > 5.9 else 'falcon_dark' if c.z < 3.0 else 'falcon')
    # nape and neck: long feathers lying flat in overlapping rows, pale on the crown, darker towards the shoulders
    # v6: (z, count, span, length, width, material, length spread); the bottom row is ~25% shorter, its ends uneven
    rows = [(0.75, 12, 180, 1.5, 1.05, 'falcon_dark', 0.25), (1.75, 13, 180, 1.95, 1.05, 'falcon_dark', 0.25),
            (2.75, 12, 180, 2.3, 1.12, 'falcon_dark', 0.2), (3.6, 12, 180, 2.45, 1.12, 'falcon', 0.18),
            (4.7, 10, 128, 2.7, 1.1, 'falcon', 0.12), (5.7, 8, 104, 2.7, 1.05, 'falcon_mid', 0.12),
            (6.6, 7, 90, 2.5, 0.9, 'falcon_mid', 0.12)]
    FR = random.Random(61)
    for i, (z, n, span, ln, w, mat, spread) in enumerate(rows):
        for k in range(n):
            t = (k + 0.5 + (0.5 if i % 2 and span == 180 else 0) + FR.uniform(-0.14, 0.14)) / n * 2 - 1
            a = math.radians(span) * t
            s_ = (1 if (k + i) % 2 else -1) * FR.uniform(0.2, 1.0) if spread > 0.15 else FR.uniform(-1, 1)
            p, up, nr = on_neck(z + FR.uniform(-0.16, 0.16), a)
            tw = up.cross(nr) * FR.uniform(-0.14, 0.14)
            d = (-up + nr * FR.uniform(0.04, 0.16) + tw + Vector((0, 0.10, 0))).normalized()
            feather(p + nr * 0.05, d, nr, ln * (1 + s_ * spread), w * FR.uniform(0.88, 1.12), mat, 0.12)
    # a low crest swept back over the nape
    for x, z, ln, yaw in ((0, 7.3, 3.1, 0), (-0.55, 7.2, 2.7, -9), (0.55, 7.2, 2.7, 9), (-1.05, 6.95, 2.3, -17),
                          (1.05, 6.95, 2.3, 17)):
        a = math.radians(yaw)
        feather((x, 0.3, z), (math.sin(a), math.cos(a), 0.12), (0, 0, 1), ln, 1.0, 'falcon_dark' if x else 'falcon_mid', 0.2)
    # ruff under the beak (30% shorter than v4)
    for k in range(7):
        a = math.radians(180 + (k - 3) * 25)
        p, up, nr = on_neck(3.75 + 0.1 * (k % 2), a)
        feather(p, (-up + nr * 0.33), nr, 1.96, 1.15, 'falcon_mid' if k % 2 else 'falcon', 0.16)
    for sx in (-1, 1):
        # dark mask from the beak's root round the eye, the eye, its pupil and the heavy brow
        c = Vector((sx * 1.72, -1.72, 5.72))
        out = Vector((sx * 0.80, -0.60, -0.02)).normalized()
        E = basis_M(c, Vector((0, 0, 1)), out)        # local X along the face, Y up, Z out of the head
        fwd = -1 if (E.to_3x3() @ Vector((1, 0, 0))).y > 0 else 1
        loft([[(fwd * x * k, y * k, z) for x, y in ((1.45, -0.5), (0.75, 0.75), (-0.5, 0.85), (-1.2, 0.35),
                                                      (-1.0, -0.6), (-0.1, -0.95))] for z, k in ((-0.8, 1.05), (0.22, 0.95))],
             'carved_dark', Mx=E)
        oct_ = [(math.cos(math.pi * (q + 0.5) / 7), math.sin(math.pi * (q + 0.5) / 7)) for q in range(14)]
        # v6: a dark ring (20% of the radius), the amber iris inside it, the pupil, a lid cutting the top of the disc
        loft([[(x * r + fwd * 0.05, y * r - 0.05, z) for x, y in oct_] for z, r in ((0.1, 0.72), (0.36, 0.69))],
             'falcon_dark', Mx=E)
        loft([[(x * r + fwd * 0.05, y * r - 0.05, z) for x, y in oct_] for z, r in ((0.3, 0.56), (0.42, 0.54), (0.52, 0.32))],
             'eye', Mx=E)
        loft([[(x * 0.23 + fwd * 0.13, y * 0.25 - 0.1, z) for x, y in oct_[::2]] for z in (0.4, 0.62)], 'carved_dark', Mx=E)
        loft([[(fwd * x, y0, 0.0), (fwd * x, y0, z), (fwd * x, y0 + 0.5, z + 0.25), (fwd * x, y0 + 0.75, 0.0)]
              for x, y0, z in ((1.05, -0.04, 0.5), (0.1, 0.15, 0.74), (-0.9, 0.28, 0.45))], 'falcon_mid', Mx=E)
        # brow: a thick ridge from the beak's root over the eye to the temple, its front end lowest (a stern look)
        st = [((0.62, -3.05, 5.95), 0.28, 0.3), ((1.4, -2.65, 6.1), 0.47, 0.36), ((2.15, -1.75, 6.5), 0.55, 0.36),
              ((2.27, -0.7, 6.85), 0.38, 0.26), ((2.0, 0.6, 6.95), 0.1, 0.08)]
        loft([[(sx * (x + w), y - w * 0.5, z - h), (sx * (x + w * 0.55), y, z + h), (sx * (x - w * 1.3), y + w, z + h * 0.8),
               (sx * (x - w * 1.3), y + w, z - h)] for (x, y, z), w, h in st], 'falcon_mid')
        # two cheek feathers behind the gape
        feather((sx * 1.55, -2.0, 4.75), (sx * 0.25, 0.75, -0.55), (sx, -0.25, -0.1), 2.3, 1.1, 'falcon_dark', 0.2)
        feather((sx * 1.85, -1.1, 5.1), (sx * 0.12, 0.85, -0.45), (sx, 0, -0.1), 2.2, 1.0, 'falcon_mid', 0.2)
    # the beak: deep, narrow, hooked, pale horn; a brass cere, a dark mouth line and the lower mandible
    up_ = [((-2.0, 6.35), (-2.0, 4.75), 1.12), ((-3.4, 6.5), (-3.4, 4.6), 0.98), ((-4.7, 6.2), (-4.5, 4.5), 0.78),
           ((-5.75, 5.35), (-5.1, 4.25), 0.56), ((-6.25, 4.2), (-5.45, 3.75), 0.34), ((-6.2, 3.45), (-5.75, 3.25), 0.17),
           ((-6.02, 2.8), (-5.97, 2.8), 0.03)]

    def bring(F, K, w, g=0.0):
        F, K = Vector((0, *F)), Vector((0, *K))
        u = (F - K).normalized()
        r = [(0, 1.0), (0.55, 0.88), (1.0, 0.45), (0.8, 0.0), (-0.8, 0.0), (-1.0, 0.45), (-0.55, 0.88)]
        return [K + (F - K) * t + Vector((x * (w + g), 0, 0)) + u * (g * (1 if t > 0.5 else -1)) for x, t in r]
    loft([bring(*q) for q in up_], 'beak')
    loft([bring(up_[0][0], up_[0][1], 1.15, 0.12), bring((-3.15, 6.48), (-2.95, 4.62), 1.0, 0.12)], 'brass')
    for sx in (-1, 1):                                                                  # nostril
        blobM(M((sx * 0.98, -3.45, 5.75), (20, 0, 0), (0.12, 0.3, 0.16)), 1, 'carved_dark', smooth=False)
    loft([[(-w, y, z0), (w, y, z0), (w, y, z1), (-w, y, z1)] for y, z0, z1, w in
          ((-1.8, 4.3, 4.85, 1.12), (-3.4, 4.2, 4.7, 0.86), (-4.75, 4.2, 4.45, 0.5))], 'carved_dark')
    loft([[(-w, y, z1), (-w * 0.6, y, z0), (w * 0.6, y, z0), (w, y, z1)] for y, z0, z1, w in
          ((-1.8, 3.55, 4.42, 1.02), (-3.4, 3.55, 4.3, 0.8), (-4.5, 3.85, 4.26, 0.5), (-5.0, 4.12, 4.24, 0.12))], 'beak')


XF[0] = Matrix()
eagle_head()
_hb = GROUPS['head'].bm


def bowed(co):
    """Carving space -> terrace space: the skull bows, the neck's foot stays."""
    piv = Vector((0, 0.2, 3.6))
    t = 1.0 if co.y < -2.4 else clamp01((co.z - 1.6) / 3.0)  # the beak and the brow bow as one piece
    return FM @ (piv + Matrix.Rotation(math.radians(BOW) * t, 3, 'X') @ (co - piv))


for _v in _hb.verts:
    _v.co = LIFT[0] @ bowed(_v.co)
bmesh.ops.recalc_face_normals(_hb, faces=list(_hb.faces))  # every carved part is a closed body
XF[0] = LIFT[0]

# v6: the neck grows out of the tree: a burl under it and boughs from the trunk that grip its underside and its back
use('tree')
NC = FM @ Vector((0, 0.35, -0.55))
blob(NC + Vector((0, 0, -0.5)), (4.7, 4.7, 2.7), 2, 'bark', amp=0.35, seed=2.0)


def bough(z0, side, ang, reach, r0, r1, turn, sag=0.0):
    """From the trunk at height z0 to the burl's rim, then up the neck at angle ang (0 = nape) to height reach."""
    aim = (FDIR + FSIDE * side).normalized()
    a = math.radians(ang)
    grip = []
    for t in (0.0, 0.3, 0.62, 1.0):
        z = -0.25 + (reach + 0.25) * t
        p, up, nr = on_neck(z, a + 0.16 * math.sin(t * 5 + ang))
        grip.append(bowed(p + nr * (0.34 if t < 1 else 0.12)))
    foot = trunk_axis(z0) + aim * (trunk_r(z0) * 0.35)
    under = NC + (grip[0] - NC) * 0.8 + Vector((0, 0, -2.6))
    out = foot + aim * 5.5 + Vector((0, 0, 1.6))
    mid = out.lerp(under, 0.55) + Vector((0, 0, sag))
    pts = [foot, out, mid, under] + grip
    rr = [r0 * 1.35, r0, r0 * 0.93, r0 * 0.86] + [r0 * 0.86 + (r1 - r0 * 0.86) * t for t in (0.2, 0.5, 0.75, 1.0)]
    fine, fr = [], []
    for i in range(len(pts) - 1):  # Catmull-Rom, two steps per span
        q = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]
        for t in (0.0, 0.5):
            fine.append(q[1] if not t else (q[1] + q[2]) * 0.5625 - (q[0] + q[3]) * 0.0625)
            fr.append(rr[i] + (rr[i + 1] - rr[i]) * t)
    tube(fine + [pts[-1]], fr + [rr[-1]], 7, moss_up('bark', 0.8), bump=0.3, bump_f=0.5)
    twig = [grip[1]]  # a thinner finger splits off and reaches round the neck
    for t, da in ((0.5, 0.3), (0.85, 0.62)):
        p, up, nr = on_neck(reach * t, a + da * turn)
        twig.append(bowed(p + nr * (0.2 if t < 0.8 else 0.08)))
    tube(twig, [r0 * 0.5, r0 * 0.34, 0.12], 5, 'bark')


# the low pair leaves the trunk under the spiral stair, the high pair above a climber's head
bough(PZ - 17, 0.30, 118, 2.5, 1.3, 0.25, 1, -1.0)
bough(PZ - 4.6, 0.45, 62, 3.2, 1.25, 0.25, 1)
bough(PZ - 4.6, -0.40, -50, 3.0, 1.25, 0.25, -1)
bough(PZ - 17.5, -0.30, -122, 2.3, 1.3, 0.25, -1, -1.0)

# navy banners with a brass feather under the wings
use('deck')
for off in (60, 98):
    a = FRONT + math.radians(off)
    p = Vector((PC.x + (PR + 0.1) * math.cos(a), PC.y + (PR + 0.1) * math.sin(a), PZ - 0.2))
    rz = math.degrees(a) + 90
    prism([(-1.4, 0), (1.4, 0), (1.4, -6.5), (0, -5.2), (-1.4, -6.5)], -0.06, 0.06, 'cloth', M(p, (90, 0, rz)))
    box((p.x, p.y, p.z + 0.1), (3.2, 0.25, 0.25), 'wood_dark', rot=(0, 0, rz))
    prism([(-0.4, 0), (0.4, 0), (0.0, 2.2)], -0.1, 0.1, 'brass', M(p, (90, 0, rz)) @ M((0, -4.3, -0.03)))

# ---------------------------------------------------------------------------------------------------- hunters' hut on the deck

use('hut')
HC = Vector((PC.x + 6.0, PC.y + 6.2, PZ + 0.35))
HM = M(HC, (0, 0, 30))
hw, hd, hh = 6.5, 7.0, 4.8
XF[0] = LIFT[0] @ HM
for row in range(5):
    z = 0.5 + row * 0.95
    for (a, b) in (((-hw / 2, -hd / 2), (hw / 2, -hd / 2)), ((hw / 2, -hd / 2), (hw / 2, hd / 2)),
                   ((hw / 2, hd / 2), (-hw / 2, hd / 2)), ((-hw / 2, hd / 2), (-hw / 2, -hd / 2))):
        if row < 3 and a[1] == -hd / 2 and b[1] == -hd / 2:  # door gap
            tube([(a[0] - 0.4, a[1], z), (-0.9, a[1], z)], 0.5, 6, 'wood' if row % 2 else 'wood_dark', smooth=False)
            tube([(0.9, a[1], z), (b[0] + 0.4, b[1], z)], 0.5, 6, 'wood' if row % 2 else 'wood_dark', smooth=False)
            continue
        ax = Vector((*a, z)); bx = Vector((*b, z))
        dd = (bx - ax).normalized()
        tube([ax - dd * 0.45, bx + dd * 0.45], 0.5, 6, 'wood' if (row + (a[0] > 0)) % 2 else 'wood_dark', smooth=False)
box((0, 0, hh / 2), (hw - 0.6, hd - 0.6, hh), 'wood_dark')
box((0, -hd / 2 - 0.1, 1.6), (1.8, 0.3, 3.2), 'glow')                 # open door, warm light inside
box((0, -hd / 2 - 0.25, 3.35), (2.6, 0.4, 0.4), 'wood_dark')
rh = 4.3
for y in (-hd / 2 + 0.1, hd / 2 - 0.1):
    prism([(-hw / 2, 0), (hw / 2, 0), (0, rh)], -0.25, 0.25, 'wood_dark', M((0, y, hh), (90, 0, 0)))
cyl((0, -hd / 2 - 0.15, hh + 1.5), 0.85, 0.85, 0.3, 8, 'glow', rot=(90, 0, 0))
cyl((0, -hd / 2 - 0.05, hh + 1.5), 1.1, 1.1, 0.2, 8, 'wood_light', rot=(90, 0, 0))
L = math.hypot(hw / 2, rh) + 1.0
ang = math.degrees(math.atan2(rh, hw / 2))
for sx in (-1, 1):
    cx = sx * (hw / 4 + 0.15)
    box((cx, 0, hh + rh / 2 + 0.35), (L, hd + 2.0, 0.45), moss_up('roof', 0.85, 'moss'), rot=(0, -sx * ang, 0))
    for k in range(3):
        t = 0.2 + k * 0.28
        px = sx * (hw / 2 + 0.6) * (1 - t)
        pz = hh + rh * t + 0.62
        box((px, 0, pz), (0.5, hd + 2.1, 0.22), 'wood_dark', rot=(0, -sx * ang, 0))
box((0, 0, hh + rh + 0.55), (0.6, hd + 2.3, 0.6), 'wood_dark')
XF[0] = LIFT[0]


def antler(base, side, s, Mx=None, mat='bone'):
    """A stag antler: main beam sweeping out/back/up with 2 tines. side = +-1 (x direction)."""
    b = Vector(base)
    beam_pts = [b]
    for i in range(1, 5):
        t = i / 4
        beam_pts.append(b + Vector((side * s * (0.9 * t + 0.25 * math.sin(t * 3)), s * 0.25 * math.sin(t * 2.5),
                                    s * (1.5 * t - 0.25 * t * t))))
    tube(beam_pts, [s * 0.11 * (1 - 0.6 * i / 4) for i in range(5)], 5, mat, Mx=Mx, smooth=False)
    for k, ln, out in ((1, 0.6, -0.05), (3, 0.5, 0.2)):
        p = beam_pts[k]
        tip = p + Vector((side * s * out, -s * 0.45 * ln, s * ln))
        midp = (p + tip) / 2 + Vector((0, -s * 0.05, s * 0.05))
        tube([p, midp, tip], [s * 0.07, s * 0.05, s * 0.01], 3, mat, Mx=Mx, smooth=False)


for sx in (-1, 1):
    antler((sx * 0.3, -hd / 2 - 0.3, hh + rh + 0.3), sx, 1.6, Mx=HM)

lifted(False)

# front roots: run over the terrace, spill over the retaining wall and spread on the plaza (the tree "stands on its
# roots" above the range); built in plaza coordinates
use('tree')
for ang, spread in ((-100, -1.0), (-80, 0.6), (-60, -1.0)):
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a), 0))
    base = trunk_axis(2.5) + Vector((0, 0, ZT)) + d * trunk_r(2.5) * 0.42
    t_edge = (EY + 0.6 - base.y) / d.y               # distance to just behind the coping
    lip = base + d * t_edge
    pts = [base, base + d * t_edge * 0.35 + Vector((0, 0, 0.6)), base + d * t_edge * 0.7 + Vector((0, 0, -1.0)),
           Vector((lip.x, lip.y, ZT + 0.75)),
           Vector((lip.x + d.x * 1.4, EY - 0.9, ZT + 0.35)),
           Vector((lip.x + d.x * 1.8 + spread * 0.3, EY - 1.15, ZT * 0.55)),
           Vector((lip.x + d.x * 2.0 + spread * 0.6, EY - 1.5, 1.4)),
           Vector((lip.x + d.x * 2.6 + spread, EY - 3.2, 0.15)),
           Vector((lip.x + d.x * 3.4 + spread * 1.6, EY - 5.6, -0.2))]
    rr = [2.0, 1.55, 1.15, 0.95, 0.85, 0.75, 0.65, 0.45, 0.2]
    tube(pts, rr, 6, moss_up('bark_dark', 0.65), bump=0.12)
    # a rock pile where the root comes down the retaining wall: the root reads as gripping stone, not as a post
    blob((pts[6].x + d.x * 0.4, EY - 1.9, 1.3), (2.2, 1.7, 2.1), 1, 'rock_dark' if ang == -80 else 'rock', amp=0.3,
         freq=0.9, smooth=False, seed=ang)

# ---------------------------------------------------------------------------------------------------- rope bridge + watchtower (plaza)

use('tower')
WT = Vector((-27.0, 13.0, 0))   # on the range tier: built from z = 0 and moved down by ZL afterwards
WZ = 30.0 - ZL
leg = 3.4
TOPH = WZ + 4.6
for sx in (-1, 1):
    for sy in (-1, 1):
        tube([WT + Vector((sx * leg * 1.3, sy * leg * 1.3, -0.5)), WT + Vector((sx * leg * 0.82, sy * leg * 0.82, TOPH))],
             [0.6, 0.45], 6, 'wood_dark', smooth=False)
for z0, z1 in ((2.0, 12.0), (13.0, 23.0), (24.0, 32.5)):
    for sx, sy, ax in ((0, -1, 'x'), (0, 1, 'x'), (-1, 0, 'y'), (1, 0, 'y')):
        def lp(z, s):
            k = leg * (1.3 - 0.48 * (z / TOPH))
            if ax == 'x':
                return WT + Vector((s * k, sy * k, z))
            return WT + Vector((sx * k, s * k, z))
        beam(lp(z0, -1), lp(z1, 1), 0.3, 0.3, 'wood')
        beam(lp(z0, 1), lp(z1, -1), 0.3, 0.3, 'wood')
box((WT.x, WT.y, WZ), (7.6, 7.6, 0.6), moss_up('wood', 0.8, 'wood_light'))
for k in range(4):
    a = math.radians(45 + 90 * k)
    box((WT.x + math.cos(a) * 3.0, WT.y + math.sin(a) * 3.0, WZ + 1.6), (0.35, 0.35, 2.6), 'wood_dark')
for sx, sy, w, d in ((0, -1, 7.4, 0.3), (0, 1, 7.4, 0.3), (-1, 0, 0.3, 7.4), (1, 0, 0.3, 7.4)):
    if sx == 1:
        for zz in (WZ + 1.6, WZ + 2.9):
            box((WT.x + 3.6, WT.y - 2.6, zz), (0.3, 2.2, 0.3), 'wood')
            box((WT.x + 3.6, WT.y + 2.6, zz), (0.3, 2.2, 0.3), 'wood')
        continue
    for zz in (WZ + 1.6, WZ + 2.9):
        box((WT.x + sx * 3.6, WT.y + sy * 3.6, zz), (w, d, 0.3), 'wood')
cyl((WT.x, WT.y, TOPH), 5.8, 0.0, 5.2, 4, moss_up('roof', 0.9), rot=(0, 0, 45))
cyl((WT.x, WT.y, TOPH + 4.6), 0.12, 0.12, 2.6, 4, 'wood_dark')
prism([(0, 0), (3.0, -0.6), (0, -1.2)], -0.05, 0.05, 'cloth', M((WT.x, WT.y, TOPH + 7.1), (90, 0, 0)))
lx0, ly0 = WT.x, WT.y - leg * 1.2
for sx in (-0.8, 0.8):
    beam((lx0 + sx, ly0 - 0.6, 0), (lx0 + sx, WT.y - 3.9, WZ), 0.22, 0.22, 'wood')
for k in range(20):
    t = (k + 0.5) / 20
    yy = (ly0 - 0.6) + ((WT.y - 3.9) - (ly0 - 0.6)) * t
    box((lx0, yy, WZ * t), (1.8, 0.18, 0.18), 'wood_light')

bmesh.ops.translate(grp('tower').bm, vec=(0, 0, ZL), verts=list(grp('tower').bm.verts))
TOPH += ZL

use('bridge')
A = Vector((PC.x + (PR - 0.3) * math.cos(BRIDGE_A), PC.y + (PR - 0.3) * math.sin(BRIDGE_A), PZ + ZT + 0.35))
B = Vector((WT.x + 3.8, WT.y, WZ + ZL + 0.3))
NP = 18
dvec = (B - A)
side = Vector((-dvec.y, dvec.x, 0)).normalized()
plank_pts = []
for k in range(NP + 1):
    t = k / NP
    plank_pts.append(A + dvec * t + Vector((0, 0, -2.0 * 4 * t * (1 - t))))
for k in range(NP):
    p = (plank_pts[k] + plank_pts[k + 1]) / 2
    a = math.degrees(math.atan2(dvec.y, dvec.x))
    pitch = -math.degrees(math.atan2(plank_pts[k + 1].z - plank_pts[k].z, (plank_pts[k + 1] - plank_pts[k]).xy.length))
    box((p.x, p.y, p.z), (0.75, 3.0 + J(0.2), 0.18), 'wood_light' if k % 3 else 'wood', rot=(J(3), pitch + J(2), a + J(4)))
for sgn in (-1, 1):
    hand = [plank_pts[k] + side * 1.55 * sgn + Vector((0, 0, 2.8 + 1.1 * 4 * (k / NP) * (1 - k / NP))) for k in range(NP + 1)]
    low = [plank_pts[k] + side * 1.45 * sgn + Vector((0, 0, -0.1)) for k in range(NP + 1)]
    tube(hand[::2], 0.12, 4, 'rope')
    tube(low[::2], 0.1, 4, 'rope')
    for k in range(0, NP + 1, 3):
        beam(low[k], hand[k], 0.08, 0.08, 'rope')

# ---------------------------------------------------------------------------------------------------- archery range (plaza)

use('range')


def hay_bale(loc, rot_z=0.0, s=1.0):
    bm = CUR[0].bm
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=M(loc, (J(2), J(2), rot_z), (3.0 * s, 1.6 * s, 1.4 * s)))
    vs = r['verts']
    edges = list({e for v in vs for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=vs + edges, offset=0.22 * s, segments=1, affect='EDGES')
    fs = faces_of([v for v in bm.verts if (v.co - Vector(loc)).length < 2.2 * s])
    assign([f for f in fs if f.material_index == 0], lambda f: 'hay' if f.normal.z > -0.3 else 'hay_dark')
    boxM(M(loc, (0, 0, rot_z)) @ M((0, 0, 0), (0, 0, 0), (0.12, 1.65 * s, 1.45 * s)), 'rope')


def arrow(tip, direction, ln=2.8, fletch='cream'):
    d = Vector(direction).normalized()
    tip = Vector(tip)
    tail = tip - d * ln
    cyl_between(tip, tail, 0.07, 0.07, 3, 'wood_light')
    q = d.to_track_quat('Z', 'Y')
    for k in range(2):
        Mx = Matrix.LocRotScale(tail + d * 0.45, q, Vector((1, 1, 1))) @ Matrix.Rotation(math.pi / 2 * k, 4, 'Z')
        prism([(-0.02, -0.5), (0.28, -0.6), (0.28, 0.1), (0.0, 0.25)], -0.02, 0.02, fletch,
              Mx @ Matrix.Rotation(math.pi / 2, 4, 'Y'))


# backstop: a short double row of bales against the rocky flank of the terrace
for row in range(2):
    for k in range(4 - row):
        x = -36.0 + k * 3.25 + (1.6 if row else 0) + J(0.2)
        hay_bale((x, 6.0 + J(0.2), 0.7 + row * 1.45), J(5))

TARGETS = [-34.0, -28.8, -23.6]
for i, x in enumerate(TARGETS):
    c = Vector((x, 3.2, 3.6))
    Tm = M(c, (90 + 10, 0, J(6)))
    XF[0] = Tm
    tube([(0, 0, -0.5), (0, 0, 0.45)], [2.5, 2.5], 14, 'hay', caps=True, smooth=False)
    for k, (rr, mat) in enumerate(((2.25, 'cream'), (1.7, 'tgt_black'), (1.15, 'ochre'), (0.5, 'tgt_red'))):
        add_mesh([(rr * math.cos(2 * math.pi * q / 14), rr * math.sin(2 * math.pi * q / 14), 0.47 + k * 0.03)
                  for q in range(14)], [tuple(range(14))], mat)
    XF[0] = Matrix()
    for lx, ly in ((-1.8, 0.4), (1.8, 0.4), (0.0, -2.2)):
        tube([c + Vector((lx * 0.4, 0.6, 1.2)), c + Vector((lx, 1.0 + (2.0 if ly < 0 else 0), -3.7))], [0.18, 0.2], 4,
             'wood_dark', smooth=False)
    front = (Tm.to_3x3() @ Vector((0, 0, 1))).normalized()
    for j in range(3 if i == 1 else 2):
        off = Vector((R.uniform(-1.3, 1.3), 0, R.uniform(-1.2, 1.2)))
        if j == 0:
            off = Vector((R.uniform(-0.3, 0.3), 0, R.uniform(-0.3, 0.3)))
        arrow(c + off + front * 0.3, -front + Vector((J(0.15), 0, J(0.1))), fletch='cloth' if (i + j) % 2 else 'cream')
for k in range(3):  # v4: keep the random stream, the stray arrows in the backstop are dropped (budget)
    Vector((R.uniform(-36, -26), 5.0, R.uniform(0.6, 2.6))), (J(0.2), 1, J(0.1))
for k in range(2):
    arrow(Vector((R.uniform(-30, -16), R.uniform(-4, 1), 0.0)), (J(0.4), 0.6, -1))

SL = -14.0  # shooting line: log on stumps, a quiver barrel
tube([(-35, SL, 1.2), (-24, SL + 0.3, 1.25), (-13.2, SL, 1.2)], 0.45, 6, 'wood', smooth=False)
for x in (-34, -24, -14):
    cyl((x, SL, 0), 0.8, 0.7, 1.0, 7, moss_up('wood_dark', 0.5, 'wood_light'))
for x in (-27.5,):
    cyl((x, SL - 1.8, 0), 0.75, 0.85, 1.6, 8, 'wood_dark')
    for k in range(5):
        a = k * 1.25
        tip = Vector((x + math.cos(a) * 0.4, SL - 1.8 + math.sin(a) * 0.4, 0.4))
        cyl_between(tip, tip + Vector((J(0.25), J(0.25), 2.7)), 0.06, 0.06, 3, 'wood_light')
        prism([(-0.15, 0), (0.15, 0), (0.15, 0.6), (-0.15, 0.6)], -0.02, 0.02, 'cream' if k % 2 else 'cloth',
              M(tip + Vector((0, 0, 2.2)), (90, 0, k * 40)))

BR = Vector((-14.0, -8.5, 0))  # bow rack (A-frame)
for sx in (-2.2, 2.2):
    beam(BR + Vector((sx, -0.9, 0)), BR + Vector((sx, 0, 3.4)), 0.3, 0.3, 'wood_dark')
    beam(BR + Vector((sx, 0.9, 0)), BR + Vector((sx, 0, 3.4)), 0.3, 0.3, 'wood_dark')
beam(BR + Vector((-2.6, 0, 3.3)), BR + Vector((2.6, 0, 3.3)), 0.32, 0.32, 'wood')
beam(BR + Vector((-2.4, -0.6, 0.6)), BR + Vector((2.4, -0.6, 0.6)), 0.22, 0.22, 'wood')
for k in range(4):
    x = -1.6 + k * 1.05
    bp = [BR + Vector((x, -0.6 - 0.55 * math.sin(j / 6 * math.pi) - 0.08, 0.6 + j / 6 * 3.1)) for j in range(7)]
    tube(bp, [0.09, 0.12, 0.15, 0.17, 0.15, 0.12, 0.09], 4, 'wood_light' if k % 2 else 'wood')
    beam(bp[0] + Vector((0, 0.04, 0)), bp[-1] + Vector((0, 0.04, 0)), 0.03, 0.03, 'cream')

# the whole range stands on the lower tier
bmesh.ops.translate(grp('range').bm, vec=(0, 0, ZL), verts=list(grp('range').bm.verts))

# ---------------------------------------------------------------------------------------------------- hunting course (v4)
# "Tor Lowiecki": plank silhouettes of a boar, a stag and a wolf staked on the west slope below the range (shot from
# the range fence) and a round target on a tripod on the range (v5).

use('hunt')
BOAR = [(-2.5, 0.9), (-2.4, 2.0), (-1.6, 2.7), (-0.7, 3.0), (-0.3, 3.4), (0.1, 3.0), (0.5, 3.35), (0.9, 2.95),
        (1.5, 2.6), (2.3, 2.0), (3.3, 1.2), (3.3, 0.8), (2.7, 0.85), (2.5, 0.5), (2.3, 0.9), (1.8, 1.0),
        (1.6, 0.0), (1.1, 0.0), (1.0, 0.8), (-1.2, 0.8), (-1.4, 0.0), (-1.9, 0.0), (-2.1, 0.9)]
STAG = [(-2.4, 2.0), (-2.6, 3.0), (-2.2, 3.3), (1.3, 3.4), (1.8, 4.7), (1.9, 5.6), (2.5, 5.5), (3.1, 5.0), (2.5, 4.5),
        (2.4, 3.6), (1.9, 2.4), (1.7, 0.0), (1.2, 0.0), (1.1, 2.0), (-1.3, 2.0), (-1.5, 0.0), (-2.0, 0.0)]
ANTLER = [(1.95, 5.5), (1.4, 7.3), (1.75, 7.4), (2.05, 6.4), (2.7, 7.2), (3.0, 7.0), (2.4, 5.6)]
WOLF = [(-2.4, 1.7), (-3.3, 2.2), (-3.2, 2.5), (-2.3, 2.3), (-2.1, 2.7), (0.8, 2.9), (1.5, 3.5), (1.7, 4.2), (2.0, 3.7),
        (3.0, 3.2), (3.0, 2.8), (2.0, 2.5), (1.8, 1.6), (1.6, 0.0), (1.1, 0.0), (1.0, 1.6), (-1.6, 1.6), (-1.8, 0.0),
        (-2.3, 0.0)]


def ring(Mx, u, v, r, n, mat, off):
    add_mesh([(off, u + r * math.cos(2 * math.pi * q / n), v + r * math.sin(2 * math.pi * q / n)) for q in range(n)],
             [tuple(range(n)) if off > 0 else tuple(reversed(range(n)))], mat, Mx)


for k, (poly, mat, y, sc_, mark) in enumerate(((BOAR, 'wood_light', -19.0, 1.75, (0.2, 1.9)),
                                               (STAG, 'hide_pale', -7.0, 1.6, (0.0, 2.7)),
                                               (WOLF, 'wood_light', 5.0, 1.7, (0.0, 2.2)))):
    x = -46.0 + (0.8 if k == 1 else 0.0)
    gz = H(x, y) - 0.25
    Mx = M((x, y, gz), (0, 0, R.uniform(-8, 8)), (1, sc_, sc_))
    prism(poly, -0.18, 0.18, mat, Mx @ M((0, 0, 0), (90, 0, 90)))
    if poly is STAG:
        prism(ANTLER, -0.12, 0.12, 'bone', Mx @ M((0, 0, 0), (90, 0, 90)))
    # dark batten nailed across the planks on the back and a brace into the slope
    slab(Mx @ Vector((-0.3, mark[0], mark[1] + 0.2)), (0.2, 4.0, 0.35), 'wood_dark', omit='+x')
    beam(Mx @ Vector((-0.3, mark[0], mark[1])), Mx @ Vector((-2.6, mark[0], -0.3)), 0.25, 0.25, 'wood_dark')
    # painted kill zone on both faces: ochre ring, rust centre
    for off in (0.2, -0.2):
        ring(Mx, mark[0], mark[1], 0.75, 8, 'ochre', off)
        ring(Mx, mark[0], mark[1], 0.32, 6, 'tgt_red', off * 1.1)
    if k != 1:
        arrow(Mx @ Vector((-0.1, mark[0] + 0.3, mark[1] - 0.2)), (-1, 0.15, 0.05), fletch='cloth' if k else 'cream')

# v5: the round target stands on a tripod: two front legs and a prop behind, lashed at the top, on a low ledge
PG = Vector((-36.0, -3.0, ZL))
APEX = PG + Vector((0, 0.55, 5.4))
for foot in ((-1.9, -0.75, -0.15), (1.9, -0.75, -0.15), (0, 3.0, -0.15)):
    f_ = PG + Vector(foot)
    cyl_between(f_, APEX + (APEX - f_).normalized() * 0.55, 0.24, 0.17, 6, 'wood_dark')
beam(PG + Vector((-1.95, -0.72, 1.05)), PG + Vector((1.95, -0.72, 1.05)), 0.5, 0.28, 'wood')      # ledge
cyl_between(APEX + Vector((0, 0, -0.35)), APEX + Vector((0, 0, 0.1)), 0.42, 0.36, 7, 'rope')       # lashing
PT = PG + Vector((0, -0.62, 2.85))
Tm = M(PT, (90 - 13, 0, 0))
XF[0] = Tm
tube([(0, 0, -0.25), (0, 0, 0.27)], [1.7, 1.7], 12, 'hay', smooth=False)
for k, (rr, mat) in enumerate(((1.6, 'cream'), (1.1, 'ochre'), (0.48, 'tgt_red'))):
    add_mesh([(rr * math.cos(2 * math.pi * q / 12), rr * math.sin(2 * math.pi * q / 12), 0.29 + k * 0.03)
              for q in range(12)], [tuple(range(12))], mat)
XF[0] = Matrix()
arrow(PT + Vector((0.35, -0.3, 0.3)), (-0.1, 1, -0.12), fletch='cloth')

# ---------------------------------------------------------------------------------------------------- vendor counter (plaza, at the foot of the terrace)

use('vendor')
VC = Vector((25.0, -5.0, 0))
box((VC.x, VC.y, 1.6), (9.0, 2.4, 3.2), 'wood_dark')
box((VC.x, VC.y - 0.15, 3.35), (9.6, 2.9, 0.3), 'wood_light')
for k in range(5):
    box((VC.x - 3.6 + k * 1.8, VC.y - 1.25, 1.55), (1.6, 0.18, 2.9 + J(0.15)), 'wood' if k % 2 else 'wood_dark',
        rot=(0, J(1.5), 0))
prism([(-1.4, -1.0), (-0.9, -1.3), (0.9, -1.2), (1.5, -0.8), (1.2, 0.9), (0.4, 1.2), (-0.8, 1.1), (-1.5, 0.6)],
      -0.04, 0.04, 'hide_pale', M((VC.x, VC.y - 1.4, 1.8), (90, 0, 0)))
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
for k, x in enumerate((-3.2, -2.2)):
    cyl((VC.x + x, VC.y, 3.5), 0.38, 0.45, 1.8, 7, 'hide_dark', rot=(J(8), J(8), 0))
    for j in range(3):
        tip = Vector((VC.x + x + J(0.15), VC.y + J(0.15), 4.2))
        cyl_between(tip, tip + Vector((J(0.2), J(0.2), 1.4)), 0.05, 0.05, 3, 'wood_light')
        prism([(-0.12, 0), (0.12, 0), (0.12, 0.45), (-0.12, 0.45)], -0.02, 0.02, 'cloth' if j % 2 else 'cream',
              M(tip + Vector((0, 0, 1.1)), (90, 0, j * 45)))
for k, x in enumerate((0.0, 1.3)):
    cyl((VC.x + x - 0.6, VC.y + 0.3, 4.0), 0.5, 0.5, 1.2, 7, 'hide' if k else 'hide_pale', rot=(0, 90, J(10)))
blobM(M((VC.x + 3.3, VC.y + 0.2, 3.9), (0, 0, 30), (0.9, 0.35, 0.35)), 1, 'cream')
bp = [Vector((VC.x - 4.2 + 8.4 * j / 6, VC.y + 2.3, 5.0 + 0.9 * math.sin(j / 6 * math.pi))) for j in range(7)]
tube(bp, [0.1, 0.13, 0.16, 0.18, 0.16, 0.13, 0.1], 4, 'wood_light')
beam(bp[0], bp[-1], 0.03, 0.03, 'cream')
DF = Vector((VC.x + 7.0, VC.y + 0.5, 0))  # drying frame with a stretched hide
for sx in (-1.6, 1.6):
    beam(DF + Vector((sx, 0, 0)), DF + Vector((sx * 0.9, 0, 5.4)), 0.25, 0.25, 'wood_dark')
beam(DF + Vector((-1.8, 0, 5.0)), DF + Vector((1.8, 0, 5.0)), 0.22, 0.22, 'wood_dark')
beam(DF + Vector((-1.9, 0, 1.2)), DF + Vector((1.9, 0, 1.2)), 0.22, 0.22, 'wood_dark')
prism([(-1.1, 1.4), (-0.6, 1.1), (0.6, 1.1), (1.1, 1.4), (1.0, 3.6), (0.4, 3.9), (-0.4, 3.9), (-1.0, 3.6)],
      -0.04, 0.04, 'hide', M(DF + Vector((0, -0.05, 0)), (90, 0, 0)))
for (x, y, s) in ((VC.x - 6.2, VC.y + 0.5, 1.0), (VC.x - 6.9, VC.y + 2.3, 0.9)):
    cyl((x, y, 0), 0.85 * s, 0.85 * s, 2.0 * s, 9, moss_up('wood', 0.6, 'wood_dark'))
    for zz in (0.3, 1.6):
        cyl((x, y, zz * s), 0.9 * s, 0.9 * s, 0.15, 9, 'iron')
box((VC.x + 5.6, VC.y - 2.2, 0.7), (1.6, 1.4, 1.4), 'wood_light', rot=(0, 0, 12))
box((VC.x + 5.8, VC.y - 2.2, 1.8), (1.2, 1.1, 0.8), 'wood', rot=(0, 0, -8))

# ---------------------------------------------------------------------------------------------------- antler gate (entrance)

use('gate')
GZ = Vector((0.0, -27.0, 0))
for sx in (-1, 1):
    px = GZ.x + sx * 6.0
    tube([(px, GZ.y, -0.5), (px + sx * 0.1, GZ.y, 6), (px, GZ.y, 11.0)], [1.0, 0.85, 0.75], 8,
         moss_up('wood_dark', 0.6), smooth=True, bump=0.08)
    cyl((px, GZ.y, 11.0), 0.95, 0.4, 1.2, 8, 'wood_dark', smooth=True)
    for k, z in enumerate((4.5, 8.0)):  # antlers on the posts, pointing outwards
        antler((px + sx * 0.7, GZ.y - 0.2, z), sx, 1.8 - k * 0.2)
    cyl((px, GZ.y, 0), 1.6, 1.3, 1.1, 8, 'stone_dark')
for dz in (0.0, 0.9):  # lintel: two curved logs
    pts = [Vector((GZ.x + 6.6 * (2 * t - 1), GZ.y + J(0.05), 10.2 + dz + 1.6 * math.sin(t * math.pi))) for t in
           [i / 6 for i in range(7)]]
    tube(pts, 0.55 - dz * 0.15, 7, 'wood' if dz else 'wood_dark')
for sx in (-1, 1):  # crown of great antlers
    antler((GZ.x + sx * 0.8, GZ.y, 12.4), sx, 3.7)
    antler((GZ.x + sx * 3.8, GZ.y + 0.1, 11.8), sx, 2.6)
cyl((GZ.x, GZ.y - 0.6, 12.0), 1.5, 1.5, 0.5, 10, 'wood_light', rot=(90, 0, 0), smooth=False)
blobM(M((GZ.x, GZ.y - 0.95, 12.1), (0, 0, 0), (0.6, 0.4, 0.8)), 1, 'brass', smooth=False)
for sx in (-1.6, 1.6):  # hanging sign: bow and arrow
    beam((GZ.x + sx, GZ.y, 10.0), (GZ.x + sx, GZ.y, 8.6), 0.06, 0.06, 'rope')
box((GZ.x, GZ.y, 8.0), (4.4, 0.3, 1.3), 'wood_light')
bp = [Vector((GZ.x - 1.5 + 3.0 * j / 6, GZ.y - 0.2, 8.0 + 0.45 * math.sin(j / 6 * math.pi) - 0.2)) for j in range(7)]
tube(bp, 0.07, 4, 'brass')
beam((GZ.x - 1.7, GZ.y - 0.2, 7.9), (GZ.x + 1.7, GZ.y - 0.2, 7.9), 0.08, 0.08, 'brass')
for x0, y0, x1, y1, z0 in ((-38.5, -22, -38.5, 17, ZL), (39, -24, 39, -1, 0.0)):  # low log fences on the tier edges
    p0, p1 = Vector((x0, y0, z0)), Vector((x1, y1, z0))
    n = max(2, int((p1 - p0).length / 4.5))
    posts = [p0 + (p1 - p0) * (k / n) for k in range(n + 1)]
    for p in posts:
        cyl((p.x + J(0.2), p.y + J(0.2), p.z - 0.3), 0.32, 0.26, 3.6 + J(0.3), 5, 'wood_dark', rot=(J(3), J(3), 0))
    for zz in (1.4, 2.8):
        tube([p + Vector((0, 0, zz + J(0.1))) for p in (posts[0], posts[len(posts) // 2], posts[-1])], 0.17, 4, 'wood')

# ---------------------------------------------------------------------------------------------------- warm lanterns

use('lanterns')
LANTERNS = []


def lantern(top, hang=0.0):
    """Iron cage with a warm glowing core (#FFB35C); top = hook point."""
    t = Vector(top)
    if hang:
        beam(t, t - Vector((0, 0, hang)), 0.05, 0.05, 'iron')
        t = t - Vector((0, 0, hang))
    cyl(t - Vector((0, 0, 0.55)), 0.65, 0.12, 0.55, 4, 'iron', rot=(0, 0, 45), caps=False)
    slab(t - Vector((0, 0, 1.2)), (0.62, 0.62, 1.0), 'glow', omit='+z')
    for sx in (-1, 1):
        slab(t + Vector((sx * 0.34, sx * 0.34, -1.2)), (0.1, 0.1, 1.15), 'iron', omit=('+z', '-z'))
    slab(t - Vector((0, 0, 1.78)), (0.82, 0.82, 0.16), 'iron', omit='+z')
    LANTERNS.append(XF[0] @ (t - Vector((0, 0, 1.2))))


def lantern_post(x, y, h=5.0, z0=0.0):
    beam((x, y, z0), (x, y, z0 + h), 0.32, 0.32, 'wood_dark')
    beam((x, y, z0 + h - 0.3), (x + 1.2, y, z0 + h - 0.3), 0.22, 0.22, 'wood_dark')
    lantern((x + 1.1, y, z0 + h - 0.4), hang=0.3)


# order = priority for the <= 6 in-game PointLights
for sx in (-1, 1):                                                 # gate
    lantern((GZ.x + sx * 4.6, GZ.y - 0.3, 10.8), hang=1.2)
lantern((VC.x - 4.8, VC.y - 2.7, 6.0), hang=0.6)                   # counter
lantern_post(SXC - SW / 2 - 2.2, EY - N_TS * RUN - 0.5)            # foot of the terrace stair
lantern_post(-21.0, -16.5, z0=ZL)                                  # shooting line
lifted(True)
lantern((STAIR_LANTERN[0].x, STAIR_LANTERN[0].y, STAIR_LANTERN[1]), hang=0.2)   # spiral stair
for s in (5, 12):                                                  # under the deck rim
    a = 2 * math.pi * s / NS
    lantern((PC.x + PR * math.cos(a), PC.y + PR * math.sin(a), PZ - 0.9), hang=1.0)
lantern(CANOPY[1] + Vector((0, 0, -1.5)), hang=2.4)                # in the crown
lifted(False)
lantern((VC.x + 4.8, VC.y - 2.7, 6.0), hang=0.6)
lantern((WT.x + 3.0, WT.y - 3.0, TOPH - 0.2), hang=0.8)            # watchtower (TOPH already moved down)
lantern(plank_pts[NP // 2] + side * 1.55 + Vector((0, 0, 2.9)), hang=0.4)  # bridge

# ---------------------------------------------------------------------------------------------------- objects

ZONES = {'tree': 'drzewo', 'leaves': 'drzewo', 'stair': 'drzewo', 'deck': 'drzewo', 'falcon': 'sokol', 'head': 'sokol',
         'hut': 'drzewo', 'bridge': 'drzewo', 'base': 'taras', 'ground': 'teren', 'wall': 'taras', 'tower': 'plac', 'range': 'plac',
         'vendor': 'plac', 'gate': 'plac', 'lanterns': 'plac', 'hunt': 'tor'}


def build_objects():
    """One mesh per (zone, material): every MeshPart in Roblox carries exactly one material and colour."""
    merged = {}
    for name, g in GROUPS.items():
        z = ZONES[name]
        if z not in merged:
            merged[z] = bmesh.new()
        me = bpy.data.meshes.new('tmp')
        g.bm.to_mesh(me)
        merged[z].from_mesh(me)
        bpy.data.meshes.remove(me)
    objs = []
    for z, bm in merged.items():
        used = sorted({f.material_index for f in bm.faces})
        for mi in used:
            b2 = bm.copy()
            bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != mi], context='FACES')
            bmesh.ops.delete(b2, geom=[v for v in b2.verts if not v.link_faces], context='VERTS')
            for f in b2.faces:
                f.material_index = 0
            key = MAT_ORDER[mi]
            nm = 'strzelnica_%s_%s__%s' % (z, key, MATDEFS[key][4])
            me = bpy.data.meshes.new(nm)
            b2.normal_update()
            b2.to_mesh(me)
            b2.free()
            me.materials.append(MATS[key])
            ob = bpy.data.objects.new(nm, me)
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
grp_tris = {}
for name, g in GROUPS.items():
    me = bpy.data.meshes.new('cnt')
    g.bm.to_mesh(me)
    me.calc_loop_triangles()
    grp_tris[name] = len(me.loop_triangles)
    bpy.data.meshes.remove(me)
print('TRIANGLES', total, 'meshes', len(OBJS))
print('GROUPS', grp_tris)
mins = Vector((1e9,) * 3)
maxs = Vector((-1e9,) * 3)
for o in OBJS:
    for v in o.data.vertices:
        mins = Vector(map(min, mins, v.co))
        maxs = Vector(map(max, maxs, v.co))
print('BOUNDS', tuple(round(c, 1) for c in mins), tuple(round(c, 1) for c in maxs))
print('LANTERNS', [tuple(round(c, 1) for c in p) for p in LANTERNS[:6]])

if not SHOT:
    for o in OBJS:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VER + '.glb'), export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)
    print('EXPORTED', os.path.join(HERE, VER + '.glb'))
    sys.exit(0)

# ---------------------------------------------------------------------------------------------------- render (style C dusk)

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
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.resolution_percentage = int(argv[argv.index('--pct') + 1]) if '--pct' in argv else 100
sc.view_settings.view_transform = 'Standard'  # AgX washes the Neon out to white
try:
    sc.view_settings.look = 'None'
except Exception:
    pass
sc.view_settings.exposure = 0.35 
sc.render.filepath = OUT or os.path.join(HERE, '%s_%d.png' % (VER, SHOT))

world = bpy.data.worlds.new('w')
sc.world = world
try:
    world.use_nodes = True
except Exception:
    pass
nt = world.node_tree
bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
CAM1 = (5.0, -78.0)            # shot 1: on the path below the antler gate
SUN_ELEV, SUN_AZ = 7.0, 200.0  # low weak evening sun from the south-west (front-left)


def flat_mat(name, hx, rough=0.95, emit=0.0):
    return make_mat(name, hx, rough, 0, emit)


if True:
    # navy gradient sky: #1A2236 overhead -> #3A4A6A at the horizon, a faint warm band where the sun sets
    tco = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tco.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*hexc('#3A4A6A'), 1)
    cr.elements[1].position = 0.45
    cr.elements[1].color = (*hexc('#1A2236'), 1)
    e = cr.elements.new(0.05)
    e.color = (*hexc('#3A4A6A'), 1)
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0

    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 1.6
    sun.color = (1.0, 170 / 255, 120 / 255)
    sun.angle = math.radians(3.0)
    so = bpy.data.objects.new('sun', sun)
    sc.collection.objects.link(so)
    d = Vector((math.cos(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_ELEV)),
                math.sin(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_ELEV)), math.sin(math.radians(SUN_ELEV))))
    so.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    # cool sky fill from above (the dusk ambient 95,105,130)
    fill = bpy.data.lights.new('fill', 'SUN')
    fill.energy = 0.35
    fill.color = (95 / 255 * 1.9, 105 / 255 * 1.9, 130 / 255 * 1.9)
    fo = bpy.data.objects.new('fill', fill)
    fo.rotation_euler = (math.radians(25), math.radians(-20), 0)
    sc.collection.objects.link(fo)

    # render-only land around the model terrain: the same height function, then hills further out
    def H_far(x, y):
        h = H(x, y)
        r = max(0.0, max(TEXT[0] - x, x - TEXT[1], TEXT[2] - y, y - TEXT[3]))
        return h + min(1.0, r / 40.0) * (9.0 * noise.noise(Vector((x * 0.011, y * 0.011, 3.1))) + 0.04 * r)

    gm = bpy.data.meshes.new('ground')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=90, y_segments=90, size=420)
    for v in bm.verts:
        v.co.z = H_far(v.co.x, v.co.y) - 0.25
    inner = [f for f in bm.faces if all(TEXT[0] + 1 < v.co.x < TEXT[1] - 1 and TEXT[2] + 1 < v.co.y < TEXT[3] - 1
                                         for v in f.verts)]
    bmesh.ops.delete(bm, geom=inner, context='FACES')
    bm.to_mesh(gm)
    go = bpy.data.objects.new('ground', gm)
    sc.collection.objects.link(go)
    gm.materials.append(flat_mat('grass_r', '#557A45'))
    # a trodden path from the gate down the slope to the south
    dm = bpy.data.meshes.new('path')
    bm = bmesh.new()
    rows = []
    for k in range(16):
        y = PSY - 0.95 * NGS - 0.6 - k * 5.0  # v4: starts at the foot of the gate steps
        x = 1.5 * math.sin(k * 0.5)
        rows.append([bm.verts.new((x + sx * (4.5 + 0.08 * k), y, H_far(x + sx * 4.5, y) + 0.08)) for sx in (-1, 1)])
    for k in range(15):
        bm.faces.new((rows[k][0], rows[k][1], rows[k + 1][1], rows[k + 1][0]))
    bm.to_mesh(dm)
    do = bpy.data.objects.new('path', dm)
    sc.collection.objects.link(do)
    dm.materials.append(flat_mat('earth_r', '#5F5242'))
    # tall grass: tufts of thin blades on the slopes (render only)
    tm = bpy.data.meshes.new('tufts')
    bm = bmesh.new()
    TR = random.Random(11)
    n_t = 0
    while n_t < 1400:
        x, y = TR.uniform(-110, 115), TR.uniform(-110, 110)
        if on_platform(x, y) or (-18.5 < x < 39.5 and 1 < y < 27) or (abs(x) < 7 and y < -29):
            continue
        if math.hypot(x, y) > 120 or math.hypot(x - CAM1[0], y - CAM1[1]) < 14:
            continue
        z = H_far(x, y) - 0.1
        n_t += 1
        for b in range(6):
            a = TR.uniform(0, 2 * math.pi)
            hgt = TR.uniform(1.3, 2.8)
            lean = Vector((math.cos(a), math.sin(a), 0)) * TR.uniform(0.3, 0.9)
            base = Vector((x + math.cos(a) * 0.35, y + math.sin(a) * 0.35, z))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.16
            f = bm.faces.new((bm.verts.new(base - side), bm.verts.new(base + side),
                              bm.verts.new(base + lean + Vector((0, 0, hgt)))))
            f.material_index = b % 2
    bm.to_mesh(tm)
    to = bpy.data.objects.new('tufts', tm)
    sc.collection.objects.link(to)
    tm.materials.append(flat_mat('tuft_a', '#557A45'))
    tm.materials.append(flat_mat('tuft_b', '#6B8A4E'))

    # distant snowy peaks (aerial perspective baked into a bluish rock colour) and a few pines
    pk = flat_mat('peak', '#3E4862')
    snow = flat_mat('snow', '#9FAECB')
    pine = flat_mat('pine', '#203C2A')
    for i, (ang, dist, hgt, rad) in enumerate(((60, 520, 330, 210), (88, 600, 420, 250), (115, 480, 300, 190),
                                               (140, 560, 380, 230), (35, 620, 360, 240), (165, 520, 260, 200),
                                               (10, 560, 280, 200))):
        a = math.radians(ang)
        c = Vector((math.cos(a) * dist * 1.7, math.sin(a) * dist * 1.7, -10))
        hgt, rad = hgt * 1.25, rad * 1.5
        for part, (z0, r0, z1, r1, mat) in enumerate(((0, rad, hgt * 0.62, rad * 0.38, pk),
                                                      (hgt * 0.62, rad * 0.38, hgt, 0.0, snow))):
            me = bpy.data.meshes.new('peak')
            b = bmesh.new()
            n = 9
            ring0 = [b.verts.new(c + Vector((math.cos(2 * math.pi * k / n + i) * r0 * (0.8 + 0.4 * ((k * 7 + i) % 5) / 4),
                                             math.sin(2 * math.pi * k / n + i) * r0, z0))) for k in range(n)]
            if r1 > 0:
                ring1 = [b.verts.new(c + Vector((math.cos(2 * math.pi * k / n + i) * r1 * (0.8 + 0.4 * ((k * 7 + i) % 5) / 4),
                                                 math.sin(2 * math.pi * k / n + i) * r1, z1))) for k in range(n)]
                for k in range(n):
                    b.faces.new((ring0[k], ring0[(k + 1) % n], ring1[(k + 1) % n], ring1[k]))
            else:
                apex = b.verts.new(c + Vector((r0 * 0.1, 0, z1)))
                for k in range(n):
                    b.faces.new((ring0[k], ring0[(k + 1) % n], apex))
            b.to_mesh(me)
            me.materials.append(mat)
            ob = bpy.data.objects.new('peak', me)
            sc.collection.objects.link(ob)
    PR_ = random.Random(5)
    for k in range(26):
        a = PR_.uniform(math.radians(20), math.radians(170))
        dist = PR_.uniform(62, 120)
        x, y = 2 + math.cos(a) * dist, 4 + math.sin(a) * dist
        gz = H_far(x, y) - 0.3
        h = PR_.uniform(16, 28)
        for tier in range(3):
            me = bpy.data.meshes.new('pine')
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - tier * 0.06), radius2=0.0,
                                  depth=h * 0.5, matrix=M((x, y, gz + h * (0.3 + tier * 0.22))))
            b.to_mesh(me)
            me.materials.append(pine)
            ob = bpy.data.objects.new('pine', me)
            sc.collection.objects.link(ob)

    # warm point lights at the first six lanterns (as in game: <= 6, 255,186,110)
    for p in LANTERNS[:6]:
        l = bpy.data.lights.new('lamp', 'POINT')
        l.energy = 600
        l.color = (1.0, 186 / 255, 110 / 255)
        l.shadow_soft_size = 0.4
        lo = bpy.data.objects.new('lamp', l)
        lo.location = p
        sc.collection.objects.link(lo)
    for p in []:  # v4: only the 6 in-game PointLights; the other lanterns glow by Neon alone
        l = bpy.data.lights.new('lamp', 'POINT')
        l.energy = 250
        l.color = (1.0, 186 / 255, 110 / 255)
        l.shadow_soft_size = 0.4
        lo = bpy.data.objects.new('lamp', l)
        lo.location = p
        sc.collection.objects.link(lo)

cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_end = 3000
if SHOT == 1:     # the player's eyes (6 studs) on the path up to the antler gate
    cam.location = (5.0, -78.0, H(5.0, -78.0) + 6.0)
    target = Vector((2.0, 0.0, 29.0))
    cam_d.lens = 24
elif SHOT == 2:   # game camera, ~35 degrees down, further away
    cam.location = (-26.0, -112.0, 88.0)
    target = Vector((0.0, -4.0, 24.0))
    cam_d.lens = 31
elif SHOT == 3:   # close-up of the head from the gate's side
    cam.location = (3.0, -62.0, 34.0)
    target = FB + Vector((1.5, 0.0, ZT + 9.5))
    cam_d.lens = 38
else:             # the tripod target on the range
    cam.location = (-29.0, -17.5, ZL + 6.0)
    target = PG + Vector((0.5, 0, 2.6))
    cam_d.lens = 32
cam.rotation_euler = (target - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.render.render(write_still=True)
print('RENDERED', sc.render.filepath)
