"""Klify Nietoperzy v01 (swiat.klify-nietoperzy): the Bat Cliffs on Krwawe Klify, Mroczny Bor (lvl 40-45).

A ring of towering iron-red and slate rock spires (17-72 studs, the tallest silhouette of the forest) round a broad
flat bowl where bat groups swoop. The way in runs from the road under a great natural stone arch. Tilted strata bands
run through every spire at one height. The faces are pierced by roost hollows with a faint cold glow, pale guano
streaks under them; overhangs carry stalactites and a few sleeping bats clinging to the rock itself. On the east side
a switchback ledge (three legs, 7 studs wide) climbs to a lookout 27 studs over the bowl. Dead twisted trees root in
the cracks, violet fungus glows on the walls, thin mist lies at the foot, a marsh witch keeps a small nook.
The red is rust-coloured rock only: no blood, no red pools or drips, no fresh remains; nothing hangs on ropes.

Units: 1 Blender unit = 1 stud. Origin = the middle of the bowl at floor level. The way in comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (klify_<group>), each with its own material slots, object
origin = bottom centre; the 1-stud marker cube `world_bat_cliffs_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 100]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = arg('--out', HERE)
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_bat_cliffs_01'

PAL = {
    # rust-red iron rock (matte, brown-leaning) and slate strata
    'rdza': '#6C433B', 'rdza2': '#5B3A35', 'rdza3': '#7A5148', 'rdza_c': '#46302F',
    'lupek': '#5C6168', 'lupek2': '#4A4F57', 'lupek3': '#6E7076', 'polka': '#7C6A62',
    # roost hollows: dark throat, faint cold glow at the back
    'gardziel': '#2A2A33', 'dziupla': '#33506A', 'chlod': '#6FA6CC', 'guano': '#C2BCAC', 'guano2': '#A8A294',
    # floor
    'ziemia': '#5A4E4C', 'ziemia2': '#665753', 'ziemia3': '#4E4648', 'sciezka': '#7D6B61', 'sciezka2': '#8A776B',
    # dead trees, bats, fungus, mist
    'kora': '#4A413E', 'kora2': '#5E5350', 'nietoperz': '#2B2530', 'skrzydlo': '#3D3442',
    'grzyb': '#8E3CF5', 'grzyb2': '#6A2CC8', 'trzon': '#8E86A0', 'mgla': '#AEB9CC',
    # small things
    'kosc': '#D6CFBE', 'kosc2': '#BEB5A0', 'metal': '#26262B', 'ogien': '#FFB35C', 'glina': '#6A5A58', 'glina2': '#4C5260',
    'ziolo': '#4F5E45', 'swieca': '#CFC7B6', 'wegiel': '#2A2628',
}
EMIT = {'chlod': 0.42, 'dziupla': 0.08, 'grzyb': 0.95, 'grzyb2': 0.6, 'ogien': 4.0}
ALPHA = {'mgla': 0.13}
ROUGH = {'metal': 0.5}
METAL = {'metal': 0.5}
CTX = {'c_ground': '#4C4543', 'c_ground2': '#433F3F', 'c_road': '#6E6058', 'c_pine': '#24442F', 'c_pine2': '#203C2A',
       'c_pine3': '#2B4C35', 'c_trunk': '#3A302B', 'c_far': '#3A3E58', 'c_far2': '#2E3350', 'c_red': '#6A4238',
       'c_man': '#3C5478', 'c_man2': '#C8A88C', 'c_bat': '#1C1822', 'c_moon': '#DDE6F4'}
EMIT.update({'c_moon': 1.6})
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


def lantern(c, s=1.0):
    """An old hunter's lantern standing on a flat stone (the only warm light)."""
    x, y, z = c
    rock('lupek', (x, y, z + 0.25), (1.2, 1.0, 0.6), int(x * 7 + y * 3), 9)
    z += 1.35
    cyl('metal', (x, y, z + 0.5 * s), 0.6 * s, 0.45 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.34 * s, y + dy * 0.34 * s, z), (0.1 * s, 0.1 * s, 1.0 * s))
    box('metal', (x, y, z - 0.52 * s), (0.8 * s, 0.8 * s, 0.16 * s))
    LIGHTS.append(((x, y, z + 0.2), 420, (1.0, 0.66, 0.34)))


# ---------------------------------------------------------------- lofted rock: strata, roost hollows, guano
WALL = []        # triangles of the rock, for ray casts (tree roots, fungus, overhangs sit on the real face)
HOLLOWS = []


def tri(m, a, b, c, wall=False):
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    try:
        BMg.faces.new([BMg.verts.new(p) for p in (a, b, c)])
    except ValueError:
        return
    if wall:
        WALL.append((Vector(a), Vector(b), Vector(c)))


# two kinds of rock share one tilted set of layers: iron rock with thin slate seams, slate with iron seams
STRATA_R = [(-9, 'lupek2'), (5.0, 'rdza_c'), (9.5, 'rdza2'), (18.0, 'rdza'), (27.5, 'lupek'), (30.0, 'rdza2'), (38.0, 'rdza'),
            (48.0, 'rdza3'), (54.0, 'lupek2'), (57.0, 'rdza'), (64.0, 'rdza3')]
STRATA_S = [(-9, 'lupek2'), (9.5, 'lupek'), (18.0, 'rdza_c'), (20.5, 'lupek2'), (30.0, 'lupek'), (38.0, 'rdza2'), (42.0, 'lupek'),
            (50.0, 'lupek3')]


def rockmat(p, rr):
    """The layers run at one height (and one tilt) through every spire, so the whole cliff reads as one rock."""
    z = p.z + 0.09 * p.x - 0.06 * p.y + rr.uniform(-1.3, 1.3)
    m = 'lupek2'
    for z0, name in (STRATA_S if SLATE else STRATA_R):
        if z >= z0:
            m = name
    if rr.random() < 0.16:
        m = {'rdza': 'rdza2', 'rdza2': 'rdza_c', 'rdza3': 'rdza', 'lupek': 'lupek3', 'lupek2': 'lupek', 'rdza_c': 'rdza2'}.get(m, m)
    return m


SLATE = False


def bil(q, u, v):
    a, b, c, d = q
    return a * (1 - u) * (1 - v) + b * u * (1 - v) + c * u * v + d * (1 - u) * v


def hollow(q, m, rr, depth):
    """A roost hollow cut into the quad q: a hole with a dark throat and a faint cold glow at its back."""
    a, b, c, d = q
    n = ((b - a).cross(d - a) + (c - b).cross(a - b)).normalized()
    inw = (-n + Vector((0, 0, 0.12))).normalized()
    ru, rv = rr.uniform(0.27, 0.36), rr.uniform(0.28, 0.38)
    h = []
    for k in range(8):
        an = math.radians(-157.5 + 45 * k + rr.uniform(-9, 9))
        kk = rr.uniform(0.7, 1.2)
        h.append(bil(q, 0.5 + ru * kk * math.cos(an), 0.5 + rv * kk * math.sin(an) * (1.12 if math.sin(an) > 0 else 0.85)))
    # h0,h1 bottom-left corner .. ccw: corners a (bl), b (br), c (tr), d (tl)
    for i in range(4):
        k = [a, b, c, d]
        # corner i faces hole points 2i and 2i+1 (angles -157.5/-112.5 at the bottom left, and so on)
        tri(m, k[i], h[(2 * i + 1) % 8], h[2 * i], True)
        j = (i + 1) % 4
        tri(m, k[i], k[j], h[(2 * i + 1) % 8], True)
        tri(m, k[j], h[(2 * i + 2) % 8], h[(2 * i + 1) % 8], True)
    cen = sum(h, Vector()) / 8
    mid = [cen + (p - cen) * 0.86 + inw * depth * 0.45 for p in h]
    end = [cen + (p - cen) * 0.55 + inw * depth for p in h]
    for r0, r1, mm in ((h, mid, 'gardziel'), (mid, end, 'dziupla')):
        for k in range(8):
            j = (k + 1) % 8
            tri(mm, r0[k], r0[j], r1[j])
            tri(mm, r0[k], r1[j], r1[k])
    for k in range(1, 7):
        tri('chlod', end[0], end[k], end[k + 1])
    HOLLOWS.append((cen, n))


FOCUS = Vector((0, -10, 0))


def loft(rings, rr, holes=0.0, zmin=7.0, mat=None, top='polka', facing=0.25, cap=True, base=False):
    """Quads between point loops (ccw seen from the loft's far end); chosen quads become roost hollows with a guano
    streak running down the faces under them."""
    n = len(rings[0])
    done = set()
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            q = (rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j])
            cen = (q[0] + q[1] + q[2] + q[3]) / 4
            nor = (q[1] - q[0]).cross(q[3] - q[0])
            m = mat(cen, rr) if mat else rockmat(cen, rr)
            if holes and nor.length > 9 and cen.z > zmin and i < len(rings) - 2:
                nn = nor.normalized()
                w = min((q[1] - q[0]).length, (q[2] - q[3]).length)
                hh = min((q[3] - q[0]).length, (q[2] - q[1]).length)
                to = (FOCUS - cen)
                to.z = 0
                if w > 2.9 and hh > 2.9 and nn.z > -0.5 and nn.dot(to.normalized()) > facing and rr.random() < holes \
                        and (i, j - 1) not in done and (i - 1, j) not in done:
                    hollow(q, m, rr, min(3.4, 0.8 * min(w, hh)))
                    done.add((i, j))
                    guano_down(rings, i, j, rr)
                    continue
            if (q[0] - q[2]).length < (q[1] - q[3]).length:
                tri(m, q[0], q[1], q[2], True)
                tri(m, q[0], q[2], q[3], True)
            else:
                tri(m, q[0], q[1], q[3], True)
                tri(m, q[1], q[2], q[3], True)
    if cap:
        r = rings[-1]
        c = sum(r, Vector()) / n
        for j in range(n):
            tri(top, r[j], r[(j + 1) % n], c, True)
    if base:
        r = rings[0]
        c = sum(r, Vector()) / n
        for j in range(n):
            tri('lupek2', r[(j + 1) % n], r[j], c, True)


def guano_down(rings, i, j, rr):
    """Pale streaks from the hollow's lip down the column of faces under it."""
    global G
    n = len(rings[0])
    k = (j + 1) % n
    for s in range(rr.choice((1, 2, 2))):
        u = rr.uniform(0.34, 0.66)
        wd = rr.uniform(0.05, 0.1)
        i0 = max(0, i - rr.choice((1, 2, 2, 3)))
        m = rr.choice(('guano', 'guano', 'guano2'))
        prev = None
        steps = []
        for ii in range(i, i0 - 1, -1):
            q = (rings[ii][j], rings[ii][k], rings[ii + 1][k], rings[ii + 1][j])
            nn = (q[1] - q[0]).cross(q[3] - q[0])
            if nn.length < 0.01:
                continue
            nn.normalize()
            for v in ((0.2, 0.0) if ii == i else (1.0, 0.0)):
                steps.append((q, nn, v))
        keep, G2 = G, 'guano'
        G = G2
        for t, (q, nn, v) in enumerate(steps):
            f = wd * (1 - 0.75 * t / max(1, len(steps) - 1))
            a = bil(q, u - f, v) + nn * 0.14
            b = bil(q, u + f, v) + nn * 0.14
            if prev:
                tri(m, a, b, prev[1])
                tri(m, a, prev[1], prev[0])
            prev = (a, b)
        G = keep


def spire(cx, cy, rx, ry, h, seed, lean=(0.0, 0.0), rot=0.0, n=9, taper=0.38, tip='cut', holes=0.3, zmin=7.0, z0=-1.5, step=(4.0, 7.0), slate=False, crag=1.4):
    """A tall rock spire: vertical flutes kept over the whole height, horizontal shelves, a slanted or sharp top."""
    global SLATE
    SLATE = slate
    rr = random.Random(seed)
    side = [(1.14 if j % 2 else 0.86) * rr.uniform(0.9, 1.1) for j in range(n)]
    dang = [rr.uniform(-0.16, 0.16) for _ in range(n)]
    tilt = (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12))
    H = h - z0
    zs = [(z0, 0.0)]
    z = z0
    shelf = 0.0
    while z < h - step[1] * 0.8:
        z += rr.uniform(*step)
        if z > h - 2.5:
            break
        if rr.random() < 0.42 and z < h * 0.85:
            zs.append((z, shelf - 0.05))       # lip juts a little, then the shelf steps in
            shelf += rr.uniform(0.03, 0.065)
            zs.append((z + rr.uniform(0.5, 0.9), shelf))
            z = zs[-1][0]
        else:
            zs.append((z, shelf))
    if tip == 'sharp' and h - zs[-1][0] < 9:
        zs.pop()
    zs.append((h, shelf))
    rings = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i, (z, sh) in enumerate(zs):
        t = (z - z0) / H
        s = 1 - (1 - taper) * t ** 1.25 - sh * 0.8
        s += 0.24 * max(0.0, 1 - t * H / 9.0) ** 1.5
        last = i == len(zs) - 1
        if last:
            s = 0.12 if tip == 'sharp' else s * 0.82
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n + dang[j]
            k = s * side[j] * rr.uniform(0.95, 1.05)
            x, y = rx * k * math.cos(a), ry * k * math.sin(a)
            x, y = x * cr - y * sr, x * sr + y * cr
            zz = z + (tilt[0] * x + tilt[1] * y + rr.uniform(-0.35, 0.35)) * min(1.0, t * 5)
            if last and tip == 'cut':
                zz += (x * math.cos(seed) + y * math.sin(seed)) * min(1.1, 0.62 * (z - zs[-2][0]) / max(1.0, s * max(rx, ry)))
            if tip == 'cut' and i >= len(zs) - 2:
                zz += rr.uniform(-crag, crag) * (1.0 if last else 0.5)
            ring.append(Vector((cx + lean[0] * t ** 1.4 + x, cy + lean[1] * t ** 1.4 + y, zz)))
        rings.append(ring)
    loft(rings, rr, holes, zmin)
    SLATE = False
    return rings


def wall(cx, cy, rx, ry, h, seed, rot=0.0, holes=0.35, zmin=7.0, slate=False):
    """A broad cliff mass between the spires: steep, a ragged stepped crown."""
    spire(cx, cy, rx, ry, h, seed, (0, 0), rot, 13, 0.7, 'cut', holes, zmin, step=(5.0, 8.0), slate=slate, crag=3.6)


def bridge(pts, radii, seed, holes=0.0, n=9):
    """A natural stone arch: rings swept along pts [(x, y, z)], radii [(half depth, half height)]."""
    rr = random.Random(seed)
    P = [Vector(p) for p in pts]
    side = [(1.1 if j % 2 else 0.92) * rr.uniform(0.92, 1.08) for j in range(n)]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        v = Vector((0, 0, 1))
        u = v.cross(d).normalized()
        v = d.cross(u)
        rd, rh = radii[i]
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            k = side[j] * rr.uniform(0.92, 1.08)
            ring.append(p + u * (rd * k * math.cos(a)) + v * (rh * k * math.sin(a)) + d * rr.uniform(-0.7, 0.7))
        rings.append(ring)
    loft(rings, rr, holes, 0.0, cap=True, base=True)
    return rings


def mesa(outline, seed, z0=-1.2, batter=1.6, holes=0.0, zmin=5.0, fr=(0.0, 0.3, 0.62, 0.9, 1.0)):
    """Solid ground under a ledge: outline [(x, y, ztop)] ccw; the sides fall to z0 with shelves. No top (the walk)."""
    rr = random.Random(seed)
    n = len(outline)
    c = Vector((sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n, 0))
    rings = []
    for f in fr:
        ring = []
        for i, (x, y, zt) in enumerate(outline):
            a, b = outline[i - 1], outline[(i + 1) % n]
            t = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
            nrm = Vector((t.y, -t.x, 0))
            off = 0.0 if f == 1.0 else batter * (1 - f) * min(1.0, zt / 8.0) + rr.uniform(-0.15, 0.75) * min(1.0, zt / 6.0)
            z = z0 + (zt - z0) * f + (rr.uniform(-0.5, 0.5) if 0 < f < 0.95 else 0)
            ring.append(Vector((x, y, z)) + nrm * off)
        rings.append(ring)
    loft(rings, rr, holes, zmin, cap=False)
    return rings


WALK = []       # centre points of the ledge, checked at the end


def leg(path, w, seed, holes=0.0):
    """One leg of the switchback: a walkable strip along path [(x, y, z)] on solid rock."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    L, Rr = [], []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        d.z = 0
        d.normalize()
        nr = Vector((d.y, -d.x, 0))
        L.append(p - nr * (w / 2 + rr.uniform(-0.2, 0.5)))
        Rr.append(p + nr * (w / 2 + rr.uniform(-0.2, 0.5)))
    out = [tuple(p) for p in Rr] + [tuple(p) for p in reversed(L)]
    mesa(out, seed + 1, holes=holes)
    for i in range(len(P) - 1):
        m = ('sciezka', 'sciezka2')[i % 2]
        tri(m, L[i], Rr[i], Rr[i + 1], True)
        tri(m, L[i], Rr[i + 1], L[i + 1], True)
    WALK.extend(tuple(p) for p in path)
    return L, Rr


def flat_top(outline, m='sciezka'):
    c = Vector((sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline), outline[0][2]))
    for i in range(len(outline)):
        tri(m if i % 3 else 'sciezka2', Vector(outline[i]), Vector(outline[(i + 1) % len(outline)]), c, True)


# ---------------------------------------------------------------- the cliffs
def cliffs():
    global G
    G = 'iglice_n'       # north: the tallest spire and its shoulders, the high window
    spire(-13, 47, 13.5, 12, 72, 101, (3, 1), 0.3, 11, 0.4, 'cut', 0.42)
    spire(-25, 44, 8.5, 8, 50, 102, (-2, 1), 0.5, 9, 0.35, 'sharp', 0.4, slate=True)
    spire(-8, 36.5, 6.5, 5.5, 31, 103, (-1, 1), 0.2, 8, 0.35, 'cut', 0.4)
    spire(4.5, 46, 10, 7, 24, 104, (0, 0), 0.0, 9, 0.6, 'cut', 0.35)
    spire(24, 49, 11, 10.5, 60, 105, (-3, 0), 0.9, 10, 0.42, 'cut', 0.42)
    spire(15.5, 42, 6, 5.5, 33, 106, (1, 1), 0.4, 8, 0.32, 'sharp', 0.4, slate=True)
    spire(37, 47, 8.5, 8, 43, 107, (1, 0), 0.1, 9, 0.5, 'cut', 0.35)
    wall(-25, 47.5, 15, 8.5, 46, 151, 0.18, 0.42)
    wall(33, 50, 14, 8.5, 42, 152, -0.12, 0.4, slate=True)
    wall(5, 50, 15, 6, 27, 153, 0.05, 0.4)
    G = 'iglice_z'       # west
    wall(-51, 18, 8.5, 17, 39, 154, 0.12, 0.42)
    wall(-53, -14, 8, 17, 35, 155, -0.1, 0.42, slate=True)
    wall(-39, -37, 9, 7, 23, 156, 0.5, 0.35)
    spire(-39, 37, 10.5, 9.5, 57, 111, (-1, 2), 0.7, 10, 0.42, 'cut', 0.42, slate=True)
    spire(-47, 24, 9, 8.5, 40, 112, (-1, 0), 0.2, 9, 0.5, 'cut', 0.4)
    spire(-53, 8, 10, 12, 50, 113, (1, 1), 0.0, 10, 0.46, 'cut', 0.45)
    spire(-43, 10, 5.5, 6, 25, 114, (-1, 0), 0.3, 8, 0.4, 'cut', 0.3)
    spire(-52, -10, 9, 9, 34, 115, (0, -1), 0.8, 9, 0.45, 'cut', 0.4, slate=True)
    spire(-49, -27, 9.5, 9, 47, 116, (1, 0), 0.4, 9, 0.32, 'sharp', 0.42, slate=True)
    spire(-40, -22, 5, 5, 17, 117, (0, 0), 0.4, 8, 0.4, 'cut', 0.2)
    G = 'iglice_w'       # east, behind the switchback, and the south-east corner
    wall(63.5, 11, 7, 20, 40, 157, 0.0, 0.4, 24, slate=True)
    wall(61.5, -20, 7, 15, 34, 158, 0.12, 0.4, 20)
    wall(45, -42, 11, 7, 28, 159, 0.1, 0.35)
    spire(52, 42, 10.5, 10, 54, 121, (1, 0), 0.2, 10, 0.42, 'cut', 0.35)
    spire(63, 22, 7.5, 9, 46, 122, (0, 1), 0.0, 9, 0.36, 'sharp', 0.35, 24, slate=True)
    spire(65, 3, 8, 10, 58, 123, (-1, 0), 0.0, 10, 0.42, 'cut', 0.42, 24)
    spire(62, -17, 7.5, 9, 41, 124, (0, 0), 0.0, 9, 0.5, 'cut', 0.35, 20)
    spire(52, -39, 10, 9, 51, 125, (-1, 1), 0.6, 10, 0.42, 'cut', 0.42, slate=True)
    spire(41, -36, 5.5, 5, 22, 126, (0, 0), 0.1, 8, 0.4, 'cut', 0.2)
    G = 'brama'          # the gate arch over the way in
    spire(-28, -46, 9, 9, 55, 131, (2, 0), 0.5, 10, 0.42, 'cut', 0.35, 9)
    spire(-38, -41, 7, 7, 29, 132, (0, 0), 0.2, 8, 0.4, 'sharp', 0.35, slate=True)
    spire(29, -48, 9, 8.5, 40, 133, (-1, 0), 0.2, 9, 0.5, 'cut', 0.35, 9)
    spire(38.5, -46, 7, 6.5, 26, 134, (1, 0), 0.6, 8, 0.4, 'cut', 0.3, slate=True)
    bridge([(-29, -46, 19), (-26, -46, 27), (-20, -46, 32), (-12, -46.4, 35.5), (-3, -47, 36.5), (6, -47.4, 34.6), (14, -47.6, 31), (21, -47.8, 26.5), (26.5, -48, 21), (30, -48, 13)],
           [(2.5, 3), (5.4, 6.4), (5.8, 5.6), (5.0, 4.4), (4.6, 3.8), (4.6, 3.8), (5.0, 4.4), (5.6, 5.4), (5.0, 5.4), (2.5, 3)], 141)
    G = 'okno'           # the high bridge between the two tallest spires
    bridge([(-9, 47, 42), (-3, 47, 45.5), (4, 47.4, 47), (11, 47.8, 46), (18, 48.4, 42.5), (23, 48.8, 37)],
           [(5, 5.5), (4.2, 4.0), (3.7, 3.2), (3.7, 3.1), (4.2, 4.0), (3, 3.2)], 142, n=8)


def ledge():
    """The switchback: leg 1 north 0-9, landing, leg 2 south 9-18, landing, leg 3 north 18-27, the lookout."""
    global G
    G = 'polka'

    def lin_path(x0, y0, z0, x1, y1, z1, n, wob, rr):
        return [(x0 + (x1 - x0) * i / n + (rr.uniform(-wob, wob) if 0 < i < n else 0), y0 + (y1 - y0) * i / n, z0 + (z1 - z0) * i / n)
                for i in range(n + 1)]
    rr = random.Random(5)
    p3 = lin_path(52.8, -23.0, 18, 52.6, 21, 27, 7, 0.4, rr)
    p2 = lin_path(45.2, 20.5, 9, 45.2, -22.0, 18, 7, 0.4, rr)
    p1 = lin_path(35.5, -24.0, 0.15, 37.2, 19.5, 9, 7, 0.5, rr)
    leg(p3, 7.2, 210, 0.3)
    leg(p2, 7.2, 220, 0.45)
    leg(p1, 7.0, 230, 0.3)
    # landings
    n1 = [(33.0, 19.0, 9), (41, 18.4, 9), (49.5, 19.5, 9), (50.0, 28.5, 9), (42, 31.0, 9), (35.0, 29.0, 9), (32.4, 24.5, 9)]
    s1 = [(41.6, -21.5, 18), (40.8, -28.0, 18), (45.5, -31.5, 18), (52.5, -31.2, 18), (57.0, -27.5, 18), (57.2, -21.5, 18), (49, -21.0, 18)]
    for o, sd in ((n1, 241), (s1, 242)):
        mesa(o, sd, holes=0.3)
        flat_top(o)
    WALK.extend([(41, 24, 9), (49, -26, 18)])
    # the lookout: solid behind (x > 49), a slab jutting 14 studs over the first landing in front
    look = [(35.0, 23.5, 27), (38.5, 18.8, 27), (44.0, 20.6, 27), (49.0, 19.6, 27), (57.5, 20.5, 27), (58.0, 34.5, 27), (49.0, 37.0, 27), (40.0, 36.0, 27), (37.8, 31.0, 27)]
    back = [(50.0, 21.5, 24), (57.5, 20.5, 24), (58.0, 34.5, 24), (50.0, 37.0, 24)]
    mesa(back, 243, holes=0.0)
    rr = random.Random(244)
    rings = []
    cx, cy = 50.0, 28.0
    for z, k in ((21.4, 0.86), (22.6, 0.97), (25.2, 1.04), (27.0, 1.0)):
        rings.append([Vector((cx + (x - cx) * k * (rr.uniform(0.97, 1.03) if z < 27 else 1), cy + (y - cy) * k, z + (rr.uniform(-0.4, 0.4) if z < 27 else 0)))
                      for x, y, _ in look])
    loft(rings, rr, 0.0, cap=False, base=True)
    flat_top(look)
    WALK.extend([(48, 28, 27), (40, 26, 27)])
    # stones along the open edges (a readable rim, gaps left; low enough to look over)
    rr = random.Random(77)
    G = 'krawedz'
    def rim(a, b, k, z0, z1):
        for i in range(k):
            t = (i + rr.uniform(0.2, 0.8)) / k
            x, y, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z0 + (z1 - z0) * t
            s = rr.uniform(0.5, 1.0)
            rock(rr.choice(('lupek', 'rdza2', 'lupek3', 'rdza')), (x, y, z + s * 0.3), (s, s * rr.uniform(0.8, 1.3), s * rr.uniform(0.55, 0.85)), rr.randrange(9999), 11, 0.4)
    rim((32.5, -14), (34.1, 18), 7, 2.0, 8.7)
    rim((42.0, 16), (42.0, -20), 9, 10, 17.6)
    rim((49.6, -19), (49.4, 17), 8, 18.8, 26.2)
    rim((41.4, -23), (41.4, -28), 2, 18, 18)
    rim((33.2, 20), (33.0, 27), 3, 9, 9)
    rim((36.6, 23), (36.8, 29.5), 4, 27, 27)
    rim((38, 21.4), (47, 20.0), 4, 27, 27)
    lantern((41.2, 27.5, 9))
    lantern((55.0, -28.6, 18))
    lantern((38.4, 31.0, 27), 1.1)
    lantern((31.0, -25.5, 0.1))


BVH = None


def cast(o, d, far=200):
    h = BVH.ray_cast(Vector(o), Vector(d).normalized(), far)
    return (h[0], h[1]) if h[0] is not None else (None, None)


def face(ang, z, o=(0, -8)):
    """The rock face seen from the bowl's middle at the angle (degrees) and height z: point, outward normal."""
    a = math.radians(ang)
    p, n = cast((o[0], o[1], z), (math.cos(a), math.sin(a), 0))
    if p is None:
        return None, None
    v = Vector((math.cos(a), math.sin(a), 0))
    if n.dot(v) > 0:
        n = -n
    return p, n


# ---------------------------------------------------------------- floor of the bowl
def floor_z(x, y):
    r = math.hypot(x / 1.02, (y + 4) / 1.0)
    if abs(x) < 15 and y < -14:
        r = min(r, 26)
    t = min(1.0, max(0.0, (r - 27) / 13))
    k = 1.0
    if x > 22 and y < -10:      # the foot of the ledge stays level with the bowl
        k = 0.15
    return 0.1 + 2.6 * t * t * (3 - 2 * t) * k


def floor():
    global G
    G = 'niecka'
    rr = random.Random(31)
    n = 36
    radii = [6, 13, 20, 27, 32, 37, 43]
    rings = []
    for r in radii:
        ring = []
        for j in range(n):
            a = 2 * math.pi * (j + rr.uniform(-0.2, 0.2)) / n
            q = r * (1 + (rr.uniform(-0.04, 0.04) if r > 20 else 0))
            x, y = q * math.cos(a), -4 + q * math.sin(a)
            z = floor_z(x, y) + (rr.uniform(-0.2, 0.35) if r > 30 and not (abs(x) < 15 and y < 0) and not (x > 22 and y < 0) else 0)
            ring.append(Vector((x, y, z)))
        rings.append(ring)
    rings.append([Vector((p.x * 1.06, -4 + (p.y + 4) * 1.06, -0.9)) for p in rings[-1]])

    def fm(p):
        k = math.sin(p.x * 0.21 + 1.3) * math.cos(p.y * 0.17 - 0.4) + rr.uniform(-0.35, 0.35)
        return 'ziemia2' if k > 0.35 else 'ziemia3' if k < -0.35 else 'ziemia'
    c = Vector((0, -4, 0.1))
    for j in range(n):
        tri(fm(rings[0][j]), c, rings[0][j], rings[0][(j + 1) % n])
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b, d, e = rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % n], rings[i][(j + 1) % n]
            tri(fm((a + b + d) / 3), a, b, d)
            tri(fm((a + d + e) / 3), a, d, e)
    # the trodden way from the gate, fading in the bowl, a branch to the foot of the ledge
    def way(pts, w0, w1, z):
        L, Rr = [], []
        P = [Vector((x, y, z if i else min(z, 0.03 if y < -60 else z))) for i, (x, y) in enumerate(pts)]
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            nr = Vector((d.y, -d.x, 0))
            w = w0 + (w1 - w0) * i / (len(P) - 1)
            L.append(p - nr * w * rr.uniform(0.85, 1.15))
            Rr.append(p + nr * w * rr.uniform(0.85, 1.15))
        for i in range(len(P) - 1):
            m = ('sciezka', 'sciezka2')[i % 2]
            tri(m, L[i], Rr[i], Rr[i + 1])
            tri(m, L[i], Rr[i + 1], L[i + 1])
    way([(0, -64), (0.5, -57), (-0.6, -50), (0.4, -43), (0, -36), (-1, -29), (-1, -23)], 5.0, 3.4, 0.17)
    way([(1, -37), (8, -34), (16, -31), (24, -28), (30, -26), (35.5, -23.5)], 2.6, 3.0, 0.2)


# ---------------------------------------------------------------- overhangs, stalactites, bats
def stalactite(p, L, r, rr, m=None):
    p = Vector(p)
    pts = []
    for i in range(5):
        a = 2 * math.pi * i / 5 + rr.uniform(-0.3, 0.3)
        pts.append((p.x + r * math.cos(a), p.y + r * math.sin(a), p.z + 0.8))
        pts.append((p.x + 0.6 * r * math.cos(a), p.y + 0.6 * r * math.sin(a), p.z - L * 0.4))
    pts.append((p.x + rr.uniform(-0.1, 0.1), p.y, p.z - L))
    hull(m or rr.choice(('rdza2', 'lupek', 'polka')), pts)


def bat(p, rz, s=1.0):
    """A sleeping bat: feet on the rock, wings folded round the body, clinging straight to the stone (p = the ceiling)."""
    with place(p, rz=rz):
        hull('nietoperz', [(x * s, y * s, z * s) for x, y, z in
                           ((-0.35, 0, 0.25), (0.35, 0, 0.25), (0, 0.3, 0.2), (0, -0.3, 0.2), (-0.7, 0.05, -1.3), (0.7, 0.05, -1.3),
                            (0, 0.55, -1.4), (0, -0.55, -1.5), (-0.3, 0, -2.5), (0.3, 0, -2.5), (0, -0.3, -2.4), (0, 0.3, -2.4))])
        for sx in (-1, 1):
            hull('skrzydlo', [(x * s, y * s, z * s) for x, y, z in
                              ((sx * 0.25, -0.35, 0.2), (sx * 0.55, 0.3, 0.1), (sx * 1.0, -0.15, -1.1), (sx * 0.12, -0.72, -1.3),
                               (sx * 0.75, 0.4, -1.4), (sx * 0.45, -0.3, -2.5), (sx * 0.95, 0.15, -1.9))])
        hull('nietoperz', [(x * s, y * s, z * s) for x, y, z in
                           ((-0.36, -0.2, -2.4), (0.36, -0.2, -2.4), (-0.3, 0.3, -2.4), (0.3, 0.3, -2.4), (-0.3, -0.3, -2.95), (0.3, -0.3, -2.95),
                            (0, 0.2, -3.05), (0, -0.62, -2.75))])
        for sx in (-1, 1):
            hull('skrzydlo', [(sx * 0.14 * s, 0, -2.85 * s), (sx * 0.4 * s, 0, -2.7 * s), (sx * 0.3 * s, 0.15 * s, -2.8 * s), (sx * 0.42 * s, 0, -3.5 * s)])


def overhang(ang, z, w, jut, seed, bats=2, stal=6):
    """A roof slab breaking out of the face, stalactites and sleeping bats under it."""
    global G
    p, n = face(ang, z)
    if p is None:
        return
    rr = random.Random(seed)
    n = Vector((n.x, n.y, 0)).normalized()
    t = Vector((-n.y, n.x, 0))
    G = 'nawisy'
    rings = []
    jag = [rr.uniform(0.72, 1.0) for _ in range(7)]
    jag[rr.choice((2, 3, 4))] = 0.6
    for dz, jj, ww in ((-2.2, 0.72, 0.9), (-1.2, 0.95, 0.98), (1.4, 1.0, 1.0), (3.6, 0.7, 0.9), (7.0, 0.15, 0.62)):
        ring = []
        for iu, (u, v) in enumerate(((-1, -0.55), (-1, 0.7), (-0.5, 1.0), (-0.05, 1.0), (0.45, 1.0), (1, 0.75), (1, -0.55))):
            ring.append(p + t * (u * w / 2 * ww * rr.uniform(0.92, 1.06)) + n * (jut * (v * jj * jag[iu] if v > 0 else v)) + Vector((0, 0, dz + rr.uniform(-0.3, 0.3) + 1.3 * u)))
        rings.append(ring)
    # ccw from above: the order above runs t- to t+ over the front, which is cw for this frame
    rings = [list(reversed(r)) for r in rings]
    loft(rings, rr, 0.0, cap=True, base=True)
    # under it (its lower face climbs towards the front edge)
    spots = []
    for k in range(stal + bats):
        u = -0.8 + 1.6 * (k + 0.5) / (stal + bats)
        v = rr.uniform(0.2, 0.5)
        spots.append(p + t * (u * w / 2) + n * (jut * v))
    order = list(range(len(spots)))
    rr.shuffle(order)
    bv = BVHTree.FromPolygons([q for r in rings for q in r],
                              [[i * 7 + j, i * 7 + (j + 1) % 7, (i + 1) * 7 + (j + 1) % 7, (i + 1) * 7 + j] for i in range(4) for j in range(7)] + [list(range(7))])
    for q, k in enumerate(order):
        s = spots[k]
        h = bv.ray_cast(Vector((s.x, s.y, z - 12)), Vector((0, 0, 1)), 30)
        if h[0] is None:
            continue
        if q < bats:
            G = 'nietoperze'
            bat(h[0], math.atan2(n.y, n.x) + math.pi / 2 + rr.uniform(-0.4, 0.4), rr.uniform(0.95, 1.2))
        else:
            G = 'stalaktyty'
            stalactite(h[0], rr.uniform(1.8, 4.6), rr.uniform(0.4, 0.75), rr)


def under(x, y, z):
    """The first rock above the point."""
    p, _ = cast((x, y, z), (0, 0, 1), 60)
    return p


def roofs():
    global G
    for a, z, w, j, s, b, st in ((172, 25, 19, 8.5, 1, 3, 7), (133, 30, 15, 7, 2, 2, 6), (96, 17, 13, 6.5, 3, 2, 5), (207, 19, 13, 6, 4, 1, 5),
                                 (62, 29, 12, 6, 5, 1, 5), (152, 13, 12, 5.5, 6, 1, 5)):
        overhang(a, z, w, j, 300 + s, b, st)
    rr = random.Random(41)
    # under the gate arch, high over the walkers' heads
    for k, x in enumerate((-15.5, -12.0, -8.5, -5.5, -1.5, 2.5, 5.5, 9.5, 12.5, 15)):
        y = -47 + rr.uniform(-2.2, 2.2)
        p = under(x, y, 12)
        if p is None:
            continue
        if k in (3, 6):
            G = 'nietoperze'
            bat(p, rr.uniform(0, 6.2), 1.15)
        else:
            G = 'stalaktyty'
            stalactite(p, rr.uniform(1.6, 3.4), rr.uniform(0.4, 0.8), rr)
    # under the lookout's slab, over the first landing (its clearance stays 8+)
    for k, (x, y) in enumerate(((39, 23), (41, 30.5), (44, 23.5), (43.5, 32), (39.5, 27.5), (47, 29))):
        p = under(x, y, 13)
        if p is None:
            continue
        if k in (2, 4):
            G = 'nietoperze'
            bat(p, 0.6 + k, 1.0)
        else:
            G = 'stalaktyty'
            stalactite(p, rr.uniform(1.2, 2.6), rr.uniform(0.35, 0.6), rr)


# ---------------------------------------------------------------- dead trees, fungus, scree, bones, mist, the witch's nook
def dead_tree(base, d, h, seed, r0=0.9):
    """A dead twisted tree gripping the rock: a wandering trunk that turns up to the light, crooked upward branches."""
    rr = random.Random(seed)
    p = Vector(base)
    d = Vector(d).normalized()
    p0 = p - d * 1.2
    segs = 6
    r = r0
    swirl = rr.uniform(0, 6.28)
    for i in range(segs):
        L = h / segs * rr.uniform(0.85, 1.15)
        q = p0 + d * L
        r2 = r * 0.8
        limb('kora' if i % 2 else 'kora2', p0, q, r, r2, 5)
        if i >= 1:
            for b in range(1 if i < 4 else 2):
                a = swirl + i * 2.4 + b * 2.9
                bd = (d * 0.5 + Vector((math.cos(a), math.sin(a), rr.uniform(0.15, 0.6)))).normalized()
                bp, br = q, r2 * 0.62
                BL = h * rr.uniform(0.13, 0.2)
                for s in range(3):
                    bq = bp + bd * BL
                    limb('kora2' if s % 2 else 'kora', bp, bq, br, br * 0.55 if s < 2 else 0.0, 4)
                    if s == 1:
                        a2 = a + rr.choice((-1, 1)) * 1.1
                        limb('kora', bq, bq + Vector((math.cos(a2), math.sin(a2), 0.9)).normalized() * BL * 0.8, br * 0.45, 0.0, 4)
                    bp, br = bq, br * 0.55
                    bd = (bd + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), rr.uniform(0.1, 0.75)))).normalized()
                    BL *= 0.85
        p0, r = q, r2
        d = (d * 0.8 + Vector((math.cos(swirl + i * 1.7) * 0.42, math.sin(swirl + i * 1.7) * 0.42, 0.55))).normalized()
    for k in range(5):       # roots over the rock
        a = k * 1.26 + rr.uniform(-0.3, 0.3)
        e = Vector(base) + Vector((math.cos(a) * r0 * 3.0, math.sin(a) * r0 * 3.0, -r0 * rr.uniform(0.8, 1.8)))
        limb('kora', Vector(base) + Vector((0, 0, r0 * 0.5)), e, r0 * 0.5, r0 * 0.12, 4)


def drop(x, y, z=120):
    p, _ = cast((x, y, z), (0, 0, -1), 200)
    return p


def trees():
    global G
    G = 'drzewa'
    # out of cracks in the faces: angle, height, length
    for a, z, h, s in ((158, 33, 11, 1), (118, 21, 10, 2), (190, 11, 9, 3), (222, 24, 9, 5)):
        p, n = face(a, z)
        if p is not None:
            dead_tree(p, Vector((n.x, n.y, 0.55)), h, 400 + s, 0.75)
    # on shoulders and by the way
    for x, y, h, s, r in ((-40.5, -21.5, 13, 6, 0.95), (4.5, 45, 13, 7, 0.95), (55, 31.5, 12, 8, 0.9), (-21, -57, 14, 9, 1.05), (41, -35.5, 10, 10, 0.8)):
        p = drop(x, y)
        dead_tree(p if p is not None else (x, y, 0), (0.1, 0.05, 1), h, 400 + s, r)


def cap_shelf(p, n, s, m, rr):
    """A shelf fungus: a half disc out of the wall."""
    n = Vector((n.x, n.y, 0)).normalized()
    t = Vector((-n.y, n.x, 0))
    pts = []
    for i in range(6):
        a = math.pi * i / 5
        pts.append(p + t * (math.cos(a) * s) + n * (math.sin(a) * s * 0.95) + Vector((0, 0, 0.0)))
        pts.append(p + t * (math.cos(a) * s * 0.6) + n * (math.sin(a) * s * 0.55) + Vector((0, 0, s * 0.38)))
    pts += [p - n * 0.5 + t * s * 0.6 - Vector((0, 0, s * 0.3)), p - n * 0.5 - t * s * 0.6 - Vector((0, 0, s * 0.3))]
    hull(m, pts)


def mushroom(x, y, z, s, rr):
    lx, ly = rr.uniform(-0.25, 0.25) * s, rr.uniform(-0.25, 0.25) * s
    limb('trzon', (x, y, z - 0.3), (x + lx, y + ly, z + s * 1.5), 0.2 * s, 0.13 * s, 5)
    cyl(rr.choice(('grzyb', 'grzyb', 'grzyb2')), (x + lx, y + ly, z + s * 1.35), 0.8 * s, 0.6 * s, 6, 0.22 * s, (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), 0))


def fungus():
    global G
    G = 'grzyby'
    rr = random.Random(61)
    # cascades of shelf fungus up the cracks
    for a, z0, k, s in ((165, 3.5, 7, 1.7), (183, 5, 6, 1.4), (124, 4, 7, 1.6), (103, 3.2, 5, 1.3), (143, 6, 6, 1.5), (213, 4, 6, 1.5), (84, 5, 6, 1.4),
                        (68, 4.5, 5, 1.3), (238, 5, 6, 1.4), (307, 6, 5, 1.4)):
        first = None
        for i in range(k):
            p, n = face(a + rr.uniform(-3.6, 3.6), z0 + i * rr.uniform(1.0, 1.5))
            if p is None or abs(n.z) > 0.75:
                continue
            cap_shelf(p, n, s * rr.uniform(0.55, 1.1) * (1 - 0.07 * i), rr.choice(('grzyb', 'grzyb', 'grzyb2')), rr)
            first = first or (p + n * 2.0)
        if first is not None:
            LIGHTS.append((tuple(first + Vector((0, 0, 1.5))), 200, (0.5, 0.2, 1.0)))
    # clusters on the ground at the foot
    for a, k in ((172, 5), (140, 5), (110, 4), (90, 5), (202, 4), (228, 4), (60, 3)):
        p, n = face(a, 3.6)
        if p is None:
            continue
        c = p + Vector((n.x, n.y, 0)).normalized() * 2.6
        for i in range(k):
            x, y = c.x + rr.uniform(-2.2, 2.2), c.y + rr.uniform(-2.0, 2.0)
            mushroom(x, y, floor_z(x, y), rr.uniform(0.6, 1.7), rr)
    # outside, on both feet of the gate
    for x, y in ((-18.5, -51.5), (-17.2, -50.6), (-19.4, -53.4), (19.6, -54.4), (20.8, -55.6)):
        mushroom(x, y, 0.0, rr.uniform(0.8, 1.5), rr)
    LIGHTS.append(((-17.5, -53, 2.4), 130, (0.5, 0.2, 1.0)))


def scree():
    global G
    G = 'piarg'
    rr = random.Random(71)
    for k in range(46):
        a = rr.uniform(45, 262)
        p, n = face(a, 3.4)
        if p is None:
            continue
        s = rr.choice((0.8, 1.1, 1.5, 1.9, 2.6))
        q = p + Vector((n.x, n.y, 0)).normalized() * rr.uniform(0.6, 5.0)
        if math.hypot(q.x, q.y + 6) < 25:
            continue
        z = floor_z(q.x, q.y)
        rock(rr.choice(('rdza', 'rdza2', 'lupek', 'rdza3', 'lupek2')), (q.x, q.y, z + s * 0.3), (s, s * rr.uniform(0.7, 1.1), s * rr.uniform(0.6, 0.95)), 700 + k, 10)
    # boulders outside, along the way in and round the back
    for x, y, s in ((-15, -60, 2.6), (15.5, -61, 2.2), (-41, -53, 3.4), (44, -52, 3.2), (-62, -20, 3.4), (-64, 2, 2.6), (-57, 28, 3.6), (-34, 53, 3.0), (6, 58, 3.4),
                    (38, 57, 3.2), (64, 38, 3.0), (72, -8, 2.6), (62, -34, 3.4), (-20.5, -36, 1.8), (21.5, -39, 1.6)):
        rock(rr.choice(('rdza', 'rdza2', 'lupek')), (x, y, s * 0.35), (s, s * 0.85, s * 0.85), rr.randrange(9999), 11)


def bones():
    """Old, clean, small bones under the roosts."""
    global G
    G = 'kosci'
    rr = random.Random(81)
    for x, y, k in ((-29, 7, 7), (-14, 25, 6), (17, 26, 5)):
        z = floor_z(x, y)
        for i in range(k):
            a = rr.uniform(0, 6.28)
            px, py = x + rr.uniform(-2.4, 2.4), y + rr.uniform(-2.0, 2.0)
            L = rr.uniform(0.8, 1.9)
            zz = floor_z(px, py) + 0.12
            limb('kosc' if i % 2 else 'kosc2', (px, py, zz), (px + L * math.cos(a), py + L * math.sin(a), zz + 0.1), 0.13, 0.1, 5)
        with place((x + 0.6, y - 0.6, z), rz=rr.uniform(0, 6)):
            hull('kosc', [(-0.4, 0.4, 0), (0.4, 0.4, 0), (-0.45, 0.2, 0.75), (0.45, 0.2, 0.75), (-0.4, -0.3, 0.05), (0.4, -0.3, 0.05), (-0.18, -1.2, 0.05), (0.18, -1.2, 0.05),
                          (-0.15, -1.1, 0.32), (0.15, -1.1, 0.32), (-0.35, -0.3, 0.7), (0.35, -0.3, 0.7)])
            for sx in (-1, 1):
                box('gardziel', (sx * 0.3, -0.45, 0.45), (0.2, 0.2, 0.22))


def nook():
    """The marsh witch's corner under the north-west wall: a flat stone with jars and candles, a cold pot, herbs."""
    global G
    G = 'zakatek'
    x, y = -25.5, 19.5
    z = floor_z(x, y)
    with place((x, y, z), rz=0.75):
        rock('lupek', (0, 0, 0.5), (2.9, 1.7, 1.1), 5, 12)
        top = 1.45
        box('lupek3', (0, 0, top - 0.12), (4.0, 2.0, 0.4), (0.02, -0.03, 0.05))
        for px, py, s, m in ((-1.4, 0.3, 0.55, 'glina'), (-0.7, 0.55, 0.42, 'glina2'), (1.4, 0.35, 0.62, 'glina2')):
            cyl(m, (px, py, top), 0.55 * s, 0.7 * s, 7, 0.95 * s)
            cyl(m, (px, py, top + 0.7 * s), 0.95 * s, 0.7 * s, 7, 0.45 * s)
            cyl('metal', (px, py, top + 1.4 * s), 0.5 * s, 0.2 * s, 7)
        for px, py, h in ((0.3, 0.4, 0.8), (0.65, 0.1, 0.55), (0.1, -0.1, 0.45)):
            cyl('swieca', (px, py, top), 0.16, h, 6)
            cyl('grzyb', (px, py, top + h), 0.13, 0.42, 5, 0.0)
        for i in range(5):
            beam('ziolo', (-1.2 + i * 0.12, -0.5, top + 0.08), (0.2 + i * 0.1, -0.75 + i * 0.06, top + 0.12), 0.1)
        # a cold pot on three stones
        for i in range(3):
            a = i * 2.1
            rock('lupek2', (4.0 + 0.8 * math.cos(a), -0.6 + 0.8 * math.sin(a), 0.2), (0.55, 0.5, 0.45), 20 + i, 8)
        cyl('metal', (4.0, -0.6, 0.55), 0.75, 0.7, 8, 1.2)
        cyl('metal', (4.0, -0.6, 1.25), 1.2, 0.6, 8, 0.95)
        cyl('wegiel', (4.0, -0.6, 1.86), 0.85, 0.05, 8)
    LIGHTS.append(((x + 0.4, y - 0.6, z + 3.4), 140, (0.6, 0.35, 1.0)))


def mist():
    """Thin banks of mist at the foot of the walls (transparent, no collision)."""
    global G
    G = 'mgla'
    rr = random.Random(91)
    for a, L in ((172, 9), (150, 8), (128, 9), (104, 9), (82, 8), (200, 8), (226, 7)):
        p, n = face(a, 3.6)
        if p is None:
            continue
        c = p + Vector((n.x, n.y, 0)).normalized() * 4.2
        t = math.atan2(n.y, n.x) + math.pi / 2
        for k in range(3):
            q = c + Vector((rr.uniform(-3, 3), rr.uniform(-3, 3), 0))
            blob('mgla', (q.x, q.y, floor_z(q.x, q.y) + 0.5 + 0.5 * k), (L * rr.uniform(0.7, 1.1) * (1 - 0.2 * k), 3.6 * (1 - 0.2 * k), 0.7), 900 + k + int(a), 18, (0, 0, t))


def glows():
    """Faint cold lights in the biggest groups of hollows."""
    used = []
    for c, n in sorted(HOLLOWS, key=lambda h: -h[0].z):
        if len(used) >= 9 or any((c - u).length < 17 for u in used):
            continue
        used.append(c)
        LIGHTS.append((tuple(c + n * 1.6), 150, (0.45, 0.72, 1.0)))


# ---------------------------------------------------------------- render-only context
FIGS = [(-3.0, -27.0, 0.2, 0.1), (44.8, -2.0, 1.5, 13.75), (41.5, 27.0, 1.9, 27.0), (6, 8, 2.6, 0.1)]


def pine(x, y, h, m):
    cyl('c_trunk', (x, y, -1), h * 0.035, h * 0.25, 5)
    for k in range(4):
        cyl(m, (x, y, h * (0.14 + 0.2 * k)), h * (0.2 - 0.04 * k), h * 0.32, 7, 0.0, (0, 0, x + k))


def fly_bat(c, s, rz, flap):
    with place(c, rz=rz):
        hull('c_bat', [(0, -1 * s, 0), (0, 1 * s, 0), (0.4 * s, 0, 0), (-0.4 * s, 0, 0), (0, 0, 0.4 * s), (0, 0, -0.3 * s)])
        for sx in (-1, 1):
            hull('c_bat', [(sx * 0.2 * s, -0.7 * s, 0), (sx * 0.2 * s, 0.6 * s, 0), (sx * 2.0 * s, -0.8 * s, flap * s), (sx * 2.0 * s, 0.5 * s, flap * s), (sx * 1.9 * s, 0, flap * s + 0.1)])
            hull('c_bat', [(sx * 2.0 * s, -0.8 * s, flap * s), (sx * 2.0 * s, 0.5 * s, flap * s), (sx * 1.9 * s, 0, flap * s + 0.1), (sx * 4.0 * s, 0.6 * s, flap * 0.4 * s)])


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    poly('c_ground', [(-900, -900, -0.06), (900, -900, -0.06), (900, 900, -0.06), (-900, 900, -0.06)])
    for k in range(26):
        a, d = rr.uniform(0, 6.28), rr.uniform(75, 200)
        cyl('c_ground2', (math.cos(a) * d, math.sin(a) * d, -0.4), rr.uniform(8, 22), 0.36 + 0.0012 * k, 9, rr.uniform(6, 18))
    pts = [(0, -62), (-2, -76), (-8, -92), (-18, -110), (-30, -130)]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        poly('c_road', [(x0 - 5, y0, 0.0), (x0 + 5, y0, 0.0), (x1 + 5, y1, 0.0), (x1 - 5, y1, 0.0)])
    poly('c_road', [(-400, -128, 0.01), (-400, -142, 0.01), (400, -142, 0.01), (400, -128, 0.01)])
    k = 0
    while k < 150:
        a, d = rr.uniform(0, 6.28), rr.uniform(88, 330)
        x, y = math.cos(a) * d, math.sin(a) * d
        k += 1
        if y < -58 and (abs(x) < 46 or d < 150):
            continue
        pine(x, y, rr.uniform(22, 40), ('c_pine', 'c_pine2', 'c_pine3')[k % 3])
    for k in range(22):
        x = -1500 + k * 145
        cyl('c_far' if k % 2 else 'c_far2', (x, 1150 + rr.uniform(-120, 120), -5), rr.uniform(120, 230), rr.uniform(90, 230), 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_far2', (1200 + rr.uniform(-100, 100), x, -5), rr.uniform(120, 230), rr.uniform(90, 200), 5, 0.0, (0, 0, rr.uniform(0, 3)))
    for fx, fy, frz, fz in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.95, -0.05, -0.45, 0.45, 0, 2.0)
            boxr('c_man', 0.05, 0.95, -0.45, 0.45, 0, 2.0)
            boxr('c_man', -0.95, 0.95, -0.48, 0.48, 2.0, 3.9)
            for sx in (-1, 1):
                box('c_man', (sx * 1.35, 0, 2.95), (0.7, 0.8, 1.9))
            box('c_man2', (0, 0, 4.45), (1.0, 1.0, 1.05))
    for x, y, z, s, rz, f in ((-14, 0, 44, 1.0, 0.5, 0.9), (6, 12, 52, 0.9, 1.2, -0.5), (18, -8, 38, 1.0, -0.6, 0.8), (-30, 14, 58, 0.8, 2.0, 0.4), (30, 30, 66, 0.8, 0.2, 0.9),
                              (-4, 24, 34, 1.0, 0.9, 0.7), (-46, -4, 60, 0.8, 1.5, -0.4), (8, -20, 47, 0.9, 2.6, 0.8)):
        fly_bat((x, y, z), s, rz, f)


# ---------------------------------------------------------------- materials, objects, export, render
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
    if name in ALPHA:
        p.inputs['Alpha'].default_value = ALPHA[name]
        m.surface_render_method = 'BLENDED'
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
    name = ('klify_' if g != 'ctx' else 'ctx_') + g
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
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp.color_ramp
    stops = [(0.0, '#B9826C'), (0.05, '#8A6C7C'), (0.16, '#525474'), (0.4, '#2B2F50'), (1.0, '#15182E')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.95'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.5
    sun.data.color = (1.0, 0.74, 0.58)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(58), 0, math.radians(-42)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.2
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-72.0, -122.0, 36.0), (2.0, -4.0, 27.0), 25, 'PERSP'),      # (1) 3/4 from the south-west
        ((-6.0, -150.0, 118.0), (3.0, -4.0, 12.0), 27, 'PERSP'),      # (2) game camera from above: the bowl, the ledge
        ((-12.0, -17.0, 13.0), (38.0, 12.0, 15.0), 20, 'PERSP'),      # (3) in the bowl: the switchback and the lookout
        ((-7.0, -90.0, 5.4), (0.0, -10.0, 23.0), 19, 'PERSP'),        # (4) player eye on the way in, under the arch
        ((0.0, 0.0, 320.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down (check only)
        ((14.0, -22.0, 7.0), (-30.0, 22.0, 20.0), 18, 'PERSP'),       # (6) the west wall (check only)
        ((47.0, 27.0, 32.5), (-20.0, -4.0, 14.0), 17, 'PERSP'),       # (7) from the lookout (check only)
        ((95.0, 120.0, 50.0), (0.0, 0.0, 20.0), 25, 'PERSP'),         # (8) the back (check only)
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 230.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(OUT if i < 5 else '/tmp/kn', '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def check():
    """The walk: the ledge at its heights with 7+ studs of headroom, the plaza and the way through the gate free."""
    allp, polys = [], []
    for g, ms in BM.items():
        if g in ('mgla', 'niecka'):
            continue
        for b in ms.values():
            b.verts.index_update()
            k = len(allp)
            allp += [v.co.copy() for v in b.verts]
            polys += [[k + v.index for v in f.verts] for f in b.faces]
    bv = BVHTree.FromPolygons(allp, polys)
    for x, y, z in WALK:
        up = bv.ray_cast(Vector((x, y, z + 1.0)), Vector((0, 0, 1)), 60)
        dn = bv.ray_cast(Vector((x, y, z + 1.0)), Vector((0, 0, -1)), 60)
        room = up[3] if up[0] is not None else 99
        gz = dn[0].z if dn[0] is not None else None
        if room < 7 or gz is None or abs(gz - z) > 0.4:
            print('  WALK?', (round(x, 1), round(y, 1), z), 'ground', gz, 'room', round(room, 1))
    bad = 0
    for i in range(-24, 25):
        for j in range(-34, 21):
            if math.hypot(i, j + 6) < 24 and bv.ray_cast(Vector((i, j, 60)), Vector((0, 0, -1)), 59.9)[0] is not None:
                bad += 1
                hit = (i, j)
    print('PLAZA obstacles (r 24 round (0, -6)):', bad, hit if bad else '')
    low = 99
    for i in range(-13, 14):
        for j in range(-70, -24):
            h = bv.ray_cast(Vector((i, j, -0.5)), Vector((0, 0, 1)), 60)
            if h[0] is not None:
                low = min(low, h[0].z)
    print('GATE x -13..13: lowest rock overhead', round(low, 1))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global BVH
    cliffs()
    ledge()
    BVH = BVHTree.FromPolygons([p for w in WALL for p in w], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(WALL))])
    print('HOLLOWS', len(HOLLOWS))
    floor()
    roofs()
    trees()
    fungus()
    scree()
    bones()
    nook()
    mist()
    glows()
    check()
    sc = bpy.context.scene
    model = bpy.data.collections.new('klify_nietoperzy')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(OUT, VER + '.glb')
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
