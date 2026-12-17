"""Wiatrak na wzgórzu (swiat.wiatrak): the landmark of Szepczące Łąki, seen from the city walls.

A timber smock mill on a grassy knoll: an octagonal stone base with a plank door, two stone steps and a gallery
(the reefing stage) on top, a tapered cream weatherboarded body with dark corner posts and two warm windows, a
boat-shaped cap with a weather-vane, a tail pole with a winch wheel down to the knoll, and four big lattice sails
with canvas. By the door: a cart with flour sacks, more sacks, a spare millstone, a barrel, a wall lantern; a dirt
path with log steps down to the road with a lantern post at the foot; a rustic fence around the top of the knoll.

Units: 1 Blender unit = 1 stud. Origin = knoll centre at the surrounding ground level (knoll foot). Blender Z up,
the GLB is Y up. The road side (door, sails) faces Blender -Y (game -Z... see WPISY.md).
Static part: one mesh per material named wiatrak_<material>. The sails are separate objects
wiatrak_skrzydla_<material>, each with its origin ON THE HUB, so the game spins them around the axle
(Blender local Y = the windshaft axis = game Z axis of the part).

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1.png (from the road, at distance), <ver>_2.png (3/4 from above), <ver>_3.png (player
height by the door, 5-stud figure) next to this file. Ground, road, trees, hills and figure are render-only.
"""
import math
import os
import random
import sys

import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '32'))
RENDER = '--no-render' not in argv

# style C (cool dusk) palette: city stone/timber, meadow grass, warm lanterns
PAL = {
    'k_mid': '#8E8C88', 'k_light': '#A7A49D', 'k_dark': '#55534F',
    'drewno': '#3B2A1F', 'deski': '#4A3324', 'jasne': '#D8CFBC',
    'dach': '#6E3B2E', 'listwy': '#4C2820', 'metal': '#1E1E22',
    'plotno': '#E3D8BE', 'worek': '#B59A6E',
    'trawa': '#557A45', 'trawa2': '#4A6E3D', 'sciezka': '#6B5A45',
    'kwiat': '#E8D27A', 'ogien': '#FFB35C',
}
EMIT = {'ogien': 1.8}
ROUGH = {'metal': 0.45, 'plotno': 0.95, 'worek': 0.95}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4C7040', 'c_ground': '#5F5242', 'c_road': '#7E7B76',
       'c_oak': '#3B5E34', 'c_oak2': '#45693A', 'c_birch': '#5E8040', 'c_trunk': '#3A2D22', 'c_bark': '#D9D4C8',
       'c_far': '#3A4660', 'c_far2': '#465373', 'c_snow': '#DCE5F0', 'c_field': '#8C8550', 'c_field2': '#6F7A42',
       'c_man': '#3C4560', 'c_wall': '#7E7C78', 'c_okno': '#FFB35C'}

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
STATIC = BM
SAILS = {}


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


def beam(m, a, b_, t, w=None, roll=0.0):
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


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


# ---------------------------------------------------------------- layout
KT = 5.0                 # knoll top (plateau) height
PLAT = 11.0              # plateau radius
KR = 27.0                # knoll foot radius
B0, B1 = KT - 0.6, KT + 7.4   # stone base bottom / top
BR = 6.0                 # stone base circumradius (octagon)
S0, S1 = B1, KT + 22.9   # smock bottom / top
SR0, SR1 = 5.3, 3.95     # smock circumradius bottom / top
HUB_Y, HUB_Z = -7.6, KT + 25.1
SAIL_R = 15.2            # sail tip radius from the hub
C8 = math.cos(math.pi / 8)
LIGHTS = []


def knoll_h(r):
    if r <= PLAT - 1.5:
        return KT
    if r >= KR:
        return -0.4
    t = (r - (PLAT - 1.5)) / (KR - PLAT + 1.5)
    s = 1 - (3 * t * t - 2 * t * t * t)        # smoothstep down
    return -0.4 + (KT + 0.4) * s


def ground(x, y):
    return knoll_h(math.hypot(x, y))


def oct_pts(r, z, rot=0.0):
    return [(r * math.cos(rot + (i + 0.5) * math.pi / 4), r * math.sin(rot + (i + 0.5) * math.pi / 4), z) for i in range(8)]


def face_frame(a, apothem, z, tilt=0.0):
    """Matrix on an octagon face (face normal at angle a), local x outward, y along the face, z up."""
    c = (apothem * math.cos(a), apothem * math.sin(a), z)
    return mtx(c, (0, 0, a)) @ Euler((0, -tilt, 0), 'XYZ').to_matrix().to_4x4()


FRONT = -math.pi / 2     # face toward the road (-Y)


# ---------------------------------------------------------------- knoll, path, fence
def knoll():
    rings = [0, 5, 9, 11.5, 14, 17, 20, 23.5, KR, KR + 1.2]
    n = 24
    rr = random.Random(3)
    b = bmesh.new()
    grid = []
    for ri, r in enumerate(rings):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n + (0.5 * math.pi / n if ri % 2 else 0)
            rad = r * (1 + (rr.uniform(-0.06, 0.06) if 0 < ri < len(rings) - 2 else 0))
            z = knoll_h(rad) + (rr.uniform(-0.25, 0.25) if 2 < ri < len(rings) - 2 else 0)
            if ri == len(rings) - 1:
                z = -0.8
            row.append(b.verts.new((rad * math.cos(a), rad * math.sin(a), z)))
        grid.append(row)
    for ri in range(1, len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            for f in ((grid[ri][i], grid[ri][j], grid[ri + 1][j], grid[ri + 1][i]),):
                b.faces.new(f)
    b.faces.new(grid[1])          # plateau centre (under the mill, hidden)
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, 'trawa')
    # a few darker grass tufts and moss patches on the slope
    for k in range(26):
        a = rr.uniform(0, 2 * math.pi)
        if abs(math.atan2(math.sin(a - FRONT), math.cos(a - FRONT))) < 0.28:
            continue
        r = rr.uniform(12, 25)
        x, y = r * math.cos(a), r * math.sin(a)
        rock('trawa2', (x, y, ground(x, y) - 0.05), (rr.uniform(1.0, 2.2), rr.uniform(1.0, 2.0), 0.45), 400 + k, 9, 0.1)


def path_and_steps():
    """Dirt path from the door down the knoll toward the road (-Y), log steps on the slope."""
    w = 1.7
    ys = [-5.6 - k * 0.9 for k in range(int((KR + 1.0 - 5.6) / 0.9) + 1)]
    b = bmesh.new()
    rows = []
    for y in ys:
        wob = 0.35 * math.sin(y * 0.35)
        rows.append([b.verts.new((x + wob, y, ground(x + wob, y) + 0.09)) for x in (-w, -w * 0.3, w * 0.3, w)])
    for i in range(len(rows) - 1):
        for j in range(3):
            b.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    merge(b, 'sciezka')
    # log steps where the slope is steep
    y = -PLAT + 0.6
    while y > -KR + 2.0:
        wob = 0.35 * math.sin(y * 0.35)
        z = ground(wob, y)
        beam('drewno', (-w - 0.2 + wob, y, z + 0.18), (w + 0.2 + wob, y, z + 0.18), 0.42, 0.5)
        for sx in (-1, 1):
            box('drewno', (sx * (w + 0.15) + wob, y + 0.25, z + 0.1), (0.25, 0.25, 0.8))
        y -= 1.9
    # stones lining the path edge
    rr = random.Random(11)
    for k in range(16):
        yy = rr.uniform(-KR + 1, -7.5)
        sx = rr.choice((-1, 1))
        wob = 0.35 * math.sin(yy * 0.35)
        xx = sx * (w + rr.uniform(0.5, 1.2)) + wob
        rock(rr.choice(('k_mid', 'k_dark')), (xx, yy, ground(xx, yy) + 0.05), (rr.uniform(0.35, 0.7),) * 2 + (0.35,), 600 + k, 8, 0.2)


def fence():
    """Rustic fence on the edge of the plateau, open toward the path (-Y) and for the tail pole (+Y)."""
    rr = random.Random(5)
    r = PLAT - 0.4
    angs = [math.radians(a) for a in range(-66, 248, 18)]   # -90 +-24 is the gate gap
    angs = [a for a in angs if abs(a - math.pi / 2) > 0.2]
    posts = []
    for a in angs:
        x, y = r * math.cos(a), r * math.sin(a)
        z = ground(x, y)
        top = (x + rr.uniform(-0.12, 0.12), y + rr.uniform(-0.12, 0.12), z + 2.6)
        beam('drewno', (x, y, z - 0.5), top, 0.38)
        posts.append((x, y, z, a))
    for (x0, y0, z0, a0), (x1, y1, z1, a1) in zip(posts, posts[1:]):
        if a1 - a0 > math.radians(19):
            continue
        for hh, t in ((1.0, 0.24), (2.0, 0.26)):
            beam('drewno', (x0, y0, z0 + hh + rr.uniform(-0.1, 0.1)), (x1, y1, z1 + hh + rr.uniform(-0.1, 0.1)), t, t * 1.2)
    # gate posts either side of the path, a bit heavier, with round caps
    for sx in (-1, 1):
        x, y = sx * 2.6, -r + 0.3
        z = ground(x, y)
        beam('drewno', (x, y, z - 0.5), (x, y, z + 3.0), 0.5)
        cyl('drewno', (x, y, z + 3.0), 0.38, 0.3, 6, 0.0)


# ---------------------------------------------------------------- stone base, door, gallery
def stone_base():
    hull('k_mid', oct_pts(BR, B0) + oct_pts(BR, B1))
    hull('k_dark', oct_pts(BR + 0.45, B0 - 0.3) + oct_pts(BR + 0.3, KT + 0.6))  # plinth course
    ap = BR * C8
    side = 2 * BR * math.sin(math.pi / 8)
    rr = random.Random(21)
    for i in range(8):
        a = i * math.pi / 4
        # ashlar patches (staggered courses), kept clear of the door
        for row in range(5):
            z = KT + 1.2 + row * 1.15
            u = -side / 2 + 0.25 + (0.6 if row % 2 else 0)
            while u < side / 2 - 0.9:
                w = rr.uniform(1.0, 1.9)
                w = min(w, side / 2 - 0.25 - u)
                if w > 0.5 and not (abs(a - (2 * math.pi + FRONT)) < 0.1 and abs(u + w / 2) < 2.4 and z < KT + 6.2):
                    m = rr.choice(('k_light', 'k_light', 'k_mid', 'k_dark'))
                    boxM(m, face_frame(a, ap, z), (0.08, u + w / 2, 0), (0.16 + rr.uniform(0, 0.08), w - 0.12, 1.0))
                u += w
        # quoins on the octagon corners: big alternating blocks
    for i in range(8):
        a = (i + 0.5) * math.pi / 4
        for row in range(6):
            z = KT + 0.9 + row * 1.1
            M = mtx((BR * math.cos(a), BR * math.sin(a), z), (0, 0, a + (0.2 if row % 2 else -0.2)))
            boxM('k_light', M, (0, 0, 0), (0.9, 1.1, 1.0))
    # top cornice the gallery sits on
    hull('k_dark', oct_pts(BR + 0.35, B1 - 0.55) + oct_pts(BR + 0.35, B1))


def door():
    a = FRONT
    ap = BR * C8
    M = face_frame(a, ap, 0)
    zt = KT + 0.9                  # threshold
    # recess (dark) + plank door + straps
    boxM('k_dark', M, (0.02, 0, zt + 2.55), (0.1, 3.0, 5.1))
    for k in range(5):
        boxM('deski', M, (0.12, -1.2 + k * 0.6, zt + 2.45), (0.14, 0.56, 4.9))
    for zz in (zt + 1.0, zt + 3.8):
        boxM('metal', M, (0.22, 0, zz), (0.08, 2.9, 0.22))
    boxM('metal', M, (0.26, 0.95, zt + 2.4), (0.14, 0.18, 0.5))   # handle
    # timber frame and heavy lintel
    for sy in (-1, 1):
        boxM('drewno', M, (0.25, sy * 1.7, zt + 2.6), (0.5, 0.45, 5.2))
    boxM('drewno', M, (0.3, 0, zt + 5.3), (0.6, 4.0, 0.65))
    # stone lintel blocks either side, read as the frame in the masonry
    for sy in (-1, 1):
        boxM('k_light', M, (0.15, sy * 2.35, zt + 5.4), (0.35, 0.9, 0.9))
    # two stone steps
    boxM('k_light', M, (0.9, 0, KT + 0.2), (1.9, 4.0, 0.8))
    boxM('k_mid', M, (0.5, 0, KT + 0.6), (1.0, 3.6, 0.8))
    # wall lantern right of the door
    lp = M @ Vector((0.9, -2.7, zt + 4.0))
    lantern(tuple(lp), bracket=tuple(M @ Vector((0.05, -2.7, zt + 3.6))), size=0.9)


def lantern(c, bracket=None, size=1.0, light=True, energy=260):
    x, y, z = c
    s = size
    if bracket is not None:
        bx, by, bz = bracket
        beam('metal', (bx, by, bz + 0.9 * s), (x, y, bz + 0.9 * s), 0.2 * s)
        beam('metal', (bx, by, bz - 0.4 * s), (x + (bx - x) * 0.25, y + (by - y) * 0.25, bz + 0.9 * s), 0.16 * s)
        beam('metal', (x, y, bz + 0.9 * s), (x, y, z + 0.95 * s), 0.1 * s)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    if light:
        LIGHTS.append(((x, y, z), energy * s * s, 18))


def gallery():
    """The reefing stage: a timber deck around the top of the stone base, brackets and a railing."""
    z = B1
    GR = BR + 1.7
    # deck boards as an octagonal ring (8 trapezoid slabs)
    for i in range(8):
        a0, a1 = (i - 0.5) * math.pi / 4 + math.pi / 8, (i + 0.5) * math.pi / 4 + math.pi / 8
        pts = []
        for a in (a0, a1):
            for r in (BR - 0.2, GR):
                for zz in (z - 0.45, z + 0.05):
                    pts.append((r * math.cos(a), r * math.sin(a), zz))
        hull('deski', pts)
    # edge beam and brackets at each corner
    for i in range(8):
        a = (i + 0.5) * math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        beam('drewno', (BR * ca, BR * sa, z - 2.6), (GR * ca, GR * sa, z - 0.4), 0.45)
        # railing post
        beam('drewno', (GR * ca * 0.97, GR * sa * 0.97, z), (GR * ca * 0.97, GR * sa * 0.97, z + 2.2), 0.34)
    for i in range(8):
        a0, a1 = (i + 0.5) * math.pi / 4, (i + 1.5) * math.pi / 4
        p0 = Vector((GR * math.cos(a0), GR * math.sin(a0), 0)) * 0.97
        p1 = Vector((GR * math.cos(a1), GR * math.sin(a1), 0)) * 0.97
        beam('drewno', p0 + Vector((0, 0, z + 2.1)), p1 + Vector((0, 0, z + 2.1)), 0.26, 0.34)
        beam('drewno', p0 + Vector((0, 0, z + 1.1)), p1 + Vector((0, 0, z + 1.1)), 0.18)
        # rim board
        beam('drewno', p0 * 1.02 + Vector((0, 0, z - 0.3)), p1 * 1.02 + Vector((0, 0, z - 0.3)), 0.35, 0.55)


# ---------------------------------------------------------------- smock body, windows, cap, tail pole
def smock_r(z):
    t = (z - S0) / (S1 - S0)
    return SR0 + (SR1 - SR0) * t


TILT = math.atan((SR0 - SR1) * C8 / (S1 - S0))


def smock():
    hull('jasne', oct_pts(SR0, S0) + oct_pts(SR1, S1))
    # weatherboard laps: thin octagonal frusta every ~1.5 studs (the shadow lines read as boards)
    z = S0 + 1.0
    k = 0
    while z < S1 - 0.8:
        r0, r1 = smock_r(z), smock_r(z + 0.35)
        hull('jasne', oct_pts(r0 + 0.12, z) + oct_pts(r1 + 0.03, z + 0.35))
        z += 1.45
        k += 1
    # dark corner posts on the 8 edges + a sill beam
    for p0, p1 in zip(oct_pts(SR0 + 0.12, S0), oct_pts(SR1 + 0.12, S1)):
        beam('drewno', p0, p1, 0.55)
    hull('drewno', oct_pts(SR0 + 0.3, S0) + oct_pts(SR0 + 0.3, S0 + 0.6))
    # a mid band
    zm = S0 + 8.5
    hull('drewno', oct_pts(smock_r(zm) + 0.2, zm) + oct_pts(smock_r(zm + 0.5) + 0.2, zm + 0.5))
    # small door from the gallery (front-left) and windows
    door_a = FRONT + math.pi / 4 * 3
    Md = face_frame(door_a, smock_r(S0 + 2) * C8, S0 + 2.0, TILT)
    boxM('k_dark', Md, (0.05, 0, 0.6), (0.1, 2.2, 3.6))
    for kk in range(3):
        boxM('deski', Md, (0.12, -0.66 + kk * 0.66, 0.5), (0.12, 0.6, 3.4))
    boxM('drewno', Md, (0.18, 0, 2.5), (0.3, 2.8, 0.4))
    for a, zc in ((FRONT, S0 + 4.6), (FRONT + math.pi / 2, S0 + 7.2), (FRONT - math.pi / 4 * 3, S0 + 11.6),
                  (FRONT - math.pi / 2, S0 + 5.0)):
        window(face_frame(a, smock_r(zc) * C8, zc, TILT), zc)


def window(M, zc):
    boxM('ogien', M, (0.04, 0, 0), (0.12, 1.3, 1.7))
    boxM('drewno', M, (0.12, 0, 0), (0.12, 0.16, 1.7))        # cross
    boxM('drewno', M, (0.12, 0, 0.1), (0.12, 1.3, 0.14))
    for sy in (-1, 1):                                          # frame
        boxM('drewno', M, (0.12, sy * 0.78, 0), (0.24, 0.26, 2.1))
        boxM('drewno', M, (0.15, sy * 1.35, 0), (0.12, 0.85, 1.9))  # open shutter
    boxM('drewno', M, (0.12, 0, 1.0), (0.26, 1.8, 0.26))
    boxM('drewno', M, (0.25, 0, -1.0), (0.5, 1.9, 0.24))        # sill
    p = M @ Vector((0.8, 0, 0))
    LIGHTS.append((tuple(p), 70, 10))


def cap():
    z0 = S1
    hull('drewno', oct_pts(SR1 + 0.45, z0 - 0.2) + oct_pts(SR1 + 0.45, z0 + 0.5))   # curb
    prof = [(4.6, z0 + 0.4), (4.4, z0 + 2.0), (3.6, z0 + 3.6), (2.2, z0 + 4.8), (0.0, z0 + 5.5)]
    yf, yb = HUB_Y + 1.4, 4.6
    pts = []
    for y in (yf, yb):
        for x, z in prof:
            pts += [(x, y, z), (-x, y, z)]
    hull('dach', pts)
    # gable boards front and back (cream, slightly inset), trim
    for y, s in ((yf - 0.06, 1), (yb + 0.06, -1)):
        g = [(x * 0.9, z) for x, z in prof] + [(-x * 0.9, z) for x, z in reversed(prof[:-1])]
        g = [(x, z - 0.05) for x, z in g]
        prism('jasne', [(x, z) for x, z in reversed(g)] if s > 0 else g, 0.12, mtx((0, y, 0)))
    # shingle laps along the roof (3 per side) + ridge
    for i in range(len(prof) - 1):
        (xa, za), (xb, zb) = prof[i], prof[i + 1]
        for sx in (-1, 1):
            xm, zm = (xa * 0.35 + xb * 0.65) * 1.03, za * 0.35 + zb * 0.65 + 0.06
            beam('listwy', (sx * xm, yf - 0.25, zm), (sx * xm, yb + 0.25, zm), 0.22, 0.6)
    beam('listwy', (0, yf - 0.4, z0 + 5.55), (0, yb + 0.4, z0 + 5.55), 0.5, 0.7)
    for sx in (-1, 1):  # eave boards
        beam('drewno', (sx * 4.65, yf - 0.3, z0 + 0.4), (sx * 4.65, yb + 0.3, z0 + 0.4), 0.4, 0.3)
    # windshaft out of the front gable + its bearing block
    cyl('drewno', (0, yf + 1.5, HUB_Z), 0.75, HUB_Y - (yf + 1.5) + 0.6, 10, rot=(math.pi / 2, 0, 0))
    boxr('drewno', -1.3, 1.3, yf - 0.4, yf + 0.3, HUB_Z - 1.4, HUB_Z - 0.85)
    # weather-vane on the back of the ridge: pole + arrow (no symbols)
    vy = yb - 0.9
    beam('metal', (0, vy, z0 + 5.6), (0, vy, z0 + 8.4), 0.14)
    prism('metal', [(-1.4, 0.2), (0.9, 0.2), (0.9, 0.5), (1.6, 0.0), (0.9, -0.5), (0.9, -0.2), (-1.4, -0.2),
                    (-1.8, -0.55), (-1.8, 0.55)][::-1], 0.08, mtx((0, vy, z0 + 7.6), (0, 0, math.radians(35))))
    cyl('metal', (0, vy, z0 + 8.4), 0.22, 0.3, 6, 0.0)
    # tail pole down to the knoll with braces and a winch wheel
    ty = 13.6
    tz = ground(0, ty) + 0.5
    top = (0, yb + 0.2, z0 + 0.9)
    beam('drewno', top, (0, ty, tz + 1.0), 0.6)
    for sx in (-1, 1):
        beam('drewno', (sx * 2.8, yb - 0.3, z0 + 0.6), (0, yb + (ty - yb) * 0.32, top[2] + (tz - top[2]) * 0.32), 0.32)
    wy, wz = ty - 0.2, tz + 1.9
    for k in range(8):                                     # spoked wheel facing X
        t = 2 * math.pi * k / 8
        beam('drewno', (0.6, wy, wz), (0.6, wy + 1.6 * math.cos(t), wz + 1.6 * math.sin(t)), 0.16)
    for k in range(10):
        t0, t1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        beam('drewno', (0.6, wy + 1.6 * math.cos(t0), wz + 1.6 * math.sin(t0)),
             (0.6, wy + 1.6 * math.cos(t1), wz + 1.6 * math.sin(t1)), 0.22, 0.3)
    for sx in (-1, 1):
        beam('drewno', (sx * 0.9, ty + 0.8, tz - 0.5), (sx * 0.5, ty - 0.2, tz + 2.4), 0.3)


# ---------------------------------------------------------------- sails (separate objects, origin on the hub)
def sails():
    global BM
    keep = BM
    BM = SAILS
    # hub (poll end) with iron bands
    cyl('drewno', (0, 0.9, 0), 1.25, 1.9, 8, rot=(math.pi / 2, 0, 0))
    for yy in (0.5, -0.6):
        cyl('metal', (0, yy + 0.2, 0), 1.33, 0.4, 8, rot=(math.pi / 2, 0, 0))
    cyl('metal', (0, -1.0, 0), 0.5, 0.5, 8, 0.25, rot=(math.pi / 2, 0, 0))
    for k in range(4):
        th = math.radians(45 + 90 * k)
        d = Vector((math.cos(th), 0, math.sin(th)))
        t = Vector((-math.sin(th), 0, math.cos(th)))        # trailing side (cloth side)

        def P(r, u, y=0.0):
            return d * r + t * u + Vector((0, y, 0))
        # stock (whip)
        beam('drewno', P(0.8, 0, -0.1), P(SAIL_R + 0.3, 0, -0.1), 0.62, 0.7)
        r0, r1 = 2.6, SAIL_R
        # lattice: outer rail, inner rail, cross bars
        beam('drewno', P(r0, 3.55, -0.62), P(r1, 3.55, -0.62), 0.32)
        beam('drewno', P(r0 + 0.6, -0.8, -0.55), P(r1, -0.8, -0.55), 0.22)
        beam('drewno', P(r0, 1.8, -0.72), P(r1, 1.8, -0.72), 0.16, 0.2)   # middle lath over the canvas
        nb = 9
        for i in range(nb):
            r = r0 + (r1 - r0) * i / (nb - 1)
            beam('drewno', P(r, -0.9, -0.66), P(r, 3.7, -0.66), 0.2, 0.26)
        # canvas: a slightly bulging pillow in front of the lattice, tapering a touch toward the hub
        pts = []
        for r in (r0 + 0.35, (r0 + r1) / 2, r1 - 0.25):
            w0 = 0.15 + (0.25 if r < r0 + 1 else 0.0)
            for u in (w0, 1.75, 3.35):
                bul = 0.32 if (u == 1.75 and r != r0 + 0.35 and r != r1 - 0.25) else (0.16 if u == 1.75 or abs(r - (r0 + r1) / 2) < 0.1 else 0.0)
                pts.append(P(r, u, -0.42 - bul * 0.6))
                pts.append(P(r, u, -0.3 + bul * 0.5))
        hull('plotno', pts)
        # tie-down cords where the cloth is pointed at the tip
        beam('drewno', P(r1 - 0.1, 3.4, -0.62), P(r1 + 0.25, 0.1, -0.3), 0.1)
        # a reefing band across the cloth (darker strip reads as sewn canvas)
        rm = (r0 + r1) / 2 - 2.2
        beam('drewno', P(rm, 0.1, -0.56), P(rm, 3.4, -0.56), 0.1, 0.16)
    BM = keep


# ---------------------------------------------------------------- props by the door
def sack(c, s=1.0, rot=0.0, lie=False):
    x, y, z = c
    rr = random.Random(int(x * 100 + y * 37))
    pts = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        for zz, rad in ((0.0, 0.62), (0.35, 0.78), (0.9, 0.72), (1.3, 0.45)):
            rj = rad * rr.uniform(0.92, 1.06) * s
            pts.append((rj * math.cos(a) * 1.15, rj * math.sin(a) * 0.9, zz * s))
    M = mtx(c, (math.pi / 2 if lie else 0, 0, rot))
    hull('worek', pts[::2] if lie else pts, M)
    if not lie:
        hull('drewno', [M @ Vector((0.24 * s * math.cos(a), 0.24 * s * math.sin(a), zz)) for a in (0, 2.1, 4.2)
                       for zz in (1.25 * s, 1.5 * s)])
        hull('worek', [M @ Vector((0.3 * s * math.cos(a), 0.3 * s * math.sin(a), zz)) for a in (0, 1.6, 3.1, 4.7)
                       for zz in (1.5 * s, 1.8 * s)])


def cart(c, rot):
    M = mtx(c, (0, 0, rot))
    wz = 1.35

    def T(p):
        return tuple(M @ Vector(p))
    # wheels (axis along local X)
    for sx in (-1, 1):
        cyl('drewno', T((sx * 1.75, 0, wz)), 1.35, 0.3, 10, rot=(0, math.pi / 2, rot))
        boxM('metal', M, (sx * 1.95, 0, wz), (0.3, 0.55, 0.55))
    beam('drewno', T((-2.0, 0, wz)), T((2.0, 0, wz)), 0.3)
    # bed, sides
    boxM('deski', M, (0, -0.3, wz + 0.55), (2.9, 4.4, 0.25))
    for sx in (-1, 1):
        boxM('deski', M, (sx * 1.4, -0.3, wz + 1.1), (0.16, 4.4, 0.9))
        for yy in (-2.3, -0.3, 1.7):
            boxM('drewno', M, (sx * 1.5, yy, wz + 1.0), (0.2, 0.25, 1.3))
    boxM('deski', M, (0, 1.85, wz + 1.1), (2.9, 0.16, 0.9))
    # shafts resting on the ground, forward (-local Y)
    for sx in (-1, 1):
        beam('drewno', T((sx * 0.9, -2.2, wz + 0.4)), T((sx * 0.8, -6.0, 0.15)), 0.24)
    beam('drewno', T((-0.85, -5.6, 0.35)), T((0.85, -5.6, 0.35)), 0.2)
    # sacks in the cart
    for p, r, lie in (((-0.6, 0.6, wz + 0.68), 0.3, True), ((0.6, 0.4, wz + 0.68), -0.2, True), ((0.0, -1.2, wz + 0.68), 0.5, False)):
        sack(T(p), 0.85, rot + r, lie)


def barrel(c):
    x, y, z = c
    pts = []
    for zz, rad in ((0, 0.62), (0.55, 0.75), (1.1, 0.75), (1.65, 0.62)):
        pts += [(x + rad * math.cos(2 * math.pi * k / 10), y + rad * math.sin(2 * math.pi * k / 10), z + zz) for k in range(10)]
    hull('deski', pts)
    for zz, rad in ((0.25, 0.7), (1.4, 0.7)):
        cyl('metal', (x, y, z + zz), rad + 0.03, 0.14, 10)


def props():
    gy = KT
    # cart left of the door, angled, shafts toward the path
    cart((-5.4, -7.0, gy), math.radians(-28))
    # sacks stacked right of the door
    for p, s, r in (((2.9, -6.9, gy), 1.0, 0.3), ((4.1, -6.2, gy), 0.95, -0.4), ((3.4, -8.1, gy), 0.9, 1.0),
                    ((3.5, -6.6, gy + 1.15), 0.85, 0.7)):
        sack(p, s, r)
    sack((4.6, -7.6, gy + 0.45), 0.9, 0.2, lie=True)
    # spare millstone leaning on the base, and one lying
    M = mtx((5.6, -3.4, gy + 1.55), (math.radians(78), 0, math.radians(-25)))
    hull('k_light', [M @ Vector((1.55 * math.cos(a), 1.55 * math.sin(a), zz)) for a in [2 * math.pi * k / 12 for k in range(12)] for zz in (-0.25, 0.25)])
    hull('k_dark', [M @ Vector((0.4 * math.cos(a), 0.4 * math.sin(a), zz)) for a in [2 * math.pi * k / 6 for k in range(6)] for zz in (-0.3, 0.3)])
    cyl('k_mid', (-6.6, 1.5, gy), 1.5, 0.55, 12)
    cyl('k_dark', (-6.6, 1.5, gy + 0.5), 0.4, 0.1, 6)
    barrel((-2.9, -8.6, gy))
    barrel((-6.9, -2.6, gy))
    # lantern post at the foot of the path, by the road
    ly = -KR + 2.2
    x = 2.6
    z = ground(x, ly)
    beam('drewno', (x, ly, z - 0.5), (x, ly, z + 5.2), 0.45)
    beam('drewno', (x, ly, z + 5.0), (x - 1.6, ly, z + 5.0), 0.3)
    beam('drewno', (x, ly, z + 3.9), (x - 1.0, ly, z + 5.0), 0.2)
    lantern((x - 1.45, ly, z + 3.7), size=1.0, energy=320)
    beam('metal', (x - 1.45, ly, z + 4.3), (x - 1.45, ly, z + 5.0), 0.08)
    # meadow rocks with moss around the knoll foot
    rr = random.Random(9)
    for k in range(9):
        a = rr.uniform(0, 2 * math.pi)
        if abs(math.atan2(math.sin(a - FRONT), math.cos(a - FRONT))) < 0.35:
            continue
        r = rr.uniform(14, 24)
        xx, yy = r * math.cos(a), r * math.sin(a)
        s = rr.uniform(0.7, 1.6)
        zz = ground(xx, yy)
        rock('k_mid', (xx, yy, zz + 0.1), (s * 1.3, s, s * 0.7), 700 + k, 10, 0.3)
        rock('trawa2', (xx + 0.1, yy, zz + s * 0.45), (s * 0.9, s * 0.7, s * 0.3), 800 + k, 8, 0.2)
    # flower clumps on the slopes: a dark grass tuft with a few small yellow heads
    for k in range(22):
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(8.5, 24)
        xx, yy = r * math.cos(a), r * math.sin(a)
        if abs(xx) < 3.4 and yy < -5:
            continue
        zz = ground(xx, yy)
        cyl('trawa2', (xx, yy, zz - 0.1), 0.75, 0.9, 5, 0.0)
        for j in range(3):
            ang = rr.uniform(0, 6.28)
            box('kwiat', (xx + 0.45 * math.cos(ang), yy + 0.45 * math.sin(ang), zz + 0.55 + rr.uniform(0, 0.2)),
                (0.2, 0.2, 0.2), (0.6, 0.6, ang))


# ---------------------------------------------------------------- render-only context
CTXBM = {}
ROAD = [(-60, -420), (-40, -220), (-24, -110), (-10, -56), (6, -42), (40, -38), (120, -46), (260, -70), (500, -90)]


def road_dist(x, y):
    best = 1e9
    for (x0, y0), (x1, y1) in zip(ROAD, ROAD[1:]):
        a, b = Vector((x0, y0)), Vector((x1, y1))
        p = Vector((x, y))
        t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
        best = min(best, (p - (a + (b - a) * t)).length)
    return best


def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    boxr('c_grass2', -3000, 3000, -3000, 3000, -1.0, -0.3)
    # the road from the city comes up from -Y, swings past the knoll foot and runs on east
    for (x0, y0), (x1, y1) in zip(ROAD, ROAD[1:]):
        d = Vector((x1 - x0, y1 - y0, 0)).normalized()
        n = Vector((-d.y, d.x, 0)) * 6
        hull('c_ground', [(x0 + sx * n.x, y0 + sx * n.y, zz) for sx in (-1, 1) for zz in (-0.32, -0.2)] +
             [(x1 + sx * n.x, y1 + sx * n.y, zz) for sx in (-1, 1) for zz in (-0.32, -0.2)])
    # side path from the road to the knoll foot
    hull('c_ground', [(-2, -26, -0.3), (2, -26, -0.3), (-2.6, -42, -0.3), (2.6, -42, -0.3),
                      (-2, -26, -0.21), (2, -26, -0.21), (-2.6, -42, -0.21), (2.6, -42, -0.21)])
    # fields (strips) behind the knoll
    for k in range(10):
        x0 = -120 + k * 24
        boxr('c_field' if k % 2 else 'c_field2', x0, x0 + 22, 40, 110, -0.32, -0.12)
    # trees: oaks (lumpy crowns) and birches, kept off the road and the knoll
    placed = 0
    for k in range(400):
        if placed > 46:
            break
        x, y = rr.uniform(-260, 260), rr.uniform(-160, 260)
        if math.hypot(x, y) < 38 or road_dist(x, y) < 12:
            continue
        if abs(x - (-28 + (y + 130) * 0.2)) < 30 and y < 0:     # keep the view from the road open
            continue
        s = rr.uniform(0.8, 1.4)
        if k % 3:
            cyl('c_trunk', (x, y, -0.3), 0.8 * s, 6 * s, 6, 0.5 * s)
            for j in range(4):
                rock('c_oak' if j % 2 else 'c_oak2', (x + rr.uniform(-2.5, 2.5) * s, y + rr.uniform(-2.5, 2.5) * s,
                                                      (7 + rr.uniform(0, 3)) * s), (4.5 * s, 4.5 * s, 3.6 * s), 3000 + k * 7 + j, 10)
        else:
            cyl('c_bark', (x, y, -0.3), 0.4 * s, 9 * s, 5, 0.25 * s)
            for j in range(3):
                rock('c_birch', (x + rr.uniform(-1, 1) * s, y + rr.uniform(-1, 1) * s, (6.5 + j * 2.2) * s),
                     (2.6 * s, 2.6 * s, 2.4 * s), 5000 + k * 5 + j, 9)
        placed += 1
    # sheaves (stooks) on the fields and by the road
    for k in range(26):
        x, y = rr.uniform(-110, 120), rr.uniform(45, 105)
        if k < 6:
            x, y = rr.uniform(14, 60), rr.uniform(-70, -50)
        cyl('c_field', (x, y, -0.3), 1.1, 2.6, 6, 0.25)
        cyl('c_field2', (x, y, 2.1), 0.5, 0.7, 6, 0.0)
    # rolling hills and far snowy mountains
    for k in range(12):
        x = -500 + k * 90 + rr.uniform(-20, 20)
        rock('c_grass', (x, 330 + rr.uniform(-40, 40), -6), (rr.uniform(70, 110), 60, rr.uniform(18, 34)), 7000 + k, 10, 0.1)
    for k in range(13):
        x = -1000 + k * 160 + rr.uniform(-60, 60)
        y = 1150 + rr.uniform(-80, 220)
        h = rr.choice((0.6, 0.75, 0.9, 1.05)) * rr.uniform(150, 200)
        w = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -1), w, h, 6, 0.0, (0, 0, k * 0.4))
        cyl('c_snow', (x, y, h * 0.7 - 1), w * 0.3 * 1.03, h * 0.3 + 0.5, 6, 0.0, (0, 0, k * 0.4))
    # the 5-stud figure by the door, on the path
    fx, fy = 3.9, -12.4
    fz = ground(fx, fy) - 0.1
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, fz, fz + 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, fz, fz + 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, fz + 2.2, fz + 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, fz + 2.0, fz + 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, fz + 2.0, fz + 3.9)
    box('c_man', (fx, fy, fz + 4.5), (0.8, 0.8, 1.0))
    BM = keep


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
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll, origin=None):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, pal[mname]))
        ob = bpy.data.objects.new(prefix + mname, me)
        if origin is not None:
            ob.location = origin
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
    bg.inputs['Strength'].default_value = 1.1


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
    sc.view_settings.exposure = 0.2
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(74), 0, math.radians(-50)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = (1.0, 0.66, 0.34)
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        # (1) from the road, at distance (eye height on the road)
        ((-25.0, -128.0, 6.0), (0.0, 0.0, 20.0), 44),
        # (2) 3/4 from above (game camera ~35 deg)
        ((44.0, -52.0, 38.0), (0.0, -1.0, 21.0), 30),
        # (3) player height at the foot of the door path, 5-stud figure by the door
        ((-6.0, -23.5, 0.0), (0.5, -5.0, 13.5), 18),
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        if i == 3:
            cam.location.z = ground(loc[0], loc[1]) + 5.4
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    knoll()
    path_and_steps()
    fence()
    stone_base()
    door()
    gallery()
    smock()
    cap()
    props()
    sails()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wiatrak')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'wiatrak_', PAL, model)
    sobjs = build_objects(SAILS, 'wiatrak_skrzydla_', PAL, model, origin=(0, HUB_Y, HUB_Z))
    allo = objs + sobjs
    bpy.context.view_layer.update()
    n, ns = tris(allo), tris(sobjs)
    zs = [(o.matrix_world @ v.co).z for o in allo for v in o.data.vertices]
    print('TRIS', n, 'SAILS', ns, 'HEIGHT', round(max(zs), 2), 'OBJECTS', len(allo),
          'MATERIALS', len({o.data.materials[0].name for o in allo}))
    for o in allo:
        o.select_set(True)
    bpy.context.view_layer.objects.active = allo[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
print("LIGHTS", [(tuple(round(c, 1) for c in p), w) for p, w, r in LIGHTS])
