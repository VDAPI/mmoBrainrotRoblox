"""Azgor's Furnace v2 (bossy.sala-azgor): the heart of a dwarven colossus forge.

North: the Maw, a 60-stud face of a dwarven smith cut in basalt and bronze; lava pours out of its mouth into the moat.
On the +12 ledges four chained dwarven smiths haul the Chains (Kajdany) that once held Azgor; two pillars still stand,
the third is snapped. Bellows, gears, pipes, hearths and basalt columns give the wall its rhythm; iron ribs carry the dome.

Units: 1 = 1 stud. Origin = the fight's centre, game (0, 0, -10). Blender (x, y, z) -> game (x, z, -y - 10); -Y = south.
Modules are built once with their front towards local -Y and placed by PLACE (bearing in degrees from +X, CCW).

    python3 build.py [--ver v2] [--no-render] [--shots 1234] [--scale 100] [--samples 28] [--threads 2]
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector, noise

argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v2a')
PREFIX = 'azgor_'

# name: hex, roughness, metallic, emission, Roblox material
PAL = {      # cool basalt everywhere; orange belongs to the Maw, the moat and the hearths
    'bazalt': ('#212329', .92, 0, 0, 'Basalt'), 'bazalt2': ('#2E313A', .9, 0, 0, 'Basalt'),
    'bazalt3': ('#41444C', .88, 0, 0, 'Basalt'), 'twarz': ('#5D5F64', .86, 0, 0, 'Slate'),
    'twarz2': ('#47494E', .88, 0, 0, 'Slate'), 'kolos': ('#64676D', .88, 0, 0, 'Slate'),
    'kolos2': ('#50535A', .9, 0, 0, 'Slate'), 'czern': ('#08090C', 1, 0, 0, 'Slate'),
    'braz': ('#86643C', .5, .5, 0, 'Metal'), 'braz2': ('#574632', .55, .45, 0, 'Metal'),
    'zelazo': ('#2B2D34', .6, .4, 0, 'CorrodedMetal'), 'zelazo2': ('#41454F', .55, .4, 0, 'CorrodedMetal'),
    'skora': ('#4A372C', .8, 0, 0, 'Fabric'), 'drewno': ('#372B24', .9, 0, 0, 'Wood'),
    'skorupa': ('#15141A', .95, 0, 0, 'Basalt'),
    'inkrust': ('#25272C', .85, 0, 0, 'Slate'), 'inkrust2': ('#303137', .8, 0, 0, 'Slate'),
    'lawa': ('#FF6A14', 1, 0, 1.0, 'Neon'), 'zar': ('#B8370A', 1, 0, .8, 'Neon'), 'zar2': ('#E85A14', 1, 0, .8, 'Neon'), 'oczy': ('#FF7A1E', 1, 0, 1.15, 'Neon'),
    'runa': ('#3F78A8', 1, 0, .75, 'Neon'),
}
# at most 4 materials on anything placed many times (every material is one part in Roblox)
JOIN = {
    'kolos': {'bazalt3': 'kolos2', 'czern': 'zelazo', 'zelazo2': 'zelazo', 'braz': 'braz2', 'skora2': 'zelazo', 'drewno': 'zelazo', 'runa': 'zelazo'},
    'bazalt_slupy': {'bazalt3': 'bazalt2'}, 'kolo_zebate': {'braz': 'zelazo2', 'braz2': 'zelazo'},
    'kraweznik': {'bazalt3': 'bazalt2'}, 'luk': {'zelazo2': 'zelazo', 'braz2': 'zelazo'}, 'zebro': {'bazalt3': 'bazalt2'},
    'oblicowanie': {'braz2': 'bazalt3'},
    'miech': {'skora2': 'skora', 'braz': 'zelazo2', 'zelazo': 'zelazo2', 'braz2': 'zelazo2'},
    'piec': {'zar': 'zar2', 'kolos2': 'bazalt3', 'braz2': 'bazalt2'},
    'slup_kajdan': {'bazalt3': 'bazalt2', 'zelazo': 'zelazo2', 'braz2': 'zelazo2'},
    'slup_kajdan_zlamany': {'bazalt3': 'bazalt2', 'braz2': 'bazalt2'},
    'slup_zaru': {'braz': 'braz2', 'bazalt3': 'bazalt2'},
}

BM = {}
G = None


def store(m):
    return BM.setdefault(G, {}).setdefault(m, bmesh.new())


def merge(src, m):
    b = store(JOIN.get(G, {}).get(m, m))
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        b.faces.new([mp[v] for v in f.verts])
    src.free()


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4()


def cbox(m, x0, x1, y0, y1, z0, z1, c=0.0, M=None, top=None):
    """Box with chamfered vertical edges (c); top = (sx, sy) scales the top (batter)."""
    tx, ty = top or (1, 1)
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    base = [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c),
            (-hx, -hy + c)] if c else [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    hull(m, [(cx + x, cy + y, z0) for x, y in base] + [(cx + x * tx, cy + y * ty, z1) for x, y in base], M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0), ph=.5):
    r2 = r if r2 is None else r2
    a = [2 * math.pi * (i + ph) / n for i in range(n)]
    hull(m, [(r * math.cos(t), r * math.sin(t), 0) for t in a] + [(r2 * math.cos(t), r2 * math.sin(t), h) for t in a],
         mtx(c, rot))


def limb(m, a, b, r1, r2, n=6):
    a, b = Vector(a), Vector(b)
    M = Matrix.Translation(a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    an = [2 * math.pi * (i + .5) / n for i in range(n)]
    hull(m, [(r1 * math.cos(t), r1 * math.sin(t), 0) for t in an] +
         [(r2 * math.cos(t), r2 * math.sin(t), (b - a).length) for t in an], M)


def tube(m, pts, rad, n=6, flat=1.0, closed=False, up=(0, 0, 1), ph=.5):
    """Loft along a polyline. rad: number or one per point; flat squashes the section along `up`."""
    pts = [Vector(p) for p in pts]
    N = len(pts)
    rad = [rad] * N if isinstance(rad, (int, float)) else rad
    b = bmesh.new()
    rings = []
    w = None
    for i, p in enumerate(pts):
        if closed:
            t = pts[(i + 1) % N] - pts[i - 1]
        else:
            t = pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]
        t.normalize()
        u = Vector(up) if i == 0 else w                 # parallel transport: no twist on steep bends
        if abs(t.dot(u)) > .97:
            u = Vector((0, 1, 0))
        s = t.cross(u).normalized()
        w = s.cross(t).normalized()
        rings.append([b.verts.new(p + s * math.cos(a) * rad[i] + w * math.sin(a) * rad[i] * flat)
                      for a in (2 * math.pi * (k + ph) / n for k in range(n))])
    for i in range(N if closed else N - 1):
        A, B = rings[i], rings[(i + 1) % N]
        for k in range(n):
            b.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    if not closed:
        b.faces.new(rings[0])
        b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def link(m, M, L=4.2, W=2.7, r=.42):
    """One chain link along local X, lying in local XY."""
    hl, hw, c = L / 2, W / 2, W * .3
    pts = [(-hl + c, -hw, 0), (hl - c, -hw, 0), (hl, -hw + c, 0), (hl, hw - c, 0), (hl - c, hw, 0), (-hl + c, hw, 0),
           (-hl, hw - c, 0), (-hl, -hw + c, 0)]
    tube(m, [M @ Vector(p) for p in pts], r, 4, closed=True, up=M.to_3x3() @ Vector((0, 0, 1)))


def chain(pts, m='zelazo2', L=4.2, rune=()):
    """Links along a polyline, alternately turned by 90 degrees; `rune` = link numbers with a dim blue rune."""
    pts = [Vector(p) for p in pts]
    step = L - 1.35
    seg, acc = 0, 0.0
    lens = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    n = int(sum(lens) / step)
    for k in range(n + 1):
        s = k * step
        i = 0
        while i < len(lens) - 1 and s > lens[i]:
            s -= lens[i]
            i += 1
        d = (pts[i + 1] - pts[i]).normalized()
        p = pts[i] + d * s
        M = Matrix.Translation(p) @ d.to_track_quat('X', 'Z').to_matrix().to_4x4() @ \
            Matrix.Rotation(math.pi / 2 * (k % 2) + .25, 4, 'X')
        link(m, M, L)
        if k in rune:
            for sy in (-1, 1):
                hull('runa', [(x, sy * 1.35 + y, z) for x in (-.8, .8) for y in (-.5, .5) for z in (-.34, .34)], M)


# ============================================================================================= the Maw (world coords)
FY = 118.0  # the plane of the wall; d = depth towards the player
SX, SD, SZ = 1.24, 1.12, 1.06  # the face is sculpted small and stretched
LIFT = 7.0  # the whole face stands this much higher: the mouth burns over the shoulders of a boss at the centre


def F(p, s=1):
    return (s * p[0] * SX, FY - p[1] * SD, p[2] * SZ + LIFT)


def F2(x, d, z):
    """As F, but z in the hall (for what lies on the moat)."""
    return (x * SX, FY - d * SD, z)


def fh(m, pts, both=True, mid=False):
    """Face hull in (x, d, z); both = a mirrored copy on the other side, mid = one hull with its mirror image."""
    if mid:
        hull(m, [F(p) for p in pts] + [F(p, -1) for p in pts])
        return
    hull(m, [F(p) for p in pts])
    if both:
        hull(m, [F(p, -1) for p in pts])


def lock(m, pts, rad, n=4, ph=0.0, sides=(1, -1)):
    """A chiselled strand: a diamond section with a sharp ridge towards the player."""
    for s in sides:
        tube(m, [F(p, s) for p in pts], [q * 1.18 for q in rad], n, 1.0, ph=ph)


def plait(x, z0, z1, w, d, m=('twarz', 'twarz2'), clasp=None):
    """A braid of overlapping wedges from z0 down to z1, tapering, its spine at depth d."""
    n = max(3, round((z0 - z1) / (w * 1.25)))
    h = (z0 - z1) / (n + .6)
    for k in range(n * 2):
        s = 1 if k % 2 else -1
        z = z0 - h * k / 2
        q = w * (1 - .5 * (k / (2 * n)) ** 1.4)
        dd = d + .5 * math.sin(k * .5)
        fh(m[k % 2], [(x + s * q, dd - q * .5, z + h * .25), (x + s * q * .9, dd - q * .4, z - h * .3), (x - s * q * .2, dd, z - h * .85),
                      (x - s * q * .45, dd - q * .5, z - h * .7), (x + s * q * .6, dd + q * .5, z + h * .3),
                      (x + s * q * .55, dd + q * .55, z - h * .15), (x - s * q * .1, dd + q * .55, z - h * .6), (x + s * q * .1, dd - q, z + h * .5)], both=False)
    q = w * .5
    zt = z0 - h * (n - .1)
    fh(m[0], [(x - q, d, zt), (x + q, d, zt), (x, d + q, zt), (x, d - q, zt), (x - q * 1.1, d, zt - h * .5), (x + q * 1.1, d, zt - h * .5),
              (x, d + q * 1.1, zt - h * .5), (x + .2, d, z1 - h * .5)], both=False)
    if clasp:
        zc = z0 + (z1 - z0) * clasp
        r = w * 1.02
        tube('braz', [F((x, d + .1, zc + .95)), F((x, d + .1, zc - .95))], [r * 1.24, r * 1.16], 8)


def maw():
    global G
    rr = random.Random(11)
    # ---- face: a cliff with a face broken out of it. Everything important sits deep under something heavy.
    G = 'paszcza_twarz'
    fh('bazalt', [(29, -4, 6), (29, 1, 8), (27, 3, 48), (27, -4, 50), (22, 4, 46)], mid=True)
    # brow: two broken slabs hanging far over the eyes, inner ends driven down into the nose
    fh('twarz', [(.9, 21.5, 34.8), (1.0, 20.6, 39.8), (1, 9, 41), (9, 21.4, 37.4), (9.5, 20, 42.6), (17, 17.6, 40), (17.4, 16.4, 45.4),
                 (18.4, 6, 40), (18, 5, 46)])
    fh('twarz2', [(17.6, 16, 39.2), (17.8, 14.8, 45), (26.6, 9.6, 43), (26.8, 8, 48.6), (27.4, 2, 42), (18, 4, 40)])
    fh('bazalt3', [(0, 17.6, 40), (2.4, 17, 39), (3.4, 15.6, 47), (0, 16, 47), (2, 8, 40)], mid=True)
    for x, z0, z1 in ((.0, 39.5, 45), (2.1, 41, 46.5)):                                # frown folds between the brows
        fh('twarz2', [(x - .55, 18.2, z0), (x + .55, 18.2, z0), (x, 20.6, z0 + 1.4), (x - .8, 15.6, z1), (x + .8, 15.6, z1), (x, 17.6, z1)],
           both=x > 0)
    # sockets: black pits; the eye is a thin slit of embers at the bottom of the pit
    fh('czern', [(3.2, 5.6, 29), (3.2, 5.8, 40), (21, 3.8, 32), (21, 4, 43), (12, 5, 29)])
    fh('oczy', [(6.2, 8.7, 33.9), (6.0, 8.5, 34.9), (11.2, 8.7, 34.7), (11.4, 8.3, 36.8), (16.6, 6.6, 37.7), (16.6, 6.4, 38.4), (11, 4.6, 36)])
    fh('twarz2', [(3.4, 15.6, 30.2), (4.4, 14, 32.4), (12, 13.6, 33), (19.6, 9.6, 36), (22, 5, 34.5), (19, 10, 32), (11, 13.6, 30), (8, 5, 31)])
    # cheekbones: sharp shelves, hollow below
    fh('twarz', [(6.6, 17, 29.4), (13, 17.6, 31.4), (22, 12.6, 34.6), (27.4, 5, 36.4), (28, 3, 30.5), (22.6, 12.4, 29.4), (14, 16.2, 27.4),
                 (8, 14, 27)])
    fh('bazalt3', [(17, 9, 28), (27.4, 3, 31), (27.6, 3, 6), (24, 7.4, 6), (17.6, 9.4, 6), (19, 3, 18)])
    fh('twarz2', [(23.4, 9.6, 26), (27.8, 4.6, 27), (28.4, 3, 9), (25.6, 9.4, 7), (23.6, 10.6, 14), (25, 3, 16)])
    # nose: a broken wedge with a sharp ridge
    fh('twarz', [(.9, 22.6, 37), (3, 14, 38.4), (1.1, 26.6, 30.6), (1.2, 27.2, 28.2), (3.4, 23.2, 25), (5.4, 15, 26.6), (4.4, 14, 32)], mid=True)
    fh('twarz2', [(2.8, 24, 29.2), (7.6, 20.2, 29), (9.6, 17, 26), (6.4, 21.4, 25.2), (3, 23.6, 25.4), (4, 14.6, 31)])
    fh('czern', [(3.4, 23.5, 25.6), (6.6, 20.9, 25.7), (3.6, 21, 24.7), (6.4, 19, 24.9)])
    # mouth: a furnace. Black throat, a bed of coals deep inside, fangs of the torn grate in front of the fire
    fh('czern', [(17, 5.4, 5), (17, 5.4, 25), (17, 1, 5), (17, 1, 25)], mid=True)
    for s, q in ((1, ((0, 7), (15.6, 7), (15, 13.2), (12.4, 17), (9.6, 15.2), (6, 19.6), (2.6, 17), (0, 18.4))),
                 (-1, ((0, 7), (15.6, 7), (15.2, 15), (12, 13.6), (9, 18.4), (5, 16.2), (2, 20), (0, 18.4)))):
        for (xa, za), (xb, zb) in zip(q[1:], q[2:]):                                     # ragged sheet of fire
            fh('zar', [(s * x, d, z) for x, z in ((xa, za), (xb, zb), (xa, 7), (xb, 7)) for d in (5, 5.8)], both=False)
        for (xa, za), (xb, zb) in zip(q[1:], q[2:]):
            xa, xb = xa * .74, xb * .74
            fh('lawa', [(s * x, d, z) for x, z in ((xa, 7 + (za - 7) * .62), (xb, 7 + (zb - 7) * .62), (xa, 7), (xb, 7)) for d in (5, 6.3)], both=False)
    fh('zar', [(15, 15, 6), (15, 15, 7.4), (15, 5, 6), (13, 5, 9.6)], mid=True)              # the bed
    for k in range(13):                                                                     # coals
        x, dd, s = rr.uniform(-13.5, 13.5), rr.uniform(6.4, 14), rr.uniform(1.1, 2.2)
        z = 7.6 + (15 - dd) * .2
        fh('skorupa', [(x + rr.uniform(-s, s), dd + rr.uniform(-s, s), z + rr.uniform(-.5, 1) * s) for _ in range(9)], both=False)
    fh('zelazo2', [(16.4, 15, 22.4), (16, 13.4, 25.4), (9, 18.4, 23.2), (9, 14.6, 26), (16, 9, 23), (4, 19, 23.6)], mid=True)   # the grate's rail
    for x, zt, bx, bd, r in ((-14.2, 13.4, .5, .4, 1.15), (-10.7, 10.2, .1, .2, 1.4), (-6.9, 14.8, -.5, .5, 1.25), (-2.9, 11.6, .1, .2, 1.4),
                             (1.2, 15.6, .3, 1.2, 1.25), (5.0, 9.8, 0, .1, 1.45), (9.2, 13.8, .7, 1.4, 1.3), (13.2, 11.2, -.3, .2, 1.25)):
        d = 17.4 - abs(x) * .2                                                              # fangs: snapped bars, hammered to points
        zm = zt + 4.6
        limb('zelazo', F((x, d, 24.4)), F((x + bx * .4, d + bd * .5, zm)), r * 1.3, r * 1.15, 4)
        limb('zelazo2', F((x + bx * .4, d + bd * .5, zm)), F((x + bx, d + bd, zt)), r * 1.32, .08, 4)
    fh('zelazo', [(17.4, 9, 6), (17.6, 13.4, 8.8), (16.6, 14, 24), (19, 8, 25), (19, 7, 8), (15.8, 11, 23)])         # jaw posts
    fh('zelazo2', [(18.4, 15.4, 7.6), (18, 16.4, 3.6), (9, 20, 7.8), (9, 20.8, 3.4), (0, 20.8, 7.8), (0, 21.6, 3.2), (18, 9, 4), (0, 15, 8.4)], mid=True)   # the hearth sill
    for x, w, h, lean in ((-14.4, 1.7, 6.8, .9), (-11.9, 1.1, 3.4, .3), (-7.6, 1.5, 3.2, -.5), (-5.6, 1.4, 6.6, .5), (.6, 1.9, 4.2, -.7), (6.2, 1.7, 7.6, -.4), (12.2, 1.5, 3.6, .2),
                          (14.8, 1.8, 6.0, -.9)):
        d = 17.6 - abs(x) * .17                                                             # the lower jaw: shards of basalt
        fh('bazalt3', [(x - w, d + 1.2, 6.4), (x + w, d + 1, 6.4), (x - w * .9, d - 1.8, 6.4), (x + w * .9, d - 1.8, 6.4),
                       (x - w * .8, d + .9, 6.4 + h * .45), (x + w * .75, d + .7, 6.4 + h * .3), (x + lean, d, 6.4 + h), (x + lean - .5, d - 1, 6.4 + h * .9)],
           both=False)

    # ---- moustache and beard: one mass of stone hair, five thick plaits of different length, two clasps
    G = 'paszcza_broda'
    fh('twarz2', [(0, 16.6, 6), (0, 17.6, -2), (14, 14.6, 6), (24, 9, 9), (25, 10, 3), (20.6, 13.4, -2), (11, 16.2, -9), (0, 17.4, -13), (11, 6, -13),
                  (22, 3, -13), (24, 2, 8)], mid=True)
    fh('bazalt', [(30, 2, 9), (30, -2, -13), (26, 9, -13), (26, 8, -2), (14, 11, -13), (12, 8, 6)])
    lock('twarz', [(.7, 22, 25.2), (5, 22.4, 26.2), (10.6, 20.8, 23.6), (15.2, 18.8, 18.4), (17.6, 17.8, 12.4), (18, 18.4, 7)], [1.1, 2.2, 2.5, 2.3, 1.7, .15])
    lock('twarz2', [(5.4, 21.4, 27.6), (12, 19.6, 26.2), (17.6, 16.9, 20.6), (20.8, 16, 12.6), (21.6, 16.8, 4.6), (20.4, 17.8, -3)],
         [.8, 2.2, 2.8, 2.8, 2.2, .15])
    lock('twarz', [(10, 18.4, 28.6), (16.6, 16.4, 27), (22, 13.4, 20.4), (24.8, 12.4, 12), (27.4, 12.4, 5)], [.5, 1.8, 2.4, 2.1, .15])
    # five thick plaits; between them three gaps for the lava
    for x, z1, w, d, c in ((-16.6, -6.4, 3.7, 17.2, None), (-8.6, -10.6, 3.9, 19, .6), (.2, -13.6, 4.2, 19.8, None), (8.8, -8.2, 3.9, 19, None),
                           (16.8, -10.8, 3.7, 17.2, .5)):
        plait(x, 3.6, z1, w, d, clasp=c)

    # ---- helm: an iron band that frowns too, a blade over the nose, a crown of broken stacks
    G = 'paszcza_helm'
    fh('zelazo', [(0, 19, 43.6), (0, 17.8, 49.6), (15, 15.8, 47.4), (15, 14, 53), (0, 4, 44), (15, 3, 47), (15, 2, 53), (0, 3, 50)])
    fh('zelazo', [(15, 15.8, 47.4), (15, 14, 53), (27.6, 7.6, 50), (27.2, 6, 55), (28.6, -4, 49), (28.6, -4, 55), (15, 2, 47)])
    for a, b in (((0, 19.4, 43.8), (15, 16.2, 47.6)), ((15, 16.2, 47.6), (27.8, 7.9, 50.2))):          # worn bronze hem
        fh('braz2', [(p[0], p[1] + dd, p[2] + z) for p in (a, b) for dd, z in ((0, -.5), (0, .9), (-1.6, -.5), (-1.6, .9))])
    for x, d, z in ((5, 17.6, 48.4), (12.4, 15.6, 50.6), (20, 11.8, 52), (25.4, 8.4, 53)):
        for s in (1, -1):
            cyl('braz2', F((x, d - .8, z), s), 1.0, 1.5, 6, .5, (math.pi / 2, 0, 0))
    fh('bazalt3', [(0, 14, 49), (14, 11, 52), (25, 4, 54), (26, -4, 54), (19, -4, 56), (11, 5, 56.8), (0, 7, 57.6), (0, -4, 58)], mid=True)
    fh('braz2', [(1.5, 21, 44), (2.4, 19, 50), (1.4, 9, 59.6), (1.4, -3, 60), (2.6, 9, 50), (0, 23.8, 37.4), (0, 21, 37.4)], mid=True)
    for x in (9.4, 18):
        fh('zelazo', [(x - .9, 13.8 - x * .1, 51), (x + .9, 13.4 - x * .1, 51.6), (x - 2.0, 7 - x * .1, 57.2), (x - .6, 6.6 - x * .1, 56.8),
                      (x - 1, 3, 53), (x - 2, 0, 57.4)])
    fh('bazalt3', [(25, 7.6, 49), (30.4, 3, 49), (31.6, -4, 48), (32, -4, 14), (30, 5.4, 11), (25.4, 9, 20), (24.6, 9, 42)])
    fh('zelazo', [(24.8, 10, 42), (25.6, 10.4, 22), (28.6, 8, 11), (28.4, 8, 42), (26.4, 6, 14), (30.6, 4, 30)])
    for s in (1, -1):                                                                       # drive wheels with axle and bearing
        rot = (math.pi / 2, 0, s * .32)
        c = F((31.4, 10.4, 34), s)
        gear_at(Vector(c), 7.2, 2.4, 12, rot, m='zelazo', m2='zelazo2', hubm='braz2')
        cyl('zelazo2', c, 1.7, 13, 8, None, (-math.pi / 2, 0, s * .32))
        hull('zelazo', [(c[0] + x, c[1] + y, c[2] + z) for x, z in ((-2.6, -2.6), (2.6, -2.6), (-2.6, 2.6), (2.6, 2.6)) for y in (1.4, 13)])
    for x, dx, h, r in ((-7.4, -.6, 63.4, 2.9), (-15.6, -2.4, 60.4, 3.3), (-23.4, -4.6, 61.4, 2.7), (7.6, .8, 60, 2.9), (15.6, 2.0, 62.6, 3.3),
                        (23.6, 4.6, 56.6, 2.7)):                                            # stacks: leaning out, their tops torn
        a = [2 * math.pi * (i + .5) / 7 for i in range(7)]
        z0 = 48
        top = [h - 1.2 + rr.uniform(-1.6, 1.0) for _ in a]
        fh('bazalt2', [(x + r * .95 * math.cos(t), 1.5 + r * .95 * math.sin(t), z0) for t in a] +
           [(x + dx + r * .8 * math.cos(t), 1.5 + r * .8 * math.sin(t), z) for t, z in zip(a, top)], both=False)
        f = (h - 5 - z0) / (h - z0)
        fh('zelazo', [(x + dx * f + r * q * math.cos(t), 1.5 + r * q * math.sin(t), h - 5 + z) for t in a for q, z in ((1.08, 0), (1.04, 1.5))], both=False)

    # ---- lava: three streams between the plaits, two fifths of them under black crust
    G = 'paszcza_lawa'
    PR = [(10.5, 8.7), (15.6, 9.1), (21.1, 8.5), (21.9, 4.0), (20.4, 0.4), (19.8, -4.6), (19.6, -8.4)]
    for x0, dx, w in ((-12.9, 0, .8), (-4.1, 0, 1.1), (4.6, 0, 1.0)):
        off = -abs(x0) * .13
        q = []
        for i, (d, z) in enumerate(PR):
            q.append((x0 + dx * i / 6 + rr.uniform(-.22, .22), d + off, z, w * (1.25 if i < 2 else 1) * rr.uniform(.72, 1.15) * (1 if i < 6 else 1.7)))
        for a, b in zip(q, q[1:]):
            fh('lawa', [(p[0] + s * p[3], p[1] - .7, p[2] - .2) for p in (a, b) for s in (-1, 1)] +
               [(p[0] + s * p[3] * .45, p[1] + .25, p[2] + .1) for p in (a, b) for s in (-1, 1)], both=False)
        for k in range(8):                                                                  # crust plates: along the edges and right across
            t = 1.3 + 4.5 * (k + rr.uniform(-.25, .25)) / 7.6
            i = min(5, int(t))
            u = t - i
            x, d, z, ww = [q[i][j] + (q[i + 1][j] - q[i][j]) * u for j in range(4)]
            side = (-1, 1, 0)[k % 3]
            L = rr.uniform(.8, 1.35)
            cw = ww * (1.05 if side == 0 else .62)
            cx = x + side * ww * .62
            fh('skorupa', [(cx + cw * a, d + dd, z + L * b) for a, b in ((-1, -.3), (-.5, 1), (.6, .8), (1, -.1), (.2, -1)) for dd in (-.4, .62)], both=False)
    ring = [(15 * math.cos(a), 25.4 + 5 * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(12))]
    hull('lawa', [F2(x, d, z) for x, d in ring for z in (-1.35, -1.05)])                    # the pool where they land
    for k in range(13):
        a = 2 * math.pi * (k + rr.uniform(-.3, .3)) / 13
        q = rr.uniform(.45, 1.05)
        x, d, s = 14 * q * math.cos(a), 25.4 + 5.4 * q * math.sin(a), rr.uniform(1.0, 2.1)
        hull('skorupa', [F2(x + math.cos(t) * s, d + math.sin(t) * s * .8, z) for t in (.2, 1.4, 2.7, 3.9, 5.2) for z in (-1.4, -.75)])


def gear_at(c, r, th, n, rot, spokes=6, m='braz2', m2='braz', hubm='zelazo2'):
    M = mtx(c, rot)
    a = [2 * math.pi * k / (n * 2) for k in range(n * 2)]
    b = bmesh.new()
    ri = r * .7
    lo = {}
    for tag, rr, z in (('oa', r, 0), ('ob', r, th), ('ia', ri, 0), ('ib', ri, th)):
        lo[tag] = [b.verts.new(M @ Vector((rr * math.cos(t), rr * math.sin(t), z))) for t in a]
    N = len(a)
    for i in range(N):
        j = (i + 1) % N
        b.faces.new((lo['oa'][i], lo['oa'][j], lo['ob'][j], lo['ob'][i]))
        b.faces.new((lo['ib'][i], lo['ib'][j], lo['ia'][j], lo['ia'][i]))
        b.faces.new((lo['ob'][i], lo['ob'][j], lo['ib'][j], lo['ib'][i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)
    for k in range(n):
        t0 = 2 * math.pi * (k + .25) / n
        dt = math.pi / n * .56
        hull(m2, [(q * math.cos(t0 + s * dt * f), q * math.sin(t0 + s * dt * f), z) for q, f in ((r * .97, 1), (r * 1.17, .62))
                  for s in (-1, 1) for z in (th * .1, th * .9)], M)
    for k in range(spokes):
        t = 2 * math.pi * k / spokes + .2
        R = M @ Matrix.Rotation(t, 4, 'Z')
        w = r * .075
        hull(m2, [(x, y * f, z) for x, f in ((r * .15, 1.5), (ri * 1.03, 1)) for y in (-w, w) for z in (th * .25, th * .75)], R)
    hull(hubm, [(q * math.cos(u), q * math.sin(u), z) for q, z in ((r * .27, 0), (r * .27, th * 1.05), (r * .15, th * 1.35))
                for u in (2 * math.pi * k / 8 for k in range(8))], M)


# ==================================================================================== modules (front = local -Y)
def colossus():
    """A dwarven smith turned to stone, braced and leaning back on a chain; the chain leaves his fists along -Y, z 14.4."""
    global G
    G = 'kolos'
    cbox('bazalt3', -9.5, 9.5, -8, 8.5, 0, 1.4, 1.6, top=(.95, .95))
    # legs: right one forward and straight, left one back and bent
    hull('kolos', [(x, y, z) for x, y, z in ((2.2, -6.5, 1.4), (7.2, -6.8, 1.4), (7.4, -1.8, 1.4), (2.2, -1.6, 1.4),
                                           (2.4, -6.3, 3.6), (7, -6.4, 3.6), (7, -1.8, 4.4), (2.4, -1.6, 4.4))])
    hull('kolos2', [(2.4, -4.8, 3.6), (7, -4.8, 3.6), (7.2, -1.4, 3.8), (2.4, -1.4, 3.8), (1.2, -1.6, 10), (7, -1.4, 10),
                    (7.2, 3.2, 10), (1.2, 3.2, 10)])
    hull('kolos', [(-7.8, 2.0, 1.4), (-2.6, 1.6, 1.4), (-2.6, 7.2, 1.4), (-7.6, 7.4, 1.4), (-7.4, 2.2, 3.4), (-2.8, 1.9, 3.4),
                   (-2.8, 7, 4.2), (-7.2, 7, 4.2)])
    hull('kolos2', [(-7.6, 3.4, 3.6), (-2.6, 3.2, 3.6), (-2.6, 7, 3.6), (-7.4, 7, 3.6), (-8, -.8, 7), (-3, -1, 7), (-7.2, -1.2, 10),
                    (-1.2, -1.4, 10), (-7.2, 3.6, 10), (-1.2, 3.6, 10)])
    # torso leaning back
    hull('kolos', [(-6.8, -2.4, 9), (6.8, -2.4, 9), (6.6, 4.4, 9), (-6.6, 4.4, 9), (-7.4, -1.6, 13), (7.4, -1.6, 13),
                   (-8.6, 1.4, 19.6), (8.6, 1.4, 19.6), (8.2, 7, 19.4), (-8.2, 7, 19.4), (-4, 1.6, 21.6), (4, 1.6, 21.6),
                   (4, 6.8, 21.8), (-4, 6.8, 21.8), (0, -3.4, 12)])
    # leather apron with bronze edge, broad belt
    hull('skora2', [(-5, -3.9, 9.4), (5, -3.9, 9.4), (-4.4, -5.4, 2.9), (4.4, -5.4, 2.9), (-4.4, -4.6, 2.9), (4.4, -4.6, 2.9),
                    (-5, -2, 9.4), (5, -2, 9.4)])
    hull('braz2', [(x, y, z) for x in (-4.6, 4.6) for y, z in ((-5.6, 2.6), (-5.4, 3.9), (-4.4, 2.6), (-4.3, 3.9))])
    hull('zelazo', [(x, y, z) for x, y in ((-7.2, -2.4), (7.2, -2.4), (7, 4.7), (-7, 4.7), (0, -3.9)) for z in (8.6, 10.4)])
    cyl('braz', (0, -3.4, 9.5), 1.9, 1.0, 8, 1.5, (math.pi / 2, 0, 0))
    # pauldrons
    for s in (-1, 1):
        hull('braz2', [(s * 6, .4, 19.4), (s * 6, 7.6, 19.6), (s * 11.2, 1, 17.6), (s * 11.2, 7, 17.6), (s * 10.2, 1.4, 20.6),
                       (s * 10, 6.6, 20.6), (s * 6.6, 2, 22.2), (s * 6.6, 6.2, 22.2)])
        hull('kolos2', [(s * 7.4, 1.0, 17.6), (s * 11.4, 1.2, 17), (s * 11.2, 6.6, 17), (s * 7.4, 6.8, 17.6), (s * 11, 1.4, 18.4),
                        (s * 7.4, 1.2, 18.8), (s * 11, 6.4, 18.4)])
    # arms: elbows out and bent, one fist before the other
    for s, fy in ((1, -11.4), (-1, -8.0)):
        el = (s * 10.4, -4.0 if s > 0 else -2.2, 13.2)
        limb('kolos', (s * 9.4, 3.6, 18), el, 2.5, 2.2, 7)
        limb('kolos', el, (s * 1.5, fy + .6, 14.4), 2.4, 1.7, 7)
        e = Vector(el)
        f = Vector((s * 1.5, fy + .6, 14.4))
        d = (f - e)
        limb('zelazo', e + d * .52, e + d * .8, 2.45, 2.25, 8)                       # shackle
        up = Vector((0, 0, 1))
        c = e + d * .66 + up * 2.2
        hull('runa', [c + d.normalized() * a + Vector((0, 0, z)) + d.normalized().cross(up) * w for a in (-.9, .9)
                      for w in (-.35, .35) for z in (-.3, .22)])
        hull('kolos', [(x, fy + y, 14.4 + z) for x in (-1.9, 1.9) for y, z in ((-1.7, -1.5), (-1.7, 1.3), (1.7, -1.5), (1.7, 1.3),
                                                                             (0, 2.2), (0, -2.2))])
    # collar shackle, head, helm, beard
    cyl('zelazo', (0, 3.6, 20.8), 4.3, 1.9, 10, 4.1)
    hull('runa', [(x, y, z) for x in (-.4, .4) for y in (-.55, -.2) for z in (21.1, 22.4)])
    hull('kolos', [(-3.6, .6, 22), (3.6, .6, 22), (3.8, 7, 22), (-3.8, 7, 22), (-3.6, .2, 25.8), (3.6, .2, 25.8), (3.6, 7, 26),
                   (-3.6, 7, 26)])
    for s in (-1, 1):
        hull('czern', [(s * .7, -.5, 23.5), (s * 3.3, .1, 23.7), (s * .7, -.5, 25.4), (s * 3.3, .1, 25.6), (s * 2, 1.4, 24.6),
                      (s * 4.0, 1.2, 23.9), (s * 4.0, 2.2, 25.6)])      # sockets
        hull('kolos', [(s * .2, -3.2, 24.5), (s * .3, -2.9, 26), (s * 4.3, -1.5, 25.6), (s * 4.3, -1.1, 27), (s * .2, .8, 25.2), (s * 4.3, 2.8, 25.5), (s * 4.2, 3.0, 26.6)])  # brow
        hull('kolos', [(s * 1.3, -1.5, 22.5), (s * 2.4, -1.9, 23.5), (s * 4.1, -.7, 23.9), (s * 4.2, .8, 22.6), (s * 1.6, 1, 22.4), (s * 3.6, 1, 24)])  # cheekbone
        tube('kolos2', [(s * .3, -3.2, 22.4), (s * 2.8, -3.5, 21.8), (s * 5, -3.3, 19.6), (s * 5.8, -3.6, 16.2)], [.9, 1.5, 1.2, .2], 4, ph=0)
    hull('kolos', [(-.8, -2.4, 25.4), (.8, -2.4, 25.4), (-1.7, -3.7, 22.8), (1.7, -3.7, 22.8), (0, -4.9, 23.3), (0, -4.2, 24.6), (-1.3, 0, 22.2), (1.3, 0, 22.2)])
    hull('kolos2', [(-4, .4, 23.4), (4, .4, 23.4), (-4.4, 3.6, 21.4), (4.4, 3.6, 21.4), (-4.6, -2.8, 20.6), (4.6, -2.8, 20.6), (-4, -5, 17.2),
                    (4, -5, 17.2), (0, -5.6, 17), (-4, -1, 16.6), (4, -1, 16.6)])
    for x, y1, z1, rr_ in ((0, -7.0, 10.6, 1.6), (-2.9, -6.2, 12.6, 1.35), (2.9, -6.2, 12.6, 1.35)):      # three plaits
        tube('kolos', [(x * .8, -4, 18.4), (x, -5.8, 15.6), (x * 1.05, y1, z1 + 1), (x * 1.05, y1 + .4, z1 - 1)], [rr_, rr_ * 1.05, rr_ * .8, rr_ * .35], 6)
        cyl('braz', (x * 1.03, y1 + .3, z1 + .9), rr_ * 1.05, 1.0, 8, rr_ * .98, (.25, 0, 0))
    for s in (-1, 1):                                                                    # straps crossing no other: two parallel
        hull('skora2', [(s * x, y, z) for x in (3.0, 4.6) for y, z in ((7.2, 19.8), (7.5, 19.4), (4.6, 10), (5.0, 10))])
    M = mtx((0, 8.6, 15.4), (-.18, .5, 0))                                               # his forge hammer on the back
    limb('drewno', M @ Vector((0, .6, -11)), M @ Vector((0, .6, 7)), .75, .75, 6)
    cbox('kolos2', -5.0, 5.0, -1.4, 2.8, 5.2, 10.4, .8, M)                               # +30 %, stone, so that it reads on the wall
    cbox('braz2', -1.4, 1.4, -1.6, 3.0, 4.8, 10.8, 0, M)
    cyl('braz2', (0, 3.6, 25.8), 4.75, 1.3, 10, 4.7)
    cyl('kolos2', (0, 3.7, 27.0), 4.4, 3.2, 10, 1.6)
    hull('braz', [(-.55, -1.3, 26), (.55, -1.3, 26), (-.5, 2.4, 31), (.5, 2.4, 31), (-.5, 5.4, 30.6), (.5, 5.4, 30.6), (-.5, 8.5, 26),
                  (.5, 8.5, 26)])
    # tail of the chain: from the fists over the plinth, heaped at his feet
    chain([(0, -6.4, 13.4), (-1.4, -6.8, 8), (-3.2, -7.4, 2.6), (-6.4, -8.6, 1.2), (-10.6, -6.4, .7)], 'zelazo')


CH_LEN = 27.0


def chains():
    global G
    # taut chain: from the fists (local origin) along -Y to the pillar; dim runes on two links
    G = 'lancuch_napiety'
    chain([(0, 0, 0), (0, -CH_LEN, 0)], rune=(3, 7))
    # snapped chain: from the fists forward, over the edge of the ledge, the last link torn open in the moat
    G = 'lancuch_zerwany'
    chain([(0, 0, 0), (0, -2.4, -5), (0, -3.4, -12), (.4, -3.2, -20)], rune=(2, 4))
    M = mtx((.6, -3.2, -22.6), (math.pi / 2, .9, .3))
    tube('zelazo2', [M @ Vector(p) for p in ((-1.6, .4, 0), (-1.2, 1.4, 0), (1, 1.5, .1), (2.4, 1.9, .6))], .42, 4)
    tube('zelazo2', [M @ Vector(p) for p in ((-1.6, -.2, 0), (-1.2, -1.3, 0), (.6, -1.5, -.1), (1.7, -2.3, .5))], .42, 4)


def runes_on(z0, z1, r0, r1, zt, seed):
    """Dim blue dwarven strokes on the front face of a hexagonal pillar (front flat at -Y)."""
    rr = random.Random(seed)
    z = z0
    k = 0
    while z < z1:
        d = -(r0 + (r1 - r0) * z / zt) * math.cos(math.pi / 6) - .08
        w = .95
        shapes = [((-w, 0), (0, 1.5), (w, 0)), ((-w, 0), (-w, 1.6), (w, .7)), ((w, 0), (w, 1.6), (-w, .8)),
                  ((-w, 1.5), (0, 0), (w, 1.5))][k % 4]
        for a, b in zip(shapes, shapes[1:]):
            limb('runa', (a[0], d, z + a[1]), (b[0], d, z + b[1]), .2, .2, 4)
        z += 2.7
        k += 1


def pillars():
    global G
    # Pillar of the Chains: hexagonal obelisk with bronze bands and a chain clamp at z 14.4 on its +X side (local)
    G = 'slup_kajdan'
    hx = lambda m, z0, r0, z1, r1: cyl(m, (0, 0, z0), r0, z1 - z0, 6, r1, ph=0)
    hx('bazalt3', 0, 6.4, 1.6, 6.0)
    hx('bazalt2', 1.6, 5.2, 3.0, 4.8)
    hx('kolos2', 3.0, 4.2, 22, 3.2)
    hx('bazalt3', 22, 3.9, 23.4, 3.9)
    hx('kolos2', 23.4, 3.2, 26.6, .9)
    hx('braz2', 5.0, 4.5, 6.4, 4.45)
    hx('braz2', 19.4, 3.75, 20.8, 3.7)
    hx('zelazo', 12.6, 4.35, 16.2, 4.2)                          # the clamp the chain is forged into
    hull('zelazo2', [(x, y, 14.4 + z) for x, w in ((3.2, 1.7), (6.0, 1.0)) for y in (-w, w) for z in (-w, w)])
    runes_on(7.4, 12, 4.35, 3.2, 22, 3)
    runes_on(16.9, 18.4, 4.35, 3.2, 22, 3)
    # the broken end wound round the foot and spilling forward
    chain([(5.6, 1.0, 1.0), (5.4, -4.6, .9), (1.0, -7.2, .7), (-4.6, -7.4, .7), (-7.6, -9.4, .6)], 'zelazo')
    # the third pillar: snapped off; its upper part lies over the rim of the ledge
    G = 'slup_kajdan_zlamany'
    hx('bazalt3', 0, 6.4, 1.6, 6.0)
    hx('bazalt2', 1.6, 5.2, 3.0, 4.8)
    hull('kolos2', [(4.2 * math.cos(a), 4.2 * math.sin(a), 3) for a in (math.pi / 3 * k for k in range(6))] +
         [(3.9 * math.cos(math.pi / 3 * k), 3.9 * math.sin(math.pi / 3 * k), h) for k, h in enumerate((8, 10.4, 11, 9, 6.4, 6.6))])
    hx('braz2', 4.0, 4.55, 5.2, 4.5)
    M = mtx((1.2, -6.5, 2.4), (math.radians(118), 0, .22))
    hull('kolos2', [M @ Vector((3.7 * math.cos(math.pi / 3 * k), 3.7 * math.sin(math.pi / 3 * k), z)) for k, z in
                    enumerate((-1, 1, 1.6, .4, -1.4, -.4))] +
         [M @ Vector((3.1 * math.cos(math.pi / 3 * k), 3.1 * math.sin(math.pi / 3 * k), 11)) for k in range(6)])
    for z0, z1, r0, r1, m in ((4.2, 5.6, 3.75, 3.7, 'braz2'), (11, 12.3, 3.8, 3.8, 'bazalt3'), (12.3, 15.4, 3.1, .9, 'kolos2')):
        hull(m, [M @ Vector((r * math.cos(math.pi / 3 * k), r * math.sin(math.pi / 3 * k), z)) for r, z in ((r0, z0), (r1, z1))
                 for k in range(6)])
    for k in range(3):
        hull('runa', [M @ Vector((x, 2.95 + y, 6.4 + k * 1.5 + z)) for x in (-.9 + k * .3, .9) for y in (-.2, .2) for z in (0, .4)])
    rr = random.Random(5)
    for k in range(7):
        a = rr.uniform(0, 6.28)
        c = Vector((math.cos(a) * 6.8, math.sin(a) * 6.2, .5))
        s = rr.uniform(.6, 1.5)
        hull('kolos2', [c + Vector((rr.uniform(-s, s), rr.uniform(-s, s), rr.uniform(-.5, s))) for _ in range(9)])


def twin(r, half):
    """Turn the module just built into two of itself side by side along a circle of radius r (one part instead of two)."""
    T = Matrix.Translation((0, -r, 0))
    for m, b in list(BM[G].items()):
        out = bmesh.new()
        for s in (-1, 1):
            M = T @ Matrix.Rotation(math.radians(s * half), 4, 'Z') @ T.inverted()
            mp = {v: out.verts.new(M @ v.co) for v in b.verts}
            for f in b.faces:
                out.faces.new([mp[v] for v in f.verts])
        b.free()
        BM[G][m] = out


def forge_modules():
    global G
    # ---- bellows: nozzle towards -X, the open end towards +X
    G = 'miech'
    cbox('bazalt2', -7, 11, -5.5, 6, 0, 8, 1.2, top=(.94, .94))
    cbox('braz2', -6.9, 10.9, -5.4, 5.9, 6.6, 7.4, 1.2)
    out = [(-9, 1.4), (-4, 4.2), (3, 6.2), (9, 5.6), (11, 3.6)]
    lo = [(x, y * s, 8 + .4) for x, y in out for s in (-1, 1)]
    hull('drewno', [(x, y, z) for x, y, _ in lo for z in (8, 9.2)])
    ang = math.radians(24)
    Mt = Matrix.Translation((-9, 0, 10)) @ Matrix.Rotation(-ang, 4, 'Y')
    hull('drewno', [Mt @ Vector((x + 9, y, z)) for x, y, _ in lo for z in (0, 1.3)])
    for x in (4.5, 13.5):                                                                 # iron straps
        w = 5.4 if x < 6 else 6.4
        hull('zelazo2', [Mt @ Vector((x + dx, y, z)) for dx in (-.6, .6) for y in (-w, w) for z in (-.1, 1.65)])
    n = 5                                                                                 # leather folds
    for k in range(n):
        for a0, a1, m, g0, g1 in ((k / n, (k + .5) / n, 'skora', .8, 1.03), ((k + .5) / n, (k + 1) / n, 'skora2', 1.03, .8)):
            pts = []
            for t, g in ((a0, g0), (a1, g1)):
                Mr = Matrix.Translation((-9, 0, 9.2 + .8 * t)) @ Matrix.Rotation(-ang * t, 4, 'Y')
                pts += [Mr @ Vector(((x + 9) * (g if x > 0 else 1), y * s * g, 0)) for x, y in out for s in (-1, 1)]
            hull(m, pts)
    tube('braz', [(-8, 0, 9.4), (-11, 0, 9.4), (-14, 0, 9.4)], [2.2, 1.7, 1.2], 8)
    limb('zelazo', Mt @ Vector((19, 0, 1)), (13.4, 0, 27), .55, .55, 6)                    # push rod up to the gears
    cyl('zelazo2', (13.4, 1, 26), 1.4, 2, 8, None, (math.pi / 2, 0, 0))

    # ---- gear wheel, r 10 (scaled by the placement); its axis along local -Y
    G = 'kolo_zebate'
    gear_at((0, 1.2, 0), 10, 2.4, 14, (math.pi / 2, 0, 0))
    cyl('braz', (0, 7, 0), 1.5, 9.4, 8, None, (math.pi / 2, 0, 0))                        # axle, its end proud of the hub
    hull('zelazo2', [(x, y, z) for x, z in ((-2.6, -2), (2.6, -2), (-1.6, 2.6), (1.6, 2.6)) for y in (2.4, 5.4)])          # bearing
    hull('zelazo2', [(x, y, z) for x, z in ((-1.5, -1), (1.5, -1), (-2.1, -23), (2.1, -23)) for y in (2.6, 5.2)])           # post

    # ---- side hearth with its stack: arch full of embers, bronze hood, flue into the dome
    G = 'piec'
    cbox('bazalt2', -8, 8, -4, 6, 0, 3, 1)
    for s in (-1, 1):
        hull('bazalt3', [(s * x, y, z) for x, z in ((4.4, 3), (7.6, 3), (7.0, 14), (4.4, 10)) for y in (-3.4, 6)])
        hull('braz2', [(s * x, y, z) for x in (4.2, 7.9) for y in (-3.8, 0) for z in (3, 4.2)])
    n = 7
    for k in range(n):                                                                    # wedge stones
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n - .03
        ro = 7.4 if k == 3 else 6.7
        hull('kolos2' if k % 2 else 'bazalt3', [(q * math.cos(a), y, 9.4 + q * math.sin(a)) for a in (a0, a1) for q in (4.4, ro)
                                              for y in (-3.8 - (.5 if k == 3 else 0), 4)])
    hull('czern', [(x, 2, z) for x in (-4.6, 4.6) for z in (3, 10)] + [(x, 4, z) for x in (-4.6, 4.6) for z in (3, 14)] +
         [(0, 2, 14)])
    hull('zar', [(x, y, z) for x in (-4.2, 4.2) for y, z in ((-2.4, 3.1), (1.9, 3.1), (1.9, 5.4))])
    hull('bazalt2', [(x, y, 14) for x in (-7.4, 7.4) for y in (-3, 6)] + [(x, y, 19.5) for x in (-3.4, 3.4) for y in (.4, 6)])
    hull('braz2', [(x, y, z) for x in (-3.8, 3.8) for y in (0, 6) for z in (19.2, 20.6)])
    cyl('bazalt3', (0, 3.2, 20.5), 3, 13, 8, 2.6)
    cyl('braz2', (0, 3.2, 26), 3.25, 1.1, 8)

    # ---- anvil on its block
    G = 'kowadlo'
    cbox('bazalt3', -7, 7, -4.6, 4.6, 0, 3.4, 1.2, top=(.92, .9))
    cbox('zelazo', -4.6, 4.6, -3, 3, 3.4, 5, .8, top=(.8, .8))
    cbox('zelazo', -2.8, 2.8, -1.9, 1.9, 5, 7.6)
    hull('zelazo2', [(-5.4, y, z) for y in (-2.6, 2.6) for z in (8.2, 10.6)] + [(5, y, z) for y in (-2.6, 2.6) for z in (7.6, 10.6)] +
         [(-2.8, y, 7.4) for y in (-2, 2)])
    hull('zelazo2', [(5, y, z) for y in (-2.2, 2.2) for z in (8, 10.4)] + [(11.4, 0, 10.2), (11, 0, 9.6)])
    M = mtx((-1.5, -1, 11.9), (0, .12, .5))                                              # the giant hammer resting on it
    cbox('zelazo', -2.6, 2.6, -1.5, 1.5, -1.4, 1.5, .5, M)
    limb('drewno', M @ Vector((0, 1.2, 0)), M @ Vector((0, 13, -.4)), .55, .65, 6)

    # ---- pylon with a fire bowl (moat edge, r 78)
    G = 'slup_zaru'
    cbox('bazalt3', -2.4, 2.4, -2.4, 2.4, 0, 1.6, .5)
    cbox('bazalt2', -1.7, 1.7, -1.7, 1.7, 1.6, 9.4, .45, top=(.84, .84))
    cbox('braz2', -1.95, 1.95, -1.95, 1.95, 3.2, 4.2, .5)
    cbox('bazalt3', -2.1, 2.1, -2.1, 2.1, 9.4, 10.4, .5)
    cyl('braz', (0, 0, 10.4), 1.2, 1.5, 8, 2.6)
    cyl('zar', (0, 0, 11.7), 2.2, .3, 8, 1.6)
    rq = random.Random(3)
    for k in range(4):
        a = 1.57 * k + .5
        hull('bazalt3', [(1.15 * math.cos(a) + rq.uniform(-.8, .8), 1.15 * math.sin(a) + rq.uniform(-.8, .8), 12 + rq.uniform(-.2, 1.1)) for _ in range(8)])

    # ---- low kerb along the moat (7.5 degrees at r 80)
    G = 'kraweznik'
    cbox('bazalt2', -4.6, 4.6, -.8, .9, 0, 1.2)
    hull('bazalt3', [(x, y, z) for x in (-4.9, 4.9) for y, z in ((-1.1, 1.2), (1.2, 1.2), (-.8, 1.75), (.9, 1.75))])
    cbox('braz2', -.9, .9, -1.35, 1.4, 0, 2.1)

    twin(80.2, 3.75)

    # ---- facing of the +12 ledge: battered masonry, bronze cornice, a chevron band
    G = 'oblicowanie'
    hull('bazalt2', [(x, y, z) for x in (-8.1, 8.1) for y, z in ((-.9, -2), (-.2, 11), (2.6, -2), (2.6, 11))])
    hull('bazalt3', [(x, y, z) for x in (-8.3, 8.3) for y, z in ((-1.1, 10.7), (-1.1, 12.1), (3, 10.7), (3, 12.3))])
    hull('braz2', [(x, y, z) for x in (-8.2, 8.2) for y in (-1.35, 0) for z in (11.0, 11.6)])
    cbox('bazalt3', -9.3, -6.7, -1.9, 2, -2, 12.6, .5)
    cbox('braz2', -9.5, -6.5, -2.1, 1.8, 7.6, 8.6, .5)
    for k in range(3):
        x = -3.6 + k * 4.4
        for s in (-1, 1):
            hull('bazalt3', [(x + s * u, y, z + h) for u, z in ((0, 7.4), (2.0, 4.6)) for h in (0, 1.3) for y in (-1.25, 0)])

    twin(100.6, 4.6)

    # ---- crust floes on the lava
    G = 'kra'
    rr = random.Random(9)
    for cx, cy, s in ((0, 0, 3.2), (4.6, 2.4, 1.9), (-4.4, 2.0, 1.6), (2.6, -3.4, 1.3)):
        a = [2 * math.pi * (k + rr.uniform(-.25, .25)) / 6 for k in range(6)]
        q = [s * rr.uniform(.75, 1.15) for _ in a]
        hull('skorupa', [(cx + r * math.cos(t), cy + r * math.sin(t), z) for t, r in zip(a, q) for z in (-.3, .22)])

    # ---- basalt columns
    G = 'bazalt_slupy'
    rr = random.Random(4)
    for k, (x, y, h) in enumerate(((0, 0, 33), (5.4, .8, 27), (-5.4, 1, 24), (2.7, -4.4, 15), (-2.8, -4.2, 21), (8.4, -3.4, 10),
                                   (-8.2, -3.4, 7), (0, -8.2, 5))):
        r = 3.05
        t = rr.uniform(-1, 1)
        hull(('bazalt2', 'bazalt', 'bazalt3')[k % 3], [(x + r * math.cos(a), y + r * math.sin(a), 0) for a in
                                                       (math.pi / 3 * i for i in range(6))] +
             [(x + r * .97 * math.cos(a), y + r * .97 * math.sin(a), h + t * math.cos(a)) for a in (math.pi / 3 * i for i in range(6))])


H_ARENA = 66.0
R_ROOM = 118.0


def dome(r):
    return H_ARENA * (1 - .4 * min(1, r / R_ROOM) ** 2)


def ribs():
    global G
    # iron rib: a pilaster up the wall, then along the dome to the crown ring (local Y = outwards, origin = the centre)
    G = 'zebro'
    cbox('bazalt3', -3.4, 3.4, 109, 118, 0, 3.4, .8)
    cbox('bazalt2', -2.5, 2.5, 111, 118, 3.4, 33, .7)
    cbox('braz2', -2.9, 2.9, 110.4, 118, 14.6, 16, .7)
    hull('bazalt3', [(x, y, z) for x in (-3, 3) for y, z in ((110, 33), (118, 33), (105.6, 38.4), (118, 38.4), (108, 41.5))])
    hull('bazalt3', [(x, 110.5, z) for x in (-.4, .4) for z in (19.5, 29)] + [(x, 111.4, z) for x in (-.4, .4) for z in (19.5, 29)])
    G = 'luk'
    q = [107, 88, 66, 44, 21]
    for a, b in zip(q, q[1:]):
        hull('zelazo', [(x, r, dome(r) + dz) for r in (a, b) for x, dz in ((-1.3, -3.4), (1.3, -3.4), (-1.3, 1), (1.3, 1))])
        hull('zelazo2', [(x, r, dome(r) + dz) for r in (a, b) for x, dz in ((-2.2, -4.2), (2.2, -4.2), (-2.2, -3.3), (2.2, -3.3))])
        cbox('braz2', -2.6, 2.6, b - 1, b + 1, dome(b) - 4.7, dome(b) - 1)
    G = 'zwornik'
    z = dome(21) - 4.6
    for r0, r1, z0, z1, m in ((17.5, 22.5, z, z + 5, 'zelazo'), (16.6, 18.2, z - .8, z + 1.6, 'braz2')):
        for k in range(12):
            a0, a1 = 2 * math.pi * (k - .5) / 12, 2 * math.pi * (k + .5) / 12
            hull(m, [(r * math.cos(a), r * math.sin(a), zz) for a in (a0, a1) for r in (r0, r1) for zz in (z0, z1)])
    cyl('czern', (0, 0, z + 4), 18, .5, 12)                                     # the great flue
    for k in range(6):                                                          # its iris of iron plates
        a = 2 * math.pi * k / 6
        hull('zelazo2', [(q * math.cos(a + t), q * math.sin(a + t), z + 2.6 + dz) for q, t in ((17.4, -.3), (17.4, .42), (7.4, .5))
                         for dz in (0, .8)])


def pipes():
    global G
    G = 'rurociag'
    for s in (1, -1):
        f = lambda p: (s * p[0], p[1], p[2])
        for pts, r, m in (([(38, 112, 35), (43.6, 107, 35), (46, 102, 32), (45.4, 98.6, 24), (45.2, 98.4, 11.4), (46.4, 97.8, 8.6), (50.4, 95.7, 8.4)], 1.9, 'braz2'),
                          ([(38, 113, 27), (43, 109, 27), (45, 107, 24), (45, 107, 10), (43, 107, -3)], 1.5, 'zelazo2'),
                          ([(37, 113, 44), (46, 106, 42), (58, 97.6, 39), (72, 87.6, 37.6), (82, 86, 37)], 1.8, 'braz2'),
                          ([(37, 113.4, 39.6), (46, 106.4, 38), (58, 98, 35.4), (70, 89, 34.4), (80, 90, 34)], 1.1, 'zelazo2')):
            tube(m, [f(p) for p in pts], r, 8)
            for i in range(len(pts) - 1):                                       # flanges
                a, b = Vector(f(pts[i])), Vector(f(pts[i + 1]))
                d = (b - a).normalized()
                c = (a + b) / 2
                limb('braz' if m == 'braz2' else 'zelazo', c - d * .6, c + d * .6, r * 1.35, r * 1.35, 8)


def floor_inlay():
    """The smith's ring in the floor, everything between 0.02 and 0.09 over it."""
    global G
    G = 'posadzka'

    def flat(m, pts, z=.08):
        b = bmesh.new()
        vs = [b.verts.new((x, y, z)) for x, y in pts]
        f = b.faces.new(vs)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        merge(b, m)

    def ring(m, r0, r1, n, z, gap=0.0, skip=lambda k: False):
        for k in range(n):
            if skip(k):
                continue
            a0, a1 = 2 * math.pi * k / n + gap, 2 * math.pi * (k + 1) / n - gap
            flat(m, [(r * math.cos(a), r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))], z)

    ring('inkrust', 50.4, 53.2, 48, .06, .008)
    ring('inkrust2', 48.9, 50, 48, .08)
    ring('inkrust2', 30, 30.8, 36, .08)
    ring('inkrust', 26, 29.4, 24, .06, .016)
    ring('inkrust2', 9, 9.7, 24, .08)
    for k in range(12):
        a = 2 * math.pi * k / 12 + math.pi / 12
        ca, sa = math.cos(a), math.sin(a)
        P = lambda r, t: (r * ca - t * sa, r * sa + t * ca)
        if k % 2:                                                               # a hammer: head outwards
            flat('inkrust2', [P(33, -.45), P(41.2, -.55), P(41.2, .55), P(33, .45)])
            flat('inkrust2', [P(41.2, -3.2), P(45.4, -3.6), P(45.4, 3.0), P(44.6, 4.6), P(42.4, 3.4), P(41.2, 3.0)])
        else:                                                                   # a wedge
            flat('inkrust', [P(33, -.5), P(46, -2.4), P(46, 2.4), P(33, .5)], .06)
        flat('inkrust', [P(11, -.3), P(24, -.9), P(24, .9), P(11, .3)], .06)


# =========================================================================================== placement
def polar(r, deg, z=0.0, face=0.0, s=1.0):
    a = math.radians(deg)
    return ((r * math.cos(a), r * math.sin(a), z), deg - 90 + face, s)


UNIQUE = ('paszcza_twarz', 'paszcza_broda', 'paszcza_helm', 'paszcza_lawa', 'rurociag', 'posadzka', 'zwornik')
LEDGE = 12.0
PLACE = {}


def placement():
    # NE / NW smith: hauls along the wall towards the pillar; fists at local (0, -10, 14.4)
    P = {k: [] for k in ('kolos', 'lancuch_napiety', 'lancuch_zerwany', 'slup_kajdan', 'slup_kajdan_zlamany')}
    for s in (1, -1):
        pil = Vector((s * 73.5, 77.0, LEDGE))
        smith = Vector((s * 98.0, 41.0, LEDGE))
        d = (pil - smith)
        d.z = 0
        yaw = math.degrees(math.atan2(d.y, d.x)) + 90          # local -Y looks along d
        u = d.normalized()
        P['kolos'].append((tuple(smith), yaw, 1.0))
        f = smith + u * 10.4 + Vector((0, 0, 14.4))
        P['lancuch_napiety'].append((tuple(f), yaw, 1.0))
        # the clamp (+X local) looks back at the smith
        P['slup_kajdan'].append((tuple(pil), math.degrees(math.atan2(-u.y, -u.x)), 1.0))
        # E / W smith, facing the arena; his chain is snapped and falls over the ledge
        c, yw, _ = polar(111, -14 if s > 0 else 194, LEDGE)
        P['kolos'].append((c, yw, 1.0))
        a = math.radians(-14 if s > 0 else 194)
        P['lancuch_zerwany'].append(((c[0] - math.cos(a) * 10.4, c[1] - math.sin(a) * 10.4, LEDGE + 14.4), yw, 1.0))
    P['slup_kajdan_zlamany'] = [polar(108, 1, LEDGE)]
    P['kowadlo'] = [polar(107, 179, LEDGE, 8)]
    P['miech'] = [((61, 90, -1), -28, 1.0), ((-61, 90, -1), 208, 1.0)]
    P['kolo_zebate'] = [q for d, r0, z, k in ((35.5, 112, 27.4, 1.12), (51, 111, 29.5, .84), (-38.4, 112, 27, 1.0))
                        for q in (polar(r0, d, z, 0, k), polar(r0, 180 - d, z, 0, k))]
    P['piec'] = [polar(111.5, d, LEDGE) for d in (12, 168, -27, 207)]
    P['oblicowanie'] = [polar(100.6, a + 9.2 + k * 18.4) for a in (-40, 128) for k in range(5)]
    P['slup_zaru'] = [polar(78, d) for d in (40, 140, 10, 170, -20, 200, -50, 230)]
    P['zebro'] = P['luk'] = [((0, 0, 0), k * 360 / 14 + 360 / 28, 1.0) for k in range(14) if k not in (0, 13)]
    P['kraweznik'] = [polar(80.2, 307.5 + k * 15) for k in range(20)]
    rr = random.Random(7)
    P['kra'] = []
    for k in range(20):
        d = -58 + k * 296 / 19
        if 74 < d < 106:
            continue
        P['kra'].append(polar(rr.uniform(86.5, 92), d, -1.2, rr.uniform(0, 360), rr.uniform(.8, 1.25)))
    P['bazalt_slupy'] = [polar(114, d, 0, 0, s) for d, s in ((58, 1.0), (122, 1.0), (5, .95), (175, .95), (-49, 1), (229, 1),
                                                          (-60, .9), (240, .9), (44, 1.0), (136, 1.0))]
    for u in UNIQUE:
        P[u] = [((0, 0, 0), 0, 1.0)]
    PLACE.update(P)


# =========================================================================================== scene helpers
def lin(h):
    h = h.lstrip('#')
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    hx, ro, me, em, _ = PAL[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    c = (*lin(hx), 1)
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = ro
    p.inputs['Metallic'].default_value = me
    if em:
        p.inputs['Emission Color'].default_value = c
        p.inputs['Emission Strength'].default_value = em
    m.diffuse_color = c
    return m


def mesh_of(g):
    out = bmesh.new()
    mats = sorted(BM[g])
    for mi, mn in enumerate(mats):
        b = BM[g][mn]
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            out.faces.new([mp[v] for v in f.verts]).material_index = mi
        b.free()
    me = bpy.data.meshes.new(PREFIX + g)
    bmesh.ops.triangulate(out, faces=out.faces)
    out.to_mesh(me)
    out.free()
    for mn in mats:
        me.materials.append(material(mn))
    return me


def tris(me):
    return len(me.polygons)


# =========================================================================================== TLO (terrain, not exported)
def tlo(coll):
    def obj(name, b, mat, shadow=True):
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        b.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        if not shadow:                      # cool ambient light enters through the rock, the camera still sees it
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        return o

    def mat(name, a, b_, scale, rough=.95):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        p = nt.nodes['Principled BSDF']
        p.inputs['Roughness'].default_value = rough
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 5
        g = nt.nodes.new('ShaderNodeNewGeometry')
        r = nt.nodes.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .68
        r.color_ramp.elements[0].color = (*lin(a), 1)
        r.color_ramp.elements[1].color = (*lin(b_), 1)
        nt.links.new(g.outputs['Position'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], r.inputs[0])
        nt.links.new(r.outputs[0], p.inputs['Base Color'])
        return m

    rock = mat('tlo_bazalt', '#1E2129', '#2F3440', .07)
    floor = mat('tlo_posadzka', '#14161B', '#1F2228', .16, .8)
    lava = mat('tlo_lawa', '#120D0C', '#F0520F', .11, 1)
    nt = lava.node_tree
    rmp = next(n for n in nt.nodes if n.type == 'VALTORGB')
    rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[1].position = .42, .66
    p = nt.nodes['Principled BSDF']
    nt.links.new(rmp.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = .8

    def nz(v, s, a):
        return noise.noise(Vector(v) / s) * a

    NX, NY, NR = 0.0, 114.0, 50.0                       # the Maw's niche

    def edge(t):
        c, s = math.cos(t), math.sin(t)
        r = R_ROOM
        b = c * NX + s * NY
        disc = b * b - (NY * NY - NR * NR)
        if s > 0 and disc > 0:
            r = max(r, b + math.sqrt(disc))
        return r

    def ceil(x, y):
        z = dome(math.hypot(x, y))
        d = math.hypot(x - NX, y - NY) / NR
        if d < 1:
            z = max(z, 76 * (1 - .14 * d * d))
        return z

    N = 144
    A = [2 * math.pi * k / N for k in range(N)]
    # wall and dome
    b = bmesh.new()
    rows = []
    for j in range(9):
        row = []
        for t in A:
            r = edge(t)
            x, y = math.cos(t) * r, math.sin(t) * r
            z = -4 + (ceil(x * .995, y * .995) + 4) * j / 8
            k = 1 + (nz((x, y, z), 14, 2.6) + nz((x + 40, y, z), 6, 1.0)) / r
            row.append(b.verts.new((x * k, y * k, z)))
        rows.append(row)
    top = [v.co.copy() for v in rows[-1]]
    for R0, R1 in zip(rows, rows[1:]):
        for k in range(N):
            b.faces.new((R0[k], R0[(k + 1) % N], R1[(k + 1) % N], R1[k]))
    obj('TLO_sciany', b, rock, shadow=False)
    b = bmesh.new()
    rows = [[b.verts.new(p) for p in top]]
    for j in range(1, 13):
        row = []
        for t in A:
            r = edge(t) * (1 - j / 13)
            x, y = math.cos(t) * r, math.sin(t) * r
            row.append(b.verts.new((x, y, ceil(x, y) + nz((x, y, 9), 16, 1.6))))
        rows.append(row)
    for R0, R1 in zip(rows, rows[1:]):
        for k in range(N):
            b.faces.new((R0[k], R0[(k + 1) % N], R1[(k + 1) % N], R1[k]))
    obj('TLO_kopula', b, rock, shadow=False)

    def annulus(prof, m, name, a0=0, a1=360, n=144, jit=0.0):
        b = bmesh.new()
        full = a1 - a0 >= 360
        cols = []
        for k in range(n if full else n + 1):
            t = math.radians(a0 + (a1 - a0) * k / n)
            cols.append([b.verts.new((math.cos(t) * r * (1 + nz((math.cos(t) * 90, math.sin(t) * 90, r), 9, jit) / 100),
                                      math.sin(t) * r * (1 + nz((math.cos(t) * 90, math.sin(t) * 90, r), 9, jit) / 100), z))
                         for r, z in prof])
        for i in range(len(cols) if full else len(cols) - 1):
            c, d = cols[i], cols[(i + 1) % len(cols)]
            for j in range(len(prof) - 1):
                b.faces.new((c[j], c[j + 1], d[j + 1], d[j]))
        return obj(name, b, m)

    annulus([(.01, 0), (40, 0), (82, 0)], floor, 'TLO_posadzka')
    gap = math.degrees(math.asin(34 / 89))
    annulus([(82, 0), (83, -4), (95, -4), (96, 0), (125, 0)], rock, 'TLO_fosa', -90 + gap, 270 - gap, 130, 2)
    annulus([(82, 0), (125, 0)], floor, 'TLO_grobla', -90 - gap, -90 + gap, 24)
    annulus([(82, -1.25), (98, -1.25)], lava, 'TLO_lawa', -90 + gap, 270 - gap, 130).visible_diffuse = False    # Neon does not light a Roblox scene
    for a0, a1 in ((-40, 52), (128, 220)):              # +12 ledges, now reaching 52 / 128 degrees (proposal)
        annulus([(101, -2), (101, 6), (101, 12), (124, 12)], rock, 'TLO_polka', a0, a1, 50)
        for a in (a0, a1):
            t = math.radians(a)
            bb = bmesh.new()
            bb.faces.new([bb.verts.new((math.cos(t) * r, math.sin(t) * r, z)) for r, z in ((101, -2), (101, 12), (124, 12), (124, -2))])
            obj('TLO_polka_bok', bb, rock)
    # the wall north of the ledges: a rim of rock at the lava, under the bellows
    # figures: the player 5.5 studs, Azgor 16 studs
    pm = bpy.data.materials.new('tlo_gracz')
    pm.use_nodes = True
    pm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin('#7C8FB4'), 1)
    am = bpy.data.materials.new('tlo_boss')
    am.use_nodes = True
    am.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin('#5A3A30'), 1)

    def cubes(name, L, m, at, s=1.0, rz=0.0):
        b = bmesh.new()
        for (cx, cy, cz, sx, sy, sz) in L:
            bmesh.ops.create_cube(b, size=1, matrix=mtx(at, (0, 0, rz)) @ Matrix.Scale(s, 4) @ Matrix.Translation((cx, cy, cz)) @
                                  Matrix.Diagonal((sx, sy, sz, 1)))
        return obj(name, b, m)

    man = [(-.5, 0, 1.1, .85, .9, 2.2), (.5, 0, 1.1, .85, .9, 2.2), (0, 0, 3.2, 2, 1, 2), (-1.4, 0, 3.2, .75, .9, 2),
           (1.4, 0, 3.2, .75, .9, 2), (0, 0, 4.85, 1.2, 1.2, 1.3)]
    figs = [cubes('TLO_gracz', man, pm, (0, -56, 0)), cubes('TLO_gracz_srodek', man, pm, (3, -15, 0))]
    boss = [(-2.4, 0, 3, 2.6, 3, 6), (2.4, 0, 3, 2.6, 3, 6), (0, 0, 8.6, 8, 4.4, 5.6), (-5.4, 0, 8.6, 2.6, 3, 6.4),
            (5.4, 0, 8.6, 2.6, 3, 6.4), (0, -.4, 12.8, 3, 3, 3), (-2.1, 0, 14.8, .8, .9, 2.6), (2.1, 0, 14.8, .8, .9, 2.6)]
    figs.append(cubes('TLO_boss', boss, am, (0, 0, 0)))
    return figs


LIGHTS = [  # x, y, z, colour, watts in the renders, Roblox range / brightness
    (0, 101, 20, '#FF7A30', 26000, 36, 3.0), (0, 80, 10, '#FF8A48', 22000, 60, 2.0),            # in the mouth, under the face
    (46, 86, 9, '#FF8A48', 9000, 34, 1.3), (-46, 86, 9, '#FF8A48', 9000, 34, 1.3),              # the moat
    (76, 34, 34, '#BCC8E0', 30000, 52, 1.5), (-76, 34, 34, '#BCC8E0', 30000, 52, 1.5),          # cold on the smiths
    (84, -14, 32, '#BCC8E0', 20000, 48, 1.4), (-84, -14, 32, '#BCC8E0', 20000, 48, 1.4),
    (26, 64, 46, '#A9BCE0', 20000, 46, 1.2), (-26, 64, 46, '#A9BCE0', 20000, 46, 1.2),          # cold rim on the helm
]


def haze(m, dist=520.0, col='#454E62', st=.55):
    """The game's Atmosphere: every render material fades to a cool blue with distance."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = out.inputs['Surface'].links[0].from_socket
    cam = nt.nodes.new('ShaderNodeCameraData')
    e = nt.nodes.new('ShaderNodeMath')
    e.operation = 'MULTIPLY'
    e.inputs[1].default_value = -1 / dist
    x = nt.nodes.new('ShaderNodeMath')
    x.operation = 'EXPONENT'
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin(col), 1)
    em.inputs['Strength'].default_value = st
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cam.outputs['View Distance'], e.inputs[0])
    nt.links.new(e.outputs[0], x.inputs[0])
    nt.links.new(x.outputs[0], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(src, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])


GAME_LENS = 14.46       # Roblox FOV 70 degrees vertical at 16:9 on a 36 mm sensor
SHOTS = {
    '1': ((0, -72, 14), (0, 60, 17), GAME_LENS),                 # the entrance, game camera (0, 14, 62)
    '2': ((3, -33, 15), (0, 60, 17), GAME_LENS),                 # the fight camera
    '3': ((-46, -98, 96), (4, 34, 4), 19),                       # half flight from above (the dome hidden)
    '4': ((20, 26, 18), (-1, 110, 35), 26),                      # the Maw close up
    '5': ((40, 8, 18), (90, 50, 25), 28),                       # the smith, the chain, the pillar (check)
    '6': ((40, 6, 22), (106, 1, 20), 34),
    '7': ((66, 34, 34), (92, 45, 32), 34),
    '8': ((24, 78, 13), (16, 100, 8), 34),
}


def render(figs):
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '24'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.sample_clamp_indirect = 4
    r.threads_mode = 'FIXED'
    r.threads = int(arg('--threads', '2'))
    r.resolution_x, r.resolution_y = 1280, 720
    r.resolution_percentage = int(arg('--scale', '100'))
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = float(arg('--exposure', '0.3'))
    w = bpy.data.worlds.new('chlod')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*lin('#A8AFC0'), 1)
    bg.inputs['Strength'].default_value = float(arg('--ambient', '3.0'))
    nt = w.node_tree                                      # the camera sees darkness outside the hall
    lp, dark, mx = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeBackground'), nt.nodes.new('ShaderNodeMixShader')
    dark.inputs['Color'].default_value = (*lin('#0D1018'), 1)
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(dark.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD').inputs['Surface'])
    for m in bpy.data.materials:
        if m.use_nodes:
            if m.name in PAL and PAL[m.name][3]:              # glowing faces keep their hue under the lights
                m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
            haze(m)
    for x, y, z, c, e, rng, _ in LIGHTS:
        L = bpy.data.lights.new('pl', 'POINT')
        L.energy, L.color, L.shadow_soft_size = e, lin(c), 2.0
        L.use_nodes = True                                   # a Roblox PointLight ends at its Range
        t = L.node_tree
        em = next(n for n in t.nodes if n.type == 'EMISSION')
        q, mr = t.nodes.new('ShaderNodeLightPath'), t.nodes.new('ShaderNodeMapRange')
        mr.interpolation_type = 'SMOOTHSTEP'
        for i, v in ((1, rng * .5), (2, rng * 1.15), (3, 1.0), (4, 0.0)):
            mr.inputs[i].default_value = v
        t.links.new(q.outputs['Ray Length'], mr.inputs[0])
        t.links.new(mr.outputs[0], em.inputs['Strength'])
        o = bpy.data.objects.new('pl', L)
        o.location = (x, y, z)
        sc.collection.objects.link(o)
    sun = bpy.data.objects.new('gora', bpy.data.lights.new('gora', 'SUN'))        # cool top light (the game's Ambient)
    sun.data.energy, sun.data.color, sun.data.angle = 1.9, lin('#C0CAE0'), .5
    sun.rotation_euler = Euler((math.radians(38), 0, math.radians(-24)))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 2000
    sc.collection.objects.link(cam)
    sc.camera = cam
    out = arg('--out', HERE)
    for k in arg('--shots', '1234'):
        loc, tgt, lens = SHOTS[k]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        for o in bpy.data.objects:                       # the half flight looks through the dome
            if o.name.startswith(('TLO_kopula', 'azgor_luk', 'azgor_zwornik')):
                o.hide_render = k == '3'
        for o in figs:
            o.hide_render = (o.name == 'TLO_gracz' and k != '1') or (o.name == 'TLO_gracz_srodek' and k == '1') or k in '45678' and \
                o.name == 'TLO_boss'
        r.filepath = os.path.join(out, f'{VER}_{k}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', r.filepath, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in (maw, colossus, chains, pillars, forge_modules, ribs, pipes, floor_inlay, placement):
        f()
    sc = bpy.context.scene
    model = bpy.data.collections.new('MODEL')
    copies = bpy.data.collections.new('KOPIE')
    back = bpy.data.collections.new('TLO')
    for c in (model, copies, back):
        sc.collection.children.link(c)
    lines, uniq, total, pu, pt = [], 0, 0, 0, 0
    for g in sorted(PLACE):
        me = mesh_of(g)
        n = tris(me)
        k = len(PLACE[g])
        uniq += n
        total += n * k
        pu += len(me.materials)
        pt += len(me.materials) * k
        if k > 1 and len(me.materials) > 4:
            print('TOO MANY MATERIALS', g)
        lines.append('%-22s %5d x %2d = %6d  %s' % (me.name, n, k, n * k, ', '.join(m.name for m in me.materials)))
        if n > 5000:
            print('TOO BIG', g, n)
        for i, (loc, yaw, s) in enumerate(PLACE[g]):
            o = bpy.data.objects.new(me.name if i == 0 else f'{me.name}_{i + 1}', me)
            o.location = loc
            o.rotation_euler = (0, 0, math.radians(yaw))
            o.scale = (s, s, s)
            (model if i == 0 else copies).objects.link(o)
    head = f'tris_unique={uniq} tris_placed={total} meshes={len(PLACE)} parts_unique={pu} parts_placed={pt}'
    print(head, *lines, sep='\n')
    with open(os.path.join(HERE, f'{VER}_stats.txt'), 'w') as f:
        f.write('\n'.join([head] + lines) + '\n')
    with open(os.path.join(HERE, f'{VER}_ustawienie.json'), 'w') as f:       # game coordinates, yaw in degrees (CFrame.Angles Y)
        json.dump({PREFIX + g: [{'x': round(p[0], 2), 'y': round(p[2], 2), 'z': round(-p[1] - 10, 2),
                                 'yaw': round((yw + 180) % 360 - 180, 2), 'scale': s} for p, yw, s in PLACE[g]] for g in sorted(PLACE)},
                  f, indent=1)
    # contract check: nothing over 0.1 within r 50, only narrow things to 74, nothing under 28 hanging within r 80
    bpy.context.view_layer.update()
    for o in list(model.objects) + list(copies.objects):
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            r = math.hypot(p.x, p.y)
            if (r < 74 and .1 < p.z < 28) or (r < 80 and 12 < p.z < 28 and 'slup_zaru' not in o.name):
                print('CONTRACT', o.name, [round(q, 1) for q in p], round(r, 1))
                break
    bpy.ops.object.select_all(action='DESELECT')
    for o in model.objects:
        o.select_set(True)
    if '--no-glb' not in argv:
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VER + '.glb'), use_selection=True, export_yup=True,
                                  export_format='GLB', export_materials='EXPORT')
    if '--no-render' not in argv:
        render(tlo(back))


main()
