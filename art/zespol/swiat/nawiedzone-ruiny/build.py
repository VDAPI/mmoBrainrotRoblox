"""Nawiedzone Ruiny v02 (swiat.nawiedzone-ruiny): the ruined manor of House Vael in Mroczny Bór, whose dead servants
(the Forest Wraiths) still keep it. An original design for Vaelthorn. v01 stays beside it as v01.glb; its script is in git.

What is where (Blender x, y; the origin and every way in as in v01):
- the gate (0, -50): a broken tower and a stump, an arch between them, two stone servants with cold lanterns before it;
- the great hall (x +-22, y 14 .. 40): its front gable stands 36 high over the door, the great window in it with its last
  panes, behind it the chandelier with cold candles on the bare ridge; inside the long table still laid, the master's chair
  with his cloak, chairs under dust sheets by the ghost fire, a cradle, a stopped clock, faceless portraits;
- the round tower (-44, 36): torn open to the court, a stair's stump, the watch fire without smoke on its upper floor, half a spire;
- the fountain (0, -16) of the veiled Lady with a cold flame in her hands;
- the servants' burial court (the wraiths' plaza, (-26, -24)): flagstones round the House's spiral, the graves in two arcs round
  it, each with its servant's brass disc;
- the Lady's dancing floor (the Elite's place, (15.9, -30.5)): rings of pale and dark tiles, a great cracked mirror, columns;
- the servants' kitchen (x -50 .. -36, y 2 .. 18): hearth, the board of brass tokens, aprons on pegs, house bells;
- the arcade with its garden and well (east), the family crypt's stairs (x 38 .. 46, y 26 .. 40), the outer wall.
The House's sign is one spiral line (invented). No religious signs, no letters.

Units: 1 Blender unit = 1 stud of the art; the game enlarges it 1.45 times, so a 5-stud player is 3.45 units tall here.
One mesh a material, ruiny_<material> (a material over 4600 triangles split in numbered ones); a marker cube
`world_haunted_ruins_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py [--ver v02] [--no-render] [--samples 24] [--shots 1234] [--threads 1] [--pct 100]

Writes <ver>.glb and <ver>_1.png .. _4.png for montage.py (the forest, the sky and the red player are render-only).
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
VER = arg('--ver', 'v02')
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
    # ground, paving
    'trawa': '#3F5637', 'trawa2': '#374D31', 'mech': '#465F38', 'mech2': '#4A6338', 'ziemia': '#4B4237', 'ziemia2': '#3F382F',
    'plyty': '#666A6B', 'plyty2': '#585C60', 'marmur': '#8F9698', 'marmur2': '#3E4450', 'mrok': '#06070A',
    # stone (cold grey, a greenish mossy one), the statues
    'k_mid': '#6B6F74', 'k_dark': '#52565C', 'k_light': '#878B8E', 'k_ziel': '#5A6656', 'posag': '#7C868A', 'posag2': '#A2ACAE',
    'dachowka': '#3A414C', 'dachowka2': '#465060',
    # old timber, iron, brass, pewter
    'belki': '#3E332A', 'belki2': '#57493B', 'wegiel': '#1D1B1C', 'zelazo': '#26272C', 'mosiadz': '#94804F', 'cyna': '#8D9499',
    # plants
    'bluszcz': '#2D4A31', 'bluszcz2': '#3E5C35', 'kora': '#3A3129', 'kora2': '#2C261F', 'listowie': '#24402E',
    'listowie2': '#2E4D33', 'trawa_k': '#56683C',
    # the household
    'sztandar': '#33465C', 'sztandar2': '#463A5C', 'plachta': '#B4BBBD', 'obraz': '#3A4038', 'wosk': '#CFCBB8', 'papier': '#BDB59B',
    'glina': '#7A5B45', 'bochen': '#8A6A44', 'lina': '#6E6248',
    # glass, water
    'szyba2': '#8E867A', 'lustro': '#A9D3DC', 'lustro2': '#86B4C4', 'woda': '#16323A',
    # glow: ghost fire, cold blue fire, the few signs still faintly alight
    'duch': '#6CFFD8', 'duch2': '#78C8FF', 'znak': '#7FD8C4',
}
EMIT = {'duch': 2.2, 'duch2': 1.8, 'znak': 0.7, 'lustro': 0.35, 'lustro2': 0.3}
ROUGH = {'zelazo': 0.5, 'mosiadz': 0.4, 'cyna': 0.45, 'woda': 0.1, 'lustro': 0.15, 'lustro2': 0.15, 'sztandar': 0.95, 'sztandar2': 0.95}
METAL = {'zelazo': 0.6, 'mosiadz': 0.7, 'cyna': 0.6}
CTX = {'c_ground': '#33492F', 'c_pine': '#1D3828', 'c_pine2': '#23402C', 'c_trunk': '#30261D', 'c_far': '#34405A',
       'c_far2': '#3E4A68', 'c_man': '#C22A22', 'c_road': '#4A4136', 'c_fog': '#7FA8B8'}

GREEN = (0.42, 1.0, 0.85)       # ghost lantern light
BLUE = (0.5, 0.8, 1.0)

# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
LIGHTS = []   # (pos, W, colour, game range)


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
    if len(rings[-1]) == n and radii[-1] > 0.15:
        b.faces.new(rings[-1])


def seg_dist(p, a, b):
    p, a, b = Vector((p[0], p[1])), Vector((a[0], a[1])), Vector((b[0], b[1]))
    d = b - a
    t = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
    return (p - (a + d * t)).length


# ---------------------------------------------------------------- layout
GX = (-62.0, 62.0)
GY = (-61.5, 57.0)
WX, WY0, WY1 = 56.0, -50.0, 50.0           # curtain wall: x +-56, y -50..50
HALL = (-22.0, 22.0, 14.0, 40.0)           # great hall outer walls x0, x1, y0, y1
TOWER = (-44.0, 36.0, 6.2)                 # round tower centre, outer radius
FOUNT = (0.0, -16.0)                       # dry fountain
CRYPT = (38.0, 46.0, 26.0, 40.0)           # crypt cut (hole in the ground) x0, x1, y0, y1
ARC_X = 34.0                               # east arcade columns
ARC_Y = [-30.0 + 6.4 * i for i in range(7)]
OUTB = (-50.0, -36.0, 2.0, 18.0)           # the servants' kitchen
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


# ---------------------------------------------------------------- the paving: worn slabs that follow the ground
LIFT = 0.2                  # the slabs' tops over the ground (art's own units)
PLAZA = (-26.0, -24.0, 19.6)               # the servants' burial court (the wraiths' plaza)
DANCE = (15.9, -30.5, 13.6)                # the Lady's dancing floor (the Elite's place)


def in_hall(x, y, m=0.0):
    return HALL[0] + 1.6 + m < x < HALL[1] - 1.6 - m and HALL[2] + 1.6 + m < y < HALL[3] - 1.6 - m


def in_kitchen(x, y, m=0.0):
    return OUTB[0] + 0.7 + m < x < OUTB[1] + 1.4 - m and OUTB[2] + 0.7 + m < y < OUTB[3] - 0.7 - m


def in_walk(x, y, m=0.0):
    return ARC_X - 1.6 + m < x < ARC_X + 5.4 - m and ARC_Y[0] - 2 + m < y < ARC_Y[-1] + 2 - m


def paved(x, y):
    """Whether the point lies on one of the laid floors (the edges are ragged: `floor` is a little high there)."""
    return (in_hall(x, y) or in_kitchen(x, y) or in_walk(x, y)
            or math.hypot(x - PLAZA[0], y - PLAZA[1]) < PLAZA[2] - 1
            or math.hypot(x - DANCE[0], y - DANCE[1]) < DANCE[2]
            or 6.0 < math.hypot(x - FOUNT[0], y - FOUNT[1]) < 9.2
            or (abs(x) < 2.6 and (-57 < y < -9 or -8 < y < HALL[2] + 1.6)))


def floor(x, y):
    return ground(x, y) + (LIFT if paved(x, y) else 0.0)


def flag(m, poly, lift=LIFT, drop=0.3, tilt=(0.0, 0.0), out=0.07):
    """One laid slab: the outline `poly` (xy, counter-clockwise), its top on the ground + lift, its sides splayed into
    the earth, no underside."""
    b = bm(m)
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    top, bot = [], []
    for x, y in poly:
        z = ground(x, y) + lift + tilt[0] * (x - cx) + tilt[1] * (y - cy)
        top.append(b.verts.new((x, y, z)))
        d = math.hypot(x - cx, y - cy) or 1.0
        bot.append(b.verts.new((x + (x - cx) / d * out, y + (y - cy) / d * out, ground(x, y) - drop)))
    b.faces.new(top)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((bot[i], bot[j], top[j], top[i]))


def shrink(poly, g):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    return [(x - (x - cx) / (math.hypot(x - cx, y - cy) or 1) * g, y - (y - cy) / (math.hypot(x - cx, y - cy) or 1) * g)
            for x, y in poly]


FLAGS = ('plyty', 'plyty', 'plyty', 'plyty2', 'plyty2', 'k_dark')


def flags(inside, box4, step, jit, seed, mats=FLAGS, miss=0.06, turn=0.0, gap=0.13, lift=LIFT):
    """Irregular flagstones on a jittered grid (its corners shared, so the joints run on): `inside(x, y)` says 0..1 how
    likely a slab still lies there."""
    rr = random.Random(seed)
    x0, x1, y0, y1 = box4
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = int((x1 - x0) / step) + 3, int((y1 - y0) / step) + 3
    ct, st = math.cos(turn), math.sin(turn)
    pts = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            u = (i - nx / 2 + (0.5 if j % 2 else 0.0) * (1 if jit > 0.2 else 0)) * step + rr.uniform(-jit, jit) * step
            v = (j - ny / 2) * step + rr.uniform(-jit, jit) * step
            pts[i, j] = (cx + u * ct - v * st, cy + u * st + v * ct)
    for j in range(ny):
        for i in range(nx):
            q = [pts[i, j], pts[i + 1, j], pts[i + 1, j + 1], pts[i, j + 1]]
            mx, my = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            if rr.random() > min(inside(*p) for p in q + [(mx, my)]) or rr.random() < miss:
                continue
            flag(rr.choice(mats), shrink(q, gap), lift + rr.uniform(-0.05, 0.03), tilt=(rr.uniform(-0.012, 0.012),
                                                                                       rr.uniform(-0.012, 0.012)))


def ring_flags(c, r0, r1, n, seed, mats, miss=0.0, keep=None, off=0.0, gap=0.06, lift=LIFT):
    rr = random.Random(seed)
    for k in range(n):
        a0, a1 = 2 * math.pi * (k + off) / n, 2 * math.pi * (k + 1 + off) / n
        poly = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
        mx, my = sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4
        if rr.random() < miss or (keep and not keep(mx, my)):
            continue
        m = mats[k % len(mats)] if isinstance(mats, tuple) else mats
        flag(m, shrink(poly, gap), lift + rr.uniform(-0.012, 0.012), out=0.04)


def disc(m, c, r, n, lift, off=0.0):
    flag(m, [(c[0] + r * math.cos(2 * math.pi * (k + off) / n), c[1] + r * math.sin(2 * math.pi * (k + off) / n))
             for k in range(n)], lift)


def spiral(m, M, r0, r1, turns, w, n=20, depth=0.05):
    """The House's sign (invented): a single spiral line in the local XZ plane, its face to -Y; one strip."""
    b = bm(m)
    rows = []
    for i in range(n + 1):
        t = i / n
        a = t * turns * 2 * math.pi
        r = r0 + (r1 - r0) * t
        ww = w * (0.55 + 0.45 * t)
        rows.append([b.verts.new(M @ Vector(((r + s * ww / 2) * math.cos(a), -depth, (r + s * ww / 2) * math.sin(a))))
                     for s in (-1, 1)])
    for p, q in zip(rows, rows[1:]):
        b.faces.new((p[0], p[1], q[1], q[0]))


def floor_spiral(m, x, y, r0, r1, turns, w, n, lift):
    """The House's sign laid in a floor: the strip follows the ground."""
    b = bm(m)
    rows = []
    for i in range(n + 1):
        t = i / n
        a, r = t * turns * 2 * math.pi - math.pi / 2, r0 + (r1 - r0) * t
        ww = w * (0.55 + 0.45 * t)
        row = []
        for s in (-1, 1):
            px, py = x + (r + s * ww / 2) * math.cos(a), y + (r + s * ww / 2) * math.sin(a)
            row.append(b.verts.new((px, py, ground(px, py) + lift)))
        rows.append(row)
    for p, q in zip(rows, rows[1:]):
        b.faces.new((p[0], p[1], q[1], q[0]))


def paving():
    px, py, pr = PLAZA
    dx, dy, dr = DANCE
    fx, fy = FOUNT

    def path_free(x, y):
        return 0.0 if (math.hypot(x - dx, y - dy) < dr + 0.1 or math.hypot(x - fx, y - fy) < 9.3
                       or math.hypot(x - px, y - py) < pr - 0.6) else 1.0
    # the dancing floor: rings of pale and dark tiles about a pale round stone with the House's spiral, a border
    disc('k_light', (dx, dy), 2.05, 12, LIFT)
    floor_spiral('mosiadz', dx, dy, 0.15, 1.65, 2.6, 0.3, 28, LIFT + 0.05)
    radii = [2.15, 4.5, 6.9, 9.3, 11.6]
    for k, (a, b_) in enumerate(zip(radii, radii[1:])):
        ring_flags((dx, dy), a, b_, (8, 12, 18, 24)[k], 41 + k, ('marmur', 'marmur2') if k % 2 else ('marmur2', 'marmur'),
                   miss=(0.0, 0.0, 0.05, 0.12)[k])
    ring_flags((dx, dy), 11.7, 13.6, 26, 47, ('k_mid', 'plyty', 'plyty2'), miss=0.14, off=0.3)
    # the burial court: flagstones round a sunk round stone, the spiral in it
    disc('k_light', (px, py), 3.3, 14, LIFT + 0.02)
    ring_flags((px, py), 3.42, 5.3, 14, 51, ('k_dark', 'plyty2'), off=0.5)
    floor_spiral('mosiadz', px, py, 0.3, 2.85, 2.4, 0.42, 30, LIFT + 0.07)

    def court(x, y):
        d = math.hypot(x - px, y - py)
        return 0.0 if d < 5.35 else (1.0 if d < pr - 3.5 else max(0.0, 1.0 - (d - pr + 3.5) / 5.0))
    flags(court, (px - pr - 2, px + pr + 2, py - pr - 2, py + pr + 2), 3.3, 0.2, 53, miss=0.05, turn=0.35)
    # round the fountain, the way in, the way on to the hall's door
    ring_flags(FOUNT, 6.25, 9.0, 18, 57, ('plyty', 'plyty2', 'k_dark', 'plyty'), miss=0.05)
    flags(lambda x, y: path_free(x, y) if abs(x) < 4.1 and -56.2 < y < -21 else 0, (-3.8, 3.8, -58, -24), 2.75, 0.12, 59, miss=0.05)
    flags(lambda x, y: path_free(x, y) if abs(x) < 4.1 and y < HALL[2] + 1.8 else 0, (-3.8, 3.8, -8, 16), 2.75, 0.12, 61,
          miss=0.04)
    # the floors indoors, the arcade's walk
    flags(lambda x, y: 1.0 if in_hall(x, y, -0.9) and not (x > 17 and 21 < y < 31) else 0.0, HALL, 3.4, 0.07, 63, miss=0.05,
          mats=('plyty', 'plyty2', 'plyty', 'k_mid'))
    flags(lambda x, y: 1.0 if in_kitchen(x, y, -0.7) else 0.0, OUTB, 3.0, 0.1, 65, miss=0.05)
    flags(lambda x, y: 1.0 if in_walk(x, y, -0.4) else 0.0, (ARC_X - 1.6, ARC_X + 5.4, ARC_Y[0] - 2, ARC_Y[-1] + 2), 2.9, 0.12,
          67, miss=0.12)
    # stepping stones: to the kitchen, to the tower, to the crypt, from the dancing floor to the arcade
    rr = random.Random(71)
    for pts in ([(-31, -4), (-34, 2), (-37, 7)], [(-31, 2), (-31, 14), (-34, 27), (-36, 35)],
                [(8, -4), (16, 3), (26, 12), (34, 20), (41, 23)], [(29, -23), (32.5, -20)]):
        for a, b_ in zip(pts, pts[1:]):
            n = max(1, round(math.hypot(b_[0] - a[0], b_[1] - a[1]) / 3.1))
            for k in range(n):
                x = a[0] + (b_[0] - a[0]) * (k + 0.5) / n + rr.uniform(-0.6, 0.6)
                y = a[1] + (b_[1] - a[1]) * (k + 0.5) / n + rr.uniform(-0.6, 0.6)
                r, o = rr.uniform(1.05, 1.45), rr.uniform(0, 1)
                flag(rr.choice(FLAGS), [(x + r * rr.uniform(0.85, 1.1) * math.cos(2 * math.pi * (i + o) / 5),
                                         y + r * rr.uniform(0.85, 1.1) * math.sin(2 * math.pi * (i + o) / 5))
                                        for i in range(5)], LIFT * 0.8)


# ---------------------------------------------------------------- the ground
MATS = ['trawa', 'trawa2', 'mech', 'ziemia', 'ziemia2']


def in_crypt(x, y):
    return CRYPT[0] < x < CRYPT[1] and CRYPT[2] < y < CRYPT[3]


PATHS = [([(0.0, -58.0), (0.0, 15.0)], 3.6), ([(-31, -6), (-31, 14), (-36, 35)], 1.5), ([(-31, 0), (-37, 8)], 1.5),
         ([(8, -4), (26, 12), (42, 24)], 1.5), ([(-56, -4), (-44, -12)], 2.0), ([(-56, -34), (-44, -30)], 2.0),
         ([(24, 34), (30, 30), (38, 22)], 1.0)]


def path_d(x, y):
    best = min(math.hypot(x - PLAZA[0], y - PLAZA[1]) - PLAZA[2] - 0.6, math.hypot(x - DANCE[0], y - DANCE[1]) - DANCE[2] - 0.8,
               math.hypot(x - FOUNT[0], y - FOUNT[1]) - 9.4)
    for pts, hw in PATHS:
        for a, b_ in zip(pts, pts[1:]):
            best = min(best, seg_dist((x, y), a, b_) - hw)
    return best


def ground_mesh():
    step = 4.6
    xs = sorted(set([round(GX[0] + i * step, 2) for i in range(37)] + [CRYPT[0], CRYPT[1], GX[1]]))
    ys = sorted(set([round(GY[0] + i * step, 2) for i in range(34)] + [CRYPT[2], CRYPT[3], GY[1]]))
    xs = [x for x in xs if GX[0] <= x <= GX[1] and (x in (CRYPT[0], CRYPT[1]) or min(abs(x - CRYPT[0]), abs(x - CRYPT[1])) > 0.9)]
    ys = [y for y in ys if GY[0] <= y <= GY[1] and (y in (CRYPT[2], CRYPT[3]) or min(abs(y - CRYPT[2]), abs(y - CRYPT[3])) > 0.9)]
    rr = random.Random(5)
    b = bmesh.new()
    grid = []
    nx, ny = len(xs), len(ys)
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            rim = min(i, nx - 1 - i, j, ny - 1 - j)
            fixed = x in (CRYPT[0], CRYPT[1]) or y in (CRYPT[2], CRYPT[3])
            jx = 0 if fixed else rr.uniform(-0.5, 0.5)
            jy = 0 if fixed else rr.uniform(-0.5, 0.5)
            px, py = x + jx, y + jy
            z = ground(px, py)
            if not (fixed or paved(px, py) or path_d(px, py) < 1.0):
                z += rr.uniform(-0.08, 0.1)
            if rim == 0:          # the edge dives well under the terrain, its line uneven
                px += rr.uniform(0, 1.8) * (1 if i == 0 else -1 if i == nx - 1 else 0)
                py += rr.uniform(0, 1.8) * (1 if j == 0 else -1 if j == ny - 1 else 0)
                z -= 3.0
            elif rim == 1:
                z -= 0.2
            row.append(b.verts.new((px, py, z)))
        grid.append(row)
    for j in range(ny - 1):
        for i in range(nx - 1):
            if not in_crypt((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2):
                b.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.triangulate(b, faces=b.faces)
    for f in b.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    sub = {m: (bmesh.new(), {}) for m in MATS}
    for f in b.faces:
        c = f.calc_center_median()
        x, y = c.x, c.y
        pd = path_d(x, y) + rr.uniform(-0.5, 0.5)
        shade = math.sin(x * 0.13 + 1.1) * math.cos(y * 0.17 - 0.4) + 0.5 * math.sin(x * 0.31 - y * 0.23) + rr.uniform(-0.25, 0.25)
        wall_near = max(abs(x) / WX, abs(y) / WY1) > 0.9
        if y < -53.5:
            m = 'ziemia' if abs(x) < 3.6 else 'trawa'
        elif pd < 0 or math.hypot(x - TOWER[0], y - TOWER[1]) < TOWER[2] or in_hall(x, y) or in_kitchen(x, y) or in_walk(x, y):
            m = 'ziemia' if rr.random() < 0.7 else 'ziemia2'
        elif pd < 1.2 and rr.random() < 0.3:
            m = 'ziemia2'
        elif shade > 0.75 or (wall_near and rr.random() < 0.3):
            m = 'mech'
        else:
            m = 'trawa' if shade > -0.05 else 'trawa2'
        g, vm = sub[m]
        for v in f.verts:
            if v not in vm:
                vm[v] = g.verts.new(v.co)
        g.faces.new([vm[v] for v in f.verts])
    for m, (g, _) in sub.items():
        merge(g, m)
    b.free()


# ---------------------------------------------------------------- masonry: courses of real blocks in running bond
STONES = ('k_mid', 'k_mid', 'k_mid', 'k_dark', 'k_dark', 'k_light', 'k_ziel')
JOINT = 0.012   # neighbours overlap by this at each side: a gap would let the daylight through the wall
SEGS = {}       # wall name -> [(p0, p1, ztop, normal, t, yaw)]
RUNS = {}       # wall name -> (a, b, t, opens, foot)


def stone(rr):
    return rr.choice(STONES)


def stone_at(rr, z):
    """A block's colour by its height over the wall's foot: damp and mossy low down, paler where the rain washes it."""
    r = rr.random()
    if z < 1.8:
        return 'k_ziel' if r < 0.4 else 'k_dark' if r < 0.8 else 'k_mid'
    if z < 7:
        return 'k_mid' if r < 0.55 else 'k_dark' if r < 0.8 else 'k_ziel' if r < 0.9 else 'k_light'
    return 'k_mid' if r < 0.5 else 'k_light' if r < 0.75 else 'k_dark'


def block(m, p, under=False):
    """A block from its 8 corners: 4 low ones counter-clockwise from above, the 4 over them; no underside unless asked."""
    b = bm(m)
    v = [b.verts.new(q) for q in p]
    for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)) + (((3, 2, 1, 0),) if under else ()):
        b.faces.new([v[i] for i in f])


def masonry(a, b_, t, prof, seed, opens=(), course=1.9, blen=3.3, foot=None, plinth=0.0, moss=0.16, lintel=False):
    """A ruined wall of blocks from a to b (xy), t thick. `prof(s)`, s 0..1: how high over its foot it still stands.
    opens = [(s0, s1, sill, spring[, ring])] in studs along the wall: an opening from its sill to the springing line and a
    round arch over it (ring: the thickness of its voussoirs, laid by `arch`); without a ring a flat lintel's place.
    lintel: a flat opening carries the courses over it.
    Returns the cells (s0, s1, top over the foot) of its standing columns."""
    rr = random.Random(seed)
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    L = (b_ - a).length
    u = (b_ - a).normalized()
    nrm = Vector((-u.y, u.x, 0))
    top = max(prof(k / 60) for k in range(61))

    def zf(s):
        return foot if foot is not None else ground(*(a + u * s).xy)

    def half(o, z):
        """half the opening's width at the height z"""
        w = (o[1] - o[0]) / 2
        if z < (o[2] if o[2] > 0 else -9.0) - 1e-3 or len(o) < 4:
            return 0.0
        if z <= o[3] + 1e-3:
            return w
        if len(o) < 5:
            return 0.0
        rm = w + o[4] * 0.55
        return math.sqrt(max(0.0, rm * rm - (z - o[3]) ** 2))

    def over(o, z0, z1):
        """half the width left free at the top of the course z0 .. z1: the blocks' leaning edge keeps out of the opening"""
        w0, w1 = half(o, z0), half(o, z1)
        if len(o) < 5 or z1 <= o[3]:
            return w1
        a0, dz, keep = z0 - o[3], z1 - z0, (o[1] - o[0]) / 2 + 0.06
        while w1 < w0 and (w0 * dz + a0 * (w0 - w1)) / math.hypot(dz, w0 - w1) < keep:
            w1 += 0.05
        crown = (o[1] - o[0]) / 2 + o[4]
        if w1 <= 0.0 and z1 - o[3] > crown and crown - a0 > 0.3:      # past the ring's crown the two edges cross: no gap over it
            w1 = -min(0.9, (z1 - o[3] - crown) * w0 / (crown - a0))
        return min(w1, w0)
    levels = [-0.7]
    while levels[-1] < top:
        z = levels[-1] + course * rr.uniform(0.88, 1.12) + (0.5 if len(levels) == 1 else 0)
        for o in opens:
            for h in (o[2], o[3]):
                if h > 0 and abs(h - z) < course * 0.5:
                    z = h
        levels.append(z if z > levels[-1] + 0.5 else levels[-1] + course)
    stands, under_ = [], None
    for k, (z0, z1) in enumerate(zip(levels, levels[1:])):
        cuts = sorted(((o[0] + o[1]) / 2 - half(o, z0 + 0.01), (o[0] + o[1]) / 2 - over(o, z0 + 0.01, z1 - 0.01),
                       (o[0] + o[1]) / 2 + half(o, z0 + 0.01), (o[0] + o[1]) / 2 + over(o, z0 + 0.01, z1 - 0.01)) for o in opens
                      if half(o, z0 + 0.01) > 0.05)
        spans, at = [], (0.0, 0.0)
        for lb, lt, rb, rt in cuts:
            spans.append((at, (lb, lt)))
            at = (rb, rt)
        spans.append((at, (L, L)))
        laid = []
        # what carries this course: the blocks of the last one, the arches
        bed = None if under_ is None else under_ + [(o[0] - 0.6, o[1] + 0.6) for o in opens
                                                    if (z1 > o[3] + 0.01 if len(o) > 4 else lintel and z0 > o[3] - 0.01)]
        for (sb0, st0), (sb1, st1) in spans:
            if sb1 - sb0 < 0.15 and st1 - st0 < 0.15:
                continue
            n = max(1, round((sb1 - sb0) / blen))
            shift = 0.5 if k % 2 else 0.0
            cut = [0.0] + sorted(min(0.96, max(0.04, (i + shift + rr.uniform(-0.16, 0.16)) / n)) for i in range(0 if k % 2 else 1, n)) + [1.0]
            cut = [c for i, c in enumerate(cut) if i == 0 or c - cut[i - 1] > 0.12 / n or c == 1.0]
            for c0, c1 in zip(cut, cut[1:]):
                # upright joints; only the edge at an opening leans with its arch (leaning the whole course tore wedges in it)
                q = [sb0 + (sb1 - sb0) * c0, sb0 + (sb1 - sb0) * c1] * 2
                q[2] = st0 if c0 == 0.0 else min(max(q[2], st0), st1)
                q[3] = st1 if c1 == 1.0 else min(max(q[3], st0), st1)
                s = (q[0] + q[1]) / 2
                hp = prof(max(0.0, min(1.0, s / L)))
                if hp <= 0.05 or z1 > hp + course * 0.45 + rr.uniform(-0.25, 0.25):
                    continue
                if bed is not None:
                    on = [(max(q[0], e0), min(q[1], e1)) for e0, e1 in bed if min(q[1], e1) - max(q[0], e0) > 0.05]
                    if sum(e1 - e0 for e0, e1 in on) < 0.5 * (q[1] - q[0]):
                        continue
                    lo, hi = min(e[0] for e in on) - 0.35, max(e[1] for e in on) + 0.35
                    # (an edge that leans over an arch is carried by it: cutting it short left a hole beside the ring)
                    q = [max(q[0], lo), min(q[1], hi), q[2] if q[2] < q[0] - 1e-3 else max(q[2], lo), q[3] if q[3] > q[1] + 1e-3 else min(q[3], hi)]
                juts = bed is not None and sum(e1 - e0 for e0, e1 in on) < (q[1] - q[0]) - 0.15     # it juts out: seen from below
                last = z1 + course * 0.75 > hp + course * 0.45
                laid.append((min(q[0], q[2]), max(q[1], q[3])))
                heads = any(o[0] - 0.4 < s < o[1] + 0.4 or (laid[-1][0] < o[1] - 0.05 and laid[-1][1] > o[0] + 0.05) for o in opens)
                laps = 0.18 if k and not heads else 0.0   # let into the course below
                tt = t / 2 * rr.uniform(0.95, 1.05) + (plinth if k == 0 else 0)
                off = rr.uniform(-0.06, 0.06)
                foot_t = t / 2 * 0.95 - 0.06      # its foot stands inside any block below: no open underside juts out
                p = []
                for lay, z in ((0, z0), (1, z1)):
                    for sx, sy in ((0, -1), (1, -1), (1, 1), (0, 1)):
                        chip = rr.uniform(0.0, 0.5) if last and lay else 0.0
                        # a course's free end draws in at its foot: flush with the one below the lap would flicker
                        free = 0.0 if lay else 0.03 if c0 == 0.0 and sx == 0 else -0.03 if c1 == 1.0 and sx == 1 else 0.0
                        w = a + u * (q[lay * 2 + sx] + (-JOINT if sx == 0 else JOINT) + free) + nrm * (sy * foot_t if laps and not lay else sy * tt * (1 - chip * 0.12) + off)
                        p.append(Vector((w.x, w.y, zf(s) + z - chip * 0.3 - (0.0 if lay else laps))))
                block(stone_at(rr, z0), p, under=juts or heads)
                stands.append((min(q[0], q[2]), max(q[1], q[3]), z0, z1))
                if last and rr.random() < moss:
                    m = [w + Vector((0, 0, 0.03)) for w in p[4:]]
                    mid = sum(m, Vector()) / 4 + Vector((0, 0, 0.35))
                    hull('mech2', [mid + (w - mid) * 1.05 - Vector((0, 0, 0.12)) for w in m] + [mid])
        under_ = laid
    # the columns' tops for the collision and the ivy
    cells = []
    marks = {0.0, L} | {round(L * i / max(1, round(L / 2.0)), 3) for i in range(1, max(1, round(L / 2.0)))}
    for o in opens:
        marks = {m for m in marks if not o[0] - 0.4 < m < o[1] + 0.4} | {o[0], o[1]}
    marks = sorted(marks)
    for s0, s1 in zip(marks, marks[1:]):
        s = (s0 + s1) / 2
        cells.append((s0, s1, max([c[3] for c in stands if c[0] - 0.05 <= s <= c[1] + 0.05], default=-0.6)))
    return cells


def wall(name, a, b_, t, prof, seed, opens=(), foot=None, **k):
    """A wall of `masonry` that stops the player: its columns are kept in SEGS (tools/kit/world_models.py reads them)."""
    cells = masonry(a, b_, t, prof, seed, opens, foot=foot, **k)
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    u = (b_ - a).normalized()
    out = []
    for s0, s1, top in cells:
        p0, p1 = (a + u * s0).xy, (a + u * s1).xy
        z = foot if foot is not None else min(ground(*p0), ground(*p1))
        out.append((p0, p1, z + top, Vector((-u.y, u.x, 0)), t, math.atan2(u.y, u.x)))
    SEGS[name] = out
    RUNS[name] = (tuple(a.xy), tuple(b_.xy), t, tuple(opens), foot)
    return out


def arch(c, yaw, span, depth, mat_seed, n=7, thick=0.9, broken=0, gap=-0.01, keystone=True):
    """A round arch of n voussoirs: centre c = springing-line middle (x, y, z), local X across the span, local Y deep.
    broken removes that many voussoirs from the +X end."""
    rr = random.Random(mat_seed)
    M = mtx(c, (0, 0, yaw))
    r0 = span / 2
    r1 = r0 + thick
    for i in range(n - broken):
        a1 = math.pi - math.pi * i / n - gap / r1
        a0 = math.pi - math.pi * (i + 1) / n + gap / r1
        key = keystone and i == n // 2
        d = depth / 2 + (0.18 if key else rr.uniform(-0.03, 0.05) + (0.1 if i % 2 else 0.0))
        r1k = r1 + (0.3 if key else 0)
        block('k_light' if key or (rr.random() < 0.25) != (i % 2 == 1) else 'k_mid',
              [M @ Vector((r * math.cos(an), dy, r * math.sin(an))) for r in (r0, r1k)
               for an, dy in ((a0, -d), (a0, d), (a1, d), (a1, -d))], under=True)


def rubble(c, r, n, seed, z=None, heap=True):
    """Fallen blocks, each lying on a face, sunk a little; a low earth heap under them."""
    rr = random.Random(seed)
    x, y = c
    if heap:
        zz = floor(x, y) if z is None else z
        rock(rr.choice(('mech2', 'k_dark')), (x, y, zz - 0.25), (r, r * rr.uniform(0.6, 0.9), r * 0.3), seed, 8, flat=0.3)
    for k in range(n):
        a = rr.uniform(0, 2 * math.pi)
        d = (k + 0.5) / n * r * 1.15
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        s = rr.uniform(0.9, 1.7) * (1.1 - 0.3 * d / r)
        h = s * rr.uniform(0.6, 0.85)
        pz = (floor(px, py) if z is None else z) + h * (0.24 if z is None else 0.36) + (max(0, (1 - d / r)) * r * 0.12 if heap else 0)
        box(stone(rr), (px, py, pz), (s * rr.uniform(1.0, 1.6), s, h),
            (rr.uniform(-0.18, 0.18), rr.uniform(-0.18, 0.18), rr.uniform(0, 3.14)))


def ivy_on(segs, count, seed, side=None, minh=2.5):
    """Ivy hanging from the tops of `count` segments of a wall: leaf diamonds a hair off the face, denser at the top."""
    rr = random.Random(seed)
    cand = [s for s in segs if s[2] - ground(*s[0]) > minh]
    rr.shuffle(cand)
    for p0, p1, top, nrm, t, yaw in cand[:count]:
        n_ = Vector(nrm) * (side if side is not None else rr.choice((-1, 1)))
        u = Vector((p1.x - p0.x, p1.y - p0.y, 0)).normalized()
        gz = ground(*((p0 + p1) / 2))
        for k in range(2):
            base_ = Vector((p0.x, p0.y, 0)).lerp(Vector((p1.x, p1.y, 0)), rr.uniform(0, 1)) + n_ * (t / 2 + 0.12)
            length = rr.uniform(0.4, 0.9) * (top - gz)
            z = top - 0.2
            while z > top - length:
                sz = rr.uniform(0.6, 1.0) * (1.15 - 0.4 * (top - z) / length)
                ang = rr.uniform(0, 6.28)
                d1 = (u * math.cos(ang) + Vector((0, 0, 1)) * math.sin(ang)) * sz
                d2 = (u * -math.sin(ang) + Vector((0, 0, 1)) * math.cos(ang)) * sz * 0.6
                cc = Vector((base_.x, base_.y, z)) + u * rr.uniform(-0.45, 0.45)
                quad(rr.choice(('bluszcz', 'bluszcz', 'bluszcz2')),
                     [cc + d1, cc + d2 + n_ * 0.05, cc - d1, cc - d2 + n_ * 0.05], n_)
                z -= rr.uniform(0.65, 1.0)


# ---------------------------------------------------------------- lanterns, candles, the household's things
def lantern(c, yaw, s=1.0, rng=0, blue=False):
    """A six-sided iron lantern standing on `c`: foot, bars, a small cold flame, a peaked cap with a ring."""
    M = mtx(c, (0, 0, yaw)) @ Matrix.Scale(s, 4)
    p = [(math.cos(k * math.pi / 3), math.sin(k * math.pi / 3)) for k in range(6)]
    boxM('zelazo', M, (0, 0, 0.07), (0.95, 0.95, 0.14))
    for x, y in p[::2]:
        beam('zelazo', M @ Vector((x * 0.47, y * 0.47, 0.1)), M @ Vector((x * 0.47, y * 0.47, 1.4)), 0.1 * s)
    hull('zelazo', [(x * 0.66, y * 0.66, 1.4) for x, y in p] + [(x * 0.2, y * 0.2, 1.95) for x, y in p[::2]] + [(0, 0, 2.25)], M)
    hull('duch2' if blue else 'duch', [(x * 0.27, y * 0.27, 0.45) for x, y in p[::2]] + [(0, 0, 0.14), (0.04, 0, 1.25)], M)
    if rng:
        q = M @ Vector((0, 0, 0.9))
        LIGHTS.append((tuple(q), 120, BLUE if blue else GREEN, rng))


def ghost_lantern(x, y, seed, h=4.3, rng=18):
    """A cold lantern standing on top of a squared stone post with a stepped foot."""
    rr = random.Random(seed)
    z = floor(x, y)
    yaw = rr.uniform(0, 1.5)
    box('k_dark', (x, y, z + 0.15), (1.5, 1.5, 0.9), (0, 0, yaw))
    M = mtx((x, y, z), (0, 0, yaw))
    hull(rr.choice(('k_mid', 'k_ziel')), [(sx * w, sy * w, zz) for w, zz in ((0.45, 0.5), (0.34, h)) for sx in (-1, 1) for sy in (-1, 1)], M)
    boxM('k_light', M, (0, 0, h + 0.12), (1.05, 1.05, 0.3))
    lantern((x, y, z + h + 0.27), yaw, 0.95, rng)
    POSTS.append((x, y, 0.6, z, z + h + 2.2))


POSTS = []      # (x, y, r, foot, top): the round solids the collision takes over
CANDLES = []


def candle(m, p, h=0.45, r=0.1, flame=True):
    cyl(m, p, r, h, 5, r * 0.85)
    if flame:
        x, y, z = p
        hull('duch', [(x - 0.09, y - 0.05, z + h + 0.06), (x + 0.09, y - 0.05, z + h + 0.06), (x, y + 0.1, z + h + 0.06),
                      (x + 0.02, y, z + h + 0.4)])


def candelabrum(x, y, z, yaw, h=4.6):
    """A standing iron candelabrum: a foot, a stem, three candles in a fan (a curved arm, no straight cross-bar)."""
    M = mtx((x, y, z), (0, 0, yaw))
    cyl('zelazo', (x, y, z), 0.6, 0.18, 6, 0.4)
    pole('zelazo', (x, y, z + 0.1), (x, y, z + h * 0.75), 0.09, 5)
    for k in (-1, 1):
        tube('zelazo', [M @ Vector((0, 0, h * 0.45)), M @ Vector((k * 0.75, 0, h * 0.5)), M @ Vector((k * 0.95, 0, h * 0.72))],
             [0.08, 0.08, 0.1], 4)
        candle('wosk', tuple(M @ Vector((k * 0.95, 0, h * 0.72))), 0.5)
    candle('wosk', (x, y, z + h * 0.75), 0.7, 0.13)


def chair(x, y, z, yaw, s=1.0, lay=None, back=2.9):
    """A high-backed chair, its front to local -Y; `lay`: tipped over on its back."""
    M = mtx((x, y, z), (0, 0, yaw)) @ (Matrix.Translation((0, 0, 0.75)) @ Matrix.Rotation(-math.pi / 2, 4, 'X') if lay else Matrix()) \
        @ Matrix.Scale(s, 4)
    for sx in (-1, 1):
        boxM('belki', M, (sx * 0.55, -0.5, 0.6), (0.16, 0.16, 1.2))
        boxM('belki', M, (sx * 0.55, 0.5, back / 2), (0.18, 0.18, back))
    boxM('belki2', M, (0, 0, 1.25), (1.35, 1.25, 0.18))
    boxM('belki2', M, (0, 0.52, back - 0.75), (1.0, 0.1, 1.2))


def sheet(x, y, z, yaw, w, d, h, seat, seed):
    """A chair under a dust sheet: a seat's box and a taller back under one pale cloth, its hem in folds to the floor."""
    rr = random.Random(seed)
    M = mtx((x, y, z), (0, 0, yaw))
    n = 12
    b = bm('plachta')
    rows = []
    for lay, (zz, k) in enumerate(((-0.18, 1.22), (seat * 0.96, 1.0))):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            cx, sy = math.cos(a), math.sin(a)
            q = 1 / max(abs(cx), abs(sy)) ** 0.8
            f = k * ((1.0 + (0.1 if i % 2 else -0.07)) if lay == 0 else 1.0)
            zt = zz
            if lay == 1 and sy > 0.3:
                zt = h * (0.93 if abs(cx) > 0.3 else 1.0)       # the back's top edge
            row.append(b.verts.new(M @ Vector((cx * q * w / 2 * f, sy * q * d / 2 * f, zt + (rr.uniform(-0.06, 0.06) if lay else 0)))))
        rows.append(row)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((rows[0][i], rows[0][j], rows[1][j], rows[1][i]))
    # the lap (front), the drop of the back, its top
    c0 = b.verts.new(M @ Vector((0, d * 0.14, seat + 0.05)))
    c1 = b.verts.new(M @ Vector((0, d * 0.3, h * 1.02)))
    up = [i for i in range(n) if math.sin(2 * math.pi * i / n) > 0.3]
    for i in range(n):
        j = (i + 1) % n
        c = c1 if i in up and j in up else c0
        b.faces.new((rows[1][i], rows[1][j], c))
    b.faces.new((rows[1][up[0]], c1, c0))
    b.faces.new((c1, rows[1][up[-1]], c0))


def harp(x, y, z, yaw):
    """The House's harp, taller than a man, some of its strings gone."""
    M = mtx((x, y, z), (0, 0, yaw))
    hull('belki', [(sx * a, sy * b_, zz) for sx in (-1, 1) for sy in (-1, 1) for a, b_, zz in ((1.5, 0.75, -0.2), (1.5, 0.75, 0.3), (1.2, 0.5, 0.6))], M)
    pole('mosiadz', M @ Vector((-1.05, 0, 0.55)), M @ Vector((-1.25, 0, 6.0)), 0.2, 6)
    cyl('mosiadz', tuple(M @ Vector((-1.25, 0, 5.9))), 0.36, 0.5, 6, 0.26)
    hull('belki2', [(1.0 + a, sy * 0.42, 0.55) for a in (-0.25, 0.3) for sy in (-1, 1)] + [(1.5 + a, sy * 0.16, 4.7) for a in (-0.15, 0.25) for sy in (-1, 1)], M)
    tube('mosiadz', [M @ Vector(p) for p in ((-1.25, 0, 6.0), (-0.5, 0, 6.0), (0.2, 0, 5.2), (0.95, 0, 4.75), (1.6, 0, 4.75))], [0.26, 0.24, 0.2, 0.22, 0.26], 5)
    for k in (0, 1, 3, 4, 5):
        t = (k + 0.6) / 6.6
        tube('cyna', [M @ Vector((-0.85 + t * 2.0, 0, 5.85 - 1.25 * t ** 0.8)), M @ Vector((-0.55 + t * 1.75, 0, 0.6 + 2.3 * t * t))], [0.035, 0.035], 3)


def picture(c, yaw, w, h, empty=False, tilt=0.0, canvas='obraz'):
    """A great gilt frame on a wall, its face to local -Y: a sitter with no face, or the canvas cut out."""
    M = mtx(c, (0, 0, yaw)) @ Matrix.Rotation(tilt, 4, 'Y')
    for sx in (-1, 1):
        boxM('mosiadz', M, (sx * w / 2, 0, 0), (0.3, 0.24, h + 0.3))
    for sz in (-1, 1):
        boxM('mosiadz', M, (0, 0, sz * h / 2), (w, 0.2, 0.3))
    boxM('mrok' if empty else canvas, M, (0, 0.06, 0), (w - 0.2, 0.06, h - 0.2))
    if empty:       # the rags of the cut canvas
        hull(canvas, [(-w / 2 + 0.1, 0, h / 2 - 0.1), (-w / 2 + 0.1, 0, -h * 0.1), (-w * 0.2, -0.05, h * 0.2), (-w * 0.1, 0, h / 2 - 0.1),
                      (-w / 2 + 0.1, -0.04, h / 2 - 0.1)], M)
    else:
        hull('mrok', [(x * w * 0.36, y, -h / 2 + 0.2 + z) for y in (0.0, -0.05) for x, z in ((-1, 0), (1, 0), (-0.75, h * 0.36), (0.75, h * 0.36))], M)
        hull('wosk', [(math.cos(a) * w * 0.13, y, h * 0.13 + math.sin(a) * w * 0.17) for y in (0.0, -0.08)
                      for a in [k * math.pi / 4 for k in range(8)]], M)


def capped_head(M):
    """A servant's head: a bare face, hair at the neck, a frilled round cap set back on it."""
    hull('posag', [(0.36 * math.cos(a), 0.4 * math.sin(a), zz) for zz in (4.1, 4.6) for a in [k * math.pi / 3 for k in range(6)]]
         + [(0.0, -0.1, 3.72), (0.16, -0.3, 3.8), (-0.16, -0.3, 3.8), (0, -0.5, 4.2)], M)
    hull('k_dark', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.3, 0.2, 3.95), (0.38, 0.05, 4.6), (0.24, 0.48, 4.05), (0.3, 0.45, 4.6))], M)
    frill = [(r * (1 + (0.08 if i % 2 else -0.06)), i * math.pi / 5, dz) for i in range(10) for r, dz in ((0.57, 0.0), (0.55, 0.16))]
    C = M @ mtx((0, 0.04, 4.5), (0.2, 0, 0))
    hull('posag2', [(r * math.cos(a), r * math.sin(a), dz) for r, a, dz in frill], C)
    hull('posag2', [(r * math.cos(a), r * math.sin(a), dz) for r, dz in ((0.42, 0.1), (0.6, 0.45), (0.34, 0.85)) for a in [k * math.pi / 3 for k in range(6)]], C)


def servant(x, y, z, yaw, s=1.0, plinth=0.9, seed=1, lit=True, headless=False):
    """A stone servant of the House in a frilled cap and a bibbed apron, both hands before them round a cold lantern."""
    rr = random.Random(seed)
    if plinth:
        box('k_dark', (x, y, z + plinth * 0.275 - 1.2), (2.6 * s, 2.6 * s, plinth * 0.55 + 2.4), (0, 0, yaw))
        box('k_mid', (x, y, z + plinth * 0.75), (2.1 * s, 2.1 * s, plinth * 0.5), (0, 0, yaw))
    M = mtx((x, y, z + plinth), (0, 0, yaw)) @ Matrix.Scale(s, 4)
    b = bm('posag')
    n = 8
    prev = None
    for zz, rx, ry in ((0, 1.1, 1.0), (0.7, 1.0, 0.9), (1.9, 0.74, 0.64), (2.5, 0.4, 0.34), (3.4, 0.66, 0.42), (3.65, 0.22, 0.2), (3.95, 0.2, 0.2)):
        row = [b.verts.new(M @ Vector((rx * f * math.cos(a), ry * f * math.sin(a), zz))) for i in range(n)
               for a, f in ((2 * math.pi * i / n, 1.0 + (0.12 if i % 2 else -0.1) * (1 if zz < 1.5 else 0.2)),)]
        if prev:
            for i in range(n):
                j = (i + 1) % n
                b.faces.new((prev[i], prev[j], row[j], row[i]))
        prev = row
    b.faces.new(prev)
    # the apron, paler: a wide skirt, its band and bow, a bib with two straps
    hull('posag2', [(sx * w, -d, zz) for w, d, zz in ((0.78, 1.1, 0.3), (0.72, 0.84, 1.6), (0.4, 0.46, 2.4)) for sx in (-1, 1)]
         + [(sx * w, -d, zz) for w, d, zz in ((0.8, 0.7, 0.3), (0.4, 0.2, 2.4)) for sx in (-1, 1)], M)
    hull('posag2', [(sx * w, -d, zz) for w, d, zz in ((0.3, 0.46, 2.4), (0.36, 0.56, 3.25), (0.3, 0.2, 2.4), (0.36, 0.2, 3.25)) for sx in (-1, 1)], M)
    cyl('posag2', tuple(M @ Vector((0, 0, 2.35))), 0.47 * s, 0.26 * s, 8, 0.47 * s)
    for sx in (-1, 1):
        hull('posag2', [(sx * 0.05, 0.42, 2.48), (sx * 0.62, 0.62, 2.75), (sx * 0.62, 0.62, 2.2), (sx * 0.5, 0.42, 2.48)], M)
    # sleeves to the lantern
    for sx in (-1, 1):
        tube('posag', [M @ Vector((sx * 0.66, 0, 3.45)), M @ Vector((sx * 0.86, -0.35, 2.7)), M @ Vector((sx * 0.3, -1.05, 2.6))],
             [0.24 * s, 0.3 * s, 0.2 * s], 5)
    if headless:
        hull('posag', [(rr.uniform(-0.3, 0.3), rr.uniform(-0.25, 0.25), 3.9 + rr.uniform(0, 0.35)) for _ in range(7)], M)
    else:
        capped_head(M)
    if lit:
        q = M @ Vector((0, -1.12, 1.55))
        lantern(tuple(q), yaw, 0.62 * s, 14)
        tube('zelazo', [M @ Vector((-0.28, -1.12, 2.62)), M @ Vector((0, -1.12, 2.95)), M @ Vector((0.28, -1.12, 2.62))], [0.05] * 3, 4)


# ---------------------------------------------------------------- vegetation
def tuft(x, y, seed, s=1.0):
    rr = random.Random(seed)
    z = ground(x, y)
    for k in range(3):
        a = rr.uniform(0, 6.28)
        cyl(rr.choice(('trawa_k', 'trawa2', 'mech')), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), z - 0.1),
            0.3 * s, rr.uniform(0.7, 1.3) * s, 3, 0.0, (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), a))


def bush(x, y, seed, s=1.0):
    rr = random.Random(seed)
    z = ground(x, y)
    rock(rr.choice(('listowie', 'listowie2')), (x, y, z + 0.5 * s), (1.6 * s, 1.3 * s, 1.1 * s), seed, 10, flat=0.4)
    rock(rr.choice(('listowie2', 'bluszcz2')), (x + 0.7 * s, y + 0.3 * s, z + 0.9 * s), (0.9 * s, 0.8 * s, 0.8 * s),
         seed + 1, 8)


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


# ---------------------------------------------------------------- the great hall of House Vael
WINDOW = (9.6, 14.5, 20.6)      # the wide square-headed window over the door: its width, sill, head (over the hall's floor)


def hall():
    x0, x1, y0, y1 = HALL
    t = 1.6
    zf = HF
    fl = HF + LIFT
    rr = random.Random(41)

    # the front of a house: a low broad gable, its top torn off in one long slope down to the east
    def prof_s(s):
        x = x0 + s * (x1 - x0)
        if x < -11:
            return 15.2 + 1.2 * math.sin(x * 0.9)
        if x < -3.4:
            return 16.0 + (x + 11) * 1.25
        if x < 7.8:
            return 24.6 - (x + 3.4) * 0.4
        if x < 11.2:
            return 21.0 - (x - 7.8) * 2.6
        return max(2.2, 7.5 - (x - 11.2) * 0.75) + 0.7 * math.sin(x * 1.7)
    ww, sill, spring = WINDOW
    c = -x0
    opens = [(c - 3.2, c + 3.2, 0.0, 9.0, 1.2), (c - ww / 2, c + ww / 2, sill, spring),
             (c - 17.9, c - 14.7, 4.6, 11.0)]
    segs = wall('hall_s', (x0, y0 + t / 2), (x1, y0 + t / 2), t, prof_s, 102, opens, foot=zf, course=2.2, blen=3.7, lintel=True)
    yc = y0 + t / 2
    arch((0, yc, zf + 9.0), 0, 6.4, t + 0.9, 77, n=9, thick=1.25)
    # over the courses the gable's own raking edge, coped on the west; on the east it is torn off in a long slope
    prism('k_mid', [(-10.8, 17.4), (-3.45, 26.6), (-2.6, 26.5), (-1.7, 25.2), (0.2, 24.9), (1.1, 23.9), (3.6, 23.5), (4.6, 22.5), (6.6, 22.0),
                    (7.6, 20.4), (7.6, 18.5), (5.3, 18.5), (5.3, spring + 0.6), (-5.3, spring + 0.6), (-5.3, 16.5), (-10.8, 16.5)],
          t * 0.9, mtx((0, yc, zf)))
    for k in range(4):
        a, b_ = k / 4, (k + 1.015) / 4
        p, q = Vector((-11.2, yc, zf + 17.15)), Vector((-3.65, yc, zf + 26.6))
        beam('k_light' if k != 2 else 'k_mid', p.lerp(q, a), p.lerp(q, min(1.0, b_)), 0.66 if k % 2 else 0.58, t + (0.76 if k % 2 else 0.64), math.pi / 2)
    # the spandrels between the door's arch and the ledge
    boxr('k_mid', -6.6, 6.6, y0 + 0.12, y0 + t - 0.12, zf + 12.9, zf + sill - 0.3)
    for sx in (-1, 1):
        boxr('k_dark', *sorted((sx * 2.95, sx * 6.8)), y0 + 0.12, y0 + t - 0.12, zf + 11.0, zf + 12.95)
    # the windows' flat heads, jambs and a drip ledge: a house's windows, no arch over the door's arch
    box('k_light', (-2.75, yc, zf + spring + 0.55), (6.0, t + 0.5, 1.15), (0, 0.012, 0))
    box('k_light', (3.0, yc, zf + spring + 0.5), (5.6, t + 0.45, 1.15), (0, -0.02, 0))
    boxr('k_dark', -6.1, 6.0, y0 - 0.6, y0 + 0.3, zf + spring + 1.12, zf + spring + 1.45)
    for sx in (-1, 1):
        boxr('k_light', sx * (ww / 2 + 0.3) - 0.45, sx * (ww / 2 + 0.3) + 0.45, y0 - 0.22, y0 + t + 0.2, zf + sill, zf + spring)
        boxr('k_light', -16.3 + sx * 1.85 - 0.3, -16.3 + sx * 1.85 + 0.3, y0 - 0.15, y0 + t + 0.1, zf + 4.6, zf + 11.0)
    box('k_light', (-16.3, yc, zf + 11.45), (5.0, t + 0.4, 0.95))
    for x in (-17.0, -15.6):
        box('k_light', (x, yc, zf + 7.8), (0.3, 0.4, 6.4))
    # the door's jambs with their feet and caps, the ledge under the window, the sills
    for sx in (-1, 1):
        box('k_light', (sx * 3.95, yc, zf + 4.4), (1.5, t + 0.7, 9.2))
        box('k_dark', (sx * 3.95, yc, zf + 0.35), (1.9, t + 1.1, 1.5))
        box('k_light', (sx * 3.95, yc, zf + 9.0), (1.8, t + 1.0, 0.5))
    boxr('k_light', -6.3, 6.3, y0 - 0.55, y0 + 0.3, zf + sill - 0.75, zf + sill)
    box('k_light', (-16.3, y0 + 0.1, zf + 4.45), (4.0, 0.9, 0.35))
    # two mullions part it in three lights, one of them snapped off; a few warm grey shards left in the corners
    box('k_light', (-1.65, yc, zf + (sill + spring) / 2), (0.5, 0.6, spring - sill))
    hull('k_light', [(1.65 + sx * 0.25, yc + sy * 0.3, zf + z) for sx in (-1, 1) for sy in (-1, 1) for z in (sill - 0.05, sill + 1.5 + sx * 0.35)])
    hull('k_light', [(1.65 + sx * 0.25, yc + sy * 0.3, zf + z) for sx in (-1, 1) for sy in (-1, 1) for z in (spring + 0.05, spring - 0.8 + sx * 0.2)])
    for pts in ([(-4.85, -0.02), (-3.1, -0.02), (-3.9, 1.0), (-4.85, 2.7)], [(3.15, -0.02), (4.85, -0.02), (4.85, 1.9), (4.1, 0.7)],
                [(-1.95, 6.12), (-1.95, 4.6), (-2.5, 5.5), (-3.6, 6.12)]):
        prism('szyba2', pts, 0.12, mtx((0, yc, zf + sill)))

    # its board shutters: the west one swung open, the east one hangs from its upper hinge, its foot caught on the ledge
    def shutter(M, boards):
        for i, (h0, h1) in enumerate(boards):
            boxM('belki2' if i % 2 else 'belki', M, (0.32 + i * 0.63, 0, -(h0 + h1) / 2), (0.6, 0.16, h1 - h0))
        for h in (0.75, 4.75):
            boxM('belki', M, (1.27, -0.13, -h), (2.4, 0.14, 0.42))
            boxM('zelazo', M, (0.35, -0.22, -h), (1.1, 0.06, 0.16))
    shutter(mtx((-5.75, y0 - 0.3, zf + spring - 0.15), (0, 0, math.radians(-104))), ((0, 5.7), (0, 5.7), (0.1, 5.6), (0, 4.95)))
    shutter(mtx((5.6, y0 - 0.42, zf + spring - 0.25), (0, math.radians(13), 0)), ((0, 5.55), (0, 5.5), (0.55, 5.1), (0, 5.5)))
    # the House's sign over the door: a pale round stone with the brass spiral
    cyl('k_light', (0, y0 - 0.35, zf + 12.75), 1.25, 0.45, 12, 1.15, (math.pi / 2, 0, 0))
    spiral('mosiadz', mtx((0, y0 - 0.82, zf + 12.75)), 0.12, 0.95, 2.3, 0.2, 20, 0.02)
    ivy_on([s for s in segs if s[0].x < -9], 3, 13, side=-1)
    ivy_on([s for s in segs if s[0].x > 10], 2, 15, side=-1, minh=2)

    # the back wall: its middle gable answers the front one; tall windows; it sinks towards the east
    def prof_n(s):
        x = x0 + s * (x1 - x0)
        if x < -10:
            return 15.6 - 0.7 * math.sin(x * 0.7)
        if x < 0.8:
            return 17.0 + (x + 10) * 0.9
        if x < 8:
            return max(15.0, 26.5 - (x - 0.8) * 1.6)
        return max(1.6, 15.0 - (x - 8) * 1.05)
    wins = [-16.0, -6.0, 6.0]
    opens = [(cx - x0 - 1.8, cx - x0 + 1.8, 5.0, 11.0, 0.7) for cx in wins]
    segs = wall('hall_n', (x0, y1 - t / 2), (x1, y1 - t / 2), t, prof_n, 101, opens, foot=zf, course=2.3, blen=4.2)
    for k, cx in enumerate(wins):
        arch((cx, y1 - t / 2, zf + 11.0), 0, 3.6, t + 0.2, 90 + k, n=5, thick=0.75)
        box('k_light', (cx, y1 - t / 2, zf + 4.85), (4.4, t + 0.6, 0.35))
    ivy_on(segs, 2, 11, side=-1)

    # the west gable with the great fireplace and its chimney
    def prof_w(s):
        y = y0 + s * (y1 - y0)
        g = 15.5 + 7.5 * max(0.0, 1 - abs(y - 27) / 12.0)
        return 12.0 + (y - y0) * 0.75 if y < 20 else g
    segs = wall('hall_w', (x0 + t / 2, y0), (x0 + t / 2, y1), t, prof_w, 103, foot=zf, course=2.3, blen=4.0)
    ivy_on(segs, 1, 14, side=1)
    # the east wall: stumps and a breach, the tree in it
    wall('hall_e', (x1 - t / 2, y0), (x1 - t / 2, y1), t, lambda s: 0.0 if 0.35 < s < 0.62 else 1.6 + 3.0 * abs(math.sin(s * 9)), 104,
         foot=zf, blen=3.0)
    for cx, cy, h in ((x0 - 0.5, y0 - 0.2, 12), (x0 - 0.5, y1 + 0.2, 13.0), (-11.5, y1 + 0.8, 13)):
        for k in range(2):
            hh, ww_ = h * (0.62 if k else 1), 2.5 if k else 1.8
            hull('k_dark' if k else 'k_mid', [(cx + sx * ww_ / 2 * q, cy + sy * ww_ / 2 * q, z) for sx in (-1, 1) for sy in (-1, 1)
                                              for q, z in ((1, zf - 0.6), (1, zf + hh), (0.55, zf + hh + 0.9))])
    fireplace(x0 + t, 27.0, zf, fl)
    roof(zf)
    # the fallen side of the roof: the purlin from the front's broken shoulder down on the floor, rafters, slates
    beam('belki', (7.0, y0 + 2.0, zf + 13.6), (14.0, 32.5, fl + 0.5), 1.1, 1.0, roll=0.2)
    beam('belki', (4.0, y1 - 1.7, zf + 12.6), (9.5, 26.0, fl + 0.4), 0.9, 0.9, roll=0.1)
    for a, b_ in (((9.5, 18.5), (15.5, 22.5)), ((16.0, 34.0), (10.5, 36.0)), ((14.5, 18.0), (18.5, 21.0))):
        beam('belki2', (a[0], a[1], fl + 0.25), (b_[0], b_[1], fl + 0.3), 0.5, 0.55)
    slates((12.5, 24.5), 2.6, 8, 500, fl)
    rubble((16.5, 17.0), 2.8, 6, 701, z=fl)
    rubble((18.0, 36.2), 2.6, 5, 703, z=fl)
    rubble((22.6, 28.0), 2.6, 4, 702)
    rubble((13.5, 11.0), 2.4, 6, 700)
    household(fl)


def slates(c, r, n, seed, z):
    rr = random.Random(seed)
    for j in range(n):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 1) * r
        box('dachowka', (c[0] + d * math.cos(a), c[1] + d * math.sin(a), z + 0.1 + 0.12 * (1 - d / r) * 2),
            (1.7, 1.1, 0.16), (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), a))


def fireplace(fx, fy, zf, fl):
    """The hall's cold hearth: jambs, a mantel, a hood up to the broken chimney, ghost fire on charred logs."""
    for sy in (-1, 1):
        boxr('k_dark', fx - 0.1, fx + 1.6, fy + sy * 3.2 - 0.7, fy + sy * 3.2 + 0.7, zf - 0.3, zf + 4.8)
        boxr('k_light', fx - 0.1, fx + 1.8, fy + sy * 3.2 - 0.85, fy + sy * 3.2 + 0.85, zf + 4.2, zf + 4.8)
    boxr('k_light', fx - 0.1, fx + 2.2, fy - 4.4, fy + 4.4, zf + 4.8, zf + 5.6)
    hull('k_mid', [(fx - 0.1, fy + sy * w, z) for w, z in ((4.0, zf + 5.6), (1.9, zf + 11)) for sy in (-1, 1)]
         + [(fx + d, fy + sy * w, z) for w, z, d in ((4.0, zf + 5.6, 1.8), (1.9, zf + 11, 1.0)) for sy in (-1, 1)])
    chimney(fx - 0.35, fy, zf + 11.0, zf + 39.0)
    boxr('mrok', fx - 0.05, fx + 0.12, fy - 2.6, fy + 2.6, zf, zf + 4.8)
    boxr('k_dark', fx - 0.1, fx + 2.8, fy - 4.2, fy + 4.2, zf - 0.3, fl + 0.12)
    cyl('k_light', (fx + 1.75, fy, zf + 7.1), 1.15, 0.3, 12, 1.05, (0, math.pi / 2, 0))        # the House's sign on the hood
    spiral('mosiadz', mtx((fx + 2.06, fy, zf + 7.1), (0, 0, math.pi / 2)), 0.1, 0.9, 2.3, 0.18, 24, 0.02)
    for k in range(3):
        beam('wegiel', (fx + 0.5, fy - 1.6 + k * 1.1, fl + 0.3), (fx + 1.5, fy - 1.0 + k * 0.95, fl + 0.5), 0.42)
    for k, (dy, hh) in enumerate(((-1.0, 1.7), (0.1, 2.6), (1.1, 1.5))):
        hull('duch' if k % 2 else 'duch2', [(fx + 0.95 + 0.42 * math.cos(a), fy + dy + 0.5 * math.sin(a), fl + 0.4 + (0.35 if i % 2 else 0))
                                            for i, a in enumerate(j * math.pi / 3 for j in range(6))] + [(fx + 0.9, fy + dy + 0.15, fl + 0.4 + hh)])
    LIGHTS.append(((fx + 2.6, fy, fl + 2.2), 380, GREEN, 26))
    # on the mantel: two candles, a brass clock with no hands left but one
    candle('wosk', (fx + 1.2, fy - 3.2, zf + 5.6), 0.6, 0.13)
    candle('wosk', (fx + 1.2, fy + 3.2, zf + 5.6), 0.4, 0.13)


CORES = []      # plain stone inside a shell of blocks: no daylight through its joints (laid after `drop_buried`)


def chimney(x, y, z0, z1):
    """The hearth's tall stack through the west wall: coursed stone, two ledges, a cap, two clay pots, one of them broken."""
    rr = random.Random(105)
    z, k = z0, 0
    while z < z1 - 0.8:
        h = min(z1 - z, 2.3 * rr.uniform(0.9, 1.1))
        if z1 - z - h < 0.8:
            h = z1 - z
        f = 1.0 if z - z0 < 15 else 0.86         # it draws in over the ledge
        hx, hy = 1.95 * f, 2.35 * f
        cx, cy = rr.uniform(-0.5, 0.5), (0.5 if k % 2 else -0.5) + rr.uniform(-0.3, 0.3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                xs = (cx if k % 2 else -cx, sx * hx * rr.uniform(0.97, 1.03))
                ys = (cy, sy * hy * rr.uniform(0.97, 1.03))
                b = bm(stone_at(rr, 9.0))       # two faces out and the top: the rest is inside the stack
                p = [[b.verts.new((x + a, y + c, w)) for a, c in ((xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1]))] for w in (z, z + h)]
                o = b.verts.new((x + xs[0], y + ys[0], z + h))
                for f_ in ((p[0][0], p[0][1], p[1][1], p[1][0]), (p[0][1], p[0][2], p[1][2], p[1][1]), (p[1][0], p[1][1], p[1][2], o)):
                    b.faces.new(f_ if sx * sy > 0 else f_[::-1])
        z += h
        k += 1
    CORES.append((x - 1.84, x + 1.84, y - 2.22, y + 2.22, z0, z0 + 15.2))
    CORES.append((x - 1.58, x + 1.58, y - 1.91, y + 1.91, z0 + 15.0, z1))
    for zz, f, d in ((z0, 0.95, 0.5), (z0 + 15.0, 1.0, 0.55), (z1 - 2.3, 0.86, 0.4), (z1, 0.86, 0.6)):
        boxr('k_light', x - 1.95 * f - 0.35, x + 1.95 * f + 0.35, y - 2.35 * f - 0.35, y + 2.35 * f + 0.35, zz - 0.05, zz + d)
    cyl('glina', (x - 0.65, y - 1.0, z1 + 0.5), 0.8, 2.6, 8, 0.62)
    cyl('glina', (x - 0.65, y - 1.0, z1 + 2.9), 0.82, 0.4, 8, 0.82)
    cyl('glina', (x + 0.7, y + 1.0, z1 + 0.5), 0.8, 1.2, 7, 0.72)


def roof(zf):
    """What is left over the hall: the ridge from gable to gable with the chandelier on it, two purlins, the slates of
    the west slope next to the front and to the back wall; bare rafters between."""
    ya, yb = HALL[2] + 0.6, HALL[3] - 0.5

    def z_at(x, y):         # the west slope's plane over the purlins (the back gable is lower)
        return zf + 28.2 + 0.95 * x - (y - ya) / (yb - ya) * 2.4
    yr = ya + 6.4           # the ridge has fallen from the front as far as the third rafter
    beam('belki', (0, yr, z_at(0, yr) - 0.4), (0, yb, z_at(0, yb) - 0.4), 1.0, 0.8)
    for x in (-4.2, -8.4):
        beam('belki', (x, ya, z_at(x, ya) - 0.4), (x, yb, z_at(x, yb) - 0.4), 0.8, 0.7)
    for k in range(9):
        y = ya + 1.6 + k * 2.75
        lo = -9.8 if k in (0, 1, 2, 7, 8) else (-5.2 if k in (3, 5) else -8.9)
        hi = {0: -3.7, 1: -2.4}.get(k, 0.25)
        beam('belki2', (hi, y, z_at(hi, y) + 0.1), (lo, y, z_at(lo, y) + 0.1), 0.42, 0.45)
    rr = random.Random(511)
    for j in range(9):
        y = ya + 0.35 + j * 2.75
        for i in range(6):
            x = -0.2 - i * 1.65
            whole = j < 3 - (i > 3) or (j > 7 and i < 5) or (j == 3 and i < 2)
            whole = whole and i >= {0: 2, 1: 1}.get(j, 0)
            if not whole or rr.random() < 0.12:
                continue
            p = [(x, y), (x - 1.85, y), (x - 1.85, y + 2.65), (x, y + 2.65)]
            hull('dachowka' if rr.random() < 0.7 else 'dachowka2',
                 [(a, b_, z_at(a, b_) + 0.32 + dz + (0.16 if a < x else 0)) for a, b_ in p for dz in (0, 0.18)])
    # the chandelier: an iron ring on three chains, ten cold candles
    cx, cy = 0.0, 25.5
    top = z_at(0, cy) - 0.9
    cz = zf + 17.6
    pole('zelazo', (cx, cy, cz + 2.6), (cx, cy, top + 0.3), 0.09, 4)
    for ring, r in ((0, 2.7), (1.35, 1.5)):
        n = 10 if ring == 0 else 6
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            beam('zelazo', (cx + r * math.cos(a0), cy + r * math.sin(a0), cz + ring), (cx + r * math.cos(a1), cy + r * math.sin(a1), cz + ring), 0.24, 0.18)
            if (k % 2 == 0 if ring == 0 else k % 2):
                candle('wosk', (cx + r * math.cos(a0), cy + r * math.sin(a0), cz + ring + 0.1), 0.75, 0.17, False)
                x, y = cx + r * math.cos(a0), cy + r * math.sin(a0)
                cyl('duch', (x, y, cz + ring + 0.9), 0.2, 0.85, 4, 0.0)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        beam('zelazo', (cx + 2.7 * math.cos(a), cy + 2.7 * math.sin(a), cz), (cx, cy, cz + 2.7), 0.1)
    LIGHTS.append(((cx, cy, cz + 0.6), 520, GREEN, 34))


def household(fl):
    """The last supper of the House: the long table still laid, the master's chair with his cloak on it, dust sheets over
    the chairs by the hearth, a cradle, a clock that stopped, the portraits."""
    rr = random.Random(43)
    # the long table on trestles along the back wall, a faded runner, plates and goblets, one candelabrum
    ty, tz = 33.6, fl + 2.15
    for k in range(3):
        boxr('belki2' if k % 2 else 'belki', -14.0, 2.0, ty - 1.35 + k * 0.92, ty - 0.48 + k * 0.92, tz - 0.22, tz)
    for x in (-12.6, 0.6):
        boxr('belki', x - 0.2, x + 0.2, ty - 1.1, ty + 1.2, tz - 0.55, tz - 0.22)
        for y in (ty - 0.8, ty + 0.9):
            beam('belki', (x, y, fl - 0.05), (x, y + (0.25 if y < ty else -0.25), tz - 0.4), 0.3)
    boxr('sztandar', -14.12, 2.12, ty - 0.45, ty + 0.55, tz + 0.01, tz + 0.05)
    boxr('sztandar', 2.02, 2.12, ty - 0.45, ty + 0.55, tz - 1.0, tz + 0.05)
    for k in range(5):
        x = -12.2 + k * 2.9
        for y in (ty - 0.95, ty + 1.0):
            if rr.random() < 0.85:
                cyl('cyna', (x, y, tz + 0.02), 0.34, 0.07, 7, 0.42)
                cyl('mosiadz', (x + 0.62, y, tz + 0.02), 0.1, 0.5, 5, 0.19)
    for x in (-9.0, -2.2):
        M = mtx((x, ty + 0.05, tz + 0.05))
        cyl('mosiadz', (x, ty + 0.05, tz + 0.05), 0.32, 0.12, 6, 0.2)
        candle('wosk', (x, ty + 0.05, tz + 0.15), 0.9, 0.13)
        candle('wosk', (x + 0.42, ty + 0.05, tz + 0.05), 0.35, 0.12)
    for k, (x, y, yaw, lay) in enumerate(((-12.2, 30.9, math.pi, False), (-6.4, 30.7, math.pi + 0.12, False), (-0.6, 29.4, 2.4, True),
                                          (-9.3, 36.5, 0.0, False), (-3.5, 36.4, 0.1, False))):
        chair(x, y, fl, yaw, 1.0, lay)
    # the master's chair at the table's head, a cloak lying over it as if someone sat there
    x, y = -16.2, ty
    chair(x, y, fl, math.pi / 2, 1.35, back=3.6)
    hull('sztandar2', [(x - 0.55, y + sy * w, fl + z) for sy in (-1, 1) for w, z in ((0.95, 4.2), (1.05, 2.0))]
         + [(x + 0.2, y + sy * w, fl + z) for sy in (-1, 1) for w, z in ((0.8, 3.7), (0.95, 2.0))]
         + [(x + 1.05, y + sy * w, fl + z) for sy in (-1, 1) for w, z in ((0.9, 1.9), (1.0, 0.5))])
    cyl('mosiadz', (x - 0.1, y, fl + 4.45), 0.55, 0.42, 8, 0.66)                       # his circlet, on nobody's head
    beam('sztandar2', (x - 0.4, y, fl + 3.9), (x - 0.15, y, fl + 4.5), 0.5, 0.6)
    # by the hearth: two chairs and a harp-shaped thing under dust sheets, an empty cradle
    sheet(-15.6, 23.6, fl, 2.1, 2.1, 2.1, 3.7, 1.7, 1)
    sheet(-14.2, 28.6, fl, 1.2, 2.0, 2.0, 3.4, 1.6, 2)
    sheet(-19.0, 18.4, fl, -2.4, 2.6, 2.2, 5.0, 2.4, 3)
    M = mtx((-11.4, 24.4, fl), (0, 0, 0.5))
    hull('belki2', [(sx * w, sy * d, z) for w, d, z in ((0.85, 0.5, 0.4), (1.1, 0.75, 1.25)) for sx in (-1, 1) for sy in (-1, 1)], M)
    hull('belki', [(0.75, sy * 0.72, 1.2) for sy in (-1, 1)] + [(1.15, sy * 0.78, 1.2) for sy in (-1, 1)] +
         [(0.6, sy * 0.6, 2.1) for sy in (-1, 1)] + [(1.2, sy * 0.7, 2.0) for sy in (-1, 1)], M)
    boxM('plachta', M, (-0.15, 0, 1.24), (1.4, 1.2, 0.16))
    for sx in (-0.7, 0.7):
        tube('belki', [M @ Vector((sx, -0.95, 0.42)), M @ Vector((sx, 0, 0.12)), M @ Vector((sx, 0.95, 0.42))], [0.12] * 3, 4)
    # the clock by the back wall, stopped
    x, y = 1.0, HALL[3] - 2.3
    box('belki', (x, y, fl + 0.45), (2.0, 1.2, 1.0))
    box('belki2', (x, y, fl + 3.0), (1.4, 0.9, 4.4))
    box('belki', (x, y, fl + 6.0), (1.9, 1.15, 1.9))
    hull('belki', [(x + sx * 1.05, y + sy * 0.65, fl + 6.95) for sx in (-1, 1) for sy in (-1, 1)] + [(x, y + sy * 0.4, fl + 7.9) for sy in (-1, 1)])
    cyl('wosk', (x, y - 0.56, fl + 6.0), 0.72, 0.1, 12, 0.72, (math.pi / 2, 0, 0))
    beam('mrok', (x, y - 0.7, fl + 6.0), (x + 0.18, y - 0.7, fl + 6.5), 0.08)
    boxr('mrok', x - 0.45, x + 0.45, y - 0.5, y - 0.4, fl + 1.5, fl + 4.6)
    cyl('mosiadz', (x + 0.1, y - 0.52, fl + 2.2), 0.3, 0.08, 8, 0.3, (math.pi / 2, 0, 0))
    # the portraits between the windows: the master without a face, the page with the arms cut out
    yb = HALL[3] - 1.6 - 0.14
    picture((-11.0, yb, fl + 9.2), 0, 3.6, 5.0)
    picture((-1.2, yb, fl + 9.6), 0, 3.4, 4.6, empty=True, tilt=0.1)
    # a long banner of the House either side of the front window, inside, and one outside
    for x, y, L, m in ((-8.2, HALL[2] - 0.22, 8.5, 'sztandar'), (8.2, HALL[2] - 0.22, 5.5, 'sztandar2')):
        banner(x, y, HF + (19.4 if x < 0 else 15.4), L, m)


def banner(x, y, z, L, m, w=2.6, yaw=0.0):
    """A torn banner under an iron rod held by two brackets, the spiral on it."""
    M = mtx((x, y, z), (0, 0, yaw))
    beam('zelazo', M @ Vector((-w / 2 - 0.3, -0.16, 0.05)), M @ Vector((w / 2 + 0.3, -0.16, 0.05)), 0.16)
    for sx in (-1, 1):
        boxM('zelazo', M, (sx * (w / 2 + 0.2), 0, 0.05), (0.14, 0.5, 0.2))
    prism(m, [(-w / 2, 0), (w / 2, 0), (w / 2, -L * 0.8), (w * 0.24, -L * 0.7), (0, -L), (-w * 0.28, -L * 0.76), (-w / 2, -L * 0.92)],
          0.08, M @ Matrix.Translation((0, -0.16, 0)))
    spiral('mosiadz', M @ Matrix.Translation((0, -0.22, -L * 0.34)), 0.1, 0.82, 2.2, 0.17, 20, 0.02)


def hall_tree():
    x, y = HALL[1] - 0.8, 25.5
    z = HF + 0.4
    tree(x, y, 9100, h=21, lean=(0.05, 0.0), canopy=False, z=z, r=1.3)
    roots((x, y, z + 1.0), [
        [(-1.5, 0.4, -0.6), (-3.4, 0.8, -1.1), (-5.5, 1.5, -1.6)],
        [(-1.2, -1.2, -0.5), (-2.5, -3.5, -1.1), (-4.0, -6.0, -1.6)],
        [(1.6, 0.5, -0.9), (3.2, 1.2, -1.3), (5.6, 2.4, -1.9)],
        [(1.4, -1.6, -0.8), (3.0, -4.0, -1.4), (4.0, -7.0, -1.9)],
        [(0.3, 2.0, -0.5), (0.8, 4.5, -1.0), (1.6, 7.0, -1.8)],
    ], 9101, 0.7)


# ---------------------------------------------------------------- the round tower: the fire without smoke
def tower():
    cx, cy, R = TOWER
    t = 1.5
    n = 16
    rr = random.Random(55)
    foot = TF

    def h_at(a):
        """Its height: whole to the north-west, torn open to the south-east from the floor up."""
        d = math.cos(a - math.radians(135))
        s = math.degrees(a) % 360
        if 246 < s < 304:
            return 2.6 + 0.9 * math.sin(a * 5)
        if 225 < s < 326:
            return 11.0 + 3.0 * d
        return 21.0 + 12.0 * d + 4.0 * max(0, d)
    wins = {(6, 3), (6, 4), (3, 7), (3, 8), (8, 8), (8, 9), (15, 7)}       # (sector, course): slits, two courses tall
    z0 = -0.7
    k = 0
    tops = [0.0] * n
    under_ = None
    while z0 < 38:
        z1 = z0 + 2.3 * rr.uniform(0.92, 1.08)
        laid = set()
        for i in range(n):
            sh = 0.5 if k % 2 else 0.0
            a0, a1 = 2 * math.pi * (i + sh) / n, 2 * math.pi * (i + 1 + sh) / n
            am = (a0 + a1) / 2
            h = h_at(am)
            if z1 > h + 0.8 + rr.uniform(-0.5, 0.5):
                continue
            half = {(2 * i + k % 2) % (2 * n), (2 * i + 1 + k % 2) % (2 * n)}      # the half sectors it covers
            da = math.atan2(math.sin(am), math.cos(am))
            if under_ is not None and abs(da) > 0.6 and not half & under_:
                continue
            laid |= half
            if abs(da) < 0.45 and z0 < 5.0 and foot + z1 > foot:      # the door, east
                if abs(da) < 0.2 or (k % 2 and abs(da) < 0.45):
                    if z1 < 7.2:
                        lo, hi = max(a0, 0.24) if da > 0.1 else a0, min(a1, 2 * math.pi - 0.24) if da < -0.1 else a1
                        if abs(da) < 0.1 or hi - lo < 0.05:
                            continue
                        a0, a1 = (max(a0, 0.24), a1) if da > 0 else (a0, min(a1, 2 * math.pi - 0.24))
            cut = 0.0
            if (i, k) in wins:
                cut = 0.055
            r1 = R * rr.uniform(0.99, 1.02) + (0.35 if k == 0 else 0)
            last = z1 + 1.6 > h + 0.8
            for q0, q1 in (((a0, am - cut), (am + cut, a1)) if cut else ((a0, a1),)):
                p = []
                torn = k > 0 and 220 < math.degrees(am) % 360 < 330     # bedded into the chipped course below
                for lay, z in ((0, z0 - 0.36 if torn else z0), (1, z1)):
                    for a, r in ((q1, R - t + 0.03 * torn), (q0, R - t + 0.03 * torn), (q0, r1), (q1, r1)):
                        chip = rr.uniform(0, 0.35) if last and lay else 0
                        r = (min(r, R * 0.985) if r > R - 0.4 else r / math.cos(math.pi / n) + 0.02) if k and not lay else r      # no open underside juts over the course below
                        p.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), foot + z - chip)))
                block(stone_at(rr, z0), p, under=(z0 > 4 and abs(da) < 0.5) or any((j % n, k - 1) in wins for j in (i, i + 2 * (k % 2) - 1)) or (under_ is not None and not half <= under_))
            tops[i] = max(tops[i], z1)
            if k % 2:
                tops[(i + 1) % n] = max(tops[(i + 1) % n], z1 - 2.0)
        if k in (5, 10):        # string courses
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                if h_at((a0 + a1) / 2) > z1 + 1.5:
                    block('k_light', [Vector((cx + r * math.cos(a), cy + r * math.sin(a), foot + z)) for z in (z1 - 0.3, z1 + 0.25)
                                      for a, r in ((a1, R - 0.3), (a0, R - 0.3), (a0, R + 0.4), (a1, R + 0.4))], True)
        under_ = laid
        z0 = z1
        k += 1
    # the door's jambs and lintel stone
    for sy in (-1, 1):
        boxr('k_light', cx + R - t - 0.15, cx + R + 0.3, cy + sy * 1.75 - 0.4, cy + sy * 1.75 + 0.4, foot - 0.4, foot + 6.0)
    boxr('k_light', cx + R - t - 0.25, cx + R + 0.45, cy - 2.5, cy + 2.5, foot + 6.0, foot + 7.1)
    # the ribs of its spire over the whole side, slates between some of them
    # broken off well under its tip, every rib at another height
    apex = Vector((cx - 0.8, cy + 0.8, foot + 51.0))
    ends = {58: 0.16, 84: 0.4, 110: 0.28, 136: 0.38, 162: 0.44, 188: 0.2, 214: 0.24}
    ribs = []
    for deg in (58, 84, 110, 136, 162, 188, 214):
        a = math.radians(deg)
        p = Vector((cx + (R - 0.5) * math.cos(a), cy + (R - 0.5) * math.sin(a), foot + h_at(a) - 1.4))
        q = p.lerp(apex, ends[deg])
        beam('belki', p, q, 0.5, 0.5)
        ribs.append((p, q))
    for (p0, q0), (p1, q1), f0, f1 in ((ribs[1], ribs[2], 0.0, 1.0), (ribs[2], ribs[3], 0.0, 0.94), (ribs[3], ribs[4], 0.0, 1.0),
                                       (ribs[4], ribs[5], 0.12, 0.8)):
        for j in range(4):
            a, b_ = f0 + (f1 - f0) * j / 4, f0 + (f1 - f0) * (j + 1) / 4
            if rr.random() < 0.08:
                continue
            c = Vector((cx, cy, 0))
            pts = []
            for f, w in ((a - 0.012, 0.42), (b_, 0.22)):
                for p, q in ((p0, q0), (p1, q1)):
                    v = p.lerp(q, f)
                    o = (Vector((v.x, v.y, 0)) - c)
                    o = o.normalized() if o.length > 0.1 else Vector((0, 0, 0))
                    pts += [v + o * w, v + o * (w - 0.16)]
            hull('dachowka' if j % 3 else 'dachowka2', pts)
    # a whole slab of the slate roof has torn loose and hangs from the last rib over the wall's edge, askew
    e = ribs[-1][1] + Vector((-0.9, -0.5, -2.0))
    H = Matrix.Translation(e) @ Euler((0, 0, math.radians(20)), 'XYZ').to_matrix().to_4x4() @ Euler((0.14, 0.4, 0), 'XYZ').to_matrix().to_4x4()
    for i in range(3):
        for j in range(3):
            if (i, j) != (2, 0):
                boxM('dachowka' if (i + j) % 3 else 'dachowka2', H, (-1.5 + i * 1.5, -0.1 * j, 1.6 - j * 1.7), (1.46, 0.2, 1.85))
    for i in (-1.2, 1.1):
        boxM('belki', H, (i, 0.22, 0.6), (0.36, 0.3, 6.2))
    # inside: the stair's broken stump round the wall, the upper floor's half with the watch fire on it
    for k in range(13):
        a = math.radians(38 + k * 13.5)
        z = foot + 8.0 + k * 1.15
        pts = []
        for da in (-0.13, 0.13):
            for r in (R - t + 0.25, R - t - 2.2):
                for zz in (z, z - 0.55):
                    pts.append((cx + r * math.cos(a + da), cy + r * math.sin(a + da), zz))
        hull('k_light' if k % 3 == 0 else 'k_mid', pts)
    fz = foot + 23.6
    for k in range(6):          # joists let into the wall, boards over them
        x = cx - 3.7 + k * 1.3
        half = math.sqrt(max(0, (R - t + 0.4) ** 2 - (x - cx) ** 2))
        beam('belki', (x, cy + half, fz - 0.35), (x, cy + (-0.6 if k % 2 else -1.5) + abs(x - cx) * 0.2, fz - 0.35), 0.45, 0.4)
    for k in range(5):
        y = cy + 0.35 + k * 0.92
        half = math.sqrt(max(0, (R - t + 0.2) ** 2 - (y - cy) ** 2))
        boxr('belki2' if k % 2 else 'belki', cx - half, cx + min(half, 3.4 - 0.4 * (k % 2)), y, y + 0.86, fz - 0.14, fz + 0.08)
    bx, by = cx - 0.2, cy + 1.9
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        beam('zelazo', (bx + 1.0 * math.cos(a), by + 1.0 * math.sin(a), fz + 0.05), (bx + 0.6 * math.cos(a), by + 0.6 * math.sin(a), fz + 1.9), 0.16)
    cyl('zelazo', (bx, by, fz + 1.4), 0.6, 0.9, 8, 1.35)
    for k, (dx, dy, hh, r) in enumerate(((0, 0, 4.2, 0.85), (0.55, -0.4, 2.6, 0.5), (-0.6, -0.2, 2.9, 0.5))):
        hull('duch' if k else 'duch2', [(bx + dx + r * math.cos(a), by + dy + r * math.sin(a), fz + 2.2 + (0.7 if i % 2 else 0.1))
                                        for i, a in enumerate(j * math.pi / 3 for j in range(6))] + [(bx + dx * 1.3 + 0.1, by + dy, fz + 2.2 + hh)])
    LIGHTS.append(((bx, by - 0.6, fz + 4.4), 420, BLUE, 34))
    # the steward's corner at the foot: his desk, the book of the household, shelves with the ledgers
    z = TF + 0.05
    a = math.radians(140)
    M = mtx((cx + 2.9 * math.cos(a), cy + 2.9 * math.sin(a), z), (0, 0, a - math.pi / 2))
    for sx in (-1.45, 1.45):
        boxM('belki', M, (sx, 0.6, 2.9), (0.2, 1.0, 5.8))
    for k in range(5):
        boxM('belki2', M, (0, 0.6, 0.35 + k * 1.3), (2.8, 0.95, 0.16))
        x = -1.25
        while x < 1.1 and k < 4:
            w = rr.uniform(0.22, 0.6)
            if rr.random() < 0.8:
                boxM(rr.choice(('sztandar', 'sztandar2', 'belki2', 'obraz')), M, (x + w / 2, 0.5, 0.43 + k * 1.3 + 0.42), (w - 0.04, 0.6, rr.uniform(0.7, 0.95)))
            x += w
    M = mtx((cx + 0.3, cy + 0.6, z), (0, 0, 0.5))
    boxM('belki2', M, (0, 0, 2.0), (2.8, 1.5, 0.2))
    for sx in (-1.15, 1.15):
        boxM('belki', M, (sx, 0, 0.95), (0.25, 1.3, 1.9))
    hull('papier', [(sx * 0.62, sy * 0.42, 2.12) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 0.6, sy * 0.4, 2.26) for sx in (-1, 1) for sy in (-1, 1)], M)
    candle('wosk', tuple(M @ Vector((1.0, 0.3, 2.1))), 0.5, 0.12)
    rubble((cx + 1.6, cy - R - 1.6), 2.6, 7, 610)
    rubble((cx + 5.2, cy - R - 0.4), 2.0, 4, 611)
    ring = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        ring.append((Vector((cx + (R - t / 2) * math.cos(a0), cy + (R - t / 2) * math.sin(a0))),
                     Vector((cx + (R - t / 2) * math.cos(a1), cy + (R - t / 2) * math.sin(a1))), foot + tops[i],
                     Vector((math.cos(am), math.sin(am), 0)), t, am + math.pi / 2))
    TOWER_RING.extend(ring)
    ivy_on([s for s in ring if s[2] > foot + 14], 3, 56, side=1, minh=8)


TOWER_RING = []


# ---------------------------------------------------------------- the gate, the outer wall
def gatehouse():
    gy = WY0
    gz = ground(0, gy)
    for sx, h, seed in ((-1, 11.5, 1), (1, 6.0, 2)):
        x0, x1 = (-10.6, -4.6) if sx < 0 else (4.6, 10.6)
        y0, y1 = gy - 3.4, gy + 3.0
        def fall(s, a, b_, h=h):
            return h * (a + (b_ - a) * s)
        wall('gt%d_s' % seed, (x0, y0 + 0.7), (x1, y0 + 0.7), 1.4, lambda s: fall(s, 0.72, 1.0) if sx < 0 else fall(s, 1.0, 0.6), 300 + seed, plinth=0.25, blen=2.6, foot=gz)
        wall('gt%d_n' % seed, (x0, y1 - 0.7), (x1, y1 - 0.7), 1.4, lambda s: fall(s, 0.6, 1.05) if sx < 0 else fall(s, 0.9, 0.5), 310 + seed, blen=2.6, foot=gz)
        wall('gt%d_w' % seed, (x0 + 0.7, y1 - 1.4), (x0 + 0.7, y0 + 1.4), 1.4, lambda s: fall(s, 0.6, 0.72) if sx < 0 else fall(s, 0.9, 1.0), 320 + seed, blen=2.6, foot=gz)
        wall('gt%d_e' % seed, (x1 - 0.7, y0 + 1.4), (x1 - 0.7, y1 - 1.4), 1.4, lambda s: fall(s, 1.0, 1.1) if sx < 0 else fall(s, 0.6, 0.5), 330 + seed, blen=2.6, foot=gz)
        boxr('ziemia2', x0 + 1.3, x1 - 1.3, y0 + 1.3, y1 - 1.3, gz - 0.6, gz + 0.35)
        ivy_on(SEGS['gt%d_s' % seed], 2 if sx < 0 else 1, 70 + seed, side=-1)
    # the arch between them in its wall, a slab coping on the west half
    wall('gate', (-5.0, gy), (5.0, gy), 2.4, lambda s: 14.0 - 4.4 * s if s < 0.82 else 9.0, 340, [(1.3, 8.7, 0.0, 6.4, 1.1)], blen=2.4, foot=gz)
    arch((0, gy, gz + 6.4), 0, 7.4, 3.0, 81, n=9, thick=1.2)
    for sx in (-1, 1):
        box('k_light', (sx * 4.25, gy, gz + 6.35), (1.5, 3.1, 0.5))
        box('k_dark', (sx * 4.3, gy, gz + 0.35), (1.6, 3.1, 1.6))
    # the leaves: one still on its hinges, standing open against the passage, one flat on the paving inside
    for k in range(5):
        box('belki2' if k % 2 else 'belki', (-3.5 + k * 0.1, gy + 1.7 + k * 0.62, gz + 3.2 + 0.1 * (k % 2)), (0.24, 0.6, 5.9 - 0.35 * (k % 2)), (0, 0, -0.16))
    for z in (1.6, 4.9):
        for sx in (-1, 1):
            box('zelazo', (-3.3 + sx * 0.16, gy + 2.94, gz + z), (0.08, 3.1, 0.32), (0, 0, -0.16))
    zz = floor(5.5, gy + 6.4)
    M = mtx((5.7, gy + 6.6, zz + 0.12), (0, 0.03, 0.35))
    for k in range(5):
        boxM('belki2' if k % 2 else 'belki', M, (-1.24 + k * 0.62, 0.15 * (k % 2), 0.1), (0.58, 5.6, 0.24))
    for y in (-1.6, 1.7):
        boxM('zelazo', M, (0, y, 0.25), (3.0, 0.32, 0.08))
    # two stone servants with cold lanterns before the gate, one without its head
    for k, (x, y, yaw) in enumerate(((-6.6, gy - 6.6, 0.18), (6.6, gy - 6.6, -0.18))):
        z = ground(x, y)
        servant(x, y, z, yaw, 1.18, 1.3, 20 + k, True, headless=k == 1)
        SOLID.append((x, y, 1.35, z - 0.5, z + 7.5))
    # the lost head on the ground
    capped_head(mtx((9.6, gy - 6.6, ground(9.6, gy - 6.6) + 0.55), (1.35, 0.3, 0.5)) @ Matrix.Scale(1.18, 4) @ Matrix.Translation((0, 0, -4.3)))
    rubble((12.6, gy - 1.5), 2.2, 6, 341)


SOLID = []


def curtain():
    """The outer curtain wall, much broken: runs of 2 .. 8 studs with wide gaps (the ways in where they were in v01)."""
    def prof(seed, gaps):
        ph = random.Random(seed).uniform(0, 6)

        def f(s):
            for g0, g1 in gaps:
                if g0 < s < g1:
                    return 0.0
            return 2.2 + 2.1 * (1 + math.sin(s * 23 + ph)) + 1.6 * max(0, math.sin(s * 7 + ph * 2))
        return f
    t = 1.5
    k = {'blen': 5.4, 'course': 2.6, 'plinth': 0.2}
    wall('cw_fw', (-WX, WY0), (-10.6, WY0), t, prof(1, [(0.3, 0.42), (0.62, 0.7)]), 401, **k)
    wall('cw_fe', (10.6, WY0), (WX, WY0), t, prof(2, [(0.18, 0.3), (0.7, 0.86)]), 402, **k)
    wall('cw_w', (-WX, WY0), (-WX, WY1), t, prof(3, [(0.12, 0.2), (0.4, 0.5), (0.78, 0.82)]), 403, **k)
    wall('cw_e', (WX, WY0), (WX, WY1), t, prof(4, [(0.22, 0.3), (0.52, 0.62), (0.9, 0.95)]), 404, **k)
    wall('cw_b', (-WX, WY1), (WX, WY1), t, prof(5, [(0.08, 0.14), (0.44, 0.56), (0.8, 0.88)]), 405, **k)
    for i, nm in enumerate(('cw_fw', 'cw_fe', 'cw_w', 'cw_e', 'cw_b')):
        ivy_on(SEGS[nm], 2, 410 + i, minh=3.4)
    # corner turrets: stumps of eight sides in three courses, the top one half gone
    rr = random.Random(90)
    for k, (x, y) in enumerate(((-WX, WY0), (WX, WY0), (-WX, WY1), (WX, WY1))):
        z = ground(x, y)
        h = 2.2 + 1.2 * (k % 2)
        for c in range(3):
            for i in range(6):
                if c == 2 and (i + k * 3) % 6 < 4:
                    continue
                a0, a1 = 2 * math.pi * (i + c * 0.5) / 6, 2 * math.pi * (i + 1 + c * 0.5) / 6
                r = 3.8 - 0.12 * c
                z0, z1 = z - 0.7 + (h + 0.4) * c, z - 0.7 + (h + 0.4) * (c + 1) - (rr.uniform(0, 0.6) if c == 2 else 0)
                block(stone_at(rr, z0 - z), [Vector((x + q * math.cos(a), y + q * math.sin(a), zz)) for zz in (z0, z1)
                                             for a, q in ((a1, 1.6), (a0, 1.6), (a0, r), (a1, r))])
        cyl('k_dark', (x, y, z - 0.6), 1.9, h * 2 + 0.6, 8, 1.8)
        cyl('mech2', (x, y, z + h * 2), 1.75, 0.35, 8, 1.1)
    for k, (x, y) in enumerate(((-23, WY0 + 1), (20, WY0 + 1), (46, WY0 + 1.5), (-WX + 1, -29), (-WX + 1.5, 1.5), (WX - 1, -21), (WX - 1.5, 13),
                                (-3, WY1 - 1), (36, WY1 - 1))):
        rubble((x, y), 1.8, 3, 420 + k)


# ---------------------------------------------------------------- the fountain of the Lady of the House
def fountain():
    cx, cy = FOUNT
    z = ground(cx, cy)
    n = 8
    R0, R1 = 5.0, 5.9
    rr = random.Random(61)
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n + math.pi / 8, 2 * math.pi * (i + 1) / n + math.pi / 8
        h = 1.35 if i != 5 else 0.45
        def seg(m, r0, r1, za, zb, g=0.0):
            block(m, [Vector((cx + r * math.cos(a), cy + r * math.sin(a), zz)) for zz in (za, zb)
                      for a, r in ((a1 - g, r0), (a0 + g, r0), (a0 + g, r1), (a1 - g, r1))], True)
        seg('k_dark', R0 - 0.1, R1 + 0.25, z - 0.4, z + 0.35)
        seg('k_mid' if i % 2 else 'k_ziel', R0, R1, z + 0.35, z + h)
        if i != 5:
            seg('k_light', R0 - 0.2, R1 + 0.25, z + h, z + h + 0.28, 0.01)
    # still black water, a leaf or two on it
    cyl('woda', (cx, cy, z - 0.3), R0 + 0.05, 0.95, 8, R0 + 0.05, (0, 0, math.pi / 8))
    for k in range(5):
        a, d = rr.uniform(0, 6.28), rr.uniform(2.6, 4.4)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        hull('bluszcz2', [(x + 0.45 * math.cos(q), y + 0.4 * math.sin(q), z + 0.655) for q in (0, 1.3, 2.6, 3.9, 5.2)] + [(x, y, z + 0.7)])
    # the Lady of the House in a ball gown, her hair up, a cold flame held out in one hand, the other on her skirt
    cyl('k_dark', (cx, cy, z - 0.2), 2.1, 1.5, 8, 1.9)
    cyl('k_mid', (cx, cy, z + 1.3), 1.6, 1.5, 8, 1.45)
    cyl('k_light', (cx, cy, z + 2.0), 1.75, 0.25, 8, 1.65)
    s = 1.75
    M = mtx((cx, cy, z + 3.1)) @ Matrix.Scale(s, 4)
    k = 12

    def turned(m, rows, frill):
        b, prev = bm(m), None
        for zz, r, ry in rows:
            row = [b.verts.new(M @ Vector((r * f * math.cos(a), ry * f * math.sin(a), zz))) for i in range(k)
                   for a, f in ((2 * math.pi * i / k, 1.0 + (0.07 if i % 2 else -0.07) * frill(zz)),)]
            if prev:
                for i in range(k):
                    b.faces.new((prev[i], prev[(i + 1) % k], row[(i + 1) % k], row[i]))
            prev = row
        return b, prev
    # the wide bell skirt, the narrow waist, bare shoulders, a long neck
    b, last = turned('posag', ((-0.55, 1.2, 1.2), (0.3, 1.26, 1.26), (1.1, 1.05, 1.05), (1.7, 0.7, 0.68), (2.1, 0.31, 0.27), (2.75, 0.45, 0.35),
                               (3.05, 0.52, 0.28), (3.2, 0.17, 0.16), (3.6, 0.15, 0.15)), lambda zz: 1.0 if zz < 1.5 else 0.0)
    b.faces.new(last)
    # the overskirt, paler, caught up in swags all round; the bodice's folded neckline
    b, prev = bm('posag2'), None
    for lay in range(3):
        row = []
        for i in range(k):
            zz, r = ((2.18, 0.29), (1.62, 0.8), (0.75 if i % 2 else 1.15, 1.26 if i % 2 else 1.12))[lay]
            a = 2 * math.pi * i / k
            row.append(b.verts.new(M @ Vector((r * math.cos(a), r * 0.97 * math.sin(a), zz))))
        if prev:
            for i in range(k):
                b.faces.new((row[i], row[(i + 1) % k], prev[(i + 1) % k], prev[i]))
        prev = row
    hull('posag2', [(0.53 * f * math.cos(a), 0.36 * f * math.sin(a), zz) for zz, f in ((2.72, 0.95), (2.95, 1.08)) for a in [q * math.pi / 4 for q in range(8)]], M)
    # the head, the hair swept up into a high knot
    hull('posag', [(0.26 * math.cos(a), 0.29 * math.sin(a), zz) for zz in (3.8, 4.1) for a in [q * math.pi / 3 for q in range(6)]] + [(sx * 0.1, yy, zz) for sx in (-1, 1) for yy, zz in ((-0.26, 3.56), (-0.02, 3.52))] + [(0, -0.36, 3.86), (0, 0, 4.3)], M)
    hull('k_mid', [(sx * w, yy, zz) for sx in (-1, 1) for w, yy, zz in ((0.2, 0.2, 3.62), (0.31, 0.02, 3.95), (0.26, -0.24, 4.16), (0.24, 0.4, 3.95), (0.2, 0.2, 4.42))], M)
    hull('k_mid', [(0.23 * f * math.cos(a), 0.2 + 0.23 * f * math.sin(a), zz) for zz, f in ((4.3, 0.7), (4.5, 1.0), (4.72, 0.6)) for a in [q * math.pi / 3 for q in range(6)]], M)
    # her arms: the left one on the skirt, the right one holds out a candle dish with the cold flame
    tube('posag', [M @ Vector((0.46, 0, 2.98)), M @ Vector((0.86, 0.05, 2.35)), M @ Vector((0.92, -0.25, 1.68))], [0.21, 0.19, 0.155], 5)
    tube('posag', [M @ Vector((-0.46, 0, 2.98)), M @ Vector((-0.78, -0.4, 2.5)), M @ Vector((-0.55, -1.1, 2.86))], [0.21, 0.19, 0.155], 5)
    # the open palm under the dish
    hull('posag', [(-0.55 + a * w, -1.12 + b * w, zz) for a in (-1, 1) for b in (-1, 1) for w, zz in ((0.07, 2.78), (0.13, 2.93))], M)
    cyl('posag2', tuple(M @ Vector((-0.55, -1.15, 2.9))), 0.24, 0.25, 6, 0.5)
    hull('duch', [(-0.55 + 0.17 * math.cos(q), -1.15 + 0.17 * math.sin(q), 3.04) for q in (0, 1.57, 3.14, 4.71)] + [(-0.51, -1.15, 3.76)], M)
    q = M @ Vector((-0.55, -1.45, 3.3))
    LIGHTS.append((tuple(q), 170, GREEN, 22))
    # the fallen rim stone on the paving, moss on the basin, benches off the free ground
    a = 2 * math.pi * 5.5 / n + math.pi / 8
    x, y = cx + 7.5 * math.cos(a), cy + 7.5 * math.sin(a)
    box('k_light', (x, y, floor(x, y) + 0.5), (2.6, 1.0, 1.0), (0.05, 0.0, a + 1.7))
    for x, y, yaw, broken in ((-15.5, -0.6, 0.35, 0), (12.6, -10.4, -0.5, 1)):
        bz = floor(x, y)
        M = mtx((x, y, bz), (0, 0, yaw))
        for sx in (-1, 1):
            hull('k_dark', [(sx * 1.6 + a * 0.4, b_ * 0.6 * q, zz) for a in (-1, 1) for b_ in (-1, 1) for q, zz in ((1, -0.25), (0.75, 0.3), (0.95, 0.9))], M)
        if broken:
            hull('k_light', [(px, py, pz) for px, z0 in ((-2.4, 0.9), (0.5, 0.9)) for py in (-0.65, 0.65) for pz in (z0, z0 + 0.4)], M)
            box('k_light', tuple(M @ Vector((1.9, -1.2, 0.18))), (2.0, 1.2, 0.4), (0.04, 0, yaw + 0.5))
        else:
            boxM('k_light', M, (0, 0, 1.1), (4.8, 1.3, 0.4))


# ---------------------------------------------------------------- round the dancing floor: the Lady's mirror, columns
CURTAIN = ((8.9, -13.4), (13.0, -13.9))


def dance():
    dx, dy, dr = DANCE
    # the great mirror on its step, looking to the floor's middle; cracked, a pale light in the glass
    a = math.radians(-38)
    x, y = dx + 19.2 * math.cos(a), dy + 19.2 * math.sin(a)
    z = ground(x, y)
    yaw = a - math.pi / 2
    M = mtx((x, y, z), (0, 0, yaw))
    boxM('k_dark', M, (0, 0.2, 0.2), (7.4, 3.4, 1.0))
    boxM('k_mid', M, (0, 0.3, 0.95), (6.2, 2.4, 0.6))
    boxM('belki', M, (0, 0.55, 5.0), (4.6, 0.5, 8.0))
    prism('belki', [(2.3 * math.cos(q), 2.3 * math.sin(q)) for q in [k * math.pi / 8 for k in range(9)]], 0.5, M @ Matrix.Translation((0, 0.55, 8.9)))
    pts = [(-1.75, 1.7), (-0.5, 1.7), (1.75, 1.7), (1.75, 4.2)] + [(1.75 * math.cos(q), 8.9 + 1.75 * math.sin(q)) for q in [k * math.pi / 8 for k in range(9)]] + [(-1.75, 4.9)]
    hub = (0.8, 7.0)        # well off the middle: a star of cracks, never two crossed lines
    for k in range(len(pts)):       # the glass in shards round the crack; three have fallen out
        p, q = pts[k], pts[(k + 1) % len(pts)]
        if k in (5, 10):
            continue
        c = ((p[0] + q[0] + hub[0]) / 3, (p[1] + q[1] + hub[1]) / 3)
        tri = [(v[0] + (c[0] - v[0]) * 0.05, v[1] + (c[1] - v[1]) * 0.05) for v in (p, q, hub)]
        prism('lustro' if k % 3 else 'lustro2', tri, 0.08, M @ Matrix.Translation((0, 0.24, 0)))
    for sx in (-1, 1):              # the gilt frame: two turned posts, an arch of leaves, a round boss with the spiral
        pole('mosiadz', M @ Vector((sx * 2.15, 0.3, 1.2)), M @ Vector((sx * 2.15, 0.3, 8.9)), 0.3, 6)
        cyl('mosiadz', tuple(M @ Vector((sx * 2.15, 0.3, 8.7))), 0.42, 0.5, 6, 0.42)
        cyl('mosiadz', tuple(M @ Vector((sx * 2.15, 0.3, 1.2))), 0.5, 0.5, 6, 0.38)
    for k in range(8):
        q0, q1 = k * math.pi / 8, (k + 1) * math.pi / 8
        beam('mosiadz', M @ Vector((2.15 * math.cos(q0), 0.3, 8.9 + 2.15 * math.sin(q0))), M @ Vector((2.15 * math.cos(q1), 0.3, 8.9 + 2.15 * math.sin(q1))), 0.5, 0.45)
    cyl('mosiadz', tuple(M @ Vector((0, 0.35, 11.5))), 0.8, 0.4, 10, 0.7, (math.pi / 2, 0, yaw))
    LIGHTS.append((tuple(M @ Vector((0, -2.2, 6.0))), 200, BLUE, 24))
    SOLID.append((x, y, 2.3, z - 0.4, z + 11.5))
    # its fallen shards on the step
    for k, (px, py) in enumerate(((-1.2, -0.9), (0.6, -1.05), (1.7, -0.8))):
        hull('lustro', [M @ Vector((px + 0.5 * math.cos(q), py + 0.35 * math.sin(q), 0.74 + dz)) for q in (0.3 + k, 2.2 + k, 4.4 + k) for dz in (0, 0.06)])
    # broken columns round the floor's far side, a cold candle bowl on one; one fallen in its drums
    for deg, h in ((-82, 6.8), (-60, 3.0), (-12, 4.6), (44, 7.6)):
        q = math.radians(deg)
        column(dx + 18.3 * math.cos(q), dy + 18.3 * math.sin(q), h, int(deg) + 900, bowl=deg == -82)
    # across the floor from the mirror: a tall column and its broken fellow, the ballroom's curtain torn between them
    (ax, ay), (bx, by) = CURTAIN
    for px, py, h, seed in ((ax, ay, 13.6, 915), (bx, by, 6.6, 918)):
        column(px, py, h, seed)
    za, zb = ground(ax, ay) + 11.9, ground(bx, by) + 6.0
    cyl('mosiadz', (ax, ay, za - 0.1), 0.92, 0.3, 8, 0.92)
    d = Vector((bx - ax, by - ay, 0)).normalized()
    n_ = Vector((d.y, -d.x, 0))
    W = (Vector((bx - ax, by - ay, 0)).length - 0.5) / 6
    rows = []
    for i in range(7):          # it hangs from the tall one's ring and sags over to the stump, the hem in rags
        f = i / 6
        top = za + (zb - za) * f - 2.0 * math.sin(math.pi * f) * (1 - 0.4 * f)
        low = ground(ax, ay) + (2.6, 0.9, 3.4, 1.7, 4.0, 2.4, 3.6)[i]
        base_ = Vector((ax, ay, 0)) + d * (0.25 + W * i) + n_ * (0.95 + (0.28 if i % 2 else -0.05))
        rows.append([base_ + Vector((0, 0, top)), base_ + n_ * (0.18 if i % 2 else 0) + Vector((0, 0, max(low, min(low, top - 1))))])
    cb = bm('sztandar2')
    for flip in (0, 1):
        vs = [[cb.verts.new(v - n_ * 0.07 * flip) for v in r] for r in rows]
        for r0, r1 in zip(vs, vs[1:]):
            f = (r0[0], r0[1], r1[1], r1[0])
            cb.faces.new(f if not flip else f[::-1])
    for k in range(3):
        px, py = 21.8 + k * 2.3, -14.6 + k * 0.5
        cyl('k_mid' if k % 2 else 'k_light', (px, py, floor(px, py) + 0.52), 0.85, 2.0, 8, 0.85, (0, math.pi / 2, 0.22 + 0.1 * k))
    # two gilt chairs left by the wall, a third thing under its sheet (a harp), candelabra
    x, y = 24.6, -46.6
    harp(x, y, ground(x, y), 0.5)
    x, y = 28.8, -44.8
    sheet(x, y, ground(x, y), 0.7, 2.1, 2.1, 3.7, 1.7, 5)
    for x, y, yaw in ((27.2, -46.9, 0.5), (33.7, -36.4, 1.1)):
        candelabrum(x, y, ground(x, y) - 0.02, yaw)


def column(x, y, h, seed, bowl=False):
    rr = random.Random(seed)
    z = ground(x, y)
    box('k_dark', (x, y, z + 0.1), (2.5, 2.5, 1.0), (0, 0, 0.3))
    cyl('k_light', (x, y, z + 0.6), 1.15, 0.4, 10, 0.9)
    n = 10
    top = z + h
    hull('k_mid' if seed % 2 else 'k_light', [(x + 0.85 * math.cos(2 * math.pi * k / n), y + 0.85 * math.sin(2 * math.pi * k / n), z + 0.9) for k in range(n)]
         + [(x + 0.76 * math.cos(2 * math.pi * k / n), y + 0.76 * math.sin(2 * math.pi * k / n),
             top - (0 if bowl else 0.9 * (0.5 + 0.5 * math.cos(2 * math.pi * k / n + seed)))) for k in range(n)])
    if bowl:
        cyl('zelazo', (x, y, top), 0.45, 0.6, 8, 1.0)
        hull('duch', [(x + 0.6 * math.cos(q), y + 0.6 * math.sin(q), top + 0.55) for q in [k * math.pi / 3 for k in range(6)]] + [(x + 0.1, y, top + 2.1)])
        LIGHTS.append(((x, y, top + 1.4), 150, GREEN, 18))
    SOLID.append((x, y, 1.1, z - 0.4, top))


# ---------------------------------------------------------------- the east arcade, garden and well
ARC_H = (7.5, 7.5, 7.5, 2.4, 7.5, 7.5, 3.6)


def arcade():
    rr = random.Random(33)
    span = ARC_Y[1] - ARC_Y[0]
    for i, (y, h) in enumerate(zip(ARC_Y, ARC_H)):
        z = ground(ARC_X, y)
        box('k_dark', (ARC_X, y, z + 0.1), (2.2, 2.2, 1.0))
        cyl('k_mid' if i % 2 else 'k_light', (ARC_X, y, z + 0.6), 0.78, h - 1.1, 8, 0.68)
        if h > 7:
            hull('k_light', [(ARC_X + sx * w, y + sy * w, zz) for sx in (-1, 1) for sy in (-1, 1) for w, zz in ((0.7, z + h - 0.7), (1.1, z + h - 0.15), (1.1, z + h + 0.2))])
        else:
            for k in range(2):
                a = rr.uniform(-0.5, 0.5) + k * 2.6
                px, py = ARC_X - 2.0 - 1.0 * k, y + 1.4 * (k - 0.5) * 2
                cyl('k_mid', (px, py, floor(px, py) + 0.66), 0.74, 1.9, 8, 0.74, (math.pi / 2, 0, a))
    zz = ground(ARC_X, ARC_Y[1]) + 7.7
    # the wall over the arches: two bays by the south, one by the north, stepped where it broke
    for a, b_, n, seed in ((ARC_Y[0] - 1.1, ARC_Y[2] + 1.1, 2, 3300), (ARC_Y[4] - 1.1, ARC_Y[5] + 1.1, 1, 3310)):
        L = b_ - a
        opens = [(1.1 + k * span + 1.05, 1.1 + (k + 1) * span - 1.05, -0.8, 0.0, 0.75) for k in range(n)]
        masonry((ARC_X, a), (ARC_X, b_), 1.6, lambda s, n=n: 5.6 if s < 0.72 else 3.7, seed, opens,
                foot=zz + 0.7, course=1.9, blen=2.9)
        for k in range(n):
            arch((ARC_X, a + 1.1 + (k + 0.5) * span, zz + 0.7), math.pi / 2, span - 2.1, 1.8, seed + 5 + k, n=7, thick=0.75)
    segs = wall('arc_back', (ARC_X + 6.0, ARC_Y[0] - 3), (ARC_X + 6.0, ARC_Y[-1] + 3), 1.2,
                lambda s: 0.0 if 0.42 < s < 0.55 else 3.0 + 2.2 * abs(math.sin(s * 8)), 3400, course=1.7, blen=3.4)
    ivy_on(segs, 4, 3401, minh=2.0)
    # the well in the garden behind: a stone curb, two posts with a small roof, the bucket on its rope
    wx, wy = WELL
    z = ground(wx, wy)
    for k in range(9):
        a0, a1 = 2 * math.pi * k / 9, 2 * math.pi * (k + 1) / 9
        block('k_mid' if k % 2 else 'k_ziel', [Vector((wx + r * math.cos(a), wy + r * math.sin(a), h)) for h in (z - 0.4, z + 1.5) for a, r in ((a1, 1.55), (a0, 1.55), (a0, 2.2), (a1, 2.2))])
        block('k_light', [Vector((wx + r * math.cos(a), wy + r * math.sin(a), h)) for h in (z + 1.5, z + 1.8) for a, r in ((a1, 1.45), (a0, 1.45), (a0, 2.4), (a1, 2.4))], True)
    cyl('mrok', (wx, wy, z - 0.2), 1.6, 0.9, 9, 1.6)
    for sx in (-1, 1):
        beam('belki', (wx + sx * 1.9, wy, z + 1.6), (wx + sx * 1.8, wy, z + 7.0), 0.36)
    pole('belki2', (wx - 2.1, wy, z + 4.2), (wx + 2.1, wy, z + 4.2), 0.24, 6)
    for sy in (-1, 1):
        hull('dachowka', [(wx + sx * 2.7, wy + sy * d, zz_) for sx in (-1, 1) for d, zz_ in ((0.0, z + 7.1), (0.0, z + 6.9), (1.9, z + 5.7), (1.9, z + 5.5))])
    pole('lina', (wx, wy, z + 4.2), (wx, wy, z + 2.9), 0.06, 4)
    cyl('belki2', (wx, wy, z + 2.0), 0.4, 0.9, 7, 0.52)
    for k, (bx, by) in enumerate(((45, -31), (51, -22), (44, -2), (51, 9), (52, -41))):
        bush(bx, by, 3500 + k, 1.0 + 0.2 * (k % 3))
    tree(50.0, 0.0, 3600, h=16, lean=(-0.05, 0.02), canopy=False, r=0.8)


# ---------------------------------------------------------------- the servants' graves round the burial court
def gravestone(x, y, yaw, seed, kind, sign=None, h=None):
    """kind: 'round' (a round-topped slab), 'slab' (a sloped top), 'stump' (snapped off), 'post' (a tapering stone with a ball);
    sign: 'spiral' or 'ring', cut in the face and still faintly alight on a few; most wear a brass servant's disc."""
    rr = random.Random(seed)
    z = ground(x, y)
    h = h or rr.uniform(3.1, 4.3)
    w = rr.uniform(1.9, 2.4)
    d = 0.5
    M = mtx((x, y, z - 0.4), (rr.uniform(-0.12, 0.12), rr.uniform(-0.09, 0.09), yaw))
    m = rr.choice(('k_mid', 'k_light', 'k_ziel', 'posag'))
    if kind == 'round':
        hull(m, [(px, sy * d / 2, pz) for sy in (-1, 1) for px, pz in [(-w / 2, 0), (w / 2, 0)] +
                 [(w / 2 * math.cos(math.pi * k / 5), h - w / 2 + w / 2 * math.sin(math.pi * k / 5)) for k in range(6)]], M)
    elif kind == 'slab':
        hull(m, [(px, sy * d / 2, pz) for sy in (-1, 1) for px, pz in ((-w / 2, 0), (w / 2, 0), (w / 2 * 0.95, h - 0.7), (0.15 * w, h), (-w / 2 * 0.95, h - 0.35))], M)
    elif kind == 'stump':
        hull(m, [(px, sy * d / 2, pz) for sy in (-1, 1) for px, pz in ((-w / 2, 0), (w / 2, 0), (w / 2, 0.9), (0.1, 1.5), (-w / 2, 2.0))], M)
        box(m, (x + 0.5 * math.sin(yaw) + 0.3, y - 1.6, z + 0.22), (w, 1.5, d), (0.06, 0.05, yaw + 0.4))
    else:
        hull(m, [(sx * q, sy * q, pz) for sx in (-1, 1) for sy in (-1, 1) for q, pz in ((0.62, 0), (0.42, h + 0.6))], M)
        rock(m, tuple(M @ Vector((0, 0, h + 1.05))), (0.5, 0.5, 0.5), seed, 14)
    boxM('k_dark', M, (0, 0, 0.42), (w + 0.5, 1.0, 0.45))
    if sign and kind in ('round', 'slab'):
        S = M @ Matrix.Translation((0, -d / 2, h - w / 2 - 0.25))
        if sign == 'spiral':
            spiral('znak', S, 0.06, 0.55, 2.0, 0.12, 16, 0.02)
        else:
            for k in range(8):
                a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4
                quad('znak', [S @ Vector((r * math.cos(a), -0.02, r * math.sin(a))) for r, a in ((0.42, a0), (0.55, a0), (0.55, a1), (0.42, a1))], S.to_3x3() @ Vector((0, -1, 0)))
            hull('znak', [(0.13 * math.cos(a), -0.02, 0.13 * math.sin(a)) for a in (0, 1.57, 3.14, 4.71)] + [(0, -0.05, 0)], S)
    elif kind in ('round', 'slab'):
        cyl('mosiadz', tuple(M @ Vector((0, -d / 2, h - w / 2 - 0.2))), 0.32, 0.08, 8, 0.32, (math.pi / 2, 0, yaw))
    # the mound, facing the court
    if kind != 'stump':
        q = M @ Vector((0, -2.0, 0))
        rock('mech2', (q.x, q.y, z - 0.05), (0.95, 1.75, 0.5), seed + 3, 9, flat=0.3, rot=(0, 0, yaw))


def graveyard():
    px, py, _ = PLAZA
    rr = random.Random(71)
    kinds = ('round', 'slab', 'round', 'post', 'round', 'stump', 'slab', 'round')
    k = 0
    for r, degs in ((24.3, (151, 160, 192, 214, 223, 232, 254, 262, 270, 279, 288)), (29.4, (219, 228))):
        for deg in degs:
            a = math.radians(deg + rr.uniform(-1.2, 1.2))
            x, y = px + r * math.cos(a), py + r * math.sin(a)
            if x < -53.4 or y < -48.8:
                continue
            gravestone(x, y, a - math.pi / 2, 7100 + k, kinds[k % len(kinds)], {0: 'spiral', 4: 'ring', 7: 'spiral', 9: 'ring'}.get(k))
            if k in (1, 4, 8):
                q = Vector((x, y)) + Vector((px - x, py - y)).normalized() * 1.1
                candle('wosk', (q.x + 0.5, q.y, ground(q.x + 0.5, q.y) - 0.05), 0.6, 0.14)
            k += 1
    # the stone servant who watches over them
    x, y = px + 26.5 * math.cos(math.radians(204)), py + 26.5 * math.sin(math.radians(204))
    servant(x, y, ground(x, y), math.radians(204) - math.pi / 2, 1.35, 1.8, 60)
    SOLID.append((x, y, 1.55, ground(x, y) - 0.4, ground(x, y) + 8.6))
    # two chest tombs: the housekeeper's, closed, and the open one, its lid slid off on the grass
    for j, (x, y, yaw, open_) in enumerate(((-51.6, -19.0, 0.1, True), (-37.4, -47.0, math.pi / 2 - 0.05, False))):
        z = ground(x, y)
        M = mtx((x, y, z), (0, 0, yaw))
        boxM('k_dark', M, (0, 0, 0.05), (3.9, 6.4, 0.9))
        boxM('k_mid', M, (0, 0, 1.3), (3.0, 5.4, 1.7))
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxM('k_light', M, (sx * 1.45, sy * 2.65, 1.3), (0.6, 0.6, 1.75))
        if open_:
            boxM('mrok', M, (0, 0, 2.14), (2.3, 4.7, 0.06))
            boxM('k_light', M, (-1.32, 0, 2.3), (0.6, 5.7, 0.3))
            hull('k_light', [M @ Vector((lx, ly * 3.1, lz)) for ly in (-1, 1) for lx, lz in ((1.35, 2.2), (1.45, 2.55), (3.8, -0.35), (4.1, -0.1))])
            hull('duch', [M @ Vector((0.5 * math.cos(q), 1.2 * math.sin(q), 2.2)) for q in [i * math.pi / 3 for i in range(6)]] + [M @ Vector((0, 0.2, 3.3))])
            LIGHTS.append(((x, y, z + 3.4), 90, GREEN, 14))
        else:
            hull('k_light', [M @ Vector((sx * w, sy * L, zz)) for sx in (-1, 1) for sy in (-1, 1) for w, L, zz in ((1.85, 3.1, 2.15), (1.85, 3.1, 2.5), (1.2, 2.5, 2.85))])
            spiral('mosiadz', M @ mtx((0, 0, 2.86), (-math.pi / 2, 0, 0)), 0.1, 0.85, 2.2, 0.2, 20, 0.02)
        TOMBS.append((x, y, yaw, z))
    # the dead tree over the graves, its roots
    x, y = -49.0, -17.5
    tree(x, y + 5.0, 7400, h=19, lean=(0.05, -0.03), canopy=False, r=1.15)
    roots((x, y + 5.0, ground(x, y + 5) + 0.3),
          [[(2.5, -0.5, -0.1), (5.0, -1.5, -0.7)], [(-1.8, -1.6, -0.1), (-3.0, -3.5, -0.7)], [(1.0, 2.6, -0.2), (1.5, 5.0, -0.8)]], 7401, 0.75)
    # what is left of the iron fence: two short bent runs of pickets between the graves and the court
    for d0, d1, n in ((239, 251, 5), (194, 210, 6)):
        tops = []
        for i in range(n + 1):
            a = math.radians(d0 + (d1 - d0) * i / n)
            r = 22.7
            x, y = px + r * math.cos(a), py + r * math.sin(a)
            z = ground(x, y)
            lean = 0.12 + 0.5 * (i / n) ** 3
            top = Vector((x + math.cos(a) * lean * 2.4, y + math.sin(a) * lean * 2.4, z + 3.1 - lean))
            beam('zelazo', (x, y, z - 0.4), top, 0.17)
            hull('zelazo', [top + Vector((sx * 0.19, sy * 0.19, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [top + Vector((0, 0, 0.65))])
            tops.append((Vector((x, y, z - 0.1)), top))
        for (p0, p1), (q0, q1) in zip(tops, tops[1:]):
            for f in (0.24, 0.84):
                tube('zelazo', [p0.lerp(p1, f), q0.lerp(q1, f)], [0.09, 0.09], 3)


TOMBS = []


# ---------------------------------------------------------------- the family crypt's stairs
def crypt():
    x0, x1, y0, y1 = CRYPT
    z = CF
    depth = 4.6
    nst = 9
    rr = random.Random(81)
    zb = z - depth
    xm = (x0 + x1) / 2
    for sx, (a, b_) in ((-1, (x0, x0 + 0.9)), (1, (x1 - 0.9, x1))):
        for k in range(5):
            ya, yb = y0 - 0.3 + k * (y1 - y0 + 0.3) / 5, y0 - 0.3 + (k + 1) * (y1 - y0 + 0.3) / 5
            boxr('k_dark' if k % 2 else 'k_ziel', a, b_, ya, yb, zb - 0.6, z - 2.2)
            boxr('k_mid' if k % 2 else 'k_dark', a, b_, ya, yb, z - 2.2, z + 0.25)
            boxr('k_light', a - 0.25, b_ + 0.12 if sx < 0 else b_ + 0.25, ya + 0.04, yb - 0.04, z + 0.25, z + 0.62)
    L = (y1 - 1.6 - y0) / nst
    for i in range(nst):
        top = z - depth * (i + 1) / (nst + 0.5)
        boxr('k_mid' if i % 2 else 'k_light', x0 + 0.9, x1 - 0.9, y0 + i * L - (0.3 if i == 0 else 0), y0 + (i + 1) * L + 0.02, zb - 0.6, top)
        if i in (1, 4, 6):
            sx = -1 if i == 4 else 1
            hull('mech2', [(xm + sx * 2.9 + 0.75 * math.cos(q) * (1 if i == 4 else 0.8), y0 + i * L + 0.72 + 0.5 * math.sin(q), top + (0.0 if h == 0 else 0.12))
                          for q in [j * 1.05 for j in range(6)] for h in (0,)] + [(xm + sx * 2.9, y0 + i * L + 0.7, top + 0.16)])
    boxr('k_dark', x0 + 0.9, x1 - 0.9, y1 - 1.6, y1, zb - 0.6, zb)
    boxr('k_light', x0 - 0.3, x1 + 0.3, y0 - 0.7, y0 - 0.25, z - 0.6, z + 0.12)
    # the portal: jambs and an arch, the stone door standing a hand open, cold light in the gap
    for sx in (-1, 1):
        boxr('k_mid', min(xm + sx * 2.0, xm + sx * 4.0), max(xm + sx * 2.0, xm + sx * 4.0), y1 - 0.2, y1 + 1.2, zb - 0.6, z + 1.0)
        boxr('k_light', min(xm + sx * 1.75, xm + sx * 2.5), max(xm + sx * 1.75, xm + sx * 2.5), y1 - 0.45, y1 + 0.2, zb - 0.1, zb + 3.0)
    arch((xm, y1 - 0.1, zb + 3.0), 0, 3.6, 0.9, 83, n=5, thick=0.7)
    boxr('k_mid', x0 + 1.4, x1 - 1.4, y1 + 0.1, y1 + 1.2, zb + 4.6, z + 1.0)
    boxr('mrok', x0 + 1.6, x1 - 1.6, y1 + 0.75, y1 + 1.0, zb - 0.1, zb + 5.0)
    prism('k_dark', [(-1.75, 0.0), (0.95, 0.0), (0.95, 4.45), (0.0, 4.8), (-1.0, 4.4), (-1.75, 3.2)], 0.3, mtx((xm, y1 + 0.35, zb)))
    boxr('duch2', xm + 1.05, xm + 1.4, y1 + 0.6, y1 + 0.72, zb, zb + 4.0)
    spiral('mosiadz', mtx((xm - 0.4, y1 + 0.19, zb + 2.6)), 0.08, 0.7, 2.2, 0.15, 18, 0.02)
    LIGHTS.append(((xm + 0.6, y1 - 1.0, zb + 2.0), 120, BLUE, 14))
    # the head over the ground: walls of blocks, a gable to the stairs, a heavy slab roof, columns at the corners
    hx0, hx1, hy0, hy1 = x0 - 1.0, x1 + 1.0, y1 - 0.2, y1 + 5.0
    masonry((hx0, hy0 + 0.8), (hx1, hy0 + 0.8), 1.3, lambda s: 5.2 + 2.6 * (1 - abs(2 * s - 1)), 8200, foot=z, blen=2.5, course=1.6, moss=0,
            opens=[(1.4, hx1 - hx0 - 1.4, -0.7, 1.0)])
    boxr('k_mid', hx0 + 0.2, hx1 - 0.2, hy0 + 1.4, hy1, z - 0.6, z + 5.2)
    prism('k_dark', [(-5.6, z + 5.0), (5.6, z + 5.0), (0, z + 8.5)], 0.9, mtx((xm, hy0 + 0.9, 0)))
    for sx in (-1, 1):
        hull('dachowka' if sx < 0 else 'dachowka2', [(xm + sx * a, y, zz) for y in (hy0 - 0.7, hy1 + 0.6) for a, zz in ((0, z + 9.0), (0, z + 8.3), (6.1, z + 5.4), (6.1, z + 4.8))])
        x = xm + sx * 5.2
        boxr('k_dark', x - 0.8, x + 0.8, hy0 - 1.2, hy0 + 0.4, z - 0.6, z + 0.8)
        cyl('k_light', (x, hy0 - 0.4, z + 0.8), 0.6, 3.7, 8, 0.5)
        boxr('k_light', x - 0.75, x + 0.75, hy0 - 1.1, hy0 + 0.3, z + 4.4, z + 5.0)
    cyl('k_light', (xm, hy0 + 0.2, z + 5.0), 1.3, 0.35, 12, 1.2, (math.pi / 2, 0, 0))
    spiral('mosiadz', mtx((xm, hy0 - 0.17, z + 5.0)), 0.12, 1.0, 2.3, 0.2, 24, 0.02)
    # a stone servant either side of the first step, his lantern lit
    for k, sx in enumerate((-1, 1)):
        x, y = xm + sx * 5.9, y0 - 1.4
        servant(x, y, ground(x, y), sx * 0.12, 0.95, 0.9, 40 + k)
        SOLID.append((x, y, 1.15, ground(x, y) - 0.4, ground(x, y) + 5.8))
    rubble((x1 + 4.6, y0 + 6.0), 2.0, 6, 8305)


# ---------------------------------------------------------------- the servants' kitchen
def outbuilding():
    x0, x1, y0, y1 = OUTB
    t = 1.2
    z = ground((x0 + x1) / 2, (y0 + y1) / 2)
    wall('ob_w', (x0, y0), (x0, y1), t, lambda s: 5.4 + 4.4 * s, 8400, course=1.8, blen=2.9)
    wall('ob_n', (x0, y1), (x1, y1), t, lambda s: 10.4 - 4.0 * s if s < 0.8 else 4.4, 8401, course=1.8, blen=2.9)
    wall('ob_s', (x0, y0), (x1, y0), t, lambda s: 0.0 if 0.35 < s < 0.6 else (4.6 - 3 * s), 8402, course=1.8, blen=2.7)
    wall('ob_e', (x1, y0), (x1, y1), t, lambda s: 0.0 if s > 0.28 else 1.9, 8403, course=1.5, blen=2.4)
    ivy_on(SEGS['ob_w'], 2, 8405, side=1, minh=3.0)

    def f(x, y):
        return ground(x, y) + LIFT
    # the cooking hearth on the back wall: jambs, a beam over it, a hood, the stack; the cauldron on its hook
    hx, hy = x0 + 5.0, y1 - 0.6
    zz = f(hx, hy - 1)
    for sx in (-1, 1):
        boxr('k_dark', hx + sx * 2.7 - 0.5, hx + sx * 2.7 + 0.5, hy - 2.0, hy + 0.1, zz - 0.7, zz + 4.4)
    boxr('belki', hx - 3.6, hx + 3.6, hy - 2.2, hy - 1.4, zz + 4.4, zz + 5.2)
    hull('k_mid', [(hx + sx * w, y, h) for sx in (-1, 1) for w, d, h in ((3.3, 1.9, zz + 5.2), (1.5, 1.7, zz + 9.6)) for y in (hy, hy - d)])
    masonry((hx - 1.5, hy - 0.75), (hx + 1.5, hy - 0.75), 1.7, lambda s: 16.5 - 2 * s, 8410, foot=zz, blen=1.6, moss=0, opens=[(0.0, 3.0, 0.0, 9.6)], lintel=True)
    boxr('mrok', hx - 2.3, hx + 2.3, hy - 0.12, hy + 0.05, zz, zz + 4.5)
    boxr('k_dark', hx - 3.45, hx + 3.45, hy - 2.6, hy, zz - 0.8, zz + 0.15)
    pole('zelazo', (hx, hy - 1.2, zz + 2.7), (hx, hy - 1.2, zz + 5.0), 0.08, 4)
    cyl('zelazo', (hx, hy - 1.2, zz + 1.1), 0.6, 0.6, 8, 0.98)
    cyl('zelazo', (hx, hy - 1.2, zz + 1.7), 0.98, 0.75, 8, 0.8)
    tube('zelazo', [(hx - 0.8, hy - 1.2, zz + 2.4), (hx, hy - 1.2, zz + 3.1), (hx + 0.8, hy - 1.2, zz + 2.4)], [0.07] * 3, 4)
    cyl('duch', (hx, hy - 1.2, zz + 2.38), 0.72, 0.1, 8, 0.7)
    for k in range(3):
        beam('wegiel', (hx - 0.9 + k * 0.6, hy - 1.9, zz + 0.3), (hx - 0.5 + k * 0.5, hy - 0.6, zz + 0.35), 0.32)
    for k, dx in enumerate((-0.5, 0.45)):
        hull('duch2', [(hx + dx + 0.28 * math.cos(q), hy - 1.2 + 0.28 * math.sin(q), zz + 0.4) for q in (0, 1.57, 3.14, 4.71)] + [(hx + dx * 0.7, hy - 1.2, zz + 1.05)])
    LIGHTS.append(((hx, hy - 3.0, zz + 2.4), 170, GREEN, 20))
    # on the west wall: the board with the servants' brass tokens (some hooks empty), their aprons on pegs
    wx = x0 + t / 2 + 0.08
    M = mtx((wx, y0 + 5.6, ground(wx, y0 + 5.6) + 4.1), (0, 0, math.pi / 2))
    boxM('belki', M, (0, 0, 0), (5.0, 0.22, 2.7))
    for sz in (-1, 1):
        boxM('belki2', M, (0, -0.06, sz * 1.4), (5.3, 0.3, 0.25))
    gone = {(1, 1), (3, 0), (4, 2), (0, 2)}
    for i in range(6):
        for j in range(3):
            p = M @ Vector((-2.05 + i * 0.82, -0.12, 0.85 - j * 0.85))
            if (i, j) not in gone:
                hull('mosiadz', [p + Vector((0.1, 0.33 * math.cos(q), 0.33 * math.sin(q))) for q in [n * math.pi / 3 for n in range(6)]] + [p + Vector((0.16, 0, 0))])
            else:
                boxM('zelazo', M, (-2.05 + i * 0.82, -0.16, 1.0 - j * 0.85), (0.08, 0.16, 0.12))
    y = y0 + 9.6
    for k in range(3):
        gx, gy_ = wx, y + k * 1.75
        gz = ground(gx, gy_) + LIFT
        M = mtx((gx, gy_, gz + 4.8), (0, 0, math.pi / 2))
        boxM('belki2', M, (0, -0.15, 0.1), (0.16, 0.5, 0.16))
        prism('plachta' if k != 1 else 'sztandar', [(-0.16, 0.05), (0.16, 0.05), (0.42, -1.0), (0.72, -3.1), (0.25, -2.9), (-0.2, -3.3), (-0.72, -3.0), (-0.42, -1.0)], 0.14,
              M @ Matrix.Translation((0, -0.2, 0)))
    # the row of house bells high on the back wall, each on its curled spring
    for k in range(4):
        bx = x0 + 9.9 + k * 1.15
        bz = ground(bx, y1) + 4.9
        boxr('belki', bx - 0.35, bx + 0.35, y1 - t / 2 - 0.2, y1 - t / 2 + 0.05, bz - 0.15, bz + 0.25)
        tube('zelazo', [(bx, y1 - t / 2 - 0.15, bz + 0.1), (bx, y1 - t / 2 - 0.6, bz + 0.25), (bx, y1 - t / 2 - 0.7, bz - 0.15)], [0.06] * 3, 4)
        cyl('mosiadz', (bx, y1 - t / 2 - 0.7, bz - 0.75), 0.36, 0.6, 7, 0.14)
    # the work table with a loaf nobody ate, jugs, plates; stools, a barrel, a shelf of crockery
    tx, ty = -42.0, 9.0
    zt = f(tx, ty)
    M = mtx((tx, ty, zt), (0, 0, 0.12))
    for k in range(3):
        boxM('belki2' if k % 2 else 'belki', M, (0, -0.95 + k * 0.95, 2.05), (5.6, 0.9, 0.22))
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxM('belki', M, (sx * 2.3, sy * 1.0, 0.95), (0.32, 0.32, 1.95))
    for k, (px, py, r, h, m) in enumerate(((-1.8, 0.5, 0.36, 0.85, 'glina'), (-1.0, 0.75, 0.28, 0.6, 'glina'), (1.7, 0.4, 0.45, 0.1, 'cyna'), (0.7, -0.6, 0.45, 0.1, 'cyna'))):
        cyl(m, tuple(M @ Vector((px, py, 2.16))), r * 0.75, h, 8, r if h < 0.2 else r * 0.6)
    rock('bochen', tuple(M @ Vector((-0.2, 0.0, 2.36))), (0.62, 0.42, 0.34), 8420, 12, flat=0.5)
    candle('wosk', tuple(M @ Vector((2.3, -0.5, 2.16))), 0.5, 0.13)
    for px, py in ((-40.6, 6.4), (-43.8, 6.3)):
        q = f(px, py)
        cyl('belki2', (px, py, q + 1.05), 0.62, 0.2, 7, 0.62)
        for k in range(3):
            a = 2 * math.pi * k / 3
            beam('belki', (px + 0.55 * math.cos(a), py + 0.55 * math.sin(a), q - 0.03), (px + 0.3 * math.cos(a), py + 0.3 * math.sin(a), q + 1.1), 0.16)
    for px, py, lay in ((x0 + 2.0, y0 + 1.9, 0),):
        q = f(px, py)
        cyl('belki2', (px, py, q - 0.05), 0.78, 1.1, 9, 0.98)
        cyl('belki2', (px, py, q + 1.05), 0.98, 1.1, 9, 0.78)
        for h in (0.45, 1.55):
            cyl('zelazo', (px, py, q + h), 0.95, 0.18, 9, 0.98)
    # the lean-to's fallen posts and slates by the east side
    beam('belki', (x1 - 0.6, y1 - 1.6, f(x1 - 0.6, y1 - 1.6) + 4.2), (x1 + 3.4, y1 - 5.4, ground(x1 + 3.4, y1 - 5.4) + 0.2), 0.55)
    slates((x1 + 1.2, y1 - 3.4), 1.5, 6, 8430, ground(x1 + 1.2, y1 - 3.4) + LIFT)


# ---------------------------------------------------------------- lanterns, plants, the rest
def dressing():
    rr = random.Random(99)
    for k, (x, y) in enumerate(((-4.6, -42.6), (4.6, -45.4), (-4.6, -7.2), (5.6, -5.6), (-6.4, 9.6), (6.4, 9.6), (-20.4, 0.6), (-36.6, -0.6),
                                (24.2, -11.2), (31.4, 12.6))):
        ghost_lantern(x, y, 1000 + k)
    placed = tries = 0
    while placed < 16 and tries < 3000:
        tries += 1
        x, y = rr.uniform(-54, 54), rr.uniform(-48, 48)
        if path_d(x, y) < 1.4 or in_crypt(x, y) or in_hall(x, y, -3) or in_kitchen(x, y, -2.5) or in_walk(x, y, -1.5):
            continue
        if math.hypot(x - TOWER[0], y - TOWER[1]) < TOWER[2] + 2:
            continue
        tuft(x, y, 1300 + placed, rr.uniform(0.8, 1.3))
        placed += 1
    for k, (x, y) in enumerate(((-52, -46), (52, 28), (-28, 46), (12, 45), (27, 40), (-28, 20), (52, -46), (-52, 26))):
        bush(x, y, 1400 + k, 1.0 + 0.25 * (k % 3))
    tree(-51.5, 46.5, 1500, h=17, lean=(0.06, -0.04), canopy=True, r=0.95)
    for k, (x, y) in enumerate(((-25, 12), (28, 4), (-14, 9.6))):
        rubble((x, y), 1.4, 3, 1600 + k)


SHEETS = ('bluszcz', 'bluszcz2', 'listowie', 'listowie2', 'trawa_k', 'sztandar', 'sztandar2', 'plachta', 'mosiadz', 'szyba2',
          'lustro', 'lustro2', 'woda', 'duch', 'duch2', 'znak', 'mrok', 'obraz', 'papier', 'lina')


def drop_buried():
    """Faces that lie wholly inside other solids are never seen (a course's top under the next one, feet in the ground):
    from points all over the face the first thing met along two directions out of it is a back side."""
    from mathutils.bvhtree import BVHTree
    co, polys = [], []
    for m, b in BM.items():
        if m in SHEETS:
            continue
        at = len(co)
        b.verts.index_update()
        co += [v.co.copy() for v in b.verts]
        polys += [[at + v.index for v in f.verts] for f in b.faces]
    tree = BVHTree.FromPolygons(co, polys)

    def inside(p, d):
        hit, n, _, _ = tree.ray_cast(p, d, 60.0)
        return hit is not None and n.dot(d) > 0.02
    for m, b in BM.items():
        if m in SHEETS or m in MATS:
            continue
        b.normal_update()
        gone = []
        for f in b.faces:
            c, n = f.calc_center_median(), f.normal
            tilt = (n + (f.verts[0].co - c).normalized() * 0.35).normalized()
            # an underside a hand over something solid all over
            if n.z < -0.9 and all(tree.ray_cast(p + n * 0.004, Vector((0, 0, -1)), 0.2)[0] is not None
                                  for p in [c] + [v.co.lerp(c, 0.05) for v in f.verts]):
                gone.append(f)
                continue
            big = f.calc_area()
            if big > 60:
                continue
            ring = [v.co for v in f.verts]
            ring += [(a + b_) / 2 for a, b_ in zip(ring, ring[1:] + ring[:1])]
            pts = [c] + [v.lerp(c, k) for v in ring for k in ((0.04, 0.35, 0.7) if big < 14 else (0.02, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9))]
            if big > 14:
                pts += [a.lerp(b_, k / 16).lerp(c, 0.02) for a, b_ in zip(ring, ring[1:] + ring[:1]) for k in range(1, 16)]
            if all(inside(p + n * 0.012, d) for p in pts for d in (n, tilt)):
                gone.append(f)
        bmesh.ops.delete(b, geom=gone, context='FACES')


def build_model():
    ground_mesh()
    paving()
    hall()
    hall_tree()
    tower()
    gatehouse()
    curtain()
    fountain()
    dance()
    arcade()
    graveyard()
    crypt()
    outbuilding()
    dressing()
    drop_buried()
    for x0, x1, y0, y1, za, zb in CORES:
        b = bm('k_dark')
        lo, hi = ([b.verts.new((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for z in (za, zb))
        for i in range(4):
            b.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))


# ---------------------------------------------------------------- materials, objects, export
def material(full, hexc):
    name = full.split('.')[0]
    m = bpy.data.materials.get(full)
    if m:
        return m
    m = bpy.data.materials.new(full)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


MESH_MOST = 4600


def build_objects(store, prefix, pal, coll):
    """One object a material; one over MESH_MOST triangles goes into numbered ones along x (materials "k_mid.001" ..: the
    game's data keeps them apart by that number)."""
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        count = sum(len(f.verts) - 2 for f in b.faces)
        parts = math.ceil(count / MESH_MOST)
        faces = sorted(b.faces, key=lambda f: f.calc_center_median().x) if parts > 1 else list(b.faces)
        groups, have = [[] for _ in range(parts)], 0
        for f in faces:
            groups[min(parts - 1, have * parts // count)].append(f)
            have += len(f.verts) - 2
        for k, group in enumerate(groups):
            sub, vm = bmesh.new(), {}
            for f in group:
                for v in f.verts:
                    if v not in vm:
                        vm[v] = sub.verts.new(v.co)
                sub.faces.new([vm[v] for v in f.verts])
            name = prefix + mname + ('_%d' % (k + 1) if parts > 1 else '')
            me = bpy.data.meshes.new(name)
            sub.to_mesh(me)
            sub.free()
            me.materials.append(material(mname + ('.%03d' % (k + 1) if parts > 1 else ''), pal[mname]))
            ob = bpy.data.objects.new(name, me)
            coll.objects.link(ob)
            objs.append(ob)
        b.free()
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
    """The land round the model: over its dived edge, a little under its ground inside."""
    r = max(abs(x) / 60.0, abs(y) / 55.0)
    z = base(x, y) - (0.5 if r < 1.0 else 0.15)
    if r > 1.0:
        z += (r - 1) * (2.0 + 14.0 * smooth(-60.0, 10.0, y)) * (0.7 + 0.3 * math.sin(math.atan2(y, x) * 3))
    return z


def figure(x, y, z):
    """The player: 5 studs of the game, 3.45 of the art."""
    for sx in (-1, 1):
        box('c_man', (x + sx * 0.24, y, z + 0.7), (0.44, 0.5, 1.4))
        box('c_man', (x + sx * 0.7, y, z + 2.05), (0.3, 0.5, 1.4))
    box('c_man', (x, y, z + 2.05), (1.05, 0.62, 1.35))
    box('c_man', (x, y, z + 3.1), (0.72, 0.72, 0.7))


def context_scene():
    global BM
    keep, BM = BM, CTXBM
    rr = random.Random(7)
    b = bmesh.new()
    S, N = 320.0, 96
    vs = [[b.verts.new((-S + 2 * S * i / N, -S + 2 * S * j / N, ctx_h(-S + 2 * S * i / N, -S + 2 * S * j / N))) for i in range(N + 1)]
          for j in range(N + 1)]
    for j in range(N):
        for i in range(N):
            q = (vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])
            if not any(CRYPT[0] - 7 < v.co.x < CRYPT[1] + 7 and CRYPT[2] - 7 < v.co.y < CRYPT[3] + 7 for v in q):
                b.faces.new(q)
    bmesh.ops.triangulate(b, faces=b.faces)
    merge(b, 'c_ground')
    for k in range(14):
        ya, yb = -57.0 - k * 6, -63.0 - k * 6
        w = 3.4 + 0.5 * math.sin(k * 2.1)
        w2 = 3.4 + 0.5 * math.sin((k + 1) * 2.1)
        quad('c_road', [(-w, ya, ctx_h(0, ya) + 0.12), (w, ya, ctx_h(0, ya) + 0.12), (w2, yb, ctx_h(0, yb) + 0.12), (-w2, yb, ctx_h(0, yb) + 0.12)], (0, 0, 1))
    for k in range(300):
        a, rx = rr.uniform(0, 2 * math.pi), rr.uniform(1.2, 3.2)
        x, y = 64 * rx * math.cos(a), 58 * rx * math.sin(a)
        if (y < -55 and abs(x) < 16 + (-y - 55) * 0.35) or any(math.hypot(x - c[0], y - c[1]) < 26 for c, *_ in SHOTS):
            continue
        if any(seg_dist((x, y), c[:2], t[:2]) < 10 for c, t, *_ in SHOTS if (Vector(c) - Vector(t)).xy.length > 1):
            continue
        pine(x, y, ctx_h(x, y), rr.uniform(1.4, 2.4), k)
    for k in range(10):
        x, y, h, r = -460 + k * 100 + rr.uniform(-25, 25), 720 + rr.uniform(-40, 80), rr.uniform(110, 160), rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, 0), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
    for x, y in FIGS:
        figure(x, y, floor(x, y) if abs(y) < 55 else ctx_h(x, y))
    BM = keep


# camera, target, lens (mm)
SHOTS = [
    ((4.5, -88.0, 8.5), (-5.0, 10.0, 15.5), 21),            # 1 from the road
    ((-3.5, 17.5, 7.0), (-13.0, 31.0, 4.6), 18),            # 2 inside the hall
    ((3.0, -23.5, 7.4), (21.0, -37.0, 4.6), 19),            # 3 the Elite's place
    ((-46.0, -96.0, 82.0), (0.0, -3.0, 2.0), 30),           # 4 from above
]
FIGS = [(1.6, -72.0), (-8.5, 25.0), (13.0, -31.0), (-26.0, -24.0)]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '1'))
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    setup_world()
    for name, energy, col, rot in (('sun', 2.0, (0.9, 0.72, 0.66), (62, 0, -48)), ('fill', 1.3, (0.55, 0.68, 1.0), (45, 0, 30))):
        s = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        s.data.energy, s.data.color, s.data.angle = energy, col, 0.05
        s.rotation_euler = Euler([math.radians(v) for v in rot], 'XYZ')
        sc.collection.objects.link(s)
    for i, (p, power, col, _) in enumerate(LIGHTS):
        s = bpy.data.objects.new('pt%d' % i, bpy.data.lights.new('pt%d' % i, 'POINT'))
        s.data.energy, s.data.color, s.data.shadow_soft_size = power * 1.6, col, 0.6
        s.location = p
        sc.collection.objects.link(s)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 4000
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, (loc, tgt, lens) in enumerate(SHOTS, 1):
        if str(i) not in arg('--shots', '1234'):
            continue
        sc.render.resolution_x, sc.render.resolution_y = (1280, 772) if i == 1 else (854, 534)
        sc.view_settings.exposure = float(arg('--exposure', '1.2'))
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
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
    co = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(c[i] for c in co), 1) for i in range(3)],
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
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    bpy.data.objects.remove(marker)
    print('HF', round(HF, 2), 'CF', round(CF, 2), 'TF', round(TF, 2), 'LIGHTS', len(LIGHTS))
    for p, power, _, rng in LIGHTS:
        print('  ', tuple(round(c, 1) for c in p), power, rng)
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', {**CTX, **PAL}, ctxc)
        render_all()


main()
