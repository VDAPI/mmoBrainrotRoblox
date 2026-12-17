"""swiat.serce-puszczy v1: Serce Puszczy, the landmark of Mroczny Bor (Duskwood, lvl 20-45).

A colossal ancient hollow tree. The trunk flares into buttress lobes, a tall tear-shaped doorway on the south side
opens into a hollow chamber lit by cold fungus; six great roots arch out of the flare (walkable, >= 10 studs clear),
one "gate root" spans the trade road on the south; the crown is a broad flat umbrella of chunky leaf masses held
by four gnarled limbs with bare dead spurs poking above it. Cold-glowing bracket fungus spirals up the bark, pale
glowing seed pods hang on vines under the crown, invented glyphs (rings, chevrons, waves - no real symbols) glow
on the gate root and around the doorway; two warm lanterns of the forest folk hang by the door (style C contrast).

1 stud = 1 Blender unit, Z up here, GLB is Y up. One mesh per (part, Roblox material): `<Part>__<Material>`.
Parts with suffix `_K` are meant to collide (trunk, roots, limbs); everything else CanCollide = false.

/tmp/bpyenv/bin/python art/zespol/swiat/serce-puszczy/build.py [--no-render] [--glb] [--shots 1,2,3]
    [--samples 24] [--res 1280x800] [--out v01]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import kit  # noqa: E402  shared helpers: make_material, haze_material, look_at, hexlin

argv = sys.argv
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3]
SAMPLES = 24
RES = (1280, 800)
OUTN = 'v01'
if '--shots' in argv:
    SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')]
if '--samples' in argv:
    SAMPLES = int(argv[argv.index('--samples') + 1])
if '--res' in argv:
    RES = tuple(int(v) for v in argv[argv.index('--res') + 1].split('x'))
if '--out' in argv:
    OUTN = argv[argv.index('--out') + 1]
OUT = os.path.join(HERE, OUTN)

# name: (hex sRGB, roughness, emission, Roblox material)
MATS = {
    'kora': ('#3D3129', 0.92, 0, 'Wood'),           # cool dark bark
    'kora_ciemna': ('#30261F', 0.97, 0, 'Wood'),    # inside of the hollow
    'mech': ('#3E5A36', 1.0, 0, 'Grass'),
    'liscie': ('#264A40', 0.95, 0, 'LeafyGrass'),   # deep teal-green, darker than the pines around
    'liscie_b': ('#3A6352', 0.95, 0, 'LeafyGrass'),
    'pnacza': ('#2C4630', 0.95, 0, 'Grass'),
    'grzyb': ('#5FE0CC', 0.6, 2.2, 'Neon'),         # cold fungus glow
    'runy': ('#62C6F2', 0.5, 2.6, 'Neon'),          # glyph glow
    'metal': ('#1E1E22', 0.55, 0, 'Metal'),
    'ogien': ('#FFB35C', 0.6, 7.0, 'Neon'),         # warm lantern
    'ziemia': ('#3F5A48', 1.0, 0.25, 'Ground'),  # faintly glowing moss floor
}

GEO = {}  # (part, mat) -> bmesh


def G(part, mat):
    k = (part, mat)
    if k not in GEO:
        GEO[k] = bmesh.new()
    return GEO[k]


RNG = random.Random(7)

# ------------------------------------------------------------------------------------------------ trunk shape
DOOR_A = -math.pi / 2      # doorway faces south (-Y)
NCOL = 36
LOBES = 6


def base_r(z):
    """Mean radius: wide flare at the ground, narrowing to the waist, slight swell under the crown."""
    return 17.0 + 18.0 * math.exp(-max(z, 0) / 10.0) + 2.5 * math.exp(-((z - 58) / 8.0) ** 2)


def lobe_amp(z):
    return 0.08 + 0.24 * math.exp(-max(z, 0) / 10.0)


def twist(z):
    return z * 0.011


def lean(z):
    return Vector((2.5 * math.sin(z / 22.0), 1.2 * math.sin(z / 31.0 + 1.0), 0))


def outer_r(z, a):
    # lobe valley centred on the doorway (cos(LOBES*(a-DOOR)) = -1 at the door would be a peak; shift by pi/LOBES)
    ph = LOBES * (a - twist(z) - DOOR_A) + math.pi
    lob = math.cos(ph)
    lob = math.copysign(abs(lob) ** 0.7, lob)
    n = noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, z * 0.06)))
    ridge = 0.05 * math.sin(a * 13 + z * 0.09 + 0.6 * math.sin(z * 0.11))  # twisted bark flutes
    return base_r(z) * (1.0 + lobe_amp(z) * lob + 0.08 * n + ridge)


def trunk_pt(z, a, r=None):
    if r is None:
        r = outer_r(z, a)
    c = lean(z)
    return Vector((c.x + math.cos(a) * r, c.y + math.sin(a) * r, z))


ROWS = [-3.0, -0.8, 1.0, 3.0, 5.5, 8.5, 12.0, 15.5, 19.0, 22.5, 26.0, 30.0, 34.0, 38.5, 43.0, 48.0, 53.0, 58.0, 63.0, 67.0]
INNER_TOP = 12          # inner (hollow) rows 0..INNER_TOP (z <= 34)
DOOR_ROWS = 10          # doorway occupies rows 0..DOOR_ROWS-1 (faces), top near z = 19-22


def door_halfwidth(j):
    """Half width of the doorway in columns for face row j (tear shape: wide at the floor, pointed at the top)."""
    w = [2.6, 2.6, 2.3, 1.6, 1.6, 1.6, 1.6, 1.6, 0.9, 0.9]
    return w[j] if j < len(w) else -1


def build_trunk():
    bo = G('Pien_K', 'kora')
    bmoss = G('Pien_K', 'mech')
    bi = G('Wnetrze', 'kora_ciemna')
    O, I = [], []
    for j, z in enumerate(ROWS):
        rowo, rowi = [], []
        for i in range(NCOL):
            a = 2 * math.pi * i / NCOL + DOOR_A - math.pi / NCOL  # door centred between columns
            ro = outer_r(z, a)
            rowo.append(trunk_pt(z, a, ro))
            if j <= INNER_TOP:
                rb = base_r(z) * (1.0 - lobe_amp(z)) - 3.0 - 1.5 * max(0, (z - 10) / 24)
                rb = max(rb, 3.5) * (1.0 + 0.05 * math.sin(a * 3 + z * 0.2))
                rowi.append(trunk_pt(z, a, rb))
        O.append(rowo)
        I.append(rowi)

    def hole(j, i):
        hw = door_halfwidth(j)
        if hw < 0:
            return False
        # column centre angle relative to door: column i spans angles [i, i+1] * step from DOOR - step/2
        d = abs(((i + 0.5) - 0.5 + NCOL / 2) % NCOL - NCOL / 2)
        return d < hw

    vo = [[None] * NCOL for _ in ROWS]
    vi = [[None] * NCOL for _ in ROWS]

    def V(bmx, grid, store, j, i):
        if store[j][i] is None:
            store[j][i] = bmx.verts.new(grid[j][i])
        return store[j][i]

    # outer faces, moss on faces that face up or on the north-west (damp) side
    vo_m = [[None] * NCOL for _ in ROWS]
    for j in range(len(ROWS) - 1):
        for i in range(NCOL):
            if hole(j, i):
                continue
            i2 = (i + 1) % NCOL
            p = [O[j][i], O[j][i2], O[j + 1][i2], O[j + 1][i]]
            nrm = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
            ctr = sum(p, Vector()) / 4
            damp = noise.noise(ctr * 0.08) + 0.5 * (nrm.x * -0.5 + nrm.y * 0.7)
            mossy = nrm.z > 0.45 or (ROWS[j] < 40 and damp > 0.42) or (ROWS[j] < 2 and damp > 0.0)
            if mossy:
                vs = [V(bmoss, O, vo_m, jj, ii) for jj, ii in ((j, i), (j, i2), (j + 1, i2), (j + 1, i))]
                bmoss.faces.new(vs)
            else:
                vs = [V(bo, O, vo, jj, ii) for jj, ii in ((j, i), (j, i2), (j + 1, i2), (j + 1, i))]
                bo.faces.new(vs)
    # top cap (hidden by the limbs, but closes the mesh)
    top = [V(bo, O, vo, len(ROWS) - 1, i) for i in range(NCOL)]
    c = bo.verts.new(lean(ROWS[-1] + 3) + Vector((0, 0, ROWS[-1] + 3)))
    for i in range(NCOL):
        bo.faces.new((top[i], top[(i + 1) % NCOL], c))
    # inner surface (normals inward), closed by a dome
    vi_ = [[None] * NCOL for _ in ROWS]
    for j in range(INNER_TOP):
        for i in range(NCOL):
            if hole(j, i):
                continue
            i2 = (i + 1) % NCOL
            vs = [V(bi, I, vi_, jj, ii) for jj, ii in ((j, i), (j + 1, i), (j + 1, i2), (j, i2))]
            bi.faces.new(vs)
    ring = [V(bi, I, vi_, INNER_TOP, i) for i in range(NCOL)]
    zt = ROWS[INNER_TOP]
    mid = [bi.verts.new(lean(zt + 6) + Vector((math.cos(2 * math.pi * i / 12) * 3.2, math.sin(2 * math.pi * i / 12) * 3.2,
                                                zt + 6))) for i in range(12)]
    for i in range(NCOL):
        k = int(i * 12 / NCOL)
        k2 = int(((i + 1) % NCOL) * 12 / NCOL)
        if k == k2:
            bi.faces.new((ring[i], ring[(i + 1) % NCOL], mid[k]))
        else:
            bi.faces.new((ring[i], ring[(i + 1) % NCOL], mid[k2], mid[k]))
    cc = bi.verts.new(lean(zt + 9) + Vector((0, 0, zt + 9)))
    for k in range(12):
        bi.faces.new((mid[k], mid[(k + 1) % 12], cc))
    # door jambs: bridge outer and inner along the hole border (into the bark mesh)
    for j in range(DOOR_ROWS):
        for i in range(NCOL):
            if not hole(j, i):
                continue
            i2 = (i + 1) % NCOL
            il = (i - 1) % NCOL
            if not hole(j, il):   # left edge: column line i
                bo.faces.new([bo.verts.new(q) for q in (O[j][i], I[j][i], I[j + 1][i], O[j + 1][i])])
            if not hole(j, i2):   # right edge: column line i+1
                bo.faces.new([bo.verts.new(q) for q in (O[j][i2], O[j + 1][i2], I[j + 1][i2], I[j][i2])])
            if j + 1 >= DOOR_ROWS or not hole(j + 1, i):  # top edge: row line j+1
                bo.faces.new([bo.verts.new(q) for q in (O[j + 1][i], I[j + 1][i], I[j + 1][i2], O[j + 1][i2])])
    # floor of the hollow: earth disc with glowing moss
    bf = G('Wnetrze', 'ziemia')
    ring = [bf.verts.new(I[1][i] + Vector((0, 0, -I[1][i].z + 0.15))) for i in range(NCOL)]
    cf = bf.verts.new(lean(0) + Vector((0, 0, 0.2)))
    for i in range(NCOL):
        bf.faces.new((ring[(i + 1) % NCOL], ring[i], cf))
    return O, I


# ----------------------------------------------------------------------------------------------- tubes (roots, limbs)
def bez(P, t):
    n = len(P) - 1
    out = Vector()
    for k, p in enumerate(P):
        out += Vector(p) * (math.comb(n, k) * (1 - t) ** (n - k) * t ** k)
    return out


def tube(part, P, r0, r1, seg=8, n=18, mat='kora', moss='mech', moss_up=0.5, cap=True, gnarl=0.18, seed=0,
         rfun=None, close_start=False, spline=False):
    """Tapered gnarled tube along a Bezier. Faces facing up (normal.z > moss_up) become moss. Returns frames."""
    bb = G(part, mat)
    bmm = G(part, moss) if moss else None
    pts = crom(P, n) if spline else [bez(P, t / n) for t in range(n + 1)]
    tans = []
    for k in range(n + 1):
        a = pts[max(k - 1, 0)]
        b = pts[min(k + 1, n)]
        tans.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = (up - tans[0] * up.dot(tans[0])).normalized()
    frames = []
    rings = []
    for k in range(n + 1):
        t = tans[k]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        frames.append((pts[k], t, nrm, bi))
        u = k / n
        r = rfun(u) if rfun else r0 + (r1 - r0) * u
        ring = []
        for s in range(seg):
            a = 2 * math.pi * s / seg
            g = 1.0 + gnarl * noise.noise(Vector((math.cos(a) * 1.5 + seed, math.sin(a) * 1.5, u * 4.0 + seed * 3)))
            g += 0.07 * math.sin(s * 2 * math.pi * 3 / seg + u * 5 + seed) + 0.12 * max(0.0, noise.noise(Vector((u * 7, seed, 1.0))))
            ring.append(pts[k] + (nrm * math.cos(a) + bi * math.sin(a)) * r * g)
        rings.append(ring)
    vb = {}
    vm = {}

    def V(bmx, store, k, s):
        key = (k, s)
        if key not in store:
            store[key] = bmx.verts.new(rings[k][s])
        return store[key]

    for k in range(n):
        for s in range(seg):
            s2 = (s + 1) % seg
            q = [rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]]
            fn = (q[1] - q[0]).cross(q[3] - q[0])
            if fn.length < 1e-9:
                continue
            fn.normalize()
            if bmm is not None and fn.z > moss_up:
                bmm.faces.new([V(bmm, vm, kk, ss) for kk, ss in ((k, s), (k, s2), (k + 1, s2), (k + 1, s))])
            else:
                bb.faces.new([V(bb, vb, kk, ss) for kk, ss in ((k, s), (k, s2), (k + 1, s2), (k + 1, s))])
    if cap:
        tip = bb.verts.new(pts[n] + tans[n] * (r1 * 1.2))
        for s in range(seg):
            bb.faces.new((V(bb, vb, n, s), V(bb, vb, n, (s + 1) % seg), tip))
    if close_start:
        tip = bb.verts.new(pts[0] - tans[0] * (r0 * 0.5))
        for s in range(seg):
            bb.faces.new((V(bb, vb, 0, (s + 1) % seg), V(bb, vb, 0, s), tip))
    return frames


ROOT_FRAMES = []
GATE = {}


def build_roots():
    # (angle deg, start height, near knee distance, arch peak, far foot distance, sideways meander)
    roots = [
        (0, 20, 34, 18, 60, 6),
        (58, 22, 35, 19, 64, -7),
        (122, 19, 33, 17, 58, 5),
        (180, 21, 34, 18, 62, -6),
        (-125, 18, 33, 17, 56, 7),
        (30, 10, 30, 14, 48, 0),     # smaller arches between the great ones
        (150, 9, 29, 14, 47, 0),
        (-155, 10, 30, 14, 47, 0),
    ]
    for k, (deg, zs, dn, pk, df, sw) in enumerate(roots):
        a = math.radians(deg) + RNG.uniform(-0.04, 0.04)
        d = Vector((math.cos(a), math.sin(a), 0))
        sd = Vector((-d.y, d.x, 0))
        r_at = outer_r(zs, a) * 0.78
        big = pk > 15
        P = [d * (r_at - 6) + Vector((0, 0, zs + 8)), d * (r_at + 3) + Vector((0, 0, zs - 1)),
             d * (dn - 3) + sd * sw * 0.2 + Vector((0, 0, 5.5)), d * (dn + 2) + sd * sw * 0.35 + Vector((0, 0, 2.0)),
             d * (dn + 8) + sd * sw * 0.6 + Vector((0, 0, pk * 0.85)),
             d * ((dn + df) / 2 + 3) + sd * sw + Vector((0, 0, pk)),
             d * (df - 7) + sd * sw * 1.1 + Vector((0, 0, pk * 0.55)), d * df + sd * sw * 1.2 + Vector((0, 0, -4))]
        r0 = 11.0 if big else 7.0
        r1 = 3.2 if big else 2.2
        fr = tube('Korzen_%d_K' % (k + 1), P, r0, r1, seg=10 if big else 8, n=26 if big else 18, seed=k, cap=False,
                  gnarl=0.2, spline=True,
                  rfun=lambda u, r0=r0, r1=r1: r1 + (r0 - r1) * (1 - u) ** 1.4 + 0.5 * math.sin(u * 9 + k))
        clear = max(p.z - (r1 + (r0 - r1) * (1 - i / (len(fr) - 1)) ** 1.4 + 0.5) for i, (p, _, _, _) in enumerate(fr)
                    if i > len(fr) * 0.4)
        print('  root %d clearance %.1f' % (k + 1, clear))
        ROOT_FRAMES.append(fr)
        # small side roots diving into the ground from the flare
        for m in range(2 if big else 1):
            b = a + math.radians(RNG.choice((-1, 1)) * RNG.uniform(14, 24))
            if abs(math.remainder(b - DOOR_A, 2 * math.pi)) < math.radians(38):
                continue  # keep the doorway approach clear
            e = Vector((math.cos(b), math.sin(b), 0))
            zz = RNG.uniform(5, 9)
            rr = outer_r(zz, b) * 0.85
            L = RNG.uniform(12, 20)
            Ps = [e * rr + Vector((0, 0, zz)), e * (rr + L * 0.5) + Vector((0, 0, zz * 0.6)),
                  e * (rr + L) + Vector((0, 0, -2))]
            tube('Korzenie_male', Ps, 3.0, 1.0, seg=6, n=6, seed=k * 3 + m, cap=False, gnarl=0.25)
    # gate root: leaves the trunk on the south-east lobe, spans the trade road at y ~ -55 and dives in south-west
    a0 = math.radians(-60)
    s0 = trunk_pt(18, a0, outer_r(18, a0) * 0.7)
    P = [s0 + Vector((0, 0, 6)), s0 + Vector((7, -8, 4)), Vector((33, -38, 27)), Vector((19, -55, 33)),
         Vector((-6, -60, 32)), Vector((-29, -53, 22)), Vector((-41, -46, 6)), Vector((-45, -43, -5))]
    fr = tube('Korzen_Brama_K', P, 8.0, 3.2, seg=10, n=34, seed=42, cap=False, gnarl=0.16, spline=True,
              rfun=lambda u: 3.4 + 4.6 * (1 - u) ** 1.5 + 0.4 * math.sin(u * 11))
    GATE['frames'] = fr
    GATE['r'] = lambda u: 3.4 + 4.6 * (1 - u) ** 1.5 + 0.4 * math.sin(u * 11)
    ROOT_FRAMES.append(fr)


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


# ------------------------------------------------------------------------------------------------------- crown
LIMB_ENDS = []


def build_crown():
    limbs = [  # direction deg, reach, end height
        (20, 42, 96), (110, 36, 104), (200, 44, 94), (290, 38, 100)]
    for k, (deg, reach, zend) in enumerate(limbs):
        a = math.radians(deg)
        d = Vector((math.cos(a), math.sin(a), 0))
        st = lean(56) + Vector((0, 0, 56))
        P = [st - d * 2, st + d * 13 + Vector((0, 0, 13)), st + d * reach * 0.62 + Vector((0, 0, 21)),
             st + d * reach + Vector((0, 0, zend - 56))]
        fr = tube('Konary_K', P, 10.0, 3.4, seg=10, n=12, seed=100 + k, gnarl=0.2, moss_up=0.55)
        end = fr[-1][0]
        LIMB_ENDS.append((end, d))
        # two sub branches
        for m, side in enumerate((-1, 1)):
            b = a + side * math.radians(RNG.uniform(35, 55))
            e = Vector((math.cos(b), math.sin(b), 0))
            mid = fr[8][0]
            L = RNG.uniform(24, 32)
            Ps = [mid, mid + e * L * 0.5 + Vector((0, 0, 4)), mid + e * L + Vector((0, 0, RNG.uniform(-6, 2)))]
            f2 = tube('Konary_K', Ps, 4.0, 1.4, seg=7, n=8, seed=200 + k * 2 + m, gnarl=0.2, moss_up=0.55)
            LIMB_ENDS.append((f2[-1][0], e))
        # bare dead spur poking above the crown (silhouette)
        sp = fr[10][0]
        Ps = [sp, sp + d * 4 + Vector((0, 0, 14)), sp + d * 9 + Vector((RNG.uniform(-4, 4), RNG.uniform(-4, 4), 36))]
        tube('Konary_martwe', Ps, 2.2, 0.5, seg=6, n=8, seed=300 + k, gnarl=0.25, moss=None)


def blob(part, mat, c, r, sc=(1, 1, 0.62), sub=3, seed=0, jit=0.18):
    b = G(part, mat)
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=1.0)
    rr = random.Random(seed)
    out = []
    for v in tmp.verts:
        p = v.co.copy()
        n = noise.noise(p * 1.6 + Vector((seed, seed * 0.3, 0)))
        k = 1.0 + jit * n + rr.uniform(-0.04, 0.04)
        if p.z < -0.2:                 # flatten the underside: canopy masses sit on a shelf
            p.z = -0.2 + (p.z + 0.2) * 0.35
        out.append(Vector(c) + Vector((p.x * sc[0], p.y * sc[1], p.z * sc[2])) * r * k)
    bt = G(part, 'liscie_b')
    vs = [b.verts.new(q) for q in out]
    vt = {}
    for f in tmp.faces:
        q = [out[v.index] for v in f.verts]
        nz = (q[1] - q[0]).cross(q[2] - q[0]).normalized().z
        if nz > 0.62:
            fv = []
            for v in f.verts:
                if v.index not in vt:
                    vt[v.index] = bt.verts.new(out[v.index])
                fv.append(vt[v.index])
            bt.faces.new(fv)
        else:
            b.faces.new([vs[v.index] for v in f.verts])
    tmp.free()


def build_leaves():
    r = random.Random(11)
    n = 0
    # big masses at limb ends + a ring of masses forming the broad umbrella
    for (e, d) in LIMB_ENDS:
        blob('Korona', 'liscie', e + Vector((0, 0, 3)), r.uniform(15, 19), seed=n,
             sc=(1.0, 1.0, 0.55))
        n += 1
    for k in range(10):
        a = 2 * math.pi * k / 10 + r.uniform(-0.2, 0.2)
        d = r.uniform(32, 48)
        z = 103 + r.uniform(-6, 8) - d * 0.15
        blob('Korona', 'liscie', (math.cos(a) * d, math.sin(a) * d, z), r.uniform(13, 17),
             seed=50 + k, sc=(1.0, 1.0, 0.55), sub=2)
    for k in range(4):  # top masses
        a = 2 * math.pi * k / 4 + 0.4
        blob('Korona', 'liscie', (math.cos(a) * 13, math.sin(a) * 13, 113 + r.uniform(-2, 3)), r.uniform(14, 17),
             seed=80 + k, sc=(1.0, 1.0, 0.6))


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


def bracket(M, w, mat='grzyb', part='Grzyby'):
    """Shelf fungus: half ellipse jutting from the surface along +Z of frame M (local Y = up)."""
    b = G(part, mat)
    seg = 5
    top, bot = [], []
    for s in range(seg + 1):
        a = math.pi * s / seg
        x, d = math.cos(a) * w, math.sin(a) * w * 0.75
        top.append(b.verts.new(M @ Vector((x, 0.3 * w - 0.12 * w * math.sin(a), d))))
        bot.append(b.verts.new(M @ Vector((x * 0.9, -0.1 * w, d * 0.85))))
    ct = b.verts.new(M @ Vector((0, 0.2 * w, -0.3)))
    cb = b.verts.new(M @ Vector((0, -0.1 * w, -0.3)))
    for s in range(seg):
        b.faces.new((top[s + 1], top[s], ct))
        b.faces.new((bot[s], bot[s + 1], cb))
        b.faces.new((top[s], top[s + 1], bot[s + 1], bot[s]))


def build_fungus():
    r = random.Random(23)
    # clusters spiralling up the trunk
    for c in range(12):
        z = 7 + c * 4.2
        a = DOOR_A + 0.9 + c * 0.85
        for m in range(r.randint(2, 4)):
            zz = z + m * r.uniform(1.3, 2.0)
            aa = a + r.uniform(-0.09, 0.09) + m * 0.04
            p = trunk_pt(zz, aa)
            n = (p - (lean(zz) + Vector((0, 0, zz)))).normalized()
            bracket(frame_at(p - n * 0.5, n), r.uniform(1.6, 3.2) * (1.25 if c < 5 else 1.0) * (1.0 - 0.12 * m))
    # on the arch roots, close to the path
    for fr in ROOT_FRAMES:
        for k in r.sample(range(4, len(fr) - 3), 1):
            p, t, nrm, bi = fr[k]
            side = (nrm if r.random() < 0.5 else bi) * r.choice((-1, 1))
            if side.z < -0.3:
                side = -side
            side = (side + Vector((0, 0, -0.2))).normalized()
            for m in range(r.randint(1, 2)):
                q = p + t * m * 1.4 + side * 3.2
                bracket(frame_at(q, side), r.uniform(0.8, 1.6))
    # brackets on the inner wall of the hollow, opposite the door
    for k in range(8):
        zz = r.uniform(3, 20)
        aa = DOOR_A + math.pi + r.uniform(-1.4, 1.4)
        rb = base_r(zz) * (1.0 - lobe_amp(zz)) - 3.0 - 1.5 * max(0, (zz - 10) / 24)
        p = trunk_pt(zz, aa, max(rb, 3.5))
        n = ((lean(zz) + Vector((0, 0, zz))) - p).normalized()
        bracket(frame_at(p - n * 0.4, n), r.uniform(1.2, 2.2))
    # small glowing caps inside the hollow
    b = G('Grzyby', 'grzyb')
    for k in range(9):
        a = DOOR_A + math.pi + r.uniform(-1.6, 1.6)
        d = r.uniform(6, 13)
        x, y = lean(0).x + math.cos(a) * d, lean(0).y + math.sin(a) * d
        h = r.uniform(0.6, 1.8)
        bmesh.ops.create_cone(b, cap_ends=True, segments=6, radius1=0.25, radius2=0.25, depth=h,
                              matrix=Matrix.Translation((x, y, h / 2)))
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.7, radius2=0.1, depth=h * 0.5,
                              matrix=Matrix.Translation((x, y, h + h * 0.2)))


def rune_bar(p0, p1, w=0.32, h=0.3, normal=None):
    b = G('Runy', 'runy')
    d = p1 - p0
    L = d.length
    if L < 1e-4:
        return
    x = d / L
    n = normal if normal is not None else Vector((0, 0, 1))
    y = n.cross(x).normalized()
    z = x.cross(y)
    c = (p0 + p1) / 2
    M = Matrix(((x.x, y.x, z.x, c.x), (x.y, y.y, z.y, c.y), (x.z, y.z, z.z, c.z), (0, 0, 0, 1)))
    bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Diagonal((L + w, w, h, 1)))


def build_runes():
    """Invented script: a glowing groove with tick marks, rings and chevrons (no real-world letters or symbols)."""
    fr = GATE['frames']
    n = len(fr) - 1
    pts = []
    for idx in range(7, 30):
        p, t, nrm, bi = fr[idx]
        best = None
        for s_ in range(20):
            a = 2 * math.pi * s_ / 20
            v = nrm * math.cos(a) + bi * math.sin(a)
            sc = -v.y * 1.0 - v.z * 0.35
            if best is None or sc > best[0]:
                best = (sc, v)
        v = best[1]
        pts.append((p + v * GATE['r'](idx / n) * 0.97, v, t))
    r = random.Random(3)
    for k in range(len(pts) - 1):
        q0, v0, t0 = pts[k]
        q1, v1, _ = pts[k + 1]
        rune_bar(q0, q1, 0.3, 0.3, v0)             # the groove
        side = v0.cross(t0).normalized()
        if side.z < 0:
            side = -side
        kind = k % 5
        c = (q0 + q1) / 2
        if kind == 0:     # double tick
            rune_bar(c - t0 * 0.35, c - t0 * 0.35 + side * 1.4, 0.26, 0.3, v0)
            rune_bar(c + t0 * 0.35, c + t0 * 0.35 + side * 1.4, 0.26, 0.3, v0)
        elif kind == 1:   # chevron
            rune_bar(c - t0 * 0.6 + side * 0.4, c + side * 1.3, 0.26, 0.3, v0)
            rune_bar(c + side * 1.3, c + t0 * 0.6 + side * 0.4, 0.26, 0.3, v0)
        elif kind == 3:   # small ring of 5 bars hanging under the groove
            rc = c - side * 1.1
            ring = [rc + (t0 * math.cos(2 * math.pi * i / 5) + side * math.sin(2 * math.pi * i / 5)) * 0.55
                    for i in range(5)]
            for i in range(5):
                rune_bar(ring[i], ring[(i + 1) % 5], 0.22, 0.3, v0)
        elif kind == 4:   # long tick
            rune_bar(c, c + side * 2.0, 0.26, 0.3, v0)
    # tear-shaped glowing outline round the doorway (left and right halves), with ticks outward
    step = 2 * math.pi / NCOL

    def half(j):
        hw = door_halfwidth(j) if 0 <= j < DOOR_ROWS else -1
        return (math.ceil(hw) - 0.5) * step if hw > 0 else 0.0

    prof = [(max(half(j - 1), half(j)) + 0.07, ROWS[j]) for j in range(4, DOOR_ROWS + 1)]
    prof.append((0.0, ROWS[DOOR_ROWS] + 3.0))
    for sgn in (-1, 1):
        line = []
        for (da, z) in prof:
            a = DOOR_A + sgn * da
            line.append((trunk_pt(z, a, outer_r(z, a) + 0.35), a, z))
        for k in range(len(line) - 1):
            p0, a0, z0 = line[k]
            p1, _, _ = line[k + 1]
            nrm = (p0 - (lean(z0) + Vector((0, 0, z0)))).normalized()
            rune_bar(p0, p1, 0.4, 0.35, nrm)
            if 0 < k < len(line) - 1:
                tang = Vector((-math.sin(a0), math.cos(a0), 0)) * sgn
                q = trunk_pt(z0, a0 + sgn * 0.08, outer_r(z0, a0 + sgn * 0.08) + 0.35)
                rune_bar(p0, q + Vector((0, 0, 0.6)), 0.3, 0.35, nrm)


def build_vines():
    r = random.Random(31)
    b = G('Pnacza', 'pnacza')
    gp = G('Strakowce', 'grzyb')
    anchors = []
    for (e, d) in LIMB_ENDS:
        for m in range(2):
            anchors.append(e + Vector((r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(-6, -3))))
    for fr in ROOT_FRAMES[-1:]:
        for k in range(6, 22, 3):
            anchors.append(fr[k][0] + Vector((0, 0, -2.5)))
    for k, a0 in enumerate(anchors):
        L = r.uniform(8, 22) if k < len(anchors) - 6 else r.uniform(3, 7)
        n = 5
        w = 0.55
        prev = None
        for s in range(n + 1):
            u = s / n
            p = a0 + Vector((math.sin(u * 3 + k) * 0.8, math.cos(u * 2 + k) * 0.8, -L * u))
            q1 = [b.verts.new(p + Vector((-w, 0, 0))), b.verts.new(p + Vector((w, 0, 0))),
                  b.verts.new(p + Vector((0, -w, 0))), b.verts.new(p + Vector((0, w, 0)))]
            if prev:
                b.faces.new((prev[0], prev[1], q1[1], q1[0]))
                b.faces.new((prev[2], prev[3], q1[3], q1[2]))
            prev = q1
            w *= 0.9
        # glowing seed pod at the end of every third long vine
        if k % 2 == 0 and L > 10:
            c = a0 + Vector((math.sin(3 + k) * 0.8, math.cos(2 + k) * 0.8, -L - 1.2))
            bmesh.ops.create_icosphere(gp, subdivisions=2, radius=1.0,
                                       matrix=Matrix.Translation(c + Vector((0, 0, -0.6))) @ Matrix.Diagonal((1.2, 1.2, 1.7, 1)))


LANTERNS = []


def lantern(lp):
    bm_ = G('Latarnie', 'metal')
    bf = G('Latarnie', 'ogien')
    bmesh.ops.create_cone(bm_, cap_ends=True, segments=4, radius1=1.1, radius2=0.15, depth=0.8,
                          matrix=Matrix.Translation(lp + Vector((0, 0, 1.2))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'))
    bmesh.ops.create_cube(bm_, size=1.0, matrix=Matrix.Translation(lp + Vector((0, 0, -1.1))) @
                          Matrix.Diagonal((1.3, 1.3, 0.3, 1)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            bmesh.ops.create_cube(bm_, size=1.0, matrix=Matrix.Translation(lp + Vector((sx * 0.55, sy * 0.55, 0)))
                                  @ Matrix.Diagonal((0.15, 0.15, 2.0, 1)))
    bmesh.ops.create_cube(bf, size=1.0, matrix=Matrix.Translation(lp) @ Matrix.Diagonal((0.9, 0.9, 1.7, 1)))
    LANTERNS.append(lp)


def build_lanterns():
    bm_ = G('Latarnie', 'metal')
    for side in (-1, 1):   # on iron arms either side of the doorway
        a = DOOR_A + side * 0.62
        z = 14.0
        p = trunk_pt(z, a)
        n = (p - (lean(z) + Vector((0, 0, z)))).normalized()
        n = (n + Vector((0, -0.4, 0))).normalized()
        arm_end = p + n * 3.4
        bmesh.ops.create_cube(bm_, size=1.0, matrix=Matrix.Translation((p + arm_end) / 2) @
                              frame_at(Vector(), n).to_3x3().to_4x4() @ Matrix.Diagonal((0.35, 0.35, 4.4, 1)))
        bmesh.ops.create_cube(bm_, size=1.0, matrix=Matrix.Translation(arm_end + Vector((0, 0, -0.5))) @
                              Matrix.Diagonal((0.2, 0.2, 1.0, 1)))
        lantern(arm_end + Vector((0, 0, -1.9)))
    fr = GATE['frames']   # two more on chains from the gate root, over the road
    for idx in (15, 21):
        p = fr[idx][0]
        top = p + Vector((0, 0, -GATE['r'](idx / 34) * 0.8))
        L = 7.0
        bmesh.ops.create_cube(bm_, size=1.0, matrix=Matrix.Translation(top + Vector((0, 0, -L / 2))) @
                              Matrix.Diagonal((0.18, 0.18, L, 1)))
        lantern(top + Vector((0, 0, -L - 1.4)))


def build():
    t = time.time()
    build_trunk()
    build_roots()
    build_crown()
    build_leaves()
    build_fungus()
    build_runes()
    build_vines()
    build_lanterns()
    print('BUILD GEO %.1fs' % (time.time() - t), flush=True)


# ------------------------------------------------------------------------------------------------- scene objects
def mk_mat(name):
    hx, ro, em, rbx = MATS[name]
    return kit.make_material('sp_' + name, hx, ro, 0.6 if name == 'metal' else 0.0, em)


def objects(col):
    mats = {n: mk_mat(n) for n in MATS}
    objs = []
    tris = 0
    rows = []
    for (part, mat), b in sorted(GEO.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        bmesh.ops.recalc_face_normals(b, faces=b.faces) if part not in ('Wnetrze',) else None
        name = '%s__%s' % (part if mat not in ('mech',) else part + '_mech', MATS[mat][3])
        if mat in ('mech',):
            name = '%s_Mech__%s' % (part, MATS[mat][3])
        elif mat == 'liscie_b':
            name = '%s_B__%s' % (part, MATS[mat][3])
        elif mat == 'ziemia':
            name = 'Wnetrze_Dno__Ground'
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        me.materials.append(mats[mat])
        smooth = mat in ('liscie', 'liscie_b')
        for p in me.polygons:
            p.use_smooth = smooth
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        rows.append((name, n))
    for name, n in rows:
        print('  %-34s %6d' % (name, n))
    hi = max(max(v.co.z for v in ob.data.vertices) for ob in objs)
    print('TRIS', tris, 'MESHES', len(objs), 'TOP', round(hi, 1), flush=True)
    return objs, mats


# ------------------------------------------------------------------------------------------------- render scene
HAZE = '#3A4A6A'


def gnd(x, y):
    d = math.hypot(x, y)
    h = 6.0 * noise.noise(Vector((x * 0.004, y * 0.004, 0.5))) + 3.0 * noise.noise(Vector((x * 0.015, y * 0.015, 2)))
    h *= min(1.0, max(0.0, (d - 85) / 80))
    if abs(x + 0.08 * y) < 14 and y < 0:  # trade road from the south
        h *= 0.3
    return h - 0.3


def scenery(sc):
    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    g = bmesh.new()
    N = 120
    L = 1400
    xs = [-L + 2 * L * (i / N) ** 1 for i in range(N + 1)]
    vv = [[g.verts.new((x, y, gnd(x, y))) for x in xs] for y in xs]
    for j in range(N):
        for i in range(N):
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('teren', g, kit.haze_material('teren', '#3B4A33', 1.0, dist=700.0, haze=HAZE))
    # dirt road
    g = bmesh.new()
    for k in range(60):
        y0, y1 = -30 - k * 12, -30 - (k + 1) * 12
        x0, x1 = -0.08 * y0, -0.08 * y1
        q = [g.verts.new((x0 - 6, y0, gnd(x0 - 6, y0) + 0.12)), g.verts.new((x0 + 6, y0, gnd(x0 + 6, y0) + 0.12)),
             g.verts.new((x1 + 6, y1, gnd(x1 + 6, y1) + 0.12)), g.verts.new((x1 - 6, y1, gnd(x1 - 6, y1) + 0.12))]
        g.faces.new((q[3], q[2], q[1], q[0]))
    obj('droga', g, kit.haze_material('droga', '#5F5242', 1.0, dist=700.0, haze=HAZE))
    # dark pine forest around the clearing
    r = random.Random(5)
    pm = [kit.haze_material('sosna%d' % k, c, 1.0, dist=650.0, haze=HAZE)
          for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    tm = kit.haze_material('pien_s', '#2E241D', 1.0, dist=650.0, haze=HAZE)
    pines = [bmesh.new() for _ in range(3)]
    trunks = bmesh.new()
    placed = 0
    tries = 0
    while placed < 1400 and tries < 20000:
        tries += 1
        x, y = r.uniform(-1100, 1100), r.uniform(-1100, 1100)
        d = math.hypot(x, y)
        if d < 100 + r.uniform(0, 30):
            continue
        if y < 0 and abs(x + 0.08 * y) < 20 + r.uniform(0, 6):
            continue
        if -540 < y < -440 and abs(x - 70) < 70:   # keep the wide camera's foreground open
            continue
        if noise.noise(Vector((x * 0.01, y * 0.01, 7))) < -0.35:
            continue
        h = r.uniform(26, 44) * (0.8 if d > 600 else 1.0)
        z = gnd(x, y)
        b = pines[placed % 3]
        for tier in range(4):
            f = tier / 4
            bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.3 * (1 - f * 0.6), radius2=0,
                                  depth=h * 0.42, matrix=Matrix.Translation((x, y, z + h * 0.18 + h * f * 0.62 + h * 0.21)))
        bmesh.ops.create_cone(trunks, cap_ends=False, segments=5, radius1=h * 0.03, radius2=h * 0.02, depth=h * 0.3,
                              matrix=Matrix.Translation((x, y, z + h * 0.15)))
        placed += 1
    for k in range(3):
        obj('sosny%d' % k, pines[k], pm[k])
    obj('pnie', trunks, tm)
    # distant mountains closing the horizon
    rock_m = kit.haze_material('gory', '#4E545B', 0.95, dist=1500.0, haze='#33405E')
    snow_m = kit.haze_material('snieg', '#DCE5F0', 0.8, dist=2600.0, haze='#5A6A90')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-1300, 2300, 330, 420), (-300, 2700, 420, 460), (900, 2500, 360, 420), (2000, 1900, 320, 400),
                          (-2300, 1600, 300, 400), (2500, -300, 250, 360), (-2500, -600, 280, 380)):
        rq = random.Random(int(x))
        m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rq.uniform(0, 1), 4, 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h,
                                    matrix=m @ Matrix.Translation((0, 0, h / 2)))
        for v in res['verts']:
            if v.co.z > 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.38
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
    me.materials.append(kit.make_material('czlowiek', '#2A2D36', 0.8, 0, 0))
    o = bpy.data.objects.new('czlowiek_5studs', me)
    col.objects.link(o)
    # a small warm hand lantern so the figure reads at dusk
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Translation((0.95, -0.25, 1.6)) @ Matrix.Diagonal((0.35, 0.35, 0.5, 1)))
    me = bpy.data.meshes.new('lampka')
    b.to_mesh(me)
    b.free()
    me.materials.append(kit.make_material('lampka', '#FFB35C', 0.6, 0, 6.0))
    o2 = bpy.data.objects.new('lampka', me)
    col.objects.link(o2)
    return M @ Vector((0.95, -0.6, 1.7))


def hazify(mats):
    """Render only: fade the tree's non-glowing materials into the dusk haze with distance."""
    for name, m in mats.items():
        if MATS[name][2]:
            continue
        nt = m.node_tree
        p = nt.nodes['Principled BSDF']
        out = nt.nodes['Material Output']
        camd = nt.nodes.new('ShaderNodeCameraData')
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = -1.0 / 900.0
        ex = nt.nodes.new('ShaderNodeMath')
        ex.operation = 'EXPONENT'
        inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = kit.hexlin(HAZE)
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(camd.outputs['View Distance'], mul.inputs[0])
        nt.links.new(mul.outputs[0], ex.inputs[0])
        nt.links.new(ex.outputs[0], inv.inputs[1])
        nt.links.new(inv.outputs[0], mix.inputs[0])
        nt.links.new(p.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])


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
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.7
    hazify(mats)
    scenery(sc)
    hand = human(sc.collection, -3.0, -58.0, gnd(-3, -58) + 0.3, math.radians(160))
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 0.9
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(9), math.radians(-35)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    moon_d = bpy.data.lights.new('moon', 'SUN')
    moon_d.energy = 0.8
    moon_d.color = (0.62, 0.72, 1.0)
    moon = bpy.data.objects.new('moon', moon_d)
    sc.collection.objects.link(moon)
    moon.rotation_euler = (math.radians(50), 0, math.radians(200))
    cyan = (0.45, 1.0, 0.92)
    for p in LANTERNS:
        point(sc, 'lantern', p + Vector((0, 0, -0.2)), 2200, (1.0, 0.62, 0.32), 0.6)
    point(sc, 'hand', hand, 60, (1.0, 0.62, 0.32), 0.2)
    point(sc, 'hollow', lean(0) + Vector((0, -4, 6)), 14000, cyan, 3.0)
    point(sc, 'door', trunk_pt(4, DOOR_A, outer_r(4, DOOR_A) + 3), 900, cyan, 2.0)
    for z, a in ((14, DOOR_A + 2.2), (26, DOOR_A + 4.0), (38, DOOR_A + 5.6), (48, DOOR_A + 1.5)):
        point(sc, 'fung', trunk_pt(z, a, outer_r(z, a) + 9), 1300, cyan, 4.0)
    fr = GATE['frames']
    for k in (12, 18, 24):
        point(sc, 'gate', fr[k][0] + Vector((0, -6, -6)), 900, (0.55, 0.85, 1.0), 2.0)
    for (e, d) in LIMB_ENDS[::3]:
        point(sc, 'pod', e + Vector((0, 0, -24)), 1400, cyan, 5.0)
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = kit.hexlin('#2A3550')
    cr.elements[1].position = 0.5
    cr.elements[1].color = kit.hexlin('#18203A')
    e = cr.elements.new(0.02)
    e.color = kit.hexlin('#55648A')
    e2 = cr.elements.new(0.12)
    e2.color = kit.hexlin('#2E3B5A')
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.5
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((80.0, -520.0, 58.0), (0.0, 0.0, 66.0), 50),       # wide, from a rise on the road: towers over the pines
        2: ((-95.0, -185.0, 66.0), (0.0, -8.0, 54.0), 24),     # 3/4, game camera height
        3: ((7.0, -84.0, 5.2), (-1.0, -24.0, 17.0), 20),      # player eyes on the road, under the gate root
        9: ((0.0, -52.0, 9.0), (0.0, -20.0, 12.0), 24),
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 6000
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
