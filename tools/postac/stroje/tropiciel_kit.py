"""Kit for the outfit "Tropiciel" (postac.tropiciel; copied from straznik_lasu_kit.py, R02): mesh building
with pattern UVs, one atlas, painted texture, AO bake, renders.

Every surface is built with a "pattern UV" in studs (u round a ring or across a strap, v along it), grouped in
islands (one island = one painted material region). The atlas packs the islands as rectangles (shelf packing) at
a common texel density, so the texture is painted in numpy straight from the stud coordinates of each pixel
(quilting, seams, stitches, wear at the hems, metal edges), a height map from the same functions becomes the
normal map, and a Cycles AO bake darkens the hollows. Small parts (rivets, buttons, keys) share swatch islands.

Blender axes like lclib/cialo_b: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import math
import os

import bpy  # noqa: I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import lclib

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ATLAS = 1024
PAD = 4


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------------------
# islands


class Island:
    def __init__(self, name, style, density=1.0, shared=False, **params):
        self.name, self.style, self.density, self.shared, self.params = name, style, density, shared, params
        self.lo = [1e9, 1e9]
        self.hi = [-1e9, -1e9]
        self.gb = None  # bounds of the main grids (no rims, caps)
        self.rect = None  # (x0, y0, w, h) px incl. padding
        self.scale = None  # px per stud
        self.rot = False  # stored turned: atlas x = pattern v

    def grow(self, uv):
        for k in (0, 1):
            self.lo[k] = min(self.lo[k], uv[k])
            self.hi[k] = max(self.hi[k], uv[k])

    def grow_gb(self, u0, u1, v0, v1):
        if self.gb is None:
            self.gb = [u0, u1, v0, v1]
        else:
            g = self.gb
            self.gb = [min(g[0], u0), max(g[1], u1), min(g[2], v0), max(g[3], v1)]


ISL = {}


def island(name, style=None, density=1.0, shared=False, **params):
    if name not in ISL:
        ISL[name] = Island(name, style or name, density, shared, **params)
    return ISL[name]


def reset_islands():
    ISL.clear()


def right_of(isl):
    """The right-side twin of a left-side island (same style and params, own pixels: own AO)."""
    if isl.shared:
        return isl
    name = isl.name + "_R"
    if name not in ISL:
        r = Island(name, isl.style, isl.density, False, **{})
        r.params = isl.params
        ISL[name] = r
    r = ISL[name]
    r.gb = list(isl.gb) if isl.gb else None
    return r


# ---------------------------------------------------------------------------------------------------------------
# superellipse rings


def se(t, a, b, n):
    ct, st = math.cos(t), math.sin(t)
    return math.copysign(abs(ct) ** (2.0 / n), ct) * a, math.copysign(abs(st) ** (2.0 / n), st) * b


def ring(c, u, v, a, b, n=2.0, count=16, t0=None, t1=None, mod=None):
    """Points of a superellipse round c (closed: `count` points; open arc: t0..t1 inclusive). mod(t) scales the
    radius (folds)."""
    if t0 is None:
        ts = [2 * math.pi * i / count + math.pi / count for i in range(count)]
    else:
        ts = [t0 + (t1 - t0) * i / (count - 1) for i in range(count)]
    out = []
    for t in ts:
        x, y = se(t, a, b, n)
        k = mod(t) if mod else 1.0
        out.append(c + u * (x * k) + v * (y * k))
    return out


# ---------------------------------------------------------------------------------------------------------------
# sub-meshes


class Sub:
    """Points and faces with per-face loop UVs (pattern studs), an island and a metal flag per face."""

    def __init__(self):
        self.co, self.faces, self.uvs, self.isl, self.metal = [], [], [], [], []

    def verts(self, pts):
        s = len(self.co)
        self.co.extend(Vector(p) for p in pts)
        return list(range(s, s + len(pts)))

    def face(self, idx, uv, isl, metal=False):
        self.faces.append(tuple(idx))
        self.uvs.append([tuple(x) for x in uv])
        self.isl.append(isl)
        self.metal.append(metal)
        for x in uv:
            isl.grow(x)

    def extend(self, o):
        b = len(self.co)
        self.co.extend(Vector(p) for p in o.co)
        self.faces.extend(tuple(b + i for i in f) for f in o.faces)
        self.uvs.extend(o.uvs)
        self.isl.extend(o.isl)
        self.metal.extend(o.metal)
        return self

    def transformed(self, M):
        s = Sub()
        s.co = [M @ p for p in self.co]
        s.faces, s.uvs, s.isl, s.metal = list(self.faces), list(self.uvs), list(self.isl), list(self.metal)
        return s

    def mirrored(self, own=True):
        """Mirror in x; own=True gives the faces the right-side twins of their islands."""
        s = Sub()
        s.co = [Vector((-p.x, p.y, p.z)) for p in self.co]
        s.faces = [tuple(reversed(f)) for f in self.faces]
        s.uvs = [list(reversed(u)) for u in self.uvs]
        s.metal = list(self.metal)
        s.isl = [right_of(i) if own else i for i in self.isl]
        for i, uv in zip(s.isl, s.uvs):
            for x in uv:
                i.grow(x)
        return s

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)

    # -- grids ----------------------------------------------------------------------------------------------
    def grid(self, rings, isl, closed=True, closed_v=False, metal=False, u0=0.0, v0=0.0, gb=True):
        """Quads between rows of points (`rings`, all the same length). u = mean arc length across a row, v = mean
        distance between rows (studs). closed: the rows wrap; closed_v: the last row joins the first."""
        n, m = len(rings[0]), len(rings)
        seg = n if closed else n - 1
        avg = []
        for i in range(seg):
            avg.append(sum((r[(i + 1) % n] - r[i]).length for r in rings) / m)
        us = [u0]
        for a in avg:
            us.append(us[-1] + a)
        rows = m + (1 if closed_v else 0)
        vs = [v0]
        for j in range(rows - 1):
            r0, r1 = rings[j], rings[(j + 1) % m]
            vs.append(vs[-1] + sum((r1[i] - r0[i]).length for i in range(n)) / n)
        idx = [self.verts(r) for r in rings]
        for j in range(rows - 1):
            ja, jb = j, (j + 1) % m
            for i in range(seg):
                i2 = (i + 1) % n
                f = (idx[ja][i], idx[ja][i2], idx[jb][i2], idx[jb][i])
                uv = [(us[i], vs[j]), (us[i + 1], vs[j]), (us[i + 1], vs[j + 1]), (us[i], vs[j + 1])]
                self.face(f, uv, isl, metal)
        if gb:
            isl.grow_gb(us[0], us[-1], vs[0], vs[-1])
        return idx, us, vs

    def cap(self, idx_row, us, v, pole, isl, dv=0.05, flip=False, metal=False):
        """Fan from a closed row of vertex indices to a pole point."""
        n = len(idx_row)
        pi = self.verts([pole])[0]
        for i in range(n):
            a, b = idx_row[i], idx_row[(i + 1) % n]
            um = (us[i] + us[i + 1]) / 2
            if flip:
                self.face((b, a, pi), [(us[i + 1], v), (us[i], v), (um, v - dv)], isl, metal)
            else:
                self.face((a, b, pi), [(us[i], v), (us[i + 1], v), (um, v + dv)], isl, metal)


def grid_normals(rings, closed, closed_v=False):
    n, m = len(rings[0]), len(rings)
    out = []
    for j in range(m):
        row = []
        for i in range(n):
            if closed:
                a, b = rings[j][(i - 1) % n], rings[j][(i + 1) % n]
            else:
                a, b = rings[j][max(i - 1, 0)], rings[j][min(i + 1, n - 1)]
            if closed_v:
                c, d = rings[(j - 1) % m][i], rings[(j + 1) % m][i]
            else:
                c, d = rings[max(j - 1, 0)][i], rings[min(j + 1, m - 1)][i]
            nn = (b - a).cross(d - c)
            row.append(nn.normalized() if nn.length > 1e-9 else Vector((0, 0, 1)))
        out.append(row)
    return out


def shell(sub, rings, thick, isl, isl_in, out, closed=False, closed_v=False, metal=False, rims=True, inner=True):
    """A sheet with a thickness: outer grid (island isl), inner grid offset by `thick` against `out(p)` (the
    outward direction hint), rims on the open edges (UVs just outside the outer island's edges). inner=False: the
    inner grid's points are made (the rims need them) but not its faces (a strap lying on a surface)."""
    nr = grid_normals(rings, closed, closed_v)
    s = 0.0
    for j in range(0, len(rings), max(1, len(rings) // 4)):
        for i in range(0, len(rings[0]), max(1, len(rings[0]) // 4)):
            s += nr[j][i].dot(out(rings[j][i]))
    sg = 1.0 if s >= 0 else -1.0
    inner_pts = [[p - nr[j][i] * (sg * thick) for i, p in enumerate(r)] for j, r in enumerate(rings)]
    io, us, vs = sub.grid(rings, isl, closed=closed, closed_v=closed_v, metal=metal)
    if inner:
        ii, _, _ = sub.grid(inner_pts, isl_in, closed=closed, closed_v=closed_v, metal=metal, gb=False)
    else:
        ii = [sub.verts(r) for r in inner_pts]
    if not rims:
        return io, us, vs, ii
    n, m = len(rings[0]), len(rings)
    t = thick
    if not closed:
        for col, uo in ((0, us[0] - t), (n - 1, us[-1] + t)):
            rows = m + (1 if closed_v else 0)
            for j in range(rows - 1):
                ja, jb = j, (j + 1) % m
                f = (io[ja][col], io[jb][col], ii[jb][col], ii[ja][col])
                uc = us[col]
                sub.face(f, [(uc, vs[j]), (uc, vs[j + 1]), (uo, vs[j + 1]), (uo, vs[j])], isl, metal)
    if not closed_v:
        seg = n if closed else n - 1
        for row, vo in ((0, vs[0] - t), (m - 1, vs[-1] + t)):
            for i in range(seg):
                i2 = (i + 1) % n
                f = (io[row][i], io[row][i2], ii[row][i2], ii[row][i])
                vc = vs[row]
                sub.face(f, [(us[i], vc), (us[i + 1], vc), (us[i + 1], vo), (us[i], vo)], isl, metal)
    return io, us, vs, ii


# ---------------------------------------------------------------------------------------------------------------
# paths: tubes, ribbons, blobs, discs


def frames(path, up=None, closed=False):
    """Tangent and two normals per path point; `up` = a vector or a list (one per point) the first normal leans to."""
    n = len(path)
    T = []
    for i in range(n):
        if closed:
            d = path[(i + 1) % n] - path[(i - 1) % n]
        else:
            d = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        T.append(d.normalized())
    N, B = [], []
    for i in range(n):
        if up is None:
            u = N[-1] if N else (Z if abs(T[0].dot(Z)) < 0.9 else X)
        elif isinstance(up, list):
            u = up[i]
        else:
            u = up
        nn = (u - T[i] * u.dot(T[i]))
        if nn.length < 1e-6:
            nn = T[i].orthogonal()
        nn.normalize()
        N.append(nn)
        B.append(T[i].cross(nn).normalized())
    return T, N, B


def tube(sub, path, rad, isl, count=6, closed_path=False, up=None, n_exp=2.0, caps=True, metal=False, mod=None):
    """A tube along `path`; rad = r, (a, b) or a list of either per point (a along the first normal)."""
    T, N, B = frames(path, up, closed_path)
    rings = []
    for i, p in enumerate(path):
        r = rad[i] if isinstance(rad, list) else rad
        a, b = (r, r) if not isinstance(r, tuple) else r
        rings.append(ring(p, N[i], B[i], a, b, n_exp, count, mod=mod))
    idx, us, vs = sub.grid(rings, isl, closed=True, closed_v=closed_path, metal=metal)
    if caps and not closed_path:
        r0 = rad[0] if isinstance(rad, list) else rad
        r1 = rad[-1] if isinstance(rad, list) else rad
        a0 = r0 if not isinstance(r0, tuple) else min(r0)
        a1 = r1 if not isinstance(r1, tuple) else min(r1)
        sub.cap(idx[0], us, vs[0], path[0] - T[0] * a0 * 0.5, isl, dv=a0, flip=True, metal=metal)
        sub.cap(idx[-1], us, vs[-1], path[-1] + T[-1] * a1 * 0.5, isl, dv=a1, metal=metal)
    return rings


def ribbon(sub, path, normals, width, thick, isl, isl_in, closed_path=False, K=2, metal=False, rims=True, inner=True):
    """A flat strap lying on a surface: rows across `width` (scalar or per point) at each path point, the thin side
    along `normals`, then a shell of `thick` towards -normal."""
    T, N, B = frames(path, normals, closed_path)
    rows = []
    for i, p in enumerate(path):
        w = width[i] if isinstance(width, list) else width
        rows.append([p + B[i] * (w * (k / (K - 1) - 0.5)) for k in range(K)])
    nmap = {}
    for i, r in enumerate(rows):
        for q in r:
            nmap[tuple(round(c, 6) for c in q)] = N[i]

    def out(q):
        return nmap.get(tuple(round(c, 6) for c in q), N[0])

    return shell(sub, rows, thick, isl, isl_in, out, closed=False, closed_v=closed_path, metal=metal, rims=rims,
                 inner=inner)


def blob(sub, c, r, isl, axes=(X, Y, Z), nu=8, nv=5, metal=False, bump=None):
    """An ellipsoid (r = (rx, ry, rz) along axes), lat-long rings with pole caps; bump(theta, phi) scales the radius."""
    ax, ay, az = axes
    rings = []
    for j in range(1, nv):
        ph = -math.pi / 2 + math.pi * j / nv
        row = []
        for i in range(nu):
            th = 2 * math.pi * i / nu
            k = bump(th, ph) if bump else 1.0
            row.append(c + ax * (r[0] * math.cos(ph) * math.cos(th) * k) + ay * (r[1] * math.cos(ph) * math.sin(th) * k)
                       + az * (r[2] * math.sin(ph) * k))
        rings.append(row)
    idx, us, vs = sub.grid(rings, isl, closed=True, metal=metal)
    sub.cap(idx[0], us, vs[0], c - az * r[2], isl, dv=r[2] * 0.5, flip=True, metal=metal)
    sub.cap(idx[-1], us, vs[-1], c + az * r[2], isl, dv=r[2] * 0.5, metal=metal)


def disc(sub, c, nrm, up, r, thick, isl, isl_back, count=14, rows=3, metal=False, dome=0.0):
    """A coin: front face planar-mapped (u, v) = (x + r, y + r) in island isl, a rim and a back face."""
    nrm = nrm.normalized()
    ux = up.cross(nrm).normalized()
    uy = nrm.cross(ux).normalized()
    front = []
    for k in range(1, rows + 1):
        rr = r * k / rows
        h = dome * (1 - (k / rows) ** 2)
        front.append([c + nrm * h + ux * (rr * math.cos(2 * math.pi * i / count)) + uy * (rr * math.sin(2 * math.pi * i / count))
                      for i in range(count)])
    back = [p - nrm * thick for p in front[-1]]
    pts = [c + nrm * dome] + [p for row in front for p in row] + back + [c - nrm * thick]
    base = sub.verts(pts)

    def uvp(p):
        d = p - c
        return (d.dot(ux) + r, d.dot(uy) + r)

    ci = base[0]
    rowi = [[base[1 + k * count + i] for i in range(count)] for k in range(rows)]
    bi = [base[1 + rows * count + i] for i in range(count)]
    cb = base[-1]
    for i in range(count):
        i2 = (i + 1) % count
        sub.face((ci, rowi[0][i], rowi[0][i2]), [uvp(pts[0]), uvp(sub.co[rowi[0][i]]), uvp(sub.co[rowi[0][i2]])], isl, metal)
        for k in range(rows - 1):
            f = (rowi[k][i], rowi[k + 1][i], rowi[k + 1][i2], rowi[k][i2])
            sub.face(f, [uvp(sub.co[q]) for q in f], isl, metal)
        f = (rowi[-1][i], bi[i], bi[i2], rowi[-1][i2])
        sub.face(f, [(i / count * 2 * math.pi * r, 0), (i / count * 2 * math.pi * r, thick),
                     ((i + 1) / count * 2 * math.pi * r, thick), ((i + 1) / count * 2 * math.pi * r, 0)], isl_back, metal)
        sub.face((cb, bi[i2], bi[i]), [(0.0, 0.05), (0.05, 0.0), (0.0, 0.0)], isl_back, metal)
    isl.grow_gb(0, 2 * r, 0, 2 * r)


# ---------------------------------------------------------------------------------------------------------------
# pieces -> objects


class Piece:
    """One Blender object: sub-meshes with their per-vertex bone weights."""

    def __init__(self, name):
        self.name = name
        self.sub = Sub()
        self.w = []

    def add(self, sub, wfn):
        self.sub.extend(sub)
        self.w.extend(wfn(p) for p in sub.co)

    def tris(self):
        return self.sub.tris()


def rigid(bone):
    return lambda p: {bone: 1.0}


def atlas_px(isl, u, v):
    x0, y0, _, _ = isl.rect
    s = isl.scale
    if isl.rot:
        return x0 + PAD + (v - isl.lo[1]) * s, y0 + PAD + (u - isl.lo[0]) * s
    return x0 + PAD + (u - isl.lo[0]) * s, y0 + PAD + (v - isl.lo[1]) * s


def atlas_uv(isl, uv):
    x, y = atlas_px(isl, uv[0], uv[1])
    return (x / ATLAS, y / ATLAS)


def to_object(piece, arm, mats):
    """A mesh object with UVMap = atlas UVs, material slot 0 cloth / 1 metal, sharp rims, skinned to `arm`."""
    s = piece.sub
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in s.co]
    bm.verts.ensure_lookup_table()
    uvl = bm.loops.layers.uv.new("UVMap")
    made = []
    for f, uv, isl, metal in zip(s.faces, s.uvs, s.isl, s.metal):
        if len(set(f)) < len(f):
            continue
        try:
            bf = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        bf.material_index = 1 if metal else 0
        bf.smooth = True
        for loop, x in zip(bf.loops, uv):
            loop[uvl].uv = atlas_uv(isl, x)
        made.append(bf)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(70):
            e.smooth = False
    me = bpy.data.meshes.new(piece.name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = lclib.link(bpy.data.objects.new(piece.name, me))
    groups = {}
    for i, w in enumerate(piece.w):
        top = sorted(((k, x) for k, x in w.items() if x > 1e-3), key=lambda kv: -kv[1])[:4]
        tot = sum(x for _, x in top) or 1.0
        for k, x in top:
            if k not in groups:
                groups[k] = ob.vertex_groups.new(name=k)
            groups[k].add([i], x / tot, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    return ob


# ---------------------------------------------------------------------------------------------------------------
# atlas packing


def _maxrects(items, commit):
    """MaxRects packing (best short side fit) of (h, w, island, scale, rot) items into the ATLAS square."""
    free = [(0, 0, ATLAS, ATLAS)]  # x, y, w, h
    for h, w, i, s, rot in items:
        best, score = None, None
        for fx, fy, fw, fh in free:
            if w <= fw and h <= fh:
                sc = (min(fw - w, fh - h), max(fw - w, fh - h))
                if score is None or sc < score:
                    best, score = (fx, fy), sc
        if best is None:
            return False
        x, y = best
        if commit:
            i.rect, i.scale, i.rot = (x, y, w, h), s, rot
        nf = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                nf.append((fx, fy, fw, fh))
                continue
            if x > fx:
                nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw:
                nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy:
                nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh:
                nf.append((fx, y + h, fw, fy + fh - y - h))
        # drop free rectangles inside others
        free = [r for k, r in enumerate(nf)
                if not any(k != m and q[0] <= r[0] and q[1] <= r[1] and q[0] + q[2] >= r[0] + r[2]
                           and q[1] + q[3] >= r[1] + r[3] and (q != r or m < k) for m, q in enumerate(nf))]
    return True


def pack(islands):
    """MaxRects packing of the islands' stud rectangles at one density (binary search for the largest that fits);
    each island's own `density` scales its texels (more where the camera looks)."""
    isls = [i for i in islands if i.hi[0] > i.lo[0]]

    def items_at(d, order):
        items = []
        for i in isls:
            s = d * i.density
            du, dv = (i.hi[0] - i.lo[0]) * s, (i.hi[1] - i.lo[1]) * s
            rot = dv > du and not i.params.get("norot")
            if rot:
                du, dv = dv, du
            items.append((int(math.ceil(dv)) + 2 * PAD, int(math.ceil(du)) + 2 * PAD, i, s, rot))
        keys = {"h": lambda t: (-t[0], -t[1]), "area": lambda t: -t[0] * t[1], "side": lambda t: -max(t[0], t[1]),
                "w": lambda t: (-t[1], -t[0])}
        items.sort(key=keys[order])
        return items

    best = (0.0, "h")
    for order in ("h", "area", "side", "w"):
        lo, hi = 10.0, 1000.0
        for _ in range(30):
            mid = (lo + hi) / 2
            if _maxrects(items_at(mid, order), False):
                lo = mid
            else:
                hi = mid
        if lo > best[0]:
            best = (lo, order)
    _maxrects(items_at(best[0], best[1]), True)
    return best[0]


# ---------------------------------------------------------------------------------------------------------------
# painting helpers (numpy, sRGB 0..1)

_RNG = np.random.default_rng(11)
_LAT = _RNG.random((256, 256))


def C(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def vnoise(u, v, f, seed=0):
    x = u * f + seed * 17.31
    y = v * f + seed * 31.77
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    sx, sy = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a = _LAT[xi & 255, yi & 255]
    b = _LAT[(xi + 1) & 255, yi & 255]
    c = _LAT[xi & 255, (yi + 1) & 255]
    d = _LAT[(xi + 1) & 255, (yi + 1) & 255]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy


def fbm(u, v, f, octaves=4, seed=0):
    tot, amp, norm = 0.0, 1.0, 0.0
    for k in range(octaves):
        tot = tot + amp * vnoise(u, v, f * (2 ** k), seed + k)
        norm += amp
        amp *= 0.5
    return tot / norm


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    t = np.asarray(t)
    if t.ndim and t.shape[-1] != 3:
        t = t[..., None]
    return a * (1 - t) + b * t


def dash(a, period, duty=0.55):
    """Hand stitches along `a`: (Tropiciel v2) the spacing wanders, each stitch has its own length and about one in
    fifteen is missing, so a seam never reads as an even row of identical dashes."""
    w = a + period * (0.22 * np.sin(2 * math.pi * a / (period * 3.7)) + 0.12 * np.sin(2 * math.pi * a / (period * 1.9) + 1.3))
    idx = np.floor(w / period)
    hsh = np.mod(np.sin(idx * 12.9898 + 78.233) * 43758.5453, 1.0)
    d = duty * (0.78 + 0.44 * hsh)
    return ((np.mod(w, period) / period) < d) & (hsh > 0.065)


# ---------------------------------------------------------------------------------------------------------------
# baking and the material


def bake_ao(objs, samples=24, distance=0.6):
    """Cycles AO of the selected objects (everything else in the scene occludes) into a float image."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    if sc.world is None:
        sc.world = bpy.data.worlds.new("bakeworld")
    sc.world.light_settings.distance = distance
    img = bpy.data.images.new("AO", ATLAS, ATLAS, alpha=False, float_buffer=True)
    img.generated_color = (1, 1, 1, 1)
    mat = bpy.data.materials.new("bake_ao")
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    mat.node_tree.nodes.active = node
    saved = {}
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        saved[ob.name] = list(ob.data.materials)
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    sc.render.bake.margin = 6
    sc.render.bake.use_clear = False
    bpy.ops.object.bake(type="AO", margin=6, use_clear=False)
    a = np.empty(ATLAS * ATLAS * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    ao = a.reshape(ATLAS, ATLAS, 4)[:, :, 0].copy()  # rows bottom-up, like our painting arrays
    for ob in objs:
        ob.data.materials.clear()
        for m in saved[ob.name]:
            ob.data.materials.append(m)
        ob.select_set(False)
    return ao


def outfit_materials(color_path, normal_path, name):
    """Cloth (slot 0) and metal (slot 1): the same atlas and normal map, different roughness."""
    col = bpy.data.images.load(color_path, check_existing=True)
    nor = bpy.data.images.load(normal_path, check_existing=True)
    nor.colorspace_settings.name = "Non-Color"
    out = []
    for slot, (rough, spec, metal) in enumerate(((0.82, 0.35, 0.0), (0.40, 0.5, 0.55))):
        mat = bpy.data.materials.new("%s_%s" % (name, ("cloth", "metal")[slot]))
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = col
        tex.interpolation = "Linear"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = nor
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "UVMap"
        nm.inputs["Strength"].default_value = 1.0
        nt.links.new(ntex.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        out.append(mat)
    return out


# ---------------------------------------------------------------------------------------------------------------
# render scene


def look_scene(res, samples=28):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sc.world = world
    cam = lclib.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    sc.camera = cam
    # key (cool, from camera upper left), warm side light (lantern colour, from the right and a little behind), fill
    key = lclib.link(bpy.data.objects.new("Key", bpy.data.lights.new("Key", "SUN")))
    key.data.energy = 2.6
    key.data.color = (0.86, 0.92, 1.0)
    key.data.angle = math.radians(8)
    warm = lclib.link(bpy.data.objects.new("Warm", bpy.data.lights.new("Warm", "AREA")))
    warm.data.energy = 900
    warm.data.size = 3.0
    warm.data.color = (1.0, 0.68, 0.36)
    return cam, key, warm


def aim(ob, target, loc):
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def place_lights(key, warm, cam_dir, centre):
    """cam_dir: unit vector from the centre towards the camera (horizontal part used)."""
    d = Vector((cam_dir.x, cam_dir.y, 0)).normalized()
    side = Vector((-d.y, d.x, 0))  # camera's left
    kd = (d * 0.8 + side * 0.7 + Vector((0, 0, 1.1))).normalized()
    key.rotation_euler = (-kd).to_track_quat("-Z", "Y").to_euler()
    wl = Vector(centre) + (-side * 6.0) + (-d * 2.5) + Vector((0, 0, 1.5))
    aim(warm, centre, wl)


def shoot(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    from PIL import Image

    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


__all__ = ["Matrix", "BVHTree"]
