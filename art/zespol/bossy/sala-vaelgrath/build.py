"""Vaelgrath's Lair (bossy.sala-vaelgrath): the hall of the final boss, built inside the skeleton of an ancestor dragon.

The dragon that made this lair is long dead and many times larger than Vaelgrath: its spine runs along the ridge of the
glacier vault, its ribs come down the east and west walls like the arches of a cathedral, the neck swings aside round
the hole in the dome and ends in a colossal skull in the north, jaws open. The nest lies in the lower jaw, under the
hole, in a beam of aurora light; a frozen cascade full of gold spills over the jaw to the floor. Between the ribs:
hoard in blocks of clear ice, adventurers frozen mid-step, a crown of ice spikes. Four dragon-claw braziers.

Units: 1 = 1 stud. Origin = the middle of the fight = game (0, 0, -10). Blender (x, y, z) -> game (x, z, -y - 10).
Everything repeated is one mesh placed many times (INST). The cave itself (collection TLO) is only for the renders.

    python3 build.py [--ver v3] [--no-render] [--shots 1234] [--res 50] [--samples 28] [--cam x,y,z,tx,ty,tz,lens]
"""
import math
import os
import random
import sys

import bpy
import bmesh  # after bpy (it registers bmesh)
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v3')
OUT = arg('--out', HERE)
PRE = 'vaelgrath_'

# name: (hex, roughness, metallic, emission, alpha, Roblox material)
PAL = {
    'kosc': ('#A9A08C', 0.85, 0, 0, 1, 'Limestone'),
    'kosc_ciemna': ('#5F5B54', 0.92, 0, 0, 1, 'Limestone'),
    'kosc_cien': ('#0B0E13', 0.95, 0, 0, 1, 'Slate'),
    'kiel': ('#CFC6AE', 0.5, 0, 0, 1, 'SmoothPlastic'),
    'rog': ('#6E675C', 0.6, 0, 0, 1, 'Slate'),
    'lod': ('#3F6E8C', 0.18, 0, 0, 1, 'Ice'),
    'lod_jasny': ('#7FB2CC', 0.2, 0, 0, 1, 'Ice'),
    'lod_szklo': ('#4C86A6', 0.08, 0, 0, 0.17, 'Glass'),
    'jajo': ('#3F93AE', 0.25, 0, 0.12, 1, 'Glass'),
    'zloto': ('#C99B3F', 0.45, 0.25, 0, 1, 'Metal'),
    'zloto_ciemne': ('#7D5C26', 0.5, 0.25, 0, 1, 'Metal'),
    'stal': ('#8C99A4', 0.5, 0.25, 0, 1, 'Metal'),
    'zelazo': ('#2A2A2E', 0.6, 0.4, 0, 1, 'CorrodedMetal'),
    'sylwetka': ('#A9B2B8', 0.9, 0, 0, 1, 'SmoothPlastic'),
    'zbroja': ('#526476', 0.7, 0, 0, 1, 'Metal'),
    'kolec': ('#52758C', 0.18, 0, 0, 1, 'Ice'),
    'kolec_jasny': ('#92B6CC', 0.2, 0, 0, 1, 'Ice'),
    'lod_sciana': ('#5F7485', 0.7, 0, 0, 1, 'Ice'),
    'szczelina': ('#14202B', 0.95, 0, 0, 1, 'Slate'),
    'oko': ('#4FE6FF', 0.9, 0, 2.6, 1, 'Neon'),
    'platek': ('#DCE6EE', 0.7, 0, 0, 1, 'SmoothPlastic'),
    'tafla': ('#212D38', 0.95, 0, 0, 1, 'Ice'),
    'tafla_b': ('#273441', 0.95, 0, 0, 1, 'Ice'),
    'pekniecie': ('#34454F', 0.95, 0, 0, 1, 'Ice'),
    'mokra': ('#22303E', 0.95, 0, 0, 1, 'Slate'),
    'ogien': ('#FF6A08', 0.9, 0, 0.9, 1, 'Neon'),
    'ogien_j': ('#FF9A2A', 0.9, 0, 1.3, 1, 'Neon'),
    # background only
    'c_man': ('#7C88A6', 0.8, 0, 0, 1, ''),
    'c_smok': ('#46617C', 0.6, 0, 0, 1, ''),
    'c_oko': ('#9FE8FF', 0.6, 0, 6, 1, ''),
    't_cios': ('#FF8A2A', 0.9, 0, 1.6, 1, ''),
    't_cios2': ('#FF7A1E', 0.9, 0, 0.8, 0.45, ''),
    't_mroz': ('#5FC4FF', 0.9, 0, 1.6, 1, ''),
    't_mroz2': ('#48AEF0', 0.9, 0, 0.7, 0.45, ''),
    'c_snieg': ('#DDF4FF', 0.9, 0, 1.6, 1, ''),
}
R = random.Random(100)
BM = {}
INST = {}
G = 'x'
XF = Matrix.Identity(4)
N3 = noise.noise


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


# ---------------------------------------------------------------------------------------------- geometry helpers
def group(name, inst=None):
    """Start an object; inst = [((x, y, z), rot z in degrees, (sx, sy, sz))] or None = once, in place."""
    global G
    G = name
    BM[name] = {}
    INST[name] = inst


def tgt(m):
    return BM[G].setdefault(m, bmesh.new())


def faces(m, pts, fs):
    b = tgt(m)
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    for f in fs:
        if len(set(f)) > 2:
            try:
                b.faces.new([vs[i] for i in f])
            except ValueError:
                pass


class place:
    def __init__(self, c=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = Matrix.Translation(Vector(c)) @ Euler([math.radians(a) for a in (rx, ry, rz)]).to_matrix().to_4x4() \
            @ Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def hull(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.verts.index_update()
    faces(m, [v.co for v in b.verts], [[v.index for v in f.verts] for f in b.faces])
    b.free()


def box(m, c, s, rot=(0, 0, 0)):
    with place(c, rx=rot[0], ry=rot[1], rz=rot[2]):
        hull(m, [(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    with place(c, rx=rot[0], ry=rot[1], rz=rot[2]):
        hull(m, pts)


def limb(m, a, b, r1, r2, n=6):
    a, b = Vector(a), Vector(b)
    d = b - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * i / n
        pts.append(M @ Vector((r1 * math.cos(an), r1 * math.sin(an), 0)))
        pts.append(M @ Vector((r2 * math.cos(an), r2 * math.sin(an), d.length)))
    hull(m, pts)


def tube(m, path, radii, n=8, up=(0, 1, 0), flat=1.0, cap=True, tip=False, mats=None):
    """Swept tube; `up` = fixed binormal hint, flat = width along it relative to the radius across."""
    P = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        bi = Vector(up)
        bi = (bi - t * bi.dot(t)).normalized()
        nn = bi.cross(t).normalized()
        rings.append([p + nn * radii[i] * math.cos(2 * math.pi * k / n) + bi * radii[i] * flat *
                      math.sin(2 * math.pi * k / n) for k in range(n)])
    last = len(P) - 1
    for i in range(last):
        mm = mats(i) if mats else m
        if tip and i == last - 1:
            faces(mm, rings[i] + [P[-1]], [(k, (k + 1) % n, n) for k in range(n)])
        else:
            faces(mm, rings[i] + rings[i + 1], [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)])
    if cap:
        faces(mats(0) if mats else m, rings[0], [tuple(reversed(range(n)))])
        if not tip:
            faces(mats(last - 1) if mats else m, rings[-1], [tuple(range(n))])


def spline(ctrl, k=6):
    """Catmull-Rom through control points; returns points (any dimension)."""
    C = [np.array(c, float) for c in ctrl]
    C = [2 * C[0] - C[1]] + C + [2 * C[-1] - C[-2]]
    out = []
    for i in range(1, len(C) - 2):
        a, b, c, d = C[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t +
                              (3 * b - a - 3 * c + d) * t ** 3))
    out.append(C[-2])
    return out


def spike(m, c, h, r, lean=(0, 0), n=5, seed=0, bottom=-0.6):
    """Faceted ice crystal: an irregular prism that narrows into a chisel point."""
    rr = random.Random(seed)
    pts = []
    a0 = rr.uniform(0, 6.28)
    k1 = rr.uniform(0.5, 0.66)
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rr.uniform(-0.22, 0.22)) / n
        q = r * rr.uniform(0.85, 1.12)
        pts.append((c[0] + q * math.cos(a), c[1] + q * math.sin(a), c[2] + bottom))
        w = q * 0.74
        pts.append((c[0] + lean[0] * k1 + w * math.cos(a), c[1] + lean[1] * k1 + w * math.sin(a), c[2] + h * k1 * rr.uniform(0.86, 1.1)))
    pts.append((c[0] + lean[0], c[1] + lean[1], c[2] + h))
    hull(m, pts)


def rock(m, c, s, seed, n=12):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.4, 0.4)
        q = math.sqrt(1 - z * z)
        k = rr.uniform(0.8, 1.08)
        pts.append((c[0] + q * math.cos(a) * k * s[0], c[1] + q * math.sin(a) * k * s[1], c[2] + z * k * s[2]))
    hull(m, pts)


# ---------------------------------------------------------------------------------------------- sculpting (SDF)
class Sdf:
    """Smooth union / carve of primitives on a grid, then surface nets + decimation (numpy only)."""

    def __init__(self, lo, hi, h):
        self.lo, self.h = np.array(lo, float), h
        n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1
        ax = [lo[i] + np.arange(n[i]) * h for i in range(3)]
        self.X, self.Y, self.Z = np.meshgrid(*ax, indexing='ij')
        self.F = np.full(self.X.shape, 1e3)

    def ell(self, c, r, rot=None, mirror=True):
        X = np.abs(self.X) if mirror else self.X
        p = np.stack([X - c[0], self.Y - c[1], self.Z - c[2]], -1)
        if rot:
            M = np.array(Euler([math.radians(a) for a in rot]).to_matrix())
            p = p @ M
        q = p / np.array(r)
        k0 = np.linalg.norm(q, axis=-1)
        k1 = np.linalg.norm(q / np.array(r), axis=-1) + 1e-9
        return k0 * (k0 - 1) / k1

    def cone(self, a, b, ra, rb, mirror=True, sq=(1, 1, 1)):
        X = np.abs(self.X) if mirror else self.X
        s = np.array(sq, float)
        p = np.stack([X, self.Y, self.Z], -1) * s
        a, b = np.array(a, float) * s, np.array(b, float) * s
        d = b - a
        t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)

    def path(self, pts, k=2.0, mirror=True):
        out = None
        for (a, ra), (b, rb) in zip(pts, pts[1:]):
            d = self.cone(a, b, ra, rb, mirror)
            out = d if out is None else self.smin(out, d, k)
        return out

    @staticmethod
    def smin(a, b, k):
        h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
        return b + (a - b) * h - k * h * (1 - h)

    def add(self, d, k=3.0):
        self.F = self.smin(self.F, d, k)

    def cut(self, d, k=1.5):
        self.F = -self.smin(-self.F, d, k)

    def mesh(self, target, paint):
        F, h = self.F, self.h
        s = F < 0
        n = F.shape
        cells = tuple(k - 1 for k in n)
        acc = np.zeros(cells + (3,))
        cnt = np.zeros(cells)
        off = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]

        def corner(A, o):
            return A[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]

        for o in off:
            for ax in range(3):
                if o[ax]:
                    continue
                q = list(o)
                q[ax] = 1
                fa, fb = corner(F, o), corner(F, q)
                x = (fa < 0) != (fb < 0)
                t = np.where(x, fa / np.where(x, fa - fb, 1), 0)
                p = np.zeros(cells + (3,))
                for i in range(3):
                    p[..., i] = o[i]
                p[..., ax] += t
                acc += p * x[..., None]
                cnt += x
        idx = np.full(cells, -1)
        w = np.argwhere(cnt > 0)
        idx[tuple(w.T)] = np.arange(len(w))
        V = self.lo + (w + acc[tuple(w.T)] / cnt[tuple(w.T)][:, None]) * h
        quads = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            sl = [slice(None)] * 3
            sl[ax] = slice(0, n[ax] - 1)
            sh = [slice(None)] * 3
            sh[ax] = slice(1, n[ax])
            a, b = s[tuple(sl)], s[tuple(sh)]
            e = np.argwhere(a != b)
            ok = (e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] < n[v] - 1)
            e = e[ok]
            du, dv = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
            q = np.stack([idx[tuple((e - du - dv).T)], idx[tuple((e - dv).T)], idx[tuple(e.T)],
                          idx[tuple((e - du).T)]], 1)
            fl = b[tuple(e.T)]
            q[fl] = q[fl][:, ::-1]
            quads.append(q)
        Q = np.concatenate(quads)
        me = bpy.data.meshes.new('sdf')
        me.from_pydata(V.tolist(), [], Q.tolist())
        half = bmesh.new()                      # one half only, mirrored below: the skull must be symmetric
        half.from_mesh(me)
        bmesh.ops.bisect_plane(half, geom=half.verts[:] + half.edges[:] + half.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
        half.to_mesh(me)
        half.free()
        ob = bpy.data.objects.new('sdf', me)
        bpy.context.scene.collection.objects.link(ob)
        md = ob.modifiers.new('d', 'DECIMATE')
        md.ratio = target / 2 / tri(me)
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        groups = {}
        for f in ev.polygons:
            groups.setdefault(paint(f.center, f.normal, self), []).append(list(f.vertices))
        co = [Vector((0.0 if abs(v.co.x) < 0.05 else v.co.x, v.co.y, v.co.z)) for v in ev.vertices]
        for m, fs in groups.items():
            used = sorted({i for f in fs for i in f})
            mp = {o: i for i, o in enumerate(used)}
            faces(m, [co[i] for i in used], [[mp[i] for i in f] for f in fs])
            faces(m, [Vector((-co[i].x, co[i].y, co[i].z)) for i in used], [[mp[i] for i in reversed(f)] for f in fs])
        bpy.data.objects.remove(ob)

    def at(self, p):
        i = np.clip(np.round((np.array(p) - self.lo) / self.h).astype(int), 0, np.array(self.F.shape) - 1)
        return self.F[tuple(i)]


def bone_paint(frost=0.8, cut=0.42, reach=4.0, dark=None):
    def paint(c, n, sd):
        if dark and any(dark(c)):
            return 'kosc_cien'
        occ = sd.at(Vector(c) + n * reach) / reach + N3(Vector(c) * 0.13) * 0.18
        if occ < cut * 0.35:
            return 'kosc_cien' if dark else 'kosc_ciemna'
        if occ < cut + 0.12:
            return 'kosc_ciemna'
        if n.z > frost + N3(Vector(c) * 0.09) * 0.3:
            return 'kiel'
        return 'kosc'
    return paint


# ---------------------------------------------------------------------------------------------- the ancestor
UP = 5.0   # the skull is lifted over the jaw
HEAD = Matrix.Translation((0, 3.5, 13)) @ Matrix.Diagonal((1.26, 1.0, 1.04, 1.0)) @ Matrix.Translation((0, 0, -13))


SOCK = ((20.5, 116, 55.0 + UP), (11.4, 16, 5.8), (0, -36, 18))      # socket: centre, radii, rotation (skull space)


def fang(p, L, r, lean=(0, 0), down=True, m='kiel'):
    s = -1 if down else 1
    x, y, z = p
    pts = [(x, y, z - s * r * 0.9), (x + lean[0] * 0.25, y + lean[1] * 0.25, z + s * L * 0.45), (x + lean[0], y + lean[1], z + s * L)]
    tube(m, pts, [r, r * 0.72, 0], n=5, up=(0, 1, 0.01), tip=True, cap=False)


def skull():
    global XF
    XF = HEAD
    skull_parts()
    XF = Matrix.Identity(4)


def skull_parts():
    global XF
    group('czaszka')
    z = UP
    s = Sdf((-46, 82, 24 + z), (46, 150, 84 + z), 0.8)

    def Y(y):       # the muzzle, 15 % longer than in v2
        return 126 - (126 - y) * 1.17

    # long wedge of the muzzle: flat on top, wide at the lips, rising to the brow
    s.add(s.cone((0, 128, 50 + z), (0, Y(100), 38.5 + z), 13, 5.2, sq=(0.7, 1, 1)), 1)
    s.add(s.cone((8, Y(103), 38 + z), (23, 127, 39.5 + z), 5.0, 6.4), 4)                       # lips
    s.add(s.ell((0, 137, 57 + z), (27, 12, 12)), 4)                                       # low, broad cranium
    s.add(s.path([((22, 125, 40 + z), 5), ((33, 131, 42 + z), 5), ((39, 142, 47 + z), 5)]), 3)     # cheek arch
    s.add(s.path([((36, 134, 44 + z), 3.4), ((33, 128, 54 + z), 3.4), ((31, 125, 63 + z), 3.6)]), 2.5)   # bar behind the eye
    s.add(s.path([((2.6, Y(103), 40.5 + z), 2.0), ((6.5, 110, 49 + z), 3.6), ((17, 113.5, 61 + z), 4.4), ((29, 121, 69.5 + z), 4.6),
                  ((36, 130, 72 + z), 4.0)]), 1.6)                                        # brow: inner end low and hooded, running up into the horn
    s.add(s.path([((0, 117, 58 + z), 2.0), ((0, 127, 66 + z), 2.6), ((0, 140, 72 + z), 1.0)]), 2)  # crest
    s.add(s.cone((24, 135, 62 + z), (34, 132, 69.5 + z), 9, 7.6), 3)                      # bone stump under each horn
    s.add(s.cone((0, 136, 65 + z), (0, 146, 69 + z), 7, 6.5), 3)                          # occiput, where the neck goes in
    s.add(s.ell((5.4, Y(99), 42 + z), (4.2, 5.4, 3.2)), 1.6)                                 # nose bosses
    s.add(s.ell((20, 130, 55 + z), (15, 9, 14)), 2)                                       # solid bone behind the sockets
    s.cut(s.ell(SOCK[0], SOCK[1], SOCK[2]), 0.8)                                          # eye sockets: deep, blind, slanted
    s.cut(s.ell((6.6, Y(94.6), 42.6 + z), (1.2, 5.5, 2.7), (0, 48, 16)), 0.7)                  # nostrils
    s.cut(s.ell((0, 126, 29 + z), (17, 22, 9)), 2.5)                                      # palate
    M = Euler([math.radians(a) for a in SOCK[2]]).to_matrix().transposed()

    NOST = Euler([math.radians(a) for a in (0, 48, 16)]).to_matrix().transposed()

    def socket(c):
        p = M @ (Vector((abs(c.x), c.y, c.z)) - Vector(SOCK[0]))
        yield sum((p[i] / (SOCK[1][i] * 1.05)) ** 2 for i in range(3)) < 1
        q = NOST @ (Vector((abs(c.x), c.y, c.z)) - Vector((6.6, Y(94.6), 42.6 + z)))
        yield (q.x / 1.45) ** 2 + (q.y / 5.7) ** 2 + (q.z / 2.95) ** 2 < 1

    s.mesh(3800, bone_paint(dark=socket))
    for sx in (-1, 1):
        for k, (x, y, L, r) in enumerate(((3.0, 97.8, 6, 1.4), (9.0, 100, 15, 2.6), (12.6, 106.5, 7, 1.6), (16, 112, 11, 2.1),
                                          (19.2, 117.5, 7, 1.7), (22.4, 123, 9, 1.8), (25, 128.5, 5, 1.4))):
            fang((sx * x, Y(y) + 1.0, 36.6 + z + (k > 2) * 0.3), L + 1.6, r, (sx * 0.8, 1.2 if k != 1 else 2.4))

    # one small sharp glint in each socket (Neon, its own object so the game can make it flare)
    e = HEAD @ Vector((20.0, 117.5, 54.6 + z))
    XF_ = Matrix.Identity(4)
    group('oko', [((e.x, e.y, e.z), 0, (1, 1, 1)), ((-e.x, e.y, e.z), 180, (1, 1, 1))])
    XF = XF_
    with place(ry=-30):
        hull('oko', [(-3.3, 0, -0.1), (3.3, 0, 0.1), (0.9, 0, 0.42), (-0.9, 0, -0.42), (0, -0.5, 0), (0, 0.5, 0)])
    XF = HEAD

    group('rogi')
    for sx in (-1, 1):
        c = spline([(35, 132, 70 + z, 6.8), (42.5, 126, 71.5 + z, 6.8), (47, 114, 65 + z, 6.2), (47, 100, 60 + z, 5.2),
                    (46, 86, 61.5 + z, 3.6), (43.5, 75, 68.5 + z, 0.1)], 4)
        ring = [Vector((sx * a, b, q + z)) for a, b, q in ((34.0, 133.0, 69.2), (37.2, 130.4, 71.0), (39.6, 128.4, 71.5), (41.4, 126.9, 71.5))]
        tube('kosc', ring, [8.2, 9.9, 9.3, 7.0], n=9, up=(0, 0.3, 1))            # bone collar round the root
        rad = [p[3] * (1.12 if i % 2 else 0.94) for i, p in enumerate(c)]
        tube('rog', [(sx * p[0], p[1], p[2]) for p in c], rad, n=8, up=(0, 0.3, 1), tip=True,
             mats=lambda i: 'rog' if i < 15 else 'kiel')
        for (a, b, r) in (((33, 133, 48 + z), (52, 126, 50 + z), 3.4), ((35, 134, 40 + z), (50, 124, 37 + z), 2.6)):
            tube('rog', [(sx * a[0], a[1], a[2]), (sx * (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + 1.5),
                         (sx * b[0], b[1], b[2])], [r, r * 0.7, 0], n=6, up=(0, 0, 1), tip=True)

    group('zuchwa')
    s = Sdf((-44, 74, 4), (44, 146, 46), 0.8)
    s.add(s.path([((36, 138, 41), 4.5), ((35, 128, 26.5), 5.2), ((31, 112, 18.6), 4.6), ((22, 95, 16.8), 3.9),
                  ((9, 85.5, 16.6), 3.7), ((0, 82, 16.6), 3.6)], 3), 1)
    s.add(s.path([((0, 80.5, 13), 1.9), ((8, 83, 12.6), 1.9), ((20.5, 92, 12.4), 1.8), ((29.5, 106, 13.2), 1.6)], 2), 1.6)
    s.add(s.path([((8, 83.5, 13), 2.2), ((9.5, 79.8, 8.5), 0.5)]), 1.5)      # chin horns
    s.add(s.ell((13.5, 85.5, 19), (3.6, 3.6, 3.4)), 2)
    s.mesh(2100, bone_paint(0.72))
    for sx in (-1, 1):
        for (x, y, zz, L, r) in ((4.2, 82.2, 20, 6, 1.5), (13.4, 84.6, 20.5, 13.5, 2.5), (20.2, 91.5, 20, 6, 1.6), (24.6, 98, 20.4, 8.5, 1.9),
                                 (28.4, 105, 21.0, 6, 1.6), (31.6, 112.6, 22.6, 7, 1.6)):
            fang((sx * x, y, zz), L, r, (sx * 0.8, 0.5), down=False)


def ceil_h(x, y):
    """The proposed vault (arena dome h 66, apse `flat` h 92, falling only by its walls) without noise."""
    a = 66 * (1 - 0.4 * min(1.2, (x * x + y * y) / 118 ** 2))
    d = (x * x + (y - 94) ** 2) / 71 ** 2
    return max(a, 92 * (1 - 0.3 * d ** 4) if d < 1.1 else 0)


RIB_Y = (-57.0, -35.5, -14.0, 7.5, 29.0)
RIB_BROKEN = 51.0


def spine():
    """Vertebrae every 10.75 (a rib on every second one), then the neck: west of the hole, down into the back of the skull."""
    inst = [((0, -67.75 + 10.75 * i, ceil_h(0, -67.75 + 10.75 * i) * 1.0 - 2.5), 0, (1, 0.9, 1)) for i in range(9)]
    x, y, z = inst[-1][0]
    P = [Vector(p) for p in spline([(x, y, z), (-5, y + 12, 57.5), (-16, 44, 60), (-26.5, 60, 64.5), (-31.5, 79, 68.5), (-29, 98, 72),
                                    (-20, 115, 76.8), (-9, 131, 82), (0, 143, 77)], 12)]
    run, step = 0.0, 9.4
    pts = []
    for a, b in zip(P, P[1:]):
        run += (b - a).length
        if run >= step:
            run -= step
            pts.append((b.copy(), (b - a).normalized()))
    for i, (p, d) in enumerate(pts):
        k = 0.92
        inst.append((tuple(p), (math.degrees(math.asin(d.z)), 0, math.degrees(math.atan2(d.y, d.x)) - 90), (k * (0.8 if i > 1 else 0.9), k * 0.86, k * 0.8)))
    group('kreg', inst)
    # one vertebra, seen from below: a spool with a keel and two wings
    with place((0, 0, 0)):
        tube('kosc', [(0, -6.0, 0), (0, -4.4, 0), (0, 0, 0.4), (0, 4.4, 0), (0, 6.0, 0)], [4.4, 5.0, 3.4, 5.0, 4.4], n=8, up=(0, 0, 1),
             mats=lambda i: 'kosc' if i in (0, 3) else 'kosc_ciemna')
        hull('kosc', [(x, y, z) for x, y, z in ((-0.8, -3, -3), (0.8, -3, -3), (-0.8, 3, -3), (0.8, 3, -3), (-0.4, 1, -8), (0.4, 1, -8),
                                                (0, 4, -7.4))])
        for sx in (-1, 1):
            hull('kosc', [(sx * a, y, z) for a, y, z in ((2.5, -2.4, 1.6), (2.5, 2.4, 1.6), (2.5, -2, -1.4), (2.5, 2, -1.4),
                                                          (11.5, -1.3, 0.4), (11.5, 2.0, 0.4), (11.5, 0.6, -0.8))])


def rib():
    """One rib in the plane y = 0 for the wall at x 112: from the ridge down the wall to the floor."""
    for name, ys in (('zebro', RIB_Y), ('zebro_zlamane', (RIB_BROKEN,))):
        rib_mesh(name, ys)


def rib_mesh(name, ys):
    inst = []
    for y in ys:
        k = math.sqrt(113 ** 2 - y * y) / 113
        kz = min(66, 66 * (1 - 0.4 * (y / 118) ** 2)) / 66
        inst.append(((0, y, 0), 0, (k, 1, kz)))
        inst.append(((0, y, 0), 180, (k, 1, kz)))
    group(name, inst)
    c = spline([(5, 62, 3.4), (22, 63.0, 3.3), (46, 59, 3.4), (70, 55.5, 3.6), (89, 47.5, 4.0), (100, 35, 4.0), (103.6, 20, 3.4),
                (101, 7, 2.6), (97.5, -1, 1.8)], 3)
    if name != 'zebro':         # the last pair is snapped off high on the wall
        c = c[10:]
        c[0] = np.array([c[0][0] + 1.5, c[0][1] - 0.6, 0.0]) + np.array([0, 0, c[0][2] * 0.25])
    tube('kosc', [(p[0], 0, p[1]) for p in c], [p[2] * (1 + 0.07 * math.sin(i * 1.7)) for i, p in enumerate(c)], n=8, flat=0.72,
         mats=lambda i: 'kosc_ciemna' if name == 'zebro' and i in (0, len(c) - 2, len(c) - 3) else 'kosc')
    if name != 'zebro':
        return
    # the outer ridge of the rib, darker, half in the ice
    hull('kosc_ciemna', [(4, -2.6, 60), (4, 2.6, 60), (9, -2.2, 66), (9, 2.2, 66), (10, -2.4, 59), (10, 2.4, 59)])


# ---------------------------------------------------------------------------------------------- hoard pieces
def coin(p, r=0.8, rot=(0, 0, 0), m='zloto'):
    cyl(m, p, r, 0.28, 7, rot=rot)


def crown(p, r=1.6, rot=(0, 0, 0)):
    with place(p, rx=rot[0], ry=rot[1], rz=rot[2]):
        n = 7
        lo = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
        hi = [(1.12 * r * math.cos(2 * math.pi * i / n), 1.12 * r * math.sin(2 * math.pi * i / n), r * 0.55) for i in range(n)]
        tp = [(1.3 * r * math.cos(2 * math.pi * (i + 0.5) / n), 1.3 * r * math.sin(2 * math.pi * (i + 0.5) / n), r * 1.35) for i in range(n)]
        fs = []
        for i in range(n):
            j = (i + 1) % n
            fs += [(i, j, n + j, n + i), (n + i, n + j, 2 * n + i)]
        faces('zloto', lo + hi + tp, fs)
        faces('zloto', [(x * 0.95, y * 0.95, z) for x, y, z in lo + hi + tp], [tuple(reversed(f)) for f in fs])   # inside


def sword(p, L=7, rot=(0, 0, 0), m='zloto'):
    """Curved single-edged blade, grip up (no straight cross guard)."""
    with place(p, rx=rot[0], ry=rot[1], rz=rot[2]):
        hull(m, [(x, y, z) for x, y, z in ((-0.5, 0, 0), (0.5, 0, 0), (0, 0.14, 0), (0, -0.14, 0), (0.2, 0, L * 0.55), (1.2, 0, L * 0.55),
                                           (0.7, 0.12, L * 0.55), (0.7, -0.12, L * 0.55))])
        hull(m, [(0.2, 0, L * 0.55), (1.2, 0, L * 0.55), (0.7, 0.12, L * 0.55), (0.7, -0.12, L * 0.55), (2.1, 0, L)])
        cyl(m, (0, 0, -0.35), 0.75, 0.35, 6)
        limb(m, (0, 0, -0.3), (-0.25, 0, -2.0), 0.22, 0.26, 5)


def shield(p, r=2, rot=(0, 0, 0), m='zloto_ciemne', boss='zloto'):
    with place(p, rx=rot[0], ry=rot[1], rz=rot[2]):
        cyl(m, (0, 0, 0), r, 0.35, 10, r * 0.86)
        cyl(boss, (0, 0, 0.3), r * 0.34, 0.5, 7, r * 0.12)


def goblet(p, s=1.0, rot=(0, 0, 0)):
    with place(p, rx=rot[0], ry=rot[1], rz=rot[2], s=s):
        cyl('zloto', (0, 0, 0), 0.7, 0.9, 6, 0.18)
        cyl('zloto', (0, 0, 0.9), 0.35, 1.2, 6, 0.95)


def chest(p, rz=0, s=1.0):
    with place(p, rz=rz, s=s):
        box('zloto_ciemne', (0, 0, 1.0), (3.6, 2.4, 2.0))
        for x in (-1.3, 1.3):
            box('zloto', (x, 0, 1.05), (0.4, 2.6, 2.15))
        with place((0, 1.2, 2.0), rx=-62):
            hull('zloto_ciemne', [(x, y, z) for x in (-1.8, 1.8) for y, z in ((0, 0), (-2.4, 0), (-2.0, 0.8), (-0.4, 0.8))])
        rock('zloto', (0, 0, 2.0), (1.6, 1.05, 0.7), 5, 9)


def gold_heap(c, s, seed, coins=9, dark='zloto_ciemne'):
    rr = random.Random(seed)
    rock(dark, (c[0], c[1], c[2]), s, seed, 12)
    rock('zloto', (c[0] + s[0] * 0.15, c[1] - s[1] * 0.1, c[2] + s[2] * 0.22), (s[0] * 0.74, s[1] * 0.74, s[2] * 0.9), seed + 1, 12)
    for k in range(coins):
        a = rr.uniform(0, 6.28)
        q = rr.uniform(0.7, 1.15)
        coin((c[0] + math.cos(a) * s[0] * q, c[1] + math.sin(a) * s[1] * q, c[2] + s[2] * max(0.1, 1.0 - q * 0.75)), rr.uniform(0.55, 0.85),
             (rr.uniform(-35, 35), rr.uniform(-35, 35), 0))


def ice_block(w, d, h, seed, base=True):
    """A clear faceted block (w x d x h) standing on the floor, a milky rim of ice at its foot."""
    rr = random.Random(seed)
    pts = []
    for z, k in ((-0.5, 1.0), (h * 0.55, 0.97), (h * 0.86, 0.8), (h, 0.48)):
        for i in range(7):
            a = 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / 7
            kk = k * rr.uniform(0.92, 1.08)
            pts.append((w / 2 * kk * math.cos(a) * 1.08, d / 2 * kk * math.sin(a) * 1.08, z + (rr.uniform(-0.05, 0.05) * h if z > 1 else 0)))
    hull('lod_szklo', pts)
    if base:
        for i in range(6):
            a = 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / 6
            spike('lod', (w * 0.54 * math.cos(a), d * 0.54 * math.sin(a), 0), rr.uniform(1.6, h * 0.34), rr.uniform(1.0, 1.9),
                  (math.cos(a) * 0.9, math.sin(a) * 0.9), 5, seed * 10 + i)


def polar(r, deg, s=1.0, turn=0.0):
    """An instance on the circle r at `deg`, its front (local -Y) turned to the middle of the hall."""
    a = math.radians(deg)
    return ((r * math.cos(a), r * math.sin(a), 0.0), deg - 90 + turn, (s, s, s))


def hoard():
    # front of every block = local -Y, turned to the middle of the hall
    group('skarb_a', [polar(91, 11.5, s=1.08), polar(91, 155.4, s=1.08), polar(92, 194.6, s=0.95), polar(92, -28.6, s=0.95)])
    ice_block(17, 12, 12.5, 41)
    gold_heap((0, 0.3, 0.6), (7.2, 4.6, 3.1), 42, 9)
    chest((-3.4, -2.0, 2.2), 14, 1.15)
    crown((2.6, -1.6, 4.2), 2.1, (-16, 12, 0))
    shield((5.2, 1.4, 5.0), 2.8, (72, 0, 24))
    sword((0.3, 0.9, 5.4), 5.6, (0, 14, 0))
    goblet((0.2, -4.0, 2.2), 1.3, (20, 24, 0))

    group('skarb_b', [polar(93, 169, s=1.1), polar(93, -4, s=1.1), polar(94, 208.6, s=0.95, turn=30)])
    ice_block(9.5, 8, 16, 51)
    # an empty suit of royal armour, standing in the ice, crown over the helm
    limb('stal', (-0.9, 0, 0.6), (-0.8, 0, 4.4), 0.75, 0.95, 6)
    limb('stal', (0.9, 0, 0.6), (0.8, 0, 4.4), 0.75, 0.95, 6)
    hull('stal', [(x, y, z) for x, y, z in ((-1.4, -0.8, 4.2), (1.4, -0.8, 4.2), (-1.4, 0.8, 4.2), (1.4, 0.8, 4.2), (-2.1, -0.9, 7.6), (2.1, -0.9, 7.6),
                                            (-2.1, 0.9, 7.6), (2.1, 0.9, 7.6), (0, -1.5, 6.8), (-1.0, -0.6, 8.4), (1.0, -0.6, 8.4), (0, 0.8, 8.4))])
    for sx in (-1, 1):
        rock('zloto', (sx * 2.4, 0, 7.7), (1.25, 1.2, 0.95), 53, 9)
        limb('stal', (sx * 2.5, 0, 7.2), (sx * 2.7, -0.8, 4.0), 0.65, 0.55, 5)
    cyl('stal', (0, 0, 8.4), 0.95, 1.7, 7, 0.75)
    crown((0, 0, 10.0), 0.95)
    gold_heap((0, -0.4, 0.2), (3.4, 2.6, 1.3), 55, 5, 'zloto')
    shield((-2.0, -2.4, 1.9), 1.7, (68, 0, -18), 'stal', 'zloto')


def person(pose, armour=True):
    """Dark silhouettes; feet at z 0, ~6.4 studs, facing local -Y."""
    m = 'sylwetka'
    J = {
        'szturm': dict(hip=(0, 0, 3.0), chest=(0, -0.7, 5.0), head=(0, -1.1, 6.1), la=((-0.95, -0.8, 5.1), (-1.6, -1.8, 4.5), (-1.0, -2.5, 4.9)),
                       ra=((0.95, -0.5, 5.2), (1.9, 0.2, 5.9), (1.7, -0.3, 7.2)), ll=((-0.45, 0, 3.0), (-0.7, -1.5, 2.0), (-0.7, -1.6, 0.0)),
                       rl=((0.45, 0, 3.0), (0.7, 0.9, 1.6), (0.8, 2.2, 0.3))),
        'tarcza': dict(hip=(0, 0.3, 2.2), chest=(0, 0.1, 4.1), head=(0, -0.2, 5.2), la=((-0.95, 0, 4.2), (-1.3, -1.1, 3.8), (-0.4, -1.7, 4.0)),
                       ra=((0.95, 0.1, 4.2), (1.8, 0.5, 3.2), (1.9, -0.3, 2.3)), ll=((-0.45, 0.3, 2.2), (-0.8, -1.2, 2.0), (-0.8, -1.2, 0.0)),
                       rl=((0.45, 0.3, 2.2), (0.7, 0.4, 0.4), (0.8, 2.2, 0.2))),
        'mag': dict(hip=(0, 0, 3.1), chest=(0, 0.2, 5.1), head=(0, 0.1, 6.2), la=((-0.9, 0, 5.2), (-1.8, -0.9, 5.4), (-2.3, -2.0, 6.0)),
                    ra=((0.9, 0, 5.2), (1.5, -0.7, 4.4), (1.7, -1.5, 4.9)), ll=((-0.4, 0, 3.1), (-0.5, -0.4, 1.5), (-0.5, 0, 0.0)),
                    rl=((0.4, 0, 3.1), (0.6, 0.4, 1.6), (0.7, 1.0, 0.0))),
    }[pose]
    s = 'zbroja'
    limb(s if armour else m, J['hip'], J['chest'], 0.75, 1.0, 6)
    rock(m, J['head'], (0.62, 0.68, 0.78), 3, 9)
    for k, (r1, r2, r3) in (('la', (0.42, 0.34, 0.26)), ('ra', (0.42, 0.34, 0.26)), ('ll', (0.55, 0.42, 0.3)), ('rl', (0.55, 0.42, 0.3))):
        a, b, c = J[k]
        limb(m, a, b, r1, r2, 5)
        limb(s if armour else m, b, c, r2 * (1.15 if armour else 1), r3, 5)      # vambraces and greaves
        if armour and k[1] == 'a':
            rock(s, (a[0] * 1.12, a[1], a[2] + 0.16), (0.62, 0.62, 0.48), 5, 8)
    c = J['chest']
    hull(m if armour else s, [(c[0] + sx * 1.15, c[1] + 0.6, c[2] + 0.3) for sx in (-1, 1)] +          # cloak blown back
         [(sx * 1.5 + 0.4, J['hip'][1] + 2.0, 0.9) for sx in (-1, 1)] + [(c[0], c[1] + 0.95, c[2] + 0.1), (0.5, J['hip'][1] + 1.6, 0.7)])
    return J


def heroes():
    """Three adventurers, twice life size, caught mid-step in clear ice: feet 5 studs up, in front of the spikes."""
    def block(seed):
        ice_block(13.5, 8.6, 22, seed, base=False)
        for i in range(7):                       # the frozen plinth they stand on
            a = 2 * math.pi * i / 7
            spike('lod', (6.0 * math.cos(a), 3.6 * math.sin(a), 0), (4.2, 6.4, 3.4, 7.4)[i % 4], 1.9, (math.cos(a), math.sin(a) * 0.6), 5, seed * 10 + i)
        rock('lod', (0, 0, 1.6), (6.2, 3.9, 3.4), seed, 12)

    group('smialek_a', [polar(86, 47, turn=-6)])
    block(61)
    with place((0, 0.3, 4.9), rz=58, s=1.95):
        J = person('szturm')
        sword(J['ra'][2], 3.0, (0, -14, 0), 'sylwetka')

    group('smialek_b', [polar(86, 133, turn=8)])
    block(62)
    with place((0.4, 0.2, 4.9), rz=-20, s=1.95):
        person('mag', False)
        limb('sylwetka', (1.75, -1.6, 0.0), (1.7, -1.4, 7.6), 0.13, 0.13, 5)
        rock('sylwetka', (1.7, -1.4, 7.9), (0.42, 0.42, 0.55), 8, 8)

    # W24's secret: the order's knight, a petal and a thorn on the shield, the spear broken
    group('smialek_zakon', [polar(86, 25.5, turn=-10)])
    block(63)
    with place((0, 0.3, 4.9), s=2.0):
        person('tarcza')
        with place((-0.4, -1.7, 3.6), rx=90):
            cyl('lod', (0, 0, 0), 1.7, 0.22, 10)
            hull('platek', [(math.cos(a) * r - 0.1, math.sin(a) * r + 0.2, z) for z in (0.22, 0.34) for a, r in
                            ((0, 0.6), (1.2, 0.72), (2.2, 0.9), (3.4, 0.6), (4.7, 0.95), (5.6, 0.6))])
            hull('platek', [(-0.7, -1.4, 0.22), (-0.45, -1.35, 0.22), (0.5, -0.4, 0.22), (-0.6, -1.4, 0.34), (0.45, -0.4, 0.34)])
        limb('sylwetka', (1.9, -0.3, 0.2), (2.2, -0.6, 4.6), 0.14, 0.14, 5)
        limb('platek', (2.1, -1.2, 0.2), (0.7, -1.6, 0.4), 0.16, 0.16, 5)


def ice_walls():
    """Eight big flat faces of the glacier between the ribs, split by dark crevasses (the terrain behind stays rough)."""
    inst = []
    for y, rr_, k in ((40.0, 108, 1.0), (18.3, 111, 0.96), (-3.2, 112, 1.0)):
        for sx in (1, -1):
            d = math.degrees(math.atan2(y, sx * math.sqrt(rr_ ** 2 - y * y)))
            inst.append(polar(rr_, d, s=k, turn=3 if sx > 0 else -4))      # turned, never mirrored: a MeshPart cannot be
    for sx in (1, -1):
        inst.append(((sx * 74, 84, 11.0), sx * -52, (1.15, 1, 1.05)))
    group('sciana', inst)
    # (front = local -Y) plates in x, z; each one tilts its own way, the gaps show the dark block behind
    hull('szczelina', [(x, y, z) for x in (-9.4, 9.4) for y in (1.4, 5) for z in (-1, 36)] + [(x, y, 42) for x in (-5, 7) for y in (3, 6)])
    plates = (([(-10, -1), (-0.9, -1), (-2.9, 18), (-10, 21.6)], -1.5, 0.0), ([(-0.4, -1), (10, -1), (10, 13.4), (-2.4, 17.8)], -0.4, 1.3),
              ([(-10, 22.4), (-2.6, 18.6), (0.4, 32), (1.8, 41), (-6.4, 44), (-10, 38)], -0.2, 1.2), ([(-2.1, 18.4), (10, 14.2), (10, 27.4), (0.8, 31.6)], -1.6, -0.2),
              ([(0.9, 32.4), (10, 28.2), (9.4, 40), (2.4, 42.5)], 0.0, 0.9))
    for P, y0, y1 in plates:
        cx = sum(p[0] for p in P) / len(P)
        cz = sum(p[1] for p in P) / len(P)
        lo = min(p[0] for p in P)
        w = max(p[0] for p in P) - lo
        f = [(cx + (x - cx) * 0.99, y0 + (y1 - y0) * (x - lo) / w - max(0, z - 20) * 0.04, cz + (z - cz) * 0.99) for x, z in P]
        hull('lod_sciana', f + [(x, 3.0, z) for x, z in P])


# ---------------------------------------------------------------------------------------------- ice
def ice_crown():
    A, B = [], []
    # tall crown clusters lean outwards at the foot and rise beside the ribs; none in the south sector
    for r, deg, s in ((95, -44, 0.95), (95, 224, 0.95), (94, 34, 0.95), (94, 146, 0.95), (91, 61, 1.1), (91, 119, 1.1), (103, -8.5, 0.75), (103, 188.5, 0.75)):
        A.append(polar(r, deg, s=s, turn=(deg * 7) % 40 - 20))
    for deg, r, s in ((-52, 98, 1.1), (-35.5, 91, 0.8), (-21.5, 92, 0.7), (-8.3, 92, 0.75), (4.4, 95, 0.7), (18, 95, 0.75), (69, 87, 0.8),
                      (232, 98, 1.1), (215.5, 91, 0.8), (201.5, 92, 0.7), (188.3, 92, 0.75), (175.6, 95, 0.7), (162.4, 95, 0.75), (111, 87, 0.8)):
        B.append(polar(r, deg, s=s, turn=(deg * 13) % 60 - 30))
    group('kolce_a', A)
    for k, (x, y, h, r, lx, ly) in enumerate(((0, 0, 27, 3.0, 1.5, 0), (-4.4, 0.6, 18, 2.4, -3, 1), (4.2, 1.2, 20, 2.5, 4, 1), (-7.6, -0.8, 10, 1.9, -4, -1),
                                              (7.6, -0.4, 11.5, 2.0, 4.5, -1), (1.8, -3.0, 9, 1.8, 0.5, -2.0), (-2.6, -3.2, 6.5, 1.5, -1, -2))):
        spike('kolec_jasny' if k in (0, 4, 6) else 'kolec', (x, y, 0), h, r, (lx, ly), 6 if k < 3 else 5, 300 + k)
    group('kolce_b', B)
    for k, (x, y, h, r, lx, ly) in enumerate(((0, 0, 10, 1.8, 1, -1), (-3, 0.6, 6.5, 1.5, -2, 0), (2.8, 0.4, 7.5, 1.6, 2.2, 0), (5.4, -0.4, 4, 1.3, 2, -1),
                                              (-5.2, -0.6, 3.6, 1.2, -1.6, -1))):
        spike('kolec', (x, y, 0), h, r, (lx, ly), 5, 330 + k)


def cascade():
    """The frozen fall under the jaw (shelf z 12 -> floor) with the hoard that ran out of the nest caught at its foot."""
    group('kaskada')
    rr = random.Random(9)
    x = -23.0
    i = 0
    while x < 23:
        w = rr.uniform(1.3, 3.1)
        x += w * 0.8
        u = max(0.0, 1 - (x / 24) ** 2)
        yt, yb = 91.5 - 5.0 * u, 87.6 - 3.4 * u + rr.uniform(-0.9, 0.9)
        top = 11.2 + 1.6 * u + rr.uniform(-1.4, 0.8)
        if abs(x - 1) < 8.5:                 # behind the gold the ice steps back
            yb += 2.6
        pts = []
        for z, y, k in ((-0.5, yb, 1.25), (top * rr.uniform(0.2, 0.36), yb + 0.9, 0.78), (top * 0.78, yt - 0.3, 1.0), (top, yt + 1.7, 0.85)):
            for a in (0.2, 1.4, 2.6, 3.9, 5.2):
                pts.append((x + w * k * math.cos(a), y + 1.5 * k * math.sin(a), z + 0.4 * math.sin(a * 3 + i)))
            pts.append((x, 98, z))
        hull('lod_jasny' if i % 5 == 2 else 'lod', pts)
        x += w * 0.72
        i += 1
    for i in range(15):                      # icicles under the jaw's edge
        t = -1 + 2 * i / 14 + rr.uniform(-0.03, 0.03)
        x, y = 25 * t, 84.6 + 11 * t * t
        L = rr.choice((2.4, 3.2, 4.4, 6.4))
        limb('lod', (x, y, 13.6), (x + 0.1, y, 13.6 - L), 0.4 + L * 0.08, 0.04, 5)
    for k, (x, y, z, sz) in enumerate(((1, 86.4, 0.4, (9.0, 4.6, 6.0)), (-7, 84.4, 0.2, (5.0, 3.0, 3.0)), (9, 84.6, 0.2, (5.2, 3.0, 3.4)),
                                       (17.5, 87.4, 0.2, (3.2, 2.2, 1.8)), (-16, 87.0, 0.2, (3.4, 2.2, 2.0)))):
        gold_heap((x, y, z), sz, 400 + k * 5, 5)
    crown((-1.4, 83.6, 5.0), 2.2, (-24, 8, 0))
    shield((8.0, 82.8, 3.5), 2.5, (62, 0, 14))
    shield((-9.8, 83.2, 2.6), 2.1, (58, 0, -20))
    sword((3.6, 84.0, 5.0), 6.0, (4, 22, 10))
    sword((-4.8, 84.4, 3.4), 5.2, (0, -24, -10))
    goblet((-5.4, 82.3, 1.9), 1.4, (16, 30, 0))
    chest((-13.4, 84.8, 0.4), 20, 1.5)
    chest((14.2, 85.0, 0.3), -24, 1.3)
    for c, sz in (((-20, 87.5, 0), 5), ((21, 88, 0), 6), ((-6.5, 81.6, 0), 2.2), ((5.6, 81.5, 0), 2.6)):
        spike('lod_jasny', c, sz, sz * 0.28 + 0.4, (0.6, -0.4), 5, int(c[0] * 3) + 600)
    # what is left hanging on the jaw's lip between the front teeth
    gold_heap((-0.6, 86.0, 20.0), (3.6, 1.9, 1.2), 460, 4)


def nest():
    group('gniazdo')
    rr = random.Random(12)
    cy = 98.0
    # bed of crushed ice filling the jaw, a wall of broken bones and shards round it
    pts = []
    for z, k in ((11.5, 1.0), (16.5, 0.96), (18.0, 0.72)):
        for i in range(12):
            a = 2 * math.pi * i / 12
            q = k * rr.uniform(0.95, 1.05)
            pts.append((17.5 * q * math.cos(a), cy + 13.0 * q * math.sin(a), z))
    hull('lod', pts)
    for k in range(26):
        a = 2 * math.pi * k / 26 + rr.uniform(-0.1, 0.1)
        x, y = 15.2 * math.cos(a), cy + 11.2 * math.sin(a)
        t = a + math.pi / 2 + rr.uniform(-0.5, 0.5)
        L = rr.uniform(3.4, 5.6)
        lift = rr.uniform(0.8, 3.2)
        front = math.sin(a) < -0.5
        if front and k % 3 == 0:
            continue
        limb(('kosc', 'kosc', 'lod')[k % 3], (x - math.cos(t) * L, y - math.sin(t) * L, 17.4),
             (x + math.cos(t) * L, y + math.sin(t) * L, 17.6 + lift * (0.5 if front else 1)), 0.75, 0.4, 5)
    for k, (x, y, s) in enumerate(((-7, cy - 3, (4.6, 3.2, 1.2)), (6.6, cy - 4, (5.2, 3.0, 1.3)), (1, cy + 4, (6, 4, 1.2)))):
        gold_heap((x, y, 17.8), s, 430 + k * 3, 4, 'zloto')
    crown((9.6, cy - 5.4, 19.4), 1.5, (-14, -10, 0))
    eggs = [((-9.6, cy - 4.6, 21.0), 0, (1, 1, 1)), ((-5.0, cy - 6.6, 20.4), 40, (0.84,) * 3), ((-6.4, cy - 0.6, 21.2), 90, (0.95,) * 3),
            ((5.4, cy - 2.0, 21.4), 130, (1.08,) * 3), ((10.2, cy - 0.6, 20.6), 200, (0.86,) * 3)]
    group('jajo', eggs)
    n = 7
    prof = ((-3.6, 0.9), (-2.2, 2.3), (0.0, 2.85), (2.2, 2.0), (3.9, 0.6))
    P = [(r * math.cos(2 * math.pi * (i + 0.5 * (j % 2)) / n), r * math.sin(2 * math.pi * (i + 0.5 * (j % 2)) / n), z)
         for j, (z, r) in enumerate(prof) for i in range(n)]
    fs = []
    for j in range(4):
        for i in range(n):
            k = (i + 1) % n
            a, b, c, d = j * n + i, j * n + k, (j + 1) * n + i, (j + 1) * n + k
            fs += [(a, b, c), (b, d, c)] if j % 2 == 0 else [(a, b, d), (a, d, c)]
    faces('jajo', P, fs + [tuple(range(4 * n, 5 * n))])


def ice_grip():
    """Glacier that holds the skull: big slabs behind and over it, icicles from the brow, cheeks and muzzle."""
    global XF
    group('lodowiec')
    XF = HEAD
    z = UP
    for k, (c, s) in enumerate((((-36, 143, 30), (15, 12, 24)), ((38, 143, 28), (14, 12, 23)), ((-17, 149, 58 + z), (22, 9, 17)), ((20, 149, 60 + z), (20, 9, 15)),
                                ((-38, 134, 16), (9, 10, 15)), ((39, 134, 15), (9, 10, 13)), ((44, 138, 58), (11, 11, 15)), ((-47, 137, 55), (11, 11, 16)))):
        rock('lod', c, s, 500 + k, 16)
    rr = random.Random(77)
    for sx in (-1, 1):
        for (x, y, zz, L) in ((31, 121, 36, 9), (35.5, 125, 37.5, 13),
                              (38, 130, 39, 8), (5.0, 101.5, 36.5, 3)):
            limb('lod', (sx * x, y, zz + z + 0.8), (sx * x, y, zz + z - L * rr.uniform(0.7, 1.15)), 0.8, 0.04, 5)
    XF = Matrix.Identity(4)


def floor():
    group('tafla')
    rr = random.Random(5)
    rad = 73.5
    seeds = []
    while len(seeds) < 118:
        a, q = rr.uniform(0, 6.283), rad * math.sqrt(rr.random())
        p = (q * math.cos(a), q * math.sin(a))
        if all((p[0] - s[0]) ** 2 + (p[1] - s[1]) ** 2 > 60 for s in seeds):
            seeds.append(p)
    rim = [(rad * math.cos(2 * math.pi * i / 40), rad * math.sin(2 * math.pi * i / 40)) for i in range(40)]
    faces('pekniecie', [(x * 1.008, y * 1.008, 0.03) for x, y in rim], [tuple(range(40))])

    def clip(poly, n, d):
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            a, b = p[0] * n[0] + p[1] * n[1] - d, q[0] * n[0] + q[1] * n[1] - d
            if a <= 0:
                out.append(p)
            if (a < 0) != (b < 0):
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        return out

    for i, s in enumerate(seeds):
        poly = rim
        for j, t in enumerate(seeds):
            if i == j:
                continue
            n = (t[0] - s[0], t[1] - s[1])
            L = math.hypot(*n)
            if L > 40:
                continue
            n = (n[0] / L, n[1] / L)
            gap = 0.07 + 0.2 * max(0.0, N3(Vector((s[0] + t[0], s[1] + t[1], 0)) * 0.021) + 0.12)
            poly = clip(poly, n, n[0] * (s[0] + t[0]) / 2 + n[1] * (s[1] + t[1]) / 2 - gap)
        if len(poly) > 2:
            faces(rr.choice(('tafla', 'tafla', 'tafla_b')), [(x, y, 0.08) for x, y in poly], [tuple(range(len(poly)))])


BRAZ = [(-32.0, 22.0), (32.0, 22.0), (-32.0, -38.0), (32.0, -38.0)]


def braziers():
    group('krag', [((x, y, 0), k * 90, (1, 1, 1)) for k, (x, y) in enumerate(BRAZ)])
    n = 28
    faces('mokra', [(9.0 * math.cos(2 * math.pi * i / n), 9.0 * math.sin(2 * math.pi * i / n), 0.1) for i in range(n)], [tuple(range(n))])
    group('kosz', [((x, y, 0), k * 90 + 30, (1, 1, 1)) for k, (x, y) in enumerate(BRAZ)])
    cyl('zelazo', (0, 0, -0.2), 2.95, 0.75, 9, 2.7)
    cyl('zelazo', (0, 0, 0.5), 2.2, 0.5, 9, 1.8)
    cyl('zelazo', (0, 0, 0.9), 0.85, 2.4, 7, 0.6)
    # bowl: two tiers and a lip
    cyl('zelazo', (0, 0, 2.7), 0.9, 1.5, 10, 2.15)
    cyl('zelazo', (0, 0, 4.15), 2.35, 0.4, 10, 2.35)
    cyl('ogien', (0, 0, 4.4), 1.95, 0.35, 9, 1.3)
    for k in range(3):       # three dragon talons that hold the bowl
        a = 360 * k / 3
        with place((0, 0, 0), rz=a):
            c = spline([(1.7, 0.5, 0.75), (2.35, 1.5, 0.62), (1.75, 2.9, 0.52), (2.45, 4.3, 0.44), (2.55, 5.5, 0.3), (1.95, 6.5, 0.0)], 2)
            tube('kosc', [(p[0], 0, p[1]) for p in c], [max(p[2], 0.02) for p in c], n=6, tip=True)
    rr = random.Random(8)
    for k in range(8):           # flame tongues: a tall one in the middle, a ring of licking ones
        a = 2 * math.pi * k / 7
        q = 0 if k == 7 else 1.05
        h = 4.5 if k == 7 else rr.uniform(1.7, 3.2)
        r0 = 1.0 if k == 7 else rr.uniform(0.5, 0.66)
        x, y = q * math.cos(a), q * math.sin(a)
        tw = rr.uniform(-0.5, 0.5)
        c = [(x, y, 4.5), (x * 1.18, y * 1.18, 4.5 + h * 0.2), (x * 0.95 - y * tw * 0.4, y * 0.95 + x * tw * 0.4, 4.5 + h * 0.5),
             (x * 0.7 + 0.25, y * 0.7, 4.5 + h * 0.76), (x * 0.75 - y * tw, y * 0.75 + x * tw, 4.5 + h)]
        tube('ogien_j' if k == 7 or k % 3 == 0 else 'ogien', c, [r0 * 0.7, r0, r0 * 0.66, r0 * 0.3, 0], n=6, tip=True)


# ---------------------------------------------------------------------------------------------- output
AMBIENT = ('#8FA6C4', float(arg('--ambient', '1.4')))      # stands for Lighting.Ambient: no lamp, no bounce


def neon(m, c, strength):
    """Roblox Neon glows for the camera but casts no light on its surroundings."""
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    lp, mu = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    mu.inputs[1].default_value = strength
    nt.links.new(lp.outputs['Is Camera Ray'], mu.inputs[0])
    p.inputs['Emission Color'].default_value = c
    nt.links.new(mu.outputs[0], p.inputs['Emission Strength'])
    tr, mix = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader')     # and no shadow (CastShadow off)
    nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs[0])
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])


def ambient(m, c=None, sock=None, occ=True):
    """Flat ambient (base colour x tint x occlusion, a little less from below), seen by the camera only."""
    nt = m.node_tree
    p, L, N = nt.nodes['Principled BSDF'], nt.links.new, nt.nodes.new
    ao, geo, sep, ma, mu, lp, mix = (N('ShaderNode' + t) for t in ('AmbientOcclusion', 'NewGeometry', 'SeparateXYZ', 'Math', 'Math', 'LightPath', 'VectorMath'))
    ao.samples, ao.inputs['Distance'].default_value = 4, 14
    tint = [v * AMBIENT[1] for v in lin(AMBIENT[0])]
    mix.operation = 'MULTIPLY'
    mix.inputs[1].default_value = tint
    if sock:
        L(sock, mix.inputs[0])
    else:
        mix.inputs[0].default_value = c[:3]
    ma.operation, mu.operation = 'MULTIPLY_ADD', 'MULTIPLY'
    ma.inputs[1].default_value, ma.inputs[2].default_value = 0.3, 0.7
    L(geo.outputs['Normal'], sep.inputs[0])
    L(sep.outputs[2], ma.inputs[0])
    L(ma.outputs[0], mu.inputs[0])
    if occ:
        L(ao.outputs['AO'], mu.inputs[1])
    else:
        mu.inputs[1].default_value = 0.85
    m2 = N('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    L(mu.outputs[0], m2.inputs[0])
    L(lp.outputs['Is Camera Ray'], m2.inputs[1])
    L(mix.outputs[0], p.inputs['Emission Color'])
    L(m2.outputs[0], p.inputs['Emission Strength'])


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    hx, rough, metal, emit, alpha, _ = PAL[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    c = (*lin(hx), 1)
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Alpha'].default_value = alpha
    if name.startswith('tafla') or name in ('mokra', 'pekniecie'):
        p.inputs['Specular IOR Level'].default_value = 0.0     # matt dark floor under the telegraphs
    if emit:
        neon(m, c, emit)
    elif '--no-render' not in argv:
        ambient(m, c, occ=name not in ('sylwetka', 'platek', 'stal', 'zloto', 'zloto_ciemne', 'zbroja'))     # AO would count the clear ice round them
    return m


def make(name, coll, pre=PRE):
    items = BM[name]
    out = bmesh.new()
    mats = sorted(items)
    for mi, mn in enumerate(mats):
        b = items[mn]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-3)
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            try:
                out.faces.new([mp[v] for v in f.verts]).material_index = mi
            except ValueError:
                pass
        b.free()
    me = bpy.data.meshes.new(pre + name)
    out.verts.ensure_lookup_table()
    org = Vector()
    if INST[name] is None and pre == PRE:
        lo = [min(v.co[i] for v in out.verts) for i in range(3)]
        hi = [max(v.co[i] for v in out.verts) for i in range(3)]
        org = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
        bmesh.ops.translate(out, verts=out.verts, vec=-org)
    for f in out.faces:
        f.smooth = mats[f.material_index] in ('ogien', 'ogien_j')
    out.to_mesh(me)
    out.free()
    for mn in mats:
        me.materials.append(material(mn))
    obs = []
    for k, (loc, rz, sc) in enumerate(INST[name] or [(tuple(org), 0, (1, 1, 1))]):
        ob = bpy.data.objects.new(pre + name + ('_%02d' % (k + 1) if INST[name] else ''), me)
        ob.location, ob.scale = loc, sc
        ob.rotation_euler = [math.radians(a) for a in rz] if isinstance(rz, tuple) else (0, 0, math.radians(rz))
        coll.objects.link(ob)
        obs.append(ob)
    return obs


def tri(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# ---------------------------------------------------------------------------------------------- TLO (background)
def wall_r(deg):
    """Distance from the origin to the wall: the arena circle, the apse in the north, the niche in the south."""
    a = math.radians(deg)
    r = 117.0
    for (cx, cy, q) in ((0, 94, 70), (0, -82, 20)):
        dx, dy = math.cos(a), math.sin(a)
        b = dx * cx + dy * cy
        disc = b * b - (cx * cx + cy * cy - q * q)
        if disc > 0 and b > 0:
            r = max(r, b + math.sqrt(disc))
    return r


def shelf(deg):
    d = (deg % 360)
    return 30 < d < 150


def cave_material(name, a, b, scale, bump, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1, 1, 0.35)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 5
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*lin(a), 1), (*lin(b), 1)
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 2.0
    L = nt.links.new
    L(geo.outputs['Position'], mp.inputs[0])
    L(mp.outputs[0], nz.inputs['Vector'])
    L(nz.outputs[0], ramp.inputs[0])
    L(ramp.outputs[0], p.inputs['Base Color'])
    L(nz.outputs[0], bp.inputs['Height'])
    L(bp.outputs[0], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = 0.15
    ambient(m, sock=ramp.outputs[0])
    return m


def bg_mesh(name, V, F, mat, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def cave(coll):
    n = 180
    wall = cave_material('t_lodowiec', '#24323F', '#5C7484', 0.045, 0.9, 0.8)
    vault = cave_material('t_sklepienie', '#1D2935', '#465C6C', 0.05, 0.7, 0.8)
    flo = cave_material('t_podloga', '#121B24', '#1C2833', 0.05, 0.2, 0.95)
    V, F = [], []
    rows = 13

    def jit(p, k):
        return N3(Vector(p) * 0.045) * k + N3(Vector(p) * 0.13) * k * 0.4

    for j in range(rows + 1):
        for i in range(n):
            deg = 360 * i / n
            w = wall_r(deg)
            south = abs(((deg + 90 + 180) % 360) - 180) < 10
            top = 24 if south else ceil_h(w * math.cos(math.radians(deg)), w * math.sin(math.radians(deg)))
            t = j / rows
            z = top * t
            r = w + 5 * (1 - (1 - t) ** 2) * 0 - 7 * t ** 4 + (2.5 * (1 - t) ** 3)
            a = math.radians(deg)
            r += jit((r * math.cos(a), r * math.sin(a), z), 6)
            V.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(rows):
        for i in range(n):
            k = (i + 1) % n
            F.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    for p in bg_mesh('t_sciana', V, F, wall, coll).data.polygons:
        p.use_smooth = True
    # vault: rings from the wall's top to the middle, a hole over (0, 100)
    V2, F2 = [V[rows * n + i] for i in range(n)], []
    rings = 22
    for j in range(1, rings + 1):
        t = 1 - j / rings
        for i in range(n):
            bx, by, bz = V[rows * n + i]
            x, y = bx * t, by * t
            z = ceil_h(x, y) + jit((x, y, 7), 4) * (1 if t < 0.95 else 0.4)
            V2.append((x, y, z))
    for j in range(rings):
        for i in range(n):
            k = (i + 1) % n
            f = (j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i)
            c = sum((Vector(V2[q]) for q in f), Vector()) / 4
            if (c.x ** 2 + (c.y - 100) ** 2) > 12.5 ** 2:
                F2.append(f)
    bg_mesh('t_sklep', V2, F2, vault, coll)
    H, HF = [], []
    for j, z in enumerate((86, 92, 104)):
        for i in range(24):
            a = 2 * math.pi * i / 24
            q = 13 + N3(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 0.1))) * 3 + (2 if j == 0 else 0)
            H.append((q * math.cos(a), 100 + q * math.sin(a), z))
    for j in range(2):
        for i in range(24):
            HF.append((j * 24 + i, j * 24 + (i + 1) % 24, (j + 1) * 24 + (i + 1) % 24, (j + 1) * 24 + i))
    bg_mesh('t_dziura', H, HF, wall, coll)
    # floor and the shelf (+12, inner edge r 96)
    V3 = [(125 * math.cos(2 * math.pi * i / 60), 125 * math.sin(2 * math.pi * i / 60), 0) for i in range(60)]
    bg_mesh('t_dno', V3, [tuple(range(60))], flo, coll)
    S, SF = [], []
    degs = [29.5 + 121 * i / 60 for i in range(61)]
    for d in degs:
        a = math.radians(d)
        k = N3(Vector((d * 0.16, 0, 3))) * 2.4 + N3(Vector((d * 0.5, 0, 3))) * 1.1
        for r, z in ((94 + k, -0.5), (95 + k * 1.1, 5), (96.4 + k * 0.8, 10.8), (98.5 + k * 0.7, 12.2), (112, 12.6), (165, 12.4)):
            S.append((r * math.cos(a), r * math.sin(a), z if 29.6 < d < 150.4 else -0.6))
    for i in range(60):
        for j in range(5):
            SF.append((i * 6 + j, (i + 1) * 6 + j, (i + 1) * 6 + j + 1, i * 6 + j + 1))
    bg_mesh('t_polka', S, SF, wall, coll)


def figures(coll, shot):
    """Player 5.5 studs, Vaelgrath 20 high / 40 long (simple silhouettes)."""
    group('gracz', [((7, -34, 0), 0, (1, 1, 1))] if shot == 'entry' else [((0, -40, 0), 0, (1, 1, 1))])
    for sx in (-1, 1):
        box('c_man', (sx * 0.4, 0, 1.05), (0.7, 0.7, 2.1))
        box('c_man', (sx * 1.15, 0, 3.05), (0.6, 0.65, 2.0))
    box('c_man', (0, 0, 3.1), (1.7, 0.8, 2.1))
    box('c_man', (0, 0, 4.85), (1.1, 1.1, 1.2))
    if shot == 'fight':        # two telegraphs, to show how they read on the floor
        for (x, y, q, m) in ((14, -14, 11, 't_cios'), (-20, -6, 7, 't_mroz')):
            group('krag_' + m, None)
            P = [(x + k * q * math.cos(2 * math.pi * i / 48), y + k * q * math.sin(2 * math.pi * i / 48), 0.16) for k in (1, 0.93) for i in range(48)]
            faces(m, P, [(i, (i + 1) % 48, (i + 1) % 48 + 48, i + 48) for i in range(48)])
            faces(m + '2', [(a, b, 0.14) for a, b, _ in P[:48]], [tuple(range(48))])
    where = {'entry': ((5, 97, 18.4), 168, (0.92,) * 3), 'fight': ((-6, 14, 0), 205, (1, 1, 1))}[shot]
    group('smok', [where])            # local +Y = forward
    c = spline([(0, -23, 1.0, 0.3), (3, -15, 2.0, 1.2), (1.5, -7, 5.0, 2.8), (0, 1, 7.0, 4.0), (0, 7, 9.5, 3.0), (0, 11, 14.0, 2.0), (0, 13.5, 17.2, 1.8), (0, 17.5, 17.0, 1.5),
                (0, 21, 16.0, 0.7)], 3)
    tube('c_smok', [p[:3] for p in c], [p[3] for p in c], n=8, up=(1, 0, 0))
    for sx in (-1, 1):
        for y in (-4.5, 4.5):
            limb('c_smok', (sx * 2.6, y, 6), (sx * 4.2, y + 1, 3), 1.6, 1.1)
            limb('c_smok', (sx * 4.2, y + 1, 3), (sx * 4.2, y + 2.4, 0), 1.1, 1.4)
        limb('c_smok', (sx * 0.8, 14.5, 18.2), (sx * 2.4, 10, 21.0), 0.7, 0.05)
        A, B, C1, C2, C3 = (sx * 2.5, 3.5, 10), (sx * 11, 1.5, 19.5), (sx * 21, -8, 14), (sx * 15, -12, 8.5), (sx * 7, -10, 7)
        limb('c_smok', A, B, 1.1, 0.7)
        limb('c_smok', B, C1, 0.7, 0.1)
        faces('c_smok', [A, B, C1, C2, C3], [(0, 1, 2), (0, 2, 3), (0, 3, 4)])
        rock('c_oko', (sx * 1.2, 16, 17.9), (0.35, 0.5, 0.3), 2, 8)
    return [o for g in ('gracz', 'smok', 'krag_t_cios', 'krag_t_mroz') if g in BM and (shot == 'fight' or g[0] != 'k') for o in make(g, coll, 'tlo_')]


def beam_and_snow(coll):
    m = bpy.data.materials.new('t_blask')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, mix, tr, em = (nt.nodes.new('ShaderNode' + s) for s in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'Emission'))
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'MULTIPLY_ADD'
    inv.inputs[1].default_value, inv.inputs[2].default_value = -0.08, 0.08
    em.inputs['Color'].default_value = (*lin('#8FF0E0'), 1)
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[0])
    nt.links.new(inv.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    for r1, r2 in ((8, 8.5), (5.5, 6), (3, 3.5)):
        V = [((r1 if z > 50 else r2) * math.cos(2 * math.pi * i / 32), 100 - (0 if z > 50 else 3) + (r1 if z > 50 else r2) * math.sin(2 * math.pi * i / 32), z)
             for z in (96, 17) for i in range(32)]
        o = bg_mesh('t_blask', V, [(i, (i + 1) % 32, (i + 1) % 32 + 32, i + 32) for i in range(32)], m, coll)
        for p in o.data.polygons:
            p.use_smooth = True
        o.visible_shadow = False
    group('snieg', None)
    rr = random.Random(3)
    for k in range(260):
        far = k > 150
        q = rr.uniform(0, 30 if not far else 80) * math.sqrt(rr.random())
        a = rr.uniform(0, 6.28)
        x, y, z = q * math.cos(a), (96 if not far else 20) + q * math.sin(a), rr.uniform(3, 72 if not far else 46)
        s = rr.uniform(0.1, 0.24)
        faces('c_snieg', [(x - s, y, z), (x, y - s, z), (x + s, y, z), (x, y, z + s), (x, y, z - s)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2)])
    make('snieg', coll, 'tlo_')


def lights(coll):
    def pt(p, w, hx, size=1.0, kind='POINT', tg=None, ang=60, spec=0.12):
        L = bpy.data.lights.new('l', kind)
        L.specular_factor = spec
        L.energy, L.color = w, lin(hx)
        if kind == 'AREA':
            L.size = size
        else:
            L.shadow_soft_size = size
        if kind == 'SPOT':
            L.spot_size, L.spot_blend = math.radians(ang), 0.6
        o = bpy.data.objects.new('l', L)
        o.location = p
        if tg:
            o.rotation_euler = (Vector(tg) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        coll.objects.link(o)

    # exactly the ten lamps the game gets; everything else is ambient() and Neon
    for x, y in BRAZ:
        pt((x, y, 8.6), 14000, '#FFB870', 2.2, spec=0)
    pt((0, 100, 96), 420000, '#C2F0EC', 5, 'SPOT', (0, 93, 18), 34)       # the aurora through the hole
    pt((0, 118, 32), 9000, '#4FC8D8', 3)                                  # inside the mouth, behind the teeth
    for sx in (-1, 1):
        pt((sx * 25.5, 113, 62), 260, '#58E8E8', 0.6)                     # in the eye sockets, on the bone round the glint
        pt((sx * 40, 58, 42), 60000, '#B4D0E8', 6)                        # two fills: the skull's face, adventurers, NE and NW ribs
    n = sum(o.type == 'LIGHT' for o in coll.objects)
    print('LAMPS', n)
    assert n <= 10


def render_all(tlo):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '28'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 1
    sc.cycles.transparent_max_bounces = 14
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '4'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.0'))
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#3C5C8C'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 900
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [('entry', (0, -72, 14), (0, 60, 27), 18), ('fight', (0, -69, 17), (0, 10, 13), 18), ('fight', (30, -86, 46), (-4, 30, 6), 17),
             ('none', (-15, 36, 37), (-1, 100, 32), 21)]
    if arg('--cam'):
        v = [float(t) for t in arg('--cam').split(',')]
        shots = [(arg('--fig', 'fight'), v[:3], v[3:6], v[6])]
    only = arg('--shots', '1234')
    for i, (fig, loc, tg, lens) in enumerate(shots, 1):
        if str(i) not in only:
            continue
        obs = figures(tlo, fig) if not fig.startswith('none') else []
        cam.location = loc
        cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(OUT, f'{VER}_{i}.png')
        bpy.ops.render.render(write_still=True)
        for o in obs:
            bpy.data.objects.remove(o)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    only = arg('--only')
    for f in (skull, spine, rib, cascade, nest, ice_grip, hoard, heroes, ice_walls, ice_crown, floor, braziers):
        if not only or f.__name__ in only.split(','):
            f()
    model = bpy.data.collections.new('SALA')
    sc.collection.children.link(model)
    obs, placed, uniq, lines, prims = [], 0, 0, [], 0
    names = list(BM)
    for g in names:
        o = make(g, model)
        t = tri(o[0].data)
        obs += o
        placed += t * len(o)
        uniq += t
        prims += len(o[0].data.materials)
        lines.append(f'{PRE}{g} tri={t} x{len(o)} mat={",".join(m.name for m in o[0].data.materials)}')
    scene = sum(len(o.data.materials) for o in obs)
    lines.insert(0, f'{VER} meshes={len(names)} parts={prims} scene_parts={scene} unique={uniq} placed={placed} max={max(tri(o.data) for o in obs)}')
    print('\n'.join(lines))
    bpy.context.view_layer.update()
    # contract check: nothing above 0.1 within r 50 but the braziers; nothing below 45 within r 80 (except them)
    for o in obs:
        if any(k in o.name for k in ('kosz', 'krag')):
            continue
        bad = [p for p in (o.matrix_world @ v.co for v in o.data.vertices) if math.hypot(p.x, p.y) < 80 and 0.1 < p.z < 45]
        if bad:
            q = min(bad, key=lambda p: math.hypot(p.x, p.y))
            print('CONTRACT', o.name, len(bad), [round(c, 1) for c in q], 'r', round(math.hypot(q.x, q.y), 1))
    if '--no-export' not in argv:
        open(os.path.join(OUT, f'{VER}_stats.txt'), 'w').write('\n'.join(lines) + '\n')
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, VER + '.glb'), use_selection=True, export_yup=True, export_format='GLB')
    if '--no-render' not in argv:
        tlo = bpy.data.collections.new('TLO')
        sc.collection.children.link(tlo)
        if '--clay' in argv:
            L = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
            L.data.energy, L.rotation_euler = 4, (0.9, 0.1, -0.7)
            tlo.objects.link(L)
        else:
            cave(tlo)
            beam_and_snow(tlo)
            lights(tlo)
        render_all(tlo)


main()
