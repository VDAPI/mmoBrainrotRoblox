"""Krąg Szeptów (swiat.krag-kamieni) v03: the Whispering Circle on its hill, rebuilt after the critic's 70.

The circle is a ruin of giants on a raised hilltop: every stone has its own shape and all of them are hollowed by the
wind (holes, slits, ribs, blind hollows with a faint cold light at the bottom). In front the great gate (17 clear, its
lintel 30 long); then sunwise the Little Gate with the wind pipes, the Harp, the Crest, the Squat One, the Twins (the
largest stone, split by the old hawthorn that grows through it), the Flute, the Leaning Lintel over the lynx's den, the
Fallen One down the hill's side. The middle is sunken: a paved floor with one great spiral, two worn ledges round it, the
offering stone under the hawthorn's roots. The way up: flights of worn steps between smaller stones, the Stone Lynx
and her broken sister at its foot (the quest: the old lynx that keeps the circle).

Units: 1 = 1 stud of the art; the game shows it 1.5 times as large. Origin: the hill's middle, z 0 the model's base; the
gate faces -Y. One mesh per material, krag_<material>. The ground (krag_trawa*, krag_ziemia*) is the model's own, the
game's terrain follows it (Geo.relief); outside it runs into the bare hill (teren_v03.json, from teren_v03.luau).

    /tmp/bpyenv/bin/python build_v03.py [--out folder]

Writes v03.glb. Pictures: widoki_v03.py.
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as rz  # noqa: E402

VER = 'v03'


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}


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
        pz = max(z * k, -flat) if flat else z * k
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def tube(m, pts, rs, n=8, seed=0, lob=0.12):
    """A gnarled limb: one skin of rings along the points."""
    rr = random.Random(seed)
    P = [Vector(p) for p in pts]
    k_ = [rr.uniform(1 - lob, 1 + lob) for _ in range(n)]
    b = bmesh.new()
    rows = []
    X = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        X = (Vector((1, 0, 0)) if X is None else X)
        X = (X - d * X.dot(d)).normalized()
        Y = d.cross(X)
        rows.append([b.verts.new(p + (X * math.cos(j * math.tau / n + i * 0.12) + Y * math.sin(j * math.tau / n + i * 0.12)) * rs[i] * k_[j]) for j in range(n)])
    for A, B in zip(rows, rows[1:]):
        for j in range(n):
            b.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
    b.faces.new(rows[-1])
    merge(b, m)



# ---------------------------------------------------------------- palette (style C, cool dusk)
PAL = {
    'k_mid': '#767C7E', 'k_light': '#8F9592', 'k_dark': '#565C62', 'k_rysa': '#3F454B',
    'plyta': '#8A877C', 'plyta2': '#74756F', 'plyta_c': '#565B60',
    'mech': '#4C6636', 'mech2': '#66793C', 'porost': '#A19A74',
    'trawa': '#557A45', 'trawa2': '#4A6E3D', 'trawa3': '#668A4A', 'trawa_s': '#7F8A4E', 'zdzblo': '#7C9A52', 'zdzblo2': '#94975A',
    'ziemia': '#66573F', 'ziemia2': '#75664A', 'kora': '#4A3A2C', 'kora2': '#5E4C3A', 'metal': '#1E1E22',
    'glog': '#35522F', 'glog2': '#4C6E3E', 'kwiat_b': '#E6DCCB', 'kwiat_r': '#CF9AA2', 'kwiat_f': '#9A7BC4',
    'slom': '#A08C56', 'drewno': '#8A7350', 'sznur': '#B9A57C', 'kosc': '#CFC6AE', 'mrok': '#23262B',
    'wosk': '#E9DFC6', 'ogien': '#FFB35C', 'runa': '#34798A', 'woda': '#3C5F6B',
}
EMIT = {'ogien': 2.2, 'runa': 0.7}
ROUGH = {'metal': 0.45}

# ---------------------------------------------------------------- layout
TOP = 11.0                # the hilltop the ring stands on
FLOOR = 8.6               # the sunken middle (the bare hill's own height)
BOWL = (0.0, -1.0)        # its middle
FOOT = -107.0             # the way's foot by the saddle's road
GATE = 11.3               # the gate's uprights: x either side (17 clear between them)
LIGHTS, BLUE, SOLIDS = [], [], []
with open(os.path.join(HERE, 'teren_v03.json')) as f_:
    TEREN = json.load(f_)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def n2(x, y, f=0.2, s=0.0):
    """cheap smooth noise of the plan, about -1..1"""
    return (math.sin(x * f * 1.7 + s + 1.3 * math.sin(y * f * 1.1 + s)) + math.sin(y * f * 1.9 + 2 * s + 1.4 * math.sin(x * f * 1.2 - s))) / 2


def natural(x, y):
    r_, x0, y0, st = TEREN['rows'], TEREN['x0'], TEREN['y0'], TEREN['step']
    u, v = min(max((x - x0) / st, 0), len(r_[0]) - 1.001), min(max((y - y0) / st, 0), len(r_) - 1.001)
    i, k = int(u), int(v)
    u, v = u - i, v - k
    return (r_[k][i] * (1 - u) + r_[k][i + 1] * u) * (1 - v) + (r_[k + 1][i] * (1 - u) + r_[k + 1][i + 1] * u) * v


WAY = [(1.5, -112.0), (0.5, -98.0), (-3.5, -84.0), (-5.6, -70.0), (-4.4, -56.0), (-1.0, -43.0), (0.0, -33.0), (0.0, -20.0), (0.0, -10.0)]


def way_x(y):
    P = WAY
    k = max(0, min(len(P) - 2, sum(1 for p in P if p[1] <= y) - 1))
    p0, p1, p2, p3 = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
    t = max(0.0, min(1.0, (y - p1[1]) / (p2[1] - p1[1])))
    return 0.5 * (2 * p1[0] + (p2[0] - p0[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t + (3 * p1[0] - p0[0] - 3 * p2[0] + p3[0]) * t ** 3)


# the way's height: flights and landings up the ridge
RISE = [(-108.0, 2.2), (-93.0, 2.9), (-79.0, 4.6), (-72.0, 5.1), (-59.0, 7.2), (-51.0, 7.9), (-45.0, 8.3), (-34.0, 10.7), (-30.0, 11.0), (0, 11.0)]
FLIGHTS = [(-92.5, -79.5), (-71.5, -59.5), (-45.5, -34.0)]


def way_z(y):
    return float(np.interp(y, [p[0] for p in RISE], [p[1] for p in RISE]))


def bowl_r(x, y):
    a = math.atan2(y - BOWL[1], x - BOWL[0])
    return math.hypot(x - BOWL[0], y - BOWL[1]) / (1 + 0.03 * math.sin(3 * a + 1) + 0.018 * math.sin(5 * a)), a


def rim_r(a):
    """how far the model's own hill reaches"""
    return 53.0 + 2.6 * math.sin(3 * a + 0.6) + 1.6 * math.sin(5 * a + 2.0)


def ground(x, y):
    rb, _ = bowl_r(x, y)
    r, a = math.hypot(x, y), math.atan2(y, x)
    z = FLOOR + 0.85 * smooth((rb - 16.0) / 1.2) + 0.85 * smooth((rb - 19.2) / 1.2) + (TOP - FLOOR - 1.7) * smooth((rb - 21.5) / 3.5)
    z += 0.35 * n2(x, y, 0.16, 1.0) * smooth((r - 26) / 6)
    t = smooth((r - 32.5) / (rim_r(a) - 33.0))
    z = z * (1 - t) + natural(x, y) * t
    # old sheep tracks: narrow benches round the hill's sides
    w = smooth((r - 35) / 5) * smooth((rim_r(a) - 2 - r) / 5)
    z += 0.42 * w * math.sin(z * math.tau / 2.5 + 0.8 * n2(x, y, 0.09, 3.0))
    if y < -27.0:
        d = abs(x - way_x(max(y, -110.0)))
        k = 1 - smooth((d - 6.6) / 6.2)
        base = z if r < rim_r(a) else natural(x, y)
        z = base * (1 - k) + way_z(y) * k
    return z


def solid_cyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), round(r, 2), (round(z0, 1), round(z1, 1))))


def solid_box(cx, cy, hx, hy, z0, z1, yaw=0.0):
    SOLIDS.append(('box', (cx - hx, cx + hx), (cy - hy, cy + hy), (z0, z1), yaw))


def face(m, pts, up=None):
    b = bm(m)
    f = b.faces.new([b.verts.new(Vector(p)) for p in pts])
    f.normal_update()
    if up is not None and f.normal.dot(Vector(up)) < 0:
        f.normal_flip()


# ---------------------------------------------------------------- the ground: one sheet cut along the way's and the floor's edges
def way_half(y):
    return 4.3 + 0.8 * math.sin(y * 0.41 + 0.5) + 0.45 * math.sin(y * 1.07) + 1.6 * smooth((FOOT + 9 - y) / 9)


def outline():
    """the sheet's rim: round the hill and down both sides of the way"""
    def strip(s):
        ys = [FOOT - 1.0 + 3.0 * i for i in range(40)]
        out = []
        for y in ys:
            x = way_x(y) + s * (13.2 - 3.4 * smooth((FOOT + 8 - y) / 8) + 0.5 * math.sin(y * 0.5 + s))
            if math.hypot(x, y) < rim_r(math.atan2(y, x)) + 1.0:
                break
            out.append((x, y))
        return out
    R_, L_ = strip(1), strip(-1)
    a0, a1 = math.atan2(R_[-1][1], R_[-1][0]), math.atan2(L_[-1][1], L_[-1][0]) + math.tau
    n = 96
    arc = [(rim_r(a) * math.cos(a), rim_r(a) * math.sin(a)) for a in [a0 + (a1 - a0) * (i + 0.5) / n for i in range(n)]]
    return R_ + arc + L_[::-1]


def inside(p, poly):
    x, y = p
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def grass_of(x, y, z, nz):
    if nz < 0.86 and n2(x, y, 0.33, 2.0) > -0.35:
        return 'trawa_s'
    v = n2(x, y, 0.17, 0.4) + 0.35 * n2(x, y, 0.6, 1.0)
    # paler towards its rim, as the open hill is
    v -= 1.5 * smooth((min(math.hypot(x, y) - 41, 60 if y > -40 else abs(x - way_x(y)) * 1.6 - 11)) / 9)
    return 'trawa2' if v > 0.48 else 'trawa3' if v < -0.5 else 'trawa'


def hill():
    rr = random.Random(3)
    rim = outline()
    pts, edges = [], []

    def line(P, closed=False):
        k0 = len(pts)
        pts.extend(P)
        n = len(P)
        edges.extend((k0 + i, k0 + (i + 1) % n) for i in range(n if closed else n - 1))
    line(rim, True)
    for rad, n in ((16.0, 34), (17.2, 34), (19.2, 38), (20.4, 38)):
        P = []
        for i in range(n):
            a = math.tau * i / n + rad
            q = rad * (1 + 0.03 * math.sin(3 * a + 1) + 0.018 * math.sin(5 * a))
            P.append((BOWL[0] + q * math.cos(a), BOWL[1] + q * math.sin(a)))
        line(P, True)
    ys = [FOOT + 2.4 * i for i in range(33)]
    ys = [y for y in ys if y < -22.6]
    for s in (-1, 1):
        line([(way_x(y) + s * way_half(y), y) for y in ys])
    fixed = list(pts)
    st = 3.15
    for j in range(-45, 24):
        for i in range(-22, 23):
            x, y = (i + 0.5 * (j % 2)) * st + rr.uniform(-0.45, 0.45), j * st * 0.87 + rr.uniform(-0.45, 0.45)
            if math.hypot(x - BOWL[0], y - BOWL[1]) < 14.5 and (i + j) % 2:
                continue        # (the paved floor is level: fewer triangles under it)
            if inside((x, y), rim) and all((x - a) ** 2 + (y - b) ** 2 > 2.9 for a, b in fixed):
                pts.append((x, y))
    v, _, f, _, _, _ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-4)
    for t in f:
        c = (sum(v[i].x for i in t) / 3, sum(v[i].y for i in t) / 3)
        if not inside(c, rim):
            continue
        P = [Vector((v[i].x, v[i].y, ground(v[i].x, v[i].y))) for i in t]
        n = (P[1] - P[0]).cross(P[2] - P[0]).normalized()
        rb, _ = bowl_r(*c)
        if rb < 16.0:
            m = 'ziemia2' if n2(c[0], c[1], 0.3, 5) > -0.2 else 'ziemia'
        elif c[1] < -21 and abs(c[0] - way_x(c[1])) < way_half(c[1]) - 0.05 and math.hypot(*c) > 20:
            m = 'ziemia2' if n2(c[0], c[1], 0.45, 7) > 0.25 else 'ziemia'
        else:
            m = grass_of(c[0], c[1], P[0].z, abs(n.z))
        face(m, P, (0, 0, 1))


def ccw(poly):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return poly if a > 0 else poly[::-1]


def slab(m, poly, top, deep=0.5, inset=0.05):
    """a flagstone or a step: its top and its sides (the underside lies in the ground); poly counter-clockwise"""
    poly = ccw(poly)
    c = sum((Vector((x, y, 0)) for x, y in poly), Vector()) / len(poly)
    up, lo = [], []
    for x, y in poly:
        z = top(x, y)
        up.append(Vector((x + (c.x - x) * inset, y + (c.y - y) * inset, z)))
        lo.append(Vector((x, y, z - deep)))
    b = bm(m)
    U, D = [b.verts.new(p) for p in up], [b.verts.new(p) for p in lo]
    b.faces.new(U)
    n = len(U)
    for i in range(n):
        b.faces.new((D[i], D[(i + 1) % n], U[(i + 1) % n], U[i]))


def block(m, poly, top, deep, ch, green=None):
    """a hewn block with worn edges: chamfered round its top; `green`: moss on the top"""
    poly = ccw(poly)
    c = sum((Vector((x, y, 0)) for x, y in poly), Vector()) / len(poly)
    U, S_, D = [], [], []
    for x, y in poly:
        z = top(x, y)
        v = c - Vector((x, y, 0))
        v = v / max(v.length, 0.01)
        U.append(Vector((x + v.x * ch * 1.5, y + v.y * ch * 1.5, z)))
        S_.append(Vector((x, y, z - ch)))
        D.append(Vector((x, y, z - deep)))
    face(green or m, U)
    n = len(U)
    for i in range(n):
        j = (i + 1) % n
        face(m, (S_[i], S_[j], U[j], U[i]))
        face(m, (D[i], D[j], S_[j], S_[i]))


def flag(m, x, y, rx, ry, yaw, rr, top, n=5, deep=0.45):
    P = []
    for i in range(n):
        a = math.tau * (i + rr.uniform(-0.17, 0.17)) / n
        u, v = rx * math.cos(a) * rr.uniform(0.88, 1.08), ry * math.sin(a) * rr.uniform(0.88, 1.08)
        P.append((x + u * math.cos(yaw) - v * math.sin(yaw), y + u * math.sin(yaw) + v * math.cos(yaw)))
    slab(m, P, top, deep)


def floor():
    """The sunken middle's pavement: worn flags in rounds, one great spiral of dark stones in it, grass where it broke."""
    rr = random.Random(5)
    r = 0.0
    k = 0
    while r < 15.4:
        n = max(1, round(math.tau * r / 2.25))
        for i in range(n):
            a = math.tau * (i + 0.5 * (k % 2)) / n + 0.13 * k
            x, y = BOWL[0] + r * math.cos(a), BOWL[1] + r * math.sin(a)
            # the spiral: 2.4 turns from the middle out to the way in
            t = ((a + math.pi / 2) / math.tau) % 1.0
            on = any(abs(r - (1.0 + 5.9 * (t + j))) < 1.02 for j in range(3))
            if not on and (n2(x, y, 0.33, 4) > 0.42 - 0.25 * smooth((r - 11) / 4) or rr.random() < 0.10):
                continue
            z = FLOOR + rr.uniform(0.13, 0.2) + (0.04 if on else 0)
            flag('plyta_c' if on else rr.choice(('plyta', 'plyta2', 'plyta2')), x, y, 1.0, 1.12, a + math.pi / 2, rr, lambda *_: z, 6 if r < 3 else 5)
        r += 2.02
        k += 1
    # the two ledges round it: long worn blocks, some gone, some sunk
    for rad, z, seed in ((16.6, FOOT_1, 1), (19.8, FOOT_2, 2)):
        r2 = random.Random(seed)
        a_ = -math.pi / 2 + 0.31
        while a_ < 1.5 * math.pi - 0.34:
            w = r2.uniform(2.6, 5.6) / rad
            a0, a1 = a_, min(a_ + w, 1.5 * math.pi - 0.28)
            am = (a0 + a1) / 2
            a_ = a1 + r2.uniform(0.02, 0.07) / 2
            if a1 - a0 < 0.1 or r2.random() < 0.13:
                continue
            k_ = 1 + 0.03 * math.sin(3 * am + 1) + 0.018 * math.sin(5 * am)
            d, o, tw = r2.uniform(-0.20, 0.10), r2.uniform(-0.25, 0.2), r2.uniform(-0.25, 0.25)
            P = []
            for t, q in ((0.0, -0.45), (0.08, -0.85), (0.5, -1.02), (0.92, -0.85), (1.0, -0.4), (0.97, 0.8), (0.5, 0.95), (0.03, 0.8)):
                q2 = rad * k_ + o + tw * (t - 0.5) + q * r2.uniform(0.82, 1.08)
                a = a0 + (a1 - a0) * t
                P.append((BOWL[0] + q2 * math.cos(a), BOWL[1] + q2 * math.sin(a)))
            tx, ty = r2.uniform(-0.03, 0.03), r2.uniform(-0.03, 0.03)
            cx, cy = BOWL[0] + rad * k_ * math.cos(am), BOWL[1] + rad * k_ * math.sin(am)
            block(r2.choice(('plyta2', 'k_mid', 'k_mid', 'k_dark')), P, lambda x, y: z + d + tx * (x - cx) + ty * (y - cy), 1.5, 0.22,
                  'mech' if r2.random() < 0.3 else None)
            solid_box(cx, cy, 0.85, rad * math.sin((a1 - a0) / 2) * 0.96, z - 1.4, z + d, math.degrees(am) % 180)


FOOT_1, FOOT_2 = FLOOR + 0.72, FLOOR + 1.62


def stairs():
    """The way up: flights of worn steps two or three stones wide, flags and bare earth on the landings between them."""
    rr = random.Random(15)
    for y0, y1 in FLIGHTS:
        rise = way_z(y1) - way_z(y0)
        n = round(rise / 0.40)
        for i in range(0, n, 2):        # the drawn ground lies lower than the steps: every two of them carry
            u0, u1 = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * min(n, i + 2) / n
            c = (u0 + u1) / 2
            solid_box(way_x(c), c, 4.6, (u1 - u0) / 2, way_z(c) - 1.5, way_z(c) + 0.1)
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            dy = (y1 - y0) / n
            x0, yaw = way_x(y), math.atan2(way_x(y + 1) - way_x(y - 1), 2.0)
            w0, w1 = -4.7 + rr.uniform(-0.5, 0.5), 4.7 + rr.uniform(-0.5, 0.5)
            mid = rr.uniform(-2.2, 2.2)
            for a, b in ((w0, mid), (mid, w1)):
                L, m_ = b - a, (a + b) / 2
                f = lambda: rr.uniform(-0.14, 0.14)
                # worn blocks: rounded corners, a bowed front, trodden low in the way's middle
                q = [(a + 0.07, -dy * 0.30 + f()), (a + 0.10 * L + 0.15, -dy * 0.56 + f() * 0.5), (m_, -dy * 0.66 + f() * 0.5), (b - 0.10 * L - 0.15, -dy * 0.56 + f() * 0.5), (b - 0.07, -dy * 0.30 + f()),
                     (b - 0.09, dy * 0.40 + f()), (a + 0.09, dy * 0.40 + f())]
                P = [(x0 + u * math.cos(yaw) + v * math.sin(yaw), y - u * math.sin(yaw) + v * math.cos(yaw)) for u, v in q]
                z, tl = way_z(y + dy * 0.30) + 0.14 + rr.uniform(-0.05, 0.06), rr.uniform(-0.014, 0.014)
                slab(rr.choice(('plyta', 'plyta2', 'plyta2')), P, lambda px, py: z + tl * (px - x0) - 0.10 * math.exp(-((px - x0) / 1.8) ** 2), 0.95, 0.06)
    # the landings, and from the last step under the gate down to the floor
    for y0, y1, dens in ((FOOT + 1.5, -93.6, 0.6), (-78.6, -72.4, 0.75), (-58.6, -46.6, 0.68), (-33.0, -17.5, 0.8)):
        y = y0
        k = 0
        while y < y1:
            for u in (-3.6, -1.75, 0.0, 1.75, 3.6):
                if rr.random() < dens * (1 - 0.05 * u * u) + 0.1:
                    x, y_ = way_x(y) + u + (0.9 if k % 2 else 0) + rr.uniform(-0.15, 0.15), y + rr.uniform(-0.15, 0.15)
                    if bowl_r(x, y_)[0] < 21.3 and bowl_r(x, y_)[0] > 15.4:
                        continue        # (the ledges' blocks lie there)
                    flag(rr.choice(('plyta', 'plyta2', 'plyta2')), x, y_, 0.95, 0.95, rr.uniform(0, 1), rr, lambda px, py: ground(px, py) + 0.15, 5)
            y += 1.85
            k += 1


# ---------------------------------------------------------------- the wind's stones: solids in a stone's own frame, thinned to facets
def frame(x, y, yaw, sink=1.8, tilt=0.0, z=None):
    """the stone's frame: x along its breadth, y its back, z up; the origin `sink` under the ground"""
    g = ground(x, y) if z is None else z
    return mtx((x, y, g - sink), (0, 0, yaw)) @ Matrix.Rotation(tilt, 4, 'X')


def stone_fn(h, prof, seed, slope=0.0, ribs=0.12, freq=1.9, holes=(), pockets=(), chips=5, p=4.2, rough=0.2, crown=0.4):
    """prof: (height share, half breadth, half depth, bend x, bend y) from the foot up."""
    Z = [q[0] * h for q in prof]
    rr = random.Random(seed)
    cuts = []
    for _ in range(chips):
        a, el = rr.uniform(0, math.tau), rr.uniform(-0.18, crown)
        t = rr.uniform(0.3, 0.85)
        w, d = np.interp(t, [q[0] for q in prof], [q[1] for q in prof]), np.interp(t, [q[0] for q in prof], [q[2] for q in prof])
        c = (np.interp(t, [q[0] for q in prof], [q[3] for q in prof]), np.interp(t, [q[0] for q in prof], [q[4] for q in prof]), t * h)
        n = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)])
        cuts.append((n, float(n @ np.array(c)) + (abs(n[0]) * w + abs(n[1]) * d) * rr.uniform(0.80, 0.94)))

    def fn(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        w, d, bx, by = (np.interp(z, Z, [q[k] for q in prof]) for k in (1, 2, 3, 4))
        u, v = np.abs(x - bx) / w, np.abs(y - by) / d
        f = ((u ** p + v ** p) ** (1 / p) - 1) * np.minimum(w, d) * 0.92
        f = rz.smax(f, (z + slope * (x - bx) - h), 0.5)
        f = np.maximum(f, -z)
        for n, lim in cuts:
            f = rz.smax(f, P @ n - lim, 0.12)
        # the wind's work: ribs round the stone, stronger in bands
        band = np.clip(np.sin(z * 0.42 + seed * 1.7), 0, 1)
        f = f + ribs * (1.0 - np.abs(np.sin(z * freq * 0.5 + 0.35 * np.sin(x * 0.45 + seed)))) ** 2 * 2.4 * band
        f = f + rough * rz.noise(P, 0.3, seed) + 0.05 * rz.noise(P, 1.1, seed + 3)
        for cx, cz, rx, rzz in holes:
            fl = 1 + 0.22 * np.minimum((np.abs(y - by) / d) ** 2, 1.6)
            q = np.sqrt(((x - cx) / (rx * fl)) ** 2 + ((z - cz) / (rzz * fl)) ** 2)
            f = rz.smax(f, -(q - 1) * min(rx, rzz), 0.35)
        for cx, cz, rx, rzz, side, deep in pockets:
            yy = np.interp(cz, Z, [q[4] for q in prof]) + side * np.interp(cz, Z, [q[2] for q in prof])
            f = rz.smax(f, -rz.ball(P, (cx, yy, cz), (rx, deep, rzz)), 0.3)
        return f
    return fn


def paint(kind='stone', seed=0, base='k_mid', green=1.0, glow=(), foot=1.8, light=0.0):
    """material of a facet from where it is, how it lies and how deep it sits"""
    def f(w, n, tone, l, area=0.5, foot_moss=None):
        for gx, gy, gz, rx, ry, rzz in glow:
            if ((l[0] - gx) / rx) ** 2 + ((l[1] - gy) / ry) ** 2 + ((l[2] - gz) / rzz) ** 2 < 1:
                return 'runa'
        ns = float(rz.noise(np.array(w), 0.33, seed)) + 0.25 * float(rz.noise(np.array(w), 1.3, seed + 5))
        if n[2] + 0.30 * ns * green > 0.62 + 0.2 * (1 - green) and n[2] > 0.3:
            return 'mech2' if ns > 0.75 else 'mech'
        if foot_moss:
            return 'mech'
        for gx, gy, gz, rx, ry, rzz in glow:
            if ((l[0] - gx) / rx) ** 2 + ((l[1] - gy) / (ry * 3.2)) ** 2 + ((l[2] - gz) / rzz) ** 2 < 3.4:
                return 'k_rysa'
        if tone < 0.62 or n[2] < -0.45:
            return 'k_dark'
        if base != 'k_dark' and ns > 0.8 and area < 0.7:
            return 'porost'
        if tone > 1.2 + light or (base == 'k_light' and (ns > -0.45 or area > 1.6)):
            return 'k_light'
        if ns < -0.78 and area < 1.6:
            return 'k_dark' if base != 'k_dark' else 'k_mid'
        return base if base != 'k_light' else 'k_mid'
    return f


STONES = []      # (name, x, y, breadth) for the plants round them


def carve(fn, lo, hi, step, tris, M, col, solid=4.0, moss_to=None, cut=None, cols=1):
    """the solid `fn` as facets in the scene, each in the material col(...) picks; its collision as boxes by height
    (`solid` high each, `cols` side by side), in the plan frame of M"""
    S = rz.Shape(fn, lo, hi, step, tris)
    low = None
    if moss_to is not None:
        # moss climbs from the foot to a ragged line, cut into the facets
        W = np.array([tuple(M @ Vector(p)) for p in S.v])
        g = S.v[:, 2] - moss_to - 0.7 - 1.7 * rz.noise(W * np.array([1, 1, 0.2]), 0.55, 3) - 0.5 * rz.noise(W, 1.5, 4)
        S.v, S.f, low, _ = rz.split(S.v, S.f, g, 0.35)
        S.v, S.f = np.array(S.v), np.array(S.f)
    m, n, tone = S.tone(0.8)
    ab, ac = S.v[S.f[:, 1]] - S.v[S.f[:, 0]], S.v[S.f[:, 2]] - S.v[S.f[:, 0]]
    size = np.linalg.norm(np.cross(ab, ac), axis=1) / 2
    R3 = M.to_3x3()
    for i, t in enumerate(S.f):
        P = [M @ Vector(S.v[k]) for k in t]
        if cut and cut(P):
            continue
        w = M @ Vector(m[i])
        nn = (R3 @ Vector(n[i])).normalized()
        k = col(tuple(w), tuple(nn), float(tone[i]), tuple(m[i]), float(size[i]), low is not None and bool(low[i]))
        b = bm(k)
        b.faces.new([b.verts.new(p) for p in P])
    if solid:
        st = 0.55
        ax = [np.arange(lo[i], hi[i] + st, st) for i in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
        G = G[fn(G) < 0.05]
        A = np.array(M)
        Wd = G @ A[:3, :3].T + A[:3, 3]
        ex = A[:3, 0]
        yaw = math.atan2(ex[1], ex[0]) if math.hypot(ex[0], ex[1]) > 0.5 else math.atan2(A[1, 1], A[0, 1]) - math.pi / 2
        c, s = math.cos(yaw), math.sin(yaw)
        U = np.stack([Wd[:, 0] * c + Wd[:, 1] * s, -Wd[:, 0] * s + Wd[:, 1] * c, Wd[:, 2]], 1)
        z0, z1 = U[:, 2].min(), U[:, 2].max()
        k = max(1, round((z1 - z0) / solid))
        for i in range(k):
            a, b_ = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
            e = np.linspace(U[:, 0].min() - 0.01, U[:, 0].max() + 0.01, cols + 1)
            for e0, e1 in zip(e, e[1:]):
                Q = U[(U[:, 2] >= a - 0.01) & (U[:, 2] <= b_ + 0.01) & (U[:, 0] >= e0) & (U[:, 0] <= e1)]
                if len(Q) < 6:
                    continue
                (u0, v0), (u1, v1) = np.percentile(Q[:, :2], 3 if solid > 2 else 7, 0), np.percentile(Q[:, :2], 97 if solid > 2 else 93, 0)
                if cols > 1:        # (no gaps between them)
                    u0, u1 = Q[:, 0].min() - 0.15 * (e0 > e[0]), Q[:, 0].max() + 0.15 * (e1 < e[-1])
                cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
                solid_box(cu * c - cv * s, cu * s + cv * c, max(0.4, (u1 - u0) / 2 + 0.15), max(0.4, (v1 - v0) / 2 + 0.15), a, b_, math.degrees(yaw) % 180)
    return S


def bvh_of(S, M):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([M @ Vector(p) for p in S.v], [tuple(int(i) for i in t) for t in S.f])


def bvh_all(mats):
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for m in mats:
        b = bm(m)
        b.verts.index_update()
        k = len(V)
        V += [v.co.copy() for v in b.verts]
        F += [[k + v.index for v in f.verts] for f in b.faces]
    return BVHTree.FromPolygons(V, F)


def groove(tree, M, line, cx, cz, scale, side, wide=0.3, m='k_rysa', lift=0.07):
    """an old line cut in the stone's face (dark, no light): a strip laid on the rock, thin at its ends"""
    out = (M.to_3x3() @ Vector((0, side, 0))).normalized()
    P = [M @ Vector((cx + px * scale, 0, cz + pz * scale)) for px, pz in line]
    row = []
    n = len(P)
    for i, o in enumerate(P):
        d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        q = d.cross(out).normalized() * wide / 2 * (0.35 + 0.65 * math.sin(math.pi * min(1, max(0, (i + 0.7) / n))) ** 0.5)
        pr = []
        for e in (-1, 1):
            h = tree.ray_cast(o + q * e + out * 9, -out, 14)
            pr.append(h[0] + out * lift if h[0] is not None and h[1].dot(out) > 0.25 else None)
        row.append(pr if None not in pr else None)
    for A, B in zip(row, row[1:]):
        if A and B and (A[0] - B[0]).length < scale * 0.9 + 1.2 and abs((A[0] - B[0]).dot(out)) < 0.8:
            face(m, (A[0], A[1], B[1], B[0]), out)


def spiral(turns, n, ccw=1, tail=0.0):
    P = [((0.10 + 0.90 * i / n) * math.cos(ccw * turns * math.tau * i / n), (0.10 + 0.90 * i / n) * math.sin(ccw * turns * math.tau * i / n)) for i in range(n + 1)]
    if tail:
        x, z = P[-1]
        P += [(x + ccw * 0.0 + tail * 0.33 * k, z - 0.28 * math.sin(k * 1.1)) for k in range(1, 5)]
    return P


def wind(n=13, amp=0.12, waves=1.5):
    return [(-1 + 2 * i / (n - 1), amp * math.sin(i / (n - 1) * math.tau * waves)) for i in range(n)]


def deep(prof, h, cx, cz, side, dp, rx, rzz):
    """the glow at the bottom of a blind hollow: an ellipsoid in the stone's frame"""
    T = [q[0] for q in prof]
    yy = np.interp(cz / h, T, [q[4] for q in prof]) + side * np.interp(cz / h, T, [q[2] for q in prof])
    return (cx, yy - side * dp, cz, rx * 0.50, dp * 0.36, rzz * 0.50)


def put(name, x, y, yaw, h, prof, seed, tris, base='k_mid', holes=(), pockets=(), step=0.5, sink=1.8, green=1.0, slope=0.0, tilt=0.0, solid=4.5, **kw):
    M = frame(x, y, yaw, sink, tilt)
    fn = stone_fn(h, prof, seed, slope=slope, holes=holes, pockets=pockets, **kw)
    wx = max(abs(q[3]) + q[1] for q in prof) + 1.0
    y0, y1 = min(q[4] - q[2] for q in prof) - 1.0, max(q[4] + q[2] for q in prof) + 1.0
    glow = [deep(prof, h, a, b, s, d, rx, rq) for a, b, rx, rq, s, d in pockets]
    S = carve(fn, (-wx, y0, 0.0), (wx, y1, h + 1.6 + abs(slope) * wx), step, tris, M, paint(seed=seed, base=base, green=green, glow=glow, foot=sink), solid, moss_to=sink if h > 6 else None)
    STONES.append((name, x, y, prof[0][1]))
    for gx, gy, gz, *_ in glow:
        s = 1 if gy > 0 else -1
        if name in ('gateL', 'harp', 'blunt'):
            BLUE.append((tuple(round(c, 1) for c in M @ Vector((gx, gy + s * 2.2, gz))), 40, 9))
    return S, M


def lintel(M, L, hz, hy, seed, tris, base='k_mid', holes=(), sag=0.0, step=0.5, solid=4.0, green=1.0):
    """a stone lying on two others, along x of M, its underside at z 0"""
    rr = random.Random(seed)
    ends = [(rr.uniform(-0.25, 0.25), rr.uniform(-0.2, 0.35)) for _ in (0, 1)]

    def fn(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        t = np.clip(x / (L / 2), -1, 1)
        k = 1 - 0.20 * np.abs(t) ** 3
        zc = hz + sag * (1 - t * t) + 0.12 * np.sin(x * 0.55 + seed)
        q = np.stack([x, y / k, (z - zc) / k], -1)
        f = rz.slab(q, (L / 2, hy, hz), 0.55)
        f = rz.smax(f, (x + ends[0][0] * y + ends[0][1] * (z - hz)) - L / 2 + 0.3, 0.3)
        f = rz.smax(f, (-x + ends[1][0] * y + ends[1][1] * (z - hz)) - L / 2 + 0.3, 0.3)
        f = f + 0.14 * np.sin(z * 2.9 + 0.5 * np.sin(x * 0.4)) + 0.30 * rz.noise(P, 0.4, seed) + 0.1 * rz.noise(P, 1.0, seed + 2)
        for cx, cz, rx, rq in holes:
            fl = 1 + 0.2 * np.minimum((np.abs(y) / hy) ** 2, 1.5)
            q = np.sqrt(((x - cx) / (rx * fl)) ** 2 + ((z - cz) / (rq * fl)) ** 2)
            f = rz.smax(f, -(q - 1) * min(rx, rq), 0.3)
        return f
    return carve(fn, (-L / 2 - 1, -hy - 1, -0.8), (L / 2 + 1, hy + 1, 2 * hz + 1.4 + max(sag, 0)), step, tris, M, paint(seed=seed, base=base, green=green, foot=-9), solid)


def polar(deg, r, twist=0.0):
    """a place on the ring and its yaw: x along the ring, y outward"""
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a), a - math.pi / 2 + twist


def gate():
    hg = 18.6
    SL, ML = put('gateL', -GATE, -27.4, 0.10, hg, [(0, 3.4, 2.7, -0.3, 0), (0.25, 3.0, 2.4, -0.2, 0), (0.55, 3.0, 2.3, 0.1, 0.1), (0.85, 2.7, 2.2, 0.4, 0), (1, 2.7, 2.3, 0.5, 0)], 11, 460,
                 pockets=((0.2, 12.4, 1.15, 1.7, -1, 1.7),), chips=5, crown=0.0)
    SR, MR = put('gateR', GATE, -27.0, -0.08, hg - 0.2, [(0, 3.3, 2.8, 0.3, 0), (0.2, 3.2, 2.6, 0.2, 0), (0.5, 2.8, 2.3, 0, 0), (0.8, 2.8, 2.3, -0.4, 0), (1, 2.8, 2.3, -0.6, 0)], 12, 480, 'k_light',
                 holes=((-0.35, 13.2, 0.85, 1.35),), chips=5, crown=0.0)
    t = bvh_of(SL, ML)
    groove(t, ML, wind(13, 0.18), 0.1, 8.4, 2.0, -1)
    groove(t, ML, wind(13, 0.18), 0.1, 7.3, 1.8, -1)
    t = bvh_of(SR, MR)
    groove(t, MR, spiral(2.3, 26), -0.1, 7.9, 1.75, -1)
    z = ground(-GATE, -27.4) - 1.8 + hg - 0.95
    M = mtx((0.4, -27.2, z), (0.03, math.radians(0.9), 0.015))
    S = lintel(M, 30.5, 2.3, 2.6, 13, 560, holes=((-5.2, 2.4, 1.15, 0.72), (0.2, 2.75, 1.5, 0.85), (5.4, 2.35, 0.95, 0.62)), sag=0.25)
    t = bvh_of(S, M)
    for s in (-1, 1):
        groove(t, M, wind(17, 0.10, 2), -9.6, 2.6, 2.6, s)
        groove(t, M, wind(17, 0.10, 2), 9.6, 2.5, 2.6, s)
    BLUE.append(((-10.8, -31.0, 20.4), 40, 9))


def small_gate():
    """the Little Gate, the wind's pipes hanging in it"""
    x, y, yaw = polar(-37, 28.6, 0.25)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    h = 13.4
    a, b = Vector((x, y, 0)) - d * 4.1, Vector((x, y, 0)) + d * 4.1
    put('little1', a.x, a.y, yaw, h, [(0, 2.2, 1.9, 0, 0), (0.4, 1.9, 1.7, 0.1, 0), (0.8, 1.8, 1.6, 0.2, 0), (1, 1.8, 1.6, 0.2, 0)], 21, 250, 'k_dark', crown=0.0)
    put('little2', b.x, b.y, yaw + 0.15, h, [(0, 2.1, 2.0, 0, 0), (0.35, 2.0, 1.7, 0, 0), (0.7, 1.7, 1.6, -0.2, 0), (1, 1.8, 1.6, -0.2, 0)], 22, 260, holes=((-0.1, 8.6, 0.55, 0.95),), crown=0.0)
    z = max(ground(a.x, a.y), ground(b.x, b.y)) - 1.8 + h - 0.6
    M = mtx((x, y, z), (0, math.radians(-2.0), yaw))
    lintel(M, 13.0, 1.5, 1.9, 23, 280, 'k_dark')
    rr = random.Random(24)
    for i, L in enumerate((3.0, 4.2, 5.0, 3.8, 2.7)):
        u = -1.9 + 0.95 * i
        p = M @ Vector((u, 0.1, 0.25))
        q = p + Vector((0, 0, -1.3 - rr.uniform(0, 0.4)))
        tube('sznur', [p, q], (0.05, 0.05), 3)
        e = q + Vector((0.12 * L * 0.3, 0, -L))
        tube('drewno' if i % 2 else 'kosc', [q + Vector((0, 0, 0.1)), e], (0.27, 0.24), 6, i)
        n = 6
        face('mrok', [e + Vector((0.17 * math.cos(-t * math.tau / n), 0.17 * math.sin(-t * math.tau / n), -0.03)) for t in range(n)], (0, 0, -1))


def harp():
    """a broad stone cut through by the wind into five strings"""
    x, y, yaw = polar(-3, 28.0, 0.42)
    h = 21.0
    prof = [(0, 5.4, 2.4, 0, 0), (0.25, 5.0, 2.1, 0, 0), (0.55, 4.9, 1.9, 0.2, 0), (0.8, 4.6, 1.7, 0.5, 0), (1, 3.6, 1.5, 1.0, 0)]
    holes = [(-2.35, 10.4, 0.62, 3.2), (-0.72, 11.0, 0.60, 4.3), (0.95, 11.6, 0.62, 5.0), (2.65, 11.9, 0.60, 4.0)]
    S, M = put('harp', x, y, yaw, h, prof, 31, 760, 'k_light', holes=holes, slope=-0.42, step=0.4, chips=4, ribs=0.10)
    t = bvh_of(S, M)
    for s in (-1, 1):
        for k in range(3):
            groove(t, M, wind(15, 0.10 + 0.02 * k), 0.0, 5.3 - 0.85 * k, 3.1 - 0.3 * k, s)


def crest():
    """a stone bent over the circle like a breaking wave"""
    x, y, yaw = polar(29, 29.0, 0.0)
    h = 23.5
    prof = [(0, 4.6, 3.3, 0, 0.2), (0.2, 4.2, 2.8, 0, 0.5), (0.45, 3.9, 2.5, 0.1, 0.4), (0.65, 3.6, 2.3, 0.2, -0.7), (0.82, 3.2, 2.1, 0.2, -2.8), (0.93, 2.7, 2.1, 0.2, -4.9), (1, 1.9, 1.8, 0.2, -6.8)]
    S, M = put('crest', x, y, yaw, h, prof, 41, 620, holes=((0.2, 14.8, 0.95, 1.7),), chips=3, freq=2.0, ribs=0.22, crown=0.1)
    t = bvh_of(S, M)
    groove(t, M, spiral(2.4, 28), 0.0, 7.6, 2.0, -1, 0.34)


def squat():
    x, y, yaw = polar(57, 29.6, -0.2)
    prof = [(0, 4.3, 3.4, 0, 0), (0.3, 4.4, 3.3, 0, 0), (0.7, 3.9, 2.9, 0.1, 0), (1, 3.0, 2.2, 0.3, 0)]
    put('blunt', x, y, yaw, 13.4, prof, 51, 400, 'k_dark', pockets=((-1.2, 8.6, 1.1, 1.4, -1, 1.9), (1.5, 6.0, 0.85, 1.0, -1, 1.5)), slope=0.2, freq=2.8, ribs=0.2)


KING = (0.0, 25.6)


def twins():
    """the largest stone, split in two by the hawthorn"""
    x, y = KING
    hl, hr = 29.0, 34.0
    pl = [(0, 6.2, 4.2, -1.2, 0), (0.2, 5.7, 3.8, -1.0, 0), (0.45, 5.2, 3.5, -1.3, 0), (0.7, 4.6, 3.1, -1.9, 0), (0.88, 4.0, 2.8, -2.6, 0), (1, 3.2, 2.3, -3.1, 0)]
    pr = [(0, 6.4, 4.4, 1.2, 0), (0.2, 6.0, 4.0, 1.0, 0), (0.45, 5.4, 3.6, 1.4, 0), (0.7, 4.8, 3.2, 2.2, 0), (0.88, 4.0, 2.8, 3.1, 0), (1, 2.8, 2.2, 3.8, 0)]
    SL, ML = put('twinL', x - 6.9, y + 0.4, 0.10, hl, pl, 61, 640, holes=((-1.7, 20.2, 1.0, 1.9),), pockets=((-1.0, 11.2, 1.2, 1.7, -1, 2.0),), slope=-0.55, sink=2.2, chips=5, ribs=0.2, step=0.6, freq=1.6, crown=0.3)
    SR, MR = put('twinR', x + 7.0, y + 0.5, -0.08, hr, pr, 62, 760, 'k_light', holes=((2.3, 25.4, 1.35, 2.3), (0.6, 17.6, 0.8, 1.2)), slope=0.6, sink=2.2, chips=5, ribs=0.2, step=0.6, freq=1.6, crown=0.3)
    t = bvh_of(SR, MR)
    groove(t, MR, spiral(3.0, 34), 1.2, 10.6, 3.1, -1, 0.42)
    t = bvh_of(SL, ML)
    for k in range(3):
        groove(t, ML, wind(17, 0.10), -0.8, 7.6 - 0.95 * k, 3.4, -1, 0.32)


def flute():
    x, y, yaw = polar(126, 29.4, -0.25)
    h = 26.0
    prof = [(0, 3.5, 2.8, 0, 0), (0.2, 2.9, 2.4, -0.1, 0.1), (0.5, 2.6, 2.1, -0.5, 0.3), (0.8, 2.3, 1.9, -1.3, 0.7), (1, 1.7, 1.5, -2.0, 1.0)]
    put('flute', x, y, yaw, h, prof, 71, 580, 'k_mid', holes=((-0.25, 9.0, 0.62, 0.95), (-0.45, 12.6, 0.68, 1.05), (-0.8, 16.2, 0.72, 1.1), (-1.2, 19.9, 0.66, 1.0)), slope=0.8, step=0.42)


def den():
    """the Leaning Lintel: one end still on its stone, the other fallen to the ground; the lynx sleeps under it"""
    ux, uy, yaw = polar(154, 28.4, 0.0)
    h = 16.2
    put('leanU', ux, uy, yaw, h, [(0, 3.4, 2.9, 0, 0), (0.4, 3.0, 2.5, 0, 0), (0.8, 2.8, 2.3, 0.2, 0), (1, 2.7, 2.3, 0.2, 0)], 81, 320, 'k_dark', crown=0.0)
    top = Vector((ux, uy, ground(ux, uy) - 1.8 + h - 1.2))
    ex, ey, _ = polar(188, 28.6)
    foot = Vector((ex, ey, ground(ex, ey) - 1.0))
    d = foot - top
    L = d.length + 3.4
    mid = (top + foot) / 2
    X = d.normalized()
    Y = Vector((0, 0, 1)).cross(X).normalized()
    Z = X.cross(Y)
    M = Matrix((( X.x, Y.x, Z.x, mid.x), (X.y, Y.y, Z.y, mid.y), (X.z, Y.z, Z.z, mid.z), (0, 0, 0, 1)))
    S = lintel(M, L, 2.0, 2.5, 82, 480, holes=((-4.0, 2.0, 1.05, 0.62),), solid=2.2, step=0.5)
    t = bvh_of(S, M)
    # the stone it fell from
    sx, sy, sw = polar(191, 28.0)
    put('leanS', sx - 0.4, sy - 2.6, sw + 0.2, 7.4, [(0, 2.7, 2.3, 0, 0), (0.6, 2.4, 2.1, 0.1, 0), (1, 1.9, 1.7, 0.3, 0)], 83, 260, slope=0.7)
    # the hollow behind it: boulders bank up its back
    a = math.radians(171)
    for k, (r, da, s) in enumerate(((32.2, -0.10, (3.2, 2.6, 3.4)), (32.8, 0.06, (3.0, 2.4, 2.7)), (31.8, 0.19, (2.2, 2.0, 2.0)))):
        px, py = r * math.cos(a + da), r * math.sin(a + da)
        boulder(px, py, s, 840 + k, 150)
    # her bed of dry grass, tufts of fur, old bones licked clean
    bx, by = 28.2 * math.cos(a), 28.2 * math.sin(a)
    gz = ground(bx, by)
    rr = random.Random(85)
    n = 14
    rim = [(bx + 2.5 * k_ * math.cos(math.tau * i / n), by + 2.9 * k_ * math.sin(math.tau * i / n)) for i, k_ in ((i, rr.uniform(1.1, 1.35)) for i in range(n))]
    O = [Vector((px, py, ground(px, py) - 0.1)) for px, py in rim]
    I = [Vector((bx + (px - bx) * 0.8, by + (py - by) * 0.8, gz + 0.62 + rr.uniform(-0.12, 0.15))) for px, py in rim]
    C = [Vector((bx + (px - bx) * 0.45, by + (py - by) * 0.45, gz + 0.3)) for px, py in rim]
    for A, B in ((O, I), (I, C)):
        for i in range(n):
            j = (i + 1) % n
            face('slom' if (i + (A is O)) % 3 else 'zdzblo2', (A[i], A[j], B[j], B[i]), (0, 0, 1))
    face('slom', C, (0, 0, 1))
    for i in range(34):
        an = rr.uniform(0, math.tau)
        k_ = rr.uniform(0.5, 1.15)
        p = Vector((bx + 2.5 * k_ * math.cos(an), by + 2.9 * k_ * math.sin(an), gz + 0.6 - 0.25 * abs(k_ - 0.95)))
        q = p + Vector((math.cos(an + 0.8) * 1.2, math.sin(an + 0.8) * 1.2, rr.uniform(-0.1, 0.5)))
        s = Vector((0.07, 0.05, 0))
        for f in ((p - s, p + s, q), (q, p + s, p - s)):
            face('zdzblo2', f)
    ux2 = Vector((math.cos(a), math.sin(a), 0))
    for i, (o, L_) in enumerate(((5.0, 1.7), (5.7, 1.2))):
        c = Vector((bx, by, 0)) - ux2 * (o - 1.2) + Vector((0, 0.9 * i - 1.4, 0))
        c.z = ground(c.x, c.y) + 0.17
        e = Vector((math.cos(1 + i), math.sin(1 + i), 0)) * L_ / 2
        tube('kosc', [c - e * 1.1, c - e * 0.8, c + e * 0.8, c + e * 1.1], (0.2, 0.1, 0.1, 0.2), 5, i)
    # her claws' marks on the upright, towards the bed
    v = Vector((bx - ux, by - uy, 0)).normalized()
    q = Vector((-v.y, v.x, 0))
    Su = bvh_all(('k_dark', 'k_mid', 'mech'))
    for k in range(4):
        row = []
        for i in range(5):
            o = Vector((ux, uy, ground(ux, uy) + 5.6 - 0.62 * i)) + q * (0.42 * (k - 1.5) + 0.13 * i)
            h = Su.ray_cast(o + v * 4.2, -v, 6)
            if h[0] is None:
                break
            w = 0.10 * math.sin(math.pi * (i + 0.4) / 5)
            row.append((h[0] + v * 0.06 - q * w, h[0] + v * 0.06 + q * w))
        for A, B in zip(row, row[1:]):
            face('mrok', (A[0], A[1], B[1], B[0]), v)
    return bx, by


def boulder(x, y, s, seed, tris=160, base='k_mid', solid=True):
    def fn(P):
        f = rz.ball(P, (0, 0, 0), s)
        for k in range(5):
            r2 = random.Random(seed * 9 + k)
            n = np.array([r2.uniform(-1, 1), r2.uniform(-1, 1), r2.uniform(-0.1, 1)])
            n /= np.linalg.norm(n)
            f = rz.smax(f, P @ n - 0.72 * float(np.sqrt(((n * np.array(s)) ** 2).sum())), 0.15)
        return f + 0.22 * rz.noise(P, 0.6, seed)
    M = mtx((x, y, ground(x, y) + s[2] * 0.25), (0, 0, seed * 0.7))
    lo, hi = tuple(-v - 0.6 for v in s), tuple(v + 0.6 for v in s)
    carve(fn, lo, hi, max(0.3, min(s) / 5), tris, M, paint(seed=seed, base=base, foot=-s[2] * 0.25), 3.0 if solid else None,
          cut=lambda P: all(p.z < ground(p.x, p.y) - 0.5 for p in P))


def fallen():
    """the Fallen One: its stump on the ring, the stone in three pieces down the hill's side"""
    deg = 212
    x, y, yaw = polar(deg, 28.4)
    put('stump', x, y, yaw, 7.6, [(0, 3.1, 2.4, 0, 0), (0.5, 2.8, 2.2, 0, 0), (1, 2.5, 2.0, 0, 0)], 91, 240, slope=0.55)
    a = math.radians(deg - 9)
    d = Vector((math.cos(a), math.sin(a), 0))
    for k, (r0, L, w, t, tw) in enumerate(((33.4, 7.0, 2.8, 2.1, 0.05), (41.2, 6.4, 2.6, 2.0, -0.22), (48.2, 4.6, 1.9, 1.7, 0.4))):
        dk = Matrix.Rotation(tw, 3, 'Z') @ d
        p0, p1 = d * r0, d * r0 + dk * L
        z0, z1 = ground(p0.x, p0.y), ground(p1.x, p1.y)
        Zx = Vector((dk.x, dk.y, (z1 - z0) / L)).normalized()
        X = Vector((-dk.y, dk.x, 0)).normalized()
        Y = Zx.cross(X)
        o = Vector((p0.x, p0.y, z0 + t * 0.45))
        M = Matrix(((X.x, Y.x, Zx.x, o.x), (X.y, Y.y, Zx.y, o.y), (X.z, Y.z, Zx.z, o.z), (0, 0, 0, 1)))
        prof = [(0, w * 0.95, t, 0, 0), (0.5, w, t * 0.95, 0, 0), (1, w * (0.85 if k < 2 else 0.6), t * 0.85, 0, 0)]
        fn = stone_fn(L, prof, 92 + k, slope=(0.3, -0.3, 0.4)[k], ribs=0.16, holes=((0.2, 3.6, 0.8, 1.0),) if k == 1 else ())
        carve(fn, (-w - 1, -t - 1, 0), (w + 1, t + 1, L + 2), 0.45, (230, 220, 150)[k], M, paint(seed=92 + k, foot=-20), 1.3)


# ---------------------------------------------------------------- the hawthorn
def bark(seed):
    def f(w, n, tone, l, *_):
        ns = float(rz.noise(np.array(w) * np.array([1, 1, 0.35]), 0.9, seed))
        if n[2] > 0.62 and ns > 0.1 and w[2] < 26:
            return 'mech'
        return 'kora2' if tone > 1.06 or ns > 0.55 else 'kora'
    return f


def hawthorn():
    rr = random.Random(9)
    X, Y = KING
    g0 = TOP
    # the trunk: two legs over a dark hollow, twisted into one between the Twins, roots poured down to the offering stone
    legs = [[(-2.7, Y - 4.4, g0 - 0.8), (-2.3, Y - 3.2, g0 + 3.2), (-0.9, Y - 2.2, g0 + 8.5), (0.9, Y - 1.6, g0 + 14), (-0.8, Y - 1.2, g0 + 19), (-3.4, Y - 0.6, g0 + 24.5), (-4.2, Y, g0 + 30)],
            [(2.8, Y - 4.2, g0 - 0.8), (2.4, Y - 3.0, g0 + 3.4), (1.2, Y - 2.4, g0 + 8.5), (-0.9, Y - 1.8, g0 + 14), (1.6, Y - 1.4, g0 + 19), (3.6, Y - 1.0, g0 + 25), (3.0, Y - 0.2, g0 + 31)]]
    lr = [(1.9, 1.6, 1.9, 1.75, 1.5, 1.35, 1.0), (1.8, 1.6, 1.85, 1.8, 1.55, 1.4, 1.0)]
    roots = [([(-2.6, Y - 3.4), (-5.4, Y - 6.2), (-7.6, Y - 9.8), (-9.4, Y - 13.4)], 1.05), ([(2.7, Y - 3.2), (5.6, Y - 6.0), (7.4, Y - 9.4), (10.0, Y - 12.6)], 1.05),
             ([(-3.0, Y - 3.0), (-6.4, Y - 4.4), (-10.4, Y - 4.8), (-13.4, Y - 6.6)], 0.9), ([(3.2, Y - 3.0), (7.0, Y - 4.2), (11.0, Y - 4.4), (13.8, Y - 6.4)], 0.9),
             ([(-1.6, Y - 3.4), (-3.2, Y - 5.8), (-4.0, Y - 8.2)], 0.8), ([(1.7, Y - 3.4), (3.6, Y - 6.2), (4.2, Y - 8.4)], 0.8)]
    R3 = []
    for P, r in roots:
        n = len(P)
        R3.append(([(x, y, max(ground(x, y), ledge(x, y)) + (1.6 * (1 - i / (n - 1)) ** 2 + 0.25 if i < n - 1 else -0.35)) for i, (x, y) in enumerate(P)], [r * (1.15 - 0.72 * i / (n - 1)) for i in range(n)]))

    # and the wood that grips the stones: arms laid across their faces
    for sg, pts, r in ((-1, [(1.6, -3.0, 5.6), (4.2, -4.0, 5.2), (7.4, -4.25, 3.4), (10.6, -4.4, 1.2), (12.6, -5.0, -0.5)], 0.95),
                       (-1, [(0.4, -2.2, 14.6), (3.2, -3.2, 15.8), (6.0, -3.5, 16.0), (8.3, -3.1, 17.4), (8.9, -0.6, 18.3), (8.7, 1.8, 18.2)], 0.85),   # (in through the stone's eye)
                       (-1, [(5.4, -3.6, 16.0), (6.6, -3.7, 13.2), (6.0, -3.9, 10.6), (7.4, -4.0, 8.2)], 0.5),
                       (1, [(0.8, -2.6, 9.4), (3.6, -3.7, 9.2), (5.0, -4.0, 6.4), (4.8, -4.3, 3.0), (6.4, -5.0, -0.4)], 0.95),
                       (1, [(0.8, -1.9, 18.2), (4.0, -3.1, 19.6), (7.6, -3.4, 21.0), (11.0, -3.0, 20.0), (12.6, -2.2, 17.0)], 0.75)):
        n = len(pts)
        R3.append(([(sg * a, Y + 0.4 + b, g0 + c) for a, b, c in pts], [r * (1.1 - 0.7 * i / (n - 1)) for i in range(n)]))

    def fn(P):
        f = rz.smin(rz.chain(P, legs[0], lr[0], 0.5), rz.chain(P, legs[1], lr[1], 0.5), 0.7)
        f = rz.smin(f, rz.cone(P, (1.3, Y - 2.0, g0 + 9), (-1.5, Y - 1.4, g0 + 22), 2.3, 1.7), 0.8)
        for p, r in R3:
            f = rz.smin(f, rz.chain(P, p, r, 0.3), 0.7)
        a = np.arctan2(P[..., 1] - Y, P[..., 0])
        return f + 0.16 * np.sin(5 * a + P[..., 2] * 0.55) * (P[..., 2] > g0 + 1) + 0.12 * rz.noise(P, 0.8, 4)
    carve(fn, (-15, Y - 15, FLOOR - 1), (15, Y + 3.5, g0 + 32), 0.42, 1950, Matrix(), bark(3), None)
    solid_cyl(0, Y - 0.6, 3.2, g0 - 1, g0 + 26)
    for s in (-1, 1):
        solid_box(s * 2.7, Y - 3.0, 1.3, 1.6, g0 - 1, g0 + 6)
        solid_cyl(s * 2.1, Y - 3.5, 1.75, g0 - 1, g0 + 9)
    for P, r in R3[:len(roots)]:        # the roots poured over the floor: a box along each stretch as high as it stands
        for i, (a, b) in enumerate(zip(P, P[1:])):
            for t0, t1 in ((0, 0.5), (0.5, 1)):
                p, q = Vector(a).lerp(Vector(b), t0), Vector(a).lerp(Vector(b), t1)
                w = r[i] + (r[i + 1] - r[i]) * (t0 + t1) / 2
                c = (p + q) / 2
                if c.z + w * 0.8 > ground(c.x, c.y) + 0.5:
                    solid_box(c.x, c.y, (q - p).xy.length / 2 + 0.15, w * 1.05, ground(c.x, c.y) - 1, c.z + w * 0.85, math.degrees(math.atan2(q.y - p.y, q.x - p.x)) % 180)
    # the whispering hollow between its roots: dark rock, the cold light far in
    hull('mrok', [(x, y, z) for x in (-2.6, 2.6) for y in (Y - 1.4, Y + 1.5) for z in (g0 - 1, g0 + 6.8)])
    P = [(0.75, 0.9), (0.5, 1.9), (0.1, 2.7), (-0.35, 2.3), (-0.75, 1.4), (-0.35, 0.8)]
    face('runa', [(x, Y - 1.47, g0 + 0.5 + z) for x, z in P], (0, -1, 0))
    BLUE.append(((0.0, Y - 4.4, g0 + 2.6), 120, 14))
    # the boughs, drawn out by the west wind
    ends = []
    T = [Vector(legs[1][-1]), Vector(legs[0][-1]), Vector((0.6, Y - 1.2, g0 + 23))]
    for k, (src, a, l, up) in enumerate(((0, 0.05, 15.5, 1.8), (0, -0.75, 12.0, 0.6), (0, 0.85, 11.5, 2.0), (1, 2.75, 12.5, 0.8), (1, -2.35, 11.0, 0.2), (1, 1.75, 8.0, 3.6), (2, -0.95, 12.5, 7.4), (2, -2.3, 11.5, 6.4))):
        s0 = T[src]
        d = Vector((math.cos(a), math.sin(a) * 0.8, 0))
        q = Vector((-d.y, d.x, 0)) * (1 if k % 2 else -1)
        P = [s0 - Vector((0, 0, 0.6)), s0 + d * l * 0.33 + q * 0.9 + Vector((0, 0, up * 0.5)), s0 + d * l * 0.7 - q * 0.6 + Vector((0, 0, up * 0.75)), s0 + d * l + Vector((0.6, 0, up))]
        tube('kora', P, (1.0, 0.72, 0.48, 0.2), 6, 40 + k)
        ends.append(P[3])
        ends.append(P[2])
    # the crown: flat drifts of leaves one over another, the blossom lying on them like snow
    pads = []
    for i, e in enumerate(ends):
        s = 1.0 if i % 2 == 0 else 0.72
        pads.append(((e.x + 0.8, e.y, e.z + 0.9 * s), (6.4 * s * rr.uniform(0.9, 1.12), 5.4 * s * rr.uniform(0.9, 1.1), 2.7 * s * rr.uniform(0.9, 1.15))))
    pads += [((-0.2, Y - 1.0, g0 + 34.0), (7.0, 6.4, 2.8)), ((1.8, Y, g0 + 36.5), (7.2, 5.6, 2.7)), ((-3.4, Y + 0.6, g0 + 34.4), (5.6, 5.0, 2.3)), ((7.6, Y + 0.8, g0 + 34.8), (6.0, 4.8, 2.2)), ((3.6, Y - 0.5, g0 + 39.0), (4.6, 3.8, 2.0))]

    def leaves(P):
        f = None
        for c, r in pads:
            z = P[..., 2] - c[2]
            q = np.stack([P[..., 0] - c[0], P[..., 1] - c[1], np.where(z < 0, z * 1.45, z)], -1)
            g = rz.ball(q, (0, 0, 0), r)
            f = g if f is None else rz.smin(f, g, 0.5)
        return f + 0.42 * rz.noise(P, 0.85, 6) + 0.2 * rz.noise(P, 2.0, 8)
    lo = [min(c[i] - r[i] for c, r in pads) - 1 for i in range(3)]
    hi = [max(c[i] + r[i] for c, r in pads) + 1 for i in range(3)]

    def leaf(w, n, tone, l, *_):
        ns = float(rz.noise(np.array(w), 0.5, 2)) + 0.55 * float(rz.noise(np.array(w), 1.4, 7))
        if ns + 0.12 * n[2] > 0.14:
            return 'kwiat_r' if ns > 1.0 else 'kwiat_b'
        return 'glog2' if n[2] > 0.15 and ns > -0.5 else 'glog'
    carve(leaves, lo, hi, 0.68, 2350, Matrix(), leaf, None)


# ---------------------------------------------------------------- the offering stone
ALTAR = (0.0, 12.6)


def ledge(x, y):
    """the top of the ledges' blocks, for what lies over them"""
    rb, _ = bowl_r(x, y)
    return FOOT_1 if 15.6 < rb < 17.5 else FOOT_2 if 18.8 < rb < 20.7 else 0.0


def candle(x, y, z, h=0.7):
    cyl('wosk', (x, y, z - 0.05), 0.17, h + 0.05, 6)
    cyl('ogien', (x, y, z + h), 0.09, 0.32, 4, 0.0)


def lantern(c, size=1.0, light=True):
    x, y, z = c
    s = size
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    if light:
        LIGHTS.append(((round(x, 1), round(y, 1), round(z, 1)), 18))


def offering():
    x, y = ALTAR
    top = 3.0

    def fn(P):
        f = rz.slab(P - np.array([0, 0, 0.6]), (6.6, 3.0, top - 0.6), 0.9)
        a = np.arctan2(P[..., 1] * 2, P[..., 0])
        f = f + 0.30 * np.sin(3 * a + 1) + 0.22 * np.sin(P[..., 2] * 3.2 + 0.4 * np.sin(P[..., 0])) + 0.18 * rz.noise(P, 0.6, 3)
        f = rz.smax(f, P[..., 2] - top + 0.04 * P[..., 0], 0.12)
        f = rz.smax(f, -rz.ball(P, (3.7, -0.2, top + 0.1), (1.5, 1.35, 0.95)), 0.12)      # the bowl for the rain
        f = rz.smax(f, -rz.ball(P, (-5.0, 0.9, top + 0.1), (0.7, 0.7, 0.55)), 0.1)
        return f
    M = mtx((x, y, FLOOR - 0.2), (0, 0, 0.03))

    def col(w, n, tone, l, *_):
        ns = float(rz.noise(np.array(w), 0.8, 5))
        if (l[0] - 3.7) ** 2 / 2.4 + (l[1] + 0.2) ** 2 / 2.0 < 0.62 and n[2] > 0.3 and l[2] < top - 0.12:
            return 'woda'
        if n[2] > 0.6 and abs(l[0]) > 4.6 + ns and ns > -0.1:
            return 'mech'
        if l[2] < 0.9 + 0.5 * ns:
            return 'mech' if ns > 0.2 else 'k_dark'
        return 'k_light' if n[2] > 0.75 else 'k_dark' if tone < 0.7 else 'k_light' if n[2] > 0.5 or ns > 0.1 else 'k_mid'
    S = carve(fn, (-8, -4.4, 0), (8, 4.4, 4), 0.36, 620, M, col, None)
    solid_box(x, y, 6.7, 3.0, FLOOR - 1, FLOOR + top - 0.2, 1.7)
    # a spiral cut in its top
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons([M @ Vector(p) for p in S.v], [tuple(int(i) for i in q) for q in S.f])
    P = [(x - 1.6 + 1.7 * a, y + 1.7 * b) for a, b in spiral(2.6, 90)]
    row = []
    for i, (px, py) in enumerate(P):
        d = Vector((P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0], P[min(i + 1, len(P) - 1)][1] - P[max(i - 1, 0)][1], 0)).normalized()
        q = Vector((-d.y, d.x, 0)) * 0.12
        row.append([t.ray_cast(Vector((px, py, 40)) + q * e, Vector((0, 0, -1)), 60)[0] + Vector((0, 0, 0.09)) for e in (-1, 1)])
    for A, B in zip(row, row[1:]):
        face('k_rysa', (A[0], A[1], B[1], B[0]), (0, 0, 1))
    z = FLOOR + top - 0.28
    for u, v, h in ((-4.0, -1.3, 0.9), (-3.5, -1.8, 0.55), (-4.5, -0.6, 0.65), (1.2, 1.7, 0.8), (0.6, 2.0, 0.5)):
        candle(x + u, y + v, z, h)
    LIGHTS.append(((x - 3.8, y - 1.6, z + 1.6), 9))
    # a sprig of blossom and a bundle of dry grass
    for k in range(6):
        a = 0.4 + 0.12 * k
        rock('glog2' if k % 2 else 'kwiat_b', (x + 0.5 + 0.38 * k, y - 1.7 + 0.1 * math.sin(k * 2), z + 0.16), (0.3, 0.24, 0.2), 2000 + k, 6)
    for s, yy in ((-1, 9.4), (1, 9.8)):
        lx, ly = s * 8.6, yy
        rock('k_dark', (lx, ly, FLOOR + 0.25), (0.95, 0.85, 0.7), 2100 + s, 9, 0.4)
        lantern((lx, ly, FLOOR + 0.9 + 0.62), 0.9)
        solid_cyl(lx, ly, 0.9, FLOOR - 0.5, FLOOR + 2.2)


# ---------------------------------------------------------------- the Stone Lynx
def lynx_fn(P, broken=False):
    """seated, looking down the way (-Y); 9.4 high with the ears' tufts"""
    c, b_ = rz.cone, rz.ball
    x = np.abs(P[..., 0])
    Q = np.stack([x, P[..., 1], P[..., 2]], -1)       # (both sides alike)
    f = c(P, (0, 1.5, 1.7), (0, -0.5, 5.0), 1.95, 1.45)
    f = rz.smin(f, b_(Q, (1.35, 1.3, 1.45), (1.15, 1.9, 1.5)), 0.4)                      # haunches
    f = rz.smin(f, rz.chain(Q, [(0.85, -0.9, 4.6), (0.95, -1.75, 2.4), (0.95, -1.8, 0.5)], (0.85, 0.62, 0.55), 0.2), 0.35)
    f = rz.smin(f, b_(Q, (0.95, -2.25, 0.35), (0.62, 0.95, 0.42)), 0.2)                  # paws
    f = rz.smin(f, b_(Q, (1.75, -0.6, 0.35), (0.6, 1.0, 0.42)), 0.2)
    f = rz.smin(f, c(P, (0, 2.9, 1.3), (0.3, 4.0, 2.0), 0.75, 0.6), 0.3)                 # the short tail
    if not broken:
        f = rz.smin(f, c(P, (0, -0.7, 5.2), (0, -1.2, 6.6), 1.35, 1.15), 0.4)
        f = rz.smin(f, lynx_head(P - np.array([0, -1.45, 7.1])), 0.35)
    else:
        f = rz.smax(f, P[..., 2] - 5.3 - 0.45 * P[..., 0] + 0.10 * P[..., 1], 0.15)
    return f + 0.02 * np.sin(P[..., 2] * 4.0) + 0.07 * rz.noise(P, 0.9, 2)


def lynx_head(P):
    c, b_ = rz.cone, rz.ball
    Q = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1)
    f = b_(P, (0, 0, 0), (1.35, 1.25, 1.2))
    f = rz.smin(f, b_(P, (0, -1.15, -0.35), (0.72, 0.7, 0.55)), 0.3)                     # muzzle
    f = rz.smin(f, c(Q, (0.95, -0.1, -0.35), (1.75, 0.15, -1.15), 0.75, 0.14), 0.25)     # the ruff's points
    f = rz.smin(f, c(Q, (0.72, 0.1, 0.85), (1.18, 0.2, 1.85), 0.62, 0.12), 0.15)           # ears
    f = np.minimum(f, c(Q, (1.18, 0.2, 1.75), (1.34, 0.26, 2.4), 0.17, 0.09))               # and their tufts
    f = rz.smax(f, -b_(Q, (0.58, -1.12, 0.22), (0.34, 0.42, 0.20)), 0.08)                # eyes
    return rz.smin(f, c(Q, (0.2, -1.2, 0.62), (0.98, -0.72, 0.72), 0.14, 0.16), 0.1)     # brows


EYE = {5: (-2.2, 7.32), 6: (-99, 0), 7: (-0.75, 0.22)}


def lynx_paint(seed):
    base = paint(seed=seed, base='k_mid', green=0.5, foot=-3)

    def f(w, n, tone, l, *_):
        if (abs(l[0]) - 0.66) ** 2 + ((l[2] - EYE[seed][1]) * 1.5) ** 2 < 0.055 and l[1] < EYE[seed][0]:
            return 'mrok'
        return base(w, n, tone, l, 9.0)
    return f


def lynxes():
    y = -98.0
    for s in (-1, 1):
        x = way_x(y) + s * 10.4
        z = ground(x, y)
        yaw = s * 0.30
        # the plinth: a low worn boulder
        M = mtx((x, y, z - 1.0), (0, 0, yaw))
        carve(lambda P: rz.slab(P - np.array([0, 0.4, 0.9]), (3.3, 4.1, 1.55), 0.6) + 0.22 * rz.noise(P, 0.6, 7 + s) + 0.1 * np.sin(P[..., 2] * 4), (-4.4, -4.8, 0), (4.4, 5.6, 3.4), 0.42, 170, M,
              paint(seed=110 + s, base='k_dark', foot=1.0), 3.5)
        k = 1.12
        M = mtx((x, y, z + 1.2), (0, 0, yaw)) @ Matrix.Scale(k, 4)
        if s < 0:
            carve(lynx_fn, (-3.4, -3.8, -0.1), (3.4, 5.0, 10.6), 0.2, 1400, M, lynx_paint(5), 3.5)
        else:
            carve(lambda P: lynx_fn(P, True), (-3.4, -3.8, -0.1), (3.4, 5.0, 7.6), 0.24, 480, M, lynx_paint(6), 3.5)
            hx, hy = way_x(-90.0) + 7.6, -91.8
            M = mtx((hx, hy, ground(hx, hy) + 0.95), (0, 0, -0.75)) @ Matrix.Rotation(1.05, 4, 'Y') @ Matrix.Scale(1.2, 4)
            carve(lynx_head, (-2.6, -2.3, -2.0), (2.6, 1.9, 3.4), 0.2, 520, M, lynx_paint(7), None, cut=lambda P: all(p.z < ground(p.x, p.y) - 0.35 for p in P))
            solid_cyl(hx, hy, 1.5, ground(hx, hy) - 0.5, ground(hx, hy) + 1.9)


# ---------------------------------------------------------------- the way's stones, the hill's rocks
def way_stones():
    spec = [  # y, side, height, half breadth, half depth, lean x, kind
        (-86.0, -1, 7.2, 1.5, 1.1, -0.5, 0), (-85.0, 1, 8.8, 1.3, 1.2, 0.5, 1),
        (-74.5, -1, 9.6, 1.7, 1.2, 0.4, 2), (-73.5, 1, 6.4, 1.8, 1.4, 0.0, 0),
        (-62.0, 1, 10.4, 1.6, 1.3, -0.6, 1), (-51.5, -1, 11.4, 1.6, 1.3, 0.5, 0), (-50.0, 1, 8.2, 1.9, 1.2, 0.3, 2),
        (-39.5, -1, 7.8, 1.7, 1.4, -0.3, 0), (-39.5, 1, 12.6, 1.7, 1.3, -0.4, 1)]
    for k, (y, s, h, w, d, lean, kind) in enumerate(spec):
        x = way_x(y) + s * 9.7
        prof = [(0, w * 1.12, d * 1.1, 0, 0), (0.35, w * (0.85 if kind else 1.0), d * 0.95, lean * 0.2, 0), (0.7, w * (1.0 if kind == 2 else 0.85), d * 0.9, lean * 0.6, 0), (1, w * 0.6, d * 0.7, lean, 0)]
        holes = ((lean * 0.6, h * 0.70, w * 0.42, w * 0.6),) if kind == 2 else ((lean * 0.5, h * 0.66, w * 0.3, w * 0.42), (lean * 0.35, h * 0.47, w * 0.27, w * 0.36)) if kind == 1 else ()
        S, M = put('way%d' % k, x, y, -s * 0.35, h, prof, 200 + k, 190 if holes else 130, ('k_mid', 'k_dark', 'k_light')[k % 3], holes=holes, sink=1.3, slope=0.4 * (-1) ** k, step=0.36, solid=5.0, chips=3, ribs=0.10, rough=0.2)
        if kind == 0:
            t = bvh_of(S, M)
            if k % 2:
                groove(t, M, spiral(2.0, 20), lean * 0.3, h * 0.55, w * 0.62, -1, 0.22)
            else:
                for j in range(2):
                    groove(t, M, wind(11, 0.2), lean * 0.3, h * 0.55 - 0.7 * j, w * 0.75, -1, 0.22)
    # one of the pair lies in the grass
    y = -61.5
    x = way_x(y) - 10.6
    dz = ground(x - 1.0, y + 3) - ground(x + 1.0, y - 3)
    M = mtx((x + 1.2, y - 3.6, ground(x + 1.2, y - 3.6) + 0.55), (0, 0, 0.3)) @ Matrix.Rotation(-math.pi / 2 + math.atan2(dz, 6.3), 4, 'X')
    carve(stone_fn(7.6, [(0, 1.7, 1.2, 0, 0), (0.5, 1.6, 1.1, 0, 0), (1, 1.0, 0.9, 0, 0)], 215, slope=0.5, rough=0.2), (-2.6, -2.2, 0), (2.6, 2.2, 9), 0.36, 150, M, paint(seed=215, foot=-20), 2.4)
    for k, (y, s) in enumerate(((-104.5, 1), (-79.0, -1), (-67.5, 1), (-56.5, -1), (-45.0, 1), (-32.6, -1))):
        x = way_x(y) + s * (6.6 if y < -34 else 7.0)
        z = ground(x, y)
        rr = random.Random(500 + k)
        pts = []
        for t, q in ((0, 1.15), (0.3, 1.0), (0.9, 0.86), (1.0, 0.74)):
            for i in range(6):
                a = i * math.tau / 6
                pts.append((0.92 * q * math.cos(a) * rr.uniform(0.92, 1.06), 0.8 * q * math.sin(a) * rr.uniform(0.92, 1.06), 2.9 * t))
        hull('k_dark', pts, mtx((x, y, z - 0.6), (rr.uniform(-0.04, 0.04), rr.uniform(-0.04, 0.04), rr.uniform(-0.4, 0.4))))
        lantern((x, y, z + 2.3 + 0.56), 0.82)
        solid_cyl(x, y, 0.95, z - 0.5, z + 3.4)
    # kerb stones sunk in the verges
    rr = random.Random(8)
    y = FOOT + 2.0
    k = 0
    while y < -34:
        for s in (-1, 1):
            if rr.random() < 0.42:
                x = way_x(y) + s * (5.3 + rr.uniform(-0.2, 0.6))
                r = rr.uniform(0.35, 0.8)
                rock(rr.choice(('k_mid', 'k_dark', 'plyta2')), (x, y, ground(x, y) + 0.05), (r * 1.3, r, r * 0.75), 1600 + k, 8, 0.25)
            k += 1
        y += 2.3


OUTCROPS = [  # degrees, r, breadth, depth, height, a hollow under it
    (-16, 41.5, 6.8, 4.4, 8.6, True), (14, 44.5, 5.0, 3.6, 6.0, False), (47, 42.0, 6.4, 4.2, 8.0, True), (78, 43.5, 7.4, 4.2, 9.4, False),
    (108, 42.5, 6.6, 4.4, 7.8, True), (142, 43.0, 5.6, 4.0, 7.0, False), (176, 43.5, 6.0, 4.0, 7.6, True)]


def outcrops():
    """the hill's bones: ledges of rock breaking out of its sides, hollows worn under them"""
    for k, (deg, r, w, d, h, hollow) in enumerate(OUTCROPS):
        a = math.radians(deg)
        x, y = r * math.cos(a), r * math.sin(a)
        g = ground(x, y)
        low = ground((r + d) * math.cos(a), (r + d) * math.sin(a))
        rr = random.Random(700 + k)
        z0 = min(g, low) - 1.2
        cuts = []
        for j in range(5):
            nn = np.array([rr.uniform(-1, 1), rr.uniform(-0.3, 1), rr.uniform(0.0, 0.8)])
            nn /= np.linalg.norm(nn)
            cuts.append((nn, float(abs(nn[0]) * w + abs(nn[1]) * d + nn[2] * h) * rr.uniform(0.66, 0.78)))
        T = [(rr.uniform(-0.8, 0.8), 0.0, w, d, h * 0.36), (rr.choice((-1, 1)) * rr.uniform(1.4, 2.6), -0.9, w * 0.66, d * 0.85, h * rr.uniform(0.58, 0.74)), (rr.choice((-1, 1)) * rr.uniform(1.8, 3.2), -1.7, w * 0.42, d * 0.62, h)]

        def fn(P):
            f = None
            for cx, cy, hw, hd, top in T:
                q = np.stack([P[..., 0] - cx, P[..., 1] - cy, P[..., 2] - top / 2], -1)
                e = rz.slab(q, (hw, hd, top / 2), 0.7) + 0.16 * np.sin(np.arctan2(q[..., 1], q[..., 0]) * 5 + cx)
                f = e if f is None else np.minimum(f, e)
            for nn, lim in cuts:
                f = rz.smax(f, P @ nn - lim, 0.12)
            f = f + 0.07 * np.sin(P[..., 2] * 2.7) + 0.2 * rz.noise(P, 0.35, 70 + k)
            if hollow:
                f = rz.smax(f, -rz.ball(P, (0.4, d * 0.95, h * 0.26), (w * 0.52, d * 0.8, h * 0.30)), 0.3)
            return f
        M = mtx((x, y, z0), (0, 0, a - math.pi / 2))
        glow = [(0.4, d * 0.22, h * 0.24, w * 0.2, 0.8, h * 0.12)] if hollow and k in (0, 4) else ()
        carve(fn, (-w - 2, -d - 2.4, 0), (w + 2, d + 1.4, h + 1), 0.55, 300 if hollow else 230, M, paint(seed=70 + k, green=1.15, foot=1.5, glow=glow), 1.35, cols=4,
              cut=lambda P: all(p.z < ground(p.x, p.y) - 0.7 for p in P))


# ---------------------------------------------------------------- grass, flowers, tracks
def tuft(x, y, rr, s=1.0, n=6):
    """grass combed by the wind, all one way"""
    z = ground(x, y) - 0.12
    for k in range(n):
        a = rr.uniform(0, math.tau)
        h = rr.uniform(0.9, 1.9) * s
        p = Vector((x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), z))
        t = p + Vector((0.55 * h + rr.uniform(-0.15, 0.2), rr.uniform(-0.25, 0.25) * h, h))
        u = Vector((math.sin(a), math.cos(a), 0)) * 0.16 * s
        for f in ((p - u, p + u, t), (t, p + u, p - u)):
            face('zdzblo' if k % 3 else 'zdzblo2', f)


def flower(x, y, rr, col):
    z = ground(x, y)
    h = rr.uniform(0.5, 1.1)
    t = Vector((x + 0.2 * h, y, z + h))
    for f in ((Vector((x - 0.05, y, z - 0.1)), Vector((x + 0.05, y, z - 0.1)), t), (t, Vector((x + 0.05, y, z - 0.1)), Vector((x - 0.05, y, z - 0.1)))):
        face('zdzblo', f)
    s = rr.uniform(0.2, 0.3)
    c = [t + Vector((s * math.cos(i * math.pi / 2), s * math.sin(i * math.pi / 2), 0)) for i in range(4)]
    face(col, c, (0, 0, 1))
    face(col, c[::-1], (0, 0, -1))
    face(col, [t + Vector((s, 0, 0)), t + Vector((0, 0, s)), t - Vector((s, 0, 0))])
    face(col, [t - Vector((s, 0, 0)), t + Vector((0, 0, s)), t + Vector((s, 0, 0))])


def free(x, y):
    if bowl_r(x, y)[0] < 21.2 or (y < -16 and abs(x - way_x(y)) < 5.6):
        return False
    return all(math.hypot(x - a, y - b) > w * 0.95 + 0.5 for _, a, b, w in STONES)


def meadow(bed):
    rr = random.Random(21)
    for _, a, b, w in STONES:
        for k in range(4 if w > 2 else 2):
            t = rr.uniform(0, math.tau)
            p = a + (w + rr.uniform(0.4, 1.2)) * math.cos(t), b + (w + rr.uniform(0.2, 1.0)) * math.sin(t)
            if free(*p):
                tuft(*p, rr, rr.uniform(0.8, 1.2))
    n = 0
    while n < 70:
        r, a = rr.uniform(23, 51), rr.uniform(0, math.tau)
        x, y = r * math.cos(a), r * math.sin(a)
        if not free(x, y):
            continue
        n += 1
        tuft(x, y, rr, rr.uniform(0.7, 1.15))
    # flowers in drifts, two colours
    for cx, cy, col in ((-20, -40, 'kwiat_f'), (19, -33, 'kwiat_b'), (-33, 22, 'kwiat_b'), (34, 6, 'kwiat_f'), (-12, -92, 'kwiat_f'), (6, -67, 'kwiat_b'), (-14, -53, 'kwiat_b'), (8, -46, 'kwiat_f')):
        for _ in range(9):
            x, y = cx + rr.gauss(0, 1.9), cy + rr.gauss(0, 1.9)
            if free(x, y) and (math.hypot(x, y) < 50 or abs(x - way_x(y)) < 12):
                flower(x, y, rr, col)
    # the lynx's tracks: from the way in, across the floor's rim, to her bed
    P = [(1.5, -30.0), (-3.5, -21.0), (-9.5, -13.8), (-13.8, -5.0), (-19.0, 0.4), (bed[0] + 3.4, bed[1] - 0.5)]
    k = 0
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        d = Vector((x1 - x0, y1 - y0, 0)) / L
        q = Vector((-d.y, d.x, 0))
        for i in range(int(L / 2.6)):
            c = Vector((x0, y0, 0)) + d * (i * 2.6 + 0.6) + q * (0.38 if k % 2 else -0.38)
            k += 1
            rb = bowl_r(c.x, c.y)[0]
            if 15.2 < rb < 21.4:
                continue
            z = (FLOOR + 0.27 if rb < 15.2 else ground(c.x, c.y) + (0.22 if c.y < -17 else 0.10))

            def dot(u, v, s):
                e = c + d * u + q * v
                face('mrok', [Vector((e.x + s * math.cos(t), e.y + s * math.sin(t), z)) for t in (0.3, 1.9, 3.4, 5.0)], (0, 0, 1))
            dot(0, 0, 0.27)
            for u, v in ((0.36, -0.26), (0.46, 0.0), (0.36, 0.26)):
                dot(u, v, 0.12)
    # fallen petals drifted against the ledges
    for k in range(34):
        a, r = rr.gauss(1.35, 0.7), rr.uniform(6, 15.0)
        x, y = BOWL[0] + r * math.cos(a), BOWL[1] + r * math.sin(a)
        if abs(x - ALTAR[0]) < 7.4 and abs(y - ALTAR[1]) < 3.8:
            continue
        s = rr.uniform(0.18, 0.34)
        face('kwiat_b' if k % 4 else 'kwiat_r', [(x + s * math.cos(q + a), y + s * math.sin(q + a), FLOOR + 0.27) for q in (0, 1.3, 2.6, 3.9, 5.1)], (0, 0, 1))


def build_scene():
    hill()
    floor()
    stairs()
    gate()
    small_gate()
    harp()
    crest()
    squat()
    twins()
    flute()
    bed = den()
    fallen()
    offering()
    hawthorn()
    lynxes()
    way_stones()
    outcrops()
    meadow(bed)


# ---------------------------------------------------------------- materials, objects, export, render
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
    if name == 'metal':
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



def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('krag')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'krag_', PAL, model)
    bpy.context.view_layer.update()
    n = tris(objs)
    zs = [(o.matrix_world @ v.co).z for o in objs for v in o.data.vertices]
    print('TRIS', n, 'HEIGHT', round(max(zs), 2), 'OBJECTS', len(objs), 'SOLIDS', len(SOLIDS))
    print('  ', ', '.join('%s %d' % (o.name[5:], tris([o])) for o in sorted(objs, key=lambda o: -tris([o]))))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    print('LIGHTS', LIGHTS)
    print('BLUE', [(tuple(round(c, 1) for c in p), r) for p, w, r in BLUE])


main()
