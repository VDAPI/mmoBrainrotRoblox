"""Chata Wiedźmy v01 (swiat.chata-wiedzmy): the witch's hut in Wiedźmie Moczary (Mroczny Bór, lvl ~35-45).

A crooked plank hut on stilts over the bog: a sagging moss roof whose front ridge curls up like a witch's hat, a leaning
stone chimney puffing green-tinted smoke, a warm round window in the front gable. A porch under its own mossy lean-to
with shelves of glowing vials and jars, drying herbs and animal bones hung from the beam, an antlered deer skull over
the door and a stuffed owl on the corner post. Steps lead down to a mud islet with a big cauldron of green brew on a
fire, a cage holding a 'failed experiment' (a man with a rabbit's head, eerie-funny, no gore), a crooked lantern pole,
mushrooms and reeds. A rickety plank walkway on posts runs from the shore to the islet.

Units: 1 Blender unit = 1 stud. Origin = water level under the hut centre. Players come along the walkway from the
shore at -Y (the hut's front faces -Y). Blender Z up, GLB Y up. One mesh per material, named chata_<material>.
Water (Roblox terrain water in game), shore, trees, mountains and the 5-stud figure are render-only.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 32] [--shots 123]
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
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '32'))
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
    'eliksir_r': '#FF78B8', 'grzyb_sw': '#6CF0D8', 'oczy': '#FFC040', 'dym': '#A8C4A0',
}
EMIT = {'okno': 1.5, 'wnetrze': 0.8, 'ogien': 1.8, 'plomien': 1.2, 'wywar': 1.6, 'eliksir_z': 1.2, 'eliksir_f': 1.3,
        'eliksir_n': 1.2, 'eliksir_b': 1.1, 'eliksir_r': 1.2, 'grzyb_sw': 1.6, 'oczy': 1.5, 'dym': 0.25}
ROUGH = {'metal': 0.5, 'kociol': 0.45, 'oko_k': 0.2, 'rdza': 0.7}
CTX = {'c_water': '#24585E', 'c_shore': '#4E5A36', 'c_mud': '#4A3E30', 'c_pine': '#24442F', 'c_pine2': '#2B4C35',
       'c_trunk': '#3A2D22', 'c_dead': '#4A4038', 'c_lily': '#4E7A3A', 'c_reed': '#6E7E44', 'c_far': '#3A4660',
       'c_far2': '#465373', 'c_smoke': '#B4CCA8', 'c_snow': '#DCE5F0', 'c_man': '#3C4560', 'c_hill': '#34503A', 'c_mist': '#9AA8C0'}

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
        box('belki', (x + n * 0.25, y, z), (0.15, 0.18, h))
        box('belki', (x + n * 0.25, y, z + 0.2), (0.15, w, 0.18))
        box('deski2', (x + n * 0.3, y - (w / 2 + 0.75), z), (0.2, 1.1, h + 0.2), (0.0, 0, 0.35 * n))
    else:
        n = -1 if face[1] == '-' else 1
        box('okno', (x, y + n * 0.05, z), (w, 0.1, h))
        box('belki', (x, y + n * 0.2, z + h / 2 + 0.15), (w + 0.6, 0.35, 0.3))
        box('belki', (x, y + n * 0.2, z - h / 2 - 0.15), (w + 0.8, 0.4, 0.3))
        for s in (-1, 1):
            box('belki', (x + s * (w / 2 + 0.12), y + n * 0.2, z), (0.25, 0.3, h + 0.3))
        box('belki', (x, y + n * 0.25, z), (0.18, 0.15, h))
        box('belki', (x, y + n * 0.25, z + 0.2), (w, 0.15, 0.18))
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
    beam('belki', (x - r, y - 0.4, z), (x + r, y - 0.4, z), 0.2, 0.22)
    beam('belki', (x, y - 0.4, z - r), (x, y - 0.4, z + r), 0.2, 0.22)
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
    plank_wall('x', HY0, HX0, HX1, DECK, gable_top, -1, 1, skip=[(DOOR[0], DOOR[1])])
    plank_wall('x', HY1, HX0, HX1, DECK, gable_top, 1, 2)
    plank_wall('y', HX0, HY0, HY1, DECK, lambda a: WALL_TOP, -1, 3)
    plank_wall('y', HX1, HY0, HY1, DECK, lambda a: WALL_TOP, 1, 4)
    # door filler above the doorway
    plank_wall('x', HY0, DOOR[0], DOOR[1], DOOR[2] + 0.2, gable_top, -1, 5)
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
    box('belki', ((d0 + d1) / 2 + 0.6, HY0 + 0.35, DECK + 2.6), (0.9, 0.12, 0.25))   # a shelf inside, in silhouette
    box('drzwi', ((d0 + d1) / 2 + 0.6, HY0 + 0.38, DECK + 3.1), (0.5, 0.1, 0.8))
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
            blob('mech', p + Vector((0, 0, 0.2)), (rr.uniform(0.9, 1.8), rr.uniform(1.2, 2.4), rr.uniform(0.35, 0.6)),
                 400 + k + side * 50, 10, 0.0, (0, 0, rr.uniform(0, 3)))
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
    for i in (2, 5, 7):
        blob('mech', pts[i] + Vector((0, 0, 0.25)), (0.9, 1.5, 0.45), 600 + i, 9, 0.0, (0, 0, 0))
    # barge boards on the front gable (crooked)
    for side, rows in ((-1, rL), (1, rR)):
        col = [rows[j][0] for j in range(len(rows))]
        for j in range(len(col) - 1):
            beam('belki', col[j] + Vector((0, -0.25, -0.35)), col[j + 1] + Vector((0, -0.25, -0.35)), 0.45, 0.4)
    # a tiny charm hanging from the curled tip: a bundle of bones on a string
    tip = pts[0]
    beam('sznur', tip + Vector((0, -0.2, -0.3)), tip + Vector((0, -0.2, -2.6)), 0.06)
    for k, dz in enumerate((-2.7, -3.2, -3.7)):
        box('kosc', tip + Vector((0.15 * (k - 1), -0.2, dz)), (0.16, 0.16, 0.6), (0, 0.3 * (k - 1), 0))
    blob('kosc', tip + Vector((0, -0.2, -2.6)), (0.32, 0.4, 0.28), 77, 9, 0.0, (0, 0, 0))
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
    lantern((-7.9, PY0 - 0.2, 10.1), 0.8, 0.9)
    lantern((4.6, PY0 + 0.1, 9.7), 0.65, 0.9)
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


def vial(c, mat, kind, rr):
    x, y, z = c
    S = 1.3
    _cyl, _ell = globals()['cyl'], globals()['ellipsoid']

    def cyl(m, cc, r, h, n=8, r2=None, rot=(0, 0, 0)):
        _cyl(m, (cc[0], cc[1], z + (cc[2] - z) * S), r * S, h * S, n, None if r2 is None else r2 * S, rot)

    def ellipsoid(m, cc, ss, rot=(0, 0, 0), nu=8, nv=5):
        _ell(m, (cc[0], cc[1], z + (cc[2] - z) * S), tuple(q * S for q in ss), rot, nu, nv)
    if kind == 0:     # round flask
        ellipsoid(mat, (x, y, z + 0.32), (0.32, 0.32, 0.32), (0, 0, 0), 6, 3)
        cyl(mat, (x, y, z + 0.55), 0.1, 0.35, 5)
        cyl('drzwi', (x, y, z + 0.88), 0.12, 0.14, 5)
    elif kind == 1:   # tall bottle
        cyl(mat, (x, y, z), 0.22, 0.75, 6)
        cyl(mat, (x, y, z + 0.75), 0.22, 0.22, 6, 0.08)
        cyl('drzwi', (x, y, z + 0.95), 0.1, 0.15, 5)
    elif kind == 2:   # squat jar with lid
        cyl(mat, (x, y, z), 0.36, 0.6, 7)
        cyl('metal', (x, y, z + 0.6), 0.38, 0.14, 7)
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
    # a stump with a glowing jar on it
    cyl('pal', (-9.2, -16.0, ISLE - 0.3), 0.9, 1.6, 7, 0.8)
    cyl('eliksir_f', (-9.2, -16.0, ISLE + 1.3), 0.34, 0.55, 6)
    cyl('metal', (-9.2, -16.0, ISLE + 1.85), 0.36, 0.12, 6)
    light((-9.2, -16.6, ISLE + 2.0), 15, (0.8, 0.55, 1.0), 6)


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
    for k in range(6):
        a = rr.uniform(0, 6.28)
        r = rr.uniform(0.2, 1.3)
        ellipsoid('wywar', (x + r * math.cos(a), y + r * math.sin(a), z + 3.9), (0.25, 0.25, 0.22), (0, 0, 0), 6, 3)
    # rising green steam puffs over the pot
    for k in range(3):
        ellipsoid('wywar', (x + 0.25 * k - 0.3, y + 0.1 * k, z + 4.7 + 0.9 * k), (0.35 - 0.08 * k,) * 2 + (0.3 - 0.06 * k,), (0, 0, 0), 6, 3)
    # a big wooden ladle and handles
    beam('pal', (x + 0.6, y - 0.3, z + 3.5), (x + 2.6, y - 1.6, z + 6.4), 0.18)
    for s in (-1, 1):
        cyl('kociol', (x + s * 2.0, y, z + 3.1), 0.35, 0.2, 6, 0.35, (math.pi / 2, 0, 0))
    light((x, y, z + 1.0), 320, (1.0, 0.5, 0.18), 20)
    light((x, y, z + 5.0), 160, (0.45, 1.0, 0.35), 14)


def rabbit_man(c, rot):
    """The failed experiment: a man in patched clothes with a rabbit's head, hands on the bars. Eerie-funny, no gore."""
    M = mtx(c, (0, 0, rot))

    def P(p):
        return M @ Vector(p)
    # legs, patched trousers, boots
    for s in (-1, 1):
        hull('spodnie', [P(p) for p in [(s * 0.15, -0.22, 0.4), (s * 0.6, -0.22, 0.4), (s * 0.15, 0.22, 0.4),
                                         (s * 0.6, 0.22, 0.4), (s * 0.1, -0.25, 2.4), (s * 0.62, -0.25, 2.4),
                                         (s * 0.1, 0.25, 2.4), (s * 0.62, 0.25, 2.4)]])
        box('drzwi', P((s * 0.38, -0.08, 0.2)), (0.55, 0.75, 0.4), (0, 0, rot))
    box('latka', P((0.38, -0.27, 1.4)), (0.35, 0.06, 0.4), (0, 0, rot))
    # shirt, rope belt
    hull('koszula', [P(p) for p in [(-0.68, -0.3, 2.3), (0.68, -0.3, 2.3), (-0.68, 0.3, 2.3), (0.68, 0.3, 2.3),
                                     (-0.85, -0.34, 3.95), (0.85, -0.34, 3.95), (-0.85, 0.34, 3.95), (0.85, 0.34, 3.95)]])
    box('sznur', P((0, 0, 2.45)), (1.45, 0.68, 0.18), (0, 0, rot))
    box('latka', P((-0.35, -0.33, 3.3)), (0.32, 0.06, 0.32), (0, 0, rot))
    # arms reaching up to the bars in front
    for s in (-1, 1):
        sh = P((s * 0.95, 0, 3.75))
        hand = P((s * 0.55, -1.05, 3.9 + 0.3 * (s > 0)))
        el = P((s * 1.05, -0.65, 3.0))
        beam('koszula', sh, el, 0.42)
        beam('koszula', el, hand, 0.38)
        ellipsoid('krolik', hand, (0.24, 0.2, 0.26), (0, 0, rot), 6, 3)
    # neck and rabbit head (tilted, a bit too big)
    box('krolik', P((0, 0, 4.15)), (0.5, 0.5, 0.45), (0, 0, rot))
    H = M @ Matrix.Translation(Vector((0, -0.05, 4.95))) @ Euler((0.12, 0.28, 0), 'XYZ').to_matrix().to_4x4()

    def Q(p):
        return H @ Vector(p)
    pts = []
    for j in range(1, 5):
        th = math.pi * j / 5
        for i in range(8):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / 8
            pts.append((math.sin(th) * math.cos(ph) * 0.72, math.sin(th) * math.sin(ph) * 0.78 - 0.08 * (math.sin(ph) < 0),
                        math.cos(th) * 0.8))
    pts += [(0, 0, 0.8), (0, 0, -0.8)]
    hull('krolik', [Q(p) for p in pts])
    # white muzzle + pink nose + buck teeth
    hull('pysk', [Q(p) for p in [(-0.38, -0.55, -0.05), (0.38, -0.55, -0.05), (-0.42, -0.62, -0.45), (0.42, -0.62, -0.45),
                                  (-0.25, -0.86, -0.22), (0.25, -0.86, -0.22), (-0.2, -0.72, -0.6), (0.2, -0.72, -0.6),
                                  (0, -0.4, -0.65)]])
    hull('nos', [Q(p) for p in [(-0.13, -0.86, -0.08), (0.13, -0.86, -0.08), (0, -0.95, -0.18), (0, -0.8, -0.24)]])
    box('kosc', Q((0, -0.8, -0.58)), (0.26, 0.08, 0.3), (0.12, 0.28, rot))
    # big round dark eyes, slightly mismatched (the eerie part), with a glint
    for s, sz in ((-1, 0.2), (1, 0.24)):
        ellipsoid('oko_k', Q((s * 0.42, -0.58, 0.18)), (sz * 0.8, sz * 0.6, sz), (0.12, 0.28, rot + s * 0.5), 6, 3)
        box('pysk', Q((s * 0.42 + 0.06, -0.73, 0.26)), (0.07, 0.04, 0.07), (0, 0, rot))
    # whiskers
    for s in (-1, 1):
        for k in (-1, 1):
            beam('oko_k', Q((s * 0.3, -0.8, -0.3)), Q((s * 1.05, -0.75, -0.3 + 0.18 * k)), 0.03)
    # long ears: left one upright (pokes out of the cage), right one flopped over
    for s, (tip, mid) in ((-1, ((-0.55, 0.15, 2.9), (-0.4, 0.05, 1.6))), (1, ((1.35, -0.1, 1.6), (0.75, 0.05, 1.55)))):
        base = (s * 0.3, 0.05, 0.62)
        for m, scl, dy in (('krolik', 1.0, 0.0), ('ucho_in', 0.62, -0.12)):
            hull(m, [Q(p) for p in [(base[0] - 0.24 * scl, base[1] + dy, base[2]), (base[0] + 0.24 * scl, base[1] + dy, base[2]),
                                     (base[0], base[1] + 0.15 + dy, base[2]),
                                     (mid[0] - 0.3 * scl, mid[1] + dy, mid[2]), (mid[0] + 0.3 * scl, mid[1] + dy, mid[2]),
                                     (mid[0], mid[1] + 0.16 + dy, mid[2])]])
            hull(m, [Q(p) for p in [(mid[0] - 0.3 * scl, mid[1] + dy, mid[2]), (mid[0] + 0.3 * scl, mid[1] + dy, mid[2]),
                                     (mid[0], mid[1] + 0.16 + dy, mid[2]), (tip[0], tip[1] + dy, tip[2])]])


def cage(c, rot):
    x, y, z = c
    rr = random.Random(81)
    M = mtx(c, (0, 0, rot))
    hw, ht = 1.9, 6.6
    # wooden floor and roof frame, iron bars, a padlock, a hanging sign-board with a carrot (food dish)
    box('deski2', M @ Vector((0, 0, 0.25)), (2 * hw + 0.6, 2 * hw + 0.6, 0.5), (0, 0, rot))
    box('deski3', M @ Vector((0, 0, ht + 0.25)), (2 * hw + 0.6, 2 * hw + 0.6, 0.45), (0, 0, rot))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('belki', M @ Vector((sx * hw, sy * hw, ht / 2 + 0.25)), (0.5, 0.5, ht + 0.4), (0, 0, rot))
    for side in range(4):
        a = rot + side * math.pi / 2
        n = 3
        for i in range(1, n):
            t = -hw + 2 * hw * i / n
            lp = Vector((t, -hw, 0))
            lp.rotate(Euler((0, 0, side * math.pi / 2)))
            p0 = M @ Vector((lp.x, lp.y, 0.5))
            p1 = M @ Vector((lp.x, lp.y, ht))
            bend = Vector((0, 0, 0))
            if side == 0 and i == 1:
                bend = (M.to_3x3() @ Vector((0.0, -0.45, 0)))   # one bar bent outwards (he pulled it)
                pm = p0.lerp(p1, 0.55) + bend
                beam('metal', p0, pm, 0.16)
                beam('metal', pm, p1, 0.16)
            else:
                beam('metal', p0, p1, 0.16)
        for zz in (1.8,):
            a0 = Vector((-hw, -hw, zz)); a0.rotate(Euler((0, 0, side * math.pi / 2)))
            a1 = Vector((hw, -hw, zz)); a1.rotate(Euler((0, 0, side * math.pi / 2)))
            beam('metal', M @ a0, M @ a1, 0.18)
    # padlock on the front
    box('metal', M @ Vector((0.9, -hw - 0.2, 3.0)), (0.55, 0.2, 0.6), (0, 0, rot))
    cyl('metal', M @ Vector((0.9, -hw - 0.2, 3.25)), 0.22, 0.12, 6, 0.22, (math.pi / 2, 0, rot))
    # straw and a carrot dish on the floor
    blob('ziola2', M @ Vector((0.8, 0.9, 0.6)), (0.9, 0.7, 0.25), 33, 9)
    hull('eliksir_b', [M @ Vector(p) for p in [(-1.0, -0.8, 0.6), (-0.7, -0.9, 0.6), (-0.85, -0.6, 0.6), (-0.5, -1.4, 0.7)]])
    box('ziola', M @ Vector((-1.0, -0.75, 0.7)), (0.25, 0.25, 0.3), (0, 0, rot))
    # a little lantern hanging from the cage roof corner lights him from the front
    beam('metal', M @ Vector((hw, -hw, ht + 0.5)), M @ Vector((hw + 0.9, -hw - 0.9, ht + 0.5)), 0.14)
    lantern(tuple(M @ Vector((hw + 0.9, -hw - 0.9, ht - 0.8))), 0.6, 0.7)
    light(tuple(M @ Vector((0, -hw - 1.4, 4.6))), 45, (1.0, 0.75, 0.5), 8)


def lantern_pole(base, top_off):
    bx, by, bz = base
    # crooked pole bending over the path with a hanging lantern
    p0 = Vector(base) + Vector((0, 0, -1.0))
    p1 = Vector(base) + Vector((0.3, 0.1, 4.0))
    p2 = Vector(base) + Vector((0.4, -0.2, 8.0))
    p3 = Vector(base) + Vector(top_off)
    pole('pal', p0, p1, 0.32, 6, 0.28)
    pole('pal', p1, p2, 0.28, 6, 0.24)
    pole('pal', p2, p3, 0.24, 6, 0.16)
    lantern((p3.x, p3.y, p3.z - 1.9), 0.9, 0.8)
    beam('metal', p3, (p3.x, p3.y, p3.z - 0.9), 0.07)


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
    # tall crooked lantern pole at the bend of the walkway, a low lantern stake where it reaches the islet
    lantern_pole((-7.6, -43.0, 1.2), (-1.6, 0.8, 9.6))
    pole('pal', (-2.6, -23.6, -1.0), (-2.5, -23.6, ISLE + 2.6), 0.26, 6)
    beam('metal', (-2.5, -23.6, ISLE + 2.4), (-1.7, -23.6, ISLE + 2.4), 0.1)
    lantern((-1.7, -23.6, ISLE + 1.4), 0.7, 0.4)
    lantern_pole((-10.5, -55.0, 1.2), (0.9, 0.6, 6.5))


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
    # the shore the walkway starts from, and boggy banks around
    blob('c_shore', (-6, -82, -2.5), (40, 22, 4.2), 1, 18, 0.0, (0, 0, 0.1))
    blob('c_mud', (-6, -64, -1.6), (14, 6, 2.5), 2, 14, 0.0, (0, 0, 0))
    for k in range(18):
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(48, 110)
        x, y = r * math.cos(a), r * math.sin(a) + 10
        if y < -40 and abs(x) < 30:
            continue
        blob('c_hill' if k % 2 else 'c_shore', (x, y, -1.5), (rr.uniform(10, 22), rr.uniform(8, 18), rr.uniform(2.5, 4.5)), 30 + k, 12)
    # pines behind and to the sides, dead trees in the water
    for k in range(70):
        a = rr.uniform(-0.6, math.pi + 0.6)
        r = rr.uniform(45, 140)
        x, y = r * math.cos(a), r * math.sin(a) + 10
        pine(x, y, 0.5, rr.uniform(1.2, 2.2), k)
    for k in range(16):
        x = rr.choice((-1, 1)) * rr.uniform(16, 60)
        y = rr.uniform(-75, 40)
        if x > 0 and y < 0:
            x = -x
        pine(x, y, 0.3, rr.uniform(1.0, 1.6), k)
    for k, (x, y, h) in enumerate(((-22, -6, 16), (19, -26, 13), (24, 14, 18), (-26, 24, 15), (-16, -40, 11), (15, -52, 10))):
        dead_tree(x, y, h, 40 + k)
    # lily pads and floating reeds
    for k in range(60):
        x, y = rr.uniform(-30, 30), rr.uniform(-60, 25)
        if abs(x) < 9 and -10 < y < 12:
            continue
        cyl('c_lily', (x, y, 0.0), rr.uniform(0.5, 1.1), 0.06, 7)
    for k in range(14):
        x, y = rr.uniform(-28, 28), rr.uniform(-62, 30)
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
    # 5-stud figure on the islet before the steps
    fx, fy, fz = -1.6, -19.5, ISLE
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, fz, fz + 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, fz, fz + 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, fz + 2.2, fz + 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, fz + 2.0, fz + 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, fz + 2.0, fz + 3.9)
    box('c_man', (fx, fy, fz + 4.5), (0.8, 0.8, 1.0))
    BM = keep


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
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
        ((-5.0, -64.0, 10.5), (0.6, -10.0, 12.0), 32),       # (1) approach on the walkway
        ((38.0, -54.0, 31.0), (-1.0, -9.0, 13.5), 30),      # (2) 3/4 from above
        ((1.5, -35.0, 5.4), (0.0, -6.0, 12.0), 21),        # (3) player height at the porch, figure on the islet
        ((-2.0, -24.0, 9.0), (-5.6, -7.5, 11.5), 40),        # (4) work shot: the cage
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    global WARP
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stilts()
    hut()
    WARP = None
    roof()
    porch()
    shelves()
    herbs_and_bones()
    WARP = None
    owl((-5.6, PY0 - 0.9, 11.05), 0.3)
    islet()
    cauldron((-5.6, -15.5, ISLE - 0.1))
    cage((6.6, -15.5, ISLE - 0.2), -0.3)
    rabbit_man((6.6 + 0.1, -15.5 + 0.2, ISLE + 0.3), -0.3)
    walkway()
    sc = bpy.context.scene
    model = bpy.data.collections.new('chata_wiedzmy')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'chata_', PAL, model)
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'MATERIALS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    for o in sorted(objs, key=lambda o: -tris([o]))[:8]:
        print('  ', o.name, tris([o]))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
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


main()
