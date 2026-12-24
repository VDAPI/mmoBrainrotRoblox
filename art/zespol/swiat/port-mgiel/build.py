"""Port Mgieł v02 (swiat.port-mgiel): the harbour town on the water of Wybrzeże Mgieł (PLAN.md §2, §9, §12).
v01 kept as the core (stone quay, promenade on stilts, piers A and B, stilt houses, warehouses, the fisherman, the
captain's hut with the voyage board "Wkrótce", the fishing master's stall, the shipwright with a slipway, two moored
ships, rowboats, the red-white lighthouse on its cape). v02 (owner: "Bardzo małe") grows it into a real town of
about 218 x 163 studs: the quay and promenade run 195 studs, piers C (east, T head) and D (west), a fish market hall
on piles, a cargo platform, two treadwheel cranes, four moored ships and two anchored in the roads, a stone
breakwater with a beacon round the harbour mouth (the cape moved 38 studs east), and on the land a paved quay street,
the market square with five stalls of unique goods and a well, the tavern, the harbourmaster's office with a lookout
turret, six more houses and two warehouses, the road south.

Units: 1 Blender unit = 1 stud. Origin: x 0 = axis of the main pier B, y 0 = 40 studs out from the quay's sea face,
z 0 = water surface.
The shore (land) is -Y (quay face at y -40, land behind y -42 at z 3), the open sea +Y. Deck level DZ = 3 (= land).
Blender Z up, GLB Y up (game: x, z, -y). Flat colours, one material per colour.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--pct 50]

Writes <ver>.glb (all pieces share the origin; emissive faces in separate `*_swiatlo` meshes; marker cube
`world_fog_harbor_01__ref`) and <ver>_1.png (approach down the coast road), <ver>_2.png (3/4 game camera),
<ver>_3.png (player eye on the market square, 5-stud figures), <ver>_4.png (orthographic plan for the footprint);
--shots 5678 adds close checks (fish market, pier C and cape, tavern, harbourmaster). Water, land, hills, islands,
mist and the figures are render-only. Renders with 1 thread (other modellers share the machine).
Montage: python3 montage.py v02 "46 836".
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
    'papier': '#E8DEC4', 'worek': '#B9A27A', 'braz': '#8E6A3A', 'murawa': '#5E7A45', 'metal': '#1E1E22', 'zloto': '#C9A050',
    'smola': '#1C1A18', 'szczelina': '#1A1612',
    # emissive
    # v02: market goods, paving, awnings
    'bruk': '#77746E', 'bruk2': '#8A867E', 'lod': '#B9D3DA', 'glina': '#A0583A', 'glina2': '#C9A57A',
    'koral': '#C8705A', 'perla': '#E6E2D6', 'fiolet': '#5B4A6E', 'zielen': '#4F6B4A', 'ochra': '#B08A3E',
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
        beam('metal', (x, y, z + 0.85 * s), (x, y, z + 1.05 * s + chain), 0.08)      # out of the hood itself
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
    lantern((ax, ay, DZ + h - 1.6), 0.8, 200, 18, chain=0.46)       # up into the arm (2026-12-24: it hung 0.35 under it)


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
            beam('metal', (w / 2 + 0.9, 1.3, h + 0.2), (w / 2 + 0.9, -1.2, h + 0.2), 0.14)
            lantern((w / 2 + 0.9, -1.1, h - 0.44), 0.6, 120, 14)          # its hood's tip in the bracket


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


def stilt_house(c, W, D, h1=8.0, h2=7.0, roofm='lupek', rise=None, seed=1, upper=True, chim=True, shop=False, lamp=True,
                gm='stare2', back=True):
    """Two-storey house on the deck at c (deck level), front (door) to -Y: plank ground floor, jettied plaster upper
    floor with dark framing, steep slate roof gabled to the front."""
    rr = random.Random(seed)
    with local((c[0], c[1], DZ), 0):
        # ground floor: weathered planks, dark posts
        boxr(gm, -W / 2, W / 2, -D / 2, D / 2, 0, h1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * W / 2 - 0.4, sx * W / 2 + 0.4, sy * D / 2 - 0.4, sy * D / 2 + 0.4, 0, h1)
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W, D, f):
                for i in range(1, int(ww / 1.6) if (back or f != '+y') else 0):
                    if rr.random() < 0.3:
                        x = -ww / 2 + i * 1.6
                        wall_box('stare' if i % 2 else 'drewno', x - 0.12, x + 0.12, -0.1, 0.02, 0.3, h1 - 0.3)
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
                    if f == '-y' or (f == '+y' and back):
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
                    win((0, -0.02, h1 + 0.6 + h2 * 0.5), '-y', 1.5, 2.0, lit=rr.random() < 0.6, shutters=False)
        with on_face(W, D, '+x' if seed % 2 else '-x'):
            win((0, -0.02, 4.2), '-y', 1.5, 1.8, lit=rr.random() < 0.6, shutters=False)
        if upper and back:
            with on_face(W2, D2, '+y'):
                win((0, -0.02, h1 + 0.6 + h2 * 0.5), '-y', 1.6, 2.0, lit=rr.random() < 0.7)
        elif back:
            with on_face(W, D, '+y'):
                win((W / 6, -0.02, 4.2), '-y', 1.5, 1.8, lit=rr.random() < 0.6)
        if not back:     # v02: town houses seen from behind (the approach road): plain lit windows, no shutters
            if upper:
                with on_face(W2, D2, '+y'):
                    for x in (-W2 / 4, W2 / 4):
                        win((x, -0.02, h1 + 0.6 + h2 * 0.5), '-y', 1.5, 2.0, lit=rr.random() < 0.7, shutters=False)
            with on_face(W, D, '+y'):
                win((-W / 5, -0.02, 4.0), '-y', 1.5, 1.8, lit=True, shutters=False)
        if chim:
            chimney(W / 2 - 1.6 + (0.4 if upper else 0), D / 4, top, top + rise + 1.6)


def warehouse(c, W, D, H=10.0, roofm='dach', rise=None, hoist=True, seed=3, old=False):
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
                        wall_box(('deski', 'stare', 'stare2')[i % 3], x - 0.55, x + 0.55, -0.12, 0.02, 0.4, H - 0.4 - rr.uniform(0, 0.5))
                wall_box('belki', -ww / 2 - 0.3, ww / 2 + 0.3, -0.3, 0.05, 0, 0.7)
                wall_box('belki', -ww / 2 - 0.3, ww / 2 + 0.3, -0.3, 0.05, H - 0.6, H)
                wall_box('belki', -ww / 2 - 0.3, ww / 2 + 0.3, -0.28, 0.05, H * 0.55 - 0.25, H * 0.55 + 0.25)
                for x in (-ww / 2, ww / 2):
                    wall_box('belki', x - 0.45, x + 0.45, -0.35, 0.05, 0, H)
        rise = rise or W * 0.5
        if old:     # v03: the town's sagging, mended roof
            roof3(W, D, H, rise, roofm, sag=0.9, gable='deski', rows=4, seed=seed)
        else:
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
            beam('metal', (dw / 2 + 1.3, 0.2, dh + 0.4), (dw / 2 + 1.3, -1.4, dh + 0.4), 0.14)
            lantern((dw / 2 + 1.3, -1.3, dh - 0.32), 0.7, 150, 16)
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


def big_ship(c, rz=0.0, furled=0, stripe='pas', group='statek', flags=('czerwien', 'sztandar'), anchored=False, lite=False):
    """Two-masted merchant ship (~34 long, beam 9.5), bow to local +Y. furled: 0 = all sails set, 1 = top sails
    furled, 2 = all furled (anchored in the roads). anchored adds an anchor cable into the water."""
    global G
    G = group
    L, B = 34.0, 9.6
    with local(c, rz):
        T = [0.0, 0.06, 0.18, 0.34, 0.5, 0.66, 0.8, 0.91, 1.0]
        F = [0.80, 0.90, 0.98, 1.0, 1.0, 0.95, 0.80, 0.52, 0.12]
        ZT = [6.4, 6.1, 5.0, 4.4, 4.2, 4.3, 4.7, 5.4, 6.0]
        KZ = [-1.4, -2.3, -2.7, -2.8, -2.8, -2.8, -2.6, -1.8, 0.4]
        ship_hull(L, B, T, F, ZT, KZ, bul=1.2, mats=[stripe, 'kadlub', 'dno', 'dno', 'dno', 'dno', 'kadlub', stripe, 'belki', 'deski', 'poklad', 'deski', 'belki'])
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
            for k in range(0 if lite else 5):
                yy = y0 + 0.8 + k * (cy1 - y0 - 1.0) / 4
                beam('belki', (x, yy, zd + 3.8), (x, yy, zd + 5.0), 0.22)
            beam('belki', (x, y0 + 0.6, zd + 5.0), (x, cy1 + 0.2, zd + 5.0), 0.25)
        beam('belki', (-hw, cy1 + 0.2, zd + 5.0), (hw, cy1 + 0.2, zd + 5.0), 0.25)
        # transom: gallery windows on the stern
        for x in ((-2.2, 0, 2.2) if not lite else ()):
            boxr('belki', x - 0.85, x + 0.85, y0 - 0.25, y0 + 0.05, 3.3, 5.3)
            boxr('okno', x - 0.6, x + 0.6, y0 - 0.32, y0 - 0.1, 3.5, 5.1)
        boxr('zloto', -B / 2 * 0.7, B / 2 * 0.7, y0 - 0.3, y0 + 0.05, 5.7, 6.0)
        # rudder + stern lantern
        boxr('kadlub2', -0.3, 0.3, y0 - 1.1, y0 - 0.1, -2.0, 5.0)
        beam('metal', (0, y0 + 0.8, zd + 3.6), (0, y0 - 0.9, zd + 5.05), 0.24)      # from the poop's edge to the lantern's foot
        lantern((0, y0 - 0.9, zd + 5.6), 1.0, 260, 22)
        # forecastle platform with rail
        fy0 = y0 + 0.8 * L
        boxr('poklad', -B / 2 * 0.74, B / 2 * 0.74, fy0, y0 + 0.93 * L, 4.6, 5.0)
        boxr('belki', -B / 2 * 0.76, B / 2 * 0.76, fy0 - 0.3, fy0, 3.4, 5.0)
        # hatch, capstan, barrels on deck
        boxr('belki', -1.8, 1.8, -3.5, 0.5, zd, zd + 0.7)
        if not lite:     # far out in the roads: no deck clutter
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
        # anchor on the starboard bow (anchored ships have it down in the water)
        if not lite:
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
            for j, (yz, yw, sh) in enumerate(yards):
                log('belki', (-yw / 2, my + 0.55, yz), (yw / 2, my + 0.55, yz), 0.24, 6, 0.24)
                if furled == 2 or (furled == 1 and j == 1):
                    ell('plotno2' if j else 'plotno', (0, my + 0.6, yz - 0.45), (yw / 2 - 0.7, 0.55, 0.5), 8, 3)
                else:
                    sail((0, my + 0.6, yz - 0.25), yw - 0.8, sh, belly=1.4 if sh > 7 else 1.0, taper=0.08)
            cyl('belki', (0, my, yards[0][0] + 2.0), 1.4, 1.0, 8, 1.6)
            boxr('belki', -0.2, 0.2, my - 0.2, my + 0.2, mh, mh + 0.4)
            prism(flags[k], [(0, 0), (0.0, -1.2), (5.0 if k == 0 else 3.5, -0.5)], 0.12,
                  mtx((0.2, my, mh - 0.2), (0, 0, -math.pi / 2 + 0.35)))
            # shrouds: three per side from the top of the lower mast to the rail
            for s in (-1, 1):
                for d in ((-1.4, 1.4) if not lite else (0.0,)):
                    rx = s * (B / 2 * 0.97)
                    beam('lina', (s * 0.4, my, yards[0][0] + 1.6), (rx, my + d - 1.0, 4.2), 0.1)
        # stays and the jib
        beam('lina', (0, masts[0][0], masts[0][1] - 1.0), (0, masts[1][0], masts[1][2][0][0] + 2.0), 0.12)
        beam('lina', (0, masts[1][0], masts[1][1] - 1.0), (0, by + 7.3, 8.7), 0.12)
        if furled < 2:
            hull('plotno', [(0, masts[1][0] + 1.2, masts[1][1] - 3.5), (0, by + 6.3, 8.6), (0, by + 1.0, 6.5),
                            (0.5, by - 0.5, 10.0), (-0.1, by + 0.4, 8.0)])
        if anchored:   # anchor cable from the hawse into the water, a buoy over the anchor
            beam('metal', (B / 2 * 0.5 + 0.3, by - 3.6, 2.2), (B / 2 * 0.5 + 2.0, by + 6.0, -0.4), 0.22)
            cyl('korek', (B / 2 * 0.5 + 3.2, by + 9.0, -0.2), 0.6, 0.7, 6, 0.4)
        G = 'pomosty'


def sloop(c, rz=0.0, stripe='czerwien', group='slup'):
    """Single-masted sloop, moored with the sail furled on the boom."""
    global G
    G = group
    L, B = 22.0, 6.4
    with local(c, rz):
        T = [0.0, 0.1, 0.3, 0.5, 0.7, 0.86, 1.0]
        F = [0.78, 0.92, 1.0, 1.0, 0.88, 0.58, 0.1]
        ZT = [3.6, 3.4, 3.0, 2.9, 3.0, 3.4, 4.0]
        KZ = [-0.9, -1.6, -2.0, -2.1, -2.0, -1.4, 0.4]
        ship_hull(L, B, T, F, ZT, KZ, bul=0.8, stripe=0.6,
                  mats=[stripe, 'kadlub', 'dno', 'dno', 'dno', 'dno', 'kadlub', stripe, 'belki', 'deski', 'poklad', 'deski', 'belki'])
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
        lantern((-3.7, -1.3, 6.38), 0.6, 140, 14)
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
    for k in range(8):      # v02: 8 railing bays
        a = 2 * math.pi * k / 8
        beam('metal', (cx + 4.5 * math.cos(a), cy + 4.5 * math.sin(a), top + 0.6), (cx + 4.5 * math.cos(a), cy + 4.5 * math.sin(a), top + 2.4), 0.14)
        a2 = 2 * math.pi * (k + 1) / 8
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
    LIGHTS.append((tuple(P((cx, cy, lz + 2.8))), 6000, 160, (1.0, 0.78, 0.45)))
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
    for x0, x1 in ((-106.0, -59.6), (-46.4, 89.0)):     # v02: the whole town front, a gap for the slipway
        boxr('kamien', x0, x1, -42.0, -40.0, -2.5, DZ - 0.02)
        x = x0
        k = 0
        while x < x1:
            w = rr.uniform(2.6, 3.8)
            xe = min(x + w, x1)
            m = ('kamien2', 'kamien', 'kamien2')[k % 3]
            zt = DZ + 0.05 * (k % 2)
            quad(m, (x + 0.05, -42.2, zt), (xe - 0.05, -42.2, zt), (xe - 0.05, -39.85, zt), (x + 0.05, -39.85, zt))
            quad(m, (xe - 0.05, -39.85, DZ - 0.3), (x + 0.05, -39.85, DZ - 0.3), (x + 0.05, -39.85, zt), (xe - 0.05, -39.85, zt))
            x = xe
            k += 1
        for k in range(int((x1 - x0) / 5)):   # a few darker, proud stones and weed on the sea face
            xx = rr.uniform(x0 + 1, x1 - 1)
            zz = rr.uniform(-0.5, 1.8)
            boxr('k_dark' if k % 3 else 'mech', xx - 0.9, xx + 0.9, -40.0, -39.8, zz - 0.4, zz + 0.4)
    G = 'pomosty'


def piers():
    global G
    G = 'pomosty'
    # promenade along the quay
    deck(-46.0, 85.0, -40.0, -33.0, along='x', step=8.2, posts='ends', brace='sea')
    deck(-106.0, -62.5, -40.0, -33.0, along='x', step=7.3, posts='ends', brace='sea')     # v02: west promenade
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


# ================================================================ v02: the town (land side, new piers, harbour works)
def at(c, rz=0.0):
    """Local frame on the ground at c (z 0), rotated rz. Buildings inside are built at (0, 0)."""
    return local((c[0], c[1], 0), rz)


FACE = {'+y': math.pi, '-y': 0.0, '+x': math.pi / 2, '-x': -math.pi / 2}   # rz that turns a front (-Y) to a side


def flag(m, x0, x1, y0, y1, z):
    """A flagstone: just its top face, lying on a dark joint bed."""
    quad(m, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))


def paving():
    """Quay street behind the stone quay, the market square and the road south (Nadmorski Trakt)."""
    global G
    G = 'bruk'
    rr = random.Random(19)
    x = -106.0
    k = 0
    boxr('k_dark', -106.0, 89.0, -50.0, -42.15, DZ - 0.5, DZ + 0.02)
    while x < 89.0:
        xe = min(x + rr.uniform(6.0, 9.0), 89.0)
        flag(('bruk', 'bruk2')[k % 2], x + 0.08, xe - 0.08, -49.9, -42.25, DZ + 0.07 + rr.uniform(0, 0.04))
        x = xe
        k += 1
    for a, b_ in ((-106.0, -17.0), (17.0, 89.0)):       # gutter stones along the house fronts
        boxr('k_dark', a, b_, -50.6, -50.0, DZ - 0.5, DZ + 0.03)
    # the square: big flagstones with joints
    for i in range(8):
        for j in range(6):
            x0, y0 = -16.0 + i * 4.0, -50.0 - j * 4.0
            flag(('bruk', 'bruk2', 'kamien', 'bruk')[(i * 3 + j * 5 + rr.randint(0, 1)) % 4],
                 x0 + 0.12, x0 + 3.88, y0 - 3.88, y0 - 0.12, DZ + 0.08 + rr.uniform(0, 0.05))
    boxr('k_dark', -16.4, 16.4, -74.6, -50.0, DZ - 0.5, DZ - 0.0)       # joint bed (shows between the flags)
    # the road south (to the coast road), kerbs
    boxr('k_dark', -5.0, 5.0, -97.0, -74.0, DZ - 0.5, DZ + 0.02)
    for j in range(5):
        y0 = -74.0 - j * 4.6
        flag(('bruk2', 'bruk')[j % 2], -4.9, 4.9, y0 - 4.5, y0 - 0.12, DZ + 0.07)
    for s in (-1, 1):
        boxr('k_dark', s * 5.0 - 0.3, s * 5.0 + 0.3, -97.0, -74.0, DZ - 0.5, DZ + 0.12)


def well(c):
    """Square well with a roof and a windlass (the meeting point of the square)."""
    x, y = c
    cyl('kamien', (x, y, DZ), 2.0, 1.3, 8, 1.9)
    cyl('kamien2', (x, y, DZ + 1.3), 2.1, 0.25, 8)
    cyl('szczelina', (x, y, DZ + 1.3), 1.5, 0.27, 8)
    for s in (-1, 1):
        boxr('belki', x + s * 1.75 - 0.22, x + s * 1.75 + 0.22, y - 0.22, y + 0.22, DZ + 1.3, DZ + 5.0)
    log('drewno', (x - 1.6, y, DZ + 3.2), (x + 1.6, y, DZ + 3.2), 0.3, 6)
    beam('belki', (x + 1.9, y, DZ + 3.2), (x + 2.3, y - 0.8, DZ + 3.2), 0.14)
    beam('lina', (x, y, DZ + 3.2), (x, y, DZ + 2.0), 0.08)
    cyl('drewno', (x, y, DZ + 1.4), 0.4, 0.6, 6, 0.48)
    with local((x, y, 0), math.pi / 2):
        roof(4.4, 3.4, DZ + 5.0, 1.6, ov=0.5, mat='dachowka', rows=2, barge=False)


def stall(c, rz, kind, awn=('czerwien', 'plotno')):
    """Market stall: counter to local -Y, striped sloping awning, unique goods by kind."""
    with at(c, rz):
        for sx in (-1, 1):
            for sy, h in ((-1, 4.5), (1, 5.4)):
                boxr('belki', sx * 2.4 - 0.18, sx * 2.4 + 0.18, sy * 1.5 - 0.18, sy * 1.5 + 0.18, DZ, DZ + h)
        boxr('deski', -2.4, 2.4, -1.7, -1.0, DZ, DZ + 2.1)
        boxr('stare', -2.6, 2.6, -1.9, -0.8, DZ + 2.1, DZ + 2.35)
        boxr('stare2', -2.4, 2.4, 1.0, 1.4, DZ, DZ + 3.0)          # back board / shelf
        boxr('stare', -2.4, 2.4, 0.6, 1.4, DZ + 3.0, DZ + 3.15)
        n = 5
        for i in range(n):
            xa = -2.8 + i * 5.6 / n
            xb = xa + 5.6 / n
            m = awn[i % 2]
            if VER != 'v02':       # v03: cloth as two-sided sheets, the valance cut in scallops (awn_v3)
                sg = -0.12 if i % 2 else 0.0
                q = [(xa, -2.6, DZ + 4.4), (xb, -2.6, DZ + 4.4), (xb, 1.9, DZ + 5.6), (xa, 1.9, DZ + 5.6)]
                v = [(xa, -2.62, DZ + 3.95 + sg), ((xa + xb) / 2, -2.66, DZ + 3.62 + sg), (xb, -2.62, DZ + 3.95 + sg), (xb, -2.6, DZ + 4.4), (xa, -2.6, DZ + 4.4)]
                for f in (q, q[::-1], v, v[::-1]):
                    poly(m, f)
                continue
            hull(m, [(xx, -2.6, DZ + 4.35 + d) for xx in (xa, xb) for d in (0, 0.12)]
                 + [(xx, 1.9, DZ + 5.55 + d) for xx in (xa, xb) for d in (0, 0.12)])
            boxr(m, xa, xb, -2.68, -2.56, DZ + 3.75, DZ + 4.4)       # front valance
        z = DZ + 2.35
        if kind == 'przyprawy':        # spices and dried goods: open sacks with coloured heaps, small jars
            for k, (sx, col) in enumerate(((-1.6, 'ochra'), (0.0, 'czerwien'), (1.6, 'zielen'))):
                cyl('worek', (sx, -1.35, z), 0.6, 0.7, 7, 0.55)
                cyl(col, (sx, -1.35, z + 0.7), 0.52, 0.45, 7, 0.0)
            for k in range(5):
                cyl(('glina', 'glina2')[k % 2], (-2.0 + k * 1.0, 1.0, DZ + 3.15), 0.25, 0.5, 6, 0.18)
            for k, sx in enumerate((-3.4, 3.4)):
                sack((sx, -0.6, DZ), 0.3 * k, 0.9)
        elif kind == 'tkaniny':        # cloth: bolts on the counter, hanging lengths from the awning
            for k, col in enumerate(('fiolet', 'sztandar', 'czerwien', 'zielen', 'plotno')):
                cyl(col, (-2.0 + k * 1.0, -1.35, z + 0.32), 0.34, 1.0, 7, rot=(math.pi / 2, 0, 0))
            for k, col in enumerate(('ochra', 'fiolet', 'okiennice')):
                boxr(col, -1.8 + k * 1.5, -1.0 + k * 1.5, -2.2, -2.08, DZ + 2.6, DZ + 4.4)
        elif kind == 'ceramika':       # pottery: jugs and amphorae, big jars on the ground
            for k in range(4):
                x = -1.8 + k * 1.2
                cyl(('glina', 'glina2')[k % 2], (x, -1.35, z), 0.32, 0.5, 7, 0.48)
                cyl(('glina', 'glina2')[k % 2], (x, -1.35, z + 0.5), 0.48, 0.45, 7, 0.16)
            for x in (-3.6, 3.5):
                cyl('glina', (x, -0.4, DZ), 0.55, 0.9, 7, 0.85)
                cyl('glina', (x, -0.4, DZ + 0.9), 0.85, 0.7, 7, 0.3)
            for k in range(4):
                cyl('glina2', (-1.8 + k * 1.2, 1.0, DZ + 3.15), 0.35, 0.3, 7, 0.42)
        elif kind == 'muszle':         # sea treasures from beyond the fog: coral, shells, pearls, a little chest
            for k in range(3):
                bx = -1.8 + k * 0.5
                beam('koral', (bx, -1.35, z), (bx - 0.3, -1.3, z + 1.1), 0.16)
                beam('koral', (bx - 0.15, -1.33, z + 0.5), (bx + 0.35, -1.3, z + 1.0), 0.13)
            boxr('braz', 0.2, 1.5, -1.7, -1.0, z, z + 0.55)
            boxr('zloto', 0.3, 1.4, -1.6, -1.1, z + 0.55, z + 0.62)
            hull('braz', [(0.2, -1.0, z + 0.55), (1.5, -1.0, z + 0.55), (0.2, -0.75, z + 1.3), (1.5, -0.75, z + 1.3),
                          (0.2, -0.85, z + 0.55), (1.5, -0.85, z + 0.55)])
            for k in range(4):
                ell('perla', (1.9 + 0.15 * (k % 2), -1.6 + 0.3 * k, z + 0.15), (0.16, 0.16, 0.16), 6, 3)
            for k in range(4):
                cyl('perla', (-1.8 + k * 1.1, 1.0, DZ + 3.15), 0.32, 0.2, 5, 0.05)
        elif kind == 'nawigacja':      # charts, spyglasses, compasses, small ship lanterns
            for k in range(3):
                cyl('papier', (-2.0 + k * 0.7, -1.35, z + 0.2), 0.2, 1.3, 6, rot=(math.pi / 2, 0, 0.3 * k))
            cyl('braz', (0.4, -1.35, z + 0.18), 0.16, 1.4, 6, 0.1, rot=(0, math.pi / 2, 0))
            cyl('braz', (1.6, -1.3, z), 0.42, 0.15, 8)
            cyl('papier', (1.6, -1.3, z + 0.15), 0.32, 0.02, 8)
            for k in range(3):
                x = -1.6 + k * 1.6
                cyl('metal', (x, 1.0, DZ + 3.15), 0.3, 0.6, 4, 0.3, rot=(0, 0, math.pi / 4))
                cyl('metal', (x, 1.0, DZ + 3.75), 0.35, 0.3, 4, 0.05, rot=(0, 0, math.pi / 4))
            beam('metal', (2.4, -1.5, DZ + 4.4), (2.4, -1.5, DZ + 3.8), 0.06)
            lantern((2.4, -1.5, DZ + 3.4), 0.45, 60, 10)


def crane(c, rz):
    """Treadwheel harbour crane: a big walking wheel between two A-frames, a mast and a jib out to local +Y
    with a hanging cargo net."""
    with at(c, rz):
        boxr('belki', -3.4, 3.4, -2.6, 2.6, DZ, DZ + 0.5)
        R, cz = 3.0, DZ + 4.0
        for xr in (-1.0, 1.0):
            n = 8
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                prism('drewno', [(R * math.cos(a0), R * math.sin(a0)), (R * math.cos(a1), R * math.sin(a1)),
                                 (0.84 * R * math.cos(a1), 0.84 * R * math.sin(a1)), (0.84 * R * math.cos(a0), 0.84 * R * math.sin(a0))],
                      0.3, mtx((xr, 0, cz), (0, 0, math.pi / 2)))
            for i in range(3):
                a = math.pi * i / 3
                beam('belki', (xr, R * math.cos(a), cz + R * math.sin(a)), (xr, -R * math.cos(a), cz - R * math.sin(a)), 0.18)
        for i in range(8):              # treads between the rims
            a = 2 * math.pi * (i + 0.5) / 8
            beam('stare', (-1.0, 0.9 * R * math.cos(a), cz + 0.9 * R * math.sin(a)),
                 (1.0, 0.9 * R * math.cos(a), cz + 0.9 * R * math.sin(a)), 0.16, 0.5)
        log('belki', (-2.6, 0, cz), (2.6, 0, cz), 0.22, 6)
        for xa in (-2.4, 2.4):          # A-frames carrying the axle
            for s in (-1, 1):
                beam('belki', (xa, s * 2.2, DZ + 0.5), (xa, 0, cz + 0.3), 0.3)
        # mast with the jib
        boxr('belki', -0.4, 0.4, 2.0, 2.8, DZ + 0.5, DZ + 10.5)
        beam('belki', (0, 2.4, DZ + 7.0), (0, 9.0, DZ + 12.5), 0.45)
        beam('belki', (0, 2.4, DZ + 3.0), (0, 6.0, DZ + 9.6), 0.3)
        beam('belki', (0, 2.4, DZ + 10.5), (0, 9.0, DZ + 12.5), 0.2)
        cyl('metal', (-0.25, 9.0, DZ + 12.2), 0.35, 0.5, 6, rot=(0, math.pi / 2, 0))
        beam('lina', (0, 9.0, DZ + 12.0), (0, 2.6, DZ + 7.2), 0.09)
        beam('lina', (0, 2.6, DZ + 7.2), (0, 0.3, cz + 0.2), 0.09)
        beam('lina', (0, 9.1, DZ + 12.0), (0, 9.1, DZ + 6.4), 0.1)
        with local((0, 9.1, DZ + 4.0), 0.4):
            crate_((-0.5, 0, 0), 0.7)
            barrel((0.7, 0.2, 0), 0.6)
            hull('siec', [(sx * 1.3, sy * 0.9, 0.1) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 2.4)])


def tavern(c, rz, body=None):
    """Tavern „Pod Mglistą Kotwicą”: big two-storey house, a one-storey taproom wing, two chimneys, a hanging
    sign with a mug, tables and benches with barrels in front."""
    global G
    G = 'karczma'
    W, D = 16.0, 12.0
    with at(c, rz):
        if body:        # v03: its own crooked house
            body()
        else:
            stilt_house((0, 0), W, D, h1=8.0, h2=7.2, roofm='dachowka', seed=51, back=False)
            stilt_house((W / 2 + 3.8, 1.2), 7.4, 9.0, h1=6.2, upper=False, roofm='dach', rise=4.2, seed=52, chim=False,
                        lamp=False, back=False)
            chimney(-W / 2 + 1.0, D / 4, 15.8, 15.8 + 0.62 * (W + 1.4) * 0.5 + 2.2)
        for x in (-7.0, 1.2):
            win((x, -D / 2 - 0.02, 4.0), '-y', 1.8, 2.2, lit=True)
        # sign: bracket from the corner post, a board with a golden mug and an anchor
        beam('belki', (-W / 2 - 0.3, -D / 2 - 0.2, DZ + 9.6), (-W / 2 - 0.3, -D / 2 - 3.4, DZ + 9.6), 0.3)
        beam('belki', (-W / 2 - 0.3, -D / 2 - 0.2, DZ + 7.8), (-W / 2 - 0.3, -D / 2 - 2.0, DZ + 9.5), 0.22)
        for y in (-D / 2 - 1.4, -D / 2 - 3.0):
            beam('metal', (-W / 2 - 0.3, y, DZ + 9.5), (-W / 2 - 0.3, y, DZ + 9.0), 0.07)
        with local((-W / 2 - 0.3, -D / 2 - 2.2, DZ + 7.9), math.pi / 2):
            boxr('deski', -1.3, 1.3, -0.12, 0.12, -1.1, 1.1)
            boxr('belki', -1.45, 1.45, -0.16, 0.16, 1.0, 1.25)
            for s in (-1, 1):
                prism('zloto', [(-0.6, -0.7), (0.2, -0.7), (0.25, 0.55), (-0.65, 0.55)], 0.06, mtx((0, s * 0.15, 0)))
                prism('zloto', [(0.2, 0.25), (0.65, 0.25), (0.65, -0.45), (0.2, -0.45), (0.2, -0.25), (0.45, -0.25), (0.45, 0.05), (0.2, 0.05)],
                      0.06, mtx((0, s * 0.15, 0)))
                prism('plotno', [(-0.65, 0.55), (0.25, 0.55), (0.15, 0.8), (-0.3, 0.9), (-0.6, 0.75)], 0.06, mtx((0, s * 0.15, 0)))
        # tables and benches on the quay street, barrels by the wall
        for tx in (-4.0, 3.6):
            with local((tx, -D / 2 - 4.6, DZ), 0):
                boxr('stare', -1.8, 1.8, -0.7, 0.7, 2.0, 2.25)
                for s in (-1, 1):
                    boxr('belki', s * 1.3 - 0.15, s * 1.3 + 0.15, -0.15, 0.15, 0, 2.0)
                    boxr('stare2', -1.8, 1.8, s * 1.6 - 0.35, s * 1.6 + 0.35, 1.1, 1.3)
                    boxr('belki', -1.4, -1.1, s * 1.6 - 0.2, s * 1.6 + 0.2, 0, 1.1)
                    boxr('belki', 1.1, 1.4, s * 1.6 - 0.2, s * 1.6 + 0.2, 0, 1.1)
                if VER == 'v02':     # mugs3
                    cyl('braz', (-0.6, 0.1, 2.25), 0.22, 0.55, 6)
                    cyl('braz', (0.7, -0.2, 2.25), 0.22, 0.55, 6)
        for k, (bx, by_) in enumerate(((W / 2 - 1.2, -D / 2 - 1.3), (W / 2 + 0.8, -D / 2 - 1.5), (W / 2 - 0.2, -D / 2 - 1.4))):
            (barrel if VER == 'v02' else barrel3)((bx, by_, DZ + (1.8 if k == 2 else 0)), 0.9)
    G = 'pomosty'


def harbourmaster(c, rz, body=None):
    """Harbourmaster's office (kapitanat): stone ground floor, plastered upper floor, red tile roof with a lookout
    turret, a flagpole, golden anchor over the door, a notice board of tides and fees."""
    global G
    G = 'kapitanat'
    W, D = 11.0, 10.0
    h1, h2 = 7.6, 6.8
    with at(c, rz):
        if body:
            body()
        else:
            stilt_house((0, 0), W, D, h1=h1, h2=h2, roofm='dachowka', seed=61, gm='kamien', back=False)
        top = DZ + h1 + 0.6 + h2
        rise = (W + 1.4) * 0.62
        # quoins on the stone ground floor
        for sx in (-1, 1):
            for k in range(4):
                z = DZ + 0.4 + k * 1.8
                boxr('kamien2', sx * W / 2 - 0.55, sx * W / 2 + 0.55, -D / 2 - 0.55, -D / 2 + 0.6, z, z + 0.9)
        # lookout turret on the ridge
        tz = top + rise - 1.4
        boxr('tynk', -1.7, 1.7, -1.7, 1.7, tz, tz + 3.4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                boxr('belki', sx * 1.7 - 0.25, sx * 1.7 + 0.25, sy * 1.7 - 0.25, sy * 1.7 + 0.25, tz, tz + 3.4)
        boxr('belki', -1.95, 1.95, -1.95, 1.95, tz + 3.3, tz + 3.6)
        for f in ('-y', '+x', '-x'):
            with on_face(3.4, 3.4, f):
                boxr('okno', -0.7, 0.7, -0.12, 0.05, tz + 1.0, tz + 2.6)
                boxr('belki', -0.08, 0.08, -0.2, 0.0, tz + 1.0, tz + 2.6)
        cyl('lupek', (0, 0, tz + 3.6), 3.0, 3.2, 4, 0.0, rot=(0, 0, math.pi / 4))
        beam('metal', (0, 0, tz + 6.6), (0, 0, tz + 8.2), 0.1)
        prism('sztandar', [(0, 0), (0, -0.7), (2.0, -0.35)], 0.08, mtx((0.08, 0, tz + 8.2), (0, 0, -math.pi / 2)))
        LIGHTS.append((tuple(P((0, -1.2, tz + 1.8))), 120, 14, (1.0, 0.66, 0.34)))
        # golden anchor over the door
        with local((-W / 4, -D / 2 - 0.45, DZ + 6.7), 0, 0.8):
            boxr('zloto', -0.14, 0.14, -0.08, 0.08, -1.2, 0.9)
            boxr('zloto', -0.8, 0.8, -0.08, 0.08, 0.5, 0.75)
            cyl('zloto', (0, 0, 0.9), 0.32, 0.12, 6, rot=(math.pi / 2, 0, 0))
            for s in (-1, 1):
                beam('zloto', (0, 0, -1.2), (s * 0.9, 0, -0.6), 0.22)
                beam('zloto', (s * 0.9, 0, -0.6), (s * 1.05, 0, -0.1), 0.2)
        # notice board (tides, fees) by the door, bench
        with local((W / 4 + 0.3, -D / 2 - 0.5, DZ), 0):
            for s in (-1, 1):
                boxr('belki', s * 1.4 - 0.15, s * 1.4 + 0.15, -0.15, 0.15, 0, 2.9)
            boxr('deski', -1.3, 1.3, -0.1, 0.1, 1.6, 2.8)
            boxr('lupek', -1.6, 1.6, -0.6, 0.3, 2.9, 3.15)
            for k in range(4):
                box('papier', (-0.85 + k * 0.58, -0.14, 2.25 + 0.1 * (k % 2)), (0.42, 0.04, 0.6))
        boxr('belki', -W / 2 + 0.6, -W / 2 + 3.4, -D / 2 - 1.3, -D / 2 - 0.7, DZ, DZ + 1.0)
        boxr('stare', -W / 2 + 0.5, -W / 2 + 3.5, -D / 2 - 1.5, -D / 2 - 0.5, DZ + 1.0, DZ + 1.25)
        # flagpole at the front corner
        fx, fy = W / 2 + 1.6, -D / 2 - 1.0
        cyl('kamien2', (fx, fy, DZ), 0.9, 0.6, 6, 0.8)
        log('drewno', (fx, fy, DZ + 0.6), (fx, fy, DZ + 19.0), 0.2, 6, 0.12)
        ell('zloto', (fx, fy, DZ + 19.15), (0.25, 0.25, 0.25), 6, 3)
        prism('sztandar', [(0, 0), (0, -2.2), (4.2, -1.6), (3.4, -1.1), (4.2, -0.6)], 0.1,
              mtx((fx, fy + 0.05, DZ + 18.8), (0, 0, -math.pi / 2 + 0.3)))
        prism('zloto', [(0.6, -0.9), (1.4, -0.9), (1.4, -1.3), (0.6, -1.3)], 0.14,
              mtx((fx, fy + 0.05, DZ + 18.8), (0, 0, -math.pi / 2 + 0.3)))
    G = 'pomosty'


def fish_market():
    """Fish market hall over the water at the west end: open hall on posts, red tile roof, tables with fish on
    ice, hanging fish, scales, baskets and barrels, a big fish sign."""
    global G
    G = 'targ_rybny'
    cx, cy = -77.0, -26.0
    Wx, Dy = 18.0, 10.0
    zt = DZ + 6.2
    for i in range(4):
        x = cx - Wx / 2 + i * Wx / 3
        for y in (cy - Dy / 2, cy + Dy / 2):
            boxr('belki', x - 0.35, x + 0.35, y - 0.35, y + 0.35, DZ, zt)
            for s in (-1, 1):
                if (i > 0 or s > 0) and (i < 3 or s < 0):
                    beam('belki', (x, y, zt - 1.6), (x + s * 1.6, y, zt - 0.1), 0.25)
        beam('belki', (x, cy - Dy / 2, zt + 0.2), (x, cy + Dy / 2, zt + 0.2), 0.45)
    for y in (cy - Dy / 2, cy + Dy / 2):
        boxr('belki', cx - Wx / 2 - 0.4, cx + Wx / 2 + 0.4, y - 0.4, y + 0.4, zt - 0.4, zt + 0.1)
    with local((cx, cy, 0), math.pi / 2):
        roof(Dy, Wx, zt, 4.4, ov=1.3, mat='dachowka', rows=4)
    # long tables with fish on ice, along the hall
    for ty in (cy - 2.4, cy + 2.4):
        for tx in (cx - 4.5, cx + 4.5):
            with local((tx, ty, DZ), 0):
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        boxr('belki', sx * 3.4 - 0.15, sx * 3.4 + 0.15, sy * 0.7 - 0.15, sy * 0.7 + 0.15, 0, 2.2)
                boxr('stare', -3.8, 3.8, -1.0, 1.0, 2.2, 2.45)
                boxr('lod', -3.6, 3.6, -0.85, 0.85, 2.45, 2.7)
                rr = random.Random(int(tx * 3 + ty * 7))
                for k in range(4):
                    fish_((-2.6 + k * 1.75, rr.uniform(-0.3, 0.3), 2.85), rr.uniform(-0.5, 0.5) + math.pi / 2, rr.uniform(0.7, 1.0))
    # hanging fish on a rail between the front posts, a scale, a big sign over the entrance (to the promenade, -Y)
    beam('drewno', (cx - 6.0, cy - Dy / 2 + 0.4, zt - 1.0), (cx + 6.0, cy - Dy / 2 + 0.4, zt - 1.0), 0.18)
    for k in range(7):
        fish_((cx - 5.0 + k * 1.65, cy - Dy / 2 + 0.4, zt - 2.0), 0.0, 0.8, hang=True)
    with local((cx + Wx / 2 - 1.2, cy - Dy / 2 - 1.3, DZ), 0):
        boxr('belki', -0.15, 0.15, -0.15, 0.15, 0, 4.2)
        beam('metal', (-1.2, 0, 4.0), (1.2, 0, 4.0), 0.12)
        for s in (-1, 1):
            beam('metal', (s * 1.1, 0, 4.0), (s * 1.1, 0, 2.7), 0.04)
            cyl('braz', (s * 1.1, 0, 2.5), 0.55, 0.2, 7, 0.65)
    with local((cx, cy - Dy / 2 - 0.4, zt + 0.9), 0, 1.6):
        prism('deski', [(-1.6, 0), (-0.6, 0.6), (0.6, 0.55), (1.1, 0.1), (1.6, 0.6), (1.6, -0.6), (1.1, -0.1), (0.6, -0.55), (-0.6, -0.6)], 0.2,
              mtx((0, 0, 0), (math.pi / 2, 0, 0)) if False else None)
        box('zloto', (-1.0, -0.12, 0.1), (0.22, 0.1, 0.22))
    beam('belki', (cx - Wx / 2, cy, zt + 0.35), (cx + Wx / 2, cy, zt + 0.35), 0.3)      # the tie beam the lanterns hang from
    for k in range(4):
        lantern((cx - 6.0 + k * 4.0, cy, zt - 0.9), 0.6, 110, 14, chain=0.6)
    for (bx, by_) in ((cx - 8.0, cy - 6.4), (cx - 6.6, cy - 6.6)):
        basket((bx, by_, DZ))
    barrel((cx + 6.6, cy + 6.2, DZ), 0.9)
    barrel((cx + 8.0, cy + 6.0, DZ), 0.85)
    crate_((cx + 7.2, cy + 6.2, DZ + 1.6), 0.8, 0.3)
    for k in range(3):
        cyl('lod', (cx - 8.0 + k * 1.4, cy + 6.3, DZ), 0.6, 0.8, 7, 0.7)
    G = 'pomosty'


def breakwater():
    """Stone breakwater from the lighthouse cape round the harbour mouth, a small beacon at its head."""
    global G
    G = 'falochron'
    rr = random.Random(23)
    pts = [(103.0, -16.0), (106.0, 2.0), (105.0, 18.0), (98.0, 31.0), (86.0, 41.0), (74.0, 45.0)]
    for (ax, ay), (bx, by_) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by_ - ay
        Lg = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        nx, ny = -dy / Lg, dx / Lg          # left normal (inner side for this direction of travel)
        box('k_dark', ((ax + bx) / 2, (ay + by_) / 2, -1.6), (Lg + 3.0, 7.0, 3.2), (0, 0, ang))
        n = max(2, int(Lg / 3.2))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            cx_, cy_ = ax + dx * (t0 + t1) / 2, ay + dy * (t0 + t1) / 2
            box(('kamien2', 'kamien')[k % 2], (cx_, cy_, DZ - 0.75), (Lg / n - 0.12, 4.6, 1.5 + rr.uniform(0, 0.1)), (0, 0, ang))
        # armour rocks on the sea side (outer = right of travel), smaller ones on the harbour side
        for k in range(int(Lg / 5.0) + 1):
            t = (k + rr.uniform(0.1, 0.9)) / (int(Lg / 5.0) + 1)
            px, py = ax + dx * t, ay + dy * t
            rock(('skala', 'skala2')[k % 2], (px - nx * 4.2, py - ny * 4.2, 0.6), (rr.uniform(2.4, 3.4), rr.uniform(2.0, 2.8), rr.uniform(2.2, 3.4)), 700 + k + int(ax), 9, flat=0.4)
            if k % 3 == 0:
                rock('skala2', (px + nx * 3.4, py + ny * 3.4, -0.4), (rr.uniform(1.6, 2.4), rr.uniform(1.4, 2.0), 1.6), 760 + k + int(ay), 8, flat=0.3)
    # beacon tower at the head
    hx, hy = pts[-1]
    cyl('kamien', (hx, hy, -2.0), 3.6, DZ + 2.0, 8, 3.4)
    cyl('kamien', (hx, hy, DZ), 1.8, 5.4, 8, 1.5)
    cyl('rdza' if VER != 'v02' else 'czerwien', (hx, hy, DZ + 3.0), 1.68, 1.2, 8, 1.6)
    cyl('kamien2', (hx, hy, DZ + 5.4), 2.0, 0.4, 8)
    lantern((hx, hy, DZ + 6.6), 1.3, 300, 30)
    cyl('lupek', (hx, hy, DZ + 7.6), 1.3, 1.2, 4, 0.0, rot=(0, 0, math.pi / 4))
    with local((hx, hy, 0), math.radians(200)):
        door((0, -1.7, DZ), '-y', 1.4, 2.4, lamp=False)
    G = 'pomosty'


def harbour_works():
    """New piers (west D, east C with a T head), the fish market platform, the cargo platform with a crane,
    their moorings, posts, props."""
    global G
    G = 'pomosty'
    deck(-88.0, -66.0, -33.0, -19.0, along='x', step=7.3)                                      # fish market
    deck(-102.0, -96.5, -33.0, 18.0, along='y', step=8.5, brace=True, posts=((0, 0), (0, 1), (3, 1), (6, 0), (6, 1)))
    deck(58.0, 64.0, -33.0, 30.0, along='y', step=9.0, brace=True, posts=((0, 0), (0, 1), (3, 0), (5, 1), (7, 0)))
    deck(55.0, 67.0, 30.0, 37.0, along='x', step=6.0, posts='ends')
    deck(64.5, 84.0, -33.0, -23.0, along='x', step=6.5)                                        # cargo platform
    for (bx, by_) in ((58.6, -8.0), (58.6, 12.0), (-96.9, -8.0), (-96.9, 6.0)):
        bollard(bx, by_)
    rope((58.6, -8.0, DZ + 0.9), (57.0, -10.0, 4.6), 0.4, 0.14)
    rope((58.6, 12.0, DZ + 0.9), (57.0, 13.5, 4.6), 0.4, 0.14)
    rope((-96.9, -8.0, DZ + 0.9), (-95.2, -9.4, 3.1), 0.3, 0.12)
    rope((-96.9, 6.0, DZ + 0.9), (-95.2, 6.8, 3.1), 0.3, 0.12)
    # gangplank from pier C to ship C
    beam('stare', (59.4, 2.0, DZ + 0.15), (55.6, 2.0, 4.75), 0.25, 2.0)
    for k in range(4):
        x = 58.8 - k * 0.95
        beam('belki', (x, 1.2, DZ + 0.42 + k * 0.4), (x, 2.8, DZ + 0.42 + k * 0.4), 0.12)
    lamp_post(63.4, 0.0, 7.0, (1, 0))
    lamp_post(63.4, 27.0, 7.0, (1, 0))
    lamp_post(-97.1, 14.0, 7.0, (-1, 0))
    lamp_post(-97.1, -16.0, 7.0, (-1, 0))
    lamp_post(66.0, -33.6, 8.0, (0, -1))
    lamp_post(-60.0, -33.6, 8.0, (0, -1))   # west of the slipway, by the shipwright's walkway
    lamp_post(-84.0, -33.6, 8.0, (0, -1))
    rope_rail([(55.5, 36.8), (59.0, 37.0), (63.0, 37.0), (66.5, 36.8)], 2.4)
    # cargo: crates, sacks, barrels on the cargo platform and the promenade
    rr = random.Random(41)
    for k in range(6):
        crate_((68.0 + (k % 3) * 2.0, -30.5 + (k // 3) * 2.0, DZ), 0.95, rr.uniform(-0.2, 0.2))
    crate_((69.0, -29.5, DZ + 1.8), 0.9, 0.2)
    for k in range(4):
        sack((80.0 + (k % 2) * 1.6, -30.0 + (k // 2) * 1.5, DZ), rr.uniform(0, 3))
    for k in range(3):
        barrel((74.0 + k * 1.9, -25.0, DZ), 0.9)
    barrel((-104.0, -37.0, DZ), 0.9)
    crate_((-102.4, -38.0, DZ), 0.9, 0.3)
    basket((-99.0, 0.0, DZ))
    coil((-100.8, 10.0, DZ), 0.7)
    coil((61.0, 20.0, DZ), 0.75)
    crate_((60.8, -20.0, DZ), 0.9, 0.2)
    barrel((61.4, 33.5, DZ), 0.85)
    G = 'dzwigi'
    crane((76.0, -28.0), 0.0)
    crane((-92.0, -37.0), 0.35)
    G = 'pomosty'


def land_town():
    """Buildings on the land behind the quay street: warehouses, houses, the tavern, the harbourmaster's office,
    the market square with stalls and a well, lamp posts, carts."""
    global G
    paving()
    G = 'magazyn3'
    with at((-92.0, -57.5), FACE['+y']):
        warehouse((0, 0), 14.0, 12.0, H=10.0, roofm='lupek', seed=71, hoist=False)
    G = 'dom3'
    with at((-74.0, -56.0), FACE['+y']):
        stilt_house((0, 0), 9.0, 9.0, h1=7.2, h2=6.4, roofm='lupek', seed=72, back=False)
    G = 'dom4'
    with at((-53.0, -56.0), FACE['+y']):
        stilt_house((0, 0), 10.0, 9.0, h1=7.4, upper=False, roofm='dach', rise=6.4, seed=73, back=False)
    tavern((-31.0, -58.6), FACE['+y'])
    harbourmaster((28.0, -56.8), FACE['+y'])
    G = 'dom5'
    with at((44.0, -56.0), FACE['+y']):
        stilt_house((0, 0), 9.0, 9.0, h1=7.0, h2=6.2, roofm='dach', seed=75, back=False)
    G = 'dom6'
    with at((57.0, -56.6), FACE['+y']):
        stilt_house((0, 0), 10.0, 10.0, h1=7.4, h2=6.8, roofm='lupek', seed=76, shop=True, back=False)
    G = 'magazyn4'
    with at((73.5, -57.5), FACE['+y']):
        warehouse((0, 0), 12.0, 11.0, H=9.0, roofm='dach', seed=77, hoist=False)
    G = 'dom7'
    with at((-13.5, -85.0), FACE['+x']):
        stilt_house((0, 0), 9.0, 10.0, h1=7.2, h2=6.4, roofm='dachowka', seed=78, back=False)
    G = 'dom8'
    with at((13.0, -84.5), FACE['-x']):
        stilt_house((0, 0), 9.0, 9.0, h1=7.0, upper=False, roofm='lupek', rise=5.8, seed=79, back=False)
    # the market square: stalls, the well, a hand cart, lamp posts
    G = 'targ'
    well((6.5, -70.5))
    stall((-11.5, -56.0), FACE['+x'], 'przyprawy', ('ochra', 'plotno'))
    stall((-11.5, -64.5), FACE['+x'], 'tkaniny', ('czerwien', 'plotno'))
    stall((-11.5, -72.0) if False else (-11.5, -73.0 + 1.0), FACE['+x'], 'ceramika', ('zielen', 'plotno'))
    stall((11.5, -58.0), FACE['-x'], 'muszle', ('sztandar', 'plotno'))
    stall((11.5, -67.0), FACE['-x'], 'nawigacja', ('czerwien', 'plotno2'))
    with local((4.5, -54.0, DZ), 2.4):       # hand cart with barrels
        boxr('deski', -1.4, 1.4, -2.0, 2.0, 1.3, 1.6)
        for s in (-1, 1):
            boxr('belki', s * 1.4 - 0.1, s * 1.4 + 0.1, -2.0, 2.0, 1.6, 2.2)
            cyl('drewno', (s * 1.6, 0.4, 1.2), 1.2, 0.25, 8, rot=(0, math.pi / 2, 0))
            beam('belki', (s * 0.7, -2.0, 1.5), (s * 0.7, -4.2, 0.4), 0.16)
        barrel((-0.5, 0.6, 1.6), 0.7)
        barrel((0.6, -0.8, 1.6), 0.65)
    for (lx, ly, arm) in ((-63.5, -49.6, (0, 1)), (-17.0, -49.6, (0, 1)), (17.0, -49.6, (0, 1)), (50.5, -49.6, (0, 1)),
                          (-5.6, -80.0, (1, 0))):
        lamp_post(lx, ly, 7.4, arm)
    G = 'pomosty'


def build_all(town=True):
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
    if town:
        with local((38.0, 0.0, 0.0)):       # v02: the cape moved east, past the new cargo quay
            lighthouse()
    # v02: the town grows: new piers, cranes, fish market, ships, breakwater, the land side
    harbour_works()
    fish_market()
    big_ship((52.6, 2.0, 0), math.pi, furled=1, stripe='czerwien', group='statek2', flags=('sztandar', 'czerwien'))
    sloop((-92.4, -2.0, 0), 0.0, stripe='pas', group='slup2')
    big_ship((-46.0, 58.0, 0), math.pi / 2 + 0.25, furled=2, stripe='pas', group='statek3', anchored=True, lite=True)
    big_ship((36.0, 59.0, 0), -math.pi / 2 - 0.2, furled=2, stripe='zielen', group='statek4', flags=('zielen', 'czerwien'), anchored=True, lite=True)
    G = 'lodzie'
    rowboat((-84.0, -14.0, 0.0), 0.9, 6.4, 2.5, oars=False)
    rowboat((-70.0, -14.5, 0.0), -0.5, 6.0, 2.4, oars=False)
    rowboat((44.0, -12.0, 0.0), 0.3, 6.4, 2.5, oars=False)
    rowboat((-10.0, 50.0, 0.0), 1.1, 6.8, 2.6)
    G = 'pomosty'
    if town:
        breakwater()
        land_town()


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
    boxr('c_grass', -4000, 4000, -4000, -42.1, -6, DZ - 0.05)
    hull('c_sand', [(-400, -42.0, DZ - 0.1), (-107.0, -42.0, DZ - 0.1), (-400, -30.0, -1.0), (-109.0, -40.0, -1.0),
                    (-400, -42.0, -2.0), (-107.0, -42.0, -2.0), (-400, -30.0, -2.0), (-109, -40, -2.0)])
    hull('c_sand', [(108.0, -42.0, DZ - 0.1), (400, -42.0, DZ - 0.1), (112.0, -34.0, -1.0), (400, -10.0, -1.0),
                    (108.0, -42.0, -2.0), (400, -42.0, -2.0), (112.0, -34.0, -2.0), (400, -10.0, -2.0)])
    # coast road (Nadmorski Trakt) arriving at the pier root, ruts
    boxr('c_dirt', -5.5, 5.5, -400, -42.0, -6, DZ + 0.02)
    for x in (-2.4, 2.4):
        boxr('c_rut', x - 0.6, x + 0.6, -400, -42.0, -6, DZ + 0.05)
    # cliffs and hills on the land, pines
    for k in range(22):
        side = -1 if k % 2 else 1
        x = side * rr.uniform(30, 260)
        y = rr.uniform(-320, -150)
        h = rr.uniform(10, 34)
        rock('c_grass2' if k % 3 else 'c_rock', (x, y, DZ - 2), (rr.uniform(30, 55), rr.uniform(22, 40), h), 300 + k, 12, flat=0.2)
    for k in range(10):
        rock('c_rock2' if k % 2 else 'c_rock', (rr.choice((-1, 1)) * rr.uniform(118, 170), rr.uniform(-60, -48), DZ),
             (rr.uniform(4, 9), rr.uniform(3, 6), rr.uniform(3, 8)), 820 + k, 10, flat=0.3)
    for k in range(140):
        x = rr.uniform(-260, 260)
        y = rr.uniform(-240, -56)
        if abs(x) < 26 or (abs(x) < 118 and y > -112):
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
    figure(-3.2, -61.0, DZ, math.radians(160))      # v02: on the market square (player-eye shot)
    figure(-7.6, -66.0, DZ, math.radians(-80))      # at the cloth stall
    figure(6.6, -58.6, DZ, math.radians(95))        # at the sea-treasure stall
    figure(-27.0, -49.0, DZ, math.radians(10))      # at the tavern tables
    figure(-77.0, -31.5, DZ, math.radians(180))     # fish market


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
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
        ((22.0, -150.0, 42.0), (0.0, -30.0, 6.0), 25),           # (1) approach down the coast road into the town
        ((-70.0, 165.0, 115.0), (4.0, -22.0, 0.0), 25),         # (2) 3/4 game camera from the sea, north-west
        ((-2.0, -77.0, DZ + 5.0), (-1.0, -40.0, DZ + 6.5), 22),   # (3) player eye on the market square
        ((2.0, -15.0, 330.0), (2.0, -15.0, 0.0), 30),             # (4) plan view, orthographic (footprint)
        ((-60.0, 10.0, 24.0), (-80.0, -30.0, 6.0), 24),           # (5) check: fish market, pier D
        ((40.0, 20.0, 30.0), (80.0, -25.0, 8.0), 24),             # (6) check: pier C, crane, cape
        ((-16.0, -36.0, 12.0), (-31.0, -58.0, 8.0), 24),         # (7) check: tavern
        ((42.0, -36.0, 13.0), (28.0, -57.0, 10.0), 24),           # (8) check: harbourmaster's office
    ]
    if VER != 'v02':
        shots = SHOTS3
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.type = 'ORTHO' if i == 4 else 'PERSP'     # (4) is a plan view for the footprint
        cam.data.ortho_scale = 272.0
        cam.data.clip_end = 6000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


# ================================================================ v03: the town on the land, rebuilt
# (2026-12-24, critics 63: a thin row of box houses with blank backs to the way in, no gate, no paving, a tiny market, a
# toy lighthouse.) v03.glb holds only the game's second file, the town (`world_fog_harbor_town_01`); the harbour stays
# v02. Kept: the front row's buildings and their doors, the five stalls, the lamps, the cape and the light's height.
# New: the port gate under a galleon's stern, the town wall, two terraces 3 over the market with a second row of crooked
# houses (gables to both sides), the paved market round the great anchor, cobbles, a weathered stone lighthouse.
TZ = DZ + 3.0      # the terraces' level
PAL.update({'tynk3': '#B7A27C', 'tynk4': '#98A3A3', 'tynk5': '#B08A76', 'okien2': '#6B3A2E', 'okien3': '#4F6B4A',
            'rdza': '#6E4632', 'kadlub': '#5A3D28', 'kadlub2': '#43301F', 'pas': '#2F4652'})


class warp:
    """Local frame at c / rz whose new geometry is bent by f(point) -> point (crooked houses, sagging roofs)."""

    def __init__(self, c, rz, f):
        self.M = X() @ mtx(c, (0, 0, rz))
        self.f = f

    def __enter__(self):
        self.n = {k: len(b.verts) for k, b in BM.items()}
        XF.append(self.M)

    def __exit__(self, *a):
        XF.pop()
        inv = self.M.inverted()
        for k, b in BM.items():
            for v in list(b.verts)[self.n.get(k, 0):]:
                v.co = self.M @ Vector(self.f(inv @ v.co))


def poly(m, pts):
    b = bm(m)
    b.faces.new([b.verts.new(X() @ Vector(p)) for p in pts])


def shell(m, w, d, z0, z1, top=None, bot=None):
    """The four sides of a box round the local origin, with a top / bottom only where it is seen."""
    c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4):
        a, b_ = c[i], c[(i + 1) % 4]
        quad(m, (*a, z0), (*b_, z0), (*b_, z1), (*a, z1))
    if top:
        poly(top, [(*q, z1) for q in c])
    if bot:
        poly(bot, [(*q, z0) for q in c[::-1]])


def lantern3(x, y, z, s=0.6, light=True, watts=120, rng=14):
    """A small lantern: hood, glass, foot."""
    with local((x, y, z), 0):
        a = 0.55 * s
        for i in range(4):
            p, q = [(-a, -a), (a, -a), (a, a), (-a, a)][i], [(-a, -a), (a, -a), (a, a), (-a, a)][(i + 1) % 4]
            quad('ogien', (p[0] * 0.65, p[1] * 0.65, -0.5 * s), (q[0] * 0.65, q[1] * 0.65, -0.5 * s), (*[v * 0.75 for v in q], 0.5 * s), (*[v * 0.75 for v in p], 0.5 * s))
            poly('metal', [(p[0] * 1.2, p[1] * 1.2, 0.45 * s), (q[0] * 1.2, q[1] * 1.2, 0.45 * s), (0, 0, 1.15 * s)])
        shell('metal', 1.0 * s, 1.0 * s, -0.75 * s, -0.5 * s, 'metal', 'metal')
        if light:
            LIGHTS.append((tuple(P((0, 0, 0))), watts, rng, (1.0, 0.66, 0.34)))


def door3(x, w=3.0, h=5.6, lamp=True, y=0.0):
    """An old plank door in a deep frame with iron straps and a lantern on a bracket."""
    with local((x, y, 0), 0):
        slat('belki', -w / 2 - 0.4, -w / 2, 0, h + 0.4, 0.32)
        slat('belki', w / 2, w / 2 + 0.4, 0, h + 0.4, 0.32)
        slat('belki', -w / 2 - 0.55, w / 2 + 0.55, h, h + 0.5, 0.4)
        quad('drzwi', (-w / 2, -0.16, 0), (w / 2, -0.16, 0), (w / 2, -0.16, h), (-w / 2, -0.16, h))
        for z in (h * 0.22, h * 0.74):
            quad('metal', (-w / 2, -0.2, z), (w * 0.3, -0.2, z + 0.05), (w * 0.3, -0.2, z + 0.2), (-w / 2, -0.2, z + 0.28))
        quad('drewno', (-0.06, -0.19, 0), (0.06, -0.19, 0), (0.06, -0.19, h), (-0.06, -0.19, h))
        if lamp:
            slat('metal', w / 2 + 0.8, w / 2 + 0.95, h + 0.1, h + 0.26, 1.15)
            lantern3(w / 2 + 0.88, -1.05, h - 0.55, 0.62)


def barrel3(c, s=1.0, m='drewno'):
    x, y, z = c
    hull(m, [(x + q * s * math.cos(2 * math.pi * (i + 0.5) / 6), y + q * s * math.sin(2 * math.pi * (i + 0.5) / 6), z + zz * s)
             for i in range(6) for q, zz in ((0.78, 0.0), (0.95, 0.9), (0.78, 1.8))])


def slat(m, x0, x1, z0, z1, d=0.25, y=0.0):
    """Board on a wall (outward -Y): its front and the two long edges; the ends and the back are hidden."""
    quad(m, (x0, y - d, z0), (x1, y - d, z0), (x1, y - d, z1), (x0, y - d, z1))
    if x1 - x0 > z1 - z0:
        quad(m, (x0, y - d, z1), (x1, y - d, z1), (x1, y, z1), (x0, y, z1))
        quad(m, (x0, y, z0), (x1, y, z0), (x1, y - d, z0), (x0, y - d, z0))
    else:
        quad(m, (x0, y, z0), (x0, y - d, z0), (x0, y - d, z1), (x0, y, z1))
        quad(m, (x1, y - d, z0), (x1, y, z0), (x1, y, z1), (x1, y - d, z1))


def slope(m, x0, z0, x1, z1, w=0.42, d=0.2):
    """Diagonal brace on a wall."""
    s = Vector((x1 - x0, 0, z1 - z0)).normalized() * (w / 2)
    n = Vector((-s.z, 0, s.x))
    a, b_ = Vector((x0, -d, z0)), Vector((x1, -d, z1))
    pts = [a - n, b_ - n, b_ + n, a + n]
    if (pts[1] - pts[0]).cross(pts[2] - pts[0]).y > 0:
        pts.reverse()
    poly(m, pts)


def win3(x, z, w=1.6, h=2.1, lit=True, shut='okiennice', box_=False, y=0.0):
    """Window on a wall face (outward -Y): deep frame, glass, bars, hanging shutters, a flower box."""
    with local((x, y, z), 0):
        wall_box('belki', -w / 2 - 0.24, w / 2 + 0.24, -0.34, 0.05, -h / 2 - 0.26, h / 2 + 0.24)
        quad('okno' if lit else 'drzwi', (-w / 2, -0.37, -h / 2), (w / 2, -0.37, -h / 2), (w / 2, -0.37, h / 2), (-w / 2, -0.37, h / 2))
        quad('belki', (-0.09, -0.42, -h / 2), (0.09, -0.42, -h / 2), (0.09, -0.42, h / 2), (-0.09, -0.42, h / 2))
        for zb in (-h / 6, h / 6):
            quad('belki', (-w / 2, -0.41, zb - 0.07), (w / 2, -0.41, zb - 0.07), (w / 2, -0.41, zb + 0.07), (-w / 2, -0.41, zb + 0.07))
        if shut:
            for s in (-1, 1):
                a, b_ = s * (w / 2 + 0.26), s * (w / 2 + 0.26 + w * 0.5)
                pts = [(a, -0.32, -h / 2 - 0.1), (b_, -0.62, -h / 2 - 0.1), (b_, -0.62, h / 2 + 0.1), (a, -0.32, h / 2 + 0.1)]
                poly(shut, pts if s > 0 else pts[::-1])
        if box_:
            wall_box('drewno', -w / 2 - 0.2, w / 2 + 0.2, -0.95, -0.3, -h / 2 - 0.75, -h / 2 - 0.28)
            for k, m in enumerate(('zielen', 'koral')):
                hull(m, [(-0.4 + k * 0.8 + dx, -0.62 + dy, -h / 2 - 0.3) for dx in (-0.42, 0.42) for dy in (-0.3, 0.3)]
                     + [(-0.4 + k * 0.8, -0.66, -h / 2 + 0.22 + 0.12 * (k % 2))])


def roof3(W, D, ez, rise, mat='lupek', ov=1.3, sag=0.5, hip=0.0, rows=4, segs=3, seed=1, gable='tynk', over=None):
    """Old gabled roof, ridge along Y: stepped shingle courses with mended patches, a bell-cast at the eaves, a sagging
    ridge, half-hipped ends (hip = the share of the slope cut off), boards along the gables."""
    rr = random.Random(seed * 7 + 3)
    dark = {'lupek': 'lupek_l', 'dach': 'dach_l', 'dachowka': 'dachowka_l'}[mat]
    hw, hd = W / 2 + ov, D / 2 + (ov * 0.8 if over is None else over)
    drop = rise / (W / 2) * ov * 0.72
    zr, ze = ez + rise, ez - drop
    th = 1.0 - hip
    sg = [sag * (1 - (2 * k / segs - 1) ** 2) + rr.uniform(-0.08, 0.08) for k in range(segs + 1)]

    def p(s, t, k, up=0.0):
        y = -hd + 2 * hd * k / segs
        if t > th and k in (0, segs):
            y += (1 if k == 0 else -1) * (t - th) / max(hip, 1e-6) * hip * hw * 0.8
        bell = 0.55 * max(0.0, 0.3 - t) ** 2 / 0.09
        return (s * hw * (1 - t) + s * 0.25 * up, y, ze + (zr - ze) * t + bell - sg[k] * (0.35 + 0.65 * t) + up)

    ts = sorted({r / rows for r in range(rows + 1)} | ({th} if hip else set()))
    for s in (-1, 1):
        for r in range(len(ts) - 1):
            ta, tb = ts[r], ts[r + 1]
            for k in range(segs):
                m = dark if rr.random() < 0.3 else mat
                q = [p(s, ta, k, 0.34), p(s, ta, k + 1, 0.34), p(s, tb, k + 1, 0.06), p(s, tb, k, 0.06)]
                poly(m, q if s > 0 else q[::-1])
                q = [p(s, ta, k, -0.12), p(s, ta, k + 1, -0.12), p(s, ta, k + 1, 0.34), p(s, ta, k, 0.34)]
                poly(dark, q if s > 0 else q[::-1])
        q = [p(s, 0, 0, -0.1), p(s, 0, segs, -0.1), p(s, th, segs, -0.1), p(s, th, 0, -0.1)]
        poly('belki', q[::-1] if s > 0 else q)
    for k, e in ((0, -1), (segs, 1)):
        for s in (-1, 1):
            a, b_ = Vector(p(s, 0, k, 0.1)), Vector(p(s, th, k, 0.1))
            u, o, w = Vector((0, 0, 0.3)), Vector((0, e * 0.3, 0)), Vector((0, 0, 0.42))
            q = [a - w + o, b_ - w + o, b_ + u + o, a + u + o]
            poly('belki', q if (e < 0) == (s < 0) else q[::-1])
            q = [a - w, b_ - w, b_ - w + o, a - w + o]
            poly('belki', q if (e < 0) == (s < 0) else q[::-1])
            q = [a + u + o, b_ + u + o, b_ + u - o, a + u - o]
            poly('belki', q if (e < 0) == (s < 0) else q[::-1])
        if hip:
            q = [p(-1, th, k, 0.12), p(1, th, k, 0.12), p(1, 1, k, 0.1)]
            poly(dark, q if e < 0 else q[::-1])
        g = [(-W / 2, e * D / 2, ez - 0.1), (W / 2, e * D / 2, ez - 0.1)]
        xt = W / 2 * hip
        g += [(xt, e * D / 2, ez + rise * th - 0.25), (-xt, e * D / 2, ez + rise * th - 0.25)] if hip else [(0, e * D / 2, zr - 0.2)]
        if gable:
            poly(gable, g if e < 0 else g[::-1])
    for k in range(segs):
        a, b_, dn = Vector(p(1, 1, k, 0.5)), Vector(p(1, 1, k + 1, 0.5)), Vector((0, 0, 0.55))
        for s in (-1, 1):
            o = Vector((s * 0.45, 0, 0))
            q = [a - dn + o, b_ - dn + o, b_, a]
            poly('belki', q if s > 0 else q[::-1])
    return zr


def timbers(ww, h, z0, style, wins, shut, rr, boxes=False, flat=False):
    """The frame of one storey's face (outward -Y): rails, posts at the bays, braces by style, windows in the bays."""
    n = max(2, int(round(ww / 3.1)))
    if flat:       # a side to the next house: the frame painted flat
        board = lambda m, x0, x1, za, zb, d: quad(m, (x0, -0.1, za), (x1, -0.1, za), (x1, -0.1, zb), (x0, -0.1, zb))
    else:
        board = slat
    board('belki', -ww / 2, ww / 2, z0, z0 + 0.5, 0.28)
    board('belki', -ww / 2, ww / 2, z0 + h - 0.5, z0 + h, 0.28)
    for i in range(n + 1):
        if flat and i in (0, n):
            continue
        x = -ww / 2 + 0.3 + i * (ww - 0.6) / n
        board('belki', x - 0.28, x + 0.28, z0 + 0.5, z0 + h - 0.5, 0.24)
    bw = (ww - 0.6) / n
    for i in range(n):
        xa, xb = -ww / 2 + 0.6 + i * bw, -ww / 2 + i * bw + bw
        if i in wins:
            lit = rr.random() < 0.72
            win3((xa + xb) / 2, z0 + h * 0.54, min(1.7, bw - 1.0), h * 0.36, lit, shut if bw > 2.9 else None, boxes and lit)
        elif style == 'k':
            slope('belki', xa, z0 + 0.6, xb, z0 + h * 0.5)
            slope('belki', xb, z0 + h * 0.5, xa, z0 + h - 0.5)
        elif style == 'v':
            slope('belki', xa, z0 + 0.6, xb, z0 + h - 0.6) if i < n / 2 else slope('belki', xb, z0 + 0.6, xa, z0 + h - 0.6)
        else:
            board('belki', xa, xb, z0 + h * 0.5 - 0.18, z0 + h * 0.5 + 0.18, 0.2)
            slope('belki', xa, z0 + 0.5, xb, z0 + h * 0.5) if i % 2 else slope('belki', xb, z0 + 0.5, xa, z0 + h * 0.5)


def stone_face(ww, h, rr, k=0.5, m='kamien'):
    """Rubble on a stone ground floor (outward -Y): proud stones of other tones, quoins at the corners."""
    for _ in range(int(ww * h * 0.055 * k * 2)):
        x, z, w = rr.uniform(-ww / 2 + 1.2, ww / 2 - 1.2), rr.uniform(0.6, h - 0.7), rr.uniform(0.6, 1.1)
        hh = rr.uniform(0.3, 0.45)
        quad(rr.choice(('kamien2', 'k_dark', 'k_dark')), (x - w, -0.06, z - hh), (x + w * 0.9, -0.06, z - hh * 0.8),
             (x + w, -0.06, z + hh), (x - w * 0.8, -0.06, z + hh * 0.9))


def house3(c, rz, W, D, hs, wall='tynk', low='kamien', roofm='lupek', seed=1, z=DZ, lean=(0.0, 0.0), sag=0.6, jet=0.8,
           hip=0.0, pitch=0.72, style=('k', 'v'), shut='okiennice', side='y', doors='-y', door_x=None, chim=(0.28, 0.25),
           fwins=(0, 2), bwins=(0, 2), swins=(1,), boxes=True, low_wins=True, back_door=False, rows=4, lamp=True, gwin=True,
           bay=False, top_wall=None):
    """A crooked town house at c (its foot at z), the front (door) to local -Y: a stone or plank ground floor, one or two
    jettied timber storeys, each a little out of line, a sagging steep roof (side 'y': its gables front and back, 'x':
    its eaves). Every face is finished: the town is seen from the road, the lanes and the quay."""
    rr = random.Random(seed)
    H = sum(hs) + 0.5 * (len(hs) - 1)
    lx, ly = lean

    def bend(q):
        t = max(0.0, q.z) / H
        return (q.x + lx * t * t + 0.1 * math.sin(q.z * 0.6 + seed) * min(1, t * 3), q.y + ly * t * t, q.z)
    with warp((c[0], c[1], z), rz, bend):
        h1 = hs[0]
        shell(low, W, D, 0 if z == DZ else -0.4, h1)
        dx = -W / 4 if door_x is None else door_x
        for f, ww in (('-y', W), ('+y', W), ('-x', D), ('+x', D)):
            with on_face(W, D, f):
                slat('k_dark', -ww / 2 - 0.12, ww / 2 + 0.12, 0, 0.7, 0.14)
                if low.startswith('k'):
                    stone_face(ww, h1, rr)
                else:
                    for i in range(1, int(ww / 1.7)):
                        if rr.random() < 0.45:
                            x = -ww / 2 + i * 1.7
                            quad(rr.choice(('stare', 'drewno', 'szczelina')), (x - 0.13, -0.05, 0.7), (x + 0.13, -0.05, 0.7), (x + 0.13, -0.05, h1 - 0.1), (x - 0.13, -0.05, h1 - 0.1))
                    for s in (-1, 1):
                        slat('belki', s * ww / 2 - 0.4, s * ww / 2 + 0.4, 0, h1, 0.16)
                if f == doors:
                    door3(dx, lamp=lamp)
                    boxr('kamien2', dx - 1.9, dx + 1.9, -1.2, 0, 0, 0.22)
                    if low_wins:
                        win3(ww / 4 + 0.3 if dx < 0 else -ww / 4 - 0.3, 4.0, 1.9, 2.3, True, shut)
                elif f in ('-y', '+y'):
                    if back_door:
                        door3(ww / 5, 2.6, 5.2, lamp=False)
                    win3(-ww / 4, 4.0, 1.6, 1.9, rr.random() < 0.8, shut)
                elif rr.random() < 0.75:
                    win3(rr.uniform(-1, 1), 4.2, 1.3, 1.6, rr.random() < 0.6, None)
        zz, w, d = h1, W, D
        for i, h in enumerate(hs[1:]):
            w, d = w + 2 * jet * (0.55 if i else 1), d + 2 * jet
            with local((rr.uniform(-0.15, 0.15), rr.uniform(-0.1, 0.1), 0), rr.uniform(-0.022, 0.022)):
                for f, ww in ((doors, w if doors[1] == 'y' else d),):       # joist ends under the jetty
                    with on_face(w, d, f):
                        for k in range(4):
                            x = -ww / 2 + 1.0 + k * (ww - 2.0) / 3
                            wall_box('belki', x - 0.28, x + 0.28, 0.02, jet + 0.05, zz - 0.45, zz + 0.05)
                shell('belki', w, d, zz, zz + 0.5, bot='belki')
                wm = (top_wall or wall) if i else wall
                shell(wm, w - 0.12, d - 0.12, zz + 0.5, zz + 0.5 + h)
                for f, ww, ws in (('-y', w, fwins), ('+y', w, bwins), ('-x', d, swins), ('+x', d, swins)):
                    with on_face(w, d, f):
                        timbers(ww, h, zz + 0.5, style[i % len(style)], ws, shut, rr, boxes and f in ('-y', '+y') and i == 0, flat=f in ('-x', '+x') and doors[1] == 'y' and side == 'y')
                if bay and i == 0:        # an oriel on brackets over the door
                    with on_face(w, d, doors):
                        bz = zz + 0.9
                        hull(wall, [(sx * bw_, yy, zq) for sx in (-1, 1) for bw_, yy in ((1.9, 0), (1.3, -1.5)) for zq in (bz, bz + h - 1.6)])
                        hull('belki', [(sx * bw_, yy, bz) for sx in (-1, 1) for bw_, yy in ((2.0, 0), (1.4, -1.6))] + [(0, 0, bz - 2.0), (0, -0.4, bz - 1.4)])
                        hull(roofm, [(sx * bw_, yy, bz + h - 1.6) for sx in (-1, 1) for bw_, yy in ((2.3, 0), (1.6, -1.9))] + [(-1.4, 0, bz + h - 0.3), (1.4, 0, bz + h - 0.3)])
                        win3(0, bz + (h - 1.6) / 2, 1.9, (h - 1.6) * 0.66, True, None, y=-1.42)
            zz += 0.5 + h
        gm = top_wall or wall if len(hs) > 1 else low if low.startswith('st') else wall
        rw, rd = (w, d) if side == 'y' else (d, w)
        rise = rw * pitch
        with local((0, 0, 0), 0 if side == 'y' else math.pi / 2):
            roof3(rw, rd, zz, rise, roofm, sag=sag, hip=hip, seed=seed, gable=gm, rows=rows)
            for f in ('-y', '+y'):       # the gables' own frame and window
                with on_face(rw, rd, f):
                    t = 1 - hip
                    slat('belki', -rw * 0.27, rw * 0.27, zz + rise * 0.42, zz + rise * 0.42 + 0.4, 0.22)
                    slat('belki', -rw / 2, rw / 2, zz - 0.1, zz + 0.4, 0.26)
                    for s in (-1, 1):
                        slope('belki', s * rw * 0.12, zz + 0.4, s * rw * 0.2, zz + rise * 0.42)
                    if gwin:
                        win3(0, zz + rise * 0.21, 1.3, min(1.7, rise * 0.26), rr.random() < 0.75, None)
        if chim:
            cx, cy = chim[0] * w, chim[1] * d
            zt = zz + rise * (0.75 + 0.3)
            with local((cx, cy, 0), 0):
                shell('k_dark', 1.9, 1.7, zz, zt)
                shell('kamien', 2.4, 2.2, zt - 0.05, zt + 0.4, 'szczelina', 'kamien')
                shell('glina', 0.8, 0.8, zt + 0.4, zt + 1.3, 'szczelina')


def dormer(x, y, z, face, roofm='lupek', w=2.6):
    """A dormer standing out of a roof's slope (its window's sill at z)."""
    with local((x, y, z), {'-y': 0.0, '+x': math.pi / 2, '+y': math.pi, '-x': -math.pi / 2}[face]):
        boxr('tynk2', -w / 2, w / 2, 0, 3.4, -0.6, 2.4)
        slat('belki', -w / 2 - 0.1, w / 2 + 0.1, -0.5, -0.2, 0.2)
        win3(0, 1.05, 1.3, 1.6, True, None)
        for s in (-1, 1):
            hull(roofm, [(s * (w / 2 + 0.5), yy, 2.1 + d) for yy in (-0.7, 4.2) for d in (0, 0.25)] + [(0, yy, 3.9 + d) for yy in (-0.7, 4.2) for d in (0, 0.25)])
        poly('tynk2', [(-w / 2, 0, 2.3), (w / 2, 0, 2.3), (0, 0, 3.8)])


# ---------------------------------------------------------------- paving, terraces, wall
def cobbles(x0, x1, y0, y1, z, seed, sx=2.7, sy=1.8, mats=('bruk', 'bruk2', 'bruk', 'bruk', 'bruk2', 'k_dark'), keep=None, lift=None):
    """Rows of worn, uneven stones over a dark bed (tops only)."""
    rr = random.Random(seed)
    ny = max(1, int(round((y1 - y0) / sy)))
    dy = (y1 - y0) / ny
    for j in range(ny):
        x = x0 - (rr.uniform(0, sx) if j % 2 else 0)
        while x < x1 - 0.3:
            w = rr.uniform(0.72, 1.3) * sx
            a, b_ = max(x, x0), min(x + w, x1)
            x += w
            if b_ - a < 0.6:
                continue
            c = ((a + b_) / 2, y0 + (j + 0.5) * dy)
            if keep and not keep(*c):
                continue
            zz = z + rr.uniform(0.0, 0.07)
            g = 0.09
            e = [rr.uniform(0, 0.16) for _ in range(8)]
            za, zb = (zz + lift(y0 + j * dy), zz + lift(y0 + (j + 1) * dy)) if lift else (zz, zz)
            quad(rr.choice(mats), (a + g + e[0], y0 + j * dy + g + e[1], za), (b_ - g - e[2], y0 + j * dy + g + e[3], za),
                 (b_ - g - e[4], y0 + (j + 1) * dy - g - e[5], zb), (a + g + e[6], y0 + (j + 1) * dy - g - e[7], zb))


def np_interp(x, pts):
    if x <= pts[0][0]:
        return pts[0][1]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return pts[-1][1]


def bed(x0, x1, y0, y1, z):
    quad('k_dark', (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))


MARKET = (-20.0, 20.0, -88.0, -50.0)
TERRACES = ((-100.0, -21.0), (21.0, 85.0))     # x ranges; y from the wall to the lane
TY0, TY1 = -96.0, -72.0


def paving3():
    global G
    G = 'bruk'
    b0, b1 = DZ + 0.1, DZ + 0.17
    bed(-106.0, 89.0, -50.3, -42.2, b0)
    cobbles(-106.0, 89.0, -50.2, -42.3, b1, 31, 2.9, 1.95)
    x0, x1, y0, y1 = MARKET
    bed(x0, x1, y0, y1 - 0.3, b0)
    ax, ay = ANCHOR
    # the market: rows of stones, a ring of light flags round the anchor
    cobbles(x0, x1, y0, y1 - 0.4, b1, 32, 2.7, 1.85, keep=lambda x, y: math.hypot(x - ax, y - ay) > 8.6)
    for r0, r1, n, m in ((5.0, 6.7, 14, ('kamien2', 'kamien')), (6.85, 8.4, 18, ('bruk2', 'bruk'))):
        for k in range(n):
            a0, a1 = 2 * math.pi * (k + 0.06) / n, 2 * math.pi * (k + 0.94) / n
            quad(m[k % 2], (ax + r0 * math.cos(a0), ay + r0 * math.sin(a0), b1), (ax + r1 * math.cos(a0), ay + r1 * math.sin(a0), b1),
                 (ax + r1 * math.cos(a1), ay + r1 * math.sin(a1), b1), (ax + r0 * math.cos(a1), ay + r0 * math.sin(a1), b1))
    # the way in: through the gate out to the coast road, wheel flags in the middle
    rise = lambda y: float(np_interp(y, ((-104.0, 0.96), (-102.0, 0.94), (-100.0, 0.83), (-98.0, 0.72), (-96.0, 0.36), (-94.4, 0.03), (-93.6, 0.0))))
    for ya, yb in ((-104.0, -100.0), (-100.0, -98.0), (-98.0, -96.0), (-96.0, -94.4), (-94.4, y0)):      # up to the coast road's level
        quad('k_dark', (-5.4, ya, b0 + rise(ya)), (5.4, ya, b0 + rise(ya)), (5.4, yb, b0 + rise(yb)), (-5.4, yb, b0 + rise(yb)))
    cobbles(-5.4, 5.4, -104.0, y0, b1, 33, 2.4, 1.7, lift=rise)
    # the lane behind the front row, dirt between sparse stones
    rr = random.Random(34)
    for a, b_ in ((-100.0, -21.0), (21.0, 85.0)):
        for k in range(int((b_ - a) / 3.4)):
            x, y = a + (k + 0.5) * 3.4 + rr.uniform(-0.5, 0.5), rr.uniform(-71.0, -68.4)
            w, h = rr.uniform(0.8, 1.5), rr.uniform(0.6, 1.0)
            quad(rr.choice(('bruk', 'k_dark', 'bruk2')), (x - w, y - h, b0), (x + w, y - h * 0.8, b0), (x + w * 0.8, y + h, b0), (x - w * 0.9, y + h, b0))


def stone_run(a, b_, z0, z1, thick=1.6, seed=1, batter=0.35, cope=True, face=1, courses=2, step=5.0, ivy=False, tones=()):
    """A run of old rubble wall from a to b_: uneven stones by courses on the outer face, a rough coping. face +1: the
    seen side is to the left of a -> b_, 0: both sides. tones: large patches of other stone, every few fields one of
    them in turn."""
    rr = random.Random(seed)
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    d = b_ - a
    L = d.length
    n = max(1, int(round(L / step)))
    with local((a.x, a.y, 0), math.atan2(d.y, d.x)):
        for s in ((1, -1) if face == 0 else (face,)):
            for i in range(n):
                xa, xb = i * L / n, (i + 1) * L / n
                for c in range(courses):
                    za, zb = z0 + (z1 - z0) * c / courses, z0 + (z1 - z0) * (c + 1) / courses
                    ya = s * (thick / 2 + batter * (1 - c / courses))
                    yb = s * (thick / 2 + batter * (1 - (c + 1) / courses))
                    q = [(xa, ya, za), (xb, ya, za), (xb, yb, zb), (xa, yb, zb)]
                    m = rr.choice(('kamien', 'kamien', 'kamien', 'skala'))
                    if tones:
                        k = 2 * i + 3 * c + seed
                        m = tones[(k // 2 + c) % len(tones)] if k % 5 in (0, 2) else 'kamien'
                    poly(m, q if s < 0 else q[::-1])
                    if rr.random() < 0.7:       # proud stones
                        x, z, w, h = rr.uniform(xa + 0.8, xb - 0.8), rr.uniform(za + 0.5, zb - 0.4), rr.uniform(0.5, 1.0), rr.uniform(0.3, 0.5)
                        y = s * (abs(ya) + 0.02)
                        q = [(x - w, y, z - h), (x + w, y, z - h * 0.8), (x + w * 0.8, y, z + h), (x - w, y, z + h * 0.8)]
                        poly(rr.choice(('kamien2', 'k_dark', 'mech')), q if s < 0 else q[::-1])
        if ivy:           # ivy hanging over the coping
            s = face
            for i in range(n):
                if rr.random() < 0.5:
                    x, w = rr.uniform(1.5, L - 1.5), rr.uniform(1.2, 2.4)
                    for j in range(2):
                        dp = rr.uniform(1.4, 2.6) * (1 if j else 0.7)
                        rock('mech' if j else 'zielen', (x + j * w * 0.9, s * (thick / 2 + 0.35), z1 + 0.6 - dp * 0.75), (w, 0.55, dp), seed * 31 + i * 2 + j, 8)
        if cope:
            for i in range(n):
                xa, xb = i * L / n + 0.06, (i + 1) * L / n - 0.06
                h = rr.uniform(0.45, 0.95)
                boxr(('kamien2', 'kamien')[i % 2], xa, xb, -thick / 2 - 0.25, thick / 2 + 0.25, z1, z1 + h, (rr.uniform(-0.03, 0.03), rr.uniform(-0.02, 0.02), 0))


WALL = {'w': [(-19.5, -96.0), (-44.0, -97.2), (-70.0, -96.6), (-92.0, -95.0), (-101.5, -86.0), (-103.0, -70.0)],
        'e': [(21.5, -95.4), (44.0, -97.0), (68.0, -96.4), (80.0, -94.0), (86.5, -84.0), (88.0, -70.0)]}
STAIRS = (((-21.0, -81.0), (1, 0), 6.0), ((21.0, -81.0), (-1, 0), 6.0), ((-64.0, -72.0), (0, 1), 6.0), ((64.0, -72.0), (0, 1), 6.0))


def terraces():
    """Two terraces 3 over the market: the lawn and the walk before the second row, retaining walls, stairs, rails;
    the town wall round them."""
    global G
    G = 'taras'
    for k, (xa, xb) in enumerate(TERRACES):
        out = WALL['we'[k]]
        s = -1 if k == 0 else 1
        inner = xb if k == 0 else xa
        pts = [(inner, TY1), (inner, TY0)] + [(x, y) for x, y in out[1:]] + [(out[-1][0], TY1)]
        pts = [(x, y, TZ) for x, y in pts]
        poly('mech', pts if s > 0 else pts[::-1]) if False else None
        poly('murawa', pts[::-1] if k == 0 else pts)
        # the walk before the houses
        lo, hi = min(xa, xb) + (3.0 if k == 0 else 0), max(xa, xb) - (0 if k == 0 else 0)
        bed(lo, hi, -78.6, TY1 - 0.6, TZ + 0.08)
        cobbles(lo, hi, -78.6, TY1 - 0.7, TZ + 0.12, 41 + k, 3.0, 2.2)
        # retaining walls: to the lane (its stairs' gap) and to the market (its stairs' gap)
        gx = -64.0 if k == 0 else 64.0
        lane = sorted(((inner, gx - s * 3.0), (gx + s * 3.0, out[-1][0])), key=lambda q: abs(q[0]))
        for j, (p0, p1) in enumerate(lane):
            a, b_ = (p0, p1) if p0 > p1 else (p1, p0)
            stone_run((a, TY1), (b_, TY1), DZ, TZ + 0.1, 1.2, 50 + j + 4 * k, 0.25, courses=1, face=-1)
        for j, (p0, p1) in enumerate((((inner, TY1), (inner, -78.0)), ((inner, -84.0), (inner, -90.0)))):
            stone_run(p0, p1, DZ, TZ + 0.1, 1.2, 60 + j + 4 * k, 0.25, courses=1, face=(1 if k == 0 else -1))
        # the rail along the lane and the market
        rr = random.Random(70 + k)
        for a, b_ in ((inner, gx - s * 3.4), (gx + s * 3.4, out[-1][0] - s * 1.0)):
            n = max(2, int(abs(b_ - a) / 8.0))
            for i in range(n + 1):
                x = a + (b_ - a) * i / n
                with local((x, TY1, 0), 0):
                    shell('belki', 0.44, 0.44, TZ + 0.4, TZ + 3.1 + rr.uniform(-0.1, 0.15), 'belki')
                if i:
                    x0 = a + (b_ - a) * (i - 1) / n
                    beam('stare2', (x0, TY1, TZ + 2.8), (x, TY1, TZ + 2.8 + rr.uniform(-0.12, 0.12)), 0.2, 0.34)
    for (x, y), (dx, dy), w in STAIRS:         # four worn steps out of each terrace
        with local((x, y, 0), math.atan2(dy, dx)):
            for i in range(4):
                zt = TZ - (i + 1) * 0.6
                boxr(('kamien2', 'kamien')[i % 2], i * 1.15, (i + 1) * 1.15 + 0.08, -w / 2 + 0.05 * i, w / 2 - 0.04 * i, DZ, zt)
            for q in (-w / 2 - 0.6, w / 2 + 0.6):
                boxr('kamien', -0.4, 1.4, q - 0.6, q + 0.6, DZ, TZ + 1.4)
                boxr('kamien2', -0.6, 1.6, q - 0.8, q + 0.8, TZ + 1.4, TZ + 1.8)
    G = 'mur'
    for key, pts in WALL.items():
        for i, (a, b_) in enumerate(zip(pts, pts[1:])):
            f = 1 if key == 'w' else -1
            stone_run(a, b_, DZ - 0.6, TZ + 2.2, 1.8, 80 + i + (20 if key == 'e' else 0), 0.7, face=f, courses=2, step=5.5, ivy=True,
                      tones=('kamien2', 'skala', 'k_dark', 'kamien2', 'skala'))
            # the inner side over the lawn: a single course
            stone_run(a, b_, TZ - 0.1, TZ + 2.2, 1.8, 90 + i, 0.0, face=-f, courses=1, cope=False, step=9.0)
        for i, (x, y) in enumerate(pts[1:-1]):   # buttresses at the bends
            r = Vector((x, y + 60.0, 0)).normalized()
            with local((x, y, 0), math.atan2(r.y, r.x)):
                hull('kamien', [(xx, yy, zz) for yy in (-1.5, 1.5) for xx, zz in ((-1.0, DZ - 0.6), (3.4, DZ - 0.6), (2.6, DZ + 1.6), (0.9, TZ + 2.4), (-1.0, TZ + 2.4))])
                hull('kamien2', [(xx, yy, zz) for yy in (-1.7, 1.7) for xx, zz in ((-1.1, TZ + 2.4), (1.2, TZ + 2.4), (1.2, TZ + 2.8), (-1.1, TZ + 3.4))])
        x, y = pts[-1]                            # the wall's end: a low turret stump with a lantern
        cyl('kamien', (x, y, DZ - 0.6), 3.0, 8.6, 8, 2.5)
        cyl('kamien2', (x, y, DZ + 8.0), 2.9, 0.6, 8)
        beam('belki', (x, y, DZ + 8.6), (x, y, DZ + 11.0), 0.4)
        lantern((x, y, DZ + 11.6), 1.0, 220, 18)


# ---------------------------------------------------------------- the port gate
def tower_faces(hx, hy, z0, z1, batter, courses, rr, split=2):
    """A square masonry body by courses of uneven tones, narrowing upwards (local frame, centred)."""
    def ring(t):
        return hx + batter * (1 - t), hy + batter * (1 - t)
    for c in range(courses):
        t0, t1 = c / courses, (c + 1) / courses
        (ax, ay), (bx, by_) = ring(t0), ring(t1)
        za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
        for f in range(4):
            with local((0, 0, 0), f * math.pi / 2):
                w0, w1, y0, y1 = (ax, bx, ay, by_) if f % 2 == 0 else (ay, by_, ax, bx)
                off = rr.uniform(-0.3, 0.3)
                xs0, xs1 = [-w0, off * w0, w0], [-w1, off * w1, w1]
                for i in range(split):
                    poly(rr.choice(('kamien', 'kamien', 'kamien', 'kamien2', 'skala')), [(xs0[i], -y0, za), (xs0[i + 1], -y0, za), (xs1[i + 1], -y1, zb), (xs1[i], -y1, zb)])


def round_tower(x, y, r0, r1, z0, z1, courses, seed, n=8, mats=('kamien', 'kamien', 'kamien', 'kamien2', 'skala')):
    """A round (n-sided) masonry shaft, stones of uneven tones, every other course turned half a stone."""
    rr = random.Random(seed)
    for c in range(courses):
        t0, t1 = c / courses, (c + 1) / courses
        ra, rb = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
        za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + 0.5) / n, 2 * math.pi * (i + 1.5) / n
            m = rr.choice(mats(c / courses) if callable(mats) else mats)
            poly(m, [(x + ra * math.cos(a0), y + ra * math.sin(a0), za), (x + ra * math.cos(a1), y + ra * math.sin(a1), za),
                     (x + rb * math.cos(a1), y + rb * math.sin(a1), zb), (x + rb * math.cos(a0), y + rb * math.sin(a0), zb)])


def cone_roof(x, y, r, z, h, n=8, mat='lupek', seed=1, tip=0.0, rows=3):
    """A steep slate cone in stepped courses, its tip a little askew."""
    rr = random.Random(seed)
    dark = mat + '_l'
    for c in range(rows):
        t0, t1 = c / rows, (c + 1) / rows
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + 0.5) / n, 2 * math.pi * (i + 1.5) / n

            def p(t, a, up):
                rad = r * (1 - t) + 0.02 + up * 0.7
                return (x + tip * t + rad * math.cos(a), y + rad * math.sin(a), z + h * t ** 0.92 + up)
            poly(mat if rr.random() < 0.7 else dark, [p(t0, a0, 0.3), p(t0, a1, 0.3), p(t1, a1, 0.02), p(t1, a0, 0.02)])
            poly(dark, [p(t0, a0, -0.1), p(t0, a1, -0.1), p(t0, a1, 0.3), p(t0, a0, 0.3)])
    pts = [(x + r * math.cos(2 * math.pi * (i + 0.5) / n), y + r * math.sin(2 * math.pi * (i + 0.5) / n), z - 0.1) for i in range(n)]
    poly('belki', pts[::-1])


GATE = (0.0, -92.4)


def port_gate():
    """The Port Gate: an arch between two masonry piers and over it the stern of an old galleon, its windows lit (the
    harbour watch), three stern lanterns, the town's banners; a round watch turret west, a crooked toll lodge east."""
    global G
    G = 'brama'
    gx, gy = GATE
    rr = random.Random(131)
    with local((gx, gy, 0), 0):
        hp, z0, zs, R, dep = 5.5, DZ - 0.5, DZ + 6.2, 5.5, 4.6
        ztop = DZ + 13.4
        for s in (-1, 1):
            with local((s * 8.8, 0, 0), 0):
                tower_faces(3.0, dep, z0, ztop, 0.6, 5, rr)
            boxr('kamien2', s * 8.8 - 3.4, s * 8.8 + 3.4, -dep - 0.4, dep + 0.4, ztop, ztop + 0.7)
        n = 8
        ang = [math.pi * i / n for i in range(n + 1)]
        ri = lambda a, r: (r * math.cos(a), zs + (r * math.sin(a)) * 1.06)
        for i in range(n):
            a0, a1 = ang[i], ang[i + 1]
            for y, sg in ((-dep, -1), (dep, 1)):
                yy = y + sg * 0.35
                (xa, za), (xb, zb), (xc, zc), (xd, zd) = ri(a0, R), ri(a1, R), ri(a1, R + 1.5), ri(a0, R + 1.5)
                m = 'kamien2' if i % 2 else 'k_dark'
                q = [(xa, yy, za), (xd, yy, zd), (xc, yy, zc), (xb, yy, zb)]
                poly(m, q if sg < 0 else q[::-1])
                q = [(xd, yy, zd), (xd, y, zd), (xc, y, zc), (xc, yy, zc)]
                poly(m, q if sg < 0 else q[::-1])
                q = [(xd, y, zd), (xd, y, ztop + 0.7), (xc, y, ztop + 0.7), (xc, y, zc)]
                poly(rr.choice(('kamien', 'skala')), q if sg < 0 else q[::-1])
            (xa, za), (xb, zb) = ri(a0, R), ri(a1, R)
            q = [(xa, -dep - 0.35, za), (xb, -dep - 0.35, zb), (xb, dep + 0.35, zb), (xa, dep + 0.35, za)]
            poly('k_dark', q)
        prism('zloto', [(-0.9, 11.2 + DZ), (0.9, 11.2 + DZ), (1.2, 13.6 + DZ), (-1.2, 13.6 + DZ)], 0.5, mtx((0, -dep - 0.45, 0)))   # the keystone
        for k in range(5):          # the raised portcullis' teeth
            x = -3.6 + k * 1.8
            hull('metal', [(x + dx, -3.4 + dy, DZ + 12.0) for dx in (-0.18, 0.18) for dy in (-0.14, 0.14)] + [(x + dx, -3.4 + dy, DZ + 9.4 + abs(k - 2) * -0.55) for dx in (-0.18, 0.18) for dy in (-0.14, 0.14)] + [(x, -3.4, DZ + 8.7 - abs(k - 2) * 0.55)])
        # ---- the galleon's stern, its transom to the road, resting on two keel timbers
        kz = ztop + 0.7
        boxr('kadlub2', -7.6, 7.6, -dep + 0.3, dep - 0.3, kz - 0.7, kz + 1.6)      # the floor the hull lies on
        for s in (-1, 1):
            boxr('belki', s * 5.0 - 0.6, s * 5.0 + 0.6, -dep - 3.6, dep + 1.6, kz, kz + 1.1)
            beam('belki', (s * 7.6, -dep - 0.3, DZ + 8.6), (s * 5.0, -dep - 3.0, kz + 0.2), 0.6)
        def sec(y, w0, w1, zb, zt):
            return [(-w1, y, zt), (-w1 - 0.35, y, zt - (zt - zb) * 0.34), (-w0, y, zb + (zt - zb) * 0.36), (-w0 * 0.72, y, zb), (w0 * 0.72, y, zb),
                    (w0, y, zb + (zt - zb) * 0.36), (w1 + 0.35, y, zt - (zt - zb) * 0.34), (w1, y, zt)]
        zb = kz + 1.0
        secs = [sec(-dep - 4.2, 8.6, 7.4, zb + 0.8, zb + 11.4), sec(-dep - 0.4, 9.0, 7.9, zb + 0.2, zb + 10.0), sec(dep + 0.6, 8.8, 8.0, zb, zb + 8.6)]
        loft(['pas', 'kadlub', 'kadlub2', 'kadlub2', 'kadlub2', 'kadlub', 'pas', 'poklad'], secs, caps=('kadlub', 'stare2'))
        for s in (-1, 1):        # wales along the sides, side windows
            for i, m, t in ((1, 'zloto', 0.3), (2, 'belki', 0.6)):
                j = i if s < 0 else 7 - i
                for q0, q1 in zip(secs, secs[1:]):
                    beam(m, Vector(q0[j]) + Vector((s * 0.05, 0, 0)), Vector(q1[j]) + Vector((s * 0.05, 0, 0)), t)
            for i in (0, 7):
                pass
            for q0, q1 in zip(secs, secs[1:]):
                j = 0 if s < 0 else 7
                a, b_ = Vector(q0[j]) + Vector((0, 0, 1.6)), Vector(q1[j]) + Vector((0, 0, 1.6))
                beam('belki', a, b_, 0.45)
                for t in (0.05, 0.5, 0.95):
                    c0 = a.lerp(b_, t)
                    beam('belki', c0 - Vector((0, 0, 1.6)), c0, 0.3)
            with local((s * 8.75, -dep + 1.6, zb + 5.0), s * math.pi / 2):
                win3(0, 0, 2.2, 2.4, True, None)
        ty = -dep - 4.2
        with local((0, ty, zb + 0.8), 0):       # the transom: the gallery, five lit lights, carving, the anchor
            for k in range(5):
                x = -5.6 + k * 2.8
                xs = x * 0.98
                wall_box('zloto', xs - 1.18, xs + 1.18, -0.3, 0.05, 4.2, 7.7)
                quad('okno', (xs - 0.92, -0.34, 4.5), (xs + 0.92, -0.34, 4.5), (xs + 0.92, -0.34, 7.4), (xs - 0.92, -0.34, 7.4))
                for zq in (5.4, 6.4):
                    quad('belki', (xs - 0.92, -0.38, zq), (xs + 0.92, -0.38, zq), (xs + 0.92, -0.38, zq + 0.13), (xs - 0.92, -0.38, zq + 0.13))
                quad('belki', (xs - 0.07, -0.39, 4.5), (xs + 0.07, -0.39, 4.5), (xs + 0.07, -0.39, 7.4), (xs - 0.07, -0.39, 7.4))
            boxr('belki', -8.6, 8.6, -1.9, 0.1, 2.7, 3.15)
            boxr('kadlub', -8.4, 8.4, -1.5, 0.1, 2.1, 2.7)
            boxr('zloto', -8.7, 8.7, -2.05, -1.65, 4.05, 4.3)
            for k in range(9):
                x = -8.3 + k * 16.6 / 8
                boxr('belki', x - 0.16, x + 0.16, -1.95, -1.7, 3.15, 4.05)
            boxr('pas', -8.0, 8.0, -0.12, 0.0, 8.0, 9.4)
            slat('zloto', -8.2, 8.2, 7.85, 8.15, 0.3)
            # the crest rail, two dolphins of carved scrolls either side, the golden shell
            prism('kadlub', [(-7.4, 10.4), (7.4, 10.4), (6.6, 11.8), (3.4, 12.6), (0, 13.6), (-3.4, 12.6), (-6.6, 11.8)], 0.7)
            for s in (-1, 1):
                beam('zloto', (s * 7.4, -0.45, 10.6), (s * 3.4, -0.45, 12.7), 0.3)
                beam('zloto', (s * 3.4, -0.45, 12.7), (0, -0.45, 13.7), 0.3)
            prism('zloto', [(0, 10.5), (1.5, 11.3), (1.75, 12.2), (0.9, 12.9), (0, 13.1), (-0.9, 12.9), (-1.75, 12.2), (-1.5, 11.3)], 0.3, mtx((0, -0.5, 0)))
            for k in range(3):
                a = (k - 1) * 0.55
                beam('braz', (0, -0.72, 10.7), (1.7 * math.sin(a), -0.72, 10.7 + 2.0 * math.cos(a)), 0.12)
        for k, (x, dz) in enumerate(((-6.6, 0.0), (0.0, 2.0), (6.6, 0.0))):       # stern lanterns
            z = zb + 13.2 + dz
            beam('metal', (x, ty + 0.3, z - 1.4 - (0 if k == 1 else 0.6)), (x, ty - 0.9, z - 0.8), 0.2)
            lantern((x, ty - 0.9, z), 1.25 if k == 1 else 1.0, 260, 20)
        log('drewno', (0, 1.0, zb + 8.8), (0, 1.0, zb + 21.0), 0.36, 6, 0.2)      # the mizzen's stump as the flagpole
        prism('sztandar', [(0, 0), (0, -3.4), (6.4, -2.6), (5.0, -1.7), (6.4, -0.6)], 0.12, mtx((0.2, 1.0, zb + 20.6), (0, 0, -0.35)))
        ell('zloto', (0, 1.0, zb + 21.2), (0.35, 0.35, 0.35), 6, 3)
        for s in (-1, 1):
            rope((s * 7.7, 0.6, zb + 10.6), (0, 1.0, zb + 18.0), 0.3, 0.12)
        # the inner side: a door out on a stair landing, two windows to the market
        with on_face(16.0, 2 * (dep + 0.6), '+y'):
            for x in (-4.6, 4.6):
                win3(x, zb + 4.8, 2.2, 2.6, True, 'okiennice')
            door((0, -0.05, zb + 0.4), '-y', 2.8, 5.2, lamp=False)
        # ---- banners and lanterns on the piers, both sides
        for y, sg in ((-dep - 0.7, -1), (dep + 0.7, 1)):
            for s in (-1, 1):
                x = s * 9.0
                if sg < 0:
                    boxr('belki', x - 1.9, x + 1.9, y - 0.2, y + 0.1, DZ + 11.6, DZ + 11.9)
                    prism('sztandar', [(-1.6, 0), (1.6, 0), (1.6, -5.4), (0, -6.6), (-1.6, -5.4)], 0.1, mtx((x, y - 0.1, DZ + 11.6)))
                    for sy in (-0.2,):
                        slat('zloto', x - 0.14, x + 0.14, DZ + 6.9, DZ + 9.8, 0.1, y - 0.12)
                        for q in (-1, 1):
                            beam('zloto', (x, y - 0.25, DZ + 6.9), (x + q * 0.95, y - 0.25, DZ + 7.9), 0.24)
                        cyl('zloto', (x, y - 0.15, DZ + 10.1), 0.4, 0.14, 6, rot=(math.pi / 2, 0, 0))
                xl = s * 6.3
                beam('metal', (xl, y + sg * -0.4, DZ + 8.2), (xl, y + sg * 1.3, DZ + 8.2), 0.18)
                lantern((xl, y + sg * 1.2, DZ + 7.2), 0.95, 260, 20)
        # ---- the west turret
        tx, ty_ = -16.2, 0.4
        round_tower(tx, ty_, 5.0, 4.3, DZ - 0.6, DZ + 17.0, 7, 141)
        cyl('kamien2', (tx, ty_, DZ + 16.6), 5.0, 0.7, 8, 5.2)
        for k in range(8):
            a = 2 * math.pi * k / 8
            with local((tx, ty_, 0), a - math.pi / 2):
                boxr('belki', -0.3, 0.3, 4.2, 5.4, DZ + 15.2, DZ + 16.6)
        round_tower(tx, ty_, 4.9, 4.9, DZ + 17.3, DZ + 22.0, 1, 142, mats=('tynk4',))
        for k in range(8):
            a = 2 * math.pi * k / 8
            with local((tx, ty_, 0), a + math.pi / 2):
                slat('belki', 1.65, 2.1, DZ + 17.3, DZ + 22.0, 0.2, -4.55)
                if k in (0, 2, 4, 6, 5):
                    win3(0, DZ + 19.7, 1.5, 2.2, True, None, y=-4.55)
                else:
                    slope('belki', -1.8, DZ + 17.5, 1.8, DZ + 21.8, d=4.75)
        cone_roof(tx, ty_, 6.2, DZ + 22.0, 10.0, seed=143, tip=0.7)
        beam('metal', (tx + 0.7, ty_, DZ + 31.6), (tx + 0.7, ty_, DZ + 34.4), 0.16)
        prism('metal', [(-1.5, -0.12), (0.9, -0.12), (0.9, -0.5), (1.9, 0.05), (0.9, 0.6), (0.9, 0.2), (-1.5, 0.2)], 0.1, mtx((tx + 0.7, ty_, DZ + 33.8), (0, 0, 0.5)))
        # ---- the east toll lodge: a crooked half-timbered box on a stone foot
    house3((gx + 17.0, gy + 0.6), 0.0, 8.0, 8.4, (7.0, 5.6), wall='tynk3', roofm='dachowka', seed=151, lean=(0.7, -0.2), hip=0.35, sag=0.4, fwins=(0, 1), bwins=(0, 1),
           swins=(1,), shut='okien2', chim=(0.2, 0.2), rows=4, pitch=0.8, door_x=-1.6, low_wins=False)
    with local((gx + 19.1, gy - 3.72, DZ), 0.0):       # the board of tolls and tides on the lodge's front
        boxr('belki', -1.5, 1.5, -0.2, 0.0, 1.7, 4.3)
        boxr('deski', -1.35, 1.35, -0.26, -0.18, 1.85, 4.15)
        boxr('lupek', -1.7, 1.7, -0.6, 0.0, 4.3, 4.55)
        for k in range(4):
            quad('papier', (-1.2 + k * 0.63, -0.29, 2.6 + 0.18 * (k % 2)), (-0.72 + k * 0.63, -0.29, 2.6 + 0.18 * (k % 2)), (-0.72 + k * 0.63, -0.29, 3.4 + 0.18 * (k % 2)), (-1.2 + k * 0.63, -0.29, 3.4 + 0.18 * (k % 2)))
    with local((-24.0, -99.1, DZ), 0.0):       # an old boat keel up under the wall, oars against it
        hull('kadlub', [(x, sy * w, 0.0) for x, w in ((-3.6, 0.9), (-1.6, 1.8), (1.4, 1.8)) for sy in (-1, 1)] + [(4.4, 0, 0.2), (3.9, 0, 1.1)]
             + [(x, sy * w, h) for x, w, h in ((-3.4, 0.5, 1.3), (-1.0, 0.7, 1.9), (1.6, 0.6, 1.8)) for sy in (-1, 1)])
        beam('belki', (-3.5, 0, 1.4), (-0.8, 0, 2.0), 0.26)
        beam('belki', (-0.8, 0, 2.0), (4.2, 0, 1.3), 0.26)
        for sy in (-1, 1):
            beam('pas', (-3.5, sy * 0.98, 0.45), (1.4, sy * 1.86, 0.45), 0.3, 0.16)
        for x in (-2.6, -1.2):
            beam('stare', (x, 0.9, 0.6), (x + 1.0, 1.4, 7.4), 0.2)
            boxr('stare', x + 0.6, x + 1.3, 1.3, 1.5, 6.0, 8.2)
    for bx, by_, s in ((-30.4, -99.3, 1.0), (-32.3, -98.9, 0.85)):
        barrel3((bx, by_, DZ), s)


# ---------------------------------------------------------------- the market's anchor, the lighthouse
ANCHOR = (0.0, -77.0)


def great_anchor():
    """The focal monument: the great rusted anchor of the town's first ship, twelve studs tall, leaning out of a mound
    of sea rock on a stepped plinth, its chain wound round it to four bollards, its stock broken short, lanterns."""
    global G
    G = 'pomnik'
    ax, ay = ANCHOR
    with local((ax, ay, DZ), 0):
        cyl('kamien2', (0, 0, 0), 4.7, 0.6, 8)
        cyl('kamien', (0, 0, 0.6), 3.9, 0.6, 8)
        cyl('k_dark', (0, 0, 1.2), 3.2, 1.5, 8, 2.9)
        cyl('kamien2', (0, 0, 2.7), 3.3, 0.35, 8)
        for k in range(8):            # bronze plates of ships' names
            if k % 2 == 0:
                with local((0, 0, 0), 2 * math.pi * k / 8):
                    wall_box('braz', -0.8, 0.8, -3.02, -2.7, 1.45, 2.45)
        for k, (x, y, s) in enumerate(((-1.4, 0.4, 1.5), (1.3, -0.5, 1.6), (0.1, 0.9, 1.3), (0.3, -1.2, 1.1))):
            rock(('skala', 'skala2')[k % 2], (x, y, 3.2), (s, s * 0.9, 1.0), 900 + k, 9, flat=0.4)
        with local((0.2, 0, 4.0), 0.28, 1.0):
            XF.append(X() @ mtx((0, 0, 0), (0.0, 0.17, 0)))
            log('rdza', (0, 0, -0.4), (0, 0, 10.6), 0.62, 6, 0.42)                 # the shank
            for s in (-1, 1):                                                      # curved arms, the flukes
                pts = [(0, -0.2), (1.7, 0.2), (3.1, 1.2), (4.0, 2.7)]
                for (xa, za), (xb, zb) in zip(pts, pts[1:]):
                    beam('rdza', (s * xa, 0, za), (s * xb, 0, zb), 0.85, 0.75)
                hull('metal', [(s * 3.0, sy * 1.15, 2.0) for sy in (-1, 1)] + [(s * 3.5, sy * 1.15, 1.7) for sy in (-1, 1)] + [(s * 4.4, 0, 4.4), (s * 3.9, 0, 4.2), (s * 3.2, 0, 1.4)])
            hull('rdza', [(sx * 0.9, sy * 0.5, zz) for sx in (-1, 1) for sy in (-1, 1) for zz in (-0.5, 0.35)] + [(0, 0, -1.2)])
            log('stare', (0, -0.6, 9.2), (0, 2.6, 9.5), 0.55, 6, 0.3)              # the stock, one half of it left
            for yy in (0.7, 1.7):
                beam('metal', (0, yy - 0.12, 9.35), (0, yy + 0.12, 9.36), 1.05)
            for k in range(8):                                                     # the ring
                a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
                beam('metal', (1.05 * math.cos(a0), 0, 11.6 + 1.05 * math.sin(a0)), (1.05 * math.cos(a1), 0, 11.6 + 1.05 * math.sin(a1)), 0.3)
            for k in range(7):                                                     # the chain wound down the shank
                a = k * 1.35
                a1 = a + 1.35
                beam('metal' if k % 2 else 'rdza', (0.75 * math.cos(a), 0.75 * math.sin(a), 8.4 - k * 0.62), (0.75 * math.cos(a1), 0.75 * math.sin(a1), 8.4 - (k + 1) * 0.62), 0.3, 0.42)
            XF.pop()
        for k in range(4):            # four old bollards, chains sagging from them to the plinth, two lanterns
            a = math.pi / 4 + k * math.pi / 2
            x, y = 6.0 * math.cos(a), 6.0 * math.sin(a)
            with local((x, y, 0), 0):
                cyl('metal', (0, 0, 0), 0.6, 1.7, 6, 0.48)
                cyl('metal', (0, 0, 1.7), 0.75, 0.35, 6, 0.4)
            p0, p1 = Vector((x, y, 1.6)), Vector((3.0 * math.cos(a), 3.0 * math.sin(a), 2.7))
            at_ = lambda t: p0.lerp(p1, t) - Vector((0, 0, 0.62 * 4 * t * (1 - t)))
            for j in range(4):        # four thin iron links, lying and standing in turn
                u, v = at_(j / 4 - (0.03 if j else 0)), at_((j + 1) / 4 + (0.03 if j < 3 else 0))
                w, h = ((v - u).cross(Vector((0, 0, 1))).normalized(), (v - u).cross((v - u).cross(Vector((0, 0, 1)))).normalized())
                if j % 2:
                    w, h = h, w
                hull('metal', [e + q for e in (u, v) for q in (w * 0.14, w * -0.14, h * 0.1)])
        for s in (-1, 1):
            beam('metal', (s * 2.9, 0, 3.0), (s * 2.9, 0, 5.2), 0.2)
            lantern((s * 2.9, 0, 5.8), 0.85, 240, 18)
        coil((1.6, -2.3, 3.05), 0.8)


def lighthouse3():
    """The old harbour light: a battered tower of weathered grey stone on its cape, the limewash flaked to patches, a mossy
    foot, iron bands, a buttress to the sea, a slated keeper's lean-to, a rusted gallery round the lamp."""
    global G
    G = 'latarnia'
    cx, cy = LH[0] + 38.0, LH[1]
    rr = random.Random(77)
    cyl('kamien', (cx, cy, CAPE_Z - 0.9), 8.4, 0.9, 9, 8.1)
    rock('skala2', (cx, cy, 2.0), (11.0, 10.6, 4.7), 71, 18, flat=0.9)
    boxr('kamien2', cx - 6.9, cx - 3.0, cy - 9.4, cy - 3.4, CAPE_Z - 1.2, CAPE_Z)
    boxr('kamien', cx - 6.7, cx - 3.2, cy - 9.2, cy - 3.6, 0.0, CAPE_Z - 1.2)
    for k in range(11):
        a = 2 * math.pi * k / 11 + rr.uniform(-0.15, 0.15)
        d = rr.uniform(8.8, 10.6)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        if y < cy - 2 and x < cx - 2.5:
            continue
        h = rr.uniform(5.0, 7.6) * (0.7 if y > cy + 5 else 1.0)
        rock('skala' if k % 2 else 'skala2', (x, y, h * 0.5 - 0.6), (rr.uniform(3.8, 6.2), rr.uniform(3.4, 5.2), h), 400 + k, 13, flat=0.6)
    for k in range(6):
        a, d = rr.uniform(0.5, 2.6), rr.uniform(11.0, 16.0)
        rock('skala2' if k % 2 else 'skala', (cx + d * math.cos(a), cy + d * math.sin(a), 0.2), (rr.uniform(1.6, 3.6), rr.uniform(1.6, 3.0), rr.uniform(1.4, 2.8)), 500 + k, 10, flat=0.4)
    for k in range(3):
        a = rr.uniform(0, 6.28)
        rock('mech', (cx + 9.7 * math.cos(a), cy + 9.7 * math.sin(a), 0.2), (2.4, 1.7, 0.7), 600 + k, 9, flat=0.3)
    z = CAPE_Z
    N = 9
    round_tower(cx, cy, 5.9, 5.0, z - 0.3, z + 4.6, 2, 171, N, ('k_dark', 'skala', 'kamien', 'mech'))
    cyl('kamien2', (cx, cy, z + 4.6), 5.25, 0.5, N, 4.7)
    top = z + 24.6
    # the shaft: grey stone below, rags of limewash higher, darker streaks under the gallery
    round_tower(cx, cy, 4.6, 3.35, z + 5.1, top, 8, 172, N,
                lambda t: ('kamien', 'skala', 'kamien', 'k_dark') if t < 0.35 else ('kamien', 'kamien2', 'tynk2', 'kamien') if t < 0.8 else ('k_dark', 'skala', 'kamien'))
    for zz in (z + 11.4, z + 18.6):
        t = (zz - z - 5.1) / 19.5
        r = 4.6 - 1.25 * t + 0.1
        band('rdza', (cx, cy, zz), r, 0.5, N)
    hull('skala', [(cx + 2.4, cy + s * 1.3, zz) for s in (-1, 1) for zz in (z - 1, z + 13)] + [(cx + 8.0, cy + s * 1.6, z - 1.0) for s in (-1, 1)] + [(cx + 6.6, cy + s * 1.4, z + 4.4) for s in (-1, 1)])
    with local((cx, cy, 0), math.radians(-42)):
        door((0, -5.5, z), '-y', 2.6, 4.2, lamp=True)
        boxr('kamien2', -2.0, 2.0, -7.0, -5.2, z - 0.3, z + 0.15)
    with local((cx, cy, 0), math.radians(62)):         # the keeper's lean-to on the land side
        pass
    for a, h in ((0.3, 14.0), (2.5, 18.5), (4.1, 23.0), (1.4, 27.0), (5.6, 20.0)):
        r = 4.6 - 1.25 * (h - z - 5.1) / 19.5
        with local((cx, cy, 0), a):
            win3(0, h, 0.9, 1.8, True, None, y=-r + 0.25)
    for k in range(N):
        with local((cx, cy, 0), 2 * math.pi * (k + 0.5) / N):
            hull('k_dark', [(sx * 0.4, yy, zz) for sx in (-1, 1) for yy, zz in ((3.1, top - 1.6), (3.1, top), (4.7, top), (4.7, top - 0.5))])
    cyl('kamien', (cx, cy, top), 5.0, 0.6, N, 5.0)
    for k in range(N):
        a, a2 = 2 * math.pi * k / N, 2 * math.pi * (k + 1) / N
        p = lambda an, zz: (cx + 4.7 * math.cos(an), cy + 4.7 * math.sin(an), zz)
        beam('rdza', p(a, top + 0.6), p(a, top + 2.5), 0.16)
        beam('rdza', p(a, top + 2.5), p(a2, top + 2.5), 0.2)
    lz = top + 0.6
    cyl('k_dark', (cx, cy, lz), 3.1, 0.9, N, 3.0)
    cyl('latarnia', (cx, cy, lz + 0.9), 2.4, 3.9, N, 2.4)
    for k in range(N):
        a = 2 * math.pi * k / N
        beam('metal', (cx + 2.62 * math.cos(a), cy + 2.62 * math.sin(a), lz + 0.8), (cx + 2.62 * math.cos(a), cy + 2.62 * math.sin(a), lz + 4.8), 0.24)
    cyl('metal', (cx, cy, lz + 2.7), 2.7, 0.2, N)
    cyl('metal', (cx, cy, lz + 4.7), 3.3, 0.4, N, 3.3)
    cone_roof(cx, cy, 3.7, lz + 5.1, 4.0, N, 'lupek', 173, rows=2)
    ell('rdza', (cx, cy, lz + 9.4), (0.45, 0.45, 0.45), 6, 3)
    beam('metal', (cx, cy, lz + 9.0), (cx, cy, lz + 11.4), 0.14)
    prism('metal', [(-1.4, -0.15), (0.9, -0.15), (0.9, -0.45), (1.6, 0.0), (0.9, 0.45), (0.9, 0.15), (-1.4, 0.15)], 0.08, mtx((cx, cy, lz + 11.0), (0, 0, 0.6)))
    LIGHTS.append((tuple(P((cx, cy, lz + 2.8))), 6000, 160, (1.0, 0.78, 0.45)))
    # stairs from the promenade's end up to the platform, as v02
    sx0, sx1 = cx - 11.0, cx - 6.7
    sy0, sy1 = cy - 9.2, cy - 5.4
    n = 8
    for k in range(n):
        xa = sx0 + k * (sx1 - sx0) / n
        zt = DZ + (CAPE_Z - DZ) * (k + 1) / n
        boxr('kamien2' if k % 2 else 'kamien', xa, xa + (sx1 - sx0) / n + 0.05, sy0 - 0.3, sy1 + 0.3, zt - 1.3, zt)
    for k, x in enumerate((sx0 + 0.3, sx0 + 2.5, sx1 - 0.2)):
        zb = DZ + (CAPE_Z - DZ) * max(0.0, (x - sx0)) / (sx1 - sx0)
        cyl('belki', (x, sy1 + 0.1, zb), 0.24, 2.8, 5, 0.2)
        if k:
            px = (sx0 + 0.3, sx0 + 2.5)[k - 1]
            rope((px, sy1 + 0.1, DZ + (CAPE_Z - DZ) * (px - sx0) / (sx1 - sx0) + 2.5), (x, sy1 + 0.1, zb + 2.5), 0.3, 0.13)
    with local((0, 0, CAPE_Z - DZ), 0):
        lamp_post(cx - 3.7, cy - 4.0 - 3.4, 7.0, (0, 1))
    boxr('belki', cx + 2.5, cx + 6.5, cy + 5.6, cy + 6.2, CAPE_Z, CAPE_Z + 1.2)
    boxr('stare', cx + 2.3, cx + 6.7, cy + 5.2, cy + 6.6, CAPE_Z + 1.2, CAPE_Z + 1.5)
    barrel((cx + 5.6, cy - 5.4, CAPE_Z), 0.85)


# ---------------------------------------------------------------- the houses
N_, S_, E_, W_ = math.pi, 0.0, math.pi / 2, -math.pi / 2     # the front to +Y (the sea), -Y (the road), +X, -X
# name, centre, rz, W, D, storeys, options. The front row keeps v02's places, sizes and doors.
FRONT = [
    ('dom3', (-74.0, -56.0), N_, 9.0, 9.0, (7.2, 6.4), dict(wall='tynk4', roofm='lupek', seed=72, lean=(0.5, 0.2), hip=0.3, back_door=True)),
    ('dom4', (-53.0, -56.0), N_, 10.0, 9.0, (7.2, 6.0), dict(wall='tynk3', roofm='dachowka', low='stare2', seed=73, side='x', sag=0.9, pitch=0.66, lean=(-0.4, 0.1), shut='okien2')),
    ('dom5', (44.0, -56.0), N_, 9.0, 9.0, (7.0, 6.0, 5.4), dict(wall='tynk', top_wall='tynk3', roofm='dach', low='stare2', seed=75, lean=(0.9, 0.0), jet=0.5, hip=0.25, shut='okien3', back_door=True)),
    ('dom6', (57.0, -56.6), N_, 10.0, 10.0, (7.4, 6.8), dict(wall='tynk5', roofm='lupek', seed=76, lean=(-0.6, 0.0), door_x=-2.4, sag=0.9, bay=True)),
]
BACK = [      # on the terraces, z TZ
    ('dom9', (-88.5, -84.6), N_ + 0.06, 10.0, 9.0, (6.6, 6.0), dict(wall='tynk5', roofm='dach', seed=91, side='x', sag=1.0, lean=(-0.5, 0.0), pitch=0.8)),
    ('dom10', (-73.0, -84.0), N_ - 0.05, 8.6, 9.6, (7.4, 6.8), dict(wall='tynk', roofm='dachowka', low='stare2', seed=92, lean=(0.8, -0.3), hip=0.3, pitch=0.9, shut='okien3')),
    ('dom11', (-56.5, -85.0), N_ + 0.04, 10.4, 9.0, (6.6, 6.2), dict(wall='tynk3', roofm='lupek', seed=93, sag=1.0, lean=(0.5, 0.3), shut='okien2', bay=True)),
    ('dom12', (-41.0, -84.0), N_ - 0.08, 9.0, 9.6, (6.8, 6.2), dict(wall='tynk4', roofm='dach', seed=94, hip=0.4, lean=(-0.8, 0.0), low='stare2')),
    ('dom7', (-28.0, -84.4), E_, 9.4, 9.6, (6.8, 6.2, 5.0), dict(wall='tynk', top_wall='tynk', roofm='dachowka', seed=78, sag=0.7, lean=(0.5, 0.2), jet=0.6, door_x=3.0)),
    ('dom8', (28.0, -84.4), W_, 9.4, 9.6, (6.8, 6.4), dict(wall='tynk5', roofm='lupek', seed=79, sag=0.9, lean=(-0.6, 0.2), hip=0.3, shut='okien2', door_x=-3.0)),
    ('dom13', (42.5, -84.6), N_ + 0.07, 9.0, 9.6, (7.2, 6.6), dict(wall='tynk3', roofm='dach', low='stare2', seed=95, lean=(0.8, 0.2), pitch=0.85)),
    ('dom14', (57.5, -84.6), N_ - 0.04, 11.0, 9.0, (6.6, 6.0), dict(wall='tynk4', roofm='dachowka', seed=96, side='x', sag=1.1, lean=(0.3, -0.2), pitch=0.78, shut='okien3')),
    ('dom15', (74.0, -83.6), N_ + 0.1, 9.4, 9.4, (6.8, 6.2), dict(wall='tynk', roofm='lupek', seed=97, lean=(-0.8, 0.0), hip=0.35, sag=0.8, bay=True)),
]


def lamp3(x, y, z, arm=(0, 1)):
    with local((x, y, z), math.atan2(arm[1], arm[0])):
        shell('belki', 0.7, 0.7, 0, 7.4, 'belki')
        beam('belki', (0, 0, 7.0), (2.0, 0, 7.1), 0.3)
        beam('belki', (0, 0, 5.8), (1.0, 0, 7.0), 0.22)
        lantern3(1.8, 0, 6.0, 0.95, watts=200, rng=18)


def line_of_flags(a, b_, sag, n, seed=1):
    """Pennants on a line across a street."""
    a, b_ = Vector(a), Vector(b_)
    p = lambda t: a.lerp(b_, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
    d = (b_ - a).normalized()
    ms = ('sztandar', 'plotno', 'czerwien', 'ochra')
    for k in range(4):
        beam('lina', p(k / 4), p((k + 1) / 4), 0.1)
    for k in range(n):
        q = p((k + 0.5) / n)
        for s in (0, 1):
            pts = [q - d * 0.55, q + d * 0.55, q - Vector((0, 0, 1.5))]
            poly(ms[k % 4], pts if s else pts[::-1])


def town3():
    global G
    paving3()
    terraces()
    port_gate()
    great_anchor()
    lighthouse3()
    breakwater()
    for name, c, rz, W, D, hs, o in FRONT:
        G = name
        house3(c, rz, W, D, hs, z=DZ, **o)
    for name, c, rz, W, D, hs, o in BACK:
        G = name
        house3(c, rz, W, D, hs, z=TZ, **{'boxes': False, 'rows': 4, **o})
    tavern((-31.0, -58.6), N_, lambda: (
        house3((0, 0), 0, 16.0, 12.0, (8.0, 7.0, 5.2), z=DZ, wall='tynk', top_wall='tynk3', roofm='dachowka', side='x', seed=51, sag=1.1, lean=(0.5, 0.3),
               fwins=(0, 2, 4), bwins=(1, 3), swins=(1,), pitch=0.62, jet=0.7, rows=5, back_door=True, gwin=True, low_wins=False),
        house3((11.8, 1.2), 0, 7.4, 9.0, (6.2,), z=DZ, wall='stare', low='stare2', roofm='dach', seed=52, sag=0.6, chim=None, lamp=False, pitch=0.62, rows=3),
        [dormer(x, -5.6, DZ + 8.0 + 0.5 + 7.0 + 0.5 + 5.2 + 0.9, '-y', 'dachowka') for x in (-4.2, 4.2)]))
    harbourmaster((28.0, -56.8), N_, lambda: house3((0, 0), 0, 11.0, 10.0, (7.6, 6.8), z=DZ, wall='tynk', roofm='dachowka', seed=61, sag=0.0, pitch=0.62, jet=0.7, lean=(0, 0), hip=0.0,
                                                 shut='okiennice', back_door=True))
    G = 'magazyn3'
    with at((-92.0, -57.5), N_):
        warehouse((0, 0), 14.0, 12.0, H=10.0, roofm='lupek', seed=71, hoist=False, old=True)
    G = 'magazyn4'
    with at((73.5, -57.5), N_):
        warehouse((0, 0), 12.0, 11.0, H=9.0, roofm='dach', seed=77, hoist=False, old=True)
    G = 'targ'
    stall((-11.5, -56.0), FACE['+x'], 'przyprawy', ('ochra', 'plotno'))
    stall((-11.5, -64.5), FACE['+x'], 'tkaniny', ('czerwien', 'plotno'))
    stall((-11.5, -72.0), FACE['+x'], 'ceramika', ('zielen', 'plotno'))
    stall((11.5, -58.0), FACE['-x'], 'muszle', ('sztandar', 'plotno'))
    stall((11.5, -67.0), FACE['-x'], 'nawigacja', ('czerwien', 'plotno2'))
    well((12.2, -74.8))
    G = 'drobiazgi'
    for x, y, arm in ((-63.5, -49.6, (0, 1)), (-17.0, -49.6, (0, 1)), (17.0, -49.6, (0, 1)), (50.5, -49.6, (0, 1))):
        lamp3(x, y, DZ, arm)
    for x, y, arm in ((-18.6, -87.0, (1, 0)), ):
        lamp3(x, y, DZ, arm)
    for x, arm in ((-80.6, (0, 1)), (-48.6, (0, 1)), (50.0, (0, 1)), (82.0, (0, 1))):
        lamp3(x, -79.4, TZ, arm)
    line_of_flags((-19.8, -66.0, DZ + 16.5), (21.0, -62.0, DZ + 15.0), 3.2, 12)
    line_of_flags((-23.0, -80.0, TZ + 12.5), (23.0, -81.0, TZ + 12.0), 2.4, 13)
    rr = random.Random(9)
    # the lane's and the market's odds and ends: barrels, crates, sacks, a cart by the gate, nets drying on the terrace
    for x, y, z, s in ((-18.2, -52.6, DZ, 1.0), (-16.6, -53.6, DZ, 0.85), (18.4, -73.6, DZ, 1.0), (18.8, -75.6, DZ, 0.9), (-46.4, -64.4, DZ, 1.0), (36.2, -64.0, DZ, 1.0),
                       (-66.8, -63.6, DZ, 0.95), (50.6, -63.8, DZ, 1.0), (-83.4, -92.0, TZ, 1.0), (35.0, -91.0, TZ, 0.95)):
        barrel3((x, y, z), s)
    for x, y, z, s, r in ((17.6, -53.4, DZ, 1.1, 0.2), (18.4, -55.4, DZ, 0.9, 0.7), (17.8, -53.6, DZ + 1.95, 0.8, 0.5), (-18.4, -75.0, DZ, 1.1, 0.3), (-44.0, -64.6, DZ, 1.1, 0.1),
                          (-65.0, -93.0, TZ, 1.0, 0.4), (66.4, -91.4, TZ, 1.1, 0.2)):
        crate_((x, y, z), s, r)
    for x, y, r in ((-18.0, -60.6, 0.4), (18.2, -62.4, 1.2), (18.6, -63.8, 0.2)):
        sack((x, y, DZ), r, 1.1)
    with local((16.9, -70.4, DZ), -0.35):       # a hand cart
        boxr('deski', -1.4, 1.4, -2.0, 2.0, 1.3, 1.6)
        for s in (-1, 1):
            boxr('belki', s * 1.4 - 0.1, s * 1.4 + 0.1, -2.0, 2.0, 1.6, 2.2)
            cyl('drewno', (s * 1.6, 0.4, 1.2), 1.2, 0.25, 8, rot=(0, math.pi / 2, 0))
            beam('belki', (s * 0.7, -2.0, 1.5), (s * 0.7, -4.2, 0.4), 0.16)
        barrel3((-0.5, 0.6, 1.6), 0.7)
        barrel3((0.6, -0.8, 1.6), 0.65)
    for x, m in ((-49.4, 'plotno'), (65.6, 'plotno2')):          # washing between the houses of the second row
        y = -86.0
        a, b_ = (x - 2.6, y, TZ + 9.0), (x + 2.6, y + 0.6, TZ + 8.6)
        rope(a, b_, 0.4, 0.1)
        for k in range(3):
            xx = x - 1.8 + k * 1.4
            for q in (0, 1):
                pts = [(xx, y + 0.2, TZ + 8.7), (xx + 1.1, y + 0.3, TZ + 8.6), (xx + 1.0, y + 0.3, TZ + 6.6 + 0.4 * (k % 2)), (xx + 0.1, y + 0.2, TZ + 6.6)]
                poly((m, 'tynk4', 'ochra')[k], pts if q else pts[::-1])
    for k in range(9):            # tufts and shrubs along the gardens inside the wall
        x = rr.choice((-1, 1)) * rr.uniform(26, 78)
        rock('zielen', (x, -93.2 + rr.uniform(-0.6, 0.6), TZ + 0.5), (rr.uniform(1.2, 2.2), rr.uniform(0.9, 1.4), rr.uniform(0.9, 1.6)), 960 + k, 9, flat=0.4)
    G = 'pomosty'


SHOTS3 = [
    ((15.0, -136.0, 14.5), (0.0, -78.0, 15.0), 22),           # (1) the way in: the coast road to the Port Gate
    ((-70.0, 165.0, 115.0), (4.0, -22.0, 0.0), 25),         # (2) 3/4 game camera from the sea
    ((5.5, -101.0, DZ + 6.0), (-1.0, -60.0, DZ + 8.0), 20),  # (3) through the gate: the market and the anchor
    ((2.0, -15.0, 330.0), (2.0, -15.0, 0.0), 30),             # (4) plan, orthographic
    ((-6.0, -46.0, DZ + 6.0), (6.0, -90.0, DZ + 9.0), 20),    # (5) from the pier's root back over the market
    ((-95.0, -75.0, TZ + 7.0), (-30.0, -78.0, TZ + 6.0), 20),  # (6) the terrace's walk
]


def main3():
    """v03: the town alone in the GLB; the harbour (v02) round it only in the renders."""
    global REF, VER
    REF = 'world_fog_harbor_town_01'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    town3()
    sc = bpy.context.scene
    model = bpy.data.collections.new('port_miasto')
    sc.collection.children.link(model)
    objs = build_objects('port_', PAL, model)
    mk = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)], 'LIGHTS', len(LIGHTS))
    for o in objs:
        print('   %-28s %6d  mats %d' % (o.name, tris([o]), len(o.data.materials)))
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs + [mk]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mk
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True, export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    for p, w, r, col in LIGHTS:
        print('LIGHT (%.1f, %.1f, %.1f) %d %d' % (p[0], p[1], p[2], w, r))
    if RENDER:
        mk.hide_render = True
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_all(town=False)
        build_objects('port_ctx_', PAL, ctxc)
        context_scene(ctxc)
        build_objects('ctx_', {**CTX, **PAL}, ctxc)
        render_all()


def main():
    if VER not in ('v01', 'v02'):
        return main3()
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
