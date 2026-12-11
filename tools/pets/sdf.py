"""Signed distance modelling for the pets (owner 2026-12-11: "remake the pets properly in Blender").

A creature is a sum of soft shapes (spheres, ellipsoids, round cones, flattened cones for ears, rings of fur tufts)
joined by a smooth minimum, so a neck flows into the head and a leg into the body. The field lives on a voxel grid;
every shape is evaluated only inside its own box (plus its blend radius), which keeps a 10 M voxel grid fast.
Every shape carries a `tag` (the bone it belongs to): each voxel remembers the tag of the nearest raw shape, and the
mesh vertices read it back for their skin weights (petkit.weights).

Coordinates are Blender's (studs): +Z up, the creature faces +Y, its right side is +X.
"""

import math

import numpy as np
from skimage import measure


def _v(p):
    return np.asarray(p, dtype=np.float64)


def rot_between(a, b):
    """The rotation matrix turning unit vector a onto unit vector b."""
    a = _v(a) / np.linalg.norm(a)
    b = _v(b) / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if c < -0.999999:
        # opposite: turn half a circle about any axis normal to a
        axis = np.cross(a, [1, 0, 0])
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(a, [0, 1, 0])
        axis /= np.linalg.norm(axis)
        return 2 * np.outer(axis, axis) - np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def euler(rx=0.0, ry=0.0, rz=0.0):
    """Rotation matrix from degrees about X, then Y, then Z (applied in that order)."""
    x, y, z = (math.radians(a) for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


class Shape:
    """A distance function with a bounding box (lo, hi) and a bone tag."""

    def __init__(self, fn, lo, hi, tag=None):
        self.fn = fn
        self.lo = _v(lo)
        self.hi = _v(hi)
        self.tag = tag

    def at(self, x, y, z):
        return self.fn(x, y, z)


def sphere(c, r, tag=None):
    c = _v(c)

    def fn(x, y, z):
        return np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r

    return Shape(fn, c - r, c + r, tag)


def ellipsoid(c, radii, rot=None, tag=None):
    """An ellipsoid with semi-axes `radii` turned by `rot` (3x3, local -> world)."""
    c = _v(c)
    r = _v(radii)
    m = np.eye(3) if rot is None else _v(rot)
    mt = m.T

    def fn(x, y, z):
        dx, dy, dz = x - c[0], y - c[1], z - c[2]
        qx = mt[0, 0] * dx + mt[0, 1] * dy + mt[0, 2] * dz
        qy = mt[1, 0] * dx + mt[1, 1] * dy + mt[1, 2] * dz
        qz = mt[2, 0] * dx + mt[2, 1] * dy + mt[2, 2] * dz
        k0 = np.sqrt((qx / r[0]) ** 2 + (qy / r[1]) ** 2 + (qz / r[2]) ** 2)
        k1 = np.sqrt((qx / r[0] ** 2) ** 2 + (qy / r[1] ** 2) ** 2 + (qz / r[2] ** 2) ** 2)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

    ext = np.abs(m) @ r
    return Shape(fn, c - ext, c + ext, tag)


def round_cone(a, b, ra, rb, tag=None):
    """A capsule from a (radius ra) to b (radius rb): the exact round cone of Inigo Quilez."""
    a = _v(a)
    b = _v(b)
    ba = b - a
    l2 = float(np.dot(ba, ba))
    rr = ra - rb
    a2 = l2 - rr * rr
    il2 = 1.0 / max(l2, 1e-12)

    def fn(x, y, z):
        pax, pay, paz = x - a[0], y - a[1], z - a[2]
        yv = pax * ba[0] + pay * ba[1] + paz * ba[2]
        zv = yv - l2
        # |pa * l2 - ba * y|^2
        cx = pax * l2 - ba[0] * yv
        cy = pay * l2 - ba[1] * yv
        cz = paz * l2 - ba[2] * yv
        x2 = cx * cx + cy * cy + cz * cz
        y2 = yv * yv * l2
        z2 = zv * zv * l2
        k = math.copysign(1.0, rr) * rr * rr * x2
        out = np.empty_like(x)
        s1 = np.sign(zv) * a2 * z2 > k
        s2 = np.sign(yv) * a2 * y2 < k
        s3 = ~(s1 | s2)
        out[s1] = np.sqrt(x2[s1] + z2[s1]) * il2 - rb
        out[s2] = np.sqrt(x2[s2] + y2[s2]) * il2 - ra
        out[s3] = (np.sqrt(x2[s3] * a2 * il2) + yv[s3] * rr) * il2 - ra
        return out

    r = max(ra, rb)
    lo = np.minimum(a, b) - r
    hi = np.maximum(a, b) + r
    return Shape(fn, lo, hi, tag)


def flat(shape, centre, axis, factor):
    """`shape` squashed toward `centre` along unit `axis` by `factor` (< 1 thinner): ears, flat paws, feathers.
    The distance is scaled back by the factor, which keeps it a safe bound."""
    c = _v(centre)
    n = _v(axis) / np.linalg.norm(axis)
    k = 1.0 / factor - 1.0

    def fn(x, y, z):
        d = (x - c[0]) * n[0] + (y - c[1]) * n[1] + (z - c[2]) * n[2]
        # stretch the point away along the axis: the shape is seen thinner
        return shape.at(x + n[0] * d * k, y + n[1] * d * k, z + n[2] * d * k) * factor

    return Shape(fn, shape.lo, shape.hi, shape.tag)


def chain(points, radii, tag=None, tags=None):
    """Round cones along a polyline: one shape per segment (tags per segment when `tags`)."""
    out = []
    for i in range(len(points) - 1):
        t = tags[i] if tags else tag
        out.append(round_cone(points[i], points[i + 1], radii[i], radii[i + 1], t))
    return out


def tufts(centre, axis, radius, count, length, width, tag=None, spread=0.0, tilt=0.0, seed=1, jitter=0.25,
          start=0.0, sweep=360.0, back=None):
    """A ring of pointed fur tufts round `axis` at `centre`: each a thin round cone from the surface (`radius` out)
    leaning `tilt` degrees toward `back` (a unit vector, default -axis)."""
    rng = np.random.default_rng(seed)
    ax = _v(axis) / np.linalg.norm(axis)
    up = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(ax, up)
    u /= np.linalg.norm(u)
    w = np.cross(ax, u)
    bk = -ax if back is None else _v(back) / np.linalg.norm(back)
    out = []
    for i in range(count):
        a = math.radians(start + sweep * (i + rng.uniform(-jitter, jitter)) / count)
        radial = u * math.cos(a) + w * math.sin(a)
        base = _v(centre) + radial * radius + ax * rng.uniform(-spread, spread)
        t = math.radians(tilt * rng.uniform(0.8, 1.2))
        direction = radial * math.cos(t) + bk * math.sin(t)
        direction /= np.linalg.norm(direction)
        ln = length * rng.uniform(0.75, 1.15)
        tip = base + direction * ln
        out.append(round_cone(base - direction * width, tip, width, width * 0.12, tag))
    return out


class Field:
    """A voxel grid of signed distance with the tag of the nearest shape per voxel."""

    def __init__(self, lo, hi, voxel):
        self.lo = _v(lo)
        self.hi = _v(hi)
        self.voxel = float(voxel)
        self.shape = tuple(int(math.ceil((h - l) / voxel)) + 1 for l, h in zip(self.lo, self.hi))
        self.d = np.full(self.shape, 10.0, dtype=np.float32)
        self.near = np.full(self.shape, 10.0, dtype=np.float32)
        self.own = np.full(self.shape, -1, dtype=np.int16)
        self.tags = []

    def _tag(self, tag):
        if tag is None:
            return -1
        if tag not in self.tags:
            self.tags.append(tag)
        return self.tags.index(tag)

    def _box(self, lo, hi):
        n = np.array(self.shape)
        i0 = np.clip(np.floor((lo - self.lo) / self.voxel).astype(int), 0, n)
        i1 = np.clip(np.ceil((hi - self.lo) / self.voxel).astype(int) + 1, 0, n)
        return i0, i1

    def _grid(self, i0, i1):
        xs = (self.lo[0] + np.arange(i0[0], i1[0]) * self.voxel).astype(np.float64)
        ys = (self.lo[1] + np.arange(i0[1], i1[1]) * self.voxel).astype(np.float64)
        zs = (self.lo[2] + np.arange(i0[2], i1[2]) * self.voxel).astype(np.float64)
        return np.meshgrid(xs, ys, zs, indexing='ij')

    def add(self, shapes, k=0.04, tag=None):
        """Smooth union of each shape (k = blend radius). `tag` overrides the shapes' own."""
        if isinstance(shapes, Shape):
            shapes = [shapes]
        for s in shapes:
            pad = k + 2 * self.voxel
            i0, i1 = self._box(s.lo - pad, s.hi + pad)
            if np.any(i1 <= i0):
                continue
            x, y, z = self._grid(i0, i1)
            p = s.at(x, y, z).astype(np.float32)
            sl = tuple(slice(a, b) for a, b in zip(i0, i1))
            d = self.d[sl]
            if k > 0:
                h = np.clip(0.5 + 0.5 * (p - d) / k, 0.0, 1.0)
                self.d[sl] = p * (1 - h) + d * h - k * h * (1 - h)
            else:
                self.d[sl] = np.minimum(d, p)
            t = self._tag(tag if tag is not None else s.tag)
            if t >= 0:
                near = self.near[sl]
                closer = p < near
                near[closer] = p[closer]
                own = self.own[sl]
                own[closer] = t

    def cut(self, shapes, k=0.02):
        """Smooth subtraction of each shape (eye sockets, the mouth's slit, an ear's hollow)."""
        if isinstance(shapes, Shape):
            shapes = [shapes]
        for s in shapes:
            pad = k + 2 * self.voxel
            i0, i1 = self._box(s.lo - pad, s.hi + pad)
            if np.any(i1 <= i0):
                continue
            x, y, z = self._grid(i0, i1)
            p = s.at(x, y, z).astype(np.float32)
            sl = tuple(slice(a, b) for a, b in zip(i0, i1))
            d = self.d[sl]
            if k > 0:
                h = np.clip(0.5 - 0.5 * (d + p) / k, 0.0, 1.0)
                self.d[sl] = d * (1 - h) + (-p) * h + k * h * (1 - h)
            else:
                self.d[sl] = np.maximum(d, -p)

    def displace(self, fn, lo=None, hi=None):
        """Adds fn(x, y, z) to the distance (fine relief) inside a box (the whole grid by default)."""
        lo = self.lo if lo is None else _v(lo)
        hi = self.hi if hi is None else _v(hi)
        i0, i1 = self._box(lo, hi)
        x, y, z = self._grid(i0, i1)
        sl = tuple(slice(a, b) for a, b in zip(i0, i1))
        self.d[sl] += fn(x, y, z).astype(np.float32)

    def mesh(self):
        """Marching cubes at 0: vertices (studs), triangles, and the tag index of the nearest shape per vertex."""
        verts, faces, _normals, _values = measure.marching_cubes(self.d, level=0.0, spacing=(self.voxel,) * 3)
        verts = verts + self.lo
        idx = np.clip(np.round((verts - self.lo) / self.voxel).astype(int), 0, np.array(self.shape) - 1)
        own = self.own[idx[:, 0], idx[:, 1], idx[:, 2]]
        # skimage winds the faces counter-clockwise seen from the side of higher values (the outside of a signed
        # distance): the normals already point out (checked by the signed volume of a sphere)
        return verts, faces, own

    def owner_at(self, pts):
        idx = np.clip(np.round((_v(pts) - self.lo) / self.voxel).astype(int), 0, np.array(self.shape) - 1)
        return self.own[idx[:, 0], idx[:, 1], idx[:, 2]]


def triangle(a, b, c, r, tag=None):
    """A thin slab round the triangle abc (`r` = half its thickness, rounded edges): a wing's membrane panel.
    Inigo Quilez's unsigned distance to a triangle, minus r."""
    a, b, c = _v(a), _v(b), _v(c)
    ba, cb, ac = b - a, c - b, a - c
    nor = np.cross(ba, ac)
    n2 = float(nor @ nor)
    cba = np.cross(ba, nor)
    ccb = np.cross(cb, nor)
    cac = np.cross(ac, nor)

    def fn(x, y, z):
        p = np.stack([x, y, z], axis=-1)
        pa, pb, pc = p - a, p - b, p - c
        inside = (np.sign(pa @ cba) + np.sign(pb @ ccb) + np.sign(pc @ cac)) >= 2.0

        def edge(e, q):
            t = np.clip((q @ e) / float(e @ e), 0, 1)
            d = e * t[..., None] - q
            return (d * d).sum(axis=-1)

        out_d = np.minimum(np.minimum(edge(ba, pa), edge(cb, pb)), edge(ac, pc))
        in_d = (pa @ nor) ** 2 / n2
        return np.sqrt(np.where(inside, in_d, out_d)) - r

    lo = np.minimum(np.minimum(a, b), c) - r
    hi = np.maximum(np.maximum(a, b), c) + r
    return Shape(fn, lo, hi, tag)
