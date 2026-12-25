"""Wrak Przemytników (swiat.wrak-przemytnikow): the smugglers' wreck on Wybrzeże Mgieł (PLAN.md §2, §9, §10), hunting
ground lvl 14-20 (smugglers, drowned sailors, crabs). v03 (2026-12-25; v01's and v02's scripts are in git, their GLBs here).
v03, after a critic's 83: the drake grows out of the ship's own stem post (a scarf joint under iron straps, carved
leaves running from its neck along the bows), the sails hang in folds with their weight, no tall rib between the way in
and the Elite's place, the Elite's floor one level round of planks.

A smugglers' ship of ~70 studs broken on the shore. The bow lies in the beach sand, heeled to the land, its land side torn
open from the sand to the rail (walk in over planks): the smugglers' camp in the hold, a stair to the bow deck, the leaning
foremast, a carved sea drake on the stem. The stern sits on the reef: drowned hold, main deck, the captain's cabin with its
front torn off, the poop deck, the rope bridge to the cliff. The hull's middle, burst open, lies on the beach as two rows of
splayed ribs round the Elite's circle, the captain's canopy and hoard at the cliff's end. The main mast is in pieces: a stump
on the deck, a length leaning on the bow's sea side, the topmast by the water, the yard under its sail along the bow (no two
spars cross; no spar carries a yard). The cliff is one closed body with a way up its landward slope, a lookout, the sea cave
with the hidden dock.

Units: 1 Blender unit = 1 stud. Origin: x 0 near the break, z 0 = water surface; land = -Y, open sea = +Y. The ground is the
game's own (teren.json: tools/world_audit.luau's dump over the placement's scale 1.15), see sand_z().
Blender Z up, GLB Y up (game: x, z, -y). Flat colours, one material per colour (`name.001`: a second mesh of it).

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--shots 12345] [--pct 50]

build_all() also fills SOLIDS, WALKS, FLIGHTS, LADDERS: the collision that tools/kit/world_models.py writes for the game.
"""
import json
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
sys.path.insert(0, os.path.join(HERE, '..'))
VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_smuggler_wreck_01'

PAL = {
    # sea-worn timber
    'kadlub': '#5A4130', 'kadlub2': '#4A3526', 'stare': '#7E6A55', 'stare2': '#6A5B4B', 'deski': '#8A6E50',
    'belki': '#4B3727', 'drewno': '#6E4A2E', 'mokry': '#2F2F28', 'pas': '#3E5560', 'sloj': '#B89A70',
    'zloto': '#B8913E', 'metal': '#26272B', 'rdza': '#6E4632', 'lina': '#A8926A', 'smola': '#1C1A18',
    'szczelina': '#14110E', 'zagiel': '#A39A84', 'zagiel2': '#8A8270', 'siec': '#4A574F', 'korek': '#C78E4A',
    # sea life
    'glony': '#3A4526', 'glony2': '#5A6330', 'pakla': '#B5AE9C', 'kaluza': '#2B6670', 'rozgwiazda': '#C9663A',
    'rozgwiazda2': '#B8463A', 'jezowiec': '#3E2A44', 'muszla': '#E2D6BE',
    # rock
    'skala': '#7E7A72', 'skala2': '#6C6962', 'skala3': '#8E897E', 'skala_m': '#3A3F45', 'jaskinia': '#6E6C69', 'jaskinia2': '#5E5D5E',
    'trawa': '#5E7446', 'trawa2': '#6B7F4C',
    'rzezba': '#7A5A38', 'rzezba2': '#5F452C', 'piasek': '#B5A57E',
    # contraband
    'jedwab': '#6B3E7A', 'jedwab2': '#2F6E6E', 'jedwab3': '#A8443A', 'butelka': '#2E5A3C', 'butelka2': '#6E3A22',
    'przyprawa': '#C9822E', 'worek': '#B39E78', 'herbata': '#7A5A3A', 'beczka': '#6E4A30', 'plachta': '#55604E',
    'papier': '#E2D6BA',
    # emissive
    'ogien': '#FFB35C', 'okno': '#F4B862', 'latarnia': '#FFD58A',
}
EMIT = {'ogien': 1.6, 'okno': 1.4, 'latarnia': 3.0}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.5, 'zloto': 0.4, 'rdza': 0.8, 'kaluza': 0.08, 'butelka': 0.25, 'butelka2': 0.25, 'jedwab': 0.6,
         'jedwab2': 0.6, 'jedwab3': 0.6, 'skala_m': 0.5, 'glony': 0.6}
CTX = {'c_sand': '#8E8A7C', 'c_sand2': '#827E70', 'c_wet': '#5E5E56', 'c_grass': '#55704A', 'c_grass2': '#4A6340',
       'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_pine': '#24442F', 'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22',
       'c_far': '#3A4660', 'c_far2': '#465373', 'c_isle': '#34405A', 'c_man': '#B02A22', 'c_drift': '#8E8272'}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


TEREN = json.load(open(os.path.join(HERE, 'teren.json')))


def sand_z(x, y):
    """The game's ground under the model (art units)."""
    r, st = TEREN['rows'], TEREN['step']
    u = min(max((x - TEREN['x']) / st, 0), len(r[0]) - 1.001)
    v = min(max((y - TEREN['y']) / st, 0), len(r) - 1.001)
    i, j = int(u), int(v)
    u, v = u - i, v - j
    return (r[j][i] * (1 - u) + r[j][i + 1] * u) * (1 - v) + (r[j + 1][i] * (1 - u) + r[j + 1][i + 1] * u) * v


# ---------------------------------------------------------------- geometry store: group:material -> bmesh
BM = {}
G = 'skaly'
# a material's faces in a second and a third mesh of the game (under 5000 triangles each)
SPLIT = {('dziob', 'kadlub'): '.001', ('dziob', 'kadlub2'): '.001', ('rufa', 'belki'): '.001', ('dziob', 'belki'): '.002'}
LIGHTS = []   # (pos, watts, range, colour)


def bm(m):
    k = G + ':' + m + SPLIT.get((G, m), '')
    if k not in BM:
        BM[k] = bmesh.new()
    return BM[k]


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
XF = [Matrix.Identity(4)]


def X():
    return XF[-1]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class local:
    def __init__(self, c, rz=0.0, s=1.0, rx=0.0, ry=0.0):
        self.M = X() @ mtx(c, (rx, ry, rz)) @ Matrix.Scale(s, 4)

    def __enter__(self):
        XF.append(self.M)

    def __exit__(self, *a):
        XF.pop()


class frame:
    def __init__(self, M):
        self.M = M

    def __enter__(self):
        XF.append(X() @ self.M)

    def __exit__(self, *a):
        XF.pop()


class group:
    def __init__(self, g):
        self.g = g

    def __enter__(self):
        global G
        self.old = G
        G = self.g

    def __exit__(self, *a):
        global G
        G = self.old


def P(p):
    return X() @ Vector(p)


def box(m, c, s, rot=(0, 0, 0), nobottom=False):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = X() @ mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in (CUBE_F[1:] if nobottom else CUBE_F):
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0), nobottom=False):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), rot, nobottom)


def hull(m, pts, M=None):
    b = bmesh.new()
    T = X() if M is None else X() @ M
    vs = [b.verts.new(T @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def beam(m, a, b_, t, w=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    hx, hy = w / 2, t / 2
    hull(m, [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def rope(a, b_, sag=0.4, t=0.12, m='lina', n=2):
    a, b_ = Vector(a), Vector(b_)
    pts = [a.lerp(b_, k / n) - Vector((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        beam(m, p, q, t)


def log(m, a, b_, r, n=6, r2=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    r2 = r if r2 is None else r2
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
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


def ell(m, c, r, nr=8, ns=5, rot=(0, 0, 0)):
    pts = []
    for j in range(1, ns):
        th = math.pi * j / ns
        for i in range(nr):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nr
            pts.append((r[0] * math.sin(th) * math.cos(ph), r[1] * math.sin(th) * math.sin(ph), r[2] * math.cos(th)))
    pts += [(0, 0, r[2]), (0, 0, -r[2])]
    hull(m, pts, mtx(c, rot))


def rock(m, c, s, seed, n=11, flat=0.0, top=0.0, rz=None):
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
        if top and pz > top:
            pz = top
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    a0 = rr.uniform(0, 6.28)
    hull(m, pts, mtx(c, (0, 0, a0 if rz is None else rz)))


def slab(m, c, hx, hy, hz, seed, rz=0.0):
    """Rock stratum block: chamfered, slightly irregular slab (cliff courses)."""
    rr = random.Random(seed)
    pts = []
    for (z, k) in ((-hz, 0.86), (-hz * 0.2, 1.0), (hz, 0.88)):
        ring = ((-1, -0.55), (-0.6, -1), (0.6, -1), (1, -0.55), (1, 0.55), (0.6, 1), (-0.6, 1), (-1, 0.55)) if k == 1.0 else \
            ((-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85))
        for (ux, uy) in ring:
            j = rr.uniform(0.9, 1.06)
            pts.append((ux * hx * k * j, uy * hy * k * j, z + rr.uniform(-0.25, 0.25) * hz * 0.4))
    hull(m, pts, mtx(c, (0, 0, rz)))


def loft(mats, secs, caps=(None, None)):
    """Closed rings lofted along their order, faces wound outward from the ring centroid."""
    n = len(secs[0])
    W = [[X() @ Vector(p) for p in s] for s in secs]
    for i in range(len(W) - 1):
        ca = sum(W[i], Vector()) / n
        cb = sum(W[i + 1], Vector()) / n
        for j in range(n):
            q = [W[i][j], W[i][(j + 1) % n], W[i + 1][(j + 1) % n], W[i + 1][j]]
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            if nrm.length < 1e-9:
                nrm = (q[2] - q[1]).cross(q[3] - q[1])
            fc = sum(q, Vector()) / 4
            out = fc - (ca + cb) / 2
            ax = (cb - ca).normalized()
            out -= ax * out.dot(ax)
            if nrm.dot(out) < 0:
                q.reverse()
            b = bm(mats[j])
            vs = []
            for p in q:
                if not vs or (p - vs[-1].co).length > 1e-6:
                    vs.append(b.verts.new(p))
            if len(vs) >= 3 and (vs[0].co - vs[-1].co).length > 1e-6:
                b.faces.new(vs)
    for k, (ring, other) in enumerate(((W[0], W[1]), (W[-1], W[-2]))):
        m = caps[k]
        if not m:
            continue
        b = bm(m)
        vs = [b.verts.new(p) for p in ring]
        f = b.faces.new(vs)
        f.normal_update()
        c0 = sum(ring, Vector()) / n
        c1 = sum(other, Vector()) / n
        if f.normal.dot(c0 - c1) < 0:
            f.normal_flip()


def sheet(m, grid, th=0.1, keep=None, hint=(0, 0, 1)):
    """Two-faced cloth from a grid of points (rows of 3D points): the face towards `hint` stands `th` off the other, both
    whole over the creases. keep(i, j) -> False leaves a cell out."""
    b = bm(m)
    hv = X().to_3x3() @ Vector(hint)
    V = [[X() @ Vector(p) for p in row] for row in grid]
    N = [[Vector() for _ in row] for row in V]
    for i in range(len(V) - 1):
        for j in range(len(V[i]) - 1):
            n = (V[i][j + 1] - V[i + 1][j]).cross(V[i + 1][j + 1] - V[i][j])
            for a, c in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
                N[a][c] += n
    way = 1 if sum((n for row in N for n in row), Vector()).dot(hv) >= 0 else -1
    F = [[p + n.normalized() * th * way for p, n in zip(r, q)] for r, q in zip(V, N)]
    for i in range(len(V) - 1):
        for j in range(len(V[i]) - 1):
            if keep and not keep(i, j):
                continue
            for t in (((i, j), (i + 1, j + 1), (i, j + 1)), ((i, j), (i + 1, j), (i + 1, j + 1))):
                t = t[::-1] if way > 0 else t
                b.faces.new([b.verts.new(F[a][c]) for a, c in t])
                b.faces.new([b.verts.new(V[a][c]) for a, c in reversed(t)])


# ---------------------------------------------------------------- small props
def lantern(c, size=1.0, watts=220, rng=18, chain=0.0):
    x, y, z = c
    s = size
    if chain:
        beam('metal', (x, y, z + 0.9 * s), (x, y, z + 1.05 * s + chain), 0.08)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    box('metal', (x, y, z + 0.5 * s), (0.82 * s, 0.82 * s, 0.12 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.36 * s, y + dy * 0.36 * s, z), (0.09 * s, 0.09 * s, 1.0 * s), nobottom=True)
    LIGHTS.append((tuple(P((x, y, z))), watts * s * s, rng, (1.0, 0.66, 0.34)))


def barrel(c, s=1.0, m='beczka', rot=(0, 0, 0)):
    with local(c, rot[2], s, rx=rot[0], ry=rot[1]):
        pts = []
        for i in range(7):
            a = 2 * math.pi * (i + 0.5) / 7
            for (r, zz) in ((0.8, 0.0), (0.93, 0.9), (0.8, 1.8)):
                pts.append((r * math.cos(a), r * math.sin(a), zz))
        hull(m, pts)
        for zz in (0.25, 1.4):
            cyl('metal', (0, 0, zz), 0.9, 0.15, 7)
        if not rot[0]:
            solid(-0.8, 0.8, -0.8, 0.8, 0, 1.8)


def crate(c, s=1.0, rz=0.0, rx=0.0, m='deski', open_=False, fill=None):
    """Plank crate with a dark frame; open_ = lid off (lid leant on it), fill = what shows inside."""
    with local(c, rz, s, rx=rx):
        solid(-1.0, 1.0, -1.0, 1.0, 0, 2.0)
        if open_:
            for (x0, x1, y0, y1) in ((-1, 1, -1, -0.82), (-1, 1, 0.82, 1), (-1, -0.82, -0.82, 0.82), (0.82, 1, -0.82, 0.82)):
                boxr(m, x0, x1, y0, y1, 0, 1.9)
            boxr(m, -0.82, 0.82, -0.82, 0.82, 0, 0.15)
            if fill == 'butelki':
                for i in range(2):
                    for j in range(2):
                        bottle((-0.42 + i * 0.84, -0.4 + j * 0.8, 0.15), 1.5, 'butelka' if (i + j) % 2 else 'butelka2')
            elif fill == 'przyprawa':
                hull('przyprawa', [(sx * 0.8, sy * 0.8, 1.2) for sx in (-1, 1) for sy in (-1, 1)] + [(0.1, -0.1, 1.95)])
            elif fill == 'jedwab':
                for k, mm in enumerate(('jedwab', 'jedwab2', 'jedwab3')):
                    cyl(mm, (-0.75, -0.5 + k * 0.5, 1.45), 0.26, 1.5, 6, rot=(0, math.pi / 2, 0))
            # lid leaning against the side
            with local((0, -1.1, 0), 0, 1.0, rx=-0.32):
                boxr(m, -1.02, 1.02, -0.12, 0.05, 0, 2.0)
                boxr('belki', -1.02, 1.02, -0.2, -0.1, 0.3, 0.55)
                boxr('belki', -1.02, 1.02, -0.2, -0.1, 1.45, 1.7)
        else:
            boxr(m, -1, 1, -1, 1, 0, 2.0)
            for sy in (-1,):
                boxr('belki', -1.06, 1.06, sy * 1.0 - 0.06, sy * 1.0 + 0.06, 0.25, 0.5)
                boxr('belki', -1.06, 1.06, sy * 1.0 - 0.06, sy * 1.0 + 0.06, 1.5, 1.75)
            for sx in (-1, 1):
                boxr('belki', sx * 1.0 - 0.06, sx * 1.0 + 0.06, -1.06, 1.06, 1.5, 1.75)
            box('belki', (0, -1.04, 1.0), (1.9, 0.05, 0.25), (0, 0.6, 0))


def bottle(c, s=1.0, m='butelka', rot=(0, 0, 0)):
    with local(c, rot[2], s, rx=rot[0], ry=rot[1]):
        cyl(m, (0, 0, 0), 0.22, 0.6, 6)
        cyl(m, (0, 0, 0.6), 0.22, 0.25, 6, 0.08)
        cyl('korek', (0, 0, 0.85), 0.08, 0.18, 4)


def sack(c, rz=0.0, s=1.0, m='worek'):
    with local(c, rz, s):
        hull(m, [(sx * 0.72, sy * 0.5, 0.0) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.8, sy * 0.58, 0.45) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.55, sy * 0.4, 1.05) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 1.3)])


def silk_bolt(c, rz, m, L=2.4, r=0.42, unroll=0.0):
    with local(c, rz):
        cyl(m, (-L / 2, 0, r), r, L, 7, rot=(0, math.pi / 2, 0))
        if unroll:   # a length of cloth spilling out over the sand
            hull(m, [(x, y, z) for x in (-L / 2 + 0.15, L / 2 - 0.15) for y in (0.0, unroll) for z in (0.02, 0.1)])


def chest(c, rz, open_=True):
    with local(c, rz):
        solid(-1.1, 1.1, -0.7, 0.7, 0, 1.2)
        boxr('drewno', -1.1, 1.1, -0.7, 0.7, 0, 1.1)
        for x in (-0.8, 0.8):
            boxr('metal', x - 0.1, x + 0.1, -0.74, 0.74, 0, 1.15)
        boxr('zloto', -0.15, 0.15, -0.78, -0.7, 0.6, 0.95)
        if open_:
            with local((0, 0.7, 1.1), 0, 1.0, rx=-1.2):
                boxr('drewno', -1.1, 1.1, 0, 1.4, -0.05, 0.35)
            hull('zloto', [(sx * 0.95, sy * 0.55, 1.0) for sx in (-1, 1) for sy in (-1, 1)] + [(0.1, 0, 1.45), (-0.4, 0.1, 1.35)])
        else:
            hull('drewno', [(sx * 1.1, sy * 0.7, 1.1) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.1, sy * 0.35, 1.55) for sx in (-1, 1) for sy in (-1, 1)])


def coil(c, r=0.8):
    x, y, z = c
    cyl('lina', (x, y, z), r, 0.3, 8)
    cyl('lina', (x, y, z + 0.3), r * 0.8, 0.25, 8)


def weed(a, L, seed, r=0.24, m=None):
    """Hanging strand of seaweed from point a, swaying."""
    rr = random.Random(seed)
    m = m or ('glony' if rr.random() < 0.6 else 'glony2')
    p = Vector(a)
    q = p + Vector((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), -L))
    log(m, p, q, r, 3, 0.04)


def weed_mat(c, s, seed):
    """Seaweed draped over a rock or the sand: flat lumpy blob."""
    rr = random.Random(seed)
    pts = []
    for k in range(9):
        a = k * 2 * math.pi / 9 + rr.uniform(-0.2, 0.2)
        rad = rr.uniform(0.6, 1.0)
        pts.append((rad * s[0] * math.cos(a), rad * s[1] * math.sin(a), rr.uniform(0, s[2] * 0.4)))
    pts.append((0, 0, s[2]))
    hull('glony' if seed % 2 else 'glony2', pts, mtx(c, (0, 0, rr.uniform(0, 6))))


def barnacles(c, s, seed, n=4):
    rr = random.Random(seed)
    for k in range(n):
        cyl('pakla', (c[0] + rr.uniform(-s, s), c[1] + rr.uniform(-s, s), c[2]), rr.uniform(0.18, 0.32), 0.2, 5, 0.08)


def starfish(c, rz, s=1.0, m='rozgwiazda'):
    with local(c, rz, s):
        for k in range(5):
            a = k * 2 * math.pi / 5
            hull(m, [(0, 0, 0), (0, 0, 0.18), (0.95 * math.cos(a), 0.95 * math.sin(a), 0.02),
                     (0.25 * math.cos(a + 0.6), 0.25 * math.sin(a + 0.6), 0.0), (0.25 * math.cos(a - 0.6), 0.25 * math.sin(a - 0.6), 0.0)])


def urchin(c, s=0.4):
    ell('jezowiec', c, (s, s, s * 0.7), 6, 3)


def shell(c, rz, s=0.5):
    with local(c, rz, s):
        hull('muszla', [(0, -0.6, 0), (0.7, 0.3, 0), (-0.7, 0.3, 0), (0, 0.5, 0), (0, -0.1, 0.35), (0.4, 0.2, 0.1), (-0.4, 0.2, 0.1)])


# ================================================================ the ship
SL = 70.0     # full ship length (local x 0 = transom, 70 = stem)
WMAX = 8.0    # half-breadth
TH = 0.4      # plank thickness


def _interp(tab, t):
    t = max(tab[0][0], min(tab[-1][0], t))
    for (t0, v0), (t1, v1) in zip(tab, tab[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 0
            k = k * k * (3 - 2 * k)
            return v0 + (v1 - v0) * k
    return tab[-1][1]


def W(x):
    return WMAX * _interp([(0, 0.74), (0.08, 0.86), (0.2, 0.97), (0.35, 1.0), (0.6, 1.0), (0.75, 0.93), (0.86, 0.74),
                           (0.94, 0.42), (1.0, 0.07)], x / SL)


def ZK(x):
    return _interp([(0, 1.0), (0.07, 0.15), (0.15, 0.0), (0.8, 0.0), (0.92, 1.2), (1.0, 4.2)], x / SL)


def ZG(x):
    return _interp([(0, 11.0), (0.25, 10.2), (0.6, 10.0), (0.85, 10.8), (1.0, 12.4)], x / SL)


def sec(x, u, s):
    """Hull surface point: u 0 = keel, 1 = gunwale (u > 1 continues straight up, stern castle), s = side (+1 port)."""
    zk, zg, w = ZK(x), ZG(x), W(x)
    if u > 1:
        return Vector((x, s * w * 0.93, zg + (u - 1) * 10.0))
    th = u * math.pi / 2
    e = 0.5
    y = w * math.sin(th) ** e * (1 - 0.07 * max(0.0, (u - 0.75) / 0.25))
    z = zk + (zg - zk) * (1 - math.cos(th) ** e)
    return Vector((x, s * y, z))


def nrm(x, u, s):
    a, b_ = sec(x, max(0.0, u - 0.01), s), sec(x, min(1.3, u + 0.01), s)
    if u <= 0.0:
        a = sec(x, 0.0, s)
    d = b_ - a
    n = Vector((0, s * d.z, -s * d.y))
    if n.length < 1e-6:
        return Vector((0, s, 0))
    return n.normalized()


def inner(x, u, s, off=TH):
    return sec(x, u, s) - nrm(x, u, s) * off


def half_at(x, z):
    """Inner half-breadth of the hull at height z (bisection on u)."""
    lo, hi = 0.0, 1.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if sec(x, mid, 1).z < z:
            lo = mid
        else:
            hi = mid
    return inner(x, lo, 1).y


STRAKE_M = ['glony', 'glony', 'mokry', 'mokry', 'kadlub2', 'kadlub', 'kadlub2', 'pas', 'kadlub', 'kadlub2', 'kadlub',
            'kadlub2', 'kadlub', 'kadlub2', 'kadlub']
# the seams, about a stud apart up the side
SEAM = [0.0, 0.2, 0.4, 0.557, 0.674, 0.766, 0.839, 0.898, 0.943, 0.968, 0.985, 0.995, 1.0]
NSTR = 12


def strake(x0, x1, j, s, m=None, ua=None, ub=None, spring=0.0, end='x1'):
    """One plank of the side; `spring`: its end at the break stands off the ribs."""
    ua = SEAM[j] if ua is None else ua
    ub = SEAM[j + 1] if ub is None else ub
    if x1 - x0 < 0.4:
        return
    lap = 0.1 if j % 2 else 0.0
    n = max(2, int(math.ceil((x1 - x0) / 3.6)) + 1)
    secs = []
    for k in range(n):
        x = x0 + (x1 - x0) * k / (n - 1)
        d = (x1 - x) if end == 'x1' else (x - x0)
        o = nrm(x, min(1.0, (ua + ub) / 2), s) * (lap + spring * max(0.0, 1 - d / 4.5) ** 2)
        secs.append([sec(x, ua, s) + o, sec(x, ub, s) + o, inner(x, ub, s) + o, inner(x, ua, s) + o])
    m = m or STRAKE_M[j]
    loft([m, 'kadlub2', 'stare2', 'kadlub2'], secs, caps=('kadlub2', 'kadlub2'))


def rib(x, s, umax=1.0, m='belki', off=TH + 0.22, n=4, u0=0.38):
    pts = [inner(x, u0 + (umax - u0) * (k / n) ** 0.8, s, off) for k in range(n + 1)]
    for a, b_ in zip(pts, pts[1:]):
        beam(m, a, b_, 0.5, 0.6)


def hull_half(x0, x1, rr, holes=(), break_end='x1', castle=0.0):
    """Planking, ribs, keel and gunwale of one broken half (local ship coords). break_end: which end is jagged."""
    for s in (-1, 1):
        for j in range(NSTR):
            a, b_ = x0, x1
            if break_end == 'x1':
                b_ = x1 - rr.uniform(0.0, 4.5) * (0.4 + 0.6 * j / NSTR)
            else:
                a = x0 + rr.uniform(0.0, 4.5) * (0.4 + 0.6 * j / NSTR)
            segs = [(a, b_)]
            for (hs, hj0, hj1, hx0, hx1) in holes:
                if hs == s and hj0 <= j <= hj1:
                    out = []
                    for (sa, sb) in segs:
                        ha = hx0 + rr.uniform(-1.2, 0.8)
                        hb = hx1 + rr.uniform(-0.8, 1.2)
                        if sa < ha:
                            out.append((sa, min(sb, ha)))
                        if sb > hb:
                            out.append((max(sa, hb), sb))
                    segs = out
            for (sa, sb) in segs:
                at_break = (sb == b_) if break_end == 'x1' else (sa == a)
                strake(sa, sb, j, s, spring=rr.uniform(0.0, 1.5) if at_break and j > 3 else 0.0, end=break_end)
        # castle bulwarks above the gunwale (stern castle) and the gunwale cap
        if castle:
            for k, m in enumerate(('kadlub2', 'pas', 'kadlub')):
                strake(x0, castle, 12 + k, s, m, 1.0 + 0.14 * k, 1.14 + 0.14 * k)
    # keel + keelson
    kx0, kx1 = (x0, x1 + 4.8) if break_end == 'x1' else (x0 - 4.4, x1)
    secs = []
    for x in (kx0, (kx0 + kx1) / 2, kx1):
        z = ZK(min(SL, max(0, x)))
        secs.append([(x, -0.45, z - 0.9), (x, 0.45, z - 0.9), (x, 0.45, z + 0.2), (x, -0.45, z + 0.2)])
    loft(['belki'] * 4, secs, caps=('belki', 'belki'))


def ribs(x0, x1, rr, step=2.7, bare=(), broken_side=None, gap=None):
    x = x0 + 1.2
    while x < x1 - 0.6:
        for s in (-1, 1):
            um = 1.04
            if broken_side and broken_side[0] == s and broken_side[1] < x < broken_side[2] and rr.random() < 0.5:
                um = rr.uniform(0.45, 0.85)
            if gap and gap[0] == s and gap[1] < x < gap[2]:
                continue
            rib(x, s, um, n=3)
        x += step
    for (bx, um0, um1) in bare:       # bare ribs standing past the planking at the break
        rib(bx, -1, um0, u0=0.0)
        rib(bx, 1, um1, u0=0.0)


def gunwale(x0, x1, s, z_off=0.0):
    n = max(2, int(math.ceil((x1 - x0) / 4.0)) + 1)
    secs = []
    for k in range(n):
        x = x0 + (x1 - x0) * k / (n - 1)
        p = sec(x, 1.0, s) + Vector((0, 0, z_off))
        q = inner(x, 1.0, s) + Vector((0, 0, z_off))
        secs.append([p + Vector((0, s * 0.15, -0.1)), p + Vector((0, s * 0.15, 0.4)), q + Vector((0, -s * 0.15, 0.4)),
                     q + Vector((0, -s * 0.15, -0.1))])
    loft(['belki'] * 4, secs, caps=('belki', 'belki'))


def floor(x0, x1, zf, rr, miss=0.08, jag='x1'):
    """Hold floor boards along x at local height zf (top)."""
    hw = min(half_at(x, zf) for x in (x0, (x0 + x1) / 2, x1)) - 0.25
    hw_mid = half_at((x0 + x1) / 2, zf) - 0.25
    n = int(hw_mid * 2 / 1.25)
    for k in range(n):
        y = -hw_mid + 0.62 + k * 1.25
        # x range where the board fits inside the hull
        xs = [x for x in [x0 + i * 0.8 for i in range(int((x1 - x0) / 0.8) + 1)] if half_at(x, zf) - 0.3 > abs(y) + 0.55]
        if not xs:
            continue
        a, b_ = xs[0], xs[-1]
        if jag == 'x1':
            b_ -= rr.uniform(0, 2.5)
        elif jag == 'x0':
            a += rr.uniform(0, 2.5)
        if rr.random() < miss:
            mid = rr.uniform(a + 3, b_ - 3)
            boxr(rr.choice(('stare', 'deski', 'stare2')), a, mid - 1.0, y - 0.56, y + 0.56, zf - 0.25, zf, nobottom=True)
            a = mid + rr.uniform(0.6, 2.0)
        boxr(rr.choice(('stare', 'deski', 'stare2')), a, b_, y - 0.56, y + 0.56, zf - 0.25 + rr.uniform(-0.03, 0.03), zf, nobottom=True)
    return hw


def deck_beams(x0, x1, step=2.7, skip=()):
    x = x0 + 1.2
    while x < x1 - 0.6:
        if not any(a < x < b_ for a, b_ in skip):
            zd = ZG(x) - 1.4
            hw = half_at(x, zd) - 0.1
            boxr('belki', x - 0.3, x + 0.3, -hw, hw, zd - 0.85, zd + 0.05)
        x += step


def deck_planks(x0, x1, rr, full=True, side_rows=2, holes=(), m=('deski', 'stare', 'stare2'),
                land_gap=None):
    """Main-deck boards along x. full=False keeps only `side_rows` boards along each side (waterways)."""
    xm = (x0 + x1) / 2
    zd = ZG(xm) - 1.4
    hw = half_at(xm, zd) - 0.2
    n = int(hw * 2 / 1.2)
    for k in range(n):
        y = -hw + 0.6 + k * 1.2
        if not full and side_rows <= k < n - side_rows:
            continue
        a, b_ = x0, x1
        xs = [x for x in [x0 + i * 0.8 for i in range(int((x1 - x0) / 0.8) + 1)] if half_at(x, ZG(x) - 1.4) - 0.25 > abs(y) + 0.55]
        if not xs:
            continue
        a, b_ = max(a, xs[0]), min(b_, xs[-1])
        segs = [(a, b_)]
        for (hx0, hx1, hy0, hy1) in tuple(holes) + (((land_gap[0], land_gap[1], -99, 0),) if land_gap else ()):
            if hy0 < y < hy1:
                out = []
                for (sa, sb) in segs:
                    if sa < hx0:
                        out.append((sa, min(sb, hx0 + rr.uniform(-0.5, 0.5))))
                    if sb > hx1:
                        out.append((max(sa, hx1 + rr.uniform(-0.5, 0.5)), sb))
                segs = out
        for (sa, sb) in segs:
            if sb - sa < 0.5:
                continue
            # follow the sheer in 2 pieces
            xm2 = (sa + sb) / 2
            for (pa, pb) in ((sa, xm2), (xm2, sb)):
                z = ZG((pa + pb) / 2) - 1.4
                boxr(rr.choice(m), pa, pb - 0.04, y - 0.55, y + 0.55, z - 0.25, z, nobottom=True)


def stairs(a, b_, w, n, m='deski', stringer=True):
    """Straight stair from a (bottom, tread level) to b_ (top) in the current frame, width w across."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    hd = Vector((d.x, d.y, 0))
    L = hd.length
    ang = math.atan2(d.y, d.x)
    with local(tuple(a), ang):
        for k in range(n):
            t0 = k / n
            z = d.z * (k + 1) / n
            boxr(m, L * t0 - 0.1, L * (k + 1) / n + 0.1, -w / 2, w / 2, z - 0.3, z)
        if stringer:
            for sy in (-1, 1):
                beam('belki', (0, sy * (w / 2 + 0.15), -0.5), (L + 0.4, sy * (w / 2 + 0.15), d.z - 0.2), 0.35, 0.3)


def rail(pts, h=2.6, m='belki', post_every=1):
    for i, p in enumerate(pts):
        p = Vector(p)
        if i % post_every == 0:
            beam(m, p, p + Vector((0, 0, h)), 0.28)
        if i:
            q = Vector(pts[i - 1])
            beam(m, q + Vector((0, 0, h)), p + Vector((0, 0, h)), 0.26)


# section placement: world = T(anchor_w) Rz(heading) Rx(heel) Ry(-pitch) T(-anchor_l)
def section_matrix(anchor_w, heading, heel, pitch, anchor_l):
    return (Matrix.Translation(Vector(anchor_w)) @ Matrix.Rotation(math.radians(heading), 4, 'Z')
            @ Matrix.Rotation(math.radians(heel), 4, 'X') @ Matrix.Rotation(math.radians(-pitch), 4, 'Y')
            @ Matrix.Translation(-Vector(anchor_l)))


MS = section_matrix((3.8, 4.8, -0.8), -14.0, 16.0, -4.0, (30.0, 0, 0))     # stern half, on the reef
MB = section_matrix((12.5, 0.0, -0.9), -36.0, 12.0, 4.0, (37.0, 0, 0))      # bow half, in the beach sand
ZF = 1.8          # hold floor (local)
CASTLE = 9.5      # stern castle from the transom to local x 9.5
RAISE = 4.2       # the poop deck over the gunwale: the great cabin under it is walked into
ZP = ZG(4.0) + RAISE    # poop deck top (local)
BREACH = (45.0, 54.0)   # the bow's torn land side (local x), open from the sand to the rail
HATCH = (13.5, 24.5, 2.2)


def world(M, p):
    return M @ Vector(p)


def bow_xy(lx, ly):
    p = world(MB, (lx, ly, 0.0))
    return (p.x, p.y)


def on_sand(x, y, up=0.0):
    return (x, y, sand_z(x, y) + up)


# ---------------------------------------------------------------- collision (read by tools/kit/world_models.py)
SOLIDS = []       # (kind, x, y, half x, half y, yaw degrees, z0, z1): what stops a body
WALKS = []        # tilted floors: (corners in the scene, thickness)
FLIGHTS = []      # stairs, planks: (a, b, width)
LADDERS = []      # (x, y, yaw degrees, foot z, top z): climbable


def solid(x0, x1, y0, y1, z0, z1, kind='box'):
    """An invisible box in the current frame (its turn about z and its size only)."""
    c = X() @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, z0))
    ax, ay = X().to_3x3() @ Vector((1, 0, 0)), X().to_3x3() @ Vector((0, 1, 0))
    k = ax.length
    SOLIDS.append((kind, round(c.x, 2), round(c.y, 2), round((x1 - x0) / 2 * k, 2), round((y1 - y0) / 2 * ay.length, 2),
                   round(math.degrees(math.atan2(ax.y, ax.x)) % 180.0, 1), round(c.z - 0.2, 2), round(c.z + (z1 - z0) * k, 2)))


def walk(M, x0, x1, y0, y1, z, thick=0.6, step=3.2):
    """A tilted deck of the hull's frame M as walked planes of about `step` studs."""
    zf = z if callable(z) else (lambda x: z)
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            WALKS.append(([tuple(M @ Vector((x, y, zf(x)))) for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))], thick))


# ---------------------------------------------------------------- cloth and nets
def torn(m, a, b_, c, d, folds, nv, belly, seed, rag=0.35, m2=None, th=0.07, depth=0.45, hanks=0, sag=0.5, rope_=True):
    """A torn sail between the edges a-b (its head, a bolt rope along it) and d-c (its ragged foot): heavy canvas in
    `folds` pleats that deepen from the head down, bellied by the vector `belly`; `hanks`: the head is made fast at so
    many places only and hangs between them; two-faced."""
    rr = random.Random(seed)
    a, b_, c, d, belly = Vector(a), Vector(b_), Vector(c), Vector(d), Vector(belly)
    nu = 2 * folds
    n = (b_ - a).cross(d - a).normalized()
    ends = [1.0 - rag * rr.random() for _ in range(nu + 1)]
    deep = [(1 if j % 2 else -1) * depth * rr.uniform(0.45, 1.3) for j in range(nu + 1)]
    side = [rr.uniform(-0.25, 0.25) / nu if 0 < j < nu else 0.0 for j in range(nu + 1)]
    grid = []
    for i in range(nv + 1):
        row = []
        for j in range(nu + 1):
            t = i / nv
            u, v = j / nu + side[j] * (1 + math.sin(t * 4 + seed)), t * ends[j]
            p = a.lerp(b_, u).lerp(d.lerp(c, u), v) + belly * math.sin(math.pi * (0.12 + 0.76 * u)) * math.sin(math.pi * v * 0.85)
            p += n * deep[j] * (0.25 + 0.75 * t) * (0.6 if j in (0, nu) else 1.0)
            if hanks:
                p.z -= sag * abs(math.sin(math.pi * u * hanks)) * (1 - 0.8 * t)
            row.append(p)
        grid.append(row)
    old = set()         # mended with other canvas: a few pieces, each over a whole pleat
    for _ in range(max(1, folds * nv // 12)):
        i, j = rr.randrange(nv), 2 * rr.randrange(folds)
        old |= {(i, j), (i, j + 1)}
    for mm, keep in ((m, lambda i, j: (i, j) not in old or not m2), (m2, lambda i, j: (i, j) in old)):
        if mm:
            sheet(mm, grid, th, keep=keep, hint=tuple(n))
    if rope_:
        for p, q in zip(grid[0][::2], grid[0][2::2]):
            beam('lina', p, q, 0.2)
    return grid


def net(p0, p1, drop, sag, seed, hint=(0, -1, 0), nu=7, nv=5):
    """A fishing net of cords hung from the line p0-p1."""
    rr = random.Random(seed)
    p0, p1, hv = Vector(p0), Vector(p1), Vector(hint)

    def at(u, v):
        return (p0.lerp(p1, u + 0.05 * v * math.sin(u * 9)) - Vector((0, 0, drop * v * (0.8 + 0.35 * math.sin(u * 3.1 + seed)) + 0.5 * math.sin(math.pi * u)))
                + hv * sag * math.sin(math.pi * u) * math.sin(math.pi * v * 0.8))
    b = bm('siec')

    def cord(p, q, w):
        side = (q - p).cross(hv).normalized() * w
        for vs in ([p - side, p + side, q + side, q - side], [q - side, q + side, p + side, p - side]):
            b.faces.new([b.verts.new(X() @ (s + hv * 0.03)) for s in vs])
    for i in range(nv + 1):
        for j in range(nu):
            cord(at(j / nu, i / nv), at((j + 1) / nu, i / nv), 0.05)
    for j in range(nu + 1):
        for i in range(nv):
            if rr.random() > 0.08:
                cord(at(j / nu, i / nv), at(j / nu, (i + 1) / nv), 0.05)
    for j in range(1, nu + 1, 2):
        box('korek', tuple(at(j / nu, 1.0)), (0.4, 0.4, 0.4))


def rope_ladder(M, lx, s, foot):
    """A rope ladder from the gunwale of a hull at local x, side s, straight down to the height `foot` in the scene."""
    top = world(M, tuple(sec(lx, 1.0, s) + Vector((0, s * 0.45, 0.45))))
    along = (M.to_3x3() @ Vector((1, 0, 0)))
    along = Vector((along.x, along.y, 0)).normalized()
    out_ = Vector((-along.y, along.x, 0)) * s
    top = top + out_ * 0.25
    z1 = foot
    for k in (-1, 1):
        beam('lina', top + along * k * 0.8, Vector((top.x, top.y, z1)) + along * k * 0.8, 0.16)
        beam('lina', top + along * k * 0.8, top + along * k * 0.8 - out_ * 1.1 + Vector((0, 0, 0.25)), 0.16)
    n = int((top.z - z1) / 1.1)
    for k in range(n):
        z = z1 + 0.6 + k * 1.1
        beam('deski', Vector((top.x, top.y, z)) - along * 1.0, Vector((top.x, top.y, z)) + along * 1.0, 0.2, 0.34)
    # a level stage of planks over the rail: the climber steps on to it, then down to the deck
    zz = round(top.z + 0.15, 2)
    c = top - out_ * 1.35
    yaw = math.atan2(along.y, along.x)
    for k in range(3):
        with local((c.x + out_.x * (k - 1) * 0.86, c.y + out_.y * (k - 1) * 0.86, zz), yaw):
            boxr(('deski', 'stare', 'deski')[k], -1.3, 1.3, -0.4, 0.4, -0.26, 0.0)
    with local((c.x, c.y, zz), yaw):
        for x in (-0.9, 0.9):
            boxr('belki', x - 0.13, x + 0.13, -1.25, 1.25, -0.5, -0.24)
        beam('belki', (0.9, -s * 1.1, -0.4), (0.9, -s * 1.1, -2.6), 0.24)
        beam('belki', (-0.9, -s * 1.1, -0.4), (-0.9, -s * 1.1, -2.6), 0.24)
    SOLIDS.append(('box', round(c.x, 2), round(c.y, 2), 1.3, 1.26, round(math.degrees(yaw) % 180, 1), zz - 0.5, zz))
    q = Vector((top.x, top.y, 0)) + out_ * 1.0
    LADDERS.append((round(q.x, 2), round(q.y, 2), round(math.degrees(yaw), 1), foot, zz, (round(c.x, 2), round(c.y, 2))))


def splinters(m, c, d, r, n, seed, L=2.2):
    """The snapped end of a spar at c, broken along d: a crown of long splinters of unlike lengths."""
    rr = random.Random(seed)
    c, d = Vector(c), Vector(d).normalized()
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.2, 0.2)
        e = rr.uniform(0.35, 1.0) * L
        with frame(Matrix.Translation(c) @ q):
            hull(m, [(r * 0.95 * math.cos(a + da), r * 0.95 * math.sin(a + da), -0.25) for da in (-0.55, 0.55)]
                 + [(0, 0, -0.25), (r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), e), (r * 0.3 * math.cos(a), r * 0.3 * math.sin(a), e * 0.5)])


def table(c, rz, L=3.4, B=2.0):
    with local(c, rz):
        boxr('deski', -L / 2, L / 2, -B / 2, B / 2, 1.95, 2.15)
        for x in (-L / 2 + 0.3, L / 2 - 0.3):
            boxr('belki', x - 0.14, x + 0.14, -B / 2 + 0.2, B / 2 - 0.2, 0, 1.95)
        # the chart under two bottles, a candle in its dish
        boxr('papier', -1.0, 0.7, -0.6, 0.65, 2.15, 2.21)
        bottle((0.95, 0.3, 2.15), 0.8, 'butelka')
        cyl('metal', (1.2, -0.45, 2.15), 0.3, 0.1, 6)
        cyl('ogien', (1.2, -0.45, 2.25), 0.12, 0.5, 5)
        solid(-L / 2, L / 2, -B / 2, B / 2, 0, 2.1)


def hammock(a, b_, m='zagiel2'):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    s_ = Vector((-d.y, d.x, 0)).normalized()
    grid = []
    for i in range(6):
        t = 0.12 + 0.76 * i / 5
        c = a.lerp(b_, t) - Vector((0, 0, 1.5 * math.sin(math.pi * t)))
        w = 0.95 * math.sin(math.pi * (0.1 + 0.8 * i / 5))
        grid.append([c - s_ * w, c - Vector((0, 0, 0.35)), c + s_ * w])
    sheet(m, grid, 0.08)
    for e, r in ((a, 0), (b_, 5)):
        for k in (0, 2):
            beam('lina', e, grid[r][k], 0.1)


def on_top(c, size=0.8, watts=220, rng=18):
    """A lantern that stands on something (its foot at c)."""
    lantern((c[0], c[1], c[2] + 0.7 * size), size, watts, rng)


# ================================================================ the two halves
def stern_half():
    rr = random.Random(11)
    with group('rufa'), frame(MS):
        hull_half(0.0, 30.0, rr, holes=[(1, 3, 7, 18, 23), (-1, 6, 8, 20.5, 24.5)], break_end='x1', castle=CASTLE)
        ribs(0.0, 30.0, rr, bare=[(29.8, 0.86, 0.99), (32.0, 0.6, 0.93), (34.2, 0.45, 0.8)], broken_side=(1, 16, 25))
        for s in (-1, 1):
            gunwale(CASTLE, 27.5 - (2.0 if s > 0 else 0.0), s)
            gunwale(0.4, CASTLE, s, z_off=RAISE)
        # transom: solid stern from the keel to the poop deck, the great cabin's gallery windows
        pts = [sec(0.0, u / 8, s) for s in (-1, 1) for u in range(9)] + [sec(0.0, 1.0 + RAISE / 10, s) for s in (-1, 1)]
        hull('kadlub2', [p + Vector((dx, 0, 0)) for p in pts for dx in (-0.1, 0.4)])
        zw = ZP - 2.7
        for k, y in enumerate((-3.4, 0.0, 3.4)):
            for x0, x1 in ((-0.45, -0.05), (0.35, 0.6)):
                boxr('belki', x0, x1, y - 1.15, y + 1.15, zw - 1.25, zw + 1.25)
            m = 'okno' if k != 2 else 'szczelina'
            boxr(m, -0.55, -0.35, y - 0.85, y + 0.85, zw - 0.95, zw + 0.95)
            boxr(m, 0.5, 0.7, y - 0.85, y + 0.85, zw - 0.95, zw + 0.95)
            for x in (-0.6, 0.72):
                for dy in (-0.3, 0.3):
                    boxr('belki', x - 0.06, x + 0.06, y + dy - 0.07, y + dy + 0.07, zw - 0.95, zw + 0.95)
        boxr('zloto', -0.5, -0.1, -5.0, 5.0, ZP - 0.75, ZP - 0.4)
        boxr('zloto', -0.5, -0.1, -5.0, 5.0, zw - 1.75, zw - 1.45)
        for s in (-1, 1):       # the carved quarter pieces: a scroll climbing each corner of the stern
            for k in range(4):
                z = ZP - 5.4 + k * 1.35
                hull('rzezba', [(-0.75 + 0.1 * k, s * (5.3 + dy), z + dz) for dy, dz in ((0, 0), (0.75, 0.35), (0.45, 1.25), (-0.1, 0.9))]
                     + [(0.0, s * (5.3 + dy), z + dz) for dy, dz in ((0, 0), (0.75, 0.35), (0.45, 1.25), (-0.1, 0.9))])
        with local((-0.4, 0.3, 0.6), 0.25, 1.0, rx=0.18):    # the rudder, off one pintle
            boxr('kadlub2', -1.6, 0.0, -0.3, 0.3, -1.0, 7.0)
            boxr('metal', -0.5, 0.35, -0.36, 0.36, 5.0, 5.4)
            boxr('metal', -0.5, 0.35, -0.36, 0.36, 1.0, 1.4)
        floor(1.5, 29.0, ZF, rr, miss=0.25)
        for x in (6.0, 15.0, 24.0):
            h = half_at(x, ZF) - 0.1
            boxr('belki', x - 0.25, x + 0.25, -h, h, ZF - 0.7, ZF - 0.18)
        deck_beams(0.6, 29.0, skip=[(HATCH[0] + 0.3, HATCH[1] - 0.3)])
        deck_planks(0.5, 28.5, rr, full=True, holes=[(HATCH[0], HATCH[1], -HATCH[2], HATCH[2]), (22.0, 30.0, 2.0, 9.0)])
        for x in (15.3, 18.0, 20.7, 23.4):       # the half beams either side of the hatch
            z, hw = ZG(x) - 1.4, half_at(x, ZG(x) - 1.4) - 0.1
            boxr('belki', x - 0.3, x + 0.3, -hw, -2.3, z - 0.85, z - 0.15)
            if x < 22:
                boxr('belki', x - 0.3, x + 0.3, 2.3, hw, z - 0.85, z - 0.15)
        zd = ZG(14.0) - 1.4
        for y in (-2.4, 2.4):
            boxr('belki', HATCH[0] - 0.1, HATCH[1] + 0.1, y - 0.2, y + 0.2, zd - 0.9, zd + 0.45)
        stairs((24.2, 0, ZF), (14.2, 0, zd), 3.6, 11)
        walk(MS, 1.8, 28.0, -5.6, 5.6, ZF)
        dz = lambda x: ZG(x) - 1.4  # noqa: E731
        walk(MS, 0.6, HATCH[0], -5.8, 5.8, dz)
        walk(MS, HATCH[0], HATCH[1], -6.4, -HATCH[2], dz)
        walk(MS, HATCH[0], 22.0, HATCH[2], 6.4, dz)
        walk(MS, HATCH[1], 27.3, -6.4, 2.0, dz)
        FLIGHTS.append((tuple(P((24.2, 0, ZF))), tuple(P((14.2, 0, zd))), 3.6))

        # the great cabin: its front torn open, boards left at the sides under a sagging beam
        zc = ZG(CASTLE) - 1.4
        boxr('belki', CASTLE - 0.4, CASTLE, -6.6, 6.6, ZP - 0.95, ZP - 0.3)
        for y0, y1, h in ((-6.6, -5.5, 4.9), (-5.4, -4.4, 4.9), (-4.3, -3.4, 2.6), (5.5, 6.6, 4.9), (4.5, 5.4, 3.4)):
            boxr(rr.choice(('kadlub', 'kadlub2')), CASTLE - 0.35, CASTLE - 0.05, y0, y1, zc - 0.3, zc + h)
        for y in (-3.2, 4.3):
            boxr('belki', CASTLE - 0.45, CASTLE + 0.05, y - 0.22, y + 0.22, zc - 0.3, ZP - 0.5)
        solid(CASTLE - 0.4, CASTLE, -6.6, -3.0, zc, ZP - 0.4)
        solid(CASTLE - 0.4, CASTLE, 4.1, 6.6, zc, ZP - 0.4)
        zc = ZG(4.0) - 1.4
        boxr('jedwab3', 2.6, 7.6, -1.9, 1.9, zc + 0.03, zc + 0.12)      # the captain's carpet
        table((4.6, 0.2, zc + 0.1), math.pi / 2 + 0.1)
        chest((1.9, -3.6, zc), math.pi / 2, open_=True)
        chest((1.8, -1.2, zc), math.pi / 2 + 0.2, open_=False)
        with local((3.2, 4.3, zc)):                                    # the bunk
            boxr('deski', -2.2, 2.2, -0.95, 0.95, 0, 0.95)
            boxr('jedwab', -2.1, 1.2, -0.9, 0.9, 0.95, 1.2)
            boxr('zagiel', 1.25, 2.1, -0.75, 0.75, 0.95, 1.35)
            solid(-2.2, 2.2, -0.95, 0.95, 0, 1.2)
        barrel((7.6, 5.0, zc - 0.25), 0.85)
        sack((7.4, -5.0, zc - 0.2), 0.4, 0.9, 'przyprawa')
        lantern((5.0, -2.2, ZP - 2.1), 0.8, 260, 20, chain=1.0)

        # the poop deck, its stair, rails with a gap for the rope bridge
        for k in range(int((CASTLE - 0.6) / 1.15) + 1):
            x = 0.5 + k * 1.12
            hw = W(x) * 0.93 - 0.35
            boxr(rr.choice(('deski', 'stare')), x, x + 1.08, -hw, hw, ZP - 0.3, ZP, nobottom=False)
        walk(MS, 0.5, CASTLE, -5.6, 5.6, ZP)
        a, b_ = (CASTLE + 8.0, 4.3, ZG(17) - 1.4), (CASTLE + 0.2, 4.3, ZP)
        stairs(a, b_, 2.8, 11)
        FLIGHTS.append((tuple(P(a)), tuple(P(b_)), 2.8))
        for s in (-1, 1):
            hw = W(1.0) * 0.93 - 0.3
            rail([(0.3, y, ZP) for y in (s * 1.7, s * hw * 0.6, s * hw)], 2.4)
            solid(0.1, 0.5, min(s * 1.6, s * hw), max(s * 1.6, s * hw), ZP, ZP + 2.4)
        rail([(CASTLE - 0.2, y, ZP) for y in (-5.6, -2.6, 0.4, 2.7)], 2.4)
        solid(CASTLE - 0.4, CASTLE, -5.6, 2.7, ZP, ZP + 2.4)
        on_top((0.5, -5.2, ZP + 2.45), 0.9, 240, 22)
        on_top((0.5, 5.2, ZP + 2.45), 0.9, 240, 22)
        # the mizzen: a stump, its last canvas pulled down to the rails as a shelter for the watch
        log('drewno', (4.6, 0, ZP - 0.5), (4.4, 0.2, ZP + 7.0), 0.55, 7, 0.45)
        splinters('sloj', (4.4, 0.2, ZP + 7.0), (0, 0, 1), 0.45, 5, 5, 1.7)
        solid(4.0, 5.2, -0.6, 0.6, ZP, ZP + 6.0)
        torn('zagiel', (4.4, 0.6, ZP + 6.4), (4.5, 0.3, ZP + 6.0), (8.9, 5.6, ZP + 2.3), (0.8, 5.7, ZP + 2.4), 4, 4, (0, 0, -0.9), 71, 0.15, 'zagiel2', depth=0.32)
        coil((7.6, -4.4, ZP), 0.85)
        barrel((1.8, 4.2, ZP - 0.05), 0.8)

        # the main mast's stump
        log('drewno', (12.3, -3.2, zd - 0.5), (12.6, -3.4, zd + 5.0), 0.85, 8, 0.75)
        splinters('sloj', (12.6, -3.4, zd + 5.0), (0.05, 0, 1), 0.75, 7, 9, 2.4)
        cyl('belki', (12.3, -3.2, zd - 0.05), 1.15, 0.4, 8)
        solid(11.6, 13.2, -4.0, -2.5, zd, zd + 5.0)
        # cargo still lashed on the main deck
        crate((20.6, -5.0, zd - 0.2), 0.9, 0.1)
        crate((22.6, -5.0, zd - 0.2), 0.85, -0.15)
        crate((21.6, -5.0, zd + 1.55), 0.75, 0.3)
        barrel((24.6, -5.2, zd - 0.25), 0.9)
        coil((11.4, 1.0, zd), 0.85)
        lantern((15.3, -3.0, ZG(15.3) - 3.75), 0.8, 200, 18, chain=0.9)
        # the drowned hold
        barrel((6.0, -2.5, ZF + 0.78), 1.0, rot=(math.pi / 2, 0, 1.3))
        crate((5.0, 2.0, ZF), 1.0, 0.4, open_=True, fill='butelki')
        crate((9.0, -4.0, ZF), 1.05, -0.2)
        crate((9.2, -1.8, ZF), 0.95, 0.15)
        sack((10.0, 3.4, ZF), 0.6, 1.0, 'przyprawa')
        lantern((9.9, 0.6, ZG(9.9) - 3.75), 0.8, 220, 20, chain=0.9)
        for k in range(12):
            x = 2.0 + k * 2.1 + rr.uniform(-0.5, 0.5)
            weed(tuple(sec(x, rr.uniform(0.86, 0.99), 1) + Vector((0, 0.05, 0))), rr.uniform(1.5, 3.5), 300 + k)
        for k in range(7):
            weed(tuple(sec(2.0 + k * 3.1, rr.uniform(0.86, 0.99), -1)), rr.uniform(1.2, 2.8), 340 + k)
        net(tuple(sec(12.0, 1.0, -1) + Vector((0, -0.35, 0.4))), tuple(sec(18.6, 1.0, -1) + Vector((0, -0.35, 0.4))), 4.6, 0.5, 7)
    with group('rufa'):
        rope_ladder(MS, 26.2, -1, 0.3)


def side_walls(M, x0, x1, s, u, skip=None, step=3.0):
    x = x0
    while x < x1 - 0.01:
        xe = min(x1, x + step)
        if not (skip and skip[0] < (x + xe) / 2 < skip[1]):
            p, q = world(M, sec(x, u, s)), world(M, sec(xe, u, s))
            f0, f1 = world(M, sec(x, 0.8, s)), world(M, sec(xe, 0.8, s))
            for a, b_, z0, z1 in ((f0, f1, -2.0, (p.z + f0.z) / 2 + 0.6), (p, q, (p.z + f0.z) / 2 - 0.4, min(p.z, q.z))):
                L = math.hypot(b_.x - a.x, b_.y - a.y)
                SOLIDS.append(('box', round((a.x + b_.x) / 2, 2), round((a.y + b_.y) / 2, 2), round(L / 2 + 0.3, 2), 0.35,
                               round(math.degrees(math.atan2(b_.y - a.y, b_.x - a.x)) % 180.0, 1), round(z0, 2), round(z1, 2)))
        x = xe


def stem_curve(t):
    """The stem post's middle line, t 0 (the keel's end, in the sand) .. 1 (over the rail)."""
    pts = [(63.2, 0.0), (67.0, 0.9), (69.3, 3.4), (70.5, 6.8), (71.1, 10.2), (71.5, 13.4)]
    k = min(len(pts) - 2, int(t * (len(pts) - 1)))
    f = t * (len(pts) - 1) - k
    q = [pts[max(0, min(len(pts) - 1, k + i))] for i in (-1, 0, 1, 2)]
    return tuple(0.5 * (2 * q[1][i] + (q[2][i] - q[0][i]) * f + (2 * q[0][i] - 5 * q[1][i] + 4 * q[2][i] - q[3][i]) * f * f
                        + (3 * q[1][i] - q[0][i] - 3 * q[2][i] + q[3][i]) * f ** 3) for i in (0, 1))


def figurehead():
    """The sea drake, one body with the ship: the keel sweeps up into the stem post, the drake's neck is scarfed to its
    face (a long slanting joint under three iron straps, two wedges through it), square and as wide as the post at its foot,
    rounding as it climbs; carved leaves spring from the neck and run along both bows."""
    from rzezba import Shape, chain, cone, ball, smin, cut, slab
    # the post: a baulk 1.3 wide from the keel up to the rail; the upper third of its face is cut away for the scarf
    secs = []
    for k in range(13):
        t = k / 12
        x, z = stem_curve(t)
        x2, z2 = stem_curve(min(1, t + 0.02))
        x1, z1 = stem_curve(max(0, t - 0.02))
        d = Vector((x2 - x1, 0, z2 - z1)).normalized()
        f = Vector((d.z, 0, -d.x))                      # forwards, square to the post
        fore = 0.95 - 1.35 * max(0.0, (t - 0.42) / 0.58)
        p = Vector((x, 0, z))
        secs.append([p - f * 1.0 + Vector((0, -0.65, 0)), p + f * fore + Vector((0, -0.55, 0)), p + f * fore + Vector((0, 0.55, 0)), p - f * 1.0 + Vector((0, 0.65, 0))])
    loft(['belki'] * 4, secs, caps=('belki', 'belki'))
    neck = [(71.0, 0, 6.0), (71.6, 0, 8.6), (72.3, 0, 11.4), (72.5, 0, 14.0), (72.2, 0, 16.3), (73.0, 0, 18.4)]
    rad = [0.3, 0.55, 0.85, 1.02, 0.98, 1.05]
    H = 2.1                                             # (the head: v02's, so much higher)

    def fn(P):
        d = chain(P, neck, rad, 0.6)
        # its foot is a squared baulk, the post's own width, tapering down the scarf
        Q = P - np.array((71.55, 0, 8.6))
        c, s_ = math.cos(0.22), math.sin(0.22)
        Q = np.stack([Q[..., 0] * c - Q[..., 2] * s_, Q[..., 1], Q[..., 0] * s_ + Q[..., 2] * c], -1)
        w = np.clip((Q[..., 2] + 3.6) / 6.0, 0.12, 1.0)
        foot = slab(np.stack([Q[..., 0] + 0.35 * (1 - w), Q[..., 1], Q[..., 2]], -1) / np.stack([0.35 + 0.65 * w, np.ones_like(w), np.ones_like(w)], -1),
                    (0.95, 0.66, 3.5), 0.1) * 0.6
        d = smin(d, foot, 0.45)
        d = smin(d, cone(P, (72.8, 0, 16.6 + H), (77.0, 0, 15.9 + H), 1.15, 0.5), 0.5)
        d = smin(d, cone(P, (73.0, 0, 15.6 + H), (76.3, 0, 13.5 + H), 0.75, 0.32), 0.35)
        for s in (-1, 1):
            d = smin(d, cone(P, (73.4, s * 0.75, 17.4 + H), (75.4, s * 0.5, 17.0 + H), 0.42, 0.2), 0.25)      # the brow
            d = smin(d, chain(P, [(72.7, s * 0.7, 17.2 + H), (70.8, s * 1.35, 18.6 + H), (68.7, s * 1.5, 18.5 + H)], [0.42, 0.28, 0.08]), 0.2)
            d = smin(d, chain(P, [(72.6, s * 0.9, 15.6 + H), (71.0, s * 1.7, 15.8 + H), (69.8, s * 1.9, 16.6 + H)], [0.4, 0.22, 0.07]), 0.2)
            d = cut(d, ball(P, (74.5, s * 0.95, 16.75 + H), 0.3), 0.08)
            d = cut(d, ball(P, (77.1, s * 0.4, 16.3 + H), 0.18), 0.06)
        return d
    sh = Shape(fn, (67.4, -2.6, 4.2), (78.0, 2.6, 21.8), 0.22, 1050)
    b = bm('rzezba')
    vs = [b.verts.new(X() @ Vector(p)) for p in sh.v]
    for f in sh.f:
        try:
            b.faces.new([vs[int(i)] for i in f])
        except ValueError:
            pass
    for s in (-1, 1):
        ell('rdza', (74.5, s * 0.74, 16.72 + H), (0.2, 0.16, 0.16), 6, 4)
        for k in range(4):      # teeth, upper and lower
            x = 74.6 + k * 0.62
            cyl('pakla', (x, s * (0.6 - 0.07 * k), 15.86 - 0.08 * k + H), 0.13, 0.66, 4, 0.0, (math.pi, 0, 0))
            if k < 3:
                cyl('pakla', (x - 0.1, s * (0.42 - 0.05 * k), 14.85 - 0.38 * k + H), 0.12, 0.5, 4, 0.0)
    # the crest down the neck runs out into the post's own top; the throat's carved plates, each lapping the one below
    for k, (x, z, h) in enumerate(((72.1, 18.8, 1.5), (71.3, 16.8, 1.7), (71.4, 14.6, 1.6), (71.3, 12.6, 1.2))):
        hull('rzezba2', [(x, sy * 0.16, z + dz) for sy in (-1, 1) for dz in (-0.7, 0.5)] + [(x - h, 0, z + 0.75), (x + 0.7, 0, z), (x + 0.6, 0, z - 0.6)])
    for k in range(4):
        z = 12.8 + k * 1.28
        i = max(j for j in range(5) if neck[j][2] <= z)
        t = (z - neck[i][2]) / (neck[i + 1][2] - neck[i][2])
        x, r = neck[i][0] + (neck[i + 1][0] - neck[i][0]) * t, rad[i] + (rad[i + 1] - rad[i]) * t
        r = max(r, 0.72)
        w = 0.5 + 0.4 * r
        # one broad scute: its top tucked into the throat, its lower edge standing off it
        hull('rzezba2', [(x + r * 0.45, sy * w, z + 1.15) for sy in (-1, 1)] + [(x + r * 0.5, sy * w, z) for sy in (-1, 1)] +
             [(x + r * 0.98, sy * w * 0.45, z + 1.15) for sy in (-1, 1)] + [(x + r + 0.3, sy * w * 0.55, z) for sy in (-1, 1)])
    # the scarf's straps round post and neck, the wedges driven through the joint
    for z, xa, xb, w in ((7.2, 69.35, 71.85, 0.76), (9.5, 69.9, 72.62, 0.84)):
        M = mtx(((xa + xb) / 2, 0, z), (0, 0.2, 0))
        with frame(M):
            h = (xb - xa) / 2
            for sy in (-1, 1):
                boxr('metal', -h, h, sy * w - 0.09, sy * w + 0.09, -0.24, 0.24)
                for x in (-h * 0.6, 0.0, h * 0.6):
                    box('metal', (x, sy * (w + 0.12), 0), (0.24, 0.14, 0.24), (0, math.pi / 4, 0))
            boxr('metal', h - 0.09, h + 0.09, -w - 0.09, w + 0.09, -0.24, 0.24)
    for z, x in ((8.35, 71.05), (10.9, 71.65)):
        box('sloj', (x, 0, z), (0.5, 1.75, 0.34), (0, 0.55, 0))
    with frame(mtx((72.32, 0, 12.1), (0, 0.06, 0))):     # the gilt collar where the baulk becomes the neck
        cyl('zloto', (0, 0, -0.2), 1.2, 0.42, 10)
    # carved leaves: from the neck's sides back along the bows, lying on the planks, their ends curled
    for s in (-1, 1):
        for (xe, ua, ub, za, wide) in ((61.6, 0.985, 0.94, 11.6, 1.15), (64.4, 0.9, 0.8, 9.2, 0.85)):
            secs = []
            for k in range(8):
                t = k / 7
                x = 71.7 - (71.7 - xe) * t - (0.35 if za < 10 else 0.0) * (1 - t)
                if x > 69.4:                            # still on the post
                    p, nn = Vector((x, s * 0.62, za + 0.35 * t)), Vector((0, s, 0))
                else:
                    u = ua + (ub - ua) * (t - 0.2) / 0.8
                    p, nn = sec(x, u, s), nrm(x, u, s)
                up = nn.cross(Vector((s, 0, 0))).normalized()
                up = up if up.z > 0 else -up
                w = wide * (0.62 + 0.55 * math.sin(math.pi * min(1.0, t * 1.25))) * (1 - 0.72 * t * t)
                o = nn * 0.1
                secs.append([p + o - nn * 0.35 - up * w * 0.5, p + o + nn * 0.32 - up * w * 0.42, p + o + nn * 0.62 + up * w * 0.05,
                             p + o + nn * 0.3 + up * w * 0.6, p + o - nn * 0.35 + up * w * 0.62])
            loft(['rzezba', 'rzezba', 'rzezba2', 'rzezba2', 'rzezba2'], secs, caps=('rzezba', 'rzezba'))
            p, nn = sec(xe, ub, s), nrm(xe, ub, s)      # the curl
            q = nn.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            with frame(Matrix.Translation(p + nn * -0.05) @ q):
                cyl('rzezba', (0, 0, 0), wide * 0.62, 0.6, 8, wide * 0.5)
                cyl('zloto', (0, 0, 0.55), wide * 0.26, 0.2, 6, wide * 0.18)


def bow_half():
    rr = random.Random(23)
    with group('dziob'), frame(MB):
        hull_half(37.0, SL, rr, holes=[(-1, 1, 12, BREACH[0], BREACH[1])], break_end='x0')
        ribs(37.0, SL - 3.0, rr, bare=[(37.2, 0.93, 0.98), (35.2, 0.8, 0.9), (33.2, 0.55, 0.72)], gap=(-1, BREACH[0] + 0.6, BREACH[1] - 0.6))
        for x, um in ((BREACH[0] + 0.5, 0.96), (BREACH[1] - 0.2, 0.9)):   # the ribs the rock snapped, either side of the breach
            rib(x, -1, um)
        gunwale(39.5, SL - 1.2, 1)
        gunwale(41.0, BREACH[0] + 1.0, -1)
        gunwale(BREACH[1] - 1.0, SL - 1.2, -1)
        log('drewno', (SL - 7.5, 0, ZG(SL) - 1.2), (SL - 1.6, 0, ZG(SL) + 1.1), 0.6, 7, 0.52)
        splinters('sloj', (SL - 1.6, 0, ZG(SL) + 1.1), (1, 0, 0.4), 0.5, 5, 15, 1.8)
        figurehead()
        # the hold's floor, the stair up to the bow deck, the deck's beams (the middle open to the sky)
        floor(37.3, 64.0, ZF, rr, miss=0.06, jag='x0')
        zd = ZG(58.0) - 1.4
        deck_beams(37.0, SL - 4.0, skip=[(45.0, 57.0)])
        deck_planks(57.5, SL - 4.5, rr, full=True, holes=[(58.6, 63.4, -3.0, 1.8)])     # (stove in: the day falls on the camp)
        deck_planks(39.0, 57.6, rr, full=False, side_rows=2, land_gap=(BREACH[0] - 1.5, BREACH[1] + 0.5))
        for k in range(3):     # boards fallen into the hold, leaning on the sea side
            x = 39.6 + k * 1.7
            with local((x, 3.6 + k * 0.3, ZF), 0.2 * k, 1.0, rx=-0.3 - 0.07 * k):
                boxr(rr.choice(('deski', 'stare')), -0.55, 0.55, -0.12, 0.12, 0, 5.5 + 0.6 * k)
        for x in (46.3, 49.0, 51.7, 54.4):       # the stubs of the beams the sea took
            z, hw = ZG(x) - 1.4, half_at(x, ZG(x) - 1.4) - 0.1
            boxr('belki', x - 0.3, x + 0.3, 4.4 + 0.3 * (x % 2), hw, z - 0.85, z - 0.15)
        z, hw = ZG(58.0) - 1.4, half_at(58.0, ZG(58.0) - 1.4) - 0.1
        boxr('belki', 57.75, 58.35, -hw, hw, z - 0.85, z - 0.06)
        z, hw = ZG(56.4) - 1.4, half_at(56.4, ZG(56.4) - 1.4) - 0.1
        boxr('belki', 56.1, 56.7, -hw, -4.2, z - 0.85, z + 0.1)
        stairs((48.6, 3.6, ZF), (57.6, 3.6, zd), 3.0, 11)
        FLIGHTS.append((tuple(P((48.6, 3.6, ZF))), tuple(P((57.6, 3.6, zd))), 3.0))
        walk(MB, 37.6, 63.5, -5.2, 5.2, ZF)
        dz = lambda x: ZG(x) - 1.4  # noqa: E731
        walk(MB, 57.6, 58.7, -5.6, 5.4, dz)
        walk(MB, 58.7, 63.3, 1.8, 5.2, dz)
        walk(MB, 58.7, 63.3, -5.4, -3.0, dz)
        walk(MB, 63.3, 65.2, -4.6, 4.6, dz)
        walk(MB, 39.0, 57.6, 5.0, 7.0, dz)
        walk(MB, 39.0, BREACH[0] - 1.5, -7.0, -5.0, dz)
        # the foremast, leaning, snapped over its lookout's tub; shrouds; the last of the jib down to the drake
        mz = ZG(56.0) - 1.4
        top = Vector((54.6, -1.4, mz + 17.5))
        log('drewno', (56.0, 0, ZF), tuple(top), 0.75, 8, 0.5)
        splinters('sloj', tuple(top), (-0.15, -0.1, 1), 0.52, 6, 21, 2.6)
        solid(55.2, 56.8, -0.8, 0.8, ZF, ZF + 14)
        nest = Vector((54.95, -1.1, mz + 12.5))
        cyl('belki', tuple(nest), 1.7, 1.3, 8, 1.95)
        cyl('kadlub2', tuple(nest + Vector((0, 0, -0.6))), 1.0, 0.6, 8, 1.7)
        for s in (-1, 1):
            for dx in (-2.4, 0.2, 2.8):
                beam('lina', tuple(nest + Vector((dx * 0.2, s * 0.6, -0.4))), tuple(sec(56.0 + dx, 1.0, s) + Vector((0, 0, 0.3))), 0.12)
        stay = Vector((69.4, 0, ZG(SL) + 0.6))
        head = Vector((54.9, -1.2, mz + 16.2))
        beam('lina', tuple(head), tuple(stay), 0.13)
        torn('zagiel', tuple(head.lerp(stay, 0.12)), tuple(head.lerp(stay, 0.9)), (66.3, -2.2, ZG(66) + 0.5), (57.4, -2.6, mz + 3.6), 7, 5,
             (0.1, -2.6, -0.4), 83, 0.34, 'zagiel2', depth=0.62, hanks=5, sag=0.55)
        # its foot fallen in a heap over the bow deck
        for k, (x, y, w, h) in enumerate(((59.6, -3.6, 1.7, 1.0), (61.6, -4.0, 1.5, 1.25), (63.4, -3.2, 1.3, 0.8))):
            with local((x, y, ZG(x) - 1.4), 0.25 * (k - 1)):
                hull('zagiel2' if k == 1 else 'zagiel', [(sx * w, sy * 0.85, 0.0) for sx in (-1, 1) for sy in (-1, 1)] +
                     [(sx * w * 0.8 + 0.2, 0.25 * sx - 0.1, h * (0.75 + 0.25 * sx)) for sx in (-1, 1)] + [(0.1, -0.55, h * 0.8), (-0.3, 0.6, h * 0.55)])
        # the smugglers' camp in the hold: hammocks, the chart table, stools, the stacked contraband
        hammock((58.8, 0.5 - half_at(58.8, 7.0), 7.0), (65.0, 0.5 - half_at(65.0, 7.0), 7.0))
        hammock((58.8, half_at(58.8, 7.2) - 0.5, 7.2), (65.0, half_at(65.0, 7.2) - 0.5, 7.2), 'jedwab2')
        table((61.8, -2.5, ZF), 0.12)
        for x, y in ((59.3, -3.3), (61.6, -0.7)):
            cyl('belki', (x, y, ZF), 0.55, 1.2, 7, 0.5)
        crate((41.2, 3.4, ZF), 1.0, 0.2, open_=True, fill='jedwab')
        crate((43.4, 4.2, ZF), 1.0, -0.3)
        crate((45.6, 4.6, ZF), 1.0, 0.1)
        crate((44.5, 4.5, ZF + 2.0), 0.85, 0.2)
        for k in range(3):
            sack((54.9 + k * 1.35, -5.0 + 0.2 * (k % 2), ZF - 0.05), 0.2 + k * 0.5, 0.95, ('herbata', 'worek', 'przyprawa')[k])
        barrel((39.6, -4.2, ZF), 1.0)
        barrel((41.5, -4.6, ZF), 1.0)
        barrel((40.6, -4.4, ZF + 1.8), 0.9)
        barrel((62.6, 2.8, ZF), 0.95)
        barrel((60.6, 3.0, ZF), 0.95)
        for k in range(3):
            sack((47.0 + k * 1.4, 5.0 - (k % 2) * 0.5, ZF), k * 0.7, 0.95, 'worek' if k != 1 else 'herbata')
        chest((63.0, 0.4, ZF), -math.pi / 2, open_=True)
        lantern((51.7, 5.6, ZG(51.7) - 3.6), 0.9, 260, 22, chain=0.6)
        lantern((62.5, 2.6, ZG(62.5) - 3.75), 0.75, 220, 20, chain=0.9)
        lantern((40.9, 0.0, ZG(40.9) - 3.75), 0.8, 220, 20, chain=0.9)
        lantern((59.8, 0.0, ZG(59.8) - 3.75), 0.8, 260, 22, chain=0.9)
        for k in range(9):
            x = 39.0 + k * 3.0 + rr.uniform(-0.6, 0.6)
            weed(tuple(sec(x, rr.uniform(0.86, 0.99), 1) + Vector((0, 0.08, 0))), rr.uniform(1.5, 3.2), 400 + k)
        for k in range(3):
            weed(tuple(sec(65.2 + k * 1.3, 0.97, -1)), rr.uniform(1.0, 2.2), 430 + k)
        net(tuple(sec(39.6, 1.0, -1) + Vector((0, -0.35, 0.3))), tuple(sec(44.4, 1.0, -1) + Vector((0, -0.35, 0.3))), 4.4, 0.4, 13, nu=5)
    with group('dziob'):
        p = world(MB, tuple(sec(57.0, 1.0, -1)))
        rope_ladder(MB, 57.0, -1, round(sand_z(p.x - 0.8, p.y - 1.0), 2))


def spar(m, a, b_, r, r2, ends=(None, None), n=8, body=True):
    a, b_ = Vector(a), Vector(b_)
    log(m, a, b_, r, n, r2)
    d = b_ - a
    if ends[0] is not None:
        splinters('sloj', a, -d, r * 0.95, 7, ends[0], 2.4)
    if ends[1] is not None:
        splinters('sloj', b_, d, r2 * 0.95, 6, ends[1], 1.8)
    if body:
        n = max(1, int(d.length / 4))
        for k in range(n):
            p, q = a.lerp(b_, k / n), a.lerp(b_, (k + 1) / n)
            SOLIDS.append(('box', round((p.x + q.x) / 2, 2), round((p.y + q.y) / 2, 2), round(math.hypot(q.x - p.x, q.y - p.y) / 2, 2), round(r, 2),
                           round(math.degrees(math.atan2(d.y, d.x)) % 180.0, 1), round(min(p.z, q.z) - r, 2), round((p.z + q.z) / 2 + r * 0.8, 2)))


def gap_and_beach():
    """World-placed pieces: the gangway between the breaks, the planks into the bow, the snapped mast's two lengths on the
    seaward sand, the yard under its sail along the bow, the anchor, the spilled cargo."""
    rr = random.Random(31)
    with group('ladunek'):
        a = world(MB, (38.8, -0.6, ZF)) + Vector((0, 0, 0.05))
        b_ = world(MS, (28.0, -0.6, ZF)) + Vector((0, 0, 0.05))
        d = (b_ - a).normalized()
        side = d.cross(Vector((0, 0, 1))).normalized()
        for off in (-0.65, 0.65):
            beam('stare', a + side * off, b_ + side * off, 0.3, 1.2)
        for k in range(1, 8):
            p = a.lerp(b_, k / 8)
            beam('belki', p - side * 1.4 + Vector((0, 0, 0.2)), p + side * 1.4 + Vector((0, 0, 0.2)), 0.2, 0.35)
        FLIGHTS.append((tuple(a), tuple(b_), 2.8))
        # planks from the sand into the break and into the torn side
        for (lp, wp, n) in (((38.5, -3.4, ZF), (33.0, -6.0), 2), ((49.5, -4.6, ZF), (49.5, -13.0), 4)):
            top = world(MB, lp)
            wp = bow_xy(*wp)
            bot = Vector(on_sand(*wp, -0.05))
            d = top - bot
            side = Vector((-d.y, d.x, 0)).normalized()
            for k in range(n):
                off = (k - (n - 1) / 2) * 1.24
                e = rr.uniform(-0.5, 0.3)
                beam(rr.choice(('stare', 'deski')), bot + side * off + d.normalized() * e, top + side * off, 0.25, 1.15)
            FLIGHTS.append((tuple(bot), tuple(top), 1.24 * n))
        # the anchor on its side in the sand, one fluke dug in, a parted length of its chain running into the sand
        ax_, ay_ = 19.0, -23.4
        anc = Vector(on_sand(ax_, ay_, 0.1))
        n = 6
        for k in range(n):
            p, q = (Vector(on_sand(anc.x + 7.5 * t, anc.y - 1.6 * math.sin(t * 5.0) - 1.0 * t, 0.14 - 0.3 * t * t)) for t in (k / n, (k + 1) / n))
            beam('rdza', p, q, 0.2 if k % 2 else 0.42, 0.42 if k % 2 else 0.2)
        with local(tuple(anc), 3.6, 0.95, ry=math.pi / 2 - 0.05):
            with local((0, 0, 0), 0.45):
                beam('rdza', (0, 0, -0.4), (0, 0, 5.8), 0.55)
                for s in (-1, 1):
                    beam('rdza', (0, 0, 5.8), (s * 1.6, 0, 5.4), 0.5)
                    beam('rdza', (s * 1.6, 0, 5.4), (s * 2.6, 0, 4.4), 0.45)
                    beam('rdza', (s * 2.6, 0, 4.4), (s * 2.9, 0, 3.4), 0.4)
                    hull('rdza', [(s * 2.2, sy * 0.1, 4.5) for sy in (-1, 1)] + [(s * 3.4, sy * 0.1, 4.0) for sy in (-1, 1)]
                         + [(s * 3.0, sy * 0.1, 2.7) for sy in (-1, 1)] + [(s * 2.5, 0, 4.0)])
                cyl('rdza', (-0.0, 0.18, -0.7), 0.65, 0.3, 8, 0.65, rot=(math.pi / 2, 0, 0))
        # contraband spilled out of the breach (bow-local ground points)
        spill = [('crate', (42.6, -10.6), 0.4, {}), ('crate', (40.4, -9.6), -0.2, {'open_': True, 'fill': 'butelki'}),
                 ('crate', (41.6, -10.2), 0.9, {'z': 2.0, 's': 0.8}), ('barrel', (44.6, -11.2), 0.0, {}),
                 ('barrel', (46.0, -12.8), 0.0, {'rot': (math.pi / 2, 0, -0.4)}), ('silk', (54.4, -13.4), 0.5, {'m': 'jedwab', 'unroll': -3.0}),
                 ('silk', (45.6, -15.2), 1.1, {'m': 'jedwab3', 'unroll': 2.8}), ('sack', (54.6, -10.6), 0.2, {'m': 'przyprawa'}),
                 ('sack', (55.9, -10.9), 1.2, {'m': 'worek'}), ('sack', (55.2, -11.9), 2.2, {'m': 'herbata'}),
                 ('chest', (57.8, -12.2), 0.4, {}), ('barrel', (33.0, -10.5), 0.0, {'rot': (math.pi / 2, 0, 0.7)}),
                 ('crate', (34.6, -9.4), 0.7, {})]
        for kind, xy, rz, kw in spill:
            x, y = bow_xy(*xy)
            kw = dict(kw)
            z = sand_z(x, y) + kw.pop('z', 0.0)
            if kind == 'crate':
                crate((x, y, z - 0.12), kw.pop('s', 1.0), rz, **kw)
            elif kind == 'barrel':
                rot = kw.get('rot', (0, 0, 0))
                barrel((x, y, z + (0.8 if rot[0] else -0.1)), 1.0, rot=rot)
            elif kind == 'silk':
                silk_bolt((x, y, z - 0.05), rz, kw['m'], unroll=kw.get('unroll', 0.0))
            elif kind == 'sack':
                sack((x, y, z - 0.1), rz, 1.0, kw['m'])
            else:
                chest((x, y, z - 0.1), rz, open_=False)
        for k in range(3):
            x, y = bow_xy(rr.uniform(40, 56), rr.uniform(-17, -13.5))
            bottle(on_sand(x, y, 0.15), 0.9, rr.choice(('butelka', 'butelka2')), rot=(math.pi / 2, 0, rr.uniform(0, 6)))
    with group('maszt'):
        # the main mast, snapped twice: its foot length leans on the bow's seaward rail, its topmast lies off by the water
        foot, rest = Vector(on_sand(55.0, -13.5, 0.3)), world(MB, tuple(sec(59.0, 1.0, 1) + Vector((0, -0.4, 1.2))))
        over = rest + (rest - foot).normalized() * 3.0
        spar('drewno', foot, over, 1.05, 0.8, (41, 43))
        for t in (0.35, 0.62):
            p = foot.lerp(over, t)
            with frame(Matrix.Translation(p) @ (over - foot).to_track_quat('Z', 'Y').to_matrix().to_4x4()):
                cyl('metal', (0, 0, 0), 1.05 - 0.18 * t, 0.5, 8)
        a, b_ = Vector(on_sand(51.5, -6.4, 0.45)), Vector(on_sand(64.5, -1.0, 0.45))
        spar('drewno', a, b_, 0.72, 0.42, (45, 47))
        rope(a.lerp(b_, 0.25) + Vector((0, 0, 0.5)), foot + Vector((-1.0, 0.5, 0.2)), 0.2, 0.16, n=4)
        # the yard on the sand along the bow's land side, its sail still over the rail: the lookouts' lean-to
        p0, p1 = world(MB, tuple(sec(59.6, 1.0, -1) + Vector((0, -0.15, 0.5)))), world(MB, tuple(sec(67.0, 1.0, -1) + Vector((0, -0.15, 0.5))))
        q0, q1 = Vector(on_sand(*bow_xy(58.8, -11.2), 0.35)), Vector(on_sand(*bow_xy(69.0, -7.2), 0.35))
        e = (q1 - q0).normalized()
        spar('belki', q0 - e * 1.2, q1 + e * 1.6, 0.4, 0.3, (51, 53), 7, body=False)
        top = torn('zagiel', p0, p1, q1 + Vector((0, 0, 0.35)), q0 + Vector((0, 0, 0.35)), 6, 5, (0, 0, -3.4), 91, 0.0, 'zagiel2', depth=0.85, hanks=3, sag=0.9)
        # past the yard the rest of it lies heaped on the sand in the same folds
        out_ = Vector((e.y, -e.x, 0))
        out_ = out_ if out_.dot(q0 - p0) > 0 else -out_
        rr2 = random.Random(92)
        foot = top[-1]
        for j in range(0, len(foot) - 2, 2):
            pa, pm, pb = foot[j], foot[j + 1], foot[j + 2]
            w, h = rr2.uniform(1.7, 2.7), rr2.uniform(0.75, 1.15)
            pts = []
            for p, f, g in ((pa, 0.8, 0.45), (pm, 1.0, 1.0), (pb, 0.75, 0.4)):
                for t, zz in ((-0.1, 0.9), (0.5, 1.0), (0.85, 0.5), (1.0, 0.04)):
                    q = Vector((p.x, p.y, 0)) + out_ * w * f * t + e * (0.35 if p is pb else -0.35 if p is pa else 0)
                    pts.append((q.x, q.y, sand_z(q.x, q.y) + h * zz * g))
                q = Vector((p.x, p.y, 0))
                pts.append((q.x, q.y, sand_z(q.x, q.y) - 0.1))
            hull('zagiel2' if j == 4 else 'zagiel', pts)


# ================================================================ the Elite's place: the hull's burst middle
DEN = (-19.0, -31.0)        # Data/WorldModels camp.elite
DEN_R = 18.0                # its free circle (20.7 studs in the game)
DEN_Z = 3.14                # its floor, level: a hand over the sand's 3
DEN_A = -21.0               # the keel's bearing: open towards the plaza


def den_frame():
    return mtx((DEN[0], DEN[1], 0.0), (0, 0, math.radians(DEN_A)))


def den_z(u, v):
    p = den_frame() @ Vector((u, v, 0))
    return sand_z(p.x, p.y)


def burst_hold():
    """The hull's middle, torn out by the storm and burst open on the beach: its bottom planks pressed into the sand, two
    rows of great ribs splayed round them, the lowest planking still on the ribs; at the cliff's end the captain's canopy."""
    rr = random.Random(43)
    F = den_frame()
    with group('zebra'), frame(F):
        # the hull's bottom, laid flat by the sea: one level round of planks at DEN_Z, side by side along the keel, a dark
        # keelson through its middle and dark strakes at its rim (no collision: the pad under it is level, a hand lower)
        R_ = 16.6
        for k in range(23):
            v = -14.3 + k * 1.3
            half = math.sqrt(max(0.0, R_ ** 2 - (abs(v) + 0.65) ** 2))
            mid = k == 11
            u, j = -half - (0.0 if mid else rr.uniform(-0.2, 0.6)), 0
            end = half + (0.0 if mid else rr.uniform(-0.2, 0.6))
            while u < end - 0.2:
                e = end if mid else u + rr.uniform(6.0, 11.0)
                e = end if end - e < 3.5 else e
                boxr('kadlub2' if mid else ('stare', 'deski', 'stare', 'stare2', 'deski')[(k * 3 + j * 2) % 5], u + 0.04, e - 0.04, v - 0.61, v + 0.61,
                     DEN_Z - 0.5, DEN_Z - (0.0 if mid else rr.uniform(0.0, 0.03)), nobottom=True)
                u, j = e, j + 1
        n = 20
        for k in range(n):
            a0, a1 = math.tau * k / n + 0.015, math.tau * (k + 1) / n - 0.015
            low = min(den_z(17.6 * math.cos(q), 17.6 * math.sin(q)) for q in (a0, a1)) - 0.35
            hull('kadlub2', [(r * math.cos(q), r * math.sin(q), z) for q in (a0, a1) for r in (16.3, 17.5) for z in (min(low, DEN_Z - 0.5), DEN_Z + 0.06)])
        # the ribs
        for s in (-1, 1):
            hs = ((9.0, 12.5, 14.0, 11.0, 13.0, 7.5, 4.0) if s > 0 else (8.0, 10.5, 7.0, 11.5, 9.0, 5.5, 3.2))
            feet = []
            for k, h in enumerate(hs):
                u = -15.6 + k * 5.0
                v0 = 18.7 + (0.5 if k in (0, 6) else 0.0)
                z = den_z(u, s * v0)
                bend = rr.uniform(0.85, 1.15)
                pts = [(u, s * (v0 - 2.4), z - 0.45), (u + 0.05, s * v0, z + 0.35), (u + 0.1, s * (v0 + 1.5), z + 2.2)]
                for zz, dv in ((5.0, 2.4), (8.0, 2.6 * bend), (11.0, 2.0 * bend), (14.0, 0.8 * bend)):
                    if zz < h:
                        pts.append((u + rr.uniform(-0.1, 0.2), s * (v0 + dv), z + zz))
                last = Vector(pts[-1])
                for i, (p, q) in enumerate(zip(pts, pts[1:])):
                    t = 1.25 - 0.13 * i
                    beam('belki' if k % 2 else 'kadlub2', p, Vector(q) + (Vector(q) - Vector(p)).normalized() * 0.2, t, t * 0.8)
                splinters('sloj', tuple(last), (0.1, -s * 0.15, 1), 0.42, 3, 600 + k * 7 + s, 1.6)
                feet.append((u, v0, z, h))
                solid(u - 0.6, u + 0.6, s * (v0 + 0.9) - 1.0, s * (v0 + 0.9) + 1.0, z, z + 5)
            # planking outside the ribs, torn off in steps
            for j, (dv, zz) in enumerate(((0.75, 0.85), (1.88, 2.3), (2.66, 3.75), (2.85, 5.25))):
                for k in range(6):
                    if rr.random() < (0.12, 0.3, 0.45, 0.62)[j] or hs[k] < zz + 1.0 or hs[k + 1] < zz + 1.0:
                        continue
                    u0, v0, z0, _ = feet[k]
                    u1, v1, z1, _ = feet[k + 1]
                    a, b_ = Vector((u0 - rr.uniform(0.1, 1.2), s * (v0 + dv + 0.35), z0 + zz)), Vector((u1 + rr.uniform(0.1, 1.2), s * (v1 + dv + 0.35), z1 + zz + rr.uniform(-0.15, 0.15)))
                    d = b_ - a
                    with frame(Matrix.Translation((a + b_) / 2) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
                               @ Matrix.Rotation(-math.asin(d.z / d.length), 4, 'Y') @ Matrix.Rotation(-s * (0.75, 0.45, 0.2, 0.05)[j], 4, 'X')):
                        boxr(('mokry', 'kadlub2', 'pas', 'kadlub')[j], -d.length / 2, d.length / 2, -0.3, 0.26, -0.72, 0.72)
                    if j == 1:
                        with local((0, 0, z0)):
                            solid(u0, u1, a.y - 0.4, a.y + 0.4, 0, 3.0)
            # lanterns nailed to the ribs, nets between them
            for k in ((1, 4) if s > 0 else (1, 3)):
                u, v0, z, _ = feet[k]
                box('metal', (u + 0.1, s * (v0 + 1.6), z + 5.5), (0.3, 1.4, 0.25))
                lantern((u + 0.1, s * (v0 + 0.95), z + 4.7), 0.85, 260, 20)
        u, v0, z = -10.3, 17.0, den_z(-10.3, 18.7)
        net((-10.5, 20.6, z + 8.3), (-5.7, 20.6, z + 8.0), 4.8, 0.5, 17, hint=(0, -1, 0), nu=4, nv=4)

    # ---- the captain's canopy and the hoard, against the cliff
    with group('zebra'), frame(F @ Matrix.Translation((-1.5, 0, 0))):
        z = den_z(-20.5, 0)

        def g(u, v):
            return den_z(u - 1.5, v) - 0.08
        for s in (-1, 1):
            log('belki', (-17.2, s * 7.0, g(-17.2, s * 7.0) - 0.8), (-17.5, s * 7.3, z + 9.4), 0.42, 7, 0.34)
            solid(-17.9, -16.9, s * 7.1 - 0.5, s * 7.1 + 0.5, z, z + 8)
            log('belki', (-26.0, s * 7.4, g(-26.0, s * 7.4) - 0.8), (-26.2, s * 7.6, z + 7.2), 0.4, 7, 0.34)
            rope((-17.5, s * 7.3, z + 9.2), (-15.9, s * 11.0, den_z(-17.4, s * 11.0)), -0.05, 0.14)
        torn('zagiel', (-26.4, -7.9, z + 7.3), (-26.4, 7.9, z + 7.3), (-16.2, 8.4, z + 9.2), (-16.2, -8.4, z + 9.2), 7, 5, (0, 0, -1.9), 97, 0.0, 'plachta', 0.1, depth=0.42)
        rr3, val = random.Random(98), []
        for i, h in enumerate((0.0, 0.9, 1.9)):
            val.append([(-16.2 + (0.3 if j % 2 else -0.22) * (0.4 + 0.5 * i), -8.4 + 16.8 * j / 14,
                         z + 9.2 - h * (1.25 if j in (0, 1, 13, 14) else 0.8) - (rr3.uniform(0, 0.5) if i == 2 else 0)) for j in range(15)])
        sheet('zagiel', val, 0.08, hint=(1, 0, 0))
        beam('belki', (-16.2, -8.6, z + 9.25), (-16.2, 8.6, z + 9.25), 0.34)
        # the captain's seat: a carved chair of the ship's timbers on a step of planks
        with local((-21.0, 0, z), 0.0):
            boxr('stare', -2.6, 2.6, -3.2, 3.2, -0.5, 0.55)
            boxr('kadlub2', -2.75, 2.75, -3.35, 3.35, -0.5, 0.3)
            boxr('rzezba2', -1.1, 0.9, -1.3, 1.3, 0.55, 2.2)
            boxr('jedwab3', -0.9, 0.95, -1.05, 1.05, 2.2, 2.45)
            for sy in (-1, 1):
                boxr('rzezba', -1.2, 1.0, sy * 1.5 - 0.22, sy * 1.5 + 0.22, 0.55, 3.35)
                hull('rzezba', [(-1.35, sy * 1.3, 0.55), (-0.75, sy * 1.3, 0.55), (-1.35, sy * 1.75, 0.55), (-0.75, sy * 1.75, 0.55),
                                (-2.0, sy * 1.5, 6.4), (-1.6, sy * 1.7, 6.2), (-1.9, sy * 2.6, 7.6)])
            for k, (y, h) in enumerate(((-0.95, 5.6), (-0.32, 6.6), (0.32, 6.3), (0.95, 5.5))):
                with local((-1.05, y, 2.2), 0, 1, ry=-0.12):
                    boxr(('kadlub', 'pas', 'kadlub', 'kadlub2')[k], -0.12, 0.14, -0.3, 0.3, 0, h - 2.2)
            solid(-2.7, 2.7, -3.3, 3.3, 0, 0.55)
            solid(-1.9, 1.0, -1.8, 1.8, 0.55, 5.5)
        # the hoard round it
        crate((-23.6, -4.6, g(-23.6, -4.6)), 1.1, 0.1)
        crate((-23.7, -6.6, g(-23.7, -6.6)), 1.0, -0.2)
        crate((-23.7, -5.5, g(-23.7, -5.5) + 2.15), 0.95, 0.35)
        crate((-21.0, -6.2, g(-21.0, -6.2)), 1.0, 0.4, open_=True, fill='jedwab')
        crate((-23.8, 5.0, g(-23.8, 5.0)), 1.1, -0.1)
        crate((-23.8, 5.2, g(-23.8, 5.2) + 2.15), 0.9, 0.2)
        crate((-21.4, 6.6, g(-21.4, 6.6)), 1.0, 0.2, open_=True, fill='butelki')
        barrel((-24.0, 2.6, g(-24.0, 2.6)), 1.05)
        barrel((-24.2, -2.0, g(-24.2, -2.0)), 1.05)
        chest((-18.2, -4.4, g(-18.2, -4.4)), -math.pi / 2 + math.pi + 0.3, open_=True)
        chest((-18.4, 4.6, g(-18.4, 4.6)), math.pi / 2 - 0.35, open_=True)
        hull('zloto', [(-16.9 + 1.3 * math.cos(a), -4.0 + 1.0 * math.sin(a), g(-16.9, -4.0)) for a in [i * math.tau / 7 for i in range(7)]] + [(-17.2, -4.1, g(-17.2, -4) + 0.65)])
        on_top((-20.6, -2.6, z + 0.55), 0.9, 260, 22)
        on_top((-20.6, 2.6, z + 0.55), 0.9, 260, 22)
        silk_bolt((-18.9, 6.8, g(-18.9, 6.8)), 0.4, 'jedwab')
        silk_bolt((-18.6, -6.9, g(-18.6, -6.9)), -0.3, 'jedwab2')


# ================================================================ the cliff, the cave
CAVE = (20.0, 44.0, 15.0)     # cave mouth y span and roof height
CLIFF_Y = (-46.0, 52.5)


def cliff_top(y):
    return 24.0 if y > -4 else max(5.0, 24.0 - (-4 - y) * 0.45)


LEV = (0.0, 0.125, 0.29, 0.45, 0.625, 0.79, 0.92, 1.0)      # the strata (shares of the height; 0.625: the cave's roof)


def cliff_and_cave():
    """The sea cliff: one closed body of broken strata from under the ground to its turf, a grassy way up its landward
    slope, the smugglers' sea cave through its foot (mouth facing east)."""
    rr = random.Random(41)
    with group('jaskinia'):
        ys = [-46.0, -41.0, -36.5, -31.0, -26.0, -20.5, -15.0, -9.5, -4.0, 2.0, 8.0, 14.0, 20.0, 26.0, 32.0, 38.0, 44.0, 48.5, 52.5]
        xs = [-51.0, -58.0, -66.0]
        ring = [(-44.0, y, 1, 0) for y in ys] + [(x, ys[-1], 0, 1) for x in xs] + [(-75.0, y, -1, 0) for y in reversed(ys)] + [(x, ys[0], 0, -1) for x in reversed(xs)]
        N, ne = len(ring), len(ys)
        V = []
        for i, (x, y, nx, ny) in enumerate(ring):
            top = cliff_top(y)
            lo = min(sand_z(x, y), 0.0 if y > -4 else 99.0) - 1.6
            lo = max(lo, -10.0)
            col = []
            buttress = rr.uniform(-1.2, 1.0) if i < ne else rr.uniform(-1.5, 3.0)
            for k, f in enumerate(LEV):
                z = lo + (top - lo) * f if y < 14 or i >= ne else (lo if k == 0 else 24.0 * f)
                hang = 1.05 if k % 2 else -0.6
                o = buttress + hang + rr.uniform(-0.5, 0.5) - (max(z, 0) * 0.13 if i < ne else max(z, 0) * 0.08)
                if k == len(LEV) - 1:
                    o -= 0.7
                w = 0.0 if y in (ys[0], ys[-1]) and not ny else rr.uniform(-0.9, 0.9)
                dz = 0.0 if k in (0, len(LEV) - 1) else rr.uniform(-0.45, 0.45)
                if i < ne and 14.0 <= y <= 44.0:
                    o, w = min(o, 0.6 - max(z, 0) * 0.1), 0.0
                px, py, pz = x + nx * o + (0 if nx else w * 0.5), y + ny * o + (w if nx else 0), z + dz
                col.append(Vector((px, py, pz)))
            V.append(col)
        # the mouth: its shoulders drawn down into an arch
        i0, i1 = ys.index(CAVE[0]), ys.index(CAVE[1])
        for i in (i0, i1):
            V[i][4].z = 13.2

        def quad(m, a, b_, c, d, flip=False):
            b = bm(m)
            for t in ((a, b_, c), (a, c, d)) if (a - c).length < (b_ - d).length else ((a, b_, d), (b_, c, d)):
                t = tuple(reversed(t)) if flip else t
                if (t[1] - t[0]).cross(t[2] - t[0]).length > 1e-4:
                    b.faces.new([b.verts.new(X() @ p) for p in t])
        for i in range(N):
            j = (i + 1) % N
            for k in range(len(LEV) - 1):
                if i0 <= i < i1 and k < 4:
                    continue
                m = 'skala_m' if V[i][k + 1].z < 3.2 and ring[i][1] > -4 else ('skala', 'skala2', 'skala3', 'skala')[(k + (i * 7) % 3 // 2) % 4]
                quad(m, V[i][k], V[j][k], V[j][k + 1], V[i][k + 1])
        # the cave: the mouth's own edge drawn inwards
        edge = [V[i0][k] for k in range(5)] + [V[i][4] for i in range(i0 + 1, i1)] + [V[i1][k] for k in range(4, -1, -1)]
        cy = (CAVE[0] + CAVE[1]) / 2
        rings = [edge]
        for x, s, sz in ((-51.0, 1.02, 1.03), (-59.0, 1.0, 1.0), (-67.0, 0.94, 0.9)):
            rings.append([Vector((x + rr.uniform(-0.8, 0.8), cy + (p.y - cy) * s + rr.uniform(-0.5, 0.5), p.z * sz + (rr.uniform(-0.5, 0.5) if p.z > 0 else 0)))
                          for p in edge])
        for a, b_ in zip(rings, rings[1:]):
            for k in range(len(edge) - 1):
                quad('jaskinia' if k % 3 else 'jaskinia2', a[k], a[k + 1], b_[k + 1], b_[k], flip=True)
        back = rings[-1]
        c = Vector((-69.0, cy, 5.0))
        for k in range(len(back) - 1):
            bm('jaskinia').faces.new([bm('jaskinia').verts.new(p) for p in (back[k + 1], back[k], c)])
        # the turf: from rim to rim, the way up from the land; tufts over the edge
        west = {y: V[ne + len(xs) + (ne - 1 - k)] for k, y in enumerate(ys)}
        rows = []
        for k, y in enumerate(ys):
            e, w = V[k][-1], west[y][-1]
            mids = []
            for q, x in enumerate(xs):
                if k == ne - 1:
                    mids.append(V[ne + q][-1])
                elif k == 0:
                    mids.append(V[N - 1 - q][-1])
                else:
                    mids.append(Vector((x + rr.uniform(-1.8, 1.8), y + rr.uniform(-1.2, 1.2), cliff_top(y) + rr.uniform(-0.35, 0.25))))
            rows.append([e] + mids + [w])
        for a, b_ in zip(rows, rows[1:]):
            for q in range(len(a) - 1):
                quad('trawa', a[q], b_[q], b_[q + 1], a[q + 1])
        for k in range(1, ne - 1):       # turf hanging over the rim, broken
            if rr.random() < 0.75:
                p, q = V[k][-1], V[k + 1][-1]
                d = q - p
                hull('trawa', [p + Vector((-0.6, 0.2, 0.05)), q + Vector((-0.6, -0.2, 0.05)), p + Vector((0.45, d.y * 0.1, 0.12)), q + Vector((0.45, -d.y * 0.1, 0.12)),
                               p.lerp(q, 0.35) + Vector((0.55, 0, -1.1)), p.lerp(q, 0.7) + Vector((0.5, 0, -0.7)), p.lerp(q, 0.5) + Vector((-0.8, 0, 0.35))])
        # the way up: flat stones trodden into the turf, outcrops and tufts beside it
        for k in range(13):
            y = -43.0 + k * 3.6
            x = -58.0 + 4.0 * math.sin(k * 0.55)
            z = cliff_top(y)
            tilt = 0.42 if y < -5.5 else 0.0
            hull('skala3' if k % 2 else 'skala2', [(math.cos(t) * 1.25, math.sin(t) * 0.95 * q, w) for t in [i * math.tau / 5 + k for i in range(5)] for q, w in ((1.0, -0.5), (0.92, 0.22))],
                 mtx((x, y, z), (tilt, 0, 0)))
        for k, (x, y, q, h) in enumerate(((-49.5, -30.0, 2.4, 2.0), (-68.0, -24.0, 3.2, 2.8), (-70.0, 0.0, 3.6, 3.4), (-50.0, -13.0, 1.8, 1.5), (-66.0, 30.0, 3.4, 2.6),
                                          (-50.0, 36.0, 2.6, 2.0), (-62.0, 46.0, 2.2, 1.6))):
            rock(('skala', 'skala2')[k % 2], (x, y, cliff_top(y) + h * 0.25), (q, q * 0.8, h), 570 + k, 11, flat=0.6)
            for t in range(3):
                a = t * 2.1 + k
                p = Vector((x + (q + 0.4) * math.cos(a), y + (q * 0.8 + 0.4) * math.sin(a), 0))
                p.z = cliff_top(p.y)
                hull('trawa2', [tuple(p + Vector((0.5 * math.cos(j * 2.09), 0.5 * math.sin(j * 2.09), -0.4))) for j in range(3)] + [tuple(p + Vector((0.3, 0.1, 1.2)))])
        # fallen blocks at the foot, deep enough to stand in the sea bed
        for k, (x, y, s, h) in enumerate(((-42.5, 9.0, 3.0, 4.2), (-42.8, 47.0, 4.2, 5.0), (-45.0, -46.0, 4.5, 4.6), (-43.6, -38.0, 2.6, 3.2), (-42.6, 0.0, 2.4, 3.0),
                                          (-77.0, -44.0, 4.0, 5.0), (-75.6, 20.0, 4.0, 6.0), (-62.0, 52.8, 4.0, 6.0), (-58.0, -48.0, 3.6, 3.4))):
            stone('skala_m' if y > 5 else ('skala', 'skala2')[k % 2], x, y, s, s * rr.uniform(0.75, 1.0), h, 509 + k)


def stone(m, x, y, rx, ry, h, seed, n=11):
    """A rock that stands in its ground: from 1.2 under the ground's lowest place under it to `h` over the ground (or the
    water)."""
    g0 = min(sand_z(x + dx * rx * 0.7, y + dy * ry * 0.7) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) - 1.2
    base = max(sand_z(x, y), -0.2)
    top = base + h
    rock(m, (x, y, (g0 + top) / 2), (rx, ry, (top - g0) / 2 * 1.12), seed, n, flat=0.86, rz=(seed * 37 % 63) / 10)
    if h > 2.2 and rx > 2.0:
        SOLIDS.append(('cyl', x, y, round(min(rx, ry) * 0.75, 2), round(min(rx, ry) * 0.75, 2), 0.0, round(g0, 2), round(base + h * 0.72, 2)))


def cave_dock():
    """Hidden smugglers' dock: jetty in the cave, stair to the landing at the mouth, rope bridge to the stern, stair down to
    the beach, moored boat, stacked contraband, lanterns on posts."""
    rr = random.Random(51)
    with group('przystan'):
        zj = 1.8

        def jetty(x0, x1, y0, y1, along='x'):
            ln = (x1 - x0) if along == 'x' else (y1 - y0)
            n = int(ln / 1.15)
            for k in range(n):
                t0, t1 = k * ln / n + 0.04, (k + 1) * ln / n - 0.04
                m, a, b_ = rr.choice(('stare', 'deski', 'stare2')), rr.uniform(0, 0.2), rr.uniform(0, 0.2)
                if along == 'x':
                    boxr(m, x0 + t0, x0 + t1, y0 - a, y1 + b_, zj - 0.35, zj, nobottom=True)
                else:
                    boxr(m, x0 - a, x1 + b_, y0 + t0, y0 + t1, zj - 0.35, zj, nobottom=True)
            for e in (0, 1):
                n = int(ln / 5.0)
                for k in range(n + 1):
                    t = 0.4 + k * (ln - 0.8) / n
                    x, y = (x0 + t, (y0 + 0.4, y1 - 0.4)[e]) if along == 'x' else ((x0 + 0.4, x1 - 0.4)[e], y0 + t)
                    z = min(sand_z(x, y), -1) - 0.8
                    cyl('mokry', (x, y, z), 0.45, zj - 0.9 - z, 6, 0.4)
                if along == 'x':
                    boxr('belki', x0, x1, (y0 + 0.4, y1 - 0.4)[e] - 0.3, (y0 + 0.4, y1 - 0.4)[e] + 0.3, zj - 0.95, zj - 0.28)
                else:
                    boxr('belki', (x0 + 0.4, x1 - 0.4)[e] - 0.3, (x0 + 0.4, x1 - 0.4)[e] + 0.3, y0, y1, zj - 0.95, zj - 0.28)
            solid(x0, x1, y0, y1, zj - 0.8, zj)
        jetty(-61.0, -39.0, 29.0, 33.0)
        jetty(-61.0, -57.0, 22.3, 29.0, along='y')
        for x in (-40.0, -45.0):
            cyl('belki', (x, 32.6, zj - 0.1), 0.35, 1.7, 6, 0.3)
            cyl('lina', (x, 32.6, zj + 0.9), 0.4, 0.3, 6)
        stairs((-57.0, 23.8, zj), (-44.5, 23.8, 9.0), 2.8, 14)
        FLIGHTS.append(((-57.0, 23.8, zj), (-44.5, 23.8, 9.0), 2.6))
        for k in range(4):
            x = -56.0 + k * 3.6
            beam('belki', (x, 25.4, zj - 0.6 + (9.0 - zj) * (x + 57.0) / 12.5), (x, 25.4, zj + (9.0 - zj) * (x + 57.0) / 12.5 + 2.6), 0.28)
        rope((-56.0, 25.4, zj + 3.1), (-45.2, 25.4, 9.0 + 2.2), 0.1, 0.13, n=3)
        zl = 9.0
        for k in range(8):
            x = -45.0 + k * 1.13
            boxr(rr.choice(('deski', 'stare', 'stare2')), x + 0.03, x + 1.1, 14.0, 25.4, zl - 0.35, zl, nobottom=False)
        solid(-45.0, -36.0, 14.0, 25.4, zl - 0.9, zl)
        for x in (-44.5, -36.6):
            boxr('belki', x - 0.3, x + 0.3, 14.0, 25.4, zl - 1.0, zl - 0.28)
            for y in (14.4, 19.7, 25.0):
                z = sand_z(x, y) - 0.9
                cyl('belki', (x, y, z), 0.4, zl - 1.0 - z, 6)
        for y in (14.5, 19.7, 24.9):
            boxr('belki', -44.9, -36.2, y - 0.22, y + 0.22, zl - 0.75, zl - 0.3)
        beam('belki', (-36.6, 14.4, 1.0), (-36.6, 19.7, zl - 1.2), 0.3)
        beam('belki', (-36.6, 25.0, 1.0), (-36.6, 19.7, zl - 1.2), 0.3)
        rail([(-36.4, 25.2, zl), (-36.4, 21.4, zl)], 2.6)
        rail([(-36.4, 16.4, zl), (-36.4, 14.2, zl), (-38.6, 14.2, zl)], 2.6)
        solid(-36.6, -36.2, 21.4, 25.2, zl, zl + 2.6)
        solid(-36.6, -36.2, 14.2, 16.4, zl, zl + 2.6)
        crate((-43.4, 17.6, zl), 0.9, 0.2)
        barrel((-43.4, 19.8, zl), 0.95)
        sack((-37.6, 24.2, zl), 0.5, 1.0, 'herbata')
        # lanterns on the rail's own posts
        on_top((-36.4, 21.4, zl + 2.7), 0.9, 240, 22)
        on_top((-36.4, 14.2, zl + 2.7), 0.8, 200, 18)
        stairs((-40.5, 14.2, zl), (-40.5, 1.0, sand_z(-40.5, 1.0) + 0.1), 2.8, 15)
        FLIGHTS.append(((-40.5, 14.2, zl), (-40.5, 1.0, round(sand_z(-40.5, 1.0), 2)), 2.6))
        for y in (13.0, 7.5, 2.2):
            zz = zl - (14.2 - y) / 13.2 * (zl - sand_z(-40.5, 1.0))
            beam('belki', (-38.8, y, zz - 0.8), (-38.8, y, zz + 2.6), 0.28)
        rope((-38.8, 13.0, zl + 1.8), (-38.8, 2.2, sand_z(-38.8, 2.2) + 3.2), 0.1, 0.13, n=3)
        # the rope bridge to the stern's poop deck
        a = Vector((-36.2, 19.0, zl))
        b_ = world(MS, (0.4, 0.0, ZP))
        d = b_ - a
        hd = Vector((d.x, d.y, 0)).normalized()
        side = Vector((-hd.y, hd.x, 0))
        n = int(d.length / 0.95)
        sag = 0.9

        def at(t):
            return a.lerp(b_, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        for k in range(n):
            p = at((k + 0.5) / n)
            beam(rr.choice(('stare', 'deski', 'stare2')), p - side * 1.25, p + side * 1.25, 0.16, 0.7)
        for s in (-1, 1):
            for h in (0.05, 2.4):
                pts = [at(k / 6) + side * s * 1.3 + Vector((0, 0, h)) for k in range(7)]
                for p, q in zip(pts, pts[1:]):
                    beam('lina', p, q, 0.13)
            for k in range(1, 6):
                p = at(k / 6) + side * s * 1.3
                beam('lina', p, p + Vector((0, 0, 2.4)), 0.08)
            beam('belki', a + side * s * 1.4 + Vector((0, 0, -0.3)), a + side * s * 1.4 + Vector((0, 0, 3.0)), 0.35)
        FLIGHTS.append((tuple(a), tuple(at(0.5)), 2.5))
        FLIGHTS.append((tuple(at(0.5)), tuple(b_), 2.5))
        with local((-50.0, 35.9, 0.0), 0.04):
            rowboat(9.0, 3.2, 'pas')
            hull('plachta', [(x, y, z) for x in (-2.5, 2.0) for y in (-1.0, 1.0) for z in (0.5, 1.3)] + [(-0.3, 0, 2.2), (1.0, 0.2, 2.0)])
            rope((3.8, 0, 1.0), (5.0, -3.3, zj + 1.0), 0.2, 0.1)
        # the hoard on the jetty
        crate((-59.6, 31.6, zj), 1.0, 0.1)
        crate((-59.6, 31.4, zj + 2.0), 0.9, -0.2)
        crate((-57.2, 31.8, zj), 0.95, 0.1)
        barrel((-53.5, 32.0, zj), 0.95)
        sack((-49.8, 32.0, zj), 0.1, 0.9, 'przyprawa')
        silk_bolt((-47.5, 32.3, zj - 0.06), 0.0, 'jedwab2')
        chest((-60.0, 26.0, zj), -math.pi / 2 + math.pi, open_=True)
        for x, y in ((-61.0, 33.0), (-46.6, 33.0), (-61.0, 22.6)):
            cyl('belki', (x, y, zj - 2.0), 0.3, 6.6, 6, 0.24)
            on_top((x, y, zj + 4.55), 0.95, 300, 26)
        on_top((-57.2, 31.8, zj + 1.85), 0.8, 260, 22)
        cyl('belki', (-57.6, 25.6, zj - 0.1), 0.3, 4.7, 6, 0.24)
        on_top((-57.6, 25.6, zj + 4.55), 0.9, 260, 24)


def rowboat(L, B, stripe):
    """A clinker boat, hollow: her bottom, sides, thwarts, a stem post."""
    T = [0.0, 0.15, 0.5, 0.85, 1.0]
    F = [0.55, 0.85, 1.0, 0.75, 0.08]
    ZT = [1.35, 1.15, 1.05, 1.25, 1.8]
    out_, in_ = [], []
    for t, f, zt in zip(T, F, ZT):
        x = -L / 2 + t * L
        w = B / 2 * f
        kz = -0.55 if 0 < t < 1 else -0.1
        out_.append([(x, -w, zt), (x, -w * 0.95, 0.7), (x, -w * 0.7, 0.05), (x, 0, kz), (x, w * 0.7, 0.05), (x, w * 0.95, 0.7), (x, w, zt),
                     (x, w * 0.86, zt), (x, w * 0.6, 0.3), (x, -w * 0.6, 0.3), (x, -w * 0.86, zt)])
    loft([stripe, 'kadlub', 'kadlub2', 'kadlub2', 'kadlub', stripe, 'belki', 'stare2', 'stare', 'stare2', 'belki'], out_, caps=('kadlub', 'kadlub'))
    for x, f in ((-L * 0.22, 0.9), (L * 0.1, 0.95)):
        boxr('deski', x - 0.4, x + 0.4, -B / 2 * f, B / 2 * f, 0.72, 0.88)
    boxr('belki', L / 2 - 0.2, L / 2 + 0.15, -0.14, 0.14, -0.2, 2.3)


def lookout():
    """Smugglers' lookout on top of the cliff: a roofed watch on four legs, the great signal lantern on its own post."""
    rr = random.Random(61)
    with group('czatownia'):
        cx, cy, z0, zp = -55.0, 6.0, 23.0, 30.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                log('belki', (cx + sx * 2.6, cy + sy * 2.6, z0), (cx + sx * 2.1, cy + sy * 2.1, zp + 3.8), 0.35, 6, 0.3)
        for (a, b_) in (((1, -1), (1, 1)), ((-1, 1), (-1, -1)), ((-1, 1), (1, 1)), ((1, -1), (-1, -1))):
            beam('belki', (cx + a[0] * 2.45, cy + a[1] * 2.45, z0 + 3.4), (cx + b_[0] * 2.25, cy + b_[1] * 2.25, zp - 0.6), 0.25)
        for k in range(5):
            x = cx - 3.0 + k * 1.2
            boxr(rr.choice(('deski', 'stare')), x + 0.03, x + 1.17, cy - 3.0, cy + 3.0, zp - 0.3, zp)
        for (a, b_) in (((-3, -3), (3, -3)), ((3, -3), (3, 3)), ((3, 3), (-3, 3)), ((-3, 3), (-3, -1))):
            beam('belki', (cx + a[0], cy + a[1], zp + 1.4), (cx + b_[0], cy + b_[1], zp + 1.4), 0.25)
            hull('stare', [(cx + p[0] * f, cy + p[1] * f, z) for p in (a, b_) for f, z in ((1, zp - 0.1), (0.95, zp - 0.1), (0.97, zp + 1.35), (0.92, zp + 1.35))])
        # the roof of split boards, one slope torn
        for s in (-1, 1):
            for k in range(6):
                if (s, k) == (1, 4):
                    continue
                x = cx - 3.4 + k * 1.15
                e = rr.uniform(-0.25, 0.25)
                hull(rr.choice(('stare2', 'kadlub', 'stare')), [(x + dx, cy + s * y, z + dz) for dx in (0, 1.08) for y, z in ((-0.1, zp + 5.38), (3.6 + e, zp + 3.25)) for dz in (0, 0.2)])
        beam('belki', (cx - 3.3, cy, zp + 5.42), (cx + 3.4, cy, zp + 5.42), 0.24)
        for s in (-1, 1):
            beam('belki', (cx + s * 2.15, cy - 2.4, zp + 3.7), (cx + s * 2.15, cy + 2.4, zp + 3.7), 0.3)
            hull('belki', [(cx + s * 2.15 + dx, cy + y, z) for dx in (-0.12, 0.12) for y, z in ((-2.6, zp + 3.8), (2.6, zp + 3.8), (0, zp + 5.6))])
        # the signal: a great lantern on a braced post at the seaward corner
        log('belki', (cx + 4.4, cy + 4.6, 22.8), (cx + 4.4, cy + 4.6, zp + 1.6), 0.42, 7, 0.34)
        beam('belki', (cx + 4.4, cy + 4.6, zp - 0.6), (cx + 2.4, cy + 2.4, zp - 2.4), 0.26)
        on_top((cx + 4.4, cy + 4.6, zp + 1.5), 1.9, 420, 60)
        log('zloto', (cx + 2.7, cy - 1.0, zp + 1.6), (cx + 3.8, cy - 1.6, zp + 1.9), 0.14, 6, 0.1)
        barrel((cx - 1.8, cy + 1.6, zp), 0.8)
        coil((cx + 1.6, cy - 1.8, zp), 0.7)
        # the ladder down the cliff to the landing
        a, b_ = Vector((-46.6, 14.9, cliff_top(14) + 1.4)), Vector((-43.3, 15.0, 9.0))
        side = Vector((0, 1, 0))
        for s in (-1, 1):
            beam('belki', a + side * s * 0.75, b_ + side * s * 0.75, 0.24)
        for k in range(1, 16):
            p = a.lerp(b_, k / 16)
            beam('stare', p - side * 0.75, p + side * 0.75, 0.16)
        # the watch's ladder at the west side
        for s in (-1, 1):
            beam('belki', (cx - 3.3, 4.0 + s * 0.7, 23.6), (cx - 3.15, 4.0 + s * 0.7, zp + 0.6), 0.2)
        for k in range(6):
            beam('stare', (cx - 3.28, 3.3, 24.4 + k * 1.05), (cx - 3.28, 4.7, 24.4 + k * 1.05), 0.16)


def tide_pools():
    """The reef under the stern, rocks and pools along the waterline (all of them standing in the game's own ground)."""
    rr = random.Random(71)
    with group('skaly'):
        for k, (lx, ly) in enumerate(((4, -6.5), (12, 6.5), (20, -7.5), (25, 7.0), (3, 7), (15, -8.0))):
            p = world(MS, (lx, ly, 0))
            stone('skala_m' if k % 2 else 'skala2', p.x, p.y, rr.uniform(3.2, 4.6), rr.uniform(2.6, 3.8), rr.uniform(1.2, 2.1), 700 + k)
        for k, (x, y, s, h) in enumerate(((1.0, 11.5, 4.0, 2.4), (-6.0, 17.0, 4.2, 3.0), (-15.0, 25.0, 5.0, 3.6), (34.0, 8.0, 4.6, 2.4),
                                          (58.0, 8.0, 5.0, 3.0), (-29.0, 1.5, 3.4, 2.8), (-20.0, 34.0, 4.0, 2.6), (22.0, 15.0, 4.4, 2.2),
                                          (66.0, 5.0, 3.4, 2.4))):
            stone('skala' if k % 3 else 'skala2', x, y, s, s * rr.uniform(0.7, 1.0), h, 720 + k)

        def pool(cx, cy, r, seed, stars=1):
            p = random.Random(seed)
            z = sand_z(cx, cy) + 0.3
            hull('skala2', [(cx + (r + 0.9) * math.cos(a), cy + (r + 0.8) * math.sin(a), zz) for a in
                            [i * math.tau / 9 for i in range(9)] for zz in (z - 1.8, z - 0.12)])
            cyl('kaluza', (cx, cy, z - 0.3), r, 0.3, 9)
            for k in range(9):
                a = k * math.tau / 9 + p.uniform(-0.2, 0.2)
                x, y = cx + (r + 0.55) * math.cos(a), cy + (r + 0.55) * math.sin(a)
                rock('skala' if k % 2 else 'skala_m', (x, y, z - 0.35), (p.uniform(1.0, 1.6), p.uniform(0.9, 1.3), p.uniform(0.7, 1.15)), seed * 10 + k, 8, flat=0.9)
            for k in range(stars):
                a = p.uniform(0, 6.28)
                starfish((cx + r * 0.5 * math.cos(a), cy + r * 0.5 * math.sin(a), z - 0.02), p.uniform(0, 6), p.uniform(0.55, 0.75), 'rozgwiazda2')
            for k in range(3):
                a = p.uniform(0, 6.28)
                urchin((cx + r * 0.75 * math.cos(a), cy + r * 0.75 * math.sin(a), z + 0.05), 0.32)
            weed_mat((cx + r * 0.8, cy - r * 0.3, z - 0.1), (1.2, 0.9, 0.4), seed + 3)
        for k, (x, y, r) in enumerate(((37.0, -0.6, 2.6), (53.0, 2.4, 2.8), (62.0, -5.0 + 9.0, 2.2))):
            pool(x, y, r, 800 + k)
        for k in range(8):
            x, y = rr.uniform(38, 66), rr.uniform(-10, -4)
            (starfish if k == 3 else shell)((x, y, sand_z(x, y) - 0.02), rr.uniform(0, 6), 0.55, *(('rozgwiazda2',) if k == 3 else ()))
        for k in range(8):      # driftwood along the tide's line, bedded in the sand
            x, y = ((50 + k * 2.2, -9.5 - k % 3) if k < 5 else (rr.uniform(-30, -18), rr.uniform(-9, -3)))
            a = rr.uniform(-0.5, 0.5)
            L = rr.uniform(1.0, 2.2)
            log('stare2', on_sand(x - L * math.cos(a), y - L * math.sin(a), 0.02), on_sand(x + L * math.cos(a), y + L * math.sin(a), 0.05), 0.26, 5, 0.14)


def way_in():
    """The way from the coast road: two of the ship's great ribs set up as a gate, a board walk pressed into the sand to
    the torn side, the smugglers' boats drawn up at the plaza's edge."""
    rr = random.Random(81)
    with group('wejscie'):
        # (both tall ones on the right of the way, clear of the sight of the wreck and the Elite's place; on the left a
        # rib sawn off knee high carries the other lantern)
        for s, cx, cy, turn, tall in ((1, 47.0, -59.0, 0.0, 1.0), (1, 54.5, -55.0, 0.5, 0.74)):
            z = sand_z(cx, cy)
            with local((cx, cy, z), turn):
                pts = [(-0.6, 0, -1.0), (0.6, 0, 2.6), (1.0, 0, 6.0), (0.4, 0, 9.4), (-1.2, 0, 13.2)]
                pts = [(x, y, zz * tall if zz > 0 else zz) for x, y, zz in pts]
                for i, (p, q) in enumerate(zip(pts, pts[1:])):
                    t = 1.5 - 0.2 * i
                    beam('kadlub2', p, Vector(q) + (Vector(q) - Vector(p)).normalized() * 0.2, t, t * 0.8)
                splinters('sloj', pts[-1], (-0.4, 0, 1), 0.45, 4, 641 + int(cx), 1.5)
                for k in range(5):
                    a = k * math.tau / 5
                    rock('skala' if k % 2 else 'skala2', (1.5 * math.cos(a), 1.3 * math.sin(a), 0), (1.0, 0.85, 0.9), 661 + k + int(cx), 8, flat=0.7)
                if tall == 1.0:
                    box('metal', (0.95, -0.7, 5.5), (0.25, 0.9, 0.25))
                    lantern((0.95, -1.05, 4.75), 0.9, 260, 22)
                    torn('jedwab3', (0.95, 0.42, 7.4), (0.1, 0.42, 10.6), (-3.4, 0.9, 6.4), (-1.9, 0.9, 3.4), 3, 4, (0, 0.8, 0), 671, 0.3, depth=0.3, rope_=False)
            SOLIDS.append(('cyl', cx + 0.3, cy, 0.9, 0.9, 0.0, round(z - 1, 2), round(z + 6, 2)))
        cx, cy = 14.5, -62.5
        z = sand_z(cx, cy)
        beam('kadlub2', (cx, cy, z - 1.0), (cx - 0.25, cy, z + 2.5), 1.5, 1.2)
        for k in range(5):
            a = k * math.tau / 5
            rock('skala' if k % 2 else 'skala2', (cx + 1.5 * math.cos(a), cy + 1.3 * math.sin(a), z), (1.0, 0.85, 0.8), 655 + k, 8, flat=0.7)
        on_top((cx - 0.25, cy, z + 2.45), 0.9, 260, 22)
        SOLIDS.append(('cyl', cx, cy, 0.9, 0.9, 0.0, round(z - 1, 2), round(z + 3.6, 2)))
        # the board walk
        a, b_ = Vector((31.0, -61.0, 0)), Vector((*bow_xy(49.5, -14.0), 0))
        c1 = Vector((27.0, -40.0, 0))
        n = 24
        for k in range(n):
            t = (k + 0.5) / n
            p = a.lerp(c1, t).lerp(c1.lerp(b_, t), t)
            q = a.lerp(c1, t + 0.02).lerp(c1.lerp(b_, t + 0.02), t + 0.02)
            if rr.random() < 0.14:
                continue
            z = max(sand_z(p.x + dx, p.y) for dx in (-1.6, 0, 1.6))
            with local((p.x, p.y, z), math.atan2(q.y - p.y, q.x - p.x) + math.pi / 2 + rr.uniform(-0.12, 0.12)):
                w = rr.uniform(1.7, 2.2)
                boxr(rr.choice(('stare', 'stare2', 'deski')), -w, w, -0.5, 0.5, -0.4, rr.uniform(0.1, 0.2), nobottom=True)
        # what the tide and the smugglers left on the open sand: old planking and ribs almost drowned in it, coils, weed
        for k, (x, y, rz, L) in enumerate(((44.0, -40.0, 0.5, 3.4), (45.6, -41.4, 0.42, 2.4), (52.0, -46.0, -0.7, 2.8), (39.0, -50.5, 0.15, 3.2),
                                           (40.4, -51.9, 0.2, 2.0), (17.0, -45.0, 1.1, 3.0), (18.4, -44.6, 1.05, 2.2), (55.0, -31.0, 0.9, 2.6))):
            with local((x, y, sand_z(x, y)), rz, rx=0.02, ry=0.03):
                boxr(('stare2', 'stare', 'kadlub2')[k % 3], -L, L, -0.55, 0.55, -0.4, 0.14, nobottom=True)
        for k, (x, y, r) in enumerate(((36.0, -33.0, 1.6), (48.0, -30.5, 1.3), (22.0, -52.5, 1.5), (56.0, -52.0, 1.8), (12.0, -38.0, 1.3), (47.0, -53.0, 1.2))):
            weed_mat((x, y, sand_z(x, y) - 0.05), (r, r * 0.6, 0.3), 860 + k)
        for x, y in ((41.8, -37.6), (24.0, -53.8)):
            coil(on_sand(x, y, -0.15), 0.9)
        # the boats, one with her cargo half unloaded
        for (x, y, rz, tilt, cargo) in ((66.6, -27.0, 1.9, 0.2, True), (67.2, -39.6, 1.3, -0.24, False)):
            with local(on_sand(x, y, 0.55), rz, 1.05, rx=tilt):
                rowboat(9.5, 3.7, 'pas' if cargo else 'kadlub')
                if cargo:
                    crate((-1.0, 0, 0.3), 0.7, 0.1)
                    sack((1.9, 0.1, 0.3), 0.4, 0.9)
                for s in (-1, 1):
                    beam('stare', (-3.4, s * 0.7, 0.9), (3.0, s * 0.85, 0.9), 0.18)
                solid(-4.4, 4.4, -1.6, 1.6, -0.5, 1.4)
        crate(on_sand(63.0, -23.4, -0.1), 1.0, 0.3)
        crate(on_sand(63.2, -20.8, -0.1), 0.95, -0.2, open_=True, fill='przyprawa')
        barrel(on_sand(65.8, -20.0, -0.1), 1.0)
        on_top(on_sand(63.0, -23.4, 1.9), 0.85, 260, 20)


def hull_solids():
    for s in (-1, 1):
        side_walls(MS, 0.2, CASTLE, s, 1.0 + RAISE / 10)
        side_walls(MS, CASTLE, 28.0, s, 1.0)
        side_walls(MB, 39.0, SL - 0.6, s, 1.0, skip=BREACH if s < 0 else None)
    with frame(MS):
        solid(-0.3, 0.5, -5.8, 5.8, 1.0, ZP)


def build_all():
    stern_half()
    bow_half()
    gap_and_beach()
    burst_hold()
    cliff_and_cave()
    cave_dock()
    lookout()
    tide_pools()
    way_in()
    hull_solids()
    from zbedne import cull
    print('CULLED', cull(BM.values(), sand_z), 'triangles nobody sees')


# ---------------------------------------------------------------- materials, objects, export
def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name in ('metal', 'zloto'):
        p.inputs['Metallic'].default_value = 0.7
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(prefix, pal, coll):
    groups = {}
    for key, b in BM.items():
        g, m = key.split(':', 1)
        part = g + ('_swiatlo' if m in EMISSIVE else '')
        groups.setdefault(part, []).append((m, b))
    objs = []
    for part, items in sorted(groups.items()):
        out = bmesh.new()
        mats = []
        for m, b in sorted(items):
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
            idx = len(mats)
            mats.append(m)
            mp = {v: out.verts.new(v.co) for v in b.verts}
            for f in b.faces:
                try:
                    nf = out.faces.new([mp[v] for v in f.verts])
                    nf.material_index = idx
                except ValueError:
                    pass
            b.free()
        me = bpy.data.meshes.new(prefix + part)
        out.to_mesh(me)
        out.free()
        for m in mats:
            me.materials.append(material(m, pal[m.split('.')[0]]))
        ob = bpy.data.objects.new(prefix + part, me)
        coll.objects.link(ob)
        objs.append(ob)
    BM.clear()
    return objs


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


MARK = (24.0, -40.0, sand_z(24, -40) + 0.5)


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = MARK      # on the beach in front of the break
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- render-only scene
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
    stops = [(0.0, '#D8C3A8'), (0.04, '#B9C2CE'), (0.12, '#8FA6C2'), (0.36, '#5C7BA8'), (1.0, '#3F5F92')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def water_material():
    m = bpy.data.materials.new('c_water')
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*lin('#1D4650'), 1)
    p.inputs['Roughness'].default_value = 0.06
    return m


def mist_material():
    m = bpy.data.materials.new('c_mist')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin('#8F9BB8'), 1)
    em.inputs['Strength'].default_value = 0.55
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = 0.28
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs['Surface'])
    return m


FIGS = [(17.0, -18.0, 0.6), (45.6, -3.5, 2.6, 'hold'), (-40.0, 20.0, 1.2, 'landing')]


def figure(fx, fy, fz, rz=0.0):
    M = mtx((fx, fy, fz), (0, 0, rz))
    for (x0, x1, y0, y1, z0, z1) in ((-0.55, -0.05, -0.3, 0.3, 0, 2.2), (0.05, 0.55, -0.3, 0.3, 0, 2.2),
                                     (-0.65, 0.65, -0.38, 0.38, 2.2, 4.0), (-1.0, -0.68, -0.3, 0.3, 2.0, 3.9),
                                     (0.68, 1.0, -0.3, 0.3, 2.0, 3.9), (-0.4, 0.4, -0.4, 0.4, 4.0, 5.0)):
        hull('c_man', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], M)


def context_scene(coll):
    global G
    G = 'ctx'
    rr = random.Random(7)
    # sea
    b = bmesh.new()
    N, S = 60, 7.0
    grid = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x = -N * S / 2 + i * S
            y = -20 + j * S
            grid[i, j] = b.verts.new((x + rr.uniform(-1.2, 1.2) * (0 < i < N), y + rr.uniform(-1.2, 1.2) * (0 < j < N), 0.0))
    for i in range(N):
        for j in range(N):
            b.faces.new([grid[i, j], grid[i + 1, j], grid[i + 1, j + 1]])
            b.faces.new([grid[i, j], grid[i + 1, j + 1], grid[i, j + 1]])
    for (x0, x1, y0, y1) in ((-4000, 4000, -20 + N * S, 6000), (-4000, -N * S / 2, -20, -20 + N * S),
                             (N * S / 2, 4000, -20, -20 + N * S)):
        vs = [b.verts.new((x0, y0, 0)), b.verts.new((x1, y0, 0)), b.verts.new((x1, y1, 0)), b.verts.new((x0, y1, 0))]
        b.faces.new(vs)
    me = bpy.data.meshes.new('c_water')
    b.to_mesh(me)
    b.free()
    me.materials.append(water_material())
    ob = bpy.data.objects.new('c_water', me)
    coll.objects.link(ob)
    # the game's own ground (teren.json)
    b, bw = bm('c_sand'), bm('c_wet')
    st = 2.0
    xs = [TEREN['x'] + i * st for i in range(len(TEREN['rows'][0]))]
    ys = [TEREN['y'] + j * st for j in range(len(TEREN['rows']))]
    xs, ys = [-300, -150] + xs + [150, 300], [-260, -130] + ys
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            q = [(x, y, sand_z(x, y)) for x, y in ((xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]))]
            tgt = bw if sum(p[2] for p in q) / 4 < 0.9 else b
            tgt.faces.new([tgt.verts.new(p) for p in q[:3]])
            tgt.faces.new([tgt.verts.new(p) for p in (q[0], q[2], q[3])])
    # grassy dunes and hills inland, pines, far headland behind the cliff
    for k in range(18):
        x = rr.uniform(-160, 170)
        y = rr.uniform(-210, -135)
        rock('c_grass2' if k % 3 else 'c_grass', (x, y, 2), (rr.uniform(25, 45), rr.uniform(18, 32), rr.uniform(8, 26)), 300 + k, 12, flat=0.2)
    for k in range(70):
        x = rr.uniform(-170, 170)
        y = rr.uniform(-170, -62)
        if y > -88:
            continue
        sc_ = rr.uniform(1.1, 2.0)
        z = 3.0
        cyl('c_trunk', (x, y, z), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl(('c_pine', 'c_pine2')[k % 2], (x, y, z + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    for k in range(6):
        rock('c_rock' if k % 2 else 'c_rock2', (-120 - k * 34, -30 + k * 34, 0), (34, 40, 14 + k * 3), 900 + k, 12, flat=0.3)
    for k in range(10):
        x = -900 + k * 200 + rr.uniform(-30, 30)
        y = -900 + rr.uniform(-80, 60)
        h = rr.uniform(150, 240)
        r = rr.uniform(110, 160)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
    for k, (x, y, s) in enumerate(((-420, 700, 1.0), (-60, 1100, 0.7), (300, 850, 0.9), (700, 1300, 1.3))):
        rock('c_isle', (x, y, 0), (160 * s, 70 * s, 26 * s), 950 + k, 12, flat=0.05, rz=0.0)
    mm = mist_material()
    for k, (y, h, x0, x1) in enumerate(((260, 30, -2400, 2400), (600, 60, -3000, 3000))):
        me = bpy.data.meshes.new('c_mist%d' % k)
        bb = bmesh.new()
        vs = [bb.verts.new((x0, y, -1)), bb.verts.new((x1, y, -1)), bb.verts.new((x1, y, h)), bb.verts.new((x0, y, h))]
        bb.faces.new(vs)
        bb.to_mesh(me)
        bb.free()
        me.materials.append(mm)
        o = bpy.data.objects.new('c_mist%d' % k, me)
        coll.objects.link(o)
    # figures for scale
    figure(*on_sand(29.0, -47.0), math.radians(150))
    p = world(MB, (52.0, 0.4, ZF))
    figure(p.x, p.y, p.z, math.radians(110))
    figure(*on_sand(-9.0, -31.0), math.radians(-60))
    p = world(MS, (12.0, 1.0, ZG(12) - 1.4))
    figure(p.x, p.y, p.z, math.radians(80))
    figure(-53.0, 30.6, 1.8, math.radians(-100))


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.3'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.4
    sun.data.color = (1.0, 0.84, 0.64)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(52), 0, math.radians(-35)), 'XYZ')
    sc.collection.objects.link(sun)
    sun.visible_glossy = False
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(30)), 'XYZ')
    sc.collection.objects.link(fill)
    fill.visible_glossy = False
    for i, (p, wgt, rad, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt * 3.2
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    hold_eye, hold_tgt = world(MB, (43.0, -0.6, ZF + 5.4)), world(MB, (63.0, 0.6, ZF + 2.6))
    cabin_eye, cabin_tgt = world(MS, (15.5, 1.2, ZG(12) + 4.0)), world(MS, (2.0, -0.4, ZG(4) + 0.6))
    shots = [
        ((33.0, -78.0, 13.0), (4.0, -8.0, 6.0), 21),             # (1) the way in from the coast road
        ((34.0, -66.0, 52.0), (-8.0, -4.0, 2.0), 22),            # (2) 3/4 game camera from the land
        (tuple(hold_eye), tuple(hold_tgt), 17),                  # (3) the camp in the bow's hold
        ((4.0, -35.5, 11.0), (-34.0, -20.0, 5.5), 20),           # (4) the Elite's place
        ((-4.0, -4.0, 330.0), (-4.0, -4.0, 0.0), 30),            # (5) from above, orthographic
        ((-24.0, 30.5, 7.0), (-62.0, 29.0, 5.0), 20),            # (6) the hidden dock
        (tuple(cabin_eye), tuple(cabin_tgt), 17),                # (7) the captain's cabin
        ((61.0, -34.0, 9.0), (33.0, -14.0, 9.0), 24),            # (8) the figurehead, the mast on the rail
        (tuple(world(MB, (55.4, -2.6, ZF + 5.2))), tuple(world(MB, (64.0, 0.2, ZF + 2.4))), 15),      # (9) the hammocks and the chart table
    ]
    only = [int(c) for c in arg('--shots', '12345678')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.type = 'ORTHO' if i == 5 else 'PERSP'
        cam.data.ortho_scale = 170.0
        cam.data.clip_end = 6000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wrak_przemytnikow')
    sc.collection.children.link(model)
    objs = build_objects('wrak_', PAL, model)
    mk = marker(model)
    bpy.context.view_layer.update()
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)], 'LIGHTS', len(LIGHTS))
    for o in objs:
        print('   %-28s %6d  mats %d' % (o.name, tris([o]), len(o.data.materials)))
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs + [mk]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mk
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    for p, w, r, col in LIGHTS:
        print('LIGHT (%.1f, %.1f, %.1f) %d %d' % (p[0], p[1], p[2], w, r))
    for name, M, pts in (('stern', MS, [(30, 0, ZF), (14.2, 0, ZG(14) - 1.4), (24, 0, ZG(24) - 1.4), (0.3, 0, ZP), (4, 0, ZP)]),
                         ('bow', MB, [(37.5, 0, ZF), (50, 0, ZF), (62, 0, ZF), (57.4, 3.2, ZG(58) - 1.4), (64, 0, ZG(64) - 1.4)])):
        print('POINTS', name, [tuple(round(c, 1) for c in world(M, p)) for p in pts])
    if RENDER:
        mk.hide_render = True
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        context_scene(ctxc)
        build_objects('ctx_', {**CTX, **PAL}, ctxc)
        render_all()


main()
