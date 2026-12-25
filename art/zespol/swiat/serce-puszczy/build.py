"""Serce Puszczy (swiat.serce-puszczy) v03: the living heart of Mroczny Bor and the seat of the forest folk.

A colossal ancient tree whose hollow foot is one room: the folk's lit door and landing look north to the road, a cleft
between braids of living roots looks south, and in the middle hangs the heart itself, a great knot of glowing sap over a
pool. From the south a stone path runs under two saplings bent into a gate, past two guardian stags of grown wood, the
nursery of the tree's seedlings and the bees. Round doors, windows, knot hollows and stacks of brackets on every side; a
stair up the west side to a gallery that runs round the trunk from the north door to a balcony over the heart's gate. The
great roots keep the ways under them open. (v02 of this file: git, 2026-12-24.)

1 stud = 1 Blender unit, Z up here, GLB is Y up; the north door faces -Y (the world's north), the heart's gate +Y. One mesh
per (part, colour): `<Part>_<Colour>__<RobloxMaterial>`. SOLIDS: what is solid (tools/kit/world_models.py reads it).

/tmp/bpyenv/bin/python art/zespol/swiat/serce-puszczy/build.py [--no-render] [--glb] [--shots 1,2,3,4]
    [--samples 24] [--res 1280x800] [--out v03]
"""
import math
import os
import random
import sys
import time

import bpy
import bmesh  # (bpy first)
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import kit  # noqa: E402  shared helpers: make_material, haze_material, look_at, hexlin

argv = sys.argv
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3, 4]
SAMPLES = 24
RES = (1280, 800)
OUTN = 'v03'
if '--shots' in argv:
    SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')]
if '--samples' in argv:
    SAMPLES = int(argv[argv.index('--samples') + 1])
if '--res' in argv:
    RES = tuple(int(v) for v in argv[argv.index('--res') + 1].split('x'))
if '--out' in argv:
    OUTN = argv[argv.index('--out') + 1]
OUT = os.path.join(HERE, OUTN)

# name: (hex sRGB, roughness, emission, Roblox material, mesh suffix)
MATS = {
    'kora_j': ('#8E7052', 0.92, 0, 'Wood', 'KoraJ'),         # sunlit slabs of bark
    'kora': ('#6F5641', 0.92, 0, 'Wood', 'Kora'),            # bark
    'bruzda': ('#43332A', 0.97, 0, 'Wood', 'Bruzda'),        # deep grooves
    'wnetrze': ('#7A5638', 0.9, 0, 'Wood', 'Wnetrze'),       # inside of the hollow
    'mech': ('#567A3A', 1.0, 0, 'Grass', 'Mech'),
    'mech_j': ('#7E9C48', 1.0, 0, 'Grass', 'MechJ'),
    'paproc': ('#3F7A48', 1.0, 0, 'Grass', 'Paproc'),
    'paproc_j': ('#5C9450', 1.0, 0, 'Grass', 'PaprocJ'),
    'liscie_a': ('#3E6A36', 0.95, 0, 'LeafyGrass', 'A'),
    'liscie_b': ('#4D7638', 0.95, 0, 'LeafyGrass', 'B'),
    'liscie_c': ('#35603A', 0.95, 0, 'LeafyGrass', 'C'),
    'liscie_jasne': ('#6C9446', 0.95, 0, 'LeafyGrass', 'Jasne'),   # sunlit tops of the clumps
    'liscie_ciemne': ('#26432C', 0.97, 0, 'LeafyGrass', 'Ciemne'),  # undersides
    'pnacza': ('#3F5F31', 0.95, 0, 'Grass', 'Pnacza'),
    'deski': ('#8A623F', 0.88, 0, 'WoodPlanks', 'Deski'),
    'deski_b': ('#765336', 0.9, 0, 'WoodPlanks', 'DeskiB'),
    'belki': ('#4A3526', 0.9, 0, 'Wood', 'Belki'),
    'drewno_j': ('#A5835A', 0.9, 0, 'Wood', 'DrewnoJ'),
    'sloma': ('#C2A05C', 0.97, 0, 'Fabric', 'Sloma'),
    'kamien': ('#8C887F', 0.93, 0, 'Slate', 'Kamien'),
    'kamien_c': ('#6B6963', 0.95, 0, 'Slate', 'KamienC'),
    'metal': ('#2E2D34', 0.55, 0, 'Metal', 'Metal'),
    'lina': ('#9A835A', 0.97, 0, 'Fabric', 'Lina'),
    'ziemia': ('#5F5242', 1.0, 0, 'Ground', 'Ziemia'),
    'sciezka': ('#6E5B45', 1.0, 0, 'Ground', 'Sciezka'),
    'ciemno': ('#1A1512', 1.0, 0, 'Wood', 'Ciemno'),
    'huba': ('#B27D4C', 0.95, 0, 'SmoothPlastic', 'Huba'),
    'huba_c': ('#8C5638', 0.95, 0, 'SmoothPlastic', 'HubaC'),
    'huba_j': ('#E0C795', 0.95, 0, 'SmoothPlastic', 'HubaJ'),
    'kapelusz': ('#A3543C', 0.9, 0, 'SmoothPlastic', 'Kapelusz'),
    'grzyb': ('#4FE3C4', 0.6, 1.1, 'Neon', 'Grzyb'),       # cold fungus glow
    'grzyb_n': ('#D8D2B8', 0.8, 0, 'SmoothPlastic', 'GrzybNoga'),
    'serce': ('#3FDDBB', 0.4, 1.5, 'Neon', 'Serce'),       # the heart's sap
    'serce_j': ('#A6FBE4', 0.4, 1.8, 'Neon', 'SerceJ'),
    'zyla': ('#48E0BE', 0.5, 1.3, 'Neon', 'Zyla'),
    'woda': ('#2FA596', 0.2, 0.5, 'Glass', 'Woda'),
    'runy': ('#7CD6FF', 0.5, 1.6, 'Neon', 'Runy'),         # carved glyph glow
    'ogien': ('#FFB35C', 0.6, 3.0, 'Neon', 'Ogien'),       # warm lantern / window
}

GEO = {}  # (part, mat) -> bmesh


def G(part, mat):
    k = (part, mat)
    if k not in GEO:
        GEO[k] = bmesh.new()
    return GEO[k]


def box(part, mat, M, s):
    bmesh.ops.create_cube(G(part, mat), size=1.0, matrix=M @ Matrix.Diagonal((s[0], s[1], s[2], 1)))


def beam(part, mat, a, b, w, h=None):
    """Square beam from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    x = d / L
    up = Vector((0, 0, 1)) if abs(x.z) < 0.95 else Vector((1, 0, 0))
    y = up.cross(x).normalized()
    z = x.cross(y)
    c = (a + b) / 2
    M = Matrix(((x.x, y.x, z.x, c.x), (x.y, y.y, z.y, c.y), (x.z, y.z, z.z, c.z), (0, 0, 0, 1)))
    box(part, mat, M, (L, w, h or w))


RNG = random.Random(7)

# ------------------------------------------------------------------------------------------------ trunk shape
DOOR_A = -math.pi / 2      # doorway faces south (-Y)
NCOL = 48
LOBES = 6                  # buttresses: a valley at each gate
NRIDGE = 12                # bark ridges round the trunk (4 columns each)


def base_r(z):
    """Mean radius: wide buttressed flare at the ground, waist ~17, swelling where the limbs split off."""
    z = max(z, 0)
    return 15.5 + 17.5 * math.exp(-z / 9.5) + 4.0 * math.exp(-((z - 60) / 9.0) ** 2)


def lobe_amp(z):
    return 0.05 + 0.25 * math.exp(-max(z, 0) / 9.0)


def twist(z):
    return max(0.0, z - 28.0) * 0.022            # straight up to the gallery, winding over it


def lean(z):
    return Vector((4.0 * math.sin(z / 22.0), 2.5 * math.sin(z / 30.0 + 1.0), 0))


def ridge(z, a):
    return math.cos(NRIDGE * (a - twist(z) - DOOR_A))


def outer_r(z, a):
    ph = LOBES * (a - twist(z) - DOOR_A) + math.pi        # lobe valley centred on the doorway
    lob = math.cos(ph)
    lob = math.copysign(abs(lob) ** 0.6, lob)
    n = noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, z * 0.05)))
    rd = ridge(z, a)
    rd = rd if rd > 0 else rd * 1.6                                # narrow grooves, broad ridges
    return base_r(z) * (1.0 + lobe_amp(z) * lob + 0.07 * n + 0.06 * rd)


def trunk_pt(z, a, r=None):
    if r is None:
        r = outer_r(z, a)
    c = lean(z)
    return Vector((c.x + math.cos(a) * r, c.y + math.sin(a) * r, z))


def axis(z):
    return lean(z) + Vector((0, 0, z))


ROWS = [-3.0, -0.5, 1.5, 3.5, 6.0, 8.5, 11.0, 13.5, 16.0, 18.5, 21.0, 23.5, 26.0, 29.0, 32.0, 35.5, 39.0, 43.0,
        47.0, 51.0, 55.0, 59.0, 63.0, 67.0]
INNER_TOP = 14          # hollow up to ROWS[14] (32) + dome
DOOR_W = 7.0            # half width of the doorway at the floor (studs)
DOOR_SPRING = 13.0      # where the pointed arch starts
DOOR_TOP = 25.0


def door_half(z):
    """Half width (studs) of the pointed doorway at height z, < 0 outside."""
    if z < -5 or z > DOOR_TOP:
        return -1.0
    if z <= DOOR_SPRING:
        return DOOR_W
    u = (z - DOOR_SPRING) / (DOOR_TOP - DOOR_SPRING)
    return DOOR_W * (1 - u ** 1.6) ** 0.8


GATE_W = 7.6               # the heart's gate on the south side: half width at the sill
GATE_TOP = 25.5


def gate_angle(z):
    # half the angle (degrees) of the heart's cleft at the height z
    for top, half in ((12.5, 26.25), (17.4, 18.75), (22.3, 11.25), (GATE_TOP, 3.75)):
        if z < top:
            return half
    return -1.0


def gate_half(z):
    return math.radians(gate_angle(z)) * base_r(z) * (1 - lobe_amp(z))


def inner_r(z, a):
    rb = base_r(z) * (1.0 - lobe_amp(z)) - 4.0 - 1.8 * max(0, (z - 10) / 22)
    return max(rb, 4.0) * (1.0 + 0.05 * math.sin(a * 3 + z * 0.2))


def build_trunk():
    O, I = [], []
    angs = [2 * math.pi * i / NCOL + DOOR_A - math.pi / NCOL for i in range(NCOL)]
    for j, z in enumerate(ROWS):
        O.append([trunk_pt(z, a + twist(z)) for a in angs])
        I.append([trunk_pt(z, a, inner_r(z, a)) for a in angs] if j <= INNER_TOP else [])

    def hole(j, i):
        zc = (ROWS[j] + ROWS[j + 1]) / 2
        ac = angs[i] + math.pi / NCOL
        r = base_r(zc) * (1 - lobe_amp(zc))
        if abs(math.remainder(ac + DOOR_A, 2 * math.pi)) < math.radians(gate_angle(zc)):
            return True                                            # (the heart's gate)
        return abs(math.remainder(ac - DOOR_A, 2 * math.pi)) * r < door_half(zc)

    verts = {}

    def V(mat, grid, j, i, tag):
        k = (mat, tag, j, i)
        if k not in verts:
            verts[k] = G('Pien_K', mat).verts.new(grid[j][i])
        return verts[k]

    for j in range(len(ROWS) - 1):
        for i in range(NCOL):
            if hole(j, i):
                continue
            i2 = (i + 1) % NCOL
            p = [O[j][i], O[j][i2], O[j + 1][i2], O[j + 1][i]]
            zc = (ROWS[j] + ROWS[j + 1]) / 2
            ac = angs[i] + math.pi / NCOL
            rd = math.cos(NRIDGE * (ac - DOOR_A))                  # (every fourth column of faces is a groove)
            if rd < -0.5:
                mat = 'bruzda'
            else:
                mat = 'kora_j' if rd > 0.5 else 'kora'
            damp = [noise.noise(v * 0.05) + 0.6 * noise.noise(v * 0.21) + 0.02 - max(v.z, 0) * 0.03 for v in p]
            if ROWS[j] < 13 and max(damp) >= 0:
                mossy('Pien_K', mat, p, damp)
                continue
            G('Pien_K', mat).faces.new([V(mat, O, jj, ii, 'o') for jj, ii in ((j, i), (j, i2), (j + 1, i2), (j + 1, i))])
    top = [V('kora', O, len(ROWS) - 1, i, 'o') for i in range(NCOL)]
    c = G('Pien_K', 'kora').verts.new(axis(ROWS[-1] + 4))
    for i in range(NCOL):
        G('Pien_K', 'kora').faces.new((top[i], top[(i + 1) % NCOL], c))
    # inner surface of the hollow (normals inward) + dome
    bi = G('Wnetrze', 'wnetrze')
    vi = {}

    def VI(j, i):
        if (j, i) not in vi:
            vi[(j, i)] = bi.verts.new(I[j][i])
        return vi[(j, i)]

    for j in range(INNER_TOP):
        for i in range(NCOL):
            if hole(j, i):
                continue
            i2 = (i + 1) % NCOL
            bi.faces.new([VI(jj, ii) for jj, ii in ((j, i), (j + 1, i), (j + 1, i2), (j, i2))])
    zt = ROWS[INNER_TOP]
    cc = bi.verts.new(axis(zt + 7))
    for i in range(NCOL):
        bi.faces.new((VI(INNER_TOP, (i + 1) % NCOL), VI(INNER_TOP, i), cc))
    # door jambs (bark-coloured, dark): bridge outer and inner along the hole border
    bj = G('Oscieza', 'bruzda')
    for j in range(len(ROWS) - 1):
        for i in range(NCOL):
            if not hole(j, i):
                continue
            i2 = (i + 1) % NCOL
            il = (i - 1) % NCOL
            if not hole(j, il):
                bj.faces.new([bj.verts.new(q) for q in (O[j][i], I[j][i], I[j + 1][i], O[j + 1][i])])
            if not hole(j, i2):
                bj.faces.new([bj.verts.new(q) for q in (O[j][i2], O[j + 1][i2], I[j + 1][i2], I[j][i2])])
            if not hole(j + 1, i) if j + 1 < len(ROWS) - 1 else True:
                bj.faces.new([bj.verts.new(q) for q in (O[j + 1][i], I[j + 1][i], I[j + 1][i2], O[j + 1][i2])])
    # floor of the hollow (packed earth)
    bf = G('Wnetrze', 'ziemia')
    ring = [bf.verts.new(trunk_pt(0.8, a, inner_r(0.8, a) + 0.5)) for a in angs]
    for v in ring:
        v.co.z = 0.8
    cf = bf.verts.new(axis(0) + Vector((0, 0, 0.8)))
    for i in range(NCOL):
        bf.faces.new((ring[(i + 1) % NCOL], ring[i], cf))


# ----------------------------------------------------------------------------------------------- moss, strokes on a surface
def mossy(part, mat, q, val, moss='mech'):
    """The quad q in the colour `mat`, moss where the value at its corners runs over 0: cut along a crooked line that goes
    on from face to face, never by whole faces."""
    def cross(a, b):
        t = val[a] / (val[a] - val[b])
        m = (q[a] + q[b]) / 2
        w = 0.3 * noise.noise(m * 0.9) * (1 if (q[a] - q[b]).dot(Vector((1, 0.31, 0.17))) > 0 else -1)
        return q[a].lerp(q[b], min(0.85, max(0.15, t + w)))

    def face(m, pts):
        b = G(part, m)
        b.faces.new([b.verts.new(p) for p in pts])
    if min(val) >= 0 or max(val) < 0:
        face(moss if val[0] >= 0 else mat, q)
        return
    for tri in ((0, 1, 2), (0, 2, 3)):
        up = [k for k in tri if val[k] >= 0]
        if len(up) in (0, 3):
            face(moss if up else mat, [q[k] for k in tri])
            continue
        k = next(k for k in tri if (val[k] >= 0) == (len(up) == 1))     # the corner that stands alone
        i = tri.index(k)
        a, b = tri[(i + 1) % 3], tri[(i + 2) % 3]
        p, r = cross(k, a), cross(k, b)
        line = [p, r]
        if (p - r).length > 2.0:                                         # a tongue or a bay in a long edge
            m = (p + r) / 2
            to = q[k] if noise.noise(m * 1.3 + Vector((3, 0, 0))) > 0 else (q[a] + q[b]) / 2
            line = [p, m.lerp(to, 0.42), r]
        one, two = (moss, mat) if len(up) == 1 else (mat, moss)
        face(one, [q[k]] + line)
        face(two, [q[a], q[b]] + line[::-1])


def stroke(part, mat, P, hit, w, lift=0.16, step=0.3, tol=0.06):
    """A raised, tapering line drawn on a surface through the points P = (u, v) in studs; hit(u, v) = (the point on the
    surface, the way out of it). w: the widths along it. Few faces where it runs even, more where the surface turns."""
    n = max(4, int(sum(math.dist(a, b) for a, b in zip(P, P[1:])) / step))
    C = crom([Vector((u, v, 0)) for u, v in P], n)
    H = [hit(c.x, c.y) for c in C]
    X = [h[0] + h[1] * lift for h in H]
    keep = {0, n}
    todo = [(0, n)]
    while todo:
        a, b = todo.pop()
        d = X[b] - X[a]
        far = max(((X[k] - X[a] - d * max(0, min(1, (X[k] - X[a]).dot(d) / max(d.length_squared, 1e-9)))).length, k)
                  for k in range(a + 1, b)) if b - a > 1 else (0, 0)
        if far[0] > tol:
            keep.add(far[1])
            todo += [(a, far[1]), (far[1], b)]
    b = G(part, mat)
    prev = None
    for k in sorted(keep):
        t = (C[min(k + 1, n)] - C[max(k - 1, 0)]).normalized()
        x = k / n * (len(w) - 1)
        i = min(int(x), len(w) - 2)
        r = (w[i] + (w[i + 1] - w[i]) * (x - i)) / 2
        row = [X[k]]
        for sg in (-1, 1):
            p, o = hit(C[k].x - t.y * r * sg, C[k].y + t.x * r * sg)
            row.insert(0 if sg < 0 else 2, p - o * 0.05)
        row = [b.verts.new(p) for p in row]
        if prev:
            for j in (0, 1):
                b.faces.new((prev[j], prev[j + 1], row[j + 1], row[j]))
        prev = row


# ----------------------------------------------------------------------------------------------- tubes (roots, limbs)
def crom(P, n):
    """Catmull-Rom through the points, n segments in total."""
    P = [Vector(p) for p in P]
    Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    m = len(P) - 1
    for k in range(n + 1):
        t = k / n * m
        i = min(int(t), m - 1)
        u = t - i
        p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def tube(part, P, rfun, seg=8, n=18, moss_up=0.5, cap=True, gnarl=0.18, seed=0, ridges=True):
    """Tapered gnarled tube through points P (Catmull-Rom). Bark ridges spiral along it; up faces become moss,
    down faces dark groove colour. Returns frames (p, t, nrm, bi, r)."""
    pts = crom(P, n)
    tans = [(pts[min(k + 1, n)] - pts[max(k - 1, 0)]).normalized() for k in range(n + 1)]
    up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = (up - tans[0] * up.dot(tans[0])).normalized()
    frames, rings = [], []
    for k in range(n + 1):
        t = tans[k]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        u = k / n
        r = rfun(u)
        frames.append((pts[k], t, nrm, bi, r))
        ring = []
        for s in range(seg):
            a = 2 * math.pi * s / seg
            g = 1.0 + gnarl * noise.noise(Vector((math.cos(a) * 1.5 + seed, math.sin(a) * 1.5, u * 4.0 + seed * 3)))
            if ridges and s % 2 == 0:
                g += 0.10
            v = pts[k] + (nrm * math.cos(a) + bi * math.sin(a)) * r * g
            if part.startswith('Korzenie') and -2 < v.z < 36:      # never through the wall of the heart's chamber
                c, q = lean(v.z), v - axis(v.z)
                least = inner_r(v.z, math.atan2(q.y, q.x)) + 1.6
                if q.length < least:
                    v = c + q * (least / max(q.length, 0.1)) + Vector((0, 0, v.z))
            ring.append(v)
        rings.append(ring)
    vs = {}

    def V(mat, k, s):
        key = (mat, k, s)
        if key not in vs:
            vs[key] = G(part, mat).verts.new(rings[k][s])
        return vs[key]

    for k in range(n):
        for s in range(seg):
            s2 = (s + 1) % seg
            q = [rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]]
            fn = (q[1] - q[0]).cross(q[3] - q[0])
            if fn.length < 1e-9:
                continue
            fn.normalize()
            ctr = sum(q, Vector()) / 4
            if part.startswith('Korzenie'):
                val = []
                for kk, ss in ((k, s), (k, s2), (k + 1, s2), (k + 1, s)):
                    a = 2 * math.pi * ss / seg
                    v = rings[kk][ss]
                    val.append((frames[kk][2] * math.cos(a) + frames[kk][3] * math.sin(a)).z - moss_up - 0.16 +
                               0.55 * noise.noise(v * 0.13) + 0.3 * noise.noise(v * 0.4))
                if max(val) >= 0:
                    mossy(part, 'kora_j' if ridges and s % 5 < 2 else 'kora', q, val)
                    continue
            if fn.z > moss_up + 0.22 or (fn.z > moss_up and noise.noise(ctr * 0.15) > 0.1):
                mat = 'mech'
            elif fn.z < -0.45:
                mat = 'bruzda'
            else:
                mat = 'kora_j' if ridges and s % 5 < 2 else 'kora'
            G(part, mat).faces.new([V(mat, kk, ss) for kk, ss in ((k, s), (k, s2), (k + 1, s2), (k + 1, s))])
    if part.startswith('Korzenie'):                                # (its upper end, seen from the gallery)
        c = sum(rings[0], Vector()) / seg + Vector((0, 0, 0.8))
        for s in range(seg):
            G(part, 'kora').faces.new((V('kora', 0, s), V('kora', 0, (s + 1) % seg), G(part, 'kora').verts.new(c)))
    if cap:
        b = G(part, 'kora')
        tip = b.verts.new(pts[n] + tans[n] * (rfun(1.0) * 1.3))
        for s in range(seg):
            b.faces.new((V('kora', n, s), V('kora', n, (s + 1) % seg), tip))
    return frames


ROOT_FRAMES = []
# keep clear: doorway approach (world angle -90 +-40) and the stair (-65 .. +25 deg, z < 30)


def build_roots():
    # (world angle deg, start height, knee dist, arch peak, foot dist, meander, big)
    # the south side stays open between the first two (the heart's gate, the path); the third to the fifth stand as an
    # arcade along the east side
    roots = [
        (49, 15, 35, 19.5, 66, 6, True),
        (153, 14, 35, 19, 64, 3, True),
        (181, 15, 35, 18.5, 65, -2, True),
        (209, 15, 35, 19, 62, 2, True),
        (-124, 12, 31, 13, 52, 4, False),
    ]
    for k, (deg, zs, dn, pk, df, sw, big) in enumerate(roots):
        a = math.radians(deg) + RNG.uniform(-0.03, 0.03)
        d = Vector((math.cos(a), math.sin(a), 0))
        sd = Vector((-d.y, d.x, 0))
        r_at = base_r(zs) * 0.8 + 1.0
        P = [d * (r_at + 1.5) + Vector((0, 0, zs + 6)), d * (r_at + 6.5) + Vector((0, 0, zs - 2)),
             d * (dn - 3) + sd * sw * 0.2 + Vector((0, 0, 5.0)), d * (dn + 2) + sd * sw * 0.35 + Vector((0, 0, 2.5)),
             d * (dn + 9) + sd * sw * 0.6 + Vector((0, 0, pk * 0.85)),
             d * ((dn + df) / 2 + 4) + sd * sw + Vector((0, 0, pk)),
             d * (df - 7) + sd * sw * 1.1 + Vector((0, 0, pk * 0.5)), d * df + sd * sw * 1.2 + Vector((0, 0, -4))]
        r0, r1 = (8.0, 2.9) if big else (6.2, 2.3)
        fr = tube('Korzenie_K', P, lambda u, r0=r0, r1=r1, k=k: r1 + (r0 - r1) * (1 - u) ** 1.4 * min(1.0, 0.5 + u * 4) +
                  0.5 * math.sin(u * 9 + k), seg=10 if big else 8, n=22 if big else 16, seed=k, cap=False, gnarl=0.2)
        clear = max(p.z - r for (p, _, _, _, r) in fr[int(len(fr) * 0.45):])
        print('  root %d clearance %.1f' % (k + 1, clear))
        ROOT_FRAMES.append(fr)
    # small side roots diving into the ground from the flare
    for k, deg in enumerate((2, 62, 126, 167, 195, 224, -30, 144)):
        b = math.radians(deg + RNG.uniform(-6, 6))
        e = Vector((math.cos(b), math.sin(b), 0))
        zz = RNG.uniform(4, 8)
        rr = base_r(zz) * 0.9
        L = RNG.uniform(14, 22)
        Ps = [e * rr + Vector((0, 0, zz)), e * (rr + L * 0.45) + Vector((0, 0, zz * 0.55)),
              e * (rr + L) + Vector((0, 0, -2))]
        tube('Korzenie_male', Ps, lambda u: 3.4 - 2.2 * u, seg=6, n=5, seed=50 + k, cap=False, gnarl=0.25)


# ------------------------------------------------------------------------------------------------------- crown
LIMB_ENDS = []
LIMB_FRAMES = []


def build_limbs():
    limbs = [  # world dir deg, start height, reach, end height
        (-60, 52, 54, 84), (10, 56, 56, 88), (75, 52, 50, 86), (140, 55, 56, 84), (205, 53, 54, 87),
        (-120, 58, 44, 92)]
    for k, (deg, zst, reach, zend) in enumerate(limbs):
        a = math.radians(deg)
        d = Vector((math.cos(a), math.sin(a), 0))
        sd = Vector((-d.y, d.x, 0))
        st = axis(zst)
        wig = RNG.uniform(-6, 6)
        P = [st - d * 3 - Vector((0, 0, 4)), st + d * 12 + Vector((0, 0, 6)),
             st + d * reach * 0.45 + sd * wig + Vector((0, 0, (zend - zst) * 0.55)),
             st + d * reach * 0.75 - sd * wig * 0.5 + Vector((0, 0, (zend - zst) * 0.8)),
             st + d * reach + sd * wig * 0.3 + Vector((0, 0, zend - zst))]
        fr = tube('Konary_K', P, lambda u: 2.6 + 7.4 * (1 - u) ** 1.3, seg=8, n=10, seed=100 + k, gnarl=0.2,
                  moss_up=0.6)
        LIMB_FRAMES.append(fr)
        LIMB_ENDS.append((fr[-1][0], d))
        for m, side in enumerate((-1, 1)):
            b = a + side * math.radians(RNG.uniform(40, 60))
            e = Vector((math.cos(b), math.sin(b), 0))
            mid = fr[6][0]
            L = RNG.uniform(26, 34)
            Ps = [mid, mid + e * L * 0.5 + Vector((0, 0, 6)), mid + e * L + Vector((0, 0, RNG.uniform(0, 7)))]
            f2 = tube('Konary_K', Ps, lambda u: 1.2 + 2.6 * (1 - u), seg=5, n=6, seed=200 + k * 2 + m, gnarl=0.2,
                      moss_up=0.6, ridges=False)
            LIMB_ENDS.append((f2[-1][0], e))
            LIMB_FRAMES.append(f2)
    # one bare dead limb poking out of the crown on the west side (silhouette accent)
    st = LIMB_FRAMES[-1][0][0] if False else axis(64)
    d = Vector((-0.9, -0.2, 0)).normalized()
    Ps = [st, st + d * 18 + Vector((0, 0, 26)), st + d * 40 + Vector((0, 0, 44)), st + d * 52 + Vector((0, 0, 52))]
    tube('Konar_martwy_K', Ps, lambda u: 0.6 + 3.2 * (1 - u), seg=6, n=10, seed=333, gnarl=0.25, moss_up=0.7,
         ridges=False)
    tip = st + d * 40 + Vector((0, 0, 44))
    tube('Konar_martwy_K', [tip, tip + Vector((4, -3, 6)), tip + Vector((9, -4, 9))], lambda u: 0.4 + 1.2 * (1 - u),
         seg=5, n=4, seed=334, ridges=False)


LEAF_BASES = ('liscie_a', 'liscie_b', 'liscie_c')


def clump(c, r, sc=(1, 1, 0.8), sub=2, seed=0, base='liscie_a', part='Korona'):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=1.0)
    rr = random.Random(seed)
    rot = Matrix.Rotation(rr.uniform(0, 6.28), 3, 'Z')
    pts = []
    for v in tmp.verts:
        p = rot @ v.co
        n = noise.noise(p * 1.4 + Vector((seed * 1.7, seed * 0.9, seed * 0.3)))
        k = 1.0 + 0.24 * n + rr.uniform(-0.05, 0.05)
        if p.z < -0.25:
            p.z = -0.25 + (p.z + 0.25) * 0.6
        pts.append(Vector(c) + Vector((p.x * sc[0], p.y * sc[1], p.z * sc[2])) * r * k)
    for f in tmp.faces:
        q = [pts[v.index] for v in f.verts]
        fn = (q[1] - q[0]).cross(q[2] - q[0])
        if fn.length < 1e-9:
            continue
        nz = fn.normalized().z
        mat = 'liscie_jasne' if nz > 0.62 else ('liscie_ciemne' if nz < -0.3 else base)
        b = G(part, mat)
        b.faces.new([b.verts.new(x) for x in q])
    tmp.free()


def build_crown():
    """Broad oak-like crown built as seven big leaf masses (one on each main limb + a central top mass), each made of
    5-6 overlapping clumps; notches between the masses break the outline, the sparse underside lets the limbs show.
    Smaller clumps sit on the side-branch tips."""
    r = random.Random(11)
    n = [0]
    up = Vector((0, 0, 1))

    def C(p, rad, sub, sz=0.8, base=None):
        j = Vector((r.uniform(-2.5, 2.5), r.uniform(-2.5, 2.5), r.uniform(-1.5, 1.5)))
        clump(p + j, rad * r.uniform(0.92, 1.08), sc=(1.0, 1.0, sz * r.uniform(0.92, 1.08)), sub=sub, seed=n[0],
              base=base or LEAF_BASES[r.randrange(3)])
        n[0] += 1

    for k in range(6):
        e, d = LIMB_ENDS[3 * k]
        sd = Vector((-d.y, d.x, 0))
        RL = r.uniform(17, 20)
        L = e + d * 4 + up * 7
        base = LEAF_BASES[k % 3]
        C(L + up * RL * 0.55, 13.5, 2, 0.78, base)                       # crown of the mass
        C(L + d * RL * 0.62 + up * RL * 0.05, 12.0, 2, 0.8, base)         # outer bulge
        C(L + sd * RL * 0.68 - up * 1.5, 11.0, 2, 0.8)                    # sides
        C(L - sd * RL * 0.68 - up * 1.5, 11.0, 2, 0.8)
        C(L - d * RL * 0.55 + up * RL * 0.35, 12.5, 2, 0.8, base)         # towards the centre
        C(L + d * RL * 0.15 - up * RL * 0.4, 9.5, 1, 0.75)                # hanging under
    top = axis(64) + up * 40
    for k in range(3):
        a = k * 2.094 + 0.5
        C(top + Vector((math.cos(a) * 12, math.sin(a) * 12, 0)), 14.0, 2, 0.78)
    C(top + up * 6, 13.0, 2, 0.75, 'liscie_b')                      # (its top: nobody stands so high)
    C(axis(64) + Vector((2, -24, 32)), 13.0, 2, 0.8, 'liscie_a')      # fills the notch over the door side
    for k, (e, d) in enumerate(LIMB_ENDS):
        if k % 3:
            C(e + up * 1.5, 8.5, 2, 0.75)


# ------------------------------------------------------------------------------------------------- detail props
def frame_at(p, n):
    n = n.normalized()
    up = Vector((0, 0, 1))
    t = up.cross(n)
    if t.length < 1e-4:
        t = Vector((1, 0, 0))
    t.normalize()
    u = n.cross(t)
    return Matrix(((t.x, u.x, n.x, p.x), (t.y, u.y, n.y, p.y), (t.z, u.z, n.z, p.z), (0, 0, 0, 1)))


def bracket(M, w, part='Grzyby'):
    """Shelf fungus: half ellipse jutting from the surface along +Z of frame M (local Y = up), pale stalk side."""
    b = G(part, 'grzyb')
    bu = G(part, 'grzyb_n')
    seg = 6
    top, bot = [], []
    for s in range(seg + 1):
        a = math.pi * s / seg
        x, d = math.cos(a) * w, math.sin(a) * w * 0.8
        top.append(M @ Vector((x, 0.28 * w - 0.14 * w * math.sin(a), d)))
        bot.append(M @ Vector((x * 0.92, -0.06 * w, d * 0.9)))
    ct = M @ Vector((0, 0.22 * w, -0.4))
    cb = M @ Vector((0, -0.05 * w, -0.4))
    for s in range(seg):
        b.faces.new([b.verts.new(q) for q in (top[s + 1], top[s], ct)])
        b.faces.new([b.verts.new(q) for q in (top[s], top[s + 1], bot[s + 1], bot[s])])
        bu.faces.new([bu.verts.new(q) for q in (bot[s], bot[s + 1], cb)])


FUNGUS_LIGHTS = []


def spiral(cx, cy, r0, r1, a0, turns, n=11):
    return [(cx + math.cos(a0 + turns * 6.283 * k / n) * (r0 + (r1 - r0) * k / n), cy + math.sin(a0 + turns * 6.283 * k / n) * (r0 + (r1 - r0) * k / n))
            for k in range(n + 1)]


# the folk's signs, all invented and all curved, no two sides alike (never a stem with ticks: those are real runes):
# a leaf with a curled vein, a shoot rolled up over a seed, a drop of sap with its trickle. (points, widths)
SIGNS = (
    (([(-1.0, -2.1), (-0.35, -1.6), (0.75, -0.75), (1.0, 0.45), (0.5, 1.6), (-0.35, 2.3)], (0.14, 0.36, 0.4, 0.12)),
     ([(-0.35, -1.6), (-0.95, -0.55), (-0.85, 0.7), (-0.35, 2.3)], (0.34, 0.32, 0.12)),
     ([(-0.35, -1.6), (0.0, -0.7), (-0.1, 0.25), (0.25, 0.75), (0.5, 0.3), (0.25, 0.0)], (0.2, 0.28, 0.26, 0.12))),
    (([(-0.75, -2.35), (0.15, -2.2), (0.35, -1.65), (-0.45, -1.1), (-1.0, -0.2)] + spiral(0.05, 0.75, 1.05, 0.2, 3.5, -1.6), (0.12, 0.36, 0.4, 0.36, 0.32, 0.28, 0.14)),
     ([(-0.05, -1.2), (0.5, -0.95), (1.05, -0.45)], (0.12, 0.5, 0.1)), ([(0.35, -1.65), (0.75, -1.75), (1.1, -1.55)], (0.1, 0.34, 0.08))),
    (([(0.45, 2.1), (-0.2, 1.1), (-0.95, 0.0), (-0.75, -1.0), (0.1, -1.35), (0.9, -0.8), (0.95, 0.15), (0.6, 1.1), (0.45, 2.1)],
      (0.14, 0.34, 0.4, 0.34, 0.14)),
     ([(-0.5, 0.1), (-0.35, -0.6), (0.15, -0.75), (0.45, -0.35)], (0.1, 0.3, 0.26, 0.1)),
     ([(0.75, -1.45), (0.6, -1.85), (0.75, -2.3)], (0.1, 0.42, 0.14))),
)


RUNE_LIGHTS = []
COLD_LIGHTS = []


def standing_stone(x, y, h, w, face_to, seed, glyph):
    """Tall rough menhir, mossy top, an invented sign (SIGNS) carved on the side facing `face_to` (glowing)."""
    r = random.Random(seed)
    b = G('Kamienie_K', 'kamien')
    bmo = G('Kamienie_K', 'mech')
    d = (Vector(face_to) - Vector((x, y, 0)))
    d.z = 0
    d.normalize()
    rot = math.atan2(d.y, d.x) - math.pi / 2
    M = Matrix.Translation((x, y, -1)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(r.uniform(-0.06, 0.06), 4, 'X')
    prof = [(1.0, 0.0), (1.05, 0.25), (0.92, 0.6), (0.7, 0.88), (0.32, 1.0)]
    rings = []
    for (s, hz) in prof:
        ring = []
        for k in range(6):
            a = 2 * math.pi * k / 6
            jit = 1 + r.uniform(-0.12, 0.12)
            ring.append(M @ Vector((math.cos(a) * w * s * jit, math.sin(a) * w * 0.62 * s * jit, hz * h)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for k in range(6):
            k2 = (k + 1) % 6
            q = [rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]]
            nz = (q[1] - q[0]).cross(q[3] - q[0]).normalized().z
            bb = bmo if nz > 0.5 else b
            bb.faces.new([bb.verts.new(v) for v in q])
    tip = M @ Vector((0, 0, h * 1.05))
    for k in range(6):
        bmo.faces.new([bmo.verts.new(v) for v in (rings[-1][k], rings[-1][(k + 1) % 6], tip)])
    from mathutils.bvhtree import BVHTree
    skin = BVHTree.FromPolygons([v for ring in rings for v in ring],
                                [(j * 6 + k, j * 6 + (k + 1) % 6, j * 6 + 6 + (k + 1) % 6, j * 6 + 6 + k) for j in range(4) for k in range(6)])
    up = Vector((0, 0, 1))
    side = up.cross(d)
    base = Vector((x, y, 0)) + d * (w * 0.6)
    g = w / 2.6

    def hit(u, v):
        o = Vector((x, y, h * 0.47)) + side * u * g + up * v * g
        p = skin.ray_cast(o + d * 9, -d)[0]
        return p or o + d * w * 0.4, d
    for P, ws in SIGNS[glyph]:
        stroke('Kamienie_Runy', 'runy', P, hit, [q * g for q in ws], 0.14, 0.12, 0.05)
    RUNE_LIGHTS.append(base + d * 3 + up * (h * 0.5))


DOOR_C = None
LANTERNS = []


def lantern(lp, s=1.0, part='Latarnie'):
    """Hanging iron lantern with a warm glowing core; lp = centre of the glow."""
    bmesh.ops.create_cone(G(part, 'metal'), cap_ends=True, segments=4, radius1=1.05 * s, radius2=0.15 * s,
                          depth=0.8 * s, matrix=Matrix.Translation(lp + Vector((0, 0, 1.25 * s))) @
                          Matrix.Rotation(math.pi / 4, 4, 'Z'))
    box(part, 'metal', Matrix.Translation(lp + Vector((0, 0, -1.05 * s))), (1.25 * s, 1.25 * s, 0.3 * s))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(part, 'metal', Matrix.Translation(lp + Vector((sx * 0.52, sy * 0.52, 0)) * s), (0.16 * s, 0.16 * s, 2.0 * s))
    box(part, 'ogien', Matrix.Translation(lp), (0.85 * s, 0.85 * s, 1.7 * s))
    LANTERNS.append(lp)


def lantern_post(x, y, z0, h, arm_dir):
    """Wooden post with an arm and a hanging lantern (like the road posts of the realm)."""
    P = 'Pomost_K'
    box(P, 'belki', Matrix.Translation((x, y, z0 + h / 2)), (0.8, 0.8, h))
    box(P, 'belki', Matrix.Translation((x, y, z0 + 0.4)), (1.4, 1.4, 0.8))
    d = Vector(arm_dir).normalized()
    end = Vector((x, y, z0 + h - 0.6)) + d * 2.8
    beam(P, 'belki', Vector((x, y, z0 + h - 0.6)), end, 0.5)
    beam(P, 'belki', Vector((x, y, z0 + h - 2.4)), Vector((x, y, z0 + h - 0.6)) + d * 1.6, 0.35)   # brace
    box('Latarnie', 'metal', Matrix.Translation(end + Vector((0, 0, -0.6))), (0.14, 0.14, 1.2))
    lantern(end + Vector((0, 0, -2.6)), 0.9)


def build_shrine():
    """Plank deck in the doorway recess, steps, rails, lantern posts, carved wooden door frame, a small offering
    table; a stair up the trunk to a gallery over the door with a lit round window."""
    P = 'Pomost_K'
    y_in, y_out, zt = -14.0, -33.0, 1.3       # deck runs from inside the door recess out to y_out
    for k in range(9):      # planks along X
        y0 = y_out + k * (y_in - y_out) / 9
        w = (y_in - y_out) / 9 - 0.18
        L = 17.0 + (k % 3) * 0.6
        box(P, 'deski' if k % 2 else 'deski_b', Matrix.Translation((0.2 * (k % 2), y0 + w / 2 + 0.09, zt - 0.2)),
            (L, w, 0.4))
    for x in (-8.0, 8.0):   # joists / fascia
        box(P, 'belki', Matrix.Translation((x, (y_in + y_out) / 2, zt - 1.0)), (0.9, y_in - y_out, 1.2))
    box(P, 'belki', Matrix.Translation((0, y_out + 0.3, zt - 1.0)), (17.0, 0.9, 1.2))
    for k in range(2):      # steps down to the path
        box(P, 'deski' if k else 'deski_b', Matrix.Translation((0, y_out - 1.3 - k * 1.5, zt - 0.6 - k * 0.6)),
            (8.0 - k * 0.5, 1.5, 0.45))
        box(P, 'belki', Matrix.Translation((0, y_out - 1.3 - k * 1.5, zt - 1.2 - k * 0.6)), (8.4 - k * 0.5, 1.3, 0.8))
    # side rails
    for x in (-8.3, 8.3):
        posts = [y_out + 0.4, y_out + 6.0, y_out + 11.5]
        for y in posts:
            box(P, 'belki', Matrix.Translation((x, y, zt + 1.7)), (0.6, 0.6, 3.4))
            box(P, 'belki', Matrix.Translation((x, y, zt + 3.55)), (0.85, 0.85, 0.3))
        beam(P, 'belki', Vector((x, posts[0], zt + 3.2)), Vector((x, posts[-1], zt + 3.2)), 0.42)
        beam(P, 'lina', Vector((x, posts[0], zt + 1.9)), Vector((x, posts[-1], zt + 1.9)), 0.22)
    # tall lantern posts at the deck's front corners
    lantern_post(-9.8, y_out - 0.5, -0.5, 11.0, (0.2, -1, 0))
    lantern_post(9.8, y_out - 0.5, -0.5, 11.0, (-0.2, -1, 0))
    # carved wooden door frame following the pointed arch, just proud of the bark
    rr = lambda z: max(outer_r(z, DOOR_A + 0.0), base_r(z) * (1 - lobe_amp(z))) + 0.4   # noqa: E731
    zs = [0.5, 4.5, 8.5, 13.0, 16.5, 19.5, 22.2, 24.2, 25.8]
    for sgn in (-1, 1):
        prev = None
        for z in zs:
            hw = max(door_half(z), 0.0) + 1.0
            r_ = base_r(z) * (1 - lobe_amp(z))
            a = DOOR_A + sgn * hw / r_
            p = trunk_pt(z, a, outer_r(z, a) + 0.3)
            if prev is not None:
                beam('Rama_K', 'belki', prev, p, 1.3, 1.1)
            prev = p
    top = trunk_pt(26.2, DOOR_A, outer_r(26.2, DOOR_A) + 0.5)
    box('Rama_K', 'deski', frame_at(top + Vector((0, 0, 0.9)), (top - axis(26.2)).normalized()), (2.4, 2.4, 1.0))
    global DOOR_C
    DOOR_C = trunk_pt(8, DOOR_A, base_r(8) * (1 - lobe_amp(8)))
    # offering table on the deck, west side, with candles
    tx, ty = -5.2, -24.0
    box(P, 'kamien', Matrix.Translation((tx, ty, zt + 1.0)), (2.6, 2.0, 2.0))
    box(P, 'kamien_c', Matrix.Translation((tx, ty, zt + 2.15)), (3.4, 2.6, 0.35))
    for (cx, cy, ch) in ((-0.8, 0.3, 0.9), (0.2, -0.4, 0.6), (0.9, 0.5, 1.1)):
        bmesh.ops.create_cone(G('Latarnie', 'ogien'), cap_ends=True, segments=6, radius1=0.22, radius2=0.22, depth=ch,
                              matrix=Matrix.Translation((tx + cx, ty + cy, zt + 2.35 + ch / 2)))
    LANTERNS.append(Vector((tx, ty, zt + 4.0)))
    # iron arm lantern on the bark right of the door
    for sgn in (1,):
        a = DOOR_A + sgn * 0.5
        z = 15.0
        p = trunk_pt(z, a)
        n = (p - axis(z)).normalized()
        n = (n + Vector((0, -0.5, 0))).normalized()
        end = p + n * 3.6
        beam('Latarnie', 'metal', p - n * 0.8, end, 0.35)
        box('Latarnie', 'metal', Matrix.Translation(end + Vector((0, 0, -0.5))), (0.18, 0.18, 1.0))
        lantern(end + Vector((0, 0, -2.0)))
    # inside the hollow: a hanging lantern, a bench and a low table
    c0 = axis(0)
    lantern(c0 + Vector((0, -11.0, 13.5)), 1.1)
    box('Latarnie', 'metal', Matrix.Translation(c0 + Vector((0, -11.0, 18.0))), (0.15, 0.15, 7.0))
    for deg in (-38, 0, 38, 142, 180, 218):
        q = c0 + radial(deg) * 13.6
        bmesh.ops.create_cone(G('Wnetrze_K', 'kora_j'), cap_ends=True, segments=7, radius1=1.35, radius2=1.15, depth=1.5,
                              matrix=Matrix.Translation(q + Vector((0, 0, 1.4))))
        disc('Wnetrze_K', 'drewno_j', Matrix.Translation(q + Vector((0, 0, 2.17))), 1.05, 0, 7)


# ------------------------------------------------------------------------------------------------ what is solid
SOLIDS = []     # read by tools/kit/world_models.py: ('cyl', (x, y), r, z), ('box' | 'ramp', x, y, z, yaw degrees)


def solid_cyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), round(r, 2), (round(z0, 2), round(z1, 2))))


def solid_box(cx, cy, hx, hy, z0, z1, yaw=0.0, kind='box'):
    SOLIDS.append((kind, (cx - hx, cx + hx), (cy - hy, cy + hy), (z0, z1), yaw))


def solid_ramp(a, b, half, over=0.0):
    """A walked slope from the point a up to b (tops of the floor), `half` wide either side, `over` longer at both ends."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d /= L
    sl = (b.z - a.z) / L
    a, b = a - d * over - Vector((0, 0, sl * over)), b + d * over + Vector((0, 0, sl * over))
    c = (a + b) / 2
    solid_box(c.x, c.y, half, L / 2 + over, a.z, b.z, math.degrees(math.atan2(d.y, d.x)) - 90.0, 'ramp')


# ------------------------------------------------------------------------------------------------ the forest's dressing
def fan(part, mat, ring, c):
    b = G(part, mat)
    vs = [b.verts.new(p) for p in ring]
    cv = b.verts.new(c)
    n = len(vs)
    for i in range(n):
        b.faces.new((vs[i], vs[(i + 1) % n], cv))


def poly(part, mat, *pts):
    b = G(part, mat)
    b.faces.new([b.verts.new(p) for p in pts])


def vine(part, mat, P, r0, r1, seg=5, n=None):
    """A thin tube of one colour (rootlets, veins, cords, limbs of the wooden stags)."""
    n = n or max(2, (len(P) - 1) * 2)
    pts = crom(P, n) if len(P) > 2 else [Vector(P[0]).lerp(Vector(P[1]), k / n) for k in range(n + 1)]
    b = G(part, mat)
    t0 = (pts[1] - pts[0]).normalized()
    up = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nr = (up - t0 * up.dot(t0)).normalized()
    prev = None
    for k in range(n + 1):
        t = (pts[min(k + 1, n)] - pts[max(k - 1, 0)]).normalized()
        nr = (nr - t * nr.dot(t)).normalized()
        bi = t.cross(nr)
        if isinstance(r0, tuple):                                  # (a radius for every point of P)
            x = k / n * (len(r0) - 1)
            i = min(int(x), len(r0) - 2)
            r = (r0[i] + (r0[i + 1] - r0[i]) * (x - i)) * r1
        else:
            r = r0 + (r1 - r0) * k / n
        ring = [b.verts.new(pts[k] + (nr * math.cos(2 * math.pi * s / seg) + bi * math.sin(2 * math.pi * s / seg)) * r)
                for s in range(seg)]
        if prev:
            for s in range(seg):
                b.faces.new((prev[s], prev[(s + 1) % seg], ring[(s + 1) % seg], ring[s]))
        prev = ring
        if k in (0, n) and r > 0.25:
            b.faces.new(ring if k else ring[::-1])
    return pts


def plate(part, mat, surf, w, h, rr, lift=0.9):
    """One slab of layered bark: `surf(u, v, out)` the point on the surface, u across (-1 .. 1), v along (0 .. 1); its low
    end stands proud of the slab under it and is torn."""
    t0, t1 = surf(-w * 0.6, h, 0.0), surf(w * 0.6, h, 0.0)
    m0, m1, c = surf(-w, h * 0.5, 0.1), surf(w, h * 0.5, 0.1), surf(0, h * 0.42, lift * 0.9)
    j = [rr.uniform(-0.12, 0.16) * h for _ in range(3)]
    o = [surf(-w * 0.9, j[0], lift * 0.55), surf(-w * 0.1, j[1] - 0.12 * h, lift * 1.25), surf(w * 0.85, j[2], lift * 0.55)]
    i = [surf(-w * 0.9, j[0] + 0.03 * h, -0.5), surf(-w * 0.1, j[1] - 0.09 * h, -0.3), surf(w * 0.85, j[2] + 0.03 * h, -0.5)]
    b = G(part, mat)
    V = [b.verts.new(p) for p in (t0, t1, m1, o[2], o[1], o[0], m0, c)]
    for k in range(7):
        b.faces.new((V[k], V[(k + 1) % 7], V[7]))
    d = G(part, 'bruzda')
    D = [d.verts.new(p) for p in (*o, *i)]
    d.faces.new((D[3], D[4], D[1], D[0]))
    d.faces.new((D[4], D[5], D[2], D[1]))


def moss_mat(surf, w, h, rr, fringe=3, mat=None):
    """A thick cushion of moss over a surface, its low edge hanging down in tufts."""
    mat = mat or ('mech_j' if rr.random() < 0.4 else 'mech')
    own = random.Random(sum(rr.uniform(0.8, 1.12) for _ in range(7)))
    n = 10
    ring = []
    p2, p3 = own.uniform(0, 6.28), own.uniform(0, 6.28)
    for k in range(n):                                               # bays and tongues, no two alike
        a = 2 * math.pi * (k + own.uniform(-0.3, 0.3)) / n + 0.3
        q = 1.0 + 0.24 * math.sin(2 * a + p2) + 0.2 * math.sin(3 * a + p3) + own.uniform(-0.13, 0.13)
        ring.append(surf(math.cos(a) * w * q, math.sin(a) * h * q, -0.12))
    fan('Mech_kepy', mat, ring, surf(0, 0, min(w, h) * 0.24 + 0.15))
    low = sorted(ring, key=lambda p: p.z)[:fringe]
    for p in low:
        d = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0)).normalized() * rr.uniform(0.35, 0.6)
        q = p + Vector((0, 0, 0.25))
        poly('Mech_kepy', mat, q - d, q + d, p + Vector((0, 0, -rr.uniform(0.9, 2.2))))


def trunk_surf(z0, a0):
    def f(u, v, out):
        z = z0 + v
        a = a0 + u / max(8.0, base_r(z))
        p = trunk_pt(z, a)
        return p + (p - axis(z)).normalized() * out
    return f


def tube_surf(fr, k, ang):
    """The surface of a tube() at frame k: u round it (studs), v along it (studs)."""
    step = (fr[min(k + 1, len(fr) - 1)][0] - fr[k][0]).length or 1.0

    def f(u, v, out):
        t = max(0.0, min(len(fr) - 1.001, k + v / step))
        i = int(t)
        g = t - i
        p, nr, bi = (fr[i][m].lerp(fr[i + 1][m], g) for m in (0, 2, 3))
        r = fr[i][4] * (1 - g) + fr[i + 1][4] * g
        a = ang + u / r
        return p + (nr * math.cos(a) + bi * math.sin(a)) * (r * 1.06 + out)
    return f


def side_angle(fr, k, world):
    """The angle round the tube whose outside looks towards the direction `world`."""
    _, _, nr, bi, _ = fr[k]
    return math.atan2(bi.dot(world), nr.dot(world))


def fern(x, y, z, s, rr, fronds=6):
    a0 = rr.uniform(0, 6.28)
    for k in range(fronds):
        a = a0 + 2 * math.pi * k / fronds + rr.uniform(-0.25, 0.25)
        d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        L, H = s * rr.uniform(0.85, 1.15), s * rr.uniform(0.55, 0.85)
        o = Vector((x, y, z))
        m0, m1 = (o + d * L * 0.55 + e * q * s * 0.2 + Vector((0, 0, H)) for q in (-1, 1))
        tip = o + d * L * 1.15 + Vector((0, 0, H * 0.45))
        poly('Paprocie', 'paproc' if k % 2 else 'paproc_j', o, m0, m1)
        poly('Paprocie', 'paproc' if k % 2 else 'paproc_j', m0, tip, m1)


def mushroom(x, y, z, h, w, cap='kapelusz', glow=True, lean=(0, 0), solid=False):
    """A toadstool: a bent stem, a facetted cap, pale (or glowing) gills under it."""
    o, top = Vector((x, y, z - 0.4)), Vector((x + lean[0], y + lean[1], z + h * 0.72))
    vine('Grzyby', 'grzyb_n', [o, o.lerp(top, 0.5) + Vector((lean[0] * -0.2, lean[1] * -0.2, 0)), top], h * 0.13 + 0.08, h * 0.08 + 0.05, 5, 2)
    n = 7
    r1 = [top + Vector((math.cos(2 * math.pi * k / n) * w, math.sin(2 * math.pi * k / n) * w, -h * 0.05)) for k in range(n)]
    r2 = [top + Vector((math.cos(2 * math.pi * k / n + 0.2) * w * 0.66, math.sin(2 * math.pi * k / n + 0.2) * w * 0.66, h * 0.2)) for k in range(n)]
    for k in range(n):
        poly('Grzyby', cap, r1[k], r1[(k + 1) % n], r2[(k + 1) % n], r2[k])
    fan('Grzyby', cap, r2, top + Vector((0, 0, h * 0.29)))
    fan('Grzyby', 'grzyb' if glow else 'grzyb_n', r1[::-1], top + Vector((0, 0, h * 0.03)))
    if solid:
        solid_cyl(x, y, h * 0.13 + 0.3, z - 1, z + h)


def shelf(M, w, cap='huba', glow=True):
    """A big bracket fungus on a surface (+Z of M out of it, +Y up): a banded top, a pale rim, gills that glow under it."""
    seg = 6
    top, rim, low = [], [], []
    for s in range(seg + 1):
        a = math.pi * s / seg
        x, d = math.cos(a) * w, math.sin(a) * w * 0.85
        top.append(M @ Vector((x * 0.62, 0.34 * w, d * 0.6)))
        rim.append(M @ Vector((x, 0.12 * w, d)))
        low.append(rim[-1])
    ct, cb = M @ Vector((0, 0.42 * w, -0.5)), M @ Vector((0, -0.14 * w, -0.5))
    for s in range(seg):
        poly('Huby', cap, top[s + 1], top[s], ct)
        poly('Huby', 'huba_j', rim[s + 1], rim[s], top[s], top[s + 1])
        poly('Huby', 'grzyb' if glow else 'huba_j', low[s], low[s + 1], cb)


def shelves_on(surf_of, w0, cnt, rr, rise=2.3, glow=True):
    """A stack of brackets climbing a surface: surf_of(k) -> (point, outward normal)."""
    for k in range(cnt):
        p, n = surf_of(k)
        if n.z > 0.62:
            continue
        n = Vector((n.x, n.y, 0.1)).normalized()                    # (level, whatever the slope)
        shelf(frame_at(p - n * 0.4, n), w0 * (1 - 0.11 * k) * rr.uniform(0.85, 1.1), 'huba' if k % 2 else 'huba_c', glow and k % 2 == 0)


def ring_frame(part, mat, M, r, w, d, seg=10, squash=1.0, wob=0.0, rr=None):
    """A round frame (a door's, a window's, a hollow's lip) in the plane of M."""
    P = []
    for s in range(seg):
        a = 2 * math.pi * s / seg + math.pi / seg
        q = 1 + (rr.uniform(-wob, wob) if rr else 0)
        c, s_ = math.cos(a) * q, math.sin(a) * q * squash
        P.append([M @ Vector(v) for v in ((c * r, s_ * r, -0.5), (c * r, s_ * r, d), (c * (r + w), s_ * (r + w), d * 0.75), (c * (r + w * 1.1), s_ * (r + w * 1.1), -1.7))])
    b = G(part, mat)
    V = [[b.verts.new(p) for p in q] for q in P]
    for s in range(seg):
        A, B = V[s], V[(s + 1) % seg]
        for k in range(3):
            b.faces.new((A[k], A[k + 1], B[k + 1], B[k]))


def disc(part, mat, M, r, z, seg=10, squash=1.0):
    b = G(part, mat)
    b.faces.new([b.verts.new(M @ Vector((math.cos(2 * math.pi * s / seg + math.pi / seg) * r,
                                          math.sin(2 * math.pi * s / seg + math.pi / seg) * r * squash, z))) for s in range(seg)])


def knot_hollow(z, a, r, rr, glow=True):
    """An old knot hole: a swollen lip of bark, dark inside, a cool light deep in it."""
    p = trunk_pt(z, a)
    n = (p - axis(z)).normalized()
    M = frame_at(p + n * 0.4, n)
    ring_frame('Dziuple', 'kora_j', M, r, r * 0.5, 0.9, 9, 1.35, 0.12, rr)
    disc('Dziuple', 'ciemno', M, r * 1.08, 0.12, 9, 1.35)
    if glow:
        disc('Dziuple', 'grzyb', M @ Matrix.Translation((0, -r * 0.35, 0)), r * 0.6, 0.3, 7, 0.9)


def round_window(p, n, r):
    M = frame_at(p, n)
    ring_frame('Okna', 'belki', M, r, 0.45, 0.6, 9)
    disc('Okna', 'ogien', M, r * 1.03, 0.2, 9)
    for x0, x1, x2 in ((-0.62, -0.2, -0.3), (0.12, 0.4, 0.72)):       # two bent twigs side by side, never crossed bars
        vine('Okna', 'belki', [M @ Vector((x * r, y * r, 0.35)) for x, y in ((x0, -0.72), (x1, 0.05), (x2, 0.78))], 0.15, 0.13, 3, 2)


def folk_door(p, n, r=2.7, cap=True, lamp=1):
    """The round door of the forest folk: planks in a ring of grown wood, a toadstool's cap for a porch roof, a lantern."""
    n = Vector((n.x, n.y, 0)).normalized()
    M = frame_at(p, n)
    ring_frame('Domki', 'drewno_j', M, r, 0.6, 1.1, 11)
    for k in range(5):
        x = (k - 2) * r * 0.4
        hh = math.sqrt(max(0.1, r * r - (abs(x) + r * 0.12) ** 2))
        box('Domki', 'deski' if k % 2 else 'deski_b', M @ Matrix.Translation((x, 0, 0.35)), (r * 0.39, hh * 2.02, 0.4))
    box('Domki', 'metal', M @ Matrix.Translation((r * 0.5, 0, 0.72)), (0.35, 0.35, 0.4))
    for hy in (-0.42, 0.36):                                        # hinge straps, a slit of light over the door's leaf
        beam('Domki', 'metal', M @ Vector((-r * 0.86, r * hy, 0.6)), M @ Vector((r * 0.1, r * hy, 0.6)), 0.24, 0.12)
    for x in (-0.24, 0.24):
        disc('Domki', 'ogien', M @ Matrix.Translation((x * r, r * 0.62, 0)), r * 0.13, 0.6, 5)
    if cap:
        C = M @ Matrix.Translation((0, r * 1.28, 0.2))
        shelf(C @ Matrix.Rotation(math.radians(8), 4, 'X'), r * 1.55, 'kapelusz', False)
    if lamp:
        q = M @ Vector((lamp * (r + 1.5), r * 0.8, 1.5))
        beam('Domki', 'belki', M @ Vector((lamp * (r + 1.5), r * 0.8 + 1.3, -0.6)), q + Vector((0, 0, 1.3)), 0.3)
        seed_lamp(q + Vector((0, 0, 0.1)), 0.75, 'ogien')


def seed_lamp(p, s=1.0, mat='grzyb'):
    """A lamp of the forest folk: a husk of leaves round a glowing seed."""
    p = Vector(p)
    seg = 5
    b = G('Lampki', mat)
    ring = [b.verts.new(p + Vector((math.cos(2 * math.pi * k / seg) * 0.5 * s, math.sin(2 * math.pi * k / seg) * 0.5 * s, 0))) for k in range(seg)]
    t, l = b.verts.new(p + Vector((0, 0, 0.75 * s))), b.verts.new(p + Vector((0, 0, -0.9 * s)))
    for k in range(seg):
        b.faces.new((ring[k], ring[(k + 1) % seg], t))
        b.faces.new((ring[(k + 1) % seg], ring[k], l))
    for k in range(seg):
        a = 2 * math.pi * (k + 0.5) / seg
        d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        poly('Lampki', 'huba', p + Vector((0, 0, 1.05 * s)), p + d * 0.72 * s - e * 0.36 * s + Vector((0, 0, 0.25 * s)),
             p + d * 0.95 * s + Vector((0, 0, -0.25 * s)), p + d * 0.72 * s + e * 0.36 * s + Vector((0, 0, 0.25 * s)))


def hang_lamp(top, drop, s=1.0, mat='grzyb'):
    top = Vector(top)
    end = top - Vector((0, 0, drop))
    vine('Lampki', 'lina', [top, end + Vector((0, 0, s))], 0.07, 0.07, 3, 1)
    seed_lamp(end, s, mat)


def chime(top, rr, n=5):
    """A wind chime: a ring of wood under a branch, reeds of different length."""
    top = Vector(top)
    c = top - Vector((0, 0, 2.2))
    vine('Lampki', 'lina', [top, c], 0.07, 0.07, 3, 1)
    bmesh.ops.create_cone(G('Lampki', 'drewno_j'), cap_ends=True, segments=7, radius1=0.95, radius2=0.95, depth=0.25, matrix=Matrix.Translation(c))
    for k in range(n):
        a = 2 * math.pi * k / n
        q = c + Vector((math.cos(a) * 0.75, math.sin(a) * 0.75, 0))
        L = rr.uniform(1.4, 2.8)
        beam('Lampki', 'huba_j' if k % 2 else 'drewno_j', q, q - Vector((0, 0, L)), 0.22)


# ------------------------------------------------------------------------------------------------ the heart
HEART = Vector((0.0, 2.1, 12.6))
S_GATE_Y = 25.5


def build_heart():
    """The living heart in the hollow trunk: a great knot of sap, gripped by roots over a pool, its veins running up the
    walls; the south gate of grown roots before it."""
    rr = random.Random(41)
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=1.0)
    for v in tmp.verts:
        p = v.co
        s = 1 - 0.42 * max(0.0, -p.z) ** 1.3                       # drawn to a point below, two shoulders above
        d = 0.42 * max(0.0, p.z) * math.exp(-(p.x / 0.33) ** 2)
        v.co = Vector((p.x * 4.3 * s, p.y * 3.6 * s, p.z * 5.6 - d * 4.0)) * (1 + 0.05 * noise.noise(p * 3))
    for f in tmp.faces:
        nz = f.normal.z
        poly('Serce', 'serce_j' if nz > 0.35 or rr.random() < 0.22 else 'serce', *[HEART + v.co for v in f.verts])
    tmp.free()
    for k in range(6):                                              # the grip from below
        a = 2 * math.pi * k / 6 + 0.52
        d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        c = Vector((HEART.x, HEART.y, 0))
        P = [c + d * 6.4 + Vector((0, 0, 0.2)), c + d * 3.6 + e * 0.6 + Vector((0, 0, 2.6)), c + d * 1.9 + e * 1.0 + Vector((0, 0, 5.6)),
             c + d * 3.5 + e * 1.5 + Vector((0, 0, 9.0)), c + d * 4.3 + e * 2.4 + Vector((0, 0, 11.0 + 1.6 * (k % 2)))]
        vine('Serce', 'kora_j' if k % 2 else 'kora', P, 0.95, 0.2, 5, 7)
    for k in range(5):                                              # and from the roof
        a = 2 * math.pi * k / 5
        d = Vector((math.cos(a), math.sin(a), 0))
        c = Vector((HEART.x, HEART.y, 0))
        vine('Serce', 'kora', [c + d * 7.0 + Vector((0, 0, 33.0)), c + d * 3.0 + Vector((0, 0, 25.0)), c + d * 1.0 + Vector((0, 0, 20.5)),
                               c + d * 2.6 + Vector((0, 0, 15.8))], 1.3, 0.3, 5, 5)
    # the pool under it
    n = 14
    for k in range(n):
        a = 2 * math.pi * k / n
        q = HEART + Vector((math.cos(a) * 6.3, math.sin(a) * 6.3, 0))
        M = Matrix.Translation((q.x, q.y, 1.3)) @ Matrix.Rotation(a + rr.uniform(-0.2, 0.2), 4, 'Z') @ Matrix.Rotation(rr.uniform(-0.15, 0.15), 4, 'X')
        box('Serce', 'kamien' if k % 3 else 'kamien_c', M, (1.5, 2.7 * rr.uniform(0.85, 1.0), 1.5 * rr.uniform(0.85, 1.2)))
    disc('Serce', 'woda', Matrix.Translation((HEART.x, HEART.y, 1.5)), 5.9, 0.0, 14)
    solid_cyl(HEART.x, HEART.y, 7.0, 0, 2.0)
    solid_cyl(HEART.x, HEART.y, 4.2, 0, 26)
    # its veins up the inside of the hollow, and out of the bark's grooves over the south gate
    for k in range(8):
        a = math.radians(-60 + 17 * k) if k < 4 else math.radians(130 + 26 * (k - 4))
        P = []
        for z in (1.0, 6.0, 12.0, 19.0, 26.0):
            b = a + 0.1 * math.sin(z * 0.6 + k)
            P.append(trunk_pt(z, b, inner_r(z, b) - 0.12))
        vine('Zyly', 'zyla', P, 0.3, 0.1, 3, 5)


def build_veins():
    """The heart's sap in the bark: from the knot over the south gate the veins climb past the windows, fork, and end in
    the lit hollows; one more grows out of the hollow on the north-east side. (degrees, height), each fork from its stem."""
    from mathutils.bvhtree import BVHTree
    vs, ps = [], []
    for k in (('Pien_K', 'kora'), ('Pien_K', 'kora_j'), ('Pien_K', 'bruzda'), ('Kora', 'kora'), ('Kora', 'kora_j')):
        for f in G(*k).faces:
            ps.append(list(range(len(vs), len(vs) + len(f.verts))))
            vs += [v.co.copy() for v in f.verts]
    skin = BVHTree.FromPolygons(vs, ps)
    R = 18.0

    def hit(u, z):
        d = Vector((math.cos(u / R), math.sin(u / R), 0))
        p = skin.ray_cast(axis(z) + d * 27, -d)[0]
        return p or trunk_pt(z, u / R), d
    for w0, w1, P in (
            (0.75, 0.3, ((82, 24), (75, 28.5), (66, 33), (64.5, 38.5), (72, 43), (81, 46.5), (85, 50), (90, 52.5))),
            (0.4, 0.14, ((75, 28.5), (68, 30.2), (60, 31.5))),
            (0.5, 0.12, ((64.5, 38.5), (57, 42), (54, 47), (58, 52), (55, 57.5))),
            (0.42, 0.12, ((72, 43), (70, 47.5), (74.5, 52), (72, 58))),
            (0.75, 0.16, ((99, 24), (109, 28.5), (119, 32.5), (122.5, 37.5), (113, 41), (105, 45), (109, 50), (113, 54), (111, 60))),
            (0.5, 0.26, ((122.5, 37.5), (130, 40.5), (140, 41))),
            (0.36, 0.12, ((130, 40.5), (132, 46), (127, 50.5), (131, 56.5))),
            (0.34, 0.16, ((105, 45), (99, 47), (98, 50.2))),
            (0.55, 0.14, ((-150, 44.4), (-145, 48.5), (-150, 53), (-145, 58.5))),
            (0.34, 0.12, ((-145, 48.5), (-138, 51), (-136, 56))),
            (0.55, 0.16, ((-150, 39.5), (-145, 35), (-148, 30.5), (-144, 24.5), (-147, 18.5))),
            (0.34, 0.12, ((-145, 35), (-138, 33), (-134, 29)))):
        stroke('Zyly', 'zyla', [(math.radians(a) * R, z) for a, z in P], hit, (w0, w1), 0.2, 0.5, 0.2)


def build_south_gate():
    """Two braids of living roots grown up either side of the heart's cleft and into one another over it; the sill."""
    rr = random.Random(43)
    for sg in (-1, 1):
        for q in range(3):
            P = []
            for z in (-1.0, 3.0, 8.0, 13.0, 18.0, 22.5, 26.0, 29.5):
                half = 27.0 - 1.35 * max(0.0, z - 10.5)            # (degrees: along the cleft's edge, then over it)
                a = math.pi / 2 - sg * (math.radians(half) + (1.3 + 0.95 * math.sin(z * 0.42 + q * 2.09)) / max(17.0, base_r(z)))
                p = trunk_pt(z, a, outer_r(z, a))
                n = (p - axis(z)).normalized()
                P.append(p + n * (0.75 + 0.75 * math.cos(z * 0.42 + q * 2.09)) + Vector((sg * max(0, 3 - z) * 0.35, max(0, 3 - z) * 0.5, 0)))
            vine('Brama', ('kora_j', 'kora', 'mech')[q], P, 1.35 if q < 2 else 0.95, 0.5, 5, 10)
    # leaves breaking out of the braid's knot
    top = trunk_pt(27.0, math.pi / 2)
    for k in range(5):
        a = math.radians(20 + 35 * k)
        c = top + Vector((math.cos(a) * 3.6, 1.6, math.sin(a) * 1.7 - 1.2))
        fan('Brama', 'liscie_jasne' if k % 2 else 'liscie_b', [c + Vector((math.cos(j * 1.256) * 1.5, 0.3 * math.sin(j * 2), math.sin(j * 1.256) * 1.0)) for j in range(5)],
            c + Vector((0, 0.8, 0.2)))
    # the sill: flat stones from the hollow's floor down to the path
    for (x, y, w, d, z) in ((-4.3, 21.0, 8.0, 5.0, 0.85), (4.6, 21.3, 7.6, 5.4, 0.62), (0.4, 25.9, 9.6, 4.0, 0.72), (-6.3, 26.0, 3.4, 3.4, 0.6),
                            (7.0, 26.4, 3.2, 3.4, 0.6), (0.0, 29.6, 8.4, 2.8, 0.45)):
        slab(x, y, w / 2, d / 2, z, rr, 'kamien' if w > 4 else 'kamien_c')
    solid_box(0, 21.5, 7.6, 6.5, -2, 0.8)
    solid_ramp((0, 32.0, 0.0), (0, 27.0, 0.8), 7.6)


def slab(x, y, hx, hy, top, rr, mat='kamien', part='Sciezka', yaw=0.0, n=7, moss=False):
    """A flat stone set in the ground."""
    R, S = [], []
    for k in range(n):
        a = 2 * math.pi * k / n + yaw + 0.2
        q = rr.uniform(0.88, 1.08)
        c, s = math.cos(a), math.sin(a)
        e = 1 / max(abs(c), abs(s)) ** 0.6
        px, py = c * hx * q * e, s * hy * q * e
        R.append(Vector((x + px * 0.94, y + py * 0.94, top + rr.uniform(-0.04, 0.04))))
        S.append(Vector((x + px * 1.05, y + py * 1.05, top - 1.1)))
    b = G(part, mat)
    V, W = [b.verts.new(p) for p in R], [b.verts.new(p) for p in S]
    b.faces.new(V)
    for k in range(n):
        b.faces.new((V[k], W[k], W[(k + 1) % n], V[(k + 1) % n]))
    if moss:
        fan('Mech_kepy', 'mech', [Vector((x + math.cos(k * 1.05) * hx * 0.8 + hx * 0.5, y + math.sin(k * 1.05) * hy * 0.7, top - 0.35 + 0.3 * (k % 2))) for k in range(6)],
            Vector((x + hx * 0.5, y, top + 0.28)))


S_PATH = [(0.0, 30.0), (-0.5, 40.0), (1.5, 52.0), (5.0, 64.0), (7.5, 76.0), (6.5, 90.0)]
N_PATH = [(0.0, -38.0), (-1.0, -50.0), (0.5, -64.0), (3.0, -78.0), (4.0, -88.0)]


# the ground of the wood between the landing and the road (tools/world_audit.luau dump=): x -14 .. 18, y -88 .. -44, every 4
NORTH = (
    (2.9, 3.0, 3.0, 3.1, 3.3, 3.4, 3.5, 3.6, 3.7),
    (3.2, 3.2, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.8),
    (3.2, 3.2, 3.2, 3.3, 3.3, 3.3, 3.3, 3.4, 3.7),
    (3.2, 3.1, 3.1, 3.1, 3.1, 3.0, 3.1, 3.2, 3.4),
    (2.8, 2.8, 2.8, 2.8, 2.7, 2.7, 2.7, 2.8, 3.0),
    (2.4, 2.3, 2.3, 2.1, 2, 2.0, 2.1, 2.3, 2.5),
    (1.7, 1.6, 1.5, 1.3, 1.2, 1.2, 1.4, 1.6, 1.9),
    (1.0, 0.9, 0.8, 0.6, 0.6, 0.6, 0.8, 1.0, 1.2),
    (0.5, 0.3, 0.2, 0.2, 0.2, 0.2, 0.3, 0.4, 0.6),
    (0.1, 0.0, 0, 0, 0, 0, 0.0, 0.1, 0.2),
    (0, 0, 0, 0, 0, 0, 0, 0, 0.0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0),
)


def ground(x, y):
    if y > -44:
        return 0.0
    u, v = min(max((x + 14) / 4, 0), 7.999), min(max((y + 88) / 4, 0), 10.999)
    i, j = int(u), int(v)
    a, b = (NORTH[j + q][i] * (1 - u + i) + NORTH[j + q][i + 1] * (u - i) for q in (0, 1))
    return a * (1 - v + j) + b * (v - j)


def path_pts(P, step):
    pts = crom([Vector((x, y, 0)) for x, y in P], 60)
    out, d = [pts[0]], 0.0
    for a, b in zip(pts, pts[1:]):
        d += (b - a).length
        if d >= step:
            out.append(b)
            d = 0.0
    return out


def build_paths():
    rr = random.Random(47)
    for P, w0, w1 in ((S_PATH, 7.6, 4.2), (N_PATH, 5.2, 3.8)):
        pts = path_pts(P, 5.0)
        b = G('Sciezka', 'sciezka')
        prev = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            e = Vector((-t.y, t.x, 0))
            w = w0 + (w1 - w0) * i / (len(pts) - 1)
            ql, qr = rr.uniform(0.85, 1.15) * w, rr.uniform(0.85, 1.15) * w
            row = [b.verts.new(p + e * o + Vector((0, 0, z + ground(p.x + e.x * o, p.y + e.y * o)))) for o, z in ((-ql - 1.6, -0.7), (-ql, 0.3), (0, 0.36), (qr, 0.3), (qr + 1.6, -0.7))]
            if prev:
                for k in range(4):
                    b.faces.new((prev[k], prev[k + 1], row[k + 1], row[k]))
            prev = row
        # stones, two or three abreast
        for i, p in enumerate(path_pts(P, 3.9)[1:]):
            t = i % 3
            for q in ((-2.6, 2.4) if t == 0 else (-3.9, 0.2, 3.7) if t == 1 else (-1.2,)):
                if rr.random() < 0.12:
                    continue
                s = rr.uniform(1.15, 1.75)
                x, y = p.x + q + rr.uniform(-0.5, 0.5), p.y + rr.uniform(-0.6, 0.6)
                slab(x, y, s, s * rr.uniform(0.7, 0.95), ground(x, y) + rr.uniform(0.42, 0.55), rr,
                     'kamien' if rr.random() < 0.65 else 'kamien_c', yaw=rr.uniform(0, 1), n=6, moss=rr.random() < 0.18)
    # two low roots lead along the path into the gate, the heart's veins in them
    for sg in (-1, 1):
        P = [Vector((sg * 10.5, 25.0, 1.6)), Vector((sg * 11.5, 33.0, 0.9)), Vector((sg * 9.0 + 0.4, 43.0, 0.5)), Vector((sg * 9.0 + 1.6, 48.0, 0.3)), Vector((sg * 9.6 + 2.0, 53.0, -0.9))]
        pts = vine('Brama', 'kora', P, 1.5, 0.5, 6, 12)
        vine('Zyly', 'zyla', [p + Vector((-sg * 0.25, 0, (1.5 - 1.0 * k / 12) + 0.02)) for k, p in enumerate(pts[1:11], 1)], 0.2, 0.08, 3, 8)
        for k in (2, 5, 8):
            q = pts[k]
            fan('Mech_kepy', 'mech' if k % 2 else 'mech_j', [q + Vector((math.cos(j * 1.05) * 1.7 + sg, math.sin(j * 1.05) * 2.1, -0.2 if j % 2 else 0.4)) for j in range(6)],
                q + Vector((sg * 0.7, 0, 1.45 - k * 0.09)))


# ------------------------------------------------------------------------------------------------ who lives here
def stag(x, y, yaw, s=1.0, bow=0.0, seed=1):
    """A guardian of the forest: a stag of grown wood on a mossy boulder, moss on its back, leaves in its antlers."""
    rr = random.Random(seed)
    M = Matrix.Translation((x, y, 1.5)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1))
    P = 'Straznicy'

    def V(a, b, c):
        return M @ Vector((a, b, c))

    def T(mat, pts, r0, r1, seg=5, n=None):
        return vine(P, mat, [V(*p) for p in pts], r0 * s, r1 * s, seg, n)
    # the boulder
    b = G(P, 'kamien')
    vs = bmesh.ops.create_icosphere(b, subdivisions=1, radius=1.0, matrix=Matrix.Translation((x, y, 0.2)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((4.6 * s, 2.9 * s, 1.75, 1)))['verts']
    for v in vs:
        v.co.z = min(v.co.z, 1.55)
        v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0)) * 0.3
    # trunk of the body: haunch, belly, chest
    vine(P, 'kora_j', [V(*p) for p in ((-3.75, 0, 5.9), (-2.6, 0, 6.1), (-0.8, 0, 5.95), (0.9, 0, 6.0), (2.3, 0, 6.5), (2.95, 0, 7.5))],
         (0.7, 1.45, 1.2, 1.25, 1.5, 0.8), s, 8, 8)
    vine(P, 'kora', [V(-3.1, 0.2, 5.2), V(-1.4, 1.35, 6.4), V(0.4, 1.0, 5.0), V(2.6, 1.1, 6.9)], 0.42 * s, 0.34 * s, 4, 6)
    vine(P, 'kora', [V(-3.1, -0.2, 6.4), V(-1.2, -1.3, 5.2), V(0.6, -1.15, 6.5), V(2.8, -0.9, 6.0)], 0.42 * s, 0.34 * s, 4, 6)
    # legs: a broad shoulder (haunch) rooted deep in the trunk, drawn out to the knee, a hoof
    for (lx, ly, kn) in ((-2.4, 0.8, -0.7), (-2.2, -0.8, -0.35), (2.2, 0.8, 0.25), (2.5, -0.8, 0.75)):
        sg, hind = math.copysign(1, ly), lx < 0
        vine(P, 'kora_j' if ly > 0 else 'kora',
             [V(*p) for p in ((lx * 0.95, sg * 0.35, 7.5), (lx * 1.0, sg * 0.68, 6.5), (lx + (0.15 if hind else 0), sg * 0.86, 5.0),
                              (lx + kn * 0.45, ly * 1.12, 3.2), (lx - kn * 0.3, ly * 1.12, 1.5), (lx + kn * 0.25, ly * 1.15, -0.1))],
             (0.45, 1.2 if hind else 1.1, 0.95 if hind else 0.8, 0.5, 0.34, 0.46), s, 6, 5)
    nz = 10.2 - bow
    T('kora_j', [(2.5, 0, 6.6), (3.6, 0, 8.4), (4.1 + bow * 0.25, 0, nz)], 1.15, 0.62, 6, 4)
    hx = 4.1 + bow * 0.25
    T('kora_j', [(hx - 0.7, 0, nz + 0.25), (hx + 0.7, 0, nz + 0.15), (hx + 2.3, 0, nz - 0.65)], 0.78, 0.34, 6, 3)
    for sg in (-1, 1):
        poly(P, 'kora', V(hx - 0.5, sg * 0.5, nz + 0.5), V(hx - 0.2, sg * 0.6, nz + 0.1), V(hx - 1.0, sg * 1.9, nz + 0.7))
        poly(P, 'kora', V(hx - 0.2, sg * 0.6, nz + 0.1), V(hx - 0.5, sg * 0.5, nz + 0.5), V(hx - 1.0, sg * 1.9, nz + 0.7))
        box(P, 'grzyb', M @ Matrix.Translation((hx + 0.55, sg * 0.62, nz + 0.35)), (0.34, 0.2, 0.3))
        A = [(hx - 0.3, sg * 0.4, nz + 0.6), (hx - 1.2, sg * 1.7, nz + 2.4), (hx - 0.9, sg * 2.9, nz + 4.4), (hx + 0.3, sg * 2.6, nz + 6.4)]
        T('drewno_j', A, 0.34, 0.12, 4, 6)
        for (o, e) in (((hx - 1.1, sg * 1.6, nz + 2.2), (hx + 0.7, sg * 1.7, nz + 3.6)), ((hx - 1.0, sg * 2.5, nz + 3.6), (hx - 2.6, sg * 3.6, nz + 5.4)),
                       ((hx - 0.8, sg * 2.95, nz + 4.6), (hx + 0.4, sg * 4.3, nz + 5.9))):
            T('drewno_j', [o, e], 0.22, 0.06, 4, 1)
            c = V(*e)
            fan(P, 'liscie_jasne', [c + Vector((math.cos(j * 1.256), math.sin(j * 1.256), 0.4 * (j % 2))) * 0.85 * s for j in range(5)], c + Vector((0, 0, 0.6 * s)))
    # moss saddle with fringes, a skirt on the stone
    for (cx, cz, w) in ((-2.0, 7.25, 1.6), (0.3, 7.0, 1.7), (2.2, 7.7, 1.4)):
        ring = [V(cx + math.cos(j * 0.898) * w, math.sin(j * 0.898) * 1.25, cz - (0.75 if abs(math.sin(j * 0.898)) > 0.6 else 0.1)) for j in range(7)]
        fan('Mech_kepy', 'mech_j' if cx < 0 else 'mech', ring, V(cx, 0, cz + 0.35))
    for k in range(4):
        a = yaw + k * 1.6
        q = Vector((x + math.cos(a) * 3.0 * s, y + math.sin(a) * 2.2 * s, 1.0))
        fan('Mech_kepy', 'mech', [q + Vector((math.cos(j * 1.05) * 1.6, math.sin(j * 1.05) * 1.6, -0.5)) for j in range(6)], q + Vector((0, 0, 0.75)))
    solid_box(x, y, 4.4 * s, 2.5 * s, -2, 9.5, math.degrees(yaw))


def leafage(c, r, rr, base):
    """A small ragged clump of leaves with a few pointed sprays standing out of it."""
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=1, radius=1.0)
    rot = Matrix.Rotation(rr.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rr.uniform(0, 1), 3, 'X')
    at = [c + Vector(((rot @ v.co).x * 1.35, (rot @ v.co).y, (rot @ v.co).z * 0.72)) * r * rr.uniform(0.72, 1.22) for v in tmp.verts]
    for f in tmp.faces:
        q = [at[v.index] for v in f.verts]
        nz = (q[1] - q[0]).cross(q[2] - q[0]).normalized().z
        poly('Brama', 'liscie_jasne' if nz > 0.72 else 'liscie_ciemne' if nz < -0.45 else base, *q)
    tmp.free()
    for k in range(4):
        a = rr.uniform(0, 6.28)
        d, e = Vector((math.cos(a), math.sin(a), rr.uniform(-0.45, 0.35))), Vector((-math.sin(a), math.cos(a), 0))
        o, w = c + d * r * 0.8, 0.34 * r
        for sg in (-1, 1):
            poly('Brama', 'liscie_jasne' if k % 2 else base, o - e * w * sg, o + e * w * sg, o + d * r * rr.uniform(0.6, 0.95) + Vector((0, 0, -0.2)))


def root_gate(x, y, half, h, yaw):
    """The way in from the south: two old saplings bent into one another, seed lamps and a chime under the bow."""
    rr = random.Random(53)
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z')
    for sg in (-1, 1):
        P = [M @ Vector(p) for p in ((sg * (half + 1.6), 0, -1.2), (sg * (half + 0.6), 0.2 * sg, 3.0), (sg * (half + 1.0), -0.4 * sg, 8.5), (sg * half * 0.62, 0.5 * sg, h * 0.86),
                                      (-sg * half * 0.12, -0.5 * sg, h), (-sg * half * 0.75, 0.4 * sg, h + 1.6))]
        pts = vine('Brama', 'kora_j' if sg > 0 else 'kora', P, 1.55, 0.4, 6, 14)
        P2 = [p + Vector((0.9 * math.sin(k * 1.9), 0.9 * math.cos(k * 1.9), 0)) for k, p in enumerate(P[:5])]
        vine('Brama', 'kora' if sg > 0 else 'kora_j', P2, 0.7, 0.25, 4, 11)
        for k in range(4):
            a = yaw + k * 1.57 + 0.5
            f = P[0] + Vector((0, 0, 1.2))
            vine('Brama', 'kora', [f + Vector((0, 0, 2.2)), f + Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 0.7)), f + Vector((math.cos(a) * 4.0, math.sin(a) * 4.0, -0.8))], 0.75, 0.25, 4, 3)
        # leaves: small ragged clumps one over another along the bough's end, loose sprays at their rim
        for q, (k, r_) in enumerate(((9, 0.95), (10, 1.2), (11, 1.35), (12, 1.15), (13, 1.35), (13, 0.95), (14, 1.2))):
            o = Vector((rr.uniform(-1.3, 1.3), rr.choice((-1, 1)) * rr.uniform(0.35, 1.25), rr.uniform(0.2, 1.3) + 0.25 * (q % 2)))
            if k == 14:                                                # (round the bough's cut end)
                o = Vector((0, 0, 0.1))
            leafage(pts[k] + o, r_, rr, ('liscie_b', 'liscie_a', 'liscie_c')[(q + sg) % 3])
        for k, dr in ((8, 3.2), (10, 2.0)):
            hang_lamp(pts[k] - Vector((0, 0, 0.8)), dr, 1.0, 'grzyb')
        s = M @ Vector((sg * (half + 0.9), 0, 0))
        solid_cyl(s.x, s.y, 2.0, -2, 12)
    chime(M @ Vector((0, 0, h - 0.6)), rr)


def nursery(x, y, yaw):
    """The forest folk's nursery: seedlings of the heart tree in pots of bark, a wattle fence, a can, a basket of acorns."""
    rr = random.Random(59)
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z')
    b = G('Sciezka', 'ziemia')
    E = [(-6.6, -4.6), (6.6, -4.6), (6.6, 4.6), (-6.6, 4.6)]
    top = [b.verts.new(M @ Vector((px * 0.93, py * 0.93, 0.42))) for px, py in E]
    low = [b.verts.new(M @ Vector((px * 1.05, py * 1.05, -0.5))) for px, py in E]
    b.faces.new(top)
    for k in range(4):
        b.faces.new((top[k], low[k], low[(k + 1) % 4], top[(k + 1) % 4]))
    for r in range(2):
        for c in range(3):
            px, py = (c - 1) * 3.9 + rr.uniform(-0.3, 0.3), (r - 0.5) * 4.2 + rr.uniform(-0.3, 0.3)
            o = M @ Vector((px, py, 0.4))
            bmesh.ops.create_cone(G('Domki', 'drewno_j' if (r + c) % 2 else 'huba'), cap_ends=True, segments=7, radius1=0.85, radius2=1.2, depth=1.4, matrix=Matrix.Translation(o + Vector((0, 0, 0.7))))
            disc('Domki', 'ziemia', Matrix.Translation(o + Vector((0, 0, 1.43))), 1.02, 0, 7)
            h = rr.uniform(1.8, 3.2)
            tip = o + Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 1.4 + h))
            vine('Domki', 'kora_j', [o + Vector((0, 0, 1.2)), tip], 0.17, 0.09, 4, 1)
            clump(tip, 0.95 + 0.12 * h, (1, 1, 0.9), 1, 400 + r * 3 + c, 'liscie_jasne' if c % 2 else 'liscie_b', 'Domki')
            if (r + c) % 2 == 0:
                seed_lamp(o + Vector((1.2, 0.2, 2.0)), 0.42, 'grzyb')
    # wattle on three sides, open to the path
    def wattle(p, q):
        p, q = Vector(p), Vector(q)
        n = max(2, round((q - p).length / 2.2))
        for k in range(n + 1):
            a = M @ p.lerp(q, k / n)
            beam('Domki', 'belki', a + Vector((0, 0, -0.6)), a + Vector((0, 0, 2.3)), 0.3)
        for j in range(3):
            P = [M @ (p.lerp(q, k / n) + Vector((0, 0, 0.75 + j * 0.6))) + Vector((0, 0, 0.12 * (-1) ** (k + j))) for k in range(n + 1)]
            for a, b_ in zip(P, P[1:]):
                beam('Domki', 'drewno_j' if j % 2 else 'huba', a, b_, 0.22, 0.42)
    wattle((-7.0, 5.0, 0), (7.0, 5.0, 0))
    wattle((7.0, 5.0, 0), (7.0, -5.0, 0))
    wattle((-7.0, 5.0, 0), (-7.0, 0.5, 0))
    # a watering can of bark and a basket of acorns by the open side
    o = M @ Vector((-6.4, -5.4, 0))
    bmesh.ops.create_cone(G('Domki', 'metal'), cap_ends=True, segments=8, radius1=0.75, radius2=0.6, depth=1.3, matrix=Matrix.Translation(o + Vector((0, 0, 0.6))))
    beam('Domki', 'metal', o + Vector((0.5, 0, 0.5)), o + Vector((1.7, 0, 1.6)), 0.22)
    beam('Domki', 'metal', o + Vector((-0.6, 0, 1.0)), o + Vector((-0.2, 0, 1.9)), 0.16)
    beam('Domki', 'metal', o + Vector((-0.2, 0, 1.9)), o + Vector((0.5, 0, 1.3)), 0.16)
    basket(M @ Vector((4.4, -5.6, 0)), rr)
    c = M @ Vector((0, 0, 0))
    solid_box(c.x, c.y, 7.2, 5.2, -2, 2.6, math.degrees(yaw))


def basket(o, rr):
    bmesh.ops.create_cone(G('Domki', 'huba'), cap_ends=True, segments=8, radius1=0.95, radius2=1.3, depth=1.4, matrix=Matrix.Translation(o + Vector((0, 0, 0.65))))
    for k in range(6):
        a = k * 1.05
        q = o + Vector((math.cos(a) * 0.7 * (k > 0), math.sin(a) * 0.7 * (k > 0), 1.45))
        bmesh.ops.create_cone(G('Domki', 'huba_c'), cap_ends=False, segments=5, radius1=0.4, radius2=0.1, depth=0.8, matrix=Matrix.Translation(q + Vector((0, 0, 0.2))) @ Matrix.Rotation(rr.uniform(-0.7, 0.7), 4, 'X'))


def hives(x, y, yaw):
    """Straw skeps on a log bench."""
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z')
    box('Domki', 'drewno_j', M @ Matrix.Translation((0, 0, 1.75)), (8.6, 2.6, 0.45))
    for sx in (-3.2, 0, 3.2):
        bmesh.ops.create_cone(G('Domki', 'kora'), cap_ends=True, segments=7, radius1=0.9, radius2=0.75, depth=2.4, matrix=M @ Matrix.Translation((sx, 0, 0.6)))
    for i, sx in enumerate((-2.7, 0.1, 2.8)):
        o = M @ Matrix.Translation((sx, 0, 1.95))
        prof = [(1.2, 0), (1.3, 0.75), (1.1, 1.5), (0.7, 2.15), (0.15, 2.5)]
        n = 8
        for j in range(4):
            b = G('Domki', 'huba_j' if j % 2 else 'sloma')
            for k in range(n):
                a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                (r0, z0), (r1, z1) = prof[j], prof[j + 1]
                b.faces.new([b.verts.new(o @ Vector((math.cos(a) * r, math.sin(a) * r, z))) for a, r, z in ((a0, r0, z0), (a1, r0, z0), (a1, r1, z1), (a0, r1, z1))])
        disc('Domki', 'ciemno', o @ Matrix.Translation((0, -1.27, 0.5)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), 0.34, 0, 6)
    c = M @ Vector((0, 0, 0))
    solid_box(c.x, c.y, 4.3, 1.4, -1, 4.4, math.degrees(yaw))


def owl(p, yaw, s=1.0):
    M = Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1))
    P = 'Straznicy'
    bmesh.ops.create_icosphere(G(P, 'kora_j'), subdivisions=1, radius=1.0, matrix=M @ Matrix.Translation((0, 0, 1.2)) @ Matrix.Diagonal((0.95, 0.85, 1.35, 1)))
    bmesh.ops.create_icosphere(G(P, 'kora_j'), subdivisions=1, radius=0.8, matrix=M @ Matrix.Translation((0, -0.1, 2.7)) @ Matrix.Diagonal((1.1, 0.95, 0.85, 1)))
    for sg in (-1, 1):
        F = M @ Matrix.Translation((sg * 0.38, -0.78, 2.8)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
        disc(P, 'huba_j', F, 0.4, 0.05, 7)
        disc(P, 'ogien', F, 0.2, 0.14, 6)
        poly(P, 'kora', M @ Vector((sg * 0.25, -0.3, 3.2)), M @ Vector((sg * 0.75, -0.2, 3.1)), M @ Vector((sg * 0.75, -0.3, 3.9)))
        poly(P, 'kora', M @ Vector((sg * 0.75, -0.2, 3.1)), M @ Vector((sg * 0.25, -0.3, 3.2)), M @ Vector((sg * 0.75, -0.3, 3.9)))
        poly(P, 'kora', M @ Vector((sg * 0.7, -0.4, 2.0)), M @ Vector((sg * 1.05, 0.5, 1.9)), M @ Vector((sg * 0.8, 0.5, 0.0)))
    poly(P, 'huba', M @ Vector((-0.14, -0.85, 2.7)), M @ Vector((0.14, -0.85, 2.7)), M @ Vector((0, -1.1, 2.35)))


def build_folk():
    """The homes and the work of the forest folk round the foot, the guardians, the way in from the south."""
    rr = random.Random(61)
    root_gate(6.6, 82.0, 9.5, 17.0, math.radians(6))
    stag(-11.0, 56.0, math.radians(66), 1.0, 0.0, 1)
    stag(18.5, 66.0, math.radians(108), 0.94, 1.6, 2)
    nursery(22.5, 49.5, math.radians(100))
    # the round doors in the foot: by the heart's gate, on the east side and on the west one
    for (deg, z, r, side) in ((130, 3.4, 2.9, -1), (194, 3.3, 2.7, 1), (-16, 3.2, 2.7, -1)):
        a = math.radians(deg)
        p = trunk_pt(z, a, max(outer_r(z + q, a + e) for q in (-1.5, 0) for e in (-0.05, 0, 0.05)) + 0.2)
        n = Vector((math.cos(a), math.sin(a), 0))
        porch(p, n, r)
        folk_door(p + n * 0.9, n, r, True, side)
        q = p + n * 4.0
        slab(q.x, q.y, 2.6, 1.8, 0.45, rr, 'kamien', yaw=a)
    # bees by the door on the south side
    hives(-13.0, 41.0, math.radians(196))
    # windows and hollows up the trunk, every side
    for deg, z, r in ((78, 37.0, 2.3), (118, 45.0, 1.5), (176, 36.5, 2.0), (212, 46.0, 1.4), (15, 40.0, 1.7), (-78, 36.0, 2.6), (-104, 49.0, 1.6), (-40, 45.0, 1.4)):
        a = math.radians(deg)
        p = trunk_pt(z, a)
        n = (p - axis(z)).normalized()
        round_window(p + n * 0.75, n, r)
    for deg, z, r in ((98, 53.0, 2.0), (148, 41.0, 1.7), (52, 33.0, 1.6), (-8, 51.0, 1.7), (-150, 42.0, 1.8), (-120, 12.5, 1.6)):
        knot_hollow(z, math.radians(deg), r, rr)


def porch(p, n, r):
    """A swelling of the bark the door stands in, so it sits flat against the slope."""
    n = Vector((n.x, n.y, 0)).normalized()
    M = frame_at(p, n)
    ring_frame('Domki', 'kora', M @ Matrix.Translation((0, 0, -0.4)), r + 0.4, 1.5, 1.2, 9, 1.05)
    ring_frame('Domki', 'kora', M @ Matrix.Translation((0, 0, -2.4)), r + 1.6, 1.6, 2.2, 9, 1.05)


def build_bark():
    """Layers of torn bark on the trunk and the great roots, cushions of moss on what lies up, the brackets."""
    rr = random.Random(67)
    windows = [(78, 37), (118, 45), (176, 36.5), (212, 46), (15, 40), (-78, 36), (-104, 49), (-40, 45), (98, 53), (148, 41), (52, 33), (-8, 51), (-150, 42),
               (-120, 12.5), (100, 31), (192, 31)]
    doors = [(-90, 26.0, 13.0), (90, 28.0, 14.0), (130, 9.0, 8.0), (194, 9.0, 8.0), (-16, 9.0, 8.0)]
    for i in range(12):                                             # one column of slabs down every ridge
        c = math.radians(-90 + 30 * i)
        z = 3.0 + (i % 3) * 2.0
        while z < 52:
            h = rr.uniform(5.5, 9.0)
            a = c + twist(z + h / 2)
            deg = math.degrees(a)
            r = base_r(z)
            near = any(z < top and abs(math.remainder(deg - d, 360)) * math.pi / 180 * max(r, 18) < w for d, top, w in doors)
            near = near or any(z - 3.5 < wz < z + h + 3 and abs(math.remainder(deg - d, 360)) < 17 for d, wz in windows)
            if not near and rr.random() < 0.82:
                plate('Kora', 'kora_j' if rr.random() < 0.6 else 'kora', trunk_surf(z, a + rr.uniform(-0.04, 0.04)), rr.uniform(1.6, 2.4) + r * 0.03, h, rr)
            z += h * rr.uniform(0.85, 1.2)
    for z, deg, w in ((5, -40, 5), (4, 30, 5), (8, 168, 4), (6, 55, 3), (12, 100, 0), (9, -140, 4), (7, 135, 5), (14, 140, 4), (18, 52, 4), (20, 200, 4),
                      (12, 0, 4), (24, 128, 3), (39, 70, 3), (44, 160, 3), (34, -20, 3), (50, 20, 3), (5, 222, 5), (3, -65, 4)):
        if w:
            moss_mat(trunk_surf(z, math.radians(deg)), w, w * 0.62, rr, 4)
    for j, fr in enumerate(ROOT_FRAMES):
        n = len(fr) - 1
        for k in range(3, n - 2, 2):
            for sd in (-1, 1):
                if rr.random() < 0.72:
                    w = min(2.1, fr[k][4] * 0.55)
                    plate('Kora', 'kora_j' if rr.random() < 0.65 else 'kora', tube_surf(fr, k, sd * rr.uniform(0.9, 1.5)), w, rr.uniform(4.0, 6.0), rr, 0.6)
        for k in range(5, n - 1, 2):
            moss_mat(tube_surf(fr, k, rr.uniform(-0.45, 0.45)), min(3.2, fr[k][4] * 0.95), rr.uniform(2.0, 3.2), rr, 4)
        # a rootlet wound round it
        P = []
        for q in range(8):
            k = 4 + (n - 6) * q / 7
            f = tube_surf(fr, int(k), 0.6 + q * 0.75 + j)
            P.append(f(0, 0, 0.15))
        vine('Kora', 'kora_j', P, 0.75, 0.3, 4, 14)
        # toes: the foot parts into rootlets that grip the ground
        p, _, _, _, r = fr[n - 2]
        out_ = Vector((fr[n][0].x - fr[n - 5][0].x, fr[n][0].y - fr[n - 5][0].y, 0)).normalized()
        for q, sp in enumerate((-1.25, -0.4, 0.45, 1.3)):
            e = Matrix.Rotation(sp, 3, 'Z') @ out_
            L = rr.uniform(6.0, 8.5) if j < 4 else 5.0
            z0 = 4.6 + q % 2 * 1.4
            f = min(fr, key=lambda t: abs(t[0].z - z0) + (99 if t[0].xy.length < 48 - (j == 4) * 10 else 0))[0]
            vine('Korzenie_male', 'kora_j' if q % 2 else 'kora', [f + e * r * 0.3 + Vector((0, 0, 1.4)), f + e * (r + 1.2) + Vector((0, 0, 1.4 - z0 * 0.55)),
                                                               Vector((f.x, f.y, 0.7)) + e * (r + L * 0.65), Vector((f.x, f.y, -1.4)) + e * (r + L)], 1.25, 0.35, 5, 4)
        # brackets and moss on the outer slope, at a player's height and over it
        k1 = n - 6

        def on_foot(q, fr=fr, k1=k1, out_=out_):
            s = tube_surf(fr, k1 + q, side_angle(fr, k1 + q, out_) + (0.35 if q % 2 else -0.3))
            return s(0, 0, 0), (s(0, 0, 1) - s(0, 0, 0)).normalized()
        shelves_on(on_foot, 2.3 if j < 4 else 1.7, 3, rr)
        for q in (n - 8, n - 5):
            moss_mat(tube_surf(fr, q, side_angle(fr, q, out_) + rr.uniform(0.5, 0.9) * (-1) ** q), 2.2, 2.6, rr, 3)
        # what hangs under the bow
        top = max(range(8, n), key=lambda k: fr[k][0].z)
        if j < 4:
            for q, dr in ((-1, 2.4), (1, 3.2)):
                p, _, _, _, r = fr[min(n, top + q)]
                hang_lamp(p - Vector((0, 0, r * 0.85)), dr, 1.05, 'grzyb' if (q + j) % 2 else 'ogien')
            if j in (0, 2):
                p, _, _, _, r = fr[top]
                chime(p - Vector((0, 0, r * 0.85)), rr)
        # brackets on its shoulder, on the side that looks outwards
        side = Vector((0, 1, 0)) if j < 2 else Vector((-0.5, -1, 0)).normalized()
        k0 = 6 if j < 4 else 5

        def on_root(q, fr=fr, k0=k0, side=side):
            k = k0 + q
            a = side_angle(fr, k, side) + (0.22 if q % 2 else -0.22)
            s = tube_surf(fr, k, a)
            return s(0, 0, 0), (s(0, 0, 1) - s(0, 0, 0)).normalized()
        shelves_on(on_root, 2.1, 3, rr)
    # tall stacks on the trunk
    for deg, z0, cnt, w0 in ((62, 15, 5, 3.6), (133, 12, 5, 3.4), (186, 15, 5, 3.4), (-20, 34, 4, 3.0), (-124, 17, 4, 3.0), (152, 33, 4, 3.0)):
        def on_trunk(q, deg=deg, z0=z0):
            z = z0 + q * 2.4
            a = math.radians(deg) + (0.09 if q % 2 else -0.05)
            p = trunk_pt(z, a)
            n = (p - axis(z)).normalized()
            return p, Vector((n.x, n.y, 0.12)).normalized()
        shelves_on(on_trunk, w0, cnt, rr)


def build_undergrowth():
    """Ferns, toadstools and moss where the roots meet the ground; the free places stay empty."""
    rr = random.Random(71)
    spots = [(15, 34), (-13, 36), (31, 35), (14, 58), (-7, 58), (-33, 24), (-44, 26), (-31, 36), (36, 26), (47, 42), (39, 55), (-47, 2), (-38, 6), (-50, -18),
             (-41, -12), (-34, -24), (-24, -42), (-12, -42), (13, -41), (22, -34), (31, -22), (34, -12), (39, 4), (-58, 25), (-62, -2), (16, 78), (-4, 77),
             (15, -60), (-17, -57)]
    for i, (x, y) in enumerate(spots):
        fern(x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 0.0, rr.uniform(2.4, 3.8), rr, 6 if i % 2 else 5)
    caps = ('kapelusz', 'huba', 'kapelusz')
    for i, (x, y, h) in enumerate(((13.5, 37.5, 4.6), (16.2, 38.8, 2.8), (-10.8, 39.0, 3.4), (-29.0, 31.5, 5.2), (-26.4, 33.8, 3.0), (-31.8, 34.0, 2.2), (32.5, 29.5, 4.2), (35.0, 31.5, 2.6),
                                    (-3.5, 74.5, 2.6), (17.5, 75.5, 3.0), (-46.0, 7.0, 4.6), (-43.5, 4.0, 2.8), (-48.5, 3.5, 2.0), (-36.0, -20.0, 4.0), (-38.0, -22.5, 2.4),
                                    (35.0, -8.0, 4.0), (36.8, -5.2, 2.5), (17.5, -39.0, 2.6), (-15.5, -40.0, 3.0), (15.5, -56.5, 2.2), (12.8, 55.5, 2.0), (-6.0, 53.0, 2.2))):
        mushroom(x, y, 0.0, h, h * 0.52, caps[i % 3], h > 2.5, (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4)), h > 3.9)
    # cushions of moss on the ground along the foot
    for deg in range(0, 360, 15):
        if min(abs(math.remainder(deg - d, 360)) for d in (-90, 90, 130, 194, -16)) < 17:
            continue
        a = math.radians(deg + rr.uniform(-4, 4))
        r = outer_r(0.6, a) + rr.uniform(-0.5, 1.5)
        c = Vector((math.cos(a) * r, 2.1 + math.sin(a) * r, 0.0))
        s = rr.uniform(2.0, 3.6)
        fan('Mech_kepy', 'mech' if deg % 30 else 'mech_j', [c + Vector((math.cos(j * 0.898) * s, math.sin(j * 0.898) * s * 0.8, -0.35)) for j in range(7)], c + Vector((0, 0, 0.3 * s)))


# ------------------------------------------------------------------------------------------------ stairs and gallery
GAL_Z = 28.0
GAL_R0, GAL_R1 = 15.5, 24.6      # the gallery's planks, from the trunk's axis at its height
STAIR_A = (20.0, -56.0)          # the stair's foot and top (degrees), clockwise seen from above
GAL_A = (-54.0, -286.0)          # the gallery: over the north door, round the east side, to the balcony over the heart's gate


def radial(deg):
    a = math.radians(deg)
    return Vector((math.cos(a), math.sin(a), 0))


def build_stairs_gallery():
    """The stair from the ground up the west side to the gallery that runs round the trunk from the north door to the south."""
    P = 'Schody_K'
    nst = 19
    c0 = axis(GAL_Z)

    def step(k):
        u = k / nst
        deg = STAIR_A[0] + (STAIR_A[1] - STAIR_A[0]) * u
        z = 0.9 + (GAL_Z - 0.9) * u
        a = math.radians(deg)
        r_in = max(max(outer_r(z, a + q) for q in (-0.1, -0.05, 0, 0.05, 0.1)) + 0.2, GAL_R0 + 1.0)
        c = axis(z).lerp(Vector((c0.x, c0.y, z)), u)
        return c, radial(deg), z, r_in

    S = [step(k) for k in range(nst + 1)]
    # an even sweep: the inner edge never jumps from step to step
    rad = [s[3] for s in S]
    for _ in range(6):
        rad = [max(rad[k], (rad[max(k - 1, 0)] + rad[min(k + 1, nst)]) / 2) for k in range(nst + 1)]
    mid = [S[k][0] + S[k][1] * (rad[k] + 2.7) for k in range(nst + 1)]
    out = [S[k][0] + S[k][1] * (rad[k] + 5.6) for k in range(nst + 1)]
    prev_i = None
    for k in range(nst + 1):
        z, d = S[k][2], S[k][1]
        t = (mid[min(k + 1, nst)] - mid[max(k - 1, 0)])
        t.z = 0
        t.normalize()
        L = (mid[min(k + 1, nst)] - mid[max(k - 1, 0)]).xy.length / (1 if k in (0, nst) else 2) + 0.35
        e = Vector((-t.y, t.x, 0))
        e = e if e.dot(d) > 0 else -e
        c = mid[k]
        M = Matrix(((t.x, e.x, 0, c.x), (t.y, e.y, 0, c.y), (0, 0, 1, z - 0.2), (0, 0, 0, 1)))
        box(P, 'deski' if k % 2 else 'deski_b', M, (L, 5.6, 0.4))
        po = out[k] + Vector((0, 0, -0.55))
        if k:
            beam(P, 'belki', out[k - 1] + Vector((0, 0, -0.55)), po, 0.5, 0.8)
        if k % 3 == 0:
            box(P, 'belki', Matrix.Translation(po + Vector((0, 0, 2.3))), (0.45, 0.45, 4.4))
            if k:
                beam(P, 'belki', S[k][0] + d * (rad[k] - 0.4) + Vector((0, 0, -min(4.5, z))), po + Vector((0, 0, -0.2)), 0.45)
                beam(P, 'lina', prev_i, po + Vector((0, 0, 4.1)), 0.24)
            prev_i = po + Vector((0, 0, 4.1))
    solid_ramp(mid[0] + (mid[0] - mid[1]).normalized() * 2.6 + Vector((0, 0, 0)), mid[0], 2.8)
    for k in range(0, nst, 2):
        j = min(k + 2, nst)
        solid_ramp(mid[k], mid[j], 2.9, 0.35)
        a, b = out[k], out[j]
        q = (b - a).xy.length / 2
        c = (a + b) / 2
        solid_box(c.x, c.y, 0.2, q, a.z + 3.4, b.z + 3.4, math.degrees(math.atan2(b.y - a.y, b.x - a.x)) - 90.0, 'ramp')
    # the gallery
    n = 21
    pts, prev = [], None
    for k in range(n + 1):
        deg = GAL_A[0] + (GAL_A[1] - GAL_A[0]) * k / n
        d = radial(deg)
        wide = 2.6 * math.exp(-((deg + 270) / 15.0) ** 2)              # the balcony over the heart's gate
        pts.append((deg, d, GAL_R1 + wide))
    for k in range(n):
        dm = radial((pts[k][0] + pts[k + 1][0]) / 2)
        tang = Vector((-dm.y, dm.x, 0))
        r1 = (pts[k][2] + pts[k + 1][2]) / 2
        chord = 2 * r1 * math.sin(math.radians(abs(pts[k + 1][0] - pts[k][0]) / 2))
        for q in (0, 1):                                                # two boards a bay
            ra, rb = (GAL_R0, (GAL_R0 + r1) / 2 - 0.06) if q == 0 else ((GAL_R0 + r1) / 2 + 0.06, r1)
            b = G('Galeria_K', 'deski' if (k + q) % 2 else 'deski_b')
            V = []
            for z in (GAL_Z - 0.45, GAL_Z + (0.03 if (k + q) % 2 else 0.0)):
                V += [b.verts.new(c0 + pts[i][1] * r + Vector((0, 0, z - GAL_Z))) for i, r in ((k, ra), (k + 1, ra), (k + 1, rb), (k, rb))]
            for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                b.faces.new([V[i] for i in f])
        c = c0 + dm * (GAL_R0 + r1) / 2
        solid_box(c.x, c.y, (r1 - GAL_R0) / 2, chord / 2 + 0.1, GAL_Z - 0.5, GAL_Z, math.degrees(math.atan2(dm.y, dm.x)))
        if k > 1:                                                       # (the stair comes up through the first bays)
            c = c0 + dm * r1 * math.cos(math.radians(5))
            solid_box(c.x, c.y, 0.2, chord / 2, GAL_Z - 0.5, GAL_Z + 3.6, math.degrees(math.atan2(dm.y, dm.x)))
    for k, (deg, d, r1) in enumerate(pts):
        po = c0 + d * (r1 - 0.25)
        if k >= 2:
            box('Galeria_K', 'belki', Matrix.Translation(po + Vector((0, 0, 1.7))), (0.45, 0.45, 4.0))
        z = GAL_Z - 7.0
        a = math.radians(deg)
        beam('Galeria_K', 'belki', trunk_pt(z, a) - d * 0.8, po + Vector((0, 0, -0.7)), 0.6)
        if k > 2:
            qo = c0 + pts[k - 1][1] * (pts[k - 1][2] - 0.25)
            beam('Galeria_K', 'belki', qo + Vector((0, 0, 3.5)), po + Vector((0, 0, 3.5)), 0.36)
            beam('Galeria_K', 'lina', qo + Vector((0, 0, 1.8)), po + Vector((0, 0, 1.8)), 0.2)
        if k > 0:
            qo = c0 + pts[k - 1][1] * (pts[k - 1][2] - 0.25)
            beam('Galeria_K', 'belki', qo + Vector((0, 0, -0.7)), po + Vector((0, 0, -0.7)), 0.4, 0.55)
        if k in (3, 7, 11, 15, 19):                                      # a lantern over the rail
            box('Latarnie', 'metal', Matrix.Translation(po + Vector((0, 0, 4.4))), (0.14, 0.14, 1.6))
            lantern(po + Vector((0, 0, 6.2)), 0.8)
        elif k > 2 and k % 2:
            hang_lamp(po + Vector((0, 0, -0.9)), 1.8 + (k % 3), 0.85, 'grzyb' if k % 4 == 1 else 'ogien')
    # the end of the gallery: a rail across, the folk's upper doors
    d, r1 = pts[-1][1], pts[-1][2]
    beam('Galeria_K', 'belki', c0 + d * (GAL_R0 + 1.5) + Vector((0, 0, 3.5)), c0 + d * (r1 - 0.25) + Vector((0, 0, 3.5)), 0.36)
    c = c0 + d * (GAL_R0 + r1) / 2
    solid_box(c.x, c.y, (r1 - GAL_R0) / 2, 0.2, GAL_Z - 0.5, GAL_Z + 3.6, math.degrees(math.atan2(d.y, d.x)))
    for deg in (100.0, 192.0):
        a = math.radians(deg)
        z = GAL_Z + 2.9
        p = trunk_pt(z, a)
        n_ = Vector((math.cos(a), math.sin(a), 0))
        folk_door(p + n_ * 0.9, n_, 2.6, True, 1)
        ring_frame('Domki', 'kora', frame_at(p + n_ * 0.4, n_), 3.0, 1.3, 1.0, 9)


def trunk_solids():
    """The hollow trunk: a wall round the heart's chamber, open at both gates, in three bands up the flare."""
    c = axis(0)
    for deg in range(0, 360, 15):
        m = deg + 7.5
        if min(abs(math.remainder(m - d, 360)) for d in (-90, 90)) < 30:
            continue
        a = math.radians(m)
        bands = ((-4, 9.6, 3.4, 17.5), (9.6, 14.0, 9.6, 16.0), (14.0, 27.4, 17.0, 11.0))
        if -60 < math.remainder(m, 360) < 30:                     # under the stair the flare in finer steps: no wall beside it
            bands = ((-4, 3.2, 2.2, 17.5), (3.2, 6.4, 4.4, 17.5), (6.4, 10.0, 7.4, 17.0), (10.0, 14.0, 11.0, 16.0), bands[2])
        for z0, z1, zr, r0 in bands:
            r = [outer_r(zr, a + q) for q in (-0.1, -0.05, 0, 0.05, 0.1)]
            r = min(r) if len(bands) > 3 else sum(r) / 5
            q = axis(zr)
            mx, my = q.x + math.cos(a) * (r + r0) / 2, q.y + math.sin(a) * (r + r0) / 2
            solid_box(mx, my, (r - r0) / 2, r * math.tan(math.radians(7.5)), z0, z1, m)
    for (ya, yb, hw) in ((-23.5, -14.0, DOOR_W), (15.5, 26.0, GATE_W)):
        for sg in (-1, 1):
            solid_box(sg * (hw + 0.5 + 4.2), (ya + yb) / 2, 4.2, (yb - ya) / 2, -4, 27.4)
        solid_box(0, (ya + yb) / 2, hw + 0.6, (yb - ya) / 2, 19.5, 27.4)
    q = axis(33)
    solid_cyl(q.x, q.y, 16.6, 27.4, 72)
    solid_cyl(c.x, c.y, 18.6, -3, 0.8)


def root_solids():
    for fr in ROOT_FRAMES:
        n = len(fr) - 1
        for k in range(4, n, 2):
            (p, _, _, _, r), (q, _, _, _, r2) = fr[k], fr[min(k + 2, n)]
            if max(p.z + r, q.z + r2) < 0.6:
                continue
            m, rr = (p + q) / 2, (r + r2) / 2
            d = Vector((q.x - p.x, q.y - p.y, 0))
            lo = min(p.z, q.z) - rr * 0.8
            hi = max(m.z + rr * 0.8, 0.6)
            if d.length < 0.8:
                d = Vector((p.x, p.y, 0)).normalized() * 0.8
            solid_box(m.x, m.y, d.length / 2 + 0.8, rr * 0.95, -5 if lo < 5.6 else lo, hi, math.degrees(math.atan2(d.y, d.x)))


def deck_solids():
    solid_cyl(-20.5, -10.0, 5.2, -3, 9.6)                          # the boulder that fills the nook between two roots
    solid_box(0, -24.5, 9.0, 8.5, -3, 1.3)
    solid_ramp((0, -37.4, 0.0), (0, -33.0, 1.3), 4.4)
    for x in (-8.3, 8.3):
        solid_box(x, -27.0, 0.35, 6.0, 1, 4.9)
        solid_cyl(x * 1.18, -33.5, 0.6, -1, 10.5)
    solid_box(-5.2, -24.0, 1.7, 1.3, 1, 3.6)
    for x, y, r, h in ((-13.0, -57.0, 2.5, 9.0), (13.0, -58.0, 2.3, 8.0), (-30.0, -42.0, 2.1, 6.6)):
        solid_cyl(x, y, r, -1, h)


def build_vines():
    r = random.Random(31)
    b = G('Pnacza', 'pnacza')
    anchors = []
    for fr in LIMB_FRAMES[:]:
        for k in r.sample(range(2, len(fr) - 1), 1):
            p, t, nrm, bi, rad = fr[k]
            anchors.append((p - Vector((0, 0, rad * 0.8)), r.uniform(7, 20)))
    for fr in ROOT_FRAMES[:4]:          # short ones under the root arches
        for k in (12, 16):
            p, t, nrm, bi, rad = fr[k]
            anchors.append((p - Vector((0, 0, rad * 0.85)), r.uniform(2.5, 5.0)))
    for k, (a0, L) in enumerate(anchors):
        if k % 2 and L > 6:
            continue
        n = 3 if L > 6 else 2
        w = 0.7
        prev = None
        ph = r.uniform(0, 6)
        for s in range(n + 1):
            u = s / n
            p = a0 + Vector((math.sin(u * 3 + ph) * 0.7, math.cos(u * 2 + ph) * 0.7, -L * u))
            q1 = [b.verts.new(p + Vector((-w, 0, 0))), b.verts.new(p + Vector((w, 0, 0))),
                  b.verts.new(p + Vector((0, -w, 0))), b.verts.new(p + Vector((0, w, 0)))]
            if prev:
                b.faces.new((prev[0], prev[1], q1[1], q1[0]))
                b.faces.new((prev[2], prev[3], q1[3], q1[2]))
            prev = q1
            w *= 0.85
        # a small leaf tuft every few strands
        if k % 3 == 0:
            bmesh.ops.create_icosphere(b, subdivisions=1, radius=1.2,
                                       matrix=Matrix.Translation(a0 + Vector((0, 0, -L * 0.45))) @ Matrix.Diagonal((1, 1, 1.6, 1)))


def build_stones():
    # three standing stones: two flanking the path where it enters the clearing, one by the west root
    standing_stone(-13.0, -57.0, 9.5, 2.6, (-4, -95, 0), 1, 0)
    standing_stone(13.0, -58.0, 8.5, 2.4, (4, -95, 0), 2, 1)
    standing_stone(-30.0, -42.0, 7.0, 2.2, (-24, -95, 0), 3, 2)
    # a few boulders at the stone feet
    for (x, y, s, sd) in ((-21, -11, 6.4, 9), (-14, -56, 1.6, 4), (13.5, -61.5, 1.3, 5), (-32, -39, 1.4, 6), (24, -40, 2.0, 7)):
        rr = random.Random(sd)
        vs = bmesh.ops.create_icosphere(G('Kamienie_K', 'kamien_c'), subdivisions=1, radius=s,
                                        matrix=Matrix.Translation((x, y, s * 0.3)) @ Matrix.Diagonal((1.3, 1, 0.7, 1)))['verts']
        for v in vs:
            v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.5, 0.5))) * s * 0.2


def build():
    t = time.time()
    build_trunk()
    build_roots()
    build_limbs()
    build_crown()
    build_stones()
    build_shrine()
    build_heart()
    build_south_gate()
    build_paths()
    build_folk()
    build_stairs_gallery()
    build_bark()
    build_veins()
    build_undergrowth()
    build_vines()
    trunk_solids()
    root_solids()
    deck_solids()
    print('BUILD GEO %.1fs' % (time.time() - t), 'SOLIDS', len(SOLIDS), flush=True)


build_scene = build


def settle(far=14.0):
    """Turns every sheet of faces to the side a player sees it from (Import 3D draws one side only) and takes away the faces
    nobody can see: feet in the ground, backs in the bark, ends inside another beam. Rays from each face, both ways; a
    connected sheet turns as one."""
    from mathutils.bvhtree import BVHTree
    vs, ps = [], []
    for (part, mat), b in GEO.items():
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        if part == 'Wnetrze':                                     # (the smooth wall needs few faces)
            rim = {v for e in b.edges if len(e.link_faces) < 2 for v in e.verts}
            bmesh.ops.dissolve_limit(b, angle_limit=math.radians(11), verts=[v for v in b.verts if v not in rim],
                                     edges=[e for e in b.edges if not rim & set(e.verts)])
        bmesh.ops.triangulate(b, faces=b.faces[:])
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_area() < 1e-6], context='FACES')
        b.faces.index_update()
        b.normal_update()
        for f in b.faces:
            ps.append(list(range(len(vs), len(vs) + 3)))
            vs += [v.co.copy() for v in f.verts]
    ps.append(list(range(len(vs), len(vs) + 4)))                  # the ground, with room for its slopes at the rim
    vs += [Vector((x, y, -1.3)) for x, y in ((-300, -300), (300, -300), (300, 300), (-300, 300))]
    tree = BVHTree.FromPolygons(vs, ps)
    dirs = []
    for k in range(48):
        z = 1 - (2 * k + 1) / 48
        q = math.sqrt(1 - z * z)
        dirs.append(Vector((q * math.cos(k * 2.39996), q * math.sin(k * 2.39996), z)))

    def side(points, n):
        """(the mean free way of the rays on the side n, whether any runs `far`)"""
        total, count, seen = 0.0, 0, False
        for p in points:
            for d in dirs:
                if d.dot(n) > 0.08:
                    hit = tree.ray_cast(p + n * 0.015, d, 60.0)
                    w = 60.0 if hit[0] is None else hit[3]
                    seen = seen or w >= far
                    total += w
                    count += 1
        return total / max(count, 1), seen
    gone = turned = 0
    for (part, mat), b in GEO.items():
        b.faces.ensure_lookup_table()
        score = {}
        for f in b.faces:
            c = f.calc_center_median()
            pts = [c] + [c.lerp(v.co, 0.85) for v in f.verts]
            score[f.index] = side(pts, f.normal), side(pts, -f.normal)
        sign, drop, flip = {}, [], []
        for f0 in b.faces:
            if f0.index in sign:
                continue
            sign[f0.index] = 1
            stack, sheet = [f0], [f0]
            while stack:
                f = stack.pop()
                for lp in f.loops:
                    if len(lp.edge.link_faces) == 2 and part != 'Oscieza':   # (the gates' jambs: each face for itself)
                        o = lp.link_loop_radial_next
                        if o.face.index not in sign:
                            sign[o.face.index] = sign[f.index] * (1 if o.vert != lp.vert else -1)
                            stack.append(o.face)
                            sheet.append(o.face)
            vote = sum((score[f.index][0][0] - score[f.index][1][0]) * sign[f.index] * f.calc_area() for f in sheet)
            for f in sheet:
                if part == 'Konary_K' and mat == 'mech' and min(v.co.z for v in f.verts) > 62:
                    drop.append(f)                                 # (the tops of the limbs, in the crown)
                    continue
                s = sign[f.index] * (1 if vote >= 0 else -1)
                if s < 0:
                    flip.append(f)
                if not score[f.index][0 if s > 0 else 1][1] and part not in ('Paprocie', 'Pnacza'):
                    drop.append(f)
        turned += len(flip)
        gone += len(drop)
        if flip:
            bmesh.ops.reverse_faces(b, faces=flip)
        bmesh.ops.delete(b, geom=drop, context='FACES')
        if part in ('Paprocie', 'Pnacza'):                        # single leaves, seen from both sides
            geo = bmesh.ops.duplicate(b, geom=b.faces[:])['geom']
            bmesh.ops.reverse_faces(b, faces=[g for g in geo if isinstance(g, bmesh.types.BMFace)])
    print('SETTLE turned', turned, 'dropped', gone, flush=True)


# ------------------------------------------------------------------------------------------------- scene objects
def mk_mat(name):
    hx, ro, em, rbx, _ = MATS[name]
    return kit.make_material('sp_' + name, hx, ro, 0.6 if name == 'metal' else 0.0, em)


GROUPS = {                 # the parts merged into one mesh per colour (fewer MeshParts in the game)
    'Drzewo': ('Pien_K', 'Oscieza', 'Kora', 'Konary_K', 'Konar_martwy_K', 'Wnetrze', 'Wnetrze_K', 'Rama_K', 'Dziuple', 'Serce', 'Zyly'),
    'Korzenie': ('Korzenie_K', 'Korzenie_male', 'Brama', 'Straznicy'),
    'Lud': ('Domki', 'Pomost_K', 'Schody_K', 'Galeria_K', 'Okna', 'Lampki', 'Sciezka', 'Kamienie_K', 'Kamienie_Runy'),
    'Poszycie': ('Mech_kepy', 'Paprocie', 'Grzyby', 'Huby', 'Pnacza'),
}


def merge_parts():
    for group, parts in GROUPS.items():
        for part, mat in [k for k in GEO if k[0] in parts]:
            src = GEO.pop((part, mat))
            me = bpy.data.meshes.new('tmp')
            src.to_mesh(me)
            src.free()
            G(group, mat).from_mesh(me)
            bpy.data.meshes.remove(me)


def objects(col):
    mats = {n: mk_mat(n) for n in MATS}
    objs = []
    tris = 0
    rows = []
    for (part, mat), b in sorted(GEO.items()):
        name = '%s_%s__%s' % (part, MATS[mat][4], MATS[mat][3])
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        me.materials.append(mats[mat])
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        rows.append((name, n))
    for name, n in rows:
        print('  %-34s %6d' % (name, n))
    hi = max(max(v.co.z for v in ob.data.vertices) for ob in objs)
    xs = [v.co.x for ob in objs for v in ob.data.vertices]
    ys = [v.co.y for ob in objs for v in ob.data.vertices]
    print('TRIS', tris, 'MESHES', len(objs), 'TOP', round(hi, 1), 'X', round(min(xs)), round(max(xs)),
          'Y', round(min(ys)), round(max(ys)), flush=True)
    return objs, mats


# ------------------------------------------------------------------------------------------------- render scene
HAZE = '#7C82A6'


def gnd(x, y):
    d = math.hypot(x, y)
    h = 7.0 * noise.noise(Vector((x * 0.004, y * 0.004, 0.5))) + 3.0 * noise.noise(Vector((x * 0.015, y * 0.015, 2)))
    h *= min(1.0, max(0.0, (d - 90) / 90))
    n = ground(x, y) * min(1.0, max(0.0, 1 - max(0.0, abs(x - 2) - 16) / 20)) if -95 < y < -44 else 0.0
    if y <= -95:
        n = 3.3 * max(0.0, 1 - (-95 - y) / 60)
    return max(h * (0.3 if y < 0 and abs(x) < 20 else 1.0), n) - 0.02


def scenery(sc):
    def obj(name, bmx, mat, smooth=False):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = smooth
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    g = bmesh.new()
    N = 130
    L = 1500
    xs = [-L + 2 * L * (i / N) for i in range(N + 1)]
    vv = [[g.verts.new((x, y, gnd(x, y))) for x in xs] for y in xs]
    for j in range(N):
        for i in range(N):
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('teren', g, kit.haze_material('teren', '#4A6A3A', 1.0, dist=1400.0, haze=HAZE), smooth=True)
    # the main road before the north side
    g = bmesh.new()
    prev = None
    for k in range(60):
        x = -590 + k * 20
        w = 6 + 0.6 * math.sin(k * 1.3)
        q = (g.verts.new((x, -96 - w, gnd(x, -96 - w) + 0.15)), g.verts.new((x, -96 + w, gnd(x, -96 + w) + 0.15)))
        if prev:
            g.faces.new((prev[0], prev[1], q[1], q[0]))
        prev = q
    obj('droga', g, kit.haze_material('droga', '#6B5A45', 1.0, dist=1400.0, haze=HAZE))
    r = random.Random(5)
    # pine forest round the clearing
    pm = [kit.haze_material('sosna%d' % k, c, 1.0, dist=900.0, haze=HAZE)
          for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    tm = kit.haze_material('pien_s', '#3A2B20', 1.0, dist=900.0, haze=HAZE)
    pines = [bmesh.new() for _ in range(3)]
    trunks = bmesh.new()
    placed = 0
    tries = 0
    while placed < 1300 and tries < 20000:
        tries += 1
        x, y = r.uniform(-1200, 1200), r.uniform(-1200, 1200)
        d = math.hypot(x, y)
        if d < 108 + r.uniform(0, 30):
            continue
        if y > 0 and abs(x - 6) < 26 + r.uniform(0, 8) and d < 230:   # the way in from the south, the cameras' views
            continue
        if abs(y + 96) < 18 or (y < -90 and abs(x) < 60 and d < 190):
            continue
        if x > 20 and y > 20 and d < 210:
            continue
        if noise.noise(Vector((x * 0.01, y * 0.01, 7))) < -0.35:
            continue
        h = r.uniform(30, 50) * (0.85 if d > 600 else 1.0)
        z = gnd(x, y)
        b = pines[placed % 3]
        for tier in range(4):
            f = tier / 4
            bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.27 * (1 - f * 0.6), radius2=0,
                                  depth=h * 0.4, matrix=Matrix.Translation((x, y, z + h * 0.2 + h * f * 0.6 + h * 0.2)))
        bmesh.ops.create_cone(trunks, cap_ends=False, segments=5, radius1=h * 0.03, radius2=h * 0.02, depth=h * 0.3,
                              matrix=Matrix.Translation((x, y, z + h * 0.15)))
        placed += 1
    for k in range(3):
        obj('sosny%d' % k, pines[k], pm[k])
    obj('pnie', trunks, tm)
    # distant mountains closing the horizon
    rock_m = kit.haze_material('gory', '#4E545B', 0.95, dist=2600.0, haze=HAZE)
    snow_m = kit.haze_material('snieg', '#DCE5F0', 0.8, dist=4000.0, haze=HAZE)
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-1300, 2300, 380, 420), (-300, 2700, 470, 460), (900, 2500, 400, 420), (2000, 1900, 360, 400),
                          (-2300, 1600, 330, 400), (2500, -300, 280, 360), (-2500, -600, 300, 380), (1700, 2900, 520, 500)):
        rq = random.Random(int(x))
        m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rq.uniform(0, 1), 4, 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h,
                                    matrix=m @ Matrix.Translation((0, 0, h / 2)))
        for v in res['verts']:
            if v.co.z > 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.36
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ Matrix.Translation((0, 0, h * (1 - f) + h * f / 2 + 0.5)))
    obj('gory', pk, rock_m)
    obj('snieg', sn, snow_m)


def human(col, x, y, z, rot):
    """The red player, 5 studs tall (a scale for the renders only)."""
    b = bmesh.new()
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
    for (cx, cz, sx, sz) in ((-0.42, 1.0, 0.74, 2.0), (0.42, 1.0, 0.74, 2.0), (0, 2.95, 1.6, 1.95), (-1.12, 2.6, 0.55, 2.5), (1.12, 2.6, 0.55, 2.5), (0, 4.45, 1.0, 1.05)):
        bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Translation((cx, 0, cz)) @ Matrix.Diagonal((sx, 1, sz, 1)))
    me = bpy.data.meshes.new('gracz')
    b.to_mesh(me)
    b.free()
    me.materials.append(kit.make_material('gracz', '#C22A22', 0.6, 0, 0))
    o = bpy.data.objects.new('gracz_5st', me)
    col.objects.link(o)


def point(sc, name, loc, energy, color, size=1.0):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    sc.collection.objects.link(lo)


def render(sc, col, mats):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.6
    scenery(sc)
    for (x, y, z, r_) in ((4.5, 74.0, 0.3, 0.1), (7.8, -1.5, 0.8, 0.6), (5.5, -57.0, 0.4, 0.3), (-9.5, 24.5, GAL_Z, 0.4)):
        human(sc.collection, x, y, z, r_)
    # low warm sun from the south-west, cool sky fill from the north-east
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 2.6
    sun_d.angle = math.radians(1.0)
    sun_d.color = (1.0, 0.6, 0.4)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(24), math.radians(118)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.9
    fill_d.color = (0.55, 0.65, 1.0)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(40), 0, math.radians(-30))
    warm = (1.0, 0.6, 0.3)
    cold = (0.45, 1.0, 0.9)
    for p in LANTERNS:
        point(sc, 'lantern', p + Vector((0, 0, -0.3)), 900, warm, 0.6)
    point(sc, 'hollow', axis(0) + Vector((0, -12, 9)), 3500, warm, 3.0)
    point(sc, 'hollow2', axis(0) + Vector((9, -9, 4)), 1200, warm, 2.0)
    point(sc, 'serce', HEART + Vector((0, 6.5, -3)), 5000, cold, 3.0)
    point(sc, 'serce2', HEART + Vector((0, -7, -2)), 3500, cold, 3.0)
    point(sc, 'prog', Vector((0, 30, 9)), 5000, cold, 3.0)
    point(sc, 'drzwi', Vector((-24, 41, 6)), 1500, warm, 1.0)
    for p, e in COLD_LIGHTS:
        point(sc, 'chlod', p, e, cold, 2.0)
    for p in RUNE_LIGHTS:
        point(sc, 'rune', p, 500, (0.5, 0.85, 1.0), 1.5)
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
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
    cr.elements[0].position, cr.elements[0].color = stops[0][0], kit.hexlin(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], kit.hexlin(stops[-1][1])
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = kit.hexlin(hx)
    bg.inputs['Strength'].default_value = 1.1
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((11.0, 106.0, 7.6), (-0.5, 0.0, 22.0), 20),        # the way in from the south, through the gate of saplings
        2: ((-3.0, -15.0, 6.4), (1.5, 9.0, 11.0), 15),         # inside, at the heart
        3: ((-9.0, -88.0, 9.5), (1.0, 0.0, 20.0), 19),         # the north door, from the road
        4: ((48.0, 112.0, 56.0), (-6.0, 14.0, 15.0), 22),       # from above, the south and the west side
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 8000
        cam_d.clip_start = 0.3
        kit.look_at(cam, tgt)
        sc.render.filepath = '%s_%d.png' % (OUT, k)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's', flush=True)


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    sc = bpy.context.scene
    col = bpy.data.collections.new('SercePuszczy')
    sc.collection.children.link(col)
    settle()
    if '--parts' in argv:
        for k, b in sorted(GEO.items(), key=lambda kv: -len(kv[1].faces))[:45]:
            print('  PART', k, len(b.faces))
    merge_parts()
    objs, mats = objects(col)
    if '--glb' in argv:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=OUT + '.glb', export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', OUT + '.glb', flush=True)
    print('BUILD', round(time.time() - t0, 1), 's', flush=True)
    if RENDER:
        render(sc, col, mats)


main()
