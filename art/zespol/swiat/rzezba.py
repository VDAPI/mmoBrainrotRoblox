"""Sculpting helpers for the world models' build.py files: organic forms (skulls, statues, frozen men) as signed
distance fields on a numpy grid, turned into a mesh (surface nets), thinned by Blender's decimation and handed back as
plain arrays; snow laid on whatever lies under the open sky; icicles hung from undersides; cracks drawn on a surface.

    f = smin(ball(P, ...), cone(P, ...), 0.8)       # fields over a point array P (..., 3): negative inside
    s = Shape(fn, lo, hi, step, tris)               # the mesh of fn, about `tris` triangles
    s.v, s.f                                        # vertices (n, 3), triangles (m, 3)
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ------------------------------------------------------------------ fields
def V3(*a):
    return np.array(a, float)


def ball(P, c, r):
    """ellipsoid (r a number or three radii)"""
    r = np.array([r, r, r] if np.isscalar(r) else r, float)
    q = (P - np.array(c, float)) / r
    n = np.sqrt((q * q).sum(-1))
    g = np.sqrt((q * q / (r * r)).sum(-1)) + 1e-9
    return np.where(n < 1e-6, -r.min(), n * (n - 1) / g)


def cone(P, a, b, r1, r2):
    """round cone from a (radius r1) to b (r2)"""
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    d = P - a - t[..., None] * ab
    return np.sqrt((d * d).sum(-1)) - (r1 + (r2 - r1) * t)


def chain(P, pts, rs, k=0.0):
    out = None
    for i in range(len(pts) - 1):
        d = cone(P, pts[i], pts[i + 1], rs[i], rs[i + 1])
        out = d if out is None else (smin(out, d, k) if k else np.minimum(out, d))
    return out


def rot(P, c, rx=0.0, ry=0.0, rz=0.0):
    """points in the frame at c turned by rx, ry, rz (XYZ, as Blender's Euler)"""
    from mathutils import Euler
    m = np.array(Euler((rx, ry, rz), 'XYZ').to_matrix())
    return (P - np.array(c, float)) @ m


def slab(P, h, r=0.0):
    """box of half sizes h about the origin with edges rounded by r"""
    q = np.abs(P) - (np.array(h, float) - r)
    return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def cut(a, b, k=0.2):
    """a without b, the edge rounded by k"""
    return smax(a, -b, k)


def noise(P, f, seed=0):
    """cheap smooth noise, about -1..1"""
    s = seed * 1.37
    x, y, z = P[..., 0] * f, P[..., 1] * f, P[..., 2] * f
    return (np.sin(x * 1.7 + s + 1.3 * np.sin(y * 1.1 + s)) + np.sin(y * 1.9 + 2 * s + 1.2 * np.sin(z * 1.3 - s)) +
            np.sin(z * 1.6 - s + 1.4 * np.sin(x * 1.2 + 3 * s))) / 3


# ------------------------------------------------------------------ mesh
def nets(F, lo, step):
    """surface nets of the grid F (negative inside)"""
    ins = F < 0
    nx, ny, nz = F.shape
    cx, cy, cz = nx - 1, ny - 1, nz - 1
    acc = np.zeros((cx, cy, cz, 3))
    cnt = np.zeros((cx, cy, cz))
    idx = np.indices((cx, cy, cz)).transpose(1, 2, 3, 0).astype(float)
    cor = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]

    def at(A, c):
        return A[c[0]:c[0] + cx, c[1]:c[1] + cy, c[2]:c[2] + cz]
    for a in cor:
        for ax in range(3):
            if a[ax]:
                continue
            b = list(a)
            b[ax] = 1
            fa, fb = at(F, a), at(F, b)
            m = at(ins, a) != at(ins, b)
            t = np.where(m, fa / np.where(np.abs(fa - fb) < 1e-12, 1e-12, fa - fb), 0)
            p = np.zeros((cx, cy, cz, 3)) + np.array(a, float)
            p[..., ax] += t
            acc += np.where(m[..., None], p, 0)
            cnt += m
    on = cnt > 0
    ids = np.full((cx, cy, cz), -1)
    ids[on] = np.arange(on.sum())
    v = (idx[on] + acc[on] / cnt[on][:, None]) * step + np.array(lo, float)
    quads = []
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        sl = [slice(None)] * 3
        sl[ax] = slice(0, -1)
        sh = [slice(None)] * 3
        sh[ax] = slice(1, None)
        A, B = ins[tuple(sl)], ins[tuple(sh)]
        e = np.argwhere(A != B)
        e = e[(e[:, o1] > 0) & (e[:, o2] > 0) & (e[:, o1] < F.shape[o1] - 1) & (e[:, o2] < F.shape[o2] - 1)]

        def cell(d1, d2):
            q = e.copy()
            q[:, o1] -= d1
            q[:, o2] -= d2
            return ids[q[:, 0], q[:, 1], q[:, 2]]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
        flip = ~A[e[:, 0], e[:, 1], e[:, 2]]
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    return v, np.concatenate(quads)


def solids(v, f):
    """without the crumbs and the closed hollows inside (islands of no or negative volume)"""
    lab = np.arange(len(v))
    while True:
        m = lab[f].min(1)
        new = lab.copy()
        for k in range(f.shape[1]):
            np.minimum.at(new, f[:, k], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    c = lab[f[:, 0]]
    a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    vol = (np.cross(a, b) * d).sum(1) / 6
    if f.shape[1] == 4:
        vol = vol + (np.cross(a, d) * v[f[:, 3]]).sum(1) / 6
    tot = np.zeros(len(v))
    np.add.at(tot, c, vol)
    return f[tot[c] > 0.004 * tot.max()]


def thin(v, f, tris):
    """decimated to about `tris` triangles (Blender's collapse)"""
    me = bpy.data.meshes.new('rz')
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f])
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    ob = bpy.data.objects.new('rz', me)
    bpy.context.scene.collection.objects.link(ob)
    if tris and n > tris:
        d = ob.modifiers.new('d', 'DECIMATE')
        d.ratio = tris / n
        d.use_collapse_triangulate = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    m2.calc_loop_triangles()
    vv = np.array([tuple(p.co) for p in m2.vertices])
    ff = np.array([tuple(t.vertices) for t in m2.loop_triangles])
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return vv, ff


class Shape:
    def __init__(self, fn, lo, hi, step, tris):
        self.fn = fn
        ax = [np.arange(lo[i] - step, hi[i] + 1.5 * step, step) for i in range(3)]
        P = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
        F = fn(P)
        # closed at the grid's sides
        for a in range(3):
            for e in (0, -1):
                s = [slice(None)] * 3
                s[a] = e
                F[tuple(s)] = np.maximum(F[tuple(s)], 1e-3)
        v, q = nets(F, [a[0] for a in ax], step)
        self.v, self.f = thin(v, solids(v, q), tris)
        for _ in range(3):   # (the collapse stops at knots of the surface: again on its own result)
            if tris and len(self.f) > tris * 1.12:
                self.v, self.f = thin(self.v, self.f, tris)

    def tone(self, reach=1.0):
        """per triangle: centre, normal, openness (1 a flat face, under 1 a hollow, over 1 a ridge)"""
        a, b, c = (self.v[self.f[:, i]] for i in range(3))
        n = np.cross(b - a, c - a)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        m = (a + b + c) / 3
        return m, n, self.fn(m + n * reach) / reach

    def bvh(self):
        return BVHTree.FromPolygons([Vector(p) for p in self.v], [tuple(int(i) for i in t) for t in self.f])


def snow_on(trees, x0, x1, y0, y1, step, thick, seed=0, zmin=-99.0, slope=0.62, top=200.0, tris=None, edge=2.2, keep=None):
    """Snow on what the sky sees: rays down over the plan box on to `trees` (BVHTree list); where the surface faces up
    (normal.z over `slope`) a soft blanket whose thickness grows from 0 at its rim over `edge` studs. Returns (v, f)."""
    rr = random.Random(seed)
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    H = np.full((nx, ny), np.nan)
    ok = np.zeros((nx, ny), bool)
    for i in range(nx):
        for j in range(ny):
            o = Vector((x0 + i * step, y0 + j * step, top))
            best = None
            for t in trees:
                h = t.ray_cast(o, Vector((0, 0, -1)))
                if h[0] is not None and (best is None or h[0].z > best[0].z):
                    best = h
            if best is None:
                continue
            H[i, j] = best[0].z
            nn = float(noise(np.array([o.x, o.y, best[0].z]), 0.9 / max(edge, 0.5), seed))
            if abs(best[1].z) > slope + 0.12 * nn and best[0].z > zmin and (keep is None or keep(o.x, o.y, best[0].z)):
                ok[i, j] = True
    # a jump of height between neighbours is a rim
    for ax in (0, 1):
        d = np.abs(np.diff(H, axis=ax)) > step * 1.6
        if ax == 0:
            ok[:-1][d] &= H[:-1][d] > H[1:][d]
            ok[1:][d] &= H[1:][d] > H[:-1][d]
        else:
            ok[:, :-1][d] &= H[:, :-1][d] > H[:, 1:][d]
            ok[:, 1:][d] &= H[:, 1:][d] > H[:, :-1][d]
    dist = np.where(ok, 1e3, 0.0)
    dist[0], dist[-1], dist[:, 0], dist[:, -1] = 0, 0, 0, 0
    for _ in range(int(edge / step) + 2):
        p = np.pad(dist, 1)
        dist = np.minimum(dist, np.minimum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]) + step)
    t = np.clip(dist / edge, 0, 1)
    T = thick * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    vid, v, f = {}, [], []

    def vert(i, j):
        if (i, j) not in vid:
            vid[(i, j)] = len(v)
            z = H[i, j] + (T[i, j] * rr.uniform(0.92, 1.08) if dist[i, j] > 0 else -0.12)
            v.append((x0 + i * step, y0 + j * step, z))
        return vid[(i, j)]
    for i in range(nx - 1):
        for j in range(ny - 1):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if sum(dist[q] > 0 for q in c) < 2 or any(np.isnan(H[q]) for q in c):
                continue
            base = max(H[q] for q in c if dist[q] > 0)
            if any(base - H[q] > step * 2.2 for q in c):
                continue
            f.append([vert(*q) for q in c])
    if not f:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    return thin(np.array(v), f, tris)


def split(v, f, g, near=0.3):
    """the mesh cut along g = 0 (g: a number per vertex); a corner within `near` of an edge's length of the line counts
    as lying on it (few new triangles). Returns v, f, inside (True where g < 0), and each triangle's old number"""
    v = [tuple(p) for p in v]
    g = np.array(g, float)
    on = np.zeros(len(g), bool)
    for t in f:
        for i in range(3):
            a, b = int(t[i]), int(t[(i + 1) % 3])
            if g[a] * g[b] < 0:
                k = g[a] / (g[a] - g[b])
                if k < near:
                    on[a] = True
                elif k > 1 - near:
                    on[b] = True
    sg = np.where(on, 0, np.sign(g)).astype(int).tolist()
    mid, out, ins, old = {}, [], [], []

    def cutp(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid:
            t = g[a] / (g[a] - g[b])
            mid[k] = len(v)
            v.append(tuple(v[a][i] + (v[b][i] - v[a][i]) * t for i in range(3)))
        return mid[k]

    def add(n, t, side):
        out.append(t)
        ins.append(side)
        old.append(n)
    for n, t in enumerate(f):
        t = [int(i) for i in t]
        s = [sg[i] for i in t]
        if min(s) >= 0 or max(s) <= 0:
            add(n, t, sum(s) < 0 if any(s) else sum(g[i] for i in t) < 0)
            continue
        if 0 in s:
            k = s.index(0)
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            p = cutp(b, c)
            add(n, [a, b, p], sg[b] < 0)
            add(n, [a, p, c], sg[c] < 0)
            continue
        k = next(i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3])
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        p, q = cutp(a, b), cutp(a, c)
        add(n, [a, p, q], s[k] < 0)
        add(n, [p, b, c], s[k] > 0)
        add(n, [p, c, q], s[k] > 0)
    return np.array(v), np.array(out), np.array(ins), np.array(old)


def paint(v, f, zones, base):
    """materials by zones: [(material, g)], g(points) < 0 inside; the later over the earlier, the borders cut clean"""
    names = np.array([base] * len(f), dtype=object)
    for m, g in zones:
        v, f, ins, old = split(v, f, g(v))
        names = names[old]
        names[ins] = m
    return v, f, names


def snow(fn, lo, hi, step, tris, lift=0.9, bare=0.4, trees=(), zmin=-99.0, wob=0.1, seed=0, crumb=2.5):
    """Snow on a sculpted form: the form lifted by `lift` and drawn in by `bare` shows only over faces whose normal.z is
    over bare / lift; what lies inside the form or under a roof (`trees`: what covers it) is left out."""
    up = np.array([0, 0, lift])

    def g(P):
        return np.maximum(fn(P - up) + bare + wob * noise(P, 0.9, seed), zmin - P[..., 2])
    s = Shape(g, lo, hi, step, tris)
    inner = fn(s.v)
    keep = (inner[s.f] > -0.06).any(1)
    m = s.v[s.f].mean(1)
    for i in np.nonzero(keep)[0]:
        for t in trees:
            if t.ray_cast(Vector(m[i]) + Vector((0, 0, lift + 0.4)), Vector((0, 0, 1)))[0] is not None:
                keep[i] = False
                break
    # (crumbs left out: islands under `crumb` square studs)
    f = s.f[keep]
    up_ = {}

    def root(i):
        while up_.setdefault(i, i) != i:
            up_[i] = i = up_[up_[i]]
        return i
    for t in f:
        for j in (1, 2):
            up_[root(int(t[0]))] = root(int(t[j]))
    a = {}
    ar = np.linalg.norm(np.cross(s.v[f[:, 1]] - s.v[f[:, 0]], s.v[f[:, 2]] - s.v[f[:, 0]]), axis=1) / 2 if len(f) else []
    for t, q in zip(f, ar):
        a[root(int(t[0]))] = a.get(root(int(t[0])), 0) + q
    return s.v, f[[a[root(int(t[0]))] > crumb for t in f]] if len(f) else f
