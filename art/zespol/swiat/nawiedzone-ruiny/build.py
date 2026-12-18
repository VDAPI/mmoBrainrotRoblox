"""Nawiedzone Ruiny v01 (swiat.nawiedzone-ruiny): the haunted ruins of an old stone manor in Mroczny Bór.

The home of the ghost monsters: a big ruined manor compound (about 112 x 100 studs inside its broken curtain wall,
124 x 114 with the ground) with wide open courtyards for floating ghosts. Zones:
- the front: a ruined gatehouse (one tall broken tower, one stump, a standing round arch, a fallen door leaf);
- the overgrown courtyard in the middle with a dry octagonal fountain (cracked basin, broken bowls, dead leaves);
- the collapsed great hall at the back: round-arched windows, a big cold manor fireplace in the west gable glowing
  with ghost fire, one surviving roof truss and a scrap of slate roof, the huge ridge beam fallen diagonally from the
  north wall to the floor, rafters and slates on the flagstones, the east wall gone with an old tree growing in it;
- the half-standing round tower (west-back): jagged top, a few merlons, slit windows, broken floor joists;
- the east arcade (broken colonnade with round arches, fallen drums) and an overgrown garden with a well;
- the old graveyard (west-front): leaning round-topped stones, blank or with invented marks (ring-and-dot, wave,
  three dots: no crosses, no real religious signs), two chest tombs (one lid slid off), a bent iron fence, a dead tree;
- the crypt entrance (east-back): stairs going down into a stone-lined cut to a dark doorway (decor only);
- a ruined outbuilding (west), rubble everywhere, roots and ivy over the stones, cold blue-green ghost lanterns,
  floating wisps and low fog patches (`mgla`, meant to be semi-transparent in the game).

Units: 1 Blender unit = 1 stud. Origin = middle of the courtyard at about ground level. Blender Z up, GLB Y up.
The gatehouse faces Blender -Y (= glTF +Z). One mesh per material, named ruiny_<material>; a 1-stud marker cube
`world_haunted_ruins_01__ref` sits at the origin.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 24] [--shots 1234] [--threads 1]

Writes <ver>.glb and <ver>_1.png (approach to the gatehouse), <ver>_2.png (3/4 game camera), <ver>_3.png (player eye
in the courtyard, 5-stud figure), <ver>_4.png (plan from above, for the montage). Forest, far peaks, the ghosts and
the figures are render-only.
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
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
MARKER = 'world_haunted_ruins_01__ref'


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- palette (style C, cool dusk; Mroczny Bór)
PAL = {
    # ground
    'trawa': '#3D5334', 'trawa2': '#34492F', 'mech': '#4B6436', 'ziemia': '#4A4034', 'ziemia2': '#3B342C',
    'plyty': '#5C5E5E', 'liscie': '#6A5536', 'mrok': '#06070A',
    # stone (cold grey, a greenish mossy stone)
    'k_mid': '#686B6F', 'k_dark': '#55585C', 'k_light': '#7E8185', 'k_ziel': '#5C6559', 'dachowka': '#3A3F48',
    # old timber, iron
    'belki': '#3E332A', 'belki2': '#544A40', 'zelazo': '#26272C',
    # plants
    'bluszcz': '#2D4A31', 'bluszcz2': '#3E5C35', 'kora': '#3A3129', 'kora2': '#2C261F', 'listowie': '#24402E',
    'listowie2': '#2E4D33', 'trawa_k': '#56683C',
    # faded cloth
    'sztandar': '#2E3E48', 'sztandar2': '#43384A',
    # glow: ghost fire / lantern cores, faint carved marks, floating wisps
    'duch': '#6CFFD8', 'duch2': '#78C8FF', 'znak': '#9CFFE0', 'ognik': '#D4FFF6',
    # fog patches (semi-transparent in the game)
    'mgla': '#9DB8C6',
}
EMIT = {'duch': 2.2, 'duch2': 1.8, 'znak': 1.2, 'ognik': 2.6}
ROUGH = {'zelazo': 0.5, 'sztandar': 0.95, 'sztandar2': 0.95}
CTX = {'c_ground': '#33492F', 'c_pine': '#1D3828', 'c_pine2': '#23402C', 'c_trunk': '#30261D', 'c_dead': '#3E3630',
       'c_rock': '#575A5E', 'c_far': '#34405A', 'c_far2': '#3E4A68', 'c_snow': '#D6E0EC', 'c_man': '#3C4560',
       'c_ghost': '#BFFFF0', 'c_road': '#4A4136'}

GREEN = (0.42, 1.0, 0.85)       # ghost lantern light
BLUE = (0.5, 0.8, 1.0)

# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
LIGHTS = []   # (pos, W, colour, game range)
FOG = []      # (x, y, z, r): fog emitters for the game (and the fog patches)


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


def boxM(m, M, c, s):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    b = bm(m)
    vs = [b.verts.new(M @ (Vector(c) + Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def box(m, c, s, rot=(0, 0, 0)):
    boxM(m, mtx(c, rot), (0, 0, 0), s)


def boxr(m, x0, x1, y0, y1, z0, z1):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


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
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def pole(m, a, b_, r, n=6, r2=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append(a + q @ Vector((r * math.cos(an), r * math.sin(an), 0)))
        pts.append(b_ + q @ Vector((r2 * math.cos(an), r2 * math.sin(an), 0)))
    hull(m, pts)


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


def rock(m, c, s, seed, n=11, flat=0.0, rot=None):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28)) if rot is None else rot))


def quad(m, q, out):
    b = bm(m)
    f = b.faces.new([b.verts.new(Vector(v)) for v in q])
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()


def tube(m, pts, radii, n=5):
    """A tapering curved tube (root, branch) through pts; ends in a point when the last radius is 0."""
    b = bm(m)
    rings = []
    pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        r = radii[i]
        if r <= 0.001:
            rings.append([b.verts.new(p)])
        else:
            rings.append([b.verts.new(p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r)
                          for k in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        if len(rb) == 1:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[0]])
        else:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]])


def seg_dist(p, a, b):
    p, a, b = Vector((p[0], p[1])), Vector((a[0], a[1])), Vector((b[0], b[1]))
    d = b - a
    t = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
    return (p - (a + d * t)).length


# ---------------------------------------------------------------- layout
GX = (-62.0, 62.0)
GY = (-57.0, 57.0)
WX, WY0, WY1 = 56.0, -50.0, 50.0           # curtain wall: x +-56, y -50..50
HALL = (-22.0, 22.0, 14.0, 40.0)           # great hall outer walls x0, x1, y0, y1
TOWER = (-44.0, 36.0, 6.2)                 # round tower centre, outer radius
FOUNT = (0.0, -16.0)                       # dry fountain
CRYPT = (38.0, 46.0, 26.0, 40.0)           # crypt cut (hole in the ground) x0, x1, y0, y1
ARC_X = 34.0                               # east arcade columns
ARC_Y = [-30.0 + 6.4 * i for i in range(7)]
GRAVE = (-40.0, -28.0)                     # graveyard middle
OUTB = (-50.0, -36.0, 2.0, 18.0)           # west outbuilding
WELL = (47.0, -12.0)


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def base(x, y):
    h = 0.022 * y + 0.5 * math.sin(x * 0.07 + 0.3) * math.cos(y * 0.06 + 1.0) + 0.22 * math.sin(x * 0.19 + y * 0.11)
    r = max(abs(x) / (WX + 2), abs(y - 0) / (WY1 + 2))
    h += 2.2 * smooth(0.98, 1.1, r) * (0.6 + 0.4 * math.sin(math.atan2(y, x) * 3 + 0.5))
    return h


# flat zones: rect (x0, x1, y0, y1, falloff) levelled to the base height at their middle
FLATS = [(HALL[0] - 1, HALL[1] + 1, HALL[2] - 1, HALL[3] + 1, 4.0),
         (CRYPT[0] - 3, CRYPT[1] + 3, CRYPT[2] - 3, CRYPT[3] + 6, 3.0),
         (TOWER[0] - 8, TOWER[0] + 8, TOWER[1] - 8, TOWER[1] + 8, 3.0),
         (FOUNT[0] - 8, FOUNT[0] + 8, FOUNT[1] - 8, FOUNT[1] + 8, 4.0)]


def _rect_w(x, y, f):
    x0, x1, y0, y1, fo = f
    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)
    return 1 - smooth(0, fo, math.hypot(dx, dy))


def ground(x, y):
    h = base(x, y)
    for f in FLATS:
        w = _rect_w(x, y, f)
        if w > 0:
            h = h * (1 - w) + base((f[0] + f[1]) / 2, (f[2] + f[3]) / 2) * w
    return h


HF = ground(0, 27)                          # hall floor
CF = ground(42, 33)                         # crypt top
TF = ground(*TOWER[:2])


def path_pts():
    return [
        ([(0.0, -58.0), (0.0, -24.0)], 2.2),                 # gate -> fountain
        ([(0.0, -8.0), (0.0, 15.0)], 2.2),                   # fountain -> hall door
        ([(-6.5 * math.cos(a), FOUNT[1] + 6.5 * math.sin(a)) for a in [i * math.pi / 8 for i in range(17)]], 1.4),
        ([(6.0, -16.0), (20.0, -14.0), (34.0, -12.0)], 1.3),   # to the arcade
        ([(-6.0, -16.0), (-20.0, -20.0), (-32.0, -26.0)], 1.3),  # to the graveyard
        ([(8.0, 6.0), (24.0, 14.0), (36.0, 22.0), (42.0, 24.0)], 1.1),  # to the crypt
        ([(-8.0, 6.0), (-26.0, 12.0), (-38.0, 22.0), (-40.0, 30.0)], 1.1),  # to the tower
    ]


PATHS = path_pts()


def path_d(x, y):
    best = 1e9
    for pts, hw in PATHS:
        for a, b_ in zip(pts, pts[1:]):
            best = min(best, seg_dist((x, y), a, b_) - hw)
    return best


MATS = ['trawa', 'trawa2', 'mech', 'ziemia', 'ziemia2', 'plyty', 'liscie']


def in_crypt(x, y):
    return CRYPT[0] < x < CRYPT[1] and CRYPT[2] < y < CRYPT[3]


def ground_mesh():
    xs = sorted(set([round(GX[0] + i * 3.1, 2) for i in range(41)] + [CRYPT[0], CRYPT[1], GX[1]]))
    ys = sorted(set([round(GY[0] + i * 3.1, 2) for i in range(38)] + [CRYPT[2], CRYPT[3], GY[1]]))
    xs = [x for x in xs if GX[0] <= x <= GX[1]]
    ys = [y for y in ys if GY[0] <= y <= GY[1]]
    rr = random.Random(5)
    b = bmesh.new()
    grid = []
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            edge = i in (0, len(xs) - 1) or j in (0, len(ys) - 1)
            fixed = edge or x in (CRYPT[0], CRYPT[1]) or y in (CRYPT[2], CRYPT[3])
            jx = 0 if fixed else rr.uniform(-0.4, 0.4)
            jy = 0 if fixed else rr.uniform(-0.4, 0.4)
            px, py = x + jx, y + jy
            z = ground(px, py)
            if not fixed:
                z += rr.uniform(-0.1, 0.1)
            if edge:
                z -= 1.2
            row.append(b.verts.new((px, py, z)))
        grid.append(row)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if in_crypt(cx, cy):
                continue
            b.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    lay = b.faces.layers.int.new('mat')
    for f in b.faces:
        c = f.calc_center_median()
        x, y = c.x, c.y
        pd = path_d(x, y) + rr.uniform(-0.5, 0.5)
        inhall = HALL[0] + 1 < x < HALL[1] - 1 and HALL[2] + 1 < y < HALL[3] - 1
        rf = math.hypot(x - FOUNT[0], y - FOUNT[1])
        if inhall:
            m = 'plyty' if rr.random() < (0.72 if x < 10 else 0.45) else rr.choice(('mech', 'trawa2', 'ziemia2', 'liscie'))
        elif pd < 0 and (abs(x) < 3 or rf < 8.5):
            m = 'plyty' if rr.random() < 0.7 else rr.choice(('mech', 'ziemia'))
        elif pd < 0:
            m = 'ziemia' if rr.random() < 0.8 else 'ziemia2'
        elif rf < 5.0:
            m = 'ziemia2' if rr.random() < 0.6 else 'liscie'
        elif pd < 1.2 and rr.random() < 0.45:
            m = 'ziemia2'
        elif math.hypot(x - GRAVE[0], y - GRAVE[1]) < 13 and rr.random() < 0.35:
            m = rr.choice(('ziemia2', 'liscie', 'mech'))
        else:
            m = rr.choice(('trawa', 'trawa', 'trawa2', 'mech' if rr.random() < 0.35 else 'trawa2'))
        f[lay] = MATS.index(m)
    for m in MATS:
        sub = bmesh.new()
        vm = {}
        for f in b.faces:
            if MATS[f[lay]] != m:
                continue
            vs = []
            for v in f.verts:
                if v not in vm:
                    vm[v] = sub.verts.new(v.co)
                vs.append(vm[v])
            sub.faces.new(vs)
        if len(sub.faces):
            merge(sub, m)
        else:
            sub.free()
    b.free()


# ---------------------------------------------------------------- masonry
STONES = ('k_mid', 'k_mid', 'k_mid', 'k_mid', 'k_dark', 'k_dark', 'k_light', 'k_ziel')
SEGS = {}       # wall name -> [(p0, p1, ztop, normal, t)]


def stone(rr):
    return rr.choice(STONES)


def wall(name, a, b_, t, prof, seed, opens=(), seg=2.0, zfix=None, moss=0.25):
    """A ruined wall from a to b (xy), thickness t; prof(s) gives its height at s in 0..1. Built of segments with
    stepped, chipped tops in mixed stone. opens = [(s0, s1, sill, top)] in studs along the wall: the segment is cut
    out between sill and top (a door has sill 0; a lintel/arch above is added by the caller)."""
    rr = random.Random(seed)
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    d = b_ - a
    L = d.length
    u = d.normalized()
    nrm = Vector((-u.y, u.x, 0))
    yaw = math.atan2(u.y, u.x)
    segs = []
    # split points: regular + the opening edges
    cuts = {0.0, L}
    s = 0.0
    while s < L:
        s += seg * rr.uniform(0.75, 1.25)
        if s < L - 0.6:
            cuts.add(round(s, 3))
    for o in opens:
        cuts.add(o[0])
        cuts.add(o[1])
    cuts = sorted(c for c in cuts if 0 <= c <= L)
    cuts = [c for i, c in enumerate(cuts) if i == 0 or c - cuts[i - 1] > 0.25]
    for s0, s1 in zip(cuts, cuts[1:]):
        sm = (s0 + s1) / 2
        h = prof(sm / L)
        if h <= 0.05:
            continue
        h = max(0.4, h + rr.uniform(-0.45, 0.45))
        p = a + u * sm
        zb = (zfix if zfix is not None else min(ground(*(a + u * s0).xy), ground(*(a + u * s1).xy))) - 0.6
        tt = t * rr.uniform(0.96, 1.04)
        pieces = [(zb, zb + 0.6 + h)]
        for o in opens:
            if o[0] - 1e-3 <= s0 and s1 <= o[1] + 1e-3:
                pieces = []
                if o[2] > 0:
                    pieces.append((zb, zb + 0.6 + min(h, o[2])))
                if h > o[3] + 0.3:
                    pieces.append((zb + 0.6 + o[3], zb + 0.6 + h))
        M = mtx((p.x, p.y, 0), (0, 0, yaw))
        for z0, z1 in pieces:
            hx = (s1 - s0) / 2
            # courses: a tall piece is laid in two or three courses of different stone, each a hair inset
            nc = 1 if z1 - z0 < 4.5 else (2 if z1 - z0 < 11 else 3)
            zc = [z0] + sorted(rr.uniform(z0 + (z1 - z0) * (k + 0.7) / nc - 0.6, z0 + (z1 - z0) * (k + 0.7) / nc + 0.6)
                               for k in range(nc - 1)) + [z1]
            for k in range(nc):
                m = stone(rr)
                ins = 1.0 - 0.025 * k
                off = rr.uniform(-0.12, 0.12)
                top_ = zc[k + 1]
                pts = [(sx * hx + off, sy * tt / 2 * ins, zc[k]) for sx in (-1, 1) for sy in (-1, 1)]
                if k == nc - 1:
                    # chipped top: the four top corners at slightly different heights
                    pts += [(sx * hx * rr.uniform(0.92, 1.0) + off, sy * tt / 2 * ins * rr.uniform(0.85, 1.0),
                             top_ - rr.uniform(0, 0.35)) for sx in (-1, 1) for sy in (-1, 1)]
                else:
                    pts += [(sx * hx + off, sy * tt / 2 * ins, top_) for sx in (-1, 1) for sy in (-1, 1)]
                hull(m, pts, M)
            if z1 > zb + 2.0 and rr.random() < moss:
                # a moss cap on the top
                hull('mech', [(sx * hx * rr.uniform(0.5, 0.95), sy * tt / 2 * 1.05, z1 - 0.38 + rr.uniform(0, 0.25))
                              for sx in (-1, 1) for sy in (-1, 1)] +
                     [(rr.uniform(-0.3, 0.3) * hx, 0, z1 + 0.08)], M)
        top = pieces[-1][1] if pieces else zb
        segs.append(((a + u * s0).xy, (a + u * s1).xy, top, nrm, t, yaw))
        # a few proud stones on the faces (breaks the flat surface)
        if top > zb + 2.5 and rr.random() < 0.3:
            side = rr.choice((-1, 1))
            zz = rr.uniform(zb + 1.2, top - 0.8)
            q = p + nrm * side * (tt / 2 + 0.05)
            box(stone(rr), (q.x, q.y, zz), (rr.uniform(0.7, 1.3), 0.3, rr.uniform(0.45, 0.7)), (0, 0, yaw))
    SEGS[name] = segs
    return segs


def arch(c, yaw, span, depth, mat_seed, n=7, thick=0.9, broken=0, gap=0.08, keystone=True):
    """A round arch of n voussoirs: centre c = springing-line middle (x, y, z), local X across the span, local Y deep.
    broken removes that many voussoirs from the +X end."""
    rr = random.Random(mat_seed)
    M = mtx(c, (0, 0, yaw))
    r0 = span / 2
    r1 = r0 + thick
    for i in range(n - broken):
        a0 = math.pi * i / n + gap / r1
        a1 = math.pi * (i + 1) / n - gap / r1
        a0, a1 = math.pi - a1, math.pi - a0          # start from the -X side
        pts = []
        for an in (a0, a1):
            for rad in (r0, r1 + (0.15 if keystone and i == n // 2 else 0)):
                for dy in (-depth / 2, depth / 2):
                    pts.append((rad * math.cos(an), dy, rad * math.sin(an)))
        hull('k_light' if rr.random() < 0.45 else 'k_mid', pts, M)


def rubble(c, r, n, seed, blocks=True, z=None):
    rr = random.Random(seed)
    x, y = c
    zz = ground(x, y) if z is None else z
    rock(rr.choice(('k_dark', 'k_mid')), (x, y, zz - 0.3), (r, r * rr.uniform(0.6, 0.9), r * 0.35), seed, 10, flat=0.3)
    for k in range(n):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(0.2, 1.15) * r
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        s = rr.uniform(0.7, 1.6)
        pz = (ground(px, py) if z is None else z) + s * 0.25 + max(0, (1 - d / r)) * r * 0.25
        if blocks:
            box(stone(rr), (px, py, pz), (s * rr.uniform(1.0, 1.6), s, s * rr.uniform(0.55, 0.8)),
                (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3.14)))
        else:
            rock(stone(rr), (px, py, pz), (s, s * 0.8, s * 0.6), seed * 31 + k, 8)


def ivy_on(segs, count, seed, side=None, minh=2.5):
    """Ivy curtains draped from the tops of `count` segments of a wall (leaf diamonds a hair off the face)."""
    rr = random.Random(seed)
    cand = [s for s in segs if s[2] - ground(*s[0]) > minh]
    rr.shuffle(cand)
    for p0, p1, top, nrm, t, yaw in cand[:count]:
        sd = side if side is not None else rr.choice((-1, 1))
        n_ = Vector(nrm) * sd
        u = (Vector((p1.x, p1.y, 0)) - Vector((p0.x, p0.y, 0))).normalized()
        gz = ground(*((p0 + p1) / 2))
        for k in range(rr.randint(2, 3)):
            s = rr.uniform(0, 1)
            base_ = Vector((p0.x, p0.y, 0)).lerp(Vector((p1.x, p1.y, 0)), s) + n_ * (t / 2 + 0.07)
            length = rr.uniform(0.45, 1.0) * (top - gz)
            z = top - 0.1
            while z > top - length:
                off = rr.uniform(-0.45, 0.45)
                c = base_ + u * off
                sz = rr.uniform(0.55, 0.95)
                ang = rr.uniform(0, 6.28)
                d1 = (u * math.cos(ang) + Vector((0, 0, 1)) * math.sin(ang)) * sz
                d2 = (u * -math.sin(ang) + Vector((0, 0, 1)) * math.cos(ang)) * sz * 0.6
                cc = Vector((c.x, c.y, z))
                quad(rr.choice(('bluszcz', 'bluszcz', 'bluszcz2')),
                     [cc + d1, cc + d2 + n_ * 0.05, cc - d1, cc - d2 + n_ * 0.05], n_)
                z -= rr.uniform(0.5, 0.8)
        # a few leaves over the top
        mid = (p0 + p1) / 2
        hull('bluszcz', [(mid.x + rr.uniform(-0.8, 0.8), mid.y + rr.uniform(-0.5, 0.5), top + rr.uniform(0, 0.25))
                         for _ in range(6)] + [(mid.x, mid.y, top - 0.3)])


# ---------------------------------------------------------------- lanterns, wisps, fog
def ghost_lantern(x, y, seed, h=3.6, rng=18):
    """A stone post with an iron cage lantern burning with cold blue-green ghost light."""
    rr = random.Random(seed)
    z = ground(x, y)
    yaw = rr.uniform(0, 1.5)
    box('k_dark', (x, y, z + 0.2), (1.3, 1.3, 0.8), (0, 0, yaw))
    box(stone(rr), (x, y, z + h / 2), (0.75, 0.75, h), (0, 0, yaw + rr.uniform(-0.05, 0.05)))
    box('k_mid', (x, y, z + h + 0.15), (1.1, 1.1, 0.3), (0, 0, yaw))
    lantern((x, y, z + h + 0.3), yaw)
    LIGHTS.append(((x, y, z + h + 1.0), 140, GREEN, rng))


def lantern(c, yaw, s=1.0, hang=False):
    x, y, z = c
    M = mtx((x, y, z), (0, 0, yaw))
    w = 0.42 * s
    hh = 1.3 * s
    boxM('zelazo', M, (0, 0, 0.06), (1.0 * s, 1.0 * s, 0.12))
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxM('zelazo', M, (sx * w, sy * w, hh / 2), (0.1 * s, 0.1 * s, hh))
    boxM('duch', M, (0, 0, hh * 0.48), (0.5 * s, 0.5 * s, hh * 0.72))
    hull('zelazo', [M @ Vector((sx * 0.6 * s, sy * 0.6 * s, hh)) for sx in (-1, 1) for sy in (-1, 1)] +
         [M @ Vector((0, 0, hh + 0.6 * s))])
    if hang:
        pole('zelazo', M @ Vector((0, 0, hh + 0.55 * s)), M @ Vector((0, 0, hh + 1.1 * s)), 0.06, 4)


def wall_lantern(c, yaw):
    """A lantern hanging from an iron bracket on a wall face (yaw = direction away from the wall)."""
    x, y, z = c
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    p0 = Vector(c)
    p1 = p0 + d * 1.4
    beam('zelazo', p0, p1 + Vector((0, 0, 0.1)), 0.14)
    beam('zelazo', p0 - Vector((0, 0, 0.9)), p0 + d * 0.9 + Vector((0, 0, 0.05)), 0.1)
    lantern((p1.x, p1.y, z - 1.9), yaw, 0.85, hang=True)
    LIGHTS.append(((p1.x, p1.y, z - 1.2), 100, GREEN, 14))


def wisp(c, s, seed):
    """A floating will-o'-wisp: a small glowing faceted orb with a fainter halo shard."""
    rr = random.Random(seed)
    x, y, z = c
    rock('ognik', (x, y, z), (0.32 * s, 0.32 * s, 0.4 * s), seed, 8)
    rock('duch2', (x + rr.uniform(-0.2, 0.2), y, z - 0.45 * s), (0.16 * s, 0.16 * s, 0.3 * s), seed + 1, 6)


def fog(x, y, r, seed, z=None):
    """A low drift of fog: a flat faceted patch hugging the ground (semi-transparent in the game)."""
    rr = random.Random(seed)
    zz = ground(x, y) if z is None else z
    for k in range(3):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, r * 0.4)
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        rad = r * rr.uniform(0.45, 0.75)
        rock('mgla', (px, py, zz + 0.3), (rad, rad * rr.uniform(0.55, 0.9), rr.uniform(0.5, 0.85)), seed * 7 + k, 10,
             flat=0.2)
    FOG.append((x, y, zz + 0.5, r))


# ---------------------------------------------------------------- vegetation
def tuft(x, y, seed, s=1.0):
    rr = random.Random(seed)
    z = ground(x, y)
    for k in range(3):
        a = rr.uniform(0, 6.28)
        cyl(rr.choice(('trawa_k', 'trawa2', 'mech')), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), z - 0.1),
            0.35 * s, rr.uniform(0.9, 1.6) * s, 4, 0.0, (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), a))


def bush(x, y, seed, s=1.0):
    rr = random.Random(seed)
    z = ground(x, y)
    rock(rr.choice(('listowie', 'listowie2')), (x, y, z + 0.5 * s), (1.6 * s, 1.3 * s, 1.1 * s), seed, 12, flat=0.4)
    rock(rr.choice(('listowie2', 'bluszcz2')), (x + 0.7 * s, y + 0.3 * s, z + 0.9 * s), (0.9 * s, 0.8 * s, 0.8 * s),
         seed + 1, 9)


def roots(base_, dirs, seed, r0=0.55):
    """Roots spreading from a trunk base along polylines `dirs` (lists of offsets), tapering to points."""
    rr = random.Random(seed)
    for pts in dirs:
        full = [Vector(base_)] + [Vector(base_) + Vector(p) for p in pts]
        radii = [r0 * (1 - i / len(full)) ** 0.8 for i in range(len(full) - 1)] + [0.0]
        tube(rr.choice(('kora', 'kora2')), full, radii, 5)


def tree(x, y, seed, h=16.0, lean=(0, 0), canopy=True, z=None, r=0.9):
    """An old gnarled tree: crooked trunk, a few branches, dark faceted foliage clumps (or bare when canopy=False)."""
    rr = random.Random(seed)
    zz = ground(x, y) if z is None else z
    pts = [Vector((x, y, zz - 0.5))]
    for k in range(1, 6):
        t = k / 5
        pts.append(Vector((x + lean[0] * t * h + rr.uniform(-0.5, 0.5), y + lean[1] * t * h + rr.uniform(-0.5, 0.5),
                           zz + h * 0.62 * t)))
    tube('kora', pts, [r * 1.25, r, r * 0.85, r * 0.72, r * 0.6, r * 0.45], 6)
    top = pts[-1]
    tips = []
    for k in range(5 if canopy else 6):
        a = 2 * math.pi * k / (5 if canopy else 6) + rr.uniform(-0.3, 0.3)
        p0 = pts[rr.randint(3, 4)]
        L = rr.uniform(0.3, 0.45) * h
        p1 = p0 + Vector((math.cos(a) * L * 0.55, math.sin(a) * L * 0.55, L * rr.uniform(0.25, 0.6)))
        p2 = p1 + Vector((math.cos(a + 0.4) * L * 0.35, math.sin(a + 0.4) * L * 0.35, L * rr.uniform(0.0, 0.4)))
        tube('kora2', [p0, p1, p2], [r * 0.45, r * 0.28, 0.0], 5)
        tips.append(p1)
        tips.append(p2)
        if not canopy:
            p3 = p1 + Vector((math.cos(a - 0.8) * L * 0.3, math.sin(a - 0.8) * L * 0.3, L * 0.3))
            tube('kora2', [p1, p3], [r * 0.2, 0.0], 4)
    if canopy:
        for k, p in enumerate(tips + [top + Vector((0, 0, 2))]):
            s = rr.uniform(2.6, 3.8) * h / 16
            rock(rr.choice(('listowie', 'listowie2')), (p.x, p.y, p.z + 0.6), (s * 1.2, s * 1.1, s * 0.8),
                 seed * 13 + k, 12)
    return pts


# ---------------------------------------------------------------- the great hall
def hall():
    x0, x1, y0, y1 = HALL
    t = 1.6
    zf = HF
    rr = random.Random(41)
    # north wall (back): tall, five round-arched windows, broken down at the east end
    win_n = [(-16.0, 3.4), (-8.0, 3.4), (0.0, 3.4), (8.0, 3.4)]
    opens = [(cx - x0 - w / 2, cx - x0 + w / 2, 4.0, 13.0) for cx, w in win_n]

    def prof_n(s):
        x = x0 + s * (x1 - x0)
        if x < 10:
            return 15.5 - 0.6 * math.sin(x * 0.7)
        return max(0.8, 15.5 - (x - 10) * 1.45) + (1.5 if 12 < x < 14 else 0)
    segs = wall('hall_n', (x0, y1 - t / 2), (x1, y1 - t / 2), t, prof_n, 101, opens, seg=2.2, zfix=zf)
    for cx, w in win_n:
        if prof_n((cx - x0) / (x1 - x0)) > 14:
            arch((cx, y1 - t / 2, zf + 0.6 + 4.0 + 7.4), 0, w, t * 0.9, int(cx * 7) + 3, n=5, thick=0.7)
            box('k_light', (cx, y1 - t / 2 - 0.25, zf + 4.45), (w + 0.6, t + 0.5, 0.35))     # sill
    ivy_on(segs, 7, 11, side=-1)
    ivy_on(segs, 4, 12, side=1)
    # south wall (front): the great door arch, windows; broken low in the middle and east
    win_s = [(-15.0, 3.2), (-8.0, 3.2)]
    door = (0.0, 6.4)
    opens = [(cx - x0 - w / 2, cx - x0 + w / 2, 4.0, 12.5) for cx, w in win_s] + \
            [(door[0] - x0 - door[1] / 2, door[0] - x0 + door[1] / 2, 0.0, 99.0)]

    def prof_s(s):
        x = x0 + s * (x1 - x0)
        if x < -5:
            return 14.0 - (max(0, x + 11) * 0.9 if x > -11 else 0)
        if x < 5.5:
            return 9.4 if abs(x) > 3.1 else 0.0                       # the door piers
        if x < 8:
            return 5.0
        return 2.6 + 1.6 * math.sin(x * 1.3)
    segs = wall('hall_s', (x0, y0 + t / 2), (x1, y0 + t / 2), t, prof_s, 102, opens, seg=2.2, zfix=zf)
    for cx, w in win_s:
        arch((cx, y0 + t / 2, zf + 0.6 + 4.0 + 7.0), 0, w, t * 0.9, int(-cx * 5) + 9, n=5, thick=0.7, broken=1 if cx > -10 else 0)
    # the great door: a deep round arch with a projecting surround (still standing alone)
    arch((0.0, y0 + t / 2 - 0.2, zf + 0.6 + 9.0), 0, door[1], t + 0.8, 77, n=9, thick=1.2)
    for sx in (-1, 1):
        boxr('k_light', min(sx * 3.2, sx * 4.4), max(sx * 3.2, sx * 4.4), y0 - 0.6, y0 + 0.35, zf - 0.6, zf + 9.6)
    wall_lantern((-4.2, y0 - 0.6, zf + 7.8), -math.pi / 2)
    wall_lantern((4.2, y0 - 0.6, zf + 7.8), -math.pi / 2)
    ivy_on(segs, 5, 13, side=-1)
    # west gable: the tallest wall with the stepped gable; south half broken off
    def prof_w(s):
        y = y0 + s * (y1 - y0)
        ym = (y0 + y1) / 2
        g = 15.5 + 7.0 * max(0.0, 1 - abs(y - ym) / 13.0)
        if y < 19:
            return 9.0 + (y - y0) * 0.6
        return g
    segs = wall('hall_w', (x0 + t / 2, y0), (x0 + t / 2, y1), t, prof_w, 103, seg=1.7, zfix=zf)
    ivy_on(segs, 5, 14, side=1)
    # east wall: stumps and a breach, the tree grows out of it
    segs = wall('hall_e', (x1 - t / 2, y0), (x1 - t / 2, y1), t,
                lambda s: 0.0 if 0.35 < s < 0.62 else 1.2 + 2.6 * abs(math.sin(s * 9)), 104, seg=2.2, zfix=zf)
    # corner buttresses
    for cx, cy, h in ((x0, y0, 10), (x0, y1, 17.0), (x1, y1, 4.5), (x1, y0, 3.2), (-11.5, y1, 14), (-11.5, y0, 12.5)):
        for k in range(3):
            hh = h * (1 - k * 0.3)
            ww = 2.4 - k * 0.4
            box(stone(rr), (cx + (0.6 if cx > 0 else -0.6) * (1 if abs(cx) > 20 else 0),
                            cy + (1.0 if cy > 30 else -1.0), zf - 0.6 + hh / 2), (ww, ww, hh))
    # the fireplace on the west gable (inner face): jambs, mantel, hood, chimney breast; cold ghost fire inside
    fx = x0 + t
    fy = 27.0
    boxr('k_dark', fx, fx + 1.4, fy - 3.6, fy - 2.4, zf, zf + 4.6)
    boxr('k_dark', fx, fx + 1.4, fy + 2.4, fy + 3.6, zf, zf + 4.6)
    boxr('k_light', fx, fx + 1.9, fy - 4.0, fy + 4.0, zf + 4.6, zf + 5.4)                    # mantel
    hull('k_mid', [(fx, fy - 4.0, zf + 5.4), (fx + 1.6, fy - 4.0, zf + 5.4), (fx, fy + 4.0, zf + 5.4),
                   (fx + 1.6, fy + 4.0, zf + 5.4), (fx, fy - 2.0, zf + 9.5), (fx + 0.8, fy - 2.0, zf + 9.5),
                   (fx, fy + 2.0, zf + 9.5), (fx + 0.8, fy + 2.0, zf + 9.5)])
    boxr('k_mid', fx, fx + 0.8, fy - 2.0, fy + 2.0, zf + 9.5, zf + 19.5)                      # chimney breast
    boxr('mrok', fx - 0.02, fx + 0.25, fy - 2.4, fy + 2.4, zf, zf + 4.6)                      # soot-black back
    boxr('k_dark', fx, fx + 1.6, fy - 2.6, fy + 2.6, zf - 0.2, zf + 0.25)                     # hearth slab
    for k, (dy, hh) in enumerate(((-1.0, 2.0), (0.2, 2.8), (1.1, 1.8), (-0.2, 1.5))):
        cyl('duch' if k % 2 == 0 else 'duch2', (fx + 0.9, fy + dy, zf + 0.25), 0.5, hh, 5, 0.0, (0, 0, k))
    for k in range(3):
        beam('belki2', (fx + 0.6, fy - 1.5 + k * 1.2, zf + 0.35), (fx + 1.3, fy - 1.2 + k * 1.1, zf + 0.5), 0.35)
    LIGHTS.append(((fx + 2.5, fy, zf + 2.0), 380, GREEN, 26))
    # one roof truss still standing at the west bay, a scrap of slate roof between it and the gable
    ym = (y0 + y1) / 2
    peak = zf + 23.0
    for tx in (-16.5,):
        beam('belki', (tx, y0 + 0.8, zf + 13.9), (tx, ym, peak - 0.6), 0.8, 0.7)
        beam('belki', (tx, y1 - 0.8, zf + 15.6), (tx, ym, peak - 0.6), 0.8, 0.7)
        beam('belki', (tx, y0 + 0.8, zf + 14.2), (tx, y1 - 0.8, zf + 15.6), 0.7, 0.7)          # tie beam
        beam('belki2', (tx, ym, zf + 14.9), (tx, ym, peak - 1.2), 0.5, 0.5)                    # king post
    # second truss: one rafter left, hanging off the north wall
    beam('belki', (-9.0, y1 - 0.8, zf + 15.6), (-8.6, ym + 1.5, peak - 2.6), 0.75, 0.7)
    beam('belki', (-8.6, ym + 1.5, peak - 2.6), (-8.0, ym - 1.0, peak - 5.2), 0.7, 0.65)
    # ridge from the gable to the truss, purlins and the scrap of slates (north slope)
    beam('belki', (x0 + t, ym, peak - 0.5), (-16.5, ym, peak - 0.5), 0.7, 0.7)
    for k in range(3):
        f = (k + 1) / 4
        yy = ym + (y1 - 0.8 - ym) * f
        zz = peak - 0.6 - (peak - 0.6 - zf - 15.6) * f
        beam('belki2', (x0 + t, yy, zz), (-15.8 - k * 0.6, yy, zz), 0.4, 0.45)
    for k in range(6):
        f0 = k / 6
        for j in range(3 - k // 3):
            xa = x0 + t + 0.3 + j * 1.9
            yy = ym + (y1 - 0.8 - ym) * f0
            zz = peak - 0.3 - (peak - 0.6 - zf - 15.6) * f0
            dy = (y1 - 0.8 - ym) / 6
            dz = -(peak - 0.6 - zf - 15.6) / 6
            hull('dachowka', [(xa, yy, zz), (xa + 1.85, yy, zz), (xa, yy + dy * 1.15, zz + dz * 1.15),
                              (xa + 1.85, yy + dy * 1.15, zz + dz * 1.15),
                              (xa, yy, zz + 0.18), (xa + 1.85, yy, zz + 0.18)])
    # the huge fallen ridge beam: from the top of the north wall diagonally down to the floor, broken end
    beam('belki', (2.5, y1 - 1.2, zf + 15.2), (12.5, 19.5, zf + 0.6), 1.2, 1.1, roll=0.2)
    beam('belki', (12.0, 19.0, zf + 0.7), (17.5, 16.8, zf + 0.6), 1.0, 1.0, roll=0.5)          # snapped piece
    # rafters and planks on the floor, slate heaps
    for k, (a, b_) in enumerate((((-4, 20), (3, 26)), ((5, 31), (11, 35)), ((-12, 31), (-6, 24)), ((8, 22), (15, 27)),
                                 ((-2, 34), (6, 36.5)), ((14, 32), (19, 24)))):
        beam('belki2' if k % 2 else 'belki', (a[0], a[1], zf + 0.35), (b_[0], b_[1], zf + 0.45 + 0.4 * (k % 3)),
             0.55, 0.6, roll=k)
    for k, (cx, cy) in enumerate(((7.0, 24.0), (-5.0, 30.0), (14.0, 35.0), (16.5, 20.0), (-14.0, 19.5))):
        r2 = random.Random(500 + k)
        for j in range(6):
            a = r2.uniform(0, 6.28)
            d = r2.uniform(0, 2.4)
            box('dachowka', (cx + d * math.cos(a), cy + d * math.sin(a), zf + 0.12 + r2.uniform(0, 0.5)),
                (1.6, 1.0, 0.16), (r2.uniform(-0.3, 0.3), r2.uniform(-0.3, 0.3), a))
    # rubble where the walls came down
    for k, (cx, cy, r) in enumerate(((7.5, 12.0, 3.2), (16.0, 13.0, 3.6), (23.5, 27.5, 3.4), (20.0, 38.0, 3.0),
                                     (15.0, 41.5, 3.0), (-6.0, 12.5, 2.4), (-19.0, 20.0, 2.0))):
        rubble((cx, cy), r, 7, 700 + k, z=zf if abs(cx) < 21 and 15 < cy < 39 else None)
    # the fallen iron chandelier ring with dead candle stubs, a broken long table
    cx, cy = -6.0, 27.0
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        beam('zelazo', (cx + 2.2 * math.cos(a0), cy + 2.2 * math.sin(a0), zf + 0.25 + 0.15 * math.sin(a0)),
             (cx + 2.2 * math.cos(a1), cy + 2.2 * math.sin(a1), zf + 0.25 + 0.15 * math.sin(a1)), 0.18)
        if k % 2 == 0:
            cyl('k_light', (cx + 2.2 * math.cos(a0), cy + 2.2 * math.sin(a0), zf + 0.3), 0.14, 0.45, 5)
    for k in range(3):
        a = 2 * math.pi * k / 3
        beam('zelazo', (cx + 2.2 * math.cos(a), cy + 2.2 * math.sin(a), zf + 0.3), (cx, cy, zf + 1.6), 0.12)
    boxr('belki', -15.0, -5.5, 33.8, 35.8, zf + 2.0, zf + 2.4)                                # table top (one end down)
    beam('belki', (-15.0, 34.0, zf + 2.0), (-16.6, 34.0, zf + 0.3), 0.4)
    for lx in (-14.2, -6.3):
        for ly in (34.2, 35.4):
            boxr('belki2', lx - 0.2, lx + 0.2, ly - 0.2, ly + 0.2, zf, zf + 2.0)
    hull('belki', [(-4.5, 33.5, zf + 0.0), (-2.2, 33.0, zf + 0.0), (-4.6, 36.2, zf + 0.0), (-2.4, 36.0, zf + 0.0),
                   (-4.5, 33.5, zf + 0.4), (-2.2, 33.0, zf + 0.4), (-4.6, 36.2, zf + 0.4), (-2.4, 36.0, zf + 0.4)])
    # faded banners on the north wall (inner face), torn at the bottom
    for k, bx in enumerate((-12.0, -4.0, 4.0)):
        if bx > 5:
            continue
        by = y1 - t - 0.1
        top = zf + 13.0
        beam('zelazo', (bx - 1.6, by, top + 0.2), (bx + 1.6, by, top + 0.2), 0.15)
        w = 2.6
        L = 6.5 - k * 1.2
        pts = [(-w / 2, 0), (w / 2, 0), (w / 2, -L * 0.8), (w / 4, -L * 0.62), (0, -L), (-w / 4, -L * 0.7),
               (-w / 2, -L * 0.85)]
        prism('sztandar' if k != 1 else 'sztandar2', pts, 0.08, mtx((bx, by, top), (0, 0, 0)))
        # a faint invented mark: three dots in a row of lighter thread (no letters, no religious signs)
        for j in range(3):
            box('k_light', (bx - 0.6 + j * 0.6, by - 0.08, top - 2.4), (0.32, 0.04, 0.32))
    # glowing wisps inside the hall
    for k, p in enumerate(((-2.0, 22.0, zf + 6.0), (10.0, 30.0, zf + 8.0), (-14.0, 26.0, zf + 10.0))):
        wisp(p, 1.0, 900 + k)


# ---------------------------------------------------------------- the half-standing tower
def tower():
    cx, cy, R = TOWER
    t = 1.6
    n = 16
    rr = random.Random(55)
    zb = TF - 0.6

    def h_at(a):
        # tall to the north-west, collapsed to the south-east
        d = math.cos(a - math.radians(135))
        return 9.0 + 8.0 * (1 + d) + 3.0 * max(0, d) ** 3
    door_a = 0.0      # door faces east (+X)
    tops = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        h = h_at(am) + rr.uniform(-0.6, 0.6)
        if 11 <= i <= 13:
            h = rr.uniform(1.5, 3.5)                # the collapsed breach (south)
        elif i in (10, 14):
            h = h * 0.55                            # the broken edges step down into it
        pieces = [(zb, zb + h)]
        if abs(math.atan2(math.sin(am - door_a), math.cos(am - door_a))) < 0.25:
            pieces = [(zb + 6.2, zb + h)]
        tops.append(h)
        for z0, z1 in pieces:
            zs = [z0, z1] if z1 - z0 < 5 or z0 > zb else [z0, zb + 2.2, z1]
            for k in range(len(zs) - 1):
                pts = []
                for an in (a0, a1):
                    for rad in (R - t, R + (0.25 if k == 0 and len(zs) == 3 else 0)):
                        pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an), zs[k]))
                        pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an),
                                    zs[k + 1] - (rr.uniform(0, 0.5) if k == len(zs) - 2 else 0)))
                hull('k_dark' if (k == 0 and len(zs) == 3) else rr.choice(('k_mid', 'k_mid', 'k_light', 'k_ziel')), pts)
        # string course
        if h > 14.5:
            pts = []
            for an in (a0, a1):
                for rad in (R - 0.2, R + 0.35):
                    for z in (zb + 13.2, zb + 13.8):
                        pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an), z))
            hull('k_light', pts)
        # merlons on the tallest part
        if h > 25.0 and i % 2 == 0:
            pts = []
            for an in (a0 + 0.05, a1 - 0.05):
                for rad in (R - t + 0.1, R + 0.1):
                    for z in (zb + h - 0.4, zb + h + 1.6):
                        pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an), z))
            hull('k_mid', pts)
        # slit windows (dark insets on the outer face)
        for z in (zb + 9.0, zb + 18.0):
            if i % 4 == 1 and h > z - zb + 2.5:
                M = mtx((cx + (R + 0.02) * math.cos(am), cy + (R + 0.02) * math.sin(am), z), (0, 0, am))
                boxM('mrok', M, (0, 0, 0), (0.1, 0.55, 2.4))
                boxM('k_light', M, (0.05, 0, 1.35), (0.25, 1.0, 0.3))
    # the door: lintel and dark interior side not needed (the interior is open through the breach)
    boxr('k_light', cx + R - t - 0.2, cx + R + 0.25, cy - 1.6, cy + 1.6, zb + 6.2, zb + 6.9)
    # inner floor: earth and rubble, broken floor joists sticking out of the inner face at mid height
    rubble((cx + 1.0, cy - 1.0), 3.2, 8, 601, z=TF)
    for k, (a, L) in enumerate(((2.4, 5.5), (2.9, 7.0), (3.4, 4.0), (1.9, 3.2))):
        p0 = Vector((cx + (R - t) * math.cos(a), cy + (R - t) * math.sin(a), zb + 12.5))
        p1 = p0 + Vector((-math.cos(a), -math.sin(a), 0)) * L + Vector((0, 0, -0.8 if k == 1 else 0))
        beam('belki', p0, p1, 0.6, 0.6, roll=0.3)
    # the fallen top: big blocks in a fan to the south-east
    for k in range(4):
        a = math.radians(-45) + (k - 1.5) * 0.3
        rubble((cx + (R + 3 + k % 2 * 3) * math.cos(a), cy + (R + 3 + k % 2 * 3) * math.sin(a)), 2.6, 6, 610 + k)
    segs = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        nrm = Vector((math.cos(am), math.sin(am), 0))
        p0 = Vector((cx + (R - t / 2) * math.cos(a0), cy + (R - t / 2) * math.sin(a0)))
        p1 = Vector((cx + (R - t / 2) * math.cos(a1), cy + (R - t / 2) * math.sin(a1)))
        segs.append((p0, p1, zb + tops[i], nrm, t, am + math.pi / 2))
    ivy_on(segs, 6, 56, side=1, minh=8)
    wall_lantern((cx + R + 0.1, cy + 2.4, zb + 6.8), 0.0)
    wisp((cx, cy, zb + 22), 1.2, 950)


# ---------------------------------------------------------------- the gatehouse and curtain wall
def gatehouse():
    rr = random.Random(77)
    gy = WY0
    # two square towers: west tall and broken, east a stump
    for sx, h, seed in ((-1, 13.5, 1), (1, 6.5, 2)):
        x0, x1 = (-10.5, -4.0) if sx < 0 else (4.0, 10.5)
        y0, y1 = gy - 3.5, gy + 3.0
        cxm = (x0 + x1) / 2
        z0 = min(ground(x0, y0), ground(x1, y1)) - 0.6
        wall('gt%d_s' % seed, (x0, y0 + 0.75), (x1, y0 + 0.75), 1.5, lambda s, h=h: h * (1 - 0.25 * s if sx < 0 else 0.6 + 0.4 * s),
             300 + seed, seg=1.6)
        wall('gt%d_n' % seed, (x0, y1 - 0.75), (x1, y1 - 0.75), 1.5, lambda s, h=h: h * 0.9, 310 + seed, seg=1.6)
        wall('gt%d_w' % seed, (x0 + 0.75, y0 + 1.5), (x0 + 0.75, y1 - 1.5), 1.5, lambda s, h=h: h * (0.95 if sx < 0 else 0.7),
             320 + seed, seg=1.6)
        wall('gt%d_e' % seed, (x1 - 0.75, y0 + 1.5), (x1 - 0.75, y1 - 1.5), 1.5, lambda s, h=h: h * (1.05 if sx < 0 else 0.8),
             330 + seed, seg=1.6)
        boxr('ziemia2', x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 1.5, z0, ground(cxm, gy) + 0.25)
        # plinth
        boxr('k_dark', x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4, z0, z0 + 1.4)
    ivy_on(SEGS['gt1_s'], 3, 70, side=-1)
    ivy_on(SEGS['gt2_s'], 2, 71, side=-1)
    # the gate arch (8 wide) with the wall over it on the west half
    gz = ground(0, gy)
    arch((0.0, gy, gz + 6.4), 0, 8.0, 2.6, 81, n=9, thick=1.3)
    boxr('k_light', -4.6, -3.6, gy - 1.5, gy + 1.5, gz - 0.4, gz + 6.4)
    boxr('k_light', 3.6, 4.6, gy - 1.5, gy + 1.5, gz - 0.4, gz + 6.4)
    hull('k_mid', [(-5.4, gy - 1.2, gz + 6.5), (-5.4, gy + 1.2, gz + 6.5), (-5.4, gy - 1.2, gz + 12.6),
                   (-5.4, gy + 1.2, gz + 12.6), (-1.0, gy - 1.2, gz + 11.9), (-1.0, gy + 1.2, gz + 11.9),
                   (-2.4, gy - 1.2, gz + 12.4), (-2.4, gy + 1.2, gz + 12.4), (-4.4, gy - 1.2, gz + 8.4),
                   (-4.4, gy + 1.2, gz + 8.4), (-1.5, gy - 1.2, gz + 10.9), (-1.5, gy + 1.2, gz + 10.9)])
    # the door: one rotten leaf still hanging askew, the other fallen flat in the grass
    for k in range(5):
        beam('belki2' if k % 2 else 'belki', (-3.4 + k * 0.62, gy + 1.0, gz + 0.3), (-3.6 + k * 0.62, gy + 1.6, gz + 6.0),
             0.25, 0.6)
    beam('zelazo', (-3.6, gy + 1.0, gz + 1.5), (-0.6, gy + 1.4, gz + 1.6), 0.12, 0.3)
    beam('zelazo', (-3.6, gy + 1.1, gz + 4.6), (-0.6, gy + 1.5, gz + 4.7), 0.12, 0.3)
    for k in range(5):
        a = (1.2 + k * 0.62, gy + 2.4)
        beam('belki2' if k % 2 else 'belki', (a[0], a[1], gz + 0.25), (a[0] + 0.5, a[1] + 5.6, gz + 0.4), 0.25, 0.6)
    beam('zelazo', (1.2, gy + 3.5, gz + 0.45), (4.3, gy + 3.6, gz + 0.5), 0.12, 0.3)
    wall_lantern((-6.0, gy - 3.6, ground(-6, gy) + 8.0), -math.pi / 2)
    wall_lantern((6.0, gy - 3.6, ground(6, gy) + 5.6), -math.pi / 2)
    rubble((7.5, gy - 6.0), 2.6, 6, 340)
    rubble((12.5, gy + 1.0), 2.0, 5, 341)


def curtain():
    """The outer curtain wall, much broken: runs of 2–7 studs high with wide gaps."""
    rr = random.Random(90)

    def prof(seed, gaps):
        r2 = random.Random(seed)
        ph = r2.uniform(0, 6)

        def f(s):
            for g0, g1 in gaps:
                if g0 < s < g1:
                    return 0.0
            return 2.2 + 2.2 * (1 + math.sin(s * 23 + ph)) + 1.6 * max(0, math.sin(s * 7 + ph * 2))
        return f
    t = 1.5
    # front (y = -50), either side of the gatehouse
    wall('cw_fw', (-WX, WY0), (-10.6, WY0), t, prof(1, [(0.3, 0.42), (0.62, 0.7)]), 401, seg=2.9)
    wall('cw_fe', (10.6, WY0), (WX, WY0), t, prof(2, [(0.18, 0.3), (0.7, 0.86)]), 402, seg=2.9)
    # sides and back
    wall('cw_w', (-WX, WY0), (-WX, WY1), t, prof(3, [(0.12, 0.2), (0.4, 0.5), (0.78, 0.82)]), 403, seg=2.9)
    wall('cw_e', (WX, WY0), (WX, WY1), t, prof(4, [(0.22, 0.3), (0.52, 0.62), (0.9, 0.95)]), 404, seg=2.9)
    wall('cw_b', (-WX, WY1), (WX, WY1), t, prof(5, [(0.08, 0.14), (0.44, 0.56), (0.8, 0.88)]), 405, seg=2.9)
    for k, nm in enumerate(('cw_fw', 'cw_fe', 'cw_w', 'cw_e', 'cw_b')):
        ivy_on(SEGS[nm], 3, 410 + k, minh=3.0)
    # corner towers (stumps) and rubble in the gaps
    for k, (x, y) in enumerate(((-WX, WY0), (WX, WY0), (-WX, WY1), (WX, WY1))):
        z = ground(x, y)
        cyl(stone(rr), (x, y, z - 0.6), 3.6, 4.5 + 3 * (k % 2), 10, 3.4)
        cyl('mech', (x, y, z + 3.8 + 3 * (k % 2)), 2.6, 0.3, 8, 2.0)
    for k, (x, y) in enumerate(((-28, WY0), (-16, WY0 - 1), (19, WY0), (45, WY0 + 1), (-WX, -28), (-WX + 1, 0),
                                (-WX, 30), (WX, -26), (WX - 1, 6), (WX, 42), (-46, WY1), (0, WY1 + 1), (38, WY1))):
        rubble((x, y), 2.2, 5, 420 + k)


# ---------------------------------------------------------------- courtyard: the dry fountain, benches
def fountain():
    cx, cy = FOUNT
    z = ground(cx, cy)
    rr = random.Random(61)
    n = 8
    R0, R1 = 5.0, 5.9
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n + math.pi / 8, 2 * math.pi * (i + 1) / n + math.pi / 8
        h = 1.2 if i != 5 else 0.35
        pts = []
        for an in (a0, a1):
            for rad in (R0, R1):
                pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an), z - 0.4))
                pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an), z + h - (rr.uniform(0, 0.2) if i != 5 else 0)))
        hull('k_mid' if i % 3 else 'k_light', pts)
        if i != 5:
            pts = []
            for an in (a0, a1):
                for rad in (R0 - 0.15, R1 + 0.2):
                    for zz in (z + h, z + h + 0.25):
                        pts.append((cx + rad * math.cos(an), cy + rad * math.sin(an), zz))
            hull('k_light', pts)
    # the broken rim piece lying outside
    a = 2 * math.pi * 5.5 / n + math.pi / 8
    box('k_light', (cx + 7.4 * math.cos(a), cy + 7.4 * math.sin(a), z + 0.3), (2.6, 1.0, 1.1), (0.15, 0.1, a + 1.7))
    # dry basin floor: a dark crust with dead leaves
    cyl('ziemia2', (cx, cy, z - 0.3), R0, 0.4, 8, R0, (0, 0, math.pi / 8))
    for k in range(7):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(1.8, 4.0)
        rock('liscie', (cx + d * math.cos(a), cy + d * math.sin(a), z + 0.05), (rr.uniform(0.8, 1.4), 0.8, 0.18), 620 + k, 8)
    # pedestal, shaft, the big bowl, the snapped upper shaft; the small top bowl fallen into the basin
    cyl('k_dark', (cx, cy, z - 0.1), 1.9, 0.9, 8, 1.6)
    cyl('k_mid', (cx, cy, z + 0.8), 0.8, 2.6, 8, 0.7)
    cyl('k_light', (cx, cy, z + 3.4), 0.9, 0.6, 10, 3.0)
    cyl('k_light', (cx, cy, z + 4.0), 3.0, 0.45, 10, 3.2)
    cyl('ziemia2', (cx, cy, z + 4.1), 2.7, 0.4, 10, 2.8)
    hull('k_mid', [(cx - 0.5, cy - 0.5, z + 4.3), (cx + 0.5, cy - 0.5, z + 4.3), (cx - 0.5, cy + 0.5, z + 4.3),
                   (cx + 0.5, cy + 0.5, z + 4.3), (cx - 0.45, cy - 0.4, z + 6.4), (cx + 0.4, cy + 0.2, z + 5.6),
                   (cx - 0.3, cy + 0.45, z + 6.0), (cx + 0.45, cy - 0.45, z + 5.2)])
    cyl('k_light', (cx + 2.6, cy + 1.5, z + 0.5), 1.5, 0.5, 9, 1.0, (0.5, 0.2, 0.3))
    cyl('k_mid', (cx - 2.8, cy - 1.0, z + 0.5), 0.5, 2.0, 7, 0.45, (1.45, 0, 0.6))
    # moss stains and ivy over the basin
    for k in range(5):
        a = rr.uniform(0, 6.28)
        hull('mech', [(cx + (R1 + 0.1) * math.cos(a + d), cy + (R1 + 0.1) * math.sin(a + d), z + rr.uniform(-0.2, 1.3))
                      for d in (-0.15, 0.0, 0.15) for _ in range(2)])
    # ghost lanterns at the fountain, a wisp over the bowl, fog in the basin
    wisp((cx + 0.6, cy - 0.4, z + 8.0), 1.2, 960)
    fog(cx, cy, 4.8, 970, z=z + 0.1)
    # broken stone benches round the courtyard
    for k, (bx, by, yaw, broken) in enumerate(((-13, -8, 0.4, 0), (13, -8, -0.4, 1), (-13, -26, -0.4, 1),
                                                (13, -27, 0.5, 0))):
        bz = ground(bx, by)
        M = mtx((bx, by, bz), (0, 0, yaw))
        boxM('k_dark', M, (-1.6, 0, 0.45), (0.8, 1.1, 0.9))
        boxM('k_dark', M, (1.6, 0, 0.45), (0.8, 1.1, 0.9))
        if broken:
            hull('k_light', [M @ Vector(p) for p in ((-2.4, -0.6, 0.9), (-2.4, 0.6, 0.9), (0.4, -0.6, 1.25), (0.4, 0.6, 1.25),
                                                     (-2.4, -0.6, 1.3), (-2.4, 0.6, 1.3), (0.6, -0.6, 1.65), (0.6, 0.6, 1.65))])
            boxM('k_light', M, (2.0, 0.9, 0.25), (1.9, 1.2, 0.4))
        else:
            boxM('k_light', M, (0, 0, 1.1), (4.8, 1.3, 0.42))


# ---------------------------------------------------------------- the east arcade, garden and well
def arcade():
    rr = random.Random(33)
    hs = [7.5, 7.5, 7.5, 2.4, 7.5, 7.5, 3.6]
    span = ARC_Y[1] - ARC_Y[0]
    for i, (y, h) in enumerate(zip(ARC_Y, hs)):
        z = ground(ARC_X, y)
        box('k_dark', (ARC_X, y, z), (2.2, 2.2, 1.2))
        cyl('k_mid' if i % 2 else 'k_light', (ARC_X, y, z + 0.6), 0.75, h - 1.2, 8, 0.68)
        if h > 7:
            box('k_light', (ARC_X, y, z + h - 0.3), (2.1, 2.1, 0.7))
        else:
            # snapped: drums lying in the grass
            for k in range(2):
                a = rr.uniform(0, 6.28)
                cyl('k_mid', (ARC_X + 2.5 * math.cos(a) + 1.5, y + 2.5 * math.sin(a), z + 0.7), 0.72, 2.0, 8, 0.72,
                    (math.pi / 2, 0, a))
    z = ground(ARC_X, ARC_Y[3])
    for i in (0, 1, 4):
        ym = (ARC_Y[i] + ARC_Y[i + 1]) / 2
        arch((ARC_X, ym, ground(ARC_X, ym) + 7.6), math.pi / 2, span - 2.1, 1.7, 3300 + i, n=7, thick=0.75)
        # spandrel walling over the arch pair, a coping
        zz = ground(ARC_X, ym) + 7.6
        boxr('k_mid', ARC_X - 0.8, ARC_X + 0.8, ARC_Y[i] - 0.4, ARC_Y[i] + 0.4, zz - 0.4, zz + span / 2 + 0.7)
    zz = ground(ARC_X, ARC_Y[1]) + 7.6
    boxr('k_light', ARC_X - 1.0, ARC_X + 1.0, ARC_Y[0] - 1.0, ARC_Y[2] + 1.0, zz + span / 2 + 0.5, zz + span / 2 + 1.1)
    boxr('k_light', ARC_X - 1.0, ARC_X + 1.0, ARC_Y[4] - 1.0, ARC_Y[5] + 1.0, zz + span / 2 + 0.5, zz + span / 2 + 1.1)
    # the half-fallen arch: voussoirs on the ground
    ym = (ARC_Y[2] + ARC_Y[3]) / 2
    arch((ARC_X, ym, ground(ARC_X, ym) + 7.6), math.pi / 2, span - 2.1, 1.7, 3399, n=7, thick=0.75, broken=4)
    rubble((ARC_X + 1.0, ym + 1.5), 2.0, 6, 3398)
    # the back wall of the walk, low and broken
    segs = wall('arc_back', (ARC_X + 6.0, ARC_Y[0] - 3), (ARC_X + 6.0, ARC_Y[-1] + 3), 1.2,
                lambda s: 0.0 if 0.42 < s < 0.55 else 2.6 + 2.0 * abs(math.sin(s * 8)), 3400)
    ivy_on(segs, 5, 3401, minh=2.0)
    ivy_on(SEGS.get('arc_back', []), 0, 0)
    # the well in the garden behind: round stone curb, a broken timber frame, the bucket chain
    wx, wy = WELL
    z = ground(wx, wy)
    cyl('k_mid', (wx, wy, z - 0.4), 2.2, 1.6, 10, 2.1)
    cyl('mrok', (wx, wy, z + 1.05), 1.55, 0.2, 10, 1.55)
    cyl('k_light', (wx, wy, z + 1.2), 2.35, 0.3, 10, 2.3)
    beam('belki', (wx - 1.9, wy, z + 1.0), (wx - 1.9, wy, z + 4.8), 0.4)
    beam('belki', (wx + 1.9, wy, z + 1.0), (wx + 1.6, wy + 0.4, z + 3.2), 0.4)
    beam('belki2', (wx - 2.2, wy, z + 4.6), (wx + 0.4, wy + 0.2, z + 3.5), 0.35)
    for k in range(4):
        box('zelazo', (wx - 0.4, wy + 0.15, z + 3.2 - k * 0.38), (0.14, 0.2, 0.32), (0, 0, k * 1.57))
    # the garden: wild bushes and a dead tree
    for k, (bx, by) in enumerate(((44, -30), (50, -22), (42, -2), (51, 8), (45, 16), (52, -40), (40, -40))):
        bush(bx, by, 3500 + k, 1.0 + 0.2 * (k % 3))
    tree(50.0, 0.0, 3600, h=15, lean=(-0.05, 0.02), canopy=False, r=0.7)


# ---------------------------------------------------------------- the graveyard
def mark(kind, M, s):
    """Invented grave marks (no letters, no religious signs): ring-and-dot, a wave over two dots, three dots."""
    m = 'znak'
    if kind == 'ring':
        for k in range(6):
            a0, a1 = 2 * math.pi * k / 6, 2 * math.pi * (k + 1) / 6
            beam(m, M @ Vector((0.32 * s * math.cos(a0), -0.05, 0.32 * s * math.sin(a0))),
                 M @ Vector((0.32 * s * math.cos(a1), -0.05, 0.32 * s * math.sin(a1))), 0.06, 0.09 * s)
        boxM(m, M, (0, -0.05, 0), (0.12 * s, 0.06, 0.12 * s))
    elif kind == 'wave':
        pts = [(-0.4 * s + 0.8 * s * i / 4, 0.12 * s * math.sin(i * math.pi / 2 + 0.6)) for i in range(5)]
        for a, b_ in zip(pts, pts[1:]):
            beam(m, M @ Vector((a[0], -0.05, a[1] + 0.12 * s)), M @ Vector((b_[0], -0.05, b_[1] + 0.12 * s)), 0.06, 0.08 * s)
        for dx in (-0.2, 0.2):
            boxM(m, M, (dx * s, -0.05, -0.2 * s), (0.11 * s, 0.06, 0.11 * s))
    elif kind == 'dots':
        for dz in (-0.25, 0.0, 0.25):
            boxM(m, M, (0, -0.05, dz * s), (0.12 * s, 0.06, 0.12 * s))


def gravestone(x, y, yaw, seed, kind=None, h=None):
    rr = random.Random(seed)
    z = ground(x, y)
    h = h or rr.uniform(2.0, 3.4)
    w = rr.uniform(1.3, 1.8)
    d = 0.4
    M = mtx((x, y, z - 0.4), (rr.uniform(-0.18, 0.18), rr.uniform(-0.12, 0.12), yaw))
    pts = []
    for sy in (-1, 1):
        pts += [(-w / 2, sy * d / 2, 0), (w / 2, sy * d / 2, 0)]
        for k in range(5):
            a = math.pi * k / 4
            pts.append((w / 2 * math.cos(a), sy * d / 2, h - w / 2 + w / 2 * math.sin(a) * rr.uniform(0.85, 1.0)))
    hull(rr.choice(('k_mid', 'k_light', 'k_ziel', 'k_mid')), pts, M)
    if rr.random() < 0.5:
        hull('mech', [M @ Vector((rr.uniform(-0.5, 0.5) * w, rr.uniform(-0.6, 0.6) * d, h + rr.uniform(-0.6, 0.05)))
                      for _ in range(6)])
    if kind:
        mark(kind, M @ Matrix.Translation((0, -d / 2, h - w / 2 - 0.1)), min(w, 1.5))
    # a little mound before it
    rock('trawa2' if rr.random() < 0.5 else 'mech', (x, y - 0.0, z - 0.25), (0.9, 1.8, 0.4), seed + 3, 9, flat=0.3,
         rot=(0, 0, yaw))


def graveyard():
    gx, gy = GRAVE
    rr = random.Random(71)
    kinds = ['ring', None, 'wave', None, 'dots', 'ring', None, 'wave', None, None, 'dots', 'ring', None, 'wave', None, None]
    k = 0
    for row in range(4):
        for col in range(4):
            if (row, col) in ((1, 2), (2, 1)):
                continue          # the chest tombs
            x = gx - 10 + col * 6.6 + rr.uniform(-0.8, 0.8)
            y = gy - 9 + row * 6.2 + rr.uniform(-0.6, 0.6)
            gravestone(x, y, rr.uniform(-0.25, 0.25), 7100 + k, kinds[k % len(kinds)])
            k += 1
    # two chest tombs: one closed, one with the lid slid off (dark inside)
    for j, (x, y, open_) in enumerate(((gx + 3.2, gy - 2.8, False), (gx - 3.4, gy + 3.6, True))):
        z = ground(x, y)
        boxr('k_dark', x - 1.9, x + 1.9, y - 3.2, y + 3.2, z - 0.4, z + 0.4)
        boxr('k_mid', x - 1.5, x + 1.5, y - 2.8, y + 2.8, z + 0.4, z + 2.0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('k_light', x + sx * 1.5 - 0.3, x + sx * 1.5 + 0.3, y + sy * 2.8 - 0.3, y + sy * 2.8 + 0.3, z + 0.4, z + 2.0)
        if open_:
            boxr('mrok', x - 1.2, x + 1.2, y - 2.5, y + 2.5, z + 1.9, z + 2.02)
            box('k_light', (x + 1.8, y + 0.6, z + 1.5), (3.6, 6.4, 0.5), (0.0, -0.45, 0.25))
            LIGHTS.append(((x, y, z + 2.8), 60, BLUE, 10))
            wisp((x, y + 0.5, z + 4.2), 0.9, 7300)
            fog(x, y, 4.0, 7301)
        else:
            boxr('k_light', x - 1.85, x + 1.85, y - 3.15, y + 3.15, z + 2.0, z + 2.5)
            mark('ring', mtx((x, y - 2.82, z + 1.2), (0, 0, 0)), 1.0)
    # the dead tree and its roots over the graves
    tree(gx - 9.0, gy + 10.5, 7400, h=17, lean=(0.06, -0.03), canopy=False, r=1.0)
    roots((gx - 9.0, gy + 10.5, ground(gx - 9, gy + 10.5) + 0.2),
          [[(2.5, -0.5, -0.1), (5.0, -1.5, -0.5)], [(-2.0, -2.0, -0.1), (-3.5, -4.5, -0.5)], [(1.0, 2.6, -0.2), (1.5, 5.0, -0.6)]],
          7401, 0.7)
    # the iron fence: posts with pointed tips and two rails, gaps and bent stretches
    x0, x1, y0, y1 = gx - 14.5, gx + 13.5, gy - 13.5, gy + 14.0
    runs = [((x0, y0), (gx - 2.5, y0)), ((gx + 2.5, y0), (x1, y0)), ((x1, y0), (x1, gy + 2)), ((x1, gy + 7), (x1, y1))]
    for k, (a, b_) in enumerate(runs):
        a, b_ = Vector(a), Vector(b_)
        L = (b_ - a).length
        n = int(L / 1.7)
        bent = 0.45 if k == 1 else 0.0
        for i in range(n + 1):
            p = a.lerp(b_, i / n)
            z = ground(p.x, p.y)
            if rr.random() < 0.12:
                continue
            tilt = bent * (i / n) + rr.uniform(-0.06, 0.06)
            top = Vector((p.x, p.y - tilt * 3.2, z + 3.2 * math.cos(tilt)))
            beam('zelazo', (p.x, p.y, z - 0.3), top, 0.14)
            hull('zelazo', [top + Vector((sx * 0.16, sy * 0.16, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [top + Vector((0, 0, 0.55))])
        for zr in (0.7, 2.6):
            za, zb = ground(a.x, a.y) + zr, ground(b_.x, b_.y) + zr * (1 - 0.35 * bent)
            beam('zelazo', (a.x, a.y, za), (b_.x, b_.y - bent * 2.2 * zr / 2.6, zb), 0.12)
    # a low stone kerb on the west and north
    wall('gy_kerb', (x0, y0), (x0, y1), 0.9, lambda s: 0.9 if s < 0.7 else 0.4, 7500, seg=2.0, moss=0.6)
    wall('gy_kerb2', (x0, y1), (gx + 4, y1), 0.9, lambda s: 0.0 if 0.4 < s < 0.6 else 0.9, 7501, seg=2.0, moss=0.6)
    ghost_lantern(gx + 2.5, y0 - 1.2, 7600)
    ghost_lantern(gx - 2.5, y0 - 1.2, 7601)
    fog(gx - 6, gy - 5, 5.0, 7602)
    fog(gx + 7, gy + 6, 5.0, 7603)
    wisp((gx - 6, gy - 4, ground(gx - 6, gy - 4) + 5.5), 1.0, 7604)


# ---------------------------------------------------------------- the crypt entrance
def crypt():
    x0, x1, y0, y1 = CRYPT
    z = CF
    depth = 4.6
    nst = 9
    rr = random.Random(81)
    zb = z - depth
    # side retaining walls (inside the cut), with a parapet above ground
    for sx, (a, b_) in ((-1, (x0, x0 + 0.9)), (1, (x1 - 0.9, x1))):
        boxr('k_dark', a, b_, y0 - 0.3, y1, zb - 0.6, z + 0.2)
        for k in range(5):
            yy = y0 + k * (y1 - y0) / 5
            boxr(stone(rr), a - (0.4 if sx < 0 else 0), b_ + (0.4 if sx > 0 else 0), yy + 0.1, yy + (y1 - y0) / 5 - 0.1,
                 z + 0.2, z + 0.2 + rr.uniform(0.5, 1.1) * (1 if k != 2 else 0.3))
    # the steps down
    L = (y1 - 1.6 - y0) / nst
    for i in range(nst):
        top = z - depth * (i + 1) / (nst + 0.5)
        boxr('k_mid' if i % 2 else 'k_light', x0 + 0.9, x1 - 0.9, y0 + i * L - (0.3 if i == 0 else 0), y0 + (i + 1) * L + 0.02,
             zb - 0.6, top)
        if i in (2, 5):
            box('mech', (x0 + 2.0 + i * 0.5, y0 + i * L + 0.6, top + 0.05), (1.6, 0.9, 0.15))
    boxr('k_dark', x0 + 0.9, x1 - 0.9, y1 - 1.6, y1, zb - 0.6, zb)                            # landing
    boxr('k_light', x0 - 0.3, x1 + 0.3, y0 - 0.6, y0 + 0.1, z - 0.6, z + 0.15)               # kerb
    # the portal wall: jambs, a heavy lintel, a black doorway
    boxr('k_dark', x0, x0 + 2.4, y1 - 0.2, y1 + 1.0, zb - 0.6, z + 1.0)
    boxr('k_dark', x1 - 2.4, x1, y1 - 0.2, y1 + 1.0, zb - 0.6, z + 1.0)
    boxr('k_light', x0 + 1.8, x1 - 1.8, y1 - 0.4, y1 + 1.0, zb + 4.0, zb + 5.2)
    boxr('k_mid', x0 + 2.4, x1 - 2.4, y1 - 0.2, y1 + 1.0, zb + 5.2, z + 1.0)
    boxr('mrok', x0 + 2.3, x1 - 2.3, y1 + 0.9, y1 + 1.2, zb - 0.1, zb + 4.1)
    mark('ring', mtx(((x0 + x1) / 2, y1 - 0.42, zb + 4.6), (0, 0, 0)), 0.9)
    # the crypt head above ground: a squat block with a pitched slab roof, ivy, two pillars
    hx0, hx1, hy0, hy1 = x0 - 1.0, x1 + 1.0, y1 - 0.2, y1 + 5.0
    boxr('k_mid', hx0, hx1, hy0, hy1, z - 0.6, z + 3.2)
    prism('dachowka', [(hx0 - 0.6, z + 3.2), (hx1 + 0.6, z + 3.2), ((hx0 + hx1) / 2, z + 5.6)], hy1 - hy0 + 1.2,
          mtx((0, (hy0 + hy1) / 2, 0), (0, 0, 0)))
    for px in (hx0 - 0.2, hx1 + 0.2):
        boxr('k_light', px - 0.6, px + 0.6, hy0 - 0.6, hy0 + 0.6, z - 0.6, z + 3.6)
    segs = wall('crypt_head', (hx0, hy1), (hx1, hy1), 0.2, lambda s: 3.6, 8200, zfix=z)
    ivy_on(segs, 3, 8201, side=1, minh=1.0)
    # lanterns at the top of the stairs, fog pouring out of the cut, a wisp at the door
    ghost_lantern(x0 - 1.6, y0 - 1.6, 8300)
    ghost_lantern(x1 + 1.6, y0 - 1.6, 8301)
    LIGHTS.append((((x0 + x1) / 2, y1 - 1.0, zb + 2.0), 120, BLUE, 14))
    fog((x0 + x1) / 2, y1 - 3.5, 4.2, 8302, z=zb + 0.3)
    fog((x0 + x1) / 2, y0 + 3.0, 3.8, 8303, z=z - 2.0)
    wisp(((x0 + x1) / 2 + 0.8, y1 - 2.0, zb + 3.0), 0.9, 8304)
    rubble((x1 + 4.0, y0 + 5.0), 2.2, 6, 8305)


# ---------------------------------------------------------------- the west outbuilding (old kitchen)
def outbuilding():
    x0, x1, y0, y1 = OUTB
    t = 1.2
    wall('ob_w', (x0, y0), (x0, y1), t, lambda s: 3.0 + 3.0 * s, 8400)
    wall('ob_n', (x0, y1), (x1, y1), t, lambda s: 6.0 - 2.5 * s if s < 0.75 else 1.2, 8401)
    wall('ob_s', (x0, y0), (x1, y0), t, lambda s: 0.0 if 0.35 < s < 0.6 else 2.4 + 1.5 * math.sin(s * 6), 8402)
    wall('ob_e', (x1, y0), (x1, y1), t, lambda s: 0.0 if s > 0.5 else 1.8, 8403)
    ivy_on(SEGS['ob_n'], 4, 8404, minh=2.0)
    ivy_on(SEGS['ob_w'], 3, 8405, minh=2.0)
    # the chimney stack in the corner, an oven mouth
    cz = ground(x0 + 2, y1 - 2)
    boxr('k_dark', x0 + 0.6, x0 + 3.6, y1 - 3.6, y1 - 0.6, cz - 0.6, cz + 9.0)
    boxr('mrok', x0 + 3.55, x0 + 3.7, y1 - 2.8, y1 - 1.4, cz + 0.2, cz + 1.8)
    boxr('k_light', x0 + 0.4, x0 + 3.8, y1 - 3.8, y1 - 0.4, cz + 9.0, cz + 9.5)
    # a collapsed lean-to roof: two beams and slates
    beam('belki', (x0 + 1, y0 + 5, ground(x0 + 1, y0 + 5) + 4.5), (x1 - 3, y0 + 4, ground(x1 - 3, y0 + 4) + 0.4), 0.6)
    beam('belki', (x0 + 1, y0 + 10, ground(x0 + 1, y0 + 10) + 5.2), (x1 - 4, y0 + 11, ground(x1 - 4, y0 + 11) + 0.4), 0.6)
    rubble((x0 + 8, y0 + 8), 2.6, 7, 8406)
    rubble((x1 + 1.5, y0 + 4), 2.0, 5, 8407)
    for k in range(6):
        r2 = random.Random(8410 + k)
        bx, by = x0 + 4 + k * 1.7, y0 + 6 + r2.uniform(0, 4)
        box('dachowka', (bx, by, ground(bx, by) + 0.2), (1.6, 1.0, 0.16), (r2.uniform(-0.3, 0.3), 0.2, r2.uniform(0, 3)))


# ---------------------------------------------------------------- the great tree in the hall's east wall
def hall_tree():
    x, y = HALL[1] - 0.8, 25.5
    z = HF + 1.8
    pts = tree(x, y, 9100, h=22, lean=(0.05, 0.0), canopy=True, z=z, r=1.3)
    # roots gripping the stump wall: over the top, down both faces, into the floor and the grass outside
    roots((x, y, z + 0.6), [
        [(-1.5, 0.4, -0.8), (-3.4, 0.8, -2.2), (-5.5, 1.5, -2.6)],
        [(-1.2, -1.2, -0.6), (-2.5, -3.5, -2.3), (-4.0, -6.0, -2.5)],
        [(1.6, 0.5, -0.9), (3.2, 1.2, -2.4), (5.6, 2.4, -2.7)],
        [(1.4, -1.6, -0.8), (3.0, -4.0, -2.4), (4.0, -7.0, -2.6)],
        [(0.3, 2.0, -0.5), (0.8, 4.5, -1.4), (1.6, 7.0, -2.2)],
        [(-0.5, -2.2, -0.3), (-0.4, -5.0, -1.0), (0.3, -8.5, -1.8)],
    ], 9101, 0.75)


# ---------------------------------------------------------------- dressing: lanterns, fog, wisps, plants, rubble
def dressing():
    rr = random.Random(99)
    # ghost lanterns along the main path and the courtyard
    for k, (x, y) in enumerate(((-3.6, -41.0), (3.6, -41.0), (-4.2, -28.0), (4.2, -28.0), (-3.8, 8.5), (3.8, 8.5),
                                (-20.0, -4.0), (21.0, -4.0), (26.0, 30.0))):
        ghost_lantern(x, y, 1000 + k)
    # fog patches in the open
    for k, (x, y, r) in enumerate(((-16, -36, 6), (18, -34, 6), (-24, 4, 6), (22, 2, 5), (-2, 26, 7), (12, 32, 5),
                                   (-36, 30, 5), (44, -24, 6), (-46, 8, 5), (30, 44, 5), (-20, 44, 5), (46, 14, 4))):
        fog(x, y, r, 1100 + k, z=HF if abs(x) < 20 and 15 < y < 39 else None)
    # floating wisps over the courtyards
    for k, (x, y, h) in enumerate(((-18, -20, 6), (20, -22, 7), (14, 2, 5), (-28, 18, 7), (40, 30, 6), (-48, -8, 5),
                                   (28, -42, 6))):
        wisp((x, y, ground(x, y) + h), 1.0, 1200 + k)
    # overgrowth: tufts and bushes, away from the paths and the open yard
    placed = 0
    tries = 0
    while placed < 40 and tries < 2000:
        tries += 1
        x, y = rr.uniform(-54, 54), rr.uniform(-48, 48)
        if path_d(x, y) < 1.0 or in_crypt(x, y) or math.hypot(x - FOUNT[0], y - FOUNT[1]) < 7:
            continue
        if HALL[0] < x < HALL[1] and HALL[2] < y < HALL[3] and rr.random() < 0.6:
            continue
        if math.hypot(x - TOWER[0], y - TOWER[1]) < TOWER[2]:
            continue
        tuft(x, y, 1300 + placed, rr.uniform(0.8, 1.3))
        placed += 1
    for k, (x, y) in enumerate(((-26, -46), (24, -46), (-52, -20), (52, 28), (-28, 46), (12, 46), (-50, 44),
                                (28, 18), (-30, 0), (-12, 46), (52, -46))):
        bush(x, y, 1400 + k, 1.0 + 0.25 * (k % 3))
    # a leaning tree at the tower, roots over the curtain wall at the back
    tree(-51.5, 46.5, 1500, h=15, lean=(0.06, -0.04), canopy=True, r=0.9)
    roots((-51.5, 46.5, ground(-51.5, 46.5) + 0.3),
          [[(1.5, 2.0, 0.0), (3.0, 4.5, 0.6), (4.5, 6.5, -0.8)], [(-2.0, -1.0, -0.1), (-4.0, -2.5, -0.5)],
           [(2.4, -1.0, -0.1), (4.6, -1.5, -0.6)]], 1501, 0.65)
    # more loose rubble in the open (scattered blocks)
    for k, (x, y) in enumerate(((-24, -12), (26, -18), (-8, -44), (14, 40), (-30, 38), (30, 10), (-12, 8))):
        rubble((x, y), 1.6, 4, 1600 + k)


def build_model():
    ground_mesh()
    hall()
    hall_tree()
    tower()
    gatehouse()
    curtain()
    fountain()
    arcade()
    graveyard()
    crypt()
    outbuilding()
    dressing()


# ---------------------------------------------------------------- materials, objects, export
def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    if name == 'zelazo':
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
        me.materials.append(material(mname, pal[mname]))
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
    stops = [(0.0, '#8E8AA0'), (0.05, '#6E7C9C'), (0.16, '#3E4C78'), (0.4, '#222C52'), (1.0, '#10152C')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def pine(x, y, z, s, k):
    cyl('c_trunk', (x, y, z - 0.5), 0.6 * s, 3.0 * s, 5)
    for rad, zz in ((3.6, 2.0), (2.9, 4.8), (2.1, 7.4), (1.3, 9.8)):
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * s), rad * s, 3.9 * s, 6, 0.0, (0, 0, k * 0.7))


def ctx_h(x, y):
    r = max(abs(x) / 63.0, abs(y) / 58.0)
    z = base(x, y) - 0.45
    if r > 1.0:
        k = 4.0 + 14.0 * smooth(-60.0, 10.0, y)
        z += (r - 1) * k * (0.7 + 0.3 * math.sin(math.atan2(y, x) * 3))
    return z


def eye_z(x, y):
    inside = abs(x) < 62 and abs(y) < 57
    return ground(x, y) if inside else ctx_h(x, y) + 0.45


def figure(fx, fy, mat='c_man'):
    fz = ground(fx, fy)
    box(mat, (fx - 0.3, fy, fz + 1.1), (0.5, 0.6, 2.2))
    box(mat, (fx + 0.3, fy, fz + 1.1), (0.5, 0.6, 2.2))
    box(mat, (fx, fy, fz + 3.1), (1.3, 0.76, 1.8))
    box(mat, (fx - 0.84, fy, fz + 2.95), (0.32, 0.6, 1.9))
    box(mat, (fx + 0.84, fy, fz + 2.95), (0.32, 0.6, 1.9))
    box(mat, (fx, fy, fz + 4.5), (0.8, 0.8, 1.0))


def ghost(fx, fy, h, yaw, seed):
    """A stand-in for the ghost monsters: a hooded wraith tapering to a wisp, floating."""
    rr = random.Random(seed)
    fz = ground(fx, fy) + h
    M = mtx((fx, fy, fz), (0.15, 0, yaw)) @ Matrix.Scale(0.8, 4)
    pts = []
    for k in range(7):
        a = 2 * math.pi * k / 7
        pts.append(M @ Vector((1.1 * math.cos(a), 0.9 * math.sin(a), 2.6)))
        pts.append(M @ Vector((0.4 * math.cos(a) + 0.3, 0.3 * math.sin(a), 0.0)))
    hull('c_ghost', pts)
    tube('c_ghost', [M @ Vector((0.3, 0, 0.1)), M @ Vector((0.8, 0.2, -1.0)), M @ Vector((1.6, 0.6, -1.8))], [0.4, 0.22, 0.0], 5)
    rock('c_ghost', tuple(M @ Vector((0, 0, 3.3))), (0.6, 0.56, 0.68), seed, 10)
    for sx in (-1, 1):
        tube('c_ghost', [M @ Vector((0.2, sx * 0.8, 2.4)), M @ Vector((-0.6, sx * 1.5, 1.7)), M @ Vector((-1.2, sx * 1.6, 1.4))],
             [0.3, 0.2, 0.0], 5)


def context_scene(figs, ghosts):
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    b = bmesh.new()
    S, N = 320.0, 96
    vs = []
    for j in range(N + 1):
        row = []
        for i in range(N + 1):
            x, y = -S + 2 * S * i / N, -S + 2 * S * j / N
            row.append(b.verts.new((x, y, ctx_h(x, y) + rr.uniform(-0.2, 0.2))))
        vs.append(row)
    for j in range(N):
        for i in range(N):
            q = (vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])
            if any(CRYPT[0] - 7 < v.co.x < CRYPT[1] + 7 and CRYPT[2] - 7 < v.co.y < CRYPT[3] + 7 for v in q):
                continue      # keep the crypt cut open (the model's own ground covers the rest)
            b.faces.new(q)
    bmesh.ops.triangulate(b, faces=b.faces)
    merge(b, 'c_ground')
    # the old road to the gate
    for k in range(14):
        ya, yb = -56.0 - k * 6, -62.0 - k * 6
        w = 2.6 + k * 0.08
        quad('c_road', [(-w, ya, eye_z(0, ya) + 0.06), (w, ya, eye_z(0, ya) + 0.06), (w, yb, eye_z(0, yb) + 0.06),
                        (-w, yb, eye_z(0, yb) + 0.06)], (0, 0, 1))
    for k in range(260):
        a = rr.uniform(0, 2 * math.pi)
        rx = rr.uniform(1.15, 3.0)
        x, y = 64 * rx * math.cos(a), 58 * rx * math.sin(a)
        x = max(-300, min(300, x))
        if y < -55 and abs(x) < 10 + (-y - 55) * 0.3:
            continue
        if any(seg_dist((x, y), cam[:2], tgt[:2]) < 18 or math.hypot(x - cam[0], y - cam[1]) < 40 for cam, tgt, *_ in SHOTS[:3]):
            continue
        z = ctx_h(x, y)
        if rr.random() < 0.12:
            tree(x, y, 20000 + k, h=rr.uniform(12, 18), canopy=False, z=z, r=0.7)
        else:
            pine(x, y, z, rr.uniform(1.6, 2.8), k)
    for k in range(10):
        x = -460 + k * 100 + rr.uniform(-25, 25)
        y = 720 + rr.uniform(-40, 80)
        h = rr.uniform(140, 200)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, 0), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, h * 0.7 - 0.5), r * 0.31, h * 0.3 + 0.6, 5, 0.0, (0, 0, 0))
    for fx, fy in figs:
        figure(fx, fy)
    for k, (fx, fy, h, yaw) in enumerate(ghosts):
        ghost(fx, fy, h, yaw, 30000 + k)
    BM = keep


SHOTS = [
    # (1) approach up the old road to the gatehouse, a little above eye height
    ((-12.0, -98.0, 0.0), (3.0, -30.0, 8.0), 24, 11.0),
    # (2) 3/4 game camera from above, the whole ruin
    ((-50.0, -108.0, 0.0), (3.0, 2.0, 0.0), 31, 80.0),
    # (3) player eye in the courtyard behind the figure: the fountain, the hall door, the tower
    ((14.0, -46.0, 0.0), (-3.0, 12.0, 7.0), 22, 6.0),
    # (4) plan straight down (orthographic)
    ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0, 200.0),
    # (5, 6) debug: the hall and tower from the south-east; the crypt and graveyard (not in the montage)
    ((24.0, 2.0, 0.0), (-30.0, 34.0, 8.0), 22, 14.0),
    ((30.0, 12.0, 0.0), (42.0, 38.0, 0.0), 24, 9.0),
    ((-20.0, -46.0, 0.0), (-42.0, -24.0, 2.0), 24, 7.0),
    ((-29.0, 12.0, 0.0), (-44.0, 36.0, 11.0), 20, 6.0),
    ((42.0, 12.0, 0.0), (42.0, 36.0, -2.0), 26, 15.0),
]
FIGS = [(15.0, -35.0), (1.8, -66.0)]
GHOSTS = [(-9.0, -14.0, 3.5, 0.6), (10.0, 24.0, 4.5, 2.2), (-36.0, -24.0, 3.0, -0.5), (16.0, -24.0, 5.0, 2.8),
          (38.0, -6.0, 4.0, 1.2), (-40.0, 30.0, 6.0, 0.2), (2.0, 34.0, 3.5, -1.2)]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '1'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    setup_world()
    # fog and ghosts: see-through in the render
    for nm, a in (('mgla', 0.78), ('c_ghost', 0.42)):
        mm = bpy.data.materials.get(nm)
        if not mm:
            continue
        nt = mm.node_tree
        pb = nt.nodes.get('Principled BSDF')
        if nm == 'c_ghost':
            pb.inputs['Emission Color'].default_value = (*lin('#9CFFE8'), 1)
            pb.inputs['Emission Strength'].default_value = 1.4
        else:
            pb.inputs['Emission Color'].default_value = (*lin('#7FA8B8'), 1)
            pb.inputs['Emission Strength'].default_value = 0.15
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = a
        nt.links.new(pb.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes.get('Material Output').inputs['Surface'])
    for o in bpy.data.objects:
        if o.name in ('ruiny_mgla', 'ctx_c_ghost'):
            for p in o.data.polygons:
                p.use_smooth = True
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 1.6
    sun.data.color = (0.9, 0.7, 0.62)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.1
    fill.data.color = (0.55, 0.68, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col, rng) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, eye) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        sc.view_settings.exposure = float(arg('--exposure', '1.1')) + {4: 0.8, 2: 0.45}.get(i, 0.0)
        for o in bpy.data.objects:
            if o.name.startswith('ctx_c_pine') or o.name.startswith('ctx_c_trunk') or o.name == 'ctx_kora' \
                    or o.name == 'ctx_kora2' or o.name == 'ctx_c_ghost':
                o.hide_render = (i == 4)
        sun.rotation_euler = Euler((math.radians(30 if i == 4 else 70), 0, math.radians(-40)), 'XYZ')
        if i == 4:
            cam.location.z = eye
            cam.rotation_euler = (0, 0, 0)
            cam.data.type = 'ORTHO'
            cam.data.ortho_scale = 132.0
            sc.render.resolution_x, sc.render.resolution_y = 1000, 900
        else:
            cam.data.type = 'PERSP'
            sc.render.resolution_x, sc.render.resolution_y = 1280, 800
            cam.location.z = eye_z(loc[0], loc[1]) + eye
            look_at(cam, tgt)
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_model()
    sc = bpy.context.scene
    model = bpy.data.collections.new('nawiedzone_ruiny')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'ruiny_', PAL, model)
    bpy.context.view_layer.update()
    n = tris(objs)
    co = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(c[i] for c in co), 1) for i in range(3)],
          [round(max(c[i] for c in co), 1) for i in range(3)])
    for o in sorted(objs, key=lambda o: -tris([o])):
        print('  ', o.name, tris([o]))
    cube = bpy.data.meshes.new(MARKER)
    cb = bmesh.new()
    bmesh.ops.create_cube(cb, size=1.0)
    cb.to_mesh(cube)
    cb.free()
    marker = bpy.data.objects.new(MARKER, cube)
    model.objects.link(marker)
    for o in objs + [marker]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    bpy.data.objects.remove(marker)
    print('HF', round(HF, 2), 'CF', round(CF, 2), 'TF', round(TF, 2))
    print('LIGHTS (blender xyz, W, colour, game range)', len(LIGHTS))
    for p, w, col, rng in LIGHTS:
        print('  ', tuple(round(c, 1) for c in p), w, tuple(round(c, 2) for c in col), rng)
    print('FOG (x, y, z, r)', len(FOG))
    for f in FOG:
        print('  ', tuple(round(c, 1) for c in f))
    if RENDER:
        context_scene(FIGS, GHOSTS)
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', {**CTX, **PAL}, ctxc)
        render_all()


main()
