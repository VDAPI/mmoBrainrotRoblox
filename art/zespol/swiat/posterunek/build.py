"""Posterunek z wozem v03 (swiat.posterunek): the wagon road's outpost, one set for every region (the merchant post on the
Meadows, the forest settlement, the caravan oasis, the trappers' camp, Port Mgiel). Region-neutral on purpose: grey stone,
dark oak, pale plaster, slate-blue roofs, crimson cloth, and one emblem, the gold wagon wheel.

Separate objects, each at its own point of LAYOUT (the game takes them apart and arranges them: Data/WorldModels
OUTPOST_PIECES; their names and frames are read by tools/kit/world_models.py PIECES):
  posterunek_brama       stone piers and a lit gatehouse over the road (passage 18.4 wide, 15.6 high), the lantern tower
                         with its climbable deck, the palisade on a stone footing, firewood and goods; both faces finished
  posterunek_woz         the covered wagon and two horses on a paved stand, the hitching rail
  posterunek_stajnia     the stable: two stalls with a horse, a hay loft, the wagoner's lit room with its chimney
  posterunek_tablica     the notice board under a slate roof
  posterunek_drogowskaz  the signpost
  posterunek_ognisko     the hearth with benches, the striped canvas shelter, the lamp post at the road

Every foot reaches 1.5 to 2.6 under the piece's zero and every floor lies about 1.3 over it: the game sets a piece on the
lowest ground under it, so on a slope the grass stands up to 1.3 over its zero.

Units: 1 Blender unit = 1 stud, Z up; the road runs along Y, the region's side is -Y. Flat colours (one material each).

    /tmp/bpyenv/bin/python build.py --no-render          -> v03.glb   (what only one land's outposts wear: krainy.py)
    tools/swiat/podglad_posterunku.py                     -> the set as each region's outpost stands, from the player's eye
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
SAMPLES = int(arg('--samples', '32'))
RENDER = '--no-render' not in argv

PAL = {
    # timber / roof (same family as the gorge tower and windmill, rated 100)
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'kora': '#5A4130', 'sloj': '#C9A574',
    'pal': '#77553A', 'pal2': '#664630', 'dach': '#4B5A69', 'dach2': '#394551', 'tynk': '#CBB994', 'okiennica': '#2F4F5C', 'stare': '#7E6A55',
    # stone
    'kamien': '#8E8C88', 'kamien2': '#A39E93', 'kamien3': '#777570', 'k_dark': '#4C4A48', 'bruk': '#6E6A64',
    # wagon
    'plotno': '#DCD0B2', 'plotno2': '#BFAF8C', 'kolo': '#5C3B24', 'czerwien': '#8C3A2A', 'sztandar': '#8E2B28',
    # horses
    'kon1': '#8A5232', 'kon1g': '#2E2019', 'kon2': '#A8A096', 'kon2g': '#3E3832', 'kopyto': '#3A332C',
    'biel': '#ECE6DA', 'skora': '#4A2A1E', 'koc': '#2F4652', 'oko': '#15110E',
    # hay, cloth, paper
    'siano': '#D2B060', 'siano2': '#B8954A', 'worek': '#B9A27A', 'papier': '#E8DEC4', 'papier2': '#D9C9A0',
    'woda': '#3E6F7A',
    'metal': '#2A2A2E', 'zloto': '#C9A050', 'ogien': '#FFB35C', 'okno': '#FFC46E', 'plomien': '#FF7A1F', 'zar': '#FF5A10',
    'popiol': '#3A3533', 'szczelina': '#1A1612',
}
EMIT = {'ogien': 1.6, 'okno': 1.1, 'plomien': 1.2, 'zar': 1.4}
RENDER_EMIT = {'ogien': 5.0, 'okno': 3.0}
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
    T = X() @ M
    b = bm(mat)

    def quads(loops):
        """the band between neighbouring outlines (x, z), closed round"""
        vs = [[b.verts.new(T @ Vector(p)) for p in l] for l in loops]
        for A, B in zip(vs, vs[1:] + vs[:1]):
            for k in range(len(A)):
                if A is not B and (len(A) > 2 or k == 0):
                    b.faces.new((A[k], A[(k + 1) % len(A)], B[(k + 1) % len(A)], B[k]))
    d = depth / 2
    ang = [2 * math.pi * i / n for i in range(n)]
    quads([[(q * r * math.cos(a), y, q * r * math.sin(a)) for a in ang] for q, y in ((0.78, d), (1.0, d), (1.0, -d), (0.78, -d))])      # the rim, one ring
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        ca, sa, w, e = math.cos(a), math.sin(a), 0.07 * r, d * 0.9
        quads([[(q * r * ca - sa * w * s, y, q * r * sa + ca * w * s) for q in (0.1, 0.8)] for s, y in ((-1, -e), (1, -e), (1, e), (-1, e))])
    hp = [(0.2 * r * math.cos(2 * math.pi * i / 8), 0.2 * r * math.sin(2 * math.pi * i / 8)) for i in range(8)]
    prism(mat, hp, depth * 1.3, M)


# ================================================================ v02: masonry, slate roofs, timber framing
def block(m, x0, x1, y0, y1, z0, z1, hide=None):
    """A box without the face nobody sees (`hide`: 'F' -y, 'B' +y, 'L' -x, 'R' +x)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    b = bm(m)
    vs = [b.verts.new(X() @ Vector(p)) for p in v]
    skip = {'F': 2, 'R': 3, 'B': 4, 'L': 5}.get(hide)
    for i, f in enumerate(CUBE_F):
        if i != skip:
            b.faces.new([vs[k] for k in f])


def masonry(x0, x1, y0, y1, z0, z1, seed, h=2.0, w=2.6, faces='FBLR', mats=('kamien', 'kamien', 'kamien2', 'kamien3'), core='k_dark'):
    """A wall of rough blocks round a darker core (the joints): courses `h` high, blocks about `w` long, none of them
    past the box given."""
    rr = random.Random(seed)
    g = 0.07
    boxr(core, x0 + 0.24, x1 - 0.24, y0 + 0.24, y1 - 0.24, z0, z1 - 0.03)
    n = max(1, round((z1 - z0) / h))
    zs = [z0] + [z0 + (z1 - z0) * (k + rr.uniform(-0.13, 0.13)) / n for k in range(1, n)] + [z1]
    for k in range(n):
        for f in faces:
            a, b = (x0, x1) if f in 'FB' else (y0 + 0.62, y1 - 0.62)
            if b - a < 0.8:
                continue
            m = max(1, round((b - a) / w + rr.uniform(-0.3, 0.3)))
            cut = [a] + [a + (b - a) * (i + (0.22 if k % 2 else -0.22) + rr.uniform(-0.12, 0.12)) / m for i in range(1, m)] + [b]
            for p, q in zip(cut, cut[1:]):
                out = rr.uniform(0, 0.13)
                e = [p + (g if p > a else 0), q - (g if q < b else 0)]
                z = (zs[k] + (g if k else 0), zs[k + 1] - (g if k < n - 1 else 0))
                mt = rr.choice(mats)
                if f == 'F':
                    block(mt, e[0], e[1], y0 + out, y0 + 0.6, *z, hide='B')
                elif f == 'B':
                    block(mt, e[0], e[1], y1 - 0.6, y1 - out, *z, hide='F')
                elif f == 'L':
                    block(mt, x0 + out, x0 + 0.6, e[0], e[1], *z, hide='R')
                else:
                    block(mt, x1 - 0.6, x1 - out, e[0], e[1], *z, hide='L')


def slate_roof(x0, x1, ym, hy, z_eave, z_ridge, rows, seed, seg=3.0, ridge=True, sides=(-1, 1)):
    """A gabled roof along X of overlapping slates in two tones, each course of a few lengths; boards on the gables."""
    rr = random.Random(seed)
    rise = z_ridge - z_eave
    L = math.hypot(hy, rise)
    for s in sides:
        up = Vector((0, -s * hy / L, rise / L))
        nr = Vector((0, s * rise / L, hy / L))
        eave = Vector((0, ym + s * hy, z_eave))

        def at(x, d, o):
            v = eave + up * d + nr * o
            return (x, v.y, v.z)
        hull('dach2', [at(x, d, o) for x in (x0, x1) for d in (0, L) for o in (0, 0.3)])
        for k in range(rows):
            d0, d1 = L * k / rows - (0.35 if k == 0 else 0.0), min(L, L * (k + 1) / rows + 0.25)
            n = max(1, round((x1 - x0) / seg))
            cut = [x0 - 0.12] + [x0 + (x1 - x0) * (i + (0.25 if k % 2 else -0.25) + rr.uniform(-0.18, 0.18)) / n for i in range(1, n)] + [x1 + 0.12]
            for p, q in zip(cut, cut[1:]):
                e = rr.uniform(-0.12, 0.1)
                hull('dach' if rr.random() < 0.68 else 'dach2',
                     [at(x, d0 + e, o) for x in (p, q) for o in (0.28, 0.62)] + [at(x, d1, o) for x in (p, q) for o in (0.28, 0.4)])
        for x in (x0 - 0.2, x1 + 0.2):
            beam('belki', at(x, -0.5, 0.2), at(x, L + 0.1, 0.2), 0.34, 0.85)
    if ridge:
        beam('dach2', (x0 - 0.35, ym, z_ridge + 0.42), (x1 + 0.35, ym, z_ridge + 0.42), 0.75)


def window(x, z, w, h, y=0.0, shutters=True):
    """A lit window on a wall whose face looks to -Y at `y`: one mullion, a sill, shutters."""
    block('okno', x - w / 2, x + w / 2, y - 0.12, y + 0.1, z, z + h, hide='B')
    for s in (-1, 1):
        boxr('belki', x + s * (w / 2 + 0.12) - 0.14, x + s * (w / 2 + 0.12) + 0.14, y - 0.3, y + 0.1, z - 0.1, z + h + 0.1)
        if shutters:
            c = x + s * (w / 2 + 0.26 + 0.42)
            boxr('okiennica', c - 0.42, c + 0.42, y - 0.24, y + 0.05, z - 0.05, z + h + 0.05)
    boxr('belki', x - w / 2 - 0.3, x + w / 2 + 0.3, y - 0.34, y + 0.1, z + h, z + h + 0.3)
    boxr('belki', x - w / 2 - 0.45, x + w / 2 + 0.45, y - 0.5, y + 0.1, z - 0.32, z)
    boxr('belki', x - 0.07, x + 0.07, y - 0.2, y, z, z + h)


def banner(x, y, z, w, h, face=-1):
    """A long swallow-tailed banner on a rod with the gold wheel (flat on a wall that looks to `face` * Y)."""
    M = mtx((x, y + face * 0.2, 0))
    prism('sztandar', [(-w / 2, z), (w / 2, z), (w / 2, z - h), (0, z - h + w * 0.45), (-w / 2, z - h)], 0.12, M)
    for zz in (z - 0.35, ):
        boxr('zloto', x - w / 2 - 0.02, x + w / 2 + 0.02, y + face * 0.2 - 0.1, y + face * 0.2 + 0.1, zz - 0.14, zz + 0.14)
    beam('belki', (x - w / 2 - 0.35, y + face * 0.25, z + 0.05), (x + w / 2 + 0.35, y + face * 0.25, z + 0.05), 0.26)
    wheel_emblem((x, y + face * 0.3, z - h * 0.42), w * 0.36, (0, 0, 0), depth=0.14, n=8)


def hung_lantern(x, y, z, face, reach=1.7, size=1.15, rng=20):
    """A lantern on an iron bracket out of a wall that looks to `face` * Y; z: the bracket."""
    beam('metal', (x, y, z), (x, y + face * reach, z), 0.2)
    beam('metal', (x, y, z - 1.3), (x, y + face * reach * 0.7, z), 0.16)
    beam('metal', (x, y + face * (reach - 0.15), z), (x, y + face * (reach - 0.15), z - 0.5), 0.1)
    lantern((x, y + face * (reach - 0.15), z - 0.5 - 1.05 * size), size, 300, rng)


# ================================================================ GATE: stone piers, the lit gatehouse over the road, the lantern tower
PASS = 9.2           # inner face of the piers (18.4 clear)
OUT = 14.4           # their outer face
SOFFIT = 15.6        # under the lintel (the ground lies up to 1.7 over the piece's foot: 14 stay free everywhere)
FLOOR = 17.4         # the gatehouse's and the tower deck's floor
LADDER = -13.95      # the ladder's middle: beside the tower's lit slit and its shield
TX, TY, TH = -17.4, 3.4, 4.5   # the tower's middle and half width


def palisade_log(x, y, z0, h, rr, r=0.92):
    lx, ly = rr.uniform(-0.25, 0.25), rr.uniform(-0.15, 0.15)
    mat = rr.choice(('pal', 'pal', 'pal2', 'drewno'))
    n = 6
    a0 = rr.uniform(0, 1)
    ring = [(math.cos(a0 + 2 * math.pi * i / n) * r, math.sin(a0 + 2 * math.pi * i / n) * r) for i in range(n)]
    hull(mat, [(x + c, y + s, z0) for c, s in ring] + [(x + lx + c * 0.94, y + ly + s * 0.94, h) for c, s in ring])
    hull('sloj', [(x + lx + c * 0.94, y + ly + s * 0.94, h) for c, s in ring] + [(x + lx, y + ly, h + rr.uniform(1.3, 2.0))])


def wing(side, rr):
    """A run of the palisade: logs on a field-stone footing, straight to 28.5, then bent towards the approach."""
    def bend(ax):
        return -max(0.0, ax - 28.5) * 0.88
    masonry(min(side * OUT, side * 28.6), max(side * OUT, side * 28.6), -0.7, 2.3, -2.6, 3.3, 40 + side, h=1.9, w=2.5, faces='FB')
    with local((side * 28.4, 0.8, 0), math.atan2(-0.88, side)):
        masonry(0.0, 8.6, -1.45, 1.45, -2.6, 3.1, 50 + side, h=1.9, w=2.5, faces='FB' + 'R')
    # the stone that closes the footing where it bends
    with local((side * 28.6, 0.7, 0), math.atan2(-0.44, side)):
        boxr('kamien3', -1.0, 1.0, -1.62, 1.62, -2.6, 3.5)
    x = OUT + 0.7
    k = 0
    while x < 34.4:
        h = 11.6 + (1.5 if k % 5 == 2 else 0) + rr.uniform(-0.5, 0.5) - max(0.0, x - 27) * 0.12
        palisade_log(side * x, 0.8 + bend(x), 2.9, h, rr)
        x += 1.55 if x < 28 else 1.2
        k += 1
    for z in (5.4, 9.4):   # rails on the pass's side, and their posts leaning on the footing
        beam('belki', (side * OUT, 1.85, z), (side * 28.8, 1.85, z), 0.5, 0.45)
        beam('belki', (side * 28.7, 1.8, z), (side * 34.9, 1.8 + bend(34.9), z), 0.5, 0.45)
    for xx in (23.0, 28.6):
        beam('drewno', (side * xx, 1.9, 9.8), (side * xx, 5.2, -1.4), 0.6)
        beam('drewno', (side * xx, 1.9, 4.6), (side * xx, 4.3, 1.6), 0.4)
    # the end: a stone pillar with a lamp on it
    with local((side * 34.9, 0.8 + bend(34.9), 0), math.atan2(-0.88, side)):
        masonry(-1.15, 1.15, -1.15, 1.15, -2.6, 9.6, 60 + side, h=2.0, w=2.0)
        boxr('kamien2', -1.45, 1.45, -1.45, 1.45, 9.6, 10.2)
        lantern((0, 0, 11.6), 1.5, 260, 18)


def gate():
    global G
    G = 'brama'
    rr = random.Random(11)
    for side in (-1, 1):
        wing(side, rr)
        lo, hi = sorted((side * PASS, side * OUT))
        # --- the piers: a battered foot, rough blocks, a corbel under the timber
        masonry(lo, hi, -3.1, 3.1, -2.6, SOFFIT - 0.7, 20 + side, h=2.05, w=2.7, faces='FBR' if side < 0 else 'FBLR')
        blo, bhi = sorted((side * (PASS + 0.1), side * (OUT + 0.5)))
        for f in (-1, 1):
            y0, y1 = sorted((f * 2.9, f * 3.7))
            hull('kamien3', [(x, f * 2.8, z) for x in (blo, bhi) for z in (-2.6, 3.1)] + [(x, f * 3.75, -2.6) for x in (blo, bhi)]
                 + [(x, f * 3.55, 2.4) for x in (blo, bhi)])
        boxr('kamien2', lo - (0.35 if side < 0 else 0), hi + (0.35 if side > 0 else 0), -3.45, 3.45, SOFFIT - 0.7, SOFFIT)
        for f in (-1, 1):
            banner(side * 12.55, f * 3.15, 13.9, 2.5, 7.6, f)
            hung_lantern(side * 10.2, f * 3.0, 12.6, f)
        # knees under the lintel, clear of the passage (16 x 14)
        for y in (-2.3, 2.3):
            beam('drewno', (side * (PASS + 0.1), y, 13.4), (side * 6.2, y, SOFFIT + 0.3), 0.75)
        # --- the leaves, open against the piers
        with local((side * (PASS - 0.05), 1.0, 0), math.radians(90)):
            s = side
            for i in range(6):
                x = 0.15 + i * 1.5
                boxr('deski' if i % 2 else 'drewno', x, x + 1.44, min(0, s * 0.42), max(0, s * 0.42), 1.9, 14.6 - (0.5 if i % 2 else 0.0))
            y0, y1 = sorted((s * 0.42, s * 0.8))
            for z in (3.2, 8.0, 12.4):
                boxr('belki', 0.1, 9.1, y0, y1, z, z + 0.85)
            beam('belki', (0.9, s * 0.6, 4.2), (8.4, s * 0.6, 12.0), 0.36, 0.7)
            for z in (3.4, 12.6):
                boxr('metal', -0.1, 9.0, y1 - 0.05 if s > 0 else y0 - 0.08, y1 + 0.08 if s > 0 else y0 + 0.05, z, z + 0.42)
    # --- the lintel, the jetty's joists
    for y in (-2.9, -0.9, 0.9, 2.9):
        boxr('belki', -OUT + 0.3, OUT - 0.3, y - 0.5, y + 0.5, SOFFIT, SOFFIT + 1.0)
    for i in range(12):
        x = -13.2 + i * 2.4
        boxr('drewno', x - 0.32, x + 0.32, -4.5, 4.5, SOFFIT + 1.0, SOFFIT + 1.55)
    boxr('deski', -OUT + 0.4, OUT + 0.1, -4.4, 4.4, SOFFIT + 1.5, FLOOR)
    boxr('belki', -OUT + 0.5, OUT - 0.5, -3.2, 3.2, SOFFIT + 0.9, SOFFIT + 1.56)      # (no daylight between the joists)
    # --- the gatehouse: a plastered, timber-framed room over the road, lit on both sides
    X0, X1, WY, TOP = -12.3, OUT - 0.4, 3.9, 24.2
    boxr('tynk', X0, X1, -WY, WY, FLOOR, TOP)
    for f in (-1, 1):
        with local((0, 0, 0), 0 if f < 0 else math.pi):
            a, b = (X0, X1) if f < 0 else (-X1, -X0)
            y = -WY
            boxr('belki', a - 0.2, b + 0.2, y - 0.3, y + 0.2, FLOOR, FLOOR + 0.75)
            boxr('belki', a - 0.2, b + 0.2, y - 0.3, y + 0.2, TOP - 0.8, TOP)
            posts = [a + 0.2, -8.6, -4.6, 4.6, 8.6, b - 0.2]
            for x in posts:
                boxr('belki', x - 0.4, x + 0.4, y - 0.32, y + 0.2, FLOOR + 0.7, TOP - 0.7)
            for x, xx in ((posts[0], posts[1]), (posts[5], posts[4])):
                beam('belki', (x, y - 0.05, FLOOR + 0.8), (xx, y - 0.05, TOP - 0.9), 0.4, 0.6)
            for x in (-6.6, 6.6):
                window(x, 19.6, 1.7, 2.7, y, shutters=True)
            # the wheel of the wagon road on its great shield over the middle of the road
            cyl('belki', (0, y - 0.1, 21.4), 3.75, 0.45, 12, rot=(math.pi / 2, 0, 0))
            cyl('sztandar', (0, y - 0.4, 21.4), 3.3, 0.3, 12, rot=(math.pi / 2, 0, 0))
            wheel_emblem((0, y - 0.8, 21.4), 2.8, (0, 0, 0), depth=0.35, n=12)
            # its own gable over the shield
            with local((0, y + 1.8, 0), math.pi / 2):
                slate_roof(-3.6, 1.4, 0, 5.2, TOP - 0.4, 31.3, 6, 70 + f, seg=2.6)
            prism('tynk', [(-4.2, TOP - 0.1), (4.2, TOP - 0.1), (0, 30.2)], 0.5, mtx((0, y + 0.05, 0)))
            beam('belki', (0, y - 0.25, TOP + 1.2), (0, y - 0.25, 30.0), 0.5)
            for s in (-1, 1):
                beam('belki', (s * 3.3, y - 0.25, TOP + 0.2), (s * 0.3, y - 0.25, TOP + 3.3), 0.4)
            hung = 0.0
    for x, s in ((X1, 1), (X0, -1)):   # the gable ends
        prism('tynk', [(-WY, TOP), (WY, TOP), (0, 31.4)], 0.4, mtx((x - s * 0.2, 0, 0), (0, 0, math.pi / 2)))
        for y in (-WY + 0.1, WY - 0.1):
            boxr('belki', x - 0.35, x + 0.35, y - 0.35, y + 0.35, FLOOR, TOP)
        boxr('belki', x - 0.25, x + 0.25, -WY, WY, TOP - 0.5, TOP + 0.3)
        beam('belki', (x + s * 0.05, 0, TOP), (x + s * 0.05, 0, 31.0), 0.5)
    with local((X1, 0, 0), math.pi / 2):
        window(0, 19.6, 1.8, 2.7, 0.0)
    slate_roof(X0 - 0.5, X1 + 1.1, 0, 5.4, TOP - 0.7, 32.2, 8, 71, seg=3.4)
    # the door from the tower's deck
    boxr('deski', X0 - 0.2, X0 + 0.1, 1.0, 3.2, FLOOR, FLOOR + 5.0)
    # --- the lantern tower
    masonry(TX - TH, TX + TH, TY - TH, TY + TH, -2.6, FLOOR - 1.6, 30, h=2.1, w=2.9)
    for z, o in ((FLOOR - 1.6, 0.35), ):
        boxr('kamien2', TX - TH - o, TX + TH + o, TY - TH - o, TY + TH + o, z, z + 0.6)
    boxr('belki', TX - TH - 0.9, TX + TH + 0.2, TY - TH - 0.9, TY + TH + 0.9, FLOOR - 1.0, FLOOR - 0.45)
    boxr('deski', TX - TH - 0.8, TX + TH + 0.2, TY - TH - 0.8, TY + TH + 0.8, FLOOR - 0.45, FLOOR)
    # narrow lights in the stone (one slit each side)
    boxr('okno', TX - 0.35, TX + 0.35, TY - TH - 0.02, TY - TH + 0.5, 8.6, 11.0)
    boxr('kamien2', TX - 0.9, TX + 0.9, TY - TH - 0.2, TY - TH + 0.4, 11.0, 11.7)
    boxr('okno', TX - 0.35, TX + 0.35, TY + TH - 0.5, TY + TH + 0.02, 8.6, 11.0)
    boxr('kamien2', TX - 0.9, TX + 0.9, TY + TH - 0.4, TY + TH + 0.2, 11.0, 11.7)
    E = TH + 0.55
    for dx in (-1, 1):
        for dy in (-1, 1):
            if dx > 0 and dy < 0:
                continue      # (stands in the gatehouse)
            boxr('drewno', TX + dx * E - 0.45, TX + dx * E + 0.45, TY + dy * E - 0.45, TY + dy * E + 0.45, FLOOR, 25.8)
    boxr('drewno', -12.8, -12.2, TY - E - 0.45, TY - E + 0.45, FLOOR, 25.8)
    for i in range(7):   # the breastwork: planks with a rail, on the three free sides; open where the ladder comes up
        x = TX - E + 1.0 + i * (2 * E - 2.0) / 6
        for y in (TY - E, TY + E):
            if i < 5 or y < TY:
                boxr('deski' if i % 2 else 'drewno', x - 0.69, x + 0.69, y - 0.18, y + 0.18, FLOOR, FLOOR + 2.55)
        y = TY - E + 1.0 + i * (2 * E - 2.0) / 6
        boxr('drewno' if i % 2 else 'deski', TX - E - 0.18, TX - E + 0.18, y - 0.69, y + 0.69, FLOOR, FLOOR + 2.55)
    boxr('drewno', TX + 1.95, TX + 2.35, TY + E - 0.25, TY + E + 0.25, FLOOR, FLOOR + 3.3)
    for y in (TY - E, TY + E):
        boxr('belki', TX - E - 0.5, TX + E if y < TY else TX + 2.1, y - 0.35, y + 0.35, FLOOR + 2.55, FLOOR + 3.0)
        boxr('belki', TX - E - 0.5, TX + E + 0.4, y - 0.4, y + 0.4, 24.6, 25.4)
        for s in (-1, 1):
            beam('belki', (TX + s * (E - 0.2), y, 22.9), (TX + s * (E - 2.4), y, 25.2), 0.45)
    boxr('belki', TX - E - 0.35, TX - E + 0.35, TY - E, TY + E, FLOOR + 2.55, FLOOR + 3.0)
    boxr('belki', TX - E - 0.4, TX - E + 0.4, TY - E, TY + E, 24.6, 25.4)
    boxr('belki', TX + E - 0.4, TX + E + 0.4, TY + 0.6, TY + E, 24.6, 25.4)
    for s in (-1, 1):
        beam('belki', (TX - E, TY + s * (E - 0.2), 22.9), (TX - E, TY + s * (E - 2.4), 25.2), 0.45)
    for f in (-1, 1):    # the shield on the breastwork, and a banner under the deck
        prism('belki', [(-1.7, 1.7), (1.7, 1.7), (1.7, -0.5), (0, -2.0), (-1.7, -0.5)], 0.3, mtx((TX, TY + f * (E + 0.3), FLOOR + 1.9)))
        wheel_emblem((TX, TY + f * (E + 0.5), FLOOR + 2.1), 1.15, (0, 0, 0), depth=0.2, n=8)
    hung_lantern(TX, TY, 25.6, -1, reach=0.4, size=1.2, rng=22)
    # the roof: steep, flared at the eaves, and on it the road's great lantern
    sec = [(6.5, 25.0), (4.4, 28.2), (3.0, 31.6), (2.1, 35.2)]
    for (r0, z0), (r1, z1) in zip(sec, sec[1:]):
        hull('dach2', [(TX + sx * r, TY + sy * r, z) for r, z in ((r0, z0 - 0.08), (r1, z1)) for sx in (-1, 1) for sy in (-1, 1)])
        for k in range(3):
            t0, t1 = k / 3, (k + 1) / 3 + 0.06
            e0, e1 = r0 + (r1 - r0) * t0 + 0.42, r0 + (r1 - r0) * t1 + 0.16
            hull('dach' if (k + int(z0)) % 3 else 'dach2', [(TX + sx * e, TY + sy * e, z) for e, z in (
                (e0, z0 + (z1 - z0) * t0), (e0 - 0.05, z0 + (z1 - z0) * t0 + 0.32), (e1, z0 + (z1 - z0) * min(t1, 1))) for sx in (-1, 1) for sy in (-1, 1)])
    zc = 35.2
    boxr('belki', TX - 2.4, TX + 2.4, TY - 2.4, TY + 2.4, zc, zc + 0.5)
    boxr('ogien', TX - 1.35, TX + 1.35, TY - 1.35, TY + 1.35, zc + 0.5, zc + 4.1)
    LIGHTS.append((tuple(P((TX, TY, zc + 2.4))), 900, 40, G))
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxr('metal', TX + sx * 1.6 - 0.24, TX + sx * 1.6 + 0.24, TY + sy * 1.6 - 0.24, TY + sy * 1.6 + 0.24, zc + 0.4, zc + 4.3)
    for s in (-1, 1):
        boxr('metal', TX - 1.6, TX + 1.6, TY + s * 1.6 - 0.1, TY + s * 1.6 + 0.1, zc + 2.9, zc + 3.15)
        boxr('metal', TX + s * 1.6 - 0.1, TX + s * 1.6 + 0.1, TY - 1.6, TY + 1.6, zc + 2.9, zc + 3.15)
    hull('dach', [(TX + sx * 2.7, TY + sy * 2.7, z) for sx in (-1, 1) for sy in (-1, 1) for z in (zc + 4.2, zc + 4.5)] + [(TX, TY, zc + 7.6)])
    beam('metal', (TX, TY, zc + 7.2), (TX, TY, zc + 11.4), 0.2)
    prism('sztandar', [(0, 0), (4.0, -0.7), (3.0, -1.1), (4.0, -1.7), (0, -2.0)], 0.14, mtx((TX, TY, zc + 11.2)))
    # the ladder up to the deck, on the pass's side
    lx, ly = LADDER, TY + TH
    for dx in (-0.8, 0.8):
        beam('drewno', (lx + dx, ly + 1.75, -1.0), (lx + dx, ly + 1.0, FLOOR + 3.8), 0.3)
    for k in range(13):
        z = 0.9 + k * 1.45
        beam('belki', (lx - 0.9, ly + 1.72 - 0.75 * (z + 1) / 22.0, z), (lx + 0.9, ly + 1.72 - 0.75 * (z + 1) / 22.0, z), 0.24)
    # --- the pass's side, the first a traveller sees: the road's banners on the palisade, goods waiting for the wagon by the
    # right wing, a bench under the tower's banner
    for side in (-1, 1):
        beam('belki', (side * 24.6, 1.6, 10.9), (side * 24.6, 3.0, 10.9), 0.3)
        banner(side * 24.6, 2.75, 10.9, 2.7, 6.6, 1)
    boxr('drewno', 15.6, 21.4, 3.9, 6.5, -1.6, 1.35)
    for i in range(4):
        boxr('deski' if i % 2 else 'stare', 15.5 + i * 1.5, 16.94 + i * 1.5, 3.8, 6.6, 1.35, 1.58)
    crate((17.0, 5.2, 1.58), 1.15, 0.1)
    crate((17.1, 5.1, 3.65), 0.8, 0.6)
    barrel((19.2, 5.2, 1.58), 0.9)
    sack((20.7, 5.3, 1.58), 0.4, 1.05)
    with local((-23.7, 4.6, 0), math.pi):
        bench((0, 0, 0), 0.0, 2.3)
    # --- the plaza's side: a lean-to of firewood along the right wing, a loading board with the road's goods by the pier
    for x in (18.4, 28.0):
        boxr('drewno', x - 0.3, x + 0.3, -4.0, -3.4, -2.0, 6.6)
    beam('belki', (18.0, -3.7, 6.7), (28.4, -3.7, 6.7), 0.5)
    slate_roof(17.8, 28.6, 0.0, 4.5, 6.6, 9.1, 3, 77, seg=2.7, ridge=False, sides=(-1,))
    boxr('belki', 18.2, 28.2, -3.5, -0.7, -1.6, 2.3)
    for row in range(4):
        for k in range(10 - row):
            xx = 18.9 + k * 0.93 + row * 0.46
            log('kora', (xx, -0.8, 2.75 + row * 0.8), (xx, -3.35 - 0.12 * ((k * 7 + row) % 3), 2.75 + row * 0.8), 0.43, 5, end=None)
            hull('sloj', [(xx + 0.36 * math.cos(1.2566 * i), -3.37 - 0.12 * ((k * 7 + row) % 3) - e, 2.75 + row * 0.8 + 0.36 * math.sin(1.2566 * i)) for i in range(5) for e in (0, 0.06)])
    boxr('drewno', 14.0, 17.7, -7.0, -3.2, -1.6, 2.0)
    for i in range(4):
        boxr('deski', 13.95 + i * 0.95, 14.82 + i * 0.95, -7.1, -3.1, 2.0, 2.2)
    crate((15.1, -4.4, 2.2), 1.1, 0.12)
    crate((14.95, -4.5, 4.18), 0.85, 0.5)
    barrel((16.9, -4.3, 2.2), 0.85)
    sack((15.0, -6.3, 2.2), 0.3)
    sack((16.5, -6.2, 2.2), -0.5)
    # barrels and a sack on a board by the tower's foot
    boxr('drewno', -21.6, -16.0, -3.6, -1.6, -1.6, 1.35)
    boxr('deski', -21.7, -15.9, -3.7, -1.5, 1.35, 1.6)
    barrel((-20.7, -2.6, 1.6), 0.9)
    barrel((-18.8, -2.5, 1.6), 0.8)
    sack((-17.1, -2.6, 1.6), 0.2, 1.05)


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


def horse(c, rz, coat, mane, blaze=True, look=0.0, team=False):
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
        hull(mane, [(sx * 0.2, y, z) for sx in (-1, 1) for y, z in ((2.1, 4.35), (2.35, 4.6), (2.8, 4.2), (2.45, 3.6))])
        hull(mane, [(sx * w, y, z) for sx in (-1, 1) for w, y, z in ((0.2, 2.3, 4.3), (0.2, 2.8, 4.25), (0.36, 2.65, 2.7), (0.34, 3.1, 2.8), (0.22, 2.75, 1.45), (0.2, 3.0, 1.4))])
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
        # (its outline runs 0.13 outside the barrel all the way from the back down to under the flank)
        hull('koc', [(sx * x, y, z) for sx in (-1, 1) for x, z in ((1.1, 3.08), (1.13, 3.7), (1.01, 4.25), (0.7, 4.66), (0.25, 4.87)) for y in (-0.95, 0.65)])
        for sx in (-1, 1):
            boxr('zloto', sx * 1.12 - 0.06, sx * 1.12 + 0.06, -0.98, 0.68, 3.02, 3.2)
            # traces (straps) from collar back toward the wagon
            if team:      # (made fast to the swingletree before the wagon)
                q = [(0.95, -1.75, 4.0), (1.17, -1.0, 3.9), (1.17, 0.7, 3.66), (1.08, 1.9, 3.5), (0.72, 3.85, 2.98)]      # (over the blanket)
                for a, b in zip(q, q[1:]):
                    beam('skora', (sx * a[0], a[1] - 0.03, a[2]), (sx * b[0], b[1] + 0.03, b[2]), 0.09, 0.22)
        # belly band
        hull('skora', [(sx * 1.02, y, 3.3) for sx in (-1, 1) for y in (-0.5, -0.25)] + [(0, y, 2.55) for y in (-0.5, -0.25)])


STAND = 1.2   # the top of the wagon's paving; Data/WorldModels sets the piece so deep that the ground is just under it


def slope(m, a, b, c, d, low=-1.8):
    """A paving stone on a slope: its top a, b (the upper edge), c, d (the lower one), its foot at `low`."""
    hull(m, [a, b, c, d] + [(p[0], p[1], low) for p in (a, b, c, d)])


def wagon():
    global G
    G = 'woz'
    # worn paving level with the ground, no kerb: flags of three stones across, round them stones that slope away into the
    # grass, long ones at both ends for the wagon to roll off
    rr = random.Random(81)
    S = STAND
    boxr('bruk', -4.05, 4.05, -18.3, 5.8, -1.6, S - 0.09)
    stones = ('kamien3', 'kamien3', 'bruk', 'kamien', 'k_dark')
    ys = [-18.4 + 24.3 * i / 9 for i in range(10)]
    for i in range(9):
        cuts = [-4.15, -1.5 + rr.uniform(-0.45, 0.45), 1.45 + rr.uniform(-0.45, 0.45), 4.15]
        for x0, x1 in zip(cuts, cuts[1:]):
            m = rr.choice(stones)
            if m != 'bruk':
                block(m, x0 + 0.05, x1 - 0.05, ys[i] + 0.05, ys[i + 1] - 0.05, S - 0.3, S - rr.uniform(0.0, 0.05))
    for side in (-1, 1):
        n = 7
        yy = [-18.4 + 24.3 * i / n for i in range(n + 1)]
        for i in range(n):
            out = 6.5 + rr.uniform(-0.45, 0.4)
            m = rr.choice(('kamien3', 'kamien', 'kamien3', 'bruk'))
            slope(m, (side * 4.1, yy[i] + 0.05, S - 0.05), (side * 4.1, yy[i + 1] - 0.05, S - 0.05),
                  (side * out, yy[i + 1] - 0.15, S - 1.5), (side * out, yy[i] + 0.15, S - 1.5))
    for y0, y1 in ((-18.35, -21.3), (5.85, 10.2)):
        xs = [-4.15, -1.4, 1.5, 4.15]
        for k in range(3):
            e = y1 + rr.uniform(-0.4, 0.4)
            slope(rr.choice(('kamien3', 'kamien')), (xs[k] + 0.05, y0, S - 0.05), (xs[k + 1] - 0.05, y0, S - 0.05),
                  (xs[k + 1] * 0.94 - 0.05, e, S - 1.5), (xs[k] * 0.94 + 0.05, e, S - 1.5))
        s = 1 if y1 > y0 else -1
        for side in (-1, 1):    # the corners
            hull('kamien3', [(side * 4.1, y0, z) for z in (S - 0.06, -1.8)] + [(side * 6.2, y0, z) for z in (S - 1.5, -1.8)]
                 + [(side * 3.95, y1 - s * 0.6, z) for z in (S - 1.5, -1.8)] + [(side * 5.6, y0 + s * 1.6, z) for z in (S - 1.5, -1.8)])
    with local((0, 0, STAND)):
        wagon_and_team()


def wagon_and_team():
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
    beam('belki', (-3.3, -1.3, 5.0), (-2.8, -1.3, 5.0), 0.16)
    for rad, xx in ((0.62, -3.1), (0.5, -3.22)):      # a coil of rope on its peg
        q = [(xx, -1.3 + rad * 0.85 * math.sin(2 * math.pi * i / 9), 4.42 + rad * math.cos(2 * math.pi * i / 9)) for i in range(9)]
        for a, b in zip(q, q[1:] + q[:1]):
            beam('worek', a, b, 0.17)
    # tongue (pole) to the horses, doubletree, yoke
    beam('belki', (0, -5.2, 2.7), (0, -14.9, 3.3), 0.42)
    boxr('belki', -2.4, 2.4, -7.7, -7.3, 2.8, 3.1)
    for sx in (-1, 1):
        beam('drewno', (sx * 0.45, -7.5, 2.95), (sx * 2.15, -7.5, 2.95), 0.25)
    boxr('belki', -2.0, 2.0, -14.75, -14.4, 3.05, 3.4)
    # horses: bay on the left, grey on the right
    horse((-1.3, -11.3, 0), 0.0, 'kon1', 'kon1g', blaze=True, look=0.18, team=True)
    horse((1.3, -11.3, 0), 0.0, 'kon2', 'kon2g', blaze=False, look=-0.12, team=True)
    # a hitching post at either side (the way ahead stays open), the lead ropes from the halters to their rings
    for sx in (-1, 1):
        log('drewno', (sx * 3.55, -15.2, -0.6), (sx * 3.55, -15.2, 3.9), 0.36, 6)
        cyl('metal', (sx * 3.55, -15.2, 3.05), 0.42, 0.3, 6)
        hull('sloj', [(sx * 3.55 + 0.36 * math.cos(1.047 * i), -15.2 + 0.36 * math.sin(1.047 * i), 3.9) for i in range(6)] + [(sx * 3.55, -15.2, 4.35)])
        head = (sx * 1.3 + (0.33 if sx < 0 else -0.2) + sx * 0.38, -14.85, 5.25)
        mid = (sx * 2.7, -15.1, 3.35)
        beam('worek', head, mid, 0.09)
        beam('worek', mid, (sx * 3.3, -15.2, 3.2), 0.09)
    # water bucket for the horses
    cyl('drewno', (-2.9, -17.1, 0), 0.6, 0.85, 8, 0.7)
    cyl('woda', (-2.9, -17.1, 0.7), 0.6, 0.06, 8)
    cyl('metal', (-2.9, -17.1, 0.45), 0.66, 0.12, 8)


# ================================================================ STABLE
def stable():
    """The stable, built with its lit room on the right and then mirrored: in the game the room's gable looks to the wagon
    and the road's far end, the stalls stand by the gate."""
    global G, BM
    G = 'stajnia'
    keep, BM, frame, n = BM, {}, X(), len(LIGHTS)
    XF.append(Matrix.Identity(4))
    stable_parts()
    XF.pop()
    made, BM = BM, keep
    M = frame @ Matrix.Scale(-1, 4, Vector((1, 0, 0)))
    for k, b in made.items():
        b.transform(M)
        bmesh.ops.reverse_faces(b, faces=b.faces)
        merge(b, k)
    LIGHTS[n:] = [(tuple(M @ Vector(p)), *rest) for p, *rest in LIGHTS[n:]]


def stable_parts():
    """Open front at local -Y: two stalls (a horse in one) under a hay loft, and the wagoner's lit room."""
    W, D, F, E = 7.2, 4.6, 1.35, 9.8      # half width, half depth, the floor, the wall plate
    B = -W / 3 + 0.0
    R = 2.3                                # the room's wall
    masonry(-W - 0.5, W + 0.5, -D - 0.5, D + 0.5, -2.4, F, 90, h=1.9, w=2.6)
    boxr('deski', -W, W, -D - 0.2, D, F - 0.02, F + 0.12)
    hull('kamien2', [(x, y, z) for x in (-6.6, 1.9) for (y, z) in ((-D - 0.5, F - 0.35), (-D - 0.5, -1.8), (-D - 2.1, -1.8), (-D - 2.0, 0.55))])   # the ramp for hoofs
    # posts, plates, knees
    for x in (-W, B, R, W):
        boxr('drewno', x - 0.42, x + 0.42, -D - 0.42, -D + 0.42, F, E)
        boxr('drewno', x - 0.4, x + 0.4, D - 0.4, D + 0.4, F, E)
    for x, s in ((-W, 1), (B, -1), (B, 1), (R, -1)):
        beam('belki', (x, -D, E - 2.0), (x + s * 1.7, -D, E - 0.1), 0.45)
    boxr('belki', -W - 0.7, W + 0.7, -D - 0.5, -D + 0.5, E - 0.3, E + 0.5)
    boxr('belki', -W - 0.7, W + 0.7, D - 0.5, D + 0.5, E - 0.3, E + 0.5)
    # walls: planks round the stalls, plaster on the room
    for k in range(5):
        z = F + 0.1 + k * 1.68
        m = 'deski' if k % 2 else 'stare'
        boxr(m, -W + 0.3, R, D - 0.2, D + 0.16, z, z + 1.72 - 0.04 * (k % 2))
        boxr(m, -W - 0.16, -W + 0.2, -D + 0.4, D - 0.3, z, z + 1.72 - 0.04 * (k % 2))
    boxr('tynk', R, W, -D + 0.05, D - 0.05, F, E)
    for x in (R + 0.1, W - 0.1):
        boxr('belki', x - 0.3, x + 0.3, -D - 0.2, -D + 0.2, F, E)
    boxr('belki', R, W + 0.1, -D - 0.22, -D + 0.2, F, F + 0.5)
    # the room's door and window to the plaza, a window in the gable, a beam round it
    boxr('okiennica', 2.95, 4.75, -D - 0.16, -D + 0.1, F + 0.1, F + 5.6)
    for x in (2.8, 4.9):
        boxr('belki', x - 0.17, x + 0.17, -D - 0.3, -D + 0.1, F, F + 5.8)
    boxr('belki', 2.6, 5.1, -D - 0.34, -D + 0.1, F + 5.6, F + 6.0)
    boxr('metal', 4.35, 4.5, -D - 0.35, -D - 0.1, F + 2.5, F + 3.0)
    window(6.05, F + 2.9, 1.1, 2.1, -D + 0.05, shutters=False)
    with local((W, 0, 0), math.pi / 2):
        window(-1.4, F + 2.8, 1.8, 2.4, 0.0)
        boxr('belki', -D, D, -0.28, 0.2, F, F + 0.5)
        beam('belki', (4.3, -0.05, F + 0.4), (1.8, -0.05, E - 0.2), 0.4, 0.55)
        for x in (-4.4, 1.6, 4.4):
            boxr('belki', x - 0.3, x + 0.3, -0.25, 0.2, F, E)
    # the stalls: a divider, mangers with hay, straw
    for k in range(3):
        boxr('deski', B - 0.13, B + 0.13, -D + 0.5, D - 0.3, F + 0.2 + k * 1.15, F + 1.2 + k * 1.15)
    beam('belki', (B, -D, F + 3.8), (B, D - 0.3, F + 3.8), 0.4)
    for x in ((-W + B) / 2, (B + R) / 2):
        boxr('belki', x - 1.7, x + 1.7, D - 1.5, D - 0.3, F + 1.5, F + 2.8)
        ell('siano', (x, D - 0.95, F + 2.8), (1.6, 0.6, 0.6), 6, 3)
        ell('siano2', (x, 0.2, F + 0.12), (1.8, 2.6, 0.3), 7, 3)
    with local((-4.75, 0.55, F + 0.12), 0.05):
        horse((0, 0, 0), 0.0, 'kon1', 'kon1g', blaze=True, look=0.3)
    # the loft, brimming with hay under the open gable
    boxr('deski', -W + 0.2, R, -D + 0.4, D - 0.3, E - 0.15, E + 0.2)
    slate_roof(-W - 1.5, W + 1.5, 0, 6.6, E - 0.5, 18.2, 7, 91, seg=3.2)
    for x, s in ((-W, -1), (W, 1)):
        prism('tynk' if s > 0 else 'stare', [(-5.4, E + 0.4), (5.4, E + 0.4), (0, 17.2)], 0.36, mtx((x, 0, 0), (0, 0, math.pi / 2)))
        beam('belki', (x + s * 0.12, 0, E + 0.4), (x + s * 0.12, 0, 17.0), 0.5)
        for d in (-1, 1):
            beam('belki', (x + s * 0.12, d * 3.6, E + 0.6), (x + s * 0.12, d * 0.4, E + 4.0), 0.42)
    for x in (-W, W):      # the wall plates across the ends, from the wall up into the gable
        boxr('belki', x - 0.36, x + 0.36, -D - 0.45, D + 0.45, E - 0.35, E + 0.62)
    # the loft's door over the stalls: a gable of its own out over the eaves, hay hanging from it
    Y = -D - 2.15
    with local((B, Y, 0), math.pi / 2):
        slate_roof(-0.7, 5.6, 0, 2.9, E + 3.0, E + 6.8, 4, 92, seg=2.4)
    hull('stare', [(B + x, y, z) for x in (-2.2, 2.2) for y, z in ((Y, E - 0.6), (Y, E + 3.6), (Y + 4.6, E + 3.6), (Y + 2.0, E - 0.6))]
         + [(B, Y, E + 6.4), (B, Y + 6.0, E + 6.4)])
    boxr('szczelina', B - 1.2, B + 1.2, Y - 0.14, Y + 0.1, E + 0.4, E + 3.2)
    for x in (-1.36, 1.36):
        boxr('belki', B + x - 0.17, B + x + 0.17, Y - 0.32, Y + 0.1, E + 0.3, E + 3.4)
    boxr('belki', B - 1.7, B + 1.7, Y - 0.34, Y + 0.1, E + 3.2, E + 3.6)
    boxr('belki', B - 2.4, B + 2.4, Y - 0.3, Y + 0.5, E - 0.75, E - 0.2)
    for x in (-2.1, 2.1):
        beam('belki', (B + x, -D, E - 2.6), (B + x, Y + 0.2, E - 0.7), 0.4)
    for i, (x, w, up, lo) in enumerate(((-0.75, 0.55, 1.35, -0.1), (0.0, 0.62, 1.75, -0.75), (0.72, 0.5, 1.2, 0.05))):   # hay spilling over the sill
        hull('siano' if i != 2 else 'siano2', [(B + x + sx * w, y, z) for sx in (-1, 1) for y, z in ((Y + 0.1, E + 0.3), (Y - 0.42, E + 0.35), (Y + 0.1, E + up))]
             + [(B + x - 0.2, Y - 0.38, E + lo), (B + x + 0.25, Y - 0.42, E + lo + 0.2)])
    # a lamp under the loft, over the horse's back
    beam('metal', (B, -1.0, E - 0.1), (B, -1.0, E - 0.8), 0.1)
    lantern((B, -1.0, E - 1.8), 0.9, 200, 14)
    # the wheel over the stalls, a lantern on the middle post, the trough before the front
    cyl('belki', (4.65, -D - 0.45, E + 0.1), 0.95, 0.25, 10, rot=(math.pi / 2, 0, 0))
    wheel_emblem((4.65, -D - 0.78, E + 0.1), 0.72, (0, 0, 0), depth=0.16, n=8)
    hung_lantern(R, -D - 0.4, E - 1.0, -1, reach=1.5, size=1.05, rng=18)
    boxr('drewno', -W - 3.4, -W - 1.3, -4.4, 1.0, -1.6, 2.2)
    boxr('woda', -W - 3.1, -W - 1.6, -4.1, 0.7, 1.7, 2.24)
    for y in (-3.6, 0.2):
        boxr('metal', -W - 3.46, -W - 1.24, y - 0.15, y + 0.15, -1.0, 2.0)
    # the room's hearth: a stone chimney up the back slope
    masonry(4.4, 6.2, 1.7, 3.5, E - 1.0, 19.6, 93, h=1.7, w=1.8, mats=('kamien', 'kamien2'))
    boxr('kamien2', 4.15, 6.45, 1.45, 3.75, 19.6, 20.1)
    boxr('popiol', 4.8, 5.8, 2.1, 3.1, 20.1, 20.35)
    # bales by the room's gable
    for (c, rz) in (((W + 1.7, 2.6, 0.7), 0.1), ((W + 1.7, 2.7, 2.1), -0.2)):
        with local(c, rz):
            boxr('siano', -0.95, 0.95, -1.35, 1.35, -0.7 if c[2] > 1 else -2.4, 0.7)
            for y in (-0.7, 0.7):
                boxr('worek', -0.99, 0.99, y - 0.07, y + 0.07, -0.74, 0.74)


# ================================================================ NOTICE BOARD
def notice_board():
    global G
    G = 'tablica'
    boxr('k_dark', -3.9, 3.9, -1.5, 1.3, -2.0, 0.55)
    masonry(-4.0, 4.0, -1.6, 1.4, -2.0, 1.0, 95, h=3.0, w=2.0, mats=('kamien', 'kamien2'))
    boxr('kamien2', -3.7, 3.7, -1.3, 1.1, 0.7, 1.04)
    for x in (-3.0, 3.0):
        boxr('drewno', x - 0.38, x + 0.38, -0.38, 0.38, 1.0, 9.2)
        beam('belki', (x, -0.2, 7.4), (x, -1.5, 8.7), 0.35)
        beam('belki', (x, 0.2, 7.4), (x, 1.5, 8.7), 0.35)
    for i in range(5):
        z = 3.1 + i * 1.02
        boxr('deski' if i % 2 else 'stare', -2.7, 2.7, -0.2, 0.2, z, z + 0.98)
    boxr('belki', -3.1, 3.1, -0.36, 0.36, 2.75, 3.1)
    boxr('belki', -3.1, 3.1, -0.36, 0.36, 8.2, 8.6)
    slate_roof(-4.0, 4.0, 0, 2.2, 8.7, 11.4, 3, 96, seg=2.6)
    for x in (-3.4, 3.4):
        prism('stare', [(-1.7, 9.0), (1.7, 9.0), (0, 11.2)], 0.25, mtx((x, 0, 0), (0, 0, math.pi / 2)))
    # the wheel on the board's roof, whole: it lies on the slates at their pitch (upright, its lower half was in them)
    t = math.atan2(2.7, 2.2)
    on = lambda o: (0, -2.2 + 1.6 * math.cos(t) - o * math.sin(t), 8.7 + 1.6 * math.sin(t) + o * math.cos(t))
    cyl('belki', on(0.35), 1.2, 0.5, 10, rot=(t, 0, 0))
    wheel_emblem(on(0.95), 0.95, (t - math.pi / 2, 0, 0), depth=0.2, n=8)
    rr = random.Random(3)
    notes = [(-1.75, 7.1, 1.25, 1.5), (-0.1, 7.2, 1.1, 1.2), (1.6, 7.0, 1.3, 1.6), (-1.5, 5.1, 1.6, 1.4),
             (0.35, 5.3, 1.1, 1.6), (1.85, 4.9, 1.0, 1.1), (-0.7, 3.8, 1.2, 0.8)]
    for i, (x, z, w, h) in enumerate(notes):
        rot = (0, rr.uniform(-0.1, 0.1), 0)
        box('papier' if i % 3 else 'papier2', (x, -0.26, z), (w, 0.08, h), rot)
        box('metal', (x, -0.33, z + h / 2 - 0.15), (0.14, 0.08, 0.14))
        for k in range(2 + (i % 2)):   # drawn lines, no text
            box('kora', (x - 0.05, -0.31, z + h / 2 - 0.45 - k * 0.28), (w * 0.62, 0.03, 0.08), rot)
    box('czerwien', (1.6, -0.33, 6.45), (0.32, 0.1, 0.32))
    wheel_emblem((-1.5, -0.33, 5.0), 0.38, (0, 0, 0), depth=0.05, mat='kora', n=8)
    # a lantern at one post, a jar of quills' crate at the other
    with local((3.4, 0, 0), math.pi / 2):
        hung_lantern(0, 0, 7.2, -1, reach=1.1, size=0.95, rng=16)
    boxr('deski', -3.7, -2.4, -1.35, -0.45, 1.0, 2.1)


# ================================================================ SIGNPOST
def signpost():
    global G
    G = 'drogowskaz'
    for i in range(7):
        a = 2 * math.pi * i / 7
        rock(('kamien', 'kamien3', 'kamien2')[i % 3], (1.15 * math.cos(a), 1.15 * math.sin(a), 0.15), (0.85, 0.75, 1.1 if i % 2 else 0.85), 41 + i, 9, flat=0.95)
    rock('kamien', (0, 0, 0.6), (1.1, 1.1, 1.3), 49, 10, flat=0.8)
    boxr('drewno', -0.45, 0.45, -0.45, 0.45, -1.5, 11.2)
    for z in (2.6, 9.9):
        boxr('metal', -0.52, 0.52, -0.52, 0.52, z, z + 0.3)
    hull('dach', [(sx * 1.15, sy * 1.15, z) for sx in (-1, 1) for sy in (-1, 1) for z in (11.1, 11.4)] + [(0, 0, 12.7)])
    arms = [(math.radians(90), 9.0, 4.2, 'deski'), (math.radians(-60), 7.5, 3.8, 'stare'), (math.radians(200), 6.0, 4.0, 'deski')]
    for (a, z, L, m) in arms:
        with local((0, 0, z), a):
            prism(m, [(-0.9, 0.55), (L - 0.8, 0.55), (L, 0.0), (L - 0.8, -0.55), (-0.9, -0.55), (-0.6, 0.0)], 0.3, mtx((0, -0.58, 0)))
            prism('czerwien', [(L - 0.95, 0.6), (L - 0.72, 0.6), (L + 0.08, 0.0), (L - 0.72, -0.6), (L - 0.95, -0.6), (L - 0.3, 0.0)], 0.36, mtx((0, -0.58, 0)))
            for zz, k in ((0.17, 0.5), (-0.17, 0.38)):
                box('kora', (L * 0.42, -0.75, zz), (L * k, 0.06, 0.13))
    # (the lantern hangs over the road's side)
    with local((0, 0, 0), math.radians(35)):
        beam('metal', (0.4, 0, 10.4), (2.0, 0, 10.4), 0.2)
        beam('metal', (0.4, 0, 9.4), (1.4, 0, 10.4), 0.15)
        beam('metal', (1.85, 0, 10.4), (1.85, 0, 9.9), 0.1)
        lantern((1.85, 0, 8.85), 1.0, 220, 18)


# ================================================================ CAMPFIRE
def bench(c, rz, half=2.2, seat=2.0):
    """A split log on two stout legs that reach into the ground; its seat 1 to 1.7 over the grass."""
    with local(c, rz):
        hull('kora', [(sx * half, y, z) for sx in (-1, 1) for y, z in ((-0.62, seat - 0.12), (0.62, seat - 0.12), (-0.42, seat - 0.62), (0.42, seat - 0.62))])
        boxr('deski', -half + 0.02, half - 0.02, -0.6, 0.6, seat - 0.13, seat)
        for sx in (-1, 1):
            boxr('belki', sx * half * 0.68 - 0.3, sx * half * 0.68 + 0.3, -0.45, 0.45, -1.6, seat - 0.5)


LAMP = (-5.4, -10.4)      # the lamp post: beside the fire as the road sees it, not before it


def campfire():
    global G
    G = 'ognisko'
    # the hearth: a ring of cut stones, embers level with the rim
    n = 11
    for i in range(n):
        a0, a1 = 2 * math.pi * (i + 0.04) / n, 2 * math.pi * (i + 0.96) / n
        hull(('kamien', 'kamien3', 'kamien2', 'kamien')[i % 4], [(r * math.cos(a), r * math.sin(a), z) for a in (a0, a1)
             for r, z in ((1.75, -1.6), (2.75, -1.6), (2.65, 1.15 + 0.12 * (i % 3)), (1.85, 1.2 + 0.12 * (i % 3)))])
    cyl('popiol', (0, 0, -1.0), 1.85, 1.75, 11)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        log('kora', (1.45 * math.cos(a), 1.45 * math.sin(a), 0.8), (0.25 * math.cos(a), 0.25 * math.sin(a), 2.7), 0.24, 5)
    ell('zar', (0, 0, 0.8), (1.25, 1.25, 0.35), 8, 3)
    fr = random.Random(4)
    for k in range(7):
        a = 2 * math.pi * k / 7 + fr.uniform(-0.2, 0.2)
        d = 0.6 + fr.uniform(-0.1, 0.15)
        bx, by = d * math.cos(a), d * math.sin(a)
        h = 1.9 + fr.uniform(0, 1.1)
        tx, ty = bx * 0.35 + fr.uniform(-0.25, 0.25), by * 0.35 + fr.uniform(-0.25, 0.25)
        w = 0.46
        hull('plomien', [(bx + w * math.cos(a + j * 2.1), by + w * math.sin(a + j * 2.1), 0.85) for j in range(3)]
             + [(bx * 0.7 + 0.24 * math.cos(a + j * 2.1 + 0.6), by * 0.7 + 0.24 * math.sin(a + j * 2.1 + 0.6), 0.85 + h * 0.55) for j in range(3)]
             + [(tx, ty, 0.85 + h)])
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        bx, by = 0.25 * math.cos(a), 0.25 * math.sin(a)
        h = 2.6 + 0.5 * k
        hull('ogien', [(bx + 0.42 * math.cos(a + j * 2.1), by + 0.42 * math.sin(a + j * 2.1), 0.85) for j in range(3)]
             + [(bx * 0.5 + 0.2 * math.cos(a + j * 2.1 + 0.5), by * 0.5 + 0.2 * math.sin(a + j * 2.1 + 0.5), 0.85 + h * 0.55) for j in range(3)]
             + [(fr.uniform(-0.15, 0.15), fr.uniform(-0.15, 0.15), 0.85 + h)])
    LIGHTS.append((tuple(P((0.0, 0.0, 2.6))), 2400, 34, G))
    # the kettle over the embers' edge, on a bent iron out of the ring
    beam('metal', (0.4, 2.5, -0.5), (0.4, 2.5, 5.0), 0.2)
    beam('metal', (0.4, 2.6, 4.9), (0.4, 0.9, 5.1), 0.18)
    beam('metal', (0.4, 1.0, 5.1), (0.4, 1.0, 4.4), 0.08)
    cyl('metal', (0.4, 1.0, 3.2), 0.55, 0.95, 8, 0.72)
    cyl('k_dark', (0.4, 1.0, 4.12), 0.74, 0.1, 8)
    # seats round it, open to the road
    bench((0.0, -4.5, 0.0), 0.0)
    bench((-4.3, 1.7, 0.0), math.radians(66), 1.9)
    # the shelter: striped canvas over a plank floor, a table and bedding under it
    F = 1.3
    x0, x1, hy = 4.9, 10.3, 4.6
    boxr('drewno', x0, x1, -hy, hy, -1.7, F - 0.25)
    for i in range(6):
        y = -hy + i * 2 * hy / 6
        boxr('deski' if i % 2 else 'stare', x0 - 0.12, x1 + 0.12, y + 0.04, y + 2 * hy / 6 - 0.04, F - 0.25, F)
    for sy in (-1, 1):
        beam('drewno', (x0 + 0.35, sy * (hy - 0.35), F - 0.1), (x0 + 0.35, sy * (hy - 0.35), 9.3), 0.5)
        beam('drewno', (x1 - 0.35, sy * (hy - 0.35), F - 0.1), (x1 - 0.35, sy * (hy - 0.35), 6.2), 0.5)
        beam('belki', (x0 + 0.35, sy * (hy - 0.35), 8.9), (x1 - 0.35, sy * (hy - 0.35), 5.85), 0.4)
        beam('worek', (x0 + 0.3, sy * (hy - 0.2), 9.0), (x0 - 1.9, sy * (hy + 0.5), 0.0), 0.09)
    beam('belki', (x0 + 0.35, -hy, 9.25), (x0 + 0.35, hy, 9.25), 0.42)
    ns = 6
    ex = [(x0 - 1.5, 8.75), (x0 + 0.4, 9.65), ((x0 + x1) / 2, 7.65), (x1 + 0.4, 6.15)]
    for i in range(ns):
        ya, yb = -hy - 0.4 + i * (2 * hy + 0.8) / ns, -hy - 0.4 + (i + 1) * (2 * hy + 0.8) / ns
        m = 'plotno' if i % 2 else 'sztandar'
        for (xa, za), (xb, zb) in zip(ex, ex[1:]):
            hull(m, [(x, y, z + o) for x, z in ((xa, za), (xb, zb)) for y in (ya, yb) for o in (0, 0.16)])
        ym = (ya + yb) / 2     # the scalloped edge
        prism(m, [(ya, 8.9), (yb, 8.9), (yb, 8.2), (ym, 7.7), (ya, 8.2)], 0.14, mtx((ex[0][0], 0, 0), (0, 0, math.pi / 2)))
    # under it: a table with mugs and a lamp, a bedroll, stores, the back's canvas
    boxr('deski', 7.1, 9.0, -3.4, 0.2, F + 2.3, F + 2.6)
    for y in (-3.0, -0.2):
        boxr('belki', 7.3, 8.8, y - 0.16, y + 0.16, F, F + 2.3)
    lantern((8.2, -2.7, F + 3.3), 0.8, 160, 14)
    cyl('metal', (7.6, -1.5, F + 2.6), 0.24, 0.5, 6, 0.22)
    cyl('drewno', (8.3, -0.7, F + 2.6), 0.5, 0.35, 7, 0.62)
    for s, m in ((0, 'koc'), (1, 'worek')):
        cyl(m, (6.6 + s * 1.5, 1.6, F + 0.55), 0.55, 2.4, 8, rot=(-math.pi / 2, 0, 0))
    crate((9.3, 3.4, F), 0.9, 0.15)
    boxr('plotno2', x1 - 0.2, x1 + 0.0, -hy + 0.5, hy - 0.5, F, 6.2)
    # the lamp post at the road's edge, its arm towards the road
    x, y = LAMP
    masonry(x - 0.95, x + 0.95, y - 0.95, y + 0.95, -2.0, 1.9, 98, h=1.9, w=1.9)
    boxr('drewno', x - 0.42, x + 0.42, y - 0.42, y + 0.42, 1.5, 10.6)
    hull('dach', [(x + sx * 1.0, y + sy * 1.0, z) for sx in (-1, 1) for sy in (-1, 1) for z in (10.5, 10.8)] + [(x, y, 11.9)])
    beam('belki', (x + 0.8, y, 9.6), (x - 2.4, y, 9.6), 0.45)
    beam('belki', (x - 0.2, y, 7.6), (x - 1.6, y, 9.4), 0.36)
    beam('metal', (x - 2.0, y, 9.4), (x - 2.0, y, 8.8), 0.12)
    lantern((x - 2.0, y, 7.6), 1.15, 260, 20)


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
    with local((x, y, z), r, s):
        hull('worek', [(sx * 0.72, sy * 0.5, 0.0) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.8, sy * 0.58, 0.45) for sx in (-1, 1) for sy in (-1, 1)]
             + [(sx * 0.55, sy * 0.4, 1.05) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 1.25)])
        hull('worek', [(sx * 0.22, sy * 0.15, 1.15) for sx in (-1, 1) for sy in (-1, 1)] + [(0.05, 0, 1.55), (-0.1, 0.05, 1.5)])
        box('skora', (0, 0, 1.2), (0.5, 0.38, 0.1))


# ================================================================ layout of the set (used for the renders)
LAYOUT = {
    'brama': ((0, 0, 0), 0),
    'woz': ((-19.0, -26.0, 0), math.radians(35)),
    'stajnia': ((-29.0, -9.0, 0), math.radians(45)),
    'tablica': ((12.2, -9.0, 0), math.radians(-35)),
    'drogowskaz': ((11.5, -41.0, 0), math.radians(10)),
    'ognisko': ((17.0, -20.0, 0), 0),
}


def build_set():
    gate()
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


if __name__ == '__main__':
    main()
