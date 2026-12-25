"""Wieza strazy Wilczego Wawozu v04 (swiat.wieza-wawozu): the city guard's watchtower and gate in the Wolf Gorge.

v04 (after a critic's 85): the bastion's banner hangs clear of the cliff, turf lies on the rock's own ledges (v03: slabs
of it stood out in the air), two unlike shields on the timber stair instead of five of a kind, and the road's bandits are
felt: arrows in the wall, the doors and the awning's post, a board of wanted men, slanted stakes by the road, a heap of
what the guard took from them.

v03 (after the critics' 76 on v02, whose tower stood on the left inside the cliff, with its face to a rock): the tower
stands free on the gorge's wide right side and is seen whole from the road; the gate closes the narrow left side with
a bastion let into the cliff. Everything is walked: a stone stair along the right cliff (z 0 -> 21) to a landing cut
into the rock, from it a door into the guards' room and through it out on the gate's wall walk and the roofed lookout on
the bastion, and a timber stair across the tower's face up to the crown (z 34) with the signal fire on its drum.
At the foot a guard post under a navy awning, two arched bays under the stair (a stall with a saddled horse, the
stores), a rail, spears and shields. Coursed masonry of chamfered blocks. No bars, slits or timbers that cross, no lamp
on an arm.

Units: 1 Blender unit = 1 stud. Origin = the road's middle under the gate, road level. Road along Y; players come from
the city at -Y (front faces -Y) and go on to the Dark Forest at +Y. Blender Z up, GLB Y up. One mesh per material (stone
split in parts under 5000 triangles), named wieza_<material>. Passage 17.6 wide, 14 clear at x +-8, 17.4 in the middle.

    /tmp/bpyenv/bin/python build.py [--no-render] [--samples 24] [--shots 1234] [--size 1.0]

Writes v04.glb and v04_1..4.png. The ground (teren.json, the game's own relief round the place), the road and the red
figures are render-only.
"""
import json
import math
import os
import random
import sys
from contextlib import contextmanager

import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
VER = 'v04'
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    'k_mid': '#8E8C88', 'k_light': '#A7A49D', 'k_dark': '#5E5C59', 'k_v': '#9A968E', 'fuga': '#55524E',
    'mech': '#3F6136', 'mech2': '#4F6E3C', 'skala': '#77736B', 'skala2': '#66625B',
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'tynk': '#CFC5AE',
    'dach': '#7A3F2E', 'dach2': '#8A4A35', 'listwy': '#552C21', 'kora': '#5A4130', 'sloj': '#C9A574',
    'metal': '#3A3A40', 'zloto': '#C9A050', 'sztandar': '#1E2A44', 'sztandar2': '#2B3B5E',
    'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'zar': '#FFC766', 'okno': '#F4B862', 'szczelina': '#14161E',
    'worek': '#B49B6E', 'siano': '#C2A24E', 'kon1': '#5B3A26', 'kon1g': '#1F1815', 'skora': '#4A2C1B',
    'rzezba': '#B3AEA4', 'woda': '#3F6F86', 'papier': '#D9CBA3',
}
EMIT = {'ogien': 1.6, 'plomien': 1.3, 'zar': 2.0, 'okno': 1.3}
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'sztandar': 0.9}
STONE = ('k_mid', 'k_light', 'k_v', 'k_dark')
R = random.Random(20261225)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per (material, part)
BM = {}
PART = ['']
XF = [Matrix.Identity(4)]


def bm(m):
    key = m + (PART[0] if m in STONE or m == 'fuga' else '')
    if key not in BM:
        BM[key] = bmesh.new()
    return BM[key]


@contextmanager
def local(c, rz=0.0):
    XF.append(XF[-1] @ Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z'))
    try:
        yield
    finally:
        XF.pop()


def merge(src, m):
    b = bm(m)
    X = XF[-1]
    mp = {v: b.verts.new(X @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def raw(m, verts, faces, M=None):
    b = bm(m)
    X = XF[-1] if M is None else XF[-1] @ M
    vs = [b.verts.new(X @ Vector(p)) for p in verts]
    for f in faces:
        try:
            b.faces.new([vs[i] for i in f])
        except ValueError:
            pass


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    raw(m, [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)], CUBE_F, mtx(c, rot))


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


def beam(m, a, b_, t, w=None):
    """A square timber from a to b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    w = w or t
    M = Matrix.Translation((a + b_) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    h = d.length / 2
    raw(m, [(-w / 2, -t / 2, -h), (w / 2, -t / 2, -h), (w / 2, t / 2, -h), (-w / 2, t / 2, -h),
            (-w / 2, -t / 2, h), (w / 2, -t / 2, h), (w / 2, t / 2, h), (-w / 2, t / 2, h)], CUBE_F, M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    lo = [(r * math.cos(2 * math.pi * (i + 0.5) / n), r * math.sin(2 * math.pi * (i + 0.5) / n), 0) for i in range(n)]
    M = mtx(c, rot)
    if r2 <= 0:
        raw(m, lo + [(0, 0, h)], [tuple(reversed(range(n)))] + [(i, (i + 1) % n, n) for i in range(n)], M)
        return
    hi = [(x * r2 / r, y * r2 / r, h) for x, y, _ in lo]
    raw(m, lo + hi, [tuple(reversed(range(n))), tuple(range(n, 2 * n))] +
        [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M)


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    r = bmesh.ops.extrude_face_region(b, geom=[b.faces.new(vs)])
    bmesh.ops.translate(b, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, depth, 0))
    b.normal_update()
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=14, rz=None):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z, a = rr.uniform(-1, 1), rr.uniform(0, 2 * math.pi)
        rad, k = math.sqrt(1 - z * z), rr.uniform(0.75, 1.0)
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], z * k * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28) if rz is None else rz)))


def crag(pts, z0, z1, seed, top=0.72, m='skala'):
    """The gorge's rock broken into leaning pillars over the plan outline `pts`, from z0 up to about z1: a tall one in
    the middle, lower ones round it, moss on the ledges."""
    rr = random.Random(seed)
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

    def pillar(mat, c, k, h, turn):
        out = []
        lean = (rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5))
        for x, y in pts:
            dx, dy = (x - cx) * k, (y - cy) * k
            x, y = c[0] + dx * math.cos(turn) - dy * math.sin(turn), c[1] + dx * math.sin(turn) + dy * math.cos(turn)
            for t, e in ((0.0, 1.0), (rr.uniform(0.5, 0.75), 0.97), (1.0 - rr.uniform(0, 0.16), top)):
                out.append((c[0] + (x - c[0]) * e + lean[0] * t, c[1] + (y - c[1]) * e + lean[1] * t, z0 + (h - z0) * t))
        hull(mat, out)
        return out[2::3]
    other = 'skala2' if m == 'skala' else 'skala'
    pillar(m, (cx, cy), 0.8, z1, rr.uniform(-0.15, 0.15))
    for i, (x, y) in enumerate(pts):
        h = z0 + (z1 - z0) * rr.uniform(0.55, 0.93)
        c = (cx + (x - cx) * 0.52, cy + (y - cy) * 0.52)
        ledge = pillar(other if i % 2 else m, c, 0.46, h, rr.uniform(-0.6, 0.6))
        if i % 2 == 0:
            # turf on the ledge itself: its own corners drawn in a little, a skin over the stone
            mx, my = sum(q[0] for q in ledge) / len(ledge), sum(q[1] for q in ledge) / len(ledge)
            hull('mech' if i else 'mech2', [(mx + (x - mx) * 0.94, my + (y - my) * 0.94, z + dz) for x, y, z in ledge for dz in (-0.35, 0.16)])


# ---------------------------------------------------------------- masonry
class Face:
    """A wall's face: the point o, u along it, n outwards."""

    def __init__(self, o, u, n):
        self.o, self.u, self.n = Vector(o), Vector(u), Vector(n)

    def at(self, u, z, d=0.0):
        return self.o + self.u * u + Vector((0, 0, z)) + self.n * d


def block(m, F, u0, u1, z0, z1, d, bev=0.13, z2=None):
    """One chamfered stone, d proud of the face (five sides); z2: its top at u1, where it is cut to a slope."""
    z2 = z1 if z2 is None else z2
    b = min(bev, (u1 - u0) * 0.3, (min(z1, z2) - z0) * 0.3)
    v = [F.at(u0, z0, -0.15), F.at(u1, z0, -0.15), F.at(u1, z2, -0.15), F.at(u0, z1, -0.15),
         F.at(u0 + b, z0 + b, d), F.at(u1 - b, z0 + b, d), F.at(u1 - b, z2 - b, d), F.at(u0 + b, z1 - b, d)]
    f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if F.u.cross(Vector((0, 0, 1))).dot(F.n) < 0:
        f = [tuple(reversed(q)) for q in f]
    raw(m, v, f)


def masonry(F, U, z0, z1, seed, skip=(), course=1.75, mean=3.1, limit=None):
    """Coursed blocks over U = (u0, u1) from z0 to z1; `skip`: (u0, u1, z0, z1) left bare; `limit(u) -> top` cuts a
    sloping top."""
    rr = random.Random(seed)
    n = max(1, round((z1 - z0) / course))
    h = (z1 - z0) / n
    for k in range(n):
        za, zb = z0 + k * h, z0 + (k + 1) * h
        u = U[0]
        first = True
        while u < U[1] - 0.05:
            w = rr.uniform(0.7, 1.35) * mean * (0.6 if first and k % 2 else 1.0)
            first = False
            v = U[1] if U[1] - u - w < 1.1 else u + w
            spans = [(u, v)]
            for a0, a1, b0, b1 in skip:
                if zb > b0 + 0.05 and za < b1 - 0.05:
                    nxt = []
                    for p, q in spans:
                        if q <= a0 or p >= a1:
                            nxt.append((p, q))
                        else:
                            nxt += [(p, a0)] if a0 - p > 0.4 else []
                            nxt += [(a1, q)] if q - a1 > 0.4 else []
                    spans = nxt
            for p, q in spans:
                top, end = zb, zb
                if limit:
                    top, end = min(zb, limit(p)), min(zb, limit(q))
                    if end - za < 0.45:
                        continue
                    while top - za < 0.15:  # (the slope climbs with u: the stone starts where there is room under it)
                        p += 0.1
                        top = min(zb, limit(p))
                    if q - p < 0.35:
                        continue
                x = rr.random()
                m = 'k_mid' if x < 0.5 else 'k_v' if x < 0.74 else 'k_light' if x < 0.93 else 'k_dark'
                block(m, F, p + 0.05, q - 0.05, za + 0.05, top - 0.05, rr.choice((0.2, 0.26, 0.32, 0.42)), z2=end - 0.05)
            u = v


def quoins(cx, cy, sx, sy, z0, z1, seed, step=1.75):
    """Big corner stones, long and short in turn, proud of both faces."""
    rr = random.Random(seed)
    n = max(1, round((z1 - z0) / step))
    h = (z1 - z0) / n
    for i in range(n):
        lx, ly = (2.7, 1.6) if i % 2 else (1.6, 2.7)
        e = 0.42
        x0, x1 = sorted((cx + sx * e, cx - sx * lx))
        y0, y1 = sorted((cy + sy * e, cy - sy * ly))
        a, b = z0 + i * h + 0.05, z0 + (i + 1) * h - 0.05
        k = 0.13
        raw(rr.choice(('k_light', 'k_light', 'k_v')),
            [(x0, y0, a), (x1, y0, a), (x1, y1, a), (x0, y1, a), (x0 + k, y0 + k, b), (x1 - k, y0 + k, b),
             (x1 - k, y1 - k, b), (x0 + k, y1 - k, b)], CUBE_F)


def arch_stones(F, uc, zs, half, rise, wide, n, d, m='k_light', key=True):
    """Voussoirs round a segmental arch: springing at zs, `half` wide either side, `rise` high; a larger key."""
    r = (half * half + rise * rise) / (2 * rise)
    zc = zs + rise - r
    a0 = math.atan2(zs - zc, half)
    for i in range(n):
        a, b = [math.pi - a0 - (math.pi - 2 * a0) * (i + t) / n for t in (0.02, 0.98)]
        k = key and i == n // 2
        w, dd = wide * (1.3 if k else 1.0), d + (0.18 if k else 0.07 * (i % 2))
        p = [F.at(uc + rr_ * math.cos(t), zc + rr_ * math.sin(t), e) for e in (-0.2, dd)
             for t, rr_ in ((a, r), (b, r), (b, r + w), (a, r + w))]
        hull(m if not k else 'k_v', p)


# ---------------------------------------------------------------- heraldry: the wolf's head, gold on navy
WOLF_R = [(0.0, 0.42), (0.16, 0.56), (0.40, 1.22), (0.58, 0.56), (0.86, 0.30), (0.70, 0.14), (0.80, -0.10), (0.56, -0.16),
          (0.56, -0.40), (0.33, -0.38), (0.20, -0.86), (0.0, -1.02)]
WOLF = WOLF_R + [(-x, z) for x, z in reversed(WOLF_R[1:-1])]
EYE = [(0.10, 0.06), (0.44, 0.24), (0.36, 0.02)]
CHEEK = [(0.16, -0.12), (0.46, -0.14), (0.20, -0.44)]
NOSE = [(-0.13, -0.72), (0.13, -0.72), (0.0, -0.94)]


def wolf_emblem(c, size, face_rot, d=0.06):
    """Flat gold wolf's head (one side), facing the local -Y of face_rot."""
    M = mtx(c, face_rot) @ Matrix.Scale(size, 4)
    prism('zloto', WOLF, 2 * d / size, M)
    for shape in (EYE, CHEEK):
        for sx in (1, -1):
            pts = [(sx * x, z) for x, z in shape]
            prism('sztandar', pts if sx > 0 else pts[::-1], 2 * (d + 0.03) / size, M)
    prism('sztandar', NOSE, 2 * (d + 0.03) / size, M)


def banner(c, w, h, rz):
    """A long hanging banner facing the local -Y of rz: navy cloth in slack folds, swallowtail, gold hem, the wolf."""
    with local(c, rz):
        n = 6
        dy = [0.0, -0.22, 0.05, -0.16, 0.05, -0.22, 0.0]
        xs = [-w / 2 + w * i / n for i in range(n + 1)]
        foot = [-h - 0.0 + 1.5 * (1 - abs(x) / (w / 2)) for x in xs]
        rows = [(0.0, 0.2), (0.45, 0.8), (1.0, 1.0)]
        for i in range(n):
            pts = []
            for t, k in rows:
                pts.append([(xs[j], dy[j] * k - (0.28 * t), foot[j] * t if t < 1 else foot[j]) for j in (i, i + 1)])
            v = [p for r in pts for p in r] + [(p[0], p[1] + 0.14, p[2]) for r in pts for p in r]
            raw('sztandar' if i % 2 else 'sztandar2', v,
                [(1, 0, 2, 3), (3, 2, 4, 5), (6, 7, 9, 8), (8, 9, 11, 10), (4, 10, 11, 5)] +
                ([(0, 6, 8, 2), (2, 8, 10, 4)] if i == 0 else []) + ([(7, 1, 3, 9), (9, 3, 5, 11)] if i == n - 1 else []))
        for i in range(n):
            a, b = (xs[i], dy[i] - 0.28, foot[i]), (xs[i + 1], dy[i + 1] - 0.28, foot[i + 1])
            hull('zloto', [(p[0], p[1] + e, p[2] + z) for p in (a, b) for e in (-0.07, 0.2) for z in (-0.12, 0.3)])
        boxr('belki', -w / 2 - 0.35, w / 2 + 0.35, -0.16, 0.3, -0.12, 0.3)
        for sx in (-1, 1):
            boxr('metal', sx * w * 0.3 - 0.12, sx * w * 0.3 + 0.12, 0.2, 0.9, -0.05, 0.2)
        wolf_emblem((0, -0.44, -h * 0.4), w * 0.40, (math.radians(-1.5), 0, 0), 0.1)


HEATER = [(-0.86, 0.95), (0.86, 0.95), (0.86, 0.1), (0.55, -0.62), (0.0, -1.15), (-0.55, -0.62), (-0.86, 0.1)]


def shield(c, r, rz, tilt=0.0, emblem=False):
    """A guard's shield facing the local -Y: gold rim, the field navy with the wolf, or parted navy and cream."""
    with local(c, rz):
        T = Matrix.Rotation(-tilt, 4, 'X')
        out = [(x * r, z * r) for x, z in HEATER][::-1]
        prism('zloto', out, 0.2, T)
        inner = [(x * 0.86, z * 0.86 + 0.01) for x, z in out]
        if emblem:
            prism('sztandar', inner, 0.34, T)
            wolf_emblem(T @ Vector((0, -0.14, 0.06 * r)), r * 0.62, (-tilt, 0, 0), 0.09)
        else:
            k = 0.86 * r
            half = [(0, 0.95 * k), (0, -1.15 * k), (0.55 * k, -0.62 * k), (0.86 * k, 0.1 * k), (0.86 * k, 0.95 * k)]
            prism('papier', half, 0.32, T)
            prism('sztandar', [(-x, z) for x, z in half][::-1], 0.32, T)
            hull('metal', [T @ Vector((0.3 * r * math.cos(a), -0.15, 0.3 * r * math.sin(a))) for a in [k * 1.047 for k in range(6)]] + [T @ Vector((0, -0.45, 0))])


def buckler(c, r, rz, tilt=0.0, marks=0):
    """A bandit's round shield of boards, facing the local -Y: an iron boss, hewn across by `marks` blows."""
    with local(c, rz):
        M = Matrix.Rotation(-tilt, 4, 'X')
        ring = lambda q, y: [M @ Vector((q * math.cos(math.tau * i / 10), y, q * math.sin(math.tau * i / 10))) for i in range(10)]
        hull('belki', ring(r, -0.08) + ring(r, 0.1))
        for i in range(4):
            x0, x1 = r * (-0.92 + 0.46 * i), r * (-0.92 + 0.46 * (i + 1)) - 0.05
            zs = [math.sqrt(max(0.05, (0.92 * r) ** 2 - x * x)) for x in (x0, x1)]
            hull('drewno' if i % 2 else 'deski', [M @ Vector((x, y, sz * z)) for x, z in zip((x0, x1), zs) for sz in (-1, 1) for y in (-0.05, -0.17)])
        hull('metal', [M @ Vector((0.3 * r * math.cos(k * 1.047), -0.15, 0.3 * r * math.sin(k * 1.047))) for k in range(6)] + [M @ Vector((0, -0.42, 0))])
        for k in range(marks):
            box('szczelina', tuple(M @ Vector((0.45 * r * (1 - 2 * k), -0.17, 0.3 * r * (k - 0.4)))), (0.1, 0.05, 0.8 * r), (-tilt, 0.7 - 0.5 * k, 0))


def arrow(tip, way, L=2.6):
    """A bandit's arrow stuck at `tip`, its shaft going back along `way`; a pale vane."""
    tip, w = Vector(tip), Vector(way).normalized()
    beam('sloj', tip - w * 0.25, tip + w * L, 0.15)
    a = w.cross(Vector((0, 0, 1))).normalized()
    b = a.cross(w)
    v, n = (a + b * 0.5).normalized(), (b - a * 0.5).normalized()      # (one vane: two made a small cross seen from behind)
    q = tip + w * (L - 0.8)
    hull('papier', [q + v * e + n * t for e in (-0.2, 0.2) for t in (-0.04, 0.04)] + [q + w * 0.75 + v * e + n * t for e in (-0.3, 0.3) for t in (-0.04, 0.04)])


# ---------------------------------------------------------------- small things
LIGHTS = []


def lantern(c, s=1.0):
    """An iron lantern standing on its base at c (its foot)."""
    x, y, z = c
    box('metal', (x, y, z + 0.1 * s), (1.0 * s, 1.0 * s, 0.2 * s))
    box('ogien', (x, y, z + 0.72 * s), (0.6 * s, 0.6 * s, 1.05 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z + 0.72 * s), (0.13 * s, 0.13 * s, 1.1 * s))
    cyl('metal', (x, y, z + 1.24 * s), 0.8 * s, 0.6 * s, 4, 0.12 * s, (0, 0, 0))
    LIGHTS.append(((x, y, z + 0.8 * s), 260, 16))


def wall_lantern(F, u, z, s=1.0):
    """A lantern on a stone bracket let into the wall."""
    a = F.at(u, z, 0.62)
    hull('k_light', [F.at(u + du, z + dz, d) for du in (-0.55, 0.55) for dz, d in ((0, -0.1), (0, 1.15), (-1.0, -0.1), (-0.35, 1.0))])
    lantern((a.x, a.y, a.z), s)


def lantern_pillar(x, y, h, z0=-1.0, s=1.1):
    """A squat stone pillar with a lantern standing on its cap."""
    b = 0.95
    raw('k_mid', [(x + sx * b, y + sy * b, z0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] +
        [(x + sx * b * 0.86, y + sy * b * 0.86, h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], CUBE_F)
    for k, z in enumerate((0.9, 2.5)):
        box('k_light' if k else 'k_v', (x, y, z), (2.1, 2.1, 1.1), (0, 0, 0.03))
    box('k_light', (x, y, h + 0.22), (2.2, 2.2, 0.45))
    lantern((x, y, h + 0.44), s)


def barrel(c, r=1.0, h=2.5):
    x, y, z = c
    cyl('deski', (x, y, z), r * 0.86, h / 2, 9, r)
    cyl('deski', (x, y, z + h / 2), r, h / 2, 9, r * 0.86)
    for k in (0.2, 0.75):
        cyl('metal', (x, y, z + h * k), r * 1.01, 0.2, 9)
    cyl('drewno', (x, y, z + h - 0.02), r * 0.74, 0.06, 9)


def crate(c, s, rz=0.0):
    with local(c, rz):
        w, d, h = s
        boxr('deski', -w / 2 + 0.08, w / 2 - 0.08, -d / 2 + 0.08, d / 2 - 0.08, 0.05, h - 0.05)
        for z in (0.16, h - 0.16):
            for sy in (-1, 1):
                boxr('drewno', -w / 2, w / 2, sy * d / 2 - 0.12, sy * d / 2 + 0.12, z - 0.16, z + 0.16)
            for sx in (-1, 1):
                boxr('drewno', sx * w / 2 - 0.12, sx * w / 2 + 0.12, -d / 2 + 0.12, d / 2 - 0.12, z - 0.16, z + 0.16)


def sack(c, s, seed):
    rr = random.Random(seed)
    pts = []
    for z, k in ((0, 0.86), (0.35, 1.0), (0.8, 0.9), (1.25, 0.5), (1.45, 0.2)):
        for i in range(7):
            a = 2 * math.pi * (i + 0.5 * (z > 0.5)) / 7
            pts.append((k * s * math.cos(a) * rr.uniform(0.92, 1.08), k * s * 0.8 * math.sin(a), z * s))
    hull('worek', pts, mtx(c, (0, 0, rr.uniform(0, 3))))
    cyl('worek', (c[0], c[1], c[2] + 1.36 * s), 0.16 * s, 0.4 * s, 5, 0.36 * s)


def spear(a, b):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    beam('drewno', a, b, 0.17)
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    hull('metal', [(0, 0, 1.3), (0.24, 0, 0.35), (-0.24, 0, 0.35), (0, 0.09, 0.35), (0, -0.09, 0.35), (0, 0, -0.1)],
         Matrix.Translation(b) @ q)


def spear_rack(c, rz, n=5, w=4.4):
    """Spears leaning side by side against a low two-rail stand at a wall behind (+Y)."""
    with local(c, rz):
        for sx in (-1, 1):
            boxr('belki', sx * w / 2 - 0.2, sx * w / 2 + 0.2, 0.2, 0.6, -0.8, 3.4)
        boxr('drewno', -w / 2 - 0.3, w / 2 + 0.3, 0.05, 0.35, 2.7, 3.05)
        boxr('drewno', -w / 2, w / 2, -0.75, -0.45, -0.5, 0.35)
        boxr('drewno', -w / 2 - 0.1, w / 2 + 0.1, -0.75, 0.4, 0.05, 0.3)
        for i in range(n):
            x = -w / 2 + 0.45 + (w - 0.9) * i / (n - 1)
            spear((x, -0.35, 0.3), (x + 0.05 * (i % 2), 0.16, 6.2 + 0.35 * (i % 3)))


def flame(c, h, r, m, lean, seed, n=6):
    """A tongue of fire: rings drawn in and bent towards the tip."""
    rr = random.Random(seed)
    b = []
    prof = ((0.0, 0.55), (0.18, 1.0), (0.42, 0.72), (0.68, 0.34), (1.0, 0.0))
    a0 = rr.uniform(0, 6)
    for t, k in prof[:-1]:
        s = math.sin(t * 5 + a0) * 0.16 * r
        b += [(lean[0] * t * t + s + k * r * math.cos(a0 + t * 1.3 + 6.283 * i / n),
               lean[1] * t * t + k * r * math.sin(a0 + t * 1.3 + 6.283 * i / n), h * t) for i in range(n)]
    b.append((lean[0], lean[1], h))
    f = [tuple(reversed(range(n)))]
    for j in range(3):
        f += [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for i in range(n)]
    f += [(3 * n + i, 3 * n + (i + 1) % n, 4 * n) for i in range(n)]
    raw(m, b, f, mtx(c))


def fire_basket(c, r, h, tall, seed):
    """An iron basket: a foot ring, upright staves flaring out, two hoops, glowing logs and flames."""
    x, y, z = c
    n = 10 if r > 1.5 else 7
    cyl('metal', (x, y, z), r * 0.62, 0.25, n)
    for i in range(n):
        a = 6.283 * i / n
        beam('metal', (x + r * 0.6 * math.cos(a), y + r * 0.6 * math.sin(a), z + 0.1),
             (x + r * math.cos(a), y + r * math.sin(a), z + h + (0.35 if i % 2 else 0.0)), 0.16 * max(1, r / 1.6))
    for zz, k in ((h * 0.45, 0.8), (h * 0.9, 0.97)):
        for i in range(n):
            a, b = 6.283 * i / n, 6.283 * (i + 1) / n
            beam('metal', (x + r * k * math.cos(a), y + r * k * math.sin(a), z + zz),
                 (x + r * k * math.cos(b), y + r * k * math.sin(b), z + zz), 0.12 * max(1, r / 1.6), 0.24 * max(1, r / 1.6))
    cyl('kora', (x, y, z + 0.2), r * 0.6, h * 0.42, 8, r * 0.76)
    for i in range(5):
        a = 1.257 * i + 0.4
        beam('kora', (x + r * 0.2 * math.cos(a), y + r * 0.2 * math.sin(a), z + h * 0.85),
             (x + r * 0.78 * math.cos(a), y + r * 0.78 * math.sin(a), z + h * 0.5), 0.3 * r / 1.6)
    flame((x, y, z + h * 0.55), tall, r * 0.62, 'plomien', (0.12 * tall, 0.05 * tall), seed, 7)
    flame((x, y, z + h * 0.56), tall * 0.62, r * 0.40, 'zar', (0.05 * tall, -0.05 * tall), seed + 1)
    for i in range(4):
        a = 1.571 * i + 0.7
        flame((x + r * 0.42 * math.cos(a), y + r * 0.42 * math.sin(a), z + h * 0.55), tall * (0.5 + 0.09 * (i % 3)), r * 0.34,
              'plomien', (r * 0.3 * math.cos(a) + 0.06 * tall, r * 0.3 * math.sin(a)), seed + 5 + i, 5)


def log_stack(c, rz, rows, length=3.2, r=0.45):
    with local(c, rz):
        for row, n in enumerate(rows):
            for k in range(n):
                x = (k - (n - 1) / 2) * 2 * r
                z = r * 0.95 + row * r * 1.72
                cyl('kora', (x, length / 2, z), r, length, 7, rot=(math.pi / 2, 0, 0))
                for sy in (-1, 1):
                    cyl('sloj', (x, sy * (length / 2 + 0.03), z), r * 0.8, 0.06, 7, rot=(sy * -math.pi / 2, 0, 0))


def window(F, u, z, w=1.5, h=3.2):
    """A tall lit window: a pane parted by one upright, light jambs, a wedge-stone head, a sill."""
    raw('okno', [F.at(u + a, zz, 0.12) for a, zz in ((-w / 2, z), (w / 2, z), (w / 2, z + h), (0, z + h + 0.5), (-w / 2, z + h))],
        [(0, 1, 2, 3, 4) if F.u.cross(Vector((0, 0, 1))).dot(F.n) > 0 else (4, 3, 2, 1, 0)])
    hull('belki', [F.at(u + a, zz, d) for a in (-0.1, 0.1) for zz in (z, z + h + 0.4) for d in (0.0, 0.3)])
    for sx in (-1, 1):
        hull('k_light', [F.at(u + sx * a, zz, d) for a in (w / 2 - 0.04, w / 2 + 0.7) for zz in (z - 0.1, z + h + 0.1) for d in (-0.1, 0.5)])
        hull('k_light', [F.at(u + sx * a, zz, d) for a, zz in ((0.02, z + h + 0.45), (w / 2 + 0.7, z + h + 0.1), (w / 2 + 0.7, z + h + 1.1),
                                                              (0.02, z + h + 1.5)) for d in (-0.1, 0.62)])
    hull('k_dark', [F.at(u + a, zz, d) for a in (-w / 2 - 0.95, w / 2 + 0.95) for zz in (z - 0.65, z - 0.08) for d in (-0.1, 0.85)])


def slit(F, u, z, h=2.8):
    """A plain upright arrow slit between two long stones."""
    raw('szczelina', [F.at(u + a, zz, 0.1) for a, zz in ((-0.24, z), (0.24, z), (0.24, z + h), (-0.24, z + h))],
        [(0, 1, 2, 3) if F.u.cross(Vector((0, 0, 1))).dot(F.n) > 0 else (3, 2, 1, 0)])
    for sx in (-1, 1):
        hull('k_light', [F.at(u + sx * a, zz, d) for (a, d) in ((0.22, -0.1), (0.95, -0.1), (0.34, 0.5), (0.95, 0.5)) for zz in (z - 0.15, z + h + 0.15)])


# ---------------------------------------------------------------- layout
TX0, TX1, TY0, TY1 = 11.0, 26.0, -13.5, 1.5     # the tower's shaft
WALL = 1.5                                      # its walls' thickness (the guards' room)
WALK = 21.0                                     # the gate's walk, the landing, the guards' room
TOP = 34.0                                      # the crown's floor
OVER = 1.4                                      # the crown stands out so far
GY = 4.5                                        # the gate's half depth
HALF = 8.8                                      # half the passage
SPRING, RISE = 13.2, 4.2                        # the arch
BX0 = -17.4                                     # the bastion's outer side (in the cliff)
SX0, SX1 = 25.6, 31.2                           # the stone stair's mass
SY0, SY1, STEPS = -43.0, -20.0, 20              # its foot and head
LY1 = -7.6                                      # the landing's strip along the tower's side ends here
FX0, FX1, FY0, FY1 = 12.9, 25.7, -18.5, -15.2   # the timber stair across the face: its top's x, its foot's x
DRUM = (22.9, -1.7, 3.0, 41.0)                  # the signal drum: x, y, r, top
DOOR_E = (-12.0, -8.3)                          # the room's door on the landing (y)
DOOR_W = (-4.2, 0.0)                            # and on the gate's walk
DOOR_H = 7.0

FS = Face((0, TY0, 0), (1, 0, 0), (0, -1, 0))   # the tower's front: u = x
FN = Face((0, TY1, 0), (1, 0, 0), (0, 1, 0))
FW = Face((TX0, 0, 0), (0, 1, 0), (-1, 0, 0))   # u = y
FE = Face((TX1, 0, 0), (0, 1, 0), (1, 0, 0))


def stair_z(y):
    return max(0.0, min(WALK, WALK * (y - SY0) / (SY1 - SY0)))


def tower():
    PART[0] = ''
    # the battered foot
    hull('k_dark', [(TX0 - 0.2, TY0 - 1.5, -2.5), (TX1 + 0.6, TY0 - 1.5, -2.5), (TX1 + 0.6, TY1 + 1.4, -2.5), (TX0 - 0.2, TY1 + 1.4, -2.5),
                    (TX0, TY0 - 0.5, 3.0), (TX1, TY0 - 0.5, 3.0), (TX1, TY1 + 0.5, 3.0), (TX0, TY1 + 0.5, 3.0)])
    for F, U, s in ((Face((0, TY0 - 0.95, 0), (1, 0, 0), (0, -1, 0)), (TX0 + 0.1, TX1), 1), (Face((0, TY1 + 0.9, 0), (1, 0, 0), (0, 1, 0)), (14.2, TX1 - 2.0), 2)):
        rr = random.Random(s)
        u = U[0]
        while u < U[1] - 0.4:
            w = min(rr.uniform(2.2, 3.6), U[1] - u)
            if not (F.n.y < 0 and u + w > 16.6 and u < 21.4):
                block(rr.choice(('k_dark', 'k_v', 'k_mid')), F, u + 0.06, u + w - 0.06, -0.8, 1.9 + rr.uniform(-0.1, 0.2), 0.3, 0.2)
            u += w
    # solid below the room, four walls round it
    boxr('fuga', TX0, TX1, TY0, TY1, 0, WALK - 0.5)
    z0, z1 = WALK - 0.5, TOP - 0.6
    boxr('fuga', TX0, TX1, TY0, TY0 + WALL, z0, z1)
    boxr('fuga', TX0, TX1, TY1 - WALL, TY1, z0, z1)
    for x0, x1, (a, b) in ((TX0, TX0 + WALL, DOOR_W), (TX1 - WALL, TX1, DOOR_E)):
        ya, yb = TY0 + WALL, TY1 - WALL
        if a > ya:
            boxr('fuga', x0, x1, ya, a, z0, z1)
        if b < yb:
            boxr('fuga', x0, x1, b, yb, z0, z1)
        boxr('fuga', x0, x1, a, b, WALK + DOOR_H, z1)
        boxr('k_dark', x0 - 0.05, x1 + 0.05, a, b, z0, WALK + 0.06)
    # the masonry; what stands before it left bare
    door = ((16.6, 21.4, 0, 8.3), (17.3, 20.7, 8.3, 9.9))
    masonry(FS, (TX0 + 1.0, TX1 - 0.3), 2.4, WALK - 1.7, 1, skip=door + ((22.2, 24.6, 13.2, 18.2),))
    masonry(FS, (TX0 + 1.0, TX1 - 1.0), WALK - 1.7, 31.4, 6, skip=((22.2, 24.6, 24.8, 29.4),))
    masonry(FN, (TX0 + 1.0, TX1 - 1.0), 2.4, 31.4, 2, skip=((TX0, 14.2, 0, 21), (18.2, 20.8, 9.8, 15.0), (18.0, 21.0, 23.2, 28.2)))
    masonry(FW, (TY0 + 1.0, -GY), 2.4, WALK, 3, skip=((-9.7, -8.3, 9.9, 12.4),))
    PART[0] = '2'
    masonry(FW, (TY0 + 1.0, TY1 - 1.0), WALK, 31.4, 4, skip=((DOOR_W[0] - 0.9, DOOR_W[1] + 0.9, WALK, WALK + DOOR_H + 1.4), (-9.9, -7.1, 23.6, 28.4)))
    masonry(FE, (TY0 + 1.0, TY1 - 1.0), WALK, 31.4, 5, skip=((DOOR_E[0] - 0.9, DOOR_E[1] + 0.9, WALK, WALK + DOOR_H + 1.4), (-4.9, -2.5, 24.0, 28.6)))
    quoins(TX0, TY0, -1, -1, 2.4, 31.4, 11)
    quoins(TX1, TY0, 1, -1, WALK, 31.4, 12)
    quoins(TX0, TY1, -1, 1, WALK, 31.4, 13)
    quoins(TX1, TY1, 1, 1, 2.4, 31.4, 14)
    # a string course under the room, off the corners
    for F, U in ((FS, (TX0 - 0.1, TX1)), (FN, (14.0, TX1 + 0.1)), (FW, (TY0 - 0.1, -GY))):
        hull('k_light', [F.at(u, z, d) for u in U for z, d in ((WALK - 1.9, -0.1), (WALK - 1.1, -0.1), (WALK - 1.75, 0.72), (WALK - 1.3, 0.72))])
    # doors' frames on the landing and on the walk
    for F, (a, b) in ((FE, DOOR_E), (FW, DOOR_W)):
        for u, s in ((a, -1), (b, 1)):
            for k in range(4):
                w = 0.95 if k % 2 else 0.7
                hull('k_light', [F.at(u + s * e, WALK + 0.05 + k * 1.75 + dz, d) for e in (0.0, w) for dz in (0, 1.65) for d in (-0.5, 0.55)])
        hull('k_v', [F.at(u, z, d) for u, z in ((a - 0.95, WALK + DOOR_H), (b + 0.95, WALK + DOOR_H), (b + 0.6, WALK + DOOR_H + 1.35), (a - 0.6, WALK + DOOR_H + 1.35)) for d in (-0.5, 0.7)])
    # the gate-side ground door on the front: arched stones, planks, iron, steps
    dx = 19.0
    raw('szczelina', [FS.at(u, z, 0.05) for u, z in ((dx - 1.9, 1.0), (dx + 1.9, 1.0), (dx + 1.9, 8.0), (dx - 1.9, 8.0))], [(0, 1, 2, 3)])
    for i in range(5):
        u = dx - 1.52 + i * 0.76
        hull('deski' if i % 2 else 'drewno', [FS.at(u + e, z, d) for e in (-0.35, 0.35) for z in (1.6, 8.0 + (0.9 - 0.22 * abs(i - 2) ** 2)) for d in (0.0, 0.3 + 0.05 * (i % 2))])
    for z in (3.2, 6.6):
        hull('metal', [FS.at(dx + e, z + dz, d) for e in (-1.75, 1.6) for dz in (0, 0.4) for d in (0.1, 0.46)])
    hull('metal', [FS.at(dx + e, 4.9 + dz, d) for e in (0.95, 1.25) for dz in (0, 0.7) for d in (0.1, 0.62)])
    arch_stones(FS, dx, 8.0, 1.95, 1.0, 1.15, 7, 0.75)
    for sx in (-1, 1):
        for k in range(4):
            w = 1.15 if k % 2 else 0.85
            hull('k_light' if k % 3 else 'k_v', [FS.at(dx + sx * (1.92 + e), 1.2 + k * 1.72 + dz, d) for e in (0, w) for dz in (0, 1.62) for d in (-0.1, 0.72)])
    for k in range(3):
        boxr('k_light' if k == 1 else 'k_v', dx - 2.3 - 0.35 * k, dx + 2.3 + 0.35 * k, TY0 - 1.7 - 0.9 * k, TY0 + 0.2, -0.8, 1.55 - 0.5 * k)
    wall_lantern(FS, dx - 4.4, 7.2)
    # windows of the store and the guards' room (seen from outside, lit)
    window(FS, 23.4, 13.6)
    window(FS, 23.4, 25.2)
    window(FN, 19.5, 10.2, 1.6, 3.8)
    window(FN, 19.5, 23.6, 2.0, 3.6)
    window(FW, -8.5, 24.0, 2.0, 3.4)
    window(FE, -3.7, 24.4, 1.5, 3.2)
    slit(FW, -9.0, 9.8)
    banner((14.1, TY0 - 0.95, 19.2), 4.0, 13.2, 0.0)
    banner((22.6 + 0.4, TY1 + 0.95, 19.0), 3.4, 10.0, math.pi)


def room():
    """The guards' room at the walk's level: planks, plastered walls, the hearth, a table, bunks, a rack."""
    x0, x1, y0, y1 = TX0 + WALL, TX1 - WALL, TY0 + WALL, TY1 - WALL
    n = 8
    for i in range(n):
        a = x0 + (x1 - x0) * i / n
        boxr('deski' if i % 3 else 'drewno', a + 0.03, a + (x1 - x0) / n - 0.03, y0, y1, WALK - 0.4, WALK + 0.1)
    h = TOP - 1.0
    boxr('tynk', x0 - 0.05, x1 + 0.05, y0 - 0.1, y0 + 0.12, WALK, h)
    boxr('tynk', x0 - 0.05, x1 + 0.05, y1 - 0.12, y1 + 0.1, WALK, h)
    for xa, (a, b) in ((x0, DOOR_W), (x1, DOOR_E)):
        if a - y0 > 0.3:
            boxr('tynk', xa - 0.1, xa + 0.1, y0 + 0.12, a - 0.1, WALK, h)
        if y1 - b > 0.3:
            boxr('tynk', xa - 0.1, xa + 0.1, b + 0.1, y1 - 0.12, WALK, h)
        boxr('tynk', xa - 0.1, xa + 0.1, max(a - 0.1, y0 + 0.12), min(b + 0.1, y1 - 0.12), WALK + DOOR_H, h)
    boxr('deski', x0, x1, y0, y1, h - 0.3, h)
    for x in (x0 + 2, x0 + 6, x0 + 10):
        boxr('belki', x - 0.35, x + 0.35, y0, y1, h - 1.1, h - 0.3)
    # the hearth on the north wall
    hx = 18.3
    for sx in (-1, 1):
        boxr('k_light', hx + sx * 1.7 - 0.45, hx + sx * 1.7 + 0.45, y1 - 1.7, y1, WALK + 0.1, WALK + 3.6)
    boxr('k_dark', hx - 1.3, hx + 1.3, y1 - 0.4, y1 - 0.1, WALK + 0.1, WALK + 3.6)
    boxr('k_v', hx - 2.5, hx + 2.5, y1 - 2.0, y1, WALK + 3.6, WALK + 4.3)
    hull('k_mid', [(hx + sx * 1.9, y1 - d, WALK + 4.3) for sx in (-1, 1) for d in (0, 1.7)] + [(hx + sx * 1.0, y1 - d, h - 0.3) for sx in (-1, 1) for d in (0, 1.0)])
    for k in range(3):
        beam('kora', (hx - 0.9, y1 - 0.6 - 0.35 * k, WALK + 0.35), (hx + 0.9, y1 - 0.7 - 0.3 * k, WALK + 0.35 + 0.1 * k), 0.4)
    for k in range(3):
        flame((hx - 0.6 + 0.6 * k, y1 - 0.95, WALK + 0.4), 1.5 + 0.5 * (k == 1), 0.42, 'plomien' if k != 1 else 'zar', (0.1, 0), 70 + k, 5)
    LIGHTS.append(((hx, y1 - 2.4, WALK + 3.0), 260, 18))
    # a table with a map, a jug and a lantern; two stools
    boxr('deski', 16.2, 20.4, -8.6, -6.4, WALK + 2.5, WALK + 2.8)
    for x in (16.7, 19.9):
        boxr('drewno', x - 0.22, x + 0.22, -8.3, -6.7, WALK + 0.1, WALK + 2.5)
    box('papier', (17.9, -7.5, WALK + 2.84), (1.8, 1.3, 0.08), (0, 0, 0.2))
    lantern((19.6, -7.4, WALK + 2.8), 0.8)
    for x, y in ((17.4, -9.9), (19.3, -5.2)):
        cyl('drewno', (x, y, WALK + 0.1), 0.6, 1.5, 7, 0.7)
    # a bunk in the front corner by the west wall
    for z in (WALK + 1.3,):
        boxr('drewno', 12.7, 15.5, y0 + 0.2, y0 + 6.0, z, z + 0.35)
        boxr('worek', 12.85, 15.3, y0 + 0.35, y0 + 5.8, z + 0.35, z + 0.75)
        boxr('sztandar2', 12.75, 15.45, y0 + 0.6, y0 + 4.2, z + 0.5, z + 0.92)
    for x in (12.9, 15.3):
        for y in (y0 + 0.4, y0 + 5.8):
            boxr('belki', x - 0.2, x + 0.2, y - 0.2, y + 0.2, WALK + 0.1, WALK + 2.4)
    shield((23.1, y1 - 0.3, WALK + 6.0), 1.4, 0.0, emblem=True)
    spear_rack((22.8, y1 - 1.0, WALK + 0.6), 0.0, 4, 2.4)


def crown():
    """Stepped corbels, the walked floor, the parapet of merlons, the drum with the signal fire."""
    PART[0] = '3'
    x0, x1, y0, y1 = TX0 - OVER, TX1 + OVER, TY0 - OVER, TY1 + OVER
    boxr('k_dark', TX0 - 0.1, TX1 + 0.1, TY0 - 0.1, TY1 + 0.1, 31.0, TOP - 0.8)
    for F, U in ((FS, (TX0, TX1)), (FN, (TX0, TX1)), (FW, (TY0, TY1)), (FE, (TY0, TY1))):
        n = 6
        for i in range(n + 1):
            u = U[0] + 0.45 + (U[1] - U[0] - 0.9) * i / n
            hull('k_light' if i % 2 else 'k_v', [F.at(u + e, z, d) for e in (-0.45, 0.45) for z, d in
                                                 ((30.4, 0.0), (31.2, 0.75), (32.0, 1.15), (TOP - 0.75, OVER - 0.05), (TOP - 0.75, 0.0))])
    boxr('k_mid', x0, x1, y0, y1, TOP - 0.8, TOP)
    boxr('k_light', x0 - 0.22, x1 + 0.22, y0 - 0.22, y0 + 0.4, TOP - 0.62, TOP - 0.2)
    boxr('k_light', x0 - 0.22, x1 + 0.22, y1 - 0.4, y1 + 0.22, TOP - 0.62, TOP - 0.2)
    boxr('k_light', x0 - 0.22, x0 + 0.4, y0 + 0.4, y1 - 0.4, TOP - 0.62, TOP - 0.2)
    boxr('k_light', x1 - 0.4, x1 + 0.22, y0 + 0.4, y1 - 0.4, TOP - 0.62, TOP - 0.2)
    # flags on the floor
    for i in range(6):
        for j in range(6):
            a, b = x0 + 1.3 + (x1 - x0 - 2.6) * i / 6, y0 + 1.3 + (y1 - y0 - 2.6) * j / 6
            w, d = (x1 - x0 - 2.6) / 6, (y1 - y0 - 2.6) / 6
            if math.hypot(a + w / 2 - DRUM[0], b + d / 2 - DRUM[1]) > 2.6:
                boxr('k_v' if (i * 7 + j * 3) % 5 else 'k_dark', a + 0.05, a + w - 0.05, b + 0.05, b + d - 0.05, TOP - 0.1, TOP + 0.1)
    T = 1.1

    def parapet(axis, at, a, b, sign, seed, first=True):
        rr = random.Random(seed)
        lo, hi = (at, at + T) if sign < 0 else (at - T, at)

        def bx(m, p, q, za, zb, e=0.0):
            if axis == 'x':
                boxr(m, p, q, lo - e, hi + e, za, zb)
            else:
                boxr(m, lo - e, hi + e, p, q, za, zb)
        bx('fuga', a, b, TOP - 0.05, TOP + 2.0)
        F = Face((0, at, 0), (1, 0, 0), (0, sign, 0)) if axis == 'x' else Face((at, 0, 0), (0, 1, 0), (sign, 0, 0))
        G = Face((0, at - sign * T, 0), (1, 0, 0), (0, -sign, 0)) if axis == 'x' else Face((at - sign * T, 0, 0), (0, 1, 0), (-sign, 0, 0))
        n = max(1, round((b - a) / 2.6))
        for k in range(n):
            for Q in (F, G):
                block(rr.choice(('k_mid', 'k_v', 'k_mid')), Q, a + (b - a) * k / n + 0.04, a + (b - a) * (k + 1) / n - 0.04, TOP + 0.12, TOP + 1.95, 0.16)
        m = max(1, round((b - a + 1.5) / 3.9))
        g = 1.5 if m > 1 else 0.0
        w = (b - a - g * (m - 1)) / m
        for k in range(m):
            p = a + k * (w + g)
            bx(rr.choice(('k_mid', 'k_v')), p, p + w, TOP + 1.9, TOP + 4.0)
            hull('k_light', [((u, v, z) if axis == 'x' else (v, u, z)) for u, v, z in
                             [(u, v, TOP + 4.0) for u in (p - 0.18, p + w + 0.18) for v in (lo - 0.2, hi + 0.2)] +
                             [(u, v, TOP + 4.35) for u in (p - 0.18, p + w + 0.18) for v in (lo - 0.2, hi + 0.2)] +
                             [(u, (lo + hi) / 2, TOP + 4.95) for u in (p + 0.3, p + w - 0.3)]])
        for k in range(m - 1):
            p = a + k * (w + g) + w
            bx('k_light', p + 0.02, p + g - 0.02, TOP + 1.95, TOP + 2.2, 0.12)
    parapet('x', y0, FX0 + 1.7, x1, -1, 21)
    parapet('x', y1, x0, x1, 1, 22)
    parapet('y', x0, y0 + 0.0, y1 - T, -1, 23)
    parapet('y', x1, y0 + T, y1 - T, 1, 24)
    # the signal drum
    cx, cy, r, top = DRUM
    n = 12
    cyl('fuga', (cx, cy, TOP - 0.1), r - 0.1, top - TOP - 0.6, n)
    for k in range(4):
        za = TOP + 0.1 + k * 1.5
        for i in range(n // 2):
            a0 = 6.283 * (i + 0.5 * (k % 2)) / (n // 2) + 0.26
            pts = []
            for e, rr_ in ((0.03, r - 0.3), (0.5, r - 0.3), (0.97, r - 0.3), (0.05, r + 0.16), (0.5, r + 0.3), (0.95, r + 0.16)):
                a = a0 + 6.283 / (n // 2) * e
                rad = rr_ if e == 0.5 or True else rr_
                for z in (za + 0.05, za + 1.45):
                    pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a), z))
            hull(('k_mid', 'k_v', 'k_light', 'k_mid')[(i + 2 * k) % 4], pts)
    cyl('k_light', (cx, cy, top - 0.8), r + 0.1, 0.5, n, r + 0.65)
    cyl('k_v', (cx, cy, top - 0.3), r + 0.65, 0.35, n)
    fire_basket((cx, cy, top), 2.3, 2.6, 8.6, 5)
    LIGHTS.append(((cx, cy, top + 5), 3600, 60))
    # its fuel, a tub, the watch's bench and spears, the standard at the corner over the road
    log_stack((17.6, 0.2, TOP + 0.08), math.pi / 2, (4, 3, 2), 3.2, 0.42)
    barrel((25.2, -6.6, TOP + 0.08), 0.95, 2.3)
    boxr('deski', 19.6, 24.2, -13.2, -12.2, TOP + 1.4, TOP + 1.7)
    for x in (20.1, 23.7):
        boxr('belki', x - 0.2, x + 0.2, -13.1, -12.3, TOP, TOP + 1.4)
    crate((24.8, -9.6, TOP + 0.08), (2.0, 2.0, 1.7), 0.15)
    px, py = 11.9, 0.6
    boxr('k_light', px - 0.8, px + 0.8, py - 0.8, py + 0.8, TOP - 0.05, TOP + 1.3)
    cyl('belki', (px, py, TOP + 1.0), 0.34, 18.5, 7, 0.22)
    hull('zloto', [(px, py, TOP + 21.3)] + [(px + a, py + b, TOP + 19.8) for a, b in ((0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4))] + [(px, py, TOP + 19.2)])
    # the standard: a long tapering pennon laced along the pole itself, streaming over the road
    L = 9.0
    n = 7
    pts = []
    for i in range(n + 1):
        t = i / n
        y = py + math.sin(t * 6.0) * 0.55 * t
        up, dn = TOP + 19.0 - 1.4 * t, TOP + 12.6 + 4.1 * t
        pts.append(((px - 0.2 - L * t, y, up), (px - 0.2 - L * t, y, dn)))
    for i in range(n):
        (a, b), (c, d) = pts[i], pts[i + 1]
        v = [(p[0], p[1] + e, p[2]) for e in (-0.09, 0.09) for p in (a, b, d, c)]
        raw('sztandar' if i % 2 else 'sztandar2', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2)] + ([(3, 2, 6, 7)] if i == n - 1 else []))
        hull('zloto', [(p[0], p[1] + e, p[2] + z) for p in (b, d) for e in (-0.14, 0.14) for z in (-0.12, 0.22)])
    for sgn in (-1, 1):
        wolf_emblem((px - 2.6, py + math.sin(2.4 / L * 6) * 0.15 + sgn * 0.16, TOP + 16.0), 1.55, (0, 0, 0 if sgn < 0 else math.pi), 0.14)


def gate():
    """The gate: a stone arch between the tower and the bastion in the left cliff, a walk with merlons on both sides."""
    PART[0] = '4'
    r = (HALF * HALF + RISE * RISE) / (2 * RISE)
    zc = SPRING + RISE - r

    def under(x):
        return zc + math.sqrt(max(0.0, r * r - x * x))
    # the spandrel over the passage, the right pier, the bastion
    n = 14
    for i in range(n):
        a, b = -HALF + 2 * HALF * i / n, -HALF + 2 * HALF * (i + 1) / n
        hull('fuga', [(x, y, z) for y in (-GY, GY) for x, z in ((a, under(a)), (b, under(b)), (a, WALK - 0.4), (b, WALK - 0.4))])
    boxr('fuga', HALF, 14.0, -GY, GY, -2.0, WALK - 0.4)
    boxr('fuga', BX0, -HALF, -GY - 0.6, GY + 0.6, -2.5, WALK - 0.4)
    boxr('k_dark', BX0 - 0.3, TX0, -GY - 0.05, GY + 0.05, WALK - 0.45, WALK - 0.02)
    for i in range(12):
        for j in range(3):
            a = BX0 + 0.2 + (TX0 - BX0 - 0.3) * i / 12
            b = -GY + 1.2 + (2 * GY - 2.4) * j / 3
            boxr('k_v' if (i * 5 + j * 2) % 4 else 'k_mid', a + 0.05, a + 2.25, b + 0.05, b + 2.15, WALK - 0.1, WALK + 0.1)
    # masonry of both fronts: the spandrel, the bastion, the pier's reveal
    for F, s, right in ((Face((0, -GY, 0), (1, 0, 0), (0, -1, 0)), 31, TX0), (Face((0, GY, 0), (1, 0, 0), (0, 1, 0)), 32, 14.0)):
        rr = random.Random(s)
        nz = 5
        for k in range(nz):
            za, zb = 12.6 + k * 1.54, 12.6 + (k + 1) * 1.54
            u = -HALF
            while u < right - 0.1:
                w = min(rr.uniform(2.0, 3.6), right - u)
                p, q = u, u + w
                zl = max(under(max(-HALF, min(HALF, t))) + 1.55 if abs(t) < HALF else 0 for t in (p, q, (p + q) / 2))
                if zb - max(za, zl) > 0.55:
                    block(rr.choice(('k_mid', 'k_mid', 'k_v', 'k_light')), F, p + 0.05, q - 0.05, max(za, zl) + 0.05, zb - 0.05, rr.choice((0.2, 0.28, 0.36)))
                u += w
        arch_stones(F, 0.0, SPRING, HALF, RISE, 1.45, 15, 0.62, key=False)
        if right > TX0:
            masonry(F, (HALF + 0.9, right), 0.0, 12.6, s + 5)
            quoins(14.0, GY, 1, 1, 0.0, WALK - 0.6, 36)
    for F, s in ((Face((0, -GY - 0.6, 0), (1, 0, 0), (0, -1, 0)), 41), (Face((0, GY + 0.6, 0), (1, 0, 0), (0, 1, 0)), 42)):
        masonry(F, (BX0, -HALF - 1.0), -0.6, WALK - 0.6, s)
    # the jambs in the passage, both sides, with a plinth
    for x, sx in ((-HALF, 1), (HALF, -1)):
        F = Face((x, 0, 0), (0, 1, 0), (sx, 0, 0))
        for k in range(7):
            for a, b in ((-GY, -1.6), (-1.6, 1.4), (1.4, GY)) if k % 2 else ((-GY, -0.2), (-0.2, GY)):
                hull('k_light' if (k + int(a)) % 3 else 'k_v', [F.at(u, z, d) for u in (a + 0.04, b - 0.04) for z in (-0.6 + k * 1.97, 1.3 + k * 1.97) for d in (-0.5, 0.03)])
    quoins(-HALF, -GY - 0.6, 1, -1, -0.6, SPRING, 37)
    quoins(-HALF, GY + 0.6, 1, 1, -0.6, SPRING, 38)
    # the raised grate's iron-shod stakes over the passage's middle
    for i in range(13):
        x = -7.8 + 1.3 * i
        z = max(14.4, under(x) - 1.5)
        boxr('belki', x - 0.24, x + 0.24, -0.24, 0.24, z + 0.8, under(x) + 0.4)
        hull('metal', [(x + a, b, z + 0.95) for a in (-0.3, 0.3) for b in (-0.3, 0.3)] + [(x, 0, z)])
    # corbels and the walk's parapets
    PART[0] = '5'
    for sy, y in ((-1, -GY), (1, GY)):
        F = Face((0, y, 0), (1, 0, 0), (0, sy, 0))
        a, b = BX0, (TX0 if sy < 0 else TX0)
        k = 0
        x = a + 0.8
        while x < b - 0.4:
            hull('k_light' if k % 2 else 'k_v', [F.at(x + e, z, d) for e in (-0.42, 0.42) for z, d in ((WALK - 2.4, 0.0), (WALK - 1.6, 0.62), (WALK - 0.6, 0.95), (WALK - 0.6, 0.0))])
            x += 2.02
            k += 1
        hull('k_light', [F.at(u, z, d) for u in (a - 0.2, b) for z in (WALK - 0.62, WALK - 0.02) for d in (-0.4, 1.15)])
        lo, hi = sorted((y + sy * 0.95, y - sy * 0.1))
        boxr('fuga', a, b, lo, hi, WALK - 0.05, WALK + 1.9)
        rr = random.Random(50 + sy)
        G = Face((0, lo if sy < 0 else hi, 0), (1, 0, 0), (0, sy, 0))
        H = Face((0, hi if sy < 0 else lo, 0), (1, 0, 0), (0, -sy, 0))
        n = 10
        for i in range(n):
            for Q in (G, H):
                block(rr.choice(('k_mid', 'k_v', 'k_mid', 'k_light')), Q, a + (b - a) * i / n + 0.04, a + (b - a) * (i + 1) / n - 0.04, WALK + 0.1, WALK + 1.85, 0.15)
        for i in range(5):
            p = -8.2 + i * 4.0
            if sy > 0 and p > 9:
                continue
            w = 2.5
            boxr(rr.choice(('k_mid', 'k_v')), p, p + w, lo, hi, WALK + 1.85, WALK + 3.7)
            hull('k_light', [(u, v, WALK + z) for u in (p - 0.15, p + w + 0.15) for v in (lo - 0.18, hi + 0.18) for z in (3.7, 4.0)] +
                 [(u, (lo + hi) / 2, WALK + 4.5) for u in (p + 0.3, p + w - 0.3)])
    # the leaves of the gate, open against the passage's sides behind it: planks, two ledges, one slanting brace
    for sx in (-1, 1):
        x = sx * 8.55
        for k in range(8):
            y = GY + 0.6 + k * 1.04
            boxr('deski' if k % 2 else 'drewno', x - 0.25, x + 0.25, y, y + 1.0, 1.1, 12.2 + (k % 3) * 0.2)
        for z in (2.6, 10.2):
            boxr('belki', x - sx * 0.42 - 0.2, x - sx * 0.42 + 0.2, GY + 0.5, GY + 8.9, z, z + 0.8)
            for k in range(4):
                box('metal', (x - sx * 0.62, GY + 1.6 + k * 2.1, z + 0.4), (0.16, 0.36, 0.36))
        for z in (3.4, 10.6):
            boxr('metal', x - 0.5 if sx < 0 else x + 0.2, x - 0.2 if sx < 0 else x + 0.5, GY - 0.3, GY + 2.2, z, z + 0.45)
    # the wolf's head in stone over the arch
    wolf_head((0.0, -GY - 1.0, 21.0))
    for sx in (-1, 1):
        shield((sx * 5.4, -GY - 1.2, WALK + 0.75), 1.55, 0.0, emblem=True)
    banner((-10.95, -GY - 1.5, 18.2), 2.7, 7.6, 0.0)
    banner((-12.4, GY + 1.5, 18.2), 3.4, 10.4, math.pi)
    wall_lantern(Face((0, TY1, 0), (1, 0, 0), (0, 1, 0)), 16.2, 8.4)
    wall_lantern(Face((0, GY + 0.6, 0), (1, 0, 0), (0, 1, 0)), -16.0, 9.4)


def wolf_head(c):
    """The city's wolf in stone, a high relief on a shield-shaped slab."""
    import numpy as np
    from rzezba import Shape, ball, chain, cone, cut, smin, smax, slab, rot

    turn = 0.42                                                                 # he looks down on the road

    def fn(P):
        flat = P[..., 1] - 0.95
        P = rot(P, (0, 0, 0), turn)
        Q = P.copy()
        Q[..., 0] = np.abs(Q[..., 0])
        d = ball(Q, (0, 0.1, 0.5), (1.22, 1.3, 1.1))                          # the skull
        d = smin(d, ball(Q, (0.85, 0.15, -0.15), (0.62, 0.7, 0.72)), 0.35)           # the cheeks
        d = smin(d, chain(Q, [(0, -0.8, 0.25), (0, -2.0, -0.12), (0, -3.1, -0.32)], [0.66, 0.5, 0.4], 0.15), 0.3)  # the muzzle
        d = smin(d, chain(Q, [(0, -0.6, -0.75), (0, -1.7, -1.05), (0, -2.65, -1.1)], [0.55, 0.36, 0.24], 0.1), 0.12)  # the lower jaw
        d = cut(d, slab(rot(P, (0, -2.3, -0.78), 0.12), (0.95, 1.25, 0.1)), 0.05)   # the mouth's line
        d = smin(d, chain(Q, [(0.16, -1.35, 0.72), (0.75, -1.0, 1.05), (1.3, -0.45, 1.25)], [0.2, 0.32, 0.22], 0.1), 0.1)  # the brow
        d = cut(d, ball(Q, (0.62, -1.28, 0.5), (0.36, 0.4, 0.2)), 0.06)          # the eye's hollow
        ear = cone(Q, (0.78, 0.3, 1.2), (1.08, 0.35, 3.0), 0.6, 0.06)
        d = smin(d, ear, 0.12)
        d = cut(d, cone(Q, (0.8, -0.32, 1.4), (1.05, 0.0, 2.6), 0.36, 0.05), 0.05)
        for a, b, r0 in (((1.2, 0.3, 0.7), (2.5, 0.5, 0.75), 0.5), ((1.2, 0.3, 0.1), (2.65, 0.5, -0.45), 0.55),
                         ((1.0, 0.3, -0.5), (2.1, 0.5, -1.7), 0.6), ((0.5, 0.2, -0.9), (1.15, 0.4, -2.6), 0.55), ((0.0, 0.2, -0.9), (0.0, 0.3, -2.9), 0.5)):
            d = np.minimum(d, cone(Q, a, b, r0, 0.04))                          # the ruff's locks
        return smax(d, flat, 0.05)
    s = Shape(fn, (-3.0, -3.7, -3.4), (3.0, 1.4, 3.5), 0.11, 1500)
    k = 1.05
    raw('rzezba', [(c[0] + v[0] * k, c[1] + v[1] * k, c[2] + v[2] * k) for v in s.v], [tuple(int(i) for i in f) for f in s.f])
    M = mtx(c, (turn, 0, 0)) @ Matrix.Scale(k, 4)
    hull('szczelina', [M @ Vector(p) for p in [(sx * 0.3, -3.46, -0.1) for sx in (-1, 1)] + [(sx * 0.2, -3.5, -0.42) for sx in (-1, 1)] +
                       [(sx * 0.26, -3.0, 0.1) for sx in (-1, 1)] + [(0, -3.2, -0.55)]])
    for sx in (-1, 1):
        hull('szczelina', [M @ Vector((sx * x, y, z)) for x, y, z in ((0.32, -1.42, 0.42), (0.92, -1.05, 0.62), (0.78, -1.1, 0.4), (0.4, -1.0, 0.45), (0.85, -0.8, 0.5))])
    # the slab behind: a heater shield in dark stone with a light rim
    out = [(-2.9, 3.0), (2.9, 3.0), (2.9, 0.2), (2.1, -2.0), (0, -3.6), (-2.1, -2.0), (-2.9, 0.2)]
    prism('k_light', [(x * 1.12, z * 1.1) for x, z in out][::-1], 0.9, mtx((c[0], c[1] + 0.75, c[2] - 0.1)))
    prism('sztandar', out[::-1], 0.9, mtx((c[0], c[1] + 0.6, c[2] - 0.1)))


def roof(cx, cy, hx, hy, z, rise, seed=0):
    """A hipped shingle roof in three lapped courses with a boarded underside, ridge along the longer side."""
    ridge = abs(hx - hy)
    rx, ry = (ridge, 0.0) if hx > hy else (0.0, ridge)
    rows = 4
    for k in range(rows):
        t0, t1 = k / rows, (k + 1) / rows
        lift = 0.28

        def ring(t, e, dz):
            return [(cx + sx * (rx + (hx - rx) * (1 - t) + e), cy + sy * (ry + (hy - ry) * (1 - t) + e), z + rise * t + dz)
                    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        a, b, c, d = ring(t0, 0.18, -0.12), ring(t0, 0.18, lift), ring(t1, 0.05, lift * 0.55), ring(t1, 0.0, -0.1)
        raw('dach' if k % 2 else 'dach2', a + b + c + d,
            [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)] +
            [(3, 2, 1, 0) if k == 0 else (15, 14, 13, 12), (8, 9, 10, 11)])
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        beam('listwy', (cx + sx * (hx + 0.2), cy + sy * (hy + 0.2), z + 0.2), (cx + sx * rx, cy + sy * ry, z + rise + 0.25), 0.42)
    if ridge > 0.3:
        beam('listwy', (cx - rx - 0.3, cy - ry - (0.3 if ry else 0), z + rise + 0.28), (cx + rx + 0.3, cy + ry + (0.3 if ry else 0), z + rise + 0.28), 0.5)


def lookout():
    """The roofed watch post on the bastion, at the walk's end: oak posts, boarded breast, a shingle roof."""
    x0, x1, y0, y1 = BX0, -9.4, -GY - 1.0, GY + 1.0
    z = WALK + 0.05
    ez = z + 9.0
    for x in (x0 + 0.6, x1 - 0.4):
        for y in (y0 + 0.6, y1 - 0.6):
            boxr('drewno', x - 0.45, x + 0.45, y - 0.45, y + 0.45, z - 0.2, ez + 0.2)
            boxr('k_light', x - 0.62, x + 0.62, y - 0.62, y + 0.62, z - 0.1, z + 2.3)
    for y in (y0 + 0.6, y1 - 0.6):
        boxr('belki', x0 - 0.5, x1 + 0.5, y - 0.35, y + 0.35, ez - 0.1, ez + 0.6)
        for x, s in ((x0 + 0.6, 1), (x1 - 0.4, -1)):
            beam('drewno', (x, y, ez - 2.2), (x + s * 2.0, y, ez), 0.45)
    for x in (x0 + 0.6, x1 - 0.4):
        boxr('belki', x - 0.35, x + 0.35, y0 + 0.2, y1 - 0.2, ez - 0.05, ez + 0.55)
    # boards of the breast over the parapet's stone
    for sy, y in ((-1, y0 + 0.35), (1, y1 - 0.35)):
        n = 7
        for i in range(n):
            a = x0 + 1.1 + (x1 - x0 - 2.0) * i / n
            boxr('deski' if i % 2 else 'drewno', a + 0.03, a + (x1 - x0 - 2.0) / n - 0.03, y - 0.14, y + 0.14, z + 1.7, z + 4.0 + 0.12 * (i % 3))
        boxr('belki', x0 + 1.0, x1 - 0.8, y - 0.26, y + 0.26, z + 3.2, z + 3.6)
    shield(((x0 + x1) / 2, y0 + 0.05, z + 2.9), 1.35, 0.0, emblem=True)
    roof((x0 + x1) / 2, 0.0, (x1 - x0) / 2 + 1.5, (y1 - y0) / 2 + 1.5, ez + 0.5, 5.6)
    # on its floor: a lantern on a crate, a stool, arrows' chest
    crate((x0 + 1.9, 1.6, z + 0.05), (2.0, 2.0, 1.8), 0.1)
    lantern((x0 + 1.9, 1.6, z + 1.85), 0.95)
    cyl('drewno', (x0 + 2.2, -1.8, z), 0.6, 1.5, 7, 0.7)


def stone_stair():
    """The stair along the right cliff: twenty steps, a stepped breast wall on the yard's side, two bays under it."""
    PART[0] = '6'
    dy = (SY1 - SY0) / STEPS
    bays = ((-34.2, -29.2, 7.4), (-27.6, -21.4, 9.6))
    x0 = SX0 + 1.0
    for k in range(STEPS):
        ya, yb = SY0 + k * dy, SY0 + (k + 1) * dy
        zt = WALK * (k + 1) / STEPS
        lo = -1.5
        for a, b, h in bays:
            if yb > a + 0.01 and ya < b - 0.01:
                lo = h
        boxr('fuga', x0 - 0.4, SX1, ya, yb, lo, zt - 0.35)
        boxr('k_light' if k % 3 else 'k_v', x0 - 0.05, SX1, ya - 0.12, yb, zt - 0.36, zt)
    F = Face((SX0, 0, 0), (0, 1, 0), (-1, 0, 0))

    def top(y):
        return stair_z(max(SY0, min(SY1, y))) + 1.9
    # the breast wall (1 thick) up to the slope, its coping
    n = 6
    for k in range(n):
        ya, yb = SY0 + (SY1 - SY0) * k / n, SY0 + (SY1 - SY0) * (k + 1) / n
        cuts = [(ya, yb, -1.5)]
        for a, b, h in bays:
            nxt = []
            for p, q, lo in cuts:
                if q <= a or p >= b:
                    nxt.append((p, q, lo))
                else:
                    if p < a:
                        nxt.append((p, a, lo))
                    nxt.append((max(p, a), min(q, b), h))
                    if q > b:
                        nxt.append((b, q, lo))
            cuts = nxt
        for p, q, lo in cuts:
            hull('fuga', [(x, y, z) for x in (SX0, x0) for y, z in ((p, lo), (q, lo), (p, top(p)), (q, top(q)))])
        for e in (0.0, 0.5):
            pa, pb = ya + (yb - ya) * e, ya + (yb - ya) * (e + 0.5)
            hull('k_light' if e else 'k_v', [(x, y, top(y) + z) for x in (SX0 - 0.25, x0 + 0.15) for y in (pa + 0.05, pb - 0.05)
                                             for z in (-0.05, 0.62 if e else 0.4)])
    # behind the bays: their back wall and sides, a floor of planks
    for a, b, h in bays:
        boxr('k_dark', SX1 - 0.9, SX1, a - 0.2, b + 0.2, -1.5, h + 0.1)
        for k in range(4):
            boxr('k_light' if k % 2 else 'k_v', SX1 - 1.1, SX1 - 0.85, a + (b - a) * k / 4 + 0.05, a + (b - a) * (k + 1) / 4 - 0.05, -0.8, h - 0.1 - 2.2 * (k % 2))
        G = Face((SX0, 0, 0), (0, 1, 0), (-1, 0, 0))
        arch_stones(G, (a + b) / 2, h - 1.7, (b - a) / 2, 1.7, 1.0, 9, 0.55)
        # the head's corners over the arch's haunches
        half, rise = (b - a) / 2, 1.7
        rad = (half * half + rise * rise) / (2 * rise)
        zc = h - rad
        for i in range(8):
            p, q = -half + 2 * half * i / 8, -half + 2 * half * (i + 1) / 8
            hull('fuga', [(x, (a + b) / 2 + y, z) for x in (SX0, SX0 + 1.6) for y, z in
                          ((p, zc + math.sqrt(rad * rad - p * p)), (q, zc + math.sqrt(max(0, rad * rad - q * q))), (p, h + 0.02), (q, h + 0.02))])
    skip = [q for a, b, h in bays for q in ((a - 0.05, b + 0.05, -2, h - 1.75), (a + 0.35, b - 0.35, h - 1.75, h - 0.8), (a + 1.1, b - 1.1, h - 0.8, h + 0.35))]
    masonry(F, (SY0, SY1), -0.6, WALK + 1.4, 61, skip=skip, course=1.4, mean=2.7, limit=lambda y: top(y) - 0.05)
    G = Face((0, SY0, 0), (1, 0, 0), (0, -1, 0))
    block('k_light', G, SX0, x0, -0.6, 1.7, 0.4)
    # the landing: a mass let into the cliff, flags, its breast wall towards the yard under the timber stair
    boxr('fuga', SX0, SX1 + 0.6, SY1, TY0, -1.5, WALK - 0.35)
    boxr('fuga', TX1 - 0.1, 29.8, TY0, LY1, 6.0, WALK - 0.35)
    for i in range(2):
        for j in range(3):
            boxr('k_v' if (i + j) % 2 else 'k_light', SX0 + 0.05 + i * 3.1, SX0 + 3.05 + i * 3.1, SY1 + j * 2.17, SY1 + 2.12 + j * 2.17, WALK - 0.36, WALK)
    boxr('k_light', TX1 + 0.05, 29.75, TY0 + 0.05, -10.8, WALK - 0.36, WALK)
    boxr('k_v', TX1 + 0.05, 29.75, -10.75, LY1, WALK - 0.36, WALK)
    masonry(F, (SY1, TY0 - 0.6), -0.6, WALK - 0.4, 62)
    # joined to the cliff: the rock's own blocks shoulder the stair and the landing
    for pts, za, zb, seed, m in (
            (((30.9, -44.5), (35.5, -44.0), (36.5, -37.5), (30.9, -37.0)), -2, 5.4, 1, 'skala'),
            (((31.0, -38.5), (36.0, -39.0), (37.0, -31.5), (31.0, -31.0)), -2, 11.4, 2, 'skala2'),
            (((31.0, -32.5), (36.5, -33.0), (37.0, -25.5), (31.0, -25.0)), 0, 17.0, 3, 'skala'),
            (((31.0, -26.5), (36.0, -27.0), (37.0, -19.5), (31.2, -19.0)), 3, 23.4, 4, 'skala2'),
            (((31.7, -20.5), (36.0, -21.0), (37.0, -13.0), (31.7, -12.0)), 6, 27.2, 5, 'skala'),
            (((29.7, -14.5), (34.5, -14.0), (34.0, -6.0), (29.7, -7.0)), 8, 26.4, 6, 'skala2'),
            (((25.8, -8.4), (31.5, -8.0), (31.0, -1.0), (25.8, -0.6)), 4, 25.6, 7, 'skala')):
        crag(pts, za, zb, seed, 0.8, m)


def timber_stair():
    """The oak stair across the tower's face from the landing up to the crown, on brackets out of the wall."""
    n = 13
    run, rise = FX1 - FX0, TOP - WALK
    ym = (FY0 + FY1) / 2

    def z_at(x):
        return WALK + rise * (FX1 - x) / run
    for y in (FY0 + 0.25, FY1 - 0.25):
        beam('belki', (FX1 + 0.3, y, WALK - 0.35), (FX0 - 0.1, y, TOP - 0.75), 0.5, 0.9)
    for k in range(n):
        xa = FX1 - run * k / n
        z = WALK + rise * (k + 1) / n
        boxr('deski' if k % 3 else 'drewno', xa - run / n - 0.12, xa, FY0, FY1, z - 0.3, z)
        boxr('drewno', xa - 0.2, xa - 0.05, FY0 + 0.5, FY1 - 0.5, z - 1.0, z - 0.28)
    # brackets: a beam out of the wall under the strings and one strut below it
    for x in (22.4, 18.6, 15.0):
        z = z_at(x) - 1.15
        boxr('belki', x - 0.4, x + 0.4, FY0 - 0.2, TY0 + 0.1, z - 0.35, z + 0.35)
        beam('drewno', (x, TY0 + 0.0, z - 4.0), (x, FY0 + 0.9, z - 0.25), 0.6)
        box('k_light', (x, TY0 - 0.2, z - 4.1), (1.5, 0.9, 1.1))
    # the head: a landing round the tower's corner, level with the crown
    hx0 = TX0 - OVER + 0.05
    boxr('belki', hx0 + 0.1, FX0 + 0.4, FY0 + 0.1, FY0 + 0.7, TOP - 0.9, TOP - 0.3)
    boxr('belki', hx0 + 0.1, FX0 + 0.4, TY0 - OVER - 0.75, TY0 - OVER - 0.2, TOP - 0.9, TOP - 0.3)
    for i in range(4):
        a = hx0 + (FX0 - hx0) * i / 4
        boxr('deski' if i % 2 else 'drewno', a + 0.02, a + (FX0 - hx0) / 4 - 0.02, FY0, TY0 - OVER - 0.02, TOP - 0.32, TOP)
    for x in (hx0 + 0.6, FX0 - 0.1):
        beam('belki', (x, FY0 + 0.3, TOP - 0.7), (x, TY0 + 0.0, TOP - 0.7), 0.5)
        beam('drewno', (x + (0.8 if x < TX0 else 0), TY0 + 0.05, TOP - 7.0), (x, FY0 + 0.8, TOP - 0.9), 0.65)
        box('k_light', (x + (0.9 if x < TX0 else 0), TY0 - 0.15, TOP - 7.1), (1.5, 0.9, 1.1))
    # the outer railing up the slope and round the head, shields hung on it
    posts = [(FX1 - 0.1, WALK), (22.4, z_at(22.4) + 0.4), (19.2, z_at(19.2) + 0.4), (16.0, z_at(16.0) + 0.4), (FX0, TOP), (hx0 + 0.25, TOP)]
    for x, z in posts:
        boxr('drewno', x - 0.28, x + 0.28, FY0 + 0.0, FY0 + 0.56, z - 1.2, z + 3.5)
        boxr('belki', x - 0.38, x + 0.38, FY0 - 0.1, FY0 + 0.66, z + 3.4, z + 3.7)
    for (xa, za), (xb, zb) in zip(posts, posts[1:]):
        for h, t in ((2.9, 0.42), (1.5, 0.32)):
            beam('deski', (xa, FY0 + 0.28, za + h), (xb, FY0 + 0.28, zb + h), t)
    x = hx0 + 0.25
    for h, t in ((2.9, 0.42), (1.5, 0.32)):
        beam('deski', (x, FY0 + 0.28, TOP + h), (x, TY0 - OVER + 0.1, TOP + h), t)
    shield((20.8, FY0 - 0.02, z_at(20.8) + 2.35), 1.25, 0.0)
    buckler((11.3, FY0 - 0.04, TOP + 2.1), 1.05, 0.0)
    # the guard's posts at the stair's foot on the landing
    lantern((SX1 - 0.6, SY1 + 1.0, WALK + 0.0), 1.0)


def horse():
    """A bay horse tied before its bay: sculpted, a leather saddle over a navy cloth."""
    import numpy as np
    from rzezba import Shape, ball, chain, cone, cut, smin

    def body(P):
        Q = P.copy()
        Q[..., 0] = np.abs(Q[..., 0])
        d = ball(P, (0, 0.2, 3.75), (0.98, 2.1, 1.02))
        d = smin(d, ball(P, (0, -1.35, 3.85), (0.9, 1.05, 1.15)), 0.35)
        d = smin(d, ball(P, (0, 1.75, 3.95), (0.98, 1.1, 1.1)), 0.3)
        d = smin(d, chain(P, [(0, -1.7, 4.3), (0, -2.55, 5.4), (0, -3.0, 6.3)], [0.85, 0.58, 0.42], 0.25), 0.35)
        d = smin(d, chain(P, [(0, -3.0, 6.35), (0, -3.6, 5.95), (0, -4.35, 5.15)], [0.46, 0.4, 0.27], 0.15), 0.15)
        d = smin(d, ball(P, (0, -4.42, 5.08), (0.28, 0.3, 0.3)), 0.12)
        d = smin(d, cone(Q, (0.24, -2.92, 6.65), (0.3, -2.95, 7.25), 0.17, 0.04), 0.06)
        for y, knee in ((-1.6, -1.72), (1.85, 2.2)):
            d = smin(d, chain(Q, [(0.5, y, 3.3), (0.52, knee, 1.9), (0.52, y + 0.12, 0.5), (0.52, y - 0.08, 0.1)],
                              [0.46 if y < 0 else 0.6, 0.25, 0.17, 0.25], 0.08), 0.22)
        return d
    s = Shape(body, (-1.6, -5.2, -0.2), (1.6, 3.4, 7.6), 0.13, 1150)
    raw('kon1', s.v, [tuple(int(i) for i in f) for f in s.f])

    def hair(P):
        d = chain(P, [(0, -2.75, 6.95), (0.1, -2.2, 6.2), (0.16, -1.5, 5.2)], [0.18, 0.26, 0.2], 0.1)
        d = np.minimum(d, chain(P, [(0, -3.1, 6.85), (0, -3.5, 6.35)], [0.16, 0.07], 0.05))
        return np.minimum(d, chain(P, [(0, 2.75, 4.5), (0, 3.2, 3.8), (0, 3.2, 1.6)], [0.16, 0.33, 0.1], 0.1))
    s = Shape(hair, (-0.8, -4.0, 1.2), (0.8, 3.9, 7.4), 0.11, 300)
    raw('kon1g', s.v, [tuple(int(i) for i in f) for f in s.f])
    for sx in (-1, 1):
        for y in (-1.62, 1.8):
            cyl('kon1g', (sx * 0.52, y, -0.05), 0.32, 0.34, 7, 0.27)
        box('kon1g', (sx * 0.36, -3.42, 6.25), (0.12, 0.2, 0.18))
        beam('skora', (sx * 0.42, -3.1, 6.55), (sx * 0.36, -4.0, 5.6), 0.1, 0.14)
    # the cloth and the saddle
    ring = [(-1.18, 2.7), (-1.1, 3.9), (-0.62, 4.75), (0, 4.95), (0.62, 4.75), (1.1, 3.9), (1.18, 2.7)]
    for y0, y1, m, e in ((-0.75, 1.35, 'sztandar', 0.0), (-0.85, -0.7, 'zloto', 0.03), (1.3, 1.45, 'zloto', 0.03)):
        for (xa, za), (xb, zb) in zip(ring, ring[1:]):
            hull(m, [((x) * (1 + e - t), y, z * (1 + 0.4 * e) - 0.8 * t) for x, z in ((xa, za), (xb, zb)) for y in (y0, y1) for t in (0, 0.1)])
    hull('skora', [(sx * 0.6, y, 4.86) for sx in (-1, 1) for y in (-0.45, 0.95)] + [(sx * 0.35, -0.5, 5.4) for sx in (-1, 1)] + [(sx * 0.5, 1.0, 5.45) for sx in (-1, 1)] + [(0, 0.3, 5.12)])
    for sx in (-1, 1):
        beam('skora', (sx * 0.72, 0.1, 4.7), (sx * 1.24, 0.1, 2.75), 0.1, 0.34)
        boxr('metal', sx * 1.27 - 0.1, sx * 1.27 + 0.1, -0.12, 0.34, 2.6, 2.8)


def yard():
    """The guards' post at the foot: the awning before the lower bay, the stall and the horse, the stores, fire, racks."""
    # the awning: striped navy and cream cloth on two posts, laced to the stair's wall
    ya, yb, xa, za, zb = -35.4, -28.4, 19.6, 7.0, 9.2
    for y in (ya + 0.3, yb - 0.3):
        cyl('drewno', (xa + 0.2, y, -0.8), 0.3, za + 0.8, 7, 0.26)
        box('k_dark', (xa + 0.2, y, 0.05), (1.3, 1.3, 0.8), (0, 0, 0.2))
    boxr('belki', xa, xa + 0.4, ya, yb, za - 0.35, za)
    boxr('belki', SX0 - 0.75, SX0 - 0.1, ya, yb, zb - 0.35, zb + 0.05)
    n = 7
    for i in range(n):
        p, q = ya - 0.3 + (yb - ya + 0.6) * i / n, ya - 0.3 + (yb - ya + 0.6) * (i + 1) / n
        m = 'sztandar' if i % 2 == 0 else 'papier'
        sag = 0.22 if 0 < i < n - 1 else 0.1
        mid = ((xa + SX0) / 2, (za + zb) / 2 - 0.35 - sag * 0.3)
        for (x0, z0), (x1, z1) in (((xa - 0.7, za - 0.05), mid), (mid, (SX0 - 0.2, zb + 0.1))):
            hull(m, [(x, y, z + t) for x, z in ((x0, z0), (x1, z1)) for y in (p, q) for t in (0.0, 0.16)])
        hull(m, [(xa - 0.7 + e, y, z) for e in (0, 0.14) for y, z in ((p, za + 0.1), (q, za + 0.1), (p, za - 0.8), (q, za - 0.8), ((p + q) / 2, za - 1.35))])
    # under it: the watch's table with the toll book, benches, a lantern
    boxr('deski', 21.4, 23.9, -34.2, -29.8, 2.6, 2.9)
    for y in (-33.7, -30.3):
        boxr('drewno', 21.7, 23.6, y - 0.22, y + 0.22, -0.6, 2.6)
    boxr('deski', 19.9, 20.9, -33.8, -30.2, 1.35, 1.6)
    for y in (-33.3, -30.7):
        boxr('belki', 20.0, 20.8, y - 0.18, y + 0.18, -0.6, 1.35)
    box('papier', (22.6, -31.3, 2.98), (1.1, 1.5, 0.16), (0, 0, 0.12))
    box('skora', (22.6, -32.5, 2.98), (0.9, 0.7, 0.2), (0, 0, -0.2))
    lantern((23.2, -33.5, 2.9), 0.9)
    # the lower bay: the stores
    for (x, y, z, r, h) in ((27.6, -33.0, -0.1, 1.05, 2.6), (29.4, -32.6, -0.1, 1.05, 2.6), (27.9, -30.7, -0.1, 1.0, 2.5)):
        barrel((x, y, z), r, h)
    crate((29.3, -30.4, -0.1), (1.9, 1.9, 1.8), 0.1)
    barrel((28.6, -32.6, 2.5), 0.9, 2.2)
    lantern((27.9, -30.7, 2.42), 0.95)
    # the upper bay: a stall with straw, a manger, a half gate; the horse tied before it
    hull('siano', [(27.0, -27.2, -0.2), (30.0, -27.2, -0.2), (30.2, -21.8, -0.2), (27.2, -21.8, -0.2), (28.2, -25.8, 0.5), (29.8, -23.0, 0.7)])
    boxr('drewno', 28.6, 30.0, -27.2, -21.8, 2.0, 2.4)
    boxr('deski', 28.4, 28.7, -27.2, -21.8, 2.1, 3.5)
    hull('siano', [(28.8, -26.9, 2.5), (30.0, -26.9, 2.6), (28.8, -22.1, 2.5), (30.0, -22.1, 2.6), (29.4, -25.4, 4.1), (29.5, -23.4, 3.8)])
    lantern((30.0, -24.5, 5.2), 0.9)
    box('k_light', (30.0, -24.5, 4.9), (1.3, 1.3, 0.6))
    with local((19.6, -24.4, 0.02), math.radians(-80)):
        horse()
    # its rail and trough
    for y in (-27.4, -21.8):
        boxr('belki', 14.3, 14.9, y - 0.3, y + 0.3, -0.8, 3.6)
        box('k_dark', (14.6, y, 0.0), (1.3, 1.3, 0.7), (0, 0, 0.3))
    beam('drewno', (14.6, -28.0, 3.1), (14.6, -21.2, 3.1), 0.42)
    beam('worek', (14.7, -23.7, 3.1), (15.15, -23.65, 4.95), 0.12)
    # a stone trough under it
    boxr('k_v', 13.3, 15.9, -26.6, -24.9, -0.5, 0.35)
    for a, b, c, d in ((13.1, 16.1, -26.8, -26.4), (13.1, 16.1, -25.1, -24.7), (13.1, 13.5, -26.4, -25.1), (15.7, 16.1, -26.4, -25.1)):
        boxr('k_mid', a, b, c, d, -0.5, 1.5)
    boxr('woda', 13.45, 15.75, -26.45, -25.05, 0.3, 1.15)
    # fire by the tower's foot, benches of split logs
    with local((12.9, -18.6, 0)):
        cyl('k_dark', (0, 0, -0.8), 1.25, 1.0, 8, 1.05)
        for i in range(3):
            a = 2.094 * i + 0.5
            beam('metal', (0.95 * math.cos(a), 0.95 * math.sin(a), 0.1), (0.35 * math.cos(a), 0.35 * math.sin(a), 1.9), 0.18)
        fire_basket((0, 0, 1.7), 1.15, 1.35, 2.9, 40)
    LIGHTS.append(((12.9, -18.6, 4.5), 500, 24))
    # the spears by the door, crates and sacks for the garrison by the stair's wall
    spear_rack((23.2, TY0 - 2.2, 0.0), 0.0, 4, 3.0)
    crate((23.6, -18.4, -0.15), (2.4, 2.4, 2.2), 0.12)
    crate((23.7, -18.3, 2.05), (1.7, 1.7, 1.5), -0.3)
    sack((21.2, -18.0, -0.15), 1.0, 3)
    sack((21.5, -19.9, -0.15), 0.9, 4)
    # the stair's foot: two pillars with lanterns
    lantern_pillar(24.5, -44.0, 4.2)
    lantern_pillar(32.3, -44.6, 4.2)
    # left of the road: the bastion let into the cliff by the rock's own blocks; a rack of shields by it
    for pts, za, zb, seed, m in ((((-17.0, -11.5), (-12.8, -8.6), (-13.6, -5.0), (-21.0, -4.6), (-21.0, -11.0)), -2, 14.5, 11, 'skala'),
                                 (((-16.9, -8.0), (-16.9, 1.0), (-23.0, 1.0), (-23.0, -8.0)), 2, 25.5, 12, 'skala2'),
                                 (((-14.2, 5.0), (-13.0, 9.0), (-18.0, 11.5), (-21.0, 5.0)), -2, 12.0, 13, 'skala'),
                                 (((-17.0, 0.0), (-16.9, 7.0), (-23.0, 8.0), (-23.0, 0.0)), 2, 24.0, 14, 'skala2')):
        crag(pts, za, zb, seed, 0.75, m)
    # behind the gate: firewood under the tower's north wall, a bench, a trough
    # (the ground is a stud up there, and climbs from x 21 on)
    log_stack((18.3, 4.6, 0.75), 0.0, (4, 3, 2), 3.0, 0.45)
    for x in (16.2, 20.4):
        boxr('belki', x - 0.2, x + 0.2, 3.2, 6.0, -0.4, 3.4)
    boxr('deski', 14.4, 15.9, 3.0, 5.8, 2.2, 2.5)
    for y in (3.4, 5.4):
        boxr('belki', 14.6, 15.7, y - 0.2, y + 0.2, -0.4, 2.2)


Z_BOARD, Z_HEAP = -0.45, -0.42      # the ground there


def bandits():
    """The bandits of the road through the gorge, seen by what they left and what was taken from them."""
    # last night's arrows: in the wall's joints round the banner, the door, the awning's post, the table, the bastion
    F = TY0 - 0.28
    for x, z, w in ((12.0, 12.2, (0.15, -1, 0.35)), (17.1, 11.4, (-0.2, -1, 0.3)), (16.8, 15.6, (0.1, -1, 0.42)), (21.4, 10.6, (0.0, -1, 0.35))):
        arrow((x, F, z), w)
    for x, z, w in ((18.5, 5.7, (0.25, -1, 0.3)), (19.7, 4.1, (0.1, -1, 0.25))):
        arrow((x, TY0 - 0.32, z), w)
    arrow((19.55, -35.15, 5.0), (-0.5, -1, 0.3), 2.0)
    arrow((22.4, -31.6, 2.9), (-0.4, -0.7, 1), 2.0)
    for x, z in ((-10.0, 7.8), (-11.6, 9.0)):
        arrow((x, -GY - 0.86, z), (0.35, -1, 0.3))
    # the board of wanted men by the road: three likenesses, one struck through by a knife's point
    with local((20.2, -45.6, Z_BOARD), math.radians(-14)):
        for sx in (-1, 1):
            boxr('belki', sx * 2.3 - 0.22, sx * 2.3 + 0.22, -0.05, 0.4, -1.0, 6.2)
            box('k_dark', (sx * 2.3, 0.15, 0.0), (1.2, 1.2, 0.7), (0, 0, 0.3 * sx))
        for k in range(4):
            boxr('deski' if k % 2 else 'drewno', -2.6, 2.6, -0.2, 0.0, 2.2 + k * 0.92, 3.08 + k * 0.92)
        hull('listwy', [(sx * 2.95, y, z) for sx in (-1, 1) for y, z in ((-0.85, 6.0), (-0.85, 6.2), (0.75, 6.0), (0.75, 6.2), (0, 6.85))])
        for k, (x, z, t) in enumerate(((-1.55, 4.15, 0.06), (0.05, 3.95, -0.04), (1.6, 4.2, 0.05))):
            M = mtx((x, -0.24, z), (0, t, 0))
            raw('papier', [(a, -0.03, b) for a, b in ((-0.66, -0.98), (0.66, -0.98), (0.66, 0.98), (-0.66, 0.98))] + [(a, 0.05, b) for a, b in ((-0.66, -0.98), (0.66, -0.98), (0.66, 0.98), (-0.66, 0.98))],
                [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M)
            # a hooded head and shoulders, the sum under it
            hood = [(-0.6, -0.42), (0.6, -0.42), (0.5, -0.12), (0.3, 0.02), (0.38, 0.32), (0.3, 0.62), (0.06, 0.84), (-0.26, 0.66), (-0.38, 0.32), (-0.3, 0.02), (-0.5, -0.12)]
            prism('listwy' if k == 1 else 'szczelina', hood, 0.05, M @ mtx((0, -0.04, 0)))
            prism('worek', [(-0.2, 0.12), (0.0, 0.0), (0.2, 0.12), (0.22, 0.4), (0.0, 0.58), (-0.22, 0.4)], 0.05, M @ mtx((0, -0.06, 0)))
            if k != 1:      # a cloth over the mouth; the third has one eye covered
                prism('listwy', [(-0.2, 0.12), (0.0, -0.02), (0.2, 0.12), (0.2, 0.24), (-0.2, 0.24)], 0.05, M @ mtx((0, -0.08, 0)))
            for e in (-0.1, 0.1):
                q = 0.14 if k == 2 and e > 0 else 0.07
                box('szczelina', tuple(M @ Vector((e, -0.1, 0.34))), (q, 0.05, q))
            for j in range(1 + k):
                box('zloto', tuple(M @ Vector((-0.2 * k + 0.4 * j, -0.06, -0.68))), (0.24, 0.06, 0.24))
        beam('metal', (1.75, -0.25, 4.3), (1.9, -1.0, 4.7), 0.1, 0.24)
        beam('skora', (1.9, -1.0, 4.7), (2.02, -1.55, 5.0), 0.2)
    # stakes against riders, all leaning one way out of a log, on the road's shoulder
    for x, y, z, rz, n in ((12.3, -33.4, 0.0, 0.1, 4),):
        with local((x, y, z), rz):
            cyl('kora', (-2.0, 0, 0.35), 0.52, 4.0, 7, rot=(0, math.pi / 2, 0))
            for k in range(n):
                a = Vector((-1.5 + k * 1.0, 0.95, -0.5))
                b = Vector((-1.5 + k * 1.0 + 0.08 * (k % 2), -1.9, 2.75 + 0.3 * (k % 2)))
                beam('drewno' if k % 2 else 'belki', a, b, 0.36)
                hull('sloj', [b + Vector((e, f, g)) for e in (-0.17, 0.17) for f, g in ((-0.1, 0.14), (0.12, -0.13))] + [b + (b - a).normalized() * 0.95])
    # taken from them: round shields, axes, a chest broken open, their mud-brown pennant on its snapped pole
    with local((17.4, -39.4, Z_HEAP), math.radians(-14)):
        crate((0.9, 0.6, -0.1), (2.3, 1.7, 1.6), 0.1)
        buckler((-1.15, 0.0, 0.95), 1.15, 0.25, 0.32, 2)
        buckler((0.75, -0.75, 0.8), 0.95, -0.2, 0.42, 1)
        for x, t in ((-0.2, 0.18), (1.9, -0.2)):
            beam('drewno', (x, -0.6, -0.1), (x + t, 0.35, 3.3), 0.2)
            hull('metal', [(x + t * 0.9 + a, 0.24 + e, z) for a, z in ((-0.12, 2.75), (-0.12, 3.15), (0.42, 2.6), (0.62, 2.95), (0.5, 3.35)) for e in (-0.09, 0.09 if a < 0 else -0.05)])
        beam('kora', (-2.2, 0.9, -0.2), (-2.5, 1.0, 5.2), 0.22)
        for i in range(3):
            x0, x1 = -2.45 + 0.95 * i, -2.45 + 0.95 * (i + 1)
            y0, y1 = 1.0 + 0.16 * (i % 2), 1.0 + 0.16 * ((i + 1) % 2)
            u0, u1, d0, d1 = 5.0 - 0.25 * i, 5.0 - 0.25 * (i + 1), 2.9 + 0.3 * i + 0.25 * (i % 2), 2.9 + 0.3 * (i + 1) + (0.9 if i == 2 else 0.25 * ((i + 1) % 2))
            hull('listwy' if i % 2 else 'skora', [(x, y + e, z) for x, y, zz in ((x0, y0, (u0, d0)), (x1, y1, (u1, d1))) for z in zz for e in (-0.05, 0.05)])


# ---------------------------------------------------------------- the invisible collision (tools/kit/world_models.py)
def collision(box, ramp, cyl):
    """What the player walks on and into; the kit's own shapes."""
    ym = (FY0 + FY1) / 2
    run = FX1 - FX0
    cx = (FX0 + FX1) / 2
    out = [
        # the tower: solid to the room, its four walls, the crown with its parapets, the drum
        box((TX0, TX1), (TY0 - 0.6, TY1 + 0.4), (-1, WALK)),
        box((TX0, TX1), (TY0, TY0 + WALL), (WALK, TOP - 1)),
        box((TX0, TX1), (TY1 - WALL, TY1), (WALK, TOP - 1)),
        box((TX0, TX0 + WALL), (TY0 + WALL, DOOR_W[0]), (WALK, TOP - 1)),
        box((TX0, TX0 + WALL), (DOOR_W[0], DOOR_W[1]), (WALK + DOOR_H, TOP - 1)),
        box((TX1 - WALL, TX1), (DOOR_E[1], TY1 - WALL), (WALK, TOP - 1)),
        box((TX1 - WALL, TX1), (TY0 + WALL, DOOR_E[1]), (WALK + DOOR_H, TOP - 1)),
        box((TX0 - OVER, TX1 + OVER), (TY0 - OVER, TY1 + OVER), (TOP - 1, TOP)),
        box((FX0 + 1.7, TX1 + OVER), (TY0 - OVER, TY0 - OVER + 1.1), (TOP, TOP + 3.8)),
        box((TX0 - OVER, TX1 + OVER), (TY1 + OVER - 1.1, TY1 + OVER), (TOP, TOP + 3.8)),
        box((TX0 - OVER, TX0 - OVER + 1.1), (TY0 - OVER, TY1 + OVER), (TOP, TOP + 3.8)),
        box((TX1 + OVER - 1.1, TX1 + OVER), (TY0 - OVER, TY1 + OVER), (TOP, TOP + 3.8)),
        cyl((DRUM[0], DRUM[1]), DRUM[2], (TOP, DRUM[3])),
        # the gate: the pier, the bastion, the walk over the arch, its parapets, the open leaves
        box((HALF, 14.0), (-GY, GY), (-1, WALK)),
        box((BX0, -HALF), (-GY - 0.6, GY + 0.6), (-1, WALK)),
        box((-HALF, HALF), (-GY, GY), (14.1, WALK)),
        box((BX0, TX0), (-GY - 0.95, -GY + 0.1), (WALK, WALK + 3.8)),
        box((BX0, TX0), (GY - 0.1, GY + 0.95), (WALK, WALK + 3.8)),
        box((BX0 - 1.0, BX0 + 0.2), (-GY - 1, GY + 1), (WALK, WALK + 3.8)),
        box((BX0 - 1.0, -8.5), (-GY - 2, GY + 2), (WALK + 9.3, WALK + 14)),
        box((-8.9, -8.2), (GY + 0.6, GY + 8.9), (0, 12.6)),
        box((8.2, 8.9), (GY + 0.6, GY + 8.9), (0, 12.6)),
        # the stone stair, its breast wall in steps, the landing, the timber stair and its railing
        ramp((SX0 + 1.0, SX1), (SY0, SY1), (0, WALK), -1),
        box((SX0, SX1 + 0.6), (SY1, TY0), (-1, WALK)),
        box((TX1, 29.8), (TY0, LY1), (4, WALK)),
        ramp((cx - 1.6, cx + 1.6), (ym - run / 2, ym + run / 2), (WALK, TOP), WALK - 0.4, 90),
        box((TX0 - OVER, FX0), (FY0, TY0 - OVER), (TOP - 0.8, TOP)),
        box((TX0 - OVER, FX0), (FY0 - 0.2, FY0 + 0.4), (TOP, TOP + 3.4)),
        box((TX0 - OVER, TX0 - OVER + 0.5), (FY0, TY0 - OVER), (TOP, TOP + 3.4)),
        # the rock that shoulders them
        box((SX1 + 0.6, 35.0), (-20.5, -12.5), (6, 26)),
        box((29.8, 34.0), (-14.0, -7.0), (8, 27)),
        box((25.9, 31.0), (LY1, -1.0), (4, 25)),
    ]
    for k in range(6):
        ya, yb = SY0 + (SY1 - SY0) * k / 6, SY0 + (SY1 - SY0) * (k + 1) / 6
        out.append(box((SX0, SX0 + 1.0), (ya, yb), (-1, round(stair_z(yb) + 1.9, 1))))
        if k > 0:
            out.append(box((SX1, SX1 + 3.0), (ya, yb), (-1, round(stair_z(yb) + 1.6, 1))))
    for k in range(4):
        xa, xb = FX1 - run * k / 4, FX1 - run * (k + 1) / 4
        out.append(box((round(xb, 2), round(xa, 2)), (FY0 - 0.2, FY0 + 0.3), (round(WALK + 13 * k / 4, 2), round(WALK + 13 * (k + 1) / 4 + 3.0, 2))))
    out += [
        # the yard: the awning's posts, the table, the bench, the horse, the rail, the fire, crates, racks, pillars
        cyl((19.8, -35.1), 0.4, (-1, 7)), cyl((19.8, -28.7), 0.4, (-1, 7)),
        box((21.4, 23.9), (-34.2, -29.8), (-1, 2.9)), box((19.9, 20.9), (-33.8, -30.2), (-1, 1.6)),
        box((19.6 - 1.2, 19.6 + 1.2), (-24.4 - 2.9, -24.4 + 2.9), (-1, 5.2), -80),
        box((14.3, 14.9), (-28.0, -21.2), (-1, 3.4)), box((13.1, 16.1), (-26.8, -24.7), (-1, 1.5)),
        cyl((12.9, -18.6), 1.4, (-1, 3.4)), box((22.4, 24.9), (-19.6, -17.2), (-1, 2.4)),
        box((20.2, 22.4), (-20.6, -17.2), (-1, 1.2)), box((21.4, 25.0), (-16.6, -14.2), (-1, 3.4)),
        cyl((24.5, -44.0), 1.1, (-1, 4.6)), cyl((32.3, -44.6), 1.1, (-1, 4.6)),
        # the wanted board, the stakes, the seized heap
        box((17.5, 22.9), (-46.0, -45.0), (-1.5, 6.2), -14), box((10.3, 14.3), (-34.6, -32.4), (-1, 2.4), 6),
        box((15.2, 19.8), (-40.4, -38.2), (-1.5, 2.2), -14),
        # behind the gate: the firewood, the bench; the bastion's rocks
        box((16.0, 20.6), (3.0, 6.2), (-1, 3.4)), box((14.4, 15.9), (3.0, 5.8), (-1, 2.5)),
        box((-19.5, -14.2), (-10.6, -5.1), (-1, 11)), box((-19.5, -14.6), (5.1, 10.0), (-1, 9)),
        # in the guards' room
        box((16.2, 20.4), (-8.6, -6.4), (WALK, WALK + 2.8)), box((12.7, 15.5), (-12.0, -6.0), (WALK, WALK + 1.9)),
        box((15.8, 20.8), (-2.0, 0.0), (WALK, WALK + 4.3)), box((21.0, 24.4), (-1.9, 0.0), (WALK, WALK + 3.6)),
        # on the crown: the fuel, the bench, the crate and the tub, the standard's foot
        box((16.0, 19.2), (-1.5, 1.8), (TOP, TOP + 2.2)), box((19.6, 24.2), (-13.2, -12.2), (TOP, TOP + 1.7)),
        box((23.7, 26.2), (-10.7, -5.6), (TOP, TOP + 2.0)), box((11.0, 12.8), (-0.3, 1.5), (TOP, TOP + 1.4)),
        box((BX0 + 0.8, BX0 + 3.0), (0.6, 2.7), (WALK, WALK + 1.9)),
    ]
    return out


# ---------------------------------------------------------------- materials, objects, export, render
CTX = {'c_ground': '#4a5a3c', 'c_road': '#6b5a45', 'c_rock': '#5f5c55', 'c_red': '#c22a22', 'c_far': '#3A4660'}


def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    p.inputs['Metallic'].default_value = {'metal': 0.5, 'zloto': 0.7}.get(name, 0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, coll):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        base = mname if mname in PAL else mname[:-1]
        me.materials.append(material(base, PAL[base]))
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def figure(x, y, z):
    for w, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.4)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + dz), scale=(w, 1.1, h))
        bpy.context.object.data.materials.append(material('c_red', CTX['c_red']))


def render_all():
    sc = bpy.context.scene
    size = float(arg('--size', '1.0'))
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = int(1280 * size), int(800 * size)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.55
    w = bpy.data.worlds.new('dusk')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.30, 0.40, 0.66, 1)
    bg.inputs[1].default_value = 0.85
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.color, sun.data.angle = 3.0, (1.0, 0.76, 0.55), 0.05
    sun.rotation_euler = (math.radians(48), 0, math.radians(-28))
    sc.collection.objects.link(sun)
    for i, (p, wgt, rad) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, (1.0, 0.62, 0.32), 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    # the game's own ground round the place
    d = json.load(open(os.path.join(HERE, 'teren.json')))
    rows, X, Y, S = d['rows'], d['x'], d['y'], d['step']
    ny, nx = len(rows), len(rows[0])
    far = 400
    xs = [X - far] + [X + i * S for i in range(nx)] + [X + (nx - 1) * S + far]
    ys = [Y - far] + [Y + i * S for i in range(ny)] + [Y + (ny - 1) * S + far]
    v = [(x, y, rows[min(max(b - 1, 0), ny - 1)][min(max(a - 1, 0), nx - 1)]) for a, x in enumerate(xs) for b, y in enumerate(ys)]
    n = len(ys)
    me = bpy.data.meshes.new('ground')
    me.from_pydata(v, [], [(a * n + b, (a + 1) * n + b, (a + 1) * n + b + 1, a * n + b + 1) for a in range(len(xs) - 1) for b in range(n - 1)])
    for k in ('c_ground', 'c_road', 'c_rock'):
        me.materials.append(material(k, CTX[k]))
    for p in me.polygons:
        c = p.center
        p.material_index = 2 if p.normal.z < 0.62 else 1 if abs(c.x + 0.5) < 8.2 and c.z < 3 else 0
        p.use_smooth = p.material_index != 2
    sc.collection.objects.link(bpy.data.objects.new('ground', me))
    for x, y, z in ((1.0, -26.0, 0.6), (28.8, -30.0, WALK * 12 / 20), (13.0, -5.0, TOP + 0.1), (-3.0, 0.5, WALK + 0.1), (12.4, -31.0, 0.0)):
        figure(x, y, z)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 3000
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [((-1.0, -84.0, 9.0), (6.5, 0.0, 23.5), 30),                     # 1 the road from the city
             ((8.0, -47.0, 9.0), (20.5, -14.0, 9.5), 24),                    # 2 the guards' yard at the foot
             ((0.0, -80.0, 70.0), (9.0, -14.0, 15.0), 32),                   # 3 from above
             ((28.8, -31.0, 23.0), (20.0, -10.0, 27.0), 20),                 # 4 up the stairs to the crown
             ((-4.0, 44.0, 9.0), (4.0, 0.0, 18.0), 24),                      # 5 from the forest's side
             ((14.6, -11.4, WALK + 6.4), (22.0, -1.0, WALK + 3.0), 15),      # 6 the guards' room
             ((3.0, -16.0, 47.0), (19.0, -5.0, 38.0), 24)]                   # 7 the crown and its fire
    for i in [int(c) for c in arg('--shots', '1234')]:
        loc, tgt, lens = shots[i - 1]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = arg('--out', os.path.join(HERE, VER)) + '_%d.png' % i
        bpy.ops.render.render(write_still=True)


def build():
    tower()
    room()
    crown()
    gate()
    lookout()
    stone_stair()
    timber_stair()
    yard()
    bandits()
    from zbedne import cull
    print('CULLED', cull(BM.values()))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wieza_wawozu')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'wieza_', model)
    vs = [v.co for o in objs for v in o.data.vertices]
    print('TRIS', sum(tris(o) for o in objs), 'MESHES', len(objs), 'MOST', sorted(((tris(o), o.name) for o in objs), reverse=True)[:8],
          'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    ref = bpy.context.object
    ref.name = 'world_gorge_tower_01__ref'
    for o in sc.objects:
        o.select_set(o in objs or o is ref)
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True, export_format='GLB')
    print('GLB', glb, os.path.getsize(glb))
    bpy.data.objects.remove(ref)
    if RENDER:
        render_all()


main()
