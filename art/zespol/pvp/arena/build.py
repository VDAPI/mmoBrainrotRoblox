"""pvp.arena v2: the Ristalle, the arena of Vaelthorn (round pvp-R03; owner on v1: "too simple, patterns, more
interesting pillars").

Same layout as the game arena (Logic/TownGen/Specials, audit arena_wyglad): an octagon, sand 80 across (apothem 40),
the fighters start at y = +-25, cover on the sand (2 whole columns, 2 broken ones, a low dais in the middle, 2 low
walls before the gates), five rows of benches, an outer shell to 34 studs, four gate towers and the Arena Lantern
on the north tower (fire at about 68).

Two variants (--variant a / b):
  a "Imperial": warm limestone colosseum in three orders. Ground arcade on piers with fluted half columns and
    banded stone, a meander frieze, an upper arcade of marble columns with balustrades and marble champions in the
    arches, an attic with pilasters and relief medallions, navy pennants. Gate towers with a coffered gate,
    keystone crest, statues in niches and round corner turrets.
  b "Northern gothic": cool grey stone, pointed arches, a buttress with a pinnacle at every pier, glowing tracery
    windows on the upper floor, bronze knights in canopied niches on the buttresses, a corbelled crenellated
    parapet, gate towers with tall slate spires and corner spirelets.

1 stud = 1 Blender unit, Z up, north = +Y (in the GLB, Y up). One mesh per Roblox material (`<part>__<Material>`).

python3 art/zespol/pvp/arena/build.py --variant a [--no-render] [--shots 1,2,3,4] [--samples 32] [--res 1280x720]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import kit  # noqa: E402  art/zespol/kit.py (shared with the city thread's look)
from kit import (T, R, S, I4, box, block, cyl, limb, ball, prism, arch_pts, opening_pts, sheet, frame,  # noqa: E402
                 voussoir_arch, merlon, parapet, emblem, banner, lantern, flame_drop, fire_basket, V, MATS)



def _ball_fast(c, r, mat, M=I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
    """kit.ball through a scratch bmesh: bmesh's create_uvsphere walks the whole target mesh, so hundreds of balls
    into the big arena mesh grew quadratic (the v03 knights and chains). Same geometry and paint."""
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=u, v_segments=v, radius=r, matrix=M @ T(*c) @ S(*sc))
    tmp.verts.index_update()
    vs = [kit.bm.verts.new(q.co) for q in tmp.verts]
    for f in tmp.faces:
        kit.bm.faces.new([vs[q.index] for q in f.verts])
    tmp.free()
    return kit._paint(vs, mat, smooth)


kit.ball = _ball_fast
ball = _ball_fast

argv = sys.argv[1:]
VAR = argv[argv.index('--variant') + 1] if '--variant' in argv else 'a'
VER = {'c': 'v03', 'd': 'v04'}.get(VAR, 'v02' + VAR)
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3, 4]
SAMPLES = 32
RES = (1280, 720)
if '--shots' in argv:
    SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')]
if '--samples' in argv:
    SAMPLES = int(argv[argv.index('--samples') + 1])
if '--res' in argv:
    RES = tuple(int(v) for v in argv[argv.index('--res') + 1].split('x'))
OUT = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, VER)

GOTH = VAR in ('b', 'c', 'd')
V3 = VAR in ('c', 'd')  # v03: v02b's gothic exterior with the critic's fixes (pvp-R03 review)
V4 = VAR == 'd'  # v04: the critic's v03 points: new champion statues, terraced town, richer sand, cooler dusk
# --game (tools/kit/arena_model.py, the in-game model): the city has no room for v04's 22-stud terrace, so the model
# keeps its plaza 8 studs past the facade and drops the terrace; the Arena Lantern stands on the east tower (k = 0):
# the game turns the model 270 degrees (Blender +X = map north, the fighters' gates on Blender +-Y = map west / east)
GAME = '--game' in argv
# --lite (miasto-lzejsze, 2026-12-23; tools/kit/arena_model.py --lite): the same model with fewer segments in what is
# thin or round (balusters, shafts, tracery, chains, small balls); shapes, places and materials unchanged
LITE = '--lite' in argv


def arc_segs(hw):
    """Segments of half a pointed arch of half width `hw`."""
    return (4 if hw > 3.4 else 3) if LITE else 6


if LITE:
    _cyl, _limb, _ball = kit.cyl, kit.limb, kit.ball

    def _cyl_lite(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rot=None):
        rr = max(r1, r2)
        most = 5 if rr < 0.3 else 6 if rr < 0.6 else 8 if rr < 1.3 else 12
        return _cyl(c, r1, r2, h, mat, seg=min(seg, most), M=M, smooth=smooth, rot=rot)

    def _limb_lite(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, twist=0.0):
        return _limb(a, b, r1, r2, mat, seg=min(seg, 3 if max(r1, r2) < 0.13 else 4), M=M, smooth=smooth, twist=twist)

    def _ball_lite(c, r, mat, M=I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
        if mat == 'zloto':  # the gilt studs stand out of the stone by a hair: a coarser ball sinks in it
            return _ball(c, r, mat, M=M, sc=sc, u=u, v=v, smooth=smooth)
        u, v = (min(u, 5), min(v, 3)) if r < 0.4 else (min(u, 6), min(v, 4)) if r < 1.0 else (min(u, 10), min(v, 5))
        return _ball(c, r, mat, M=M, sc=sc, u=u, v=v, smooth=smooth)

    kit.cyl = cyl = _cyl_lite
    kit.limb = limb = _limb_lite
    kit.ball = ball = _ball_lite
LANTERN_K = 0 if GAME else 2
PLAZA = 8.0 if GAME else 22.0
STATUES = []  # v04: (cls, x, y, z, rot_deg, height) placed after the build (heroes.build_statue, instanced)
if V3:
    # one warm tone in every window (no blue glass that reads as holes into the sky), cooler darker sand
    kit.MATS['witraz'] = ('#D08440', 0.5, 0.0, 2.0, 'Neon')
    kit.MATS['piasek'] = ('#786F60', 1.0, 0.0, 0, 'Sand')
    for _n, _v in (('tynk', ('#B9AE98', 0.95, 0.0, 0, 'Plaster')), ('tynk_b', ('#A89C86', 0.95, 0.0, 0, 'Plaster'))):
        kit.MATS[_n] = _v
        kit.MAT_IDX[_n] = len(kit.MAT_IDX)
if V4:
    # cooler dusk: blue-grey stone, dimmer windows (warm only at the fires), quieter stained glass
    for _n, _v in (('kamien', ('#7C8189', 0.92, 0.0, 0, 'Slate')), ('kamien_jasny', ('#959AA2', 0.9, 0.0, 0, 'Slate')),
                   ('kamien_ciemny', ('#545961', 0.94, 0.0, 0, 'Slate')), ('kamien_sadza', ('#2E3136', 0.97, 0.0, 0, 'Slate')),
                   ('okna', ('#C98A4A', 0.6, 0.0, 1.3, 'Neon')), ('witraz', ('#8A5A34', 1.0, 0.0, 0.45, 'Neon')),
                   ('witraz_b', ('#B0703A', 1.0, 0.0, 0.7, 'Neon')), ('piasek', ('#6E6A62', 1.0, 0.0, 0, 'Sand')),
                   ('tynk', ('#A39C8E', 0.95, 0.0, 0, 'Plaster')), ('tynk_b', ('#948C7E', 0.95, 0.0, 0, 'Plaster'))):
        kit.MATS[_n] = _v
TAN = math.tan(math.radians(22.5))
SAND = 40.0  # sand apothem (80 across)
PODIUM = (40.0, 42.0, 3.6)  # arena wall: inner/outer apothem, height
ROWS = 5
ROW_D, ROW_H = 2.7, 1.55
STAND0 = PODIUM[1]
GALLERY = STAND0 + ROWS * ROW_D  # 55.5: walkway behind the top row
ZTOP_STAND = PODIUM[2] + ROWS * ROW_H  # 11.35
FAC = 60.0  # outer facade plane (apothem)
FAC_IN = 57.0  # inner face of the shell
Z1, Z2, Z3, ZT = 13.2, 25.6, 27.4, 34.0  # ground order top, upper order top, attic base, shell top
TW, TD, TH = 17.0, 7.0, 46.0  # gate tower width, depth beyond the facade, height
LANTERN_TOP = 68.0

# palette per variant
ST = 'kamien_cieply' if not GOTH else 'kamien'
STJ = 'kamien_cieply_j' if not GOTH else 'kamien_jasny'
STD = 'kamien' if not GOTH else 'kamien_ciemny'
COL = 'marmur' if not GOTH else 'kamien_jasny'
FIG = 'marmur' if not GOTH else 'braz'


def side_frame(k, a, inward=False):
    """Frame on octagon side k (normal angle k*45 deg, k=0 east, 2 north, 4 west, 6 south) at apothem a.
    Local x runs along the side from 0 to 2*a*tan(22.5); local y points outwards (inwards if `inward`); z up."""
    phi = math.radians(45 * k)
    n = Vector((math.cos(phi), math.sin(phi), 0))
    t = Vector((-math.sin(phi), math.cos(phi), 0))
    h = a * TAN
    if inward:
        return frame(n * a + t * h, -t, -n), 2 * h
    return frame(n * a - t * h, t, n), 2 * h


def oct_pt(a, i, z):
    """Corner i of the octagon with apothem a (corners at 22.5 + 45*i deg)."""
    ang = math.radians(22.5 + 45 * i)
    r = a / math.cos(math.radians(22.5))
    return Vector((math.cos(ang) * r, math.sin(ang) * r, z))


def oct_ring(a0, a1, z0, z1, mat, top=True, inner=True, outer=True, bottom=False):
    bm = kit.bm
    vs = []
    for i in range(8):
        q = [bm.verts.new(oct_pt(a, i, z)) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]
        vs.append(q)
    for i in range(8):
        a, b = vs[i], vs[(i + 1) % 8]
        if top:
            bm.faces.new((a[3], a[2], b[2], b[3]))
        if inner:
            bm.faces.new((a[0], a[3], b[3], b[0]))
        if outer:
            bm.faces.new((a[1], b[1], b[2], a[2]))
        if bottom:
            bm.faces.new((a[0], b[0], b[1], a[1]))
    return kit._paint([v for q in vs for v in q], mat)


def oct_disc(a, z, mat):
    bm = kit.bm
    c = bm.verts.new((0, 0, z))
    ring = [bm.verts.new(oct_pt(a, i, z)) for i in range(8)]
    for i in range(8):
        bm.faces.new((c, ring[i], ring[(i + 1) % 8]))
    return kit._paint([c] + ring, mat)


# --------------------------------------------------------------------------------------------- ornaments

def fluted_shaft(M, x, y, z0, z1, r, mat, flutes=12, half=False):
    """Column shaft with flutes (a star profile extruded upwards); half=True keeps the front half (engaged)."""
    pts = []
    n = flutes * 2
    for i in range(n + (1 if half else 0)):
        a = (math.pi * i / n) if half else (2 * math.pi * i / n)
        rr = r if i % 2 == 0 else r * 0.86
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    if half:
        pts = [(p[0], p[1]) for p in pts]
    # prism extrudes along local Y: rotate so local Y is up; the profile lies in local XZ -> world XY
    m = M @ T(x, y, z0) @ R(-90, 'X')
    return prism([(px, -pz) for px, pz in pts], z1 - z0, mat, m, y0=-(z1 - z0), smooth=False)


def base_capital(M, x, y, z0, z1, r, mat, order='tuscan', half=False):
    """Attic base (plinth + two tori) and a capital: tuscan (echinus + abacus) or rich (stacked bell with leaves)."""
    ext = 0.5 if half else 1.0
    yo = y + (0 if not half else 0.0)
    box((x, yo + (r * 0.6 if half else 0), z0 + 0.25), (r * 2.7, r * (2.7 * ext if not half else 1.35), 0.5), STD, M)
    for k, (zz, rr) in enumerate(((z0 + 0.62, r * 1.22), (z0 + 0.95, r * 1.08))):
        if half:
            box((x, yo + rr * 0.45, zz), (rr * 2, rr * 0.9, 0.3), mat, M)
        else:
            cyl((x, yo, zz - 0.15), rr, rr, 0.3, mat, seg=16, M=M, smooth=True)
    if order == 'none':
        return
    if order == 'tuscan':
        if half:
            prism([(-r, 0), (r, 0), (r * 1.3, 0.55), (-r * 1.3, 0.55)], r * 1.3, mat, M @ T(x, yo + r * 0.65, z1 - 1.05))
        else:
            cyl((x, yo, z1 - 1.05), r, r * 1.35, 0.55, mat, seg=16, M=M, smooth=True)
        box((x, yo + (r * 0.75 if half else 0), z1 - 0.25), (r * 3.0, r * (3.0 if not half else 1.5), 0.5), STJ, M)
    else:
        bell = (r, r * 1.5)
        if half:
            prism([(-bell[0], 0), (bell[0], 0), (bell[1], 1.3), (-bell[1], 1.3)], r * 1.5, mat,
                  M @ T(x, yo + r * 0.75, z1 - 1.6))
        else:
            cyl((x, yo, z1 - 1.6), bell[0], bell[1], 1.3, mat, seg=16, M=M, smooth=True)
        nleaf = 4 if half else 8
        for i in range(nleaf):  # acanthus: tilted leaf slabs around the bell, small volutes at the corners
            a = (math.pi * (i + 0.5) / nleaf) if half else (2 * math.pi * i / nleaf)
            lx, ly = math.cos(a) * r * 1.05, math.sin(a) * r * 1.05
            box((x + lx, yo + ly, z1 - 1.15), (0.5 * r, 0.16, 0.9), 'zloto' if (i % 2 == 0 and not GOTH and r > 0.8)
                else mat, M, rot=((math.degrees(a) + 90, 'Z'), (-18, 'X')))
        for sx in (-1, 1):
            ball((x + sx * r * 1.35, yo + (r * 0.9 if half else r * 1.0), z1 - 0.45), r * 0.24, mat, M=M,
                 sc=(0.6, 1, 1), u=8, v=4)
        box((x, yo + (r * 0.8 if half else 0), z1 - 0.2), (r * 3.2, r * (3.2 if not half else 1.6), 0.4), STJ, M)


def column(M, x, y, z0, z1, r, mat=None, order='tuscan', half=False):
    mat = mat or COL
    base_h, cap_h = 1.1, (1.05 if order == 'tuscan' else 1.6)
    base_capital(M, x, y, z0, z1, r, mat, order, half)
    fluted_shaft(M, x, y, z0 + base_h, z1 - cap_h, r, mat, flutes=(4 if half else 6) if LITE else (10 if half else 12), half=half)


def meander(M, u0, u1, z, h=1.0, y=0.0, mat='kamien_jasny', bg='kamien_sadza'):
    """Greek key frieze between u0 and u1 (local x), height h, on a dark ground, standing proud of y."""
    block(M, u0, u1, z, z + h, y, y + 0.12, bg, bottom=False)
    unit = h * 1.6
    n = max(1, int((u1 - u0) / unit))
    unit = (u1 - u0) / n
    s = h / 6
    for i in range(n):
        u = u0 + i * unit
        segs = [(0, 6, 0, 1), (0, 1, 0, 6), (0, 4.5, 5, 6), (3.5, 4.5, 2, 6), (1.8, 4.5, 2, 3)]
        k = unit / 6
        for (a, b, c, d) in segs:
            block(M, u + a * k, u + b * k, z + c * s, z + d * s, y + 0.12, y + 0.3, mat, bottom=False)
    block(M, u0, u1, z - 0.18, z, y, y + 0.36, mat, bottom=False)
    block(M, u0, u1, z + h, z + h + 0.18, y, y + 0.36, mat, bottom=False)


def dentils(M, u0, u1, z, y=0.0, mat='kamien_jasny', size=0.34):
    wide = 0.46 if LITE else size  # a third fewer, each wider
    if LITE:
        n = max(1, round((u1 - u0 - size) / (wide * 2)))
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5) / n - wide / 2
            block(M, u, u + wide, z - size * 1.2, z, y, y + size * 1.3, mat, bottom=True, top=False)
        return
    u = u0 + size
    while u < u1 - size:
        block(M, u, u + size, z - size * 1.2, z, y, y + size * 1.3, mat, bottom=True)
        u += size * 2


def cornice(M, u0, u1, z, proj=0.9, mat=None):
    mat = mat or STJ
    block(M, u0 - 0.2, u1 + 0.2, z, z + 0.35, 0.0, proj * 0.6, STD)
    block(M, u0 - 0.4, u1 + 0.4, z + 0.35, z + 0.75, 0.0, proj, mat)


def crossed_swords(M, size, mat='zloto', y=0.0):
    for s in (-1, 1):
        m = M @ T(0, y, 0) @ R(s * 38, 'Y')
        box((0, 0, 0), (0.12 * size, 0.08, 1.9 * size), mat, m)
        box((0, 0, 0.55 * size), (0.6 * size, 0.1, 0.1 * size), mat, m)
        box((0, 0, 0.88 * size), (0.14 * size, 0.1, 0.12 * size), mat, m)


def crest(Mf, size, depth=0.3, field='sztandar', rim='zloto', swords='zloto'):
    """The arena's crest: a heater shield with a moulded rim and two crossed swords over it (front = local -Y)."""
    SH = kit.SHIELD
    prism([(x * size * 1.13, z * size * 1.13 - 0.05 * size) for x, z in SH], depth * 0.6, rim, Mf @ T(0, depth * 0.55, 0))
    prism([(x * size, z * size) for x, z in SH], depth, field, Mf)
    crossed_swords(Mf @ T(0, -depth * 0.75, -0.05 * size), size * 1.05, mat=swords)


def medallion(M, u, z, r=1.5, y=0.0):
    """Round relief medallion: a moulded ring, a sunk field and the arena's crossed swords over a small shield."""
    m = M @ T(u, y, z) @ R(-90, 'X')
    cyl((0, 0, 0), r, r, 0.35, STJ, seg=20, M=m)
    cyl((0, 0, 0.35), r * 0.8, r * 0.8, 0.08, 'sztandar' if not GOTH else 'kamien_sadza', seg=20, M=m)
    f = M @ T(u, y + 0.45, z)
    emblem(frame((f @ Vector((0, 0, 0))), (M @ Vector((1, 0, 0)) - M @ Vector((0, 0, 0))),
                 -(M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))), r * 0.42, 0.1, field='kamien_jasny',
           charge='zloto')


def knight(ox, oy, oz, rot=0.0, K=6.0, mat=None, weapon='sword'):
    """Standing armoured champion, both gauntlets on the pommel of a sword resting point-down before him
    (or a spear and a shield); great cloak, plumed helm. Origin on the plinth top, facing local -Y."""
    B = mat or FIG
    W = T(ox, oy, oz) @ R(rot, 'Z') @ S(K, K, K)
    for s in (-1, 1):  # legs: greaves, poleyns, sabatons
        hip, knee, ank = V(s * 0.1, 0.0, 0.52), V(s * 0.11, -0.02, 0.28), V(s * 0.11, 0.0, 0.05)
        limb(hip, knee, 0.075, 0.06, B, M=W, seg=8)
        ball(knee + V(0, -0.02, 0), 0.058, B, M=W, u=8, v=4)
        limb(knee, ank, 0.058, 0.045, B, M=W, seg=8)
        limb(ank, ank + V(0, -0.11, -0.03), 0.045, 0.032, B, M=W, seg=6)
    limb((0, 0.0, 0.5), (0, 0.0, 0.62), 0.15, 0.13, B, M=W, seg=10)  # hips
    for k, x in enumerate((-0.09, 0.0, 0.09)):  # tassets
        sheet(lambda u, v, x=x: W @ Vector((x + (u - 0.5) * 0.11, -0.14 - 0.03 * v, 0.6 - 0.18 * v)), 2, 1, 0.012, B)
    limb((0, 0.0, 0.6), (0, -0.01, 0.86), 0.13, 0.17, B, M=W, seg=10)  # torso
    ball((0, -0.03, 0.8), 0.16, B, M=W, sc=(1.0, 0.75, 0.85), u=10, v=5)  # breastplate
    for s in (-1, 1):
        ball((s * 0.2, 0.0, 0.88), 0.11, B, M=W, sc=(1.1, 1.05, 0.7), u=8, v=4)  # pauldrons
        ball((s * 0.23, 0.0, 0.82), 0.09, B, M=W, sc=(1.0, 1.0, 0.55), u=8, v=4)
    SY = -0.32
    if weapon == 'sword':
        prism([(-0.04, 0.5), (0.04, 0.5), (0.035, 0.0), (0.0, -0.08), (-0.035, 0.0)], 0.025, B, W @ T(0, SY, 0.1))
        limb((-0.16, SY, 0.6), (0.16, SY, 0.6), 0.02, 0.02, B, M=W, seg=6)
        limb((0, SY, 0.6), (0, SY, 0.72), 0.018, 0.018, B, M=W, seg=6)
        ball((0, SY, 0.74), 0.035, B, M=W, u=8, v=4)
        for s in (-1, 1):
            sh, el = V(s * 0.2, -0.02, 0.84), V(s * 0.22, -0.18, 0.66)
            ha = V(s * 0.03, SY + 0.01, 0.75 + (0.03 if s > 0 else 0))
            limb(sh, el, 0.055, 0.048, B, M=W, seg=8)
            ball(el, 0.05, B, M=W, u=8, v=4)
            limb(el, ha, 0.046, 0.04, B, M=W, seg=8)
            ball(ha, 0.048, B, M=W, sc=(1.2, 1, 0.8), u=8, v=4)
    else:  # spear in the right hand, kite shield on the left arm
        limb((0.24, -0.08, 0.0), (0.24, -0.08, 1.45), 0.016, 0.016, B, M=W, seg=6)
        prism([(-0.035, 0), (0.035, 0), (0, 0.14)], 0.02, B, W @ T(0.24, -0.08, 1.45))
        sh, el, ha = V(0.2, -0.02, 0.84), V(0.25, -0.12, 0.66), V(0.24, -0.08, 0.72)
        limb(sh, el, 0.055, 0.048, B, M=W, seg=8)
        limb(el, ha, 0.046, 0.04, B, M=W, seg=8)
        sh, el = V(-0.2, -0.02, 0.84), V(-0.24, -0.1, 0.62)
        limb(sh, el, 0.055, 0.048, B, M=W, seg=8)
        Sm = W @ T(-0.25, -0.2, 0.55) @ R(10, 'Z')
        prism([(-0.15, 0.22), (0.15, 0.22), (0.15, 0.0), (0.0, -0.3), (-0.15, 0.0)], 0.035, B, Sm)
        box((0, -0.03, 0.02), (0.03, 0.01, 0.42), 'zloto' if B == 'marmur' else B, Sm)
    limb((0, -0.01, 0.86), (0, -0.02, 0.93), 0.08, 0.06, B, M=W, seg=10)  # gorget
    Hm = W @ T(0, -0.02, 0.93) @ R(4, 'X')
    cyl((0, 0, 0.0), 0.095, 0.1, 0.17, B, seg=12, M=Hm, smooth=True)
    ball((0, 0, 0.17), 0.1, B, M=Hm, sc=(1, 1, 0.6), u=12, v=5)
    box((0, -0.095, 0.11), (0.14, 0.02, 0.02), 'kamien_sadza', Hm)
    ball((0, 0.03, 0.27), 0.04, B, M=Hm, sc=(0.5, 2.6, 1.2), u=8, v=4)  # crest

    def cloak(u, v):
        x = (u - 0.5) * (0.42 + 0.2 * v)
        z = 0.9 - 0.88 * v
        y = 0.1 + 0.06 * v + 0.03 * math.sin(u * math.pi * 6) * (0.3 + v)
        return W @ Vector((x, y, max(z, 0.02)))

    sheet(cloak, 6, 5, 0.025, B)


# kneeling knight from the city thread's barracks (miasto-R02 koszary v4, owner 100/100), scaled per use
def kneel(ox, oy, oz, rot=0.0, K=17.0, B='braz'):
    """Kneeling knight: left knee on the plinth (shin and tucked toes behind), right knee raised, both gauntlets
    stacked on the pommel of an upright sword whose point is driven into the plinth. Rounded armour in lames:
    three-lame pauldrons, couters, poleyns with wings, tassets, a great helm bowed over the sword and a cloak that
    falls from the shoulders and pools on the plinth behind."""
    W = T(ox, oy, oz) @ R(rot, 'Z') @ S(K, K, K)
    # kneeling leg (left): thigh upright, knee down, shin flat backwards, toes tucked
    hip, knee, ank, toe = V(-0.12, 0.05, 0.56), V(-0.15, 0.06, 0.075), V(-0.2, 0.40, 0.075), V(-0.21, 0.51, 0.02)
    limb(hip, knee, 0.105, 0.08, B, M=W, seg=10)
    ball(knee + V(0, -0.025, 0.01), 0.078, B, M=W, u=10, v=5)
    ball(knee + V(0, -0.07, 0.03), 0.052, B, M=W, sc=(1.35, 0.45, 1.15), u=8, v=4)  # poleyn wing
    limb(knee + V(0, 0.02, -0.005), ank, 0.07, 0.052, B, M=W, seg=10)
    limb(ank, toe, 0.05, 0.034, B, M=W, seg=8)
    # raised leg (right): thigh forward, shin upright, foot flat
    hip, knee, ank, toe = V(0.13, 0.0, 0.55), V(0.16, -0.34, 0.52), V(0.16, -0.31, 0.08), V(0.16, -0.49, 0.03)
    limb(hip, knee, 0.11, 0.082, B, M=W, seg=10)
    ball(knee + V(0, -0.02, 0.0), 0.085, B, M=W, u=10, v=5)
    ball(knee + V(0, -0.075, 0.0), 0.055, B, M=W, sc=(1.35, 0.45, 1.2), u=8, v=4)
    limb(knee + V(0, 0.0, -0.03), ank, 0.078, 0.056, B, M=W, seg=10)
    ball(ank, 0.058, B, M=W, u=8, v=5)
    limb(ank + V(0, 0, -0.03), toe, 0.062, 0.04, B, M=W, seg=8)
    # hips, fauld and belt
    limb((0, 0.02, 0.80), (0, 0.02, 0.46), 0.17, 0.24, B, M=W, seg=12)
    cyl((0, 0.02, 0.73), 0.185, 0.185, 0.07, B, seg=12, M=W, smooth=True)  # belt
    for k, x in enumerate((-0.13, 0.0, 0.13)):  # three tassets hanging over the thighs
        sheet(lambda u, v, x=x: W @ Vector((x + (u - 0.5) * 0.15, -0.2 - 0.09 * v - 0.025 * math.sin(u * math.pi),
                                            0.72 - 0.3 * v)), 2, 2, 0.012, B)
    # torso: rounded breastplate with a centre ridge, plackart
    limb((0, 0.02, 0.76), (0, -0.01, 1.05), 0.16, 0.21, B, M=W, seg=12)
    ball((0, -0.035, 0.95), 0.2, B, M=W, sc=(1.0, 0.8, 0.86), u=10, v=5)
    limb((0, -0.19, 0.80), (0, -0.2, 1.0), 0.018, 0.018, B, M=W, seg=6)
    ball((0, -0.08, 0.80), 0.16, B, M=W, sc=(1.05, 0.85, 0.4), u=10, v=4)
    for s in (-1, 1):  # three-lame pauldrons
        for j, (dx, z, r, sz) in enumerate(((0.245, 1.07, 0.145, 0.72), (0.29, 0.985, 0.125, 0.5))):
            ball((s * dx, -0.02, z), r, B, M=W, sc=(1.08, 1.05, sz), u=10, v=5)
    # sword upright in front of the raised knee, point in the plinth; both hands on the pommel
    SY = -0.56
    prism([(-0.065, 0.78), (0.065, 0.78), (0.055, -0.05), (0.0, -0.2), (-0.055, -0.05)], 0.035, B, W @ T(0, SY, 0))
    box((0, SY - 0.019, 0.38), (0.018, 0.006, 0.74), B, W)  # fuller
    limb((-0.26, SY, 0.8), (0.26, SY, 0.8), 0.028, 0.028, B, M=W, seg=8)  # crossguard
    for s in (-1, 1):
        ball((s * 0.27, SY, 0.81), 0.035, B, M=W, u=8, v=4)
    limb((0, SY, 0.82), (0, SY, 0.97), 0.026, 0.024, B, M=W, seg=8)  # grip
    ball((0, SY, 1.0), 0.052, B, M=W, sc=(1, 0.6, 1), u=10, v=5)  # pommel
    for s in (-1, 1):  # arms: elbows out, gauntlets stacked over the pommel
        sh, el = V(s * 0.25, -0.03, 1.0), V(s * 0.28, -0.29, 0.85)
        ha = V(s * 0.03, SY + 0.01, 1.05 + (0.045 if s > 0 else 0.0))
        limb(sh, el, 0.075, 0.064, B, M=W, seg=10)
        ball(el, 0.068, B, M=W, u=10, v=6)
        ball(el + V(s * 0.03, 0.02, 0), 0.05, B, M=W, sc=(0.5, 1.3, 1.2), u=8, v=5)  # couter wing
        limb(el, ha, 0.06, 0.05, B, M=W, seg=10)
        limb(el + (ha - el) * 0.6, el + (ha - el) * 0.86, 0.068, 0.078, B, M=W, seg=10)  # gauntlet cuff
        ball(ha, 0.064, B, M=W, sc=(1.3, 1.05, 0.8), u=10, v=6)
    # gorget, great helm bowed over the sword, a rounded crest roll
    limb((0, -0.03, 1.02), (0, -0.05, 1.12), 0.12, 0.08, B, M=W, seg=14)
    Hm = W @ T(0, -0.06, 1.1) @ R(16, 'X')
    cyl((0, 0, 0.0), 0.126, 0.13, 0.24, B, seg=12, M=Hm, smooth=True)
    ball((0, 0, 0.24), 0.13, B, M=Hm, sc=(1, 1, 0.55), u=12, v=5)
    box((0, -0.124, 0.165), (0.19, 0.02, 0.026), 'kamien_sadza', Hm)  # eye slit
    limb((0, -0.135, 0.02), (0, -0.135, 0.22), 0.016, 0.016, B, M=Hm, seg=6)  # nasal ridge
    ball((0, 0.01, 0.33), 0.05, B, M=Hm, sc=(0.45, 2.3, 1.0), u=10, v=5)  # crest roll
    # cloak: from behind the pauldrons, folds, pooled on the plinth behind the kneeling foot
    def cloak(u, v):
        x = (u - 0.5) * (0.5 + 0.22 * v) + 0.03 * v
        z = 1.09 - 1.16 * v
        y = 0.12 + 0.1 * v + 0.035 * math.sin(u * math.pi * 7) * (0.25 + v)
        y += 0.05 * math.sin(v * math.pi) * (1 - abs(u - 0.5) * 2)
        if z < 0.02:
            y += (0.02 - z) * 1.3
            z = 0.02
        return W @ Vector((x, y, z))

    sheet(cloak, 6, 6, 0.03, B)
    for s in (-1, 1):  # clasps
        ball((s * 0.19, 0.06, 1.1), 0.035, B, M=W, u=8, v=4)


def plinth(M, u, z, w, h, d=None, y=0.0):
    d = d or w
    box((u, y, z + h / 2), (w, d, h), STD, M)
    box((u, y, z + h - 0.15), (w + 0.4, d + 0.4, 0.3), STJ, M)
    box((u, y, z + 0.15), (w + 0.5, d + 0.5, 0.3), STJ, M)


def pinnacle(c, w, h, mat=None):
    mat = mat or STJ
    x, y, z = c
    box((x, y, z + 0.6), (w, w, 1.2), mat)
    cyl((0, 0, 0), w * 0.72, 0.05, h, mat, seg=4, M=T(x, y, z + 1.2) @ R(45, 'Z'))
    ball((x, y, z + 1.2 + h), w * 0.14, 'zloto' if not GOTH else STJ, u=6, v=4)


def _lancet(hw, spring, seg):
    R_ = 2 * hw
    pts = []
    for i in range(seg + 1):  # left half: centre at (+hw, spring), from angle 180 to 120 deg
        a = math.radians(180 - 60 * i / seg)
        pts.append((hw + R_ * math.cos(a), spring + R_ * math.sin(a)))
    for i in range(1, seg + 1):  # right half: centre at (-hw, spring), from 60 to 0 deg
        a = math.radians(60 - 60 * i / seg)
        pts.append((-hw + R_ * math.cos(a), spring + R_ * math.sin(a)))
    return pts


def lancet_crown(hw):
    return 2 * hw * math.sin(math.radians(60))


def opening(M, u, w, spring, z0, depth, back='kamien_sadza', glass=None):
    """Dark (or glowing) opening fill set back by `depth` (gives the arch its shadow)."""
    if GOTH:
        pts = [(w / 2, 0.0)] + list(reversed(_lancet(w / 2, spring, arc_segs(w / 2)))) + [(-w / 2, 0.0)]
        pts = [(-w / 2, 0.0)] + _lancet(w / 2, spring, arc_segs(w / 2)) + [(w / 2, 0.0)]
        pts = list(reversed(pts))
    else:
        pts = opening_pts(w, spring, seg=8)
    prism(pts, 0.1, glass or back, M @ T(u, -depth, z0), y0=0.0, back=False, sides=False)


def arch_wall(M, u0, u1, z0, z1, w, spring, mat, y0=0.0, d=0.8):
    """Wall panel u0..u1 x z0..z1 with one opening (width w, springing at spring above z0) centred."""
    u = (u0 + u1) / 2
    hw = w / 2
    if GOTH:
        arc = _lancet(hw, spring, arc_segs(hw))
    else:
        arc = [(hw * math.cos(math.pi - math.pi * k / 8), spring + hw * math.sin(math.pi - math.pi * k / 8))
               for k in range(9)]
    top = z1 - z0
    # piers left and right of the opening
    block(M, u0, u - hw, z0, z1, y0, y0 + d, mat, bottom=False)
    block(M, u + hw, u1, z0, z1, y0, y0 + d, mat, bottom=False)
    # spandrel above the arc (concave polygon in local XZ)
    pts = [(-hw, spring)] + arc[1:-1] + [(hw, spring), (hw, top), (-hw, top)]
    pts = [(x, z) for x, z in pts]
    prism(list(reversed(pts)), d, mat, M @ T(u, 0, z0), y0=y0, back=False)
    # soffit (intrados) faces inside the opening
    for i in range(len(arc) - 1):
        (xa, za), (xb, zb) = arc[i], arc[i + 1]
        bm = kit.bm
        a0 = M @ T(u, 0, z0) @ Vector((xa, y0, za))
        b0 = M @ T(u, 0, z0) @ Vector((xb, y0, zb))
        a1 = M @ T(u, 0, z0) @ Vector((xa, y0 + d, za))
        b1 = M @ T(u, 0, z0) @ Vector((xb, y0 + d, zb))
        vs = [bm.verts.new(p) for p in (a0, b0, b1, a1)]
        bm.faces.new(vs)
        kit._paint(vs, STD)


def arch_ring(M, u, w, spring, z0, y, ring=0.75, depth=0.35, key=True):
    if GOTH:
        hw = w / 2
        inner = _lancet(hw, spring, arc_segs(hw))
        outer = _lancet(hw + ring, spring, arc_segs(hw))
        pts = [(-hw - ring, 0)] + [(x, z) for x, z in outer] + [(hw + ring, 0), (hw, 0)] + \
              list(reversed(inner)) + [(-hw, 0)]
        pts = [(x, z) for x, z in pts if z >= spring - 1e-6 or z == 0]
        pts = [(-hw - ring, spring)] + outer[1:-1] + [(hw + ring, spring), (hw, spring)] + list(reversed(inner))[1:-1] + [(-hw, spring)]
        prism(list(reversed(pts)), depth, STJ, M @ T(u, 0, z0), y0=y, back=False)
        if key:
            cz = spring + lancet_crown(hw)
            box((u, y + depth / 2 + 0.1, z0 + cz + ring * 0.4), (0.9, depth + 0.4, ring * 1.4), STJ, M)
    else:
        voussoir_arch(M @ T(u, 0, z0), w, spring, ring=ring, n=11, depth=depth, y0=y,
                      mats=(STJ, ST))


def balustrade(M, u0, u1, z, h=1.4, y=0.0, mat=None):
    mat = mat or COL
    block(M, u0, u1, z, z + 0.3, y - 0.3, y + 0.35, STJ)
    block(M, u0, u1, z + h - 0.25, z + h, y - 0.35, y + 0.4, STJ)
    n = max(2, int((u1 - u0) / 0.75))
    for i in range(n):
        uu = u0 + (i + 0.5) * (u1 - u0) / n
        if LITE:  # a square waisted baluster, no caps between its halves
            zs, bm = (z + 0.3, z + 0.3 + (h - 0.55) * 0.5, z + h - 0.25), kit.bm
            wide = (0.13, 0.18, 0.11)
            if z > 20:  # high on the galleries: straight
                zs, wide = (zs[0], zs[2]), (0.17, 0.13)
            rings = [[bm.verts.new(M @ Vector((uu + a * q, y + b * q, zz))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                     for zz, q in zip(zs, wide)]
            for lo_, hi_ in zip(rings, rings[1:]):
                for j in range(4):
                    bm.faces.new((lo_[j], lo_[(j + 1) % 4], hi_[(j + 1) % 4], hi_[j]))
            kit._paint([q for ring in rings for q in ring], mat, False)
            continue
        cyl((uu, y, z + 0.3), 0.16, 0.22, (h - 0.55) * 0.5, mat, seg=6, M=M, smooth=True)
        cyl((uu, y, z + 0.3 + (h - 0.55) * 0.5), 0.22, 0.13, (h - 0.55) * 0.5, mat, seg=6, M=M, smooth=True)


# --------------------------------------------------------------------------------------------- shell

GATES = (0, 2, 4, 6)  # sides with a gate tower (east, north, west, south)
# 2026-12-17 fix (owner in the game: "the entrances are closed", "the gate on the other side leads to nothing"): one
# open main gate on side 4 (Blender -X = map south, the way out to the town): portcullis raised, a paved passage
# through the tower and a walled cut through the stands onto the sand. The other three gates are shut: oak doors behind
# a lowered portcullis (2 and 6 are the fighters' gates, their small gates in the arena wall get a lowered grille).
OPEN_K = 4
CUT_W = 4.5  # half width of the open passage (the tower's gate is 9 wide)
CUT_WALL = 0.7  # its side walls (to the tower's gate piers at +-5.2)


def bays_of(k, L):
    """Bay edges along side k (local x 0..L): cardinal sides leave the middle TW for the tower."""
    if k in GATES:
        half = (L - TW) / 2
        n = 2
        left = [half * i / n for i in range(n + 1)]
        right = [L - half + half * i / n for i in range(n + 1)]
        return [(left[i], left[i + 1]) for i in range(n)] + [(right[i], right[i + 1]) for i in range(n)]
    n = 5
    return [(L * i / n, L * (i + 1) / n) for i in range(n)]


RAIL_H = 3.8  # 2026-12-17 critic: a third of the ground arcade's opening (about 11-12.6 to the crown)


def arcade_rail(M, u, hw):
    """A low stone balustrade across a ground-arcade arch (the critic, 2026-12-17: the dark pointed arches beside the
    open gate read as doors from 30-40 studs): a solid dado, square balusters and a rail, set in the wall's thickness
    (y 0..1), ends let into the jambs."""
    a, b = u - hw - 0.05, u + hw + 0.05
    block(M, a, b, 0.0, 1.0, 0.15, 0.85, STD, bottom=False)
    block(M, a, b, 1.0, 1.25, 0.05, 0.95, STJ, bottom=False)
    top = RAIL_H - 0.4
    n = max(3, int(round(2 * hw / 0.7)))
    for i in range(n):
        uu = u - hw + (i + 0.5) * 2 * hw / n
        block(M, uu - 0.15, uu + 0.15, 1.25, top, 0.35, 0.65, ST, bottom=False, top=False)
    block(M, a, b, top, RAIL_H, 0.05, 0.95, STJ)


def ground_order(M, u0, u1, k, bi):
    w = u1 - u0
    ow = w - 3.0
    spring = 8.4 if not GOTH else 6.6
    arch_wall(M, u0, u1, 0.0, Z1, ow, spring, ST, d=1.0)
    opening(M, (u0 + u1) / 2, ow, spring, 0.0, 4.0)
    # the walkway's back wall the whole bay wide (seen past the dark fill at an angle, the hollow under the stands
    # was open into the arena)
    block(M, u0, u1, 0.0, ZTOP_STAND - 0.3, -4.15, -4.0, 'kamien_sadza', bottom=False)
    arch_ring(M, (u0 + u1) / 2, ow, spring, 0.0, 1.0, ring=0.8, depth=0.4)
    lantern(M @ T(0, -3.9, 0), (u0 + u1) / 2, 5.2)  # the walkway behind the arches is lit
    arcade_rail(M, (u0 + u1) / 2, ow / 2)
    # banded stone on the piers (alternate courses of light stone standing proud)
    for side in (0, 1):
        pa, pb = (u0, u0 + 1.5) if side == 0 else (u1 - 1.5, u1)
        z = 0.0
        i = 0
        while z < Z1 - 0.8:
            if i % 2 == 0:
                block(M, pa + 0.05, pb - 0.05, z + 0.05, z + 0.95, 1.0, 1.18, STJ, bottom=False)
            z += 1.0
            i += 1
    # plinth course at the foot
    block(M, u0, u1, 0.0, 0.9, 1.0, 1.45, STD, bottom=False)


def pier_dress(M, u, k, edge=False, L=None):
    """What stands in front of a pier: (a) a fluted half column through the ground order and a rich column in the
    upper order; (b) a stepped buttress with a canopied bronze knight and a pinnacle above the parapet."""
    if not GOTH:
        column(M, u, 1.0, 0.9, Z1 - 0.2, 0.75, mat=STJ, order='tuscan', half=True)
        column(M, u, 0.9, Z1 + 1.8, Z2 - 0.2, 0.62, mat=COL, order='rich', half=True)
        if edge:
            for zz in (Z1 + 0.4, Z2 + 0.4):
                box((u, 1.5, zz), (2.2, 1.2, 0.8), STJ, M)
    else:
        steps = ((0.0, Z1 - 1.5, 3.2, 2.4), (Z1 - 1.5, Z2 - 1.0, 2.2, 1.9), (Z2 - 1.0, ZT + 1.2, 1.3, 1.5))
        for (za, zb, dep, wid) in steps:
            block(M, u - wid / 2, u + wid / 2, za, zb, 1.0, 1.0 + dep, ST, bottom=False)
            cap = M @ T(u, 1.0 + dep, zb) @ R(90, 'Z')
            prism([(0.0, 0.0), (-dep, 0.0), (0.0, 0.0 + min(1.4, dep * 0.6))], wid + 0.2, STJ, cap)
        # canopied niche with a bronze knight on the ground-order step
        y = 1.0 + 3.2
        nrm = (M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))
        if V4:  # a small champion statue (heroes.py) on the niche plinth, the class turning round the building
            plinth(M, u, 4.2, 1.9, 0.8, 2.6, y=y + 0.9)
            p = M @ Vector((u, y + 0.5, 5.0))
            STATUES.append((('warrior', 'hunter', 'cleric', 'mage')[len(STATUES) % 4], p.x, p.y, p.z,
                            math.degrees(math.atan2(nrm.y, nrm.x)) + 90, 4.1))
        elif V3:  # the barracks' kneeling knight (sword point on the plinth), small, on a deeper plinth
            plinth(M, u, 4.2, 1.9, 0.8, 2.6, y=y + 0.9)
            p = M @ Vector((u, y + 0.25, 5.0))
            kneel(p.x, p.y, p.z, rot=math.degrees(math.atan2(nrm.y, nrm.x)) + 90, K=3.0)
        else:
            plinth(M, u, 4.2, 1.8, 0.8, 1.4, y=y + 0.4)
            p = M @ Vector((u, y + 0.4, 5.0))
            knight(p.x, p.y, p.z, rot=math.degrees(math.atan2(nrm.y, nrm.x)) + 90, K=4.2, mat='braz',
                   weapon='sword' if (int(u) + k) % 2 == 0 else 'spear')
        cm = M @ T(u, y + 0.5, 9.6)
        box((0, 0, 0), (2.4, 2.0, 0.35), STJ, cm)
        cyl((0, 0, 0.17), 1.25, 0.05, 2.6, STJ, seg=4, M=cm @ R(45, 'Z'))
        pt = M @ Vector((u, 1.0 + 1.5 * 0.5, ZT + 1.2))
        keep = True
        if V3 and L is not None:  # about a third fewer: none beside the corner piers, two per plain side
            if edge:
                keep = False
            elif k not in GATES:
                keep = abs(u - L / 5) < 0.5 or abs(u - 4 * L / 5) < 0.5
        if keep:
            pinnacle((pt.x, pt.y, pt.z), 1.3, 4.5)
        else:
            box((pt.x, pt.y, pt.z + 0.5), (1.5, 1.5, 1.0), STJ)  # plain capped top


def upper_order(M, u0, u1, k, bi, statue_here):
    w = u1 - u0
    ow = w - 2.6
    if not GOTH:
        spring = 5.6
        arch_wall(M, u0, u1, Z1, Z2, ow, spring, ST, y0=-0.2, d=1.0)
        opening(M, (u0 + u1) / 2, ow, spring, Z1, 3.0)
        arch_ring(M, (u0 + u1) / 2, ow, spring, Z1, 0.8, ring=0.6, depth=0.3)
        balustrade(M, u0 + 1.3, u1 - 1.3, Z1 + 1.8, h=1.3, y=0.2)
        if statue_here:
            c = M @ Vector(((u0 + u1) / 2, -1.2, Z1 + 1.8))
            nrm = (M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))
            plinth(M, (u0 + u1) / 2, Z1 + 1.8, 1.6, 0.9, 1.4, y=-1.2)
            knight(c.x, c.y, c.z + 0.9, rot=math.degrees(math.atan2(nrm.y, nrm.x)) + 90, K=4.6, mat='marmur',
                   weapon='sword' if bi % 2 == 0 else 'spear')
    else:
        spring = 4.0
        arch_wall(M, u0, u1, Z1, Z2, ow, spring, ST, y0=-0.2, d=1.0)
        hw = ow / 2
        # tracery window: glowing glass behind two lights and a rose. The glass stands 0.15 proud of the inner
        # walkway's back wall: in the same plane (as before 2026-12-17) the two fought, and the critic saw lines and
        # rings in the windows (in the game the glass would flicker)
        opening(M, (u0 + u1) / 2, ow, spring, Z1 + 1.2, -0.05, glass='witraz' if (k + bi) % 3 == 0 else 'witraz_b')
        arch_ring(M, (u0 + u1) / 2, ow, spring, Z1, 0.8, ring=0.55, depth=0.3)
        uc = (u0 + u1) / 2
        block(M, uc - 0.18, uc + 0.18, Z1 + 1.2, Z1 + spring + 2.2, -0.3, 0.6, STJ)  # mullion
        for s in (-1, 1):
            m2 = M @ T(uc + s * hw / 2, 0, Z1 + 1.2)
            sub = [(-hw / 2 + 0.2, spring + 0.6)] + _lancet(hw / 2 - 0.2, spring + 0.6, 3 if LITE else 4)[1:-1] + \
                  [(hw / 2 - 0.2, spring + 0.6)]
            for i in range(len(sub) - 1):
                (xa, za), (xb, zb) = sub[i], sub[i + 1]
                limb((xa, 0.3, za), (xb, 0.3, zb), 0.12, 0.12, STJ, seg=4, M=m2, smooth=False)
        rose = M @ T(uc, 0.3, Z1 + 1.2 + spring + lancet_crown(hw) * 0.62) @ R(-90, 'X')
        cyl((0, 0, -0.2), hw * 0.42, hw * 0.42, 0.4, STJ, seg=12, M=rose)
        cyl((0, 0, 0.2), hw * 0.3, hw * 0.3, 0.05, 'witraz_b', seg=12, M=rose)
        block(M, u0 + 1.3, u1 - 1.3, Z1, Z1 + 1.2, -0.2, 1.1, STJ)  # sill


def entablature(M, u0, u1, z, frieze=True):
    block(M, u0, u1, z, z + 0.5, 0.8, 1.35, STJ, bottom=True)
    if frieze and not GOTH:
        meander(M, u0, u1, z + 0.68, h=0.95, y=0.95, mat='kamien_jasny', bg='kamien_sadza')
        dentils(M, u0, u1, z + 2.0, y=1.3, mat=STJ)
        cornice(M, u0, u1, z + 2.0, proj=2.0)
    else:
        # corbel table (small arches on corbels) under a string course
        u = u0 + 0.6
        while u < u1 - 0.6:
            block(M, u - 0.25, u + 0.25, z + 0.5, z + 1.2, 1.0, 1.7, STJ)
            u += 1.6
        block(M, u0, u1, z + 1.2, z + 1.6, 0.8, 1.9, STJ)


def attic(M, u0, u1, k, bi):
    z0, z1 = Z3, ZT
    if not GOTH:
        block(M, u0, u1, Z2 + 1.8, z1, 0.0, 0.9, ST, bottom=False)
        uc = (u0 + u1) / 2
        # recessed panel with a medallion or a small lit window
        block(M, uc - 2.6, uc + 2.6, z0 + 1.0, z1 - 1.6, 0.9, 1.05, STD, bottom=False)
        block(M, uc - 2.9, uc + 2.9, z0 + 0.7, z0 + 1.0, 0.9, 1.25, STJ)
        block(M, uc - 2.9, uc + 2.9, z1 - 1.6, z1 - 1.3, 0.9, 1.25, STJ)
        if (bi + k) % 2 == 0:
            medallion(M, uc, (z0 + z1) / 2 - 0.2, r=1.45, y=1.05)
        else:
            block(M, uc - 0.7, uc + 0.7, z0 + 1.8, z1 - 2.4, 1.05, 1.08, 'okna', bottom=False)
            block(M, uc - 0.95, uc + 0.95, z0 + 1.55, z0 + 1.8, 1.05, 1.4, STJ)
        for uu in (u0 + 0.6, u1 - 0.6):  # pilasters
            block(M, uu - 0.6, uu + 0.6, Z2 + 1.8, z1 - 0.9, 0.9, 1.5, STJ, bottom=False)
        cornice(M, u0, u1, z1 - 0.9, proj=1.6)
    else:
        block(M, u0, u1, Z2 + 1.6, Z3 + 2.2, 0.0, 0.9, ST)  # (its underside closes the slot over the band)
        # the shadow course over the windows: a recessed dark band, closed (it used to be open to the gallery's back
        # wall, whose back faces Roblox does not draw: a see-through slot between the stained-glass windows)
        block(M, u0, u1, Z2 - 0.1, Z2 + 1.7, -0.6, -0.2, 'kamien_sadza', back=True)
        parapet(M @ T(u0, 0.5, 0), u1 - u0, Z3 + 2.2, h=1.6, d=1.0, w=1.5, gap=1.0, merlon_h=2.0)


def shell():
    for k in range(8):
        M, L = side_frame(k, FAC)
        bays = bays_of(k, L)
        for bi, (u0, u1) in enumerate(bays):
            ground_order(M, u0, u1, k, bi)
            upper_order(M, u0, u1, k, bi, statue_here=(not GOTH) and ((k in GATES and bi in (1, 2)) or (k not in GATES and bi == 2)))
            attic(M, u0, u1, k, bi)
        # entablatures run over the whole side except the tower
        spans = [(0, L)] if k not in GATES else [(0, (L - TW) / 2), ((L + TW) / 2, L)]
        for (a, b) in spans:
            entablature(M, a, b, Z1, frieze=True)
            if not GOTH:
                entablature(M, a, b, Z2 - 0.2, frieze=False)
        edges = sorted({round(u, 3) for b in bays for u in b})
        for u in edges:
            pier_dress(M, u, k, edge=(u < 0.01 or u > L - 0.01), L=L)
        inner_face(k)
    oct_ring(FAC_IN - 0.9, FAC + 1.0, ZT - 0.5, ZT - 0.2, 'plyty', inner=False, outer=False)
    # the slab over the ground walkway, now with its underside (seen from the walkway); the walkway's paving
    oct_ring(FAC_IN - 0.9, FAC + 1.0, ZTOP_STAND - 0.3, ZTOP_STAND, 'plyty', bottom=True)  # closed: one way out
    oct_ring(FAC - 4.2, FAC + 1.0, -0.4, 0.0, 'plyty', bottom=True)
    for i in range(8):
        corner_pier(i)


def corner_pier(i):
    """Rusticated corner pier between two sides: alternating long/short blocks, a niche brazier at the upper
    order, and a gilt-tipped obelisk (a) or a crocketed pinnacle (b) above the shell."""
    p = oct_pt(FAC + 0.7, i, 0)
    ang = 22.5 + 45 * i
    Mc = T(p.x, p.y, 0) @ R(ang, 'Z')
    box((0, 0, ZT / 2), (3.0, 3.0, ZT), ST, Mc)
    z, j = 0.0, 0
    while z < ZT - 1.0:
        w = 3.7 if j % 2 == 0 else 3.3
        box((0.15, 0, z + 0.62), (w, w - 0.4, 1.1), STJ if j % 2 == 0 else ST, Mc)
        z += 1.25
        j += 1
    box((0.3, 0, Z1 + 0.6), (4.2, 3.8, 0.7), STJ, Mc)
    box((0.3, 0, Z2 + 0.2), (4.2, 3.8, 0.7), STJ, Mc)
    top = ZT + 0.2
    box((0, 0, top + 0.6), (3.6, 3.6, 1.2), STJ, Mc)
    if not GOTH:
        cyl((0, 0, top + 1.2), 1.0, 0.45, 5.4, ST, seg=4, M=Mc @ R(45, 'Z'))
        cyl((0, 0, top + 6.6), 0.45, 0.02, 1.0, 'zloto', seg=4, M=Mc @ R(45, 'Z'))
    else:
        pinnacle((p.x, p.y, top + 1.2), 1.6, 6.5)


def inner_face(k):
    """Inner face of the shell above the stands: two arcaded storeys (a deep walkway behind the lower one, a lit
    gallery behind the upper one), columns between the bays, banners hanging from the cornice, and over the gate
    towers a grand box with a crest. (a) adds a striped velarium on the diagonal sides."""
    Mi, Li = side_frame(k, FAC_IN, inward=True)
    zA = ZTOP_STAND
    zB = ZTOP_STAND + 9.6
    zC = ZT - 0.5
    gate = k in GATES
    if gate:
        cut = [(0, (Li - TW) / 2), ((Li + TW) / 2, Li)]
        bays = [(a + (b - a) * i / 2, a + (b - a) * (i + 1) / 2) for a, b in cut for i in range(2)]
    else:
        bays = [(Li * i / 5, Li * (i + 1) / 5) for i in range(5)]
    t = (Mi @ Vector((1, 0, 0)) - Mi @ Vector((0, 0, 0)))
    n = (Mi @ Vector((0, 1, 0)) - Mi @ Vector((0, 0, 0)))
    for bi, (a, b) in enumerate(bays):
        u = (a + b) / 2
        ow = (b - a) - 2.4
        spA = 4.4 if not GOTH else 3.4
        arch_wall(Mi, a, b, zA, zB, ow, spA, ST, y0=-0.1, d=1.0)
        opening(Mi, u, ow, spA, zA, 2.95)
        arch_ring(Mi, u, ow, spA, zA, 0.9, ring=0.6, depth=0.3)
        # walkway back wall and ceiling, kept behind the outer windows' glass (their plane is 0.15 further out); the
        # ceiling used to run 0.4 past it and showed as a dark line across the windows
        block(Mi, a, b, zA, zB, -3.1, -3.0, STD, bottom=False)
        block(Mi, a, b, zB - 0.35, zB, -3.0, -0.1, STD, bottom=True)
        lantern(Mi @ T(0, -2.9, 0), u, zA + 3.4)
        owB = ow - 1.0
        spB = 3.6 if not GOTH else 2.6
        arch_wall(Mi, a, b, zB + 1.2, zC, owB, spB, ST, y0=-0.1, d=1.0)
        block(Mi, a, b, zB + 1.2, zC, -2.4, -2.0, STD, bottom=False)  # gallery back wall and ceiling
        block(Mi, a, b, zC - 0.35, zC, -2.4, -0.1, STD, bottom=True)
        opening(Mi, u, owB, spB, zB + 1.2, 1.95, glass='witraz' if V4 else ('okna' if bi % 2 == 0 else ('witraz_b' if GOTH else 'okna')))
        arch_ring(Mi, u, owB, spB, zB + 1.2, 0.9, ring=0.5, depth=0.3)
        balustrade(Mi, a + 1.4, b - 1.4, zB + 1.2, h=1.2, y=1.0)
        if bi % 2 == 1:
            banner(Mi @ Vector((u, 1.3, zC - 0.6)), t, n, 2.6, 8.5, seed=k * 3 + bi, arms=True)
    for (a, b) in bays:
        for uu in (a, b):
            column(Mi, uu, 1.2, zA, zB - 0.1, 0.55, mat=COL, order='tuscan', half=True)
            column(Mi, uu, 1.2, zB + 1.2, zC - 0.2, 0.45, mat=COL, order='rich' if not GOTH else 'tuscan', half=True)
    spans = [(0, Li)] if not gate else [(0, (Li - TW) / 2), ((Li + TW) / 2, Li)]
    for (a, b) in spans:
        block(Mi, a, b, zB, zB + 1.2, 0.9, 1.6, STJ)
        if not GOTH:
            meander(Mi, a, b, zB + 0.15, h=0.8, y=1.6)
        block(Mi, a, b, zC - 0.2, zC + 0.5, 0.9, 1.9, STJ)
        dentils(Mi, a, b, zC - 0.2, y=1.0, mat=STJ)
    if gate:
        # grand box over the tower: one tall arch, a balcony and the crest
        a, b = (Li - TW) / 2, (Li + TW) / 2
        u = (a + b) / 2
        arch_wall(Mi, a, b, zA, zC, 10.0, 9.0, ST, y0=-0.1, d=1.4)
        opening(Mi, u, 10.0, 9.0, zA, 3.0 if k != OPEN_K else 0.2, glass=None)
        arch_ring(Mi, u, 10.0, 9.0, zA, 1.3, ring=1.0, depth=0.45)
        block(Mi, a + 2.0, b - 2.0, zA + 4.2, zA + 4.6, 1.0, 3.2, STJ)
        balustrade(Mi, a + 2.2, b - 2.2, zA + 4.6, h=1.2, y=3.0)
        for s in (-1, 1):
            column(Mi, u + s * 7.0, 1.6, zA, zC - 0.2, 0.75, mat=COL, order='rich')
            banner(Mi @ Vector((u + s * 3.2, 1.8, zA + 13.8)), t, n, 2.4, 7.0, seed=k + s, arms=False)
        cm = Mi @ T(u, 1.6, zC - 3.4)
        crest(frame(cm @ Vector((0, 0, 0)), t, -n), 1.9, 0.3, field='sztandar', rim=STJ, swords='zloto')
        if V3 and k == 2:
            honour_box(Mi, a, b, u, zA)
    if not GOTH and not gate:
        velarium(k)


def honour_box(Mi, a, b, u, zA):
    """v03: the honour box over the north gate: a wider balcony, a red-and-gold cloth canopy on gilt-capped posts
    with a scalloped valance, three carved seats and two braziers."""
    zb = zA + 4.6
    block(Mi, a + 1.2, b - 1.2, zA + 4.0, zb, 1.0, 5.4, STJ)  # deeper balcony floor
    balustrade(Mi, a + 1.4, b - 1.4, zb, h=1.2, y=5.2)
    for s in (-1, 1):
        pu = u + s * 6.0
        limb(tuple(Mi @ Vector((pu, 5.0, zb))), tuple(Mi @ Vector((pu, 5.0, zb + 6.6))), 0.22, 0.2, 'drewno', seg=8)
        ball(tuple(Mi @ Vector((pu, 5.0, zb + 6.9))), 0.38, 'zloto', u=8, v=4)
        p = Mi @ Vector((u + s * 7.4, 4.2, zb))
        fire_basket(p.x, p.y, h=2.4, z0=p.z)

    def canopy(uu, vv):
        x = u + (uu - 0.5) * 13.2
        y = 0.6 + vv * 4.6
        z = zb + 8.4 - vv * 1.9 - math.sin(uu * math.pi) * 0.25 * vv
        return Mi @ Vector((x, y, z))

    sheet(canopy, 8, 3, 0.1, 'sztandar_kraj')
    for j in range(9):  # scalloped valance in navy with a gilt edge
        x0 = u - 6.6 + 13.2 * j / 9
        x1 = u - 6.6 + 13.2 * (j + 1) / 9

        def val(uu, vv, x0=x0, x1=x1):
            x = x0 + (x1 - x0) * uu
            return Mi @ Vector((x, 5.25, zb + 6.5 - vv * (0.7 + 0.45 * math.sin(uu * math.pi))))

        sheet(val, 3, 1, 0.06, 'sztandar')
    block(Mi, u - 6.7, u + 6.7, zb + 6.42, zb + 6.62, 5.2, 5.35, 'zloto')
    for s in (-1, 0, 1):  # carved seats, the middle one a throne
        su = u + s * 2.6
        hgt = 3.6 if s == 0 else 2.6
        block(Mi, su - 0.8, su + 0.8, zb, zb + 1.0, 1.2, 2.6, 'drewno')
        block(Mi, su - 0.8, su + 0.8, zb, zb + hgt, 1.0, 1.35, 'drewno')
        block(Mi, su - 0.6, su + 0.6, zb + 1.0, zb + 1.15, 1.35, 2.5, 'sztandar_kraj')
        ball(tuple(Mi @ Vector((su, 1.15, zb + hgt + 0.2))), 0.22, 'zloto', u=6, v=4)


def velarium(k):
    """Striped awning over the top rows of a diagonal side, on masts standing on the shell."""
    Mi, Li = side_frame(k, FAC_IN, inward=True)
    n_strips = 8
    for j in range(n_strips):
        u0, u1 = Li * j / n_strips, Li * (j + 1) / n_strips

        def P(uu, vv, u0=u0, u1=u1):
            x = u0 + (u1 - u0) * uu
            y = 1.5 + vv * 11.0
            z = ZT + 2.5 - vv * 4.0 - math.sin(vv * math.pi) * 0.8 - math.sin(uu * math.pi) * 0.35
            return Mi @ Vector((x, y, z))

        sheet(P, 2, 4, 0.08, 'sztandar' if j % 2 == 0 else 'plotno')
    for uu in (0.0, Li):
        p = Mi @ Vector((uu, 0.4, ZT - 0.5))
        limb((p.x, p.y, p.z), (p.x, p.y, p.z + 6.5), 0.18, 0.14, 'drewno', seg=6)
        ball((p.x, p.y, p.z + 6.6), 0.25, 'zloto', u=6, v=4)


def gate_doors(M, pts, gw):
    """A shut gate: two oak leaves filling the lancet (frame M at the leaves' face, local -y into the gate), a dark
    seam between them, iron straps and studs."""
    prism(list(reversed(pts)), 0.5, 'drewno', M, y0=-0.5)
    block(M, -0.09, 0.09, 0.0, gw * 1.3, 0.0, 0.06, 'kamien_sadza', bottom=False)  # the seam
    for zz in (1.4, 3.9, 6.4):
        for sgn in (-1, 1):
            a, b = (-gw / 2 + 0.3, -0.25) if sgn < 0 else (0.25, gw / 2 - 0.3)
            block(M, a, b, zz, zz + 0.32, 0.0, 0.1, 'metal', bottom=True)
            for uu in (a + 0.5, b - 0.5):
                box((uu, 0.14, zz + 0.16), (0.2, 0.1, 0.2), 'metal', M)
    for sgn in (-1, 1):  # ring handles
        cyl((0, 0, 0), 0.45, 0.45, 0.08, 'metal', seg=8, M=M @ T(sgn * 0.75, 0.12, 4.9) @ R(-90, 'X'))


def portcullis_down(M, hw, spring):
    """A lowered portcullis inside the lancet (half width hw, springing at `spring`): bars to the ground, cross bars,
    each cut to the arch so nothing pokes through the stone."""
    R_ = 2 * hw

    def half(z):  # the lancet's half width at height z
        if z <= spring:
            return hw
        dz = z - spring
        return max(0.0, hw - R_ + math.sqrt(max(0.0, R_ * R_ - dz * dz)))

    for i in range(7):
        x = -hw + 0.8 + i * (2 * hw - 1.6) / 6
        top = spring
        while half(top + 0.1) > abs(x) + 0.12 and top < spring + R_:
            top += 0.1
        box((x, 0, top / 2), (0.24, 0.24, top), 'metal', M)
    for zz in (1.2, 3.4, 5.6, 7.8, 10.0, 12.2):
        w = half(zz + 0.12) - 0.08
        if w > 0.4:
            box((0, 0, zz), (2 * w, 0.2, 0.24), 'metal', M)


CUT_FIRES = set()  # kit.FIRES indices of the passage's wall lanterns (the render lights them softer)


def passage_courses(M0, sgn, y0, y1, z0, z1, seed=0, ch=1.0):
    """Coursed blocks on a passage wall (the face at x = sgn * CUT_W in the open gate's frame M0, facing into the
    passage): dark grey blocks (a few of the arena wall's grey) standing 0.06 proud of sooty joints, every other
    course half a block on."""
    if sgn > 0:
        Mw = M0 @ T(CUT_W, y0, 0) @ R(90, 'Z')
    else:
        Mw = M0 @ T(-CUT_W, y1, 0) @ R(-90, 'Z')
    L = y1 - y0
    r = random.Random(seed)
    z = z0
    course = 0
    while z1 - z > 0.4:
        zb = min(z1, z + ch)
        u = 0.0
        first = True
        while u < L - 0.3:
            bl = 2.4 * r.uniform(0.8, 1.2) * (0.5 if first and course % 2 else 1.0)
            first = False
            e = min(u + bl, L)
            if L - e < 0.7:
                e = L
            mat = STD if r.random() > 0.15 else ST
            block(Mw, u + 0.04, e - 0.04, z + 0.04, zb - 0.04, 0.0, 0.06, mat, bottom=False, sides=False)
            u = e
        z = zb
        course += 1


def open_passage():
    """The main gate's way in (side OPEN_K): a walled cut through the arena wall, the stands and the gallery, from the
    tower's open gate to the sand, paved, with gate piers and fire baskets at the sand, lanterns on its walls and the
    gallery walkway crossing it on a bridge. Everything of the podium, the stands and the gallery inside the cut is
    sliced off first (bisect, then delete)."""
    M0, _ = side_frame(OPEN_K, 0.0)  # local x along the side (0 at its middle), local y = apothem, z up
    inv = M0.inverted()
    wout = CUT_W + CUT_WALL
    bm = kit.bm

    def loc(co):
        return inv @ co

    def pick():
        out = []
        for f in bm.faces:
            ps = [loc(v.co) for v in f.verts]
            if all(29.0 < q.y < 61.5 and q.z < 11.5 for q in ps):
                out.append(f)
        return out

    for side in (-1, 1):
        fs = pick()
        vs = list({v for f in fs for v in f.verts})
        es = list({e for f in fs for e in f.edges})
        plane = M0 @ Vector((side * wout, 0, 0))
        nrm = (M0 @ Vector((1, 0, 0)) - M0 @ Vector((0, 0, 0))).normalized()
        bmesh.ops.bisect_plane(bm, geom=vs + es + fs, plane_co=plane, plane_no=nrm, dist=1e-4)
    drop = []
    for f in pick():
        c = loc(f.calc_center_median())
        if abs(c.x) < wout - 1e-3 and 0.1 < c.z < 11.45 and (39.2 < c.y < 56.95 or (10.9 < c.z and c.y < 61.05)):
            drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    a0, a1, h = PODIUM
    # the paving from the sand's edge out through the tower to the threshold (critic 2026-12-17: the cream passage
    # was brighter than the arena; now the dark grey of the arena wall's plinth, a sooty joint every 3 studs)
    block(M0, -CUT_W, CUT_W, -0.3, 0.04, a0 - 0.1, FAC + TD, 'kamien_ciemny', bottom=False)
    for i in range(int((FAC + TD - a0) / 3.0)):
        y = a0 + 1.5 + i * 3.0
        block(M0, -CUT_W, CUT_W, 0.04, 0.06, y, y + 0.25, 'kamien_sadza', bottom=False)
    # side walls: stepped with the rows, a coping on each step
    segs = [(a1 + ROW_D * i, a1 + ROW_D * (i + 1), PODIUM[2] + ROW_H * (i + 1) + 0.9) for i in range(ROWS)]
    segs.append((GALLERY, FAC_IN, ZTOP_STAND + 1.25))
    for sgn in (-1, 1):
        ua, ub = sorted((sgn * CUT_W, sgn * wout))
        for (ya, yb, top) in segs:
            block(M0, ua, ub, 0.0, top, ya, yb, 'kamien_sadza', bottom=False, back=True)
            passage_courses(M0, sgn, ya, yb, 0.7, top - 0.05, seed=int(ya * 10) + sgn)
            block(M0, ua - 0.12, ub + 0.12, top, top + 0.25, ya - 0.02, yb + 0.02, STJ, back=True)
            block(M0, ua - 0.06 if sgn > 0 else ua, ub if sgn > 0 else ub + 0.06, 0.0, 0.7, ya, yb, STD,
                  bottom=False, back=True)  # plinth course inside the cut
        # the gate piers at the sand, with fire baskets
        pa, pb = (CUT_W - 0.2, wout + 1.0)
        ua, ub = (pa, pb) if sgn > 0 else (-pb, -pa)
        block(M0, ua, ub, 0.0, h + 2.4, a0 - 0.7, a1 + 0.6, ST, bottom=False, back=True)
        block(M0, ua - 0.2, ub + 0.2, h + 2.4, h + 2.8, a0 - 0.9, a1 + 0.8, STJ, back=True)
        block(M0, ua - 0.2, ub + 0.2, 0.0, 0.6, a0 - 0.9, a1 + 0.8, STD, bottom=False, back=True)
        tv = (M0 @ Vector((1, 0, 0)) - M0 @ Vector((0, 0, 0)))
        nv = -(M0 @ Vector((0, 1, 0)) - M0 @ Vector((0, 0, 0)))
        emblem(frame(M0 @ Vector(((ua + ub) / 2, a0 - 0.7, h * 0.55)), tv, nv), 0.75, 0.12, field='sztandar',
               charge='zloto')
        p = M0 @ Vector(((ua + ub) / 2, (a0 + a1) / 2, h + 2.8))
        fire_basket(p.x, p.y, h=2.2, z0=p.z)
        # wall lanterns facing into the cut
        for y in (a1 + ROW_D * 1.5, a1 + ROW_D * 3.5):
            fp = M0 @ Vector((sgn * CUT_W, y, 0))
            nn = (M0 @ Vector((-sgn, 0, 0)) - M0 @ Vector((0, 0, 0))).normalized()
            Mw = frame(fp, nn.cross(Vector((0, 0, 1))), nn)
            lantern(Mw @ T(0, -0.45, 0), 0.0, 4.6)
            CUT_FIRES.add(len(kit.FIRES))
            kit.FIRES.append(tuple(Mw @ Vector((0, 0.6, 4.6))))
    # the tower's gate passage gets the same coursing on its jambs, up to the vault's springing
    for sgn in (-1, 1):
        passage_courses(M0, sgn, FAC_IN, FAC + TD - 0.6, 0.0, 7.2, seed=50 + sgn)
    # the gallery walkway crosses the cut on a bridge with a balustrade to the arena
    block(M0, -wout, wout, ZTOP_STAND - 0.5, ZTOP_STAND + 0.01, GALLERY, FAC_IN, STJ, back=True)
    balustrade(M0, -CUT_W, CUT_W, ZTOP_STAND + 0.01, h=1.2, y=GALLERY + 0.3)
    block(M0, -CUT_W, CUT_W, ZTOP_STAND - 1.1, ZTOP_STAND - 0.5, GALLERY - 0.1, GALLERY + 0.5, STJ, back=True)


def two_sided(bm):
    """Roblox draws a face from its front only. A lone face (glass, a dark opening fill, a sand inlay) has no
    neighbours for recalc_face_normals to agree with, so about half of them came out facing away: in the game the
    stained glass and the openings read as holes. Each lone face gets a back copy 0.01 behind it."""
    lone = [f for f in bm.faces if all(e.is_boundary for e in f.edges)]
    for f in lone:
        n = f.normal.copy()
        vs = [bm.verts.new(v.co - n * 0.01) for v in reversed(f.verts)]
        g = bm.faces.new(vs)
        g.material_index = f.material_index
        g.smooth = f.smooth
    print('  two-sided faces', len(lone), flush=True)


def tower(k):
    M, L = side_frame(k, FAC)
    u0, u1 = (L - TW) / 2, (L + TW) / 2
    uc = (u0 + u1) / 2
    d0, d1 = -3.0, TD
    top = TH
    north = k == LANTERN_K
    gw0 = 9.0
    gsp = 9.6 if not GOTH else 7.2
    if V3:
        tower_body_v3(M, u0, u1, uc, d0, d1, top)
    else:
        # body: ashlar on the faces
        kit.ashlar(M @ T(u0, d1, 0), TW, 0.0, top, holes=[(TW / 2 - 5.2, TW / 2 + 5.2, 0, 15.6),
                                                          (TW / 2 - 1.6, TW / 2 + 1.6, 26.0, 33.0)],
                   size=(3.0, 1.5), seed=k * 7, depth=0.25, light=0.25, dark=0.2)
        block(M, u0, uc - 5.2, 0.0, top, d0, d1, 'fuga', bottom=False)
        block(M, uc + 5.2, u1, 0.0, top, d0, d1, 'fuga', bottom=False)
        block(M, uc - 5.2, uc + 5.2, 15.6, top, d0, d1, 'fuga', bottom=False)
    arch_wall(M, uc - 5.2, uc + 5.2, 0.0, 15.6, gw0, gsp, STD, y0=d0, d=d1 - d0)
    if not V3:
        for s, uu in ((-1, u0), (1, u1)):  # side faces
            Ms = M @ T(uu, d1, 0) @ R(-90 * s, 'Z')
            kit.ashlar(Ms if s > 0 else M @ T(uu, d0, 0) @ R(90, 'Z'), d1 - d0, 0.0, top, size=(3.0, 1.5),
                       seed=k * 11 + s, depth=0.22, quoins=(True, False))
    # the great gate: coffered barrel, portcullis half up, glowing passage
    gw, gs = 9.0, 9.6
    gm = M @ T(uc, d1, 0)
    if GOTH:
        pts = [(-gw / 2, 0.0)] + _lancet(gw / 2, gs - 2.4, arc_segs(gw / 2)) + [(gw / 2, 0.0)]
        if k != OPEN_K:  # shut: oak doors with iron straps where the dark fill was (the open gate goes through)
            gate_doors(gm @ T(0, -6.0, 0), pts, gw)
        arch_ring(M, uc, gw, gs - 2.4, 0.0, d1, ring=1.3, depth=0.5)
        for j, r in enumerate((1.9, 2.5)):
            arch_ring(M, uc, gw + r * 1.2, gs - 2.4, 0.0, d1 - 0.3 - j * 0.3, ring=0.5, depth=0.3, key=False)
    else:
        prism(list(reversed(opening_pts(gw, gs))), 0.12, 'kamien_sadza', gm @ T(0, -6.0, 0), y0=0.0, back=False,
              sides=False)
        voussoir_arch(gm, gw, gs, ring=1.3, n=13, depth=0.55, y0=0.0, mats=(STJ, ST))
        voussoir_arch(gm, gw + 3.0, gs, ring=0.55, n=17, depth=0.3, y0=-0.2, mats=(STJ, STJ))
        # coffers on the soffit (seen into the gate)
        for j in range(3):
            for i in range(7):
                a = math.pi * (i + 0.5) / 7
                c = Vector((math.cos(a) * gw / 2 * 0.96, -1.0 - j * 1.8, gs + math.sin(a) * gw / 2 * 0.96))
                box(c, (0.9, 1.2, 0.9), STD, gm, rot=(math.degrees(a) - 90, 'Y'))
    # portcullis: raised into the vault over the open gate, down to the ground in the shut ones
    pm = gm @ T(0, -1.2, 0)
    if k == OPEN_K or not GOTH:
        lift = 4.4 if k == OPEN_K else 0.0
        for i in range(7):
            x = -gw / 2 + 0.8 + i * (gw - 1.6) / 6
            box((x, 0, gs - 1.0 + 2.6 + lift), (0.22, 0.22, 7.0), 'metal', pm)
            cyl((x, 0, gs - 1.0 - 0.9 + lift), 0.0001 + 0.15, 0.0, 0.0001 + 0.7, 'metal', seg=4, M=pm, rot=(180, 'X'))
        for j in range(3):
            box((0, 0, gs + 0.2 + j * 2.0 + lift), (gw - 1.2, 0.2, 0.22), 'metal', pm)
    else:
        portcullis_down(pm, gw / 2, gs - 2.4)
    # gate jambs: niches with statues left and right
    for s in (-1, 1):
        nu = uc + s * (gw / 2 + 2.7)
        nm = M @ T(nu, d1, 0)
        if GOTH:
            pts = [(-1.3, 0)] + _lancet(1.3, 6.6, 4) + [(1.3, 0)]
        else:
            pts = opening_pts(2.6, 7.2, seg=6)
        prism(list(reversed(pts)) if GOTH else pts, 0.1, 'kamien_sadza', nm @ T(0, -1.1, 1.0), y0=0.0, back=False,
              sides=False)
        nrm = (M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))
        if V3:
            tv = (M @ Vector((1, 0, 0)) - M @ Vector((0, 0, 0)))
            emblem(frame(M @ Vector((nu, d1 - 0.95, 4.6)), tv, nrm), 0.95, 0.16, field='sztandar', charge='zloto')
            block(M, nu - 1.1, nu + 1.1, 1.0, 1.35, d1 - 1.1, d1 + 0.5, STJ)  # niche sill
            lantern(M @ T(0, d1 - 1.0, 0), nu, 7.6)
            kit.FIRES.append(tuple(M @ Vector((nu, d1 - 0.2, 6.0))))
            # free-standing kneeling knight on a tall plinth before the gate, facing the street
            pu, py = uc + s * 7.0, d1 + 4.6
            box((pu, py, 0.9), (3.6, 6.2, 1.8), STD, M)
            box((pu, py, 1.95), (4.1, 6.7, 0.3), STJ, M)
            box((pu, py, 0.15), (4.3, 6.9, 0.3), STJ, M)
            emblem(frame(M @ Vector((pu, py + 3.12, 0.95)), tv, nrm), 0.55, 0.08, field='sztandar', charge='zloto')
            p = M @ Vector((pu, py, 2.1))
            if V4:  # a standing champion in dark bronze, lit from below in front
                pair = {0: ('hunter', 'mage'), 2: ('warrior', 'cleric'), 4: ('mage', 'hunter'), 6: ('warrior', 'cleric')}[k]
                STATUES.append((pair[0] if s < 0 else pair[1], p.x, p.y, p.z,
                                math.degrees(math.atan2(nrm.y, nrm.x)) + 90, 8.6))
            else:
                kneel(p.x, p.y, p.z, rot=math.degrees(math.atan2(nrm.y, nrm.x)) + 90, K=5.0)
            kit.FIRES.append(tuple(M @ Vector((pu, py + 5.5, 1.2))))  # warm uplight on the knight
        else:
            plinth(M, nu, 0.0, 2.2, 1.0, 1.4, y=d1 + 0.2)
            p = M @ Vector((nu, d1 - 0.2, 1.0))
            knight(p.x, p.y, p.z, rot=math.degrees(math.atan2(nrm.y, nrm.x)) + 90, K=5.6, mat=FIG,
                   weapon='sword' if s < 0 else 'spear')
        if not GOTH:
            column(M, nu + s * 2.0, d1 + 0.5, 0.0, 14.4, 0.7, mat=COL, order='rich')
            column(M, nu - s * 2.0, d1 + 0.5, 0.0, 14.4, 0.7, mat=COL, order='rich')
    # entablature over the gate, inscription band and the great crest
    if not GOTH:
        block(M, u0 - 0.3, u1 + 0.3, 14.4, 15.0, d1, d1 + 1.4, STJ)
        meander(M, u0, u1, 15.2, h=1.1, y=d1 + 0.1)
        cornice(M, u0, u1, 16.5, proj=1.8)
    else:
        block(M, u0, u1, 15.0, 15.6, d1, d1 + 1.2, STJ)
    cm = M @ T(uc, d1 + 0.6, 21.5)
    crest(frame(cm @ Vector((0, 0, 0)), (M @ Vector((1, 0, 0)) - M @ Vector((0, 0, 0))),
                -(M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))), 2.6, 0.4, field='sztandar',
          rim='zloto' if not GOTH else STJ, swords='zloto')
    block(M, uc - 3.6, uc + 3.6, 17.6, 18.0, d1, d1 + 0.6, 'zloto' if not GOTH else STJ)
    # windows of the gate chamber
    for s in (-1, 1):
        wu = uc + s * 4.8
        kit.window(M @ T(0, d1, 0), wu, 25.5, 2.0, 5.0, True, shutters=False)
    kit.window(M @ T(0, d1, 0), uc, 26.0, 2.6, 6.6, True, shutters=False)
    # banners either side of the crest
    t = (M @ Vector((1, 0, 0)) - M @ Vector((0, 0, 0)))
    n = (M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))
    for s in (-1, 1):
        topp = M @ Vector((uc + s * 6.0, d1 + 0.4, 34.5))
        banner(topp, t, n, 3.2, 11.0, seed=k + s, arms=True)
    # machicolations and battlements
    mz = top - 3.2
    u = u0 - 0.6
    while u < u1 + 0.6:
        cyl((u, d1 + 0.5, mz - 1.2), 0.18, 0.45, 1.2, STJ, seg=4, M=M)
        u += 1.4
    block(M, u0 - 0.9, u1 + 0.9, mz, mz + 0.5, d0 - 0.9, d1 + 1.1, STJ)
    parapet(M @ T(u0 - 0.9, d1 + 0.6, 0), TW + 1.8, mz + 0.5, h=1.3, d=1.0)
    parapet(M @ T(u1 + 0.9, d0 - 0.4, 0) @ R(180, 'Z'), TW + 1.8, mz + 0.5, h=1.3, d=1.0)
    # corner turrets
    for s, uu in ((-1, u0), (1, u1)):
        tc = M @ Vector((uu, d1, mz - 6))
        cyl(tuple(tc), 0.4, 2.0, 2.4, STJ, seg=10)
        cyl((tc.x, tc.y, tc.z + 2.4), 2.0, 2.0, 7.4, ST, seg=10)
        for j in range(5):
            a = 2 * math.pi * j / 5
            box((tc.x + math.cos(a) * 2.0, tc.y + math.sin(a) * 2.0, tc.z + 6.0), (0.3, 0.3, 1.1), 'okna')
        if GOTH:
            cyl((tc.x, tc.y, tc.z + 9.8), 2.4, 0.08, 9.0, 'dach', seg=8)
            ball((tc.x, tc.y, tc.z + 18.9), 0.3, 'zloto', u=6, v=4)
        else:
            cyl((tc.x, tc.y, tc.z + 9.8), 2.4, 2.4, 0.4, STJ, seg=10)
            cyl((tc.x, tc.y, tc.z + 10.2), 2.5, 0.1, 3.6, 'dach', seg=10)
            ball((tc.x, tc.y, tc.z + 13.9), 0.28, 'zloto', u=6, v=4)
    # roof / lantern
    rc = M @ Vector((uc, (d0 + d1) / 2, top))
    if north:
        lantern_spire(rc)
    elif GOTH:
        cyl((rc.x, rc.y, rc.z - 2.6), (TW / 2) * 0.9, 0.2, 18.0, 'dach', seg=4, rot=None,
            M=I4 @ T(0, 0, 0))
        ball((rc.x, rc.y, rc.z + 15.6), 0.5, 'zloto', u=6, v=4)
    else:
        cyl((rc.x, rc.y, rc.z - 2.7), TW / 2 * 0.95, TW / 2 * 0.25, 4.2, 'dach', seg=4,
            M=I4 @ T(0, 0, 0))
        mast = (rc.x, rc.y, rc.z + 1.5)
        limb(mast, (rc.x, rc.y, rc.z + 9.0), 0.15, 0.12, 'metal', seg=6)
        sheet(lambda u, v: Vector((rc.x + u * 4.2, rc.y + 0.05 * math.sin(u * 6), rc.z + 8.8 - v * (1.6 - u * 1.1))),
              4, 1, 0.1, 'sztandar')


def tower_body_v3(M, u0, u1, uc, d0, d1, top):
    """v03 gate tower in the same grey gothic stone as the shell (no brick box): a smooth body closed at the back
    (no hollow top seen from the stands), string courses, clasping corner buttresses with set-offs, a blind lancet
    arcade over the gate and a tall tracery window lighting the gate chamber."""
    for (a, b, za) in ((u0, uc - 5.2, 0.0), (uc + 5.2, u1, 0.0), (uc - 5.2, uc + 5.2, 15.6)):
        block(M, a, b, za, top, d0, d1, ST, bottom=False, back=True)
    for z in (15.6, 24.0, 34.6):  # string courses round the front and sides
        block(M, u0 - 0.3, u1 + 0.3, z, z + 0.6, d0, d1 + 0.45, STJ, bottom=True)
    for s, uu in ((-1, u0), (1, u1)):  # clasping buttresses, three set-offs
        for (za, zb, dep) in ((0.0, 15.6, 1.6), (15.6, 34.6, 1.1), (34.6, top - 3.4, 0.6)):
            a, b = (uu - 0.6, uu + 1.8) if s < 0 else (uu - 1.8, uu + 0.6)
            block(M, a, b, za, zb, d1 - 0.2, d1 + dep, STJ if za == 0.0 else ST, bottom=False)
            cap = M @ T((a + b) / 2, d1 + dep, zb) @ R(90, 'Z')
            prism([(0.0, 0.0), (-dep, 0.0), (0.0, min(1.2, dep * 0.9))], b - a + 0.1, STJ, cap)
        # side faces get the same courses and a slit window
        for zz in (19.0, 28.0):
            sm = M @ T(uu + s * 0.05, (d0 + d1) / 2, 0) @ R(-90 * s, 'Z')
            block(sm, -0.35, 0.35, zz, zz + 2.6, 0.0, 0.1, 'okna', bottom=False, sides=False)
            block(sm, -0.8, 0.8, zz + 2.6, zz + 3.1, 0.0, 0.4, STJ)
    # blind arcade between the courses over the gate: five lancets with colonettes
    n = 5
    w = (u1 - u0 - 5.0) / n
    for i in range(n):
        u = u0 + 2.5 + w * (i + 0.5)
        if abs(u - uc) < 0.1:
            continue  # the middle bay holds the crest
        pts = [(-w / 2 + 0.35, 0.0)] + _lancet(w / 2 - 0.35, 3.6, 4)[1:-1] + [(w / 2 - 0.35, 0.0)]
        prism(list(reversed(pts)), 0.1, STD, M @ T(u, d1 - 0.15, 16.4), y0=0.0, back=False, sides=False)
        for ss in (-1, 1):
            cyl((u + ss * (w / 2 - 0.2), d1 + 0.15, 16.2), 0.2, 0.2, 3.8, STJ, seg=6, M=M)
        arch_ring(M, u, w - 0.7, 3.6, 16.4, d1 + 0.2, ring=0.3, depth=0.25, key=False)


def lantern_spire(rc):
    """The Arena Lantern: a square stage, an open octagonal lantern with a great fire and a roof to ~68."""
    x, y, z = rc
    box((x, y, z - 2.7 + 2.5), (12.0, 12.0, 5.0), ST)
    for j, zz in enumerate((z + 2.3, z + 4.9)):
        box((x, y, zz), (12.8 - j * 0.6, 12.8 - j * 0.6, 0.4), STJ)
    base = z + 5.1
    R8 = 4.6
    oct_post = []
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        p = (x + math.cos(a) * R8, y + math.sin(a) * R8)
        oct_post.append(p)
        if GOTH:
            box((p[0], p[1], base + 4.2), (0.8, 0.8, 8.4), STJ, rot=(math.degrees(a), 'Z'))
        else:
            cyl((p[0], p[1], base), 0.42, 0.38, 8.4, COL, seg=10, smooth=True)
            cyl((p[0], p[1], base + 8.0), 0.45, 0.65, 0.5, STJ, seg=8)
    for i in range(8):  # arches between the posts
        a0, a1 = oct_post[i], oct_post[(i + 1) % 8]
        mid = ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2)
        ang = math.degrees(math.atan2(a1[1] - a0[1], a1[0] - a0[0]))
        Ma = T(mid[0], mid[1], base + 6.3) @ R(ang, 'Z')
        L = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
        prism(arch_pts(L - 0.8, 0.0, 0.45, seg=6), 0.5, STJ, Ma)
        box((0, 0, 0.6 + L / 2 * 0.95), (L, 0.6, 0.5), STJ, Ma)
    # fire bowl and the great flame
    FIRE = (x, y, base + 3.2)
    kit.FIRES.append((x, y, base + 6.0))
    cyl((x, y, base), 0.9, 0.7, 1.6, 'metal', seg=8)
    cyl((x, y, base + 1.6), 1.0, 3.0, 1.8, 'metal', seg=10)
    ball((x, y, base + 3.3), 2.7, 'zar', sc=(1, 1, 0.3), u=10, v=4)
    flame_drop((x, y, base + 3.3), 1.9, 6.2, 'ogien', lean=(0.2, -0.1), u=8, v=5)
    for i in range(5):
        a = 2 * math.pi * i / 5
        flame_drop((x + math.cos(a) * 1.4, y + math.sin(a) * 1.4, base + 3.2), 0.9, 3.0, 'ogien',
                   lean=(math.cos(a) * 0.3, math.sin(a) * 0.3), u=6, v=4)
    # roof
    rz = base + 8.9
    cyl((x, y, rz), 5.6, 5.6, 0.5, STJ, seg=8, rot=None)
    if GOTH:
        cyl((x, y, rz + 0.5), 5.2, 0.12, LANTERN_TOP + 8 - rz, 'dach', seg=8)
        ball((x, y, LANTERN_TOP + 8.3), 0.45, 'zloto', u=8, v=4)
    else:
        cyl((x, y, rz + 0.5), 5.3, 2.0, 3.5, 'dach', seg=8)
        cyl((x, y, rz + 4.0), 2.0, 0.12, 4.5, 'dach', seg=8)
        ball((x, y, rz + 8.6), 0.5, 'zloto', u=8, v=4)
        limb((x, y, rz + 8.6), (x, y, rz + 11.0), 0.08, 0.06, 'zloto', seg=6)
    for i in range(4):  # gilt pinnacles at the stage corners
        a = math.radians(45 + 90 * i)
        pinnacle((x + math.cos(a) * 8.2, y + math.sin(a) * 8.2, z + 5.1), 0.9, 2.8)


# --------------------------------------------------------------------------------------------- inside

def stands():
    z = PODIUM[2]
    for i in range(ROWS):
        a0 = STAND0 + i * ROW_D
        oct_ring(a0, a0 + ROW_D, z, z + ROW_H, 'plyty' if i % 2 == 0 else 'plyty_jasne', outer=False)
        oct_ring(a0 + 0.1, a0 + 1.0, z + ROW_H, z + ROW_H + 0.35, 'drewno', inner=True, outer=True)  # bench
        z += ROW_H
    oct_ring(GALLERY, FAC_IN, z, z + 0.01, 'plyty', inner=False, outer=False)
    # aisles with steps and a gilt crest panel above each vomitorium
    for k in range(8):
        Mi, Li = side_frame(k, STAND0, inward=True)
        for frac in (0.5,):
            u = Li * frac
            for i in range(ROWS * 2):
                zz = PODIUM[2] + i * ROW_H / 2
                block(Mi, u - 1.0, u + 1.0, zz, zz + ROW_H / 2 + 0.02, -(i + 1) * ROW_D / 2 - 0.05, -i * ROW_D / 2,
                      STJ, bottom=False)


def podium():
    a0, a1, h = PODIUM
    oct_ring(a0, a1, 0.0, h, ST)
    oct_ring(a0 - 0.3, a1 + 0.2, h, h + 0.35, STJ)
    for k in range(8):
        Mi, Li = side_frame(k, a0, inward=True)
        gate = k in (2, 6)
        n = 6
        for i in range(n):
            u = Li * (i + 0.5) / n
            if gate and abs(u - Li / 2) < Li / n:
                continue
            # relief panels: a frame with a carved crest or crossed swords inside
            block(Mi, u - 2.0, u + 2.0, 0.6, h - 0.5, 0.0, 0.12, STD, bottom=False)
            block(Mi, u - 2.2, u + 2.2, 0.4, 0.6, 0.0, 0.25, STJ)
            block(Mi, u - 2.2, u + 2.2, h - 0.5, h - 0.3, 0.0, 0.25, STJ)
            if i % 2 == 0:
                crossed_swords(Mi @ T(u, 0.2, h / 2 - 0.05), 1.05, mat=STJ if GOTH else 'zloto')
            else:
                emblem(frame(Mi @ Vector((u, 0.2, h / 2)), (Mi @ Vector((1, 0, 0)) - Mi @ Vector((0, 0, 0))),
                             -(Mi @ Vector((0, 1, 0)) - Mi @ Vector((0, 0, 0)))), 0.9, 0.12,
                       field='sztandar', charge=STJ)
        if gate:  # the fighters' gates in the arena wall (starts at y = +-25)
            u = Li / 2
            prism(list(reversed(opening_pts(4.2, 2.0))), 0.1, 'kamien_sadza', Mi @ T(u, -1.9, 0), y0=0.0, back=False,
                  sides=False)
            voussoir_arch(Mi @ T(u, 0, 0), 4.2, 2.0, ring=0.6, n=9, depth=0.4)
            # the fighters' gate is shut while no match runs: a lowered iron grille before the dark door
            for i in range(5):
                x = -1.6 + i * 0.8
                top = 2.0 + math.sqrt(max(0.0, 2.1 ** 2 - x * x)) - 0.1
                box((u + x, 0.12, top / 2), (0.16, 0.16, top), 'metal', Mi)
            for zz in (0.9, 2.3):
                box((u, 0.12, zz), (3.9, 0.12, 0.16), 'metal', Mi)
        # braziers on the wall at the corners
        p = oct_pt(a0 + 1.0, k, h + 0.35)
        fire_basket(p.x, p.y, h=2.6, z0=p.z)


def sand_floor():
    oct_disc(SAND, 0.0, 'piasek')
    # mosaic ring: two bands of alternating tiles with a gilt-free chevron between, around the whole sand
    bm = kit.bm
    for (a0, a1, n, mats) in ((31.0, 32.6, 14, ('mozaika_a', 'kamien_jasny')),
                              (32.8, 34.2, 28, ('mozaika_b', 'mozaika_a')),
                              (34.4, 35.6, 14, ('kamien_jasny', 'mozaika_a'))):
        for i in range(8):
            for j in range(n):
                f0, f1 = j / n, (j + 1) / n
                p = []
                for (a, f) in ((a0, f0), (a0, f1), (a1, f1), (a1, f0)):
                    c0, c1 = oct_pt(a, i, 0.06), oct_pt(a, i + 1, 0.06)
                    p.append(c0.lerp(c1, f))
                vs = [bm.verts.new(q) for q in p]
                bm.faces.new(vs)
                kit._paint(vs, mats[(j + i) % 2])
    # starting marks: inlaid circles at the starts
    for sy in (-25, 25):
        cyl((0, sy, 0.0), 2.6, 2.6, 0.08, 'mozaika_a', seg=16)
        cyl((0, sy, 0.0), 2.0, 2.0, 0.1, 'kamien_jasny', seg=16)


def cover():
    # central dais (1.2) with an 8-ray rosette
    # (from 0.0 its own top lies in the floor disc's plane: they flicker)
    oct_ring(5.6 if LITE else 0.0, 6.0, 0.0, 1.2, ST, inner=False)
    oct_ring(5.6, 6.3, 1.2, 1.45, STJ, inner=False)
    oct_disc(5.6, 1.2, 'plyty_jasne')
    for i in range(8):
        a = math.radians(45 * i)
        Mr = T(0, 0, 1.22) @ R(math.degrees(a), 'Z')
        prism([(0.0, 0.0), (0.8, 2.0), (0.0, 4.8), (-0.8, 2.0)], 0.05, 'mozaika_a' if i % 2 else 'mozaika_b',
              Mr @ R(90, 'X'), y0=0.0)
    cyl((0, 0, 1.2), 1.2, 1.2, 0.12, 'zloto', seg=16)
    if V3:
        for (x, y) in ((14.0, 9.0), (-14.0, -9.0), (-14.0, 9.0), (14.0, -9.0)):
            (war_pillar4 if V4 else war_pillar)(x, y)
        chain_ring()
    # two whole columns, two broken ones (point symmetric around the centre, starts stay clear)
    for (x, y, whole) in () if V3 else ((14.0, 9.0, True), (-14.0, -9.0, True), (-14.0, 9.0, False), (14.0, -9.0, False)):
        if whole:
            box((x, y, 0.4), (3.6, 3.6, 0.8), STD)
            column(I4, x, y, 0.8, 8.5, 1.15, mat=COL, order='rich' if not GOTH else 'tuscan')
            box((x, y, 8.8), (3.4, 3.4, 0.6), STJ)
            box((x, y, 9.4), (2.6, 2.6, 0.6), STJ)
        else:
            box((x, y, 0.4), (3.6, 3.6, 0.8), STD)
            base_capital(I4, x, y, 0.8, 0.8 + 2.0, 1.15, COL, order='none')
            fluted_shaft(I4, x, y, 1.9, 4.6, 1.15, COL)
            # broken top: a jagged cap and a fallen drum beside it
            bm = kit.bm
            r = random.Random(int(x * 3 + y))
            vs = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=1.0, radius2=0.5, depth=0.9,
                                       matrix=T(x, y, 5.0))['verts']
            for v in vs:
                if v.co.z > 5.1:
                    v.co.z += r.uniform(-0.5, 0.6)
            kit._paint(vs, COL)
            ang = r.uniform(0, 360)
            fluted_shaft(T(x + 2.8, y + (1.6 if y > 0 else -1.6), 1.0) @ R(90, 'Y') @ R(ang, 'X') @ T(0, 0, -1.0),
                         0, 0, 0.0, 2.0, 1.1, COL)
    # two low walls (1.6) before the gates
    for sy in (-1, 1):
        y = sy * 16.5
        box((0, y, 0.8), (8.0, 1.4, 1.6), ST)
        box((0, y, 1.7), (8.6, 1.9, 0.25), STJ)
        for sx in (-1, 1):
            box((sx * 4.3, y, 1.0), (1.4, 2.0, 2.0), STJ)
            ball((sx * 4.3, y, 2.4), 0.45, STJ, u=8, v=4)
        emblem(frame(Vector((0, y - sy * 0.75, 0.8)), (sy, 0, 0), (0, -sy, 0)), 0.55, 0.1,
               field='sztandar', charge='zloto')
        if V3:  # carved screen: crenellated coping, sword reliefs on both faces, iron lantern posts at the ends
            for mx in (-2.6, 0.0, 2.6):
                box((mx, y, 2.15), (1.3, 1.5, 0.7), STJ)
            for face in (-1, 1):
                for px in (-2.4, 2.4):
                    block_m = frame(Vector((px, y + face * 0.72, 0.85)), (face, 0, 0), (0, face, 0))
                    crossed_swords(block_m, 0.45, mat='zloto')
            for sx in (-1, 1):
                p = (sx * 4.3, y)
                limb((p[0], p[1], 2.8), (p[0], p[1], 4.6), 0.09, 0.08, 'metal', seg=6)
                box((p[0], p[1], 4.95), (0.6, 0.6, 0.7), 'okna')
                cyl((p[0], p[1], 5.3), 0.5, 0.05, 0.45, 'metal', seg=4)


def war_pillar(x, y):
    """v03 cover: a full clustered gothic pier (same footprint and place as v02's columns), banded base with
    crossed swords, four shafts round a core, a foliate capital, and an iron fire bowl on top that lights the sand."""
    box((x, y, 0.45), (3.8, 3.8, 0.9), STD)
    box((x, y, 0.98), (3.4, 3.4, 0.2), STJ)
    oct_m = T(x, y, 0)
    cyl((0, 0, 1.08), 1.55, 1.35, 0.7, STJ, seg=8, M=oct_m)
    for i in range(4):  # crossed swords on the four faces of the base
        a = 90 * i
        n = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        tv = Vector((-n.y, n.x, 0))
        crossed_swords(frame(Vector((x, y, 0.5)) + n * 1.92, tv, n), 0.55, mat='zloto')
    z0, z1 = 1.78, 8.2
    cyl((0, 0, z0), 0.95, 0.95, z1 - z0, ST, seg=12, M=oct_m, smooth=True)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        cx, cy = math.cos(a) * 0.98, math.sin(a) * 0.98
        cyl((cx, cy, z0), 0.36, 0.36, z1 - z0, STJ, seg=8, M=oct_m, smooth=True)
        cyl((cx, cy, z0), 0.48, 0.42, 0.35, STJ, seg=8, M=oct_m)
        cyl((cx, cy, z1 - 0.35), 0.42, 0.5, 0.35, STJ, seg=8, M=oct_m)
    for zz in (3.9, 6.0):  # shaft rings
        cyl((0, 0, zz), 1.42, 1.42, 0.22, STJ, seg=12, M=oct_m)
    # foliate capital: a bell with a ring of leaves, then the abacus
    cyl((0, 0, z1), 1.3, 1.85, 0.9, STJ, seg=12, M=oct_m)
    for i in range(10):
        a = 2 * math.pi * i / 10
        ball((x + math.cos(a) * 1.55, y + math.sin(a) * 1.55, z1 + 0.55), 0.38, STJ, sc=(0.7, 0.7, 1.2), u=6, v=4)
    box((x, y, z1 + 1.15), (4.0, 4.0, 0.5), STJ)
    box((x, y, z1 + 1.5), (3.4, 3.4, 0.2), ST)
    # fire bowl on three iron legs
    h0 = z1 + 1.6
    for i in range(3):
        a = 2 * math.pi * i / 3
        limb((x + math.cos(a) * 1.3, y + math.sin(a) * 1.3, h0), (x + math.cos(a) * 0.5, y + math.sin(a) * 0.5, h0 + 1.1),
             0.12, 0.1, 'metal', seg=4, smooth=False)
    cyl((x, y, h0 + 0.9), 0.6, 1.7, 1.1, 'metal', seg=10)
    cyl((x, y, h0 + 1.95), 1.75, 1.75, 0.16, 'metal', seg=10)
    ball((x, y, h0 + 1.95), 1.45, 'zar', sc=(1, 1, 0.3), u=8, v=3)
    flame_drop((x, y, h0 + 2.0), 0.8, 2.4, 'ogien', lean=(0.1, -0.1), u=6, v=4)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        flame_drop((x + math.cos(a) * 0.8, y + math.sin(a) * 0.8, h0 + 1.95), 0.45, 1.3, 'ogien', u=5, v=3)
    kit.FIRES.append((x, y, h0 + 3.2))
    # banner hanging from the abacus on the side facing the centre
    n = Vector((-x, -y, 0)).normalized()
    banner(Vector((x, y, z1 + 0.9)) + n * 2.05, Vector((-n.y, n.x, 0)), n, 1.6, 5.2, seed=int(x + y * 3), arms=True)


def war_pillar4(x, y):
    """v04 cover pier: thicker (shaft 1.45), a moulded stepped base with crossed swords, eight shafts round the core
    with their own bases and capitals, two carved rings, a deep foliate capital with an abacus, then the fire bowl."""
    m = T(x, y, 0)
    box((x, y, 0.5), (5.4, 5.4, 1.0), STD)
    box((x, y, 1.1), (5.0, 5.0, 0.2), STJ)
    cyl((0, 0, 1.2), 2.35, 2.2, 0.5, STJ, seg=8, M=m)
    cyl((0, 0, 1.7), 2.1, 1.85, 0.35, ST, seg=8, M=m @ R(22.5, 'Z'))
    for i in range(4):
        a = 90 * i
        n = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        tv = Vector((-n.y, n.x, 0))
        crossed_swords(frame(Vector((x, y, 0.55)) + n * 2.72, tv, n), 0.7, mat='zloto')
    z0, z1 = 2.05, 8.6
    cyl((0, 0, z0), 1.45, 1.45, z1 - z0, ST, seg=16, M=m, smooth=True)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        cx, cy = math.cos(a) * 1.5, math.sin(a) * 1.5
        cyl((cx, cy, z0), 0.34, 0.34, z1 - z0, STJ, seg=8, M=m, smooth=True)
        cyl((cx, cy, z0), 0.5, 0.42, 0.4, STJ, seg=8, M=m)
        cyl((cx, cy, z1 - 0.4), 0.42, 0.5, 0.4, STJ, seg=8, M=m)
    for zz in (4.0, 6.3):
        cyl((0, 0, zz), 1.95, 1.95, 0.3, STJ, seg=16, M=m)
        cyl((0, 0, zz + 0.3), 1.8, 1.95, 0.12, ST, seg=16, M=m)
    cyl((0, 0, z1), 1.9, 2.55, 1.1, STJ, seg=16, M=m)
    for i in range(12):
        a = 2 * math.pi * i / 12
        ball((x + math.cos(a) * 2.2, y + math.sin(a) * 2.2, z1 + 0.65), 0.46, STJ, sc=(0.7, 0.7, 1.25), u=6, v=4)
        ball((x + math.cos(a + 0.26) * 2.45, y + math.sin(a + 0.26) * 2.45, z1 + 1.0), 0.3, STJ, sc=(0.8, 0.8, 1.0),
             u=6, v=4)
    box((x, y, z1 + 1.4), (5.6, 5.6, 0.55), STJ)
    box((x, y, z1 + 1.8), (5.0, 5.0, 0.25), ST)
    for i in range(4):  # small gilt bosses on the abacus corners
        a = math.radians(45 + 90 * i)
        ball((x + math.cos(a) * 3.6, y + math.sin(a) * 3.6, z1 + 1.4), 0.32, 'zloto', u=8, v=5)
    h0 = z1 + 1.95
    for i in range(3):
        a = 2 * math.pi * i / 3
        limb((x + math.cos(a) * 1.5, y + math.sin(a) * 1.5, h0), (x + math.cos(a) * 0.6, y + math.sin(a) * 0.6, h0 + 1.2),
             0.14, 0.11, 'metal', seg=4, smooth=False)
    cyl((x, y, h0 + 1.0), 0.7, 1.9, 1.2, 'metal', seg=10)
    cyl((x, y, h0 + 2.15), 1.95, 1.95, 0.18, 'metal', seg=10)
    ball((x, y, h0 + 2.15), 1.6, 'zar', sc=(1, 1, 0.3), u=8, v=3)
    flame_drop((x, y, h0 + 2.2), 0.9, 2.6, 'ogien', lean=(0.1, -0.1), u=6, v=4)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        flame_drop((x + math.cos(a) * 0.9, y + math.sin(a) * 0.9, h0 + 2.15), 0.5, 1.4, 'ogien', u=5, v=3)
    kit.FIRES.append((x, y, h0 + 3.4))
    n = Vector((-x, -y, 0)).normalized()
    banner(Vector((x, y, z1 + 1.1)) + n * 2.85, Vector((-n.y, n.x, 0)), n, 1.8, 5.6, seed=int(x + y * 3), arms=True)


def sand_pattern():
    """v04: an inlaid pattern over the whole sand: two octagonal bands of tiles, sixteen stone rays from the dais to
    the mosaic ring and lozenges between them (the starts stay plain sand)."""
    bm = kit.bm

    def band(a0, a1, n, mats, z=0.05):
        for i in range(8):
            for j in range(n):
                f0, f1 = j / n, (j + 1) / n
                p = []
                for (a, f_) in ((a0, f0), (a0, f1), (a1, f1), (a1, f0)):
                    c0, c1 = oct_pt(a, i, z), oct_pt(a, i + 1, z)
                    p.append(c0.lerp(c1, f_))
                vs = [bm.verts.new(q) for q in p]
                bm.faces.new(vs)
                kit._paint(vs, mats[(j + i) % 2])

    band(11.6, 12.8, 6, ('mozaika_a', 'kamien_jasny'))
    band(21.0, 22.0, 10, ('kamien_jasny', 'mozaika_b'))
    band(22.2, 22.8, 1, ('mozaika_a', 'mozaika_a'))
    for i in range(16):
        a = math.radians(22.5 * i + 11.25)
        d = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-d.y, d.x, 0))
        for (r0, r1) in ((6.6, 11.5), (12.9, 20.9), (22.9, 30.8)):
            if abs(d.x) < 0.25 and r1 > 20:  # keep the starts (x ~ 0, y +-25) clear
                continue
            w = 0.45 if i % 2 else 0.7
            p = [d * r0 - t * w + Vector((0, 0, 0.05)), d * r1 - t * w + Vector((0, 0, 0.05)),
                 d * r1 + t * w + Vector((0, 0, 0.05)), d * r0 + t * w + Vector((0, 0, 0.05))]
            vs = [bm.verts.new(q) for q in p]
            bm.faces.new(vs)
            kit._paint(vs, 'kamien_jasny' if i % 2 else 'mozaika_a')
        # lozenge between the rays in the outer field
        a2 = math.radians(22.5 * i + 22.5)
        d2 = Vector((math.cos(a2), math.sin(a2), 0))
        t2 = Vector((-d2.y, d2.x, 0))
        if abs(d2.x) < 0.25:
            continue
        c = d2 * 26.8 + Vector((0, 0, 0.06))
        vs = [bm.verts.new(q) for q in (c - d2 * 2.6, c + t2 * 1.4, c + d2 * 2.6, c - t2 * 1.4)]
        bm.faces.new(vs)
        kit._paint(vs, 'mozaika_b')
        vs = [bm.verts.new(q + Vector((0, 0, 0.01))) for q in (c - d2 * 1.3, c + t2 * 0.7, c + d2 * 1.3, c - t2 * 0.7)]
        bm.faces.new(vs)
        kit._paint(vs, 'kamien_jasny')


def podium_rich():
    """v04: the arena wall gets a frieze band, pilasters with lanterns between the relief panels and a pierced
    parapet of small lancets along its top."""
    a0, a1, h = PODIUM
    for k in range(8):
        Mi, Li = side_frame(k, a0, inward=True)
        gate = k in (2, 6)
        n = 6
        for i in range(n + 1):
            u = Li * i / n
            if gate and abs(u - Li / 2) < Li / n * 0.9:
                continue
            block(Mi, u - 0.45, u + 0.45, 0.0, h + 0.2, 0.0, 0.45, STJ)
            block(Mi, u - 0.6, u + 0.6, h - 0.1, h + 0.3, 0.0, 0.6, ST)
            if 0 < i < n and i % 2 == 0:
                box((u, 0.75, h - 1.2), (0.45, 0.45, 0.6), 'okna', Mi)
                cyl((0, 0, 0), 0.4, 0.05, 0.4, 'metal', seg=4, M=Mi @ T(u, 0.75, h - 0.85))
        # pierced parapet on top of the wall
        z0 = h + 0.35
        nl = 14
        for j in range(nl):
            u = Li * (j + 0.5) / nl
            if gate and abs(u - Li / 2) < 4.5:
                continue
            block(Mi, u - Li / nl / 2, u + Li / nl / 2, z0, z0 + 1.3, -0.1, 0.4, ST)
            pts = [(-0.42, 0)] + _lancet(0.42, 0.45, 3) + [(0.42, 0)]
            prism(list(reversed(pts)), 0.04, 'kamien_sadza', Mi @ T(u, 0.0, z0 + 0.15), y0=0.41, back=False, sides=False)
        block(Mi, 0.0, Li, z0 + 1.3, z0 + 1.55, -0.2, 0.5, STJ)


def chain_ring():
    """Iron chains swagged between low bollards round each pier (cover keeps its footprint; reads as a ring)."""
    for (x, y) in ((14.0, 9.0), (-14.0, -9.0), (-14.0, 9.0), (14.0, -9.0)):
        posts = []
        for i in range(6):
            a = 2 * math.pi * i / 6 + math.radians(30)
            rr = 4.4 if V4 else 3.4
            p = (x + math.cos(a) * rr, y + math.sin(a) * rr)
            posts.append(p)
            cyl((p[0], p[1], 0.0), 0.32, 0.26, 1.3, STD, seg=6)
            ball((p[0], p[1], 1.38), 0.24, 'metal', u=6, v=4)
        for i in range(6):
            a0, a1 = posts[i], posts[(i + 1) % 6]
            prev = None
            links = 5 if LITE else 8
            for j in range(links + 1):
                t = j / links
                px = a0[0] + (a1[0] - a0[0]) * t
                py = a0[1] + (a1[1] - a0[1]) * t
                pz = 1.25 - 0.55 * math.sin(math.pi * t)
                if prev:
                    limb(prev, (px, py, pz), 0.06, 0.06, 'metal', seg=4, smooth=False)
                prev = (px, py, pz)


def plaza():
    """Paved square around the building (part of the model: the city street meets it)."""
    oct_ring(FAC + 1.0, FAC + PLAZA, -0.4, 0.0, 'plyty', inner=False, outer=True)
    # steps up to each gate
    for k in GATES:
        M, L = side_frame(k, FAC)
        if k == OPEN_K:  # flat threshold, level with the passage
            block(M, (L - 12) / 2 - 2, (L + 12) / 2 + 2, -0.4, 0.04, TD, TD + 3.0, STJ, bottom=False)
            continue
        for i in range(3):
            block(M, (L - 12) / 2 - i, (L + 12) / 2 + i, -0.4, 0.4 - i * 0.27, TD + i * 1.0, TD + (i + 1) * 1.0,
                  STJ, bottom=False)
    # lamp posts and braziers on the plaza
    for k in range(8):
        M, L = side_frame(k, FAC + (9.0 if not GAME else 5.0))
        for f in (0.2, 0.8):
            p = M @ Vector((L * f, 0, 0))
            if k in GATES:
                fire_basket(p.x, p.y, h=3.6, z0=0.0)
            else:
                cyl((p.x, p.y, 0.0), 0.5, 0.35, 0.6, STD, seg=8)
                cyl((p.x, p.y, 0.6), 0.18, 0.15, 5.0, 'metal', seg=6)
                box((p.x, p.y, 5.9), (0.8, 0.8, 0.9), 'okna')
                cyl((p.x, p.y, 6.35), 0.65, 0.05, 0.6, 'metal', seg=4)
                kit.FIRES.append((p.x, p.y, 6.2))


TER = FAC + 22.0  # v03 terrace edge (apothem)
GROUND = -5.0  # v03: the town ground at the foot of the terrace (south); it rises to the north


def terrace():
    """v03: the arena stands on a stone terrace: a battered retaining wall with buttresses and a coping, a low
    parapet with lamps, and a broad flight of stairs down to the street on the south (others on east and west)."""
    for k in range(8):
        M, L = side_frame(k, TER)
        block(M, 0.0, L, -16.0, 0.0, -1.6, 0.0, ST, bottom=False)
        block(M, -0.2, L + 0.2, -0.1, 0.35, -1.6, 0.35, STJ)
        nb = 6
        stairs = k in (0, 4, 6)
        for i in range(nb + 1):  # buttresses
            u = L * i / nb
            if stairs and abs(u - L / 2) < 12:
                continue
            block(M, u - 0.9, u + 0.9, -16.0, -1.0, 0.0, 1.4, STJ if i % 2 == 0 else ST, bottom=False)
            prism([(0.0, 0.0), (-1.4, 0.0), (0.0, 1.2)], 1.9, STJ, M @ T(u, 1.4, -1.0) @ R(90, 'Z'))
        cuts = [(0.0, L)] if not stairs else [(0.0, L / 2 - 10.0), (L / 2 + 10.0, L)]
        for (a, b) in cuts:  # parapet with merlon-like posts
            block(M, a + 0.2, b - 0.2, 0.35, 1.25, -1.3, 0.1, ST)
            block(M, a, b, 1.25, 1.55, -1.45, 0.25, STJ)
            uu = a + 4.0
            while uu < b - 3.0:
                block(M, uu - 0.5, uu + 0.5, 0.35, 1.9, -1.45, 0.3, STJ)
                uu += 8.0
        if stairs:
            n_st = 10
            rise = -GROUND / n_st
            for i in range(n_st):
                z1 = -i * rise
                block(M, L / 2 - 9.0, L / 2 + 9.0, GROUND - 0.5, z1, i * 1.15, (i + 1) * 1.15, STJ if i % 2 else ST,
                      bottom=False)
            for s_ in (-1, 1):  # cheek walls and big braziers at the foot
                ua, ub = (L / 2 - 10.2, L / 2 - 9.0) if s_ < 0 else (L / 2 + 9.0, L / 2 + 10.2)
                for i in range(n_st):
                    block(M, ua, ub, GROUND - 0.5, 1.2 - i * rise, i * 1.15, (i + 1) * 1.15, STJ, bottom=False)
                p = M @ Vector(((ua + ub) / 2, n_st * 1.15 + 0.8, GROUND))
                cyl((p.x, p.y, GROUND), 1.0, 0.9, 1.6, STD, seg=8)
                fire_basket(p.x, p.y, h=3.4, z0=GROUND + 1.6)


def build():
    t = time.time()
    for name, fn in (('sand', sand_floor), ('cover', cover), ('podium', podium), ('stands', stands),
                     ('shell', shell), ('towers', lambda: [tower(k) for k in GATES]), ('plaza', plaza)):
        fn()
        print('  stage %-7s %6.1f s  verts %d' % (name, time.time() - t, len(kit.bm.verts)), flush=True)
    if V4:
        sand_pattern()
        podium_rich()
    if GOTH:
        open_passage()
    if V3:
        if not GAME:
            terrace()
        patina()


def patina():
    b, g = kit.MAT_IDX['braz'], kit.MAT_IDX['patyna']
    r = random.Random(7)
    for f in kit.bm.faces:
        if f.material_index == b and f.normal.z > 0.8 and r.random() < 0.45:
            f.material_index = g


# --------------------------------------------------------------------------------------------- scene / render

def scenery(sc):
    objs = []

    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        objs.append(o)
        return o

    r = random.Random(3)
    g = bmesh.new()  # cobbled city square beyond the plaza
    bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=1, matrix=T(0, 0, -0.45) @ S(600, 600, 1))
    obj('ground', g, kit.haze_material('ground', '#5C5A55', 0.95, dist=700.0, haze='#3A4A6A'))
    # simple town houses: a ring of dark blocks with lit windows and slate roofs (context only)
    hb, rb, wb = bmesh.new(), bmesh.new(), bmesh.new()
    for i in range(46):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(110, 190)
        x, y = math.cos(a) * d, math.sin(a) * d
        if -40 < x < 40 and y < 0:  # keep the street approach from the south open
            continue
        w, dd, h = r.uniform(9, 14), r.uniform(8, 11), r.uniform(9, 15)
        rot = math.degrees(a) + 90
        m = T(x, y, 0) @ R(rot, 'Z')
        bmesh.ops.create_cube(hb, size=1, matrix=m @ T(0, 0, h / 2) @ S(w, dd, h))
        v = bmesh.ops.create_cone(rb, cap_ends=True, segments=4, radius1=max(w, dd) * 0.75, radius2=0.1, depth=6,
                                  matrix=m @ T(0, 0, h + 3) @ R(45, 'Z') @ S(w / max(w, dd), dd / max(w, dd), 1))
        for j in range(3):
            bmesh.ops.create_cube(wb, size=1, matrix=m @ T(-w / 3 + j * w / 3, -dd / 2 - 0.05, h * 0.55) @ S(1.1, 0.1, 1.6))
    obj('houses', hb, kit.haze_material('houses', '#6E655A', 0.9, dist=600.0, haze='#3A4A6A'))
    obj('roofs', rb, kit.haze_material('roofs', '#343B47', 0.8, dist=600.0, haze='#3A4A6A'))
    wm = kit.make_material('win', '#FFB35C', 0.6, 0, 6.0)
    obj('wins', wb, wm)
    # street from the south
    g = bmesh.new()
    for i in range(0, 60):
        for j in range(-6, 7):
            x = j * 2.4 + (1.2 if i % 2 else 0) + r.uniform(-0.2, 0.2)
            y = -84 - i * 2.0
            bmesh.ops.create_cube(g, size=1.0, matrix=T(x, y, -0.4) @ S(2.1, 1.8, 0.16))
    obj('street', g, kit.haze_material('cobbles', '#6E6B66', 0.9))
    # peaks
    rock_m = kit.haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = kit.haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360), (900, -300, 300, 220),
                          (-900, -200, 330, 240)):
        rq = random.Random(int(x))
        m = T(x, y, 0) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h, matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
    return objs



# --------------------------------------------------------------------------------------------- v03 town context
# roof and chimney helpers from the city thread's barracks build (miasto-R02 koszary v4)
def gable_roof(a, b, wall_half, rise, eave_wall, over=1.8, ext=(1.0, 1.0), rows=4):
    """Steep slate roof along a->b; the slope meets the wall top (eave_wall) at the wall line and overhangs `over`.
    Alternate slate courses in two tones with gont laths (dach x0.72) at each course foot, a ridge cap."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    half = wall_half + over
    slope_k = rise / wall_half  # dz per stud
    ridge = eave_wall + rise
    eave = eave_wall - slope_k * over
    a2, b2 = a - t * ext[0], b + t * ext[1]
    L = (b2 - a2).length
    mid = (a2 + b2) / 2
    ang = math.degrees(math.atan2(t.y, t.x))
    slope = math.degrees(math.atan(slope_k))
    run = math.hypot(half, half * slope_k)
    for side in (-1, 1):
        for k in range(rows):
            f0, f1 = k / rows, min((k + 1.3) / rows, 1.0)
            fc = (f0 + f1) / 2
            dist = half * (1 - fc)
            z = eave + (ridge - eave) * fc + 0.32
            c = mid + n * side * dist + Vector((0, 0, z))
            mm = T(*c) @ R(ang, 'Z') @ R(-side * slope, 'X')
            box((0, 0, 0), (L, run * (f1 - f0) + 0.05, 0.42), ('dach', 'dach_b')[k % 2], mm)
            # lath at the course foot
            dist0 = half * (1 - f0) - 0.15
            z0 = eave + (ridge - eave) * f0 + 0.6
            box((0, 0, 0), (L + 0.1, 0.35, 0.22), 'dach_listwy',
                T(*(mid + n * side * dist0 + Vector((0, 0, z0)))) @ R(ang, 'Z') @ R(-side * slope, 'X'))
    box((0, 0, 0), (L + 0.3, 1.1, 0.9), 'dach_listwy', T(*(mid + Vector((0, 0, ridge + 0.55)))) @ R(ang, 'Z'))
    # verge boards along the open ends
    for e, p in enumerate((a2, b2)):
        for side in (-1, 1):
            q0 = p + n * side * half + Vector((0, 0, eave + 0.2))
            q1 = p + Vector((0, 0, ridge + 0.5))
            limb(q0, q1, 0.28, 0.28, 'drewno', seg=4, smooth=False)
    return ridge + 1.0


def chimney(x, y, z0, h):
    box((x, y, z0 + h * 0.35), (2.0, 2.0, h * 0.7), 'kamien_ciemny')
    box((x, y, z0 + h * 0.85), (2.0, 2.0, h * 0.3), 'kamien_sadza')  # soot near the top
    box((x, y, z0 + h + 0.25), (2.6, 2.6, 0.5), 'kamien')
    box((x, y, z0 + h + 0.62), (1.4, 1.4, 0.3), 'kamien_sadza')


# ------------------------------------------------------------------------------------------------------ statue

K = 17.0  # unit knight (kneeling, crest ~1.5) -> ~25 studs; origin on the plinth top, -y towards the street


def _ss(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def oct_r(x, y):
    return max(abs(x), abs(y), (abs(x) + abs(y)) / math.sqrt(2))


RW = 28.0  # v04: width of one town terrace ring
NRING = 5
STAIR = 7.0  # v04: length of the street stairs where the street crosses a terrace wall


def ring_h(i, x, y):
    """v04: height of town terrace ring i (0 = first ring outside the arena terrace) in the direction of (x, y):
    the town steps down to the south (-2.6 per ring) and climbs to the north (+6 per ring)."""
    r = math.hypot(x, y) or 1.0
    nf = (y / r + 1.0) / 2.0
    return GROUND + (i + 1) * (-2.6 + 8.6 * nf)


def in_street(x, y):
    return abs(x) < 15.0 and y < -TER + 2.0


def gnd4(x, y):
    r = oct_r(x, y)
    if r < TER:
        return GROUND
    i = int((r - TER) // RW)
    if i >= NRING:
        hb = ring_h(NRING - 1, x, y)
        return hb + 14.0 * _ss(TER + NRING * RW, TER + NRING * RW + 120.0, r) * (0.5 + 0.5 * (y / (math.hypot(x, y) or 1)))
    h = ring_h(i, x, y)
    if in_street(x, y):  # the street runs down the stairs: ramp over STAIR studs past each wall
        r0 = TER + i * RW + (11.6 if i == 0 else 0.0)  # ring 0: below the terrace stairs
        hp = ring_h(i - 1, x, y) if i > 0 else GROUND
        t = (r - r0) / STAIR
        if t < 1.0:
            return hp + (h - hp) * t
    return h


def gnd(x, y):
    """v03 town ground: the street falls gently to the south; hills rise north and to the sides."""
    if V4:
        return gnd4(x, y)
    if abs(x) < 16.0 and y < -TER:
        return GROUND - 0.035 * (-y - TER)
    r = oct_r(x, y)
    f = _ss(TER + 4.0, TER + 70.0, r)
    rise = 17.0 * _ss(-40.0, 230.0, y) + 5.0 * _ss(60.0, 220.0, abs(x))
    und = 1.8 * math.sin(x * 0.045 + 1.0) * math.cos(y * 0.038) + 0.9 * math.sin(x * 0.11 + y * 0.07)
    street = _ss(16.0, 40.0, abs(x)) if y < -TER else 1.0
    base = GROUND - 0.035 * max(0.0, -y - TER) * (1 - street)
    return base + f * (rise + und) * street


def house(x, y, rot, w, d, seed):
    """Half-timbered town house (context): stone plinth stepping into the slope, plaster ground floor, a jettied
    upper floor with dark studs and braces, lit windows with shutters, a door with a lamp, a steep slate roof with
    timber gables and a chimney. Front = local -y."""
    r = random.Random(seed)
    z = gnd(x, y)
    W = T(x, y, z) @ R(rot, 'Z')
    H1 = r.choice((6.5, 7.0, 7.5))
    H = H1 + r.choice((6.0, 6.5, 7.0))
    wu, du = w + 1.2, d + 1.2
    box((0, 0, -3.2), (w + 0.6, d + 0.6, 8.8), 'kamien_ciemny', W)
    box((0, 0, 0.6 + (H1 - 0.6) / 2), (w, d, H1 - 0.6), 'tynk', W)
    box((0, 0, H1 + 0.25), (wu + 0.2, du + 0.2, 0.5), 'drewno', W)
    box((0, 0, H1 + 0.5 + (H - H1 - 0.5) / 2), (wu, du, H - H1 - 0.5), r.choice(('tynk', 'tynk_b')), W)
    box((0, 0, H - 0.2), (wu + 0.3, du + 0.3, 0.4), 'drewno', W)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((sx * w / 2, sy * d / 2, 0.6 + (H1 - 0.6) / 2), (0.55, 0.55, H1 - 0.6), 'drewno', W)
            box((sx * wu / 2, sy * du / 2, H1 + 0.5 + (H - H1 - 0.5) / 2), (0.5, 0.5, H - H1 - 0.5), 'drewno', W)
    zu0, zu1 = H1 + 0.5, H - 0.4
    for sy in (-1, 1):  # studs and braces on the long faces of the upper floor
        n = max(3, int(wu / 2.7))
        for i in range(1, n):
            xi = -wu / 2 + wu * i / n
            box((xi, sy * (du / 2 + 0.03), (zu0 + zu1) / 2), (0.3, 0.12, zu1 - zu0), 'drewno', W)
        for sx in (-1, 1):
            ang = math.degrees(math.atan2(zu1 - zu0, wu / n)) * -sx
            box((sx * (wu / 2 - wu / n / 2), sy * (du / 2 + 0.05), (zu0 + zu1) / 2), (0.28, 0.12,
                math.hypot(zu1 - zu0, wu / n)), 'drewno', W, rot=(ang, 'Y'))
        box((0, sy * (du / 2 + 0.04), (zu0 + zu1) / 2 - 0.2), (wu, 0.12, 0.26), 'drewno', W)
    # windows and door on the front, a couple at the back
    Mf = W @ T(w / 2, -d / 2, 0) @ R(180, 'Z')
    Mu = W @ T(wu / 2, -du / 2, 0) @ R(180, 'Z')
    nwin = max(2, int(w / 4.2))
    door_i = r.randrange(nwin)
    for i in range(nwin):
        u = w * (i + 0.5) / nwin
        if i == door_i:
            kit.door(Mf, u, w=2.6, h=5.0, lamp=r.random() < 0.6, lit=r.random() < 0.3)
        else:
            kit.window(Mf, u, 2.0, 1.9, 3.0, r.random() < 0.65)
        kit.window(Mu, u + 0.6, H1 + 1.6, 1.8, 3.0, r.random() < 0.7, shutters=True)
    Mb = W @ T(-wu / 2, du / 2, 0)
    for i in range(max(1, nwin - 1)):
        kit.window(Mb, wu * (i + 0.5) / max(1, nwin - 1), H1 + 1.6, 1.8, 3.0, r.random() < 0.5, shutters=False)
    # roof along local x, timber gables at the ends
    rise = du * r.uniform(0.75, 0.95)
    a = W @ Vector((-wu / 2, 0, 0))
    b = W @ Vector((wu / 2, 0, 0))
    gable_roof((a.x, a.y), (b.x, b.y), du / 2, rise, z + H, over=1.3, ext=(0.9, 0.9), rows=4)
    for sx in (-1, 1):
        Mg = W @ T(sx * wu / 2, sx * du / 2, 0) @ R(-90 * sx, "Z")
        pts = [(0, H), (du, H), (du / 2, H + rise - 0.3)]
        prism(pts, 0.4, 'tynk', Mg, y0=-0.4, back=False)
        box((du / 2, 0.06, H + (rise - 0.3) / 2), (0.3, 0.14, rise - 0.3), 'drewno', Mg)
        box((du / 2, 0.06, H + 0.9), (du * 0.8, 0.14, 0.26), 'drewno', Mg)
        if r.random() < 0.6:
            block(Mg, du / 2 - 0.5, du / 2 + 0.5, H + 1.4, H + 2.9, 0.0, 0.08, 'okna', bottom=False, sides=False)
    if r.random() < 0.8:
        cp = W @ Vector((r.uniform(-wu / 3, wu / 3), du * 0.18, 0))
        chimney(cp.x, cp.y, z + H + rise * 0.4, rise * 0.75 + 2.5)


def town_v3():
    """Street houses lining the approach from the south, and houses on the slopes round the terrace."""
    r = random.Random(11)
    placed = []
    for side in (-1, 1):
        yy = -TER - 18.0
        while yy > -300:
            w = r.uniform(10.5, 14.5)
            d = r.uniform(8.5, 10.5)
            x = side * (13.0 + d / 2 + r.uniform(0, 1.0))
            y = yy - w / 2
            house(x, y, 90 if side < 0 else -90, w, d, r.randrange(10 ** 6))
            placed.append((x, y))
            yy -= w + r.uniform(0.8, 2.0)
    tries = 0
    while len(placed) < 90 and tries < 3000:
        tries += 1
        a = r.uniform(0, 2 * math.pi)
        dist = r.uniform(TER + 26, 240)
        x, y = math.cos(a) * dist, math.sin(a) * dist
        if abs(x) < 30 and y < 0:
            continue
        if any(math.hypot(x - px, y - py) < 17 for px, py in placed):
            continue
        rot = math.degrees(math.atan2(-x, y)) + r.uniform(-12, 12)
        house(x, y, rot, r.uniform(10, 15), r.uniform(8, 11), r.randrange(10 ** 6))
        placed.append((x, y))
    return len(placed)


def town_walls():
    """v04: retaining walls between the town terraces (with a coping and buttresses), stairs where the street
    crosses them, and lamps on the coping."""
    r = random.Random(3)
    for i in range(NRING):
        a = TER + (i + 1) * RW if i < NRING - 1 else None
        if a is None:
            continue
        for k in range(8):
            M, L = side_frame(k, a)
            nseg = 8
            for j in range(nseg):
                u0, u1 = L * j / nseg, L * (j + 1) / nseg
                c = M @ Vector(((u0 + u1) / 2, 0, 0))
                if in_street(c.x, c.y) or (abs(c.x) < 15.0 + L / nseg and c.y < 0 and k == 6):
                    continue
                lo, hi = ring_h(i, c.x, c.y), ring_h(i + 1, c.x, c.y)
                zb, zt = min(lo, hi) - 1.5, max(lo, hi)
                block(M, u0, u1, zb, zt, -1.2, 0.6, 'kamien' if j % 2 else 'kamien_ciemny', bottom=False)
                block(M, u0 - 0.05, u1 + 0.05, zt, zt + 0.45, -1.4, 0.8, 'kamien_jasny')
                if abs(hi - lo) > 3.0:
                    sd = 1 if lo < hi else -1  # buttress on the low side
                    yb = -1.2 - 1.2 if sd > 0 else 0.6 + 1.2
                    block(M, u0 + 0.4, u0 + 1.8, zb, zt - 0.6, min(yb, yb + 1.2 * sd), max(yb, yb + 1.2 * sd), 'kamien_jasny',
                          bottom=False)
                if j % 3 == 1 and r.random() < 0.7:
                    p = M @ Vector(((u0 + u1) / 2, -0.3, zt + 0.45))
                    cyl((p.x, p.y, p.z), 0.12, 0.1, 2.6, 'metal', seg=6)
                    box((p.x, p.y, p.z + 2.9), (0.6, 0.6, 0.7), 'okna')
                    cyl((p.x, p.y, p.z + 3.25), 0.5, 0.05, 0.45, 'metal', seg=4)
        # street stairs down the wall line (south)
        y0 = -(TER + (i + 1) * RW)
        hp, h = ring_h(i, 0, y0 + 1), ring_h(i + 1, 0, y0 - 1)
        n_st = 7
        for j in range(n_st):
            zt = hp + (h - hp) * (j + 1) / n_st
            zt = max(zt, hp + (h - hp) * (j + 1) / n_st)
            ya, yb = y0 - STAIR * (j + 1) / n_st, y0 - STAIR * j / n_st
            box((0, (ya + yb) / 2, (zt + min(hp, h) - 2.0) / 2), (30.0, yb - ya, zt - min(hp, h) + 2.0),
                'kamien_jasny' if j % 2 else 'kamien')
        for sx in (-1, 1):  # cheek walls with a lantern
            box((sx * 15.6, y0 - STAIR / 2, (max(hp, h) + min(hp, h) - 2.0) / 2 + 0.6),
                (1.2, STAIR, max(hp, h) - min(hp, h) + 3.2), 'kamien_ciemny')
            pz = max(hp, h) + 1.8
            cyl((sx * 15.6, y0, pz), 0.12, 0.1, 2.6, 'metal', seg=6)
            box((sx * 15.6, y0, pz + 2.9), (0.6, 0.6, 0.7), 'okna')


def town_v4():
    """v04: houses in straight rows along each terrace ring, fronts to the street on the arena side, backs against
    the next wall; radial lanes stay open before the gates; the south street is lined by gabled houses."""
    r = random.Random(17)
    n = 0
    for i in range(NRING - 1):
        for k in range(8):
            a_back = TER + (i + 1) * RW - 1.2
            Mb, Lb = side_frame(k, a_back)
            phi = 45 * k
            u = 7.0 + r.uniform(0, 2.0)
            while u < Lb - 7.0:
                w = r.uniform(10.0, 13.5)
                d = r.uniform(8.0, 9.8)
                uc = u + w / 2
                c = Mb @ Vector((uc, -d / 2 - 1.4, 0))
                lane = k in GATES and abs(uc - Lb / 2) < 10.0
                if not lane and not (abs(c.x) < 30.0 and c.y < 0):
                    house(c.x, c.y, phi - 90, w, d, r.randrange(10 ** 6))
                    n += 1
                u += w + r.uniform(0.6, 1.6)
    for side in (-1, 1):  # street houses, gables to the street, stepping down with the terraces
        for i in range(NRING - 1):
            r0 = TER + i * RW + (STAIR if i > 0 else 2.0) + 1.0
            r1 = TER + (i + 1) * RW - 1.0
            yy = -r0
            while yy > -r1 + 9.0:
                w = r.uniform(8.5, 10.0)
                d = r.uniform(10.0, 12.0)
                x = side * (15.8 + w / 2)
                y = yy - d / 2
                house(x, y, 90 if side < 0 else -90, d, w, r.randrange(10 ** 6))
                n += 1
                yy -= d + r.uniform(0.5, 1.2)
    return n


def scenery_v3(sc):
    objs = []

    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        objs.append(o)
        return o

    g = bmesh.new()
    N = 170
    xs = [-340 + 680 * i / N for i in range(N + 1)]
    ys = [-340 + 680 * j / N for j in range(N + 1)]
    vv = [[g.verts.new((x, y, gnd(x, y) - 0.05)) for x in xs] for y in ys]
    for j in range(N):
        for i in range(N):
            if all(oct_r(xs[a], ys[b]) < TER - 1.0 for a in (i, i + 1) for b in (j, j + 1)):
                continue
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('terrain', g, kit.haze_material('grass', '#3F5636', 1.0, dist=900.0, haze='#3A4A6A'))
    r = random.Random(5)
    g = bmesh.new()  # cobbled street from the stairs down to the south
    yy = -TER - 11.6
    while yy > -320:
        for j in range(-5, 6):
            x = j * 2.3 + (1.15 if int(yy) % 2 else 0) + r.uniform(-0.2, 0.2)
            bmesh.ops.create_cube(g, size=1.0, matrix=T(x, yy, gnd(x, yy) - 0.02) @ S(2.0, 1.7, 0.2))
        yy -= 1.95
    obj('street', g, kit.haze_material('cobbles', '#6E6B66', 0.9))
    # town houses go through the shared kit mesh (same materials as the model), as separate objects
    keep = kit.bm
    kit.bm = bmesh.new()
    if V4:
        town_walls()
        n = town_v4()
    else:
        n = town_v3()
    hb = kit.bm
    kit.bm = keep
    for i, name in enumerate(MATS):
        b2 = hb.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        hx, ro, mt, em, rbx = MATS[name]
        obj('town_' + name, b2, kit.make_material('town_' + name, hx, ro, mt, em))
    hb.free()
    print('HOUSES', n, flush=True)
    pine_mats = [kit.haze_material('pine%d' % k, c, 1.0, dist=900.0, haze='#3A4A6A')
                 for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    pines = [bmesh.new() for _ in range(3)]
    for k in range(120):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(240, 330)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -150 and abs(x) < 60:
            continue
        h = r.uniform(18, 34)
        zg = gnd(x, y)
        bmesh.ops.create_cone(pines[k % 3], cap_ends=True, segments=7, radius1=h * 0.28, radius2=0, depth=h,
                              matrix=T(x, y, zg + h / 2 + 2))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    rock_m = kit.haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = kit.haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360), (900, -300, 300, 220),
                          (-900, -200, 330, 240)):
        rq = random.Random(int(x))
        m = T(x, y, 0) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h, matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
    return objs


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
    sc.cycles.light_sampling_threshold = 0.02
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.35
    scenery_v3(sc) if V3 else scenery(sc)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 0.12 if V4 else (0.5 if V3 else 1.5)
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(10), math.radians(-150)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    moon_d = bpy.data.lights.new('moon', 'SUN')  # cool fill from the north-east (dusk sky)
    moon_d.energy = 0.85 if V4 else (0.5 if V3 else 0.35)
    moon_d.color = (0.62, 0.72, 1.0)
    moon = bpy.data.objects.new('moon', moon_d)
    sc.collection.objects.link(moon)
    moon.rotation_euler = (math.radians(50), 0, math.radians(40))
    for k, (x, y, z) in enumerate(kit.FIRES):
        ld = bpy.data.lights.new('fire%d' % k, 'POINT')
        big = z > 50
        ld.energy = 30000 if big else (450 if k in CUT_FIRES else (1500 if V4 else (2000 if V3 else 1600)))
        ld.color = (1.0, 0.62, 0.32)
        ld.shadow_soft_size = 1.5 if big else 0.6
        lo = bpy.data.objects.new('fire%d' % k, ld)
        lo.location = (x, y, z)
        sc.collection.objects.link(lo)
    # warm light spilling out of the gates
    for k in GATES:
        M, L = side_frame(k, FAC)
        p = M @ Vector((L / 2, TD - 3.0, 5.0))
        ld = bpy.data.lights.new('gate', 'POINT')
        ld.energy = (500 if k == OPEN_K else 1400) if V4 else 2500
        ld.color = (1.0, 0.7, 0.42)
        lo = bpy.data.objects.new('gate', ld)
        lo.location = p
        sc.collection.objects.link(lo)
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
    cr.elements[1].color = kit.hexlin('#1A2236')
    e = cr.elements.new(0.02)
    e.color = kit.hexlin('#4A5A7E')
    e2 = cr.elements.new(0.12)
    e2.color = kit.hexlin('#2E3B5A')
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.6
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((-18.0, -150.0, 5.5), (0.0, -40.0, 24.0), 26),  # walking up the street from the south
        2: ((-125.0, -118.0, 78.0), (0.0, 2.0, 14.0), 30),  # hero 3/4 from high up (game camera)
        3: ((-30.0, -45.0, 15.5), (8.0, 22.0, 9.0), 20),  # inside, from the top of the south-west stands
        4: ((-16.0, -88.0, 3.6), (1.0, -67.0, 11.0), 24),  # close: the south gate, its statues and columns
    }
    if V3:
        g1 = gnd(-3.0, -165.0)
        shots = {
            1: ((-3.0, -165.0, g1 + 5.5), (0.0, -40.0, 22.0), 24),  # up the street, houses either side
            2: ((-128.0, -122.0, 80.0), (0.0, 0.0, 12.0), 28),  # hero 3/4 from high up (game camera)
            3: ((-30.0, -45.0, 15.5), (8.0, 22.0, 9.0), 20),  # inside, from the top of the south-west stands
            4: ((-13.0, -86.0, 4.2), (0.5, -67.5, 9.0), 26),  # close: the south gate with its kneeling knights
        }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 4000
        kit.look_at(cam, tgt)
        sc.render.filepath = '%s_%d.png' % (OUT, k)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's', flush=True)


def place_statues(col):
    """v04: champion statues (heroes.py, dark bronze with gilt) built once per class and size, then instanced."""
    if not STATUES:
        return 0
    sys.path.insert(0, HERE)
    import heroes
    cache = {}
    tmp = bpy.data.collections.new('statue_src')
    bpy.context.scene.collection.children.link(tmp)
    n = 0
    for (cls, x, y, z, rot, h) in STATUES:
        key = (cls, h)
        if key not in cache:
            objs = heroes.build_statue(cls, 'bronze', (0, 0, 0), 0.0, h, collection=tmp,
                                       max_tris=9000 if h > 6 else 2500)
            dg = bpy.context.evaluated_depsgraph_get()
            baked = []
            for o in objs:
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
                for m_ in o.data.materials:
                    if m_ and m_.name not in [q.name for q in me.materials if q]:
                        me.materials.append(m_)
                baked.append((o.name, me, o.matrix_world.copy()))
            cache[key] = baked
        for (nm, me, src) in cache[key]:
            ob = bpy.data.objects.new('%s_%d' % (nm, n), me)
            ob.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ src
            col.objects.link(ob)
        n += 1
    for o in list(tmp.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(tmp)
    return n


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bm = kit.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if LITE:  # the passage's plinth courses came out inside out (Roblox draws no backs: a sooty gap under the walls)
        gate = [f for f in bm.faces for c in (f.calc_center_median(),)
                if c.x < -38 and c.z < 0.72 and abs(abs(c.y) - (CUT_W - 0.06)) < 0.005 and f.normal.y * c.y > 0.5]
        bmesh.ops.reverse_faces(bm, faces=gate)
        print('  plinth faces turned', len(gate), flush=True)
    two_sided(bm)
    sc = bpy.context.scene
    col = bpy.data.collections.new('arena')
    sc.collection.children.link(col)
    tris = 0
    objs = []
    for i, name in enumerate(MATS):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        for f in b2.faces:
            f.material_index = 0
        hx, ro, mt, em, rbx = MATS[name]
        oname = '%s__%s' % (name, rbx)
        me = bpy.data.meshes.new(oname)
        b2.to_mesh(me)
        b2.free()
        mat = kit.make_material('arena_' + name, hx, ro, mt, em)
        if name.startswith('witraz'):
            # critic 2026-12-17: lines and rings showed in the windows: the glass took light and shadow like stone
            # (the fires' shadows of the tracery and ropes fell on it). In the game it is Neon (lit by itself,
            # no shading), so in the render too it is pure light: a black base, the colour only as emission
            bsdf = mat.node_tree.nodes['Principled BSDF']
            bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
            bsdf.inputs['Specular IOR Level'].default_value = 0.0
            bsdf.inputs['Roughness'].default_value = 1.0
            bsdf.inputs['Emission Strength'].default_value = em * 2.4
        me.materials.append(mat)
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        print('  %-28s %6d' % (oname, n))
    hi = max(max(v.co.z for v in ob.data.vertices) for ob in objs)
    print('TRIS', tris, 'MESHES', len(objs), 'TOP', round(hi, 1), 'FIRES', len(kit.FIRES), flush=True)
    if V4:
        print('STATUES', place_statues(col), flush=True)
    if '--glb' in argv:
        glb = OUT + '.glb'
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
    print('BUILD', round(time.time() - t0, 1), 's', flush=True)
    if RENDER:
        render(sc)


main()
