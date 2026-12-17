"""Posterunek z wozem v01 (swiat.posterunek): the modular waystation set used at every region's outpost
(Posterunek Wąwozu, Osada Leśna, Oaza Karawan, Obóz Traperów, ...). Region-neutral: warm oak, red shingle, cream
canvas, a carved wagon wheel as the only emblem (the wagon network's sign).

Separate objects (each with its origin at its own foot, centre of its footprint, so the game can arrange them):
  posterunek_brama     palisade gate (passage 18 wide x 16 tall) with sharpened-log wings and a roofed lookout
  posterunek_woz       covered wagon + two draft horses (static, no rig) + hitching rail
  posterunek_stajnia   open-front stable with two stalls, hay loft, hay bales, water trough, lantern
  posterunek_tablica   roofed notice board with pinned notes
  posterunek_drogowskaz  signpost with 3 arms and a lantern
  posterunek_ognisko   campfire: stone ring, logs, flames, tripod with pot, two log benches
  posterunek_rekwizyty crates, barrels, sacks, woodpile, lantern post

Units: 1 Blender unit = 1 stud. Layout origin = road centre under the gate at road level; the road runs along Y,
players come from -Y. Blender Z up, GLB Y up. Flat colours (one material per colour).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1.png (approach along the road), <ver>_2.png (3/4 overview), <ver>_3.png (player height
by the wagon, 5-stud figure). Ground, road, hills, pines, mountains and the figure are render-only.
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
    # timber / roof (same family as the gorge tower and windmill, rated 100)
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'kora': '#5A4130', 'sloj': '#C9A574',
    'pal': '#77553A', 'pal2': '#664630', 'dach': '#7A3F2E', 'listwy': '#552C21', 'stare': '#7E6A55',
    # stone
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59', 'mech': '#4F6E3C',
    # wagon
    'plotno': '#DCD0B2', 'plotno2': '#BFAF8C', 'kolo': '#5C3B24', 'czerwien': '#8C3A2A',
    # horses
    'kon1': '#8A5232', 'kon1g': '#2E2019', 'kon2': '#A8A096', 'kon2g': '#3E3832', 'kopyto': '#3A332C',
    'biel': '#ECE6DA', 'skora': '#4A2A1E', 'koc': '#2F4652', 'oko': '#15110E',
    # hay, cloth, paper
    'siano': '#D2B060', 'siano2': '#B8954A', 'worek': '#B9A27A', 'papier': '#E8DEC4', 'papier2': '#D9C9A0',
    'woda': '#3E6F7A',
    'metal': '#2A2A2E', 'zloto': '#C9A050', 'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'zar': '#FF5A10',
    'popiol': '#3A3533', 'szczelina': '#1A1612',
}
EMIT = {'ogien': 1.6, 'plomien': 1.2, 'zar': 1.4}
RENDER_EMIT = {'ogien': 5.0}
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'woda': 0.15}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_dirt': '#6E5C46', 'c_dirt2': '#5F5242',
       'c_rut': '#5E5141', 'c_pine': '#24442F', 'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_snow': '#DCE5F0',
       'c_far': '#3A4660', 'c_far2': '#465373', 'c_man': '#3C4560', 'c_rock': '#6A6862', 'c_flower': '#D9C36A'}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group|material -> bmesh
BM = {}
G = 'brama'
LIGHTS = []   # (pos, watts, range, group)


def bm(m):
    k = m if '|' in m or m.startswith('c_') or ':' in m else G + '|' + m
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
XF = [Matrix.Identity(4)]   # local transform stack (for building props in local coords)


def X():
    return XF[-1]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class local:
    def __init__(self, c, rz=0.0, s=1.0):
        self.M = X() @ mtx(c, (0, 0, rz)) @ Matrix.Scale(s, 4)

    def __enter__(self):
        XF.append(self.M)

    def __exit__(self, *a):
        XF.pop()


def P(p):
    return X() @ Vector(p)


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = X() @ mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    """Convex hull of pts (local coords, through M then the transform stack)."""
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
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def log(m, a, b_, r, n=6, end=None):
    """A round log from a to b; optional end-grain caps (material end)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        for z in (0, d.length):
            pts.append((r * math.cos(an), r * math.sin(an), z))
    hull(m, pts, M)
    if end:
        for z in (-0.04, d.length - 0.04):
            hull(end, [(0.82 * r * math.cos(2 * math.pi * (i + 0.5) / n), 0.82 * r * math.sin(2 * math.pi * (i + 0.5) / n), zz)
                       for i in range(n) for zz in (z, z + 0.08)], M)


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


def ell(m, c, r, nr=8, ns=5, rot=(0, 0, 0), squash=None):
    """Ellipsoid hull, radii r=(rx, ry, rz)."""
    pts = []
    for j in range(1, ns):
        th = math.pi * j / ns
        for i in range(nr):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nr
            pts.append((r[0] * math.sin(th) * math.cos(ph), r[1] * math.sin(th) * math.sin(ph), r[2] * math.cos(th)))
    pts += [(0, 0, r[2]), (0, 0, -r[2])]
    if squash:
        pts = [squash(p) for p in pts]
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M):
    """Flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=X() @ M, verts=b.verts)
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


def lantern(c, size=1.0, watts=260, rng=18):
    x, y, z = c
    s = size
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('metal', (x, y, z + 1.08 * s), (0.08 * s, 0.4 * s, 0.4 * s))   # ring
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    LIGHTS.append((tuple(P((x, y, z))), watts * s * s, rng, G))


def wheel_emblem(c, r, face_rot, depth=0.25, mat='zloto', n=10, spokes=6):
    """Carved wagon wheel (the outpost network's sign), in the local XZ plane of face_rot."""
    M = mtx(c, face_rot)
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        prism(mat, [(r * math.cos(a0), r * math.sin(a0)), (r * math.cos(a1), r * math.sin(a1)),
                    (0.78 * r * math.cos(a1), 0.78 * r * math.sin(a1)), (0.78 * r * math.cos(a0), 0.78 * r * math.sin(a0))][::-1],
              depth, M)
    for i in range(spokes):
        a = math.pi * i / spokes * 2
        ca, sa = math.cos(a), math.sin(a)
        w = 0.07 * r
        prism(mat, [(-sa * w, ca * w), (0.8 * r * ca - sa * w, 0.8 * r * sa + ca * w),
                    (0.8 * r * ca + sa * w, 0.8 * r * sa - ca * w), (sa * w, -ca * w)][::-1], depth * 0.9, M)
    hp = [(0.2 * r * math.cos(2 * math.pi * i / 8), 0.2 * r * math.sin(2 * math.pi * i / 8)) for i in range(8)]
    prism(mat, hp, depth * 1.3, M)


def shingle_roof(x0, x1, y0, y1, z_eave, z_ridge, rows=5, ridge_axis='x', over=0.0):
    """Gabled roof: two slabs + shingle strips + ridge + barge boards; ridge along X at y mid."""
    ym = (y0 + y1) / 2
    for s in (-1, 1):
        ye = y0 if s < 0 else y1
        a = Vector((x0, ye, z_eave))
        # slab as a hull of 8 points
        th = 0.35
        pts = []
        for x in (x0, x1):
            pts += [(x, ye, z_eave), (x, ym, z_ridge), (x, ye, z_eave + th), (x, ym, z_ridge + th)]
        hull('dach', pts)
        for k in range(rows):
            t = (k + 0.5) / rows
            yy = ye + (ym - ye) * t
            zz = z_eave + (z_ridge - z_eave) * t + th + 0.05
            t2 = (k + 0.5 - 0.55) / rows
            yy2 = ye + (ym - ye) * max(t2, -0.03)
            zz2 = z_eave + (z_ridge - z_eave) * max(t2, -0.03) + th + 0.05
            hull('listwy', [(x0 - 0.1, yy, zz), (x1 + 0.1, yy, zz), (x0 - 0.1, yy2, zz2 - 0.12), (x1 + 0.1, yy2, zz2 - 0.12),
                            (x0 - 0.1, yy, zz + 0.16), (x1 + 0.1, yy, zz + 0.16)])
        del a
    beam('belki', (x0 - 0.3, ym, z_ridge + 0.45), (x1 + 0.3, ym, z_ridge + 0.45), 0.55)
    for x in (x0 - 0.12, x1 + 0.12):
        for s in (-1, 1):
            ye = y0 if s < 0 else y1
            beam('belki', (x, ye - s * 0.05, z_eave + 0.1), (x, ym, z_ridge + 0.5), 0.3, 0.55)


# ================================================================ GATE: palisade, gatehouse, lookout
PASS = 9.6   # inner face of the gate posts (passage 19.2 wide)


def palisade_log(x, y, h, rr, r=0.78):
    lean = rr.uniform(-0.03, 0.03)
    top = Vector((x + lean * h, y + rr.uniform(-0.02, 0.02) * h, h))
    mat = 'pal' if rr.random() < 0.6 else 'pal2'
    n = 7
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n + rr.uniform(-0.1, 0.1)
        pts.append((x + r * math.cos(a), y + r * math.sin(a), -0.4))
        pts.append((top.x + r * 0.95 * math.cos(a), top.y + r * 0.95 * math.sin(a), h))
    hull(mat, pts)
    tip = top + Vector((rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), 1.6 + rr.uniform(-0.2, 0.3)))
    pts = [(top.x + r * 0.95 * math.cos(2 * math.pi * (i + 0.5) / n), top.y + r * 0.95 * math.sin(2 * math.pi * (i + 0.5) / n), h)
           for i in range(n)] + [tuple(tip)]
    hull('sloj', pts)


def gate():
    global G
    G = 'brama'
    rr = random.Random(11)
    # --- palisade wings: sharpened logs, two rails and props behind (+Y), earth/stone footing
    for side in (-1, 1):
        x = side * (PASS + 2.4)
        k = 0
        while abs(x) < 36:
            # slight inward curve at the ends (wings reach toward the approach)
            ax = abs(x)
            y = -max(0.0, ax - 28) * 0.9 + 0.6
            h = 12.4 + rr.uniform(-0.8, 0.9) - max(0.0, ax - 30) * 0.15
            palisade_log(x, y, h, rr)
            k += 1
            x += side * 1.5
        for z in (3.4, 9.0):
            beam('belki', (side * (PASS + 1.6), 1.6, z), (side * 28.5, 1.6, z), 0.55, 0.45)
            beam('belki', (side * 28.5, 1.6, z), (side * 35.8, -6.0 + 1.6, z), 0.55, 0.45)
        for xx in (16.0, 24.0, 32.0):
            yy = 1.6 + (-max(0.0, xx - 28) * 0.9)
            beam('drewno', (side * xx, yy + 0.2, 8.6), (side * xx, yy + 4.6, -0.2), 0.55)
            box('k_dark', (side * xx, yy + 4.8, 0.0), (1.2, 1.2, 0.6), (0, 0, 0.4))
        # footing stones along the front
        for j in range(9):
            xx = side * (PASS + 3 + j * 2.9 + rr.uniform(-0.5, 0.5))
            yy = -max(0.0, abs(xx) - 28) * 0.9 - 0.4
            rock('kamien' if j % 2 else 'k_dark', (xx, yy, 0.0), (1.0, 0.8, 0.6), 700 + j + side * 30, 9, flat=0.2)
    # --- gate posts: big square timbers on stone plinths
    for side in (-1, 1):
        x0 = side * PASS
        xi, xo = (x0, x0 + side * 2.0)
        lo, hi = min(xi, xo), max(xi, xo)
        boxr('kamien', lo - 0.4, hi + 0.4, -1.6, 1.6, -0.3, 1.6)
        boxr('kamien2', lo - 0.2, hi + 0.2, -1.4, 1.4, 1.6, 2.0)
        boxr('drewno', lo, hi, -1.0, 1.0, 2.0, 21.0)
        # iron bands
        for z in (4.0, 12.0):
            boxr('metal', lo - 0.06, hi + 0.06, -1.06, 1.06, z, z + 0.35)
        # knee braces under the lintel
        beam('drewno', (x0, -0.4, 13.6), (x0 - side * 2.8, -0.4, 16.0), 0.7)
        # post cap
        cyl('belki', ((lo + hi) / 2, 0, 21.0), 1.3, 0.6, 4, 0.2, (0, 0, math.pi / 4))
    # lintel (double) and the beam over the passage
    boxr('belki', -PASS - 2.4, PASS + 2.4, -1.2, -0.2, 16.0, 17.4)
    boxr('belki', -PASS - 2.4, PASS + 2.4, 0.2, 1.2, 16.0, 17.4)
    # walkway floor over the gate + breastwork of planks on the front, roof above
    boxr('deski', -PASS - 2.6, PASS + 2.6, -1.6, 2.4, 17.4, 17.9)
    for i in range(14):
        x = -PASS - 1.8 + i * 1.55
        boxr('deski' if i % 2 else 'drewno', x - 0.72, x + 0.72, -1.55, -1.1, 17.9, 20.6 + 0.15 * (i % 3 == 0))
    boxr('belki', -PASS - 2.6, PASS + 2.6, -1.75, -1.0, 20.5, 20.95)
    shingle_roof(-PASS - 3.4, PASS + 3.4, -2.9, 3.6, 21.0, 25.2, rows=5)
    # gable infill (plank triangles)
    for x in (-PASS - 2.4, PASS + 2.4):
        prism('deski', [(-2.4, 21.0), (2.9, 21.0), (0.25, 24.6)], 0.3, mtx((x, 0.25, 0), (0, 0, math.pi / 2)))
    # carved sign board under the lintel front with the wagon wheel
    # (passage clearance: nothing in x -9.6..9.6 below z 14.2)
    boxr('deski', -5.2, 5.2, -1.7, -1.25, 14.4, 17.2)
    boxr('belki', -5.4, 5.4, -1.8, -1.2, 17.1, 17.4)
    boxr('belki', -5.4, 5.4, -1.8, -1.2, 14.2, 14.5)
    wheel_emblem((0, -1.85, 15.8), 1.05, (0, 0, 0), depth=0.22)
    for x in (-3.2, -2.2, 2.2, 3.2):   # little painted notches either side (no text)
        boxr('zloto', x - 0.35, x + 0.35, -1.85, -1.72, 15.65, 15.95)
    # --- gate wings: plank doors open inward (+Y), Z bracing and iron straps
    for side in (-1, 1):
        hx = side * (PASS - 0.2)
        ang = math.radians(98) * side
        with local((hx, 1.2, 0), -ang + (math.pi if side > 0 else 0)):
            # door in local +X from hinge, width 9.2, height 14
            for i in range(6):
                x = 0.2 + i * 1.5
                boxr('deski' if i % 2 else 'drewno', x, x + 1.45, -0.3, 0.3, 0.4, 14.2 - (0.4 if i % 2 else 0))
            for z in (2.4, 7.0, 11.8):
                boxr('belki', 0.1, 9.2, 0.3, 0.75, z, z + 0.9)
            beam('belki', (0.8, 0.52, 3.2), (8.6, 0.52, 11.6), 0.7, 0.45)
            for z in (2.6, 12.0):
                boxr('metal', -0.1, 3.0, -0.38, -0.3, z, z + 0.4)
    # --- lookout tower (left of the gate): four log legs, plank breastwork, pyramid roof, pennant
    LX, LY = -PASS - 7.0, 3.6
    hw = 3.2
    for dx in (-1, 1):
        for dy in (-1, 1):
            log('drewno', (LX + dx * hw, LY + dy * hw, -0.2), (LX + dx * (hw - 0.4), LY + dy * (hw - 0.4), 22.8), 0.55, 6)
    for z in (5.0, 11.0):
        for (a, b) in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
            beam('belki', (LX + a[0] * hw, LY + a[1] * hw, z), (LX + b[0] * hw, LY + b[1] * hw, z), 0.4)
    for (a, b) in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((1, -1), (1, 1)), ((-1, -1), (-1, 1))):
        beam('belki', (LX + a[0] * hw, LY + a[1] * hw, 5.0), (LX + b[0] * hw, LY + b[1] * hw, 11.0), 0.32)
    boxr('deski', LX - hw - 0.8, LX + hw + 0.8, LY - hw - 0.8, LY + hw + 0.8, 15.0, 15.6)
    boxr('belki', LX - hw - 0.9, LX + hw + 0.9, LY - hw - 0.9, LY + hw + 0.9, 14.6, 15.0)
    # breastwork: vertical planks on 3 sides (front -Y, outer -X, back), the gate side open to the walkway
    E = hw + 0.75
    for i in range(6):
        x = LX - E + 0.6 + i * (2 * E - 1.2) / 5
        boxr('deski' if i % 2 else 'drewno', x - 0.6, x + 0.6, LY - E - 0.25, LY - E + 0.2, 15.6, 18.6 + 0.2 * (i % 2))
        boxr('deski' if i % 2 == 0 else 'drewno', x - 0.6, x + 0.6, LY + E - 0.2, LY + E + 0.25, 15.6, 18.4)
    for i in range(5):
        y = LY - E + 0.8 + i * (2 * E - 1.6) / 4
        boxr('deski' if i % 2 else 'drewno', LX - E - 0.25, LX - E + 0.2, y - 0.65, y + 0.65, 15.6, 18.5)
    boxr('belki', LX - E - 0.35, LX + E + 0.35, LY - E - 0.4, LY - E + 0.3, 18.5, 18.9)
    # pyramid roof
    rz = 22.8
    hull('dach', [(LX - E - 0.9, LY - E - 0.9, rz), (LX + E + 0.9, LY - E - 0.9, rz), (LX + E + 0.9, LY + E + 0.9, rz),
                  (LX - E - 0.9, LY + E + 0.9, rz), (LX, LY, rz + 5.2), (LX - E - 0.9, LY - E - 0.9, rz + 0.35),
                  (LX + E + 0.9, LY - E - 0.9, rz + 0.35), (LX + E + 0.9, LY + E + 0.9, rz + 0.35), (LX - E - 0.9, LY + E + 0.9, rz + 0.35)])
    for k in range(3):   # shingle courses as a stepped band
        t = 0.18 + k * 0.27
        e = (E + 1.0) * (1 - t)
        z = rz + 0.4 + 5.2 * t
        hull('listwy', [(LX + sx * e, LY + sy * e, z) for sx in (-1, 1) for sy in (-1, 1)]
             + [(LX + sx * (e - 0.6), LY + sy * (e - 0.6), z + 0.62) for sx in (-1, 1) for sy in (-1, 1)])
    beam('metal', (LX, LY, rz + 5.0), (LX, LY, rz + 8.6), 0.16)
    prism('czerwien', [(0, 0), (3.2, -0.5), (2.6, -0.85), (3.2, -1.25), (0, -1.6)], 0.12, mtx((LX, LY, rz + 8.4)))
    # ladder from the yard side
    for dx in (-0.75, 0.75):
        beam('drewno', (LX + 1.6 + dx, LY + hw + 1.6, 0.0), (LX + 1.6 + dx, LY + hw + 0.5, 15.0), 0.28)
    for k in range(12):
        z = 1.0 + k * 1.2
        y = LY + hw + 1.6 - (z / 15.0) * 1.1
        beam('belki', (LX + 0.7, y, z), (LX + 2.5, y, z), 0.2)
    # lanterns on brackets at the gate posts (outer face) and under the lookout
    for side in (-1, 1):
        x = side * (PASS + 1.0)
        beam('metal', (x, -1.0, 11.0), (x, -2.6, 11.0), 0.2)
        beam('metal', (x, -1.0, 9.8), (x, -2.0, 11.0), 0.16)
        beam('metal', (x, -2.5, 11.0), (x, -2.5, 10.4), 0.1)
        lantern((x, -2.5, 9.7), 1.0, 300, 20)
    beam('metal', (LX, LY - hw - 0.9, 14.6), (LX, LY - hw - 0.9, 13.2), 0.1)
    lantern((LX, LY - hw - 0.9, 12.6), 0.9, 220, 16)
    # banner-less: a shield-shaped plank with the wheel on the lookout front
    prism('deski', [(-1.4, 1.4), (1.4, 1.4), (1.4, -0.4), (0, -1.6), (-1.4, -0.4)], 0.3, mtx((LX, LY - E - 0.45, 17.1)))
    wheel_emblem((LX, LY - E - 0.66, 17.2), 0.95, (0, 0, 0), depth=0.16)


# ================================================================ WAGON + HORSES
def wagon_wheel(c, r, n=10):
    x, y, z = c
    th = 0.5
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = (x, y + r * math.cos(a0), z + r * math.sin(a0))
        p1 = (x, y + r * math.cos(a1), z + r * math.sin(a1))
        q0 = (x, y + (r - 0.38) * math.cos(a0), z + (r - 0.38) * math.sin(a0))
        q1 = (x, y + (r - 0.38) * math.cos(a1), z + (r - 0.38) * math.sin(a1))
        hull('kolo', [(px - th / 2, py, pz) for px, py, pz in (p0, p1, q0, q1)] + [(px + th / 2, py, pz) for px, py, pz in (p0, p1, q0, q1)])
        # iron tyre
        p0o = (x, y + (r + 0.1) * math.cos(a0), z + (r + 0.1) * math.sin(a0))
        p1o = (x, y + (r + 0.1) * math.cos(a1), z + (r + 0.1) * math.sin(a1))
        hull('metal', [(px + d, py, pz) for px, py, pz in (p0, p1, p0o, p1o) for d in (-th / 2 - 0.02, th / 2 + 0.02)])
    for i in range(8):
        a = 2 * math.pi * (i + 0.25) / 8
        beam('kolo', (x, y + 0.25 * math.cos(a), z + 0.25 * math.sin(a)), (x, y + (r - 0.3) * math.cos(a), z + (r - 0.3) * math.sin(a)), 0.2, 0.26)
    cyl('drewno', (x - 0.45, y, z), 0.42, 0.9, 8, rot=(0, math.pi / 2, 0))
    cyl('metal', (x - 0.55, y, z), 0.22, 1.1, 6, rot=(0, math.pi / 2, 0))


def horse(c, rz, coat, mane, blaze=True, look=0.0):
    """Charming draft horse, facing local -Y. Withers ~4.9, head top ~6.6, feathered hooves."""
    with local(c, rz):
        # body barrel (slightly heavier chest)
        ell(coat, (0, -0.2, 3.65), (0.98, 2.35, 1.08), 10, 6)
        ell(coat, (0, -1.6, 3.85), (0.92, 0.95, 1.08), 8, 5)          # chest/shoulder
        ell(coat, (0, 1.55, 3.85), (0.98, 0.95, 1.0), 8, 5)           # rump
        # neck: arched, leaning forward
        hull(coat, [(sx * 0.62, -1.7, 3.6) for sx in (-1, 1)] + [(sx * 0.6, -1.3, 4.8) for sx in (-1, 1)]
             + [(sx * 0.42, -2.75, 5.95) for sx in (-1, 1)] + [(sx * 0.42, -2.35, 6.35) for sx in (-1, 1)]
             + [(0, -2.4, 3.9), (0, -1.5, 5.1)])
        # head (turned slightly by `look`)
        with local((0, -2.55, 6.1), look):
            hull(coat, [(sx * 0.46, 0.15, 0.35) for sx in (-1, 1)] + [(sx * 0.5, -0.1, -0.25) for sx in (-1, 1)]
                 + [(sx * 0.34, -1.5, -0.75) for sx in (-1, 1)] + [(sx * 0.3, -1.6, -1.25) for sx in (-1, 1)]
                 + [(sx * 0.3, -0.75, -0.95) for sx in (-1, 1)] + [(0, -0.4, 0.45)])
            # rounded cheeks (jowls) so the head is not a plank
            for sx in (-1, 1):
                ell(coat, (sx * 0.2, -0.55, -0.45), (0.32, 0.55, 0.42), 6, 4)
            # muzzle darker/white
            hull('kon1g' if coat == 'kon2' else 'kopyto' if not blaze else 'biel',
                 [(sx * 0.32, -1.45, -0.72) for sx in (-1, 1)] + [(sx * 0.33, -1.66, -1.28) for sx in (-1, 1)]
                 + [(sx * 0.3, -1.2, -1.15) for sx in (-1, 1)])
            if blaze:
                hull('biel', [(sx * 0.13, -0.32 - 0.35 * t, 0.2 - 0.55 * t + 0.02) for sx in (-1, 1) for t in (0, 1.6)]
                     + [(sx * 0.1, -0.32 - 0.35 * t - 0.12, 0.2 - 0.55 * t + 0.12) for sx in (-1, 1) for t in (0, 1.6)])
            for sx in (-1, 1):
                box('oko', (sx * 0.47, -0.45, -0.05), (0.08, 0.26, 0.2), (0, 0, -sx * 0.25))
                box('biel', (sx * 0.49, -0.42, -0.0), (0.04, 0.08, 0.07))
                # ears
                hull(coat, [(sx * 0.3, 0.05, 0.35), (sx * 0.12, 0.1, 0.35), (sx * 0.22, -0.12, 0.35),
                            (sx * 0.3, 0.02, 0.95)])
                # nostril
                box('oko', (sx * 0.19, -1.67, -1.05), (0.1, 0.04, 0.1))
            # forelock
            hull(mane, [(0, 0.05, 0.5), (sx * 0.2, -0.1, 0.42) if False else (0.2, -0.1, 0.42), (-0.2, -0.1, 0.42), (0.05, -0.5, -0.05), (-0.08, -0.45, 0.0)])
            # halter (leather straps): noseband + cheek
            hull('skora', [(sx * 0.37, -1.1 + d, -0.9 + e) for sx in (-1, 1) for d in (0, 0.18) for e in (0, 0.2)]
                 + [(0, -1.4, -0.65), (0, -1.25, -0.6)])
            for sx in (-1, 1):
                beam('skora', (sx * 0.49, -0.05, 0.15), (sx * 0.4, -1.0, -0.75), 0.06, 0.12)
        # mane along the neck crest
        hull(mane, [(sx * 0.18, -1.3, 4.95) for sx in (-1, 1)] + [(sx * 0.16, -2.35, 6.45) for sx in (-1, 1)]
             + [(0, -1.1, 5.45), (0, -2.2, 6.85), (0, -1.65, 6.15)])
        # legs: tapered, slight bend; feathered fetlocks
        for sx in (-1, 1):
            for (ly, fwd) in ((-1.65, 1), (1.6, -1)):
                lx = sx * 0.55
                hull(coat, [(lx + 0.33 * math.cos(a), ly + 0.4 * math.sin(a), 3.2) for a in [i * 1.047 for i in range(6)]]
                     + [(lx + 0.2 * math.cos(a), ly + 0.06 * fwd + 0.22 * math.sin(a), 1.3) for a in [i * 1.047 for i in range(6)]])
                hull(coat if not blaze else coat, [(lx + 0.2 * math.cos(a), ly + 0.06 * fwd + 0.22 * math.sin(a), 1.35) for a in [i * 1.047 for i in range(6)]]
                     + [(lx + 0.17 * math.cos(a), ly + 0.04 * fwd + 0.18 * math.sin(a), 0.8) for a in [i * 1.047 for i in range(6)]])
                # feathers: white/cream flared at the fetlock
                cyl('biel', (lx, ly + 0.02, 0.22), 0.4, 0.75, 7, 0.2)
                cyl('kopyto', (lx, ly + 0.02, 0.0), 0.34, 0.24, 7, 0.32)
        # tail
        hull(mane, [(0, 2.95, 4.35), (0.18, 2.85, 4.4), (-0.18, 2.85, 4.4), (0.28, 3.25, 2.6), (-0.28, 3.25, 2.6),
                    (0, 3.4, 1.9), (0.15, 3.05, 3.2)])
        # harness: collar (padded ring around the neck base), hames, saddle pad, breeching strap, blanket
        with local((0, -1.95, 4.65), 0):
            n = 10
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                rx, rzz = 0.82, 1.08
                pts = []
                for a in (a0, a1):
                    for (rr_, dy) in ((1.0, -0.22), (1.0, 0.22), (1.22, 0.0)):
                        pts.append((rr_ * rx * math.cos(a), dy - 0.1 * math.sin(a), rr_ * rzz * math.sin(a)))
                hull('skora', pts, mtx((0, 0, 0), (math.radians(-28), 0, 0)))
            for sx in (-1, 1):
                beam('zloto', (sx * 0.95, 0.05, -0.6), (sx * 0.75, -0.2, 1.25), 0.12, 0.16)
        # blanket with gold trim
        hull('koc', [(sx * 1.08, y, z) for sx in (-1, 1) for (y, z) in ((-0.9, 3.1), (0.6, 3.1))]
             + [(sx * 0.55, y, 4.78) for sx in (-1, 1) for y in (-0.95, 0.65)] + [(0, -0.95, 4.82), (0, 0.65, 4.82)])
        for sx in (-1, 1):
            boxr('zloto', sx * 1.1 - 0.06, sx * 1.1 + 0.06, -0.92, 0.62, 3.05, 3.22) if sx > 0 else \
                boxr('zloto', sx * 1.1 - 0.06, sx * 1.1 + 0.06, -0.92, 0.62, 3.05, 3.22)
            # traces (straps) from collar back toward the wagon
            beam('skora', (sx * 0.95, -1.7, 4.0), (sx * 1.02, 2.9, 3.6), 0.08, 0.2)
        # belly band
        hull('skora', [(sx * 1.02, y, 3.3) for sx in (-1, 1) for y in (-0.5, -0.25)] + [(0, y, 2.55) for y in (-0.5, -0.25)])


def wagon():
    global G
    G = 'woz'
    # bed: plank sides on a frame, floor at 3.0
    boxr('belki', -2.3, 2.3, -5.4, 5.4, 2.6, 3.0)
    for sx in (-1, 1):
        for k, z in enumerate((3.0, 3.75, 4.5)):
            boxr('deski' if k % 2 else 'drewno', sx * 2.55 - 0.2, sx * 2.55 + 0.2, -5.6, 5.6, z, z + 0.72)
        for y in (-5.3, -2.65, 0.0, 2.65, 5.3):
            boxr('belki', sx * 2.8 - 0.15, sx * 2.8 + 0.15, y - 0.2, y + 0.2, 2.6, 5.5)
        # red painted rail on top of the side
        boxr('czerwien', sx * 2.62 - 0.3, sx * 2.62 + 0.3, -5.8, 5.8, 5.2, 5.5)
    for sy in (-1, 1):
        boxr('drewno', -2.3, 2.3, sy * 5.5 - 0.2, sy * 5.5 + 0.2, 3.0, 4.6 if sy < 0 else 5.2)
    # axles + wheels: big rear, smaller front
    for (y, r) in ((3.4, 2.15), (-3.6, 1.75)):
        boxr('belki', -3.0, 3.0, y - 0.25, y + 0.25, r - 0.25, r + 0.25)
        boxr('belki', -1.0, 1.0, y - 0.5, y + 0.5, r + 0.2, 2.65)
        for sx in (-1, 1):
            with local((sx * 3.15, 0, 0), 0 if sx > 0 else math.pi):
                wagon_wheel((0, y if sx > 0 else -y, r), r)
    # canvas cover: an arched shell with flared, puckered ends; dark interior; hoop ribs
    W, H0 = 2.85, 5.4
    prof = []
    N = 9
    for i in range(N + 1):
        a = math.pi * i / N
        prof.append((math.cos(a), math.sin(a)))
    rings = [(-6.3, 1.1, 1.06), (-4.6, 1.0, 1.0), (-1.6, 1.0, 1.02), (1.6, 1.0, 1.0), (4.6, 1.0, 1.0), (6.1, 1.08, 1.05)]
    HH = 4.1
    b = bmesh.new()
    outer, inner = [], []
    for (y, sw, sh) in rings:
        ro, ri = [], []
        for (cx, cz) in prof:
            ro.append(b.verts.new(P((cx * W * sw, y, H0 + cz * HH * sh))))
            ri.append(b.verts.new(P((cx * (W * sw - 0.16), y, H0 + cz * (HH * sh - 0.16)))))
        outer.append(ro)
        inner.append(ri)
    for k in range(len(rings) - 1):
        for i in range(N):
            b.faces.new([outer[k][i], outer[k + 1][i], outer[k + 1][i + 1], outer[k][i + 1]][::-1])
            b.faces.new([inner[k][i], inner[k][i + 1], inner[k + 1][i + 1], inner[k + 1][i]][::-1])
    for k in (0, len(rings) - 1):
        for i in range(N):
            f = b.faces.new([outer[k][i], outer[k][i + 1], inner[k][i + 1], inner[k][i]])
    for k in range(len(rings) - 1):
        for i in (0, N):
            b.faces.new([outer[k][i], inner[k][i], inner[k + 1][i], outer[k + 1][i]])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, 'plotno')
    # ribs (hoops) and tie-down ropes
    for (y, sw, sh) in rings[1:-1]:
        for i in range(N):
            (c0, z0), (c1, z1) = prof[i], prof[i + 1]
            beam('plotno2', (c0 * (W + 0.07), y, H0 + z0 * (HH + 0.07)), (c1 * (W + 0.07), y, H0 + z1 * (HH + 0.07)), 0.32, 0.12)
    # back puckered opening: drawstring ring + dark inside
    hull('szczelina', [(x * 1.7, 6.0, H0 + z * 2.6) for x, z in prof] + [(x * 1.7, 6.05, H0 + z * 2.6) for x, z in prof])
    hull('szczelina', [(x * 2.0, -6.15, H0 + z * 3.0) for x, z in prof] + [(x * 2.0, -6.2, H0 + z * 3.0) for x, z in prof])
    # driver's bench + footboard, brake lever
    boxr('deski', -2.2, 2.2, -6.5, -5.4, 5.3, 5.65)
    boxr('belki', -2.2, 2.2, -5.6, -5.3, 5.65, 6.6)
    beam('drewno', (-2.0, -5.5, 3.0), (-2.0, -6.3, 5.3), 0.3)
    beam('drewno', (2.0, -5.5, 3.0), (2.0, -6.3, 5.3), 0.3)
    boxr('deski', -2.0, 2.0, -7.8, -6.6, 3.6, 3.85)
    beam('belki', (-1.6, -6.6, 3.7), (-1.6, -7.8, 3.7), 0.3)
    beam('belki', (1.6, -6.6, 3.7), (1.6, -7.8, 3.7), 0.3)
    beam('drewno', (2.7, -5.2, 3.2), (2.9, -6.4, 6.4), 0.18)
    # lantern hanging from the front hoop on a hook
    beam('metal', (2.4, -5.0, 8.6), (3.3, -5.6, 8.6), 0.14)
    beam('metal', (3.3, -5.6, 8.6), (3.3, -5.6, 8.0), 0.08)
    lantern((3.3, -5.6, 7.35), 0.75, 220, 14)
    # cargo visible at the back: barrel, sacks, crate
    cyl('drewno', (0.8, 4.6, 3.0), 0.75, 1.7, 8, 0.75)
    for z in (3.35, 4.35):
        cyl('metal', (0.8, 4.6, z), 0.79, 0.14, 8)
    ell('worek', (-1.1, 4.9, 3.6), (0.8, 0.55, 0.65), 7, 4)
    ell('worek', (-0.9, 4.3, 4.5), (0.7, 0.5, 0.55), 7, 4)
    boxr('deski', -0.6, 1.6, 3.2, 4.0, 3.0, 4.2)
    # cargo stacked behind the driver (seen through the front opening)
    boxr('deski', -1.9, 0.1, -4.6, -2.8, 3.0, 4.8)
    boxr('drewno', -1.95, 0.15, -4.65, -2.75, 4.5, 4.75)
    boxr('deski', 0.3, 1.9, -4.4, -3.0, 3.0, 4.2)
    ell('worek', (1.1, -3.7, 4.75), (0.8, 0.65, 0.55), 7, 4)
    ell('worek', (-0.9, -3.6, 5.3), (0.75, 0.6, 0.5), 7, 4)
    cyl('drewno', (-0.4, -1.2, 3.0), 0.7, 1.6, 8, 0.7)
    cyl('metal', (-0.4, -1.2, 4.2), 0.74, 0.13, 8)
    # spare wheel? no: a bucket hanging at the back, a coiled rope on the side
    cyl('drewno', (1.8, 6.2, 3.2), 0.38, 0.6, 7, 0.48)
    beam('metal', (1.8, 5.85, 3.7), (1.8, 5.85, 4.6), 0.06)
    cyl('worek', (-2.95, -1.0, 4.4), 0.55, 0.22, 8, rot=(0, math.pi / 2, 0))
    # tongue (pole) to the horses, doubletree, yoke
    beam('belki', (0, -5.2, 2.7), (0, -15.6, 4.2), 0.42)
    boxr('belki', -2.4, 2.4, -7.7, -7.3, 2.8, 3.1)
    for sx in (-1, 1):
        beam('drewno', (sx * 0.4, -7.5, 2.95), (sx * 1.8, -7.5, 2.95), 0.25)
    boxr('belki', -2.0, 2.0, -15.0, -14.6, 4.6, 4.95)
    # horses: bay on the left, grey on the right
    horse((-1.3, -11.3, 0), 0.0, 'kon1', 'kon1g', blaze=True, look=0.18)
    horse((1.3, -11.3, 0), 0.0, 'kon2', 'kon2g', blaze=False, look=-0.12)
    # hitching rail in front, lead ropes to the halters
    for sx in (-1, 1):
        log('drewno', (sx * 3.6, -17.2, -0.3), (sx * 3.6, -17.2, 4.0), 0.32, 6)
        cyl('sloj', (sx * 3.6, -17.2, 4.0), 0.3, 0.06, 6)
    log('kora', (-4.1, -17.2, 3.4), (4.1, -17.2, 3.4), 0.24, 6, end='sloj')
    for sx in (-1, 1):
        hx = sx * 1.3 + (0.18 if sx < 0 else -0.12) * -1.6
        beam('worek', (sx * 1.3 + (-0.3 if sx < 0 else 0.2), -14.6, 4.85), (sx * 1.6, -17.2, 3.5), 0.07)
        boxr('worek', sx * 1.6 - 0.2, sx * 1.6 + 0.2, -17.45, -16.95, 3.1, 3.7)
    # water bucket for the horses
    cyl('drewno', (-3.0, -15.6, 0), 0.6, 0.85, 8, 0.7)
    cyl('woda', (-3.0, -15.6, 0.7), 0.6, 0.06, 8)
    cyl('metal', (-3.0, -15.6, 0.45), 0.66, 0.12, 8)


# ================================================================ STABLE
def stable():
    """Open front at local -Y; 14 x 9 footprint; two stalls, loft with hay, trough, lantern."""
    global G
    G = 'stajnia'
    W, D = 7.0, 4.5
    boxr('kamien', -W - 0.3, W + 0.3, -D - 0.3, D + 0.3, -0.3, 0.35)
    boxr('siano2', -W + 0.2, W - 0.2, -D + 0.2, D - 0.2, 0.35, 0.45)
    # posts
    for x in (-W, -W / 3, W / 3, W):
        boxr('drewno', x - 0.45, x + 0.45, -D - 0.45, -D + 0.45, 0.3, 8.2)
        beam('drewno', (x, -D, 6.2), (x + (1.6 if x < W else -1.6), -D, 7.9), 0.35)
        if x == W or x == -W:
            beam('drewno', (x, -D, 6.2), (x - math.copysign(1.6, x), -D, 7.9), 0.35)
        boxr('drewno', x - 0.4, x + 0.4, D - 0.4, D + 0.4, 0.3, 8.2)
    boxr('belki', -W - 0.6, W + 0.6, -D - 0.55, -D + 0.45, 7.9, 8.7)
    boxr('belki', -W - 0.6, W + 0.6, D - 0.45, D + 0.55, 7.9, 8.7)
    # back wall: horizontal planks, side walls: planks with a gap at the top
    for k in range(9):
        z = 0.4 + k * 0.85
        boxr('deski' if k % 2 else 'stare', -W + 0.3, W - 0.3, D - 0.25, D + 0.1, z, z + 0.82)
    for sx in (-1, 1):
        for k in range(8):
            z = 0.4 + k * 0.85
            boxr('deski' if k % 2 else 'stare', sx * W - 0.2, sx * W + 0.15, -D + 0.4, D - 0.3, z, z + 0.82)
    # stall dividers: low plank walls
    for x in (-W / 3, W / 3):
        for k in range(4):
            z = 0.5 + k * 0.9
            boxr('deski', x - 0.12, x + 0.12, -D + 0.6, D - 0.4, z, z + 0.8)
        beam('belki', (x, -D + 0.6, 4.0), (x, D - 0.4, 4.0), 0.32)
    # loft floor over the back half + hay on it, overflowing
    boxr('deski', -W + 0.3, W - 0.3, 0.2, D - 0.3, 5.6, 5.95)
    boxr('belki', -W + 0.2, W - 0.2, 0.0, 0.4, 5.3, 5.95)
    rr = random.Random(5)
    for k in range(9):
        x = -W + 1.2 + k * 1.5
        ell('siano' if k % 2 else 'siano2', (x, 2.4, 6.1), (1.2, 1.9, 0.8 + rr.uniform(0, 0.5)), 6, 3)
    for x in (-5.5, -3.2, 1.0, 5.6):
        hull('siano', [(x + rr.uniform(-0.5, 0.5), 0.1, 5.7), (x + 0.6, 0.35, 5.7), (x + rr.uniform(-0.3, 0.3), -0.25, 4.7), (x - 0.4, 0.3, 5.7)])
    # hay on the stall floors and in mangers at the back
    for x in (-W * 2 / 3, 0.0, W * 2 / 3):
        boxr('belki', x - 1.6, x + 1.6, D - 1.2, D - 0.25, 2.2, 3.4)
        ell('siano', (x, D - 0.8, 3.4), (1.5, 0.5, 0.45), 6, 3)
        ell('siano2', (x + 0.4, -0.4, 0.45), (1.6, 1.8, 0.25), 6, 3)
    # roof: gable along X, front eave low over the opening
    shingle_roof(-W - 1.4, W + 1.4, -D - 2.0, D + 1.6, 8.4, 12.6, rows=5)
    for x in (-W - 0.2, W + 0.2):
        prism('stare', [(-D - 0.2, 8.7), (D + 0.2, 8.7), (-0.2, 12.4)], 0.3, mtx((x, 0, 0), (0, 0, math.pi / 2)))
    # loft door in the gable + hoist beam
    boxr('belki', W + 0.25, W + 0.45, -1.1, 1.1, 8.9, 11.0)
    boxr('szczelina', W + 0.3, W + 0.5, -0.8, 0.8, 9.1, 10.8)
    beam('belki', (W, -0.2, 11.4), (W + 2.0, -0.2, 11.4), 0.4)
    beam('worek', (W + 1.8, -0.2, 11.2), (W + 1.8, -0.2, 9.0), 0.06)
    # bales stacked outside to the right, a loose hay pile, pitchfork
    for (c, rz) in (((W + 2.0, -D + 0.3, 0.55), 0.1), ((W + 2.1, -D + 2.0, 0.55), -0.05), ((W + 2.0, -D + 1.1, 1.65), 0.25)):
        with local(c, rz):
            boxr('siano', -0.85, 0.85, -0.7, 0.7, -0.55, 0.55)
            for x in (-0.4, 0.4):
                boxr('worek', x - 0.06, x + 0.06, -0.72, 0.72, -0.57, 0.57)
    hull('siano2', [(-W - 2.6, -D + 1.0, 0), (-W - 0.6, -D - 0.4, 0), (-W - 0.5, -D + 2.6, 0), (-W - 1.8, -D + 3.0, 0),
                    (-W - 1.6, -D + 1.5, 1.7), (-W - 1.0, -D + 1.8, 1.3)])
    beam('drewno', (-W - 0.8, -D - 0.6, 0.1), (-W - 0.6, -D - 0.2, 5.0), 0.14)
    for dx in (-0.25, 0.0, 0.25):
        beam('metal', (-W - 0.8 + dx, -D - 0.7, 0.1), (-W - 0.8 + dx, -D - 0.6, 1.1), 0.06)
    boxr('metal', -W - 1.15, -W - 0.45, -D - 0.7, -D - 0.55, 1.05, 1.15)
    # water trough in front
    boxr('drewno', -4.5, -0.5, -D - 2.6, -D - 1.4, 0.0, 1.5)
    boxr('woda', -4.25, -0.75, -D - 2.4, -D - 1.6, 1.0, 1.35)
    for x in (-4.3, -0.7):
        boxr('belki', x - 0.15, x + 0.15, -D - 2.7, -D - 1.3, 0.0, 0.5)
    # horseshoe-on-a-nail decoration and lantern on the middle-right post
    beam('metal', (W / 3, -D - 0.45, 6.8), (W / 3, -D - 1.6, 6.8), 0.16)
    beam('metal', (W / 3, -D - 1.5, 6.8), (W / 3, -D - 1.5, 6.3), 0.08)
    lantern((W / 3, -D - 1.5, 5.7), 0.85, 220, 16)
    # name board over the opening with the wheel emblem
    boxr('deski', -2.4, 2.4, -D - 0.75, -D - 0.5, 6.6, 7.8)
    wheel_emblem((0, -D - 0.8, 7.2), 0.5, (0, 0, 0), depth=0.12, n=8)


# ================================================================ NOTICE BOARD
def notice_board():
    global G
    G = 'tablica'
    for x in (-2.8, 2.8):
        log('drewno', (x, 0, -0.3), (x, 0, 8.0), 0.35, 6)
    boxr('belki', -2.6, 2.6, -0.25, 0.25, 2.4, 2.75)
    for i in range(5):
        z = 2.75 + i * 0.85
        boxr('deski' if i % 2 else 'stare', -2.5, 2.5, -0.2, 0.2, z, z + 0.82)
    boxr('belki', -2.7, 2.7, -0.3, 0.3, 7.0, 7.3)
    # little gable roof
    shingle_roof(-3.4, 3.4, -1.1, 1.1, 7.3, 8.9, rows=2)
    # pinned notes (varied sizes and tilts) + a red-sealed bounty
    rr = random.Random(3)
    notes = [(-1.6, 5.9, 1.2, 1.4), (-0.1, 6.1, 1.0, 1.0), (1.4, 5.8, 1.1, 1.5), (-1.3, 4.0, 1.4, 1.1),
             (0.4, 4.3, 0.9, 1.3), (1.7, 3.9, 0.9, 0.9), (-0.5, 3.0, 0.8, 0.6)]
    for i, (x, z, w, h) in enumerate(notes):
        rot = (0, rr.uniform(-0.12, 0.12), 0)
        box('papier' if i % 3 else 'papier2', (x, -0.25, z), (w, 0.05, h), rot)
        box('metal', (x, -0.29, z + h / 2 - 0.15), (0.1, 0.05, 0.1))
        for k in range(2 + (i % 2)):   # scribbled lines (no readable text)
            box('kora', (x - 0.05, -0.285, z + h / 2 - 0.4 - k * 0.24), (w * 0.62, 0.02, 0.06), rot)
    box('czerwien', (1.4, -0.29, 5.25), (0.25, 0.05, 0.25))
    # a wanted-style poster with a simple wolf silhouette? keep neutral: a drawn wagon wheel
    wheel_emblem((-1.3, -0.3, 4.05), 0.32, (0, 0, 0), depth=0.04, mat='kora', n=8)
    # a small crate at the foot
    boxr('deski', 1.6, 3.0, -1.2, 0.0, 0.0, 1.1)


# ================================================================ SIGNPOST
def signpost():
    global G
    G = 'drogowskaz'
    log('drewno', (0, 0, -0.3), (0, 0, 10.2), 0.36, 6)
    cyl('dach', (0, 0, 10.2), 0.75, 0.8, 4, 0.05, (0, 0, math.pi / 4))
    rock('kamien', (0, 0, 0.0), (1.1, 1.1, 0.5), 41, 9, flat=0.2)
    rock('k_dark', (0.7, 0.5, 0.0), (0.6, 0.6, 0.35), 42, 8, flat=0.2)
    arms = [(math.radians(90), 8.6, 3.6, 'deski'), (math.radians(-60), 7.5, 3.2, 'stare'), (math.radians(200), 6.4, 3.4, 'deski')]
    for (a, z, L, m) in arms:
        with local((0, 0, z), a):
            # arrow board from the post along local +X
            prism(m, [(0.3, 0.42), (L - 0.6, 0.42), (L, 0.0), (L - 0.6, -0.42), (0.3, -0.42)], 0.22, mtx((0, 0, 0)))
            box('kora', (L * 0.5, -0.13, 0.12), (L * 0.55, 0.04, 0.08))
            box('kora', (L * 0.45, -0.13, -0.12), (L * 0.45, 0.04, 0.08))
            box('metal', (0.5, 0, 0), (0.12, 0.3, 0.6))
    # lantern on an arm at the top
    beam('metal', (0, 0, 9.4), (1.7, 0, 9.4), 0.15)
    beam('metal', (0.3, 0, 8.9), (1.0, 0, 9.4), 0.1)
    beam('metal', (1.6, 0, 9.4), (1.6, 0, 9.0), 0.07)
    lantern((1.6, 0, 8.35), 0.8, 200, 16)


# ================================================================ CAMPFIRE
def campfire():
    global G
    G = 'ognisko'
    rr = random.Random(9)
    for i in range(11):
        a = 2 * math.pi * i / 11
        rock('kamien' if i % 3 else 'k_dark', (2.0 * math.cos(a), 2.0 * math.sin(a), 0.05), (0.55, 0.5, 0.45), 60 + i, 8, flat=0.3)
    cyl('popiol', (0, 0, -0.1), 1.8, 0.25, 10)
    # crossed logs (tepee) with ember ends
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        log('kora', (1.5 * math.cos(a), 1.5 * math.sin(a), 0.1), (0.25 * math.cos(a), 0.25 * math.sin(a), 1.9), 0.2, 5)
    for i in range(3):
        a = 2 * math.pi * i / 3
        log('kora', (1.3 * math.cos(a), 1.3 * math.sin(a), 0.25), (-1.0 * math.cos(a + 0.5), -1.0 * math.sin(a + 0.5), 0.3), 0.24, 5, end='zar')
    ell('zar', (0, 0, 0.2), (1.0, 1.0, 0.3), 7, 3)
    # flames: separate tongues (orange outside, yellow core), each a slim twisted hull
    fr = random.Random(4)
    for k in range(7):
        a = 2 * math.pi * k / 7 + fr.uniform(-0.2, 0.2)
        d = 0.55 + fr.uniform(-0.1, 0.15)
        bx, by = d * math.cos(a), d * math.sin(a)
        h = 1.6 + fr.uniform(0, 1.0)
        tx, ty = bx * 0.35 + fr.uniform(-0.25, 0.25), by * 0.35 + fr.uniform(-0.25, 0.25)
        w = 0.42
        hull('plomien', [(bx + w * math.cos(a + j * 2.1), by + w * math.sin(a + j * 2.1), 0.3) for j in range(3)]
             + [(bx * 0.7 + 0.22 * math.cos(a + j * 2.1 + 0.6), by * 0.7 + 0.22 * math.sin(a + j * 2.1 + 0.6), 0.3 + h * 0.55) for j in range(3)]
             + [(tx, ty, 0.3 + h)])
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        bx, by = 0.25 * math.cos(a), 0.25 * math.sin(a)
        h = 2.3 + 0.5 * k
        hull('ogien', [(bx + 0.4 * math.cos(a + j * 2.1), by + 0.4 * math.sin(a + j * 2.1), 0.3) for j in range(3)]
             + [(bx * 0.5 + 0.18 * math.cos(a + j * 2.1 + 0.5), by * 0.5 + 0.18 * math.sin(a + j * 2.1 + 0.5), 0.3 + h * 0.55) for j in range(3)]
             + [(fr.uniform(-0.15, 0.15), fr.uniform(-0.15, 0.15), 0.3 + h)])
    LIGHTS.append((tuple(P((0.0, 0.0, 1.8))), 2400, 30, G))
    # spit: two forked sticks and a bar, a small pot hung at the edge (keeps the flames clear)
    for sx in (-1, 1):
        beam('kora', (sx * 2.5, 0.0, -0.1), (sx * 2.5, 0.0, 3.1), 0.22)
        beam('kora', (sx * 2.5, 0.0, 2.8), (sx * 2.5 - 0.35, 0.0, 3.6), 0.14)
        beam('kora', (sx * 2.5, 0.0, 2.8), (sx * 2.5 + 0.35, 0.0, 3.6), 0.14)
    beam('drewno', (-3.0, 0.0, 3.25), (3.0, 0.0, 3.25), 0.16)
    beam('metal', (1.7, 0.0, 3.25), (1.7, 0.0, 2.6), 0.05)
    cyl('metal', (1.7, 0.0, 1.65), 0.45, 0.8, 8, 0.58)
    cyl('k_dark', (1.7, 0.0, 2.43), 0.55, 0.05, 8)
    # log benches + stumps
    for (c, rz) in (((0.0, -4.3, 0.0), 0.0), ((-4.0, 1.6, 0.0), math.radians(66)), ((3.9, 2.0, 0.0), math.radians(-60))):
        with local(c, rz):
            log('kora', (-2.1, 0, 0.55), (2.1, 0, 0.55), 0.6, 7, end='sloj')
            boxr('deski', -2.0, 2.0, -0.45, 0.45, 1.05, 1.2)
            for x in (-1.5, 1.5):
                boxr('belki', x - 0.3, x + 0.3, -0.5, 0.5, -0.1, 0.4)
    log('kora', (3.8, -3.2, -0.1), (3.8, -3.2, 1.1), 0.55, 7, end='sloj')
    # a kettle/mug on the stump and firewood beside
    cyl('metal', (3.8, -3.2, 1.1), 0.22, 0.4, 6, 0.2)
    for k in range(4):
        log('kora', (-3.6 + rr.uniform(-0.2, 0.2), -2.6 - k * 0.35, 0.25 + (k % 2) * 0.35), (-2.0, -2.9 - k * 0.3, 0.25 + (k % 2) * 0.35), 0.2, 5, end='sloj')


# ================================================================ PROPS
def barrel(c, s=1.0):
    x, y, z = c
    cyl('drewno', (x, y, z), 0.8 * s, 0.9 * s, 9, 0.92 * s)
    cyl('drewno', (x, y, z + 0.9 * s), 0.92 * s, 0.9 * s, 9, 0.8 * s)
    for zz in (0.18, 0.9, 1.62):
        cyl('metal', (x, y, z + (zz - 0.06) * s), (0.84 if zz != 0.9 else 0.96) * s, 0.14 * s, 9)
    cyl('deski', (x, y, z + 1.8 * s), 0.72 * s, 0.05 * s, 9)


def crate(c, s=1.0, rz=0.0):
    with local(c, rz, s):
        boxr('deski', -0.9, 0.9, -0.9, 0.9, 0.0, 1.8)
        for sy in (-1, 1):
            boxr('drewno', -0.95, 0.95, sy * 0.92 - 0.06, sy * 0.92 + 0.06, 0.0, 0.25)
            boxr('drewno', -0.95, 0.95, sy * 0.92 - 0.06, sy * 0.92 + 0.06, 1.55, 1.8)
            beam('drewno', (-0.8, sy * 0.95, 0.25), (0.8, sy * 0.95, 1.55), 0.12, 0.22)
        for sx in (-1, 1):
            boxr('drewno', sx * 0.92 - 0.06, sx * 0.92 + 0.06, -0.95, 0.95, 0.0, 0.25)
            boxr('drewno', sx * 0.92 - 0.06, sx * 0.92 + 0.06, -0.95, 0.95, 1.55, 1.8)


def sack(c, r=0.0, s=1.0):
    x, y, z = c
    with local((x, y, 0), r, s):
        hull('worek', [(sx * 0.72, sy * 0.5, 0.0) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.8, sy * 0.58, 0.45) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.55, sy * 0.4, 1.05) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 1.25)])
        hull('worek', [(sx * 0.22, sy * 0.15, 1.15) for sx in (-1, 1) for sy in (-1, 1)] + [(0.05, 0, 1.55), (-0.1, 0.05, 1.5)])
        box('skora', (0, 0, 1.2), (0.5, 0.38, 0.1))


def props():
    global G
    G = 'rekwizyty'
    # by the stable (left), at the gate (right), at the wagon
    barrel((-34.0, -20.0, 0))
    barrel((-35.6, -18.4, 0), 0.9)
    barrel((-34.2, -18.0, 1.8), 0.8)
    crate((12.0, -3.4, 0), 1.0, 0.2)
    crate((14.0, -3.0, 0), 0.9, -0.15)
    crate((12.6, -3.6, 1.8), 0.8, 0.5)
    barrel((15.9, -3.4, 0), 0.95)
    for (c, r) in (((-12.6, -6.5, 0), 0.3), ((-13.8, -5.2, 0), -0.4), ((-12.2, -4.8, 0), 0.9)):
        sack(c, r)
    # woodpile against the palisade, right
    for row in range(4):
        for k in range(8 - row):
            x = 20.0 + k * 0.82 + row * 0.41
            log('kora', (x, -0.6, 0.4 + row * 0.7), (x, -2.6, 0.4 + row * 0.7), 0.36, 5, end='sloj')
    boxr('belki', 19.3, 26.8, -2.9, -0.4, -0.1, 0.05)
    # chopping block with an axe
    log('kora', (18.0, -5.0, -0.1), (18.0, -5.0, 1.3), 0.6, 7, end='sloj')
    beam('drewno', (18.1, -5.0, 1.3), (18.7, -5.6, 2.7), 0.12)
    hull('metal', [(17.9, -4.85, 1.35), (18.35, -5.2, 1.35), (17.95, -4.8, 1.85), (18.3, -5.15, 1.75), (18.1, -5.0, 1.25)])
    # lantern post at the road edge (right), arm over the road
    x, y = 9.6, -24.0
    boxr('k_dark', x - 0.9, x + 0.9, y - 0.9, y + 0.9, -0.3, 0.6)
    boxr('drewno', x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0.6, 9.0)
    beam('drewno', (x + 0.3, y, 8.6), (x - 2.4, y, 8.6), 0.45)
    beam('drewno', (x, y, 6.6), (x - 1.3, y, 8.5), 0.35)
    beam('metal', (x - 2.1, y, 8.4), (x - 2.1, y, 7.6), 0.12)
    lantern((x - 2.1, y, 6.9), 0.9, 240, 18)


# ================================================================ layout of the set (used for the renders)
LAYOUT = {
    'brama': ((0, 0, 0), 0),
    'woz': ((-19.0, -26.0, 0), math.radians(35)),
    'stajnia': ((-29.0, -9.0, 0), math.radians(45)),
    'tablica': ((12.2, -9.0, 0), math.radians(-35)),
    'drogowskaz': ((11.5, -41.0, 0), math.radians(10)),
    'ognisko': ((17.0, -20.0, 0), 0),
    'rekwizyty': ((0, 0, 0), 0),
}


def build_set():
    gate()
    props()
    for name, fn in (('woz', wagon), ('stajnia', stable), ('tablica', notice_board), ('drogowskaz', signpost),
                     ('ognisko', campfire)):
        c, rz = LAYOUT[name]
        with local(c, rz):
            fn()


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
    if name == 'zloto':
        p.inputs['Metallic'].default_value = 0.8
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_groups(coll):
    """One object per group (multi-material), origin at the group's foot (bbox centre x/y, min z)."""
    groups = {}
    for key, b in BM.items():
        g, m = key.split('|')
        groups.setdefault(g, []).append((m, b))
    objs = []
    for g, items in sorted(groups.items()):
        me = bpy.data.meshes.new('posterunek_' + g)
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
        xs = [v.co.x for v in out.verts]
        ys = [v.co.y for v in out.verts]
        zs = [v.co.z for v in out.verts]
        org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(min(zs), -0.5) if g != 'rekwizyty' else 0))
        if g == 'brama':
            org = Vector((0, 0, 0))
        bmesh.ops.translate(out, verts=out.verts, vec=-org)
        out.to_mesh(me)
        out.free()
        for m in mats:
            me.materials.append(material(m, PAL[m]))
        ob = bpy.data.objects.new('posterunek_' + g, me)
        ob.location = org
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def ctx_objects(coll):
    objs = []
    for key, b in sorted(CTXBM.items()):
        mname = key.split(':')[-1]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new('ctx_' + key)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, CTX[mname]))
        ob = bpy.data.objects.new('ctx_' + key, me)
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


CTXBM = {}


def context_scene():
    global BM, G
    keep = BM
    BM = CTXBM
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.05)
    # dirt road along Y with darker ruts; trampled yard in front of the gate
    boxr('c_dirt', -8, 8, -400, 400, -0.6, 0.0)
    for x in (-3.2, 3.2):
        boxr('c_rut', x - 0.7, x + 0.7, -400, 400, -0.6, 0.02)
    yard = [(-36, -1), (-20, 0), (0, -1), (22, 0), (30, -6), (31, -18), (27, -30), (14, -36), (4, -44),
            (-6, -46), (-16, -42), (-28, -34), (-36, -22), (-38, -10)]
    hull('c_dirt', [(x, y, -0.6) for x, y in yard] + [(x, y, -0.02) for x, y in yard])
    for k in range(10):   # worn patches
        x, y = rr.uniform(-30, 26), rr.uniform(-38, -4)
        rock('c_dirt2', (x, y, -0.5), (rr.uniform(2, 5), rr.uniform(2, 5), 0.53), 50 + k, 9, flat=0.9)
    for k in range(70):   # flowers and small stones on the verges
        x = rr.choice((-1, 1)) * rr.uniform(10, 70)
        y = rr.uniform(-160, 60)
        if -48 < y < 2 and abs(x) < 38:
            continue
        if k % 3 == 0:
            rock('c_rock', (x, y, 0.0), (rr.uniform(0.4, 1.0), rr.uniform(0.4, 1.0), rr.uniform(0.3, 0.6)), 900 + k, 7, flat=0.3)
        else:
            box('c_flower', (x, y, 0.2), (0.3, 0.3, 0.3), (0, 0, rr.uniform(0, 3)))
    # rolling hills to both sides
    for k in range(26):
        side = -1 if k % 2 else 1
        y = rr.uniform(-260, 260)
        x = side * rr.uniform(60, 160)
        hgt = rr.uniform(6, 22)
        rock('c_hill' if k % 3 else 'c_grass2', (x, y, -hgt * 0.35), (rr.uniform(30, 50), rr.uniform(30, 50), hgt), 300 + k, 12, flat=0.3)
    for k in range(10):
        rock('c_rock', (rr.choice((-1, 1)) * rr.uniform(40, 80), rr.uniform(-120, 80), 0.3), (rr.uniform(1.5, 4), rr.uniform(1.5, 4), rr.uniform(1.2, 3)), 800 + k, 9, flat=0.3)
    # pines: behind the palisade and in clumps to the sides
    for k in range(120):
        y = rr.uniform(14, 240) if k < 70 else rr.uniform(-200, 10)
        x = rr.choice((-1, 1)) * (rr.uniform(14, 120) if k < 70 else rr.uniform(48, 140))
        if abs(x) < 12:
            continue
        sc_ = rr.uniform(1.0, 1.8)
        cyl('c_trunk', (x, y, 0), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    for k in range(10):
        x = -460 + k * 100 + rr.uniform(-25, 25)
        y = 620 + rr.uniform(-40, 80)
        h = rr.uniform(160, 240)
        r = rr.uniform(90, 130)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        f = 0.3
        cyl('c_snow', (x, y, -5 + h * (1 - f) - 0.5), r * f * 1.02, h * f + 0.6, 5, 0.0)
    # 5-stud figure by the wagon (between the wagon and the road)
    fx, fy = -5.5, -28.0
    with local((fx, fy, 0), math.radians(240)):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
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
    sc.view_settings.exposure = 0.25
    setup_world()
    for nm, col, st in (('plomien', (1.0, 0.2, 0.03), 3.0), ('zar', (1.0, 0.12, 0.02), 3.0)):
        fm = bpy.data.materials.get(nm)
        if fm:
            pn = fm.node_tree.nodes.get('Principled BSDF')
            pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
            pn.inputs['Emission Color'].default_value = (*col, 1)
            pn.inputs['Emission Strength'].default_value = st
    for nm, st in RENDER_EMIT.items():
        fm = bpy.data.materials.get(nm)
        if fm:
            fm.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value = st
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(34)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(-140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad, g) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt * 1.7
        L.color = (1.0, 0.6, 0.3) if g == 'ognisko' else (1.0, 0.66, 0.34)
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((5.0, -74.0, 8.5), (-3.0, -16.0, 8.5), 30),        # (1) approach along the road
        ((-50.0, -80.0, 44.0), (-3.0, -16.0, 3.0), 30),     # (2) 3/4 overview from above
        ((4.0, -36.5, 5.4), (-14.0, -29.5, 5.0), 21),       # (3) player height by the wagon, figure at the horses
        ((-1.0, -44.0, 5.5), (-10.0, -34.0, 4.0), 30),       # (4) work: horses close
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
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_set()
    sc = bpy.context.scene
    model = bpy.data.collections.new('posterunek')
    sc.collection.children.link(model)
    objs = build_groups(model)
    total = 0
    for o in objs:
        n = tris([o])
        total += n
        print('OBJ %-26s tris %6d  loc %s  mats %d' % (o.name, n, tuple(round(v, 1) for v in o.location), len(o.data.materials)))
    print('TRIS', total, 'LIGHTS', len(LIGHTS))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    for p, w, r, g in LIGHTS:
        print('LIGHT %-12s (%.1f, %.1f, %.1f) %d %d' % (g, p[0], p[1], p[2], w, r))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        ctx_objects(ctxc)
        render_all()


main()
