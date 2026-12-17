"""swiat.serce-puszczy v2: Serce Puszczy, the landmark of Mroczny Bor (Duskwood, lvl 20-45).

A colossal ancient oak-like tree. A massive buttressed trunk with deep, spiralling bark ridges (lighter ridge tops,
dark grooves, moss on the damp side) opens on the south into a tall pointed doorway framed by a carved wooden arch;
the hollow inside is lit warm by the forest folk. A plank shrine deck with lantern posts sits in front of the door,
a wooden stair winds up the trunk to a gallery over the doorway (lit round window, lanterns). Five great roots arch
out of the flare (walkable). Six twisted limbs carry a broad, lumpy crown built from ~45 overlapping leaf clumps
(sunlit tops, dark undersides). Cold accents are deliberate and few: three clusters of glowing shelf fungus and
three standing rune stones with invented carved marks (no real letters or religious symbols). Moss and hanging vines.

1 stud = 1 Blender unit, Z up here, GLB is Y up. One mesh per (part, colour): `<Part>_<Colour>__<RobloxMaterial>`.
Parts with suffix `_K` collide (trunk, roots, limbs, deck, stairs, gallery, stones); everything else CanCollide false.

/tmp/bpyenv/bin/python art/zespol/swiat/serce-puszczy/build.py [--no-render] [--glb] [--shots 1,2,3]
    [--samples 32] [--res 1280x800] [--out v02]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import kit  # noqa: E402  shared helpers: make_material, haze_material, look_at, hexlin

argv = sys.argv
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3]
SAMPLES = 32
RES = (1280, 800)
OUTN = 'v02'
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
    'kora': ('#5C4A3D', 0.92, 0, 'Wood', 'Kora'),            # bark ridge tops (warm grey-brown)
    'bruzda': ('#342820', 0.97, 0, 'Wood', 'Bruzda'),        # deep bark grooves
    'wnetrze': ('#6B4A31', 0.9, 0, 'Wood', 'Wnetrze'),       # inside of the hollow (catches the warm light)
    'mech': ('#4E6A37', 1.0, 0, 'Grass', 'Mech'),
    'liscie_a': ('#3E6A36', 0.95, 0, 'LeafyGrass', 'A'),
    'liscie_b': ('#4D7638', 0.95, 0, 'LeafyGrass', 'B'),
    'liscie_c': ('#35603A', 0.95, 0, 'LeafyGrass', 'C'),
    'liscie_jasne': ('#6C9446', 0.95, 0, 'LeafyGrass', 'Jasne'),   # sunlit tops of the clumps
    'liscie_ciemne': ('#26432C', 0.97, 0, 'LeafyGrass', 'Ciemne'),  # undersides
    'pnacza': ('#3F5F31', 0.95, 0, 'Grass', 'Pnacza'),
    'deski': ('#7A5536', 0.88, 0, 'WoodPlanks', 'Deski'),
    'deski_b': ('#6A4A2F', 0.9, 0, 'WoodPlanks', 'DeskiB'),
    'belki': ('#3B2A1F', 0.9, 0, 'Wood', 'Belki'),
    'kamien': ('#7F7C76', 0.93, 0, 'Slate', 'Kamien'),
    'kamien_c': ('#5E5C58', 0.95, 0, 'Slate', 'KamienC'),
    'metal': ('#24232A', 0.55, 0, 'Metal', 'Metal'),
    'lina': ('#8C7650', 0.97, 0, 'Fabric', 'Lina'),
    'ziemia': ('#5F5242', 1.0, 0, 'Ground', 'Ziemia'),
    'grzyb': ('#7EF0DC', 0.6, 3.0, 'Neon', 'Grzyb'),       # cold fungus glow
    'grzyb_n': ('#C9D6C4', 0.8, 0, 'SmoothPlastic', 'GrzybNoga'),
    'runy': ('#7CD6FF', 0.5, 3.5, 'Neon', 'Runy'),         # carved glyph glow
    'ogien': ('#FFB35C', 0.6, 8.0, 'Neon', 'Ogien'),       # warm lantern / window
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
LOBES = 5
NRIDGE = 12                # bark ridges round the trunk (4 columns each)


def base_r(z):
    """Mean radius: wide buttressed flare at the ground, waist ~17, swelling where the limbs split off."""
    z = max(z, 0)
    return 15.5 + 21.0 * math.exp(-z / 9.5) + 4.0 * math.exp(-((z - 60) / 9.0) ** 2)


def lobe_amp(z):
    return 0.06 + 0.30 * math.exp(-max(z, 0) / 9.0)


def twist(z):
    return z * 0.02


def lean(z):
    return Vector((4.0 * math.sin(z / 22.0), 2.5 * math.sin(z / 30.0 + 1.0), 0))


def ridge(z, a):
    ph = NRIDGE * (a - twist(z)) + 0.9 * math.sin(z * 0.05 + a * 2)
    return math.cos(ph)


def outer_r(z, a):
    ph = LOBES * (a - 0.5 * twist(z) - DOOR_A) + math.pi        # lobe valley centred on the doorway
    lob = math.cos(ph)
    lob = math.copysign(abs(lob) ** 0.6, lob)
    n = noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, z * 0.05)))
    rd = ridge(z, a)
    rd = rd if rd > 0 else rd * 1.6                                # narrow grooves, broad ridges
    return base_r(z) * (1.0 + lobe_amp(z) * lob + 0.07 * n + 0.055 * rd)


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


def inner_r(z, a):
    rb = base_r(z) * (1.0 - lobe_amp(z)) - 4.0 - 1.8 * max(0, (z - 10) / 22)
    return max(rb, 4.0) * (1.0 + 0.05 * math.sin(a * 3 + z * 0.2))


def build_trunk():
    O, I = [], []
    angs = [2 * math.pi * i / NCOL + DOOR_A - math.pi / NCOL for i in range(NCOL)]
    for j, z in enumerate(ROWS):
        O.append([trunk_pt(z, a) for a in angs])
        I.append([trunk_pt(z, a, inner_r(z, a)) for a in angs] if j <= INNER_TOP else [])

    def hole(j, i):
        zc = (ROWS[j] + ROWS[j + 1]) / 2
        hw = door_half(zc)
        if hw < 0:
            return False
        ac = angs[i] + math.pi / NCOL
        da = abs(math.remainder(ac - DOOR_A, 2 * math.pi))
        r = base_r(zc) * (1 - lobe_amp(zc))
        return da * r < hw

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
            nrm = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
            zc = (ROWS[j] + ROWS[j + 1]) / 2
            ac = angs[i] + math.pi / NCOL
            ctr = sum(p, Vector()) / 4
            damp = noise.noise(ctr * 0.025) + 0.7 * (-0.4 * nrm.x + 0.8 * nrm.y)  # north side is damp, big patches
            rd = ridge(zc, ac)
            if nrm.z > 0.5 or (zc < 22 and damp > 0.45 - zc * 0.01) or (zc < 4 and damp > 0.0):
                mat = 'mech'
            elif rd < -0.25:
                mat = 'bruzda'
            else:
                mat = 'kora'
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
    bj = G('Pien_K', 'bruzda')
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
    # a step of floor reaching out through the doorway to the deck
    for i in range(NCOL):
        pass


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
            ring.append(pts[k] + (nrm * math.cos(a) + bi * math.sin(a)) * r * g)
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
            if fn.z > moss_up + 0.1 or (fn.z > moss_up - 0.2 and noise.noise(ctr * 0.15) > 0.3):
                mat = 'mech'
            elif fn.z < -0.45:
                mat = 'bruzda'
            else:
                mat = 'kora'
            G(part, mat).faces.new([V(mat, kk, ss) for kk, ss in ((k, s), (k, s2), (k + 1, s2), (k + 1, s))])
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
    roots = [
        (38, 21, 36, 19, 66, 7, True),
        (96, 22, 36, 20, 68, -6, True),
        (150, 21, 35, 19, 64, 6, True),
        (205, 20, 35, 18, 62, -7, True),
        (-128, 12, 31, 13, 52, 5, False),
    ]
    for k, (deg, zs, dn, pk, df, sw, big) in enumerate(roots):
        a = math.radians(deg) + RNG.uniform(-0.03, 0.03)
        d = Vector((math.cos(a), math.sin(a), 0))
        sd = Vector((-d.y, d.x, 0))
        r_at = base_r(zs) * 0.8
        P = [d * (r_at - 6) + Vector((0, 0, zs + 8)), d * (r_at + 4) + Vector((0, 0, zs - 2)),
             d * (dn - 3) + sd * sw * 0.2 + Vector((0, 0, 5.0)), d * (dn + 2) + sd * sw * 0.35 + Vector((0, 0, 2.5)),
             d * (dn + 9) + sd * sw * 0.6 + Vector((0, 0, pk * 0.85)),
             d * ((dn + df) / 2 + 4) + sd * sw + Vector((0, 0, pk)),
             d * (df - 7) + sd * sw * 1.1 + Vector((0, 0, pk * 0.5)), d * df + sd * sw * 1.2 + Vector((0, 0, -4))]
        r0, r1 = (11.0, 3.0) if big else (7.5, 2.4)
        fr = tube('Korzen_%d_K' % (k + 1), P, lambda u, r0=r0, r1=r1, k=k: r1 + (r0 - r1) * (1 - u) ** 1.4 +
                  0.5 * math.sin(u * 9 + k), seg=10 if big else 8, n=22 if big else 16, seed=k, cap=False, gnarl=0.2)
        clear = max(p.z - r for (p, _, _, _, r) in fr[int(len(fr) * 0.45):])
        print('  root %d clearance %.1f' % (k + 1, clear))
        ROOT_FRAMES.append(fr)
    # small side roots diving into the ground from the flare
    for k, deg in enumerate((10, 66, 124, 178, 232, -155, 70, 140)):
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
            f2 = tube('Konary_K', Ps, lambda u: 1.2 + 2.6 * (1 - u), seg=6, n=6, seed=200 + k * 2 + m, gnarl=0.2,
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


def clump(c, r, sc=(1, 1, 0.8), sub=2, seed=0, base='liscie_a'):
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
        b = G('Korona', mat)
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
        C(L + up * RL * 0.55, 13.5, 3, 0.78, base)                       # crown of the mass
        C(L + d * RL * 0.62 + up * RL * 0.05, 12.0, 2, 0.8, base)         # outer bulge
        C(L + sd * RL * 0.68 - up * 1.5, 11.0, 2, 0.8)                    # sides
        C(L - sd * RL * 0.68 - up * 1.5, 11.0, 2, 0.8)
        C(L - d * RL * 0.55 + up * RL * 0.35, 12.5, 2, 0.8, base)         # towards the centre
        C(L + d * RL * 0.15 - up * RL * 0.4, 9.5, 2, 0.75)                # hanging under
    top = axis(64) + up * 40
    for k in range(3):
        a = k * 2.094 + 0.5
        C(top + Vector((math.cos(a) * 12, math.sin(a) * 12, 0)), 14.0, 3, 0.78)
    C(top + up * 6, 13.0, 3, 0.75, 'liscie_b')
    C(axis(64) + Vector((2, -24, 32)), 13.0, 3, 0.8, 'liscie_a')      # fills the notch over the door side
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


def build_fungus():
    r = random.Random(23)
    # three deliberate clusters of stacked shelves on the trunk: left of the door, high on the east, north-west
    for (deg, z0, cnt, w0) in ((-122, 6, 6, 3.4), (-20, 36, 5, 3.0), (160, 14, 5, 3.2)):
        a0 = math.radians(deg)
        for m in range(cnt):
            zz = z0 + m * r.uniform(2.0, 2.8)
            aa = a0 + r.uniform(-0.07, 0.07) + (m % 2) * 0.09
            p = trunk_pt(zz, aa)
            n = (p - axis(zz)).normalized()
            bracket(frame_at(p - n * 0.6, n), w0 * (1.0 - 0.1 * m) * r.uniform(0.85, 1.1))
        p = trunk_pt(z0 + cnt, a0)
        FUNGUS_LIGHTS.append(p + (p - axis(z0 + cnt)).normalized() * 5)
    # small cluster on the first great root, near the walkway under the arch
    fr = ROOT_FRAMES[0]
    p, t, nrm, bi, rad = fr[8]
    side = -bi if bi.z < 0.3 else bi
    side = Vector((side.x, side.y, 0.1)).normalized()
    for m in range(3):
        q = p + t * m * 1.6 + side * rad * 0.9
        bracket(frame_at(q, side), 1.8 - m * 0.3)
    FUNGUS_LIGHTS.append(p + side * (rad + 4))


def rune_bar(p0, p1, w, n):
    b = G('Kamienie_Runy', 'runy')
    d = p1 - p0
    L = d.length
    x = d / L
    y = n.cross(x).normalized()
    z = x.cross(y)
    c = (p0 + p1) / 2
    M = Matrix(((x.x, y.x, z.x, c.x), (x.y, y.y, z.y, c.y), (x.z, y.z, z.z, c.z), (0, 0, 0, 1)))
    bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Diagonal((L + w, w, 0.3, 1)))


RUNE_LIGHTS = []


def standing_stone(x, y, h, w, face_to, seed, glyph):
    """Tall rough menhir, mossy top, an invented glyph carved on the side facing `face_to` (glowing)."""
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
            a = 2 * math.pi * k / 6 + 0.26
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
    # glyph on the front face (local -Y side faces `face_to`... front = local +Y after rot), slightly proud
    fn = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
    fn = -fn if fn.dot(d) < 0 else fn
    up = Vector((0, 0, 1))
    side = up.cross(fn).normalized()
    base = Vector((x, y, 0)) + fn * (w * 0.62 * 0.98)

    def P(u, v):   # u across (-1..1), v up (studs)
        s = 1.0 - 0.25 * v / h
        return base + side * u * w * 0.55 + up * v + fn * (0.06 - 0.12 * v / h) - fn * (1 - s) * w * 0.2

    g0 = h * 0.2
    g1 = h * 0.75
    rune_bar(P(0, g0), P(0, g1), 0.36, fn)                         # stem
    if glyph == 0:      # branching like a tree: three paired ticks rising
        for t_ in (0.3, 0.55, 0.8):
            v = g0 + (g1 - g0) * t_
            rune_bar(P(0, v), P(-0.7, v + 1.1), 0.3, fn)
            rune_bar(P(0, v), P(0.7, v + 1.1), 0.3, fn)
    elif glyph == 1:    # stacked chevrons on the stem, wave bar at the foot
        for t_ in (0.35, 0.62, 0.88):
            v = g0 + (g1 - g0) * t_
            rune_bar(P(-0.7, v - 0.9), P(0, v), 0.3, fn)
            rune_bar(P(0, v), P(0.7, v - 0.9), 0.3, fn)
        rune_bar(P(-0.8, g0 - 0.2), P(-0.3, g0 + 0.3), 0.28, fn)
        rune_bar(P(-0.3, g0 + 0.3), P(0.3, g0 - 0.2), 0.28, fn)
        rune_bar(P(0.3, g0 - 0.2), P(0.8, g0 + 0.3), 0.28, fn)
    else:               # crossed stem with a diamond
        v = g0 + (g1 - g0) * 0.6
        dm = [P(0, v + 1.1), P(0.65, v), P(0, v - 1.1), P(-0.65, v)]
        for i in range(4):
            rune_bar(dm[i], dm[(i + 1) % 4], 0.3, fn)
        rune_bar(P(-0.8, g0 + 0.6), P(0.8, g0 + 0.6), 0.3, fn)
    RUNE_LIGHTS.append(base + fn * 3 + up * (h * 0.5))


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
    # tall lantern posts at the deck front corners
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
    lantern(c0 + Vector((0, 1.0, 13.0)), 1.1)
    box('Latarnie', 'metal', Matrix.Translation(c0 + Vector((0, 1.0, 21.0))), (0.15, 0.15, 13.0))
    box('Wnetrze_K', 'deski', Matrix.Translation(c0 + Vector((-4, 5, 1.6))), (5.0, 1.6, 0.4))
    for dx in (-2, 2):
        box('Wnetrze_K', 'belki', Matrix.Translation(c0 + Vector((-4 + dx, 5, 1.2))), (0.4, 1.2, 0.8))


def build_stairs_gallery():
    """Wooden stair hugging the trunk from the east root (z 1) round the south-east to a gallery over the door."""
    P = 'Schody_K'
    a0, a1 = math.radians(22), math.radians(-58)
    z0, z1 = 1.5, 27.0
    nst = 18

    def rad_at(z, a):
        return max(outer_r(z, a + da) for da in (-0.08, -0.04, 0, 0.04, 0.08)) + 0.4

    prev_o = prev_i = None
    for k in range(nst + 1):
        u = k / nst
        a = a0 + (a1 - a0) * u
        z = z0 + (z1 - z0) * u
        r_in = rad_at(z, a) - 1.0
        dirv = Vector((math.cos(a), math.sin(a), 0))
        tang = Vector((math.sin(a), -math.cos(a), 0))     # direction of travel (clockwise seen from above)
        c = axis(z) + dirv * (r_in + 2.4)
        M = Matrix(((tang.x, dirv.x, 0, c.x), (tang.y, dirv.y, 0, c.y), (0, 0, 1, c.z), (0, 0, 0, 1)))
        box(P, 'deski' if k % 2 else 'deski_b', M, (1.9, 5.0, 0.45))
        po = axis(z) + dirv * (r_in + 5.0) + Vector((0, 0, -0.5))
        if prev_o is not None:
            beam(P, 'belki', prev_o, po, 0.6, 0.9)             # outer stringer
        prev_o = po
        if k % 3 == 0:                                         # rail posts and brackets into the trunk
            box(P, 'belki', Matrix.Translation(po + Vector((0, 0, 2.2))), (0.45, 0.45, 4.2))
            if k > 0:
                beam(P, 'belki', axis(z - 4) + dirv * (r_in + 0.2), po + Vector((0, 0, -0.3)), 0.45)
            if prev_i is not None:
                beam(P, 'lina', prev_i, po + Vector((0, 0, 4.0)), 0.22)
            prev_i = po + Vector((0, 0, 4.0))
    # gallery: arc of planks at z1 from a1 to the far side of the door
    g0, g1 = a1 - 0.02, math.radians(-118)
    ng = 9
    zg = z1 + 0.6
    outer = []
    for k in range(ng):
        u0, u1 = k / ng, (k + 1) / ng
        am = g0 + (g1 - g0) * (u0 + u1) / 2
        r_in = rad_at(zg, am) - 1.5
        dirv = Vector((math.cos(am), math.sin(am), 0))
        tang = Vector((-math.sin(am), math.cos(am), 0))
        seglen = abs(g1 - g0) / ng * (r_in + 4)
        c = axis(zg) + dirv * (r_in + 3.6)
        M = Matrix(((tang.x, dirv.x, 0, c.x), (tang.y, dirv.y, 0, c.y), (0, 0, 1, c.z), (0, 0, 0, 1)))
        box('Galeria_K', 'deski' if k % 2 else 'deski_b', M, (seglen + 0.3, 7.0, 0.5))
        po = axis(zg) + dirv * (r_in + 7.0)
        outer.append(po)
        box('Galeria_K', 'belki', Matrix.Translation(po + Vector((0, 0, 1.8))), (0.5, 0.5, 3.6))
        beam('Galeria_K', 'belki', axis(zg - 6) + dirv * (rad_at(zg - 6, am) - 0.6), po + Vector((0, 0, -0.4)), 0.55)
        beam('Galeria_K', 'belki', c - dirv * 3.4 + Vector((0, 0, -0.6)), po + Vector((0, 0, -0.6)), 0.6, 0.8)
    am = g1
    dirv = Vector((math.cos(am), math.sin(am), 0))
    outer.append(axis(zg) + dirv * (rad_at(zg, am) - 1.5 + 7.0))
    box('Galeria_K', 'belki', Matrix.Translation(outer[-1] + Vector((0, 0, 1.8))), (0.5, 0.5, 3.6))
    for k in range(len(outer) - 1):
        beam('Galeria_K', 'belki', outer[k] + Vector((0, 0, 3.4)), outer[k + 1] + Vector((0, 0, 3.4)), 0.4)
        beam('Galeria_K', 'lina', outer[k] + Vector((0, 0, 1.8)), outer[k + 1] + Vector((0, 0, 1.8)), 0.2)
    # lanterns hanging under the gallery ends
    for idx, a in ((1, g0 - 0.1), (len(outer) - 2, g1 + 0.1)):
        p = outer[idx] + Vector((0, 0, 3.4))
        box('Latarnie', 'metal', Matrix.Translation(p + Vector((0, 0, 1.0))), (0.14, 0.14, 2.0))
        lantern(p + Vector((0, 0, 3.4)) if False else p + Vector((0, 0, 4.6)), 0.8)
    # lit round window above the gallery and a small one higher up
    for (deg, z, rw) in ((-78, 36.0, 2.6), (-104, 49.0, 1.6), (-40, 44.0, 1.4)):
        a = math.radians(deg)
        p = trunk_pt(z, a, rad_at(z, a) - 0.6)
        n = (p - axis(z)).normalized()
        M = frame_at(p, n)
        segs = 8
        ring = [M @ Vector((math.cos(2 * math.pi * i / segs) * rw, math.sin(2 * math.pi * i / segs) * rw, 0.3))
                for i in range(segs)]
        for i in range(segs):
            beam('Rama_K', 'belki', ring[i], ring[(i + 1) % segs], 0.55, 0.7)
        bmesh.ops.create_cone(G('Okna', 'ogien'), cap_ends=True, segments=8, radius1=rw * 0.92, radius2=rw * 0.92,
                              depth=0.6, matrix=M @ Matrix.Rotation(math.pi / 8, 4, 'Z'))
        beam('Rama_K', 'belki', M @ Vector((-rw, 0, 0.35)), M @ Vector((rw, 0, 0.35)), 0.3)
        beam('Rama_K', 'belki', M @ Vector((0, -rw, 0.35)), M @ Vector((0, rw, 0.35)), 0.3)
        LANTERNS.append(p + n * 2.5)


def build_vines():
    r = random.Random(31)
    b = G('Pnacza', 'pnacza')
    anchors = []
    for fr in LIMB_FRAMES[:]:
        for k in r.sample(range(2, len(fr) - 1), 1):
            p, t, nrm, bi, rad = fr[k]
            anchors.append((p - Vector((0, 0, rad * 0.8)), r.uniform(7, 20)))
    for fr in ROOT_FRAMES[:4]:          # short ones under the root arches
        for k in (9, 12):
            p, t, nrm, bi, rad = fr[k]
            anchors.append((p - Vector((0, 0, rad * 0.85)), r.uniform(2.5, 5.0)))
    for k, (a0, L) in enumerate(anchors):
        n = 5 if L > 6 else 3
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
    standing_stone(-30.0, -42.0, 7.0, 2.2, (0, -30, 0), 3, 2)
    # a few boulders at the stone feet
    for (x, y, s, sd) in ((-14, -56, 1.6, 4), (13.5, -61.5, 1.3, 5), (-32, -39, 1.4, 6), (24, -40, 2.0, 7)):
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
    build_fungus()
    build_stones()
    build_shrine()
    build_stairs_gallery()
    build_vines()
    print('BUILD GEO %.1fs' % (time.time() - t), flush=True)


# ------------------------------------------------------------------------------------------------- scene objects
def mk_mat(name):
    hx, ro, em, rbx, _ = MATS[name]
    return kit.make_material('sp_' + name, hx, ro, 0.6 if name == 'metal' else 0.0, em)


def objects(col):
    mats = {n: mk_mat(n) for n in MATS}
    objs = []
    tris = 0
    rows = []
    for (part, mat), b in sorted(GEO.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        if part not in ('Wnetrze',):
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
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
    if abs(x + 0.06 * y) < 14 and y < 0:  # trade road from the south
        h *= 0.3
    return h - 0.3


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
    # dirt road up to the deck steps
    g = bmesh.new()
    prev = None
    for k in range(70):
        y = -36 - k * 10
        x = -0.06 * y
        w = 5.5 + 0.6 * math.sin(k * 1.3)
        q = (g.verts.new((x - w, y, gnd(x - w, y) + 0.12)), g.verts.new((x + w, y, gnd(x + w, y) + 0.12)))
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
        if y < 0 and abs(x + 0.06 * y) < 22 + r.uniform(0, 8):
            continue
        if -300 < y < -140 and -130 < x < 50:    # keep the wide camera's view open
            continue
        if x > 30 and y < -40 and d < 260:         # and the 3/4 camera's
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
    """5-stud stylised adventurer silhouette (scale reference only, render only)."""
    b = bmesh.new()
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
    for (cx, cy, cz, sx, sy, sz) in ((-0.32, 0, 1.05, 0.42, 0.45, 2.1), (0.32, 0, 1.05, 0.42, 0.45, 2.1),
                                     (0, 0, 2.85, 1.25, 0.62, 1.7), (-0.82, 0, 2.7, 0.34, 0.36, 1.6),
                                     (0.82, 0, 2.7, 0.34, 0.36, 1.6)):
        bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.48, matrix=M @ Matrix.Translation((0, 0, 4.25)))
    bmesh.ops.create_cone(b, cap_ends=True, segments=8, radius1=0.95, radius2=0.55, depth=2.6,
                          matrix=M @ Matrix.Translation((0, 0.22, 2.4)))  # cloak
    me = bpy.data.meshes.new('czlowiek')
    b.to_mesh(me)
    b.free()
    me.materials.append(kit.make_material('czlowiek', '#4A4F60', 0.8, 0, 0))
    o = bpy.data.objects.new('czlowiek_5studs', me)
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
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.35
    scenery(sc)
    human(sc.collection, 1.5, -45.0, gnd(1.5, -45) + 0.1, math.radians(200))
    # low warm sun from the south-west, cool sky fill from the north-east
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 2.6
    sun_d.angle = math.radians(1.0)
    sun_d.color = (1.0, 0.6, 0.4)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(17), math.radians(-128)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.9
    fill_d.color = (0.55, 0.65, 1.0)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(40), 0, math.radians(140))
    warm = (1.0, 0.6, 0.3)
    cold = (0.45, 1.0, 0.9)
    for p in LANTERNS:
        point(sc, 'lantern', p + Vector((0, 0, -0.3)), 900, warm, 0.6)
    point(sc, 'hollow', axis(0) + Vector((0, 0, 9)), 30000, warm, 3.0)
    point(sc, 'hollow2', axis(0) + Vector((0, -8, 4)), 8000, warm, 2.0)
    for p in FUNGUS_LIGHTS:
        point(sc, 'fung', p, 1600, cold, 3.0)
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
        1: ((-60.0, -245.0, 8.0), (0.0, 0.0, 64.0), 26),       # from the road, at distance
        2: ((150.0, -185.0, 108.0), (0.0, -4.0, 60.0), 27),     # 3/4 from above (game camera ~35 deg)
        3: ((-3.0, -82.0, 5.4), (0.0, -24.0, 17.0), 22),      # player eyes on the path, 5-stud figure ahead
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        if k == 3:
            cam.location.z = gnd(loc[0], loc[1]) + 5.4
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
