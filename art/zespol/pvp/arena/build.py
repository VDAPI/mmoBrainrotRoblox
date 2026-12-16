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

argv = sys.argv[1:]
VAR = argv[argv.index('--variant') + 1] if '--variant' in argv else 'a'
VER = 'v02' + VAR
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

GOTH = VAR == 'b'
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
    fluted_shaft(M, x, y, z0 + base_h, z1 - cap_h, r, mat, flutes=10 if half else 12, half=half)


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
        pts = [(w / 2, 0.0)] + list(reversed(_lancet(w / 2, spring, 6))) + [(-w / 2, 0.0)]
        pts = [(-w / 2, 0.0)] + _lancet(w / 2, spring, 6) + [(w / 2, 0.0)]
        pts = list(reversed(pts))
    else:
        pts = opening_pts(w, spring, seg=8)
    prism(pts, 0.1, glass or back, M @ T(u, -depth, z0), y0=0.0, back=False, sides=False)


def arch_wall(M, u0, u1, z0, z1, w, spring, mat, y0=0.0, d=0.8):
    """Wall panel u0..u1 x z0..z1 with one opening (width w, springing at spring above z0) centred."""
    u = (u0 + u1) / 2
    hw = w / 2
    if GOTH:
        arc = _lancet(hw, spring, 6)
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
        inner = _lancet(hw, spring, 6)
        outer = _lancet(hw + ring, spring, 6)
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
        cyl((uu, y, z + 0.3), 0.16, 0.22, (h - 0.55) * 0.5, mat, seg=6, M=M, smooth=True)
        cyl((uu, y, z + 0.3 + (h - 0.55) * 0.5), 0.22, 0.13, (h - 0.55) * 0.5, mat, seg=6, M=M, smooth=True)


# --------------------------------------------------------------------------------------------- shell

GATES = (0, 2, 4, 6)  # sides with a gate tower (east, north, west, south)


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


def ground_order(M, u0, u1, k, bi):
    w = u1 - u0
    ow = w - 3.0
    spring = 8.4 if not GOTH else 6.6
    arch_wall(M, u0, u1, 0.0, Z1, ow, spring, ST, d=1.0)
    opening(M, (u0 + u1) / 2, ow, spring, 0.0, 4.0)
    arch_ring(M, (u0 + u1) / 2, ow, spring, 0.0, 1.0, ring=0.8, depth=0.4)
    lantern(M @ T(0, -3.9, 0), (u0 + u1) / 2, 5.2)  # the walkway behind the arches is lit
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


def pier_dress(M, u, k, edge=False):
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
        plinth(M, u, 4.2, 1.8, 0.8, 1.4, y=y + 0.4)
        p = M @ Vector((u, y + 0.4, 5.0))
        nrm = (M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))
        knight(p.x, p.y, p.z, rot=math.degrees(math.atan2(nrm.y, nrm.x)) + 90, K=4.2, mat='braz',
               weapon='sword' if (int(u) + k) % 2 == 0 else 'spear')
        cm = M @ T(u, y + 0.5, 9.6)
        box((0, 0, 0), (2.4, 2.0, 0.35), STJ, cm)
        cyl((0, 0, 0.17), 1.25, 0.05, 2.6, STJ, seg=4, M=cm @ R(45, 'Z'))
        pt = M @ Vector((u, 1.0 + 1.5 * 0.5, ZT + 1.2))
        pinnacle((pt.x, pt.y, pt.z), 1.3, 4.5)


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
        # tracery window: glowing glass behind two lights and a rose
        opening(M, (u0 + u1) / 2, ow, spring, Z1 + 1.2, 0.6, glass='witraz' if (k + bi) % 3 == 0 else 'witraz_b')
        arch_ring(M, (u0 + u1) / 2, ow, spring, Z1, 0.8, ring=0.55, depth=0.3)
        uc = (u0 + u1) / 2
        block(M, uc - 0.18, uc + 0.18, Z1 + 1.2, Z1 + spring + 2.2, -0.3, 0.6, STJ)  # mullion
        for s in (-1, 1):
            m2 = M @ T(uc + s * hw / 2, 0, Z1 + 1.2)
            sub = [(-hw / 2 + 0.2, spring + 0.6)] + _lancet(hw / 2 - 0.2, spring + 0.6, 4)[1:-1] + \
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
        block(M, u0, u1, Z2 + 1.6, Z3 + 2.2, 0.0, 0.9, ST, bottom=False)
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
            pier_dress(M, u, k, edge=(u < 0.01 or u > L - 0.01))
        inner_face(k)
    oct_ring(FAC_IN - 0.9, FAC + 1.0, ZT - 0.5, ZT - 0.2, 'plyty', inner=False, outer=False)
    oct_ring(FAC_IN - 0.9, FAC + 1.0, ZTOP_STAND - 0.3, ZTOP_STAND, 'plyty', inner=False, outer=False)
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
        block(Mi, a, b, zA, zB, -3.4, -3.0, STD, bottom=False)  # walkway back wall and ceiling
        block(Mi, a, b, zB - 0.35, zB, -3.4, -0.1, STD, bottom=True)
        lantern(Mi @ T(0, -2.9, 0), u, zA + 3.4)
        owB = ow - 1.0
        spB = 3.6 if not GOTH else 2.6
        arch_wall(Mi, a, b, zB + 1.2, zC, owB, spB, ST, y0=-0.1, d=1.0)
        block(Mi, a, b, zB + 1.2, zC, -2.4, -2.0, STD, bottom=False)  # gallery back wall and ceiling
        block(Mi, a, b, zC - 0.35, zC, -2.4, -0.1, STD, bottom=True)
        opening(Mi, u, owB, spB, zB + 1.2, 1.95, glass='okna' if bi % 2 == 0 else ('witraz_b' if GOTH else 'okna'))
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
        opening(Mi, u, 10.0, 9.0, zA, 3.0, glass=None)
        arch_ring(Mi, u, 10.0, 9.0, zA, 1.3, ring=1.0, depth=0.45)
        block(Mi, a + 2.0, b - 2.0, zA + 4.2, zA + 4.6, 1.0, 3.2, STJ)
        balustrade(Mi, a + 2.2, b - 2.2, zA + 4.6, h=1.2, y=3.0)
        for s in (-1, 1):
            column(Mi, u + s * 7.0, 1.6, zA, zC - 0.2, 0.75, mat=COL, order='rich')
            banner(Mi @ Vector((u + s * 3.2, 1.8, zA + 13.8)), t, n, 2.4, 7.0, seed=k + s, arms=False)
        cm = Mi @ T(u, 1.6, zC - 3.4)
        crest(frame(cm @ Vector((0, 0, 0)), t, -n), 1.9, 0.3, field='sztandar', rim=STJ, swords='zloto')
    if not GOTH and not gate:
        velarium(k)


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


def tower(k):
    M, L = side_frame(k, FAC)
    u0, u1 = (L - TW) / 2, (L + TW) / 2
    uc = (u0 + u1) / 2
    d0, d1 = -3.0, TD
    top = TH
    north = k == 2
    # body: ashlar on the faces
    kit.ashlar(M @ T(u0, d1, 0), TW, 0.0, top, holes=[(TW / 2 - 5.2, TW / 2 + 5.2, 0, 15.6),
                                                      (TW / 2 - 1.6, TW / 2 + 1.6, 26.0, 33.0)],
               size=(3.0, 1.5), seed=k * 7, depth=0.25, light=0.25, dark=0.2)
    gw0 = 9.0
    gsp = 9.6 if not GOTH else 7.2
    block(M, u0, uc - 5.2, 0.0, top, d0, d1, 'fuga', bottom=False)
    block(M, uc + 5.2, u1, 0.0, top, d0, d1, 'fuga', bottom=False)
    block(M, uc - 5.2, uc + 5.2, 15.6, top, d0, d1, 'fuga', bottom=False)
    arch_wall(M, uc - 5.2, uc + 5.2, 0.0, 15.6, gw0, gsp, STD, y0=d0, d=d1 - d0)
    for s, uu in ((-1, u0), (1, u1)):  # side faces
        Ms = M @ T(uu, d1, 0) @ R(-90 * s, 'Z')
        kit.ashlar(Ms if s > 0 else M @ T(uu, d0, 0) @ R(90, 'Z'), d1 - d0, 0.0, top, size=(3.0, 1.5), seed=k * 11 + s,
                   depth=0.22, quoins=(True, False))
    # the great gate: coffered barrel, portcullis half up, glowing passage
    gw, gs = 9.0, 9.6
    gm = M @ T(uc, d1, 0)
    if GOTH:
        pts = [(-gw / 2, 0.0)] + _lancet(gw / 2, gs - 2.4, 6) + [(gw / 2, 0.0)]
        prism(list(reversed(pts)), 0.12, 'kamien_sadza', gm @ T(0, -6.0, 0), y0=0.0, back=False, sides=False)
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
    # portcullis
    pm = gm @ T(0, -1.2, 0)
    for i in range(7):
        x = -gw / 2 + 0.8 + i * (gw - 1.6) / 6
        box((x, 0, gs - 1.0 + 2.6), (0.22, 0.22, 7.0), 'metal', pm)
        cyl((x, 0, gs - 1.0 - 0.9), 0.0001 + 0.15, 0.0, 0.0001 + 0.7, 'metal', seg=4, M=pm, rot=(180, 'X'))
    for j in range(3):
        box((0, 0, gs + 0.2 + j * 2.0), (gw - 1.2, 0.2, 0.22), 'metal', pm)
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
        plinth(M, nu, 0.0, 2.2, 1.0, 1.4, y=d1 + 0.2)
        p = M @ Vector((nu, d1 - 0.2, 1.0))
        nrm = (M @ Vector((0, 1, 0)) - M @ Vector((0, 0, 0)))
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
    oct_ring(0.0, 6.0, 0.0, 1.2, ST, inner=False)
    oct_ring(5.6, 6.3, 1.2, 1.45, STJ, inner=False)
    oct_disc(5.6, 1.2, 'plyty_jasne')
    for i in range(8):
        a = math.radians(45 * i)
        Mr = T(0, 0, 1.22) @ R(math.degrees(a), 'Z')
        prism([(0.0, 0.0), (0.8, 2.0), (0.0, 4.8), (-0.8, 2.0)], 0.05, 'mozaika_a' if i % 2 else 'mozaika_b',
              Mr @ R(90, 'X'), y0=0.0)
    cyl((0, 0, 1.2), 1.2, 1.2, 0.12, 'zloto', seg=16)
    # two whole columns, two broken ones (point symmetric around the centre, starts stay clear)
    for (x, y, whole) in ((14.0, 9.0, True), (-14.0, -9.0, True), (-14.0, 9.0, False), (14.0, -9.0, False)):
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


def plaza():
    """Paved square around the building (part of the model: the city street meets it)."""
    oct_ring(FAC + 1.0, FAC + 22.0, -0.4, 0.0, 'plyty', inner=False, outer=True)
    # steps up to each gate
    for k in GATES:
        M, L = side_frame(k, FAC)
        for i in range(3):
            block(M, (L - 12) / 2 - i, (L + 12) / 2 + i, -0.4, 0.4 - i * 0.27, TD + i * 1.0, TD + (i + 1) * 1.0,
                  STJ, bottom=False)
    # lamp posts and braziers on the plaza
    for k in range(8):
        M, L = side_frame(k, FAC + 9.0)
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


def build():
    sand_floor()
    cover()
    podium()
    stands()
    shell()
    for k in GATES:
        tower(k)
    plaza()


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
    scenery(sc)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.5
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(10), math.radians(-150)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    moon_d = bpy.data.lights.new('moon', 'SUN')  # cool fill from the north-east (dusk sky)
    moon_d.energy = 0.35
    moon_d.color = (0.62, 0.72, 1.0)
    moon = bpy.data.objects.new('moon', moon_d)
    sc.collection.objects.link(moon)
    moon.rotation_euler = (math.radians(50), 0, math.radians(40))
    for k, (x, y, z) in enumerate(kit.FIRES):
        ld = bpy.data.lights.new('fire%d' % k, 'POINT')
        big = z > 50
        ld.energy = 30000 if big else 1600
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
        ld.energy = 2500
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


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bm = kit.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
        me.materials.append(kit.make_material('arena_' + name, hx, ro, mt, em))
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        print('  %-28s %6d' % (oname, n))
    hi = max(max(v.co.z for v in ob.data.vertices) for ob in objs)
    print('TRIS', tris, 'MESHES', len(objs), 'TOP', round(hi, 1), 'FIRES', len(kit.FIRES), flush=True)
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
