"""Zatoka Krabów v01 (swiat.zatoka-krabow): the crab cove of Wybrzeże Mgieł, a low-level hunting ground (lvl 10-16,
PLAN.md coast section, §9 "zatoka krabów", §10-11).

A sheltered rocky cove of about 138 x 122 studs including the shallow water: a crescent sandy beach held between two
rock horns and a ring of terraced sea cliffs with grass caps, a sand path in through a gully at the back (from the
land road). Wide open sand in the middle for crab packs. Giant crab burrows (sand mounds with dark sloping mouths,
spill and claw drag marks), mounds of shells, empty moults (one huge as the landmark of the cove), fish skeletons
(shells and bones only, no blood). An abandoned fishermen's camp half-taken by crabs on the east side: two boats
keel-up, a rotten boat on its side at the waterline, torn nets on a snapped pole, smashed lobster pots, a collapsed
drying rack with fish skeletons, a lean-to with its sailcloth fallen in, a cold fire ring, a burst barrel, a
warning plank with a claw nailed on (no text). A short broken jetty with a collapsed span and bare piles beyond.
West horn: a rock shelf with five tide pools. Offshore: three sea stacks and a natural rock arch in the shallows
off the east horn. Driftwood (a big uprooted trunk), kelp in the shallows and a wrack line on the beach, sea
anemones glowing teal and pink at dusk.

Units: 1 Blender unit = 1 stud. Origin: x 0 = cove axis, y 0 near the middle of the waterline, z 0 = water surface.
Land is -Y (the beach rises to z 3 = DZ at its back, the gully path leaves at y -70), the open sea +Y.
Blender Z up, GLB Y up (game: x, z, -y). Flat colours, one material per colour (coast palette from Port Mgieł).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--pct 100]

Writes <ver>.glb (all meshes share the origin; emissive faces in separate `*_swiatlo` meshes; marker cube
`world_crab_cove_01__ref`) and <ver>_1.png (approach down the gully), <ver>_2.png (3/4 game camera from the sea),
<ver>_3.png (player eye in the camp looking out to sea, 5-stud figure), <ver>_4.png (orthographic plan for the
footprint); --shots 5678 adds close checks. Water, the tableland above the cliffs, pines, islands, the far
lighthouse, figures and the crab pack are render-only. Renders with 1 thread. Montage: python3 montage.py v01 "<tris>".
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


# ================================================================ Zatoka Krabów: constants, palette, ground
REF = 'world_crab_cove_01'
DZ = 3.0        # land level (beach back), water z 0
WATER = 0.0
BED = -3.4      # deepest shallow-water sand in the footprint
RR = random.Random(5)

PAL = {
    # sand and sea floor
    'piasek': '#D6C18C', 'piasek2': '#C8B07A', 'piasek_m': '#A8946A', 'dno': '#8E8466', 'diuna': '#BFA672',
    # sea rock (cold slate, wet base), grass caps
    'skala': '#646A72', 'skala2': '#535A62', 'skala3': '#7A7E84', 'skala_m': '#3B4248', 'murawa': '#5E7A45',
    'murawa2': '#4C6A3C', 'guano': '#D9D6CC',
    # timber (sea-worn), bleached driftwood
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3B2A1F', 'stare': '#7E6A55', 'stare2': '#6A5B4B',
    'pal': '#5E4A3A', 'mokry': '#2F332B', 'dryf': '#A79D8D', 'dryf2': '#8A8072', 'kadlub': '#5A3D28',
    'kadlub2': '#43301F', 'pas': '#2F4652',
    # fishing gear, camp
    'lina': '#A8926A', 'siec': '#56625A', 'korek': '#C78E4A', 'plotno': '#CFC2A2', 'plotno2': '#B3A584', 'sloj': '#C9A574', 'perla': '#E6E2D6', 'worek': '#B9A27A',
    'metal': '#1E1E22', 'sadza': '#2A2420', 'szczelina': '#1A1612', 'czerwien': '#8C3A2A',
    # crabs (empty shells, molts), shells, bones
    'pancerz': '#B8613E', 'pancerz2': '#D59A6A', 'pancerz_c': '#6E3324', 'pancerz_b': '#D9C2A2',
    'muszla': '#E8DFCB', 'muszla2': '#D9B3A4', 'muszla3': '#B9B6C8', 'muszla_c': '#8A7362', 'kosc': '#DCD0B4',
    'nora': '#1C1915', 'nora2': '#4A3F30',
    # sea life
    'kelp': '#4B5A2C', 'kelp2': '#6E6B32', 'sadzawka': '#3A7C84', 'anem_baza': '#5C3E5A',
    # emissive
    'anemon': '#4FF0D8', 'anemon2': '#FF8CC6', 'ogien': '#FFB35C',
}
EMIT = {'anemon': 2.2, 'anemon2': 2.0, 'ogien': 1.6}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'sadzawka': 0.3, 'muszla2': 0.5, 'muszla': 0.55, 'pancerz': 0.6}
CTX = {'c_grass': '#5A7A45', 'c_grass2': '#4A6A3C', 'c_rock': '#5C6168', 'c_rock2': '#4E545B', 'c_pine': '#24442F',
       'c_pine2': '#2B4C35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660', 'c_far2': '#465373', 'c_isle': '#34405A',
       'c_snow': '#DCE5F0', 'c_man': '#3C4560', 'c_crab': '#9A4A30', 'c_crab2': '#C47A50', 'c_dirt': '#7A6A50',
       'c_tower': '#D8D2C4', 'c_tower2': '#8C3A2A', 'c_lamp': '#FFD58A'}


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
    p.inputs['Base Color'].default_value = (*lin('#2E6E74'), 1)
    p.inputs['Roughness'].default_value = 0.2
    p.inputs['Transmission Weight'].default_value = 0.75
    p.inputs['IOR'].default_value = 1.33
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




def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def shore_y(x):
    """Crescent beach: the waterline bows inland in the middle, the horns run out to the headlands."""
    return -6.0 + 26.0 * (x / 60.0) ** 2 + 1.2 * math.sin(x / 7.0)


def gz(x, y):
    """Sand surface: z DZ at the back of the beach, a smooth fall to the waterline, shallow sand bed under water."""
    d = y - shore_y(x)
    if d < 0:
        t = min(1.0, -d / 16.0)
        z = DZ * (t * t * (3 - 2 * t))
        if d < -3:
            z += 0.28 * math.sin(x * 0.29 + y * 0.13) * math.sin(y * 0.21 - x * 0.07) * min(1.0, (-d - 3) / 6)
        return z
    return -min(-BED, 0.25 + d * 0.15)


# cliff line (the inside foot of the cliffs), left horn -> gully, gully -> right horn
CLIFF_L = [(-53, 31), (-58, 14), (-58, -8), (-51, -29), (-36, -45), (-16, -54)]
CLIFF_R = [(3, -55), (21, -52), (37, -44), (50, -29), (57, -9), (58, 11), (55, 23)]
MASK = [(-75, 52), (-60, 33)] + CLIFF_L + [(-12, -70), (0, -70)] + CLIFF_R + [(62, 28), (75, 52)]


# v02: the sand runs on under the gully's boulders, so no edge of the sheet shows beside the way in
SANDS = [(-75, 52), (-60, 33)] + CLIFF_L[:-1] + [(-18, -55), (-16, -70), (4, -70), (5, -55)] + CLIFF_R[1:] + [(62, 28), (75, 52)]


def inside(pt, poly):
    x, y = pt
    c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def setg(g):
    global G
    G = g


def slab(m, c, s, rz, seed, taper=0.78, jit=0.18):
    """Angular sea-rock block: jittered bottom and top rectangles (+ two bulges), flat bottom at c.z."""
    rr = random.Random(seed)
    sx, sy, sz = s
    pts = []
    for z, k in ((0.0, 1.0), (sz, taper)):
        for ax, ay in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append((ax * sx / 2 * k * rr.uniform(1 - jit, 1 + jit * 0.4), ay * sy / 2 * k * rr.uniform(1 - jit, 1 + jit * 0.4),
                        z + (rr.uniform(-jit, jit) * sz * 0.5 if z else 0)))
    pts.append((rr.uniform(-0.2, 0.2) * sx, sy / 2 * rr.uniform(0.95, 1.12), sz * rr.uniform(0.35, 0.6)))
    pts.append((sx / 2 * rr.uniform(0.95, 1.12), rr.uniform(-0.2, 0.2) * sy, sz * rr.uniform(0.35, 0.6)))
    hull(m, pts, mtx(c, (0, 0, rz)))


def flat_poly(m, c, r, n, rr, z=None):
    """Single upward n-gon (pool water, glow disc)."""
    b = bm(m)
    vs = [b.verts.new(X() @ Vector((c[0] + r * rr.uniform(0.8, 1.1) * math.cos(2 * math.pi * i / n),
                                     c[1] + r * rr.uniform(0.8, 1.1) * math.sin(2 * math.pi * i / n), c[2]))) for i in range(n)]
    b.faces.new(vs)


def ribbon(m, pts, w, up=(0, 0, 1)):
    """Double-sided strip through pts (kelp, torn cloth), width w across the `up` x direction axis."""
    b = bm(m)
    pv = [Vector(p) for p in pts]
    for side in (0, 1):
        prev = None
        for i, p in enumerate(pv):
            d = (pv[min(i + 1, len(pv) - 1)] - pv[max(i - 1, 0)]).normalized()
            o = d.cross(Vector(up))
            if o.length < 1e-4:
                o = d.cross(Vector((1, 0, 0)))
            o = o.normalized() * w / 2
            cur = (b.verts.new(X() @ (p - o)), b.verts.new(X() @ (p + o)))
            if prev:
                q = [prev[0], cur[0], cur[1], prev[1]]
                b.faces.new(q if side == 0 else list(reversed(q)))
            prev = cur


# ================================================================ cliffs, stacks, arch, tide pools
def walk(poly, step):
    out = []
    for i in range(len(poly) - 1):
        a, b_ = Vector((*poly[i], 0)), Vector((*poly[i + 1], 0))
        n = max(1, int(round((b_ - a).length / step)))
        for k in range(n + (1 if i == len(poly) - 2 else 0)):
            p = a + (b_ - a) * (k / n)
            t = (b_ - a).normalized()
            out.append((p, t))
    return out


def cliffs():
    setg('klify')
    rr = random.Random(11)
    k = 0
    for side, poly in ((-1, CLIFF_L), (1, CLIFF_R)):
        pts = walk(poly, 6.2)
        for i, (p, t) in enumerate(pts):
            k += 1
            nrm = Vector((t.y, -t.x, 0))
            if nrm.dot(p - Vector((0, -8, 0))) < 0:
                nrm = -nrm
            back = max(0.0, min(1.0, (-p.y + 10) / 62.0))
            end = min(i, len(pts) - 1 - i)                     # lower towards the horns and the gully
            H = (11.0 + 11.0 * back) * min(1.0, 0.55 + 0.15 * end) * rr.uniform(0.82, 1.22) + rr.uniform(-1.0, 1.5)
            if p.y > 12:
                H *= 0.8
            g = gz(p.x, p.y) - 1.2
            rz = math.atan2(t.y, t.x) + rr.uniform(-0.15, 0.15)
            wet = gz(p.x, p.y) < 0.6
            w = rr.uniform(7.4, 10.0)
            f1, f2 = rr.uniform(0.32, 0.55), rr.uniform(0.7, 0.86)
            slab('skala_m' if wet else 'skala2', (p.x + nrm.x * 2.0, p.y + nrm.y * 2.0, g), (w, 7.4, f1 * H + 1.2), rz, 100 + k)
            slab('skala' if k % 4 else 'skala3', (p.x + nrm.x * rr.uniform(3.6, 5.2), p.y + nrm.y * rr.uniform(3.6, 5.2), g + f1 * H - 0.3), (w * 0.9, 6.8, (f2 - f1) * H + 0.6), rz + rr.uniform(-0.3, 0.3), 300 + k)
            slab('skala3' if k % 3 else 'skala', (p.x + nrm.x * 6.8, p.y + nrm.y * 6.8, g + f2 * H - 0.3), (w * 0.85, 6.2, (1.06 - f2) * H + 0.4), rz + rr.uniform(-0.3, 0.3), 500 + k, 0.7)
            slab('murawa' if k % 2 else 'murawa2', (p.x + nrm.x * 7.4, p.y + nrm.y * 7.4, g + 1.06 * H), (w * 0.9, 6.6, 0.7), rz, 700 + k, 0.9, 0.12)
            if k % 3 == 2:
                # a ledge block stuck on the face at mid height, a grass tuft on it
                q = p - nrm * 0.2 + t * rr.uniform(-2.5, 2.5)
                zl = g + rr.uniform(0.3, 0.6) * H
                slab('skala3', (q.x, q.y, zl), (rr.uniform(3.0, 4.6), 3.0, rr.uniform(1.4, 2.4)), rz + rr.uniform(-0.3, 0.3), 950 + k, 0.85)
            if k % 4 == 1 and not wet:
                # a buttress standing out onto the sand, taller than the wall
                q = p - nrm * 1.2 + t * rr.uniform(-1.5, 1.5)
                slab('skala2', (q.x, q.y, g), (4.4, 4.8, 0.6 * H), rz + 0.4, 800 + k, 0.75)
                slab('skala', (q.x + nrm.x * 0.8, q.y + nrm.y * 0.8, g + 0.58 * H), (3.6, 4.0, 0.62 * H), rz + 0.2, 850 + k, 0.7)
                slab('murawa2', (q.x + nrm.x * 0.8, q.y + nrm.y * 0.8, g + 1.19 * H), (3.0, 3.4, 0.5), rz + 0.2, 870 + k, 0.85, 0.1)
            if i % 2 == 0 and gz(p.x, p.y) > -1:
                # talus boulders at the foot, on the sand
                q = p - nrm * rr.uniform(1.5, 3.5) + t * rr.uniform(-2, 2)
                rock('skala2' if k % 2 else 'skala3', (q.x, q.y, gz(q.x, q.y) + 0.2), (rr.uniform(1.4, 2.4), rr.uniform(1.2, 2.0), rr.uniform(1.0, 1.7)), 900 + k, 9, flat=0.5)
    # the gully: low rock shoulders either side of the sand path in from the land
    for (x, y, h, s) in ((-17, -60, 7, 1), (-15, -66, 5, 2), (5, -61, 7, 3), (4, -67, 5, 4)):
        slab('skala2', (x, y, gz(x, y) - 1), (6, 7, h), 0.3 * s, 1200 + s)
        slab('murawa2', (x, y, gz(x, y) - 1 + h * 0.98), (5.6, 6.4, 0.6), 0.3 * s, 1210 + s, 0.9, 0.1)


def stack(c, h, r, seed, nest=False):
    """Sea stack: tiers of blocks narrowing upwards, wet dark foot, grass cap, white bird streaks."""
    rr = random.Random(seed)
    x, y = c
    z = BED - 0.5
    tiers = 5 if h > 15 else 3
    for i in range(tiers):
        th = (h - BED) / tiers * rr.uniform(0.95, 1.1)
        k = 1 - 0.1 * i
        m = 'skala_m' if i == 0 else ('skala' if i % 2 else 'skala3')
        ox, oy = rr.uniform(-0.5, 0.5) * (i > 0), rr.uniform(-0.5, 0.5) * (i > 0)
        slab(m, (x + ox, y + oy, z), (2 * r * k, 1.7 * r * k, th + 0.6), 0.4 + rr.uniform(-0.35, 0.35), seed * 10 + i, 0.9, 0.12)
        z += th
    slab('murawa', (x, y, z - 0.3), (1.7 * r * k, 1.5 * r * k, 0.8), rr.uniform(0, 3), seed * 10 + 9, 0.85, 0.1)
    for i in range(0):
        a = rr.uniform(0, 6.28)
        rr_ = r * (1 - 0.13 * (tiers - 1)) * 0.92
        beam('guano', (x + rr_ * math.cos(a), y + rr_ * math.sin(a), z - 0.2), (x + r * 0.98 * math.cos(a), y + r * 0.98 * math.sin(a), z - rr.uniform(3, 6)), 0.08, 0.7)
    return z


def arch():
    """Natural rock arch standing in the shallows off the right horn: legs at A (headland) and B (in the water)."""
    setg('skaly')
    A, B = Vector((55.0, 27.0, BED)), Vector((37.0, 40.0, BED))
    top = 17.5
    n = 11
    d = (B - A)
    rz = math.atan2(d.y, d.x)
    for i in range(n + 1):
        t = i / n
        p = A + d * t
        s = math.sin(math.pi * t)
        z = BED + (top - BED - 3.2) * (s ** 0.45)
        thick = 4.8 - 1.4 * s
        leg = 1 - s
        slab('skala_m' if z < 1.5 else ('skala' if (i // 2) % 2 else 'skala3'), (p.x, p.y, z - 2.4 - 3.0 * leg),
             (4.8 + 3.0 * leg, 2 * thick, 5.6 + 4.0 * leg), rz + random.Random(i).uniform(-0.08, 0.08), 1300 + i, 0.9, 0.1)
    # crown: grass on the top of the span, foot boulders
    slab('murawa', ((A.x + B.x) / 2, (A.y + B.y) / 2, top - 0.6), (8.0, 4.2, 0.7), rz, 1350, 0.85, 0.1)
    for (q, s) in ((A, 1), (B, 2)):
        for j in range(3):
            a = j * 2.1 + s
            rock('skala_m', (q.x + 5 * math.cos(a), q.y + 5 * math.sin(a), BED + 0.6), (2.2, 1.8, 2.6), 1360 + j + 3 * s, 9, flat=0.5)


def tide_pools():
    """Low rock shelf on the left horn with four pools of still water, anemones glowing in them at dusk."""
    setg('sadzawki')
    rr = random.Random(21)
    pools = [(-45.0, -2.0, 3.2), (-37.0, 3.5, 2.6), (-50.0, 7.0, 2.8), (-30.0, -4.5, 2.2), (-43.0, 11.0, 2.4)]
    for k, (x, y, sx, sy) in enumerate(((-42, 2, 22, 12), (-46, 10, 12, 10), (-33, -2, 12, 8))):
        slab('skala2', (x, y, -1.0), (sx, sy, 1.75), 0.5 + k * 0.4, 1390 + k, 0.92, 0.08)
    for i, (x, y, r) in enumerate(pools):
        lvl = 0.55
        n = 7
        for k in range(n):
            a = 2 * math.pi * k / n + rr.uniform(-0.2, 0.2)
            q = (x + (r + 0.9) * math.cos(a), y + (r + 0.9) * math.sin(a))
            slab('skala_m' if k % 3 == 0 else 'skala2', (q[0], q[1], -1.2), (2.6, 1.9, 2.2 + rr.uniform(0, 0.6)), a + math.pi / 2, 1400 + i * 10 + k, 0.8)
        flat_poly('sadzawka', (x, y, lvl), r + 0.4, 7, rr)
        flat_poly('nora', (x, y, lvl - 0.7), r + 0.3, 6, rr)
        for k in range(3 + (i % 2)):
            a = rr.uniform(0, 6.28)
            rad = rr.uniform(0.3, r * 0.7)
            anemone((x + rad * math.cos(a), y + rad * math.sin(a), lvl - 0.35), rr.uniform(0.7, 1.1), 'anemon' if k % 2 == 0 else 'anemon2')
        LIGHTS.append(((x, y, lvl + 2.2), 9, 10, (0.35, 1.0, 0.88)))
    # loose flat slabs of the shelf between the pools
    for k in range(9):
        x, y = rr.uniform(-54, -28), rr.uniform(-8, 16)
        slab('skala2' if k % 2 else 'skala_m', (x, y, gz(x, y) - 0.6), (rr.uniform(2.5, 4.5), rr.uniform(2, 3.5), 1.4), rr.uniform(0, 3), 1500 + k, 0.8)


def anemone(c, s, m):
    x, y, z = c
    cyl('anem_baza', (x, y, z), 0.42 * s, 0.55 * s, 5, 0.3 * s)
    cyl(m, (x, y, z + 0.5 * s), 0.3 * s, 0.22 * s, 6, 0.62 * s)
    for k in range(3):
        a = k * 2.09 + s
        beam(m, (x + 0.25 * s * math.cos(a), y + 0.25 * s * math.sin(a), z + 0.65 * s),
             (x + 0.62 * s * math.cos(a), y + 0.62 * s * math.sin(a), z + 1.15 * s), 0.12 * s)


def sea_rocks():
    setg('skaly')
    stack((-41.0, 33.0), 24.0, 4.6, 31)
    stack((-55.0, 44.0), 14.0, 4.0, 32)
    stack((20.0, 43.0), 9.0, 3.0, 33)
    # anemones on the wet feet of the stacks and the arch, a glow at dusk
    for (x, y, z, m) in ((-36.2, 31.0, 0.1, 'anemon'), (-37.0, 35.5, 0.0, 'anemon2'), (-51.2, 42.0, 0.1, 'anemon'),
                         (41.0, 36.0, 0.1, 'anemon2'), (39.5, 40.5, 0.2, 'anemon'), (51.0, 24.0, 0.2, 'anemon'),
                         (17.5, 41.5, 0.1, 'anemon2')):
        anemone((x, y, z - 0.4), 1.2, m)
    # low reef rocks breaking the surface in the shallows
    rr = random.Random(41)
    for k, (x, y) in enumerate(((-24, 26), (-12, 34), (6, 30), (28, 30), (-30, 40), (46, 12), (-58, 28), (32, 46))):
        rock('skala_m', (x, y, gz(x, y) - 0.2), (rr.uniform(1.5, 3.0), rr.uniform(1.2, 2.4), rr.uniform(2.6, 3.8) - gz(x, y) * 0.2), 1600 + k, 9, flat=0.4)


# ================================================================ crab burrows, shell mounds, molts, bones
def burrow(x, y, r, rz, seed):
    """Giant crab burrow: a low sand mound with a dark sloping hole, dug-out spill and a ring of shells."""
    rr = random.Random(seed)
    z = gz(x, y)
    with local((x, y, z), rz):
        ell('piasek2', (0, 0, -0.3), (r, r * 0.8, 1.6 * r / 4), 8, 4)
        # the mouth: a dark tilted ellipse cut in the front face, rim of wet sand above
        hull('nora', [(math.cos(a) * r * 0.42, -r * 0.62 - 0.15 * math.sin(a), 0.55 * r / 4 + math.sin(a) * r * 0.26) for a in [i * math.pi / 4 for i in range(8)]]
             + [(0, -r * 0.2, 0.5 * r / 4)])
        hull('nora2', [(math.cos(a) * r * 0.55, -r * 0.55 - 0.1 * math.sin(a), 0.6 * r / 4 + math.sin(a) * r * 0.34) for a in [i * math.pi / 5 for i in range(6)]]
             + [(0, -r * 0.35, 0.8 * r / 4 + r * 0.38)])
        ell('piasek_m', (0.4, -r * 1.25, -0.25), (r * 0.6, r * 0.45, 0.55), 6, 3)
        for k in range(5):
            a = -math.pi / 2 + rr.uniform(-1.2, 1.2)
            d = r * rr.uniform(0.95, 1.5)
            shell((d * math.cos(a), d * math.sin(a), 0.05), rr, 0.7)
        # claw drag marks: dark grooves fanning out from the mouth
        for k in range(3):
            a = -math.pi / 2 + (k - 1) * 0.35
            beam('piasek_m', (r * 0.9 * math.cos(a), r * 0.9 * math.sin(a), 0.06), (r * 2.4 * math.cos(a), r * 2.4 * math.sin(a), 0.06), 0.1, 0.35)


def shell(c, rr, s=1.0, kind=None):
    x, y, z = c
    kind = kind if kind is not None else rr.randint(0, 3)
    m = ('muszla', 'muszla2', 'muszla3', 'muszla')[rr.randint(0, 3)]
    a = rr.uniform(0, 6.28)
    if kind < 3:
        # scallop / clam: a ribbed fan
        with local((x, y, z), a, s * rr.uniform(0.6, 1.0), rx=rr.uniform(-0.3, 0.3)):
            hull(m, [(0, -0.45, 0)] + [(0.75 * math.cos(t), 0.6 * math.sin(t) - 0.05, 0) for t in (0.2, 0.9, 1.57, 2.24, 2.94)]
                 + [(0, 0.15, 0.28)])
            if kind == 0:
                beam('muszla_c', (0, -0.4, 0.15), (0, 0.5, 0.18), 0.05, 0.12)
    else:
        # spiral whelk
        with local((x, y, z + 0.25 * s), a, s * rr.uniform(0.7, 1.1)):
            cyl(m, (0, -0.4, 0), 0.32, 1.1, 5, 0.0, (-math.pi / 2, 0, 0))
            cyl('muszla_c', (0, -0.4, 0), 0.34, 0.12, 5, 0.3, (-math.pi / 2, 0, 0))


def mound(x, y, r, seed, n=26, h=1.6):
    """Heap of shells (the crabs' leftovers): a sandy core covered with shells on its surface."""
    rr = random.Random(seed)
    z = gz(x, y)
    ell('piasek2', (x, y, z - 0.2), (r, r * 0.85, h), 7, 3)
    for k in range(n):
        a = rr.uniform(0, 6.28)
        q = math.sqrt(rr.uniform(0, 1))
        dx, dy = q * r * math.cos(a), q * r * 0.85 * math.sin(a)
        hz = h * math.sqrt(max(0.0, 1 - q * q)) - 0.15
        shell((x + dx, y + dy, z - 0.2 + hz), rr, rr.uniform(0.9, 1.4))
    for k in range(int(n * 0.4)):
        a = rr.uniform(0, 6.28)
        d = r * rr.uniform(1.05, 1.9)
        shell((x + d * math.cos(a), y + d * math.sin(a), gz(x + d * math.cos(a), y + d * math.sin(a)) + 0.02), rr, rr.uniform(0.8, 1.2))


def molt(c, rz, s=1.0, m='pancerz', m2='pancerz2', flip=False, seed=1, tilt=0.0, joined=False):
    """Empty crab shell (moult) lying on the sand: carapace, eye stalks, eight bent legs, two big claws. joined (v02's
    great one, seen from close by): the upper arm runs from well inside the shell into the middle of the hand."""
    rr = random.Random(seed)
    x, y, z = c
    with local((x, y, z), rz, s, rx=(math.pi if flip else tilt)):
        zc = -0.55 if flip else 0.55
        ell(m, (0, 0, zc), (2.6, 1.9, 0.75), 8, 4)
        hull(m2, [(sx * 2.4, sy * 0.6, zc - 0.2) for sx in (-1, 1) for sy in (-1, 1)] + [(0, -1.8, zc - 0.25), (0, 1.75, zc - 0.25)])
        for sx in (-1, 1):
            hull('pancerz_c', [(sx * 2.45, -0.3, zc + 0.1), (sx * 2.95, -0.1, zc + 0.35), (sx * 2.5, 0.25, zc + 0.15), (sx * 2.6, -0.05, zc + 0.5)])
        if not flip:
            for sx in (-0.5, 0.5):
                beam('pancerz_c', (sx, -1.55, 0.9) if not joined else (sx * 0.9, -1.4, 0.75), (sx * 1.3, -2.1, 1.55), 0.18)
                ell('pancerz_c', (sx * 1.3, -2.1, 1.6), (0.22, 0.22, 0.22), 5, 3)
        for sx in (-1, 1):
            for i in range(4):
                yy = -0.8 + i * 0.6
                a = Vector((sx * 2.0, yy, zc))
                k = Vector((sx * (3.4 + 0.2 * i), yy + 0.35 * (i - 1.5), zc + (1.1 if not flip else -1.1) * rr.uniform(0.6, 1.0)))
                f = Vector((sx * (4.6 + 0.3 * i), yy + 0.7 * (i - 1.5), 0.0 if not flip else -0.1))
                beam(m, a, k, 0.36)
                beam(m2 if i % 2 else m, k, f, 0.24)
            # claw: upper arm, a big swollen hand, fixed and movable fingers (open)
            e = Vector((sx * 2.8, -2.3, zc + 0.35))
            if joined:
                beam(m, (sx * 1.1, -1.0, zc), e, 0.62)
                beam(m, (e.x - sx * 0.25, e.y + 0.18, e.z - 0.05), (e.x + sx * 0.12, e.y - 1.0, e.z + 0.05), 0.6)
                ell(m2, (e.x, e.y, e.z), (0.42, 0.42, 0.4), 6, 4)      # the elbow
                c = Vector((e.x + sx * 0.12, e.y - 1.25, e.z + 0.05))        # the swollen hand, its two fingers rooted in it
                ell(m, c, (0.74, 1.05, 0.55), 7, 5, (0, 0, sx * 0.12))
                for (bx, bz, br), tips in (((0.34, -0.12, 0.34), ((0.62, -1.35, -0.1), (0.2, -2.15, 0.0))),
                                           ((-0.3, 0.2, 0.3), ((-0.72, -1.1, 0.5), (-0.38, -2.0, 0.55)))):
                    a0, a1, a2 = (c + Vector((sx * q[0], q[1], q[2])) for q in ((bx, -0.45, bz), *tips))
                    log('pancerz_c', a0, a1, br, 5, br * 0.72)
                    log('pancerz_c', a1 + (a0 - a1).normalized() * 0.1, a2, br * 0.72, 5, 0.05)
                continue
            else:
                beam(m, (sx * 1.4, -1.5, zc), e, 0.5)
            hull(m, [(e.x + sx * 0.1, e.y - 0.2, e.z - 0.1), (e.x + sx * 0.4, e.y - 2.1, e.z), (e.x - sx * 0.55, e.y - 1.2, e.z + 0.55),
                     (e.x + sx * 0.75, e.y - 1.1, e.z - 0.35), (e.x - sx * 0.3, e.y - 0.6, e.z - 0.3), (e.x + sx * 0.6, e.y - 0.5, e.z + 0.45)])
            hull('pancerz_c', [(e.x + sx * 0.35, e.y - 1.9, e.z - 0.2), (e.x + sx * 0.6, e.y - 1.9, e.z + 0.25), (e.x + sx * 0.1, e.y - 3.3, e.z)])
            hull('pancerz_c', [(e.x - sx * 0.2, e.y - 1.8, e.z + 0.15), (e.x - sx * 0.45, e.y - 1.7, e.z + 0.45), (e.x - sx * 0.6, e.y - 3.0, e.z + 0.75)])


def fish_bones(c, rz, s=1.0):
    x, y, z = c
    with local((x, y, z + 0.12 * s), rz, s):
        beam('kosc', (0, -1.5, 0), (0, 1.4, 0), 0.12)
        hull('kosc', [(0, 1.3, 0), (0.35, 2.3, 0.05), (-0.35, 2.3, 0.05), (0, 2.6, 0.2), (0, 1.9, 0.4)])     # skull
        hull('kosc', [(0, -1.4, 0), (0.05, -2.3, 0.45), (-0.05, -2.3, -0.1), (0, -2.1, 0.15)])             # tail fan
        for i in range(4):
            yy = -0.9 + i * 0.6
            for sx in (-1, 1):
                beam('kosc', (0, yy, 0.02), (sx * 0.7 * (1 - abs(i - 1.5) * 0.15), yy - 0.35, 0.05), 0.06)


SHELL = (-2.2, -28.0)      # v02: the great empty shell (v01: (-3, -30)); the kit's collision reads it


def crab_ground():
    setg('nory')
    for i, (x, y, r, rz) in enumerate(((-24, -31, 4.6, 0.4), (9, -40, 4.2, -0.2), (-41, -21, 4.0, 0.9), (31, -27, 3.6, -0.7),
                                       (-7, -15, 3.4, 0.1), (44, -12, 4.0, -1.0), (-30, -46, 3.8, 0.6))):
        burrow(x, y, r, rz, 60 + i)
    setg('muszle')
    mound(-46, -33, 4.8, 71, 30, 1.9)
    if VER == 'v01':
        mound(-13, -46, 4.0, 72, 24)
    else:                              # v02: out of the gully's mouth, against the cliff on its east side
        mound(14.6, -47.4, 3.0, 72, 18, 1.3)
    mound(16, -11, 3.4, 73, 18, 1.2)
    mound(41, -39, 3.6, 74, 22, 1.5)
    mound(-22, -3, 2.6, 75, 12, 0.9)
    # the great empty shell of an old crab on the open sand (landmark of the cove), smaller moults around
    if VER == 'v01':
        molt((-3.0, -30.0, gz(-3, -30) - 0.6), 0.5, 2.3, 'pancerz_b', 'muszla', seed=81, tilt=0.08)
    else:                              # v02: 0.6 higher and level: the claws and the front legs over the sand; turned so
                                       # that no claw lies in the gully's mouth nor on the burrow (9, -40)
        molt((*SHELL, gz(*SHELL) - 0.02), 0.9, 2.3, 'pancerz_b', 'muszla', seed=81, tilt=-0.03, joined=True)
    sx, sy = (-0.5, -29.0) if VER == 'v01' else (SHELL[0] + 2.0, SHELL[1] + 1.8)
    ell('piasek2', (sx, sy, gz(-3, -30) - 0.3), (3.6, 2.2, 0.9), 7, 3, (0, 0, 0.5))      # sand drifted over one side
    mx = 26.0 if VER == 'v01' else 29.0                        # v02: clear of the jetty's planks
    molt((mx, -6.0, gz(mx, -6) + 0.05), -2.2, 1.0, 'pancerz_b', 'pancerz2', flip=True, seed=82, joined=VER != 'v01')
    molt((-34.0, -8.0, gz(-34, -8) - 0.1), 2.6, 1.1, seed=83, joined=VER != 'v01')
    molt((36.0, -33.0, gz(36, -33) - 0.1), 1.0, 0.8, 'pancerz_b', 'pancerz2', seed=84, joined=VER != 'v01')
    molt((-52.0, -14.0, gz(-52, -14) - 0.1), -0.8, 0.9, 'pancerz_b', 'pancerz2', flip=True, seed=85, joined=VER != 'v01')
    rr = random.Random(90)
    for (x, y) in ((-16, -22), (4, -22), (18, -30), (-38, -36), (-28, -14), (12, -50), (30, -14), (-8, -6)):
        fish_bones((x, y, gz(x, y)), rr.uniform(0, 6.28), rr.uniform(0.8, 1.3))
    # loose shells strewn over the whole beach, thicker along the tide line
    for k in range(70):
        x = rr.uniform(-52, 52)
        if k < 40:
            y = shore_y(x) - rr.uniform(0.5, 5)
        else:
            y = rr.uniform(-50, shore_y(x) - 2)
        if not inside((x, y), MASK):
            continue
        shell((x, y, gz(x, y) + 0.02), rr, rr.uniform(0.8, 1.3))


# ================================================================ the abandoned fishermen's camp
def pot(c, rz, s=1.0, broken=0, tilt=0.0):
    """Wooden lobster pot (creel): plank base, three hoops, slats; broken = hoops / slats missing, crushed."""
    x, y, z = c
    with local((x, y, z), rz, s, rx=tilt):
        boxr('stare2', -1.2, 1.2, -0.8, 0.8, 0.0, 0.16)
        arcs = [i * math.pi / 4 for i in range(5)]
        for j, hx in enumerate((-1.05, 0.0, 1.05)):
            if broken and j == 1:
                continue
            sq = 0.55 if (broken and j == 2) else 1.0
            for i in range(4):
                a0, a1 = arcs[i], arcs[i + 1]
                beam('lina' if j == 1 else 'stare', (hx, 0.78 * math.cos(a0), 0.1 + 0.78 * math.sin(a0) * sq),
                     (hx, 0.78 * math.cos(a1), 0.1 + 0.78 * math.sin(a1) * sq), 0.1)
        for i, a in enumerate((0.35, 0.95, 1.57, 2.2, 2.8)):
            if broken and i in (1, 3):
                continue
            if broken and i == 2:
                beam('stare', (-1.2, 0.78 * math.cos(a), 0.1 + 0.78 * math.sin(a)), (0.1, 0.5, 0.2), 0.09)
                continue
            beam('stare', (-1.2, 0.78 * math.cos(a), 0.1 + 0.78 * math.sin(a)), (1.2, 0.78 * math.cos(a), 0.1 + 0.78 * math.sin(a)), 0.09)
        if not broken:
            hull('siec', [(1.12, 0.3 * math.cos(t), 0.4 + 0.3 * math.sin(t)) for t in (0, 1.6, 3.1, 4.7)] + [(0.6, 0, 0.4)])


def boat_over(c, rz, L=7.6, B=2.8, sink=0.35, hole=True, roll=0.0):
    """Rowboat turned keel-up on the sand (rowboat() flipped), stove-in planks."""
    x, y, z = c
    with local((x, y, z + 1.25 - sink), rz, rx=math.pi + roll):
        rowboat((0, 0, 0), 0.0, L, B, oars=False)
    if hole:
        with local((x, y, z), rz):
            hull('szczelina', [(-0.4, -0.6, 1.6 - sink), (0.5, -0.9, 1.55 - sink), (0.7, 0.4, 1.62 - sink), (-0.3, 0.5, 1.66 - sink),
                               (0.1, 0.0, 1.7 - sink)])
            for k in range(3):
                beam('kadlub2', (-0.5 + 0.4 * k, -0.4, 1.75 - sink), (-0.2 + 0.5 * k, 0.9, 2.1 - sink), 0.12, 0.3)


def torn_net(p00, p10, p01, p11, nu=8, nv=5, sag=0.5, w=0.06, seed=1, tear=0.3):
    """Net with holes: lattice ribbons with a random share missing, a ragged bottom."""
    P00, P10, P01, P11 = (Vector(p) for p in (p00, p10, p01, p11))
    rr = random.Random(seed)

    def S(u, v):
        top = P00 + (P10 - P00) * u
        bot = P01 + (P11 - P01) * u
        q = top + (bot - top) * v
        q.z -= sag * math.sin(math.pi * u) * (0.3 + 0.7 * v)
        return q

    bb = bm('siec')
    for i in range(nu):
        vmax = rr.uniform(0.6, 1.0)
        for j in range(nv):
            if (j + 1) / nv > vmax + 0.15 or rr.random() < tear:
                continue
            q = [S(i / nu, j / nv), S((i + 1) / nu, j / nv), S((i + 1) / nu, (j + 1) / nv), S(i / nu, (j + 1) / nv)]
            if j == nv - 1 or (j + 2) / nv > vmax + 0.15:
                q[2] = q[2] + Vector((0, 0, rr.uniform(0, 0.4)))      # ragged hem
            bb.faces.new([bb.verts.new(X() @ p) for p in q])
            bb.faces.new([bb.verts.new(X() @ p) for p in reversed(q)])
    for i in range(0):
        u = i / nu
        vmax = rr.uniform(0.55, 1.0)
        du = (S(min(1, u + 0.01), 0.5) - S(max(0, u - 0.01), 0.5)).normalized() * w
        for j in range(3):
            if (j + 1) / 3 > vmax + 0.2 or rr.random() < tear * 0.5:
                continue
            rib(S(u, j / 3), S(u, (j + 1) / 3), du)
    # floats along the top rope
    for i in range(2, nu, 3):
        q = S(i / nu, 0.0)
        box('korek', (q.x, q.y, q.z - 0.15), (0.3, 0.3, 0.3))


def camp():
    setg('oboz')
    rr = random.Random(101)
    g = gz
    # overturned boats (one with a shell heap and a crab burrow dug under its stern)
    boat_over((25.0, -41.0, g(25, -41)), 0.35, 8.0, 3.0)
    boat_over((40.5, -26.0, g(40.5, -26)), -1.15, 7.2, 2.7, hole=False, roll=0.18)
    # rotten boat on its side at the waterline, half-filled with sand
    with local((6.0, 2.5, g(6, 2.5) + 0.6), 0.9, rx=0.0):
        with local((0, 0, 0), 0.0, rx=1.25):
            rowboat((0, 0, 0), 0.0, 7.0, 2.6, oars=False)
    ell('piasek_m', (6.3, 2.9, g(6, 2.5) - 0.3), (3.2, 1.8, 0.9), 7, 3)
    # torn nets on poles (one pole snapped), floats in the sand
    for (a, b_) in (((16.0, -33.0), (19.5, -23.0)),):
        za, zb = g(*a), g(*b_)
        cyl('stare2', (a[0], a[1], za - 0.3), 0.28, 6.4, 6, 0.22)
        beam('stare2', (b_[0], b_[1], zb - 0.3), (b_[0] + 0.8, b_[1] + 1.2, zb + 3.6), 0.26)     # snapped, leaning
        beam('stare2', (b_[0] + 0.8, b_[1] + 1.2, zb + 0.15), (b_[0] + 3.6, b_[1] + 2.4, zb + 0.25), 0.24)  # broken-off top
        torn_net((a[0], a[1], za + 5.9), (b_[0] + 0.7, b_[1] + 1.0, zb + 3.4), (a[0] + 0.3, a[1], za + 0.4), (b_[0] + 1.6, b_[1] + 0.8, zb + 0.1),
                 nu=10, nv=7, sag=1.3, seed=5, tear=0.22)
        for k in range(5):
            box('korek', (a[0] + 1.2 + k * 0.7, a[1] + 1.8 + k * 1.6, g(a[0] + 1.2 + k * 0.7, a[1] + 1.8 + k * 1.6) + 0.15), (0.4, 0.5, 0.35), (0, 0, k))
        lantern((a[0] + 0.0, a[1] - 0.45, za + 4.6), 0.6, 90, 12)
        beam('metal', (a[0], a[1] - 0.1, za + 5.3), (a[0], a[1] - 0.45, za + 5.3), 0.1)
    # a net dumped over a broken crate, another trailing to the water
    torn_net((12.0, -18.0, g(12, -18) + 1.8), (15.5, -16.0, g(15.5, -16) + 1.6), (11.0, -15.5, g(11, -15.5) + 0.1), (14.0, -13.0, g(14, -13) + 0.1),
             nu=6, nv=4, sag=0.5, seed=7, tear=0.2)
    crate_((13.2, -16.6, g(13.2, -16.6) - 0.1), 0.8, 0.5)
    # collapsed fish drying rack: one A-frame still up, the other down, poles in the sand, fish skeletons
    x0, y0 = 32.0, -47.0
    z0 = g(x0, y0)
    for s in (-1, 1):
        beam('stare2', (x0 - 3.5, y0 + s * 1.3, z0), (x0 - 3.5, y0, z0 + 5.2), 0.24)
    beam('stare2', (x0 + 3.5, y0 - 1.6, z0 + 0.15), (x0 + 1.2, y0 - 3.8, z0 + 0.3), 0.24)          # fallen frame leg
    beam('stare2', (x0 + 3.9, y0 + 1.0, z0 + 0.15), (x0 + 2.0, y0 - 2.8, z0 + 0.2), 0.24)
    beam('drewno', (x0 - 3.7, y0, z0 + 5.0), (x0 + 3.6, y0 + 0.6, z0 + 0.25), 0.22)                # ridge pole slid down
    for r in range(2):
        beam('drewno', (x0 - 3.5, y0 + (r - 0.5) * 0.5, z0 + 3.0 + r), (x0 + 3.2, y0 + 1.2 + r * 0.4, z0 + 0.2), 0.14)
    for k, t in enumerate((0.15, 0.35, 0.55)):
        q = Vector((x0 - 3.5, y0 - 0.25, z0 + 3.0)).lerp(Vector((x0 + 3.2, y0 + 1.2, z0 + 0.2)), t)
        with local((q.x, q.y, q.z - 1.3), 0.0, rx=math.pi / 2):
            pass
        fish_bones((q.x, q.y, q.z - 1.3), 0.3 * k, 0.55)
    for (x, y) in ((x0 + 1, y0 + 3), (x0 - 1.5, y0 - 3)):
        fish_bones((x, y, g(x, y)), rr.uniform(0, 6), 0.7)
    # lean-to shelter, its sailcloth roof fallen in
    hx, hy = 44.0, -40.0
    hz = g(hx, hy)
    for (dx, dy, h, lean) in ((-2.4, -1.6, 4.4, 0.0), (2.4, -1.6, 4.4, 0.0), (-2.4, 1.6, 2.0, 0.0), (2.6, 1.6, 1.1, 0.6)):
        beam('stare2', (hx + dx, hy + dy, hz - 0.2), (hx + dx + lean, hy + dy, hz + h), 0.28)
    beam('drewno', (hx - 2.6, hy - 1.6, hz + 4.2), (hx + 2.6, hy - 1.6, hz + 4.2), 0.24)
    b = bm('plotno')
    cloth = [[(hx - 2.7 + 5.4 * u, hy - 1.6 + 3.6 * v, hz + 4.2 - 4.0 * v - 0.6 * math.sin(math.pi * u) * math.sin(math.pi * v * 0.9) + (0.5 if u > 0.8 and v > 0.6 else 0))
              for u in (0, 0.33, 0.66, 1.0)] for v in (0, 0.35, 0.7, 1.0)]
    for side in (0, 1):
        for j in range(3):
            for i in range(3):
                if (i, j) == (2, 1):
                    continue     # torn hole
                q = [cloth[j][i], cloth[j][i + 1], cloth[j + 1][i + 1], cloth[j + 1][i]]
                q = q if side == 0 else list(reversed(q))
                b.faces.new([b.verts.new(X() @ Vector(p)) for p in q])
    ribbon('plotno2', [(hx + 2.4, hy - 1.6, hz + 4.0), (hx + 2.9, hy - 2.2, hz + 2.6), (hx + 3.2, hy - 2.4, hz + 1.4)], 0.9, (0, 1, 0))
    barrel((hx - 1.0, hy + 0.2, hz - 0.1), 0.8, 'stare')
    sack((hx + 0.9, hy + 0.6, hz - 0.1), 0.4, 0.8)
    # cold fire ring with charred logs and a tipped pot
    fx, fy = 31.0, -33.0
    fz = g(fx, fy)
    for k in range(8):
        a = k * math.pi / 4
        rock('skala2', (fx + 1.8 * math.cos(a), fy + 1.8 * math.sin(a), fz), (0.55, 0.45, 0.45), 1700 + k, 7, flat=0.4)
    for k in range(3):
        a = k * 2.1 + 0.3
        beam('sadza', (fx + 1.2 * math.cos(a), fy + 1.2 * math.sin(a), fz + 0.25), (fx - 0.4 * math.cos(a), fy - 0.4 * math.sin(a), fz + 0.4), 0.38)
    cyl('sadza', (fx, fy, fz - 0.1), 1.0, 0.2, 7, 0.8)
    cyl('metal', (fx + 2.9, fy + 0.6, fz + 0.55), 0.6, 1.0, 7, 0.45, (1.4, 0, 0.6))
    # log benches round the fire, one kicked over
    log('dryf2', (fx - 3.4, fy - 1.5, fz + 0.45), (fx - 3.0, fy + 2.0, fz + 0.45), 0.5, 6)
    log('dryf2', (fx + 1.5, fy - 3.6, fz + 0.4), (fx + 4.4, fy - 2.6, fz + 0.6), 0.48, 6)
    # lobster pots: whole, stacked, smashed, one dragged off towards a burrow
    pot((22.0, -45.5, g(22, -45.5)), 0.2)
    pot((21.6, -45.4, g(22, -45.5) + 1.0), 0.5, 0.95)
    pot((28.5, -22.0, g(28.5, -22) + 0.1), 1.2, 1.0, broken=1, tilt=0.35)
    pot((36.8, -47.8, g(36.8, -47.8)), -0.4, 1.0, broken=1)
    pot((15.5, -42.5, g(15.5, -42.5) + 0.2), 2.0, 1.0, tilt=1.4)
    pot((46.0, -20.0, g(46, -20) + 0.1), 0.9, 0.9, broken=1, tilt=-0.5)
    rope((22.0, -44.0, g(22, -44) + 0.2), (17.0, -42.0, g(17, -42) + 0.3), 0.0, 0.1)
    # barrels: one sound, one burst into staves; crates; oars and a buoy
    barrel((19.0, -36.5, g(19, -36.5) - 0.05), 0.9, 'stare')
    for k in range(6):
        a = k * 0.9 + 0.2
        beam('stare', (37.5 + 0.9 * math.cos(a), -35.5 + 0.9 * math.sin(a), g(37.5, -35.5) + 0.08),
             (37.5 + 2.4 * math.cos(a + 0.2), -35.5 + 2.4 * math.sin(a + 0.2), g(37.5, -35.5) + 0.12), 0.12, 0.55)
    band('metal', (37.5, -35.5, g(37.5, -35.5)), 0.95, 0.12, 7)
    crate_((47.0, -33.0, g(47, -33) - 0.2), 0.9, 0.7)
    oar((20.0, -27.5, g(20, -27.5) + 0.1), (25.5, -30.5, g(25.5, -30.5) + 0.1))
    oar((35.0, -18.0, g(35, -18) + 0.1), (38.5, -13.5, g(38.5, -13.5) + 0.1))
    ell('czerwien', (27.0, -52.0, g(27, -52) + 0.6), (0.8, 0.8, 0.9), 6, 3)
    ell('plotno', (27.0, -52.0, g(27, -52) + 0.6), (0.82, 0.82, 0.3), 6, 2)
    coil((18.0, -48.5, g(18, -48.5)), 0.9)
    # warning sign by the path into the camp: a plank on a post with a giant claw nailed on (no text)
    sx, sy = 12.0, -51.0
    sz = g(sx, sy)
    beam('stare2', (sx, sy, sz - 0.3), (sx + 0.3, sy, sz + 5.6), 0.3)
    with local((sx + 0.25, sy - 0.25, sz + 4.4), -0.4):
        boxr('stare', -1.6, 1.6, -0.15, 0.15, -0.6, 0.6, (0, 0.08, 0))
        hull('pancerz', [(-1.2, -0.3, -0.2), (0.9, -0.35, 0.3), (-0.3, -0.5, 0.45), (0.4, -0.2, -0.35), (1.1, -0.25, 0.0)])
        hull('pancerz_c', [(0.8, -0.3, 0.2), (1.9, -0.35, 0.55), (1.0, -0.4, 0.45)])


def jetty():
    """Short broken jetty: planks on stringers and piles from the sand, a collapsed span, bare piles beyond."""
    setg('pomost')
    rr = random.Random(131)
    x0, y0, y1 = 22.0, -17.0, 6.0
    z = DZ
    th = 0.38
    # stone & log abutment at the root
    for k in range(4):
        rock('skala2', (x0 - 2.6 + k * 1.7, y0 - 1.2, gz(x0, y0) - 0.3), (1.2, 1.0, 1.2), 1800 + k, 8, flat=0.5)
    n = int((y1 - y0) / 1.1)
    for i in range(n):
        ya = y0 + i * (y1 - y0) / n + 0.05
        yb = y0 + (i + 1) * (y1 - y0) / n - 0.05
        if i in (7, 13, 14, 18):
            continue      # missing planks
        m = ('stare', 'deski', 'stare2')[rr.randint(0, 2)]
        zz = z + rr.uniform(-0.05, 0.05)
        skew = rr.uniform(-0.1, 0.1) if i not in (12, 19) else 0.35
        with local((x0, (ya + yb) / 2, zz), skew):
            plank(m, -2.2 - rr.uniform(0, 0.25), 2.2 + rr.uniform(0, 0.25), -(yb - ya) / 2, (yb - ya) / 2, -th, 0, along='y')
    for sx in (-1.6, 1.6):
        boxr('belki', x0 + sx - 0.3, x0 + sx + 0.3, y0, y1, z - th - 0.6, z - th)
    for k in range(7):
        y = y0 + 0.5 + k * (y1 - y0 - 1) / 6
        for sx in (-1.6, 1.6):
            g = gz(x0 + sx, y)
            if g > z - th - 0.9:
                continue
            cyl('pal' if k % 2 else 'stare2', (x0 + sx + rr.uniform(-0.1, 0.1), y, min(g, 0) - 1.0), 0.42, z - th - 0.6 - min(g, 0) + 1.0, 5, 0.38)
    # mooring post with a rope, a ladder down to the water
    cyl('belki', (x0 + 2.4, y1 - 1.0, z - 0.3), 0.35, 2.0, 6, 0.3)
    coil((x0 + 2.4, y1 - 1.0, z + 0.6), 0.55)
    for s in (-0.5, 0.5):
        beam('stare2', (x0 - 2.3, y1 - 2.0 + s, z), (x0 - 2.5, y1 - 2.0 + s, -1.2), 0.16)
    for k in range(3):
        beam('stare2', (x0 - 2.4, y1 - 2.5, z - 0.8 - k * 0.9), (x0 - 2.4, y1 - 1.5, z - 0.8 - k * 0.9), 0.12)
    # collapsed span: stringers and planks slid down into the water
    for sx in (-1.4, 1.5):
        beam('belki', (x0 + sx, y1 + 0.1, z - th - 0.3), (x0 + sx + 0.6, y1 + 6.5, -0.9), 0.55)
    for k in range(6):
        t = (k + 0.5) / 6
        zz = z - th - (z - th + 0.6) * t + 0.35
        with local((x0 + 0.3 * t, y1 + 0.4 + 6.0 * t, zz), rr.uniform(-0.25, 0.25), rx=-0.55):
            plank('stare2' if k % 2 else 'mokry', -2.1, 2.1, -0.45, 0.45, -th, 0)
    # bare leaning piles beyond, the old line of the jetty
    for k, (dy, lx, ly) in enumerate(((10.0, 0.4, 0.2), (10.0, -0.3, 0.5), (14.0, 0.8, -0.3), (18.0, -0.6, 0.6))):
        sx = -1.6 if k % 2 else 1.6
        y = y1 + dy
        g = gz(x0 + sx, y)
        beam('pal', (x0 + sx, y, g - 0.4), (x0 + sx + lx, y + ly, z - 0.8 - k * 0.5), 0.8 if k < 3 else 0.7)
        cyl('mokry', (x0 + sx + lx, y + ly, z - 0.85 - k * 0.5), 0.45, 0.2, 5, 0.3)
    # anemones on the wet piles
    anemone((x0 - 1.9, y1 + 10.2, -0.35), 0.9, 'anemon')
    anemone((x0 + 2.3, y1 + 14.1, -0.35), 1.0, 'anemon2')
    LIGHTS.append(((x0, y1 + 12.0, 1.5), 10, 9, (0.35, 1.0, 0.88)))


# ================================================================ driftwood and kelp
TRUNK_V01 = ((-13.0, -43.5), (0.0, -47.0))
TRUNK = ((-24.0, -45.9), (-12.8, -51.0))      # the big uprooted trunk: its root end, its tip (the kit's collision reads it)


def driftwood():
    setg('drewno')
    rr = random.Random(151)
    logs = [((-26.0, -9.0), 1.1, 9.0, 0.7), ((9.0, -5.0), -0.6, 7.0, 0.55), ((-50.0, -23.0), 1.6, 8.0, 0.6),
            ((47.0, 1.0), 2.5, 6.0, 0.5), ((-12.0, -28.0), 0.2, 5.0, 0.45), ((32.0, 8.0), 0.9, 5.5, 0.45)]
    for k, ((x, y), a, L, r) in enumerate(logs):
        d = Vector((math.cos(a), math.sin(a), 0)) * L / 2
        p0 = Vector((x, y, 0)) - d
        p1 = Vector((x, y, 0)) + d
        p0.z = gz(p0.x, p0.y) + r * 0.6
        p1.z = gz(p1.x, p1.y) + r * 0.5
        log('dryf' if k % 2 else 'dryf2', p0, p1, r, 6, r * 0.7)
        side = Vector((-d.y, d.x, 0)).normalized()
        q = p0.lerp(p1, 0.6)
        beam('dryf', q, q + side * 1.8 + d.normalized() * 1.4 + Vector((0, 0, 0.9)), r * 0.35)
    # the big uprooted trunk at the back of the beach, roots fanned like a crab's legs
    # (v02: along the cliff west of the gully's mouth, the way in open)
    (x0, y0), (x1, y1) = TRUNK_V01 if VER == 'v01' else TRUNK
    z = gz((x0 + x1) / 2, (y0 + y1) / 2) if VER != 'v01' else gz(-6.0, -46.0)
    p0, p1 = Vector((x0, y0, z + 0.9)), Vector((x1, y1, z + 0.7))
    log('dryf', p0, p1, 1.1, 7, 0.8)
    for k in range(7):
        a = k * 2 * math.pi / 7
        tip = p0 + Vector((-1.2 + 2.2 * math.cos(a) * 0.4, 2.4 * math.sin(a), 2.4 * math.cos(a) + 0.6))
        beam('dryf2', p0, tip, 0.34)
        beam('dryf2', tip, tip + Vector((-0.6, 0.8 * math.sin(a), 0.9 * math.cos(a))), 0.2)
    if VER == 'v01':
        beam('dryf', p1.lerp(p0, 0.3), p1.lerp(p0, 0.3) + Vector((0.6, 2.4, 2.0)), 0.3)
    else:                              # the broken stub of a branch, slanting along the trunk
        q = p1.lerp(p0, 0.3)
        log('dryf', q, q + Vector((2.0, 0.5, 1.7)), 0.34, 5, 0.18)


def kelp():
    setg('wodorosty')
    rr = random.Random(171)
    # kelp forests in the shallows: fronds from the bed up to the surface, the tips floating flat
    for (cx, cy, n) in ((-20, 22, 6), (-4, 30, 6), (12, 22, 5), (30, 24, 5), (-28, 36, 5), (4, 40, 4), (46, 4, 4), (-50, 26, 4)):
        for k in range(n):
            x, y = cx + rr.uniform(-4, 4), cy + rr.uniform(-4, 4)
            b0 = gz(x, y)
            a = rr.uniform(0, 6.28)
            L = rr.uniform(2.5, 4.5)
            pts = [(x, y, b0), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), b0 * 0.45), (x + 0.8 * math.cos(a), y + 0.8 * math.sin(a), -0.08),
                   (x + L * math.cos(a), y + L * math.sin(a), -0.05)]
            ribbon('kelp' if k % 2 else 'kelp2', pts, rr.uniform(0.6, 0.9), (0, 0, 1) if False else (math.cos(a), math.sin(a), 0.0))
            if k % 2 == 0:
                ell('kelp2', (x + 0.8 * math.cos(a), y + 0.8 * math.sin(a), -0.1), (0.3, 0.3, 0.3), 5, 3)
    # wrack line on the beach: heaps of cast-up kelp along the high-water mark
    for k in range(14):
        x = -48 + k * 7.2 + rr.uniform(-2, 2)
        y = shore_y(x) - rr.uniform(3.5, 6.5)
        if not inside((x, y), MASK) or (17 < x < 27):
            continue
        z = gz(x, y)
        ell('kelp', (x, y, z - 0.1), (rr.uniform(1.0, 1.8), rr.uniform(0.6, 1.0), 0.35), 6, 3, (0, 0, rr.uniform(0, 3)))
        for j in range(3):
            a = rr.uniform(0, 6.28)
            L = rr.uniform(1.5, 3.2)
            ribbon('kelp2' if j % 2 else 'kelp', [(x, y, z + 0.25), (x + L * 0.5 * math.cos(a), y + L * 0.5 * math.sin(a), gz(x, y) + 0.12),
                                                (x + L * math.cos(a + 0.4), y + L * math.sin(a + 0.4), gz(x + L * math.cos(a + 0.4), y + L * math.sin(a + 0.4)) + 0.05)],
                   0.45, (0, 0, 1) if False else (0, 0, 1))


# ================================================================ the sand
def sand(path=True):
    setg('plaza')
    S = 3.0
    x0, x1, y0, y1 = -66.0, 66.0, -72.0, 51.0
    nx, ny = int((x1 - x0) / S), int((y1 - y0) / S)
    H = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = x0 + i * S, y0 + j * S
            H[i, j] = gz(x, y) if path or y > -68.0 else DZ - 0.12      # v02: the sheet's end by the road dips into the ground
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + (i + 0.5) * S, y0 + (j + 0.5) * S
            if not inside((cx, cy), MASK if path else SANDS):
                continue
            q = [(x0 + i * S, y0 + j * S, H[i, j]), (x0 + (i + 1) * S, y0 + j * S, H[i + 1, j]),
                 (x0 + (i + 1) * S, y0 + (j + 1) * S, H[i + 1, j + 1]), (x0 + i * S, y0 + (j + 1) * S, H[i, j + 1])]
            zc = sum(p[2] for p in q) / 4
            d = cy - shore_y(cx)
            if zc < -0.4:
                m = 'dno'
            elif d > -3.5:
                m = 'piasek_m'
            elif d < -26 and math.sin(cx * 0.21) * math.sin(cy * 0.17 + 1) > 0.55:
                m = 'diuna'
            else:
                m = 'piasek2' if math.sin(cx * 0.09 + 1.3) * math.sin(cy * 0.11 - 0.4) + 0.3 * math.sin(cx * 0.31 + cy * 0.27) > 0.45 else 'piasek'
            b = bm(m)
            b.faces.new([b.verts.new(p) for p in q])
    if not path:      # v02: the terrain's dune covers it
        return
    # the sand path in through the gully: a trodden strip
    pts = [(-6.0, -71.0), (-5.0, -60.0), (-3.0, -52.0), (0.0, -46.0)]
    for k in range(len(pts) - 1):
        a, b_ = Vector((*pts[k], 0)), Vector((*pts[k + 1], 0))
        nrm = Vector((-(b_ - a).y, (b_ - a).x, 0)).normalized()
        q = []
        for p in (a, b_):
            for s in (-1, 1):
                r = p + nrm * s * 2.6
                q.append((r.x, r.y, gz(r.x, r.y) + 0.06))
        quad('piasek_m', q[0], q[2], q[3], q[1])


def build_all():
    sand()
    cliffs()
    sea_rocks()
    arch()
    tide_pools()
    crab_ground()
    camp()
    jetty()
    driftwood()
    kelp()


# ================================================================ v02: natural rock, the sandbar's rim
# (2026-12-24, critics 64: a blocky arch, thin square green caps, a sandbar without interest.) The cliffs are now one
# broken rock face with ledges, clefts and turf that sags over the lip and falls away behind; the arch is five huge
# boulders; the stacks are worn by the water; round the Elite's sandbar (its circle at (-8, 18), r 17, stays free) an old
# ship's ribs, three giant shells, weed. Everything else, the layout and the origin are v01's.
PAL.update({'sosna': '#2C4B38', 'sosna2': '#3A5C42'})
ROCKS = ('skala', 'skala', 'skala2', 'skala3')
ELITE = (-8.0, 18.0, 17.0)


def tri(m, a, b_, c):
    b = bm(m)
    b.faces.new([b.verts.new(X() @ Vector(p)) for p in (a, b_, c)])


TOPS = []       # the last `crag`'s facets as rings of points (`sod` lays its turf on them)
CRAGS = []      # every boulder laid by `crag`: (group, centre, half sizes, turn); the kit's collision reads it


def crag(c, s, seed, n=20, rot=(0, 0, 0), mats=ROCKS, sq=0.7, floor=None, wet=0.8, light='skala3', cut=None):
    """One huge angular boulder: a squarish hull whose facets take their tone from where they look (light tops, dark wet
    feet). floor: nothing under this height."""
    rr = random.Random(seed)
    M = X() @ mtx(c, rot)
    CRAGS.append((G, tuple(M.translation), tuple(s), rot[2]))
    pts = []
    f = lambda v: math.copysign(abs(v) ** sq, v)
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.39996 + rr.uniform(-0.35, 0.35)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.8, 1.06)
        p = M @ Vector((f(rad * math.cos(a)) * k * s[0], f(rad * math.sin(a)) * k * s[1], f(z) * k * s[2]))
        if floor is not None and p.z < floor:
            p.z = floor
        pts.append(p)
    b = bmesh.new()
    r = bmesh.ops.convex_hull(b, input=[b.verts.new(p) for p in pts])
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.12, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    TOPS[:] = [([v.co.copy() for v in fc.verts], fc.normal.copy()) for fc in b.faces]
    for fc in b.faces:
        q = fc.calc_center_median()
        if floor is not None and fc.normal.z < -0.9 and q.z < floor + 0.05:
            continue
        m = 'skala_m' if q.z < wet and 'skala' in mats else light if light and fc.normal.z > 0.55 else rr.choice(mats)
        t = bm(m)
        t.faces.new([t.verts.new(v.co) for v in fc.verts])
    b.free()


def turf(c, r, z, seed, n=10, ry=None, rise=0.9, hang=1.6, rag=(0.82, 1.12)):
    """A cap of turf on a rock's top: a low uneven hump whose ragged edge hangs over the sides."""
    rr = random.Random(seed)
    ry = ry or r
    x, y = c
    top = (x + rr.uniform(-0.2, 0.2) * r, y + rr.uniform(-0.2, 0.2) * ry, z + rise)
    a0 = rr.uniform(0, 1)
    ring, low = [], []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        k = rr.uniform(*rag)
        ring.append((x + r * k * math.cos(a), y + ry * k * math.sin(a), z + rr.uniform(-0.1, 0.35)))
        k *= 1.04
        low.append((x + r * k * math.cos(a), y + ry * k * math.sin(a), z - hang * rr.uniform(0.25, 1.0)))
    for i in range(n):
        j = (i + 1) % n
        tri('murawa' if rr.random() < 0.6 else 'murawa2', ring[i], ring[j], top)
        quad('murawa2', low[i], low[j], ring[j], ring[i])


def sod(r, seed, n=9, rag=(0.55, 1.1), steep=0.5, c=None):
    """Turf grown on the boulder `crag` laid last: its own upward facets cut out by a ragged outline and raised by a hand's
    breadth, so the green lies on every facet and never bridges a gap; the outline stops where the rock falls away.
    Returns the top of the turf in its middle."""
    rr = random.Random(seed)
    up = [(ps, nn) for ps, nn in TOPS if nn.z > 0.12]

    def ground(x, y):
        best = None
        for ps, nn in up:
            if all((b_.x - a.x) * (y - a.y) - (b_.y - a.y) * (x - a.x) > -1e-6 for a, b_ in zip(ps, ps[1:] + ps[:1])):
                z = ps[0].z - (nn.x * (x - ps[0].x) + nn.y * (y - ps[0].y)) / nn.z
                if best is None or z > best[0]:
                    best = (z, nn.z)
        return best

    if c is None:           # the middle of the boulder's flat top
        w = [(sum(ps, Vector()) / len(ps), sum(((ps[i] - ps[0]).cross(ps[i + 1] - ps[0]).length for i in range(1, len(ps) - 1))))
             for ps, nn in up if nn.z > 0.6]
        if not w:
            return None
        c = sum((q * k for q, k in w), Vector()) / sum(k for _, k in w)
    ox, oy = c[0], c[1]
    ring, thick = [], rr.uniform(0.2, 0.28)
    b = bmesh.new()
    a0 = rr.uniform(0, 1)
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / n
        want = r * rr.uniform(*rag)
        d = 0.3
        while d < want:
            g = ground(ox + (d + 0.1) * math.cos(a), oy + (d + 0.1) * math.sin(a))
            if g is None or g[1] < steep:
                break
            d += 0.1
        if d < want:        # a lip over the edge
            for k in (0.45, 0.3, 0.15):
                if ground(ox + (d + k) * math.cos(a), oy + (d + k) * math.sin(a)):
                    d += k * rr.uniform(0.4, 1.0)
                    break
        ring.append((ox + d * math.cos(a), oy + d * math.sin(a)))
    tone = [rr.choice(('murawa', 'murawa', 'murawa2')) for _ in up]
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        det = (p[0] - ox) * (q[1] - oy) - (p[1] - oy) * (q[0] - ox)
        if det < 1e-4:
            continue

        def bary(v):
            u = ((v[0] - ox) * (q[1] - oy) - (v[1] - oy) * (q[0] - ox)) / det
            w = ((p[0] - ox) * (v[1] - oy) - (p[1] - oy) * (v[0] - ox)) / det
            return u, w, 1 - u - w

        for (ps, nn), m in zip(up, tone):
            poly = list(ps)
            for side in range(3):                       # the facet inside this wedge of the outline
                out = []
                for a, b_ in zip(poly, poly[1:] + poly[:1]):
                    fa, fb = bary(a)[side], bary(b_)[side]
                    if fa >= -1e-7:
                        out.append(a)
                    if (fa >= -1e-7) != (fb >= -1e-7):
                        out.append(a.lerp(b_, fa / (fa - fb)))
                poly = out
                if not poly:
                    break
            poly = [v for k, v in enumerate(poly) if (v - poly[k - 1]).length > 2e-3]
            if len(poly) < 3:
                continue
            top = [v + Vector((0, 0, thick)) for v in poly]
            fc = b.faces.new([b.verts.new(v) for v in top])
            fc.material_index = ('murawa', 'murawa2').index(m)
            for k in range(len(poly)):                  # the turf's cut edge, down into the rock
                a, b_ = k, (k + 1) % len(poly)
                if abs(bary(poly[a])[2]) < 1e-3 and abs(bary(poly[b_])[2]) < 1e-3:
                    dn = Vector((0, 0, 0.12))
                    quad('murawa2', poly[a] - dn, poly[b_] - dn, top[b_], top[a])
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.02)
    bmesh.ops.dissolve_limit(b, angle_limit=0.05, verts=b.verts, edges=b.edges, delimit={'MATERIAL'})
    for fc in bmesh.ops.triangulate(b, faces=b.faces)['faces']:
        tri(('murawa', 'murawa2')[fc.material_index], *(v.co for v in fc.verts))
    b.free()
    if '--caps' in argv:
        print('CAP', seed, [round(q, 1) for q in (ox, oy, ground(ox, oy)[0] if ground(ox, oy) else -1)], 'r', round(r, 1))
    g = ground(ox, oy)
    return Vector((ox, oy, g[0] + 0.3)) if g else None


def tuft(x, y, z, s, seed):
    """Coarse grass: a few upright blades, seen from both sides."""
    rr = random.Random(seed)
    for k in range(5):
        a = rr.uniform(0, 6.28)
        dx, dy = 0.28 * s * math.cos(a), 0.28 * s * math.sin(a)
        tip = (x + rr.uniform(-0.7, 0.7) * s, y + rr.uniform(-0.7, 0.7) * s, z + s * rr.uniform(1.0, 1.7))
        p, q = (x + dx, y + dy, z), (x - dx, y - dy, z)
        m = 'murawa' if k % 2 else 'murawa2'
        tri(m, p, q, tip)
        tri(m, q, p, tip)


def bent_pine(x, y, z, s, lean, seed):
    """A seaside pine bent by the wind: a crooked trunk, three flat clumps of needles, each
    sitting on a branch's end or in the clump under it."""
    rr = random.Random(seed)
    p = [Vector((x, y, z - 0.6)), Vector((x + 0.5 * lean[0] * s, y + 0.5 * lean[1] * s, z + 3.4 * s)), Vector((x + 2.6 * lean[0] * s, y + 2.6 * lean[1] * s, z + 6.4 * s))]
    log('pal', p[0], p[1], 0.5 * s, 5, 0.4 * s)
    log('pal', p[1], p[2], 0.4 * s, 5, 0.22 * s)
    side = p[1] + Vector((-1.4 * lean[0], -1.4 * lean[1], 1.8)) * s
    beam('pal', p[1], side, 0.32 * s)
    up = p[2] + Vector((-1.5 * lean[0], -1.5 * lean[1], 1.0)) * s
    beam('pal', p[2] - Vector((0, 0, 0.2)) * s, up, 0.26 * s)
    for k, (q, r) in enumerate(((p[2], 2.8), (up, 2.1), (side, 1.9))):
        pts = []          # a flat ragged clump round its branch's end
        for (z0, k0, n) in ((-0.32, 0.55, 5), (0.05, 1.0, 7), (0.62, 0.5, 5)):
            a0 = rr.uniform(0, 6.28)
            for i in range(n):
                a, f = a0 + 2 * math.pi * i / n, k0 * rr.uniform(0.8, 1.12) * r * s
                pts.append((q.x + f * math.cos(a), q.y + 0.86 * f * math.sin(a), q.z + (z0 + rr.uniform(-0.14, 0.14)) * s))
        hull('sosna' if k % 2 == 0 else 'sosna2', pts)


def cliffs2():
    """The ring of cliffs as one worn rock face on v01's foot lines: buttresses and clefts, a broken ledge half-way with
    grass on it, turf sagging over the lip, a grassy back falling to the land outside."""
    setg('klify')
    for side, line in ((-1, CLIFF_L), (1, CLIFF_R)):
        rr = random.Random(211 + side)
        # the foot line with rounded corners, a column every ~3.4 studs
        fine = [p for p, _ in walk(line, 1.0)]
        sm = []
        for i in range(len(fine)):
            w = fine[max(0, i - 5):i + 6]
            sm.append(sum(w, Vector()) / len(w))
        sm[0], sm[-1] = fine[0], fine[-1]
        cols = [sm[i] for i in range(0, len(sm), 3)]
        if (cols[-1] - sm[-1]).length > 1.0:
            cols.append(sm[-1])
        n = len(cols)
        rows, tr = [], []
        ph = rr.uniform(0, 6)
        butt = 0.0
        for i, p in enumerate(cols):
            t = (cols[min(i + 1, n - 1)] - cols[max(i - 1, 0)]).normalized()
            nrm = Vector((t.y, -t.x, 0))
            if nrm.dot(p - Vector((0, -8, 0))) < 0:
                nrm = -nrm
            back = max(0.0, min(1.0, (-p.y + 10) / 62.0))
            e = min(i, n - 1 - i) / 5.0
            H = (13.0 + 11.0 * back) * (0.86 + 0.13 * math.tanh(2.2 * math.sin(i * 0.47 + ph)) + 0.07 * math.sin(i * 1.3 + 2 * ph)) + rr.uniform(-0.8, 0.8)
            H *= min(1.0, 0.34 + 0.66 * e)
            H = max(H, 4.0)
            if i % 3 == 0:           # buttress or cleft for the next columns
                butt = rr.choice((-0.8, 0.4, 2.0, 3.4))
            g = min(gz(p.x, p.y), 3.0) - 1.4
            lh = rr.uniform(0.44, 0.6)
            prof = [(-0.5, 0.0), (0.1, 0.17), (0.7, 0.36), (1.0, lh), (3.0 + rr.uniform(0, 1.0), lh + 0.05), (3.4, 0.8), (4.2, 1.0)]
            col = []
            for k, (o, f) in enumerate(prof):
                oo = o + butt * (0.55 if k == 0 else 1.0) * (0.6 if k > 3 else 1.0) + rr.uniform(-0.55, 0.55)
                oo = max(oo, -0.9)
                q = p + nrm * oo + t * rr.uniform(-0.5, 0.5)
                col.append(Vector((q.x, q.y, g + (H + 1.4) * f + (rr.uniform(-0.6, 0.6) if 0 < k < 6 else 0))))
            rows.append(col)
            lip = col[-1]
            zt = lip.z
            off = 4.2 + butt * 0.6
            q1 = p + nrm * (off - 0.75)
            q2 = p + nrm * (off + 5.0 + rr.uniform(-0.7, 0.7))
            bk = rr.uniform(-1.4, 0.8) if i % 2 else 0.4
            q3 = p + nrm * (off + 7.0 + bk + rr.uniform(-0.5, 0.5))
            q4 = p + nrm * (off + 7.8 + bk + rr.uniform(-0.4, 0.4))
            q5 = p + nrm * (off + 10.0 + bk * 0.6 + rr.uniform(-0.8, 0.8))
            q6 = p + nrm * (off + 11.2 + bk * 0.6 + rr.uniform(-0.6, 0.6))
            hb = zt - 2.0
            f4 = rr.uniform(0.3, 0.52)
            tr.append([Vector((q1.x, q1.y, zt - rr.choice((0.3, 0.6, 1.2, 2.6)))), Vector((q1.x, q1.y, zt + 0.45)) + nrm * 0.25,
                       Vector((q2.x, q2.y, zt + rr.uniform(0.3, 1.3))), Vector((q3.x, q3.y, 2.0 + hb * rr.uniform(0.74, 0.92))),
                       Vector((q4.x, q4.y, 2.0 + hb * f4)), Vector((q5.x, q5.y, 2.0 + hb * (f4 - rr.uniform(0.05, 0.14)))), Vector((q6.x, q6.y, 1.6))])
        for i in range(n - 1):
            a, b_ = rows[i], rows[i + 1]
            flip = side > 0
            for k in range(6):
                q = [a[k], b_[k], b_[k + 1], a[k + 1]]
                zc = sum(v.z for v in q) / 4
                nz = (q[1] - q[0]).cross(q[3] - q[0]).normalized().z
                if k == 3:
                    m = rr.choice(('murawa2', 'murawa', 'skala3', 'skala3'))
                else:
                    m = 'skala_m' if zc < 0.9 else rr.choice(('skala2', 'skala', 'skala2')) if k < 3 else rr.choice(('skala', 'skala3', 'skala'))
                d = rr.random() < 0.5
                ts = ((0, 1, 2), (0, 2, 3)) if d else ((0, 1, 3), (1, 2, 3))
                for j, (u, v, w) in enumerate(ts):
                    mm = m if j == 0 or k == 3 or rr.random() < 0.6 or zc < 0.9 else rr.choice(ROCKS)
                    tri(mm, *( (q[u], q[v], q[w]) if flip else (q[w], q[v], q[u]) ))
            ta, tb = tr[i], tr[i + 1]
            for k in range(6):       # the land side: turf, a rock band, a grassy shelf, rock down to the ground
                q = [ta[k], tb[k], tb[k + 1], ta[k + 1]]
                for (u, v, w) in ((0, 1, 2), (0, 2, 3)):
                    m = 'murawa2' if k == 0 else rr.choice(('murawa', 'murawa', 'murawa2')) if k in (1, 2, 4) else rr.choice(ROCKS + (('murawa2',) if k == 3 else ()))
                    tri(m, *((q[u], q[v], q[w]) if flip else (q[w], q[v], q[u])))
        for i, nxt in ((0, 1), (n - 1, n - 2)):          # the open ends of the run walled up
            loop = rows[i] + tr[i][1:] + [Vector((rows[i][0].x, rows[i][0].y, 1.0))]
            c = sum(loop, Vector()) / len(loop)
            c += (c - (rows[nxt][3] + tr[nxt][3]) / 2) * 0.5
            for u, v in zip(loop, loop[1:]):
                m = rr.choice(ROCKS)
                tri(m, u, v, c)
                tri(m, v, u, c)
        for i in range(4, n - 4, 5):       # bastions split off the face, their own turf on top
            p = cols[i]
            t = (cols[i + 1] - cols[i - 1]).normalized()
            zl = rows[i][6].z
            out = (rows[i][6] - rows[i][0]).normalized()
            q = Vector((p.x, p.y, 0)) + Vector((rows[i][3].x - p.x, rows[i][3].y - p.y, 0)) * 0.8
            f = rr.uniform(0.62, 0.92)
            g = gz(q.x, q.y) - 1.2
            hh = (zl - g) * f / 2
            w = rr.uniform(2.3, 3.4)
            crag((q.x, q.y, g + hh), (w * 1.15, w * 0.9, hh * 1.06), 1100 + i + 40 * side, 20, (rr.uniform(-0.08, 0.08), rr.uniform(-0.08, 0.08), math.atan2(t.y, t.x) + rr.uniform(-0.3, 0.3)), sq=0.55)
            sod(w * 0.95, 1150 + i + 40 * side, 8)
        for i in range(1, n - 1, 4):       # blocks at the foot of the land side
            o = (tr[i][6] - tr[i][2])
            o.z = 0
            q = tr[i][6] + o.normalized() * rr.uniform(-1.5, 0.3)
            w = rr.uniform(1.8, 3.4)
            if abs(q.x) > 71 or q.y < -69:
                continue
            crag((q.x, q.y, 2.2 + w * 0.5), (w * 1.2, w, w * 1.1), 1500 + i + 40 * side, 14, (0.1, rr.uniform(-0.2, 0.2), rr.uniform(0, 3)))
            if i % 8 == 1:
                sod(w * 0.95, 1550 + i + 40 * side, 8)
        for i in range(2, n - 2):          # grass on the crest and the ledge
            if rr.random() < 0.6:
                v = tr[i][1].lerp(tr[i][2], rr.uniform(0.1, 0.6))
                tuft(v.x, v.y, v.z - 0.1, rr.uniform(0.6, 1.0), 3000 + i + 100 * side)
        for i, sz, w in (((7, 1.25, 0.5), (9, 0.95, 0.75), (20, 1.1, 0.6)) if side < 0 else ((8, 1.0, 0.6), (17, 1.3, 0.5), (19, 0.9, 0.8))):
            if i < n:            # seaside pines bent by the wind on the heights
                v = tr[i][1].lerp(tr[i][2], w)
                bent_pine(v.x, v.y, v.z, sz, (0.5, -0.62), 2100 + i * 5)
        # rubble at the foot: some huge blocks fallen from the face
        for i in range(1, n - 1, 3):
            p = cols[i]
            inn = (Vector((0, -8, 0)) - p).normalized()
            q = p + inn * rr.uniform(0.6, 2.4) + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0))
            s = rr.uniform(1.3, 2.7)
            if math.hypot(q.x + 28, q.y + 46) < 7.5:       # the monsters' way out of their plaza stays open
                q = p - inn * 1.8
            if -22 < q.x < 9 and q.y < -48:                # and the way in
                q, s = p - inn * 1.6, min(s, 1.7)
            crag((q.x, q.y, gz(q.x, q.y) + s * 0.25), (s * rr.uniform(1.0, 1.4), s, s * rr.uniform(0.7, 1.0)), 900 + i + 50 * side, 12, (rr.uniform(-0.3, 0.3), 0, rr.uniform(0, 3)))
        # the two ends of each run closed by a great boulder
        for p, s, h in ((cols[0], 5.6, 6.6 if side < 0 else 5.2), (cols[-1], 5.6, 5.2 if side < 0 else 6.6)):
            t = Vector((0, -8, 0))
            o = (p - t).normalized()
            q = p + o * 5.0
            if q.y < -50:           # the gully keeps its width
                q.x += 1.9 * side
            crag((q.x, q.y, min(gz(p.x, p.y), 2.0) + 1.2), (s, s * 0.95, h), 990 + int(p.x), 18, (0.1, 0.12, rr.uniform(0, 3)))
            sod(s * 0.8, 995 + int(p.x), 9)
    # the gully's shoulders (v01's places): weathered outcrops (the third is a low bare shoulder of the
    # end boulder: higher, it broke through the turf)
    for (x, y, h, s) in ((-17, -60, 7, 1), (-15, -66, 5, 2), (7.4, -61.4, 5, 3), (4, -67, 5, 4)):
        z = gz(x, y) - 1
        crag((x, y, z + h * 0.42), (3.4, 3.8, h * 0.62), 1280 if s == 3 else 1200 + s, 16, (0.06, 0.08, 0.3 * s), floor=0.4)
        if s == 3:
            continue
        q = sod(3.2, 1210 + s, 9)
        tuft(q.x, q.y, q.z - 0.1, 0.8, 1220 + s)

def stack2(c, h, r, seed, lean=(0.0, 0.0), n=9, cap=(0.78, 9, (0.82, 1.12), 2.2)):
    """Sea stack worn by the waves: an undercut waist at the water, bulging tiers with ledges, a hanging turf cap."""
    rr = random.Random(seed)
    x, y = c
    z0 = BED - 0.6
    prof = [(0.0, 1.5), (0.09, 1.36), (0.16, 0.9), (0.24, 0.98), (0.32, 1.3), (0.47, 1.16), (0.54, 0.92), (0.66, 1.02), (0.8, 1.06), (0.92, 0.92), (1.0, 0.74)]
    if h < 12:
        prof = [prof[i] for i in (0, 2, 4, 5, 8, 10)]
        prof[1] = (0.3, 0.84)
        prof[2] = (0.42, 1.2)
    lob = [rr.uniform(0.74, 1.24) for _ in range(n)]
    rings = []
    for f, k in prof:
        cx, cy = x + lean[0] * f * h + rr.uniform(-0.4, 0.4) * r * min(f * 2, 1), y + lean[1] * f * h + rr.uniform(-0.4, 0.4) * r * min(f * 2, 1)
        rings.append([Vector((cx + r * k * lob[i] * rr.uniform(0.93, 1.07) * math.cos(2 * math.pi * (i + rr.uniform(-0.15, 0.15)) / n),
                              cy + r * k * lob[i] * rr.uniform(0.93, 1.07) * math.sin(2 * math.pi * (i + rr.uniform(-0.15, 0.15)) / n),
                              z0 + (h - z0) * f + rr.uniform(-0.35, 0.35) * (0 < f))) for i in range(n)])
    for a, b_ in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            zc = (a[i].z + b_[i].z) / 2
            m = 'skala_m' if zc < 1.2 else rr.choice(ROCKS)
            tri(m, a[i], a[j], b_[j])
            tri(m if zc < 1.2 or rr.random() < 0.6 else rr.choice(ROCKS), a[i], b_[j], b_[i])
    top = sum(rings[-1], Vector()) / n
    poly_ = bm('skala3')
    poly_.faces.new([poly_.verts.new(v) for v in rings[-1]])
    turf((top.x, top.y), r * cap[0], h + 0.1, seed + 5, cap[1], rise=1.0, hang=cap[3], rag=cap[2])
    tuft(top.x + 0.6, top.y, h + 0.7, 1.3, seed + 6)


def ragged_span(a, b_, secs, seed, n=10):
    """A bowed bridge of rock from a to b_ (x, y): secs = (place along it from -1 to 1, height of its middle, half width,
    half height); broken facets in the boulders' tones, turf along its back sagging over the edges. The convex `crag`
    cannot have an underside that arches."""
    rr = random.Random(seed)
    a, b_ = Vector((*a, 0)), Vector((*b_, 0))
    mid, half = (a + b_) / 2, (b_ - a) / 2
    side = Vector((-half.y, half.x, 0)).normalized()
    rings = []
    for t, z, w, h in secs:
        c = mid + half * t
        ring = []
        for i in range(n):
            an = 2 * math.pi * (i + 0.5 + rr.uniform(-0.16, 0.16)) / n
            f = lambda v: math.copysign(abs(v) ** 0.7, v)
            k = rr.uniform(0.86, 1.08)
            p = c + side * (f(math.cos(an)) * w * k) + half.normalized() * rr.uniform(-0.5, 0.5)
            ring.append(Vector((p.x, p.y, z + f(math.sin(an)) * h * k)))
        rings.append(ring)
    for u, v in zip(rings, rings[1:]):
        cu, cv = sum(u, Vector()) / n, sum(v, Vector()) / n
        for i in range(n):
            j = (i + 1) % n
            for q in (((u[i], u[j], v[j]), (u[i], v[j], v[i])) if rr.random() < 0.5 else ((u[i], u[j], v[i]), (u[j], v[j], v[i]))):
                nz = (q[1] - q[0]).cross(q[2] - q[0])
                if nz.dot(sum(q, Vector()) / 3 - (cu + cv) / 2) < 0:
                    q, nz = q[::-1], -nz
                nz.normalize()
                tri('skala3' if nz.z > 0.55 else 'skala2' if nz.z < -0.5 else rr.choice(ROCKS), *q)
    # the turf: over the middle, thinning out before both ends
    rows = []
    for r_, (t, z, w, h) in zip(rings, secs):
        if abs(t) > 0.72:
            continue
        c = mid + half * t
        k = (1.0 - 0.5 * abs(t)) * rr.uniform(0.86, 1.04)
        top = z + h * 0.86
        e = [c + side * (s_ * w * k * rr.uniform(0.86, 1.02)) for s_ in (-1, 1)]
        rows.append([Vector((e[0].x, e[0].y, top - rr.uniform(1.3, 2.6))) - side * 0.35, Vector((e[0].x, e[0].y, top + rr.uniform(0.1, 0.4))),
                     Vector((c.x, c.y, top + rr.uniform(0.7, 1.1))), Vector((e[1].x, e[1].y, top + rr.uniform(0.1, 0.4))),
                     Vector((e[1].x, e[1].y, top - rr.uniform(1.3, 2.6))) + side * 0.35])
    ends = [sum(rows[0], Vector()) / 5 - half.normalized() * 1.6, sum(rows[-1], Vector()) / 5 + half.normalized() * 1.6]
    for u, v in zip(rows, rows[1:]):
        for i in range(4):
            m = 'murawa2' if i in (0, 3) or rr.random() < 0.35 else 'murawa'
            tri(m, u[i], u[i + 1], v[i + 1])
            tri(m, u[i], v[i + 1], v[i])
    for row, e, s_ in ((rows[0], ends[0], -1), (rows[-1], ends[1], 1)):
        e.z = min(p.z for p in row) - 0.2
        for i in range(4):
            tri('murawa2', *((row[i], row[i + 1], e) if s_ > 0 else (row[i + 1], row[i], e)))
    return [r[2] for r in rows]


def arch2():
    """The sea arch: four huge irregular boulders, the headland's leg, the leg in the water undercut by the waves, a
    shoulder on each, and the bowed keystone that grows out of both shoulders, turf on its back."""
    setg('skaly')
    fl = BED - 0.6
    dark = dict(floor=fl)
    d = math.atan2(40.0 - 27.0, 37.0 - 55.0)
    crag((57.0, 25.6, 5.2), (7.6, 7.2, 10.6), 1301, 30, (0.05, 0.1, 0.4), sq=0.6, **dark)      # the headland's leg
    crag((53.6, 28.1, 13.8), (6.0, 5.8, 5.4), 1302, 26, (0.06, 0.05, d + 0.3), sq=0.6)            # its shoulder
    sod(4.2, 1351, 10)
    crag((35.6, 41.0, 1.4), (6.6, 6.0, 7.0), 1303, 26, (0, 0.08, 1.0), sq=0.6, **dark)          # the leg in the water
    crag((37.0, 40.0, 11.4), (5.4, 5.2, 6.8), 1304, 26, (0.1, 0.12, d - 0.4), sq=0.6)
    span = ((-1.0, 13.6, 2.6, 2.6), (-0.8, 15.9, 3.5, 3.0), (-0.52, 18.0, 4.2, 2.9), (-0.18, 19.5, 4.5, 2.6),
            (0.18, 19.7, 4.4, 2.5), (0.52, 18.4, 4.2, 2.9), (0.8, 16.3, 3.6, 3.1), (1.0, 14.0, 2.7, 2.6))
    crest = ragged_span((53.4, 28.2), (35.8, 40.9), span, 1305)                                 # the keystone
    CRAGS.append((G, (44.6, 34.55, 18.6), (11.0, 4.6, 2.9), d))
    for k, i in enumerate((0, 1, 2, 3)):
        if i < len(crest):
            tuft(crest[i].x, crest[i].y, crest[i].z - 0.15, 1.5, 1360 + k)
    for j, (x, y, s) in enumerate(((50.4, 22.6, 2.4), (60.6, 32.6, 2.8), (43.6, 43.6, 2.2), (31.4, 38.0, 1.9), (47.6, 31.4, 1.6))):
        crag((x, y, BED + s * 0.8), (s, s * 0.85, s * 1.1), 1370 + j, 12, (0, 0.2, j), floor=fl)


def sea_rocks2():
    setg('skaly')
    stack2((-41.0, 33.0), 23.0, 5.0, 31, (0.03, -0.02), 11)
    crag((-44.6, 31.0, 2.0), (3.4, 3.0, 7.4), 34, 18, (0.1, -0.16, 0.6), floor=BED - 0.6)       # a shoulder split off it
    sod(2.8, 35, 8)
    stack2((-55.0, 44.0), 15.0, 4.0, 32, (-0.04, 0.03))
    stack2((20.0, 43.0), 9.5, 3.0, 33, (0.05, 0.0), 8, cap=(0.6, 13, (0.68, 1.2), 1.7))
    for (x, y, z, m) in ((-36.0, 31.0, 0.1, 'anemon'), (-37.0, 36.0, 0.0, 'anemon2'), (-50.6, 42.0, 0.1, 'anemon'), (40.2, 37.8, 0.1, 'anemon2'),
                         (41.2, 42.4, 0.2, 'anemon'), (50.4, 22.4, 1.6, 'anemon'), (16.9, 41.5, 0.1, 'anemon2')):
        anemone((x, y, z - 0.4), 1.2, m)
    rr = random.Random(41)
    for k, (x, y) in enumerate(((-34, 24), (28, 30), (-32, 41), (46, 12), (-59, 27), (32, 47), (-47, 39))):
        s = rr.uniform(1.6, 2.8)
        crag((x, y, gz(x, y) + 0.8), (s, s * 0.8, 2.8 + rr.uniform(0, 1.0)), 1600 + k, 11, (0.1, 0.2, k))


# ---------------------------------------------------------------- the sandbar's rim
def rib(x, side, h, w, broken=1.0, m='kadlub2'):
    """One frame of the wreck in its local frame (keel along X): four beams curving out and up."""
    w *= 1.2
    pts = [(0.3 * side, 0.0), (0.66 * w * side, 0.12 * h), (1.0 * w * side, 0.38 * h), (0.98 * w * side, 0.72 * h), (0.7 * w * side, h)]
    n = max(2, int(round(4 * broken)))
    for k in range(n):
        (ya, za), (yb, zb) = pts[k], pts[k + 1]
        beam(m, (x, ya, za), (x + 0.12 * k, yb, zb), 1.15 - 0.13 * k, 0.95 - 0.08 * k)
    if n < 4:              # a splintered end
        ya, za = pts[n]
        hull('sloj', [(x + dx, ya + dy, za - 0.2) for dx in (-0.25, 0.25) for dy in (-0.25, 0.25)] + [(x + 0.2, ya + 0.1 * side, za + 1.2)])


def bar_wreck():
    """An old ship's bones on the shoal beyond the sandbar: the keel, the ribs, the stem with a few planks left."""
    setg('wreck')
    rr = random.Random(301)
    with local((-4.4, 47.4, -1.6), 0.56, rx=0.2):
        log('kadlub2', (-19.0, 0, 0.0), (15.0, 0, 0.1), 0.75, 6, 0.7)
        log('kadlub', (-17.0, 0, 1.0), (10.0, 0, 1.1), 0.45, 5, 0.4)
        for k in range(9):
            x = -16.4 + k * 3.5
            h = (6.4, 8.4, 9.6, 10.4, 10.8, 10.6, 10.0, 9.0, 7.6)[k]
            w = (3.6, 4.6, 5.2, 5.5, 5.6, 5.4, 4.8, 3.8, 2.6)[k]
            rib(x, 1, h, w, (1, 0.75, 1, 1, 0.5, 1, 0.75, 1, 1)[k], 'kadlub2' if k % 3 else 'kadlub')
            if k != 3:
                rib(x, -1, h, w, (0.75, 1, 0.5, 1, 1, 0.75, 1, 1, 1)[k], 'kadlub' if k % 3 == 1 else 'kadlub2')
        stem = [(14.6, 0, 0.1), (17.4, 0, 2.6), (18.8, 0, 6.4), (19.6, 0, 11.6), (21.4, 0, 14.0)]       # the stem and its scroll
        for a, b_ in zip(stem, stem[1:]):
            beam('kadlub2', a, b_, 1.0, 0.8)
        hull('kadlub', [(21.0, -0.5, 13.4), (21.0, 0.5, 13.4), (23.0, -0.35, 14.0), (23.0, 0.35, 14.0), (22.6, 0, 15.4), (21.2, 0, 15.2)])
        for s in (-1, 1):                # strakes still nailed to the bow frames
            for j, (z, x0) in enumerate(((3.4, 4.6), (5.0, 7.8), (6.8, 5.6), (8.4, 9.6))):
                if s > 0 and j == 2:
                    continue
                p0 = Vector((x0, s * 1.16 * (5.0 - 0.28 * (x0 - 4.6)), z))
                p1 = Vector((11.8, s * 3.2, z + 0.3))
                p2 = Vector((18.4 + 0.12 * z, s * 0.35, z + 0.8))
                beam('mokry' if j == 0 else 'stare2', p0, p1, 1.2, 0.26)
                beam('mokry' if j == 0 else 'stare2', p1, p2, 1.2, 0.26)
        log('stare', (-3.0, 0.4, 0.6), (-5.4, -2.6, 6.2), 0.62, 7, 0.52)          # the mast snapped low, its splinters
        for k, (dx, dy, l) in enumerate(((0.2, 0.2, 1.7), (-0.25, 0.1, 1.1), (0.0, -0.3, 1.4))):
            hull('sloj', [(-5.4 + dx + ex_, -2.6 + dy + ey_, 6.0) for ex_ in (-0.2, 0.2) for ey_ in (-0.2, 0.2)] + [(-5.6 + dx * 1.6, -2.9 + dy, 6.2 + l)])
        log('stare2', (-13.0, 1.8, 1.0), (1.4, 3.4, 1.5), 0.5, 6, 0.36)          # the rest of it lying along the hold
        for k, (x, s, z) in enumerate(((-9.4, 1, 6.6), (-12.9, -1, 5.6))):       # rags of sail caught on two frames
            a, b_ = Vector((x - 0.6, s * 5.7, z)), Vector((x + 3.2, s * 5.9, z + 0.5))
            for u, l in ((0.0, 3.2), (0.36, 4.4), (0.7, 2.4)):
                p0, p1 = a.lerp(b_, u), a.lerp(b_, u + 0.34)
                lo = (p0 + p1) / 2 + Vector((0.4, 0.5 * s, -l))
                for f in ((p0, p1, lo), (p1, p0, lo)):
                    tri('plotno2' if u else 'plotno', *f)
        for k in range(8):               # weed hanging from the frames
            x, s = -16.4 + 3.5 * rr.randint(0, 8), rr.choice((-1, 1))
            y, z, l = s * rr.uniform(3.6, 5.2), rr.uniform(3.4, 5.6), rr.uniform(1.8, 3.2)
            ribbon('kelp' if k % 2 else 'kelp2', [(x + 0.4, y, z), (x + 0.5, y + 0.1, z - l * 0.5), (x + 0.2, y - 0.1 * s, z - l)], 0.6, (0, 1, 0))
        barrel((-11.6, 1.6, 0.6), 1.1, 'stare')
        with local((4.6, 1.8, 0.8), 0.4):
            boxr('deski', -1.2, 1.2, -0.8, 0.8, 0, 1.1)
            boxr('metal', -1.25, 1.25, -0.84, 0.84, 0.35, 0.5)
            hull('drewno', [(sx * 1.2, sy * 0.8, 1.1) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.15, sy * 0.45, 1.7) for sx in (-1, 1) for sy in (-1, 1)])
    for x, y, m in ((-19.0, 38.6, 'anemon'), (-10.4, 41.6, 'anemon2'), (1.2, 46.4, 'anemon')):
        anemone((x, y, -1.8), 2.0, m)


def clam(c, s, rz, seed):
    """A giant clam, gaping: two fluted valves, a dark mouth, a glint of pearl."""
    with local(c, rz, s):
        n = 7
        for up in (0, 1):
            M = mtx((0, 0, 0), (0.62 if up else -0.12, 0, 0))
            rim, mid = [], []
            for i in range(n + 1):
                a = math.pi * i / n
                k = 1.0 if i % 2 else 0.86
                rim.append(M @ Vector((3.0 * k * math.cos(a), -2.6 * k * math.sin(a) + 0.0, (0.75 if up else -0.1) + (0.34 if i % 2 else 0))))
                mid.append(M @ Vector((1.9 * math.cos(a), -1.4 * math.sin(a) + 0.4, 1.75 if up else -0.7)))
            hinge = M @ Vector((0, 0.9, 0.9 if up else -0.2))
            for i in range(n):
                m = 'muszla' if i % 2 else 'muszla3'
                f = [rim[i], rim[i + 1], mid[i + 1], mid[i]]
                quad(m, *(f if not up else f[::-1])) if False else None
                quad(m, *(f[::-1] if up else f))
                quad('muszla2', *(f if up else f[::-1]))
                g = (mid[i], mid[i + 1], hinge)
                tri(m, *(g[::-1] if up else g))
                tri('muszla2', *(g if up else g[::-1]))
        ell('perla', (0.2, -0.8, 0.45), (0.55, 0.55, 0.55), 7, 4)


def whelk(c, s, rz):
    """A giant whelk on its side, as tall as a man: whorls dwindling to a point, a flared lip."""
    with local(c, rz, s):
        prof = [(-2.5, 0.5), (-1.7, 1.7), (-0.4, 2.35), (0.7, 1.95), (0.95, 1.55), (1.9, 1.7), (2.7, 1.15), (2.9, 0.9), (3.6, 0.95), (4.3, 0.5), (5.4, 0.05)]
        n = 9
        rings = []
        for k, (x, r) in enumerate(prof):
            rings.append([Vector((x + 0.5 * (i / n - 0.5) * (k > 1), r * math.cos(2 * math.pi * i / n), 1.75 + r * math.sin(2 * math.pi * i / n) - 0.16 * x)) for i in range(n)])
        for k, (a, b_) in enumerate(zip(rings, rings[1:])):
            for i in range(n):
                j = (i + 1) % n
                quad('muszla_c' if k in (3, 6) else 'muszla2' if (k + i) % 4 == 0 else 'muszla', a[i], b_[i], b_[j], a[j])
        for k, (a0, x) in enumerate(((0.5, -0.5), (1.3, -0.5), (2.1, -0.5), (1.0, 1.9), (1.9, 1.9))):      # knobs
            r = 2.3 if x < 0 else 1.65
            hull('muszla_c', [(x + dx, r * math.cos(a0 + da), 1.8 + r * math.sin(a0 + da)) for dx, da in ((-0.4, 0), (0.4, 0), (0, -0.2), (0, 0.2))] + [(x, (r + 0.8) * math.cos(a0), 1.8 + (r + 0.8) * math.sin(a0))])
        lip = [(-3.0, -0.6, 0.0), (-3.4, -2.6, 0.6), (-2.0, -3.6, 1.6), (0.0, -3.3, 2.4), (0.6, -1.9, 2.6)]
        inn = [(-2.4, -0.4, 0.9), (-1.9, -1.6, 1.1), (-1.0, -2.1, 1.6), (0.0, -2.1, 2.0), (0.6, -1.6, 2.4)]
        for k in range(4):
            q = [lip[k], lip[k + 1], inn[k + 1], inn[k]]
            quad('muszla2', *q)
            quad('muszla', *q[::-1])


def scallop(c, s, rz, tilt):
    """A giant scallop standing on its edge in the sand: a ribbed fan."""
    x, y, z = c
    with local((x, y, z), rz, s, rx=tilt):
        n = 11
        rim, mid = [], []
        for i in range(n + 1):
            a = math.pi * (0.06 + 0.88 * i / n)
            k = 1.0 if i % 2 else 0.92
            rim.append(Vector((3.0 * k * math.cos(a), 0.0 if i % 2 else 0.3, 0.6 + 3.7 * k * math.sin(a))))
            mid.append(Vector((1.5 * math.cos(a), -0.55 + (0 if i % 2 else 0.2), 0.3 + 1.9 * math.sin(a))))
        h = Vector((0, 0.1, -0.7))
        for i in range(n):
            m = ('muszla2', 'muszla')[i % 2]
            for q, mm in (([rim[i + 1], rim[i], mid[i], mid[i + 1]], m), ([rim[i], rim[i + 1], mid[i + 1], mid[i]], 'muszla3')):
                quad(mm, *[tuple(p) for p in q])
            tri(m, mid[i + 1], mid[i], h)
            tri('muszla3', mid[i], mid[i + 1], h)
        hull('muszla_c', [(-1.1, -0.35, -0.8), (1.1, -0.35, -0.8), (-1.1, 0.35, -0.8), (1.1, 0.35, -0.8), (-0.9, 0, 0.2), (0.9, 0, 0.2)])


def starfish(x, y, z, r, seed, m='pancerz'):
    rr = random.Random(seed)
    a0 = rr.uniform(0, 6)
    for k in range(5):
        a = a0 + k * 2 * math.pi / 5
        p = lambda an, rad, zz: (x + rad * math.cos(an), y + rad * math.sin(an), z + zz)
        tri(m, p(a - 0.63, r * 0.36, 0), p(a, r, 0.02), p(a, 0, 0.24 * r))
        tri(m, p(a, r, 0.02), p(a + 0.63, r * 0.36, 0), p(a, 0, 0.24 * r))


def blade(x, y, z, h, a, m):
    """One broad blade of weed: up, bent over, to a point; both sides."""
    c, s = math.cos(a), math.sin(a)
    w = 0.34
    a0, a1 = (x - s * w, y + c * w, z), (x + s * w, y - c * w, z)
    b0, b1 = (x + 0.12 * h * c - s * w * 1.2, y + 0.12 * h * s + c * w * 1.2, z + 0.62 * h), (x + 0.12 * h * c + s * w * 1.2, y + 0.12 * h * s - c * w * 1.2, z + 0.62 * h)
    t = (x + 0.5 * h * c, y + 0.5 * h * s, z + h)
    for f in ((a0, a1, b1, b0), (b0, b1, a1, a0)):
        quad(m, *f)
    tri(m, b0, b1, t)
    tri(m, b1, b0, t)


def sandbar_rim():
    """Round the Elite's sandbar, all of it past its free circle: giant shells, weed, small life."""
    setg('lacha')
    rr = random.Random(331)
    ex, ey, er = ELITE
    clam((-30.4, 14.0, 0.7), 1.25, 1.15, 1)
    whelk((13.6, 27.6, 0.1), 1.05, -0.5)
    scallop((12.4, 8.4, 0.9), 1.2, -0.95, -0.28)
    scallop((15.4, 10.6, 0.3), 0.7, -0.4, -0.5)
    # weed: standing kelp and heaped wrack along the rim (the beach side left open)
    for k in range(17):
        a = math.radians(-22 + k * 224 / 16 + rr.uniform(-4, 4))
        d = er + rr.uniform(2.0, 4.6)
        x, y = ex + d * math.cos(a), ey + d * math.sin(a)
        if math.hypot(x + 30.4, y - 14) < 4.5 or math.hypot(x - 13.6, y - 27.6) < 4.5 or math.hypot(x - 12.4, y - 8.4) < 4.0:
            continue
        z = 0.35
        rock('kelp' if k % 2 else 'kelp2', (x, y, z), (rr.uniform(1.2, 2.1), rr.uniform(0.8, 1.2), 0.5), 3300 + k, 9, flat=0.3)
        for j in range(6):
            blade(x + rr.uniform(-1.3, 1.3), y + rr.uniform(-0.9, 0.9), z, rr.uniform(1.8, 4.4), rr.uniform(0, 6.28), ('kelp', 'kelp2', 'murawa2')[j % 3])
    for k in range(5):
        a = math.radians(10 + 45 * k)
        anemone((ex + 20.6 * math.cos(a), ey + 20.6 * math.sin(a), 0.2), 1.3, 'anemon2' if k % 2 else 'anemon')
    # flat small things on the bar itself: no hindrance
    for k in range(12):
        a, d = rr.uniform(0, 6.28), er * math.sqrt(rr.uniform(0.15, 1.0))
        x, y = ex + d * math.cos(a), ey + d * math.sin(a)
        if k % 2:
            starfish(x, y, 0.86, rr.uniform(0.9, 1.5), 3400 + k, ('pancerz', 'pancerz2', 'muszla2')[k % 3])
        else:
            shell((x, y, 0.86), rr, 1.5)


def build_v02():
    sand(path=False)
    cliffs2()
    sea_rocks2()
    arch2()
    tide_pools()
    crab_ground()
    camp()
    jetty()
    driftwood()
    kelp()
    bar_wreck()
    sandbar_rim()


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (-3.0, -60.0, DZ + 0.5)     # on the sand path in the gully, where the land road arrives
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- render-only scene
def render_crab(x, y, rz, s):
    """Render-only live crab (stand-in for the Tripo monster) to show pack scale."""
    z = gz(x, y)
    molt((x, y, z + 0.9 * s), rz, s, 'c_crab', 'c_crab2', seed=int(x * 7 + y))


def pine(x, y, z, s):
    cyl('c_trunk', (x, y, z), 0.6 * s, 4.0 * s, 5, 0.45 * s)
    for k, (dz, r) in enumerate(((3.0, 4.2), (6.0, 3.3), (8.8, 2.3))):
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + dz * s), r * s, 4.2 * s, 7, 0.0)


def context_scene(coll):
    setg('ctx')
    rr = random.Random(7)
    b = bmesh.new()
    vs = [b.verts.new(p) for p in ((-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0))]
    b.faces.new(vs)
    me = bpy.data.meshes.new('c_water')
    b.to_mesh(me)
    b.free()
    me.materials.append(water_material())
    ob = bpy.data.objects.new('c_water', me)
    ob.visible_shadow = False       # let the sun reach the sand bed through the water
    coll.objects.link(ob)
    # land above the cliffs: a grass tableland at z 16 behind the cove, falling to the sea at the horns
    TOP = 16.0
    land = [(-300, -70), (-68, 34), (-70, 14), (-70, -10), (-62, -34), (-44, -54), (-22, -64), (-12, -74), (2, -74),
            (12, -64), (30, -62), (46, -52), (60, -34), (68, -10), (69, 12), (66, 26), (300, -70), (300, -600), (-300, -600)]
    b = bm('c_grass')
    b.faces.new([b.verts.new((x, y, TOP)) for (x, y) in reversed(land)])
    # gully floor ramp from the land down to the beach path
    hull('c_dirt', [(-9, -110, TOP - 0.2), (1, -110, TOP - 0.2), (-9, -110, TOP + 0.1), (1, -110, TOP + 0.1),
                    (-10, -66, DZ - 0.5), (2, -66, DZ - 0.5), (-10, -66, DZ + 0.2), (2, -66, DZ + 0.2)])
    for (x0, x1) in () if '--cam' in argv else ((-22, -9), (1, 14)):     # (they would hide the boulders from close by)
        hull('c_rock', [(x, y, z) for x in (x0, x1) for y in (-110, -64) for z in (DZ - 1, TOP + 0.2)])
    # walls of the tableland behind the cliff chunks (fill gaps)
    for i in range(len(land) - 4):
        a, b_ = land[i], land[i + 1]
        if abs(a[0]) > 250 or abs(b_[0]) > 250 or (-13 < a[0] < 3 and -13 < b_[0] < 3):
            continue
        hull('c_rock2', [(a[0], a[1], -4), (b_[0], b_[1], -4), (a[0], a[1], TOP), (b_[0], b_[1], TOP),
                         (a[0] * 1.06, a[1] * 1.06 - 2, -4), (b_[0] * 1.06, b_[1] * 1.06 - 2, TOP)])
    for (a, b_) in (((-68, 34), (-300, -70)), ((66, 26), (300, -70))):
        for k in range(18):
            q = Vector((*a, 0)).lerp(Vector((*b_, 0)), k / 17)
            rock('c_rock2' if k % 2 else 'c_rock', (q.x, q.y, -3), (11, 9, TOP + 3.5), 2000 + k + a[0], 10, flat=0.9)
    for k in range(70):
        x, y = rr.uniform(-260, 260), rr.uniform(-320, -10)
        if inside((x, y), MASK) or (-30 < x < 20 and y > -130) or (-80 < x < 80 and y > -70):
            continue
        if y > 25:
            continue
        pine(x, y, TOP - 0.3, rr.uniform(1.1, 1.8))
    for (x, y) in ((-66, -40), (-60, -56), (-34, -66), (22, -70), (44, -62), (66, -44), (72, -20), (-74, 0), (-26, -76), (30, -80)):
        pine(x, y, TOP - 0.3, rr.uniform(1.2, 1.6))
    # far coast, islands, lighthouse on a cape to the east (Port Mgieł direction)
    for k in range(9):
        x = -900 + k * 230 + rr.uniform(-40, 40)
        y = 520 + rr.uniform(-80, 120)
        rock('c_isle', (x, y, -2), (rr.uniform(60, 120), rr.uniform(30, 60), rr.uniform(16, 40)), 300 + k, 12, flat=0.2)
    hull('c_rock2', [(x, y, z) for x in (220, 330) for y in (40, 120) for z in (-3, 14)])
    cyl('c_tower', (290, 90, 14), 5.0, 22, 8, 3.6)
    cyl('c_tower2', (290, 90, 24), 4.6, 4, 8, 4.2)
    cyl('c_lamp', (290, 90, 36), 2.8, 3.0, 8)
    cyl('c_tower2', (290, 90, 39), 3.6, 3.0, 8, 0.0)
    for k in range(12):
        x = -1200 + k * 220 + rr.uniform(-30, 30)
        y = -900 + rr.uniform(-80, 60)
        h = rr.uniform(170, 260)
        r = rr.uniform(110, 160)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    # figures (5 studs) and a render-only crab pack on the open sand
    figure(30.4, -25.6, gz(30.4, -25.6), math.radians(150))
    figure(-9.0, -34.2, gz(-9, -34.2), math.radians(-35))
    figure(-4.0, -58.0, gz(-4, -58), math.radians(10))
    figure(-10.0, -22.0, gz(-10, -22), math.radians(-30))
    for (x, y, a, s) in ((-28, -22, 1.0, 0.75), (-32, -15, 0.6, 0.65), (-21, -18, 1.4, 0.7), (-35, -27, 0.3, 0.6), (-25, -12, 1.8, 0.55)):
        render_crab(x, y, a, s)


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
    for nm, col, st in (('ogien', (1.0, 0.5, 0.16), 2.4), ('anemon', (0.3, 1.0, 0.85), 4.0), ('anemon2', (1.0, 0.45, 0.75), 3.5),
                        ('c_lamp', (1.0, 0.8, 0.45), 6.0)):
        fm = bpy.data.materials.get(nm)
        if fm:
            pn = fm.node_tree.nodes.get('Principled BSDF')
            pn.inputs['Emission Color'].default_value = (*col, 1)
            pn.inputs['Emission Strength'].default_value = st
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(68), 0, math.radians(200)), 'XYZ')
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
        o.visible_glossy = False
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-6.0, -84.0, 50.0), (0.0, -2.0, 0.0), 24),              # (1) approach down the gully from the land road
        ((-78.0, 66.0, 56.0), (6.0, -16.0, 0.0), 24),             # (2) 3/4 game camera from the sea, north-west
        ((-26.0, -48.0, gz(-26, -48) + 5.0), (30.0, 22.0, 4.0), 22),  # (3) player eye in the camp looking out to sea
        ((0.0, -10.0, 330.0), (0.0, -10.0, 0.0), 30),            # (4) plan view, orthographic (footprint)
        ((14.0, -18.0, 12.0), (34.0, -40.0, 1.0), 24),            # (5) check: camp
        ((-20.0, -10.0, 10.0), (-42.0, 12.0, 0.0), 24),           # (6) check: tide pools
        ((10.0, 4.0, 9.0), (44.0, 34.0, 6.0), 24),                # (7) check: arch and jetty
        ((10.0, -40.0, 7.0), (-6.0, -28.0, 2.0), 26),             # (8) check: the great shell, burrows
    ]
    only = [int(c) for c in arg('--shots', '123')]
    if '--cam' in argv:         # own close-ups: --cam "x,y,z,tx,ty,tz,lens;..." --closeups <dir>
        cam.data.clip_end = 6000
        for i, c in enumerate(arg('--cam').split(';'), 1):
            v = [float(q) for q in c.split(',')]
            cam.location = v[:3]
            look_at(cam, v[3:6])
            cam.data.lens = v[6]
            sc.render.filepath = os.path.join(arg('--closeups', HERE), 'close_%d.png' % i)
            bpy.ops.render.render(write_still=True)
            print('RENDER', sc.render.filepath)
        return
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.type = 'ORTHO' if i == 4 else 'PERSP'
        cam.data.ortho_scale = 150.0
        cam.data.clip_end = 6000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (build_all if VER == 'v01' else build_v02)()
    sc = bpy.context.scene
    model = bpy.data.collections.new('zatoka_krabow')
    sc.collection.children.link(model)
    objs = build_objects('kraby_', PAL, model)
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
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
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
