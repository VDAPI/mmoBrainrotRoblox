"""Przystań Rybaka v01 (swiat.przystan-rybaka): the fishing hamlet and wagon outpost on the shore of Młyński Staw in
Szepczące Łąki (PLAN.md §2 outposts, §9 "chata rybaka i pomost", §12: the Meadows fisher keeps the basic rod).

A safe, cosy outpost of about 110 x 96 studs including the water: the fisherman's thatched cottage with a porch and
a smokehouse, three neighbour cottages with gardens, a long jetty with a T head and four fishing spots (bench, rod
holder, bucket, lantern, carved fish sign), moored rowboats, a boathouse on piles with a boat inside and a slipway,
drying nets and fish racks, an eel weir of stakes and wattle with a wicker trap in the shallows, reeds and lily
pads, barrels, crates, lanterns, a notice board, and the wagon stop (shelter with the wagon-wheel sign, hitching
rail, trough, signpost) where the road from Wieś Młyńska arrives.

Units: 1 Blender unit = 1 stud. Origin: x 0 = jetty axis, y 0 = shore line at the jetty root, z 0 = water surface.
Land is -Y at z 3 (DZ; the bank drops to the water between y -7 and y -2), the pond is +Y. Jetty deck z 3.
Blender Z up, GLB Y up (game: x, z, -y). Flat colours, one material per colour (Meadows palette, wiatrak/posterunek).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--pct 100]

Writes <ver>.glb (all meshes share the origin; emissive faces in separate `*_swiatlo` meshes; marker cube
`world_fisher_haven_01__ref`) and <ver>_1.png (approach along the road past the wagon stop), <ver>_2.png (3/4 game
camera), <ver>_3.png (player eye on the jetty T head looking back, 5-stud figure), <ver>_4.png (orthographic plan
for the footprint); --shots 5678 adds close checks. Water, land, hills, trees and figures are render-only.
Renders with 1 thread (other modellers share the machine). Montage: python3 montage.py v01 "<tris>".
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
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_fisher_haven_01'

# ---------------------------------------------------------------- palette (Meadows: wiatrak, posterunek, port kit)
PAL = {
    # timber
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3B2A1F', 'stare': '#7E6A55', 'stare2': '#6A5B4B',
    'sloj': '#C9A574', 'pal': '#5E4A3A', 'mokry': '#2F332B', 'mech': '#4F6E3C', 'sadza': '#2E2621',
    # cottages: whitewash, thatch, red shingle, shutters, doors
    'tynk': '#D8CFBC', 'tynk2': '#C9BEA6', 'strzecha': '#A68C55', 'strzecha_l': '#7D6738', 'strzecha2': '#8C7444',
    'dachowka': '#7A3F2E', 'dachowka_l': '#552C21', 'dach': '#4B3A35', 'dach_l': '#362A26',
    'okiennice': '#2F4652', 'okiennice2': '#4F6B4A', 'drzwi': '#2E2017',
    # stone
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59',
    # boats, fishing
    'kadlub': '#5A3D28', 'kadlub2': '#43301F', 'pas': '#2F4652', 'lina': '#A8926A', 'siec': '#56625A',
    'korek': '#C78E4A', 'ryba': '#9EAAB0', 'ryba2': '#A8743A', 'wiklina': '#8A7048', 'czerwien': '#8C3A2A',
    'plotno': '#DCD0B2', 'papier': '#E8DEC4', 'papier2': '#D9C9A0', 'worek': '#B9A27A',
    'metal': '#1E1E22', 'zloto': '#C9A050', 'szczelina': '#1A1612', 'woda': '#3E6F7A',
    # plants (part of the place: reeds, lily pads, garden)
    'trzcina': '#7A8A4A', 'trzcina2': '#8E9A58', 'palka': '#5A3A24', 'lisc': '#4E7A3A', 'lisc2': '#5E8A44',
    'kwiat': '#E8D27A', 'kwiat2': '#E6C8D2', 'kapusta': '#7FA05A', 'siano': '#D2B060',
    # emissive
    'ogien': '#FFB35C', 'okno': '#F4B862', 'zar': '#FF6A1A',
}
EMIT = {'ogien': 1.6, 'okno': 1.4, 'zar': 1.6}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'zloto': 0.4}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_dirt': '#6E5C46', 'c_rut': '#5F5242',
       'c_sand': '#7E735C', 'c_mud': '#5A5040', 'c_rock': '#6A6862', 'c_oak': '#3B5E34', 'c_oak2': '#45693A',
       'c_birch': '#5E8040', 'c_trunk': '#3A2D22', 'c_bark': '#D9D4C8', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_snow': '#DCE5F0', 'c_man': '#3C4560', 'c_flower': '#D9C36A', 'c_field': '#8C8550', 'c_bed': '#24343C',
       'c_wall': '#7E7C78', 'c_okno': '#FFB35C'}

DZ = 3.0        # land / jetty deck level
WATER = 0.0
BED = -4.0      # pile feet


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group:material -> bmesh
BM = {}
G = 'pomosty'
LIGHTS = []   # (pos, watts, range, colour)


def bm(m):
    k = G + ':' + m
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
    def __init__(self, c, rz=0.0, s=1.0, rx=0.0):
        self.M = X() @ mtx(c, (rx, 0, rz)) @ Matrix.Scale(s, 4)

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
    # v02: a box standing on the deck / ground (bottom face flat at z DZ or z 0, facing down) has a hidden bottom
    bot = [vs[i].co for i in CUBE_F[0]]
    grounded = all(abs(p.z - bot[0].z) < 1e-3 for p in bot) and (abs(bot[0].z - DZ) < 0.02) and \
        (bot[1] - bot[0]).cross(bot[3] - bot[0]).z < 0
    for f in (CUBE_F[1:] if grounded else CUBE_F):
        b.faces.new([vs[i] for i in f])


def plank(m, x0, x1, y0, y1, z0, z1, along=None):
    """Box without its bottom face (deck planks lie on stringers). v02: with `along` given, also without the two
    faces that touch the neighbouring planks (hidden in the joints)."""
    b = bm(m)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    vs = [b.verts.new(X() @ Vector(p)) for p in v]
    skip = {'x': (CUBE_F[3], CUBE_F[5]), 'y': (CUBE_F[2], CUBE_F[4])}.get(along, ())
    for f in CUBE_F[1:]:
        if f not in skip:
            b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), rot)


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


def rope(a, b_, sag=0.4, t=0.12, m='lina'):
    a, b_ = Vector(a), Vector(b_)
    mid = (a + b_) / 2 - Vector((0, 0, sag))
    beam(m, a, mid, t)
    beam(m, mid, b_, t)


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


def ell(m, c, r, nr=8, ns=5, rot=(0, 0, 0)):
    pts = []
    for j in range(1, ns):
        th = math.pi * j / ns
        for i in range(nr):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nr
            pts.append((r[0] * math.sin(th) * math.cos(ph), r[1] * math.sin(th) * math.sin(ph), r[2] * math.cos(th)))
    pts += [(0, 0, r[2]), (0, 0, -r[2])]
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M=None):
    """Flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=X() @ (M if M is not None else Matrix.Identity(4)), verts=b.verts)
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


def loft(mats, secs, inward=(), caps=(None, None)):
    """Closed rings lofted along their order. mats[j] = material of edge j (ring point j -> j+1). Faces are wound
    outward from the ring centroid, except edges in `inward`. caps: material of the first / last ring cap."""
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
            if (nrm.dot(out) < 0) != (j in inward):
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


def lantern(c, size=1.0, watts=220, rng=18, chain=0.0):
    x, y, z = c
    s = size
    if chain:
        beam('metal', (x, y, z + 1.05 * s), (x, y, z + 1.05 * s + chain), 0.08)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    box('metal', (x, y, z + 0.5 * s), (0.82 * s, 0.82 * s, 0.12 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    LIGHTS.append((tuple(P((x, y, z))), watts * s * s, rng, (1.0, 0.66, 0.34)))


def lamp_post(x, y, h=8.0, arm=(0, 1)):
    """Timber post on the deck with an arm and a hanging lantern."""
    boxr('belki', x - 0.35, x + 0.35, y - 0.35, y + 0.35, DZ, DZ + h)
    ax, ay = x + arm[0] * 1.9, y + arm[1] * 1.9
    beam('belki', (x, y, DZ + h - 0.3), (ax, ay, DZ + h - 0.3), 0.3)
    beam('belki', (x, y, DZ + h - 1.6), (x + arm[0] * 1.0, y + arm[1] * 1.0, DZ + h - 0.4), 0.22)
    lantern((ax, ay, DZ + h - 1.6), 0.8, 200, 18, chain=0.0)


# ================================================================ boardwalk pieces
RR = random.Random(5)


def pile(x, y, top=DZ - 0.45, r=0.45, post=0.0):
    """Square-ish pile from the sea bed: four sides and a top (the bottom is buried, v02 budget)."""
    lean = (RR.uniform(-0.15, 0.15), RR.uniform(-0.15, 0.15))
    b = bm('pal' if RR.random() < 0.6 else 'stare2')
    lo = [b.verts.new(X() @ Vector((x + lean[0] + r * 1.25 * math.cos(a), y + lean[1] + r * 1.25 * math.sin(a), BED)))
          for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]
    hi = [b.verts.new(X() @ Vector((x + r * 1.05 * math.cos(a), y + r * 1.05 * math.sin(a), top + post)))
          for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]
    for i in range(4):
        j = (i + 1) % 4
        b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    b.faces.new(hi)
    if post:
        cyl('mokry', (x, y, top + post - 0.05), r * 1.2, 0.14, 4, r * 0.7)


def deck(x0, x1, y0, y1, along='x', step=6.0, posts=(), brace=False, z=DZ, pw_=3.3, edge_piles=(True, True)):
    """Plank deck on stringers and piles. along = the long axis; planks lie across it."""
    rr = random.Random(int(x0 * 7 + y0 * 13))
    th = 0.42
    if along == 'x':
        L0, L1, W0, W1 = x0, x1, y0, y1
    else:
        L0, L1, W0, W1 = y0, y1, x0, x1
    n = max(1, int(round((L1 - L0) / pw_)))
    pw = (L1 - L0) / n
    for i in range(n):
        a = L0 + i * pw + 0.04
        b_ = L0 + (i + 1) * pw - 0.04
        m = ('stare', 'deski', 'stare2', 'stare')[(i * 3 + rr.randint(0, 2)) % 4]
        zz = z + rr.uniform(-0.04, 0.04)
        e0 = W0 - rr.uniform(0.0, 0.25)
        e1 = W1 + rr.uniform(0.0, 0.25)
        if along == 'x':
            plank(m, a, b_, e0, e1, zz - th, zz, along='x')
        else:
            plank(m, e0, e1, a, b_, zz - th, zz, along='y')
    # stringers under the plank ends and a middle one on wide decks
    rows = [W0 + 0.5, W1 - 0.5] + ([(W0 + W1) / 2] if W1 - W0 > 9 else [])
    for w in rows:
        if along == 'x':
            boxr('belki', L0, L1, w - 0.35, w + 0.35, z - th - 0.7, z - th)
        else:
            boxr('belki', w - 0.35, w + 0.35, L0, L1, z - th - 0.7, z - th)
    # piles
    m = max(1, int(round((L1 - L0) / step)))
    sp = (L1 - L0) / m
    for k in range(m + 1):
        l = L0 + k * sp
        for j, w in enumerate(rows):
            if j == 2 or (j < 2 and not edge_piles[j]):
                continue
            p = 1.2 if (k in (0, m) and j < 2 and posts == 'ends') or ((k, j) in posts if isinstance(posts, tuple) else False) else 0
            if along == 'x':
                pile(l, w, z - th - 0.7, post=p)
            else:
                pile(w, l, z - th - 0.7, post=p)
        if brace and k < m and k % 2 == 0:
            for j, w in enumerate(rows[:2]):
                if not edge_piles[j] or (brace == 'sea' and j == 0):
                    continue
                if along == 'x':
                    beam('belki', (l, w, -0.3), (l + sp, w, z - th - 0.8), 0.28)
                else:
                    beam('belki', (w, l, -0.3), (w, l + sp, z - th - 0.8), 0.28)


def bollard(x, y, z=DZ):
    cyl('belki', (x, y, z), 0.45, 1.3, 6, 0.4)
    cyl('lina', (x, y, z + 0.55), 0.5, 0.35, 6)
    cyl('belki', (x, y, z + 1.3), 0.55, 0.2, 6, 0.3)


def rope_rail(pts, h=2.6, z=DZ):
    for i, (x, y) in enumerate(pts):
        cyl('belki', (x, y, z), 0.24, h, 5, 0.2)
        if i:
            px, py = pts[i - 1]
            rope((px, py, z + h - 0.3), (x, y, z + h - 0.3), 0.35, 0.13)


# ================================================================ building kit
def wall_box(m, x0, x1, y0, y1, z0, z1):
    """Box mounted on a wall: no back (+Y) face, which is hidden in the wall (v02 budget)."""
    b = bm(m)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    vs = [b.verts.new(X() @ Vector(p)) for p in v]
    for f in (CUBE_F[0], CUBE_F[1], CUBE_F[2], CUBE_F[3], CUBE_F[5]):
        b.faces.new([vs[i] for i in f])


def quad(m, a, b_, c, d):
    b = bm(m)
    b.faces.new([b.verts.new(X() @ Vector(p)) for p in (a, b_, c, d)])


def band(m, c, r, h, n=7):
    """Open ring band (no caps), e.g. a barrel hoop."""
    b = bm(m)
    x, y, z = c
    lo = [b.verts.new(X() @ Vector((x + r * math.cos(2 * math.pi * (i + 0.5) / n), y + r * math.sin(2 * math.pi * (i + 0.5) / n), z))) for i in range(n)]
    hi = [b.verts.new(X() @ Vector((x + r * math.cos(2 * math.pi * (i + 0.5) / n), y + r * math.sin(2 * math.pi * (i + 0.5) / n), z + h))) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        b.faces.new([lo[i], lo[j], hi[j], hi[i]])


def win(c, face, w=1.6, h=2.0, lit=True, shutters=True):
    rz = {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]
    with local(c, rz):
        wall_box('belki', -w / 2 - 0.25, w / 2 + 0.25, -0.2, 0.08, -h / 2 - 0.3, h / 2 + 0.22)
        b = bm('okno' if lit else 'drzwi')    # glass: one quad in front of the frame
        vs = [b.verts.new(X() @ Vector(p)) for p in ((-w / 2, -0.24, -h / 2), (w / 2, -0.24, -h / 2), (w / 2, -0.24, h / 2), (-w / 2, -0.24, h / 2))]
        b.faces.new(vs)
        quad('belki', (-0.1, -0.3, -h / 2), (0.1, -0.3, -h / 2), (0.1, -0.3, h / 2), (-0.1, -0.3, h / 2))   # flat glazing bars
        quad('belki', (-w / 2, -0.3, -0.1), (w / 2, -0.3, -0.1), (w / 2, -0.3, 0.1), (-w / 2, -0.3, 0.1))
        if shutters:
            for s in (-1, 1):
                xa, xb = sorted((s * (w / 2 + 0.3), s * (w / 2 + 0.3 + w * 0.5)))    # flat shutter boards (v02 budget)
                quad('okiennice', (xa, -0.2, -h / 2), (xb, -0.2, -h / 2), (xb, -0.2, h / 2), (xa, -0.2, h / 2))


def door(c, face, w=3.0, h=5.4, lamp=True):
    rz = {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]
    with local(c, rz):
        boxr('belki', -w / 2 - 0.35, w / 2 + 0.35, -0.25, 0.1, 0, h + 0.4)
        boxr('drzwi', -w / 2, w / 2, -0.38, -0.1, 0, h)
        for z in (h * 0.25, h * 0.75):
            wall_box('metal', -w / 2 + 0.1, 0.2, -0.46, -0.36, z, z + 0.22)
        if lamp:
            beam('metal', (w / 2 + 0.9, -0.1, h + 0.2), (w / 2 + 0.9, -1.2, h + 0.2), 0.14)
            lantern((w / 2 + 0.9, -1.1, h - 0.6), 0.6, 120, 14)


def roof(W, D, ez, rise, ov=1.2, mat='lupek', strip=None, rows=4, gable=None, barge=True):
    """Gabled roof in the current local frame, ridge along local Y, gables at +-Y. Eave line at z ez, |x| W/2."""
    strip = strip or mat + '_l'
    hw = W / 2 + ov
    hd = D / 2 + ov * 0.7
    slope = rise / (W / 2)
    ze = ez - ov * slope
    zr = ez + rise
    th = 0.4
    for s in (-1, 1):
        pts = []
        for y in (-hd, hd):
            pts += [(s * hw, y, ze), (0, y, zr), (s * hw, y, ze + th), (0, y, zr + th)]
        hull(mat, pts)
        for k in range(rows):
            t = (k + 0.4) / rows
            t2 = t - 0.5 / rows
            x1, z1 = s * hw * (1 - t), ze + (zr - ze) * t + th + 0.04
            x2, z2 = s * hw * (1 - t2), ze + (zr - ze) * t2 + th + 0.04
            hull(strip, [(x1, y, z1) for y in (-hd - 0.08, hd + 0.08)] + [(x2, y, z2 - 0.14) for y in (-hd - 0.08, hd + 0.08)]
                 + [(x1, y, z1 + 0.18) for y in (-hd - 0.08, hd + 0.08)])
    beam('belki', (0, -hd - 0.3, zr + 0.5), (0, hd + 0.3, zr + 0.5), 0.55)
    if barge:
        for y in (-hd - 0.12, hd + 0.12):
            for s in (-1, 1):
                beam('belki', (s * hw, y, ze + 0.1), (0, y, zr + 0.55), 0.32, 0.55)
    if gable:
        for y in (-D / 2, D / 2):
            prism(gable, [(-W / 2, ez), (0, ez + rise - 0.1), (W / 2, ez)], 0.3, mtx((0, y, 0)))


def chimney(x, y, z0, z1):
    boxr('kamien', x - 0.9, x + 0.9, y - 0.9, y + 0.9, z0, z1)
    boxr('kamien2', x - 1.1, x + 1.1, y - 1.1, y + 1.1, z1, z1 + 0.4)
    boxr('k_dark', x - 0.55, x + 0.55, y - 0.55, y + 0.55, z1 + 0.4, z1 + 0.8)


def frame_face(W, H, z0, face, posts=4, brace=True, rail=True):
    """Dark timber framing on a plaster wall face of a W-wide box centred in the local frame."""
    # face '-y' at y = -D/2 handled by caller via local frame: here the face lies at local y = 0, outward -Y
    for i in range(posts + 1):
        x = -W / 2 + i * W / posts
        wall_box('belki', x - 0.3, x + 0.3, -0.25, 0.05, z0, z0 + H)
    wall_box('belki', -W / 2 - 0.3, W / 2 + 0.3, -0.3, 0.05, z0 - 0.1, z0 + 0.5)
    wall_box('belki', -W / 2 - 0.3, W / 2 + 0.3, -0.3, 0.05, z0 + H - 0.5, z0 + H)
    if rail:
        wall_box('belki', -W / 2, W / 2, -0.22, 0.05, z0 + H * 0.5 - 0.2, z0 + H * 0.5 + 0.2)
    if brace:
        for s in (-1, 1):
            beam('belki', (s * (W / 2 - 0.3), -0.1, z0 + 0.4), (s * (W / 2 - W / posts + 0.3), -0.1, z0 + H * 0.5 - 0.2), 0.3, 0.5)


def on_face(W, D, face):
    """Local frame placed on a face of a W x D box: origin at the face centre (z 0), local -Y = outward."""
    if face == '-y':
        return local((0, -D / 2, 0), 0)
    if face == '+y':
        return local((0, D / 2, 0), math.pi)
    if face == '-x':
        return local((-W / 2, 0, 0), -math.pi / 2)
    return local((W / 2, 0, 0), math.pi / 2)

def barrel(c, s=1.0, m='drewno'):
    x, y, z = c
    pts = []
    for i in range(7):
        a = 2 * math.pi * (i + 0.5) / 7
        for (r, zz) in ((0.8, 0.0), (0.93, 0.9), (0.8, 1.8)):
            pts.append((x + r * s * math.cos(a), y + r * s * math.sin(a), z + zz * s))
    hull(m, pts)
    for zz in (0.22, 1.45):
        band('metal', (x, y, z + zz * s), 0.89 * s, 0.14 * s, 7)


def crate_(c, s=1.0, rz=0.0):
    with local(c, rz, s):
        boxr('deski', -0.9, 0.9, -0.9, 0.9, 0.2, 1.6)
        boxr('drewno', -0.96, 0.96, -0.96, 0.96, 0.0, 0.25)
        boxr('drewno', -0.96, 0.96, -0.96, 0.96, 1.55, 1.8)


def sack(c, r=0.0, s=1.0):
    x, y, z = c
    with local((x, y, z), r, s):
        hull('worek', [(sx * 0.72, sy * 0.5, 0.0) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.8, sy * 0.58, 0.45) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.55, sy * 0.4, 1.05) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 1.3)])


def basket(c, fish=True):
    x, y, z = c
    cyl('stare', (x, y, z), 0.7, 0.9, 7, 0.9)
    if fish:
        for k in range(3):
            a = k * 2.1
            fish_((x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), z + 0.95), a + 0.6, 0.55)


def fish_(c, rz, s=1.0, hang=False):
    with local(c, rz, s, rx=(math.pi / 2 if hang else 0)):
        hull('ryba', [(0, -1.0, 0), (0, 0.6, 0), (0.18, -0.1, 0), (-0.18, -0.1, 0), (0, -0.1, 0.32), (0, -0.1, -0.1)])
        hull('ryba', [(0, 0.5, 0), (0, 1.15, 0.3), (0, 1.15, -0.15), (0.05, 0.9, 0.05), (-0.05, 0.9, 0.05)])


def coil(c, r=0.8):
    x, y, z = c
    cyl('lina', (x, y, z), r, 0.3, 8)
    cyl('lina', (x, y, z + 0.3), r * 0.8, 0.25, 8)


def oar(a, b_):
    beam('deski', a, b_, 0.16)
    d = (Vector(b_) - Vector(a)).normalized()
    p = Vector(b_) - d * 0.9
    beam('deski', p, Vector(b_) + d * 0.6, 0.12, 0.6)


def rowboat(c, rz, L=7.0, B=2.6, oars=True, tilt=0.0):
    with local(c, rz, rx=tilt):
        T = [0.0, 0.15, 0.5, 0.85, 1.0]
        F = [0.55, 0.85, 1.0, 0.8, 0.12]
        ZT = [1.25, 1.1, 1.0, 1.15, 1.45]
        secs = []
        for t, f, zt in zip(T, F, ZT):
            y = -L / 2 + t * L
            w = B / 2 * f
            ins = min(0.18, w * 0.5)
            kz = -0.55 if 0 < t < 1 else -0.1
            secs.append([(-w, y, zt), (-w * 0.8, y, 0.1), (0, y, kz), (w * 0.8, y, 0.1), (w, y, zt),
                         (w - ins, y, zt), (w - ins, y, 0.05), (-(w - ins), y, 0.05), (-(w - ins), y, zt)])
        loft(['kadlub', 'kadlub2', 'kadlub2', 'kadlub', 'belki', 'deski', 'stare', 'deski', 'belki'], secs,
             inward={5, 6, 7}, caps=("kadlub", "kadlub"))
        boxr('pas', -B / 2 - 0.02, B / 2 + 0.02, -L * 0.3, L * 0.3, 0.7, 0.85)
        for y in (-L * 0.15, L * 0.2):
            boxr('deski', -B / 2 + 0.2, B / 2 - 0.2, y - 0.35, y + 0.35, 0.55, 0.75)
        if oars:
            oar((-B / 2 + 0.3, -0.6, 0.9), (B / 2 - 0.2, 2.6, 0.85))
            oar((B / 2 - 0.3, -0.8, 0.9), (-B / 2 + 0.2, 2.4, 0.95))


# ================================================================ ships
def net_rack(c, rz, L=6.0):
    with local(c, rz):
        for y in (-L / 2, L / 2):
            for s in (-1, 1):
                beam('stare2', (s * 1.4, y, 0), (0, y, 4.6), 0.25)
        beam('drewno', (0, -L / 2 - 0.3, 4.4), (0, L / 2 + 0.3, 4.4), 0.25)
        hull('siec', [(0, y, 4.45) for y in (-L / 2 + 0.3, L / 2 - 0.3)] + [(s * 0.95, y, 1.0 + 0.3 * (y > 0)) for s in (-1, 1) for y in (-L / 2 + 0.6, L / 2 - 0.6)]
             + [(s * 0.55, 0, 2.2) for s in (-1, 1)])
        for s in (-1, 1):
            for k in range(5):
                y = -L / 2 + 0.9 + k * (L - 1.8) / 4
                box('korek', (s * 0.98, y, 1.05 + 0.3 * (y > 0) * 0.5), (0.3, 0.45, 0.3))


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
    if name in ('zloto', 'braz'):
        p.inputs['Metallic'].default_value = 0.8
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
            me.materials.append(material(m, pal[m]))
        ob = bpy.data.objects.new(prefix + part, me)
        coll.objects.link(ob)
        objs.append(ob)
    BM.clear()
    return objs


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (0, -36.5, DZ + 0.5)     # on the promenade at the pier root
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
    stops = [(0.0, '#B9907E'), (0.04, '#9A93A8'), (0.12, '#5A6890'), (0.36, '#2A3560'), (1.0, '#141B33')]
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


def figure(fx, fy, fz=DZ, rz=0.0):
    M = mtx((fx, fy, fz), (0, 0, rz))
    for (x0, x1, y0, y1, z0, z1) in ((-0.55, -0.05, -0.3, 0.3, 0, 2.2), (0.05, 0.55, -0.3, 0.3, 0, 2.2),
                                     (-0.65, 0.65, -0.38, 0.38, 2.2, 4.0), (-1.0, -0.68, -0.3, 0.3, 2.0, 3.9),
                                     (0.68, 1.0, -0.3, 0.3, 2.0, 3.9), (-0.4, 0.4, -0.4, 0.4, 4.0, 5.0)):
        hull('c_man', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], M)



# ================================================================ Przystań Rybaka: kit additions
def at(c, rz=0.0):
    return local((c[0], c[1], 0), rz)


def thatch(W, D, ez, rise, ov=1.5):
    """Thick thatched gable roof in the current local frame: ridge along local Y, gables at +-Y, eaves at |x| W/2.
    Rolled eaves, two course steps, a rounded ridge with crossed liggers; whitewashed gable triangles."""
    hw = W / 2 + ov
    hd = D / 2 + ov * 0.75
    slope = rise / (W / 2)
    ze = ez - ov * slope
    zr = ez + rise
    th = 1.0
    for s in (-1, 1):
        pts = []
        for y in (-hd, hd):
            pts += [(s * hw, y, ze), (0, y, zr), (s * hw, y, ze + th), (0, y, zr + th)]
        hull('strzecha', pts)
        # rolled eave
        for (t0, t1, m, lift) in ((-0.15, 1.3, 'strzecha2', 0.28), (hw * 0.4, hw * 0.4 + 0.55, 'strzecha_l', 0.16),
                                  (hw * 0.7, hw * 0.7 + 0.5, 'strzecha_l', 0.16)):
            pp = []
            for y in (-hd - 0.12, hd + 0.12):
                for t in (t0, t1):
                    x, z = s * (hw - t), ze + t * slope
                    pp += [(x, y, z - 0.05), (x, y, z + th + lift)]
            hull(m, pp)
    # ridge roll + liggers
    log('strzecha2', (0, -hd - 0.25, zr + th - 0.25), (0, hd + 0.25, zr + th - 0.25), 0.85, 6)
    n = max(2, int(D / 2.6))
    for i in range(n + 1):
        y = -hd + 0.4 + i * (2 * hd - 0.8) / n
        for s in (-1, 1):
            beam('belki', (-1.25, y - s * 0.35, zr + th - 0.95), (1.25, y + s * 0.35, zr + th - 0.95), 0.14)
    for y in (-D / 2, D / 2):
        prism('tynk', [(-W / 2, ez), (0, ez + rise - 0.2), (W / 2, ez)], 0.3, mtx((0, y, 0)))
        sy = -1 if y < 0 else 1
        beam('belki', (0, y + sy * 0.2, ez), (0, y + sy * 0.2, ez + rise * 0.7), 0.35, 0.4)
        beam('belki', (-W / 2 + 0.3, y + sy * 0.2, ez + 0.2), (W / 2 - 0.3, y + sy * 0.2, ez + 0.2), 0.4, 0.4)


def flower_box(x, y, z, w=2.2):
    """Window box on a -Y wall at y (wall face), bottom z, with flowers."""
    boxr('deski', x - w / 2, x + w / 2, y - 0.8, y, z, z + 0.5)
    rr = random.Random(int(x * 13 + z * 7 + y))
    for k in range(int(w / 0.45)):
        xx = x - w / 2 + 0.3 + k * 0.45
        box(('kwiat', 'czerwien', 'kwiat2', 'lisc2')[rr.randint(0, 3)], (xx, y - 0.4, z + 0.72), (0.42, 0.42, 0.42),
            (0, 0, rr.uniform(0, 1)))


def bench(c, rz=0.0, L=3.2):
    with local(c, rz):
        boxr('deski', -L / 2, L / 2, -0.55, 0.55, 1.35, 1.6)
        for x in (-L / 2 + 0.4, L / 2 - 0.4):
            boxr('belki', x - 0.2, x + 0.2, -0.45, 0.45, 0.0, 1.35)


def bucket(c, fish=False):
    x, y, z = c
    cyl('drewno', (x, y, z), 0.45, 0.9, 7, 0.55)
    band('metal', (x, y, z + 0.6), 0.53, 0.12, 7)
    cyl('woda', (x, y, z + 0.8), 0.5, 0.02, 7)
    beam('metal', (x - 0.5, y, z + 0.9), (x, y, z + 1.4), 0.06)
    beam('metal', (x + 0.5, y, z + 0.9), (x, y, z + 1.4), 0.06)
    if fish:
        fish_((x + 0.05, y, z + 1.0), 0.6, 0.45)


def fence_wattle(a, b_, h=2.4):
    """Low wattle fence between points a and b (ground z DZ)."""
    a, b_ = Vector((a[0], a[1], DZ)), Vector((b_[0], b_[1], DZ))
    L = (b_ - a).length
    n = max(1, int(L / 2.2))
    for i in range(n + 1):
        p = a + (b_ - a) * (i / n)
        cyl('stare2', (p.x, p.y, DZ), 0.16, h + 0.3, 5)
    for z in (0.6, 1.3, 2.0):
        if z > h:
            continue
        beam('wiklina', (a.x, a.y, DZ + z), (b_.x, b_.y, DZ + z), 0.32, 0.14)


def cottage(c, rz, W, D, H=7.5, roofm='strzecha', rise=None, seed=1, chim=1, shutter='okiennice2', back_win=True):
    """Single-storey Meadows cottage, front (door) to local -Y: stone plinth, whitewashed walls with dark framing,
    thatch or red shingle roof gabled at +-X, lit windows with shutters and flower boxes."""
    rr = random.Random(seed)
    rise = rise or W * 0.48
    with at(c, rz), local((0, 0, DZ)):
        boxr('kamien2', -W / 2 - 0.15, W / 2 + 0.15, -D / 2 - 0.15, D / 2 + 0.15, 0, 0.9)
        boxr('tynk', -W / 2, W / 2, -D / 2, D / 2, 0.9, H)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W, D, f):
                frame_face(ww, H - 0.9, 0.9, f, posts=3 if ww > 9 else 2, brace=f in ('-y', '+y'), rail=f in ('-y', '+y'))
        with local((0, 0, 0), math.pi / 2):
            if roofm == 'strzecha':
                thatch(D, W, H, rise * D / W * 1.2)
            else:
                roof(D, W, H, rise * D / W * 1.25, ov=1.3, mat=roofm, gable='tynk', rows=4)
        # door, step, windows with boxes
        dx = -W / 4 + 0.3
        door((dx, -D / 2 - 0.15, 0), '-y', 2.8, 5.4, lamp=True)
        boxr('kamien', dx - 1.9, dx + 1.9, -D / 2 - 1.6, -D / 2 - 0.15, -0.1, 0.35)
        for x in (W / 4 + 0.2, ):
            win((x, -D / 2 - 0.02, 4.2), '-y', 1.9, 2.1, lit=True)
            with local((0, 0, 0), 0):
                pass
            boxr(shutter, x - 2.25, x - 1.3, -D / 2 - 0.12, -D / 2 - 0.02, 3.15, 5.25)
            boxr(shutter, x + 1.3, x + 2.25, -D / 2 - 0.12, -D / 2 - 0.02, 3.15, 5.25)
            flower_box(x, -D / 2 - 0.05, 2.55)
        for f, ww in (('-x', D), ('+x', D)):
            with on_face(W, D, f):
                win((0, -0.02, 4.2), '-y', 1.5, 1.8, lit=rr.random() < 0.7, shutters=False)
        if back_win:
            with on_face(W, D, '+y'):
                win((-W / 5, -0.02, 4.2), '-y', 1.6, 1.8, lit=True, shutters=False)
                win((W / 4, -0.02, 4.2), '-y', 1.6, 1.8, lit=rr.random() < 0.5, shutters=False)
        if chim:
            hx = (W / 2 - 1.3) * chim
            ztop = H + rise * D / W * 1.2 + (1.8 if roofm == 'strzecha' else 1.2)
            chimney(hx, D / 5, H - 0.5, ztop)
        # bench by the door
        bench((-W / 2 + 1.9 if dx > -W / 2 + 4 else dx + 3.5, -D / 2 - 1.2, 0), 0.0, 2.6)


def lamp_post_g(x, y, h=7.5, arm=(0, 1), z=DZ):
    """Timber post on the ground with an arm and a hanging lantern (stone foot)."""
    boxr('k_dark', x - 0.6, x + 0.6, y - 0.6, y + 0.6, z - 0.2, z + 0.5)
    boxr('belki', x - 0.3, x + 0.3, y - 0.3, y + 0.3, z + 0.5, z + h)
    ax, ay = x + arm[0] * 1.7, y + arm[1] * 1.7
    beam('belki', (x, y, z + h - 0.3), (ax, ay, z + h - 0.3), 0.28)
    beam('belki', (x, y, z + h - 1.5), (x + arm[0] * 0.9, y + arm[1] * 0.9, z + h - 0.4), 0.2)
    lantern((ax, ay, z + h - 1.5), 0.75, 190, 18)


def fish_sign(c, rz, s=1.0, m='deski'):
    """Carved wooden fish board (marks the fisher's things and the fishing spots)."""
    with local(c, rz, s):
        prism(m, [(-1.1, 0), (-0.5, 0.42), (0.5, 0.38), (0.95, 0.0), (0.5, -0.38), (-0.5, -0.42)], 0.16, mtx((0, 0, 0)))
        prism(m, [(0.85, 0), (1.45, 0.42), (1.45, -0.42)], 0.16, mtx((0, 0, 0)))
        box('belki', (-0.6, -0.1, 0.08), (0.16, 0.04, 0.16))


def net(p00, p10, p01, p11, nu=8, nv=5, sag=0.5, w=0.1, m='siec', floats=True):
    """Fishing net as a lattice of thin double-sided ribbons on a sagging bilinear sheet. p00/p10 = top edge."""
    P00, P10, P01, P11 = (Vector(p) for p in (p00, p10, p01, p11))

    def S(u, v):
        top = P00 + (P10 - P00) * u
        bot = P01 + (P11 - P01) * u
        q = top + (bot - top) * v
        q.z -= sag * math.sin(math.pi * u) * (0.3 + 0.7 * v)
        return q

    def ribbon(a, b_, off):
        bb = bm(m)
        vs = [bb.verts.new(X() @ q) for q in (a - off, b_ - off, b_ + off, a + off)]
        bb.faces.new(vs)
        bb.faces.new(list(reversed([bb.verts.new(X() @ q) for q in (a - off, b_ - off, b_ + off, a + off)])))
    k = 3
    for i in range(nu + 1):
        u = i / nu
        du = (S(min(1, u + 0.01), 0.5) - S(max(0, u - 0.01), 0.5)).normalized() * w
        for j in range(k):
            ribbon(S(u, j / k), S(u, (j + 1) / k), du)
    for j in range(nv + 1):
        v = j / nv
        dv = (S(0.5, min(1, v + 0.01)) - S(0.5, max(0, v - 0.01))).normalized() * w
        for i in range(4):
            ribbon(S(i / 4, v), S((i + 1) / 4, v), dv)
    if floats:
        for i in range(1, nu, 2):
            q = S(i / nu, 0.0)
            box('korek', (q.x, q.y, q.z - 0.1), (0.36, 0.36, 0.36))


def net_rack(c, rz, L=6.0):
    with local(c, rz):
        for y in (-L / 2, L / 2):
            for s in (-1, 1):
                beam('stare2', (s * 1.4, y, 0), (0, y, 4.6), 0.25)
        beam('drewno', (0, -L / 2 - 0.3, 4.4), (0, L / 2 + 0.3, 4.4), 0.25)
        for s in (-1, 1):
            net((s * 0.15, -L / 2 + 0.3, 4.3), (s * 0.15, L / 2 - 0.3, 4.3), (s * 1.0, -L / 2 + 0.5, 1.0), (s * 1.0, L / 2 - 0.5, 1.3),
                nu=int(L / 0.75), nv=5, sag=0.35, floats=False)
            for k in range(5):
                y = -L / 2 + 0.9 + k * (L - 1.8) / 4
                box('korek', (s * 1.02, y, 1.1 + 0.15 * (y > 0)), (0.3, 0.45, 0.3))


# ================================================================ fisherman's cottage + smokehouse
def fisher():
    global G
    G = 'rybak'
    W, D = 14.0, 10.0
    c = (-14.0, -23.0)
    cottage(c, math.pi, W, D, H=7.5, roofm='strzecha', rise=7.0, seed=31, chim=-1, shutter='okiennice')
    with at(c, math.pi), local((0, 0, DZ)):
        # lean-to porch along the front (facing the pond)
        for x in (-W / 2 + 0.6, -0.5, W / 2 - 0.6):
            boxr('belki', x - 0.3, x + 0.3, -D / 2 - 3.6, -D / 2 - 3.0, 0, 5.7)
        beam('belki', (-W / 2, -D / 2 - 3.3, 5.7), (W / 2, -D / 2 - 3.3, 5.7), 0.4)
        hull('dach', [(x, -D / 2 - 0.2, 6.35) for x in (-W / 2 - 0.4, W / 2 + 0.4)] + [(x, -D / 2 - 4.2, 5.55) for x in (-W / 2 - 0.4, W / 2 + 0.4)]
             + [(x, -D / 2 - 0.2, 6.65) for x in (-W / 2 - 0.4, W / 2 + 0.4)] + [(x, -D / 2 - 4.2, 5.85) for x in (-W / 2 - 0.4, W / 2 + 0.4)])
        for k in range(5):
            y = -D / 2 - 0.6 - k * 0.8
            hull('dach_l', [(x, y, 6.62 - (k * 0.8 + 0.4) * 0.2) for x in (-W / 2 - 0.45, W / 2 + 0.45)]
                 + [(x, y - 0.4, 6.62 - (k * 0.8 + 0.8) * 0.2 - 0.12) for x in (-W / 2 - 0.45, W / 2 + 0.45)]
                 + [(x, y, 6.8 - (k * 0.8 + 0.4) * 0.2) for x in (-W / 2 - 0.45, W / 2 + 0.45)])
        # porch floor boards
        for k in range(6):
            x0 = -W / 2 + k * W / 6
            boxr(('deski', 'stare')[k % 2], x0 + 0.05, x0 + W / 6 - 0.05, -D / 2 - 3.9, -D / 2 - 0.1, 0.0, 0.3)
        # hanging lanterns under the porch, carved fish sign, gold pike over the door
        lantern((W / 2 - 2.2, -D / 2 - 3.1, 4.6), 0.7, 170, 16)
        beam('metal', (W / 2 - 2.2, -D / 2 - 3.1, 5.25), (W / 2 - 2.2, -D / 2 - 3.1, 5.6), 0.07)
        beam('metal', (-W / 4 + 0.3, -D / 2 - 3.3, 5.6), (-W / 4 + 0.3, -D / 2 - 3.3, 5.0), 0.07)
        fish_sign((-W / 4 + 0.3, -D / 2 - 3.3, 4.5), 0, 1.3, 'zloto')
        # nets and floats on the wall, crossed oars, baskets, a coil
        with on_face(W, D, '+x'):
            net((-3.4, -0.3, 6.7), (3.4, -0.3, 6.7), (-2.6, -0.5, 2.0), (2.6, -0.5, 2.4), nu=9, nv=6, sag=0.9)
            for k in range(6):
                box('korek', (-3.0 + k * 1.2, -0.4, 6.4 - 0.25 * (k % 2)), (0.4, 0.4, 0.5))
        beam('deski', (W / 2 - 4.2, -D / 2 - 0.5, 0.2), (W / 2 - 3.2, -D / 2 - 0.5, 5.4), 0.18, 0.22)
        beam('deski', (W / 2 - 3.0, -D / 2 - 0.5, 0.2), (W / 2 - 4.0, -D / 2 - 0.5, 5.4), 0.18, 0.22)
        basket((-W / 2 + 1.3, -D / 2 - 2.4, 0.3))
        basket((-W / 2 + 2.6, -D / 2 - 2.9, 0.3), fish=False)
        coil((W / 2 - 1.2, -D / 2 - 1.4, 0.3), 0.7)
        barrel((W / 2 + 1.4, -D / 2 + 0.3, 0.0))
        barrel((W / 2 + 1.5, -D / 2 + 2.3, 0.0), 0.9)
        # woodpile against the back wall
        for row in range(3):
            for k in range(9 - row):
                x = -W / 2 + 2.0 + k * 0.8 + row * 0.4
                log('drewno', (x, D / 2 + 0.3, 0.35 + row * 0.66), (x, D / 2 + 2.0, 0.35 + row * 0.66), 0.34, 5)
                cyl('sloj', (x, D / 2 + 2.0, 0.35 + row * 0.66), 0.27, 0.05, 5, rot=(-math.pi / 2, 0, 0))
    # garden with a wattle fence behind the cottage (land side, -Y)
    gx0, gx1, gy0, gy1 = -22.0, -6.0, -40.0, -30.5
    fence_wattle((gx0, gy1), (gx0, gy0))
    fence_wattle((gx0, gy0), (gx1, gy0))
    fence_wattle((gx1, gy0), (gx1, gy1 - 1.5))
    rr = random.Random(77)
    for i in range(3):
        y = gy0 + 1.8 + i * 2.6
        boxr('c_mud' if False else 'palka', gx0 + 1.2, gx1 - 1.2, y - 0.7, y + 0.7, DZ - 0.05, DZ + 0.25)
        for k in range(6):
            x = gx0 + 2.0 + k * 2.4
            if i == 1:
                ell('kapusta', (x, y, DZ + 0.6), (0.65, 0.65, 0.45), 6, 3)
            else:
                for j in range(3):
                    hull('lisc2', [(x + 0.2 * j - 0.25, y - 0.15, DZ + 0.25), (x + 0.2 * j - 0.05, y + 0.15, DZ + 0.25),
                                   (x + 0.2 * j - 0.15 + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3), DZ + 1.3)])


def smokehouse():
    global G
    G = 'wedzarnia'
    W, D, H = 6.5, 6.0, 6.0
    with at((-31.5, -21.0), math.pi + 0.08), local((0, 0, DZ)):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, 0, 2.2)
        boxr('sadza', -W / 2 + 0.1, W / 2 - 0.1, -D / 2 + 0.1, D / 2 - 0.1, 2.2, H)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W - 0.2, D - 0.2, f):
                for i in range(int(ww / 1.1)):
                    x = -ww / 2 + 0.6 + i * 1.1
                    wall_box(('drewno', 'belki')[i % 2], x - 0.08, x + 0.08, -0.12, 0.02, 2.3, H - 0.1)
                wall_box('belki', -ww / 2, ww / 2, -0.25, 0.05, 2.1, 2.5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * W / 2 - 0.35, sx * W / 2 + 0.35, sy * D / 2 - 0.35, sy * D / 2 + 0.35, 0, H)
        roof(W, D, H, 3.4, ov=0.9, mat='dach', gable='sadza', rows=3)
        # louvred smoke vent on the ridge
        boxr('sadza', -0.9, 0.9, -D / 2 + 0.8, D / 2 - 0.8, H + 3.0, H + 4.4)
        for y in (-D / 2 + 1.4, 0, D / 2 - 1.4):
            boxr('szczelina', -0.95, 0.95, y - 0.35, y + 0.35, H + 3.4, H + 4.1)
        with local((0, 0, H + 4.3), 0):
            roof(1.8, D - 1.6, 0, 0.9, ov=0.45, mat='dach', rows=1, barge=False)
        # open doorway: dark inside, rows of smoked fish, glowing embers on the floor
        boxr('belki', -1.9, 1.9, -D / 2 - 0.3, -D / 2 + 0.1, 0, 4.9)
        boxr('szczelina', -1.5, 1.5, -D / 2 - 0.35, -D / 2 + 0.2, 0, 4.5)
        with local((-1.5, -D / 2 - 0.3, 0), 1.1):
            boxr('drzwi', 0, 2.9, -0.15, 0.15, 0.05, 4.4)
            boxr('belki', 0.2, 2.7, -0.25, -0.15, 1.0, 1.3)
            boxr('belki', 0.2, 2.7, -0.25, -0.15, 3.3, 3.6)
        for z in (2.6, 3.9):
            beam('belki', (-1.4, -D / 2 - 0.45, z + 0.3), (1.4, -D / 2 - 0.45, z + 0.3), 0.12)
            for k in range(5):
                fish_((-1.1 + k * 0.55, -D / 2 - 0.45, z - 0.45), math.pi / 2, 0.5, hang=True)
        box('zar', (0, -D / 2 + 0.05, 0.25), (2.0, 0.3, 0.5))
        LIGHTS.append((tuple(P((0, -D / 2 - 0.8, 0.8))), 90, 10, (1.0, 0.45, 0.15)))
        # side: chopped wood and a stump
        for row in range(3):
            for k in range(6 - row):
                y = -D / 2 + 0.8 + k * 0.85 + row * 0.42
                log('drewno', (W / 2 + 0.3, y, 0.35 + row * 0.66), (W / 2 + 2.0, y, 0.35 + row * 0.66), 0.36, 5)
                cyl('sloj', (W / 2 + 2.0, y, 0.35 + row * 0.66), 0.29, 0.05, 5, rot=(0, math.pi / 2, 0))
        log('drewno', (W / 2 + 2.0, -D / 2 - 1.6, 0), (W / 2 + 2.0, -D / 2 - 1.6, 1.2), 0.6, 7)
        cyl('sloj', (W / 2 + 2.0, -D / 2 - 1.6, 1.2), 0.52, 0.05, 7)


def fish_rack(c, rz, L=6.0, rows=3, n=6, seed=1):
    """Drying rack: two A-frame ends, horizontal poles with fish hung by the tail."""
    rr = random.Random(seed)
    with at(c, rz), local((0, 0, DZ)):
        for x in (-L / 2, L / 2):
            for s in (-1, 1):
                beam('stare2', (x, s * 1.3, 0), (x, 0, 5.4), 0.24)
            beam('stare2', (x, -0.9, 1.6), (x, 0.9, 1.6), 0.18)
        beam('drewno', (-L / 2 - 0.4, 0, 5.2), (L / 2 + 0.4, 0, 5.2), 0.22)
        for r in range(rows):
            z = 2.2 + r * 1.05
            yy = (r - (rows - 1) / 2) * 0.55
            beam('drewno', (-L / 2, yy, z + 0.8), (L / 2, yy, z + 0.8), 0.14)
            for k in range(n):
                x = -L / 2 + 0.6 + k * (L - 1.2) / (n - 1)
                fish_((x, yy, z), math.pi / 2 + rr.uniform(-0.2, 0.2), rr.uniform(0.45, 0.6), hang=True)
        # fish hang as `ryba` (fresh) on the lower row; smoked colour on others is set by fish_ material swap
    del rr


def fish_(c, rz, s=1.0, hang=False, m='ryba'):
    with local(c, rz, s, rx=(math.pi / 2 if hang else 0)):
        hull(m, [(0, -1.0, 0), (0, 0.6, 0), (0.18, -0.1, 0), (-0.18, -0.1, 0), (0, -0.1, 0.32), (0, -0.1, -0.1)])
        hull(m, [(0, 0.5, 0), (0, 1.15, 0.3), (0, 1.15, -0.15), (0.05, 0.9, 0.05), (-0.05, 0.9, 0.05)])


# ================================================================ neighbour cottages
def neighbours():
    global G
    G = 'dom1'
    cottage((-47.0, -38.0), math.pi - 0.25, 12.0, 9.0, H=7.2, roofm='strzecha', rise=6.2, seed=41, chim=1)
    with at((-47.0, -38.0), math.pi - 0.25):
        # little garden with cabbages and a gate in front of it (towards the pond)
        for (a, b_) in (((-8.0, 6.5), (-8.0, 14.0)), ((-8.0, 14.0), (2.5, 14.0)), ((5.5, 14.0), (8.0, 14.0)), ((8.0, 14.0), (8.0, 6.5))):
            fence_wattle(a, b_, 2.0)
        for k in range(3):
            for j in range(4):
                ell('kapusta', (-6.0 + j * 2.2, 8.4 + k * 2.0, DZ + 0.5), (0.6, 0.6, 0.42), 6, 3)
    G = 'dom2'
    cottage((-6.0, -50.0), math.pi / 2 + 0.1, 11.0, 8.5, H=7.2, roofm='dachowka', rise=5.6, seed=42, chim=-1, shutter='okiennice')
    G = 'dom3'
    cottage((46.0, -26.0), -math.pi / 2 + 0.15, 12.0, 9.0, H=7.4, roofm='strzecha', rise=6.4, seed=43, chim=1, shutter='czerwien')
    with at((46.0, -26.0), -math.pi / 2 + 0.15):
        # beehive-free cosiness: a bench, a well-sweep for the pond water? keep it simple: a rain barrel and a cart
        barrel((6.6, -3.0, DZ), 1.0)
        barrel((6.9, -1.0, DZ), 0.85)
    # clothes line between the fisher's cottage and the smokehouse
    G = 'rekwizyty'
    a, b_ = Vector((-24.5, -31.0, DZ)), Vector((-37.0, -30.0, DZ))
    for p in (a, b_):
        cyl('stare2', (p.x, p.y, DZ), 0.2, 6.0, 5)
    beam('lina', (a.x, a.y, DZ + 5.6), ((a.x + b_.x) / 2, (a.y + b_.y) / 2, DZ + 5.1), 0.06)
    beam('lina', ((a.x + b_.x) / 2, (a.y + b_.y) / 2, DZ + 5.1), (b_.x, b_.y, DZ + 5.6), 0.06)
    for k, (t, w, h, m) in enumerate(((0.18, 1.6, 2.2, 'plotno'), (0.38, 1.4, 1.6, 'okiennice'), (0.6, 2.0, 2.6, 'plotno'),
                                      (0.8, 1.2, 1.4, 'czerwien'))):
        p = a + (b_ - a) * t
        sag = 0.5 * (1 - abs(t - 0.5) * 2) + 0.0
        zt = DZ + 5.6 - sag
        d = (b_ - a).normalized()
        q0, q1 = p - d * w / 2, p + d * w / 2
        quad(m, (q0.x, q0.y, zt - h), (q1.x, q1.y, zt - h), (q1.x, q1.y, zt), (q0.x, q0.y, zt))
        quad(m, (q1.x, q1.y, zt - h), (q0.x, q0.y, zt - h), (q0.x, q0.y, zt), (q1.x, q1.y, zt))


# ================================================================ jetty with T head and fishing spots
SPOTS = []   # (name, x, y, facing)


def fishing_spot(name, c, rz):
    """Spot marker on the deck at c, local +Y = towards the water: bench, rod holder with a rod and a line, bucket,
    a lantern post with a carved fish board."""
    x, y = c
    SPOTS.append((name, x, y, rz))
    with local((x, y, DZ), rz):
        bench((0, -1.2, 0), 0.0, 3.0)
        # rod holder: forked stake; the rod rests over the water
        boxr('belki', 1.9, 2.3, 0.6, 1.0, -0.6, 1.6)
        beam('belki', (2.1, 0.8, 1.6), (2.45, 0.8, 2.2), 0.14)
        beam('belki', (2.1, 0.8, 1.6), (1.75, 0.8, 2.2), 0.14)
        beam('drewno', (2.3, -1.6, 0.4), (2.0, 7.2, 4.6), 0.12)
        cyl('metal', (2.25, -0.6, 0.8), 0.2, 0.4, 5, rot=(math.radians(-64), 0, 0))
        beam('lina', (2.0, 7.2, 4.6), (2.0, 7.4, -0.15 - DZ + DZ * 0), 0.03)
        cyl('czerwien', (2.0, 7.4, -DZ - 0.1), 0.22, 0.35, 6)
        cyl('papier', (2.0, 7.4, -DZ + 0.22), 0.16, 0.25, 6, 0.04)
        bucket((-1.6, 0.3, 0), fish=True)
        # lantern post with the fish board
        boxr('belki', -2.4, -2.0, 0.8, 1.2, -0.6, 4.6)
        beam('belki', (-2.2, 1.0, 4.4), (-2.2, 2.1, 4.4), 0.18)
        beam('metal', (-2.2, 2.0, 4.4), (-2.2, 2.0, 4.05), 0.06)
        lantern((-2.2, 2.0, 3.45), 0.6, 120, 14)
        fish_sign((-2.2, 0.75, 2.9), 0.0, 0.9)


def jetty():
    global G
    G = 'pomost'
    # shore abutment: stone blocks and a log revetment along the bank around the jetty root
    boxr('kamien', -4.2, 4.2, -9.0, -3.5, -1.0, DZ - 0.42)
    for x in (-4.0, 4.0):
        rock('kamien2', (x, -4.0, 0.6), (1.4, 1.2, 1.2), 300 + int(x), 9)
    for i in range(14):
        x = -26.0 + i * 1.6 if i < 7 else 7.0 + (i - 7) * 1.6
        if -5 < x < 5:
            continue
        log('pal', (x, -5.2, -1.5), (x, -5.2, DZ - 0.1), 0.3, 5)
    for (x0, x1) in ((-26.3, -5.0), (5.0, 17.4)):
        beam('stare2', (x0, -5.5, DZ - 0.5), (x1, -5.5, DZ - 0.5), 0.36, 0.3)
        beam('stare2', (x0, -5.5, DZ - 1.4), (x1, -5.5, DZ - 1.4), 0.36, 0.3)
    # the long jetty and the T head
    deck(-2.6, 2.6, -8.0, 28.0, along='y', step=6.0, posts='ends', brace=False)
    deck(-15.0, 15.0, 28.0, 35.0, along='x', step=6.0, posts='ends', brace='sea')
    # side landing (spot D) and the boat landing west
    deck(2.6, 8.6, 13.0, 18.5, along='x', step=6.0, posts='ends', edge_piles=(True, True))
    deck(-7.0, -2.6, 4.0, 8.0, along='x', step=6.0, edge_piles=(True, True))
    # ladders down to the water
    for (x, y, rz) in ((-7.0, 6.0, -math.pi / 2), (8.6, 15.7, math.pi / 2), (-15.0, 31.5, -math.pi / 2)):
        with local((x, y, 0), rz):
            for s in (-1, 1):
                boxr('belki', s * 0.75 - 0.12, s * 0.75 + 0.12, -0.35, -0.1, -1.5, DZ + 1.4)
            for k in range(5):
                boxr('stare', -0.7, 0.7, -0.33, -0.12, -0.8 + k * 0.85, -0.65 + k * 0.85)
    # bollards, coils, lamp posts
    for (x, y) in ((-2.0, 2.0), (-2.0, 12.0), (-6.4, 4.6), (2.0, 23.0), (-14.2, 28.8), (14.2, 28.8)):
        bollard(x, y)
    coil((-1.2, 3.6, DZ), 0.65)
    lamp_post(2.2, -6.0, 7.5, (0, 1))
    lamp_post(-2.2, 10.0, 7.5, (-1, 0))
    lamp_post(2.2, 26.0, 7.5, (1, 0))
    # fishing spots: T-head west end, T-head middle, T-head east end, side landing
    fishing_spot('A', (-11.0, 33.2), 0.0)
    fishing_spot('B', (1.5, 33.2), 0.0)
    fishing_spot('C', (11.5, 33.2), 0.0)
    fishing_spot('D', (6.6, 16.8), -math.pi / 2)
    # crates, barrels, eel pots on the jetty
    crate_((-1.2, 30.0, DZ), 0.8, 0.3)
    barrel((-13.6, 30.0, DZ), 0.8)
    barrel((13.4, 30.0, DZ), 0.8)
    for k in range(3):
        cyl('wiklina', (-7.5 + k * 1.3, 29.2, DZ), 0.55, 1.8, 7, 0.4)
        band('belki', (-7.5 + k * 1.3, 29.2, DZ + 0.4), 0.55, 0.12, 7)


def boathouse():
    global G
    G = 'szopa'
    W, D, H = 12.0, 22.0, 7.5
    cx, cy = 30.0, -1.0   # y -12..10: back on the land, front over the water
    with local((cx, cy, 0), 0):
        z0 = 0.8
        # piles under the sides, side walkways inside, plank walls on three sides, open water gate to +Y
        for y in (-8.0, -3.0, 2.0, 7.0, 10.5):
            for x in (-W / 2, W / 2, -W / 2 + 2.4, W / 2 - 2.4):
                pile(x, y, DZ - 1.1)
        for s in (-1, 1):
            boxr('belki', s * W / 2 - s * 2.6, s * W / 2, -D / 2, D / 2, DZ - 1.1, DZ - 0.4)
            for k in range(8):
                y0 = -D / 2 + k * D / 8
                plank(('deski', 'stare')[k % 2], min(s * W / 2, s * (W / 2 - 2.6)), max(s * W / 2, s * (W / 2 - 2.6)),
                      y0 + 0.04, y0 + D / 8 - 0.04, DZ - 0.4, DZ)
        boxr('stare', -W / 2, W / 2, -D / 2, -D / 2 + 2.4, DZ - 0.4, DZ)
        for s in (-1, 1):
            boxr('stare2', s * W / 2 - 0.25, s * W / 2 + 0.25, -D / 2, D / 2, z0, DZ + H)
            with on_face(W + 0.5, D, '+x' if s > 0 else '-x'):
                for i in range(int(D / 1.4)):
                    x = -D / 2 + 0.6 + i * 1.4
                    if i % 3 != 1:
                        wall_box(('deski', 'stare')[i % 2], x - 0.5, x + 0.5, -0.1, 0.02, z0 + 0.2, DZ + H - 0.3)
                wall_box('belki', -D / 2, D / 2, -0.3, 0.05, DZ + H - 0.6, DZ + H)
                wall_box('belki', -D / 2, D / 2, -0.3, 0.05, DZ - 0.2, DZ + 0.4)
                win((-3.0, -0.02, DZ + 4.5), '-y', 1.4, 1.4, lit=True, shutters=False)
        boxr('stare2', -W / 2, W / 2, -D / 2 - 0.25, -D / 2 + 0.25, DZ - 1.0, DZ + H)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * W / 2 - 0.45, sx * W / 2 + 0.45, sy * D / 2 - 0.45, sy * D / 2 + 0.45, -1.0, DZ + H)
        roof(W + 0.5, D, DZ + H, 5.6, ov=1.3, mat='dachowka', gable='deski', rows=5)
        # water gate frame, lintel beam, the carved fish and crossed oars on the gable, a lantern
        boxr('belki', -W / 2, W / 2, D / 2 - 0.35, D / 2 + 0.25, DZ + H - 1.2, DZ + H)
        fish_sign((0, D / 2 + 0.45, DZ + H + 2.0), math.pi, 1.6)
        oar((-2.6, D / 2 + 0.4, DZ + H + 0.3), (2.0, D / 2 + 0.4, DZ + H + 3.8))
        oar((2.6, D / 2 + 0.4, DZ + H + 0.3), (-2.0, D / 2 + 0.4, DZ + H + 3.8))
        beam('metal', (W / 2 - 1.2, D / 2 + 0.2, DZ + H - 1.3), (W / 2 - 1.2, D / 2 + 1.2, DZ + H - 1.3), 0.12)
        lantern((W / 2 - 1.2, D / 2 + 1.1, DZ + H - 2.2), 0.7, 160, 16)
        # back door from the land
        door((2.0, -D / 2 - 0.25, DZ), '-y', 3.0, 5.4, lamp=True)
        # a boat inside, a hanging net and oars on the wall, a rack of crates
        rowboat((0, 3.0, 0.0), 0.0, 7.2, 2.7, oars=True)
        net((-W / 2 + 0.5, -6.0, DZ + 6.5), (-W / 2 + 0.5, 2.0, DZ + 6.5), (-W / 2 + 0.7, -5.0, DZ + 2.2), (-W / 2 + 0.7, 1.0, DZ + 2.6), nu=9, nv=5, sag=1.0)
        crate_((W / 2 - 1.3, -8.0, DZ), 0.8, 0.1)
        crate_((W / 2 - 1.3, -6.4, DZ), 0.75, -0.2)
        # slipway: inclined timber rails from the land into the water beside the boathouse (west side)
        for x in (-W / 2 - 3.4, -W / 2 - 1.4):
            beam('belki', (x, -14.0, DZ + 0.1), (x, 8.0, -1.6), 0.4, 0.5)
        for k in range(7):
            y = -12.0 + k * 3.0
            z = DZ + 0.1 - (y + 14.0) / 22.0 * 4.7
            beam('stare', (-W / 2 - 4.2, y, z - 0.25), (-W / 2 - 0.6, y, z - 0.25), 0.3, 0.5)
    # an upturned boat on trestles on the bank and the boat on the slipway
    G = 'lodzie'
    for y in (-15.0, -11.0):
        for x in (14.0, 19.0):
            pass
    with local((17.0, -14.5, DZ), 0.35):
        for y in (-2.0, 2.0):
            for s in (-1, 1):
                beam('belki', (s * 1.4, y, 0), (s * 0.4, y, 2.2), 0.22)
            beam('belki', (-1.2, y, 2.1), (1.2, y, 2.1), 0.22)
        rowboat((0, 0, 3.6), 0.0, 6.6, 2.6, oars=False, tilt=math.pi)
    rowboat((cx - W / 2 - 2.4, -3.5, 1.2), 0.0, 6.6, 2.5, oars=False, tilt=0.12)
    # moored at the jetty and at the weir
    rowboat((-9.6, 6.0, 0.0), -math.pi / 2 + 0.1, 6.8, 2.6)
    rowboat((-5.6, 16.0, 0.0), 0.08, 6.4, 2.5, oars=False)
    rowboat((-30.0, 12.5, 0.0), 0.7, 6.0, 2.4, oars=False)
    G = 'pomost'
    rope((-6.4, 4.6, DZ + 1.0), (-9.6, 8.6, 1.3), 0.6, 0.08)
    rope((-2.0, 12.0, DZ + 1.0), (-5.6, 13.0, 1.3), 0.6, 0.08)


# ================================================================ eel weir, reeds, lily pads, nets, racks
def weir():
    global G
    G = 'jaz'
    rr = random.Random(21)
    apex = Vector((-38.0, 18.0))
    for start in (Vector((-49.0, 3.0)), Vector((-27.5, 3.5))):
        L = (apex - start).length
        n = int(L / 1.7)
        pts = []
        for i in range(n + 1):
            p = start + (apex - start) * (i / n)
            if i == n:
                p = apex + (start - apex).normalized() * 1.2
            h = 1.4 + rr.uniform(0, 0.7)
            pts.append((p, h))
            log('pal', (p.x, p.y, BED), (p.x + rr.uniform(-0.1, 0.1), p.y, h), 0.2, 5)
        for i in range(1, len(pts)):
            (p0, _), (p1, _) = pts[i - 1], pts[i]
            for k, z in enumerate((0.15, 0.55, 0.95)):
                off = 0.1 if (i + k) % 2 else -0.1
                beam('wiklina', (p0.x + off, p0.y, z), (p1.x - off, p1.y, z), 0.3, 0.16)
    # the wicker fyke trap at the apex, half in the water, tied to two marker poles with red rags
    a, b_ = Vector((apex.x, apex.y - 0.6, 0.1)), Vector((apex.x, apex.y + 6.0, 0.1))
    log('wiklina', a, b_, 1.2, 8, r2=0.3)
    cyl('szczelina', (a.x, a.y - 0.05, a.z), 1.0, 0.1, 8, rot=(math.pi / 2, 0, 0))
    for t in (0.15, 0.45, 0.75):
        p = a + (b_ - a) * t
        r = 1.2 + (0.3 - 1.2) * t + 0.08
        cyl('drewno', (p.x, p.y + 0.1, p.z), r + 0.06, 0.3, 8, rot=(math.pi / 2, 0, 0))
    for x in (apex.x - 1.8, apex.x + 1.8):
        log('pal', (x, apex.y + 4.0, BED), (x, apex.y + 4.0, 3.2), 0.16, 5)
        hull('czerwien', [(x, apex.y + 4.0, 3.0), (x + 0.1, apex.y + 4.9, 2.6), (x, apex.y + 4.0, 2.2), (x + 0.1, apex.y + 4.6, 2.2)])
    # stacked eel pots and a plank to stand on at the bank
    for k in range(4):
        with local((-44.5 + k * 1.4, -9.0 - (k % 2) * 0.6, DZ), 0.4):
            log('wiklina', (0, 0, 0.55), (0, 2.2, 0.55), 0.55, 7, r2=0.25)
    G = 'brzeg'


def reeds_lilies():
    global G
    G = 'brzeg'
    rr = random.Random(5)
    clumps = [(-54, -1), (-51, 3), (-47, -2), (-43, 1.5), (-34, -2), (-31, 1), (-24, -1.5), (-20, 2), (-16, -2),
              (12, -2), (15, 1), (39, 2), (43, -1), (47, 2.5), (51, -1), (54, 3), (-55, 8), (52, 9),
              (-40, 26), (-22, 22), (46, 20), (38, 26)]
    for (cx, cy) in clumps:
        for k in range(11):
            a = rr.uniform(0, 2 * math.pi)
            d = rr.uniform(0, 1.6)
            bx, by = cx + d * math.cos(a), cy + d * math.sin(a)
            h = rr.uniform(3.0, 5.2)
            tip = (bx + rr.uniform(-0.6, 0.6), by + rr.uniform(-0.6, 0.6), h)
            hull('trzcina' if k % 3 else 'trzcina2', [(bx - 0.13, by, -0.6), (bx + 0.13, by, -0.6), (bx, by + 0.13, -0.6), tip])
        for k in range(2):
            bx, by = cx + rr.uniform(-1, 1), cy + rr.uniform(-1, 1)
            h = rr.uniform(4.0, 5.4)
            beam('trzcina', (bx, by, -0.6), (bx, by, h), 0.08)
            cyl('palka', (bx, by, h - 1.2), 0.2, 1.0, 5, 0.18)
    pads = [(-22, 12, 9), (-15, 17, 6), (-26, 25, 6), (44, 12, 9), (50, 18, 7), (34, 18, 5), (-52, 16, 6), (20, 26, 4)]
    for (cx, cy, n) in pads:
        for k in range(n):
            x, y = cx + rr.uniform(-4, 4), cy + rr.uniform(-3, 3)
            r = rr.uniform(0.6, 1.2)
            a = rr.uniform(0, 6.28)
            b = bm('lisc' if k % 3 else 'lisc2')
            pts = [(x, y, 0.06)] + [(x + r * math.cos(a + 0.5 + i * (2 * math.pi - 1.0) / 6),
                                    y + r * math.sin(a + 0.5 + i * (2 * math.pi - 1.0) / 6), 0.06) for i in range(7)]
            vs = [b.verts.new(X() @ Vector(p)) for p in pts]
            b.faces.new(vs)
            if k % 4 == 0:
                for j in range(5):
                    an = j * 2 * math.pi / 5
                    hull('kwiat2', [(x, y, 0.1), (x + 0.45 * math.cos(an - 0.3), y + 0.45 * math.sin(an - 0.3), 0.25),
                                    (x + 0.45 * math.cos(an + 0.3), y + 0.45 * math.sin(an + 0.3), 0.25), (x + 0.3 * math.cos(an), y + 0.3 * math.sin(an), 0.55)])
                cyl('kwiat', (x, y, 0.15), 0.15, 0.3, 5)
    # nets on racks and fish racks on the bank between the cottage and the weir
    net_rack((-26.0, -9.0, DZ), math.pi / 2, 6.0)
    net_rack((-17.0, -9.5, DZ), math.pi / 2 - 0.1, 5.0)
    fish_rack((-40.0, -16.0), 0.25, 6.0, 3, 6, seed=3)
    fish_rack((-47.0, -22.0), 0.45, 5.0, 2, 5, seed=4)
    # fish-cleaning table at the jetty root with baskets and a bucket
    with local((-7.0, -11.0, DZ), 0.15):
        boxr('deski', -2.0, 2.0, -0.8, 0.8, 2.6, 2.9)
        for x in (-1.6, 1.6):
            for y in (-0.55, 0.55):
                boxr('belki', x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0, 2.6)
        for k in range(3):
            fish_((-1.0 + k * 0.9, 0.1, 3.0), 0.3 * k, 0.55)
        bucket((2.8, 0.4, 0.0))
        basket((-2.8, 0.0, 0.0))


# ================================================================ wagon stop, notice board, path lamps, props
def wheel_emblem(c, r, face_rot, depth=0.25, mat='zloto', n=10, spokes=6):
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
    prism(mat, [(0.2 * r * math.cos(2 * math.pi * i / 8), 0.2 * r * math.sin(2 * math.pi * i / 8)) for i in range(8)], depth * 1.3, M)


def wagon_stop():
    global G
    G = 'przystanek'
    # roofed shelter facing the road (local -Y), at the east edge of the wagon bay
    with at((40.0, -50.0), math.pi / 2 + 0.05), local((0, 0, DZ)):
        W, D, H = 10.0, 5.0, 6.8
        for x in (-W / 2, 0, W / 2):
            for y in (-D / 2, D / 2):
                boxr('belki', x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, H)
                if y < 0:
                    beam('belki', (x, y, H - 1.6), (x + (1.4 if x < W / 2 else -1.4), y, H - 0.2), 0.25)
        boxr('kamien2', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -0.2, 0.35)
        for k in range(7):     # back wall planks
            z = 0.4 + k * 0.9
            boxr(('deski', 'stare')[k % 2], -W / 2, W / 2, D / 2 - 0.2, D / 2 + 0.05, z, z + 0.86)
        with local((0, 0, 0), math.pi / 2):
            roof(D, W, H, 3.2, ov=1.2, mat='dachowka', gable='deski', rows=3)
        bench((-2.4, 1.3, 0.35), 0.0, 4.0)
        bench((2.4, 1.3, 0.35), 0.0, 3.4)
        # wagon-wheel sign (the wagon network's emblem) on a board hanging from the front beam
        boxr('belki', -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.3, -D / 2 + 0.3, H - 0.6, H)
        for x in (-1.2, 1.2):
            beam('metal', (x, -D / 2, H - 0.6), (x, -D / 2, H - 1.2), 0.07)
        boxr('deski', -1.8, 1.8, -D / 2 - 0.12, -D / 2 + 0.12, H - 4.6 + 2.1, H - 1.2)
        wheel_emblem((0, -D / 2 - 0.2, H - 2.35), 0.9, (0, 0, 0), depth=0.14)
        lantern((W / 2 - 0.9, -D / 2 + 0.3, H - 1.7), 0.7, 180, 18)
        beam('metal', (W / 2 - 0.9, -D / 2 + 0.3, H - 1.05), (W / 2 - 0.9, -D / 2 + 0.3, H - 0.6), 0.07)
        # timetable-ish notes on the back wall (no readable text)
        for k, (x, z, w, h) in enumerate(((-3.6, 4.6, 1.2, 1.4), (-2.0, 4.9, 1.0, 1.0), (3.2, 4.5, 1.3, 1.2))):
            box('papier' if k % 2 else 'papier2', (x, D / 2 - 0.24, z), (w, 0.05, h))
    # hitching rail and trough across the bay, a handcart with fish crates
    with at((26.0, -58.0), 0.1), local((0, 0, DZ)):
        for x in (-3.0, 3.0):
            log('drewno', (x, 0, -0.3), (x, 0, 3.2), 0.28, 6)
        log('drewno', (-3.6, 0, 3.0), (3.6, 0, 3.0), 0.22, 6)
        boxr('deski', -2.6, 2.6, -1.6, -0.4, 0, 1.4)
        boxr('woda', -2.4, 2.4, -1.4, -0.6, 1.2, 1.3)
    with at((20.0, -54.0), 0.6), local((0, 0, DZ)):
        boxr('deski', -1.6, 1.6, -2.4, 2.4, 1.6, 2.0)
        for s in (-1, 1):
            boxr('drewno', s * 1.6 - s * 0.12 - 0.12, s * 1.6 - s * 0.12 + 0.12, -2.4, 2.4, 2.0, 2.9)
            beam('drewno', (s * 1.0, 2.4, 1.8), (s * 1.0, 5.4, 0.9), 0.24)
            cyl('kadlub2', (s * 1.85, -0.5, 1.4), 1.4, 0.28, 10, rot=(0, math.pi / 2, 0))
            cyl('metal', (s * 1.95, -0.5, 1.4), 0.35, 0.22, 6, rot=(0, math.pi / 2, 0))
        beam('belki', (0, -1.4, 0), (0, -1.4, 1.6), 0.3)
        crate_((-0.6, -1.2, 2.0), 0.7, 0.1)
        crate_((0.6, 0.8, 2.0), 0.7, -0.15)
        basket((-0.6, 1.2, 2.0))
    # signpost at the fork (road on / path to the jetty)
    with local((16.0, -42.0, DZ), 0.3):
        log('drewno', (0, 0, -0.3), (0, 0, 9.4), 0.33, 6)
        cyl('dach', (0, 0, 9.4), 0.7, 0.8, 4, 0.05, (0, 0, math.pi / 4))
        rock('kamien', (0, 0, 0.0), (1.1, 1.1, 0.5), 41, 9, flat=0.2)
        for (a, z, L, m) in ((math.radians(80), 7.8, 3.4, 'deski'), (math.radians(-120), 6.8, 3.2, 'stare'), (math.radians(185), 5.9, 3.0, 'deski')):
            with local((0, 0, z), a):
                prism(m, [(0.3, 0.42), (L - 0.6, 0.42), (L, 0.0), (L - 0.6, -0.42), (0.3, -0.42)], 0.22, mtx((0, 0, 0)))
                box('belki', (L * 0.5, -0.13, 0.1), (L * 0.55, 0.04, 0.08))
                box('belki', (L * 0.45, -0.13, -0.14), (L * 0.42, 0.04, 0.08))
    # notice board at the jetty root by the path
    with at((9.0, -14.0), -0.55), local((0, 0, DZ)):
        for x in (-2.6, 2.6):
            log('drewno', (x, 0, -0.3), (x, 0, 7.6), 0.32, 6)
        boxr('belki', -2.4, 2.4, -0.22, 0.22, 2.3, 2.6)
        for i in range(5):
            z = 2.6 + i * 0.8
            boxr('deski' if i % 2 else 'stare', -2.3, 2.3, -0.18, 0.18, z, z + 0.78)
        with local((0, 0, 0), math.pi / 2):
            roof(2.0, 5.8, 6.7, 1.4, ov=0.6, mat='dachowka', rows=2)
        rr = random.Random(3)
        for i, (x, z, w, h) in enumerate(((-1.4, 5.5, 1.2, 1.3), (0.1, 5.7, 1.0, 1.0), (1.4, 5.4, 1.0, 1.4),
                                          (-1.2, 3.7, 1.3, 1.1), (0.5, 4.0, 0.9, 1.2), (1.6, 3.5, 0.8, 0.8))):
            rot = (0, rr.uniform(-0.12, 0.12), 0)
            box('papier' if i % 3 else 'papier2', (x, -0.22, z), (w, 0.05, h), rot)
            for k in range(2):
                box('belki', (x - 0.05, -0.25, z + h / 2 - 0.4 - k * 0.24), (w * 0.62, 0.02, 0.06), rot)
        fish_sign((0.3, -0.24, 4.55 - 0.0), 0.0, 0.32)
    # lanterns along the path from the wagon stop to the jetty
    G = 'rekwizyty'
    lamp_post_g(23.0, -40.0, 7.5, (-1, 0))
    lamp_post_g(8.5, -26.0, 7.5, (-1, 0))
    lamp_post_g(-32.0, -12.0, 7.0, (0, 1))
    # barrels and crates at the jetty root and by the boathouse
    for (c, s) in (((5.2, -10.5, DZ), 1.0), ((6.8, -9.3, DZ), 0.9), ((5.6, -8.6, DZ), 0.85)):
        barrel(c, s)
    crate_((-4.8, -14.0, DZ), 1.0, 0.2)
    crate_((-6.6, -14.4, DZ), 0.9, -0.1)
    crate_((-5.6, -14.0, DZ + 1.8), 0.8, 0.5)
    barrel((22.0, -16.5, DZ), 0.95)
    crate_((24.0, -17.2, DZ), 0.9, 0.3)
    sack((-29.0, -27.0, DZ), 0.4)
    sack((-27.6, -27.6, DZ), -0.3)


def build_all():
    fisher()
    smokehouse()
    neighbours()
    jetty()
    boathouse()
    weir()
    reeds_lilies()
    wagon_stop()


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (0, -9.0, DZ + 0.5)     # on the land at the jetty root
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- render-only scene
def shore_y(x):
    return -4.2 + 1.6 * math.sin(x / 13.0 + 0.7) + 0.9 * math.sin(x / 5.3)


def land_h(x, y):
    """Render-only terrain: z DZ inland, a bank down to the pond bed near the shore line, gentle rise far inland."""
    s = shore_y(x)
    if -40 < x < 40 and -10 < y < 12 and -38 < x < -26:
        pass
    d = y - s     # >0 = towards the water
    if d < -4.0:
        base = DZ + min(8.0, max(0.0, (-y - 70.0) * 0.12))
        return base
    if d < 1.5:
        t = (d + 4.0) / 5.5
        return DZ - t * (DZ + 0.6)
    return max(BED + 0.5, -0.6 - (d - 1.5) * 0.35)


def context_scene(coll):
    global G
    G = 'ctx'
    rr = random.Random(7)
    # water plane
    b = bmesh.new()
    vs = [b.verts.new(p) for p in ((-3000, -60, 0), (3000, -60, 0), (3000, 3000, 0), (-3000, 3000, 0))]
    b.faces.new(vs)
    me = bpy.data.meshes.new('c_water')
    b.to_mesh(me)
    b.free()
    me.materials.append(water_material())
    ob = bpy.data.objects.new('c_water', me)
    coll.objects.link(ob)
    # terrain height field around the hamlet (grass inland, mud and sand on the bank)
    S = 2.0
    xs = [-180 + i * S for i in range(int(360 / S) + 1)]
    ys = [-200 + j * S for j in range(int(240 / S) + 1)]
    grid = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            grid[i, j] = (x, y, land_h(x, y))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            q = [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]]
            zmin = min(p[2] for p in q)
            zmax = max(p[2] for p in q)
            if zmax < -0.9:
                m = 'c_bed'
            elif zmin < DZ - 0.3:
                m = 'c_sand' if zmin > -0.2 else 'c_mud'
            else:
                m = 'c_grass' if (i // 3 + j // 4) % 5 else 'c_grass2'
            bb = bm(m)
            bb.faces.new([bb.verts.new(p) for p in q])
    # road from the south to the wagon bay, path to the jetty root
    road = [(30, -210), (28, -120), (26, -75), (24, -58), (16, -44), (8, -28), (2, -14), (0, -8)]
    for k in range(len(road) - 1):
        a, b_ = Vector((*road[k], 0)), Vector((*road[k + 1], 0))
        d = (b_ - a)
        nrm = Vector((-d.y, d.x, 0)).normalized()
        w = 4.6 if k < 4 else 3.0
        pts = []
        for p in (a, b_):
            for s in (-1, 1):
                q = p + nrm * s * w
                pts.append((q.x, q.y, land_h(q.x, q.y) + 0.06))
                pts.append((q.x, q.y, land_h(q.x, q.y) - 0.3))
        hull('c_dirt', pts)
    hull('c_dirt', [(x, y, DZ + z) for x in (14, 36) for y in (-64, -46) for z in (-0.3, 0.07)])
    hull('c_dirt', [(x, y, DZ + z) for x in (-12, 10) for y in (-20, -8) for z in (-0.3, 0.05)])
    # land beyond the height field: sides at z DZ, far inland at DZ + 8, rolling hills behind
    boxr('c_grass', -4000, -180, -4000, -6, -6, DZ)
    boxr('c_grass', 180, 4000, -4000, -6, -6, DZ)
    boxr('c_grass2', -180, 180, -4000, -200, -6, DZ + 8)
    for k in range(18):
        rock('c_hill' if k % 2 else 'c_grass2', (rr.uniform(-500, 500), rr.uniform(-480, -230), DZ + 6), (rr.uniform(50, 90), rr.uniform(35, 60), rr.uniform(14, 34)), 500 + k, 12, flat=0.2)
    # flowers and stones in the grass
    for k in range(160):
        x, y = rr.uniform(-120, 120), rr.uniform(-140, -10)
        if abs(x - 20) < 30 and -70 < y < -6:
            continue
        if land_h(x, y) < DZ - 0.2:
            continue
        if k % 4 == 0:
            rock('c_rock', (x, y, land_h(x, y)), (rr.uniform(0.4, 1.0), rr.uniform(0.4, 1.0), rr.uniform(0.3, 0.6)), 900 + k, 7, flat=0.3)
        else:
            box('c_flower', (x, y, land_h(x, y) + 0.2), (0.35, 0.35, 0.35), (0, 0, rr.uniform(0, 3)))
    # oaks and birches around the hamlet and on the far shore
    def oak(x, y, z, s):
        cyl('c_trunk', (x, y, z), 0.9 * s, 6.0 * s, 6, 0.6 * s)
        for (dx, dy, dz, r) in ((0, 0, 9.0, 5.0), (3.0, 1.0, 7.5, 3.6), (-2.8, -1.4, 7.8, 3.8), (0.6, -2.6, 10.8, 3.4)):
            ell('c_oak' if (dx > 0) else 'c_oak2', (x + dx * s, y + dy * s, z + dz * s), (r * s, r * s, r * 0.8 * s), 7, 4)

    def birch(x, y, z, s):
        cyl('c_bark', (x, y, z), 0.35 * s, 9.0 * s, 5, 0.25 * s)
        for (dz, r) in ((7.0, 2.6), (9.4, 2.0)):
            ell('c_birch', (x, y, z + dz * s), (r * s, r * s, r * 1.5 * s), 6, 4)
    for k in range(70):
        x, y = rr.uniform(-170, 170), rr.uniform(-190, -30)
        if (-62 < x < 62 and y > -75) or (-25 < x < 75 and -150 < y < -60):
            continue
        (oak if k % 3 else birch)(x, y, land_h(x, y) - 0.3, rr.uniform(0.9, 1.5))
    for (x, y, s) in ((-62, -50, 1.3), (-60, -18, 1.1), (60, -40, 1.2), (64, -12, 1.0), (-30, -58, 1.2), (-8, -72, 1.1)):
        oak(x, y, land_h(x, y) - 0.3, s)
    for (x, y) in ((-56, -6), (58, -4), (-22, -46), (50, -62)):
        birch(x, y, land_h(x, y) - 0.3, 1.1)
    # the far shore of the pond with fields, trees, a mill silhouette (Wieś Młyńska) and the mountains
    hull('c_grass2', [(x, y, z) for x in (-900, 900) for y in (190, 420) for z in (-2, 2.5)])
    hull('c_field', [(-120, 215, 2.55), (60, 210, 2.55), (40, 260, 2.55), (-140, 270, 2.55), (-120, 215, 2.4), (40, 260, 2.4)])
    for k in range(60):
        x, y = rr.uniform(-500, 500), rr.uniform(200, 330)
        if -150 < x < 70 and y < 280:
            continue
        (oak if k % 3 else birch)(x, y, 2.0, rr.uniform(1.0, 1.6))
    for k in range(14):
        rock('c_hill' if k % 2 else 'c_grass2', (rr.uniform(-700, 700), rr.uniform(330, 520), 0), (rr.uniform(60, 120), rr.uniform(40, 80), rr.uniform(14, 40)), 300 + k, 12, flat=0.2)
    mx, my = 120.0, 240.0
    cyl('c_wall', (mx, my, 2.0), 6.0, 16.0, 8, 4.2)
    cyl('c_far', (mx, my, 18.0), 5.0, 6.0, 8, 0.0)
    for a in range(4):
        an = a * math.pi / 2 + 0.4
        beam('c_bark', (mx, my - 5.5, 16.0), (mx + 15 * math.cos(an), my - 5.8, 16.0 + 15 * math.sin(an)), 0.6, 2.4)
    box('c_okno', (mx, my - 5.2, 9.0), (1.4, 0.3, 1.8))
    for k in range(12):
        x = -1000 + k * 180 + rr.uniform(-30, 30)
        y = 900 + rr.uniform(-80, 60)
        h = rr.uniform(170, 260)
        r = rr.uniform(110, 160)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    # figures for scale
    figure(-0.8, 19.0, DZ, math.radians(165))      # on the jetty (player-eye shot)
    figure(-11.2, 31.8, DZ, math.radians(10))       # fishing at spot A
    figure(22.0, -56.0, DZ, math.radians(-60))      # at the wagon stop
    figure(-10.0, -12.5, DZ, math.radians(150))     # at the cleaning table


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
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.5
    setup_world()
    for nm, col, st in (('ogien', (1.0, 0.5, 0.16), 2.4), ('zar', (1.0, 0.25, 0.04), 3.0)):
        fm = bpy.data.materials.get(nm)
        if fm:
            pn = fm.node_tree.nodes.get('Principled BSDF')
            pn.inputs['Emission Color'].default_value = (*col, 1)
            pn.inputs['Emission Strength'].default_value = st
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(214)), 'XYZ')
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
        L.energy = wgt * 1.6
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((34.0, -112.0, 24.0), (2.0, -14.0, 4.0), 26),           # (1) approach along the road past the wagon stop
        ((-50.0, 74.0, 54.0), (2.0, -16.0, 0.0), 26),           # (2) 3/4 game camera from the pond, north-west
        ((-6.4, 34.6, DZ + 5.0), (-13.0, -22.0, DZ + 4.0), 22),   # (3) player eye on the T head looking back
        ((-1.5, -9.5, 330.0), (-1.5, -9.5, 0.0), 30),             # (4) plan view, orthographic (footprint)
        ((-10.0, 10.0, 16.0), (-32.0, -20.0, 5.0), 24),          # (5) check: fisher cottage, smokehouse
        ((-20.0, 30.0, 14.0), (-38.0, 12.0, 1.0), 24),           # (6) check: weir
        ((10.0, 24.0, 14.0), (30.0, -2.0, 5.0), 24),             # (7) check: boathouse
        ((6.0, -78.0, 14.0), (32.0, -50.0, 5.0), 26),            # (8) check: wagon stop
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.type = 'ORTHO' if i == 4 else 'PERSP'
        cam.data.ortho_scale = 176.0
        cam.data.clip_end = 6000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    sc = bpy.context.scene
    model = bpy.data.collections.new('przystan_rybaka')
    sc.collection.children.link(model)
    objs = build_objects('przystan_', PAL, model)
    mk = marker(model)
    bpy.context.view_layer.update()
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)], 'LIGHTS', len(LIGHTS))
    for o in objs:
        print('   %-30s %6d  mats %d' % (o.name, tris([o]), len(o.data.materials)))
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
    for s in SPOTS:
        print('SPOT %s (%.1f, %.1f) rz %.2f' % s)
    if RENDER:
        mk.hide_render = True
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        context_scene(ctxc)
        build_objects('ctx_', {**CTX, **PAL}, ctxc)
        render_all()


main()
