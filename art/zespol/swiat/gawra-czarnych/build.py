"""Gawra Czarnych Niedźwiedzi v02 (swiat.gawra-czarnych): the Black Bears' Hollow of Mroczny Bór (duskwood_bearhollow,
lvl 21-27), the home of the black bears at the dead end of the gorge. (v01: this file at commit ca7a1ab3.)

A deep forest gully (floor 0, banks 15 studs, open to the front, -Y). On its floor lies a colossal fallen tree, hollow from
end to end: its torn root end is the main den's mouth towards the plaza, a side door opens to the brook. Beside it the raided
bee tree. On the right a spring falls down the bedded rock into a pool and runs to the fishing pool with its picked fish. At
the back, in line with the way in, the Elite's lair: an open mouth of rock under the oldest tree, wild combs under its brow.
Two dens under living giants (left at the floor, right on a ledge at 8), earth ramps right (0 -> 8 -> 15 -> 21 -> 23, over the
lair) and left (0 -> 11 -> 20, the lookout; a fallen stem leads onto the trunk's back), clawed trunks, bears' prints, brambles,
a hunter's abandoned high seat with a ladder and a dropped lantern still glowing. The plaza r 15.5 round (-2, -28), the Elite's
circle r 10.6 round (7.7, 37.1) and the way (0, -48) -> (0, -66) stay flat and empty.

Units: 1 Blender unit = 1 stud. Origin = the middle of the gully's floor at ground level; the approach from -Y. Blender
Z up, the GLB is Y up (game x, z, -y). One object per element group (gawra_<group>), own material slots, object origin =
bottom centre; the 1-stud marker `world_bear_hollow_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles, 1 thread): _1 the road view, _2 inside from the plaza, _3 the Elite's lair, _4 from above; --pv: the light of
tools/swiat/podglad_gracza.py, no mist (work shots). The context ground is the game's own terrain (Logic/RegionTerrain, sampled
at the placement); the mist is a render-only haze in the materials. The game scales the model 1.7: the red player is 5 / 1.7.
Montage: python3 montage.py v02 "<tris>"
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_bear_hollow_01'
PREFIX = 'gawra_'

PAL = {
    # dark upland forest floor
    'sciolka': '#4A3D30', 'sciolka2': '#54463A', 'ziemia': '#3B3029', 'ziemia2': '#463930', 'ciemny': '#17171A',
    'sciezka': '#5C4C3C', 'zwir': '#6A6C66', 'zwir2': '#59564C', 'mech': '#3E5C40', 'mech2': '#4B6B45', 'mech3': '#304A38', 'trawa': '#3D5442', 'trawa2': '#55784A',
    # slate
    'skala': '#4E565E', 'skala2': '#434A52', 'skala3': '#5B646B', 
    # wood
    'kora': '#54443A', 'kora2': '#43362F', 'kora_z': '#33291F', 'kora_s': '#77695C', 'drewno_j': '#C2AA88', 'prochno': '#2A2019', 'korzen': '#6B5949', 'korzen2': '#594A3E',
    'igly': '#1E3B33', 'igly2': '#284A3D', 'igly3': '#182F2B', 'lisc': '#2B4B42', 'lisc2': '#35594A', 'lisc3': '#213C37',
    'paproc': '#4A7A5C', 'paproc2': '#3A6650',
    # beds, berries, cones
    'liscie': '#80643E', 'liscie2': '#644A30', 'liscie3': '#96793F', 'jagoda': '#5C6CD8', 'jagoda2': '#8A5FC4',
    'liscie4': '#8A5A34', 'huba': '#B98A55', 'prochno2': '#4A382A', 'prochno3': '#5A4533', 'blotko': '#32271F', 'skala_j': '#8B929A',
    # honey, water
    'plaster': '#C98A34', 'plaster_c': '#7A4E1E', 'miod': '#FFB23E', 'woda': '#3E7C86', 'woda2': '#86BCC4', 'piana': '#DCEBEC',
    # mushrooms, lantern, seat
    'grzyb': '#3FE0CC', 'grzyb2': '#7FF0DA', 'trzon': '#9CB8AE', 'ogien': '#FFB35C', 'metal': '#2E2D30',
    'deska': '#6E5D4C', 'deska2': '#5B4B3D', 'skora': '#5E4632',
    'kosc': '#D9D3C4', 'kosc2': '#BFB8A6', 'oczodol': '#231F1D',
}
EMIT = {'grzyb': 1.1, 'grzyb2': 1.5, 'ogien': 5.0, 'miod': 0.9}
ROUGH = {'woda': 0.12, 'woda2': 0.3, 'miod': 0.25, 'grzyb': 0.4, 'grzyb2': 0.4, 'ogien': 0.4, 'metal': 0.5}
METAL = {'metal': 0.4}
CTX = {'c_g1': '#33473A', 'c_g2': '#3A4C3C', 'c_g3': '#40392F', 'c_cliff': '#3C434B', 'c_road': '#51443A', 'c_pine': '#1B352F',
       'c_pine2': '#234238', 'c_far': '#3A465E', 'c_far2': '#313C54', 'c_man': '#C22A22', 'c_trunk': '#2C2320',
       'c_bear': '#1D1B1E', 'c_bear2': '#6A5038', 'c_nos': '#0E0D0E'}
ALLPAL = dict(PAL, **CTX)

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


def hullm(matfn, pts, M=None):
    """A convex hull whose every face takes its own material: matfn(normal, centre)."""
    b = bmesh.new()
    vs = [b.verts.new(XF @ (Vector(p) if M is None else M @ Vector(p))) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        BMg = BM.setdefault(G, {}).setdefault(matfn(f.normal, f.calc_center_median()), bmesh.new())
        BMg.faces.new([BMg.verts.new(v.co) for v in f.verts])
    b.free()


def nz(x, y, z=0.0, s=1.0):
    return noise.noise(Vector((x * s + 7.3, y * s - 3.1, z * s + 1.7)))


def rockmat(n, c, moss=0.60):
    """Bedded rock: its tone by the bed, moss where it lies level enough."""
    if n.z > moss and nz(c.x, c.y, c.z, 0.23) > -0.28:
        return ('mech', 'mech3', 'mech2')[int(abs(nz(c.x, c.y, 0, 0.11)) * 9) % 3]
    return ('skala', 'skala2', 'skala3')[int(math.floor((c.z + 2.2 * nz(c.x, c.y, 0, 0.12)) / 2.6 + 0.5 * nz(c.x, c.y, c.z, 0.6))) % 3]


def rface(pts, out, matfn=rockmat):
    """Two triangles (or one) of rock turned to `out`, each in its own tone."""
    P = [Vector(p) for p in pts]
    for t in ([(0, 1, 2), (0, 2, 3)] if len(P) == 4 else [(0, 1, 2)]):
        a, b_, c = (P[i] for i in t)
        n = (b_ - a).cross(c - a)
        if n.length < 1e-4:
            continue
        n.normalize()
        if n.dot(Vector(out)) < 0:
            n = -n
        face(matfn(n, (a + b_ + c) / 3), [a, b_, c], out)


def vine(m, pts, r0, r1, n=5, sub=2, seed=0):
    """A root or a bough of one skin: a tapering tube along a smooth curve through `pts` (no open joints)."""
    P = [Vector(p) for p in pts]
    Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    C = []
    for i in range(1, len(Q) - 2):
        for k in range(sub):
            t = k / sub
            a, b_, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
            C.append(0.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    C.append(P[-1])
    rr = random.Random(seed + int(abs(P[0].x * 13 + P[-1].y * 7)))
    side, rings = None, []
    for i, p in enumerate(C):
        d = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
        side = d.orthogonal().normalized() if side is None else (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        r = (r0 + (r1 - r0) * (i / (len(C) - 1)) ** 0.85) * rr.uniform(0.9, 1.1)
        rings.append([p + (side * math.cos(math.tau * k / n) + up * math.sin(math.tau * k / n)) * r for k in range(n)])
    for i in range(len(C) - 1):
        for k in range(n):
            j = (k + 1) % n
            q = [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]]
            face(m, q, sum(q, Vector()) / 4 - (C[i] + C[i + 1]) / 2)
    face(m, rings[-1], C[-1] - C[-2])
    face(m, rings[0], C[0] - C[1])


def barrel(path, rout, rin, n, seed, mo, mi, skip=lambda i, k: False, ridge=0.05, ends=(True, True), jag=(0.0, 0.0), torn=('drewno_j', 'kora_s')):
    """A hollow trunk: bark outside, rotten wood inside, its thickness shown at both ends and round every hole (`skip`
    (ring, side)). `mo` / `mi` (normal, centre, k) -> material. The ends torn by `jag`."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    N = 2 * n
    pr = [(1 + rr.uniform(-ridge, ridge)) * (1.0 if k % 2 else 1 - ridge * 1.6) for k in range(N)]
    O, I = [], []
    d = (P[-1] - P[0]).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = Vector((1, 0, 0)) if side.length < 0.2 else side.normalized()
    up = side.cross(d)
    for i, p in enumerate(P):
        o, q = [], []
        for k in range(N):
            a = math.tau * k / N
            v = side * math.cos(a) + up * math.sin(a)
            t = d * ((rr.uniform(-1, 1) * jag[0]) if i == 0 else (rr.uniform(-1, 1) * jag[1]) if i == len(P) - 1 else 0)
            o.append(p + v * rout[i] * pr[k] * (1 + rr.uniform(-0.03, 0.03)) + t)
            q.append(p + v * rin[i] * (1 + rr.uniform(-0.04, 0.04)) + t)
        O.append(o)
        I.append(q)
    for i in range(len(P) - 1):
        c = (P[i] + P[i + 1]) / 2
        for k in range(N):
            j = (k + 1) % N
            if skip(i, k):
                continue
            q = [O[i][k], O[i][j], O[i + 1][j], O[i + 1][k]]
            v = sum(q, Vector()) / 4 - c
            face(mo(v.normalized(), c + v, k), q, v)
            q = [I[i][k], I[i][j], I[i + 1][j], I[i + 1][k]]
            v = sum(q, Vector()) / 4 - c
            face(mi(-v.normalized(), c + v, k), q, -v)
            for (i2, k2), (e0, e1), w in (((i, (k - 1) % N), ((i, k), (i + 1, k)), O[i][k] - O[i][j]), ((i, j), ((i, j), (i + 1, j)), O[i][j] - O[i][k]),
                                          ((i - 1, k), ((i, k), (i, j)), -d), ((i + 1, k), ((i + 1, k), (i + 1, j)), d)):
                if (0 <= i2 < len(P) - 1 and skip(i2, k2)) or (i2 < 0 and ends[0]) or (i2 >= len(P) - 1 and ends[1]):
                    face(torn[rr.randrange(len(torn))], [O[e0[0]][e0[1]], O[e1[0]][e1[1]], I[e1[0]][e1[1]], I[e0[0]][e0[1]]], w)
    return O, I, side, up, d


def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def strip(m, A, B, closed=True, mats=None):
    """Quads between two point loops of equal length (A outer/upper, B inner/lower)."""
    n = len(A)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        mm = mats(i) if mats else m
        b = bmesh.new()
        vs = [b.verts.new(XF @ Vector(p)) for p in (A[i], A[j], B[j], B[i])]
        b.faces.new(vs)
        BMg = BM.setdefault(G, {}).setdefault(mm, bmesh.new())
        mp = {v: BMg.verts.new(v.co) for v in b.verts}
        BMg.faces.new([mp[v] for v in vs])
        b.free()


def face(m, pts, out):
    """One polygon turned so that its normal points along `out` (local)."""
    v = [Vector(p) for p in pts]
    nrm = Vector((0, 0, 0))
    for i in range(len(v)):
        a, b_ = v[i], v[(i + 1) % len(v)]
        nrm += a.cross(b_)
    poly(m, pts if nrm.dot(Vector(out)) >= 0 else list(reversed(pts)))


# ---------------------------------------------------------------- layout
# the edge of the gully's floor, counter-clockwise from the front right
FLOOR = [(19, -72), (18, -50), (23, -38), (27, -24), (29, -8), (30, 8), (29, 24), (24, 38), (14, 47), (0, 49), (-14, 44),
         (-25, 32), (-28, 14), (-29, -2), (-28, -20), (-25, -36), (-19, -50), (-19, -72)]
PLAZA = (-2.0, -26.0, 14.0)
GATE, DOOR = (0.0, -48.0), (0.0, -66.0)
LOG = ((-13.0, 0.0), (-16.6, 30.0))          # the fallen giant's axis on the floor: its root end (the mouth), its snapped end
LOG_Z = 5.0                                 # the axis' height: the trunk sunk a third into the floor
BEAM = ((-38.0, 15.0, 15.4), (-17.0, 17.6, 13.2))   # a fallen stem from the left bank onto the log's back
LAIR = (8.0, 54.0, 0.0)                     # the Elite's lair under the back wall's oldest tree
BEE = (-20.8, -14.2)                        # the raided bee tree
WATER = -0.28                               # the brook's level
POOLS = ((25.8, 9.3, 5.2), (20.6, -27.0, 3.9))   # under the fall; the fishing pool
BROOK = [(25.8, 9.3), (22.0, 0.8), (21.2, -8.5), (19.6, -18.0), (20.6, -27.0)]
DEN_A = (-35.5, -9.0, 0.0)                  # under the left giant, at the floor
DEN_B = (43.0, -20.0, 8.0)                  # under the right giant, on the ledge
# flat shelves: x, y, r, z, blend
FLATS = [(DEN_A[0] + 1, DEN_A[1], 6.6, 0.0, 2.6), (DEN_B[0] - 3, DEN_B[1], 10.0, 8.0, 3.0), (LAIR[0], LAIR[1], 9.4, 0.0, 1.5),
         (-46, -22, 7.5, 11.0, 5.0), (-50, 22, 9.0, 20.0, 6.0), (45, 14, 6.0, 15.0, 4.0), (48, 34, 7.5, 21.0, 5.0), (41, -43, 7.0, 15.5, 4.0),
         (45, 54, 7.0, 25.0, 6.0)]
# walkable earth ramps: half width, points (x, y, z)
RAMPS = [(3.6, [(21, -43, 0.0), (28, -33, 4.0), (33, -22, 8.0)]),
         (3.4, [(35.2, -11.5, 8.0), (39.5, 1, 11.6), (45, 14, 15.0)]),
         (3.4, [(45, 14, 15.0), (50, 24, 18.2), (48, 34, 21.0)]),
         (3.4, [(48, 34, 21.0), (44.5, 44.0, 22.8), (33.0, 53.0, 23.4)]),
         (3.4, [(-20, -44, 0.0), (-30, -37, 4.4), (-39, -28, 8.6), (-46, -22, 11.0)]),
         (3.4, [(-46, -22, 11.0), (-54, -8, 15.4), (-53, 8, 18.0), (-50, 22, 20.0)])]


# where the bears walk: the way in, the plaza, on to the lair and to the hollow trunk, down to the fishing pool
TRAIL = [(0, -72), (0, -48), (-2, -28), (0, 0), (7, 20), (8, 47)]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def seg_d(px, py, a, b_):
    ax, ay, bx, by = a[0], a[1], b_[0], b_[1]
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)), t


def bank_d(x, y):
    """Distance to the floor's edge: < 0 on the gully's floor."""
    d = min(seg_d(x, y, FLOOR[i], FLOOR[(i + 1) % len(FLOOR)])[0] for i in range(len(FLOOR)))
    ins = False
    for i in range(len(FLOOR)):
        (x0, y0), (x1, y1) = FLOOR[i], FLOOR[(i + 1) % len(FLOOR)]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            ins = not ins
    return -d if ins else d


def edge_r(a):
    """The model's outline from (0, 1)."""
    c, s = abs(math.cos(a)), abs(math.sin(a))
    base = (c ** 3.2 + s ** 3.2) ** (-1 / 3.2)
    return base * (65.5 + 1.8 * math.sin(3 * a + 1.0) + 1.2 * math.sin(7 * a))


def edge_k(x, y):
    return math.hypot(x, y - 1) / edge_r(math.atan2(y - 1, x))


def way_free(x, y, pad=0.0):
    return math.hypot(x - PLAZA[0], y - PLAZA[1]) < PLAZA[2] + pad or (abs(x) < 6 + pad and y < -30)


def ramp_d(x, y):
    return min((seg_d(x, y, P[i], P[i + 1])[0] - hw) for hw, P in RAMPS for i in range(len(P) - 1))


def log_d(x, y):
    """Distance to the fallen trunk's axis."""
    return seg_d(x, y, *LOG)[0]


def brook_w(t):
    return 1.75 + 0.35 * math.sin(t * 5.0 + 1)


def brook_d(x, y):
    """Distance to the water's bank: < 0 in the brook or its pools."""
    best = min(math.hypot(x - px, y - py) - r for px, py, r in POOLS)
    for i in range(len(BROOK) - 1):
        d, t = seg_d(x, y, BROOK[i], BROOK[i + 1])
        best = min(best, d - brook_w(i + t))
    return best


def ground_z(x, y):
    d = bank_d(x, y)
    n = math.sin(x * 0.31 + 1.3) * math.cos(y * 0.27) + 0.5 * math.sin(x * 0.7 + y * 0.5)
    if d < 0:
        z = 0.3 * smooth((-61 - y) / 7) if way_free(x, y, 2.5) or y < -44 else 0.22 * n * smooth(-d / 5)
    else:
        k = edge_k(x, y)
        hills = 8.0 * smooth((y - 4) / 34) + 4.0 * smooth((abs(x) - 40) / 16) + 1.1 * n
        z = (15.4 + hills * (1 - smooth((k - 0.8) / 0.2))) * smooth(d / 8.5)
    for cx, cy, r, h, bl in FLATS:
        q = math.hypot(x - cx, y - cy)
        if q < r + bl:
            z += (h - z) * (1 - smooth((q - r) / bl))
    if d < 3.5:
        w = brook_d(x, y)
        if w < 3.0:                              # a low bank, then the bed
            z = max(z, 0.12) if w > 0 else z
            z += (-1.0 - z) * (1 - smooth((w + 1.0) / 1.5))
    best = None
    for hw, P in RAMPS:
        for i in range(len(P) - 1):
            q, t = seg_d(x, y, P[i], P[i + 1])
            if best is None or q - hw < best[0]:
                best = (q - hw, P[i][2] + (P[i + 1][2] - P[i][2]) * t)
    if best[0] < 4.0:
        z += (best[1] - z) * (1 - smooth(best[0] / 4.0))
    return z


def root(pts, r0, r1, m='kora', n=5):
    k = len(pts) - 1
    for i in range(k):
        a, b_ = r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k
        limb(m, pts[i], pts[i + 1], a, b_, n)


def spruce(x, y, z, h, seed, dead=False):
    rr = random.Random(seed)
    lx, ly = rr.uniform(-0.03, 0.03) * h, rr.uniform(-0.03, 0.03) * h
    limb('kora2', (x, y, z - 1.0), (x + lx * 0.4, y + ly * 0.4, z + h * 0.42), 0.045 * h, 0.028 * h, 6)
    n = 5
    for i in range(n):
        t = i / n
        zb = z + h * (0.17 + 0.72 * t)
        r = h * 0.225 * (1 - t * 0.80)
        hh = h * (0.29 - 0.05 * t)
        cx, cy = x + lx * (0.3 + t), y + ly * (0.3 + t)
        a0 = rr.uniform(0, 1)
        pts = []
        for k in range(7):
            a = a0 + math.tau * k / 7
            rk = r * rr.uniform(0.82, 1.14)
            pts.append((cx + rk * math.cos(a), cy + rk * math.sin(a), zb - rr.uniform(0, 0.03) * h))
        pts.append((cx + lx * 0.1, cy + ly * 0.1, zb + hh))
        hull(('igly', 'igly2', 'igly3')[(i + seed) % 3], pts)


def gouges(x, y, r, z, a0, seed, n=4, L=3.0):
    """A bear's claw marks on a round trunk: `n` parallel slanting slashes of bare pale wood."""
    for k in range(n):
        pts = []
        for t in (0.0, 0.5, 1.0):
            a = a0 + k * 0.62 / r + 0.35 * t / r
            w = (0.03, 0.13, 0.03)[int(t * 2)]
            for da in (-w, w):
                for dr in (-0.2 * r, 0.03 * r):
                    pts.append((x + (r + dr) * math.cos(a + da / r), y + (r + dr) * math.sin(a + da / r), z - L * t + 0.25 * k))
        hull('drewno_j', pts)


# ---------------------------------------------------------------- the ground
def ground():
    global G
    st = 3.3
    N = 23
    rr = random.Random(3)
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = i * st, j * st + 1
            x = {5: 15.6, 6: 17.5, 7: 19.3, 8: 21.1, 9: 22.9, 10: 25.0, 11: 27.6, 12: 31.0, 13: 35.0, 14: 39.6, 15: 44.4}.get(i, x if i < 5 else 44.4 + (i - 15) * 3.95)
            k = edge_k(x, y) if (i or j) else 0
            jx = 0 if k > 0.93 else rr.uniform(-0.95, 0.95) * (0.35 if 4 < i < 12 else 1)
            jy = 0 if k > 0.93 else rr.uniform(-0.95, 0.95)
            x, y = x + jx, y + jy
            V[i, j] = (x, y, k)

    def snap(p):
        x, y, k = p
        if k > 1:
            x, y = x / k, 1 + (y - 1) / k
        return (x, y, ground_z(x, y))

    def mat(q):
        x, y, z = (sum(p[a] for p in q) / 3 for a in range(3))
        sl = max(p[2] for p in q) - min(p[2] for p in q)
        wd = brook_d(x, y)
        if wd < 0.9 and z < 0.6:
            return 'zwir' if wd < 0.1 else ('blotko' if nz(x, y, 0, 0.3) > 0.1 else 'zwir2')
        if math.hypot(x - DEN_A[0], y - DEN_A[1]) < 6.8 or (math.hypot(x - DEN_B[0], y - DEN_B[1]) < 6.8 and z < 14):
            return 'ziemia'
        if math.hypot(x - LAIR[0], y - LAIR[1]) < 9.5:
            return 'sciezka' if nz(x, y, 0, 0.2) > 0 else 'ziemia2'
        n1, n2 = nz(x, y, 0, 0.085), nz(x, y, 5, 0.19)
        if ramp_d(x, y) < -0.5:
            return 'sciezka'
        trod = min(seg_d(x, y, a, b_)[0] for a, b_ in zip(TRAIL, TRAIL[1:])) + 4.5 * n2
        if bank_d(x, y) < 1:
            if trod < 2.6 or math.hypot(x - PLAZA[0], y - PLAZA[1]) < 8.5 + 9 * n2:
                return 'sciezka'
            return 'mech' if n1 + 0.5 * n2 > 0.22 else ('trawa' if n1 + 0.5 * n2 > 0.02 else 'sciolka')
        if sl > 3.4:
            return 'ziemia2' if n2 > 0.12 else ('mech3' if n1 > -0.12 else ('ziemia' if n2 > -0.1 else 'skala2'))
        return 'mech' if n1 > 0.16 else ('trawa' if n1 > -0.12 else ('mech3' if n2 > 0 else 'sciolka'))
    rim = []
    for i in range(-N, N):
        for j in range(-N, N):
            c = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            if sum(p[2] > 1 for p in c) > 3:
                continue
            q = [snap(p) for p in c]
            G = 'grunt_p' if j < 0 else 'grunt_t'
            tr = ((0, 1, 2), (0, 2, 3)) if abs(q[0][2] - q[2][2]) < abs(q[1][2] - q[3][2]) else ((0, 1, 3), (1, 2, 3))
            for t in tr:
                p3 = [q[a] for a in t]
                ar = abs((p3[1][0] - p3[0][0]) * (p3[2][1] - p3[0][1]) - (p3[2][0] - p3[0][0]) * (p3[1][1] - p3[0][1]))
                if ar > 0.02:
                    face(mat(p3), p3, (0, 0, 1))
    # a skirt going down into the terrain
    G = 'grunt_t'
    n = 96
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        P = []
        for a in (a0, a1):
            r = edge_r(a)
            P.append((r * math.cos(a), 1 + r * math.sin(a)))
        z = [ground_z(*p) + 0.05 for p in P]
        face('ziemia', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], min(z[1] - 4, 9)), (*P[0], min(z[0] - 4, 9))], (math.cos(a0), math.sin(a0), 0))


# ---------------------------------------------------------------- mossy slabs and crags


def cliff(path, hs, seed, back=8.0):
    """A bedded rock face along the gully's edge: three beds stepping back, broken along vertical joints into buttresses of
    unlike height, moss on the ledges, its top run into the bank. `path` runs counter-clockwise like FLOOR; `hs` heights."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    S = []
    for i in range(len(P) - 1):
        L = (P[i + 1] - P[i]).length
        n = max(1, round(L / 1.75))
        for k in range(n + (i == len(P) - 2)):
            t = min(1.0, max(0.0, (k + (rr.uniform(-0.22, 0.22) if 0 < k < n else 0)) / n))
            S.append((P[i].lerp(P[i + 1], t), hs[i] + (hs[i + 1] - hs[i]) * t))
    N = len(S)
    rows, g, left = [], [0, 0, 0, 1], 0
    for i, (p, h) in enumerate(S):
        u = (S[min(i + 1, N - 1)][0] - S[max(i - 1, 0)][0]).normalized()
        o = Vector((u.y, -u.x))
        if left <= 0:                              # the next buttress
            g = [rr.uniform(-0.8, 0.8), rr.uniform(-0.7, 0.9), rr.uniform(-0.6, 1.0), rr.uniform(0.82, 1.14), rr.uniform(-0.05, 0.05)]
            left = rr.choice((1, 2, 2, 3))
        left -= 1
        e = max(0.0, 1.0 - min(i, N - 1 - i) / 2.0) * 2.6
        h = h * g[3] * (1.0 if 0 < i < N - 1 else 0.6)
        f1, f2 = 0.31 + g[4], 0.66 + g[4]
        j = lambda q: rr.uniform(-q, q)
        prof = [(e + g[0] + j(0.2), -0.9), (e + g[0] + 0.3 + j(0.2), h * f1 + j(0.3)), (e + 1.25 + g[1] + j(0.2), h * f1 + 0.35), (e + 1.5 + g[1] + j(0.25), h * f2 + j(0.4)),
                (e + 2.5 + g[2] + j(0.2), h * f2 + 0.45), (e + 2.8 + g[2] + j(0.2), h + j(0.4)), (e + 4.6 + j(0.3), h + 0.7)]
        row = [Vector((p.x + o.x * a, p.y + o.y * a, z)) for a, z in prof]
        q = p + o * back
        row.append(Vector((q.x, q.y, min(ground_z(q.x, q.y) - 0.6, h + 2.5))))
        rows.append((row, o))
    for (a, oa), (b_, ob) in zip(rows, rows[1:]):
        out = (-(oa.x + ob.x), -(oa.y + ob.y), 1.1)
        for k in range(len(a) - 1):
            q = [a[k], b_[k], b_[k + 1], a[k + 1]]
            rface(q, out)
    for (row, o), (r2, _) in ((rows[0], rows[1]), (rows[-1], rows[-2])):
        out = row[0] - r2[0]
        for k in range(1, len(row) - 1):
            rface([row[0], row[k], row[k + 1]], out)


def spire(x, y, z, L, W, H, rz, seed):
    """A weathered tor: beds of unlike hardness stepping in and out, split by joints, leaning, a broken sloping head and a
    lower shoulder fallen against it. `z` its top, `H` how far it goes down."""
    rr = random.Random(seed)
    with place((x, y, z), rz=rz):
        for part in range(2):
            if part == 0:
                cx, cy, ll, ww, top, lev = 0, 0, L, W, 0.0, (0, .20, .24, .47, .52, .74, .79, 1)
            else:
                a = rr.uniform(0, math.tau)
                cx, cy, ll, ww, top, lev = math.cos(a) * L * 0.5, math.sin(a) * W * 0.5, L * 0.66, W * 0.62, -H * rr.uniform(0.30, 0.5), (0, .36, .42, .74, 1)
            n = 9 if part == 0 else 7
            A = [math.tau * (k + rr.uniform(-0.3, 0.3)) / n for k in range(n)]
            J = [rr.uniform(0.80, 1.16) for _ in A]
            lx, ly = rr.uniform(-0.14, 0.14) * L, rr.uniform(-0.14, 0.14) * W
            tx, ty = rr.uniform(-0.35, 0.35), rr.uniform(-0.35, 0.35)
            R = []
            for i, t in enumerate(lev):
                q = 1.30 - 0.62 * t ** 1.15 + (0.07 if i % 2 else -0.06)
                zz = -H + (top + H) * t
                R.append([Vector((cx + lx * t + ll / 2 * q * math.cos(a) * j * rr.uniform(0.95, 1.05), cy + ly * t + ww / 2 * q * math.sin(a) * j * rr.uniform(0.95, 1.05),
                                  zz + t * t * (tx * ll * math.cos(a) + ty * ww * math.sin(a)) + rr.uniform(-0.3, 0.3))) for a, j in zip(A, J)])
            for r0, r1 in zip(R, R[1:]):
                c = (sum(r0, Vector()) + sum(r1, Vector())) / (2 * n)
                for k in range(n):
                    j = (k + 1) % n
                    q = [r0[k], r0[j], r1[j], r1[k]]
                    v = sum(q, Vector()) / 4 - c
                    rface(q, v)
            c = sum(R[-1], Vector()) / n + Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), 0.9))
            for k in range(n):
                rface([R[-1][k], R[-1][(k + 1) % n], c], (0, 0, 1))


def boulder(x, y, r, seed, sink=0.3, z=None, flat=0.8):
    rr = random.Random(seed)
    z = ground_z(x, y) if z is None else z
    P = []
    for k in range(17):
        u = -1 + 2 * (k + 0.5) / 17
        a = k * 2.4 + rr.uniform(-0.4, 0.4)
        q = rr.uniform(0.78, 1.1)
        P.append((x + r * q * math.sqrt(1 - u * u) * math.cos(a), y + r * q * 0.86 * math.sqrt(1 - u * u) * math.sin(a), z + r * flat * (1 - 2 * sink) + r * flat * u * q))
    hullm(lambda n, c: rockmat(n, c, 0.72), P)


def arch_in(a, k=1.0):
    """The lair's mouth: half width 9.8, 13.2 high, a flattened arch (a from 0 at the right foot to pi at the left)."""
    c, s = math.cos(a), math.sin(a)
    return LAIR[0] + k * 9.8 * math.copysign(abs(c) ** 0.72, c), 13.2 * k * abs(s) ** 0.8


def arch_out(a):
    c, s = math.cos(a), math.sin(a)
    return LAIR[0] + 17.5 * math.copysign(abs(c) ** 0.8, c), 21.5 * abs(s) ** 0.72


def lair_rock():
    """The Elite's lair: a great open mouth of bedded rock under the oldest tree, 24 wide in all, one sees and walks into."""
    N = 17
    rr = random.Random(58)
    J = [[rr.uniform(-1, 1) for _ in range(3)] for _ in range(N)]
    rows = []
    for (kin, mix, y, amp) in ((0.86, 0, 61.6, 0.5), (0.95, 0, 56.0, 0.55), (1.0, 0, 50.2, 0.4), (1.03, 0.02, 47.2, 0.55), (1.0, 0.30, 46.3, 0.8), (1.0, 0.36, 47.5, 0.8),
                               (1.0, 0.66, 48.3, 0.9), (1.0, 0.72, 49.8, 0.9), (1.0, 1.0, 51.0, 1.0), (1.0, 1.05, 55.5, 0.8)):
        row = []
        for i in range(N):
            a = math.pi * i / (N - 1)
            (x0, z0), (x1, z1) = arch_in(a, kin), arch_out(a)
            x, z = x0 + (x1 - x0) * mix, z0 + (z1 - z0) * mix
            jx, jy, jz = J[i // 2 * 2 if mix else i]
            z = z + amp * jz * 0.9 if 0 < i < N - 1 else -0.9
            row.append(Vector((x + amp * jx, y + amp * jy + (0.9 * abs(math.cos(a)) if mix else 0), z)))
        rows.append(row)
    mid = Vector((LAIR[0], 54, 5))
    for r, (a, b_) in enumerate(zip(rows, rows[1:])):
        for i in range(N - 1):
            q = [a[i], a[i + 1], b_[i + 1], b_[i]]
            c = sum(q, Vector()) / 4
            if r < 3:
                rface(q, mid - c, lambda n, c_: 'skala2' if n.z < -0.75 else rockmat(n, c_, 2))
            else:
                out = Vector((c.x - LAIR[0], -14 if r < 8 else 0, c.z - 4))
                rface(q, out, lambda n, c_: rockmat(n, c_, 0.52))
    # the back wall, hewn by claws
    B = rows[0]
    R1 = [Vector((LAIR[0] + (p.x - LAIR[0]) * 0.58, 62.4 + 0.5 * nz(p.x, p.z, 3, 0.4), max(-0.9, p.z * 0.6))) for p in B]
    for i in range(N - 1):
        rface([B[i], B[i + 1], R1[i + 1], R1[i]], (0, -1, 0), lambda n, c_: rockmat(n, c_, 2))
        rface([R1[i], R1[i + 1], Vector((LAIR[0], 62.0, 2.0))], (0, -1, 0), lambda n, c_: rockmat(n, c_, 2))
    for x0, z0, L in ((4.6, 10.2, 4.6), (11.4, 9.0, 4.0)):
        for k in range(4):
            x = x0 + k * 0.95
            hull('skala_j', [(x + 0.22 * w - 0.9 * t, 61.75 + e, z0 - L * t + 0.35 * k) for t, w in ((0, 0.1), (0.45, 1), (1, 0.1)) for w in (-w, w) for e in (0, 1.2)])


def rocks():
    global G
    G = 'skaly'
    cliff([(29.6, 1.5), (30.4, 8), (29.6, 17), (29.2, 25)], [11.5, 14.5, 15.5, 13.0], 11)
    cliff([(28.2, 27), (24.6, 37), (19.5, 43.6), (18.6, 47)], [13, 17, 16, 14], 12)
    cliff([(-3.0, 48.0), (-13.8, 44.2), (-24.4, 32.8), (-27.6, 18), (-28.3, 9)], [14, 17, 16, 14, 9], 13)
    cliff([(18.4, -65.5), (18.0, -52)], [9.5, 11.0], 14)
    cliff([(-19.2, -53), (-19.4, -65.5)], [11.5, 9.0], 15)
    cliff([(28.2, -21.5), (29.0, -14), (29.8, -4)], [6.6, 7.4, 7.4], 16, back=5.5)
    cliff([(-28.6, -18.6), (-25.4, -33.0)], [9.5, 6.0], 17)
    G = 'turnie'
    for i, (x, y, z, L, W, H, rz) in enumerate((
            (-58.0, 20, 22.5, 10, 12, 15.5, 0.2), (-57, 41, 27, 11, 11, 20, 0.5),   # (2026-12-25: low, these two and the two on the right: the den is seen over them)
            (-19, 57, 33, 13, 10, 28, 0.1), (-7.5, 60, 27, 9, 8, 18, 0.3), (28, 59.5, 31, 12, 9, 26, -0.4),
            (57.5, 30, 26, 10, 12, 17, 0.1), (57, 43, 30, 10, 11, 21, 0.4),
            (-35, -54.5, 17, 12, 10, 18, 0.6), (30, -57, 14, 10, 9, 15, -0.6), (59, -20, 23, 9, 11, 14, 0.2), (-60, -30, 22, 9, 11, 14, 0.1))):
        spire(x, y, z, L, W, H, rz, 401 + i)
    G = 'glazy'
    for i, (x, y, r) in enumerate(((26.8, -22.8, 1.9), (24.6, -31.4, 2.0), (21.4, -33.4, 1.5), (29.0, 3.2, 2.0), (19.0, 13.6, 1.3), (28.6, 14.8, 1.7), (15.2, 1.0, 1.0),
                                   (24.6, -4.0, 1.5), (22.6, 45.0, 2.4), (-7.6, 43.6, 2.6), (-3.8, 41.8, 1.3), (-26.0, -30.5, 1.9), (17.2, -47.6, 1.5), (-17.4, -53.5, 1.7),
                                   (-23.6, 5.0, 1.8), (16.6, -22.8, 0.9), (17.2, -7.6, 0.8), (23.4, 33.2, 2.0))):
        if i != 8:                                 # (this one hung off the ledge beside the lair)
            boulder(x, y, r, 460 + i)
    for i, (x, y, r, z) in enumerate(((34.2, 6.3, 1.35, 11.7), (34.3, 13.1, 1.35, 14.1), (39.4, 13.9, 1.6, 14.2))):
        boulder(x, y, r, 490 + i, z=z)             # the fall's lip, a stone each side; the stone its spring comes out from under
    rr = random.Random(5)
    for i in range(18):                            # pebbles along the brook
        t = i / 18 * (len(BROOK) - 1)
        a, b_ = BROOK[int(t)], BROOK[int(t) + 1]
        u = t - int(t)
        x, y = a[0] + (b_[0] - a[0]) * u, a[1] + (b_[1] - a[1]) * u
        w = max(brook_w(t) + rr.uniform(-0.2, 0.7), 0.5) * (1 if i % 2 else -1)
        dx, dy = b_[0] - a[0], b_[1] - a[1]
        q = math.hypot(dx, dy)
        x, y, r = x - dy / q * w, y + dx / q * w, rr.uniform(0.3, 0.62)
        rock(('skala3', 'skala_j', 'skala')[i % 3], (x, y, stand_z(x, y) + r * 0.1), (r, r * 0.8, r * 0.6), 520 + i, 9)
    lair_rock()


STAND = {}


def stand_z(x, y):
    """The ground as its mesh is drawn (coarser than ground_z), so nothing planted on a slope hangs over it."""
    if 'grunt_p' not in BM or 'grunt_t' not in BM:
        return ground_z(x, y)
    if not STAND:
        STAND['t'] = [BVHTree.FromPolygons(*rock_faces(g)) for g in ('grunt_p', 'grunt_t')]
    z = [h.z for h in (t.ray_cast(Vector((x, y, 90)), Vector((0, 0, -1)))[0] for t in STAND['t']) if h]
    return min(max(z), ground_z(x, y)) if z else ground_z(x, y)


def rock_faces(g):
    """Every face built so far in the group `g`, for a ray to find."""
    V, F = [], []
    for b in BM[g].values():
        for f in b.faces:
            F.append([len(V) + i for i in range(len(f.verts))])
            V += [v.co.copy() for v in f.verts]
    return V, F


def brook():
    """The bears' brook: a spring falling down the right rock face into a pool, a run of clear water, the fishing pool."""
    global G
    G = 'woda'
    q = 1.8                                        # one level sheet, its edge hidden under the banks: rows of long quads
    for j in range(-22, 14):
        run = None
        for i in range(2, 23):
            x, y = i * q, j * q
            wet = i < 22 and min(brook_d(x + a, y + b_) for a in (0, q) for b_ in (0, q)) < 0.75
            if wet and run is None:
                run = x
            elif not wet and run is not None:
                face('woda', [(run, y, WATER), (x, y, WATER), (x, y + q, WATER), (run, y + q, WATER)], (0, 0, 1))
                run = None
    # the fall: two leaps over the rock's beds, white water at its foot
    tree = BVHTree.FromPolygons(*rock_faces('skaly'))
    rr = random.Random(12)
    drawn = [tree] + [BVHTree.FromPolygons(*rock_faces(g)) for g in ('grunt_p', 'grunt_t')]

    def bed(x, y):                                 # the highest rock or earth just round a point
        return max(h.z for a in (-0.4, 0, 0.4) for b_ in (-0.4, 0, 0.4) for h in [t.ray_cast(Vector((x + a, y + b_, 40)), Vector((0, 0, -1)))[0] for t in drawn] if h)
    ys = [7.3, 8.6, 9.4, 11.2, 12.0]
    zs = [12.8, 11.9, 10.6, 9.0, 7.4, 5.8, 4.2, 2.6, 1.0, WATER - 0.1]
    cols = []
    for i, y in enumerate(ys):
        x, col = None, []
        for z in zs:
            hits = [tree.ray_cast(Vector((20, y + b_, max(z + a, 0.4))), Vector((1, 0, 0)), 16)[0] for a in (-0.8, -0.4, 0, 0.4, 0.8) for b_ in (-0.7, 0, 0.7)]
            sx = min([h.x for h in hits if h] or [33.4]) - (0.45 if i % 2 else 0.3)
            x = sx if x is None else min(x - 0.10, sx)
            col.append(Vector((x, y + 0.10 * (13.8 - z) * (i - 2) / 2 * 0.6 + (rr.uniform(-0.28, 0.28) if 0 < i < 4 else rr.uniform(-0.15, 0.15)), z)))
        u = (y - 9.7) / 2.35                       # the stream on the ledge: out from under the spring's stone, widening to the lip
        run = [(38.7 - 0.55 * u, 13.0 + 0.65 * u), (37.5 - 0.6 * u, 11.8 + 0.95 * u), (35.9 - 0.4 * u, 10.6 + 1.4 * u), (col[0].x + 0.7, y)]
        top = [Vector((px, py, bed(px, py) + 0.14)) for px, py in run]
        top[-1].z = max(top[-1].z, 12.95)
        cols.append(top + col)
    for i in range(4):
        for a, b_, c, d in zip(cols[i], cols[i][1:], cols[i + 1][1:], cols[i + 1]):
            face('piana' if i in (1, 3) else 'woda2', [a, d, c, b_], (-1, 0, 0.6))
    rr = random.Random(3)
    n = 12                                         # foam: a churned sheet, a ridge of white water along the foot
    face('piana', [(29.4 + (1.1 if math.cos(a) > 0 else 2.6) * math.cos(a) * (1 + 0.16 * (-1) ** k), 9.7 + 3.5 * math.sin(a) * (1 - 0.1 * (k % 3)), WATER + 0.09)
                   for k in range(n) for a in [math.tau * k / n + 0.2]], (0, 0, 1))
    for k in range(8):
        x, y = 29.75 - 0.5 * (k % 2), 6.7 + 0.86 * k
        rock('piana', (x, y, max(WATER, stand_z(x, y)) + 0.1), (0.95, 0.75, 0.55 + 0.2 * (k % 3)), 580 + k, 9)
    for k in range(9):
        a = rr.uniform(1.7, 4.5)
        q = rr.uniform(0.3, 2.0)
        rock('piana', (28.2 + q * math.cos(a), 9.5 + 1.7 * q * math.sin(a), WATER + 0.03), (0.55, 0.45, 0.3), 560 + k, 8)
    for i in range(6):                             # ripples
        t = 0.7 + i * 0.55
        k = min(int(t), len(BROOK) - 2)
        x, y = (BROOK[k][m] + (BROOK[k + 1][m] - BROOK[k][m]) * (t - k) for m in (0, 1))
        for o in (-0.7, 0.6):
            face('piana', [(x + o - 0.09, y - 0.8 + o, WATER + 0.12), (x + o + 0.09, y - 0.7 + o, WATER + 0.12), (x + o + 0.05, y + 0.6 + o, WATER + 0.12)], (0, 0, 1))


# ---------------------------------------------------------------- trees
def tube(path, radii, n, seed, mats=('kora', 'kora2', 'kora_z'), ridge=0.09, squash=0.0):
    """A ribbed trunk: rings of 2n points, every other one pulled in; flat-shaded bark strips."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    pr = [(1 + rr.uniform(-ridge, ridge)) * (1.0 if k % 2 else 1 - ridge * 1.7) for k in range(2 * n)]
    ring = []
    side = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if side is None:
            side = d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        out = []
        for k in range(2 * n):
            a = math.tau * k / (2 * n) + 0.05 * i
            r = radii[i] * pr[k] * (1 + rr.uniform(-0.03, 0.03))
            q = p + side * r * math.cos(a) + up * r * math.sin(a)
            if squash and q.z > p.z + radii[i] * squash:
                q.z = p.z + radii[i] * squash
            out.append(q)
        ring.append(out)
    for i in range(len(P) - 1):
        for k in range(2 * n):
            j = (k + 1) % (2 * n)
            c = (P[i] + P[i + 1]) / 2
            q = [ring[i][k], ring[i][j], ring[i + 1][j], ring[i + 1][k]]
            m = mats[2] if k % 2 == 0 and rr.random() < 0.55 else mats[rr.randrange(2)]
            face(m, q, sum(q, Vector()) / 4 - c)
    return ring


def boss(x, y, z, r, seed, m='lisc'):
    """A drooping dark canopy pad."""
    rr = random.Random(seed)
    pts = []
    for k in range(8):
        a = math.tau * k / 8 + rr.uniform(-0.2, 0.2)
        q = r * rr.uniform(0.85, 1.12)
        pts.append((x + q * math.cos(a), y + q * math.sin(a), z - r * rr.uniform(0.22, 0.42)))
        pts.append((x + 0.62 * q * math.cos(a + 0.3), y + 0.62 * q * math.sin(a + 0.3), z + r * rr.uniform(0.16, 0.26)))
    pts.append((x, y, z + r * 0.42))
    pts.append((x, y, z - r * 0.5))
    hull(m, pts)


def bole(x, y, zb, h, r, seed, lean=(0, 0), snag=False):
    """A living giant's trunk from `zb` up with its boughs and crown."""
    rr = random.Random(seed + 5)
    p = [Vector((x, y, zb - 1.5)), Vector((x, y, zb + 4)), Vector((x + lean[0] * 0.3, y + lean[1] * 0.3, zb + h * 0.3)),
         Vector((x + lean[0] * 0.8, y + lean[1] * 0.8, zb + h * 0.6)), Vector((x + lean[0], y + lean[1], zb + h * 0.88))]
    tube(p, [r * 1.55, r * 1.05, r * 0.86, r * 0.76, r * 0.62] if snag else [r * 1.55, r * 1.05, r * 0.86, r * 0.6, r * 0.22], 7, seed)
    if snag:                                   # snapped by a storm: long splinters, two boughs still green on the bank's side
        t = p[-1]
        for k in range(8):
            a = math.tau * k / 8
            hull('drewno_j' if k % 3 == 0 else 'kora_s', [t + Vector((q * r * math.cos(a + da), q * r * math.sin(a + da), -1.2)) for q in (0.15, 0.6) for da in (-0.42, 0.42)] + [t + Vector((0.5 * r * math.cos(a), 0.5 * r * math.sin(a), rr.uniform(2.5, 9.0)))])
        for k, (a, q) in enumerate(((2.5, 0.62), (3.7, 0.74), (4.6, 0.5))):
            q0 = Vector((x + lean[0] * q, y + lean[1] * q, zb + h * q))
            q1, q2 = q0 + Vector((math.cos(a) * 7, math.sin(a) * 7, 1.5)), q0 + Vector((math.cos(a) * 13, math.sin(a) * 13, 5.0))
            vine('kora2', [q0, q1, q2], r * 0.34, r * 0.1, 5, 1)
            boss(q2.x, q2.y, q2.z, 7.5, seed + k, ('lisc', 'lisc3', 'lisc2')[k])
            boss(q1.x + 1.5, q1.y - 2, q1.z + 3.5, 5.0, seed + 9 + k, ('lisc3', 'lisc2', 'lisc')[k])
        return
    # boughs and dark pads of leaves
    top = Vector((x + lean[0], y + lean[1], zb + h * 0.9))
    boss(top.x, top.y, top.z + h * 0.06, h * 0.17, seed + 50, 'lisc2')
    for k in range(7):
        t = 0.52 + 0.052 * k
        a = seed + k * 2.4
        q0 = Vector((x + lean[0] * t, y + lean[1] * t, zb + h * t))
        L = h * (0.27 - 0.018 * k)
        q1 = q0 + Vector((math.cos(a) * L * 0.55, math.sin(a) * L * 0.55, L * 0.12))
        q2 = q0 + Vector((math.cos(a) * L, math.sin(a) * L, L * 0.34))
        vine('kora2', [q0, q1, q2], r * 0.36, r * 0.12, 5, 1)
        boss(q2.x, q2.y, q2.z, h * (0.14 - 0.006 * k), seed * 3 + k, ('lisc', 'lisc3', 'lisc2')[k % 3])
        if k < 6:
            boss(q1.x + math.cos(a + 1.3) * 5.5, q1.y + math.sin(a + 1.3) * 5.5, q1.z + 4.5, h * 0.095, seed * 5 + k, ('lisc3', 'lisc2', 'lisc')[k % 3])
    # two dead lower stubs
    for k in range(2):
        a = seed * 1.7 + 2.2 * k
        q0 = Vector((x, y, zb + h * (0.3 + 0.1 * k)))
        limb('kora_s', q0, q0 + Vector((math.cos(a) * r * 2.3, math.sin(a) * r * 2.3, 2.4)), r * 0.2, 0.12, 5)


def giant(den, zb, h, r, face_a, seed, rd=8.2, lean=(0, 0), snag=False):
    """A living giant standing on its exposed roots over a den: `zb` the trunk's start, `face_a` the open side."""
    rr = random.Random(seed)
    x, y, zd = den
    bole(x, y, zb, h, r, seed, lean, snag)
    # the earth its roots still hold: the den's roof
    pts = []
    for k in range(10):
        a = math.tau * k / 10
        q = rd * rr.uniform(0.74, 0.9)
        pts += [(x + q * math.cos(a), y + q * math.sin(a), zb - 1.2 + rr.uniform(-0.5, 0.3)), (x + q * 0.7 * math.cos(a), y + q * 0.7 * math.sin(a), zb - 3.0)]
    hull('ziemia2', pts + [(x, y, zb + 1.4)])
    hull('mech', [(x + rd * 0.66 * math.cos(math.tau * k / 9), y + rd * 0.66 * math.sin(math.tau * k / 9), zb - 0.7) for k in range(9)] + [(x, y, zb + 2.0)])
    # roots: arching out of the flare, down to the ground; a gap at the open side
    n = 13
    for k in range(n):
        a = face_a + 0.42 + (math.tau - 0.84) * k / (n - 1)
        ca, sa = math.cos(a), math.sin(a)
        rf = rd * rr.uniform(0.98, 1.22)
        fx, fy = x + ca * rf, y + sa * rf
        fz = min(ground_z(fx, fy), zb - 1)
        tw = rr.uniform(-0.22, 0.22)
        w = rr.uniform(0.75, 1.25) if k not in (0, n - 1) else 1.4
        vine('korzen2' if k % 3 else 'korzen', [(x + ca * r * 0.7, y + sa * r * 0.7, zb + 5.0 * rr.uniform(0.8, 1.2)), (x + math.cos(a + tw) * rd * 0.62, y + math.sin(a + tw) * rd * 0.62, zb + 1.3),
              (x + ca * rd * 0.98, y + sa * rd * 0.98, (zb + fz) / 2 + 0.8), (fx, fy, fz - 0.6)], 1.25 * w, 0.42 * w, 5, 1, k)
        if k % 2 == 0:
            root([(x + ca * rd * 0.98, y + sa * rd * 0.98, (zb + fz) / 2 + 0.8), (x + math.cos(a + 0.3) * rf * 0.98, y + math.sin(a + 0.3) * rf * 0.98, max(fz, ground_z(x + math.cos(a + 0.3) * rf, y + math.sin(a + 0.3) * rf)) - 0.4)], 0.5, 0.2, 'kora_z', 4)


def fallen():
    """The fallen giant: a hollow trunk lying on the gully's floor, its torn root end the main den's mouth towards the plaza,
    walked right through (9 wide, 11 high); daylight falls in through the holes in its back."""
    global G
    rr = random.Random(77)
    A, B_ = Vector((LOG[0][0], LOG[0][1], LOG_Z)), Vector((LOG[1][0], LOG[1][1], LOG_Z - 0.2))
    d = (B_ - A).normalized()
    n = 9
    path = [A + (B_ - A) * i / n for i in range(n + 1)]
    rout = [10.4, 9.0, 8.5, 8.3, 8.2, 8.1, 7.9, 7.8, 7.7, 7.5]
    rin = [7.4, 6.8, 6.7, 6.6, 6.5, 6.4, 6.3, 6.2, 6.1, 6.0]
    holes = {(2, 5), (2, 6), (3, 5), (4, 16), (4, 17), (4, 0), (4, 1), (5, 16), (5, 17), (5, 0), (5, 1), (5, 2), (7, 4), (7, 5)}   # (a side door towards the brook)

    def bark(v, c, k):
        low = (0.02, 0.5, 0.35, 0.6)[int(abs(nz(c.y, 3, 0, 0.16)) * 11) % 4]       # tongues of moss down the flanks
        if v.z > low + 0.25 * nz(c.x, c.y, 0, 0.17) and c.z > 4:
            return ('mech', 'mech3', 'mech2')[int(abs(nz(c.x, c.y, 0, 0.21)) * 8) % 3]
        return ('korzen2', 'kora', 'kora2', 'korzen', 'kora')[(k * 7 + int(c.y / 9 + k * 0.37)) % 5]

    def heart(v, c, k):
        return ('prochno3', 'korzen2', 'prochno3')[int(abs(nz(c.x, c.y, c.z, 0.33)) * 9) % 3]
    G = 'pien'
    O, I, side, up, d = barrel(path, rout, rin, 9, 7, bark, heart, lambda i, k: (i, k) in holes, 0.085, (True, True), (1.3, 1.6), ('kora_s', 'korzen2', 'kora', 'ziemia2'))

    def on(s, a, r):       # a point round the log: s along it, a from its right side over the top
        return A + d * s + (side * math.cos(a) + up * math.sin(a)) * r
    # splinters of the snapped end
    for k in range(9):
        a = math.tau * k / 9 + 0.2
        s = (B_ - A).length
        hull('drewno_j' if k % 3 == 0 else 'kora_s', [on(s - 1.0, a + da, r) for da in (-0.2, 0.2) for r in (6.2, 7.4)] + [on(s + rr.uniform(1.8, 4.5), a, 6.7)])
    # the bed of leaves blown in, a trodden floor
    G = 'legowiska'
    L = (B_ - A).length
    for k in range(6):
        s0, s1 = -1.0 + (L + 1) * k / 6, -1.0 + (L + 1) * (k + 1) / 6
        P = [A + d * s + side * w for s, w in ((s0, -4.7), (s0, 0), (s0, 4.7), (s1, 4.7), (s1, 0), (s1, -4.7))]
        Z = lambda p, w: 0.42 if w else 0.24
        for q in ((0, 1, 4, 5), (1, 2, 3, 4)):
            face(('liscie2', 'sciolka2', 'liscie2')[(k + q[0]) % 3], [(P[i].x, P[i].y, (-0.12 if (k == 0 and i < 3) or (k == 5 and i > 2) else 0.24 if i in (1, 4) else 0.55)) for i in q], (0, 0, 1))
    p = A + d * 14.5
    bed_heap((p.x - 0.4, p.y, 0.1), 4.0, 801)
    G = 'miod'
    for s, w, ww, hh in ((8.5, 1.6, 3.0, 3.8), (10.5, -1.5, 3.4, 4.6)):
        c = A + d * s + side * w
        with place((c.x, c.y, LOG_Z + 6.4), rz=math.atan2(d.y, d.x) - math.pi / 2):
            comb(ww, hh, int(s * 7), both=False)
            drip(0.1, 0, -hh * 0.95, 0.9, 0.11)
    # brackets on the side seen from the plaza and the lair
    G = 'pien'
    for k in (0, 1, 2, 3, 8, 9):                   # (4..7 would hang in the side door)
        s, a = 5.5 + (k % 4) * 1.35 + (k // 4) * 9.5, 0.35 + 0.21 * (k % 4)
        c = on(s, a, 7.55 - s * 0.03)
        r = 0.75 + 0.4 * ((k * 7) % 3) / 2
        v = side * math.cos(a) + up * math.sin(a)
        v = Vector((v.x, v.y, 0)).normalized()
        hull('huba', [c + d * r * 1.25 * math.cos(t) + v * r * 1.2 * math.sin(t) for t in [i * math.pi / 5 for i in range(6)]] +
             [c + d * r * 0.7 * math.cos(t) + v * r * 0.6 * math.sin(t) + Vector((0, 0, 0.45 * r)) for t in [i * math.pi / 3 for i in range(4)]] + [c - v * 0.3 + Vector((0, 0, -0.4 * r))])
    # the root end: a mane of roots round the mouth, earth and stones still in it
    G = 'korzenie'
    nr = 18
    for k in range(nr):
        a = -0.30 + (math.pi + 0.60) * k / (nr - 1)
        big = k % 3 == 0
        R = rr.uniform(16.0, 19.5) if big else rr.uniform(12.2, 15.5)
        r = rr.uniform(1.15, 1.5) if big else rr.uniform(0.55, 0.85)
        tw = rr.uniform(-0.16, 0.16)
        if a < 0.75:                             # short on the side of the lair: it stays in sight
            R = min(R, 11.8)
        q = [on(7.5, a - tw * 0.3, 8.3), on(2.2, a, 9.4), on(-1.5, a + tw * 0.4, 9.9), on(-1.8 - rr.uniform(0, 1.6), a + tw, (11.2 + R) / 2 + 0.4), on(-0.8 - rr.uniform(0, 4.0), a + tw * 2.0, R)]
        q = [Vector((v.x, v.y, max(v.z, r * 0.4 - 0.2 if i < 4 else -0.4))) for i, v in enumerate(q)]
        vine(('korzen', 'korzen2', 'kora')[k % 3], q, r, r * 0.16, 6 if big else 5, 2, k)
        if big:
            vine('korzen2', [q[3], on(-3.6, a + tw * 1.6 + 0.16, (11.2 + R) / 2 + 2.2), on(-2.8, a + tw + 0.30, (11.2 + R) / 2 + 3.8)], r * 0.45, r * 0.08, 4, 2)
    for k in range(13):
        a = 0.12 + (math.pi - 0.24) * k / 12 + rr.uniform(-0.08, 0.08)
        c = on(-0.1 + rr.uniform(-0.5, 0.5), a, rr.uniform(9.2, 10.4))
        if k % 4 == 1:
            rock(('skala', 'skala3')[k % 2], c, (1.5, 1.4, 1.3), 700 + k, 11)
        else:
            rock(('ziemia', 'ziemia2', 'mech3')[k % 3], c, (2.2, 1.7, 1.9), 720 + k, 12)
    for k in range(7):          # rootlets fringe the mouth's upper lip
        a = 0.75 + 0.27 * k
        c = on(-0.2, a, 7.9) + Vector((0, 0, 0.7 if k < 5 else 1.15))
        limb('kora_z', c, c + Vector((rr.uniform(-0.4, 0.4), -0.3, -rr.uniform(1.6, 3.2))), 0.22, 0.03, 4)
    # broken boughs along the back, a fallen stem from the left bank onto the log (the way onto it)
    G = 'konary'
    for s, a, ln in ((13.5, 1.05, 8.0), (24.5, 0.8, 9.0), (21.0, 2.3, 7.0)):
        v = side * math.cos(a) + up * math.sin(a)
        q0 = on(s, a, 7.0)
        q1 = q0 + v * ln * 0.55 + d * ln * 0.25
        q2 = q1 + v * ln * 0.25 + d * ln * 0.4 + Vector((0, 0, ln * 0.2))
        vine('kora', [q0, q1, q2], 1.25, 0.4, 6)
        limb('kora_s', q1, q1 + v * 2.2 - d * 2.0 + Vector((0, 0, 1.6)), 0.4, 0.06, 4)
    a, b_ = BEAM
    vine('kora2', [a, (Vector(a) + Vector(b_)) / 2, b_], 1.35, 1.05, 7, 1)
    m_ = (Vector(b_) - Vector(a))
    for t in (0.12, 0.42, 0.74):
        rock(('mech2', 'mech')[int(t * 10) % 2], Vector(a) + m_ * t + Vector((0, 0, 1.0)), (1.5, 1.2, 0.35), int(t * 100) + 31, 9)
    LIGHTS.append((tuple(A + d * 9 + Vector((0, 0, 3))), 900, (1.0, 0.76, 0.46)))


def lair_tree():
    """The oldest tree over the lair: its bole on the rock's back, its roots flowed over the brow and down both sides."""
    global G
    G = 'olbrzym_t'
    rr = random.Random(47)
    x, y, zb = LAIR[0] + 1.5, 59.0, 23.0
    h, r = 64.0, 5.2
    bole(x, y, zb, h, r, 47, (-3, -7))
    G = 'korzenie'
    for k, u in enumerate((-15.5, -12.6, -10.4, -4.4, 3.4, 10.2, 13.0, 16.2)):
        side = abs(u) > 9
        a = math.acos(max(-1, min(1, u / 17.5)))
        zt = arch_out(a)[1]
        w = rr.uniform(1.0, 1.35) if side else rr.uniform(0.55, 0.8)
        q = [(x + u * 0.12, y - 1.5, zb + 4.5), (x + u * 0.34, y - 5.0, zb + 0.8), (LAIR[0] + u * 0.80, 51.0, zt + 1.3), (LAIR[0] + u * 0.95, 47.1, zt - 1.6)]
        if side:
            q += [(LAIR[0] + u * 1.0 + rr.uniform(-0.7, 0.7), 45.0, zt * 0.55), (LAIR[0] + u * 1.04 + rr.uniform(-0.8, 0.8), 44.6, zt * 0.22), (LAIR[0] + u * 1.12, 43.4 - rr.uniform(0, 1.2), -0.5)]
        else:
            q += [(LAIR[0] + u + rr.uniform(-0.6, 0.6), 45.2, 14.8), (LAIR[0] + u * 0.98 + rr.uniform(-0.6, 0.6), 45.6, rr.uniform(10.2, 12.0))]
        vine(('korzen', 'korzen2', 'kora')[k % 3], q, w * 1.2, w * (0.4 if side else 0.12), 6 if side else 5, 2, 90 + k)
        if side:
            vine('korzen2', [q[4], (q[4][0] + math.copysign(1.6, u), 44.0, zt * 0.42), (q[4][0] + math.copysign(3.4, u), 43.6, 1.6), (q[4][0] + math.copysign(4.0, u), 43.0, -0.4)], w * 0.5, w * 0.2, 4, 2)
    # wild combs under the brow, the honey running from them
    G = 'miod'
    for i, (cx, cy, cz, w, hh, rz) in enumerate(((-3.9, 48.6, 12.0, 3.2, 4.6, 0.25), (-0.4, 50.4, 12.8, 3.8, 5.4, -0.1), (3.3, 49.0, 12.6, 3.0, 4.2, 0.1), (5.9, 50.8, 11.2, 2.6, 3.6, -0.35))):
        with place((LAIR[0] + cx, cy, cz + 0.9), rz=rz):
            comb(w, hh, 60 + i, both=False)
            drip(0.2, 0, -hh * 0.95, 1.1, 0.12)
    G = 'legowiska'
    bed_heap((LAIR[0], 55.6, 0.05), 5.8, 821)
    LIGHTS.append(((LAIR[0], 50.5, 7.0), 2200, (1.0, 0.74, 0.40)))


def bed_heap(c, r, seed, cones=0):
    """A bear's bed: a low ring heap of leaves with branches laid round."""
    rr = random.Random(seed)
    x, y, z = c
    hull('liscie2', [(x + r * k * math.cos(a), y + r * k * math.sin(a), z + h) for a in [i * math.tau / 10 for i in range(10)] for k, h in ((1.0, -0.2), (0.82, 0.75))])
    hull('liscie', [(x + r * k * math.cos(a), y + r * k * math.sin(a), z + h) for a in [i * math.tau / 9 + 0.2 for i in range(9)] for k, h in ((0.8, 0.6), (0.55, 0.95))])
    for k in range(13):
        a = math.tau * k / 13 + rr.uniform(-0.2, 0.2)
        q = r * rr.uniform(0.82, 1.02)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + min(0.75, max(0.05, 0.75 - (q / r - 0.82) * 5.3)) + 0.25 * rr.uniform(0.5, 1.1) - 0.25))
        t = Vector((-math.sin(a), math.cos(a), rr.uniform(-0.12, 0.12))) * rr.uniform(1.2, 2.2) * r / 4.5
        limb(('kora_s', 'kora', 'kora2')[k % 3], p - t, p + t, 0.2, 0.09, 4)
    for k in range(12):
        a, q = rr.uniform(0, math.tau), r * rr.uniform(0.1, 0.95)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + 0.95 - max(0.0, q / r - 0.5) * 1.3))
        s = rr.uniform(0.35, 0.6)
        b_ = a * 3
        face(('liscie3', 'liscie', 'liscie2')[k % 3], [p + Vector((s * math.cos(b_), s * math.sin(b_), 0.05)), p + Vector((-s * 0.5 * math.sin(b_), s * 0.5 * math.cos(b_), 0.15)), p - Vector((s * math.cos(b_), s * math.sin(b_), -0.05)), p + Vector((s * 0.5 * math.sin(b_), -s * 0.5 * math.cos(b_), 0.15))], (0, 0, 1))


# 2026-12-25 (a frame of the game: the den hidden behind its own firs): no fir on the left (southern) rim's middle, none on
# the right one's back half (that frame's side) and by the walk over the lair
OPEN_RIM = (1, 2, 5, 6, 12, 14, 15)


def den_combs(den, zb, face_a, seed):
    """Wild combs hung under the roots at a den's open side: the honey's glow says from afar that somebody lives there."""
    global G
    G = 'miod'
    ca, sa = math.cos(face_a), math.sin(face_a)
    for i, (u, w, hh) in enumerate(((-2.3, 2.6, 3.4), (0.5, 3.2, 4.2), (3.0, 2.2, 2.8))):
        with place((den[0] + ca * 4.6 - sa * u, den[1] + sa * 4.6 + ca * u, zb - 2.0), rz=face_a - math.pi / 2):
            comb(w, hh, seed + i, both=True)
            drip(0.2, 0, -hh * 0.95, 0.9, 0.12)
    LIGHTS.append(((den[0] + ca * 5.5, den[1] + sa * 5.5, zb - 7.0), 1500, (1.0, 0.74, 0.40)))


def trees():
    global G
    G = 'olbrzym_l'
    giant(DEN_A, 13.5, 40, 5.4, -0.15, 21, lean=(-4, 3), snag=True)
    G = 'olbrzym_p'
    giant(DEN_B, 20.5, 64, 4.7, math.radians(200), 34, lean=(7, -3))
    den_combs(DEN_A, 13.5, -0.15, 70)
    den_combs(DEN_B, 20.5, math.radians(200), 75)
    lair_tree()
    G = 'swierki'
    for i, (x, y, h) in enumerate(((-54, -38, 25), (-61, 4, 27), (-43, 52, 36), (-52, 50, 29), (-30, 58, 32),
                                   (50, 60, 26), (61, 6, 30), (60, -8, 36), (56, -32, 29), (54, -45, 20), (-46, -55, 19), (-57, -49, 21),
                                   (-41, 34, 24), (54, -52, 18), (-33, 45, 25), (58, 54, 20))):
        if i in OPEN_RIM:
            continue
        k = max(1.0, edge_k(x, y) / 0.945)          # its foot well on the model's own ground
        x, y = x / k, 1 + (y - 1) / k
        spruce(x, y, stand_z(x, y), h, 900 + i)
    A, B_ = Vector(LOG[0]), Vector(LOG[1])
    for i, (t, w, h) in enumerate(((0.52, -2.4, 7.5), (0.90, 1.6, 6.0))):     # saplings on the fallen trunk
        p = A.lerp(B_, t)
        spruce(p.x + w, p.y, 12.5 - 0.7 * i, h, 930 + i)


# ---------------------------------------------------------------- the hunting ground's traces
def clawed(x, y, h, r, a0, seed, post=False):
    """A clawed dead trunk (post: a rubbed scratching post, the bark gone)."""
    rr = random.Random(seed)
    with place((x, y, ground_z(x, y))):
        limb('kora_s' if post else 'kora', (0, 0, -0.8), (0, 0, h * 0.62), r * 1.08, r * 0.94, 8)
        for k in range(6):
            a = k * math.tau / 6 + 0.2
            hull('drewno_j' if k % 3 == 0 else ('kora_s' if post else 'kora'), [(q * r * math.cos(a + da), q * r * math.sin(a + da), h * 0.60) for q in (0.25, 0.93) for da in (-0.62, 0.62)] +
                 [(0.72 * r * math.cos(a), 0.72 * r * math.sin(a), h * rr.uniform(0.70, 1.0))])
        for k in range(5):
            a = k * math.tau / 5 + 0.4
            limb('kora2', (0.5 * r * math.cos(a), 0.5 * r * math.sin(a), 1.3), (2.2 * r * math.cos(a), 2.2 * r * math.sin(a), -0.5), r * 0.45, r * 0.16, 5)
        gouges(0, 0, r, h * 0.56, a0 - 0.35, seed, 4, h * 0.24)
        gouges(0, 0, r * 1.03, h * 0.30, a0 + 0.35, seed + 1, 4, h * 0.19)
        for k in range(3):
            a = a0 + rr.uniform(-0.9, 0.9)
            d = r + rr.uniform(1.2, 2.4)
            box('kora_s', (d * math.cos(a), d * math.sin(a), 0.15), (1.3, 0.4, 0.15), (0.1, 0.1, rr.uniform(0, 3)))


def shroom(x, y, z, s, seed, n=4, light=0):
    rr = random.Random(seed)
    for k in range(n):
        a, q = rr.uniform(0, math.tau), (0 if k == 0 else s * rr.uniform(0.7, 1.3))
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        ss = s * (1.0 if k == 0 else rr.uniform(0.45, 0.75))
        lx, ly = rr.uniform(-0.2, 0.2) * ss, rr.uniform(-0.2, 0.2) * ss
        limb('trzon', (px, py, z - 0.3), (px + lx, py + ly, z + 1.15 * ss), 0.2 * ss, 0.14 * ss, 4)
        pts = [(px + lx + 0.85 * ss * math.cos(t), py + ly + 0.85 * ss * math.sin(t), z + 1.0 * ss) for t in [i * math.tau / 5 for i in range(5)]]
        hull('grzyb' if k % 2 == 0 else 'grzyb2', pts + [(px + lx + 0.5 * ss * math.cos(t), py + ly + 0.5 * ss * math.sin(t), z + 1.5 * ss) for t in [i * math.tau / 3 + 0.3 for i in range(3)]])
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z + 2.6 * s))), light, (0.25, 1.0, 0.86)))


def comb(w, h, seed, both=True):
    """A wild honeycomb hanging in the local XZ plane, its top edge at z 0: a lobed slab of wax, its cells full or empty."""
    rr = random.Random(seed)
    P = [(-0.5, 0), (0.5, 0), (0.52, -0.34), (0.40, -0.70), (0.12, -0.98), (-0.16, -0.90), (-0.44, -0.62), (-0.53, -0.28)]
    P = [(x * w * rr.uniform(0.92, 1.08), z * h * rr.uniform(0.94, 1.04)) for x, z in P]
    hull('plaster', [(x, y, z) for x, z in P for y in (-0.22, 0.22)] + [(x * 0.8, y, z * 0.9 - 0.05 * h) for x, z in P for y in (-0.36, 0.36)])
    s = 0.40
    for i in range(-6, 7):
        for j in range(0, 16):
            x, z = (i + 0.5 * (j % 2)) * s * 1.74, -0.35 - j * s * 1.5
            t = -z / h
            if t > 0.86 or abs(x) > w * 0.41 * (1 - max(0.0, t - 0.3) ** 1.6 * 1.6) or rr.random() < 0.03:
                continue
            m = 'miod' if nz(i, j, seed, 0.31) > -0.32 else 'plaster_c'
            for sy in ((-1, 1) if both else (-1,)):
                face(m, [(x + s * 0.86 * math.sin(math.tau * k / 6), sy * 0.47, z + s * 0.86 * math.cos(math.tau * k / 6)) for k in range(6)], (0, sy, 0))


def drip(x, y, z, L, r):
    hull('miod', [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (0, 2.1, 4.2)] + [(x + 1.2 * r * math.cos(a), y + 1.2 * r * math.sin(a), z - L * 0.86) for a in (0, 1.6, 3.1, 4.7)] + [(x, y, z - L)])


def fish(x, y, z, a, s, seed):
    """A picked fish: head, backbone, ribs, tail."""
    with place((x, y, z + 0.10), rz=a):
        with scaled(s):
            hull('kosc', [(0.95, 0.62, 0), (0.95, -0.62, 0), (0.95, 0.35, 0.42), (0.95, -0.35, 0.42), (2.05, 0.22, 0.02), (2.05, -0.22, 0.02), (1.55, 0.5, 0.02), (1.55, -0.5, 0.02), (1.5, 0, 0.5)])
            for sd in (-1, 1):
                face('oczodol', [(1.42 + 0.13 * math.cos(t), sd * 0.36 + 0.10 * math.sin(t), 0.52) for t in (0, 1.05, 2.1, 3.14, 4.19, 5.24)], (0, 0, 1))
            limb('kosc2', (1.05, 0, 0.12), (-1.25, 0, 0.10), 0.10, 0.06, 4)
            for i in range(6):
                xx, L = 0.75 - 0.32 * i, (0.80, 0.92, 0.88, 0.74, 0.56, 0.36)[i]
                for sd in (-1, 1):
                    face('kosc', [(xx + 0.12, sd * 0.04, 0.20), (xx - 0.10, sd * 0.04, 0.20), (xx - 0.30 - 0.1 * L, sd * L, 0.04), (xx - 0.10, sd * L * 0.7, 0.20)], (0, 0, 1))
            for sd in (-1, 1):
                face('kosc', [(-1.15, 0, 0.14), (-2.05, sd * 0.85, 0.08), (-1.65, 0, 0.12)], (0, 0, 1))


def paw(x, y, a, s=1.0):
    """A bear's print trodden in the mud: heel pad, five toes, claw points; lies on the ground's own slope."""
    z = max(stand_z(x + q * math.cos(b_), y + q * math.sin(b_)) for q in (0, 1.0) for b_ in (0, 1.57, 3.14, 4.71)) + 0.09
    with place((x, y, z), rz=a):
        with scaled(s):
            face('blotko', [(0.52, -0.1, 0), (0.40, 0.28, 0), (0, 0.22, 0), (-0.40, 0.28, 0), (-0.52, -0.1, 0), (-0.34, -0.55, 0), (0.34, -0.55, 0)], (0, 0, 1))
            for k in range(5):
                b_ = 0.62 + 0.465 * k
                c, sn = 0.72 * math.cos(b_), 0.05 + 0.72 * math.sin(b_)
                face('blotko', [(c + 0.15 * math.cos(t), sn + 0.19 * math.sin(t), 0) for t in (0.2, 1.57, 2.9, 4.71)], (0, 0, 1))
                face('blotko', [(c * 1.35 - 0.04, 0.05 + (sn - 0.05) * 1.35, 0), (c * 1.35 + 0.04, 0.05 + (sn - 0.05) * 1.35, 0), (c * 1.62, 0.05 + (sn - 0.05) * 1.62, 0)], (0, 0, 1))


def thicket(pts, s, seed, berries=16):
    """A bank of brambles heavy with berries: overlapping leafy mounds, arching canes, bunches of fruit on the outside."""
    rr = random.Random(seed)
    for i, (x, y) in enumerate(pts):
        z = ground_z(x, y)
        r = s * rr.uniform(0.85, 1.2)
        for q in range(2):
            c = Vector((x + q * rr.uniform(-0.8, 0.8) * r, y + q * rr.uniform(-0.8, 0.8) * r, z + r * (0.50 if q == 0 else 0.95)))
            rq = r * (1.0 if q == 0 else 0.68)
            P = []
            for k in range(15):
                u = -0.75 + 1.75 * (k + 0.5) / 15
                a = k * 2.4 + rr.uniform(-0.3, 0.3)
                rad = math.sqrt(max(0, 1 - u * u)) * rr.uniform(0.82, 1.1)
                P.append(c + Vector((rad * math.cos(a), rad * math.sin(a), u * 0.82)) * rq)
            tone = ('lisc3', 'lisc', 'lisc2')
            hullm(lambda n, c_: tone[min(2, max(0, int(1.2 + n.z * 1.6 + 1.6 * nz(c_.x, c_.y, c_.z, 0.9))))], P)
            for k in range(7):                                        # leaves standing off the mound
                a, el = rr.uniform(0, math.tau), rr.uniform(0.15, 1.2)
                d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el) * 0.82))
                p = c + d * rq * 0.92
                t = Vector((-math.sin(a), math.cos(a), 0)) * 0.42
                face(tone[1 + k % 2], [p - t, p + d * 0.5 + Vector((0, 0, 0.25)), p + t, p - d * 0.2 - Vector((0, 0, 0.5))], d + Vector((0, 0, 0.8)))
            for k in range(berries // (2 if q else 1) // 3):
                a, el = rr.uniform(0, math.tau), rr.uniform(-0.1, 1.1)
                d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el) * 0.82))
                for t in range(3):
                    p = c + d * rq * 0.90 + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), -0.22 * t))
                    e = rr.uniform(0.16, 0.22)
                    hull('jagoda' if (k + t) % 3 else 'jagoda2', [p + Vector(v) * e for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
        if i % 2 == 0:
            a = rr.uniform(0, math.tau)
            vine('kora_s', [(x, y, z), (x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.9, z + r * 1.75), (x + math.cos(a) * r * 1.9, y + math.sin(a) * r * 1.9, z + r * 0.9)], 0.11, 0.03, 3, 2)


def fern(x, y, s, seed, z=None):
    rr = random.Random(seed)
    z = ground_z(x, y) if z is None else z
    for k in range(7):
        a = k * math.tau / 7 + rr.uniform(-0.3, 0.3)
        c, sn = math.cos(a), math.sin(a)
        L = s * rr.uniform(0.85, 1.2)
        w = 0.25 * s
        p1 = (x + c * L * 0.5, y + sn * L * 0.5, z + 0.75 * s)
        p2 = (x + c * L, y + sn * L, z + 0.42 * s)
        m = 'paproc' if k % 2 else 'paproc2'
        face(m, [(x, y, z), (p1[0] - sn * w, p1[1] + c * w, p1[2]), (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))
        face(m, [(p1[0] - sn * w, p1[1] + c * w, p1[2]), p2, (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))


def bone(x, y, a, s, seed, z=None):
    z = ground_z(x, y) if z is None else z
    with place((x, y, z + 0.2 * s), rz=a):
        limb('kosc', (-1.4 * s, 0, 0), (1.4 * s, 0, 0), 0.17 * s, 0.15 * s, 5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                blob('kosc2', (sx * 1.45 * s, sy * 0.17 * s, 0.02), (0.26 * s, 0.22 * s, 0.22 * s), seed, 6)


def seat():
    """The hunter's abandoned high seat: a square platform with a low rail round a broken-topped pine, a leaning ladder."""
    global G
    G = 'ambona'
    x, y = 41.0, -43.0
    z = ground_z(x, y)
    H = 12.5
    with place((x, y, z), rz=0.35):
        tube([(0, 0, -1), (0, 0, 8), (0.2, 0, 16), (0.6, 0.2, 24)], [1.9, 1.55, 1.3, 0.8], 5, 610)
        limb('kora_s', (0.6, 0.2, 23.6), (0.9, 0.2, 27.5), 0.75, 0.0, 5)
        for a, zz in ((2.4, 19), (4.3, 21.5)):
            limb('kora_s', (0.3, 0, zz), (0.3 + 4 * math.cos(a), 4 * math.sin(a), zz + 1.5), 0.4, 0.1, 4)
        for i in range(7):
            if i == 5:
                continue
            box('deska' if i % 2 else 'deska2', (-3.9 + i * 1.3, 0, H), (1.16, 8.8 - 0.5 * (i % 3), 0.35), (0, 0.02 * (i - 3), 0))
        for sy in (-1, 1):
            box('kora2', (0, sy * 2.3, H - 0.45), (9.0, 0.6, 0.55))
        for sx in (-1, 1):
            for sy in (-1, 1):
                limb('kora2', (sx * 0.9, sy * 0.9, H - 5.5), (sx * 3.7, sy * 2.3, H - 0.6), 0.32, 0.28, 5)
                box('deska2', (sx * 4.2, sy * 4.0, H + 1.2), (0.42, 0.42, 2.4))
        box('deska', (0, 4.2, H + 2.2), (8.8, 0.25, 0.4))
        box('deska', (4.3, 0, H + 2.2), (0.25, 8.4, 0.4))
        box('deska', (-4.3, 0.6, H + 1.9), (0.25, 7.2, 0.4), (0.09, 0, 0))
        # the ladder on the open front side
        for sx in (-1, 1):
            beam('deska2', (sx * 1.15 - 1.6, -8.2, -0.4), (sx * 1.0 - 1.6, -4.3, H + 1.6), 0.36, 0.42)
        for i in range(8):
            if i == 5:
                continue
            t = (i + 0.9) / 8.9
            box('deska', (-1.6, -8.2 + 3.5 * t, -0.4 + (H + 0.8) * t), (2.5, 0.35, 0.28), (0, 0.06 if i == 3 else 0, 0))
        blob('skora', (1.3, 2.4, H + 0.7), (1.0, 0.8, 0.75), 612, 10)            # a forgotten satchel
        box('skora', (1.3, 1.75, H + 0.75), (1.3, 0.15, 0.6))
    # the dropped lantern by the way in, still glowing
    G = 'latarnia'
    lx, ly = 14.0, -40.0
    with place((lx, ly, 0.62), rz=0.7, rx=1.30):
        s = 1.15
        cyl('metal', (0, 0, 0.62 * s), 0.62 * s, 0.5 * s, 6, 0.14 * s)
        cyl('ogien', (0, 0, -0.5 * s), 0.42 * s, 1.1 * s, 6)
        cyl('metal', (0, 0, -0.72 * s), 0.6 * s, 0.24 * s, 6)
        for k in range(3):
            a = k * math.tau / 3
            box('metal', (0.5 * s * math.cos(a), 0.5 * s * math.sin(a), 0.05), (0.1, 0.1, 1.2 * s))
        root([(0.36 * s, 0, 0.8 * s), (0.3 * s, 0, 1.6 * s), (-0.3 * s, 0, 1.6 * s), (-0.36 * s, 0, 0.8 * s)], 0.06, 0.06, 'metal', 4)
    LIGHTS.append(((lx, ly - 0.3, 2.0), 1000, (1.0, 0.62, 0.30)))


def bee_tree():
    """The raided bee tree: a hollow stub torn open by claws, combs in its heart, honey run down the bark, bits below."""
    global G
    G = 'pnie'
    x, y = BEE
    face_a = math.radians(-72)
    with place((x, y, 0), rz=face_a + math.pi / 2):
        path = [(0, 0, -0.8), (0, 0, 2.2), (0, 0.1, 5.0), (0.1, 0.2, 8.2), (0.2, 0.3, 11.4), (0.4, 0.4, 14.2), (0.6, 0.5, 17.0)]
        # (the barrel's side vector is +x for an upright path; the open side: local -y)
        skipk = ({(i, k) for i in (1, 2, 3) for k in (1, 2, 3, 4, 5)} | {(4, 2), (4, 3), (4, 4)}) - {(1, 1), (1, 5)}
        O, I, side, up, d = barrel(path, [4.6, 3.7, 3.4, 3.3, 3.1, 2.7, 2.3], [2.9, 2.9, 2.9, 2.8, 2.6, 2.2, 1.8], 7, 31,
                                   lambda v, c, k: ('kora', 'kora2', 'kora_z')[(k * 5 + int(c.z)) % 3], lambda v, c, k: 'prochno2' if k % 2 else 'prochno', lambda i, k: (i, k) in skipk, 0.07, (False, True), (0, 1.6), ('drewno_j', 'kora_s'))
        for k in range(5):
            a = math.tau * k / 5 + 0.5
            hull('drewno_j' if k % 2 else 'kora_s', [(0.6 + 2.0 * math.cos(a + q), 0.5 + 2.0 * math.sin(a + q), 16.2) for q in (-0.5, 0.5)] + [(0.6 + 1.2 * math.cos(a), 0.5 + 1.2 * math.sin(a), 16.0), (0.6 + 2.0 * math.cos(a), 0.5 + 2.0 * math.sin(a), 19.0 + 1.6 * (k % 3))])
        for k in range(7):
            a = -math.pi / 2 + 0.75 + (math.tau - 1.5) * k / 6
            vine('kora2', [(3.0 * math.cos(a), 3.0 * math.sin(a), 2.4), (4.6 * math.cos(a), 4.6 * math.sin(a), 0.8), (6.2 * math.cos(a + 0.2), 6.2 * math.sin(a + 0.2), -0.4)], 0.9, 0.3, 5, 1)
        gouges(0.1, 0.2, 3.3, 10.6, math.radians(180), 1, 4, 3.6)
        gouges(0.1, 0.2, 3.35, 9.4, math.radians(338), 1, 4, 3.2)
        limb('prochno2', (-3.0, -0.3, 12.0), (3.0, -0.2, 11.8), 0.8, 0.9, 6)
        limb('prochno', (-0.2, -1.6, 11.6), (0.1, 2.9, 12.6), 0.7, 0.8, 6)
        G = 'miod'
        for i, (cx, cy, cz, w, h) in enumerate(((-1.15, -1.0, 11.2, 1.9, 5.6), (1.05, -1.25, 11.2, 2.0, 6.4), (0.0, 0.5, 12.0, 3.0, 7.4))):
            with place((cx, cy, cz), rz=0.12 * (i - 1)):
                comb(w, h, 40 + i, both=False)
        for cx, cz, L in ((-0.95, 2.6, 1.5), (0.15, 2.7, 2.3), (1.1, 2.5, 1.2)):
            hull('miod', [(cx + sx * 0.22, -3.15 - e - 0.62 * t, cz - t * L) for t, q in ((0, 1), (1, 1)) for sx in (-1, 1) for e in (0, 0.24)] + [(cx, -4.5, cz - L - 0.3)])
        vine('miod', [(-0.92, -1.05, 6.2), (-0.93, -1.6, 4.2), (-0.95, -2.6, 3.0), (-0.95, -3.3, 2.45)], 0.16, 0.24, 5, 2)      # honey still running from the comb over the lip
        hull('miod', [(0.2 + q * 2.0 * math.cos(a), -5.6 + q * 1.25 * math.sin(a), z) for a in [i * math.tau / 9 for i in range(9)] for q, z in ((1.0, 0.05), (0.86, 0.32))])
        for i, (cx, cy, rz, tilt) in enumerate(((-3.0, -6.0, 0.8, 1.35), (3.2, -6.4, -0.5, 1.25), (0.8, -7.6, 2.2, 1.4))):
            with place((cx, cy, 0.95), rz=rz, rx=tilt):
                comb(2.0 - 0.3 * i, 2.1, 50 + i, both=True)
    LIGHTS.append(((x + 1.4, y - 4.0, 7.0), 350, (1.0, 0.70, 0.30)))


def small():
    global G
    G = 'pnie'
    clawed(-14.5, -51.0, 17, 1.6, -0.9, 111)
    clawed(16.0, -53.5, 14, 1.4, -2.2, 112)
    clawed(13.6, -9.5, 12, 1.3, -2.0, 113, post=True)
    clawed(-22.6, -32.5, 11, 1.2, -0.9, 114, post=True)
    clawed(15.6, 17.0, 10, 1.15, -2.0, 115, post=True)
    clawed(37.5, 5.0, 12, 1.3, -2.6, 116)
    a, b_ = Vector((15.6, -14.6, 0.75)), Vector((26.4, -10.6, 0.95))      # a stem over the brook
    limb('kora', a, b_, 1.0, 0.8, 8)
    d = (b_ - a).normalized()
    limb('drewno_j', b_ - d * 0.05, b_ + d * 0.12, 0.66, 0.6, 8)
    limb('drewno_j', a + d * 0.05, a - d * 0.12, 0.85, 0.8, 8)
    for t in (0.3, 0.66):
        rock('mech2', a + (b_ - a) * t + Vector((0, 0, 0.75)), (1.2, 0.9, 0.35), int(t * 100) + 3, 9)
    bee_tree()
    G = 'legowiska'
    bed_heap((DEN_A[0] + 0.5, DEN_A[1], 0), 4.2, 811)
    bed_heap((DEN_B[0] - 0.2, DEN_B[1], 8.0), 4.0, 812)
    rr = random.Random(88)
    for i in range(110):          # autumn leaves blown into drifts
        cx, cy, q = ((-12, -10, 9), (8, 45, 8), (-22, -22, 5), (14, 28, 7), (-10, 38, 5), (12, -46, 6), (-15, -44, 5), (0, 8, 12))[i % 8]
        x, y = cx + rr.gauss(0, q * 0.5), cy + rr.gauss(0, q * 0.4)
        if bank_d(x, y) > -0.5 and y < 46 or brook_d(x, y) < 0.8 or log_d(x, y) < 9 or y > 60:
            continue
        s, a, z = rr.uniform(0.28, 0.5), rr.uniform(0, math.tau), stand_z(x, y) + 0.14
        c, sn = math.cos(a) * s, math.sin(a) * s
        face(('liscie3', 'liscie', 'liscie4')[i % 3], [(x + c, y + sn, z), (x - sn * 0.55, y + c * 0.55, z + 0.12), (x - c, y - sn, z + 0.02), (x + sn * 0.55, y - c * 0.55, z + 0.1)], (0, 0, 1))
    G = 'grzyby'
    for i, (x, y, s, L) in enumerate(((-25.6, -13.0, 0.9, 60), (-3.4, 14.0, 0.95, 90), (13.0, 2.2, 0.7, 0), (25.8, 31.0, 1.0, 90), (-6.0, 41.0, 0.9, 80),
                                      (-17.0, -47.4, 0.8, 50), (-45.0, -13.5, 0.9, 0), (24.5, -36.5, 0.8, 50))):
        shroom(x, y, ground_z(x, y), s, 1200 + i, 4, L)
    G = 'osci'
    for i, (x, y, a, s) in enumerate(((16.2, -26.4, 0.5, 1.05), (15.0, -19.4, 2.4, 0.9), (17.4, 5.2, -0.6, 1.1), (18.4, -31.6, 1.3, 0.95), (14.2, 40.6, 2.8, 1.0), (3.0, 50.8, 0.7, 0.9), (17.0, -23.2, -1.9, 0.8), (18.0, -29.0, 0.2, 1.0), (15.6, -24.6, 1.4, 1.0), (15.0, -28.4, -0.7, 0.9), (17.6, -21.4, 0.4, 1.0))):
        fish(x, y, ground_z(x, y), a, s * 0.66, 1300 + i)
    for i, (x, y, a, s) in enumerate(((13.2, 51.8, 0.4, 1.1), (2.4, 48.6, 1.9, 1.0), (-19.6, -9.4, 0.4, 0.9), (34.0, -23.5, 1.0, 1.0))):
        bone(x, y, a, s, 1340 + i)
    G = 'slady'
    for i, (x, y, a) in enumerate(((-2.6, -60, 0.1), (0.4, -56.6, 0.0), (-2.4, -53.2, 0.05), (0.6, -49.8, -0.05), (-1.6, -46.4, 0.1), (1.0, -43.2, 0.15), (12.6, -31.0, -1.3), (14.8, -29.4, -1.2),
                                   (1.2, 8.6, -0.3), (4.0, 11.6, -0.25), (3.4, 15.4, -0.2), (6.0, 18.6, -0.2), (5.2, 22.4, -0.1), (-9.0, -9.6, 0.5), (-11.0, -6.6, 0.25), (-1.0, 4.6, -0.4))):
        paw(x, y, a, 0.85)
    G = 'jagody'
    thicket([(-25.0, -22.6), (-23.6, -26.0), (-26.6, -26.2)], 2.3, 1500)
    thicket([(24.8, 21.0), (24.6, 25.0), (22.2, 28.6)], 2.4, 1510)
    thicket([(-9.8, 40.8), (-6.2, 23.6), (-7.4, 27.2)], 1.9, 1520)
    thicket([(20.4, -46.4), (-46, 27), (40, 24.5)], 1.7, 1530, 9)
    G = 'runo'
    rr = random.Random(141)
    for i in range(34):                            # tufts of grass round the trodden plaza and by the water
        a = math.tau * i / 34 + rr.uniform(-0.1, 0.1)
        q = rr.uniform(12.5, 17.0)
        x, y = PLAZA[0] + q * math.cos(a), PLAZA[1] + q * math.sin(a)
        if abs(x) < 7 and y < -36 or brook_d(x, y) < 0.3 or bank_d(x, y) > -0.5 or abs(x - 1) < 5 and y > -20:
            continue
        for k in range(4):
            b_ = rr.uniform(0, math.tau)
            p = Vector((x + 0.35 * math.cos(b_), y + 0.35 * math.sin(b_), stand_z(x, y) - 0.05))
            t = Vector((-math.sin(b_), math.cos(b_), 0)) * 0.13
            hull(('paproc2', 'trawa2')[k % 2], [p - t, p + t, p + Vector((0.12 * math.cos(b_), 0.12 * math.sin(b_), 0)), p + Vector((0.5 * math.cos(b_), 0.5 * math.sin(b_), rr.uniform(0.7, 1.15)))])
    n = k = 0
    while n < 72 and k < 6000:
        k += 1
        x, y = rr.uniform(-60, 60), rr.uniform(-62, 58)
        d = bank_d(x, y)
        if way_free(x, y, 3.2) or ramp_d(x, y) < 0.8 or edge_k(x, y) > 0.90 or log_d(x, y) < 9.6 or brook_d(x, y) < 1.4 or (d < 0 and d < -7 and n % 3):
            continue
        if any(math.hypot(x - q[0], y - q[1]) < q[2] for q in ((*DEN_A[:2], 9.5), (*DEN_B[:2], 9.5), (*BEE, 5), (7.7, 37.1, 12.5), (8, 54, 14), (3, 8, 6.5))) or (d > -0.5 and d < 6 and not -45 < y < -34):
            continue
        sl = max(abs(ground_z(x + 1.6, y) - ground_z(x - 1.6, y)), abs(ground_z(x, y + 1.6) - ground_z(x, y - 1.6)))
        if sl > 2.0:
            continue
        fern(x, y, rr.uniform(1.6, 2.7), 1600 + n, z=stand_z(x, y) - 0.05)
        n += 1


# ---------------------------------------------------------------- render-only context
# the game's terrain round the suggested placement, studs over the gully's floor: rows y -300..300, columns x -300..300, step 12
TERRAIN = """
45 38 25 24 22 20 19 19 18 17 16 15 15 14 14 15 16 17 16 16 16 16 15 15 16 16 6 2 3 3 3 16 16 17 17 17 17 17 11 13 17 17 17 17 17 18 19 19 19 16 16
45 40 25 24 22 19 18 19 19 18 17 16 15 14 14 15 16 17 16 16 17 17 16 15 16 16 6 2 2 2 3 16 17 17 17 9 7 8 11 18 17 17 16 16 17 17 16 17 17 17 16
45 41 26 25 22 20 19 20 20 19 17 16 16 16 15 15 15 15 15 16 17 18 16 16 16 15 3 2 2 2 2 3 3 4 5 7 15 16 17 17 17 17 16 16 16 15 15 16 17 16 16
44 43 28 24 24 22 20 20 19 19 19 18 17 16 15 15 15 15 14 15 16 16 15 14 15 15 2 2 2 2 5 16 17 18 18 19 18 17 18 18 17 18 17 16 15 14 15 16 16 16 16
47 45 31 25 25 24 22 21 20 19 20 18 17 16 16 16 16 15 15 15 16 15 15 14 14 12 2 2 2 2 7 16 17 18 19 19 18 18 18 17 17 17 17 16 15 15 15 15 16 17 16
50 48 38 28 27 26 24 23 22 20 19 18 17 15 15 16 16 15 16 15 16 15 14 14 14 9 2 2 2 2 11 16 18 18 19 19 19 18 18 17 16 16 16 15 14 14 14 15 16 16 15
53 50 47 38 29 26 26 25 23 22 19 17 16 16 16 16 16 15 16 17 17 15 13 14 14 2 2 2 2 2 16 18 18 18 18 19 18 18 17 16 16 14 14 14 14 15 14 15 16 19 21
56 52 49 48 42 33 28 26 24 22 20 18 17 17 16 16 17 17 16 17 16 15 14 14 14 2 2 2 2 2 17 18 18 18 18 18 17 17 17 16 14 13 14 14 14 15 15 15 18 24 27
60 55 52 50 49 44 36 28 24 24 21 20 19 18 17 16 17 17 18 18 16 15 15 14 13 2 2 2 2 2 17 17 18 18 18 17 17 17 17 16 14 14 14 14 14 14 16 16 20 27 28
63 58 55 53 51 47 45 38 27 24 23 22 21 19 18 18 18 18 19 19 18 17 16 16 5 1 1 2 2 10 16 16 17 18 17 18 18 18 19 17 16 15 15 15 15 16 16 17 20 26 27
65 60 59 57 56 52 49 46 37 25 23 22 22 19 19 18 19 19 19 18 17 17 17 16 1 0 0 1 2 15 17 18 17 17 17 18 19 19 19 18 17 16 16 15 16 17 17 18 18 24 26
66 63 61 61 60 56 53 50 45 33 24 22 22 21 19 19 18 19 19 18 17 17 17 16 0 -1 -1 0 0 16 18 17 17 17 17 17 18 18 18 18 18 16 17 16 17 18 18 18 17 19 22
67 64 62 62 61 60 56 53 46 43 31 23 23 22 20 19 19 19 18 18 17 17 17 16 0 0 0 0 0 15 18 16 16 17 17 17 17 17 18 17 17 16 16 16 17 18 18 18 17 17 17
68 68 66 64 62 61 59 54 51 47 40 27 23 22 22 20 18 18 18 18 17 16 17 15 1 1 1 1 0 18 17 16 16 17 17 17 16 16 17 18 18 17 16 16 17 18 18 18 17 17 18
68 68 67 66 64 63 62 58 54 51 45 33 24 23 21 20 18 17 17 18 17 16 16 12 1 1 1 1 1 18 17 17 16 17 16 16 17 17 17 17 17 17 16 16 17 18 18 18 18 18 18
68 67 67 66 65 64 63 60 56 53 47 36 24 22 21 19 18 16 16 17 17 18 16 13 1 1 1 1 2 18 18 17 16 15 16 16 17 17 18 18 17 18 17 17 18 18 18 18 18 19 19
68 68 68 67 66 65 63 61 58 55 48 40 26 22 21 20 18 17 16 17 17 17 16 9 1 1 1 1 3 4 6 10 14 17 17 17 18 18 18 18 17 16 16 16 16 17 17 17 18 18 19
69 69 68 68 68 66 64 62 60 55 47 42 30 22 22 21 19 17 16 17 16 16 17 6 1 1 1 1 10 18 18 17 16 17 17 18 19 18 18 18 18 17 16 15 15 16 16 17 18 18 19
71 70 71 70 69 69 67 65 59 53 50 46 33 22 21 21 20 18 16 16 16 16 16 1 0 1 1 1 15 18 18 18 19 18 18 17 18 17 17 17 17 16 15 15 14 14 16 18 19 20 21
73 73 73 72 72 72 69 65 59 54 51 46 38 24 21 21 20 18 16 16 16 15 15 0 0 1 0 0 17 18 18 18 19 19 18 18 17 16 16 16 16 16 15 14 14 16 18 20 21 22 23
74 74 74 74 74 74 72 67 60 56 53 49 44 29 22 21 21 19 17 16 16 16 16 0 0 1 0 0 17 18 18 19 19 19 18 17 16 15 15 15 16 16 16 16 16 19 21 22 22 24 24
74 73 74 74 76 77 73 67 61 57 54 52 47 36 25 22 22 20 17 16 15 16 17 0 0 1 1 0 16 17 18 19 18 18 18 18 17 16 16 15 16 16 17 18 20 22 23 25 28 30 33
74 74 75 76 78 77 71 65 61 59 57 55 48 42 28 24 23 20 17 16 16 16 16 0 0 0 0 1 16 17 18 18 18 18 18 18 18 16 16 15 15 17 18 20 22 23 26 36 44 46 49
77 77 76 79 78 74 70 65 63 62 59 57 53 47 37 26 24 21 19 16 16 16 17 0 0 0 0 0 15 16 17 17 18 18 19 19 18 17 16 16 16 18 20 23 24 25 38 48 50 53 54
79 80 81 79 76 72 70 68 67 65 62 58 55 48 42 28 24 22 20 18 16 17 16 1 0 0 0 0 16 16 16 17 18 19 20 19 18 17 16 16 18 20 22 23 24 36 50 54 56 56 57
79 77 77 75 73 70 70 70 69 67 63 60 56 52 45 29 24 23 20 18 16 17 16 1 0 0 0 0 15 15 15 17 17 18 19 19 18 18 18 19 20 22 22 23 32 49 56 58 59 59 60
76 73 72 70 68 68 70 72 70 68 64 60 55 52 46 29 23 22 21 18 17 16 16 1 0 0 0 2 16 16 15 17 17 18 18 18 19 21 21 21 22 22 23 32 44 55 59 61 62 62 64
72 69 68 66 66 68 70 70 68 67 65 60 56 51 47 32 23 22 21 19 17 16 16 1 0 0 0 2 15 14 14 15 16 17 18 18 20 21 22 22 22 23 33 44 51 59 63 64 64 66 68
67 66 66 68 68 68 70 70 70 68 67 63 58 52 48 38 25 22 21 20 18 16 17 10 0 0 0 8 15 14 14 14 15 18 19 21 22 23 23 22 25 38 47 51 58 63 67 68 67 68 71
63 63 66 70 70 70 73 75 76 74 71 67 60 53 50 46 33 22 21 19 18 16 16 16 4 0 4 16 16 15 15 16 17 20 21 22 23 23 23 27 39 51 53 57 61 67 71 71 71 71 74
62 64 68 73 75 75 77 80 84 81 75 68 62 55 52 49 43 27 21 20 18 17 15 17 18 18 18 16 16 16 16 17 18 21 22 23 22 24 30 41 50 55 58 61 65 72 75 75 75 75 78
64 67 72 76 79 80 83 86 88 85 78 69 64 58 55 50 47 33 21 20 18 16 16 16 17 17 17 16 16 18 18 20 20 21 22 23 28 34 42 50 53 58 62 66 71 77 78 78 78 78 81
67 70 74 78 79 82 86 89 87 85 80 74 66 61 57 52 48 40 23 20 18 16 15 15 16 16 16 16 18 20 21 21 21 22 23 28 38 44 47 53 56 61 66 70 76 79 80 79 78 79 81
69 72 76 79 81 84 88 86 85 83 78 70 64 63 60 56 50 45 30 21 19 16 15 16 16 16 17 18 19 21 22 22 22 23 28 36 41 49 54 57 60 65 69 75 80 79 80 79 78 80 82
70 73 77 80 83 86 85 82 81 81 76 68 63 63 63 60 54 48 36 22 19 18 16 16 15 17 18 19 20 22 22 22 23 29 35 38 44 50 56 60 64 68 72 77 77 76 77 78 78 79 82
70 74 78 80 84 85 82 79 79 78 76 70 66 65 64 63 59 53 42 27 20 19 19 17 16 17 18 20 21 22 21 24 31 36 38 42 46 52 58 61 63 68 71 74 74 74 75 76 77 79 82
72 75 79 80 83 86 81 77 76 76 75 72 68 67 66 64 61 56 48 33 21 20 19 17 17 18 19 20 21 21 24 34 39 39 42 47 52 57 61 62 64 67 71 71 71 73 74 74 76 79 81
74 77 80 82 83 85 82 79 77 75 73 71 69 68 66 63 59 57 49 40 26 21 20 18 18 19 21 21 21 23 35 41 44 46 50 53 58 63 64 63 64 67 68 68 69 73 74 75 77 80 83
79 79 80 83 84 85 83 80 78 74 71 71 69 68 66 62 59 57 54 46 34 22 21 19 18 20 21 22 26 38 44 46 50 55 59 61 62 66 66 65 66 65 64 64 67 72 74 76 78 81 85
81 81 82 83 84 87 84 81 78 74 71 69 68 67 65 62 59 57 54 47 40 26 20 20 20 20 24 32 42 46 49 53 58 62 63 63 63 67 68 67 66 65 64 64 68 73 76 78 80 82 84
81 80 80 83 83 85 85 82 79 76 72 68 66 64 63 61 59 57 55 50 45 34 25 22 23 32 41 47 48 52 55 59 64 66 66 65 65 66 66 64 64 65 65 66 71 75 78 80 81 83 85
82 81 80 81 80 81 83 82 78 76 72 68 64 63 61 60 58 56 55 50 46 44 40 39 44 47 47 53 56 59 61 64 66 67 67 67 67 66 65 64 64 66 66 66 71 75 78 80 82 85 86
83 82 82 81 78 78 80 82 78 76 72 68 63 62 62 61 58 56 56 51 49 47 46 47 48 49 52 56 60 61 63 65 66 68 69 69 68 68 68 67 67 67 66 67 70 74 76 80 85 86 85
82 81 81 80 78 78 78 78 79 78 74 68 66 66 65 63 59 57 57 56 53 52 50 49 51 54 56 60 62 63 64 65 67 69 69 69 68 69 70 70 70 69 68 69 71 73 76 82 86 83 82
83 80 79 78 76 76 76 74 72 71 74 74 72 72 70 67 63 60 59 58 57 56 54 54 56 58 61 64 64 65 66 67 68 68 68 68 69 71 72 72 71 68 67 69 72 74 77 83 83 81 80
84 82 79 76 73 72 72 71 69 68 71 76 78 77 74 72 68 65 62 59 58 59 60 60 61 63 63 64 65 66 68 70 70 69 69 71 72 72 72 71 68 66 66 68 70 73 78 84 81 80 78
85 83 80 75 70 67 68 68 67 66 69 73 77 79 77 74 72 69 65 61 60 61 62 62 63 62 63 65 68 69 70 72 71 69 69 71 72 73 71 68 66 66 66 69 71 73 79 83 80 79 77
83 80 77 73 67 62 62 65 65 65 67 71 76 79 79 77 75 75 72 67 64 64 63 63 62 62 64 67 71 72 72 70 70 70 69 70 72 73 72 68 66 65 68 71 72 74 80 81 78 78 78
80 77 74 70 66 61 61 62 62 64 66 71 76 78 79 78 78 78 77 77 73 70 67 65 64 65 68 70 72 71 70 69 70 70 71 72 73 73 73 70 64 64 67 70 71 74 79 78 78 77 77
76 73 70 66 63 62 61 61 62 65 67 71 74 78 78 77 80 80 78 77 78 76 72 68 66 66 68 70 71 70 69 70 73 74 74 74 74 73 72 70 66 64 65 66 66 70 76 77 76 76 77
72 69 65 62 60 60 61 62 63 66 68 71 74 78 77 78 81 80 78 77 77 77 74 70 66 65 66 68 69 71 72 74 77 77 76 76 74 72 71 71 69 66 65 65 65 69 74 77 77 77 79
"""
TG = [[float(v) for v in row.split()] for row in TERRAIN.strip().split('\n')]


def ctx_z(x, y):
    i, j = max(0.0, min(49.999, (x + 300) / 12)), max(0.0, min(49.999, (y + 300) / 12))
    a, b_ = int(i), int(j)
    u, v = i - a, j - b_
    return ((TG[b_][a] * (1 - u) + TG[b_][a + 1] * u) * (1 - v) + (TG[b_ + 1][a] * (1 - u) + TG[b_ + 1][a + 1] * u) * v)


def bear(x, y, rz, s=1.0, m='c_bear'):
    with place((x, y, ground_z(x, y)), rz=rz):
        with scaled(s):
            hull(m, [(sx * 1.35, yy, z) for sx in (-1, 1) for yy, z in ((-2.2, 2.0), (2.3, 1.9), (-2.0, 4.2), (2.2, 3.9))] + [(0, -1.4, 5.1), (0, 1.8, 4.5), (0, 3.0, 3.0)])
            hull(m, [(sx * 0.85, yy, z) for sx in (-1, 1) for yy, z in ((-2.0, 2.9), (-3.7, 2.9), (-3.6, 4.5), (-2.0, 4.9))])
            hull('c_bear2', [(sx * 0.42, yy, z) for sx in (-1, 1) for yy, z in ((-3.5, 2.9), (-4.7, 2.9), (-4.6, 3.6), (-3.5, 3.9))])
            box('c_nos', (0, -4.72, 3.5), (0.45, 0.2, 0.3))
            for sx in (-1, 1):
                blob(m, (sx * 0.72, -2.8, 4.85), (0.34, 0.2, 0.36), 3, 7)
                for yy in (-1.5, 1.6):
                    limb(m, (sx * 0.95, yy, 2.6), (sx * 1.0, yy - 0.15, 0), 0.72, 0.55, 6)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    f = 6.0
    for i in range(-50, 50):
        for j in range(-50, 50):
            x, y = i * f, j * f
            c = [(x, y), (x + f, y), (x + f, y + f), (x, y + f)]
            if all(edge_k(px, py) < 0.985 for px, py in c):
                continue
            q = []
            for px, py in c:
                z = ctx_z(px, py)
                k = edge_k(px, py)
                if k < 1.25:                    # meets the model's edge
                    g = ground_z(px, py) if k < 1 else ground_z(px / k, 1 + (py - 1) / k)
                    z += (g - 0.25 - z) * (1 - smooth((k - 1.0) / 0.25))
                    if k < 0.985:
                        z -= 1.5
                q.append((px, py, z))
            steep = max(p[2] for p in q) - min(p[2] for p in q) > 6.5
            fl = max(p[2] for p in q) < 3
            road = fl and abs(x + f / 2) < 5 + 2 * math.sin(y * 0.05)
            face('c_cliff' if steep else ('c_road' if road else rr.choice(('c_g1', 'c_g2', 'c_g3') if fl else ('c_g1', 'c_g2'))), q, (0, 0, 1))
    k = 0
    while k < 230:
        a, d = rr.uniform(0, math.tau), rr.uniform(74, 290)
        x, y = math.cos(a) * d, math.sin(a) * d
        if edge_k(x, y) < 1.05 or (y < -40 and ctx_z(x, y) < 13) or (y < -66 and abs(x) < 95 and k % 5):
            k += 0 if rr.random() < 0.8 else 1
            continue
        z = ctx_z(x, y)
        h = rr.uniform(24, 42) * (0.7 if y < -60 and abs(x) < 90 else 1)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.3), 1.0, 0.7, 5)
        for q in range(3):
            cyl('c_pine' if (k + q) % 2 else 'c_pine2', (x, y, z + h * (0.18 + 0.25 * q)), h * (0.22 - 0.05 * q), h * 0.4, 6, 0.0, (0, 0, rr.uniform(0, 1)))
        k += 1
    for k in range(12):
        x = -1500 + k * 270 + rr.uniform(-60, 60)
        y = 1300 + rr.uniform(-150, 150)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(230, 320), rr.uniform(260, 400), 6, 0.0, (0, 0, k * 0.4))
    for (fx, fy, frz) in (() if '--pv' in argv else ((2.4, -50.0, 0.1), (3.6, 32.0, 0.0), (7.5, -21.0, 0.6))):
        with place((fx, fy, ground_z(fx, fy)), rz=frz), scaled(1 / 1.7):      # a player, 5 studs tall in the game's scale
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    if '--pv' not in argv:
        bear(-6.5, -10.5, -0.2, 0.95)
        bear(14.4, -21.5, 1.9, 0.9)
        bear(33.5, -16.0, -1.0, 0.9)



HAZE = '#6F90A6'


def material(name, haze=False):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = m.node_tree.nodes.get('Principled BSDF')
        c = lin(ALLPAL[name])
        p.inputs['Base Color'].default_value = (*c, 1)
        p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
        p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
        if name in EMIT:
            p.inputs['Emission Color'].default_value = (*c, 1)
            p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def add_mist():
    """Render only (after the export): haze by distance, thicker near the gully's bottom, in every material."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.node_tree.nodes.get('haze'):
            continue
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        bs = N['Principled BSDF']
        cam, geo, sep = N.new('ShaderNodeCameraData'), N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeSeparateXYZ')
        L.new(geo.outputs['Position'], sep.inputs[0])

        def mth(op, a, b_=None):
            n = N.new('ShaderNodeMath')
            n.operation = op
            for i, v in enumerate((a, b_)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]
        low = mth('EXPONENT', mth('MULTIPLY', mth('MAXIMUM', sep.outputs['Z'], 0.0), -0.16))
        dens = mth('ADD', mth('MULTIPLY', low, 0.0015), 0.0007)
        fac = mth('MINIMUM', mth('SUBTRACT', 1.0, mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', cam.outputs['View Distance'], dens), -1.0))), 0.86)
        em = N.new('ShaderNodeEmission')
        em.name = 'haze'
        em.inputs['Color'].default_value = (*lin(HAZE), 1)
        em.inputs['Strength'].default_value = 0.42
        lp = N.new('ShaderNodeLightPath')
        mix = N.new('ShaderNodeMixShader')
        L.new(mth('MULTIPLY', fac, lp.outputs['Is Camera Ray']), mix.inputs[0])
        L.new(bs.outputs[0], mix.inputs[1])
        L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs['Surface'])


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
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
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
    stops = [(0.0, '#8E8A92'), (0.05, '#6E7A92'), (0.16, '#475876'), (0.4, '#283654'), (1.0, '#141C32')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.6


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
    sc.view_settings.exposure = float(arg('--exposure', '1.0'))
    setup_world()
    suns = (('sun', 3.6, (1.0, 0.74, 0.52), (41, 0, 2)), ('fill', 1.5, (0.52, 0.70, 1.0), (50, 0, -58)))
    if '--pv' in argv:                         # the light of tools/swiat/podglad_gracza.py
        nt = sc.world.node_tree
        nt.nodes.clear()
        bg = nt.nodes.new('ShaderNodeBackground')
        nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.42, 0.55, 0.78, 1), 0.75
        sc.view_settings.exposure = 0.3
        suns = (('sun', 3.2, (1, 0.86, 0.68), (50, 0, -40)),)
        LIGHTS.clear()
    for name, e, col, rot in suns:
        L = bpy.data.lights.new(name, 'SUN')
        L.energy, L.color, L.angle = e, col, 0.05
        o = bpy.data.objects.new(name, L)
        o.rotation_euler = Euler([math.radians(v) for v in rot], 'XYZ')
        sc.collection.objects.link(o)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, col, 0.8
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((1.0, -70.0, 9.0), (-1.0, 0.0, 9.5), 23, 'PERSP'),           # (1) the road view: the way in
        ((3.5, -36.0, 7.5), (-5.0, 10.0, 6.5), 19, 'PERSP'),          # (2) inside: the plaza, the hollow trunk, the bee tree
        ((4.0, 17.0, 6.6), (8.0, 54.0, 7.4), 21, 'PERSP'),            # (3) the Elite's lair
        ((6.0, -118.0, 104.0), (2.0, -1.0, 4.0), 32, 'PERSP'),        # (4) from above
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down check: --shots 5 --out <dir>, not committed
    ]
    if arg('--dbg'):     # scratch close-up: --dbg x,y,z,tx,ty,tz,lens several with ';' (<ver>_dbgN.png)
        v = [[float(c) for c in q.split(',')] for q in arg('--dbg').split(';')]
        shots = [(tuple(q[0:3]), tuple(q[3:6]), q[6], 'PERSP') for q in v]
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
        out = arg('--out', HERE)
        sc.render.filepath = os.path.join(out, '%s_%s.png' % (VER, 'dbg%d' % i if arg('--dbg') else i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    rocks()
    brook()
    fallen()
    trees()
    seat()
    small()
    sc = bpy.context.scene
    model = bpy.data.collections.new('gawra_czarnych')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %2d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    # the plaza and the way in are flat and empty; the ramps and the trunk's top can be walked (nothing above them)
    dg = bpy.context.evaluated_depsgraph_get()

    def probe(name, pts, top, tol):
        bad = set()
        for x, y, z in pts:
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, z + top)), Vector((0, 0, -1)))
            if not hit or abs(loc.z - z) > tol:
                bad.add((round(x), round(y), ob.name if ob else None, round(loc.z - z, 1)))
        print('OPEN', name, 'ok' if not bad else sorted(bad, key=str)[:14])
    probe('plaza', [(PLAZA[0] + r * math.cos(a), PLAZA[1] + r * math.sin(a), 0) for r in (0, 4, 8, 12, 14) for a in [i * math.tau / 24 for i in range(24)]], 9.5, 0.2)
    probe('way in', [(x + PLAZA[0] * (y + 48) / 22 if y > -48 else x, y, 0) for y in range(-64, -20, 2) for x in (-4, -2, 0, 2, 4)], 12, 0.2)
    for i, (hw, P) in enumerate(RAMPS):
        pts = []
        for a, b_ in zip(P, P[1:]):
            L = math.hypot(b_[0] - a[0], b_[1] - a[1])
            for t in [k / 8 for k in range(9)]:
                for o in (-2, 0, 2):
                    pts.append((a[0] + (b_[0] - a[0]) * t - (b_[1] - a[1]) / L * o, a[1] + (b_[1] - a[1]) * t + (b_[0] - a[0]) / L * o, a[2] + (b_[2] - a[2]) * t))
        probe('ramp %d' % i, pts, 7.5, 1.3)
    probe('elite', [(7.7 + r * math.cos(a), 37.1 + r * math.sin(a), 0) for r in (0, 3, 6, 9, 10.6) for a in [i * math.tau / 24 for i in range(24)]], 9.0, 0.35)
    probe('lair', [(x, y, 0.3) for x in (3, 5, 8, 11, 13) for y in (48, 50)], 8.0, 0.7)
    probe('plaza to elite', [(-1 + 7 * t + o, -13 + 40 * t, 0) for t in [k / 14 for k in range(15)] for o in (-6, -3, 0, 3, 6)], 9.0, 0.35)
    dl = (Vector(LOG[1]) - Vector(LOG[0])).normalized()
    probe('through the log', [(LOG[0][0] + dl.x * s + dl.y * o, LOG[0][1] + dl.y * s - dl.x * o, 0.4) for s in (2, 6, 10, 20, 25, 29) for o in (-3.5, 0, 3.5)], 8.0, 0.7)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        if '--pv' not in argv:
            add_mist()
        render_all()


main()
