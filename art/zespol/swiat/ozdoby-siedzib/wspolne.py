"""Shared tools of the seat props' two builds (build_wild.py, build_frost.py): geometry, export, renders.

Blender units = studs at the game's final size (player 5 tall), Z up, a piece's front is -Y, its foot at z 0; every
piece reaches a little under 0, so it meets uneven ground. Flat colours, one material per colour.
"""
import math
import os
import random
import sys

import bpy  # noqa: E402  (first: it brings bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * math.pi
rad = math.radians


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


# ---------------------------------------------------------------- store: piece -> material -> bmesh
STORE = {}
PIECE = ['']
XF = [Matrix.Identity(4)]


def begin(name):
    PIECE[0] = name
    STORE[name] = {}


def X():
    return XF[-1]


def mtx(c=(0, 0, 0), rot=(0, 0, 0), s=1.0):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(s, 4)


class at:
    """A nested frame: `with at((x, y, z), (rx, ry, rz), scale)`."""

    def __init__(self, c=(0, 0, 0), rot=(0, 0, 0), s=1.0):
        self.M = X() @ mtx(c, rot, s)

    def __enter__(self):
        XF.append(self.M)

    def __exit__(self, *a):
        XF.pop()


def emit(b, m, paint=None, M=None, closed=True):
    """Moves a primitive into the piece: outward normals, then every face to `m` or to what paint(centre, normal, face
    index) says (piece space)."""
    b.faces.ensure_lookup_table()
    if closed:
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.transform(X() if M is None else X() @ M)
    b.normal_update()
    b.faces.ensure_lookup_table()
    buckets = {}
    for i, f in enumerate(b.faces):
        k = (paint(f.calc_center_median(), f.normal, i) if paint else None) or m
        buckets.setdefault(k, []).append(f)
    for k, fs in buckets.items():
        d = STORE[PIECE[0]].setdefault(k, bmesh.new())
        mp = {}
        for f in fs:
            vs = []
            for v in f.verts:
                if v not in mp:
                    mp[v] = d.verts.new(v.co)
                vs.append(mp[v])
            try:
                d.faces.new(vs)
            except ValueError:
                pass
    b.free()


def up(mat, k=0.6, zmin=-99.0):
    """Paint: faces looking up (snow, moss, ash on top)."""
    return lambda c, n, i: mat if n.z > k and c.z > zmin else None


# ---------------------------------------------------------------- primitives
def hull(m, pts, M=None, paint=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    emit(b, m, paint, M)


def box(m, c, s, rot=(0, 0, 0), paint=None, ch=0.0, taper=(1, 1)):
    """A box (centre, size); `ch` chamfers its edges, `taper` narrows its top."""
    h = [v / 2 for v in s]
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                tx, ty = taper if sz > 0 else (1, 1)
                for k in (range(3) if ch else (None,)):
                    d = [ch if j != k else 0.0 for j in range(3)] if ch else (0, 0, 0)
                    pts.append((sx * (h[0] * tx - d[0]), sy * (h[1] * ty - d[1]), sz * (h[2] - d[2])))
    hull(m, pts, mtx(c, rot), paint)


def boxr(m, x0, x1, y0, y1, z0, z1, **k):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), **k)


def along(a, b_, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    return Matrix.Translation(a) @ (b_ - a).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')


def beam(m, a, b_, w, t=None, roll=0.0, paint=None, ch=0.0):
    """A squared timber from a to b, w wide, t thick."""
    L = (Vector(b_) - Vector(a)).length
    with_m = along(a, b_, roll) @ Matrix.Translation((0, 0, L / 2))
    t = t or w
    h = (w / 2, t / 2, L / 2)
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                if ch:
                    pts += [(sx * (h[0] - ch), sy * h[1], sz * h[2]), (sx * h[0], sy * (h[1] - ch), sz * h[2])]
                else:
                    pts.append((sx * h[0], sy * h[1], sz * h[2]))
    hull(m, pts, with_m, paint)


def loft(m, rings, paint=None, M=None, cap=(True, True), recalc=True):
    """Skin over rings of the same number of points; a ring of one point is a tip."""
    b = bmesh.new()
    vr = [[b.verts.new(Vector(p)) for p in r] for r in rings]
    for r0, r1 in zip(vr, vr[1:]):
        n = max(len(r0), len(r1))
        for i in range(n):
            j = (i + 1) % n
            if len(r0) == 1:
                f = [r0[0], r1[j], r1[i]]
            elif len(r1) == 1:
                f = [r0[i], r0[j], r1[0]]
            else:
                f = [r0[i], r0[j], r1[j], r1[i]]
            b.faces.new(f)
    if cap[0] and len(vr[0]) > 2:
        b.faces.new(vr[0][::-1])
    if cap[1] and len(vr[-1]) > 2:
        b.faces.new(vr[-1])
    emit(b, m, paint, M, recalc)


def ring(c, rx, ry, n, phase=0.5, z=None, jit=0.0, rr=None, power=1.0):
    """An ellipse (or with power < 1 a squarer one) in the XY plane."""
    out = []
    for i in range(n):
        a = TAU * (i + phase) / n
        k = 1 + (rr.uniform(-jit, jit) if rr else 0)
        ca, sa = math.cos(a), math.sin(a)
        ca = math.copysign(abs(ca) ** power, ca)
        sa = math.copysign(abs(sa) ** power, sa)
        out.append((c[0] + rx * ca * k, c[1] + ry * sa * k, (c[2] if len(c) > 2 else 0) if z is None else z))
    return out


def lathe(m, prof, n=10, M=None, jit=0.0, seed=1, paint=None, phase=0.5, cap=(True, True), recalc=True):
    """A turned shape: prof = [(radius, z)] (radius 0: a tip)."""
    rr = random.Random(seed)
    rings = []
    for r, z in prof:
        rings.append([(0, 0, z)] if r <= 1e-6 else ring((0, 0), r, r, n, phase, z, jit, rr))
    loft(m, rings, paint, M, cap, recalc)


def band(m, r, z, h, n=10, r2=None):
    """A hoop's outer face only (it lies on a turned body)."""
    lathe(m, [(r, z), (r if r2 is None else r2, z + h)], n, cap=(False, False), recalc=False)


def cyl(m, a, b_, r, n=8, r2=None, paint=None, phase=0.5):
    L = (Vector(b_) - Vector(a)).length
    lathe(m, [(r, 0), (r if r2 is None else r2, L)], n, along(a, b_), paint=paint, phase=phase)


def log(m, a, b_, r, n=8, r2=None, end='sloj', jit=0.0, seed=1, paint=None):
    """A round log with its cut ends in the material `end`."""
    L = (Vector(b_) - Vector(a)).length
    M = along(a, b_)
    d = (X() @ M).to_3x3() @ Vector((0, 0, 1))
    d.normalize()

    def p(c, nr, i):
        return end if end and abs(nr.dot(d)) > 0.9 else (paint(c, nr, i) if paint else None)
    lathe(m, [(r, 0), (r if r2 is None else r2, L)], n, M, jit, seed, p)


def tube(m, path, radii, n=6, paint=None, ell=1.0, jit=0.0, seed=1, roll=0.0, twist=0.0, lobes=None, M=None):
    """A bent limb along `path` (points), radius per point (0: a tip). `ell`: the section's second radius; `lobes`
    (count, depth) flutes it, `twist` turns the section along the way (radians a point)."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    if not hasattr(radii, '__len__'):
        radii = [radii] * len(P)
    rings = []
    t0 = (P[1] - P[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((0, 1, 0))
    u = t0.cross(ref).normalized()
    for i, p in enumerate(P):
        t = ((P[i + 1] - p).normalized() if i == 0 else (p - P[i - 1]).normalized() if i == len(P) - 1
             else ((P[i + 1] - p).normalized() + (p - P[i - 1]).normalized()).normalized())
        u = (u - t * u.dot(t)).normalized()
        w = t.cross(u)
        if radii[i] <= 1e-6:
            rings.append([tuple(p)])
            continue
        q = []
        for k in range(n):
            a = TAU * (k + 0.5) / n + roll + twist * i
            r = radii[i] * (1 + rr.uniform(-jit, jit))
            if lobes:
                r *= 1 + lobes[1] * math.cos(lobes[0] * TAU * (k + 0.5) / n)
            q.append(tuple(p + u * (r * math.cos(a)) + w * (r * ell * math.sin(a))))
        rings.append(q)
    loft(m, rings, paint, M)


def curve(pts, k):
    """Catmull-Rom through pts, k steps a span."""
    P = [Vector(p) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b_, c, d = P[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(0.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return out


def lerps(vals, n):
    """A list of values stretched to n."""
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(vals) - 1)
        k = min(int(t), len(vals) - 2)
        out.append(vals[k] + (vals[k + 1] - vals[k]) * (t - k))
    return out


def ell(m, c, r, nr=8, ns=5, rot=(0, 0, 0), paint=None, jit=0.0, seed=1):
    rr = random.Random(seed)
    rings = [[(0, 0, -r[2])]]
    for j in range(1, ns):
        th = math.pi * j / ns
        rings.append(ring((0, 0), r[0] * math.sin(th), r[1] * math.sin(th), nr, 0.5 * (j % 2), -r[2] * math.cos(th), jit, rr))
    rings.append([(0, 0, r[2])])
    loft(m, rings, paint, mtx(c, rot))


def rock(m, c, s, seed, n=14, paint=None, sq=0.0, rot=None):
    """A faceted boulder; sq > 0 makes it blockier."""
    rr = random.Random(seed)
    pts = []
    for k in range(n):
        z = 1 - 2 * (k + 0.5) / n
        a = k * 2.39996 + rr.uniform(-0.5, 0.5)
        q = math.sqrt(1 - z * z)
        v = Vector((q * math.cos(a), q * math.sin(a), z))
        if sq:
            v = v.lerp(v / max(abs(v.x), abs(v.y), abs(v.z)), sq)
        v *= rr.uniform(0.82, 1.06)
        pts.append((v.x * s[0], v.y * s[1], v.z * s[2]))
    hull(m, pts, mtx(c, rot or (0, 0, rr.uniform(0, 6.28))), paint)


def mound(m, rx, ry, h, seed, n=14, c=(0, 0, 0), paint=None, jit=0.13, deep=0.8):
    """A low heap of earth, snow, sand or ash, its skirt under the ground."""
    rr = random.Random(seed)
    j = [1 + rr.uniform(-jit, jit) for _ in range(n)]
    rings = []
    for f, z in ((1.0, -deep), (0.9, 0.06 * h), (0.62, 0.62 * h), (0.3, 0.93 * h)):
        rings.append([(c[0] + rx * f * j[i] * math.cos(TAU * i / n), c[1] + ry * f * j[i] * math.sin(TAU * i / n),
                       c[2] + z * (1 + (rr.uniform(-0.12, 0.12) if z > 0 else 0))) for i in range(n)])
    rings.append([(c[0], c[1], c[2] + h)])
    loft(m, rings, paint, cap=(False, False))


def prism(m, pts2, depth, M=None, paint=None):
    """A flat shape: outline in the local XZ plane, thick along Y (centred); outline may be concave."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    bmesh.ops.translate(b, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, depth, 0))
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    emit(b, m, paint, M)


def spike(m, a, b_, r, n=5, paint=None):
    cyl_tip(m, a, b_, r, n, paint)


def cyl_tip(m, a, b_, r, n=5, paint=None):
    L = (Vector(b_) - Vector(a)).length
    lathe(m, [(r, 0), (0, L)], n, along(a, b_), paint=paint)


def rope(m, a, b_, sag, r=0.07, k=5, n=4):
    a, b_ = Vector(a), Vector(b_)
    pts = [a.lerp(b_, i / k) - Vector((0, 0, sag * 4 * (i / k) * (1 - i / k))) for i in range(k + 1)]
    tube(m, pts, r, n)
    return pts


def chain(m, a, b_, link=0.32, w=0.16):
    a, b_ = Vector(a), Vector(b_)
    n = max(2, int((b_ - a).length / link))
    for i in range(n):
        p, q = a.lerp(b_, i / n), a.lerp(b_, (i + 1.12) / n)
        beam(m, p, q, w if i % 2 else 0.06, 0.06 if i % 2 else w)


def torus(m, R, r, M=None, n=14, k=5, sq=None, paint=None):
    """A ring in the local XY plane."""
    b = bmesh.new()
    vs = []
    for i in range(n):
        a = TAU * i / n
        row = []
        for j in range(k):
            t = TAU * (j + 0.5) / k
            rx, rz = (r, r) if sq is None else sq
            row.append(b.verts.new(((R + rx * math.cos(t)) * math.cos(a), (R + rx * math.cos(t)) * math.sin(a), rz * math.sin(t))))
        vs.append(row)
    for i in range(n):
        for j in range(k):
            b.faces.new([vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % k], vs[i][(j + 1) % k]])
    emit(b, m, paint, M)


def flames(c, r, h, seed, outer='plomien', core='ogien', count=6):
    """Separate twisted tongues: `outer` round a brighter core."""
    rr = random.Random(seed)
    for k in range(count + 2):
        inner = k >= count
        a = TAU * k / count + rr.uniform(-0.25, 0.25)
        d = r * (0.12 if inner else rr.uniform(0.5, 0.68))
        hh = h * (0.72 if inner else rr.uniform(0.5, 1.0) if k else 1.0)
        w = r * (0.36 if inner else rr.uniform(0.28, 0.36))
        x, y = d * math.cos(a), d * math.sin(a)
        s = rr.uniform(-1, 1)
        path = [(c[0] + x, c[1] + y, c[2]),
                (c[0] + x * 1.12 + 0.10 * hh * s, c[1] + y * 1.12, c[2] + hh * 0.28),
                (c[0] + x * 0.85 - 0.06 * hh * s, c[1] + y * 0.85 + 0.04 * hh * s, c[2] + hh * 0.62),
                (c[0] + x * 0.55 + 0.05 * hh * s, c[1] + y * 0.55, c[2] + hh)]
        tube(core if inner else outer, path, [w * 0.75, w, w * 0.55, 0], 5, seed=k)


def bone(m, a, b_, r, knob='same'):
    """A long bone with two-knuckled ends."""
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    side = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
    tube(m, [a, a.lerp(b_, 0.25), a.lerp(b_, 0.75), b_], [r * 1.25, r * 0.8, r * 0.8, r * 1.25], 5)
    k = m if knob == 'same' else knob
    for p in (a, b_):
        for s in (-1, 1):
            ell(k, p + side * (s * r * 0.75), (r * 1.2, r * 1.2, r * 1.2), 4, 3)


def egg(m, c, r, h, n=12, k=8, rot=(0, 0, 0), paint=None, cut=None, jag=0.0, seed=1, wall=None):
    """An egg standing on its blunt end; `cut` (0..1 of its height) leaves the shell under a jagged break."""
    rr = random.Random(seed)

    def rad_at(t):
        return r * math.sqrt(1 - (2 * t - 1) ** 2) * (1.07 - 0.22 * t) if 0 < t < 1 else 0
    if cut is None:
        rings = [[(0, 0, 0)]]
        for j in range(1, k):
            t = j / k
            rings.append(ring((0, 0), rad_at(t), rad_at(t), n, 0.5 * (j % 2), t * h))
        rings.append([(0, 0, h)])
        loft(m, rings, paint, mtx(c, rot))
        return
    rings = [[(0, 0, 0)]]
    kk = max(2, int(k * cut))
    for j in range(1, kk + 1):
        t = cut * j / kk
        rg = ring((0, 0), rad_at(t), rad_at(t), n, 0.5 * (j % 2), t * h)
        if j == kk:
            rg = [(x, y, z + (jag if i % 2 else -jag) * rr.uniform(0.4, 1)) for i, (x, y, z) in enumerate(rg)]
            top = rg
        rings.append(rg)
    rings.append([(x * 0.86, y * 0.86, z - 0.02) for x, y, z in top])
    rings.append([(x * 0.55, y * 0.55, 0.3 * h) for x, y, z in top])
    rings.append([(0, 0, 0.22 * h)])
    nside = 1 + kk

    def p(cc, nr, i):
        if wall and i >= n * kk:
            return wall
        return paint(cc, nr, i) if paint else None
    del nside
    loft(m, rings, p, mtx(c, rot))


# ---------------------------------------------------------------- invented runes: arcs, chevrons, dots, no crossing strokes
def arc(cx, cz, r, a0, a1, k=8):
    return [(cx + r * math.cos(rad(a0 + (a1 - a0) * i / k)), cz + r * math.sin(rad(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]


def spiral(cx, cz, r0, r1, turns, k=16, a0=0.0):
    return [(cx + (r0 + (r1 - r0) * i / k) * math.cos(rad(a0) + turns * TAU * i / k),
             cz + (r0 + (r1 - r0) * i / k) * math.sin(rad(a0) + turns * TAU * i / k)) for i in range(k + 1)]


# strokes in a 1 x 1 field (x -0.5..0.5, z -0.5..0.5); 'o' a dot
GLYPHS = {
    'oko': [arc(0, -0.28, 0.6, 40, 140, 6), arc(0, 0.28, 0.6, 220, 320, 6), 'o0,0'],
    'fala': [[(-0.45, 0.2), (-0.15, 0.42), (0.15, 0.2), (0.45, 0.42)], [(-0.45, -0.15), (-0.15, 0.07), (0.15, -0.15), (0.45, 0.07)],
             'o0,-0.4'],
    'slimak': [spiral(0, 0, 0.06, 0.46, 1.6, 14, 20)],
    'szczyt': [[(-0.45, -0.4), (0, 0.42), (0.45, -0.4)], [(-0.2, -0.42), (0, -0.05), (0.2, -0.42)]],
    'ksiezyc': [arc(0, 0, 0.46, 60, 300, 9), arc(0.24, 0, 0.4, 95, 265, 7)],
    'pazur': [[(-0.42, 0.42), (-0.3, 0.0), (-0.42, -0.42)], [(-0.04, 0.46), (0.08, 0.0), (-0.04, -0.46)], [(0.32, 0.42), (0.44, 0.0), (0.32, -0.42)]],
    'grot': [[(-0.4, 0.1), (0, 0.46), (0.4, 0.1)], [(-0.4, -0.25), (0, 0.11), (0.4, -0.25)], 'o0,-0.36'],
    'brama': [[(-0.4, -0.45), (-0.4, 0.15), (0, 0.45), (0.4, 0.15), (0.4, -0.45)], 'o0,-0.08'],
}


def glyph(name, M, size=1.0, m='runa', w=0.13, depth=0.12):
    """The rune in the local XZ plane of M, its face to -Y."""
    for st in GLYPHS[name]:
        if isinstance(st, str):
            x, z = (float(v) * size for v in st[1:].split(','))
            r = 0.11 * size
            prism(m, [(x + r * math.cos(TAU * i / 6), z + r * math.sin(TAU * i / 6)) for i in range(6)], depth, M)
            continue
        P = [Vector((x * size, z * size)) for x, z in st]
        hw = w * size / 2
        L, R = [], []
        for i, p in enumerate(P):
            d = ((P[i + 1] - p).normalized() if i == 0 else (p - P[i - 1]).normalized() if i == len(P) - 1
                 else ((P[i + 1] - p).normalized() + (p - P[i - 1]).normalized()).normalized())
            nn = Vector((-d.y, d.x))
            k = 1.0
            if 0 < i < len(P) - 1:
                k = 1 / max(0.45, nn.dot(Vector((-(P[i + 1] - p).normalized().y, (P[i + 1] - p).normalized().x))))
            L.append(p + nn * hw * k)
            R.append(p - nn * hw * k)
        b = bmesh.new()   # one strip a stroke, no back (it lies on the stone)
        y = depth / 2
        f = [(b.verts.new((p.x, -y, p.y)), b.verts.new((q.x, -y, q.y)), b.verts.new((q.x, y, q.y)), b.verts.new((p.x, y, p.y))) for p, q in zip(L, R)]
        for u, v in zip(f, f[1:]):
            for i, j in ((0, 1), (1, 2), (3, 0)):
                b.faces.new([u[i], u[j], v[j], v[i]])
        b.faces.new(f[0])
        b.faces.new(f[-1][::-1])
        b.normal_update()
        if sum(q.normal.y for q in b.faces if abs(q.normal.y) > 0.9) > 0:
            bmesh.ops.reverse_faces(b, faces=b.faces)
        emit(b, m, None, M, False)


# ---------------------------------------------------------------- shared props
def wheel(c, r, rot, wood='kolo', iron='metal', n=14, spokes=7, th=0.42, broken=0):
    """A cart wheel in the local XY plane of the frame."""
    with at(c, rot):
        if not broken:
            torus(wood, r - 0.2, 0.2, n=n, k=4, sq=(0.24, th * 0.7))
            band(iron, r + 0.07, -th * 0.42, th * 0.84, n)
        for i in range(spokes):
            a = TAU * i / spokes + 0.2
            beam(wood, (0.2 * math.cos(a), 0.2 * math.sin(a), 0), ((r - 0.25) * math.cos(a), (r - 0.25) * math.sin(a), 0), 0.17, 0.2)
        cyl(wood, (0, 0, -th * 0.95), (0, 0, th * 0.95), r * 0.17, 7)


def barrel(c, s=1.0, rot=(0, 0, 0), wood='deski', iron='metal', top='drewno'):
    with at(c, rot, s):
        lathe(wood, [(0.8, 0), (0.95, 0.55), (0.98, 1.05), (0.95, 1.55), (0.8, 2.1)], 10,
              paint=lambda cc, n, i: 'drewno' if i % 10 % 3 == 0 and i < 40 else None)
        for z, r in ((0.22, 0.91), (1.7, 0.94), (0.85, 1.01)):
            band(iron, r, z, 0.2 if r < 1 else 0.4, 10, 0.94 if z < 0.5 else 0.88 if z > 1.5 else None)
        lathe(top, [(0.68, 2.1), (0.68, 2.13)], 10, cap=(False, True), recalc=False)


def crate(c, s=(2, 2, 2), rz=0.0, rot=None, wood='deski', frame='drewno', lid=True):
    """A slatted crate (centre of its bottom)."""
    x, y, z = (v / 2 for v in s)
    t = 0.16
    with at(c, rot or (0, 0, rz)):
        boxr(wood, -x + t / 2, x - t / 2, -y + t / 2, y - t / 2, 0.05, 2 * z - (0.05 if lid else 0.5))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box(frame, (sx * (x - t), sy * (y - t), z), (2.3 * t, 2.3 * t, 2 * z))
        for zz in (t, 2 * z - t):
            for sy in (-1, 1):
                box(frame, (0, sy * (y - t / 2), zz), (2 * x - 2 * t, 1.2 * t, 2 * t))
            for sx in (-1, 1):
                box(frame, (sx * (x - t / 2), 0, zz), (1.2 * t, 2 * y - 2 * t, 2 * t))
        for sy in (-1,):
            beam(frame, (-x + 2 * t, sy * (y - 0.03), 2 * t), (x - 2 * t, sy * (y - 0.03), 2 * z - 2 * t), 0.24, 0.1, roll=math.pi / 2)


def sack(c, s=1.0, rz=0.0, m='worek', tie='lina', seed=1, open_=None):
    with at(c, (0, 0, rz), s):
        prof = [(0.75, 0), (0.95, 0.3), (0.92, 0.9), (0.6, 1.4), (0.24, 1.58), (0.42, 1.95)]
        if open_:
            prof = prof[:4]
            lathe(open_, [(0.62, 1.3), (0.35, 1.62), (0, 1.75)], 8)
            torus(m, 0.62, 0.12, mtx((0, 0, 1.42)), 8, 4)
        else:
            torus(tie, 0.24, 0.08, mtx((0, 0, 1.58)), 7, 4)
        lathe(m, prof, 9, jit=0.07, seed=seed)


def lantern(c, s=1.0, glow='ogien', iron='metal', ring_=True):
    """Hangs from c: c is its ring."""
    with at(c, s=s):
        if ring_:
            torus(iron, 0.17, 0.045, mtx((0, 0, -0.14), (math.pi / 2, 0, 0)), 6, 3)
        lathe(iron, [(0.72, -0.72), (0.18, -0.32), (0.1, -0.26)], 4)
        lathe(glow, [(0.5, -1.62), (0.5, -0.74)], 4)
        lathe(iron, [(0.66, -1.84), (0.72, -1.66), (0.6, -1.6)], 4)
        for i in range(4):
            a = TAU * (i + 0.5) / 4
            beam(iron, (0.56 * math.cos(a), 0.56 * math.sin(a), -1.7), (0.56 * math.cos(a), 0.56 * math.sin(a), -0.68), 0.12)


def shingles(m, x0, x1, ridge, eave, rows, cols, seed, m2=None, th=0.14, over=0.32, side=(1, -1)):
    """Two slopes of overlapping boards; ridge = (y, z), eave = (half depth, z)."""
    rr = random.Random(seed)
    for s in side:
        top, bot = Vector((0, ridge[0], ridge[1])), Vector((0, ridge[0] + s * eave[0], eave[1]))
        d = (bot - top)
        nrm = Vector((0, -d.z * s, d.y * s)).normalized()
        if nrm.z < 0:
            nrm = -nrm
        w = (x1 - x0) / cols
        for r in range(rows):
            a, b_ = top + d * (r / rows), top + d * ((r + 1) / rows + over / rows)
            for c in range(cols):
                x = x0 + w * (c + 0.5) + (w * 0.0)
                q = rr.uniform(-0.12, 0.1)
                lift = nrm * (0.05 + th * 0.4 * (c % 2) + rr.uniform(0, 0.05))
                pa, pb = a + lift, b_ + lift + nrm * (th * 0.9) + d.normalized() * q
                hw = w * rr.uniform(0.47, 0.52)
                hull((m2 if m2 and rr.random() < 0.35 else m),
                     [(x + sx * hw, *(p + nrm * k)[1:]) for sx in (-1, 1) for p in (pa, pb) for k in (0, th)])


# ---------------------------------------------------------------- objects, export
MATS = {}


def material(name, spec):
    """spec: colour or (colour, {'emit', 'alpha', 'rough', 'metal'})."""
    if name in MATS:
        return MATS[name]
    col, o = spec if isinstance(spec, tuple) else (spec, {})
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = lin(col)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = o.get('rough', 0.9)
    p.inputs['Metallic'].default_value = o.get('metal', 0.0)
    if 'emit' in o:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = o['emit']
    if 'alpha' in o:
        p.inputs['Alpha'].default_value = o['alpha']
    MATS[name] = m
    return m


def cull(see_through=()):
    """Drops the faces nobody can see (inside other solids, flat on the ground's underside): rays from each face to the
    open, first through the colours in `see_through`."""
    from mathutils.bvhtree import BVHTree
    dirs = []
    for k in range(90):
        z = 1 - 2 * (k + 0.5) / 90
        a = k * 2.39996
        dirs.append(Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)))
    gone = 0
    for mats in STORE.values():
        vs, fs = [], []
        for m, b in mats.items():
            bmesh.ops.triangulate(b, faces=b.faces)
            b.normal_update()
            if m in see_through:
                continue
            for f in b.faces:
                k = len(vs)
                vs += [v.co.copy() for v in f.verts]
                fs.append(list(range(k, len(vs))))
        tree = BVHTree.FromPolygons(vs, fs)
        for m, b in mats.items():
            dead = []
            for f in b.faces:
                n = f.normal
                c = f.calc_center_median()
                if n.z < -0.9 and max(v.co.z for v in f.verts) < -0.2:
                    dead.append(f)
                    continue
                pts = [c] + [c.lerp(v.co, t) for v in f.verts for t in (0.55, 0.93)]
                if not any(tree.ray_cast(p + n * 0.012, d)[0] is None for p in pts for d in dirs if d.dot(n) > 0.05 and d.z > -0.5):
                    dead.append(f)
            gone += sum(len(f.verts) - 2 for f in dead)
            bmesh.ops.delete(b, geom=dead, context='FACES')
    print('CULLED', gone)


def fold(table):
    """Fewer meshes a piece: {piece: {colour: the near colour it takes}} ('*': every piece)."""
    for name, mats in STORE.items():
        for a, to in {**table.get('*', {}), **table.get(name, {})}.items():
            if a not in mats:
                continue
            d, b = mats.setdefault(to, bmesh.new()), mats.pop(a)
            mp = {v: d.verts.new(v.co) for v in b.verts}
            for f in b.faces:
                d.faces.new([mp[v] for v in f.verts])
            b.free()


def objects(prefix, pal, layout):
    """One object a piece (a material slot per colour), its origin at the piece's foot, standing at layout[piece]."""
    objs = {}
    for name, mats in STORE.items():
        me = bpy.data.meshes.new('%s_%s' % (prefix, name))
        out = bmesh.new()
        for idx, m in enumerate(sorted(mats)):
            b = mats[m]
            mp = {v: out.verts.new(v.co) for v in b.verts}
            for f in b.faces:
                nf = out.faces.new([mp[v] for v in f.verts])
                nf.material_index = idx
                nf.smooth = False
            me.materials.append(material(m, pal[m]))
            b.free()
        bmesh.ops.triangulate(out, faces=[f for f in out.faces if len(f.verts) > 4])
        out.to_mesh(me)
        out.free()
        ob = bpy.data.objects.new('%s_%s' % (prefix, name), me)
        ob.location = (*layout[name], 0)
        bpy.context.scene.collection.objects.link(ob)
        objs[name] = ob
    return objs


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def report(objs):
    total = 0
    rows = []
    for name, ob in objs.items():
        vs = [v.co for v in ob.data.vertices]
        lo = [min(v[i] for v in vs) for i in range(3)]
        hi = [max(v[i] for v in vs) for i in range(3)]
        n = tris(ob)
        total += n
        rows.append((name, n, lo, hi, len(ob.data.materials)))
        if '--mats' in sys.argv:
            c = {}
            for q in ob.data.polygons:
                k = ob.data.materials[q.material_index].name
                c[k] = c.get(k, 0) + len(q.vertices) - 2
            print('   ', sorted(c.items(), key=lambda v: -v[1]))
        print('OBJ %-12s tris %5d mats %2d  x %6.1f..%-5.1f y %6.1f..%-5.1f z %5.1f..%-5.1f' % (
            name, n, len(ob.data.materials), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    print('TRIS', total, 'PIECES', len(objs))
    return rows


def export(objs, model, path):
    me = bpy.data.meshes.new(model + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    b.to_mesh(me)
    b.free()
    ref = bpy.data.objects.new(model + '__ref', me)
    ref.location = (0, 0, 0.5)
    bpy.context.scene.collection.objects.link(ref)
    bpy.ops.object.select_all(action='DESELECT')
    for o in list(objs.values()) + [ref]:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_materials='EXPORT')
    bpy.data.objects.remove(ref)
    print('GLB', path, os.path.getsize(path))


# ---------------------------------------------------------------- renders
def player():
    """The red 5-stud player (renders only)."""
    PIECE[0] = '_gracz'
    STORE['_gracz'] = {}
    for x in (-0.5, 0.5):
        box('gracz', (x, 0, 1.0), (0.94, 0.95, 2.0))
        box('gracz', (x * 3.0, 0, 3.0), (0.94, 0.95, 2.0))
    box('gracz2', (0, 0, 3.0), (2.0, 1.0, 2.0))
    box('gracz', (0, 0, 4.5), (1.1, 1.1, 1.0))
    mats = STORE.pop('_gracz')
    me = bpy.data.meshes.new('gracz')
    out = bmesh.new()
    for idx, m in enumerate(sorted(mats)):
        b = mats[m]
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            out.faces.new([mp[v] for v in f.verts]).material_index = idx
        me.materials.append(material(m, '#D8301F' if m == 'gracz' else '#A81F14'))
        b.free()
    out.to_mesh(me)
    out.free()
    ob = bpy.data.objects.new('gracz', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def look_at(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def studio(ground, samples, sky=('#A9B7C9', '#5F7396')):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.35
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc, sep, ramp = (nt.nodes.new(t) for t in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    ramp.color_ramp.elements[0].color = (*lin(sky[0]), 1)
    ramp.color_ramp.elements[1].color = (*lin(sky[1]), 1)
    ramp.color_ramp.elements[1].position = 0.6
    bg.inputs['Strength'].default_value = 0.75
    for nm, en, col, rot in (('sun', 3.2, (1.0, 0.88, 0.72), (50, 0, 38)), ('fill', 0.7, (0.6, 0.72, 1.0), (55, 0, -120))):
        s = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN'))
        s.data.energy, s.data.color, s.data.angle = en, col, 0.04
        s.rotation_euler = [rad(v) for v in rot]
        sc.collection.objects.link(s)
    me = bpy.data.meshes.new('ziemia')
    me.from_pydata([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(material('_grunt', ground))
    g = bpy.data.objects.new('ziemia', me)
    sc.collection.objects.link(g)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 5000
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def shoot(path, w, h):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def sheet(tiles, cols, cw, ch, path, title, size=None, wide=None):
    """Tiles [(image path, caption)] in a grid; `wide` = (image path, caption) fills the last row's rest."""
    from PIL import Image, ImageDraw, ImageFont
    rows = math.ceil((len(tiles) + (1 if wide else 0)) / cols)
    W, H = size or (cols * cw, rows * ch + 26)
    out = Image.new('RGB', (W, H), (14, 18, 32))
    d = ImageDraw.Draw(out)
    f, fs = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 11)
    d.text((8, 4), title, font=f, fill=(244, 220, 170))

    def put(im, x, y, w, h, cap):
        out.paste(Image.open(im).convert('RGB').resize((w - 2, h - 2), Image.LANCZOS), (x, y))
        d.text((x + 6, y + 5), cap, font=fs, fill=(0, 0, 0))
        d.text((x + 5, y + 4), cap, font=fs, fill=(255, 236, 196))
    for i, (im, cap) in enumerate(tiles):
        put(im, (i % cols) * cw, 26 + (i // cols) * ch, cw, ch, cap)
    if wide:
        i = len(tiles)
        put(wide[0], (i % cols) * cw, 26 + (i // cols) * ch, (cols - i % cols) * cw, ch, wide[1])
    out.save(path)


def run(model, prefix, pal, builders, ground, sky, title, cols, cell, captions, far_order, table=None, see_through=()):
    """--glb: writes <model>.glb. --work [a,b] <folder>: quick sheets (close, and from 30 studs). --final: the montage."""
    argv = sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    only = [a for a in argv if not a.startswith('-') and a in dict(builders)]
    names = [n for n, _ in builders]
    layout = {n: ((i % 6 - 2.5) * 26, (i // 6 - 1.5) * 26) for i, n in enumerate(names)}
    for n, f in builders:
        if only and n not in only:
            continue
        begin(n)
        f()
    cull(see_through)
    fold(table or {})
    objs = objects(prefix, pal, layout)
    rows = {r[0]: r for r in report(objs)}
    if '--glb' in argv:
        export(objs, model, os.path.join(HERE, model + '.glb'))
    if '--work' not in argv and '--final' not in argv:
        return
    from PIL import Image  # noqa: F401
    final = '--final' in argv
    tmp = argv[argv.index('--tmp') + 1] if '--tmp' in argv else '/tmp/ozd'
    os.makedirs(tmp, exist_ok=True)
    cam = studio(ground, 24 if final else 10, sky)
    man = player()
    sc = bpy.context.scene
    for nm, m in MATS.items():   # renders only: the neon colours keep their hue under AgX
        o = pal.get(nm)
        if isinstance(o, tuple) and 'emit' in o[1]:
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            c = [v ** 1.5 for v in lin(o[0])]
            b.inputs['Base Color'].default_value = (0, 0, 0, 1)
            b.inputs['Emission Color'].default_value = (*c, 1)
            b.inputs['Emission Strength'].default_value = 1.5
    for ob in objs.values():
        ob.hide_render = True
    tiles = []
    sizes = cell if final else (420, 330)
    for n, ob in objs.items():
        _, _, lo, hi, _ = rows[n]
        ob.hide_render = False
        o = ob.location
        w, d, h = hi[0] - lo[0], hi[1] - lo[1], max(hi[2], 5)
        man.location = (o.x + hi[0] + 1.6, o.y + min(lo[1] * 0.6, -0.5), 0)
        man.rotation_euler = (0, 0, rad(-25))
        cx = o.x + (lo[0] + hi[0] + 3.4) / 2
        half_w = (w + 3.6) / 2 + d * 0.2
        asp = sizes[0] / sizes[1]
        cam.data.angle = rad(34) if asp >= 1 else 2 * math.atan(math.tan(rad(17)) / 1)
        tan_h = math.tan(cam.data.angle / 2) * (1 if asp >= 1 else asp)
        tan_v = tan_h / asp
        dist = max(half_w / tan_h, (h / 2 + 0.7) / tan_v) * 1.06 + d * 0.45
        shots = [('a', -24, 13)] if final else [('a', -24, 13), ('b', 152 if '--tyl' in argv else 28, 24)]
        for tag, az, el in shots:
            v = Vector((math.sin(rad(az)) * math.cos(rad(el)), -math.cos(rad(az)) * math.cos(rad(el)), math.sin(rad(el))))
            t = Vector((cx, o.y + (lo[1] + hi[1]) / 2, h * 0.47))
            look_at(cam, t + v * dist, t)
            p = os.path.join(tmp, '%s_%s_%s.png' % (model, n, tag))
            if not (final and '--rzad' in argv and os.path.exists(p)):   # --rzad: only the last row's view again
                shoot(p, *((sizes[0] * 2, sizes[1] * 2) if final else sizes))
            if final or tag == 'a':
                tiles.append((p, captions.get(n, n) if final else '%s %d tris' % (n, rows[n][1])))
            else:
                tiles.append((p, n + ' z gory'))
        if not final:
            man.location = (o.x + hi[0] + 1.6, o.y, 0)
            cam.data.angle = rad(40)
            look_at(cam, (o.x - 6, o.y - 30 + lo[1], 6.5), (o.x + 1, o.y, 3.5))
            p = os.path.join(tmp, '%s_%s_c.png' % (model, n))
            shoot(p, *sizes)
            tiles.append((p, n + ' z 30 st.'))
        ob.hide_render = True
    if final:
        # the pieces side by side as the player sees them from about 30 studs
        x = 0
        for n in far_order:
            ob = objs[n]
            _, _, lo, hi, _ = rows[n]
            ob.hide_render = False
            ob.location = (x - lo[0], 0, 0)
            x += hi[0] - lo[0] + 1.6
        man.location = (x / 2, -11, 0)
        man.rotation_euler = (0, 0, 0)
        i = len(objs)
        rest = (cols - i % cols) * cell[0]
        cam.data.angle = 2 * math.atan((x / 2 + 1) / 40)
        look_at(cam, (x / 2, -40, 7.5), (x / 2, 0, 3.4))
        p = os.path.join(tmp, model + '_rzad.png')
        shoot(p, rest * 2, cell[1] * 2)
        sheet(tiles, cols, cell[0], cell[1], os.path.join(HERE, model + '_montaz.png'), title, (1280, 1080),
              (p, 'z 40 studów, okiem gracza'))
    else:
        sheet(tiles, 3, sizes[0], sizes[1], os.path.join(tmp, model + '_work.png'), model)
