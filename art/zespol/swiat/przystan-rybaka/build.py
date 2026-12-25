"""Przystań Rybaka v02 (swiat.przystan-rybaka): the fishing hamlet and wagon stop on the shore of Żabi Staw (Toad Pond) in
Szepczące Łąki.

The fisher's house stands under the hull of an old fishing ship, its raked bow over the front door towards the way in, its
stern with three lit windows over the porch on the pond; a square lamp tower at its corner is the haven's light, seen from
afar. Round it: the smokehouse with its open glowing mouth, three neighbours' cottages, a boathouse on the water with a
slipway, a quay with drying nets, the long jetty with its T head and four fishing places, a sailing boat and rowing boats,
the eel weir, reeds rooted in the bed, a yard of trodden earth with sunk planks, the open wagon stop.

Units: 1 Blender unit = 1 stud. Origin: x 0 = jetty axis, y 0 = shore line at the jetty root, z 0 = water surface.
Land is -Y at z 3 (DZ), the pond is +Y, decks z 3. teren.json = the game's ground under the place and up to the road's bend at y -80 (a dump of
tools/world_audit.luau, every second stud): every pile, post, reed and stone takes its foot from it (gz).
Blender Z up, GLB Y up (game: x, z, -y). Flat colours, one material per colour.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--pct 100]
    ... --shots 1 --cam 29,-80,12,2,-58,8,30 --out /tmp/close.png      one close-up

Writes <ver>.glb (all meshes share the origin; emissive faces in separate `*_swiatlo` meshes; marker cube
`world_fisher_haven_01__ref`) and <ver>_1..4.png (the way in, the ship house, from the jetty, from above). The ground, water,
hills, trees and the red figures (5 studs) are render-only. Montage: python3 montage.py v02 "<tris>".
v01's geometry is in v01.glb and in git before 2026-12-25.
"""
import json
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
    # v02: the ship house's tarred strakes, weathered shades, smoked fish, trodden earth
    'smola': '#54463A', 'smola2': '#463A31', 'smola3': '#62513F', 'podniebie': '#4A3728', 'pas_c': '#7A3528', 'deski_t': '#54402F',
    'dachowka2': '#6B3728', 'dach2': '#41322D', 'strzecha3': '#99804C', 'ryba3': '#8A5A2C', 'zagiel': '#8A5236', 'ziemia': '#6B5942',
    'ziemia2': '#574734', 'trawa': '#557A45', 'trawa2': '#6A8A4C', 'trzcina3': '#66763E',
    # emissive
    'ogien': '#FFB35C', 'okno': '#F4B862', 'zar': '#FF6A1A',
}
EMIT = {'ogien': 1.6, 'okno': 1.4, 'zar': 1.6}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'zloto': 0.4}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_dirt': '#6E5C46', 'c_rut': '#5F5242',
       'c_sand': '#7E735C', 'c_mud': '#5A5040', 'c_rock': '#6A6862', 'c_oak': '#3B5E34', 'c_oak2': '#45693A',
       'c_birch': '#5E8040', 'c_trunk': '#3A2D22', 'c_bark': '#D9D4C8', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_snow': '#DCE5F0', 'c_man': '#C22A22', 'c_flower': '#D9C36A', 'c_field': '#8C8550', 'c_bed': '#24343C',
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


def beam(m, a, b_, t, w=None, ends=True):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    hx, hy = w / 2, t / 2
    if ends:
        hull(m, [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)
        return
    ring = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]      # its ends stand in other things
    for i in range(4):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % 4]
        face(m, *[M @ Vector(p) for p in ((x0, y0, -L / 2), (x1, y1, -L / 2), (x1, y1, L / 2), (x0, y0, L / 2))])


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


# ================================================================ boardwalk pieces
RR = random.Random(5)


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
            boxr('pal', L0, L1, w - 0.35, w + 0.35, z - th - 0.7, z - th)
        else:
            boxr('pal', w - 0.35, w + 0.35, L0, L1, z - th - 0.7, z - th)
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


def chimney(x, y, z0, z1):
    boxr('kamien', x - 0.9, x + 0.9, y - 0.9, y + 0.9, z0, z1)
    boxr('kamien2', x - 1.1, x + 1.1, y - 1.1, y + 1.1, z1, z1 + 0.4)
    boxr('k_dark', x - 0.55, x + 0.55, y - 0.55, y + 0.55, z1 + 0.4, z1 + 0.8)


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


def coil(c, r=0.8):
    x, y, z = c
    cyl('lina', (x, y, z), r, 0.3, 8)
    cyl('lina', (x, y, z + 0.3), r * 0.8, 0.25, 8)


def oar(a, b_):
    beam('deski', a, b_, 0.16)
    d = (Vector(b_) - Vector(a)).normalized()
    p = Vector(b_) - d * 0.9
    beam('deski', p, Vector(b_) + d * 0.6, 0.12, 0.6)


# ================================================================ ships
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


def buried(f):
    """A small face with every corner more than 0.15 under the game's ground (a thing's flat bottom: at the ground)."""
    f.normal_update()
    d = 0.03 if f.normal.z < -0.95 else 0.15
    return max(e.calc_length() for e in f.edges) < 5 and all(v.co.z < gz(v.co.x, v.co.y) - d for v in f.verts)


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
            if prefix != 'ctx_':      # faces wholly in the ground are never seen
                bmesh.ops.delete(b, geom=[f for f in b.faces if buried(f)], context='FACES')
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


# ================================================================ v02: the game's ground, the ship house, the yard
TER = json.load(open(os.path.join(HERE, 'teren.json')))     # the ground of the game under the place (tools/world_audit dump)
def gz(x, y):
    """the game's ground at (x, y), over the water's level"""
    z, st = TER['z'], TER['step']
    fx = min(max((x - TER['x']) / st, 0), len(z[0]) - 1.001)
    fy = min(max((y - TER['y']) / st, 0), len(z) - 1.001)
    i, j = int(fx), int(fy)
    u, v = fx - i, fy - j
    return (z[j][i] * (1 - u) + z[j][i + 1] * u) * (1 - v) + (z[j + 1][i] * (1 - u) + z[j + 1][i + 1] * u) * v


def foot(x, y, dig=0.5):
    """how deep (local z, over DZ) a post at the art's point (x, y) goes to stand in the ground"""
    p = X() @ Vector((x, y, 0))
    return min(gz(p.x, p.y), DZ) - dig


def pile(x, y, top=DZ - 0.45, r=0.45, post=0.0):
    """Square-ish pile driven into the pond's bed (the game's ground), a wet dark foot at the water line."""
    lean = (RR.uniform(-0.15, 0.15), RR.uniform(-0.15, 0.15))
    w = X() @ Vector((x, y, 0))
    bed = min(gz(w.x, w.y), 0.5) - 1.0
    m = 'pal' if RR.random() < 0.6 else 'stare2'
    ang = (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)

    def ring(z, k, f):
        return [(x + lean[0] * f + r * k * math.cos(a), y + lean[1] * f + r * k * math.sin(a), z) for a in ang]
    lo, mid, hi = ring(bed, 1.25, 1), ring(0.35, 1.12, 0.4), ring(top + post, 1.05, 0)
    for mm, a, b_ in (('mokry', lo, mid), (m, mid, hi)):
        b = bm(mm)
        va, vb = [b.verts.new(X() @ Vector(p)) for p in a], [b.verts.new(X() @ Vector(p)) for p in b_]
        for i in range(4):
            j = (i + 1) % 4
            b.faces.new([va[i], va[j], vb[j], vb[i]])
        if b_ is hi and post:      # else its top is hidden under the stringer
            b.faces.new(vb)
    if post:
        cyl('mokry', (x, y, top + post - 0.05), r * 1.2, 0.14, 4, r * 0.7)


def lantern(c, size=1.0, watts=220, rng=18, chain=0.0):
    """A lantern standing on its foot: base plate at z - 0.7 size, four glowing panes in a dark frame, a hipped lid."""
    x, y, z = c
    s = size
    box('metal', (x, y, z - 0.6 * s), (0.95 * s, 0.95 * s, 0.2 * s))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 1.0 * s))
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = [(x + sx * 0.44 * s, y + sy * 0.44 * s), (x + sx * 0.44 * s, y + sy * 0.28 * s), (x + sx * 0.28 * s, y + sy * 0.44 * s)]
            if sx * sy < 0:
                q[1], q[2] = q[2], q[1]
            for (ax, ay), (bx, by) in ((q[2], q[0]), (q[0], q[1])):
                face('metal', (bx, by, z - 0.5 * s), (ax, ay, z - 0.5 * s), (ax, ay, z + 0.5 * s), (bx, by, z + 0.5 * s))
    cyl('metal', (x, y, z + 0.5 * s), 0.72 * s, 0.5 * s, 4, 0.14 * s)
    LIGHTS.append((tuple(P((x, y, z))), watts * s * s, rng, (1.0, 0.66, 0.34)))


def lamp_post(x, y, h=8.0, arm=None):
    """Timber post on the deck, the lantern standing on its cap."""
    boxr('belki', x - 0.3, x + 0.3, y - 0.3, y + 0.3, DZ, DZ + h)
    boxr('drewno', x - 0.42, x + 0.42, y - 0.42, y + 0.42, DZ, DZ + 0.5)
    boxr('drewno', x - 0.55, x + 0.55, y - 0.55, y + 0.55, DZ + h, DZ + h + 0.25)
    lantern((x, y, DZ + h + 0.25 + 0.7 * 0.95), 0.95, 200, 18)


def lamp_post_g(x, y, h=7.0, arm=None, z=DZ):
    """Timber post on the ground in a collar of stones, the lantern standing on its cap."""
    g = gz(x, y)
    boxr('belki', x - 0.32, x + 0.32, y - 0.32, y + 0.32, g - 0.6, g + h)
    for k in range(4):
        a = k * math.pi / 2 + 0.5
        rock('kamien' if k % 2 else 'k_dark', (x + 0.6 * math.cos(a), y + 0.6 * math.sin(a), g + 0.05), (0.55, 0.5, 0.42), 40 + k + int(x), 8)
    for s in (-1, 1):
        beam('drewno', (x + s * 0.3, y, g + h - 0.9), (x + s * 0.6, y, g + h - 0.02), 0.18)
    boxr('drewno', x - 0.7, x + 0.7, y - 0.55, y + 0.55, g + h, g + h + 0.25)
    lantern((x, y, g + h + 0.25 + 0.7), 1.0, 190, 18)


def wall_lamp(x, y, z, s=0.7):
    """A lantern standing on a small console of a -Y wall at y."""
    boxr('belki', x - 0.35, x + 0.35, y - 0.95, y + 0.05, z - 0.2, z)
    beam('belki', (x, y, z - 1.0), (x, y - 0.75, z - 0.15), 0.2)
    lantern((x, y - 0.52, z + 0.7 * s), s, 130, 14)


def win(c, face, w=1.6, h=2.0, lit=True, shutters=True):
    """A window in a dark frame with two upright bars, a sill."""
    rz = {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]
    with local(c, rz):
        wall_box('belki', -w / 2 - 0.25, w / 2 + 0.25, -0.2, 0.08, -h / 2 - 0.25, h / 2 + 0.25)
        quad('okno' if lit else 'drzwi', (-w / 2, -0.24, -h / 2), (w / 2, -0.24, -h / 2), (w / 2, -0.24, h / 2), (-w / 2, -0.24, h / 2))
        for x in (-w / 6, w / 6):
            quad('belki', (x - 0.07, -0.29, -h / 2), (x + 0.07, -0.29, -h / 2), (x + 0.07, -0.29, h / 2), (x - 0.07, -0.29, h / 2))
        wall_box('stare2', -w / 2 - 0.4, w / 2 + 0.4, -0.5, 0.0, -h / 2 - 0.42, -h / 2 - 0.2)
        if shutters:
            for s in (-1, 1):
                xa, xb = sorted((s * (w / 2 + 0.28), s * (w / 2 + 0.28 + w * 0.5)))
                wall_box('okiennice', xa, xb, -0.26, 0.0, -h / 2 - 0.1, h / 2 + 0.1)


def door(c, face, w=3.0, h=5.4, lamp=True):
    rz = {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]
    with local(c, rz):
        wall_box('belki', -w / 2 - 0.4, w / 2 + 0.4, -0.3, 0.1, 0, h + 0.45)
        n = 4
        for i in range(n):
            x0 = -w / 2 + i * w / n
            wall_box(('drewno', 'kadlub')[i % 2], x0 + 0.03, x0 + w / n - 0.03, -0.42, -0.1, 0.05, h)
        for z in (h * 0.22, h * 0.74):
            wall_box('metal', -w / 2 + 0.1, w / 2 - 0.7, -0.5, -0.4, z, z + 0.2)
        box('metal', (w / 2 - 0.4, -0.5, h * 0.48), (0.2, 0.2, 0.5))
        if lamp:
            wall_lamp(w / 2 + 1.05, -0.05, h - 1.0, 0.65)


def shingle(W, D, ez, rise, ov=1.2, mats=('dachowka', 'dachowka2'), courses=6, gable=None, barge=True, seed=1):
    """Gabled roof of lapped courses, every course a thick board stepping out over the one below; the ridge along local Y,
    gables at +-Y, a few courses broken into two shades."""
    rr = random.Random(seed)
    hw, hd = W / 2 + ov, D / 2 + ov * 0.7
    slope = rise / (W / 2)
    ze, zr = ez - ov * slope, ez + rise
    for s in (-1, 1):
        for k in range(courses):
            t0, t1 = k / courses, (k + 1.12) / courses
            xa, za = s * hw * (1 - t0), ze + (zr - ze) * t0
            xb, zb = s * hw * (1 - min(t1, 1)), ze + (zr - ze) * min(t1, 1)
            cut = [-hd, rr.uniform(-hd * 0.6, hd * 0.6), hd]
            for q in range(2):
                y0, y1 = cut[q], cut[q + 1]
                e = 0.1 * ((k + q) % 2)
                m = mats[(k + q + rr.randint(0, 3) // 3) % 2]
                c = ((xa, za - 0.05), (xa, za + 0.5 + e), (xb, zb + 0.2), (xb, zb - 0.05))
                (a0, a1, a2, a3), (b0, b1, b2, b3) = [[(x, y, z) for x, z in c] for y in (y0, y1)]
                fs = [(a0, a1, b1, b0), (a1, a2, b2, b1), (a3, a0, b0, b3)]      # not the back edge, it lies under the next course
                if q == 0 or e:
                    fs.append((a3, a2, a1, a0))
                if q == 1 or e:
                    fs.append((b0, b1, b2, b3))
                for f in fs:
                    face(m, *(f if s < 0 else f[::-1]))
    beam('belki', (0, -hd - 0.25, zr + 0.3), (0, hd + 0.25, zr + 0.3), 0.6)
    if barge:
        for y in (-hd - 0.1, hd + 0.1):
            for s in (-1, 1):
                beam('belki', (s * (hw + 0.1), y, ze + 0.1), (0, y, zr + 0.35), 0.26, 0.6)
    if gable:
        for y in (-D / 2, D / 2):
            prism(gable, [(-W / 2, ez), (0, ez + rise - 0.1), (W / 2, ez)], 0.3, mtx((0, y, 0)))


def roof(W, D, ez, rise, ov=1.2, mat='dachowka', strip=None, rows=4, gable=None, barge=True):
    shingle(W, D, ez, rise, ov, (mat, mat + '2'), rows + 1, gable, barge, seed=int(W * 3 + D))


def frame_face(W, H, z0, face, posts=4, brace=True, rail=True):
    """Dark timber framing on a plaster wall: sill, top plate, posts and slanting braces (no rail through the posts)."""
    for i in range(posts + 1):
        x = -W / 2 + i * W / posts
        wall_box('belki', x - 0.28, x + 0.28, -0.25, 0.05, z0 + 0.5, z0 + H - 0.5)
    wall_box('belki', -W / 2 - 0.3, W / 2 + 0.3, -0.3, 0.05, z0 - 0.1, z0 + 0.5)
    wall_box('belki', -W / 2 - 0.3, W / 2 + 0.3, -0.3, 0.05, z0 + H - 0.5, z0 + H)
    if brace:
        s = -1
        for s in (-1, 1):
            beam('belki', (s * (W / 2 - 0.3), -0.1, z0 + H - 0.6), (s * (W / 2 - W / posts * 0.75), -0.1, z0 + 0.5), 0.28, 0.42)


def thatch(W, D, ez, rise, ov=1.5):
    """Thick thatched gable roof: two courses, a rolled eave, a cut ridge cap held by hazel rods along it."""
    hw = W / 2 + ov
    hd = D / 2 + ov * 0.75
    slope = rise / (W / 2)
    ze = ez - ov * slope
    zr = ez + rise
    th = 0.95
    for s in (-1, 1):
        def slab(m, t0, t1, up, lift, e=0.0):
            pp = []
            for y in (-hd - e, hd + e):
                for t in (t0, t1):
                    x, z = s * (hw - t), ze + t * slope
                    pp += [(x, y, z - 0.05), (x, y, z + up + lift)]
            hull(m, pp)
        slab('strzecha', 0, hw * 0.56, th, 0.3)
        slab('strzecha3', hw * 0.5, hw, th, 0.0, -0.06)
        slab('strzecha2', -0.18, 0.55, th * 0.8, 0.32, 0.08)
        # the ridge cap's scalloped skirt
        n = max(5, int(D / 1.6))
        for i in range(n):
            y0, y1 = -hd - 0.2 + i * (2 * hd + 0.4) / n, -hd - 0.2 + (i + 1) * (2 * hd + 0.4) / n
            x0, x1 = 0.0, hw * 0.24
            pt = [(s * x0, y0, zr + th + 0.35), (s * x0, y1, zr + th + 0.35),
                  (s * x1, y0, zr - x1 * slope + th + 0.34), (s * x1, y1, zr - x1 * slope + th + 0.34),
                  (s * (x1 + 0.45), (y0 + y1) / 2, zr - (x1 + 0.45) * slope + th + 0.22)]
            lo = [(p[0], p[1], p[2] - 0.4) for p in pt]
            for q in ((pt[0], pt[2], pt[4], pt[3], pt[1]), (pt[2], lo[2], lo[4], pt[4]), (pt[4], lo[4], lo[3], pt[3])):
                face('strzecha2', *(q if s > 0 else q[::-1]))
        for t in (0.09, 0.2):
            beam('belki', (s * hw * t, -hd - 0.1, zr - hw * t * slope + th + 0.42), (s * hw * t, hd + 0.1, zr - hw * t * slope + th + 0.42), 0.12)
    for y in (-D / 2, D / 2):
        prism('tynk', [(-W / 2, ez), (0, ez + rise - 0.2), (W / 2, ez)], 0.3, mtx((0, y, 0)))
        sy = -1 if y < 0 else 1
        beam('belki', (-W / 2 + 0.3, y + sy * 0.2, ez + 0.2), (W / 2 - 0.3, y + sy * 0.2, ez + 0.2), 0.4, 0.4)
        for s in (-1, 1):
            beam('belki', (s * 0.35, y + sy * 0.2, ez + 0.3), (s * W * 0.22, y + sy * 0.2, ez + rise * 0.52), 0.3, 0.34)


def fence_wattle(a, b_, h=2.4):
    """Low wattle fence between points a and b, its stakes in the game's ground."""
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    n = max(1, int((b_ - a).length / 2.2))
    pts = []
    for i in range(n + 1):
        p = a + (b_ - a) * (i / n)
        w = X() @ p
        g = gz(w.x, w.y)
        pts.append((p, g))
        cyl('stare2', (p.x, p.y, g - 0.4), 0.16, h + 0.7, 5)
    for i in range(n):
        (p, g), (q, k) = pts[i], pts[i + 1]
        for z in (0.55, 1.2, 1.85):
            if z < h:
                beam('wiklina', (p.x, p.y, g + z), (q.x, q.y, k + z), 0.32, 0.14, ends=False)


# ---------------------------------------------------------------- the ship house
HULL = [  # y at the gunwale, half breadth, gunwale z, keel z, the rake (how far back the keel lies): upside down, its bow to the way in
    (-42.6, 0.32, 11.3, 18.2, 5.4), (-40.2, 2.6, 10.9, 19.4, 4.2), (-37.4, 4.9, 10.6, 20.3, 2.9), (-34.0, 6.9, 10.4, 21.0, 1.5),
    (-30.0, 8.3, 10.3, 21.4, 0.4), (-25.0, 8.8, 10.2, 21.5, 0.0), (-20.0, 8.5, 10.3, 21.2, 0.0), (-16.0, 7.6, 10.5, 20.4, 0.0), (-13.0, 6.5, 10.8, 19.3, 0.0)]
HC = -14.0      # the house's axis (x)
def hull_pt(i, u, out=0.0, k=1.0):
    """A point of station i, u 0 (gunwale) .. 1 (keel) of the right half; `out` along the section's outward normal."""
    y, b, zg, zk, rk = HULL[i]
    y += rk * u ** 1.4
    a = u * math.pi / 2
    x, z = b * k * math.cos(a) ** 0.72, zg + (zk - zg) * k * math.sin(a) ** 1.05
    n = Vector((math.cos(a), math.sin(a) + 0.15)).normalized()
    return x + n.x * out, y, z + n.y * out


def hull_at(y):
    for i in range(len(HULL) - 1):
        if HULL[i][0] <= y <= HULL[i + 1][0]:
            t = (y - HULL[i][0]) / (HULL[i + 1][0] - HULL[i][0])
            return [HULL[i][k] + (HULL[i + 1][k] - HULL[i][k]) * t for k in range(4)]
    raise ValueError(y)


def face(m, *pts):
    b = bm(m)
    vs = []
    for p in pts:
        q = X() @ Vector(p)
        if not vs or (q - vs[-1].co).length > 1e-4:
            vs.append(b.verts.new(q))
    if len(vs) >= 3 and (vs[0].co - vs[-1].co).length > 1e-4:
        b.faces.new(vs)


def ship_roof():
    N = 8
    rr = random.Random(12)
    shade = ['smola', 'smola2', 'smola', 'smola3']
    for s in (-1, 1):
        def f(m, a, b_, c, d):
            face(m, *((a, b_, c, d) if s > 0 else (d, c, b_, a)))
        for j in range(N):
            u0, u1 = j / N, (j + 1) / N
            for i in range(len(HULL) - 1):
                m = 'pas_c' if j == 1 else 'plotno_s' if j == 2 and False else shade[(j * 3 + i // 3 + rr.randint(0, 1)) % 4]
                if j == 0:
                    m = 'drewno'
                o0, o1 = 0.42 if j else 0.55, 0.16

                def p(ii, u, o):
                    x, y, z = hull_pt(ii, u, o)
                    return (s * x, y, z)
                f(m, p(i, u0, o0), p(i + 1, u0, o0), p(i + 1, u1, o1), p(i, u1, o1))
                f('belki', p(i, u0, -0.05), p(i + 1, u0, -0.05), p(i + 1, u0, o0), p(i, u0, o0))   # the lap's edge
        # the inside, seen from under the bow and the stern
        for j in range(3):
            for i in range(len(HULL) - 1):
                def q(ii, u):
                    x, y, z = hull_pt(ii, u, -0.12)
                    return (s * x, y, z)
                f('podniebie', q(i, (j + 1) / 3), q(i + 1, (j + 1) / 3), q(i + 1, j / 3), q(i, j / 3))
        # new boards nailed over old ones
        for (i, j, m) in ((3, 3, 'deski'), (4, 5, 'stare'), (5, 2, 'deski'), (2, 4, 'stare')) if s > 0 else ((4, 3, 'stare'), (3, 5, 'deski')):
            x0, y0, z0 = hull_pt(i, (j + 0.12) / N, 0.5)
            x1, y1, z1 = hull_pt(i + 1, (j + 0.12) / N, 0.5)
            x2, y2, z2 = hull_pt(i + 1, (j + 0.86) / N, 0.32)
            x3, y3, z3 = hull_pt(i, (j + 0.86) / N, 0.32)
            f(m, (s * x0, y0, z0), (s * (x0 + (x1 - x0) * 0.8), y0 + (y1 - y0) * 0.8, z0 + (z1 - z0) * 0.8),
              (s * (x3 + (x2 - x3) * 0.8), y3 + (y2 - y3) * 0.8, z3 + (z2 - z3) * 0.8), (s * x3, y3, z3))
    # the keel along the top, the raked stem down to the bow's tip
    top = [(0, y + rk, zk + 0.35) for (y, b, zg, zk, rk) in HULL]
    for a, b_ in zip(top, top[1:]):
        beam('belki', a, b_, 0.85, 0.6)
    stem = [hull_pt(0, k / 4) for k in range(5)]
    stem = [(0, y - 0.25, z + 0.25) for _, y, z in stem]
    stem[0] = (0, stem[0][1] - 0.35, stem[0][2] - 1.1)
    for a, b_ in zip(stem, stem[1:]):
        beam('belki', a, b_, 0.95, 0.62)
    # the transom: lapped boards in the stern's outline, the great cabin's three lit windows, a carved rail under them
    y, b, zg, zk, _ = HULL[-1]

    def half(z):
        t = min(1.0, max(0.0, (z - zg) / (zk - zg)))
        return b * math.cos(math.asin(t ** (1 / 1.05))) ** 0.72
    n = 8
    for k in range(n):
        za, zb = zg + (zk - zg) * k / n, zg + (zk - zg) * (k + 1) / n
        wa, wb = half(za), half(zb - 0.02)
        hull(('drewno', 'kadlub')[k % 2], [(s * w, yy, z) for s in (-1, 1) for (w, yy, z) in ((wa, y - 0.1, za), (wa, y + 0.42, za), (max(wb, 0.05), y - 0.1, zb), (max(wb, 0.05), y + 0.16, zb))])
    with local((0, y + 0.42, 14.3), math.pi):
        for x in (-2.7, 0.0, 2.7):
            win((x, 0, 0), '-y', 1.7, 2.2, shutters=False)
        boxr('belki', -4.6, 4.6, -0.6, 0.1, -1.95, -1.6)
    fish_sign((0, y + 0.45, 17.3), math.pi, 1.0, 'zloto')


def fisher():
    """The fisher's house: whitewashed walls under the hull of an old fishing ship, its bow over the front door towards the
    way in, its stern over the porch on the pond; a square lamp tower at its corner."""
    global G
    G = 'rybak'
    x0, x1, y0, y1 = -7.0, 7.0, -32.0, -18.0
    with local((HC, 0, 0)):
        W, D, H = 14.0, 14.0, 7.6
        with local((0, (y0 + y1) / 2, DZ)):
            boxr('kamien2', x0 - 0.25, x1 + 0.25, -D / 2 - 0.25, D / 2 + 0.25, -0.5, 0.9)
            for k in range(0, 9, 2):      # rough stones in the footing
                for s in (-1, 1):
                    boxr('kamien' if k % 2 else 'k_dark', s * 7.05 - 0.35, s * 7.05 + 0.35, -6.6 + k * 1.5, -5.6 + k * 1.5, 0.1 + 0.3 * (k % 2), 0.55 + 0.3 * (k % 2))
            boxr('tynk', x0, x1, -D / 2, D / 2, 0.9, H)
            for f in ('-y', '+y'):
                with on_face(W, D, f):
                    frame_face(W, H - 0.9, 0.9, f, posts=4)
            for f in ('-x', '+x'):
                with on_face(W, D, f):
                    frame_face(D, H - 0.9, 0.9, f, posts=3, brace=f == '-x')
            # the front door to the way in with its two windows; the porch door to the pond
            for f, wx in (('-y', (-4.6, 4.6)), ('+y', (-4.4, 4.4))):
                with on_face(W, D, f):
                    door((0, -0.12, 0.25), '-y', 3.2, 5.6, lamp=False)
                    for x in wx:
                        win((x, -0.02, 4.5), '-y', 2.0, 2.3, shutters=False)
                        so = math.copysign(1.0, x)
                        wall_box('okiennice', *sorted((x + so * 1.3, x + so * 2.25)), -0.26, 0.0, 3.25, 5.75)
                        if f == '-y':
                            flower_box(x, -0.12, 2.55)
                    wall_lamp(2.55, -0.12, 4.7, 0.75)
                    for k in range(3):
                        boxr('kamien' if k % 2 else 'kamien2', -1.9 + k * 1.3, -0.7 + k * 1.3, -1.7, -0.2, -0.3, 0.26 - 0.03 * (k % 2))
            with on_face(W, D, '-x'):
                for x in (-3.6, 3.4):
                    win((x, -0.02, 4.4), '-y', 1.7, 2.0)
            with on_face(W, D, '+x'):
                win((3.6, -0.02, 4.4), '-y', 1.7, 2.0)
        # the gable walls up into the hull: upright planks
        for y in (y0, y1):
            _, b, zg, zk = hull_at(y)[:4]
            top = []
            for k in range(9):
                a = k / 8 * math.pi / 2
                top.append(((b - 0.35) * math.cos(a) ** 0.72, zg + (zk - zg - 0.35) * math.sin(a) ** 1.05))
            prism('deski', top + [(-x, z) for x, z in reversed(top[:-1])], 0.3, mtx((0, y, 0)))
            s = -1 if y == y0 else 1
            for k in range(-5, 6):
                x = k * 1.15
                zt = zg + (zk - zg - 0.4) * math.sin(math.acos(min(1, (abs(x) / (b - 0.35)) ** (1 / 0.72)))) ** 1.05
                if zt - zg > 0.7:
                    boxr('drewno', x - 0.09, x + 0.09, y + s * 0.13, y + s * 0.26, zg - 0.1, zt)
        ship_roof()
        # posts under the bow and the stern, each on a stone; braces
        for (x, y) in ((-4.4, -37.6), (4.4, -37.6), (-6.2, -13.9), (6.2, -13.9)):
            zt = 10.9 if y < -30 else 10.9
            rock('kamien', (x, y, gz(HC + x, y) + 0.05), (0.8, 0.8, 0.5), int(x * 3 + y), 9)
            boxr('belki', x - 0.35, x + 0.35, y - 0.35, y + 0.35, gz(HC + x, y) - 0.4, zt)
            beam('belki', (x, y, zt - 2.2), (x * 0.62, y, zt + 0.2), 0.3)
        for y in (-37.6, -13.9):
            b = 4.9 if y < -30 else 6.6
            boxr('drewno', -b, b, y - 0.3, y + 0.3, 10.7, 11.15)
        # the porch floors (worn boards on the ground): before the front door and on the pond's side
        for (ya, yb, wx) in ((-38.4, -33.8, 5.4), (-17.7, -13.2, 7.2)):
            n = int(2 * wx / 1.35)
            for k in range(n):
                xa = -wx + k * 2 * wx / n
                e = 0.25 * ((k * 7) % 3 - 1)
                boxr(('deski', 'stare', 'stare2')[(k * 5) % 3], xa + 0.04, xa + 2 * wx / n - 0.04, ya + e, yb + e * 0.5, DZ - 0.3, DZ + 0.2)
        # smoked fish on two poles under the bow, clear of the door
        for s in (-1, 1):
            beam('drewno', (s * 2.3, -37.55, 9.6), (s * 5.4, -37.55, 9.6), 0.16)
            for k in range(4):
                fish_((s * (2.75 + k * 0.72), -37.55, 8.76), math.pi / 2, 0.66, hang=True, m=('ryba2', 'ryba3')[k % 2])
                beam('lina', (s * (2.75 + k * 0.72), -37.55, 9.3), (s * (2.75 + k * 0.72), -37.55, 9.6), 0.06)
        # front yard things by the walls
        barrel((-6.0, -33.4, DZ - 0.05), 1.0)
        barrel((-7.6, -33.9, DZ - 0.05), 0.85)
        basket((6.2, -34.6, DZ - 0.05))
        bench((-9.0, -26.5, DZ), math.pi / 2, 3.4)
        # a net hung to dry on the west wall, its floats along the top rope; oars leaning
        with local((-7.0, -22.0, DZ), -math.pi / 2):
            net((-2.6, -0.45, 7.0), (1.4, -0.45, 7.0), (-2.2, -0.7, 2.2), (1.2, -0.7, 2.6), nu=6, nv=5, sag=0.6)
        # pond porch: baskets, coil, stool, oars leaning on the wall
        basket((-6.3, -16.6, DZ + 0.2))
        basket((5.6, -16.9, DZ + 0.2), fish=False)
        coil((-4.4, -14.6, DZ + 0.2), 0.7)
        for k in range(2):
            oar((6.55 - k * 0.5, -16.2 + k * 0.1, DZ + 0.2), (6.4 - k * 0.55, -17.55, DZ + 6.0))
        # the chimney through the planks
        chimney(-4.6, -22.5, 14.5, 23.6)
        # woodpile on the west side under the hull
        for row in range(3):
            for k in range(6 - row):
                y = -31.0 + k * 0.82 + row * 0.41
                billet((-7.4, y, DZ + 0.3 + row * 0.66), (-9.0, y, DZ + 0.3 + row * 0.66))
    lamp_tower(-4.6, -26.0)


def lamp_tower(x, y):
    """The haven's light: a square tower of tarred planks on a stone foot, an open lamp room under a shingle cap."""
    with local((x, y, DZ)):
        def ring(m, z0, z1, a0, a1):
            hull(m, [(sx * a, sy * a, z) for sx in (-1, 1) for sy in (-1, 1) for z, a in ((z0, a0), (z1, a1))])
        ring('kamien2', -0.6, 4.2, 2.35, 2.2)
        rr = random.Random(9)
        for f in range(4):
            with local((0, 0, 0), f * math.pi / 2):
                for k in range(6):
                    xx, zz = rr.uniform(-1.8, 1.8), rr.uniform(0.2, 3.7)
                    w = rr.uniform(0.35, 0.6)
                    wall_box(('kamien', 'k_dark', 'kamien')[k % 3], xx - w, xx + w, -2.42 + zz * 0.02, -2.0, zz, zz + 0.42)
        ring('deski_t', 4.2, 17.6, 2.05, 1.7)
        for f in range(4):
            with local((0, 0, 0), f * math.pi / 2):
                for k in range(5):
                    xx = -1.6 + k * 0.8
                    beam('smola2', (xx, -2.04, 4.3), (xx * 0.83, -1.7, 17.5), 0.1, 0.12)
                wall_box('smola2', -2.3, 2.3, -2.35, -1.9, 4.1, 4.6)
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('smola2', (sx * 2.05, sy * 2.05, 4.3), (sx * 1.7, sy * 1.7, 17.6), 0.42)
        # windows up the tower
        for (f, z) in ((0, 8.2), (0, 13.0), (1, 14.6), (2, 14.6)):
            with local((0, 0, 0), f * math.pi / 2):
                win((0, -2.06 + (z - 4.2) * 0.026, z), '-y', 0.95, 1.6, shutters=False)
        # the carved fish on the front, the haven's sign
        fish_sign((-0.15, -2.2, 10.7), 0.0, 1.0, 'zloto')
        # the gallery on brackets, its rail
        for f in range(4):
            with local((0, 0, 0), f * math.pi / 2):
                for xx in (-1.5, 1.5):
                    beam('smola2', (xx, -1.75, 16.0), (xx, -2.7, 17.5), 0.28)
                boxr('smola2', -2.9, 2.9, -2.9, -2.7, 19.5, 19.75)
                for k in range(5):
                    boxr('drewno', -2.7 + k * 1.35 - 0.1, -2.7 + k * 1.35 + 0.1, -2.88, -2.7, 17.9, 19.5)
        ring('stare', 17.5, 17.95, 2.95, 2.95)
        # the lamp room: posts, the great lantern, the cap
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('smola2', sx * 1.55 - 0.2, sx * 1.55 + 0.2, sy * 1.55 - 0.2, sy * 1.55 + 0.2, 17.9, 22.6)
        boxr('metal', -1.0, 1.0, -1.0, 1.0, 17.9, 18.5)
        cyl('ogien', (0, 0, 18.5), 0.95, 2.9, 8)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            boxr('metal', 0.98 * math.cos(a) - 0.07, 0.98 * math.cos(a) + 0.07, 0.98 * math.sin(a) - 0.07, 0.98 * math.sin(a) + 0.07, 18.5, 21.4)
        cyl('metal', (0, 0, 21.4), 1.15, 0.5, 8, 0.4)
        LIGHTS.append((tuple(P((0, 0, 20.0))), 900, 34, (1.0, 0.66, 0.34)))
        ring('smola2', 22.5, 22.9, 2.0, 2.0)
        for k in range(4):
            a, b_ = 2.75 - k * 0.68, 2.75 - (k + 1.1) * 0.66
            ring(('dachowka', 'dachowka2')[k % 2], 22.75 + k * 1.05, 22.75 + (k + 1.1) * 1.05, a, max(b_, 0.08))
        # the vane: a fish on a rod
        cyl('metal', (0, 0, 26.6), 0.09, 2.6, 5)
        fish_sign((0.1, 0.0, 28.6), 0.55, 0.95, 'zloto')


def billet(a, b_, r=0.37, n=5):
    """A split log lying along x from the pile's back a to its cut end b_: bark, a pale end with a ring."""
    a, b_ = Vector(a), Vector(b_)
    s = 1 if b_.x > a.x else -1
    ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for k in range(n):
        (y0, z0), (y1, z1) = ring[k], ring[(k + 1) % n]
        q = [(a.x, a.y + y0, a.z + z0), (b_.x, a.y + y0, a.z + z0), (b_.x, a.y + y1, a.z + z1), (a.x, a.y + y1, a.z + z1)]
        face('drewno', *(q[::-1] if s > 0 else q))
    e = [(b_.x, b_.y + y, b_.z + z) for y, z in ring]
    face('sloj', *(e if s > 0 else e[::-1]))


def bollard(x, y, z=DZ):
    cyl('belki', (x, y, z), 0.42, 1.35, 6, 0.36)
    band('lina', (x, y, z + 0.5), 0.47, 0.4, 6)
    cyl('drewno', (x, y, z + 1.35), 0.5, 0.18, 6, 0.36)


def smokehouse():
    """The smokehouse, its open front to the yard: rows of golden fish over the glow."""
    global G
    G = 'wedzarnia'
    W, D, H = 6.5, 6.0, 6.0
    with at((-33.0, -20.5), 0.75), local((0, 0, DZ)):
        boxr('kamien', -W / 2, W / 2, -D / 2, D / 2, -0.4, 2.2)
        rr = random.Random(4)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W, D, f):
                for k in range(7):
                    xx, zz = rr.uniform(-ww / 2 + 0.6, ww / 2 - 0.6), rr.uniform(0.1, 1.6)
                    if f == '-y' and abs(xx) < 2.4:
                        continue
                    wall_box(('kamien2', 'k_dark')[k % 2], xx - 0.5, xx + 0.5, -0.1, 0.1, zz, zz + 0.42)
        boxr('sadza', -W / 2 + 0.1, W / 2 - 0.1, -D / 2 + 0.1, D / 2 - 0.1, 2.2, H)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W - 0.2, D - 0.2, f):
                for i in range(int(ww / 1.1)):
                    x = -ww / 2 + 0.6 + i * 1.1
                    if f != '-y' or abs(x) > 1.9:
                        wall_box(('drewno', 'belki')[i % 2], x - 0.34, x + 0.34, -0.14, 0.02, 2.3, H - 0.1)
                wall_box('belki', -ww / 2, ww / 2, -0.25, 0.05, 2.1, 2.5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * W / 2 - 0.35, sx * W / 2 + 0.35, sy * D / 2 - 0.35, sy * D / 2 + 0.35, -0.4, H)
        shingle(W, D, H, 3.6, 0.9, ('dach', 'dach2'), 4, 'sadza', seed=8)
        boxr('sadza', -0.9, 0.9, -D / 2 + 0.8, D / 2 - 0.8, H + 2.6, H + 4.6)
        for s in (-1, 1):
            for y in (-1.5, 0.0, 1.5):
                boxr('szczelina', s * 0.93 - 0.04, s * 0.93 + 0.04, y - 0.45, y + 0.45, H + 3.7, H + 4.3)
        with local((0, 0, H + 4.55), 0):
            shingle(1.8, D - 1.6, 0, 0.9, 0.5, ('dach', 'dach2'), 2, None, False)
        # the open mouth: soot, glow, two rows of smoked fish
        boxr('belki', -2.1, 2.1, -D / 2 - 0.3, -D / 2 + 0.1, -0.2, 5.3)
        boxr('szczelina', -1.75, 1.75, -D / 2 - 0.36, -D / 2 + 0.2, 0.05, 4.95)
        for k in range(5):
            rock('zar' if k % 2 == 0 else 'sadza', (-1.2 + k * 0.6, -D / 2 - 0.42, 0.18), (0.4, 0.25, 0.28), 60 + k, 7)
        for z in (2.85, 4.3):
            beam('drewno', (-1.75, -D / 2 - 0.5, z + 0.35), (1.75, -D / 2 - 0.5, z + 0.35), 0.13)
            for k in range(5):
                fish_((-1.36 + k * 0.68, -D / 2 - 0.5, z - 0.36), math.pi / 2, 0.59, hang=True, m=('ryba2', 'ryba3')[(k + int(z)) % 2])
        LIGHTS.append((tuple(P((0, -D / 2 - 0.9, 0.9))), 90, 10, (1.0, 0.45, 0.15)))
        with local((-2.05, -D / 2 - 0.32, 0), -1.95):      # the door leaf swung back
            boxr('drzwi', -3.3, 0, -0.12, 0.12, 0.1, 4.9)
            for z in (1.0, 3.6):
                boxr('metal', -3.1, 0.0, -0.18, 0.18, z, z + 0.2)
        # chopped wood along the side and a stump
        for row in range(3):
            for k in range(6 - row):
                y = -D / 2 + 0.8 + k * 0.85 + row * 0.42
                billet((W / 2 + 0.3, y, 0.3 + row * 0.66), (W / 2 + 2.0, y, 0.3 + row * 0.66))
        log('drewno', (4.6, -5.2, -0.4), (4.6, -5.2, 1.2), 0.65, 8)
        cyl('sloj', (4.6, -5.2, 1.2), 0.56, 0.05, 8)


def fish_rack(c, rz, L=6.0, rows=3, n=6, seed=1):
    """Drying rack: two A-shaped ends in the ground, poles with split fish hung by the tail."""
    rr = random.Random(seed)
    with at(c, rz):
        zz = [gz(*(X() @ Vector((x, 0, 0))).xy) for x in (-L / 2, L / 2)]
        z0 = max(zz)
        with local((0, 0, z0)):
            for x in (-L / 2, L / 2):
                for s in (-1, 1):
                    beam('stare2', (x, s * 1.62, -0.6), (x, -s * 0.12, 5.2), 0.26)
            beam('drewno', (-L / 2 - 0.5, 0, 5.1), (L / 2 + 0.5, 0, 5.1), 0.24)
            for r in range(rows):
                z = 1.55 + r * 1.5
                for s in ((-1, 1) if r < rows - 1 else (0,)):
                    yy = s * (1.62 - (z + 1.4) / 5.8 * 1.74)
                    beam('drewno', (-L / 2 - 0.3, yy, z + 0.8), (L / 2 + 0.3, yy, z + 0.8), 0.15)
                    for k in range(n):
                        x = -L / 2 + 0.6 + k * (L - 1.2) / (n - 1)
                        fish_((x, yy, z - (0.12 if r < rows - 1 else 0.3)), math.pi / 2 + rr.uniform(-0.25, 0.25), rr.uniform(0.6, 0.7), hang=True,
                              m=('ryba', 'ryba2', 'ryba3', 'ryba')[(k + r) % 4])


def neighbours():
    global G
    G = 'dom1'
    cottage((-47.0, -38.0), math.pi - 0.25, 12.0, 9.0, H=7.2, roofm='strzecha', rise=6.2, seed=41, chim=1)
    with at((-47.0, -38.0), math.pi - 0.25):
        for (a, b_) in (((-8.0, 6.5), (-8.0, 14.0)), ((-8.0, 14.0), (2.5, 14.0)), ((5.5, 14.0), (8.0, 14.0)), ((8.0, 14.0), (8.0, 6.5))):
            fence_wattle(a, b_, 2.0)
        for k in range(3):
            boxr('ziemia2', -7.2, 2.0, 7.6 + k * 2.0, 9.2 + k * 2.0, DZ - 0.2, DZ + 0.22)
            for j in range(4):
                ell('kapusta', (-6.0 + j * 2.2, 8.4 + k * 2.0, DZ + 0.5), (0.62, 0.62, 0.42), 5, 3)
    G = 'dom2'
    cottage((-27.5, -50.0), 0.95, 11.0, 8.5, H=7.2, roofm='dachowka', rise=5.8, seed=42, chim=-1, shutter='okiennice')
    G = 'dom3'
    cottage((46.0, -26.0), -math.pi / 2 + 0.15, 12.0, 9.0, H=7.4, roofm='strzecha', rise=6.4, seed=43, chim=1, shutter='czerwien')
    with at((46.0, -26.0), -math.pi / 2 + 0.15):
        barrel((6.9, -3.0, DZ - 0.05), 1.0)
        barrel((7.1, -1.0, DZ - 0.05), 0.85)
    # clothes line beside the east cottage
    G = 'rekwizyty'
    a, b_ = Vector((39.5, -14.5, 0)), Vector((50.5, -12.5, 0))
    za, zb = gz(a.x, a.y), gz(b_.x, b_.y)
    for p, z in ((a, za), (b_, zb)):
        cyl('stare2', (p.x, p.y, z - 0.5), 0.2, 6.6, 6)
    t0, tm_, t1 = Vector((a.x, a.y, za + 5.8)), Vector(((a.x + b_.x) / 2, (a.y + b_.y) / 2, 8.2)), Vector((b_.x, b_.y, zb + 5.8))
    beam('lina', t0, tm_, 0.07)
    beam('lina', tm_, t1, 0.07)
    d = (b_ - a).normalized()
    for (t, w, h, m) in ((0.17, 1.8, 2.4, 'plotno'), (0.36, 1.5, 1.8, 'okiennice'), (0.6, 2.2, 2.8, 'plotno'), (0.82, 1.4, 1.6, 'czerwien')):
        p = a + (b_ - a) * t
        zt = (t0.z + (tm_.z - t0.z) * t * 2 if t < 0.5 else tm_.z + (t1.z - tm_.z) * (t * 2 - 1))
        q0, q1 = p - d * w / 2, p + d * w / 2
        face(m, (q0.x, q0.y, zt - h), (q1.x, q1.y, zt - h + 0.15), (q1.x, q1.y, zt), (q0.x, q0.y, zt))
        face(m, (q0.x, q0.y, zt), (q1.x, q1.y, zt), (q1.x, q1.y, zt - h + 0.15), (q0.x, q0.y, zt - h))


def fishing_spot(name, c, rz):
    """A fishing place on the deck at c, local +Y = towards the water: bench, rod in its forked stake, bucket, a post with
    the lantern on its top and the carved fish."""
    x, y = c
    SPOTS.append((name, x, y, rz))
    with local((x, y, DZ), rz):
        bench((0, -1.2, 0), 0.0, 3.0)
        boxr('belki', 1.9, 2.3, 0.6, 1.0, -0.6, 1.6)
        beam('belki', (2.1, 0.8, 1.5), (2.45, 0.8, 2.2), 0.14)
        beam('belki', (2.1, 0.8, 1.5), (1.75, 0.8, 2.2), 0.14)
        beam('drewno', (2.3, -1.6, 0.05), (2.0, 7.2, 4.6), 0.13)
        cyl('metal', (2.25, -0.6, 0.45), 0.2, 0.4, 5, rot=(math.radians(-64), 0, 0))
        beam('lina', (2.0, 7.2, 4.6), (2.0, 7.4, -0.15 - DZ), 0.04)
        cyl('czerwien', (2.0, 7.4, -DZ - 0.1), 0.22, 0.35, 6)
        cyl('papier', (2.0, 7.4, -DZ + 0.22), 0.16, 0.25, 6, 0.04)
        bucket((-1.6, 0.3, 0), fish=True)
        boxr('belki', -2.45, -2.0, 0.8, 1.25, -0.6, 4.4)
        boxr('drewno', -2.65, -1.8, 0.6, 1.45, 4.4, 4.6)
        lantern((-2.22, 1.02, 4.6 + 0.7 * 0.7), 0.7, 120, 14)
        fish_sign((-2.2, 0.72, 3.0), 0.0, 0.9)


def quay():
    """The walk along the shore west of the jetty: worn boards on piles between the bank and the water."""
    deck(-25.0, -2.8, -9.85, -5.2, along='x', step=5.6, posts=(), pw_=1.55)
    boxr('belki', -25.1, -2.65, -5.2, -4.8, 1.6, DZ + 0.12)
    for k in range(4):
        bollard(-23.6 + k * 5.6, -5.75)


def jetty():
    global G
    G = 'pomost'
    # stones where the bank meets the boards, both sides of the root
    for k, (x, y) in enumerate(((3.6, -6.5), (4.6, -4.6), (3.5, -2.6), (6.2, -3.4), (-25.9, -8.2), (-26.4, -5.6), (-25.6, -3.8), (8.0, -2.0))):
        rock(('kamien', 'kamien2', 'k_dark')[k % 3], (x, y, gz(x, y) + 0.1), (1.3, 1.1, 0.9), 300 + k, 9)
    boxr('kamien', -2.9, 2.9, -10.4, -7.9, 1.2, DZ - 0.02)
    for k in range(3):
        boxr(('kamien2', 'kamien')[k % 2], -2.8 + k * 1.9, -1.0 + k * 1.9, -10.6, -9.1, 2.0, DZ + 0.06 + 0.04 * (k % 2))
    quay()
    deck(-2.6, 2.6, -8.0, 28.0, along='y', step=6.0, posts='ends', brace=False, pw_=1.6)
    deck(-15.0, 15.0, 28.0, 35.0, along='x', step=6.0, posts='ends', brace='sea', pw_=1.75)
    deck(2.6, 8.6, 13.0, 18.5, along='x', step=6.0, posts='ends', pw_=1.5)
    deck(-7.0, -2.6, 4.0, 8.0, along='x', step=6.0, pw_=1.5)
    for (x, y, rz) in ((-7.0, 6.0, -math.pi / 2), (8.6, 15.7, math.pi / 2), (-15.0, 31.5, -math.pi / 2)):
        with local((x, y, 0), rz):
            for s in (-1, 1):
                boxr('belki', s * 0.75 - 0.12, s * 0.75 + 0.12, -0.6, -0.35, -2.6, DZ + 1.4)
            for k in range(6):
                boxr('stare', -0.7, 0.7, -0.58, -0.36, -1.65 + k * 0.85, -1.45 + k * 0.85)
    for (x, y) in ((-2.0, 2.0), (-2.1, 11.6), (-6.4, 4.6), (-2.1, 24.2), (-14.2, 28.8), (14.3, 29.0)):
        bollard(x, y)
    coil((-1.2, 3.6, DZ), 0.65)
    coil((-12.4, 29.3, DZ), 0.7)
    lamp_post(2.05, -6.4, 7.0)
    lamp_post(-2.05, 9.6, 7.0)
    lamp_post(2.05, 26.0, 7.0)
    fishing_spot('A', (-11.0, 33.2), 0.0)
    fishing_spot('B', (1.5, 33.2), 0.0)
    fishing_spot('C', (11.5, 33.2), 0.0)
    fishing_spot('D', (6.6, 16.8), -math.pi / 2)
    crate_((-5.2, 30.2, DZ), 0.8, 0.3)
    barrel((-13.9, 34.0, DZ), 0.8)
    barrel((14.0, 34.1, DZ), 0.75)
    for k in range(3):
        cyl('wiklina', (-8.6 + k * 1.3, 29.2, DZ), 0.55, 1.8, 7, 0.4)
        band('belki', (-8.6 + k * 1.3, 29.2, DZ + 0.4), 0.57, 0.12, 7)
    # on the quay: nets on their racks, traps, barrels, floats
    net_rack((-20.4, -7.7, DZ), math.pi / 2, 5.6)
    net_rack((-8.7, -7.75, DZ), math.pi / 2, 4.6)
    barrel((-11.9, -6.7, DZ), 0.9)
    crate_((-13.6, -6.6, DZ), 0.8, 0.2)
    for k in range(3):
        with local((-24.0 + 0.1 * k, -9.4 + k * 1.15, DZ), 0.1):
            log('wiklina', (0, 0, 0.52), (2.0, 0, 0.45), 0.52, 7, r2=0.25)
            cyl('szczelina', (0.03, 0, 0.52), 0.4, 0.04, 7, rot=(0, -math.pi / 2, 0))


def slip_z(y):
    """The top of the slipway's rails at y: from the lawn down into the water, over the game's bank."""
    return 3.12 - max(0.0, y + 9.5) * 0.24


def boathouse():
    global G
    G = 'szopa'
    W, D, H = 12.0, 22.0, 7.5
    cx, cy = 30.0, -1.0
    with local((cx, cy, 0), 0):
        z0 = -0.6
        for y in (-3.0, 2.0, 7.0, 10.5):
            for x in (-W / 2 + 2.4, W / 2 - 2.4):
                pile(x, y, DZ - 1.1)
        for s in (-1, 1):
            boxr('belki', s * W / 2 - s * 2.6, s * W / 2, -D / 2, D / 2, DZ - 1.1, DZ - 0.4)
            n = 13
            for k in range(n):
                ya = -D / 2 + k * D / n
                plank(('deski', 'stare', 'stare2')[(k * 5) % 3], min(s * W / 2, s * (W / 2 - 2.6)), max(s * W / 2, s * (W / 2 - 2.6)),
                      ya + 0.04, ya + D / n - 0.04, DZ - 0.4, DZ)
        boxr('stare', -W / 2, W / 2, -D / 2, -D / 2 + 2.4, DZ - 0.4, DZ)
        for s in (-1, 1):
            boxr('stare2', s * W / 2 - 0.25, s * W / 2 + 0.25, -D / 2, D / 2, z0, DZ + H)
            with on_face(W + 0.5, D, '+x' if s > 0 else '-x'):
                rr = random.Random(5 + s)
                for i in range(int(D / 1.4)):
                    x = -D / 2 + 0.75 + i * 1.4
                    m = ('deski', 'stare', 'drewno', 'stare')[rr.randint(0, 3)]
                    wall_box(m, x - 0.62, x + 0.62, -0.08 - 0.08 * (i % 2), 0.02, z0, DZ + H - 0.3)
                wall_box('belki', -D / 2, D / 2, -0.34, 0.05, DZ + H - 0.6, DZ + H)
                wall_box('belki', -D / 2, D / 2, -0.34, 0.05, DZ - 0.2, DZ + 0.3)
                for x in (-3.0, 3.6):
                    win((x, -0.16, DZ + 4.5), '-y', 1.5, 1.6, lit=True, shutters=False)
        # the back to the yard: weathered boards, double doors, a net, oars, a lamp, a boat's carved board
        boxr('stare2', -W / 2, W / 2, -D / 2 - 0.25, -D / 2 + 0.25, DZ - 1.6, DZ + H)
        with local((0, -D / 2 - 0.25, DZ)):
            rr = random.Random(15)
            for i in range(9):
                x = -W / 2 + 0.75 + i * 1.31
                wall_box(('deski', 'stare', 'drewno', 'stare')[rr.randint(0, 3)], x - 0.6, x + 0.6, -0.08 - 0.08 * (i % 2), 0.02, -0.6, H - 0.1)
            wall_box('belki', -W / 2, W / 2, -0.4, 0.0, H - 0.6, H)
            for s in (-1, 1):
                with local((s * 1.62, 0, 0)):
                    wall_box('belki', -1.62, 1.62, -0.24, 0.0, 0, 6.0)
                    for i in range(3):
                        wall_box(('kadlub', 'drewno')[i % 2], -1.45 + i * 0.97, -0.52 + i * 0.97, -0.38, 0.0, 0.1, 5.8)
                    for z in (0.9, 4.7):
                        wall_box('metal', -1.4, 1.4, -0.46, -0.36, z, z + 0.2)
            wall_lamp(4.5, -0.16, 4.6, 0.75)
            for k in range(2):
                oar((-4.3 - k * 0.7, -0.75 - 0.05 * k, 0.05), (-4.2 - k * 0.7, -0.35, 6.2))
            crate_((4.7, -1.3, -0.05), 0.95, 0.12)
            crate_((4.6, -1.35, 1.66), 0.75, -0.3)
            barrel((-5.2, -1.6, -0.05), 0.9)
            # the gable: boards, the carved fish over the doors
            for k in range(-4, 5):
                x = k * 1.25
                wall_box('drewno', x - 0.09, x + 0.09, -0.02, 0.2, H, H + 5.7 * (1 - abs(x) / 6.25))
            fish_sign((0, -0.15, H + 2.2), 0.0, 1.7, 'zloto')
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * W / 2 - 0.45, sx * W / 2 + 0.45, sy * D / 2 - 0.45, sy * D / 2 + 0.45, -1.4, DZ + H)
        shingle(W + 0.5, D, DZ + H, 6.2, 1.3, ('dachowka', 'dachowka2'), 7, 'deski', seed=21)
        boxr('belki', -W / 2, W / 2, D / 2 - 0.35, D / 2 + 0.25, DZ + H - 1.2, DZ + H)
        fish_sign((0, D / 2 + 0.45, DZ + H + 2.0), math.pi, 1.6)
        with local((W / 2 - 0.1, D / 2 + 0.45, 0), math.pi):
            wall_lamp(0, 0, DZ + 5.0, 0.7)
        rowboat((0, 3.6, 0.0), 0.0, 7.6, 2.8, oars=True)
        net((-W / 2 + 0.5, -6.0, DZ + 6.5), (-W / 2 + 0.5, 2.0, DZ + 6.5), (-W / 2 + 0.7, -5.0, DZ + 2.2), (-W / 2 + 0.7, 1.0, DZ + 2.6), nu=9, nv=5, sag=1.0)
        crate_((W / 2 - 1.3, -7.4, DZ), 0.8, 0.1)
        crate_((W / 2 - 1.3, -5.8, DZ), 0.75, -0.2)
    with local((cx - W / 2 + 1.3, -9.2, DZ)):      # a light over the boats, on a barrel
        barrel((0, 0, 0), 0.95)
        lantern((0, 0, 1.71 + 0.63), 0.9, 160, 16)
    # a warm lamp on a shelf of the east wall, over the walkway: it lights the boat and the boards from the water's gate on
    with local((cx + W / 2 - 0.25, 1.6, DZ + 3.7)):
        boxr('deski', -0.95, 0.0, -1.5, 1.5, -0.16, 0.0)
        for y in (-1.1, 1.1):
            beam('belki', (-0.05, y, -0.95), (-0.8, y, -0.14), 0.18)
        lantern((-0.5, -0.35, 0.7 * 0.85), 0.85, 100, 20)
        LIGHTS.append((tuple(P((-1.6, -0.35, 1.0))), 700, 20, (1.0, 0.66, 0.34)))      # its light, out in the room
        cyl('wiklina', (-0.5, 0.85, 0.0), 0.32, 0.5, 6, 0.4)
    # the slipway beside it, laid on the bank: two rails on sleepers, a boat drawn halfway up
    ang = math.atan(0.24)
    for x in (19.6, 21.8):
        beam('belki', (x, -9.9, slip_z(-9.5) - 0.2), (x, 6.0, slip_z(6.0) - 0.25), 0.5, 0.45)
    for k in range(9):
        y = -9.2 + k * 1.75
        beam('stare', (18.6, y, slip_z(y) - 0.42), (22.8, y, slip_z(y) - 0.42), 0.5, 0.75)
    G = 'lodzie'
    with local((20.7, -5.6, slip_z(-5.6) + 0.5), 0, rx=-ang):
        rowboat((0, 0, 0), 0.0, 6.8, 2.6, oars=True)
        for y in (-1.6, 1.8):
            for s in (-1, 1):
                hull('belki', [(s * 1.35, y + e, -0.6) for e in (-0.25, 0.25)] + [(s * 0.8, y + e, -0.6) for e in (-0.25, 0.25)] + [(s * 1.28, y + e, 0.35) for e in (-0.25, 0.25)])
    # a boat being tarred, keel up on two low trestles
    with local((14.6, -14.6, DZ), 0.45):
        for y in (-2.0, 2.0):
            for s in (-1, 1):
                beam('belki', (s * 1.5, y, -0.4), (s * 0.9, y, 1.85), 0.26)
            beam('belki', (-1.5, y, 1.75), (1.5, y, 1.75), 0.3)
        rowboat((0, 0, 3.1), 0.0, 6.6, 2.6, oars=False, tilt=math.pi)
        cyl('metal', (2.6, -1.2, -0.05), 0.5, 0.9, 8, 0.6)
        cyl('szczelina', (2.6, -1.2, 0.78), 0.5, 0.03, 8)
    # moored: by the landing, off the T's west end, at the weir
    rowboat((-11.6, 6.6, 0.0), 0.12, 6.8, 2.6)
    rowboat((17.6, 30.6, 0.0), -0.1, 6.6, 2.6, oars=False)
    rowboat((-30.0, 12.5, 0.0), 0.7, 6.0, 2.4, oars=False)
    cutter((-6.1, 17.2), 0.03)
    G = 'pomost'
    rope((-6.4, 4.6, DZ + 0.9), (-10.9, 4.0, 1.15), 0.5, 0.1)
    rope((14.3, 29.0, DZ + 0.9), (17.2, 28.2, 1.15), 0.5, 0.1)
    rope((-2.1, 11.6, DZ + 0.9), (-4.6, 12.6, 1.9), 0.35, 0.12)
    rope((-2.1, 24.2, DZ + 0.9), (-5.6, 23.2, 2.2), 0.35, 0.12)


def cutter(c, rz):
    """The fisher's sailing boat at the jetty: a half deck, one raked mast, the brown sail furled on its boom."""
    with local((c[0], c[1], 0), rz):
        L, B = 12.5, 4.6
        T = [0.0, 0.1, 0.35, 0.65, 0.88, 1.0]
        F = [0.62, 0.84, 1.0, 0.94, 0.52, 0.07]
        ZT = [1.95, 1.8, 1.65, 1.75, 2.2, 2.7]
        KZ = [-0.5, -1.0, -1.2, -1.15, -0.7, 0.2]
        secs = []
        for t, f, zt, kz in zip(T, F, ZT, KZ):
            y, w = -L / 2 + t * L, B / 2 * f
            ins = min(0.22, w * 0.5)
            secs.append([(-w, y, zt), (-w * 0.98, y, 0.75), (-w * 0.62, y, -0.35 if 0 < t < 1 else 0.2), (0, y, kz), (w * 0.62, y, -0.35 if 0 < t < 1 else 0.2),
                         (w * 0.98, y, 0.75), (w, y, zt), (w - ins, y, zt), (w - ins, y, 0.9), (-(w - ins), y, 0.9), (-(w - ins), y, zt)])
        loft(['pas', 'kadlub', 'kadlub2', 'kadlub2', 'kadlub', 'pas', 'deski', 'stare', 'stare', 'stare', 'deski'], secs,
             inward={7, 8, 9}, caps=('kadlub', 'kadlub'))
        beam('belki', (0, L / 2 + 0.05, 0.0), (0, L / 2 + 0.25, 3.3), 0.4)
        # half deck in the bow, thwarts, a fish crate, a basket
        hull('stare', [(s * B / 2 * f * 0.9, -L / 2 + t * L, z - 0.12 - e) for s in (-1, 1) for t, f, z in ((0.62, 0.95, 1.72), (0.88, 0.5, 2.15), (0.985, 0.1, 2.6)) for e in (0, 0.18)])
        for y in (-3.4, -0.6):
            boxr('deski', -B / 2 + 0.25, B / 2 - 0.25, y - 0.4, y + 0.4, 1.3, 1.5)
        crate_((0.9, -2.0, 0.9), 0.62, 0.2)
        basket((-0.9, -2.0, 0.9))
        # mast and the furled sail
        mx = 1.6
        log('drewno', (0, mx, 0.2), (0, mx - 0.7, 15.6), 0.24, 7, r2=0.13)
        log('drewno', (0, mx - 0.3, 3.5), (0, -L / 2 - 0.4, 4.1), 0.14, 6)
        pts = [(0, mx - 0.7, 3.85, 0.42), (0, -1.6, 4.05, 0.5), (0, -4.2, 4.25, 0.42), (0, -L / 2 + 0.1, 4.3, 0.2)]
        for a, b_ in zip(pts, pts[1:]):
            log('zagiel', a[:3], b_[:3], a[3], 7, r2=b_[3])
        for (y, z, r) in ((0.0, 3.95, 0.52), (-2.9, 4.15, 0.52), (-4.9, 4.27, 0.4)):
            cyl('lina', (0, y, z), r, 0.16, 7, rot=(math.pi / 2, 0, 0))
        for p in ((0, L / 2 + 0.1, 3.0), (-B / 2 + 0.1, -0.4, 1.7), (B / 2 - 0.1, -0.4, 1.7)):
            beam('lina', (0, mx - 0.62, 14.4), p, 0.07)
        # the masthead's red pennant
        face('czerwien', (0, mx - 0.72, 15.4), (0, mx - 3.4, 14.8), (0, mx - 0.68, 14.4))
        face('czerwien', (0, mx - 0.68, 14.4), (0, mx - 3.4, 14.8), (0, mx - 0.72, 15.4))
        boxr('korek', B / 2 + 0.02, B / 2 + 0.4, -2.8, -2.3, 0.6, 1.4)
        boxr('korek', B / 2 + 0.02, B / 2 + 0.4, 0.9, 1.4, 0.6, 1.4)


def weir():
    global G
    G = 'jaz'
    rr = random.Random(21)
    apex = Vector((-38.0, 18.0))
    for start in (Vector((-49.0, 3.0)), Vector((-27.5, 3.5))):
        n = int((apex - start).length / 1.7)
        pts = []
        for i in range(n + 1):
            p = start + (apex - start) * (i / n)
            if i == n:
                p = apex + (start - apex).normalized() * 1.2
            h = 1.4 + rr.uniform(0, 0.7)
            pts.append((p, h))
            log('pal', (p.x, p.y, gz(p.x, p.y) - 0.7), (p.x + rr.uniform(-0.1, 0.1), p.y, h), 0.2, 5)
        for i in range(1, len(pts)):
            (p0, _), (p1, _) = pts[i - 1], pts[i]
            for k, z in enumerate((0.2, 0.85)):
                off = 0.1 if (i + k) % 2 else -0.1
                beam('wiklina', (p0.x + off, p0.y, z), (p1.x - off, p1.y, z), 0.46, 0.16)
    a, b_ = Vector((apex.x, apex.y - 0.6, 0.1)), Vector((apex.x, apex.y + 6.0, 0.1))
    log('wiklina', a, b_, 1.2, 8, r2=0.3)
    cyl('szczelina', (a.x, a.y - 0.05, a.z), 1.0, 0.1, 8, rot=(math.pi / 2, 0, 0))
    for t in (0.15, 0.45, 0.75):
        p = a + (b_ - a) * t
        r = 1.2 + (0.3 - 1.2) * t + 0.08
        cyl('drewno', (p.x, p.y + 0.1, p.z), r + 0.06, 0.3, 8, rot=(math.pi / 2, 0, 0))
    for x in (apex.x - 1.8, apex.x + 1.8):
        y = apex.y + 4.0
        log('pal', (x, y, gz(x, y) - 0.7), (x, y, 3.2), 0.16, 5)
        hull('czerwien', [(x, y, 3.0), (x + 0.1, y + 0.9, 2.6), (x, y, 2.2), (x + 0.1, y + 0.6, 2.2)])


def reed(cx, cy, n, rr, spread=1.7):
    """A clump of reeds and cat-tails rooted in the game's ground: bent blades of three widths."""
    for k in range(max(6, n - 5)):
        a, d = rr.uniform(0, 2 * math.pi), rr.uniform(0, spread)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        g = gz(x, y)
        z0 = g - 0.35
        h = max(g, 0) + rr.uniform(2.6, 5.0)
        lx, ly = rr.uniform(-0.9, 0.9), rr.uniform(-0.9, 0.9)
        w = rr.uniform(0.15, 0.25)
        mid = (x + lx * 0.25, y + ly * 0.25, z0 + (h - z0) * 0.55)
        ca, sa = math.cos(a) * w, math.sin(a) * w
        m = ('trzcina', 'trzcina2', 'trzcina3')[k % 3]
        base = [(x - ca, y - sa, z0), (x + ca, y + sa, z0), (x - sa * 0.7, y + ca * 0.7, z0)]
        mids = [(mid[0] - ca * 0.9, mid[1] - sa * 0.9, mid[2]), (mid[0] + ca * 0.9, mid[1] + sa * 0.9, mid[2]), (mid[0] - sa * 0.6, mid[1] + ca * 0.6, mid[2])]
        tip = (x + lx, y + ly, h)
        for i in range(3):
            j = (i + 1) % 3
            face(m, base[i], base[j], mids[j], mids[i])
            face(m, mids[i], mids[j], tip)
    for k in range(max(1, n // 5)):
        x, y = cx + rr.uniform(-1.2, 1.2), cy + rr.uniform(-1.2, 1.2)
        g = gz(x, y)
        h = max(g, 0) + rr.uniform(4.0, 5.6)
        q = [(x + 0.08 * math.cos(t), y + 0.08 * math.sin(t)) for t in (0.3, 2.4, 4.5)]
        for i in range(3):
            (xa, ya), (xb, yb) = q[i], q[(i + 1) % 3]
            face('trzcina', (xa, ya, g - 0.3), (xb, yb, g - 0.3), (xb, yb, h - 1.2), (xa, ya, h - 1.2))
        cyl('trzcina', (x, y, h - 0.32), 0.07, 0.4, 3, 0.0)
        cyl('palka', (x, y, h - 1.3), 0.23, 1.0, 5, 0.19)


def lily(x, y, r, a, m, rr, flower=False):
    b = bm(m)
    pts = [(x, y, 0.07)] + [(x + r * math.cos(a + 0.35 + i * (2 * math.pi - 0.7) / 7), y + r * math.sin(a + 0.35 + i * (2 * math.pi - 0.7) / 7), 0.07) for i in range(8)]
    b.faces.new([b.verts.new(X() @ Vector(p)) for p in pts])
    if flower:
        for j in range(5):
            an = j * 2 * math.pi / 5
            hull('kwiat2', [(x, y, 0.1), (x + 0.45 * math.cos(an - 0.3), y + 0.45 * math.sin(an - 0.3), 0.25),
                            (x + 0.45 * math.cos(an + 0.3), y + 0.45 * math.sin(an + 0.3), 0.25), (x + 0.3 * math.cos(an), y + 0.3 * math.sin(an), 0.55)])
        cyl('kwiat', (x, y, 0.15), 0.15, 0.3, 5)


def reeds_lilies():
    global G
    G = 'brzeg'
    rr = random.Random(5)
    for (cx, cy, n) in ((-55, -8, 13), (-51, -5, 12), (-46, -4, 14), (-41, -3.4, 12), (-34, -2, 13), (-30, -1.0, 12), (-27.5, 0.5, 9), (-19, -2.6, 10),
                        (5.5, 2.0, 12), (12, 2.6, 13), (15.5, 5.0, 11), (17, 1.8, 9), (39, -0.6, 13), (43, 1.5, 12), (47.5, 4, 13), (52, 9, 12),
                        (34, 19, 12), (45, 19, 11), (39, 27, 13), (50, 25, 10), (32, 26, 9)):
        reed(cx, cy, n, rr)
    for (cx, cy, n) in ((-21, 9, 8), (-15, 17, 5), (-25, 21, 6), (14, 9, 5), (26, 17, 5), (-49, 14, 6), (-12, 24, 4), (22, 24, 4), (45, 11, 6)):
        for k in range(n):
            x, y = cx + rr.uniform(-3.6, 3.6), cy + rr.uniform(-2.8, 2.8)
            if gz(x, y) > -0.35 or (24 < x < 36 and y < 12):
                continue
            lily(x, y, rr.uniform(0.7, 1.35), rr.uniform(0, 6.28), ('lisc', 'lisc2', 'lisc')[k % 3], rr, k % 3 == 0)
    # racks of drying fish and a gutting table (whole fish) west of the house
    fish_rack((-41.0, -15.5), 0.35, 6.0, 3, 6, seed=3)
    fish_rack((-1.8, -36.0), 0.95, 5.6, 3, 6, seed=4)
    net_rack((-35.5, -37.0, DZ), 0.75, 6.0)
    with local((-23.6, -14.0, DZ), 0.1):
        boxr('deski', -2.0, 2.0, -0.8, 0.8, 2.6, 2.9)
        for x in (-1.6, 1.6):
            for y in (-0.55, 0.55):
                boxr('belki', x - 0.15, x + 0.15, y - 0.15, y + 0.15, -0.3, 2.6)
        for k in range(3):
            fish_((-1.0 + k * 0.9, 0.1, 3.0), 0.3 * k, 0.7)
        bucket((2.8, 0.4, -0.05))
        basket((-2.8, 0.0, -0.05))


# ---------------------------------------------------------------- the yard's floor
def earth(outline, up=0.08, m='ziemia'):
    """A patch of trodden earth lying in the lawn: a flat top `up` over the ground, its rim sinking into it."""
    n = len(outline)
    cx, cy = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n
    b = bm(m)
    top = [b.verts.new((x, y, gz(x, y) + up)) for x, y in outline]
    rim = []
    for x, y in outline:
        d = Vector((x - cx, y - cy)).normalized() * 0.9
        rim.append(b.verts.new((x + d.x, y + d.y, gz(x + d.x, y + d.y) - 0.25)))
    mid = b.verts.new((cx, cy, gz(cx, cy) + up + 0.03))
    for i in range(n):
        j = (i + 1) % n
        b.faces.new([mid, top[i], top[j]])
        b.faces.new([top[i], rim[i], rim[j], top[j]])


def blob(cx, cy, rx, ry, seed, n=14):
    rr = random.Random(seed)
    return [(cx + rx * rr.uniform(0.86, 1.08) * math.cos(2 * math.pi * k / n), cy + ry * rr.uniform(0.86, 1.08) * math.sin(2 * math.pi * k / n)) for k in range(n)]


def plank_walk(points, half=1.7, seed=1, gap=1.32):
    """Worn boards laid across a path, sunk in the earth, a few missing."""
    rr = random.Random(seed)
    for (a, b_) in zip(points, points[1:]):
        a, b_ = Vector(a), Vector(b_)
        d = b_ - a
        n = max(1, int(d.length / gap))
        an = math.atan2(d.y, d.x)
        for i in range(n):
            if rr.random() < 0.1:
                continue
            p = a + d * ((i + 0.5) / n)
            h = half + rr.uniform(-0.3, 0.3)
            box(('stare', 'stare2', 'deski', 'stare')[rr.randint(0, 3)], (p.x + rr.uniform(-0.15, 0.15), p.y, gz(p.x, p.y) - 0.07 + rr.uniform(-0.03, 0.03)),
                (gap * rr.uniform(0.72, 0.9), h * 2, 0.44), (rr.uniform(-0.012, 0.012), 0, an + rr.uniform(-0.06, 0.06)))


def yard():
    global G
    G = 'podworze'
    earth(blob(25.5, -51.0, 8.4, 7.6, 1), 0.06)
    earth(blob(17.5, -39.5, 6.2, 6.4, 2, 12), 0.1)
    earth(blob(6.5, -30.0, 7.2, 5.4, 3), 0.07)
    earth(blob(1.5, -18.5, 6.4, 7.8, 4), 0.11)
    earth(blob(-10.5, -39.2, 9.4, 3.6, 5), 0.09)
    earth(blob(26.0, -17.2, 8.0, 4.0, 6), 0.08)
    earth(blob(-27.6, -27.4, 4.6, 4.8, 7, 12), 0.08)
    plank_walk([(23.0, -46.5), (14.5, -36.0), (4.5, -27.5), (0.6, -19.0), (0.0, -10.8)], 1.8, 1)
    plank_walk([(6.4, -32.5), (-3.0, -39.6), (-12.6, -39.8)], 1.4, 2)
    plank_walk([(7.6, -24.6), (17.0, -17.4), (28.0, -15.4)], 1.3, 3)
    # low plants at the foot of things
    rr = random.Random(14)
    for k in range(20):
        x, y = rr.choice(((-22.6, -36.0), (-2.0, -31.0), (12.0, -21.5), (19.6, -29.0), (36.5, -14.6), (-37.0, -26.0), (13.4, -47.0), (31.0, -40.0)))
        x, y = x + rr.uniform(-1.4, 1.4), y + rr.uniform(-1.4, 1.4)
        g = gz(x, y)
        for j in range(3):
            a = rr.uniform(0, 6.28)
            hull(('trawa', 'trawa2')[j % 2], [(x + 0.2 * math.cos(a + t), y + 0.2 * math.sin(a + t), g - 0.1) for t in (0, 2.1, 4.2)] + [(x + 0.7 * math.cos(a), y + 0.7 * math.sin(a), g + rr.uniform(0.7, 1.3))])
        if k % 3 == 0:
            bloom(('kwiat', 'kwiat2')[k % 2], (x, y, g + 1.05), 0.26, rr)
            beam('trawa', (x, y, g - 0.1), (x, y, g + 0.9), 0.08)


# the wattle fence on the crest of the grass bank left of the way in (tools/kit/world_models.py reads the same points)
BANK_FENCES = (((-9.0, -63.2), (-4.6, -64.6), (-0.4, -65.1)), ((9.4, -64.7), (13.2, -63.0)))
BANK_BOAT = (4.5, -64.9, -math.pi / 2 + 0.05)


def bank():
    """On the crest of the bank: a low close-woven wattle fence, in its gap a boat keel up on two logs, a net thrown over the
    fence to dry, oars. Everything takes its foot from the ground."""
    global G
    G = 'skarpa'
    rr = random.Random(31)
    for line in BANK_FENCES:
        pts = [Vector(line[0])]
        for a, b_ in zip(line, line[1:]):
            a, b_ = Vector(a), Vector(b_)
            n = max(1, round((b_ - a).length / 2.2))
            pts += [a + (b_ - a) * (i / n) for i in range(1, n + 1)]
        top = [gz(*p) + 2.05 + rr.uniform(-0.12, 0.12) for p in pts]
        for p, t in zip(pts, top):
            log('stare2', (p.x, p.y, gz(*p) - 0.7), (p.x + rr.uniform(-0.08, 0.08), p.y, t + 0.16), 0.2, 5, r2=0.15)
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            nrm = Vector((p.y - q.y, q.x - p.x)).normalized() * 0.13
            for k in range(6):      # the withies pass before and behind the stakes, close on each other
                o = nrm * (1 if (i + k) % 2 else -1)
                f0, f1 = (gz(*p) + 0.12, top[i]), (gz(*q) + 0.12, top[i + 1])
                z0, z1 = [f[0] + (f[1] - f[0]) * (k + 0.5) / 6 for f in (f0, f1)]
                beam(('wiklina', 'strzecha_l')[(k + i) % 2], (p.x + o.x, p.y + o.y, z0), (q.x + o.x, q.y + o.y, z1), 0.34, 0.16, ends=False)
    # the boat: its keel along the fence, pitched as the crest falls
    x, y, rz = BANK_BOAT
    d = Vector((-math.sin(rz), math.cos(rz)))
    e = Vector((d.y, -d.x))

    def g(l, w):
        return gz(x + d.x * l + e.x * w, y + d.y * l + e.y * w)
    pitch = math.atan((max(g(2.6, -1.3), g(2.6, 1.3)) - max(g(-2.6, -1.3), g(-2.6, 1.3))) / 5.2)
    z = max(g(l, w) - math.tan(pitch) * l for l in (-3.2, -1.9, 0, 1.9, 3.2) for w in (-1.3, 0, 1.3)) + 0.55
    with local((x, y, z), rz, rx=pitch):
        for l in (-1.9, 1.9):
            beam('belki', (-1.75, l, -0.12), (1.75, l, -0.12), 0.34)
        rowboat((0, 0, 1.12), 0.0, 6.8, 2.7, oars=False, tilt=math.pi)
    for l in (-1.9, 1.9):
        for w in (-1.5, 1.5):
            px, py = x + d.x * l + e.x * w, y + d.y * l + e.y * w
            boxr('stare2', px - 0.24, px + 0.24, py - 0.24, py + 0.24, gz(px, py) - 0.5, z + math.tan(pitch) * l - 0.2)
    # the net over the fence towards the road, two oars against it
    a, b_ = Vector((-4.1, -64.66)), Vector((-0.7, -65.06))
    za, zb = gz(*a) + 2.12, gz(*b_) + 2.12
    net((a.x, a.y - 0.2, za), (b_.x, b_.y - 0.2, zb), (a.x + 0.2, a.y - 0.62, za - 1.75), (b_.x - 0.3, b_.y - 0.62, zb - 1.55), nu=6, nv=4, sag=0.18, k=2)
    for k, (px, lean) in enumerate(((-7.7, 0.5), (-7.0, -0.35))):
        fy = -63.2 - 1.4 * (px + 9.0) / 4.4
        oar((px, fy - 1.0, gz(px, fy - 1.0) + 0.02), (px + lean, fy - 0.16, gz(px, fy) + 4.0 + 0.3 * k))
    # grass and flowers at the feet
    for k in range(11):
        px = -9.5 + k * 2.3 + rr.uniform(-0.6, 0.6)
        py = -65.6 + rr.uniform(-0.7, 0.0) + max(0, abs(px - 2) - 5) * 0.36
        gg = gz(px, py)
        for j in range(3):
            an = rr.uniform(0, 6.28)
            hull(('trawa', 'trawa2')[j % 2], [(px + 0.22 * math.cos(an + t), py + 0.22 * math.sin(an + t), gg - 0.1) for t in (0, 2.1, 4.2)]
                 + [(px + 0.6 * math.cos(an), py + 0.6 * math.sin(an), gg + rr.uniform(0.6, 1.2))])
        if k % 2 == 0:
            beam('trawa', (px, py, gg - 0.1), (px + 0.1, py, gg + 1.0), 0.08)
            bloom(('kwiat', 'kwiat2')[k // 2 % 2], (px + 0.1, py, gg + 1.1), 0.27, rr)


def hoop(m, x, r, w=0.13, n=12, k=0.8):
    """A wheel's rim standing on the ground at x (its hub at height r), open inside."""
    ring = [(math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]
    for i in range(n):
        (c0, s0), (c1, s1) = ring[i], ring[(i + 1) % n]

        def p(c, sn, f, side):
            return (x + side * w, r * f * c, r + r * f * sn)
        face(m, p(c0, s0, 1, -1), p(c0, s0, 1, 1), p(c1, s1, 1, 1), p(c1, s1, 1, -1))
        for sd in (-1, 1):
            q = [p(c0, s0, 1, sd), p(c0, s0, k, sd), p(c1, s1, k, sd), p(c1, s1, 1, sd)]
            face(m, *(q if sd < 0 else q[::-1]))


def wagon_stop():
    global G
    G = 'przystanek'
    with at((35.2, -49.0), -math.pi / 2 + 0.05), local((0, 0, DZ)):
        W, D, H = 10.0, 4.6, 6.8
        for x in (-W / 2, 0, W / 2):
            for y in (-D / 2, D / 2):
                boxr('belki', x - 0.35, x + 0.35, y - 0.35, y + 0.35, -0.4, H)
                if y < 0 and x:
                    beam('belki', (x, y, H - 1.8), (x - math.copysign(1.5, x), y, H - 0.2), 0.26)
        boxr('kamien2', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -0.5, 0.35)
        for k in range(7):
            z = 0.4 + k * 0.9
            boxr(('deski', 'stare')[k % 2], -W / 2, W / 2, D / 2 - 0.2, D / 2 + 0.05, z, z + 0.86)
        with local((0, 0, 0), math.pi / 2):
            shingle(D, W, H, 3.0, 1.2, ('dachowka', 'dachowka2'), 4, 'deski', seed=5)
        bench((-2.4, 1.3, 0.35), 0.0, 4.0)
        bench((2.4, 1.3, 0.35), 0.0, 3.4)
        boxr('belki', -W / 2 - 0.3, W / 2 + 0.3, -D / 2 - 0.3, -D / 2 + 0.3, H - 0.6, H)
        # the wagons' wheel on the roof's front
        wheel_emblem((0, -D / 2 - 0.42, H - 0.3), 1.35, (0, 0, 0), depth=0.22)
        for k, (x, z, w, h) in enumerate(((-3.6, 4.6, 1.2, 1.4), (-2.0, 4.9, 1.0, 1.0), (3.2, 4.5, 1.3, 1.2))):
            box('papier' if k % 2 else 'papier2', (x, D / 2 - 0.24, z), (w, 0.05, h))
        sack((0.1, 1.2, 0.35), 0.3, 0.9)
    lamp_post_g(30.6, -42.0, 6.6)
    with at((17.9, -54.6), 0.95), local((0, 0, DZ)):
        for x in (-3.0, 3.0):
            log('drewno', (x, 0, -0.5), (x, 0, 3.2), 0.28, 6)
        log('drewno', (-3.6, 0, 3.0), (3.6, 0, 3.0), 0.22, 6)
        boxr('deski', -2.6, 2.6, -1.7, -0.5, -0.2, 1.4)
        boxr('belki', -2.75, 2.75, -1.85, -0.35, 1.05, 1.25)
        boxr('woda', -2.4, 2.4, -1.5, -0.7, 1.32, 1.42)
    # a handcart with the morning's catch by the path, its wheels on the ground, resting on its handles
    with at((9.2, -40.0), 1.0), local((0, 0, DZ)):
        r = 1.35
        with local((0, 0, r), 0, rx=0.13):
            boxr('deski', -1.4, 1.4, -2.2, 2.2, 0.25, 0.55)
            for s in (-1, 1):
                boxr('drewno', s * 1.4 - 0.1, s * 1.4 + 0.1, -2.2, 2.2, 0.55, 1.4)
                beam('drewno', (s * 1.0, 2.0, 0.35), (s * 1.0, 5.0, 0.1), 0.24)
            boxr('drewno', -1.4, 1.4, -2.3, -2.1, 0.55, 1.4)
            crate_((-0.55, -1.1, 0.55), 0.6, 0.0)
            basket((0.6, -1.0, 0.55))
            basket((-0.4, 0.9, 0.55))
            boxr('belki', -1.7, 1.7, -0.15, 0.15, -0.12, 0.2)
        for s in (-1, 1):
            hoop('drewno', s * 1.85, r)
            cyl('kadlub2', (s * 1.85 - 0.05, 0, r), r * 0.84, 0.1, 12, rot=(0, math.pi / 2, 0))
            for k in range(3):
                a = k * math.pi / 3
                beam('drewno', (s * 1.85, -r * 0.85 * math.cos(a), r - r * 0.85 * math.sin(a)), (s * 1.85, r * 0.85 * math.cos(a), r + r * 0.85 * math.sin(a)), 0.3)
        for s in (-1, 1):
            beam('belki', (s * 1.0, 3.3, 2.0), (s * 1.0, 3.5, -0.3), 0.22)
    # the signpost where the paths part: three boards at three heights
    with local((20.6, -36.4, DZ), 0.3):
        log('drewno', (0, 0, -0.6), (0, 0, 8.6), 0.33, 6)
        cyl('dachowka', (0, 0, 8.6), 0.8, 0.8, 4, 0.05, (0, 0, math.pi / 4))
        for k in range(4):
            a = k * 1.6
            rock('kamien', (0.6 * math.cos(a), 0.6 * math.sin(a), 0.05), (0.6, 0.55, 0.45), 41 + k, 8)
        for (a, z, L, m) in ((math.radians(150), 7.4, 3.6, 'deski'), (math.radians(20), 6.1, 3.2, 'stare'), (math.radians(-100), 4.9, 3.0, 'deski')):
            with local((0, 0, z), a):
                prism(m, [(0.1, 0.5), (L - 0.6, 0.5), (L, 0.0), (L - 0.6, -0.5), (0.1, -0.5)], 0.24, mtx((0, -0.28, 0)))
                box('belki', (L * 0.5, -0.42, 0.13), (L * 0.55, 0.04, 0.09))
                box('belki', (L * 0.45, -0.42, -0.15), (L * 0.42, 0.04, 0.09))
    # the notice board beside the path, facing the way in
    with at((10.4, -21.0), 0.5), local((0, 0, DZ)):
        for x in (-2.6, 2.6):
            log('drewno', (x, 0, -0.6), (x, 0, 7.4), 0.32, 6)
        boxr('belki', -2.4, 2.4, -0.22, 0.22, 2.3, 2.6)
        for i in range(5):
            z = 2.6 + i * 0.8
            boxr('deski' if i % 2 else 'stare', -2.3, 2.3, -0.18, 0.18, z, z + 0.78)
        with local((0, 0, 0), math.pi / 2):
            shingle(2.0, 5.8, 6.7, 1.4, 0.6, ('dachowka', 'dachowka2'), 3, None, True, seed=3)
        rr = random.Random(3)
        for i, (x, z, w, h) in enumerate(((-1.4, 5.5, 1.2, 1.3), (0.1, 5.7, 1.0, 1.0), (1.4, 5.4, 1.0, 1.4),
                                          (-1.2, 3.7, 1.3, 1.1), (0.5, 4.0, 0.9, 1.2), (1.6, 3.5, 0.8, 0.8))):
            rot = (0, rr.uniform(-0.12, 0.12), 0)
            box('papier' if i % 3 else 'papier2', (x, -0.22, z), (w, 0.05, h), rot)
            for k in range(2):
                box('belki', (x - 0.05, -0.25, z + h / 2 - 0.4 - k * 0.24), (w * 0.62, 0.02, 0.06), rot)
    G = 'rekwizyty'
    lamp_post_g(18.4, -46.0, 7.0)
    lamp_post_g(10.4, -28.4, 7.0)
    lamp_post_g(-17.2, -43.4, 7.0)
    lamp_post_g(-29.5, -12.6, 6.6)
    for (c, s) in (((5.2, -10.6), 1.0), ((6.9, -9.8), 0.9), ((5.8, -8.8), 0.85)):
        barrel((*c, gz(*c) - 0.08), s)
    crate_((7.8, -12.0, gz(7.8, -12.0) - 0.05), 0.95, 0.35)
    crate_((-21.3, -39.4, DZ - 0.05), 1.0, 0.2)
    crate_((-23.2, -39.0, DZ - 0.05), 0.9, -0.1)
    crate_((-22.2, -39.2, DZ + 1.73), 0.8, 0.5)
    for k in range(3):
        cyl('wiklina', (-19.6 + (k % 2) * 1.2, -40.6 - (k // 2) * 1.2, DZ - 0.05), 0.55, 1.7, 7, 0.42)
        band('belki', (-19.6 + (k % 2) * 1.2, -40.6 - (k // 2) * 1.2, DZ + 0.45), 0.57, 0.12, 7)
    sack((-36.6, -26.6, DZ - 0.05), 0.4)


def build_all():
    yard()
    bank()
    fisher()
    smokehouse()
    neighbours()
    jetty()
    boathouse()
    weir()
    reeds_lilies()
    wagon_stop()


def net_rack(c, rz, L=6.0):
    """A drying rack like a tent: two pairs of poles in the ground, a ridge pole, the net over both sides, its floats below."""
    with local(c, rz):
        for y in (-L / 2, L / 2):
            for s in (-1, 1):
                beam('stare2', (s * 1.5, y, -0.4), (-s * 0.12, y, 4.8), 0.25)
        beam('drewno', (0, -L / 2 - 0.4, 4.55), (0, L / 2 + 0.4, 4.55), 0.25)
        for s in (-1, 1):
            net((s * 0.2, -L / 2 + 0.3, 4.6), (s * 0.2, L / 2 - 0.3, 4.6), (s * 1.12, -L / 2 + 0.5, 1.0), (s * 1.12, L / 2 - 0.5, 1.3),
                nu=6, nv=4, sag=0.35, floats=False, k=2)
            for k in range(4):
                y = -L / 2 + 1.0 + k * (L - 2.0) / 3
                box('korek', (s * 1.14, y, 1.1 + 0.15 * (y > 0)), (0.3, 0.45, 0.3))


def rowboat(c, rz, L=7.0, B=2.6, oars=True, tilt=0.0):
    """A lapped rowing boat: tarred bottom, a painted upper strake, gunwale, inner boards, thwarts, floor over the water."""
    with local(c, rz, rx=tilt):
        T = [0.0, 0.15, 0.5, 0.85, 1.0]
        F = [0.55, 0.85, 1.0, 0.72, 0.1]
        ZT = [1.3, 1.15, 1.05, 1.25, 1.6]
        secs = []
        for t, f, zt in zip(T, F, ZT):
            y, w = -L / 2 + t * L, B / 2 * f
            ins = min(0.16, w * 0.5)
            end = t in (0.0, 1.0)
            secs.append([(-w, y, zt), (-w * 0.97, y, zt - 0.45), (-w * 0.72, y, 0.0 if not end else 0.3), (0, y, -0.5 if not end else 0.05),
                         (w * 0.72, y, 0.0 if not end else 0.3), (w * 0.97, y, zt - 0.45), (w, y, zt), (w - ins, y, zt),
                         ((w - ins) * 0.85, y, 0.28), (-(w - ins) * 0.85, y, 0.28), (-(w - ins), y, zt)])
        loft(['pas', 'kadlub', 'kadlub2', 'kadlub2', 'kadlub', 'pas', 'deski', 'kadlub', 'stare', 'kadlub', 'deski'], secs,
             inward={7, 8, 9}, caps=('kadlub', 'kadlub'))
        beam('belki', (0, L / 2 + 0.02, -0.05), (0, L / 2 + 0.12, 1.85), 0.24)
        for y in (-L * 0.18, L * 0.14):
            boxr('deski', -B * 0.41, B * 0.41, y - 0.35, y + 0.35, 0.7, 0.86)
        if oars:
            oar((-B / 2 + 0.55, -L * 0.36, 0.95), (-0.25, L * 0.3, 0.98))
            oar((B / 2 - 0.5, -L * 0.34, 0.95), (0.35, L * 0.28, 0.98))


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


def figure(fx, fy, fz=DZ, rz=0.0):
    M = mtx((fx, fy, fz), (0, 0, rz))
    for (x0, x1, y0, y1, z0, z1) in ((-0.55, -0.05, -0.3, 0.3, 0, 2.2), (0.05, 0.55, -0.3, 0.3, 0, 2.2),
                                     (-0.65, 0.65, -0.38, 0.38, 2.2, 4.0), (-1.0, -0.68, -0.3, 0.3, 2.0, 3.9),
                                     (0.68, 1.0, -0.3, 0.3, 2.0, 3.9), (-0.4, 0.4, -0.4, 0.4, 4.0, 5.0)):
        hull('c_man', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], M)



# ================================================================ Przystań Rybaka: kit additions
def at(c, rz=0.0):
    return local((c[0], c[1], 0), rz)


def bloom(m, c, r, rr):
    """A small tilted flower: a pointed cup of three petals."""
    with local(c, rr.uniform(0, 6.28), 1.0, rr.uniform(0.25, 0.7)):
        hull(m, [(0, 0, -r * 1.1), (0, 0, r * 0.95)] + [(r * math.cos(t), r * math.sin(t), r * 0.3) for t in (0.5, 2.6, 4.7)])


def flower_box(x, y, z, w=2.2):
    """Window box on a -Y wall at y (wall face), bottom z, with flowers."""
    boxr('deski', x - w / 2, x + w / 2, y - 0.8, y, z, z + 0.5)
    rr = random.Random(int(x * 13 + z * 7 + y))
    n = int(w / 0.36)
    for k in range(n):
        xx, yy = x - w / 2 + 0.2 + k * (w - 0.4) / (n - 1), y - 0.4 + 0.16 * (-1) ** k
        # a pointed leaf leaning out of the box, a bloom on every place but one
        a, d = rr.uniform(0, 6.28), rr.uniform(0.15, 0.3)
        hull(('lisc', 'lisc2')[k % 2], [(xx + 0.21 * math.cos(a + t), yy + 0.21 * math.sin(a + t), z + 0.45) for t in (0, 2.1, 4.2)]
             + [(xx + d * math.cos(a), yy - abs(d * math.sin(a)), z + rr.uniform(0.95, 1.25))])
        if k != n // 2:
            bloom(('kwiat', 'czerwien', 'kwiat2')[(k + rr.randint(0, 1)) % 3], (xx + rr.uniform(-0.08, 0.08), yy - 0.08, z + rr.uniform(0.76, 1.0)),
                  rr.uniform(0.19, 0.24), rr)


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


def fish_sign(c, rz, s=1.0, m='deski'):
    """Carved wooden fish board (marks the fisher's things and the fishing spots)."""
    with local(c, rz, s):
        prism(m, [(-1.1, 0), (-0.5, 0.42), (0.5, 0.38), (0.95, 0.0), (0.5, -0.38), (-0.5, -0.42)], 0.16, mtx((0, 0, 0)))
        prism(m, [(0.85, 0), (1.45, 0.42), (1.45, -0.42)], 0.16, mtx((0, 0, 0)))
        box('belki', (-0.6, -0.1, 0.08), (0.16, 0.04, 0.16))


def net(p00, p10, p01, p11, nu=8, nv=5, sag=0.5, w=0.1, m='siec', floats=True, k=3):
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


# ================================================================ fisherman's cottage + smokehouse
def fish_(c, rz, s=1.0, hang=False, m='ryba'):
    """A fish, its snout at local -Y: a long body, high behind the head and narrow at the root of the forked tail (two
    blades, each seen from both sides). `hang`: by the tail."""
    with local(c, rz, s, rx=(math.pi / 2 if hang else 0)):
        hull(m, [(0, -1.4, 0.0), (0, -0.85, 0.31), (0, -0.05, 0.27), (0, 0.66, 0.07), (0, 0.66, -0.07), (0, -0.05, -0.23), (0, -0.85, -0.27),
                 (0.19, -0.6, 0.02), (-0.19, -0.6, 0.02)])
        for k in (-1, 1):
            q = [(0.5, 0.0), (0.94, 0.0), (1.28, 0.54 * k)]
            for x in (-0.035, 0.035):
                face(m, *[(x, y, z) for y, z in (q if (x > 0) == (k > 0) else q[::-1])])


# ================================================================ neighbour cottages
# ================================================================ jetty with T head and fishing spots
SPOTS = []   # (name, x, y, facing)


# ================================================================ eel weir, reeds, lily pads, nets, racks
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
def land_h(x, y):
    """Render-only terrain: the game's own ground (teren.json), going on level past its window, rising far inland."""
    return gz(x, y) + min(8.0, max(0.0, (-y - 80.0) * 0.12))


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
            if zmax < -0.2:
                m = 'c_bed'
            elif zmin < 1.6:
                m = 'c_sand' if zmin < 0.9 else 'c_grass2'
            else:
                m = 'c_grass' if (i // 3 + j // 4) % 5 else 'c_grass2'
            bb = bm(m)
            bb.faces.new([bb.verts.new(p) for p in q])
    # the road from the south up to the wagon's bay
    road = [(30, -210), (28, -120), (26.5, -80), (26.2, -72), (26, -69), (25.8, -66), (25.6, -63), (25.5, -60), (25.5, -56)]
    for k in range(len(road) - 1):
        a, b_ = Vector((*road[k], 0)), Vector((*road[k + 1], 0))
        d = (b_ - a)
        nrm = Vector((-d.y, d.x, 0)).normalized()
        pts = []
        for p in (a, b_):
            for sd in (-1, 1):
                q = p + nrm * sd * 4.6
                pts += [(q.x, q.y, land_h(q.x, q.y) + (0.3 if -76 < p.y < -58 else 0.06)), (q.x, q.y, land_h(q.x, q.y) - 0.3)]
        hull('c_dirt', pts)
    # land beyond the height field: sides at z DZ, far inland at DZ + 8, rolling hills behind
    boxr('c_grass', -4000, -180, -4000, -6, -6, DZ)
    boxr('c_grass', 180, 4000, -4000, -6, -6, DZ)
    boxr('c_grass2', -180, 180, -4000, -200, -6, DZ + 8)
    for k in range(18):
        rock('c_hill' if k % 2 else 'c_grass2', (rr.uniform(-500, 500), rr.uniform(-480, -230), DZ + 6), (rr.uniform(50, 90), rr.uniform(35, 60), rr.uniform(14, 34)), 500 + k, 12, flat=0.2)
    # flowers and stones in the grass
    for k in range(160):
        x, y = rr.uniform(-120, 120), rr.uniform(-140, -10)
        if -36 < x < 50 and -70 < y < -6:
            continue
        if land_h(x, y) < DZ - 0.2:
            continue
        if k % 4 == 0:
            rock('c_rock', (x, y, land_h(x, y)), (rr.uniform(0.4, 1.0), rr.uniform(0.4, 1.0), rr.uniform(0.3, 0.6)), 900 + k, 7, flat=0.3)
        else:
            cyl('c_flower', (x, y, land_h(x, y)), 0.15, 0.4, 5, 0.03, (0, 0, rr.uniform(0, 3)))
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
    for (x, y, s) in ((-62, -50, 1.3), (-60, -18, 1.1), (60, -40, 1.2), (64, -12, 1.0), (-34, -74, 1.2), (-8, -76, 1.1)):
        oak(x, y, land_h(x, y) - 0.3, s)
    for (x, y) in ((-56, -6), (58, -4), (-44, -62), (52, -58)):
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
    # figures for scale, 5 studs tall
    figure(25.0, -64.0, land_h(25.0, -64.0), math.radians(20))      # on the road by the wagon's bay
    figure(-1.5, -44.5, DZ, math.radians(60))                       # before the ship house
    figure(-0.9, 20.0, DZ, 0.0)                                     # on the jetty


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
    sc.view_settings.exposure = 1.05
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
    fill.data.energy = 1.3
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
        ((29.0, -89.0, 17.0), (3.0, -32.0, 7.5), 24),       # (1) the way in, by the wagon stop
        ((7.0, -57.0, 9.5), (-12.0, -30.0, 9.5), 24),       # (2) the ship house and the lamp tower
        ((-3.6, 32.5, 11.5), (-7.5, -14.0, 8.0), 24),        # (3) from the jetty's head to the land
        ((44.0, -88.0, 66.0), (0.0, -14.0, 0.0), 30),       # (4) from above
    ]
    if '--cam' in argv:      # one close-up: --cam x,y,z,tx,ty,tz,lens --out file.png
        q = [float(v) for v in arg('--cam').split(',')]
        shots = [(tuple(q[:3]), tuple(q[3:6]), q[6])]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.type = 'PERSP'
        cam.data.clip_end = 6000
        sc.render.filepath = arg('--out', os.path.join(HERE, '%s_%d.png' % (VER, i)))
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
