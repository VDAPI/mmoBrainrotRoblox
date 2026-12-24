"""Chata Wiedźmy (swiat.chata-wiedzmy) v02: the seat of the marsh's witches, Wiedźmie Moczary, Mroczny Bór.

The crooked hut on its stilts with a round turret under a crumpled witch's hat, a bottle tree behind it, the cauldron on its
islet and the man with a rabbit's head at his tea; west of it the witches' plaza (a gate of grown-together roots, the great
shelf of glowing vials, the work bench, strange plants and the failed experiments round its rim: a snail in a teapot, a toad
with a moth's wings, an antlered axolotl in a flask, a pumpkin out for a walk); east of it the ring of leaning stones with the
witches' own made-up signs round the Elite's place; north the boardwalk to the shore. (v01 of this file: git, 2026-12-17.)

Units: 1 Blender unit = 1 stud of the art (the game stands it at 1.4). Origin = the water's level under the hut's middle, as in
v01. Z up here, the GLB is Y up; the porch, steps, islet and boardwalk face Blender -Y. PLAZA and ELITE are the game's free
circles (Data/WorldModels witch_hut): nothing solid stands in them. One mesh per material, chata_<material>.

    /tmp/bpyenv/bin/python build.py [--ver v02] [--no-render] [--samples 24] [--shots 1234] [--res 100] [--out DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # weathered bog timber (warm enough to read at dusk), plank tones, dark beams
    'deski': '#7A5C40', 'deski2': '#6A4E36', 'deski3': '#8C6E4E', 'belki': '#4A3424', 'pal': '#5A4433',
    'kladka': '#8A7050', 'kladka2': '#76603F',
    # roof: mossy shingle, darker courses, bright moss clumps, hanging lichen
    'dach': '#5C6E3A', 'podbitka': '#4A3828', 'listwy': '#43532C', 'mech': '#7C9A48', 'porost': '#8FA36A',
    'kamien': '#8A847A', 'kamien2': '#4E4B47', 'kamien3': '#9C9486', 'bloto': '#5A4A38', 'bloto2': '#4A3D2F', 'trawa': '#5E7A3E',
    'metal': '#2C2C30', 'rdza': '#6E4630', 'sznur': '#B09A70', 'kosc': '#E4DAC0', 'drzwi': '#5A3A26',
    'ziola': '#7E9A4A', 'ziola2': '#A8A054', 'lawenda': '#8A6AA8',
    'sowa': '#7A5A3A', 'sowa2': '#C8B088', 'sowa3': '#4E3826',
    'krolik': '#B8A894', 'pysk': '#ECE4D4', 'nos': '#D88E8E', 'ucho_in': '#E0A8A0', 'oko_k': '#151214',
    'koszula': '#B8A27A', 'spodnie': '#4E5466', 'latka': '#7A4A3A',
    'grzyb': '#A8463A', 'grzyb2': '#D8CCB0', 'trzcina': '#7A8A4A', 'palka': '#5A3A24',
    'kociol': '#26262A',
    # emissive (separate meshes)
    'okno': '#FFB35C', 'wnetrze': '#E8853A', 'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'wywar': '#7CFF5A',
    'eliksir_z': '#6CFF7A', 'eliksir_f': '#C47CFF', 'eliksir_n': '#5CE8FF', 'eliksir_b': '#FFB04A',
    'hat': '#4E4066', 'hat2': '#433657', 'hat3': '#5C4C74', 'wstega': '#2E2838', 'wstega2': '#7E3A52', 'mosiadz': '#C09A4C',
    'miedz': '#B0693E', 'kora': '#4E4238', 'kamien4': '#77766F', 'wosk': '#E6D8B4', 'drewno_ciete': '#B08A5C',
    'paproc': '#4F8A52', 'dzbanek': '#7E9A48', 'dzbanek2': '#8E5A78', 'grzyb_f': '#7A5AA0', 'kamizelka': '#6A3F63', 'obrus': '#CFC4AC',
    'porcelana': '#DAD6CC', 'slimak': '#A08A66', 'ropucha': '#6E8A4A', 'ropucha2': '#8A6A48', 'pysk_r': '#C8C08A', 'skrzydlo': '#C8A468',
    'skrzydlo2': '#7A5A48', 'szklo': '#BFE8E4', 'plyn': '#4CC8B8', 'aksolotl': '#EBC4C0', 'dynia': '#D88434', 'dynia2': '#C26E28',
    'papier': '#E8DCC0', 'atrament': '#4A3A5A', 'runa': '#B88CFF', 'plomyk': '#FFC46A', 'ciemno': '#241A16',
    'eliksir_r': '#FF78B8', 'grzyb_sw': '#6CF0D8', 'oczy': '#FFC040', 'dym': '#A8C4A0',
}
EMIT = {'okno': 1.5, 'wnetrze': 0.8, 'ogien': 1.8, 'plomien': 1.2, 'wywar': 1.6, 'eliksir_z': 1.2, 'eliksir_f': 1.3,
        'eliksir_n': 1.2, 'eliksir_b': 1.1, 'eliksir_r': 1.2, 'grzyb_sw': 1.6, 'oczy': 1.5, 'runa': 1.7, 'plomyk': 4.0, 'dym': 0.25}
ROUGH = {'szklo': 0.1, 'plyn': 0.2, 'mosiadz': 0.4, 'miedz': 0.4, 'porcelana': 0.5, 'metal': 0.5, 'kociol': 0.45, 'oko_k': 0.2, 'rdza': 0.7}
CTX = {'c_water': '#24585E', 'c_shore': '#4E5A36', 'c_mud': '#4A3E30', 'c_pine': '#24442F', 'c_pine2': '#2B4C35',
       'c_trunk': '#3A2D22', 'c_dead': '#4A4038', 'c_lily': '#4E7A3A', 'c_reed': '#6E7E44', 'c_far': '#3A4660',
       'c_far2': '#465373', 'c_smoke': '#B4CCA8', 'c_snow': '#DCE5F0', 'c_man': '#C22A22', 'c_hill': '#34503A', 'c_mist': '#9AA8C0'}

R = random.Random(20261217)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
WARP = None   # optional vertex warp (crooked hut)


def W(p):
    p = Vector(p)
    return WARP(p) if WARP else p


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


def merge_split(src, up, down, nz=0.25):
    """Like merge, but faces pointing up go to `up`, the rest (soffit, rims) to `down`."""
    for m, keep in ((up, lambda f: f.normal.z > nz), (down, lambda f: f.normal.z <= nz)):
        b = bm(m)
        mp = {}
        for f in src.faces:
            if not keep(f):
                continue
            vs = []
            for v in f.verts:
                if v not in mp:
                    mp[v] = b.verts.new(v.co)
                vs.append(mp[v])
            try:
                b.faces.new(vs)
            except ValueError:
                pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(W(M @ Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(W(Vector(p) if M is None else M @ Vector(p))) for p in pts]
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
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def pole(m, a, b_, r, n=6, r2=None):
    """Round log from a to b."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    r2 = r if r2 is None else r2
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
        pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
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


def blob(m, c, s, seed, n=12, flat=0.0, rot=None):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.75, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, rot if rot is not None else (0, 0, rr.uniform(0, 6.28))))


def ellipsoid(m, c, s, rot=(0, 0, 0), nu=8, nv=5):
    pts = []
    for j in range(1, nv):
        th = math.pi * j / nv
        for i in range(nu):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nu
            pts.append((math.sin(th) * math.cos(ph) * s[0], math.sin(th) * math.sin(ph) * s[1], math.cos(th) * s[2]))
    pts += [(0, 0, s[2]), (0, 0, -s[2])]
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M):
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    for v in b.verts:
        v.co = W(v.co)
    merge(b, m)


LIGHTS = []   # (pos, watts, colour, radius-in-game)


def light(p, w, col=(1.0, 0.66, 0.34), rng=16):
    LIGHTS.append((tuple(W(p)), w, col, rng))


def lantern(c, size=1.0, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.8 * s), (x, y, z + 0.8 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.55 * s), 0.6 * s, 0.45 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    light((x, y, z), 240 * s * s, (1.0, 0.64, 0.32), 18)


# ---------------------------------------------------------------- layout
DECK = 6.0                      # top of the hut platform
HX0, HX1, HY0, HY1 = -6.0, 6.0, -1.0, 9.0      # hut walls
WALL_TOP = 15.0
RIDGE = 23.6
PY0 = -6.6                      # porch front edge
ISLE = 1.1                      # islet top
DOOR = (-1.5, 1.5, 12.6)


def hut_warp(p):
    """Crooked hut: leans to +x with height and twists a little; back wall settles."""
    h = max(0.0, p.z - DECK)
    q = Vector(p)
    q.x += 0.045 * h + 0.0009 * h * h * (1 if p.y > 4 else 0.6)
    q.y += -0.012 * h * (p.x / 6.0)
    q.z += -0.04 * max(0.0, p.y - 4) * (1 if p.x > 0 else 0.4)
    return q


def stilts():
    rr = random.Random(11)
    xs = (-7.4, -2.5, 2.5, 7.4)
    ys = (-6.0, -0.6, 4.6, 9.8)
    tops = []
    for x in xs:
        for y in ys:
            tx, ty = x + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3)
            bx, by = tx + rr.uniform(-0.8, 0.8), ty + rr.uniform(-0.8, 0.8)
            pole('pal', (bx, by, -3.0), (tx, ty, DECK - 0.4), 0.55 + rr.uniform(0, 0.12), 6, 0.48)
            tops.append((tx, ty, bx, by))
            # moss/slime ring at the waterline
            cyl('porost', (bx + (tx - bx) * 0.3, by + (ty - by) * 0.3, -0.2), 0.68, 0.9, 6, 0.6)
    # cross braces (X between outer posts)
    for (x0, x1) in ((-7.4, -2.5), (2.5, 7.4)):
        for y in (-6.0, 9.8):
            beam('belki', (x0, y, 0.6), (x1, y, 4.8), 0.32)
    for x in (-7.4, 7.4):
        beam('belki', (x, -6.0, 0.8), (x, -0.6, 4.6), 0.32)
        beam('belki', (x, 4.6, 4.6), (x, 9.8, 0.9), 0.32)
    # joists
    for y in (-6.0, -0.6, 4.6, 9.8):
        beam('belki', (-8.2, y, DECK - 0.75), (8.2, y + 0.1, DECK - 0.75), 0.5, 0.6)
    # deck planks
    k = 0
    x = -8.4
    while x < 8.4:
        w = rr.uniform(0.85, 1.15)
        y0 = PY0 - rr.uniform(0, 0.35)
        y1 = 10.4 + rr.uniform(-0.3, 0.3)
        boxr(('deski', 'deski2', 'deski3')[k % 3], x, x + w - 0.08, y0, y1, DECK - 0.45, DECK, (0, rr.uniform(-0.02, 0.02), 0))
        x += w
        k += 1
    # shelf fungi on two stilts
    for (x, y, z) in ((-7.2, -5.6, 1.6), (-7.0, -6.4, 2.4), (7.6, -0.2, 1.4), (7.8, -1.0, 2.2), (2.7, -6.3, 1.0)):
        blob('grzyb2', (x, y, z), (0.7, 0.55, 0.18), int(x * 10 + y), 8, 0.0, (0, 0, 0))


def plank_wall(axis, fixed, a0, a1, z0, ztop, out, seed, skip=()):
    """Vertical planks; ztop(a) gives the top height. axis 'x': wall runs along x at y=fixed."""
    rr = random.Random(seed)
    a = a0
    k = 0
    while a < a1 - 0.05:
        w = min(rr.uniform(0.9, 1.25), a1 - a)
        mid = a + w / 2
        if any(s0 < mid < s1 for s0, s1 in skip):
            a += w
            continue
        t0, t1 = ztop(a) + rr.uniform(-0.1, 0.25), ztop(a + w) + rr.uniform(-0.1, 0.25)
        mat = ('deski', 'deski2', 'deski3', 'deski')[(k + seed) % 4]
        d = 0.45
        off = out * rr.uniform(0, 0.08)
        zb = z0 - rr.uniform(0, 0.3)
        if axis == 'x':
            y0, y1 = fixed - d / 2 + off, fixed + d / 2 + off
            pts = [(a + 0.04, y0, zb), (a + 0.04, y1, zb), (a + w - 0.04, y0, zb), (a + w - 0.04, y1, zb),
                   (a + 0.04, y0, t0), (a + 0.04, y1, t0), (a + w - 0.04, y0, t1), (a + w - 0.04, y1, t1)]
        else:
            x0, x1 = fixed - d / 2 + off, fixed + d / 2 + off
            pts = [(x0, a + 0.04, zb), (x1, a + 0.04, zb), (x0, a + w - 0.04, zb), (x1, a + w - 0.04, zb),
                   (x0, a + 0.04, t0), (x1, a + 0.04, t0), (x0, a + w - 0.04, t1), (x1, a + w - 0.04, t1)]
        hull(mat, pts)
        a += w
        k += 1


def gable_top(x):
    return WALL_TOP + (RIDGE - 0.9 - WALL_TOP) * max(0.0, 1 - abs(x - RX) / 7.0)


RX = -0.4   # ridge x (slightly off-centre)


def gable_in(x):
    """The gable's planks end under the roof, whose slopes sag between the wall and the ridge."""
    return gable_top(x) - 0.3 - 1.35 * math.sin(math.pi * min(1.0, abs(x - RX) / 7.0))


def window_sq(c, face, w=1.8, h=2.2):
    """Small square lit window with frame, cross and shutters. face: 'x+','x-','y-','y+'."""
    x, y, z = c
    if face[0] == 'x':
        n = 1 if face[1] == '+' else -1
        box('okno', (x + n * 0.05, y, z), (0.1, w, h))
        box('belki', (x + n * 0.2, y, z + h / 2 + 0.15), (0.35, w + 0.6, 0.3))
        box('belki', (x + n * 0.2, y, z - h / 2 - 0.15), (0.4, w + 0.8, 0.3))
        for s in (-1, 1):
            box('belki', (x + n * 0.2, y + s * (w / 2 + 0.12), z), (0.3, 0.25, h + 0.3))
        for o in (-0.45, 0.35):
            beam('belki', (x + n * 0.22, y - w / 2, z + o * h * 0.6 - 0.3), (x + n * 0.22, y + w / 2, z + o * h * 0.6 + 0.6), 0.13)
        box('deski2', (x + n * 0.3, y - (w / 2 + 0.75), z), (0.2, 1.1, h + 0.2), (0.0, 0, 0.35 * n))
    else:
        n = -1 if face[1] == '-' else 1
        box('okno', (x, y + n * 0.05, z), (w, 0.1, h))
        box('belki', (x, y + n * 0.2, z + h / 2 + 0.15), (w + 0.6, 0.35, 0.3))
        box('belki', (x, y + n * 0.2, z - h / 2 - 0.15), (w + 0.8, 0.4, 0.3))
        for s in (-1, 1):
            box('belki', (x + s * (w / 2 + 0.12), y + n * 0.2, z), (0.25, 0.3, h + 0.3))
        for o in (-0.45, 0.35):
            beam('belki', (x - w / 2, y + n * 0.22, z + o * h * 0.6 - 0.3), (x + w / 2, y + n * 0.22, z + o * h * 0.6 + 0.6), 0.13)
    light((x + (n * 1.2 if face[0] == 'x' else 0), y + (n * 1.2 if face[0] == 'y' else 0), z), 40, (1.0, 0.62, 0.3), 8)


def round_window(c, r=1.5):
    x, y, z = c
    # glowing pane, thick log ring, cross mullions
    cyl('okno', (x, y - 0.25, z), r, 0.1, 12, None, (math.pi / 2, 0, 0))
    n = 12
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = (x + (r + 0.25) * math.cos(a0), y - 0.45, z + (r + 0.25) * math.sin(a0))
        p1 = (x + (r + 0.25) * math.cos(a1), y - 0.45, z + (r + 0.25) * math.sin(a1))
        beam('belki', p0, p1, 0.5, 0.45)
    for k in range(5):                                # bars like the ribs of a leaf, from the lower left
        a = math.radians(-8 + 26 * k)
        t = math.radians(225)
        p = (x + r * math.cos(t), z + r * math.sin(t))
        q = (x + r * math.cos(2 * a - t + math.pi), z + r * math.sin(2 * a - t + math.pi))
        beam('belki', (p[0], y - 0.4, p[1]), (q[0], y - 0.4, q[1]), 0.12)
    light((x, y - 1.6, z), 70, (1.0, 0.62, 0.3), 10)


def hut():
    global WARP
    WARP = hut_warp
    # sill logs
    for y in (HY0, HY1):
        pole('belki', (HX0 - 0.6, y, DECK + 0.35), (HX1 + 0.6, y, DECK + 0.35), 0.4, 6)
    for x in (HX0, HX1):
        pole('belki', (x, HY0 - 0.6, DECK + 0.8), (x, HY1 + 0.6, DECK + 0.8), 0.4, 6)
    # walls
    plank_wall('x', HY0, HX0, HX1, DECK, gable_in, -1, 1, skip=[(DOOR[0], DOOR[1])])
    plank_wall('x', HY1, HX0, HX1, DECK, gable_in, 1, 2)
    plank_wall('y', HX0, HY0, HY1, DECK, lambda a: WALL_TOP, -1, 3)
    plank_wall('y', HX1, HY0, HY1, DECK, lambda a: WALL_TOP, 1, 4)
    # door filler above the doorway
    plank_wall('x', HY0, DOOR[0], DOOR[1], DOOR[2] + 0.2, gable_top, -1, 5)
    # the dark inside, for the gaps between the planks
    xs = [HX0 + 0.55 + (HX1 - HX0 - 1.1) * k / 8 for k in range(9)]
    for xa, xb in zip(xs, xs[1:]):
        for y0, y1, up in ((HY0 + 0.62, HY1 - 0.55, False), (HY0 + 0.62, HY0 + 0.9, True), (HY1 - 0.85, HY1 - 0.55, True)):
            hull('ciemno', [(x, y, z) for x in (xa + 0.01, xb - 0.01) for y in (y0, y1)
                            for z in ((WALL_TOP - 0.68, gable_in(x) - 0.45) if up else (DECK - 0.1, WALL_TOP - 0.7))])
    # corner posts and wall plates
    for x in (HX0, HX1):
        for y in (HY0, HY1):
            box('belki', (x, y, (DECK + WALL_TOP) / 2), (0.75, 0.75, WALL_TOP - DECK + 0.4))
    for y in (HY0 - 0.15, HY1 + 0.15):
        box('belki', (0, y, WALL_TOP - 0.1), (HX1 - HX0 + 1.4, 0.6, 0.55))
    for x in (HX0 - 0.15, HX1 + 0.15):
        box('belki', (x, (HY0 + HY1) / 2, WALL_TOP - 0.1), (0.6, HY1 - HY0 + 1.4, 0.55))
    # mid rail, slightly crooked
    box('belki', (HX0 - 0.3, 4.0, 10.6), (0.35, 10.4, 0.4), (0.03, 0, 0))
    box('belki', (HX1 + 0.3, 4.0, 10.4), (0.35, 10.4, 0.4), (-0.02, 0, 0))
    # door: dark planks, iron straps, crooked frame, a little moon-cut peephole (plain round)
    d0, d1, dz = DOOR
    # door stands ajar: warm firelit room behind, the plank door swung out on its left hinge
    box('wnetrze', ((d0 + d1) / 2, HY0 + 0.5, (DECK + dz) / 2), (d1 - d0, 0.1, dz - DECK))
    for k, zz in enumerate((DECK + 2.0, DECK + 4.1)):   # shelves inside, jars on them in silhouette
        box('belki', ((d0 + d1) / 2, HY0 + 0.3, zz), (d1 - d0, 0.25, 0.2))
        for i in range(3):
            q = (0.42, 0.7, 0.5)[(i + k) % 3]
            box('drzwi', (d0 + (d1 - d0) * (0.22 + 0.29 * i), HY0 + 0.32, zz + 0.1 + q / 2), (0.36, 0.2, q))
    a = 1.15
    w = d1 - d0
    dc = (d0 + math.cos(a) * w / 2, HY0 - 0.1 - math.sin(a) * w / 2)
    for i in range(3):
        t = (i - 1) * w / 3
        box('drzwi', (dc[0] + math.cos(a) * t, dc[1] - math.sin(a) * t, (DECK + dz) / 2), (w / 3 - 0.06, 0.3, dz - DECK - 0.1), (0, 0, -a))
    for zz in (DECK + 1.4, dz - 1.4):
        box('metal', (dc[0] + 0.1, dc[1] - 0.12, zz), (w - 0.5, 0.12, 0.35), (0, 0, -a))
    light(((d0 + d1) / 2, HY0 - 1.0, DECK + 3.5), 90, (1.0, 0.6, 0.28), 12)
    for s, x in ((-1, d0 - 0.2), (1, d1 + 0.2)):
        box('belki', (x, HY0 - 0.25, (DECK + dz) / 2 + 0.2), (0.5, 0.5, dz - DECK + 0.6), (0, s * 0.03, 0))
    box('belki', ((d0 + d1) / 2, HY0 - 0.3, dz + 0.35), (d1 - d0 + 1.4, 0.55, 0.55), (0, 0.05, 0))
    # round gable window (the warm eye of the hut), side windows
    round_window((RX + 0.2, HY0 - 0.05, 18.6), 1.55)
    window_sq((HX1 + 0.22, 2.5, 11.6), 'x+')
    window_sq((HX0 - 0.22, 5.0, 11.4), 'x-', 1.5, 1.9)
    window_sq((-3.6, HY1 + 0.22, 11.8), 'y+', 1.5, 1.8)
    # chimney: leaning stack of stones on the +x side, through the roof
    rr = random.Random(5)
    cx, cy = HX1 + 0.9, 6.2
    WARP = None
    lean = Vector((0, 0, 0))
    z = DECK - 0.4
    k = 0
    while z < 26.0:
        hgt = rr.uniform(0.8, 1.1)
        wdt = 2.8 - 0.8 * max(0.0, z - DECK) / 20.0
        lean += Vector((0.05 + 0.04 * (z > 19), 0.025, 0)) * hgt
        c = hut_warp(Vector((cx, cy, DECK))) + Vector((0, 0, z - DECK)) + lean * (z - DECK) * 0.06
        # dark mortar core + two irregular stones per course, staggered
        box('kamien2', (c.x, c.y, z + hgt / 2), (wdt - 0.3, wdt - 0.3, hgt))
        for j in range(2):
            ax = (k + j) % 2
            off = (j - 0.5) * wdt * 0.5 + rr.uniform(-0.15, 0.15)
            sz = (wdt * 0.52 + rr.uniform(-0.1, 0.15), wdt + rr.uniform(-0.05, 0.2), hgt - 0.12)
            if ax:
                sz = (sz[1], sz[0], sz[2])
                ctr = (c.x + rr.uniform(-0.08, 0.08), c.y + off, z + hgt / 2)
            else:
                ctr = (c.x + off, c.y + rr.uniform(-0.08, 0.08), z + hgt / 2)
            box('kamien' if rr.random() < 0.7 else 'kamien3', ctr, sz, (rr.uniform(-0.05, 0.05), rr.uniform(-0.05, 0.05), rr.uniform(-0.1, 0.1)))
        z += hgt
        k += 1
    top = c + Vector((0, 0, hgt))
    # crooked iron hat on the chimney
    for i in range(4):
        box('metal', (top.x + (i - 1.5) * 0.65, top.y, top.z + 0.9), (0.18, 0.18, 1.8))
    cyl('rdza', (top.x + 0.2, top.y, top.z + 1.8), 1.8, 1.0, 6, 0.2, (0.15, -0.25, 0.3))
    global SMOKE_BASE
    SMOKE_BASE = top + Vector((0.2, 0, 2.6))
    return top


SMOKE_BASE = None


def roof_surface(side):
    """Grid points of one roof side: u along the ridge (y), v down the slope. Sagging, curled front tip."""
    nu, nv = 10, 6
    y0, y1 = HY0 - 3.2, HY1 + 2.6
    eave_x = 8.9
    rows = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            y = y0 + (y1 - y0) * u
            sag = 1.5 * math.sin(math.pi * u) * (1 - 0.55 * v)
            ridge = RIDGE + 0.6 * u
            eave = 12.5 if side < 0 else 13.7
            z = ridge - (ridge - eave) * (v ** 0.9) - sag
            x = RX + side * (0.15 + (eave_x - 0.15) * v) + 0.45 * math.sin(u * 4.2 + 0.6) * (1 - 0.4 * v)
            # front tip curls up and forward like a witch's hat brim
            if u < 0.25:
                t = (0.25 - u) / 0.25
                z += 3.4 * t * t * (1 - v) ** 1.5 + 0.5 * t * v
                y -= 2.6 * t * t * (1 - v) ** 1.5
            # wavy eave
            z += 0.25 * math.sin(u * 9 + side) * v
            x += 0.25 * math.sin(u * 7 + side * 2) * v
            row.append(Vector((x, y, z)))
        rows.append(row)
    return rows


def roof():
    global WARP
    WARP = hut_warp
    rr = random.Random(23)
    for side in (-1, 1):
        rows = roof_surface(side)
        nv, nu = len(rows) - 1, len(rows[0]) - 1
        b = bmesh.new()
        top = [[b.verts.new(W(p)) for p in row] for row in rows]
        bot = [[b.verts.new(W(p - Vector((0, 0, 0.7)))) for p in row] for row in rows]
        for j in range(nv):
            for i in range(nu):
                for g, flip in ((top, False), (bot, True)):
                    q = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
                    if (side < 0) != flip:
                        q = q[::-1]
                    b.faces.new(q)
        # rims
        def rim(ring_t, ring_b):
            for k in range(len(ring_t) - 1):
                try:
                    b.faces.new([ring_t[k], ring_t[k + 1], ring_b[k + 1], ring_b[k]])
                except ValueError:
                    pass
        rim([r[0] for r in top], [r[0] for r in bot])
        rim([r[-1] for r in top], [r[-1] for r in bot])
        rim(top[-1], bot[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        merge_split(b, 'dach', 'podbitka')
        # shingle courses: one lip per row segment, dark
        for j in range(1, nv + 1):
            for i in range(nu):
                a, c = rows[j][i], rows[j][i + 1]
                off = Vector((side * 0.05, 0, 0.12 + rr.uniform(-0.05, 0.08)))
                beam('listwy', a + off, c + off, 0.35, 0.75, 0.0)
        # moss clumps
        for k in range(14):
            j = rr.uniform(0.15, 0.95) * nv
            i = rr.uniform(0.05, 0.95) * nu
            j0, i0 = int(j), int(i)
            p = rows[j0][i0].lerp(rows[min(j0 + 1, nv)][i0], j - j0).lerp(rows[j0][min(i0 + 1, nu)], (i - i0) * 0.5)
            j1, i1 = min(j0, nv - 1), min(i0, nu - 1)
            q = W(rows[j1][i1])
            nn = (W(rows[j1 + 1][i1]) - q).cross(W(rows[j1][i1 + 1]) - q).normalized()
            nn = nn if nn.z > 0 else -nn                # it lies on the slope
            blob('mech', p + nn * 0.22, (rr.uniform(0.9, 1.6), rr.uniform(1.0, 1.9), rr.uniform(0.3, 0.42)),
                 400 + k + side * 50, 14, 0.0, nn.to_track_quat('Z', 'Y').to_euler())
        # hanging lichen strands along the eave
        for i in range(nu + 1):
            if rr.random() < 0.35:
                continue
            p = rows[-1][i]
            ln = rr.uniform(0.8, 2.2)
            hull('porost', [p + Vector((0.25, 0.25, -0.3)), p + Vector((-0.25, 0.25, -0.3)), p + Vector((0, -0.3, -0.3)),
                            p + Vector((side * 0.1, 0, -0.3 - ln))])
    # ridge log, crooked, with moss cap
    rL, rR = roof_surface(-1), roof_surface(1)
    pts = [rL[0][i].lerp(rR[0][i], 0.5) + Vector((0, 0, 0.25)) for i in range(len(rL[0]))]
    for i in range(len(pts) - 1):
        pole('belki', pts[i], pts[i + 1], 0.42, 6)
        pole('podbitka', pts[i] - Vector((0, 0, 0.85)), pts[i + 1] - Vector((0, 0, 0.85)), 0.42, 5)
    for i in (2, 5, 7):
        blob('mech', pts[i] + Vector((0, 0, 0.25)), (0.9, 1.5, 0.45), 600 + i, 9, 0.0, (0, 0, 0))
    # barge boards on the front gable (crooked)
    for side, rows in ((-1, rL), (1, rR)):
        col = [rows[j][0] for j in range(len(rows))]
        for j in range(len(col) - 1):
            beam('belki', col[j] + Vector((0, -0.25, -0.35)), col[j + 1] + Vector((0, -0.25, -0.35)), 0.45, 0.4)
    WARP = None


def porch():
    rr = random.Random(31)
    # posts (crooked) and lean-to roof
    posts = [(-7.6, PY0 + 0.5), (7.8, PY0 + 0.4), (-2.6, PY0 + 0.4), (3.0, PY0 + 0.5)]
    tops = []
    for k, (x, y) in enumerate(posts):
        tz = 11.6 - (0.3 if x > 0 else 0)
        tx = x + (0.3 if k % 2 else -0.25)
        pole('pal', (x, y, DECK - 0.4), (tx, y - 0.1, tz), 0.36, 6, 0.3)
        tops.append(Vector((tx, y - 0.1, tz)))
    # front beam (sagging) and the lean-to
    beam('belki', tops[0] + Vector((-0.8, 0, 0.15)), tops[2] + Vector((0, 0, -0.05)), 0.55, 0.5)
    beam('belki', tops[2] + Vector((0, 0, -0.05)), tops[3] + Vector((0, 0, -0.25)), 0.55, 0.5)
    beam('belki', tops[3] + Vector((0, 0, -0.25)), tops[1] + Vector((0.8, 0, 0.1)), 0.55, 0.5)
    # lean-to: from the wall at z 13.4 down to 11.4 over the front beam, slight sag in the middle
    nu = 8
    xa, xb = -9.0, 9.2
    yw, yf = HY0 - 0.4, PY0 - 1.4
    b = bmesh.new()
    T, B = [], []
    for i in range(nu + 1):
        u = i / nu
        x = xa + (xb - xa) * u
        sag = 0.55 * math.sin(math.pi * u)
        zw = 13.6 - sag * 0.4 + 0.35 * u
        zf = 11.1 - sag + 0.2 * math.sin(u * 11)
        pw = hut_warp(Vector((x, yw, zw)))
        T.append((Vector((pw.x, yw, zw)), Vector((x + 0.15 * u, yf - 0.2 * math.sin(u * 5), zf))))
    tv = [(b.verts.new(p), b.verts.new(q)) for p, q in T]
    bv = [(b.verts.new(p - Vector((0, 0, 0.5))), b.verts.new(q - Vector((0, 0, 0.5)))) for p, q in T]
    for i in range(nu):
        b.faces.new([tv[i][0], tv[i][1], tv[i + 1][1], tv[i + 1][0]])
        b.faces.new([bv[i][0], bv[i + 1][0], bv[i + 1][1], bv[i][1]])
        b.faces.new([tv[i][1], bv[i][1], bv[i + 1][1], tv[i + 1][1]])
    b.faces.new([tv[0][0], bv[0][0], bv[0][1], tv[0][1]])
    b.faces.new([tv[-1][0], tv[-1][1], bv[-1][1], bv[-1][0]])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge_split(b, 'dach', 'podbitka')
    for k in range(1, 4):
        t = k / 4
        for i in range(nu):
            p0 = T[i][0].lerp(T[i][1], t) + Vector((0, 0, 0.12))
            p1 = T[i + 1][0].lerp(T[i + 1][1], t) + Vector((0, 0, 0.12))
            beam('listwy', p0, p1, 0.3, 0.6)
    for i in range(nu + 1):
        if i % 2 == 0 or rr.random() < 0.3:
            continue
        p = T[i][1]
        hull('porost', [p + Vector((0.3, 0.2, -0.3)), p + Vector((-0.3, 0.2, -0.3)), p + Vector((0, -0.2, -0.3)),
                        p + Vector((0, 0, -1.2 - rr.uniform(0, 1.0)))])
    for k, (u, t) in enumerate(((0.15, 0.5), (0.6, 0.35), (0.85, 0.7))):
        i = int(u * nu)
        p = T[i][0].lerp(T[i][1], t)
        blob('mech', p + Vector((0, 0, 0.15)), (1.6, 1.0, 0.4), 700 + k, 9, 0.0, (0, 0, 0))
    # side rails with balusters (the front stays open towards the steps between posts 2 and 3)
    for x0, x1 in ((-7.6, -2.6), (3.0, 7.8)):
        beam('belki', (x0, PY0 + 0.45, DECK + 2.6), (x1, PY0 + 0.45, DECK + 2.4), 0.3, 0.35)
        n = int(abs(x1 - x0) / 1.1)
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            beam('deski2', (x, PY0 + 0.45, DECK), (x + rr.uniform(-0.15, 0.15), PY0 + 0.45, DECK + 2.5), 0.22)
    for x in (-7.6, 7.8):
        beam('belki', (x, PY0 + 0.45, DECK + 2.6), (x + 0.2, HY0 - 0.3, DECK + 2.6), 0.3, 0.35)
    # porch lantern on the corner post
    lantern((-6.7, PY0 + 0.45, DECK + 2.78 + 0.56), 0.75)
    lantern((4.4, PY0 + 0.45, DECK + 2.7 + 0.5), 0.68)
    # steps down to the islet
    zs = DECK
    ny = 6
    for i in range(ny):
        z = DECK - (i + 1) * (DECK - ISLE) / (ny + 0.4)
        y = PY0 - 0.5 - i * 1.0
        box(('deski', 'deski2', 'deski3')[i % 3], (rr.uniform(-0.2, 0.2), y, z), (3.6, 1.05, 0.3), (0, rr.uniform(-0.04, 0.04), rr.uniform(-0.05, 0.05)))
    for s in (-1, 1):
        beam('belki', (s * 1.9, PY0 + 0.2, DECK - 0.3), (s * 1.9, PY0 - ny - 0.2, ISLE - 0.1), 0.35, 0.5)
        beam('pal', (s * 2.0, PY0 - ny + 0.2, ISLE - 0.3), (s * 2.1, PY0 - ny + 0.2, ISLE + 2.6), 0.3)
        beam('sznur', (s * 2.1, PY0 - ny + 0.2, ISLE + 2.5), (s * 2.1, PY0 + 0.2, DECK + 2.6), 0.12)


def vial(c, mat, kind, rr, S=1.3):
    x, y, z = c
    _cyl, _ell = globals()['cyl'], globals()['ellipsoid']

    def cyl(m, cc, r, h, n=8, r2=None, rot=(0, 0, 0)):
        _cyl(m, (cc[0], cc[1], z + (cc[2] - z) * S), r * S, h * S, n, None if r2 is None else r2 * S, rot)

    def ellipsoid(m, cc, ss, rot=(0, 0, 0), nu=8, nv=5):
        _ell(m, (cc[0], cc[1], z + (cc[2] - z) * S), tuple(q * S for q in ss), rot, nu, nv)
    if kind == 0:     # round flask
        ellipsoid(mat, (x, y, z + 0.32), (0.32, 0.32, 0.32), (0, 0, 0), 6, 3)
        cyl(mat, (x, y, z + 0.55), 0.1, 0.35, 4)
        cyl('drzwi', (x, y, z + 0.88), 0.12, 0.14, 4)
    elif kind == 1:   # tall bottle
        hull(mat, [(x + q * S * math.cos(t), y + q * S * math.sin(t), z + h * S) for q, h in ((0.22, 0), (0.22, 0.75), (0.08, 0.97)) for t in [2 * math.pi * k / 5 for k in range(5)]])
        cyl('drzwi', (x, y, z + 0.95), 0.1, 0.15, 4)
    elif kind == 2:   # squat jar with lid
        cyl(mat, (x, y, z), 0.36, 0.6, 6)
        cyl('metal', (x, y, z + 0.6), 0.38, 0.14, 6)
    else:             # thin vial
        cyl(mat, (x, y, z), 0.12, 0.6, 5)
        cyl('drzwi', (x, y, z + 0.6), 0.09, 0.12, 5)


ELIX = ['eliksir_z', 'eliksir_f', 'eliksir_n', 'eliksir_b', 'eliksir_r']


def shelves():
    rr = random.Random(41)
    global WARP
    WARP = hut_warp
    # two shelf racks on the front wall, flanking the door
    for side, (x0, x1) in ((-1, (-5.6, -2.3)), (1, (2.3, 5.6))):
        for k, z in enumerate((7.6, 9.6, 11.6)):
            box('deski3', ((x0 + x1) / 2, HY0 - 0.75, z), (x1 - x0 + 0.4, 1.05, 0.2), (0, rr.uniform(-0.03, 0.03), 0))
            for x in (x0 + 0.1, x1 - 0.1):
                box('belki', (x, HY0 - 0.5, z - 0.4), (0.18, 0.5, 0.6), (0.6, 0, 0))
            x = x0 + 0.35
            while x < x1 - 0.3:
                kind = rr.randrange(4)
                vial((x, HY0 - 0.75 + rr.uniform(-0.15, 0.15), z + 0.1), rr.choice(ELIX), kind, rr)
                x += rr.uniform(0.7, 1.0)
        light(((x0 + x1) / 2, HY0 - 2.0, 9.7), 30, (0.6, 1.0, 0.65) if side < 0 else (0.85, 0.6, 1.0), 8)
    WARP = None
    # a small table on the porch with a big jar, a book and a mortar
    tx, ty = 5.4, PY0 + 2.1
    box('deski', (tx, ty, DECK + 2.1), (2.4, 1.6, 0.25))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('belki', (tx + dx * 1.0, ty + dy * 0.6, DECK + 1.0), (0.22, 0.22, 2.0))
    cyl('eliksir_z', (tx - 0.5, ty, DECK + 2.22), 0.6, 1.1, 8)
    cyl('metal', (tx - 0.5, ty, DECK + 3.3), 0.64, 0.18, 8)
    box('latka', (tx + 0.6, ty - 0.2, DECK + 2.35), (0.9, 0.7, 0.22), (0, 0, 0.3))
    cyl('kamien2', (tx + 0.6, ty + 0.4, DECK + 2.22), 0.3, 0.35, 6, 0.36)
    # a broom leaning by the door
    beam('pal', (-2.4, HY0 - 0.9, DECK), (-2.0, HY0 - 0.45, DECK + 5.2), 0.14)
    cyl('ziola2', (-2.4, HY0 - 0.9, DECK), 0.45, 1.4, 6, 0.15, (0.08, -0.04, 0))


def herbs_and_bones():
    rr = random.Random(51)
    # bundles hang from the porch front beam: herbs, lavender, garlic, and animal bones (no blood)
    z0 = 10.9
    items = ['h', 'b', 'l', 'h', 'f', 'h', 'l', 'b', 'h', 'h', 'l']
    xs = [-7.0 + i * 1.45 for i in range(len(items))]
    for x, it in zip(xs, items):
        if -1.7 < x < 1.7:
            continue  # keep the doorway view clear
        y = PY0 + 0.3
        ln = rr.uniform(0.6, 1.3)
        beam('sznur', (x, y, z0), (x, y, z0 - ln), 0.06)
        zb = z0 - ln
        if it in 'hl':
            m = 'lawenda' if it == 'l' else rr.choice(('ziola', 'ziola2'))
            cyl(m, (x, y, zb - 1.3), 0.08, 1.3, 6, 0.42)
            cyl('sznur', (x, y, zb - 0.25), 0.2, 0.18, 6)
        elif it == 'b':
            # a small animal skull with jaw and two hanging bones
            ellipsoid('kosc', (x, y, zb - 0.35), (0.3, 0.42, 0.28), (0.3, 0, 0), 6, 3)
            box('oko_k', (x - 0.12, y - 0.33, zb - 0.32), (0.12, 0.08, 0.12))
            box('oko_k', (x + 0.12, y - 0.33, zb - 0.32), (0.12, 0.08, 0.12))
            for dx in (-0.12, 0.12):
                box('kosc', (x + dx, y, zb - 1.0), (0.12, 0.12, 0.7), (0, dx, 0))
        else:
            # fish skeleton on a string
            box('kosc', (x, y, zb - 0.9), (0.1, 0.1, 1.7))
            for k in range(5):
                box('kosc', (x, y, zb - 0.4 - k * 0.28), (0.7 - k * 0.09, 0.06, 0.05), (0, 0.25, 0))
            hull('kosc', [(x, y, zb - 1.75), (x - 0.35, y, zb - 2.1), (x + 0.35, y, zb - 2.1), (x, y + 0.08, zb - 1.9)])
    # deer skull with antlers over the door (bone, animal)
    sx, sy, sz = 0.0, HY0 - 0.75, 14.1
    global WARP
    WARP = hut_warp
    hull('kosc', [(sx - 0.55, sy, sz + 0.4), (sx + 0.55, sy, sz + 0.4), (sx - 0.5, sy + 0.3, sz + 0.2),
                  (sx + 0.5, sy + 0.3, sz + 0.2), (sx - 0.22, sy - 0.25, sz - 1.3), (sx + 0.22, sy - 0.25, sz - 1.3),
                  (sx - 0.45, sy - 0.2, sz - 0.1), (sx + 0.45, sy - 0.2, sz - 0.1), (sx, sy + 0.2, sz - 1.2)])
    for dx in (-0.25, 0.25):
        box('oko_k', (sx + dx, sy - 0.25, sz - 0.05), (0.22, 0.1, 0.26))
    for s in (-1, 1):
        a = Vector((sx + s * 0.4, sy, sz + 0.35))
        b_ = a + Vector((s * 1.2, -0.1, 0.9))
        c = b_ + Vector((s * 0.7, 0.1, 1.2))
        d = c + Vector((s * 0.2, 0, 0.9))
        pole('kosc', a, b_, 0.15, 5, 0.13)
        pole('kosc', b_, c, 0.13, 5, 0.11)
        pole('kosc', c, d, 0.11, 5, 0.05)
        pole('kosc', b_, b_ + Vector((-s * 0.2, -0.1, 0.9)), 0.1, 5, 0.04)
        pole('kosc', c, c + Vector((s * 0.9, 0, 0.35)), 0.09, 5, 0.04)
    WARP = None


def owl(c, facing=0.0):
    """Stuffed owl on a little stand: egg body, pale face disc, amber glass eyes, ear tufts."""
    x, y, z = c
    R_ = Euler((0, 0, facing), 'XYZ').to_matrix().to_4x4()
    M = Matrix.Translation(Vector(c)) @ R_ @ Matrix.Scale(1.35, 4)
    def _E(m, cc, ss, rot, nu, nv):
        ellipsoid(m, cc, tuple(q * 1.35 for q in ss), rot, nu, nv)
    box('belki', (x, y, z + 0.15), (1.3, 1.3, 0.3))
    _E('sowa', M @ Vector((0, 0, 1.05)), (0.65, 0.6, 0.85), (0, 0, facing), 7, 4)
    _E('sowa3', M @ Vector((0.42, 0.1, 1.0)), (0.22, 0.45, 0.6), (0, 0, facing), 6, 3)
    _E('sowa3', M @ Vector((-0.42, 0.1, 1.0)), (0.22, 0.45, 0.6), (0, 0, facing), 6, 3)
    _E('sowa2', M @ Vector((0, -0.32, 1.25)), (0.42, 0.3, 0.45), (0, 0, facing), 6, 3)
    _E('sowa', M @ Vector((0, 0, 1.95)), (0.55, 0.5, 0.45), (0, 0, facing), 7, 4)
    for s in (-1, 1):
        _E('sowa2', M @ Vector((s * 0.22, -0.36, 1.98)), (0.2, 0.08, 0.2), (0, 0, facing), 6, 2)
        _E('oczy', M @ Vector((s * 0.22, -0.43, 1.98)), (0.11, 0.05, 0.11), (0, 0, facing), 6, 2)
        hull('sowa3', [M @ Vector(p) for p in [(s * 0.25, -0.1, 2.3), (s * 0.45, 0.1, 2.3), (s * 0.35, 0.1, 2.25),
                                               (s * 0.5, 0.0, 2.75)]])
    hull('rdza', [M @ Vector(p) for p in [(-0.08, -0.45, 1.88), (0.08, -0.45, 1.88), (0, -0.55, 1.72), (0, -0.42, 1.7)]])
    box('sowa3', M @ Vector((0, 0.45, 0.55)), (0.5, 0.3, 0.5), (0.5, 0, facing))


def islet():
    rr = random.Random(61)
    cx, cy = 0.5, -17.0
    blob('bloto', (cx, cy, -1.2), (12.0, 9.0, 2.3), 3, 22, 0.0, (0, 0, 0.2))
    blob('bloto2', (cx - 4, cy - 3, -1.0), (7.0, 5.0, 2.0), 4, 16, 0.0, (0, 0, 0.5))
    blob('bloto2', (cx + 5, cy + 2, -1.1), (6.5, 5.5, 2.1), 5, 16, 0.0, (0, 0, 1.1))
    # flattened top (where you walk)
    hull('bloto', [(cx + 9.5 * math.cos(a) * (1 + 0.1 * math.sin(3 * a)), cy + 6.8 * math.sin(a), ISLE - 0.02)
                   for a in [2 * math.pi * i / 14 for i in range(14)]] +
         [(cx + 11 * math.cos(a), cy + 8.0 * math.sin(a), -0.4) for a in [2 * math.pi * (i + 0.5) / 14 for i in range(14)]])
    # grass patches
    for k in range(9):
        a = rr.uniform(0, 6.28)
        r = rr.uniform(4.0, 8.5)
        blob('trawa', (cx + r * math.cos(a), cy + r * 0.72 * math.sin(a), ISLE - 0.1),
             (rr.uniform(1.2, 2.4), rr.uniform(1.0, 2.0), 0.3), 70 + k, 9, 0.0)
    # stones at the edge
    for k in range(10):
        a = rr.uniform(0, 6.28)
        blob('kamien' if k % 2 else 'kamien2', (cx + 10.6 * math.cos(a), cy + 7.6 * math.sin(a), 0.3),
             (rr.uniform(0.6, 1.3), rr.uniform(0.6, 1.2), rr.uniform(0.4, 0.8)), 90 + k, 9)
    # reeds and cattails around the islet and stilts
    spots = [(cx + 11.5 * math.cos(a), cy + 8.3 * math.sin(a)) for a in (0.3, 0.9, 2.2, 2.7, 3.4, 4.0, 5.6)]
    spots += [(-9.6, -2.0), (9.6, 3.0), (-9.0, 8.0), (8.5, 11.5), (-4.0, 12.0)]
    for k, (x, y) in enumerate(spots):
        for j in range(5):
            bx, by = x + rr.uniform(-1.0, 1.0), y + rr.uniform(-1.0, 1.0)
            h = rr.uniform(2.5, 4.5)
            tip = (bx + rr.uniform(-0.6, 0.6), by + rr.uniform(-0.6, 0.6), h)
            hull('trzcina', [(bx - 0.12, by, -0.4), (bx + 0.12, by, -0.4), (bx, by + 0.12, -0.4), tip])
            if j % 2 == 0:
                cyl('palka', (tip[0], tip[1], h - 1.1), 0.18, 0.75, 5)
    # mushrooms: red-brown caps and a few glowing teal ones
    shrooms = [(-8.0, -12.5, 0), (-7.0, -13.6, 0), (8.0, -20.8, 0), (-3.6, -22.3, 1), (-2.9, -22.9, 1), (9.5, -14.0, 1),
               (3.8, -11.2, 0), (-9.5, -18.0, 1), (5.7, -23.0, 0)]
    for k, (x, y, glow) in enumerate(shrooms):
        s = rr.uniform(0.6, 1.1)
        cyl('grzyb2', (x, y, ISLE - 0.1), 0.16 * s, 0.9 * s, 5, 0.12 * s)
        cap = 'grzyb_sw' if glow else 'grzyb'
        cyl(cap, (x, y, ISLE - 0.1 + 0.85 * s), 0.6 * s, 0.45 * s, 7, 0.08 * s)
        if not glow:
            for t in range(3):
                a = t * 2.1 + k
                box('grzyb2', (x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), ISLE - 0.1 + 1.06 * s), (0.12, 0.12, 0.08))
        else:
            light((x, y, ISLE + 1.4), 6, (0.4, 1.0, 0.85), 6)


def cauldron(c):
    x, y, z = c
    rr = random.Random(71)
    # ring of stones, logs, flames
    for k in range(9):
        a = 2 * math.pi * k / 9
        blob('kamien' if k % 2 else 'kamien2', (x + 2.4 * math.cos(a), y + 2.4 * math.sin(a), z + 0.2),
             (0.6, 0.55, 0.45), 200 + k, 8)
    for k in range(4):
        a = k * 0.8 + 0.3
        beam('belki', (x - 1.6 * math.cos(a), y - 1.6 * math.sin(a), z + 0.2), (x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), z + 0.5), 0.4)
    for k in range(6):
        a = 2 * math.pi * k / 6
        cyl('plomien', (x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), z + 0.3), 0.45, 1.4 + 0.3 * (k % 2), 5, 0.0)
    cyl('ogien', (x, y, z + 0.3), 1.0, 0.5, 6)
    # the pot: round iron belly on three stubby legs, thick rim, green brew, bubbles
    for k in range(3):
        a = 2 * math.pi * k / 3
        beam('kociol', (x + 1.3 * math.cos(a), y + 1.3 * math.sin(a), z), (x + 1.2 * math.cos(a), y + 1.2 * math.sin(a), z + 1.4), 0.3)
    ellipsoid('kociol', (x, y, z + 2.4), (2.0, 2.0, 1.45), (0, 0, 0), 10, 5)
    cyl('kociol', (x, y, z + 3.3), 1.75, 0.6, 10, 1.85)
    pts = []
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        pts.append((x + 1.95 * math.cos(a), y + 1.95 * math.sin(a), z + 3.85))
    for i in range(10):
        a0, a1 = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
        beam('kociol', (x + 1.95 * math.cos(a0), y + 1.95 * math.sin(a0), z + 3.9),
             (x + 1.95 * math.cos(a1), y + 1.95 * math.sin(a1), z + 3.9), 0.35, 0.4)
    cyl('wywar', (x, y, z + 3.55), 1.72, 0.25, 10)
    for k, (q, t, w) in enumerate(((0.3, 0.4, 0.85), (1.0, 1.7, 0.62), (1.15, 3.0, 0.5), (1.0, 4.4, 0.66), (1.25, 5.5, 0.42), (0.5, 2.6, 0.55), (0.6, 5.0, 0.5))):
        ellipsoid('wywar', (x + q * math.cos(t), y + q * math.sin(t), z + 3.8 + 0.25 * w), (w, w, w * 0.85), (0, 0, k), 7, 4)
    ellipsoid('wywar', (x + 0.35, y + 0.25, z + 4.75), (0.4, 0.4, 0.38), (0, 0, 0), 7, 4)
    ellipsoid('wywar', (x - 0.05, y + 0.1, z + 5.2), (0.24, 0.24, 0.24), (0, 0, 0), 6, 4)
    for t, w, ln in ((-1.9, 0.5, 1.7), (-1.55, 0.36, 1.0), (-2.6, 0.4, 1.3), (0.6, 0.45, 1.4)):       # boiled over: thick runs down the iron
        c, s_ = math.cos(t), math.sin(t)
        P = lambda r, u, h: (x + r * c - u * s_, y + r * s_ + u * c, z + h)
        hull('wywar', [P(1.7, e * w * 0.5, 4.08) for e in (-1, 1)] + [P(2.22, e * w * 0.5, 4.12) for e in (-1, 1)] + [P(2.2, e * w * 0.45, 3.7) for e in (-1, 1)] + [P(1.8, 0, 3.6)])
        hull('wywar', [P(1.9, e * w * 0.42, 3.75) for e in (-1, 1)] + [P(2.18, e * w * 0.42, 3.75) for e in (-1, 1)] + [P(2.12, 0, 3.9 - ln), P(1.9, 0, 3.9 - ln)] + [P(2.2, e * w * 0.3, 3.9 - ln * 0.7) for e in (-1, 1)])
    # the paddle stands in the brew against the rim, a block to climb on behind
    beam('pal', (x + 0.5, y + 0.4, z + 3.5), (x + 2.9, y + 1.9, z + 6.9), 0.24)
    cyl('pal', (x + 1.6, y + 2.9, z - 0.3), 0.95, 1.7, 8, 0.85)
    for s in (-1, 1):
        cyl('kociol', (x + s * 2.0, y, z + 3.1), 0.35, 0.2, 6, 0.35, (math.pi / 2, 0, 0))
    light((x, y, z + 1.0), 320, (1.0, 0.5, 0.18), 20)
    light((x, y, z + 5.0), 160, (0.45, 1.0, 0.35), 14)


# ---------------------------------------------------------------- v02: the turret, the bottle tree, the yard, the ring
G = 0.93                         # the mud island's ground (Data/Terrain/duskwood: 0.3 over the sea, the water at -1; scale 1.4)
PLAZA = (-33.8, -25.7, 18.0)     # the witches' open ground (Data/WorldModels camp): nothing stands in it
ELITE = (32.0, -26.0, 13.6)      # and the Elite's
SOLIDS = []                      # what a player walks round: ('cyl', (x, y), r, z), ('box' | 'ramp', x, y, z, yaw)


def solid_box(f, x, y, z, kind='box'):
    c, s_ = math.cos(f[2]), math.sin(f[2])
    lx, ly = (x[0] + x[1]) / 2, (y[0] + y[1]) / 2
    cx, cy = f[0] + lx * c - ly * s_, f[1] + lx * s_ + ly * c
    hx, hy = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
    SOLIDS.append((kind, (cx - hx, cx + hx), (cy - hy, cy + hy), z, math.degrees(f[2])))


def solid_cyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), r, (round(z0, 2), round(z1, 2))))


def on(c, a, r):
    """the point `r` from the circle's middle at the angle a (degrees)"""
    return c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))


def limb(m, pts, rs, n=6):
    """A bent bough or root through the points `pts`, `rs` thick at each."""
    for a, b_, r0, r1 in zip(pts, pts[1:], rs, rs[1:]):
        d = (Vector(b_) - Vector(a)).normalized()
        pole(m, Vector(a) - d * r0 * 0.25, Vector(b_) + d * r1 * 0.15, r0, n, r1)


def ribbon(m, M, pts, w, y=0.0):
    """A painted stroke through the local points (x, z) on the plane y of the frame M, `w` wide, seen from -y."""
    P = [Vector((p[0], p[1])) for p in pts]
    L, R_ = [], []
    for i, p in enumerate(P):
        d0 = (p - P[i - 1]).normalized() if i else None
        d1 = (P[i + 1] - p).normalized() if i < len(P) - 1 else None
        d = ((d0 or d1) + (d1 or d0))
        d = d.normalized() if d.length > 1e-6 else (d0 or d1)
        n = Vector((-d.y, d.x))
        k = w / 2 / max(0.5, n.dot(Vector((-(d0 or d1).y, (d0 or d1).x))))
        if i in (0, len(P) - 1):
            k *= 0.55
        L.append(p + n * k)
        R_.append(p - n * k)
    b = bm(m)
    front = M.to_3x3() @ Vector((0, -1, 0))
    for i in range(len(P) - 1):
        f = b.faces.new([b.verts.new(M @ Vector((q.x, y, q.y))) for q in (L[i], L[i + 1], R_[i + 1], R_[i])])
        f.normal_update()
        if f.normal.dot(front) < 0:
            f.normal_flip()


def dot(m, M, x, z, r, y=0.0):
    b = bm(m)
    f = b.faces.new([b.verts.new(M @ Vector((x + r * math.cos(t), y, z + r * math.sin(t)))) for t in [math.pi * k / 3 + 0.3 for k in range(6)]])
    f.normal_update()
    if f.normal.dot(M.to_3x3() @ Vector((0, -1, 0))) < 0:
        f.normal_flip()


def arc(cx, cz, r, a0, a1, n=7, r1=None):
    r1 = r if r1 is None else r1
    out = []
    for k in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * k / n)
        q = r + (r1 - r) * k / n
        out.append((cx + q * math.cos(t), cz + q * math.sin(t)))
    return out


# the witches' own signs, made up for this place: little pictures of their trade (strokes and dots in a square of +-1): hat,
# snail, sprout, toadstool, kettle, flask, moth
SIGNS = [
    ([[(-0.98, -0.5), (-0.4, -0.74), (0.4, -0.74), (0.98, -0.5)], [(-0.5, -0.7), (-0.22, 0.35), (0.12, 0.85), (0.72, 0.7), (0.28, 0.3), (0.5, -0.7)]], [(0.88, 0.32, 0.11)]),
    ([arc(0.1, 0.25, 0.7, -80, 460, 13, 0.1), [(0.1, -0.45), (-0.45, -0.62), (-0.95, -0.4)]], [(-0.85, 0.05, 0.13)]),
    ([[(0.1, -0.98), (-0.04, -0.4), (0.02, 0.1)], [(0.02, 0.05), (-0.3, 0.1), (-0.78, 0.5), (-0.85, 0.95), (-0.35, 0.72), (0.02, 0.05)], [(-0.02, -0.4), (0.32, -0.38), (0.78, 0.0), (0.88, 0.42), (0.36, 0.2), (-0.02, -0.4)]], [(0.3, 0.75, 0.11)]),
    ([arc(0.0, 0.05, 0.85, 12, 168, 7) + [(-0.45, 0.02), (0.1, 0.12), (0.83, 0.23)], [(-0.05, 0.05), (0.08, -0.45), (-0.18, -0.95)]], [(-0.25, 0.48, 0.13), (0.3, 0.52, 0.1)]),
    ([arc(0.0, -0.1, 0.74, 172, 368, 8), [(-0.95, 0.06), (0.95, 0.0)], [(-0.42, -0.8), (-0.55, -0.98)], [(0.42, -0.8), (0.55, -0.98)]], [(-0.3, 0.42, 0.17), (0.22, 0.62, 0.12), (-0.05, 0.92, 0.09)]),
    ([[(-0.2, 0.95), (-0.2, 0.32)] + arc(0.0, -0.32, 0.66, 112, 428, 9) + [(0.2, 0.32), (0.2, 0.95)], [(-0.6, -0.2), (-0.2, -0.05), (0.2, -0.3), (0.6, -0.15)]], [(-0.12, -0.55, 0.12), (0.25, -0.62, 0.08)]),
    ([[(-0.05, 0.3), (-0.45, 0.8), (-0.98, 0.6), (-0.75, 0.05), (-0.05, 0.0), (-0.5, -0.25), (-0.55, -0.7), (-0.05, -0.35)], [(0.05, 0.3), (0.45, 0.8), (0.98, 0.6), (0.75, 0.05), (0.05, 0.0), (0.5, -0.25), (0.55, -0.7), (0.05, -0.35)]], [(-0.55, 0.42, 0.1), (0.55, 0.42, 0.1)]),
]


def sign(m, M, k, s, y=0.0, w=0.17):
    strokes, dots = SIGNS[k % len(SIGNS)]
    for p in strokes:
        ribbon(m, M, [(x * s, z * s) for x, z in p], w * s, y)
    for x, z, r in dots:
        dot(m, M, x * s, z * s, r * s, y)


def mush(x, y, z, s, cap, seed, tilt=0.12):
    """A big toadstool: a bent stem, a frill under a bell of a cap with pale warts bedded in it."""
    rr = random.Random(seed)
    a = rr.uniform(0, 6.28)
    top = Vector((x + math.cos(a) * tilt * s * 2.2, y + math.sin(a) * tilt * s * 2.2, z + 2.3 * s))
    limb('grzyb2', [(x, y, z - 0.4), (x + math.cos(a) * tilt * s * 0.6, y + math.sin(a) * tilt * s * 0.6, z + 1.2 * s), tuple(top)], [0.42 * s, 0.3 * s, 0.26 * s], 6 if s > 1 else 4)
    M = Matrix.Translation(top) @ Euler((0.18 * math.sin(a), 0.18 * math.cos(a), 0)).to_matrix().to_4x4()
    ring = lambda r, zz, n=8, o=0.0: [M @ Vector((r * s * math.cos(2 * math.pi * (k + o) / n), r * s * math.sin(2 * math.pi * (k + o) / n), zz * s)) for k in range(n)]
    hull('grzyb2', ring(1.05, -0.12) + ring(0.35, -0.3))
    hull(cap, ring(1.3, -0.2) + ring(1.2, 0.15) + ring(0.78, 0.62) + ring(0.3, 0.88, 4))
    for k in range(4 if s > 1 else 0):
        t = 2 * math.pi * k / 4 + rr.uniform(-0.4, 0.4)
        q = M @ Vector((0.98 * s * math.cos(t), 0.98 * s * math.sin(t), 0.38 * s))
        blob('grzyb2' if cap != 'grzyb2' else 'grzyb', q, (0.2 * s, 0.2 * s, 0.15 * s), seed * 9 + k, 6)


def fern(x, y, z, s, seed, m='paproc', n=4):
    """A strange fern: fat stalks uncurling in a spiral, a glowing bead in the eye of each."""
    rr = random.Random(seed)
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.4, 0.4)
        h = s * rr.uniform(2.2, 3.8)
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = [Vector((x, y, z - 0.3)) + d * 0.2 * s]
        pts.append(pts[0] + d * 0.35 * s + Vector((0, 0, h * 0.6)))
        c = pts[1] + d * 0.75 * s + Vector((0, 0, h * 0.35))
        for t in range(5):
            b_ = math.radians(200 - t * 75)
            r = s * (0.78 - t * 0.12)
            pts.append(c + d * (r * math.cos(b_)) + Vector((0, 0, r * math.sin(b_))))
        rs = [0.2 * s] + [0.16 * s * (1 - 0.1 * i) for i in range(len(pts) - 1)]
        for p, q, r0, r1 in zip(pts, pts[1:], rs, rs[1:]):
            pole(m, p, q, r0, 3, r1)
        blob('grzyb_sw' if k % 2 else 'eliksir_f', c + d * 0.02, (0.22 * s,) * 3, seed + k, 6)


def pitcher(x, y, z, s, seed, m='dzbanek'):
    """A pitcher plant as tall as a man: a striped jug on a bent stalk, its lid half open over a glowing mouth."""
    rr = random.Random(seed)
    a = rr.uniform(0, 6.28)
    d = Vector((math.cos(a), math.sin(a), 0))
    base = Vector((x, y, z - 0.3))
    limb('paproc', [base, base + d * 0.5 * s + Vector((0, 0, 0.7 * s)), base + d * 0.75 * s + Vector((0, 0, 1.15 * s))], [0.16 * s, 0.17 * s, 0.24 * s], 5)
    M = Matrix.Translation(base + d * 0.75 * s + Vector((0, 0, 1.0 * s))) @ Euler((0, 0.14, a)).to_matrix().to_4x4()
    ring = lambda r, zz, n=8, o=0.0: [M @ Vector((r * s * math.cos(2 * math.pi * (k + o) / n), r * s * math.sin(2 * math.pi * (k + o) / n), zz * s)) for k in range(n)]
    hull(m, ring(0.25, 0.0) + ring(0.62, 0.7) + ring(0.66, 1.2) + ring(0.46, 2.1))
    hull('grzyb', ring(0.46, 2.05) + ring(0.72, 2.35))
    hull('wywar', ring(0.55, 2.3) + ring(0.5, 2.4))
    hull(m, [M @ Vector((-0.5 * s, 0.35 * s * e, 2.3 * s)) for e in (-1, 1)] + [M @ Vector((-0.1 * s, 0.7 * s * e, 3.0 * s)) for e in (-1, 1)] + [M @ Vector((0.55 * s, 0.1 * e * s, 3.45 * s)) for e in (-1, 1)] + [M @ Vector((-0.1 * s, 0, 3.15 * s))])
    for k in range(3):
        t = a + 2.1 * k + 0.9
        e = Vector((math.cos(t), math.sin(t), 0))
        n = Vector((-math.sin(t), math.cos(t), 0)) * 0.28 * s
        p, q, r = base + e * 0.1, base + e * 0.9 * s + Vector((0, 0, 0.95 * s)), base + e * 1.7 * s + Vector((0, 0, 0.55 * s))
        hull('paproc', [p, q + n, q - n, q + Vector((0, 0, 0.1)), r])


BUCKLE_TO = Vector((-0.5, -0.86, 0))                 # the way the hat's buckle looks: between the gate and the islet


def turret():
    """The witch's round tower at the hut's shoulder: a stone foot in the marsh, a leaning drum of planks and over it a
    roof like a crumpled witch's hat, a brim, a band and a tip that has fallen over."""
    global WARP
    WARP = None
    x0, y0 = -9.6, 8.2
    rr = random.Random(77)

    def ax(z):                                        # its middle: it leans off from the hut the higher it gets
        h = max(0.0, z - 5)
        return Vector((x0 - 0.05 * h - 0.0035 * h * h, y0 + 0.02 * h, z))
    N = 9
    for k, (r, zz, h) in enumerate(((4.1, -2.5, 3.6), (3.8, 1.05, 2.05), (3.5, 3.05, 1.95))):
        n = 8
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + 0.5 * (k % 2)) / n + 0.02, 2 * math.pi * (i + 1 + 0.5 * (k % 2)) / n - 0.02
            q = r + rr.uniform(-0.12, 0.16)
            hull(rr.choice(('kamien', 'kamien2', 'kamien', 'kamien3')), [ax(zz + dz) + Vector((p * math.cos(a), p * math.sin(a), 0)) for a in (a0, a1) for p in (q - 1.0, q) for dz in (0.03, h - 0.03)])
    z0, z1 = 4.9, 19.8
    for i in range(N):                                # planks, some a little proud
        a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        for j, (u0, u1) in enumerate(((0.0, 0.44), (0.44, 1.0))):
            b0, b1 = a0 + (a1 - a0) * u0 + 0.012, a0 + (a1 - a0) * u1 - 0.012
            e = rr.uniform(0, 0.12)
            pts = []
            for z, r in ((z0 - rr.uniform(0, 0.3), 3.15), ((z0 + z1) / 2, 2.95), (z1, 3.3)):
                for a in (b0, b1):
                    for q in (r - 0.35, r + e):
                        pts.append(ax(z) + Vector((q * math.cos(a), q * math.sin(a), 0)))
            for lo in (0, 4):
                hull(('deski', 'deski2', 'deski3', 'deski')[(i * 2 + j) % 4], pts[lo:lo + 8])
    for za, zb in ((-2.3, z0 - 0.2), (z0 - 0.2, 10.0), (10.0, 15.0), (15.0, z1 + 0.5)):       # its dark inside, for the gaps between the planks
        hull('ciemno', [ax(z) + Vector((2.62 * math.cos(math.pi * k / 4), 2.62 * math.sin(math.pi * k / 4), 0)) for k in range(8) for z in (za + 0.01, zb - 0.01)])
    for z, r in ((z0 + 0.1, 3.4), (12.2, 3.2), (z1 - 0.4, 3.55)):    # hoops of bent timber
        for i in range(N):
            a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
            beam('belki', ax(z) + Vector((r * math.cos(a0), r * math.sin(a0), 0)), ax(z) + Vector((r * math.cos(a1), r * math.sin(a1), 0)), 0.42, 0.5)
    for a, z, s in ((-1.9, 15.6, 1.0), (2.95, 14.0, 1.0), (-2.75, 8.8, 0.8), (1.2, 16.0, 0.9)):         # round windows, each its own size
        c = ax(z) + Vector((3.1 * math.cos(a), 3.1 * math.sin(a), 0))
        M = Matrix.Translation(c) @ Euler((0, 0, a + math.pi / 2)).to_matrix().to_4x4()
        hull('okno', [M @ Vector((s * math.cos(t), y, s * 1.15 * math.sin(t))) for t in [math.pi * k / 4 for k in range(8)] for y in (-0.22, 0.2)])
        for k in range(8):
            t0, t1 = math.pi * k / 4, math.pi * (k + 1) / 4
            beam('belki', M @ Vector((1.16 * s * math.cos(t0), -0.25, 1.32 * s * math.sin(t0))), M @ Vector((1.16 * s * math.cos(t1), -0.25, 1.32 * s * math.sin(t1))), 0.32, 0.36)
        beam('belki', M @ Vector((-0.7 * s, -0.3, -0.8 * s)), M @ Vector((0.25 * s, -0.3, 1.1 * s)), 0.13)
        beam('belki', M @ Vector((-0.1 * s, -0.3, -1.1 * s)), M @ Vector((0.8 * s, -0.3, 0.75 * s)), 0.13)
        light(tuple(M @ Vector((0, -1.4, 0))), 45, (1.0, 0.62, 0.3), 9)
    # the hat: rings along a bent axis, shingle courses stepping out over one another
    axis = [Vector((0, 0, 0)), Vector((-0.1, 0, 1.6)), Vector((-0.2, 0, 4.2)), Vector((-0.1, -0.1, 7.0)), Vector((0.5, -0.4, 9.6)), Vector((1.9, -0.9, 11.8)), Vector((4.0, -1.5, 12.9)), Vector((5.9, -2.1, 12.4)), Vector((7.0, -2.5, 11.0))]
    rad = [5.9, 3.95, 3.3, 2.6, 1.95, 1.4, 0.95, 0.55, 0.16]
    top = ax(z1 - 0.3)
    axis = [top + p for p in axis]
    n = 11
    side = Vector((1.5, 4.0, 0)).normalized()         # level, across the plane the hat bends in: never along its axis, so no
    rings = []                                        # ring rolls against the next and the courses run straight up
    for i, (c, r) in enumerate(zip(axis, rad)):
        d = (axis[min(i + 1, len(axis) - 1)] - axis[max(i - 1, 0)]).normalized() if i > 1 else Vector((0, 0, 1))
        v = (side - d * side.dot(d)).normalized()
        u = v.cross(d)
        ring = []
        for k in range(n):
            t = 2 * math.pi * k / n
            q = r * (1 if i in (1, 2) else 1 + 0.05 * math.sin(3 * t))
            ring.append(c + u * (q * math.cos(t)) + v * (q * math.sin(t)) + Vector((0, 0, 0.45 * math.sin(2 * t + 0.6) if i == 0 else 0)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        m = 'wstega' if i == 1 else ('hat' if i % 2 else 'hat2')
        steps = 2 if i in (2, 3) else 1
        for s in range(steps):
            A = [p.lerp(q, s / steps) for p, q in zip(rings[i], rings[i + 1])]
            B = [p.lerp(q, (s + 1) / steps) for p, q in zip(rings[i], rings[i + 1])]
            c = axis[i].lerp(axis[i + 1], (s + 0.5) / steps)
            e = 3 if i > 5 else 2 if i > 4 else 1
            for k in range(0, n, e):
                k1 = min(k + e, n) % n
                a0, a1, b0, b1 = A[k], A[k1], B[k], B[k1]
                o = ((a0 + a1) / 2 - c)
                o = o.normalized() * (0.16 + 0.1 * ((k + s) % 2)) if i != 1 else o.normalized() * 0.12
                mm = m if i == 1 else ('hat', 'hat2', 'hat3')[(k * 5 + i * 2 + s) % 3]
                w = 1.0 if i == 1 else 0.2
                hull(mm, [a0 + o, a1 + o, b0 + o * w, b1 + o * w, a0.lerp(c, 0.12), a1.lerp(c, 0.12)])
    # its buckle, sunk a little into the band's facet that looks to the plaza
    best = None
    for k in range(n):
        a0, a1, b0, b1 = rings[1][k], rings[1][(k + 1) % n], rings[2][k], rings[2][(k + 1) % n]
        o = ((a0 + a1) / 2 - (axis[1] + axis[2]) / 2).normalized() * 0.12
        c = (a0 + a1 + b0 + b1) / 4 + o
        nn = (a1 - a0).cross(b0 - a0).normalized()
        nn = nn if nn.dot(o) > 0 else -nn
        q = nn.dot(BUCKLE_TO)
        if best is None or q > best[0]:
            ux = (a1 - a0).normalized()
            best = (q, c, nn, ux, nn.cross(ux))
    _, c, nn, ux, uz = best
    for x0_, x1_, z0_, z1_ in ((-1.0, 1.0, 0.68, 1.0), (-1.0, 1.0, -1.0, -0.68), (-1.0, -0.68, -0.7, 0.7), (0.68, 1.0, -0.7, 0.7)):
        hull('mosiadz', [c + ux * x + uz * z + nn * y for x in (x0_, x1_) for z in (z0_, z1_) for y in (-0.05, 0.24)])
    for k in range(7):                                # moss on the brim, lichen hanging from it
        t = 2 * math.pi * k / 7 + 0.3
        i = int(t / (2 * math.pi) * n) % n
        e = (rings[0][i] - rings[1][i]).normalized()
        u = e.cross(Vector((0, 0, 1))).normalized()
        nn = u.cross(e) if u.cross(e).z > 0 else e.cross(u)
        blob('mech', rings[0][i].lerp(rings[1][i], 0.35) + nn * 0.28, (1.1, 0.9, 0.3), 500 + k, 9, 0.0, nn.to_track_quat('Z', 'Y').to_euler())
        p = rings[0][i]
        ln = rr.uniform(1.0, 2.4)
        hull('porost', [p + Vector((0.25, 0, -0.05)), p + Vector((-0.25, 0.05, -0.05)), p + Vector((0, 0.25, 0.1)), p + Vector((0, 0, -ln))])
    # a little bridge joins it to the hut's deck, props under it
    for k in range(3):
        beam('belki', ax(6.5) + Vector((2.2, -2.2 + k * 1.6, 0)), (-6.0, 6.4 + k * 1.3 - 0.4, 7.2), 0.45)
    solid_cyl(x0 - 0.3, y0, 3.7, -2, 20)


def bottle(M, m, s):
    """A bottle slipped neck first on a twig (local +z: away from the twig)."""
    ring = lambda r, z, n=5: [M @ Vector((r * s * math.cos(2 * math.pi * k / n), r * s * math.sin(2 * math.pi * k / n), z * s)) for k in range(n)]
    hull(m, ring(0.14, -0.3, 3) + ring(0.36, 0.35) + ring(0.3, 1.15))


def bough(p, d, L, r, seed, depth=0, bottles=True):
    """A crooked bough: two bends, forking; its last twigs wear bottles."""
    rr = random.Random(seed)
    d = d.normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else Vector((1, 0, 0))
    q1 = p + d * L * 0.45 + side * L * rr.uniform(-0.14, 0.14) + Vector((0, 0, L * 0.05))
    q2 = q1 + d * L * 0.45 + side * L * rr.uniform(-0.2, 0.2) + Vector((0, 0, L * rr.uniform(0.02, 0.22)))
    limb('kora', [p, q1, q2], [r, r * 0.72, r * 0.42], 5 if depth == 0 else 3)
    out = []
    if depth < 1:
        for k in range(2):
            t = side * (1 if k else -1) * rr.uniform(0.6, 0.95) + d * 0.75 + Vector((0, 0, rr.uniform(0.15, 0.6)))
            out += bough(q1 if k else q2, t, L * 0.55, r * 0.45, seed * 3 + k, depth + 1, bottles)
    e = (q2 - q1).normalized()
    if bottles:
        M = Matrix.Translation(q2 + e * 0.1) @ e.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bottle(M, ELIX[seed % 5], 0.95)
    out.append(q2)
    return out


def bottle_tree(x, y, z, h, seed, yaw=0.0, solid=True):
    """A dead, twisted tree whose twigs wear glowing bottles, roots gripping the mud."""
    rr = random.Random(seed)
    p = [Vector((x, y, z - 0.6))]
    for k in range(1, 5):
        t = k / 4
        p.append(Vector((x + math.cos(yaw) * h * 0.16 * math.sin(t * 3.6) + rr.uniform(-0.2, 0.2), y + math.sin(yaw) * h * 0.16 * math.sin(t * 3.6), z + h * 0.68 * t)))
    r0 = h * 0.075
    limb('kora', p, [r0, r0 * 0.78, r0 * 0.68, r0 * 0.55, r0 * 0.42], 7)
    for k in range(5):
        a = 2 * math.pi * k / 5 + rr.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), 0))
        limb('kora', [p[0] + Vector((0, 0, r0 * 2.0)), p[0] + d * r0 * 1.9 + Vector((0, 0, 0.95)), p[0] + d * r0 * 3.1 + Vector((0, 0, 0.1))], [r0 * 0.6, r0 * 0.42, r0 * 0.2], 4)
    for k in range(4):
        a = yaw + 2 * math.pi * k / 4 + rr.uniform(-0.4, 0.4)
        q = p[3 if k % 2 else 4]
        bough(q - Vector((0, 0, 0.2)), Vector((math.cos(a), math.sin(a), 0.55)), h * rr.uniform(0.3, 0.42), r0 * 0.42, seed * 7 + k)
    if solid:
        solid_cyl(x, y, r0 * 1.25, z - 1, z + h * 0.6)


def gate_trees():
    """The way in: two old roots of the marsh, bowed over the path until their boughs have grown into one another."""
    for s, (x, y) in ((-1, (-55.4, -20.6)), (1, (-55.0, -38.4))):
        yy = -29.5
        p = [Vector((x, y, G - 0.8)), Vector((x - 0.7, y - s * -1.6, G + 3.8)), Vector((x + 0.3, y + s * -0.4 * -1, G + 8.2)), Vector((x + 0.9, y + (yy - y) * 0.42, G + 11.9)), Vector((x + 0.5, yy + s * -1.6 * -1 * 0.2, G + 13.2)), Vector((x - 0.4, yy - (y - yy) * 0.3, G + 12.6))]
        limb('kora', p, [1.35, 1.0, 0.82, 0.62, 0.42, 0.2], 7)
        for k, r in ((1, 1.15), (2, 0.95), (3, 0.72)):                 # a burl closes every elbow, moss over the lowest
            ellipsoid('kora', p[k], (r, r, r), (0.3 * k, 0.2, s * k), 6, 4)
            if k < 2:
                o = (p[k] * 2 - p[k - 1] - p[k + 1]).normalized()                # (the outside of the bend)
                blob('mech', p[k] + o * r * 0.4 + Vector((0, 0, 0.25 * r)), (r * 1.0, r * 1.0, r * 0.95), 610 + k + s, 14)
        rr = random.Random(5 + s)
        for k in range(5):
            a = 2 * math.pi * k / 5
            d = Vector((math.cos(a), math.sin(a), 0))
            limb('kora', [p[0] + Vector((0, 0, 2.6)), p[0] + d * 2.2 + Vector((0, 0, 1.2)), p[0] + d * 3.7 + Vector((0, 0, 0.25))], [0.75, 0.5, 0.2], 4)
        # boughs outward and up from the bend, with bottles; moss over the shoulders
        for k, (q, d, L) in enumerate(((p[2], Vector((-0.5, -s * -0.9, 0.8)), 4.6), (p[3], Vector((0.4, -s * -0.35, 1.0)), 4.2), (p[4], Vector((-0.6, 0.1 * s, 0.9)), 3.0))):
            bough(q, d, L, 0.42, 20 + k * 3 + s)
        for k, (q, ln) in enumerate(((p[3].lerp(p[4], 0.5), 2.4), (p[3].lerp(p[4], 0.15), 1.7), (p[2].lerp(p[3], 0.6), 1.9))):
            hull('porost', [q + Vector((0.3, 0, -0.2)), q + Vector((-0.3, 0.1, -0.2)), q + Vector((0, 0.3, -0.1)), q + Vector((0, 0, -0.4 - ln))])
        for k, (t, da, w) in enumerate(((0.35, 0.5, 0.95), (0.6, -0.1, 0.75), (0.82, 0.6, 0.6), (0.2, -0.7, 0.7))):      # shelves of fungus up the bark, toward the path's two ends
            q = p[0].lerp(p[1], 0.4 + t).lerp(p[2], max(0.0, t - 0.6) * 1.2)
            for face in ((0.35, 2.75) if k < 2 else (0.35,)):
                a = -s * math.pi / 2 * -1 * 0 + (math.pi - face if face > 1 else face) + da * 0.6
                d = Vector((math.cos(a), math.sin(a), 0))
                n = Vector((-d.y, d.x, 0))
                c = q + d * 1.0
                hull(('grzyb_f', 'grzyb_sw', 'grzyb2')[k % 3], [c + d * (w * 1.05 * math.cos(u)) + n * (w * math.sin(u)) + Vector((0, 0, h)) for u in (-1.4, -0.7, 0.0, 0.7, 1.4) for h in (0.0, 0.16)] + [c + Vector((0, 0, 0.32)), c - Vector((0, 0, 0.35))])
        solid_cyl(x - 0.2, y, 1.4, G - 1, G + 9)
        mush(x + 2.6, y - s * -1.9 * -1, G, 0.75, 'grzyb_sw', 31 + s)
        light((x + 2.6, y + s * 1.9, G + 2.4), 22, (0.4, 1.0, 0.85), 9)


def candle(x, y, z, s, seed, m='wosk'):
    rr = random.Random(seed)
    h = rr.uniform(0.5, 1.25) * s
    cyl(m, (x, y, z - 0.08), 0.24 * s, h + 0.08, 5, 0.2 * s)
    cyl('plomyk', (x, y, z + h - 0.02), 0.11 * s, 0.38 * s, 4, 0.0)


def candle_stump(x, y, seed, z=G, lit=True):
    """A cut stump, its top crowded with candles run into one another."""
    rr = random.Random(seed)
    h = rr.uniform(0.9, 1.6)
    cyl('pal', (x, y, z - 0.5), 0.95, h + 0.5, 8, 0.78)
    cyl('drewno_ciete', (x, y, z + h - 0.02), 0.72, 0.07, 8)
    hull('wosk', [(x + 0.45 * math.cos(t), y + 0.45 * math.sin(t), z + h + 0.06) for t in [math.pi * k / 3 for k in range(6)]] + [(x + 0.3 * math.cos(t), y + 0.3 * math.sin(t), z + h + 0.2) for t in [math.pi * k / 2 for k in range(4)]])
    for k in range(3):
        a = 2 * math.pi * k / 3 + seed
        candle(x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), z + h + 0.12, 1.0, seed * 5 + k)
    if lit:
        light((x, y, z + h + 1.6), 60, (1.0, 0.64, 0.32), 12)


FLAGS = []


def flag(c, r, rr, up=0.12, m=None, n=None):
    """A flat stone in the mud, its top `up` over the ground, its foot under it."""
    FLAGS.append((c[0], c[1], r))
    n = n or rr.randrange(5, 7)
    a0 = rr.uniform(0, 6.28)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rr.uniform(-0.16, 0.16)) / n
        q = r * rr.uniform(0.86, 1.08)
        pts += [(c[0] + q * 0.93 * math.cos(a), c[1] + q * 0.93 * math.sin(a), G + up), (c[0] + q * 1.06 * math.cos(a), c[1] + q * 1.06 * math.sin(a), G - 0.35)]
    hull(m or rr.choice(('kamien', 'kamien', 'kamien3', 'kamien4')), pts)


# ---------------------------------------------------------------- the failed experiments (odd, friendly, nobody hurt)
def rabbit_man(c, rot):
    """The man with a rabbit's head at his tea: sits on a toadstool in waistcoat and spectacles, a cup raised, waiting for
    somebody to turn him back."""
    S = 1.12
    M = mtx(c, (0, 0, rot)) @ Matrix.Scale(S, 4)

    def P(*p):
        return M @ Vector(p)

    def egg(m, p, s, r_=(0, 0, 0), nu=8, nv=5):
        E = M @ mtx(p, r_)
        pts = []
        for j in range(1, nv):
            th = math.pi * j / nv
            for i in range(nu):
                ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nu
                pts.append(E @ Vector((math.sin(th) * math.cos(ph) * s[0], math.sin(th) * math.sin(ph) * s[1], math.cos(th) * s[2])))
        hull(m, pts + [E @ Vector((0, 0, s[2])), E @ Vector((0, 0, -s[2]))])
    # the toadstool he sits on
    limb('grzyb2', [P(0, 0.1, -0.5), P(0.05, 0.1, 0.6), P(0, 0.1, 1.1)], [0.5 * S, 0.38 * S, 0.36 * S], 7)
    ring = lambda r, z, n=9, o=0.0: [P(r * math.cos(2 * math.pi * (k + o) / n), 0.1 + r * math.sin(2 * math.pi * (k + o) / n), z) for k in range(n)]
    hull('grzyb2', ring(0.95, 0.95) + ring(0.4, 0.75))
    hull('grzyb', ring(1.15, 0.9) + ring(1.1, 1.18, 9, 0.5) + ring(0.7, 1.48))
    for k in range(5):
        t = 2 * math.pi * k / 5 + 0.5
        blob('grzyb2', P(0.98 * math.cos(t), 0.1 + 0.98 * math.sin(t), 1.24), (0.2, 0.2, 0.12), 60 + k, 7)
    # legs: one crossed over the other
    for s, kn, ft in ((-1, (-0.42, -1.0, 1.62), (-0.42, -1.05, 0.12)), (1, (0.2, -1.15, 1.95), (-0.55, -1.75, 1.2))):
        limb('spodnie', [P(s * 0.3, 0.0, 1.62), P(*kn), P(*ft)], [0.34 * S, 0.29 * S, 0.21 * S], 7)
        f = Vector(ft)
        hull('drzwi', [P(f.x + dx, f.y + dy, f.z + dz) for dx, dy, dz in ((-0.2, 0.22, -0.12), (0.2, 0.22, -0.12), (-0.22, -0.62, -0.12), (0.22, -0.62, -0.12), (-0.16, 0.2, 0.25), (0.16, 0.2, 0.25), (-0.14, -0.5, 0.1), (0.14, -0.5, 0.1))])
    hull('latka', [P(0.0 + dx, -1.1 + dy, 2.26 + dz) for dx, dy, dz in ((-0.05, 0.3, -0.05), (0.3, 0.3, -0.02), (0.0, -0.1, -0.02), (0.35, -0.1, 0.0), (0.15, 0.1, 0.06))])
    # body: shirt, waistcoat with brass buttons, a bow tie
    hull('koszula', [P(s * x, y, z) for s in (-1, 1) for x, y, z in ((0.55, -0.3, 1.5), (0.55, 0.36, 1.5), (0.66, -0.34, 2.2), (0.66, 0.36, 2.2), (0.72, -0.2, 3.2), (0.72, 0.3, 3.2), (0.3, -0.2, 3.5), (0.3, 0.25, 3.5))])
    hull('kamizelka', [P(s * x, y, z) for s in (-1, 1) for x, y, z in ((0.6, -0.38, 1.45), (0.6, 0.4, 1.45), (0.7, -0.44, 2.2), (0.7, 0.42, 2.2), (0.55, -0.3, 3.15), (0.6, 0.36, 3.2))])
    hull('koszula', [P(s * x, -0.47 + e, z) for s in (-1, 1) for e in (0, 0.2) for x, z in ((0.05, 2.35), (0.3, 3.15))])
    for z in (1.7, 2.0, 2.3):
        blob('mosiadz', P(0.12, -0.46, z), (0.08, 0.06, 0.08), int(z * 10), 6)
    for s in (-1, 1):
        hull('wstega2', [P(0, -0.52, 3.3), P(0, -0.38, 3.3), P(s * 0.42, -0.5, 3.52), P(s * 0.42, -0.5, 3.1), P(s * 0.4, -0.38, 3.3)])
    # arms: the right lifts the cup, the left rests on the knee with a carrot
    limb('koszula', [P(0.74, 0.02, 3.05), P(1.12, -0.35, 2.35), P(0.72, -1.05, 2.85)], [0.27 * S, 0.24 * S, 0.19 * S], 6)
    limb('koszula', [P(-0.74, 0.02, 3.05), P(-1.1, -0.25, 2.2), P(-0.62, -0.95, 2.05)], [0.27 * S, 0.24 * S, 0.19 * S], 6)
    egg('krolik', (0.68, -1.18, 2.93), (0.2, 0.22, 0.2), nu=6, nv=3)
    egg('krolik', (-0.56, -1.05, 2.05), (0.2, 0.24, 0.18), nu=6, nv=3)
    cup(P(0.62, -1.42, 2.95), 0.75, rot)
    hull('dynia', [P(-0.75, -1.15, 2.2), P(-0.6, -1.3, 2.28), P(-0.62, -1.1, 2.4), P(-0.2, -1.65, 2.62)])
    for k in (-1, 0, 1):
        beam('ziola', P(-0.68, -1.12, 2.25), P(-1.0 + 0.1 * k, -0.85 + 0.12 * k, 2.35 + 0.12 * k), 0.09)
    # the head: big, tilted, cheeks and a pale muzzle, spectacles on the nose, one ear up and one bent
    H = (0.0, -0.1, 4.35)
    tilt = (0.08, 0.12, 0.0)
    E = mtx(H, tilt)

    def Q(*p):
        return tuple(E @ Vector(p))
    egg('krolik', Q(0, 0, 0), (0.84, 0.86, 0.88), tilt, 9, 5)
    for s in (-1, 1):
        egg('pysk', Q(s * 0.27, -0.72, -0.28), (0.34, 0.32, 0.28), tilt, 7, 4)
        egg('krolik', Q(s * 0.56, -0.38, -0.12), (0.4, 0.42, 0.42), tilt, 7, 4)
        egg('oko_k', Q(s * 0.4, -0.72, 0.24), (0.17, 0.13, 0.2), tilt, 6, 4)
        egg('pysk', Q(s * 0.4 - 0.05, -0.84, 0.31), (0.055, 0.04, 0.06), tilt, 5, 3)
        g = [Q(s * 0.41 + 0.3 * math.cos(t), -0.9, 0.22 + 0.3 * math.sin(t)) for t in [2 * math.pi * k / 8 for k in range(9)]]
        for a, b_ in zip(g, g[1:]):
            beam('mosiadz', M @ Vector(a), M @ Vector(b_), 0.07)
        beam('mosiadz', M @ Vector(Q(s * 0.7, -0.88, 0.25)), M @ Vector(Q(s * 0.85, -0.1, 0.35)), 0.06)
        for k in (-1, 0, 1):
            beam('pysk', M @ Vector(Q(s * 0.4, -0.95, -0.26)), M @ Vector(Q(s * 1.25, -0.85, -0.24 + 0.17 * k)), 0.035)
    beam('mosiadz', M @ Vector(Q(-0.12, -0.92, 0.25)), M @ Vector(Q(0.12, -0.92, 0.25)), 0.07)
    egg('nos', Q(0, -1.02, -0.1), (0.14, 0.1, 0.1), tilt, 6, 3)
    hull('kosc', [M @ Vector(Q(dx, -0.98 + dy, dz)) for dx in (-0.13, 0.13) for dy in (0, 0.12) for dz in (-0.7, -0.42)])
    egg('pysk', Q(0, -0.62, -0.58), (0.3, 0.26, 0.2), tilt, 6, 3)
    for s, path in ((-1, ((-0.32, 0.1, 0.6), (-0.5, 0.15, 1.6), (-0.6, 0.2, 2.6), (-0.52, 0.2, 3.15))), (1, ((0.32, 0.1, 0.6), (0.55, 0.1, 1.6), (1.15, -0.05, 2.05), (1.75, -0.25, 1.45)))):
        P0 = [M @ Vector(Q(*p)) for p in path]
        wide = [0.2, 0.36, 0.33, 0.08]
        fw = (M.to_3x3() @ E.to_3x3() @ Vector((0, -1, 0))).normalized()
        for m, k, o in (('krolik', 1.0, 0.0), ('ucho_in', 0.6, 0.12)):
            for (a, b_), (w0, w1) in zip(zip(P0, P0[1:]), zip(wide, wide[1:])):
                sd = (b_ - a).cross(fw).normalized()
                hull(m, [q + sd * w * k * e * S + fw * o for q, w in ((a, w0), (b_, w1)) for e in (-1, 1)] + [q + sd * w * k * e * S * 0.6 + fw * (o + (0.05 if o else -0.16)) for q, w in ((a, w0), (b_, w1)) for e in (-1, 1)])


def cup(c, s, rot=0.0, tea='eliksir_b'):
    x, y, z = c
    cyl('porcelana', (x, y, z), 0.2 * s, 0.42 * s, 7, 0.34 * s)
    cyl(tea, (x, y, z + 0.38 * s), 0.29 * s, 0.05 * s, 7)
    for a, b_ in (((0.3, 0.34), (0.55, 0.3)), ((0.55, 0.3), (0.5, 0.12)), ((0.5, 0.12), (0.24, 0.1))):
        beam('porcelana', (x + a[0] * s * math.cos(rot), y + a[0] * s * math.sin(rot), z + a[1] * s), (x + b_[0] * s * math.cos(rot), y + b_[0] * s * math.sin(rot), z + b_[1] * s), 0.08 * s)


def tea_table(x, y, rot):
    """The tea table: a sawn trunk under a patched cloth, teapot, a second cup, a plate of carrots, a candle."""
    z = ISLE
    cyl('pal', (x, y, z - 0.5), 0.8, 2.2, 8, 0.7)
    cyl('deski3', (x, y, z + 1.7), 1.55, 0.22, 10)
    hull('obrus', [(x + r * math.cos(t), y + r * math.sin(t), z + h) for r, h in ((1.62, 1.75), (1.6, 1.98)) for t in [2 * math.pi * k / 10 for k in range(10)]])
    for k in range(5):
        t = 2 * math.pi * (k * 2 + 0.5) / 10
        t0, t1 = t - 0.31, t + 0.31
        hull('obrus' if k % 2 else 'wstega2', [(x + r * math.cos(q), y + r * math.sin(q), z + h) for q, r, h in ((t0, 1.64, 1.94), (t1, 1.64, 1.94), (t0, 1.5, 1.94), (t1, 1.5, 1.94), (t, 1.72, 0.95), (t, 1.6, 0.95))])
    zz = z + 1.98
    teapot((x - 0.35, y + 0.35, zz), 0.62, rot + 2.4)
    cup((x + 0.75, y + 0.3, zz), 0.7, rot)
    cyl('porcelana', (x + 0.2, y - 0.75, zz), 0.45, 0.1, 8, 0.52)
    for k in range(3):
        hull('dynia', [(x - 0.1 + 0.2 * k, y - 0.55, zz + 0.12), (x + 0.02 + 0.2 * k, y - 0.55, zz + 0.12), (x - 0.04 + 0.2 * k, y - 0.55, zz + 0.26), (x + 0.02 + 0.17 * k, y - 1.12, zz + 0.14)])
        cyl('ziola', (x - 0.04 + 0.2 * k, y - 0.55, zz + 0.12), 0.06, 0.32, 4, 0.12, (-0.9, 0, 0))
    candle(x - 0.95, y - 0.55, zz, 0.75, 4)
    light((x, y - 0.6, zz + 1.5), 45, (1.0, 0.7, 0.4), 9)
    solid_cyl(x, y, 1.6, z - 1, z + 2.0)


def teapot(c, s, rot, m='porcelana', band='wstega2'):
    M = mtx(c, (0, 0, rot)) @ Matrix.Scale(s, 4)
    ring = lambda r, z, n=9: [M @ Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
    hull(m, ring(0.55, 0.0) + ring(0.95, 0.5) + ring(0.9, 0.9) + ring(0.5, 1.25))
    hull(band, ring(0.98, 0.5) + ring(0.96, 0.72))
    hull(m, ring(0.52, 1.24) + ring(0.3, 1.45))
    hull(band, ring(0.12, 1.42, 6) + ring(0.17, 1.6, 6) + ring(0.06, 1.72, 6))
    for a, b_, r0, r1 in (((0.8, 0, 0.5), (1.25, 0, 0.75), 0.2, 0.15), ((1.25, 0, 0.75), (1.55, 0, 1.25), 0.15, 0.11)):
        pole(m, M @ Vector(a), M @ Vector(b_), r0 * s, 6, r1 * s)
    h = [(-0.8, 1.0), (-1.25, 1.05), (-1.4, 0.7), (-1.2, 0.35), (-0.88, 0.4)]
    for a, b_ in zip(h, h[1:]):
        beam(m, M @ Vector((a[0], 0, a[1])), M @ Vector((b_[0], 0, b_[1])), 0.16 * s)


def teapot_snail(x, y, rot, s=1.0):
    """The second experiment: a snail the size of a dog whose house has turned into a teapot."""
    M = mtx((x, y, G), (0, 0, rot)) @ Matrix.Scale(s, 4)
    P = lambda *p: M @ Vector(p)
    body = [(-2.6, 0.12, 0.1), (-1.5, 0.42, 0.55), (0.0, 0.5, 0.75), (1.3, 0.42, 0.7), (2.0, 0.4, 1.2), (2.35, 0.42, 1.95)]
    for a, b_ in zip(body, body[1:]):
        hull('slimak', [P(q[0], e * q[1] * k, z) for q in (a, b_) for e in (-1, 1) for k, z in ((1.35, -0.12), (1.0, q[2]), (0.5, q[2] + 0.12))])
    hull('slimak', [P(2.4 + 0.5 * math.cos(t) * math.cos(u), 0.46 * math.sin(t) * math.cos(u), 2.05 + 0.42 * math.sin(u)) for t in [math.pi * k / 4 for k in range(8)] for u in (-0.7, 0.0, 0.7)])
    for e in (-1, 1):
        limb('slimak', [P(2.5, e * 0.22, 2.3), P(2.65, e * 0.42, 3.0), P(2.85, e * 0.5, 3.35)], [0.11 * s, 0.08 * s, 0.07 * s], 5)
        ellipsoid('pysk', P(2.87, e * 0.5, 3.45), (0.19 * s,) * 3, (0, 0, 0), 6, 4)
        ellipsoid('oko_k', P(2.99, e * 0.52, 3.48), (0.1 * s,) * 3, (0, 0, 0), 5, 3)
        beam('slimak', P(2.8, e * 0.14, 1.85), P(3.12, e * 0.24, 1.68), 0.1 * s)
    teapot(P(-0.35, 0, 0.62), 1.65 * s, rot)
    light(tuple(P(0, 0, 4)), 18, (0.8, 0.9, 1.0), 6)
    solid_cyl(P(-0.3, 0, 0).x, P(-0.3, 0, 0).y, 1.7 * s, G - 1, G + 3.0 * s)


def moth_toad(x, y, rot, s=1.0):
    """The third: a fat toad with a moth's wings, too heavy to fly, on its flat stone."""
    flag((x, y), 2.5 * s, random.Random(4), 0.5, 'kamien')
    M = mtx((x, y, G + 0.5), (0, 0, rot)) @ Matrix.Scale(s, 4)
    P = lambda *p: M @ Vector(p)

    def egg(m, p, q, nu=9, nv=5):
        pts = []
        for j in range(1, nv):
            th = math.pi * j / nv
            for i in range(nu):
                ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nu
                pts.append(P(p[0] + math.sin(th) * math.cos(ph) * q[0], p[1] + math.sin(th) * math.sin(ph) * q[1], max(-0.02, p[2] + math.cos(th) * q[2])))
        hull(m, pts + [P(p[0], p[1], p[2] + q[2])])
    egg('ropucha', (0, 0.1, 0.95), (1.45, 1.6, 1.05))
    egg('pysk_r', (0, -0.35, 0.72), (1.2, 1.35, 0.72))
    egg('ropucha', (0, -0.95, 1.5), (1.15, 0.85, 0.72))
    beam('oko_k', P(-0.85, -1.52, 1.32), P(0.0, -1.83, 1.22), 0.07)
    beam('oko_k', P(0.0, -1.83, 1.22), P(0.85, -1.52, 1.32), 0.07)
    for e in (-1, 1):
        egg('ropucha', (e * 0.62, -1.05, 2.1), (0.38, 0.38, 0.38), 7, 4)
        egg('oczy', (e * 0.66, -1.28, 2.16), (0.24, 0.2, 0.24), 6, 4)
        hull('oko_k', [P(e * 0.67 + dx, -1.5, 2.16 + dz) for dx, dz in ((-0.14, 0), (0.14, 0), (0, 0.06), (0, -0.06))] + [P(e * 0.67, -1.44, 2.16)])
        limb('ropucha', [P(e * 1.05, -0.65, 0.95), P(e * 1.5, -1.15, 0.5), P(e * 1.35, -1.5, 0.08)], [0.34 * s, 0.26 * s, 0.2 * s], 6)
        limb('ropucha', [P(e * 1.0, 0.8, 0.6), P(e * 1.75, 0.35, 0.95), P(e * 1.75, 0.9, 0.12)], [0.5 * s, 0.42 * s, 0.2 * s], 6)
        # wings: two on each side, veined, an eye-less moth's pattern of bands
        for (root, tips, m, m2) in (((e * 0.3, 0.35, 1.75), ((e * 1.0, 0.2, 3.9), (e * 3.0, 0.7, 4.2), (e * 3.2, 1.0, 2.9), (e * 1.6, 0.85, 1.9)), 'skrzydlo', 'skrzydlo2'),
                                    ((e * 0.3, 0.8, 1.65), ((e * 1.7, 1.1, 2.0), (e * 2.6, 1.5, 1.6), (e * 2.0, 1.7, 0.75), (e * 0.8, 1.35, 1.0)), 'skrzydlo2', 'skrzydlo')):
            c = Vector(root)
            T = [Vector(t) for t in tips]
            n = (T[1] - c).cross(T[2] - c).normalized() * 0.05
            hull(m, [P(*(v + n * k)) for v in [c] + T for k in (-1, 1)])
            for t in T[1:3]:
                a, b_ = c.lerp(t, 0.62), c.lerp(t, 0.86)
                sd = (T[2] - T[1]).normalized() * 0.24
                for k in (-1, 1):
                    hull(m2, [P(*(q + sd * w + n * k * f)) for q, w in ((a, -0.5), (a, 0.5), (b_, -1), (b_, 1)) for f in (0.6, 1.6)])
    for k in range(5):
        t = k * 1.3
        blob('ziola2', P(0.75 * math.cos(t), 0.7 + 0.55 * math.sin(t), 1.72), (0.18 * s, 0.18 * s, 0.12 * s), 80 + k, 7)
    solid_cyl(x, y, 1.9 * s, G - 1, G + 3.4 * s)


def specimen(x, y, rot):
    """The great flask: brass bands, a stand of roots, in the glowing brew an axolotl that has grown antlers."""
    M = mtx((x, y, G), (0, 0, rot))
    P = lambda *p: M @ Vector(p)
    ring = lambda r, z, n=10, o=0.0: [P(r * math.cos(2 * math.pi * (k + o) / n), r * math.sin(2 * math.pi * (k + o) / n), z) for k in range(n)]
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        limb('kora', [P(1.1 * math.cos(a), 1.1 * math.sin(a), 1.6), P(1.9 * math.cos(a), 1.9 * math.sin(a), 1.2), P(2.3 * math.cos(a), 2.3 * math.sin(a), -0.3)], [0.42, 0.38, 0.3], 4)
    hull('belki', ring(1.75, 1.35) + ring(1.9, 1.75))
    hull('szklo', ring(1.5, 1.72) + ring(2.05, 2.7) + ring(2.05, 4.9) + ring(1.35, 6.1) + ring(0.85, 6.4))
    hull('plyn', ring(1.42, 1.78) + ring(1.75, 2.2))
    hull('plyn', ring(1.92, 4.8) + ring(1.92, 4.92))
    for bx, by, bz, q in ((0.9, 0.5, 4.2, 0.2), (-1.0, 0.3, 3.5, 0.16), (1.05, -0.3, 2.9, 0.13), (-0.8, -0.5, 2.6, 0.12)):
        blob('plyn', P(bx, by, bz), (q, q, q), int(bz * 10), 6)
    for z, r in ((2.3, 1.95), (5.05, 2.1)):
        for k in range(10):
            a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
            beam('mosiadz', P(r * math.cos(a0), r * math.sin(a0), z), P(r * math.cos(a1), r * math.sin(a1), z), 0.16, 0.26)
    hull('mosiadz', ring(0.95, 6.3) + ring(0.95, 6.65))
    hull('drzwi', ring(0.72, 6.6) + ring(0.85, 7.3))
    # the creature: a curled pale body, gill feathers, a smile, small antlers
    w = [(-0.9, 0.5, 2.7), (-0.2, 0.75, 2.85), (0.55, 0.45, 3.2), (0.6, -0.2, 3.6), (0.1, -0.6, 3.85)]
    rs = [0.1, 0.24, 0.36, 0.42, 0.4]
    limb('aksolotl', [P(*p) for p in w], rs, 8)
    ellipsoid('aksolotl', P(-0.1, -0.72, 3.95), (0.72, 0.58, 0.46), (0, 0, rot), 9, 5)
    for e in (-1, 1):
        ellipsoid('oko_k', P(-0.1 + e * 0.42, -1.18, 4.05), (0.1, 0.08, 0.12), (0, 0, rot), 5, 3)
        for k in (-1, 0, 1):
            limb('nos', [P(-0.1 + e * 0.6, -0.55, 4.0 + 0.12 * k), P(-0.1 + e * 1.15, -0.4, 4.15 + 0.32 * k)], [0.1, 0.04], 4)
        limb('kosc', [P(-0.1 + e * 0.25, -0.65, 4.3), P(-0.1 + e * 0.5, -0.6, 4.7), P(-0.1 + e * 0.42, -0.6, 5.0)], [0.08, 0.06, 0.03], 4)
        limb('kosc', [P(-0.1 + e * 0.5, -0.6, 4.7), P(-0.1 + e * 0.8, -0.65, 4.85)], [0.05, 0.03], 4)
        limb('aksolotl', [P(0.45 + e * 0.1, -0.1 * e - 0.1, 3.4), P(0.2 + e * 0.55, -0.55, 3.1)], [0.12, 0.07], 5)
    beam('oko_k', P(-0.3, -1.29, 3.86), P(0.1, -1.29, 3.86), 0.04)
    light((x, y, G + 4.2), 120, (0.45, 1.0, 0.9), 14)
    solid_cyl(x, y, 2.2, G - 1, G + 7.2)


def walking_pumpkin(x, y, rot, s=1.0):
    """The fourth: a pumpkin on a crab's legs, taking a walk."""
    M = mtx((x, y, G), (0, 0, rot)) @ Matrix.Scale(s, 4)
    P = lambda *p: M @ Vector(p)
    for k in range(8):                                # ribs
        a = 2 * math.pi * k / 8
        c = Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 1.75))
        hull('dynia' if k % 2 else 'dynia2', [P(*(c + Vector((0.95 * math.cos(t) * math.cos(u), 0.95 * math.sin(t) * math.cos(u), 0.95 * math.sin(u))))) for t in [a - 1.0, a - 0.35, a + 0.35, a + 1.0] for u in (-1.1, -0.45, 0.45, 1.1)] + [P(0, 0, 0.95), P(0, 0, 2.6)])
    limb('ziola', [P(0, 0, 2.5), P(0.1, 0.1, 3.05), P(0.45, 0.2, 3.3)], [0.24 * s, 0.16 * s, 0.12 * s], 6)
    for e in (-1, 1):
        for k in range(3):
            yy = -0.8 + 0.8 * k
            limb('ropucha2', [P(e * 1.2, yy * 0.8, 1.25), P(e * 2.15, yy * 1.3, 1.85), P(e * 2.55, yy * 1.6, 0.9), P(e * 2.7, yy * 1.75, -0.08)], [0.2 * s, 0.17 * s, 0.13 * s, 0.05 * s], 4)
        ellipsoid('pysk', P(e * 0.45, -1.42, 2.1), (0.24 * s,) * 3, (0, 0, 0), 6, 4)
        ellipsoid('oko_k', P(e * 0.45, -1.62, 2.12), (0.12 * s,) * 3, (0, 0, 0), 5, 3)
    m = [(-0.7, 1.55), (-0.3, 1.3), (0.15, 1.28), (0.65, 1.5)]
    for a, b_ in zip(m, m[1:]):
        beam('oko_k', P(a[0], -1.47, a[1]), P(b_[0], -1.47, b_[1]), 0.1 * s)
    solid_cyl(x, y, 1.6 * s, G - 1, G + 2.7 * s)


def pumpkin(x, y, s, seed, G=G):
    rr = random.Random(seed)
    for k in range(6):
        a = 2 * math.pi * k / 6
        ellipsoid('dynia' if k % 2 else 'dynia2', (x + 0.42 * s * math.cos(a), y + 0.42 * s * math.sin(a), G + 0.55 * s), (0.62 * s, 0.62 * s, 0.68 * s), (0, 0, a), 6, 4)
    pole('ziola', (x, y, G + 1.1 * s), (x + rr.uniform(-0.2, 0.2), y + 0.15, G + 1.55 * s), 0.12 * s, 5, 0.09 * s)


# ---------------------------------------------------------------- the yard's furniture
def vial_shelf(x, y, rot):
    """The great shelf: four crooked boards of glowing vials under a small shingled roof, books and a skull among them."""
    M = mtx((x, y, G), (0, 0, rot))
    P = lambda *p: M @ Vector(p)
    rr = random.Random(19)
    W_, H = 4.9, 8.4
    posts = [(-W_, -0.75, 0.25), (W_, -0.75, -0.1), (-W_, 0.85, 0.25), (W_, 0.85, -0.1)]
    for px, py, l in posts:
        beam('belki', P(px, py, -0.8), P(px + l, py, H), 0.5, 0.5)
    for k in range(10):                               # the back
        xa = -W_ + 2 * W_ * k / 10
        hull(('deski2', 'deski', 'deski2')[k % 3], [P(xa + dx + 0.02 * z, 0.75 + dy, z) for dx in (0.04, 0.94) for dy in (0, 0.18) for z in (0.3, H - 0.4 + rr.uniform(-0.2, 0.2))])
    # a dark sheet inside the planks' thickness closes the gaps between them, seen from either side
    hull('ciemno', [P(x_ + 0.02 * z, y_, z) for x_ in (-W_ + 0.1, W_ - 0.1) for y_ in (0.81, 0.87) for z in (0.34, H - 0.5)])
    for i, z in enumerate((1.2, 3.1, 4.9, 6.6)):
        t = (0.12, -0.1, 0.14, -0.06)[i]
        beam('deski3', P(-W_ - 0.2, -0.05, z - t), P(W_ + 0.2, -0.05, z + t), 0.24, 1.75)
        u = -W_ + 0.75
        while u < W_ - 0.6:
            zz = z + t * u / W_ + 0.12
            if rr.random() < 0.13:
                hull('latka', [P(u + dx, -0.4 + dy, zz + dz) for dx in (-0.45, 0.45) for dy in (-0.35, 0.4) for dz in (0, 0.24)])
                hull('kamizelka', [P(u + dx, -0.35 + dy, zz + dz) for dx in (-0.4, 0.42) for dy in (-0.35, 0.35) for dz in (0.24, 0.46)])
            else:
                q = P(u, -0.35 + rr.uniform(-0.2, 0.25), zz)
                vial((q.x, q.y, q.z), ELIX[rr.randrange(5)], rr.randrange(3), rr, 1.75)
            u += rr.uniform(1.0, 1.4)
        light(tuple(P(-2.4 + 1.6 * i, -2.2, z + 1.0)), 26, ((0.5, 1.0, 0.6), (0.85, 0.6, 1.0), (0.5, 0.9, 1.0), (1.0, 0.75, 0.5))[i], 9)
    for s in (-1, 1):                                 # the roof: two shingled slopes, sagging
        for j in range(3):
            for i in range(6):
                xa, xb = -W_ - 1.0 + (2 * W_ + 2) * i / 6 + 0.03, -W_ - 1.0 + (2 * W_ + 2) * (i + 1) / 6 - 0.03
                y0, y1 = s * (0.05 + 0.72 * j), s * (0.05 + 0.72 * (j + 1) + 0.12)
                f = lambda yy, xx: H + 1.75 - abs(yy) * 0.95 - 0.35 * (1 - (xx / (W_ + 1)) ** 2) + 0.025 * xx
                hull(('hat', 'hat2', 'hat3')[(i + j * 2) % 3], [P(xx, yy, f(yy, xx) + d) for xx in (xa, xb) for yy, d in ((y0, 0.0), (y0, 0.14), (y1, 0.0), (y1, 0.3))])
    pole('belki', P(-W_ - 1.2, 0, H + 1.72), P(W_ + 1.2, 0, H + 1.85), 0.26, 6)
    for px in (-W_, W_):
        beam('belki', P(px + 0.1, -0.9, H - 0.1), P(px + 0.1, 0, H + 1.5), 0.3)
        beam('belki', P(px + 0.1, 0.95, H - 0.1), P(px + 0.1, 0, H + 1.5), 0.3)
    for k in range(3):
        yy = -1.35 + 0.55 * (k % 2)
        xx = -3.4 + 3.2 * k
        blob('mech', P(xx, yy, H + 1.75 - abs(yy) * 0.95 - 0.35 * (1 - (xx / (W_ + 1)) ** 2) + 0.025 * xx + 0.24), (0.9, 0.7, 0.2), 440 + k, 9, 0.0, (0.76, 0, rot))
    solid_box((x, y, rot), (-W_ - 0.4, W_ + 0.4), (-1.1, 1.1), (G - 1, G + H))


def bench(x, y, rot):
    """The work bench: grimoire, scales, mortar, a still dripping into a flask, herbs drying on the rail over it."""
    M = mtx((x, y, G), (0, 0, rot))
    P = lambda *p: M @ Vector(p)
    for k in range(3):
        beam('deski3' if k % 2 else 'deski', P(-4.2, -0.85 + 0.72 * k, 2.55), P(4.2, -0.85 + 0.72 * k, 2.62), 0.26, 0.68)
    for px in (-3.6, 3.6):
        for py in (-0.8, 0.65):
            beam('belki', P(px, py, -0.7), P(px * 0.97, py, 2.5), 0.4)
        beam('belki', P(px * 0.99, -0.8, 1.0), P(px * 0.99, 0.65, 1.0), 0.26)
    beam('deski2', P(-3.6, 0.3, 1.0), P(3.6, 0.3, 1.0), 0.18, 1.1)
    z = 2.75
    # the open book on a slanted rest, its pages covered with the witches' signs
    B = M @ mtx((-0.2, -0.35, z + 0.5), (0.75, 0, 0))
    hull('latka', [B @ Vector((dx, dy, dz)) for dx in (-1.05, 1.05) for dy in (-0.75, 0.75) for dz in (-0.12, 0)])
    for e in (-1, 1):
        hull('papier', [B @ Vector((e * dx, dy, dz)) for dx, dz in ((0.03, 0.05), (0.5, 0.2), (0.97, 0.1), (0.97, 0.0), (0.03, 0.0)) for dy in (-0.66, 0.66)])
        sign('atrament', B @ mtx((e * 0.52, 0, 0.225), (-math.pi / 2, 0, 0)), 1 if e < 0 else 3, 0.4, 0.0, 0.2)
    hull('belki', [B @ Vector((dx, dy, dz)) for dx in (-0.8, 0.8) for dy, dz in ((0.6, -0.12), (0.6, -1.0), (-0.6, -0.12), (-0.6, -0.35))])
    # the still: a copper belly over a small flame, its beak in a flask
    c = P(2.5, -0.1, z)
    cyl('kamien2', c, 0.55, 0.25, 8)
    cyl('plomien', (c.x, c.y, c.z + 0.2), 0.3, 0.5, 5, 0.0)
    for k in range(3):
        a = 2.1 * k
        beam('metal', (c.x + 0.6 * math.cos(a), c.y + 0.6 * math.sin(a), c.z), (c.x + 0.45 * math.cos(a), c.y + 0.45 * math.sin(a), c.z + 0.85), 0.09)
    ellipsoid('miedz', (c.x, c.y, c.z + 1.25), (0.68, 0.68, 0.6), (0, 0, 0), 9, 5)
    limb('miedz', [(c.x, c.y, c.z + 1.6), (c.x, c.y, c.z + 2.3), tuple(P(1.9, -0.1, z + 2.45)), tuple(P(1.15, -0.1, z + 1.05))], [0.26, 0.17, 0.12, 0.07], 6)
    q = P(1.1, -0.1, z)
    vial(tuple(q), 'eliksir_z', 0, None, 1.35)
    # scales, a mortar, jars, a candle
    s0 = P(-2.1, -0.1, z)
    cyl('mosiadz', s0, 0.4, 0.14, 8)
    pole('mosiadz', s0, s0 + Vector((0, 0, 1.55)), 0.07, 5)
    l, r_ = P(-2.95, -0.1, z + 1.35), P(-1.25, -0.1, z + 1.65)
    beam('mosiadz', l, r_, 0.1)
    for e in (l, r_):
        for k in range(3):
            a = 2.1 * k
            beam('mosiadz', e, e + Vector((0.32 * math.cos(a), 0.32 * math.sin(a), -0.72)), 0.035)
        cyl('mosiadz', e + Vector((0, 0, -0.84)), 0.2, 0.14, 8, 0.38)
    m0 = P(-3.5, -0.3, z)
    cyl('kamien2', m0, 0.3, 0.6, 7, 0.45)
    pole('kosc', m0 + Vector((0, 0, 0.3)), m0 + Vector((0.4, 0.1, 1.15)), 0.1, 5, 0.14)
    for k, u in enumerate((3.55, 3.95)):
        w = P(u, 0.2 - 0.6 * k, z)
        vial(tuple(w), ELIX[1 + k], 2, None, 1.3)
    w = P(-1.55, 0.62, z)
    candle(w.x, w.y, w.z, 1.0, 9)
    light(tuple(P(-0.5, -1.0, z + 2.0)), 45, (1.0, 0.66, 0.36), 10)
    # the drying rail: two posts behind the bench, a sagging pole laid in their forks, bundles tied to it
    for e in (-1, 1):
        limb('pal', [P(e * 4.4, 1.3, -0.8), P(e * 4.55, 1.3, 3.5), P(e * 4.35, 1.3, 7.0)], [0.3, 0.26, 0.2], 6)
        limb('pal', [P(e * 4.42, 1.3, 6.2), P(e * 4.95, 1.3, 7.2)], [0.18, 0.12], 5)
    pts = [P(-5.0, 1.3, 6.75), P(-1.8, 1.25, 6.45), P(1.8, 1.25, 6.45), P(5.0, 1.3, 6.75)]
    limb('pal', pts, [0.16, 0.17, 0.17, 0.14], 5)
    for k in range(8):
        u = -3.7 + 1.05 * k
        zz = 6.45 + 0.09 * max(0, abs(u) - 1.8)
        c = P(u, 1.26, zz)
        m = ('ziola', 'lawenda', 'ziola2', 'paproc')[k % 4]
        ln = (1.5, 1.9, 1.3)[k % 3]
        cyl(m, (c.x, c.y, c.z - ln), 0.5, ln - 0.15, 6, 0.1)
        cyl('sznur', (c.x, c.y, c.z - 0.45), 0.16, 0.6, 6)
    solid_box((x, y, rot), (-4.4, 4.4), (-1.3, 1.6), (G - 1, G + 3.0))


def stone_ring():
    """The witches' ring round the Elite's place: leaning stones with their made-up signs facing in, candle stumps between
    them, a trodden circle of slabs with the signs again and a wandering line that ties them together."""
    cx, cy, _ = ELITE
    rr = random.Random(23)
    # (angle, height, half width): open to the hut and the plaza (180) and to the shore behind
    stones = [(30, 7.4, 1.75), (64, 9.8, 2.05), (100, 7.0, 1.7), (136, 8.6, 1.85), (222, 7.2, 1.7), (258, 9.6, 2.05), (306, 7.4, 1.75), (336, 8.8, 1.9)]
    ties = []
    for k, (a, h, w) in enumerate(stones):
        x, y = on(ELITE, a, 15.6)
        M = mtx((x, y, G), (0, 0, math.radians(a - 90)))          # local -y looks to the middle
        M = M @ Euler((rr.uniform(-0.12, 0.05), rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12)), 'XYZ').to_matrix().to_4x4()
        d = 0.62
        t0, t1 = rr.uniform(0.75, 1.0), rr.uniform(0.75, 1.0)
        hull(('kamien', 'kamien4', 'kamien3')[k % 3], [M @ Vector(p) for p in (
            (-w * 1.12, -d, -1.6), (w * 1.12, -d, -1.6), (-w * 1.12, d * 1.3, -1.6), (w * 1.12, d * 1.3, -1.6),
            (-w, -d, h * 0.7 * t0), (w, -d, h * 0.7 * t1), (-w * 0.9, d, h * 0.68 * t0), (w * 0.9, d, h * 0.68 * t1),
            (-w * 0.45, -d, h * (0.93 + 0.07 * (k % 2))), (w * 0.4, -d, h * (1.0 - 0.07 * (k % 2))), (-w * 0.3, d * 0.7, h * 0.95), (w * 0.3, d * 0.7, h * 0.97))])
        sign('runa', M @ mtx((0, 0, h * 0.55), (0, 0, 0)), k if k < 7 else 3, 1.2, -d - 0.04, 0.16)
        ties.append([M @ Vector((e * (w * 0.93 + 0.06), -0.1, h * 0.66)) for e in (-1, 1)])
        hull('mech', [M @ Vector(p) for p in ((-w * 0.95, -d - 0.08, h * 0.66 * t0), (-w * 0.98, d, h * 0.6 * t0), (-w * 0.5, -d - 0.06, h * 0.9), (-w * 0.3, d * 0.8, h * 0.98), (w * 0.05, 0, h * 1.02), (-w * 0.45, 0, h * 1.0), (-w * 0.9, 0.1, h * 0.78 * t0))])
        light(tuple(M @ Vector((0, -2.2, h * 0.55))), 34, (0.75, 0.5, 1.0), 10)
        solid_box((x, y, math.radians(a - 90)), (-w * 1.1, w * 1.1), (-0.85, 0.95), (G - 1, G + h))
        if k % 2 == 0:
            mush(*on(ELITE, a + 7, 15.9), G, 0.62, 'grzyb_sw', 50 + k)
        else:
            fern(*on(ELITE, a - 8, 16.3), G, 0.72, 60 + k, n=3)
    for i in range(len(stones)):                      # a cord from shoulder to shoulder, but over the two ways in
        if i in (3, 7):
            continue
        a, b_ = ties[i][0], ties[i + 1][1]
        if (a - b_).length > (ties[i][1] - ties[i + 1][0]).length:
            a, b_ = ties[i][1], ties[i + 1][0]
        pts = [a.lerp(b_, t / 5) - Vector((0, 0, 1.5 * (1 - (2 * t / 5 - 1) ** 2))) for t in range(6)]
        limb('sznur', pts, [0.09] * 6, 3)
        for t in range(1, 5):
            q, n = pts[t], (b_ - a).normalized() * 0.32
            o = Vector((n.y, -n.x, 0)) * 0.35
            hull(('lawenda', 'eliksir_z', 'porost', 'eliksir_f')[(t + i) % 4], [q + n * 0.5, q - n * 0.5, q + n - Vector((0, 0, 0.55)) + o, q - n - Vector((0, 0, 0.55)) + o, q - Vector((0, 0, 1.35))])
    for k, a in enumerate((47, 118, 240, 283)):
        x, y = on(ELITE, a, 15.0)
        candle_stump(x, y, 11 + k)
        solid_cyl(x, y, 0.9, G - 1, G + 1.6)
    # the circle of slabs: every fourth one carries a sign
    n = 28
    for k in range(n):
        a = 360 * k / n
        r = 11.4 + 0.25 * math.sin(k * 2.1)
        x, y = on(ELITE, a, r)
        if k % 4 == 2:
            flag((x, y), 1.45, rr, 0.17, 'kamien4', 7)
            M = Matrix.Translation((x, y, G + 0.2)) @ Euler((0, 0, math.radians(a - 90))).to_matrix().to_4x4() @ Euler((-math.pi / 2, 0, 0)).to_matrix().to_4x4()
            sign('runa', M, k // 4, 0.78, 0.0, 0.19)
        else:
            flag((x, y), rr.uniform(0.85, 1.15), rr, 0.12)
    # the middle: a snail's line of small stones winding out from a round slab with the snail's own sign
    flag((cx, cy), 2.1, rr, 0.17, 'kamien4', 8)
    sign('runa', Matrix.Translation((cx, cy, G + 0.2)) @ Euler((-math.pi / 2, 0, 0)).to_matrix().to_4x4(), 1, 1.25, 0.0, 0.17)
    for k in range(17):
        a = 40 + k * 27
        x, y = on(ELITE, a, 3.3 + k * 0.38)
        flag((x, y), rr.uniform(0.5, 0.78), rr, 0.1)


def plaza_floor():
    """The witches' floor: stepping stones from the gate of roots to the hut, a broken circle round the middle, puddles of
    spilt brew that still glow, stones and moss along its rim."""
    rr = random.Random(29)
    cx, cy, R0 = PLAZA
    way = [Vector(p) for p in ((-58.5, -30.2), (-50.0, -28.6), (-42.0, -26.0), (-33.8, -25.7), (-26.0, -25.0), (-18.0, -22.0), (-11.5, -19.5))]
    L = 0.0
    for a, b_ in zip(way, way[1:]):
        d = (b_ - a).normalized()
        n = Vector((-d.y, d.x))
        k = int((b_ - a).length / 1.9)
        for i in range(k):
            q = a.lerp(b_, i / k)
            if (q - Vector((cx, cy))).length < 3.4:
                continue
            for s in (-1, 1):
                p = q + n * (s * 1.0 + rr.uniform(-0.25, 0.25)) + d * 0.45 * s
                flag((p.x, p.y), rr.uniform(0.75, 1.02), rr, 0.12)
        L += (b_ - a).length
    flag((cx, cy), 2.3, rr, 0.17, 'kamien4', 8)
    sign('runa', Matrix.Translation((cx, cy, G + 0.2)) @ Euler((-math.pi / 2, 0, 0.4)).to_matrix().to_4x4(), 3, 1.4, 0.0, 0.17)
    for k in range(20):
        a = 360 * k / 20 + 4
        if k in (0, 9, 10, 19, 13):
            continue
        flag(on(PLAZA, a, 9.6 + rr.uniform(-0.25, 0.25)), rr.uniform(0.8, 1.15), rr, 0.12)
    for x, y, r, m in ((-31.0, -11.5, 1.5, 'eliksir_z'), (-36.5, -13.0, 0.9, 'eliksir_f'), (-24.0, -35.5, 1.2, 'eliksir_n'), (-10.2, -15.8, 1.1, 'wywar')):
        pts = []
        for i in range(9):
            a = 2 * math.pi * i / 9
            q = r * (1 + 0.22 * math.sin(2 * a + x) + 0.12 * math.sin(3 * a))
            pts += [(x + q * math.cos(a), y + 0.8 * q * math.sin(a), G + 0.07), (x + q * 0.9 * math.cos(a), y + 0.72 * q * math.sin(a), G + 0.12), (x + q * math.cos(a), y + 0.8 * q * math.sin(a), G - 0.3)]
        hull(m, pts)
    # the middle plain between the slabs: chalk drawings (made-up: the trade's signs, dashes and a curl leading from one to the
    # next), old stains of spilt brews, leaves blown in from the marsh; each on its own height, all without collision
    chalk = lambda x, y, yaw, h=0.06: Matrix.Translation((x, y, G + h)) @ Euler((0, 0, yaw)).to_matrix().to_4x4() @ Euler((-math.pi / 2, 0, 0)).to_matrix().to_4x4()
    for a, r, k, s, yaw in ((112, 6.3, 0, 1.75, 0.3), (232, 6.2, 4, 1.7, -0.3), (318, 6.4, 6, 1.6, 0.5), (258, 13.6, 2, 1.9, 0.1), (138, 14.0, 5, 1.8, -0.4)):
        x, y = on(PLAZA, a, r)
        sign('papier', chalk(x, y, yaw), k, s, 0.0, 0.12)
    for a0, a1, r0, r1 in ((133, 208, 6.4, 6.0), (252, 298, 6.6, 6.9), (338, 400, 13.2, 14.2), (200, 238, 13.4, 14.6)):
        m = max(3, int((a1 - a0) * r0 / 57.3 / 1.5))
        for k in range(m):                            # a dashed line, wandering
            p = [on((0, 0), a0 + (a1 - a0) * (k + t) / m, r0 + (r1 - r0) * (k + t) / m + 0.35 * math.sin((k + t) * 1.3)) for t in (0.0, 0.32, 0.64)]
            ribbon('papier', chalk(cx, cy, 0.0), [(x, -y) for x, y in p], 0.17)
    for a, r, q0, m in ((60, 13.4, 1.7, 'atrament'), (205, 7.0, 1.2, 'dzbanek2'), (285, 14.2, 1.9, 'dzbanek'), (345, 7.4, 1.0, 'atrament'), (160, 12.4, 1.3, 'dzbanek2')):
        x, y = on(PLAZA, a, r)
        for dx, dy, q in ((0, 0, q0), (q0 * 1.25, q0 * 0.5, q0 * 0.24)):
            rim = [(q * (1 + 0.16 * math.sin(2 * t + a) + 0.1 * math.sin(3 * t + r)), t) for t in [2 * math.pi * i / (10 if q == q0 else 6) for i in range(10 if q == q0 else 6)]]
            hull(m, [(x + dx + f * w * math.cos(t), y + dy + 0.8 * f * w * math.sin(t), G + h) for w, t in rim for f, h in ((1.0, -0.1), (0.94, 0.035))])
    for k in range(34):                               # leaves: a lozenge bent along its rib, one end up
        a, r = rr.uniform(0, 360), 3.6 + 13.0 * rr.random() ** 0.8
        if k % 4:                                     # (most of them lie in drifts)
            a, r = ((25, 11.5), (170, 6.8), (300, 11.8))[k % 3][0] + rr.gauss(0, 13), ((25, 11.5), (170, 6.8), (300, 11.8))[k % 3][1] + rr.gauss(0, 1.3)
        x, y = on(PLAZA, a, r)
        t, w = rr.uniform(0, 6.28), rr.uniform(0.32, 0.5)
        d, e = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        c = Vector((x, y, G + (0.19 if any(math.hypot(x - q[0], y - q[1]) < q[2] + w for q in FLAGS) else 0.06)))
        b = bm(('dynia2', 'ziola2', 'latka', 'rdza')[k % 4])
        A, B = c - d * w, c + d * w + Vector((0, 0, 0.12))
        for p in ((A, c - e * w * 0.5 + Vector((0, 0, 0.09)), B), (A, B, c + e * w * 0.5 + Vector((0, 0, 0.09)))):
            f = b.faces.new([b.verts.new(q) for q in p])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
    # the rim: low stones, tufts of marsh grass, a few flat patches of moss that lie on the stones' backs
    for k in range(26):
        a = 360 * k / 26 + rr.uniform(-4, 4)
        x, y = on(PLAZA, a, rr.uniform(18.9, 20.5))
        if abs(((a - 190) + 180) % 360 - 180) < 20 or abs(((a - 5) + 180) % 360 - 180) < 22 or 72 < a < 108 or 250 < a < 290:
            continue
        s = rr.uniform(0.6, 1.25)
        blob('kamien' if k % 2 else 'kamien2', (x, y, G + 0.12), (s * 1.2, s, s * 0.75), 810 + k, 10, 0.4)
        reeds(x + rr.uniform(-1.4, 1.4), y + rr.uniform(-1.2, 1.2), rr, 4)


def reeds(x, y, rr, n=5, z=G):
    for j in range(n):
        bx, by = x + rr.uniform(-0.8, 0.8), y + rr.uniform(-0.8, 0.8)
        h = rr.uniform(1.6, 3.4)
        tip = (bx + rr.uniform(-0.6, 0.6), by + rr.uniform(-0.6, 0.6), z + h)
        hull('trzcina', [(bx - 0.13, by, z - 0.4), (bx + 0.13, by, z - 0.4), (bx, by + 0.13, z - 0.4), tip])


def yard():
    """Everything round the two open circles."""
    # the gate of roots, the stepping stones
    gate_trees()
    plaza_floor()
    # the plaza's rim, from the hut's side round (the way to the hut and the islet stays 20 wide)
    vial_shelf(-33.2, -5.4, 0.04)
    specimen(*on(PLAZA, 38, 20.4), 0.5)
    moth_toad(*on(PLAZA, 60, 20.6), math.radians(60 - 90) , 0.95)
    x, y = on(PLAZA, 122, 21.0)
    mush(x, y, G, 2.5, 'grzyb', 71)
    mush(x - 3.2, y - 1.6, G, 1.5, 'grzyb_sw', 72)
    mush(x + 2.6, y + 0.8, G, 1.2, 'grzyb_f', 73)
    solid_cyl(x, y, 1.1, G - 1, G + 5)
    light((x - 3.2, y - 2.8, G + 3.5), 40, (0.4, 1.0, 0.85), 12)
    x, y = on(PLAZA, 146, 21.0)
    pitcher(x, y, G, 1.35, 81)
    pitcher(x + 1.9, y + 2.4, G, 1.05, 82, 'dzbanek2')
    pitcher(x - 2.0, y - 1.7, G, 0.95, 83, 'dzbanek2')
    fern(x - 1.2, y + 2.6, G, 1.15, 84)
    x, y = on(PLAZA, 224, 21.0)
    walking_pumpkin(x, y, math.radians(224 + 90), 1.15)
    pumpkin(x - 2.6, y - 2.2, 1.25, 91, G - 0.32)   # (the mud slopes off here)
    pumpkin(x + 3.4, y - 2.6, 0.95, 92)
    bench(*on(PLAZA, 270, 20.6), math.pi + 0.05)
    teapot_snail(*on(PLAZA, 318, 20.6), math.radians(318 - 215), 1.15)
    x, y = on(PLAZA, 338, 21.4)
    fern(x, y, G, 1.35, 95)
    mush(x + 0.6, y - 3.0, G, 1.15, 'grzyb_f', 74)
    for k, a in enumerate((104, 168, 206, 244, 296)):
        x, y = on(PLAZA, a, 19.7)
        candle_stump(x, y, 21 + k)
        solid_cyl(x, y, 0.9, G - 1, G + 1.6)
    stone_ring()
    # the bottle trees: by the hut's back, behind the ring
    bottle_tree(11.6, 10.6, 0.0, 25.0, 3, 0.4)
    bottle_tree(*on(ELITE, 278, 20.2), G + 0.2, 16.0, 4, 2.2)


def lantern_post(x, y, z, h, s=0.9, foot=2.2):
    """A crooked post with its lantern standing on top."""
    limb('pal', [(x, y, z - foot), (x + 0.22, y + 0.1, z + h * 0.5), (x + 0.05, y - 0.08, z + h)], [0.34, 0.29, 0.25], 6)
    box('belki', (x + 0.05, y - 0.08, z + h + 0.05), (0.95, 0.95, 0.2))
    lantern((x + 0.05, y - 0.08, z + h + 0.12 + 0.7 * s), s)


def walkway():
    rr = random.Random(91)
    path = [Vector(p) for p in ((-5.0, -64.0), (-6.5, -50.0), (-1.5, -38.0), (0.8, -30.0), (0.5, -23.5))]
    z = 1.35
    pts = []
    for i in range(len(path) - 1):
        a, b_ = path[i], path[i + 1]
        n = int((b_ - a).length / 1.05)
        for k in range(n):
            pts.append(a.lerp(b_, k / n))
    pts.append(path[-1])
    for k, p in enumerate(pts[:-1]):
        d = (pts[k + 1] - p).normalized()
        ang = math.atan2(d.y, d.x) - math.pi / 2
        if k in (14, 29) or (rr.random() < 0.04 and 4 < k < len(pts) - 4):
            continue  # missing planks
        zz = z + rr.uniform(-0.12, 0.1) + 0.25 * math.sin(k * 0.4)
        box(('kladka', 'kladka2', 'deski3')[k % 3], (p.x + rr.uniform(-0.2, 0.2), p.y, zz),
            (4.0 + rr.uniform(-0.3, 0.4), 0.85, 0.22), (rr.uniform(-0.06, 0.06), rr.uniform(-0.05, 0.05), ang + rr.uniform(-0.1, 0.1)))
    # stringers and posts
    for k in range(0, len(pts) - 4, 4):
        a, b_ = pts[k], pts[min(k + 4, len(pts) - 1)]
        d = (b_ - a).normalized()
        nrm = Vector((-d.y, d.x))
        for s in (-1, 1):
            pa = a + nrm * s * 1.5
            pb = b_ + nrm * s * 1.5
            beam('belki', (pa.x, pa.y, z - 0.35), (pb.x, pb.y, z - 0.35), 0.35)
            pole('pal', (pa.x + rr.uniform(-0.3, 0.3), pa.y, -2.5), (pa.x, pa.y, z - 0.2 + (2.0 if s < 0 else 0)), 0.3, 5)
    # rope rail on the left side between the tall posts
    prev = None
    for k in range(0, len(pts) - 4, 4):
        a, b_ = pts[k], pts[min(k + 4, len(pts) - 1)]
        d = (b_ - a).normalized()
        nrm = Vector((-d.y, d.x))
        p = a - nrm * 1.5
        top = Vector((p.x, p.y, z + 1.8))
        if prev is not None:
            mid = prev.lerp(top, 0.5) + Vector((0, 0, -0.45))
            beam('sznur', prev, mid, 0.1)
            beam('sznur', mid, top, 0.1)
        prev = top
    # crooked posts beside the boards, their lanterns standing on top
    lantern_post(-7.0, -43.0, 1.2, 5.6, 0.95, 3.5)
    lantern_post(-3.4, -23.6, ISLE, 2.6, 0.75)
    lantern_post(-10.1, -55.5, 1.2, 4.2, 0.9, 3.0)


def smoke():
    """Render-only stand-in for the in-game ParticleEmitter: a drifting column of greenish puffs."""
    base = SMOKE_BASE
    rr = random.Random(3)
    for k in range(7):
        c = base + Vector((0.35 * k + 0.16 * k * k, 0.25 * k, 1.5 * k - 0.05 * k * k)) + Vector((0, 0, -1.4))
        c += Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 0))
        s = (0.45 + 0.22 * k) * rr.uniform(0.75, 1.1)
        ellipsoid('c_smoke', c, (s, s * 0.9, s * 0.7), (0, 0.3 * k, 0.5 * k), 8, 5)


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def ctx_bm(m):
    if m not in CTXBM:
        CTXBM[m] = bmesh.new()
    return CTXBM[m]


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
    if name in ('metal', 'kociol'):
        p.inputs['Metallic'].default_value = 0.55
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    if name == 'c_water':
        p.inputs['Roughness'].default_value = 0.06
        p.inputs['Specular IOR Level'].default_value = 0.6
    if name == 'szklo':
        p.inputs['Alpha'].default_value = 0.3
    if name == 'c_smoke':
        p.inputs['Alpha'].default_value = 0.5
        p.inputs['Roughness'].default_value = 1.0
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = 0.12
    if name == 'c_mist':
        p.inputs['Alpha'].default_value = 0.18
        p.inputs['Roughness'].default_value = 1.0
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        key = mname.split(':')[-1]
        me.materials.append(material(key, pal[key]))
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.15


def pine(x, y, z, sc_, k):
    cyl('c_trunk', (x, y, z), 0.5 * sc_, 2.0 * sc_, 5)
    for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)


def dead_tree(x, y, h, seed):
    rr = random.Random(seed)
    base = Vector((x, y, -1.0))
    top = base + Vector((rr.uniform(-1.5, 1.5), rr.uniform(-1.5, 1.5), h))
    pole('c_dead', base, top, 0.7, 5, 0.18)
    for k in range(4):
        p = base.lerp(top, rr.uniform(0.45, 0.85))
        a = rr.uniform(0, 6.28)
        q = p + Vector((math.cos(a) * h * 0.3, math.sin(a) * h * 0.3, h * rr.uniform(0.1, 0.3)))
        pole('c_dead', p, q, 0.25, 4, 0.05)


def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    smoke()
    boxr('c_water', -2000, 2000, -2000, 2000, -0.6, 0.0)
    # the mud island as the game's terrain draws it (its flats), the shore on
    for i, (x, y, q) in enumerate(((-33.8, -25.7, 23), (32.0, -26.0, 19), (0.5, -23.6, 15), (-0.2, 0, 16.5), (-58, -29.3, 9.5), (-71, -33.6, 9.5), (-13, -17, 9), (17, -22, 6), (-50, -28, 14))):
        cyl('c_mud', (x, y, -1.5), q + 2.5, 1.5 + G - 0.01 - 0.006 * i, 22, q)
    blob('c_shore', (-6, -82, -2.5), (40, 22, 4.2), 1, 18, 0.0, (0, 0, 0.1))
    blob('c_mud', (-6, -64, -1.6), (14, 6, 2.5), 2, 14, 0.0, (0, 0, 0))
    for k in range(18):
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(48, 110)
        x, y = r * math.cos(a), r * math.sin(a) + 10
        if y < 30 and abs(x) < 85:
            continue
        blob('c_hill' if k % 2 else 'c_shore', (x, y, -1.5), (rr.uniform(10, 22), rr.uniform(8, 18), rr.uniform(2.5, 4.5)), 30 + k, 12)
    # pines behind and to the sides, dead trees in the water
    for k in range(70):
        a = rr.uniform(-0.6, math.pi + 0.6)
        r = rr.uniform(45, 140)
        x, y = r * math.cos(a), r * math.sin(a) + 10
        pine(x, y, 0.5, rr.uniform(1.2, 2.2), k)
    for k in range(16):
        x = rr.choice((-1, 1)) * rr.uniform(30, 80)
        y = rr.uniform(14, 50)
        pine(x, y, 0.3, rr.uniform(1.0, 1.6), k)
    for k, (x, y, h) in enumerate(((-24, 14, 16), (24, 14, 18), (-26, 24, 15), (-62, -8, 13), (15, -62, 10))):
        dead_tree(x, y, h, 40 + k)
    # lily pads and floating reeds
    for k in range(60):
        x, y = rr.uniform(-30, 30), rr.uniform(-60, 25)
        if y > -52 and y < 14:
            continue
        cyl('c_lily', (x, y, 0.0), rr.uniform(0.5, 1.1), 0.06, 7)
    for k in range(14):
        x, y = rr.uniform(-60, 50), rr.choice((rr.uniform(-66, -54), rr.uniform(14, 34)))
        for j in range(5):
            bx, by = x + rr.uniform(-1.2, 1.2), y + rr.uniform(-1.2, 1.2)
            hull('c_reed', [(bx - 0.12, by, -0.3), (bx + 0.12, by, -0.3), (bx, by + 0.12, -0.3),
                            (bx + rr.uniform(-0.5, 0.5), by + rr.uniform(-0.5, 0.5), rr.uniform(2.5, 4.2))])
    # far snowy peaks
    for k in range(10):
        x = -420 + k * 95 + rr.uniform(-25, 25)
        y = 700 + rr.uniform(-40, 80)
        h = rr.uniform(120, 180)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        f = 0.3
        cyl('c_snow', (x, y, -5 + h * (1 - f) - 0.5), r * f * 1.02, h * f + 0.6, 5, 0.0, (0, 0, 0))
    # players: 5 studs of the game (the model stands at 1.4)
    for fx, fy in ((-56.5, -29.6), (-28.0, -24.0), (31.0, -24.0), (0.6, -20.0)):
        for x0, x1, z0, z1 in ((-0.55, -0.05, 0, 2.0), (0.05, 0.55, 0, 2.0), (-0.62, 0.62, 2.0, 3.9), (-1.05, -0.66, 1.9, 3.9), (0.66, 1.05, 1.9, 3.9), (-0.42, 0.42, 4.0, 5.0)):
            boxr('c_man', fx + x0 / 1.4, fx + x1 / 1.4, fy - 0.24, fy + 0.24, G + z0 / 1.4, G + z1 / 1.4)
    BM = keep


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
    sc.view_settings.exposure = float(arg('--exposure', '0.7'))
    setup_world()
    fm = bpy.data.materials.get('plomien')
    if fm:
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
        pn.inputs['Emission Color'].default_value = (1.0, 0.16, 0.02, 1)
        pn.inputs['Emission Strength'].default_value = 2.4
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.6, 0.4)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(30)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(-140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col, rng) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-72.0, -40.0, 7.5), (-22.0, -14.5, 10.0), 25),      # (1) the way in, through the gate of roots
        ((-37.0, -37.5, 7.0), (-22.0, -10.0, 7.2), 19),      # (2) the plaza: the shelf, the flask, the toad, the hut
        ((21.0, -21.0, 7.0), (39.0, -30.0, 5.4), 17),        # (3) the Elite's place in the ring of signs
        ((-8.0, -84.0, 58.0), (-4.0, -15.0, 6.0), 24),       # (4) from above
        ((1.5, -25.5, 5.6), (3.5, -13.0, 5.0), 24),          # (5) work shot: the islet, the tea
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def cull_hidden(far=12.0, rays=44):
    """Take away the faces nobody can see: backs inside a wall, feet in the mud, ends inside another beam. A face stays if any
    ray from it runs `far` studs without meeting another part (glass hides nothing)."""
    from mathutils.bvhtree import BVHTree
    vs, ps = [], []
    for m, b in BM.items():
        b.normal_update()
        if m == 'szklo':
            continue
        for f in b.faces:
            ps.append(list(range(len(vs), len(vs) + len(f.verts))))
            vs += [v.co.copy() for v in f.verts]
    for (x, y, q), z in (((-33.8, -25.7, 23), G), ((32.0, -26.0, 19), G), ((-58, -29.3, 9), G), ((0, -5, 60), -2.6)):
        ps.append(list(range(len(vs), len(vs) + 24)))                # the mud, the bottom of the marsh
        vs += [Vector((x + q * math.cos(math.pi * k / 12), y + q * math.sin(math.pi * k / 12), z)) for k in range(24)]
    tree = BVHTree.FromPolygons(vs, ps)
    dirs = []
    for k in range(rays * 2):                         # an even ball of directions
        z = 1 - (2 * k + 1) / (rays * 2)
        dirs.append(Vector((math.sqrt(1 - z * z) * math.cos(k * 2.39996), math.sqrt(1 - z * z) * math.sin(k * 2.39996), z)))

    def seen(f):
        c = f.calc_center_median()
        vs_ = [v.co for v in f.verts]
        mid = [p.lerp(q, 0.5) for p, q in zip(vs_, vs_[1:] + vs_[:1])]
        for p in [c] + [c.lerp(q, t) for t in (0.9, 0.6, 0.3) for q in vs_ + mid]:
            o = p + f.normal * 0.012
            for d in dirs:
                if d.dot(f.normal) > 0.04 and tree.ray_cast(o, d, far)[0] is None:
                    return True
        return False
    for m, b in BM.items():
        if m not in ('ciemno', 'szklo', 'plyn', 'aksolotl'):
            bmesh.ops.delete(b, geom=[f for f in b.faces if not seen(f)], context='FACES')


def build_scene():
    global WARP
    stilts()
    hut()
    WARP = None
    roof()
    porch()
    shelves()
    herbs_and_bones()
    WARP = None
    owl((-5.6, PY0 - 0.9, 10.62), 0.3)
    turret()
    islet()
    cauldron((-5.6, -15.5, ISLE - 0.1))
    rabbit_man((8.6, -14.6, ISLE), -0.75)
    tea_table(6.0, -16.6, 0.2)
    solid_cyl(8.6, -14.6, 1.2, ISLE - 1, ISLE + 4.0)
    yard()
    walkway()
    cull_hidden()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('chata_wiedzmy')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'chata_', PAL, model)
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'MATERIALS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    for o in sorted(objs, key=lambda o: -tris([o]))[:14]:
        print('  ', o.name, tris([o]))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE) if '--draft' in argv else HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    print('SMOKE_BASE (blender xyz)', tuple(round(c, 1) for c in SMOKE_BASE))
    print('LIGHTS (blender xyz, W, colour, game range)')
    for p, w, col, rng in LIGHTS:
        print('  ', tuple(round(c, 1) for c in p), w, tuple(round(c, 2) for c in col), rng)
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


if __name__ == '__main__':
    main()
