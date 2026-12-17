"""Port Mgieł v01 (swiat.port-mgiel): the small harbour town on the water of Wybrzeże Mgieł (PLAN.md §2, §9, §12).
A stone quay along the shore, a boardwalk promenade on stilts, two piers, stilt houses and warehouses, the fisherman's
hut with drying nets, the captain's hut with the voyage board ("Wkrótce": the routes are boarded up), the fishing
master's stall at the main pier, the shipwright with a ship frame on a slipway, two moored ships (a two-masted
merchant ship and a sloop), rowboats, and the lighthouse on a rocky cape at the east end.

Units: 1 Blender unit = 1 stud. Origin: x 0 = axis of the main pier, y 0 = 40 studs out from the quay's sea face,
z 0 = water surface.
The shore (land) is -Y (quay face at y -40, land behind y -42 at z 3), the open sea +Y. Deck level DZ = 3 (= land).
Blender Z up, GLB Y up (game: x, z, -y). Flat colours, one material per colour.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb (all pieces share the origin; emissive faces in separate `*_swiatlo` meshes; marker cube
`world_fog_harbor_01__ref`) and <ver>_1.png (approach from the coast road), <ver>_2.png (3/4 game camera),
<ver>_3.png (player eye on the main pier at the captain's board, 5-stud figure); --shots 456 adds close checks of
the ship, the slipway and the cape. Water, land, hills, islands, mist and the figures are render-only.
Montage: python3 montage.py v01 "24 790".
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
REF = 'world_fog_harbor_01'

# ---------------------------------------------------------------- palette (style C + the accepted swiat kit)
PAL = {
    # timber, weathered by the sea
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3B2A1F', 'stare': '#7E6A55', 'stare2': '#6A5B4B',
    'sloj': '#C9A574', 'pal': '#5E4A3A', 'mokry': '#2F332B', 'mech': '#4F6E3C',
    # houses (STYL.md): plaster, slate, shutters, doors
    'tynk': '#CFC7B6', 'tynk2': '#BDB39E', 'lupek': '#343B47', 'lupek_l': '#262B34', 'dach': '#4B3A35',
    'dach_l': '#362A26', 'dachowka': '#7A3F2E', 'dachowka_l': '#552C21', 'okiennice': '#2F4652', 'drzwi': '#2E2017',
    # stone, rock
    'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#5E5C59', 'skala': '#5C6168', 'skala2': '#4E545B',
    # ships
    'kadlub': '#5A3D28', 'kadlub2': '#43301F', 'pas': '#2F4652', 'dno': '#6E2E24', 'poklad': '#9A7650',
    'plotno': '#DCD0B2', 'plotno2': '#C2B494', 'lina': '#A8926A', 'czerwien': '#8C3A2A', 'sztandar': '#1E2A44',
    # fishing, board, props
    'siec': '#56625A', 'korek': '#C78E4A', 'ryba': '#9EAAB0', 'morze': '#3E6F8A', 'piasek': '#D8C48C',
    'papier': '#E8DEC4', 'worek': '#B9A27A', 'braz': '#8E6A3A', 'metal': '#1E1E22', 'zloto': '#C9A050',
    'smola': '#1C1A18', 'szczelina': '#1A1612',
    # emissive
    'ogien': '#FFB35C', 'okno': '#F4B862', 'latarnia': '#FFD58A',
}
EMIT = {'ogien': 1.6, 'okno': 1.4, 'latarnia': 3.0}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'braz': 0.4, 'smola': 0.3}
CTX = {'c_sand': '#8C846F', 'c_sand2': '#958B73', 'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_dirt': '#6E5C46',
       'c_rut': '#5F5242', 'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_pine': '#24442F', 'c_pine2': '#2B4C35',
       'c_pine3': '#203C2A', 'c_trunk': '#3A2D22', 'c_far': '#3A4660', 'c_far2': '#465373', 'c_isle': '#34405A',
       'c_snow': '#DCE5F0', 'c_man': '#3C4560', 'c_bed': '#24343C'}

DZ = 3.0        # deck / land level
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
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def plank(m, x0, x1, y0, y1, z0, z1):
    """Box without its bottom face (deck planks lie on stringers)."""
    b = bm(m)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    vs = [b.verts.new(X() @ Vector(p)) for p in v]
    for f in CUBE_F[1:]:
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
    box('metal', (x, y, z), (0.82 * s, 0.14 * s, 1.1 * s), (0, 0, math.pi / 4))
    box('metal', (x, y, z), (0.82 * s, 0.14 * s, 1.1 * s), (0, 0, -math.pi / 4))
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
    lean = (RR.uniform(-0.15, 0.15), RR.uniform(-0.15, 0.15))
    log('pal' if RR.random() < 0.6 else 'stare2', (x + lean[0], y + lean[1], BED), (x, y, top + post), r * 1.25, 4, r * 1.05)
    if post:
        cyl('mokry', (x, y, top + post - 0.05), r * 1.2, 0.14, 4, r * 0.7)


def deck(x0, x1, y0, y1, along='x', step=6.0, posts=(), brace=False, z=DZ, pw_=2.8, edge_piles=(True, True)):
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
            plank(m, a, b_, e0, e1, zz - th, zz)
        else:
            plank(m, e0, e1, a, b_, zz - th, zz)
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
            if j < 2 and not edge_piles[j]:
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
def win(c, face, w=1.6, h=2.0, lit=True, shutters=True):
    rz = {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]
    with local(c, rz):
        boxr('belki', -w / 2 - 0.25, w / 2 + 0.25, -0.2, 0.08, -h / 2 - 0.3, h / 2 + 0.22)
        boxr('okno' if lit else 'drzwi', -w / 2, w / 2, -0.28, -0.1, -h / 2, h / 2)
        boxr('belki', -0.09, 0.09, -0.36, -0.2, -h / 2, h / 2)
        boxr('belki', -w / 2, w / 2, -0.36, -0.2, -0.09, 0.09)
        if shutters:
            for s in (-1, 1):
                boxr('okiennice', s * (w / 2 + 0.3), s * (w / 2 + 0.3 + w * 0.5), -0.24, -0.08, -h / 2, h / 2)


def door(c, face, w=3.0, h=5.4, lamp=True):
    rz = {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]
    with local(c, rz):
        boxr('belki', -w / 2 - 0.35, w / 2 + 0.35, -0.25, 0.1, 0, h + 0.4)
        boxr('drzwi', -w / 2, w / 2, -0.38, -0.1, 0, h)
        for z in (h * 0.25, h * 0.75):
            boxr('metal', -w / 2 + 0.1, 0.2, -0.46, -0.36, z, z + 0.22)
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
        boxr('belki', x - 0.3, x + 0.3, -0.25, 0.05, z0, z0 + H)
    boxr('belki', -W / 2 - 0.3, W / 2 + 0.3, -0.3, 0.05, z0 - 0.1, z0 + 0.5)
    boxr('belki', -W / 2 - 0.3, W / 2 + 0.3, -0.3, 0.05, z0 + H - 0.5, z0 + H)
    if rail:
        boxr('belki', -W / 2, W / 2, -0.22, 0.05, z0 + H * 0.5 - 0.2, z0 + H * 0.5 + 0.2)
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


def stilt_house(c, W, D, h1=8.0, h2=7.0, roofm='lupek', rise=None, seed=1, upper=True, chim=True, shop=False, lamp=True):
    """Two-storey house on the deck at c (deck level), front (door) to -Y: plank ground floor, jettied plaster upper
    floor with dark framing, steep slate roof gabled to the front."""
    rr = random.Random(seed)
    with local((c[0], c[1], DZ), 0):
        # ground floor: weathered planks, dark posts
        boxr('stare2', -W / 2, W / 2, -D / 2, D / 2, 0, h1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * W / 2 - 0.4, sx * W / 2 + 0.4, sy * D / 2 - 0.4, sy * D / 2 + 0.4, 0, h1)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W, D, f):
                for i in range(1, int(ww / 1.6)):
                    if rr.random() < 0.3:
                        x = -ww / 2 + i * 1.6
                        boxr('stare' if i % 2 else 'drewno', x - 0.12, x + 0.12, -0.1, 0.02, 0.3, h1 - 0.3)
                boxr('belki', -ww / 2, ww / 2, -0.2, 0.05, 0, 0.6)
        top = h1
        if upper:
            J = 0.7
            W2, D2 = W + 2 * J, D + 2 * J
            boxr('belki', -W2 / 2, W2 / 2, -D2 / 2, D2 / 2, h1, h1 + 0.6)
            for i in range(5):     # joist ends under the jetty (front)
                x = -W / 2 + 0.8 + i * (W - 1.6) / 4
                boxr('belki', x - 0.3, x + 0.3, -D2 / 2 - 0.05, -D / 2, h1 - 0.5, h1)
            boxr('tynk', -W2 / 2 + 0.05, W2 / 2 - 0.05, -D2 / 2 + 0.05, D2 / 2 - 0.05, h1 + 0.6, h1 + 0.6 + h2)
            for f, ww in (('-y', W2), ('+y', W2), ('-x', D2), ('+x', D2)):
                with on_face(W2, D2, f):
                    if f in ('-y', '+y'):
                        frame_face(ww - 0.1, h2, h1 + 0.6, f, posts=3 if ww < 11 else 4)
                    else:
                        frame_face(ww - 0.1, h2, h1 + 0.6, f, posts=2, brace=False, rail=False)
            top = h1 + 0.6 + h2
            Wr, Dr = W2, D2
        else:
            Wr, Dr = W, D
        rise = rise or Wr * 0.62
        with local((0, 0, 0), 0):
            roof(Wr, Dr, top, rise, ov=1.3, mat=roofm, gable='tynk' if upper else 'stare', rows=4)
        # gable front: small lit window + timber king post
        boxr('belki', -0.25, 0.25, -Dr / 2 - 0.25, -Dr / 2 + 0.05, top, top + rise - 0.6)
        win((0, -Dr / 2 - 0.05, top + rise * 0.38), '-y', 1.2, 1.4, lit=rr.random() < 0.7, shutters=False)
        # windows and door
        door((-W / 4 if not shop else -W / 2 + 2.6, -D / 2 - 0.02, 0), '-y', 3.0, 5.6, lamp=lamp)
        win((W / 4 + 0.3, -D / 2 - 0.02, 4.0), '-y', 1.8, 2.2, lit=True)
        if upper:
            for x, lit in ((-W2 / 4, rr.random() < 0.75), (W2 / 4, rr.random() < 0.6)):
                win((x, -D2 / 2 - 0.02, h1 + 0.6 + h2 * 0.5), '-y', 1.6, 2.2, lit=lit)
            for f, ww in (('-x', D2), ('+x', D2)):
                with on_face(W2, D2, f):
                    win((0, -0.02, h1 + 0.6 + h2 * 0.5), '-y', 1.5, 2.0, lit=rr.random() < 0.6)
        with on_face(W, D, '+x' if seed % 2 else '-x'):
            win((0, -0.02, 4.2), '-y', 1.5, 1.8, lit=rr.random() < 0.6)
        if upper:
            with on_face(W2, D2, '+y'):
                win((0, -0.02, h1 + 0.6 + h2 * 0.5), '-y', 1.6, 2.0, lit=rr.random() < 0.7)
        else:
            with on_face(W, D, '+y'):
                win((W / 6, -0.02, 4.2), '-y', 1.5, 1.8, lit=rr.random() < 0.6)
        if chim:
            chimney(W / 2 - 1.6 + (0.4 if upper else 0), D / 4, top, top + rise + 1.6)


def warehouse(c, W, D, H=10.0, roofm='dach', rise=None, hoist=True, seed=3):
    """Big plank warehouse on the deck: stone-capped plinth, double barn doors to -Y, loft hoist on the +Y gable."""
    rr = random.Random(seed)
    with local((c[0], c[1], DZ), 0):
        boxr('drewno', -W / 2, W / 2, -D / 2, D / 2, 0, H)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W, D, f):
                n = int(ww / 1.4)
                for i in range(n):
                    x = -ww / 2 + (i + 0.5) * ww / n
                    if rr.random() < 0.35:
                        boxr(('deski', 'stare', 'stare2')[i % 3], x - 0.55, x + 0.55, -0.12, 0.02, 0.4, H - 0.4 - rr.uniform(0, 0.5))
                boxr('belki', -ww / 2 - 0.3, ww / 2 + 0.3, -0.3, 0.05, 0, 0.7)
                boxr('belki', -ww / 2 - 0.3, ww / 2 + 0.3, -0.3, 0.05, H - 0.6, H)
                boxr('belki', -ww / 2 - 0.3, ww / 2 + 0.3, -0.28, 0.05, H * 0.55 - 0.25, H * 0.55 + 0.25)
                for x in (-ww / 2, ww / 2):
                    boxr('belki', x - 0.45, x + 0.45, -0.35, 0.05, 0, H)
        rise = rise or W * 0.5
        roof(W, D, H, rise, ov=1.4, mat=roofm, gable='deski', rows=5)
        # front: big double doors (one ajar), lamp, sign board with a crate symbol
        with on_face(W, D, '-y'):
            dw, dh = 6.4, 7.0
            boxr('belki', -dw / 2 - 0.5, dw / 2 + 0.5, -0.4, 0.05, 0, dh + 0.6)
            boxr('szczelina', -dw / 2, dw / 2, -0.15, 0.05, 0, dh)
            boxr('drzwi', -dw / 2, -0.05, -0.5, -0.2, 0, dh)
            with local((dw / 2, -0.3, 0), -1.0):
                boxr('drzwi', -dw / 2 + 0.05, 0, -0.15, 0.15, 0, dh)
                beam('belki', (-dw / 2 + 0.4, -0.25, 0.6), (-0.4, -0.25, dh - 0.6), 0.3, 0.4)
            beam('belki', (-dw / 2 + 0.4, -0.55, 0.6), (-0.4, -0.55, dh - 0.6), 0.3, 0.4)
            for z in (1.2, dh - 1.2):
                boxr('belki', -dw / 2 + 0.2, -0.3, -0.58, -0.48, z - 0.3, z + 0.3)
            beam('metal', (dw / 2 + 1.3, -0.1, dh + 0.4), (dw / 2 + 1.3, -1.4, dh + 0.4), 0.14)
            lantern((dw / 2 + 1.3, -1.3, dh - 0.5), 0.7, 150, 16)
            win((-W / 2 + 2.2, -0.02, H * 0.75), '-y', 1.4, 1.6, lit=True)
            win((W / 2 - 2.2, -0.02, H * 0.75), '-y', 1.4, 1.6, lit=False)
            # hanging sign: crate pictogram
            beam('metal', (-dw / 2 - 1.4, -0.1, dh + 1.2), (-dw / 2 - 1.4, -2.2, dh + 1.2), 0.14)
            boxr('deski', -dw / 2 - 1.5, -dw / 2 - 1.3, -2.4, -0.6, dh - 0.9, dh + 0.9)
            boxr('zloto', -dw / 2 - 1.58, -dw / 2 - 1.22, -1.9, -1.1, dh - 0.4, dh + 0.4)
        # side windows
        for f, ww in (('-x', D), ('+x', D)):
            with on_face(W, D, f):
                win((ww / 5 if f == '-x' else -ww / 5, -0.02, H * 0.72), '-y', 1.3, 1.6, lit=rr.random() < 0.6)
        if hoist:
            # loft door in the back gable, a jutting hoist beam with a pulley, rope and a hanging crate net
            with on_face(W, D, '+y'):
                boxr('belki', -1.9, 1.9, -0.35, 0.05, H + 0.2, H + 4.0)
                boxr('szczelina', -1.5, 1.5, -0.45, 0.05, H + 0.3, H + 3.6)
                boxr('drzwi', 1.5, 2.6, -1.6, -0.4, H + 0.3, H + 3.6, rot=(0, 0, 0))
                beam('belki', (0, 1.0, H + rise * 0.72), (0, -4.2, H + rise * 0.72), 0.6)
                beam('belki', (0, -0.2, H + 4.4), (0, -2.6, H + rise * 0.72 - 0.2), 0.36)
                cyl('metal', (0.3, -3.8, H + rise * 0.72 - 0.6), 0.45, 0.6, 8, rot=(0, math.pi / 2, 0))
                beam('lina', (0, -3.8, H + rise * 0.72 - 0.6), (0, -3.8, H - 2.0), 0.12)
                with local((0, -3.8, H - 4.0), 0.3):
                    crate_((0, 0, 0), 0.85)
                    beam('lina', (-0.75, -0.75, 1.6), (0, 0, 2.0), 0.08)
                    beam('lina', (0.75, 0.75, 1.6), (0, 0, 2.0), 0.08)


# ================================================================ props
def barrel(c, s=1.0, m='drewno'):
    x, y, z = c
    pts = []
    for i in range(7):
        a = 2 * math.pi * (i + 0.5) / 7
        for (r, zz) in ((0.8, 0.0), (0.93, 0.9), (0.8, 1.8)):
            pts.append((x + r * s * math.cos(a), y + r * s * math.sin(a), z + zz * s))
    hull(m, pts)
    for zz in (0.22, 1.45):
        cyl('metal', (x, y, z + zz * s), 0.89 * s, 0.14 * s, 7)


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
def ship_hull(L, B, T, F, ZT, KZ, bul=1.1, stripe=0.9, wl=0.25, mats=None):
    secs = []
    for t, f, zt, kz in zip(T, F, ZT, KZ):
        y = -L / 2 + t * L
        w = max(0.2, B / 2 * f)
        ins = min(0.35, w * 0.45)
        zd = zt - bul
        zs = zt - stripe
        zb = (wl + kz) / 2 - 0.2
        secs.append([(-w, y, zt), (-w * 0.995, y, zs), (-w * 0.93, y, wl), (-w * 0.62, y, zb), (0, y, kz),
                     (w * 0.62, y, zb), (w * 0.93, y, wl), (w * 0.995, y, zs), (w, y, zt),
                     (w - ins, y, zt), (w - ins, y, zd), (-(w - ins), y, zd), (-(w - ins), y, zt)])
    mats = mats or ['pas', 'kadlub', 'dno', 'dno', 'dno', 'dno', 'kadlub', 'pas', 'belki', 'deski', 'poklad', 'deski', 'belki']
    loft(mats, secs, inward={9, 11}, caps=('kadlub2', 'kadlub2'))
    return secs


def sail(c, W, H, belly=1.0, m='plotno', rz=0.0, taper=0.0):
    """Square sail hanging from a yard at c (top centre), bellied to local +Y."""
    with local(c, rz):
        pts = []
        for i in range(5):
            u = -1 + i * 0.5
            for j in range(4):
                v = j / 3
                wx = W / 2 * (1 - taper * v)
                b = belly * (1 - u * u * 0.85) * math.sin(math.pi * (0.15 + 0.7 * v))
                pts.append((u * wx, b + 0.15, -v * H))
        for u in (-1, 1):
            for v in (0, 1):
                pts.append((u * W / 2 * (1 - taper * v), 0.0, -v * H))
        hull(m, pts)
        boxr('plotno2', -W / 2 * (1 - taper), W / 2 * (1 - taper), -0.05, 0.25, -H - 0.05, -H + 0.35)


def big_ship(c):
    """Two-masted merchant ship (~34 long, beam 9.5), bow to +Y, moored to the main pier on its port side."""
    global G
    G = 'statek'
    L, B = 34.0, 9.6
    with local(c, 0):
        T = [0.0, 0.06, 0.18, 0.34, 0.5, 0.66, 0.8, 0.91, 1.0]
        F = [0.80, 0.90, 0.98, 1.0, 1.0, 0.95, 0.80, 0.52, 0.12]
        ZT = [6.4, 6.1, 5.0, 4.4, 4.2, 4.3, 4.7, 5.4, 6.0]
        KZ = [-1.4, -2.3, -2.7, -2.8, -2.8, -2.8, -2.6, -1.8, 0.4]
        ship_hull(L, B, T, F, ZT, KZ, bul=1.2)
        y0 = -L / 2
        # stern castle (aft cabin) with lit windows to the front and a railed poop deck
        cy1 = y0 + 0.24 * L
        zd = 4.4 - 1.2
        hw = B / 2 * 0.9 - 0.4
        boxr('deski', -hw + 0.1, hw - 0.1, y0 + 0.6, cy1, zd, zd + 3.4)
        boxr('belki', -hw, hw, y0 + 0.4, cy1 + 0.3, zd + 3.4, zd + 3.8)
        for x in (-hw + 1.6, hw - 1.6):
            win((x, cy1 + 0.02, zd + 1.9), '+y', 1.2, 1.4, lit=True, shutters=False)
        door((0, cy1 + 0.02, zd), '+y', 1.8, 2.9, lamp=False)
        for x in (-hw, hw):
            beam('belki', (x, y0 + 0.6, zd + 3.8), (x, cy1 + 0.2, zd + 3.8), 0.25)
            for k in range(5):
                yy = y0 + 0.8 + k * (cy1 - y0 - 1.0) / 4
                beam('belki', (x, yy, zd + 3.8), (x, yy, zd + 5.0), 0.22)
            beam('belki', (x, y0 + 0.6, zd + 5.0), (x, cy1 + 0.2, zd + 5.0), 0.25)
        beam('belki', (-hw, cy1 + 0.2, zd + 5.0), (hw, cy1 + 0.2, zd + 5.0), 0.25)
        # transom: gallery windows on the stern
        for x in (-2.2, 0, 2.2):
            boxr('belki', x - 0.85, x + 0.85, y0 - 0.25, y0 + 0.05, 3.3, 5.3)
            boxr('okno', x - 0.6, x + 0.6, y0 - 0.32, y0 - 0.1, 3.5, 5.1)
        boxr('zloto', -B / 2 * 0.7, B / 2 * 0.7, y0 - 0.3, y0 + 0.05, 5.7, 6.0)
        # rudder + stern lantern
        boxr('kadlub2', -0.3, 0.3, y0 - 1.1, y0 - 0.1, -2.0, 5.0)
        beam('metal', (0, y0 + 0.2, zd + 5.0), (0, y0 - 0.9, zd + 6.2), 0.2)
        lantern((0, y0 - 0.9, zd + 5.6), 1.0, 260, 22)
        # forecastle platform with rail
        fy0 = y0 + 0.8 * L
        boxr('poklad', -B / 2 * 0.74, B / 2 * 0.74, fy0, y0 + 0.93 * L, 4.6, 5.0)
        boxr('belki', -B / 2 * 0.76, B / 2 * 0.76, fy0 - 0.3, fy0, 3.4, 5.0)
        # hatch, capstan, barrels on deck
        boxr('belki', -1.8, 1.8, -3.5, 0.5, zd, zd + 0.7)
        for k in range(4):
            boxr('stare2', -1.5, 1.5, -3.2 + k * 0.95, -2.5 + k * 0.95, zd + 0.7, zd + 0.85)
        cyl('belki', (0, 4.0, zd), 0.9, 1.4, 8, 0.7)
        cyl('drewno', (0, 4.0, zd + 1.4), 1.1, 0.3, 8)
        for k in range(4):
            a = k * math.pi / 4
            beam('deski', (1.6 * math.cos(a), 4.0 + 1.6 * math.sin(a), zd + 1.25), (-1.6 * math.cos(a), 4.0 - 1.6 * math.sin(a), zd + 1.25), 0.18)
        barrel((2.6, 8.5, zd), 0.85)
        barrel((-2.7, 8.0, zd), 0.85)
        barrel((-2.5, 9.6, zd), 0.75)
        crate_((2.3, -6.0, zd), 0.9, 0.3)
        # bowsprit, stem
        by = y0 + L
        beam('kadlub2', (0, by - 1.5, 0.2), (0, by + 0.5, 6.3), 0.6, 0.5)
        log('belki', (0, by - 3.0, 5.4), (0, by + 7.5, 8.8), 0.42, 6, 0.22)
        # anchor on the starboard bow
        with local((B / 2 * 0.5 + 0.25, by - 3.8, 2.6), 0):
            beam('metal', (0, 0, -1.6), (0, 0, 1.6), 0.25)
            beam('metal', (0, 0, -1.6), (0, -1.1, -0.6), 0.22)
            beam('metal', (0, 0, -1.6), (0, 1.1, -0.6), 0.22)
            beam('metal', (0, -0.9, 1.3), (0, 0.9, 1.3), 0.2)
        # masts, yards, sails, crow's nest, pennants
        masts = ((y0 + 0.47 * L, 27.0, ((15.0, 15.0, 8.6), (23.5, 10.4, 6.6))),   # main: (yard z, width, sail h)
                 (y0 + 0.76 * L, 21.0, ((12.5, 12.2, 7.2), (19.0, 8.6, 5.2))))
        for k, (my, mh, yards) in enumerate(masts):
            log('drewno', (0, my, zd - 0.2), (0, my, mh), 0.5, 8, 0.3)
            for (yz, yw, sh) in yards:
                log('belki', (-yw / 2, my + 0.55, yz), (yw / 2, my + 0.55, yz), 0.24, 6, 0.24)
                sail((0, my + 0.6, yz - 0.25), yw - 0.8, sh, belly=1.4 if sh > 7 else 1.0, taper=0.08)
            cyl('belki', (0, my, yards[0][0] + 2.0), 1.4, 1.0, 8, 1.6)
            boxr('belki', -0.2, 0.2, my - 0.2, my + 0.2, mh, mh + 0.4)
            prism('czerwien' if k == 0 else 'sztandar', [(0, 0), (0.0, -1.2), (5.0 if k == 0 else 3.5, -0.5)], 0.12,
                  mtx((0.2, my, mh - 0.2), (0, 0, -math.pi / 2 + 0.35)))
            # shrouds: three per side from the top of the lower mast to the rail
            for s in (-1, 1):
                for d in (-1.4, 1.4):
                    rx = s * (B / 2 * 0.97)
                    beam('lina', (s * 0.4, my, yards[0][0] + 1.6), (rx, my + d - 1.0, 4.2), 0.1)
        # stays and the jib
        beam('lina', (0, masts[0][0], masts[0][1] - 1.0), (0, masts[1][0], masts[1][2][0][0] + 2.0), 0.12)
        beam('lina', (0, masts[1][0], masts[1][1] - 1.0), (0, by + 7.3, 8.7), 0.12)
        hull('plotno', [(0, masts[1][0] + 1.2, masts[1][1] - 3.5), (0, by + 6.3, 8.6), (0, by + 1.0, 6.5),
                        (0.5, by - 0.5, 10.0), (-0.1, by + 0.4, 8.0)])
        G = 'pomosty'


def sloop(c):
    """Single-masted sloop, moored with the sail furled on the boom."""
    global G
    G = 'slup'
    L, B = 22.0, 6.4
    with local(c, 0):
        T = [0.0, 0.1, 0.3, 0.5, 0.7, 0.86, 1.0]
        F = [0.78, 0.92, 1.0, 1.0, 0.88, 0.58, 0.1]
        ZT = [3.6, 3.4, 3.0, 2.9, 3.0, 3.4, 4.0]
        KZ = [-0.9, -1.6, -2.0, -2.1, -2.0, -1.4, 0.4]
        ship_hull(L, B, T, F, ZT, KZ, bul=0.8, stripe=0.6,
                  mats=['czerwien', 'kadlub', 'dno', 'dno', 'dno', 'dno', 'kadlub', 'czerwien', 'belki', 'deski', 'poklad', 'deski', 'belki'])
        y0 = -L / 2
        zd = 2.1
        # cabin
        boxr('deski', -2.0, 2.0, y0 + 2.0, y0 + 7.0, zd, zd + 2.0)
        boxr('belki', -2.3, 2.3, y0 + 1.8, y0 + 7.2, zd + 2.0, zd + 2.3)
        for x in (-2.02, 2.02):
            boxr('okno', x - 0.06, x + 0.06, y0 + 3.5, y0 + 5.0, zd + 0.9, zd + 1.6)
        win((0, y0 + 7.02, zd + 1.1), '+y', 0.9, 0.9, lit=True, shutters=False)
        # tiller and rudder
        boxr('kadlub2', -0.22, 0.22, y0 - 0.8, y0 - 0.05, -1.4, 3.6)
        beam('belki', (0, y0 - 0.4, 3.6), (0, y0 + 2.2, 3.0), 0.25)
        # mast, boom with furled sail, gaff, bowsprit, stays
        my = y0 + 0.58 * L
        log('drewno', (0, my, zd - 0.2), (0, my, 21.0), 0.38, 8, 0.22)
        log('belki', (0, my - 0.3, zd + 2.6), (0, y0 + 0.8, zd + 3.2), 0.22, 6)
        for k in range(6):
            t = k / 5
            ell('plotno', (0, my - 1.5 - t * (my - y0 - 3.5), zd + 3.25 + 0.05 * k), (0.55, 1.6, 0.45), 6, 3)
        log('belki', (0, my - 0.3, 17.5), (0, my - 6.5, 19.8), 0.2, 6)
        rope((0, my - 6.5, 19.8), (0, y0 + 0.8, zd + 3.3), 0.4, 0.08)
        log('belki', (0, y0 + L - 2.0, 3.6), (0, y0 + L + 4.5, 5.4), 0.28, 6, 0.16)
        beam('lina', (0, my, 20.6), (0, y0 + L + 4.3, 5.4), 0.1)
        beam('lina', (0, my, 20.6), (0, y0 + 0.6, 3.8), 0.1)
        for s in (-1, 1):
            for d in (-1.2, 1.0):
                beam('lina', (s * 0.3, my, 17.0), (s * B / 2 * 0.95, my + d, 3.0), 0.09)
        # small jib furled along the forestay
        hull('plotno2', [(0, my + 1.0, 17.5), (0, y0 + L + 3.5, 5.6), (0.35, y0 + L + 2.0, 6.6), (-0.35, my + 3.0, 14.0)])
        prism('sztandar', [(0, 0), (0, -0.9), (2.8, -0.4)], 0.1, mtx((0.15, my, 21.0), (0, 0, -math.pi / 2 + 0.4)))
        coil((1.6, y0 + 9.0, zd), 0.6)
        crate_((-1.4, y0 + 13.5, zd), 0.75, 0.4)
        barrel((1.5, y0 + 14.0, zd), 0.7)
        lantern((0, y0 + 7.0, zd + 3.4), 0.6, 120, 14)
        beam('metal', (0, y0 + 7.0, zd + 2.3), (0, y0 + 7.0, zd + 4.1), 0.1)
    G = 'pomosty'


# ================================================================ shipwright: slipway, frame, shed, workshop
SW_X = -53.0          # slipway axis
SW_Y0, SW_Y1 = -42.0, -6.0
SW_Z0, SW_Z1 = DZ, -2.6


def ramp_z(y):
    t = (y - SW_Y0) / (SW_Y1 - SW_Y0)
    return SW_Z0 + (SW_Z1 - SW_Z0) * t


def shipwright():
    global G
    G = 'szkutnik'
    # slipway: two greased ways on sleepers, piles under the lower part
    for k in range(12):
        y = SW_Y0 + 1.0 + k * 3.05
        z = ramp_z(y)
        beam('belki', (SW_X - 5.6, y, z - 0.25), (SW_X + 5.6, y, z - 0.25), 0.5, 1.0)
        if z < 1.6 and k % 2:
            for x in (SW_X - 4.8, SW_X + 4.8):
                pile(x, y, z - 0.5, 0.4)
    for x in (SW_X - 2.4, SW_X + 2.4):
        beam('smola', (x, SW_Y0, SW_Z0 + 0.1), (x, SW_Y1, SW_Z1 + 0.1), 0.45, 0.9)
    # side walkways of the yard
    deck(SW_X - 9.5, SW_X - 6.0, -40.0, -20.0, along='y', step=6.7)
    # the ship frame (bow to the land), tilted with the ramp
    ang = math.atan2(SW_Z1 - SW_Z0, SW_Y1 - SW_Y0)
    cy = -30.0
    L, B = 18.0, 7.2
    with local((SW_X, cy, ramp_z(cy) + 2.9), math.pi, rx=-ang):
        T = [0.0, 0.12, 0.26, 0.4, 0.55, 0.7, 0.84, 1.0]
        F = [0.75, 0.9, 1.0, 1.0, 0.98, 0.85, 0.6, 0.12]
        ZT = [4.6, 4.3, 4.0, 3.9, 3.9, 4.1, 4.5, 5.0]
        KZ = [-0.6, -1.0, -1.2, -1.2, -1.2, -1.1, -0.8, 0.3]
        # keel, stem, sternpost
        beam('drewno', (0, -L / 2, -1.4), (0, L / 2, -1.4), 0.7, 0.6)
        beam('drewno', (0, L / 2 - 0.4, -1.4), (0, L / 2 + 0.8, 5.2), 0.6)
        beam('drewno', (0, -L / 2 + 0.2, -1.4), (0, -L / 2 - 0.3, 4.8), 0.6)
        ribs = []
        for t, f, zt, kz in zip(T, F, ZT, KZ):
            y = -L / 2 + t * L
            w = B / 2 * f
            zb = (0.25 + kz) / 2 - 0.2
            ribs.append((y, w, zt, kz, zb))
            if 0 < t < 1:
                pts = [(-w, zt), (-w * 0.93, 0.25), (-w * 0.62, zb), (0, kz), (w * 0.62, zb), (w * 0.93, 0.25), (w, zt)]
                for a, b_ in zip(pts[:-1], pts[1:]):
                    beam('sloj', (a[0], y, a[1]), (b_[0], y, b_[1]), 0.36, 0.42)
                beam('drewno', (-w, y, zt - 0.8), (w, y, zt - 0.8), 0.3)
        # lower strakes planked on the middle stations (thin closed band)
        secs = []
        for (y, w, zt, kz, zb) in ribs[1:-1]:
            o = [(-w * 0.95, y, 1.2), (-w * 0.93, y, 0.25), (-w * 0.62, y, zb), (0, y, kz), (w * 0.62, y, zb), (w * 0.93, y, 0.25), (w * 0.95, y, 1.2)]
            i_ = [(x * 0.9, yy, z + 0.25) for (x, yy, z) in o[::-1]]
            secs.append([(x * 1.04, yy, z) for (x, yy, z) in o] + i_)
        n = len(secs[0])
        mats = ['stare'] * 6 + ['sloj'] + ['deski'] * 6 + ['sloj']
        loft(mats, secs, inward=set(range(7, 13)), caps=('sloj', 'sloj'))
        # a gunwale stringer along the ribs
        for s in (-1, 1):
            for a, b_ in zip(ribs[:-1], ribs[1:]):
                beam('drewno', (s * a[1], a[0], a[2] - 0.2), (s * b_[1], b_[0], b_[2] - 0.2), 0.3, 0.4)
        # cradle blocks under the keel down to the ways
        for y in (-6.0, -1.5, 3.0, 7.0):
            boxr('belki', -1.4, 1.4, y - 0.6, y + 0.6, -2.9, -1.7)
            boxr('stare2', -0.9, 0.9, y - 0.5, y + 0.5, -1.7, -1.4)
            for s in (-1, 1):
                beam('belki', (s * 3.4, y, -2.8), (s * B / 2 * 0.7, y, 0.0), 0.35)
    # scaffolding on both sides: posts, plank walk at the gunwale height, a ladder
    for s in (-1, 1):
        x = SW_X + s * 5.2
        ys = [-38.0, -32.5, -27.0, -21.5]
        for y in ys:
            z0 = ramp_z(y)
            boxr('stare2', x - 0.25, x + 0.25, y - 0.25, y + 0.25, z0 - 0.4, ramp_z(-38.0) + 7.6)
        for a, b_ in zip(ys[:-1], ys[1:]):
            za, zb_ = ramp_z(a) + 5.2, ramp_z(b_) + 5.2
            beam('deski', (x + s * 0.2, a, za), (x + s * 0.2, b_, zb_), 0.3, 1.4)
            beam('stare2', (x, a, ramp_z(a) + 0.5), (x, b_, zb_ - 0.3), 0.22)
    lt = ramp_z(-36.0) + 5.4
    for dy in (-0.75, 0.75):
        beam('drewno', (SW_X - 6.9, -36.0 + dy, DZ), (SW_X - 5.3, -36.0 + dy, lt), 0.24)
    for k in range(7):
        t = (k + 0.6) / 7.5
        z = DZ + (lt - DZ) * t
        x = SW_X - 6.9 + 1.6 * t
        beam('belki', (x, -36.75, z), (x, -35.25, z), 0.18)
    # open shed over the upper slipway: six posts, tie beams, slate roof
    for x in (SW_X - 7.0, SW_X + 7.0):
        for y in (-42.5, -35.0, -27.5):
            z0 = max(ramp_z(y) - 1.0, DZ if abs(x - SW_X) > 6 else ramp_z(y) - 1.0)
            log('drewno', (x, y, z0), (x, y, 15.0), 0.45, 6)
            if z0 < DZ - 0.5:
                pile(x, y, z0, 0.5)
        beam('belki', (x, -43.0, 15.0), (x, -27.0, 15.0), 0.6)
        for y in (-42.5, -35.0, -27.5):
            beam('belki', (x, y + 1.8, 15.0), (x, y, 13.0), 0.35)
    for y in (-42.5, -35.0, -27.5):
        beam('belki', (SW_X - 7.2, y, 15.0), (SW_X + 7.2, y, 15.0), 0.55)
    with local((SW_X, -35.0, 0), 0):
        roof(14.0, 16.0, 15.3, 5.2, ov=1.4, mat='dach', rows=4)
    # a hanging block and tackle from the tie beam
    beam('lina', (SW_X, -35.0, 15.0), (SW_X, -35.0, 10.6), 0.1)
    cyl('drewno', (SW_X, -35.0, 10.0), 0.4, 0.8, 6)
    # timber stack, plank pile, sawhorse with a log, tar barrels and pot (on the west walkway / quay)
    for row in range(2):
        for k in range(4 - row):
            x = SW_X - 9.0 + k * 0.85 + row * 0.42
            log('drewno', (x, -22.5, DZ + 0.42 + row * 0.75), (x, -30.0, DZ + 0.42 + row * 0.75), 0.4, 5)
    for k in range(5):
        boxr(('deski', 'stare', 'sloj')[k % 3], SW_X - 9.2, SW_X - 7.0, -36.6 + k * 0.05, -31.0, DZ + k * 0.3, DZ + k * 0.3 + 0.28)
    with local((SW_X + 7.4, -30.0, DZ), 0.4):
        for s in (-1, 1):
            beam('belki', (s * 0.4, -1.4, 0), (0, -1.4, 1.6), 0.18)
            beam('belki', (s * 0.4, 1.4, 0), (0, 1.4, 1.6), 0.18)
        log('drewno', (0, -2.4, 1.9), (0, 2.4, 1.9), 0.4, 6)
    barrel((SW_X + 7.4, -37.0, DZ), 0.9, 'smola')
    barrel((SW_X + 7.4, -38.9, DZ), 0.8, 'smola')
    cyl('metal', (SW_X + 7.5, -34.6, DZ), 0.7, 0.9, 7, 0.85)
    cyl('smola', (SW_X + 7.5, -34.6, DZ + 0.9), 0.75, 0.02, 7)
    G = 'pomosty'


def workshop(c):
    """The shipwright's workshop: low plank hall, a lean-to on the slipway side, a carved ship over the door."""
    global G
    G = 'szkutnik'
    W, D = 9.0, 9.0
    stilt_house(c, W, D, h1=7.4, upper=False, roofm='dach', rise=5.6, seed=21, chim=True)
    with local((c[0], c[1], DZ), 0):
        # lean-to towards the slipway (-X)
        for y in (-3.5, 3.5):
            boxr('belki', -W / 2 - 3.6, -W / 2 - 3.1, y - 0.25, y + 0.25, 0, 5.0)
        hull('dach', [(-W / 2, y, 6.6) for y in (-4.4, 4.4)] + [(-W / 2 - 4.2, y, 4.8) for y in (-4.4, 4.4)]
             + [(-W / 2, y, 7.0) for y in (-4.4, 4.4)] + [(-W / 2 - 4.2, y, 5.2) for y in (-4.4, 4.4)])
        # carved ship silhouette above the door
        with local((-W / 4, -D / 2 - 0.4, 6.4), 0):
            prism('zloto', [(-1.6, 0), (1.6, 0), (1.2, -0.7), (-1.2, -0.7)], 0.16)
            prism('zloto', [(-0.05, 0), (-0.05, 1.7), (-1.1, 0.25)], 0.12)
            prism('zloto', [(0.15, 0), (0.15, 1.4), (1.0, 0.25)], 0.12)
    G = 'pomosty'


# ================================================================ fisherman, captain, fishing master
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


def fisherman(c):
    global G
    G = 'rybak'
    W, D = 8.0, 8.0
    stilt_house(c, W, D, h1=7.0, upper=False, roofm='dach', rise=5.4, seed=31, chim=True)
    x, y = c
    # nets drying on two racks behind the hut, a fish drying line, baskets, floats on the wall
    net_rack((x + 2.4, y + 8.4, DZ), math.pi / 2, 6.0)
    net_rack((x - 2.6, y + 10.0, DZ), math.pi / 2 + 0.15, 4.6)
    for yy in (y - 4.55, y - 0.35):
        boxr('belki', x - 4.8, x - 4.5, yy - 0.15, yy + 0.15, DZ, DZ + 5.0)
    beam('drewno', (x - 4.65, y - 4.55, DZ + 4.8), (x - 4.65, y - 0.35, DZ + 4.8), 0.18)
    for k in range(4):
        fish_((x - 4.65, y - 4.0 + k * 1.0, DZ + 3.9), math.pi / 2, 0.75, hang=True)
    basket((x + 2.4, y - 5.2, DZ))
    basket((x + 3.6, y - 4.8, DZ), fish=False)
    coil((x - 1.0, y - 5.6, DZ), 0.7)
    for k in range(4):
        box('korek', (x + W / 2 + 0.2, y - 2.0 + k * 1.2, DZ + 5.0 + 0.3 * (k % 2)), (0.35, 0.5, 0.5))
    # a big pike over the door, an oar pair against the wall
    with local((x - W / 4, y - D / 2 - 0.4, DZ + 6.5), 0, 1.6):
        hull('zloto', [(-1.2, 0, 0), (1.0, 0, 0), (0, 0, 0.35), (0, 0, -0.3), (0, -0.1, 0), (0, 0.1, 0)])
        hull('zloto', [(1.0, 0, 0), (1.6, 0, 0.35), (1.6, 0, -0.35), (1.3, 0.06, 0)])
    beam('deski', (x + W / 2 + 0.3, y + 1.2, DZ), (x + W / 2 + 0.3, y + 1.8, DZ + 6.0), 0.18)
    beam('deski', (x + W / 2 + 0.3, y + 2.2, DZ), (x + W / 2 + 0.35, y + 2.0, DZ + 5.8), 0.18)
    G = 'pomosty'


def ship_wheel(c, r=1.2, face='-y'):
    rz = {'-y': 0.0, '+y': math.pi, '-x': -math.pi / 2, '+x': math.pi / 2}[face]
    with local(c, rz):
        n = 10
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            prism('braz', [(r * math.cos(a0), r * math.sin(a0)), (r * math.cos(a1), r * math.sin(a1)),
                           (0.8 * r * math.cos(a1), 0.8 * r * math.sin(a1)), (0.8 * r * math.cos(a0), 0.8 * r * math.sin(a0))], 0.2)
        for i in range(8):
            a = 2 * math.pi * i / 8
            beam('drewno', (0, 0, 0), (1.35 * r * math.cos(a), 0, 1.35 * r * math.sin(a)), 0.16)
        cyl('braz', (0, 0.1, 0), 0.3 * r, 0.35, 8, rot=(math.pi / 2, 0, 0))


def captain(c, board_c):
    global G
    G = 'kapitan'
    W, D = 8.0, 8.0
    stilt_house(c, W, D, h1=7.6, upper=False, roofm='lupek', rise=5.6, seed=41, chim=True, lamp=False)
    x, y = c
    ship_wheel((x - W / 4, y - D / 2 - 0.35, DZ + 7.0), 0.75)
    # anchor against the east wall, ship's bell on a little frame by the door
    with local((x + W / 2 + 0.45, y - 1.0, DZ + 0.4), 0):
        beam('metal', (0, 0, 0.6), (0, 0, 4.0), 0.3)
        beam('metal', (0, -1.0, 3.3), (0, 1.0, 3.3), 0.24)
        for s in (-1, 1):
            beam('metal', (0, 0, 0.6), (0, s * 1.4, 1.6), 0.28)
            beam('metal', (0, s * 1.4, 1.6), (0, s * 1.6, 2.3), 0.22)
        cyl('metal', (0, 0, 4.0), 0.4, 0.4, 6, 0.3, rot=(0, math.pi / 2, 0))
    bx, by = x + 5.0, y + 3.0
    for s in (-1, 1):
        beam('belki', (bx + s * 0.9, by, DZ), (bx + s * 0.9, by, DZ + 3.6), 0.3)
    beam('belki', (bx - 1.2, by, DZ + 3.6), (bx + 1.2, by, DZ + 3.6), 0.3)
    cyl('braz', (bx, by, DZ + 2.4), 0.7, 1.0, 8, 0.35)
    beam('metal', (bx, by, DZ + 3.4), (bx, by, DZ + 3.6), 0.1)
    # the voyage board: painted sea chart with islands and a dotted route, boarded-up routes ("Wkrótce")
    bx, by = board_c
    with local((bx, by, DZ), 0):
        for s in (-1, 1):
            boxr('belki', s * 3.0 - 0.3, s * 3.0 + 0.3, -0.3, 0.3, 0, 7.4)
        boxr('belki', -3.4, 3.4, -0.35, 0.35, 6.9, 7.3)
        hull('lupek', [(sx * 3.9, y_, 7.3) for sx in (-1, 1) for y_ in (-1.4, 1.0)] + [(sx * 3.9, -0.2, 8.6) for sx in (-1, 1)])
        boxr('deski', -2.75, 2.75, -0.15, 0.15, 2.4, 6.6)
        boxr('belki', -2.9, 2.9, -0.25, 0.2, 2.2, 2.45)
        # chart (left)
        boxr('morze', -2.5, 0.4, -0.26, -0.15, 2.8, 6.2)
        for (ix, iz, w, h) in ((-1.8, 5.3, 0.9, 0.5), (-0.6, 3.6, 1.1, 0.6), (-1.9, 3.3, 0.5, 0.4)):
            prism('piasek', [(ix - w / 2, iz), (ix - w / 4, iz + h / 2), (ix + w / 3, iz + h / 2.2), (ix + w / 2, iz - h / 4), (ix, iz - h / 2)], 0.08, mtx((0, -0.3, 0)))
        for k in range(5):
            box('papier', (-1.7 + k * 0.28, -0.32, 5.0 - k * 0.32), (0.14, 0.04, 0.14))
        prism('belki', [(-0.3, 0), (0.3, 0), (0.2, -0.15), (-0.2, -0.15)], 0.06, mtx((-0.4, -0.33, 3.85)))
        prism('plotno', [(-0.02, 0), (-0.02, 0.45), (-0.25, 0.05)], 0.05, mtx((-0.4, -0.34, 3.85)))
        # boarded-up voyages (right): two planks across, a red cord and a padlock
        boxr('papier', 0.7, 2.5, -0.22, -0.15, 4.6, 6.2)
        boxr('papier', 0.7, 2.5, -0.22, -0.15, 2.8, 4.3)
        for zc in (5.4, 3.55):
            box('stare2', (1.6, -0.35, zc), (2.4, 0.16, 0.42), (0, 0.45, 0))
            box('stare', (1.6, -0.42, zc), (2.4, 0.16, 0.42), (0, -0.45, 0))
        box('czerwien', (1.6, -0.5, 4.45), (2.2, 0.06, 0.12))
        boxr('braz', 1.4, 1.8, -0.6, -0.45, 4.25, 4.65)
        # notes pinned on the lower rail and a lantern on top
        for k, (nx, nz) in enumerate(((-2.2, 1.4), (-1.0, 1.6), (1.2, 1.5))):
            boxr('deski', nx - 0.75, nx + 0.75, -0.12, 0.12, 0.9, 2.2) if k == 0 else None
            box('papier', (nx, -0.2, nz), (0.8, 0.05, 1.0), (0, 0.08 * (k - 1), 0))
        beam('metal', (-3.0, -0.3, 7.0), (-3.7, -1.3, 7.0), 0.12)
        lantern((-3.7, -1.3, 6.2), 0.6, 140, 14)
    G = 'pomosty'


def fishing_stall(c):
    """Stall of the fishing master at the main pier: counter, rod rack, bait tubs, a big wooden fish sign."""
    global G
    G = 'wedkarz'
    x, y = c
    with local((x, y, DZ), 0):
        # back wall + side walls, counter facing +X (the pier)
        boxr('stare2', -2.6, -2.2, -3.0, 3.0, 0, 6.0)
        for s in (-1, 1):
            boxr('deski', -2.6, 1.8, s * 3.0 - 0.2, s * 3.0 + 0.2, 0, 3.0)
            boxr('belki', 1.6, 2.0, s * 3.0 - 0.25, s * 3.0 + 0.25, 0, 6.2)
            boxr('belki', -2.6, -2.2, s * 3.0 - 0.25, s * 3.0 + 0.25, 0, 6.6)
        boxr('deski', 1.0, 2.0, -2.8, 2.8, 0, 2.6)
        boxr('belki', 0.8, 2.3, -3.1, 3.1, 2.6, 2.9)
        hull('dachowka', [(-3.2, s * 3.8, 6.9) for s in (-1, 1)] + [(2.9, s * 3.8, 5.6) for s in (-1, 1)]
             + [(-3.2, s * 3.8, 7.25) for s in (-1, 1)] + [(2.9, s * 3.8, 5.95) for s in (-1, 1)])
        for k in range(4):
            xx = -2.4 + k * 1.4
            zz = 6.9 + (5.6 - 6.9) * (xx + 3.2) / 6.1 + 0.4
            beam('dachowka_l', (xx, -3.9, zz), (xx, 3.9, zz), 0.16, 0.45)
        # rods leaning on the back wall (thin, long), reels
        for k in range(6):
            yy = -2.4 + k * 0.95
            beam('drewno', (-1.9, yy, 0.2), (-2.05, yy + 0.3, 8.0), 0.14)
            cyl('metal', (-1.75, yy + 0.02, 1.4), 0.25, 0.2, 6, rot=(0, math.pi / 2, 0))
        # bait tubs and a fish on the counter
        cyl('stare', (1.4, 1.8, 2.9), 0.5, 0.6, 7)
        cyl('stare2', (1.4, 0.6, 2.9), 0.45, 0.5, 7)
        fish_((1.4, -1.0, 3.05), 0.2, 1.0)
        # big carved fish sign on a bracket over the pier
        beam('belki', (1.8, 0, 6.2), (4.4, 0, 6.2), 0.3)
        beam('metal', (4.2, 0, 6.1), (4.2, 0, 5.4), 0.08)
        with local((4.2, 0, 4.6), math.pi / 2, 1.0):
            prism('deski', [(-1.6, 0), (-0.6, 0.6), (0.6, 0.55), (1.1, 0.1), (1.6, 0.6), (1.6, -0.6), (1.1, -0.1), (0.6, -0.55), (-0.6, -0.6)], 0.2)
            box('zloto', (-1.0, 0, 0.12), (0.22, 0.3, 0.22))
        lantern((1.9, 2.4, 5.0), 0.6, 120, 14)
    G = 'pomosty'


# ================================================================ lighthouse on the rocky cape
LH = (57.5, -29.0)
CAPE_Z = 6.6


def lighthouse():
    global G
    G = 'latarnia'
    cx, cy = LH
    rr = random.Random(77)
    # the cape: big rocks out of the sea around a paved platform; lower ledges to the north (fishing spot)
    cyl('kamien2', (cx, cy, CAPE_Z - 0.9), 8.2, 0.9, 8, 8.0)
    rock('skala2', (cx, cy, 2.0), (10.5, 10.5, 4.6), 71, 16, flat=0.9)
    boxr('kamien2', 50.6, 54.5, -38.4, -32.4, CAPE_Z - 1.2, CAPE_Z)
    boxr('kamien', 50.8, 54.3, -38.2, -32.6, 0.0, CAPE_Z - 1.2)
    for k in range(14):
        a = 2 * math.pi * k / 14 + rr.uniform(-0.15, 0.15)
        d = rr.uniform(8.6, 10.0)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        if y < -31 and x < 55:
            continue
        h = rr.uniform(5.5, 7.5) * (0.7 if y > cy + 5 else 1.0)
        rock('skala' if k % 2 else 'skala2', (x, y, h * 0.5 - 0.6), (rr.uniform(3.8, 5.4), rr.uniform(3.4, 4.8), h), 400 + k, 12, flat=0.6)
    for k in range(9):
        a = rr.uniform(0.6, 2.6)
        d = rr.uniform(10.5, 15.5)
        rock('skala2' if k % 2 else 'skala', (cx + d * math.cos(a), cy + d * math.sin(a), 0.2),
             (rr.uniform(1.6, 3.4), rr.uniform(1.6, 3.0), rr.uniform(1.4, 2.8)), 500 + k, 10, flat=0.4)
    for k in range(6):   # moss / weed at the waterline
        a = rr.uniform(0, 6.28)
        rock('mech', (cx + 9.5 * math.cos(a), cy + 9.5 * math.sin(a), 0.2), (2.2, 1.6, 0.7), 600 + k, 9, flat=0.3)
    # tower: stone base, banded plaster shaft, corbelled gallery, lantern room, conical roof
    z = CAPE_Z
    cyl('kamien', (cx, cy, z), 4.8, 3.2, 8, 4.6)
    cyl('kamien2', (cx, cy, z + 3.2), 4.8, 0.5, 8, 4.4)
    z0 = z + 3.7
    H = 21.0
    r0, r1 = 4.1, 3.1
    bands = ['tynk', 'czerwien', 'tynk', 'czerwien', 'tynk']
    hs = [5.0, 3.4, 5.0, 3.4, 4.2]
    zz = z0
    for m, h in zip(bands, hs):
        ra = r0 + (r1 - r0) * (zz - z0) / H
        rb = r0 + (r1 - r0) * (zz + h - z0) / H
        cyl(m, (cx, cy, zz), ra, h, 8, rb)
        zz += h
    top = zz
    # door facing the stairs (-Y, west-ish) and window slits
    with local((cx, cy, 0), math.radians(-42)):
        # local -Y points to the stairs side
        door((0, -4.55, z), '-y', 2.4, 3.0, lamp=True)
        boxr('kamien2', -2.0, 2.0, -5.4, -4.3, z - 0.3, z)
    for k, (a, h) in enumerate(((0.3, 12.0), (2.4, 17.0), (4.0, 22.5), (1.4, 26.0))):
        rz = a
        zc = h
        r = r0 + (r1 - r0) * (zc - z0) / H - 0.05
        with local((cx, cy, 0), rz):
            boxr('belki', -0.55, 0.55, -r - 0.15, -r + 0.4, zc - 1.0, zc + 1.0)
            boxr('okno', -0.35, 0.35, -r - 0.25, -r + 0.3, zc - 0.8, zc + 0.8)
    # gallery: corbels, slab, railing
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        with local((cx, cy, 0), a):
            boxr('kamien2', -0.4, 0.4, r1 - 0.2, r1 + 1.1, top - 1.2, top)
    cyl('kamien2', (cx, cy, top), 4.8, 0.6, 8, 4.8)
    for k in range(12):
        a = 2 * math.pi * k / 12
        beam('metal', (cx + 4.5 * math.cos(a), cy + 4.5 * math.sin(a), top + 0.6), (cx + 4.5 * math.cos(a), cy + 4.5 * math.sin(a), top + 2.4), 0.14)
        a2 = 2 * math.pi * (k + 1) / 12
        beam('metal', (cx + 4.5 * math.cos(a), cy + 4.5 * math.sin(a), top + 2.4), (cx + 4.5 * math.cos(a2), cy + 4.5 * math.sin(a2), top + 2.4), 0.16)
    # lantern room: glass core, eight iron mullions, roof, ball and vane
    lz = top + 0.6
    cyl('kamien', (cx, cy, lz), 3.0, 0.8, 8, 3.0)
    cyl('latarnia', (cx, cy, lz + 0.8), 2.5, 4.0, 8, 2.5)
    for k in range(8):
        a = 2 * math.pi * k / 8
        beam('metal', (cx + 2.62 * math.cos(a), cy + 2.62 * math.sin(a), lz + 0.8), (cx + 2.62 * math.cos(a), cy + 2.62 * math.sin(a), lz + 4.8), 0.2)
    cyl('metal', (cx, cy, lz + 2.7), 2.65, 0.2, 8)
    cyl('metal', (cx, cy, lz + 4.8), 3.4, 0.4, 8, 3.3)
    cyl('lupek', (cx, cy, lz + 5.2), 3.3, 3.6, 8, 0.0)
    ell('metal', (cx, cy, lz + 9.1), (0.45, 0.45, 0.45), 6, 3)
    beam('metal', (cx, cy, lz + 8.6), (cx, cy, lz + 11.0), 0.12)
    prism('metal', [(-1.4, -0.15), (0.9, -0.15), (0.9, -0.45), (1.6, 0.0), (0.9, 0.45), (0.9, 0.15), (-1.4, 0.15)], 0.08,
          mtx((cx, cy, lz + 10.5), (0, 0, 0.6)))
    LIGHTS.append(((cx, cy, lz + 2.8), 6000, 160, (1.0, 0.78, 0.45)))
    # stairs from the promenade end up to the platform (along +X), rope rail on the sea side
    sx0, sx1 = 46.5, 50.8
    sy0, sy1 = -38.2, -34.4
    n = 8
    for k in range(n):
        xa = sx0 + k * (sx1 - sx0) / n
        xb = xa + (sx1 - sx0) / n + 0.05
        zt = DZ + (CAPE_Z - DZ) * (k + 1) / n
        boxr('stare' if k % 2 else 'deski', xa, xb, sy0, sy1, zt - 0.45, zt)
        boxr('belki', xa, xb, sy0 - 0.3, sy0, zt - 1.2, zt - 0.3)
        boxr('belki', xa, xb, sy1, sy1 + 0.3, zt - 1.2, zt - 0.3)
    for x in (sx0 + 0.8, sx0 + 3.2):
        for y in (sy0 + 0.3, sy1 - 0.3):
            pile(x, y, DZ + (CAPE_Z - DZ) * (x - sx0) / (sx1 - sx0) - 1.2, 0.4)
    for k, x in enumerate((sx0 + 0.3, sx0 + 2.5, sx1 - 0.2)):
        zb = DZ + (CAPE_Z - DZ) * max(0.0, (x - sx0)) / (sx1 - sx0)
        cyl('belki', (x, sy1 + 0.1, zb), 0.24, 2.8, 5, 0.2)
        if k:
            px = (sx0 + 0.3, sx0 + 2.5)[k - 1]
            pz = DZ + (CAPE_Z - DZ) * (px - sx0) / (sx1 - sx0)
            rope((px, sy1 + 0.1, pz + 2.5), (x, sy1 + 0.1, zb + 2.5), 0.3, 0.13)
    # a lantern post at the top of the stairs, a bench and a coil of rope on the platform
    with local((0, 0, CAPE_Z - DZ), 0):
        lamp_post(53.8, -33.0, 7.0, (0, -1))
    boxr('belki', 60.0, 64.0, -23.4, -22.8, CAPE_Z, CAPE_Z + 1.2)
    boxr('stare', 59.8, 64.2, -23.8, -22.4, CAPE_Z + 1.2, CAPE_Z + 1.5)
    coil((53.6, -24.6, CAPE_Z), 0.7)
    barrel((63.4, -31.0, CAPE_Z), 0.85)
    G = 'pomosty'


# ================================================================ the town layout
def quay():
    """Stone quay along the shore: the sea face at y -40, top at DZ, coping stones, mooring rings."""
    global G
    G = 'nabrzeze'
    rr = random.Random(9)
    x0, x1 = -46.0, 52.0
    boxr('kamien', x0, x1, -42.0, -40.0, -2.5, DZ - 0.3)
    x = x0
    k = 0
    while x < x1:
        w = rr.uniform(2.2, 3.4)
        xe = min(x + w, x1)
        boxr(('kamien2', 'kamien', 'kamien2')[k % 3], x + 0.05, xe - 0.05, -42.2, -39.85, DZ - 0.3, DZ + 0.05 * (k % 2))
        x = xe
        k += 1
    for k in range(20):   # a few darker, proud stones and weed on the sea face
        xx = rr.uniform(x0 + 1, x1 - 1)
        zz = rr.uniform(-0.5, 1.8)
        boxr('k_dark' if k % 3 else 'mech', xx - 0.9, xx + 0.9, -40.05, -39.85, zz - 0.4, zz + 0.4)
    G = 'pomosty'


def piers():
    global G
    G = 'pomosty'
    # promenade along the quay
    deck(-46.0, 47.0, -40.0, -33.0, along='x', step=7.75, posts='ends', brace='sea')
    # side platforms of the buildings (attached to the promenade)
    deck(-46.0, -35.5, -33.0, -21.5, along='y', step=8.0)     # workshop
    deck(-34.5, -22.0, -33.0, -21.0, along='y', step=8.0)                              # house 1
    deck(-15.5, -4.5, -33.0, -13.5, along='y', step=6.5)                                # fisherman
    deck(4.5, 23.0, -33.0, -17.0, along='y', step=8.0)                                 # warehouse 1
    deck(23.5, 33.0, -33.0, -21.5, along='y', step=8.0)                                # house 2
    deck(33.5, 46.0, -33.0, -20.5, along='y', step=8.0)                                # warehouse 2
    # pier A (west) and pier B (main, long), end platform, side platforms on pier B
    deck(-21.0, -16.0, -33.0, 15.0, along='y', step=8.0, brace=True, posts=((0, 0), (0, 1), (3, 0), (6, 0), (6, 1)))
    deck(-3.0, 3.0, -33.0, 34.0, along='y', step=8.4, brace=True, posts=((2, 1), (4, 1), (6, 1), (8, 0), (4, 0)))
    deck(-7.0, 5.0, 34.0, 43.0, along='x', step=6.0, posts='ends')
    deck(-14.5, -3.0, -6.5, 8.5, along='y', step=7.5, edge_piles=(True, False))       # captain
    deck(-11.0, -3.0, 14.0, 24.0, along='y', step=10.0, edge_piles=(True, False))      # fishing stall
    # bollards with mooring lines to the ships
    for (bx, by) in ((2.4, 4.5), (2.4, 26.0), (-20.4, -12.0), (-20.4, 2.0)):
        bollard(bx, by)
    rope((2.4, 4.5, DZ + 0.9), (4.6, 3.2, 5.6), 0.5, 0.14)
    rope((2.4, 26.0, DZ + 0.9), (5.4, 27.5, 4.5), 0.4, 0.14)
    rope((-20.4, -12.0, DZ + 0.9), (-22.6, -13.6, 3.1), 0.3, 0.12)
    rope((-20.4, 2.0, DZ + 0.9), (-22.8, 1.6, 3.1), 0.3, 0.12)
    # gangplank from pier B onto the big ship
    beam('stare', (1.2, 14.0, DZ + 0.15), (5.2, 14.0, 4.75), 0.25, 2.0)
    for k in range(4):
        x = 1.8 + k * 0.95
        beam('belki', (x, 13.2, DZ + 0.42 + k * 0.4), (x, 14.8, DZ + 0.42 + k * 0.4), 0.12)
    # lantern posts along the promenade (sea side) and the piers
    lamp_post(-36.0, -33.6, 8.0, (0, -1))
    lamp_post(-19.5, -33.5, 8.0, (0, -1))
    lamp_post(4.0, -33.6, 8.0, (0, -1))
    lamp_post(23.6, -33.6, 8.0, (0, -1))
    lamp_post(-16.6, 13.6, 7.0, (1, 0))
    lamp_post(2.4, -12.0, 7.0, (1, 0))
    lamp_post(2.4, 21.0, 7.0, (1, 0))
    lamp_post(-6.3, 42.3, 7.0, (0, 1))
    lamp_post(4.3, 42.3, 7.0, (0, 1))
    # fishing spot at the end of pier B: bench, bucket, rope rail on the sea edge
    boxr('belki', -3.0, 3.0, 40.2, 40.6, DZ, DZ + 1.1)
    boxr('stare', -3.2, 3.2, 39.9, 41.0, DZ + 1.1, DZ + 1.4)
    cyl('stare2', (-4.6, 39.0, DZ), 0.5, 0.8, 7, 0.6)
    rope_rail([(-6.8, 42.8), (-3.4, 43.0), (0, 43.0), (3.4, 43.0)], 2.4)
    # props on the promenade and piers
    barrel((-33.0, -37.5, DZ))
    barrel((-31.4, -38.6, DZ), 0.9)
    barrel((-32.3, -37.9, DZ + 1.8), 0.8)
    crate_((-26.0, -38.3, DZ), 1.0, 0.2)
    crate_((-24.2, -38.6, DZ), 0.9, -0.2)
    crate_((-25.2, -38.4, DZ + 1.8), 0.8, 0.5)
    for (sx, sy, r) in ((-8.0, -38.4, 0.3), (-6.6, -38.8, -0.4), (-7.4, -37.4, 1.0)):
        sack((sx, sy, DZ), r)
    crate_((6.5, -35.5, DZ), 1.0, 0.1)
    crate_((8.4, -35.2, DZ), 1.0, -0.15)
    crate_((7.3, -35.4, DZ + 1.8), 0.9, 0.35)
    barrel((10.4, -35.2, DZ))
    barrel((26.0, -38.0, DZ), 0.95)
    barrel((27.6, -38.6, DZ), 0.9)
    crate_((40.5, -37.8, DZ), 1.0, 0.3)
    crate_((42.4, -38.4, DZ), 0.9, -0.3)
    sack((44.0, -37.4, DZ), 0.5)
    basket((-1.6, 5.0, DZ))
    coil((1.6, 12.0, DZ), 0.75)
    barrel((-1.8, 27.0, DZ), 0.9)
    crate_((1.7, 33.0, DZ), 0.9, 0.25)
    basket((-18.8, 8.0, DZ), fish=True)
    coil((-17.4, -4.0, DZ), 0.7)
    crate_((-19.6, -24.0, DZ), 0.85, 0.4)


def build_all():
    global G
    quay()
    piers()
    shipwright()
    workshop((-40.5, -27.0))
    G = 'dom1'
    stilt_house((-28.2, -26.8), 10.0, 9.5, h1=7.6, h2=6.8, roofm='lupek', seed=11)
    G = 'dom2'
    stilt_house((28.2, -27.0), 8.4, 9.0, h1=7.4, h2=6.6, roofm='dach', seed=12)
    G = 'magazyn1'
    warehouse((13.8, -25.0), 14.0, 12.0, H=10.0, roofm='dach', seed=13)
    G = 'magazyn2'
    warehouse((39.8, -26.8), 9.6, 10.6, H=8.4, roofm='lupek', seed=14, hoist=False)
    G = 'pomosty'
    fisherman((-10.0, -27.5))
    captain((-9.0, 2.6), (-6.2, -4.6))
    fishing_stall((-7.0, 19.0))
    big_ship((8.6, 17.0, 0))
    sloop((-25.4, -5.0, 0))
    G = 'lodzie'
    rowboat((-10.5, -9.6, 0.0), 0.35)
    rowboat((-10.0, 31.0, 0.0), -0.2, 6.6, 2.5)
    rowboat((-43.0, -16.0, 0.0), 1.2, 6.2, 2.4, oars=False)
    G = 'pomosty'
    lighthouse()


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


def context_scene(coll):
    global G
    G = 'ctx'
    rr = random.Random(7)
    # faceted sea: a jittered grid near the town, a flat plane further out
    b = bmesh.new()
    N, S = 70, 7.0
    grid = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x = -N * S / 2 + i * S + 8
            y = -45 + j * S
            z = 0.0
            grid[i, j] = b.verts.new((x + rr.uniform(-1.2, 1.2) * (0 < i < N), y + rr.uniform(-1.2, 1.2) * (0 < j < N), z))
    for i in range(N):
        for j in range(N):
            b.faces.new([grid[i, j], grid[i + 1, j], grid[i + 1, j + 1]])
            b.faces.new([grid[i, j], grid[i + 1, j + 1], grid[i, j + 1]])
    for (x0, x1, y0, y1) in ((-4000, 4000, -45 + N * S, 6000), (-4000, -N * S / 2 + 8, -60, -45 + N * S),
                             (N * S / 2 + 8, 4000, -60, -45 + N * S)):
        vs = [b.verts.new((x0, y0, 0)), b.verts.new((x1, y0, 0)), b.verts.new((x1, y1, 0)), b.verts.new((x0, y1, 0))]
        b.faces.new(vs)
    me = bpy.data.meshes.new('c_water')
    b.to_mesh(me)
    b.free()
    me.materials.append(water_material())
    ob = bpy.data.objects.new('c_water', me)
    coll.objects.link(ob)
    # the shore: land at deck level behind the quay, a sandy beach running into the water west and east
    boxr('c_grass', -400, 400, -2000, -52, -6, DZ - 0.05)
    boxr('c_sand', -400, 400, -52, -42.1, -6, DZ - 0.1)
    hull('c_sand', [(-400, -42.0, DZ - 0.1), (-60.5, -42.0, DZ - 0.1), (-400, -20.0, -1.0), (-62.0, -40.0, -1.0),
                    (-400, -42.0, -2.0), (-60.5, -42.0, -2.0), (-400, -20.0, -2.0), (-62, -40, -2.0)])
    hull('c_sand', [(66.0, -42.0, DZ - 0.1), (400, -42.0, DZ - 0.1), (68.0, -34.0, -1.0), (400, -10.0, -1.0),
                    (66.0, -42.0, -2.0), (400, -42.0, -2.0), (68.0, -34.0, -2.0), (400, -10.0, -2.0)])
    boxr('c_sand', -62.0, 66.0, -52, -42.05, -6, DZ - 0.08)
    # coast road (Nadmorski Trakt) arriving at the pier root, ruts
    boxr('c_dirt', -5.5, 5.5, -400, -42.0, -6, DZ + 0.02)
    for x in (-2.4, 2.4):
        boxr('c_rut', x - 0.6, x + 0.6, -400, -42.0, -6, DZ + 0.05)
    # cliffs and hills on the land, pines
    for k in range(22):
        side = -1 if k % 2 else 1
        x = side * rr.uniform(30, 260)
        y = rr.uniform(-260, -80)
        h = rr.uniform(10, 34)
        rock('c_grass2' if k % 3 else 'c_rock', (x, y, DZ - 2), (rr.uniform(30, 55), rr.uniform(22, 40), h), 300 + k, 12, flat=0.2)
    for k in range(10):
        rock('c_rock2' if k % 2 else 'c_rock', (rr.choice((-1, 1)) * rr.uniform(70, 140), rr.uniform(-60, -48), DZ),
             (rr.uniform(4, 9), rr.uniform(3, 6), rr.uniform(3, 8)), 820 + k, 10, flat=0.3)
    for k in range(140):
        x = rr.uniform(-260, 260)
        y = rr.uniform(-240, -56)
        if abs(x) < 12 or (abs(x) < 45 and y > -150):
            continue
        sc_ = rr.uniform(1.1, 2.0)
        cyl('c_trunk', (x, y, DZ), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl(('c_pine', 'c_pine2', 'c_pine3')[k % 3], (x, y, DZ + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    # far mountains behind the land (the Meadows' ridge), islands on the sea horizon
    for k in range(12):
        x = -900 + k * 160 + rr.uniform(-30, 30)
        y = -900 + rr.uniform(-80, 60)
        h = rr.uniform(150, 240)
        r = rr.uniform(110, 160)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    for k, (x, y, s) in enumerate(((-420, 900, 1.0), (-160, 1300, 0.7), (260, 1050, 0.9), (620, 1500, 1.3), (-800, 1600, 1.1))):
        rock('c_isle', (x, y, 0), (160 * s, 60 * s, 55 * s), 950 + k, 12, flat=0.05)
    # mist banks over the sea (render only)
    mm = mist_material()
    for k, (y, h, x0, x1) in enumerate(((700, 34, -2400, 2400), (1200, 60, -3000, 3000))):
        me = bpy.data.meshes.new('c_mist%d' % k)
        b = bmesh.new()
        vs = [b.verts.new((x0, y, -1)), b.verts.new((x1, y, -1)), b.verts.new((x1, y, h)), b.verts.new((x0, y, h))]
        b.faces.new(vs)
        b.to_mesh(me)
        b.free()
        me.materials.append(mm)
        o = bpy.data.objects.new('c_mist%d' % k, me)
        coll.objects.link(o)
    # figures for scale: at the captain's board, one on the promenade
    figure(-0.4, -8.8, DZ, math.radians(205))
    figure(-12.0, -36.5, DZ, math.radians(20))


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.25
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(214)), 'XYZ')
    sc.collection.objects.link(sun)
    sun.visible_glossy = False      # no sun/fill glints on the water (they read as white blobs)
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
        ((-12.0, -108.0, 11.0), (7.0, -12.0, 15.5), 26),         # (1) approach down the coast road
        ((-98.0, 52.0, 80.0), (2.0, -12.0, 0.0), 27),            # (2) 3/4 game camera from the sea, west-north-west
        ((-3.4, -17.6, DZ + 5.2), (-5.6, -4.6, DZ + 4.4), 22),    # (3) player eye on pier B at the board
        ((38.0, 44.0, 22.0), (6.0, 12.0, 6.0), 24),               # (4) check: the big ship and the piers
        ((-30.0, 10.0, 18.0), (-52.0, -28.0, 4.0), 24),           # (5) check: slipway and sloop
        ((40.0, 0.0, 30.0), (57.0, -29.0, 14.0), 26),             # (6) check: lighthouse cape
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 6000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    sc = bpy.context.scene
    model = bpy.data.collections.new('port_mgiel')
    sc.collection.children.link(model)
    objs = build_objects('port_', PAL, model)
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
    if RENDER:
        mk.hide_render = True
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        context_scene(ctxc)
        build_objects('ctx_', {**CTX, **PAL}, ctxc)
        render_all()


main()
