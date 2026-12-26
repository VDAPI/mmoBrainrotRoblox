"""Rowniny Salamander v03 (swiat.rowniny-salamander): the Salamander Springs of Spalone Pustkowia (lvl 45-50), the
first hunting ground after the pass into the ash desert.

A travertine mountain of hot-spring basins climbs in tiers (3 to 39 studs): lips in rounded lobes, their undersides in
shade, flowstone in mineral bands below them, thin falls from basin to basin. West of it the landmark: a geyser cone 58
studs high with a huge ember-spotted salamander of dark stone wound round it, her head over the plaza. Behind both a
cliff of basalt columns, whose lower columns form a stairway winding up the back to the top basin. The plaza: worn ash
paving round a carved medallion (a curled salamander), a hot stream running across it to the lava crack. West the Elite's
ground of cracked basalt below its basking rock (shed skin, clutch, embers), burrows in the cliff's foot. East the
half-ruined bathhouse of the ash kingdom. South-west the hyenas' corner with old clean bones. The way in passes between
two stone salamanders on basalt plinths. v01: git history (e.g. edd96d721).

Units: 1 Blender unit = 1 stud. Origin = middle of the model at ground level; the way in comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (salamandry_<group>), object origin = bottom centre; the
1-stud marker cube `world_salamander_springs_01__ref` sits at the scene origin. Steam is an in-game effect.

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--shots 1234] [--scale 100]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import rzezba as RZ  # noqa: E402

VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_salamander_springs_01'

PAL = {
    # travertine: worn lip, wall, lower wall, the shade under the lip; mineral stains
    'trawertyn': '#BCA684', 'trawertyn2': '#9F8565', 'trawertyn3': '#7F6850', 'cien': '#4E3F35', 'ochra': '#8A6342', 'rdza': '#6B4733',
    'siarka': '#A08E4C', 'siarka2': '#83743A',
    # water: deep heart, shallows, falling water, foam
    'woda_t': '#25727E', 'woda_g': '#5B9A93', 'woda_s': '#8AB4AE', 'piana': '#BDD2CB',
    # basalt (body, second tone, worn edges, shaded sides), obsidian, ash clay
    'bazalt': '#454249', 'bazalt2': '#55515A', 'bazalt3': '#7A726D', 'bazalt4': '#38353C', 'obsydian': '#15131B', 'obsydian2': '#2A2536',
    'glina': '#8E7F70', 'glina2': '#7C6D60', 'glina3': '#A09080', 'szczelina': '#352B27', 'popiol': '#827A72',
    # embers and warm light
    'zar': '#FF5A14', 'zar2': '#FF9A3A', 'czern': '#14110F',
    # the stone salamanders: the great one of dark ashstone, its belly, the ochre spots
    'bestia': '#4A434C', 'bestia2': '#2F2A33', 'plama': '#C07F2E',
    # bathhouse of the ash kingdom
    'kamien': '#978C82', 'kamien2': '#746A64', 'kamien3': '#B0A596', 'kafel': '#3A807F', 'kafel2': '#22525C',
    'kafel3': '#B07434', 'kafel4': '#A99C82', 'braz': '#7E5830',
    # life
    'jajo': '#D9BA92', 'jajo2': '#C08E66', 'wylinka': '#C9B48C', 'wylinka2': '#A67C50', 'trzcina': '#4A3A2C',
    'trzcina2': '#6E5638', 'kosc': '#D3C8B0', 'kosc2': '#B5A88C',
}
EMIT = {'zar': 2.6, 'zar2': 2.4, 'woda_t': 0.12, 'woda_g': 0.1, 'piana': 0.05, 'woda_s': 0.08}
ROUGH = {'woda_t': 0.08, 'woda_g': 0.08, 'obsydian': 0.12, 'obsydian2': 0.18,
         'kafel': 0.35, 'kafel2': 0.35, 'kafel3': 0.4, 'jajo': 0.4, 'jajo2': 0.4, 'braz': 0.4}
METAL = {'braz': 0.6}
CTX = {'c_ash': '#7E7770', 'c_ash2': '#746D67', 'c_ash3': '#8E867D', 'c_trail': '#6A625B', 'c_rock': '#3E3C42',
       'c_rock2': '#4A474E', 'c_far': '#4A4258', 'c_far2': '#3A3448', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F',
       'c_dead': '#2A2320', 'c_man': '#3C4560', 'c_para': '#E6DCD6'}
EMIT.update({'c_lava': 3.0})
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


# ---------------------------------------------------------------- extra primitives
CULL = None        # the pool being built: its faces buried inside higher pools or the cone are left out


def buried(p, pts):
    zt = max(q[2] for q in pts)
    over = [q for q in POOLS if q is not p and q.group != 'gejzer' and q.h > zt + 0.2]
    mid = tuple(sum(q[i] for q in pts) / len(pts) for i in range(2))
    if over and all(any(q.holds(v[0], v[1], -0.9) for q in over) for v in list(pts) + [mid]):
        return True
    return all(math.hypot(v[0] - KX, v[1] - KY) < cone_r(max(0, v[2])) * 0.86 for v in pts)


def face(m, pts, out=(0, 0, 1)):
    """One polygon, wound so that its normal looks along `out` (Roblox culls back faces)."""
    if CULL is not None and buried(CULL, pts):
        return
    P = [XF @ Vector(p) for p in pts]
    n = Vector()
    for i, a in enumerate(P):
        n += a.cross(P[(i + 1) % len(P)])
    o = XF.to_3x3() @ Vector(out)
    if n.dot(o) < 0:
        P.reverse()
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    b.faces.new([b.verts.new(p) for p in P])


def quads(A, B, mat, out):
    """Closed band of quads between two equal loops; mat(i) and out(i) give the material and the facing."""
    n = len(A)
    for i in range(n):
        j = (i + 1) % n
        face(mat(i) if callable(mat) else mat, (A[i], A[j], B[j], B[i]), out(i) if callable(out) else out)


def cells(pts, reach):
    """Voronoi cells of 2D points, each clipped from a square of half size `reach`."""
    res = []
    for i, (x, y) in enumerate(pts):
        c = [(x - reach, y - reach), (x + reach, y - reach), (x + reach, y + reach), (x - reach, y + reach)]
        for k, (u, v) in enumerate(pts):
            if k == i or abs(u - x) > 2 * reach or abs(v - y) > 2 * reach:
                continue
            mx, my, nx, ny = (x + u) / 2, (y + v) / 2, u - x, v - y
            new = []
            for q in range(len(c)):
                p0, p1 = c[q], c[(q + 1) % len(c)]
                d0 = (p0[0] - mx) * nx + (p0[1] - my) * ny
                d1 = (p1[0] - mx) * nx + (p1[1] - my) * ny
                if d0 <= 0:
                    new.append(p0)
                if d0 * d1 < 0:
                    t = d0 / (d0 - d1)
                    new.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
            c = new
            if len(c) < 3:
                break
        res.append(c)
    return res


def scatter(x0, x1, y0, y1, step, inside, seed, jit=0.36):
    rr = random.Random(seed)
    out = []
    y = y0
    row = 0
    while y <= y1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x <= x1:
            p = (x + rr.uniform(-jit, jit) * step, y + rr.uniform(-jit, jit) * step)
            if inside(*p):
                out.append(p)
            x += step
        y += step * 0.88
        row += 1
    return out


def shrink(c, d):
    cx, cy = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
    out = []
    for x, y in c:
        L = math.hypot(x - cx, y - cy) or 1
        k = max(0.3, 1 - d / L)
        out.append((cx + (x - cx) * k, cy + (y - cy) * k))
    return out


COLS = []


def hexcol(x, y, h, r, m, rz=0.0, z0=-0.6, cap=None):
    """Basalt column, drawn by columns() at the end (what the neighbours hide is left out); `cap`: a paler walked top."""
    COLS.append((G, x, y, h, r, m, rz, z0, cap))


def columns():
    """Every column of the place: chipped tops with worn edges, sides in three tones broken by joints. A side is drawn
    only from the top of what stands against it."""
    global G
    keep = G
    rr = random.Random(77)

    def inside(x, y, c):
        dx, dy = x - c[1], y - c[2]
        d = math.hypot(dx, dy)
        if d > c[4]:
            return False
        a = (math.atan2(dy, dx) - c[6]) % (math.pi / 3) - math.pi / 6       # from the nearest corner
        return d * math.cos(abs(a) - math.pi / 6) < c[4] * 0.866 + 1e-6
    cell = {}
    for c in COLS:
        cell.setdefault((int(c[1] // 8), int(c[2] // 8)), []).append(c)
    for c in COLS:
        G, x, y, h, r, m, rz, z0, cap = c
        near = [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in cell.get((int(x // 8) + i, int(y // 8) + j), ()) if q is not c]
        chip = h < 9.5 and not cap and G != 'klif_tyl'
        low = {rr.randrange(6): rr.uniform(0.5, 1.5)} if not cap else {}
        if low and rr.random() < 0.5:
            k = next(iter(low))
            low[(k + 1) % 6] = low[k] * rr.uniform(0.3, 0.8)
        tilt, td = (0.0, 0.0) if cap else (rr.uniform(0.0, 0.1), rr.uniform(0, 6.28))
        A = [rz + math.pi * (i + 0.5) / 3 for i in range(6)]

        def top(q, a, d=0.0):
            return (x + q * math.cos(a), y + q * math.sin(a), h - d + tilt * q * math.cos(a - td))
        out = [top(r, a, (0.3 if chip else 0) + low.get(i, 0)) for i, a in enumerate(A)]
        tones = {'bazalt': ('bazalt', 'bazalt4', 'bazalt'), 'bazalt2': ('bazalt2', 'bazalt', 'bazalt2')}[m]
        for i in range(6):
            j = (i + 1) % 6
            p, q = out[i], out[j]
            nx, ny = p[0] + q[0] - 2 * x, p[1] + q[1] - 2 * y
            L = math.hypot(nx, ny)
            foot = 99.0
            for t in (0.12, 0.5, 0.88):
                u, v = p[0] + (q[0] - p[0]) * t + nx / L * 0.12, p[1] + (q[1] - p[1]) * t + ny / L * 0.12
                z = max([k[3] - 1.7 for k in near if inside(u, v, k)] + [w.h - 1.2 for w in POOLS if w.h > 2 and w.group != 'gejzer' and w.holds(u, v, -0.6)] + [z0])
                foot = min(foot, z)
            if foot > min(p[2], q[2]) - 0.05:
                continue
            tone = tones[rr.randrange(3)]
            if min(p[2], q[2]) - foot > (99 if G == 'klif_tyl' else 9 if G == 'schody' else 4.5):       # a joint across the side: the lower length in another tone
                z = foot + (min(p[2], q[2]) - foot) * rr.uniform(0.35, 0.7)
                dz = rr.uniform(-0.5, 0.5)
                a, b = (p[0], p[1], z - dz), (q[0], q[1], z + dz)
                other = tones[rr.randrange(3)]
                face(other if other != tone else 'bazalt4' if tone == 'bazalt' else 'bazalt', [(*p[:2], foot), (*q[:2], foot), b, a], (nx, ny, 0))
                face(tone, [a, b, q, p], (nx, ny, 0))
                if G in ('brama', 'klif_boki') and rr.random() < (0.5 if G == 'brama' else 0.25):       # a dark crack down from the broken edge
                    top_z, u0 = min(p[2], q[2]), rr.uniform(0.3, 0.7)
                    low_z = top_z - (top_z - foot) * rr.uniform(0.35, 0.6)

                    def on(u, z):
                        return (p[0] + (q[0] - p[0]) * u + nx / L * 0.04, p[1] + (q[1] - p[1]) * u + ny / L * 0.04, z)
                    mz, du = (top_z + low_z) / 2, rr.choice((-0.12, 0.12))
                    face('czern', [on(u0 - 0.07, top_z - 0.02), on(u0 + 0.07, top_z - 0.02), on(u0 + du + 0.05, mz), on(u0 + du - 0.04, mz + 0.3)], (nx, ny, 0))
                    face('czern', [on(u0 + du - 0.04, mz + 0.3), on(u0 + du + 0.05, mz), on(u0 + du * 0.2, low_z)], (nx, ny, 0))
            else:
                face(tone, [(*p[:2], foot), (*q[:2], foot), q, p], (nx, ny, 0))
        if chip:
            inn = [top(r * (0.84 - 0.12 * low.get(i, 0)), a) for i, a in enumerate(A)]
            for i in range(6):
                j = (i + 1) % 6
                face('bazalt3', [out[i], out[j], inn[j], inn[i]], (math.cos(A[i] + 0.52), math.sin(A[i] + 0.52), 1))
            face(cap or ('bazalt2' if m == 'bazalt' else 'bazalt'), inn)
        else:
            face(cap or ('bazalt3' if rr.random() < 0.3 else m), out)
    G = keep


def ash_drift(c, L, W, h, rz, seed, m='popiol'):
    rr = random.Random(seed)
    pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        k = rr.uniform(0.85, 1.08)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, -0.25))
        if i % 2:
            pts.append((0.6 * L * math.cos(a), 0.55 * W * math.sin(a) + 0.1 * W, h * 0.55))
    for t in (-0.45, 0.0, 0.45):
        pts.append((t * L, W * 0.3, h * (1 - 1.2 * t * t) * rr.uniform(0.85, 1.0)))
    hull(m, pts, mtx(c, (0, 0, rz)))


def skull(c, s=1.0, rz=0.0, seed=0, tilt=0.0):
    """Bleached long-jawed animal skull, clean and old."""
    with place(c, rz=rz, rx=tilt):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in
                      ((-0.7, -0.6, 0.15), (0.7, -0.6, 0.15), (-0.75, 0.6, 0), (0.75, 0.6, 0), (-0.6, -0.4, 1.0),
                       (0.6, -0.4, 1.0), (-0.55, 0.6, 1.05), (0.55, 0.6, 1.05), (-0.32, -2.0, 0.25), (0.32, -2.0, 0.25),
                       (-0.25, -1.9, 0.6), (0.25, -1.9, 0.6))])
        for sx in (-1, 1):
            box('czern', (sx * 0.44 * s, -0.6 * s, 0.68 * s), (0.34 * s, 0.14 * s, 0.32 * s), (0.4, 0, sx * 0.5))
            beam('kosc2', (sx * 0.6 * s, 0.3 * s, 0.06 * s), (sx * 0.28 * s, -1.9 * s, 0.06 * s), 0.18 * s, 0.24 * s)
            cyl('kosc2', (sx * 0.24 * s, -1.85 * s, 0.32 * s), 0.09 * s, 0.34 * s, 4, 0.0, (math.pi, 0, 0))


def crust(x, y, r, seed, m='siarka', z=0.0):
    rr = random.Random(seed)
    P = []
    for i in range(8):
        a = 2 * math.pi * i / 8
        k = r * rr.uniform(0.7, 1.1)
        P += [(x + k * math.cos(a), y + k * math.sin(a), z - 0.1),
              (x + 0.72 * k * math.cos(a), y + 0.72 * k * math.sin(a), z + rr.uniform(0.18, 0.4))]
    hull(m, P)


def shards(x, y, s, seed, n=5):
    """Glassy obsidian blades leaning out of one foot."""
    rr = random.Random(seed)
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.4, 0.4)
        L = s * (2.6 if k == 0 else rr.uniform(0.9, 1.9))
        t = 0.12 if k == 0 else rr.uniform(0.35, 0.75)
        d = s * (0.0 if k == 0 else 0.55)
        M = mtx((x + d * math.cos(a), y + d * math.sin(a), -0.3), (0, t, a))
        w = s * rr.uniform(0.28, 0.42)
        hull('obsydian2' if k % 3 == 1 else 'obsydian',
             [(w, 0, 0), (-0.3 * w, w * 0.8, 0), (-0.8 * w, -w * 0.7, 0), (w * 0.8, 0, L * 0.62),
              (-0.3 * w, w * 0.6, L * 0.75), (-0.6 * w, -w * 0.5, L * 0.6), (0.1 * w, 0, L)], M)


# ---------------------------------------------------------------- travertine pools
TX, TY = 17.0, 34.0         # axis of the terraces
KX, KY = -35.0, 34.0        # axis of the geyser cone
POOLS = []


class Pool:
    """A basin whose lip runs in rounded lobes with cusps between them."""

    def __init__(self, x, y, r, h, seed, group):
        rr = random.Random(seed)
        self.x, self.y, self.r, self.h, self.seed, self.group = x, y, r, h, seed, group
        self.m = 6 if r > 7.6 else 5 if r > 4.4 else 4
        self.p = rr.uniform(0, math.pi)
        self.q = rr.uniform(0, 6.28)
        rr = random.Random(seed * 13 + 5)
        self.over = rr.uniform(0.0, 1.7) if h > 5 else rr.uniform(0.2, 1.0)     # how far the lip hangs out, how thick it is
        self.thick = rr.uniform(0.6, 1.35)
        self.cuts = []          # the falls: (angle, half width in radians), the lip worn down there

    def lobe(self, a):
        return abs(math.sin(self.m * a / 2 + self.p))

    def rad(self, a):
        return self.r * (0.9 + 0.15 * self.lobe(a) ** 0.7 + 0.05 * math.sin(2 * a + self.q))

    def angles(self, per=3):
        """corners round the lip, `per` to a lobe, one of them in each cusp"""
        n = self.m * per
        A = [(2 * math.pi * i / n - 2 * self.p / self.m) % (2 * math.pi) for i in range(n)]
        for a, t in self.cuts:
            e = 0.6 / self.r
            A = [b for b in A if abs((b - a + math.pi) % (2 * math.pi) - math.pi) > t + e * 1.7]
            A += [(a + k) % (2 * math.pi) for k in (-t - e, -t, t, t + e)]
        return sorted(A)

    def low(self, a):
        """is the lip worn down at this corner?"""
        return any(abs((a - b + math.pi) % (2 * math.pi) - math.pi) < t + 1e-4 for b, t in self.cuts)

    def pt(self, a, d, z):
        q = self.rad(a) + d
        return (self.x + q * math.cos(a), self.y + q * math.sin(a), z)

    def holds(self, x, y, pad=0.0):
        a = math.atan2(y - self.y, x - self.x)
        return math.hypot(x - self.x, y - self.y) < self.rad(a) + pad


# the wall under a lip: depth, how far out, how much further out at the middle of a lobe (the cusps stay as grooves)
WALL = [(0.75, 0.3, 0.3), (1.8, -0.6, 0.0), (3.7, 0.2, 0.9), (6.3, 0.8, 1.4), (10.0, 2.2, 1.9)]


def wall_d(p, a, depth):
    f = p.lobe(a)
    if p.h < 5:
        w = [(0.3, 0.25, 0.1), (0.9, -0.3, 0.0), (p.h + 0.5, 0.9, 0.8)]
    else:
        w = [(WALL[0][0] * p.thick, 0.1 + 0.55 * p.over, 0.3), (WALL[1][0] * (0.7 + 0.35 * p.thick), -0.7 + 0.35 * p.over, 0.0)] + WALL[2:]
    if depth <= w[0][0]:
        return (w[0][1] + w[0][2] * f) * max(0.0, depth) / w[0][0]
    for (d0, a0, b0), (d1, a1, b1) in zip(w, w[1:]):
        if depth <= d1:
            t = (depth - d0) / (d1 - d0)
            return a0 + b0 * f + (a1 + b1 * f - a0 - b0 * f) * t
    return w[-1][1] + w[-1][2] * f + 0.03 * (depth - w[-1][0])


def pool_mesh(p, base=-0.5, shelf=None):
    """Basin with a broad walkable lip rolling over into its own shade, below it curtains of flowstone in mineral bands
    that spread to a broad foot; the water still, shallow at the edge and deep in the middle."""
    rr = random.Random(p.seed + 7)
    A = p.angles(2 if p.y > TY + 2 or p.r < 3.8 else 3)
    n = len(A)
    h = p.h
    fl = [p.lobe(a) for a in A]
    low = [p.low(a) for a in A]

    def half(i):
        b = A[(i + 1) % n]
        return A[i] + ((b - A[i]) % (2 * math.pi)) / 2

    def near(i):
        return min((max(0.0, abs((half(i) - f + math.pi) % (2 * math.pi) - math.pi) - t) for f, t in p.cuts), default=9)
    lip = [p.pt(a, 0, h - (0.78 if w else 0.0)) for a, w in zip(A, low)]
    if shelf is not None:
        sx, sy, drop = shelf
        L = [lip, [p.pt(a, 0.25, h - 0.5) for a in A], [p.pt(a, -0.6, h - 1.4 - 0.7 * f) for a, f in zip(A, fl)],
             [(sx + (q[0] - sx) * 0.25, sy + (q[1] - sy) * 0.25, h - drop) for q in lip]]
        mats = ['trawertyn', 'cien', 'trawertyn3']
    else:
        ds = [0.3, 0.9] if h < 5 else [WALL[0][0] * p.thick, WALL[1][0] * (0.7 + 0.35 * p.thick)] + [d for d, _, _ in WALL[2:] if d < h - 0.8]
        L = [lip]
        for k, d in enumerate(ds):
            L.append([p.pt(a, wall_d(p, a, d), h - max(d, 1.0 if w and k == 0 else 0) * (1 if w else 1 + rr.uniform(-0.12, 0.12)) - (0 if w else rr.choice((0.0, 0.2, 0.5, 1.5)) * min(1, f * 1.5) * min(1, h / 8) if k == 1 else 0)) for a, f, w in zip(A, fl, low)])
        L.append([p.pt(a, wall_d(p, a, h - base) + 0.1, base) for a in A])
        mats = ['trawertyn', 'cien', 'trawertyn3', 'trawertyn2', 'trawertyn3', 'trawertyn3'] if h >= 5 else ['trawertyn', 'cien', 'trawertyn3']

    p.wall = {round(a, 5): [r[i] for r in L] for i, (a, w) in enumerate(zip(A, low)) if w}        # the falls hang on these

    def out(i):
        a = half(i)
        return (math.cos(a), math.sin(a), 0)

    def tone(k):
        def f(i):
            d = near(i)
            m = mats[min(k, len(mats) - 1)]
            if k == 0 or m == 'cien':
                return m
            if d < 0.1:
                return 'rdza' if k % 2 else 'ochra'
            if d < 0.35 and m == 'trawertyn2':
                return 'trawertyn3'
            return m if rr.random() < 0.93 else 'ochra'
        return f
    for k, (a_, b_) in enumerate(zip(L, L[1:])):
        quads(a_, b_, tone(k), out)
    wide = min(2.0, p.r * 0.27)
    rim = [p.pt(a, -wide, h - (0.8 if w else 0.05)) for a, w in zip(A, low)]
    bed = [p.pt(a, -wide - 0.55, h - 0.6) for a in A]
    quads(lip, rim, lambda i: 'trawertyn' if (i * 5 + p.seed) % 7 else 'trawertyn2', (0, 0, 1))
    quads(rim, bed, 'ochra', lambda i: (-out(i)[0], -out(i)[1], 0.8))
    if p.r > 3.2:
        q = p.r - wide - 0.5
        deep = [p.pt(a, -wide - 0.55 - q * 0.2 - 0.12 * p.r * (f - 0.6), h - 0.6) for a, f in zip(A, fl)]
        quads(bed, deep, 'woda_g', (0, 0, 1))
        face('woda_t', deep)
    else:
        face('woda_g', bed)


def landing(p, a, half):
    """Where a fall over the lip of p at angle a would land: (pool, height), None if it hits a rim or a wall."""
    t = half / p.r
    low = [q for q in POOLS if q is not p and q.h < p.h - 1.3]
    high = [q for q in POOLS if q is not p and q.h >= p.h - 1.3]
    lips = [p.pt(a + e * t, d, 0) for e in (-1.15, 0, 1.15) for d in (-1.0, 0.5, 1.8)]
    if any(q.holds(x, y, 0.4) for q in high for x, y, _ in lips):
        return None
    if any(math.hypot(x - KX, y - KY) < cone_r(p.h - 1) + 0.5 for x, y, _ in lips) and p.group != 'gejzer':
        return None
    best = None
    for q in low:
        F = [p.pt(a + e * t, wall_d(p, a + e * t, p.h - q.h) + d, 0) for e in (-1, 0, 1) for d in (-0.2, 0.9)]
        if any(q.holds(x, y, 0.9) for x, y, _ in F):
            wet = all(q.holds(x, y, -min(2.0, q.r * 0.27) - 0.5) for x, y, _ in F)
            if best is None or q.h > best[0].h:
                best = (q, wet)
    if best is None:
        return (None, 0.14)
    return (best[0], best[0].h - 0.6) if best[1] else None


def spill(p, a, half, q, z, seed):
    """One sheet of falling water: it leaves the still water through the worn lip, bends over it and drops, its two
    edges lying on the wall all the way down; strands of foam in it, spray at its foot."""
    rr = random.Random(seed)
    t = half / p.r
    ends = [p.wall[min(p.wall, key=lambda b: abs((b - x + math.pi) % (2 * math.pi) - math.pi))] for x in (a - t, a + t)]
    wide = min(2.0, p.r * 0.27)
    o = Vector((math.cos(a), math.sin(a), 0))

    def on(line, zz):
        for u, v in zip(line, line[1:]):
            if v[2] <= zz <= u[2]:
                k = (u[2] - zz) / max(1e-6, u[2] - v[2])
                return Vector(u) + (Vector(v) - Vector(u)) * k
        return Vector((*line[-1][:2], zz)) if zz < line[-1][2] else Vector((*line[0][:2], zz))
    if half > 1.5:
        c0 = rr.uniform(0.3, 0.42)
        S, tone = [0.09, c0, c0 + 0.13, 0.72, 0.91], ['woda_s', 'woda_g', 'piana', 'woda_s', 'piana', 'woda_s']
    elif half > 0.8:
        c0 = rr.uniform(0.38, 0.6)
        S, tone = [0.13, c0, 0.87], ['woda_s', 'piana', 'woda_s', 'woda_g']
    else:
        S, tone = [0.25, 0.75], ['woda_s', 'piana', 'woda_s']
    rows = []
    for d, zz in ((-wide - 0.56, -0.598), (-wide * 0.45, -0.56), (0.12, -0.6)):       # through the lip
        e = 0.0 if d < -wide else 0.16
        A = [p.pt(a - t * (1 + e), d, p.h + zz), *[p.pt(a - t + 2 * t * k, d, p.h + zz + (0.05 if d > -wide else 0)) for k in S], p.pt(a + t * (1 + e), d, p.h + zz)]
        rows.append([Vector(v) for v in A])
    H = p.h - z
    deeps = [0.95, 1.7] + [H * k for k in ((0.45, 0.72) if H > 8 else (0.6,) if H > 4.5 else ()) if H * k > 2.2]
    deeps = [d for d in deeps if d < H - 0.5] + [H + 0.06]
    far = 0.0
    base = (Vector((*p.pt(a - t, 0, 0)[:2], 0)) + Vector((*p.pt(a + t, 0, 0)[:2], 0))) / 2
    for i, d in enumerate(deeps):
        zz = p.h - d
        l, r = on(ends[0], zz), on(ends[1], zz)
        w = ((l + r) / 2 - base).dot(o)
        far = max(far, w + (0.3 if i else 0.34)) + 0.05
        row = [l]
        for k in S:
            m = l + (r - l) * k
            row.append(m + o * (far - w + 0.22 * math.sin(math.pi * k) * min(1.0, half) + rr.uniform(-0.05, 0.08)))
        rows.append(row + [r])
    for r0, r1 in zip(rows, rows[1:]):
        for k, m in enumerate(tone):
            f0 = (r0[k], r0[k + 1], r1[k + 1], r1[k])
            u = (o * 0.6 + Vector((0, 0, 0.8))) if r0 is rows[0] or r1 is rows[2] else (o + Vector((0, 0, 0.3)))
            if r0 not in rows[:2]:
                side = Vector((-o.y, o.x, 0)) * (-1.5 if k == 0 else 1.5 if k == len(tone) - 1 else 0)
                u = u + side
            face(m, [tuple(v) for v in f0], tuple(u))
    # the foot: foam spreading on the water, low lumps of spray against the sheet
    c = base + o * (far + 0.25)
    F = []
    for j in range(9):
        b = 2 * math.pi * (j + 0.3) / 9
        k = half * (1.35 if j % 2 else 0.95) + 0.35
        v = c + Vector((-o.y, o.x, 0)) * k * math.cos(b) + o * (0.75 * k + 0.2) * math.sin(b)
        for _ in range(8):
            if q is None or q.holds(v.x, v.y, -min(2.0, q.r * 0.27) - 0.75):
                break
            v = v + (c - v) * 0.2
        F.append((v.x, v.y, z + 0.045 + 0.014 * (seed % 5)))
    face('piana', F)
    n = 4 if half > 1.5 else 2 if half > 0.8 else 2
    for j in range(n):
        k = (j + 0.5) / n * 2 - 1
        v = c + Vector((-o.y, o.x, 0)) * half * 0.95 * k + o * rr.uniform(-0.25, 0.1)
        s_ = rr.uniform(0.4, 0.65) * (1.0 if half > 0.8 else 0.75)
        hull('piana', [(v.x + s_ * 1.2 * math.cos(b), v.y + s_ * math.sin(b), z - 0.05) for b in (0.3, 1.5, 2.8, 4.0, 5.3)] +
             [(v.x + rr.uniform(-0.2, 0.2), v.y + rr.uniform(-0.2, 0.2), z + s_ * rr.uniform(0.7, 1.1))])


TIERS = [  # radius of the arc, height, number of pools, pool radius, first and last angle (degrees)
    (35.5, 3.0, 9, 8.4, 158, 338), (28.5, 9.0, 7, 8.4, 150, 333), (22.0, 16.0, 6, 7.9, 145, 328),
    (15.0, 24.0, 5, 7.6, 140, 325), (8.0, 32.0, 3, 7.4, 165, 300), (0.0, 39.5, 1, 8.2, 0, 0)]


# how far each pool of a tier stands off the tier's height
STEP = [(0.0, 0.5, -0.5, 1.1, -0.3, 0.7, -0.6, 0.4), (0.0, 1.9, -1.7, 0.8, -2.0, 1.5), (0.0, -2.1, 1.7, -0.9, 2.2), (0.0, 2.1, -1.9, 1.2), (0.0, -1.6)]
NUDGE = {303: (3.4, 3.0), 204: (1.6, 0.0), 104: (1.8, 9.0)}        # basins drawn out from the hill so that the main falls reach their water
FALLS = []          # (pool, angle, half width, the pool it lands in, height)
WASH = [(8.6, -10.6)]        # the wash pool of the lowest fall: the stream's head


def falls():
    """The water's way down: three sheets leave the top basin, each basin passes its water on once, by the lip that
    looks most to the front; broad sheets on the main way, slim ones beside it."""
    peak = max(POOLS, key=lambda p: p.h)
    taken = set()

    def try_fall(p, want, spread, halves, seed):
        best = None
        for half in halves:
            for k in range(-14, 15):
                a = want + spread * k / 14
                L = landing(p, a, half)
                if L is None or (L[0] is None and (p.h > 5 or math.hypot(*(p.pt(a, 1.6, 0)[i] - WASH[0][i] for i in (0, 1))) > 1.6)):
                    continue
                if any(abs((a - b + math.pi) % (2 * math.pi) - math.pi) < t + (half + 1.6) / p.r for b, t in p.cuts):
                    continue
                cost = abs(k) / 14 + (0.5 if L[0] in taken else 0) + 0.25 * p.lobe(a)
                if best is None or cost < best[0]:
                    best = (cost, a, half, L)
            if best:
                break
        if best:
            _, a, half, L = best
            p.cuts.append((a, half / p.r))
            FALLS.append((p, a, half, *L))
            if L[0]:
                taken.add(L[0])
            return L[0]
        return None
    todo = [(try_fall(peak, math.radians(v), 0.45, h, 0), h) for v, h in ((262, (2.4, 1.8)), (212, (1.2,)), (312, (1.3, 0.9)))]
    while todo:
        p, h = todo.pop(0)
        if p is None or p.cuts:
            continue
        a = math.atan2(p.y - TY, p.x - TX)
        a += 0.35 * math.sin(p.seed * 2.1)
        nxt = (2.2, 1.6, 1.1, 0.6) if h[0] > 2 else (1.3, 0.9, 0.55)
        todo.append((try_fall(p, a, 1.25, nxt, p.seed), nxt))
    for p in sorted(POOLS, key=lambda p: -p.h):          # slim ones where the wall would stay dry
        if p.cuts or p.h < 2 or p is peak or (p.seed % 100 % 2 == (p.seed // 100) % 2 and p.seed not in NUDGE) or p.group == 'tarasy_dol':
            continue
        a = math.atan2(p.y - TY, p.x - TX)
        front = -2.6 < a < -0.35 and p.r > 5
        try_fall(p, a, 1.25, (1.9, 1.4, 0.95, 0.55) if front else (0.95, 0.55), p.seed)


def terraces():
    global G
    rr = random.Random(4)
    for t, (D, h, n, r, a0, a1) in enumerate(TIERS):
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * (k + 0.5) / n + rr.uniform(-4, 4))
            d = D + rr.uniform(-1.4, 1.4) if D else 0
            hh = h + (rr.uniform(-0.9, 0.9) * (0.5 if t == 0 else 1.5) if D else 0)
            rk = rr.uniform(0.9, 1.1)
            if 0 < k < n - 1 and D:         # the front: no two neighbours on one level
                hh = h + STEP[t][k % len(STEP[t])]
                rk = (0.94, 1.12, 1.0)[(k + t) % 3]
            d, a = d + NUDGE.get(100 * t + k, (0, 0))[0], a + math.radians(NUDGE.get(100 * t + k, (0, 0))[1])
            POOLS.append(Pool(TX + d * math.cos(a), TY + d * math.sin(a), r * rk, hh,
                              100 * t + k, 'tarasy_dol' if t < 1 else 'tarasy_srodek' if t < 3 else 'tarasy_gora'))
    for k, (deg, D, h, r) in enumerate(((205, 32.5, 6.2, 3.9), (291, 32.0, 6.4, 4.0), (318, 32.5, 6.0, 3.7), (228, 25.5, 12.8, 3.8),
                                        (297, 25.6, 13.0, 3.6), (246, 19.0, 20.4, 3.7), (238, 12.8, 28.2, 3.5))):
        a = math.radians(deg)
        POOLS.append(Pool(TX + D * math.cos(a), TY + D * math.sin(a), r, h, 700 + k, 'tarasy_male'))
    # the low rimstone pools at the foot, a step up from the ground
    for k, (x, y, r, h) in enumerate(((26.0, -12.6, 3.3, 0.9), (-13.5, -5.0, 3.8, 1.2), (37.5, -1.5, 3.8, 1.3))):
        POOLS.append(Pool(x, y, r, h, 800 + k, 'tarasy_dol'))
    global CULL
    falls()
    for p in POOLS:
        G, CULL = p.group, p
        pool_mesh(p)
    CULL = None
    G = 'woda'
    print('FALLS', [(p.seed, round(math.degrees(a)), half, q.seed if q else None) for p, a, half, q, _ in FALLS])
    for k, (p, a, half, q, z) in enumerate(FALLS):
        spill(p, a, half, q, z, 900 + k)


# ---------------------------------------------------------------- geyser cone
def cone_mesh(cx, cy, prof, n, seed, lean=(0.0, 0.0), throat=True):
    """Lathed mineral cone: ledges in the profile, long stains running down."""
    rr = random.Random(seed)
    top = prof[-1][0]
    ph = [rr.uniform(0, 6.28) for _ in range(4)]

    jr = [rr.uniform(-1, 1) for _ in range(n)]

    def ring(z, r, amp=1.0, tilt=0.0):
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + amp * (0.05 * math.sin(3 * a + ph[0] + z * 0.05) + 0.035 * math.sin(5 * a + ph[1]) + (0.05 if i % 2 else -0.045) + 0.035 * jr[(i + int(z / 9)) % n])
            t = z / top
            out.append((cx + lean[0] * t * t + r * k * math.cos(a), cy + lean[1] * t * t + r * k * math.sin(a), z + tilt * math.sin(a + ph[2] + z * 0.4)))
        return out
    streak = {}
    for _ in range(max(2, n // 5)):            # a few long mineral stains, the rest pale
        streak[rr.randrange(n)] = (rr.choice(('ochra', 'rdza', 'trawertyn3')), rr.uniform(0.35, 1.0))
    L = [ring(z, r, tilt=0.0 if k == 0 else (0.02 * top if top > 30 else 0.03 * top)) for k, (z, r) in enumerate(prof)]
    for k in range(len(L) - 1):
        lip = prof[k + 1][1] > prof[k][1]            # the outward ledges stay pale
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            t = prof[k][0] / top
            m = ('trawertyn2', 'trawertyn3', 'trawertyn2')[k % 3] if rr.random() < 0.85 else 'ochra'
            if lip:
                m = 'trawertyn'
            elif prof[k + 1][1] < prof[k][1] - 0.7 and prof[k + 1][0] - prof[k][0] > 0.8 and k and prof[k][1] > prof[k - 1][1]:
                m = 'cien'        # the shade by a ledge
            elif i in streak and t < streak[i][1]:
                m = streak[i][0]
            elif t > 0.9:
                m = 'siarka' if i % 3 else 'ochra'
            j = (i + 1) % n
            flat = prof[k + 1][0] - prof[k][0] < 0.8 and prof[k + 1][1] < prof[k][1]
            face('siarka' if flat and i % 3 else m, (L[k][i], L[k][j], L[k + 1][j], L[k + 1][i]),
                 (math.cos(a), math.sin(a), 1.2 if flat else 0.1))
    if throat:
        z, r = prof[-1]
        a_ = ring(z - 0.4, r * 0.68, tilt=0.02 * top)
        b_ = ring(z - 3.0, r * 0.5)

        def inn(i):
            a = 2 * math.pi * (i + 0.5) / n
            return (-math.cos(a), -math.sin(a), 0.2)
        quads(L[-1], a_, 'siarka', (0, 0, 1))
        quads(a_, b_, 'rdza', inn)
        face('zar2', b_)


CONE = [(-0.5, 18.5), (1.8, 16.6), (2.6, 17.2), (3.2, 14.6), (7.0, 12.0), (8.2, 12.6), (8.9, 10.6), (14.5, 8.6), (21.0, 7.2), (22.3, 8.0), (23.0, 6.4),
        (30.5, 5.3), (34.0, 5.6), (34.8, 4.6), (42.0, 3.9), (47.5, 3.5), (48.6, 4.1), (49.2, 3.2), (55.0, 2.9), (57.2, 3.7), (58.2, 3.1)]


def cone_r(z):
    for (z0, r0), (z1, r1) in zip(CONE, CONE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 4.0


def geyser():
    global G
    G = 'gejzer'
    cone_mesh(KX, KY, CONE, 18, 21, lean=(4.0, -1.5))
    # shelf pools hanging on the flanks, spilling one into another
    shelves = [(185, 9.5, 4.6), (228, 5.6, 5.6), (262, 2.6, 6.2), (300, 3.8, 6.0)]
    mine = []
    for k, (deg, z, r) in enumerate(shelves):
        a = math.radians(deg)
        t = (z / 58.4) ** 2
        cx, cy = KX + 4.0 * t, KY - 1.5 * t
        d = cone_r(z) + r * 0.45
        p = Pool(cx + d * math.cos(a), cy + d * math.sin(a), r, z, 500 + k, 'gejzer')
        POOLS.append(p)
        mine.append((p, a, cx, cy, d))
    runs = []
    for k, (p, a, *_r) in enumerate(mine):
        for e in (0.5, -0.4, 0.9, -0.9, 0.1, 1.3, -1.3):
            L = landing(p, a + e, 0.8)
            if L and L[0] is not None:
                p.cuts.append((a + e, 0.8 / p.r))
                runs.append((p, a + e, 0.8, *L))
                break
    for p, a, cx, cy, d in mine:
        if p.h < 8:
            pool_mesh(p)
        else:
            pool_mesh(p, shelf=(cx + (d - p.r) * math.cos(a), cy + (d - p.r) * math.sin(a), p.r * 1.9))
    G = 'woda'
    for k, run in enumerate(runs):
        spill(*run, 960 + k)
    G = 'gejzer'
    # lesser fumaroles
    for k, (x, y, h, r) in enumerate(((-57, 15, 13, 5.0), (-52, 7.5, 7, 3.4), (-12.5, 8.5, 8.5, 3.6), (57, 36, 11, 4.4), (-60, 41, 17, 5.6))):
        cone_mesh(x, y, [(-0.4, r), (h * 0.28, r * 0.72), (h * 0.34, r * 0.78), (h * 0.38, r * 0.6), (h * 0.9, r * 0.34), (h, r * 0.42)],
                  8, 40 + k)
        LIGHTS.append(((x, y, h + 0.8), 60, (1.0, 0.55, 0.25)))
    # a twin spire grown to the cone's back flank
    cone_mesh(KX - 9.5, KY + 5.0, [(0, 8.0), (9, 6.2), (15, 4.8), (16, 5.3), (16.8, 4.2), (25, 3.0), (31, 2.4), (32.6, 3.0), (33.6, 2.4)], 9, 77, lean=(-3.0, 1.5))
    LIGHTS.append(((KX + 2, KY - 1, 59.5), 500, (1.0, 0.6, 0.3)))


# ---------------------------------------------------------------- sculpted salamanders
def tris_in(m, v, f):
    """a sculpted mesh into the store; `m` one material or one per triangle"""
    for i, t in enumerate(f):
        name = m if isinstance(m, str) else m[i]
        b = BM.setdefault(G, {}).setdefault(name, bmesh.new())
        b.faces.new([b.verts.new(XF @ Vector(v[int(q)])) for q in t])


def spline(pts, n):
    """Catmull-Rom through the points (rows of any width), n steps to a span"""
    P = [np.array(q, float) for q in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n):
            t = i / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return out


def head_frame(fwd, up=(0, 0, 1)):
    f = np.array(fwd, float) / np.linalg.norm(fwd)
    s = np.cross(f, np.array(up, float))
    s /= np.linalg.norm(s)
    return np.stack([s, f, np.cross(s, f)], 1)        # columns: right, forward, up


def salamander_field(body, legs, hc, hm, hs, gape, snout=1.0):
    """The animal's form: `body` rows (x, y, z, r) tail first, `legs` lists of (x, y, z, r) ending in a hand with toes
    ((palm), [(tip), ...]), the head at hc in the frame hm, half as wide as hs; the jaw opens by `gape`."""
    def fn(P):
        d = RZ.chain(P, [q[:3] for q in body], [max(0.05, q[3]) for q in body])
        for joints, toes in legs:
            k = joints[0][3] * 0.7
            d = RZ.smin(d, RZ.chain(P, [q[:3] for q in joints], [q[3] for q in joints], 0.25 * k), k)
            h = joints[-1]
            for t in toes:
                d = RZ.smin(d, RZ.cone(P, h[:3], t, h[3] * 0.62, h[3] * 0.42), 0.15 * k)
                d = np.minimum(d, RZ.ball(P, t, h[3] * 0.55))
        Q = (P - np.array(hc)) @ hm / hs
        h = RZ.ball(Q, (0, 0, 0.04), (1.0, 1.1, 0.48))
        h = RZ.smin(h, RZ.ball(Q, (0, 1.12 * snout, -0.02), (0.78 / snout ** 0.5, 1.28 * snout, 0.33 / snout ** 0.5)), 0.2)        # the long flat snout, blunt at its end
        for sx in (-1, 1):
            h = RZ.smin(h, RZ.ball(Q, (sx * 0.72, -0.5, 0.0), (0.42, 0.62, 0.4)), 0.12)
            h = RZ.smin(h, RZ.ball(Q, (sx * 0.62, 0.3, 0.42), (0.32, 0.4, 0.24)), 0.08)
        if gape < 0.1:
            return RZ.smin(d, h * hs, 0.5 * hs)
        h = RZ.smax(h, -(Q[..., 2] + 0.14 + 0.05 * np.abs(Q[..., 0])), 0.05)
        # the jaw, hinged at the back of the skull: as broad as the snout, deep at the hinge and the chin
        c, sn = math.cos(gape), math.sin(gape)
        y, z = Q[..., 1] + 0.45, Q[..., 2] + 0.2
        J = np.stack([Q[..., 0], y * c - z * sn, y * sn + z * c], -1)
        j = RZ.smax(RZ.ball(J, (0, 0.45 + 0.75 * snout, 0.0), (0.8 / snout ** 0.5, 0.2 + 1.22 * snout, 0.5)), J[..., 2] + 0.03, 0.05)
        return np.minimum(RZ.smin(d, h * hs, 0.5 * hs), RZ.smin(j * hs, d, 0.3 * hs))
    return fn


def salamander(body, legs, hc, fwd, hs, gape, step, tris, spots, mats, up=(0, 0, 1), snout=1.0):
    """Sculpts one salamander: spots [(centre, radius)] cut in clean, the undersides in the shade's tone, burning eyes
    and throat."""
    hm = head_frame(fwd, up)
    P = [q[:3] for q in body] + [q[:3] for j, t in legs for q in j] + [q for j, t in legs for q in t]
    lo = [min(q[i] for q in P + [hc]) - 2.4 * hs for i in range(3)]
    hi = [max(q[i] for q in P + [hc]) + 2.4 * hs for i in range(3)]
    sh = RZ.Shape(salamander_field(body, legs, hc, hm, hs, gape, snout), lo, hi, step, tris)

    def g(v):
        d = np.full(len(v), 99.0)
        for c, r in spots:
            d = np.minimum(d, np.sqrt(((v - np.array(c)) ** 2).sum(1)) - r)
        return d
    v, f, names = RZ.paint(sh.v, sh.f, [(mats[2], g)], mats[0])
    a, b, c = (v[f[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    names[(n[:, 2] < -0.35) & (names != mats[2])] = mats[1]
    tris_in(names, v, f)

    def at(q):
        return np.array(hc) + hm @ (np.array(q, float) * hs)
    M = Matrix([[*hm[i], 0] for i in range(3)] + [[0, 0, 0, 1]]).to_euler()
    for sx in (-1, 1):
        blob('zar2', at((sx * 0.79, 0.52, 0.4)), (0.12 * hs, 0.17 * hs, 0.1 * hs), 3, 9, M)
    if gape > 0.12:
        c, sn = math.cos(gape), math.sin(gape)

        def jaw(x, y, z):
            return at((x, y * c + z * sn - 0.45, -y * sn + z * c - 0.2))
        hull('zar', [at(q) for q in ((-0.6, -0.1, -0.1), (0.6, -0.1, -0.1), (-0.45, 0.45, -0.12), (0.45, 0.45, -0.12))] + [jaw(*q) for q in ((-0.5, 0.35, -0.06), (0.5, 0.35, -0.06), (-0.4, 0.75, -0.06), (0.4, 0.75, -0.06))])
        # the tongue on the jaw, its tip lifted; small pointed teeth along both jaws
        T = [(0.4, 0.4, 0.1), (0.95, 0.46, 0.1), (1.4, 0.38, 0.14), (1.72, 0.18, 0.26)]
        for (y0, w0, z0), (y1, w1, z1) in zip(T, T[1:]):
            hull('plama', [jaw(x, y, z) for y, w, zz in ((y0, w0, z0), (y1, w1, z1)) for x, z in ((-w, zz - 0.12), (w, zz - 0.12), (-0.6 * w, zz + 0.04), (0.6 * w, zz + 0.04))])
        w = 0.7 / snout ** 0.5
        for sx in (-1, 1):
            for k in (0.05, 0.3, 0.53, 0.74, 0.92):
                x, y = w * math.sqrt(1 - k * k), 1.12 * snout + 1.18 * snout * k
                limb('kosc', at((sx * x, y, -0.1)), at((sx * x * 1.02, y + 0.02, -0.27)), 0.062 * hs, 0.0, 3)
            for k in (0.12, 0.42, 0.68, 0.9):
                x, y = w * math.sqrt(1 - k * k), 0.45 + 0.75 * snout + (0.1 + 1.22 * snout) * k
                limb('kosc', jaw(sx * x, y, -0.08), jaw(sx * x * 1.02, y, 0.1), 0.06 * hs, 0.0, 3)
    else:       # a shut mouth: its dark line all round the snout, on the skin itself
        tree = sh.bvh()
        o = at((0, 0.55, 0))
        L = []
        for k in range(15):
            b = math.radians(-128 + 256 * k / 14)
            row = []
            for e in (-1, 1):
                u = np.array([math.sin(b), math.cos(b), 0])
                zz = -0.09 - 0.06 * math.cos(b * 0.5) + 0.1 * (abs(b) / 2.2) ** 3 + 0.028 * e
                far = at(np.array([0, 0.55, zz]) + u * 4)
                near = at(np.array([0, 0.55, zz]))
                hit = tree.ray_cast(Vector(far), Vector(near - far).normalized())[0]
                row.append(None if hit is None else hit + Vector(far - near).normalized() * 0.07)
            L.append((row, hm @ np.array([math.sin(b), math.cos(b), 0])))
        for (r0, u), (r1, _) in zip(L, L[1:]):
            if None not in r0 and None not in r1:
                face('czern', [tuple(r0[0]), tuple(r1[0]), tuple(r1[1]), tuple(r0[1])], tuple(u))
    return sh


BEAST = []          # the great one's body: (x, y, z, r), tail first


def beast_path():
    """The body lies up the geyser's west flank, the shoulders over the plaza; behind the hips the tail turns back under
    her and sweeps across the cone's front, so that the whole animal is seen from the way in."""
    def S(deg, z, off):
        a, t = math.radians(deg), (z / 58.4) ** 2
        d = cone_r(z) + off
        return (KX + 4.0 * t + d * math.cos(a), KY - 1.5 * t + d * math.sin(a), z)
    rows = []
    for deg, z, r in ((335, 6.9, 0.3), (321, 5.6, 0.75), (303, 5.5, 1.2), (283, 6.0, 1.6), (262, 6.8, 1.95), (241, 7.7, 2.15), (221, 8.9, 2.3),
                      (206, 10.9, 2.45), (201, 13.8, 2.75), (208, 16.7, 3.35), (222, 18.9, 3.4), (238, 20.8, 3.0), (255, 22.6, 3.0),
                      (273, 24.6, 3.4), (291, 26.4, 3.15)):
        rows.append((*S(deg, z, 0.62 * r), r))
    return S, rows


def beast():
    global G
    G = 'bestia'
    S, rows = beast_path()
    neck = rows[-1]
    hc = (neck[0] + 7.2, neck[1] - 2.6, neck[2] + 1.5)
    body = spline(rows + [(neck[0] + 3.6, neck[1] - 1.9, neck[2] + 1.0, 2.75), (*hc, 2.6)], 4)
    body = [np.array([*q[:3], q[3] * (1.05 if i % 2 else 0.95)]) for i, q in enumerate(body)]

    # the cone as it is built: the hands lie on its real skin
    P = [tuple(v.co) for b in BM['gejzer'].values() for f in b.faces for v in f.verts]
    N = [len(f.verts) for b in BM['gejzer'].values() for f in b.faces]
    at_ = [sum(N[:i]) for i in range(len(N))]
    tree = RZ.BVHTree.FromPolygons([Vector(p) for p in P], [tuple(range(a, a + n)) for a, n in zip(at_, N)])

    def skin(deg, z, off):
        a, b = Vector(S(deg, z, 14.0)), Vector(S(deg, z, -2.0))
        u = (b - a).normalized()
        hit = tree.ray_cast(a, u)[0]
        return tuple(hit - u * off) if hit else S(deg, z, off + 0.6)

    def leg(deg, z, turn, dz, r, hand=2.0):
        a, b, c = S(deg, z, 1.9), S(deg + turn * 0.45, z + dz * 0.6, 3.6), skin(deg + turn, z + dz, 0.45)
        toes = [skin(deg + turn + math.copysign(1, turn) * e[0] * hand, z + dz + e[1] * hand, 0.22) for e in ((3, 2.1), (13, 1.2), (15, -0.5), (6, -1.8))]
        return [(*a, r), (*b, r * 0.8), (*c, r * 0.62)], toes
    legs = [leg(274, 23.2, 34, -7.6, 1.7), leg(276, 26.8, -13, 9.6, 1.6), leg(212, 15.6, 42, -3.0, 1.9, 2.3), leg(216, 19.6, 12, 9.5, 1.75, 2.2)]
    rr = random.Random(5)
    spots = []
    for i in range(4, len(body) - 3, 2):
        x, y, z, r = body[i]
        o = np.array([x - KX, y - KY, 0]) / math.hypot(x - KX, y - KY)
        e = (1.05 if i % 4 else -0.1) + rr.uniform(-0.15, 0.15)
        spots.append(((x, y, z) + (o * math.cos(e) + np.array([0, 0, math.sin(e)])) * r * 0.98, max(1.0, r * rr.uniform(0.38, 0.54))))
    fwd = (0.83, -0.55, -0.16)
    hm = head_frame(fwd)
    for q, r in (((-0.35, -0.35, 0.62), 0.3), ((0.4, -0.2, 0.62), 0.26), ((0.0, 0.75, 0.45), 0.24), ((-0.95, -0.4, 0.1), 0.28), ((0.95, -0.5, 0.1), 0.28)):
        spots.append((np.array(hc) + hm @ (np.array(q) * 4.3), r * 4.3))
    salamander(body, legs, hc, fwd, 4.3, 0.27, 0.6, 1750, spots, ('bestia', 'bestia2', 'plama'), snout=0.8)
    BEAST[:] = [tuple(float(u) for u in q) for q in body] + [(*hc, 4.0)]
    LIGHTS.append(((hc[0] + 5.5, hc[1] - 4.5, hc[2] - 3.0), 260, (1.0, 0.5, 0.2)))


# ---------------------------------------------------------------- basalt: back cliff with the stairway, side cliffs
STAIR = []


def stair_path():
    """Columns winding up the back of the terraces: (x, y, top)."""
    n = 29
    a, D = math.radians(-27), 43.0
    out = []
    for i in range(n):
        t = i / (n - 1)
        D = 43.0 - 34.0 * t
        out.append((TX + D * math.cos(a), TY + min(1.0, 0.92 + 0.08 * (1 - t)) * D * math.sin(a), 1.2 + 38.0 * t))
        a += 2.65 / max(D, 9)
        # studs along the arc per column: about 2.65, the rise about 1.36
    return out


BURROWS = ((-51.5, -22.5, 1.25, 1.35), (-50.5, -9.5, 1.7, 1.5), (-51.0, 1.5, 1.1, 1.9), (-13.5, 41.5, 1.5, 0.2))


def cliffs():
    global G
    rr = random.Random(8)
    G = 'schody'
    global STAIR
    STAIR = stair_path()
    for k, (x, y, h) in enumerate(STAIR):
        a = math.atan2(y - TY, x - TX)
        for d, dh in ((0.0, 0.0), (3.3, rr.uniform(-0.25, 0.1))):          # two columns abreast, about 7 studs wide
            hexcol(x + d * math.cos(a), y + d * math.sin(a), h + dh, 2.3, 'bazalt2' if (k + (d > 0)) % 2 else 'bazalt', a, cap='bazalt3')

    def near_stair(x, y):
        return min((math.hypot(x - (sx + 1.6 * math.cos(math.atan2(sy - TY, sx - TX))), y - (sy + 1.6 * math.sin(math.atan2(sy - TY, sx - TX)))), sh)
                   for sx, sy, sh in STAIR)

    def put(x, y, h, r=2.95):
        for bx, by, s, rz in BURROWS:         # the dens run into the cliff
            u, v = (x - bx) * math.cos(rz) + (y - by) * math.sin(rz), -(x - bx) * math.sin(rz) + (y - by) * math.cos(rz)
            if abs(u) < 1.2 * s + r and -r < v < 2.0 * s + r:
                return
        m = ('bazalt', 'bazalt2', 'bazalt')[rr.randrange(3)]
        hexcol(x, y, h, r, m, math.pi / 6)
        if rr.random() < 0.12:
            cyl('popiol', (x, y, h - 0.05), r * 0.85, 0.35, 6, r * 0.5)
    G = 'klif_tyl'
    s = 5.7
    row = 0
    y = 47.0
    while y < 64:
        x = -64.0 + (s / 2 if row % 2 else 0)
        while x < 62:
            d, sh = near_stair(x, y)
            back = (y - 47) / 20
            # skyline: a saddle by the cone, the highest organ pipes between the cone and the terraces, falling east
            top = 9 + 27 * math.exp(-((x + 9) / 13) ** 2) + 13 * math.exp(-((x + 58) / 9) ** 2) + 9 * math.exp(-((x - 24) / 16) ** 2)
            top *= 0.62 + 0.5 * back
            edge = math.hypot(x / 66, y / 66)
            ok = edge < 1.12 and math.hypot(x - KX, y - KY) > 16.5 and (y > 53 or -20 < x < 6)
            if d < 5.4:
                ok = False
            if any(p.holds(x, y, -1) and p.h > top - 1 for p in POOLS):
                ok = False
            if ok and (x < 44 or y < 58):
                put(x, y, max(2.0, top * rr.uniform(0.74, 1.14)), 3.35)
            x += s
        y += s * 0.87
        row += 1
    # solid ground between the stair and the pools, stepping down from the upper pools
    for row in range(13):
        for k in range(14):
            x, y = TX - 32 + k * 5.0 + (2.5 if row % 2 else 0), 16 + row * 4.35
            d, sh = near_stair(x, y)
            a, dist = math.atan2(y - TY, x - TX), math.hypot(x - TX, y - TY)
            if d < 5.2 or d > 24 or any(p.holds(x, y, -1.2) for p in POOLS):
                continue
            sx, sy, _h = min(STAIR, key=lambda q: abs(math.atan2(q[1] - TY, q[0] - TX) - a))
            if dist < math.hypot(sx - TX, sy - TY) - 3 and -0.5 < a < 2.2:
                put(x, y, max(2.0, sh + rr.uniform(-1.5, 3.0)), 3.0)
    G = 'klif_boki'
    # west cliff over the burrows, east cliff behind the bathhouse
    for row in range(3):
        for k in range(13):
            y = -30 + k * 4.4 + (2.2 if row % 2 else 0)
            x = -55.5 - row * 4.6
            top = (11 + 15 * math.exp(-((y + 8) / 15) ** 2)) * (0.55 + 0.3 * row) * rr.uniform(0.85, 1.12)
            if y > 1 and row == 0:
                continue
            if y > 4 and row == 1:
                continue
            put(x, y, top)
    for row in range(2):
        for k in range(11):
            y = -50 + k * 4.4 + (2.2 if row % 2 else 0)
            x = 61.0 + row * 4.4
            top = (7 + 15 * math.exp(-((y + 44) / 9) ** 2) + 7 * math.exp(-((y + 14) / 9) ** 2)) * (0.7 + 0.35 * row) * rr.uniform(0.85, 1.1)
            put(x, y, top, 2.8)
    for k, (x, y, h) in enumerate(((56, -49, 9), (52, -51, 5.5), (56.5, -53, 13), (-51, -31, 7), (-54.5, -34, 12), (-60, -36, 16), (-64, -33, 21),
                                   (-58, -40, 9), (-63, -41, 13), (-63, -46.5, 8))):
        put(x, y, h)
    # fallen columns
    for x, y, rz, L in ((-22, 2, 0.5, 8), (50, -3.5, 2.7, 7), (-49, -21, 1.2, 6)):
        cyl('bazalt2', (x, y, 1.6), 1.9, L, 6, 1.9, (0, math.pi / 2, rz))


# ---------------------------------------------------------------- plaza of cracked ash clay, creeks
MEDAL = (0.0, -32.0)
STREAM = [(9.4, -12.4), (8.8, -14.4), (6.4, -16.6), (2.2, -17.9), (-3.0, -16.9), (-8.0, -17.5), (-11.6, -16.9), (-14.0, -15.8)]
SINK = (-16.0, -14.9)         # the stream ends in a small warm pool
CREEK = [(28.6, -11.6), (32.0, -9.4), (36.6, -9.2), (39.6, -10.8), (40.0, -13.6)]


def on_clay(x, y):
    return math.hypot(x, y + 30) < 17.5 or (abs(x) < 6.8 and -66 < y < -40) or (12 < x < 17.5 and abs(y + 28) < 6)


def line_dist(W, x, y):
    best = 99.0
    for (ax, ay), (bx, by) in zip(W, W[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t))
    return best


def slab_stone(c, m, edge, z, worn, z0=0.02):
    """One worn paving stone: a flat top with bevelled sides down into its joint."""
    cx, cy = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
    top = shrink(c, worn)
    for i in range(len(c)):
        j = (i + 1) % len(c)
        a, b = c[i], c[j]
        face(edge, [(*a, z0), (*b, z0), (*top[j], z), (*top[i], z)], (a[0] + b[0] - 2 * cx, a[1] + b[1] - 2 * cy, 0.6))
    face(m, [(*p, z) for p in top])


def creek(W, half, seed, fine=2):
    """A hot stream: a pale crust built up along both banks, a rusty shore, the water with a deep vein."""
    rr = random.Random(seed)
    P = [Vector(q[:2]) for q in spline([(*q, 0) for q in W], fine)]
    rows = []
    for i, p in enumerate(P):
        d = P[min(len(P) - 1, i + 1)] - P[max(0, i - 1)]
        n = Vector((-d.y, d.x)).normalized()
        k = half * rr.uniform(0.85, 1.2) * (0.62 + 0.38 * min(1.0, 2.5 * min(i, len(P) - 1 - i) / (len(P) - 1)))        # slimmer to both ends
        rows.append([(p.x + n.x * k * w, p.y + n.y * k * w, z) for w, z in ((-1.95, 0.02), (-1.35, 0.3), (-0.95, 0.13), (-0.4, 0.14), (0.4, 0.14), (0.95, 0.13), (1.35, 0.3), (1.95, 0.02))])
    for r0, r1 in zip(rows, rows[1:]):
        for k, m in enumerate(('trawertyn2', 'ochra', 'woda_g', 'woda_t', 'woda_g', 'ochra', 'trawertyn2')):
            face(m, [r0[k], r0[k + 1], r1[k + 1], r1[k]])


def puddle(x, y, r, seed, gates):
    """A small round pool in the ground with a worn crust round it, open towards the creeks (`gates`: directions)."""
    rr = random.Random(seed)
    n = 11
    A = [2 * math.pi * i / n for i in range(n)]
    k = [r * rr.uniform(0.88, 1.12) for _ in A]
    shut = [min(abs((a - g + math.pi) % (2 * math.pi) - math.pi) for g in gates) > 0.5 for a in A]
    L = [[(x + (q + e) * math.cos(a), y + (q + e) * math.sin(a), (z if w or z < 0.13 else 0.11)) for a, q, w in zip(A, k, shut)]
         for e, z in ((1.15, 0.02), (0.55, 0.34), (0.1, 0.125), (-0.55, 0.125))]
    for a_, b_, m in zip(L, L[1:], ('trawertyn2', 'ochra', 'woda_g')):
        quads(a_, b_, m, (0, 0, 1))
    face('woda_t', L[-1])


def plaza():
    global G
    G = 'plac'
    rr = random.Random(3)
    mx, my = MEDAL

    def site(x, y):
        return on_clay(x, y) and line_dist(STREAM, x, y) > 2.9 and math.hypot(x - MOS[0], y - MOS[1]) > 10.4 and not 7.0 < math.hypot(x - mx, y - my) < 11.4
    P = scatter(-20, 20, -68, -10, 4.1, site, 6)
    # the ring of the carved medallion keeps its own sites, so that the wild plates end cleanly at it
    ringd = [(mx + 9.3 * math.cos(2 * math.pi * i / 14), my + 9.3 * math.sin(2 * math.pi * i / 14)) for i in range(14)]
    out = scatter(-27, 27, -75, -3, 4.1, lambda x, y: not on_clay(x, y) or line_dist(STREAM, x, y) <= 2.9 or math.hypot(x - MOS[0], y - MOS[1]) <= 10.4, 7)
    C = cells(P + ringd + out, 7)
    for (x, y), c in zip(P, C):
        r = math.hypot(x - mx, y - my)
        edge = min(math.hypot(x - u, y - v) for u, v in out)
        if edge < 3.6 and rr.random() < 0.18:
            continue
        lim = lambda u, v: ((mx + (u - mx) * k, my + (v - my) * k) for k in [(min(1, 7.6 / max(0.1, math.hypot(u - mx, v - my))) if r < 9 else max(1, 10.9 / math.hypot(u - mx, v - my)))]).__next__()
        c = [lim(u, v) for u, v in c]
        if edge < 4.6:                   # the rim of the plaza: smaller, sunken, drowned in ash
            c = shrink(c, rr.uniform(0.35, 0.9))
        face('szczelina', [(u, v, 0.05) for u, v in shrink(c, -0.1)]) if edge >= 4.6 else None
        slab_stone(shrink(c, 0.16), ('glina', 'glina2', 'glina3')[rr.randrange(3)], 'glina2' if rr.random() < 0.5 else 'szczelina',
                   rr.uniform(0.2, 0.27) if edge > 4.6 else rr.uniform(0.12, 0.2), 0.34)
    for k in range(26):                  # stray stones on the bare ash round it
        a = rr.uniform(0, 6.28)
        x, y = 21.6 * math.cos(a), -30 + 21.6 * math.sin(a)
        if line_dist(STREAM, x, y) < 4 or math.hypot(x - ELITE[0], y - ELITE[1]) < 17.5 or y > -11 or min(math.hypot(x - u, y - v) for u, v in P) < 4.6 or (y < -44 and abs(x) < 12) or math.hypot(x - MOS[0], y - MOS[1]) < 9.6:
            continue
        q = rr.uniform(0.8, 1.5)
        P.append((x, y))
        slab_stone([(x + q * rr.uniform(0.8, 1.15) * math.cos(t), y + q * rr.uniform(0.8, 1.15) * math.sin(t)) for t in [2 * math.pi * i / 6 for i in range(6)]],
                   ('glina', 'glina2')[k % 2], 'glina2', rr.uniform(0.1, 0.18), 0.3)
    # the medallion: a ring of dressed stones, in it the salamander of the ash kingdom in low relief
    G = 'medalion'
    for i in range(18):
        a0, a1 = 2 * math.pi * (i + 0.05) / 18, 2 * math.pi * (i + 0.95) / 18
        c = [(mx + r * math.cos(a), my + r * math.sin(a)) for r, a in ((8.0, a0), (10.5, a0), (10.5, a1), (8.0, a1))]
        slab_stone(c, ('kamien2', 'kamien', 'kamien2')[i % 3], 'szczelina', 0.3 if i % 5 else 0.24, 0.2)
        if i % 3 == 1:
            a = (a0 + a1) / 2
            face('plama', [(mx + 9.25 * math.cos(a) + 0.55 * math.cos(a + t) * (1.3 if j % 2 == 0 else 0.7), my + 9.25 * math.sin(a) + 0.55 * math.sin(a + t) * (1.3 if j % 2 == 0 else 0.7), 0.35)
                           for j, t in enumerate((0, math.pi / 2, math.pi, 1.5 * math.pi))])
    # body: a curl like a hook, from the tail in the middle round to the head
    W = []
    for k in range(17):
        t = k / 16
        a = math.radians(-40 - 395 * t)
        d = 1.2 + 4.5 * min(1, t * 1.35) ** 0.9
        W.append((mx + d * math.cos(a), my + d * math.sin(a), 0.12 + 1.15 * math.sin(math.pi / 2 * min(1, t * 1.5)) ** 1.2 * (1 if t < 0.93 else 0.8)))
    rows = []
    for i, (x, y, w) in enumerate(W):
        q, p = W[max(0, i - 1)], W[min(len(W) - 1, i + 1)]
        n = Vector((-(p[1] - q[1]), p[0] - q[0])).normalized()
        rows.append([(x + n.x * w * e, y + n.y * w * e, z) for e, z in ((-1, 0.2), (-0.72, 0.42), (0.72, 0.42), (1, 0.2))])
    for r0, r1 in zip(rows, rows[1:]):
        for k, m in enumerate(('bestia2', 'bestia', 'bestia2')):
            face(m, [r0[k], r0[k + 1], r1[k + 1], r1[k]], (0, 0, 1))
    hx, hy, _ = W[-1]
    dx, dy = hx - W[-2][0], hy - W[-2][1]
    L = math.hypot(dx, dy)
    dx, dy = dx / L, dy / L

    def at(u, v):
        return (hx + dx * u - dy * v, hy + dy * u + dx * v)
    slab_stone([at(*q) for q in ((-0.3, -0.9), (0.5, -1.45), (1.5, -1.3), (2.6, -0.65), (2.6, 0.65), (1.5, 1.3), (0.5, 1.45), (-0.3, 0.9))], 'bestia', 'bestia2', 0.44, 0.25, 0.2)
    for v in (-0.75, 0.75):
        face('plama', [(*at(1.15 + 0.3 * math.cos(t), v + 0.3 * math.sin(t)), 0.48) for t in [2 * math.pi * i / 6 for i in range(6)]])
    for i in (4, 6, 8, 10, 12, 14):
        x, y, w = W[i]
        face('plama', [(x + 0.45 * w * math.cos(t), y + 0.45 * w * math.sin(t), 0.46) for t in [2 * math.pi * j / 6 for j in range(6)]])
    for i, sgn in ((7, 1), (7, -1), (13, 1), (13, -1)):        # legs with spread toes
        x, y, w = W[i]
        q, p = W[i - 1], W[i + 1]
        f = Vector((p[0] - q[0], p[1] - q[1])).normalized()
        n = Vector((-f.y, f.x)) * sgn
        a = Vector((x, y)) + n * w * 0.6
        k = a + n * (1.15 if sgn * 1 > 0 else 1.3) + f * 0.55
        hull('bestia2', [(*(a + f * e), z) for e in (-0.42, 0.42) for z in (0.18, 0.38)] + [(*(k + f * e), z) for e in (-0.3, 0.3) for z in (0.18, 0.36)])
        for e in (-0.7, 0.0, 0.7):
            u = (n * math.cos(e) + f * (math.sin(e) + 0.35)).normalized()
            hull('bestia2', [(*(k + Vector((-u.y, u.x)) * h), z) for h in (-0.16, 0.16) for z in (0.18, 0.34)] + [(*(k + u * 0.75), z) for z in (0.18, 0.3)])
    # the hot stream across the plaza to the lava crack, the warm creek to the bathhouse
    G = 'woda'
    creek(STREAM, 0.95, 4)
    puddle(*WASH[0], 1.9, 5, [math.atan2(STREAM[0][1] - WASH[0][1], STREAM[0][0] - WASH[0][0])])
    puddle(*SINK, 1.75, 6, [math.atan2(STREAM[-1][1] - SINK[1], STREAM[-1][0] - SINK[0])])
    creek(CREEK, 1.0, 5, 1)


# ---------------------------------------------------------------- basking slabs, burrows, eggs, skins
ROCK = (-33.0, -5.6)        # the Elite's basking rock


def ember_crack(P, w, z=0.29):
    """A glowing crack in the ground: a dark scorched edge, the ember in it, thinning to its ends."""
    V = [Vector(p) for p in P]
    n = len(V)
    A, B, C, D = [], [], [], []
    for i, p in enumerate(V):
        d = V[min(n - 1, i + 1)] - V[max(0, i - 1)]
        u = Vector((-d.y, d.x)).normalized()
        k = w * math.sin(math.pi * (i + 0.35) / (n - 0.3))
        for lst, e in ((A, -k - 0.28), (B, -k), (C, k), (D, k + 0.28)):
            lst.append((p.x + u.x * e, p.y + u.y * e))
    for i in range(n - 1):
        face('obsydian2', [(*A[i], z - 0.015), (*D[i], z - 0.015), (*D[i + 1], z - 0.015), (*A[i + 1], z - 0.015)])
        face('zar' if i % 2 else 'zar2', [(*B[i], z + 0.015), (*C[i], z + 0.015), (*C[i + 1], z + 0.015), (*B[i + 1], z + 0.015)])


def basking():
    """The slabs over the embers, rising step by step to the great smooth rock the Elite lies on; its ground before it
    paved by the same basalt, cracked and glowing towards the rock (all of it level)."""
    global G
    G = 'plyty'
    rr = random.Random(12)
    for (cx, cy, rad, seed) in ((-34.0, -7.0, 10.5, 1), (-31.0, 10.0, 5.0, 2)):
        def ins(x, y):
            return math.hypot((x - cx) / 1.2, y - cy) < rad
        P = scatter(cx - rad * 1.3, cx + rad * 1.3, cy - rad, cy + rad, 5.6, ins, seed)
        ring = scatter(cx - rad * 2, cx + rad * 2, cy - rad * 1.7, cy + rad * 1.7, 5.6, lambda x, y: not ins(x, y), seed + 50)
        for (x, y), c in zip(P, cells(P + ring, 9)):
            edge = min(math.hypot(x - u, y - v) for u, v in ring) < 6.6
            if math.hypot(x - ROCK[0], (y - ROCK[1]) * 1.3) < 4.4:        # the rock stands there
                face('zar', [(u, v, 0.1) for u, v in shrink(c, -0.4)])
                continue
            face('szczelina' if edge else 'zar', [(u, v, 0.07 if edge else 0.1) for u, v in shrink(c, 0.5 if edge else -0.45)])
            q, q2 = shrink(c, 0.55), shrink(c, 1.05)
            h = rr.uniform(0.5, 0.9) if edge else rr.uniform(1.5, 1.9)
            tx, ty = rr.uniform(-0.05, 0.05), rr.uniform(-0.05, 0.05)

            def top(u, v):
                return h + (u - x) * tx + (v - y) * ty
            m = ('bazalt', 'bazalt2', 'bazalt')[rr.randrange(3)]
            for i in range(len(q)):
                j = (i + 1) % len(q)
                o = (q[i][0] + q[j][0] - 2 * x, q[i][1] + q[j][1] - 2 * y, 0)
                face('bazalt4', [(*q[i], 0), (*q[j], 0), (*q[j], top(*q[j]) - 0.3), (*q[i], top(*q[i]) - 0.3)], o)
                face('bazalt3', [(*q[i], top(*q[i]) - 0.3), (*q[j], top(*q[j]) - 0.3), (*q2[j], top(*q2[j])), (*q2[i], top(*q2[i]))], (*o[:2], 2))
            face(m, [(u, v, top(u, v)) for u, v in q2])
            TOPS.append((x, y, sum(math.hypot(u - x, v - y) for u, v in q2) / len(q2), h))
        LIGHTS.append(((cx, cy, 3.0), 160, (1.0, 0.45, 0.18)))
    # the Elite's ground
    G = 'elita'
    ex, ey = ELITE
    P = scatter(ex - 16, ex + 16, ey - 16, ey + 16, 5.0, lambda x, y: math.hypot(x - ex, y - ey) < 14.5, 21)
    ring = scatter(ex - 26, ex + 26, ey - 26, ey + 26, 5.0, lambda x, y: math.hypot(x - ex, y - ey) >= 14.5, 22)
    for (x, y), c in zip(P, cells(P + ring, 8)):
        d = math.hypot(x - ex, y - ey)
        if d > 10.5 and rr.random() < 0.22:
            continue
        c = shrink(c, 0.18 if d < 10.5 else rr.uniform(0.4, 1.1))
        if d < 12:
            face('szczelina', [(u, v, 0.06) for u, v in shrink(c, -0.16)])
        slab_stone(c, ('bazalt', 'bazalt2', 'bazalt')[rr.randrange(3)], 'bazalt4' if rr.random() < 0.6 else 'bazalt3', rr.uniform(0.18, 0.26) if d < 10.5 else rr.uniform(0.13, 0.2), 0.36)
    for P, w in (([(-31.0, -15.4), (-32.6, -17.6), (-31.4, -20.0), (-33.0, -22.6)], 0.34), ([(-38.6, -15.8), (-39.4, -18.4), (-38.0, -20.6)], 0.3), ([(-44.5, -19.5), (-46.6, -23.0), (-45.8, -26.4), (-47.8, -29.6)], 0.32), ([(-21.4, -18.6), (-20.2, -21.2), (-19.4, -24.6), (-17.6, -28.6)], 0.42),
                 ([(-25.0, -13.9), (-23.6, -12.6), (-22.8, -10.4), (-23.2, -7.8)], 0.42), ([(-46.6, -0.4), (-44.6, 3.0), (-46.0, 6.6)], 0.3),
                 ([(-50.4, -16.6), (-47.4, -15.8), (-45.4, -13.6)], 0.3), ([(18.6, -62.6), (16.4, -64.0), (17.0, -66.0)], 0.22), ([(-16.8, -63.0), (-19.6, -62.4), (-22.0, -63.6)], 0.24),
                 ([(52.4, -46.0), (49.8, -44.4), (49.0, -41.8)], 0.26)):
        ember_crack(P, w * 0.72)
    # where the hot rock meets the stream's pool it has cooled: a crust of black plates, no glow
    rr = random.Random(33)
    for x, y, r in ((-21.4, -16.4, 1.5), (-19.8, -17.6, 1.0), (-20.4, -14.3, 1.2), (-22.6, -14.6, 0.9), (-18.6, -18.9, 0.7), (-21.0, -12.2, 0.8)):
        a0 = rr.uniform(0, 6)
        C = [(x + r * rr.uniform(0.8, 1.15) * math.cos(a0 + math.pi * i / 3), y + r * rr.uniform(0.8, 1.15) * math.sin(a0 + math.pi * i / 3)) for i in range(6)]
        slab_stone(C, 'bazalt4', 'obsydian2', rr.uniform(0.32, 0.55), 0.3)


CRACKS = (((-8.2, 0.6), (-2.6, -0.6)), ((-2.6, -0.6), (0.6, 0.9)), ((0.6, 0.9), (8.2, 0.2)), ((0.6, 0.9), (1.8, 5.6)), ((-2.6, -0.6), (-3.8, -5.6)))
TOPS = []           # the slabs' walked tops: (x, y, reach, height)
ELITE = (-32.0, -32.0)


def basking_rock():
    """The great rock: a long basalt back worn smooth, tilted to the sun and the ground before it, split by glowing cracks;
    over it the whole shed skin of a huge salamander, beside it her clutch in warm cinders."""
    global G
    G = 'skala_elity'
    x0, y0 = ROCK

    def fn(P):
        Q = RZ.rot(P, (x0, y0, 0), 0, 0, 0.12)
        top = 3.0 + 0.16 * Q[..., 1] - 0.05 * Q[..., 0] + 0.012 * Q[..., 0] ** 2 * (Q[..., 1] > -99)
        d = RZ.slab(Q - np.array([0, 0, -1.0]), (7.6, 4.9, 9.0), 1.6)
        d = RZ.smax(d, (Q[..., 2] - top) * 0.95, 0.5)
        for (a, b), (u, v) in CRACKS:
            ab = np.array([u - a, v - b])
            t = np.clip(((Q[..., 0] - a) * ab[0] + (Q[..., 1] - b) * ab[1]) / (ab @ ab), 0, 1)
            w = np.sqrt((Q[..., 0] - a - t * ab[0]) ** 2 + (Q[..., 1] - b - t * ab[1]) ** 2) - 0.02
            d = RZ.smax(d, np.minimum(0.55 - w, Q[..., 2] - (top - 1.2)), 0.1)
        return d + 0.12 * RZ.noise(P, 0.5, 3)
    def groove(m):
        Q = RZ.rot(m, (x0, y0, 0), 0, 0, 0.12)
        return np.min([np.linalg.norm(Q[:, :2] - (np.array(a) + np.clip(((Q[:, :2] - np.array(a)) @ (np.array(b) - a)) / ((np.array(b) - a) @ (np.array(b) - a)), 0, 1)[:, None] * (np.array(b) - a)), axis=1) for a, b in CRACKS], 0)
    s = RZ.Shape(fn, (x0 - 11, y0 - 7.5, -0.6), (x0 + 9.5, y0 + 7.5, 7.0), 0.42, 640)
    m, n, _ = s.tone(0.8)
    names = np.where(n[:, 2] > 0.75, 'bazalt2', np.where(n[:, 2] > 0.3, 'bazalt3', np.where(n[:, 0] + n[:, 1] > 0.2, 'bazalt', 'bazalt4')))
    names[(n[:, 2] > 0.55) & (groove(m) < 0.42)] = 'zar'       # the bottoms of the cracks
    tris_in(list(names), s.v, s.f)
    tree = s.bvh()

    def floor(x, y):
        """the rock's skin under a point (the smallest patch round it, so that nothing pokes through)"""
        z = [h[0].z for h in (tree.ray_cast(Vector((x + u, y + v, 30)), Vector((0, 0, -1))) for u, v in ((0, 0), (0.35, 0), (-0.35, 0), (0, 0.35), (0, -0.35))) if h[0]]
        return max(z) if z else 0.05
    G = 'gniazda'
    shed_skin(ROCK[0] + 5.2, ROCK[1] - 1.4, 1.35, 2.75, -0.2, floor)
    LIGHTS.append(((x0, y0 - 5, 4.5), 200, (1.0, 0.45, 0.18)))


def burrow(x, y, s, rz, seed):
    """Arched den mouth with warm light inside; the mouth looks along local -Y."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        A = [math.pi * i / 8 for i in range(9)]

        def arch(w, h, d, jit=0.0):
            return [(w * s * math.cos(a) * (1 + rr.uniform(-jit, jit)), d * s, h * s * math.sin(a) * (1 + rr.uniform(-jit, jit)) - (0.1 if i in (0, 8) else 0)) for i, a in enumerate(A)]

        def band(P, Q, m, inward=False):
            for i in range(8):
                a = (A[i] + A[i + 1]) / 2
                v = (math.cos(a), 0, math.sin(a))
                face(m if isinstance(m, str) else m[i % len(m)], (P[i], P[i + 1], Q[i + 1], Q[i]), tuple(-c for c in v) if inward is True else inward or v)
        body = [arch(2.75, 2.9, -0.3, 0.05), arch(3.15, 3.3, 1.9, 0.05), arch(2.2, 2.4, 4.3)]
        band(body[0], body[1], ('bazalt', 'bazalt2', 'bazalt'))
        band(body[1], body[2], ('bazalt', 'bazalt4'))
        mouth, mid, end = arch(1.6, 2.05, -0.45), arch(1.4, 1.8, 0.6), arch(1.12, 1.4, 1.75)
        band(body[0], mouth, 'bazalt4', (0, -1, 0))
        band(mouth, mid, ('czern', 'obsydian2'), True)
        band(mid, end, 'obsydian2', True)
        face('zar', end, (0, -1, 0))              # the glow far back in the hole, a hotter heart in it
        face('zar2', [(p[0] * 0.62 + 0.1 * s, p[1] - 0.06 * s, max(0.02, p[2] * 0.42 * rr.uniform(0.55, 1.2))) for p in end], (0, -1, 0))
        # the trodden floor, warm at the back, running out into a tongue of ash
        face('szczelina', [(-1.6 * s, -0.5 * s, 0.1), (1.6 * s, -0.5 * s, 0.1), (1.35 * s, 0.6 * s, 0.14), (-1.35 * s, 0.6 * s, 0.14)])
        face('rdza', [(-1.35 * s, 0.6 * s, 0.14), (1.35 * s, 0.6 * s, 0.14), (1.1 * s, 1.75 * s, 0.2), (-1.1 * s, 1.75 * s, 0.2)])
        face('szczelina', [(1.6 * s, -0.5 * s, 0.1), (-1.6 * s, -0.5 * s, 0.1), (-1.9 * s, -1.3 * s, 0.08), (-0.9 * s, -2.1 * s, 0.07), (0.5 * s, -2.5 * s, 0.07), (1.4 * s, -1.6 * s, 0.08)])
        for i in range(7):          # stones of unlike size round the mouth, lapping over its edge
            a = math.pi * (i + rr.uniform(-0.25, 0.25)) / 6
            k = rr.uniform(0.5, 0.75) + (0.3 if i in (0, 6) else 0.12 if i in (3, 4) else -0.1)
            rock(('bazalt3', 'bazalt2', 'bazalt')[(i + seed) % 3], (1.85 * s * math.cos(a), -0.6 * s, 2.3 * s * max(0.0, math.sin(a)) + 0.2), (k * s, 0.75 * s, k * s * 0.95), seed * 9 + i, 9)
        for cx, cy, k in ((0.75, -1.1, 0.3), (-0.9, -1.45, 0.24), (0.1, -1.9, 0.2)):
            rock('obsydian2', (cx * s, cy * s, 0.12), (k * s, k * s, k * s), seed + int(cy * 10), 7)
        LIGHTS.append((tuple(XF @ Vector((0, 0.3 * s, 1.0 * s))), 70 * s, (1.0, 0.5, 0.2)))


def egg(x, y, z, s, m, rot):
    n = 7
    M = mtx((x, y, z), rot)
    pts = []
    for t, r in ((0.0, 0.45), (0.45, 0.93), (1.0, 0.72), (1.4, 0.22)):
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append((r * s * math.cos(a), r * s * math.sin(a), t * s * 1.7))
    hull(m, pts, M)


def clutch(x, y, s, seed, n=5):
    rr = random.Random(seed)
    m = 9
    for i in range(m):      # nest ring of warm stones and cinders
        a = 2 * math.pi * i / m
        rock('bazalt3' if i % 3 else 'siarka2', (x + 3.3 * s * math.cos(a), y + 3.3 * s * math.sin(a), 0.25), (1.25 * s, 0.85 * s, 0.75 * s), seed * 7 + i, 7)
    face('szczelina', [(x + 3.1 * s * math.cos(2 * math.pi * i / m), y + 3.1 * s * math.sin(2 * math.pi * i / m), 0.14) for i in range(m)])
    for i in range(n):
        a = 2 * math.pi * i / (n - 1) + 0.4
        d = 0 if i == n - 1 else 1.6 * s
        egg(x + d * math.cos(a), y + d * math.sin(a), 0.1, s * rr.uniform(0.85, 1.05) * (1.25 if i == n - 1 else 1),
            'jajo' if i % 2 else 'jajo2', (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), rr.uniform(0, 3)))
    LIGHTS.append(((x, y, 4.0 * s), 50, (1.0, 0.55, 0.25)))


def shed_skin(x, y, s, rz, bend, floor):
    """Dry papery skin of a big salamander, lying where it was left: every rib of it follows the ground `floor`(x, y)
    under it, the edges down on it, the empty back a little puffed; four limp legs."""
    W = spline([(w,) for w in (0.3, 0.8, 0.62, 0.95, 1.15, 1.05, 0.7, 0.45, 0.24, 0.05)], 2)
    a, L = rz, []
    px, py = x, y
    for i, (w,) in enumerate(W):
        w = max(0.05, float(w)) * s
        u = (-math.sin(a), math.cos(a))
        row = []
        for e, lift in ((-1.0, 0.02), (-0.62, 0.3), (0.0, 0.44 if i % 2 else 0.34), (0.62, 0.3), (1.0, 0.02)):
            q = (px + u[0] * e * w, py + u[1] * e * w)
            row.append([*q, floor(*q) + 0.03 + lift * (0.35 * s + 0.4 * w)])
        L.append((row, a, w))
        px += 0.6 * s * math.cos(a)
        py += 0.6 * s * math.sin(a)
        a += bend / 2
    for i, ((r0, _, _), (r1, _, _)) in enumerate(zip(L, L[1:])):
        for k in range(4):
            face('wylinka2' if i % 5 == 2 or (i + k) % 7 == 0 else 'wylinka', [r0[k], r0[k + 1], r1[k + 1], r1[k]], (0, 0, 1))
    for i, sgn in ((6, 1), (6, -1), (11, 1), (11, -1)):
        row, a, w = L[i]
        b = a + sgn * (1.15 if i == 6 else 1.9)
        p = Vector(row[4 if sgn > 0 else 0][:2]) - Vector((math.cos(b), math.sin(b))) * 0.3 * s
        pts = []
        for k in range(4):
            pts.append((p.x, p.y, (0.34, 0.26, 0.24, 0.4)[k] * s))
            p = p + Vector((math.cos(b), math.sin(b))) * 0.62 * s
            b += sgn * (-0.35 if k else 0.1)
        rows = []
        for k, (qx, qy, h) in enumerate(pts):
            c, d = pts[min(3, k + 1)], pts[max(0, k - 1)]
            n = Vector((-(c[1] - d[1]), c[0] - d[0])).normalized()
            rows.append([(qx + n.x * h * e, qy + n.y * h * e, floor(qx + n.x * h * e, qy + n.y * h * e) + 0.04 + z) for e, z in ((-1, 0), (0, 0.2 * s), (1, 0))])
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(2):
                face('wylinka' if i == 6 else 'wylinka2', [r0[k], r0[k + 1], r1[k + 1], r1[k]], (0, 0, 1))


def life():
    global G
    G = 'gniazda'
    for k, (x, y, s, rz) in enumerate(BURROWS):
        burrow(x, y, s, rz, 60 + k)
    for k, (x, y, s, n) in enumerate(((-45.8, -9.4, 1.2, 6), (-17.0, -7.0, 1.0, 5), (54.0, 7.5, 1.0, 4))):
        clutch(x, y, s, 80 + k, n)
    shed_skin(-23.4, -21.4, 0.9, 2.6, -0.28, lambda x, y: 0.05)
    shed_skin(20.5, -44.0, 0.8, 1.2, 0.25, lambda x, y: 0.05)
    G = 'detale'
    rr = random.Random(15)
    # scorched reeds by the water and the creek
    for k, (x, y) in enumerate(((-12.8, -10.9), (-9, -5), (3.4, -10.6), (18, -11), (35, -5.6), (57, 14))):
        for i in range(4):
            a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 1.7)
            p = Vector((x + d * math.cos(a), y + d * math.sin(a), -0.2))
            q = p + Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), rr.uniform(2.6, 5.4)))
            limb('trzcina' if i % 2 else 'trzcina2', p, q, 0.16, 0.05, 3)
            if i % 3 == 0:
                limb('trzcina', q - Vector((0, 0, 0.2)), q + (q - p).normalized() * 1.1, 0.26, 0.18, 5)
    for k, (x, y, r) in enumerate(((-17, -1, 2.6), (-6, -7.5, 2.2), (31, -4.6, 2.4), (47, 4, 2.8), (-57, 21.5, 3.6), (-43, 12.5, 3.0), (-18.5, 12, 3.0),
                                   (56, 26, 2.6), (59, 30, 2.8), (-51, 12, 2.2), (-13, 12.5, 2.4), (-60, 30, 3.0))):
        crust(x, y, r, 300 + k, 'siarka' if k % 3 else 'siarka2')
    for k, (x, y, s) in enumerate(((-58, 4, 2.6), (-19, -47, 2.2), (22, -52, 2.6), (54.5, -44.5, 1.9), (-22, 48.5, 2.0), (61, 20, 2.4), (-61, 24, 2.2))):
        shards(x, y, s, 400 + k)
    for k, (x, y, L, W, h, rz) in enumerate(((36, -56, 10, 4, 2.4, 0.2), (63, 6, 6, 3, 2.0, 1.4), (-63, -56, 6, 4, 2.4, 0.8), (61, 46, 6, 4, 3, 0.8))):
        ash_drift((x, y, 0), L, W, h, rz, 700 + k)


# ---------------------------------------------------------------- bathhouse of the ash kingdom
def column(x, y, z0, h, broken=False, seed=0):
    rr = random.Random(seed)
    box('kamien2', (x, y, z0 + 0.3), (3.0, 3.0, 0.6))
    cyl('kamien', (x, y, z0 + 0.6), 1.3, 0.6, 10, 1.05)
    cyl('kamien3', (x, y, z0 + 1.2), 1.0, 1.7, 10, 0.98)
    cyl('kafel2', (x, y, z0 + 2.9), 1.03, 0.5, 10)
    if broken:
        hull('kamien3', [(x + r * math.cos(a), y + r * math.sin(a), z) for i in range(10) for a in [2 * math.pi * (i + 0.5) / 10]
                         for r, z in ((0.96, z0 + 3.4), (0.92, z0 + max(3.6, h * (0.88 + 0.12 * math.sin(a + seed))) + rr.uniform(-0.2, 0.2)))])
        return
    cyl('kamien3', (x, y, z0 + 3.4), 0.96, h - 5.6, 10, 0.86)
    cyl('kafel2', (x, y, z0 + h - 2.2), 0.92, 0.4, 10)
    cyl('kamien', (x, y, z0 + h - 1.8), 0.88, 1.1, 8, 1.6)      # flaring capital like a flame bowl
    box('kamien2', (x, y, z0 + h - 0.35), (3.3, 3.3, 0.7))


def brazier(x, y, z0, h=3.0, power=170):
    """Bronze fire bowl on a stone foot, held by three clawed legs; coals and three tongues of fire."""
    cyl('kamien2', (x, y, z0 - 0.2), 1.25, 0.55, 8, 1.1)
    cyl('kamien', (x, y, z0 + 0.35), 0.7, h - 0.9, 6, 0.45)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        c, sn = math.cos(a), math.sin(a)
        limb('braz', (x + 0.95 * c, y + 0.95 * sn, z0 + 0.3), (x + 0.6 * c, y + 0.6 * sn, z0 + h * 0.55), 0.17, 0.12, 3)
        limb('braz', (x + 0.6 * c, y + 0.6 * sn, z0 + h * 0.55), (x + 1.3 * c, y + 1.3 * sn, z0 + h + 0.7), 0.12, 0.17, 3)
    cyl('braz', (x, y, z0 + h - 0.55), 0.5, 0.95, 8, 1.35)
    cyl('kamien2', (x, y, z0 + h + 0.4), 1.5, 0.28, 8, 1.42)
    cyl('zar', (x, y, z0 + h + 0.6), 1.15, 0.35, 7, 0.75)
    for dx, dy, r, t in ((0, 0.1, 0.5, 1.9), (0.5, -0.2, 0.32, 1.2), (-0.45, -0.25, 0.34, 1.35)):
        limb('zar2' if r > 0.4 else 'zar', (x + dx, y + dy, z0 + h + 0.8), (x + dx * 1.3 + 0.12, y + dy, z0 + h + 0.8 + t), r, 0.0, 5)
    LIGHTS.append((tuple(XF @ Vector((x, y, z0 + h + 2.4))), power, (1.0, 0.6, 0.28)))


BATH = (42.0, -28.0)
MOS = (24.0, -28.0)


def bathhouse():
    global G
    G = 'laznia'
    rr = random.Random(31)
    with place((*BATH, 0), rz=-math.pi / 2):
        # podium round the bath (front = local -Y, towards the plaza)
        X, Y0, Y1 = 15.0, -12.5, 12.0
        bx, b0, b1 = 6.5, -3.0, 7.5
        boxr('kamien2', -X, X, Y0, b0, -0.6, 1.0)
        boxr('kamien2', -X, X, b1, Y1, -0.6, 1.0)
        boxr('kamien2', -X, -bx, b0, b1, -0.6, 1.0)
        boxr('kamien2', bx, X, b0, b1, -0.6, 1.0)
        boxr('kamien', -X + 3, X - 5, Y0 - 1.6, Y0, -0.6, 0.5)
        # kerb (one stone gone) and the water
        for sy, yy in ((-1, b0), (1, b1)):
            for i in range(4):
                if sy < 0 and i == 1:
                    continue
                boxr('kamien3', -bx + i * bx / 2 + 0.06, -bx + (i + 1) * bx / 2 - 0.06, yy - 0.6, yy + 0.6, 0.9, 1.6)
        for sx in (-1, 1):
            for i in range(3):
                L = (b1 - b0 - 1.2) / 3
                boxr('kamien3', sx * bx - 0.6, sx * bx + 0.6, b0 + 0.6 + i * L + 0.05, b0 + 0.6 + (i + 1) * L - 0.05, 0.9, 1.6)
        R0 = [(bx, b0), (bx, b1), (-bx, b1), (-bx, b0)]
        my = (b0 + b1) / 2
        prev = R0
        for k, m in ((0.9, 'ochra'), (0.62, 'woda_g')):
            cur = [(x * k, my + (y - my) * k) for x, y in R0]
            quads([(*p, 0.75) for p in prev], [(*p, 0.75) for p in cur], m, (0, 0, 1))
            prev = cur
        face('woda_t', [(*p, 0.75) for p in prev])
        LIGHTS.append((tuple(XF @ Vector((0, my, 3))), 120, (0.45, 0.95, 0.9)))
        # tiled border of triangles round the bath, many gone
        def tri_row(x0, x1, y, up):
            n = int(abs(x1 - x0) / 1.1)
            for i in range(n):
                if rr.random() < 0.3:
                    continue
                a = x0 + (x1 - x0) * i / n
                b = x0 + (x1 - x0) * (i + 1) / n
                face(('kafel', 'kafel3', 'kafel2', 'kafel4')[i % 4], [(a, y, 1.06), (b, y, 1.06), ((a + b) / 2, y + up, 1.06)])
        tri_row(-9, 9, b0 - 2.6, 1.2)
        tri_row(-9, 9, b0 - 2.8, -1.2)
        # front colonnade: three stand with their beam, three are broken
        H = 11.5
        for i, x in enumerate((-13.0, -8.2, -3.4, 3.4, 8.2, 13.0)):
            column(x, Y0 + 2.0, 1.0, H if i < 3 else (7.4, 3.8, 5.6)[i - 3], i >= 3, i)
        boxr('kamien', -14.6, -1.9, Y0 + 0.7, Y0 + 3.3, 1.0 + H, 2.5 + H)
        hull('kamien3', [(x, y, z) for x, z in ((-15.0, 2.5 + H), (-1.4, 2.5 + H), (-15.0, 3.3 + H), (-2.6, 3.3 + H)) for y in (Y0 + 0.3, Y0 + 3.7)])
        for i in range(7):     # frieze of invented flame-drops
            x = -13.8 + i * 1.85
            face('kafel' if i % 2 else 'kafel3', [(x - 0.5, Y0 + 0.66, 1.35 + H), (x + 0.5, Y0 + 0.66, 1.35 + H), (x + 0.12, Y0 + 0.66, 2.3 + H)], (0, -1, 0))
        for k, (x, y, L, a) in enumerate(((5.6, -17.5, 2.6, 0.25), (9.2, -16.6, 2.4, 0.05), (12.4, -17.6, 2.0, 0.6))):     # fallen drums
            cyl('kamien3', (x, y, 0.95), 0.98, L, 10, 0.95, (0, math.pi / 2, a))
        hull('kamien', [(x + 15.0, y - 13.6, z) for x, y, z in ((-1.7, -1.2, 0), (1.5, -1.4, 0), (1.6, 1.2, 0), (-1.5, 1.4, 0), (-1.3, -0.9, 1.1), (1.2, -1.0, 1.7), (1.3, 0.9, 1.5), (-1.1, 1.0, 1.0))])
        # side walls: broken courses with one arched niche each
        for sx, prof in ((-1, (9.5, 9.0, 7.4, 6.2)), (1, (3.0, 4.6, 5.2, 7.8))):
            for i, h in enumerate(prof):
                y0 = -4.0 + i * 4.0
                boxr('kamien' if i % 2 else 'kamien2', sx * 14.2 - 0.8, sx * 14.2 + 0.8, y0, y0 + 4.0, 1.0, 1.0 + h)
                boxr('kamien3', sx * 14.2 - 0.95, sx * 14.2 + 0.95, y0 + rr.uniform(0, 1), y0 + 3.6, 1.0 + h, 1.7 + h)
                if h > 6:
                    f = [(sx * 13.35, y0 + 2 + 1.0 * math.cos(a), 3.2 + (2.0 if s_ else 0) + (1.0 * math.sin(a) if s_ else 0)) for a, s_ in
                         ((0, 0), (0, 1), (0.8, 1), (math.pi / 2, 1), (2.34, 1), (math.pi, 1), (math.pi, 0))]
                    face('kafel2', f, (-sx, 0, 0))
        # apse with a broken half dome behind the bath
        cy, ro, ri, n = 11.0, 9.0, 7.7, 9
        hs = [9.6, 9.6, 9.6, 9.6, 9.6, 8.2, 6.0, 4.2, 2.8]
        seg = lambda i: (math.pi * (1 - i / n))
        for i in range(n):
            a0, a1 = seg(i), seg(i + 1)
            pts = [(r * math.cos(a), cy + r * math.sin(a), z) for r in (ri, ro) for a in (a0, a1) for z in (0.2, 1.0 + hs[i])]
            hull('kamien' if i % 2 else 'kamien2', pts)
            am = (a0 + a1) / 2
            if hs[i] > 7:
                hull('kamien3', [(r * math.cos(a), cy + r * math.sin(a), 1.0 + hs[i] + z) for r in (ri - 0.3, ro + 0.4) for a in (a0, a1) for z in (-0.7, 0.0)])
                c = Vector(((ri - 0.06) * math.cos(am), cy + (ri - 0.06) * math.sin(am), 0))
                t = Vector((-math.sin(am), math.cos(am), 0))
                face('kafel' if i % 2 else 'kafel3', [tuple(c + t * u + Vector((0, 0, z))) for u, z in ((-0.7, 3.0), (0.7, 3.0), (0.7, 5.6), (0, 6.8), (-0.7, 5.6))],
                     (-math.cos(am), -math.sin(am), 0))
        for i in range(5):       # dome shell in two rings
            a0, a1 = seg(i), seg(i + 1)
            for j in range(3 if i < 3 else 2 if i == 3 else 1):
                e0, e1 = j * 0.42, (j + 1) * 0.42 - (0.12 if (i == 4 or (i == 2 and j == 2)) else 0)
                pts = [(r * math.cos(e) * math.cos(a), cy + r * math.cos(e) * math.sin(a), 1.0 + 9.6 + r * 0.92 * math.sin(e))
                       for r in (ri + 0.1, ro) for a in (a0, a1) for e in (e0, e1)]
                hull(('kamien3', 'kamien', 'kafel2')[(i + j) % 2 if j < 2 else 2], pts)
        # rubble of the dome
        for k, (x, y, s) in enumerate(((6.0, 9.4, 1.5), (9.0, 12.6, 1.8), (11.2, 9.0, 1.2), (9.4, 5.2, 0.9), (16.8, 14.0, 1.6), (17.4, 3.0, 1.1), (12.5, 16.2, 1.4))):
            rock('kamien' if k % 2 else 'kamien3', (x, y, (1.0 if abs(x) < 14 and y < 12 else 0) + s * 0.4), (s * 1.2, s, s * 0.8), 90 + k, 9)
        brazier(-10.6, -14.6, 0.0, 3.2)
        brazier(10.2, -5.6, 1.0, 2.6)
        # spout: a stone salamander head pouring into the bath
        hull('kamien3', [(x, y, z) for x, y, z in ((-1.1, 11, 1.0), (1.1, 11, 1.0), (-1.1, 11, 3.6), (1.1, 11, 3.6), (-0.8, 8.4, 2.4), (0.8, 8.4, 2.4), (-0.6, 8.2, 3.0), (0.6, 8.2, 3.0), (-1.2, 9.8, 1.0), (1.2, 9.8, 1.0))])
        for z0, z1, y0, y1 in ((2.5, 2.2, 8.3, 7.4), (2.2, 0.8, 7.4, 6.9)):
            face('woda_t', [(-0.5, y0, z0), (0.5, y0, z0), (0.5, y1, z1), (-0.5, y1, z1)], (0, -0.6, 1))
    # round mosaic before the steps: spiralling bands of tiles (invented), a bite broken out of it
    G = 'mozaika'
    mx, my = MOS
    face('kamien2', [(mx + 7.6 * math.cos(2 * math.pi * i / 24), my + 7.6 * math.sin(2 * math.pi * i / 24), 0.08) for i in range(24)])
    rings = [0.0, 1.3, 2.6, 3.9, 5.2, 6.5, 7.2]
    N = 24
    cols = ['kafel', 'kafel4', 'kafel3', 'kafel4', 'kafel2', 'kafel4']
    for i in range(1, 6):
        for j in range(N):
            a0 = 2 * math.pi * (j + i * 0.5) / N
            a1 = a0 + 2 * math.pi / N
            am = (a0 + a1) / 2
            bite = math.hypot(rings[i] * math.cos(am) - 4.8, rings[i] * math.sin(am) + 4.6)
            if bite < 3.6 or rr.random() < (0.5 if bite < 5 else 0.07):
                continue
            g = 0.012
            r0, r1 = rings[i] + 0.08, rings[i + 1] - 0.06
            m = cols[((j + i * 2) // 2) % 6]
            # kite-like tile: slanted sides make the bands turn like a whirl
            sl = math.pi / N
            face(m, [(mx + r * math.cos(a), my + r * math.sin(a), 0.2) for r, a in ((r0, a0 + g), (r1, a0 + g + sl), (r1, a1 - g + sl), (r0, a1 - g))])
    face('kafel3', [(mx + 1.2 * math.cos(2 * math.pi * i / 12), my + 1.2 * math.sin(2 * math.pi * i / 12), 0.2) for i in range(12)])


# ---------------------------------------------------------------- the way in: two stone salamanders on basalt plinths
PLINTH = 5.6
GX = 17.2           # the plinths' distance from the way's middle


def statues():
    """Two guardians carved of the kingdom's stone, lying on the plinths: the tail round the tall columns, the broad
    head reaching over the edge towards whoever comes."""
    global G
    G = 'brama'
    for sx in (-1, 1):
        def q(u, v, z, r):
            return (sx * (GX + u), -55.0 + v, PLINTH + z, r)
        body = spline([q(9.4, -3.4, 0.0, 0.3), q(9.7, -1.0, 0.5, 0.8), q(7.6, 1.2, 1.1, 1.35), q(4.4, 0.9, 1.7, 1.95), q(1.4, -0.3, 2.0, 2.15), q(-0.8, -2.2, 2.7, 1.75), q(-2.8, -4.0, 3.4, 1.6)], 3)
        hc = q(-3.5, -4.9, 3.6, 0)[:3]

        def leg(a, b, c, r):
            c = q(*c, 0)[:3]
            a, b = q(*a, 0)[:3], q(*b, 0)[:3]
            d = np.array([c[0] - a[0], c[1] - a[1], 0])
            d /= np.linalg.norm(d)
            t = [(c[0] + 1.35 * (d[0] * math.cos(e) - d[1] * math.sin(e)), c[1] + 1.35 * (d[1] * math.cos(e) + d[0] * math.sin(e)), c[2] - 0.05) for e in (-0.9, -0.3, 0.3, 0.9)]
            return [(*a, r), (*b, r * 0.8), (*c, r * 0.6)], t
        legs = [leg((0.4, -1.6, 2.2), (-2.1, 0.4, 1.7), (-2.3, 0.2, 0.35), 0.95), leg((0.6, -2.4, 2.2), (3.0, -3.4, 1.7), (2.3, -4.2, -0.75), 0.95),
                leg((5.2, 0.4, 1.7), (4.0, -2.0, 1.6), (4.4, -2.0, 0.3), 0.95), leg((4.4, 1.2, 1.7), (2.6, 3.0, 1.5), (2.0, 2.4, 0.3), 0.95)]
        spots = [((x, y + (0.4 if i % 2 else -0.45) * r, z + 0.88 * r), 0.5 * r) for i, (x, y, z, r) in enumerate(body[3:-1:2])] + [((x + sx * e * r, y + g * r, z + 0.25 * r), 0.42 * r) for x, y, z, r in body[4:-2:3] for e, g in ((-0.35, -0.9), (0.3, 0.9))]
        fwd = (-0.56 * sx, -0.82, -0.14)
        hm = head_frame(fwd)
        spots += [(np.array(hc) + hm @ (np.array(e) * 2.5), r * 2.5) for e, r in (((-0.45, -0.45, 0.5), 0.3), ((0.4, -0.55, 0.5), 0.26), ((0.05, 0.75, 0.38), 0.24), ((-0.3, 1.45, 0.3), 0.17), ((0.95, -0.6, 0.1), 0.26), ((-0.95, -0.6, 0.1), 0.26))]
        salamander(body, legs, hc, fwd, 2.5, 0.07, 0.4, 700, spots, ('kamien', 'kamien2', 'plama'))


def gate():
    global G
    G = 'brama'
    rr = random.Random(41)
    for sx in (-1, 1):
        x, y = sx * GX, -55.0
        for k, (dx, dy, h, r) in enumerate(((0, 0, PLINTH, 3.0), (sx * 5.0, 1.2, PLINTH, 2.9), (sx * 3.0, 5.2, 4.3, 2.9), (sx * 13.9, 4.6, 16.5, 3.0), (sx * 9.6, 0.6, 4.7, 2.8),
                                            (0.2 * sx, -4.9, PLINTH - 1.2, 2.8), (sx * 4.8, -3.9, 3.5, 2.8), (sx * -1.9, 4.8, 3.6, 2.6), (sx * 8.4, 5.4, 5.2, 2.8), (4.6 if sx > 0 else -2.4, 9.6, 5.4, 2.8))):
            hexcol(x + dx, y + dy, h * (1 if sx < 0 else 1.12 if h > 12 else 1), r, 'bazalt' if k % 2 else 'bazalt2', math.pi / 6, cap='bazalt3' if k in (0, 1, 5) else None)
        brazier(sx * 12.4, -64.4, 0.0, 3.4, 200)


# ---------------------------------------------------------------- the hyenas' corner
def hyenas():
    global G
    G = 'hieny'
    rr = random.Random(51)
    cx, cy = -40.0, -43.0
    with place((cx, cy, 0)):
        # rock shelter: two flanks and a leaning roof slab over a dark hollow
        with place((-13.0, -3.0, 0), rz=1.25):
            rock('bazalt2', (-5.6, 1.5, 1.8), (3.4, 4.2, 4.4), 1, 12, 0.5)
            rock('bazalt', (5.8, 1.8, 1.6), (3.6, 4.2, 4.0), 2, 12, 0.5)
            rock('bazalt', (0, 5.6, 2.2), (5.5, 3.0, 5.4), 3, 12, 0.5)
            hull('bazalt3', [(-7.4, -1.0, 4.6), (-2.5, -3.6, 4.4), (5.0, -2.8, 5.0), (7.8, 1.6, 6.4), (4.6, 6.4, 7.6), (-6.6, 5.0, 7.0), (-6.4, -1.4, 6.0), (-1.8, -3.9, 5.8), (4.4, -3.2, 6.6), (6.6, 1.8, 8.4), (3.0, 5.4, 9.8), (-4.8, 4.4, 9.0)])
            face('czern', [(-4.6, 1.2, 0.1), (4.8, 1.2, 0.1), (4.6, 1.2, 5.4), (-4.4, 1.2, 5.0)], (0, -1, 0))
        # rib cage of an old giant beast, clean and white
        with place((-6.5, -17.0, 0), rz=0.2):
            P = [Vector((-6.5 + i * 1.45, 0.3 * math.sin(i * 0.7), 3.0 - 0.05 * (i - 4) ** 2)) for i in range(10)]
            for i, p in enumerate(P):
                box('kosc2' if i % 2 else 'kosc', p, (1.05, 0.9, 0.85), (0, 0.06 * (i - 4), 0))
                if 1 <= i <= 7:
                    w = 3.1 - 0.18 * abs(i - 4)
                    for sy in (-1, 1):
                        if (i, sy) in ((3, -1), (6, 1)):
                            continue
                        q1 = p + Vector((0.1, sy * w * 0.7, 0.35))
                        q2 = p + Vector((0.3, sy * w, -1.2))
                        q3 = Vector((p.x + 0.5, p.y + sy * w * 0.78, 0.0))
                        limb('kosc', p, q1, 0.32, 0.3, 3)
                        limb('kosc', q1, q2, 0.3, 0.26, 3)
                        limb('kosc2', q2, q3, 0.26, 0.1, 3)
        skull((-15.2, -18.6, 0.0), 2.3, -1.35, 1, 0.05)
        for k, (x, y, s, rz) in enumerate(((-7.0, -5.6, 1.0, 0.6), (-10.6, -10.0, 0.8, 2.4), (2.6, -14.4, 0.9, 4.2))):
            skull((x, y, 0), s, rz, k)
        for k in range(6):
            a, d = rr.uniform(0, 6.28), rr.uniform(1.0, 6.5)
            x, y, t = d * math.cos(a) - 7.0, 0.7 * d * math.sin(a) - 10.0, rr.uniform(0, 3.1)
            L = rr.uniform(1.6, 2.8)
            u = Vector((math.cos(t), math.sin(t), 0))
            p = Vector((x, y, 0.3))
            limb('kosc' if k % 2 else 'kosc2', p, p + u * L, 0.2, 0.2, 5)
            for e in (p, p + u * L):
                blob('kosc', e, (0.36, 0.36, 0.3), k, 7)


# ---------------------------------------------------------------- render-only context
FIGS = [(3.0, -36.0, 0.5), (-4.4, -72.0, 0.2), (8.0, -4.4, 0.4)]


def puff(x, y, z, r, seed, squash=0.8):
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=2, radius=1.0)
    M = Matrix.Translation((x, y, z)) @ Matrix.Diagonal((r, r, r * squash, 1))
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, 'c_para')


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    face('c_ash', [(-1800, -1800, 0), (1800, -1800, 0), (1800, 1800, 0), (-1800, 1800, 0)])
    # the way to the road, the road of the pass across the view
    face('c_trail', [(-5.5, -66, 0.03), (5.5, -66, 0.03), (6, -112, 0.03), (-6, -112, 0.03)])
    face('c_trail', [(-900, -112, 0.03), (900, -112, 0.03), (900, -126, 0.03), (-900, -126, 0.03)])
    k = 0
    while k < 46:
        a, d = rr.uniform(0, 6.28), rr.uniform(95, 260)
        x, y = math.cos(a) * d * 1.1, math.sin(a) * d
        if y < -40 and (abs(x) < 70 or y < -80) and d < 190:
            k += 1
            continue
        ash_drift((x, y, 0), rr.uniform(20, 45), rr.uniform(8, 15), rr.uniform(2, 6), rr.uniform(0, 3), 3000 + k, 'c_ash2' if k % 2 else 'c_ash3')
        k += 1
    for k in range(20):
        a, d = rr.uniform(-0.2, math.pi + 0.2), rr.uniform(130, 300)
        rock('c_rock' if k % 2 else 'c_rock2', (math.cos(a) * d * 1.3, math.sin(a) * d, 2), (rr.uniform(8, 16), rr.uniform(6, 12), rr.uniform(6, 18)), 3100 + k, 11, flat=0.3)
    for k in range(14):
        a, d = rr.uniform(-0.5, math.pi + 0.5), rr.uniform(85, 170)
        x, y = math.cos(a) * d, math.sin(a) * d
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 9), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    for ang in range(0, 360, 18):
        a = math.radians(ang + rr.uniform(-5, 5))
        cyl('c_far' if ang % 36 else 'c_far2', (1500 * math.cos(a), 1500 * math.sin(a), -5), rr.uniform(180, 260), rr.uniform(90, 200), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 620.0, 1650.0
    cyl('c_volc', (VX, VY, -10), 520, 420, 12, 85)
    cyl('c_lava', (VX, VY, 407), 80, 4, 12, 72)
    # steam (a game effect, drawn here as soft puffs)
    for i in range(9):
        puff(KX + 4 + i * 1.7 + rr.uniform(-1, 1), KY - 1 + rr.uniform(-1, 1), 61 + i * 4.2, 3.2 + i * 1.25, i)
    for p in POOLS[::4]:
        puff(p.x, p.y, p.h + 1.8, p.r * 0.55, 1, 0.6)
    for (fx, fy, frz) in FIGS:
        z = 3.1 if fy > -10 else 0
        if fy > -10:
            q = max(POOLS[:9], key=lambda p: -math.hypot(p.x - 10, p.y))
            a = math.radians(255)
            fx, fy, z = q.pt(a, -0.9, q.h)
        with place((fx, fy, z), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))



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
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    if name == 'c_para':
        p.inputs['Alpha'].default_value = 0.09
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
    name = ('salamandry_' if g != 'ctx' else 'ctx_') + g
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
    stops = [(0.0, '#C08A64'), (0.05, '#94706A'), (0.16, '#5A5068'), (0.4, '#2E2C48'), (1.0, '#16172A')]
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
    sc.cycles.transparent_max_bounces = 24
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--scale', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.65'))
    setup_world()
    for name, e, col, ang, rot in (('sun', 2.8, (1.0, 0.64, 0.44), 0.05, (60, 0, -38)), ('fill', 0.9, (0.55, 0.65, 1.0), 0.3, (45, 0, 130))):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        o.data.energy, o.data.color, o.data.angle = e, col, ang
        o.rotation_euler = Euler([math.radians(r) for r in rot], 'XYZ')
        sc.collection.objects.link(o)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, col, 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((0.0, -92.0, 5.4), (-1.5, 10.0, 21.0), 20),        # (1) player eye on the way from the road
        ((-74.0, -108.0, 72.0), (-1.0, 0.0, 9.0), 26),      # (2) 3/4 game camera from the south-west
        ((84.0, -96.0, 56.0), (2.0, 0.0, 11.0), 26),        # (3) from the south-east, over the bathhouse
        ((88.0, 104.0, 74.0), (4.0, 14.0, 12.0), 27),       # (4) from the north-east: the basalt stairway
        ((0.0, 0.0, 300.0), (0.0, 0.0, 0.0), 0),            # (5) top-down check
        ((-14.0, -26.0, 5.4), (-50.0, -5.0, 5.0), 20),      # (6) check: basking slabs and burrows
        ((10.0, -20.0, 7.0), (44.0, -28.0, 6.0), 20),       # (7) check: bathhouse
    ]
    for c in arg('--shots', '1234'):
        loc, tgt, lens = shots[int(c) - 1]
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = 'PERSP' if lens else 'ORTHO'
        if lens:
            cam.data.lens = lens
        else:
            cam.data.ortho_scale = 220.0
            cam.rotation_euler = (0, 0, 0)
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%s.png' % (VER, c))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    terraces()
    geyser()
    cliffs()
    plaza()
    basking()
    life()
    bathhouse()
    gate()
    hyenas()
    columns()
    beast()
    statues()
    basking_rock()
    sc = bpy.context.scene
    model = bpy.data.collections.new('rowniny_salamander')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-26s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    # the plaza and the way out must stay flat and empty
    bad = {}
    for o in objs:
        for poly in o.data.polygons:
            c = o.matrix_world @ poly.center
            if c.z > 0.5 and (math.hypot(c.x, c.y + 30) < 15 or (abs(c.x) < 5.5 and -70 < c.y < -30)):
                bad[o.name] = bad.get(o.name, 0) + 1
    print('PLAZA', bad or 'clear')
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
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
