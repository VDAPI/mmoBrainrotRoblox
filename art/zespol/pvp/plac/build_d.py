"""pvp.plac_czempionow v04 (round pvp-R03, after the critic on v03: "too many figures in two materials, a round
drum on flat ground in a sea of randomly turned houses").
v04 = v03 with: only 4 heroes (one per class, all patinated bronze) + 4 empty ornate plinths for future champions;
no knights on the pylons (fire baskets instead); the plaza is the top of a hill: the town falls away in three
walled terraces (streets along the contours, terraced houses in rows facing the street), the arena road ramps down
south; the land rises again only far north towards the peaks.

--- v03 notes ---
pvp.plac_czempionow v03 "Krag Czempionow, gotycki" (round pvp-R03, after the critic on v02a/v02b).

Layout of v02b (round plaza on a terrace north of the Ristalle, sun mosaic, the Champions' Fire on a column in the
middle, eight champions in a ring facing the fire, a gate with two towers holding the Hall of Fame boards) with the
richness of v02a, re-dressed as 14th-15th c. gothic to match the town:
  - the new statues (heroes.py: real proportions, layered plate, patinated bronze / cool marble) on gothic plinths
    with the name and crest carved in the stone (no gilt plaques);
  - a cloister ring instead of the smooth arcade: clustered columns with crocket capitals, pointed arches, a frieze
    with quatrefoils and shields, a lean-to slate roof with dark timber eaves, a pierced parapet and pinnacles,
    glowing tracery windows in the back wall;
  - entrance pylons with clustered corner shafts, a carved crest, dentil cornice and small bronze knights on top;
    stairs with balustrades and lanterns;
  - a gatehouse with ashlar courses, buttresses, lancet windows, machicolated parapet and slate spires;
  - cool grey marble and stone with dark crevices (AO in the shader) so the carving reads at dusk; slate roofs with
    a tile texture;
  - the plaza on uneven ground: retaining terraces, the town climbing the slopes at different heights.

Levels: forecourt z 0, plaza z 6 (centre (0, 0), radius 26).
python3 build_c.py [--shots 1,2,3,4] [--samples 40] [--out DIR] [--no-render]
"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy, bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
import lib, common, arch, heroes
from lib import box, block, cyl, limb, ball, prism, T, R, S, frame, FIRES
from mathutils import Vector

argv = sys.argv[1:]
SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')] if '--shots' in argv else [1, 2, 3, 4]
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 40
OUT = argv[argv.index('--out') + 1] if '--out' in argv else HERE
TAG = argv[argv.index('--tag') + 1] if '--tag' in argv else 'v04'

# cool grey stone and marble (critic: "marble melts into a cream mass at dusk"); house plaster for the town
lib.add_mats({
    'tynk': ('#B9B2A3', 0.95, 0.0, 0, 'Plaster'),
    'tynk_b': ('#A99F8E', 0.95, 0.0, 0, 'Plaster'),
})
for k, hx in (('marmur', '#A9ADB2'), ('marmur_cien', '#868B92'), ('kamien_jasny', '#9C9B97'), ('kamien', '#7F7E7B'),
              ('plyty_jasne', '#86847F'), ('plyty', '#6C6A66')):
    v = list(lib.MATS[k])
    v[0] = hx
    lib.MATS[k] = tuple(v)

Z0, Z1 = 0.0, 6.0
ZF = Z1 + 0.65  # plaza floor
RP = 26.0
RF, RB = 27.0, 32.6  # cloister: front columns, back wall (inner face)
LIGHTS = []
SPOTS = []
STJ, ST, STD = 'kamien_jasny', 'kamien', 'kamien_ciemny'


# ------------------------------------------------------------------------------------------------ helpers

def _ss(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# v04 terraces: (inner radius of the step wall, ground z beyond it)
STEPS = ((48.0, -4.5), (86.0, -9.0), (122.0, -13.5))
STREETS = (67.0, 104.0, 140.0)  # contour streets in the middle of each terrace
TREES = []


def road_z(y):
    """The arena road: flat forecourt to y -64, then a steady ramp down south through the terraces."""
    return Z0 if y > -64 else max(-16.0, Z0 - 0.16 * (-64 - y))


def gnd(x, y):
    """The plaza crowns a hill: walled terraces fall away from it (sharp steps where the retaining walls stand),
    with a soft undulation on each terrace; far north the ground rises again towards the peaks; the arena road
    (|x| < 30, south) ramps through the steps."""
    r = math.hypot(x, y)
    z = Z0
    for (rr, zz) in STEPS:
        z = z + (zz - z) * _ss(rr - 0.6, rr + 0.6, r)
    beyond = _ss(150.0, 190.0, r)
    z = z + (-16.0 - z) * beyond
    north = _ss(120.0, 320.0, y) * _ss(140.0, 200.0, r)
    z += 34.0 * north
    und = 0.9 * math.sin(x * 0.07 + 1.0) * math.cos(y * 0.05) + 0.5 * math.sin(x * 0.13 + y * 0.09)
    z += und * _ss(40.0, 52.0, r)
    if y < -36:
        w = 1.0 - _ss(24.0, 34.0, abs(x))
        z = z + (road_z(y) - z) * w
    return z


def ring_seg(r0, r1, a0, a1, z0, z1, mat, n=48):
    for k in range(n):
        b0 = a0 + (a1 - a0) * k / n
        b1 = a0 + (a1 - a0) * (k + 1) / n
        pts = [(math.cos(b0) * r0, math.sin(b0) * r0), (math.cos(b1) * r0, math.sin(b1) * r0),
               (math.cos(b1) * r1, math.sin(b1) * r1), (math.cos(b0) * r1, math.sin(b0) * r1)]
        vb = [lib.bm.verts.new((x, y, z0)) for x, y in pts]
        vt = [lib.bm.verts.new((x, y, z1)) for x, y in pts]
        fs = [lib.bm.faces.new(list(reversed(vb))), lib.bm.faces.new(vt)]
        for i in range(4):
            j = (i + 1) % 4
            fs.append(lib.bm.faces.new((vb[i], vb[j], vt[j], vt[i])))
        for f in fs:
            f.material_index = lib.MAT_IDX[mat]


def lancet(hw, spring, seg=6):
    """Equilateral pointed arch from (-hw, spring) over the apex to (hw, spring)."""
    R_ = 2 * hw
    pts = []
    for i in range(seg + 1):
        a = math.radians(180 - 60 * i / seg)
        pts.append((hw + R_ * math.cos(a), spring + R_ * math.sin(a)))
    for i in range(1, seg + 1):
        a = math.radians(60 - 60 * i / seg)
        pts.append((-hw + R_ * math.cos(a), spring + R_ * math.sin(a)))
    return pts


def crown(hw):
    return 2 * hw * math.sin(math.radians(60))


def spandrel(M, u, hw, spring, top, y0, d, mat):
    """Wall above a pointed opening (u +- hw) from the springing line to `top`, thickness d from y0."""
    arc = lancet(hw, spring)
    pts = [(-hw, spring)] + arc[1:-1] + [(hw, spring), (hw, top), (-hw, top)]
    prism(list(reversed(pts)), d, mat, M @ T(u, 0, 0), y0=y0, back=False)
    for i in range(len(arc) - 1):  # soffit
        (xa, za), (xb, zb) = arc[i], arc[i + 1]
        vs = [lib.bm.verts.new(M @ T(u, 0, 0) @ Vector(p)) for p in
              ((xa, y0, za), (xb, y0, zb), (xb, y0 + d, zb), (xa, y0 + d, za))]
        f = lib.bm.faces.new(vs)
        f.material_index = lib.MAT_IDX[mat]


def arch_ring(M, u, hw, spring, y, ring=0.6, depth=0.3, mat=None, key='marmur'):
    """Moulded pointed arch ring standing proud of the wall towards local -y... (+y side = `y`)."""
    inner = lancet(hw, spring)
    outer = lancet(hw + ring, spring)
    pts = [(-hw - ring, spring)] + outer[1:-1] + [(hw + ring, spring), (hw, spring)] + \
        list(reversed(inner))[1:-1] + [(-hw, spring)]
    prism(list(reversed(pts)), depth, mat or STJ, M @ T(u, 0, 0), y0=y, back=False)
    cz = spring + crown(hw)
    box((u, y + depth / 2 + 0.08, cz + ring * 0.35), (0.8, depth + 0.3, ring * 1.3), key, M)


def tracery(M, u, hw, spring, z0, y, glow=True):
    """Two-light tracery window: glowing glass, a central mullion, two small lancets and a roundel."""
    arc = lancet(hw, spring - z0)
    pts = [(-hw, 0)] + [(x, z) for x, z in arc] + [(hw, 0)]
    prism(list(reversed(pts)), 0.1, 'okna' if glow else 'szklo', M @ T(u, 0, z0), y0=y - 0.35, back=False,
          sides=False)
    sp = spring - z0
    box((u, y - 0.2, z0 + sp * 0.5 + 0.2), (0.22, 0.3, sp + 0.4), 'marmur', M)
    for s in (-1, 1):
        sub = lancet(hw / 2 - 0.15, sp * 0.92)
        for i in range(len(sub) - 1):
            (xa, za), (xb, zb) = sub[i], sub[i + 1]
            c = ((xa + xb) / 2 + u + s * hw / 2, (za + zb) / 2 + z0)
            L = math.hypot(xb - xa, zb - za) + 0.05
            ang = math.degrees(math.atan2(zb - za, xb - xa))
            box((c[0], y - 0.2, c[1]), (L, 0.28, 0.16), 'marmur', M, rot=(-ang, 'Y'))
    rc = z0 + sp + crown(hw) * 0.55
    cyl((0, 0, 0), hw * 0.42, hw * 0.42, 0.28, 'marmur', seg=12, M=M @ T(u, y - 0.34, rc) @ R(-90, 'X'))
    cyl((0, 0, 0), hw * 0.3, hw * 0.3, 0.3, 'okna' if glow else 'szklo', seg=12, M=M @ T(u, y - 0.36, rc) @ R(-90, 'X'))
    for k in range(4):  # quatrefoil cusps
        a = math.pi / 2 * k + math.pi / 4
        ball((u + math.cos(a) * hw * 0.2, y - 0.3, rc + math.sin(a) * hw * 0.2), hw * 0.07, 'marmur', M=M, u=6, v=4)


def quatrefoil(M, u, z, r, y, mat='marmur', field='kamien_sadza'):
    cyl((0, 0, 0), r * 1.08, r * 1.08, 0.12, mat, seg=16, M=M @ T(u, y, z) @ R(-90, 'X'))
    for k in range(4):
        a = math.pi / 2 * k
        cyl((0, 0, 0), r * 0.45, r * 0.45, 0.14, field, seg=10,
            M=M @ T(u + math.cos(a) * r * 0.45, y - 0.02, z + math.sin(a) * r * 0.45) @ R(-90, 'X'))


def shield(M, u, z, y, size, field='sztandar', charge='marmur'):
    Ms = M @ T(u, y, z) @ R(180, 'Z')
    prism([(px * size, pz * size) for px, pz in lib.SHIELD], 0.14, field, Ms)
    prism([(px * size * 0.78, pz * size * 0.78 + size * 0.1) for px, pz in lib.SHIELD], 0.08, charge,
          Ms @ T(0, -0.1, 0))


def gothic_column(x, y, z, h, r, mat='marmur', ring='kamien_jasny'):
    """Clustered column: octagonal base, core with four attached shafts, a shaft ring, a crocket capital with an
    octagonal abacus. Returns the abacus top z."""
    M = T(x, y, z)
    cyl((0, 0, 0), r * 1.9, r * 1.9, 0.5, STD, seg=8, M=M)
    cyl((0, 0, 0.5), r * 1.7, r * 1.55, 0.35, ring, seg=8, M=M)
    cyl((0, 0, 0.85), r * 1.5, r * 1.4, 0.25, mat, seg=12, M=M, smooth=True)
    sh = h - 2.6
    cyl((0, 0, 1.1), r, r, sh, mat, seg=12, M=M, smooth=True)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        cyl((math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, 1.1), r * 0.42, r * 0.42, sh, mat, seg=8, M=M,
            smooth=True)
        cyl((math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, 1.1), r * 0.55, r * 0.5, 0.25, ring, seg=8, M=M)
    cyl((0, 0, 1.1 + sh * 0.5), r * 1.5, r * 1.5, 0.22, ring, seg=12, M=M, smooth=True)  # shaft ring
    zc = 1.1 + sh
    cyl((0, 0, zc), r * 1.45, r * 1.45, 0.18, ring, seg=12, M=M, smooth=True)  # necking
    cyl((0, 0, zc + 0.18), r * 1.2, r * 1.75, 0.95, mat, seg=12, M=M, smooth=True)  # bell
    for k in range(8):  # crockets (curled leaves)
        a = 2 * math.pi * k / 8
        limb((math.cos(a) * r * 1.25, math.sin(a) * r * 1.25, zc + 0.35),
             (math.cos(a) * r * 1.95, math.sin(a) * r * 1.95, zc + 1.0), r * 0.28, r * 0.1, mat, seg=5, M=M)
        ball((math.cos(a) * r * 2.0, math.sin(a) * r * 2.0, zc + 0.98), r * 0.2, mat, M=M, u=6, v=4)
    cyl((0, 0, zc + 1.13), r * 2.2, r * 2.2, 0.32, ring, seg=8, M=M)
    cyl((0, 0, zc + 1.45), r * 2.0, r * 2.0, 0.15, STD, seg=8, M=M)
    return z + zc + 1.6


def pinnacle(x, y, z, w, h, mat='kamien_jasny'):
    box((x, y, z + 0.7), (w, w, 1.4), mat)
    for s in (-1, 1):  # gablets
        prism([(-w / 2, 0), (w / 2, 0), (0, w * 0.8)], 0.1, mat, T(x, y + s * w / 2, z + 1.4))
        prism([(-w / 2, 0), (w / 2, 0), (0, w * 0.8)], 0.1, mat, T(x + s * w / 2, y, z + 1.4) @ R(90, 'Z'))
    cyl((0, 0, 0), w * 0.6, 0.04, h, mat, seg=8, M=T(x, y, z + 1.4))
    for j in range(3):  # crockets up the spire
        zz = z + 1.8 + j * h * 0.25
        rr = w * 0.6 * (1 - (zz - z - 1.4) / h)
        for q in range(4):
            a = math.pi / 2 * q + math.pi / 4
            ball((x + math.cos(a) * rr, y + math.sin(a) * rr, zz), w * 0.12, mat, u=5, v=3)
    ball((x, y, z + 1.4 + h), w * 0.16, 'zloto', u=6, v=4)


def balustrade_line(p0, p1, h=1.3, mat='marmur'):
    """Straight balustrade from p0 to p1 (3D points on the walking level; works on a slope)."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    n = max(2, int(L / 0.7))
    for i in range(n + 1):
        p = p0 + (p1 - p0) * (i / n)
        cyl((p.x, p.y, p.z), 0.15, 0.22, (h - 0.4) * 0.5, mat, seg=6, smooth=True)
        cyl((p.x, p.y, p.z + (h - 0.4) * 0.5), 0.22, 0.13, (h - 0.4) * 0.5, mat, seg=6, smooth=True)
    limb(p0 + Vector((0, 0, h - 0.25)), p1 + Vector((0, 0, h - 0.25)), 0.3, 0.3, STJ, seg=4, smooth=False)
    limb(p0 + Vector((0, 0, -0.05)), p1 + Vector((0, 0, -0.05)), 0.3, 0.3, STJ, seg=4, smooth=False)


# ------------------------------------------------------------------------------------------------ podium, floor

def podium():
    """Round terrace drum of coursed stone with buttresses and a corbelled coping, sunk into the slope."""
    rd = RB + 1.6
    cyl((0, 0, Z0 - 6.0), rd, rd, ZF - (Z0 - 6.0), ST, seg=72)
    for j in range(int((ZF - Z0 + 6.0) / 1.6)):  # coursing
        z = Z0 - 6.0 + j * 1.6 + 1.5
        ring_seg(rd - 0.02, rd + 0.06, 0, 2 * math.pi, z, z + 0.12, 'fuga', n=72)
    for k in range(48):
        a = 2 * math.pi * k / 48 + (k % 2) * 0.02
        box((math.cos(a) * (rd + 0.03), math.sin(a) * (rd + 0.03), (Z0 - 6.0 + ZF) / 2), (0.1, 0.5, ZF - Z0 + 6.0),
            'fuga', rot=(math.degrees(a), 'Z'))
    for k in range(24):  # stepped buttresses
        a = 2 * math.pi * k / 24 + math.pi / 24
        if abs(math.degrees(a) - 270) < 26:
            continue
        x, y = math.cos(a), math.sin(a)
        for j, (dr, hh) in enumerate(((1.6, ZF - Z0 + 6.0), (1.0, ZF - Z0 + 3.2))):
            box((x * (rd + dr / 2 + 0.3 * (1 - j)), y * (rd + dr / 2 + 0.3 * (1 - j)), Z0 - 6.0 + hh / 2),
                (dr + 0.6, 2.0 - j * 0.3, hh), STJ, rot=(math.degrees(a), 'Z'))
    ring_seg(rd - 0.3, rd + 0.9, 0, 2 * math.pi, ZF - 0.3, ZF + 0.1, STJ, n=72)
    for k in range(72):  # corbels under the coping
        a = 2 * math.pi * k / 72
        box((math.cos(a) * (rd + 0.4), math.sin(a) * (rd + 0.4), ZF - 0.7), (0.8, 0.5, 0.5), STJ,
            rot=(math.degrees(a), 'Z'))


def plaza_floor():
    """Mosaic sun (the critic's favourite): rings of coloured stone, 32 rays, diamonds, a granite outer band."""
    cyl((0, 0, ZF - 0.05), RB + 0.2, RB + 0.2, 0.05, 'plyty', seg=72)
    zf = ZF
    for k in range(36):  # outer band of radial slabs (walkway under the cloister)
        a0, a1 = 2 * math.pi * k / 36, 2 * math.pi * (k + 1) / 36
        ring_seg(RP - 2.0, RB + 0.2, a0 + 0.004, a1 - 0.004, zf, zf + 0.04, 'plyty_jasne' if k % 2 else 'plyty', n=2)
    ring_seg(RP - 3.2, RP - 2.0, 0, 2 * math.pi, zf, zf + 0.06, 'mz_granat', n=64)
    ring_seg(RP - 3.6, RP - 3.2, 0, 2 * math.pi, zf, zf + 0.07, 'mz_zloto', n=64)
    ring_seg(7.5, RP - 3.6, 0, 2 * math.pi, zf, zf + 0.04, 'mz_krem', n=64)
    for k in range(32):
        a = 2 * math.pi * k / 32
        L = (RP - 4.2) if k % 2 == 0 else 15.0
        w = 1.3 if k % 2 == 0 else 0.9
        Mr = T(0, 0, zf + 0.05) @ R(math.degrees(a), 'Z')
        prism([(7.6, -w), (L, 0), (7.6, w)], 0.08, 'mz_zloto' if k % 2 == 0 else 'mz_czerw', Mr @ R(90, 'X'))
    for k in range(32):
        a = 2 * math.pi * (k + 0.5) / 32
        box((math.cos(a) * (RP - 5.6), math.sin(a) * (RP - 5.6), zf + 0.07), (0.9, 0.9, 0.06), 'mz_granat',
            rot=(math.degrees(a) + 45, 'Z'))
    ring_seg(6.0, 7.5, 0, 2 * math.pi, zf, zf + 0.08, 'mz_czerw', n=48)
    ring_seg(5.6, 6.0, 0, 2 * math.pi, zf, zf + 0.09, 'mz_zloto', n=48)


# ------------------------------------------------------------------------------------------------ fire column

def fire_column():
    """Stepped octagonal base, a pedestal with four carved gothic panels (crest + quatrefoils), a clustered shaft
    with bronze bands, a crocket capital and the bowl of the Champions' Fire."""
    z = ZF
    for k, r in enumerate((5.4, 4.5, 3.6)):
        cyl((0, 0, z + k * 0.6), r, r, 0.6, 'marmur' if k % 2 else STJ, seg=8)
    zp = z + 1.8
    box((0, 0, zp + 2.0), (4.6, 4.6, 4.0), STJ)
    for k in range(4):
        Mf = R(90 * k, 'Z') @ T(0, -2.3, zp)
        for s in (-1, 1):  # corner colonnettes
            cyl((s * 2.1, 0.05, 0.2), 0.2, 0.2, 3.6, 'marmur', seg=8, M=Mf, smooth=True)
        spandrel(Mf, 0, 1.4, 2.4, 3.8, -0.15, 0.25, 'marmur')
        box((0, -0.02, 1.2), (2.8, 0.1, 2.4), 'kamien_sadza', Mf)
        shield(Mf, 0, 2.3, -0.2, 0.85, field='sztandar' if k % 2 else 'sztandar_kraj', charge='zloto')
        quatrefoil(Mf, 0, 0.7, 0.35, -0.15)
    box((0, 0, zp + 4.2), (5.2, 5.2, 0.45), STJ)
    for k in range(4):  # little pinnacles on the pedestal corners
        a = math.pi / 4 + k * math.pi / 2
        pinnacle(math.cos(a) * 3.1, math.sin(a) * 3.1, zp + 4.4, 0.7, 2.2, 'marmur')
    top = gothic_column(0, 0, zp + 4.4, 14.0, 0.95, mat='marmur')
    for j in range(3):  # bronze bands with gilt bosses
        zz = zp + 4.4 + 4.0 + j * 3.0
        cyl((0, 0, zz), 1.42, 1.42, 0.35, 'braz', seg=16, smooth=True)
        for q in range(8):
            a = 2 * math.pi * q / 8
            ball((math.cos(a) * 1.45, math.sin(a) * 1.45, zz + 0.17), 0.16, 'zloto', u=6, v=4)
    zt = top + 0.1
    cyl((0, 0, zt), 0.9, 3.2, 1.6, 'braz', seg=24, smooth=True)
    cyl((0, 0, zt + 1.6), 3.3, 3.3, 0.25, 'zloto', seg=24, smooth=True)
    for k in range(8):  # bowl ribs
        a = 2 * math.pi * k / 8
        limb((math.cos(a) * 1.0, math.sin(a) * 1.0, zt + 0.1), (math.cos(a) * 3.25, math.sin(a) * 3.25, zt + 1.6),
             0.12, 0.1, 'zloto', seg=5)
    ball((0, 0, zt + 1.75), 2.7, 'zar', sc=(1, 1, 0.25), u=12, v=5)
    lib.flame_drop((0, 0, zt + 1.7), 1.5, 5.0, 'ogien', lean=(0.3, 0.2), u=9, v=6)
    r = random.Random(5)
    for k in range(6):
        a = 2 * math.pi * k / 6
        lib.flame_drop((math.cos(a) * 1.7, math.sin(a) * 1.7, zt + 1.7), 0.75, r.uniform(2.0, 3.2), 'ogien',
                       lean=(math.cos(a) * 0.4, math.sin(a) * 0.4), u=7, v=5)
    FIRES.append((0, 0, zt + 4.5))
    LIGHTS.append((0, 0, zt + 7.0, 9000))
    return zt


# ------------------------------------------------------------------------------------------------ cloister

NB = 20
H_COL = 9.0  # column to abacus


def bay_frame(k, r):
    a = 2 * math.pi * k / NB + math.pi / NB
    t = Vector((-math.sin(a), math.cos(a), 0))
    nrm = Vector((-math.cos(a), -math.sin(a), 0))  # towards the centre
    return a, frame(Vector((math.cos(a) * r, math.sin(a) * r, ZF)), t, nrm)


def bay_open(k):
    deg = math.degrees(2 * math.pi * k / NB + math.pi / NB)
    return not (abs(deg - 270) < 28 or abs(deg - 90) < 16)


def cloister():
    """Covered walk round the plaza: clustered columns on the front line carrying pointed arches, a frieze with
    quatrefoils and shields, a lean-to slate roof on timber, pinnacles and a pierced parapet; the back wall has
    glowing tracery windows between wall shafts."""
    seg = 2 * RF * math.sin(math.pi / NB)
    segb = 2 * RB * math.sin(math.pi / NB)
    depth = RB - RF * math.cos(math.pi / NB)
    zc = H_COL  # abacus top (local z above ZF)
    z_fr0, z_fr1 = zc + 3.6, zc + 5.0  # frieze band
    z_top = z_fr1 + 0.5  # roof ridge behind the parapet
    z_bw = z_fr1 - 2.6  # low back wall (eave outside)
    z_back = z_bw
    for k in range(NB):
        if not bay_open(k):
            continue
        a, M = bay_frame(k, RF)
        _, Mb = bay_frame(k, RB)
        hw = seg / 2 - 0.95
        # front: columns at both bay ends (the run's first column is drawn by its own bay)
        for s in (-1, 1):
            if s == 1 and bay_open((k + 1) % NB):
                continue
            p = M @ Vector((s * seg / 2, 0, 0))
            gothic_column(p.x, p.y, ZF, H_COL, 0.42)
        p = M @ Vector((-seg / 2, 0, 0))
        gothic_column(p.x, p.y, ZF, H_COL, 0.42)
        spring = zc + 0.1
        spandrel(M, 0, hw, spring, z_fr0, -0.45, 0.9, STJ)
        for s in (-1, 1):  # pier blocks over the abaci
            box((s * (seg / 2 - 0.47), 0, spring + (z_fr0 - spring) / 2 - 0.05), (0.95, 0.9, z_fr0 - spring + 0.1),
                STJ, M)
        arch_ring(M, 0, hw, spring, 0.45, ring=0.55, depth=0.3, mat='marmur')
        arch_ring(M, 0, hw + 0.55, spring, 0.45, ring=0.25, depth=0.15, mat=STD, key='zloto')
        # cusps hanging inside the arch (trefoil feel)
        for s in (-1, 1):
            ball((s * hw * 0.62, 0.3, spring + crown(hw) * 0.55), 0.22, 'marmur', M=M, u=6, v=4)
        # frieze: string course, quatrefoils and a shield at the centre, cornice
        box((0, 0.05, z_fr0 - 0.15), (seg + 0.1, 1.2, 0.3), 'marmur', M)
        box((0, 0, (z_fr0 + z_fr1) / 2), (seg + 0.05, 1.0, z_fr1 - z_fr0), STJ, M)
        for u in (-seg / 3, seg / 3):
            quatrefoil(M, u, (z_fr0 + z_fr1) / 2, 0.5, 0.52)
        shield(M, 0, (z_fr0 + z_fr1) / 2 + 0.05, 0.62, 0.62, field='sztandar' if k % 2 else 'sztandar_kraj',
               charge='zloto')
        box((0, 0.15, z_fr1 + 0.12), (seg + 0.3, 1.4, 0.25), 'marmur', M)
        box((0, 0.25, z_fr1 + 0.38), (seg + 0.5, 1.6, 0.3), STJ, M)
        # pierced parapet (balustrade) along the frieze top, seen from the plaza
        pa = M @ Vector((-seg / 2, 0.55, z_fr1 + 0.55))
        pb = M @ Vector((seg / 2, 0.55, z_fr1 + 0.55))
        balustrade_line(pa, pb, h=1.2)
        # roof falls outwards from behind the parapet to the low back wall: slate courses with laths
        rise = z_top - z_bw
        run = depth + 2.2
        slope = math.degrees(math.atan2(rise, run))
        Lr = math.hypot(rise, run)
        rows = 5
        for i in range(rows):
            f0, f1 = i / rows, min((i + 1.3) / rows, 1.0)
            fc = (f0 + f1) / 2
            yy = -0.2 - fc * run
            zz = z_top + 0.25 - fc * rise
            Wd = seg + (segb - seg) * fc + 0.4
            box((0, yy, zz), (Wd, Lr * (f1 - f0) + 0.05, 0.38), ('dach', 'dach_b')[i % 2], M, rot=(slope, 'X'))
            y0r = -0.2 - f1 * run
            box((0, y0r + 0.1, z_top + 0.5 - f1 * rise), (Wd + 0.1, 0.3, 0.2), 'dach_listwy', M, rot=(slope, 'X'))
        # dark timber rafter ends and a wall plate under the outer eave
        box((0, -0.5, z_bw + 0.25), (segb + 0.3, 0.6, 0.4), 'drewno', Mb)
        for i in range(7):
            u = -segb / 2 + segb * (i + 0.5) / 7
            box((u, -2.1, z_bw - 0.05), (0.32, 1.8, 0.36), 'drewno', Mb)
        # pierced parapet over the gutter and a pinnacle on every column
        for s in (-1, 1):
            if s == 1 and bay_open((k + 1) % NB):
                continue
            p = M @ Vector((s * seg / 2, 0.5, 0))
            pinnacle(p.x, p.y, ZF + z_fr1 + 0.5, 0.75, 3.0)
        p = M @ Vector((-seg / 2, 0.5, 0))
        pinnacle(p.x, p.y, ZF + z_fr1 + 0.5, 0.75, 3.0)
        # back wall (inner face at RB) with a tracery window, wall shafts and a lantern
        for j in range(int((z_back + 6.0) / 1.7)):
            zz = -6.0 + 0.9 + j * 1.7
            if zz > 0:
                box((0, 0.02, zz), (segb + 0.2, 0.06, 0.1), 'fuga', Mb)
            box((0, -1.62, zz), (segb + 0.3, 0.06, 0.1), 'fuga', Mb)
        box((0, -0.8, (z_back - 6.0) / 2), (segb + 0.25, 1.6, z_back + 6.0), ST, Mb)
        # outside: stepped buttress at the bay end with a pinnacle, a lit lancet slit in the middle
        for j, (dd, hh) in enumerate(((2.2, z_back + 6.0 - 3.0), (1.3, z_back + 6.0 - 0.6))):
            box((segb / 2, -1.6 - dd / 2, -6.0 + hh / 2), (1.5 - j * 0.3, dd, hh), STJ if j else ST, Mb)
        pq = Mb @ Vector((segb / 2, -2.4, 0))
        pinnacle(pq.x, pq.y, ZF + z_back - 0.6, 0.8, 2.6)
        Mo = Mb @ T(0, -1.6, 0) @ R(180, 'Z')
        arch_ring(Mo, 0, 0.55, 4.4, 0.0, ring=0.3, depth=0.2, mat='marmur', key='marmur')
        prism(list(reversed([(-0.55, 0)] + lancet(0.55, 2.0) + [(0.55, 0)])), 0.1, 'okna', Mo @ T(0, 0, 2.4),
              y0=-0.05, back=False, sides=False)
        whw = min(1.9, segb / 2 - 1.4)
        box((0, 0.05, 2.2 + 0.0), (whw * 2 + 1.0, 0.3, 0.3), 'marmur', Mb)
        arch_ring(Mb, 0, whw, 6.2, -0.05, ring=0.45, depth=0.32, mat='marmur', key='marmur')
        for s in (-1, 1):
            box((s * (whw + 0.22), 0.1, 2.35 + (6.2 - 2.35) / 2), (0.44, 0.3, 6.2 - 2.35), 'marmur', Mb)
        tracery(Mb, 0, whw, 6.2, 2.35, 0.0, glow=True)
        LIGHTS.append(tuple((Mb @ Vector((0, 1.6, 5.2))).to_tuple()) + (130,))
        box((0, 0.2, z_back - 0.4), (segb + 0.3, 0.6, 0.5), STJ, Mb)
        for s in (-1, 1):
            box((s * segb / 2, 0.2, z_back / 2), (0.6, 0.5, z_back), 'marmur', Mb)
        if k % 2 == 0:
            lib.lantern(M @ R(180, 'Z') @ T(0, 0.0, 0), 0, spring - 0.6)
            LIGHTS.append(tuple((M @ Vector((0, -1.0, spring - 0.6))).to_tuple()) + (240,))
        # walkway ceiling (dark timber boards) so the arches read with depth
        box((0, -depth / 2, z_fr0 - 0.1), (seg, depth + 0.6, 0.25), 'deski', M)
        for i in range(4):
            box((-seg / 2 + seg * (i + 0.5) / 4, -depth / 2, z_fr0 - 0.35), (0.35, depth + 0.6, 0.4), 'drewno', M)


# ------------------------------------------------------------------------------------------------ statues

# v04: four heroes (one per class, one material) and four empty plinths waiting for the next champions;
# west (left from the stair) = 1v1 season, east = tournament; symmetric about the north-south axis
NAMES = [('AELRIC', 'warrior', 'bronze', 'sword', 165), ('ISOLDE', 'mage', 'bronze', 'sun', 105),
         ('BRAN', 'hunter', 'bronze', 'sword', 75), ('TEODORA', 'cleric', 'bronze', 'sun', 15)]
EMPTY = [195, 135, 45, -15]
ANGS = [n[4] for n in NAMES]
# per class turn so the pose reads from the plaza centre (hunter draws along the ring)
TURN = {'warrior': 0, 'mage': 0, 'hunter': -15, 'cleric': 0}
RS = 18.0
STATUE_POS = []


def ring_statues():
    for (name, cls, mat, crest, deg) in NAMES:
        a = math.radians(deg)
        x, y = math.cos(a) * RS, math.sin(a) * RS
        rot = math.degrees(math.atan2(-x, y))  # plinth front and figure towards the centre
        title = 'CZEMPION SEZONU' if deg > 90 else 'CZEMPION TURNIEJU'
        top = heroes.build_plinth((x, y, ZF), rot, width=3.8, height=6.0, name=name, crest=crest, title=title,
                                  stone_hex='#8E9095')
        heroes.build_statue(cls, mat, (x, y, top), rot + TURN[cls], 11.0)
        STATUE_POS.append((x, y, top, cls, deg))
        dx, dy = -math.cos(a), -math.sin(a)
        # warm floodlight from the paving in front (reads against the sky) + a cool rim from behind
        SPOTS.append(((x + dx * 6.5, y + dy * 6.5, ZF + 0.6), (x, y, top + 6.5), 9000, (1.0, 0.8, 0.6)))
        SPOTS.append(((x - dx * 6.0, y - dy * 6.0, top + 14.0), (x, y, top + 6.0), 5000, (0.55, 0.68, 1.0)))
        bx, by = math.cos(a) * (RS + 4.2), math.sin(a) * (RS + 4.2)
        arch.banner_pole(bx, by, ZF, 13.5, color='sztandar' if deg > 90 else 'sztandar_kraj', bh=6.5, w=2.4,
                         face=(dx, dy, 0), seed=deg)
    for deg in EMPTY:
        a = math.radians(deg)
        x, y = math.cos(a) * RS, math.sin(a) * RS
        rot = math.degrees(math.atan2(-x, y))
        top = heroes.build_plinth((x, y, ZF), rot, width=3.8, height=6.0, name='', crest='sun' if deg < 90 else 'sword',
                                  title='CZEKA NA CZEMPIONA', stone_hex='#8E9095')
        # an empty gilt laurel wreath laid on a marble cushion: the place of the next champion
        box((x, y, top + 0.25), (2.6, 2.6, 0.5), 'marmur', rot=(rot, 'Z'))
        cyl((x, y, top + 0.5), 1.05, 1.05, 0.12, 'mz_granat', seg=16)
        for k in range(18):
            b = 2 * math.pi * k / 18
            ball((x + math.cos(b) * 0.85, y + math.sin(b) * 0.85, top + 0.72), 0.2, 'zloto', sc=(1.4, 0.7, 0.6),
                 u=6, v=4)
        LIGHTS.append((x - math.cos(a) * 3.0, y - math.sin(a) * 3.0, top + 2.0, 160))
    for deg in (180, 124, 56, 0):
        a = math.radians(deg)
        arch.brazier(math.cos(a) * (RS + 0.0), math.sin(a) * (RS + 0.0), ZF, h=4.4, big=0.85) if deg in (124, 56) else None


# ------------------------------------------------------------------------------------------------ gatehouse

def gate_tower(x, y, s):
    """Square tower with ashlar courses, stepped corner buttresses, lancet windows, a machicolated crenellated
    parapet and an octagonal slate spire with spirelets."""
    w = 8.0
    z0, H = ZF, 22.0
    box((x, y, z0 + H / 2 - 3.0), (w, w, H + 6.0), STJ)
    for j in range(int(H / 1.7)):
        ring = z0 + 0.9 + j * 1.7
        box((x, y, ring), (w + 0.06, w + 0.06, 0.1), 'fuga')
    for (cx, cy) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):  # corner buttresses (two set-offs)
        for j, (bw, hh) in enumerate(((1.6, H * 0.55), (1.2, H * 0.85))):
            for ax in (0, 1):
                ox = cx * (w / 2 + bw / 2 - 0.2) if ax == 0 else cx * (w / 2 - 0.9)
                oy = cy * (w / 2 - 0.9) if ax == 0 else cy * (w / 2 + bw / 2 - 0.2)
                box((x + ox, y + oy, z0 + hh / 2 - 1.0), (bw if ax == 0 else 1.6, 1.6 if ax == 0 else bw, hh + 2.0),
                    'marmur' if j else STJ)
    for f, (nx, ny) in enumerate(((0, -1), (0, 1), (s, 0))):  # lancet windows on three faces
        t = (-ny, nx, 0) if ny else (0, nx, 0)
        Mw = frame(Vector((x + nx * w / 2, y + ny * w / 2, z0)), t, (nx, ny, 0))
        for zz, hw in ((11.0, 0.9), (16.5, 1.1)):
            arch_ring(Mw, 0, hw, zz + 2.2, 0.0, ring=0.4, depth=0.25, mat='marmur', key='marmur')
            tracery(Mw @ T(0, 0.35, 0), 0, hw, zz + 2.2, zz, 0.0, glow=True)
            box((0, 0.2, zz - 0.15), (hw * 2 + 0.9, 0.5, 0.3), 'marmur', Mw)
    zt = z0 + H
    for k in range(4):  # machicolation corbels and crenellated parapet
        Mf = T(x, y, 0) @ R(90 * k, 'Z')
        for i in range(7):
            u = -w / 2 + 0.6 + i * (w - 1.2) / 6
            box((u, -w / 2 - 0.45, zt - 0.6), (0.55, 0.9, 0.9), STJ, Mf)
        box((0, -w / 2 - 0.5, zt + 0.25), (w + 2.0, 1.0, 0.8), STJ, Mf)
        for i in range(5):
            u = -w / 2 - 0.4 + i * (w + 0.8) / 4
            box((u, -w / 2 - 0.5, zt + 1.3), (1.1, 1.0, 1.4), STJ, Mf)
    # octagonal spire on a drum, spirelets in the corners
    cyl((x, y, zt + 0.6), w * 0.5, w * 0.5, 1.4, ST, seg=8, M=R(22.5, 'Z') if False else lib.I4)
    sp = cyl((0, 0, 0), w * 0.56, 0.12, 14.0, 'dach', seg=8, M=T(x, y, zt + 2.0) @ R(22.5, 'Z'))
    for j in range(5):  # slate courses on the spire (lighter rings)
        rr = w * 0.56 * (1 - (j * 2.4 + 1.2) / 14.0)
        cyl((0, 0, 0), rr + 0.06, rr - 0.1, 0.3, 'dach_listwy', seg=8, M=T(x, y, zt + 2.0 + j * 2.4 + 1.2) @ R(22.5, 'Z'))
    for k in range(4):  # dormer gablets at the spire foot
        Mf = T(x, y, zt + 2.0) @ R(90 * k, 'Z')
        prism([(-0.9, 0), (0.9, 0), (0, 2.2)], 1.6, 'dach_b', Mf @ T(0, -w * 0.42, 0))
        box((0, -w * 0.5 + 0.05, 0.75), (1.0, 0.1, 1.2), 'okna', Mf)
    ball((x, y, zt + 16.2), 0.5, 'zloto', u=8, v=5)
    limb((x, y, zt + 16.5), (x, y, zt + 18.5), 0.08, 0.02, 'zloto', seg=6)
    for (cx, cy) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        pinnacle(x + cx * (w / 2 + 0.3), y + cy * (w / 2 + 0.3), zt + 2.0, 0.9, 4.0)
    LIGHTS.append((x, y - w / 2 - 3.0, z0 + 13.0, 500))


def north_gate():
    y = RB + 2.0
    for s in (-1, 1):
        x = s * 9.5
        gate_tower(x, y + 1.0, s)
        arch.hall_board(x, y - 3.4, ZF, 0, w=6.6, h=9.5, stone='marmur', dark=STJ)
        # gothic canopy over the board
        Mc = frame(Vector((x, y - 4.2, ZF)), (1, 0, 0), (0, -1, 0))
        prism([(-4.2, 0), (4.2, 0), (0, 4.4)], 0.5, 'marmur', Mc @ T(0, 0, 13.0))
        prism([(-3.4, 0.4), (3.4, 0.4), (0, 3.6)], 0.3, 'kamien_sadza', Mc @ T(0, -0.05, 13.0))
        for q in (-1, 1):
            pinnacle(x + q * 4.2, y - 4.2, ZF + 11.0, 0.8, 3.6, 'marmur')
            box((x + q * 4.2, y - 4.0, ZF + 5.5), (0.7, 0.7, 11.0), 'marmur')
        ball((x, y - 4.45, ZF + 15.6), 0.35, 'zloto', u=8, v=5)
        LIGHTS.append((x, y - 10.0, ZF + 7.0, 1000))
        arch.brazier(x - s * 5.6, y - 5.2, ZF, h=4.6, big=0.85)
    # pointed gateway between the towers with a wimperg (gable) and a carved crest, a gallery above
    w, sp = 8.4, 9.0
    M = frame(Vector((0, y - 2.0, ZF)), (1, 0, 0), (0, -1, 0))
    box((0, y + 1.0, ZF + 11.5), (11.0, 6.0, 23.0), STJ)  # block (opening cut visually by the dark recess)
    arc = lancet(w / 2, sp)
    prism(list(reversed([(-w / 2, 0)] + arc + [(w / 2, 0)])), 0.1, 'kamien_sadza', M @ T(0, 0.02, 0), y0=0.05,
          back=False, sides=False)
    for i, rr in enumerate((1.0, 0.6, 0.3)):
        arch_ring(M, 0, w / 2 + i * 0.4, sp, 0.1 + i * 0.12, ring=0.4, depth=0.3,
                  mat='marmur' if i % 2 == 0 else STD, key='marmur')
    # iron gate leaves (portcullis bars) behind
    for i in range(9):
        u = -w / 2 + 0.5 + i * (w - 1.0) / 8
        hh = sp + (crown(w / 2) * (1 - (2 * abs(u) / w) ** 2) if abs(u) < w / 2 else 0) - 0.6
        box((u, -0.4, hh / 2), (0.18, 0.18, hh), 'metal', M)
    for zz in (2.0, 5.0, 8.0):
        box((0, -0.4, zz), (w - 0.6, 0.15, 0.18), 'metal', M)
    wz = sp + crown(w / 2)
    prism([(-w / 2 - 1.4, 0), (w / 2 + 1.4, 0), (0, 6.0)], 0.5, 'marmur', M @ T(0, 0.55, wz - 2.2))
    prism([(-w / 2 - 0.4, 0.5), (w / 2 + 0.4, 0.5), (0, 5.0)], 0.2, 'kamien_sadza', M @ T(0, 0.75, wz - 2.2))
    shield(M, 0, wz + 0.4, 0.9, 1.25, field='sztandar', charge='zloto')
    lib.emblem(M @ T(0, 1.05, wz + 0.4), 0.6, 0.12, field='sztandar', charge='zloto')
    for q in (-1, 1):
        pinnacle(q * (w / 2 + 1.4), y - 2.7, ZF + wz - 2.2, 0.8, 3.6, 'marmur')
    ball((0, y - 2.75, ZF + wz + 4.0), 0.4, 'zloto', u=8, v=5)
    # gallery with lit tracery windows above the gate
    for i, u in enumerate((-3.0, 0.0, 3.0)):
        tracery(M, u, 0.9, wz + 8.4, wz + 5.6, 0.05, glow=True)
        arch_ring(M, u, 0.9, wz + 8.4, 0.0, ring=0.35, depth=0.25, mat='marmur', key='marmur')
    box((0, y - 2.4, ZF + 23.2), (12.0, 1.4, 0.6), STJ)
    for i in range(6):
        box((-5.0 + i * 2.0, y - 2.4, ZF + 24.1), (1.1, 1.3, 1.3), STJ)
    for s in (-1, 1):
        arch.banner_pole(s * 3.6, y - 3.6, ZF, 12.5, color='sztandar_kraj', bh=7.0, w=2.2, face=(0, -1, 0), seed=s)


# ------------------------------------------------------------------------------------------------ entrance

def entrance():
    """Stair from the forecourt between two richly carved pylons crowned by bronze knights; balustrades and
    lanterns along the flight; a lamp-lit forecourt of slabs."""
    y0, y1 = -40.0, -33.6
    arch.stairs(0, y0, y1, Z0, ZF, 18.0, mat=STJ, edge='marmur', cheeks=True, cheek_mat=ST)
    for s in (-1, 1):  # balustrades on the cheeks, following the slope
        xb = s * (9.0 + 0.7)
        balustrade_line((xb, y0 - 0.2, Z0 + 1.1), (xb, y1 + 0.3, ZF + 1.1))
        for (yy, zz) in ((y0 - 0.6, Z0 + 1.1), (y1 + 0.6, ZF + 1.1)):
            box((xb, yy, zz + 0.8), (1.0, 1.0, 1.6), 'marmur')
            ball((xb, yy, zz + 1.9), 0.35, 'marmur', u=8, v=5)
        LIGHTS.append(arch.lamp_post(s * 11.2, y0 - 1.5, Z0) + (420,))
        LIGHTS.append(arch.lamp_post(s * 11.2, y1 + 1.0, ZF) + (320,))
    # forecourt slabs and kerbs
    box((0, -52, Z0 - 0.6), (60, 26, 1.2), 'plyty')
    for i in range(-14, 15):
        for j in range(7):
            box((i * 2.1 + (1.05 if j % 2 else 0), -62 + j * 3.3, Z0 + 0.02), (1.9, 3.0, 0.08),
                'plyty_jasne' if (i + j) % 3 else 'plyty')
    for s in (-1, 1):
        box((s * 30.2, -52, Z0 + 0.2), (0.6, 26, 0.5), 'marmur')
    for s in (-1, 1):
        x = s * 13.2
        yc = -36.6
        W, D, H = 4.8, 6.0, ZF + 9.0
        box((x, yc, H / 2), (W, D, H), STJ)
        box((x, yc, 0.6), (W + 1.0, D + 1.0, 1.2), ST)  # plinth moulding
        box((x, yc, 1.3), (W + 0.6, D + 0.6, 0.3), 'marmur')
        for (cx, cy) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):  # clustered corner shafts
            for (ox, oy) in ((0.0, 0.0), (0.35 * cx, 0.0), (0.0, 0.35 * cy)):
                cyl((x + cx * (W / 2) + ox, yc + cy * (D / 2) + oy, 1.4), 0.26, 0.26, H - 2.6, 'marmur', seg=8,
                    smooth=True)
            cyl((x + cx * W / 2, yc + cy * D / 2, H - 1.3), 0.6, 0.5, 0.5, STJ, seg=8)
        Mp = frame(Vector((x, yc - D / 2, 0)), (1, 0, 0), (0, -1, 0))
        # pointed panel with the carved crest (in stone, not gilt plaques) and a quatrefoil
        box((0, 0.02, 7.0), (3.4, 0.1, 7.6), 'kamien_sadza', Mp)
        spandrel(Mp, 0, 1.7, 9.4, 11.6, -0.1, 0.3, 'marmur')
        for q in (-1, 1):
            box((q * 1.85, 0.0, 6.7), (0.36, 0.4, 7.4), 'marmur', Mp)
        shield(Mp, 0, 7.6, 0.35, 1.5, field='kamien', charge='kamien_ciemny')
        for q in (-1, 1):  # crossed swords carved over the shield
            limb(Mp @ Vector((-0.9 * q, 0.5, 6.2)), Mp @ Vector((0.9 * q, 0.5, 9.0)), 0.09, 0.06, 'marmur', seg=4)
            box((0, 0, 0), (0.7, 0.16, 0.14), 'zloto', Mp @ T(-0.72 * q, 0.5, 6.45) @ R(q * 58, 'Y'))
        quatrefoil(Mp, 0, 3.0, 0.6, 0.1)
        # cornice with dentils
        box((x, yc, H + 0.1), (W + 0.8, D + 0.8, 0.4), 'marmur')
        for k in range(4):
            Mf = T(x, yc, 0) @ R(90 * k, 'Z')
            L = W if k % 2 == 0 else D
            other = D if k % 2 == 0 else W
            for i in range(int(L / 0.5)):
                box((-L / 2 + 0.25 + i * 0.5, -other / 2 - 0.25, H - 0.25), (0.25, 0.35, 0.3), STJ, Mf)
        box((x, yc, H + 0.5), (W + 1.2, D + 1.2, 0.45), STJ)
        for (cx, cy) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            pinnacle(x + cx * (W / 2 + 0.3), yc + cy * (D / 2 + 0.3), H + 0.7, 0.7, 2.8)
        # v04: a great fire basket crowns each pylon (no more figures: the critic counted 12 at once)
        top = H + 0.75
        box((x, yc, top + 0.4), (2.4, 2.4, 0.8), 'marmur')
        arch.brazier(x, yc, top + 0.8, h=2.6, big=1.15)
        arch.brazier(x - s * 0.0, yc - D / 2 - 2.6, Z0, h=4.2, big=0.8)


# ------------------------------------------------------------------------------------------------ town / terrain

def gable_roof(a, b, wall_half, rise, eave_wall, over=1.8, ext=(1.0, 1.0), rows=4):
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    half = wall_half + over
    slope_k = rise / wall_half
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
            dist0 = half * (1 - f0) - 0.15
            z0 = eave + (ridge - eave) * f0 + 0.6
            box((0, 0, 0), (L + 0.1, 0.35, 0.22), 'dach_listwy',
                T(*(mid + n * side * dist0 + Vector((0, 0, z0)))) @ R(ang, 'Z') @ R(-side * slope, 'X'))
    box((0, 0, 0), (L + 0.3, 1.1, 0.9), 'dach_listwy', T(*(mid + Vector((0, 0, ridge + 0.55)))) @ R(ang, 'Z'))
    for p in (a2, b2):
        for side in (-1, 1):
            q0 = p + n * side * half + Vector((0, 0, eave + 0.2))
            q1 = p + Vector((0, 0, ridge + 0.5))
            limb(q0, q1, 0.28, 0.28, 'drewno', seg=4, smooth=False)
    return ridge + 1.0


def chimney(x, y, z0, h):
    box((x, y, z0 + h * 0.35), (2.0, 2.0, h * 0.7), 'kamien_ciemny')
    box((x, y, z0 + h * 0.85), (2.0, 2.0, h * 0.3), 'kamien_sadza')
    box((x, y, z0 + h + 0.25), (2.6, 2.6, 0.5), 'kamien')


def house(x, y, rot, w, d, seed):
    """Half-timbered town house (same recipe as arena v03 / miasto): stone plinth into the slope, plaster ground
    floor, jettied timbered upper floor, lit windows with shutters, door, steep slate roof, chimney."""
    r = random.Random(seed)
    z = min(gnd(x + dx, y + dy) for dx in (-w / 2, w / 2) for dy in (-d / 2, d / 2))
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
    for sy in (-1, 1):
        n = max(3, int(wu / 2.7))
        for i in range(1, n):
            xi = -wu / 2 + wu * i / n
            box((xi, sy * (du / 2 + 0.03), (zu0 + zu1) / 2), (0.3, 0.12, zu1 - zu0), 'drewno', W)
        for sx in (-1, 1):
            ang = math.degrees(math.atan2(zu1 - zu0, wu / n)) * -sx
            box((sx * (wu / 2 - wu / n / 2), sy * (du / 2 + 0.05), (zu0 + zu1) / 2),
                (0.28, 0.12, math.hypot(zu1 - zu0, wu / n)), 'drewno', W, rot=(ang, 'Y'))
        box((0, sy * (du / 2 + 0.04), (zu0 + zu1) / 2 - 0.2), (wu, 0.12, 0.26), 'drewno', W)
    Mf = W @ T(w / 2, -d / 2, 0) @ R(180, 'Z')
    Mu = W @ T(wu / 2, -du / 2, 0) @ R(180, 'Z')
    nwin = max(2, int(w / 4.2))
    door_i = r.randrange(nwin)
    for i in range(nwin):
        u = w * (i + 0.5) / nwin
        if i == door_i:
            lib.door(Mf, u, w=2.6, h=5.0, lamp=r.random() < 0.6, lit=r.random() < 0.3)
        else:
            lib.window(Mf, u, 2.0, 1.9, 3.0, r.random() < 0.65)
        lib.window(Mu, u + 0.6, H1 + 1.6, 1.8, 3.0, r.random() < 0.7, shutters=True)
    Mb = W @ T(-wu / 2, du / 2, 0)
    for i in range(max(1, nwin - 1)):
        lib.window(Mb, wu * (i + 0.5) / max(1, nwin - 1), H1 + 1.6, 1.8, 3.0, r.random() < 0.5, shutters=False)
    rise = du * r.uniform(0.75, 0.95)
    a = W @ Vector((-wu / 2, 0, 0))
    b = W @ Vector((wu / 2, 0, 0))
    gable_roof((a.x, a.y), (b.x, b.y), du / 2, rise, z + H, over=1.3, ext=(0.9, 0.9), rows=4)
    for sx in (-1, 1):
        Mg = W @ T(sx * wu / 2, sx * du / 2, 0) @ R(-90 * sx, "Z")
        prism([(0, H), (du, H), (du / 2, H + rise - 0.3)], 0.4, 'tynk', Mg, y0=-0.4, back=False)
        box((du / 2, 0.06, H + (rise - 0.3) / 2), (0.3, 0.14, rise - 0.3), 'drewno', Mg)
        box((du / 2, 0.06, H + 0.9), (du * 0.8, 0.14, 0.26), 'drewno', Mg)
        if r.random() < 0.6:
            block(Mg, du / 2 - 0.5, du / 2 + 0.5, H + 1.4, H + 2.9, 0.0, 0.08, 'okna', bottom=False, sides=False)
    if r.random() < 0.8:
        cp = W @ Vector((r.uniform(-wu / 3, wu / 3), du * 0.18, 0))
        chimney(cp.x, cp.y, z + H + rise * 0.4, rise * 0.75 + 2.5)


def town():
    """v04: terraced houses in continuous rows along the contour streets of each terrace (both sides of the
    street, fronts to the street, slight jitter only), and along both sides of the arena road; no grid, no random
    turns."""
    r = random.Random(17)
    placed = []
    for side in (-1, 1):  # the road down to the arena
        yy = -70.0
        while yy > -230:
            w = r.uniform(10.5, 13.5)
            d = r.uniform(8.5, 10.0)
            x = side * (31.0 + d / 2 + r.uniform(0, 0.6))
            house(x, yy - w / 2, 90 if side < 0 else -90, w, d, r.randrange(10 ** 6))
            placed.append((x, yy - w / 2))
            yy -= w + r.uniform(0.4, 1.2)
    # blocks of 3-6 terraced houses along each contour street, broken by lanes, little squares and trees; the
    # inner row stands back from the wall top so the terrace edge (wall + coping) stays visible from above
    TREES.clear()
    for ti, (rr0, _) in enumerate(STEPS):  # garden trees along the top of each terrace wall
        n = int(rr0 / 5.5)
        for k in range(n):
            if r.random() < 0.45:
                continue
            ag = 2 * math.pi * (k + r.uniform(-0.2, 0.2)) / n
            TREES.append((math.cos(ag) * (rr0 - 4.0), math.sin(ag) * (rr0 - 4.0)))
    for ti, (street, (rr0, _)) in enumerate(zip(STREETS, STEPS)):
        for row, face_in in ((-1, False), (1, True)):
            if row < 0 and ti < 2:
                continue  # inner side of terraces 1-2: gardens on the wall top, so the terrace edges show
            d_house = 9.0
            rad0 = street + row * (4.2 + d_house / 2)
            a = r.uniform(0, 0.3)
            while a < 2 * math.pi:
                nb = r.randint(3, 5)
                rad = rad0 + r.uniform(-1.2, 1.2) * (1 if row > 0 else 0.3)
                for _ in range(nb):
                    w = r.uniform(9.5, 13.0)
                    d = r.uniform(8.2, 9.6)
                    am = a + (w / 2) / rad
                    x, y = math.cos(am) * rad, math.sin(am) * rad
                    a += (w + r.uniform(0.2, 0.8)) / rad
                    if abs(x) < 36 and y < -28:
                        continue
                    if any(math.hypot(x - px, y - py) < 9.0 for px, py in placed):
                        continue
                    rot = math.degrees(math.atan2(-x, y)) + (0 if face_in else 180) + r.uniform(-2, 2)
                    house(x, y, rot, w, d, r.randrange(10 ** 6))
                    placed.append((x, y))
                gap = r.choice((8.0, 12.0, 16.0, 24.0))  # lane / yard / small square
                for q in range(int(gap // 6)):
                    ag = a + (3.0 + 6.0 * q) / rad
                    TREES.append((math.cos(ag) * rad, math.sin(ag) * rad))
                a += gap / rad
    return len(placed)


def retaining_walls():
    """Ashlar retaining walls on every terrace step (coping, buttresses every few metres, a stair now and then)."""
    for (rr, zz) in STEPS:
        n = int(rr * 2.0)
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = math.cos(a) * rr, math.sin(a) * rr
            if abs(x) < 34 and y < -30:
                continue
            zt = gnd(math.cos(a) * (rr - 2.5), math.sin(a) * (rr - 2.5))
            zb = gnd(math.cos(a) * (rr + 2.5), math.sin(a) * (rr + 2.5))
            if zt - zb < 1.5:
                continue
            seglen = 2 * math.pi * rr / n + 0.1
            box((x, y, (zb - 1.0 + zt + 0.3) / 2), (1.6, seglen, zt - zb + 1.3), ST, rot=(math.degrees(a), 'Z'))
            box((math.cos(a) * (rr - 0.1), math.sin(a) * (rr - 0.1), zt + 0.45), (2.0, seglen, 0.35), STJ,
                rot=(math.degrees(a), 'Z'))
            if k % 6 == 0:
                bx, by = math.cos(a) * (rr + 1.1), math.sin(a) * (rr + 1.1)
                box((bx, by, (zb + zt) / 2 - 0.3), (1.2, 1.4, zt - zb + 0.4), STJ, rot=(math.degrees(a), 'Z'))
            if k % 6 == 3 and r_lamp(k):
                LIGHTS.append((math.cos(a) * (rr - 1.0), math.sin(a) * (rr - 1.0), zt + 2.2, 90))


def r_lamp(k):
    return k % 12 == 3


def build():
    podium()
    plaza_floor()
    fire_column()
    cloister()
    north_gate()
    entrance()
    ring_statues()
    retaining_walls()
    arch.arena_backdrop(-120.0, r=60.0, h=34.0, a0=-45, a1=45)


def scenery(sc):
    """Terrain mesh on gnd() (no bare planes: covers everything outside the drum and the forecourt), the town
    houses as separate objects, pines and the snowy peaks."""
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
    xs = [-360 + 720 * i / N for i in range(N + 1)]
    ys = [-360 + 720 * j / N for j in range(N + 1)]
    vv = [[g.verts.new((x, y, gnd(x, y) - 0.05)) for x in xs] for y in ys]
    for j in range(N):
        for i in range(N):
            if all(math.hypot(xs[a], ys[b]) < RB for a in (i, i + 1) for b in (j, j + 1)):
                continue
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('terrain', g, lib.haze_material('grass', '#4A6A3E', 1.0, dist=1500.0, haze='#3A4A6A'))
    r = random.Random(5)
    g = bmesh.new()  # cobbled road to the arena and lanes between the houses
    yy = -66.0
    while yy > -330:
        for j in range(-12, 13):
            x = j * 2.3 + (1.15 if int(yy) % 2 else 0) + r.uniform(-0.2, 0.2)
            bmesh.ops.create_cube(g, size=1.0, matrix=T(x, yy, gnd(x, yy) - 0.02) @ S(2.0, 1.7, 0.2))
        yy -= 1.95
    for rr in (40.0,) + STREETS:  # ring lane round the drum + the contour streets of the terraces
        n = int(rr * 2.4)
        for k in range(n):
            a = 2 * math.pi * k / n
            for q in (-1, 0, 1):
                x, y = math.cos(a) * (rr + q * 2.0), math.sin(a) * (rr + q * 2.0)
                if abs(x) < 33 and y < -30:
                    continue
                bmesh.ops.create_cube(g, size=1.0, matrix=T(x, y, gnd(x, y) - 0.02) @ R(math.degrees(a), 'Z') @
                                      S(1.8, 2.1, 0.2))
    obj('street', g, lib.haze_material('cobbles', '#6B6A67', 0.9))
    keep = lib.bm
    lib.bm = bmesh.new()
    n = town()
    hb = lib.bm
    lib.bm = keep
    for i, name in enumerate(lib.MATS):
        b2 = hb.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        hx, ro, mt, em, rbx = lib.MATS[name]
        obj('town_' + name, b2, lib.make_material('town_' + name, hx, ro, mt, em))
    hb.free()
    print('HOUSES', n, flush=True)
    tr, tk = bmesh.new(), bmesh.new()
    for (x, y) in TREES:
        if abs(x) < 36 and y < -28:
            continue
        z = gnd(x, y)
        h = r.uniform(5.5, 8.0)
        bmesh.ops.create_cone(tk, cap_ends=True, segments=6, radius1=0.45, radius2=0.3, depth=h * 0.5,
                              matrix=T(x, y, z + h * 0.25))
        for j in range(3):
            bmesh.ops.create_icosphere(tr, subdivisions=1, radius=h * r.uniform(0.28, 0.36),
                                       matrix=T(x + r.uniform(-1, 1), y + r.uniform(-1, 1), z + h * (0.6 + 0.12 * j)))
    obj('trees', tr, lib.haze_material('crown', '#2F4A30', 1.0, dist=900.0, haze='#3A4A6A'))
    obj('trunks', tk, lib.haze_material('trunk', '#3A2C20', 1.0))
    pine_mats = [lib.haze_material('pine%d' % k, c, 1.0, dist=900.0, haze='#3A4A6A')
                 for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    pines = [bmesh.new() for _ in range(3)]
    for k in range(160):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(175, 340)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -100 and abs(x) < 70:
            continue
        h = r.uniform(18, 34)
        bmesh.ops.create_cone(pines[k % 3], cap_ends=True, segments=7, radius1=h * 0.28, radius2=0, depth=h,
                              matrix=T(x, y, gnd(x, y) + h / 2 + 2))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    rock_m = lib.haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = lib.haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360), (900, -300, 300, 220),
                          (-900, -200, 330, 240), (-500, -900, 420, 300), (500, -1000, 460, 300)):
        rq = random.Random(int(x))
        m = T(x, y, 0) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h,
                                    matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12,
                                rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
    return objs


# ------------------------------------------------------------------------------------------------ shading

DARKEN = {'kamien', 'kamien_jasny', 'kamien_ciemny', 'kamien_sadza', 'marmur', 'marmur_cien', 'plyty', 'plyty_jasne',
          'drewno', 'deski', 'tynk', 'tynk_b', 'fuga', 'mz_krem', 'mz_granat', 'mz_czerw', 'mz_zloto', 'braz'}
SLATE = {'dach', 'dach_b'}


def crevices():
    """Dark crevices on stone, marble, timber and plaster (AO in the shader) so carving reads at dusk; slate
    roofs get a tile pattern (brick texture in object space) with tone variation."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        base = m.name.split('_', 1)[1] if '_' in m.name else m.name
        key = None
        for cand in sorted(DARKEN | SLATE, key=len, reverse=True):
            if m.name.endswith('_' + cand) or m.name == cand:
                key = cand
                break
        if key is None:
            continue
        nt = m.node_tree
        p = nt.nodes.get('Principled BSDF')
        if p is None:
            continue
        col = tuple(p.inputs['Base Color'].default_value)
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples = 8
        ao.only_local = False
        ao.inputs['Distance'].default_value = 0.9
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.2
        mr.inputs['From Max'].default_value = 0.95
        mr.inputs['To Min'].default_value = 0.85
        mr.inputs['To Max'].default_value = 0.0
        nt.links.new(ao.outputs['AO'], mr.inputs['Value'])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        nt.links.new(mr.outputs[0], mix.inputs['Factor'])
        dark = (col[0] * 0.28, col[1] * 0.28, col[2] * 0.3, 1.0)
        mix.inputs['B'].default_value = dark
        tc = nt.nodes.new('ShaderNodeTexCoord')
        if key in SLATE:
            br = nt.nodes.new('ShaderNodeTexBrick')
            br.inputs['Scale'].default_value = 1.0
            br.inputs['Mortar Size'].default_value = 0.04
            br.inputs['Brick Width'].default_value = 1.1
            br.inputs['Row Height'].default_value = 0.55
            br.inputs['Color1'].default_value = col
            br.inputs['Color2'].default_value = (col[0] * 0.8, col[1] * 0.82, col[2] * 0.88, 1.0)
            br.inputs['Mortar'].default_value = (col[0] * 0.35, col[1] * 0.35, col[2] * 0.4, 1.0)
            nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
            nt.links.new(br.outputs['Color'], mix.inputs['A'])
        else:
            noi = nt.nodes.new('ShaderNodeTexNoise')
            noi.inputs['Scale'].default_value = 0.35
            noi.inputs['Detail'].default_value = 6.0
            nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
            ramp = nt.nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].position = 0.3
            ramp.color_ramp.elements[0].color = (col[0] * 0.82, col[1] * 0.83, col[2] * 0.86, 1.0)
            ramp.color_ramp.elements[1].position = 0.75
            ramp.color_ramp.elements[1].color = (min(1, col[0] * 1.08), min(1, col[1] * 1.08), min(1, col[2] * 1.1), 1)
            nt.links.new(noi.outputs['Fac'], ramp.inputs['Fac'])
            nt.links.new(ramp.outputs['Color'], mix.inputs['A'])
        nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])


# ------------------------------------------------------------------------------------------------ main

build()
sc, tris = common.finalize('placC', OUT, None)
if '--no-render' not in argv:
    cam = common.setup(sc, SAMPLES, (1280, 720), sun_energy=1.0, sun_az=-150, sun_el=8, exposure=0.2)
    scenery(sc)
    crevices()
    for (x, y, z, e) in LIGHTS:
        common.point(sc, 'l', (x, y, z), e)
    for (loc, tgt, e, c) in SPOTS:
        common.spot(sc, 's', loc, tgt, e, angle=32, color=c)
    sx, sy, stop, _, _ = STATUE_POS[0]  # AELRIC, warrior (west)
    a0 = math.radians(ANGS[0])
    ix, iy = -math.cos(a0), -math.sin(a0)  # towards the centre (the figure faces it)
    px, py = -iy, ix
    cx, cy = sx + ix * 15.0 - px * 9.0, sy + iy * 15.0 - py * 9.0
    shots = {
        1: ((7.0, -80.0, road_z(-80.0) + 4.5), (0.0, -12.0, 12.0), 24),  # approach from the arena road
        2: ((-13.0, -24.0, ZF + 4.6), (5.0, 18.0, ZF + 8.5), 18),  # hero view of the ring from the stair head
        3: ((cx, cy, ZF + 8.0), (sx, sy, stop + 5.0), 24),  # statue close-up at chest height (from the cloister walk)
        4: ((-150.0, -205.0, 92.0), (0.0, 8.0, -4.0), 30),  # 3/4 from above: hill, terraces, streets
    }
    common.shoot(sc, cam, shots, SHOTS, os.path.join(OUT, TAG + '_%d.png'))
