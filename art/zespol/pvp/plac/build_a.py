"""pvp.plac_czempionow v02a "Aleja Triumfu": from the Ristalle's north gate a flight of steps rises through a
triumphal arch into a colonnaded alley of champions (bronze statues on gilt-panelled plinths, 1v1 season on the
west, tournament on the east), mosaic paving, braziers between the statues, and up a second flight a terrace with
the Champions' Fire on a stepped dais before a columned exedra holding the two Hall of Fame boards.

Levels: arena forecourt z 0 (y < -50), alley z 3 (y -42..20), upper terrace z 6 (y 25..56).
python3 build_a.py [--shots 1,2,3,4] [--samples 32] [--out DIR] [--no-render]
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
TAG = argv[argv.index('--tag') + 1] if '--tag' in argv else 'v02a'

Z0, Z1, Z2 = 0.0, 3.0, 6.0
LIGHTS = []
SPOTS = []


def ground():
    # forecourt before the arena gate, stone slabs
    box((0, -66, Z0 - 0.5), (70, 34, 1.0), 'plyty')
    for i in range(-16, 17):
        for j in range(8):
            box((i * 2.1 + (1.05 if j % 2 else 0), -80 + j * 3.3, Z0 + 0.02), (1.9, 3.0, 0.08),
                'plyty_jasne' if (i + j) % 3 else 'plyty')
    # alley terrace: retaining walls of coursed blocks on both sides, earth falls away outside
    arch.wall_block(-24, 24, -44, 22, Z0 - 1, Z1, 'kamien', 'kamien_jasny')
    arch.wall_block(-26, 26, 22, 58, Z0 - 1, Z2, 'kamien', 'kamien_jasny')
    for x in range(-24, 25, 4):  # block joints on the retaining wall faces
        box((x, -44.05, (Z0 + Z1) / 2), (0.15, 0.1, Z1 - Z0 + 1), 'fuga')
    for s in (-1, 1):
        for y in range(-42, 22, 4):
            box((s * 24.05, y, (Z0 + Z1) / 2 - 0.5), (0.1, 0.15, Z1 - Z0 + 1), 'fuga')
        for y in range(24, 58, 4):
            box((s * 26.05, y, (Z0 + Z2) / 2 - 0.5), (0.1, 0.15, Z2 - Z0 + 1), 'fuga')


def triumphal_arch(y=-37.0):
    """Three-bay arch over the head of the first flight: engaged columns, gilt frieze, attic with the inscription
    band and a bronze crown of laurels between two winged braziers."""
    zb = Z1
    Wd, D, H = 30.0, 6.0, 20.0
    M = frame(Vector((0, y, zb)), (1, 0, 0), (0, -1, 0))
    # piers with openings (central 9 x 14, sides 4.4 x 8.5)
    holes = [(-4.5, 4.5, 14.0), (-12.2, -7.8, 8.5), (7.8, 12.2, 8.5)]
    segs = [(-Wd / 2, -12.2), (-7.8, -4.5), (4.5, 7.8), (12.2, Wd / 2)]
    for (a, b) in segs:
        box(((a + b) / 2, y, zb + H / 2), (b - a, D, H), 'kamien_jasny')
    for (a, b, hh) in holes:
        w = b - a
        spring = hh - w / 2
        c = (a + b) / 2
        # wall above the opening (solid band) and the arch ring on both faces
        box((c, y, zb + hh + (H - hh) / 2), (w, D, H - hh), 'kamien_jasny')
        for face in (-1, 1):
            Mf = frame(Vector((c, y + face * D / 2, zb)), (1, 0, 0), (0, face, 0))
            voussoir_arch(Mf, w, spring, ring=1.0, n=11 if w > 6 else 7, depth=0.4)
        # barrel vault: the wall above the opening is cut to the arch (spandrels filled up to the springing)
        r = w / 2
        for k in range(10):
            a0, a1 = math.pi * k / 10, math.pi * (k + 1) / 10
            x0, x1 = c + math.cos(a0) * r, c + math.cos(a1) * r
            zt = zb + spring + max(math.sin(a0), math.sin(a1)) * r
            box(((x0 + x1) / 2, y, (zt + zb + hh) / 2), (abs(x1 - x0) + 0.05, D, zb + hh - zt + 0.01), 'kamien_jasny')
        for k in range(10):  # dark soffit just inside the curve
            a0, a1 = math.pi * k / 10, math.pi * (k + 1) / 10
            p0 = (c + math.cos(a0) * r, zb + spring + math.sin(a0) * r)
            p1 = (c + math.cos(a1) * r, zb + spring + math.sin(a1) * r)
            mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
            box((mx, y, mz + 0.15), (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.1, D - 0.1, 0.3), 'kamien_ciemny',
                rot=(-ang, 'Y'))
        # keystone with a gilt sun
        for face in (-1, 1):
            box((c, y + face * (D / 2 + 0.25), zb + hh + 0.3), (1.2, 0.6, 1.8), 'kamien_bialy')
            ball((c, y + face * (D / 2 + 0.6), zb + hh + 0.4), 0.45, 'zloto', u=10, v=6)
    # engaged columns on both faces (4 per face) on tall pedestals
    for face in (-1, 1):
        for x in (-14.2, -6.2, 6.2, 14.2):
            yy = y + face * (D / 2 + 0.9)
            box((x, yy, zb + 1.6), (2.6, 2.0, 3.2), 'kamien')  # pedestal
            box((x, yy, zb + 3.3), (2.9, 2.2, 0.25), 'zloto')
            arch.column(x, yy, zb + 3.4, H - 5.2, 0.85, order='corinth')
        # entablature across the whole front
        arch.entablature((-Wd / 2 - 1, y + face * (D / 2 + 0.9), zb + H - 1.8), (Wd / 2 + 1, y + face * (D / 2 + 0.9),
                         zb + H - 1.8), zb + H - 1.8, 2.6, out=(0, face, 0), metopes=True)
        # relief panels between the columns over the side openings (crossed swords)
        for x in (-10.0, 10.0):
            Mp = frame(Vector((x, y + face * (D / 2 + 0.05), zb + 13.5)), (1, 0, 0), (0, face, 0))
            box((0, 0.1, 0), (4.0, 0.2, 3.2), 'kamien', Mp)
            box((0, 0.22, 0), (3.6, 0.1, 2.8), 'kamien_bialy', Mp)
            for sgn in (-1, 1):
                prism([(-0.12, -1.2), (0.12, -1.2), (0.1, 1.0), (0, 1.3), (-0.1, 1.0)], 0.1, 'zloto',
                      Mp @ T(0, 0.3, 0) @ R(sgn * 35, 'Y'))
            ball((0, 0.35, 0), 0.35, 'zloto', M=Mp, u=8, v=5)
    # attic with the gilt inscription band
    za = zb + H + 1.8
    box((0, y, za + 2.4), (Wd + 1.0, D + 2.2, 4.8), 'kamien_jasny')
    for face in (-1, 1):
        box((0, y + face * (D / 2 + 1.15), za + 2.4), (16.0, 0.12, 2.6), 'kamien_sadza')
        for i in range(9):  # letter blocks
            box((-6.4 + i * 1.6, y + face * (D / 2 + 1.25), za + 2.4), (0.9, 0.1, 1.5), 'zloto')
    box((0, y, za + 5.0), (Wd + 1.8, D + 3.0, 0.4), 'kamien')
    box((0, y, za + 5.25), (Wd + 1.4, D + 2.6, 0.15), 'zloto')
    # crowning: a great bronze laurel crown on a drum, two braziers at the corners
    cyl((0, y, za + 5.3), 3.2, 3.0, 1.4, 'kamien_bialy', seg=20, smooth=True)
    M = T(0, y, za + 6.7)
    for k in range(18):
        a = 2 * math.pi * k / 18
        ball((math.cos(a) * 2.4, math.sin(a) * 2.4, 0.6 + 0.25 * math.sin(a * 2)), 0.65, 'braz', M=M,
             sc=(1.3, 0.6, 0.6), u=8, v=5)
    cyl((0, 0, 0.0), 2.6, 2.6, 0.5, 'zloto', seg=24, M=M, smooth=True)
    for s in (-1, 1):
        arch.brazier(s * (Wd / 2 - 1.5), y, za + 5.3, h=3.6, big=1.0)
    # banners hanging under the arch? no: two tall banners on the piers' faces towards the arena
    for x in (-10.0, 10.0):
        arch.banner_pole(x, y - D / 2 - 3.5, zb, 15.0, color='sztandar', bh=8.0, w=3.0, face=(0, -1, 0), seed=x)


def colonnade(side, ys, x_col=15.0, h=13.0):
    """A row of Corinthian columns carrying an entablature, a back wall with blind arches and lamps behind it."""
    for y in ys:
        arch.column(side * x_col, y, Z1, h, 0.75)
    arch.entablature((side * x_col, ys[0] - 2.5, Z1 + h), (side * x_col, ys[-1] + 2.5, Z1 + h), Z1 + h, 2.4,
                     out=(-side, 0, 0))
    # balustrade along the terrace edge behind the columns (the town shows through), lanterns on the columns
    xb = side * (x_col + 5.5)
    box((xb, (ys[0] + ys[-1]) / 2, Z1 + 0.3), (1.4, ys[-1] - ys[0] + 6, 0.6), 'kamien_jasny')
    box((xb, (ys[0] + ys[-1]) / 2, Z1 + 3.0), (1.6, ys[-1] - ys[0] + 6, 0.4), 'kamien_jasny')
    yy = ys[0] - 2.6
    while yy < ys[-1] + 2.6:
        cyl((xb, yy, Z1 + 0.6), 0.32, 0.22, 2.2, 'kamien_bialy', seg=8, smooth=True)
        yy += 1.2
    for i, y in enumerate(ys):
        Mf = frame(Vector((side * (x_col - 0.8), y, Z1)), (0, -side, 0), (-side, 0, 0))
        if i % 2 == 0:
            lib.lantern(Mf, 0.0, 7.0)
            LIGHTS.append((side * (x_col - 1.8), y, Z1 + 7.0, 300))


def champions_fire(y=36.0):
    """Stepped round dais (three rings, mosaic of rays), a great bronze bowl on four lion legs, a tall fire."""
    M = T(0, y, Z2)
    for k, (r, h) in enumerate(((8.0, 0.5), (6.6, 0.5), (5.2, 0.5))):
        cyl((0, 0, k * 0.5), r, r, h, 'kamien_jasny' if k % 2 == 0 else 'plyty_jasne', seg=32, M=M)
        cyl((0, 0, k * 0.5 + h - 0.05), r + 0.05, r + 0.05, 0.1, 'kamien', seg=32, M=M)
    arch.star(0, y, Z2 + 1.52, 4.6, points=8)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        limb((math.cos(a) * 2.6, math.sin(a) * 2.6, 1.5), (math.cos(a) * 1.5, math.sin(a) * 1.5, 4.4), 0.38, 0.3,
             'braz', seg=10, M=M)
        ball((math.cos(a) * 2.7, math.sin(a) * 2.7, 1.75), 0.6, 'braz', M=M, sc=(1.2, 1.2, 0.8), u=10, v=6)
        ball((math.cos(a) * 1.55, math.sin(a) * 1.55, 4.5), 0.5, 'zloto', M=M, u=10, v=6)
    cyl((0, 0, 3.6), 1.2, 3.8, 1.8, 'braz', seg=24, M=M, smooth=True)
    cyl((0, 0, 5.4), 3.9, 3.9, 0.3, 'zloto', seg=28, M=M, smooth=True)
    for k in range(12):  # gilt sun rays on the bowl
        a = 2 * math.pi * k / 12
        box((math.cos(a) * 2.7, math.sin(a) * 2.7, 4.5), (0.25, 0.9, 1.2), 'zloto', M,
            rot=((math.degrees(a) + 90, 'Z'), (-35, 'X')))
    ball((0, 0, 5.6), 3.2, 'zar', M=M, sc=(1, 1, 0.25), u=12, v=5)
    lib.flame_drop((0, 0, 5.5), 1.6, 5.5, 'ogien', M, lean=(0.3, 0.2), u=9, v=6)
    r = random.Random(3)
    for k in range(6):
        a = 2 * math.pi * k / 6
        lib.flame_drop((math.cos(a) * 1.8, math.sin(a) * 1.8, 5.5), 0.8, r.uniform(2.2, 3.4), 'ogien', M,
                       lean=(math.cos(a) * 0.4, math.sin(a) * 0.4), u=7, v=5)
    FIRES.append((0, y, Z2 + 9.5))
    LIGHTS.append((0, y, Z2 + 12.0, 6000))


def exedra(cy=46.0, r=15.0):
    """Semicircular colonnade on a podium; the two Hall of Fame boards stand in its side bays, a crest in the middle."""
    n = 7
    pts = []
    for k in range(n):
        a = math.radians(180 - 180 * k / (n - 1))
        x, y = math.cos(a) * r, cy + math.sin(a) * r * 0.7
        pts.append((x, y))
    # curved back wall
    for k in range(18):
        a0 = math.radians(180 - 180 * k / 18)
        a1 = math.radians(180 - 180 * (k + 1) / 18)
        p0 = Vector((math.cos(a0) * (r + 3.5), cy + math.sin(a0) * (r + 3.5) * 0.7, Z2))
        p1 = Vector((math.cos(a1) * (r + 3.5), cy + math.sin(a1) * (r + 3.5) * 0.7, Z2))
        c = (p0 + p1) / 2
        L = (p1 - p0).length + 0.15
        ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
        box((c.x, c.y, Z2 + 8.5), (L, 1.6, 17.0), 'kamien', rot=(ang, 'Z'))
        box((c.x, c.y, Z2 + 17.2), (L + 0.2, 2.4, 0.5), 'kamien_jasny', rot=(ang, 'Z'))
    # semi-dome roof (quarter sphere segments) so the exedra reads as a monument
    M = T(0, cy, Z2 + 17.4) @ S(1.0, 0.7, 0.55)
    for i in range(12):
        for j in range(5):
            a0, a1 = math.pi * i / 12, math.pi * (i + 1) / 12
            e0, e1 = (math.pi / 2) * j / 5, (math.pi / 2) * (j + 1) / 5
            rr = r + 4.5
            P = lambda a, e: M @ Vector((math.cos(a) * math.cos(e) * rr, math.sin(a) * math.cos(e) * rr, math.sin(e) * rr))
            vs = [lib.bm.verts.new(P(a0, e0)), lib.bm.verts.new(P(a1, e0)), lib.bm.verts.new(P(a1, e1)),
                  lib.bm.verts.new(P(a0, e1))]
            f = lib.bm.faces.new(vs)
            f.material_index = lib.MAT_IDX['dach' if (i + j) % 2 else 'dach_b']
    for i in range(13):  # gilt ribs
        a = math.pi * i / 12
        for j in range(5):
            e0, e1 = (math.pi / 2) * j / 5, (math.pi / 2) * (j + 1) / 5
            rr = r + 4.6
            P = lambda e: M @ Vector((math.cos(a) * math.cos(e) * rr, math.sin(a) * math.cos(e) * rr, math.sin(e) * rr))
            limb(P(e0), P(e1), 0.18, 0.18, 'zloto', seg=5)
    ball((0, cy, Z2 + 17.4 + (r + 4.5) * 0.55), 0.9, 'zloto', u=10, v=6)
    # columns on the front arc and an entablature ring
    for (x, y) in pts:
        arch.column(x, y, Z2, 13.0, 0.7)
    for k in range(n - 1):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        nrm = Vector((-(y1 - y0), x1 - x0, 0)).normalized() * -1
        arch.entablature((x0, y0, Z2 + 13.0), (x1, y1, Z2 + 13.0), Z2 + 13.0, 2.0, out=tuple(nrm), metopes=k % 2 == 0)
    # Hall of Fame boards in the side bays, facing the fire; crest and niche in the middle bay
    for s in (-1, 1):
        a = math.radians(90 + s * 52)
        x, y = math.cos(a) * (r + 1.8), cy + math.sin(a) * (r + 1.8) * 0.7
        rot = math.degrees(math.atan2(-(cy - y + 6), -(0 - x))) - 90
        rot = -s * 38
        arch.hall_board(x, y, Z2, rot, w=8.5, h=10.5)
        LIGHTS.append((x * 0.8, y - 5, Z2 + 9, 900))
    Mn = frame(Vector((0, cy + (r + 2.6) * 0.7, Z2)), (1, 0, 0), (0, -1, 0))
    prism(opening_pts(6.0, 9.0), 0.2, 'kamien_sadza', Mn @ T(0, -0.1, 0.8), back=False, sides=False)
    prism(arch_pts(6.0, 9.0, 0.9, seg=9), 0.6, 'kamien_jasny', Mn @ T(0, -0.3, 0.8), back=False)
    box((0, -0.8, 0.4), (8.0, 1.6, 0.8), 'kamien_jasny', Mn)
    lib.emblem(Mn @ T(0, -0.6, 7.2), 1.9, 0.25, field='sztandar', charge='zloto')
    for s in (-1, 1):
        arch.banner_pole(s * 4.6, cy + (r + 1.6) * 0.7 - 1.5, Z2, 13.0, color='sztandar_kraj', bh=7.5, w=2.4,
                         face=(0, -1, 0), seed=s * 2)


def alley_statues():
    """Four bronze champions per side between the columns, on tall gilt-panelled plinths facing the alley."""
    kinds_w = ['warrior', 'mage', 'hunter', 'cleric']  # 1v1 season (west)
    kinds_e = ['cleric', 'hunter', 'mage', 'warrior']  # tournament (east)
    ys = [-26.0, -12.0, 2.0, 16.0]
    for side, kinds in ((-1, kinds_w), (1, kinds_e)):
        for y, k in zip(ys, kinds):
            x = side * 9.6
            rot = -90 * side + side * 40 + (side * 25 if k == 'hunter' else 0)  # turned to whoever comes up
            top = statues.plinth(x, y, Z1, -90 * side + side * 40, 4.0, 6.2)
            statues.statue(k, x, y, top, rot, 11.0, 'braz_jasny', 'zloto', field='sztandar' if side < 0 else 'sztandar_kraj')
            arch.banner_pole(side * 13.0, y, Z1, 14.5, color='sztandar' if side < 0 else 'sztandar_kraj', bh=7.0,
                             w=2.6, face=(-side, 0, 0), seed=y)
            SPOTS.append(((x - side * 6.0, y - 6.0, Z1 + 9.0), (x, y, top + 5.5), 5000))
            LIGHTS.append((x - side * 3.5, y - 3.5, top + 4.0, 700))
        for y in (-19.0, -5.0, 9.0):
            arch.brazier(side * 9.6, y, Z1, h=4.6, big=0.9)


def build():
    ground()
    # paving of the alley and the terrace
    arch.mosaic_strip(-11.5, 11.5, -40, 20, Z1, cell=2.3, motif='diamond')
    box((0, -10, Z1 - 0.35), (48, 64, 0.5), 'plyty')
    arch.mosaic_strip(-22, 22, 26, 34, Z2, cell=2.2, motif='plain')
    box((0, 41, Z2 - 0.35), (52, 34, 0.5), 'plyty_jasne')
    for k in range(4):
        arch.star(0, -32 + k * 16, Z1 + 0.06, 2.2, points=8)
    # flights: forecourt -> alley through the arch; alley -> terrace
    arch.stairs(0, -50.0, -44.0, Z0, Z1, 22.0)
    arch.stairs(0, 20.5, 26.0, Z1, Z2, 18.0)
    for s in (-1, 1):
        for (x, y, z) in ((s * 12.3, -50.5, Z0), (s * 10.2, 20.0, Z1)):
            LIGHTS.append(arch.lamp_post(x, y, z) + (380,))
    triumphal_arch(-37.0)
    colonnade(-1, [-30.0, -23.0, -16.0, -9.0, -2.0, 5.0, 12.0, 19.0])
    colonnade(1, [-30.0, -23.0, -16.0, -9.0, -2.0, 5.0, 12.0, 19.0])
    alley_statues()
    champions_fire(36.0)
    exedra(46.0, 15.0)
    for s in (-1, 1):
        arch.brazier(s * 18.5, 29.0, Z2, h=5.0)
    arch.arena_backdrop(-128.0, r=60.0, h=34.0, a0=-45, a1=45)
    arch.town(skip=lambda x, y: abs(x) < 30 and -88 < y < 62, seed=5)


build()
sc, tris = common.finalize('placA', OUT, None)
print('TRIS', tris)
if '--no-render' not in argv:
    cam = common.setup(sc, SAMPLES, (1280, 720), sun_energy=1.2, sun_az=-150, sun_el=8)
    for (x, y, z, e) in LIGHTS:
        common.point(sc, 'l', (x, y, z), e)
    for (loc, tgt, e) in SPOTS:
        common.spot(sc, 's', loc, tgt, e, angle=35)
    common.backdrop(sc, center=(0, 0), ground_z=-0.6, skip=lambda x, y: (abs(x) < 26 and -82 < y < 58))
    shots = {
        1: ((4.0, -92.0, 5.0), (0.0, -32.0, 12.0), 24),  # approach from the arena gate: steps and the arch
        2: ((0.0, -31.0, 13.0), (0.0, 30.0, 9.0), 20),  # hero view of the alley from under the arch
        3: ((2.7, -22.2, 13.0), (-9.6, -12.0, 15.0), 21),  # statue close-up (west, mage)  # statue close-up (west, mage)
        4: ((-78.0, -96.0, 74.0), (0.0, 2.0, 2.0), 30),  # 3/4 from above
    }
    common.shoot(sc, cam, shots, SHOTS, os.path.join(OUT, TAG + '_%d.png'))
