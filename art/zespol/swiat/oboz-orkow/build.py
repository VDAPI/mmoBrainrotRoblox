"""Obóz Popielnych Orków (swiat.oboz-orkow): the Ash Orcs' war camp in Spalone Pustkowia (lvl 50-60).

A ring palisade of charred, sharpened logs patched with rusty scrap-iron plates and bristling with outward stakes; the
gate is two log towers with a lintel under the huge horned skull of a beast (glowing embers in the eye sockets) and
open plank doors. Inside: hide-and-iron yurts with smoke, the chieftain's two-tier tent ringed with tusks, a war drum
platform with a giant drum and two tall drums, a forge (basalt hearth glowing orange, iron hood, bellows, anvil with a
hot blade, quench trough), trophy racks of captured weapons and shields (no blood), crossed-tusk banners (rust red on
black), braziers, a central bonfire, ash drifts and basalt boulders / column clusters.

Units: 1 Blender unit = 1 stud. Origin = camp centre at ground level; the gate faces -Y (Blender) = -Z in the game.
Blender Z up, the GLB is Y up. One mesh per (group, material), named oboz_<group>_<material>; groups:
palisada (palisade + gate + skull), jurty, beben (drum platform), kuznia (forge), trofea (racks), namiot (chief
tent), rekwizyty (banners, braziers, bonfire, rocks, ash, smoke). Glow materials ogien / zar / goraco are separate
emissive meshes.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 32] [--shots 123] [--res 1280x800]

Writes <ver>.glb and <ver>_raw_{1,2,3}.png (post.py adds bloom, labels and the montage). The ground, road, far
volcano, dead trees and the 5-stud figure are render-only.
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
VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RES = [int(v) for v in arg('--res', '1280x800').split('x')]
RENDER = '--no-render' not in argv

PAL = {
    # timber: charred palisade logs, their lighter hewn points, worked planks
    'pal': '#5A4636', 'pal2': '#4A3A2E', 'grot': '#9A7E62', 'drewno': '#5E4430', 'deski': '#76563A',
    'wegiel': '#1E1A18',
    # hides
    'skora': '#A27A52', 'skora2': '#82603E', 'skora3': '#C09A6A', 'skora_c': '#4A3426', 'skora_j': '#D8C49C',
    # iron
    'zelazo': '#3A3A40', 'rdza': '#8A4A2A', 'rdza2': '#6A3E2A', 'stal': '#A8AAB0',
    # bone, horn
    'kosc': '#DCD0B4', 'rog': '#5A4636', 'oczodol': '#16110E',
    # banners
    'flaga': '#211D22', 'flaga_r': '#A8432A',
    # stone / ground props
    'bazalt': '#3E3D44', 'bazalt2': '#55535C', 'popiol': '#A49C92', 'kamien': '#7A746C',
    'lina': '#6E5A44', 'woda': '#1E4E56',
    # trophies (captured: other people's colours)
    'tarcza_n': '#2E4A7A', 'tarcza_z': '#3E6A3A', 'tarcza_b': '#D6CDB6', 'zloto': '#C09040',
    # v02: trodden sand of the fighting ring, straw of the training dummies
    'piasek': '#8C7A64', 'sloma': '#B89A5C',
    # smoke
    # glow
    'ogien': '#FFB347', 'zar': '#FF5A14', 'goraco': '#FF8A2A',
}
EMIT = {'ogien': 2.2, 'zar': 3.0, 'goraco': 3.0}
ROUGH = {'zelazo': 0.5, 'stal': 0.35, 'woda': 0.15, 'rdza': 0.75}
METAL = {'zelazo': 0.55, 'stal': 0.8, 'zloto': 0.7}
CTX = {'c_ash': '#54535A', 'c_ash2': '#5C5650', 'c_road': '#5A524E', 'c_crack': '#2A2422', 'c_lava': '#FF6A1F',
       'c_dead': '#241E1B', 'c_far': '#4A4258', 'c_far2': '#3A3448', 'c_volc': '#2E2729', 'c_smoke': '#5A5058',
       'c_rock': '#3E3C42', 'c_man': '#3C4560', 'c_ashhi': '#7A7678', 'c_smoke2': '#8E868C', 'c_steam': '#CFCCCA'}

GROUP = 'rekwizyty'
BM = {}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def bm(m):
    k = m if m.startswith('c_') else GROUP + ':' + m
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


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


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


def face(m, pts):
    b = bm(m)
    b.faces.new([b.verts.new(Vector(p)) for p in pts])


def beam(m, a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    w = w or t
    L = d.length
    pts = [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def pole(m, a, b_, r, n=5, r2=None, tip=0.0):
    """A round log from a to b (radius r..r2), optionally ending in a point tip long."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
        pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
    hull(m, pts, M)
    return M, d.length


def stake(m, a, b_, r, r2, n, tipm, tiplen):
    """A palisade log / stake without hidden caps: open sides a->b (radius r..r2) and a pointed tip of tiplen in tipm
    (the bottom sits in the ground, the log top is covered by the tip, so neither is capped)."""
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    ring = lambda c, rr_: [c + (u * math.cos(2 * math.pi * (k + 0.5) / n) + v * math.sin(2 * math.pi * (k + 0.5) / n)) * rr_
                           for k in range(n)]
    lo, hi = ring(a, r), ring(b_, r2)
    bb = bm(m)
    vl = [bb.verts.new(p) for p in lo]
    vh = [bb.verts.new(p) for p in hi]
    for k in range(n):
        bb.faces.new([vl[k], vl[(k + 1) % n], vh[(k + 1) % n], vh[k]])
    bt = bm(tipm)
    vt = [bt.verts.new(p) for p in hi]
    ap = bt.verts.new(b_ + d * tiplen)
    for k in range(n):
        bt.faces.new([vt[k], vt[(k + 1) % n], ap])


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


def tube(m, pts, radii, n=6):
    """A tapering curved tube (horn, tusk) through pts; ends in a point when the last radius is 0."""
    b = bm(m)
    rings = []
    pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        r = radii[i]
        if r <= 0.001:
            rings.append([b.verts.new(p)])
        else:
            rings.append([b.verts.new(p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r)
                          for k in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        if len(rb) == 1:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[0]])
        else:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]])
    if len(rings[0]) > 1:
        b.faces.new(list(reversed(rings[0])))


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


def rock(m, c, s, seed, n=12, flat=0.0, rz=None):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28) if rz is None else rz)))


LIGHTS = []   # (position, watts, game range, kind)


def flame(c, h, r, seed, coals=True):
    """Fire: a few emissive cones of different heights over a bed of embers."""
    rr = random.Random(seed)
    x, y, z = c
    for k in range(3):
        a = 2 * math.pi * k / 3 + rr.uniform(-0.4, 0.4)
        d = r * 0.35
        hh = h * rr.uniform(0.6, 0.85)
        cyl('ogien', (x + d * math.cos(a), y + d * math.sin(a), z), r * 0.55, hh, 5, 0.0,
            (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), rr.uniform(0, 6)))
    cyl('ogien', (x, y, z), r * 0.7, h, 6, 0.0, (0, 0, rr.uniform(0, 6)))
    if coals:
        cyl('zar', (x, y, z - 0.05), r * 1.0, 0.3, 7, r * 0.8)


# ---------------------------------------------------------------- heraldry: crossed tusks, rust red on black
TUSK_P = ((-0.8, -0.9), (0.35, -0.45), (0.75, 0.95))
TUSK_X = -0.39     # height where the two tusks cross


def tusk_outline(flip=1):
    """A bowed tusk in local XZ (a quadratic curve), from a thick root lower-left to a point upper-right."""
    (x0, z0), (x1, z1), (x2, z2) = TUSK_P
    a_, b_ = [], []
    N = 4
    for i in range(N + 1):
        t = i / N
        x = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2
        z = (1 - t) ** 2 * z0 + 2 * t * (1 - t) * z1 + t * t * z2
        dx = 2 * (1 - t) * (x1 - x0) + 2 * t * (x2 - x1)
        dz = 2 * (1 - t) * (z1 - z0) + 2 * t * (z2 - z1)
        L = math.hypot(dx, dz)
        nx, nz = -dz / L, dx / L
        w = 0.17 * (1 - t) ** 0.8 + (0.0 if i == N else 0.015)
        a_.append((flip * (x + nx * w), z + nz * w))
        if i < N:
            b_.append((flip * (x - nx * w), z - nz * w))
    return a_ + list(reversed(b_))


def emblem(c, yaw, s, both=True, depth=0.08):
    """Crossed-tusk sign on a plane facing local -Y (yaw rotates it around Z); drawn on both faces when both."""
    sides = (-1, 1) if both else (-1,)
    for side in sides:
        for flip in (-1, 1):
            pts = tusk_outline(flip)
            pts = [(px * s, pz * s) for px, pz in pts]
            if flip > 0:
                pts = list(reversed(pts))
            M = mtx(c, (0, 0, yaw)) @ Matrix.Translation((0, side * 0.06, 0))
            prism('flaga_r', pts, depth, M)
        # a ring and a small skull dot at the crossing
        M = mtx(c, (0, 0, yaw)) @ Matrix.Translation((0, side * 0.06, 0))
        d = 0.2 * s
        prism('flaga_r', [(0, (TUSK_X - 0.24) * s), (d, TUSK_X * s), (0, (TUSK_X + 0.24) * s), (-d, TUSK_X * s)], depth + 0.04, M)


def banner(c, h, w, ch, yaw=0.0, seed=0, horns=True):
    """A standard: pole, crossbar, black cloth with a swallowtail, crossed tusks, horns on top."""
    rr = random.Random(seed)
    x, y, z = c
    R = Euler((0, 0, yaw)).to_matrix()
    pole('drewno', (x, y, z), (x, y, z + h), 0.22, 5, 0.18)
    ax = R @ Vector((1, 0, 0))
    top = Vector((x, y, z + h - 0.5))
    beam('drewno', top - ax * (w / 2 + 0.4), top + ax * (w / 2 + 0.4), 0.22)
    # cloth: hangs from the crossbar, slightly bowed (two panels), swallowtail bottom
    zt = z + h - 0.75
    zb = zt - ch
    out = [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, -ch), (0.0, -ch + 1.0), (-w / 2, -ch)]
    M = mtx((x, y, zt), (0, 0, yaw)) @ Matrix.Translation((0, 0.2, 0))
    prism('flaga', out, 0.1, M)
    # rust-red border at the top and the tails
    prism('flaga_r', [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, -0.35), (-w / 2, -0.35)], 0.16, M)
    emblem(Vector((x, y, zt - ch * 0.45)) + R @ Vector((0, 0.2, 0)), yaw, w * 0.5)
    # finial: small horns / a spear point
    if horns:
        for s in (-1, 1):
            p0 = Vector((x, y, z + h + 0.1))
            pts = [p0 + R @ Vector((s * 0.2, 0, 0)), p0 + R @ Vector((s * 0.8, 0, 0.3)), p0 + R @ Vector((s * 1.1, 0, 1.0)),
                   p0 + R @ Vector((s * 0.95, 0, 1.6))]
            tube('kosc', pts, [0.16, 0.13, 0.08, 0.0], 5)
    cyl('zelazo', (x, y, z + h), 0.16, 1.0, 4, 0.0)


def brazier(c, seed, big=1.0, light=True):
    x, y, z = c
    s = big
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        beam('zelazo', (x + 1.0 * s * math.cos(a), y + 1.0 * s * math.sin(a), z),
             (x + 0.45 * s * math.cos(a), y + 0.45 * s * math.sin(a), z + 2.6 * s), 0.16 * s)
    cyl('zelazo', (x, y, z + 2.4 * s), 0.55 * s, 0.75 * s, 8, 1.05 * s)
    # spikes on the rim
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        cyl('zelazo', (x + 1.0 * s * math.cos(a), y + 1.0 * s * math.sin(a), z + 3.1 * s), 0.1 * s, 0.6 * s, 4, 0.0)
    flame((x, y, z + 3.05 * s), 2.0 * s, 0.85 * s, seed)
    if light:
        LIGHTS.append(((x, y, z + 4.3 * s), 900 * s, 22, 'fire'))


# ---------------------------------------------------------------- palisade and gate
A_, B_ = 54.0, 48.0          # v02: palisade ellipse 108 x 96 (v01: 66 x 56)
GATE_Y = -B_ + 1.4
# watchtowers on the palisade (ellipse angle in degrees); logs near them are left out
TOWER_T = (215.0, 325.0, 145.0, 35.0)
TOWERS = [(A_ * 0.985 * math.cos(math.radians(t)), B_ * 0.985 * math.sin(math.radians(t)), t) for t in TOWER_T]
GATE_HALF = 6.2


def ellipse_pts(step):
    dense = [(A_ * math.cos(2 * math.pi * i / 4000), B_ * math.sin(2 * math.pi * i / 4000)) for i in range(4000)]
    out, acc = [], 0.0
    # start at the bottom (gate) going counter-clockwise
    start = 3000
    dense = dense[start:] + dense[:start]
    prev = dense[0]
    out.append(prev)
    for p in dense[1:]:
        acc += math.hypot(p[0] - prev[0], p[1] - prev[1])
        if acc >= step:
            out.append(p)
            acc = 0.0
        prev = p
    return out


def palisade():
    global GROUP
    GROUP = 'palisada'
    rr = random.Random(11)
    pts = ellipse_pts(1.72)
    logs = []
    for i, (x, y) in enumerate(pts):
        if y < 0 and abs(x) < GATE_HALF + 3.2:
            continue
        if any(math.hypot(x - tx, y - ty) < 3.3 for tx, ty, _ in TOWERS):
            continue
        n = Vector((x / A_ ** 2, y / B_ ** 2, 0)).normalized()     # outward normal
        h = 8.2 + rr.uniform(-0.7, 0.9) + (1.4 if i % 9 == 0 else 0.0)
        r = rr.uniform(0.74, 0.9)
        lean = n * h * 0.07 + Vector((rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), 0))
        a = Vector((x, y, -0.6))
        b_ = a + Vector((0, 0, h)) + lean
        # hewn point (lighter wood), every few logs a scorched one
        tipm = 'grot' if rr.random() > 0.22 else 'wegiel'
        stake('pal' if i % 3 else 'pal2', a, b_, r, r * 0.92, 5, tipm, 1.6)
        logs.append((a, b_, n, h))
    # inner rails (two) and iron straps, per run of 5 logs
    for k in range(0, len(logs) - 5, 5):
        a0, b0, n0, _ = logs[k]
        a1, b1, n1, _ = logs[k + 5]
        if (a1 - a0).length > 12:
            continue
        for zz in (4.4,):
            p0 = a0 + (b0 - a0) * (zz + 0.6) / (b0 - a0).length - n0 * 0.95
            p1 = a1 + (b1 - a1) * (zz + 0.6) / (b1 - a1).length - n1 * 0.95
            beam('drewno', p0, p1, 0.55, 0.45)
        # iron strap on the outside
        p0 = a0 + (b0 - a0) * 0.72 + n0 * 0.82
        p1 = a1 + (b1 - a1) * 0.72 + n1 * 0.82
        beam('zelazo', p0, p1, 0.12, 0.42)
    # scrap-iron plates bolted on the outside, some outward stakes, more near the front
    for k in range(4, len(logs) - 4, 3):
        a, b_, n, h = logs[k]
        front = a.y < -B_ * 0.2
        if rr.random() < (0.55 if front else 0.35):
            t = Vector((-n.y, n.x, 0))
            c = a + (b_ - a) * rr.uniform(0.3, 0.55) + n * 0.95
            w, hh = rr.uniform(1.8, 3.4), rr.uniform(1.6, 2.8)
            m = rr.choice(('rdza', 'rdza', 'rdza2', 'zelazo'))
            yaw = math.atan2(n.y, n.x) + math.pi / 2
            box(m, c, (w, 0.16, hh), (rr.uniform(-0.1, 0.1), rr.uniform(-0.25, 0.25), yaw))
        if (front and rr.random() < 0.65) or rr.random() < 0.18:
            base = a + Vector((0, 0, 1.2 + rr.uniform(0, 0.8))) + n * 0.6
            tip = base + n * rr.uniform(3.2, 4.4) + Vector((0, 0, rr.uniform(1.2, 2.0)))
            dd = tip - base
            cyl('grot' if rr.random() < 0.5 else 'pal', tuple(base), 0.24, dd.length, 4, 0.0, dd.normalized().to_track_quat('Z', 'Y').to_euler())
    gate()
    for k, (tx, ty, t) in enumerate(TOWERS):
        watchtower(tx, ty, t, 300 + k)


def watchtower(x, y, t, seed):
    """A log watchtower straddling the palisade: four leaning legs, braces, a fighting deck with a spiked parapet,
    a hide-covered peaked roof with tusks at the corners, a ladder on the inner side, a brazier and a standard."""
    rr = random.Random(seed)
    a = math.radians(t)
    n = Vector((math.cos(a) / A_, math.sin(a) / B_, 0)).normalized()        # outward
    yaw = math.atan2(n.y, n.x) + math.pi / 2                                  # local -Y = outward
    R = Euler((0, 0, yaw)).to_matrix()
    o = Vector((x, y, 0))
    def P(px, py, pz):
        # local +Y points inward (toward the camp), local -Y outward
        return o + R @ Vector((px, py, pz))
    H, D = 11.5, 2.5                # deck height, half-width at deck
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole('pal2', P(sx * (D + 0.8), sy * (D + 0.8), -0.6), P(sx * D, sy * D, H + 4.2), 0.5, 6, 0.42)
    # X braces on all four sides, two storeys
    for z0, z1 in ((0.8, H - 0.6),):
        f0 = (z0 + 0.6) / (H + 4.8)
        f1 = (z1 + 0.6) / (H + 4.8)
        w0 = D + 0.8 - 0.8 * f0
        w1 = D + 0.8 - 0.8 * f1
        for side in range(4):
            Rs = Euler((0, 0, side * math.pi / 2)).to_matrix()
            def Q(px, py, pz):
                return o + R @ (Rs @ Vector((px, py, pz)))
            beam('drewno', Q(-w0, -w0 - 0.2, z0), Q(w1, -w1 - 0.2, z1), 0.28)
            beam('drewno', Q(w0, -w0 - 0.2, z0), Q(-w1, -w1 - 0.2, z1), 0.28)
    # deck
    boxr_pts = [P(-D - 0.9, -D - 0.9, H), P(D + 0.9, D + 0.9, H + 0.45)]
    c = (boxr_pts[0] + boxr_pts[1]) / 2
    box('deski', c, ((D + 0.9) * 2, (D + 0.9) * 2, 0.45), (0, 0, yaw))
    for sy in (-1, 1):
        beam('drewno', P(-D - 0.9, sy * D, H - 0.3), P(D + 0.9, sy * D, H - 0.3), 0.45)
    # parapet: short sharpened pales on the outer and the two side edges, a rail on the inner edge
    for k in range(6):
        px = -D - 0.5 + k * (2 * D + 1.0) / 5
        stake('pal', P(px, -D - 0.75, H + 0.4), P(px, -D - 1.0, H + 1.9 + (k % 2) * 0.5), 0.26, 0.24, 3, 'grot', 0.7)
    for sx in (-1, 1):
        for k in range(4):
            py = -D + 0.4 + k * (2 * D - 0.8) / 3
            stake('pal', P(sx * (D + 0.75), py, H + 0.4), P(sx * (D + 1.0), py, H + 1.7 + (k % 2) * 0.4), 0.24, 0.22, 3, 'grot', 0.6)
    beam('drewno', P(-D - 0.8, -D - 0.8, H + 1.8), P(D + 0.8, -D - 0.8, H + 1.8), 0.24)
    beam('drewno', P(-D - 0.6, D + 0.7, H + 1.4), P(D + 0.6, D + 0.7, H + 1.4), 0.22)
    # a rusty iron plate shield on the outer face
    box('rdza', P(0, -D - 1.25, H - 1.6), (2.8, 0.16, 2.0), (0.1, 0, yaw))
    # peaked hide roof on the legs' tops, tusks curling up at the four corners
    rz, rt, ro = H + 4.0, H + 7.2, D + 1.4
    corners = [P(-ro, -ro, rz), P(ro, -ro, rz), P(ro, ro, rz), P(-ro, ro, rz)]
    apex = P(0, 0, rt)
    for k in range(4):
        face(('skora2', 'skora', 'skora3', 'skora')[k], [corners[k], corners[(k + 1) % 4], apex])
        face('skora_c', [corners[(k + 1) % 4], corners[k], P(0, 0, rz + 0.3)])
        cc = corners[k]
        d = (cc - P(0, 0, rz)).normalized()
        tube('kosc', [cc, cc + d * 0.7 + Vector((0, 0, 0.3)), cc + d * 1.1 + Vector((0, 0, 1.1)), cc + d * 0.8 + Vector((0, 0, 1.8))],
             [0.28, 0.22, 0.12, 0.0], 5)
    pole('drewno', apex - Vector((0, 0, 0.6)), apex + Vector((0, 0, 3.4)), 0.16, 4, 0.12)
    # a short pennant on the apex pole (black with a rust band)
    M = mtx(tuple(apex + Vector((0, 0, 3.2))), (0, 0, yaw + math.pi / 2))
    prism('flaga', [(0.0, 0.0), (2.4, -0.4), (0.0, -1.3)], 0.08, M)
    prism('flaga_r', [(0.0, 0.0), (1.2, -0.2), (1.2, -0.5), (0.0, -0.45)], 0.12, M)
    # ladder on the inner side, from the ground to the deck
    for sx in (-0.7, 0.7):
        beam('drewno', P(sx, D + 3.4, 0.0), P(sx, D + 1.0, H + 0.4), 0.22)
    for k in range(6):
        f = (k + 0.7) / 6.5
        beam('drewno', P(-0.75, D + 3.4 - 2.4 * f, (H + 0.4) * f), P(0.75, D + 3.4 - 2.4 * f, (H + 0.4) * f), 0.14)
    # brazier on the deck
    brazier(tuple(P(D - 0.6, D - 0.4, H + 0.45)), seed, 0.6)


def horn_curve(side, base, scale=1.0):
    """The beast's great horns: out sideways, sweeping back, then up and forward to a point."""
    s = side
    b = Vector(base)
    k = scale
    pts = [b, b + Vector((s * 1.6, 0.6, 0.3)) * k, b + Vector((s * 3.6, 1.1, 0.2)) * k, b + Vector((s * 5.8, 0.9, 1.0)) * k,
           b + Vector((s * 7.2, 0.0, 2.8)) * k, b + Vector((s * 7.5, -1.2, 5.0)) * k, b + Vector((s * 6.9, -2.4, 6.6)) * k]
    rad = [1.05, 0.95, 0.82, 0.66, 0.48, 0.3, 0.0]
    return pts, [r * k for r in rad]


def skull(c, s=1.0, full=None):
    """The horned skull of a great beast over the gate, facing -Y."""
    x, y, z = c
    o = Vector(c)
    S = s
    full = s > 0.6 if full is None else full
    hn = 7 if full else 5
    # cranium: a broad, flat-topped dome
    hull('kosc', [o + Vector(p) * S for p in [
        (-2.4, -0.4, 0.4), (2.4, -0.4, 0.4), (-2.6, 1.8, 0.8), (2.6, 1.8, 0.8), (-2.0, 2.6, 3.0), (2.0, 2.6, 3.0),
        (-2.2, -0.6, 3.2), (2.2, -0.6, 3.2), (-1.4, 1.0, 4.0), (1.4, 1.0, 4.0), (-1.6, -1.2, 1.8), (1.6, -1.2, 1.8)]])
    # long snout down and forward, ending in a broad muzzle
    hull('kosc', [o + Vector(p) * S for p in [
        (-1.7, -1.0, 2.6), (1.7, -1.0, 2.6), (-1.9, -0.6, 0.6), (1.9, -0.6, 0.6),
        (-1.2, -4.4, 1.6), (1.2, -4.4, 1.6), (-1.4, -4.6, -0.2), (1.4, -4.6, -0.2), (-1.0, -4.9, 0.8), (1.0, -4.9, 0.8)]])
    # brow ridge (darker, weathered)
    beam('rog', o + Vector((-2.3, -1.15, 2.75)) * S, o + Vector((2.3, -1.15, 2.75)) * S, 0.5 * S, 0.7 * S)
    # eye sockets: dark holes with embers deep inside
    for sx in (-1, 1):
        box('oczodol', o + Vector((sx * 1.6, -1.25, 2.05)) * S, (1.2 * S, 0.7 * S, 1.0 * S), (0, 0, sx * 0.35))
        box('zar', o + Vector((sx * 1.62, -1.5, 2.0)) * S, (0.55 * S, 0.3 * S, 0.45 * S), (0, 0, sx * 0.35))
        # nostril slits
        if full:
            box('oczodol', o + Vector((sx * 0.45, -4.85, 0.9)) * S, (0.4 * S, 0.3 * S, 0.8 * S), (0, 0.25 * sx, 0))
        # cheek bones
        hull('kosc', [o + Vector(p) * S for p in [(sx * 2.4, -0.6, 0.4), (sx * 2.9, -0.2, 1.6), (sx * 2.2, -2.0, 0.6),
                                                   (sx * 2.0, -0.4, 1.8), (sx * 1.6, -2.2, 0.0), (sx * 2.5, 0.6, 0.6)]])
        # the great horns, with a lighter tip band
        pts, rad = horn_curve(sx, o + Vector((sx * 2.0, 0.8, 2.9)) * S, S)
        tube('rog', pts[:6], rad[:5] + [rad[5] * 1.05], hn)
        tube('kosc', pts[5:], rad[5:], hn)
        # iron rings on the horns
        for t in ((1, 3) if full else ()):
            p = pts[t]
            d = (pts[t + 1] - pts[t - 1]).normalized()
            cyl('zelazo', tuple(p - d * 0.25 * S), rad[t] * 1.12, 0.5 * S, 7, rad[t] * 1.12, d.to_track_quat('Z', 'Y').to_euler())
        # upper tusks curling up from the muzzle
        t0 = o + Vector((sx * 1.3, -3.9, 0.1)) * S
        tube('kosc', [t0, t0 + Vector((sx * 0.5, -0.5, -0.9)) * S, t0 + Vector((sx * 0.9, -1.2, -0.6)) * S,
                      t0 + Vector((sx * 1.0, -1.6, 0.6)) * S], [0.42 * S, 0.34 * S, 0.22 * S, 0.0], 6)
    # teeth row
    for k in range(6 if full else 0):
        tx = -1.0 + k * 0.4
        cyl('kosc', (x + tx * S, y - 4.4 * S, z - 0.2 * S), 0.16 * S, 0.7 * S, 4, 0.0, (math.pi, 0, 0))


def gate():
    rr = random.Random(21)
    gy = GATE_Y
    # two towers of three big logs each, lashed together, with a small fighting platform and a brazier on top
    for sx in (-1, 1):
        cx = sx * (GATE_HALF + 1.7)
        for k, (dx, dy) in enumerate(((-1.1, -0.9), (1.1, -0.9), (0.0, 1.0))):
            h = 15.0 + (1.0 if k == 2 else 0.0) + rr.uniform(-0.3, 0.3)
            a = Vector((cx + dx, gy + dy, -0.8))
            M, L = pole('pal2', a, a + Vector((0, 0, h)), 1.15, 6, 1.0)
            cyl('grot', (cx + dx, gy + dy, -0.8 + h), 1.0, 2.0, 6, 0.0)
        for zz in (3.0, 7.5):
            cyl('lina', (cx, gy, zz), 2.42, 0.4, 6, 2.42)
        cyl('zelazo', (cx, gy, 10.8), 2.5, 0.45, 8, 2.5)
        # platform
        boxr('deski', cx - 2.6, cx + 2.6, gy - 2.4, gy + 2.6, 12.4, 12.9)
        for dx in (-2.4, 2.4):
            beam('drewno', (cx + dx, gy - 2.2, 12.4), (cx + dx * 0.4, gy - 0.6, 9.5), 0.35)
        # spiked rail at the front of the platform
        for k in range(5):
            px = cx - 2.2 + k * 1.1
            pole('pal', (px, gy - 2.3, 12.9), (px, gy - 2.55, 15.0 + (k % 2) * 0.5), 0.2, 4, 0.04)
        beam('drewno', (cx - 2.5, gy - 2.35, 14.0), (cx + 2.5, gy - 2.35, 14.0), 0.25)
        brazier((cx + sx * 1.0, gy + 1.0, 12.9), 40 + sx, 0.75)
        # shields of beaten iron nailed to the tower face
        cyl('rdza2', (cx, gy - 1.95, 5.3), 1.35, 0.25, 8, 1.35, (math.pi / 2, 0, 0))
        cyl('zelazo', (cx, gy - 2.15, 5.3), 1.45, 0.12, 8, 1.45, (math.pi / 2, 0, 0))
        cyl('zelazo', (cx, gy - 2.2, 5.3), 0.4, 0.7, 6, 0.0, (math.pi / 2, 0, 0))
    # lintel: two massive beams with iron bands
    L0 = GATE_HALF + 4.2
    beam('pal2', (-L0, gy - 1.2, 11.5), (L0, gy - 1.2, 11.5), 1.4, 1.5)
    beam('pal', (-L0 + 1, gy + 0.4, 12.6), (L0 - 1, gy + 0.4, 12.6), 1.2, 1.3)
    for bx in (-4.4, 4.4):
        beam('zelazo', (bx - 0.35, gy - 2.0, 11.5), (bx + 0.35, gy - 2.0, 11.5), 1.6, 0.18)
    # hanging chains with iron rings under the lintel
    for bx in (-5.6, 5.6):
        for k in range(4):
            box('zelazo', (bx, gy - 1.6, 10.3 - k * 0.6), (0.14, 0.35, 0.55), (0, 0, (k % 2) * math.pi / 2))
        cyl('zelazo', (bx, gy - 1.6, 7.6), 0.5, 0.3, 6, 0.5, (math.pi / 2, 0, 0))
    # the skull, sitting on the lintel, slightly tilted down to look at who comes
    skull((0.0, gy - 1.2, 12.6), 1.2)
    # gate doors: two leaves of sharpened planks, opened inwards
    for sx in (-1, 1):
        hx = sx * GATE_HALF
        ang = sx * math.radians(72)
        R = Euler((0, 0, -ang)).to_matrix()
        hinge = Vector((hx, gy + 0.3, 0))
        for k in range(5):
            off = R @ Vector((-sx * (0.65 + k * 1.22), 0, 0))
            p = hinge + off
            hh = 9.2 + (0.4 if k % 2 else 0)
            pole('deski', (p.x, p.y, -0.2), (p.x, p.y, hh), 0.62, 5, 0.6)
            cyl('grot', (p.x, p.y, hh), 0.6, 1.1, 5, 0.0)
        for zz in (2.0, 7.0):
            a = hinge + R @ Vector((-sx * 0.2, 0.7, 0)) + Vector((0, 0, zz))
            b_ = hinge + R @ Vector((-sx * 6.0, 0.7, 0)) + Vector((0, 0, zz))
            beam('zelazo', a, b_, 0.18, 0.55)
        a = hinge + R @ Vector((-sx * 0.6, 0.75, 0)) + Vector((0, 0, 2.0))
        b_ = hinge + R @ Vector((-sx * 5.6, 0.75, 0)) + Vector((0, 0, 7.0))
        beam('drewno', a, b_, 0.4, 0.5)
    # banners hanging from the lintel ends
    for sx in (-1, 1):
        x = sx * (GATE_HALF + 4.0)
        out = [(-1.3, 0.0), (1.3, 0.0), (1.3, -5.6), (0.0, -4.6), (-1.3, -5.6)]
        M = mtx((x, gy - 2.25, 10.8), (0, 0, 0))
        prism('flaga', out, 0.1, M)
        prism('flaga_r', [(-1.3, 0.0), (1.3, 0.0), (1.3, -0.3), (-1.3, -0.3)], 0.16, M)
        emblem((x, gy - 2.25, 8.2), 0.0, 1.25)
    # outward stakes before the gate (a ring of angled sharpened stakes on both sides of the road)
    for sx in (-1, 1):
        for k in range(5):
            x = sx * (GATE_HALF + 5.5 + k * 2.4)
            y = gy - 4.6 - k * 0.6
            pole('pal', (x, y + 1.2, 0.0), (x + sx * 0.4, y - 2.8, 4.4), 0.3, 4, 0.04)
            pole('pal2', (x + 1.0, y + 1.2, 0.0), (x - 0.6, y - 2.4, 3.8), 0.28, 4, 0.04)


# ---------------------------------------------------------------- yurts
def yurt(c, r, wall, roof, yaw, seed, chief=False):
    rr = random.Random(seed)
    x, y, z = c
    n = 10
    R = Euler((0, 0, yaw)).to_matrix()
    def P(px, py, pz):
        return Vector((x, y, z)) + R @ Vector((px, py, pz))
    # wall: hide panels alternating tones, ten sided
    ring_b = [P(r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n), -0.3) for k in range(n)]
    ring_t = [P(r * 0.97 * math.cos(2 * math.pi * (k + 0.5) / n), r * 0.97 * math.sin(2 * math.pi * (k + 0.5) / n), wall) for k in range(n)]
    door_k = 7 if not chief else 7     # the panel facing local -Y (angle ~ -90 deg)
    for k in range(n):
        k2 = (k + 1) % n
        m = ('skora', 'skora2', 'skora3')[(k + seed) % 3] if k != door_k else 'skora_c'
        face(m, [ring_b[k], ring_b[k2], ring_t[k2], ring_t[k]])
        # lattice post at every other corner
        if k % 2 == 0:
            beam('drewno', ring_b[k] + (ring_b[k] - P(0, 0, -0.3)).normalized() * 0.12,
                 ring_t[k] + (ring_t[k] - P(0, 0, wall)).normalized() * 0.12, 0.28)
    # roof: hide cone in alternating panels, rising to a smoke ring
    top = wall + roof
    rr_ = r * 1.16
    ring_e = [P(rr_ * math.cos(2 * math.pi * (k + 0.5) / n), rr_ * math.sin(2 * math.pi * (k + 0.5) / n), wall - 0.35) for k in range(n)]
    ring_c = [P(r * 0.2 * math.cos(2 * math.pi * (k + 0.5) / n), r * 0.2 * math.sin(2 * math.pi * (k + 0.5) / n), top) for k in range(n)]
    for k in range(n):
        k2 = (k + 1) % n
        m = ('skora2', 'skora', 'skora3', 'skora2')[(k * 3 + seed) % 4]
        face(m, [ring_e[k], ring_e[k2], ring_c[k2], ring_c[k]])
        # underside of the eave so it is not see-through from below
        face('skora_c', [ring_e[k2], ring_e[k], ring_t[k], ring_t[k2]])
        # roof poles poking out above the smoke ring (every other panel)
        if k % 2:
            continue
        a = ring_e[k] + (ring_e[k] - P(0, 0, wall)) * 0.03
        b_ = ring_c[k] + (ring_c[k] - ring_e[k]).normalized() * (1.4 + (k % 2) * 0.9)
        beam('drewno', a + Vector((0, 0, 0.15)), b_ + Vector((0, 0, 0.15)), 0.24)
    # iron band around the top of the wall, rope lashing half-way up the roof, iron crown ring
    cyl('zelazo', (x, y, z + wall - 0.9), r * 1.0, 0.45, n, r * 0.985, (0, 0, yaw + math.pi / n))
    cyl('lina', (x, y, z + wall + roof * 0.45 - 0.1), r * 0.7 + 0.06, 0.22, n, r * 0.69 + 0.06, (0, 0, yaw + math.pi / n))
    cyl('zelazo', (x, y, z + top - 0.15), r * 0.24, 0.5, n, r * 0.22, (0, 0, yaw + math.pi / n))
    # rust patches / iron plates sewn onto the wall
    for k in rr.sample(range(n), 3):
        if k == door_k:
            continue
        a = 2 * math.pi * (k + 1) / n
        p = P(r * 1.0 * math.cos(a), r * 1.0 * math.sin(a), rr.uniform(1.2, wall - 1.6))
        box(rr.choice(('rdza', 'rdza2', 'zelazo')), p, (1.6, 0.14, 1.4), (0, 0, yaw + a + math.pi / 2))
    # door: frame, flap rolled up, tusk arch above
    dw, dh = (2.4, 3.6) if not chief else (3.4, 5.0)
    yd = -r * 0.98
    for sx in (-1, 1):
        beam('drewno', P(sx * dw / 2, yd - 0.15, -0.3), P(sx * dw / 2, yd - 0.15, dh), 0.4)
        a = P(sx * (dw / 2 + 0.2), yd - 0.3, 0.0)
        pts = [a, a + R @ Vector((sx * 0.6, -0.7, 1.4)), a + R @ Vector((sx * 0.5, -0.9, 3.2)) * 1.0,
               a + R @ Vector((-sx * 0.3, -0.7, dh + 0.9)), a + R @ Vector((-sx * (dw / 2 - 0.1), -0.45, dh + 1.35))]
        tube('kosc', pts, [0.34, 0.3, 0.24, 0.14, 0.0], 5)
    beam('drewno', P(-dw / 2 - 0.2, yd - 0.15, dh), P(dw / 2 + 0.2, yd - 0.15, dh), 0.42)
    boxr_local = [P(-dw / 2 + 0.2, yd - 0.05, 0.0), P(dw / 2 - 0.2, yd - 0.05, 0.0), P(dw / 2 - 0.2, yd - 0.05, dh - 0.1), P(-dw / 2 + 0.2, yd - 0.05, dh - 0.1)]
    face('oczodol', boxr_local)
    # warm light inside the doorway
    face('goraco', [P(-dw / 2 + 0.5, yd + 0.4, 0.0), P(dw / 2 - 0.5, yd + 0.4, 0.0), P(dw / 2 - 0.5, yd + 0.4, dh * 0.55), P(-dw / 2 + 0.5, yd + 0.4, dh * 0.55)])
    pole('skora_c', P(-dw / 2, yd - 0.35, dh - 0.2), P(dw / 2, yd - 0.35, dh - 0.2), 0.42, 6)
    LIGHTS.append((tuple(P(0, yd - 1.2, 1.6)), 120 if not chief else 220, 10, 'lamp'))
    # smoke rising from the crown
    smoke(P(0, 0, top + 0.6), seed, 0.75 if not chief else 1.0)


SMOKE = []   # (position, seed, size, kind): render-only puffs; in the game a ParticleEmitter / Smoke at the same spot


def smoke(c, seed, s=1.0, kind='c_smoke2'):
    SMOKE.append((tuple(c), seed, s, kind))


def smoke_puffs():
    for c, seed, s, kind in SMOKE:
        rr = random.Random(seed + 900)
        p = Vector(c)
        for k in range(6):
            p = p + Vector((0.55 * k + rr.uniform(-0.3, 0.3), 0.25 * k + rr.uniform(-0.3, 0.3), 1.6 + 0.2 * k)) * s
            r_ = (1.0 + 0.42 * k) * s
            for j in range(2 if k > 1 else 1):
                q = p + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), rr.uniform(-0.3, 0.3))) * r_
                rock(kind, tuple(q), (r_ * rr.uniform(0.8, 1.1), r_ * rr.uniform(0.8, 1.1), r_ * 0.8), seed * 31 + k * 7 + j, 40)


CHIEF = (0.0, 25.5, 1.32)      # v02: the war-chief's great tent (centre x, y, scale; v01 was (0, 15.5, 1.0))


def chief_tent():
    global GROUP
    GROUP = 'namiot'
    cx, cy, S = CHIEF
    yurt((cx, cy, 0.0), 8.6 * S, 5.4 * S, 5.0 * S, 0.0, 77, chief=True)
    # second tier: a drum and a tall cone above
    n = 12
    z2 = (5.4 + 5.0) * S - 0.6
    cyl('skora_c', (cx, cy, z2), 2.4 * S, 1.8 * S, n, 2.4 * S)
    cyl('zelazo', (cx, cy, z2 + 0.3), 2.5 * S, 0.4 * S, n, 2.5 * S)
    zc = z2 + 1.6 * S
    cone_pts = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        cone_pts.append((cx + 3.2 * S * math.cos(a), cy + 3.2 * S * math.sin(a), zc))
    for k in range(n):
        k2 = (k + 1) % n
        face(('skora2', 'skora3')[k % 2], [Vector(cone_pts[k]), Vector(cone_pts[k2]), Vector((cx, cy, zc + 4.8 * S))])
        face('skora_c', [Vector(cone_pts[k2]), Vector(cone_pts[k]), Vector((cx, cy, zc - 0.2))])
    # central standard pole through the top with the big banner and a horned skull
    pole('drewno', (cx, cy, zc + 2.4 * S), (cx, cy, zc + 12.0 * S), 0.35 * S, 6, 0.28 * S)
    banner((cx, cy + 0.3 * S, zc + 2.9 * S), 9.6 * S, 3.6 * S, 5.6 * S, 0.0, 5, horns=True)
    # ring of great tusks around the lower roof rim, pointing up and out
    for k in range(14):
        a = 2 * math.pi * (k + 0.5) / 14
        if abs(math.degrees(a) - 270) < 18:
            continue
        b = Vector((cx + 9.6 * S * math.cos(a), cy + 9.6 * S * math.sin(a), 5.2 * S))
        o = Vector((math.cos(a), math.sin(a), 0))
        tube('kosc', [b, b + (o * 0.9 + Vector((0, 0, 0.8))) * S, b + (o * 1.4 + Vector((0, 0, 2.0))) * S,
                      b + (o * 1.1 + Vector((0, 0, 3.1))) * S], [0.4 * S, 0.34 * S, 0.2 * S, 0.0], 5)
    # war-poles of the chief's guard at four points around the tent: a tall pole with an iron crossbar and a shield
    for k, a in enumerate((0.55, 2.6, 3.9, 5.55)):
        px, py = cx + 13.2 * S * math.cos(a), cy + 11.0 * S * math.sin(a)
        if py > 41:
            continue
        pole('pal2', (px, py, -0.3), (px, py, 9.5), 0.34, 5, 0.26)
        cyl('grot', (px, py, 9.5), 0.26, 1.2, 5, 0.0)
        beam('zelazo', (px - 1.4, py, 7.8), (px + 1.4, py, 7.8), 0.18)
        shield_round((px, py - 0.4, 5.6), 10, 1.0, ('rdza', 'rdza2')[k % 2], True, 0.0, 0.1, front=True)
    # front porch: hide awning on two spears, horned skull over the door, two banners
    yd = cy - 8.6 * S
    P = 4.6 * S
    W = 3.6 * S
    for sx in (-1, 1):
        pole('drewno', (cx + sx * (W - 0.2), yd - P, 0.0), (cx + sx * (W - 0.2), yd - P, 6.4 * S), 0.26, 5)
        cyl('stal', (cx + sx * (W - 0.2), yd - P, 6.4 * S), 0.26, 1.2, 4, 0.0)
        beam('lina', (cx + sx * (W - 0.2), yd - P, 6.2 * S), (cx + sx * (W + 2.0), yd - P - 2.8 * S, 0.0), 0.09)
    zt, zb_ = 6.0 * S, 5.6 * S
    face('skora3', [Vector((cx - W, yd - P, zt)), Vector((cx + W, yd - P, zt)), Vector((cx + W + 0.2, yd + 0.6, zb_)), Vector((cx - W - 0.2, yd + 0.6, zb_))])
    face('skora_c', [Vector((cx + W, yd - P, zt - 0.04)), Vector((cx - W, yd - P, zt - 0.04)), Vector((cx - W - 0.2, yd + 0.6, zb_ - 0.04)), Vector((cx + W + 0.2, yd + 0.6, zb_ - 0.04))])
    beam('drewno', (cx - W, yd - P, zt), (cx + W, yd - P, zt), 0.34)
    skull((cx, yd - 0.6, zt + 0.6), 0.42 * S)
    for sx in (-1, 1):
        banner((cx + sx * 6.4 * S, yd - 4.2 * S, 0.0), 10.5 * S, 2.6 * S, 4.8 * S, 0.0, 10 + sx)
        brazier((cx + sx * 5.0 * S, yd - 7.6 * S, 0.0), 60 + sx, 1.0)
    # the war-chief's seat under the awning: a log bench heaped with hides, tusk armrests, a chest of loot (gold)
    tx, ty = cx, yd - 2.2
    boxr('drewno', tx - 2.2, tx + 2.2, ty - 0.8, ty + 0.8, 0.0, 1.4)
    boxr('drewno', tx - 2.2, tx + 2.2, ty + 0.5, ty + 1.0, 1.4, 4.4)
    rock('skora_j', (tx, ty - 0.1, 1.55), (2.0, 0.9, 0.35), 71, 10)
    rock('skora3', (tx, ty + 0.55, 2.9), (1.9, 0.35, 1.3), 72, 10)
    for sx in (-1, 1):
        b = Vector((tx + sx * 2.3, ty - 0.6, 1.2))
        tube('kosc', [b, b + Vector((sx * 0.2, -0.6, 0.8)), b + Vector((sx * 0.1, -0.7, 2.0)), b + Vector((-sx * 0.2, -0.3, 2.9))],
             [0.3, 0.26, 0.16, 0.0], 5)
    bx_ = cx + 6.2
    boxr('drewno', bx_ - 1.1, bx_ + 1.1, yd - 1.8, yd - 0.4, 0.0, 1.3)
    boxr('zloto', bx_ - 1.2, bx_ + 1.2, yd - 1.85, yd - 1.7, 0.9, 1.1)
    for k in range(4):
        cyl('zloto', (bx_ - 0.8 + k * 0.5, yd - 1.1, 1.3), 0.3, 0.1, 6, 0.3)


def yurts():
    global GROUP
    GROUP = 'jurty'
    # v02: eight hide yurts round the edge (v01: three), doors toward the yard
    for k, (x, y, r, seed) in enumerate(YURTS):
        yaw = math.atan2(-y, -x) + math.pi / 2       # local -Y (the door) faces the camp centre
        yurt((x, y, 0.0), r, 3.4 + 0.1 * (k % 3), 3.8 + 0.2 * (k % 2), yaw, seed)
    for k, (x, y, w, d) in enumerate(HUTS):
        hut((x, y, 0.0), w, d, math.atan2(-y, -x) + math.pi / 2, 40 + k)


YURTS = [(-41.0, 13.0, 5.0, 1), (-31.5, 30.0, 4.8, 2), (-17.5, 39.0, 4.6, 3), (18.5, 39.0, 4.8, 4),
         (31.0, 30.0, 5.2, 5), (43.0, 9.0, 5.0, 6), (-43.0, -6.5, 4.6, 7), (-19.5, -32.5, 4.6, 8)]
HUTS = [(42.5, -9.5, 8.0, 6.0), (-24.5, 17.5, 7.0, 5.4), (23.0, 15.0, 7.4, 5.6)]


def hut(c, w, d, yaw, seed):
    """A squat hut: plank walls between corner logs, a steep hide-and-plank gable roof that nearly reaches the ground
    at the back, crossed tusks on the gable ends, a hide door flap with warm light behind."""
    rr = random.Random(seed)
    x, y, z = c
    R = Euler((0, 0, yaw)).to_matrix()
    o = Vector(c)
    def P(px, py, pz):
        return o + R @ Vector((px, py, pz))
    hw, hd, wh = w / 2, d / 2, 3.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole('pal', P(sx * hw, sy * hd, -0.3), P(sx * hw, sy * hd, wh + 0.5), 0.42, 5)
    # walls as vertical plank boards (slightly ragged tops)
    for (ax, ay), (bx, by) in (((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))):
        L = math.hypot(bx - ax, by - ay)
        n = max(3, int(L / 1.1))
        for k in range(n):
            t0, t1 = (k + 0.08) / n, (k + 0.92) / n
            px0, py0 = ax + (bx - ax) * t0, ay + (by - ay) * t0
            px1, py1 = ax + (bx - ax) * t1, ay + (by - ay) * t1
            front = ay == -hd and by == -hd and abs((px0 + px1) / 2) < 1.2
            if front:
                continue
            top = wh + rr.uniform(-0.25, 0.2)
            m = 'deski' if (k + seed) % 3 else 'pal2'
            face(m, [P(px0, py0, -0.2), P(px1, py1, -0.2), P(px1, py1, top), P(px0, py0, top)])
            face(m, [P(px1, py1, -0.2), P(px0, py0, -0.2), P(px0, py0, top), P(px1, py1, top)])
    beam('drewno', P(-hw, -hd - 0.1, wh - 0.2), P(hw, -hd - 0.1, wh - 0.2), 0.36)
    beam('drewno', P(-hw, hd + 0.1, wh - 0.2), P(hw, hd + 0.1, wh - 0.2), 0.36)
    # gable roof (ridge along local X), deep eaves
    ridge = wh + 3.4
    ov = 1.0
    for sy in (-1, 1):
        e0, e1 = P(-hw - ov, sy * (hd + 1.2), wh - 0.6), P(hw + ov, sy * (hd + 1.2), wh - 0.6)
        r0, r1 = P(-hw - ov, 0, ridge), P(hw + ov, 0, ridge)
        hull('skora2' if sy < 0 else 'skora', [e0, e1, r0, r1, e0 + Vector((0, 0, 0.25)), e1 + Vector((0, 0, 0.25)),
                                               r0 + Vector((0, 0, 0.25)), r1 + Vector((0, 0, 0.25))])
        # weighting logs across the roof
        for t in (-0.55, 0.0, 0.55):
            a_ = P(t * hw, sy * (hd + 0.9), wh - 0.2)
            b_ = P(t * hw, sy * 0.4, ridge + 0.1)
            beam('drewno', a_, b_, 0.22)
    # gable ends: triangles in planks
    for sx in (-1, 1):
        face('deski', [P(sx * hw, -hd, wh), P(sx * hw, hd, wh), P(sx * hw, 0, ridge - 0.2)])
        face('deski', [P(sx * hw, hd, wh), P(sx * hw, -hd, wh), P(sx * hw, 0, ridge - 0.2)])
        # crossed tusks at the ridge ends
        b = P(sx * (hw + ov + 0.1), 0, ridge)
        for sy in (-1, 1):
            tube('kosc', [b + R @ Vector((0, -sy * 0.4, -0.4)), b + R @ Vector((0, sy * 0.3, 0.6)), b + R @ Vector((0, sy * 0.9, 1.5))],
                 [0.2, 0.15, 0.0], 5)
    beam('pal2', P(-hw - ov - 0.2, 0, ridge + 0.15), P(hw + ov + 0.2, 0, ridge + 0.15), 0.4)
    # door: dark opening, glow, hide flap rolled up, tusk arch
    dw, dh = 2.0, 2.9
    face('oczodol', [P(-dw / 2, -hd + 0.05, 0.0), P(dw / 2, -hd + 0.05, 0.0), P(dw / 2, -hd + 0.05, dh), P(-dw / 2, -hd + 0.05, dh)])
    face('goraco', [P(-dw / 2 + 0.3, -hd + 0.5, 0.0), P(dw / 2 - 0.3, -hd + 0.5, 0.0), P(dw / 2 - 0.3, -hd + 0.5, dh * 0.5), P(-dw / 2 + 0.3, -hd + 0.5, dh * 0.5)])
    for sx in (-1, 1):
        beam('drewno', P(sx * (dw / 2 + 0.15), -hd - 0.1, -0.2), P(sx * (dw / 2 + 0.15), -hd - 0.1, dh + 0.2), 0.34)
    beam('drewno', P(-dw / 2 - 0.4, -hd - 0.15, dh + 0.2), P(dw / 2 + 0.4, -hd - 0.15, dh + 0.2), 0.36)
    pole('skora_c', P(-dw / 2, -hd - 0.4, dh - 0.1), P(dw / 2, -hd - 0.4, dh - 0.1), 0.36, 6)
    # an iron plate patch and a hide drying on the side wall
    box(rr.choice(('rdza', 'rdza2')), P(hw * 0.4, -hd - 0.12, 1.4), (1.5, 0.12, 1.2), (0, rr.uniform(-0.2, 0.2), yaw))
    face('skora_j', [P(hw + 0.12, -hd * 0.6, 0.6), P(hw + 0.12, hd * 0.5, 0.8), P(hw + 0.12, hd * 0.4, 2.7), P(hw + 0.12, -hd * 0.5, 2.6)])
    LIGHTS.append((tuple(P(0, -hd - 1.2, 1.5)), 100, 10, 'lamp'))
    smoke(P(hw * 0.5, 0.0, ridge + 0.3), seed + 7, 0.6)


# ---------------------------------------------------------------- v02: fighting / training ring
ARENA = (-23.0, -2.0, 10.0)      # centre x, y, radius


def arena():
    """A ring of sharpened stakes lashed with rope around a trodden sand floor; entrance toward the camp centre (+X),
    straw-and-hide training dummies, a weapon rack, log benches for the onlookers, banners and braziers at the mouth."""
    global GROUP
    GROUP = 'arena'
    rr = random.Random(55)
    ax, ay, R_ = ARENA
    cyl('piasek', (ax, ay, -0.25), R_ - 0.2, 0.33, 20, R_ - 0.4)
    n = 30
    posts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.32:   # mouth on +X
            posts.append(None)
            continue
        px, py = ax + R_ * math.cos(a), ay + R_ * math.sin(a)
        h = 3.0 + (0.9 if k % 5 == 0 else 0.0) + rr.uniform(-0.2, 0.2)
        stake('pal' if k % 2 else 'pal2', (px, py, -0.4), (px, py, h), 0.36, 0.32, 5, 'grot', 0.8)
        posts.append((px, py))
    for k in range(n):
        p0, p1 = posts[k], posts[(k + 1) % n]
        if p0 is None or p1 is None:
            continue
        for zz in (1.1, 2.3) if k % 2 else (2.3,):
            beam('lina', (p0[0], p0[1], zz), (p1[0], p1[1], zz - 0.12), 0.12)
    # gate posts at the mouth: two tall posts with horned skulls
    for sx in (-1, 1):
        a = sx * 0.4
        px, py = ax + R_ * math.cos(a), ay + R_ * math.sin(a)
        pole('pal2', (px, py, -0.4), (px, py, 6.0), 0.48, 6, 0.4)
        skull((px, py, 6.0), 0.22, full=False)
        brazier((px + 1.6, py + sx * 1.6, 0.0), 130 + sx, 0.85)
        banner((px + 2.8, py + sx * 0.4, 0.0), 9.0, 2.2, 3.8, math.radians(-90), 140 + sx)
    # training dummies: a post, a crossbar of arms, a straw body wrapped in hide, an old helmet
    for k, (dx, dy) in enumerate(((-4.5, 3.0), (-5.0, -3.4), (-1.0, 5.6))):
        px, py = ax + dx, ay + dy
        yaw = math.atan2(-dy, -dx)
        Rr = Euler((0, 0, yaw + math.pi / 2)).to_matrix()
        pole('drewno', (px, py, -0.2), (px, py, 5.0), 0.2, 5)
        beam('drewno', Vector((px, py, 3.7)) + Rr @ Vector((-1.6, 0, 0)), Vector((px, py, 3.7)) + Rr @ Vector((1.6, 0, 0)), 0.2)
        cyl('sloma', (px, py, 1.6), 0.75, 2.5, 7, 0.65)
        cyl('skora2', (px, py, 2.4), 0.82, 1.2, 7, 0.78)
        beam('lina', (px - 0.8, py, 2.1), (px + 0.8, py, 2.1), 0.1)
        cyl('sloma', (px, py, 4.2), 0.5, 0.8, 6, 0.4)
        cyl(('zelazo', 'rdza', 'stal')[k], (px, py, 4.75), 0.55, 0.45, 7, 0.45)
        cyl(('zelazo', 'rdza', 'stal')[k], (px, py, 5.2), 0.45, 0.3, 7, 0.0)
        # a wooden shield tied to one arm
        tip = Vector((px, py, 3.2)) + Rr @ Vector((1.4, -0.3, 0))
        shield_round(tuple(tip), 10, 0.8, ('deski', 'skora2', 'deski')[k], False, yaw + math.pi / 2, 0.0)
    # a spear stand against the ring's back: a crossbar on two posts with practice spears leaning on it
    bx = ax - R_ + 2.0
    for py in (ay - 1.8, ay + 1.8):
        pole('drewno', (bx, py, -0.2), (bx, py, 3.4), 0.2, 4)
    beam('drewno', (bx, ay - 2.2, 3.2), (bx, ay + 2.2, 3.2), 0.24)
    for k in range(4):
        py = ay - 1.4 + k * 0.95
        spear((bx + 1.2, py, 0.0), (-0.32, 0.05 * (k - 1.5), 1.0), 5.4)
    # benches (split logs) outside the ring for onlookers
    for a in (1.2, 1.85, -1.2, -1.85):
        bx, by = ax + (R_ + 2.2) * math.cos(a), ay + (R_ + 2.2) * math.sin(a)
        dvec = Vector((-math.sin(a), math.cos(a), 0))
        pole('drewno', (bx - dvec.x * 2.2, by - dvec.y * 2.2, 0.5), (bx + dvec.x * 2.2, by + dvec.y * 2.2, 0.5), 0.5, 6)
    # scuffed sand: a few darker ash patches and a fallen practice shield
    for j in range(4):
        rock('popiol', (ax + rr.uniform(-5, 4), ay + rr.uniform(-5, 5), -0.1), (rr.uniform(1.2, 2.2), rr.uniform(0.9, 1.6), 0.18), 160 + j, 8, flat=0.1)
    shield_round((ax + 2.0, ay - 2.5, 0.15), 10, 0.85, 'tarcza_b', True, 0.4, math.pi / 2 - 0.05, 'tarcza_n')




# ---------------------------------------------------------------- war drums
def drum_lacing(c0, c1, r, n, m='lina'):
    """Zig-zag cords between two rims (centres c0, c1, radius r) around a drum axis."""
    c0, c1 = Vector(c0), Vector(c1)
    d = (c1 - c0).normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 0.5) / n
        p0 = c0 + (u * math.cos(a0) + v * math.sin(a0)) * r
        p1 = c1 + (u * math.cos(a1) + v * math.sin(a1)) * r
        beam(m, p0, p1, 0.12)


def drum(c0, c1, r, belly, seed, emblem_side=None):
    c0, c1 = Vector(c0), Vector(c1)
    d = (c1 - c0)
    L = d.length
    rot = d.normalized().to_track_quat('Z', 'Y').to_euler()
    # body: bulging barrel (two frusta)
    mid = c0 + d / 2
    cyl('rdza2', tuple(c0), r * 0.98, L / 2, 10, r * belly, rot)
    cyl('rdza2', tuple(mid), r * belly, L / 2, 10, r * 0.98, rot)
    # skin heads (overhanging rims) and iron hoops
    dn = d.normalized()
    for cc, sg in ((c0, 1), (c1, -1)):
        cyl('skora_j', tuple(cc - dn * 0.15 * sg if sg > 0 else cc - dn * 0.15), r * 1.06, 0.3, 12, r * 1.06, rot)
        cyl('zelazo', tuple(cc + dn * 0.25 * sg - dn * 0.2), r * 1.08, 0.35, 12, r * 1.08, rot)
    drum_lacing(c0 + dn * 0.4, c1 - dn * 0.4, r * 1.0 + 0.05, 6 if r < 2 else 8)
    cyl('zelazo', tuple(mid - dn * 0.3), r * belly + 0.05, 0.6, 12, r * belly + 0.05, rot)
    # painted crossed tusks on the head facing the camp
    if emblem_side is not None:
        cc = c0 if emblem_side == 0 else c1
        sg = -1 if emblem_side == 0 else 1
        p = cc + dn * sg * 0.12
        yaw = math.atan2(dn.y, dn.x) + math.pi / 2 if abs(dn.z) < 0.5 else 0.0
        if abs(dn.z) < 0.5:
            emblem(p + dn * sg * 0.0, yaw if sg > 0 else yaw + math.pi, r * 0.75, both=False, depth=0.05)


DRUMS = (-30.0, -22.0)      # v02 (v01: -19, -2.5)
FORGE = (29.0, -21.0)       # v02 (v01: 18.5, -5)


def drum_platform():
    global GROUP
    GROUP = 'beben'
    rr = random.Random(5)
    cx, cy = DRUMS
    x0, x1, y0, y1, zt = cx - 6.0, cx + 5.0, cy - 4.6, cy + 4.6, 3.0
    # log posts and the deck
    for px in (x0 + 0.5, cx - 0.5, x1 - 0.5):
        for py in (y0 + 0.5, y1 - 0.5):
            pole('pal', (px, py, -0.4), (px, py, zt), 0.55, 6)
    for k in range(int((x1 - x0) / 1.1)):
        px = x0 + 0.55 + k * 1.1
        boxr('deski', px - 0.52, px + 0.52, y0 - rr.uniform(0, 0.3), y1 + rr.uniform(0, 0.3), zt, zt + 0.45 + rr.uniform(0, 0.08))
    for py in (y0 + 0.3, y1 - 0.3):
        beam('drewno', (x0, py, zt - 0.4), (x1, py, zt - 0.4), 0.6)
    for px in (x0 + 0.5, x1 - 0.5):
        beam('drewno', (px, y0 + 0.5, 0.2), (px, y1 - 0.5, zt - 0.6), 0.35)
    # steps down toward the camp centre (+X)
    for k in range(5):
        sx = x1 + 0.5 + k * 0.9
        boxr('deski', sx - 0.5, sx + 0.5, cy - 2.0, cy + 2.0, -0.2, zt - k * 0.62)
    # back rail with spikes
    for k in range(7):
        py = y0 + 0.6 + k * 1.33
        pole('pal2', (x0 + 0.3, py, zt), (x0 + 0.1, py, zt + 2.4 + (k % 2) * 0.6), 0.22, 4, 0.05)
    beam('drewno', (x0 + 0.3, y0 + 0.4, zt + 1.6), (x0 + 0.3, y1 - 0.4, zt + 1.6), 0.28)
    # the great drum on a cradle, axis along Y
    gz = zt + 0.45 + 3.4
    for py in (cy - 2.2, cy + 2.2):
        beam('drewno', (cx - 2.4, py, zt + 0.4), (cx - 0.5, py, gz - 1.0), 0.5)
        beam('drewno', (cx + 1.2, py, zt + 0.4), (cx - 0.5, py, gz - 1.0), 0.5)
    drum((cx - 0.5, cy - 2.6, gz), (cx - 0.5, cy + 2.6, gz), 3.2, 1.12, 1, emblem_side=0)
    # two tall drums standing
    for k, (dx, dy) in enumerate(((-3.6, -3.4), (-3.8, 3.3))):
        bx, by = cx + dx, cy + dy
        for j in range(3):
            a = 2 * math.pi * j / 3
            pole('drewno', (bx + 1.3 * math.cos(a), by + 1.3 * math.sin(a), zt + 0.4), (bx + 1.0 * math.cos(a), by + 1.0 * math.sin(a), zt + 1.8), 0.18, 4)
        drum((bx, by, zt + 1.6), (bx, by, zt + 5.4), 1.25, 1.12, 10 + k)
    # bone drumsticks: crossed against the great drum and one in a rest
    for s in (-1, 1):
        a = Vector((cx + 2.6, cy + s * 1.0, zt + 0.5))
        b_ = a + Vector((-0.9, s * 0.6, 3.0))
        pole('kosc', a, b_, 0.16, 5, 0.2)
        cyl('kosc', tuple(b_), 0.45, 0.5, 6, 0.3)
        cyl('skora_c', tuple(b_ + Vector((0, 0, 0.2))), 0.5, 0.7, 6, 0.45)
    # banners at the platform's front corners and a brazier on the deck
    banner((x1 - 0.4, y0 - 0.2, zt), 9.0, 2.4, 4.0, math.radians(-90), 31)
    banner((x1 - 0.4, y1 + 0.2, zt), 9.0, 2.4, 4.0, math.radians(-90), 32)
    brazier((cx + 2.8, cy - 3.4, zt + 0.45), 70, 0.7)
    # a stack of spare drumsticks / skulls of beasts (horned) on the deck corner
    skull((cx + 3.6, cy + 2.4, zt + 0.5 + 0.0), 0.26)


# ---------------------------------------------------------------- forge
def anvil(c, yaw, s=1.0):
    x, y, z = c
    R = Euler((0, 0, yaw)).to_matrix()
    o = Vector(c)
    # stump
    cyl('drewno', (x, y, z), 1.15 * s, 1.9 * s, 8, 1.0 * s)
    cyl('pal2', (x, y, z + 1.9 * s), 1.02 * s, 0.12, 8, 1.02 * s)
    zb = z + 2.0 * s
    # anvil: foot, waist, face, horn, heel
    hull('zelazo', [o + R @ Vector(p) * s + Vector((0, 0, zb - z)) for p in
                    [(-0.9, -0.6, 0), (0.9, -0.6, 0), (-0.9, 0.6, 0), (0.9, 0.6, 0), (-0.55, -0.35, 0.6), (0.55, -0.35, 0.6), (-0.55, 0.35, 0.6), (0.55, 0.35, 0.6)]])
    hull('zelazo', [o + R @ Vector(p) * s + Vector((0, 0, zb - z)) for p in
                    [(-0.4, -0.3, 0.6), (0.4, -0.3, 0.6), (-0.4, 0.3, 0.6), (0.4, 0.3, 0.6), (-1.2, -0.5, 1.05), (1.0, -0.5, 1.05), (-1.2, 0.5, 1.05), (1.0, 0.5, 1.05)]])
    hull('stal', [o + R @ Vector(p) * s + Vector((0, 0, zb - z)) for p in
                  [(-1.25, -0.52, 1.05), (1.05, -0.52, 1.05), (-1.25, 0.52, 1.05), (1.05, 0.52, 1.05),
                   (-1.25, -0.52, 1.4), (1.05, -0.52, 1.4), (-1.25, 0.52, 1.4), (1.05, 0.52, 1.4)]])
    hull('zelazo', [o + R @ Vector(p) * s + Vector((0, 0, zb - z)) for p in
                    [(1.05, -0.45, 1.05), (1.05, 0.45, 1.05), (1.05, -0.45, 1.38), (1.05, 0.45, 1.38), (2.2, 0, 1.3), (2.2, 0, 1.25)]])
    # a hot blade lying on the face, a hammer beside it
    hull('goraco', [o + R @ Vector(p) * s + Vector((0, 0, zb - z)) for p in
                    [(-1.0, -0.15, 1.4), (0.7, -0.22, 1.4), (1.0, 0.0, 1.4), (0.7, 0.22, 1.4), (-1.0, 0.15, 1.4),
                     (-1.0, 0, 1.52), (0.7, 0, 1.52)]])
    beam('zelazo', o + R @ Vector((-1.0, 0, 1.46)) * s + Vector((0, 0, zb - z)), o + R @ Vector((-2.2, 0.3, 1.46)) * s + Vector((0, 0, zb - z)), 0.12)
    hp = o + R @ Vector((-0.3, -1.5, 0)) * s
    beam('drewno', (hp.x, hp.y, z), (hp.x + 0.6, hp.y - 0.2, z + 2.6 * s), 0.18)
    box('zelazo', (hp.x + 0.6, hp.y - 0.2, z + 2.6 * s), (0.9 * s, 0.5 * s, 0.5 * s), (0, 0, yaw))
    LIGHTS.append((tuple(o + Vector((0, 0, (zb - z) + 2.0))), 60, 8, 'fire'))


def forge():
    global GROUP
    GROUP = 'kuznia'
    rr = random.Random(9)
    cx, cy = FORGE
    # raised hearth of basalt blocks; the coal bed on top glows
    hx0, hx1, hy0, hy1, hz = cx - 2.8, cx + 2.8, cy + 0.4, cy + 4.6, 2.4
    k = 0
    for ix in range(4):
        for iy in range(3):
            for iz in range(2):
                bx = hx0 + 0.7 + ix * 1.4 + rr.uniform(-0.05, 0.05)
                by = hy0 + 0.7 + iy * 1.4
                if 0 < ix < 3 and iy == 1 and iz == 1:
                    continue
                box('bazalt' if (ix + iy + iz) % 2 else 'bazalt2', (bx, by, 0.6 + iz * 1.2 - 0.25),
                    (1.38, 1.38, 1.18), (0, 0, rr.uniform(-0.05, 0.05)))
    # coal bed: glowing core, dark coal lumps
    boxr('zar', hx0 + 0.75, hx1 - 0.75, hy0 + 0.75, hy1 - 0.75, hz - 0.5, hz - 0.05)
    for j in range(5):
        rock('zar', (rr.uniform(hx0 + 1.0, hx1 - 1.0), rr.uniform(hy0 + 1.0, hy1 - 1.0), hz - 0.05), (0.4, 0.4, 0.3), 350 + j, 8)
    for j in range(7):
        rock('wegiel', (rr.uniform(hx0 + 1.0, hx1 - 1.0), rr.uniform(hy0 + 1.0, hy1 - 1.0), hz - 0.15), (0.45, 0.45, 0.28), 300 + j, 8)
    flame((cx - 0.8, cy + 2.4, hz - 0.2), 2.2, 0.9, 12, coals=False)
    flame((cx + 0.9, cy + 2.7, hz - 0.2), 1.6, 0.7, 14, coals=False)
    LIGHTS.append(((cx, cy + 2.4, hz + 1.2), 3500, 26, 'forge'))
    LIGHTS.append(((cx, cy - 0.2, hz + 0.2), 700, 14, 'forge'))
    # iron hood on four posts, chimney pipe, smoke
    for px in (hx0 - 0.1, hx1 + 0.1):
        for py in (hy0 - 0.1, hy1 + 0.1):
            pole('zelazo', (px, py, 0.0), (px, py, 8.0), 0.2, 4)
    hull('rdza2', [(hx0 - 0.6, hy0 - 0.6, 6.6), (hx1 + 0.6, hy0 - 0.6, 6.6), (hx0 - 0.6, hy1 + 0.6, 6.6), (hx1 + 0.6, hy1 + 0.6, 6.6),
                   (cx - 0.8, cy + 1.7, 9.2), (cx + 0.8, cy + 1.7, 9.2), (cx - 0.8, cy + 3.3, 9.2), (cx + 0.8, cy + 3.3, 9.2)])
    cyl('zelazo', (cx, cy + 2.5, 9.0), 0.75, 4.0, 8, 0.7)
    cyl('zelazo', (cx, cy + 2.5, 12.8), 1.0, 0.5, 8, 0.85)
    for k in range(4):
        beam('rdza', (hx0 - 0.6 + k * 2.0, hy0 - 0.62, 6.6), (hx0 - 0.6 + k * 2.0 + 0.4, hy0 - 0.62, 7.4), 0.12, 1.5)
    smoke((cx, cy + 2.5, 12.6), 50, 0.85)
    # bellows on the +X side: two boards and a leather bag, nozzle into the hearth, a lever
    bx = hx1 + 1.6
    hull('skora_c', [(bx - 1.0, cy + 1.2, 1.2), (bx - 1.0, cy + 3.8, 1.2), (bx + 1.6, cy + 1.6, 1.0), (bx + 1.6, cy + 3.4, 1.0),
                     (bx - 1.0, cy + 1.2, 2.2), (bx - 1.0, cy + 3.8, 2.2), (bx + 1.6, cy + 1.6, 2.6), (bx + 1.6, cy + 3.4, 2.6),
                     (bx + 0.4, cy + 2.5, 3.0)])
    for zz in (0.95, 2.7):
        hull('deski', [(bx - 1.1, cy + 1.1, zz), (bx - 1.1, cy + 3.9, zz), (bx + 1.8, cy + 1.5, zz + (0.2 if zz > 2 else -0.0)),
                       (bx + 1.8, cy + 3.5, zz + (0.2 if zz > 2 else 0.0)), (bx - 1.1, cy + 1.1, zz + 0.2), (bx + 1.8, cy + 3.5, zz + 0.2)])
    pole('zelazo', (bx - 1.0, cy + 2.5, 1.9), (hx1 - 0.6, cy + 2.5, hz - 0.3), 0.2, 5, 0.12)
    for py in (cy + 1.4, cy + 3.6):
        pole('drewno', (bx + 1.9, py, 0.0), (bx + 1.9, py, 3.2), 0.18, 4)
    beam('drewno', (bx + 1.9, cy + 2.5, 3.6), (bx - 0.4, cy + 2.5, 5.2), 0.24)
    # anvil in front of the hearth
    anvil((cx - 0.6, cy - 3.2, 0.0), math.radians(8), 1.0)
    # quench trough: plank box with dark water and a puff of steam
    tx0, tx1, ty0, ty1 = cx - 6.8, cx - 3.4, cy - 4.0, cy - 2.2
    boxr('deski', tx0, tx1, ty0, ty0 + 0.3, 0.0, 1.6)
    boxr('deski', tx0, tx1, ty1 - 0.3, ty1, 0.0, 1.6)
    boxr('deski', tx0, tx0 + 0.3, ty0, ty1, 0.0, 1.6)
    boxr('deski', tx1 - 0.3, tx1, ty0, ty1, 0.0, 1.6)
    boxr('woda', tx0 + 0.3, tx1 - 0.3, ty0 + 0.3, ty1 - 0.3, 0.0, 1.35)
    for xx in (tx0 + 0.5, tx1 - 0.5):
        boxr('zelazo', xx - 0.15, xx + 0.15, ty0 - 0.05, ty1 + 0.05, 0.3, 1.65)
    # tongs leaning in the trough, a half-quenched blade
    beam('zelazo', (tx0 + 1.4, ty0 + 0.9, 0.6), (tx0 + 2.4, ty0 - 0.2, 3.0), 0.12)
    beam('zelazo', (tx0 + 1.6, ty0 + 0.9, 0.6), (tx0 + 2.6, ty0 - 0.1, 3.0), 0.12)
    smoke((tx0 + 1.6, ty0 + 0.9, 0.9), 600, 0.14, 'c_steam')
    # tool rack: a beam on two posts with hammers and tongs hanging
    rx, ry = cx - 4.6, cy + 3.6
    for px in (rx - 1.6, rx + 1.6):
        pole('drewno', (px, ry, 0.0), (px, ry, 4.0), 0.2, 4)
    beam('drewno', (rx - 2.0, ry, 3.8), (rx + 2.0, ry, 3.8), 0.3)
    for k in range(4):
        px = rx - 1.2 + k * 0.8
        beam('zelazo', (px, ry - 0.2, 3.7), (px, ry - 0.2, 1.6), 0.1)
        if k % 2:
            box('zelazo', (px, ry - 0.2, 1.5), (0.45, 0.35, 0.6))
        else:
            beam('zelazo', (px - 0.25, ry - 0.2, 1.4), (px + 0.25, ry - 0.2, 1.8), 0.1)
    # scrap pile and finished blades/axe heads leaning by the hearth, ingots on a crate
    for j in range(7):
        box(rr.choice(('rdza', 'rdza2', 'zelazo')), (cx + 4.8 + rr.uniform(-1, 1), cy - 1.8 + rr.uniform(-1.2, 1.2), 0.25 + j * 0.12),
            (rr.uniform(0.8, 1.6), rr.uniform(0.5, 1.2), 0.18), (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    boxr('deski', cx + 2.2, cx + 3.8, cy - 3.2, cy - 2.0, 0.0, 1.1)
    for j in range(4):
        boxr('stal', cx + 2.35 + (j % 2) * 0.7, cx + 2.95 + (j % 2) * 0.7, cy - 3.0, cy - 2.2, 1.1 + (j // 2) * 0.3, 1.38 + (j // 2) * 0.3)
    # grindstone
    gx, gy = cx + 5.4, cy + 4.0
    cyl('kamien', (gx, gy - 0.25, 1.6), 1.2, 0.5, 10, 1.2, (math.pi / 2, 0, 0))
    for py in (gy - 0.6, gy + 0.6):
        boxr('drewno', gx - 0.15, gx + 0.15, py - 0.1, py + 0.1, 0.0, 1.8)
    beam('zelazo', (gx, gy - 0.9, 1.6), (gx, gy + 0.9, 1.6), 0.14)
    # stack of firewood beside the hearth
    for j in range(7):
        row, col = divmod(j, 4)
        yy = cy + 0.4 + col * 0.7 + row * 0.35
        pole('pal2' if j % 2 else 'drewno', (cx - 5.9, yy - 1.2, 0.35 + row * 0.6), (cx - 3.7, yy - 1.2, 0.35 + row * 0.6), 0.32, 5)
    # hide-on-poles windbreak behind the forge
    for k in range(3):
        px = cx - 3.0 + k * 3.0
        pole('drewno', (px, cy + 6.4, 0.0), (px, cy + 6.6, 4.6), 0.2, 4)
    face('skora2', [Vector((cx - 3.0, cy + 6.3, 0.6)), Vector((cx, cy + 6.3, 0.4)), Vector((cx, cy + 6.5, 4.2)), Vector((cx - 3.0, cy + 6.5, 4.3))])
    face('skora', [Vector((cx, cy + 6.3, 0.4)), Vector((cx + 3.0, cy + 6.3, 0.6)), Vector((cx + 3.0, cy + 6.5, 4.4)), Vector((cx, cy + 6.5, 4.2))])
    face('skora_c', [Vector((cx, cy + 6.6, 0.4)), Vector((cx - 3.0, cy + 6.6, 0.6)), Vector((cx - 3.0, cy + 6.8, 4.3)), Vector((cx, cy + 6.8, 4.2))])
    face('skora_c', [Vector((cx + 3.0, cy + 6.6, 0.6)), Vector((cx, cy + 6.6, 0.4)), Vector((cx, cy + 6.8, 4.2)), Vector((cx + 3.0, cy + 6.8, 4.4))])


# ---------------------------------------------------------------- trophy racks (captured weapons and shields)
def sword(base, tip_dir, L, rr):
    base = Vector(base)
    d = Vector(tip_dir).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 0.1:
        side = Vector((1, 0, 0))
    side.normalize()
    grip = base + d * 0.9
    beam('skora_c', base, grip, 0.18)
    beam('zloto' if rr.random() < 0.4 else 'zelazo', grip - side * 0.6, grip + side * 0.6, 0.16)
    hull('stal', [grip + side * 0.18, grip - side * 0.18, grip + d * (L - 0.6) + side * 0.14, grip + d * (L - 0.6) - side * 0.14,
                  grip + d * L, grip + Vector((0, 0, 0.0)) + d * 0.1 + side.cross(d) * 0.06,
                  grip + d * (L - 0.6) + side.cross(d) * 0.05])


def axe(base, up, L, rr):
    base = Vector(base)
    d = Vector(up).normalized()
    top = base + d * L
    pole('drewno', base, top, 0.13, 4)
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 0.1:
        side = Vector((1, 0, 0))
    side.normalize()
    hull('stal', [top - d * 0.2, top - d * 1.1, top + side * 1.0 + d * 0.3, top + side * 1.0 - d * 1.6, top + side * 0.3 - d * 0.6,
                  top - d * 0.2 + side.cross(d) * 0.08, top - d * 1.1 - side.cross(d) * 0.08])


def spear(base, up, L):
    base = Vector(base)
    d = Vector(up).normalized()
    top = base + d * L
    pole('drewno', base, top, 0.11, 4)
    cyl('stal', tuple(top), 0.22, 1.2, 4, 0.0, d.to_track_quat('Z', 'Y').to_euler())


def shield_round(c, n, r, m, boss=True, yaw=0.0, tilt=0.0, mark=None, front=False):
    """`front`: the boss and the band on the shield's +Z side (hung on a rack or a pole: towards the viewer), not under it"""
    rot = (math.pi / 2 + tilt, 0, yaw)
    cyl(m, c, r, 0.2, 8, r, rot)
    cyl('zelazo', c, r + 0.08, 0.14, 8, r + 0.08, rot)
    R = Euler(rot).to_matrix()
    if front:
        if boss:
            cyl('stal', tuple(Vector(c) + R @ Vector((0, 0, 0.19))), 0.35, 0.3, 6, 0.0, rot)
        if mark:
            hull(mark, [Vector(c) + R @ Vector((x, y, z)) for x in (-r * 0.85, r * 0.85) for y in (-0.25, 0.25) for z in (0.18, 0.24)])
        return
    if boss:
        cyl('stal', tuple(Vector(c) + R @ Vector((0, 0, -0.05))), 0.35, 0.0, 6, 0.0)
        cyl('stal', tuple(Vector(c) - R @ Vector((0, 0, 0.0))), 0.35, -0.3, 6, 0.0, rot)
    if mark:
        # a simple painted band / chevron in another colour
        hull(mark, [Vector(c) + R @ Vector(p) for p in [(-r * 0.85, -0.25, -0.13), (r * 0.85, -0.25, -0.13), (-r * 0.85, 0.25, -0.13),
                                                         (r * 0.85, 0.25, -0.13), (-r * 0.85, -0.25, -0.17), (r * 0.85, 0.25, -0.17)]])


def shield_kite(c, yaw, m, mark, tilt=0.15):
    pts = [(-1.0, 1.2), (1.0, 1.2), (1.05, 0.2), (0.0, -1.9), (-1.05, 0.2)]
    M = mtx(c, (tilt, 0, yaw))
    prism(m, pts, 0.18, M)
    prism('zelazo', [(-1.08, 1.28), (1.08, 1.28), (1.08, 1.05), (-1.08, 1.05)], 0.24, M)
    # a pale chevron of the shield's old owners (one slanting band down each half: never two bands across each other)
    prism(mark, [(-0.93, 0.62), (0.0, -0.28), (0.93, 0.62), (0.93, 0.12), (0.0, -0.80), (-0.93, 0.12)], 0.24, M)


def weapon_rack(c, yaw, seed):
    """An A-frame rack: two crossed-leg frames joined by two rails; weapons leaning in, shields hung on the front."""
    rr = random.Random(seed)
    x, y, z = c
    R = Euler((0, 0, yaw)).to_matrix()
    o = Vector(c)
    def P(px, py, pz):
        return o + R @ Vector((px, py, pz))
    W = 6.0
    for sx in (-W / 2, W / 2):
        beam('drewno', P(sx, -1.4, 0), P(sx, 0.4, 4.6), 0.34)
        beam('drewno', P(sx, 1.4, 0), P(sx, -0.4, 4.6), 0.34)
        cyl('kosc', tuple(P(sx, 0, 4.5)), 0.28, 0.9, 5, 0.0)
    beam('drewno', P(-W / 2 - 0.4, 0, 4.0), P(W / 2 + 0.4, 0, 4.0), 0.3)
    beam('drewno', P(-W / 2, -1.1, 0.9), P(W / 2, -1.1, 0.9), 0.26)
    beam('drewno', P(-W / 2, 1.1, 0.9), P(W / 2, 1.1, 0.9), 0.26)
    # weapons leaning on the top bar from both sides
    for k in range(6):
        px = -W / 2 + 0.7 + k * (W - 1.4) / 5
        side = -1 if k % 2 == 0 else 1
        base = P(px + rr.uniform(-0.2, 0.2), side * 1.5, 0.05)
        top = P(px + rr.uniform(-0.3, 0.3), side * 0.25, 4.3)
        kind = k % 3
        if kind == 0:
            sword(base, top - base, 4.4, rr)
        elif kind == 1:
            axe(base, top - base, 4.6, rr)
        else:
            spear(base, (top - base) + Vector((0, 0, 1.2)), 5.6)
    # shields hung on the front rail and the top bar
    marks = [('tarcza_n', 'tarcza_b'), ('tarcza_z', 'zloto'), ('tarcza_b', 'tarcza_n'), ('rdza', 'tarcza_b')]
    for k in range(3):
        px = -W / 2 + 1.2 + k * 1.8
        m, mk = marks[(k + seed) % 4]
        if k == 1:
            shield_kite(P(px, -1.0, 2.5), yaw, m, mk, 0.18)
        else:
            shield_round(tuple(P(px, -1.25, 2.2)), 10, 0.95, m, True, yaw, 0.2, mk, front=True)


def helmet_pole(c, seed):
    """A trophy pole of captured helmets on short spikes (no heads)."""
    rr = random.Random(seed)
    x, y, z = c
    pole('drewno', (x, y, z), (x, y, z + 7.0), 0.24, 5, 0.2)
    for k in range(4):
        a = k * 1.7
        h = 2.4 + k * 1.3
        px, py = x + 0.95 * math.cos(a), y + 0.95 * math.sin(a)
        beam('zelazo', (x, y, z + h), (px, py, z + h + 0.4), 0.12)
        m = ('stal', 'zelazo', 'stal', 'rdza')[k]
        cyl(m, (px, py, z + h + 0.2), 0.55, 0.65, 8, 0.42)
        cyl(m, (px, py, z + h + 0.85), 0.42, 0.3, 8, 0.0)
        if k % 2 == 0:
            box(m, (px, py, z + h + 0.55), (1.45, 0.14, 0.14), (0, 0, a))     # brim / nasal
    cyl('kosc', (x, y, z + 7.0), 0.5, 0.5, 6, 0.2)
    for s_ in (-1, 1):
        b0 = Vector((x + s_ * 0.3, y, z + 7.3))
        tube('rog', [b0, b0 + Vector((s_ * 0.9, 0, 0.3)), b0 + Vector((s_ * 1.3, 0, 1.2)), b0 + Vector((s_ * 1.1, 0, 1.9))], [0.22, 0.18, 0.1, 0.0], 5)


def racks():
    global GROUP
    GROUP = 'trofea'
    weapon_rack((-10.0, -37.0, 0.0), math.radians(-15), 1)
    weapon_rack((10.0, -37.0, 0.0), math.radians(15), 2)
    weapon_rack((36.0, 0.0, 0.0), math.radians(-80), 3)
    helmet_pole((-6.5, -24.0, 0.0), 4)
    helmet_pole((7.5, 3.0, 0.0), 5)
    # captured shields leaned against the drum platform
    dx, dy = DRUMS
    shield_round((dx + 7.6, dy - 4.3, 1.0), 10, 1.0, 'tarcza_n', True, math.radians(-80), -0.3, 'tarcza_b')
    shield_round((dx + 7.4, dy + 4.1, 1.0), 10, 1.0, 'tarcza_z', True, math.radians(-95), -0.3, 'zloto')


# ---------------------------------------------------------------- props: bonfire, braziers, banners, ash, basalt
def bonfire(c):
    x, y, z = c
    rr = random.Random(3)
    for k in range(10):
        a = 2 * math.pi * k / 10
        rock('bazalt2' if k % 2 else 'kamien', (x + 2.4 * math.cos(a), y + 2.4 * math.sin(a), 0.25), (0.75, 0.6, 0.55), 500 + k, 8)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.2
        pole('wegiel' if k % 2 else 'pal2', (x + 1.9 * math.cos(a), y + 1.9 * math.sin(a), 0.1), (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), 2.2), 0.3, 5)
    flame((x, y, 0.1), 4.2, 1.6, 4)
    LIGHTS.append(((x, y, 3.2), 2200, 30, 'fire'))
    # spit with a roast (a whole cooked beast haunch, brown) and a cauldron on a tripod
    for sx in (-1, 1):
        beam('drewno', (x + sx * 3.0, y - 0.7, 0), (x + sx * 2.6, y, 3.6), 0.22)
        beam('drewno', (x + sx * 3.0, y + 0.7, 0), (x + sx * 2.6, y, 3.6), 0.22)
    beam('zelazo', (x - 3.2, y, 3.4), (x + 3.2, y, 3.4), 0.14)
    rock('skora_c', (x, y, 3.4), (1.3, 0.75, 0.7), 44, 10)
    # log benches around
    for k, a in enumerate((0.5, 2.0, 3.6, 5.0)):
        bx, by = x + 6.0 * math.cos(a), y + 6.0 * math.sin(a)
        d = Vector((-math.sin(a), math.cos(a), 0))
        pole('pal' if k % 2 else 'drewno', (bx - d.x * 2.0, by - d.y * 2.0, 0.55), (bx + d.x * 2.0, by + d.y * 2.0, 0.55), 0.55, 6)


def basalt_cluster(c, n, seed, hmax):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, 2.4)
        h = rr.uniform(0.35, 1.0) * hmax
        r = rr.uniform(0.9, 1.3)
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        cyl('bazalt' if k % 2 else 'bazalt2', (px, py, -0.6), r, h + 0.6, 6, r * 0.95, (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12), rr.uniform(0, 1)))
        if k % 2 == 0:
            cyl('popiol', (px, py, h - 0.1), r * 0.9, 0.18, 6, r * 0.5)


def props():
    global GROUP
    GROUP = 'rekwizyty'
    rr = random.Random(13)
    bonfire((0.0, -12.0, 0.0))
    gy = GATE_Y
    # braziers along the path and outside the gate
    for sx in (-1, 1):
        brazier((sx * 4.4, gy + 5.0, 0.0), 80 + sx, 1.0)
        brazier((sx * 10.8, gy - 5.2, 0.0), 90 + sx, 1.15)
        brazier((sx * 5.6, gy + 20.0, 0.0), 95 + sx, 1.0)
    # banners along the path inside the gate, and outside it
    banner((-5.0, gy + 12.6, 0.0), 11.0, 2.6, 5.2, 0.0, 101)
    banner((5.0, gy + 12.6, 0.0), 11.0, 2.6, 5.2, 0.0, 102)
    banner((-14.5, gy - 6.9, 0.0), 9.5, 2.2, 4.2, 0.0, 103)
    banner((14.5, gy - 6.9, 0.0), 9.5, 2.2, 4.2, 0.0, 104)
    # ash drifts banked against the palisade (inside and out) and around the yards
    for k in range(26):
        t = rr.uniform(0, 2 * math.pi)
        if math.sin(t) < -0.85:
            continue
        inside = k % 2
        sc = 0.86 if inside else 1.1
        x, y = A_ * sc * math.cos(t), B_ * sc * math.sin(t)
        rock('popiol', (x, y, -0.2), (rr.uniform(2.5, 4.5), rr.uniform(1.6, 2.6), rr.uniform(0.5, 1.1)), 800 + k, 8, flat=0.2,
             rz=math.atan2(B_ * math.cos(t), -A_ * math.sin(t)))
    # basalt columns and boulders outside the walls
    basalt_cluster((-60.0, -27.0, 0.0), 7, 1, 6.0)
    basalt_cluster((60.5, 6.0, 0.0), 6, 2, 7.5)
    basalt_cluster((-48.0, 42.0, 0.0), 5, 3, 5.0)
    basalt_cluster((36.0, -50.0, 0.0), 4, 4, 3.4)
    for k, (x, y, s) in enumerate(((-38, -50, 2.6), (49, -36, 2.0), (-61, 9, 2.4), (57, 34, 2.8), (0, 53, 2.2), (-27, 50, 1.8),
                                   (32, 49, 2.0), (12, -3, 1.0), (-9, 6, 0.9), (20, -6, 1.2), (-8, -40, 1.0))):
        rock('bazalt' if k % 2 else 'bazalt2', (x, y, s * 0.3), (s * 1.3, s, s * 0.9), 900 + k, 12)
    # hide rugs around the bonfire, a hide stretched on a drying frame, a stack of firewood by the forge
    for k, (x, y, a, m) in enumerate(((-4.6, -1.0, 0.5, 'skora3'), (4.2, -1.4, -0.4, 'skora_j'), (0.2, 2.2, 0.1, 'skora'))):
        R = Euler((0, 0, a)).to_matrix()
        face(m, [Vector((x, y, 0.06)) + R @ Vector(p) for p in ((-1.6, -1.0, 0), (1.5, -1.1, 0), (1.7, 0.9, 0), (0.2, 1.3, 0), (-1.5, 1.0, 0))])
    fx, fy = 17.5, -30.0
    for sx in (-1, 1):
        pole('drewno', (fx + sx * 2.0, fy, 0.0), (fx + sx * 2.0, fy + 0.4, 5.0), 0.18, 4)
    beam('drewno', (fx - 2.4, fy + 0.4, 4.7), (fx + 2.4, fy + 0.4, 4.7), 0.2)
    beam('drewno', (fx - 2.2, fy + 0.2, 1.0), (fx + 2.2, fy + 0.2, 1.0), 0.2)
    face('skora_j', [Vector((fx - 1.7, fy + 0.25, 1.3)), Vector((fx + 1.7, fy + 0.25, 1.3)), Vector((fx + 1.5, fy + 0.38, 4.4)), Vector((fx, fy + 0.4, 4.6)), Vector((fx - 1.5, fy + 0.38, 4.4))])
    face('skora_j', [Vector((fx + 1.7, fy + 0.3, 1.3)), Vector((fx - 1.7, fy + 0.3, 1.3)), Vector((fx - 1.5, fy + 0.43, 4.4)), Vector((fx, fy + 0.45, 4.6)), Vector((fx + 1.5, fy + 0.43, 4.4))])
    for j in range(3):
        beam('lina', (fx - 1.7 + j * 1.7, fy + 0.25, 1.3 if j != 1 else 1.3), (fx - 2.0 + j * 2.0, fy + 0.2, 1.0), 0.06)
    # crates and barrels of loot near the gate
    for k, (x, y) in enumerate(((16.0, -38.5), (17.8, -37.0), (36.5, -5.5), (-9.5, 33.5))):
        boxr('deski', x - 0.8, x + 0.8, y - 0.8, y + 0.8, 0.0, 1.5)
        boxr('zelazo', x - 0.85, x + 0.85, y - 0.1, y + 0.1, 0.0, 1.55)
    for k, (x, y) in enumerate(((18.2, -35.0), (38.0, -3.4), (-9.0, -29.0), (-11.2, 33.0))):
        cyl('drewno', (x, y, 0.0), 0.7, 2.0, 8, 0.7)
        cyl('zelazo', (x, y, 0.4), 0.74, 0.2, 8, 0.74)
        cyl('zelazo', (x, y, 1.5), 0.74, 0.2, 8, 0.74)


# ---------------------------------------------------------------- render-only context
CTXBM = {}


def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    boxr('c_ash', -900, 900, -900, 900, -1.0, -0.02)
    # trodden camp floor and the road in
    for k in range(14):
        a = 2 * math.pi * k / 14
        pass
    hull('c_road', [(A_ * 0.93 * math.cos(2 * math.pi * k / 24), B_ * 0.93 * math.sin(2 * math.pi * k / 24), z)
                    for k in range(24) for z in (-0.02, 0.0)])
    gy = GATE_Y
    hull('c_ashhi', [(-5.5, gy, 0.0), (5.5, gy, 0.0), (-6.5, -400, 0.01), (6.5, -400, 0.01), (-5.5, gy, -0.05), (6.5, -400, -0.05)])
    # cracks in the ash: dark lines, some glowing deep orange
    for k in range(120):
        x = rr.uniform(-160, 160)
        y = rr.uniform(-200, 120)
        if abs(x) < 62 and abs(y) < 54:
            continue
        p = Vector((x, y, 0.02))
        for j in range(rr.randint(2, 4)):
            a = rr.uniform(0, 6.28)
            q = p + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(3, 9)
            beam('c_lava' if (k % 5 == 0 and abs(x) > 20) else 'c_crack', p, q, 0.05, rr.uniform(0.14, 0.3))
            p = q
    # dead burnt trees
    for k in range(40):
        x = rr.uniform(-170, 170)
        y = rr.uniform(-220, 160)
        if abs(x) < 72 and abs(y) < 64 or abs(x) < 16 or (x > 10 and y < -50 and x < 90 and y > -130):
            continue
        h = rr.uniform(6, 13)
        base = Vector((x, y, -0.3))
        top = base + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), h))
        beam('c_dead', base, top, 0.9, 0.9)
        for j in range(rr.randint(2, 3)):
            p = base.lerp(top, rr.uniform(0.45, 0.85))
            a = rr.uniform(0, 6.28)
            beam('c_dead', p, p + Vector((math.cos(a) * 3, math.sin(a) * 3, rr.uniform(1.5, 3))), 0.4)
    # scattered boulders on the plain
    for k in range(40):
        x = rr.uniform(-200, 200)
        y = rr.uniform(-240, 200)
        if abs(x) < 68 and abs(y) < 60 or abs(x) < 12 and y < 0:
            continue
        s = rr.uniform(1.0, 4.0)
        rock('c_rock', (x, y, s * 0.2), (s * 1.3, s, s * 0.8), 4000 + k, 10)
    # far ridges and the volcano behind the camp (+Y)
    for k in range(10):
        x = -700 + k * 150 + rr.uniform(-30, 30)
        rock('c_far' if k % 2 else 'c_far2', (x * 2.0, 1500 + rr.uniform(-100, 100), 0), (rr.uniform(260, 360), 180, rr.uniform(140, 300)), 2100 + k, 16, flat=0.05)
    for k in range(6):
        x = -600 + k * 240
        rock('c_far2', (x, -900, 0), (rr.uniform(150, 200), 90, rr.uniform(60, 110)), 2200 + k, 16, flat=0.05)
    vx, vy, k_ = 700.0, 1500.0, 1.9
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        pts.append((vx + k_ * 260 * math.cos(a) * rr.uniform(0.9, 1.1), vy + k_ * 200 * math.sin(a), -5))
        pts.append((vx + k_ * 120 * math.cos(a) * rr.uniform(0.8, 1.1), vy + k_ * 95 * math.sin(a), k_ * rr.uniform(70, 110)))
        pts.append((vx + k_ * 44 * math.cos(a), vy + k_ * 36 * math.sin(a), k_ * rr.uniform(165, 185)))
    hull('c_volc', pts)
    cyl('c_lava', (vx, vy, k_ * 168), k_ * 34, 3, 12, k_ * 34)
    smoke_puffs()
    # pale ash patches on the plain and inside the camp
    for k in range(60):
        x = rr.uniform(-150, 150)
        y = rr.uniform(-200, 120)
        r_ = rr.uniform(2.5, 6)
        if abs(x) < 68 and abs(y) < 60:
            continue
        rock('c_ashhi', (x, y, -0.25), (r_ * 1.6, r_, 0.4), 5000 + k, 14, flat=0.0)
    # the 5-stud figure inside the gate (shot 3), looking into the yard
    fx, fy = 8.8, -17.5
    z0 = 0.0
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, z0, z0 + 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, z0, z0 + 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, z0 + 2.2, z0 + 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, z0 + 2.0, z0 + 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, z0 + 2.0, z0 + 3.9)
    box('c_man', (fx, fy, z0 + 4.5), (0.8, 0.8, 1.0))
    # and one on the road before the gate (scale in shot 1)
    fx, fy = -3.0, -62.0
    boxr('c_man', fx - 0.55, fx + 0.55, fy - 0.3, fy + 0.3, z0, z0 + 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, z0 + 2.2, z0 + 4.0)
    box('c_man', (fx, fy, z0 + 4.5), (0.8, 0.8, 1.0))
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
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for key, b in sorted(store.items()):
        mname = key.split(':')[-1]
        name = prefix + key.replace(':', '_')
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, pal[mname]))
        ob = bpy.data.objects.new(name, me)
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
    stops = [(0.0, '#D8956C'), (0.05, '#B08C98'), (0.16, '#5A6694'), (0.4, '#2E3A68'), (1.0, '#161D38')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.6


def tweak_materials():
    for nm, st in (('c_lava', 2.4),):
        mm = bpy.data.materials.get(nm)
        if mm:
            pp = mm.node_tree.nodes.get('Principled BSDF')
            pp.inputs['Emission Color'].default_value = (*lin(CTX[nm]), 1)
            pp.inputs['Emission Strength'].default_value = st
    # render only: embers glow from inside (AgX turns lit orange white)
    for nm, st in (('zar', 3.2), ('goraco', 3.0)):
        fm = bpy.data.materials.get(nm)
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.01, 0.0, 1)
        pn.inputs['Emission Strength'].default_value = st
    fm = bpy.data.materials.get('ogien')
    fm.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value = 2.4
    fm.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value = (*lin('#FF9A3A'), 1)


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exp', '0.35'))
    setup_world()
    tweak_materials()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.0
    sun.data.color = (1.0, 0.64, 0.44)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-145)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.8
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(45), 0, math.radians(20)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad, kind) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = {'lamp': (1.0, 0.66, 0.34), 'fire': (1.0, 0.52, 0.22), 'forge': (1.0, 0.42, 0.14)}[kind]
        L.shadow_soft_size = 0.8
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        # (1) approach along the road to the gate, a little above eye height
        ((-12.0, -92.0, 10.0), (1.0, -40.0, 12.0), 28),
        # (2) 3/4 overview from the front-right, game camera ~35 deg
        ((70.0, -92.0, 54.0), (-3.0, -3.0, 0.0), 36),
        # (3) player height at the forge, behind the figure
        ((13.5, -26.0, 6.4), (-12.0, 3.0, 3.5), 21),
        # (4) debug: straight down (layout check, not part of the montage)
        ((0.0, -0.5, 260.0), (0.0, 0.0, 0.0), 50),
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_raw_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palisade()
    yurts()
    chief_tent()
    drum_platform()
    forge()
    racks()
    arena()
    props()
    sc = bpy.context.scene
    model = bpy.data.collections.new('oboz_orkow')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'oboz_', PAL, model)
    n = tris(objs)
    co = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(c[i] for c in co), 1) for i in range(3)],
          [round(max(c[i] for c in co), 1) for i in range(3)])
    per = {}
    for o in objs:
        g = o.name.split('_')[1]
        per[g] = per.get(g, 0) + tris([o])
    print('PER_GROUP', per)
    print('TOP', sorted(((tris([o]), o.name) for o in objs), reverse=True)[:18])
    print('LIGHTS', len(LIGHTS))
    for o in objs:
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
        for o in build_objects(CTXBM, 'ctx_', CTX, ctxc):
            if o.name in ('ctx_c_smoke2', 'ctx_c_steam'):
                for p in o.data.polygons:
                    p.use_smooth = True
        for nm, a in (('c_smoke2', 0.4), ('c_steam', 0.65)):
            nt = bpy.data.materials[nm].node_tree
            pb = nt.nodes.get('Principled BSDF')
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            mix = nt.nodes.new('ShaderNodeMixShader')
            mix.inputs[0].default_value = a
            nt.links.new(pb.outputs[0], mix.inputs[1])
            nt.links.new(tr.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], nt.nodes.get('Material Output').inputs['Surface'])
        render_all()


main()
