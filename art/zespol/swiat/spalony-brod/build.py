"""Spalony Bród (swiat.spalony-brod): the pass between Mroczny Bór and Spalone Pustkowia (lvl 45).

An old stone-and-timber bridge over a shallow river, burnt: two scorched stone piers with embers still glowing in
their cracks, the middle span collapsed into the river (charred stringers hang from the pier tops, a heap of burnt
beams in the water), the far span reduced to charred, sagging stringers. Players cross on the ford next to it: a row
of flat stepping stones (tops >= 6 studs, 0.6-1.0 above the water) with a rope on posts, timber steps down both banks
and a lantern at each end. On the Forest bank a toppled stone waymarker and a half-burnt guard post with a broken
barrier.

Units: 1 Blender unit = 1 stud. Origin = river centre on the bridge axis, at WATER LEVEL (Roblox terrain water, not in
the model). The river flows along +X (upstream -X); the road runs along Y: Mroczny Bór at -Y, Spalone Pustkowia at +Y.
Bank top (road level) z = 5 from |y| >= 42. Blender Z up, the GLB is Y up. One mesh per material, named brod_<mat>.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_raw_{1,2,3}.png (post.py adds bloom, labels and the montage). The banks, water plane, road,
trees, far volcano and the 5-stud figure are render-only.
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
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '32'))
RENDER = '--no-render' not in argv

# style C: stone (Slate #8E8C88 / #A7A49D), beams #3B2A1F, roof #343B47, lantern #FFB35C; burnt tones new
PAL = {
    'kamien': '#8E8C88', 'kamien_j': '#A7A49D', 'kamien_c': '#5E5C59', 'fuga': '#3F3D3A',
    'sadza': '#2B2826', 'popiol': '#77726C',
    'drewno': '#3B2A1F', 'deski': '#4A3526', 'wegiel': '#1B1613',
    'zar': '#FF5A14', 'ogien': '#FFB35C',
    'brod': '#6A6E6C', 'brod2': '#585D5D', 'mech': '#3F6136',
    'lina': '#8A7254', 'metal': '#1E1E22', 'dach': '#343B47',
}
EMIT = {'zar': 3.0, 'ogien': 1.6}
ROUGH = {'metal': 0.45, 'brod': 0.7, 'brod2': 0.7}
CTX = {'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_grass': '#3F6136', 'c_grass2': '#557A45', 'c_ground': '#5F5242',
       'c_road': '#6B5D4A', 'c_ash': '#3A3634', 'c_ash2': '#46413D', 'c_bed': '#3A3A33', 'c_sand': '#7E7660',
       'c_pine': '#24442F', 'c_pine2': '#203C2A', 'c_trunk': '#29231E', 'c_dead': '#1D1917',
       'c_far': '#3A4660', 'c_far2': '#2E3346', 'c_volc': '#2A2526', 'c_lava': '#FF6A1F', 'c_smoke': '#4A4650',
       'c_man': '#3C4560', 'c_water': '#17585F'}

R = random.Random(20261217)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}


def bm(m):
    if m not in BM:
        BM[m] = bmesh.new()
    return BM[m]


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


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


def beam_m(a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    return Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z'), d.length


def beam(m, a, b_, t, w=None, roll=0.0):
    """A square timber from point a to point b, t thick (w wide)."""
    M, L = beam_m(a, b_, t, w, roll)
    w = w or t
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def rock(m, c, s, seed, n=13, flat=0.0):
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


LIGHTS = []   # (position, watts, game range); 'ember' lights are orange


def lantern(c, bracket=None, size=1.0, light=True):
    x, y, z = c
    s = size
    if bracket is not None:
        bx, by, bz = bracket
        beam('metal', (bx, by, bz + 0.9 * s), (x, y, bz + 0.9 * s), 0.22 * s)
        beam('metal', (bx, by, bz - 0.4 * s), (x + (bx - x) * 0.2, y + (by - y) * 0.2, bz + 0.9 * s), 0.18 * s)
        beam('metal', (x, y, bz + 0.9 * s), (x, y, z + 0.95 * s), 0.12 * s)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    if light:
        LIGHTS.append(((x, y, z), 240 * s * s, 18, 'lamp'))


# ---------------------------------------------------------------- burnt timber
def splinters(end, d, t, rr, m='wegiel'):
    """2-3 jagged splinters sticking out of a broken beam end (d = unit direction)."""
    d = Vector(d).normalized()
    side = d.orthogonal().normalized()
    up = d.cross(side).normalized()
    for k in range(rr.randint(2, 3)):
        o = Vector(end) + side * rr.uniform(-0.3, 0.3) * t + up * rr.uniform(-0.3, 0.3) * t
        tip = o + d * rr.uniform(0.6, 1.6) * t + side * rr.uniform(-0.25, 0.25) * t
        w = t * rr.uniform(0.18, 0.3)
        hull(m, [o + side * w + up * w, o - side * w + up * w, o + side * w - up * w, o - side * w - up * w, tip])


def burnt_beam(a, b_, t, w=None, char_from=0.0, ember_end=False, broken_end=False, ash=True, seed=0, wood='drewno'):
    """A beam from a to b; from fraction char_from on it is charred (with an ash streak on top); the b end may be
    broken (splinters) and smouldering (a glowing ember cap just inside the end)."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    w = w or t
    if char_from > 0.0:
        mid = a.lerp(b_, char_from)
        beam(wood, a, mid, t, w)
        beam('wegiel', mid, b_, t * 0.94, w * 0.94)
        cs = mid
    else:
        beam('wegiel', a, b_, t, w)
        cs = a
    d = (b_ - a).normalized()
    if ash and (b_ - cs).length > 2.5:
        # pale ash on the top face where it burnt longest
        M, L = beam_m(cs, b_, t, w)
        up_local = M.to_3x3().inverted() @ Vector((0, 0, 1))
        k0, k1 = rr.uniform(0.2, 0.5), rr.uniform(0.75, 0.95)
        hy = (t / 2 + 0.03) * (1 if up_local.y >= 0 else -1)
        if abs(up_local.y) >= abs(up_local.x):
            pts = [(sx * w * 0.32, hy, (k - 0.5) * L) for sx in (-1, 1) for k in (k0, k1)]
            pts += [(sx * w * 0.32, hy * 0.85, (k - 0.5) * L) for sx in (-1, 1) for k in (k0, k1)]
            hull('popiol', pts, M)
    if broken_end:
        splinters(b_, d, t, rr)
    if ember_end:
        box_dir('zar', b_ - d * 0.12, d, 0.28, t * 0.72, w * 0.72)


def box_dir(m, c, d, length, t, w):
    """A box centred at c, its length along direction d."""
    c, d = Vector(c), Vector(d).normalized()
    beam(m, c - d * length / 2, c + d * length / 2, t, w)


# ---------------------------------------------------------------- layout
DECK_Z = 12.0        # top of the stringers; planks 12.0..12.45
CAP_Z = 10.8         # pier / abutment seat
PIER_Y = 12.0        # piers at y = +-12, 6 thick
PIER_T = 3.0
ABUT_Y = 34.0        # abutment river faces at y = +-34
BANK_Z = 7.5
CRACK_DZ = CAP_Z - 8.8   # the crack outlines were drawn for a seat at 8.8
FORD_X = 24.0


def crack(points, face_axis, fixed, out, m='zar', w=0.17):
    """A glowing crack: a polyline of thin bars on a wall face. face_axis 'y' = the face lies at y=fixed (points are
    (x, z)); 'x' = the face lies at x=fixed (points are (y, z))."""
    points = [(u, z + CRACK_DZ) for u, z in points]
    for (u0, z0), (u1, z1) in zip(points, points[1:]):
        if face_axis == 'y':
            beam(m, (u0, fixed + out * 0.14, z0), (u1, fixed + out * 0.14, z1), w, w * 1.4)
        else:
            beam(m, (fixed + out * 0.14, u0, z0), (fixed + out * 0.14, u1, z1), w, w * 1.4)


def wall_stones(u0, u1, z0, z1, face_axis, fixed, out, n, seed, soot_z=99.0, skip=()):
    """Stone patches on a face; above soot_z more and more of them are blackened."""
    rr = random.Random(seed)
    for _ in range(n):
        w = rr.uniform(1.8, 3.4)
        hgt = rr.choice((1.1, 1.3, 1.5))
        u = rr.uniform(u0 + w / 2 + 0.25, u1 - w / 2 - 0.25)
        z = z0 + 0.8 + round(rr.uniform(0, z1 - z0 - 1.6) / 1.5) * 1.5
        if any(a0 < u < a1 and b0 < z < b1 for a0, a1, b0, b1 in skip):
            continue
        p_soot = 0.0 if z < soot_z else min(0.85, 0.25 + (z - soot_z) * 0.14)
        m = 'sadza' if rr.random() < p_soot else rr.choice(('kamien_j', 'kamien_j', 'kamien', 'kamien_c'))
        d = rr.uniform(0.12, 0.25)
        if face_axis == 'y':
            box(m, (u, fixed + out * d / 2, z), (w, d, hgt))
        else:
            box(m, (fixed + out * d / 2, u, z), (d, w, hgt))


def pier(yc, damage, seed):
    """A stone pier across the current: rectangular body x -7..7 with pointed cutwaters up/downstream that stop at
    z 5 under sloped copings; seat course on top (some blocks gone on the damaged one); soot, glowing cracks."""
    rr = random.Random(seed)
    t = PIER_T
    zb = -3.5
    # body (slight batter)
    hull('kamien', [(sx * 7.3, yc + sy * (t + 0.3), zb) for sx in (-1, 1) for sy in (-1, 1)] +
         [(sx * 7.0, yc + sy * t, CAP_Z - 0.6) for sx in (-1, 1) for sy in (-1, 1)])
    # cutwaters: upstream (-X) longer, downstream shorter
    for sx, L in ((-1, 4.2), (1, 3.0)):
        x0 = sx * 7.0
        tip = sx * (7.0 + L)
        hull('kamien', [(x0, yc - t - 0.3, zb), (x0, yc + t + 0.3, zb), (tip + sx * 0.4, yc, zb),
                        (x0, yc - t, 4.6), (x0, yc + t, 4.6), (tip, yc, 4.6)])
        # sloped coping
        hull('kamien_c', [(x0, yc - t - 0.25, 4.5), (x0, yc + t + 0.25, 4.5), (tip + sx * 0.35, yc, 4.5),
                          (x0, yc - t - 0.25, 5.1), (x0, yc + t + 0.25, 5.1), (tip + sx * 0.35, yc, 5.1),
                          (x0, yc - 1.2, 5.5), (x0, yc + 1.2, 5.5)])
        # stone courses on the cutwater flanks
        for z in (0.8, 2.3, 3.8):
            for sy in (-1, 1):
                a = Vector((x0, yc + sy * (t + 0.15), z))
                b_ = Vector((tip, yc, z))
                f = rr.uniform(0.15, 0.45)
                p0, p1 = a.lerp(b_, f), a.lerp(b_, min(0.92, f + rr.uniform(0.25, 0.4)))
                beam(rr.choice(('kamien_j', 'kamien_c')), p0 + Vector((0, sy * 0.1, 0)), p1 + Vector((0, sy * 0.1, 0)), 1.2, 0.3)
    # face stones on both long faces and the ends above the cutwaters
    for sy in (-1, 1):
        wall_stones(-6.8, 6.8, -0.5, CAP_Z - 0.7, 'y', yc + sy * t, sy, 26, seed + 3 * sy, soot_z=CAP_Z - 5.3)
    for sx in (-1, 1):
        wall_stones(yc - t + 0.2, yc + t - 0.2, 5.0, CAP_Z - 0.7, 'x', sx * 7.0, sx, 4, seed + 7 * sx, soot_z=5.5)
    # quoins at the four top corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k, z in enumerate((CAP_Z - 3.2, CAP_Z - 1.9)):
                if damage and sx > 0 and sy > 0 and k == 1:
                    continue
                L = 1.8 if k % 2 else 1.1
                box('sadza' if z > CAP_Z - 2.8 else 'kamien_j', (sx * (7.0 - L / 2 + 0.1), yc + sy * (t + 0.1), z), (L, 0.3, 1.2))
    # seat course: individual blocks, some missing on the damaged pier (the +X/+Y corner fell)
    bx = -7.4
    while bx < 7.4:
        L = rr.uniform(1.8, 2.8)
        x1 = min(7.4, bx + L)
        for sy in (-1, 1):
            gone = damage and ((bx > 3.0 and sy > 0) or rr.random() < 0.12)
            if not gone:
                m = 'sadza' if rr.random() < 0.55 else 'kamien_c'
                boxr(m, bx + 0.05, x1 - 0.05, yc + (0 if sy > 0 else -t - 0.35), yc + (t + 0.35 if sy > 0 else 0),
                     CAP_Z - 0.75, CAP_Z + rr.uniform(-0.1, 0.12), (0, 0, 0))
        bx = x1
    # glowing cracks on the face toward the collapsed middle span (and a short one on the outer face)
    inner = -1 if yc > 0 else 1
    f_in = yc + inner * t
    crack([(-4.6, 8.0), (-4.1, 6.9), (-4.7, 5.8), (-3.9, 4.6), (-4.3, 3.6)], 'y', f_in + inner * 0.22, inner)
    crack([(-4.1, 6.9), (-3.0, 6.4)], 'y', f_in + inner * 0.22, inner, w=0.12)
    crack([(2.2, 8.1), (2.9, 7.2), (2.4, 6.1), (3.3, 5.0)], 'y', f_in + inner * 0.22, inner)
    crack([(0.0 + rr.uniform(-1, 1), 7.9), (0.6, 7.0), (0.1, 6.2)], 'y', f_in + inner * 0.22, inner, w=0.12)
    crack([(5.1, 7.8), (4.6, 6.9), (5.2, 6.1)], 'y', yc - inner * t - inner * 0.22, -inner, w=0.13)
    # soot tongues licking down the inner face from the burnt deck
    for face, dmg in ((f_in + inner * 0.27, 1.0), (yc - inner * t - inner * 0.27, 0.6)):
        prism('sadza', [(-7.05, 0), (7.05, 0)] + [(7.05 - 14.1 * j / 9, -rr.uniform(0.6, 1.6) * dmg - 0.3) for j in range(10)],
              0.1, mtx((0, face, CAP_Z - 0.7)))
        # a wider band of smoke-darkened stone under the soot, with a ragged lower edge
        prism('kamien_c', [(-7.02, 0), (7.02, 0)] + [(7.02 - 14.04 * j / 11, -rr.uniform(2.2, 4.2) * dmg - 0.6) for j in range(12)],
              0.06, mtx((0, face - (face - yc) / abs(face - yc) * 0.04, CAP_Z - 0.7)))
        for k in range(3):
            x = -5.0 + k * 4.6 + rr.uniform(-0.8, 0.8)
            hz = rr.uniform(2.6, 3.8) * dmg
            prism('sadza', [(-0.7, 0), (0.7, 0), (0.15, -hz)], 0.14, mtx((x, face, CAP_Z - 0.8)))
    # charred debris and coals on the pier top (toward the middle span)
    ym = yc + inner * 1.2
    for k in range(4):
        x = -5 + k * 3.1 + rr.uniform(-0.6, 0.6)
        beam('wegiel', (x - 1.4, ym + rr.uniform(-1, 1), CAP_Z + 0.25), (x + 1.4, ym + rr.uniform(-1, 1), CAP_Z + 0.45), 0.5)
    for k in range(7):
        x = rr.uniform(-6, 6)
        box('zar', (x, ym + rr.uniform(-1.5, 1.2), CAP_Z + 0.18), (rr.uniform(0.35, 0.7), rr.uniform(0.35, 0.6), 0.3),
            (0, 0, rr.uniform(0, 3)))
    LIGHTS.append(((-3.0, yc + inner * (t + 0.8), CAP_Z - 1.5), 60, 8, 'ember'))
    LIGHTS.append(((3.0, yc + inner * (t + 0.8), CAP_Z - 2.0), 45, 8, 'ember'))
    # rubble at the waterline
    for k in range(5):
        a = rr.uniform(0, 2 * math.pi)
        rock(rr.choice(('kamien', 'kamien_c')), (8.5 * math.cos(a), yc + 4.6 * math.sin(a), rr.uniform(-0.6, 0.0)),
             (rr.uniform(0.8, 1.5), rr.uniform(0.8, 1.4), rr.uniform(0.5, 0.9)), seed + 40 + k, 8)


def abutment(side, seed):
    """Stone abutment at y = side*34..side*40 (seat at CAP_Z on the river side, deck level behind) + a stone ramp down
    to the bank road (z 5 at |y| = 54) between low parapets."""
    rr = random.Random(seed)
    s = side
    y0, y1 = s * ABUT_Y, s * 40.0
    lo, hi = min(y0, y1), max(y0, y1)
    hull('kamien', [(sx * 8.4, y0 - s * 0.5, -3.0) for sx in (-1, 1)] + [(sx * 8.4, y1, -3.0) for sx in (-1, 1)] +
         [(sx * 8.0, y0, CAP_Z) for sx in (-1, 1)] + [(sx * 8.0, y1, CAP_Z) for sx in (-1, 1)])
    # back wall up to deck level (the stringers butt against it)
    boxr('kamien', -8.0, 8.0, min(s * 37.0, y1), max(s * 37.0, y1), CAP_Z - 0.2, DECK_Z + 0.45)
    # seat course
    boxr('kamien_c', -8.2, 8.2, min(y0 - s * 0.15, s * 37.0), max(y0 - s * 0.15, s * 37.0), CAP_Z - 0.6, CAP_Z)
    # ramp down to the bank
    y2 = s * 50.0
    hull('kamien', [(sx * 7.6, y1, -1.0) for sx in (-1, 1)] + [(sx * 7.6, y2, -1.0) for sx in (-1, 1)] +
         [(sx * 7.6, y1, DECK_Z + 0.45) for sx in (-1, 1)] + [(sx * 7.2, y2, BANK_Z) for sx in (-1, 1)])
    # paving slabs on the ramp (dark) in rows
    n = 9
    for k in range(n):
        f0, f1 = k / n, (k + 1) / n
        ya, yb = s * 40.0 + (y2 - s * 40.0) * f0, s * 40.0 + (y2 - s * 40.0) * f1
        za, zb = DECK_Z + 0.45 + (BANK_Z - DECK_Z - 0.45) * f0, DECK_Z + 0.45 + (BANK_Z - DECK_Z - 0.45) * f1
        xs = -6.2
        while xs < 6.2:
            w = rr.uniform(2.0, 3.4)
            xe = min(6.2, xs + w)
            m = rr.choice(('kamien_c', 'kamien_c', 'fuga')) if s < 0 else rr.choice(('kamien_c', 'sadza', 'fuga'))
            hull(m, [(xs + 0.08, ya + s * 0.08, za + 0.12), (xe - 0.08, ya + s * 0.08, za + 0.12),
                     (xs + 0.08, yb - s * 0.08, zb + 0.12), (xe - 0.08, yb - s * 0.08, zb + 0.12),
                     (xs + 0.08, ya + s * 0.08, za - 0.2), (xe - 0.08, ya + s * 0.08, za - 0.2),
                     (xs + 0.08, yb - s * 0.08, zb - 0.2), (xe - 0.08, yb - s * 0.08, zb - 0.2)])
            xs = xe
    # parapets (low walls) with coping; the far one broken and sooty
    for sx in (-1, 1):
        xa, xb = sx * 6.4, sx * 7.8
        if s < 0 or sx < 0:
            hull('kamien', [(xa, y0, CAP_Z), (xb, y0, CAP_Z), (xa, y0, DECK_Z + 2.6), (xb, y0, DECK_Z + 2.6),
                            (xa, y1, DECK_Z + 2.6), (xb, y1, DECK_Z + 2.6), (xa, y1, DECK_Z), (xb, y1, DECK_Z),
                            (xa, y2, BANK_Z + 1.6), (xb, y2, BANK_Z + 1.6), (xa, y2, BANK_Z - 0.5), (xb, y2, BANK_Z - 0.5)])
            cm = 'kamien_c' if s < 0 else 'sadza'
            for (ya, za), (yb, zb) in (((y0, DECK_Z + 2.6), (y1, DECK_Z + 2.6)), ((y1, DECK_Z + 2.6), (y2, BANK_Z + 1.6))):
                beam(cm, ((xa + xb) / 2, ya, za + 0.25), ((xa + xb) / 2, yb, zb + 0.25), 0.5, 1.9)
        else:
            # broken: only the low stump on the ramp, top blackened, fallen blocks
            hull('kamien', [(xa, s * 43.0, BANK_Z - 0.5), (xb, s * 43.0, BANK_Z - 0.5), (xa, y2, BANK_Z - 0.5), (xb, y2, BANK_Z - 0.5),
                            (xa, s * 43.0, DECK_Z), (xb, s * 43.0, DECK_Z), (xa, y2, BANK_Z + 1.6), (xb, y2, BANK_Z + 1.6)])
            beam('sadza', ((xa + xb) / 2, s * 43.0, DECK_Z + 0.25), ((xa + xb) / 2, y2, BANK_Z + 1.85), 0.5, 1.9)
            for k in range(4):
                rock('kamien' if k % 2 else 'sadza', (sx * rr.uniform(9.5, 12), s * rr.uniform(36, 46), rr.uniform(2.5, 4.5)),
                     (1.3, 0.9, 0.7), seed + 70 + k, 8)
        # end posts at the bridge end and the bank end
        for yy, zz in ((y0, DECK_Z + 2.6), (y2, BANK_Z + 1.6)):
            if s > 0 and sx > 0 and yy == y0:
                continue
            boxr('kamien_j' if s < 0 else 'kamien', min(xa, xb) - 0.15, max(xa, xb) + 0.15, yy - 0.9, yy + 0.9, zz - 2.0, zz + 1.6)
            boxr('kamien_c' if s < 0 else 'sadza', min(xa, xb) - 0.35, max(xa, xb) + 0.35, yy - 1.15, yy + 1.15, zz + 1.6, zz + 2.1)
    # face stones on the river face and the wing ends
    wall_stones(-7.8, 7.8, -0.5, CAP_Z - 0.6, 'y', y0, -s, 16, seed + 5, soot_z=CAP_Z - 3.8 if s > 0 else CAP_Z - 1.8)
    for sx in (-1, 1):
        wall_stones(lo + 0.3, hi - 0.3, -0.5, CAP_Z - 0.6, 'x', sx * 8.0, sx, 3, seed + 9 + sx)
    if s > 0:
        crack([(-2.6, 8.3), (-2.0, 7.2), (-2.7, 6.0), (-2.1, 5.1)], 'y', y0 - s * 0.22, -s)
        crack([(3.4, 8.2), (4.0, 7.1)], 'y', y0 - s * 0.22, -s, w=0.12)
        LIGHTS.append(((0.0, y0 - s * 1.2, CAP_Z - 1.5), 45, 8, 'ember'))


def bridge_spans():
    rr = random.Random(11)
    zs0, zs1 = CAP_Z, DECK_Z          # stringer bottom / top
    ts = zs1 - zs0
    # ---- Forest span (-Y): mostly whole, charring creeps from the pier end
    ya, yb = -ABUT_Y - 2.6, -PIER_Y + 0.4
    for k, x in enumerate((-5.0, -2.5, 0.0, 2.5, 5.0)):
        burnt_beam((x, ya, (zs0 + zs1) / 2), (x, yb, (zs0 + zs1) / 2), ts, 0.9, char_from=0.55 + 0.1 * (k % 2), seed=20 + k)
    # knee braces under the stringers from the abutment face and the pier face
    for x in (-5.0, 0.0, 5.0):
        beam('drewno', (x, -ABUT_Y - 0.4, 3.8), (x, -ABUT_Y + 4.2, zs0 - 0.05), 0.7)
        beam('wegiel', (x, -PIER_Y - PIER_T - 0.4, 3.8), (x, -PIER_Y - PIER_T - 4.6, zs0 - 0.05), 0.66)
    beam('drewno', (-5.6, -ABUT_Y + 3.2, zs0 - 0.4), (5.6, -ABUT_Y + 3.2, zs0 - 0.4), 0.6)
    beam('wegiel', (-5.6, -PIER_Y - PIER_T - 3.5, zs0 - 0.4), (5.6, -PIER_Y - PIER_T - 3.5, zs0 - 0.4), 0.55)
    # planks
    y = ya + 0.2
    k = 0
    while y < yb - 0.6:
        w = rr.uniform(1.25, 1.55)
        f = (y - ya) / (yb - ya)
        k += 1
        if f > 0.78 and rr.random() < 0.45:
            y += w + 0.18
            continue
        m = 'deski' if f < 0.5 - 0.1 * rr.random() else ('drewno' if f < 0.62 else 'wegiel')
        x0, x1 = -6.4 + rr.uniform(-0.2, 0.2), 6.4 + rr.uniform(-0.2, 0.2)
        if f > 0.7:  # burnt short at one end
            if rr.random() < 0.5:
                x1 -= rr.uniform(1.0, 4.0)
            else:
                x0 += rr.uniform(1.0, 4.0)
        box(m, ((x0 + x1) / 2, y + w / 2, zs1 + 0.22), (x1 - x0, w, 0.45), (0, 0, rr.uniform(-0.02, 0.02)))
        if m == 'wegiel' and rr.random() < 0.35:
            box('zar', (x1 - 0.1 if rr.random() < 0.5 else x0 + 0.1, y + w / 2, zs1 + 0.22), (0.2, w * 0.7, 0.3))
        y += w + 0.18
    # railing: posts every 4, the pier half burnt down to stubs
    for sx in (-1, 1):
        posts = []
        for k in range(6):
            yy = -ABUT_Y + 1.6 + k * 4.0
            f = k / 5
            h = 3.6 if f < 0.55 else (rr.uniform(1.2, 2.4) if f < 0.9 else rr.uniform(0.5, 1.0))
            m = 'drewno' if f < 0.55 else 'wegiel'
            boxr(m, sx * 6.4 - 0.4, sx * 6.4 + 0.4, yy - 0.4, yy + 0.4, zs0 + 0.2, zs1 + 0.45 + h)
            if f >= 0.55:
                splinters((sx * 6.4, yy, zs1 + 0.45 + h), (0, 0, 1), 0.8, rr)
                if f > 0.8:
                    box('zar', (sx * 6.4, yy, zs1 + 0.45 + h + 0.05), (0.55, 0.55, 0.22))
            posts.append((yy, h))
        # handrail across the whole posts, then charred and broken off
        y_end = posts[2][0] + 2.2
        beam('drewno', (sx * 6.4, posts[0][0] - 0.6, zs1 + 0.45 + 3.3), (sx * 6.4, posts[2][0], zs1 + 0.45 + 3.3), 0.55)
        burnt_beam((sx * 6.4, posts[2][0], zs1 + 0.45 + 3.3), (sx * 6.4, y_end, zs1 + 0.45 + 2.9), 0.5, broken_end=True,
                   ember_end=sx > 0, ash=False, seed=40 + sx)
        beam('drewno', (sx * 6.4, posts[0][0], zs1 + 0.45 + 1.6), (sx * 6.4, posts[1][0] + 1.2, zs1 + 0.45 + 1.6), 0.4)
        # one rail segment fell and hangs down the side
        if sx < 0:
            burnt_beam((sx * 6.5, posts[3][0], zs1 + 0.45 + 1.2), (sx * 7.0, posts[4][0] + 1.0, 4.5), 0.45, broken_end=True, seed=44)
    # ---- middle span: collapsed. Stubs from both piers, one stringer fallen into the river, a heap of beams below.
    for yp, d in ((-PIER_Y, 1), (PIER_Y, -1)):
        for k, x in enumerate((-5.0, -2.5, 0.0, 2.5, 5.0)):
            L = rr.uniform(1.2, 4.6)
            if yp > 0 and x > 2:
                continue   # the damaged corner: stubs fell with the stones
            a = (x, yp - d * (PIER_T - 0.6), (zs0 + zs1) / 2)
            b_ = (x + rr.uniform(-0.2, 0.2), yp + d * (PIER_T + L), (zs0 + zs1) / 2 - rr.uniform(0.0, 0.5) * (L / 4))
            burnt_beam(a, b_, ts * 0.95, 0.85, broken_end=True, ember_end=(k + (yp > 0)) % 2 == 0, seed=60 + k + (yp > 0) * 10)
    # fallen stringers: one leaning from the Forest pier into the water, one from the far pier lying in the river
    burnt_beam((-3.2, -PIER_Y + PIER_T + 0.6, CAP_Z + 0.2), (-1.4, 3.5, -1.2), 1.0, 0.85, broken_end=True, seed=80)
    burnt_beam((4.2, PIER_Y - PIER_T - 0.4, CAP_Z - 0.6), (6.5, 1.0, -0.9), 0.95, 0.8, broken_end=True, seed=81)
    # the heap in the river between the piers (only the top sticks out of the water)
    for k, (a, b_) in enumerate((((-6.0, -4.0, -0.6), (2.0, 1.5, 0.7)), ((-1.0, -5.5, 0.1), (4.5, 3.0, -0.4)),
                                 ((-4.5, 2.0, -0.5), (3.0, -1.0, 0.5)), ((0.5, -2.5, 0.9), (6.5, 0.5, 0.2)),
                                 ((-7.5, 0.5, -0.3), (-3.0, 4.5, 0.3)))):
        burnt_beam(a, b_, 0.9, 0.8 if k % 2 else 1.4, broken_end=k % 2 == 0, seed=90 + k)
    for k in range(6):  # loose planks caught on the heap
        c = (rr.uniform(-6, 6), rr.uniform(-6, 5), rr.uniform(0.2, 1.0))
        box('wegiel' if k % 3 else 'deski', c, (rr.uniform(3, 5.5), 1.3, 0.4), (rr.uniform(-0.25, 0.25), rr.uniform(-0.2, 0.2), rr.uniform(0, 3.1)))
    # ---- Wastes span (+Y): charred, sagging stringers, few planks; most of it burnt away
    yp0, ya2 = PIER_Y - 0.4, ABUT_Y + 2.6
    zc = (zs0 + zs1) / 2
    burnt_beam((-5.0, ya2, zc), (-5.0, yp0, zc - 0.2), ts, 0.9, seed=100)
    # x=0: sags and cracked in the middle
    burnt_beam((0.0, ya2, zc), (0.0, 24.5, zc - 1.0), ts * 0.9, 0.85, broken_end=True, seed=101)
    burnt_beam((0.2, yp0, zc), (0.3, 22.0, zc - 1.4), ts * 0.9, 0.85, broken_end=True, ember_end=True, seed=102)
    # x=2.5: only a stub at the abutment
    burnt_beam((2.5, ya2, zc), (2.5, 30.0, zc - 0.3), ts * 0.9, 0.8, broken_end=True, ember_end=True, seed=103)
    # x=5: broken, the pier half hangs down into the water
    burnt_beam((5.0, ya2, zc), (5.0, 25.0, zc - 0.4), ts, 0.9, broken_end=True, seed=104)
    burnt_beam((5.2, 24.0, zc - 1.2), (6.2, 16.5, -0.8), ts * 0.9, 0.85, broken_end=True, seed=105)
    # x=-2.5 kept whole but thin
    burnt_beam((-2.5, ya2, zc), (-2.5, yp0, zc - 0.5), ts * 0.85, 0.75, seed=106)
    # planks: a few near the abutment and two lying across the remaining stringers
    y = ABUT_Y + 0.6
    while y > 27.0:
        w = rr.uniform(1.2, 1.5)
        x0, x1 = -6.2 + rr.uniform(0, 2.5), 6.2 - rr.uniform(0, 3.5)
        if rr.random() < 0.75:
            box('wegiel', ((x0 + x1) / 2, y - w / 2, zs1 + 0.2), (x1 - x0, w, 0.4), (0, 0, rr.uniform(-0.05, 0.05)))
        y -= w + 0.2
    box('wegiel', (-3.6, 20.5, zs1 + 0.0), (4.0, 1.3, 0.4), (0, 0.04, 0.12))
    box('wegiel', (-3.0, 17.0, zs1 + 0.1), (3.2, 1.2, 0.35), (0, -0.05, -0.2))
    box('zar', (-1.65, 20.6, zs1 + 0.05), (0.25, 0.9, 0.3), (0, 0, 0.12))
    # knee brace stubs
    for x in (-5.0, 0.0):
        burnt_beam((x, ABUT_Y + 0.4, 3.8), (x, ABUT_Y - 2.6, 6.8), 0.66, broken_end=True, seed=110 + int(x))
    burnt_beam((-5.0, PIER_Y + PIER_T + 0.4, 3.8), (-5.0, PIER_Y + PIER_T + 4.6, CAP_Z - 0.05), 0.66, seed=113)
    # one railing post left
    boxr('wegiel', -6.8, -6.0, ABUT_Y - 1.6, ABUT_Y - 0.8, zs0 + 0.2, zs1 + 2.2)
    splinters((-6.4, ABUT_Y - 1.2, zs1 + 2.2), (0, 0, 1), 0.8, rr)


# ---------------------------------------------------------------- the ford
FORD = []   # (x, y, r, top) of each stepping stone


def ford_stone(c, r, top, seed, m):
    """A flat-topped stepping stone: irregular 7-gon top at z=top (inner radius >= 0.77 r), a bevel, wider base."""
    rr = random.Random(seed)
    n = 7
    pts = []
    a0 = rr.uniform(0, 6.28)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rr.uniform(-0.15, 0.15)
        k = rr.uniform(0.92, 1.0)
        pts.append((r * k * math.cos(a), r * k * math.sin(a), top))
        pts.append((r * 1.1 * k * math.cos(a + 0.2), r * 1.1 * k * math.sin(a + 0.2), top - 0.55))
        pts.append((r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), -2.8))
    hull(m, pts, mtx((c[0], c[1], 0)))


def ford():
    rr = random.Random(5)
    # stones from the Forest bank (-Y) to the Wastes bank (+Y), meandering a little
    N = 8
    for k in range(N):
        y = -33.0 + k * 66.0 / (N - 1) + rr.uniform(-0.3, 0.3)
        r = rr.uniform(4.1, 4.5) if 0 < k < N - 1 else 4.7
        top = 0.75 + 0.25 * math.sin(k * 1.7) + rr.uniform(-0.05, 0.05)
        xs = FORD_X + 2.2 * math.sin(k * 0.9) + rr.uniform(-0.4, 0.4)
        FORD.append((xs, y, r, top))
        ford_stone((xs, y), r, top, 500 + k, 'brod' if k % 2 else 'brod2')
        # wet darker rim just above the waterline and moss on the upstream side
        if k % 3 == 1:
            rock('mech', (xs - r * 0.7, y + rr.uniform(-1, 1), top - 0.25), (1.2, 1.6, 0.35), 520 + k, 9)
    # small river stones around the ford (do not block the stones)
    for k in range(14):
        sx, sy, r, top = FORD[rr.randrange(len(FORD))]
        side = rr.choice((-1, 1))
        rock(rr.choice(('brod', 'brod2', 'kamien_c')), (sx + side * (r + rr.uniform(1.2, 3.5)), sy + rr.uniform(-3, 3), rr.uniform(-0.5, -0.1)),
             (rr.uniform(0.8, 1.6), rr.uniform(0.7, 1.3), rr.uniform(0.6, 0.9)), 560 + k, 8)
    # rope on posts along the upstream side (posts on every second stone, at its edge)
    posts = []
    for i, (sx, sy, r, top) in enumerate(FORD):
        if i % 2 == 0 or i == len(FORD) - 1:
            px, py = sx - r * 0.72, sy
            boxr('drewno', px - 0.3, px + 0.3, py - 0.3, py + 0.3, top - 0.6, top + 3.6, (0, rr.uniform(-0.06, 0.06), 0))
            cyl('drewno', (px, py, top + 3.6), 0.42, 0.4, 4, 0.1, (0, 0, math.pi / 4))
            posts.append((px, py, top + 3.2))
    for (x0, y0, z0), (x1, y1, z1) in zip(posts, posts[1:]):
        n = 4
        prev = Vector((x0, y0, z0))
        for j in range(1, n + 1):
            f = j / n
            sag = 0.9 * math.sin(math.pi * f) * min(1.0, abs(y1 - y0) / 14)
            p = Vector((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, z0 + (z1 - z0) * f - sag))
            beam('lina', prev, p, 0.16)
            prev = p
    # timber steps down both banks (pegged logs on the slope; terrain meets them)
    for s in (-1, 1):
        sx, sy, r, top = FORD[0] if s < 0 else FORD[-1]
        for j in range(7):
            yy = s * (34.4 + j * 1.25)
            zz = bank_z(yy)
            xx = sx + s * 0.6 * j
            beam('drewno', (xx - 2.6, yy, zz - 0.15), (xx + 2.6, yy, zz - 0.15), 0.7, 0.7)
            for px in (xx - 2.9, xx + 2.9):
                boxr('drewno', px - 0.2, px + 0.2, yy + s * 0.35 - 0.2, yy + s * 0.35 + 0.2, zz - 1.2, zz + 0.25)
    return posts


def lantern_post(c, arm_dir, seed):
    x, y, z = c
    boxr('drewno', x - 0.45, x + 0.45, y - 0.45, y + 0.45, z - 1.0, z + 7.2)
    boxr('kamien_c', x - 0.9, x + 0.9, y - 0.9, y + 0.9, z - 0.4, z + 0.5)
    ax, ay = arm_dir
    beam('drewno', (x, y, z + 6.9), (x + ax * 2.6, y + ay * 2.6, z + 6.9), 0.4)
    beam('drewno', (x, y, z + 5.4), (x + ax * 1.4, y + ay * 1.4, z + 6.9), 0.32)
    beam('metal', (x + ax * 2.4, y + ay * 2.4, z + 6.7), (x + ax * 2.4, y + ay * 2.4, z + 5.9), 0.1)
    lantern((x + ax * 2.4, y + ay * 2.4, z + 5.2))


# ---------------------------------------------------------------- Forest bank props
def guard_post():
    """Half-burnt guard booth on the Forest bank, left of the road: stone footing, timber frame, plank walls on the
    back/left, the right side and half the roof burnt away (rafters left), a lantern still lit, a broken barrier."""
    rr = random.Random(33)
    cx, cy, z = -15.0, -50.0, BANK_Z
    hx, hy = 3.6, 3.2
    boxr('kamien_c', cx - hx - 0.5, cx + hx + 0.5, cy - hy - 0.5, cy + hy + 0.5, z - 1.0, z + 0.6)
    fz = z + 0.6
    H = 7.0
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sy in corners:
        burnt = sx > 0 and sy > 0
        top = fz + (H if not burnt else 3.4)
        boxr('wegiel' if burnt else 'drewno', cx + sx * hx - 0.45, cx + sx * hx + 0.45, cy + sy * hy - 0.45, cy + sy * hy + 0.45, fz, top)
        if burnt:
            splinters((cx + sx * hx, cy + sy * hy, top), (0, 0, 1), 0.9, rr)
            box('zar', (cx + sx * hx, cy + sy * hy, top + 0.05), (0.6, 0.6, 0.2))
    # sill and top plates
    for sy in (-1, 1):
        beam('drewno', (cx - hx, cy + sy * hy, fz + 0.35), (cx + hx, cy + sy * hy, fz + 0.35), 0.6)
    beam('drewno', (cx - hx, cy - hy, fz + H - 0.3), (cx + hx, cy - hy, fz + H - 0.3), 0.6)
    beam('drewno', (cx - hx, cy + hy, fz + H - 0.3), (cx, cy + hy, fz + H - 0.3), 0.6)
    burnt_beam((cx, cy + hy, fz + H - 0.3), (cx + hx * 0.7, cy + hy, fz + H - 1.1), 0.55, broken_end=True, ember_end=True, ash=False, seed=34)
    beam('drewno', (cx - hx, cy - hy, fz + H - 0.3), (cx - hx, cy + hy, fz + H - 0.3), 0.6)
    beam('drewno', (cx + hx, cy - hy, fz + H - 0.3), (cx + hx, cy + 0.6, fz + H - 0.3), 0.6)
    # plank walls: back (-X side, facing away from the road) and the two ends (−Y full, +Y half burnt)
    for j in range(12):
        zz = fz + 0.7 + j * 0.52
        if zz > fz + H - 0.8:
            break
        box('deski' if j % 2 else 'drewno', (cx - hx, cy, zz + 0.25), (0.3, 2 * hy - 0.8, 0.48))          # back wall
        box('deski' if j % 3 else 'drewno', (cx, cy - hy, zz + 0.25), (2 * hx - 0.8, 0.3, 0.48))          # -Y end
        # +Y end: burnt down diagonally toward the road side
        L = (2 * hx - 0.8) * max(0.0, 1.0 - j * 0.085 - 0.1)
        if L > 0.6:
            mm = 'drewno' if j < 3 else 'wegiel'
            box(mm, (cx - hx + 0.4 + L / 2, cy + hy, zz + 0.25), (L, 0.3, 0.48))
            if j >= 3 and j % 2 == 0:
                box('zar', (cx - hx + 0.4 + L, cy + hy, zz + 0.25), (0.18, 0.24, 0.36))
    # front (road side, +X): a waist-high counter and a doorway; the right part burnt
    for j in range(5):
        zz = fz + 0.7 + j * 0.52
        box('deski', (cx + hx, cy - hy + 1.6, zz + 0.25), (0.3, 2.4, 0.48))
    box('drewno', (cx + hx + 0.3, cy - hy + 1.6, fz + 3.5), (1.0, 2.8, 0.3))     # counter shelf
    # the roof: gable along Y; the -X half intact (slate planks + rows), the +X half only charred rafters
    rz = fz + H
    ridge = rz + 2.8
    for j in range(5):
        yy = cy - hy - 0.8 + j * (2 * hy + 1.6) / 4
        beam('drewno', (cx - hx - 1.2, yy, rz - 0.6), (cx, yy, ridge), 0.45)
        if yy < cy + 0.5:
            burnt_beam((cx, yy, ridge), (cx + hx + 1.2, yy, rz - 0.6), 0.45, broken_end=False, ash=False, seed=35 + j)
        else:
            burnt_beam((cx, yy, ridge), (cx + rr.uniform(1.0, 2.4), yy, ridge - rr.uniform(0.8, 1.6)), 0.42, broken_end=True,
                       ember_end=j == 3, ash=False, seed=35 + j)
    beam('wegiel', (cx, cy - hy - 0.9, ridge + 0.2), (cx, cy + hy + 0.9, ridge + 0.2), 0.5)
    # slate roof on -X half
    p0 = Vector((cx - hx - 1.4, 0, rz - 0.7))
    p1 = Vector((cx + 0.1, 0, ridge + 0.35))
    for j in range(5):
        f0, f1 = j / 5, (j + 1) / 5
        a, b_ = p0.lerp(p1, f0), p0.lerp(p1, f1)
        m = 'dach'
        y_lo, y_hi = cy - hy - 1.0, cy + hy + 1.0
        if j >= 3:
            y_hi -= rr.uniform(1.0, 2.8)   # top rows burnt from the +Y end
        hull(m, [(a.x, y_lo, a.z + 0.2), (a.x, y_hi, a.z + 0.2), (b_.x, y_lo, b_.z + 0.2), (b_.x, y_hi, b_.z + 0.2),
                 (a.x, y_lo, a.z - 0.05), (a.x, y_hi, a.z - 0.05), (b_.x, y_lo, b_.z - 0.05), (b_.x, y_hi, b_.z - 0.05)])
    # a few slates fell onto the -Y side, one charred plank on the floor
    for k in range(4):
        box('dach', (cx + rr.uniform(1, 5), cy - hy - rr.uniform(1, 3), z + 0.15), (1.4, 0.9, 0.18), (0, 0, rr.uniform(0, 3)))
    # bench inside
    box('drewno', (cx - hx + 1.0, cy, fz + 1.6), (1.2, 4.0, 0.35))
    for yy in (cy - 1.6, cy + 1.6):
        box('drewno', (cx - hx + 1.0, yy, fz + 0.8), (0.9, 0.35, 1.5))
    # lantern on the intact front corner, still lit
    lantern((cx + hx + 1.4, cy - hy - 0.2, fz + 5.0), bracket=(cx + hx + 0.45, cy - hy, fz + 5.0))
    # charred barrel and a crate
    cyl('wegiel', (cx + hx + 2.6, cy + hy + 1.4, z), 1.05, 2.4, 8, 0.95)
    cyl('metal', (cx + hx + 2.6, cy + hy + 1.4, z + 0.5), 1.08, 0.18, 8)
    cyl('metal', (cx + hx + 2.6, cy + hy + 1.4, z + 1.8), 1.02, 0.18, 8)
    box('zar', (cx + hx + 2.6, cy + hy + 1.4, z + 2.4), (0.9, 0.9, 0.06), (0, 0, 0.4))
    box('drewno', (cx - hx - 1.6, cy - 1.0, z + 0.9), (1.8, 1.8, 1.8), (0, 0, 0.2))
    # barrier: a post with the broken arm across the roadside
    bx, by = -8.6, -57.0
    boxr('drewno', bx - 0.5, bx + 0.5, by - 0.5, by + 0.5, z - 1.0, z + 4.2)
    box('metal', (bx, by, z + 3.6), (1.1, 1.1, 0.3))
    beam('drewno', (bx + 0.6, by, z + 3.6), (bx + 4.6, by - 0.2, z + 3.3), 0.55)        # stub still on the pivot
    burnt_beam((bx + 4.6, by - 0.2, z + 3.3), (bx + 6.0, by - 0.25, z + 3.1), 0.5, broken_end=True, ash=False, seed=36)
    # the rest of the arm lies on the roadside, painted bands still visible
    beam('drewno', (bx + 6.8, by - 2.5, z + 0.3), (bx + 13.5, by - 4.0, z + 0.3), 0.5)
    for k in range(3):
        f = 0.2 + 0.3 * k
        p = Vector((bx + 6.8, by - 2.5, z + 0.3)).lerp(Vector((bx + 13.5, by - 4.0, z + 0.3)), f)
        box_dir('kamien_j', p, (6.7, -1.5, 0), 0.9, 0.56, 0.56)
    LIGHTS.append(((cx + hx * 0.7, cy + hy, fz + H - 1.1), 25, 6, 'ember'))


def waymarker():
    """A stone waymarker toppled at the fork (road / path to the ford): broken stump + the shaft lying on the bank
    with its carved arrow and iron lantern hook; the wooden arm sign lies beside it."""
    rr = random.Random(44)
    sx0, sy0, z = 10.6, -60.5, BANK_Z
    # stump with a jagged top
    pts = [(sx * 0.95, sy * 0.95, -0.6) for sx in (-1, 1) for sy in (-1, 1)]
    pts += [(-0.95, -0.95, 1.7), (0.95, -0.95, 1.2), (0.95, 0.95, 0.9), (-0.95, 0.95, 1.5), (0.0, -0.2, 1.9)]
    hull('kamien', pts, mtx((sx0, sy0, z)))
    boxr('kamien_c', sx0 - 1.4, sx0 + 1.4, sy0 - 1.4, sy0 + 1.4, z - 0.6, z + 0.35)
    # the fallen shaft: 1.8 square, 8 long, pyramid cap, lying toward +X/-Y, slightly sunk and rolled
    a = Vector((sx0 + 1.6, sy0 - 0.8, z + 0.75))
    d = Vector((0.93, -0.37, 0.03)).normalized()
    b_ = a + d * 7.2
    beam('kamien', a, b_, 1.8, 1.8, roll=0.12)
    M, L = beam_m(a, b_, 1.8, roll=0.12)
    hull('kamien_c', [M @ Vector((sx * 1.05, sy * 1.05, L / 2)) for sx in (-1, 1) for sy in (-1, 1)] +
         [M @ Vector((sx * 1.05, sy * 1.05, L / 2 + 0.35)) for sx in (-1, 1) for sy in (-1, 1)] + [M @ Vector((0, 0, L / 2 + 1.6))])
    # broken base end (jagged) and a collar course
    hull('kamien', [M @ Vector((sx * 0.9, sy * 0.9, -L / 2)) for sx in (-1, 1) for sy in (-1, 1)] +
         [M @ Vector((-0.9, -0.9, -L / 2 - 0.6)), M @ Vector((0.9, 0.6, -L / 2 - 0.35)), M @ Vector((0.2, 0.9, -L / 2 - 0.8))])
    for zf in (0.15, -0.3):
        hull('kamien_j', [M @ Vector((sx * 1.0, sy * 1.0, zf * L + dz)) for sx in (-1, 1) for sy in (-1, 1) for dz in (-0.3, 0.3)])
    # carved arrow plate on the face now looking up (local +X face after the roll ~ world up)
    up_l = M.to_3x3().inverted() @ Vector((0, 0, 1))
    ax = 'x' if abs(up_l.x) > abs(up_l.y) else 'y'
    sgn = 1 if (up_l.x if ax == 'x' else up_l.y) > 0 else -1
    arrow = [(-0.5, -2.2), (0.5, -2.2), (0.5, 0.6), (1.0, 0.6), (0.0, 2.0), (-1.0, 0.6), (-0.5, 0.6)]
    for (u0, v0), (u1, v1) in zip(arrow, arrow[1:] + arrow[:1]):
        if ax == 'x':
            p0, p1 = M @ Vector((sgn * 0.92, u0 * 0.55, v0 * 0.9)), M @ Vector((sgn * 0.92, u1 * 0.55, v1 * 0.9))
        else:
            p0, p1 = M @ Vector((u0 * 0.55, sgn * 0.92, v0 * 0.9)), M @ Vector((u1 * 0.55, sgn * 0.92, v1 * 0.9))
        beam('metal', p0, p1, 0.14, 0.14)
    # bent iron hook near the cap
    hk = M @ Vector((0, 0, L / 2 - 0.6))
    beam('metal', hk, hk + Vector((0.1, -0.2, 1.6)), 0.16)
    beam('metal', hk + Vector((0.1, -0.2, 1.6)), hk + Vector((0.9, -0.5, 1.4)), 0.14)
    # wooden arm sign (arrow-shaped board) lying in the grass, one end charred
    cA = (sx0 - 1.0, sy0 - 3.6, z + 0.2)
    prism('drewno', [(-2.6, -0.4), (1.8, -0.4), (1.8, -0.8), (3.0, 0.0), (1.8, 0.8), (1.8, 0.4), (-2.6, 0.4)], 0.22,
          mtx(cA, (math.pi / 2, 0, 0.5)))
    prism('wegiel', [(-3.2, -0.4), (-2.6, -0.4), (-2.6, 0.4), (-3.4, 0.3)], 0.2, mtx(cA, (math.pi / 2, 0, 0.5)))
    # a few chips of stone around
    for k in range(4):
        rock('kamien', (sx0 + rr.uniform(-2, 3), sy0 + rr.uniform(-2.5, 1.5), z + 0.1), (0.5, 0.4, 0.3), 470 + k, 7)


def wastes_bank_props():
    """A burnt cart wheel and scorched posts on the Wastes side, and the ford's far lantern."""
    rr = random.Random(55)
    # a scorched mile post at the far bridgehead
    for k, (x, y) in enumerate(((-11.0, 50.0), (-12.5, 56.0))):
        h = rr.uniform(2.5, 4.0)
        boxr('wegiel', x - 0.45, x + 0.45, y - 0.45, y + 0.45, BANK_Z - 1.0, BANK_Z + h)
        splinters((x, y, BANK_Z + h), (0, 0, 1), 0.9, rr)
    # broken cart wheel leaning on a rock
    c = Vector((12.5, 48.0, BANK_Z + 1.6))
    rock('kamien_c', (13.6, 48.4, BANK_Z + 0.4), (1.6, 1.4, 1.2), 560, 9)
    tilt = (0.0, math.radians(68), 0.3)
    Mw = mtx(c, tilt)
    n = 10
    for i in range(n):
        if i in (3, 4):
            continue
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        beam('wegiel', Mw @ Vector((1.6 * math.cos(a0), 1.6 * math.sin(a0), 0)), Mw @ Vector((1.6 * math.cos(a1), 1.6 * math.sin(a1), 0)), 0.28, 0.32)
    for i in range(0, n, 2):
        if i == 4:
            continue
        a0 = 2 * math.pi * (i + 0.5) / n
        beam('wegiel', Mw @ Vector((0, 0, 0)), Mw @ Vector((1.5 * math.cos(a0), 1.5 * math.sin(a0), 0)), 0.18)
    cyl('metal', c, 0.35, 0.5, 6, rot=tilt)


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def bank_z(y):
    a = abs(y)
    if a >= 42:
        return BANK_Z
    if a <= 32:
        return -1.0
    return -1.0 + (a - 32) * (BANK_Z + 1.0) / 10.0


def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    # river bed and the water plane
    boxr('c_bed', -600, 600, -40, 40, -4.0, -3.0)
    boxr('c_water', -600, 600, -36, 36, -0.08, 0.0)
    # banks: prism along X (profile in YZ), forest bank grassy, the wastes bank ashen
    for s, top, slope in ((-1, 'c_grass', 'c_ground'), (1, 'c_ash', 'c_ash2')):
        prof = [(s * 31.0, -3.5), (s * 32.0, -1.0), (s * 42.0, BANK_Z), (s * 700.0, BANK_Z), (s * 700.0, -3.5)]
        bb = bmesh.new()
        for (ya, za), (yb, zb) in zip(prof, prof[1:]):
            pass
        hull(slope, [(x, s * 31.0, -3.5) for x in (-600, 600)] + [(x, s * 32.0, -1.0) for x in (-600, 600)] +
             [(x, s * 42.0, BANK_Z - 0.02) for x in (-600, 600)] + [(x, s * 42.0, -3.5) for x in (-600, 600)])
        boxr(top, -600, 600, min(s * 42.0, s * 700.0), max(s * 42.0, s * 700.0), -3.5, BANK_Z - 0.02)
        bb.free()
        # shoreline rocks
        for k in range(30):
            x = rr.uniform(-160, 160)
            if abs(x) < 10 or abs(x - FORD_X) < 7:
                continue
            y = s * rr.uniform(31, 38)
            rock('c_rock' if k % 2 else 'c_rock2', (x, y, bank_z(y) - 0.3), (rr.uniform(1.5, 3.5), rr.uniform(1.5, 3.0), rr.uniform(1.0, 2.2)), 700 + k + 50 * s, 9)
    # road (dirt) on both banks, the path down to the ford on both sides
    for s, m in ((-1, 'c_road'), (1, 'c_ash2')):
        boxr(m, -7.2, 7.2, min(s * 49.5, s * 700), max(s * 49.5, s * 700), BANK_Z - 0.02, BANK_Z + 0.04)
        # path: from the road fork to the top of the timber steps
        x_ford = FORD[0][0] if s < 0 else FORD[-1][0]
        p0 = Vector((7.0, s * 64.0, BANK_Z + 0.05))
        p1 = Vector((x_ford + s * 2.4, s * 44.5, BANK_Z + 0.05))
        d = (p1 - p0)
        n_ = Vector((-d.y, d.x, 0)).normalized()
        hull(m, [p0 + n_ * 3.0, p0 - n_ * 3.0, p1 + n_ * 3.0, p1 - n_ * 3.0, p0 + n_ * 3.0 - Vector((0, 0, 0.1)), p1 - n_ * 3.0 - Vector((0, 0, 0.1))])
        # down the slope beside the steps
        for j in range(6):
            ya = s * (42.5 - j * 1.8)
            yb = s * (42.5 - (j + 1) * 1.8)
            xa = x_ford + s * 0.6 * max(0, 4 - j)
            hull(m, [(xa - 3.0, ya, bank_z(ya) + 0.04), (xa + 3.0, ya, bank_z(ya) + 0.04), (xa - 3.0, yb, bank_z(yb) + 0.04),
                     (xa + 3.0, yb, bank_z(yb) + 0.04), (xa - 3.0, ya, bank_z(ya) - 0.2), (xa + 3.0, yb, bank_z(yb) - 0.2)])
    # forest bank: dark pines (style C), clear of the road, the path and the guard post
    placed = 0
    for k in range(600):
        if placed >= 70:
            break
        x = rr.uniform(-170, 170)
        y = -rr.uniform(48, 190)
        if abs(x) < 16 or (abs(x - 12) < 12 and y > -75) or (abs(x + 15) < 9 and y > -60):
            continue
        if (-30 < x < 50 and y > -88) or (x > -5 and y > -150):
            continue
        sc_ = rr.uniform(1.0, 1.8)
        z = BANK_Z
        cyl('c_trunk', (x, y, z), 0.55 * sc_, 2.2 * sc_, 5)
        for i, (rad, zz) in enumerate(((3.6, 1.6), (2.9, 4.3), (2.1, 6.9), (1.3, 9.2))):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * sc_), rad * sc_, 3.8 * sc_, 6, 0.0)
        placed += 1
    # forest bank foreground: mossy boulders and low juniper bushes beside the road and the path (not on them)
    for k in range(60):
        x = rr.uniform(-60, 90)
        y = -rr.uniform(46, 120)
        on_road = abs(x) < 10
        on_path = abs(x - (7.0 + (FORD[0][0] - 4.6) * (y + 64.0) / 19.5)) < 6 and -66 < y < -44
        if on_road or on_path or (-22 < x < -6 and y > -60) or (6 < x < 22 and -68 < y < -54):
            continue
        if k % 3 or y > -85:
            if rr.random() < 0.5:
                continue
            rock('c_rock' if k % 2 else 'c_rock2', (x, y, BANK_Z + 0.2), (rr.uniform(1.2, 2.8), rr.uniform(1.0, 2.2), rr.uniform(0.8, 1.8)), 3300 + k, 10)
            rock('c_grass', (x, y, BANK_Z + 1.0), (1.2, 1.0, 0.5), 3400 + k, 8)
        else:
            sc_ = rr.uniform(0.6, 0.9)
            for j in range(3):
                cyl('c_pine' if j % 2 else 'c_pine2', (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), BANK_Z - 0.2), rr.uniform(1.2, 1.9) * sc_, rr.uniform(1.6, 2.8) * sc_, 6, 0.0)
    # wastes bank: dead burnt trees (trunk + 2-3 bare branches), ash mounds
    for k in range(40):
        x = rr.uniform(-150, 150)
        y = rr.uniform(52, 200)
        if abs(x) < 12 or abs(x - 20) < 9 and y < 70:
            continue
        h = rr.uniform(6, 13)
        base = Vector((x, y, BANK_Z - 0.3))
        top = base + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), h))
        beam('c_dead', base, top, 0.9, 0.9)
        for j in range(rr.randint(2, 3)):
            p = base.lerp(top, rr.uniform(0.45, 0.85))
            a = rr.uniform(0, 6.28)
            beam('c_dead', p, p + Vector((math.cos(a) * 3, math.sin(a) * 3, rr.uniform(1.5, 3))), 0.4)
    # far: dark forest highlands behind (-Y) and the volcano on the horizon (+Y) with a glowing crater and smoke
    for k in range(10):
        x = -500 + k * 110 + rr.uniform(-30, 30)
        rock('c_far' if k % 2 else 'c_far2', (x, -620 + rr.uniform(-40, 40), 0), (rr.uniform(110, 150), 80, rr.uniform(110, 180)), 2000 + k, 16, flat=0.05)
    for k in range(8):
        x = -500 + k * 140 + rr.uniform(-30, 30)
        if abs(x + 380) < 300:
            continue
        rock('c_far2', (x, 900 + rr.uniform(-60, 60), 0), (rr.uniform(130, 170), 90, rr.uniform(70, 120)), 2100 + k, 16, flat=0.05)
    vx, vy, k_ = -380.0, 1800.0, 1.5
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        pts.append((vx + k_ * 260 * math.cos(a) * rr.uniform(0.9, 1.1), vy + k_ * 200 * math.sin(a), -5))
        pts.append((vx + k_ * 120 * math.cos(a) * rr.uniform(0.8, 1.1), vy + k_ * 95 * math.sin(a), k_ * rr.uniform(70, 110)))
        pts.append((vx + k_ * 44 * math.cos(a), vy + k_ * 36 * math.sin(a), k_ * rr.uniform(165, 185)))
    hull('c_volc', pts)
    cyl('c_lava', (vx, vy, k_ * 168), k_ * 34, 3, 12, k_ * 34)
    # the 5-stud figure on a ford stone (shot 3): stone index 4
    fx, fy, r, top = FORD[4]
    fx += 0.6
    z0 = top
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, z0, z0 + 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, z0, z0 + 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, z0 + 2.2, z0 + 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, z0 + 2.0, z0 + 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, z0 + 2.0, z0 + 3.9)
    box('c_man', (fx, fy, z0 + 4.5), (0.8, 0.8, 1.0))
    BM = keep


# ---------------------------------------------------------------- materials, objects, export, render
def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname.split(':')[-1], pal[mname.split(':')[-1]]))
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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def water_material():
    m = bpy.data.materials.get('c_water')
    nt = m.node_tree
    p = nt.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value = 0.22
    out = nt.nodes.get('Material Output')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = 0.22
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    for nm, st in (('c_lava', 2.2),):
        mm = bpy.data.materials.get(nm)
        if mm:
            pp = mm.node_tree.nodes.get('Principled BSDF')
            pp.inputs['Emission Color'].default_value = (*lin(CTX[nm]), 1)
            pp.inputs['Emission Strength'].default_value = st


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.25
    setup_world()
    water_material()
    # render only: embers glow from inside (AgX turns lit orange white)
    for nm, st in (('zar', 4.5),):
        fm = bpy.data.materials.get(nm)
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.01, 0.0, 1)
        pn.inputs['Emission Strength'].default_value = st
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.8
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(28)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(30)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad, kind) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = (1.0, 0.66, 0.34) if kind == 'lamp' else (1.0, 0.38, 0.12)
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    # the volcano crater glow
    L = bpy.data.lights.new('volc', 'POINT')
    L.energy = 4e6
    L.color = (1.0, 0.4, 0.15)
    o = bpy.data.objects.new('volc', L)
    o.visible_glossy = False
    o.location = (-380, 1800, 300)
    sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    f4 = FORD[3]
    shots = [
        # (1) approach along the road from the Forest, a little above eye height
        ((34.0, -96.0, 30.0), (4.0, -4.0, 12.0), 30),
        # (2) 3/4 from the downstream Forest side, above (game camera ~35 deg)
        ((70.0, -76.0, 50.0), (4.0, -10.0, 1.0), 30),
        # (3) player height on the ford stones, looking across toward the Wastes; the burnt bridge on the left
        ((FORD[2][0] + 2.0, FORD[2][1] - 4.5, FORD[2][3] + 6.6), (FORD[4][0] - 7.0, FORD[4][1] + 10.0, 3.6), 22),
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_raw_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for s, sd in ((-1, 1), (1, 2)):
        abutment(s, 200 + sd)
    pier(-PIER_Y, False, 300)
    pier(PIER_Y, True, 310)
    bridge_spans()
    ford()
    lantern_post((FORD[0][0] + 5.2, -45.0, BANK_Z), (-1, 0), 1)
    lantern_post((FORD[-1][0] - 5.0, 45.5, BANK_Z), (1, 0), 2)
    guard_post()
    waymarker()
    wastes_bank_props()
    sc = bpy.context.scene
    model = bpy.data.collections.new('spalony_brod')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'brod_', PAL, model)
    n = tris(objs)
    co = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'MATERIALS', len(objs), 'BBOX', [round(min(c[i] for c in co), 1) for i in range(3)],
          [round(max(c[i] for c in co), 1) for i in range(3)])
    print('LIGHTS', [(tuple(round(c, 1) for c in p), k) for p, w, r, k in LIGHTS])
    print('FORD', [(round(x, 1), round(y, 1), round(2 * r * 0.77, 1), round(t, 2)) for x, y, r, t in FORD])
    for o in objs:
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
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
