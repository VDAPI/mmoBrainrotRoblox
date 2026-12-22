"""Dziedziniec Choragwi (miasto.choragwie, R14): the Guild banner court in front of the Guild Hall (prefab
city_guildbanners_01). Guildmaster Varek stands in front of the table in the game.

Plot 26 x 18 studs (x -13..13, y -9..9) of old stone paving, front (street) = Blender -Y, the Guild Hall behind (+Y).

v1 "Polkole choragwi" (banner semicircle):
    8 masts in a semicircle round the back half of the court, each in an octagonal stone socket, the middle ones the
    tallest; gilt balls and leaf spear points (point up, no lugs) on the tops. On each mast a vertical gonfanon with
    three tails, waving gently in the mesh, eight colours and charges (star, pales, chevrons, a wolf head, wavy bars,
    a tower, a per-bend field with a star, a fish). Inside the arc a big iron fire bowl on a stone pedestal; in front
    of it a long oak table with two benches, tankards, plates, a jug and bread. Two lanterns on posts at the front
    corners. Varek's spot: in front of the table (0, -7).
v2 "Murek herbowy" (U-shaped arms wall):
    a low U-shaped stone wall (back + two wings) with 8 masts set into its coping, stepped heights (tallest in the
    middle of the back), each with a heraldic shield on the inner wall face under it repeating its banner, two-tailed
    gonfanons flying towards the middle, piers with standing lanterns at the wing ends. A low fire basket on a round
    stone hearth in the middle of the U, the oak table (bench on the far side only) at the front right.
    Varek's spot: in front of the table (5.4, -6.7).

Rules (BRIEF R14): no crosses anywhere (no Nordic or striped crosses on the banners, no X / + battens, no T crossbars
on the masts: the banners hang along the mast, finials point up), no gallows shapes (nothing hangs from a single arm,
lanterns stand on posts / piers), 0 lights in the GLB (Neon only), <= 5000 triangles.

Axes: 1 unit = 1 stud, Z up, front = -Y, pivot = middle of the plot on the ground (z 0). GLB exported Y up.
Meshes `chor_<material>__<RobloxMaterial>` (one mesh per material).

    python3 art/zespol/miasto/choragwie/build.py --version 1|2 [--render 1,2,3] [--samples 24] [--no-glb]
    python3 art/zespol/miasto/choragwie/build.py --version 1|2 --karta     (montage vN_karta.jpg from the renders)

Helpers (poly / beam / lathe / fire basket / lamp post / render scene) adapted from art/zespol/miasto/wartownia/build.py.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler, noise
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


VER = int(arg('--version', '1'))
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '24'))
EXPORT = '--no-glb' not in argv
PREFIX = arg('--prefix', 'v%d' % VER)

if '--karta' in argv:
    from PIL import Image
    W_, H_ = 1280, 1080
    card = Image.new('RGB', (W_, H_), (18, 22, 34))
    big = Image.open(os.path.join(HERE, 'v%d_1.png' % VER)).convert('RGB').resize((1280, 800)).crop((0, 40, 1280, 760))
    card.paste(big, (0, 0))
    for k, n in enumerate((2, 3)):
        im = Image.open(os.path.join(HERE, 'v%d_%d.png' % (VER, n))).convert('RGB').resize((636, 397))
        im = im.crop((0, 18, 636, 374))
        card.paste(im, (k * 644, 724))
    out = os.path.join(HERE, 'v%d_karta.jpg' % VER)
    card.save(out, quality=92)
    print('KARTA', out)
    sys.exit(0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------------------------------------ materials
MATS, RBX = {}, {}


def mat(name, rbx, hexc, rough=0.85, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = strength
    m.diffuse_color = (*srgb(hexc), 1)
    MATS[name], RBX[name] = m, rbx


# STYL C palette (docs/wyglad/STYL.md); stone old and dirty (3 shades + a darker kerb), dark uneven oak
mat('kamien', 'Slate', '#7E776C', 0.9)
mat('kamien_ciemny', 'Slate', '#68625A', 0.92)
mat('kamien_ciemny2', 'Slate', '#5B554D', 0.93)
mat('kamien_jasny', 'Slate', '#8C857A', 0.9)
mat('kamien_cokol', 'Slate', '#4A4540', 0.95)     # kerb, sockets' feet, wall plinth
mat('fuga', 'Slate', '#3A3632', 0.97)             # mortar bed under the slabs / wall core
mat('sadza', 'Slate', '#34302C', 0.97)            # soot and ash round the fire
mat('mech', 'Grass', '#3F5B33', 1.0)
mat('drzewce', 'Wood', '#3B2A1F', 0.85)           # masts
mat('dab', 'WoodPlanks', '#5A4130', 0.88)         # table top, bench seats
mat('dab_ciemny', 'Wood', '#3F2D20', 0.9)         # legs, stretchers
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#3A3B40', 0.45, 0.85)
mat('cyna', 'Metal', '#8A8C90', 0.4, 0.7)         # pewter tankards, plates
mat('zloto', 'SmoothPlastic', '#C9A050', 0.35, 0.6)
mat('glina', 'SmoothPlastic', '#7A4E34', 0.8)     # jug
mat('chleb', 'SmoothPlastic', '#9A6A3A', 0.9)
# banner cloth (muted heraldic tints, gold / cream / silver embroidery)
mat('sukno_granat', 'Fabric', '#1E2A44', 0.95)
mat('sukno_bordo', 'Fabric', '#5E2A2C', 0.95)
mat('sukno_zielen', 'Fabric', '#2B4C35', 0.95)
mat('sukno_ochra', 'Fabric', '#A07E3C', 0.95)
mat('sukno_morskie', 'Fabric', '#2F4F5C', 0.95)
mat('sukno_fiolet', 'Fabric', '#43334F', 0.95)
mat('sukno_rdza', 'Fabric', '#80402C', 0.95)
mat('sukno_grafit', 'Fabric', '#2A2B30', 0.95)
mat('haft_zloto', 'Fabric', '#C9A050', 0.8)
mat('haft_krem', 'Fabric', '#CFC7B6', 0.9)
mat('haft_srebro', 'Fabric', '#A9ADB4', 0.8)
mat('haft_czern', 'Fabric', '#1A1A1D', 0.95)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)
mat('zar_ciemny', 'Neon', '#E0662A', 0.6, 0, '#D85A20', 3.4)
mat('ogien', 'Neon', '#FF9A45', 0.6, 0, '#FFA040', 5.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}        # material -> [verts, faces]
FIRES = []      # warm points for the render's fill lights (render only, the GLB has no lights)
GUARDS = []     # stand-in figures for the render (x, y, z, yaw)


def put(m, verts, faces):
    g = GEO.setdefault(m, [[], []])
    off = len(g[0])
    g[0].extend(Vector(v) for v in verts)
    g[1].extend([i + off for i in f] for f in faces)


def put_bm(m, bm):
    bm.verts.index_update()
    put(m, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def poly(m, pts, out):
    """One polygon, wound so that its normal points along `out`."""
    pts = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.dot(Vector(out)) < 0:
        pts = pts[::-1]
    put(m, pts, [list(range(len(pts)))])


def xform(loc=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()


def bx(m, x0, x1, y0, y1, z0, z1, skip=('-z',)):
    """Axis box by extents; `skip` drops faces by direction ('-x', '+y', ...)."""
    if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
        return
    F = {'-x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
         '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
         '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
         '+y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
         '-z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
         '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
    for k, (p, n) in F.items():
        if k not in skip:
            poly(m, p, n)


def box(m, loc, size, rot=(0, 0, 0), bottom=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def beam(m, p0, p1, w, d=None, up=(0, 0, 1), ends=True):
    """Box from p0 to p1; w across, d along `up`."""
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    if v.length < 1e-4:
        return
    t = v.normalized()
    u = Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    s = t.cross(u).normalized()
    n = s.cross(t).normalized()
    Rm = Matrix((s, n, t)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not ends:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector((w, d if d else w, v.length)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ Rm, verts=bm.verts)
    put_bm(m, bm)


def lathe(m, loc, prof, segs=8, cap0=True, cap1=True, a0=0.0, rot=(0, 0, 0), sx=1.0):
    """prof: [(r, z)] bottom to top, revolved round local z (sx squashes local x)."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 1e-4:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((sx * r * math.cos(a0 + 2 * math.pi * i / segs),
                                        r * math.sin(a0 + 2 * math.pi * i / segs), z)) for i in range(segs)])
    for A, B in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(A) == 1:
                bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[i], A[j], B[0]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0 and len(rings[0]) > 1:
        bm.faces.new(rings[0][::-1])
    if cap1 and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def tube(m, p0, p1, r, segs=5, caps=True, r1=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    if d.length < 1e-4:
        return
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r1 is None else r1, depth=d.length)
    Rm = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ Rm, verts=bm.verts)
    put_bm(m, bm)


def jit(rng, s=0.06):
    return rng.uniform(-s, s)


# ------------------------------------------------------------------------------------------------ 2D clipping
def area2(P):
    return 0.5 * sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))


def clip_half(P, a, b):
    """Keeps the part of polygon P left of the directed line a->b (2D)."""
    def side(p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    out = []
    for i in range(len(P)):
        p, q = P[i - 1], P[i]
        sp, sq = side(p), side(q)
        if sq >= 0:
            if sp < 0:
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
            out.append(q)
        elif sp >= 0:
            t = sp / (sp - sq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    # drop near-duplicates
    res = []
    for p in out:
        if not res or (abs(p[0] - res[-1][0]) > 1e-5 or abs(p[1] - res[-1][1]) > 1e-5):
            res.append(p)
    if len(res) > 1 and abs(res[0][0] - res[-1][0]) < 1e-5 and abs(res[0][1] - res[-1][1]) < 1e-5:
        res.pop()
    return res


def clip_convex(P, C):
    """P clipped by convex polygon C (any winding)."""
    if area2(C) < 0:
        C = C[::-1]
    for i in range(len(C)):
        P = clip_half(P, C[i - 1], C[i])
        if len(P) < 3:
            return []
    return P


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def tess(P):
    """Concave simple polygon -> convex triangles."""
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in P]])
    return [[P[i] for i in t] for t in tris]


# ------------------------------------------------------------------------------------------------ charges
# Each charge function takes the field size (W across, H down, y grows downwards) and returns
# [(material, [convex polygons], level)]. Shapes: star, pales, chevrons, wolf head, wavy bars, tower, per bend,
# fish, lozenges, pine. No crosses (no pale + fess together, no saltire, no quartering).
def ch_star(W, H, m='haft_zloto', cy=None, R=None):
    cx, cy = W / 2, (H * 0.36 if cy is None else cy)
    R = R or min(W, H) * 0.36
    P = [(cx + R * math.sin(2 * math.pi * i / 5), cy - R * math.cos(2 * math.pi * i / 5)) for i in range(5)]
    Q = [(cx + 0.42 * R * math.sin(2 * math.pi * (i + 0.5) / 5), cy - 0.42 * R * math.cos(2 * math.pi * (i + 0.5) / 5))
         for i in range(5)]
    return [(m, [Q] + [[Q[i - 1], P[i], Q[i]] for i in range(5)], 1)]


def ch_pales(W, H, m='haft_krem'):
    return [(m, [rect(W * 0.18, W * 0.36, 0, H), rect(W * 0.6, W * 0.78, 0, H)], 1)]


def ch_chevrons(W, H, m='haft_zloto', n=2):
    out = []
    a, th = W * 0.42, min(W, H) * 0.17
    for k in range(n):
        cy = H * (0.22 + 0.3 * k)
        out.append([(0, cy + a), (W / 2, cy), (W / 2, cy + th), (0, cy + a + th)])
        out.append([(W / 2, cy), (W, cy + a), (W, cy + a + th), (W / 2, cy + th)])
    return [(m, out, 1)]


WOLF = [(-1.0, 0.08), (-0.96, -0.08), (-0.62, -0.22), (-0.34, -0.38), (-0.22, -0.5), (-0.1, -1.0), (0.12, -0.55),
        (0.26, -0.52), (0.46, -0.98), (0.6, -0.42), (0.8, -0.1), (0.92, 0.5), (0.7, 0.72), (0.5, 0.55), (0.32, 0.78),
        (0.12, 0.56), (-0.08, 0.68), (-0.24, 0.38), (-0.5, 0.3), (-0.66, 0.36), (-0.84, 0.22)]


def ch_wolf(W, H, m='haft_czern', eye='haft_zloto'):
    s, cx, cy = W * 0.42, W * 0.5, H * 0.38
    P = [(cx + x * s, cy + y * s) for x, y in WOLF]
    e = [(cx - 0.32 * s, cy - 0.3 * s), (cx - 0.2 * s, cy - 0.22 * s), (cx - 0.32 * s, cy - 0.16 * s),
         (cx - 0.44 * s, cy - 0.22 * s)]
    return [(m, tess(P), 1), (eye, [e], 2)]


def ch_wavy(W, H, m='haft_krem', n=2):
    out = []
    for k in range(n):
        y0, th, amp = H * (0.3 + 0.3 * k), H * 0.075, H * 0.035
        N = 6
        for i in range(N):
            xa, xb = W * i / N, W * (i + 1) / N
            wa, wb = amp * math.sin(2 * math.pi * i / N * 1.5), amp * math.sin(2 * math.pi * (i + 1) / N * 1.5)
            out.append([(xa, y0 + wa - th), (xb, y0 + wb - th), (xb, y0 + wb + th), (xa, y0 + wa + th)])
    return [(m, out, 1)]


def ch_tower(W, H, m='haft_zloto', door='haft_czern'):
    x0, x1, y0, y1 = W * 0.27, W * 0.73, H * 0.24, H * 0.58
    mw = (x1 - x0) / 5
    body = [rect(x0, x1, y0, y1)] + [rect(x0 + mw * k, x0 + mw * (k + 1), y0 - H * 0.05, y0 + 0.01) for k in (0, 2, 4)]
    dx = W * 0.09
    d = [(W / 2 - dx, y1), (W / 2 - dx, y1 - H * 0.1), (W / 2, y1 - H * 0.13), (W / 2 + dx, y1 - H * 0.1),
         (W / 2 + dx, y1)]
    slit = rect(W / 2 - W * 0.03, W / 2 + W * 0.03, y0 + H * 0.06, y0 + H * 0.13)
    return [(m, body, 1), (door, [d, slit], 2)]


def ch_bend(W, H, m='haft_krem', star='haft_zloto'):
    return [(m, [[(0, H * 0.55), (W, H * 0.12), (W, H), (0, H)]], 1)] + \
           [(c, p, l) for (c, p, l) in ch_star(W, H, star, cy=H * 0.2, R=min(W, H) * 0.2)]


def ch_fish(W, H, m='haft_srebro', eye='haft_czern'):
    cx, cy, a, b = W * 0.42, H * 0.4, W * 0.3, H * 0.075
    body = [(cx + a * math.cos(2 * math.pi * i / 12), cy + b * math.sin(2 * math.pi * i / 12)) for i in range(12)]
    tail = [(cx + a * 0.85, cy), (cx + a * 1.55, cy - b * 1.3), (cx + a * 1.35, cy), (cx + a * 1.55, cy + b * 1.3)]
    fin = [(cx - a * 0.1, cy - b * 0.8), (cx + a * 0.25, cy - b * 1.8), (cx + a * 0.45, cy - b * 0.8)]
    e = rect(cx - a * 0.72, cx - a * 0.58, cy - b * 0.35, cy - b * 0.05)
    return [(m, [body, fin] + tess(tail), 1), (eye, [e], 2)]


def ch_lozenges(W, H, m='haft_zloto', n=3):
    out = []
    for k in range(n):
        cy, rx, ry = H * (0.18 + 0.24 * k), W * 0.2, H * 0.1
        out.append([(W / 2, cy - ry), (W / 2 + rx, cy), (W / 2, cy + ry), (W / 2 - rx, cy)])
    return [(m, out, 1)]


def ch_pine(W, H, m='haft_krem', trunk='haft_czern'):
    out = []
    for k in range(3):
        top, base, hw = H * (0.14 + 0.1 * k), H * (0.3 + 0.1 * k), W * (0.22 + 0.07 * k)
        out.append([(W / 2, top), (W / 2 + hw, base), (W / 2 - hw, base)])
    return [(m, out, 1), (trunk, [rect(W / 2 - W * 0.06, W / 2 + W * 0.06, H * 0.5, H * 0.6)], 1)]


# ------------------------------------------------------------------------------------------------ banners
def gonfanon(top, yaw, W, H, T, ntails, field, charges, rng, A=0.24, nu=3, nvr=5, ntr=2, r0=0.17):
    """Vertical banner hung ALONG the mast (no crossbar): hoist edge on the mast from `top` down, flying along yaw,
    waving gently; `ntails` pointed tails below. Two-sided (cloth +-0.035, charges a little proud on both sides)."""
    top = Vector(top)
    f = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    n = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    phi, kk = rng.uniform(0, 2 * math.pi), rng.uniform(0.75, 1.0)
    HT = H + T

    def S(x, y):
        u = x / W
        d = A * math.sin(2 * math.pi * kk * u + phi + 0.45 * y) * (1 - math.exp(-3.5 * u))
        return top + f * (r0 + x * 0.97) + Vector((0, 0, -y - 0.4 * u * u * (0.4 + y / HT))) + n * d

    def N(x, y):
        h = 0.02
        dx = S(x + h, y) - S(x - h, y)
        dy = S(x, y + h) - S(x, y - h)
        return dx.cross(dy).normalized()

    xs = [W * i / nu for i in range(nu + 1)]
    ys = [H * j / nvr for j in range(nvr + 1)] + [H + T * j / ntr for j in range(1, ntr + 1)]

    def emit(m, polys, eps):
        """Clips each convex polygon to the cloth's fixed triangles (2 per cell) and maps it by barycentric
        interpolation of the triangle's mapped corners, so charges stay exactly parallel to the cloth."""
        for P in polys:
            if len(P) < 3:
                continue
            bx0, bx1 = min(p[0] for p in P), max(p[0] for p in P)
            by0, by1 = min(p[1] for p in P), max(p[1] for p in P)
            for i in range(nu):
                if xs[i + 1] <= bx0 or xs[i] >= bx1:
                    continue
                for j in range(len(ys) - 1):
                    if ys[j + 1] <= by0 or ys[j] >= by1:
                        continue
                    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
                    for tri in (((x0, y0), (x1, y0), (x1, y1)), ((x0, y0), (x1, y1), (x0, y1))):
                        Q = clip_convex(P, list(tri))
                        if len(Q) < 3 or abs(area2(Q)) < 2e-4:
                            continue
                        A2 = area2(list(tri))
                        nc = sum((N(*c) for c in tri), Vector((0, 0, 0))).normalized()
                        for sg in (1, -1):
                            C = [S(*c) + N(*c) * eps * sg for c in tri]

                            def bary(q):
                                w0 = area2([q, tri[1], tri[2]]) / A2
                                w1 = area2([tri[0], q, tri[2]]) / A2
                                return C[0] * w0 + C[1] * w1 + C[2] * (1 - w0 - w1)
                            poly(m, [bary(q) for q in Q], nc * sg)

    cloth = [rect(0, W, 0, H)]
    for i in range(ntails):
        cloth.append([(W * i / ntails, H), (W * (i + 1) / ntails, H), (W * (i + 0.5) / ntails, HT)])
    emit(field, cloth, 0.035)
    for (m, polys, lvl) in charges:
        emit(m, polys, 0.035 + 0.025 * lvl)


def mast(x, y, z0, h, finial, rng, socket=True):
    """Dark wooden mast (tapering), optional octagonal stone socket, iron bands, gilt ball or leaf spear point."""
    if socket:
        lathe('kamien_cokol', (x, y, z0), [(1.0, -0.15), (1.0, 0.35), (0.82, 0.5)], 8, cap0=False, cap1=False,
              a0=math.pi / 8)
        lathe(rng.choice(('kamien', 'kamien_ciemny', 'kamien_jasny')), (x, y, z0),
              [(0.82, 0.5), (0.62, 1.0), (0.5, 1.35), (0.3, 1.5)], 8, cap0=False, cap1=True, a0=math.pi / 8)
        zb = z0 + 1.5
    else:
        zb = z0
    tube('drzewce', (x, y, zb - 0.1), (x, y, z0 + h), 0.2, 6, caps=False, r1=0.14)
    lathe('zelazo', (x, y, zb - 0.05), [(0.27, 0), (0.27, 0.35)], 6, False, False)
    zt = z0 + h
    lathe('zelazo', (x, y, zt - 0.12), [(0.19, 0), (0.21, 0.12), (0.12, 0.25)], 6, False, False)
    if finial == 'ball':
        lathe('zloto', (x, y, zt + 0.12), [(0.0, 0.0), (0.2, 0.08), (0.34, 0.38), (0.22, 0.66), (0.0, 0.74)], 6,
              False, False)
    else:   # leaf spear point, point up, no side lugs
        lathe('zloto', (x, y, zt + 0.1), [(0.09, 0.0), (0.12, 0.22)], 4, False, False, a0=math.pi / 4)
        lathe('zelazo', (x, y, zt + 0.1), [(0.12, 0.22), (0.26, 0.75), (0.0, 1.75)], 4, False, False)
    return zt


def rings(x, y, z_top, H):
    for z in (z_top - 0.25, z_top - H + 0.25):
        lathe('zelazo', (x, y, z - 0.07), [(0.21, 0), (0.21, 0.14)], 5, False, False)


# ------------------------------------------------------------------------------------------------ props
def flame_drop(c, r, h, m, lean=(0.0, 0.0), u=6, v=4):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for q in bm.verts:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - 0.72 * max(0.0, z) ** 1.3
        q.co = Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    put_bm(m, bm)


def flames(x, y, z, s, rng, n=5):
    FIRES.append(Vector((x, y, z + 1.2 * s)))
    for k, (d, hh, rr_) in enumerate(((0.0, 1.9, 0.7), (0.75, 1.25, 0.5), (0.72, 1.1, 0.46), (0.8, 0.95, 0.4),
                                      (0.85, 0.8, 0.36))[:n]):
        a = 2 * math.pi * k / max(1, n - 1) + 0.5 + rng.uniform(-0.3, 0.3)
        flame_drop((x + math.cos(a) * d * s, y + math.sin(a) * d * s, z), rr_ * s, hh * s, 'ogien',
                   (math.cos(a) * 0.15 + jit(rng, 0.1), math.sin(a) * 0.15 + jit(rng, 0.1)))


def fire_bowl_pedestal(x, y, rng):
    """v1: a wide iron fire bowl on a stepped stone pedestal (bowl rim at z 3.55)."""
    lathe('kamien_cokol', (x, y, 0), [(1.55, 0.2), (1.55, 0.55), (1.3, 0.6)], 8, False, True, a0=math.pi / 8)
    lathe('kamien', (x, y, 0), [(1.1, 0.6), (0.78, 0.95), (0.62, 1.2), (0.6, 2.0), (0.85, 2.2), (1.0, 2.35)], 8,
          False, True, a0=math.pi / 8)
    lathe('zelazo', (x, y, 0), [(0.7, 2.3), (1.6, 2.75), (2.15, 3.3), (2.3, 3.55), (2.15, 3.6), (1.9, 3.2)], 12,
          False, False)
    for k in range(6):   # rivet bands on the bowl (vertical, short)
        a = 2 * math.pi * k / 6
        beam('metal', (x + math.cos(a) * 1.62, y + math.sin(a) * 1.62, 2.8),
             (x + math.cos(a) * 2.26, y + math.sin(a) * 2.26, 3.5), 0.14, 0.1, ends=False)
    lathe('zar_ciemny', (x, y, 3.2), [(1.95, 0), (1.5, 0.25), (0.7, 0.42), (0.0, 0.46)], 10, False, False)
    flames(x, y, 3.35, 1.25, rng)


def fire_hearth(x, y, rng):
    """v2: a low iron fire basket on three legs inside a round stone hearth ring with ash."""
    lathe('kamien_ciemny', (x, y, 0), [(2.6, 0.25), (2.62, 0.5), (2.45, 0.66), (1.95, 0.64), (1.85, 0.32)], 9,
          False, False)
    lathe('sadza', (x, y, 0.3), [(1.95, 0), (1.2, 0.08), (0.0, 0.1)], 9, False, False)
    s, h = 1.2, 3.0
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        tube('metal', (x + math.cos(a) * 1.3 * s, y + math.sin(a) * 1.3 * s, 0.35),
             (x + math.cos(a) * 0.55 * s, y + math.sin(a) * 0.55 * s, h - 1.1 * s), 0.1, 4)
    lathe('zelazo', (x, y, h - 1.3 * s), [(0.5 * s, 0), (1.35 * s, 0.95 * s), (1.6 * s, 1.35 * s)], 10, True, False)
    for k in range(8):   # basket staves (vertical only)
        a = 2 * math.pi * (k + 0.5) / 8
        tube('metal', (x + math.cos(a) * 1.42 * s, y + math.sin(a) * 1.42 * s, h - 0.35 * s),
             (x + math.cos(a) * 1.68 * s, y + math.sin(a) * 1.68 * s, h + 0.3 * s), 0.06, 3, caps=False)
    lathe('zar_ciemny', (x, y, h - 0.1 * s), [(1.45 * s, 0), (1.1 * s, 0.25 * s), (0.0, 0.4 * s)], 10, False, False)
    flames(x, y, h + 0.1, 1.15, rng)


def lantern_box(c, s=1.0):
    """Iron lantern with a Neon core and a pyramid cap, standing (its foot plate at c - 0.45 s)."""
    x, y, z = c
    box('okna', (x, y, z), (0.5 * s, 0.5 * s, 0.7 * s))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        tube('metal', (x + 0.33 * s * math.cos(a), y + 0.33 * s * math.sin(a), z - 0.42 * s),
             (x + 0.33 * s * math.cos(a), y + 0.33 * s * math.sin(a), z + 0.42 * s), 0.045, 3, caps=False)
    box('metal', (x, y, z - 0.45 * s), (0.7 * s, 0.7 * s, 0.1 * s))
    lathe('metal', (x, y, z + 0.4 * s), [(0.5 * s, 0), (0.0, 0.42 * s)], 4, cap0=True, cap1=False, a0=math.pi / 4)
    FIRES.append(Vector((x, y, z)))


def lamp_post(x, y, h=6.2):
    """Lantern on an iron post over a stone foot (nothing hangs)."""
    bx('kamien_cokol', x - 0.6, x + 0.6, y - 0.6, y + 0.6, 0.0, 0.8)
    tube('metal', (x, y, 0.8), (x, y, h), 0.14, 6, caps=False, r1=0.1)
    lathe('metal', (x, y, 0.8), [(0.3, 0), (0.24, 0.4), (0.14, 0.7)], 6, cap0=False, cap1=False)
    lathe('metal', (x, y, h - 0.1), [(0.1, 0), (0.45, 0.25), (0.45, 0.35)], 6, cap0=False, cap1=True)
    lantern_box((x, y, h + 0.7), 1.1)


def tankard(x, y, z, rng, yaw=None):
    yaw = rng.uniform(0, 6.28) if yaw is None else yaw
    lathe('cyna', (x, y, z), [(0.21, 0), (0.19, 0.5)], 6, False, True, a0=yaw)
    c, s = math.cos(yaw), math.sin(yaw)
    box('cyna', (x + c * 0.27, y + s * 0.27, z + 0.27), (0.12, 0.08, 0.34), (0, 0, yaw), bottom=False)


def table_set(cx, cy, L, rng, benches=(-1, 1), n_tank=6):
    """Long dark oak table (3 planks, slab legs on feet, a low stretcher) with benches, pewter, a jug and bread."""
    zt = 2.62
    x0, x1 = cx - L / 2, cx + L / 2
    for k, (y0, y1) in enumerate(((-1.25, -0.43), (-0.39, 0.39), (0.43, 1.25))):
        dz = jit(rng, 0.03)
        bx('dab', x0 + jit(rng, 0.12), x1 + jit(rng, 0.12), cy + y0, cy + y1, zt - 0.24 + dz, zt + dz)
    legs = (x0 + 0.9, cx, x1 - 0.9)
    for lx in legs:
        bx('dab_ciemny', lx - 0.2, lx + 0.2, cy - 0.85, cy + 0.85, 0.5, zt - 0.24, skip=('-z', '+z'))
        bx('dab_ciemny', lx - 0.28, lx + 0.28, cy - 1.15, cy + 1.15, 0.0, 0.5)
    bx('dab_ciemny', x0 + 0.9, x1 - 0.9, cy - 0.14, cy + 0.14, 0.75, 1.05, skip=('-z', '-x', '+x'))
    for sg in benches:
        by = cy + sg * 1.85
        bx('dab', x0 + 0.4 + jit(rng, 0.1), x1 - 0.4 + jit(rng, 0.1), by - 0.45, by + 0.45, 1.42, 1.64)
        for lx in (x0 + 1.0, cx, x1 - 1.0):
            bx('dab_ciemny', lx - 0.18, lx + 0.18, by - 0.36, by + 0.36, 0.0, 1.42, skip=('-z', '+z'))
    # on the table
    for i in range(n_tank):
        tx = x0 + 1.0 + (L - 2.0) * (i + 0.5) / n_tank + jit(rng, 0.3)
        tankard(tx, cy + (-0.75 if i % 2 else 0.75) + jit(rng, 0.1), zt, rng)
    for i, px in enumerate((cx - L * 0.32, cx + L * 0.1, cx + L * 0.36)):
        lathe('cyna', (px, cy + (0.5 if i % 2 else -0.45), zt), [(0.55, 0), (0.6, 0.08)], 7, True, True)
    lathe('glina', (cx - L * 0.08, cy + 0.1, zt), [(0.3, 0), (0.42, 0.4), (0.3, 0.85), (0.2, 1.05), (0.26, 1.2)], 7,
          True, False)
    lathe('chleb', (cx + L * 0.22, cy - 0.05, zt), [(0.45, 0), (0.48, 0.12), (0.34, 0.3), (0.0, 0.36)], 7, True,
          False, sx=1.5)


def paving(rng, x0, x1, y0, y1, holes=()):
    """Old irregular flagstones (top faces over a dark mortar bed), 3 shades + moss, darker kerb all round."""
    zb = 0.24
    bx('fuga', x0, x1, y0, y1, -0.3, zb)
    # kerb
    K = 0.7
    for (a0, a1, b0, b1) in ((x0 - 0.0, x1, y0 - 0.0, y0 + K), (x0, x1, y1 - K, y1), (x0, x0 + K, y0 + K, y1 - K),
                             (x1 - K, x1, y0 + K, y1 - K)):
        horiz = (a1 - a0) > (b1 - b0)
        span = (a0, a1) if horiz else (b0, b1)
        u = span[0]
        while u < span[1] - 0.05:
            e = min(span[1], u + rng.uniform(1.8, 3.0))
            if span[1] - e < 0.8:
                e = span[1]
            h = 0.4 + jit(rng, 0.03)
            if horiz:
                bx('kamien_cokol', u, e, b0 - 0.02, b1 + 0.02, -0.3, h, skip=('-z', '-x', '+x'))
            else:
                bx('kamien_cokol', a0 - 0.02, a1 + 0.02, u, e, -0.3, h, skip=('-z', '-y', '+y'))
            u = e
    # slabs
    y = y0 + K + 0.08
    row = 0
    while y < y1 - K - 0.3:
        hgt = rng.uniform(1.9, 2.8)
        e_y = min(y + hgt, y1 - K - 0.08)
        if (y1 - K - 0.08) - e_y < 1.0:
            e_y = y1 - K - 0.08
        x = x0 + K + 0.08
        first = True
        while x < x1 - K - 0.3:
            w = rng.uniform(2.0, 3.4) * (0.55 if first and row % 2 else 1.0)
            first = False
            e_x = min(x + w, x1 - K - 0.08)
            if (x1 - K - 0.08) - e_x < 1.0:
                e_x = x1 - K - 0.08
            cxs, cys = (x + e_x) / 2, (y + e_y) / 2
            if not any(abs(cxs - hx) < hr and abs(cys - hy) < hr for (hx, hy, hr) in holes):
                q = rng.random()
                m = 'kamien_ciemny' if q < 0.28 else ('kamien_ciemny2' if q < 0.45 else (
                    'kamien_jasny' if q < 0.62 else 'kamien'))
                zz = [0.32 + jit(rng, 0.025) for _ in range(4)]
                g = 0.06
                poly(m, [(x + g, y + g, zz[0]), (e_x - g, y + g, zz[1]), (e_x - g, e_y - g, zz[2]),
                         (x + g, e_y - g, zz[3])], (0, 0, 1))
                if rng.random() < 0.16:   # moss creeping from a joint
                    mx = x + g if rng.random() < 0.5 else e_x - g - 0.5
                    poly('mech', [(mx, y + g, 0.36), (mx + 0.5, y + g, 0.36), (mx + 0.5, e_y - g, 0.36),
                                  (mx, e_y - g, 0.36)], (0, 0, 1))
            x = e_x
        y = e_y
        row += 1


# ================================================================================================ v1
FLAGS_V1 = [   # field, charges
    ('sukno_granat', lambda W, H: ch_star(W, H)),
    ('sukno_bordo', lambda W, H: ch_pales(W, H)),
    ('sukno_zielen', lambda W, H: ch_chevrons(W, H)),
    ('sukno_ochra', lambda W, H: ch_wolf(W, H)),
    ('sukno_morskie', lambda W, H: ch_wavy(W, H)),
    ('sukno_fiolet', lambda W, H: ch_tower(W, H)),
    ('sukno_rdza', lambda W, H: ch_bend(W, H)),
    ('sukno_grafit', lambda W, H: ch_fish(W, H)),
]


def build_v1(rng):
    paving(rng, -13, 13, -9, 9, holes=((0, 2.6, 1.2),))
    lathe('sadza', (0, 2.6, 0.3), [(2.4, 0), (1.6, 0.05), (0.0, 0.06)], 10, False, False)
    # 8 masts on a semicircle round the back half, the middle ones tallest
    cx, cy, R = 0.0, -2.4, 10.4
    order = [0, 1, 2, 3, 4, 5, 6, 7]
    for i in order:
        th = math.radians(160 - i * 140 / 7)
        x, y = cx + R * math.cos(th), cy + R * math.sin(th)
        h = 16.6 - 2.2 * abs(i - 3.5) / 3.5 + jit(rng, 0.2)
        zt = mast(x, y, 0.32, h, 'ball' if i % 2 == 0 else 'spear', rng)
        W, H, T = 3.1, 6.6, 1.7
        ztop = zt - 0.55
        rings(x, y, ztop, H)
        field, charges = FLAGS_V1[i]
        yaw = math.radians(-8 + jit(rng, 6))
        gonfanon((x, y, ztop), yaw, W, H, T, 3, field, charges(W, H), rng)
    fire_bowl_pedestal(0.0, 2.6, rng)
    table_set(0.0, -3.4, 11.0, rng)
    lamp_post(-11.6, -7.6)
    lamp_post(11.6, -7.6)
    GUARDS.extend([(0.0, -6.9, 0.32, 0.0)])


# ================================================================================================ v2
FLAGS_V2 = [   # field, charges (left wing front -> left wing back -> back wall left..right -> right wing)
    ('sukno_morskie', lambda W, H: ch_lozenges(W, H)),
    ('sukno_bordo', lambda W, H: ch_star(W, H, 'haft_krem')),
    ('sukno_zielen', lambda W, H: ch_pine(W, H)),
    ('sukno_granat', lambda W, H: ch_tower(W, H)),
    ('sukno_ochra', lambda W, H: ch_wolf(W, H)),
    ('sukno_fiolet', lambda W, H: ch_chevrons(W, H, n=1)),
    ('sukno_rdza', lambda W, H: ch_fish(W, H, 'haft_krem')),
    ('sukno_grafit', lambda W, H: ch_wavy(W, H, 'haft_zloto')),
]

SHIELD = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.42), (0.94, 0.66), (0.8, 0.85), (0.5, 1.0), (0.2, 0.85), (0.06, 0.66),
          (0.0, 0.42)]


def shield(F, a, zc, field, charges_fn, rng, w=1.7, h=2.0):
    """Heater shield (convex) on a wall face F, its charges clipped to the outline."""
    out = [(x * w, y * h) for x, y in SHIELD]
    pt = lambda x, y, d: F.pt(a - w / 2 + x, zc + h / 2 - y, d)
    poly(field, [pt(x, y, 0.36) for x, y in out], F.n)
    for i in range(len(out)):   # rim band (not along the straight top edge)
        if i == 1:
            continue
        p, q = out[i - 1], out[i]
        e = Vector((q[0] - p[0], 0, q[1] - p[1]))
        poly('zelazo', [pt(*p, 0.1), pt(*q, 0.1), pt(*q, 0.38), pt(*p, 0.38)], F.u * (q[1] - p[1]) +
             Vector((0, 0, 1)) * (q[0] - p[0]))
    for (m, polys, lvl) in charges_fn(w, h):
        for P in polys:
            Q = clip_convex(P, out)
            if len(Q) >= 3 and abs(area2(Q)) > 1e-4:
                poly(m, [pt(x, y, 0.36 + 0.02 * lvl) for x, y in Q], F.n)


class Face:
    """A planar wall face: origin o (left end, z 0), along u (horizontal), outward n; local (a, z, d) -> world."""

    def __init__(self, o, u, n):
        self.o, self.u, self.n = Vector(o), Vector(u).normalized(), Vector(n).normalized()

    def pt(self, a, z, d=0.0):
        return self.o + self.u * a + self.n * d + Vector((0, 0, z))

    def blk(self, m, a0, a1, z0, z1, d0, d1, top=True, sides=False):
        P = lambda a, z, d: self.pt(a, z, d)
        poly(m, [P(a0, z0, d1), P(a1, z0, d1), P(a1, z1, d1), P(a0, z1, d1)], self.n)
        if top:
            poly(m, [P(a0, z1, d0), P(a1, z1, d0), P(a1, z1, d1), P(a0, z1, d1)], (0, 0, 1))
        if sides:
            poly(m, [P(a0, z0, d0), P(a0, z0, d1), P(a0, z1, d1), P(a0, z1, d0)], -self.u)
            poly(m, [P(a1, z0, d0), P(a1, z0, d1), P(a1, z1, d1), P(a1, z1, d0)], self.u)


def wall_run(F, L, z0, z1, rng, courses=2, blocks=True):
    """Coursed stone blocks (front + top) on face F over a mortar core; plinth course darker."""
    if not blocks:
        return
    zc = [z0 + (z1 - z0) * k / courses for k in range(courses + 1)]
    for c in range(courses):
        a = 0.0 if c % 2 == 0 else -rng.uniform(0.6, 1.0)
        while a < L - 0.05:
            e = min(L, a + rng.uniform(1.8, 2.8))
            if L - e < 0.8:
                e = L
            q = rng.random()
            m = 'kamien_cokol' if c == 0 else ('kamien_ciemny' if q < 0.3 else (
                'kamien_ciemny2' if q < 0.5 else ('kamien_jasny' if q < 0.65 else 'kamien')))
            F.blk(m, max(a, 0.0) + 0.06, e - 0.06, zc[c] + 0.06, zc[c + 1] - 0.06, 0.0, 0.12 + rng.uniform(0, 0.1),
                  top=True)
            if c == 0 and rng.random() < 0.3:
                F.blk('mech', max(a, 0.0) + 0.3, e - 0.5, zc[0] + 0.06, zc[0] + 0.4, 0.15, 0.26, top=True)
            a = e


def build_v2(rng):
    paving(rng, -13, 13, -9, 9, holes=((0, 1.0, 1.8),))
    # U wall: back (y 6.4..7.6) and wings (x -12.2..-11.0 / 11.0..12.2, y 0.2..7.6), height 2.5, coping to 2.85
    T, Z1 = 1.2, 2.5
    yb0, yb1 = 6.4, 7.6
    xw = 12.2
    yw0 = 0.2
    bx('fuga', -xw, xw, yb0, yb1, 0.3, Z1)
    bx('fuga', -xw, -xw + T, yw0, yb0, 0.3, Z1, skip=('-z', '+y'))
    bx('fuga', xw - T, xw, yw0, yb0, 0.3, Z1, skip=('-z', '+y'))
    # inner faces with blocks (back wall faces -Y, wings face the middle), outer faces plainer (big blocks)
    Fb = Face((-xw + T, yb0, 0.0), (1, 0, 0), (0, -1, 0))
    wall_run(Fb, 2 * (xw - T), 0.32, Z1, rng)
    Fl = Face((-xw + T, yw0, 0.0), (0, 1, 0), (1, 0, 0))
    wall_run(Fl, yb0 - yw0, 0.32, Z1, rng)
    Fr = Face((xw - T, yb0, 0.0), (0, -1, 0), (-1, 0, 0))
    wall_run(Fr, yb0 - yw0, 0.32, Z1, rng)
    Fo = Face((xw, yb1, 0.0), (-1, 0, 0), (0, 1, 0))        # back outer face: one course of long blocks
    wall_run(Fo, 2 * xw, 0.32, Z1, rng, courses=1)
    # coping stones
    def coping(x0, x1, y0, y1, along_x):
        span = (x0, x1) if along_x else (y0, y1)
        u = span[0]
        while u < span[1] - 0.05:
            e = min(span[1], u + rng.uniform(1.6, 2.4))
            if span[1] - e < 0.7:
                e = span[1]
            m = rng.choice(('kamien_jasny', 'kamien', 'kamien_jasny'))
            hz = Z1 + 0.35 + jit(rng, 0.03)
            if along_x:
                bx(m, u + 0.04, e - 0.04, y0 - 0.15, y1 + 0.15, Z1, hz)
            else:
                bx(m, x0 - 0.15, x1 + 0.15, u + 0.04, e - 0.04, Z1, hz)
            u = e
    coping(-xw, xw, yb0, yb1, True)
    coping(-xw, -xw + T, yw0 + 1.4, yb0, False)
    coping(xw - T, xw, yw0 + 1.4, yb0, False)
    # piers at the wing ends with standing lanterns
    for sx in (-1, 1):
        xc = sx * (xw - T / 2)
        bx('kamien_ciemny', xc - 0.85, xc + 0.85, yw0 - 0.3, yw0 + 1.4, 0.3, 3.6)
        bx('kamien_jasny', xc - 1.0, xc + 1.0, yw0 - 0.45, yw0 + 1.55, 3.6, 4.0)
        lantern_box((xc, yw0 + 0.55, 4.55), 1.25)
    # masts: wings 2 each (front lower), back wall 4 (middle tallest); shields on the inner faces under them
    spots = [(Fl, 2.9, -xw + T / 2, yw0 + 2.9, 12.6), (Fl, 5.0, -xw + T / 2, yw0 + 5.0, 13.8),
             (Fb, 3.4, -xw + T + 3.4, (yb0 + yb1) / 2, 15.0), (Fb, 8.3, -xw + T + 8.3, (yb0 + yb1) / 2, 16.4),
             (Fb, 13.7, -xw + T + 13.7, (yb0 + yb1) / 2, 16.4), (Fb, 18.6, -xw + T + 18.6, (yb0 + yb1) / 2, 15.0),
             (Fr, 1.2, xw - T / 2, yb0 - 1.2 - 0.0, 13.8), (Fr, 3.3, xw - T / 2, yb0 - 3.3, 12.6)]
    for i, (F, a, x, y, h) in enumerate(spots):
        zt = mast(x, y, Z1 + 0.35, h - Z1, 'spear' if i in (3, 4) else 'ball', rng, socket=False)
        lathe('zelazo', (x, y, Z1 + 0.35), [(0.42, 0), (0.42, 0.25), (0.25, 0.45)], 6, False, True)
        W, H, T2 = 3.0, 6.4 if i in (3, 4) else 5.8, 1.9
        ztop = zt - 0.55
        rings(x, y, ztop, H)
        field, charges = FLAGS_V2[i]
        yaw = math.radians(-10 + jit(rng, 6)) if x < 0 else math.radians(190 + jit(rng, 6))
        gonfanon((x, y, ztop), yaw, W, H, T2, 2, field, charges(W, H), rng)
        shield(F, a, 1.45, field, charges, rng)
    fire_hearth(0.0, 1.0, rng)
    table_set(5.4, -4.9, 9.0, rng, benches=(1,), n_tank=5)
    lamp_post(-11.6, -7.6)
    lamp_post(11.6, -7.6)
    GUARDS.extend([(5.4, -6.7, 0.32, 0.0)])


# ================================================================================================ build + export
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
rng = random.Random(1400 + VER)
build_v1(rng) if VER == 1 else build_v2(rng)

allv = [v for (V, F) in GEO.values() for v in V]
lo = Vector((min(v.x for v in allv), min(v.y for v in allv), min(v.z for v in allv)))
hi = Vector((max(v.x for v in allv), max(v.y for v in allv), max(v.z for v in allv)))


def make_obj(name, m, vf, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vf[0]], [], vf[1])
    me.materials.append(MATS[m])
    me.validate(clean_customdata=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


objs = [make_obj('chor_%s__%s' % (m, RBX[m]), m, vf, col_exp) for m, vf in GEO.items()]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
size = hi - lo
print('MODEL v%d: tris %d, meshes %d, size x %.1f y %.1f z %.1f (x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f)'
      % (VER, tris, len(objs), size.x, size.y, size.z, lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
for o in sorted(objs, key=lambda o: -len(o.data.polygons)):
    print('  ', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o in objs)
    out = os.path.join(HERE, 'v%d.glb' % VER)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT', export_lights=False)
    print('GLB', out, os.path.getsize(out))

# ================================================================================================ render
if RENDERS:
    sc = scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '4'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(arg('--expo', '0.5'))
    rr = random.Random(5)

    def flat_mat(name, hexc, rough=0.95, emit=None, es=0.0, noise_scale=None, hex2=None):
        mm = bpy.data.materials.new(name)
        mm.use_nodes = True
        nt = mm.node_tree
        p = nt.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Roughness'].default_value = rough
        if emit:
            p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
            p.inputs['Emission Strength'].default_value = es
        if noise_scale:
            tc = nt.nodes.new('ShaderNodeTexCoord')
            nz = nt.nodes.new('ShaderNodeTexNoise')
            nz.inputs['Scale'].default_value = noise_scale
            ramp = nt.nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].position = 0.35
            ramp.color_ramp.elements[0].color = (*srgb(hex2 or hexc), 1)
            ramp.color_ramp.elements[1].position = 0.7
            ramp.color_ramp.elements[1].color = (*srgb(hexc), 1)
            nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
            nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
            nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
        return mm

    def mesh_from_bm(bm, mm, name='r'):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mm)
        ob = bpy.data.objects.new(name, me)
        col_ren.objects.link(ob)
        return ob

    def rbox(bm, c, s):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
        bmesh.ops.translate(bm, vec=Vector(c), verts=r['verts'])

    # ground: a cobbled street in front (y < -9), packed earth on the plot, grass beyond; gentle rise to the back
    def gh(x, y):
        h = 0.0
        if y > 30:
            h += (y - 30) * 0.12
        if abs(x) > 34:
            h += (abs(x) - 34) * 0.1
        return h + 0.2 * noise.noise(Vector((x * 0.08, y * 0.08, 2.0))) - 0.1

    bmg = bmesh.new()
    S_, NX_, NY_ = 2.0, 100, 70
    grid = {}
    for i in range(NX_ + 1):
        for j in range(NY_ + 1):
            xx, yy = -100 + i * S_, -70 + j * S_
            inside = abs(xx) < 13.5 and -9.5 < yy < 9.5
            grid[i, j] = bmg.verts.new((xx, yy, -0.05 if inside else gh(xx, yy)))
    for i in range(NX_):
        for j in range(NY_):
            bmg.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.35
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 0.9
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    ramp_c = nt.nodes.new('ShaderNodeValToRGB')   # cobbles
    ramp_c.color_ramp.elements[0].position = 0.0
    ramp_c.color_ramp.elements[0].color = (*srgb('#4E4B47'), 1)
    ramp_c.color_ramp.elements[1].position = 0.25
    ramp_c.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    nt.links.new(vor.outputs['Distance'], ramp_c.inputs['Fac'])
    ramp_g = nt.nodes.new('ShaderNodeValToRGB')   # grass / earth
    ramp_g.color_ramp.elements[0].position = 0.4
    ramp_g.color_ramp.elements[0].color = (*srgb('#5F5242'), 1)
    ramp_g.color_ramp.elements[1].position = 0.62
    ramp_g.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(nz.outputs['Fac'], ramp_g.inputs['Fac'])
    m1 = nt.nodes.new('ShaderNodeMapRange')       # street band y in (-24, -9)
    nt.links.new(sep.outputs['Y'], m1.inputs['Value'])
    m1.inputs['From Min'].default_value = 11.5
    m1.inputs['From Max'].default_value = 12.5
    m1.inputs['To Min'].default_value = 1.0
    m1.inputs['To Max'].default_value = 0.0
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(m1.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(ramp_g.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp_c.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mesh_from_bm(bmg, tm, 'terrain')

    # neighbour houses (render only) with lit windows, the town wall with the gate tower far behind, pines, peaks
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#6E3B2E', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#343B47', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 4.0)
    nb_stone = flat_mat('nb_stone', '#7A7874', 0.9)

    def house(x, y, w, d, h, rot=0.0, roof2=False):
        z = gh(x, y) - 0.6
        bms = {k: bmesh.new() for k in 'wrbgs'}
        rbox(bms['w'], (0, 0, h / 2), (w, d, h))
        rbox(bms['s'], (0, 0, 1.2), (w + 0.4, d + 0.4, 2.4))
        b = bms['r']
        v = [b.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.3, h - 0.4), (w / 2 + 1, -d / 2 - 1.3, h - 0.4),
                                      (w / 2 + 1, d / 2 + 1.3, h - 0.4), (-w / 2 - 1, d / 2 + 1.3, h - 0.4),
                                      (0, -d / 2 - 1.3, h + w * 0.8), (0, d / 2 + 1.3, h + w * 0.8))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            b.faces.new([v[i] for i in f])
        for (xx_, sg) in ((-w / 2, -1), (w / 2, 1)):
            pass
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (2.5, h - 0.3):
                rbox(bms['b'], (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                rbox(bms['b'], (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, h / 2 + 1), (0.45, 0.3, h - 2))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (4.8, h * 0.5 + 3.0):
                    if rr.random() < 0.6:
                        rbox(bms['g'], (xx, yy + sg * 0.05, zz), (1.4, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, z)
            o_.rotation_euler = (0, 0, rot)

    for (x, y, w, d, h, rot, r2) in ((0, 33, 30, 13, 19, 0.0, True), (-37, 3, 12, 13, 16, math.pi / 2, False),
                                     (38, 2, 12, 14, 17, math.pi / 2, True), (-29, 24, 13, 12, 15, 0.0, False),
                                     (31, 27, 12, 12, 18, 0.0, False),
                                     (-22, -40, 14, 12, 17, 0.0, True), (0, -42, 14, 12, 15, 0.0, False),
                                     (22, -41, 14, 12, 18, 0.0, True)):
        house(x, y, w, d, h, rot, r2)
    # the town wall far behind (render only), with a gate tower
    wall_m = flat_mat('wall', '#86847F', 0.92, noise_scale=0.35, hex2='#7A7873')
    bmw = bmesh.new()
    rbox(bmw, (0, 48, 8.25), (220, 6, 16.5))
    x = -110
    while x < 110:
        rbox(bmw, (x, 50, 17.5), (1.8, 1.2, 2.2))
        x += 3.0
    rbox(bmw, (30, 48, 15), (16, 12, 30))
    mesh_from_bm(bmw, wall_m, 'wall')
    bmr = bmesh.new()
    bmesh.ops.create_cone(bmr, cap_ends=True, segments=4, radius1=12.5, radius2=0.0, depth=14)
    bmesh.ops.rotate(bmr, verts=bmr.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
    bmesh.ops.translate(bmr, vec=Vector((30, 48, 37)), verts=bmr.verts)
    mesh_from_bm(bmr, flat_mat('troof', '#343B47', 0.85), 'troof')
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(80):
        x, y = rr.uniform(-160, 160), rr.uniform(60, 200)
        b = bmesh.new()
        h = rr.uniform(14, 24)
        z = (y - 50) * 0.22
        for k in range(3):
            ret = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(b, rr.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(16):
        a = math.radians(-150 + k * 20 + rr.uniform(-6, 6))
        dd = rr.uniform(420, 560)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rr.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.8, h / 2 - 30, False, h),
                                      (snow_m, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((x, y, dz)), verts=b.verts)
            mesh_from_bm(b, mm, 'peak')
    gm = [flat_mat('gr%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gb = [bmesh.new() for _ in gm]
    placed = 0
    while placed < 1400:
        x, y = rr.uniform(-60, 60), rr.uniform(10, 44)
        if abs(x) < 17 and y < 28:
            continue
        placed += 1
        z = gh(x, y) - 0.1
        b = gb[rr.randrange(3)]
        hh = rr.uniform(0.9, 2.0)
        for k in range(3):
            a = rr.uniform(0, 6.28)
            v0 = b.verts.new((x - 0.12 * math.cos(a), y - 0.12 * math.sin(a), z))
            v1 = b.verts.new((x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z))
            v2 = b.verts.new((x + 0.4 * math.sin(a), y - 0.4 * math.cos(a), z + hh))
            b.faces.new((v0, v1, v2))
    for b, mm in zip(gb, gm):
        mesh_from_bm(b, mm, 'grass')
    # stand-in guards (5.5 studs) for scale
    skin = flat_mat('skin', '#B99A80')
    coat = flat_mat('coat', '#1E2A44')
    belt = flat_mat('belt', '#3B2A1F')
    for (px, py, pz, yaw) in ([] if '--noguard' in argv else GUARDS):
        for parts, mm in ((((0, 0, 1.0), (1.5, 0.8, 2.0)), ((0, 0, 2.95), (1.8, 1.0, 1.9)),
                           ((-1.15, 0, 3.0), (0.5, 0.6, 1.8)), ((1.15, 0, 3.0), (0.5, 0.6, 1.8))), coat), \
                         ((((0, 0, 4.4), (1.0, 1.0, 1.0)),), skin), \
                         ((((0, 0, 2.05), (1.85, 1.05, 0.3)), ((0, 0, 5.05), (1.15, 1.15, 0.45))), belt):
            b = bmesh.new()
            for c, s in parts:
                rbox(b, c, s)
            o_ = mesh_from_bm(b, mm, 'npc')
            o_.location, o_.rotation_euler = (px, py, pz), (0, 0, yaw)

    def light(kind, loc, energy, color, size=0.5, rot=None):
        ld = bpy.data.lights.new('L', kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN':
            ld.angle = math.radians(3)
        else:
            ld.shadow_soft_size = size
        ob = bpy.data.objects.new('L', ld)
        col_ren.objects.link(ob)
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob

    # dusk: low warm sun from behind-left, cool sky fill; warm fills at the Neon lights (Roblox bloom stand-in)
    light('SUN', (0, 0, 60), 1.2, (1.0, 0.66, 0.45), rot=(math.radians(78), 0, math.radians(-130)))
    light('SUN', (0, 0, 60), 0.75, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(20)))
    for p in FIRES:
        light('POINT', tuple(p), 160, (1.0, 0.68, 0.38), 0.6)
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    wn = world.node_tree
    bg = wn.nodes['Background']
    tcw = wn.nodes.new('ShaderNodeTexCoord')
    sepw = wn.nodes.new('ShaderNodeSeparateXYZ')
    wn.links.new(tcw.outputs['Generated'], sepw.inputs['Vector'])
    rampw = wn.nodes.new('ShaderNodeValToRGB')
    rampw.color_ramp.elements[0].position = 0.0
    rampw.color_ramp.elements[0].color = (*srgb('#3A4A6A'), 1)
    rampw.color_ramp.elements[1].position = 0.45
    rampw.color_ramp.elements[1].color = (*srgb('#18203A'), 1)
    el = rampw.color_ramp.elements.new(0.06)
    el.color = (*srgb('#6A6E86'), 1)
    wn.links.new(sepw.outputs['Z'], rampw.inputs['Fac'])
    wn.links.new(rampw.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0

    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam)
    sc.camera = cam

    def aim(loc, target, lens):
        cam.location = loc
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_start = 0.1
        cam_d.clip_end = 3000

    SHOTS = {
        '1': dict(loc=(-14.0, -25.0, 6.5), target=(0.5, 1.5, 8.0), lens=21),
        '2': dict(loc=(19.0, 17.0, 11.0), target=(0.0, 0.0, 7.0), lens=18),
        '3': dict(loc=(9.0, -17.0, 19.0), target=(0.0, 0.5, 3.0), lens=20),
        # self-check close-ups (not delivered)
        'a': dict(loc=(-6.0, -12.0, 12.0), target=(-5.0, 4.0, 11.5), lens=24),
        'b': dict(loc=(6.0, -12.0, 12.0), target=(5.0, 4.0, 11.5), lens=24),
        'c': dict(loc=(7.0, -10.0, 4.5), target=(0.0, -2.0, 2.5), lens=24),
        'e': dict(loc=(-3.0, -1.0, 3.0), target=(-11.5, 3.5, 1.6), lens=24),
        'f': dict(loc=(-2.0, 1.5, 2.6), target=(-2.0, 6.4, 1.6), lens=22),
        'd': dict(loc=(2.0, 12.5, 13.0), target=(0.0, 0.0, 10.0), lens=18),
    }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE if s.isdigit() else '/tmp/chor', '%s_%s.png' % (PREFIX, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
