"""swiat.chaty-trolli v2: Wioska Trolli na Bagnie (Trolle Bagno, Mroczny Bor, lvl ~32-40).

v2 (owner: "super ale troche powieksz"): same style, ~2x footprint (~110 x 95 studs). Seven stilt lodges
(A longhouse + round B..G), a branching boardwalk network (entry spine with west/east branches, a loop round the
village), a much bigger mud plaza with open roaming space, a bigger cauldron ring with a trophy rack, skull poles
and a fish-roasting spit.

v1 notes below still apply.

A troll fishing village in the bog. Three big, crude stilt lodges at troll scale (doors ~10 studs):
  A  the chief's longhouse (horizontal log walls with jutting corner ends, sagging turf gable, horned skull trophy),
  B  a tall round lodge over a mud bank (stake walls, hide patches, turf cone with a smoke hood) - you can walk under it,
  C  a round lodge over open water.
They are joined by wide log walkways and log ramps to a mud island in the middle, where a huge cauldron sits on
stones over a fire, ringed by log seats. Around: fish-drying racks with big fish, a totem of stacked boulders and
antlers (invented, no symbols), the ribcage of a giant beast sunk in the bog (animal bones, no blood), a dugout canoe
tied to the walkway, woven eel traps hanging into the water, glowing swamp fungus (cold accent), torches (warm).

1 stud = 1 Blender unit, Z up here, GLB is Y up. Water level = z 0 (Roblox terrain water in game).
Approach is from the south (-Y in Blender = +Z in Roblox after the Y-up export... see WPISY.md).
One mesh per (part, colour): `<Part>_<Colour>__<RobloxMaterial>`; parts ending in `_K` collide.
Water, shore, trees, mountains, smoke puffs and the 5-stud figure are render-only.

/tmp/bpyenv/bin/python art/zespol/swiat/chaty-trolli/build.py [--no-render] [--glb] [--shots 1,2,3]
    [--samples 32] [--res 1280x800] [--out v01]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3]
SAMPLES = 24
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
    'kora': ('#6E5442', 0.92, 0, 'Wood', 'Kora'),          # bark logs (warm, reads at dusk)
    'kora2': ('#5C4636', 0.94, 0, 'Wood', 'Kora2'),        # darker logs for variation
    'czolo': ('#C29A66', 0.85, 0, 'Wood', 'Czolo'),        # cut log ends (light end grain)
    'belki': ('#45332A', 0.92, 0, 'Wood', 'Belki'),        # joists, braces
    'kladka': ('#8E6F4C', 0.9, 0, 'Wood', 'Kladka'),       # walkway logs (worn lighter)
    'pal': ('#52402F', 0.95, 0, 'Wood', 'Pal'),            # stilts
    'skora': ('#B08C60', 0.95, 0, 'Leather', 'Skora'),     # hides
    'skora2': ('#8E6C4A', 0.95, 0, 'Leather', 'Skora2'),
    'rzemien': ('#DCC79C', 0.95, 0, 'Fabric', 'Rzemien'),  # lacing, rope
    'trawa': ('#6F8E42', 1.0, 0, 'Grass', 'Trawa'),        # turf roof
    'trawa2': ('#83A24C', 1.0, 0, 'Grass', 'Trawa2'),      # lighter turf patches
    'ziemia': ('#54432F', 1.0, 0, 'Ground', 'Ziemia'),     # sod edge
    'spod': ('#3C2F25', 0.97, 0, 'Wood', 'Spod'),          # roof underside (bark + sticks)
    'bloto': ('#6A563F', 1.0, 0, 'Mud', 'Bloto'),          # trampled mud
    'bloto2': ('#4C3E2F', 1.0, 0, 'Mud', 'Bloto2'),        # wet mud banks
    'trawa_b': ('#5F7B3C', 1.0, 0, 'Grass', 'TrawaB'),     # bog grass rim
    'kamien': ('#8C867B', 0.93, 0, 'Slate', 'Kamien'),
    'kamien2': ('#6C6760', 0.95, 0, 'Slate', 'Kamien2'),
    'mech': ('#5E7E3A', 1.0, 0, 'Grass', 'Mech'),
    'kosc': ('#E4D9BE', 0.8, 0, 'SmoothPlastic', 'Kosc'),
    'kosc2': ('#C2B28C', 0.85, 0, 'SmoothPlastic', 'Kosc2'),   # antler, old bone
    'oczodol': ('#2A2420', 1.0, 0, 'SmoothPlastic', 'Oczodol'),
    'ryba': ('#B49A62', 0.55, 0, 'SmoothPlastic', 'Ryba'),
    'ryba_g': ('#3C5644', 0.6, 0, 'SmoothPlastic', 'RybaG'),
    'pletwa': ('#8A7E62', 0.8, 0, 'SmoothPlastic', 'Pletwa'),
    'metal': ('#2B2B30', 0.5, 0, 'Metal', 'Metal'),
    'gulasz': ('#7A5426', 0.7, 0.12, 'SmoothPlastic', 'Gulasz'),
    'wiklina': ('#A68A58', 0.95, 0, 'Fabric', 'Wiklina'),
    'wiklina2': ('#7C643C', 0.95, 0, 'Fabric', 'Wiklina2'),
    'ogien': ('#FFB050', 0.6, 1.4, 'Neon', 'Ogien'),
    'plomien': ('#FF6A14', 0.6, 1.3, 'Neon', 'Plomien'),
    'zar': ('#FF5A1A', 0.8, 1.2, 'Neon', 'Zar'),
    'wnetrze': ('#E8853A', 0.9, 0.7, 'Neon', 'Wnetrze'),
    'grzyb': ('#48DCC4', 0.6, 1.1, 'Neon', 'Grzyb'),
    'grzyb_n': ('#C9D6C4', 0.8, 0, 'SmoothPlastic', 'GrzybNoga'),
}

GEO = {}  # (part, mat) -> bmesh
RNG = random.Random(20261217)
V = Vector
LIGHTS = []   # (pos, watts, colour, game range)
SMOKE = []    # smoke-hole positions (render-only puffs)
Z = V((0, 0, 1))


def G(part, mat):
    k = (part, mat)
    if k not in GEO:
        GEO[k] = bmesh.new()
    return GEO[k]


def poly(part, mat, pts):
    b = G(part, mat)
    try:
        b.faces.new([b.verts.new(p) for p in pts])
    except ValueError:
        pass


def emit(part, src, matfn):
    """Copy faces of a temp bmesh into GEO, material picked per face."""
    src.normal_update()
    for f in src.faces:
        poly(part, matfn(f), [v.co.copy() for v in f.verts])
    src.free()


def light(p, w, col=(1.0, 0.6, 0.3), rng=16):
    LIGHTS.append((V(p), w, col, rng))


def frame(a, b):
    d = b - a
    L = d.length
    x = d / L
    up = Z if abs(x.z) < 0.95 else V((1, 0, 0))
    y = up.cross(x).normalized()
    z = x.cross(y)
    return x, y, z, L


def log(part, a, b, r, mat='kora', end='czolo', n=6, r2=None, seg=1, bend=0.0, jit=0.1, caps=True, rng=None):
    """Crude round log a->b with light cut ends; optional bend (sagging/crooked) and radius jitter."""
    rng = rng or RNG
    a, b = V(a), V(b)
    x, y, z, L = frame(a, b)
    r2 = r if r2 is None else r2
    bd = (y * rng.uniform(-1, 1) + z * rng.uniform(-1, 1)).normalized() if bend else V((0, 0, 0))
    ph = rng.uniform(0, 1)
    rings = []
    for i in range(seg + 1):
        t = i / seg
        c = a.lerp(b, t) + bd * bend * math.sin(math.pi * t)
        rr = r + (r2 - r) * t
        ring = []
        for k in range(n):
            an = 2 * math.pi * (k + ph) / n
            q = rr * (1 + rng.uniform(-jit, jit))
            ring.append(c + y * (q * math.cos(an)) + z * (q * math.sin(an)))
        rings.append(ring)
    for i in range(seg):
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, mat, [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    if caps:
        poly(part, end, list(reversed(rings[0])))
        poly(part, end, rings[-1])
    return rings


def tube(part, mat, P, rfun, n=5, end=None):
    """Tube along polyline P (curved bones, antlers, ropes). rfun(t) -> radius."""
    P = [V(p) for p in P]
    rings = []
    prev_y = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        up = Z if abs(d.z) < 0.9 else V((1, 0, 0))
        y = up.cross(d).normalized() if prev_y is None else (prev_y - d * prev_y.dot(d)).normalized()
        prev_y = y
        z = d.cross(y)
        r = rfun(i / (len(P) - 1))
        rings.append([p + y * (r * math.cos(2 * math.pi * k / n)) + z * (r * math.sin(2 * math.pi * k / n))
                      for k in range(n)])
    for i in range(len(P) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, mat, [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    poly(part, end or mat, list(reversed(rings[0])))
    poly(part, end or mat, rings[-1])


def box(part, mat, c, s, rot=(0, 0, 0)):
    b = bmesh.new()
    M = Matrix.Translation(V(c)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') \
        @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((s[0], s[1], s[2], 1))
    bmesh.ops.create_cube(b, size=1.0, matrix=M)
    emit(part, b, lambda f: mat)


def rock(part, c, s, seed, top='mech', side='kamien', sub=1, nz=0.55, rot=0.0):
    rr = random.Random(seed)
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1.0)
    for v in b.verts:
        v.co *= rr.uniform(0.82, 1.12)
        if v.co.z < -0.5:
            v.co.z = -0.5 - (v.co.z + 0.5) * 0.3
    M = Matrix.Translation(V(c)) @ Matrix.Rotation(rot or rr.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((*s, 1))
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    emit(part, b, lambda f: top if (top and f.normal.z > nz) else side)


def lathe(part, prof, c, n, matfn, scale=(1, 1, 1), rot=None):
    """Surface of revolution; prof = [(r, z)], matfn(i) -> material for band i."""
    M = Matrix.Translation(V(c)) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*scale, 1))
    rings = []
    for r, zz in prof:
        rings.append([M @ V((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), zz))
                      for k in range(n)])
    for i in range(len(prof) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, matfn(i), [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    return rings


def nz(x, y, s=0.15, seed=0.0):
    return noise.noise(V((x * s, y * s, seed)))


# ------------------------------------------------------------------------------------------------------ layout
ISL = 1.2                     # mud island top
A_C, A_W, A_D, A_F = V((0.0, 30.0, 0)), 24.0, 15.0, 6.0      # chief's longhouse (north), size x/y, floor height
B_C, B_R, B_F = V((-38.0, 6.0, 0)), 9.0, 9.0                 # tall round lodge over the west mud bank (walk under)
C_C, C_R, C_F = V((40.0, -3.0, 0)), 8.5, 6.0                 # round lodge over water (east)
D_C, D_R, D_F = V((-30.0, 33.0, 0)), 7.5, 6.5                # NW lodge over water
E_C, E_R, E_F = V((34.0, 30.0, 0)), 8.0, 7.0                 # NE lodge over water
F_C, F_R, F_F = V((-42.0, -22.0, 0)), 7.0, 5.5               # SW lodge over water
G_C, G_R, G_F = V((38.0, -33.0, 0)), 6.5, 5.0                # SE small lodge (store) over water
CAUL = V((-2.0, -4.0, ISL))
ISL_C, ISL_RX, ISL_RY = V((0.0, -3.0)), 26.0, 17.0


# ------------------------------------------------------------------------------------------------- island
def pad(part, c, rx, ry, seed, ztop=ISL, rot=0.0, n=22):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        f = 1 + 0.16 * noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, seed)))
        lx, ly = rx * f * math.cos(a), ry * f * math.sin(a)
        ca, sa = math.cos(rot), math.sin(rot)
        pts.append((lx * ca - ly * sa, lx * sa + ly * ca))
    def ring(s, z, jz=0.0):
        return [V((c.x + px * s, c.y + py * s, z + jz * nz(px, py, 0.3, seed))) for px, py in pts]
    r0 = ring(1.3, -2.6)
    r1 = ring(1.0, ztop - 0.35, 0.25)
    r2 = ring(0.78, ztop, 0.12)
    ctr = V((c.x, c.y, ztop + 0.12))
    for k in range(n):
        k2 = (k + 1) % n
        poly(part, 'bloto2', [r0[k], r0[k2], r1[k2], r1[k]])
        poly(part, 'trawa_b', [r1[k], r1[k2], r2[k2], r2[k]])
        poly(part, 'bloto', [r2[k], r2[k2], ctr])


def build_island():
    pad('Wyspa_K', ISL_C, ISL_RX, ISL_RY, 1.0, ISL, n=30)
    pad('Wyspa_K', V((-36.0, 4.0)), 12.0, 10.0, 4.0, ISL - 0.15, 0.4)
    # grass tussocks round the rim (gaps where walkways land) and a few half-sunk stones
    rr = random.Random(3)
    gaps = ((0, -20), (-18, 0), (17, -5), (0, 9), (-16, 5))
    for k in range(26):
        a = rr.uniform(0, 6.28)
        x = ISL_C.x + ISL_RX * math.cos(a) * rr.uniform(0.84, 1.02)
        y = ISL_C.y + ISL_RY * math.sin(a) * rr.uniform(0.84, 1.02)
        if any((x - gx) ** 2 + (y - gy) ** 2 < 36 for gx, gy in gaps):
            continue
        rock('Wyspa', (x, y, ISL - 0.1), (rr.uniform(0.8, 1.6), rr.uniform(0.8, 1.4), rr.uniform(0.5, 0.9)),
             100 + k, top='trawa_b', side='mech', sub=0)
    for k, (x, y) in enumerate(((-20, -10), (19, 3), (-21, 4), (12, -15), (-8, 11))):
        rock('Wyspa', (x, y, ISL - 0.3), (1.6, 1.3, 1.0), 200 + k)


# ------------------------------------------------------------------------------------------------- cauldron
def build_cauldron():
    P = 'Kociol_K'
    c = CAUL
    # fire pit: ring of stones
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.2
        rock(P, (c.x + 6.0 * math.cos(a), c.y + 6.0 * math.sin(a), c.z + 0.3), (1.25, 1.0, 0.9), 300 + k,
             top=None, side='kamien2', sub=0)
    # four big stones the pot sits on
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        rock(P, (c.x + 3.4 * math.cos(a), c.y + 3.4 * math.sin(a), c.z + 0.9), (1.4, 1.3, 1.6), 320 + k,
             top=None, side='kamien2', sub=1)
    # firewood and embers
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.7
        log('Ognisko', (c.x + 4.6 * math.cos(a), c.y + 4.6 * math.sin(a), c.z + 0.4),
            (c.x + 0.8 * math.cos(a), c.y + 0.8 * math.sin(a), c.z + 1.1), 0.5, mat='kora2', n=5)
    rr = random.Random(9)
    for k in range(12):
        a = rr.uniform(0, 6.28)
        r = rr.uniform(0, 3.6)
        rock('Ognisko', (c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + 0.35), (0.6, 0.5, 0.35), 340 + k,
             top=None, side='zar', sub=0)
    # flames licking up round the pot (between the stones)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.05
        r = 3.9 + rr.uniform(-0.4, 0.4)
        h = rr.uniform(2.2, 3.6)
        base = V((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + 0.6))
        tip = base + V((0.6 * math.cos(a), 0.6 * math.sin(a), h))
        tube('Ognisko', 'plomien', [base, base.lerp(tip, 0.5) + V((0, 0, 0.2)), tip],
             lambda t: 0.95 * (1 - t) + 0.02, n=5)
        inner = base + V((-0.3 * math.cos(a), -0.3 * math.sin(a), 0))
        tube('Ognisko', 'ogien', [inner, inner + V((0.2 * math.cos(a), 0.2 * math.sin(a), h * 0.6))],
             lambda t: 0.6 * (1 - t) + 0.02, n=4)
    light(c + V((0, 0, 8.5)), 14000, (1.0, 0.52, 0.22), 40)
    light(c + V((7.5, -7.0, 4.0)), 1500, (1.0, 0.55, 0.25), 30)
    light(c + V((-7.5, 6.0, 4.0)), 1500, (1.0, 0.55, 0.25), 30)
    # the pot: fat iron bowl on three stub feet
    z0 = c.z + 2.3
    prof = [(0.01, 0.0), (2.6, 0.25), (4.1, 1.4), (4.75, 3.0), (4.6, 4.4), (5.15, 4.7), (5.15, 5.25),
            (4.35, 5.25), (4.2, 4.6)]
    lathe(P, prof, (c.x, c.y, z0), 16, lambda i: 'metal')
    lathe('Kociol', [(4.22, 4.45), (0.01, 4.55)], (c.x, c.y, z0), 16, lambda i: 'gulasz')
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.9
        log(P, (c.x + 2.6 * math.cos(a), c.y + 2.6 * math.sin(a), z0 + 0.4),
            (c.x + 3.0 * math.cos(a), c.y + 3.0 * math.sin(a), z0 - 1.0), 0.55, mat='metal', end='metal', n=5)
    # two big ring handles
    for s in (-1, 1):
        P2 = [V((c.x + s * (5.1 + 0.9 * math.sin(t * math.pi)), c.y + 1.3 * math.cos(t * math.pi), z0 + 4.4))
              for t in [i / 5 for i in range(6)]]
        tube('Kociol', 'metal', P2, lambda t: 0.22, n=4)
    # bubbles / bits floating: a few fish heads and lumps
    for k in range(6):
        a = rr.uniform(0, 6.28)
        r = rr.uniform(0.5, 3.2)
        rock('Kociol', (c.x + r * math.cos(a), c.y + r * math.sin(a), z0 + 4.6), (0.5, 0.4, 0.25), 360 + k,
             top=None, side='gulasz' if k % 2 else 'kosc2', sub=0)
    # bone ladle leaning in the pot
    tube('Kociol', 'kosc', [(c.x + 1.0, c.y - 0.5, z0 + 3.0), (c.x + 4.0, c.y - 2.0, z0 + 8.5),
                            (c.x + 5.4, c.y - 2.7, z0 + 11.0)], lambda t: 0.32, n=5)
    rock('Kociol', (c.x + 5.5, c.y - 2.75, z0 + 11.2), (0.6, 0.6, 0.5), 380, top=None, side='kosc', sub=0)
    # log seats round the fire (troll-sized)
    for k, a in enumerate((0.75, 2.2, 3.1, 3.95, 5.45, 6.1)):
        r = 10.8
        cc = V((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + 0.9))
        tg = V((-math.sin(a), math.cos(a), 0)) * 3.2
        log('Lawy_K', cc - tg, cc + tg, 0.95, mat='kora', n=7, rng=random.Random(70 + k))
    # fish skeletons and bones thrown by the fire
    for k, (x, y, a) in enumerate(((5.5, 0.0, 0.4), (-12.5, -2.0, 2.0), (3.0, -12.5, 1.1))):
        fish_bones('Kosci_ryb', V((x, y, ISL + 0.2)), a, 2.6)


def fish_bones(part, c, yaw, L):
    d = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-d.y, d.x, 0))
    tube(part, 'kosc', [c - d * L * 0.5, c + d * L * 0.5], lambda t: 0.09, n=4)
    for k in range(4):
        p = c + d * (L * (-0.3 + 0.16 * k))
        for sg in (-1, 1):
            tube(part, 'kosc', [p, p + s * sg * 0.55 - d * 0.25], lambda t: 0.05, n=3)
    rock(part, c + d * L * 0.62, (0.45, 0.3, 0.25), int(L * 100 + yaw * 10), top=None, side='kosc', sub=0)


# ------------------------------------------------------------------------------------------------- stilts / floors
def stilt(part, top, seed, depth=-3.5, r=0.95):
    rr = random.Random(seed)
    bot = V((top.x + rr.uniform(-1.0, 1.0), top.y + rr.uniform(-1.0, 1.0), depth))
    log(part, bot, top, r * 1.12, mat='pal', end='czolo', r2=r, seg=2, bend=0.35, rng=rr)
    t = (0.2 - depth) / (top.z - depth)
    m = bot.lerp(top, t)
    lathe(part.replace('_K', ''), [(r * 1.4, -0.2), (r * 1.08, 1.4)], m, 6, lambda i: 'mech')
    return bot


def floor_disk(part, c, r, zf, seed):
    """Round platform: thick deck of split logs + rim log, joists beneath."""
    rr = random.Random(seed)
    n = 14
    top = [V((c.x + r * math.cos(2 * math.pi * k / n), c.y + r * math.sin(2 * math.pi * k / n), zf)) for k in range(n)]
    bot = [p - V((0, 0, 0.9)) for p in top]
    poly(part, 'kladka', top)
    poly(part, 'belki', list(reversed(bot)))
    for k in range(n):
        k2 = (k + 1) % n
        poly(part, 'kora2', [bot[k], bot[k2], top[k2], top[k]])
    for k in range(3):
        a = k * math.pi / 3 + 0.3
        d = V((math.cos(a), math.sin(a), 0)) * (r - 0.5)
        log(part, c + V((0, 0, zf - 1.5)) - d, c + V((0, 0, zf - 1.5)) + d, 0.6, mat='belki', n=5, rng=rr)


def stake_wall(part, c, r, zf, h, door_a, door_w, seed, hide_ranges):
    """Vertical stake logs round a circle, gap for the door, rope bands, hide patches."""
    rr = random.Random(seed)
    circ = 2 * math.pi * r
    n = int(circ / 1.55)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        da = math.atan2(math.sin(a - door_a), math.cos(a - door_a))
        if abs(da) * r < door_w / 2 + 0.3:
            continue
        p = V((c.x + r * math.cos(a), c.y + r * math.sin(a), zf - 0.6))
        top = p + V((0, 0, h + 0.6 + rr.uniform(-0.3, 0.9)))
        log(part, p, top, 0.78 + rr.uniform(-0.06, 0.1), mat='kora' if k % 3 else 'kora2', n=5, rng=rr)
    # rope bands
    for zz in (zf + 2.2, zf + h - 1.6):
        pts = []
        a0 = door_a + (door_w / 2 + 0.6) / r
        a1 = door_a + 2 * math.pi - (door_w / 2 + 0.6) / r
        for k in range(11):
            a = a0 + (a1 - a0) * k / 10
            pts.append(V((c.x + (r + 0.75) * math.cos(a), c.y + (r + 0.75) * math.sin(a), zz + 0.1 * math.sin(k * 1.7))))
        tube(part.replace('_K', ''), 'rzemien', pts, lambda t: 0.17, n=4)
    # hide patches (curved, ragged, laced on)
    for (a0, a1, z0, z1, mat) in hide_ranges:
        nu, nv = 6, 3
        grid = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                a = a0 + (a1 - a0) * i / nu
                zz = z0 + (z1 - z0) * j / nv
                if j in (0, nv) or i in (0, nu):
                    zz += rr.uniform(-0.4, 0.4)
                rad = r + 0.95 + 0.25 * math.sin(i * 2.1 + j)
                row.append(V((c.x + rad * math.cos(a), c.y + rad * math.sin(a), zz)))
            grid.append(row)
        for j in range(nv):
            for i in range(nu):
                poly(part.replace('_K', ''), mat, [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
        for i in (0, nu):
            for j in range(0, nv + 1, 2):
                p = grid[j][i]
                box(part.replace('_K', ''), 'rzemien', p + (p - V((c.x, c.y, p.z))).normalized() * 0.1,
                    (0.35, 0.35, 0.35), (0, 0, rr.uniform(0, 3)))


def door(part, c, ang, r, zf, w, h, seed):
    """Door frame (two posts + lintel), glowing interior, half-rolled hide flap."""
    rr = random.Random(seed)
    d = V((math.cos(ang), math.sin(ang), 0))
    s = V((-d.y, d.x, 0))
    base = V((c.x, c.y, zf)) + d * r
    for sg in (-1, 1):
        log(part, base + s * sg * (w / 2 + 0.4) - V((0, 0, 0.5)), base + s * sg * (w / 2 + 0.3) + V((0, 0, h + 1.6)),
            0.95, mat='kora2', n=6, rng=rr)
    log(part, base + s * (w / 2 + 2.0) + V((0, 0, h + 0.6)), base - s * (w / 2 + 2.2) + V((0, 0, h + 0.9)), 1.0,
        mat='kora', n=6, rng=rr)
    # interior glow (a warm box just behind the opening)
    q = base - d * 2.4
    poly('Wnetrze', 'wnetrze', [q + s * w / 2, q - s * w / 2, q - s * w / 2 + V((0, 0, h)), q + s * w / 2 + V((0, 0, h))])
    for sg in (-1, 1):
        poly('Wnetrze', 'spod', [base + s * sg * w / 2 - d * 0.3, q + s * sg * w / 2,
                                 q + s * sg * w / 2 + V((0, 0, h)), base + s * sg * w / 2 + V((0, 0, h)) - d * 0.3])
    poly('Wnetrze', 'spod', [q + s * w / 2 + V((0, 0, h)), q - s * w / 2 + V((0, 0, h)),
                             base - s * w / 2 + V((0, 0, h)), base + s * w / 2 + V((0, 0, h))])
    light(base - d * 1.5 + V((0, 0, h * 0.45)), 2500, (1.0, 0.55, 0.25), 22)
    light(base + d * 2.5 + V((0, 0, h * 0.9)), 900, (1.0, 0.6, 0.3), 14)
    # hide flap: rolled up over 2/3, hanging on one side
    roll_a = base + d * 0.6 + s * (w / 2) + V((0, 0, h - 0.6))
    roll_b = base + d * 0.6 - s * (w / 6) + V((0, 0, h - 0.8))
    log(part.replace('_K', ''), roll_a, roll_b, 0.6, mat='skora2', end='skora', n=6, rng=rr)
    hp = []
    for j in range(4):
        zz = h - 0.4 - j * (h - 0.6) / 3
        row = []
        for i in range(4):
            u = -w / 2 + (w / 3) * i / 3
            row.append(base + d * (0.6 + 0.25 * math.sin(i * 2 + j)) + s * (-u if False else u) * -1 + V((0, 0, zz)))
        hp.append(row)
    for j in range(3):
        for i in range(3):
            poly(part.replace('_K', ''), 'skora', [hp[j][i], hp[j][i + 1], hp[j + 1][i + 1], hp[j + 1][i]])
            poly(part.replace('_K', ''), 'skora2', [hp[j][i], hp[j + 1][i], hp[j + 1][i + 1], hp[j][i + 1]])
    return base


def turf_cone(part, c, z_eave, r_eave, z_top, r_hole, seed, r_wall):
    rr = random.Random(seed)
    N, R = 18, 4
    rings = []
    for i in range(R + 1):
        t = i / R
        rad = r_eave + (r_hole - r_eave) * t
        zz = z_eave + (z_top - z_eave) * t
        ring = []
        for k in range(N):
            a = 2 * math.pi * k / N
            jr = rr.uniform(-0.9, 0.7) if i == 0 else rr.uniform(-0.25, 0.25)
            jz = 0.45 * noise.noise(V((math.cos(a) * 2, math.sin(a) * 2, seed + t * 2))) if 0 < i < R else 0
            ring.append(V((c.x + (rad + jr) * math.cos(a), c.y + (rad + jr) * math.sin(a), zz + jz)))
        rings.append(ring)
    for i in range(R):
        for k in range(N):
            k2 = (k + 1) % N
            m = 'trawa2' if noise.noise(V((k * 0.5, i * 0.7, seed))) > 0.18 else 'trawa'
            poly(part, m, [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    th = 1.5
    rim = [p - V((0, 0, th)) + (p - V((c.x, c.y, p.z))).normalized() * -0.3 for p in rings[0]]
    inner = [V((c.x + r_wall * math.cos(2 * math.pi * k / N), c.y + r_wall * math.sin(2 * math.pi * k / N),
                z_eave + (z_top - z_eave) * (r_eave - r_wall) / (r_eave - r_hole) - th)) for k in range(N)]
    for k in range(N):
        k2 = (k + 1) % N
        poly(part, 'ziemia', [rim[k], rim[k2], rings[0][k2], rings[0][k]])
        poly(part, 'spod', [inner[k], inner[k2], rim[k2], rim[k]])
    # fringe of hanging grass / roots at the eave
    for k in range(N):
        if rr.random() < 0.55:
            p = rim[k]
            o = (p - V((c.x, c.y, p.z))).normalized()
            t2 = V((-o.y, o.x, 0))
            L = rr.uniform(0.8, 2.0)
            poly(part, 'trawa', [p + t2 * 0.8, p - t2 * 0.8, p + o * 0.15 - V((0, 0, L))])
    # smoke hole: collar + hood on four sticks
    top = rings[-1]
    zt = top[0].z
    for k in range(N):
        k2 = (k + 1) % N
        poly(part, 'ziemia', [top[k], top[k2], top[k2] + V((0, 0, 0.7)), top[k] + V((0, 0, 0.7))])
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        log(part, V((c.x + r_hole * math.cos(a), c.y + r_hole * math.sin(a), zt - 0.3)),
            V((c.x + r_hole * 0.9 * math.cos(a), c.y + r_hole * 0.9 * math.sin(a), zt + 2.4)), 0.25, n=4, rng=rr)
    hood = [V((c.x + r_hole * 1.6 * math.cos(2 * math.pi * k / 8), c.y + r_hole * 1.6 * math.sin(2 * math.pi * k / 8),
               zt + 2.2)) for k in range(8)]
    apex = V((c.x, c.y, zt + 3.6))
    for k in range(8):
        poly(part, 'trawa', [hood[k], hood[(k + 1) % 8], apex])
        poly(part, 'spod', [hood[(k + 1) % 8], hood[k], V((c.x, c.y, zt + 2.0))])
    SMOKE.append(V((c.x, c.y, zt + 2.8)))


# ------------------------------------------------------------------------------------------------- round lodges
def round_lodge(tag, c, r, zf, door_a, seed, wall_h=12.0, roof_h=10.0, hides=(), nst=7):
    P = 'Chata_%s_K' % tag
    rr = random.Random(seed)
    # stilts: ring + centre
    for k in range(nst):
        a = 2 * math.pi * k / nst + 0.25
        stilt('Chata_%s_Pale_K' % tag, V((c.x + r * 0.78 * math.cos(a), c.y + r * 0.78 * math.sin(a), zf - 1.2)), seed + k)
    if tag != 'B':
        stilt('Chata_%s_Pale_K' % tag, V((c.x, c.y, zf - 1.2)), seed + 20, r=1.1)
    # braces between outer stilts
    for k in range(0, nst, 2):
        a0 = 2 * math.pi * k / nst + 0.25
        a1 = 2 * math.pi * (k + 1) / nst + 0.25
        log('Chata_%s_Pale_K' % tag, V((c.x + r * 0.8 * math.cos(a0), c.y + r * 0.8 * math.sin(a0), 0.6)),
            V((c.x + r * 0.8 * math.cos(a1), c.y + r * 0.8 * math.sin(a1), zf - 2.4)), 0.42, mat='belki', n=5, rng=rr)
    floor_disk(P, c, r + 1.4, zf, seed)
    stake_wall(P, c, r, zf, wall_h, door_a, 6.0, seed, hides)
    door(P, c, door_a, r + 0.5, zf, 5.6, 10.0, seed)
    # small glowing smoke-vent window on the side
    wa = door_a + 1.4
    wp = V((c.x + (r + 0.9) * math.cos(wa), c.y + (r + 0.9) * math.sin(wa), zf + 7.0))
    dd = V((math.cos(wa), math.sin(wa), 0))
    ss = V((-dd.y, dd.x, 0))
    poly('Wnetrze', 'wnetrze', [wp + ss * 1.2 - V((0, 0, 0.9)), wp - ss * 1.2 - V((0, 0, 0.9)),
                                wp - ss * 1.2 + V((0, 0, 0.9)), wp + ss * 1.2 + V((0, 0, 0.9))][::-1])
    for sg in (-1, 1):
        log(P, wp + ss * sg * 1.5 - V((0, 0, 1.4)) + dd * 0.3, wp + ss * sg * 1.5 + V((0, 0, 1.4)) + dd * 0.3, 0.3,
            mat='belki', n=4, rng=rr)
    log(P, wp + ss * 2.0 + V((0, 0, 1.2)) + dd * 0.4, wp - ss * 2.0 + V((0, 0, 1.3)) + dd * 0.4, 0.32, mat='belki',
        n=4, rng=rr)
    light(wp + dd * 1.0, 600, (1.0, 0.58, 0.28), 10)
    turf_cone('Chata_%s_Dach' % tag, c, zf + wall_h, r + 3.4, zf + wall_h + roof_h, 1.6, seed + 5, r)
    # roof poles sticking out under the eave
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8 + door_a
        if abs(math.atan2(math.sin(a - door_a), math.cos(a - door_a))) < 0.45:
            continue
        log('Chata_%s_Dach' % tag, V((c.x + (r - 1) * math.cos(a), c.y + (r - 1) * math.sin(a), zf + wall_h + 0.7)),
            V((c.x + (r + 4.0) * math.cos(a), c.y + (r + 4.0) * math.sin(a), zf + wall_h - 1.6)), 0.38, n=5, rng=rr)


# ------------------------------------------------------------------------------------------------- longhouse
def longhouse():
    P = 'Chata_A_K'
    c, W, D, zf = A_C, A_W, A_D, A_F
    x0, x1, y0, y1 = c.x - W / 2, c.x + W / 2, c.y - D / 2, c.y + D / 2
    rr = random.Random(41)
    # stilts 4 x 3 + porch stilts
    for i, x in enumerate((x0 + 1, x0 + W / 3, x1 - W / 3, x1 - 1)):
        for j, y in enumerate((y0 + 0.5, c.y, y1 - 0.5)):
            stilt('Chata_A_Pale_K', V((x, y, zf - 1.2)), 500 + i * 3 + j)
    for x in (c.x - 6.5, c.x + 1.0, c.x + 6.5):
        stilt('Chata_A_Pale_K', V((x, y0 - 5.2, zf - 1.0)), 520 + int(x))
    for i, x in enumerate((x0 + 1, x1 - 1)):
        log('Chata_A_Pale_K', V((x, y0 + 0.5, 0.5)), V((x, y1 - 0.5, zf - 2.0)), 0.45, mat='belki', n=5, rng=rr)
    for y in (y0 + 0.5, c.y, y1 - 0.5):
        log('Chata_A_Pale_K', V((x0 - 1.5, y, zf - 1.4)), V((x1 + 1.5, y, zf - 1.4)), 0.65, mat='belki', n=5, rng=rr)
    # deck: house floor + front porch
    for (ax0, ax1, ay0, ay1) in ((x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0), (c.x - 8.0, c.x + 8.0, y0 - 6.5, y0 - 0.9)):
        box('Chata_A_Podloga_K', 'belki', ((ax0 + ax1) / 2, (ay0 + ay1) / 2, zf - 0.75), (ax1 - ax0, ay1 - ay0, 0.6))
        x = ax0
        while x < ax1 - 0.3:
            w = rr.uniform(1.0, 1.4)
            log('Chata_A_Podloga_K', V((x + w / 2, ay0 - rr.uniform(0, 0.4), zf - 0.15)),
                V((x + w / 2, ay1 + rr.uniform(0, 0.3), zf - 0.15)), w / 2, mat='kladka', n=5, jit=0.05, rng=rr)
            x += w
    # log walls: horizontal logs, corner ends jut out; door + window openings in the front wall
    r = 0.85
    step = 2 * r * 0.9
    wall_h = 12.0
    door_x = (c.x - 3.2, c.x + 3.2)
    win_x, win_z = (c.x + 6.5, c.x + 9.3), (zf + 5.4, zf + 8.6)
    k = 0
    z = zf + r
    while z < zf + wall_h:
        for (yy, front) in ((y0, True), (y1, False)):
            zz = z
            segs = [(x0 - 1.6 - rr.uniform(0, 0.4), x1 + 1.6 + rr.uniform(0, 0.4))]
            if front and zz < zf + 10.4:
                segs = [(segs[0][0], door_x[0]), (door_x[1], segs[0][1])]
            if front and win_z[0] < zz < win_z[1]:
                ns = []
                for s0, s1 in segs:
                    if s0 < win_x[0] < s1:
                        ns += [(s0, win_x[0]), (win_x[1], s1)]
                    else:
                        ns.append((s0, s1))
                segs = ns
            for s0, s1 in segs:
                log(P, V((s0, yy, zz)), V((s1, yy, zz)), r * rr.uniform(0.92, 1.08), mat='kora' if k % 2 else 'kora2',
                    n=6, seg=2, bend=0.12, rng=rr)
        for xx in (x0, x1):
            zz = z + step / 2
            if zz < zf + wall_h:
                log(P, V((xx, y0 - 1.6 - rr.uniform(0, 0.4), zz)), V((xx, y1 + 1.6 + rr.uniform(0, 0.4), zz)),
                    r * rr.uniform(0.92, 1.08), mat='kora2' if k % 2 else 'kora', n=6, seg=2, bend=0.12, rng=rr)
        z += step
        k += 1
    ztop = z
    # gables: stacked shortening logs
    ridge_h = 9.5
    zz = ztop
    while zz < ztop + ridge_h - 1.0:
        t = (zz - ztop) / ridge_h
        half = (D / 2 + 0.4) * (1 - t)
        for xx in (x0, x1):
            log(P, V((xx, c.y - half, zz)), V((xx, c.y + half, zz)), r, mat='kora', n=6, rng=rr)
        zz += step
    # door frame, interior glow, hide flap
    base = V((c.x, y0, zf))
    for sx in door_x:
        log(P, V((sx + (0.5 if sx < c.x else -0.5) * 0, y0 - 0.9, zf - 0.4)), V((sx, y0 - 0.9, zf + 11.2)), 1.0,
            mat='kora2', n=6, rng=rr)
    log(P, V((door_x[0] - 2.2, y0 - 1.1, zf + 10.9)), V((door_x[1] + 2.2, y0 - 1.1, zf + 10.6)), 1.1, mat='kora', n=6,
        rng=rr)
    q = y0 + 2.5
    poly('Wnetrze', 'wnetrze', [V((door_x[1], q, zf)), V((door_x[0], q, zf)), V((door_x[0], q, zf + 10.2)),
                                V((door_x[1], q, zf + 10.2))])
    for sx in door_x:
        poly('Wnetrze', 'spod', [V((sx, y0 - 0.2, zf)), V((sx, q, zf)), V((sx, q, zf + 10.2)), V((sx, y0 - 0.2, zf + 10.2))])
    light(V((c.x, y0 + 1.2, zf + 4.5)), 3000, (1.0, 0.55, 0.25), 22)
    light(V((c.x, y0 - 3.0, zf + 9.0)), 1200, (1.0, 0.6, 0.3), 14)
    # rolled hide above the door + one hanging side
    log('Chata_A', V((door_x[0] - 0.3, y0 - 1.9, zf + 9.6)), V((c.x + 0.8, y0 - 1.9, zf + 9.4)), 0.7, mat='skora2',
        end='skora', n=6, rng=rr)
    for j in range(3):
        za, zb = zf + 9.4 - j * 3.1, zf + 9.4 - (j + 1) * 3.1
        poly('Chata_A', 'skora', [V((c.x + 0.8, y0 - 1.7 - 0.2 * (j % 2), za)), V((door_x[1] + 0.2, y0 - 1.75, za)),
                                  V((door_x[1] + 0.2, y0 - 1.75, zb)), V((c.x + 1.0, y0 - 1.9 + 0.2 * (j % 2), zb))])
    # window (glowing slit with a crude shutter prop)
    wq = y0 + 1.2
    poly('Wnetrze', 'wnetrze', [V((win_x[1], wq, win_z[0])), V((win_x[0], wq, win_z[0])), V((win_x[0], wq, win_z[1])),
                                V((win_x[1], wq, win_z[1]))])
    light(V(((win_x[0] + win_x[1]) / 2, y0 - 1.0, (win_z[0] + win_z[1]) / 2)), 500, (1.0, 0.58, 0.28), 10)
    log('Chata_A', V((win_x[0] - 0.5, y0 - 1.0, win_z[1] + 0.9)), V((win_x[0] - 1.8, y0 - 4.0, zf + 0.3)), 0.25,
        mat='belki', n=4, rng=rr)
    box('Chata_A', 'kora2', (win_x[0] - 0.2, y0 - 2.4, win_z[0] + 1.2), (3.2, 0.5, 3.6), (0.55, 0, 0.1))
    # turf gable roof (ridge along x), sagging, ragged eaves
    ov = 3.0
    rx0, rx1 = x0 - ov - 1.0, x1 + ov + 1.0
    z_e = ztop - 1.4
    z_r = ztop + ridge_h
    hy = D / 2 + ov
    nx, ny = 10, 4
    for side in (-1, 1):
        grid = []
        for j in range(ny + 1):
            t = j / ny
            row = []
            for i in range(nx + 1):
                u = i / nx
                xx = rx0 + (rx1 - rx0) * u
                sag = -0.9 * math.sin(math.pi * u) * (0.3 + 0.7 * t)
                yy = c.y + side * hy * (1 - t)
                zz = z_e + (z_r - z_e) * t + sag + (0.4 * noise.noise(V((u * 4, t * 3, side * 5.0))) if 0 < j < ny else 0)
                if j == 0:
                    yy += side * rr.uniform(-0.8, 0.5)
                    zz += rr.uniform(-0.3, 0.2)
                if i in (0, nx):
                    xx += (-1 if i == 0 else 1) * rr.uniform(-0.6, 0.3)
                row.append(V((xx, yy, zz)))
            grid.append(row)
        for j in range(ny):
            for i in range(nx):
                m = 'trawa2' if noise.noise(V((i * 0.6, j * 0.8, side * 3.0))) > 0.15 else 'trawa'
                f = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
                poly('Chata_A_Dach', m, f if side < 0 else f[::-1])
        th = 1.6
        rim = [p - V((0, 0, th)) for p in grid[0]]
        for i in range(nx):
            f = [rim[i], rim[i + 1], grid[0][i + 1], grid[0][i]]
            poly('Chata_A_Dach', 'ziemia', f if side < 0 else f[::-1])
            f = [V((rim[i].x, c.y, z_r - th)), V((rim[i + 1].x, c.y, z_r - th)), rim[i + 1], rim[i]]
            poly('Chata_A_Dach', 'spod', f if side < 0 else f[::-1])
        for i, edge in ((0, -1), (nx, 1)):
            col = [grid[j][i] for j in range(ny + 1)]
            f = [p for p in col] + [V((col[-1].x, col[-1].y, col[-1].z - th)), V((col[0].x, col[0].y, col[0].z - th))]
            poly('Chata_A_Dach', 'ziemia', f if (edge * side) < 0 else f[::-1])
        for i in range(nx + 1):
            if rr.random() < 0.5:
                p = rim[i]
                L = rr.uniform(0.8, 2.2)
                poly('Chata_A_Dach', 'trawa', [p + V((0.9, 0, 0)), p - V((0.9, 0, 0)), p + V((0, side * 0.2, -L))])
    # ridge log + crossed ridge poles at the gable ends
    log('Chata_A_Dach', V((rx0 - 0.5, c.y, z_r + 0.2)), V((rx1 + 0.5, c.y, z_r + 0.2)), 0.75, mat='kora2', n=6,
        seg=3, bend=0.5, rng=rr)
    for xx in (rx0 + 0.6, rx1 - 0.6):
        for sd in (-1, 1):
            log('Chata_A_Dach', V((xx, c.y + sd * 2.0, z_r - 1.4)), V((xx, c.y - sd * 2.6, z_r + 3.4)), 0.42, n=5, rng=rr)
    # smoke hood on the ridge
    hx = c.x - 4.0
    for sx in (-1.4, 1.4):
        for sy in (-1.2, 1.2):
            log('Chata_A_Dach', V((hx + sx, c.y + sy, z_r - 0.6)), V((hx + sx, c.y + sy, z_r + 2.6)), 0.28, n=4, rng=rr)
    for sd in (-1, 1):
        poly('Chata_A_Dach', 'trawa', [V((hx - 2.6, c.y + sd * 2.6, z_r + 2.0)), V((hx + 2.6, c.y + sd * 2.6, z_r + 2.0)),
                                       V((hx + 2.6, c.y, z_r + 3.4)), V((hx - 2.6, c.y, z_r + 3.4))][::(1 if sd < 0 else -1)])
    SMOKE.append(V((hx, c.y, z_r + 3.0)))
    # horned skull trophy over the door
    skull('Trofeum', V((c.x, y0 - 1.6, zf + 12.6)), 1.25)
    # firewood stack + hides on the porch
    for k in range(4):
        for j in range(3 - k // 2):
            yy = y0 - 2.5 - j * 1.4
            log('Chata_A', V((c.x - 7.2, yy, zf + 0.6 + k * 1.15)), V((c.x - 4.5, yy, zf + 0.6 + k * 1.15)), 0.6,
                mat='kora2', n=6, rng=rr)


def skull(part, c, s):
    """Big horned beast skull (animal bone, no blood)."""
    rock(part, c, (1.9 * s, 1.6 * s, 1.5 * s), 901, top=None, side='kosc', sub=1)
    box(part, 'kosc', c + V((0, -2.0 * s, -0.7 * s)), (1.7 * s, 2.8 * s, 1.3 * s), (0.25, 0, 0))
    box(part, 'kosc2', c + V((0, -2.9 * s, -1.6 * s)), (1.4 * s, 1.6 * s, 0.6 * s), (0.2, 0, 0))
    for sx in (-1, 1):
        rock(part, c + V((sx * 0.95 * s, -1.25 * s, 0.25 * s)), (0.5 * s, 0.35 * s, 0.45 * s), 902 + sx, top=None,
             side='oczodol', sub=0)
        pts = []
        for k in range(6):
            t = k / 5
            pts.append(c + V((sx * (1.4 + 3.2 * t) * s, (0.2 - 1.4 * t * t) * s, (0.6 + 2.2 * t - 1.6 * t * t) * s)))
        tube(part, 'kosc2', pts, lambda t: (0.6 * (1 - t) + 0.08) * s, n=5)


# ------------------------------------------------------------------------------------------------- walkways
def walkway(part, pts, w, seed, post_every=6.0, rails=(), cleat=False):
    """Wide log walkway along polyline pts (x, y, z): crosswise logs on two stringers, posts into the bog."""
    rr = random.Random(seed)
    pts = [V(p) for p in pts]
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        hd = V((d.x, d.y, 0))
        L = hd.length
        f = hd / L
        s = V((-f.y, f.x, 0))
        n = max(2, int(L / 1.22))
        for i in range(n + 1):
            t = i / n
            p = a.lerp(b, t)
            yaw = rr.uniform(-0.06, 0.06)
            ss = (s + f * yaw).normalized()
            hw = w / 2 + rr.uniform(-0.5, 0.6)
            log(part, p - ss * hw, p + ss * (w / 2 + rr.uniform(-0.5, 0.6)), 0.5 * rr.uniform(0.9, 1.1),
                mat='kladka' if i % 3 else 'kora', n=5, jit=0.05, rng=rr)
        for sg in (-1, 1):
            o = s * sg * (w / 2 - 0.7) - V((0, 0, 0.85))
            log(part, a + o - f * 0.6, b + o + f * 0.6, 0.55, mat='belki', n=4, rng=rr)
        m = max(1, int(L / post_every))
        for i in range(m + 1):
            p = a.lerp(b, i / m)
            if p.z < 1.0 and p.z > ISL - 0.5 and i in (0, m):
                continue
            for sg in (-1, 1):
                q = p + s * sg * (w / 2 - 0.4)
                tall = rr.random() < 0.35
                log(part, V((q.x + rr.uniform(-0.3, 0.3), q.y + rr.uniform(-0.3, 0.3), -3.0)),
                    q + V((0, 0, 2.4 if tall else -0.2)), 0.55, mat='pal', n=4, seg=2, bend=0.2, rng=rr)
                if tall and rr.random() < 0.5:
                    rock(part.replace('_K', ''), q + V((0, 0, 2.7)), (0.5, 0.45, 0.35), int(q.x * 13 + q.y), top=None,
                         side='kosc', sub=0)


def torch(part, base, h, seed):
    rr = random.Random(seed)
    base = V(base)
    top = base + V((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), h))
    log(part, base - V((0, 0, 1.0)), top, 0.38, mat='kora2', n=4, rng=rr)
    for k in range(3):
        a = 2 * math.pi * k / 3
        log(part, top + V((0.25 * math.cos(a), 0.25 * math.sin(a), -0.3)),
            top + V((0.85 * math.cos(a), 0.85 * math.sin(a), 1.1)), 0.13, mat='belki', n=3, rng=rr)
    tube(part, 'plomien', [top + V((0, 0, 0.3)), top + V((0.1, 0, 1.4)), top + V((0.25, 0.1, 2.6))],
         lambda t: 0.7 * (1 - t) + 0.03, n=5)
    tube(part, 'ogien', [top + V((0, 0, 0.4)), top + V((0.1, 0, 1.6))], lambda t: 0.4 * (1 - t) + 0.02, n=4)
    light(top + V((0, 0, 1.4)), 1800, (1.0, 0.55, 0.25), 18)


def deck_pt(c, r, zf, toward):
    """Point on the edge of a lodge's round deck facing `toward` (x, y)."""
    d = V((toward[0] - c.x, toward[1] - c.y, 0)).normalized()
    p = V((c.x, c.y, zf + 0.2)) + d * (r + 1.0)
    return (p.x, p.y, p.z)


def build_walkways():
    # entry spine from the south shore to the plaza; branches west (F) and east (G) leave it over the water
    walkway('Kladka_Wejscie_K', [(0.0, -55.0, 2.3), (-0.5, -42.0, 2.3), (-0.8, -31.0, 2.2), (-1.0, -18.5, ISL + 0.5)],
            6.5, 11)
    walkway('Kladka_F_K', [(-3.0, -37.5, 2.3), (-17.0, -36.0, 2.5), deck_pt(F_C, F_R, F_F, (-26, -30))], 5.5, 16)
    walkway('Kladka_G_K', [(2.6, -45.0, 2.3), (17.0, -44.0, 2.5), deck_pt(G_C, G_R, G_F, (24, -38))], 5.5, 17)
    # F north to the west mud bank under lodge B (closes the west loop)
    walkway('Kladka_FB_K', [deck_pt(F_C, F_R, F_F, (-40, 0)), (-38.5, -4.0, ISL + 0.5)], 5.5, 18, post_every=4)
    # ramp from the plaza up to the longhouse porch
    walkway('Kladka_A_K', [(0.0, 8.0, ISL + 0.4), (0.0, 16.5, A_F + 0.2)], 6.5, 12, post_every=4)
    # ramp from the plaza east to lodge C
    walkway('Kladka_C_K', [(17.0, -5.0, ISL + 0.4), (24.0, -4.0, 3.6), deck_pt(C_C, C_R, C_F, (0, -3))], 6.0, 13,
            post_every=4)
    # high walkway: longhouse porch -> lodge E -> lodge C (the east loop, over open water)
    walkway('Kladka_AE_K', [(8.6, 17.5, A_F + 0.2), (17.0, 16.5, A_F + 0.4), deck_pt(E_C, E_R, E_F, (17, 17))], 5.5, 14)
    walkway('Kladka_EC_K', [deck_pt(E_C, E_R, E_F, (39, 0)), deck_pt(C_C, C_R, C_F, (35, 30))], 5.5, 19)
    # steep log stair from lodge B down to the plaza, B over to lodge D, D ramp down to the plaza
    ba = deck_pt(B_C, B_R, B_F, (0, -2))
    walkway('Kladka_B_K', [ba, (-18.5, 0.5, ISL + 0.5)], 5.5, 15, post_every=4)
    walkway('Kladka_BD_K', [deck_pt(B_C, B_R, B_F, (-30, 33)), deck_pt(D_C, D_R, D_F, (-38, 6))], 5.5, 20)
    walkway('Kladka_D_K', [deck_pt(D_C, D_R, D_F, (-17, 13)), (-19.0, 13.5, 3.4), (-16.0, 5.0, ISL + 0.4)], 6.0, 21,
            post_every=4)
    # torches
    tp = [(-4.2, -54.0, 2.6), (3.6, -54.0, 2.6), (-4.6, -32.0, 2.6), (-5.0, -19.0, ISL),
          (-6.6, 17.0, A_F), (-17.5, -33.2, 2.6), (17.0, -41.0, 2.6), (-21.0, 7.0, ISL)]
    for (c, r, zf, a) in ((B_C, B_R, B_F, -0.3), (C_C, C_R, C_F, 2.6), (D_C, D_R, D_F, -0.3), (E_C, E_R, E_F, -2.0),
                          (F_C, F_R, F_F, 0.75), (G_C, G_R, G_F, 2.6)):
        tp.append((c.x + (r + 0.7) * math.cos(a), c.y + (r + 0.7) * math.sin(a), zf))
    for k, p in enumerate(tp):
        torch('Pochodnie', p, 3.0 if p[2] < 2 and k > 7 else (5.5 if p[2] < 3 else 4.5), 600 + k)


# ------------------------------------------------------------------------------------------------- props
def fish(part, top, L, yaw, seed):
    """Big fish hung by the gills, head up: deep body (dark back, pale belly), forked tail at the bottom, dorsal fin."""
    d = V((math.cos(yaw), math.sin(yaw), 0))   # dorsal direction (fish hangs with its back to one side)
    s = V((-d.y, d.x, 0))
    # (radius, height, dorsal offset): blunt head at the top, deep belly, thin tail stalk
    prof = [(0.0, 0.0, 0.0), (0.62, -0.12, 0.0), (1.0, -0.34, 0.05), (0.8, -0.58, 0.04), (0.22, -0.8, 0.0)]
    n = 6
    rings = []
    for r, zz, off in prof:
        rings.append([top + V((0, 0, zz * L)) + d * (off * L + r * L * 0.27 * math.cos(2 * math.pi * k / n))
                      + s * (r * L * 0.1 * math.sin(2 * math.pi * k / n)) for k in range(n)])
    for i in range(len(prof) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            back = math.cos(2 * math.pi * (k + 0.5) / n) > 0.3
            poly(part, 'ryba_g' if back else 'ryba', [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    poly(part, 'ryba', list(reversed(rings[-1])))
    # forked tail
    t0 = top + V((0, 0, -0.78 * L))
    tail = [t0, t0 + d * 0.3 * L + V((0, 0, -0.32 * L)), t0 + V((0, 0, -0.16 * L)), t0 - d * 0.3 * L + V((0, 0, -0.32 * L))]
    poly(part, 'pletwa', tail)
    poly(part, 'pletwa', tail[::-1])
    # dorsal fin
    m = top + V((0, 0, -0.3 * L)) + d * 0.2 * L
    fin = [m, m + d * 0.16 * L + V((0, 0, -0.05 * L)), m + V((0, 0, -0.3 * L))]
    poly(part, 'pletwa', fin)
    poly(part, 'pletwa', fin[::-1])
    # eye
    box(part, 'oczodol', top + V((0, 0, -0.1 * L)) + d * 0.05 * L, (0.16 * L, 0.22 * L, 0.06 * L), (0, 0, yaw + 1.5708))
    tube(part, 'rzemien', [top + V((0, 0, -0.05 * L)), top + V((0, 0, 0.9))], lambda t: 0.07, n=3)


def fish_rack(part, c, yaw, L, H, seed, nfish=6):
    rr = random.Random(seed)
    c = V(c)
    f = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-f.y, f.x, 0))
    tops = []
    for e in (-1, 1):
        e0 = c + f * e * L / 2
        top = e0 + V((0, 0, H))
        for sg in (-1, 1):
            log(part, e0 + s * sg * 2.2 - V((0, 0, 0.8)), top + s * sg * -0.5 + V((0, 0, 0.6)), 0.35, mat='kora2', n=5,
                rng=rr)
        tops.append(top)
    log(part, tops[0] - f * 1.2, tops[1] + f * 1.2, 0.33, mat='kora', n=5, seg=2, bend=0.25, rng=rr)
    for sg in (-1, 1):
        a = c - f * L / 2 + s * sg * 1.2 + V((0, 0, H * 0.55))
        log(part, a, a + f * L, 0.24, mat='kora', n=4, seg=2, bend=0.15, rng=rr)
    for k in range(nfish):
        t = (k + 0.5) / nfish
        p = tops[0].lerp(tops[1], t) - V((0, 0, 1.2))
        fish(part, p + s * rr.uniform(-0.2, 0.2), rr.uniform(5.4, 6.6), yaw + rr.uniform(-0.3, 0.3),
             seed * 10 + k)
    for k in range(nfish - 3):
        t = (k + 1) / (nfish - 1)
        for sg in (-1, 1):
            p = c - f * L / 2 + f * L * t + s * sg * 1.2 + V((0, 0, H * 0.55 - 0.9))
            fish(part, p, rr.uniform(2.6, 3.4), yaw + rr.uniform(-0.5, 0.5), seed * 10 + 50 + k * 2 + sg)


def antler(part, base, out, up, size, seed):
    rr = random.Random(seed)
    out, up = V(out).normalized(), V(up).normalized()
    P = []
    for k in range(7):
        t = k / 6
        P.append(base + out * (size * (0.95 * t)) + up * (size * (0.9 * math.sin(t * 1.9))))
    tube(part, 'kosc2', P, lambda t: size * (0.11 * (1 - t) + 0.035), n=5)
    for k, t in enumerate((0.25, 0.5, 0.72, 0.9)):
        i = t * 6
        p = P[int(i)].lerp(P[min(int(i) + 1, 6)], i - int(i))
        tip = p + up * size * rr.uniform(0.35, 0.55) + out * size * rr.uniform(-0.1, 0.18)
        tube(part, 'kosc2', [p, p.lerp(tip, 0.5) + out * size * 0.05, tip], lambda t: size * (0.06 * (1 - t) + 0.02), n=4)


def build_totem():
    P = 'Totem_K'
    c = V((-14.0, -13.0, ISL))
    z = c.z - 0.5
    sizes = ((3.0, 2.6, 2.0), (2.4, 2.2, 1.8), (2.0, 1.8, 1.6), (1.5, 1.4, 1.3))
    tops = []
    for k, (sx, sy, sz) in enumerate(sizes):
        z += sz
        cc = c + V((0.25 * math.sin(k * 2.1), 0.2 * math.cos(k * 1.7), z - c.z))
        rock(P, cc, (sx, sy, sz), 700 + k, top='mech', side='kamien2' if k % 2 else 'kamien', sub=1, nz=0.75)
        z += sz * 0.75
        tops.append(cc)
    top = tops[-1] + V((0, 0, 1.0))
    # big antler pair crowning the stack + smaller pair wedged lower
    for sg in (-1, 1):
        antler('Totem', top + V((sg * 0.6, 0, 0)), (sg, -0.15, 0.2), (0, 0.1, 1), 6.0, 710 + sg)
        antler('Totem', tops[1] + V((sg * 2.0, -0.6, 0.6)), (sg, -0.4, -0.1), (0, 0, 1), 3.4, 720 + sg)
    # hanging strings of fish bones and teeth
    rr = random.Random(73)
    for sg in (-1, 1):
        a = top + V((sg * 3.2, -0.5, 2.2))
        tube('Totem', 'rzemien', [a, a + V((0, 0, -4.0))], lambda t: 0.06, n=3)
        for j in range(4):
            box('Totem', 'kosc', a + V((0, 0, -1.0 - j * 0.85)), (0.3, 0.3, 0.6), (0, 0.3 * j, rr.uniform(0, 3)))
    # glowing fungus at the base
    fungus('Grzyby', c + V((2.2, -1.6, 0.0)), 5, 74)
    fungus('Grzyby', c + V((-2.6, 0.8, 0.0)), 3, 75)


def fungus(part, c, n, seed, scale=1.0):
    rr = random.Random(seed)
    c = V(c)
    for k in range(n):
        p = c + V((rr.uniform(-1.2, 1.2), rr.uniform(-1.2, 1.2), 0)) * scale
        h = rr.uniform(0.6, 1.8) * scale
        log(part, p - V((0, 0, 0.2)), p + V((0, 0, h)), 0.16 * scale, mat='grzyb_n', end='grzyb_n', n=4, rng=rr)
        lathe(part, [(0.05, 0.0), (0.8 * scale * rr.uniform(0.8, 1.2), 0.15), (0.01, 0.6 * scale)],
              p + V((0, 0, h - 0.1)), 6, lambda i: 'grzyb')
    light(c + V((0, 0, 1.5 * scale)), 350 * scale, (0.45, 1.0, 0.9), 12)


def shelf_fungus(part, p, face, seed):
    rr = random.Random(seed)
    face = V(face).normalized()
    s = V((-face.y, face.x, 0))
    for k in range(3):
        q = V(p) + V((0, 0, k * 0.7)) + s * rr.uniform(-0.4, 0.4)
        pts = [q + s * 0.9, q + s * 0.4 + face * 0.9, q - s * 0.4 + face * 0.9, q - s * 0.9]
        poly(part, 'grzyb', pts + [q])
        poly(part, 'grzyb', ([q] + pts[::-1]))


def build_bones():
    """Ribcage of a huge beast sunk in the bog beside lodge C (animal bones, weathered, no blood)."""
    P = 'Kosci_K'
    c = V((21.0, -21.5, 0))
    yaw = -0.12
    f = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-f.y, f.x, 0))
    spine = [c + f * (k * 2.6 - 8) + V((0, 0, 7.0 - 0.06 * (k - 3) ** 2)) for k in range(7)]
    for k, p in enumerate(spine):
        rock(P, p, (1.1, 0.9, 0.9), 800 + k, top=None, side='kosc2' if k % 2 else 'kosc', sub=0, rot=yaw)
        box(P, 'kosc', p + V((0, 0, 1.1)), (0.5, 0.35, 1.4), (0, 0, yaw))
    tube(P, 'kosc2', spine, lambda t: 0.45, n=5)
    for k in range(1, 6):
        p = spine[k]
        L = 1.0 - 0.1 * abs(k - 3)
        for sg in (-1, 1):
            pts = []
            for j in range(6):
                t = j / 5
                pts.append(p + s * sg * (6.5 * L * math.sin(t * 1.9)) + V((0, 0, -9.0 * L * t * t + 1.5 * t)) - f * (1.2 * t))
            tube(P, 'kosc', pts, lambda t: 0.55 * (1 - t) + 0.2, n=5)
    # skull half-sunk at the front end
    skull('Kosci', spine[-1] + f * 4.2 + V((0, 0, -4.2)), 1.8)
    shelf_fungus('Grzyby', spine[2] + V((0, 0, -0.4)) + s * 1.0, s, 81)


def canoe(part, c, yaw, L=13.0, Wd=3.2, Hd=1.8):
    c = V(c)
    f = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-f.y, f.x, 0))
    nu, nv = 8, 5
    outer, inner = [], []
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        w = Wd / 2 * (math.sqrt(max(0.0, 1 - u ** 4)) * 0.85 + 0.15)
        h = Hd * (0.75 + 0.25 * u * u)
        ro, ri = [], []
        for j in range(nv + 1):
            a = math.pi * j / nv
            ro.append(c + f * (u * L / 2) + s * (math.cos(a) * w) + V((0, 0, -math.sin(a) * h + 0.25 * u * u)))
            ri.append(c + f * (u * L / 2 * 0.92) + s * (math.cos(a) * w * 0.78) +
                      V((0, 0, -math.sin(a) * h * 0.7 + 0.25 * u * u)))
        outer.append(ro)
        inner.append(ri)
    for i in range(nu):
        for j in range(nv):
            poly(part, 'kora2', [outer[i][j], outer[i + 1][j], outer[i + 1][j + 1], outer[i][j + 1]][::-1])
            poly(part, 'czolo', [inner[i][j], inner[i + 1][j], inner[i + 1][j + 1], inner[i][j + 1]])
    for i in range(nu):
        for j in (0, nv):
            f4 = [outer[i][j], outer[i + 1][j], inner[i + 1][j], inner[i][j]]
            poly(part, 'kora', f4 if j == 0 else f4[::-1])
    for i in (0, nu):
        for j in range(nv):
            f4 = [outer[i][j], outer[i][j + 1], inner[i][j + 1], inner[i][j]]
            poly(part, 'kora', f4 if i == 0 else f4[::-1])
    # paddle lying across
    tube(part, 'kladka', [c - f * 3.0 + s * 1.0 + V((0, 0, 0.1)), c + f * 2.4 - s * 0.6 + V((0, 0, 0.2))],
         lambda t: 0.16, n=4)
    box(part, 'kladka', c + f * 3.2 - s * 0.75 + V((0, 0, 0.2)), (2.0, 0.9, 0.15), (0, 0, yaw - 0.1))


def eel_trap(part, mouth, axis, L, seed):
    """Woven funnel basket (wicker cone with darker hoops)."""
    rr = random.Random(seed)
    mouth = V(mouth)
    axis = V(axis).normalized()
    end = mouth + axis * L
    log(part, mouth, end, 1.2, mat='wiklina', end='wiklina2', r2=0.35, n=7, seg=2, jit=0.03, rng=rr)
    for t in (0.0, 0.5):
        p = mouth.lerp(end, t)
        r = 1.2 + (0.35 - 1.2) * t
        log(part, p - axis * 0.12, p + axis * 0.12, r + 0.1, mat='wiklina2', end='wiklina2', n=7, jit=0.0, rng=rr)


def skull_pole(part, base, h, seed, s=0.75):
    """Tall stake with an animal skull on top and a rope of fish bones (trophy marker round the plaza)."""
    rr = random.Random(seed)
    base = V(base)
    top = base + V((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), h))
    log(part + '_K', base - V((0, 0, 1.0)), top, 0.42, mat='kora2', n=5, rng=rr)
    rock(part, top + V((0, 0, 0.9 * s)), (1.6 * s, 1.4 * s, 1.2 * s), seed, top=None, side='kosc', sub=0)
    box(part, 'kosc2', top + V((0, -1.7 * s, 0.4 * s)), (1.2 * s, 2.2 * s, 0.9 * s), (0.2, 0, 0))
    for sx in (-1, 1):
        rock(part, top + V((sx * 0.7 * s, -1.0 * s, 1.1 * s)), (0.38 * s, 0.3 * s, 0.32 * s), seed + sx, top=None,
             side='oczodol', sub=0)
        tube(part, 'kosc2', [top + V((sx * 1.2 * s, 0, 1.4 * s)), top + V((sx * 2.6 * s, 0.3 * s, 2.6 * s)),
                             top + V((sx * 2.9 * s, -0.4 * s, 3.8 * s))], lambda t: (0.4 * (1 - t) + 0.06) * s, n=4)
    tube(part, 'rzemien', [top + V((0.35, 0, -0.6)), top + V((0.6, 0.1, -3.2))], lambda t: 0.06, n=3)
    for j in range(3):
        box(part, 'kosc', top + V((0.6, 0.1, -1.3 - j * 0.7)), (0.25, 0.25, 0.5), (0, 0.4 * j, rr.uniform(0, 3)))


def trophy_rack(part, c, yaw, L, H, seed):
    """Big log gallows north-west of the cauldron hung with antler racks and beast skulls (hunting trophies)."""
    rr = random.Random(seed)
    c = V(c)
    f = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-f.y, f.x, 0))
    tops = []
    for e in (-1, 1):
        b0 = c + f * e * L / 2
        log(part + '_K', b0 - V((0, 0, 1.0)), b0 + V((0, 0, H + 0.8)), 0.8, mat='kora', n=6, rng=rr)
        for sg in (-1, 1):   # raking braces
            log(part + '_K', b0 + s * sg * 2.6 - V((0, 0, 0.6)), b0 + V((0, 0, H * 0.6)), 0.35, mat='belki', n=4, rng=rr)
        tops.append(b0 + V((0, 0, H)))
    log(part + '_K', tops[0] - f * 1.6, tops[1] + f * 1.6, 0.75, mat='kora2', n=6, seg=2, bend=0.3, rng=rr)
    # trophies: a skull with antlers in the middle, two horned skulls either side, antler bundles at the ends
    skull(part, c + V((0, 0, H - 2.2)) - s * 0.9, 1.0)
    for sg in (-1, 1):
        antler(part, c + V((sg * 0.6, 0, H - 1.0)).lerp(c + V((0, 0, H - 1.0)), 0.0) + f * sg * 0.8 - s * 0.6,
               f * sg + V((0, 0, 0.2)), V((0, 0, 1)), 4.4, seed + sg)
        for j in range(3):
            q = c + f * sg * (L / 2 - 1.4) + V((0, 0, H - 0.6)) - s * 0.5
            tube(part, 'kosc2', [q, q + V((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), -2.4 - j * 0.6))],
                 lambda t: 0.16 * (1 - t) + 0.05, n=4)
    # a pile of old bones at its foot
    for k in range(5):
        a = rr.uniform(0, 6.28)
        p = c + V((rr.uniform(-L / 2, L / 2), 0, 0)) * 0.8 + V((math.cos(a), math.sin(a), 0)) * 0.6
        tube(part, 'kosc', [p + V((0, 0, 0.25)), p + V((math.cos(a) * 2.4, math.sin(a) * 2.4, 0.35))],
             lambda t: 0.22, n=4)


def roast_spit(part, c, yaw, seed):
    """Small fire with a whole giant fish turning on a log spit (second cooking spot on the plaza)."""
    rr = random.Random(seed)
    c = V(c)
    f = V((math.cos(yaw), math.sin(yaw), 0))
    for k in range(7):
        a = 2 * math.pi * k / 7
        rock(part + '_K', c + V((3.0 * math.cos(a), 3.0 * math.sin(a), 0.2)), (0.9, 0.8, 0.6), seed + k, top=None,
             side='kamien2', sub=0)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.3
        log(part, c + V((2.2 * math.cos(a), 2.2 * math.sin(a), 0.3)), c + V((0.4 * math.cos(a), 0.4 * math.sin(a), 0.9)),
            0.38, mat='kora2', n=5, rng=rr)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 1.0
        b0 = c + V((0.6 * math.cos(a), 0.6 * math.sin(a), 0.5))
        tube(part, 'plomien', [b0, b0 + V((0, 0, 1.2)), b0 + V((0.2, 0.1, 2.3))], lambda t: 0.7 * (1 - t) + 0.03, n=5)
    tube(part, 'ogien', [c + V((0, 0, 0.5)), c + V((0, 0, 1.8))], lambda t: 0.6 * (1 - t) + 0.02, n=4)
    light(c + V((0, 0, 3.0)), 3000, (1.0, 0.52, 0.22), 24)
    # forked uprights + spit
    for sg in (-1, 1):
        b0 = c + f * sg * 4.2
        log(part + '_K', b0 - V((0, 0, 0.8)), b0 + V((0, 0, 4.6)), 0.4, mat='kora2', n=5, rng=rr)
        for sd in (-1, 1):
            log(part, b0 + V((0, 0, 4.2)), b0 + V((0, sd * 0.9, 5.4)), 0.2, mat='kora2', n=4, rng=rr)
    log(part, c - f * 5.4 + V((0, 0, 4.6)), c + f * 5.4 + V((0, 0, 4.6)), 0.25, mat='belki', n=5, rng=rr)
    log(part, c + f * 5.4 + V((0, 0, 4.6)), c + f * 5.4 + V((0, 1.6, 3.4)), 0.18, mat='belki', n=4, rng=rr)
    # the fish lies along the spit (reuse the hanging-fish body, turned on its side)
    s = V((-f.y, f.x, 0))
    L = 6.6
    head = c + f * (L * 0.48) + V((0, 0, 4.6))
    prof = [(0.0, 0.0), (0.62, 0.12), (1.0, 0.34), (0.8, 0.58), (0.22, 0.8)]
    n = 6
    rings = []
    for r, t in prof:
        rings.append([head - f * (t * L) + V((0, 0, 1)) * (r * L * 0.25 * math.cos(2 * math.pi * k / n))
                      + s * (r * L * 0.11 * math.sin(2 * math.pi * k / n)) for k in range(n)])
    for i in range(len(prof) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            top = math.cos(2 * math.pi * (k + 0.5) / n) > 0.3
            poly(part, 'ryba_g' if top else 'ryba', [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    t0 = head - f * (0.8 * L)
    tail = [t0, t0 - f * 0.32 * L + V((0, 0, 0.3 * L)), t0 - f * 0.16 * L, t0 - f * 0.32 * L - V((0, 0, 0.3 * L))]
    poly(part, 'pletwa', tail)
    poly(part, 'pletwa', tail[::-1])


def build_props():
    fish_rack('Suszarnia_1_K', (8.5, -13.5, ISL), 0.25, 9.0, 8.0, 31, 5)
    fish_rack('Suszarnia_2_K', (14.0, 8.5, ISL), -0.5, 6.0, 7.0, 32, 4)
    # trophy area NW of the cauldron + skull poles marking the plaza
    trophy_rack('Trofea', (-9.0, 10.5, ISL), 0.05, 9.0, 9.5, 41)
    for k, (x, y) in enumerate(((-17.5, -6.0), (14.5, -13.0), (6.5, 12.5), (-19.0, 9.5))):
        skull_pole('Pal_trofeum', (x, y, ISL), 7.0 + (k % 2) * 1.5, 1000 + k * 7)
    roast_spit('Rozen', (13.0, 0.5, ISL), 0.3, 1100)
    canoe('Lodz', (7.0, -30.0, 0.35), 1.45)
    tube('Lodz', 'rzemien', [(5.6, -35.8, 0.9), (4.4, -36.6, 1.6), (2.8, -36.8, 2.0)], lambda t: 0.1, n=3)
    # eel traps hanging from the entry walkway, the G branch and the E-C walkway; two lying on the plaza
    for k, (top, mouth, ax) in enumerate((((-3.6, -48.0, 2.0), (-6.0, -47.0, -0.4), (-1, 0.15, -0.35)),
                                          ((-3.8, -26.0, 1.9), (-6.2, -25.5, -0.2), (-1, -0.25, -0.3)),
                                          ((12.0, -41.5, 2.0), (12.5, -38.6, -0.2), (0.2, 1, -0.3)),
                                          ((39.0, 13.0, 4.0), (41.8, 13.6, 0.0), (1, 0.2, -0.3)))):
        eel_trap('Wiersze', mouth, ax, 4.6, 90 + k)
        tube('Wiersze', 'rzemien', [V(top), V(top).lerp(V(mouth), 0.5) + V((0, 0, -0.4)), V(mouth) + V((0, 0, 1.0))],
             lambda t: 0.08, n=3)
    eel_trap('Wiersze', (-21.5, -4.0, ISL + 1.1), (0.8, 0.6, 0.05), 4.2, 95)
    # drying hide on a pole frame by lodge B
    hc = V((-28.5, 10.5, ISL))
    rr = random.Random(97)
    for sx in (-2.6, 2.6):
        log('Skora_rama', hc + V((sx, 0, -0.6)), hc + V((sx * 1.1, 0.3, 7.5)), 0.3, mat='kora2', n=5, rng=rr)
    for zz in (1.0, 6.8):
        log('Skora_rama', hc + V((-3.4, 0, zz)), hc + V((3.4, 0.2, zz)), 0.26, mat='kora2', n=5, rng=rr)
    hide = [hc + V((-2.0, 0.1, 1.6)), hc + V((-0.2, 0.15, 1.3)), hc + V((2.0, 0.1, 1.7)), hc + V((2.2, 0.1, 4.2)),
            hc + V((1.8, 0.1, 6.3)), hc + V((0.0, 0.15, 6.0)), hc + V((-1.9, 0.1, 6.2)), hc + V((-2.3, 0.1, 4.0))]
    ctr = hc + V((0, 0.25, 4.0))
    for k in range(8):
        poly('Skora_rama', 'skora', [hide[k], hide[(k + 1) % 8], ctr])
        poly('Skora_rama', 'skora2', [hide[(k + 1) % 8], hide[k], ctr])
    for p in hide:
        tube('Skora_rama', 'rzemien', [p, p + (p - ctr).normalized() * 0.9], lambda t: 0.05, n=3)
    # firewood stack under lodge B (hidden stash reached by walking under the hut)
    for k in range(3):
        for j in range(4 - k):
            log('Chata_B_Drewno_K', V((-44.0 + j * 1.25 + k * 0.6, 8.0, ISL + 0.5 + k * 1.05)),
                V((-44.0 + j * 1.25 + k * 0.6, 12.0, ISL + 0.5 + k * 1.05)), 0.6, mat='kora2', n=6, rng=rr)
    # glowing fungus on stilts near the waterline, patches under lodge B and by the totem
    for k, (c, r, a) in enumerate(((C_C, C_R, 3.6), (E_C, E_R, -2.3), (D_C, D_R, -1.2))):
        x, y = c.x + r * 0.78 * math.cos(a + 0.25), c.y + r * 0.78 * math.sin(a + 0.25)
        shelf_fungus('Grzyby', (x + math.cos(a) * 1.1, y + math.sin(a) * 1.1, 1.0), (math.cos(a), math.sin(a), 0),
                     110 + k)
    fungus('Grzyby', (-34.5, 8.0, ISL), 4, 120)
    fungus('Grzyby', (16.0, 22.0, 0.3), 3, 121, 0.9)


def build():
    t = time.time()
    build_island()
    build_cauldron()
    longhouse()
    round_lodge('B', B_C, B_R, B_F, -0.2, 200, wall_h=12.0, roof_h=11.0,
                hides=((0.6, 1.5, B_F + 3.0, B_F + 9.0, 'skora'), (2.4, 3.3, B_F + 1.5, B_F + 7.0, 'skora2'),
                       (4.1, 4.9, B_F + 4.0, B_F + 10.5, 'skora')))
    round_lodge('C', C_C, C_R, C_F, math.pi + 0.05, 300, wall_h=11.5, roof_h=9.5,
                hides=((-2.0, -1.2, C_F + 2.0, C_F + 8.5, 'skora'), (1.3, 2.1, C_F + 3.5, C_F + 9.5, 'skora2'),
                       (-0.6, 0.4, C_F + 1.5, C_F + 6.0, 'skora')))
    round_lodge('D', D_C, D_R, D_F, -0.95, 400, wall_h=10.5, roof_h=9.0, nst=6,
                hides=((0.3, 1.1, D_F + 2.0, D_F + 7.5, 'skora2'), (2.6, 3.4, D_F + 3.0, D_F + 8.5, 'skora')))
    round_lodge('E', E_C, E_R, E_F, -2.5, 450, wall_h=11.0, roof_h=10.0, nst=6,
                hides=((-1.6, -0.8, E_F + 2.5, E_F + 8.0, 'skora'), (0.6, 1.4, E_F + 1.5, E_F + 7.0, 'skora2')))
    round_lodge('F', F_C, F_R, F_F, -0.45, 500, wall_h=10.0, roof_h=8.5, nst=6,
                hides=((1.6, 2.4, F_F + 2.0, F_F + 7.0, 'skora'), (3.6, 4.4, F_F + 3.0, F_F + 8.0, 'skora2')))
    round_lodge('G', G_C, G_R, G_F, -2.8, 550, wall_h=9.0, roof_h=8.0, nst=5,
                hides=((-0.4, 0.5, G_F + 2.0, G_F + 6.5, 'skora2'),))
    build_walkways()
    build_totem()
    build_bones()
    build_props()
    print('BUILD GEO %.1fs' % (time.time() - t), flush=True)


# ------------------------------------------------------------------------------------------------- objects
def hexlin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def make_mat(name, hx, rough, emis=0.0, alpha=1.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = hexlin(hx)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emis:
        p.inputs['Emission Color'].default_value = hexlin(hx)
        p.inputs['Emission Strength'].default_value = emis
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
    return m


def objects(col):
    mats = {n: make_mat('ct_' + n, v[0], v[1], v[2], metal=0.5 if n == 'metal' else 0.0) for n, v in MATS.items()}
    objs, tris, rows = [], 0, []
    for (part, mat), b in sorted(GEO.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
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
        rows.append((part, n))
    agg = {}
    for part, n in rows:
        agg[part] = agg.get(part, 0) + n
    for part, n in sorted(agg.items(), key=lambda r: -r[1]):
        print('  %-26s %6d' % (part, n))
    xs = [v.co.x for ob in objs for v in ob.data.vertices]
    ys = [v.co.y for ob in objs for v in ob.data.vertices]
    zs = [v.co.z for ob in objs for v in ob.data.vertices]
    print('TRIS', tris, 'MESHES', len(objs), 'X', round(min(xs)), round(max(xs)), 'Y', round(min(ys)), round(max(ys)),
          'Z', round(min(zs)), round(max(zs)), flush=True)
    return objs, mats


# ------------------------------------------------------------------------------------------------- render scene
CTX = {}


def C(name):
    if name not in CTX:
        CTX[name] = bmesh.new()
    return CTX[name]


def scenery(sc):
    rr = random.Random(5)
    mats = {
        'woda': make_mat('woda', '#2A6A70', 0.06), 'brzeg': make_mat('brzeg', '#566238', 1.0),
        'bloto': make_mat('c_bloto', '#4E4232', 1.0), 'sosna': make_mat('sosna', '#24442F', 1.0),
        'sosna2': make_mat('sosna2', '#2B4C35', 1.0), 'pien': make_mat('pien', '#3A2D22', 1.0),
        'martwe': make_mat('martwe', '#4E443A', 1.0), 'lilia': make_mat('lilia', '#527E3C', 0.9),
        'trzcina': make_mat('trzcina', '#76864A', 1.0), 'gory': make_mat('gory', '#3E4A66', 1.0),
        'gory2': make_mat('gory2', '#4A5778', 1.0), 'snieg': make_mat('snieg', '#DCE5F0', 0.8),
        'dym': make_mat('dym', '#8E9CB4', 1.0, 0.04, alpha=0.28), 'czlowiek': make_mat('czlowiek', '#4A4F66', 0.8),
        'droga': make_mat('droga', '#6B5A45', 1.0),
    }
    wp = mats['woda'].node_tree.nodes.get('Principled BSDF')
    wp.inputs['Specular IOR Level'].default_value = 0.6
    bmesh.ops.create_cube(C('woda'), size=1.0, matrix=Matrix.Translation((0, 0, -0.3)) @ Matrix.Diagonal((4000, 4000, 0.6, 1)))

    def cbox(m, c, s, rot=0.0):
        bmesh.ops.create_cube(C(m), size=1.0, matrix=Matrix.Translation(V(c)) @ Matrix.Rotation(rot, 4, 'Z')
                              @ Matrix.Diagonal((*s, 1)))

    def cone(m, c, r1, r2, h, seg=6, rot=0.0):
        bmesh.ops.create_cone(C(m), cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h,
                              matrix=Matrix.Translation(V(c) + V((0, 0, h / 2))) @ Matrix.Rotation(rot, 4, 'Z'))

    def bank(m, c, s, seed):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=2, radius=1.0)
        r2 = random.Random(seed)
        for v in b.verts:
            v.co *= r2.uniform(0.85, 1.1)
        bmesh.ops.transform(b, matrix=Matrix.Translation(V(c)) @ Matrix.Rotation(r2.uniform(0, 6), 4, 'Z')
                            @ Matrix.Diagonal((*s, 1)), verts=b.verts)
        me = bpy.data.meshes.new('t')
        b.to_mesh(me)
        b.free()
        tgt = C(m)
        tgt.from_mesh(me)
        bpy.data.meshes.remove(me)

    def pine(x, y, z, s, k):
        cone('pien', (x, y, z - 1), 0.6 * s, 0.4 * s, 3 * s, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cone('sosna' if k % 2 else 'sosna2', (x, y, z + zz * s), rad * s, 0.0, 3.6 * s, 6, k)

    def dead(x, y, h, seed):
        r2 = random.Random(seed)
        base = V((x, y, -1.0))
        top = base + V((r2.uniform(-1.5, 1.5), r2.uniform(-1.5, 1.5), h))
        b = C('martwe')
        for (a, bb, r) in [(base, top, 0.9)] + [
                (base.lerp(top, t), base.lerp(top, t) + V((math.cos(an) * h * 0.32, math.sin(an) * h * 0.32, h * 0.25)), 0.3)
                for t, an in ((0.5, r2.uniform(0, 6)), (0.65, r2.uniform(0, 6)), (0.8, r2.uniform(0, 6)))]:
            d = bb - a
            bmesh.ops.create_cone(b, cap_ends=True, segments=5, radius1=r, radius2=r * 0.25, depth=d.length,
                                  matrix=Matrix.Translation((a + bb) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())

    # south shore where the entry walkway starts, with a path
    bank('brzeg', (0, -82, -6.5), (95, 28, 9.5), 1)
    bank('bloto', (-1, -59, -1.4), (12, 6, 2.0), 2)
    # boggy banks and tussocks around
    for k in range(26):
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(82, 170)
        x, y = r * math.cos(a), r * math.sin(a) + 5
        if y < -40 and abs(x) < 70:
            continue
        bank('brzeg' if k % 2 else 'bloto', (x, y, -1.8), (rr.uniform(10, 24), rr.uniform(8, 18), rr.uniform(2.6, 4.5)), 30 + k)
    # pines behind and to the sides, dead trees standing in the water
    for k in range(120):
        a = rr.uniform(-0.5, math.pi + 0.5)
        r = rr.uniform(72, 190)
        x, y = r * math.cos(a), r * math.sin(a) + 12
        pine(x, y, 0.5, rr.uniform(1.6, 2.8), k)
    for k in range(24):
        x, y = rr.uniform(-160, 160), rr.uniform(-130, -84)
        if abs(x) < 40:
            continue
        pine(x, y, 2.0, rr.uniform(1.4, 2.4), k)
    for k in range(9):  # pines on the east part of the south shore
        pine(rr.uniform(48, 90), rr.uniform(-96, -66), 2.0, rr.uniform(1.5, 2.3), k)
    for k, (x, y, h) in enumerate(((60, -20, 18), (-58, 30, 24), (56, 46, 20),
                                   (16, 52, 21), (-14, 50, 17), (-60, -40, 19))):
        dead(x, y, h, 40 + k)
    # lily pads and reeds
    for k in range(190):
        x, y = rr.uniform(-62, 62), rr.uniform(-52, 52)
        cone('lilia', (x, y, 0.0), rr.uniform(0.7, 1.4), rr.uniform(0.7, 1.4), 0.06, 7)
    for k in range(46):
        x, y = rr.uniform(-66, 66), rr.uniform(-54, 54)
        if -30 < x < 30 and -24 < y < 40:
            continue
        for j in range(6):
            bx, by = x + rr.uniform(-1.5, 1.5), y + rr.uniform(-1.5, 1.5)
            cone('trzcina', (bx, by, -0.3), 0.15, 0.02, rr.uniform(3, 5.5), 3)
    # far snowy mountains
    for k in range(11):
        x = -600 + k * 120 + rr.uniform(-30, 30)
        y = 820 + rr.uniform(-50, 90)
        h = rr.uniform(170, 260)
        r = rr.uniform(120, 170)
        cone('gory' if k % 2 else 'gory2', (x, y, -5), r, 0.0, h, 5, rr.uniform(0, 3))
        f = 0.3
        cone('snieg', (x, y, -5 + h * (1 - f) - 0.5), r * f * 1.02, 0.0, h * f + 0.6, 5, 0)
    # smoke puffs over the smoke holes and steam over the pot
    for si, base in enumerate(SMOKE):
        for k in range(6):
            c = base + V((0.5 * k + 0.2 * k * k, 0.3 * k, 1.8 * k))
            s = (0.8 + 0.35 * k) * rr.uniform(0.8, 1.1)
            bmesh.ops.create_icosphere(C('dym'), subdivisions=1, radius=1.0,
                                       matrix=Matrix.Translation(c) @ Matrix.Diagonal((s, s * 0.9, s * 0.7, 1)))
    # 5-stud figures: one on the entry walkway (approach shot), one on the plaza (plaza shot)
    for (fx, fy, fz, rot) in ((1.2, -40.0, 2.75, 0.2), (-10.5, -13.5, ISL, 0.3)):
        for (cx, cy, cz, sx, sy, sz) in ((-0.3, 0, 1.1, 0.5, 0.6, 2.2), (0.3, 0, 1.1, 0.5, 0.6, 2.2),
                                         (0, 0, 3.1, 1.3, 0.75, 1.9), (-0.9, 0, 3.0, 0.36, 0.4, 1.8),
                                         (0.9, 0, 3.0, 0.36, 0.4, 1.8), (0, 0, 4.55, 0.9, 0.9, 0.9)):
            ca, sa = math.cos(rot), math.sin(rot)
            cbox('czlowiek', (fx + cx * ca - cy * sa, fy + cx * sa + cy * ca, fz + cz), (sx, sy, sz), rot)
    col = bpy.data.collections.new('scena')
    sc.collection.children.link(col)
    for m, b in CTX.items():
        me = bpy.data.meshes.new('ctx_' + m)
        b.to_mesh(me)
        me.materials.append(mats[m])
        for p in me.polygons:
            p.use_smooth = False
        col.objects.link(bpy.data.objects.new('ctx_' + m, me))


def look_at(cam, target):
    d = V(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def render(sc):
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
    sc.view_settings.exposure = 0.4
    scenery(sc)
    for nm, col, st in (('ct_plomien', (1.0, 0.33, 0.03), 0.9), ('ct_ogien', (1.0, 0.68, 0.2), 1.0),
                        ('ct_zar', (1.0, 0.28, 0.02), 0.8)):
        # flames are pure emission in the render (the torch light sits inside them)
        nt = bpy.data.materials[nm].node_tree
        nt.nodes.clear()
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*col, 1)
        em.inputs['Strength'].default_value = st
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(em.outputs[0], o.inputs[0])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.03
    elev, azim = math.radians(16), math.radians(-128)
    dv = V((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.0
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = (math.radians(40), 0, math.radians(140))
    sc.collection.objects.link(fill)
    for i, (p, w, col, rng) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = w
        L.color = col
        L.shadow_soft_size = 0.8
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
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
    cr.elements[0].position, cr.elements[0].color = stops[0][0], hexlin(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], hexlin(stops[-1][1])
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = hexlin(hx)
    bg.inputs['Strength'].default_value = 1.15
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((-3.0, -84.0, 10.5), (0.0, -2.0, 9.0), 22),       # player eye from the shore, figure on the walkway
        2: ((-62.0, -92.0, 70.0), (0.0, -1.0, 2.0), 25),     # 3/4 game camera, whole village
        3: ((-2.0, -27.0, ISL + 6.0), (-3.0, 8.0, 7.0), 19),  # player height on the plaza, figure by the totem
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = V(loc)
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        cam.data.clip_start = 0.2
        sc.render.filepath = '%s_%d.png' % (OUT, k)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's', flush=True)


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    sc = bpy.context.scene
    col = bpy.data.collections.new('ChatyTrolli')
    sc.collection.children.link(col)
    objs, mats = objects(col)
    if '--glb' in argv:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=OUT + '.glb', export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', OUT + '.glb', os.path.getsize(OUT + '.glb'), flush=True)
    print('BUILD', round(time.time() - t0, 1), 's', flush=True)
    if '--lights' in argv:   # game light / smoke positions in Roblox axes (X, Y up, Z = -Blender Y)
        for p, w, col, rng in LIGHTS:
            print('LIGHT (%.1f, %.1f, %.1f) range %d watts %d' % (p.x, p.z, -p.y, rng, w))
        for p in SMOKE:
            print('SMOKE (%.1f, %.1f, %.1f)' % (p.x, p.z, -p.y))
    if RENDER:
        render(sc)


main()
