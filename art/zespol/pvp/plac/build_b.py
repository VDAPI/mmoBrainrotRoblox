"""pvp.plac_czempionow v02b "Krag Czempionow": a round plaza raised on a terrace north of the Ristalle. A wide
grand stair climbs between two pylons crowned with braziers; on the plaza eight white-marble champions on fluted
round plinths stand in a ring facing the Champions' Fire, which burns in a bowl on a tall carved column in the middle
of a mosaic sun. A ring arcade of round arches closes the plaza; at the back a monumental gate with two towers holds
the two Hall of Fame boards on either side of its arch.

Levels: forecourt z 0, plaza z 6 (centre (0, 0), radius 26).
python3 build_b.py [--shots 1,2,3,4] [--samples 32] [--out DIR] [--no-render]
"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import lib, common, statues, arch
from lib import box, cyl, limb, ball, prism, T, R, S, frame, arch_pts, opening_pts, voussoir_arch, FIRES
from mathutils import Vector

argv = sys.argv[1:]
SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')] if '--shots' in argv else [1, 2, 3, 4]
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 32
OUT = argv[argv.index('--out') + 1] if '--out' in argv else HERE
TAG = argv[argv.index('--tag') + 1] if '--tag' in argv else 'v02b'

Z0, Z1 = 0.0, 6.0
RP = 26.0  # plaza radius
LIGHTS = []
SPOTS = []


def ring_seg(r0, r1, a0, a1, z0, z1, mat, n=48):
    """Annular slab from angle a0 to a1 (radians)."""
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


def terrace():
    # forecourt
    box((0, -50, Z0 - 0.5), (60, 26, 1.0), 'plyty')
    for i in range(-14, 15):
        for j in range(7):
            box((i * 2.1 + (1.05 if j % 2 else 0), -60 + j * 3.3, Z0 + 0.02), (1.9, 3.0, 0.08),
                'plyty_jasne' if (i + j) % 3 else 'plyty')
    # round podium of coursed blocks: drum wall with buttresses, coping, and the plaza disc
    cyl((0, 0, Z0 - 1.0), RP + 7.0, RP + 7.0, Z1 + 0.6 - (Z0 - 1.0), 'kamien', seg=64)
    for k in range(40):  # block joints on the drum
        a = 2 * math.pi * k / 40
        box((math.cos(a) * (RP + 7.02), math.sin(a) * (RP + 7.02), (Z0 + Z1) / 2), (0.12, 0.6, Z1 - Z0 + 1.4), 'fuga',
            rot=(math.degrees(a), 'Z'))
    for k in range(16):
        a = 2 * math.pi * k / 16 + math.pi / 16
        if abs(math.degrees(a) - 270) < 30:
            continue
        box((math.cos(a) * (RP + 7.6), math.sin(a) * (RP + 7.6), (Z0 + Z1) / 2 - 0.3), (2.2, 2.6, Z1 - Z0 + 1.6),
            'kamien_jasny', rot=(math.degrees(a), 'Z'))
    ring_seg(RP + 6.6, RP + 7.6, 0, 2 * math.pi, Z1 + 0.6, Z1 + 0.9, 'kamien_jasny', n=64)


def plaza_floor():
    """Mosaic sun: concentric rings of coloured stone, 16 rays from the column, a granite outer band."""
    cyl((0, 0, Z1 + 0.6), RP + 6.6, RP + 6.6, 0.05, 'plyty', seg=64)
    zf = Z1 + 0.65
    ring_seg(RP - 2.0, RP + 6.6, 0, 2 * math.pi, zf, zf + 0.04, 'plyty_jasne', n=64)
    ring_seg(RP - 3.2, RP - 2.0, 0, 2 * math.pi, zf, zf + 0.06, 'mz_granat', n=64)
    ring_seg(RP - 3.6, RP - 3.2, 0, 2 * math.pi, zf, zf + 0.07, 'mz_zloto', n=64)
    ring_seg(7.5, RP - 3.6, 0, 2 * math.pi, zf, zf + 0.04, 'mz_krem', n=64)
    for k in range(32):  # rays: long gold and short red wedges alternating
        a = 2 * math.pi * k / 32
        L = (RP - 4.2) if k % 2 == 0 else 15.0
        w = 1.3 if k % 2 == 0 else 0.9
        Mr = T(0, 0, zf + 0.05) @ R(math.degrees(a), 'Z')
        prism([(7.6, -w), (L, 0), (7.6, w)], 0.08, 'mz_zloto' if k % 2 == 0 else 'mz_czerw', Mr @ R(90, 'X'))
    # small diamonds between the rays near the outer ring
    for k in range(32):
        a = 2 * math.pi * (k + 0.5) / 32
        box((math.cos(a) * (RP - 5.6), math.sin(a) * (RP - 5.6), zf + 0.07), (0.9, 0.9, 0.06), 'mz_granat',
            rot=(math.degrees(a) + 45, 'Z'))
    ring_seg(6.0, 7.5, 0, 2 * math.pi, zf, zf + 0.08, 'mz_czerw', n=48)
    ring_seg(5.6, 6.0, 0, 2 * math.pi, zf, zf + 0.09, 'mz_zloto', n=48)


def fire_column():
    """Stepped base, square pedestal with gilt reliefs, a fluted column wrapped by a bronze laurel band, and on top a
    wide bowl with the Champions' Fire, visible above the arcade from the town."""
    z = Z1 + 0.65
    for k, r in enumerate((5.4, 4.4, 3.4)):
        cyl((0, 0, z + k * 0.6), r, r, 0.6, 'marmur' if k % 2 else 'kamien_jasny', seg=8)
    zp = z + 1.8
    box((0, 0, zp + 2.0), (4.4, 4.4, 4.0), 'kamien_jasny')
    for k in range(4):
        Mf = R(90 * k, 'Z') @ T(0, -2.22, zp + 2.0)
        box((0, 0, 0), (3.2, 0.1, 2.8), 'kamien', Mf)
        box((0, -0.08, 0), (2.9, 0.08, 2.5), 'marmur', Mf)
        cyl((0, 0, 0), 0.75, 0.75, 0.12, 'zloto', seg=14, M=Mf @ T(0, -0.2, 0) @ R(90, 'X'), smooth=True)
        for j in range(10):
            a = 2 * math.pi * j / 10
            limb((math.cos(a) * 0.85, -0.25, math.sin(a) * 0.85), (math.cos(a) * 1.25, -0.25, math.sin(a) * 1.25),
                 0.12, 0.0, 'zloto', seg=4, M=Mf, smooth=False)
    box((0, 0, zp + 4.2), (5.0, 5.0, 0.4), 'kamien_jasny')
    box((0, 0, zp + 4.45), (4.6, 4.6, 0.12), 'zloto')
    top = arch.column(0, 0, zp + 4.5, 15.0, 1.25, stone='marmur', dark='marmur_cien', order='corinth')
    M = T(0, 0, zp + 4.5)
    for j in range(3):  # bronze laurel bands around the shaft
        zz = 5.0 + j * 3.2
        for k in range(14):
            a = 2 * math.pi * k / 14
            ball((math.cos(a) * 1.18, math.sin(a) * 1.18, zz + 0.3 * math.sin(a * 3)), 0.32, 'braz_jasny', M=M,
                 sc=(0.6, 1.3, 0.55), u=6, v=4)
    zt = top + 0.3
    cyl((0, 0, zt), 0.9, 3.2, 1.6, 'braz_jasny', seg=24, smooth=True)
    cyl((0, 0, zt + 1.6), 3.3, 3.3, 0.25, 'zloto', seg=24, smooth=True)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        limb((math.cos(a) * 1.5, math.sin(a) * 1.5, zt - 0.6), (math.cos(a) * 3.1, math.sin(a) * 3.1, zt + 1.5), 0.2,
             0.14, 'zloto', seg=6)
    ball((0, 0, zt + 1.75), 2.7, 'zar', sc=(1, 1, 0.25), u=12, v=5)
    lib.flame_drop((0, 0, zt + 1.7), 1.5, 5.0, 'ogien', lean=(0.3, 0.2), u=9, v=6)
    r = random.Random(5)
    for k in range(6):
        a = 2 * math.pi * k / 6
        lib.flame_drop((math.cos(a) * 1.7, math.sin(a) * 1.7, zt + 1.7), 0.75, r.uniform(2.0, 3.2), 'ogien',
                       lean=(math.cos(a) * 0.4, math.sin(a) * 0.4), u=7, v=5)
    FIRES.append((0, 0, zt + 4.5))
    LIGHTS.append((0, 0, zt + 7.0, 9000))
    LIGHTS.append((0, -6, Z1 + 6.0, 1500))
    return zt


def arcade():
    """Ring of round arches on piers with engaged columns, an attic band with gilt shields; open towards the stair
    (south, 60 deg) and interrupted by the north gate."""
    r = RP + 2.0
    n = 20
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / n
        deg = math.degrees(a)
        if abs(deg - 270) < 28 or abs(deg - 90) < 16:
            continue
        x, y = math.cos(a) * r, math.sin(a) * r
        t = Vector((-math.sin(a), math.cos(a), 0))
        nrm = Vector((-math.cos(a), -math.sin(a), 0))  # towards the centre
        seg = 2 * r * math.sin(math.pi / n) + 0.05
        M = frame(Vector((x, y, Z1 + 0.65)), t, nrm)
        w, hh = seg - 2.6, 9.5
        spring = hh - w / 2
        for s in (-1, 1):  # half-piers
            box((s * (seg / 2 - 0.65), -0.4, 6.4), (1.3, 2.6, 12.8), 'kamien_jasny', M)
        box((0, -0.4, hh + (12.8 - hh) / 2), (seg, 2.6, 12.8 - hh), 'kamien_jasny', M)
        rr = w / 2
        for j in range(10):  # cut the wall above the opening to the arch
            b0, b1 = math.pi * j / 10, math.pi * (j + 1) / 10
            x0, x1 = math.cos(b0) * rr, math.cos(b1) * rr
            zt = spring + max(math.sin(b0), math.sin(b1)) * rr
            box(((x0 + x1) / 2, -0.4, (zt + hh) / 2), (abs(x1 - x0) + 0.05, 2.6, hh - zt + 0.01), 'kamien_jasny', M)
        voussoir_arch(M @ T(0, 0.9, 0), w, spring, ring=0.8, n=9, depth=0.35, mats=('marmur', 'kamien_jasny'))
        box((0, 1.0, spring + rr + 0.4), (0.9, 0.5, 1.4), 'marmur', M)  # keystone
        ball((0, 1.3, spring + rr + 0.5), 0.35, 'zloto', M=M, u=8, v=5)
        # engaged column on each pier face (towards the plaza)
        arch.column(*(M @ Vector((seg / 2, 1.2, 0))).to_tuple(), 11.5, 0.5, stone='marmur', dark='marmur_cien')
        # attic: frieze band and gilt shield
        box((0, -0.4, 13.4), (seg + 0.3, 3.2, 1.2), 'kamien_jasny', M)
        box((0, 1.2, 13.4), (seg + 0.3, 0.2, 0.25), 'zloto', M)
        box((0, -0.4, 14.25), (seg + 0.6, 3.6, 0.5), 'kamien', M)
        Ms = M @ T(0, 1.25, 13.3)
        prism([(px * 0.55, pz * 0.55) for px, pz in statues.SHIELD], 0.12, 'zloto' if k % 2 else 'sztandar', Ms)
        # roof of the walk behind
        box((0, -2.4, 13.0), (seg + 0.2, 3.0, 0.4), 'dach', M)
        if k % 2 == 0:
            lib.lantern(M @ T(0, 0.7, 0), seg / 2 - 1.6, 7.0)
            LIGHTS.append(tuple((M @ Vector((seg / 2 - 1.6, 2.0, 7.0))).to_tuple()) + (260,))


def north_gate():
    """Two square towers with gilt-crowned roofs and a high arch between; the Hall of Fame boards are set into the
    towers' faces towards the plaza, banners hang from the arch."""
    y = RP + 3.5
    for s in (-1, 1):
        x = s * 9.5
        box((x, y + 1.0, Z1 + 11.0), (8.0, 8.0, 22.0), 'kamien_jasny')
        for zz in (Z1 + 0.4, Z1 + 21.6):
            box((x, y + 1.0, zz), (8.8, 8.8, 0.8), 'kamien')
        box((x, y + 1.0, Z1 + 22.3), (8.4, 8.4, 0.25), 'zloto')
        # pyramid roof with a gilt finial
        prism([(-4.6, 0), (4.6, 0), (0, 6.5)], 9.2, 'dach', T(x, y + 1.0, Z1 + 22.4))
        prism([(-4.6, 0), (4.6, 0), (0, 6.5)], 9.2, 'dach_b', T(x, y + 1.0, Z1 + 22.4) @ R(90, 'Z'))
        ball((x, y + 1.0, Z1 + 29.3), 0.7, 'zloto', u=10, v=6)
        limb((x, y + 1.0, Z1 + 29.8), (x, y + 1.0, Z1 + 31.5), 0.12, 0.02, 'zloto', seg=6)
        # windows (lit) high up, quoins
        for face in ((0, -1), (s, 0)):
            fx, fy = face
            Mw = frame(Vector((x + fx * 4.01, y + 1.0 + fy * 4.01, Z1)), (-fy, fx, 0) if fy else (0, fx, 0),
                       (fx, fy, 0))
            prism(opening_pts(1.8, 3.2, seg=6), 0.1, 'okna', Mw @ T(0, 0.02, 15.5), back=False, sides=False)
            prism(arch_pts(1.8, 3.2, 0.4, seg=6), 0.3, 'marmur', Mw @ T(0, 0.02, 15.5), back=False)
        # Hall of Fame board on the plaza face of the tower
        arch.hall_board(x, y - 3.2, Z1 + 0.65, 0, w=7.0, h=10.0, stone='marmur', dark='kamien_jasny')
        LIGHTS.append((x, y - 9.0, Z1 + 8.0, 900))
        arch.brazier(x + s * -5.2, y - 4.5, Z1 + 0.65, h=4.6, big=0.85)
    # the arch between the towers
    w, hh = 9.0, 15.0
    spring = hh - w / 2
    M = frame(Vector((0, y - 1.5, Z1 + 0.65)), (1, 0, 0), (0, -1, 0))
    box((0, y + 1.0, Z1 + 0.65 + hh + 2.5), (11.0, 6.0, 5.0), 'kamien_jasny')
    rr = w / 2
    for j in range(10):
        b0, b1 = math.pi * j / 10, math.pi * (j + 1) / 10
        x0, x1 = math.cos(b0) * rr, math.cos(b1) * rr
        zt = spring + max(math.sin(b0), math.sin(b1)) * rr
        box(((x0 + x1) / 2, y + 1.0, Z1 + 0.65 + (zt + hh) / 2), (abs(x1 - x0) + 0.05, 6.0, hh - zt + 0.01),
            'kamien_jasny')
    voussoir_arch(M, w, spring, ring=1.1, n=13, depth=0.5, mats=('marmur', 'kamien_jasny'))
    box((0, y - 2.6, Z1 + 0.65 + hh + 3.4), (12.0, 0.3, 1.6), 'kamien_sadza')
    for i in range(7):
        box((-4.2 + i * 1.4, y - 2.75, Z1 + 0.65 + hh + 3.4), (0.8, 0.1, 1.0), 'zloto')
    lib.emblem(M @ T(0, -0.3, hh + 0.8), 1.4, 0.25, field='sztandar', charge='zloto')
    for s in (-1, 1):
        arch.banner_pole(s * 3.2, y - 2.8, Z1 + 0.65, 13.0, color='sztandar_kraj', bh=7.0, w=2.2, face=(0, -1, 0),
                         seed=s)


def pylons():
    """Grand stair from the forecourt between two pylons with braziers on top."""
    arch.stairs(0, -39.0, -32.5, Z0, Z1 + 0.65, 20.0)
    for s in (-1, 1):
        x = s * 13.0
        box((x, -36.0, (Z0 + Z1 + 9) / 2), (4.4, 6.0, Z1 + 9.0), 'kamien_jasny')
        box((x, -36.0, Z1 + 9.2), (5.2, 6.8, 0.6), 'kamien')
        box((x, -36.0, Z1 + 9.55), (4.8, 6.4, 0.15), 'zloto')
        Mp = frame(Vector((x, -39.02, Z0)), (1, 0, 0), (0, -1, 0))
        box((0, 0.05, 6.5), (3.2, 0.1, 6.0), 'kamien', Mp)
        box((0, 0.12, 6.5), (2.8, 0.1, 5.6), 'marmur', Mp)
        prism([(px * 0.9, pz * 0.9) for px, pz in statues.SHIELD], 0.15, 'sztandar', Mp @ T(0, 0.25, 6.8))
        cyl((0, 0, 0), 0.4, 0.4, 0.1, 'zloto', seg=12, M=Mp @ T(0, 0.4, 7.0) @ R(90, 'X'), smooth=True)
        arch.brazier(x, -36.0, Z1 + 9.6, h=4.0, big=1.1)
        LIGHTS.append(arch.lamp_post(s * 11.0, -41.5, Z0) + (380,))


def ring_statues():
    """Eight marble champions on fluted round plinths in a ring (r 17) facing the fire; west half = 1v1 season,
    east half = tournament. Braziers between them, banners behind."""
    kinds = ['warrior', 'mage', 'hunter', 'cleric', 'cleric', 'hunter', 'mage', 'warrior']
    rs = 18.0
    for i, k in enumerate(kinds):
        a = math.radians(-120 - 25 + i * (-300 / 7)) if False else None
    angs = [200, 160, 135, 112, 68, 45, 20, -20]  # degrees: west half 112..200, east half -20..68 (south is open)
    for k, deg in zip(kinds, angs):
        a = math.radians(deg)
        x, y = math.cos(a) * rs, math.sin(a) * rs
        face = math.degrees(math.atan2(-y, -x))  # direction to the centre
        rot = face + 90 + (25 if k == 'hunter' else 0)  # statue's -Y towards the centre
        top = statues.plinth(x, y, Z1 + 0.65, face + 90, 3.8, 6.0, stone='marmur', dark='kamien_jasny', round_=True)
        statues.statue(k, x, y, top, rot, 9.6, 'marmur', 'zloto', field='sztandar' if deg > 90 else 'sztandar_kraj')
        dx, dy = -math.cos(a), -math.sin(a)
        SPOTS.append(((x + dx * 7.5, y + dy * 7.5, Z1 + 3.5), (x, y, top + 5.5), 3500))
        bx, by = math.cos(a) * (rs + 4.0), math.sin(a) * (rs + 4.0)
        arch.banner_pole(bx, by, Z1 + 0.65, 13.5, color='sztandar' if deg > 90 else 'sztandar_kraj', bh=6.5, w=2.4,
                         face=(dx, dy, 0), seed=deg)
    for deg in (180, 124, 56, 0):
        a = math.radians(deg)
        arch.brazier(math.cos(a) * rs, math.sin(a) * rs, Z1 + 0.65, h=4.4, big=0.85)


def build():
    terrace()
    plaza_floor()
    fire_column()
    arcade()
    north_gate()
    pylons()
    ring_statues()
    arch.arena_backdrop(-110.0, r=60.0, h=34.0, a0=-45, a1=45)
    arch.town(skip=lambda x, y: math.hypot(x, y) < 40 or (abs(x) < 30 and y < -30 and y > -75), seed=8, n=70,
              rmin=42, rmax=130)


build()
sc, tris = common.finalize('placB', OUT, None)
if '--no-render' not in argv:
    cam = common.setup(sc, SAMPLES, (1280, 720), sun_energy=1.2, sun_az=-150, sun_el=8)
    for (x, y, z, e) in LIGHTS:
        common.point(sc, 'l', (x, y, z), e)
    for (loc, tgt, e) in SPOTS:
        common.spot(sc, 's', loc, tgt, e, angle=35)
    common.backdrop(sc, center=(0, 0), ground_z=-0.6, skip=lambda x, y: math.hypot(x, y) < 33 or
                    (abs(x) < 30 and -64 < y < -30))
    shots = {
        1: ((5.0, -66.0, 5.0), (0.0, -10.0, 13.0), 22),  # approach: the stair between the pylons, fire column above
        2: ((-3.0, -24.0, 10.5), (2.0, 20.0, 12.0), 19),  # hero view of the ring from the head of the stair
        3: ((-2.9, 1.05, 15.0), (-16.9, 6.15, 17.0), 21),  # statue close-up (west, mage)
        4: ((-70.0, -92.0, 70.0), (0.0, 0.0, 4.0), 30),  # 3/4 from above
    }
    common.shoot(sc, cam, shots, SHOTS, os.path.join(OUT, TAG + '_%d.png'))
